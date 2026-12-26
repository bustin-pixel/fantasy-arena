#!/bin/bash
# strip.sh : the dwarf in his room at a few moments of the swing -> out/_z.png
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for t in ${@:-0.2 0.45 0.65 0.7 0.8 1.05}; do (timeout 60 "$B" -b --factory-startup -P forges.py -- 1 quick $t 2>&1 | grep -E "rror|line [0-9]") & done; wait
node -e 'const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const T=process.argv.slice(1),S=5,c=canvas(100*S*3,90*S*Math.ceil(T.length/3),"3a3a40");T.forEach((t,i)=>blit(c,decode("out/_q1_"+t+".png"),48,58,100,90,(i%3)*100*S,(i/3|0)*90*S,S));png("out/_z.png",c)' -- ${@:-0.2 0.45 0.65 0.7 0.8 1.05}
