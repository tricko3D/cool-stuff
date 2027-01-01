#!/bin/bash
set -eu
cd "$(dirname "$0")"
ffmpeg -loglevel error -y -i film/sigmox-raw.wav -af "volume=${1:-4}dB,aresample=192000,alimiter=limit=0.8:attack=1:release=60:level=disabled,aresample=48000" -c:a pcm_s16le assets/sigmox-sound.wav
ffmpeg -hide_banner -i assets/sigmox-sound.wav -af ebur128=peak=true -f null - 2>&1 | tail -16 | grep -E "  I:|Peak:"
