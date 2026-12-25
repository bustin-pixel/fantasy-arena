#!/bin/bash
# helper for the review rounds: run berserker.py with the given args, print the log
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/berserker/berserker.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
