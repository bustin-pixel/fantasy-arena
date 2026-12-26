#!/bin/bash
# the built-out room in 9 strips at once: out/_w_<what>_<n>.png ("bash wide.sh all" = every picture of it: with him, empty, struck, and the lights'), then wide.cjs
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for p in e $([ "$1" = all ] && echo s fs fe L1 L2 L3 L4 C1 C2 C3 C4); do
  for k in 0 1 2 3 4 5 6 7 8; do (timeout 170 "$B" -b --factory-startup -P wide.py -- $p $k/9 2>&1 | grep -E "rror|line [0-9]") & done; wait
done
[ "$1" = all ] && node export.cjs || node wide.cjs look
