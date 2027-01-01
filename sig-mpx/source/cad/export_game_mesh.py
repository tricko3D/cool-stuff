import json
import os

from functools import partial
from pathlib import Path

import numpy as np

from ammunition import bullet, cartridge_case, magazine_round_poses
from assembly import EXTERIOR_PARTS
from internal_parts import INTERNAL_PARTS
from lower_parts import grip_panel_outline
from lower_parts import magazine
from tessellation import part_buffers

LEVELS = {
    "high": (0.01, 0.06),
    "lod0": (0.02, 0.36),
}
INTERNAL_LEVELS = {"lod0": (0.04, 0.35)}
FREEFORM_PARTS = {"pistol_grip", "magazine", "trigger", "buttpad", "selector_left", "selector_right"}
FREEFORM_LOD0 = (0.04, 0.5)
CARTRIDGE_LOD0 = (0.2, 0.75)
PANEL_SAMPLES = 160
NORMAL_MAPPED_DETAIL = {("magazine", "lod0"): partial(magazine, dimpled=False)}


def export_cartridges(folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    for name, builder in (("cartridge_case", cartridge_case), ("cartridge_bullet", bullet)):
        buffers = part_buffers(builder(), *CARTRIDGE_LOD0)
        np.savez_compressed(folder / f"{name}.npz", **buffers)
        print(name, len(buffers["triangles"]))
    (folder / "magazine_rounds.json").write_text(json.dumps(magazine_round_poses()))


def export_grip_panel(folder: Path) -> None:
    wire = grip_panel_outline().faces()[0].outer_wire()
    points = [wire.position_at(step / PANEL_SAMPLES) for step in range(PANEL_SAMPLES)]
    (folder / "grip_panel.json").write_text(json.dumps([(point.X, point.Y) for point in points]))


out_dir = Path("outputs/game").resolve()
(out_dir / "internals").mkdir(parents=True, exist_ok=True)
requested = os.environ.get("PARTS", "").split()
requested_levels = os.environ.get("LEVELS", "").split()
if not requested or "cartridge" in requested:
    export_cartridges(out_dir / "cartridge")
if not requested or "pistol_grip" in requested:
    export_grip_panel(out_dir)
VISIBLE_PARTS = [(name, builder, material) for name, builder, _color, material in EXTERIOR_PARTS] + list(INTERNAL_PARTS)
INTERNAL_NAMES = {name for name, _builder, _material in INTERNAL_PARTS}
for name, builder, material in VISIBLE_PARTS:
    if requested and name not in requested:
        continue
    part = builder()
    counts = {}
    levels = INTERNAL_LEVELS if name in INTERNAL_NAMES else LEVELS | ({"lod0": FREEFORM_LOD0} if name in FREEFORM_PARTS else {})
    if (name, "lod0") in NORMAL_MAPPED_DETAIL:
        levels["detail"] = levels["lod0"]
    for level, (linear_mm, angular_rad) in levels.items():
        if requested_levels and level not in requested_levels:
            continue
        source = NORMAL_MAPPED_DETAIL[name, level]() if (name, level) in NORMAL_MAPPED_DETAIL else part
        buffers = part_buffers(source, linear_mm, angular_rad)
        folder = out_dir / "internals" if name in INTERNAL_NAMES else out_dir
        np.savez_compressed(folder / f"{name}.{level}.npz", material=material, **buffers)
        counts[level] = len(buffers["triangles"])
    print(name, material, len(part.faces()), *counts.values(), flush=True)
