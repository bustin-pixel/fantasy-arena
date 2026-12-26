#!/bin/bash
# busts.sh : every frame of the three portraits into out/, a few Blenders at once. Then: node export.cjs
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for a in "archivist 0 1 2 3" "archivist 4 5 6 7" "grubbins 0 1 2" "grubbins 3 4 5" "smith 0 1 2" "smith 3 4 5"; do (timeout 300 "$B" -b --factory-startup -P busts.py -- $a 2>&1 | grep -E "rror|line [0-9]" | head -6) & done; wait
