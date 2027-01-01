from math import atan2, degrees, hypot

from build123d import Axis, Box, Circle, Cylinder, Part, Plane, Polygon, Pos, Rectangle, SlotOverall, extrude, offset

from outline import rounded_polygon, with_minimum_radius
from refscale import left, left_len, left_path, lift, right, side_prism, side_solid, soften
from traced import traced_outline
from upper_parts import cylinder_x, cylinder_y, rounded_window

STOCK_HALF_WIDTH = 14.05
STOCK_WEB_HALF_WIDTH = 11.4
STRUT_HALF_WIDTH = 9.6
STRUT_WEB_HALF_WIDTH = 4.5
STRUT_CLEARANCE = 0.4
HINGE_PLATE_HALF_WIDTH = 13.5
HINGE_AXIS_X = left(801.5, 0)[0]
HINGE_AXIS_Y = 13.4
HINGE_BARREL_RADIUS = 6.4
HINGE_PIN_RADIUS = 4.0
KNUCKLE_SWING_RADIUS = 11.4
KNUCKLE_SWING_Z = (-21.2, 4.7)

WEB_VALLEY_PX = (
    (1018, 111), (1117, 109), (1174, 169), (1175, 200), (1152, 221), (1146, 227), (1131, 238), (1098, 262), (880, 262), (880, 122), (1006, 122),
)
STRUT_SLOT_PX = ((1101, 169), (1139.5, 209))
STRUT_SLOT_WIDTH = 4.8
STOCK_TUBE_PX = ((951, 68), (953.5, 66), (957, 65.5), (1183, 65), (1183, 119.5), (956, 119.5), (952.5, 118), (951, 115))
FORWARD_LEVER_PX = ((985, 120.5), (1016, 120.5), (1056, 160), (1010, 175))
CHEEK_PADS_PX = (
    (((1022.8, 122.0), (1064.2, 122.0), (1099.5, 160.7), (1059.2, 160.7)), 1.4),
    (((1062.8, 116.5), (1117.1, 116.5), (1168.3, 171.2), (1164.0, 204.9), (1152.6, 204.9), (1108.0, 155.4), (1097.5, 155.4)), 2.2),
)
STOCK_SLOT_MARKS_PX = (
    ((1003.6, 88.2), (1037.3, 88.2), (1046.2, 97.1), (1010.0, 97.1)),
    ((1137.1, 89.1), (1170.4, 89.1), (1179.0, 98.0), (1143.0, 98.0)),
)
QD_POCKET_PX = ((1136.7, 109.6), (1183.8, 109.6), (1180.9, 153.8), (1174.5, 153.8))
QD_CENTER_PX = (1166.0, 126.5)
QD_RING_RADIUS = 6.8
QD_CUP_RADIUS = 4.9
QD_CUP_DEPTH = 7.0
VALLEY_BLEND_RADIUS = 1.3
PAD_HEIGHT = 0.9
PAD_RIM_WIDTH = 0.9
PAD_FLOOR_DEPTH = 0.3
MARK_GROOVE_WIDTH = 0.6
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
    plate -= Pos(HINGE_AXIS_X, HINGE_AXIS_Y, (KNUCKLE_SWING_Z[0] + KNUCKLE_SWING_Z[1]) / 2) * Cylinder(KNUCKLE_SWING_RADIUS, KNUCKLE_SWING_Z[1] - KNUCKLE_SWING_Z[0])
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


def web_valley(side: int) -> Part:
    floor = side_solid(rounded_polygon(left_path(*WEB_VALLEY_PX), 5.0), side * STOCK_WEB_HALF_WIDTH, side * (STOCK_HALF_WIDTH + 2.0))
    return soften(floor, VALLEY_BLEND_RADIUS, floor.edges().group_by(Axis.Y)[0 if side > 0 else -1])


def valley_rim(part: Part, y: float) -> list:
    boundary = side_solid(rounded_polygon(left_path(*WEB_VALLEY_PX), 5.0), y - 0.5, y + 0.5).faces().filter_by(Axis.Y, reverse=True)
    return [
        edge for edge in part.edges()
        if edge.bounding_box().size.Y < 0.02 and abs(edge.center().Y - y) < 0.02 and all(
            min(face.distance_to(edge.position_at(share)) for face in boundary) < 0.02 for share in (0.1, 0.5, 0.9)
        )
    ]


