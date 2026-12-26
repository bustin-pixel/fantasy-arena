#!/bin/bash
# kwide.sh <picture> [~phase] [mask] [at x0 x1] : out/w_<picture>[_<phase>].png, 12 Blenders sharing it. One picture at a time.
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; N=12; P=0; for a in "$@"; do [ "${a:0:1}" = "~" ] && P=${a:1}; done; A=w_$1; [ $P != 0 ] && A=w_$1_$P; rm -f out/_w_$1_[0-9][0-9].png out/_w_$1_mask_*.png
for ((k=0;k<N;k++)); do (timeout 175 "$B" -b --factory-startup -P kwide.py -- $1 $k/$N ${@:2} 2>&1 | grep -E "rror|line [0-9]|^note" | head -6 | sed "s/^/$k /") & done | grep -E "^0 |note" ; wait
node join.cjs w_$1 $N $A
