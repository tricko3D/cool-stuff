export const PART_LABELS = {
  upper_receiver: "Upper receiver", lower_receiver: "Lower receiver", handguard: "M-LOK handguard", barrel: "Barrel, 8 in", jam_nut: "Jam nut",
  flash_hider: "A2-style flash hider", dust_cover: "Ejection port cover", charging_handle: "Charging handle", clamp_screw_front: "Barrel clamp screw",
  clamp_screw_rear: "Barrel clamp screw", pistol_grip: "Pistol grip", trigger: "Trigger", pivot_pin: "Pivot pin", takedown_pin: "Takedown pin",
  selector_axle: "Selector axle", selector_left: "Selector, left", selector_right: "Selector, right", bolt_catch: "Bolt catch and release",
  bolt_release_right: "Bolt release, right", magazine_release_button: "Magazine release, right", magazine_release_lever: "Magazine release, left",
  magazine: "Magazine, 35 rounds", magazine_floorplate: "Floorplate", stock_hinge: "Stock hinge", stock_strut: "Folding strut",
  stock_body: "Telescoping stock", stock_latch: "Stock latch", buttpad: "Buttpad", bolt_carrier: "Bolt carrier", bolt: "Rotating bolt",
  extractor: "Extractor", ejector: "Ejector", cam_pin: "Cam pin", firing_pin: "Firing pin", operating_rod: "Operating rod",
  recoil_guide: "Recoil spring guide", recoil_buffer: "Buffer", charging_bar: "Charging handle bar", gas_piston: "Gas piston", hammer: "Hammer",
  hammer_spring: "Hammer spring", fire_control_pins: "Hammer and trigger pins", trigger_body: "Trigger body", disconnector: "Disconnector",
  bolt_stop: "Bolt stop", feed_lips: "Feed lips", follower: "Follower",
};

const UPPER_LIFT = 105;
const ACTION_LIFT = 185;

export const EXPLODED_MM = {
  upper_receiver: [0, 0, UPPER_LIFT], dust_cover: [0, -55, UPPER_LIFT], clamp_screw_front: [0, 45, UPPER_LIFT], clamp_screw_rear: [0, 45, UPPER_LIFT],
  handguard: [215, 0, UPPER_LIFT], barrel: [90, 0, 38], jam_nut: [118, 0, 38], flash_hider: [150, 0, 38], gas_piston: [90, 0, 68],
  bolt_carrier: [-75, 0, ACTION_LIFT], bolt: [-20, 0, ACTION_LIFT], extractor: [-20, -26, ACTION_LIFT], ejector: [-20, 24, ACTION_LIFT],
  cam_pin: [-20, 0, ACTION_LIFT + 26], firing_pin: [90, 0, ACTION_LIFT], operating_rod: [90, 0, ACTION_LIFT + 24], recoil_guide: [0, 0, ACTION_LIFT + 34],
  recoil_buffer: [-60, 0, ACTION_LIFT + 5], charging_handle: [0, 0, ACTION_LIFT + 62], charging_bar: [14, 0, ACTION_LIFT + 62],
  hammer: [6, 0, 58], hammer_spring: [6, 0, 58], fire_control_pins: [0, -60, 0], trigger_body: [-22, 0, 44], disconnector: [-22, 0, 62], bolt_stop: [14, 0, 48],
  trigger: [0, 0, -26], selector_axle: [0, 60, 0], selector_left: [0, 78, 0], selector_right: [0, -48, 0], bolt_catch: [0, 48, 0], bolt_release_right: [0, -42, 0],
  magazine_release_button: [0, -58, 0], magazine_release_lever: [0, 58, 0], pivot_pin: [0, -64, 0], takedown_pin: [0, -64, 0], pistol_grip: [-22, 0, -52],
  magazine: [30, 0, -120], magazine_floorplate: [37, 0, -148], feed_lips: [30, 0, -120], follower: [30, 0, -120],
  stock_hinge: [-34, 0, 0], stock_strut: [-66, 0, 0], stock_body: [-128, 0, 0], stock_latch: [-128, 0, 22], buttpad: [-152, 0, 0],
};

export const LABELLED_PARTS = [
  "upper_receiver", "lower_receiver", "handguard", "barrel", "flash_hider", "charging_handle", "magazine", "bolt_carrier", "bolt", "hammer", "operating_rod",
  "firing_pin", "recoil_guide", "gas_piston", "trigger", "selector_left", "bolt_catch", "bolt_stop", "stock_body", "stock_hinge", "pistol_grip", "dust_cover",
  "extractor", "disconnector", "follower",
];

export const INSIDE_LABELS = ["bolt_carrier", "bolt", "hammer", "operating_rod", "firing_pin", "recoil_guide", "gas_piston", "bolt_stop", "extractor", "disconnector", "follower"];

export const DECAL_PARENTS = { decal_logo_left: "upper_receiver", decal_stock_left: "stock_body", decal_stock_right: "stock_body" };
export const DEFAULT_DECAL_PARENT = "lower_receiver";

export const XRAY_SHELL = [
  "upper_receiver", "lower_receiver", "handguard", "barrel", "jam_nut", "flash_hider", "dust_cover", "clamp_screw_front", "clamp_screw_rear", "pistol_grip",
  "magazine", "magazine_floorplate", "feed_lips", "stock_hinge", "stock_strut", "stock_body", "stock_latch", "buttpad", "bolt_catch", "bolt_release_right",
  "magazine_release_button", "magazine_release_lever", "bolt_carrier", "charging_handle", "charging_bar",
];

export const CUT_PARTS = [
  "upper_receiver", "lower_receiver", "handguard", "barrel", "jam_nut", "flash_hider", "pistol_grip", "magazine", "magazine_floorplate", "feed_lips",
  "stock_hinge", "stock_strut", "stock_body", "stock_latch", "buttpad", "bolt_carrier", "recoil_buffer", "charging_handle", "charging_bar",
];
export const HIDDEN_WHEN_CUT = ["selector_left", "bolt_catch", "magazine_release_lever", "clamp_screw_front", "clamp_screw_rear"];
