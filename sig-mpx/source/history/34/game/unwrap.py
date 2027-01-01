import math
import sys

import bpy
import bmesh
import numpy as np

TEXTURE_SIZE = 4096
PADDING_PX = 8
CHART_CONE_DEGREES = (70, 40, 20)
MAX_DENSITY_DEVIATION = 0.12
TEXTURE_SETS = {
    "upper": ("upper_receiver", "handguard"),
    "lower": (
        "lower_receiver", "charging_handle", "stock_hinge", "stock_strut", "barrel", "jam_nut", "flash_hider",
        "dust_cover", "clamp_screw_front", "clamp_screw_rear", "trigger", "pivot_pin", "takedown_pin",
        "selector_axle", "selector_left", "selector_right", "bolt_catch", "bolt_release_right",
        "magazine_release_button", "magazine_release_lever",
    ),
    "furniture": ("pistol_grip", "magazine", "magazine_floorplate", "stock_body", "stock_latch", "buttpad"),
}


def select_set(names) -> list:
    bpy.ops.object.select_all(action="DESELECT")
    parts = [bpy.data.objects[f"{name}.lod0"] for name in names]
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    return parts


def grow_charts(editable, recuts) -> dict:
    chart_of = {}
    for seed in sorted(editable.faces, key=lambda face: -face.calc_area()):
        if seed in chart_of:
            continue
        chart_of[seed] = seed.index
        cone_cosine = math.cos(math.radians(CHART_CONE_DEGREES[recuts[seed.index]]))
        frontier = [seed]
        while frontier:
            face = frontier.pop()
            for edge in face.edges:
                if not edge.smooth or len(edge.link_faces) != 2:
                    continue
                neighbour = edge.link_faces[0] if edge.link_faces[1] is face else edge.link_faces[1]
                if neighbour in chart_of or recuts[neighbour.index] != recuts[seed.index]:
                    continue
                if neighbour.normal.dot(seed.normal) > cone_cosine:
                    chart_of[neighbour] = seed.index
                    frontier.append(neighbour)
    return chart_of


def mark_seams(parts, recuts, charts_by_part) -> int:
    charts = 0
    for part in parts:
        editable = bmesh.new()
        editable.from_mesh(part.data)
        editable.faces.ensure_lookup_table()
        chart_of = grow_charts(editable, recuts[part.name])
        charts_by_part[part.name] = np.array([chart_of[face] for face in editable.faces])
        charts += len(set(chart_of.values()))
        for edge in editable.edges:
            edge.seam = len(edge.link_faces) != 2 or chart_of[edge.link_faces[0]] != chart_of[edge.link_faces[1]]
        editable.to_mesh(part.data)
        editable.free()
    return charts


def face_densities(mesh) -> np.ndarray:
    loops = np.empty(len(mesh.loops) * 2)
    mesh.uv_layers.active.uv.foreach_get("vector", loops)
    uv = loops.reshape(-1, 3, 2)
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", points)
    corner = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", corner)
    solid = points.reshape(-1, 3)[corner.reshape(-1, 3)]
    world = np.linalg.norm(np.cross(solid[:, 1] - solid[:, 0], solid[:, 2] - solid[:, 0]), axis=1) / 2
    first, second = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    flat = np.abs(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]) / 2
    return np.where(world > 1e-3, np.sqrt(flat / np.maximum(world, 1e-12)), np.nan)


def flag_distorted_charts(part, charts: np.ndarray, recuts: np.ndarray) -> int:
    density = face_densities(part.data)
    flagged = 0
    for chart in np.unique(charts):
        members = charts == chart
        values = density[members]
        values = values[np.isfinite(values)]
        if len(values) == 0 or recuts[members].max() + 1 >= len(CHART_CONE_DEGREES):
            continue
        if np.ptp(values) > MAX_DENSITY_DEVIATION * np.median(values):
            recuts[members] += 1
            flagged += 1
    return flagged


def flatten() -> None:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="CONFORMAL", margin=0.0)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")


def unwrap(parts) -> None:
    for part in parts:
        if not part.data.uv_layers:
            part.data.uv_layers.new(name="UVMap")
    recuts = {part.name: np.zeros(len(part.data.polygons), int) for part in parts}
    for _ in CHART_CONE_DEGREES:
        charts_by_part = {}
        charts = mark_seams(parts, recuts, charts_by_part)
        flatten()
        flagged = sum(flag_distorted_charts(part, charts_by_part[part.name], recuts[part.name]) for part in parts)
        print("UV charts", charts, "distorted", flagged)
        if not flagged:
            break
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(
        rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION",
        margin=PADDING_PX / TEXTURE_SIZE, shape_method="CONCAVE",
    )
    bpy.ops.object.mode_set(mode="OBJECT")


def measure(label: str, parts) -> None:
    densities, areas, used = [], [], 0.0
    outside = 0
    for part in parts:
        mesh = part.data
        loops = np.empty(len(mesh.loops) * 2)
        mesh.uv_layers.active.uv.foreach_get("vector", loops)
        uv = loops.reshape(-1, 3, 2)
        outside += int(((uv < -1e-6) | (uv > 1 + 1e-6)).sum())
        points = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", points)
        corner = np.empty(len(mesh.loops), int)
        mesh.loops.foreach_get("vertex_index", corner)
        solid = points.reshape(-1, 3)[corner.reshape(-1, 3)]
        world = np.linalg.norm(np.cross(solid[:, 1] - solid[:, 0], solid[:, 2] - solid[:, 0]), axis=1) / 2
        first, second = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        flat = np.abs(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]) / 2
        valid = world > 1e-4
        densities.append(np.sqrt(flat[valid] / world[valid]) * TEXTURE_SIZE)
        areas.append(world[valid])
        used += flat.sum()
    density, area = np.concatenate(densities), np.concatenate(areas)
    order = np.argsort(density)
    share = np.cumsum(area[order]) / area.sum()
    low, middle, high = (density[order][np.searchsorted(share, level)] for level in (0.05, 0.5, 0.95))
    print(f"UV {label} area_cm2={area.sum() / 100:.0f} fill={used:.3f} px_per_mm p5={low:.2f} p50={middle:.2f} p95={high:.2f} outside={outside}")


if __name__ == "__main__":
    for label, names in TEXTURE_SETS.items():
        group = select_set(names)
        unwrap(group)
        measure(label, group)
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
