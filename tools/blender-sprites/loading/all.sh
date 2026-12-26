#!/bin/bash
# all.sh : every layer of the four loading screens, at full computer width
cd "$(dirname "$0")"; for i in 0 1 2 3; do N=1 bash render.sh bits torch-$i -20 40 0 90 & done; N=1 bash render.sh bits sconce-0 -20 40 0 90 & wait
for p in 0 1 2 3; do N=3 bash render.sh hub $p -56 112 100 290 & done; wait; N=6 bash render.sh gate hubmask -56 112 100 290; bash render.sh gate still -320 640 -50 430
for j in "descent lit" "descent dark" "descent front" "casting empty" "casting full" "casting done" "page still"; do bash render.sh $j; done
for j in port veil; do bash render.sh gate $j -70 140 60 330; done; N=6 bash render.sh gate weight -20 40 80 330; echo done
