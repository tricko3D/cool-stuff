import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";

export const FLOOR_Y = -0.3;
const BACKGROUND = 0x0d0f12;
const PANEL_WIDTH = 248;
const WIDE_SCREEN = 820;
const MAX_PIXEL_RATIO = 1.75;
const SLOW_FRAME_MS = 18.5;
const MIN_PIXEL_RATIO = 1;

const SOFTBOXES = [
  { size: [3.6, 1.5], position: [0.2, 2.5, 1.2], strength: 9, tint: 0xffffff },
  { size: [3.6, 1.5], position: [-0.2, 2.5, -1.2], strength: 8, tint: 0xf4f7ff },
  { size: [0.8, 2.6], position: [3.0, 0.7, 1.4], strength: 9, tint: 0xffe6cc },
  { size: [0.8, 2.6], position: [-3.0, 0.7, -1.4], strength: 9, tint: 0xffe6cc },
  { size: [0.8, 2.6], position: [-3.0, 0.7, 1.4], strength: 7, tint: 0xcfe0ff },
  { size: [0.8, 2.6], position: [3.0, 0.7, -1.4], strength: 7, tint: 0xcfe0ff },
  { size: [2.8, 0.3], position: [0.4, 0.5, 3.3], strength: 6, tint: 0xffffff },
  { size: [2.8, 0.3], position: [-0.4, 0.5, -3.3], strength: 6, tint: 0xffffff },
];

function studioEnvironment(renderer) {
  const room = new THREE.Scene();
  room.background = new THREE.Color(0x050506);
  room.add(new THREE.Mesh(new THREE.BoxGeometry(9, 6, 9), new THREE.MeshBasicMaterial({ color: 0x0c0d0f, side: THREE.BackSide })));
  for (const { size, position, strength, tint } of SOFTBOXES) {
    const box = new THREE.Mesh(new THREE.PlaneGeometry(...size), new THREE.MeshBasicMaterial({ color: new THREE.Color(tint).multiplyScalar(strength), side: THREE.DoubleSide }));
    box.position.set(...position);
    box.lookAt(0, 0, 0);
    room.add(box);
  }
  const generator = new THREE.PMREMGenerator(renderer);
  const { texture } = generator.fromScene(room, 0.015);
  generator.dispose();
  return texture;
}

function floor() {
  const material = new THREE.MeshPhysicalMaterial({ color: 0x14161a, roughness: 1, metalness: 0, specularIntensity: 0 });
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 floorPosition;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nfloorPosition = (modelMatrix * vec4(position, 1.0)).xyz;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 floorPosition;\nuniform vec3 backdrop;")
      .replace("#include <opaque_fragment>", "#include <opaque_fragment>\ngl_FragColor.rgb = mix(gl_FragColor.rgb, backdrop, smoothstep(0.35, 2.4, length(floorPosition.xz - vec2(0.08, 0.0))));");
    shader.uniforms.backdrop = { value: new THREE.Color(BACKGROUND) };
  };
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(12, 64), material);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = FLOOR_Y;
  mesh.receiveShadow = true;
  return mesh;
}

export class Stage {
  constructor(container, rendererOptions = {}) {
    this.renderer = new THREE.WebGLRenderer({ antialias: false, stencil: true, powerPreference: "high-performance", ...rendererOptions });
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.3;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.localClippingEnabled = true;
    this.renderer.info.autoReset = false;
    container.append(this.renderer.domElement);
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(BACKGROUND);
    this.scene.environment = studioEnvironment(this.renderer);
    this.scene.environmentIntensity = 0.85;
    this.scene.add(floor(), this.keyLight());
    this.camera = new THREE.PerspectiveCamera(24, 1, 0.02, 30);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.09, minDistance: 0.16, maxDistance: 4, maxPolarAngle: 1.72, zoomToCursor: true });
    this.composer = new EffectComposer(this.renderer, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, stencilBuffer: true }));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.22, 0.5, 6);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.pixelRatio = Math.min(devicePixelRatio, MAX_PIXEL_RATIO);
    this.flight = null;
    this.resize();
    addEventListener("resize", () => this.resize());
  }

  keyLight() {
    const light = new THREE.DirectionalLight(0xfff4e8, 3.6);
    light.position.set(-0.5, 1.9, 1.1);
    light.target.position.set(0.08, 0, 0);
    light.castShadow = true;
    light.shadow.mapSize.set(2048, 2048);
    light.shadow.radius = 5;
    light.shadow.bias = -0.0002;
    light.shadow.normalBias = 0.0012;
    Object.assign(light.shadow.camera, { left: -0.75, right: 0.75, top: 0.55, bottom: -0.55, near: 0.5, far: 3.6 });
    const group = new THREE.Group();
    group.add(light, light.target);
    return group;
  }

  resize() {
    const { innerWidth: width, innerHeight: height } = window;
    this.renderer.setPixelRatio(this.pixelRatio);
    this.renderer.setSize(width, height);
    this.composer.setPixelRatio(this.pixelRatio);
    this.composer.setSize(width, height);
    this.bloom.setSize(width / 2, height / 2);
    this.camera.aspect = width / height;
    if (width > WIDE_SCREEN) this.camera.setViewOffset(width, height, PANEL_WIDTH / 2, height * 0.02, width, height);
    else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }

  adaptTo(frameMs) {
    const wanted = frameMs > SLOW_FRAME_MS ? this.pixelRatio - 0.25 : this.pixelRatio;
    const ratio = Math.max(Math.min(wanted, MAX_PIXEL_RATIO), MIN_PIXEL_RATIO);
    if (ratio === this.pixelRatio) return;
    this.pixelRatio = ratio;
    this.resize();
  }

  view({ yaw, pitch, distance, target }, seconds = 0.9) {
    const fit = Math.max(1, 1.62 / (this.camera.aspect * (innerWidth > WIDE_SCREEN ? 1 - PANEL_WIDTH / innerWidth : 1)));
    const [turn, rise] = [yaw, pitch].map(THREE.MathUtils.degToRad);
    const focus = new THREE.Vector3(...target);
    const position = new THREE.Vector3(Math.sin(turn) * Math.cos(rise), Math.sin(rise), Math.cos(turn) * Math.cos(rise)).multiplyScalar(distance * fit).add(focus);
    this.flight = { from: this.camera.position.clone(), to: position, targetFrom: this.controls.target.clone(), targetTo: focus, share: 0, seconds };
  }

  update(seconds) {
    if (this.flight) {
      const { flight } = this;
      flight.share = flight.seconds ? Math.min(flight.share + seconds / flight.seconds, 1) : 1;
      const eased = flight.share * flight.share * (3 - 2 * flight.share);
      const from = new THREE.Spherical().setFromVector3(flight.from.clone().sub(flight.targetFrom));
      const to = new THREE.Spherical().setFromVector3(flight.to.clone().sub(flight.targetTo));
      const turn = Math.atan2(Math.sin(to.theta - from.theta), Math.cos(to.theta - from.theta));
      const between = new THREE.Spherical(THREE.MathUtils.lerp(from.radius, to.radius, eased), THREE.MathUtils.lerp(from.phi, to.phi, eased), from.theta + turn * eased);
      this.controls.target.lerpVectors(flight.targetFrom, flight.targetTo, eased);
      this.camera.position.setFromSpherical(between).add(this.controls.target);
      if (flight.share === 1) this.flight = null;
    }
    this.controls.update();
  }

  render() {
    this.renderer.info.reset();
    this.composer.render();
  }
}
