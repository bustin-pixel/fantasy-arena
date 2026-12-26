cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless/tools/blender-sprites/grubbins"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for r in "0 9" "9 18" "18 27" "27 36"; do (timeout 110 "$B" -b --factory-startup -P rooms.py -- 1 flip $r 2>&1 | grep -E "rror|ok|line [0-9]+") & done; wait
node -e 'const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const S=3,W=66,H=94,c=canvas(12*(W*S+4),3*(H*S+4),"ff00ff");for(let i=0;i<36;i++)blit(c,decode(`out/_flip${String(i).padStart(2,"0")}.png`),6,0,W,H,(i%12)*(W*S+4),(i/12|0)*(H*S+4),S);png("out/_flipsheet.png",c)'
