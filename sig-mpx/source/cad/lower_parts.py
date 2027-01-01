from bisect import bisect_left
from math import copysign, cos, dist, exp, hypot, radians, sin

from build123d import (
    Axis,
    Box,
    Circle,
    Cylinder,
    Part,
    Polygon,
    Pos,
    Rectangle,
    RectangleRounded,
    extrude,
    fillet,
    loft,
    Rot,
    SlotOverall,
    Spline,
    Wire,
    Face,
    Line,
    Sketch,
)

from refscale import (
    left,
    left_len,
    left_path,
    right,
    right_len,
    right_path,
    side_prism,
    side_solid,
    soften,
)
from traced import traced_holes, traced_outline
from outline import Corner, Curve, corners, outline, rounded_polygon, with_minimum_radius
from upper_parts import LEFT_SCALLOP_PX, RIGHT_SCALLOP_PX, UPPER_HALF_WIDTH, cylinder_x, cylinder_y, receiver_lip, rounded_window, scallop_cutter

LOWER_HALF_WIDTH = 16.2
CONTROL_BAY_HALF_WIDTH = 14.4
MAGWELL_HALF_WIDTH = 18.5
TOWER_HALF_WIDTH = 20.4
TRIGGER_GUARD_HALF_WIDTH = 7.0
GRIP_HALF_WIDTH = 15.5
GRIP_SEAM_PX = ((694.6, 193.6), (695.6, 189.0), (698.4, 182.0), (703.4, 174.2), (710.6, 167.2), (720.0, 161.4), (730.0, 158.0), (742.4, 156.2))
GRIP_SEAM_CLEARANCE_PX = 0.22
GRIP_LIP_HEIGHT_PX = 2.6
GRIP_LIP_CLEARANCE_PX = 0.4
GRIP_LIP_HALF_WIDTH = 6.0
GRIP_FRAME_ORIGIN_PX = (642.0, 194.0)
GRIP_AXIS_PX = (0.4266, 0.9045)
GRIP_STATIONS_PX = (-1.0, 9.0, 18.0, 26.0, 33.0, 40.0, 47.0, 54.0, 62.0, 74.0, 92.0, 112.0, 132.0, 150.0, 162.0, 170.0, 176.0)
GRIP_FLOOR_STATION_PX = 174.0
GRIP_SEAM_OVERLAP_PX = 6.0
GRIP_HALF_WIDTH_BY_STATION = ((-1.0, 14.0), (20.0, 14.0), (42.0, 12.6), (64.0, 15.7), (90.0, 15.6), (135.0, 14.9), (175.0, 15.2))
GRIP_SECTION_EXPONENT = 3.0
GRIP_SCOOP_DEPTH = 2.3
GRIP_SCOOP_STATION_PX = 41.0
GRIP_SCOOP_LENGTH_PX = 10.0
GRIP_SCOOP_CENTER = -0.22
GRIP_SCOOP_REACH = 0.62
GRIP_SECTION_POINTS = 32
GRIP_EXTENT_SMOOTHING_PX = 5.0
GRIP_PANEL_DEPTH = 0.6
FLOWING_RADIUS = 1e4
MAGWELL_LIP = 1.6
CAST_EDGE_RADIUS = 1.4
CAST_CORNER_RADIUS = 3.5
BUTTON_FLOOR_HALF_WIDTH = 14.2
BUTTON_OUTLINE_PX = ((702, 141.5), (712.5, 141.5), (716, 145.5), (716, 165), (709.5, 174), (704.5, 174), (702, 171))
SELECTOR_HALF_OUTLINE = (
    (9.8, 0.0), (7.4, 1.7), (5.2, 3.7), (2.8, 5.2), (0.0, 5.8), (-3.0, 5.1), (-5.4, 3.4), (-8.0, 2.5), (-12.5, 2.3), (-16.6, 2.1), (-18.4, 1.2), (-19.0, 0.0),
)
MAGWELL_FRONT_RADIUS = 6.0
RELEASE_CHANNEL_HALF_WIDTH = 16.6
MAGAZINE_HALF_WIDTH = 11.6
MAGAZINE_CLEARANCE = 0.45
MAGAZINE_WALL = 1.8
MAGAZINE_CORNER_RADIUS = 4.0

PIVOT_PIN_XZ = (192.8, -27.2)
TAKEDOWN_PIN_XZ = (33.0, -22.3)
SELECTOR_XZ = (53.3, -34.0)
PIN_RADIUS = 3.2

