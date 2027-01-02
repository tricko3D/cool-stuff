// What makes her aware of the world, on top of her clips: boots that find the ground, a back that ducks under low things and leans away from walls,
// a body with weight that leans, gives and never repeats a step exactly, and ears and jacket that swing. See LIVING.md for how it fits together.
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep;
const ease = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), RAD = Math.PI / 180;

/** The numbers to tune. Angles in degrees, lengths in metres. */
export const LIVING = {
  lean: { give: .30, most: 10, speed: 9, damping: .55, slope: 14 },  // share of the true balance angle she leans into a start, stop or turn; lean on a steep slope
  drop: { speed: 15, damping: .5, land: .48, most: .17 },            // how deep her knees give when she lands
  step: { side: .010, along: .030, toes: 3, hips: 1.8, chest: 2.2, bob: .006, pace: .03 }, // how far one step may differ from the next
  rest: { pace: .16, shift: .010, turn: 1.6, glance: 7, flick: [3, 9] },   // standing: breathing pace, weight shift, looks around, seconds between ear flicks
  foot: { reach: .30, rise: 16, fall: 9, heel: 34, twist: 36, slope: 28, follow: 13, low: .24, seek: [0, .04, -.04, .08, -.08, .12, -.12, .16] }, // how far up or down a boot finds the ground, blend speeds while it swings, heel lift before it lets go, turn on the spot, steepest tilt, hips: speed and most, and how much longer or shorter a step may get to fit a stair
  duck: { ahead: .60, far: 3.2, margin: .035, most: .30, bend: 40, knees: .30, speed: 8.5, wide: .17, ears: .15 }, // seconds and metres she looks ahead, air above her helmet, deepest duck, most bend of her back, share taken by the knees, blend speed, half width of the path her head needs, ear height
  wall: { near: .42, roll: 7, turn: 12, side: 11, speed: 7 },        // a wall closer than this tips her shoulders away, by at most so much
  touch: { from: .34, to: .56, high: 1.16, wait: .35, pace: 2, speed: 7 }, // her left hand leaves the gun for a wall this far from her middle, at this height, when she is slower than pace
  gun: { off: .13 },                                                // the barrel keeps this far from the middle of a thigh
  look: { yaw: 52, pitch: 22, speed: 6.5, turn: .22 },               // how far and fast her head follows something, and how much it leads into a turn
};

class Spring {
  constructor(w, z) { this.w = w; this.z = z; this.x = this.v = 0; }
  to(t, dt) { const n = Math.ceil(dt / .008) || 1, h = dt / n; for (let i = 0; i < n; i++) { this.v += (this.w * this.w * (t - this.x) - 2 * this.z * this.w * this.v) * h; this.x += this.v * h; } return this.x; }
}

/** A weight on the end of a bone, held near its resting place by a spring. Moving the bone leaves the weight behind for a moment. */
class Dangle {
  constructor(bone, tip, o) { Object.assign(this, { bone, tip, w: 24, z: .22, drag: 1.2, most: 20, wall: null }, o); this.x = V(); this.v = V(); this.was = null; }
  update(dt, body, amount) {
    const b = this.bone, T = b.localToWorld(this.tip.clone()), B = b.getWorldPosition(V());
    if (!this.was || this.was.distanceTo(T) > .6) { this.x.copy(T); this.v.set(0, 0, 0); this.was = T.clone(); }
    const n = Math.max(1, Math.ceil(dt / .006)), h = dt / n, moved = T.clone().sub(this.was), vt = dt ? moved.clone().divideScalar(dt) : V();
    for (let i = 1; i <= n; i++) {
      const at = this.was.clone().addScaledVector(moved, i / n);
      this.v.addScaledVector(at.sub(this.x), this.w * this.w * h).addScaledVector(vt.clone().sub(this.v), 2 * this.z * this.w * h).addScaledVector(this.v, -this.drag * h); this.x.addScaledVector(this.v, h);
    }
    this.was = T;
    const rest = T.clone().sub(B), off = this.x.clone().sub(T), far = Math.tan(this.most * RAD) * rest.length(); let l = off.length();
    if (l > far) { const k = far / l; this.x.copy(T).addScaledVector(off, k); this.v.lerp(vt, .3); off.multiplyScalar(k); }
    if (this.wall) { const inward = this.wall.clone().transformDirection(b.parent.matrixWorld), d = off.dot(inward); if (d > .003) off.addScaledVector(inward, .003 - d); }
    if (off.lengthSq() > 1e-10) body.face(b, new THREE.Quaternion().setFromUnitVectors(rest.clone().normalize(), rest.addScaledVector(off, amount).normalize()).multiply(b.getWorldQuaternion(new THREE.Quaternion())));
  }
  kick(x, y, z) { this.v.add(V(x, y, z)); }
}

