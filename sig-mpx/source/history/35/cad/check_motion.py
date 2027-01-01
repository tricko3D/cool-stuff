"""Run with Blender: blender --background --factory-startup --python check_motion.py -- <shard> <shards>"""

import json
import sys

from itertools import combinations
from pathlib import Path

import bmesh
import bpy
import numpy as np

from mathutils import Matrix, Vector

FOLDER = Path(__file__).parent / "outputs" / "sweep"
OVERLAP_LIMIT_MM3 = 0.5
CONTACT_DEPTH_MM = 0.06
WELD_DISTANCE_MM = 0.0005

shard, shards = map(int, sys.argv[sys.argv.index("--") + 1 :])
description = json.loads((FOLDER / "sweep.json").read_text())
intended = {frozenset(pair) for pair in description["intended_contact"]}
objects, corners = {}, {}
for path in sorted(FOLDER.glob("*.npz")):
    data = np.load(path)
    mesh = bpy.data.meshes.new(path.stem)
    mesh.from_pydata(data["positions"].tolist(), [], data["triangles"].tolist())
    cleaned = bmesh.new()
    cleaned.from_mesh(mesh)
    bmesh.ops.remove_doubles(cleaned, verts=cleaned.verts, dist=WELD_DISTANCE_MM)
    open_edges = sum(not edge.is_manifold for edge in cleaned.edges)
    cleaned.to_mesh(mesh)
    if open_edges and shard == 0:
        print("OPEN", path.stem, open_edges)
    objects[path.stem] = bpy.data.objects.new(path.stem, mesh)
    bpy.context.scene.collection.objects.link(objects[path.stem])
    corners[path.stem] = [Vector(corner) for corner in objects[path.stem].bound_box]
    modifier = objects[path.stem].modifiers.new("overlap", "BOOLEAN")
    modifier.operation, modifier.solver, modifier.show_viewport = "INTERSECT", "MANIFOLD", False


def placement(pose: dict, name: str) -> Matrix:
    return Matrix([*pose[name], (0, 0, 0, 1)]) if name in pose else Matrix.Identity(4)


def extent(name: str, transform: Matrix):
    points = [transform @ corner for corner in corners[name]]
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


def overlap(first: str, second: str, relative: Matrix):
    base, other = objects[first], objects[second]
    base.matrix_world, other.matrix_world = Matrix.Identity(4), relative
    modifier = base.modifiers["overlap"]
    modifier.object, modifier.show_viewport = other, True
    graph = bpy.context.evaluated_depsgraph_get()
    graph.update()
    result = bmesh.new()
    result.from_object(base, graph)
    modifier.show_viewport = False
    if not result.verts:
        return 0.0, 0.0, None
    volume = abs(result.calc_volume())
    points = np.array([vertex.co for vertex in result.verts])
    result.free()
    low, high = points.min(0), points.max(0)
    return volume, float((high - low).min()), [round(float(value), 1) for value in (*low, *high)]


pairs = {}
for label, pose in description["poses"].items():
    transforms = {name: placement(pose, name) for name in objects}
    extents = {name: extent(name, transforms[name]) for name in objects}
    for first, second in combinations(objects, 2):
        (low_a, high_a), (low_b, high_b) = extents[first], extents[second]
        if frozenset((first, second)) in intended or not all(low_a[k] < high_b[k] and low_b[k] < high_a[k] for k in range(3)):
            continue
        relative = transforms[first].inverted() @ transforms[second]
        key = (first, second, tuple(round(value, 3) for row in relative for value in row))
        pairs.setdefault(key, (relative, []))[1].append(label)

for index, ((first, second, _), (relative, labels)) in enumerate(sorted(pairs.items(), key=lambda item: item[0])):
    if index % shards != shard:
        continue
    volume, depth, box = overlap(first, second, relative)
    if volume > OVERLAP_LIMIT_MM3 and depth > CONTACT_DEPTH_MM:
        print("OVERLAP", first, second, round(volume, 1), "depth", round(depth, 2), box, labels[:4], len(labels))
print("CHECKED", sum(index % shards == shard for index in range(len(pairs))), "pairs in", len(description["poses"]), "poses")
