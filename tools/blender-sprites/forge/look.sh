#!/bin/bash
# look.sh <n> <pose> ... : renders the poses at the same time and lays them side by side in out/_look<n>.png
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; n=$1; shift
for p in "$@"; do (timeout 100 "$B" -b --factory-startup -P smiths.py -- $n $p 2>&1 | grep -E "rror|line [0-9]|ok") & done; wait
node -e 'const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const [n,S,cols,...p]=process.argv.slice(1),im=p.map(a=>decode(`out/_t${n}_${a}.png`)),w=im[0].w,h=im[0].h,C=Math.min(+cols,im.length),r=Math.ceil(im.length/C),c=canvas((w*S+8)*C,(h*S+8)*r,"2b2b34");im.forEach((m,i)=>blit(c,m,0,0,w,h,(i%C)*(w*S+8),(i/C|0)*(h*S+8),+S));png(`out/_look${n}.png`,c)' $n ${S:-5} ${C:-3} "$@"
