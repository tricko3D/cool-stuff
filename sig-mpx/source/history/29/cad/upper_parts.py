from math import atan2, cos, degrees, radians, sin

from build123d import (
    Axis,
    Box,
    Circle,
    Cone,
    Cylinder,
    Ellipse,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    SlotOverall,
    extrude,
)

from refscale import (
    PICATINNY_PITCH,
    PICATINNY_SLOT,
    LEFT_VIEW_PITCH_PX,
    left,
    left_len,
    left_path,
    mirrored_section,
    right,
    section_prism,
    side_prism,
    side_solid,
    lift,
    right_path,
    soften,
)

RAIL_FLOOR_Z = left(0, 39)[1]
RAIL_TOP_Z = left(0, 34)[1]
RAIL_NECK_Z = 33.5
RAIL_NECK_HALF = 8.6
RAIL_HALF = 10.6
RAIL_FIRST_SLOT_PX = 96.0
RAIL_SLOT_PX = 9.24

SHOULDER_Z = left(0, 70)[1]
UPPER_HALF_WIDTH = 21.0
UPPER_BOTTOM_Z = left(0, 133)[1]
UPPER_REAR_X = left(749.6, 0)[0]
UPPER_FRONT_X = left(430, 0)[0]
STRAP_FRONT_X = left(263, 0)[0]
RAIL_REAR_X = left(700, 0)[0]
LEFT_SCALLOP_PX = ((764, 100.5), (548, 71))
RIGHT_SCALLOP_PX = ((487, 84.5), (696, 55.5))
REAR_ARC_CENTER_PX = (719.6, 103.0)
REAR_ARC_RADIUS_PX = 30.0

HANDGUARD_FRONT_X = left(86, 0)[0]
HANDGUARD_HALF_WIDTH = 23.0
HANDGUARD_WAIST_Z = left(0, 122)[1]
HANDGUARD_BOTTOM_Z = left(0, 150)[1]
HANDGUARD_BOTTOM_HALF = 11.0
HANDGUARD_WALL = 3.0

MLOK_LENGTH = 32.6
MLOK_WIDTH = 7.4
MLOK_SIDE_SLOTS_PX = ((100, 157), (171, 228), (241, 298), (312, 368))
MLOK_SHORT_SLOT_PX = (383, 405)
MLOK_SIDE_Z = left(0, 103.5)[1]

BORE_RADIUS = 4.5
BARREL_RADIUS = 6.3
MUZZLE_X = left(19, 0)[0]
BREECH_X = 163.5

UPPER_CREST_ARC = [
    (10.0 + 11.0 * sin(radians(angle)), 8.0 + 25.5 * cos(radians(angle))) for angle in range(0, 91, 9)
]
SIDE_BODY_SECTION = mirrored_section(
    [
        *UPPER_CREST_ARC,
        (UPPER_HALF_WIDTH, left(0, 112)[1]),
        (UPPER_HALF_WIDTH - 1.6, UPPER_BOTTOM_Z + 1.2),
        (UPPER_HALF_WIDTH - 2.8, UPPER_BOTTOM_Z),
    ]
)

RAIL_SECTION = mirrored_section(
    [
        (RAIL_NECK_HALF, RAIL_NECK_Z - 0.5),
        (RAIL_NECK_HALF, 35.0),
        (RAIL_HALF, 37.0),
        (RAIL_HALF, 37.9),
        (RAIL_HALF - 1.1, RAIL_TOP_Z),
    ]
)

HANDGUARD_LEDGE_Z = SHOULDER_Z - 0.6
HANDGUARD_SECTION = mirrored_section(
    [
        *[(y, z) for y, z in UPPER_CREST_ARC if z > HANDGUARD_LEDGE_Z],
        (19.9, HANDGUARD_LEDGE_Z),
        (21.0, HANDGUARD_LEDGE_Z),
        (HANDGUARD_HALF_WIDTH, left(0, 89)[1]),
        (HANDGUARD_HALF_WIDTH, HANDGUARD_WAIST_Z),
        (HANDGUARD_BOTTOM_HALF, HANDGUARD_BOTTOM_Z),
    ]
)

