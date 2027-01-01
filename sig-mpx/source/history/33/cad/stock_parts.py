from math import atan2, degrees, hypot

from build123d import Axis, Box, Circle, Cylinder, Part, Plane, Polygon, Pos, Rectangle, SlotOverall, extrude

from outline import rounded_polygon, with_minimum_radius
from refscale import left, left_len, left_path, lift, right, side_prism, side_solid, soften
from traced import traced_holes, traced_outline
from upper_parts import cylinder_x, cylinder_y, rounded_window

STOCK_HALF_WIDTH = 14.05
STOCK_WEB_HALF_WIDTH = 12.4
STRUT_HALF_WIDTH = 9.6
STRUT_WEB_HALF_WIDTH = 4.5
STRUT_CLEARANCE = 0.4
HINGE_PLATE_HALF_WIDTH = 13.5
HINGE_AXIS_X = left(801.5, 0)[0]
HINGE_AXIS_Y = 13.4
HINGE_BARREL_RADIUS = 6.4
HINGE_PIN_RADIUS = 4.0

REAR_POST_PX = (
    (1108, 109), (1122, 116), (1167, 163), (1169, 200), (1152, 214), (1147, 223), (1133, 233), (1100, 255), (1100, 300),
    (1200, 300), (1200, 60), (1108, 60),
)
STOCK_TUBE_PX = ((951, 68), (953.5, 66), (957, 65.5), (1183, 65), (1183, 119.5), (956, 119.5), (952.5, 118), (951, 115))
FORWARD_LEVER_PX = ((985, 120.5), (1016, 120.5), (1056, 160), (1010, 175))
CHEEK_PADS_PX = (
    ((1031, 126), (1061, 126), (1093, 156), (1062, 156)),
    ((1074, 124), (1111, 124), (1160, 172), (1157, 198), (1151, 198), (1114, 158), (1106, 153)),
)
STOCK_SLOT_MARKS_PX = (
    ((1003, 91), (1037, 91), (1044, 99), (1011, 99)),
    ((1134, 91), (1168, 91), (1175, 99), (1142, 99)),
)
QD_POCKET_PX = ((1140, 109), (1172, 109), (1178, 115), (1177, 143), (1171, 151), (1162, 150), (1136, 121), (1135, 113))
STRUT_RIB_LINES_PX = (((1083, 170), (1131, 220)), ((1090, 170), (1137, 219)))


def face_perimeter_edges(part: Part):
    return part.edges().group_by(Axis.Y)[0] + part.edges().group_by(Axis.Y)[-1]


def rounded_end_envelope(top_px: float, bottom_px: float, half_width: float) -> Part:
    top, bottom = left(0, top_px)[1], left(0, bottom_px)[1]
    capsule = Pos(0, (top + bottom) / 2) * SlotOverall(top - bottom, 2 * half_width, rotation=90)
    return extrude(Plane.YZ.offset(-300.0) * capsule, amount=220.0, dir=(1, 0, 0))


def hinge_ear(top_px: float, bottom_px: float) -> Part:
    root_x = left(785, 0)[0]
    z_top, z_bottom = left(0, top_px)[1], left(0, bottom_px)[1]
    outline = Pos(HINGE_AXIS_X, HINGE_AXIS_Y) * Circle(HINGE_BARREL_RADIUS + 0.2)
    outline += Pos((root_x + HINGE_AXIS_X) / 2, HINGE_AXIS_Y - 1.0) * Rectangle(root_x - HINGE_AXIS_X, 2 * HINGE_BARREL_RADIUS - 2.0)
    ear = lift(outline, z_bottom, z_top)
    return soften(ear, 0.8, ear.edges().group_by(Axis.Z)[0] + ear.edges().group_by(Axis.Z)[-1])


def hinge_column(radius: float, top_px: float, bottom_px: float) -> Part:
    z_top, z_bottom = left(0, top_px)[1], left(0, bottom_px)[1]
    column = Pos(HINGE_AXIS_X, HINGE_AXIS_Y, (z_top + z_bottom) / 2) * Cylinder(radius, z_top - z_bottom)
    return soften(column, 0.6, column.edges().filter_by(Axis.Z, reverse=True))


