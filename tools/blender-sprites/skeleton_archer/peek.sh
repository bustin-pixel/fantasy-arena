#!/bin/bash
# peek.sh <outdir> <anim> <png out> <scale> dirs...  : each dir's 8 frames in two rows of four (crop rows 14..76)
D=$1; A=$2; O=$3; S=$4; shift 4
args=""
for d in "$@"; do for f in 0 1 2 3 4 5 6 7; do x0=$((f*80+8)); x1=$((f*80+76)); args="$args $D/skeleton_archer_${d}_$A.png:$x0,16,$x1,76"; done; done
node "$(dirname "$0")/sheet.cjs" $O $S 3a3a40 8 $args
