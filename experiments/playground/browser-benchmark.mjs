import { createServer } from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { resolve, sep, extname } from "node:path";
import { fileURLToPath } from "node:url";
import { cpus, platform, release, arch } from "node:os";

const require = createRequire(import.meta.url);
const {chromium} = require("playwright");
const {default: serverChromium} = await import(require.resolve("@sparticuz/chromium"));
const threeEntry = require.resolve("three");
const three = resolve(threeEntry, "../..");
const root = fileURLToPath(new URL("../../public/", import.meta.url));
const output = new URL("./browser-benchmark.json", import.meta.url);
const types = {".html": "text/html", ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm"};
const pageHtml = `<!doctype html><meta charset="utf-8"><title>Sculta browser benchmark</title>
<script type="importmap">{"imports":{"three":"./three/build/three.module.js","three/addons/":"./three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { regenerate, controls } from "./lab/playground.mjs";
const renderer = new THREE.WebGLRenderer({antialias:true});
renderer.setSize(960, 540);
document.body.appendChild(renderer.domElement);
const camera = new THREE.PerspectiveCamera(44, 960 / 540, 0.02, 40);
camera.position.set(2, 1.7, 2.8);
camera.lookAt(0, 0, 0);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x141d24);
scene.add(new THREE.HemisphereLight(0xffffff,0xa4a0b0,2.2));
const light = new THREE.DirectionalLight(0xffffff, 3);
light.position.set(4, 2, 1);
scene.add(light);
const loader = new GLTFLoader();
let model;
const waitFrame = () => new Promise(requestAnimationFrame);
const quantile = (samples, q) => [...samples].sort((a, b) => a - b).at(Math.ceil(samples.length * q) - 1);
const round = (x) => Math.round(x * 100) / 100;
async function regenerateAndRender(kind, params) {
  const record = await regenerate(kind, params);
  const beforeParse = performance.now();
  const gltf = await loader.parseAsync(record.bytes.buffer, "");
  const parseEnd = performance.now();
  if (model) {
    scene.remove(model);
    model.traverse((node) => {
      if (node.isMesh) {
        node.geometry.dispose();
        node.material.dispose();
      }
    });
  }
  model = gltf.scene;
  const bounds = new THREE.Box3().setFromObject(model);
  const center = bounds.getCenter(new THREE.Vector3());
  const size = bounds.getSize(new THREE.Vector3());
  model.position.copy(center).negate();
  const rig = new THREE.Group();
  rig.add(model);
  const scale = 1.8 / Math.max(size.x, size.y, size.z);
  rig.scale.setScalar(scale);
  scene.add(rig);
  model = rig;
  const renderStart = performance.now();
  renderer.render(scene, camera);
  const renderCpuSubmitMs = performance.now() - renderStart;
  const context = renderer.getContext();
  context.finish();
  const renderGpuWaitTotalMs = performance.now() - renderStart;
  return {
    params, metrics: record.metrics, totalMs: round(record.totalMs), engineLoadMs: round(record.engineLoadMs),
    evalMs: round(record.evalMs), exportMs: round(record.exportMs), parseMs: round(parseEnd - beforeParse),
    renderCpuSubmitMs: round(renderCpuSubmitMs), renderGpuWaitTotalMs: round(renderGpuWaitTotalMs),
    nodes: gltf.scene.children.length, triangles: renderer.info.render.triangles, bytes: record.bytes.length,
    bounds: size.toArray(),
  };
}
window.runBenchmark = async function () {
  const order = ["scaffold", "building", "gear", "vascular"];
  const cold = await regenerateAndRender("scaffold", {});
  const samples = {};
  const corners = {};
  const frameMetrics = {};
  for (const kind of order) {
    const list = samples[kind] = [];
    for (let attempt = 0; attempt < 12; attempt++) {
      const params = Object.fromEntries(controls[kind].map((control, index) => {
        const position = (attempt + 2 * index) % 3;
        const parameter = position === 0 ? control.min : position === 1 ? control.value : control.max;
        return [control.key, parameter];
      }));
      try {
        list.push(await regenerateAndRender(kind, params));
      } catch (error) {
        list.push({params, error: error.message});
      }
    }
    await regenerateAndRender(kind, {});
    let last;
    const timings = [];
    for (let i = 0; i < 36; i++) {
      const now = await waitFrame();
      model.rotation.y += 0.053;
      renderer.render(scene, camera);
      if (last !== undefined) timings.push(now - last);
      last = now;
    }
    frameMetrics[kind] = {frames: timings.length, medianMs: round(quantile(timings, 0.5)), p95Ms: round(quantile(timings, 0.95))};
    const matrix = controls[kind].reduce((rows, control) => rows.flatMap(row => [control.min, control.max].map(value => ({...row, [control.key]: value}))), [{}]);
    corners[kind] = [];
    for (const params of matrix) {
      try {
        corners[kind].push(await regenerateAndRender(kind, params));
      } catch (error) {
        corners[kind].push({params, error: error.message});
      }
    }
  }
  const context = renderer.getContext();
  const debug = context.getExtension("WEBGL_debug_renderer_info");
  return {
    browser: navigator.userAgent, gpu: debug ? context.getParameter(debug.UNMASKED_RENDERER_WEBGL) : context.getParameter(context.RENDERER),
    resolution: [960,540], methodology: "One worker and WASM instance, isolated fresh session per job. First scaffold cold; 12 sequential warm mixed parameter attempts per recipe; parse and GPU submit measured separately; default 35 frame intervals sampled.",
    cold, samples, corners, frameMetrics,
  };
};
</script>`;

const server = createServer(async (req, res) => {
  try {
    const path = new URL(req.url, "http://localhost").pathname;
    if (path === "/sculta-lab/bench.html") {
      res.writeHead(200, {"content-type": "text/html"});
      return res.end(pageHtml);
    }
    const isThree = path.startsWith("/sculta-lab/three/");
    const base = isThree ? three : root;
    const rel = path.slice(isThree ? "/sculta-lab/three/".length : "/sculta-lab/".length);
    const file = resolve(base, rel);
    if (!file.startsWith(base.endsWith(sep) ? base : base + sep)) throw new Error("Path does not exist");
    res.writeHead(200, {"content-type": types[extname(file)] || "application/octet-stream"});
    res.end(await readFile(file));
  } catch {
    if (!res.headersSent) res.writeHead(404);
    res.end("Not found");
  }
});

await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
let browser;
try {
  browser = await chromium.launch({
    executablePath: await serverChromium.executablePath(),
    headless: true,
    args: [...serverChromium.args, "--enable-unsafe-swiftshader"],
  });
  const page = await browser.newPage();
  page.on("pageerror", error => console.error(error));
  await page.goto("http://127.0.0.1:" + server.address().port + "/sculta-lab/bench.html");
  await page.waitForFunction(() => Boolean(window.runBenchmark), {timeout: 15000});
  const result = await page.evaluate(() => window.runBenchmark());
  result.machine = {platform: platform(), release: release(), arch: arch(), cpu: cpus()[0]?.model, logicalCpus: cpus().length};
  await writeFile(output, JSON.stringify(result, null, 2) + "\n");
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
