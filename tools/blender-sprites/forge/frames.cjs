// frames.cjs [first] [count] [scale] [cols] : the rendered swing over the empty room -> out/_strike.png
const fs=require("fs"),path=require("path"),{K,enc,blank}=require("./wide.cjs"),O=path.join(__dirname,"out"),A=process.argv.slice(2).map(Number),a=A[0]||0,n=A[1]||24,Z=A[2]||2,C=A[3]||8;
const X=48,Y=34,w=96,h=122,M=3,room=K.decode(path.join(O,"base1.png")),o=blank((w+M)*C*Z,(h+M)*Math.ceil(n/C)*Z);
for(let i=0;i<n;i++){const m=K.decode(path.join(O,`_f1_${String(a+i).padStart(2,"0")}.png`));for(let y=0;y<h;y++)for(let x=0;x<w;x++){const q=(Y+y-22)*m.w+X+x-22,p=q>=0&&m.data[q*4+3]?[m,q]:[room,(Y+y)*room.w+X+x];for(let j=0;j<Z;j++)for(let k=0;k<Z;k++)p[0].data.copy(o.data,((((i/C|0)*(h+M)+y)*Z+j)*o.w+((i%C)*(w+M)+x)*Z+k)*4,p[1]*4,p[1]*4+4)}}
fs.writeFileSync(path.join(O,"_strike.png"),enc(o));console.log(o.w,o.h);
