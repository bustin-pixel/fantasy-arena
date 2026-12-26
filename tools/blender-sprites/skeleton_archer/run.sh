#!/bin/bash
# helper for the review rounds: run skeleton_archer.py with the given args, print the log
cd "$(dirname "$0")/../../.."
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/skeleton_archer/skeleton_archer.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
