"""Anime look for the rendered film: flat light bands, violet-pink shade, hard highlights and plum ink, drawn from Bloodshot's passes.
anime.py <paint passes dir> <coat passes dir> <out dir> [height]   one PNG per sampled frame, in time order.
Render the passes with --set anime=paint and --set anime=coat, BLOODSHOT_AOV=albedo,normal,depth,id,diffuse,matte, at twice the final size."""
import glob, os, struct, sys, zlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, maximum_filter, minimum_filter, median_filter

SUN = np.array([-4.6, 6.45, 7.4]); SUN /= np.linalg.norm(SUN)
HALF = SUN + [0, 0, 1]; HALF /= np.linalg.norm(HALF)
INK, GUN_INK, BACK, FLOOR = (np.array(c) for c in ([.29, .07, .15], [.03, .03, .045], [.93, .87, .90], [.80, .68, .78]))
SHADE, GUN_SHADE = np.array([.84, .67, .84]), np.array([.62, .60, .78])
def load(d, tick, name):
    """Read a scanline EXR as Bloodshot writes it: half or float channels, uncompressed or zipped."""
    b = open(f'{d}/{tick}_{name}.exr', 'rb').read(); p = 8; head = {}
    while b[p]:
        e = b.index(0, p); key = b[p:e].decode(); e2 = b.index(0, e + 1); size = struct.unpack_from('<i', b, e2 + 1)[0]; head[key] = b[e2 + 5:e2 + 5 + size]; p = e2 + 5 + size
    p += 1; x0, y0, x1, y1 = struct.unpack('<4i', head['dataWindow']); W, H = x1 - x0 + 1, y1 - y0 + 1; c, q, ch = head['channels'], 0, []
    while c[q]: e = c.index(0, q); ch.append((c[q:e].decode(), {1: '<f2', 2: '<f4'}[struct.unpack_from('<i', c, e + 1)[0]])); q = e + 17
    kind = head['compression'][0]; rows = {0: 1, 2: 1, 3: 16}[kind]; out = {k: np.zeros((H, W), np.float32) for k, _ in ch}; line = sum(np.dtype(t).itemsize for _, t in ch) * W
    for o in struct.unpack_from(f'<{-(-H // rows)}Q', b, p):
        y, size = struct.unpack_from('<2i', b, o); raw = b[o + 8:o + 8 + size]; n = min(rows, y1 - y + 1)
        if kind and size < n * line:
            a = np.frombuffer(zlib.decompress(raw), np.uint8).astype(np.int64); a = ((np.cumsum(a) - 128 * np.arange(len(a))) & 255).astype(np.uint8); r = np.empty_like(a); h = (len(a) + 1) // 2; r[0::2], r[1::2] = a[:h], a[h:]; raw = r.tobytes()
        q = 0
        for k in range(n):
            for nm, t in ch: s = np.dtype(t).itemsize * W; out[nm][y - y0 + k] = np.frombuffer(raw, t, W, q); q += s
    return np.stack([out[k] for k in 'RGB'], -1)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def jump(a):
    """Largest change to any of the eight neighbours."""
    if a.ndim == 2: return np.maximum(maximum_filter(a, 3) - a, a - minimum_filter(a, 3))
    return np.max([jump(a[..., k]) for k in range(a.shape[-1])], 0)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)

