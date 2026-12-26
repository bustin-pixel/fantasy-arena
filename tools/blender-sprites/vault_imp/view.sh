#!/bin/bash
# view.sh [outdir] : review sheets of a render (stills on the three floors, every clip in all eight views)
cd "$(dirname "$0")"; F=${1:-out}; U=imp; mkdir -p $F/_look
node sheet.cjs grid $F/_look/eight.png 6 283038 4 --crop=10,18,60,58 $F/${U}_{s,se,e,ne,n,nw,w,sw}.png
node sheet.cjs floors $F/floors.png $U $F
for a in idle walk attack death; do [ -f $F/${U}_s_$a.png ] && node sheet.cjs clips $F/_look/$a.png $U $F $a 3 283038 10,12,60,64; done
for e in $F/enter/*.png; do [ -f "$e" ] && node sheet.cjs grid $F/_look/enter.png 5 283038 5 --crop=8,14,64,64 "$e@all"; done
