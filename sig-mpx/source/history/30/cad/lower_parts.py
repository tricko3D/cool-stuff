from math import copysign, cos, hypot, radians, sin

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
    bevel,
    curvature_limited,
    side_solid,
    soften,
)
from traced import traced_holes, traced_outline
from upper_parts import LEFT_SCALLOP_PX, RIGHT_SCALLOP_PX, UPPER_HALF_WIDTH, cylinder_x, cylinder_y, rounded_window, scallop_cutter

LOWER_HALF_WIDTH = 16.2
CONTROL_BAY_HALF_WIDTH = 14.4
MAGWELL_HALF_WIDTH = 18.5
TOWER_HALF_WIDTH = 20.4
TRIGGER_GUARD_HALF_WIDTH = 7.0
GRIP_HALF_WIDTH = 15.5
GRIP_SEAM_PX = ((694.6, 193.6), (695.6, 189.0), (698.4, 182.0), (703.4, 174.2), (710.6, 167.2), (720.0, 161.4), (730.0, 158.0), (742.4, 156.2))
GRIP_SEAM_CLEARANCE_PX = 0.22
GRIP_FRAME_ORIGIN_PX = (642.0, 194.0)
GRIP_AXIS_PX = (0.4266, 0.9045)
GRIP_STATIONS_PX = (-1.0, 6.0, 13.0, 20.0, 28.0, 36.0, 44.0, 52.0, 60.0, 70.0, 82.0, 96.0, 112.0, 130.0, 150.0, 175.0)
GRIP_HALF_WIDTH_BY_STATION = ((-1.0, 13.9), (18.0, 13.7), (38.0, 12.9), (66.0, 15.3), (90.0, 15.5), (135.0, 14.9), (175.0, 15.2))
GRIP_SECTION_EXPONENT = 3.0
GRIP_PANEL_DEPTH = 0.6
GRIP_CURVATURE_LIMIT = 8.0
MAGWELL_LIP = 1.6
MAGWELL_FRONT_RADIUS = 6.0
RELEASE_CHANNEL_HALF_WIDTH = 16.6
MAGAZINE_HALF_WIDTH = 11.6
MAGAZINE_CLEARANCE = 0.45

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
GRIP_PANEL_PX = (
    (680, 257), (684, 250), (712, 240), (731, 263), (749, 291), (756, 316), (756, 330), (724, 344), (716, 343), (709, 335),
)
GRIP_SERRATION_PITCH = 3.5
MAGAZINE_WELL_RIGHT_PX = ((699, 100), (778, 100), (816, 252), (827, 290), (746, 290), (738, 252))


def face_perimeter_edges(part: Part):
    return part.edges().group_by(Axis.Y)[0] + part.edges().group_by(Axis.Y)[-1]


def tower() -> Part:
    center_px, center_py = TOWER_ARC_CENTER_PX
    front_arc = [
        (center_px + TOWER_ARC_RADIUS_PX * cos(radians(angle)), center_py + TOWER_ARC_RADIUS_PX * sin(radians(angle)))
        for angle in range(0, 90, 6)
    ]
    front_px = [(750.4, 57.6), *front_arc, (center_px, 134.2)]
    profile = left_path(*front_px, (center_px, 146), (773, 146), (773, 67), (771, 66.5), (760, 58.5))
    block = side_prism(profile, 2 * TOWER_HALF_WIDTH)
    top_edges = [edge for edge in block.edges().filter_by(Axis.Y, reverse=True) if edge.center().Z > left(0, 68)[1]]
    block = soften(block, 5.0, top_edges)
    return block - scallop_cutter(LEFT_SCALLOP_PX, 1) - scallop_cutter(RIGHT_SCALLOP_PX, -1)


def outer_layer(outline, zone_path, side: int, half_width: float) -> Part:
    return side_solid(outline & Polygon(*zone_path, align=None), side * 8.0, side * half_width)