def draw(paint, coat, tick):
    al, n, z, i, df, mt = (load(paint, tick, k) for k in ('albedo', 'normal', 'depth', 'id', 'diffuse', 'matte')); z = z[..., 0]
    eyes, visor, gun = (mt[..., k:k + 1] for k in range(3)); wall = np.abs(i - i[4, 4]).max(-1) < .002; her = ~wall
    # How far each spot faces the sun comes from the surface, smoothed inside her outline, so bands stay clean. The traced light only adds cast shadows.
    w = her.astype(np.float32); sw = gaussian_filter(w, 2.5) + 1e-4; face = (np.stack([gaussian_filter(n[..., k] * w, 2.5) for k in range(3)], -1) / sw[..., None]) @ SUN
    own = np.clip(n @ SUN, 0, 1); sun = df.mean(-1) / np.maximum(al.mean(-1), .02) / 180
    cast = gaussian_filter(median_filter((sun < .22 * own).astype(np.float32), 7), 1) * (own > .12)
    lit = (step(.30, .34, face) * (1 - step(.45, .55, cast)))[..., None]
    colour = srgb(al); colour = np.stack([median_filter(colour[..., k], 3) for k in range(3)], -1)
    colour = colour ** .86; colour = colour + (1 - colour) * .10 * (colour.mean(-1, keepdims=True) > .45)
    flat = colour * (lit + (1 - lit) * (SHADE * (1 - gun) + GUN_SHADE * gun))
    edge = 1 - np.clip(n[..., 2:3], 0, 1); soft = np.stack([gaussian_filter(n[..., k], 1.2) for k in range(3)], -1)
    shine = np.clip(soft @ HALF, 0, 1)[..., None]
    spot = step(.955, .965, shine) * lit * (1 - visor) * (1 - eyes); rim = step(.66, .70, edge) * (n[..., :1] > .1) * (1 - visor)
    flat = flat * (1 - gun * 0) + (1 - flat) * (.55 * spot + .28 * rim) * (1 - .75 * gun)
    sx = n[..., :1] * .8 + n[..., 1:2]
    glass = np.array([.12, .07, .10]) + np.array([.30, .17, .25]) * (((sx > .30) & (sx < .50)) | ((sx > .55) & (sx < .60)))
    flat = flat * (1 - visor) + glass * visor; flat = flat * (1 - eyes) + np.array([1, .42, .62]) * eyes
    # Her shadow on the floor. The backdrop falls dark and noisy far from the light, so only a shadow that reaches her counts.
    dark = (gaussian_filter((sun < .12).astype(np.float32), 4) > .5) & (n[..., 1] > .7) & wall & (z < 1.12 * np.median(z[her])); spots, _ = label(dark); near = np.unique(spots[maximum_filter(her, 31) & dark])
    under = gaussian_filter(np.isin(spots, near[near > 0]).astype(np.float32), 1.5)[..., None]
    ground = BACK * (1 - under) + FLOOR * under; flat = np.where(wall[..., None], ground, flat)
    # Ink: contour where depth or her outline breaks, thin lines between parts and on hard folds.
    outline = maximum_filter(((jump(z) > .05) & maximum_filter(her, 3)).astype(np.float32), 2)
    part = (jump(i) > .02) * maximum_filter(her, 3) * (jump(z) > .0015) * (jump(n) > .12); fold = step(.30, .60, jump(n)) * her * (1 - eyes[..., 0])
    ink = np.maximum(outline, np.maximum(part * .7, fold * .45))[..., None] * (1 - maximum_filter(eyes, (3, 3, 1)))
    dark = INK * (1 - maximum_filter(gun, (3, 3, 1))) + GUN_INK * maximum_filter(gun, (3, 3, 1))
    flat = flat * (1 - ink) + dark * ink
    # The clear jacket: a pale edge and a faint veil where it is in front of her.
    m = load(coat, tick, 'matte')[..., :1] - eyes; m = np.clip(m, 0, 1); cn = load(coat, tick, 'normal'); cn = np.stack([gaussian_filter(cn[..., k], 1.5) for k in range(3)], -1)
    ce = 1 - np.clip(cn[..., 2:3], 0, 1); glint = step(.965, .975, np.clip(cn @ HALF, 0, 1))[..., None]
    rimmed = maximum_filter(m, (3, 3, 1)) - minimum_filter(m, (3, 3, 1))
    a = np.clip(m * (.10 + .26 * step(.52, .58, ce) + .6 * glint), 0, .8); flat = flat * (1 - a) + np.array([1, .95, .975]) * a
    a = np.clip(rimmed * .7, 0, 1) * her[..., None] ; flat = flat * (1 - a * .5) + np.array([.62, .36, .50]) * a * .5
    a = np.clip(rimmed * .7, 0, 1) * wall[..., None]; return flat * (1 - a) + np.array([.62, .36, .50]) * a

if __name__ == '__main__':
    paint, coat, out = sys.argv[1:4]; tall = int(sys.argv[4]) if len(sys.argv) > 4 else 720; os.makedirs(out, exist_ok=True)
    ticks = sorted((os.path.basename(p)[:-11] for p in glob.glob(f'{paint}/*_albedo.exr')), key=lambda t: int(t[1:]))
    for k, t in enumerate(ticks):
        p = draw(paint, coat, t); im = Image.fromarray((np.clip(p, 0, 1) * 255 + .5).astype(np.uint8)); im.resize((round(im.width * tall / im.height), tall), Image.LANCZOS).save(f'{out}/{k:04d}.png')
