from functools import cache

from build123d import Color

from cad_khana.mechanism.assembly import Assembly

import lower_parts
import stock_parts
import upper_parts

ANODIZED = Color(0.10, 0.10, 0.11)
STEEL = Color(0.16, 0.16, 0.17)
POLYMER = Color(0.07, 0.07, 0.075)

EXTERIOR_PARTS = (
    ("upper_receiver", upper_parts.upper_receiver, ANODIZED, "anodized_aluminium"),
    ("handguard", upper_parts.handguard, ANODIZED, "anodized_aluminium"),
    ("barrel", upper_parts.barrel, STEEL, "nitrided_steel"),
    ("jam_nut", upper_parts.jam_nut, STEEL, "nitrided_steel"),
    ("flash_hider", upper_parts.flash_hider, STEEL, "parkerized_steel"),
    ("dust_cover", upper_parts.dust_cover, STEEL, "parkerized_steel"),
    ("charging_handle", upper_parts.charging_handle, ANODIZED, "anodized_aluminium"),
    ("clamp_screw_front", lambda: upper_parts.barrel_clamp_screw(507), STEEL, "nitrided_steel"),
    ("clamp_screw_rear", lambda: upper_parts.barrel_clamp_screw(520), STEEL, "nitrided_steel"),
    ("lower_receiver", lower_parts.lower_receiver, ANODIZED, "anodized_aluminium"),
    ("pistol_grip", lower_parts.pistol_grip, POLYMER, "matte_polymer"),
    ("trigger", lower_parts.trigger, STEEL, "nitrided_steel"),
    ("pivot_pin", lambda: lower_parts.takedown_pin(lower_parts.PIVOT_PIN_XZ, lower_parts.MAGWELL_HALF_WIDTH), STEEL, "nitrided_steel"),
    ("takedown_pin", lambda: lower_parts.takedown_pin(lower_parts.TAKEDOWN_PIN_XZ, lower_parts.LOWER_HALF_WIDTH), STEEL, "nitrided_steel"),
    ("selector_axle", lower_parts.selector_axle, STEEL, "nitrided_steel"),
    ("selector_left", lambda: lower_parts.selector_lever(1), STEEL, "nitrided_steel"),
    ("selector_right", lambda: lower_parts.selector_lever(-1), STEEL, "nitrided_steel"),
    ("bolt_catch", lower_parts.bolt_catch, STEEL, "nitrided_steel"),
    ("bolt_release_right", lower_parts.bolt_release_right, STEEL, "nitrided_steel"),
    ("magazine_release_button", lower_parts.magazine_release_button, STEEL, "nitrided_steel"),
    ("magazine_release_lever", lower_parts.magazine_release_lever, STEEL, "nitrided_steel"),
    ("magazine", lower_parts.magazine, POLYMER, "smoked_polymer"),
    ("magazine_floorplate", lower_parts.magazine_floorplate, POLYMER, "matte_polymer"),
    ("stock_hinge", stock_parts.stock_hinge, ANODIZED, "anodized_aluminium"),
    ("stock_strut", stock_parts.stock_strut, ANODIZED, "anodized_aluminium"),
    ("stock_body", stock_parts.stock_body, POLYMER, "matte_polymer"),
    ("stock_latch", stock_parts.stock_latch, POLYMER, "matte_polymer"),
    ("buttpad", stock_parts.buttpad, POLYMER, "rubber"),
)

SEPARATE_PAIRS = (
    ("upper_receiver", "lower_receiver"),
    ("upper_receiver", "handguard"),
    ("handguard", "lower_receiver"),
    ("handguard", "barrel"),
    ("magazine", "lower_receiver"),
    ("pistol_grip", "trigger"),
    ("stock_body", "stock_hinge"),
    ("stock_strut", "lower_receiver"),
    ("charging_handle", "lower_receiver"),
    ("dust_cover", "upper_receiver"),
    ("bolt_catch", "upper_receiver"),
    ("flash_hider", "handguard"),
    ("flash_hider", "barrel"),
    ("jam_nut", "barrel"),
    ("barrel", "upper_receiver"),
    ("charging_handle", "upper_receiver"),
    ("bolt_catch", "lower_receiver"),
    ("pistol_grip", "lower_receiver"),
    ("stock_strut", "stock_body"),
    ("stock_strut", "stock_hinge"),
    ("stock_hinge", "lower_receiver"),
    ("buttpad", "stock_body"),
    ("stock_latch", "stock_body"),
    ("selector_left", "lower_receiver"),
    ("selector_right", "lower_receiver"),
    ("selector_axle", "lower_receiver"),
    ("pivot_pin", "lower_receiver"),
    ("takedown_pin", "lower_receiver"),
    ("magazine_release_button", "lower_receiver"),
    ("magazine_release_lever", "lower_receiver"),
    ("bolt_release_right", "lower_receiver"),
    ("trigger", "lower_receiver"),
    ("magazine", "magazine_release_button"),
    ("magazine", "magazine_floorplate"),
)


@cache
def build_exterior() -> Assembly:
    assembly = Assembly()
    for name, builder, color, material in EXTERIOR_PARTS:
        assembly = assembly.with_part(name, builder(), color=color, material=material)
    for first, second in SEPARATE_PAIRS:
        assembly = assembly.assert_no_interference(first, second)
    return assembly


assembly = build_exterior()
