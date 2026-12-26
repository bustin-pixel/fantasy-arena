// node check.cjs <id> <folder> <cell> <walk_attack 0|1> <enter strip> <enter frames> [ground row]: the contract, measured on the files
const fs=require("fs"),{decode}=require("../sheets/briefs/png.cjs");const [,,id,dir,cs,wa,ent,en]=process.argv;const c=+cs,bad=[];const cols=new Set();
const D=["s","se","e","ne","n","nw","w","sw"],A=["idle","walk","attack","death"].concat(+wa?["walk_attack"]:[]);let files=0;
const load=(p,n)=>{const im=decode(p);files++;if(im.w!==c*n||im.h!==c)bad.push(p+" size "+im.w+"x"+im.h);
 for(let i=0;i<im.w*im.h;i++){const a=im.data[i*4+3];if(a!==0&&a!==255)bad.push(p+" alpha "+a);if(a)cols.add(im.data.readUIntBE(i*4,3))}
 let m=99;for(let y=0;y<c;y++)for(let x=0;x<im.w;x++)if(im.data[(y*im.w+x)*4+3]){const q=x%c;m=Math.min(m,q,c-1-q,y);if(y===c-1)bad.push(p+" last row used")}
 if(m<3)bad.push(p+" margin "+m);im.m=m;return im};
const fr=(im,f)=>{const b=Buffer.alloc(c*c*4);for(let y=0;y<c;y++)im.data.copy(b,y*c*4,(y*im.w+f*c)*4,(y*im.w+f*c+c)*4);return b};
const W_BOB=[-1,-1,0,0,-1,-1,0,0];let mm=99;
for(const d of D){const st=load(`${dir}/${id}_${d}.png`,1),co=load(`${dir}/${id}_corpse_${d}.png`,1),C={};for(const a of A){C[a]=load(`${dir}/${id}_${d}_${a}.png`,8);mm=Math.min(mm,C[a].m)}
 const S=fr(st,0),eq=(x,y,n)=>{if(!x.equals(y))bad.push(d+" "+n)};eq(fr(C.idle,0),S,"idle0!=still");eq(fr(C.attack,0),S,"attack0!=still");eq(fr(C.attack,7),S,"attack7!=still");eq(fr(C.death,6),fr(C.death,7),"death6!=7");eq(fr(C.death,7),fr(co,0),"death7!=corpse");eq(fr(C.death,0),S,"death0!=still");
 if(+wa){const top=[];for(let f=0;f<8;f++){let best=null;for(const b of [0,1,-1,2]){let n=0,k=0;const p=fr(C.attack,f),q=fr(C.walk_attack,f);for(let y=2;y<50;y++)for(let x=0;x<c;x++){const i=(y*c+x)*4,j=((y+b)*c+x)*4;n++;if(p.readUInt32BE(i)!==q.readUInt32BE(j))k++}if(!best||k<best[1])best=[b,k]}top.push(best.join(":"))}console.log(d.padEnd(3),"walk_attack = attack moved down by px:differing pixels in rows 2-49 ",top.join(" "))}}
if(ent){const im=load(ent,+en);if(!fr(im,+en-1).equals(fr(decode(`${dir}/${id}_s.png`),0)))bad.push("entrance last frame != still")}
console.log("files",files,"colours",cols.size,"smallest clip margin",mm,"problems:",bad.length?bad.join("; "):"none");
