#!/usr/bin/env bash
# Builds PiX-6 and writes the poster: ./build.sh <Bloodshot checkout> [out.png]
# Needs a Bloodshot checkout that has been through ./scripts/bloodshot setup.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; shop="$(cd "$1" && pwd)"; out="$(realpath -m "${2:-$here/../pix-6-blood-poster.png}")"
film="$shop/src/examples/flagship/pix6"
mkdir -p "$film/fonts"; cp "$here"/*.blood "$film/"; cp "$here"/fonts/*.ttf "$film/fonts/"
cd "$shop"
./scripts/bloodshot build pix6
passes="$(mktemp -d)"; trap 'rm -rf "$passes"' EXIT
# Frame 0 is her, frame 1 her jacket. The passes cover her part of the poster, larger than the final size.
BLOODSHOT_AOV_DIR="$passes" BLOODSHOT_AOV=albedo,normal,depth,id,diffuse,matte \
    ./target/pix6 --stills "$passes/stills" --at f0,f1 --size "${PASS_SIZE:-2538x3290}" --set samples=8 --set mesh=0.7
./target/pix6 --poster "$passes" "$out"
