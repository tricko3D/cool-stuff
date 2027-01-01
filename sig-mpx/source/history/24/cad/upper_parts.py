from math import atan2, cos, degrees, radians, sin

from build123d import (
    Circle,
    Axis,
    Box,
    Cylinder,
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
UPPER_REAR_X = left(758, 0)[0]
UPPER_FRONT_X = left(430, 0)[0]
STRAP_FRONT_X = left(263, 0)[0]
RAIL_REAR_X = left(700, 0)[0]

HANDGUARD_FRONT_X = left(86, 0)[0]
HANDGUARD_HALF_WIDTH = 22.0
HANDGUARD_WAIST_Z = left(0, 122)[1]
HANDGUARD_BOTTOM_Z = left(0, 150)[1]
HANDGUARD_BOTTOM_HALF = 11.0
HANDGUARD_WALL = 3.0

MLOK_LENGTH = 32.0
MLOK_WIDTH = 7.0
MLOK_SIDE_SLOTS_PX = ((100, 157), (171, 228), (241, 298), (312, 368))
MLOK_SHORT_SLOT_PX = (383, 405)
MLOK_SIDE_Z = left(0, 103.5)[1]

BORE_RADIUS = 4.5
BARREL_RADIUS = 7.6
MUZZLE_X = left(19, 0)[0]
BREECH_X = 185.0

SIDE_BODY_SECTION = mirrored_section(
    [
        (13.0, RAIL_NECK_Z),
        (UPPER_HALF_WIDTH, SHOULDER_Z),
        (UPPER_HALF_WIDTH, UPPER_BOTTOM_Z + 3.5),
        (UPPER_HALF_WIDTH - 3.5, UPPER_BOTTOM_Z),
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

HANDGUARD_SECTION = mirrored_section(
    [
        (13.0, RAIL_NECK_Z),
        (HANDGUARD_HALF_WIDTH, SHOULDER_Z),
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


def rail_slot_centers(x_rear: float, x_front: float) -> list[float]:
    centers = []
    index = 0
    while True:
        center_px = RAIL_FIRST_SLOT_PX + RAIL_SLOT_PX / 2 + LEFT_VIEW_PITCH_PX * index
        x = left(center_px, 0)[0]
        if x < x_rear + PICATINNY_SLOT:
            break
        if x < x_front - PICATINNY_SLOT / 2:
            centers.append(x)
        index += 1
    return centers


def picatinny_rail(x_rear: float, x_front: float) -> Part:
    bar = section_prism(RAIL_SECTION, x_rear, x_front)
    slots = [
        Pos(x, 0, RAIL_FLOOR_Z + 5.0) * Box(PICATINNY_SLOT, 4 * RAIL_HALF, 10.0)
        for x in rail_slot_centers(x_rear, x_front)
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


def upper_receiver() -> Part:
    profile = left_path((263, 39), (700, 39), (700, 57), (758, 57), (758, 133), (430, 133), (430, 70), (263, 70))
    body = side_prism(profile, 3 * UPPER_HALF_WIDTH) & section_prism(SIDE_BODY_SECTION, UPPER_REAR_X, STRAP_FRONT_X)
    body = soften(body, 0.8, body.edges().filter_by(Axis.X))
    body += picatinny_rail(RAIL_REAR_X, STRAP_FRONT_X)
    body += rear_sight_pad()

    left_panel_x0, left_panel_z0 = left(752, 117)
    left_panel_x1, left_panel_z1 = left(548, 72)
    left_panel = side_solid(
        rounded_window(left_panel_x0, left_panel_z0, left_panel_x1, left_panel_z1, 12.5),
        UPPER_HALF_WIDTH - 0.5,
        UPPER_HALF_WIDTH + 1.1,
    )
    left_panel = soften(left_panel, 0.5, left_panel.edges().group_by(Axis.Y)[-1])
    left_groove = side_solid(
        rounded_window(left_panel_x0 + 4, left_panel_z0 + 4, left_panel_x1 - 4, left_panel_z1 - 4, 9.0)
        - rounded_window(left_panel_x0 + 4.7, left_panel_z0 + 4.7, left_panel_x1 - 4.7, left_panel_z1 - 4.7, 8.4),
        UPPER_HALF_WIDTH + 0.7,
        UPPER_HALF_WIDTH + 2.0,
    )
    body = body + left_panel - left_groove

    right_panel_x0, right_panel_z0 = right(492, 85)
    right_panel_x1, right_panel_z1 = right(698, 57)
    right_panel = side_solid(
        rounded_window(right_panel_x0, right_panel_z0, right_panel_x1, min(right_panel_z1, SHOULDER_Z - 0.4), 8.0),
        -(UPPER_HALF_WIDTH - 0.5),
        -(UPPER_HALF_WIDTH + 1.1),
    )
    right_panel = soften(right_panel, 0.5, right_panel.edges().group_by(Axis.Y)[0])
    body += right_panel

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

    deflector_x0, deflector_z0 = right(690, 104)
    deflector_x1, deflector_z1 = right(704, 84)
    deflector = side_solid(
        rounded_window(deflector_x0, deflector_z0, deflector_x1, deflector_z1, 2.0),
        -(UPPER_HALF_WIDTH - 0.5),
        -(UPPER_HALF_WIDTH + 4.0),
    )
    deflector = soften(deflector, 1.5, deflector.edges().group_by(Axis.Y)[0])
    body += deflector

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
    shell += picatinny_rail(STRAP_FRONT_X, HANDGUARD_FRONT_X)

    cutters = []
    for start_px, end_px in MLOK_SIDE_SLOTS_PX:
        x = left((start_px + end_px) / 2, 0)[0]
        slot = SlotOverall(MLOK_LENGTH, MLOK_WIDTH)
        cutters.append(side_solid(Pos(x, MLOK_SIDE_Z) * slot, -40.0, 40.0))
        cutters.append(lift(Pos(x, 0) * slot, HANDGUARD_BOTTOM_Z - 6.0, HANDGUARD_BOTTOM_Z + 6.0))
    short_x = left(sum(MLOK_SHORT_SLOT_PX) / 2, 0)[0]
    short_slot = SlotOverall(left_len(MLOK_SHORT_SLOT_PX[1] - MLOK_SHORT_SLOT_PX[0]), MLOK_WIDTH)
    cutters.append(side_solid(Pos(short_x, MLOK_SIDE_Z) * short_slot, -40.0, 40.0))

    vent_angle = degrees(atan2(14.0, -22.0))
    for index in range(7):
        x, z = left(104 + 35.3 * index, 55)
        vent = Pos(x, z) * SlotOverall(left_len(26), 2.6, rotation=vent_angle)
        bulb_reach = left_len(26) / 2 - 2.4
        vent += Pos(x - bulb_reach * cos(radians(vent_angle)), z - bulb_reach * sin(radians(vent_angle))) * Circle(2.4)
        cutters.append(side_solid(vent, 9.5, 40.0))
        cutters.append(side_solid(vent, -9.5, -40.0))
    for index in range(9):
        shift = 30.0 * index
        window = Polygon(*left_path((95 + shift, 143), (109 + shift, 143), (122 + shift, 128), (108 + shift, 128)), align=None)
        cutters.append(side_solid(window, 6.0, 40.0))
        cutters.append(side_solid(window, -6.0, -40.0))
    return shell - cutters


def barrel() -> Part:
    tube = cylinder_x(BARREL_RADIUS, BREECH_X, left(95, 0)[0])
    shoulder = cylinder_x(9.2, BREECH_X + 62.0, BREECH_X + 96.0)
    extension = cylinder_x(12.5, BREECH_X - 14.0, BREECH_X + 24.0)
    gas_block = Pos(BREECH_X + 46.0, 0, 3.0) * Box(34.0, 22.0, 24.0)
    gas_block = soften(gas_block, 3.0, gas_block.edges().filter_by(Axis.X))
    thread_relief = cylinder_x(6.35, left(95, 0)[0], left(60, 0)[0])
    solid = tube + shoulder + extension + gas_block + thread_relief
    return solid - cylinder_x(BORE_RADIUS, BREECH_X - 15.0, MUZZLE_X + 1.0)


def jam_nut() -> Part:
    nut = cylinder_x(10.4, left(95, 0)[0], left(84, 0)[0])
    nut = soften(nut, 0.6, nut.edges().filter_by(Axis.X, reverse=True))
    flats = [
        Rot(60 * index, 0, 0) * Pos(left(89.5, 0)[0], 0, 11.6) * Box(left_len(12), 9.0, 3.0)
        for index in range(6)
    ]
    return nut - flats - cylinder_x(6.4, left(96, 0)[0], left(83, 0)[0])


def flash_hider() -> Part:
    body = cylinder_x(left_len(19), left(72, 0)[0], MUZZLE_X)
    body = soften(body, 1.2, body.edges().filter_by(Axis.X, reverse=True))
    waist = cylinder_x(8.6, left(76, 0)[0], left(72, 0)[0])
    collar = cylinder_x(left_len(18.5), left(83.5, 0)[0], left(76, 0)[0])
    collar = soften(collar, 0.7, collar.edges().filter_by(Axis.X, reverse=True))
    solid = body + waist + collar
    solid -= cylinder_x(5.2, left(84, 0)[0], MUZZLE_X + 1.0)
    solid -= cylinder_x(6.4, left(84.5, 0)[0], left(59.5, 0)[0])
    solid -= cylinder_x(7.4, left(60, 0)[0], MUZZLE_X - 2.5)
    slot_x = left(44, 0)[0]
    slots = [
        Rot(angle, 0, 0) * lift(Pos(slot_x, 0) * SlotOverall(left_len(40), 3.6), 0.0, 14.0)
        for angle in (0, 62, -62, 124, -124)
    ]
    wrench_flats = [
        Pos(left(79.5, 0)[0], 0, side * 11.6) * Box(left_len(6), 12.0, 3.0)
        for side in (-1, 1)
    ]
    ring_grooves = [
        cylinder_x(12.0, left(ring_px, 0)[0] - 0.55, left(ring_px, 0)[0] + 0.55)
        - cylinder_x(left_len(19) - 0.8, left(ring_px, 0)[0] - 1.0, left(ring_px, 0)[0] + 1.0)
        for ring_px in (70.0, 66.0, 62.0)
    ]
    return solid - slots - wrench_flats - ring_grooves
