#!/bin/bash
# tools/blender-sprites/bloater/run.sh <bloater|bloatling> [args]   e.g.  run.sh bloater --quick   |   run.sh bloatling --dirs se,ne --anims attack
U="$1"; shift
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/bloater/bloater.py -- --unit "$U" "$@" 2>&1 | grep -v "^Blender\|^$"
