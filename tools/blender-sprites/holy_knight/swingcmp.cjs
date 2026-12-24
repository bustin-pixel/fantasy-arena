// Holy Knight, the cut that stops level: node swingcmp.cjs <out.png> <before dir> <after dir> [views csv] : attack frames 2-6, BEFORE (top) and AFTER (below) for each view, 4x on dark, labelled
const fs=require("fs"),zlib=require("zlib");
function decode(file){      // 8-bit RGBA, not interlaced: what holy_knight.py writes
 const b=fs.readFileSync(file);let p=8,w=0,h=0,ct=0,bd=0;const idat=[];
 while(p<b.length){const len=b.readUInt32BE(p),t=b.toString("latin1",p+4,p+8);if(t==="IHDR"){w=b.readUInt32BE(p+8);h=b.readUInt32BE(p+12);bd=b[p+16];ct=b[p+17]}else if(t==="IDAT")idat.push(b.subarray(p+8,p+8+len));p+=12+len}
 if(bd!==8||ct!==6)throw new Error(file+": not 8-bit RGBA");
 const raw=zlib.inflateSync(Buffer.concat(idat)),bpp=4,st=w*bpp,data=Buffer.alloc(w*h*4);
 for(let y=0;y<h;y++){const f=raw[y*(st+1)];for(let x=0;x<st;x++){const v=raw[y*(st+1)+1+x],a=x>=bpp?data[y*st+x-bpp]:0,u=y?data[(y-1)*st+x]:0,c=(y&&x>=bpp)?data[(y-1)*st+x-bpp]:0;
  let r=v;if(f===1)r=v+a;else if(f===2)r=v+u;else if(f===3)r=v+((a+u)>>1);else if(f===4){const q=a+u-c,pa=Math.abs(q-a),pb=Math.abs(q-u),pc=Math.abs(q-c);r=v+(pa<=pb&&pa<=pc?a:pb<=pc?u:c)}data[y*st+x]=r&255}}
 return{w,h,data}}
const [out,bdir,adir,vcsv]=process.argv.slice(2);const views=(vcsv||"s,se,e,ne,n,nw,w,sw").split(",");
const S=4,F0=2,F1=6,NF=F1-F0+1,LAB=14,CW=80*S,W=NF*CW,RH=80*S+LAB,H=views.length*2*RH;
const BG=[0x3a,0x3a,0x40],px=Buffer.alloc(W*H*4);for(let i=0;i<W*H;i++){px[i*4]=BG[0];px[i*4+1]=BG[1];px[i*4+2]=BG[2];px[i*4+3]=255}
const FONT={A:"010101111101101",B:"110101110101110",E:"111100110100111",F:"111100110100100",N:"101111111111101",O:"111101101101111",R:"110101110101101",S:"011100010001110",T:"111010010010010",W:"101101111111101",
 "0":"111101101101111","1":"010110010010111","2":"110001010100111","3":"110001010001110","4":"101101111001001","5":"111100110001110","6":"011100110101010"," ":"000000000000000"};
const set=(x,y,c)=>{if(x<0||y<0||x>=W||y>=H)return;const o=(y*W+x)*4;px[o]=c[0];px[o+1]=c[1];px[o+2]=c[2]};
const text=(s,x,y,c)=>{for(const ch of s){const g=FONT[ch]||FONT[" "];for(let r=0;r<5;r++)for(let q=0;q<3;q++)if(g[r*3+q]==="1")for(let a=0;a<2;a++)for(let b=0;b<2;b++)set(x+q*2+a,y+r*2+b,c);x+=8}};
views.forEach((v,vi)=>{[[bdir,"BEFORE",[0xd8,0x8a,0x8a]],[adir,"AFTER",[0x9a,0xd8,0x9a]]].forEach(([dir,name,col],k)=>{
 const im=decode(`${dir}/holy_knight_${v}_attack.png`);const y0=(vi*2+k)*RH;
 for(let f=F0;f<=F1;f++){const x0=(f-F0)*CW;text(`${v.toUpperCase()} ${name} ${f}`,x0+4,y0+2,col);
  for(let y=0;y<80*S;y++)for(let x=0;x<CW;x++){const sx=f*80+Math.floor(x/S),sy=Math.floor(y/S),i=(sy*im.w+sx)*4;
   if(im.data[i+3])set(x0+x,y0+LAB+y,[im.data[i],im.data[i+1],im.data[i+2]]);else if(x===0||sy===73)set(x0+x,y0+LAB+y,[0x30,0x30,0x36])}}
 if(k===1)for(let x=0;x<W;x++)set(x,y0+RH-1,[0x60,0x60,0x68])})});
const raw=Buffer.alloc((W*4+1)*H);for(let y=0;y<H;y++){raw[y*(W*4+1)]=0;px.copy(raw,y*(W*4+1)+1,y*W*4,(y+1)*W*4)}
const T=(()=>{const t=[];for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xedb88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc=b=>{let c=~0;for(const v of b)c=T[(c^v)&255]^(c>>>8);return(~c)>>>0};
const ch=(t,d)=>{const l=Buffer.alloc(4);l.writeUInt32BE(d.length);const td=Buffer.concat([Buffer.from(t),d]);const c=Buffer.alloc(4);c.writeUInt32BE(crc(td));return Buffer.concat([l,td,c])};
const ih=Buffer.alloc(13);ih.writeUInt32BE(W,0);ih.writeUInt32BE(H,4);ih[8]=8;ih[9]=6;
fs.writeFileSync(out,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),ch("IHDR",ih),ch("IDAT",zlib.deflateSync(raw)),ch("IEND",Buffer.alloc(0))]));console.log(out,W,H);