TRIGGER_FRONT_PX = ((597, 186), (601, 194), (605, 203), (606.5, 214), (604, 225), (597, 236))
TRIGGER_REAR_PX = ((601, 238.5), (608, 230), (612.5, 219), (613.5, 207), (611, 195), (611, 186))
MAGWELL_PLATE_LEFT_PX = (
    (417, 158.5), (495, 158.5), (501, 163), (501, 181), (509, 191), (526, 194.5), (526, 290), (390, 290), (390, 185),
)
MAGWELL_SHELF_LEFT_PX = ((390, 133), (497, 133), (497, 144), (420, 144), (416, 162), (390, 162))
MAGWELL_PLATE_RIGHT_PX = (
    (720, 182.5), (727, 179), (732, 170), (732, 142), (736, 138.5), (757, 138.5), (771, 148), (860, 148), (860, 290), (720, 290),
)
MAGWELL_SHELF_RIGHT_PX = ((662, 116), (860, 116), (860, 146), (773, 146), (759, 136.5), (662, 136.5))
MAGWELL_LIP_PX = ((390, 233), (415, 236), (440, 245), (470, 251), (500, 254), (526, 255.5), (526, 290), (390, 290))
GUARD_UNDERSIDE_PX = (
    (532, 252), (540, 249), (553, 249), (562, 252), (570, 256), (583, 258.2), (595, 259), (605, 257), (613, 252.5), (622, 249.5), (632, 249), (641.5, 249.5),
)
TOWER_ARC_CENTER_PX = (719.6, 103.0)
TOWER_ARC_RADIUS_PX = 30.8
MAGAZINE_CHANNEL_PX = ((781, 225), (785, 245), (796, 300), (808, 350), (824, 400), (834.5, 427))
MAGAZINE_REAR_PX = ((712, 120), (724, 180), (740, 240), (750.5, 300), (761, 345), (774, 390), (788, 428), (800.5, 462))
MAGAZINE_FRONT_PX = ((775, 120), (793.5, 180), (811.5, 240), (825, 300), (837, 340), (850, 380), (863, 415), (869.5, 435))
MAGAZINE_DIMPLE_PITCH_PX = 10.7
MAGAZINE_DIMPLE_RADIUS = 1.15
MAGAZINE_FLOOR_FLARE = 1.3
GRIP_PANEL_CORNERS_PX = (
    ((679, 252), 7.0), ((712, 239), 8.0), ((735, 266), FLOWING_RADIUS), ((752, 299), FLOWING_RADIUS), ((759, 333), 7.0), ((716, 348), 7.0), ((704, 322), FLOWING_RADIUS),
)
GRIP_SERRATION_PITCH = 3.5
GRIP_SERRATED_STATIONS_PX = ((76.0, 160.0), (68.0, 165.0))
MAGAZINE_WELL_RIGHT_PX = ((699, 100), (778, 100), (816, 252), (827, 290), (746, 290), (738, 252))


def face_perimeter_edges(part: Part):
    return part.edges().group_by(Axis.Y)[0] + part.edges().group_by(Axis.Y)[-1]


def tower() -> Part:
    center_px, center_py = TOWER_ARC_CENTER_PX
    front_arc = [
        (center_px + TOWER_ARC_RADIUS_PX * cos(radians(angle)), center_py + TOWER_ARC_RADIUS_PX * sin(radians(angle)))
        for angle in range(0, 91, 6)
    ]
    profile = outline(
        Corner(left(750.4, 57.6)),
        Curve(tuple(left_path(*front_arc))),
        *corners(left_path((center_px, 146), (773, 146))),
        *corners(left_path((773, 66.8), (760, 58.5)), 3.0),
    )
    block = side_prism(profile, 2 * TOWER_HALF_WIDTH)
    top_edges = [edge for edge in block.edges().filter_by(Axis.Y, reverse=True) if edge.center().Z > left(0, 68)[1]]
    block = soften(block, 5.0, top_edges)
    return block - scallop_cutter(LEFT_SCALLOP_PX, 1) - scallop_cutter(RIGHT_SCALLOP_PX, -1)


def outer_layer(silhouette, zone, side: int, half_width: float, edge_radius: float = 0.0) -> Part:
    shape = silhouette & zone
    if edge_radius == 0.0:
        return side_solid(shape, side * 8.0, side * half_width)
    layer = side_solid(with_minimum_radius(shape, 1.3 * edge_radius), side * 8.0, side * half_width)
    return soften(layer, edge_radius, layer.edges().group_by(Axis.Y)[-1 if side > 0 else 0])


def lever_guard() -> Part:
    ledge = rounded_polygon(left_path((506, 181.5), (532, 181.5), (540, 187), (554, 187), (554, 192), (506, 192)), 1.8)
    solid = side_solid(ledge, 10.0, LOWER_HALF_WIDTH + 1.3)
    return soften(solid, 0.8, solid.edges().group_by(Axis.Y)[-1])


def release_post() -> Part:
    post = side_solid(rounded_window(*right(656.5, 139.5), *right(661.5, 119.0), 1.4), -10.0, -(LOWER_HALF_WIDTH + 1.6))
    return soften(post, 1.0, post.edges().group_by(Axis.Y)[0])


def fire_control_pins() -> Part:
    grooves = Part()
    for side, view, positions in ((1, left, ((567, 161), (606, 175))), (-1, right, ((675, 142), (639, 156)))):
        for px, py in positions:
            x, z = view(px, py)
            grooves += side_solid(Pos(x, z) * (Circle(2.0) - Circle(1.6)), side * (LOWER_HALF_WIDTH - 0.5), side * (LOWER_HALF_WIDTH + 1.0))
    return grooves


