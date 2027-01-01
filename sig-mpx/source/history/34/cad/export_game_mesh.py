import json
import os

from functools import partial
from pathlib import Path

import numpy as np

from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.TopAbs import TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location

from ammunition import bullet, cartridge_case, magazine_round_poses
from assembly import EXTERIOR_PARTS
from lower_parts import grip_panel_outline
from lower_parts import magazine

LEVELS = {
    "high": (0.01, 0.06),
    "lod0": (0.02, 0.36),
}
FREEFORM_PARTS = {"pistol_grip", "magazine", "trigger", "buttpad", "selector_left", "selector_right"}
FREEFORM_LOD0 = (0.04, 0.5)
CARTRIDGE_LOD0 = (0.2, 0.75)
PANEL_SAMPLES = 160
NORMAL_MAPPED_DETAIL = {("magazine", "lod0"): partial(magazine, dimpled=False)}
WELDABLE_SLIVER_WIDTH_MM = 0.01
MAX_REFINEMENTS = 4


def sliver_width_mm(face) -> float:
    return 2 * face.area / sum(edge.length for edge in face.edges())


def face_buffers(face, vertex_offset: int):
    location = TopLoc_Location()
    triangulation = BRep_Tool.Triangulation_s(face.wrapped, location)
    if triangulation is None:
        return None
    BRepLib_ToolTriangulatedShape.ComputeNormals_s(face.wrapped, triangulation)
    transform = location.Transformation()
    is_reversed = face.wrapped.Orientation() == TopAbs_REVERSED
    positions, normals = [], []
    for index in range(1, triangulation.NbNodes() + 1):
        point = triangulation.Node(index).Transformed(transform)
        normal = triangulation.Normal(index).Transformed(transform)
        sign = -1.0 if is_reversed else 1.0
        positions.append((point.X(), point.Y(), point.Z()))
        normals.append((sign * normal.X(), sign * normal.Y(), sign * normal.Z()))
    triangles = []
    for index in range(1, triangulation.NbTriangles() + 1):
        a, b, c = triangulation.Triangle(index).Get()
        corners = (a, c, b) if is_reversed else (a, b, c)
        triangles.append([corner - 1 + vertex_offset for corner in corners])
    return positions, normals, triangles


def untriangulated_faces(part) -> list[int]:
    return [
        face_id
        for face_id, face in enumerate(part.faces())
        if BRep_Tool.Triangulation_s(face.wrapped, TopLoc_Location()) is None
        and sliver_width_mm(face) > WELDABLE_SLIVER_WIDTH_MM
    ]


def triangulate(part, linear_mm: float, angular_rad: float) -> None:
    for refinement in range(MAX_REFINEMENTS + 1):
        BRepTools.Clean_s(part.wrapped)
        BRepMesh_IncrementalMesh(part.wrapped, linear_mm / 2**refinement, False, angular_rad, True)
        missing = untriangulated_faces(part)
        if not missing:
            return
    raise ValueError(f"faces {missing} have no triangulation")


def part_buffers(part, linear_mm: float, angular_rad: float):
    triangulate(part, linear_mm, angular_rad)
    positions, normals, triangles, face_ids = [], [], [], []
    for face_id, face in enumerate(part.faces()):
        buffers = face_buffers(face, len(positions))
        if buffers is None:
            continue
        positions += buffers[0]
        normals += buffers[1]
        triangles += buffers[2]
        face_ids += [face_id] * len(buffers[2])
    return {
        "positions": np.array(positions, np.float64),
        "normals": np.array(normals, np.float32),
        "triangles": np.array(triangles, np.int32),
        "face_ids": np.array(face_ids, np.int32),
    }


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
out_dir.mkdir(parents=True, exist_ok=True)
requested = os.environ.get("PARTS", "").split()
requested_levels = os.environ.get("LEVELS", "").split()
if not requested or "cartridge" in requested:
    export_cartridges(out_dir / "cartridge")
if not requested or "pistol_grip" in requested:
    export_grip_panel(out_dir)
for name, builder, _color, material in EXTERIOR_PARTS:
    if requested and name not in requested:
        continue
    part = builder()
    counts = {}
    levels = LEVELS | ({"lod0": FREEFORM_LOD0} if name in FREEFORM_PARTS else {})
    if (name, "lod0") in NORMAL_MAPPED_DETAIL:
        levels["detail"] = levels["lod0"]
    for level, (linear_mm, angular_rad) in levels.items():
        if requested_levels and level not in requested_levels:
            continue
        source = NORMAL_MAPPED_DETAIL[name, level]() if (name, level) in NORMAL_MAPPED_DETAIL else part
        buffers = part_buffers(source, linear_mm, angular_rad)
        np.savez_compressed(out_dir / f"{name}.{level}.npz", material=material, **buffers)
        counts[level] = len(buffers["triangles"])
    print(name, material, len(part.faces()), *counts.values(), flush=True)
