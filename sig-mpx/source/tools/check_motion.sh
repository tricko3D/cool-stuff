#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../cad"
khana run motion.py > /dev/null
blender=$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)
logs=$(mktemp -d)
workers=6
pids=()
for index in $(seq 0 $((workers - 1))); do
  "$blender" --background --factory-startup --python check_motion.py -- "$index" "$workers" > "$logs/$index.txt" 2>&1 &
  pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
sort -u <(grep -h "OVERLAP\|OPEN\|CHECKED\|Error" "$logs"/*.txt)
cmp joints.json ../assets/joints.json
