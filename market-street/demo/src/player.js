import * as THREE from 'three';
const H = 1.67, R = .26, STEP = .4; const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)); const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
export class Player {
  constructor(solid) { this.solid = solid; this.stoop = 0; /* how much of her height she can duck away by herself: a low branch must not stop her */ this.pos = new THREE.Vector3(1.2, .2, 2); this.vel = new THREE.Vector3(); this.yaw = 0; this.face = Math.PI; this.pitch = -.08; this.ground = true; this.safe = this.pos.clone(); this.shown = this.pos.y; this.crouch = 0; this.aim = 0; this.hold = 0; this.air = 0; this.kick = 0; this.step = 0; this.shake = 0; this.speed = 0; this.landed = 0; this.twist = 0; }
  /** True above open air, so she cannot leap off the rooftop. */
  over() { const y = this.solid.floor(this.pos.x, this.pos.y, this.pos.z, .45, 12, 0); return y === null || y < -.08; }
  update(dt, k) {
    const aiming = k.aim || this.hold > 0; this.hold -= dt; this.aim = damp(this.aim, aiming ? 1 : 0, 14, dt); this.zoom = damp(this.zoom || 0, k.aim ? 1 : 0, 12, dt); this.crouch = damp(this.crouch, k.crouch ? 1 : 0, 12, dt);
    const sy = Math.sin(this.yaw), cy = Math.cos(this.yaw), len = Math.min(1, Math.hypot(k.x, k.y)); const a = Math.atan2(k.x, k.y); // camera looks along -sin,-cos
    const max = k.crouch ? 1.3 : k.aim ? 1.7 : k.walk ? this.stroll || 1.45 : 5; const sp = len * max * (aiming && !k.aim ? .75 : 1);
    const wx = len ? (-sy * Math.cos(a) + cy * Math.sin(a)) * sp : 0, wz = len ? (-cy * Math.cos(a) - sy * Math.sin(a)) * sp : 0, grip = this.ground ? (len ? 11 : 14) : 2.5;
    this.vel.x = damp(this.vel.x, wx, grip, dt); this.vel.z = damp(this.vel.z, wz, grip, dt); this.coyote = this.ground ? .1 : (this.coyote || 0) - dt; this.want = k.jump ? .12 : (this.want || 0) - dt; this.jumped = false;
    if (this.want > 0 && this.coyote > 0) { this.vel.y = 5.3; this.ground = false; this.want = this.coyote = 0; this.jumped = true; }
    if (k.dodge && this.ground && !this.dash) { const d = len ? [wx, wz] : [-sy, -cy], l = Math.hypot(...d) || 1; this.dash = .6; this.dx = d[0] / l; this.dz = d[1] / l; } if (this.dash) { this.dash = Math.max(0, this.dash - dt); const v = 7.2 * Math.min(1, this.dash / .35); if (v > 2) { this.vel.x = this.dx * v; this.vel.z = this.dz * v; } }
    const n = Math.max(1, Math.ceil(Math.hypot(this.vel.x, this.vel.z) * dt / .09)); const bx = this.pos.x, bz = this.pos.z;
    for (let i = 0; i < n; i++) { const ox = this.pos.x, oz = this.pos.z, dx = this.vel.x * dt / n, dz = this.vel.z * dt / n; this.pos.x += dx; this.pos.z += dz; if ((dx || dz) && this.over()) { this.pos.z = oz; if (this.over()) { this.pos.x = ox; this.pos.z = oz + dz; if (this.over()) this.pos.z = oz; } } for (let j = 0; j < 3 && this.solid.push(this.pos, STEP, H - Math.max(.55 * this.crouch, this.stoop), R); j++); if (this.over()) { this.pos.x = ox; this.pos.z = oz; } /* nothing may push her off the roof either */ }
    const mx = (this.pos.x - bx) / dt, mz = (this.pos.z - bz) / dt; if (Math.hypot(mx, mz) < Math.hypot(this.vel.x, this.vel.z)) { this.vel.x = mx; this.vel.z = mz; }
    const fy = this.solid.floor(this.pos.x, this.pos.y, this.pos.z, STEP + .05, 60); this.landed = 0;
    if (this.ground) { if (fy !== null && fy > this.pos.y - .42) { this.pos.y = fy; this.vel.y = 0; } else this.ground = false; }
    if (!this.ground) { this.air += dt; this.vel.y -= 14 * dt; this.pos.y += this.vel.y * dt; if (this.vel.y > 0) { const h = this.solid.ray(new THREE.Vector3(this.pos.x, this.pos.y + H - .3, this.pos.z), new THREE.Vector3(0, 1, 0), .4); if (h) this.vel.y = 0; } if (this.vel.y <= 0 && fy !== null && this.pos.y <= fy) { this.landed = -this.vel.y; this.pos.y = fy; this.vel.y = 0; this.ground = true; this.air = 0; this.shown = fy; } } else this.air = 0;
    if (this.ground && (this.safeT = (this.safeT || 0) + dt) > .5) { this.safe.copy(this.pos); this.safeT = 0; } if (this.pos.y < -4) { this.pos.copy(this.safe); this.vel.set(0, 0, 0); this.ground = true; }
    if (this.ground) { // a spring hides the centimetre bumps in the paving and rolls stair steps into a slope
      const e = this.pos.y - this.shown, w = 9 + Math.min(1, Math.abs(e) / .12) * 17, h = dt / 4; for (let i = 0; i < 4; i++) { this.sv = (this.sv || 0) + (w * w * (this.pos.y - this.shown) - 2 * w * (this.sv || 0)) * h; this.shown += this.sv * h; } } else { this.sv = 0; this.shown = this.pos.y; } if (Math.abs(this.shown - this.pos.y) > .6) { this.shown = this.pos.y; this.sv = 0; }
    const q = Math.cos(this.yaw), u = Math.sin(this.yaw), ax = (this.vel.x - (this.lx || 0)) / dt, az = (this.vel.z - (this.lz || 0)) / dt; this.lx = this.vel.x; this.lz = this.vel.z; this.ax = -(ax * q - az * u); this.az = -ax * u - az * q; this.side = -(this.vel.x * q - this.vel.z * u); // acceleration in her own view: left, forward
    this.yawRate = wrap(this.yaw - (this.ly ?? this.yaw)) / dt; this.pitchRate = (this.pitch - (this.lp ?? this.pitch)) / dt; this.ly = this.yaw; this.lp = this.pitch;
    this.speed = Math.hypot(this.vel.x, this.vel.z); const go = this.speed > .2 ? Math.atan2(this.vel.x, this.vel.z) : this.face, look = this.yaw + Math.PI;
    // Armed: legs keep the travel direction when it is within reach of her waist, else she backs up.
    let want = go; this.back = false; this.local = false; if (this.emote) want = look + Math.PI * .86; else if (this.dash) want = go; else if (this.aim > .5 && this.sideways && this.speed < 2.4) { want = look; this.local = true; } else if (this.aim > .5) { if (this.speed < .2) want = look; else if (Math.abs(wrap(go - look)) > 1.75) { want = go + Math.PI; this.back = true; } want = look + THREE.MathUtils.clamp(wrap(want - look), -1.1, 1.1); }
    this.face = wrap(this.face + wrap(want - this.face) * (1 - Math.exp(-13 * dt))); this.twist = wrap(look - this.face) * this.aim; this.move = this.speed > .1 ? wrap(go - this.face) : 0;
  }
}
export class Follow {
  constructor(camera, solid) { this.c = camera; this.solid = solid; this.d = 3; this.fov = 52; this.o = new THREE.Vector3(); this.v = new THREE.Vector3(); this.side = 1; this.s = 1; }
  update(dt, p) {
    const z = p.zoom || 0, yaw = p.yaw, pitch = p.pitch + p.kick; p.kick = damp(p.kick, 0, 9, dt); p.shake = damp(p.shake, 0, 8, dt); this.s = damp(this.s, this.side, 8, dt); const pick = (a, b) => a + (b - a) * z;
    const cp = Math.cos(pitch), f = this.v.set(-Math.sin(yaw) * cp, Math.sin(pitch), -Math.cos(yaw) * cp); const rx = Math.cos(yaw), rz = -Math.sin(yaw); const up = 1.58 - .5 * p.crouch, off = pick(.56, .6) * this.s * (innerWidth < innerHeight ? .55 : 1);
    const o = this.o.set(p.pos.x, p.shown + up, p.pos.z); const side = new THREE.Vector3(rx * Math.sign(off), 0, rz * Math.sign(off)); const hs = this.solid.ray(o, side, Math.abs(off) + .2); const so = hs ? Math.max(0, hs.distance - .2) : Math.abs(off); o.addScaledVector(side, so);
    const want = pick(innerWidth < innerHeight ? 3.7 : 2.9, 1.75), back = f.clone().negate(); let d = want; for (const [a, b] of [[0, 0], [.14, 0], [-.14, 0], [0, .12], [0, -.12]]) { const q = o.clone(); q.x += rx * a; q.z += rz * a; q.y += b; const h = this.solid.ray(q, back, want + .2); if (h) d = Math.min(d, Math.max(.35, h.distance - .18)); }
    this.d = d < this.d ? damp(this.d, d, 40, dt) : damp(this.d, d, 5, dt); this.c.position.copy(o).addScaledVector(back, this.d); this.t = (this.t || 0) + dt; const sh = p.shake, a = Math.sin(this.t * 61) * .0035 * sh, b = Math.sin(this.t * 47 + 1) * .0022 * sh; this.c.position.y += a; this.c.rotation.set(pitch, yaw, b, 'YXZ'); this.sights = damp(this.sights || 0, p.scope && z > .5 ? 1 : 0, 14, dt); if (this.sights > .002 && p.eye) { this.c.position.lerp(p.eye, this.sights); }
    const fov = pick(innerWidth < innerHeight ? 64 : 52 + Math.min(4, p.speed * .8), 36); this.fov = damp(this.fov, p.scope ? fov * (1 - .18 * z) : fov, 10, dt); this.c.fov = this.fov; this.c.updateProjectionMatrix(); this.c.updateMatrixWorld(); this.near = this.d < .8 && !(this.sights > .3);
  }
}
