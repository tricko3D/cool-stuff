# Building the market street

1. Copy these `.blood` files into `src/examples/flagship/market/` of a Bloodshot checkout (real files, not links).
2. Build: `./scripts/bloodshot build market`
3. Render a still:

```
./target/market --still A.png --at f0 --set view=A --set samples=256 --size 1920x1080 --scale 1
```

| Setting | Values |
|---|---|
| `view` | `A`, `E` (down the street), `B` (looking back at the greenhouse), `loop`, `left`, `right`, `stall`, `over`, `map`, or `prop` for one prop alone |
| `prop` | with `view=prop`: `crate`, `counter`, `vendor`, `bin`, `cherry` and the others listed in `main.blood` |
| `detail` | `full` (default) or `draft` |
| `samples` | light paths per pixel |
| `denoise` | denoiser passes, 0 to 6 |

Files: `kit` (shapes), `surface` (materials and wear), `joinery` (wooden props), `hardware` (carved and metal props), `plants`, `building`, `far` (towers), `sky`, `world` (layout and cameras), `main` (renderer).

Full detail stores about 16 million triangles and places about 33,500 instances. Lengths are metres. The lane is 3.4 m between kerbs. The greenhouse and deck are moved by the two lines `deck_at` and `glass_at` in `world.blood`.
