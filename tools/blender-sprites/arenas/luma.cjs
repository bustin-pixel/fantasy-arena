// how bright and how strong in colour each floor is where units stand (rows 100..610), against the units themselves
const path=require("path"),K=require("../chests/sheet.cjs"),D=path.join(__dirname,"out");const med=a=>a.sort((x,y)=>x-y)[a.length>>1];
for(const n of process.argv.slice(2)){const q=K.decode(path.join(D,n+".png")),L=[],S=[];let hi=0;for(let y=100;y<610;y+=2)for(let x=40;x<q.w-40;x+=2){const i=(y*q.w+x)*4,[r,g,b]=[q.data[i],q.data[i+1],q.data[i+2]],l=.3*r+.59*g+.11*b,m=Math.max(r,g,b);L.push(l);S.push(m?(m-Math.min(r,g,b))/m:0);if(l>110)hi++}
const k=L.length,s=[...L].sort((a,b)=>a-b);console.log(n.padEnd(17),"luma",med(L).toFixed(0).padStart(3),"10-90%",s[k*.1|0].toFixed(0),"-",s[k*.9|0].toFixed(0),"colour",(med(S)*100).toFixed(0)+"%","bright",(hi/k*100).toFixed(1)+"%")}