def stock_hinge() -> Part:
    plate = side_prism(rounded_polygon(left_path((773.4, 67), (789.5, 67), (789.5, 140), (784, 143), (773.4, 148.5)), 1.4), 2 * HINGE_PLATE_HALF_WIDTH)
    plate = soften(plate, 2.5, plate.edges().filter_by(Axis.X))
    seam_x = left(779, 0)[0]
    seam = Pos(seam_x, 0, 0) * Box(1.4, 60.0, 120.0) - Pos(seam_x, 0, left(0, 105)[1]) * Box(3.0, 2 * HINGE_PLATE_HALF_WIDTH - 3.0, left_len(74))
    plate -= seam
    block = side_solid(rounded_polygon(left_path((788, 68), (791, 68), (800, 74), (804.5, 75), (804.5, 114), (788, 114)), 1.5), -12.0, 3.5)
    block = soften(block, 1.2, block.edges().filter_by(Axis.X))
    screw_x, screw_z = right(457, 77)
    block -= cylinder_y(4.9, -40.0, -9.6, screw_x, screw_z)
    screw = cylinder_y(3.9, -11.4, -9.0, screw_x, screw_z)
    screw = soften(screw, 0.5, screw.edges().group_by(Axis.Y)[0])
    screw -= cylinder_y(1.9, -14.0, -10.2, screw_x, screw_z)
    ears = hinge_ear(82, 95) + hinge_ear(141, 154)
    pin = hinge_column(HINGE_PIN_RADIUS, 77, 150)
    pin -= Pos(HINGE_AXIS_X, HINGE_AXIS_Y, left(0, 77)[1]) * Cylinder(1.8, 3.0)
    return plate + block + screw + ears + pin


def stock_strut() -> Part:
    x_rear, z_bottom = left(1000, 112.5)
    x_front, z_top = left(816, 76.5)
    sleeve = side_solid(rounded_window(left(940, 0)[0], z_bottom, x_rear, z_top, 0.5), -STRUT_HALF_WIDTH, STRUT_HALF_WIDTH)
    neck = side_solid(rounded_window(x_front, z_bottom, left(828, 0)[0], z_top, 0.5), -STRUT_HALF_WIDTH, STRUT_HALF_WIDTH)
    strut = side_solid(traced_outline("stock_strut"), -STRUT_HALF_WIDTH, STRUT_HALF_WIDTH) + sleeve + neck
    channel = rounded_window(left(1010, 0)[0], left(0, 107.5)[1], left(824, 0)[0], left(0, 81.5)[1], 1.5)
    ramp = side_prism([(left(824, 0)[0], -20.0), (left(824, 0)[0], 30.0), (left(832, 0)[0], 30.0), (left(832, 0)[0], -20.0)], 60.0)
    for side in (-1, 1):
        strut -= side_solid(channel, side * STRUT_WEB_HALF_WIDTH, side * 40.0) - ramp
        strut -= side_solid(channel, side * (STRUT_WEB_HALF_WIDTH + 2.5), side * 40.0)

    flange = side_prism(left_path((814.2, 74), (819, 74), (819, 114), (814.2, 114)), 22.0)
    flange += side_solid(Polygon(*left_path((805.8, 76), (815, 76), (815, 113), (805.8, 113)), align=None), -11.0, 4.6)
    flange = soften(flange, 0.8, flange.edges().filter_by(Axis.X))
    arm = side_solid(rounded_polygon(left_path((804, 101), (819, 101), (819, 114), (815, 139.5), (804, 139.5)), 1.5), 8.0, 18.4)
    barrel = hinge_column(HINGE_BARREL_RADIUS, 99.5, 140)
    knuckle = arm + barrel
    knuckle -= Pos(HINGE_AXIS_X, HINGE_AXIS_Y, 0) * Cylinder(HINGE_PIN_RADIUS + 0.05, 200.0)
    return strut + flange + knuckle


def rib_line(start_px: tuple[float, float], end_px: tuple[float, float], width: float):
    (x0, z0), (x1, z1) = left(*start_px), left(*end_px)
    return Pos((x0 + x1) / 2, (z0 + z1) / 2) * SlotOverall(hypot(x1 - x0, z1 - z0), width, rotation=degrees(atan2(z1 - z0, x1 - x0)))


