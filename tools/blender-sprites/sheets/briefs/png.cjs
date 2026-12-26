const fs=require("fs"),zlib=require("zlib");
function decode(file){const b=fs.readFileSync(file);let p=8,w,h,ct,bd,idat=[],plte,trns;
 while(p<b.length){const len=b.readUInt32BE(p),type=b.toString("ascii",p+4,p+8),d=b.subarray(p+8,p+8+len);
  if(type==="IHDR"){w=d.readUInt32BE(0);h=d.readUInt32BE(4);bd=d[8];ct=d[9]}else if(type==="IDAT")idat.push(d);else if(type==="PLTE")plte=d;else if(type==="tRNS")trns=d;p+=12+len}
 const raw=zlib.inflateSync(Buffer.concat(idat));const ch={0:1,2:3,3:1,4:2,6:4}[ct];const bpp=ch*(bd/8);const stride=w*bpp;
 const out=Buffer.alloc(w*h*4);let prev=Buffer.alloc(stride);let q=0;
 for(let y=0;y<h;y++){const f=raw[q++];const line=Buffer.from(raw.subarray(q,q+stride));q+=stride;
  for(let i=0;i<stride;i++){const a=i>=bpp?line[i-bpp]:0,bb=prev[i],c=i>=bpp?prev[i-bpp]:0;let v=line[i];
   if(f===1)v+=a;else if(f===2)v+=bb;else if(f===3)v+=(a+bb)>>1;else if(f===4){const pa=Math.abs(bb-c),pb=Math.abs(a-c),pc=Math.abs(a+bb-2*c);v+=(pa<=pb&&pa<=pc)?a:(pb<=pc?bb:c)}line[i]=v&255}
  for(let x=0;x<w;x++){const o=(y*w+x)*4;if(ct===6){line.copy(out,o,x*4,x*4+4)}else if(ct===2){out[o]=line[x*3];out[o+1]=line[x*3+1];out[o+2]=line[x*3+2];out[o+3]=255}else if(ct===3){const i=line[x];out[o]=plte[i*3];out[o+1]=plte[i*3+1];out[o+2]=plte[i*3+2];out[o+3]=trns&&i<trns.length?trns[i]:255}}
  prev=line}
 return {w,h,ct,bd,data:out}}
module.exports={decode};
if(require.main===module){const d="public/sprites/pixel/";
 for(const f of ["knight_s.png","knight_e.png","knight_n.png","knight_s_walk.png","knight_e_attack.png"]){const im=decode(d+f);const cell=80,frames=im.w/cell;const cols=new Map();let semi=0;
  const boxes=[];for(let fr=0;fr<frames;fr++){let x0=99,x1=-1,y0=99,y1=-1;for(let y=0;y<80;y++)for(let x=0;x<80;x++){const o=(y*im.w+fr*80+x)*4;const a=im.data[o+3];if(a>0){if(a<255)semi++;x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);const k=im.data[o]<<16|im.data[o+1]<<8|im.data[o+2];cols.set(k,(cols.get(k)||0)+1)}}boxes.push(`${x0}-${x1},${y0}-${y1}`)}
  const top=[...cols].sort((a,b)=>b[1]-a[1]).slice(0,14).map(([k,n])=>"#"+k.toString(16).padStart(6,"0")+":"+n).join(" ");
  console.log(f,`ct${im.ct}`,"frames",frames,"colors",cols.size,"semi-alpha px",semi,"\n  boxes x,y:",boxes.join(" | "),"\n  top:",top)}}
