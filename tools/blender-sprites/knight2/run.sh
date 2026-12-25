#!/bin/bash
# helper for the review rounds: run knight.py with the given args, print the log tail
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/knight2/knight.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
