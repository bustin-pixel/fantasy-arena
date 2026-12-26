#!/bin/bash
# bake.sh [N] : everything in out/bake/jobs.txt that is not drawn yet, N Blenders at once (default 11). Then: node pack.cjs
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; N=${1:-11}; for ((k=0;k<N;k++)); do ("$B" -b --factory-startup -P bake.py -- $k/$N =out/bake/jobs.txt 2>&1 | grep -E "DONE|FAIL|Error|line [0-9]" > out/bake/log_$k.txt) & done; wait; echo finished; cat out/bake/log_*.txt | grep -c DONE; cat out/bake/log_*.txt | grep -v DONE | head -20
