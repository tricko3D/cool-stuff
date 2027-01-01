"""Repaint the sun shadows of a render as flat, brush-edged colour.

usage: paint_shadows.py full.png shade.png out.png [strength 0..1] [corners]
Add "corners" for far or high views: it keeps straight, razor-sharp edges (building corners) as rendered,
so only real cast shadows get a brush edge.
full.png is the normal render, shade.png the same view with sun=0.
Where they agree, the sun does not reach: that is the shadow, whatever colour the surface is.
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def load(p):
    c = np.asarray(Image.open(p).convert("RGB"), np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def save(p, c):
    c = np.clip(c, 0, 1)
    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    Image.fromarray((c * 255 + 0.5).astype(np.uint8)).save(p)


def noise(shape, size, seed):
    """Smooth noise, about -1 to 1, with features `size` pixels wide."""
    r = np.random.default_rng(seed)
    h, w = shape
    g = r.standard_normal((int(h / size) + 4, int(w / size) + 4)).astype(np.float32)
    n = nd.zoom(g, size, order=3)[:h, :w]
    return n / (n.std() * 2)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def corner_mask(sun, k):
    """1 near straight edges that jump within a pixel or two, 0 near soft or leafy shadow edges."""
    def span(n):
        return nd.maximum_filter(sun, n) - nd.minimum_filter(sun, n)
    wide = span(int(13 * k) | 1)
    sharp = step(0.45, 0.65, span(3) / (wide + 1e-3)) * step(0.25, 0.45, wide)
    s = nd.gaussian_filter(sun, 1.0 * k)
    gy, gx = nd.sobel(s, 0), nd.sobel(s, 1)
    a, b, c = (nd.gaussian_filter(q, 9 * k) for q in (gx * gx, gy * gy, gx * gy))
    straight = np.sqrt((a - b) ** 2 + 4 * c * c) / (a + b + 1e-4)
    m = sharp * step(0.60, 0.80, straight)
    m = nd.gaussian_filter(m, 3 * k) * 4 * k  # drop lone pixels, keep lines
    m = step(0.25, 0.6, m)
    return np.clip(nd.gaussian_filter(nd.maximum_filter(m, int(19 * k) | 1), 2.5 * k), 0, 1)


def main(full, shade, out, strength=1.0, corners=False):
    f, s = load(full), load(shade)
    h, w = f.shape[:2]
    k = h / 1080.0
    lf, ls = f @ LUM, s @ LUM
    # Share of the light that comes from the sun: 0 in shadow, independent of the surface colour.
    raw = np.clip((lf - ls) / (lf + 0.004), 0, 1)
    sun = np.clip(raw / np.percentile(raw[raw > 0.25], 60), 0, 1)

    # Leave alone whatever shines by itself: sky, mist, lamps, road lights, and far towers behind the haze.
    # Without the sun they are still bright, while real shadow is not.
    blue = (s[..., 2] > 1.45 * s[..., 0]) & (ls > 0.10) & (raw < 0.06)
    own = np.maximum(step(0.20, 0.30, ls), nd.binary_opening(blue, iterations=2).astype(np.float32))
    sky = np.maximum(own, nd.gaussian_filter(nd.maximum_filter(own, 3), 0.8))

    # Brush: join speckle into blobs, then wobble the edge with slow and quick hand movement.
    blob = nd.median_filter(sun, size=int(9 * k) | 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dy = noise((h, w), 34 * k, 1) * 4.2 * k + noise((h, w), 10 * k, 2) * 2.0 * k
    dx = noise((h, w), 34 * k, 3) * 4.2 * k + noise((h, w), 10 * k, 4) * 2.0 * k
    moved = nd.map_coordinates(blob, [yy + dy, xx + dx], order=1, mode="nearest")
    # Near the outline of an object keep the true shadow, so paint stays inside the lines.
    edge = nd.gaussian_gradient_magnitude(np.log(ls + 0.03), 1.2 * k)
    keep = nd.gaussian_filter(step(0.10, 0.26, nd.maximum_filter(edge, int(5 * k) | 1)), 1.5 * k)
    hard = corner_mask(sun, k) if corners else 0.0 * keep
    keep = np.maximum(keep, hard)
    blob = moved * (1 - keep) + sun * keep
    # Only a cast edge becomes crisp. Gently turning surfaces keep their soft shading.
    small = nd.gaussian_filter(blob, 1.5 * k)
    span = nd.maximum_filter(small, int(25 * k) | 1) - nd.minimum_filter(small, int(25 * k) | 1)
    cast = nd.gaussian_filter(step(0.35, 0.65, span), 6 * k) * (1 - 0.7 * keep) * (1 - hard)
    light = step(0.38, 0.52, blob) * cast + sun * (1 - cast)
    light = light[..., None]
    p = sun[..., None]

    # What each pixel would look like fully in shadow and fully in sun.
    lo = sun < 0.04
    bounce = float(np.median((lf / (ls + 1e-3))[lo & (ls > 0.02)]))
    gain = float(np.median((lf / (ls + 1e-3))[(sun > 0.85) & (ls > 0.02)]))
    dark = f * (1 - p) + s * bounce * p
    lit = f * (1 + (1 - p) * np.clip(gain * ls / (lf + 1e-3) - 1, 0, 2.2)[..., None] * step(0.05, 0.5, light))
    # Shade is bluer than sunlight, so warm the filled strip or it shows as a pale halo.
    fill = np.clip(lit / (f + 1e-3) - 1, 0, 1)
    lit = lit * (1 + fill * (np.array([1.05, 0.98, 0.78], np.float32) - 1))
    near = nd.gaussian_filter(f * p, (18 * k, 18 * k, 0)) / (nd.gaussian_filter(p, (18 * k, 18 * k, 0)) + 1e-3)
    lit = np.minimum(lit, np.maximum(f, near * 1.12))

    # The wash: violet-blue, flatter and a little lighter than a photographed shadow, with brush streaks.
    grey = (dark @ LUM)[..., None]
    mass = nd.gaussian_filter(grey[..., 0], 16 * k)[..., None]
    flat = np.clip(mass / (grey + 1e-3), 0.6, 1.6) ** 0.25
    tone = np.array([0.90, 0.92, 1.42], np.float32)
    tone = tone / (tone @ LUM)
    sat = (dark.max(-1) - dark.min(-1)) / (dark.max(-1) + 1e-3)
    t = 0.42 * step(0.01, 0.07, mass) * (1 - 0.85 * step(0.45, 0.80, nd.gaussian_filter(sat, 1.5 * k))[..., None])
    wash = (dark * (1 - t) + grey * tone * t) * flat * 1.12
    u, v = (xx * 0.90 + yy * 0.44) / k, (yy * 0.90 - xx * 0.44) / k
    r = np.random.default_rng(9).standard_normal((512, 512)).astype(np.float32)
    streak = nd.map_coordinates(r, [v / 5.0, u / 70.0], order=3, mode="wrap")[..., None]
    rim = np.exp(-(((blob - 0.34) / 0.13) ** 2))[..., None] * cast[..., None]
    wash = wash * (1 + 0.050 * streak) * (1 - 0.13 * rim)

    img = wash * (1 - light) + lit * light
    img = f * (1 - strength) + img * strength
    img = f * sky[..., None] + img * (1 - sky[..., None])
    save(out, img)
    print(f"{out}: bounce {bounce:.2f}, sun gain {gain:.2f}, sky {100 * sky.mean():.0f}%")


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], a[3], float(a[4]) if len(a) > 4 else 1.0, "corners" in a[5:])
