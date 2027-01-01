import sys

from pathlib import Path

import bpy
import bmesh
import numpy as np

from mathutils import Vector

WELD_MM = 0.012
CREASE_COSINE = 0.94
LARGEST_CRACK_SIDES = 8
METRES_PER_MM = 0.001


def load_part(path: Path):
    data = np.load(path)
    level = path.name.split(".")[1]
    mesh = bpy.data.meshes.new(path.stem)
    mesh.from_pydata(data["positions"].tolist(), [], data["triangles"].tolist())
    face_attribute = mesh.attributes.new("cad_face", "INT", "FACE")
    face_attribute.data.foreach_set("value", data["face_ids"])
    corner_normals = data["normals"][data["triangles"].ravel()]
    corner_attribute = mesh.attributes.new("cad_normal", "FLOAT_VECTOR", "CORNER")
    corner_attribute.data.foreach_set("vector", corner_normals.ravel())
    mesh["material_name"] = str(data["material"])
    return mesh, level


def smooth_fan(start, unvisited) -> list:
    fan = [start]
    unvisited.discard(start)
    frontier = [start]
    while frontier:
        loop = frontier.pop()
        for edge in (loop.edge, loop.link_loop_prev.edge):
            if not edge.smooth:
                continue
            for face in edge.link_faces:
                for candidate in face.loops:
                    if candidate in unvisited and candidate.vert == loop.vert:
                        unvisited.discard(candidate)
                        fan.append(candidate)
                        frontier.append(candidate)
    return fan


def weight_normals(editable, cad_normal) -> None:
    for vertex in editable.verts:
        unvisited = set(vertex.link_loops)
        while unvisited:
            fan = smooth_fan(next(iter(unvisited)), unvisited)
            total = sum((loop[cad_normal] * loop.face.calc_area() * loop.calc_angle() for loop in fan), Vector())
            if total.length > 0:
                normal = total.normalized()
                for loop in fan:
                    loop[cad_normal] = normal


def weld_and_mark(mesh) -> dict:
    editable = bmesh.new()
    editable.from_mesh(mesh)
    bmesh.ops.remove_doubles(editable, verts=editable.verts, dist=WELD_MM)
    bmesh.ops.dissolve_degenerate(editable, edges=editable.edges, dist=1e-4)
    open_edges = [edge for edge in editable.edges if len(edge.link_faces) == 1]
    bmesh.ops.holes_fill(editable, edges=open_edges, sides=LARGEST_CRACK_SIDES)
    bmesh.ops.triangulate(editable, faces=editable.faces)
    cad_face = editable.faces.layers.int["cad_face"]
    cad_normal = editable.loops.layers.float_vector["cad_normal"]
    for edge in editable.edges:
        if len(edge.link_faces) != 2:
            edge.smooth = False
            edge.seam = True
            continue
        first, second = edge.link_faces
        if first[cad_face] == second[cad_face]:
            continue
        agreement = min(
            next(loop[cad_normal] for loop in first.loops if loop.vert == vertex).dot(
                next(loop[cad_normal] for loop in second.loops if loop.vert == vertex)
            )
            for vertex in edge.verts
        )
        edge.smooth = agreement > CREASE_COSINE
    weight_normals(editable, cad_normal)
    report = {
        "triangles": len(editable.faces),
        "open": sum(len(edge.link_faces) == 1 for edge in editable.edges),
        "nonmanifold": sum(len(edge.link_faces) > 2 for edge in editable.edges),
        "sharp": sum(not edge.smooth for edge in editable.edges),
    }
    editable.to_mesh(mesh)
    editable.free()
    return report


def apply_cad_normals(mesh) -> None:
    values = np.empty(len(mesh.loops) * 3, np.float32)
    mesh.attributes["cad_normal"].data.foreach_get("vector", values)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), bool))
    mesh.normals_split_custom_set(values.reshape(-1, 3).tolist())


def main(source: Path, target: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    totals = {}
    for path in sorted(source.glob("*.npz")):
        mesh, level = load_part(path)
        report = weld_and_mark(mesh)
        apply_cad_normals(mesh)
        collection = bpy.data.collections.get(level) or bpy.data.collections.new(level)
        if level not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(collection)
        part = bpy.data.objects.new(path.stem, mesh)
        part.scale = (METRES_PER_MM,) * 3
        collection.objects.link(part)
        totals[level] = totals.get(level, 0) + report["triangles"]
        flag = "FAULT" if report["open"] or report["nonmanifold"] else "ok"
        print("MESH", flag, path.stem, report)
    print("MESH totals", totals)
    bpy.ops.wm.save_as_mainfile(filepath=str(target))


arguments = sys.argv[sys.argv.index("--") + 1 :]
main(Path(arguments[0]), Path(arguments[1]))
