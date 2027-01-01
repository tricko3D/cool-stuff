import struct
import sys
from pathlib import Path

HEADER = struct.Struct("<12s9I4I2Q")
LEVEL = struct.Struct("<3Q")


def without_largest_level(data: bytes) -> bytes:
    fields = list(HEADER.unpack_from(data))
    identifier, vk_format, type_size, width, height, depth, layers, faces, count, scheme, *index = fields
    levels = [LEVEL.unpack_from(data, HEADER.size + LEVEL.size * item) for item in range(count)]
    largest = levels[0][0]
    if count < 2 or any(offset > largest for offset, _, _ in levels) or index[4]:
        raise ValueError("expected mipmaps stored smallest first and no global data")
    shift = LEVEL.size
    index = [index[0] - shift, index[1], index[2] - shift if index[3] else 0, index[3], 0, 0]
    header = HEADER.pack(identifier, vk_format, type_size, width // 2, height // 2, depth, layers, faces, count - 1, scheme, *index)
    table = b"".join(LEVEL.pack(offset - shift, size, unpacked) for offset, size, unpacked in levels[1:])
    return header + table + data[HEADER.size + LEVEL.size * count : largest]


source, target = map(Path, sys.argv[1:3])
target.mkdir(exist_ok=True)
for name in ("upper", "lower", "furniture"):
    for kind in ("albedo", "orm", "normal"):
        file = source / f"{name}_{kind}.ktx2"
        (target / file.name).write_bytes(without_largest_level(file.read_bytes()))
