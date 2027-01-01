"""Builds the small, rigged Sakura for the browser from target/sakura_game.{bin,json} (sakura --set game=yes).
Simplifies every part, unwraps one atlas (left and right share it), bakes her paint, roughness and fine shape into it,
then writes the skeleton, the clips and the MPX in her right hand.
Usage: game_glb.py <target/sakura_game> <mpx_lod2.glb> <folder of transcoded MPX PNGs> <out.glb> [size] [triangles]
Needs numpy, scipy, pillow, xatlas, meshoptimizer. game_pack.mjs compresses the result."""
import io, json, struct, sys
import numpy as np, meshoptimizer as mo, xatlas
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
src, mpx, pngs, out = sys.argv[1:5]
SIZE = int(sys.argv[5]) if len(sys.argv) > 5 else 2048
WANT = int(sys.argv[6]) if len(sys.argv) > 6 else 82000
J = json.load(open(src + '.json')); B = np.memmap(src + '.bin', dtype='<f4', mode='r'); BI = B.view('<u4')
srgb = lambda r, g, b: np.array([(c / 255 / 12.92 if c <= 10 else ((c / 255 + .055) / 1.055) ** 2.4) for c in (r, g, b)])
# base roughness and metal of each finish, as in surface.blood
FIN = {'Pink': (.44, .22), 'Salmon': (.44, .22), 'Coral': (.44, .22), 'Pale': (.48, 0), 'Dark': (.50, .55), 'Steel': (.42, .95), 'Rubber': (.82, 0), 'Paper': (.58, 0), 'Piping': (.5, 0)}

class Part: pass
def load(p):
    q = Part(); q.__dict__.update(p); q.finish = p['finish'][7:]; o = p['start'] // 4; n = p['vertices']
    def take(w):
        nonlocal o
        a = np.array(B[o:o + n * w]).reshape(n, w); o += n * w; return a
    q.pos = take(3); q.nor = take(3); q.uv = take(2); q.paint = take(5) if p['painted'] else None
    q.soft3 = take(3) if p['soft'] else None
    q.idx = np.array(BI[o:o + p['indices']]); return q

