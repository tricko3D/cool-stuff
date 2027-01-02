// Solid world: every hard surface of the street in one search tree, for feet, body, camera and bullets.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh'; import { cut } from './living.js';
const HARD = new Set(['mineral', 'ground', 'painted', 'metal', 'wood', 'window', 'clear']);
const UP = new THREE.Vector3(0, 1, 0);
export class Solid {
  constructor(group) {
    const list = []; let nv = 0, ni = 0; const I = new THREE.Matrix4();
    group.traverse(m => { if (!m.isMesh || !HARD.has(m.userData.cls)) return; const c = m.isInstancedMesh ? m.count : 1; list.push([m, c]); nv += m.geometry.attributes.position.count * c; ni += m.geometry.index.count * c; });
    const pos = new Float32Array(nv * 3), idx = new Uint32Array(ni); let v = 0, k = 0; const p = new THREE.Vector3(); this.kinds = [];
    for (const [m, c] of list) for (let q = 0; q < c; q++) {
      const M = m.isInstancedMesh ? (m.getMatrixAt(q, I), I) : I.identity(), a = m.geometry.attributes.position.array, ix = m.geometry.index.array, v0 = v;
      for (let i = 0; i < a.length; i += 3) { p.set(a[i], a[i + 1], a[i + 2]).applyMatrix4(M); pos[v * 3] = p.x; pos[v * 3 + 1] = p.y; pos[v * 3 + 2] = p.z; v++; }
      for (let i = 0; i < ix.length; i++) idx[k++] = ix[i] + v0; this.kinds.push([v, m.userData.cls]);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1));
    this.geometry = g; this.bvh = new MeshBVH(g, { maxLeafTris: 8 }); this.r = new THREE.Ray(); this.seg = new THREE.Line3(); this.box = new THREE.Box3(); this.a = new THREE.Vector3(); this.b = new THREE.Vector3();
  }
  kind(hit) { const v = hit.face.a; let l = 0, h = this.kinds.length - 1; while (l < h) { const m = (l + h) >> 1; if (v < this.kinds[m][0]) h = m; else l = m + 1; } return this.kinds[l][1]; }
  ray(o, d, far = 300) { this.r.origin.copy(o); this.r.direction.copy(d); return this.bvh.raycastFirst(this.r, THREE.DoubleSide, 0, far); }
  clear(a, b) { const d = this.b.subVectors(b, a), l = d.length(); return !this.ray(a, d.divideScalar(l).clone(), l); }
  /** Highest walkable surface under a foot-sized patch, between y+up and y-down. */
  floor(x, y, z, up = .45, down = 50, wide = .13) {
    let best = null; const o = this.a, d = new THREE.Vector3(0, -1, 0);
    for (const [dx, dz] of wide ? [[0, 0], [wide, 0], [-wide, 0], [0, wide], [0, -wide]] : [[0, 0]]) { const h = this.ray(o.set(x + dx, y + up, z + dz), d, up + down); if (h && Math.abs(h.face.normal.y) > .5 && (best === null || h.point.y > best)) best = h.point.y; }
    return best;
  }
  /** Calls hit(polygon) for every piece of a surface inside a box that is turned by yaw around p: x = to her left and z = ahead from p, y = world height. */
  gather(p, yaw, [x0, x1], [y0, y1], [z0, z1], hit) {
    const c = Math.cos(yaw), s = Math.sin(yaw), box = this.box.makeEmpty(), t = new THREE.Vector3(); for (const x of [x0, x1]) for (const z of [z0, z1]) for (const y of [y0, y1]) box.expandByPoint(t.set(p.x + x * c + z * s, y, p.z - x * s + z * c));
    const local = v => { const x = v.x - p.x, z = v.z - p.z; return new THREE.Vector3(x * c - z * s, v.y, x * s + z * c); };
    this.bvh.shapecast({ intersectsBounds: b => b.intersectsBox(box), intersectsTriangle: tri => { let q = [local(tri.a), local(tri.b), local(tri.c)]; for (const [a, at, d] of [['x', x0, 1], ['x', x1, -1], ['y', y0, 1], ['y', y1, -1], ['z', z0, 1], ['z', z1, -1]]) { q = cut(q, a, at, d); if (!q.length) return; } hit(q); } });
  }
  /** Pushes an upright capsule out of the walls, sideways only. Returns true when it touched. */
  push(p, lo, hi, r) {
    let touched = false; const s = this.seg; s.start.set(p.x, p.y + lo + r, p.z); s.end.set(p.x, p.y + hi - r, p.z); this.box.makeEmpty().expandByPoint(s.start).expandByPoint(s.end).expandByScalar(r);
    const t = new THREE.Vector3(), c = new THREE.Vector3();
    this.bvh.shapecast({ intersectsBounds: b => b.intersectsBox(this.box), intersectsTriangle: tri => { const d = tri.closestPointToSegment(s, t, c); if (d < r) { const dx = c.x - t.x, dz = c.z - t.z, l = Math.hypot(dx, dz); if (l > 1e-5) { const dy = c.y - t.y, want = Math.sqrt(Math.max(0, r * r - dy * dy)) - l; if (want > 0) { const mx = dx / l * want, mz = dz / l * want; s.start.x += mx; s.end.x += mx; s.start.z += mz; s.end.z += mz; this.box.min.x += mx; this.box.max.x += mx; this.box.min.z += mz; this.box.max.z += mz; touched = true; } } } } });
    p.x = s.start.x; p.z = s.start.z; return touched;
  }
}
/** The street's own bend, as in world.blood. */
export function bend(z) { const far = z < -11, t = Math.min(1, Math.max(0, far ? (-16 - z) / 14 : (z - 5) / 13)); return (far ? -3.2 : 2.4) * t * t * (3 - 2 * t); }
