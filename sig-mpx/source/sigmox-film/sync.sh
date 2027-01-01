#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
python3 tools/package_artifact.py > /dev/null
rsync -a --delete dist/artifact/three/ sigmox-film/three/
rsync -a --delete --exclude interface.js --exclude prompts.js --exclude main.js dist/artifact/src/ sigmox-film/src/
rsync -a dist/artifact/assets/ sigmox-film/assets/
cp sigmox-film/film/seeded.js sigmox-film/src/random.js
