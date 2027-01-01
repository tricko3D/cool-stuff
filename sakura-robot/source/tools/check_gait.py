"""Measures the finished joint tracks: how far planted soles slide, dip into the floor, and how fast joints snap. check_gait.py <target/sakura_game>"""
import json, sys, numpy as np
from scipy.spatial.transform import Rotation as Ro
s = sys.argv[1]; J = json.load(open(s + '.json')); B = np.memmap(s + '.bin', '<f4', 'r'); NJ = len(J['joints']); rest = np.array([j['at'] for j in J['joints']])
soles = {}
for p in J['parts']:
    if p['name'].startswith('boot_sole'):
        o, n = p['start'] // 4, p['vertices']; pos = np.array(B[o:o + 3 * n]).reshape(-1, 3); w = np.array(B[o + 13 * n:o + 16 * n]).reshape(-1, 3); k = pos[:, 1] < .006; soles[p['name'][-1]] = (pos[k][::7], w[k][::7])
for c in J['clips']:
    k = c['frames']; a = np.array(B[c['start'] // 4:c['start'] // 4 + k * (NJ + 2) * 12]).reshape(k, NJ + 2, 4, 3); R = np.swapaxes(a[:, :, 1:], 2, 3); O = a[:, :, 0]; dt = c['seconds'] / (k - 1); worst = []; low = 0; down = 0
    for pos, w in soles.values():
        i, j, t = w[:, 0].astype(int), w[:, 1].astype(int), w[:, 2:]
        P = np.stack([(np.einsum('nij,nj->ni', R[f, i], pos - rest[i]) + O[f, i]) * (1 - t) + (np.einsum('nij,nj->ni', R[f, j], pos - rest[j]) + O[f, j]) * t for f in range(k)]); low = min(low, P[..., 1].min())
        for f in range(k - 1):
            g = (P[f, :, 1] < .006) & (P[f + 1, :, 1] < .006)
            if g.any(): down += 1; worst.append(np.linalg.norm((P[f + 1] - P[f])[g][:, [0, 2]] + c['speed'] * dt * np.array([np.sin(np.radians(c['heading'])), np.cos(np.radians(c['heading']))]), axis=1).mean() * 1000)
    par = [j['parent'] for j in J['joints']]; top = []
    for i in range(1, NJ):
        L = Ro.from_matrix(np.swapaxes(R[:-1, par[i]], 1, 2) @ R[:-1, i]); v = (L.inv() * Ro.from_quat(np.roll(L.as_quat(), -1, 0))).as_rotvec(degrees=True) / dt; acc = np.linalg.norm(np.roll(v, -1, 0) - v, axis=1).max() * dt * 4 if c['loop'] else 0; top.append((acc, np.linalg.norm(v, axis=1).max(), J['joints'][i]['name']))
    print(c['name'], f"slide mean {np.mean(worst or [0]):.2f} worst {np.max(worst or [0]):.2f} mm per frame, lowest sole {low*1000:.1f} mm, sole down {down/2/(k-1):.0%}", 'snappiest', [(round(float(x), 1), round(float(y)), n) for x, y, n in sorted(top)[-3:]])
