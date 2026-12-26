#!/bin/bash
# view.sh [outdir] [clip ...] : review sheets of a render (stills on the forge's four floors, every clip in all eight views)
cd "$(dirname "$0")"; F=${1:-out}; shift; U=clockwork_spider; mkdir -p $F/_look; CL=${@:-idle walk attack death}
node sheet.cjs grid $F/_look/eight.png 5 303040,706040 4 --crop=8,20,64,56 $F/${U}_{s,se,e,ne,n,nw,w,sw}.png
node sheet.cjs floors $F/floors.png $U $F
for a in $CL; do [ -f $F/${U}_s_$a.png ] && node sheet.cjs clips $F/_look/$a.png $U $F $a 3 303040 4,12,72,64; done
for e in $F/enter/*.png; do [ -f "$e" ] && node sheet.cjs grid $F/_look/enter.png 4 303040 6 --crop=2,2,76,76 "$e@all"; done
exit 0
