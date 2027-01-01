#!/bin/bash
set -u
cd "$(dirname "$0")/../vendor/bloodshot"
export BLOODSHOT_DENOISE=oidn BLOODSHOT_DENOISE_QUALITY=balanced
frames=4392 window=240 output=target/mpx/master
mkdir -p "$output"
for ((first = ${1:-0}; first < ${2:-$frames}; first += window)); do
  last=$((first + window < frames ? first + window : frames))
  part=$(printf '%s/part_%05d.mov' "$output" "$first")
  for attempt in 1 2 3; do
    [ -s "$part" ] && break
    perl -e 'alarm shift; exec @ARGV' 900 ./target/mpx_timelapse --render "$part" --preset prores \
      --from "f$first" --to "f$last" --no-audio --shutter-samples 1 --size 1920x1080 --scale 2 \
      --set "load_from=$(bc -l <<<"$first/60-0.05" | sed 's/^-.*/0/')" --set "load_to=$(bc -l <<<"$last/60+0.05")" \
      --set samples=8 2>&1 | grep -v '^render:' | cut -c1-220
  done
  [ -s "$part" ] || { echo "FAILED at frame $first"; exit 1; }
done
echo finished
