#!/bin/bash
# tools/blender-sprites/seraph/run.sh [args after --]   e.g.  run.sh --quick   |   run.sh --dirs se,ne --anims idle,attack
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/seraph/seraph.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
