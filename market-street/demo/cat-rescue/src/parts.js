// Small building blocks for props and drones: coloured pieces that join into one mesh.
import * as THREE from 'three'; import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'; import { lit } from '../../src/materials.js';
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler();
export const ball = new THREE.SphereGeometry(1, 40, 28), rod = new THREE.CylinderGeometry(1, 1, 1, 28), box = new THREE.BoxGeometry(1, 1, 1);
/** One coloured piece: a shape, its colour, where it goes, its size and its turn. */
export function part(g, color, p = [0, 0, 0], s = [1, 1, 1], r = [0, 0, 0]) {
  g = g.index ? g.toNonIndexed() : g.clone(); for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal') g.deleteAttribute(k);
  g.applyMatrix4(M.compose(new THREE.Vector3(...p), Q.setFromEuler(E.set(...r)), new THREE.Vector3(...s)));
  const c = new THREE.Color(color), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) c.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g;
}
/** Joins pieces. Indexed and with a uv, because the street's collision code and materials expect both. */
export function join(list) { const g = mergeGeometries(list), n = g.attributes.position.count; g.setIndex([...Array(n).keys()]); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2)); return g; }
export const paint = (rough = .5, o = {}) => lit(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, ...o }));
/** A square picture drawn with canvas commands. */
export function picture(n, draw) { const c = document.createElement('canvas'); c.width = c.height = n; draw(c.getContext('2d'), n); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
/** The outline of a cat's head, centred on 0, about 2r wide. */
export function catHead(g, r) { g.beginPath(); g.moveTo(-r * .92, -r * .1); g.quadraticCurveTo(-r * 1.02, -r * .75, -r * .84, -r * 1.02); g.quadraticCurveTo(-r * .74, -r * 1.1, -r * .6, -r * .98); g.lineTo(-r * .3, -r * .72); g.quadraticCurveTo(0, -r * .8, r * .3, -r * .72); g.lineTo(r * .6, -r * .98); g.quadraticCurveTo(r * .74, -r * 1.1, r * .84, -r * 1.02); g.quadraticCurveTo(r * 1.02, -r * .75, r * .92, -r * .1); g.bezierCurveTo(r * 1.08, r * .6, r * .55, r * .86, 0, r * .86); g.bezierCurveTo(-r * .55, r * .86, -r * 1.08, r * .6, -r * .92, -r * .1); g.closePath(); }
/** A paw print, centred on 0, about 2r wide. */
export function paw(g, r) { g.beginPath(); g.ellipse(0, r * .32, r * .56, r * .46, 0, 0, 7); g.fill(); for (const [x, y, t] of [[-.72, -.12, -.35], [-.27, -.58, -.1], [.27, -.58, .1], [.72, -.12, .35]]) { g.beginPath(); g.ellipse(x * r, y * r, r * .2, r * .28, t, 0, 7); g.fill(); } }
