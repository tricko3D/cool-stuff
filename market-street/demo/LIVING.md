# How she notices the world

Her clips (walk, run, idle, aim) give the style. `src/living.js` adds what depends on where she is. `src/sakura.js` calls it in this order every frame:

1. `begin`: measures her speed, turning and acceleration, then looks around (`sense`). Ceiling, walls and slope take turns, one per frame.
2. Clips play. `hips` bends hips, back and head: lean, landing, wall tip, duck.
3. Boots: each is put on the ground with two-bone leg IK. `plan` picks the next spot while the boot is in the air.
4. Gun and hands follow the chest. `clear` lifts the gun off a high thigh.
5. `finish`: ears, jacket and hood swing behind.

| Feature | How | Tune in `LIVING` |
|---|---|---|
| Planted boots | The ball of the foot stays where it landed, and so does its direction. If the hip gets too far away the heel lifts, then the boot lets go. | `foot.heel`, `foot.twist` |
| Slopes | Three extra rays at landing give the tilt along and across the boot. | `foot.slope` |
| Stairs | The landing spot moves up to 16 cm until neither heel nor toes would cut into a stair. | `foot.seek`, `foot.rise` |
| Hips | Follow the lower boot. At a run, only the boot that carries her counts. | `foot.low`, `foot.follow` |
| Ducking | Every surface in a 34 cm wide corridor ahead is cut into slices, and the lowest point above the ground counts. Below `pass` (1.37 m) it is a wall, for her back and for her body alike. Ears fold first, then the helmet comes down by what is missing. | `duck` |
| Side lean | If only one side of the corridor is blocked, she leans the other way. | `wall.side` |
| Walls | Shoulders tip and turn away. Both hands stay on the gun. | `wall` |
| Looking | The head follows `living.interest` (a world position or null), or leads into a turn. | `look` |
| Weight | Springs for start, stop, turn and landing. | `lean`, `drop` |
| Directions | `src/gait.js` makes strafes, diagonals and backing up, upright and crouched, when the page loads, from her walk and run: the body comes from those clips (backwards in time when she backs up), the boots get new paths towards where she goes, set apart so that they never touch. | `STEPS` in `gait.js`, `PACE` in `player.js` |
| Legs apart | Shins and boots keep 11 cm between their middles. The leg in the air goes round the one that stands, also in fast turns. | `LEGS` in `sakura.js` |
| Jump and landing | `src/jump.js`: running, her legs follow the approved running-jump video, stretched over the real flight time. On the spot, legs and back follow Patrick's standing-jump video, matched to the flight by height: a deep squat, long legs on the way up, a tuck at the top, toes first, a deep soft catch. She lifts the gun off her thighs while she is folded. Her hips then hit a spring with their real falling speed, and she runs on from the boot that touches first. | `LEAP` in `jump.js`, `drop` |
| Reload | `src/reload.js`: body, gun and elbows follow Patrick's reload video. The old magazine falls out and lands on the ground; the box on her right thigh holds a whole magazine, upside down, and its lid opens on its own hinges at the back edge, out of the way of her hand. The magazine lies still until her fingers have closed on it, and from there to the gun it is fixed in her hand (`HOLD`, fitted to the real surfaces): her hand moves, the magazine only follows. It lines up under the gun first, then goes in along one straight line. If a stride takes the box out of reach, her upper body leans after it; crouched she comes up for it (`rise`), and running she reaches on the beat when that thigh swings back (`beat`). `checks/lid.cjs` and `checks/gunarm.cjs` look for her hand in the lid and the gun in her arm. `checks/mag.cjs` measures all of that (still, drift, tilt, line, finger contact); `checks/reload.cjs` looks for her hand, arm or the magazine inside her body. | `RELOAD`, `HOLD` in `reload.js` |
| Variation | Every step draws small differences; standing, they wander. | `step`, `rest` |

In the air, in a dodge and in the cute moves the ground and ceiling parts fade out. `living.on = 0` turns everything off.

**Connect it to a world:** set `body.living.solid` to a `Solid` (src/collide.js). It needs `floor`, `ray` and `gather`. Solid kinds are listed in `HARD`; leaves and blossoms are not among them, so she walks through those.

**Add something:** read the world in `sense`, keep a spring for it, and use the spring in `hips`.

**Checks:** `checks/aware.cjs` (stairs and paving), `checks/jit2.cjs` (boot sliding and hands), `checks/aim.cjs`, `checks/heel.cjs` (boots lie flat again after a slope).
