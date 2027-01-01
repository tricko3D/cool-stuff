#!/bin/sh
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
bloodshot="$root/vendor/bloodshot"
export PATH="$HOME/.bun/bin:$PATH"
(cd "$root/cad" && khana run export_lookdev_glb.py >/dev/null)
cp "$root/cad/outputs/lookdev/exterior.glb" "$bloodshot/target/mpx/exterior.glb"
cd "$bloodshot"
shot() {
  ./target/mpx_lookdev --stills "target/mpx/macro_$1" --at f0 --size 960x540 --scale 1 --set yaw="$2" --set pitch="$3" --set fov=14 --set span="$4" --set aim_x="$5" --set aim_y="$6" >/dev/null 2>&1
}
shot lower_left 205 6 0.30 0.09 -0.06
shot lower_right -25 6 0.30 0.09 -0.06
shot handguard 225 14 0.32 0.30 0.0
shot stock 160 10 0.34 -0.17 -0.03
uv run --quiet --with pillow python - <<'PY'
from PIL import Image
names = ["lower_left", "lower_right", "handguard", "stock"]
sheet = Image.new("RGB", (1920, 1080))
for index, name in enumerate(names):
    sheet.paste(Image.open(f"target/mpx/macro_{name}/f0.png").convert("RGB"), ((index % 2) * 960, (index // 2) * 540))
sheet.save("target/mpx/macro_sheet.jpg", quality=90)
PY
cp target/mpx/macro_sheet.jpg "$root/qa/macro_sheet.jpg"
