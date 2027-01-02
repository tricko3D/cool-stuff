"""bake_video_run.py run_cycle.json   prints RUN_VIDEO_GAIT, 32 rows from the left heel strike.
Legs, boots and hip height are read from the approved MiniMax run (side view, measured by laying cut-outs over every frame).
What a side view cannot show, hips and chest turning, is shaped here. A planted boot is corrected to move back at exactly the ground speed."""
import json, sys
import numpy as np
d = json.load(open(sys.argv[1])); N = 32; U = np.arange(N) / N; TAU = 2 * np.pi; T, SPEED = .78, 3.53
A, B, HIP, BALL = .3567, .3897, .863, np.array([.133, -.086])          # thigh, shin, hip joint height, ankle to ball (ahead, up)
n = len(d['phase']); p = np.arange(n) / n
def fine(v, keep=6):                                                  # the slow waves of a stride only, so nothing jitters
    f = np.fft.rfft(v) / n; f[keep + 1:] = 0
    return lambda u: f[0].real + 2 * sum((f[k] * np.exp(1j * TAU * k * u)).real for k in range(1, keep + 1))
def both(name, skip=()):                                              # left leg and right leg half a stride later are one and the same
    l, r = np.array(d['left_' + name]), np.roll(d['right_' + name], n // 2); w = np.array([.0 if any(a <= (x + .5) % 1 <= b for a, b in skip) else 1. for x in p]); return (l + r * w) / (1 + w)
thigh, shin, foot = fine(both('thigh', [(.9, 1), (0, .1)])), fine(both('shin')), fine(both('foot'))
up = np.array(d['hip_up_mm']); up = fine((up + np.roll(up, n // 2)) / 2000, 4)
M, rad = 1024, np.radians; u = np.arange(M) / M
z = A * np.sin(rad(thigh(u))) + B * np.sin(rad(shin(u))); leg = A * np.cos(rad(thigh(u))) + B * np.cos(rad(shin(u))); pitch = -foot(u)   # pitch: toes down is positive
toe = np.minimum(pitch, 0) + np.maximum(pitch, 0) * .35
def part(v, a): c, s = np.cos(rad(a)), np.sin(rad(a)); return v[0] * c + v[1] * s, -v[0] * s + v[1] * c  # a point of the boot, turned toes-down by a
down, off = 0., .345; stand = u <= off; bz, by = part(BALL, pitch); hz, hy = part(np.array([-.06, -.118]), pitch)
low = np.minimum(by - .032, hy); base = np.mean((leg - low - up(u))[(u > .06) & (u < .28)]); y = base + up(u) - leg
# While the boot stands, its sole is on the ground and its ball moves back with the ground; the correction fades out in the air.
wantz = z + bz; mid = np.interp(.17, u, wantz); fixz = np.where(stand, mid - SPEED * T * (u - .17) - wantz, 0); fixy = np.where(stand, -low - y, 0)
e = int(off * M); s = np.clip((u - off) / (1 - off), 0, 1); fade = s * s * (3 - 2 * s)
for f in (fixz, fixy): f[e + 1:] = f[e] * (1 - fade[e + 1:]) ** 3 + f[0] * fade[e + 1:] ** 3
print('// worst correction of a planted boot, mm: back', round(abs(fixz[stand]).max() * 1000), 'up', round(abs(fixy[stand]).max() * 1000), file=sys.stderr)
z, y = z + fixz, y + fixy; y = np.maximum(y, -np.minimum(by - .032, hy) + np.where(stand, 0, .004))
def soft(v):                                                          # round off the corners at landing and leaving
    k = np.hanning(61); k /= k.sum(); return np.convolve(np.concatenate([v[-60:], v, v[:60]]), k, 'same')[60:-60]
at = lambda v: np.interp(U, np.append(u, 1), np.append(v, v[0])); c = lambda x: np.cos(TAU * (U - x))
rows = np.stack([.040 + 0 * U, at(soft(y)), at(soft(z)), at(pitch), at(toe), .010 * c(.17), base - HIP + up(U) + 0 * U, 0 * U,
                 -9 * c(.95), 1.5 * np.cos(2 * TAU * (U - .1)), -4 * c(.17), 15 * c(.97), 1.5 * np.cos(2 * TAU * (U - .2)), 3 * c(.2)], 1)
print(f'/// The run of the approved video run.mp4, 32 rows from the left heel strike. Made by tools/bake_video_run.py. Cycle {T} s, ground speed {SPEED} m/s.\npub const RUN_VIDEO_GAIT: [[f32; 14]; 32] = [' + ', '.join('[' + ', '.join(f'{x:.4f}' for x in r) + ']' for r in rows) + ']')
