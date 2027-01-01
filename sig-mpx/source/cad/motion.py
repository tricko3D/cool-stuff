"""Writes joints.json, the STEP assembly, and the poses that check_motion.py tests for overlap."""

import json
import os

from functools import cache
from math import cos, radians, sin
from pathlib import Path

import numpy as np

from build123d import Compound, Location, Part, Pos, Rot, export_step

import internal_parts as internals
from assembly import EXTERIOR_PARTS
from lower_parts import MAGAZINE_WELL_RIGHT_PX, SELECTOR_XZ
from refscale import right
from stock_parts import HINGE_AXIS_X, HINGE_AXIS_Y
from tessellation import part_buffers
from upper_parts import DOOR_SEAT_Y

HERE = Path(__file__).parent
CARRIER_TRAVEL = 56.0
UNLOCK_TRAVEL = internals.UNLOCK_TRAVEL
BOLT_UNLOCK_DEGREES = internals.BOLT_UNLOCK_DEGREES
HOLD_OPEN_TRAVEL = internals.BOLT_FACE_X + UNLOCK_TRAVEL - internals.BOLT_STOP_X[0] + 0.1
BOLT_STOP_RISE = 7.0
HAMMER_COCKED_DEGREES = 59.0
TRIGGER_PULL_DEGREES = 9.0
STOCK_LIFT = 2.4
STOCK_POSITIONS = (0.0, 16.0, 32.0, 48.0, 64.0)
STOCK_FOLD_DEGREES = 160.0
DUST_COVER_OPEN_DEGREES = 160.0
DUST_COVER_AXIS = (DOOR_SEAT_Y - 2.1, right(756, 99.2)[1])
SELECTOR_DEGREES = {"safe": 0.0, "semi": 90.0, "auto": 180.0}
MAGAZINE_DROP = 230.0
PISTON_STROKE = 6.0
CARRIER_SLOT_END_X = internals.HAMMER_SLOT_END_X

CARRIER_GROUP = ("bolt_carrier", "operating_rod", "firing_pin")
BOLT_GROUP = ("bolt", "cam_pin", "extractor", "ejector")
TRIGGER_GROUP = ("trigger", "trigger_body", "disconnector")
MAGAZINE_GROUP = ("magazine", "magazine_floorplate", "feed_lips")
STOCK_BODY_GROUP = ("stock_body", "stock_latch", "buttpad")


def rotation_about(point: tuple[float, float, float], axis: tuple[float, float, float], angle: float) -> Location:
    return Pos(*point) * Rot(*(component * angle for component in axis)) * Pos(*(-value for value in point))


def magazine_direction() -> tuple[float, float]:
    (x0, z0), (x1, z1) = right(*MAGAZINE_WELL_RIGHT_PX[1]), right(*MAGAZINE_WELL_RIGHT_PX[2])
    length = ((x1 - x0) ** 2 + (z1 - z0) ** 2) ** 0.5
    return (x1 - x0) / length, (z1 - z0) / length


HAMMER_CONTACT_POINTS = ((105.4, -14.0), (106.3, -5.0), (106.3, 2.6), (96.5, 2.6), (95.0, -6.0), (99.0, -12.0))


def hammer_clears(travel: float, angle: float) -> bool:
    pin_x, pin_z = internals.HAMMER_PIN_XZ
    turn = radians(angle)
    wall_x = CARRIER_SLOT_END_X - travel
    for (x0, z0), (x1, z1) in zip(HAMMER_CONTACT_POINTS, HAMMER_CONTACT_POINTS[1:]):
        for step in range(9):
            dx, dz = x0 + (x1 - x0) * step / 8 - pin_x, z0 + (z1 - z0) * step / 8 - pin_z
            x, z = pin_x + dx * cos(turn) - dz * sin(turn), pin_z + dx * sin(turn) + dz * cos(turn)
            if x > wall_x - 1.3 and z > -12.9:
                return False
    return True


def hammer_follow_degrees(travel: float) -> float:
    if travel == 0:
        return 0.0
    return next(angle / 2 for angle in range(180) if hammer_clears(travel, angle / 2))


def action_pose(travel: float, hammer: float, stop_rise: float = 0.0, handle: float = 0.0) -> dict[str, Location]:
    unlocking = min(travel / UNLOCK_TRAVEL, 1.0)
    bolt = Pos(-max(travel - UNLOCK_TRAVEL, 0.0), 0, 0) * Rot(-BOLT_UNLOCK_DEGREES * (unlocking), 0, 0)
    pose = {name: Pos(-travel, 0, 0) for name in CARRIER_GROUP}
    pose |= {name: bolt for name in BOLT_GROUP}
    pose["hammer"] = rotation_about((internals.HAMMER_PIN_XZ[0], 0, internals.HAMMER_PIN_XZ[1]), (0, -1, 0), hammer)
    pose["bolt_stop"] = Pos(0, 0, stop_rise)
    pose["charging_handle"] = pose["charging_bar"] = Pos(-handle, 0, 0)
    pose["gas_piston"] = Pos(-min(travel, PISTON_STROKE), 0, 0)
    return pose


