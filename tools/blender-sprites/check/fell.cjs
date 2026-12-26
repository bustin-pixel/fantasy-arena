// A dead boss keeps the way it fell while its killer walks round it.  UNIT=dire_alpha OUT=fell
module.exports=async a=>{const id=process.env.UNIT||'dire_alpha';await a.size(1500,330,1,false);await a.goto('http://127.0.0.1:5288/');
const r=await a.js(`(async()=>{const {renderBattle}=await import('/src/engine/Renderer.ts');const {MatchController}=await import('/src/engine/MatchController.ts');const {createUnit}=await import('/src/entities/createUnit.ts');const {DUNGEONS}=await import('/src/data/dungeons.ts');
const urls=[...new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/src/assets/imageSprites.ts')))];const IS=await Promise.all(urls.map(u=>import(u)));
for(let i=0;i<80;i++){for(const m of IS)for(const u of ['${id}','knight'])m.getPixelFrame(u,0,'idle',0);if(IS.every(m=>m.hasPixelArt('${id}')&&m.hasPixelArt('knight')))break;await new Promise(r=>setTimeout(r,100))}
let clock=1e6;performance.now=()=>clock;const mc=new MatchController(5,['knight'],[],{mode:'depths',floor:1,dungeonId:'wilds'});const st=mc.state;
const b=createUnit('${id}','enemy',{x:240,y:300}),k=createUnit('knight','player',{x:150,y:320});b.targetUid=k.uid;k.targetUid=b.uid;st.units.push(b,k);
const cv=document.createElement('canvas');cv.width=480;cv.height=800;const ctx=cv.getContext('2d');const theme=DUNGEONS.wilds.theme;document.body.innerHTML='';document.body.style.cssText='margin:0;display:flex;background:#000';
const shot=()=>{const c=document.createElement('canvas');c.width=300;c.height=320;c.getContext('2d').drawImage(cv,90,120,300,320,0,0,300,320);document.body.append(c)};
const paint=ms=>{for(let i=0;i<ms/50;i++){clock+=50;st.tick++;for(const u of st.units)u.animTime+=.05;renderBattle(ctx,mc.snapshot(),theme)}};
paint(400);shot();b.hp=0;b.state='dead';paint(1300);shot();for(const [x,y] of [[200,400],[330,390],[360,300]]){k.pos={x,y};paint(150);shot()}return urls.length})()`);await a.sleep(300);await a.shot(process.env.OUT||'fell');return r};
