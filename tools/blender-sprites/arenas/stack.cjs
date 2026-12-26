// node stack.cjs <out> <arena tag> [job...] : the shut picture whole, then the given frames beside it, each in its place
const fs=require("fs"),path=require("path"),K=require("../chests/sheet.cjs"),{enc,blank,put}=require("../grubbins/png.cjs"),D=path.join(__dirname,"out"),G=path.join(D,"gates");
const [as,tag,...jobs]=process.argv.slice(2);const load=j=>{const f=path.join(G,`${tag}_${j}`);if(!fs.existsSync(f+".png"))return null;const p=K.decode(f+".png"),b=fs.readFileSync(f+".dep");p.x=b.readFloatLE(0);p.y=b.readFloatLE(4);return p};
const parts=[0,1,2,3].map(i=>load("shut"+i)).filter(Boolean),W=parts[0].w,H=Math.max(...parts.map(p=>p.y+p.h)),base=blank(W,H);for(const p of parts)put(base,p,p.x,p.y);
const o=blank((W+6)*(1+jobs.length)-6,H);put(o,base,0,0);jobs.forEach((l,i)=>{const X=(i+1)*(W+6);put(o,base,X,0);for(const j of l.split("+")){const q=load(j);if(q)put(o,q,X+q.x,q.y);else console.log("no",j)}});fs.writeFileSync(path.join(D,as+".png"),enc(o));console.log(o.w+"x"+o.h);
