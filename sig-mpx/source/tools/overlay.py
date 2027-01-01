import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

VIEWS = {
    "left": {"origin_px": (750.0, 103.0), "pitch_px": 17.688, "mirror": -1.0},
    "right": {"origin_px": (498.0, 88.5), "pitch_px": 17.152, "mirror": 1.0},
}
PICATINNY_PITCH_MM = 10.008


def reference_in_render_frame(reference: Image.Image, view: dict, size: tuple[int, int], span_mm: float, aim_mm: tuple[float, float]) -> Image.Image:
    width, height = size
    render_px_per_mm = width / span_mm
    reference_px_per_mm = view["pitch_px"] / PICATINNY_PITCH_MM
    ratio = reference_px_per_mm / render_px_per_mm
    origin_x, origin_y = view["origin_px"]
    mirror = view["mirror"]
    a = ratio
    c = origin_x + mirror * aim_mm[0] * reference_px_per_mm - ratio * width / 2
    e = ratio
    f = origin_y - aim_mm[1] * reference_px_per_mm - ratio * height / 2
    return reference.convert("L").transform(size, Image.Transform.AFFINE, (a, 0, c, 0, e, f), resample=Image.Resampling.BICUBIC, fillcolor=255)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("matte", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--view", choices=sorted(VIEWS), required=True)
    parser.add_argument("--span-mm", type=float, default=800.0)
    parser.add_argument("--aim-mm", type=float, nargs=2, default=(78.0, -45.0))
    parser.add_argument("--crop", type=int, nargs=4)
    parser.add_argument("--masks", type=Path)
    args = parser.parse_args()

    matte = Image.open(args.matte).convert("L")
    reference = reference_in_render_frame(Image.open(args.reference), VIEWS[args.view], matte.size, args.span_mm, tuple(args.aim_mm))
    model = np.asarray(matte) < 128
    target = np.asarray(reference) < 200
    if args.masks:
        args.masks.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.where(target, 0, 255).astype(np.uint8)).convert("RGB").save(args.masks / f"{args.view}_reference.png")
        Image.fromarray(np.where(model, 0, 255).astype(np.uint8)).convert("RGB").save(args.masks / f"{args.view}_model.png")
    union = np.logical_or(model, target).sum()
    intersection = np.logical_and(model, target).sum()

    grey = np.asarray(reference).astype(np.float32)
    canvas = np.stack([grey, grey, grey], axis=-1)
    canvas[np.logical_and(target, ~model)] = canvas[np.logical_and(target, ~model)] * 0.35 + np.array([255, 40, 40]) * 0.65
    canvas[np.logical_and(model, ~target)] = np.array([40, 110, 255])
    edge = np.zeros_like(model)
    edge[1:, :] |= model[1:, :] != model[:-1, :]
    edge[:, 1:] |= model[:, 1:] != model[:, :-1]
    canvas[edge] = np.array([0, 200, 0])
    image = Image.fromarray(canvas.clip(0, 255).astype(np.uint8))
    if args.crop:
        image = image.crop(tuple(args.crop))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out)
    print(json.dumps({"iou": round(float(intersection / union), 4), "missing_px": int(np.logical_and(target, ~model).sum()), "extra_px": int(np.logical_and(model, ~target).sum())}))


main()
