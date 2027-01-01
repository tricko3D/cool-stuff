/** The light street for phones was simplified with one averaged normal per corner, so flat boxes shade as if they were round.
 *  Gives each face its own normal again where the stored one leans away from it, and keeps gentle curves smooth. */
export function squareCorners(pos, nor, col, uv, idx, lean = Math.cos(.5), crease = Math.cos(.7)) {
  const T = idx.length / 3, n = nor.length / 4, fn = new Float32Array(idx.length), first = new Int32Array(n).fill(-1), next = new Int32Array(idx.length);
  for (let t = 0; t < T; t++) {
    const a = idx[t * 3] * 3, b = idx[t * 3 + 1] * 3, c = idx[t * 3 + 2] * 3;
    const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2], vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2];
    fn[t * 3] = uy * vz - uz * vy; fn[t * 3 + 1] = uz * vx - ux * vz; fn[t * 3 + 2] = ux * vy - uy * vx; // length is twice the area, which weights the average below
    for (let q = 0; q < 3; q++) { const k = t * 3 + q; next[k] = first[idx[k]]; first[idx[k]] = k; }
  }
  const src = [], nn = [], made = new Map(), out = new Uint32Array(idx);
  for (let t = 0; t < T; t++) {
    const x = fn[t * 3], y = fn[t * 3 + 1], z = fn[t * 3 + 2], l = Math.hypot(x, y, z); if (l < 1e-9) continue;
    for (let q = 0; q < 3; q++) {
      const k = t * 3 + q, v = idx[k], X = nor[v * 4], Y = nor[v * 4 + 1], Z = nor[v * 4 + 2];
      if ((x * X + y * Y + z * Z) >= lean * l * Math.hypot(X, Y, Z)) continue;
      let sx = 0, sy = 0, sz = 0;
      for (let c = first[v]; c >= 0; c = next[c]) { const f = c - c % 3, h = Math.hypot(fn[f], fn[f + 1], fn[f + 2]); if (x * fn[f] + y * fn[f + 1] + z * fn[f + 2] >= crease * l * h) { sx += fn[f]; sy += fn[f + 1]; sz += fn[f + 2]; } }
      const s = 127 / Math.hypot(sx, sy, sz), a = Math.round(sx * s), b = Math.round(sy * s), d = Math.round(sz * s), key = v + ',' + a + ',' + b + ',' + d;
      let i = made.get(key); if (i === undefined) { i = n + src.length; made.set(key, i); src.push(v); nn.push(a, b, d, 0); } out[k] = i;
    }
  }
  const m = n + src.length, grow = (A, w) => { const o = new A.constructor(m * w); o.set(A); src.forEach((v, i) => { for (let q = 0; q < w; q++) o[(n + i) * w + q] = A[v * w + q]; }); return o; };
  const N = grow(nor, 4); N.set(nn, n * 4); return { pos: grow(pos, 3), nor: N, col: grow(col, 4), uv: grow(uv, 2), idx: out };
}
