import sys
from pathlib import Path

from PIL import Image

photos, renders, output = (Path(argument) for argument in sys.argv[1:])
CELL = (960, 540)
PAIRS = {
    "photo_match_receivers.jpg": [
        ("sig_official/kit-mpx-upper-right-web.jpg", (0.05, 0.05, 0.98, 0.95), "upper_right"),
        ("athlon_2017/SIG-MPX-00041.jpg", (0.0, 0.0, 1.0, 1.0), "lower_left"),
        ("athlon_2017/SIG-MPX-00055.jpg", (0.0, 0.0, 1.0, 1.0), "lower_right"),
    ],
    "photo_match_overall.jpg": [
        ("recoil_2015/SIG-MPX-01.jpg", (0.0, 0.0, 1.0, 1.0), "front_right"),
        ("recoil_2015/SIG-MPX-04.jpg", (0.0, 0.1, 1.0, 0.95), "side_right"),
        ("sig_official/mpx-k-hero-left.jpg", (0.1, 0.05, 0.9, 0.75), "hero_left"),
    ],
}


def fitted(image: Image.Image) -> Image.Image:
    cell = Image.new("RGB", CELL, "white")
    image.thumbnail(CELL, Image.LANCZOS)
    cell.paste(image, ((CELL[0] - image.width) // 2, (CELL[1] - image.height) // 2))
    return cell


for name, pairs in PAIRS.items():
    sheet = Image.new("RGB", (CELL[0] * 2, CELL[1] * len(pairs)))
    for row, (photo, crop, render) in enumerate(pairs):
        source = Image.open(photos / photo).convert("RGB")
        left, top, right, bottom = crop
        source = source.crop((int(left * source.width), int(top * source.height), int(right * source.width), int(bottom * source.height)))
        sheet.paste(fitted(source), (0, row * CELL[1]))
        sheet.paste(fitted(Image.open(renders / f"match_{render}/f0.png").convert("RGB")), (CELL[0], row * CELL[1]))
    sheet.save(output / name, quality=90)
