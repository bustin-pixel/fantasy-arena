const {decode}=require('./png.cjs');const fs=require('fs'),path=require('path');
const [,, id, dir]=process.argv;const dirs=['s','se','e','ne','n','nw','w','sw'];
let minM=999,minAt='',badA=0,cols=new Set(),below=0,cell=0,probs=[];
const fr=(im,i,c)=>{const o=Buffer.alloc(c*c*4);for(let y=0;y<c;y++)im.data.copy(o,y*c*4,(y*im.w+i*c)*4,(y*im.w+i*c+c)*4);return o;};
for(const d of dirs){const st=decode(path.join(dir,`${id}_${d}.png`));cell=st.h;const ay=cell-(+process.env.FOOT||8);
 const S={};for(const a of ['idle','walk','attack','death']){const im=decode(path.join(dir,`${id}_${d}_${a}.png`));S[a]=im;
  if(im.w!==cell*8||im.h!==cell)probs.push(`${d} ${a} size ${im.w}x${im.h}`);
  for(let f=0;f<8;f++){let t=999,b=-1,l=999,r=-1;for(let y=0;y<cell;y++)for(let x=0;x<cell;x++){const p=(y*im.w+f*cell+x)*4,A=im.data[p+3];if(A){if(A!==255)badA++;cols.add(im.data[p]<<16|im.data[p+1]<<8|im.data[p+2]);t=Math.min(t,y);b=Math.max(b,y);l=Math.min(l,x);r=Math.max(r,x);}}
   if(b<0){probs.push(`${d} ${a} f${f} empty`);continue;}
   const m=Math.min(t,l,cell-1-r);if(m<minM){minM=m;minAt=`${d} ${a} f${f}`;} if(b>ay&&a!=='death')below=Math.max(below,b-ay);}}
 const c=decode(path.join(dir,`${id}_corpse_${d}.png`));
 const eq=(a,b)=>a.equals(b);const s0=fr(st,0,cell);
 if(!eq(fr(S.idle,0,cell),s0))probs.push(`${d} idle0!=still`);
 if(!eq(fr(S.attack,0,cell),s0))probs.push(`${d} attack0!=still`);
 if(!eq(fr(S.attack,7,cell),s0))probs.push(`${d} attack7!=still`);
 if(!eq(fr(S.death,6,cell),fr(S.death,7,cell)))probs.push(`${d} death6!=7`);
 if(!eq(fr(S.death,7,cell),fr(c,0,cell)))probs.push(`${d} corpse!=death7`);
 const mir=dirs[{e:6,se:7,ne:5}[d]]; if(mir){const o=decode(path.join(dir,`${id}_${mir}.png`));let diff=0;for(let y=0;y<cell;y++)for(let x=0;x<cell;x++){const p=(y*cell+x)*4,q=(y*cell+cell-1-x)*4;if(st.data[p+3]!==o.data[q+3]||(st.data[p+3]&&(st.data[p]!==o.data[q]||st.data[p+1]!==o.data[q+1])))diff++;}if(diff<30)probs.push(`${d} looks mirrored (${diff}px)`);}
}
console.log(`${id}: cell ${cell}, smallest margin ${minM}px (${minAt}), colours ${cols.size}, soft alpha ${badA}, below feet row by ${below}px, problems: ${probs.length?probs.join('; '):'none'}`);
