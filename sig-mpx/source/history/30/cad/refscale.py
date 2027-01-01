from build123d import Axis, Face, Kind, Part, Plane, Polygon, Pos, Sketch, Spline, Wire, chamfer, extrude, fillet, offset

PICATINNY_PITCH = 10.008
PICATINNY_SLOT = 5.23
PICATINNY_WIDTH = 21.2

LEFT_VIEW_PITCH_PX = 17.688
LEFT_VIEW_SCALE = PICATINNY_PITCH / LEFT_VIEW_PITCH_PX
LEFT_VIEW_ORIGIN_PX = (750.0, 103.0)

RIGHT_VIEW_PITCH_PX = 17.152
RIGHT_VIEW_SCALE = PICATINNY_PITCH / RIGHT_VIEW_PITCH_PX
RIGHT_VIEW_ORIGIN_PX = (498.0, 88.5)


def left(px: float, py: float) -> tuple[float, float]:
    return (
        (LEFT_VIEW_ORIGIN_PX[0] - px) * LEFT_VIEW_SCALE,
        (LEFT_VIEW_ORIGIN_PX[1] - py) * LEFT_VIEW_SCALE,
    )


def right(px: float, py: float) -> tuple[float, float]:
    return (
        (px - RIGHT_VIEW_ORIGIN_PX[0]) * RIGHT_VIEW_SCALE,
        (RIGHT_VIEW_ORIGIN_PX[1] - py) * RIGHT_VIEW_SCALE,
    )


def left_path(*pixels: tuple[float, float]) -> list[tuple[float, float]]:
    return [left(px, py) for px, py in pixels]


def right_path(*pixels: tuple[float, float]) -> list[tuple[float, float]]:
    return [right(px, py) for px, py in pixels]


def left_len(pixels: float) -> float:
    return pixels * LEFT_VIEW_SCALE


def right_len(pixels: float) -> float:
    return pixels * RIGHT_VIEW_SCALE


def side_prism(points_xz: list[tuple[float, float]], width: float, y_center: float = 0.0) -> Part:
    face = Plane.XZ * Polygon(*points_xz, align=None)
    return Pos(0, y_center, 0) * extrude(face, amount=width / 2, both=True)


def section_prism(points_yz: list[tuple[float, float]], x_start: float, x_end: float) -> Part:
    face = Plane.YZ * Polygon(*points_yz, align=None)
    return Pos(min(x_start, x_end), 0, 0) * extrude(face, amount=abs(x_end - x_start), dir=(1, 0, 0))


def top_prism(points_xy: list[tuple[float, float]], z_start: float, z_end: float) -> Part:
    face = Polygon(*points_xy, align=None)
    return Pos(0, 0, min(z_start, z_end)) * extrude(face, amount=abs(z_end - z_start), dir=(0, 0, 1))


def mirrored_section(half_points_yz: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return half_points_yz + [(-y, z) for y, z in reversed(half_points_yz)]


def soften(part: Part, radius: float, edges=None) -> Part:
    selected = edges if edges is not None else part.edges()
    for attempt in (radius, radius * 0.6, radius * 0.3):
        try:
            result = fillet(selected, attempt)
            if result.is_valid and result.volume > 0:
                return result
        except Exception:
            continue
    try:
        result = chamfer(selected, radius * 0.4)
        if result.is_valid and result.volume > 0:
            return result
    except Exception:
        pass
    return part


def bevel(part: Part, length: float, edges) -> Part:
    for attempt in (length, length * 0.6):
        try:
            result = chamfer(edges, attempt)
            if result.is_valid and result.volume > 0:
                return result
        except Exception:
            continue
    return part


def profile_edges(part: Part, axis: Axis = Axis.Y):
    return part.edges().filter_by(axis, reverse=True)


def extrusion_edges(part: Part, axis: Axis = Axis.Y):
    return part.edges().filter_by(axis)


def side_solid(sketch, y_from: float, y_to: float) -> Part:
    direction = (0, 1 if y_to > y_from else -1, 0)
    return extrude(Plane.XZ.offset(-y_from) * sketch, amount=abs(y_to - y_from), dir=direction)


def lift(sketch, z_from: float, z_to: float) -> Part:
    direction = (0, 0, 1 if z_to > z_from else -1)
    return extrude(Pos(0, 0, z_from) * sketch, amount=abs(z_to - z_from), dir=direction)


def resampled_outline(outline: Sketch, samples: int = 72) -> Sketch:
    largest = sorted(outline.faces(), key=lambda face: face.area, reverse=True)[0]
    wire = largest.outer_wire()
    loop = Spline(*[wire.position_at(index / samples) for index in range(samples)], periodic=True)
    return Sketch([Face(Wire([loop]))])


def curvature_limited(outline: Sketch, radius: float, samples: int = 96) -> Sketch:
    def grown(sketch: Sketch, amount: float) -> Sketch:
        return resampled_outline(offset(sketch, amount, kind=Kind.ARC), samples)

    opened = grown(grown(outline, -radius), radius)
    return grown(grown(opened, radius), -radius)


def rounded_prism(outline: Sketch, half_width: float, edge_radius: float, limit_radius: float) -> Part:
    prism = side_solid(curvature_limited(outline, limit_radius), -half_width, half_width)
    rims = prism.edges().group_by(Axis.Y)[0] + prism.edges().group_by(Axis.Y)[-1]
    return fillet(rims, edge_radius)
