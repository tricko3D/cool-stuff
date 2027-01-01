import hashlib
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

GRID_OFFSET = 0.37
SMOOTH_COSINE = np.cos(np.radians(32.0))
FLAT_COSINE = np.cos(np.radians(1.2))
LINE_BY_LINE = ("01", "29", "34", "internals")
BROKEN_SOLIDS = {("pistol_grip", "20"), ("pistol_grip", "21")}


def sliced(points, spacing, axis, step):
    done, done_spacing = [], []
    active = points.astype(np.float64)
    while len(active):
        grid = (active[:, :, axis] - GRID_OFFSET) / step
        low, high = np.ceil(grid.min(1) + 1e-4), np.floor(grid.max(1) - 1e-4)
        crossing = high >= low
        done.append(active[~crossing])
        done_spacing.append(spacing[~crossing])
        active, spacing, low, high = active[crossing], spacing[crossing], low[crossing], high[crossing]
        if not len(active):
            break
        plane = np.floor((low + high) / 2) * step + GRID_OFFSET
        distance = active[:, :, axis] - plane[:, None]
        distance[np.abs(distance) < 1e-5] = 0.0
        above = distance > 0
        lone_sign = above.sum(1) == 1
        lone = np.where(lone_sign, above.argmax(1), (~above).argmax(1))
        order = (lone[:, None] + np.arange(3)) % 3
        rows = np.arange(len(active))[:, None]
        corner, span, facing = active[rows, order], distance[rows, order], spacing[rows, order]
        a, b, c = corner[:, 0], corner[:, 1], corner[:, 2]
        with np.errstate(divide="ignore", invalid="ignore"):
            tb = np.nan_to_num(span[:, 0] / (span[:, 0] - span[:, 1]))[:, None]
            tc = np.nan_to_num(span[:, 0] / (span[:, 0] - span[:, 2]))[:, None]
        ab, ac = a + (b - a) * tb, a + (c - a) * tc
        ab[:, axis] = ac[:, axis] = plane
        pieces = np.concatenate([np.stack(t, 1) for t in ((a, ab, ac), (ab, b, c), (ab, c, ac))])
        none = np.zeros(len(facing))
        cut = np.full(len(facing), float(step))
        edges = np.concatenate([np.stack(t, 1) for t in ((cut, facing[:, 1], facing[:, 2]), (facing[:, 0], none, facing[:, 2]), (facing[:, 1], cut, none))])
        kept = np.linalg.norm(np.cross(pieces[:, 1] - pieces[:, 0], pieces[:, 2] - pieces[:, 0]), axis=1) > 1e-7
        active, spacing = pieces[kept], edges[kept]
    return np.concatenate(done), np.concatenate(done_spacing)


def face_normals(points):
    cross = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    area = np.linalg.norm(cross, axis=1, keepdims=True)
    return cross / np.maximum(area, 1e-12), area[:, 0]


def welded(points):
    keys = np.round(points.reshape(-1, 3) / 2e-3).astype(np.int64)
    _, inverse = np.unique(keys, axis=0, return_inverse=True)
    return inverse.reshape(-1)


