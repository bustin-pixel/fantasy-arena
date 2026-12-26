#!/bin/bash
# tools/blender-sprites/grove_pod/run.sh [args]
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/grove_pod/spore_pod.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
