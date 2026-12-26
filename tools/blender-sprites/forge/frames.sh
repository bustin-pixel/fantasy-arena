#!/bin/bash
# frames.sh : the dwarf's frames only (render.sh 1 without the room), then frames.cjs lays them over the empty room -> out/_strike.png
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; rm -f out/_f1_*
for k in 0 1 2 3 4 5 6 7 8 9; do (timeout 170 "$B" -b --factory-startup -P forges.py -- 1 f $k/10 2>&1 | grep -E "rror|line [0-9]") & done; wait
ls out/_f1_*.png | wc -l; node frames.cjs "$@"
