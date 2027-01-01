import json
import struct

from pathlib import Path

from cad_khana.export import export_glb

from assembly import build_exterior

METRES_PER_MILLIMETRE = 0.001


def rescale_nodes_to_metres(glb_path: Path) -> None:
    data = glb_path.read_bytes()
    json_length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20 : 20 + json_length])
    for node in document["nodes"]:
        if "mesh" in node:
            node["scale"] = [METRES_PER_MILLIMETRE] * 3
            if "translation" in node:
                node["translation"] = [value * METRES_PER_MILLIMETRE for value in node["translation"]]
    encoded = json.dumps(document, separators=(",", ":")).encode()
    encoded += b" " * (-len(encoded) % 4)
    binary_chunk = data[20 + json_length :]
    total = 12 + 8 + len(encoded) + len(binary_chunk)
    header = struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(encoded), b"JSON")
    glb_path.write_bytes(header + encoded + binary_chunk)


out_dir = Path("outputs/lookdev").resolve()
glb = export_glb(
    build_exterior(),
    out_dir,
    name="exterior.glb",
    linear_tolerance_mm=0.04,
    angular_tolerance_rad=0.12,
    draco=False,
)
rescale_nodes_to_metres(glb)
print(glb, glb.stat().st_size)
