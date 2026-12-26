// Is everybody on the Collection there when it opens? Waits WAIT ms at Home, opens it, and says how much art was asked for before and
// how many cards still change afterwards. SIZE=390x844x2 CPU=4 (slowdown) WAIT=4000 NAME
module.exports=async a=>{const {SIZE="390x844x2",CPU="4",WAIT="4000",NAME="co"}=process.env,[w,h,d]=SIZE.split("x").map(Number);await a.size(w,h,d);
const base="http://127.0.0.1:5288/";await a.goto(base+"boot/gate.png");await a.js(`(async()=>{const k='fantasy-arena/save/v1',s=JSON.parse(localStorage[k]||'null');if(s){const g=await import('/src/meta/guides.ts');s.guides=g.veteranGuides(20);localStorage[k]=JSON.stringify(s)}})()`);
await a.send("Emulation.setCPUThrottlingRate",{rate:+CPU});await a.goto(base);await a.js(`performance.setResourceTimingBufferSize(9000)`);await a.sleep(+WAIT-1500);
const art=()=>a.js(`(()=>{const e=performance.getEntriesByType('resource').filter(r=>r.name.includes('sprites/pixel/')&&r.name.includes('.png')&&r.initiatorType==='img');return e.length+' files, '+new Set(e.map(r=>r.name.split('/').pop().replace(/_(s|se|e|ne|n|nw|w|sw)(_.*)?\\.png.*/,''))).size+' units'})()`);
const out=["home "+await a.js("[...document.querySelectorAll('.armoury-card')].length")+" cards, asked for "+await art()];
await a.js(`(()=>{const sum=c=>{const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)n=(n*31+d[i]+d[i+1]*3+d[i+2]*7)|0;return n};window.__cards=()=>[...document.querySelectorAll('.armoury-card canvas')].map(sum);window.__hall=()=>sum(document.querySelector('.keep-stage canvas'));window.__first=__cards()})()`);
await a.js(`[...document.querySelectorAll('.pager-tab')].find(b=>/collection/i.test(b.getAttribute('aria-label')||b.textContent)).click()`);const t0=Date.now();
const changed=()=>a.js("(()=>{const n=__cards();return n.filter((v,i)=>v!==__first[i]).length+'/'+n.length})()");
for(const at of [450,1200,3000]){await a.sleep(Math.max(0,at-(Date.now()-t0)));await a.shot(NAME+"_"+at);out.push(((Date.now()-t0)/1000).toFixed(1)+"s: cards not as they were "+await changed()+", "+await art())}
const h1=await a.js("__hall()"),c1=JSON.stringify(await a.js("__cards()"));let moved=0,cm=0;for(let i=0;i<5;i++){await a.sleep(170);if(await a.js("__hall()")!==h1)moved++;if(JSON.stringify(await a.js("__cards()"))!==c1)cm++}out.push("warband moving: "+(moved>0)+", cards moving: "+(cm>0));
await a.send("Emulation.setCPUThrottlingRate",{rate:1});return out.join("\n")};