def weld(pos, idx):
    _, first, back = np.unique(np.round(pos * 1e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    f = back.reshape(-1)[idx].reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return first, f.astype(np.uint32)
def simplify(pos, f, error):
    """Coarsest mesh within an error in metres."""
    dst = np.zeros(f.size, np.uint32); res = np.zeros(1, np.float32)
    k = mo.simplify(dst, f.reshape(-1).copy(), pos.astype(np.float32).copy(), target_index_count=12, target_error=error, options=mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE, result_error=res)
    return dst[:k].reshape(-1, 3)

parts = [load(p) for p in J['parts']]
by = {p.name: p for p in parts}
solid = [p for p in parts if p.paint is not None and '_screws' not in p.name and not p.name.endswith('_R')]
only_right = [p for p in parts if p.paint is not None and '_screws' not in p.name and p.name.endswith('_R') and p.name[:-2] + '_L' not in by]
solid += only_right
screws = lambda p: by.get(p.name[:-2] + '_screws' + p.name[-2:] if p.name[-2:] in ('_L', '_R') else p.name + '_screws')
plain = [p for p in parts if p.paint is None and p.print < 0]
pairs = {p.name: by.get(p.name[:-2] + '_R') for p in solid if p.name.endswith('_L')}

print('parts', len(solid), 'mirrored', sum(v is not None for v in pairs.values()), 'plain', [p.name for p in plain])
welded = {p.name: weld(p.pos, p.idx) for p in solid + plain}
IMPORTANCE = lambda n: .55 if n.startswith(('helmet', 'visor', 'fin', 'hand', 'index', 'middle', 'ring', 'little', 'thumb', 'ear', 'brow', 'chin')) else 1.6 if any(k in n for k in ('hose', 'wire', 'whip', 'joint', 'hip_ball', 'shoulder', 'waist', 'neck', 'spine', 'coat_cuff', 'hem', 'rim', 'calf_bed', 'cords')) else 1.
def reduce(error):
    low, n = {}, 0
    for p in solid + plain:
        first, f = welded[p.name]; e = error * IMPORTANCE(p.name) * (2. if p.finish == 'Film' else .8 if p.finish == 'Glow' else 1)
        g = simplify(p.pos[first], f, e); used, back = np.unique(g, return_inverse=True)
        low[p.name] = (first[used], back.reshape(-1, 3).astype(np.uint32)); n += len(g) * (2 if pairs.get(p.name) is not None else 1)
    return low, n
a, b = 2e-4, 4e-3
for _ in range(7):
    m = (a * b) ** .5; low, n = reduce(m); print(f'error {m*1000:.2f} mm: {n} triangles')
    if n > WANT: a = m
    else: b = m; best = low
    if abs(n - WANT) < 1500 and n <= WANT: break
low = best

# ---- atlas
packer = xatlas.Atlas()
charted = []
for p in solid:
    v, f = low[p.name]; packer.add_mesh(p.pos[v], f, p.nor[v])
co = xatlas.ChartOptions(); co.max_iterations = 2; co.normal_deviation_weight = 1.2; co.max_cost = 4.
po = xatlas.PackOptions(); po.resolution = SIZE; po.padding = 3; po.bilinear = True; po.create_image = False
packer.generate(co, po); print('atlas', packer.width, packer.height, 'use', round(float(packer.utilization), 3) if not hasattr(packer.utilization, '__len__') else packer.utilization)
W, H = packer.width, packer.height
col = np.zeros((SIZE, SIZE, 3), np.float32); orm = np.zeros((SIZE, SIZE, 2), np.float32); nrm = np.zeros((SIZE, SIZE, 3), np.float32); hit = np.zeros((SIZE, SIZE), bool)
sides = []
for i, p in enumerate(solid):
    vm, f, uv = packer[i]; v = low[p.name][0][vm]
    pos, nor = p.pos[v], p.nor[v]; nor = nor / np.linalg.norm(nor, axis=1, keepdims=True).clip(1e-9); px = uv * [W, H] * (SIZE / max(W, H)); uv1 = px / SIZE
    sides.append((p, v, f.astype(np.uint32), uv1))
    hp, hn, hc = [p.pos], [p.nor], [np.c_[p.paint[:, :3], FIN[p.finish][0] + p.paint[:, 3], FIN[p.finish][1] + p.paint[:, 4]]]
    s = screws(p)
    if s is not None: hp.append(s.pos); hn.append(s.nor); hc.append(np.c_[s.paint[:, :3], FIN['Steel'][0] + s.paint[:, 3], FIN['Steel'][1] + s.paint[:, 4]])
    hp, hn, hc = np.concatenate(hp), np.concatenate(hn), np.concatenate(hc); tree = cKDTree(hp)
    X, Y, P, N, T, Bt = [], [], [], [], [], []
    for t in f:
        q = px[t]; lo = np.maximum(np.floor(q.min(0) - 1.5), 0).astype(int); hi = np.minimum(np.ceil(q.max(0) + 1.5), SIZE - 1).astype(int)
        e1, e2 = q[1] - q[0], q[2] - q[0]; det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); gx, gy = gx.ravel(), gy.ravel()
        dx, dy = gx + .5 - q[0, 0], gy + .5 - q[0, 1]
        b1 = (dx * e2[1] - dy * e2[0]) / det; b2 = (dy * e1[0] - dx * e1[1]) / det; b0 = 1 - b1 - b2
        sz = max(np.abs(e1).max(), np.abs(e2).max(), np.abs(e2 - e1).max()); m = 1.3 * sz / abs(det)   # about 1.3 pixels outside the triangle
        k = np.minimum(np.minimum(b0, b1), b2) > -m
        if not k.any(): continue
        w = np.clip(np.stack([b0[k], b1[k], b2[k]], 1), 0, None); w /= w.sum(1, keepdims=True)
        X.append(gx[k]); Y.append(gy[k]); P.append(w @ pos[t]); N.append(w @ nor[t])
        d1, d2 = pos[t[1]] - pos[t[0]], pos[t[2]] - pos[t[0]]
        T.append(np.repeat([(d1 * e2[1] - d2 * e1[1]) / det], k.sum(), 0)); Bt.append(np.repeat([-(d2 * e1[0] - d1 * e2[0]) / det], k.sum(), 0))
    X, Y, P, N, T, Bt = map(np.concatenate, (X, Y, P, N, T, Bt)); N /= np.linalg.norm(N, axis=1, keepdims=True).clip(1e-9)
    d, k = tree.query(P, k=4, workers=-1); n4 = hn[k]; face = (n4 * N[:, None]).sum(-1)
    w = np.clip(face, 0.02, None) / (d + 1e-4); w /= w.sum(1, keepdims=True)
    c = (hc[k] * w[..., None]).sum(1); hn_ = (n4 * np.where(face > .1, w, 1e-6)[..., None]).sum(1); hn_ /= np.linalg.norm(hn_, axis=1, keepdims=True).clip(1e-9)
    T -= N * (T * N).sum(1, keepdims=True); T /= np.linalg.norm(T, axis=1, keepdims=True).clip(1e-12); Bt -= N * (Bt * N).sum(1, keepdims=True); Bt /= np.linalg.norm(Bt, axis=1, keepdims=True).clip(1e-12)
    tn = np.stack([(hn_ * T).sum(1), (hn_ * Bt).sum(1), (hn_ * N).sum(1).clip(.15)], 1); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    col[Y, X] = c[:, :3]; orm[Y, X] = c[:, 3:]; nrm[Y, X] = tn; hit[Y, X] = True
print('covered', hit.mean().round(3))
from scipy.ndimage import distance_transform_edt
_, ij = distance_transform_edt(~hit, return_indices=True)
col, orm, nrm = col[ij[0], ij[1]], orm[ij[0], ij[1]], nrm[ij[0], ij[1]]
enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
img = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
atlas = dict(color=img(enc(np.clip(col, 0, 1))), orm=img(np.stack([np.ones(hit.shape), orm[..., 0].clip(.05, 1), orm[..., 1].clip(0, 1)], -1)), normal=img(nrm * .5 + .5))

# ---- markings: one sheet with alpha
prints = [p for p in parts if p.print >= 0]; order = sorted(prints, key=lambda p: -J['prints'][p.print]['h']); sheet = np.zeros((1024, 1024, 4), np.float32); x = y = row = 0; spot = {}
for p in order:
    d = J['prints'][p.print]; a = np.array(B[d['start'] // 4:d['start'] // 4 + d['w'] * d['h'] * 4]).reshape(d['h'], d['w'], 4); s = .44; w, h = int(d['w'] * s), int(d['h'] * s)
    a = np.stack([np.asarray(Image.fromarray(a[..., k]).resize((w, h), Image.LANCZOS)) for k in range(4)], -1)
    if x + w + 4 > 1024: x, y, row = 0, y + row + 4, 0
    sheet[y:y + h, x:x + w] = a; spot[p.name] = (x / 1024, y / 1024, w / 1024, h / 1024); x += w + 4; row = max(row, h)
print('marking sheet rows to', y + row)
rgb = enc(np.clip(sheet[..., :3], 0, 1)); atlas['marks'] = img(np.dstack([np.where(sheet[..., 3:] > 0, rgb, .5), sheet[..., 3]]))

# ---- glTF
blob = bytearray(); G = dict(asset=dict(version='2.0', generator='sakura game_glb.py'), scene=0, scenes=[dict(name='Sakura', nodes=[])], nodes=[], meshes=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], accessors=[], bufferViews=[], skins=[], animations=[], extensionsUsed=['KHR_materials_clearcoat', 'KHR_materials_emissive_strength'])
def view(b, target=None):
    while len(blob) % 4: blob.append(0)
    v = dict(buffer=0, byteOffset=len(blob), byteLength=len(b)); blob.extend(b)
    if target: v['target'] = target
    G['bufferViews'].append(v); return len(G['bufferViews']) - 1
def acc(a, kind, target=None, minmax=False):
    a = np.ascontiguousarray(a); ct = {'f': 5126, 'H': 5123, 'I': 5125, 'B': 5121}[a.dtype.char if a.dtype.char != 'L' else 'I']
    d = dict(bufferView=view(a.tobytes(), target), componentType=ct, count=len(a), type=kind)
    if minmax: d['min'] = np.atleast_1d(a.min(0)).tolist(); d['max'] = np.atleast_1d(a.max(0)).tolist()
    G['accessors'].append(d); return len(G['accessors']) - 1
def texture(im, name, fmt='PNG'):
    s = io.BytesIO(); im.save(s, fmt); G['images'].append(dict(name=name, mimeType='image/png', bufferView=view(s.getvalue()))); G['textures'].append(dict(source=len(G['images']) - 1, sampler=0)); return dict(index=len(G['textures']) - 1)
def material(**k): G['materials'].append(k); return len(G['materials']) - 1
orm_t = texture(atlas['orm'], 'sakura_orm')
M_BODY = material(name='sakura', pbrMetallicRoughness=dict(baseColorTexture=texture(atlas['color'], 'sakura_color'), metallicRoughnessTexture=orm_t), normalTexture=texture(atlas['normal'], 'sakura_normal'))
M_GLASS = material(name='visor', pbrMetallicRoughness=dict(baseColorFactor=[.006, .005, .007, 1], metallicFactor=0, roughnessFactor=.16), extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1, clearcoatRoughnessFactor=.05)))
M_EYES = material(name='eyes', pbrMetallicRoughness=dict(baseColorFactor=[0, 0, 0, 1], metallicFactor=0, roughnessFactor=1), emissiveFactor=[1, .08, .21], extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=2)))
M_FILM = material(name='jacket', alphaMode='BLEND', doubleSided=True, pbrMetallicRoughness=dict(baseColorFactor=[.93, .88, .93, .16], metallicFactor=0, roughnessFactor=.12), extensions=dict(KHR_materials_clearcoat=dict(clearcoatFactor=1, clearcoatRoughnessFactor=.06)))
M_MARK = material(name='markings', alphaMode='BLEND', pbrMetallicRoughness=dict(baseColorTexture=texture(atlas['marks'], 'sakura_markings'), metallicFactor=0, roughnessFactor=.52))

