// node look.cjs <scale> <out/a.png> ... : pictures side by side on dark, enlarged, to look at -> out/look.png
const K=require("../chests/sheet.cjs"),{enc,blank}=require("../grubbins/png.cjs"),fs=require("fs"),path=require("path");const [,,s0,...f]=process.argv,s=+s0;
const P=f.map(n=>K.decode(path.join(__dirname,"out",n+".png"))),W=P.reduce((a,p)=>a+p.w*s+8,0),H=Math.max(...P.map(p=>p.h*s)),o=blank(W,H);for(let i=0;i<W*H;i++){o.data.set([22,20,28,255],i*4)}
let x0=0;for(const p of P){for(let y=0;y<p.h*s;y++)for(let x=0;x<p.w*s;x++){const i=((y/s|0)*p.w+(x/s|0))*4;if(p.data[i+3])o.data.set(p.data.subarray(i,i+4),(y*W+x0+x)*4)}x0+=p.w*s+8}fs.writeFileSync(path.join(__dirname,"out/look.png"),enc(o));
