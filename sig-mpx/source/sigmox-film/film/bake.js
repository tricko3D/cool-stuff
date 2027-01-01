import * as THREE from "three";

import { random } from "../src/random.js";
import { ACTIONS, CLEARS, SMOKE_CLEARS, DURATION, FPS, speedAt } from "./script.js";

const SLICES = 8;
const LONGEST_STEP = 0.0001;
const SIM_STATE = ["carrier", "hammer", "trigger", "handle", "selector", "stop", "cover", "stock", "magazine", "round", "stuckCase", "jam", "bullets"];

const SMOKE_STRENGTH = 0.3;
const SLOW_GLARE = 0.3;
const WISPS = 16;

function smoke({ weapon, effects }) {
  const muzzle = weapon.worldPoint(412, 0, 0);
  for (let index = 0; index < WISPS; index += 1) {
    const along = index / WISPS;
    const velocity = new THREE.Vector3(0.25 + along * 2.4, 0.1 + (random() - 0.5) * 0.35, (random() - 0.5) * 0.35);
    effects.puff(muzzle, velocity, 0.01 + random() * 0.018, 0.5 + random() * 0.8, 0.12);
  }
}

const reactions = ({ weapon, effects, debris }) => ({
  fire: () => weapon.kick(),
  muzzle: () => {
    effects.fire();
    smoke({ weapon, effects });
  },
  boltRear: () => weapon.shake(0.1),
  boltClosed: () => weapon.shake(-0.09),
  eject: (event) => {
    debris.eject(event);
    if (event.kind === "spent") effects.openPort();
  },
});

function capture({ sim, weapon, effects, debris }, speed) {
  return {
    glare: speed < 0.5 ? SLOW_GLARE : 1,
    sim: structuredClone(Object.fromEntries(SIM_STATE.map((key) => [key, sim[key]]))),
    recoil: { ...weapon.recoil },
    loose: debris.loose.map(({ kind, centre, position, turn }) => ({ kind, centre, position: position.clone(), turn: turn.clone() })),
    flash: { age: effects.age, roll: effects.flash.rotation.x, size: effects.flash.scale.x },
    puffs: effects.puffs.map(({ sprite, age, life, size, strength }) => ({ age, life, size, strength, isVisible: sprite.visible, position: sprite.position.clone(), roll: sprite.material.rotation })),
  };
}

export function restore({ sim, weapon, effects, debris }, frame) {
  Object.assign(sim, frame.sim);
  weapon.recoil = { ...frame.recoil };
  weapon.settle(0);
  debris.loose = frame.loose;
  effects.age = frame.flash.age;
  effects.flash.rotation.x = frame.flash.roll;
  effects.flash.scale.setScalar(frame.flash.size);
  frame.puffs.forEach(({ isVisible, position, roll, ...rest }, index) => {
    const puff = effects.puffs[index];
    Object.assign(puff, rest);
    puff.sprite.visible = isVisible;
    puff.sprite.position.copy(position);
    puff.sprite.material.rotation = roll;
  });
  effects.update(0);
  effects.flash.traverse((node) => node.material?.color.multiplyScalar(frame.glare));
}

export function bake(world) {
  const { sim, weapon, effects, debris } = world;
  const react = reactions(world);
  const puff = effects.puff.bind(effects);
  effects.puff = (position, velocity, size, life, strength) => puff(position, velocity, size, life, strength * SMOKE_STRENGTH);
  const perform = { charge: () => sim.charge(), pull: () => sim.pullTrigger(), release: () => sim.releaseTrigger() };
  const waiting = [...ACTIONS];
  const frames = [];
  const events = [];
  const slice = 1 / FPS / SLICES;
  for (let index = 0; index < DURATION * FPS * SLICES; index += 1) {
    const time = index * slice;
    if (Math.abs(time - SMOKE_CLEARS) < slice / 2) effects.clear();
    if (Math.abs(time - CLEARS) < slice / 2) {
      debris.clear();
      effects.clear();
    }
    if (index % SLICES === 0) frames.push(capture(world, speedAt(time)));
    while (waiting.length && waiting[0][0] <= time + 1e-9) perform[waiting.shift()[1]]();
    const speed = speedAt(time);
    const seconds = slice * speed;
    const steps = Math.ceil(seconds / LONGEST_STEP);
    for (let step = 0; step < steps; step += 1) sim.step(seconds / steps);
    weapon.settle(seconds);
    for (const event of sim.drainEvents()) {
      react[event.type]?.(event);
      events.push({ type: event.type, time, speed });
    }
    debris.update(seconds, (type, impact, kind) => events.push({ type: "land", time, speed, landing: [type, impact, kind] }));
    effects.update(seconds);
  }
  return { frames, events };
}
