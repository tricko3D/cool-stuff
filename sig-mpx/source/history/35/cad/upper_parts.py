from math import cos, hypot, radians, sin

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
    Sketch,
    SlotOverall,
    extrude,
    offset,
    revolve,
)

from outline import Corner, Curve, corners, mirrored, outline, rounded_polygon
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
VENT_PITCH_PX = 35.3

SHOULDER_Z = left(0, 70)[1]
UPPER_HALF_WIDTH = 21.0
UPPER_BOTTOM_Z = left(0, 133)[1]
UPPER_REAR_X = left(749.6, 0)[0]
UPPER_FRONT_X = left(430, 0)[0]
STRAP_FRONT_X = left(263, 0)[0]
RECEIVER_LIP_Y = (12.2, 14.2)
RECEIVER_LIP_HEIGHT = 1.6
RECEIVER_LIP_ROOT = 1.4
RECEIVER_LIP_CLEARANCE = 0.2
RAIL_REAR_X = left(700, 0)[0]
RAIL_OVERHANG_PX = ((700, 34), (745, 34), (747, 36), (747, 42.3), (700, 42.3))
LEFT_SCALLOP_PX = ((764, 100.5), (548, 71))
SCALLOP_DEPTH = 4.0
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
CHAMBER_RADIUS = 5.05

UPPER_CREST_ARC = [
    (10.0 + 11.0 * sin(radians(angle)), 8.0 + 25.5 * cos(radians(angle))) for angle in range(0, 91, 3)
]
LEFT_BODY_HALF = [
    Curve(tuple(UPPER_CREST_ARC)),
    Corner((UPPER_HALF_WIDTH, left(0, 113.5)[1]), 8.0),
    Corner((UPPER_HALF_WIDTH - 1.2, left(0, 129.5)[1]), 2.0),
    Corner((UPPER_HALF_WIDTH - 2.8, UPPER_BOTTOM_Z)),
]
RIGHT_VALLEY_DEPTH = 1.9
RIGHT_BODY_HALF = [
    Curve(tuple(UPPER_CREST_ARC)),
    Corner((UPPER_HALF_WIDTH, right(0, 85.5)[1]), 1.5),
    Corner((UPPER_HALF_WIDTH - RIGHT_VALLEY_DEPTH, right(0, 90.5)[1]), 1.5),
    Corner((UPPER_HALF_WIDTH - RIGHT_VALLEY_DEPTH, UPPER_BOTTOM_Z + 1.2)),
    Corner((UPPER_HALF_WIDTH - 2.8, UPPER_BOTTOM_Z)),
]
SIDE_BODY_SECTION = outline(*LEFT_BODY_HALF, *mirrored(RIGHT_BODY_HALF))
PORT_POCKET_PX = ((701, 55), (808, 55), (800, 90), (711, 90))
PORT_POCKET_DEPTH = 4.2
DOOR_PX = ((721, 64), (791.5, 103))
DOOR_SEAT_Y = -(UPPER_HALF_WIDTH - PORT_POCKET_DEPTH)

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
HANDGUARD_HALF = [
    Curve(tuple((y, z) for y, z in UPPER_CREST_ARC if z > HANDGUARD_LEDGE_Z)),
    Corner((19.9, HANDGUARD_LEDGE_Z), 0.4),
    Corner((21.0, HANDGUARD_LEDGE_Z), 0.7),
    Corner((HANDGUARD_HALF_WIDTH, left(0, 89)[1]), 2.0),
    Corner((HANDGUARD_HALF_WIDTH, HANDGUARD_WAIST_Z), 2.0),
    Corner((HANDGUARD_BOTTOM_HALF, HANDGUARD_BOTTOM_Z), 2.0),
]
HANDGUARD_SECTION = outline(*HANDGUARD_HALF, *mirrored(HANDGUARD_HALF))

