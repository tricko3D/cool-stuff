# Sakura model source

Blood source for the pink sakura robot, built with Bloodshot 0.1.0 (Blood 0.0.30).

- `sculpt.blood`: sculpting kit. Units are pixels of the 2x crops of reference sheet 02, one unit is 1.32 mm.
- `body.blood`: head, torso, legs, boots, hatch. `limbs.blood`: arm, hand, jacket. Measurements are the number tables.
- `parts.blood`: the parts list with finish and pivot per part. `main.blood`: meshing, cameras, lights.

## Build
Copy this folder to `src/examples/flagship/sakura/` in a Bloodshot checkout.
Linux needs Clang 19 or newer (`#embed`), FFmpeg dev headers, and wgpu-native v29.0.1.1 in `~/.local/opt/wgpu-29`.

    ./scripts/bloodshot setup && ./scripts/bloodshot build sakura
    ./target/sakura --still target/sheet.png --at f0 --set samples=110 --set denoise=0
    ./target/sakura --still target/turn.png --at f0 --set view=turn --set yaw=35 --set jacket=off
    ./target/sakura --export-glb target/sakura_light.glb --at f0 --set view=model --set detail=light

`tools/ink.py` draws contour lines from Bloodshot's normal, depth and id passes. `tools/iou.py` measures outline overlap with sheet 02.
Ink passes: `BLOODSHOT_AOV_DIR=<dir> BLOODSHOT_AOV=normal,depth,id`, once with `jacket=lines`, once with `jacket=solid`.

## Surface and detail pass
- `surface.blood`: layered paint per vertex (colour, primer, bare metal, grime) driven by how sharply the surface bends, tiled 16-bit normal and roughness maps, printed markings.
- `hardware.blood`: screws seated by ray, hoses, hip charm, decal placement.
- `--set detail=draft` is the quick look, `full` the final. No `Material3D.weather`, so the Vulkan ray tracing path works.

## Rig and poses
- `rig.blood`: 66 joints with humanoid names (each ear has its own, `leftFin` and `rightFin`), rest pose = turnaround pose with identity rotations. Two-bone reach for arms and legs, fingers that fold until they rest on the gun, soft parts (jacket, hoses, wrist bellows) weighted between two joints.
- `poses.blood`: test poses after reference sheet 10. `--set view=turn --set pose=rest|ready|aim|hug|shoulder|ears`. The sheet view always shows the rest pose.
- `assets/mpx_render.glb`: the SIG MPX from `sig-mpx/`, textures repacked by `tools/mpx_for_bloodshot.py` because Bloodshot does not read KTX2. Run from the Bloodshot checkout, the path is relative to it.
- Tiled maps are laid on each part's own UVs, so they travel with her when she moves.

## Clips and the browser version

`motion.blood` holds her clips: `--set view=turn --set clip=walk --set loops=3` plays one. They run at 60 frames a second:
idle, walk, walk_video, run, walk_back, strafe_left, strafe_right, crouch_idle, crouch_walk, jump, fall, land, aim, fire, reload,
dodge, cute_hug, cute_nap, cute_twirl, cute_ears, cute_pat. `stance.blood` turns a row of numbers (body, feet, gun, hands)
into a pose, and keyed clips are curves between such rows, with both arms solved onto the gun afterwards. The stride tables in
`gait_data.blood` were measured from motion made with the Ajian Motion engine (MIT licence) by `tools/bake_gait.py`; `walk_video` is read from a generated video (`gait_video.blood`).

Six helper joints per side keep bending parts full: shoulder cap, elbow, wrist, hip, knee and forearm. They take a share of their
neighbour's turn in `solve` (rig.blood), so clips never set them. The forearm shell takes 35% of the hand's twist, and the jacket
shoulders and every hose bend over three joints instead of two.

## Anime look

`--set anime=paint` and `--set anime=coat` render the passes, `tools/anime.py` draws the picture (numpy, scipy, Pillow):

    BLOODSHOT_AOV_DIR=target/paint BLOODSHOT_AOV=albedo,normal,depth,id,diffuse,matte ./target/sakura --stills target/p \
        --at f0,f1,f2 --size 2560x1440 --set view=turn --set clip=walk --set anime=paint
    (the same with coat)
    python tools/anime.py target/paint target/coat target/out 720

Render the passes at twice the final size; passes are named by frame. `anime=off`, the default, is her normal look.

`../model/sakura_game.glb` is the light version: metres, Y up, facing +Z, origin between her feet, 66 joints with
humanoid names, meshopt and WebP. The `MPX` node sits under `rightHand` with `magazine`, `charging_handle`, `trigger`,
`bolt_catch` and the empties `muzzle`, `eject`, `grip_left`, `sight`. Clips play in place; `extras.speed` is the ground
speed in metres per second, `extras.heading` its direction in degrees toward her left, `plant_left` and `plant_right` when each
boot is down. Three display faces are separate meshes, `eyes`, `eyes_hearts` and `eyes_asleep`: show one at a time,
`extras.faces` lists when to switch. `reload` also moves the `magazine` node, with `mag_out`, `mag_in`, `bolt_release` times. To rebuild it: run the film once with `--set game=yes`, then `tools/game_glb.py` and
`tools/game_pack.mjs`. `tools/check_gait.py` measures foot sliding, `tools/check_hands.py` whether hands and forearms go through the gun.
