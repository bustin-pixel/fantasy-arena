#!/bin/bash
# helper for the review rounds: run lich.py with the given args, print its log
cd "$(dirname "$0")/../../.."
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/lich/lich.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
