#!/bin/bash
export HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1
cd "$(dirname "$0")"
exec node ../vendor/hyperframes/skills/hyperframes/scripts/plugin-cli.mjs "$@"