NAMES = [j['name'] for j in J['joints']]
def flip_joint(j): n = NAMES[j]; m = 'right' + n[4:] if n.startswith('left') else 'left' + n[5:] if n.startswith('right') else n; return NAMES.index(m) if m in NAMES else j
def skin_of(p, v):
    if p.soft3 is None: return np.tile([p.joint, 0, 0, 0], (len(v), 1)).astype(np.uint8), np.tile([1, 0, 0, 0], (len(v), 1)).astype(np.float32)
    s = p.soft3[v]; z = np.zeros(len(v)); j = np.stack([s[:, 0], s[:, 1], z, z], 1); w = np.stack([1 - s[:, 2], s[:, 2], z, z], 1).astype(np.float32)
    j[w == 0] = 0; return j.astype(np.uint8), w
def gather(items):
    """items: part, source vertex ids, triangles, uv. Mirrored partners are added from the same triangles."""
    P, N, U, Jn, We, I = [], [], [], [], [], []; n = 0
    for p, v, f, uv in items:
        for twin in (p, pairs.get(p.name)):
            if twin is None: continue
            pos, nor = p.pos[v].copy(), p.nor[v].copy(); j, w = skin_of(p, v); g = f
            if twin is not p:
                pos[:, 0] *= -1; nor[:, 0] *= -1; g = f[:, [0, 2, 1]]; j = np.where(w > 0, np.vectorize(flip_joint)(j.astype(int)), 0).astype(np.uint8)
            P.append(pos); N.append(nor / np.linalg.norm(nor, axis=1, keepdims=True).clip(1e-9)); U.append(uv); Jn.append(j); We.append(w); I.append(g + n); n += len(v)
    return [np.concatenate(a) for a in (P, N, U, Jn, We, I)]
