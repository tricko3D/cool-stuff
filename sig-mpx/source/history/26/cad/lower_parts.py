from math import atan2, degrees, hypot

from build123d import (
    Axis,
    Kind,
    offset,
    Box,
    Circle,
    Cylinder,
    Part,
    Polygon,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    SlotOverall,
    Sphere,
)

from refscale import (
    left,
    left_len,
    left_path,
    right,
    right_len,
    right_path,
    side_prism,
    resampled_outline,
    rounded_prism,
    side_solid,
    soften,
)
from traced import traced_holes, traced_outline
from upper_parts import UPPER_HALF_WIDTH, cylinder_x, cylinder_y, rounded_window

LOWER_HALF_WIDTH = 17.0
MAGWELL_HALF_WIDTH = 18.5
TOWER_HALF_WIDTH = 19.0
TRIGGER_GUARD_HALF_WIDTH = 6.5
GRIP_HALF_WIDTH = 15.5
GRIP_EDGE_RADIUS = 5.0
GRIP_CURVATURE_LIMIT = 8.0
GRIP_TANG_HALF_WIDTH = 9.0
TRIGGER_GUARD_THICKNESS = 3.0
MAGWELL_LIP = 1.2
MAGAZINE_HALF_WIDTH = 11.6
MAGAZINE_CLEARANCE = 0.45

PIVOT_PIN_XZ = (192.8, -27.2)
TAKEDOWN_PIN_XZ = (33.0, -22.3)
SELECTOR_XZ = (53.3, -34.0)
PIN_RADIUS = 3.2

LOWER_PROFILE_PX = (
    (430, 133.5), (758, 133.5), (758, 58), (768, 58), (790, 66), (790, 148), (765, 150), (735, 160),
    (712, 182), (700, 200), (655, 200), (658, 250), (640, 247), (600, 250), (545, 250), (538, 250),
    (538, 262), (535, 264), (480, 260), (440, 252), (421, 243), (428, 200), (432, 163), (420, 163),
    (403, 160), (398, 152), (409, 140),
)
MAGWELL_PROFILE_PX = (
    (432, 141), (546, 141), (546, 250), (538, 250), (538, 262), (535, 264), (480, 260), (440, 252),
    (421, 243), (428, 200), (432, 163),
)
TRIGGER_OPENING_PX = (
    (553, 215), (560, 198), (580, 192), (625, 192), (640, 200), (642, 215), (637, 232), (620, 243),
    (590, 246), (565, 240), (555, 228),
)
GRIP_PROFILE_PX = (
    (648, 199), (655, 245), (668, 285), (690, 330), (703, 356), (703, 372), (712, 376), (790, 338),
    (792, 326), (778, 285), (760, 240), (742, 212), (722, 192), (706, 189), (700, 199),
)
TRIGGER_PROFILE_PX = (
    (598, 186), (606, 186), (611, 200), (613, 215), (609, 228), (600, 238), (597, 235), (604, 225),
    (607, 213), (604, 201), (598, 194),
)
MAGAZINE_PROFILE_RIGHT_PX = ((708, 120), (775, 120), (812, 240), (868, 426), (800, 448), (742, 240))
MAGAZINE_WELL_RIGHT_PX = ((699, 100), (778, 100), (816, 252), (827, 290), (746, 290), (738, 252))


def face_perimeter_edges(part: Part):
    return part.edges().group_by(Axis.Y)[0] + part.edges().group_by(Axis.Y)[-1]