def control_bays() -> Part:
    left_bay = rounded_window(*left(553, 190.5), *left(506, 142.0), 2.2)
    release_channel = rounded_polygon(right_path((661, 122.3), (749, 122.3), (749, 137), (661, 137)), 1.4)
    release_pin_x, release_pin_z = right(783, 136)
    return (
        side_solid(left_bay, CONTROL_BAY_HALF_WIDTH, 40.0)
        + side_solid(release_channel, -RELEASE_CHANNEL_HALF_WIDTH, -40.0)
        + cylinder_y(0.9, -40.0, -(MAGWELL_HALF_WIDTH - 1.5), release_pin_x, release_pin_z)
        + cylinder_y(0.8, LOWER_HALF_WIDTH - 1.2, 40.0, *left(526, 137.5))
        + cylinder_y(0.8, LOWER_HALF_WIDTH - 1.2, 40.0, *left(547, 137.5))
    )


def selector_stops() -> Part:
    stops = Part()
    for center_px in (633.5, 681.0):
        x, z = left(center_px, 158.8)
        dome = Pos(x, z) * Circle(4.5) & Pos(x, z + 2.5) * Rectangle(9.2, 5.0)
        stop = side_solid(dome, LOWER_HALF_WIDTH - 1.0, LOWER_HALF_WIDTH + 1.5)
        stops += soften(stop, 0.8, stop.edges().group_by(Axis.Y)[-1])
    return stops


def takedown_tabs() -> Part:
    left_tab = left_path((643, 137.5), (672, 137.5), (669, 146), (646, 146))
    right_tab = right_path((577, 120.5), (605, 120.5), (602, 129), (580, 129))
    return side_solid(rounded_polygon(left_tab, 1.2), 10.0, LOWER_HALF_WIDTH) + side_solid(rounded_polygon(right_tab, 1.2), -10.0, -LOWER_HALF_WIDTH)


def magwell_corner(top_px: tuple[float, float], bottom_px: tuple[float, float], half_width: float, side: int) -> Part:
    (x_top, z_top), (x_bottom, z_bottom) = left(*top_px), left(*bottom_px)
    radius = MAGWELL_FRONT_RADIUS
    square = Pos(x_top - radius + 8.0, side * (half_width - radius + 8.0)) * Rectangle(16.0, 16.0)
    waste = Pos(0, 0, z_top) * (square - Pos(x_top - radius, side * (half_width - radius)) * Circle(radius))
    run, drop = x_bottom - x_top, z_bottom - z_top
    length = hypot(run, drop)
    return extrude(waste, amount=length, dir=(run / length, 0, drop / length))


def magwell_front_corners() -> Part:
    waste = Part()
    for side in (-1, 1):
        waste += magwell_corner((413.0, 164.0), (424.5, 187.0), MAGWELL_HALF_WIDTH, side)
        waste += magwell_corner((424.5, 187.0), (412.4, 236.0), MAGWELL_HALF_WIDTH, side)
        waste += magwell_corner((412.4, 236.0), (405.5, 264.0), MAGWELL_HALF_WIDTH + MAGWELL_LIP, side)
    return waste


def button_pocket() -> Part:
    center_x, center_z = right(707, 157)
    flat_x = right(700, 0)[0]
    pocket = Pos(center_x, center_z) * Circle(right_len(19)) & Pos(flat_x + 20.0, center_z) * Rectangle(40.0, 60.0)
    return side_solid(pocket, -BUTTON_FLOOR_HALF_WIDTH, -40.0)


