// Jumping and landing from physics: she squats to load her legs, pushes off until they are straight, tucks as she slows towards the top,
// and reaches for the ground when it is about to arrive. The landing itself is a spring that her hips hit with their real falling speed (`drop` in living.js).
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), RAD = Math.PI / 180, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x)), mix = (a, b, k) => a + (b - a) * k;
/** Metres, seconds, degrees. Pairs are [standing, running]. */
export const LEAP = {
  squat: [.15, .07], bend: 16,                            // how deep she loads before the jump, and how far her back bends with it
  push: { time: .15, reach: .15, heel: 48 },              // after take-off her toes stay down this long and this far, heel up
  tuck: { lead: [.15, .30], trail: [.11, .22] },          // how high each boot comes at the top
  split: { lead: [.03, .36], trail: [-.05, -.40] }, kick: [14, 50], // how far the legs part, and how far the trailing heel kicks up
  land: { time: .20, lead: [.05, .20], trail: [-.06, -.16], toes: 14, width: .105 }, // starts reaching this long before the ground; where the boots go; toes first
  lean: 9, gravity: 14, jump: 5.3,
};
export class Leap {
  constructor(body) { this.b = body; this.w = 0; this.sink = 0; this.t = 0; this.lead = 'left'; this.foot = { left: { p: V(), q: Q(), ball: V() }, right: { p: V(), q: Q(), ball: V() } }; }
  /** s.wind: 0 to 1 while she loads the jump. */
  update(dt, s) {
    const b = this.b, L = LEAP, fly = !s.ground && (s.air > .05 || s.vy > 0), run = smooth(s.speed / 4), pick = a => mix(a[0], a[1], run), root = b.root, feet = b.foot; if (dt <= 0) return;
    if (fly && !this.fly) { this.t = 0; this.from = root.position.y; this.up = s.vy > 1; /* the boot that carried her pushes off, the other leads */ this.lead = feet.left.on && !feet.right.on ? 'right' : feet.right.on && !feet.left.on ? 'left' : this.lead; this.run = run; }
    if (!fly && this.fly) this.hit = 1; this.fly = fly; this.t += dt; const load = s.wind || 0; this.sink += ((fly ? 0 : pick(L.squat) * smooth(load)) - this.sink) * (1 - Math.exp(-(load ? 60 : 16) * dt)); this.bend = this.sink / L.squat[0] * L.bend * RAD;
    this.w += ((fly ? 1 : 0) - this.w) * (1 - Math.exp(-(fly ? 45 : 38) * dt)); if (!fly && this.w < .01) this.w = 0; const pitch = fly ? clamp(s.vy / L.jump, -1, 1) * L.lean * this.run * RAD : 0; this.pitch = (this.pitch || 0) + (pitch - (this.pitch || 0)) * (1 - Math.exp(-9 * dt)); if (!this.w || !fly) return;
    // How long until the ground arrives.
    const o = b.living.solid, f = o ? o.floor(root.position.x + Math.sin(root.rotation.y + s.move) * s.speed * .12, root.position.y, root.position.z + Math.cos(root.rotation.y + s.move) * s.speed * .12, .3, 12) : 0, high = f === null ? 9 : Math.max(0, root.position.y - f), g = L.gravity, left = (s.vy + Math.sqrt(s.vy * s.vy + 2 * g * high)) / g; this.left = left;
    const top = 1 - Math.pow(clamp(Math.abs(s.vy) / L.jump, 0, 1), 1.6), off = this.up ? 1 - smooth(this.t / L.push.time) : 0, down = s.vy < 0 ? 1 - smooth(left / L.land.time) : 0, part = this.up ? smooth(this.t / .22) : .6, r = this.run, at = a => mix(a[0], a[1], r), turn = s.move || 0;
    for (const k of ['left', 'right']) {
      const side = k === 'left' ? 1 : -1, lead = k === this.lead, n = lead ? 'lead' : 'trail', F = b.flat[k]; let y = at(L.tuck[n]) * Math.max(top, .25 * (1 - off)), z = at(L.split[n]) * part, heel = lead ? 10 * top : at(L.kick) * Math.max(top, .3);
      if (off > 0) { const push = -Math.min(root.position.y - this.from, L.push.reach); y = mix(y, lead && r > .4 ? y : push, off); heel = mix(heel, lead && r > .4 ? heel : L.push.heel, off); z = mix(z, lead ? z : -.10 * r - .02, off); }
      y = mix(y, 0, down); z = mix(z, at(L.land[n]), down); heel = mix(heel, L.land.toes, down);
      const spin = Q().setFromAxisAngle(V(1, 0, 0), heel * RAD), T = this.foot[k]; T.ball.copy(F.off).applyQuaternion(spin); T.p.set(side * L.land.width + Math.sin(turn) * z, F.ball.y + y, F.ball.z * .5 + Math.cos(turn) * z).sub(T.ball); T.q.copy(spin).multiply(F.q);
    }
  }
  /** Puts one leg where it belongs in the air. p, q, ball are the clip's boot in world space and are changed in place. */
  pose(k, p, q, ball) { if (!this.w) return; const r = this.b.root, T = this.foot[k], R = r.getWorldQuaternion(Q()), t = R.clone().multiply(T.q), P = T.p.clone().applyQuaternion(R).add(r.position); p.lerp(P, this.w); q.slerp(t, this.w); ball.lerp(T.ball.clone().applyQuaternion(R), this.w); }
}
