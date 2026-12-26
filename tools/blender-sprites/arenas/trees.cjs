// node trees.cjs <room> <size> [scale] : the single trees of out/bake over the shut room: still, then all of them in each shaken pose -> show/trees_<room>_<size>.png
const fs=require("fs"),path=require("path"),K=require("../chests/sheet.cjs"),[room,size,sc=3]=process.argv.slice(2),IN=path.join(__dirname,"out/bake"),id=`${room}_${size}`,J=JSON.parse(fs.readFileSync(path.join(IN,id+"_trees.json"))),B=K.decode(path.join(IN,id+"_base.png")),S=K.decode(path.join(IN,id+"_trees.png"));
const put=(d,t)=>{if(!t)return;const[x,y,w,h,sy]=t;for(let v=0;v<h;v++)for(let u=0;u<w;u++){const i=((sy+v)*S.w+u)*4;if(S.data[i+3]>127)d.set(S.data.subarray(i,i+4),((y+v)*B.w+x+u)*4)}};
const box=process.env.BOX?process.env.BOX.split(",").map(Number):[0,0,Math.min(B.w,430),Math.min(B.h,480)],[bx,by,bw,bh]=box,W=bw*4,out=new Uint8Array(W*bh*4);
for(let p=0;p<4;p++){const d=new Uint8Array(B.data);if(p)for(const t of J.trees){put(d,t.fill[p-1]);put(d,t.body[p])}else for(const t of J.trees)put(d,t.body[0]);if(!p){let n=0;for(let i=0;i<d.length;i++)if(d[i]!==B.data[i])n++;console.log("still trees differ from the room in",n,"values")}
  for(let y=0;y<bh;y++)out.set(d.subarray(((by+y)*B.w+bx)*4,((by+y)*B.w+bx+bw)*4),(y*W+p*bw)*4)}
const s=+sc,O=Buffer.alloc(W*s*bh*s*3);for(let y=0;y<bh*s;y++)for(let x=0;x<W*s;x++){const i=((y/s|0)*W+(x/s|0))*4,o=(y*W*s+x)*3;for(let c=0;c<3;c++)O[o+c]=out[i+c]}
fs.mkdirSync(path.join(__dirname,"show"),{recursive:true});const f=path.join(__dirname,`show/trees_${id}.png`);K.png(f,{w:W*s,h:bh*s,px:O});console.log(f,J.trees.length,"trees")
