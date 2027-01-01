from math import atan2, degrees, hypot

from build123d import Axis, Circle, Cylinder, Part, Polygon, Pos, Rectangle, SlotOverall

from refscale import left, left_len, left_path, side_prism, side_solid, soften
from upper_parts import cylinder_y, rounded_window

HINGE_HALF_WIDTH = 15.0
STRUT_HALF_WIDTH = 12.0
STOCK_HALF_WIDTH = 19.0
STOCK_WEB_HALF_WIDTH = 13.0
BUTTPAD_HALF_WIDTH = 20.5
HINGE_AXIS_X = left(801, 0)[0]
HINGE_AXIS_Y = -HINGE_HALF_WIDTH + 1.0

STOCK_TUBE_PX = ((952, 70), (958, 66), (1188, 66), (1188, 120), (958, 120), (952, 116))
STOCK_WEB_PX = (
    (990, 119), (1188, 119), (1188, 281), (1125, 282), (1108, 271), (1103, 256), (1112, 243),
    (1136, 226), (1092, 166), (1062, 160), (1030, 157), (1000, 126),
)
BUTTPAD_PX = ((1187, 66), (1198, 69), (1205, 92), (1204, 268), (1197, 281), (1187, 282))


def stock_hinge() -> Part:
    plate = side_prism(left_path((790, 67), (815, 74), (815, 113), (790, 113)), 2 * HINGE_HALF_WIDTH)
    plate = soften(plate, 1.5, plate.edges().filter_by(Axis.X))
    knuckle_top = left(0, 96)[1]
    knuckle_bottom = left(0, 150)[1]
    knuckle = Pos(HINGE_AXIS_X, HINGE_AXIS_Y, (knuckle_top + knuckle_bottom) / 2) * Cylinder(6.2, knuckle_top - knuckle_bottom)
    knuckle = soften(knuckle, 0.8, knuckle.edges().filter_by(Axis.Z, reverse=True))
    lug = side_prism(left_path((782, 112), (812, 112), (812, 150), (782, 150)), 2 * HINGE_HALF_WIDTH - 9.0, 2.0)
    lug = soften(lug, 2.0, lug.edges().filter_by(Axis.Y))
    latch_x, latch_z = left(803, 86)
    latch = side_solid(Pos(latch_x, latch_z) * Circle(4.4), HINGE_HALF_WIDTH - 0.5, HINGE_HALF_WIDTH + 1.8)
    latch = soften(latch, 0.6, latch.edges().group_by(Axis.Y)[-1])
    return plate + knuckle + lug + latch


def stock_strut() -> Part:
    x_rear, z_bottom = left(1000, 112)
    x_front, z_top = left(815, 76)
    strut = side_prism([(x_front, z_top), (x_rear, z_top), (x_rear, z_bottom), (x_front, z_bottom)], 2 * STRUT_HALF_WIDTH)
    strut = soften(strut, 2.2, strut.edges().filter_by(Axis.X))
    panel_x0, panel_z0 = left(940, 108)
    panel_x1, panel_z1 = left(824, 81)
    panel = rounded_window(panel_x0, panel_z0, panel_x1, panel_z1, 2.0)
    for side in (-1, 1):
        strut -= side_solid(panel, side * (STRUT_HALF_WIDTH - 1.4), side * (STRUT_HALF_WIDTH + 2.0))
    boss_x0, boss_z0 = left(860, 110)
    boss_x1, boss_z1 = left(838, 78)
    for side in (-1, 1):
        strut += side_solid(rounded_window(boss_x0, boss_z0, boss_x1, boss_z1, 3.0), side * (STRUT_HALF_WIDTH - 1.6), side * (STRUT_HALF_WIDTH - 0.3))
    return strut