def lower_receiver() -> Part:
    outline = traced_outline("lower_receiver")
    guard_opening = traced_holes("lower_receiver")[0]
    magwell_zone = Polygon(*left_path((380, 141), (546, 141), (546, 290), (380, 290)), align=None)
    body = side_solid(outline, -LOWER_HALF_WIDTH, LOWER_HALF_WIDTH)
    magwell = side_solid(outline & magwell_zone, -MAGWELL_HALF_WIDTH, MAGWELL_HALF_WIDTH)
    magwell = soften(magwell, 1.6, face_perimeter_edges(magwell))
    tower = side_prism(left_path((758, 58), (768, 58), (790, 66), (790, 146), (758, 146)), 2 * TOWER_HALF_WIDTH)
    tower = soften(tower, 3.0, tower.edges().filter_by(Axis.X))
    solid = body + magwell + tower

    guard_zone = Polygon(*left_path((548, 194), (640, 194), (646, 215), (646, 262), (548, 262)), align=None)
    solid -= side_solid(guard_zone, -40.0, 40.0)
    guard_loop = resampled_outline(offset(guard_opening, TRIGGER_GUARD_THICKNESS, kind=Kind.ARC), 96) - guard_opening
    guard = side_solid(guard_loop, -TRIGGER_GUARD_HALF_WIDTH, TRIGGER_GUARD_HALF_WIDTH)
    solid += guard
    solid -= side_solid(guard_opening, -40.0, 40.0)
    solid -= side_prism(right_path(*MAGAZINE_WELL_RIGHT_PX), 2 * (MAGAZINE_HALF_WIDTH + MAGAZINE_CLEARANCE))

    fire_control_pocket = side_prism(left_path((560, 128), (700, 128), (700, 184), (560, 184)), 16.0)
    trigger_slot = side_prism(left_path((590, 178), (615, 178), (615, 204), (590, 204)), 8.0)
    solid -= fire_control_pocket + trigger_slot

    panel_outer = Polygon(*left_path((434, 170), (540, 170), (540, 247), (482, 254), (444, 247), (428, 238), (433, 200)), align=None)
    panel_line = panel_outer - offset(panel_outer, -0.7)
    for side in (-1, 1):
        solid -= side_solid(panel_line, side * (MAGWELL_HALF_WIDTH - 0.45), side * (MAGWELL_HALF_WIDTH + 1.0))

    lip_zone = Polygon(*left_path((380, 240), (546, 240), (546, 290), (380, 290)), align=None)
    lip = side_solid(outline & lip_zone, -(MAGWELL_HALF_WIDTH + MAGWELL_LIP), MAGWELL_HALF_WIDTH + MAGWELL_LIP)
    solid += soften(lip, 0.8, face_perimeter_edges(lip))
    for index in range(6):
        rib_x, rib_z = left(436 - 0.35 * index, 188 + 7.2 * index)
        for side in (-1, 1):
            solid += side_solid(Pos(rib_x, rib_z) * RectangleRounded(5.5, 1.5, 0.5), side * (MAGWELL_HALF_WIDTH - 0.3), side * (MAGWELL_HALF_WIDTH + 0.7))

    medallion_x, medallion_z = left(471, 208)
    for side in (-1, 1):
        ring = Pos(medallion_x, medallion_z) * (Circle(12.0) - Circle(10.6))
        solid -= side_solid(ring, side * (MAGWELL_HALF_WIDTH - 0.5), side * (MAGWELL_HALF_WIDTH + 1.0))

    for x, z in (PIVOT_PIN_XZ, TAKEDOWN_PIN_XZ):
        solid -= cylinder_y(PIN_RADIUS + 0.05, -40, 40, x, z)
    solid -= cylinder_y(4.0, -40, 40, *SELECTOR_XZ)

    mag_button_x, mag_button_z = right(709, 157)
    solid -= side_solid(
        Pos(mag_button_x, mag_button_z) * RectangleRounded(right_len(20), right_len(38), 4.5),
        -(LOWER_HALF_WIDTH - 1.5),
        -40.0,
    )
    return solid


def pistol_grip() -> Part:
    outline = traced_outline("pistol_grip")
    handle = rounded_prism(outline, GRIP_HALF_WIDTH, GRIP_EDGE_RADIUS, GRIP_CURVATURE_LIMIT)
    floor_zone = Polygon(*left_path((690, 364), (796, 314), (800, 400), (690, 400)), align=None)
    floor = side_solid(outline & floor_zone, -(GRIP_HALF_WIDTH - 0.6), GRIP_HALF_WIDTH - 0.6)
    floor = soften(floor, 1.2, face_perimeter_edges(floor))
    collar_zone = Polygon(*left_path((640, 190), (712, 190), (724, 222), (640, 222)), align=None)
    collar = side_solid(outline & collar_zone, -(GRIP_HALF_WIDTH - 1.0), GRIP_HALF_WIDTH - 1.0)
    tang_zone = Polygon(*left_path((700, 140), (800, 140), (800, 206), (712, 206)), align=None)
    tang = side_solid(outline & tang_zone, -GRIP_TANG_HALF_WIDTH, GRIP_TANG_HALF_WIDTH)
    return handle + floor + collar + tang


