from math import atan2, degrees, hypot

from build123d import Axis, Part, Spline, revolve

from lower_parts import magazine_edges
from outline import Corner, Curve, outline

ROUND_COUNT = 35
CASE_LENGTH = 19.15
OVERALL_LENGTH = 29.69
RIM_RADIUS = 4.98
BODY_RADIUS = 4.95
MOUTH_RADIUS = 4.83
BULLET_RADIUS = 4.51
BULLET_SEAT = 14.0
COLUMN_OFFSET = 4.75
SAME_COLUMN_PITCH = 10.5
TOP_ROUND_FRACTION = 0.03


def cartridge_case() -> Part:
    profile = outline(
        Corner((0.0, 0.0)), Corner((RIM_RADIUS, 0.0), 0.35), Corner((RIM_RADIUS, 1.27), 0.2), Corner((4.38, 1.6)), Corner((4.38, 2.4)),
        Corner((BODY_RADIUS, 3.0), 0.3), Corner((MOUTH_RADIUS, CASE_LENGTH)), Corner((BULLET_RADIUS, CASE_LENGTH)), Corner((BULLET_RADIUS, BULLET_SEAT)), Corner((0.0, BULLET_SEAT)),
    )
    return revolve(profile, Axis.Y)


def bullet() -> Part:
    ogive = Curve(((BULLET_RADIUS, 19.6), (4.42, 22.0), (4.0, 24.8), (3.1, 27.4), (1.7, 29.1), (0.0, OVERALL_LENGTH)))
    return revolve(outline(Corner((0.0, BULLET_SEAT)), Corner((BULLET_RADIUS, BULLET_SEAT)), ogive), Axis.Y)


def magazine_round_poses() -> list[tuple[float, float, float, float]]:
    """Returns x, y, z of each case head in mm and its nose-up pitch in degrees, top round first."""
    rear, front = magazine_edges(0.0)
    spine = Spline(*[((rear @ t).X / 2 + (front @ t).X / 2, (rear @ t).Y / 2 + (front @ t).Y / 2) for t in (step / 12 for step in range(13))])
    poses = []
    for index in range(ROUND_COUNT):
        fraction = TOP_ROUND_FRACTION + index * SAME_COLUMN_PITCH / 2 / spine.length
        center, tangent = spine @ fraction, spine % fraction
        forward_x, forward_z = -tangent.Y, tangent.X
        length = hypot(forward_x, forward_z)
        forward_x, forward_z = forward_x / length, forward_z / length
        poses.append((
            center.X - forward_x * OVERALL_LENGTH / 2, COLUMN_OFFSET if index % 2 == 0 else -COLUMN_OFFSET,
            center.Y - forward_z * OVERALL_LENGTH / 2, degrees(atan2(forward_z, forward_x)),
        ))
    return poses
