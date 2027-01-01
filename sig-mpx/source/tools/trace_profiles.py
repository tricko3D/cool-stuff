import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from skimage import measure

PICATINNY_PITCH_MM = 10.008
VIEWS = {
    "left": {"image": "p025_img1_1239x407.png", "origin_px": (750.0, 103.0), "pitch_px": 17.688, "mirror": -1.0},
    "right": {"image": "p026_img0_1280x489.png", "origin_px": (498.0, 88.5), "pitch_px": 17.152, "mirror": 1.0},
}
PARTS = {
    "lower_receiver": {
        "view": "left",
        "region": [(432, 133.5), (409, 138), (396, 150), (396, 280), (641, 280), (641, 193), (694.5, 193), (697, 185), (702, 176), (710, 167), (721.5, 160), (741.5, 156.2), (742.5, 175), (773, 175), (773, 133.5)],
        "hole_seeds": [(575, 225)],
        "hole_closing_px": 7,
        "hole_overrides": {"simplify_px": 1.2, "corner_deg": 80.0, "lines": False, "run_smoothing": 5.0, "run_spacing_px": 11.0},
    },
    "pistol_grip": {
        "view": "left",
        "region": [(642, 194.2), (695.4, 194.2), (698, 186), (703, 177), (711, 168), (722, 161.2), (741.3, 157.4), (741.3, 176), (830, 200), (830, 395), (642, 395)],
        "simplify_px": 1.3,
        "corner_deg": 70.0,
        "lines": False,
        "run_smoothing": 3.5,
        "run_spacing_px": 9.0,
    },
    "stock_strut": {"view": "left", "region": [(822, 60), (948, 60), (948, 130), (822, 130)]},
    "stock_body": {
        "view": "left",
        "region": [(950.5, 50), (1183, 50), (1183, 300), (950.5, 300)],
        "hole_seeds": [(1120, 190)],
    },
    "buttpad": {"view": "left", "region": [(1183.6, 50), (1215, 50), (1215, 300), (1183.6, 300)], "simplify_px": 0.3},
    "magazine_exposed": {"view": "right", "region": [(730, 262), (835, 262), (900, 480), (780, 480)]},
}
SUPERSAMPLE = 4
SMOOTHING_SIGMA_PX = 0.6
INK_LEVEL = 150.0
SIMPLIFY_TOLERANCE_PX = 0.45
CORNER_ANGLE_DEG = 30.0
MIN_HOLE_AREA_PX = 30.0
LONG_EDGE_PX = 12.0
RUN_SMOOTHING_SAMPLES = 1.5
RUN_SPACING_PX = 4.0


def region_alpha(size: tuple[int, int], polygon: list[tuple[float, float]]) -> np.ndarray:
    width, height = size
    big = Image.new("L", (width * SUPERSAMPLE, height * SUPERSAMPLE), 0)
    ImageDraw.Draw(big).polygon([((x + 0.5) * SUPERSAMPLE, (y + 0.5) * SUPERSAMPLE) for x, y in polygon], fill=255)
    return np.asarray(big.resize((width, height), Image.Resampling.BOX), dtype=np.float32) / 255.0


def ink_field(grey: np.ndarray, part: dict) -> np.ndarray:
    alpha = region_alpha((grey.shape[1], grey.shape[0]), part["region"])
    field = 255.0 - alpha * (255.0 - grey)
    ink = field < INK_LEVEL
    filled = ndimage.binary_fill_holes(ink)
    interior_gaps = filled & ~ink
    labels, _ = ndimage.label(interior_gaps)
    kept = np.zeros_like(ink)
    for seed_x, seed_y in part.get("hole_seeds", []):
        label = labels[int(round(seed_y)), int(round(seed_x))]
        if label:
            kept |= labels == label
    closing = part.get("hole_closing_px", 0)
    if closing:
        disk = np.hypot(*np.mgrid[-closing : closing + 1, -closing : closing + 1]) <= closing
        kept = ndimage.binary_closing(kept, structure=disk)
        field = np.where(kept, 255.0, field)
        kept = ndimage.binary_dilation(kept, iterations=2)
    return np.where(interior_gaps & ~kept, 0.0, field)


