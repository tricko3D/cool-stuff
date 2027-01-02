# PiX-6 Blood poster

PiX-6, a mascot for the [Blood](https://github.com/anomalyco/blood) programming language, on a 4K poster written entirely in Blood with [Bloodshot](https://github.com/anomalyco/bloodshot).

![PiX-6 waving next to the Blood logo](pix-6-blood-poster.png)

It started as an AI picture made with **Nano Banana 3**. This is a remake of that picture with no AI image in it: she is a real 3D model, and the light, ink lines, logo, name tag, print wear and paper are all computed by the code in [`source`](source).

- [`pix-6-blood-poster.png`](pix-6-blood-poster.png): the finished poster, 3840 x 2160.
- [`source`](source): the Blood program.
- [`reference`](reference): the Nano Banana 3 picture it was matched to. AI-generated, for comparison only.
- [`PROMPT.md`](PROMPT.md): the prompt.

## How long it took

About 23 minutes from the prompt to the push. Roughly 10 of those were work; the rest was rendering, compiling and downloads. The split is estimated from command timings. She already existed as a 3D model: PiX-6 is [Sakura](../sakura-robot) in new colours, with a new chest plate, eyes and markings, and that modelling time is not counted here.

It was rendered in the cloud on four CPU cores, with no GPU. A clean run, from compiling to the finished 4K poster, takes about 2 minutes there.

## How it works

1. `body`, `limbs`, `hardware` and `parts` sculpt her as distance fields, `rig` and `pose` put her in the wave, and `paint` gives each part one flat colour.
2. `main` traces two sets of passes under one hard sun: her, and her clear jacket.
3. `ink` turns those passes into clean shadow shapes and even pen lines.
4. `lettering` draws the stencil logo, drop, tape and printer's marks as shapes, and `poster` puts everything together.

## Build

Set up a Bloodshot 0.1.0 checkout (Blood 0.0.30) with its own `./scripts/bloodshot setup`, then:

    ./source/build.sh path/to/bloodshot

On Linux this takes a few minutes on four CPU cores (set `BLOODSHOT_TRACE=cpu`). It was tested on Linux only.

## Credits

Code and poster are under the repository's MIT license. The small lettering is set in JetBrains Mono, under the [SIL Open Font License](source/fonts/OFL.txt). The pose follows a frame of "Wave on a run" from [Ajian Motion](https://github.com/Ajian-Motion/ajian-motion) (MIT).
