#!/bin/bash
# render.sh <scene> <layer> [x0 width y0 y1] : out/<scene>_<layer>.png, 12 Blenders sharing it (N=1 for the small ones)
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; N=${N:-12}; rm -f out/_$1_$2_[0-9][0-9].png
for ((k=0;k<N;k++)); do (timeout 580 "$B" -b --factory-startup -P scenes.py -- $1 $2 $k/$N ${@:3} 2>&1 | grep -E "rror|line [0-9]" | tail -2) & done | sort -u | head -5; wait
node join.cjs $1_$2 $N
