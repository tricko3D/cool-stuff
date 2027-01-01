# Source files

Display geometry for games and renders. Widths, depths and internals are estimates, and none of it is meant for manufacturing.

| Folder | What is in it |
|---|---|
| [`cad/`](cad) | build123d source for every part, the joints and the collision check. `outputs/` has the STEP and STL files |
| [`look/`](look) | Blood files for Bloodshot: textures, decals, lighter meshes, studio renders and the timelapse |
| [`game/`](game) | Blender file with the unwrapped meshes, plus the scripts for UVs, baking and GLB export |
| [`tools/`](tools) | Outline tracing, silhouette scoring, photo comparison and packaging |
| [`history/`](history) | The CAD code at each revision, which the timelapse plays back |
| [`film/`](film) | Scripts that turn the history into the timelapse |
| [`sigmox-film/`](sigmox-film) | HyperFrames project for the demo film, with its sound |
| [`refs/sources.md`](refs/sources.md) | Links to every reference used. The photos and manuals belong to their owners, so they are not here |
| [`qa/three_load/`](qa/three_load) | Small page that tests the GLBs in Three.js |

`assets` and `web` are links to `../model` and `../demo`, because the scripts look for those names. On Windows, turn on symlinks in Git before cloning.

## Tools

- [build123d](https://github.com/gumyr/build123d) 0.13 and [CAD Khana](https://github.com/cyberchitta/cad-khana) at `99ef386`
- [Bloodshot](https://github.com/anomalyco/bloodshot) at `747cfdb`, cloned to `vendor/bloodshot`
- [Blender](https://www.blender.org) 5.3
- [KTX-Software](https://github.com/KhronosGroup/KTX-Software) 4.4.2
- [HyperFrames](https://github.com/heygen-com/hyperframes) at `907f90b`, cloned to `vendor/hyperframes`, for the demo film only
- FFmpeg, Node.js and [uv](https://github.com/astral-sh/uv)

## Rebuild

Run everything from this folder unless a step says otherwise. Steps 1 to 9 make the exterior, step 10 the internals. Check the CAD at any time with `cd cad && khana check assembly.py`.

1. `cd cad && khana run export_game_mesh.py`. `PARTS` and `LEVELS` limit the work.
2. `blender --background --factory-startup --python game/build_lod0.py -- "$PWD/cad/outputs/game" "$PWD/game/mpx.blend"`
3. `blender --background --factory-startup game/mpx.blend --python game/unwrap.py -- "$PWD/game/mpx_uv.blend"`. The result of steps 2 and 3 is already here as `game/mpx_uv.blend`.
4. Run `game/bake.py` into `game/bakes`, then `game/bake_masks.py` into `game/masks`. Both run on `mpx_uv.blend` with `-- <set> <comma-separated parts> <folder>`.
5. Run `game/raw_maps.py -- game/bakes vendor/bloodshot/target/mpx/maps`, and copy `game/masks/*.u16` there.
6. Copy `look/*.blood` to `vendor/bloodshot/src/examples/studies/`. Write `cad/outputs/game/grip_panel.json` as little-endian float32 pairs to `grip_panel.f32` in the maps folder. Build `mpx_textures` and run it with `upper lower furniture`. Build `mpx_decals` and run it with `sig`, then `neutral`.
7. Run `game/export_glb.py -- <maps folder> cad/outputs/game/cartridge sig vendor/bloodshot/target/mpx/game.glb` on `mpx_uv.blend`.
8. In `vendor/bloodshot`, build `mpx_lods`, then run `mpx_lods 0.2 target/mpx/lods/lod1` and `mpx_lods 1.0 target/mpx/lods/lod2`.
9. Run `game/assemble_assets.py lods <game.glb> <lods folder> assets`, then `game/assemble_assets.py texture <ktx> <png> <ktx2> <albedo|orm|normal>` for each map.
10. Run `game/export_internals.py` for the internals GLB and its two textures, and copy `cad/joints.json` to `assets/joints.json`.

`tools/trace_profiles.py`, `tools/silhouette_check.sh` and `tools/photo_match.sh` need the reference images, which you have to collect yourself from the links.

## Demo film

`sigmox-film/sync.sh` copies the demo and model in. After that, `sigmox-film/hf.sh` takes the HyperFrames commands: `lint`, `check`, `preview` and `render`. Run `npm install` in `web` first.
