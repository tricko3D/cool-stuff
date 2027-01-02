// Where can you walk? A half-metre grid, found once by spreading out from where she starts. Cats, paw prints and drones all find their way on it.
import * as THREE from 'three';
const S = .5, X0 = -26, Z0 = -42, NX = 108, NZ = 134, WAYS = [[1, 0, 2], [-1, 0, 2], [0, 1, 2], [0, -1, 2], [1, 1, 3], [1, -1, 3], [-1, 1, 3], [-1, -1, 3]];
export class Nav {
  constructor(solid, from) {
    this.y = new Float32Array(NX * NZ).fill(NaN); this.cells = []; const q = [], p = new THREE.Vector3(), bad = new Uint8Array(NX * NZ);
    const test = (i, near) => { const x = X0 + (i % NX) * S, z = Z0 + (i / NX | 0) * S, y = solid.floor(x, near, z, .36, .5, .2); if (y === null || y < -.06 || y > 1.2) return null; p.set(x, y, z); solid.push(p, .38, 1.65, .27); return Math.hypot(p.x - x, p.z - z) < .03 ? y : null; };
    const open = (i, a, b) => { const x = X0 + (i % NX + a / 2) * S, z = Z0 + ((i / NX | 0) + b / 2) * S, y = Math.max(this.y[i], this.y[i + b * NX + a] || this.y[i]); p.set(x, y, z); solid.push(p, .38, 1.65, .25); return Math.hypot(p.x - x, p.z - z) < .03; };
    const s = this.index(from.x, from.z); this.y[s] = from.y; q.push(s); for (let h = 0; h < q.length; h++) { const i = q[h], x = i % NX, z = i / NX | 0; this.cells.push(i); for (const [a, b] of WAYS.slice(0, 4)) { const u = x + a, w = z + b, j = w * NX + u; if (u < 0 || w < 0 || u >= NX || w >= NZ || bad[j] || !isNaN(this.y[j])) continue; const y = test(j, this.y[i]); if (y === null) { bad[j] = 1; continue; } if (!open(i, a, b)) continue; this.y[j] = y; q.push(j); } }
    // Which of the eight ways out of each square are free: a thin railing can stand between two of them.
    this.free = new Uint8Array(NX * NZ); for (const i of this.cells) WAYS.forEach(([a, b, c], k) => { const x = i % NX + a, z = (i / NX | 0) + b, j = z * NX + x; if (k % 2 && c === 2 || x < 0 || z < 0 || x >= NX || z >= NZ || isNaN(this.y[j]) || Math.abs(this.y[j] - this.y[i]) > .4) return; if (c === 3 && (isNaN(this.y[i + a]) || isNaN(this.y[i + b * NX]))) return; if (c === 3 && a < 0) return; if (open(i, a, b)) { this.free[i] |= 1 << k; this.free[j] |= 1 << WAYS.findIndex(w => w[0] === -a && w[1] === -b); } });
  }
  index(x, z) { return Math.max(0, Math.min(NZ - 1, Math.round((z - Z0) / S))) * NX + Math.max(0, Math.min(NX - 1, Math.round((x - X0) / S))); }
  point(i, o = new THREE.Vector3()) { return o.set(X0 + (i % NX) * S, this.y[i], Z0 + (i / NX | 0) * S); }
  /** The closest walkable square. */
  at(p) { const i = this.index(p.x, p.z); if (!isNaN(this.y[i])) return i; for (let r = 1; r < 24; r++) { let best = -1, d = 1e9; for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue; const x = i % NX + a, z = (i / NX | 0) + b, j = z * NX + x; if (x < 0 || z < 0 || x >= NX || z >= NZ || isNaN(this.y[j])) continue; const q = a * a + b * b; if (q < d) { d = q; best = j; } } if (best >= 0) return best; } return this.cells[0]; }
  /** Walking distance in metres from one place to everywhere. Steps cost 2 and diagonals 3, in quarter metres. */
  spread(p) { const D = new Float32Array(NX * NZ).fill(Infinity), s = this.at(p); D[s] = 0; let ring = [[s]], n = 1; for (let d = 0; n > 0 && d < 2000; d++) { const l = ring[d]; if (!l) continue; ring[d] = null; for (const i of l) { n--; if (D[i] < d * .25) continue; for (let k = 0; k < 8; k++) { if (!(this.free[i] >> k & 1)) continue; const [a, b, c] = WAYS[k], j = i + b * NX + a, e = (d + c) * .25; if (e >= D[j]) continue; D[j] = e; (ring[d + c] ||= []).push(j); n++; } } } return D; }
  /** The way from p to wherever field D was spread from, as points half a metre apart. */
  path(D, p, max = 400) { const out = []; let i = this.at(p); while (out.length < max && D[i] > 0 && D[i] < Infinity) { let best = -1, d = D[i]; for (let k = 0; k < 8; k++) { if (!(this.free[i] >> k & 1)) continue; const j = i + WAYS[k][1] * NX + WAYS[k][0]; if (!(D[j] < d)) continue; d = D[j]; best = j; } if (best < 0) break; i = best; out.push(this.point(i)); } return out; }
}