INNER_CREST_ARC = [
    (9.0 + 9.0 * sin(radians(angle)), 8.0 + 22.2 * cos(radians(angle))) for angle in range(0, 71, 5)
]
HANDGUARD_BORE_HALF = [
    Curve(tuple(INNER_CREST_ARC)),
    Corner((HANDGUARD_HALF_WIDTH - HANDGUARD_WALL - 1.6, SHOULDER_Z - HANDGUARD_WALL), 1.0),
    Corner((HANDGUARD_HALF_WIDTH - HANDGUARD_WALL, left(0, 89)[1] - 1.0), 1.0),
    Corner((HANDGUARD_HALF_WIDTH - HANDGUARD_WALL, HANDGUARD_WAIST_Z + 1.0), 1.5),
    Corner((HANDGUARD_BOTTOM_HALF - 1.5, HANDGUARD_BOTTOM_Z + HANDGUARD_WALL), 1.5),
]
HANDGUARD_BORE_SECTION = outline(*HANDGUARD_BORE_HALF, *mirrored(HANDGUARD_BORE_HALF))
STRAP_BORE_HALF = [Curve(tuple(INNER_CREST_ARC)), Corner((INNER_CREST_ARC[-1][0], SHOULDER_Z - 6.0))]
STRAP_BORE_SECTION = outline(*STRAP_BORE_HALF, *mirrored(STRAP_BORE_HALF))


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
    pad = side_prism(left_path(*RAIL_OVERHANG_PX), 2 * RAIL_HALF)
    return soften(pad, 0.8, pad.edges().filter_by(Axis.X))


def teardrop_vent(index: int):
    x, z = left(105 + VENT_PITCH_PX * index, 56)
    small_center, large_center = (x - 4.4, z + 3.3), (x + 3.6, z - 2.7)
    small_radius, large_radius = 1.3, 2.5
    length = hypot(large_center[0] - small_center[0], large_center[1] - small_center[1])
    normal = ((small_center[1] - large_center[1]) / length, (large_center[0] - small_center[0]) / length)
    flanks = [
        (center[0] + sign * radius * normal[0], center[1] + sign * radius * normal[1])
        for center, radius, sign in (
            (small_center, small_radius, 1),
            (large_center, large_radius, 1),
            (large_center, large_radius, -1),
            (small_center, small_radius, -1),
        )
    ]
    return Polygon(*flanks, align=None) + Pos(*small_center) * Circle(small_radius) + Pos(*large_center) * Circle(large_radius)


def top_vents(first: int, last: int) -> list[Part]:
    return [side_solid(teardrop_vent(index), side * 9.5, side * 40.0) for index in range(first, last) for side in (-1, 1)]


def ejection_pocket() -> Part:
    pocket_outline = rounded_polygon(right_path(*PORT_POCKET_PX), 4.0)
    outer_y = -(UPPER_HALF_WIDTH + 6.0)
    slab = side_solid(pocket_outline, DOOR_SEAT_Y, outer_y)
    door_rear_x, door_front_x = right(DOOR_PX[0][0] - 1.0, 0)[0], right(DOOR_PX[1][0] + 1.0, 0)[0]
    rear_edge_x, front_edge_x = right(701, 0)[0], right(808, 0)[0]
    swept = Part()
    for wall_x, edge_x in ((door_rear_x, rear_edge_x), (door_front_x, front_edge_x)):
        run, rise = abs(edge_x - wall_x), PORT_POCKET_DEPTH - 0.9
        radius = (run**2 + rise**2) / (2 * rise)
        swept += Pos(wall_x, DOOR_SEAT_Y - radius, 0) * Cylinder(radius, 80.0)
    middle = Pos((door_rear_x + door_front_x) / 2, (DOOR_SEAT_Y + outer_y) / 2, 0) * Box(door_front_x - door_rear_x, abs(outer_y - DOOR_SEAT_Y), 80.0)
    pocket = slab & (swept + middle)
    door_bay = Polygon(*right_path((719.8, 80), (792.7, 80), (792.7, 106), (719.8, 106)), align=None)
    door_sill = Polygon(*right_path((719.8, 104), (792.7, 104), (792.7, 120), (719.8, 120)), align=None)
    hinge_z = right(0, 99.2)[1]
    hinge_relief = cylinder_x(3.4, door_rear_x, door_front_x, DOOR_SEAT_Y - 2.1, hinge_z)
    return pocket + hinge_relief + side_solid(door_bay, DOOR_SEAT_Y, outer_y) + side_solid(door_sill, DOOR_SEAT_Y - 1.0, outer_y)