def smooth_normals(points, corner, normals, area):
    order = np.argsort(corner, kind="stable")
    counts = np.bincount(corner)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    sizes = np.minimum(counts[corner], 48)
    left = np.repeat(np.arange(len(corner)), sizes)
    within = np.arange(len(left)) - np.repeat(np.cumsum(sizes) - sizes, sizes)
    right = order[starts[corner[left]] + within]
    mine, other = normals[left // 3], normals[right // 3]
    keep = (mine * other).sum(1) > SMOOTH_COSINE
    edges = np.stack([points[:, (i + 1) % 3] - points[:, i] for i in range(3)], 1)
    edges /= np.maximum(np.linalg.norm(edges, axis=2, keepdims=True), 1e-12)
    angle = np.arccos(np.clip(-(edges * np.roll(edges, 1, 1)).sum(2), -1, 1)).reshape(-1)
    weight = (area[right // 3] * angle[right])[keep]
    total = np.stack([np.bincount(left[keep], weight * other[keep, i], len(corner)) for i in range(3)], 1)
    length = np.linalg.norm(total, axis=1, keepdims=True)
    return np.where(length > 1e-12, total / np.maximum(length, 1e-12), np.repeat(normals, 3, 0))


def edge_spacing(points, corner, normals):
    triangle = corner.reshape(-1, 3)
    pairs = np.stack([np.stack([triangle[:, (i + 1) % 3], triangle[:, (i + 2) % 3]], 1) for i in range(3)], 1).reshape(-1, 2)
    pairs.sort(1)
    key = pairs[:, 0].astype(np.int64) * (corner.max() + 1) + pairs[:, 1]
    order = np.argsort(key, kind="stable")
    first = np.flatnonzero(np.concatenate([[True], np.diff(key[order]) != 0]))
    size = np.diff(np.append(first, len(order)))
    double = first[size == 2]
    one, two = order[double], order[double + 1]
    flat = (normals[one // 3] * normals[two // 3]).sum(1) > FLAT_COSINE
    visible = np.ones(len(key), bool)
    visible[one[flat]] = visible[two[flat]] = False
    visible = visible.reshape(-1, 3)
    sides = np.stack([np.linalg.norm(points[:, (i + 2) % 3] - points[:, (i + 1) % 3], axis=1) for i in range(3)], 1)
    height = face_normals(points)[1][:, None] / np.maximum(sides, 1e-9)
    return np.where(visible, np.where(visible, height, np.inf).min(1)[:, None], 0.0)


def closest_on_triangles(point, triangle):
    a, b, c = triangle[..., 0, :], triangle[..., 1, :], triangle[..., 2, :]
    ab, ac, ap = b - a, c - a, point - a
    d00, d01, d11 = (ab * ab).sum(-1), (ab * ac).sum(-1), (ac * ac).sum(-1)
    d20, d21 = (ap * ab).sum(-1), (ap * ac).sum(-1)
    scale = np.maximum(d00 * d11 - d01 * d01, 1e-12)
    v, w = (d11 * d20 - d01 * d21) / scale, (d00 * d21 - d01 * d20) / scale
    best = a + v[..., None] * ab + w[..., None] * ac
    reach = np.where((v >= 0) & (w >= 0) & (v + w <= 1), ((point - best) ** 2).sum(-1), np.inf)
    for start, end in ((a, b), (b, c), (c, a)):
        span = end - start
        t = np.clip(((point - start) * span).sum(-1) / np.maximum((span * span).sum(-1), 1e-12), 0, 1)
        candidate = start + t[..., None] * span
        distance = ((point - candidate) ** 2).sum(-1)
        nearer = distance < reach
        best, reach = np.where(nearer[..., None], candidate, best), np.where(nearer, distance, reach)
    return best, reach


def projected(points, earlier):
    flat = points.reshape(-1, 3)
    unique, inverse = np.unique(np.round(flat, 3), axis=0, return_inverse=True)
    distance, _ = cKDTree(earlier.reshape(-1, 3)).query(unique, distance_upper_bound=2e-2)
    moved = np.flatnonzero(~np.isfinite(distance))
    source = unique.copy()
    if len(moved):
        _, near = cKDTree(earlier.mean(1)).query(unique[moved], k=min(14, len(earlier)))
        near = near.reshape(len(moved), -1)
        best, reach = closest_on_triangles(unique[moved][:, None, :], earlier[near])
        source[moved] = best[np.arange(len(moved)), reach.argmin(1)]
    return source[inverse.reshape(-1)].reshape(points.shape)


def surface(raw):
    extent = np.ptp(raw.reshape(-1, 3), axis=0)
    fine = extent.max() < 45
    points = raw.astype(np.float64)
    points = points[face_normals(points)[1] > 1e-7]
    spacing = edge_spacing(points, welded(points), face_normals(points)[0])
    for axis in range(3):
        points, spacing = sliced(points, spacing, axis, 2.5 if fine else 5.0)
    normals, area = face_normals(points)
    corner = welded(points)
    return {"points": points, "normals": smooth_normals(points, corner, normals, area).reshape(-1, 3, 3),
            "spacing": spacing}


def upright(vectors):
    return np.stack([vectors[..., 0], vectors[..., 2], -vectors[..., 1]], -1)


def is_flat(points, facing):
    return np.abs((points.reshape(-1, 3) - points[0, 0]) @ facing[0]).max() < 1e-3


def packed(mesh, source, thinnest=0.4):
    points, normals, spacing = mesh["points"], mesh["normals"], mesh["spacing"]
    corners = np.concatenate([upright(points) / 1000, upright(source) / 1000, upright(normals)], -1).reshape(-1, 9).astype(np.float32)
    unique, index = np.unique(np.round(corners, 7), axis=0, return_inverse=True)
    facing, strips = face_normals(points)[0], []
    for i in range(3):
        a, b = (i + 1) % 3, (i + 2) % 3
        along = points[:, b] - points[:, a]
        length = np.linalg.norm(along, axis=1)
        kept = (spacing[:, i] > thinnest) & (length > 0.12)
        inward = np.cross(facing[kept], along[kept] / length[kept, None])
        ends = [upright(v[kept][:, k]) / 1000 for v in (points, source) for k in (a, b)]
        strips.append(np.concatenate([*ends, upright(inward), upright(facing[kept]), spacing[kept, i, None] * 0.15 / 1000], 1))
    strips = np.concatenate(strips).astype(np.float32)
    if is_flat(points, facing):
        reverse = strips.copy()
        reverse[:, 15:18] *= -1
        strips = np.concatenate([strips, reverse])
    header = np.array([len(unique), len(points), len(strips)], np.uint32)
    return header.tobytes() + unique.astype(np.float32).tobytes() + index.astype(np.uint32).tobytes() + strips.tobytes()


def prepare(job):
    states, output, part, revisions = job
    previous, previous_raw, events = None, None, []

    def save(mesh, source, label):
        name = f"{part}_{label}.mesh"
        (output / name).write_bytes(packed(mesh, source))
        return name

    for revision in revisions:
        path = states / revision / f"{part}.pickle"
        if not path.exists() or (part, revision) in BROKEN_SOLIDS:
            continue
        steps = pickle.loads(path.read_bytes())
        if revision not in LINE_BY_LINE:
            steps = steps[-1:]
        elif previous_raw is not None and np.array_equal(steps[-1]["body"], previous_raw):
            continue
        tools = {}
        for index, state in enumerate(steps):
            body, label = state["body"], f"{revision}_{index:03d}"
            if len(body) and (previous_raw is None or not np.array_equal(body, previous_raw)):
                mesh = surface(body)
                center = mesh["points"].reshape(-1, 3).mean(0)
                source = np.broadcast_to(center, mesh["points"].shape) if previous is None else projected(mesh["points"], previous)
                events.append({"revision": revision, "code": state["code"], "kind": "body", "mesh": save(mesh, source, label), "triangles": len(source)})
                previous, previous_raw, tools = mesh["points"], body, {}
            current = {hashlib.sha1(tool.tobytes()).hexdigest(): tool for tool in state["tools"]} if len(state["tools"]) else {}
            for key in tools.keys() - current.keys():
                tools[key]["dropped_by"] = len(events)
            tools = {key: event for key, event in tools.items() if key in current}
            for order, (key, tool) in enumerate((k, t) for k, t in current.items() if k not in tools):
                mesh = surface(tool)
                source = np.broadcast_to(mesh["points"].reshape(-1, 3).mean(0), mesh["points"].shape)
                event = {"revision": revision, "code": state["code"], "kind": "tool", "mesh": save(mesh, source, f"{label}t{order}"),
                         "triangles": len(source), "joins_previous": order > 0}
                events.append(event)
                tools[key] = event
    return part, events


def main():
    states, output = Path(sys.argv[1]), Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    exterior = sorted(p.name for p in states.iterdir() if p.name != "internals")
    parts = sorted({p.stem for r in exterior for p in (states / r).glob("*.pickle")}, key=lambda n: n not in ("lower_receiver", "magazine", "handguard", "stock_body"))
    jobs = [(states, output, part, exterior) for part in parts]
    jobs += [(states, output, p.stem, ["internals"]) for p in sorted((states / "internals").glob("*.pickle"))]
    with Pool(8) as pool:
        timeline = dict(pool.imap_unordered(prepare, jobs, chunksize=1))
    (output / "events.json").write_text(json.dumps(timeline))
    print("parts", len(timeline), "events", sum(map(len, timeline.values())))


if __name__ == "__main__":
    main()
