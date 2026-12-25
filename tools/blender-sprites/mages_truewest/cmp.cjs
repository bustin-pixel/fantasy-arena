const fs=require("fs"),zlib=require("zlib"),path=require("path");
const {decode}=require(path.join(process.env.TEMP,"png.cjs"));
const S=4,C=80,dirs=["sw","w","nw"];
const rows=[["mages/out/mage","idle",0],["mages_truewest/out/mage","idle",0],["mages/out/mage","walk",2],["mages_truewest/out/mage","walk",2],["mages/out/mage","attack",3],["mages_truewest/out/mage","attack",3]];
const GAP=8,W=dirs.length*C*S+(dirs.length+1)*GAP,H=rows.length*C*S+(rows.length+1)*GAP+ 2*GAP;
const px=Buffer.alloc(W*H*4);
for(let i=0;i<W*H;i++){px[i*4]=0x3a;px[i*4+1]=0x3a;px[i*4+2]=0x40;px[i*4+3]=255}
rows.forEach(([f,a,fr],r)=>{const odd=r%2;dirs.forEach((d,c)=>{const im=decode(`${f}/mage_${d}_${a}.png`);
 const x0=GAP+c*(C*S+GAP),y0=GAP+r*(C*S+GAP)+Math.floor(r/2)*GAP;
 for(let y=0;y<C*S;y++)for(let x=0;x<C*S;x++){const o=((y0+y)*W+x0+x)*4;const bg=odd?[0x2c,0x3a,0x34]:[0x44,0x34,0x34];
  const sx=fr*C+Math.floor(x/S),sy=Math.floor(y/S),i=(sy*im.w+sx)*4;
  if(im.data[i+3]){px[o]=im.data[i];px[o+1]=im.data[i+1];px[o+2]=im.data[i+2]}else{px[o]=bg[0];px[o+1]=bg[1];px[o+2]=bg[2]}}})});
const raw=Buffer.alloc((W*4+1)*H);for(let y=0;y<H;y++){raw[y*(W*4+1)]=0;px.copy(raw,y*(W*4+1)+1,y*W*4,(y+1)*W*4)}
const crcT=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc=b=>{let c=~0;for(const v of b)c=crcT[(c^v)&255]^(c>>>8);return(~c)>>>0};
const chunk=(t,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const td=Buffer.concat([Buffer.from(t),d]);const c=Buffer.alloc(4);c.writeUInt32BE(crc(td));return Buffer.concat([l,td,c])};
const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=6;
fs.writeFileSync("mages_truewest/out/left_views_compare.png",Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk("IHDR",ih),chunk("IDAT",zlib.deflateSync(raw)),chunk("IEND",Buffer.alloc(0))]));
console.log(W,H);
