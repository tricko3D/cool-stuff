# SIG MPX

A game-ready model of the SIG MPX Gen 2 in 9mm: 8 inch barrel, M-LOK handguard, telescoping and folding stock, and a 35-round magazine. Every part is its own mesh, inside and out.

I made it with AI by writing prompts. The shape is build123d code, the look was finished in Bloodshot, and Blender did the UV unwrap and the bakes.

## Videos

- [Demo film](videos/demo.mp4): 20 seconds, with sound. Cocking, firing, slow motion, section view and every part coming apart.
- [Build timelapse](videos/timelapse.mp4): 73 seconds, no sound. The gun being built line by line in CAD, then as a game mesh.

## WebGL demo

Fire it, reload it, rack it, jam it, fold the stock, look inside and take it apart. You need [Node.js](https://nodejs.org).

```bash
git clone https://github.com/tricko3D/cool-stuff.git
cd cool-stuff/sig-mpx/demo
npm install
npm start
```

Then open http://127.0.0.1:8140. The code is in [`demo/`](demo), and it uses the files in `model/`.

## Model

| File | What it is |
|---|---|
| [`mpx_lod0.glb`](model/mpx_lod0.glb) | Full detail, about 300,000 triangles including the rounds |
| [`mpx_lod1.glb`](model/mpx_lod1.glb) | Medium detail, about 134,000 triangles |
| [`mpx_lod2.glb`](model/mpx_lod2.glb) | Low detail, about 49,000 triangles |
| [`mpx_internals.glb`](model/mpx_internals.glb) | 19 internal parts: bolt, carrier, hammer, spring guide, trigger group and more |
| [`joints.json`](model/joints.json) | The pivot, axis and limits of every moving part |
| [`textures/`](model/textures) | PBR textures: albedo, normal, and packed occlusion, roughness and metalness. `half/` has smaller copies for phones |

- Keep the `textures` folder next to the GLB files. They load it by relative path.
- The textures are KTX2, which not every 3D app can open. Three.js loads everything with `GLTFLoader` and `KTX2Loader`.
- `mpx_internals.glb` has no material links. Use `internals_albedo.ktx2` and `internals_orm.ktx2` on it.
- The markings are separate decals. Swap `decals_sig_*` for `decals_neutral_*` to get a version without the logos.

Side profiles were traced from drawings. Widths, relief depths, small radii, markings and the internals are estimates. This is display geometry for games and renders.

## Source

[`source/`](source) has everything used to make it: the build123d CAD, STEP and STL files, the Blood files for Bloodshot, the Blender file, the baking and export scripts, every CAD revision, and the code for both videos.

## Prompts

- [One prompt](prompts/one-prompt.md): everything joined, plus what the first prompts missed. Start here.
- [The original prompts](prompts/original-prompts.md): the ones I used, cleaned up.

[MIT license](../LICENSE). It covers this work, not SIG SAUER's names and logos.

Fan-made. Not affiliated with or endorsed by SIG SAUER. SIG SAUER and MPX are trademarks of their owner.
