export const FPS = 30;
export const DURATION = 19.8;
export const WIDTH = 1920;
export const HEIGHT = 1080;

export const SPEED = [
  [0, 0.25], [1.5, 0.25], [1.8, 1], [3.6, 1], [3.64, 0.05], [5.3, 0.05], [6.2, 0.03], [7.1, 0.03], [7.2, 0.0012], [8.1, 0.0012],
  [8.4, 0.018], [9.5, 0.018], [10.2, 0.03], [11.2, 0.05], [11.9, 0.3], [17, 1], [19.8, 1],
];

export const ACTIONS = [
  [0.4, "charge"], [2.2, "pull"], [2.35, "release"], [2.85, "pull"], [3, "release"], [3.6, "pull"], [4.6, "release"],
  [6.178, "pull"], [11.2, "release"], [18.35, "pull"], [18.6, "release"],
];

export const CAMERA = [
  [0, -42, 27, 0.44, -0.02, 0.02], [1.35, -18, 20, 0.5, 0.06, 0.01], [2.1, 24, 7, 1.12, 0.1, -0.045], [3.4, 34, 6, 1.06, 0.11, -0.04],
  [3.95, 46, 7, 0.78, 0.25, 0], [4.9, 56, 9, 0.72, 0.23, 0.005], [5.7, 128, 9, 0.98, 0.17, -0.02], [6.3, 180, 5, 0.84, 0.11, -0.035], [6.85, 184, 4, 0.36, 0.118, -0.015],
  [7.45, 184, 4, 0.35, 0.185, 0], [7.95, 183, 4, 0.42, 0.325, 0], [8.35, 183, 4, 0.43, 0.345, 0], [9.35, 183, 5, 0.38, 0.145, 0], [10.9, 187, 6, 0.48, 0.13, -0.015],
  [12.6, 199, 7, 1.8, 0.085, -0.005], [14.2, 205, 8, 1.7, 0.085, 0], [15.1, 210, 10, 0.82, 0.11, 0.19], [16.4, 214, 10, 0.78, 0.05, 0.19],
  [17.8, 148, 6, 1.1, 0.1, -0.045], [19.8, 141, 5, 1.0, 0.1, -0.045],
];

export const SECTION = { opens: [5.5, 6.9], closes: [10.9, 11.9], outside: 0.13, skin: 0.045 };

export const SEPARATION = { starts: 11.1, stagger: 0.03, seconds: 0.95, returns: 16.45, returnStagger: 0.016, returnSeconds: 0.5 };

export const SMOKE_CLEARS = 6.8;
export const CLEARS = 11.5;

export const CAPTION = [12, 14.5];

export const ORDER = [
  "flash_hider", "handguard", "buttpad", "stock_body", "stock_latch", "stock_strut", "stock_hinge", "magazine_floorplate", "magazine", "feed_lips", "follower",
  "pistol_grip", "upper_receiver", "dust_cover", "clamp_screw_front", "clamp_screw_rear", "charging_handle", "charging_bar", "recoil_guide", "recoil_buffer",
  "operating_rod", "bolt_carrier", "cam_pin", "firing_pin", "bolt", "extractor", "ejector", "barrel", "jam_nut", "gas_piston", "hammer", "hammer_spring",
  "disconnector", "trigger_body", "trigger", "bolt_stop", "fire_control_pins", "pivot_pin", "takedown_pin", "selector_axle", "selector_left", "selector_right",
  "bolt_catch", "bolt_release_right", "magazine_release_button", "magazine_release_lever", "lower_receiver",
];

const clamp = (value) => Math.min(Math.max(value, 0), 1);
export const easeBoth = (share) => { const s = clamp(share); return s * s * s * (s * (s * 6 - 15) + 10); };
export const easeOut = (share) => 1 - (1 - clamp(share)) ** 4;
export const easeIn = (share) => clamp(share) ** 3;

export function speedAt(time) {
  const next = SPEED.findIndex(([at]) => at > time);
  if (next < 1) return SPEED.at(next < 0 ? -1 : 0)[1];
  const [[from, a], [to, b]] = [SPEED[next - 1], SPEED[next]];
  return a * (b / a) ** ((time - from) / (to - from));
}

function slopes(column) {
  const rate = (i) => (CAMERA[i + 1][column] - CAMERA[i][column]) / (CAMERA[i + 1][0] - CAMERA[i][0]);
  return CAMERA.map((_, i) => {
    if (i === 0 || i === CAMERA.length - 1) return 0;
    const [before, after] = [rate(i - 1), rate(i)];
    return before * after <= 0 ? 0 : (2 * before * after) / (before + after);
  });
}
const SLOPES = CAMERA[0].map((_, column) => (column ? slopes(column) : []));

export function cameraAt(time) {
  const i = Math.max(0, Math.min(CAMERA.findIndex(([at]) => at > time) - 1, CAMERA.length - 2)) || (time >= CAMERA.at(-2)[0] ? CAMERA.length - 2 : 0);
  const [a, b] = [CAMERA[i], CAMERA[i + 1]];
  const span = b[0] - a[0];
  const s = clamp((time - a[0]) / span);
  const [yaw, pitch, distance, x, y] = [1, 2, 3, 4, 5].map((c) =>
    (2 * s ** 3 - 3 * s ** 2 + 1) * a[c] + (s ** 3 - 2 * s ** 2 + s) * span * SLOPES[c][i] + (3 * s ** 2 - 2 * s ** 3) * b[c] + (s ** 3 - s ** 2) * span * SLOPES[c][i + 1]);
  return { yaw, pitch, distance, x, y };
}

export function sectionAt(time) {
  const { opens, closes, outside, skin } = SECTION;
  if (time <= opens[0] || time >= closes[1]) return { isCut: false, depth: outside, openness: 0 };
  if (time < closes[0]) {
    const openness = easeBoth((time - opens[0]) / (opens[1] - opens[0]));
    return { isCut: true, depth: skin * (1 - openness), openness };
  }
  const closing = easeBoth((time - closes[0]) / (closes[1] - closes[0]));
  return { isCut: true, depth: outside * closing, openness: 1 - closing };
}

export function separationAt(name, time) {
  const index = ORDER.indexOf(name);
  const { starts, stagger, seconds, returns, returnStagger, returnSeconds } = SEPARATION;
  const out = easeOut((time - starts - index * stagger) / seconds);
  const back = easeIn((time - returns - (ORDER.length - 1 - index) * returnStagger) / returnSeconds);
  return out * (1 - back);
}

export const separationSounds = () => ORDER.flatMap((name, index) => [
  { type: "partOut", time: SEPARATION.starts + index * SEPARATION.stagger },
  { type: "partIn", time: SEPARATION.returns + (ORDER.length - 1 - index) * SEPARATION.returnStagger + SEPARATION.returnSeconds },
]);
