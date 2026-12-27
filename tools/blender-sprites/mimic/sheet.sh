#!/bin/bash
# sheets of every view of some clips: sheet.sh <strip folder> <id> <clip> <frames> [zoom] [bg]   -> scratch/s_<clip>.png
cd "$(dirname "$0")"; a=(); for d in s se e ne n nw w sw; do for ((i=0;i<$4;i++)); do a+=("$1/$2_${d}_$3.png@$i"); done; done; node scratch/big.cjs scratch/s_$3.png ${5:-1} ${6:-3a3a40} $4 "${a[@]}"
