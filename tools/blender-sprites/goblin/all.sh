#!/bin/bash
# everything into scratch/r1 with the look-sheets: all.sh
cd "$(dirname "$0")"; bash run.sh --no-gif --out tools/blender-sprites/goblin/scratch/r1 "$@" 2>&1 | grep -v "done (\|  *still\|model:"
R=scratch/r1/treasure_goblin
node sheet.cjs scratch/pop.png 5 3a3a40 5 $(for i in 0 1 2 3 4 5 6 7 8; do echo ${R}_s_pop.png@$((i*96+14)),0,72,92; done)
node sheet.cjs scratch/cheer.png 5 3a3a40 4 $(for i in 0 1 2 3; do echo ${R}_s_cheer.png@$((i*96+14)),14,72,78; done)
