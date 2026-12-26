#!/bin/bash
# view.sh [outdir] [clip ...] : review sheets of a render (stills on the forge's four floors, every clip in all eight views)
cd "$(dirname "$0")"; F=${1:-out}; shift; U=sentry; mkdir -p $F/_look; CL=${@:-idle walk attack walk_attack death}
node sheet.cjs grid $F/_look/eight.png 5 303040,706040 4 --crop=8,18,64,58 $F/${U}_{s,se,e,ne,n,nw,w,sw}.png
node sheet.cjs floors $F/floors.png $U $F
for a in $CL; do [ -f $F/${U}_s_$a.png ] && node sheet.cjs clips $F/_look/$a.png $U $F $a 3 303040 4,12,72,64; done
[ -f $F/enter/sentry_s_crate.png ] && node sheet.cjs grid $F/_look/enter.png 3 303040 6 "$F/enter/sentry_s_crate.png@all" $F/enter/sentry_crate_open.png
exit 0
