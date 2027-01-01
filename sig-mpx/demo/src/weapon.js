import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";

import { CUT_PARTS, DECAL_PARENTS, DEFAULT_DECAL_PARENT, EXPLODED_MM, HIDDEN_WHEN_CUT, XRAY_SHELL } from "./catalogue.js";

const MM = 0.001;
const ROUND_PITCH = 5.25;
const ROUND_LENGTH = 29.69;
const HEAD_TO_FACE = 1.4;
const TOP_ROUND_Z = -13.6;
const LIVE_CAPACITY = 40;
const SPRING_TURNS = 34;
const MAGAZINE_SPRING_TURNS = 11;
const CUT_COLOUR = 0x51231b;
const HANDGUARD_FRONT_X = 372;
const BURIED_LIGHT = 0.16;
const FULL_TEXTURE = /textures\/((?:upper|lower|furniture)_)/;
const LOADED_FILES = 20;
const SMOKED_OPACITY = 0.62;
const HIGHLIGHT = new THREE.Color(0x3a6ea8);

export const toView = (x, y, z) => new THREE.Vector3(x * MM, z * MM, -y * MM);
const axisToView = ([x, y, z]) => new THREE.Vector3(x, z, -y);
const smooth = (value) => value * value * (3 - 2 * value);
const clamp = (value) => Math.min(Math.max(value, 0), 1);

function hinge(joint, degrees, target = new THREE.Matrix4()) {
  const pivot = toView(...joint.origin_mm);
  return target.makeRotationAxis(axisToView(joint.axis), THREE.MathUtils.degToRad(degrees)).setPosition(0, 0, 0)
    .multiply(new THREE.Matrix4().makeTranslation(pivot.clone().negate())).premultiply(new THREE.Matrix4().makeTranslation(pivot));
}

function slide(joint, millimetres, target = new THREE.Matrix4()) {
  return target.makeTranslation(axisToView(joint.axis).multiplyScalar(millimetres * MM));
}

class Helix extends THREE.Curve {
  constructor(turns, radius) {
    super();
    Object.assign(this, { turns, radius });
  }

  getPoint(share, target = new THREE.Vector3()) {
    const angle = share * this.turns * Math.PI * 2;
    return target.set(share, Math.cos(angle) * this.radius, Math.sin(angle) * this.radius);
  }
}

const BURIED_BY = {
  inside: "1.0",
  barrel: `1.0 - smoothstep(${(HANDGUARD_FRONT_X - 25).toFixed(1)}, ${HANDGUARD_FRONT_X.toFixed(1)}, partPosition.x)`,
  housing: "smoothstep(0.1, -0.5, dot(normalize(partNormal.yz), normalize(partPosition.yz - vec2(2.0, 0.0)))) * (1.0 - smoothstep(19.0, 20.5, length(partPosition.yz - vec2(2.0, 0.0))))",
};
const HOUSINGS = new Set(["upper_receiver", "handguard", "lower_receiver"]);

function shadeBuried(material, amount, rule) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.buriedAmount = amount;
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 partPosition;\nvarying vec3 partNormal;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\npartPosition = position;\npartNormal = normal;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 partPosition;\nvarying vec3 partNormal;\nuniform float buriedAmount;")
      .replace("#include <aomap_fragment>", `#include <aomap_fragment>\nfloat buried = mix(1.0, ${BURIED_LIGHT.toFixed(2)}, buriedAmount * clamp(${BURIED_BY[rule]}, 0.0, 1.0));\nreflectedLight.indirectDiffuse *= buried;\nreflectedLight.indirectSpecular *= buried;`);
  };
  material.customProgramCacheKey = () => `buried-${rule}`;
}

