// The picnic by the greenhouse: a laid table, cushions and lanterns on strings. It belongs to the street in every mode; in the holdout it is what she looks after.
import * as THREE from 'three'; import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'; import { lit } from './materials.js';
export const TABLE = new THREE.Vector3(3.4, 3.4, 31.6), TOP = .74, BERRIES = 10;
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler();
/** One coloured piece of a small prop. Everything joins into a single mesh later. */
export function part(g, color, p = [0, 0, 0], s = [1, 1, 1], r = [0, 0, 0]) {
  g = g.index ? g.toNonIndexed() : g.clone(); g.deleteAttribute('uv'); g.deleteAttribute('uv1'); g.applyMatrix4(M.compose(new THREE.Vector3(...p), Q.setFromEuler(E.set(...r)), new THREE.Vector3(...s)));
  const c = new THREE.Color(color), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g;
}
export const join = list => { const g = mergeGeometries(list); g.setIndex([...Array(g.attributes.position.count).keys()]); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); return g; };
export const paint = (rough = .5) => lit(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough }));
const ball = new THREE.SphereGeometry(1, 32, 22), rod = new THREE.CylinderGeometry(1, 1, 1, 36);
export function berryShape() {
  const pts = [[0, -1.15], [.3, -1.02], [.62, -.6], [.86, -.05], [.88, .32], [.68, .62], [.3, .74], [0, .74]].map(p => new THREE.Vector2(...p)), list = [part(new THREE.LatheGeometry(new THREE.SplineCurve(pts).getPoints(26), 44), 0xee3352)];
  for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283; list.push(part(ball, 0x5fb04d, [Math.sin(a) * .42, .76, Math.cos(a) * .42], [.2, .07, .44], [0, a, 0])); } list.push(part(rod, 0x5fb04d, [0, .95, 0], [.07, .36, .07]));
  for (let j = 0; j < 3; j++) for (let i = 0; i < 7; i++) { const a = (i + j * .5) / 7 * 6.283, y = .3 - j * .42, r = [.885, .8, .56][j]; list.push(part(ball, 0xffdf9a, [Math.sin(a) * r, y, Math.cos(a) * r], [.055, .085, .055])); } return join(list);
}
/** Where each strawberry sits in its basket, from the table's middle. */
export const seat = i => { const a = i * 2.4, r = i < 7 ? .17 : .075; return new THREE.Vector3(Math.cos(a) * r, TOP + (i < 7 ? .20 : .315), Math.sin(a) * r); };
export function picnic(group) {
  const out = { glow: { value: 0 } }; const g = new THREE.Group(); g.position.copy(TABLE); group.add(g);
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); x.fillStyle = '#e4d9d2'; x.fillRect(0, 0, 256, 256); x.fillStyle = 'rgba(226,96,136,.6)'; for (const o of [0, 128]) { x.fillRect(o, 0, 64, 256); x.fillRect(0, o, 256, 64); } const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.wrapS = map.wrapT = THREE.RepeatWrapping; map.anisotropy = 8;
  // The cloth: flat on top, then falling in soft folds.
  const R = .66, rings = [0, .3, .6, .9, 1, 1.03, 1.06, 1.1, 1.14], N = 72, pos = [], uv = [], idx = []; rings.forEach((k, j) => { for (let i = 0; i <= N; i++) { const a = i / N * 6.2832, f = Math.max(0, j - 4) / 4, r = R * k * (1 + .055 * f * Math.cos(a * 9)); pos.push(Math.cos(a) * r, TOP + .012 - Math.max(0, f) * .30 - (j === 4 ? .006 : 0), Math.sin(a) * r); uv.push(Math.cos(a) * (R * Math.min(1, k) + f * .3) * 2.6, Math.sin(a) * (R * Math.min(1, k) + f * .3) * 2.6); } }); for (let j = 0; j < rings.length - 1; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i, b = a + N + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const cloth = new THREE.BufferGeometry(); cloth.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); cloth.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); cloth.setIndex(idx); cloth.computeVertexNormals();
  const put = (geo, mat, cls = 'small') => { const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; m.userData.cls = cls; g.add(m); return m; }; put(cloth, lit(new THREE.MeshStandardMaterial({ map, roughness: .9, side: THREE.DoubleSide })), 'wood');
  const wood = 0x9a6a45, dark = 0x7b4f35, mint = 0x9fdcc8, cream = 0xe6dccb, list = [part(rod, wood, [0, TOP - .02, 0], [R - .01, .04, R - .01]), part(rod, dark, [0, TOP / 2, 0], [.055, TOP, .055]), part(rod, dark, [0, .03, 0], [.3, .05, .3])];
  // Basket.
  const bz = new THREE.CylinderGeometry(.27, .2, .15, 24, 1); list.push(part(bz, 0xd9a566, [0, TOP + .09, 0])); for (const [y, r] of [[.035, .212], [.085, .238], [.16, .272]]) list.push(part(new THREE.TorusGeometry(r, .016, 8, 32), 0xb9803f, [0, TOP + y, 0], [1, 1, 1], [Math.PI / 2, 0, 0]));
  // Teapot, two cups, a cake.
  const T = [-.42, TOP + .1, .12]; list.push(part(ball, mint, T, [.115, .095, .115]), part(ball, mint, [T[0], T[1] + .085, T[2]], [.06, .022, .06]), part(ball, 0xff9abb, [T[0], T[1] + .115, T[2]], [.02, .02, .02]), part(rod, mint, [T[0] - .1, T[1] + .025, T[2] + .07], [.018, .12, .018], [.55, 0, .8]), part(new THREE.TorusGeometry(.055, .012, 8, 20), mint, [T[0] + .11, T[1] + .01, T[2] - .075], [1, 1, 1], [0, .6, 0]));
  for (const [cx, cz, k] of [[.36, .36, 0xff9abb], [-.12, .47, 0xffd36e]]) list.push(part(new THREE.CylinderGeometry(.05, .034, .07, 18), k, [cx, TOP + .06, cz]), part(rod, 0xb06a3c, [cx, TOP + .0955, cz], [.042, .002, .042]), part(rod, cream, [cx, TOP + .02, cz], [.085, .012, .085]), part(new THREE.TorusGeometry(.026, .007, 6, 16), k, [cx + .055, TOP + .06, cz]));
  list.push(part(rod, cream, [.36, TOP + .02, -.26], [.17, .014, .17]), part(rod, 0xffe3b8, [.36, TOP + .06, -.26], [.12, .07, .12]), part(rod, 0xe8dcd4, [.36, TOP + .108, -.26], [.125, .03, .125]), part(ball, 0xee3352, [.36, TOP + .14, -.26], [.03, .03, .03])); for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283; list.push(part(ball, 0xe8dcd4, [.36 + Math.sin(a) * .09, TOP + .128, -.26 + Math.cos(a) * .09], [.024, .02, .024])); }
  // Cushions.
  for (const [a, k] of [[.5, 0xff9abb], [2.5, 0xffd98a], [4.4, 0xa9d8ee]]) { const px = Math.cos(a) * 1.12, pz = Math.sin(a) * 1.12; list.push(part(ball, k, [px, .09, pz], [.29, .095, .29]), part(ball, 0xe8dcd4, [px, .182, pz], [.032, .02, .032]), part(new THREE.TorusGeometry(.282, .014, 8, 32), 0xe8dcd4, [px, .088, pz], [1, 1, 1], [Math.PI / 2, 0, 0])); } put(join(list), paint(.55));
  // Lanterns on strings, from post to post.
  const P = [[-6.9, 29.7], [8.2, 32.3], [3.6, 40.6], [-7.4, 39.6]], H = 3.3, wires = [], spots = []; for (const [px, pz] of P) wires.push(part(rod, dark, [px, TABLE.y + H / 2, pz], [.05, H, .05]), part(ball, 0xffd98a, [px, TABLE.y + H + .03, pz], [.085, .085, .085]), part(rod, 0xb9aea3, [px, TABLE.y + .05, pz], [.17, .1, .17]));
  for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0], [0, 2]]) { const A = new THREE.Vector3(P[i][0], TABLE.y + H - .06, P[i][1]), B = new THREE.Vector3(P[j][0], TABLE.y + H - .06, P[j][1]), L = A.distanceTo(B), at = t => A.clone().lerp(B, t).add(new THREE.Vector3(0, -L * .065 * 4 * t * (1 - t), 0)); wires.push(part(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([...Array(13)].map((_, k) => at(k / 12))), 24, .013, 5), 0x5a4038)); const n = Math.round(L / 1.15); for (let k = 1; k < n; k++) spots.push(at(k / n)); }
  const line = new THREE.Mesh(join(wires), paint(.7)); line.castShadow = line.receiveShadow = true; line.userData.cls = 'wood'; group.add(line);
  const bulb = new THREE.InstancedMesh(new THREE.SphereGeometry(.105, 16, 12), new THREE.MeshBasicMaterial(), spots.length), cap = new THREE.InstancedMesh(new THREE.CylinderGeometry(.04, .055, .05, 12), paint(.6), spots.length); cap.geometry = join([part(cap.geometry, 0x5a4038)]); const hue = [0xffc4d6, 0xfff0c9, 0xffdfa0].map(c => new THREE.Color(c)); spots.forEach((p, i) => { bulb.setMatrixAt(i, M.makeScale(1, .9, 1).setPosition(p.x, p.y - .15, p.z)); bulb.setColorAt(i, hue[i % 3]); cap.setMatrixAt(i, M.makeTranslation(p.x, p.y - .045, p.z)); }); bulb.castShadow = true; for (const m of [bulb, cap]) { m.frustumCulled = false; m.userData.cls = 'small'; group.add(m); }
  out.evening = k => bulb.material.color.setRGB(.9 + k * 2.6, .9 + k * 1.9, .9 + k * 1.2); out.evening(0); return out;
}
