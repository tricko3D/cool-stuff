#!/bin/bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
"$here/hf.sh" snapshot --at "$1" > /dev/null 2>&1
latest=$(ls -dt "$here"/.hyperframes/artifacts/snapshots/*/ | head -1)
ffmpeg -loglevel error -y -pattern_type glob -i "${latest}frame-*.png" -vf "scale=${3:-640}:-1,tile=${4:-4x4}:padding=4" "$2"
