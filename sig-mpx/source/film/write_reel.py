import json
import struct
import sys
from pathlib import Path

import numpy as np

from prepare_meshes import face_normals, packed
from schedule import Schedule

RATE = 60
FIELD_OF_VIEW = 14.0
WIPE_SECONDS = 2.2
HIDDEN_LABEL = (3.2, 12.0)


def game_parts(path):
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    document, blob = json.loads(data[20:20 + length]), data[28 + length:]
    kinds, widths = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}, {"SCALAR": 1, "VEC3": 3}

    def read(index):
        accessor = document["accessors"][index]
        view = document["bufferViews"][accessor["bufferView"]]
        dtype, width = np.dtype(kinds[accessor["componentType"]]), widths[accessor["type"]]
        start, stride = view.get("byteOffset", 0) + accessor.get("byteOffset", 0), view.get("byteStride", dtype.itemsize * width)
        return np.ndarray((accessor["count"], width), dtype, blob, start, (stride, dtype.itemsize)).copy()

    def turned(vectors):
        return np.stack([vectors[..., 0], -vectors[..., 2], vectors[..., 1]], -1)

    for node in document["nodes"]:
        if "mesh" not in node or "EXT_mesh_gpu_instancing" in node.get("extensions", {}) or "round" in node["name"]:
            continue
        points, normals = [], []
        for primitive in document["meshes"][node["mesh"]]["primitives"]:
            index = read(primitive["indices"]).reshape(-1, 3)
            points.append(read(primitive["attributes"]["POSITION"])[index])
            normals.append(read(primitive["attributes"]["NORMAL"])[index])
        scale = np.array(node.get("scale", (1, 1, 1))) * 1000.0
        place = np.concatenate(points) * scale + np.array(node.get("translation", (0, 0, 0))) * 1000.0
        yield node["name"], turned(place).astype(np.float64), turned(np.concatenate(normals))


def lowest_height(points):
    sides = np.stack([np.linalg.norm(points[:, (i + 2) % 3] - points[:, (i + 1) % 3], axis=1) for i in range(3)], 1)
    return face_normals(points)[1] / np.maximum(sides.max(1), 1e-9)


def heading(schedule, time, part, revision, triangles):
    since = time - schedule.marks["mesh"]
    if since >= 0:
        return ("", "", "") if HIDDEN_LABEL[0] < since < HIDDEN_LABEL[1] else (f"Game mesh, {triangles:,} triangles", "", "")
    if time >= schedule.marks["close"]:
        return "CAD", "", ""
    return "CAD, internals" if revision == "internals" else f"CAD, revision {int(revision)}", part.replace("_", " "), None


def main():
    folder, game_path = Path(sys.argv[1]), Path(sys.argv[2])
    schedule, rows, triangles, game_names = Schedule(folder), [], 0, set()
    wipe = schedule.marks["mesh"]
    for name, points, normals in game_parts(game_path):
        kept = face_normals(points)[1] > 1e-9
        points, normals = points[kept], normals[kept]
        triangles += len(points)
        mesh = {"points": points, "normals": normals, "spacing": np.repeat(lowest_height(points)[:, None], 3, 1)}
        (folder / f"game_{name}.mesh").write_bytes(packed(mesh, points, 0.1))
        rows.append((f"game_{name}.mesh", wipe, 1e6, 0.0, 0, 2))
        game_names.add(name)
    for name, clips in schedule.clips.items():
        last = wipe + WIPE_SECONDS if name in game_names else wipe
        side = np.sign(schedule.shift(name, schedule.marks["open"] + 2.0))
        for clip in clips:
            end = min(clip["end"], last)
            if clip["start"] < end:
                rows.append((clip["mesh"], clip["start"], end, clip["length"], int(side), 0 if clip["kind"] == "body" else 1))
    lines = [f"wipe {wipe:.6f} {WIPE_SECONDS}"]
    lines += [f"clip {m} {a:.6f} {b:.6f} {c:.6f} {d} {k}" for m, a, b, c, d, k in rows]
    frames = int(round(schedule.marks["end"] * RATE))
    for frame in range(frames + 1):
        azimuth, pitch, span, x, z = schedule.camera(frame / RATE)
        a, p = np.radians(azimuth), np.radians(pitch)
        distance = span / 2 / np.tan(np.radians(FIELD_OF_VIEW) / 2)
        direction = np.array([np.sin(a) * np.cos(p), np.sin(p), -np.cos(a) * np.cos(p)])
        aim = np.array([x, z, 0.0])
        eye = aim + direction * distance
        lines.append("view " + " ".join(f"{v / 1000:.7f}" for v in (*eye, *aim, span, 62.0 * schedule.opening(frame / RATE))))
    previous = None
    for frame in range(frames + 1):
        caption = schedule.caption(frame / RATE)
        if not caption:
            continue
        _, code, revision, part = caption
        stage, name, text = heading(schedule, frame / RATE, part, revision, triangles)
        text = code if text is None else text
        row = (stage, name, text if len(text) < 108 else text[:105] + "...")
        if row != previous:
            lines.append(f"text {frame / RATE:.6f}\t" + "\t".join(row))
            previous = row
    (folder / "reel.txt").write_text("\n".join(lines) + "\n")
    print("clips", len(rows), "frames", frames, "game triangles", triangles)


if __name__ == "__main__":
    main()
