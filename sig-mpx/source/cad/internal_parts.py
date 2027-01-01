"""Display-only internals of the action.

Proportions follow the photographs listed in refs/sources.md and the space inside the exterior model.
They are visual estimates for animation, not manufacturing data. The automatic sear is not modelled.
"""

from functools import cache
from math import atan2, degrees

from build123d import Axis, Box, Circle, Cylinder, Part, Polygon, Pos, Rectangle, RectangleRounded, Rot, Spline, chamfer

from ammunition import OVERALL_LENGTH
from lower_parts import magazine_edges
from outline import rounded_polygon
from refscale import section_prism, side_solid, soften
from upper_parts import BREECH_X, cylinder_x, cylinder_y

BORE_CENTER_Z = 2.0
CARRIER_X = (62.0, 152.0)
CARRIER_RADIUS = 12.4
CARRIER_TOP_Z = 9.0
CARRIER_FRONT_FLOOR_Z = -7.4
HAMMER_SLOT_END_X = 108.0
CASE_HEAD_X = 161.9
BOLT_FACE_X = BREECH_X - 0.2
ROD_YZ = (5.5, 12.6)
ROD_RADIUS = 1.6
SPRING_X = (8.0, 128.0)
HAMMER_PIN_XZ = (103.5, -32.8)
TRIGGER_PIN_XZ = (81.5, -40.7)
BOLT_STOP_X = (117.6, 121.6)
BOLT_STOP_TOP_Z = -12.8
PISTON_Z = 14.6
LUG_COUNT = 8
UNLOCK_TRAVEL = 7.0
BOLT_UNLOCK_DEGREES = 22.5
CAM_PIN_X = 141.0
EXTRACTOR_LUG = 4
TOP_ROUND_Z = -13.6
FEED_COLUMN_Y = 4.25


def bore_slice(radius: float, z_from: float, z_to: float, x_from: float, x_to: float) -> Part:
    section = Pos(0, BORE_CENTER_Z) * Circle(radius) & Pos(0, (z_from + z_to) / 2) * Rectangle(60, z_to - z_from)
    return section_prism(section, x_from, x_to)


def bolt_carrier() -> Part:
    rear, front = CARRIER_X
    section = Circle(CARRIER_RADIUS) & Pos(0, CARRIER_TOP_Z - 20.0) * Rectangle(60, 40)
    body = section_prism(section, rear, front)
    body = soften(body, 1.2, body.faces().sort_by(Axis.X)[0].edges())
    body -= Pos((118.0 + front + 1) / 2, 0, CARRIER_FRONT_FLOOR_Z - 10) * Box(front + 1 - 118.0, 40, 20)
    body -= Pos((rear - 1 + HAMMER_SLOT_END_X) / 2, 0, -8) * Box(HAMMER_SLOT_END_X - rear + 1, 9.2, 24)
    body -= cylinder_x(8.1, 124.0, front + 1)
    body -= cylinder_x(4.2, HAMMER_SLOT_END_X - 1, 125.0)
    for side in (-1, 1):
        body -= side_solid(Pos(88, 1.5) * RectangleRounded(30, 5.0, 2.4), side * 10.4, side * 20)
        body -= side_solid(rounded_polygon([(112, -3.5), (112, 5.0), (120, 5.0), (124, -3.5)], 1.0), side * 11.2, side * 20)
    body -= side_solid(rounded_polygon([(127, -1), (127, 9.5), (147, 9.5), (147, 4), (138, -1)], 1.8), -7.6, -20)
    body -= Pos(131, 0, 8.6) * Box(20, 6.4, 4)
    for step in range(8):
        body -= Pos(UNLOCK_TRAVEL * step / 7, 0, 0) * Rot(-BOLT_UNLOCK_DEGREES * step / 7, 0, 0) * Pos(CAM_PIN_X, 0, 10.0) * Cylinder(2.9, 12.0)
    for x in (68, 72, 76):
        body -= Pos(x, 0, CARRIER_TOP_Z) * Box(1.6, 30, 1.0)
    return body


def lug_sketch(outer: float, inner: float):
    shape = Circle(inner)
    for index in range(LUG_COUNT):
        if index != EXTRACTOR_LUG:
            shape += Rot(0, 0, 360 / LUG_COUNT * index) * Pos((outer + inner) / 2 - 0.4, 0) * Rectangle(outer - inner + 0.8, 3.7)
    return shape & Circle(outer)


def bolt() -> Part:
    body = cylinder_x(7.8, 126.0, 150.0) + cylinder_x(6.8, 149.0, 157.0) + cylinder_x(3.9, 112.0, 127.0)
    head = section_prism(lug_sketch(9.4, 7.2), 155.4, BOLT_FACE_X)
    solid = body + head
    solid -= cylinder_x(5.15, CASE_HEAD_X, BOLT_FACE_X + 1)
    solid -= cylinder_x(1.75, 100.0, 170.0)
    for x in (130.5, 133.0, 135.5):
        solid -= cylinder_x(9.0, x, x + 1.0) - cylinder_x(7.2, x - 1, x + 2)
    solid -= Pos(154.5, -7.6, 0) * Box(20, 4.4, 4.2)
    return solid - extractor() - ejector() - cam_pin()


