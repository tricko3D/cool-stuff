# One prompt

The original prompts joined into one, plus the things they missed. Each addition comes from something that had to be found and fixed along the way. I have not run this exact prompt from start to finish.

To make a different object, change the subject, the reference list and the part list.

```text
# SIG MPX Gen 2 hero weapon in build123d and Bloodshot

Use the Bloodshot skill for everything in Bloodshot: https://github.com/anomalyco/bloodshot/blob/dev/skills/bloodshot/SKILL.md
Use the CAD Khana skill for build123d: https://github.com/cyberchitta/cad-khana/blob/main/skills/cad-khana/SKILL.md
Use Blender only for UV unwrapping and baking, and the Khronos ktx tool for KTX2 textures.

GOAL
A game-ready hero model of the SIG MPX Gen 2 in 9mm: 8 inch barrel, M-LOK handguard, telescoping and folding stock, 35-round magazine, A2-style flash hider. It must hold up in a Call of Duty cutscene close-up and look hand-modeled by a senior weapon artist. Display geometry for a game, with every part as its own mesh.

1. RESEARCH
- Pick one exact variant and generation. Tag every reference with its variant, and never mix in features from another one without saying so.
- Collect side profile drawings, photos of both sides, top, bottom, front and rear, and close-ups of the controls, receiver, handguard, grip, magazine and stock. Look hardest for top, front and rear views: without them every width is a guess.
- Save everything to refs/ with a sources.md saying where each item came from and what it confirms. References are private and never ship with the model.
- Set the scale from a known standard on the gun. Picatinny slots repeat every 10.008 mm.
- Mark every dimension as measured, secondary source or estimate. Never invent one silently.
- Hold back a few photo angles for the final check.
- Restate the goal, list your assumptions, and wait for my OK.

2. EXTERIOR SHAPE
- Trace the side outlines from the drawings, then rebuild them with true arcs, tangent lines and splines. Never type a curve as a row of short straight segments.
- Get proportions and silhouette right first, then the large forms, then the small details.
- Every edge that is rounded on the real gun gets a real fillet, close to its real radius. If a fillet fails or has to shrink, report it and fix the outline or the order of operations. Never fall back silently to a smaller fillet, a chamfer or a sharp edge.
- Round parts must look round in a close-up, both in outline and in shading.
- Model depth, not flat plates: milled scallops, recessed control bays, raised magwell plates, pockets, lips, stepped transitions and casting edges.
- Hollow parts are hollow with believable walls: handguard, receivers and magazine. Overlap touching parts slightly inside so no light leaks through the seams.
- Controls have their real shapes, not boxes and cylinders: selector, bolt catch, magazine release, trigger, pins, screws, serrations, dust cover with its hinge spring.
- The grip is a smooth loft with rounded sections. The stock and buttpad follow rear and side photos.
- The magazine is a curved hollow body with a separate floorplate, feed lips, follower, spring and visible rounds.

3. CHECK THE SHAPE, THEN REPEAT
- Render from the same angles as the photos with matched cameras, and put them side by side. Silhouette scores help, but they don't prove likeness.
- Render close-ups of every area: receiver, controls, handguard, muzzle, grip, magazine, stock.
- After each pass, list what still looks wrong compared with the photos, worst first, fix it, and compare again. Don't wait for me to point out missing fillets or flat areas.
- Check that every part is a single valid solid and that parts don't cut into each other.
- Stop for my review when you can't find a visible difference. Don't start the next phase before I say the exterior passes.

4. GAME MESH
- Clean topology, weighted normals, no open edges, no overlapping UVs, enough UV padding.
- Even texel density across all parts, with 4096 px texture sets.
- Bake normal, AO, curvature, cavity and thickness from a high-detail version.
- Three LODs. Simplify by a maximum surface deviation in millimetres, not by a triangle percentage, so the silhouette never tears.
- Keep very fine detail, such as magazine dimples and grip texture, in the normal map.
- On export, scale node positions as well as meshes, and check that no part is missing or misplaced.

5. MATERIALS
- Photorealistic PBR. Each material must be recognisable without its color, from roughness and surface relief alone.
- Blasted hard-anodized aluminium on the receivers and handguard, moulded polymer with stipple on the grip, fine leather grain on the stock, turned and milled steel, nitrided barrel, phosphate finish, soft rubber on the buttpad, brass cases and copper bullets.
- Smoked translucent magazine with the rounds visible and sharp inside.
- Vary the roughness at several scales. Keep grain and stipple at real-world size.
- Wear follows use: bright thin edges where hands and gear touch, grime in the cavities, soot near the muzzle and the ejection port. Keep it restrained.
- Markings and logos as separate swappable decals, with a neutral set.
- Judge the materials in studio light and under an HDRI, next to photos, in wide shots and in macro.

6. MOVING PARTS
- Bolt carrier, rotating bolt, extractor, ejector, firing pin, cam pin, operating rod, recoil springs, gas piston, hammer, trigger, disconnector, bolt stop, charging handle, dust cover, selector, magazine, follower and stock. Each is its own mesh on its own joint.
- These are visual parts for animation. Mark their shapes and dimensions as estimates unless a source confirms them.
- Write joints.json with the pivot, axis, limits and detents of each one.
- Move everything through its full range and check for interference across the whole motion, not only at rest.
- Check the cutaway and the exploded view. Nothing should be empty, floating or missing.

DELIVER
- cad/ with the build123d source and joints.json
- assets/ with three LOD GLBs, the internals GLB and KTX2 textures, validated and loaded once in a real viewer without errors
- Close-up renders and the photo comparisons
- HANDOFF.md after each phase: goal, decisions, open issues, estimates and exact file paths

DONE WHEN
- Next to reference photos from the same angles, including the held-back ones, someone who knows the gun can't spot what's off in silhouette, proportions, receiver lines, controls, markings or finish.
- No curve looks faceted and no edge looks unnaturally sharp in a close-up.
- Every part exists on its own, moves on its own joint and passes the interference check.
- Anything you couldn't verify is listed plainly.
```