def right_side_rib(profile) -> Part:
    x0, z0 = right(480, 105.5)
    x1, z1 = right(714, 92.5)
    rib = side_solid(rounded_window(x0, z0, x1, z1, 3.6), -(UPPER_HALF_WIDTH - 3.0), -UPPER_HALF_WIDTH)
    rib = soften(rib, 0.9, rib.edges().group_by(Axis.Y)[0])
    return rib & side_prism(profile, 3 * UPPER_HALF_WIDTH)


def scallop_section(half_height: float, side: int, z_middle: float, is_half: bool) -> Sketch:
    upper = [
        Corner((-SCALLOP_DEPTH, 0.42 * half_height), 3.2),
        Corner((-1.25, 0.73 * half_height), 2.4),
        Corner((-0.75, 0.94 * half_height), 1.6),
        Corner((0.45, 1.06 * half_height)),
        Corner((6.0, 1.06 * half_height)),
    ]
    lower = [Corner((offset, -height), corner.radius) for corner in reversed(upper) for offset, height in [corner.point]]
    nodes = [Corner((-SCALLOP_DEPTH, 0.0)), *upper, Corner((6.0, 0.0))] if is_half else [*upper, *lower]
    return outline(*[Corner((side * (UPPER_HALF_WIDTH + node.point[0]), z_middle + node.point[1]), node.radius) for node in nodes])


def scallop_cutter(corners_px, side: int) -> Part:
    view = left if side > 0 else right
    (x0, z0), (x1, z1) = view(*corners_px[0]), view(*corners_px[1])
    half_height, z_middle = abs(z1 - z0) / 2, (z0 + z1) / 2
    x_end_center = x1 - half_height
    trough = section_prism(scallop_section(half_height, side, z_middle, False), x0 - 1.0, x_end_center)
    end_profile = Plane.YZ.offset(x_end_center) * scallop_section(half_height, side, z_middle, True)
    return trough + revolve(end_profile, Axis((x_end_center, 0, z_middle), (0, 1, 0)))


def upper_profile() -> Sketch:
    center_px, center_py = REAR_ARC_CENTER_PX
    rear_arc_px = [
        (center_px + REAR_ARC_RADIUS_PX * cos(radians(angle)), center_py + REAR_ARC_RADIUS_PX * sin(radians(angle)))
        for angle in range(0, 91, 6)
    ]
    return outline(
        *corners(left_path((263, 39), (700, 39), (700, 57), (749.6, 57))),
        Curve(tuple(left_path(*rear_arc_px))),
        *corners(left_path((430, 133), (430, 70), (263, 70))),
    )


def receiver_lip(clearance: float) -> Part:
    band = offset(upper_profile(), RECEIVER_LIP_ROOT) - offset(upper_profile(), -RECEIVER_LIP_HEIGHT - clearance)
    seam_zone = Polygon(*left_path((436, 110), (640, 110), (690, 57.8), (756, 57.8), (756, 140), (436, 140)), align=None)
    inner, outer = RECEIVER_LIP_Y
    return Part() + [
        side_solid(band & seam_zone, side * (inner - clearance), side * (outer + clearance)) for side in (-1, 1)
    ]


def action_openings() -> Part:
    hammer_window = Pos(75.0, 0, -14.0) * Box(70.0, 16.4, 12.0)
    magazine_window = Pos(136.5, 0, -14.0) * Box(53.0, 24.2, 12.0)
    charging_channel = Pos(74.5, 0, 22.0) * Box(151.0, 10.4, 16.0)
    return hammer_window + magazine_window + charging_channel


