#!/bin/sh
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
bloodshot="$root/vendor/bloodshot"
export PATH="$HOME/.bun/bin:$PATH"
(cd "$root/cad" && khana run export_lookdev_glb.py >/dev/null)
mkdir -p "$bloodshot/target/mpx"
cp "$root/cad/outputs/lookdev/exterior.glb" "$bloodshot/target/mpx/exterior.glb"
cd "$bloodshot"
./target/mpx_lookdev --stills target/mpx/matte_left --at f0 --set yaw=180 --set look=matte >/dev/null
./target/mpx_lookdev --stills target/mpx/matte_right --at f0 --set yaw=0 --set look=matte >/dev/null
uv run --quiet --with pillow --with numpy python "$root/tools/overlay.py" "$root/refs/profiles/native/p025_img1_1239x407.png" target/mpx/matte_left/f0.png "$root/qa/overlay_left.png" --view left --masks "$root/qa/masks"
uv run --quiet --with pillow --with numpy python "$root/tools/overlay.py" "$root/refs/profiles/native/p026_img0_1280x489.png" target/mpx/matte_right/f0.png "$root/qa/overlay_right.png" --view right --masks "$root/qa/masks"
for view in left right; do
  ./scripts/bloodshot image diff "$root/qa/masks/${view}_reference.png" "$root/qa/masks/${view}_model.png" --json
done
