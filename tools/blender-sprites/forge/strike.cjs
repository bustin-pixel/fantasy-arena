// His strike frames from the game over the empty room, 3x, first 33 of them: node strike.cjs out.png [first] [count]
const fs=require("fs"),path=require("path"),{K,enc,blank,G}=require("./wide.cjs");const [out,a0,n0]=process.argv.slice(2),s=fs.readFileSync(path.join(__dirname,"../../../src/components/forge/sheets.ts"),"utf8");
const S=s.match(/SMITH = \{ x: (\d+), y: (\d+), w: (\d+), h: (\d+)/).slice(1).map(Number),strike=s.match(/STRIKE[^=]*= \[([^\]]*)/)[1].match(/\d+/g).map(Number),room=K.decode(path.join(G,"room.png")),sm=K.decode(path.join(G,"smith.png"));
const [X,Y,w,h]=S,a=+(a0||0),n=+(n0||24),Z=2,C=9,M=4,o=blank((w+M)*C*Z,(h+M)*Math.ceil(n/C)*Z);
for(let i=0;i<n;i++){const f=strike[a+i];for(let y=0;y<h;y++)for(let x=0;x<w;x++){const q=((f/8|0)*h+y)*sm.w+(f%8)*w+x,p=sm.data[q*4+3]?[sm,q]:[room,(Y+y)*room.w+X+x];for(let j=0;j<Z;j++)for(let k=0;k<Z;k++)p[0].data.copy(o.data,((((i/C|0)*(h+M)+y)*Z+j)*o.w+((i%C)*(w+M)+x)*Z+k)*4,p[1]*4,p[1]*4+4)}}
fs.writeFileSync(out,enc(o));console.log(o.w,o.h);
