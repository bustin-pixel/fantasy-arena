#!/bin/bash
# helper for the review rounds: run ghoul.py with the given args, print the log
cd "$(dirname "$0")/../../.."
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/ghoul/ghoul.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