def upper_receiver() -> Part:
    profile = upper_profile()
    body = side_prism(profile, 3 * UPPER_HALF_WIDTH) & section_prism(SIDE_BODY_SECTION, UPPER_REAR_X, STRAP_FRONT_X)
    body += picatinny_rail(RAIL_REAR_X, STRAP_FRONT_X)
    body += rear_sight_pad()
    body -= scallop_cutter(LEFT_SCALLOP_PX, 1) + scallop_cutter(RIGHT_SCALLOP_PX, -1)

    body += right_side_rib(profile)
    catch_x0, catch_z0 = left(548.5, 150)
    catch_x1, catch_z1 = left(524.5, 105)
    body -= side_solid(rounded_window(catch_x0, catch_z0, catch_x1, catch_z1, 6.6), UPPER_HALF_WIDTH - 2.0, UPPER_HALF_WIDTH + 5.0)

    port_x0, port_z0 = right(725, 88)
    port_x1, port_z1 = right(788, 67)
    port = side_solid(rounded_window(port_x0, port_z0, port_x1, port_z1, 2.5), -5.0, -(UPPER_HALF_WIDTH + 5.0))
    body = body - ejection_pocket() - port - top_vents(5, 7)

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
    strap_bore = section_prism(STRAP_BORE_SECTION, UPPER_FRONT_X + 3.0, STRAP_FRONT_X + 1.0)
    return body - receiver_bore - strap_bore - receiver_lip(RECEIVER_LIP_CLEARANCE) - action_openings()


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
    (rear_px, top_px), (front_px, bottom_px) = DOOR_PX
    x0, z0 = right(rear_px, bottom_px)
    x1, z1 = right(front_px, top_px)
    seat = DOOR_SEAT_Y - 0.05
    face = seat - 1.5
    plate = side_solid(rounded_window(x0, z0, x1, z1, 1.6), seat, face)
    plate = soften(plate, 0.4, plate.edges().group_by(Axis.Y)[0])
    frame_x0, frame_z0 = right(725.5, 90)
    frame_x1, frame_z1 = right(787.5, 66)
    outer = rounded_window(frame_x0, frame_z0, frame_x1, frame_z1, 3.6)
    inner = rounded_window(frame_x0 + 1.1, frame_z0 + 1.1, frame_x1 - 1.1, frame_z1 - 1.1, 2.6)
    raised = side_solid(outer - inner, face + 0.2, face - 0.8)
    for divider_px in (742.7, 770.5):
        divider_x, divider_z = right(divider_px, 78)
        raised += side_solid(Pos(divider_x, divider_z) * Rectangle(1.0, frame_z1 - frame_z0 - 1.4), face + 0.2, face - 0.7)
    latch_x, latch_z = right(756.5, 79)
    raised += side_solid(Pos(latch_x, latch_z) * RectangleRounded(2.9, 4.2, 0.6), face + 0.2, face - 1.0)
    raised -= side_solid(Pos(latch_x, latch_z) * RectangleRounded(1.5, 2.8, 0.3), face - 0.4, face - 3.0)
    hinge_x0, hinge_z = right(740.5, 99.2)
    hinge_x1 = right(772, 0)[0]
    slot = Pos((hinge_x0 + hinge_x1) / 2, face, hinge_z) * Box(hinge_x1 - hinge_x0 + 0.6, 4.0, 4.6)
    spring_y = seat - 2.05
    spring = cylinder_x(2.0, hinge_x0, hinge_x1, spring_y, hinge_z)
    coil_count = 16
    coil_pitch = (hinge_x1 - hinge_x0) / coil_count
    grooves = [
        cylinder_x(3.0, hinge_x0 + coil_pitch * index - 0.2, hinge_x0 + coil_pitch * index + 0.2, spring_y, hinge_z)
        - cylinder_x(1.55, hinge_x0 + coil_pitch * index - 0.3, hinge_x0 + coil_pitch * index + 0.3, spring_y, hinge_z)
        for index in range(1, coil_count)
    ]
    hinge_rod = cylinder_x(0.9, x0 + 0.5, x1 - 0.5, spring_y, hinge_z)
    knuckles = cylinder_x(1.9, x0 + 0.3, hinge_x0 - 0.3, spring_y, hinge_z) + cylinder_x(1.9, hinge_x1 + 0.3, x1 - 0.3, spring_y, hinge_z)
    return plate - slot + raised + (spring - grooves) + hinge_rod + knuckles


