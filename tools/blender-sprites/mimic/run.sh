#!/bin/bash
# tools/blender-sprites/mimic/run.sh [args]   e.g.  run.sh --suits silver --clips still
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/mimic/mimic.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
