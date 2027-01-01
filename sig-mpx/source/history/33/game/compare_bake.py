import math
import sys

from pathlib import Path

import bpy

from mathutils import Vector

VIEWS = {
    "grip": ((0.02, 0.0, -0.095), 0.12, 28),
    "magazine": ((0.175, 0.0, -0.13), 0.12, 28),
    "controls": ((0.115, 0.0, -0.03), 0.11, 20),
}
TEXTURE_SETS = {
    "upper": ("upper_receiver", "handguard"),
    "furniture": ("pistol_grip", "magazine", "stock_body", "stock_latch", "buttpad"),
}


def material(name: str, maps: Path | None):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes, links = result.node_tree.nodes, result.node_tree.links
    surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    surface.inputs["Base Color"].default_value = (0.12, 0.12, 0.125, 1)
    surface.inputs["Roughness"].default_value = 0.38
    if maps:
        picture = nodes.new("ShaderNodeTexImage")
        picture.image = bpy.data.images.load(str(maps))
        picture.image.colorspace_settings.name = "Non-Color"
        tangent = nodes.new("ShaderNodeNormalMap")
        links.new(picture.outputs["Color"], tangent.inputs["Color"])
        links.new(tangent.outputs["Normal"], surface.inputs["Normal"])
        occlusion = nodes.new("ShaderNodeTexImage")
        occlusion.image = bpy.data.images.load(str(maps).replace("_normal", "_ao"))
        occlusion.image.colorspace_settings.name = "Non-Color"
        shade = nodes.new("ShaderNodeMix")
        shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
        shade.inputs["Factor"].default_value = 1
        shade.inputs[6].default_value = surface.inputs["Base Color"].default_value
        links.new(occlusion.outputs["Color"], shade.inputs[7])
        links.new(shade.outputs[2], surface.inputs["Base Color"])
    return result


def set_of(name: str) -> str:
    return next((label for label, names in TEXTURE_SETS.items() if name in names), "lower")


def main(bakes: Path, target: Path) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 48, True
    scene.render.resolution_x, scene.render.resolution_y = 960, 720
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    scene.cycles.device = "GPU"
    scene.world = bpy.data.worlds.new("studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.36, 0.38, 1)
    for position, power, size in (((0.1, 0.5, 0.45), 9, 0.25), ((-0.35, 0.35, 0.1), 4, 0.1), ((0.5, 0.3, -0.1), 3, 0.1)):
        light = bpy.data.objects.new("light", bpy.data.lights.new("light", "AREA"))
        light.data.energy, light.data.size = power, size
        light.location = position
        light.rotation_euler = (Vector((0.08, 0, -0.06)) - light.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)
    finished = {label: material(label, bakes / f"{label}_normal.png") for label in ("upper", "lower", "furniture")}
    plain = material("plain", None)
    for item in bpy.data.objects:
        if item.type == "MESH":
            name, level = item.name.split(".")
            item.data.materials.clear()
            item.data.materials.append(finished[set_of(name)] if level == "lod0" else plain)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.type = "ORTHO"
    scene.collection.objects.link(camera)
    scene.camera = camera
    for view, (aim, width, yaw) in VIEWS.items():
        angle = math.radians(yaw)
        camera.location = Vector(aim) + Vector((math.sin(angle), math.cos(angle), 0.25)) * 0.5
        camera.rotation_euler = (Vector(aim) - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = width
        for level in ("high", "lod0"):
            for item in bpy.data.objects:
                if item.type == "MESH":
                    item.hide_render = not item.name.endswith(level)
            scene.render.filepath = str(target / f"{view}_{level}.png")
            bpy.ops.render.render(write_still=True)


arguments = sys.argv[sys.argv.index("--") + 1 :]
main(Path(arguments[0]), Path(arguments[1]))
