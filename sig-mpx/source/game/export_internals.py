"""Run with Blender: export_internals.py -- <npz folder> <texture folder> <target glb>"""

import math
import sys

from pathlib import Path

import bmesh
import bpy
import numpy as np

SIZE = 2048
WELD_MM = 0.01
SHARP_DEGREES = 32
FINISHES = {
    "nitrided": ((0.020, 0.020, 0.022), 0.85, 0.40, (0.34, 0.33, 0.32)),
    "phosphate": ((0.042, 0.042, 0.044), 0.70, 0.55, (0.36, 0.35, 0.34)),
    "polished_steel": ((0.44, 0.43, 0.42), 1.0, 0.27, (0.60, 0.59, 0.57)),
    "spring_steel": ((0.30, 0.25, 0.19), 1.0, 0.34, (0.42, 0.38, 0.32)),
    "red_polymer": ((0.42, 0.035, 0.014), 0.0, 0.48, (0.50, 0.08, 0.04)),
    "smoked": ((0.030, 0.029, 0.027), 0.0, 0.30, (0.06, 0.058, 0.054)),
}


def load(path: Path):
    data = np.load(path)
    mesh = bpy.data.meshes.new(path.stem)
    mesh.from_pydata(data["positions"].tolist(), [], data["triangles"].tolist())
    editable = bmesh.new()
    editable.from_mesh(mesh)
    bmesh.ops.remove_doubles(editable, verts=editable.verts, dist=WELD_MM)
    bmesh.ops.recalc_face_normals(editable, faces=editable.faces)
    for edge in editable.edges:
        edge.smooth = len(edge.link_faces) == 2 and edge.calc_face_angle() < math.radians(SHARP_DEGREES)
        edge.seam = not edge.smooth
    for face in editable.faces:
        face.smooth = True
    editable.to_mesh(mesh)
    item = bpy.data.objects.new(path.stem.split(".")[0], mesh)
    item.modifiers.new("weighted", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.context.scene.collection.objects.link(item)
    item["finish"] = str(data["material"])
    return item


def bake_material(finish: str, image):
    colour, metal, rough, worn = FINISHES[finish]
    material = bpy.data.materials.new(finish)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    add, link = tree.nodes.new, tree.links.new
    bevel, geometry = add("ShaderNodeBevel"), add("ShaderNodeNewGeometry")
    bevel.samples, bevel.inputs["Radius"].default_value = 8, 0.35
    facing = add("ShaderNodeVectorMath")
    facing.operation = "DOT_PRODUCT"
    link(bevel.outputs["Normal"], facing.inputs[0])
    link(geometry.outputs["Normal"], facing.inputs[1])
    coordinates, noise = add("ShaderNodeTexCoord"), add("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.45, 6.0
    link(coordinates.outputs["Object"], noise.inputs["Vector"])
    edge = add("ShaderNodeMapRange")
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.985, 0.90
    link(facing.outputs["Value"], edge.inputs["Value"])
    broken = add("ShaderNodeMapRange")
    broken.inputs["From Min"].default_value, broken.inputs["From Max"].default_value = 0.40, 0.62
    link(noise.outputs["Fac"], broken.inputs["Value"])
    wear = add("ShaderNodeMath")
    wear.operation = "MULTIPLY"
    link(edge.outputs["Result"], wear.inputs[0])
    link(broken.outputs["Result"], wear.inputs[1])
    tint = add("ShaderNodeMix")
    tint.data_type = "RGBA"
    tint.inputs[6].default_value, tint.inputs[7].default_value = (*colour, 1), (*worn, 1)
    link(wear.outputs[0], tint.inputs[0])
    occlusion = add("ShaderNodeAmbientOcclusion")
    occlusion.samples, occlusion.only_local, occlusion.inputs["Distance"].default_value = 16, True, 8.0
    roughness = add("ShaderNodeMapRange")
    roughness.inputs["To Min"].default_value, roughness.inputs["To Max"].default_value = rough - 0.10, rough + 0.12
    link(noise.outputs["Fac"], roughness.inputs["Value"])
    packed = add("ShaderNodeCombineColor")
    link(occlusion.outputs["AO"], packed.inputs[0])
    link(roughness.outputs["Result"], packed.inputs[1])
    packed.inputs[2].default_value = metal
    emission, output, target = add("ShaderNodeEmission"), add("ShaderNodeOutputMaterial"), add("ShaderNodeTexImage")
    link(emission.outputs[0], output.inputs["Surface"])
    target.image, tree.nodes.active = image, target
    return material, {"albedo": lambda: link(tint.outputs[2], emission.inputs["Color"]), "orm": lambda: link(packed.outputs[0], emission.inputs["Color"])}, target


def main(source: Path, textures: Path, target: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    items = [load(path) for path in sorted(source.glob("*.npz"))]
    for item in items:
        item.select_set(True)
    bpy.context.view_layer.objects.active = items[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0015, area_weight=0.2)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=0.0015)
    bpy.ops.object.mode_set(mode="OBJECT")
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.render.bake.margin = 24, 8
    images = {kind: bpy.data.images.new(kind, SIZE, SIZE) for kind in ("albedo", "orm")}
    images["orm"].colorspace_settings.name = "Non-Color"
    finishes = {item["finish"]: bake_material(item["finish"], images["albedo"]) for item in items}
    for item in items:
        item.data.materials.append(finishes[item["finish"]][0])
    textures.mkdir(parents=True, exist_ok=True)
    for kind, image in images.items():
        for _, connect, node in finishes.values():
            connect[kind]()
            node.image = image
        bpy.ops.object.bake(type="EMIT")
        image.filepath_raw, image.file_format = str(textures / f"internals_{kind}.png"), "PNG"
        image.save()
    exported = bpy.data.materials.new("internals")
    for item in items:
        item.data.materials.clear()
        item.data.materials.append(exported)
    bpy.ops.export_scene.gltf(
        filepath=str(target), export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
        export_tangents=False, export_attributes=False, export_animations=False, export_extras=False,
    )
    print("GLB", target.name, target.stat().st_size, sum(len(item.data.polygons) for item in items), "triangles")


arguments = sys.argv[sys.argv.index("--") + 1 :]
main(Path(arguments[0]), Path(arguments[1]), Path(arguments[2]))
