import json
import struct
import subprocess
import sys

from pathlib import Path

import numpy as np

FORMATS = {
    "decal": ("R8G8B8A8_SRGB", "srgb", []),
    "albedo": ("R8G8B8_SRGB", "srgb", []),
    "orm": ("R8G8B8_UNORM", "linear", []),
    "normal": ("R8G8B8_UNORM", "linear", ["--normalize"]),
}
TEXTURE_SETS = {"upper": "upper", "lower": "lower", "furniture": "furniture", "magazine": "furniture", "decals": "decals_sig"}
DISTANT_MAGAZINE = {"name": "magazine", "pbrMetallicRoughness": {"baseColorFactor": [0.03, 0.029, 0.027, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.35}}
FLOAT, UNSIGNED = 5126, 5125
VERTEX_BUFFER, INDEX_BUFFER = 34962, 34963


def read_glb(path: Path):
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20 : 20 + length]), data[28 + length :]


def accessor(document, binary, index: int) -> np.ndarray:
    item = document["accessors"][index]
    view = document["bufferViews"][item["bufferView"]]
    kind = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[item["componentType"]]
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[item["type"]]
    start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
    return np.frombuffer(binary, kind, item["count"] * width, start).reshape(-1, width)


def source_parts(document, binary):
    for node in document["nodes"]:
        if "mesh" in node:
            primitive = document["meshes"][node["mesh"]]["primitives"][0]
            streams = [accessor(document, binary, primitive["attributes"][name]) for name in ("POSITION", "NORMAL", "TEXCOORD_0") if name in primitive["attributes"]]
            yield node, primitive["material"], streams, accessor(document, binary, primitive["indices"])


def gather_rounds(parts):
    solid, rounds = [], {}
    for node, material, streams, indices in parts:
        if not node["name"].startswith("round_"):
            solid.append((node, material, streams, indices))
            continue
        kind = node["name"].rsplit("_", 1)[1]
        placed = rounds.setdefault(kind, ({"name": f"rounds_{kind}", "poses": []}, material, streams, indices))
        placed[0]["poses"].append((node.get("translation", [0, 0, 0]), node.get("rotation", [0, 0, 0, 1])))
    return solid, list(rounds.values())


def reduced_part(path: Path):
    data = path.read_bytes()
    vertices, triangles = struct.unpack("<II", data[:8])
    floats = np.frombuffer(data, "<f4", vertices * 8, 8)
    indices = np.frombuffer(data, "<u4", triangles * 3, 8 + vertices * 32)
    texture = floats[vertices * 6 :].reshape(-1, 2).copy()
    texture[:, 1] = 1 - texture[:, 1]
    return (floats[: vertices * 3].reshape(-1, 3), floats[vertices * 3 : vertices * 6].reshape(-1, 3), texture), indices.reshape(-1, 1)


