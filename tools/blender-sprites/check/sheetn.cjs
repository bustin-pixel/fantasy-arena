// Pictures side by side without a browser:  node sheetn.cjs out.png cols x,y,w,h half|full a.png b.png ...
const {decode}=require("../sheets/briefs/png.cjs");const zlib=require("zlib"),fs=require("fs");
const [,,out,colsS,cut,size,...names]=process.argv;const cols=+colsS,[cx,cy,cw,ch]=cut.split(",").map(Number),k=size==="half"?2:1,w=Math.floor(cw/k),h=Math.floor(ch/k);
const W=w*cols,H=h*Math.ceil(names.length/cols),o=Buffer.alloc(W*H*4);
names.forEach((n,i)=>{let a;try{a=decode(n)}catch(e){const b=fs.readFileSync(n);throw new Error(n+": "+e.message)}const X=(i%cols)*w,Y=Math.floor(i/cols)*h;for(let y=0;y<h;y++)for(let x=0;x<w;x++)for(let c=0;c<4;c++){let v=0;for(let dy=0;dy<k;dy++)for(let dx=0;dx<k;dx++)v+=a.data[((cy+y*k+dy)*a.w+cx+x*k+dx)*4+c]??0;o[((Y+y)*W+X+x)*4+c]=v/(k*k)}});
const raw=Buffer.alloc((W*4+1)*H);for(let y=0;y<H;y++)o.copy(raw,y*(W*4+1)+1,y*W*4,(y+1)*W*4);
const T=[...Array(256)].map((_,n)=>{let c=n;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;return c>>>0}),crc=b=>{let c=0xffffffff;for(const x of b)c=T[(c^x)&255]^(c>>>8);return(c^0xffffffff)>>>0};
const part=(t,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const td=Buffer.concat([Buffer.from(t),d]);const c=Buffer.alloc(4);c.writeUInt32BE(crc(td));return Buffer.concat([l,td,c])};
const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=6;
fs.writeFileSync(out,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),part("IHDR",ih),part("IDAT",zlib.deflateSync(raw)),part("IEND",Buffer.alloc(0))]));console.log(out,W,H);