def lower_receiver() -> Part:
    silhouette = lower_outline()
    guard_opening = traced_holes("lower_receiver")[0]
    solid = side_solid(silhouette, -LOWER_HALF_WIDTH, LOWER_HALF_WIDTH)
    guard_zone = Polygon(*left_path((533, 193), (641.5, 193), (641.5, 270), (533, 270)), align=None)
    guard_shape = outline(*corners(left_path((641.5, 249.5), (641.5, 186), (532, 186))), Curve(tuple(left_path(*GUARD_UNDERSIDE_PX))))
    solid -= side_solid(guard_zone, -40.0, 40.0)
    trigger_lip = [
        edge
        for edge in solid.edges().filter_by(Axis.X)
        if abs(edge.center().Z - left(0, 193)[1]) < 0.01 and abs(abs(edge.center().Y) - LOWER_HALF_WIDTH) < 0.01
    ]
    solid = soften(solid, 1.5, trigger_lip)

    rear_step = outline(
        Curve(tuple(left_path((683, 193), (687, 182), (692, 172), (700, 162), (712, 153), (728, 147)))),
        *corners(left_path((800, 146.5), (800, 180), (742, 200))),
    )
    top_strip = {1: left_path((556, 135), (749, 135), (749, 145.5), (556, 145.5)), -1: right_path((505, 118), (655, 118), (655, 129), (505, 129))}
    for side in (-1, 1):
        solid -= side_solid(rear_step, side * (LOWER_HALF_WIDTH - 1.2), side * 40.0)
        solid -= side_solid(Polygon(*top_strip[side], align=None), side * (LOWER_HALF_WIDTH - 0.8), side * 40.0)
        solid += side_solid(Pos(*TAKEDOWN_PIN_XZ) * Circle(5.2), side * 10.0, side * (LOWER_HALF_WIDTH + (0.6 if side > 0 else 0.0)))
        solid += side_solid(Pos(*PIVOT_PIN_XZ) * Circle(5.9), side * 10.0, side * MAGWELL_HALF_WIDTH)
    solid += outer_layer(silhouette, rounded_polygon(left_path(*MAGWELL_PLATE_LEFT_PX), CAST_CORNER_RADIUS), 1, MAGWELL_HALF_WIDTH, CAST_EDGE_RADIUS)
    solid += outer_layer(silhouette, rounded_polygon(left_path(*MAGWELL_SHELF_LEFT_PX), CAST_CORNER_RADIUS), 1, MAGWELL_HALF_WIDTH, CAST_EDGE_RADIUS)
    solid += outer_layer(silhouette, rounded_polygon(right_path(*MAGWELL_PLATE_RIGHT_PX), CAST_CORNER_RADIUS), -1, MAGWELL_HALF_WIDTH, CAST_EDGE_RADIUS)
    solid += outer_layer(silhouette, rounded_polygon(right_path(*MAGWELL_SHELF_RIGHT_PX), CAST_CORNER_RADIUS), -1, MAGWELL_HALF_WIDTH, CAST_EDGE_RADIUS)
    lip_zone = outline(Curve(tuple(left_path(*MAGWELL_LIP_PX[:6]))), *corners(left_path(*MAGWELL_LIP_PX[6:])))
    for side in (-1, 1):
        solid += outer_layer(silhouette, lip_zone, side, MAGWELL_HALF_WIDTH + MAGWELL_LIP, CAST_EDGE_RADIUS)

    solid -= magwell_front_corners()

    solid -= control_bays()
    solid += selector_stops() + takedown_tabs() + lever_guard() + release_post()
    solid += tower() + receiver_lip(0.0)
    solid -= grip_lip(GRIP_LIP_CLEARANCE_PX)
    guard = side_solid(with_minimum_radius(guard_shape - guard_opening, 2.0), -TRIGGER_GUARD_HALF_WIDTH, TRIGGER_GUARD_HALF_WIDTH)
    guard = soften(guard, 1.5, face_perimeter_edges(guard))
    solid += guard

    fire_control_pocket = side_prism(left_path((556.5, 128), (700, 128), (700, 184), (556.5, 184)), 16.0)
    fire_control_pocket += Pos(119.55, 5.15, -21.45) * Box(4.86, 18.5, 21.1)
    trigger_slot = side_prism(left_path((590, 178), (616, 178), (616, 204), (590, 204)), 8.0)
    solid -= fire_control_pocket + trigger_slot
    solid -= side_prism(right_path(*MAGAZINE_WELL_RIGHT_PX), 2 * (MAGAZINE_HALF_WIDTH + MAGAZINE_CLEARANCE))

    medallion_x, medallion_z = left(471, 208)
    for outer_radius in (12.4, 10.2):
        ring = Pos(medallion_x, medallion_z) * (Circle(outer_radius) - Circle(outer_radius - 0.8))
        solid -= side_solid(ring, MAGWELL_HALF_WIDTH - 0.4, MAGWELL_HALF_WIDTH + 1.0)

    for x, z in (PIVOT_PIN_XZ, TAKEDOWN_PIN_XZ):
        solid -= cylinder_y(PIN_RADIUS + 0.05, -40, 40, x, z)
    solid -= cylinder_y(4.0, -40, 40, *SELECTOR_XZ)
    selector_x, selector_z = SELECTOR_XZ
    for side in (-1, 1):
        lever_slot = Pos(selector_x - 11.0, selector_z) * SlotOverall(20.0, 6.6)
        solid -= side_solid(lever_slot, side * (LOWER_HALF_WIDTH - 1.0), side * 40.0)
    solid -= fire_control_pins()

    solid -= button_pocket()
    return solid


def grip_zone(clearance_px: float):
    seam = Spline(*GRIP_SEAM_PX)
    curve = []
    for index in range(13):
        point, tangent = seam.position_at(index / 12), seam.tangent_at(index / 12)
        curve.append((point.X - tangent.Y * clearance_px, point.Y + tangent.X * clearance_px))
    front_px, flat_py = 641.5 + clearance_px, 193.6 + clearance_px
    return outline(
        Corner(left(front_px, 420.0)),
        Corner(left(front_px, flat_py), 1.6),
        Curve(tuple(left_path(*curve))),
        *corners(left_path((760.0, 156.4), (860.0, 200.0), (860.0, 420.0))),
    )


def grip_lip(clearance_px: float) -> Part:
    band = grip_zone(-GRIP_LIP_HEIGHT_PX - clearance_px) - grip_zone(GRIP_LIP_HEIGHT_PX)
    curved_seam = Polygon(*left_path((690, 100), (736, 100), (736, 260), (690, 260)), align=None)
    half_width = GRIP_LIP_HALF_WIDTH + left_len(clearance_px)
    return side_solid(band & curved_seam, -half_width, half_width)


