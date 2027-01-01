from dataclasses import dataclass
from math import acos, ceil, dist, sin, tan

from build123d import Edge, Face, GeomType, Kind, Line, Sketch, Spline, ThreePointArc, Wire, offset

Point = tuple[float, float]

COINCIDENT_MM = 1e-7
STRAIGHT_RAD = 1e-3
LONGEST_SHARE_OF_EDGE = 0.5
SAMPLE_SPACING_MM = 0.15
CHORD_TOLERANCE_MM = 0.05
SHORTEST_CHORD_MM = 0.3
UNLIMITED_RADIUS_MM = 1e4


@dataclass(frozen=True)
class Corner:
    point: Point
    radius: float = 0.0

    @property
    def first(self) -> Point:
        return self.point

    @property
    def last(self) -> Point:
        return self.point


@dataclass(frozen=True)
class Curve:
    points: tuple[Point, ...]

    @property
    def first(self) -> Point:
        return self.points[0]

    @property
    def last(self) -> Point:
        return self.points[-1]


def _toward(start: Point, end: Point, distance: float) -> Point:
    length = dist(start, end)
    return start[0] + (end[0] - start[0]) * distance / length, start[1] + (end[1] - start[1]) * distance / length


def _set_back(point: Point, neighbour: Point, distance: float) -> Point:
    if distance == LONGEST_SHARE_OF_EDGE * dist(neighbour, point):
        return (point[0] + neighbour[0]) / 2, (point[1] + neighbour[1]) / 2
    return _toward(point, neighbour, distance)


def _rounded(before: Point, corner: Corner, after: Point) -> tuple[Point, Edge | None, Point]:
    point = corner.point
    reach_in, reach_out = dist(before, point), dist(point, after)
    if corner.radius == 0.0 or min(reach_in, reach_out) < COINCIDENT_MM:
        return point, None, point
    cosine = ((before[0] - point[0]) * (after[0] - point[0]) + (before[1] - point[1]) * (after[1] - point[1])) / (reach_in * reach_out)
    half_angle = acos(max(-1.0, min(1.0, cosine))) / 2
    if abs(tan(half_angle)) > 1 / STRAIGHT_RAD:
        return point, None, point
    setback = min(corner.radius / tan(half_angle), LONGEST_SHARE_OF_EDGE * reach_in, LONGEST_SHARE_OF_EDGE * reach_out)
    radius = setback * tan(half_angle)
    entry, leave = _set_back(point, before, setback), _set_back(point, after, setback)
    chord_middle = ((entry[0] + leave[0]) / 2, (entry[1] + leave[1]) / 2)
    crown = _toward(point, chord_middle, radius / sin(half_angle) - radius)
    return entry, ThreePointArc(entry, crown, leave), leave


def outline(*nodes: Corner | Curve) -> Sketch:
    spans = []
    for index, node in enumerate(nodes):
        if isinstance(node, Curve):
            spans.append((node.first, Spline(*node.points), node.last))
        else:
            spans.append(_rounded(nodes[index - 1].last, node, nodes[(index + 1) % len(nodes)].first))
    edges = []
    for index, (entry, edge, _) in enumerate(spans):
        previous_leave = spans[index - 1][2]
        if dist(previous_leave, entry) > COINCIDENT_MM:
            edges.append(Line(previous_leave, entry))
        if edge is not None:
            edges.append(edge)
    return Sketch([Face(Wire(edges))])


def corners(points: list[Point], radius: float = 0.0) -> list[Corner]:
    return [Corner(point, radius) for point in points]


def rounded_polygon(points: list[Point], radius: float) -> Sketch:
    return outline(*corners(points, radius))


def mirrored(nodes: list[Corner | Curve]) -> list[Corner | Curve]:
    flipped = []
    for node in reversed(nodes):
        if isinstance(node, Curve):
            flipped.append(Curve(tuple((-y, z) for y, z in reversed(node.points))))
        else:
            flipped.append(Corner((-node.point[0], node.point[1]), node.radius))
    return flipped


def _sampled_edge(edge: Edge) -> list[Point]:
    steps = 1 if edge.geom_type == GeomType.LINE else max(4, ceil(edge.length / SAMPLE_SPACING_MM))
    return [(point.X, point.Y) for point in (edge.position_at(step / steps) for step in range(steps + 1))]


def _sampled(wire: Wire) -> list[Point]:
    runs = [_sampled_edge(edge) for edge in wire.order_edges()]
    if len(runs) > 1 and min(dist(runs[0][0], end) for end in (runs[1][0], runs[1][-1])) < min(
        dist(runs[0][-1], end) for end in (runs[1][0], runs[1][-1])
    ):
        runs[0].reverse()
    points = runs[0][:-1]
    tail = runs[0][-1]
    for run in runs[1:]:
        if dist(run[-1], tail) < dist(run[0], tail):
            run.reverse()
        points += run[:-1]
        tail = run[-1]
    return [point for point, following in zip(points, points[1:] + points[:1]) if dist(point, following) > COINCIDENT_MM]


def _distance_to_chord(point: Point, start: Point, end: Point) -> float:
    span = dist(start, end)
    if span < COINCIDENT_MM:
        return dist(point, start)
    return abs((end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0])) / span


def _essential_points(points: list[Point]) -> list[Point]:
    if len(points) < 3:
        return points
    deviations = [_distance_to_chord(point, points[0], points[-1]) for point in points[1:-1]]
    furthest = max(range(len(deviations)), key=deviations.__getitem__)
    if deviations[furthest] < CHORD_TOLERANCE_MM:
        return [points[0], points[-1]]
    split = furthest + 1
    return _essential_points(points[: split + 1])[:-1] + _essential_points(points[split:])


def _merged_neighbours(points: list[Point]) -> list[Point]:
    merged = []
    for point in points:
        if merged and dist(merged[-1], point) < SHORTEST_CHORD_MM:
            merged[-1] = ((merged[-1][0] + point[0]) / 2, (merged[-1][1] + point[1]) / 2)
        else:
            merged.append(point)
    return merged


def _arc_chain(wire: Wire) -> Sketch:
    points = _sampled(wire)
    middles = [_toward(start, end, dist(start, end) / 2) for start, end in zip(points, points[1:] + points[:1])]
    longest = max(range(len(points)), key=lambda index: dist(points[index], points[(index + 1) % len(points)]))
    opened = [middles[longest], *points[longest + 1 :], *points[: longest + 1], middles[longest]]
    return rounded_polygon(_merged_neighbours(_essential_points(opened)[1:-1]), UNLIMITED_RADIUS_MM)


def with_minimum_radius(shape: Sketch, radius: float) -> Sketch:
    """Refits a one-face sketch as tangent lines and arcs with no corner tighter than about the given radius, in mm."""
    rounded = shape
    for distance in (-radius, 2 * radius, -radius):
        rounded = Sketch() + offset(rounded, distance, kind=Kind.ARC)
    face = max(rounded.faces(), key=lambda candidate: candidate.area)
    result = _arc_chain(face.outer_wire())
    for wire in face.inner_wires():
        result -= _arc_chain(wire)
    return result
