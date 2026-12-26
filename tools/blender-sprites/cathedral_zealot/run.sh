#!/bin/bash
# run.sh [args]   e.g.  run.sh --quick   |   run.sh --dirs se,ne --anims attack   |   run.sh --enter-only
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/cathedral_zealot/heretic_zealot.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
