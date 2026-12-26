#!/bin/bash
# renders the shop's 19 items in 4 parts at once, then packs them: out/items.png and a big sheet to look at, out/_items.png
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
if [ $# -gt 0 ]; then timeout 100 "$B" -b --factory-startup -P items.py -- "$@" 2>&1 | grep -E "rror|line|ok"
else for k in 0 1 2 3; do (timeout 100 "$B" -b --factory-startup -P items.py -- $k/4 2>&1 | grep -E "rror|line|ok") & done; wait; fi
node items.cjs
