#!/bin/bash
# run.sh <unit id> [args after --]   e.g.  run.sh razorback --quick   |   run.sh <id> --dirs se,ne --anims attack
v="$1"; shift
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/grove_thornbeast/beast.py -- --variant "$v" "$@" 2>&1 | grep -v "^Blender\|^$"
