// Jumping and landing from physics: she squats to load her legs, pushes off until they are straight, tucks as she slows towards the top,
// and reaches for the ground when it is about to arrive. The landing itself is a spring that her hips hit with their real falling speed (`drop` in living.js).
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), RAD = Math.PI / 180, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x)), mix = (a, b, k) => a + (b - a) * k;
/** Metres, seconds, degrees. Pairs are [standing, running]. */
export const LEAP = {
  squat: [.31, .11], bend: [46, 11], fold: 17, back: .45,                 // how deep she loads before the jump, how far her back bends with it, how far it folds as she catches a landing on the spot, and how far her hips go back (share of the depth)
  push: { time: .15, reach: .15, heel: 48 },              // after take-off her toes stay down this long and this far, heel up
  tuck: { lead: [.15, .30], trail: [.11, .22] },          // how high each boot comes at the top
  split: { lead: [.03, .36], trail: [-.05, -.40] }, kick: [14, 50], // how far the legs part, and how far the trailing heel kicks up
  land: { time: .20, lead: [.05, .20], trail: [-.06, -.16], toes: 14, width: .105 }, // starts reaching this long before the ground; where the boots go; toes first
  swing: 13,                                              // how fast her rear leg comes back after a running jump, per second
  lean: 9, gravity: 14, jump: 5.3,
};
/** Her legs from take-off to landing in the approved running-jump video, in even steps of the flight: thigh, shin and boot in degrees, forward and toes up are positive. She pushes off with one leg and lands on the other. */
const FILM = {
  push: [[-9, -21, -29, -35, -41, -46, -50, -54, -55, -57, -60, -61, -61, -61, -61, -60, -56, -49, -36], [-40, -41, -49, -55, -64, -70, -77, -82, -88, -93, -97, -101, -108, -113, -120, -128, -139, -144, -147], [-30, -52, -65, -70, -75, -81, -90, -93, -96, -100, -106, -109, -113, -120, -128, -134, -140, -143, -146]],
  lead: [[82, 84, 86, 86, 87, 87, 86, 84, 84, 82, 79, 76, 72, 70, 66, 64, 60, 52, 36], [-48, -31, -15, -5, 3, 11, 19, 24, 29, 33, 37, 40, 44, 46, 47, 45, 39, 28, 7], [-37, -12, 0, 9, 18, 24, 29, 33, 37, 40, 42, 45, 49, 55, 58, 57, 53, 44, 24]],
};
/** The same for a jump on the spot, from Patrick's standing-jump video, matched to the real flight by height: both legs push, one is tucked a little higher. lean = body forward. */
const SPOT = {
  push: [[9, 7, 9, 9, 9, 10, 10, 12, 19, 28, 43, 47, 48, 53, 53, 53, 56, 58, 54, 48, 38, 24, 20, 17, 20], [-4, -1, -2, -3, -4, -6, -9, -14, -21, -34, -65, -71, -75, -76, -77, -78, -73, -64, -54, -38, -21, -3, 2, 3, -3], [-17, -24, -25, -27, -31, -36, -41, -46, -49, -53, -66, -72, -73, -78, -77, -61, -64, -63, -52, -47, -33, -19, -17, -18, -13]],
  lead: [[9, 7, 9, 9, 9, 11, 14, 17, 23, 33, 58, 60, 70, 77, 80, 82, 83, 82, 78, 69, 49, 27, 20, 17, 20], [-4, -1, -2, -3, -4, -7, -13, -23, -34, -42, -69, -75, -78, -77, -75, -70, -68, -64, -58, -44, -27, -8, 1, 3, -3], [-17, -24, -25, -27, -31, -36, -41, -46, -49, -53, -66, -72, -73, -78, -77, -61, -64, -63, -52, -47, -33, -19, -17, -18, -13]],
  lean: [2, 3, 3, 4, 6, 7, 9, 10, 13, 15, 17, 18, 19, 20, 21, 22, 22, 22, 21, 22, 23, 22, 21, 18, 17],
};
const film = (row, u) => { const x = clamp(u, 0, 1) * (row.length - 1), i = Math.min(row.length - 2, Math.floor(x)); return mix(row[i], row[i + 1], x - i); };
export class Leap {
  constructor(body) { this.b = body; this.w = 0; this.sink = 0; this.t = 0; this.lead = 'left'; this.foot = { left: { p: V(), q: Q(), ball: V() }, right: { p: V(), q: Q(), ball: V() } }; }
  /** s.wind: 0 to 1 while she loads the jump. */
  update(dt, s) {
    const b = this.b, L = LEAP, fly = !s.ground && (s.air > .05 || s.vy > 0), run = smooth(s.speed / 4), pick = a => mix(a[0], a[1], smooth(s.speed / 2.5)), root = b.root, feet = b.foot; if (dt <= 0) return;
    if (fly && !this.fly) { this.t = 0; this.from = root.position.y; this.up = s.vy > 1; /* the boot that carried her pushes off, the other leads */ this.lead = feet.left.on && !feet.right.on ? 'right' : feet.right.on && !feet.left.on ? 'left' : this.lead; this.run = run; }
    if (!fly && this.fly) this.hit = 1; this.fly = fly; this.t += dt; const load = s.wind || 0; this.sink += ((fly ? 0 : pick(L.squat) * smooth(load)) - this.sink) * (1 - Math.exp(-(load ? 60 : 16) * dt)); this.bend = this.sink / pick(L.squat) * pick(L.bend) * RAD; this.still = 1 - smooth(s.speed / 1.5);
    this.w += ((fly ? 1 : 0) - this.w) * (1 - Math.exp(-(fly ? 45 : 38) * dt)); if (!fly && this.w < .01) this.w = 0; /* the rear leg of a running jump takes a moment longer to swing back under her */ this.rear = fly ? this.w : (this.rear || 0) * Math.exp(-mix(38, L.swing, this.film || 0) * dt); if (this.rear < .01) this.rear = 0; const pitch = fly ? (clamp(s.vy / L.jump, -1, 1) * L.lean * this.run + film(SPOT.lean, this.u || 0) * (this.spot || 0)) * RAD : 0; this.pitch = (this.pitch || 0) + (pitch - (this.pitch || 0)) * (1 - Math.exp(-9 * dt)); if (!this.w || !fly) return;
    // How long until the ground arrives.
    const down = left => s.vy < 0 ? 1 - smooth(left / L.land.time) : 0, o = b.living.solid, f = o ? o.floor(root.position.x + Math.sin(root.rotation.y + s.move) * s.speed * .12, root.position.y, root.position.z + Math.cos(root.rotation.y + s.move) * s.speed * .12, .3, 12) : 0, high = f === null ? 9 : Math.max(0, root.position.y - f), g = L.gravity, left = (s.vy + Math.sqrt(s.vy * s.vy + 2 * g * high)) / g; this.left = left;
    // Where she is in the film: by speed on the way up, by the time left on the way down, so gravity sets the pace and a longer fall waits at the top.
    { const half = L.jump / g, u = s.vy > 0 ? .5 * (1 - Math.min(1, s.vy / L.jump)) : 1 - .5 * clamp(left / half, 0, 1); this.u = this.t <= dt ? (this.up ? u : .5) : Math.max(this.u, Math.min(u, this.u + dt * 2.6)); this.film = smooth(s.speed / 3.4) * Math.max(0, Math.cos(s.move || 0)); if (this.t <= dt) this.spot = this.up ? this.still : 0; this.off = this.up ? 1 - smooth(this.t / .09) : 0; this.down = down(left); }
    const top = 1 - Math.pow(clamp(Math.abs(s.vy) / L.jump, 0, 1), 1.6), off = this.up ? 1 - smooth(this.t / L.push.time) : 0, low = down(left), part = this.up ? smooth(this.t / .22) : .6, r = this.run, at = a => mix(a[0], a[1], r), turn = s.move || 0;
    for (const k of ['left', 'right']) {
      const side = k === 'left' ? 1 : -1, lead = k === this.lead, n = lead ? 'lead' : 'trail', F = b.flat[k]; let y = at(L.tuck[n]) * Math.max(top, .25 * (1 - off)), z = at(L.split[n]) * part, heel = lead ? 10 * top : at(L.kick) * Math.max(top, .3);
      if (off > 0) { const push = -Math.min(root.position.y - this.from, L.push.reach); y = mix(y, lead && r > .4 ? y : push, off); heel = mix(heel, lead && r > .4 ? heel : L.push.heel, off); z = mix(z, lead ? z : -.10 * r - .02, off); }
      y = mix(y, 0, low); z = mix(z, at(L.land[n]), low); heel = mix(heel, L.land.toes, low);
      const spin = Q().setFromAxisAngle(V(1, 0, 0), heel * RAD), T = this.foot[k]; T.ball.copy(F.off).applyQuaternion(spin); T.p.set(side * L.land.width + Math.sin(turn) * z, F.ball.y + y, F.ball.z * .5 + Math.cos(turn) * z).sub(T.ball); T.q.copy(spin).multiply(F.q);
    }
  }
  weight(k) { return k === this.lead ? this.w : Math.max(this.w, this.rear || 0); }
  /** Which way a knee points: the leg code's own way, or the film's. */
  aim(k, pole, R) { const v = this.knee?.[k], l = v ? Math.min(1, v.length()) * this.weight(k) : 0; return l > .01 ? pole.lerp(v.clone().normalize().applyQuaternion(R), l).normalize() : pole; }
  /** Puts one leg where it belongs in the air. p, q, ball are the clip's boot in world space and are changed in place. */
  pose(k, p, q, ball) {
    const W = this.weight(k); this.knee ||= { left: V(), right: V() }; this.knee[k].set(0, 0, 0); if (!W) return; const b = this.b, r = b.root, T = this.foot[k], R = r.getWorldQuaternion(Q()), P = T.p.clone(), t = T.q.clone(), B = T.ball.clone();
    for (const [set, share] of [[SPOT, this.spot || 0], [FILM, this.film]]) if (share > .01) { // the legs of the film, hung from her hips
      const lead = k === this.lead, spot = set === SPOT, row = set[lead ? 'lead' : 'push'], [th, sh, ft] = row.map(a => film(a, this.u) * RAD), n = b.n, H = n[k + 'UpperLeg'].getWorldPosition(V()).sub(r.position).applyQuaternion(R.clone().invert()), l1 = n[k + 'LowerLeg'].position.length(), l2 = n[k + 'Foot'].position.length(), F = b.flat[k];
      const A = V(H.x * .9, H.y - l1 * Math.cos(th) - l2 * Math.cos(sh), H.z + l1 * Math.sin(th) + l2 * Math.sin(sh)), flat = lead || spot ? this.down : 0, pitch = mix(-ft, 0, flat); if (flat) A.y = mix(A.y, F.ball.y - F.off.y, flat); /* the landing boot finds the ground, flat as in the film */
      const spin = Q().setFromAxisAngle(V(1, 0, 0), pitch), w = share * (lead && !spot ? 1 : 1 - this.off); P.lerp(A, w); t.slerp(spin.clone().multiply(F.q), w); B.lerp(F.off.clone().applyQuaternion(spin), w); this.knee[k].lerp(V(0, -Math.cos(th), Math.sin(th)), w); /* the knee hangs where the film has the thigh, also when the boot is up behind her */
    }
    p.lerp(P.applyQuaternion(R).add(r.position), W); q.slerp(R.clone().multiply(t), W); ball.lerp(B.applyQuaternion(R), W);
  }
}
