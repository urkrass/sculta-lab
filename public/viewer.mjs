import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

function floorGrid() {
  const vertices = [];
  const add = (x, z) => vertices.push(x, 0, z);
  for (const radius of [.75, 1.15, 1.65, 2.25, 3]) {
    for (let i = 0; i < 96; i++) {
      for (const step of [i, i + 1]) {
        const angle = step * Math.PI / 48;
        add(radius * Math.cos(angle), radius * Math.sin(angle));
      }
    }
  }
  for (let i = 0; i < 8; i++) {
    const angle = i * Math.PI / 4;
    add(0, 0);
    add(3 * Math.cos(angle), 3 * Math.sin(angle));
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  return new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({
    color: 0xb8ccad, transparent: true, opacity: .24
  }));
}

export function createViewer(container) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.45;
  renderer.localClippingEnabled = true;
  renderer.domElement.setAttribute('aria-label', '3D model viewport');
  container.prepend(renderer.domElement);

  const scene = new THREE.Scene();
  // The transmission pass samples the scene background, independently of CSS.
  const backdrop = document.createElement('canvas');
  backdrop.width = backdrop.height = 256;
  const paint = backdrop.getContext('2d');
  const fade = paint.createRadialGradient(128, 136, 10, 128, 136, 174);
  fade.addColorStop(0, '#252e2a');
  fade.addColorStop(1, '#151a19');
  paint.fillStyle = fade;
  paint.fillRect(0, 0, 256, 256);
  scene.background = new THREE.CanvasTexture(backdrop);
  scene.background.colorSpace = THREE.SRGBColorSpace;
  const camera = new THREE.PerspectiveCamera(34, 1, .02, 70);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.minDistance = 1.35;
  controls.maxDistance = 15;
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(room, .025).texture;
  scene.environmentIntensity = .7;
  room.dispose();
  pmrem.dispose();

  scene.add(new THREE.HemisphereLight(0xe5f2e8, 0x424c3c, 2.05));
  const key = new THREE.DirectionalLight(0xe7fff3, 3.4);
  key.position.set(3, 4, 6);
  const rim = new THREE.DirectionalLight(0xc7e6fa, 4);
  rim.position.set(-4, 3, -3);
  scene.add(key, rim);
  const grid = floorGrid();
  grid.scale.setScalar(.81);
  scene.add(grid);
  const holder = new THREE.Group();
  scene.add(holder);
  const loader = new GLTFLoader();
  const plane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  let model;
  let modelMaterials = [];
  let mixer;
  let motion = false;
  let motionOrigin = 0;
  let animatedGears = [];
  let pose = 'oblique';
  let depthLimits = [-1, 1];
  let loadNumber = 0;
  let lastFrame = performance.now();

  function resetView() {
    controls.target.set(0, -.02, 0);
    const distance = camera.aspect < .8 ? 6.5 : 5.2;
    const vector = pose === 'front' ? [.38, .13, 1] : [.74, .47, 1];
    camera.position.set(...vector).normalize().multiplyScalar(distance);
    controls.update();
  }

  new ResizeObserver(() => {
    const { clientWidth, clientHeight } = container;
    if (!clientWidth || !clientHeight) return;
    camera.aspect = clientWidth / clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(clientWidth, clientHeight, false);
  }).observe(container);

  function clear() {
    if (!model) return;
    mixer?.stopAllAction();
    mixer?.uncacheRoot(model);
    holder.remove(model);
    const geometries = new Set();
    model.traverse(child => {
      if (child.geometry) geometries.add(child.geometry);
    });
    for (const geometry of geometries) geometry.dispose();
    for (const material of modelMaterials) material.dispose();
    modelMaterials = [];
    model = undefined;
    mixer = undefined;
    animatedGears = [];
  }

  function prepGearAnimation() {
    for (const [name, x, turnRatio] of [['pinion', 0, 1], ['wheel', .0325, -.625]]) {
      const part = model.getObjectByName(name);
      if (!part?.parent) continue;
      const pivot = new THREE.Group();
      pivot.position.set(x, 0, 0);
      part.parent.add(pivot);
      model.updateMatrixWorld(true);
      pivot.attach(part);
      animatedGears.push({ pivot, turnRatio });
    }
  }

  async function load(source, options = {}) {
    const job = ++loadNumber;
    const gltf = typeof source === 'string'
      ? await loader.loadAsync(source)
      : await loader.parseAsync(source.buffer.slice(source.byteOffset, source.byteOffset + source.byteLength), '');
    if (options.environment) {
      const environment = await loader.loadAsync(options.environment);
      gltf.scene.add(environment.scene);
    }
    if (job !== loadNumber) return false;
    clear();
    model = gltf.scene;
    model.traverse(child => {
      if (/^UCX_/i.test(child.name)) child.visible = false;
      if (child.isMesh) {
        child.material = child.material.clone();
        modelMaterials.push(child.material);
      }
    });
    holder.position.set(0, 0, 0);
    holder.scale.setScalar(1);
    holder.add(model);
    if (options.gears) prepGearAnimation();
    const bounds = new THREE.Box3();
    model.updateMatrixWorld(true);
    model.traverse(child => {
      if (!child.isMesh || !child.visible) return;
      child.geometry.computeBoundingBox();
      bounds.union(child.geometry.boundingBox.clone().applyMatrix4(child.matrixWorld));
    });
    if (bounds.isEmpty()) {
      clear();
      throw new Error('The exported scene has no visible mesh.');
    }
    const center = bounds.getCenter(new THREE.Vector3());
    const size = bounds.getSize(new THREE.Vector3());
    const scale = 2.5 / Math.max(size.x, size.y, size.z, 1e-6);
    holder.scale.setScalar(scale);
    holder.position.copy(center.multiplyScalar(-scale));
    grid.position.y = -size.y * scale / 2 - .07;
    depthLimits = [-size.z * scale / 2, size.z * scale / 2];
    pose = options.pose ?? 'oblique';
    if (options.refit ?? true) resetView();

    if (gltf.animations.length) {
      mixer = new THREE.AnimationMixer(model);
      mixer.clipAction(gltf.animations[0]).play();
    }
    return true;
  }

  function appearance(wireframe, clipped, fraction) {
    plane.constant = THREE.MathUtils.lerp(...depthLimits, fraction);
    for (const material of modelMaterials) {
      material.clippingPlanes = clipped ? [plane] : [];
      material.wireframe = wireframe;
    }
  }

  function animate(enabled) {
    if (enabled && !motion) motionOrigin = performance.now();
    motion = enabled;
    if (!motion) {
      for (const { pivot } of animatedGears) pivot.rotation.y = 0;
      mixer?.setTime(0);
    }
  }

  renderer.setAnimationLoop(now => {
    const delta = Math.min(.1, (now - lastFrame) / 1000);
    lastFrame = now;
    if (!container.clientHeight || !model) return;
    if (mixer && motion) mixer.update(delta);
    if (motion) {
      for (const { pivot, turnRatio } of animatedGears) {
        pivot.rotation.y = (now - motionOrigin) * .001 * turnRatio;
      }
    }
    controls.update();
    renderer.render(scene, camera);
  });
  return {
    load, appearance, animate, resetView, canvas: renderer.domElement,
    cancel() { loadNumber++; },
    triangles() { return renderer.info.render.triangles; }
  };
}
