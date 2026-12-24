#!/bin/bash
# tools/blender-sprites/druid_beasts/run.sh <summoner_bear|wolf|boar|giant_rat> [args after --]   e.g.  run.sh wolf --quick   |   run.sh summoner_bear --dirs se,ne --anims attack
v="$1"; shift
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/druid_beasts/beast.py -- --variant "$v" "$@" 2>&1 | grep -v "^Blender\|^$"