def extractor() -> Part:
    arm = Pos(154.2, -6.6, 0) * Box(18.4, 2.6, 3.7)
    claw = Pos(BOLT_FACE_X - 0.45, -6.1, 0) * Box(0.9, 2.6, 3.7)
    return soften(arm, 0.5, arm.edges().filter_by(Axis.X)) + claw


def ejector() -> Part:
    return cylinder_x(1.1, 150.0, CASE_HEAD_X - 0.05, 3.4, 0.8)


def cam_pin() -> Part:
    pin = Pos(CAM_PIN_X, 0, 7.0) * Cylinder(2.7, 3.6)
    return chamfer(pin.edges().group_by(Axis.Z)[-1], 0.4)


def firing_pin() -> Part:
    return cylinder_x(1.6, 108.0, 159.5) + cylinder_x(0.8, 159.0, CASE_HEAD_X - 1.3) + cylinder_x(3.4, 106.6, 109.4)


def operating_rod() -> Part:
    block = bore_slice(15.1, 9.3, 16.7, SPRING_X[1], 160.0)
    block = soften(block, 1.2, [edge for edge in block.edges() if abs(edge.center().X - 160.0) < 0.01])
    block -= Pos(144, 0, 16.6) * Box(18, 5.0, 3.0)
    tongue = Pos(129.5, 0, 8.4) * Box(15, 6.0, 2.8)
    lug = side_solid(rounded_polygon([(129.5, 15.5), (131.5, 21.6), (138.8, 21.6), (138.8, 15.5)], 0.8), -3.8, 3.8)
    solid = block + tongue + lug
    for side in (-1, 1):
        solid -= cylinder_x(ROD_RADIUS + 0.15, 100, 170, side * ROD_YZ[0], ROD_YZ[1])
    return solid


def recoil_guide() -> Part:
    plate = bore_slice(15.2, 9.3, 16.8, 1.0, SPRING_X[0])
    plate = soften(plate, 1.0, plate.faces().sort_by(Axis.X)[-1].edges())
    rods = Part() + [cylinder_x(ROD_RADIUS, 2.0, 162.0, side * ROD_YZ[0], ROD_YZ[1]) for side in (-1, 1)]
    return plate + rods


def recoil_buffer() -> Part:
    pad = cylinder_x(9.4, 0.6, 5.4, 0, -2.0)
    return soften(pad, 1.0, pad.edges().group_by(Axis.X)[-1])


def charging_bar() -> Part:
    bar = Pos((29.0 + 144.0) / 2, 0, 26.0) * Box(115.0, 9.0, 6.8)
    bar = soften(bar, 0.8, bar.edges().filter_by(Axis.X))
    bar -= Pos(80, 0, 29.6) * Box(90, 4.0, 2.0)
    hook = Pos(141.6, 0, 20.4) * Box(4.8, 7.6, 6.4)
    return bar + hook


def gas_piston() -> Part:
    rod = cylinder_x(2.1, 161.5, 199.0, 0, PISTON_Z)
    return chamfer(rod.edges().group_by(Axis.X)[0], 0.4)


def hammer() -> Part:
    pin_x, pin_z = HAMMER_PIN_XZ
    arm = side_solid(
        rounded_polygon([(pin_x - 3.6, pin_z), (pin_x + 3.4, pin_z), (105.4, -14.0), (106.3, -5.0), (106.3, 2.6), (96.5, 2.6), (95.0, -6.0), (99.0, -12.0), (99.0, -24.0)], 1.0), -3.9, 3.9
    )
    hub = cylinder_y(3.9, -6.6, 6.6, pin_x, pin_z)
    notch = side_solid(rounded_polygon([(95.6, -36.6), (103.0, -37.2), (103.0, -30.0), (98.5, -29.6)], 0.5), -3.4, 3.4)
    return arm + hub + notch - cylinder_y(1.95, -20, 20, pin_x, pin_z)


def coil_y(radius: float, wire: float, turns: int, y_from: float, y_to: float, x: float, z: float) -> Part:
    pitch = (y_to - y_from) / turns
    return Part() + [
        cylinder_y(radius + wire, y_from + pitch * index, y_from + pitch * index + pitch * 0.82, x, z)
        - cylinder_y(radius, y_from + pitch * index - 0.1, y_from + pitch * (index + 1), x, z)
        for index in range(turns)
    ]


def hammer_spring() -> Part:
    x, z = HAMMER_PIN_XZ
    coils = coil_y(3.95, 0.8, 3, 4.1, 7.6, x, z) + coil_y(3.95, 0.8, 3, -7.6, -4.1, x, z)
    legs = Part() + [side_solid(Polygon((x - 1, z - 4.7), (x - 1, z - 3.7), (x - 18.6, z - 7.9), (x - 18.6, z - 8.9), align=None), side * 5.6, side * 6.6) for side in (-1, 1)]
    return coils + legs


def fire_control_pins() -> Part:
    return Part() + [cylinder_y(1.9, -14.0, 14.0, x, z) for x, z in (HAMMER_PIN_XZ, TRIGGER_PIN_XZ)]


