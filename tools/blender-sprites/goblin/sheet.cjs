// Pictures on a floor colour, in whole pixels:  node sheet.cjs out.png scale bg cols a.png[@x,y,w,h] b.png ...
// A cut (@x,y,w,h, cell pixels) shows only that part. Transparent = bg. A thin darker line every cell when a picture is a strip.
const {decode}=require("../sheets/briefs/png.cjs"),zlib=require("zlib"),fs=require("fs");
const [,,out,ks,bg,colS,...names]=process.argv,k=+ks,cols=+colS,B=[0,2,4].map(i=>parseInt(bg.slice(i,i+2),16));
const ims=names.map(n=>{const [f,c]=n.split("@"),a=decode(f);const r=c?c.split(",").map(Number):[0,0,a.w,a.h];return{a,r}});
const cw=Math.max(...ims.map(i=>i.r[2])),ch=Math.max(...ims.map(i=>i.r[3])),W=(cw*k+4)*Math.min(cols,ims.length),H=(ch*k+4)*Math.ceil(ims.length/cols),px=Buffer.alloc(W*H*4);
for(let i=0;i<W*H;i++){px[i*4]=B[0];px[i*4+1]=B[1];px[i*4+2]=B[2];px[i*4+3]=255}
ims.forEach(({a,r},i)=>{const X=(i%cols)*(cw*k+4),Y=Math.floor(i/cols)*(ch*k+4);for(let y=0;y<r[3]*k;y++)for(let x=0;x<r[2]*k;x++){const p=((r[1]+Math.floor(y/k))*a.w+r[0]+Math.floor(x/k))*4,o=((Y+y)*W+X+x)*4;if(a.data[p+3]){px[o]=a.data[p];px[o+1]=a.data[p+1];px[o+2]=a.data[p+2]}else if(a.w>a.h&&Math.floor(x/k)%a.h===0&&x%k===0)for(let c=0;c<3;c++)px[o+c]=B[c]*0.7}});
const raw=Buffer.alloc((W*4+1)*H);for(let y=0;y<H;y++)px.copy(raw,y*(W*4+1)+1,y*W*4,(y+1)*W*4);
const T=[...Array(256)].map((_,n)=>{let c=n;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0}),crc=b=>{let c=0xffffffff;for(const x of b)c=T[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0};
const part=(t,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const td=Buffer.concat([Buffer.from(t),d]);const c=Buffer.alloc(4);c.writeUInt32BE(crc(td));return Buffer.concat([l,td,c])};
const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=6;
fs.writeFileSync(out,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),part("IHDR",ih),part("IDAT",zlib.deflateSync(raw)),part("IEND",Buffer.alloc(0))]));console.log(out,W,H);
