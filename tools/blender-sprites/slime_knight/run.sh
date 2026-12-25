#!/bin/bash
# helper for the review rounds: run slime_knight.py (or blob.py with BLOB=1) with the given args, print the log
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
S=slime_knight.py; [ -n "$BLOB" ] && S=blob.py
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/slime_knight/$S -- "$@" 2>&1 | grep -v "^Blender\|^$"
