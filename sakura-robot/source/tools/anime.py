"""Anime look for the rendered film: flat light bands, violet-pink shade, hard highlights and plum ink, drawn from Bloodshot's passes.
anime.py <paint passes dir> <coat passes dir> <out dir> [height]   one PNG per sampled frame, in time order.
Render the passes with --set anime=paint and --set anime=coat, BLOODSHOT_AOV=albedo,normal,depth,id,diffuse,matte, at twice the final size."""
import glob, os, struct, sys, zlib
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, maximum_filter, minimum_filter, median_filter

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

def big(mask, size):
    """Drop islands smaller than size pixels."""
    spots, n = label(mask, np.ones((3, 3))); return (np.bincount(spots.ravel()) >= size)[spots] & mask
def shape(mask, size, soft):
    """A clean hard shape from a noisy mask: no specks, no pinholes, a smooth boundary about one pixel wide."""
    mask = gaussian_filter(mask.astype(np.float32), soft) > .5; mask = big(mask, size); mask = ~big(~mask, size); return step(.34, .66, gaussian_filter(mask.astype(np.float32), soft * .7))
def chain(strong, weak, size):
    """Line pixels: weak ones count only where they join a strong one, so lines run on without gaps and stray specks go."""
    spots, n = label(weak, np.ones((3, 3))); keep = np.zeros(n + 1, bool); keep[np.unique(spots[strong & weak])] = True; keep[0] = False; return big(keep[spots], size)
