# Building the market street

1. Copy these `.blood` files into `src/examples/flagship/market/` of a Bloodshot checkout (real files, not links).
2. Build: `./scripts/bloodshot build market`
3. Render a still:

```
./target/market --still A.png --at f0 --set view=A --set samples=256 --size 1920x1080 --scale 1
```

| Setting | Values |
|---|---|
| `view` | `A`, `E` (down the street), `B` (looking back at the greenhouse), `loop`, `left`, `right`, `stall`, `over`, `map`, `w1` to `w9` (a walk round at the robot's eye height), or `prop` for one prop alone |
| `prop` | with `view=prop`: `crate`, `counter`, `vendor`, `bin`, `cherry` and the others listed in `main.blood` |
| `detail` | `full` (default) or `draft` |
| `samples` | light paths per pixel |
| `denoise` | denoiser passes, 0 to 6 |
| `sun` | strength of the sun, 1 as designed; 0 renders the shadow side alone |

Files: `kit` (shapes), `surface` (materials and wear), `joinery` (wooden props), `hardware` (carved and metal props), `plants`, `building`, `far` (towers), `sky`, `world` (layout and cameras), `main` (renderer).

Lengths are metres. The lane is 3.4 m between kerbs. The plan is drawn straight and bent afterwards by `swing` in `world.blood`. Railings, walls and steps are sized for a 1.67 m character, and every edge she can reach is fenced. The greenhouse and deck are moved by the two lines `deck_at` and `glass_at`.

## Painted shadows on stills

Render a view twice, once as usual and once with `--set sun=0`, then repaint the shadows:

```
python3 paint_shadows.py full.png shade.png out.png
```

Needs Python with numpy, scipy and Pillow. For high or far views use `paint_shadows.py full.png shade.png out.png 1 corners`, which keeps building corners straight. It suits stills only: the brush edges would shimmer in a moving shot.