def polygon_area(points: np.ndarray) -> float:
    x, y = points[:, 0], points[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def turn_angle_deg(polygon: np.ndarray, index: int) -> float:
    before = polygon[index] - polygon[index - 1]
    after = polygon[(index + 1) % len(polygon)] - polygon[index]
    cosine = float(np.dot(before, after) / (np.linalg.norm(before) * np.linalg.norm(after) + 1e-9))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def break_indices(polygon: np.ndarray, corner_deg: float, lines: bool) -> list[int]:
    count = len(polygon)
    breaks = set()
    for index in range(count):
        if turn_angle_deg(polygon, index) > corner_deg:
            breaks.add(index)
        if lines and np.linalg.norm(polygon[(index + 1) % count] - polygon[index]) >= LONG_EDGE_PX:
            breaks.update((index, (index + 1) % count))
    return sorted(breaks)


def smooth_run(loop: np.ndarray, start: int, end: int, part: dict) -> np.ndarray:
    count = len(loop)
    span = (end - start) % count or count
    run = np.array([loop[(start + offset) % count] for offset in range(span + 1)])
    smoothed = ndimage.gaussian_filter1d(run, part.get("run_smoothing", RUN_SMOOTHING_SAMPLES), axis=0, mode="nearest")
    smoothed[0], smoothed[-1] = run[0], run[-1]
    lengths = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(smoothed, axis=0), axis=1))])
    samples = max(3, int(round(lengths[-1] / part.get("run_spacing_px", RUN_SPACING_PX))) + 1)
    targets = np.linspace(0.0, lengths[-1], samples)
    return np.column_stack([np.interp(targets, lengths, smoothed[:, axis]) for axis in (0, 1)])


def segments(loop: np.ndarray, part: dict, to_mm) -> list[dict]:
    closed = loop[:-1]
    simplified = measure.approximate_polygon(loop, part.get("simplify_px", SIMPLIFY_TOLERANCE_PX))[:-1]
    lookup = {tuple(point): index for index, point in enumerate(closed)}
    source = [lookup[tuple(point)] for point in simplified]
    breaks = break_indices(simplified, part.get("corner_deg", CORNER_ANGLE_DEG), part.get("lines", True))
    if len(breaks) < 2:
        return [{"kind": "closed_spline", "points": to_mm(smooth_run(closed, source[0], source[0], part)[:-1]).round(3).tolist()}]
    result = []
    for position, start in enumerate(breaks):
        end = breaks[(position + 1) % len(breaks)]
        if part.get("lines", True) and (end - start) % len(simplified) == 1:
            points = np.array([simplified[start], simplified[end]])
            kind = "line"
        else:
            points = smooth_run(closed, source[start], source[end], part)
            kind = "spline"
        result.append({"kind": kind, "points": to_mm(points).round(3).tolist()})
    return result


def trace(name: str, part: dict, references: Path) -> dict:
    view = VIEWS[part["view"]]
    grey = np.asarray(Image.open(references / view["image"]).convert("L"), dtype=np.float32)
    field = ndimage.gaussian_filter(ink_field(grey, part), SMOOTHING_SIGMA_PX)
    padded = np.pad(field, 2, constant_values=255.0)
    loops = [loop[:, ::-1] - 2.0 for loop in measure.find_contours(padded, INK_LEVEL) if np.allclose(loop[0], loop[-1])]
    loops.sort(key=lambda loop: abs(polygon_area(loop)), reverse=True)
    mm_per_px = PICATINNY_PITCH_MM / view["pitch_px"]
    origin_x, origin_y = view["origin_px"]

    def to_mm(points: np.ndarray) -> np.ndarray:
        return np.column_stack([
            view["mirror"] * (points[:, 0] - origin_x) * mm_per_px,
            (origin_y - points[:, 1]) * mm_per_px,
        ])

    def describe(loop: np.ndarray) -> list[dict]:
        return segments(loop, part, to_mm)

    hole_part = {**part, **part.get("hole_overrides", {})}
    holes = [
        segments(loop, hole_part, to_mm)
        for loop in loops[1:]
        if part.get("hole_seeds") and abs(polygon_area(loop)) > MIN_HOLE_AREA_PX
    ]
    return {"view": part["view"], "outer": describe(loops[0]), "holes": holes}


def main() -> None:
    references, out = Path(sys.argv[1]), Path(sys.argv[2])
    traced = {name: trace(name, part, references) for name, part in PARTS.items()}
    out.write_text(json.dumps(traced, indent=1))
    for name, profile in traced.items():
        print(name, "segments", len(profile["outer"]), "points", sum(len(s["points"]) for s in profile["outer"]), "holes", len(profile["holes"]))


main()
