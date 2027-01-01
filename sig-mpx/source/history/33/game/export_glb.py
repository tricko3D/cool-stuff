import json
import struct
import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bpy

import unwrap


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


def bind_occlusion(path: Path) -> None:
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20 : 20 + length])
    for material in document["materials"]:
        material["occlusionTexture"] = dict(material["pbrMetallicRoughness"]["metallicRoughnessTexture"])
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    rest = data[20 + length :]
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20 + len(encoded) + len(rest), len(encoded), b"JSON") + encoded + rest)


def main(maps: Path, target: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for label, names in unwrap.TEXTURE_SETS.items():
        material = surface(label, maps)
        for name in names:
            part = bpy.data.objects[f"{name}.lod0"]
            part.name = name
            part.data.materials.clear()
            part.data.materials.append(material)
            part.select_set(True)
    target.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(target), export_format="GLB", use_selection=True, export_yup=True,
        export_tangents=False, export_attributes=False, export_animations=False, export_extras=False,
    )
    bind_occlusion(target)
    print("GLB", target.name, target.stat().st_size)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    main(Path(arguments[0]), Path(arguments[1]))
