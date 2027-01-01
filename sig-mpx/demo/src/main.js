import { Debris } from "./debris.js";
import { Effects } from "./effects.js";
import { Interface } from "./interface.js";
import { bindPrompts } from "./prompts.js";
import { Simulation } from "./simulation.js";
import { AUDIO_GESTURES, Sound } from "./sound.js";
import { Stage } from "./stage.js";
import { Weapon } from "./weapon.js";

const VIEWS = {
  right: { yaw: 16, pitch: 8, distance: 1.46, target: [0.078, -0.045, 0] },
  left: { yaw: 196, pitch: 8, distance: 1.46, target: [0.078, -0.045, 0] },
  port: { yaw: 24, pitch: 16, distance: 0.62, target: [0.135, -0.005, 0] },
  controls: { yaw: 202, pitch: 10, distance: 0.72, target: [0.085, -0.03, 0] },
  muzzle: { yaw: 62, pitch: 10, distance: 0.9, target: [0.33, 0, 0] },
  top: { yaw: 8, pitch: 62, distance: 1.7, target: [0.078, 0, 0] },
  exploded: { yaw: 20, pitch: 9, distance: 2.05, target: [0.09, 0.02, 0] },
  inside: { yaw: 190, pitch: 5, distance: 1.16, target: [0.075, -0.055, 0] },
};
const STEP_SECONDS = 0.001;
const LONGEST_FRAME = 0.1;
const EXPLODE_SECONDS = 0.9;

const settings = { mode: "solid", showLabels: false, speed: 1, isPaused: false, isMuted: false, frameMs: 16, explodeTarget: 0 };
bindPrompts();
for (const gesture of AUDIO_GESTURES) addEventListener(gesture, () => sound.wake(), { capture: true });
const stage = new Stage(document.querySelector("#stage"));
const sound = new Sound();
const bar = document.querySelector("#loading i");
const loadingText = document.querySelector("#loading span");

const weapon = await Weapon.load(stage.renderer, (loaded, total) => {
  bar.style.transform = `scaleX(${loaded / total})`;
  loadingText.textContent = `Loading MPX, ${loaded} of ${total} files`;
}).catch((error) => {
  loadingText.textContent = "The model could not load. Reload the page to try again.";
  throw error;
});
const sim = new Simulation({ joints: weapon.joints, chamber_head_x_mm: weapon.chamberHead });
stage.scene.add(weapon.root);
const debris = new Debris(stage.scene, weapon, stage.scene.environment);
const effects = new Effects(stage.scene, weapon);

const operations = {
  reload: () => sim.reload(),
  charge: () => sim.charge(),
  lockOpen: () => sim.lockOpen(),
  boltRelease: () => sim.pressBoltRelease(),
  unload: () => sim.unload(),
  dropMagazine: () => sim.pressMagazineRelease(),
  toggleMagazine: () => (sim.magazine ? sim.pressMagazineRelease() : sim.insertMagazine()),
  cycleSelector: () => sim.cycleSelector(),
  selector: (mode) => sim.setSelector(mode),
  cover: () => sim.toggleCover(),
  fold: () => sim.toggleStockFold(),
  telescope: () => sim.stepStock(),
  fault: (kind) => sim.armFault(kind),
  clearFault: () => sim.clearFault(),
};
const viewing = {
  mode: (mode) => {
    settings.mode = settings.mode === mode ? "solid" : mode;
    weapon.setMode(settings.mode);
    if (settings.mode === "cutaway") stage.view(VIEWS.inside);
  },
  labels: () => (settings.showLabels = !settings.showLabels),
  explode: (amount) => {
    const wasClosed = settings.explodeTarget < 0.05;
    settings.explodeTarget = amount ?? (settings.explodeTarget > 0.5 ? 0 : 1);
    if (amount === undefined || (wasClosed && amount > 0.05)) stage.view(settings.explodeTarget > 0 ? VIEWS.exploded : VIEWS.right);
    if (settings.explodeTarget > 0) sim.releaseTrigger();
    if (wasClosed && settings.explodeTarget > 0) debris.clear();
  },
  speed: (speed) => {
    settings.speed = speed;
    sound.setTimeScale(speed);
    document.querySelector("#speed").value = Math.log10(speed);
  },
  pause: () => (settings.isPaused = !settings.isPaused),
  step: () => {
    settings.isPaused = true;
    advance(STEP_SECONDS);
  },
  mute: () => (sound.isMuted = settings.isMuted = !settings.isMuted),
  view: (name) => stage.view(VIEWS[name]),
  reset: () => {
    sim.reset();
    debris.clear();
    effects.clear();
    weapon.recoil = { back: 0, backSpeed: 0, pitch: 0, pitchSpeed: 0 };
  },
};
const actions = {
  wake: () => sound.wake(),
  explodeTarget: () => settings.explodeTarget,
  run: (name, value) => {
    if (viewing[name]) viewing[name](value);
    else if (weapon.exploded < 0.02) operations[name](value);
  },
};
const panel = new Interface({ stage, weapon, sim, actions });

const reactions = {
  fire: () => weapon.kick(),
  muzzle: () => effects.fire(),
  boltRear: () => weapon.shake(0.1),
  boltClosed: () => weapon.shake(-0.09),
  magazineSeated: () => weapon.shake(0.04),
  magazineReleasePressed: () => (weapon.releasePress = 0.16),
  eject: (event) => {
    debris.eject(event);
    if (event.kind === "spent") effects.openPort();
  },
  magazineDropped: (event) => debris.dropMagazine(event),
};

function advance(seconds) {
  sim.advance(seconds);
  weapon.settle(seconds);
  weapon.pose(sim, seconds);
  for (const event of sim.drainEvents()) {
    reactions[event.type]?.(event);
    sound.play(event.type);
  }
  debris.update(seconds, (type, impact, kind) => sound.land(type, impact, kind));
  effects.update(seconds);
}

function draw() {
  weapon.shade();
  weapon.pose(sim, 0);
  debris.draw(sim);
  panel.update(settings);
  stage.render();
}

let last = performance.now();
let slowFrames = 0;
function frame(now) {
  const elapsed = (now - last) / 1000;
  last = now;
  const seconds = Math.min(elapsed, LONGEST_FRAME);
  if (document.visibilityState === "visible") settings.frameMs += (elapsed * 1000 - settings.frameMs) * 0.05;
  slowFrames = settings.frameMs > 18.5 ? slowFrames + 1 : 0;
  if (slowFrames > 90) {
    slowFrames = 0;
    stage.adaptTo(settings.frameMs);
  }
  const change = seconds / EXPLODE_SECONDS;
  weapon.exploded += Math.max(-change, Math.min(change, settings.explodeTarget - weapon.exploded));
  stage.update(seconds);
  if (!settings.isPaused) advance(seconds * settings.speed);
  draw();
}

weapon.setMode("solid");
stage.view(VIEWS.right, 0);
stage.update(0);
advance(0);
await stage.renderer.compileAsync(stage.scene, stage.camera);
draw();
document.body.classList.add("ready");
stage.renderer.setAnimationLoop(frame);
window.demo = { sim, weapon, stage, debris, effects, settings, actions, advance, draw, panel };
