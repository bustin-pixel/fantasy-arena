// node blink.cjs <id> <folder>: pops. Per view and clip: pixels that change for ONE frame and change back (A B A), and the biggest such cluster.
const {decode}=require("../sheets/briefs/png.cjs");const [,,id,dir]=process.argv;
for(const a of ["idle","walk","attack","death","walk_attack"]){let line=a.padEnd(12);
 for(const d of ["s","se","e","ne","n","nw","w","sw"]){let im;try{im=decode(`${dir}/${id}_${d}_${a}.png`)}catch(e){continue}const c=im.h,n=im.w/c;
  const px=(f,x,y)=>im.data.readUInt32BE((y*im.w+((f+n)%n)*c+x)*4);const loop=a==="idle"||a==="walk"||a==="walk_attack";let worst=0,wf=-1,tot=0;
  for(let f=loop?0:1;f<(loop?n:n-1);f++){const m=new Uint8Array(c*c);let k=0;for(let y=0;y<c;y++)for(let x=0;x<c;x++){const p=px(f-1,x,y),q=px(f,x,y),r=px(f+1,x,y);if(q!==p&&p===r){m[y*c+x]=1;k++}}
   tot+=k;for(let i=0;i<c*c;i++)if(m[i]===1){let st=[i],s=0;m[i]=2;while(st.length){const j=st.pop();s++;for(const q of [j-1,j+1,j-c,j+c])if(m[q]===1){m[q]=2;st.push(q)}}if(s>worst){worst=s;wf=f}}}
  line+=` ${d}:${(tot/n).toFixed(0)}/${worst}@${wf}`}console.log(line)}