def stock_body() -> Part:
    tube = side_prism(left_path(*STOCK_TUBE_PX), 2 * STOCK_HALF_WIDTH)
    tube = soften(tube, 6.0, tube.edges().filter_by(Axis.X))
    web = side_prism(left_path(*STOCK_WEB_PX), 2 * STOCK_WEB_HALF_WIDTH)
    web = soften(web, 3.0, web.edges().filter_by(Axis.Y))
    body = tube + web

    strut_x_rear, strut_z_bottom = left(1002, 113)
    strut_x_front, strut_z_top = left(950, 75)
    body -= side_prism(
        [(strut_x_front, strut_z_top), (strut_x_rear, strut_z_top), (strut_x_rear, strut_z_bottom), (strut_x_front, strut_z_bottom)],
        25.0,
    )

    slot_dx = left(1140, 212)[0] - left(1100, 168)[0]
    slot_dz = left(1140, 212)[1] - left(1100, 168)[1]
    slot_x, slot_z = left(1120, 190)
    sling_slot = Pos(slot_x, slot_z) * SlotOverall(hypot(slot_dx, slot_dz) + 3.6, 3.6, rotation=degrees(atan2(slot_dz, slot_dx)))
    body -= side_solid(sling_slot, -40.0, 40.0)

    brace_recess = Polygon(*left_path((1010, 125), (1052, 125), (1088, 157), (1064, 156)), align=None)
    qd_pocket = Polygon(*left_path((1128, 108), (1172, 108), (1176, 126), (1168, 149), (1150, 150)), align=None)
    lower_recess = Polygon(*left_path((1150, 165), (1178, 165), (1178, 262), (1128, 268), (1122, 258), (1160, 228)), align=None)
    for side in (-1, 1):
        body -= side_solid(brace_recess, side * (STOCK_WEB_HALF_WIDTH - 3.5), side * 40.0)
        body -= side_solid(qd_pocket, side * (STOCK_HALF_WIDTH - 2.2), side * 40.0)
        body -= side_solid(lower_recess, side * (STOCK_WEB_HALF_WIDTH - 1.6), side * 40.0)
        for start_px, end_px in ((985, 1040), (1115, 1175)):
            x0, z0 = left(end_px, 99)
            x1, z1 = left(start_px, 93)
            body -= side_solid(rounded_window(x0, z0, x1, z1, 1.4), side * (STOCK_HALF_WIDTH - 1.2), side * 40.0)
        groove_x0, groove_z0 = left(1180, 106)
        groove_x1, groove_z1 = left(965, 103.5)
        body -= side_solid(rounded_window(groove_x0, groove_z0, groove_x1, groove_z1, 0.6), side * (STOCK_HALF_WIDTH - 0.9), side * 40.0)

    qd_x, qd_z = left(1162, 127)
    body -= cylinder_y(5.0, -40.0, 40.0, qd_x, qd_z)
    for side in (-1, 1):
        body += side_solid(Pos(qd_x, qd_z) * (Circle(7.4) - Circle(5.0)), side * (STOCK_HALF_WIDTH - 4.0), side * (STOCK_HALF_WIDTH - 1.8))

    latch_x, latch_z = left(1150, 68)
    latch_cut = side_prism([(latch_x - 9.0, latch_z + 3.0), (latch_x + 9.0, latch_z + 3.0), (latch_x + 9.0, latch_z - 3.0), (latch_x - 9.0, latch_z - 3.0)], 14.0)
    return body - latch_cut


def stock_latch() -> Part:
    x, z = left(1150, 68)
    latch = side_prism([(x - 8.5, z + 1.2), (x + 8.5, z + 1.2), (x + 8.5, z - 3.0), (x - 8.5, z - 3.0)], 13.0)
    return soften(latch, 1.0, latch.edges().filter_by(Axis.Z))


def buttpad() -> Part:
    pad = side_prism(left_path(*BUTTPAD_PX), 2 * BUTTPAD_HALF_WIDTH)
    pad = soften(pad, 3.5, pad.edges().filter_by(Axis.X))
    rear_x = left(1205, 0)[0]
    z_top = left(0, 80)[1]
    z_bottom = left(0, 272)[1]
    count = 15
    grooves = [
        cylinder_y(left_len(2.6), -40.0, 40.0, rear_x + 0.3, z_top + (z_bottom - z_top) * index / (count - 1))
        for index in range(count)
    ]
    return pad - grooves
