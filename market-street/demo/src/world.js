import { data } from './data.js';
import { squareCorners } from './corners.js';
import * as THREE from 'three';
import { MeshoptDecoder as D } from 'three/addons/libs/meshopt_decoder.module.js';
import { loadLight, materials, toon, few, light } from './materials.js'; import { loadRelief } from './relief.js'; import { paintSky } from './sky.js';
export const SUN = new THREE.Vector3(.28, .76, .60).normalize();
const SHADOWED = new Set(['mineral', 'ground', 'painted', 'metal', 'wood', 'leaf', 'petal', 'produce', 'fabric', 'blossom']);
function tuftCards(view) { // three crossed cards using one column of the blossom picture
  const g = new THREE.BufferGeometry(), R = .2, p = [], n = [], u = [], ix = [];
  [[0, 2, 1], [0, 1, 2], [2, 1, 0]].forEach(([ax, ay], v) => { const b = v * 4; for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const q = [0, 0, 0]; q[ax] = s * R; q[ay] = t * R; p.push(...q); const l = Math.hypot(q[0], q[1] + .12, q[2]); n.push(q[0] / l, (q[1] + .12) / l, q[2] / l); u.push((view + s * .5 + .5) / 4, (v + (ay === 2 ? t * .5 + .5 : .5 - t * .5)) / 3); } ix.push(b, b + 1, b + 2, b, b + 2, b + 3); });
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); g.setIndex(ix); return g;
}
const HARD = new Set(['mineral', 'painted', 'metal', 'wood', 'window']);
export async function loadWorld(scene, renderer, base, progress = () => { }, low = false) {
  if (low) few.value = 10; loadRelief(base, low); light.uSunW.value.copy(SUN); await D.ready; const lightDone = loadLight(base);
  const buf = await data(base + (low ? 'street_low.json' : 'street.json'), low ? 9.1e6 : 16.3e6, progress);
  const n = new DataView(buf.buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(buf.subarray(4, 4 + n))), blob = ([a, l]) => buf.subarray(4 + n + a, 4 + n + a + l);
  const M = materials(base); const group = new THREE.Group(); const statics = [];
  const inst = (g, m, b, count) => { const im = new THREE.InstancedMesh(g, m, count); im.instanceMatrix.array.set(new Float32Array(blob(b).slice().buffer)); im.computeBoundingSphere(); return im; };
  for (const e of head.meshes) {
    const raw = new Uint8Array(e.n * 20); D.decodeVertexBuffer(raw, e.n, 20, blob(e.v)); const ix = new Uint8Array(e.k * 4); D.decodeIndexBuffer(ix, e.k, 4, blob(e.i));
    const u16 = new Uint16Array(raw.buffer); let pos = new Float32Array(e.n * 3), nor = new Int8Array(e.n * 4), col = new Uint8Array(e.n * 4), uv = new Float32Array(e.n * 2);
    for (let i = 0; i < e.n; i++) { const a = i * 20, h = i * 10; for (let q = 0; q < 3; q++) { pos[i * 3 + q] = u16[h + q] / 65535 * e.size + e.lo[q]; nor[i * 4 + q] = raw[a + 8 + q]; col[i * 4 + q] = raw[a + 12 + q]; } col[i * 4 + 3] = 255; uv[i * 2] = u16[h + 8] / 65535 * e.us + e.ul[0]; uv[i * 2 + 1] = u16[h + 9] / 65535 * e.us + e.ul[1]; }
    let i32 = new Uint32Array(ix.buffer); if (low && HARD.has(e.cls)) ({ pos, nor, col, uv, idx: i32 } = squareCorners(pos, nor, col, uv, i32));
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('color', new THREE.BufferAttribute(col, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setIndex(new THREE.BufferAttribute(pos.length > 196605 ? i32 : new Uint16Array(i32), 1));
    const m = e.inst ? inst(g, M[e.cls], e.m, e.inst) : new THREE.Mesh(g, M[e.cls]); m.userData.cls = e.cls; m.matrixAutoUpdate = false; group.add(m);
    if (SHADOWED.has(e.cls)) { m.castShadow = e.cls !== 'ground'; m.receiveShadow = true; statics.push(m); }
    if (e.cls.startsWith('cloud')) m.renderOrder = -1;
  }
  // For the anime look every tuft also learns which way is out of its clump, so a whole bough takes light as one shape.
  const clump = all => { const S = .8, H = new Map(), key = (x, y, z) => x * 4194304 + y * 2048 + z, at = k => [0, 1, 2].map(q => Math.floor(all[k * 16 + 12 + q] / S) + 512), n = all.length / 16, out = new Float32Array(n * 3); for (let k = 0; k < n; k++) { const c = key(...at(k)); let h = H.get(c); if (!h) H.set(c, h = [0, 0, 0, 0]); for (let q = 0; q < 3; q++) h[q] += all[k * 16 + 12 + q]; h[3]++; }
    for (let k = 0; k < n; k++) { const [x, y, z] = at(k), m = [0, 0, 0, 0]; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) { const h = H.get(key(x + a, y + b, z + c)); if (h) for (let q = 0; q < 4; q++) m[q] += h[q]; } const d = [0, 1, 2].map(q => all[k * 16 + 12 + q] - m[q] / m[3]); d[1] += .12; const l = Math.hypot(...d) || 1; for (let q = 0; q < 3; q++) out[k * 3 + q] = d[q] / l; } return out; };
  const trees = []; head.tufts.forEach((t, i) => { const all = new Float32Array(blob(t.m).slice().buffer), outN = clump(all), cells = new Map(), geo = tuftCards(i); for (let k = 0; k < t.inst; k++) { const c = Math.round(all[k * 16 + 12] / 9) + ',' + Math.round(all[k * 16 + 14] / 9); if (!cells.has(c)) cells.set(c, []); cells.get(c).push(k); }
    for (const l of cells.values()) { l.sort((a, b) => (a * 7919) % 997 - (b * 7919) % 997); const gi = geo.clone(), an = new Float32Array(l.length * 3); l.forEach((k, j) => an.set(outN.subarray(k * 3, k * 3 + 3), j * 3)); gi.setAttribute('aN', new THREE.InstancedBufferAttribute(an, 3)); const m = new THREE.InstancedMesh(gi, M.blossom, l.length); l.forEach((k, j) => m.instanceMatrix.array.set(all.subarray(k * 16, k * 16 + 16), j * 16)); m.computeBoundingSphere(); m.castShadow = m.receiveShadow = true; m.userData.cls = 'blossom'; m.userData.n = l.length; statics.push(m); trees.push(m); group.add(m); } });
  scene.add(group); await lightDone;
  // The sky: six pictures on the inside of a box, each facing the way it was rendered (direction, its right, its up).
  const sky = new THREE.Group(), L = new THREE.TextureLoader(), B = 1400, F = [[[0, 0, -1], [1, 0, 0], [0, 1, 0]], [[-1, 0, 0], [0, 0, -1], [0, 1, 0]], [[0, 0, 1], [-1, 0, 0], [0, 1, 0]], [[1, 0, 0], [0, 0, 1], [0, 1, 0]], [[0, 1, 0], [-1, 0, 0], [0, 0, -1]], [[0, -1, 0], [1, 0, 0], [0, 0, -1]]];
  const paint = paintSky(renderer, F, SUN, low ? 1024 : 1536), maps = await Promise.all(F.map((_, i) => L.loadAsync(`${base}sky${i}.webp`))); F.forEach(([d, r, u], i) => { const g = new THREE.BufferGeometry(), p = [], t = []; for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { p.push(...d.map((v, k) => (v + r[k] * x + u[k] * y) * B)); t.push(x * .5 + .5, y * .5 + .5); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(t, 2)); g.setIndex([0, 1, 2, 0, 2, 3]); maps[i].colorSpace = THREE.SRGBColorSpace; const mt = new THREE.MeshBasicMaterial({ map: maps[i], side: THREE.DoubleSide, fog: false, depthWrite: false }); mt.onBeforeCompile = s => { s.uniforms.uToon = toon; s.uniforms.uP = { value: paint[i] }; s.fragmentShader = 'uniform float uToon;uniform sampler2D uP;\n' + s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nif(uToon>.5)diffuseColor.rgb=pow(texture2D(uP,vMapUv).rgb,vec3(2.2))*1.45;'); }; const m = new THREE.Mesh(g, mt); m.renderOrder = -10; m.frustumCulled = false; sky.add(m); });
  const pm = new THREE.PMREMGenerator(renderer), box = new THREE.Scene(); box.add(sky); { const was = toon.value; toon.value = 0; scene.environment = pm.fromScene(box, 0, 1, 4000).texture; toon.value = was; } scene.add(sky); scene.environmentIntensity = 1.25;
  // Light 0: the whole street, drawn once. Light 1: gives only the moving shadow around the player.
  const sun = new THREE.DirectionalLight(new THREE.Color(1, .87, .68), 8); sun.castShadow = true; sun.target.position.set(0, 0, 4); sun.position.copy(SUN).multiplyScalar(90).add(sun.target.position); sun.shadow.mapSize.set(low ? 2048 : 4096, low ? 2048 : 4096);
  Object.assign(sun.shadow.camera, { left: -32, right: 32, top: 42, bottom: -42, near: 20, far: 150 }); sun.shadow.bias = -.0004; sun.shadow.normalBias = .03; sun.shadow.autoUpdate = false; sun.shadow.needsUpdate = true;
  const near = new THREE.DirectionalLight(0x000000, 1); near.castShadow = true; near.shadow.mapSize.set(1024, 1024); Object.assign(near.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 50 }); near.shadow.bias = -.0005; near.shadow.normalBias = .02;
  scene.add(sun, sun.target, near, near.target); scene.fog = new THREE.FogExp2(new THREE.Color(.50, .62, .76), .00055);
  light.uS0.value = sun.shadow.matrix; light.uS1.value = near.shadow.matrix; let frozen = false;
  return { group, M, sun, near, follow(p) { near.target.position.copy(p); near.position.copy(SUN).multiplyScalar(25).add(p); if (!frozen && sun.shadow.map && !sun.shadow.needsUpdate) { frozen = true; for (const m of statics) m.castShadow = false; } if (frozen) for (const m of trees) { const d = m.boundingSphere.center.distanceTo(p); m.count = Math.ceil(m.userData.n * (low ? .7 : 1) * THREE.MathUtils.clamp(1.25 - d / 50, .45, 1)); } } };
}
