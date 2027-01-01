#!/bin/sh
set -eu
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root/vendor/bloodshot"
shot() {
  ./target/mpx_lookdev --stills "target/mpx/match_$1" --at f0 --size 1280x720 --scale 1 --set look=product --set yaw="$2" --set pitch="$3" --set fov="$4" --set span="$5" --set aim_x="$6" --set aim_y="$7" >/dev/null 2>&1
}
shot upper_right 0 0 8 0.30 0.135 0.012 & shot lower_left 184 -2 14 0.26 0.095 -0.045 & wait
shot lower_right 0 0 14 0.16 0.062 -0.035 & shot front_right 38 -4 30 0.74 0.12 -0.06 & wait
shot side_right 0 0 10 0.80 0.09 -0.06 & shot hero_left 205 5 20 0.72 0.10 -0.06 & wait
uv run --quiet --with pillow python -I "$root/tools/photo_match.py" "$root/refs/photos" target/mpx "$root/qa"
