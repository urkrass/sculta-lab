/**
 * Verify GLBLoader, render cost, hierarchy and collision proxies in headless Chromium.
 * Run from any directory with PLAYWRIGHT and CHROMIUM_PATH installed. Optionally
 * pass CHROMIUM_PACKAGE_JSON from an npm prefix containing @sparticuz/chromium.
 */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFile, writeFile } from 'node:fs/promises';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const publicDir = resolve(here, '../../public');
const modelPaths = [
  'game/staff', 'game/hammer', 'game/workstation', 'game/gothic-arch',
  'game/apothecary', 'game/apothecary-interior',
  'architecture/river-market', 'architecture/ridge-ward', 'architecture/abbey-close',
];
const harness = `<!doctype html><html><body><script type="importmap">{
  "imports": {"three": "/vendor/three/build/three.module.min.js", "three/addons/": "/vendor/three/examples/jsm/"}
}</script><script type="module">
  import * as THREE from 'three';
  import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
  import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

  const renderer = new THREE.WebGLRenderer({antialias: true});
  renderer.setSize(760, 760);
  renderer.setPixelRatio(1);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  document.body.style.margin = '0';
  document.body.append(renderer.domElement);
  const context = renderer.getContext();
  const ext = context.getExtension('WEBGL_debug_renderer_info');
  const loader = new GLTFLoader();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const environment = pmrem.fromScene(new RoomEnvironment(), 0.04);
  pmrem.dispose();
  const backdrop = 0xeee5d5;

  async function load(stem) {
    const gltf = await loader.loadAsync('/assets/' + stem + '.glb');
    gltf.scene.updateMatrixWorld(true);
    return gltf.scene;
  }
  function cameraFor(model) {
    const bounds = new THREE.Box3().setFromObject(model);
    const sphere = bounds.getBoundingSphere(new THREE.Sphere());
    const camera = new THREE.PerspectiveCamera(31,1,0.001, sphere.radius * 100);
    camera.position.copy(sphere.center)
      .addScaledVector(new THREE.Vector3(1.08, 0.72, 1.5).normalize(), sphere.radius * 4.50);
    camera.lookAt(sphere.center);
    return { camera, sphere, bounds };
  }
  window.verifyModels = async paths => {
    const metrics = [];
    for (const stem of paths) {
      const t0 = performance.now();
      const model = await load(stem);
      const loadMs = performance.now() - t0;
      const scene = new THREE.Scene();
      scene.background = new THREE.Color(backdrop);
      scene.environment = environment.texture;
      scene.add(model);
      const { camera, bounds } = cameraFor(model);
      renderer.render(scene,camera);
      let meshes=0, uvMeshes=0, groups=0;
      const geometry = new Set(), materials = new Set(), transmissive = new Set();
      model.traverse(node => {
        if (node.isMesh) {
          meshes++;
          geometry.add(node.geometry);
          if (node.geometry.hasAttribute('uv')) uvMeshes++;
          for (const material of [node.material].flat()) {
            materials.add(material);
            if (material.transmission > 0) transmissive.add(material.name);
          }
        } else if (node.children.length) {
          groups++;
        }
      });
      const samples = [];
      for (let i = 0; i < 8; i++) {
        const now = performance.now();
        renderer.render(scene,camera);
        context.finish();
        samples.push(performance.now() - now);
      }
      samples.shift();
      samples.sort((a,b)=>a-b);
      metrics.push({
        stem, meshes, groups, uvMeshNodes: uvMeshes, uniqueGeometries: geometry.size,
        materials: materials.size, transmissiveMaterials: [...transmissive],
        renderCalls: renderer.info.render.calls, renderTriangles: renderer.info.render.triangles,
        localRenderMedianMs: samples[3], loadMs,
        boundsYUp: [bounds.min.toArray(), bounds.max.toArray()],
      });
    }
    return {
      browser: navigator.userAgent, three: THREE.REVISION,
      renderer: ext ? context.getParameter(ext.UNMASKED_RENDERER_WEBGL) : context.getParameter(context.RENDERER),
      metrics,
    };
  };

  window.verifyCollision = async stem => {
    const visual = await load('game/' + stem);
    const model = await load('game/' + stem + '-collision');
    const boxes = [];
    model.traverse(node => {
      if (node.isMesh && !['floor', 'entry_step'].includes(node.name)) {
        boxes.push({name:node.name, bounds:new THREE.Box3().setFromObject(node)});
      }
    });
    const route = x => {
      const colliders = new Set();
      const steps = stem==='apothecary' ? 40 : 80;
      for (let i=0;i<=steps;i++) {
        const z=4-i*.1;
        const player = new THREE.Box3(new THREE.Vector3(x-.28,.18,z-.28),new THREE.Vector3(x+.28,1.98,z+.28));
        for (const box of boxes) {
          if (player.intersectsBox(box.bounds)) colliders.add(box.name);
        }
      }
      return [...colliders];
    };
    const portal = new THREE.Vector3(0,1.15,4);
    const ray=new THREE.Raycaster(portal, new THREE.Vector3(0,0,-1));
    const target=ray.intersectObject(visual,true)[0];
    const roof = visual.getObjectByName('Roof');
    return {
      stem, proxyNodes:boxes.length, centerRouteColliders:route(0), sideControlColliders:route(1.4),
      firstVisualCenterRayHit:target ? {name:target.object.name,distance:target.distance} : null,
      roofGroup:roof ? {parent:roof.parent.name,pivot:roof.position.toArray()} : null,
    };
  };

  window.renderPreview = async stem => {
    const model = await load(stem);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(backdrop);
    scene.environment = environment.texture;
    scene.add(model);
    const {camera}=cameraFor(model);
    renderer.render(scene,camera);
  };
</script></body></html>`;

