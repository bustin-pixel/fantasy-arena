#!/bin/bash
# view.sh [outdir] : review sheets of a render (stills on the three floors, every clip in all eight views)
cd "$(dirname "$0")"; F=${1:-out}; U=arcane_wisp; mkdir -p $F/_look
node ../vault_imp/sheet.cjs grid $F/_look/eight.png 6 283038 4 --crop=14,22,52,52 $F/${U}_{s,se,e,ne,n,nw,w,sw}.png
node ../vault_imp/sheet.cjs floors $F/floors.png $U $F
for a in idle walk attack death; do [ -f $F/${U}_s_$a.png ] && node ../vault_imp/sheet.cjs clips $F/_look/$a.png $U $F $a 3 283038 12,20,56,56; done
for e in $F/enter/*.png; do [ -f "$e" ] && node ../vault_imp/sheet.cjs grid $F/_look/enter.png 5 283038 5 --crop=12,20,56,56 "$e@all"; done