HANDGUARD_BORE_SECTION = mirrored_section(
    [
        (HANDGUARD_HALF_WIDTH - HANDGUARD_WALL - 3.0, SHOULDER_Z - HANDGUARD_WALL),
        (HANDGUARD_HALF_WIDTH - HANDGUARD_WALL, SHOULDER_Z - HANDGUARD_WALL - 3.0),
        (HANDGUARD_HALF_WIDTH - HANDGUARD_WALL, HANDGUARD_WAIST_Z + 1.0),
        (HANDGUARD_BOTTOM_HALF - 1.5, HANDGUARD_BOTTOM_Z + HANDGUARD_WALL),
    ]
)


def rail_slot_centers(x_rear: float, x_front: float, rear_margin: float) -> list[float]:
    centers = []
    index = 0
    while True:
        center_px = RAIL_FIRST_SLOT_PX + RAIL_SLOT_PX / 2 + LEFT_VIEW_PITCH_PX * index
        x = left(center_px, 0)[0]
        if x < x_rear + rear_margin:
            break
        if x < x_front + PICATINNY_SLOT / 2:
            centers.append(x)
        index += 1
    return centers


def picatinny_rail(x_rear: float, x_front: float, rear_margin: float = PICATINNY_SLOT) -> Part:
    bar = section_prism(RAIL_SECTION, x_rear, x_front)
    slots = [
        Pos(x, 0, RAIL_FLOOR_Z + 5.0) * Box(PICATINNY_SLOT, 4 * RAIL_HALF, 10.0)
        for x in rail_slot_centers(x_rear, x_front, rear_margin)
    ]
    return bar - slots


def cylinder_x(radius: float, x_start: float, x_end: float, y: float = 0.0, z: float = 0.0) -> Part:
    length = abs(x_end - x_start)
    return Pos((x_start + x_end) / 2, y, z) * Cylinder(radius, length, rotation=(0, 90, 0))


def cylinder_y(radius: float, y_start: float, y_end: float, x: float = 0.0, z: float = 0.0) -> Part:
    length = abs(y_end - y_start)
    return Pos(x, (y_start + y_end) / 2, z) * Cylinder(radius, length, rotation=(90, 0, 0))


def rounded_window(x0: float, z0: float, x1: float, z1: float, radius: float):
    width, height = abs(x1 - x0), abs(z1 - z0)
    return Pos((x0 + x1) / 2, (z0 + z1) / 2) * RectangleRounded(width, height, min(radius, width / 2.01, height / 2.01))


def rear_sight_pad() -> Part:
    pad = side_prism(left_path((700, 39), (752, 39), (758, 43), (758, 47.5), (700, 47.5)), 2 * RAIL_HALF)
    return soften(pad, 1.0, pad.edges().filter_by(Axis.Y))


def scallop_cutter(corners_px, side: int) -> Part:
    view = left if side > 0 else right
    (x0, z0), (x1, z1) = view(*corners_px[0]), view(*corners_px[1])
    cutter = Part()
    for inset, depth, radius in ((0.0, 1.0, 60.0), (2.8, 2.6, 16.0)):
        window = rounded_window(x0 + inset, z0 + inset, x1 - inset, z1 - inset, abs(z1 - z0))
        slab = side_solid(window, side * (UPPER_HALF_WIDTH - depth - 1.0), side * (UPPER_HALF_WIDTH + 6.0))
        trough = cylinder_x(radius, x0 - 1.0, x1 + 1.0, side * (UPPER_HALF_WIDTH - depth + radius), (z0 + z1) / 2)
        cutter += slab & trough
    return cutter