export class Weapon {
  static async load(renderer, onProgress) {
    const manager = new THREE.LoadingManager();
    manager.onProgress = (url, loaded, total) => onProgress(loaded, Math.max(total, LOADED_FILES));
    if (matchMedia("(pointer: coarse)").matches) manager.setURLModifier((url) => url.replace(FULL_TEXTURE, "textures/half/$1"));
    const textures = new KTX2Loader(manager).setTranscoderPath("three/examples/jsm/libs/basis/").detectSupport(renderer);
    const loader = new GLTFLoader(manager).setKTX2Loader(textures);
    const [exterior, internals, joints, albedo, orm] = await Promise.all([
      loader.loadAsync("assets/mpx_lod0.glb"),
      loader.loadAsync("assets/mpx_internals.glb"),
      fetch("assets/joints.json").then((response) => response.json()),
      textures.loadAsync("assets/textures/internals_albedo.ktx2"),
      textures.loadAsync("assets/textures/internals_orm.ktx2"),
    ]);
    albedo.colorSpace = THREE.SRGBColorSpace;
    const inner = new THREE.MeshStandardMaterial({ map: albedo, roughnessMap: orm, metalnessMap: orm, aoMap: orm, metalness: 1, roughness: 1 });
    return new Weapon(joints, exterior.scene, internals.scene, inner);
  }

  constructor(joints, exterior, internals, innerMaterial) {
    this.joints = joints.joints;
    this.feedPath = joints.feed_path;
    this.feedColumn = joints.feed_column_y_mm;
    this.chamberHead = joints.chamber_head_x_mm;
    this.root = new THREE.Group();
    this.parts = new Map();
    this.attachments = [];
    this.buriedAmount = { value: 1 };
    this.exploded = 0;
    this.mode = "solid";
    this.recoil = { back: 0, backSpeed: 0, pitch: 0, pitchSpeed: 0 };
    this.jointOf = Object.fromEntries(Object.entries(this.joints).flatMap(([name, joint]) => joint.parts.map((part) => [part, name])));
    this.adopt(exterior);
    this.adopt(internals, innerMaterial);
    this.springMetal = new THREE.MeshStandardMaterial({ color: 0x8a7a63, metalness: 1, roughness: 0.32 });
    this.addSprings(joints.recoil_springs);
    this.addMagazineSpring();
    this.addCutPlane();
  }

  adopt(source, material) {
    const meshes = [];
    source.traverse((node) => node.isMesh && meshes.push(node));
    for (const mesh of meshes) {
      const name = mesh.name || mesh.parent.name;
      if (name.startsWith("rounds_")) {
        this[name] = { geometry: mesh.geometry, material: mesh.material };
        continue;
      }
      if (name.startsWith("decal_")) {
        mesh.removeFromParent();
        mesh.matrixAutoUpdate = false;
        mesh.renderOrder = 3;
        this.attachments.push({ mesh, parent: DECAL_PARENTS[name] ?? DEFAULT_DECAL_PARENT });
        this.root.add(mesh);
        continue;
      }
      mesh.removeFromParent();
      mesh.name = name;
      mesh.material = (material ?? mesh.material).clone();
      if (name === "feed_lips") mesh.material = new THREE.MeshPhysicalMaterial({ color: 0x24211d, roughness: 0.28, transparent: true, opacity: 0.72 });
      if (name === "magazine") Object.assign(mesh.material, { transmission: 0, thickness: 0, transparent: true, opacity: SMOKED_OPACITY, color: new THREE.Color(0x4a443c) });
      const isInside = Boolean(material) && name !== "charging_bar";
      if (isInside || name === "barrel" || HOUSINGS.has(name)) shadeBuried(mesh.material, this.buriedAmount, isInside ? "inside" : name === "barrel" ? "barrel" : "housing");
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      mesh.userData.solid = mesh.material;
      mesh.geometry.computeBoundingBox();
      this.parts.set(name, { name, mesh, matrix: new THREE.Matrix4(), centre: mesh.geometry.boundingBox.getCenter(new THREE.Vector3()) });
      this.root.add(mesh);
    }
  }

