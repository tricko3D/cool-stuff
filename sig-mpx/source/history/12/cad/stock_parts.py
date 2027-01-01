from math import atan2, degrees, hypot

from build123d import Axis, Circle, Cylinder, Part, Polygon, Pos, Rectangle, SlotOverall

from refscale import left, left_len, left_path, side_prism, side_solid, soften
from traced import traced_holes, traced_outline
from upper_parts import cylinder_y, rounded_window

HINGE_HALF_WIDTH = 15.0
STRUT_HALF_WIDTH = 12.0
STOCK_HALF_WIDTH = 19.0
STOCK_WEB_HALF_WIDTH = 13.0
BUTTPAD_HALF_WIDTH = 20.5
HINGE_AXIS_X = left(801, 0)[0]
HINGE_AXIS_Y = -HINGE_HALF_WIDTH + 1.0



def stock_hinge() -> Part:
    plate = side_prism(left_path((790.4, 67), (815, 74), (815, 113), (790.4, 113)), 2 * HINGE_HALF_WIDTH)
    plate = soften(plate, 1.5, plate.edges().filter_by(Axis.X))
    knuckle_top = left(0, 96)[1]
    knuckle_bottom = left(0, 150)[1]
    knuckle = Pos(HINGE_AXIS_X, HINGE_AXIS_Y, (knuckle_top + knuckle_bottom) / 2) * Cylinder(6.2, knuckle_top - knuckle_bottom)
    knuckle = soften(knuckle, 0.8, knuckle.edges().filter_by(Axis.Z, reverse=True))
    lug = side_prism(left_path((790.5, 112), (812, 112), (812, 150), (790.5, 150)), 2 * HINGE_HALF_WIDTH - 9.0, 2.0)
    lug = soften(lug, 2.0, lug.edges().filter_by(Axis.Y))
    latch_x, latch_z = left(803, 86)
    latch = side_solid(Pos(latch_x, latch_z) * Circle(4.4), HINGE_HALF_WIDTH - 0.5, HINGE_HALF_WIDTH + 1.8)
    latch = soften(latch, 0.6, latch.edges().group_by(Axis.Y)[-1])
    return plate + knuckle + lug + latch


def face_perimeter_edges(part: Part):
    return part.edges().group_by(Axis.Y)[0] + part.edges().group_by(Axis.Y)[-1]


def stock_strut() -> Part:
    exposed = traced_outline("stock_strut")
    x_rear, z_bottom = left(1000, 111)
    x_front, z_top = left(940, 78)
    inserted = Polygon((x_front, z_top), (x_rear, z_top), (x_rear, z_bottom), (x_front, z_bottom), align=None)
    strut = side_solid(exposed, -STRUT_HALF_WIDTH, STRUT_HALF_WIDTH) + side_solid(inserted, -STRUT_HALF_WIDTH, STRUT_HALF_WIDTH)
    strut = soften(strut, 2.0, face_perimeter_edges(strut))
    panel_x0, panel_z0 = left(940, 107)
    panel_x1, panel_z1 = left(862, 82)
    panel = rounded_window(panel_x0, panel_z0, panel_x1, panel_z1, 2.0)
    for side in (-1, 1):
        strut -= side_solid(panel, side * (STRUT_HALF_WIDTH - 1.2), side * (STRUT_HALF_WIDTH + 2.0))
    return strut


def stock_body() -> Part:
    outline = traced_outline("stock_body")
    tube_zone = Polygon(*left_path((940, 40), (1200, 40), (1200, 119), (940, 119)), align=None)
    web = side_solid(outline, -STOCK_WEB_HALF_WIDTH, STOCK_WEB_HALF_WIDTH)
    web = soften(web, 2.5, face_perimeter_edges(web))
    tube = side_solid(outline & tube_zone, -STOCK_HALF_WIDTH, STOCK_HALF_WIDTH)
    tube = soften(tube, 5.0, tube.edges().filter_by(Axis.X))
    body = tube + web
    for sling_slot in traced_holes("stock_body"):
        body -= side_solid(sling_slot, -40.0, 40.0)

    strut_x_rear, strut_z_bottom = left(1002, 113)
    strut_x_front, strut_z_top = left(950, 76)
    body -= side_prism(
        [(strut_x_front, strut_z_top), (strut_x_rear, strut_z_top), (strut_x_rear, strut_z_bottom), (strut_x_front, strut_z_bottom)],
        25.0,
    )

    brace_recess = Polygon(*left_path((1012, 124), (1052, 124), (1086, 156), (1064, 156)), align=None)
    brace_recess_rear = Polygon(*left_path((1058, 124), (1090, 124), (1124, 158), (1094, 158)), align=None)
    qd_pocket = Polygon(*left_path((1128, 108), (1172, 108), (1176, 126), (1168, 149), (1150, 150)), align=None)
    lower_recess = Polygon(*left_path((1150, 165), (1176, 165), (1176, 262), (1128, 268), (1122, 258), (1160, 228)), align=None)
    for side in (-1, 1):
        body -= side_solid(brace_recess, side * (STOCK_WEB_HALF_WIDTH - 1.5), side * 40.0)
        body -= side_solid(brace_recess_rear, side * (STOCK_WEB_HALF_WIDTH - 1.5), side * 40.0)
        body -= side_solid(qd_pocket, side * (STOCK_HALF_WIDTH - 2.2), side * 40.0)
        body -= side_solid(lower_recess, side * (STOCK_WEB_HALF_WIDTH - 1.6), side * 40.0)
        for start_px, end_px in ((1005, 1045), (1135, 1175)):
            x0, z0 = left(end_px, 98)
            x1, z1 = left(start_px, 91)
            body -= side_solid(rounded_window(x0, z0, x1, z1, 1.4), side * (STOCK_HALF_WIDTH - 1.2), side * 40.0)
        groove_x0, groove_z0 = left(1180, 104.5)
        groove_x1, groove_z1 = left(966, 102)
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
    pad = side_solid(traced_outline("buttpad"), -BUTTPAD_HALF_WIDTH, BUTTPAD_HALF_WIDTH)
    return soften(pad, 2.5, face_perimeter_edges(pad))