def stock_body() -> Part:
    silhouette = traced_outline("stock_body")
    post_zone = rounded_polygon(left_path(*REAR_POST_PX), 4.0)
    below_tube = Polygon(*left_path((900, 112), (1200, 112), (1200, 300), (900, 300)), align=None)
    web = side_solid(with_minimum_radius(silhouette & below_tube, 2.0), -STOCK_WEB_HALF_WIDTH, STOCK_WEB_HALF_WIDTH)
    web = soften(web, 1.5, face_perimeter_edges(web))
    tube = side_solid(rounded_polygon(left_path(*STOCK_TUBE_PX), 2.0), -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH)
    tube_bottom = [edge for edge in tube.edges().filter_by(Axis.X) if edge.center().Z < 0 and edge.length > 50]
    tube = soften(tube, 3.0, tube_bottom) if tube_bottom else tube
    post = side_solid(with_minimum_radius(silhouette & post_zone & below_tube, 2.0), -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH)
    post = soften(post, 1.5, face_perimeter_edges(post))
    body = (web + tube + post) & rounded_end_envelope(65.0, 281.5, STOCK_HALF_WIDTH)
    for sling_slot in traced_holes("stock_body"):
        body -= side_solid(sling_slot, -40.0, 40.0)

    bore_x_rear, bore_z_bottom = left(1120, 113.2)
    bore_x_front, bore_z_top = left(945, 75.8)
    body -= side_solid(
        rounded_window(bore_x_front, bore_z_bottom, bore_x_rear, bore_z_top, 0.6), -(STRUT_HALF_WIDTH + STRUT_CLEARANCE), STRUT_HALF_WIDTH + STRUT_CLEARANCE
    )

    lever_relief = rounded_polygon(left_path(*FORWARD_LEVER_PX), 2.5)
    qd_pocket = rounded_polygon(left_path(*QD_POCKET_PX), 3.0)
    groove_x0, groove_z0 = left(1180, 104.3)
    groove_x1, groove_z1 = left(966, 101.8)
    groove = rounded_window(groove_x0, groove_z0, groove_x1, groove_z1, 0.6)
    for side in (-1, 1):
        body -= side_solid(lever_relief, side * 9.5, side * 40.0)
        for pad in CHEEK_PADS_PX:
            body -= side_solid(rounded_polygon(left_path(*pad), 2.0), side * (STOCK_WEB_HALF_WIDTH - 0.8), side * 40.0)
        for mark in STOCK_SLOT_MARKS_PX:
            body -= side_solid(rounded_polygon(left_path(*mark), 1.0), side * (STOCK_HALF_WIDTH - 0.8), side * 40.0)
        for start_px, end_px in STRUT_RIB_LINES_PX:
            body -= side_solid(rib_line(start_px, end_px, 1.8), side * (STOCK_WEB_HALF_WIDTH - 3.0), side * 40.0)
        body -= side_solid(qd_pocket, side * (STOCK_HALF_WIDTH - 1.6), side * 40.0)
        body -= side_solid(groove, side * (STOCK_HALF_WIDTH - 0.7), side * 40.0)

    qd_x, qd_z = left(1162, 127)
    body -= cylinder_y(5.0, -40.0, 40.0, qd_x, qd_z)
    for side in (-1, 1):
        body += side_solid(Pos(qd_x, qd_z) * (Circle(6.9) - Circle(5.0)), side * (STOCK_HALF_WIDTH - 5.0), side * (STOCK_HALF_WIDTH - 0.2))

    latch_x, latch_z = left(1152, 68)
    latch_cut = side_prism([(latch_x - 4.0, latch_z + 6.0), (latch_x + 4.0, latch_z + 6.0), (latch_x + 4.0, latch_z - 2.6), (latch_x - 4.0, latch_z - 2.6)], 17.0)
    return body - latch_cut


def stock_latch() -> Part:
    x, z = left(1152, 68)
    latch = side_prism([(x - 3.6, z + 0.4), (x + 3.6, z + 0.4), (x + 3.6, z - 2.6), (x - 3.6, z - 2.6)], 16.0)
    return soften(latch, 0.6, latch.edges().filter_by(Axis.Z))


def buttpad() -> Part:
    pad = side_solid(traced_outline("buttpad"), -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH) & rounded_end_envelope(65.0, 281.5, STOCK_HALF_WIDTH)
    screw_z = left(0, 249)[1]
    pad -= cylinder_x(4.6, left(1190, 0)[0], left(1230, 0)[0], 0.0, screw_z)
    screw = cylinder_x(3.8, left(1191, 0)[0], left(1187, 0)[0], 0.0, screw_z)
    return pad + screw
