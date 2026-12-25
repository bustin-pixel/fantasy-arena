#!/bin/bash
# tools/blender-sprites/engineer/run.sh [engineer|turret] [args after --]   e.g.  run.sh engineer --quick   |   run.sh turret --dirs se,ne
U="$1"; shift
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/engineer/$U.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
