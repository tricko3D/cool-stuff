import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const query = new URLSearchParams(location.search);
const level = query.get("lod") ?? "0";
const decals = query.get("decals") ?? "sig";
const report = document.querySelector("#report");

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(devicePixelRatio);
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 1.5;
document.body.append(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2b2d31);
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.02).texture;
const key = new THREE.DirectionalLight(0xfff3e6, 3);
key.position.set(-0.4, 1.2, 1);
scene.add(key);

const camera = new THREE.PerspectiveCamera(Number(query.get("fov") ?? 20), innerWidth / innerHeight, 0.01, 20);
const target = new THREE.Vector3(Number(query.get("x") ?? 0.078), Number(query.get("y") ?? -0.045), 0);
const yaw = THREE.MathUtils.degToRad(Number(query.get("yaw") ?? 205));
const distance = Number(query.get("distance") ?? 1.7);
camera.position.set(Math.sin(yaw) * distance, 0.18 * distance, Math.cos(yaw) * distance).add(target);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.copy(target);
controls.update();

const textures = new KTX2Loader().setTranscoderPath("/qa/three_load/node_modules/three/examples/jsm/libs/basis/").detectSupport(renderer);
const loader = new GLTFLoader().setKTX2Loader(textures);
const started = performance.now();

try {
  const { scene: weapon } = await loader.loadAsync(`/assets/mpx_lod${level}.glb`);
  scene.add(weapon);
  if (decals !== "sig") {
    const material = weapon.getObjectByName("decal_roundel_left").material;
    const [map, orm, normalMap] = await Promise.all(
      ["albedo", "orm", "normal"].map((kind) => textures.loadAsync(`/assets/textures/decals_${decals}_${kind}.ktx2`)),
    );
    map.colorSpace = THREE.SRGBColorSpace;
    Object.assign(material, { map, normalMap, aoMap: orm, roughnessMap: orm, metalnessMap: orm });
  }
  await renderer.compileAsync(scene, camera);
  const loadedIn = performance.now() - started;
  const context = renderer.getContext();
  const pixel = new Uint8Array(4);
  const renderAndWait = () => {
    const begun = performance.now();
    renderer.render(scene, camera);
    context.readPixels(0, 0, 1, 1, context.RGBA, context.UNSIGNED_BYTE, pixel);
    return performance.now() - begun;
  };
  for (let warmup = 0; warmup < 10; warmup += 1) renderAndWait();
  const times = Array.from({ length: 60 }, renderAndWait).sort((a, b) => a - b);
  window.assetReport = {
    level, decals, loadedMs: Math.round(loadedIn), triangles: renderer.info.render.triangles, calls: renderer.info.render.calls,
    renderMedianMs: Number(times[30].toFixed(2)), renderP95Ms: Number(times[57].toFixed(2)),
    pixels: [context.drawingBufferWidth, context.drawingBufferHeight], webgl: context.getParameter(context.VERSION),
  };
  report.textContent = JSON.stringify(window.assetReport, null, 1);
  renderer.setAnimationLoop(() => renderer.render(scene, camera));
} catch (error) {
  window.assetReport = { failed: String(error) };
  report.textContent = String(error);
}