def primitive(items, mat):
    P, N, U, Jn, We, I = gather(items); I = I.reshape(-1); I = I.astype(np.uint16 if len(P) < 65536 else np.uint32); global TRIS; TRIS += len(I) // 3
    return dict(material=mat, indices=acc(I, 'SCALAR', 34963), attributes=dict(POSITION=acc(P.astype(np.float32), 'VEC3', 34962, True), NORMAL=acc(N.astype(np.float32), 'VEC3', 34962), TEXCOORD_0=acc(U.astype(np.float32), 'VEC2', 34962), JOINTS_0=acc(Jn, 'VEC4', 34962), WEIGHTS_0=acc(We, 'VEC4', 34962)))
TRIS = 0
def simple(p): v, f = low[p.name]; return (p, v, f, p.uv[v])
marks = []
for p in prints:
    first, f = weld(p.pos, p.idx); g = simplify(p.pos[first], f, 2e-4); used, back = np.unique(g, return_inverse=True); v = first[used]; q = Part(); q.__dict__.update(p.__dict__); q.pos = p.pos + p.nor * 1.5e-3; q.name = p.name + '!'
    f = back.reshape(-1, 3).astype(np.uint32); a = p.pos[v]; face = np.cross(a[f[:, 1]] - a[f[:, 0]], a[f[:, 2]] - a[f[:, 0]]); turned = (face * p.nor[v][f[:, 0]]).sum(1) < 0; f[turned] = f[turned][:, [0, 2, 1]]
    x, y, w, h = spot[p.name]; marks.append((q, v, f, (p.uv[v] * [1, -1] + [0, 1]) * [w, h] + [x, y]))