def charging_handle() -> Part:
    x_rear = left(760, 0)[0]
    x_wing_front = left(719, 0)[0]
    x_front = left(700.2, 0)[0]
    z_bottom = left(0, 56.9)[1]
    z_bar = left(0, 43.4)[1]
    z_wing = left(0, 38.2)[1]
    z_shaft = left(0, 42.6)[1]
    z_shoulder = left(0, 53.1)[1]
    shaft = side_solid(
        Polygon((x_rear + 6.0, z_bottom), (x_front - 0.3, z_bottom), (x_front - 0.3, z_shoulder), (RAIL_REAR_X + 0.7, z_shoulder), (RAIL_REAR_X + 0.7, z_shaft), (x_rear + 6.0, z_shaft), align=None),
        -6.5, 6.5,
    )
    crossbar = lift(Pos(x_rear + 7.0, 0) * Rectangle(12.0, 30.0), z_bottom, z_bar)
    solid = shaft + crossbar
    for side in (-1, 1):
        planform = [
            (x_rear, side * 11.4), (x_rear, side * 22.0), (x_rear + 2.0, side * 24.0), (x_rear + 9.0, side * 24.0),
            (x_wing_front - 5.0, side * 21.0), (x_wing_front, side * 19.0), (x_wing_front, side * 11.4),
        ]
        wing = lift(rounded_polygon(planform, 2.5), z_bottom, z_wing)
        wing = soften(wing, 1.2, wing.edges().group_by(Axis.Z)[-1])
        for groove_py in (43.0, 47.5, 52.0):
            wing -= Pos(x_rear + 6.0, side * 24.5, left(0, groove_py)[1]) * Box(16.0, 3.0, 0.8)
        for index in range(5):
            wing -= Pos(x_rear - 0.2, side * (13.0 + 2.1 * index), (z_bottom + z_wing) / 2) * Box(1.6, 0.9, 30.0)
        arm_x0, arm_z0 = left(720, 55.3)
        arm_x1, arm_z1 = left(700.8, 43.5)
        arm = side_solid(
            rounded_window(arm_x0, arm_z0, arm_x1, arm_z1, 1.5) - rounded_window(arm_x0 + 2.0, arm_z0 + 2.0, arm_x1 - 1.6, arm_z1 - 2.0, 0.8),
            side * 14.0,
            side * 18.0,
        )
        solid += wing + arm
    return solid


def handguard() -> Part:
    profile = outline(
        *corners(left_path((86, 39), (263, 39), (263, 70.5), (430, 70.5), (430, 131))),
        *corners(left_path((402, 137), (392, 150)), 3.0),
        Corner(left(86, 150)),
    )
    outer = side_prism(profile, 3 * HANDGUARD_HALF_WIDTH) & section_prism(HANDGUARD_SECTION, UPPER_FRONT_X, HANDGUARD_FRONT_X)
    front_edges = outer.edges().group_by(Axis.X)[-1]
    outer = soften(outer, 0.6, front_edges)
    rear_x = UPPER_FRONT_X
    planform = Polygon(
        (rear_x, -HANDGUARD_HALF_WIDTH + 2.6), (rear_x + 2.8, -HANDGUARD_HALF_WIDTH - 0.1), (400.0, -HANDGUARD_HALF_WIDTH - 0.1),
        (400.0, HANDGUARD_HALF_WIDTH + 0.1), (rear_x + 2.8, HANDGUARD_HALF_WIDTH + 0.1), (rear_x, HANDGUARD_HALF_WIDTH - 2.6),
        align=None,
    )
    outer &= lift(planform, -60.0, 60.0)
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

    cutters.extend(top_vents(0, 5))
    for index in range(9):
        start = 89.6 + 30.4 * index
        front = max(start, 101.0)
        window = rounded_polygon(left_path((front, 142), (start + 16, 142), (start + 30, 129), (max(start + 14, 101.5), 129)), 1.8)
        cutters.append(side_solid(window, 6.0, 40.0))
    for index in range(9):
        top = 876.0 + 29.3 * index
        window = rounded_polygon(right_path((top, 111), (top + 18, 111), (min(top + 32, 1132), 127), (top + 14, 127)), 1.8)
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
    profile = tube + shoulder + taper
    cone_rims = [edge for edge in profile.edges() if BREECH_X + 71.0 < edge.center().X < BREECH_X + 83.0]
    solid = soften(profile, 5.0, cone_rims) + extension + gas_block
    chamber = cylinder_x(CHAMBER_RADIUS, BREECH_X - 1.0, BREECH_X + 18.0)
    feed_cone = Pos(BREECH_X + 1.5, 0, 0) * Cone(7.4, CHAMBER_RADIUS, 3.2, rotation=(0, 90, 0))
    piston_groove = cylinder_x(2.6, BREECH_X - 1.0, BREECH_X + 36.0, 0, 14.6)
    return solid - cylinder_x(BORE_RADIUS, BREECH_X - 1.0, MUZZLE_X + 1.0) - chamber - feed_cone - piston_groove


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


