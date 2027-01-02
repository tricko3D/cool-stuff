// Every direction from her own walk and run. The body (hip bounce, chest, arms, gun) is taken from those two clips, backwards in time when she backs up;
// her boots get new paths that point where she goes: straight back while they carry her, a smooth swing in between. The results are ordinary clips.
import * as THREE from 'three';
/** Smallest distance between the middles of her boots, side by side, m. */ const GAP = .175, FEET = .7;
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), RAD = Math.PI / 180, mix = (a, b, k) => a + (b - a) * k, smooth = x => (x = Math.min(1, Math.max(0, x)), x * x * (3 - 2 * x));
/** What to play by direction, in steps of 45 degrees to her left from straight ahead: slow, quick, crouched. */
export const DIRS = [['walk', 'run', 'crouch_walk'], ['ahead_left', 'ahead_left_run', 'crouch_ahead_left'], ['strafe_left', 'strafe_left_run', 'crouch_left'], ['walk_back_left', 'jog_back_left', 'crouch_back_left'], ['walk_back', 'jog_back', 'crouch_back'], ['walk_back_right', 'jog_back_right', 'crouch_back_right'], ['strafe_right', 'strafe_right_run', 'crouch_right'], ['ahead_right', 'ahead_right_run', 'crouch_ahead_right']];
/** The feel of each kind of step. speed m/s, cycle s (left, right), duty = share of it a boot is down, lift m, heel = degrees the heel is up at landing, at leaving, at its highest in the air, drop = hips lower by m (strafing she stays at her walking height),
 * bob and turn = how much of the clip's hip bounce and hip turn stays, lean = degrees forward, apart = least m added to each side between her boots (more is added by itself where they would touch), hips = degrees they turn towards where she goes; her boots turn with them by FEET of that. */