def stock_shell() -> Part:
    silhouette = traced_outline("stock_body")
    below_tube = Polygon(*left_path((900, 112), (1200, 112), (1200, 300), (900, 300)), align=None)
    lower = side_solid(with_minimum_radius(silhouette & below_tube, 2.0), -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH)
    lower = soften(lower, 1.5, face_perimeter_edges(lower))
    web = side_solid(with_minimum_radius(silhouette & below_tube, 2.0), -STOCK_WEB_HALF_WIDTH, STOCK_WEB_HALF_WIDTH)
    web = soften(web, 1.5, face_perimeter_edges(web))
    tube = side_solid(rounded_polygon(left_path(*STOCK_TUBE_PX), 2.0), -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH)
    tube_bottom = [edge for edge in tube.edges().filter_by(Axis.X) if edge.center().Z < 0 and edge.length > 50]
    shell = lower + soften(tube, 2.1, tube_bottom)
    for side in (-1, 1):
        shell -= web_valley(side) - web
    for side in (-1, 1):
        shell = soften(shell, 1.2, valley_rim(shell, side * STOCK_HALF_WIDTH))
    return shell & rounded_end_envelope(65.0, 281.5, STOCK_HALF_WIDTH)


def cheek_pad(points_px, radius: float, side: int) -> Part:
    top = STOCK_WEB_HALF_WIDTH + PAD_HEIGHT
    outline = rounded_polygon(left_path(*points_px), radius)
    pad = side_solid(outline, side * (STOCK_WEB_HALF_WIDTH - 1.0), side * top)
    pad = soften(pad, 0.5, pad.edges().group_by(Axis.Y)[-1 if side > 0 else 0])
    return pad - side_solid(offset(outline, -PAD_RIM_WIDTH), side * (top - PAD_FLOOR_DEPTH), side * (top + 1.0))


def qd_pocket(side: int) -> Part:
    pocket = side_solid(rounded_polygon(left_path(*QD_POCKET_PX), 4.0), side * (STOCK_HALF_WIDTH - 1.6), side * STOCK_HALF_WIDTH)
    pocket = soften(pocket, 1.0, pocket.edges().group_by(Axis.Y)[0 if side > 0 else -1])
    return pocket + side_solid(rounded_polygon(left_path(*QD_POCKET_PX), 4.0), side * STOCK_HALF_WIDTH, side * 40.0)


def stock_body() -> Part:
    body = stock_shell()
    for side in (-1, 1):
        for points_px, radius in CHEEK_PADS_PX:
            body += cheek_pad(points_px, radius, side)
    body -= side_solid(rib_line(*STRUT_SLOT_PX, STRUT_SLOT_WIDTH), -40.0, 40.0)

    bore_x_rear, bore_z_bottom = left(1120, 114.6)
    bore_x_front, bore_z_top = left(945, 75.0)
    body -= side_solid(
        rounded_window(bore_x_front, bore_z_bottom, bore_x_rear, bore_z_top, 0.6), -(STRUT_HALF_WIDTH + STRUT_CLEARANCE), STRUT_HALF_WIDTH + STRUT_CLEARANCE
    )

    lever_relief = rounded_polygon(left_path(*FORWARD_LEVER_PX), 2.5)
    groove_x0, groove_z0 = left(1180, 101.4)
    groove_x1, groove_z1 = left(965, 100.4)
    groove = rounded_window(groove_x0, groove_z0, groove_x1, groove_z1, 0.25)
    qd_x, qd_z = left(*QD_CENTER_PX)
    for side in (-1, 1):
        body -= side_solid(lever_relief, side * 9.5, side * 40.0)
        for mark in STOCK_SLOT_MARKS_PX:
            outer = rounded_polygon(left_path(*mark), 1.2)
            body -= side_solid(outer - offset(outer, -MARK_GROOVE_WIDTH), side * (STOCK_HALF_WIDTH - 0.6), side * 40.0)
        for start_px, end_px in STRUT_RIB_LINES_PX:
            body -= side_solid(rib_line(start_px, end_px, 1.8), side * (STOCK_WEB_HALF_WIDTH - 2.4), side * 40.0)
        body -= side_solid(groove, side * (STOCK_HALF_WIDTH - 0.5), side * 40.0)
        body -= qd_pocket(side)
        body += side_solid(Pos(qd_x, qd_z) * Circle(QD_RING_RADIUS), side * (STOCK_HALF_WIDTH - 5.0), side * (STOCK_HALF_WIDTH - 1.1))
        body -= side_solid(Pos(qd_x, qd_z) * Circle(QD_CUP_RADIUS), side * (STOCK_HALF_WIDTH - 1.1 - QD_CUP_DEPTH), side * 40.0)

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
