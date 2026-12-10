#!/usr/bin/env node
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const [executablePath, report] = process.argv.slice(2);
assert(executablePath && report, 'usage: browser-smoke.mjs CHROMIUM REPORT.json');
const publicRoot = fileURLToPath(new URL('../../public/', import.meta.url));
const page = `<!doctype html>
<meta charset="utf-8">
<title>Companion-engine WebGL verification</title>
<pre id="output">PENDING</pre>
<script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.min.js"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from '/vendor/three/examples/jsm/loaders/GLTFLoader.js';
const result = document.getElementById('output');
try {
  const loader = new GLTFLoader();
  const [instrument, environment] = await Promise.all([
    loader.loadAsync('/assets/ecosystem/orrery.glb'),
    loader.loadAsync('/assets/ecosystem/observatory.glb'),
  ]);
  const mesh = instrument.scene;
  let hiddenCollisionMeshes = 0;
  mesh.traverse((part) => {
    if (part.name.startsWith('UCX_')) {
      part.visible = false;
      hiddenCollisionMeshes++;
    }
  });
  const pointer = mesh.getObjectByName('rotor_pointer');
  const base = mesh.getObjectByName('base');
  const start = pointer.quaternion.clone();
  const baseStart = base.quaternion.clone();
  const mixer = new THREE.AnimationMixer(mesh);
  mixer.clipAction(instrument.animations[0]).play();
  mixer.setTime(1);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#151b26');
  scene.add(mesh, environment.scene, new THREE.HemisphereLight(0xced9ee, 0xdcbba5, 2.7));
  const key = new THREE.DirectionalLight(0xfff6e0, 3.5);
  key.position.set(2, 4, 1);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 30);
  camera.position.set(1.9, 1.7, 1.9);
  camera.lookAt(0, 0, 0);
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(512, 512);
  document.body.append(renderer.domElement);
  renderer.render(scene, camera);
  let environmentMeshes = 0;
  environment.scene.traverse((node) => { if (node.isMesh) environmentMeshes++; });
  result.textContent = JSON.stringify({
    clip: instrument.animations[0].name,
    duration_s: instrument.animations[0].duration,
    pointer_angle_change_rad: start.angleTo(pointer.quaternion),
    static_base_delta_rad: baseStart.angleTo(base.quaternion),
    hidden_collision_meshes: hiddenCollisionMeshes,
    environment_meshes: environmentMeshes,
    draw_calls: renderer.info.render.calls,
    triangles_drawn: renderer.info.render.triangles,
    renderer: renderer.getContext().getParameter(renderer.getContext().VERSION),
  });
} catch (error) {
  result.textContent = JSON.stringify({error: error.message});
}
</script>`;

const contentType = { '.js': 'text/javascript', '.glb': 'model/gltf-binary' };
const server = createServer(async (req, res) => {
  if (req.url === '/') {
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end(page);
    return;
  }
  try {
    const path = resolve(publicRoot, '.' + new URL(req.url, 'http://localhost').pathname);
    assert(path.startsWith(publicRoot), 'outside public directory');
    const extension = path.slice(path.lastIndexOf('.'));
    const bytes = await readFile(path);
    res.writeHead(200, { 'Content-Type': contentType[extension] ?? 'application/octet-stream' });
    res.end(bytes);
  } catch {
    res.writeHead(404);
    res.end();
  }
});
let browser;
try {
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  browser = await chromium.launch({
    executablePath,
    headless: true,
    args: [
      '--no-sandbox', '--disable-dev-shm-usage', '--disable-setuid-sandbox',
      '--no-zygote', '--single-process', '--in-process-gpu', '--ignore-gpu-blocklist',
      '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    ],
    timeout: 15000,
  });
  const tab = await browser.newPage();
  await tab.goto(`http://127.0.0.1:${server.address().port}/`);
  await tab.waitForFunction(() => document.getElementById('output').textContent !== 'PENDING', { timeout: 15000 });
  const data = JSON.parse(await tab.locator('#output').textContent());
  assert(!data.error, data.error);
  assert(data.pointer_angle_change_rad > 0.2, 'pointer failed to rotate');
  assert(data.static_base_delta_rad < 0.001, 'base moved');
  assert.equal(data.hidden_collision_meshes, 8);
  assert(data.environment_meshes >= 7 && data.draw_calls >= 12, JSON.stringify(data));
  await writeFile(report, JSON.stringify(data, null, 2) + '\n');
  console.log(data);
} finally {
  await browser?.close();
  server.close();
}
