const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');

const publicRoot = path.resolve(__dirname, '../public');
const types = {
  '.html': 'text/html', '.mjs': 'application/javascript', '.js': 'application/javascript',
  '.css': 'text/css', '.json': 'application/json', '.wasm': 'application/wasm',
  '.woff2': 'font/woff2', '.png': 'image/png', '.webp': 'image/webp', '.glb': 'model/gltf-binary'
};

async function run() {
  const packagedChromium = (await import(require.resolve('@sparticuz/chromium'))).default;
  const server = http.createServer(async (request, response) => {
    try {
      const url = new URL(request.url, 'http://localhost');
      assert(url.pathname.startsWith('/sculta-lab/'));
      const rest = url.pathname.slice('/sculta-lab/'.length);
      const filename = path.resolve(publicRoot, rest || 'index.html');
      assert(filename.startsWith(publicRoot + path.sep));
      const bytes = await fs.readFile(filename);
      response.writeHead(200, { 'Content-Type': types[path.extname(filename)] || 'application/octet-stream' });
      response.end(bytes);
    } catch {
      response.writeHead(404).end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const base = `http://127.0.0.1:${server.address().port}/sculta-lab/`;
  const browser = await chromium.launch({
    executablePath: await packagedChromium.executablePath(),
    args: [...packagedChromium.args, '--enable-unsafe-swiftshader'],
    env: { ...process.env, FONTCONFIG_PATH: '/etc/fonts' },
    headless: true
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1487, height: 1058 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    if (process.env.SCULTA_QA_DEBUG) page.on('console', msg => console.log(msg.type(), msg.text()));
    page.on('response', response => {
      if (response.status() >= 400) errors.push(response.status() + ' ' + response.url());
    });
    // The Lambda Chromium binary can lack font metrics outside its target container.
    // Dispatch focus-safe button events if a text-only button has zero layout width.
    const activate = async locator => {
      if (await locator.isVisible()) await locator.click();
      else await locator.dispatchEvent('click');
    };
    const waitForModel = () => page.waitForFunction(() => {
      const canvas = document.querySelector('#canvas canvas');
      return canvas?.getAttribute('aria-label') && !canvas.hidden &&
        document.getElementById('stage-message').textContent === '';
    });
    const waitForFrame = () => page.evaluate(() =>
      new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const take = async name => {
      if (process.env.SCULTA_QA_CAPTURE) {
        await waitForFrame();
        await page.screenshot({ path: path.join(process.env.SCULTA_QA_CAPTURE, name) });
      }
    };
    const canvas = page.getByLabel('3D model viewport');
    const marketFrame = async () => {
      await page.waitForFunction(() => document.getElementById('title').textContent === 'River market');
      await waitForModel();
      await waitForFrame();
      const screenshot = await canvas.screenshot();
      // The lit buildings are brighter than the grid and stage background.
      return page.evaluate(async data => {
        const image = await createImageBitmap(await (await fetch(data)).blob());
        const { width, height } = image;
        const surface = document.createElement('canvas');
        surface.width = width;
        surface.height = height;
        const context = surface.getContext('2d');
        context.drawImage(image, 0, 0);
        const pixels = context.getImageData(0, 0, width, height).data;
        let left = width, top = height, right = 0, bottom = 0;
        for (let offset = 0; offset < pixels.length; offset += 4) {
          if (pixels[offset] + pixels[offset + 1] + pixels[offset + 2] < 340) continue;
          const x = (offset / 4) % width;
          const y = Math.floor(offset / 4 / width);
          left = Math.min(left, x);
          right = Math.max(right, x);
          top = Math.min(top, y);
          bottom = Math.max(bottom, y);
        }
        return [Math.max(0, right - left) / width, Math.max(0, bottom - top) / height];
      }, 'data:image/png;base64,' + screenshot.toString('base64'));
    };
    await page.goto(base);
    await waitForModel();
    await page.evaluate(() => document.fonts.ready.then(() => undefined));
    if (process.env.SCULTA_QA_DEBUG) {
      console.log(await page.evaluate(() => ({
        elements: ['.wordmark', '#title', '#links button'].map(selector => {
          const elem = document.querySelector(selector);
          const style = getComputedStyle(elem);
          return [elem.innerText, style.font, style.color, style.visibility,
            elem.getBoundingClientRect().toJSON()];
        }),
        fonts: Array.from(document.fonts, f => [f.family, f.status]),
        fontRequests: performance.getEntriesByType('resource').filter(x => x.name.endsWith('woff2')).map(x => [x.name, x.transferSize]),
        dimensions: [innerWidth, innerHeight]
      })));
    }
    await take('exhibit-desktop.png');
    assert.equal(await page.getByRole('heading', { level: 1 }).textContent(), 'Pharmaceutical dropping bottle');
    assert.equal(await page.getByRole('button', { name: 'Explode' }).getAttribute('aria-pressed'), 'true');
    await activate(page.getByRole('button', { name: 'Section', exact: true }));
    await waitForModel();
    await page.locator('#section-depth').press('ArrowRight');
    await activate(page.getByRole('button', { name: 'Wireframe' }));
    assert.equal(await page.getByRole('button', { name: 'Wireframe' }).getAttribute('aria-pressed'), 'true');
    await activate(page.getByRole('button', { name: 'Inspect source' }));
    await page.waitForFunction(() => /units\("mm"\)/.test(document.getElementById('source-code').textContent));
    await activate(page.getByRole('button', { name: 'Close' }));

    const market = base + '#architecture/river-market';
    await page.goto(market);
    const afterSection = await marketFrame();
    assert(afterSection[0] > .55, `River market after the bottle section fills ${afterSection[0]} of the canvas width`);
    await page.reload();
    const coldMarket = await marketFrame();
    assert(Math.abs(coldMarket[0] - afterSection[0]) < .015, 'The previous specimen must not affect framing');
    const viewport = await canvas.boundingBox();
    await page.mouse.move(viewport.x + viewport.width / 2, viewport.y + viewport.height / 2);
    await page.mouse.wheel(0, -600);
    const closeMarket = await marketFrame();
    assert(closeMarket[0] > coldMarket[0] + .06, 'Wheel zoom must bring the buildings closer');
    await activate(page.getByRole('button', { name: 'Reset camera' }));
    const resetMarket = await marketFrame();
    assert(Math.abs(resetMarket[0] - coldMarket[0]) < .015, 'Reset camera must restore the fitted view');
    await take('exhibit-market.png');

    const staticRoutes = [
      'game/staff', 'game/hammer', 'game/workstation', 'game/gothic-arch', 'game/apothecary',
      'biology/dna', 'biology/cell', 'biology/vascular', 'biology/epithelium', 'biology/scaffold',
      'biology/vascular-fusion', 'biology/scaffold-foam', 'mechanical/gearbox',
      'architecture/river-market', 'architecture/ridge-ward', 'architecture/abbey-close',
      'ecosystem/orrery', 'ecosystem/observatory', 'ecosystem/world'
    ];
    for (const route of staticRoutes) {
      await page.goto(base + '#' + route);
      await waitForModel();
    }
    await page.goto(base + '#ecosystem/orrery');
    await waitForModel();
    await activate(page.getByRole('button', { name: 'Play motion' }));
    assert.equal(await page.getByRole('button', { name: 'Pause motion' }).getAttribute('aria-pressed'), 'true');
    await page.goto(base + '#comparison');
    await page.locator('.plates figure').nth(2).waitFor();
    await take('exhibit-comparison.png');

    for (const [id, label] of [
      ['scaffold', 'Target porosity (%)'], ['building', 'Storeys'],
      ['gear', 'Pitch diameter (mm)'], ['vascular', 'Branch generations']
    ]) {
      await page.goto(base + '#live/' + id);
      const download = page.getByRole('link', { name: 'Download generated GLB' });
      await download.waitFor({ state: 'attached' });
      await waitForModel();
      const before = await download.getAttribute('href');
      await page.getByRole('slider', { name: label, exact: true }).press('ArrowRight');
      await page.waitForFunction(previous => {
        const next = document.querySelector('#links a[download]');
        return next && next.href !== previous;
      }, before);
      const bytes = await page.evaluate(async () => {
        const url = document.querySelector('#links a[download]').href;
        return Array.from(new Uint8Array(await (await fetch(url)).arrayBuffer()).slice(0, 4));
      });
      assert.deepEqual(bytes, [103, 108, 84, 70]);
    }
    await take('exhibit-live.png');

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(market);
    const mobileMarket = await marketFrame();
    assert(mobileMarket[0] > .58 && mobileMarket[0] < .98, `River market mobile framing is ${mobileMarket[0]}`);
    await page.goto(base + '#history');
    await waitForModel();
    await take('exhibit-mobile.png');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
    const fallback = await browser.newPage();
    await fallback.addInitScript(() => {
      const original = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (kind, ...options) {
        return kind.startsWith('webgl') ? null : original.call(this, kind, ...options);
      };
    });
    await fallback.goto(base + '#live/scaffold');
    await fallback.locator('#links a[download]').waitFor({ state: 'attached' });
    await fallback.waitForFunction(() => {
      const preview = document.getElementById('preview');
      return preview.src.startsWith('blob:') && preview.naturalWidth > 0 && !preview.hidden;
    });
    await fallback.close();
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({
      browser: browser.version(), subpath: '/sculta-lab/', staticModelsChecked: staticRoutes.length + 1,
      tested: ['exploded loading', 'section slider', 'wireframe', 'source dialog', 'clip playback',
        'viewport framing after specimen changes, zoom, reset, and portrait resizing',
        'comparison plates', 'four WASM recipes and regenerated GLB headers',
        'WASM PNG with WebGL disabled', 'mobile width'],
      errors
    }, null, 2));
  } finally {
    await browser.close();
    server.close();
  }
}

run().catch(error => { console.error(error); process.exit(1); });
