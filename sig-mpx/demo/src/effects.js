import * as THREE from "three";

import { random } from "./random.js";

const SMOKE_COUNT = 70;
const FLASH_SECONDS = 0.028;
const RAY_STEPS = 32;
const spread = (amount) => (random() - 0.5) * 2 * amount;

function paint(size, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  draw(canvas.getContext("2d"), size);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function glow(context, x, y, radius, stops) {
  const gradient = context.createRadialGradient(x, y, 0, x, y, radius);
  for (const [at, colour] of stops) gradient.addColorStop(at, colour);
  context.fillStyle = gradient;
  context.fillRect(x - radius, y - radius, radius * 2, radius * 2);
}

const plumeTexture = () => paint(256, (context, size) => {
  context.globalCompositeOperation = "lighter";
  for (let index = 0; index < 26; index += 1) {
    const along = index / 25;
    const radius = size * (0.05 + 0.13 * Math.sin(Math.PI * Math.min(along * 1.25 + 0.12, 1)));
    glow(context, size * (0.12 + along * 0.7), size / 2 + spread(size * 0.05 * along), radius, [[0, `rgba(255,${225 - along * 90},${170 - along * 130},${0.42 * (1 - along * 0.75)})`], [1, "rgba(255,110,20,0)"]]);
  }
});

const starTexture = () => paint(256, (context, size) => {
  context.globalCompositeOperation = "lighter";
  glow(context, size / 2, size / 2, size * 0.3, [[0, "rgba(255,244,214,1)"], [0.35, "rgba(255,190,100,.55)"], [1, "rgba(255,110,20,0)"]]);
  for (let ray = 0; ray < 5; ray += 1) {
    const angle = (ray / 5) * Math.PI * 2 + Math.PI / 2;
    for (let step = 1; step < RAY_STEPS; step += 1) {
      const along = step / RAY_STEPS;
      const reach = along * size * 0.4;
      glow(context, size / 2 + Math.cos(angle) * reach, size / 2 + Math.sin(angle) * reach, size * 0.075 * (1.1 - along), [[0, `rgba(255,190,110,${0.24 * (1 - along)})`], [1, "rgba(255,120,30,0)"]]);
    }
  }
});

const smokeTexture = () => paint(128, (context, size) => {
  for (let puff = 0; puff < 22; puff += 1) {
    const angle = random() * Math.PI * 2, reach = random() * size * 0.2;
    glow(context, size / 2 + Math.cos(angle) * reach, size / 2 + Math.sin(angle) * reach, size * (0.12 + random() * 0.16), [[0, "rgba(255,255,255,.12)"], [1, "rgba(255,255,255,0)"]]);
  }
});

export class Effects {
  constructor(scene, weapon) {
    this.weapon = weapon;
    this.age = Infinity;
    const additive = (map) => new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: true });
    this.flash = new THREE.Group();
    const plume = additive(plumeTexture());
    for (let index = 0; index < 3; index += 1) {
      const blade = new THREE.Mesh(new THREE.PlaneGeometry(0.17, 0.075).translate(0.06, 0, 0), plume);
      blade.rotation.x = (index / 3) * Math.PI;
      this.flash.add(blade);
    }
    this.star = new THREE.Mesh(new THREE.PlaneGeometry(0.15, 0.15).rotateY(Math.PI / 2), additive(starTexture()));
    this.star.position.x = -0.012;
    this.flash.add(this.star);
    this.flash.visible = false;
    this.flash.traverse((node) => (node.renderOrder = 6));
    this.light = new THREE.PointLight(0xffb066, 0, 2.6, 1.8);
    this.portLight = new THREE.PointLight(0xffa050, 0, 0.5, 2);
    const smoke = smokeTexture();
    this.puffs = Array.from({ length: SMOKE_COUNT }, () => {
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: smoke, color: 0xb9c0c8, transparent: true, depthWrite: false, opacity: 0 }));
      sprite.visible = false;
      sprite.renderOrder = 5;
      scene.add(sprite);
      return { sprite, age: 1, life: 1, velocity: new THREE.Vector3(), size: 0.02, strength: 0 };
    });
    this.next = 0;
    scene.add(this.flash, this.light, this.portLight);
  }

  puff(position, velocity, size, life, strength) {
    const puff = this.puffs[this.next];
    this.next = (this.next + 1) % SMOKE_COUNT;
    Object.assign(puff, { age: 0, life, size, strength });
    puff.velocity.copy(velocity);
    puff.sprite.position.copy(position);
    puff.sprite.material.rotation = random() * 6;
    puff.sprite.visible = true;
  }

  fire() {
    this.age = 0;
    this.flash.rotation.x = random() * 6;
    this.flash.scale.setScalar(0.8 + random() * 0.45);
    const muzzle = this.weapon.worldPoint(412, 0, 0);
    for (let index = 0; index < 4; index += 1) {
      this.puff(muzzle, new THREE.Vector3(0.9 + random() * 0.9, 0.12 + spread(0.2), spread(0.25)), 0.018 + random() * 0.02, 0.7 + random() * 0.8, 0.26);
    }
  }

  openPort() {
    const port = this.weapon.worldPoint(150, -14, 6);
    for (let index = 0; index < 2; index += 1) this.puff(port, new THREE.Vector3(spread(0.12), 0.25, 0.4 + random() * 0.25), 0.01, 0.6 + random() * 0.5, 0.2);
  }

  clear() {
    this.age = Infinity;
    for (const puff of this.puffs) puff.sprite.visible = false;
  }

  update(seconds) {
    const strength = Math.max(1 - this.age / FLASH_SECONDS, 0) ** 1.6;
    this.age += seconds;
    this.flash.visible = strength > 0;
    this.flash.position.copy(this.weapon.worldPoint(408, 0, 0));
    this.flash.traverse((node) => node.material?.color.setScalar(strength * 11));
    this.light.position.copy(this.weapon.worldPoint(440, 0, 6));
    this.light.intensity = strength * 0.14;
    this.portLight.position.copy(this.weapon.worldPoint(158, -10, 6));
    this.portLight.intensity = strength * 0.02;
    for (const puff of this.puffs) {
      if (!puff.sprite.visible) continue;
      puff.age += seconds;
      const share = puff.age / puff.life;
      puff.sprite.visible = share < 1;
      puff.velocity.multiplyScalar(Math.exp(-seconds * 4.5));
      puff.velocity.y += seconds * 0.16;
      puff.sprite.position.addScaledVector(puff.velocity, seconds);
      puff.sprite.scale.setScalar(puff.size * (1.6 + share * 6));
      puff.sprite.material.opacity = puff.strength * (1 - share) ** 1.7 * Math.min(share * 14, 1);
    }
  }
}
