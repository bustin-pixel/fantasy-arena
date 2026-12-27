#!/bin/bash
# run_big.sh   the Apex Beast at his new size (1.27, cell 144, ground point 72,136) and the same bear in a rage, all clips, and his entrance
# (cell 168, ground point 84,160) -> out_big/ (what check/install.cjs takes); review sheets and GIFs in out_big/_sheets/<unit id>/
# His move clips: ../boss_moves/apex_moves.py -> ../boss_moves/out_rare/
cd "$(dirname "$0")" || exit 1
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
draw() { "$B" -b --factory-startup -P beast.py -- --big "$@" 2>&1 | grep -v "^Blender\|^$"; }
mkdir -p out_big/enter
for id in ${1:-apex_beast apex_beast_rage}; do
  draw --variant "$id" --out "out_big/_sheets/$id"
  [ "$id" = apex_beast ] && draw --variant "$id" --enter wake --out "out_big/_sheets/$id" && cp "out_big/_sheets/$id/enter/${id}_s_wake.png" out_big/enter/
  for d in s se e ne n nw w sw; do
    cp "out_big/_sheets/$id/${id}_$d.png" "out_big/_sheets/$id/${id}_corpse_$d.png" out_big/
    for a in idle walk attack death; do cp "out_big/_sheets/$id/${id}_${d}_$a.png" out_big/; done
  done
done