export const STEPS = {
  walk: { ahead: { speed: 1.3, cycle: .92, duty: .60, lift: .07, heel: [-10, 32, 38], drop: .03, bob: 1, turn: .8, lean: 0, apart: 0, hips: 18 }, side: { speed: 1.2, cycle: .56, duty: .57, lift: .06, heel: [12, 24, 26], drop: -.018, bob: .8, turn: .5, lean: 0, apart: 0, hips: 30 }, back: { speed: 1.15, cycle: .90, duty: .60, lift: .07, heel: [26, -8, 22], drop: .045, bob: .8, turn: .7, lean: 3, apart: .01, hips: 0 } },
  run: { ahead: { speed: 3.2, cycle: .74, duty: .34, lift: .20, heel: [-4, 34, 62], drop: .05, bob: .9, turn: .8, lean: 2, apart: 0, hips: 24 }, side: { speed: 1.95, cycle: .42, duty: .46, lift: .08, heel: [16, 28, 34], drop: -.045, bob: .6, turn: .5, lean: 0, apart: 0, hips: 32 }, back: { speed: 2.5, cycle: .68, duty: .40, lift: .15, heel: [24, -10, 52], drop: .06, bob: .7, turn: .8, lean: 5, apart: .01, hips: 0 } },
  crouch: { ahead: { speed: .95, cycle: .88, duty: .62, lift: .06, heel: [-6, 24, 28], drop: 0, bob: 1, turn: .8, lean: 0, apart: 0, hips: 12 }, side: { speed: .90, cycle: .62, duty: .60, lift: .055, heel: [8, 16, 18], drop: 0, bob: .8, turn: .5, lean: 0, apart: 0, hips: 16 }, back: { speed: .90, cycle: .88, duty: .62, lift: .06, heel: [22, -4, 20], drop: 0, bob: .9, turn: .8, lean: 0, apart: .01, hips: 0 } },
};
/** Makes the missing directions and hands them to her as clips. */
export function directions(body) {
  const { n, a, mixer, root } = body, legs = ['left', 'right'], pose = (c, t) => { for (const [b, p, q] of pose.kept) { b.position.copy(p); b.quaternion.copy(q); } for (const k in a) for (const z of ['lo', 'up']) a[k][z].setEffectiveWeight(a[k] === c ? 1 : 0); for (const z of ['lo', 'up']) { c[z].time = ((t % 1) + 1) % 1 * c.d; c[z].timeScale = 0; } mixer.update(0); pose.kept.forEach(([b, p, q]) => { p.copy(b.position); q.copy(b.quaternion); }); root.updateWorldMatrix(true, true); };
  pose.kept = []; n.hips.traverse(b => { if (!b.isMesh) pose.kept.push([b, b.position.clone(), b.quaternion.clone()]); });
  for (const [quick, kind, from] of [[0, 'walk', 'walk'], [1, 'run', 'run'], [2, 'crouch', 'crouch_walk']]) {
    const src = a[from]; if (!src?.plant) continue; const mid = {}; for (const k of legs) { const s = src.touch[k].at, len = src.plant[k].filter(Boolean).length / src.plant[k].length; mid[k] = s + len / 2; }
    // Her flat boots from the walk, and the clip's average hips.
    const flat = {}; { const w = a.walk; for (const k of legs) { const len = w.plant[k].filter(Boolean).length / w.plant[k].length; pose(w, w.touch[k].at + len * .4); const f = n[k + 'Foot'], t = n[k + 'Toes'], p = f.getWorldPosition(V()), b = t.getWorldPosition(V()); flat[k] = { q: f.getWorldQuaternion(Q()), off: b.clone().sub(p), ball: b, toes: t.quaternion.clone() }; } body.flat = flat; }
    const mean = V(), turn = Q(); for (let i = 0; i < 24; i++) { pose(src, i / 24); mean.add(n.hips.getWorldPosition(V()).divideScalar(24)); const q = n.hips.getWorldQuaternion(Q()); i ? turn.slerp(q, 1 / (i + 1)) : turn.copy(q); }
    DIRS.forEach((names, dir) => {
      if (!dir) return; const name = names[quick], move = (dir > 4 ? dir - 8 : dir) * Math.PI / 4, c = Math.cos(move), s = Math.sin(move), T = STEPS[kind], A = c > 0 ? T.ahead : T.back, k2 = s * s, o = {}; for (const k in T.side) o[k] = Array.isArray(T.side[k]) ? T.side[k].map((v, i) => mix(A[k][i], v, k2)) : mix(A[k], T.side[k], k2);
      const back = c < -.1, d = V(s, 0, c), F = Math.round(o.cycle * 60), R = o.speed * o.cycle * o.duty, air = o.speed * o.cycle * (1 - o.duty), tracks = [...src.lo.getClip().tracks, ...src.up.getClip().tracks].map(t => { const i = t.name.lastIndexOf('.'), b = n[t.name.slice(0, i)], p = t.name.slice(i + 1); return b && b[p] ? { t, b, p, v: [] } : null; }).filter(Boolean);
      const yaw = (back ? -Math.sign(s) * Math.abs(Math.sin(2 * move)) * .7 : s) * o.hips * RAD, aim = Q().setFromAxisAngle(V(0, 1, 0), yaw), foot = Q().setFromAxisAngle(V(0, 1, 0), yaw * FEET), lean = Q().setFromAxisAngle(V(1, 0, 0), o.lean * RAD);
      // Where a boot is along her way at each moment, and how far apart the two must be so that they never touch.
      const path = w => { if (w <= o.duty) return R / 2 - R * w / o.duty; const x = (w - o.duty) / (1 - o.duty), y = x * x, z = y * x, h = -air * mix(1, .45, k2); return R * (3 * y - 2 * z - .5) + h * (2 * z - 3 * y + x); };
      let apart = o.apart; for (let i = 0; i < 48; i++) { const by = path(i / 48) - path((i / 48 + .5) % 1), clear = Math.sqrt(Math.max(0, 1 - (by * c / .42) ** 2)) * GAP; apart = Math.max(apart, (clear - (flat.left.ball.x - flat.right.ball.x) - by * s) / 2); }
      for (let i = 0; i <= F; i++) {
        const u = i / F % 1; pose(src, mid.left + (back ? -1 : 1) * (u - o.duty / 2)); const chest = n.spine.getWorldQuaternion(Q()).premultiply(lean), p = n.hips.getWorldPosition(V()), q = turn.clone().slerp(n.hips.getWorldQuaternion(Q()), o.turn).premultiply(aim);
        p.set(mean.x + (p.x - mean.x) * o.turn, mean.y + (p.y - mean.y) * o.bob - o.drop, mean.z + (p.z - mean.z) * o.bob); n.hips.position.copy(n.hips.parent.worldToLocal(p)); body.face(n.hips, q); body.face(n.spine, chest); n.hips.updateWorldMatrix(false, true);
        for (const k of legs) {
          const f = flat[k], side = k === 'left' ? 1 : -1, w = (u + (side < 0 ? .5 : 0)) % 1, g = w / o.duty, x = (w - o.duty) / (1 - o.duty); const go = path(w); let up = 0, heel; const [H0, H1, H2] = o.heel;
          if (w <= o.duty) heel = H0 * (1 - smooth(g / .35)) + H1 * smooth((g - .55) / .45);
          else { const peak = back ? .62 : .42, e = x < peak ? smooth(x / peak) : smooth((1 - x) / (1 - peak)); up = o.lift * e; heel = mix(x < peak ? H1 : H0, H2, e); }
          const spin = foot.clone().multiply(Q().setFromAxisAngle(V(1, 0, 0), heel * RAD)), level = Q().setFromAxisAngle(V(1, 0, 0).applyQuaternion(foot), -heel * RAD), ball = V(f.ball.x + side * apart, f.ball.y + up + (heel < 0 ? -Math.sin(heel * RAD) * .17 : 0), f.ball.z * .5 - .02 * k2 * side * Math.sign(s)).addScaledVector(d, go);
          body.reach(n[k + 'UpperLeg'], n[k + 'LowerLeg'], n[k + 'Foot'], ball.clone().sub(f.off.clone().applyQuaternion(spin)), spin.clone().multiply(f.q), V(side * .12, 0, 1).applyQuaternion(foot), 1);
          n[k + 'Toes'].quaternion.copy(f.toes); if (w <= o.duty && heel > 0) body.turn(n[k + 'Toes'], level);
        }
        for (const t of tracks) { const l = t.b[t.p].toArray(), z = t.v.length - l.length; if (l.length === 4 && z >= 0 && l[0] * t.v[z] + l[1] * t.v[z + 1] + l[2] * t.v[z + 2] + l[3] * t.v[z + 3] < 0) for (let j = 0; j < 4; j++) l[j] = -l[j]; t.v.push(...l); }
      }
      const at = Array.from({ length: F + 1 }, (_, i) => i / 60), clip = new THREE.AnimationClip(name, F / 60, tracks.map(({ t, v }) => new t.constructor(t.name, at, v))); clip.userData = { speed: o.speed * o.cycle * 60 / F, loop: true, heading: move / RAD, plant_left: [0, o.duty], plant_right: [.5, (.5 + o.duty) % 1] }; clip.userData.apart = apart; body.add(name, clip);
    });
  }
  for (const k in a) for (const z of ['lo', 'up']) a[k][z].setEffectiveWeight(0); for (const [b, p, q] of pose.kept) { b.position.copy(p); b.quaternion.copy(q); }
}
