#!/bin/bash
# quick look: q.sh  -> scratch/zoom.png (stills enlarged beside the shop's Grubbins)
cd "$(dirname "$0")"; Q=scratch/q/treasure_goblin; P=../../../public/sprites/pixel/blender
bash run.sh --quick --out tools/blender-sprites/goblin/scratch/q 2>&1 | grep -i "warn\|error\|colours\|  s still\|line \|Trace"
node sheet.cjs scratch/zoom.png 6 3a3a40 4 scratch/shop0.png@14,14,86,72 ${Q}_s.png@14,18,72,72 ${Q}_se.png@14,18,72,72 ${Q}_e.png@14,18,72,72 ${Q}_sw.png@14,18,72,72 ${Q}_w.png@14,18,72,72 ${Q}_ne.png@14,18,72,72 ${Q}_n.png@14,18,72,72
