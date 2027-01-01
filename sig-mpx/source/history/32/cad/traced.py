import json
from functools import cache
from pathlib import Path

from build123d import Edge, Face, Line, Sketch, Spline, Vector, Wire

TRACED_PROFILES = Path(__file__).parent / "profiles" / "traced.json"


@cache
def _profiles() -> dict:
    return json.loads(TRACED_PROFILES.read_text())


def _edges(segments: list[dict]) -> list[Edge]:
    edges = []
    for segment in segments:
        points = [Vector(x, z) for x, z in segment["points"]]
        if segment["kind"] == "line":
            edges.append(Line(points[0], points[1]))
        elif segment["kind"] == "closed_spline":
            edges.append(Spline(*points, periodic=True))
        else:
            edges.append(Spline(*points))
    return edges


def _face(segments: list[dict]) -> Face:
    return Face(Wire(_edges(segments)))


def traced_outline(name: str) -> Sketch:
    return Sketch([_face(_profiles()[name]["outer"])])


def traced_holes(name: str) -> list[Sketch]:
    return [Sketch([_face(hole)]) for hole in _profiles()[name]["holes"]]


def traced_points(name: str) -> list[tuple[float, float]]:
    return [tuple(point) for segment in _profiles()[name]["outer"] for point in segment["points"][:-1]]
