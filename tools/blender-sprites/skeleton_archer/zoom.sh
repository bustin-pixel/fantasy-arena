#!/bin/bash
# zoom.sh <outdir> <anim> <png out> <scale> <frames "1 2 3"> dirs... : a row a dir, the frames given, crop cols 12..68 rows 18..76
D=$1; A=$2; O=$3; S=$4; FR=$5; shift 5
args=""; n=0
for d in "$@"; do n=0; for f in $FR; do n=$((n+1)); args="$args $D/skeleton_archer_${d}_$A.png:$((f*80+10)),18,$((f*80+70)),76"; done; done
node "$(dirname "$0")/sheet.cjs" $O $S 3a3a40 $n $args
