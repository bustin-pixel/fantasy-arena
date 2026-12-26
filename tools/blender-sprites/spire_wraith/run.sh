#!/bin/bash
# run.sh [args]   e.g.  run.sh --quick   |   run.sh --dirs se,ne --anims attack   |   run.sh --enter-only
cd "$(dirname "$0")/../../.." && "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup -P tools/blender-sprites/spire_wraith/shadow_wraith.py -- "$@" 2>&1 | grep -v "^Blender\|^$"
# Then: node ../check/dot.cjs out/shadow_wraith_n_walk.png "510,29=203,184,245;529,29=203,184,245" (claw tips that peeped over the wings for one frame)
