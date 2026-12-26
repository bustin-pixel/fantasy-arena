#!/bin/bash
# arena.sh <name>... [@WxH] [~phase]: renders out/<name>[_WxH].png, two bands to a picture, six pictures at a time. No @: a phone's field, 390x668
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; N=${BANDS:-2}; P=""; W=""; L=(); for a in "$@"; do case $a in ~*) P=$a;; @*) W=$a;; *) L+=($a);; esac; done
one() { a=$1; n=$a${W/@/_}; rm -f out/_${n}_[0-9][0-9].png; for ((k=0;k<N;k++)); do (timeout 500 "$B" -b --factory-startup -P arenas.py -- $a $k/$N $W $P 2>&1 | grep -E "Error|line [0-9]|^note" | tail -4) & done; wait; node join.cjs $n $N $n${P#\~} > /dev/null; [ -f out/$n${P#\~}.png ] || echo "$n FAILED"; }
s=$SECONDS; for a in "${L[@]}"; do while (( $(jobs -rp | wc -l) >= 12 / N )); do wait -n; done; one $a & done; wait; echo "${#L[@]} pictures, $((SECONDS-s))s"
