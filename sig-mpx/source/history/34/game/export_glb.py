import json
import math
import struct
import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bpy
import numpy as np

from mathutils import Matrix

import decals
import unwrap

MAGAZINE_WALL_MM = 1.8
WALL_CROSSINGS = 2
SMOKE_TINT = (0.30, 0.285, 0.265)
BRASS = ((0.78, 0.59, 0.31), 0.32)
COPPER = ((0.76, 0.50, 0.38), 0.30)


def surface(label: str, maps: Path):
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")

    def texture(kind: str, colour: bool):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(maps / f"{label}_{kind}.png"))
        node.image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        return node

    links.new(texture("albedo", True).outputs["Color"], shader.inputs["Base Color"])
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(texture("orm", False).outputs["Color"], split.inputs["Color"])
    links.new(split.outputs["Green"], shader.inputs["Roughness"])
    links.new(split.outputs["Blue"], shader.inputs["Metallic"])
    tangent = nodes.new("ShaderNodeNormalMap")
    links.new(texture("normal", False).outputs["Color"], tangent.inputs["Color"])
    links.new(tangent.outputs["Normal"], shader.inputs["Normal"])
    return material


def plain_metal(label: str, finish):
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*finish[0], 1.0)
    shader.inputs["Metallic"].default_value = 1.0
    shader.inputs["Roughness"].default_value = finish[1]
    return material


def lathed(label: str, source: Path, material):
    data = np.load(source)
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata((data["positions"] * 0.001).tolist(), [], data["triangles"].tolist())
    mesh.normals_split_custom_set_from_vertices(data["normals"].tolist())
    mesh.materials.append(material)
    return mesh


def cartridges(folder: Path) -> list:
    meshes = (
        ("case", lathed("cartridge_case", folder / "cartridge_case.npz", plain_metal("brass", BRASS))),
        ("bullet", lathed("cartridge_bullet", folder / "cartridge_bullet.npz", plain_metal("copper", COPPER))),
    )
    items = []
    for index, (x, y, z, pitch) in enumerate(json.loads((folder / "magazine_rounds.json").read_text())):
        pose = Matrix.Translation((x * 0.001, y * 0.001, z * 0.001)) @ Matrix.Rotation(math.radians(-pitch), 4, "Y") @ Matrix.Rotation(math.radians(-90), 4, "Z")
        for kind, mesh in meshes:
            item = bpy.data.objects.new(f"round_{index + 1:02d}_{kind}", mesh)
            item.matrix_world = pose
            bpy.context.collection.objects.link(item)
            items.append(item)
    return items


def finish_materials(path: Path) -> None:
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20 : 20 + length])
    for material in document["materials"]:
        if "metallicRoughnessTexture" in material["pbrMetallicRoughness"]:
            material["occlusionTexture"] = dict(material["pbrMetallicRoughness"]["metallicRoughnessTexture"])
        material["doubleSided"] = False
        if material["name"] == "decals":
            material["alphaMode"] = "BLEND"
        if material["name"] == "magazine":
            material["extensions"] = {
                "KHR_materials_transmission": {"transmissionFactor": 0.97}, "KHR_materials_ior": {"ior": 1.5},
                "KHR_materials_volume": {
                    "thicknessFactor": WALL_CROSSINGS * MAGAZINE_WALL_MM, "attenuationDistance": MAGAZINE_WALL_MM * 0.001, "attenuationColor": SMOKE_TINT,
                },
            }
    document["extensionsUsed"] = sorted({name for material in document["materials"] for name in material.get("extensions", {})})
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    rest = data[20 + length :]
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20 + len(encoded) + len(rest), len(encoded), b"JSON") + encoded + rest)


def main(maps: Path, cartridge_folder: Path, decal_set: str, target: Path) -> None:
    patches = decals.build(maps / "decals.csv")
    bpy.ops.object.select_all(action="DESELECT")
    for label, names in unwrap.TEXTURE_SETS.items():
        material = surface(label, maps)
        if "magazine" in names:
            smoked = material.copy()
            smoked.name = "magazine"
        for name in names:
            part = bpy.data.objects[f"{name}.lod0"]
            part.name = name
            part.data.materials.clear()
            part.data.materials.append(smoked if name == "magazine" else material)
            part.select_set(True)
    marking = surface(f"decals_{decal_set}", maps)
    marking.name = "decals"
    shader = next(node for node in marking.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    albedo = shader.inputs["Base Color"].links[0].from_node
    marking.node_tree.links.new(albedo.outputs["Alpha"], shader.inputs["Alpha"])
    for item in patches:
        item.data.materials.append(marking)
    for item in patches + cartridges(cartridge_folder):
        item.select_set(True)
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(target), export_format="GLB", use_selection=True, export_yup=True,
        export_tangents=False, export_attributes=False, export_animations=False, export_extras=False,
    )
    finish_materials(target)
    print("GLB", target.name, target.stat().st_size)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    main(Path(arguments[0]), Path(arguments[1]), arguments[2], Path(arguments[3]))
