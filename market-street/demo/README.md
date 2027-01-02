# Sakura Market, playable demo

A third-person WebGL demo: the [Sakura robot](../../sakura-robot) walks, runs and shoots the [SIG MPX](../../sig-mpx) in the [market street](..), drawn with anime ink lines and cel shading. Three.js, Vite, no game engine.

## Run it

```
npm install
npm run dev      # http://127.0.0.1:5180
npm run build    # the finished site, in dist/
```

Serve `dist/` from any web server. It doesn't open from a file path.

Controls: WASD run (S jogs backwards; aiming, firing or walking she keeps facing ahead and strafes), mouse look, left click fire, right click aim, Space jump, C duck, E dodge, Shift walk, T graceful or brisk walk, R reload, V sights, Q swap shoulder, 1 to 5 cute moves, L look, O raised detail, M sound, P frame rate. Phones get touch controls and a lighter street.

## What is where

| | |
|---|---|
| `src/post.js`, `src/steady.js` | ink lines, film curve, and the smoothing across frames that stops shimmer |
| `src/materials.js`, `src/sky.js` | cel shading, shadows, painted sky |
| `src/relief.js` | raised detail on paving, plaster, bark and wood (silhouette parallax occlusion mapping) |
| `src/sakura.js`, `src/player.js` | her clips, foot and hand locking, movement and camera |
| `src/combat.js`, `src/targets.js` | gun, hits, signs and drones |
| `data` | the packed models; `pack.mjs` turns them into JSON for the site, because some hosts don't serve `.bin` or `.glb` files |
| `tools` | how the data was made from a GLB export of the street. They read working files from `/tmp`, so treat them as notes, not a one-step build |
| `checks` | scripted play tests |

## Checks

These need [Playwright](https://playwright.dev) with Chromium. Start `npm run dev` first, then, for example:

```
node checks/play.cjs checks/s3.cjs                   # combat
node checks/play.cjs checks/s4.cjs 844x390 '&phone'  # touch controls
node checks/play.cjs checks/jit2.cjs                 # foot sliding and hand drift
node checks/shim.cjs new trellis street              # how much the picture flickers in slow camera moves
```

`node checks/live.cjs` tests the built site; run `npm run build` and `npm run preview` for it.

## PiX-6: Cat Rescue

A small game on the same street, on its own page in `cat-rescue/`. It uses the demo's street, drawing and movement code from `src/` unchanged, so a better walk or reload shows up in the game too.

```
npm run dev:cats      # http://127.0.0.1:5181
npm run build:cats    # the finished site, in dist-cat-rescue/
```

Five levels, one cat each. Pop the drone that carries the cat, catch the cat before its time runs out, and lead it home to the cat café. A hit scares the cat away from you. Each drone is 1 point, each rescue 5, and each level finished with its cat home 5 more, all multiplied by the level. PiX-6 will not shoot a cat. Bullets are limited: drones drop them, and they stay on the street for a while. Only a cat that gets home gives back some health.

| | |
|---|---|
| `cat-rescue/src/rescue.js` | levels, points, health, and what the cat is doing; the numbers to tune are at the top |
| `cat-rescue/src/cats.js`, `drones.js`, `cafe.js` | the cats, the bunny, bee and bear drones, the café |
| `cat-rescue/src/bullets.js`, `panel.js` | the bullets on the street and in her pockets; the terminal hologram in the screen's corners (500 dots for 100 health) |
| `cat-rescue/src/nav.js` | where cats and drones can go on the street |
| `cat-rescue/checks` | automatic players (`bot.cjs`), single rules (`rules.cjs`), pictures (`views.cjs`), the built page with real input (`live.cjs`) |