def upper_receiver() -> Part:
    center_px, center_py = REAR_ARC_CENTER_PX
    rear_arc = [
        (center_px + REAR_ARC_RADIUS_PX * cos(radians(angle)), center_py + REAR_ARC_RADIUS_PX * sin(radians(angle)))
        for angle in range(0, 91, 6)
    ]
    profile = left_path((263, 39), (700, 39), (700, 57), (749.6, 57), *rear_arc, (430, 133), (430, 70), (263, 70))
    body = side_prism(profile, 3 * UPPER_HALF_WIDTH) & section_prism(SIDE_BODY_SECTION, UPPER_REAR_X, STRAP_FRONT_X)
    body += picatinny_rail(RAIL_REAR_X, STRAP_FRONT_X)
    body += rear_sight_pad()
    body -= scallop_cutter(LEFT_SCALLOP_PX, 1) + scallop_cutter(RIGHT_SCALLOP_PX, -1)

    for zone in (((700, 57), (719, 57), (719, 90), (712, 90)), ((793, 57), (807, 57), (797, 90), (793, 90))):
        body -= side_solid(Polygon(*right_path(*zone), align=None), -(UPPER_HALF_WIDTH - 2.8), -40.0)
    side_rail_x0, side_rail_z0 = right(502, 104.5)
    side_rail_x1, side_rail_z1 = right(713, 93)
    side_rail = side_solid(rounded_window(side_rail_x0, side_rail_z0, side_rail_x1, side_rail_z1, 6.0), -(UPPER_HALF_WIDTH - 1.0), -(UPPER_HALF_WIDTH + 0.9))
    side_rail = soften(side_rail, 0.8, side_rail.edges().group_by(Axis.Y)[0])
    body += side_rail
    catch_x0, catch_z0 = left(548.5, 150)
    catch_x1, catch_z1 = left(524.5, 105)
    body -= side_solid(rounded_window(catch_x0, catch_z0, catch_x1, catch_z1, 6.6), UPPER_HALF_WIDTH - 2.0, UPPER_HALF_WIDTH + 5.0)

    port_recess_x0, port_recess_z0 = right(700, 100)
    port_recess_x1, port_recess_z1 = right(805, 57)
    port_recess = side_solid(
        rounded_window(port_recess_x0, port_recess_z0, port_recess_x1, min(port_recess_z1, SHOULDER_Z - 0.6), 2.0),
        -(UPPER_HALF_WIDTH - 1.2),
        -(UPPER_HALF_WIDTH + 5.0),
    )
    port_x0, port_z0 = right(724, 88)
    port_x1, port_z1 = right(788, 63)
    port = side_solid(rounded_window(port_x0, port_z0, port_x1, port_z1, 2.5), -5.0, -(UPPER_HALF_WIDTH + 5.0))
    body = body - port_recess - port

    for screw_px in (507, 520):
        x, z = left(screw_px, 84)
        body -= cylinder_y(3.9, UPPER_HALF_WIDTH - 1.6, UPPER_HALF_WIDTH + 3, x, z)
    slot_x, slot_z = left(514, 109.5)
    body -= side_solid(
        Pos(slot_x, slot_z) * SlotOverall(left_len(25), 2.4, rotation=90),
        UPPER_HALF_WIDTH - 1.0,
        UPPER_HALF_WIDTH + 3.0,
    )

    charging_channel = Pos((UPPER_REAR_X + RAIL_REAR_X) / 2, 0, left(0, 48)[1] + 2.0) * Box(
        RAIL_REAR_X - UPPER_REAR_X + 2.0, 15.0, left_len(18)
    )
    body -= charging_channel
    receiver_bore = cylinder_x(15.5, UPPER_REAR_X - 1.0, UPPER_FRONT_X + 1.0, z=2.0)
    return body - receiver_bore


def barrel_clamp_screw(screw_px: float) -> Part:
    x, z = left(screw_px, 84)
    head = cylinder_y(3.5, UPPER_HALF_WIDTH - 1.6, UPPER_HALF_WIDTH - 0.1, x, z)
    head = soften(head, 0.4, head.edges().group_by(Axis.Y)[-1])
    lobes = Part()
    for index in range(6):
        lobes += Pos(x, 0, z) * Rot(0, 60 * index, 0) * Pos(1.25, UPPER_HALF_WIDTH - 0.6, 0) * Cylinder(0.55, 1.4, rotation=(90, 0, 0))
    recess = cylinder_y(1.2, UPPER_HALF_WIDTH - 1.3, UPPER_HALF_WIDTH + 1.0, x, z) + lobes
    return head - recess


