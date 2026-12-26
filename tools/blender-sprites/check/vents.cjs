// The Forge Golem's burning vents beside a Hunter's trap, at a few times.  OUT=vents
module.exports=async a=>{await a.size(1500,330,1,false);await a.goto('http://127.0.0.1:5288/');
const r=await a.js(`(async()=>{const {renderBattle}=await import('/src/engine/Renderer.ts');const {MatchController}=await import('/src/engine/MatchController.ts');const {createUnit}=await import('/src/entities/createUnit.ts');const {DUNGEONS}=await import('/src/data/dungeons.ts');
const urls=[...new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/src/assets/imageSprites.ts')))];const IS=await Promise.all(urls.map(u=>import(u)));
for(let i=0;i<60;i++){for(const m of IS)m.getPixelFrame('knight',0,'idle',0);if(IS.every(m=>m.hasPixelArt('knight')))break;await new Promise(r=>setTimeout(r,100))}
let clock=1e6;performance.now=()=>clock;const mc=new MatchController(5,['knight'],[],{mode:'depths',floor:1,dungeonId:'deep_forge'});const st=mc.state;
st.units.push(createUnit('knight','player',{x:240,y:400}));
const t0={ownerUid:'x',team:'enemy',radius:20,damage:1,stunSec:0,expiresAtTick:99999,armedAtTick:0};
st.traps=[{...t0,uid:'a',x:170,y:330,rider:{effectType:'burn',duration:3,params:{}}},{...t0,uid:'b',x:240,y:300,rider:{effectType:'burn',duration:3,params:{}}},{...t0,uid:'c',x:310,y:330}];
const cv=document.createElement('canvas');cv.width=480;cv.height=800;const ctx=cv.getContext('2d');const theme=DUNGEONS.deep_forge.theme;document.body.innerHTML='';document.body.style.cssText='margin:0;display:flex;background:#000';
for(let j=0;j<4;j++){for(let i=0;i<4;i++){clock+=45;renderBattle(ctx,mc.snapshot(),theme)}const c=document.createElement('canvas');c.width=370;c.height=320;const q=c.getContext('2d');q.imageSmoothingEnabled=false;q.drawImage(cv,140,265,185,160,0,0,370,320);document.body.append(c)}
return st.traps.length})()`);await a.sleep(300);await a.shot(process.env.OUT||'vents');return r};