def fire_control_pins() -> Part:
    grooves = Part()
    for side, view, positions in ((1, left, ((567, 161), (606, 175))), (-1, right, ((675, 142), (639, 156)))):
        for px, py in positions:
            x, z = view(px, py)
            grooves += side_solid(Pos(x, z) * (Circle(2.0) - Circle(1.6)), side * (LOWER_HALF_WIDTH - 0.5), side * (LOWER_HALF_WIDTH + 1.0))
    return grooves


def control_bays() -> Part:
    left_bay = rounded_window(*left(553, 190.5), *left(506, 142.0), 2.2)
    release_channel = Polygon(*right_path((661, 122.3), (749, 122.3), (749, 137), (661, 137)), align=None)
    release_pin_x, release_pin_z = right(783, 136)
    return (
        side_solid(left_bay, CONTROL_BAY_HALF_WIDTH, 40.0)
        + side_solid(release_channel, -RELEASE_CHANNEL_HALF_WIDTH, -40.0)
        + cylinder_y(0.9, -40.0, -(MAGWELL_HALF_WIDTH - 1.5), release_pin_x, release_pin_z)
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
    return side_solid(Polygon(*left_tab, align=None), 10.0, LOWER_HALF_WIDTH) + side_solid(Polygon(*right_tab, align=None), -10.0, -LOWER_HALF_WIDTH)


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


def lower_receiver() -> Part:
    outline = lower_outline()
    guard_opening = traced_holes("lower_receiver")[0]
    solid = side_solid(outline, -LOWER_HALF_WIDTH, LOWER_HALF_WIDTH)
    guard_zone = Polygon(*left_path((533, 193), (641.5, 193), (641.5, 270), (533, 270)), align=None)
    guard_underside = Spline(*left_path(*GUARD_UNDERSIDE_PX))
    guard_outline = [guard_underside.position_at(index / 48) for index in range(49)]
    guard_shape = Polygon(*left_path((641.5, 193), (532, 193)), *[(point.X, point.Y) for point in guard_outline], align=None)
    solid -= side_solid(guard_zone, -40.0, 40.0)

    rear_step = left_path((683, 193), (687, 182), (692, 172), (700, 162), (712, 153), (728, 147), (800, 146.5), (800, 180), (742, 200))
    top_strip = {1: left_path((556, 135), (749, 135), (749, 145.5), (556, 145.5)), -1: right_path((505, 118), (655, 118), (655, 129), (505, 129))}
    for side in (-1, 1):
        solid -= side_solid(Polygon(*rear_step, align=None), side * (LOWER_HALF_WIDTH - 1.2), side * 40.0)
        solid -= side_solid(Polygon(*top_strip[side], align=None), side * (LOWER_HALF_WIDTH - 0.8), side * 40.0)
        solid += side_solid(Pos(*TAKEDOWN_PIN_XZ) * Circle(5.2), side * 10.0, side * (LOWER_HALF_WIDTH + (0.6 if side > 0 else 0.0)))
        solid += side_solid(Pos(*PIVOT_PIN_XZ) * Circle(5.9), side * 10.0, side * MAGWELL_HALF_WIDTH)
    solid += outer_layer(outline, left_path(*MAGWELL_PLATE_LEFT_PX), 1, MAGWELL_HALF_WIDTH)
    solid += outer_layer(outline, left_path(*MAGWELL_SHELF_LEFT_PX), 1, MAGWELL_HALF_WIDTH)
    solid += outer_layer(outline, right_path(*MAGWELL_PLATE_RIGHT_PX), -1, MAGWELL_HALF_WIDTH)
    solid += outer_layer(outline, right_path(*MAGWELL_SHELF_RIGHT_PX), -1, MAGWELL_HALF_WIDTH)
    for side in (-1, 1):
        solid += outer_layer(outline, left_path(*MAGWELL_LIP_PX), side, MAGWELL_HALF_WIDTH + MAGWELL_LIP)

    lip_rims = [
        edge
        for edge in solid.edges()
        if abs(abs(edge.center().Y) - MAGWELL_HALF_WIDTH - MAGWELL_LIP) < 0.05
        and edge.length > 8.0
        and edge.center().Z > left(0, 257)[1]
    ]
    solid = bevel(solid, MAGWELL_LIP * 0.9, lip_rims)
    solid -= magwell_front_corners()

    solid -= control_bays()
    solid += selector_stops() + takedown_tabs()
    solid += tower()
    guard = side_solid(guard_shape - guard_opening, -TRIGGER_GUARD_HALF_WIDTH, TRIGGER_GUARD_HALF_WIDTH)
    solid += guard

    fire_control_pocket = side_prism(left_path((560, 128), (700, 128), (700, 184), (560, 184)), 16.0)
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

    button_x, button_z = right(709, 157)
    thumb_relief = Pos(button_x, button_z) * Circle(right_len(17)) & Pos(button_x + 10.0, button_z) * Rectangle(20.0, 40.0)
    solid -= side_solid(thumb_relief, -(LOWER_HALF_WIDTH - 0.9), -(LOWER_HALF_WIDTH + 0.6))
    solid -= side_solid(
        Pos(button_x, button_z) * RectangleRounded(right_len(20), right_len(38), 4.5),
        -(LOWER_HALF_WIDTH - 1.5),
        -40.0,
    )
    return solid


def grip_handle_outline():
    below_horn = Polygon(*left_path((630, 197), (725, 197), (830, 205), (830, 400), (630, 400)), align=None)
    return traced_outline("pistol_grip") & below_horn


def grip_serrations() -> Part:
    wire = curvature_limited(grip_handle_outline(), GRIP_CURVATURE_LIMIT).faces()[0].outer_wire()
    count = int(wire.length / GRIP_SERRATION_PITCH)
    grooves = Part()
    split_front, split_rear = left(690, 262), left(745, 262)
    for index in range(count):
        point = wire.position_at(index / count)
        x, z = point.X, point.Z if abs(point.Z) > 1e-6 else point.Y
        depth_fraction = (split_front[1] - z) / left_len(100)
        mid_x = (split_front[0] + split_rear[0]) / 2 - depth_fraction * left_len(38)
        front = x > mid_x and left(0, 346)[1] < z < left(0, 264)[1]
        rear = x < mid_x and left(0, 318)[1] < z < left(0, 228)[1]
        if front or rear:
            grooves += cylinder_y(0.95, -9.0, 9.0, x, z)
    return grooves


def grip_zone(clearance_px: float):
    seam = Spline(*GRIP_SEAM_PX)
    curve = []
    for index in range(41):
        point, tangent = seam.position_at(index / 40), seam.tangent_at(index / 40)
        curve.append((point.X - tangent.Y * clearance_px, point.Y + tangent.X * clearance_px))
    front_px, flat_py = 641.5 + clearance_px, 193.6 + clearance_px
    corners = [(front_px, 420.0), (front_px, flat_py), (curve[0][0], flat_py), *curve[1:], (760.0, 156.4), (860.0, 200.0), (860.0, 420.0)]
    return Polygon(*left_path(*corners), align=None)


def seam_filler():
    band = [(641.0, 190.5), (691.0, 190.5), (694.0, 181.0), (699.0, 172.5), (707.0, 165.0), (718.0, 158.6), (729.0, 155.0), (741.2, 153.6)]
    band += [(741.2, 160.0), (731.0, 161.5), (721.0, 165.0), (713.0, 170.5), (706.0, 177.5), (701.0, 185.0), (698.0, 197.0), (641.0, 197.0)]
    return Polygon(*left_path(*band), align=None)


def lower_outline():
    return (traced_outline("lower_receiver") + seam_filler()) - grip_zone(0.0)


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
    front_wall = (641.2 - origin_px - axis_px * station) / axis_py
    rear_wall = (741.4 - origin_px - axis_px * station) / axis_py
    front = min(crossings) if station > 48.0 else front_wall
    rear = max(crossings) if station > 12.0 else rear_wall
    return front, rear


def grip_loft(inset: float) -> Part:
    outline = grip_outline_px()
    (origin_px, origin_py), (axis_px, axis_py) = GRIP_FRAME_ORIGIN_PX, GRIP_AXIS_PX
    sections = []
    for station in GRIP_STATIONS_PX:
        front, rear = grip_extent_px(outline, station)
        half_width = smooth_interpolation(GRIP_HALF_WIDTH_BY_STATION, station) - inset
        middle, reach = (front + rear) / 2, (rear - front) / 2
        ring = []
        for index in range(36):
            angle = radians(index * 10)
            across = middle + reach * copysign(abs(cos(angle)) ** (2 / GRIP_SECTION_EXPONENT), cos(angle))
            y = half_width * copysign(abs(sin(angle)) ** (2 / GRIP_SECTION_EXPONENT), sin(angle))
            x, z = left(origin_px + axis_px * station + axis_py * across, origin_py + axis_py * station - axis_px * across)
            ring.append((x, y, z))
        sections.append(Face(Wire([Spline(*ring, periodic=True)])))
    return Part() + loft(sections)


def pistol_grip() -> Part:
    outline = traced_outline("pistol_grip")
    floor_zone = Polygon(*left_path((690, 364), (796, 314), (800, 400), (690, 400)), align=None)
    floor = side_solid(outline & floor_zone, -(GRIP_HALF_WIDTH - 0.3), GRIP_HALF_WIDTH - 0.3)
    floor = soften(floor, 1.2, face_perimeter_edges(floor))
    grip = (grip_loft(0.0) + floor) & side_solid(grip_zone(GRIP_SEAM_CLEARANCE_PX), -40.0, 40.0)
    panel = Polygon(*left_path(*GRIP_PANEL_PX), align=None)
    panel_recess = side_solid(panel, -40.0, 40.0) - grip_loft(GRIP_PANEL_DEPTH)
    return grip - panel_recess - grip_serrations()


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
    y_seat = side * LOWER_HALF_WIDTH
    y_face = side * (LOWER_HALF_WIDTH + 3.4)
    head_outline = Pos(x, z) * Circle(5.7) + Polygon((x + 9.4, z), (x + 2.6, z + 5.0), (x + 2.6, z - 5.0), align=None)
    head = side_solid(head_outline, y_seat, y_face)
    head = soften(head, 0.6, head.edges().group_by(Axis.Y)[-1 if side > 0 else 0])
    tail_outline = Polygon((x, z + 3.0), (x - 18.0, z + 1.7), (x - 19.4, z), (x - 18.0, z - 1.7), (x, z - 3.0), align=None)
    tail = side_solid(tail_outline, y_seat, y_face - side * 0.9)
    tail = soften(tail, 0.5, tail.edges().group_by(Axis.Y)[-1 if side > 0 else 0])
    thumb_bar = side_solid(Pos(x + 1.0, z) * RectangleRounded(3.0, 10.4, 0.6), y_face - side * 0.5, y_face + side * 1.0)
    return head + tail + thumb_bar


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
    x0, z0 = right(665, 134)
    x1, z1 = right(742, 122.5)
    y_inner = -RELEASE_CHANNEL_HALF_WIDTH
    bar = side_solid(rounded_window(x0, z0, x1, z1, 1.6), y_inner, y_inner - 3.2)
    bar = soften(bar, 0.7, bar.edges().group_by(Axis.Y)[0])
    pad_x0, pad_z0 = right(700, 135)
    pad_x1, pad_z1 = right(742, 122)
    pad = side_solid(rounded_window(pad_x0, pad_z0, pad_x1, pad_z1, 1.8), y_inner - 2.6, y_inner - 4.6)
    return bar + pad


def magazine_release_button() -> Part:
    x, z = right(709, 157)
    y_inner = -(LOWER_HALF_WIDTH - 1.5)
    button = side_solid(Pos(x, z) * RectangleRounded(right_len(17.5), right_len(35), 4.0), y_inner, y_inner - 3.6)
    button = soften(button, 0.8, button.edges().group_by(Axis.Y)[0])
    grooves = [
        side_solid(Pos(x, z - 8.0 + 2.0 * index) * Rectangle(right_len(13), 0.8), y_inner - 3.1, y_inner - 5.0)
        for index in range(9)
    ]
    return button - grooves


def magazine_release_lever() -> Part:
    y_inner = MAGWELL_HALF_WIDTH
    bar_x0, bar_z0 = left(522, 169)
    bar_x1, bar_z1 = left(481, 159.5)
    bar = side_solid(rounded_window(bar_x0, bar_z0, bar_x1, bar_z1, 2.4), y_inner, y_inner + 2.6)
    bar = soften(bar, 0.6, bar.edges().group_by(Axis.Y)[-1])
    knob_x0 = left(541, 0)[0]
    knob_x1 = left(517, 0)[0]
    knob_z = left(0, 164.5)[1]
    knob = cylinder_x(4.6, knob_x0, knob_x1, y_inner + 4.7, knob_z)
    knob = soften(knob, 0.8, knob.edges().filter_by(Axis.X, reverse=True))
    pivot_x, pivot_z = left(539.5, 166)
    pivot = side_solid(Pos(pivot_x, pivot_z) * RectangleRounded(left_len(10), left_len(20), 2.0), CONTROL_BAY_HALF_WIDTH, y_inner + 2.2)
    return bar + knob + pivot


def magazine_guide(samples: int = 60) -> list[tuple[tuple[float, float], tuple[float, float]]]:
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
    return Polygon(*near, *reversed(far), align=None) + Pos(end_x, end_z) * Circle(right_len(width_px) / 2)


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


def magazine() -> Part:
    exposed = traced_outline("magazine_exposed")
    rear_edge, front_edge = Spline(*right_path(*MAGAZINE_REAR_PX)), Spline(*right_path(*MAGAZINE_FRONT_PX))
    outline = Sketch([Face(Wire([rear_edge, Line(rear_edge @ 1, front_edge @ 1), front_edge, Line(front_edge @ 0, rear_edge @ 0)]))])
    body = side_solid(outline, -MAGAZINE_HALF_WIDTH, MAGAZINE_HALF_WIDTH)
    body = soften(body, 2.2, face_perimeter_edges(body))
    floor_zone = Polygon(*right_path((790, 465), (880, 429.5), (890, 480), (790, 490)), align=None)
    floor = side_solid(exposed & floor_zone, -(MAGAZINE_HALF_WIDTH + MAGAZINE_FLOOR_FLARE), MAGAZINE_HALF_WIDTH + MAGAZINE_FLOOR_FLARE)
    body += soften(floor, 0.8, face_perimeter_edges(floor))

    channels = [(-23.5, 4.4, 1.1, 436), (0.0, 3.6, 1.1, 427), (-36.0, 1.6, 0.6, 436), (-40.5, 1.6, 0.6, 436), (22.5, 1.4, 0.5, 427)]
    window = Polygon(*right_path((808, 452), (853, 433), (857, 438), (811, 457.5)), align=None)
    dimples = Sketch() + [Pos(x, z) * Circle(MAGAZINE_DIMPLE_RADIUS) for x, z in magazine_dimple_centers()]
    for side in (-1, 1):
        for shift_px, width_px, depth, last_py in channels:
            body -= side_solid(magazine_channel(shift_px, width_px, 226, last_py), side * (MAGAZINE_HALF_WIDTH - depth), side * 30.0)
        body -= side_solid(dimples, side * (MAGAZINE_HALF_WIDTH - 0.8), side * 30.0)
        body -= side_solid(window, side * (MAGAZINE_HALF_WIDTH - 0.2), side * 30.0)
    return body


def qd_socket(x: float, z: float, side: int, y_surface: float) -> Part:
    ring = side_solid(Pos(x, z) * (Circle(6.6) - Circle(4.9)), side * (y_surface - 0.6), side * (y_surface + 0.5))
    return ring