def dust_cover() -> Part:
    x0, z0 = right(719, 93)
    x1, z1 = right(793, 60)
    y_outer = -(UPPER_HALF_WIDTH - 1.2)
    plate = side_solid(rounded_window(x0, z0, x1, z1, 2.0), y_outer - 0.05, y_outer - 1.4)
    plate = soften(plate, 0.5, plate.edges().group_by(Axis.Y)[0])
    rib_x0, rib_z0 = right(728, 84)
    rib_x1, rib_z1 = right(784, 66)
    frame = side_solid(
        rounded_window(rib_x0, rib_z0, rib_x1, rib_z1, 2.5) - rounded_window(rib_x0 + 1.0, rib_z0 + 1.0, rib_x1 - 1.0, rib_z1 - 1.0, 1.8),
        y_outer - 1.2,
        y_outer - 2.0,
    )
    latch_x, latch_z = right(757, 76)
    latch = side_solid(Pos(latch_x, latch_z) * RectangleRounded(3.0, 4.2, 0.8), y_outer - 1.2, y_outer - 2.3)
    cross_ribs = Part()
    for rib_px in (742, 772):
        rx, rz = right(rib_px, 75)
        cross_ribs += side_solid(Pos(rx, rz) * Rectangle(0.9, right_height(66, 84) - 1.6), y_outer - 1.2, y_outer - 1.9)
    hinge_x0 = right(740, 0)[0]
    hinge_x1 = right(774, 0)[0]
    hinge = cylinder_x(1.3, hinge_x0, hinge_x1, y_outer - 1.4, right(0, 94.5)[1])
    return plate + frame + latch + cross_ribs + hinge


def right_height(py_top: float, py_bottom: float) -> float:
    return right(0, py_top)[1] - right(0, py_bottom)[1]


def charging_handle() -> Part:
    x_rear = left(762, 0)[0]
    x_front = left(702, 0)[0]
    z_bottom = left(0, 57)[1]
    z_top = left(0, 48.5)[1]
    height = z_top - z_bottom
    shaft = Pos((x_rear + 10 + x_front) / 2, 0, z_bottom + height * 0.3) * Box(x_front - x_rear - 10, 13.0, height * 0.6)
    handle_profile = [
        (x_rear, -23.0),
        (x_rear + 7.0, -24.0),
        (x_rear + 12.0, -19.0),
        (x_rear + 15.0, -8.0),
        (x_rear + 15.0, 8.0),
        (x_rear + 12.0, 19.0),
        (x_rear + 7.0, 24.0),
        (x_rear, 23.0),
        (x_rear + 2.0, 12.0),
        (x_rear + 2.0, -12.0),
    ]
    handle = lift(Polygon(*handle_profile, align=None), z_bottom, z_bottom + height)
    handle = soften(handle, 1.2, handle.edges().filter_by(Axis.Z))
    handle = soften(handle, 0.6, handle.edges().group_by(Axis.Z)[-1])
    grip_cuts = [
        Pos(x_rear + 1.0, side * (14.0 + 2.2 * index), z_bottom + height / 2) * Box(3.0, 1.0, height + 2.0)
        for side in (-1, 1)
        for index in range(4)
    ]
    latches = Part()
    for side in (-1, 1):
        latch = Pos(x_rear + 13.5, side * 17.5, z_bottom + height * 0.5) * Box(9.0, 6.0, height * 0.7)
        latches += soften(latch, 1.0, latch.edges().filter_by(Axis.Z))
    return shaft + handle + latches - grip_cuts


def handguard() -> Part:
    profile = left_path((86, 39), (263, 39), (263, 70.5), (430, 70.5), (430, 131), (402, 137), (392, 150), (86, 150))
    outer = side_prism(profile, 3 * HANDGUARD_HALF_WIDTH) & section_prism(HANDGUARD_SECTION, UPPER_FRONT_X, HANDGUARD_FRONT_X)
    outer = soften(outer, 0.8, outer.edges().filter_by(Axis.X))
    front_edges = outer.edges().group_by(Axis.X)[-1]
    outer = soften(outer, 0.6, front_edges)
    bore = section_prism(HANDGUARD_BORE_SECTION, UPPER_FRONT_X - 1.0, HANDGUARD_FRONT_X + 1.0)
    shell = outer - bore
    shell += picatinny_rail(STRAP_FRONT_X, HANDGUARD_FRONT_X, -PICATINNY_SLOT / 2)

    cutters = []
    for start_px, end_px in MLOK_SIDE_SLOTS_PX:
        x = left((start_px + end_px) / 2, 0)[0]
        slot = RectangleRounded(MLOK_LENGTH, MLOK_WIDTH, 2.2)
        cutters.append(side_solid(Pos(x, MLOK_SIDE_Z) * slot, -40.0, 40.0))
        cutters.append(lift(Pos(x, 0) * slot, HANDGUARD_BOTTOM_Z - 6.0, HANDGUARD_BOTTOM_Z + 6.0))
    short_x = left(sum(MLOK_SHORT_SLOT_PX) / 2, 0)[0]
    short_slot = RectangleRounded(left_len(MLOK_SHORT_SLOT_PX[1] - MLOK_SHORT_SLOT_PX[0]), MLOK_WIDTH, 2.2)
    cutters.append(side_solid(Pos(short_x, MLOK_SIDE_Z) * short_slot, -40.0, 40.0))

    vent_angle = degrees(atan2(12.0, -16.0))
    for index in range(7):
        x, z = left(105 + 35.3 * index, 56)
        vent = Pos(x, z) * SlotOverall(left_len(27), 4.0, rotation=vent_angle)
        cutters.append(side_solid(vent, 9.5, 40.0))
        cutters.append(side_solid(vent, -9.5, -40.0))
    for index in range(9):
        start = 89.6 + 30.4 * index
        front = max(start, 101.0)
        window = Polygon(*left_path((front, 142), (start + 16, 142), (start + 30, 129), (max(start + 14, 101.5), 129)), align=None)
        cutters.append(side_solid(window, 6.0, 40.0))
    for index in range(9):
        top = 876.0 + 29.3 * index
        window = Polygon(*right_path((top, 111), (top + 18, 111), (min(top + 32, 1132), 127), (top + 14, 127)), align=None)
        cutters.append(side_solid(window, -6.0, -40.0))
    return shell - cutters


