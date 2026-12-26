#!/bin/bash
# view.sh <folder> : review sheets of a render (stills, clips on both floors, the entrance)
cd "$(dirname "$0")"; F=${1:-out}; U=${2:-dryad}
node sheet.cjs sheet $F/_eight.png 8 2c3b30 4 $F/${U}_{s,se,e,ne,n,nw,w,sw}.png
for a in walk attack death idle walk_attack; do [ -f $F/${U}_s_$a.png ] && node sheet.cjs sheet $F/_$a.png 4 ${3:-2c3b30} 8 $F/${U}_{s,se,e,n,w,nw}_$a.png@all; done
E=$(ls $F/enter/*.png 2>/dev/null | head -1); [ -n "$E" ] && node sheet.cjs sheet $F/_enter.png 6 2c3b30,4b3020 7 $E@all
