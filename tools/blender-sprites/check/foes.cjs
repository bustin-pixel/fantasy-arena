// Every foe's box on the dungeon cards, met (above) and not met yet (below), one row per dungeon.  Z=4 OUT=foes ONLY=wilds
module.exports=async a=>{const Z=+(process.env.Z||4),ONLY=process.env.ONLY||'';await a.size(1100,900,1,false);await a.goto('http://127.0.0.1:5288/');await a.sleep(1500);
const r=await a.js(`(async()=>{const {foeBox}=await import('/src/components/keep/sheetArt.ts');const {DUNGEONS,DUNGEON_IDS,tierForFloorIn}=await import('/src/data/dungeons.ts');
const urls=[...new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/src/assets/imageSprites.ts')))];const IS=await Promise.all(urls.map(u=>import(u)));
const rows=DUNGEON_IDS.filter(d=>!${JSON.stringify(ONLY)}||d===${JSON.stringify(ONLY)}).map(d=>{const D=DUNGEONS[d],b=tierForFloorIn(D,1);return [d,[...Object.keys(b.monsters).sort((x,y)=>b.monsters[x]-b.monsters[y]),...(D.quest?[D.quest.spawnId]:[]),b.boss]]});
const ids=rows.flatMap(r=>r[1]);for(let i=0;i<100;i++){for(const m of IS)for(const u of ids)m.getPixelFrame(u,0,'idle',0);await new Promise(r=>setTimeout(r,60));if(i>50)break}
const Z=${Z};document.body.innerHTML='';document.body.style.cssText='margin:0;background:#20222c;overflow:hidden';const S=32,W=(S+4)*9,H=rows.length*(S*2+8);const c=document.createElement('canvas');c.width=W;c.height=H;const g=c.getContext('2d');
rows.forEach(([d,l],j)=>l.forEach((id,i)=>{foeBox(g,id,true,i*(S+4)+2,j*(S*2+8)+2,S,i===l.length-1?'Q':'3');foeBox(g,id,false,i*(S+4)+2,j*(S*2+8)+S+4,S,i===l.length-1?'Q':'3')}));
c.style.cssText='width:'+W*Z+'px;height:'+H*Z+'px;image-rendering:pixelated;display:block';document.body.append(c);return {w:W*Z,h:H*Z,rows}})()`);
await a.size(r.w,r.h,1,false);await a.sleep(300);await a.shot(process.env.OUT||'foes');return JSON.stringify(r.rows)};