def write_glb(path: Path, parts, materials) -> int:
    binary = bytearray()
    document = {
        "asset": {"version": "2.0", "generator": "mpx assemble_assets"}, "scene": 0, "scenes": [{"nodes": []}],
        "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [], "images": [],
        "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
        "extensionsUsed": ["KHR_texture_basisu"], "extensionsRequired": ["KHR_texture_basisu"],
    }
    sets = {}

    def texture(surface: str, kind: str) -> dict:
        name = f"{TEXTURE_SETS[surface]}_{kind}"
        if name not in sets:
            sets[name] = len(document["textures"])
            document["textures"].append({"sampler": 0, "extensions": {"KHR_texture_basisu": {"source": len(document["images"])}}})
            document["images"].append({"uri": f"textures/{name}.ktx2", "mimeType": "image/ktx2"})
        return {"index": sets[name]}

    for source in materials:
        material = {key: value for key, value in source.items() if not key.endswith("Texture")}
        if "baseColorTexture" in source["pbrMetallicRoughness"]:
            material |= {"normalTexture": texture(source["name"], "normal"), "occlusionTexture": texture(source["name"], "orm")}
            material["pbrMetallicRoughness"] = {
                "baseColorTexture": texture(source["name"], "albedo"), "metallicRoughnessTexture": texture(source["name"], "orm"),
            }
        document["materials"].append(material)
    extensions = {name for material in materials for name in material.get("extensions", {})}
    if any("poses" in node for node, *_ in parts):
        extensions.add("EXT_mesh_gpu_instancing")
        document["extensionsRequired"].append("EXT_mesh_gpu_instancing")
    document["extensionsUsed"] += sorted(extensions)

    def add(values: np.ndarray, kind: str, component: int, target: int | None) -> int:
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": values.nbytes}
        document["bufferViews"].append(view if target is None else {**view, "target": target})
        binary.extend(values.tobytes())
        entry = {"bufferView": len(document["bufferViews"]) - 1, "componentType": component, "count": len(values), "type": kind}
        if kind == "VEC3":
            entry |= {"min": values.min(0).tolist(), "max": values.max(0).tolist()}
        document["accessors"].append(entry)
        return len(document["accessors"]) - 1

    triangles = 0
    for node, material, streams, indices in parts:
        triangles += len(indices) // 3 * len(node.get("poses", [None]))
        attributes = {
            name: add(values.astype("<f4"), kind, FLOAT, VERTEX_BUFFER)
            for (name, kind), values in zip((("POSITION", "VEC3"), ("NORMAL", "VEC3"), ("TEXCOORD_0", "VEC2")), streams)
        }
        primitive = {"attributes": attributes, "indices": add(indices.astype("<u4"), "SCALAR", UNSIGNED, INDEX_BUFFER), "material": material}
        document["meshes"].append({"name": node["name"], "primitives": [primitive]})
        document["scenes"][0]["nodes"].append(len(document["nodes"]))
        placement = {}
        if "poses" in node:
            offsets, turns = (np.array(values, "<f4") for values in zip(*node["poses"]))
            instances = {"TRANSLATION": add(offsets, "VEC3", FLOAT, None), "ROTATION": add(turns, "VEC4", FLOAT, None)}
            placement = {"extensions": {"EXT_mesh_gpu_instancing": {"attributes": instances}}}
        document["nodes"].append({**placement, **{key: node[key] for key in ("name", "scale", "rotation", "translation") if key in node}, "mesh": len(document["meshes"]) - 1})
    document["buffers"] = [{"byteLength": len(binary)}]
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, 28 + len(encoded) + len(binary))
        + struct.pack("<I4s", len(encoded), b"JSON") + encoded + struct.pack("<I4s", len(binary), b"BIN\0") + binary
    )
    return triangles


def encode_texture(encoder: Path, source: Path, target: Path, kind: str) -> None:
    layout, transfer, extra = FORMATS["decal" if source.name.startswith("decals_") and kind == "albedo" else kind]
    subprocess.run(
        [encoder, "create", "--format", layout, "--assign-tf", transfer, "--generate-mipmap", "--encode", "uastc",
         "--uastc-quality", "2", "--uastc-rdo", "--uastc-rdo-l", "0.5", "--zstd", "18", *extra, source, target], check=True)
    subprocess.run([encoder, "validate", target], check=True)
    print("KTX2", target.name, target.stat().st_size)


if __name__ == "__main__":
    command, *arguments = sys.argv[1:]
    if command == "texture":
        encode_texture(Path(arguments[0]), Path(arguments[1]), Path(arguments[2]), arguments[3])
    else:
        document, binary = read_glb(Path(arguments[0]))
        lods, target = Path(arguments[1]), Path(arguments[2])
        solid, rounds = gather_rounds(source_parts(document, binary))
        fixed = [part for part in solid if part[0]["name"].startswith("decal_")] + rounds
        machined = [part for part in solid if not part[0]["name"].startswith("decal_")]
        for level in ("lod0", "lod1", "lod2"):
            materials = document["materials"]
            chosen = machined
            if level != "lod0":
                chosen = [(node, material, *reduced_part(lods / level / f"{node['name']}.mesh")) for node, material, *_ in machined]
            if level == "lod2":
                materials = [DISTANT_MAGAZINE if material["name"] == "magazine" else material for material in materials]
            else:
                chosen = chosen + fixed
            path = target / f"mpx_{level}.glb"
            print("LOD", level, write_glb(path, chosen, materials), "triangles", path.stat().st_size, "bytes", len(chosen), "nodes")
