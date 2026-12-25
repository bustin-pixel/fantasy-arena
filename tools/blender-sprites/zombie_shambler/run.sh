#!/bin/bash
# helper for the review rounds: run zombie_shambler.py with the given args, print the log
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/zombie_shambler/zombie_shambler.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
