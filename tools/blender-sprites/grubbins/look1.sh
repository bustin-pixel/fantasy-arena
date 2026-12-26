cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless/tools/blender-sprites/grubbins"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
for m in bg f "~1 ~2 ~3"; do (timeout 110 "$B" -b --factory-startup -P rooms.py -- 1 $m 2>&1 | grep -E "rror|ok|line [0-9]+") & done; wait
node -e 'const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const S=6,W=110,H=92,c=canvas((W*S+10)*2,(H*S+10)*2,"000000");
const put=(m,sx,sy,i)=>blit(c,m,sx,sy,W,H,(i%2)*(W*S+10),(i>>1)*(H*S+10),S);put(decode("out/before_shadow/_r1f0.png"),4,0,0);put(decode("out/_r1f0.png"),4,0,1);put(decode("out/before_shadow/_r1f7.png"),4,0,2);put(decode("out/_r1f7.png"),4,0,3);png("out/_z.png",c)'
