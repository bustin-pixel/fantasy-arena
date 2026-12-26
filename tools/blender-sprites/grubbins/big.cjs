// node big.cjs <out.png> <scale> <in.png> [<in.png> ...]  : stacks renders, scaled up with hard pixels, on slate
const {decode,canvas,png,blit}=require("../chests/sheet.cjs");const [o,s,...f]=process.argv.slice(2),S=+s,im=f.map(decode);
const w=Math.max(...im.map(i=>i.w)),h=im.reduce((a,i)=>a+i.h,0),c=canvas(w*S,h*S,"3a3a40");let y=0;for(const i of im){blit(c,i,0,0,i.w,i.h,0,y*S,S);y+=i.h;}png(o,c);