def seam_filler():
    band = [(641.0, 190.5), (691.0, 190.5), (694.0, 181.0), (699.0, 172.5), (707.0, 165.0), (718.0, 158.6), (729.0, 155.0), (741.2, 153.6)]
    band += [(741.2, 160.0), (731.0, 161.5), (721.0, 165.0), (713.0, 170.5), (706.0, 177.5), (701.0, 185.0), (698.0, 197.0), (641.0, 197.0)]
    return Polygon(*left_path(*band), align=None)


def lower_outline():
    return (traced_outline("lower_receiver") + seam_filler()) - grip_zone(0.0)


def diagonal_grooves(center: tuple[float, float], reach: float, pitch: float, y_from: float, y_to: float) -> Part:
    grooves = Part()
    count = int(reach / pitch)
    for index in range(-count, count + 1):
        stripe = Pos(*center) * Rot(0, 0, 45) * Pos(index * pitch, 0) * Rectangle(pitch * 0.42, 2.4 * reach)
        grooves += side_solid(stripe, y_from, y_to)
    return grooves


def smooth_interpolation(knots, station: float) -> float:
    for (start, first), (end, last) in zip(knots, knots[1:]):
        if station <= end:
            fraction = max(0.0, (station - start) / (end - start))
            return first + (last - first) * fraction * fraction * (3 - 2 * fraction)
    return knots[-1][1]


def grip_outline_px(samples: int = 500) -> list[tuple[float, float]]:
    wire = traced_outline("pistol_grip").faces()[0].outer_wire()
    origin_x, origin_z = left(0, 0)
    points = [wire.position_at(index / samples) for index in range(samples)]
    unit = left_len(1)
    return [((origin_x - point.X) / unit, (origin_z - (point.Y if abs(point.Y) > 1e-6 else point.Z)) / unit) for point in points]


def grip_extent_px(outline: list[tuple[float, float]], station: float) -> tuple[float, float]:
    (origin_px, origin_py), (axis_px, axis_py) = GRIP_FRAME_ORIGIN_PX, GRIP_AXIS_PX
    framed = [((px - origin_px) * axis_py - (py - origin_py) * axis_px, (px - origin_px) * axis_px + (py - origin_py) * axis_py) for px, py in outline]
    crossings = []
    for (across0, along0), (across1, along1) in zip(framed, framed[1:] + framed[:1]):
        if (along0 - station) * (along1 - station) < 0:
            crossings.append(across0 + (across1 - across0) * (station - along0) / (along1 - along0))
    overlap = GRIP_SEAM_OVERLAP_PX * min(1.0, max(0.0, (50.0 - station) / 25.0))
    front_wall = (641.2 - overlap - origin_px - axis_px * station) / axis_py
    rear_wall = (741.4 - origin_px - axis_px * station) / axis_py
    front = min(crossings) if station > 48.0 else front_wall
    rear = max(crossings) if station > 12.0 else rear_wall
    return front, rear


def smoothed_grip_extent_px(outline: list[tuple[float, float]], station: float) -> tuple[float, float]:
    first, last = GRIP_STATIONS_PX[0] - 3 * GRIP_EXTENT_SMOOTHING_PX, GRIP_STATIONS_PX[-1]
    reach = min(3 * GRIP_EXTENT_SMOOTHING_PX, station - first, last - station)
    offsets = [reach * step / 12 for step in range(-12, 13)]
    weights = [exp(-0.5 * (offset / GRIP_EXTENT_SMOOTHING_PX) ** 2) for offset in offsets]
    extents = [grip_extent_px(outline, station + offset) for offset in offsets]
    total = sum(weights)
    front, rear = (sum(weight * extent[side] for weight, extent in zip(weights, extents)) / total for side in (0, 1))
    return front, rear


def evenly_spaced_superellipse(reach: float, half_width: float) -> list[tuple[float, float]]:
    power = 2 / GRIP_SECTION_EXPONENT
    angles = [radians(index / 4) for index in range(1441)]
    dense = [
        (reach * copysign(abs(cos(angle)) ** power, cos(angle)), half_width * copysign(abs(sin(angle)) ** power, sin(angle)))
        for angle in angles
    ]
    lengths = [0.0]
    for start, end in zip(dense, dense[1:]):
        lengths.append(lengths[-1] + dist(start, end))
    points = []
    for index in range(GRIP_SECTION_POINTS):
        target = lengths[-1] * index / GRIP_SECTION_POINTS
        after = max(1, bisect_left(lengths, target))
        fraction = (target - lengths[after - 1]) / (lengths[after] - lengths[after - 1])
        points.append(tuple(a + (b - a) * fraction for a, b in zip(dense[after - 1], dense[after])))
    return points


def scoop_depth(station: float, across: float) -> float:
    along = (station - GRIP_SCOOP_STATION_PX) / GRIP_SCOOP_LENGTH_PX
    sideways = (across - GRIP_SCOOP_CENTER) / GRIP_SCOOP_REACH
    return GRIP_SCOOP_DEPTH * exp(-(along**2)) * exp(-(sideways**4))