def thin(mask):
    """One pixel wide centre line of a mask (Zhang and Suen)."""
    ys, xs = np.nonzero(mask); box = np.s_[max(ys.min() - 2, 0):ys.max() + 3, max(xs.min() - 2, 0):xs.max() + 3]; out = np.zeros_like(mask); a = np.pad(mask[box], 1)
    for _ in range(12):
        gone = 0
        for turn in (0, 1):
            y, x = np.nonzero(a); p = [a[y + dy, x + dx].astype(np.int8) for dy, dx in ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
            count = sum(p); turns = sum((p[k] == 0) & (p[(k + 1) % 8] == 1) for k in range(8)); u, v = ((p[0] * p[2] * p[4], p[2] * p[4] * p[6]) if turn == 0 else (p[0] * p[2] * p[6], p[0] * p[4] * p[6]))
            cut = (count >= 2) & (count <= 6) & (turns == 1) & (u == 0) & (v == 0); a[y[cut], x[cut]] = False; gone += cut.sum()
        if not gone: break
    out[box] = a[1:-1, 1:-1]; return out
def trim(line, steps):
    """Shorten loose ends, which removes the small spurs that thinning leaves. Closed outlines stay as they are."""
    line = np.pad(line, 1)
    for _ in range(steps):
        y, x = np.nonzero(line); ends = sum(line[y + dy, x + dx].astype(np.int8) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) <= 2; line[y[ends], x[ends]] = False
    return line[1:-1, 1:-1]
def stroke(mask, width, soft, spurs=0, merge=0, short=0):
    """An even pen line along a mask of edge pixels. merge joins edges that run closer than that, short drops little ticks, which would flicker."""
    if not mask.any(): return mask.astype(np.float32)
    if merge: mask = distance_transform_edt(distance_transform_edt(~mask) <= merge / 2) > merge / 2
    line = trim(thin(gaussian_filter(mask.astype(np.float32), min(soft, 1.35)) > .42), spurs)
    if not line.any(): return np.zeros((2,) + line.shape, np.float32) if short else line.astype(np.float32)
    far, (y, x) = distance_transform_edt(~line, return_indices=True); pen = (far <= width / 2).astype(np.float32)
    ink = step(.30, .70, gaussian_filter(pen, soft))
    if short:  # the shorter a stroke, the fainter, so none appears or vanishes at once
        spots, _ = label(line, np.ones((3, 3))); size = (np.bincount(spots.ravel()) / short).astype(np.float32)[spots[y, x]]; return np.stack([ink * np.clip(size - .5, 0, 1), np.clip(size / 2 - 1, 0, 1)])
    return ink

def fine(paint, tick):
    """Thin lines between parts and on hard folds, and which of them are long."""
    n, z, i, mt = (load(paint, tick, k) for k in ('normal', 'depth', 'id', 'matte')); z = z[..., 0]; S = z.shape[0] / 1440; her = np.abs(i - i[4, 4]).max(-1) >= .002
    dz, dn = jump(z), jump(n); inside = her & ~maximum_filter(mt[..., 0] > .1, 5); part = (jump(i) > .02) & (dz > .0015) & (dn > .12)
    return stroke(chain(((dn > .5) | part & (dn > .25)) & inside, ((dn > .34) | part) & inside, 46 * S), 2.2 * S, .7 * S, round(2 * S), 0 * S, 50 * S)
def steady(own, others):
    """A short line stays only as far as the frames around this one have it too, so small details don't blink."""
    ink, far = own
    if not others: return ink
    back = sum(maximum_filter(o[0], round(13 * ink.shape[0] / 1440) | 1) for o in others) / len(others); return ink * np.maximum(far, np.clip(back * 1.3, 0, 1))

def draw(paint, coat, tick, lines=None):
    al, n, z, i, df, mt = (load(paint, tick, k) for k in ('albedo', 'normal', 'depth', 'id', 'diffuse', 'matte')); z = z[..., 0]; S = z.shape[0] / 1440
    eyes, visor, gun = (mt[..., k:k + 1] for k in range(3)); wall = np.abs(i - i[4, 4]).max(-1) < .002; her = ~wall
    # How far each spot faces the sun comes from the surface, smoothed inside her outline, so bands stay clean. The traced light only adds cast shadows.
    w = her.astype(np.float32); sw = gaussian_filter(w, 2.5) + 1e-4; face = (np.stack([gaussian_filter(n[..., k] * w, 2.5) for k in range(3)], -1) / sw[..., None]) @ SUN
    own = np.clip(n @ SUN, 0, 1); sun = df.mean(-1) / np.maximum(al.mean(-1), .02) / 180
    lit = shape((face > .32) & ~((gaussian_filter((sun < .22 * own).astype(np.float32), 2 * S) > .5) & (own > .12)) | wall, 260 * S * S, 1.8 * S)[..., None]
    colour = srgb(al); colour = np.stack([median_filter(colour[..., k], 5) for k in range(3)], -1)
    # Screw heads and print too small to read would only sparkle: they take the colour around them.
    k = max(2, round(2 * S)); wide = np.stack([median_filter(colour[::k, ::k, c], 9) for c in range(3)], -1).repeat(k, 0).repeat(k, 1)[:z.shape[0], :z.shape[1]]
    odd = np.abs(colour - wide).max(-1) > .10; odd = maximum_filter(odd & ~big(odd, 150 * S * S), 3) & her & (gun[..., 0] < .5); colour[odd] = wide[odd]
    colour = colour ** .86; colour = colour + (1 - colour) * .10 * (colour.mean(-1, keepdims=True) > .45)
    flat = colour * (lit + (1 - lit) * (SHADE * (1 - gun) + GUN_SHADE * gun))
    edge = 1 - np.clip(n[..., 2:3], 0, 1); soft = np.stack([gaussian_filter(n[..., k], 1.2) for k in range(3)], -1)
    shine = np.clip(soft @ HALF, 0, 1)[..., None]
    spot = shape(shine[..., 0] > .96, 90 * S * S, 1.5 * S)[..., None] * lit * (1 - visor) * (1 - eyes); rim = shape((edge[..., 0] > .68) & (n[..., 0] > .1) & her, 120 * S * S, 1.2 * S)[..., None] * her[..., None] * (1 - visor)
    flat = flat * (1 - gun * 0) + (1 - flat) * (.55 * spot + .28 * rim) * (1 - .75 * gun)
    sx = n[..., :1] * .8 + n[..., 1:2]
    glass = np.array([.12, .07, .10]) + np.array([.30, .17, .25]) * (((sx > .30) & (sx < .50)) | ((sx > .55) & (sx < .60)))
    flat = flat * (1 - visor) + glass * visor; flat = flat * (1 - eyes) + np.array([1, .42, .62]) * eyes
    # Her shadow on the floor. The backdrop falls dark and noisy far from the light, so only what is as close as she is counts, and no small spots.
    dark = (gaussian_filter((sun < .12).astype(np.float32), 4) > .5) & (n[..., 1] > .7) & wall & (z < 1.12 * np.median(z[her])); spots, _ = label(dark); near = np.union1d(np.unique(spots[maximum_filter(her, 31) & dark]), np.flatnonzero(np.bincount(spots.ravel()) > 2500 * S * S))  # in the air it is large but touches nothing
    under = gaussian_filter(np.isin(spots, near[near > 0]).astype(np.float32), 1.5)[..., None]
    ground = BACK * (1 - under) + FLOOR * under; flat = np.where(wall[..., None], ground, flat)
    # Ink: contour where depth or her outline breaks, thin lines between parts and on hard folds.
    near = maximum_filter(her, 3); dz = jump(z); lines = fine(paint, tick)[0] if lines is None else lines
    rim_of = jump(big(gaussian_filter(her.astype(np.float32), S) > .5, 400 * S * S).astype(np.float32)) > 0  # her silhouette, also where a boot meets the floor
    outline = stroke(chain(((dz > .05) | rim_of) & near, ((dz > .025) | rim_of) & near, 40 * S), 3.8 * S, .9 * S, round(9 * S))
    ink = np.maximum(outline, lines * .75)[..., None] * (1 - maximum_filter(eyes, (3, 3, 1)) * ~maximum_filter(wall, round(8 * S) | 1)[..., None])  # eyes stay clean, except where one reaches her outline
    dark = INK * (1 - maximum_filter(gun, (3, 3, 1))) + GUN_INK * maximum_filter(gun, (3, 3, 1))
    flat = flat * (1 - ink) + dark * ink
    # The clear jacket: a pale edge and a faint veil where it is in front of her.
    m = load(coat, tick, 'matte')[..., :1] - eyes; m = np.clip(m, 0, 1); cn = load(coat, tick, 'normal'); cn = np.stack([gaussian_filter(cn[..., k], 1.5) for k in range(3)], -1)
    ce = 1 - np.clip(cn[..., 2:3], 0, 1); glint = step(.965, .975, np.clip(cn @ HALF, 0, 1))[..., None]
    body = gaussian_filter((m[..., 0] > .5).astype(np.float32), 1.5 * S) > .5; rimmed = stroke(big(jump(body.astype(np.float32)) > 0, 60 * S), 1.8 * S, .9 * S)[..., None]
    a = np.clip(m * (.10 + .26 * step(.52, .58, ce) + .6 * glint), 0, .8); flat = flat * (1 - a) + np.array([1, .95, .975]) * a
    a = np.clip(rimmed * .7, 0, 1) * her[..., None] ; flat = flat * (1 - a * .5) + np.array([.62, .36, .50]) * a * .5
    a = np.clip(rimmed * .7, 0, 1) * wall[..., None]; return flat * (1 - a) + np.array([.62, .36, .50]) * a

def sketch(job): paint, out, t = job; np.save(f'{out}/lines_{t}.npy', (fine(paint, t) * 255 + .5).astype(np.uint8))
def page(job):
    paint, coat, out, tall, k, t, around = job; read = lambda q: np.load(f'{out}/lines_{q}.npy').astype(np.float32) / 255
    p = draw(paint, coat, t, steady(read(t), [read(q) for q in around])); im = Image.fromarray((np.clip(p, 0, 1) * 255 + .5).astype(np.uint8)); im.resize((round(im.width * tall / im.height), tall), Image.LANCZOS).save(f'{out}/{k:04d}.png')

if __name__ == '__main__':
    # anime.py <paint dir> <coat dir> <out dir> [height] [frames drawn at once, about 3 GB each for 4K passes]
    # Give it a whole clip at once: fine lines are checked against the two frames before and after.
    paint, coat, out = sys.argv[1:4]; tall = int(sys.argv[4]) if len(sys.argv) > 4 else 720; os.makedirs(out, exist_ok=True)
    ticks = sorted((os.path.basename(p)[:-11] for p in glob.glob(f'{paint}/*_albedo.exr')), key=lambda t: int(t[1:]))
    with Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 1) as pool:
        pool.map(sketch, [(paint, out, t) for t in ticks], chunksize=1)
        pool.map(page, [(paint, coat, out, tall, k, t, [ticks[j] for j in (k - 2, k - 1, k + 1, k + 2) if 0 <= j < len(ticks)]) for k, t in enumerate(ticks)], chunksize=1)
    for t in ticks: os.remove(f'{out}/lines_{t}.npy')
