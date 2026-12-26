// node pack.cjs : the gate's layers -> public/boot/gate.png + parts.png (places: src/boot/gate.ts). title.png comes from title.html (check/title.cjs)
const fs=require("fs"),path=require("path"),K=require("../chests/sheet.cjs"),{enc,blank}=require("../grubbins/png.cjs"),O=path.join(__dirname,"out"),P=path.join(__dirname,"../../../public/boot");
const rd=n=>K.decode(path.join(O,n+".png")),B=blank(360,306),put=(a,sx,sy,w,h,X,Y)=>{for(let y=0;y<h;y++)for(let x=0;x<w;x++){if(sx+x>=a.w||sy+y>=a.h)continue;const s=((sy+y)*a.w+sx+x)*4,d=((Y+y)*B.w+X+x)*4;if(a.data[s+3])a.data.copy(B.data,d,s,s+4)}};
put(rd("gate_port"),0,0,140,270,0,0);const v=rd("gate_veil");put(v,0,0,140,270,140,0);put(rd("gate_weight"),0,0,40,250,280,0);
const fires=[0,1,2,3].map(i=>rd("bits_brazier-"+i));let foot=0;for(const f of fires)for(let y=0;y<f.h;y++)for(let x=0;x<f.w;x++)if(f.data[(y*f.w+x)*4+3])foot=Math.max(foot,y);
// each fire whole: from the tip of the tallest flame, a row of air over it, to the feet
let tip=99;for(const f of fires)for(let y=0;y<f.h;y++)for(let x=0;x<f.w;x++)if(f.data[(y*f.w+x)*4+3])tip=Math.min(tip,y);const FH=foot-tip+2;fires.forEach((f,i)=>put(f,0,tip-1,40,FH,320,i*FH));
// the hub in the gate, and three more pictures of each of its flames (x, y in the gate's own columns from its middle, and rows)
const still=rd("gate_still"),mask=rd("gate_hubmask"),hub=[0,1,2,3].map(i=>rd("hub_"+i)),HX=-56,HY=100,SKY=50;
for(let y=0;y<mask.h;y++)for(let x=0;x<mask.w;x++){const i=(y*mask.w+x)*4;if(mask.data[i+3])hub[0].data.copy(still.data,((y+HY+SKY)*still.w+x+HX+still.w/2)*4,i,i+4)}
// the painted sky ends a few rows short of the top: more of the same
let top=0;while(!still.data[(top*still.w+5)*4+3])top++;for(let y=0;y<top;y++)still.data.copy(still.data,y*still.w*4,(2*top-1-y)*still.w*4,(2*top-y)*still.w*4);
const FL=[[29,92,6,10],[75,92,6,10],[28,148,10,5],[86,144,13,6]],inside=(x,y)=>FL.some(([a,b,w,h])=>x>=a&&x<a+w&&y>=b&&y<b+h);
for(let y=0;y<mask.h;y++)for(let x=0;x<mask.w;x++){const i=(y*mask.w+x)*4;if(mask.data[i+3]&&!inside(x,y))for(const q of hub)if(q.data.compare(hub[0].data,i,i+3,i,i+3))throw new Error("a flame of the hub outside its box: "+x+","+y)}
let at=0;const list=FL.map(([x,y,w,h])=>{for(let n=1;n<4;n++)put(hub[n],x,y,w,h,200+at,270+(n-1)*10);const r=[x+HX,y+HY,w,h,at];at+=w;return r});console.log("FIRE rows",FH,"HUB_FLAMES",JSON.stringify(list));
const t=rd("title");put(t,0,0,t.w,t.h,Math.round((200-t.w)/2),270);
fs.writeFileSync(P+"/parts.png",enc(B));fs.writeFileSync(P+"/gate.png",enc(still));console.log("brazier foot row",foot,"title",t.w+"x"+t.h,["gate","parts"].map(n=>n+" "+fs.statSync(P+`/${n}.png`).size).join(", "));