const server = createServer(async (request, response) => {
  const path = new URL(request.url, 'http://localhost').pathname;
  if (path === '/__three_verification__') {
    response.writeHead(200, { 'content-type': 'text/html' });
    response.end(harness);
    return;
  }
  try {
    const filename = join(publicDir, path);
    if (!filename.startsWith(publicDir + '/')) {
      response.writeHead(403).end();
      return;
    }
    const type = ['.js', '.mjs'].includes(extname(filename)) ? 'text/javascript' : 'application/octet-stream';
    const bytes = await readFile(filename);
    response.writeHead(200, { 'content-type': type });
    response.end(bytes);
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
let browser;
try {
  let executablePath = process.env.CHROMIUM_PATH;
  let args = ['--no-sandbox', '--enable-unsafe-swiftshader'];
  if (process.env.CHROMIUM_PACKAGE_JSON) {
    const resolveFromPrefix = createRequire(process.env.CHROMIUM_PACKAGE_JSON);
    const { default: chromiumPackage } = await import(resolveFromPrefix.resolve('@sparticuz/chromium'));
    executablePath = await chromiumPackage.executablePath();
    args = chromiumPackage.args;
  }
  browser = await chromium.launch({ executablePath, args, headless:true });
  const page = await browser.newPage({ viewport:{width:760,height:760} });
  const pageErrors=[];
  page.on('pageerror', error=>pageErrors.push(error.message));
  await page.goto(`http://127.0.0.1:${server.address().port}/__three_verification__`);
  await page.waitForFunction(()=>typeof window.verifyModels === 'function');
  const report=await page.evaluate(paths=>window.verifyModels(paths),modelPaths);
  report.collision = [];
  for (const stem of ['apothecary','gothic-arch']) {
    report.collision.push(await page.evaluate(name=>window.verifyCollision(name),stem));
  }
  // Record a directly rendered browser sample in addition to native previews.
  await page.evaluate(()=>window.renderPreview('game/apothecary-interior'));
  await page.screenshot({path:join(here,'three-apothecary-interior.png')});
  await page.evaluate(()=>window.renderPreview('architecture/river-market'));
  await page.screenshot({path:join(here,'../architecture/three-river-market.png')});
  report.pageErrors=pageErrors;
  await writeFile(join(here,'three-verification.json'), JSON.stringify(report,null,2)+'\n');
  assert.equal(pageErrors.length,0);
  assert.equal(report.metrics.length,modelPaths.length);
  assert.ok(report.metrics.every(row=>row.meshes>0 && row.renderCalls>0));
  assert.ok(report.metrics.find(row=>row.stem==='game/workstation').transmissiveMaterials.includes('glass'));
  for (const result of report.collision) {
    assert.deepEqual(result.centerRouteColliders,[]);
    assert.ok(result.sideControlColliders.length>0);
    const hit = result.firstVisualCenterRayHit;
    if (result.stem==='apothecary') assert.ok(hit?.name.includes('rear_wall'), JSON.stringify(hit));
    else assert.equal(hit,null);
  }
  console.log(JSON.stringify({
    renderer: report.renderer, three: report.three, browser: report.browser,
    models: report.metrics.length, collisionRoutes: report.collision,
  },null,2));
} finally {
  await browser?.close();
  server.close();
}
