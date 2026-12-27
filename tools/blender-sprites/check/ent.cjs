// LEAVE=n|w|e BAND="knight:200:330;archer:280:360" (unit:x:y) films the band leaving by that way instead.
// PRE=ms: the room as it is, that long before anything happens (its fade-in is over by then: about 1500).
// LIST="lich:240:0;ghoul:180:300" ROOM=floorNo|boss W H K(crop box in field units "x,y,w,h") DUR DT OUT  MODE=sheet|gif|both  COLS SC TIMES=
module.exports=async a=>{const fs=require('fs');const E=process.env;const W=+(E.W||1280),H=+(E.H||800),DUR=+(E.DUR||3000),DT=+(E.DT||80),SC=+(E.SC||1);const dun=E.DUN||'bonefields';
await a.size(400,400,1,false);await a.goto('http://127.0.0.1:5288/');for(let i=0;i<60&&!(await a.js("document.querySelectorAll('button').length>5"));i++)await a.sleep(200);/* everything it imports is loaded by then: look its copies up only now */
const box=(E.K||'0,0,480,400').split(',').map(Number);
const info=await a.js(`(async()=>{const got=performance.getEntriesByType('resource').map(r=>r.name);const imp=p=>import(got.filter(n=>n.split('?')[0].endsWith(p)).pop()||p);
const [{MatchController},{sendIn,stepArrivals},{createUnit},{ArenaStage},EF,{renderBattle},{dungeonRoom},{getUnitDef},IS0,{fieldTransform}]=await Promise.all(['/src/engine/MatchController.ts','/src/engine/Arrivals.ts','/src/entities/createUnit.ts','/src/engine/ArenaStage.ts','/src/engine/EntranceFx.ts','/src/engine/Renderer.ts','/src/assets/arenaArt.ts','/src/data/units.ts','/src/assets/imageSprites.ts','/src/engine/Renderer.ts'].map(imp));
const isu=performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/src/assets/imageSprites.ts'));const ISs=await Promise.all([...new Set(isu)].map(imp));const IS={getPixelFrame:(...x)=>ISs.map(m=>m.getPixelFrame(...x)),hasPixelArt:i=>ISs.every(m=>!!m.getPixelFrame(i,0,"idle",0))};
const theme=(await imp('/src/data/dungeons.ts')).DUNGEONS['${dun}'].theme;
let clock=1e6;performance.now=()=>clock;
const LEAVE=${JSON.stringify(E.LEAVE||'')},BAND=${JSON.stringify((E.BAND||'knight:190:330;archer:285:350;arcane_mage:215:400;rogue:270:415').split(';').map(s=>s.split(':')))};const LIST=LEAVE?BAND.map(([id])=>[id,0,1e9]):${JSON.stringify((E.LIST||'lich:240:0').split(';').map(s=>s.split(':')))};
EF.preloadEntrances();for(let i=0;i<${+(E.WAIT||60)};i++){for(const [id] of LIST)IS.getPixelFrame(id,0,'idle',0);if(LIST.every(([id])=>IS.hasPixelArt(id)))break;await new Promise(r=>setTimeout(r,100))}
const boss=${E.ROOM==='boss'};const room=${E.ROOM&&/[a-z]\d?$/.test(E.ROOM)&&E.ROOM!=='boss'?JSON.stringify(E.ROOM):`dungeonRoom(theme,${/^\d+$/.test(E.ROOM||'')?E.ROOM:1},boss,0)`};
const stage=new ArenaStage(room),ent=new EF.EntranceFx(stage);
const mc=new MatchController(5,['knight','archer'],[],{mode:'depths',floor:1,dungeonId:'${dun}'});
const cv=document.createElement('canvas');cv.width=${W};cv.height=${H};const ctx=cv.getContext('2d');
for(let i=0;i<60&&!stage.prepare(${W},${H});i++)await new Promise(r=>setTimeout(r,100));await new Promise(r=>setTimeout(r,900));
let ticks=0,ms=0;const q=LIST.map(([id,x,at])=>({id,x:+x,at:+at}));const frames=[];
const {scale,offsetX,offsetY}=(await imp('/src/utils/constants.ts')).fieldTransform?.(${W},${H})??(await imp('/src/engine/Renderer.ts')).fieldTransform?.(${W},${H})??{scale:${H}/800,offsetX:(${W}-480*${H}/800)/2,offsetY:0};
const B=${JSON.stringify(box)};const cx=Math.round(offsetX+B[0]*scale),cy=Math.round(offsetY+B[1]*scale),cw=Math.round(B[2]*scale),ch=Math.round(B[3]*scale);
const crop=document.createElement('canvas');crop.width=Math.round(cw*${SC});crop.height=Math.round(ch*${SC});const c2=crop.getContext('2d');c2.imageSmoothingEnabled=false;
const st=mc.state;const {sendAsRare}=await imp('/src/engine/kits/rares/index.ts');const made=e=>{const u=createUnit(e.id,'enemy',{x:e.x,y:18});if(${E.RARE!=='0'})sendAsRare(u,'normal');return u};let outro=null;if(LEAVE){for(const [id,x,y] of BAND)st.units.push(createUnit(id,'player',{x:+x,y:+y}));const {OutroCinematic}=await imp('/src/hooks/OutroCinematic.ts');outro=new OutroCinematic(st);outro.walkOff({n:'up',w:'left',e:'right'}[LEAVE],()=>{},l=>stage.way(LEAVE,l))}
for(let t=-${+(E.PRE||0)};t<=${DUR};t+=${DT}){while(ms+50<=t){ms+=50;for(const e of q)if(!e.done&&ms>=e.at){e.done=1;sendIn(st,made(e),e.x)}stepArrivals(st);for(const u of st.units)u.animTime+=.05}
if(outro&&t>=0)outro.step(t?${DT}:0);clock=1e6+t;const snap=mc.snapshot();renderBattle(ctx,snap,{stage,entrances:ent,tickFrac:(t-ms)/50,leaving:outro&&t>=0?LEAVE:null,facings:outro&&t>=0?outro.facings():null});
c2.clearRect(0,0,crop.width,crop.height);c2.drawImage(cv,cx,cy,cw,ch,0,0,crop.width,crop.height);frames.push(crop.toDataURL('image/png').slice(22))}
window.__f=frames;return {room,n:frames.length,w:crop.width,h:crop.height,scale,joined:st.units.map(u=>[u.defId,u.pos])}})()`);
const n=info.n;const dir=__dirname+'/fr_'+(E.OUT||'ent');fs.rmSync(dir,{recursive:true,force:true});fs.mkdirSync(dir);
for(let i=0;i<n;i++)fs.writeFileSync(dir+'/'+String(i).padStart(3,'0')+'.png',Buffer.from(await a.js(`window.__f[${i}]`),'base64'));
if(E.SHEET!=='0'){const pick=(E.TIMES?E.TIMES.split(',').map(t=>Math.round(+t/DT)):Array.from({length:Math.min(n,24)},(_,i)=>Math.round(i*(n-1)/Math.min(n-1,23)))).filter(i=>i<n);
await a.size(info.w*(+E.COLS||6)+4,Math.ceil(pick.length/(+E.COLS||6))*info.h,1,false);await a.js(`document.body.innerHTML='';document.body.style.cssText='margin:0;background:#000;display:flex;flex-wrap:wrap;overflow:hidden';for(const i of ${JSON.stringify(pick)}){const m=new Image();m.src='data:image/png;base64,'+window.__f[i];m.style.cssText='width:${info.w}px;height:${info.h}px;display:block';document.body.append(m)}`);await a.sleep(300);await a.shot(E.OUT||'ent')}
return info};