def stock_pose(slide: float, lift: float, fold: float) -> dict[str, Location]:
    hinge = Pos(0, 0, lift) * rotation_about((HINGE_AXIS_X, HINGE_AXIS_Y, 0), (0, 0, -1), fold)
    pose = {name: hinge * Pos(slide, 0, 0) for name in STOCK_BODY_GROUP}
    return pose | {"stock_strut": hinge}


def cover_pose(angle: float) -> dict[str, Location]:
    y, z = DUST_COVER_AXIS
    return {"dust_cover": rotation_about((0, y, z), (1, 0, 0), angle)}


def trigger_pose(angle: float) -> dict[str, Location]:
    x, z = internals.TRIGGER_PIN_XZ
    turn = rotation_about((x, 0, z), (0, 1, 0), angle)
    return {name: turn for name in TRIGGER_GROUP}


def poses() -> dict[str, dict[str, Location]]:
    cocked = action_pose(0.0, HAMMER_COCKED_DEGREES)
    result = {"rest fired": action_pose(0.0, 0.0), "rest cocked": cocked}
    open_cover = cover_pose(DUST_COVER_OPEN_DEGREES)
    for travel in (2, 4, 7, 12, 18, 24, 30, 36, 42, 48, 56):
        hammer = hammer_follow_degrees(travel)
        result[f"recoil {travel} mm"] = action_pose(travel, hammer) | open_cover
        result[f"return {travel} mm"] = action_pose(travel, max(hammer, HAMMER_COCKED_DEGREES)) | open_cover
        result[f"charging handle {travel} mm"] = action_pose(travel, max(hammer, HAMMER_COCKED_DEGREES), handle=travel) | open_cover
    result["held open"] = action_pose(HOLD_OPEN_TRAVEL, HAMMER_COCKED_DEGREES, BOLT_STOP_RISE) | open_cover
    for angle in (20, 60, 100, 130, 160):
        result[f"dust cover {angle} deg"] = cocked | cover_pose(angle)
    for angle in (4.5, 9.0):
        result[f"trigger {angle} deg"] = cocked | trigger_pose(angle)
    dx, dz = magazine_direction()
    for drop in (3, 8, 15, 25, 40, 60, 90, 130, 180, 230):
        result[f"magazine {drop} mm"] = cocked | {name: Pos(dx * drop, 0, dz * drop) for name in MAGAZINE_GROUP}
    for name, angle in SELECTOR_DEGREES.items():
        x, z = SELECTOR_XZ
        turn = rotation_about((x, 0, z), (0, -1, 0), angle)
        result[f"selector {name}"] = cocked | {part: turn for part in ("selector_left", "selector_right", "selector_axle")}
    for slide in STOCK_POSITIONS:
        result[f"stock slide {slide:g} mm"] = cocked | stock_pose(slide, 0, 0)
    for lift in (1.2, STOCK_LIFT):
        result[f"stock lift {lift:g} mm"] = cocked | stock_pose(0, lift, 0)
    for slide in (0.0, 64.0):
        for fold in (5, 15, 45, 90, 135, 150, 160):
            result[f"stock fold {fold} deg, slide {slide:g} mm"] = cocked | stock_pose(slide, STOCK_LIFT, fold)
    return result


MESH_TOLERANCE_MM = 0.03
MESH_ANGLE_RAD = 0.2


@cache
def build_all() -> dict[str, Part]:
    parts = {name: builder() for name, builder, _, _ in EXTERIOR_PARTS}
    parts |= {name: builder() for name, builder, _ in internals.INTERNAL_PARTS if name != "follower"}
    return parts


INTENDED_CONTACT = {
    frozenset(pair)
    for pair in (("hammer", "fire_control_pins"), ("hammer_spring", "hammer"), ("hammer_spring", "trigger_body"), ("feed_lips", "magazine"), ("trigger", "trigger_body"))
}


def matrix(location: Location) -> list[list[float]]:
    transform = location.wrapped.Transformation()
    return [[transform.Value(row, column) for column in range(1, 5)] for row in range(1, 4)]


