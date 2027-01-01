import csv

from pathlib import Path

import bpy
import numpy as np

from mathutils import Vector

LIFT_MM = 0.04
LARGEST_STEP_MM = 0.8
SHALLOW_GROOVE_MM = 0.5
CELL_MM = 1.5
RAY_START_MM = 60.0
LEFT, RIGHT = 1, -1
PLACEMENTS = (
    ("roundel", "lower_receiver", LEFT, (157.9, -59.4), 1.18),
    ("maker", "lower_receiver", LEFT, (92.0, -33.2), 0.76),
    ("serial", "lower_receiver", LEFT, (95.0, -44.4), 0.8),
    ("model", "lower_receiver", LEFT, (139.0, -77.5), 0.9),
    ("safe", "lower_receiver", LEFT, (66.0, -40.0), 1.0),
    ("semi", "lower_receiver", LEFT, (53.0, -23.5), 1.0),
    ("safe", "lower_receiver", RIGHT, (66.0, -40.0), 1.0),
    ("semi", "lower_receiver", RIGHT, (53.0, -23.5), 1.0),
    ("logo", "upper_receiver", LEFT, (158.0, 2.0), 0.9),
    ("stock", "stock_body", LEFT, (-223.5, -87.1), 1.0),
    ("stock", "stock_body", RIGHT, (-223.5, -87.1), 1.0),
)


def read_cells(path: Path) -> dict:
    with path.open() as source:
        return {row[0]: tuple(float(value) for value in row[1:]) for row in csv.reader(source)}


def patch(label: str, part, side: int, center, scale: float, cell):
    u0, v0, u1, v1, width, height = cell
    width, height = width * scale, height * scale
    columns, rows = max(2, round(width / CELL_MM)), max(2, round(height / CELL_MM))
    inverse = part.matrix_world.inverted()
    unit = part.matrix_world.to_scale().x
    points, normals, texture = [], [], []
    for row in range(rows + 1):
        for column in range(columns + 1):
            across, down = column / columns, row / rows
            x = center[0] - side * (across - 0.5) * width
            z = center[1] - (down - 0.5) * height
            origin = inverse @ (Vector((x, side * RAY_START_MM, z)) * 0.001)
            hit, location, normal, _ = part.ray_cast(origin, inverse.to_3x3() @ Vector((0, -side, 0)))
            if not hit:
                raise ValueError(f"{label}: no surface at x={x:.1f} z={z:.1f}")
            points.append((location + normal * LIFT_MM * 0.001 / unit)[:])
            normals.append(normal[:])
            texture.append((u0 + (u1 - u0) * across, 1 - (v0 + (v1 - v0) * down)))
    depth = np.array(points)[:, 1] * unit * 1000
    step = float(np.ptp(depth))
    if step < SHALLOW_GROOVE_MM:
        outermost = side * max(abs(np.array(points)[:, 1]))
        points = [(x, outermost, z) for x, _, z in points]
        normals = [(0.0, float(side), 0.0)] * len(points)
    print("DECAL", label, part.name, "left" if side == LEFT else "right", f"depth step {step:.2f} mm", "UNEVEN" if step > LARGEST_STEP_MM else "")
    faces = []
    for row in range(rows):
        for column in range(columns):
            a = row * (columns + 1) + column
            quad = (a, a + columns + 1, a + columns + 2, a + 1)
            faces += [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(points, [], faces)
    mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        mesh.uv_layers[0].data[loop.index].uv = texture[loop.vertex_index]
    mesh.normals_split_custom_set_from_vertices(normals)
    item = bpy.data.objects.new(label, mesh)
    item.matrix_world = part.matrix_world.copy()
    bpy.context.collection.objects.link(item)
    return item


def build(layout: Path) -> list:
    cells = read_cells(layout)
    return [
        patch(f"decal_{name}_{'left' if side == LEFT else 'right'}", bpy.data.objects[f"{part}.lod0"], side, center, scale, cells[name])
        for name, part, side, center, scale in PLACEMENTS
    ]