  addSprings({ x_mm: [start], yz_mm: [y, z], rod_radius_mm: rod }) {
    const geometry = new THREE.TubeGeometry(new Helix(SPRING_TURNS, 1), SPRING_TURNS * 14, 0.19, 6);
    this.springs = [-1, 1].map((side) => {
      const mesh = new THREE.Mesh(geometry, this.springMetal);
      mesh.matrixAutoUpdate = false;
      mesh.castShadow = true;
      this.root.add(mesh);
      return { mesh, origin: toView(start, y * side, z), start, radius: (rod + 0.75) * MM };
    });
  }

  addMagazineSpring() {
    const segments = MAGAZINE_SPRING_TURNS * 16;
    const flat = new THREE.CatmullRomCurve3([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]);
    this.magazineSpring = new THREE.Mesh(new THREE.TubeGeometry(flat, segments, 0.0006, 5), this.springMetal);
    this.magazineSpring.matrixAutoUpdate = false;
    this.magazineSpring.frustumCulled = false;
    this.magazineSpring.userData.segments = segments;
    this.root.add(this.magazineSpring);
  }

  addCutPlane() {
    this.cutPlane = new THREE.Plane(new THREE.Vector3(0, 0, 1), 0);
    this.stencils = new THREE.Group();
    this.stencils.visible = false;
    const counting = (side, operation) => new THREE.MeshBasicMaterial({
      side, colorWrite: false, depthWrite: false, depthTest: false, clippingPlanes: [this.cutPlane], stencilWrite: true, stencilFunc: THREE.AlwaysStencilFunc,
      stencilFail: operation, stencilZFail: operation, stencilZPass: operation,
    });
    const counters = [counting(THREE.BackSide, THREE.IncrementWrapStencilOp), counting(THREE.FrontSide, THREE.DecrementWrapStencilOp)];
    this.cutCopies = CUT_PARTS.flatMap((name) => counters.map((material) => {
      const copy = new THREE.Mesh(this.parts.get(name).mesh.geometry, material);
      copy.matrixAutoUpdate = false;
      copy.renderOrder = 1;
      this.stencils.add(copy);
      return { copy, name };
    }));
    const cap = new THREE.Mesh(
      new THREE.PlaneGeometry(3, 2),
      new THREE.MeshStandardMaterial({ color: CUT_COLOUR, metalness: 0, roughness: 0.8, side: THREE.DoubleSide, stencilWrite: true, stencilRef: 0, stencilFunc: THREE.NotEqualStencilFunc, stencilFail: THREE.ReplaceStencilOp, stencilZFail: THREE.ReplaceStencilOp, stencilZPass: THREE.ReplaceStencilOp }),
    );
    cap.renderOrder = 1.1;
    cap.rotation.y = Math.PI;
    this.stencils.add(cap);
    this.root.add(this.stencils);
  }

  setMode(mode) {
    this.mode = mode;
    const shell = new Set(mode === "xray" ? XRAY_SHELL : []);
    const cut = new Set(mode === "cutaway" ? CUT_PARTS : []);
    const hidden = new Set(mode === "cutaway" ? HIDDEN_WHEN_CUT : []);
    for (const { name, mesh } of this.parts.values()) {
      mesh.visible = !hidden.has(name);
      mesh.castShadow = !shell.has(name);
      mesh.renderOrder = shell.has(name) || (mesh.userData.solid.transparent && mode === "solid") ? 4 : 2;
      mesh.material = shell.has(name) ? this.ghost(mesh) : cut.has(name) ? this.sliced(mesh) : mesh.userData.solid;
    }
    for (const { mesh } of this.attachments) mesh.visible = mode === "solid";
    this.stencils.visible = mode === "cutaway";
  }

