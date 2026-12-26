#!/bin/bash
# keep.sh <script> <picture> [save as] [~phase of the flames] [mask] : renders out/<save as>.png, 12 Blenders sharing it. One picture at a time.
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; N=12; A=${3:-$2}; rm -f out/_$2_[0-9][0-9].png
for ((k=0;k<N;k++)); do (timeout 560 "$B" -b --factory-startup -P $1.py -- $2 $k/$N ${@:4} 2>&1 | grep -E "rror|line [0-9]|^note" | head -6) & done; wait
node join.cjs $2 $N $A
