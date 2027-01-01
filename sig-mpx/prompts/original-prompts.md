# The original prompts

The three prompts that shaped the model, in order. Spelling and wording are cleaned up, and only the parts about the model are here.

## 1. The brief

```text
# SIG MPX hero weapon in build123d and Bloodshot

Use the Bloodshot skill for everything in Bloodshot: https://github.com/anomalyco/bloodshot/blob/dev/skills/bloodshot/SKILL.md
Use the CAD Khana skill for build123d: https://github.com/cyberchitta/cad-khana/blob/main/skills/cad-khana/SKILL.md

GOAL
A AAA-quality, game-ready hero weapon of the SIG MPX 9mm, modeled in build123d and finished in Bloodshot. Accurate exterior, with visually accurate animated internals for firing, extraction, ejection and reload. This is for a video game and to show off the CAD plus Bloodshot workflow.

MODEL
- Parametric hard-surface CAD with true-to-reference proportions
- Chamfers, fillets and bevelled edges, draft angles, machining marks, serrations, M-LOK slots, Picatinny top rail, roll pins, screw heads, springs
- Jointed assembly with linear and revolute joints, joint limits, detents and correct pivots
- Visible functional parts: upper and lower receiver, short-stroke gas piston system, bolt carrier group, rotating bolt, extractor, ejector, firing pin, recoil spring assembly, charging handle, ejection port and dust cover, hammer, trigger group, ambidextrous selector, bolt catch and magazine release, magazine with follower, spring and feed lips, cartridges, barrel, muzzle device, handguard, folding or telescoping stock
- No interference through the full range of motion
- Game mesh: clean topology, weighted normals, LODs, consistent texel density, trim sheets, UV padding

LOOK
- PBR metal/roughness, OpenPBR
- Hard-anodized aluminium, Cerakote, matte polymer, nitrided and parkerized steel, brass cases, copper bullets
- Baked normal, AO, curvature, cavity and thickness maps, ORM packing
- Edge wear, cavity grime, dried lubricant, carbon fouling, holster wear, fingerprint smudges, roughness breakup, micro-scratches, anisotropic machining highlights
- Trademark engravings as swappable decals
- Look-dev: studio three-point lighting, HDRI, AgX tone mapping, turntable, macro shots, exploded view, cutaway

QUALITY BAR
- Reference-accurate, measured against reference photos
- Mark anything you can't confirm as an estimate instead of inventing it
- Every moving part moves on its own joint

DONE WHEN
- It looks like a real SIG MPX Gen 2. Side by side with reference photos from the same angles, someone who knows the gun can't spot what's off in silhouette, proportions, receiver lines, controls, markings or finish
- Bloodshot QA passes against those references from every view, including held-back angles
- cad/ has the build123d assembly, STEP and joints.json, with no interference anywhere in the motion
- assets/ has LOD GLBs and KTX2 textures

PHASES
Get the exterior right first and don't touch the internals until it passes. Then the game mesh and textures, then the moving parts. Finish and check one phase before starting the next. At the end of each phase write HANDOFF.md with the goal, decisions made, open issues and exact file paths.

RESEARCH FIRST
Research the real SIG MPX Gen 2 in 9mm before modeling anything. Find photos from every side and close-ups of the controls, receiver, handguard and stock, plus published dimensions, exploded diagrams and parts lists. Save it all to refs/ with a sources.md that lists where each item came from, and flag anything you couldn't confirm.

Then restate the goal, list your assumptions, and wait for my OK before building.

IMPORTANT: this needs to look like a very high quality hand-modeled gun for a Call of Duty cutscene.
```

## 2. Rounder fillets

```text
A lot of the fillets in the reference images are missing from the model. Where they do exist, they look low-poly when they should have enough geometry to be nicely rounded. This affects many of the round parts of the gun. If you were already planning to get to this, let me know.
```

## 3. Photorealistic materials

```text
Much better. Do those things, and do the rest of the coloring too. Get it as photorealistic as possible, for example the surface texture of the metal, rubber and polymer.
```
