import os
import sys

from pathlib import Path

import bpy
import numpy as np

TEXTURE_SIZE = 4096
CAGE_METRES = 0.00006
DETAIL_DEPTH_METRES = 0.0012
EDGE_RADIUS_METRES = float(os.environ.get("EDGE_RADIUS_MM", "0.3")) / 1000
AO_REACH_METRES = 0.012
PADDING_PX = 8
UNCOVERED = (-1.0, -1.0, -1.0, 1.0)
SAMPLES = {"NORMAL": 16, "AO": 48}


def shifted(values: np.ndarray, rows: int, columns: int) -> np.ndarray:
    return np.roll(values, (rows, columns), axis=(0, 1))


NEIGHBOURS = ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))


def spread(pixels: np.ndarray, known: np.ndarray, rounds: int):
    for _ in range(rounds):
        total = np.zeros_like(pixels)
        count = np.zeros(known.shape, np.float32)
        for rows, columns in NEIGHBOURS:
            near = shifted(known, rows, columns)
            total += shifted(pixels, rows, columns) * near[..., None]
            count += near
        fresh = ~known & (count > 0)
        pixels[fresh] = total[fresh] / count[fresh][:, None]
        known = known | fresh
    return pixels, known


def pad(image, background) -> None:
    raw = np.empty(TEXTURE_SIZE * TEXTURE_SIZE * 4, np.float32)
    image.pixels.foreach_get(raw)
    baked = raw.reshape(TEXTURE_SIZE, TEXTURE_SIZE, 4)
    covered = baked[..., :3].max(axis=2) >= 0
    padded, known = spread(np.where(covered[..., None], baked[..., :3], 0), covered, PADDING_PX)
    baked[..., :3] = np.where(known[..., None], padded, np.array(background, np.float32))
    baked[..., 3] = 1
    image.pixels.foreach_set(baked.ravel())
    image.update()


def enable_gpu() -> None:
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = device.type == "METAL"
    bpy.context.scene.cycles.device = "GPU"


def rounded_edge_material(image=None):
    material = bpy.data.materials.new("rounded_edges")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bevel = nodes.new("ShaderNodeBevel")
    bevel.samples = 16
    bevel.inputs["Radius"].default_value = EDGE_RADIUS_METRES
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    material.node_tree.links.new(bevel.outputs["Normal"], surface.inputs["Normal"])
    if image:
        target = nodes.new("ShaderNodeTexImage")
        target.image = image
        nodes.active = target
    return material


def assign(item, material) -> None:
    item.data.materials.clear()
    item.data.materials.append(material)


def bake(names, kind: str, label: str, target: Path) -> None:
    scene = bpy.context.scene
    image = bpy.data.images.new(f"{label}_{kind.lower()}", TEXTURE_SIZE, TEXTURE_SIZE, alpha=False, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.tile(np.array(UNCOVERED, np.float32), TEXTURE_SIZE * TEXTURE_SIZE))
    receiving, rounded = rounded_edge_material(image), rounded_edge_material()
    scene.cycles.samples = SAMPLES[kind]
    for name in names:
        low, detail = bpy.data.objects[f"{name}.lod0"], bpy.data.objects.get(f"{name}.detail")
        involved = [item for item in (low, detail) if item]
        for item in bpy.data.objects:
            item.hide_render = item not in involved
            item.select_set(item in involved)
        bpy.context.view_layer.objects.active = low
        assign(low, receiving)
        if detail:
            assign(detail, rounded)
        bpy.ops.object.bake(
            type=kind, use_selected_to_active=detail is not None, cage_extrusion=CAGE_METRES,
            max_ray_distance=DETAIL_DEPTH_METRES, margin=0, use_clear=False, normal_space="TANGENT",
        )
    pad(image, (0.5, 0.5, 1.0) if kind == "NORMAL" else (1.0, 1.0, 1.0))
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode = "PNG", "RGB" if kind == "NORMAL" else "BW"
    settings.color_depth = "16"
    scene.view_settings.view_transform = "Raw"
    image.save_render(str(target / f"{label}_{kind.lower()}.png"), scene=scene)
    print("BAKED", label, kind, flush=True)


def main(label: str, names, target: Path) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    enable_gpu()
    scene.world = bpy.data.worlds.new("bake")
    scene.world.light_settings.distance = AO_REACH_METRES
    target.mkdir(parents=True, exist_ok=True)
    for kind in SAMPLES:
        bake(names, kind, label, target)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    main(arguments[0], arguments[1].split(","), Path(arguments[2]))
