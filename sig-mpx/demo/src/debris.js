import * as THREE from "three";

import { random } from "./random.js";
import { FLOOR_Y } from "./stage.js";

const MM = 0.001;
const LOOSE_CAPACITY = 90;
const CARRIED_CAPACITY = 40;
const DROPPED_CAPACITY = 70;
const CAPACITY = LOOSE_CAPACITY + CARRIED_CAPACITY + DROPPED_CAPACITY;
const GRAVITY = 9.81;
const CASE_RADIUS = 0.005;
const FLYING_BULLETS = 12;
const BRASS = 0xc98f3c;
const COPPER = 0xb8704a;
const CASE_CENTRE = new THREE.Vector3(0, 0, -0.0095);
const ROUND_CENTRE = new THREE.Vector3(0, 0, -0.0148);
const DROPPED_MAGAZINE_LIFE = 14;
const spread = (amount) => (random() - 0.5) * 2 * amount;

export class Debris {
  constructor(scene, weapon, environment) {
    this.scene = scene;
    this.weapon = weapon;
    this.loose = [];
    this.magazines = [];
    weapon.rounds_case.material.color.set(BRASS);
    weapon.rounds_bullet.material.color.set(COPPER);
    for (const { material } of [weapon.rounds_case, weapon.rounds_bullet]) Object.assign(material, { envMap: environment, envMapIntensity: 0.6, roughness: 0.36 });
    const instanced = ({ geometry, material }, count) => {
      const mesh = new THREE.InstancedMesh(geometry, material, count);
      Object.assign(mesh, { castShadow: true, receiveShadow: true, frustumCulled: false, count: 0, renderOrder: 2 });
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      scene.add(mesh);
      return mesh;
    };
    this.cases = instanced(weapon.rounds_case, CAPACITY);
    this.bullets = instanced(weapon.rounds_bullet, CAPACITY + FLYING_BULLETS);
  }