def grip_section(station: float, extent: tuple[float, float], half_width: float) -> Face:
    (origin_px, origin_py), (axis_px, axis_py) = GRIP_FRAME_ORIGIN_PX, GRIP_AXIS_PX
    front, rear = extent
    middle, reach = (front + rear) / 2, (rear - front) / 2
    ring = []
    for offset, y in evenly_spaced_superellipse(reach * left_len(1), half_width):
        across = middle + offset / left_len(1)
        x, z = left(origin_px + axis_px * station + axis_py * across, origin_py + axis_py * station - axis_px * across)
        ring.append((x, y - copysign(min(abs(y), scoop_depth(station, offset / (reach * left_len(1)))), y), z))
    return Face(Wire([Spline(*ring, periodic=True)]))


def grip_loft(inset: float) -> Part:
    outline = grip_outline_px()
    sections = [
        grip_section(station, smoothed_grip_extent_px(outline, station), smooth_interpolation(GRIP_HALF_WIDTH_BY_STATION, station) - inset)
        for station in GRIP_STATIONS_PX
    ]
    return Part() + loft(sections)


def grip_floor() -> Part:
    outline = grip_outline_px()
    (origin_px, origin_py), (axis_px, axis_py) = GRIP_FRAME_ORIGIN_PX, GRIP_AXIS_PX
    lowest = max((px - origin_px) * axis_px + (py - origin_py) * axis_py for px, py in outline)
    extent = grip_extent_px(outline, (GRIP_FLOOR_STATION_PX + lowest) / 2)
    faces = [grip_section(station, extent, GRIP_HALF_WIDTH + 0.2) for station in (GRIP_FLOOR_STATION_PX, lowest - 0.3)]
    plate = Part() + loft(faces, ruled=True)
    rims = [edge for edge in plate.edges() if edge.length > 40.0]
    return soften(plate, 1.0, rims)


def grip_serrations() -> Part:
    outline = grip_outline_px()
    (origin_px, origin_py), (axis_px, axis_py) = GRIP_FRAME_ORIGIN_PX, GRIP_AXIS_PX
    pitch_px = GRIP_SERRATION_PITCH / left_len(1)
    grooves = Part()
    for strap, (first, last) in enumerate(GRIP_SERRATED_STATIONS_PX):
        for index in range(int((last - first) / pitch_px) + 1):
            station = first + index * pitch_px
            across = smoothed_grip_extent_px(outline, station)[strap]
            x, z = left(origin_px + axis_px * station + axis_py * across, origin_py + axis_py * station - axis_px * across)
            grooves += cylinder_y(1.05, -9.0, 9.0, x, z)
    return grooves


def grip_panel_outline() -> Sketch:
    return outline(*(Corner(left_path(point)[0], radius) for point, radius in GRIP_PANEL_CORNERS_PX))


def pistol_grip() -> Part:
    grip = (grip_loft(0.0) + grip_floor()) & side_solid(grip_zone(GRIP_SEAM_CLEARANCE_PX), -40.0, 40.0)
    panel_recess = side_solid(grip_panel_outline(), -40.0, 40.0) - grip_loft(GRIP_PANEL_DEPTH)
    return grip + grip_lip(0.0) - panel_recess - grip_serrations()


def trigger() -> Part:
    front = Spline(*left_path(*TRIGGER_FRONT_PX))
    rear = Spline(*left_path(*TRIGGER_REAR_PX))
    tip = Line(front @ 1, rear @ 0)
    root = Line(rear @ 1, front @ 0)
    blade = side_solid(Sketch([Face(Wire([front, tip, rear, root]))]), -3.5, 3.5)
    return soften(blade, 1.4, face_perimeter_edges(blade))


def takedown_pin(xz: tuple[float, float], half_span: float) -> Part:
    x, z = xz
    shaft = cylinder_y(PIN_RADIUS, -half_span, half_span, x, z)
    head = cylinder_y(5.0, -half_span - 2.2, -half_span, x, z)
    head = soften(head, 1.6, head.edges().group_by(Axis.Y)[0])
    tail = cylinder_y(PIN_RADIUS, half_span, half_span + 0.8, x, z)
    tail = soften(tail, 0.6, tail.edges().group_by(Axis.Y)[-1])
    detent_groove = cylinder_y(PIN_RADIUS + 0.2, half_span - 6.0, half_span - 5.0, x, z) - cylinder_y(PIN_RADIUS - 0.5, half_span - 6.5, half_span - 4.5, x, z)
    return shaft + head + tail - detent_groove


def selector_lever(side: int) -> Part:
    x, z = SELECTOR_XZ
    upper = Spline(*[(x + dx, z + dz) for dx, dz in SELECTOR_HALF_OUTLINE])
    lower = Spline(*[(x + dx, z - dz) for dx, dz in reversed(SELECTOR_HALF_OUTLINE)])
    y_seat, y_face = side * LOWER_HALF_WIDTH, side * (LOWER_HALF_WIDTH + 3.0)
    outer = -1 if side > 0 else 0
    lever = side_solid(Sketch([Face(Wire([upper, lower]))]), y_seat, y_face)
    lever = soften(lever, 0.7, lever.edges().group_by(Axis.Y)[outer])
    crown = side_solid(Pos(x, z) * Circle(4.7), y_face - side * 0.6, y_face + side * 0.7)
    crown = soften(crown, 0.6, crown.edges().group_by(Axis.Y)[outer])
    return lever + crown