def trigger_body() -> Part:
    x, z = TRIGGER_PIN_XZ
    body = side_solid(rounded_polygon([(61.0, -43.2), (61.0, -39.0), (76.0, -38.0), (84.0, -36.8), (92.0, -39.2), (97.0, -38.2), (97.0, -41.0), (88.0, -45.0), (76.0, -46.2)], 0.8), -5.4, 5.4)
    body -= Pos(72, 0, -38) * Box(26, 4.4, 9.8)
    return body - cylinder_y(1.95, -20, 20, x, z)


def disconnector() -> Part:
    x, z = TRIGGER_PIN_XZ
    plate = side_solid(rounded_polygon([(62.5, -40.2), (62.5, -38.0), (74.0, -37.0), (78.0, -34.6), (85.0, -34.4), (85.0, -36.6), (83.5, -42.4), (78.0, -42.6)], 0.6), -1.9, 1.9)
    return plate - cylinder_y(1.95, -20, 20, x, z)


def bolt_stop() -> Part:
    x0, x1 = BOLT_STOP_X
    blade = Pos((x0 + x1) / 2, 0, (BOLT_STOP_TOP_Z - 29.4) / 2) * Box(x1 - x0, 7.4, BOLT_STOP_TOP_Z + 29.4)
    blade = soften(blade, 0.5, blade.edges().group_by(Axis.Z)[-1])
    return blade + Pos((x0 + x1) / 2, 7.4, -27.7) * Box(x1 - x0, 14.0, 3.4)


@cache
def feed_spine() -> tuple[tuple[float, float, float, float], ...]:
    """Returns arc length from the top round, x, z and nose-up pitch in degrees down the magazine."""
    rear, front = magazine_edges(0.0)
    knots = [((rear @ t).X / 2 + (front @ t).X / 2, (rear @ t).Y / 2 + (front @ t).Y / 2) for t in (step / 12 for step in range(13))]
    (x0, z0), (x1, z1) = knots[0], knots[1]
    top = (x0 + (x0 - x1) * (TOP_ROUND_Z - z0) / (z0 - z1), TOP_ROUND_Z)
    spine = Spline(top, *knots)
    samples = []
    for index in range(65):
        point, tangent = spine @ (index / 64), spine % (index / 64)
        samples.append((spine.length * index / 64, point.X, point.Y, degrees(atan2(tangent.X, -tangent.Y))))
    return tuple(samples)


def feed_lips() -> Part:
    _, x, z, pitch = feed_spine()[0]
    half_length = OVERALL_LENGTH / 2 + 2.4
    outer = Pos(x, 0, z - 1.0) * Box(2 * half_length, 21.8, 9.6)
    outer = soften(outer, 2.0, outer.edges().filter_by(Axis.X).group_by(Axis.Z)[-1])
    cavity = Pos(x, 0, z - 3.6) * Box(2 * half_length - 3.0, 18.6, 7.6)
    throat = Pos(x + 6, 0, z + 2.0) * Box(2 * half_length + 12.0, 11.8, 12.0)
    front_ramp = Pos(x + half_length, 0, z + 2.0) * Box(12.0, 17.0, 9.0)
    lips = outer - cavity - throat - front_ramp
    lips -= Part() + [cylinder_x(5.2, x - half_length + 1.5, x + half_length + 4, side * FEED_COLUMN_Y, z) for side in (-1, 1)]
    return Pos(x, 0, z) * Rot(0, -pitch, 0) * Pos(-x, 0, -z) * lips


def follower() -> Part:
    top = Pos(0, 0, -2.6) * Box(28.0, 18.0, 5.2)
    step = Pos(0, 4.4, 1.6) * Box(27.0, 8.0, 3.4)
    skirt = Pos(-4.0, 0, -9.0) * Box(18.0, 15.0, 9.0)
    body = top + step + skirt
    return soften(body, 0.8, body.edges().filter_by(Axis.X).group_by(Axis.Z)[-1])


INTERNAL_PARTS = (
    ("bolt_carrier", bolt_carrier, "nitrided"),
    ("bolt", bolt, "polished_steel"),
    ("extractor", extractor, "nitrided"),
    ("ejector", ejector, "polished_steel"),
    ("cam_pin", cam_pin, "polished_steel"),
    ("firing_pin", firing_pin, "polished_steel"),
    ("operating_rod", operating_rod, "nitrided"),
    ("recoil_guide", recoil_guide, "nitrided"),
    ("recoil_buffer", recoil_buffer, "red_polymer"),
    ("charging_bar", charging_bar, "nitrided"),
    ("gas_piston", gas_piston, "polished_steel"),
    ("hammer", hammer, "phosphate"),
    ("hammer_spring", hammer_spring, "spring_steel"),
    ("fire_control_pins", fire_control_pins, "polished_steel"),
    ("trigger_body", trigger_body, "phosphate"),
    ("disconnector", disconnector, "phosphate"),
    ("bolt_stop", bolt_stop, "phosphate"),
    ("feed_lips", feed_lips, "smoked"),
    ("follower", follower, "red_polymer"),
)