  eject({ kind, falls, speed = 2500 }) {
    const isSpent = kind === "spent";
    const position = this.weapon.worldPoint(falls ? 145 : 146, falls ? 0 : -14, falls ? -30 : 5);
    const strength = falls ? 0 : 0.55 + Math.min(Math.abs(speed), 3200) / 3200;
    this.loose.push({
      kind, position, age: 0, resting: false, centre: isSpent ? CASE_CENTRE : ROUND_CENTRE,
      velocity: new THREE.Vector3(-0.35 * strength + spread(0.16), 0.95 * strength + spread(0.16), 1.7 * strength + spread(0.2)),
      turn: new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, -1), new THREE.Vector3(1, 0, 0)),
      spin: new THREE.Vector3(spread(9), 34 * strength + spread(10), spread(12)),
    });
    if (this.loose.length > LOOSE_CAPACITY) this.loose.shift();
  }

  dropMagazine({ rounds, slide, speed }) {
    const group = new THREE.Group();
    const { weapon } = this;
    for (const name of ["magazine", "magazine_floorplate", "feed_lips"]) {
      const { mesh } = weapon.parts.get(name);
      const copy = new THREE.Mesh(mesh.geometry, mesh.userData.solid);
      copy.scale.setScalar(MM);
      copy.castShadow = true;
      copy.renderOrder = mesh.userData.solid.transparent ? 4 : 2;
      group.add(copy);
    }
    const [dx, , dz] = weapon.joints.magazine.axis;
    const direction = new THREE.Vector3(dx, dz, 0);
    const centre = new THREE.Vector3(0.172, -0.118, 0);
    for (const child of group.children) child.position.sub(centre);
    const position = centre.clone().addScaledVector(direction, slide * MM).applyMatrix4(weapon.root.matrixWorld);
    group.position.copy(position);
    this.scene.add(group);
    const stack = Array.from({ length: rounds }, (_, index) => new THREE.Matrix4().makeTranslation(centre.clone().negate()).multiply(weapon.stackedRound(index, rounds - index, 0)));
    this.magazines.push({ group, stack, age: 0, velocity: direction.multiplyScalar(speed * MM), tilt: 0, tiltSpeed: 0.6, landed: false });
    if (this.magazines.length > 2) this.discardMagazine(0);
  }

  discardMagazine(index) {
    const [magazine] = this.magazines.splice(index, 1);
    this.scene.remove(magazine.group);
  }

  clear() {
    this.loose = [];
    while (this.magazines.length) this.discardMagazine(0);
  }

  update(seconds, onLand) {
    const steps = Math.max(1, Math.ceil(seconds / 0.004));
    for (let step = 0; step < steps; step += 1) {
      for (const item of this.loose) this.moveCase(item, seconds / steps, onLand);
      for (const item of this.magazines) this.moveMagazine(item, seconds / steps, onLand);
    }
    const expired = this.magazines.findIndex((item) => item.age > DROPPED_MAGAZINE_LIFE);
    if (expired >= 0) this.discardMagazine(expired);
  }

  moveCase(item, h, onLand) {
    item.age += h;
    if (item.resting) return;
    item.velocity.y -= GRAVITY * h;
    item.position.addScaledVector(item.velocity, h);
    const angle = item.spin.length() * h;
    if (angle > 0) item.turn.premultiply(new THREE.Quaternion().setFromAxisAngle(item.spin.clone().normalize(), angle)).normalize();
    const axis = new THREE.Vector3(0, 0, -1).applyQuaternion(item.turn);
    const reach = CASE_RADIUS + Math.abs(axis.y) * Math.abs(item.centre.z);
    if (item.position.y - reach > FLOOR_Y || item.velocity.y > 0) return;
    const impact = -item.velocity.y;
    item.position.y = FLOOR_Y + reach;
    item.velocity.set(item.velocity.x * 0.62 + spread(0.05), impact * 0.36, item.velocity.z * 0.62 + spread(0.05));
    const flat = new THREE.Vector3(axis.x, 0, axis.z).normalize();
    item.turn.premultiply(new THREE.Quaternion().slerp(new THREE.Quaternion().setFromUnitVectors(axis, flat), 0.55));
    item.spin.multiplyScalar(0.5);
    if (impact > 0.35) onLand("case", impact, item.kind);
    if (impact < 0.22) {
      item.turn.premultiply(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, -1).applyQuaternion(item.turn), flat));
      item.position.y = FLOOR_Y + CASE_RADIUS;
      item.resting = true;
    }
  }

  moveMagazine(item, h, onLand) {
    item.age += h;
    if (item.landed) return;
    const { group, velocity } = item;
    velocity.y -= GRAVITY * h;
    group.position.addScaledVector(velocity, h);
    item.tilt = Math.min(item.tilt + item.tiltSpeed * h, Math.PI / 2);
    const upright = 0.105 * Math.cos(item.tilt) + 0.013;
    if (group.position.y - upright <= FLOOR_Y && velocity.y < 0) {
      const impact = -velocity.y;
      group.position.y = FLOOR_Y + upright;
      if (impact > 0.4) onLand("magazine", impact);
      velocity.set(velocity.x * 0.4, impact > 0.5 ? impact * 0.16 : 0, velocity.z * 0.4);
      item.tiltSpeed = Math.max(item.tiltSpeed, 1.2) + Math.sin(item.tilt) * 60 * h + 0.25;
      if (item.tilt >= Math.PI / 2 && impact < 0.3) item.landed = true;
    }
    group.rotation.set(item.tilt, 0, 0);
  }

  draw(sim) {
    const placed = this.weapon.rounds(sim).map(({ matrix, kind }) => ({ kind, matrix: matrix.premultiply(this.weapon.root.matrixWorld) }));
    for (const item of this.loose) {
      const matrix = new THREE.Matrix4().makeRotationFromQuaternion(item.turn).setPosition(item.position).multiply(new THREE.Matrix4().makeTranslation(item.centre.clone().negate()));
      placed.push({ kind: item.kind, matrix });
    }
    for (const { group, stack } of this.magazines) {
      group.updateMatrixWorld();
      for (const matrix of stack) placed.push({ kind: "live", matrix: matrix.clone().premultiply(group.matrixWorld) });
    }
    const shown = placed.slice(0, CAPACITY);
    shown.forEach(({ matrix }, index) => this.cases.setMatrixAt(index, matrix));
    const tipped = shown.filter(({ kind }) => kind !== "spent").map(({ matrix }) => matrix);
    for (const { x } of sim.bullets.slice(-FLYING_BULLETS)) tipped.push(this.weapon.roundPose(x - 14, 0, 0, 0).premultiply(this.weapon.root.matrixWorld));
    tipped.forEach((matrix, index) => this.bullets.setMatrixAt(index, matrix));
    this.cases.count = shown.length;
    this.bullets.count = tipped.length;
    this.cases.instanceMatrix.needsUpdate = true;
    this.bullets.instanceMatrix.needsUpdate = true;
  }
}
