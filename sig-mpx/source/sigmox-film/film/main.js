import * as THREE from "three";

import { CUT_PARTS, EXPLODED_MM, HIDDEN_WHEN_CUT } from "../src/catalogue.js";
import { Debris } from "../src/debris.js";
import { Effects } from "../src/effects.js";
import { Simulation } from "../src/simulation.js";
import { Stage } from "../src/stage.js";
import { Weapon, toView } from "../src/weapon.js";
import { bake, restore } from "./bake.js";
import { CAPTION, DURATION, FPS, HEIGHT, ORDER, WIDTH, cameraAt, easeBoth, sectionAt, separationAt } from "./script.js";

const PIXEL_RATIO = 1.5;

class FilmStage extends Stage {
  resize() {
    this.pixelRatio = PIXEL_RATIO;
    this.renderer.setPixelRatio(PIXEL_RATIO);
    this.renderer.setSize(WIDTH, HEIGHT, false);
    this.composer.setPixelRatio(PIXEL_RATIO);
    this.composer.setSize(WIDTH, HEIGHT);
    this.bloom.setSize(WIDTH / 2, HEIGHT / 2);
    this.camera.aspect = WIDTH / HEIGHT;
    this.camera.updateProjectionMatrix();
  }

  aim({ yaw, pitch, distance, x, y }) {
    const [turn, rise] = [yaw, pitch].map(THREE.MathUtils.degToRad);
    const target = new THREE.Vector3(x, y, 0);
    this.camera.position.set(Math.sin(turn) * Math.cos(rise), Math.sin(rise), Math.cos(turn) * Math.cos(rise)).multiplyScalar(distance).add(target);
    this.camera.lookAt(target);
    this.camera.updateMatrixWorld();
  }
}

function lightFarSide(stage) {
  const light = new THREE.DirectionalLight(0xdfe8ff, 1.5);
  light.position.set(-0.4, 1.1, -1.5);
  stage.scene.add(light);
  stage.renderer.toneMappingExposure = 1.5;
}

function separateByPart(weapon) {
  weapon.separation = new Map();
  weapon.explosion = (name, target = new THREE.Matrix4()) => {
    const offset = EXPLODED_MM[name] ?? [0, 0, 0];
    return target.makeTranslation(toView(...offset).multiplyScalar(weapon.separation.get(name) ?? 0));
  };
}

function prepareSection(weapon) {
  const clipped = (material) => Object.assign(material.clone(), { onBeforeCompile: material.onBeforeCompile, customProgramCacheKey: material.customProgramCacheKey, clippingPlanes: [weapon.cutPlane], clipShadows: true, side: THREE.DoubleSide });
  const materials = new Map([...CUT_PARTS, ...HIDDEN_WHEN_CUT].map((name) => [name, clipped(weapon.parts.get(name).mesh.userData.solid)]));
  for (const { mesh } of weapon.attachments) mesh.material.clippingPlanes = [weapon.cutPlane];
  const cap = weapon.stencils.children.at(-1);
  return ({ isCut, depth }) => {
    for (const [name, material] of materials) {
      const { mesh } = weapon.parts.get(name);
      mesh.material = isCut ? material : mesh.userData.solid;
    }
    weapon.stencils.visible = isCut;
    cap.position.z = -depth;
    weapon.cutPlane.set(new THREE.Vector3(0, 0, 1), depth).applyMatrix4(weapon.root.matrixWorld);
  };
}

function prepareLabels(stage, weapon) {
  const lines = document.querySelectorAll("#lines line");
  const labels = [...document.querySelectorAll(".label")].map((text, index) => ({
    text, line: lines[index], part: text.dataset.part, across: Number(text.dataset.across), down: Number(text.dataset.down),
    shows: Number(text.dataset.shows), hides: Number(text.dataset.hides),
  }));
  const caption = document.querySelector("#caption");
  const point = new THREE.Vector3();
  const presence = (time, shows, hides) => easeBoth((time - shows) / 0.3) * (1 - easeBoth((time - hides) / 0.2));
  return (time) => {
    caption.style.opacity = presence(time, ...CAPTION);
    for (const { text, line, part, across, down, shows, hides } of labels) {
      const opacity = presence(time, shows, hides);
      weapon.screenAnchor(part, point).project(stage.camera);
      const [x, y] = [(point.x + 1) * 0.5 * WIDTH, (1 - point.y) * 0.5 * HEIGHT];
      text.style.opacity = line.style.opacity = opacity;
      text.style.transform = `translate(${x + across}px, ${y + down}px) translate(-50%, ${down < 0 ? "-100%" : "0"})`;
      for (const [name, value] of Object.entries({ x1: x, y1: y, x2: x + across, y2: y + down })) line.setAttribute(name, value.toFixed(2));
    }
  };
}

async function build() {
  const stage = new FilmStage(document.querySelector("#stage"), { preserveDrawingBuffer: true });
  const weapon = await Weapon.load(stage.renderer, () => {});
  const sim = new Simulation({ joints: weapon.joints, chamber_head_x_mm: weapon.chamberHead });
  stage.scene.add(weapon.root);
  const world = { sim, weapon, debris: new Debris(stage.scene, weapon, stage.scene.environment), effects: new Effects(stage.scene, weapon) };
  weapon.setMode("solid");
  separateByPart(weapon);
  lightFarSide(stage);
  weapon.springMetal.roughness = 0.5;
  const cutAt = prepareSection(weapon);
  const placeLabels = prepareLabels(stage, weapon);
  sim.round = null;
  const { frames, events } = bake(world);

  const renderAt = (time) => {
    const frame = frames[Math.min(Math.max(Math.round(time * FPS), 0), frames.length - 1)];
    for (const name of ORDER) weapon.separation.set(name, separationAt(name, time));
    weapon.exploded = Math.max(...weapon.separation.values());
    restore(world, frame);
    const section = sectionAt(time);
    cutAt(section);
    weapon.buriedAmount.value = (1 - section.openness) * (1 - Math.min(weapon.exploded * 2, 1));
    weapon.pose(sim, 0);
    world.debris.draw(sim);
    stage.scene.environmentIntensity = 0.85 + 0.5 * weapon.exploded;
    stage.aim(cameraAt(time));
    placeLabels(time);
    stage.render();
  };
  cutAt(sectionAt(7));
  await stage.renderer.compileAsync(stage.scene, stage.camera);
  cutAt(sectionAt(0));
  await stage.renderer.compileAsync(stage.scene, stage.camera);
  const missing = [...weapon.parts.keys()].filter((name) => !ORDER.includes(name));
  if (missing.length) throw new Error(`Parts without a place in ORDER: ${missing}`);
  window.addEventListener("hf-seek", (event) => renderAt(event.detail.time));
  renderAt(0);
  Object.assign(window, { film: { renderAt, events, world, stage, duration: DURATION } });
}

window.__hf = window.__hf || {};
window.__hf.buildReady = window.__hf.buildReady || {};
window.__hf.buildReady.sigmox = build();