/** The part of a flat polygon on one side of a plane across x, y or z. */
export function cut(poly, axis, at, sign) { const out = []; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], p = (a[axis] - at) * sign, q = (b[axis] - at) * sign; if (p >= 0) out.push(a); if (p * q < 0) out.push(a.clone().lerp(b, p / (p - q))); } return out; }

/** Adds bones to her skin while the page loads: ear tips, four jacket panels and the hood. `part(p)` gives each new bone's share of a point. */
function soften(root, n, parts) {
  const meshes = []; root.traverse(o => o.isSkinnedMesh && meshes.push(o)); root.updateWorldMatrix(true, true); const toRoot = root.matrixWorld.clone().invert(), done = new Map();
  for (const p of parts) { p.bone = new THREE.Bone(); p.bone.name = p.name; p.bone.position.copy(n[p.on].worldToLocal(root.localToWorld(p.at.clone()))); p.bone.quaternion.copy(n[p.on].getWorldQuaternion(new THREE.Quaternion()).invert().multiply(root.getWorldQuaternion(new THREE.Quaternion()))); n[p.on].add(p.bone); p.bone.updateMatrix(); n[p.name] = p.bone; }
  const P = V();
  for (const m of meshes) {
    const g0 = m.geometry, sk = m.skeleton, pos = g0.attributes.position, N = pos.count, I = new Uint8Array(N * 4), W = new Float32Array(N * 4), base = sk.bones.length; let hit = 0; const at = p => sk.bones.indexOf(n[p.on]); const own = parts.map(at);
    for (let i = 0; i < N; i++) {
      for (let k = 0; k < 4; k++) { I[i * 4 + k] = g0.attributes.skinIndex.getComponent(i, k); W[i * 4 + k] = g0.attributes.skinWeight.getComponent(i, k); }
      let fresh = 0;
      for (let q = 0; q < parts.length; q++) {
        let k = -1; for (let j = 0; j < 4; j++) if (I[i * 4 + j] === own[q] && W[i * 4 + j] > .001) k = j; if (k < 0) continue;
        if (!fresh) { P.fromBufferAttribute(pos, i); m.applyBoneTransform(i, P); m.localToWorld(P).applyMatrix4(toRoot); fresh = 1; } const share = parts[q].share(P, m); if (share < .004) continue;
        let free = 0; for (let j = 1; j < 4; j++) if (W[i * 4 + j] < W[i * 4 + free]) free = j; if (free === k) continue; const w = W[i * 4 + k] * share; if (W[i * 4 + free] > w) continue; W[i * 4 + k] += W[i * 4 + free] - w; W[i * 4 + free] = w; I[i * 4 + free] = base + q; hit++;
      }
    }
    if (!hit) continue;
    const g = new THREE.BufferGeometry(); g.name = g0.name; for (const k in g0.attributes) g.setAttribute(k, g0.attributes[k]); g.setIndex(g0.index); for (const u of g0.groups) g.addGroup(u.start, u.count, u.materialIndex); g.userData = g0.userData; g.boundingBox = g0.boundingBox; g.boundingSphere = g0.boundingSphere; g.setAttribute('skinIndex', new THREE.BufferAttribute(I, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(W, 4)); m.geometry = g;
    if (!done.has(sk)) done.set(sk, new THREE.Skeleton([...sk.bones, ...parts.map(p => p.bone)], [...sk.boneInverses, ...parts.map((p, q) => p.bone.matrix.clone().invert().multiply(sk.boneInverses[own[q]]))])); m.bind(done.get(sk), m.bindMatrix);
  }
}

export class Living {
  constructor(body) {
    this.b = body; this.on = 1; this.amount = 1; const n = body.n, parts = []; let seed = 7; this.random = () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; this.any = a => (this.random() * 2 - 1) * a;
    for (const [side, x] of [['left', 1], ['right', -1]]) parts.push({ name: side + 'EarTip', on: side + 'Fin', at: V(x * .111, 1.695, -.045), share: p => smooth(p.y, 1.675, 1.775) });
    // The jacket hangs from her shoulders: free at the hem, fixed above the chest. The zips and the hem band belong to it.
    const cloth = (p, m) => /jacket/.test(m.name) || p.y < 1.046 && p.y > 1.012 && Math.hypot(p.x, p.z) > .118 || Math.abs(Math.abs(p.x) - .0645) < .0045 && p.z > .070 && p.y < 1.306;
    for (const [name, x, z] of [['hemFrontLeft', 1, 1], ['hemFrontRight', -1, 1], ['hemBackLeft', 1, -1], ['hemBackRight', -1, -1]]) parts.push({ name, on: 'chest', at: V(x * .09, 1.235, z * .09), share: (p, m) => p.y < 1.235 && Math.abs(p.x) < .17 && cloth(p, m) ? smooth(1.235 - p.y, 0, .2) * smooth(x * p.x, -.05, .05) * smooth(z * p.z, -.06, .06) : 0, wall: V(-x, 0, -z).normalize() });
    parts.push({ name: 'hood', on: 'chest', at: V(0, 1.30, -.07), share: p => p.y > 1.25 && Math.abs(p.x) < .17 ? smooth(-p.z, .07, .16) : 0 });
    soften(body.root, n, parts); const D = (k, tip, o) => this[k] = new Dangle(n[k], tip, o); this.hang = [D('leftFin', V(0, .09, -.01), { w: 36, z: .25, most: 9, drag: .8 }), D('rightFin', V(0, .09, -.01), { w: 34, z: .25, most: 9, drag: .8 }), D('leftEarTip', V(.01, .10, -.02), { w: 25, z: .2, most: 24 }), D('rightEarTip', V(-.01, .10, -.02), { w: 23, z: .2, most: 24 })];
    for (const p of parts) if (p.wall) this.hang.push(D(p.name, V(0, -.2, 0), { w: 17 + this.random() * 3, z: .28, most: 6.5, drag: 1.6, wall: p.wall })); this.hang.push(D('hood', V(0, .07, -.10), { w: 26, z: .3, most: 5 }));
    const L = LIVING; this.fwd = new Spring(L.lean.speed, L.lean.damping); this.side = new Spring(L.lean.speed, L.lean.damping); this.drop = new Spring(L.drop.speed, L.drop.damping); this.low = 0; this.sink = new Spring(13, 1); this.duck = new Spring(L.duck.speed, .95); this.tip = new Spring(L.wall.speed, .95); this.away = new Spring(L.wall.speed, .95); this.headY = new Spring(L.look.speed, .9); this.headP = new Spring(L.look.speed, .9); this.need = this.lean = this.wallL = this.wallR = 0; this.grade = 0; this.tall = 1.66; this.turnV = 0; this.bow = 0; this.palm = { w: 0, t: 0, p: V(), n: V(-1), q: new THREE.Quaternion() }; this.interest = null; this.tick = 0; this.vel = V(); this.acc = V(); this.at = null;
    this.now = { hips: 0, chest: 0, roll: 0, bob: 0, pace: 0, shift: 0, turn: 0, look: 0, tip: 0, rest: 0 }; this.goal = { ...this.now }; this.next = 1; this.flick = 2; this.feet = { left: { r: V(), safe: V(), h: 0, slope: 0, twist: 0, roll: 0, toes: 0 }, right: { r: V(), safe: V(), h: 0, slope: 0, twist: 0, roll: 0, toes: 0 } };
  }
  /** Ground height under a boot, or null. The game sets `solid`; anything with floor(x, y, z, up, down, wide) will do. */
  floor(x, y, z, wide = .035) { return this.solid ? this.solid.floor(x, y, z, .42, .5, wide) : null; }
  /** Start of a frame: how she is moving, and what that does to her. */
  begin(dt, s) {
    this.amount = ease(this.amount, this.on ? 1 : 0, 10, dt); if (!this.on && this.amount < .002) this.amount = 0; this.dt = dt; const k = this.amount, L = LIVING, p = this.b.root.position, g = this.goal, now = this.now; this.leanF ??= 0; this.leanL ??= 0; this.down ??= 0; this.duckBy ??= 0; this.sideBy ??= 0; this.squeeze ??= 0; this.gazeY ??= 0; this.gazeP ??= 0; if (dt <= 0) return;
    if (!this.at || this.at.distanceTo(p) > .8) { this.at = p.clone(); this.vel.set(0, 0, 0); this.acc.set(0, 0, 0); }
    const v = p.clone().sub(this.at).divideScalar(dt); v.y = 0; this.at.copy(p); const a = v.clone().sub(this.vel).divideScalar(dt).clampLength(0, 60); this.vel.copy(v); this.acc.lerp(a, 1 - Math.exp(-16 * dt));
    const R = this.b.root.getWorldQuaternion(new THREE.Quaternion()).invert(), l = this.acc.clone().applyQuaternion(R), free = s.emote || s.dodge || s.air > .08 ? 0 : 1, most = L.lean.most * RAD, calm = 1 - .75 * (s.zoom || 0) * (s.aim || 0);
    const tilt = x => clamp(Math.atan(x / 9.8) * L.lean.give * 1.0, -most, most) * free * calm; this.leanF = this.fwd.to(tilt(l.z) + clamp(this.grade, -.6, .6) * L.lean.slope * RAD * free, dt) * k; this.leanL = this.side.to(tilt(l.x), dt) * k; this.into = l.x * free;
    if (s.landed > 1) this.drop.v += Math.min(7, s.landed) * L.drop.land; this.down = clamp(this.drop.to(.14 * (Math.abs(this.leanF) + Math.abs(this.leanL)), dt), -.02, L.drop.most) * k;
    const face = this.b.root.rotation.y; this.turnV = ease(this.turnV, clamp(wrap(face - (this.face ?? face)) / dt, -6, 6), 9, dt); this.face = face; this.sense(dt, s);
    // Her own height glides over stairs, while the boots take every step.
    { const y = p.y + this.grade * this.vel.length() * .05; if (this.solid && s.air < .05 && Math.abs(y - (this.rise?.x ?? 1e9)) < .5) { this.rise.to(y, dt); this.glide = clamp(this.rise.x - p.y, -.22, .22); } else { (this.rise ||= new Spring(13, .75)).x = y; this.rise.v = 0; this.glide = ease(this.glide || 0, 0, 20, dt); } }
    // Small differences. Walking, each new step draws its own (see `land`); standing, they wander slowly.
    const still = s.speed < .25; if (still && (this.next -= dt) < 0) { const q = L.rest; this.next = 1.4 + this.random() * 2.6; Object.assign(g, { shift: this.any(q.shift), turn: this.any(q.turn), look: this.random() < .6 ? this.any(q.glance) : 0, tip: this.any(2.5), rest: this.any(q.pace), hips: 0, chest: 0, roll: 0, bob: 0, pace: 0 }); } if (!still) { g.shift = g.turn = g.look = g.tip = 0; this.next = .8; }
    const quiet = s.emote || s.dodge ? 0 : 1; for (const q in now) now[q] = ease(now[q], g[q] * quiet, q === 'look' ? 5 : still ? 2.2 : 7, dt);
    if (still && (this.flick -= dt) < 0) { const [lo, hi] = L.rest.flick; this.flick = lo + this.random() * (hi - lo); if (!s.emote) { const e = this.random() < .5 ? 'left' : 'right'; this[e + 'EarTip'].kick(this.any(.6), -.5, -1.6 * k); this.again = this.random() < .5 ? [.13, e] : null; } } if (this.again && (this.again[0] -= dt) < 0) { this[this.again[1] + 'EarTip'].kick(this.any(.5), -.4, -1.3 * k); this.again = null; }
  }
  /** How much faster or slower this stride runs, and how fast her breathing clip plays. */
  get pace() { return 1 + (this.now.pace + clamp(this.grade, 0, .5) * .6) * this.amount; } // and shorter, quicker steps uphill
  get breath() { return 1 + this.now.rest * this.amount; }
  /** Looks around her: what hangs low in her path, how close the walls are, how steep the ground is. One of the three per frame, so it stays cheap. */
  sense(dt, s) {
    const o = this.solid, L = LIVING, p = this.b.root.position, v = this.vel.length(), on = o && s.air < .08; this.tick = (this.tick + 1) % 3;
    if (!on) { this.need = this.lean = this.wallL = this.wallR = 0; this.grade = ease(this.grade, 0, 8, dt); }
    const go = v > .3 ? Math.atan2(this.vel.x, this.vel.z) : this.face, fx = Math.sin(go), fz = Math.cos(go);
    if (on && this.tick === 0) this.look(go, v);
    if (on && this.tick === 1) { // walls beside her shoulders, from just behind to half a step ahead
      let l = 9, r = 9; const y = p.y; o.gather(p, this.face, [-.64, .64], [y + .95, y + 1.45], [-.15, .2 + v * .18], q => { for (const c of q) { if (c.x > .12) l = Math.min(l, c.x); if (c.x < -.12) r = Math.min(r, -c.x); } }); this.tight = Math.min(l, r) < .6 && l + r < 1.15; const near = x => clamp((L.wall.near - x) / .16, 0, 1); this.wallL = near(l); this.wallR = near(r);
      // A free left hand: the gun hangs in her right while the other trails along the wall.
      const t = this.palm, slow = !this.tight && v < L.touch.pace && s.aim < .05 && !(s.reload >= 0) && !s.emote && !s.dodge && s.crouch < .3; let hit = null;
      if (slow && l < L.touch.to + .05) { const c = Math.cos(this.face), n = Math.sin(this.face), lead = .13; hit = o.ray(V(p.x + n * lead, p.y + L.touch.high, p.z + c * lead), V(c, 0, -n), L.touch.to); if (hit && (hit.distance < L.touch.from || Math.abs(hit.face.normal.y) > .35)) hit = null; }
      if (hit) { t.n.copy(hit.face.normal).setY(0).normalize(); if (t.n.dot(V(Math.cos(this.face), 0, -Math.sin(this.face))) > 0) t.n.negate(); t.out = hit.distance; } t.hit = !!hit;
    }
    if (on && this.tick === 2) { const a = o.floor(p.x + fx * .35, p.y, p.z + fz * .35, .42, .5, 0), b = o.floor(p.x - fx * .35, p.y, p.z - fz * .35, .42, .5, 0); this.steep = a === null || b === null ? 0 : (a - b) / .7; }
    if (on) this.grade = ease(this.grade, (this.steep || 0) * Math.min(1, v / .8), 5, dt); { const t = this.palm; t.t = on && t.hit ? t.t + dt : 0; t.w = ease(t.w, t.t > L.touch.wait ? 1 : 0, L.touch.speed, dt); if (!on) t.hit = false; }
    const w = s.emote || s.dodge ? 0 : 1; this.duckBy = Math.max(0, this.duck.to(this.need * w, dt)); this.sideBy = this.tip.to(this.lean * w, dt); this.squeeze = this.away.to((this.wallR - this.wallL) * w, dt);
    // Something worth a glance, or the way round the next corner.
    let yaw = this.turnV * L.look.turn, pitch = 0; if (this.interest && w) { const d = this.interest.clone().sub(p); d.y -= 1.5; const a = wrap(Math.atan2(d.x, d.z) - this.face); if (Math.abs(a) < 1.9 && d.length() > .5) { yaw = a; pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); } }
    this.gazeY = this.headY.to(clamp(yaw, -L.look.yaw * RAD, L.look.yaw * RAD), dt); this.gazeP = this.headP.to(clamp(pitch, -L.look.pitch * RAD, L.look.pitch * RAD), dt);
  }
  /** The lowest thing over her path: how far her helmet has to come down, or sideways when only one side is blocked. */
  look(go, v) {
    const o = this.solid, D = LIVING.duck, p = this.b.root.position, far = Math.min(D.far, .45 + v * D.ahead), n = Math.ceil(far / .3) + 1, z0 = -.25, dz = (far - z0) / n, g = [], low = []; let y = p.y, lo = y, hi = y;
    for (let i = 0; i < n; i++) { const z = z0 + (i + .5) * dz, h = i && o.floor(p.x + Math.sin(go) * z, y, p.z + Math.cos(go) * z, .45, .6, 0); if (h !== null && h !== 0) y = h; g.push(y); lo = Math.min(lo, y); hi = Math.max(hi, y); low.push([9, 9, 9]); } // the ground under each stretch of the path, so that stairs ahead are not taken for a low ceiling
    const top = 1.66 + D.ears + .05;
    o.gather(p, go, [-D.wide, D.wide], [lo + 1.1, hi + top], [z0, far], q => { let a = 9, b = -9; for (const c of q) { a = Math.min(a, c.z); b = Math.max(b, c.z); } for (let i = Math.max(0, Math.floor((a - z0) / dz)), e = Math.min(n - 1, Math.floor((b - z0) / dz)); i <= e; i++) { const s = cut(cut(q, 'z', z0 + i * dz, 1), 'z', z0 + (i + 1) * dz, -1); for (const [k, x0, x1] of [[0, .05, 9], [1, -.05, .05], [2, -9, -.05]]) { const t = cut(cut(s, 'x', x0, 1), 'x', x1, -1); for (const c of t) low[i][k] = Math.min(low[i][k], c.y - g[i]); } } });
    let need = 0, side = 0, ears = 0;
    for (let i = 0; i < n; i++) { const m = low[i], all = Math.min(...m); if (all < 1.28) break; /* that is a wall, not a roof */ const d = Math.max(0, z0 + i * dz), soon = 1 - smooth(d, .30 + v * .12, .45 + v * D.ahead), by = c => clamp(this.tall + D.margin - c, 0, D.most);
      ears = Math.max(ears, clamp((this.tall + D.ears - all) / .12, 0, 1) * soon); const mid = by(m[1]), l = by(m[0]), r = by(m[2]); if (!mid && !!l !== !!r) { side = Math.abs(side) > soon ? side : (l ? -1 : 1) * soon; need = Math.max(need, .25 * Math.max(l, r) * soon); } else need = Math.max(need, Math.max(mid, l, r) * soon); }
    this.need = need; this.lean = side; this.earsDown = ears;
  }
  /** Hips, back and head, before the boots are put back where they belong. `w` = how far the gun is up. */
  hips(w) {
    const k = this.amount; if (!k) return; const b = this.b, n = b.n, q = this.now, L = LIVING, eu = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ')), h = .62, f = 1 - w, root = b.root, H = n.head, crown = () => H.localToWorld(V(0, .255, 0)).y - root.position.y;
    const roll = clamp(this.sideBy * L.wall.side + this.squeeze * L.wall.roll, -14, 14) * RAD * k, yaw = this.squeeze * L.wall.turn * RAD * k * f; // positive = towards her left
    n.hips.position.add(V(Math.sin(this.leanL) * h + q.shift * k - roll * .12, -this.down + (q.bob + this.low + this.glide) * k, Math.sin(this.leanF) * h)); n.hips.updateWorldMatrix(false, true);
    b.turn(n.hips, eu(this.leanF * .45, (q.hips + q.turn) * RAD * k, -this.leanL * .5 + q.roll * RAD * k)); b.turn(n.spine, eu(this.leanF * .3 + this.down * .9, (q.chest - q.hips) * RAD * k * .5 + yaw * .5, -this.leanL * .25 - q.roll * RAD * k * .6 - roll * .5)); b.turn(n.chest, eu(this.leanF * .15 + this.down * .9, (q.chest - q.hips) * RAD * k * .5 + yaw * .5, -this.leanL * .15 - q.roll * RAD * k * .4 - roll * .5));
    const gy = ((q.look * .5 - q.chest * .4) * RAD + this.gazeY * .5) * k * f - yaw * .5, gp = (-this.leanF * .35 - this.down * .75 - this.gazeP * .5) * k * f, gr = (this.leanL * .32 * k + q.tip * RAD * k * .5 + roll * .3) * f; for (const j of ['neck', 'head']) b.turn(n[j], eu(gp, gy, gr));
    // The duck. Her back bends with what is missing, and her knees give the rest, so that her helmet drops by exactly that much.
    const c0 = crown(); this.tall = c0 > this.tall ? c0 : ease(this.tall, c0, 2.5, this.dt); const D = this.duckBy * k; this.bow = 0; if (D < .002) return;
    const bend = Math.min(L.duck.bend * RAD, D * 3.7 * (1 - L.duck.knees)) * f, share = { spine: .42, chest: .34, neck: .14, head: -.30 }; this.bow = bend;
    for (const j in share) b.turn(n[j], eu(bend * share[j], 0, 0)); n.hips.position.y -= clamp(crown() - c0 + D, 0, L.duck.most); n.hips.position.z -= bend * .16; n.hips.updateWorldMatrix(false, true);
  }
  /** Her left hand on the wall beside her: where, which way, and how much. */
  hand() {
    const t = this.palm, k = t.w * this.amount; if (k < .01 || !t.out) return null; const p = this.b.root.position, c = Math.cos(this.face), s = Math.sin(this.face), lead = .13, T = LIVING.touch, sway = Math.sin(this.b.phase * Math.PI * 2) * .012;
    const fwd = V(t.n.z, 0, -t.n.x); if (fwd.dot(V(s, 0, c)) < 0) fwd.negate(); const into = t.n.clone().negate(), fingers = fwd.multiplyScalar(.80).addScaledVector(UP, .42).addScaledVector(into, .30).normalize(), x = into.clone().addScaledVector(fingers, -into.dot(fingers)).normalize().negate(), y = fingers.clone().negate(), z = V().crossVectors(x, y);
    t.p.set(p.x + s * lead + c * t.out, p.y + T.high + sway, p.z + c * lead - s * t.out).addScaledVector(fingers, -.155).addScaledVector(t.n, .010); t.q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)); return { p: t.p, q: t.q, w: smooth(k, 0, 1) };
  }
  /** A boot has just touched down: the other one draws where its next step goes. */
  land(k, v, stance) {
    if (!this.amount) return; const o = this.feet[k === 'left' ? 'right' : 'left'], S = LIVING.step, g = this.goal, go = clamp(v / 1.4, 0, 1), sign = k === 'left' ? 1 : -1; if (v < .3) { o.r.set(0, 0, 0); return; }
    // In a turn the boot goes a little further in, so that her hips pass over it half-way through the step.
    o.r.set(this.any(S.side) + clamp(this.into * stance * stance / 8, -.09, .09), 0, this.any(S.along) * Math.min(1, v / 3)); o.toes = this.any(S.toes) * RAD;
    Object.assign(g, { hips: (this.any(.8) + sign * .2) * S.hips * go, chest: this.any(S.chest) * go, roll: this.any(1.1) * go, bob: this.any(S.bob) * go, pace: this.any(S.pace) });
  }
  /** Picks the spot for the next step while the boot is still in the air: where the whole sole fits, so a little shorter or longer on stairs. */
  plan(k, touch, left) {
    const f = this.feet[k]; f.left = left; if (!this.solid || !this.amount) { f.safe.set(0, 0, 0); f.goal = null; return; } if (left > .34 || (f.tick = (f.tick || 0) + 1) % 2) return;
    const p = this.b.root.position, c = Math.cos(this.face), s = Math.sin(this.face), q = touch.p.clone().add(f.r), x = p.x + q.x * c + q.z * s + this.vel.x * left, z = p.z - q.x * s + q.z * c + this.vel.z * left, h = d => this.solid.floor(x + s * d, p.y, z + c * d, .42, .6, 0); let best = null;
    for (const d of LIVING.foot.seek) { const m = h(d), a = h(d - .15), b = h(d + .10); if (m === null || a === null || b === null) continue; best ??= [0, m]; const u = (m - a) / .15, w = (b - m) / .10; if (Math.abs(u) < .6 && Math.abs(w) < .6 && Math.abs(u - w) < .35) { best = [d, m]; break; } }
    f.safe.set(0, 0, best ? best[0] : 0); f.goal = best ? best[1] : null;
  }
  /** Lifts the gun off a thigh that comes up high, on a slope or in a deep step. */
  clear(at, q, dt) {
    const n = this.b.n, want = V(); if (this.amount) for (const k of ['left', 'right']) { const leg = new THREE.Line3(n[k + 'UpperLeg'].getWorldPosition(V()), n[k + 'LowerLeg'].getWorldPosition(V())); for (const [x, y] of [[.45, -.01], [.36, -.01], [.27, -.03], [.17, -.13], [.18, -.20]]) { const g = V(x, y, 0).applyQuaternion(q).add(at), d = g.clone().sub(leg.closestPointToPoint(g, true, V())), l = d.length(), lack = LIVING.gun.off - l; if (lack > want.y / .75) want.set(Math.sin(this.face) * .66 * lack, .75 * lack, Math.cos(this.face) * .66 * lack); } }
    return (this.shove ||= V()).lerp(want.multiplyScalar(this.amount), 1 - Math.exp(-(want.lengthSq() > this.shove.lengthSq() ? 45 : 9) * dt));
  }
  /** Ears, jacket and hood, last of all. */
  finish(dt) { const e = this.fold = ease(this.fold || 0, (this.earsDown || 0) * this.amount, 11, dt); if (e > .01) for (const k of ['leftFin', 'rightFin']) this.b.turn(this.b.n[k], new THREE.Quaternion().setFromAxisAngle(V(-1, 0, 0).applyQuaternion(this.b.root.quaternion.clone().invert().multiply(this.b.n.head.getWorldQuaternion(new THREE.Quaternion()))), 1.15 * e)); if (this.amount) for (const d of this.hang) d.update(dt, this.b, this.amount); }
}
export { wrap, ease, clamp, UP, RAD };