  ghost(mesh) {
    mesh.userData.ghost ??= new THREE.MeshPhysicalMaterial({
      color: 0x7fa6c9, metalness: 0, roughness: 0.25, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.FrontSide,
    });
    mesh.userData.ghost.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace("#include <opaque_fragment>", "float rim = pow(1.0 - abs(dot(normalize(normal), normalize(vViewPosition))), 2.2);\ndiffuseColor.a = 0.035 + 0.42 * rim;\noutgoingLight = mix(outgoingLight * 0.5, vec3(0.30, 0.46, 0.62), rim);\n#include <opaque_fragment>");
    };
    return mesh.userData.ghost;
  }

  sliced(mesh) {
    if (!mesh.userData.sliced) {
      const { solid } = mesh.userData;
      const base = solid.transparent ? new THREE.MeshStandardMaterial({ color: 0x1c1a17, roughness: 0.35 }) : solid.clone();
      mesh.userData.sliced = Object.assign(base, { clippingPlanes: [this.cutPlane], clipShadows: true, side: THREE.DoubleSide, transparent: false, opacity: 1 });
    }
    return mesh.userData.sliced;
  }

  shade() {
    this.buriedAmount.value = this.mode === "solid" ? 1 - clamp(this.exploded * 2) : 0;
  }

  highlight(name) {
    for (const part of this.parts.values()) {
      const { emissive } = part.mesh.material;
      if (!emissive) continue;
      emissive.copy(part.name === name ? HIGHLIGHT : emissive.set(0));
      part.mesh.material.emissiveIntensity = part.name === name ? 0.35 : 0;
    }
  }

  kick() {
    this.recoil.backSpeed += 0.42;
    this.recoil.pitchSpeed += 0.62;
  }

  shake(amount) {
    this.recoil.backSpeed += amount;
  }

  settle(seconds) {
    const { recoil } = this;
    const steps = Math.max(1, Math.ceil(seconds / 0.002));
    for (let step = 0, h = seconds / steps; step < steps; step += 1) {
      recoil.backSpeed += (-recoil.back * 5200 - recoil.backSpeed * 62) * h;
      recoil.back += recoil.backSpeed * h;
      recoil.pitchSpeed += (-recoil.pitch * 1500 - recoil.pitchSpeed * 40) * h;
      recoil.pitch += recoil.pitchSpeed * h;
    }
    this.root.position.set(-recoil.back, recoil.pitch * 0.02, 0);
    this.root.rotation.z = recoil.pitch;
    this.root.updateMatrixWorld();
    this.cutPlane.set(new THREE.Vector3(0, 0, 1), 0).applyMatrix4(this.root.matrixWorld);
  }

  jointMatrices(sim) {
    const { joints } = this;
    const { carrier, hammer, trigger, handle, selector, stop, cover, magazine, stock } = sim;
    const unlocked = Math.min(carrier.travel / joints.bolt.unlock_travel_mm, 1);
    const stockLift = slide(joints.stock_lift, stock.lift).multiply(hinge(joints.stock_fold, smooth(stock.fold) * joints.stock_fold.limits_deg[1]));
    return {
      carrier: slide(joints.carrier, carrier.travel),
      bolt: slide(joints.bolt, sim.boltTravel).multiply(new THREE.Matrix4().makeRotationX(THREE.MathUtils.degToRad(-joints.bolt.unlock_deg * unlocked))),
      gas_piston: slide(joints.gas_piston, Math.min(carrier.travel, joints.gas_piston.limits_mm[1])),
      charging_handle: slide(joints.charging_handle, handle.travel),
      hammer: hinge(joints.hammer, hammer.angle),
      trigger: hinge(joints.trigger, trigger.pull * joints.trigger.limits_deg[1]),
      bolt_stop: slide(joints.bolt_stop, stop.rise * joints.bolt_stop.limits_mm[1]),
      dust_cover: hinge(joints.dust_cover, smooth(cover.angle) * joints.dust_cover.limits_deg[1]),
      selector: hinge(joints.selector, selector.angle),
      magazine: slide(joints.magazine, magazine?.slide ?? 0),
      stock_fold: stockLift,
      stock_slide: stockLift.clone().multiply(slide(joints.stock_slide, stock.slide)),
    };
  }

  explosion(name, target = new THREE.Matrix4()) {
    const offset = EXPLODED_MM[name] ?? [0, 0, 0];
    return target.makeTranslation(toView(...offset).multiplyScalar(smooth(clamp(this.exploded))));
  }

  pressed(sim) {
    return {
      bolt_catch: sim.stop.held ? [0, -1.2, 0] : sim.stop.released > 0 ? [0, -1.4, 0] : null,
      bolt_release_right: sim.stop.released > 0 ? [0, 1.0, 0] : null,
      magazine_release_button: this.releasePress > 0 ? [0, 1.6, 0] : null,
      magazine_release_lever: this.releasePress > 0 ? [0, -1.6, 0] : null,
    };
  }

  pose(sim, seconds) {
    this.releasePress = Math.max((this.releasePress ?? 0) - seconds, 0);
    const matrices = this.jointMatrices(sim);
    const pressed = this.pressed(sim);
    for (const part of this.parts.values()) {
      this.explosion(part.name, part.matrix);
      const joint = matrices[this.jointName(part.name)];
      if (joint) part.matrix.multiply(joint);
      if (part.name === "follower") part.matrix.multiply(this.followerPose(sim));
      if (pressed[part.name]) part.matrix.multiply(new THREE.Matrix4().makeTranslation(toView(...pressed[part.name])));
      part.mesh.matrix.copy(part.matrix).scale(new THREE.Vector3(MM, MM, MM));
      if (["magazine", "magazine_floorplate", "feed_lips", "follower"].includes(part.name)) part.mesh.visible = Boolean(sim.magazine);
    }
    for (const { mesh, parent } of this.attachments) mesh.matrix.copy(this.parts.get(parent).matrix).scale(new THREE.Vector3(MM, MM, MM));
    for (const { copy, name } of this.cutCopies) {
      copy.matrix.copy(this.parts.get(name).mesh.matrix);
      copy.visible = this.parts.get(name).mesh.visible;
    }
    this.poseSprings(sim);
  }

  jointName(part) {
    if (part.startsWith("stock_strut")) return "stock_fold";
    if (["stock_body", "stock_latch", "buttpad"].includes(part)) return "stock_slide";
    return this.jointOf[part];
  }

  poseSprings(sim) {
    const guide = this.explosion("recoil_guide");
    const rear = 128 - sim.carrier.travel * (1 - clamp(this.exploded * 3));
    for (const { mesh, origin, start, radius } of this.springs) {
      mesh.matrix.copy(guide).multiply(new THREE.Matrix4().makeTranslation(origin)).scale(new THREE.Vector3((rear - start) * MM, radius, radius));
    }
    this.magazineSpring.visible = Boolean(sim.magazine);
    if (!sim.magazine) return;
    this.magazineSpring.matrix.copy(this.parts.get("follower").matrix).multiply(new THREE.Matrix4().copy(this.followerPose(sim)).invert());
    this.shapeMagazineSpring(this.followerArc(sim) + 14);
  }

  shapeMagazineSpring(from) {
    if (Math.abs((this.springFrom ?? -99) - from) < 0.05) return;
    this.springFrom = from;
    const to = this.feedPath.at(-1).arc_mm - 4;
    const { segments } = this.magazineSpring.userData;
    const points = Array.from({ length: segments / 4 + 1 }, (_, index) => {
      const share = (index * 4) / segments;
      const { x, z, pitch } = this.alongFeed(from + (to - from) * share);
      const turn = share * MAGAZINE_SPRING_TURNS * Math.PI * 2 + Math.PI / 4;
      const forward = 11.5 * Math.max(-1, Math.min(1, Math.cos(turn) * 1.5));
      const across = 7.4 * Math.max(-1, Math.min(1, Math.sin(turn) * 1.5));
      const lean = THREE.MathUtils.degToRad(pitch);
      return toView(x + forward * Math.cos(lean), across, z + forward * Math.sin(lean));
    });
    const replacement = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), segments, 0.0006, 5);
    this.magazineSpring.geometry.dispose();
    this.magazineSpring.geometry = replacement;
  }

  alongFeed(arc) {
    const path = this.feedPath;
    const spacing = path[1].arc_mm;
    const index = Math.min(Math.max(Math.floor(arc / spacing), 0), path.length - 2);
    const share = arc / spacing - index;
    const mix = (key) => path[index][key] + (path[index + 1][key] - path[index][key]) * share;
    return { x: mix("x"), z: mix("z"), pitch: mix("pitch_deg") };
  }

  followerArc(sim) {
    return (sim.magazine.rounds + smooth(sim.magazine.settle)) * ROUND_PITCH + 5.2;
  }

  followerPose(sim) {
    if (!sim.magazine) return new THREE.Matrix4();
    const { x, z, pitch } = this.alongFeed(this.followerArc(sim));
    return new THREE.Matrix4().makeRotationZ(THREE.MathUtils.degToRad(pitch)).setPosition(toView(x, 0, z));
  }

  roundPose(headX, y, headZ, pitch) {
    const direction = new THREE.Vector3(Math.cos(THREE.MathUtils.degToRad(pitch)), Math.sin(THREE.MathUtils.degToRad(pitch)), 0);
    return new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, -1), direction)).setPosition(toView(headX, y, headZ));
  }

  stackedRound(index, serial, settle) {
    const { x, z, pitch } = this.alongFeed((index + settle) * ROUND_PITCH);
    const lean = THREE.MathUtils.degToRad(pitch);
    const side = serial % 2 === 0 ? this.feedColumn : -this.feedColumn;
    return this.roundPose(x - (Math.cos(lean) * ROUND_LENGTH) / 2, side, z - (Math.sin(lean) * ROUND_LENGTH) / 2, pitch);
  }

  magazineRounds(sim) {
    if (!sim.magazine) return [];
    const { rounds } = sim.magazine;
    const settle = smooth(sim.magazine.settle);
    const base = this.explosion("magazine").multiply(slide(this.joints.magazine, sim.magazine.slide));
    return Array.from({ length: rounds }, (_, index) => base.clone().multiply(this.stackedRound(index, rounds - index, settle)));
  }

  heldRound(sim) {
    if (!sim.round) return null;
    const { lift, serial } = sim.round;
    const rise = smooth(clamp(lift / 0.72));
    const head = this.chamberHead - sim.boltTravel - (lift < 1 ? HEAD_TO_FACE * (1 - rise) : 0);
    const side = serial % 2 === 0 ? this.feedColumn : -this.feedColumn;
    const start = this.feedPath[0].pitch_deg;
    const pitch = lift < 1 ? start * (1 - rise) + Math.sin(rise * Math.PI) * 7 : 0;
    const tail = TOP_ROUND_Z - (Math.sin(THREE.MathUtils.degToRad(start)) * ROUND_LENGTH) / 2;
    return this.explosion("bolt").multiply(this.roundPose(head, side * (1 - rise), tail * (1 - rise), pitch));
  }

  jammedRounds(sim) {
    const found = [];
    if (sim.jam === "stovepipe") found.push({ matrix: this.roundPose(145, -8, 4, 0).multiply(new THREE.Matrix4().makeRotationX(-1.15)), kind: "spent" });
    if (sim.stuckCase) found.push({ matrix: this.roundPose(this.chamberHead, 0, 0, 0), kind: "spent" });
    return found;
  }

  rounds(sim) {
    const list = this.magazineRounds(sim).map((matrix) => ({ matrix, kind: "live" }));
    const held = this.heldRound(sim);
    if (held) list.push({ matrix: held, kind: sim.round.kind });
    return list.concat(this.jammedRounds(sim)).slice(0, LIVE_CAPACITY);
  }

  screenAnchor(name, target) {
    const part = this.parts.get(name);
    return target.copy(part.centre).applyMatrix4(part.mesh.matrix).applyMatrix4(this.root.matrixWorld);
  }

  worldPoint(x, y, z) {
    return toView(x, y, z).applyMatrix4(this.root.matrixWorld);
  }
}
