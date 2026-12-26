#!/bin/bash
# render.sh [1 2 3] : every picture the page needs, 12 Blenders at a time. Then: node build.cjs
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; run() { timeout 170 "$B" -b --factory-startup -P "$1" -- "${@:2}" 2>&1 | grep -E "rror|line [0-9]"; }
for n in ${@:-1 2 3}; do rm -f out/_f${n}_*; run forges.py $n bg & run forges.py $n flash & [ $n = 1 ] && for p in 00 10 20 30 40 01 02 03 04; do run forges.py 1 light $p & done; for k in 0 1 2 3 4 5 6 7 8 9; do run forges.py $n f $k/10 & done; wait; done
[ -f out/_sm_lucky_coin.png ] || { for k in 0 1 2 3; do run small.py $k/4 & done; wait; }
ls out/_f?_*.png | wc -l
