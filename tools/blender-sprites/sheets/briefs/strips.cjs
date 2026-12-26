// node strips.cjs <out.png> <scale> <strip.png>...  : stack 8-frame strips vertically at Nx on dark
const fs=require("fs"),zlib=require("zlib"),path=require("path");
const {decode}=require(path.join(process.env.TEMP,"png.cjs"));
const [out,sc,...files]=process.argv.slice(2);const S=+sc;const ims=files.map(f=>decode(f));
const W=ims[0].w*S,H=ims.reduce((a,i)=>a+i.h*S+4,0);const px=Buffer.alloc(W*H*4);
for(let i=0;i<W*H;i++){px[i*4]=0x3a;px[i*4+1]=0x3a;px[i*4+2]=0x40;px[i*4+3]=255}
let y0=0;for(const im of ims){for(let y=0;y<im.h*S;y++)for(let x=0;x<W;x++){const sx=Math.floor(x/S),sy=Math.floor(y/S),i=(sy*im.w+sx)*4,o=((y0+y)*W+x)*4;
 if(im.data[i+3]){px[o]=im.data[i];px[o+1]=im.data[i+1];px[o+2]=im.data[i+2]}else if(sx%80===0){px[o]=0x2a;px[o+1]=0x2a;px[o+2]=0x30}}y0+=im.h*S+4}
const raw=Buffer.alloc((W*4+1)*H);for(let y=0;y<H;y++){raw[y*(W*4+1)]=0;px.copy(raw,y*(W*4+1)+1,y*W*4,(y+1)*W*4)}
const T=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc=b=>{let c=~0;for(const v of b)c=T[(c^v)&255]^(c>>>8);return(~c)>>>0};
const ch=(t,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const td=Buffer.concat([Buffer.from(t),d]);const c=Buffer.alloc(4);c.writeUInt32BE(crc(td));return Buffer.concat([l,td,c])};
const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=6;
fs.writeFileSync(out,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),ch("IHDR",ih),ch("IDAT",zlib.deflateSync(raw)),ch("IEND",Buffer.alloc(0))]));console.log(out,W,H);
