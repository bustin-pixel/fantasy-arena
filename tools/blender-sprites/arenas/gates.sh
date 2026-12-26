#!/bin/bash
# gates.sh <arena>... [@WxH] [=job...] : a dungeon arena shut and opening, frame by frame -> out/gates/. TWELVE Blenders share the frames
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; W=""; J=(); L=(); for a in "$@"; do case $a in @*) W=$a;; =*) J+=("$a");; *) L+=($a);; esac; done; N=${N:-12}; s=$SECONDS
for a in "${L[@]}"; do for ((k=0;k<N;k++)); do while (( $(jobs -rp | wc -l) >= 12 )); do wait -n; done; (timeout 550 "$B" -b --factory-startup -P gates.py -- $a $k/$N $W "${J[@]}" 2>&1 | grep -E "Error|line [0-9]|^note" | tail -4) & done; done; wait; echo "$((SECONDS-s))s"