def selector_axle() -> Part:
    x, z = SELECTOR_XZ
    return cylinder_y(3.9, -LOWER_HALF_WIDTH, LOWER_HALF_WIDTH, x, z)


def bolt_catch() -> Part:
    y_inner = UPPER_HALF_WIDTH + 0.3
    paddle_x0, paddle_z0 = left(545, 130)
    paddle_x1, paddle_z1 = left(525, 106)
    paddle = side_solid(rounded_window(paddle_x0, paddle_z0, paddle_x1, paddle_z1, 4.5), y_inner, y_inner + 3.6)
    paddle = soften(paddle, 0.9, paddle.edges().group_by(Axis.Y)[-1])
    grooves = [
        side_solid(Pos((paddle_x0 + paddle_x1) / 2, paddle_z0 + 2.6 + 2.2 * index) * Rectangle(9.5, 0.9), y_inner + 3.0, y_inner + 5.0)
        for index in range(5)
    ]
    stem_x0, stem_z0 = left(541, 152)
    stem_x1, stem_z1 = left(531, 128)
    stem = side_solid(rounded_window(stem_x0, stem_z0, stem_x1, stem_z1, 1.2), y_inner, y_inner + 2.4)
    bridge_x0, bridge_z0 = left(541, 152)
    bridge_x1, bridge_z1 = left(531, 143)
    stem += side_solid(rounded_window(bridge_x0, bridge_z0, bridge_x1, bridge_z1, 1.0), CONTROL_BAY_HALF_WIDTH, y_inner + 2.4)
    foot_x0, foot_z0 = left(546, 153)
    foot_x1, foot_z1 = left(514, 146)
    foot = side_solid(rounded_window(foot_x0, foot_z0, foot_x1, foot_z1, 2.0), CONTROL_BAY_HALF_WIDTH, MAGWELL_HALF_WIDTH + 3.4)
    foot = soften(foot, 0.7, foot.edges().group_by(Axis.Y)[-1])
    return paddle + stem + foot - grooves


def bolt_release_right() -> Part:
    y_inner = -RELEASE_CHANNEL_HALF_WIDTH
    bar = side_solid(rounded_window(*right(664.5, 134.8), *right(747, 124.2), 0.9), y_inner, y_inner - 2.9)
    bar = soften(bar, 0.5, bar.edges().group_by(Axis.Y)[0])
    pad_outline = rounded_polygon(right_path((665.5, 134.2), (665.5, 124.8), (688.5, 124.8), (698, 134.2)), 0.8)
    pad = side_solid(pad_outline, y_inner - 2.0, y_inner - 4.0)
    pad = soften(pad, 0.4, pad.edges().group_by(Axis.Y)[0])
    pad -= diagonal_grooves(right(681, 129.5), 14.0, 1.5, y_inner - 3.5, y_inner - 6.0)
    return bar + pad


def magazine_release_button() -> Part:
    y_inner, y_face = -BUTTON_FLOOR_HALF_WIDTH, -(LOWER_HALF_WIDTH + 1.4)
    plate = side_solid(rounded_polygon(right_path(*BUTTON_OUTLINE_PX), 1.5), y_inner, y_face)
    plate = soften(plate, 0.5, plate.edges().group_by(Axis.Y)[0])
    screw_x, screw_z = right(709, 151)
    plate -= diagonal_grooves(right(709, 157), 12.0, 1.3, y_face + 0.45, y_face - 3.0)
    plate -= cylinder_y(2.3, y_face + 1.2, y_face - 3.0, screw_x, screw_z)
    screw = cylinder_y(1.9, y_face + 2.0, y_face + 0.1, screw_x, screw_z)
    return plate + soften(screw, 0.3, screw.edges().group_by(Axis.Y)[0])


def magazine_release_lever() -> Part:
    y_inner = MAGWELL_HALF_WIDTH
    bar_x0, bar_z0 = left(530, 174.5)
    bar_x1, bar_z1 = left(480.5, 163.3)
    bar = side_solid(rounded_window(bar_x0, bar_z0, bar_x1, bar_z1, 3.1), y_inner, y_inner + 1.9)
    bar = soften(bar, 0.6, bar.edges().group_by(Axis.Y)[-1])
    block = side_solid(rounded_window(*left(546, 177.5), *left(516.5, 160.5), 1.8), CONTROL_BAY_HALF_WIDTH, y_inner + 4.2)
    block = soften(block, 1.0, block.edges().group_by(Axis.Y)[-1])
    pad = side_solid(rounded_window(*left(549.5, 181), *left(536.5, 160.5), 2.6), CONTROL_BAY_HALF_WIDTH, y_inner + 4.9)
    pad = soften(pad, 0.8, pad.edges().group_by(Axis.Y)[-1])
    pad_x, pad_z = left(543, 171)
    for index in range(-3, 4):
        pad -= Pos(pad_x + index * 1.0, y_inner + 5.0, pad_z) * Box(0.42, 0.9, 20.0)
    return bar + block + pad