def trigger() -> Part:
    blade = side_prism(left_path(*TRIGGER_PROFILE_PX), 7.0)
    return soften(blade, 1.2, blade.edges().filter_by(Axis.Y))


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
    y_inner = side * LOWER_HALF_WIDTH
    y_outer = side * (LOWER_HALF_WIDTH + 4.2)
    hub = side_solid(Pos(x, z) * Circle(5.6), y_inner, y_outer)
    lever_shape = Polygon(
        (x + 7.5, z), (x + 3.0, z + 4.6), (x - 14.0, z + 3.2), (x - 21.0, z + 2.0), (x - 21.0, z - 2.0), (x - 14.0, z - 3.2), (x + 3.0, z - 4.6),
        align=None,
    )
    lever = side_solid(lever_shape, y_inner + side * 1.2, y_outer + side * 1.6)
    lever = soften(lever, 0.8, lever.edges().filter_by(Axis.Y))
    serrations = [
        side_solid(Pos(x - 9.0 - 2.4 * index, z) * Rectangle(0.9, 12.0), y_outer + side * 1.1, y_outer + side * 3.0)
        for index in range(5)
    ]
    return hub + lever - serrations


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
    stem += side_solid(rounded_window(bridge_x0, bridge_z0, bridge_x1, bridge_z1, 1.0), MAGWELL_HALF_WIDTH, y_inner + 2.4)
    foot_x0, foot_z0 = left(545, 152)
    foot_x1, foot_z1 = left(508, 143)
    foot = side_solid(rounded_window(foot_x0, foot_z0, foot_x1, foot_z1, 2.0), MAGWELL_HALF_WIDTH, MAGWELL_HALF_WIDTH + 3.4)
    foot = soften(foot, 0.7, foot.edges().group_by(Axis.Y)[-1])
    return paddle + stem + foot - grooves


def bolt_release_right() -> Part:
    x0, z0 = right(665, 134)
    x1, z1 = right(742, 122.5)
    y_inner = -MAGWELL_HALF_WIDTH
    bar = side_solid(rounded_window(x0, z0, x1, z1, 1.6), y_inner, y_inner - 3.2)
    bar = soften(bar, 0.7, bar.edges().group_by(Axis.Y)[0])
    standoff_x1 = right(692, 0)[0]
    standoff = side_solid(rounded_window(x0, z0, standoff_x1, z1, 1.0), -LOWER_HALF_WIDTH, y_inner - 1.0)
    pad_x0, pad_z0 = right(700, 135)
    pad_x1, pad_z1 = right(742, 122)
    pad = side_solid(rounded_window(pad_x0, pad_z0, pad_x1, pad_z1, 1.8), y_inner - 2.6, y_inner - 4.6)
    return bar + standoff + pad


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
    pivot = side_solid(Pos(pivot_x, pivot_z) * RectangleRounded(left_len(10), left_len(20), 2.0), MAGWELL_HALF_WIDTH, y_inner + 2.2)
    return bar + knob + pivot


def magazine() -> Part:
    hidden = Polygon(*right_path((708, 120), (775, 120), (812, 240), (822, 275), (750, 275), (742, 240)), align=None)
    body = side_solid(traced_outline("magazine_exposed"), -MAGAZINE_HALF_WIDTH, MAGAZINE_HALF_WIDTH)
    body += side_solid(hidden, -MAGAZINE_HALF_WIDTH, MAGAZINE_HALF_WIDTH)
    body = soften(body, 2.2, face_perimeter_edges(body))
    direction_x = right(868, 426)[0] - right(812, 240)[0]
    direction_z = right(868, 426)[1] - right(812, 240)[1]
    angle = degrees(atan2(direction_z, direction_x))
    for offset_px in (-12.0, 12.0):
        center_x, center_z = right(803 + offset_px, 340)
        rib = Pos(center_x, center_z) * SlotOverall(hypot(direction_x, direction_z) * 0.9, 2.2, rotation=angle)
        for side in (-1, 1):
            body -= side_solid(rib, side * (MAGAZINE_HALF_WIDTH - 0.6), side * (MAGAZINE_HALF_WIDTH + 2.0))
    return body


def qd_socket(x: float, z: float, side: int, y_surface: float) -> Part:
    ring = side_solid(Pos(x, z) * (Circle(6.6) - Circle(4.9)), side * (y_surface - 0.6), side * (y_surface + 0.5))
    return ring
