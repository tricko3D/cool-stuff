// Bullets are limited. Drones drop little bundles of them, which land on the street and stay there for a while.
import * as THREE from 'three'; import { MAG } from '../../src/combat.js'; import { part, join, paint, picture, ball, rod } from './parts.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), MAX = 24;
/** spare: bullets besides the full magazine at the start, and the most she can carry. stay: seconds a bundle lies there. most: bullets in one bundle. */
export const BULLETS = { start: 120, max: 240, stay: 26, most: 30, reach: .75, pull: 2.4, help: 24 };
/** Three round bullets tied with a ribbon. */
const bundle = () => join([-1, 0, 1].flatMap(i => { const x = i * .085, y = i ? 0 : .03, r = [0, 0, -i * .14]; return [part(rod, 0xf2b53f, [x, y, 0], [.042, .19, .042], r), part(ball, 0xd9744a, [x + i * .0135, y + .095, 0], [.04, .085, .04], r), part(rod, 0xb97a2c, [x - i * .0135, y - .095, 0], [.047, .02, .047], r)]; }).concat([part(rod, 0xff7fae, [0, .005, 0], [.15, .045, .056]), part(ball, 0xff7fae, [-.05, .01, .07], [.045, .032, .018], [0, 0, .4]), part(ball, 0xff7fae, [.05, .01, .07], [.045, .032, .018], [0, 0, -.4]), part(ball, 0xffe3ec, [0, .005, .078], [.018, .018, .014])]));
export class Bullets {
  constructor(scene, nav, sound, tell) { Object.assign(this, { nav, sound, tell, spare: 0, list: [], dry: 0, t: 0 }); const inst = (g, m) => { const o = new THREE.InstancedMesh(g, m, MAX); o.count = 0; o.frustumCulled = false; scene.add(o); return o; }; this.mesh = inst(bundle(), paint(.35)); this.mesh.castShadow = true;
    const g = new THREE.PlaneGeometry(.95, .95); g.rotateX(-Math.PI / 2); this.glow = inst(g, new THREE.MeshBasicMaterial({ map: picture(128, c => { const q = c.createRadialGradient(64, 64, 8, 64, 64, 62); q.addColorStop(0, 'rgba(255,226,150,.85)'); q.addColorStop(.7, 'rgba(255,186,90,.45)'); q.addColorStop(.8, 'rgba(255,236,190,.95)'); q.addColorStop(.9, 'rgba(255,186,90,.2)'); q.addColorStop(1, 'rgba(255,186,90,0)'); c.fillStyle = q; c.fillRect(0, 0, 128, 128); }), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })); }
  clear(spare = BULLETS.start) { this.list.length = 0; this.spare = spare; this.dry = 0; this.draw(); }
  drop(from, n) { n = Math.round(n); if (n < 1) return; if (this.list.length >= MAX) this.list.shift(); const a = Math.random() * 6.28, to = this.nav.point(this.nav.at(from.clone().add(V(Math.cos(a) * .7, 0, Math.sin(a) * .7)))); this.list.push({ n, p: from.clone(), from: from.clone(), to, t: 0, left: BULLETS.stay, spin: a }); }
  /** A hit drone owes her bullets. It lets go of them when it pops, and big ones already lose some on the way. */
  hit(d, give) { d.owed = (d.owed || 0) + give; if (d.owed >= BULLETS.most && d.hp > 0) { this.drop(d.p, BULLETS.most); d.owed -= BULLETS.most; } }
  popped(d) { this.drop(d.p, d.owed || 0); d.owed = 0; }
  nearest(p) { let b = null, s = 1e9; for (const o of this.list) { const d = o.to.distanceTo(p); if (d < s) { s = d; b = o; } } return b; }
  update(dt, player, combat, live) {
    this.t += dt; const me = V(player.pos.x, player.pos.y + .5, player.pos.z);
    for (const b of this.list) { b.t += dt; if (b.t < .7) { const k = b.t / .7; b.p.lerpVectors(b.from, b.to, k); b.p.y = b.from.y + (b.to.y + .3 - b.from.y) * k * k + Math.sin(k * Math.PI) * .35; continue; } if (!live) continue; b.left -= dt; const d = Math.hypot(b.p.x - me.x, b.p.z - me.z), near = Math.abs(b.to.y - player.pos.y) < 1.3 && this.spare < BULLETS.max; if (near && d < BULLETS.reach) { const n = Math.min(b.n, BULLETS.max - this.spare); this.spare += n; b.left = 0; this.sound.bullets(); this.tell('bullets', n, b.p.clone()); } else if (near && d < BULLETS.pull) b.p.lerp(me, 1 - Math.exp(-7 * dt)); else { b.p.x = b.to.x; b.p.z = b.to.z; b.p.y = b.to.y + .3; } }
    this.list = this.list.filter(b => b.left > 0);
    // Never stuck: with nothing left and nothing on the ground, one small bundle falls from the sky close by.
    this.dry = live && !this.spare && !combat.ammo && !this.list.length ? this.dry + dt : 0; if (this.dry > 2.5) { this.dry = 0; const a = player.yaw + (Math.random() - .5) * 2, p = V(player.pos.x - Math.sin(a) * 5, player.pos.y + 7, player.pos.z - Math.cos(a) * 5); this.drop(p, BULLETS.help); this.tell('help'); } this.draw();
  }
  /** The gun's own reload always fills the magazine. This takes those bullets from the spare ones. */
  reloaded(combat, had) { const n = Math.min(MAG - had, this.spare); combat.ammo = had + n; this.spare -= n; }
  draw() { const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = V(0, 1, 0), s = V(); let n = 0, k = 0; for (const b of this.list) { const z = b.left < 6 && Math.sin(b.left * 11) < -.1 ? 0 : 1, p = b.p.clone(); if (b.t >= .7) p.y += Math.sin(this.t * 2.6 + b.spin) * .05; this.mesh.setMatrixAt(n++, m.compose(p, q.setFromAxisAngle(up, b.spin + this.t * 1.8), s.setScalar(1.25 * z))); if (b.t >= .7) this.glow.setMatrixAt(k++, m.compose(p.set(b.to.x, b.to.y + .03, b.to.z), q.identity(), s.setScalar(z * (1 + .08 * Math.sin(this.t * 4))))); } this.mesh.count = n; this.glow.count = k; this.mesh.instanceMatrix.needsUpdate = this.glow.instanceMatrix.needsUpdate = true; }
}