def magazine_guide(samples: int = 24) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    guide = Spline(*[(px, py) for px, py in MAGAZINE_CHANNEL_PX])
    stations = []
    for index in range(samples + 1):
        point, tangent = guide.position_at(index / samples), guide.tangent_at(index / samples)
        stations.append(((point.X, point.Y), (tangent.Y, -tangent.X)))
    return stations


def magazine_channel(shift_px: float, width_px: float, first_py: float, last_py: float):
    near, far = [], []
    for (px, py), (nx, ny) in magazine_guide():
        if first_py <= py <= last_py:
            near.append(right(px + nx * (shift_px - width_px / 2), py + ny * (shift_px - width_px / 2)))
            far.append(right(px + nx * (shift_px + width_px / 2), py + ny * (shift_px + width_px / 2)))
    end_x, end_z = (near[-1][0] + far[-1][0]) / 2, (near[-1][1] + far[-1][1]) / 2
    channel = outline(Curve(tuple(near)), Curve(tuple(reversed(far))))
    return channel + Pos(end_x, end_z) * Circle(right_len(width_px) / 2)


def magazine_dimple_centers() -> list[tuple[float, float]]:
    guide = Spline(*[(px, py) for px, py in MAGAZINE_CHANNEL_PX])
    centers = []
    row_count = int(guide.length / (MAGAZINE_DIMPLE_PITCH_PX / 2))
    for row in range(row_count):
        fraction = row / row_count
        point, tangent = guide.position_at(fraction), guide.tangent_at(fraction)
        if not 236 < point.Y < 422:
            continue
        shifts = (-17.5, -11.4, -5.3, 5.0, 11.2) if row % 2 == 0 else (-14.4, -8.3, 8.1)
        for shift in shifts:
            centers.append(right(point.X + tangent.Y * shift, point.Y - tangent.X * shift))
    return centers


def magazine_edges(inset_px: float) -> tuple[Spline, Spline]:
    rear = Spline(*right_path(*((px + inset_px, py) for px, py in MAGAZINE_REAR_PX)))
    front = Spline(*right_path(*((px - inset_px, py) for px, py in MAGAZINE_FRONT_PX)))
    return rear, front


def between(rear: Spline, front: Spline) -> Sketch:
    return Sketch([Face(Wire([rear, Line(rear @ 1, front @ 1), front, Line(front @ 0, rear @ 0)]))])


def magazine_floorplate() -> Part:
    zone = Polygon(*right_path((790, 465), (880, 429.5), (890, 480), (790, 490)), align=None)
    half_width = MAGAZINE_HALF_WIDTH + MAGAZINE_FLOOR_FLARE
    plate = side_solid(with_minimum_radius(traced_outline("magazine_exposed") & zone, 1.0), -half_width, half_width)
    return soften(plate, 0.7, face_perimeter_edges(plate))


def magazine(dimpled: bool = True) -> Part:
    silhouette = between(*magazine_edges(0.0))
    body = side_solid(fillet(silhouette.vertices(), MAGAZINE_CORNER_RADIUS), -MAGAZINE_HALF_WIDTH, MAGAZINE_HALF_WIDTH)
    body = soften(body, 2.2, face_perimeter_edges(body))
    channels = [(-23.5, 4.4, 1.1, 436), (0.0, 3.6, 1.1, 427), (-36.0, 1.6, 0.6, 436), (-40.5, 1.6, 0.6, 436), (22.5, 1.4, 0.5, 427)]
    window = Polygon(*right_path((808, 452), (853, 433), (857, 438), (811, 457.5)), align=None)
    dimples = Sketch() + [Pos(x, z) * Circle(MAGAZINE_DIMPLE_RADIUS) for x, z in magazine_dimple_centers()]
    for side in (-1, 1):
        for shift_px, width_px, depth, last_py in channels:
            body -= side_solid(magazine_channel(shift_px, width_px, 226, last_py), side * (MAGAZINE_HALF_WIDTH - depth), side * 30.0)
        if dimpled:
            body -= side_solid(dimples, side * (MAGAZINE_HALF_WIDTH - 0.8), side * 30.0)
        body -= side_solid(window, side * (MAGAZINE_HALF_WIDTH - 0.2), side * 30.0)
    cavity_half_width = MAGAZINE_HALF_WIDTH - MAGAZINE_WALL
    cavity = side_solid(between(*magazine_edges(MAGAZINE_WALL / right_len(1))), -cavity_half_width, cavity_half_width)
    floor_half_width = MAGAZINE_HALF_WIDTH + MAGAZINE_FLOOR_FLARE
    floor_seat = side_solid(Polygon(*right_path((780, 468.4), (890, 425.0), (900, 500), (780, 500)), align=None), -floor_half_width, floor_half_width)
    return body - cavity - floor_seat


def qd_socket(x: float, z: float, side: int, y_surface: float) -> Part:
    ring = side_solid(Pos(x, z) * (Circle(6.6) - Circle(4.9)), side * (y_surface - 0.6), side * (y_surface + 0.5))
    return ring
