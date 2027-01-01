// Puts the full street's woodwork into the phone street: thin trellis bars collapse when simplified further.
// node wood_low.mjs street.bin street_low.bin out.bin
import fs from 'node:fs'; const [, , hi, lo, out] = process.argv, rd = f => { const b = fs.readFileSync(f), n = b.readUInt32LE(0); return { b, n, h: JSON.parse(b.subarray(4, 4 + n)) }; };
const A = rd(hi), B = rd(lo), blobs = []; let at = 0;
const take = (S, [o, l]) => { const u = S.b.subarray(4 + S.n + o, 4 + S.n + o + l), p = at; blobs.push(u); at += l; const pad = (4 - at % 4) % 4; if (pad) { blobs.push(Buffer.alloc(pad)); at += pad; } return [p, l]; };
const mv = (S, e) => { const r = { ...e, v: take(S, e.v), i: take(S, e.i) }; if (e.m) r.m = take(S, e.m); return r; };
const h = { ...B.h, meshes: [...B.h.meshes.filter(e => e.cls !== 'wood').map(e => mv(B, e)), ...A.h.meshes.filter(e => e.cls === 'wood').map(e => mv(A, e))], tufts: B.h.tufts.map(t => ({ ...t, m: take(B, t.m) })) };
const js = Buffer.from(JSON.stringify(h)), L = Buffer.alloc(4 + js.length + (4 - js.length % 4) % 4, 32); L.writeUInt32LE(L.length - 4, 0); js.copy(L, 4); fs.writeFileSync(out, Buffer.concat([L, ...blobs]));