def barrel() -> Part:
    tube = cylinder_x(BARREL_RADIUS, BREECH_X, left(60, 0)[0])
    shoulder = cylinder_x(11.3, BREECH_X + 50.0, BREECH_X + 71.5)
    taper = Pos(BREECH_X + 77.0, 0, 0) * Cone(11.3, BARREL_RADIUS, 11.0, rotation=(0, 90, 0))
    extension = cylinder_x(13.2, BREECH_X, BREECH_X + 54.0)
    extension = soften(extension, 0.8, extension.edges().filter_by(Axis.X, reverse=True))
    gas_block = Pos(BREECH_X + 34.0, 0, 6.5) * Box(40.0, 19.0, 17.0)
    gas_block = soften(gas_block, 3.0, gas_block.edges().filter_by(Axis.X))
    solid = tube + shoulder + taper + extension + gas_block
    return solid - cylinder_x(BORE_RADIUS, BREECH_X - 1.0, MUZZLE_X + 1.0)


def jam_nut() -> Part:
    nut = cylinder_x(10.4, left(95, 0)[0], left(84, 0)[0])
    nut = soften(nut, 0.6, nut.edges().filter_by(Axis.X, reverse=True))
    flats = [
        Rot(60 * index, 0, 0) * Pos(left(89.5, 0)[0], 0, 11.6) * Box(left_len(12), 9.0, 3.0)
        for index in range(6)
    ]
    return nut - flats - cylinder_x(6.4, left(96, 0)[0], left(83, 0)[0])


def flash_hider() -> Part:
    outer_radius = left_len(19)
    body = cylinder_x(outer_radius, left(83.5, 0)[0], MUZZLE_X)
    body = soften(body, 1.0, body.edges().filter_by(Axis.X, reverse=True))
    body -= cylinder_x(5.2, left(84, 0)[0], MUZZLE_X + 1.0)
    body -= cylinder_x(6.4, left(84.5, 0)[0], left(59.5, 0)[0])
    body -= cylinder_x(7.6, left(60, 0)[0], MUZZLE_X - 2.5)
    slot_x = left(45, 0)[0]
    slots = [
        Rot(angle, 0, 0) * lift(Pos(slot_x, 0) * Ellipse(left_len(21.5), 2.7), 0.0, 14.0)
        for angle in (0, 60, -60, 120, -120)
    ]
    ring_grooves = [
        cylinder_x(14.0, left(start_px, 0)[0], left(end_px, 0)[0]) - cylinder_x(outer_radius - 1.9, left(start_px + 1, 0)[0], left(end_px - 1, 0)[0])
        for start_px, end_px in ((74.8, 70.6), (79.6, 77.6))
    ]
    wrench_flats = [Pos(left(66, 0)[0], side * 11.4, 0) * Box(left_len(8), 2.4, 12.0) for side in (-1, 1)]
    return body - slots - ring_grooves - wrench_flats


