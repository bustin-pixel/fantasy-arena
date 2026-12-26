#!/bin/bash
# the built-out room, in 9 strips at once: out/_w<n>.png ("bash wide.sh all" adds the 3 other lamp phases), then stitched, checked and, with all, packed for the game
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for p in "" $([ "$1" = all ] && echo '~1 ~2 ~3'); do
  for k in 0 1 2 3 4 5 6 7 8; do (timeout 170 "$B" -b --factory-startup -P wide.py -- $k/9 $p 2>&1 | grep -E "rror|line [0-9]") & done; wait
done
node wide.cjs $([ "$1" = all ] && echo pack)
