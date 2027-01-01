import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bpy
import numpy as np

import bake as baking

EDGE_REACH_METRES = 0.0007
MATERIAL_CODES = {
    "anodized_aluminium": 0.2, "matte_polymer": 0.4, "smoked_polymer": 0.5, "nitrided_steel": 0.6, "parkerized_steel": 0.8, "rubber": 1.0,
}
POSITION_ORIGIN = (-0.30, -0.05, -0.25)
POSITION_EXTENT = 0.75


def emitting_material(image, kind: str, code: float):
    material = bpy.data.materials.new(kind)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output, emission = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    if kind == "position":
        geometry, scale = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY_ADD"
        scale.inputs[1].default_value = (1 / POSITION_EXTENT,) * 3
        scale.inputs[2].default_value = tuple(-value / POSITION_EXTENT for value in POSITION_ORIGIN)
        links.new(geometry.outputs["Position"], scale.inputs[0])
        links.new(scale.outputs["Vector"], emission.inputs["Color"])
    else:
        occlusion, invert = nodes.new("ShaderNodeAmbientOcclusion"), nodes.new("ShaderNodeMath")
        occlusion.inside, occlusion.only_local, occlusion.samples = True, True, 16
        occlusion.inputs["Distance"].default_value = EDGE_REACH_METRES
        invert.operation = "SUBTRACT"
        invert.inputs[0].default_value = 1.0
        links.new(occlusion.outputs["AO"], invert.inputs[1])
        combine, facing, split = (nodes.new(f"ShaderNode{name}") for name in ("CombineColor", "NewGeometry", "SeparateXYZ"))
        links.new(invert.outputs["Value"], combine.inputs["Red"])
        combine.inputs["Green"].default_value = code
        lift = nodes.new("ShaderNodeMath")
        lift.operation = "MULTIPLY_ADD"
        lift.inputs[1].default_value = lift.inputs[2].default_value = 0.5
        links.new(facing.outputs["Normal"], split.inputs["Vector"])
        links.new(split.outputs["Z"], lift.inputs[0])
        links.new(lift.outputs["Value"], combine.inputs["Blue"])
        links.new(combine.outputs["Color"], emission.inputs["Color"])
    target = nodes.new("ShaderNodeTexImage")
    target.image = image
    nodes.active = target
    return material


def bake_mask(names, kind: str, label: str, target: Path, samples: int) -> None:
    size = baking.TEXTURE_SIZE
    scene = bpy.context.scene
    scene.cycles.samples = samples
    image = bpy.data.images.new(kind, size, size, alpha=False, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.tile(np.array(baking.UNCOVERED, np.float32), size * size))
    bpy.ops.object.select_all(action="DESELECT")
    for item in bpy.data.objects:
        item.hide_render = item.name.removesuffix(".lod0") not in names or not item.name.endswith(".lod0")
    for name in names:
        item = bpy.data.objects[f"{name}.lod0"]
        baking.assign(item, emitting_material(image, kind, MATERIAL_CODES[item.data["material_name"]]))
        item.select_set(True)
        bpy.context.view_layer.objects.active = item
    bpy.ops.object.bake(type="EMIT", margin=0, use_clear=False)
    baking.pad(image, (0.0, 0.0, 0.0))
    values = np.empty(size * size * 4, np.float32)
    image.pixels.foreach_get(values)
    picture = np.flipud(values.reshape(size, size, 4)[..., :3])
    (np.clip(picture, 0, 1) * 65535 + 0.5).astype("<u2").tofile(target / f"{label}_{kind}.u16")
    print("MASK", label, kind, picture.reshape(-1, 3).min(0), picture.reshape(-1, 3).max(0), flush=True)


arguments = sys.argv[sys.argv.index("--") + 1 :]
bpy.context.scene.render.engine = "CYCLES"
baking.enable_gpu()
for kind, samples in (("position", 1), ("masks", 24)):
    bake_mask(arguments[1].split(","), kind, arguments[0], Path(arguments[2]), samples)