def write_sweep(folder: Path) -> None:
    folder.mkdir(exist_ok=True)
    for name, part in build_all().items():
        buffers = part_buffers(part, MESH_TOLERANCE_MM, MESH_ANGLE_RAD)
        np.savez(folder / f"{name}.npz", positions=buffers["positions"], triangles=buffers["triangles"])
    description = {
        "poses": {label: {name: matrix(location) for name, location in pose.items()} for label, pose in poses().items()},
        "intended_contact": [sorted(pair) for pair in INTENDED_CONTACT],
    }
    (folder / "sweep.json").write_text(json.dumps(description))


def joints() -> dict:
    dx, dz = magazine_direction()
    hammer_x, hammer_z = internals.HAMMER_PIN_XZ
    trigger_x, trigger_z = internals.TRIGGER_PIN_XZ
    cover_y, cover_z = DUST_COVER_AXIS
    slide = lambda parts, axis, limits, **extra: {"type": "slide", "parts": list(parts), "axis": axis, "limits_mm": limits} | extra
    hinge = lambda parts, origin, axis, limits, **extra: {"type": "hinge", "parts": list(parts), "origin_mm": origin, "axis": axis, "limits_deg": limits} | extra
    return {
        "frame": "+X muzzle, +Y shooter's left, +Z up, millimetres, bore axis at origin",
        "status": "visual estimates for animation, checked for overlap by cad/check_motion.py",
        "joints": {
            "carrier": slide(CARRIER_GROUP, [-1, 0, 0], [0, CARRIER_TRAVEL], held_open_mm=HOLD_OPEN_TRAVEL),
            "bolt": slide(BOLT_GROUP, [-1, 0, 0], [0, CARRIER_TRAVEL - UNLOCK_TRAVEL], unlock_travel_mm=UNLOCK_TRAVEL, unlock_deg=BOLT_UNLOCK_DEGREES),
            "gas_piston": slide(["gas_piston"], [-1, 0, 0], [0, PISTON_STROKE]),
            "charging_handle": slide(["charging_handle", "charging_bar"], [-1, 0, 0], [0, CARRIER_TRAVEL]),
            "hammer": hinge(["hammer"], [hammer_x, 0, hammer_z], [0, -1, 0], [0, HAMMER_COCKED_DEGREES], follow_deg_per_mm_step=[hammer_follow_degrees(t) for t in range(int(CARRIER_TRAVEL) + 1)]),
            "trigger": hinge(TRIGGER_GROUP, [trigger_x, 0, trigger_z], [0, 1, 0], [0, TRIGGER_PULL_DEGREES]),
            "bolt_stop": slide(["bolt_stop"], [0, 0, 1], [0, BOLT_STOP_RISE]),
            "dust_cover": hinge(["dust_cover"], [0, cover_y, cover_z], [1, 0, 0], [0, DUST_COVER_OPEN_DEGREES]),
            "selector": hinge(["selector_axle", "selector_left", "selector_right"], [SELECTOR_XZ[0], 0, SELECTOR_XZ[1]], [0, -1, 0], [0, 180], detents_deg=SELECTOR_DEGREES),
            "magazine": slide((*MAGAZINE_GROUP, "follower"), [dx, 0, dz], [0, MAGAZINE_DROP]),
            "stock_lift": slide(["stock_strut", *STOCK_BODY_GROUP], [0, 0, 1], [0, STOCK_LIFT]),
            "stock_fold": hinge(["stock_strut", *STOCK_BODY_GROUP], [HINGE_AXIS_X, HINGE_AXIS_Y, 0], [0, 0, -1], [0, STOCK_FOLD_DEGREES]),
            "stock_slide": slide(STOCK_BODY_GROUP, [1, 0, 0], [0, STOCK_POSITIONS[-1]], detents_mm=STOCK_POSITIONS),
        },
        "feed_path": [{"arc_mm": s, "x": x, "z": z, "pitch_deg": pitch} for s, x, z, pitch in internals.feed_spine()],
        "feed_column_y_mm": internals.FEED_COLUMN_Y,
        "chamber_head_x_mm": internals.CASE_HEAD_X,
        "recoil_springs": {"x_mm": internals.SPRING_X, "yz_mm": internals.ROD_YZ, "rod_radius_mm": internals.ROD_RADIUS},
    }


if __name__ == "__main__":
    write_sweep(HERE / "outputs" / "sweep")
    (HERE / "joints.json").write_text(json.dumps(joints(), indent=1))
    if "STEP" in os.environ:
        parts = build_all()
        for name, part in parts.items():
            part.label = name
        export_step(Compound(label="mpx", children=list(parts.values())), str(HERE / "outputs" / "mpx_assembly.step"))