pick = lambda *f: [simple(p) for p in plain if p.finish in f]
print('markings', [(q.name, len(f), np.abs(q.nor).sum(1).min().round(2)) for q, _, f, _ in marks][:6])
bodies = [('body', [primitive(sides, M_BODY), primitive(marks, M_MARK)]), ('visor', [primitive(pick('Glass'), M_GLASS)]), *[(n, [primitive([simple(p) for p in plain if p.finish == 'Glow' and p.name == n], M_EYES)]) for n in ('eyes', 'eyes_hearts', 'eyes_asleep')], ('jacket', [primitive(pick('Film'), M_FILM)])]
print('her triangles', TRIS)

# skeleton
NJ = len(J['joints']); rest = np.array([j['at'] for j in J['joints']]); parent = [j['parent'] for j in J['joints']]
for i, j in enumerate(J['joints']):
    G['nodes'].append(dict(name=j['name'], translation=(rest[i] - (rest[parent[i]] if parent[i] >= 0 else 0)).tolist()))
    if parent[i] >= 0: G['nodes'][parent[i]].setdefault('children', []).append(i)
ibm = np.tile(np.eye(4, dtype=np.float32), (NJ, 1, 1)); ibm[:, 3, :3] = -rest
G['skins'].append(dict(name='Sakura', joints=list(range(NJ)), skeleton=0, inverseBindMatrices=acc(ibm.reshape(-1, 16), 'MAT4')))
top = dict(name='Sakura', children=[0]); G['nodes'].append(top); TOP = len(G['nodes']) - 1; G['scenes'][0]['nodes'] = [TOP]
for name, prims in bodies:
    G['meshes'].append(dict(name=name, primitives=prims)); G['nodes'].append(dict(name=name, mesh=len(G['meshes']) - 1, skin=0)); top['children'].append(len(G['nodes']) - 1)

