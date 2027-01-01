"""Repack sig-mpx/model/mpx_lod*.glb for Bloodshot: plain JPEG textures instead of KTX2, and the
instanced cartridges written out as ordinary nodes.
Usage: mpx_for_bloodshot.py <mpx_lod1.glb> <folder of transcoded PNGs> <out.glb>"""
import io, json, struct, sys
import numpy as np
from PIL import Image
src, pngs, out = sys.argv[1:4]
b = open(src, 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + n]); data = bytearray(b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]])

def read(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    w = {'VEC3': 3, 'VEC4': 4}[a['type']]
    assert a['componentType'] == 5126
    o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(bytes(data[o:o + 4 * w * a['count']]), '<f4').reshape(-1, w)

roots = j['scenes'][j.get('scene', 0)]['nodes']
for i, nd in enumerate(list(j['nodes'])):
    ext = nd.pop('extensions', {}).get('EXT_mesh_gpu_instancing')
    if not ext: continue
    at = ext['attributes']; T = read(at['TRANSLATION']); R = read(at['ROTATION']); mesh = nd.pop('mesh')
    nd['children'] = nd.get('children', [])
    for k in range(len(T)):
        nd['children'].append(len(j['nodes']))
        j['nodes'].append({'name': f"{nd['name']}_{k}", 'mesh': mesh, 'translation': T[k].tolist(), 'rotation': R[k].tolist()})
for im in j['images']:
    name = im['uri'].split('/')[-1].replace('.ktx2', '')
    pic = Image.open(f'{pngs}/{name}.png'); buf = io.BytesIO()
    if 'decals' in name and 'albedo' in name: pic.save(buf, 'PNG', optimize=True); mime = 'image/png'
    else: pic.convert('RGB').save(buf, 'JPEG', quality=91, subsampling=0); mime = 'image/jpeg'
    while len(data) % 4: data.append(0)
    im.clear(); im.update(mimeType=mime, bufferView=len(j['bufferViews']))
    j['bufferViews'].append({'buffer': 0, 'byteOffset': len(data), 'byteLength': buf.tell()}); data += buf.getvalue()
for t in j['textures']: t['source'] = t.pop('extensions')['KHR_texture_basisu']['source']
for key in ('extensionsUsed', 'extensionsRequired'):
    if key in j:
        j[key] = [e for e in j[key] if e not in ('KHR_texture_basisu', 'EXT_mesh_gpu_instancing')]
        if not j[key]: del j[key]
while len(data) % 4: data.append(0)
j['buffers'] = [{'byteLength': len(data)}]
t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
open(out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(data)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(data), b'BIN\0') + data)