# the MPX
b = open(mpx, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; m = json.loads(b[20:20 + n]); data = b[28 + n:]
def read(i):
    a = m['accessors'][i]; v = m['bufferViews'][a['bufferView']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; dt = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1', 5120: 'i1', 5122: '<i2'}[a['componentType']]; s = np.dtype(dt).itemsize * w; st = v.get('byteStride', s); o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    r = np.lib.stride_tricks.as_strided(np.frombuffer(data, np.uint8, offset=o, count=st * (a['count'] - 1) + s), (a['count'], s), (st, 1)).copy().view(dt).reshape(-1, w)
    return r.astype(np.float32) / {'i1': 127, '<i2': 32767, 'u1': 255, '<u2': 65535}[dt] if a.get('normalized') else r
mats = {}
def gun_material(k):
    if k in mats: return mats[k]
    s = m['materials'][k]; name = s['name']; p = s.get('pbrMetallicRoughness', {}); r = dict(name='mpx_' + name, pbrMetallicRoughness={q: p[q] for q in ('baseColorFactor', 'metallicFactor', 'roughnessFactor') if q in p})
    if name in ('lower', 'upper', 'furniture'):
        pic = lambda q: Image.open(f'{pngs}/{name}_{q}.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)
        r['pbrMetallicRoughness'].update(baseColorTexture=texture(pic('albedo'), f'mpx_{name}_color'), metallicRoughnessTexture=texture(pic('orm'), f'mpx_{name}_orm')); r['normalTexture'] = texture(pic('normal'), f'mpx_{name}_normal')
    mats[k] = material(**r); return mats[k]
groups = {}
MOVING = {'magazine': 'magazine', 'magazine_floorplate': 'magazine', 'charging_handle': 'charging_handle', 'trigger': 'trigger', 'bolt_catch': 'bolt_catch'}
gun_tris = 0
for nd in m['nodes']:
    if 'mesh' not in nd: continue
    M = np.array(nd['matrix'], float).reshape(4, 4).T if 'matrix' in nd else np.eye(4)
    if 'rotation' in nd: M[:3, :3] = Ro.from_quat(nd['rotation']).as_matrix()
    M[:3, :3] = M[:3, :3] * nd.get('scale', [1, 1, 1]); M[:3, 3] += nd.get('translation', [0, 0, 0])
    for p in m['meshes'][nd['mesh']]['primitives']: groups.setdefault(MOVING.get(nd['name'], 'MPX'), {}).setdefault(p['material'], []).append((p, M))
def gun_mesh(name, sets):
    global gun_tris; prims = []
    for k, ps in sets.items():
        P, N, U, I, n = [], [], [], [], 0
        for p, M in ps:
            a = p['attributes']; pos, nor, uv = read(a['POSITION']), read(a['NORMAL']), read(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((m['accessors'][a['POSITION']]['count'], 2), np.float32)
            pos = (pos @ M[:3, :3].T + M[:3, 3]).astype(np.float32); nor = nor @ np.linalg.inv(M[:3, :3]).astype(np.float32)
            f = read(p['indices']).reshape(-1).astype(np.uint32); g = simplify(pos, f.reshape(-1, 3), 2.2e-4).reshape(-1)
            used, back = np.unique(g, return_inverse=True); P.append(pos[used]); N.append(nor[used]); U.append(uv[used]); I.append(back.reshape(-1) + n); n += len(used)
        P, N, U, I = [np.concatenate(z) for z in (P, N, U, I)]; gun_tris += len(I) // 3; I = I.astype(np.uint16 if n < 65536 else np.uint32)
        prims.append(dict(material=gun_material(k), indices=acc(I, 'SCALAR', 34963), attributes=dict(POSITION=acc(P.astype(np.float32), 'VEC3', 34962, True), NORMAL=acc((N / np.linalg.norm(N, axis=1, keepdims=True).clip(1e-9)).astype(np.float32), 'VEC3', 34962), TEXCOORD_0=acc(U.astype(np.float32), 'VEC2', 34962))))
    G['meshes'].append(dict(name=name, primitives=prims)); return len(G['meshes']) - 1
kids = []
for g, sets in groups.items():
    if g != 'MPX': G['nodes'].append(dict(name=g, mesh=gun_mesh('mpx_' + g, sets))); kids.append(len(G['nodes']) - 1)
for name, at in (('muzzle', [.447, 0, 0]), ('eject', [.118, .012, .024]), ('grip_left', [.285, -.0546, .0105]), ('sight', [.02, .047, 0])): G['nodes'].append(dict(name=name, translation=at)); kids.append(len(G['nodes']) - 1)
gun = dict(name='MPX', mesh=gun_mesh('mpx', groups['MPX']), children=kids); G['nodes'].append(gun); GUN = len(G['nodes']) - 1
hand = [j['name'] for j in J['joints']].index('rightHand'); G['nodes'][hand].setdefault('children', []).append(GUN)
allx = np.concatenate([read(p['attributes']['POSITION']) @ M[:3, :3].T + M[:3, 3] for s in groups.values() for q in s.values() for p, M in q]); print('gun triangles', gun_tris, 'bounds', allx.min(0).round(3), allx.max(0).round(3))

# clips
def quats(M):
    q = Ro.from_matrix(M).as_quat()
    for i in range(1, len(q)):
        if (q[i] * q[i - 1]).sum() < 0: q[i] *= -1
    return q.astype(np.float32)
report = {}
# when each boot is down, as shares of the cycle from the left heel strike; an end above 1 wraps into the next cycle
PLANT = {n: dict(plant_left=[0, d], plant_right=[.5, .5 + d]) for n, d in dict(walk=.5625, walk_video=.594, run=.25, walk_back=.62, strafe_left=.58, strafe_right=.58, crouch_walk=.64).items()}
for c in J['clips']:
    k = c['frames']; a = np.array(B[c['start'] // 4:c['start'] // 4 + k * (NJ + 2) * 12]).reshape(k, NJ + 2, 4, 3).astype(float); R = np.swapaxes(a[:, :, 1:], 2, 3); O = a[:, :, 0]   # columns are axes
    t = acc((np.arange(k) / (k - 1) * c['seconds']).astype(np.float32), 'SCALAR', None, True); S, C = [], []
    def track(node, path, v, kind):
        S.append(dict(input=t, output=acc(v.astype(np.float32), kind), interpolation='LINEAR')); C.append(dict(sampler=len(S) - 1, target=dict(node=node, path=path)))
    for i in range(NJ):
        L = R[:, i] if parent[i] < 0 else np.swapaxes(R[:, parent[i]], 1, 2) @ R[:, i]
        track(i, 'rotation', quats(L), 'VEC4')
        if parent[i] < 0: track(i, 'translation', O[:, i], 'VEC3')
    track(GUN, 'rotation', quats(R[:, NJ]), 'VEC4'); track(GUN, 'translation', O[:, NJ], 'VEC3')
    if np.abs(O[:, NJ + 1]).max() > 1e-4:   # the magazine leaves its well
        m = next(i for i, n in enumerate(G['nodes']) if n.get('name') == 'magazine'); track(m, 'rotation', quats(R[:, NJ + 1]), 'VEC4'); track(m, 'translation', O[:, NJ + 1], 'VEC3')
    G['animations'].append(dict(name=c['name'], samplers=S, channels=C, extras=dict(speed=round(c['speed'], 3), loop=c['loop'], seconds=round(c['seconds'], 4), heading=c['heading'], faces=[[round(f / 60, 3), ['eyes', 'eyes_hearts', 'eyes_asleep'][n]] for f, n in c['faces']], **PLANT.get(c['name'], {}), **({'mag_out': .38, 'mag_in': 1.74, 'bolt_release': 1.86} if c['name'] == 'reload' else {}))))
    report[c['name']] = (R, O, c)
first = report[J['clips'][0]['name']]; G['nodes'][GUN].update(translation=first[1][0, NJ].tolist(), rotation=quats(first[0][:1, NJ])[0].tolist())
while len(blob) % 4: blob.append(0)
G['buffers'] = [dict(byteLength=len(blob))]; t = json.dumps(G, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(blob)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
print('total triangles', TRIS + gun_tris, 'bytes', 28 + len(t) + len(blob))
for k, im in atlas.items(): im.save(out.replace('.glb', f'_{k}.png'))
