// Films one big move of a boss, frame by frame, on a clock of its own (so it takes no longer than the pictures do).
//   PORT=NNNN MOVE=belly_flop TIER=elite TAG=x node cdp.cjs bossfilm.cjs     -> shots/bf_<TAG>/0000.png ...
// env: DUN (depths) W H (canvas) DECK LV GEAR SEED FPS (20) PRE POST (seconds before it begins, after it is over) WHICH (nth)
//      ROOM (0..3) SPEED CUT "x,y,w,h" (canvas px) HP (his life when it starts looking, in parts)
const fs = require("fs");
module.exports = async (a) => {
  const e = { DUN: "depths", W: 390, H: 760, DECK: "knight,fire_mage,berserker,healer", LV: 6, SEED: 3, FPS: 20, PRE: 0.5, POST: 1.2, WHICH: 1, ROOM: 3, TIER: "normal", TAG: "x", SPEED: 1, GEAR: "none", ...process.env };
  await a.size(500, 900, 1, false);
  await a.goto("http://127.0.0.1:5288/");
  for (let i = 0; i < 40 && !(await a.js("document.querySelectorAll('button').length>5")); i++) await a.sleep(200);
  const info = await a.js(`(async()=>{
    const e=${JSON.stringify(e)};
    // The very copies the page runs (the dev server adds a stamp to what was edited since it started).
    const im=(p)=>import(performance.getEntriesByType('resource').map(r=>r.name).filter(n=>n.includes('/src/'+p)).pop()??'/src/'+p);
    const [{MatchController},R,{ArenaStage},{EntranceFx,preloadEntrances},Art,Img,Kit,{SfxObserver}]=await Promise.all([im('engine/MatchController.ts'),im('engine/Renderer.ts'),im('engine/ArenaStage.ts'),im('engine/EntranceFx.ts'),im('assets/arenaArt.ts'),im('assets/imageSprites.ts'),im('engine/__tests__/sweepKit.ts'),im('audio/sfx.ts')]);
    const deck=e.DECK.split(','), lv=+e.LV;
    preloadEntrances();
    const D=await im('data/dungeons.ts'), {OTHER_BODIES}=await im('assets/bodies.ts'), dun=D.DUNGEONS[e.DUN], who=dun.tiers[0].boss;
    const foes=D.dungeonBestiaryIds(dun).flatMap(id=>[id,...(OTHER_BODIES[id]??[])]);
    for(const id of [...deck,...foes,'bloatling','skeleton']) Img.fetchFirst([id]), Img.getPixelFrame(id,0,'idle',0);
    const room=Art.dungeonRoom(dun.theme,1,+e.ROOM===3,+e.ROOM%3);
    const cv=document.createElement('canvas');cv.width=+e.W;cv.height=+e.H;const g=cv.getContext('2d');
    const stage=new ArenaStage(room), ent=new EntranceFx(stage);
    for(let i=0;i<100&&!stage.prepare(cv.width,cv.height);i++) await new Promise(r=>setTimeout(r,100));
    for(let i=0;i<150&&(!(deck.concat(who)).every(id=>Img.getPixelFrame(id,0,'attack',0))||!foes.every(id=>Img.getPixelFrame(id,0,'idle',0)));i++) await new Promise(r=>setTimeout(r,100));
    await new Promise(r=>setTimeout(r,800));
    const mc=new MatchController(+e.SEED,deck,[],{mode:'depths',dungeonId:e.DUN,floor:5,isBoss:true,unitLevels:Object.fromEntries(deck.map(d=>[d,lv])),itemLoadouts:e.GEAR==='none'?{}:Kit.gearFor(deck,e.GEAR),tier:e.TIER});
    deck.forEach((id,i)=>mc.deploy('player',id,{x:90+i*100,y:560}));
    // The painter's clock, a frame at a time.
    const real=performance.now.bind(performance); let clock=real(); performance.now=()=>clock;
    const boss=()=>mc.state.units.find(u=>u.bossMove&&u.bossMove.id===e.MOVE)??mc.state.units.find(u=>u.defId===who);
    const shots=[]; let nth=0, was=null, started=-1, over=-1, n=0; const pre=[];
    const step=1000/+e.FPS, sfx=new SfxObserver();
    let acc=0;
    const paint=()=>{R.renderBattle(g,mc.snapshot(),{stage,entrances:ent,tickFrac:Math.min(1,acc/50)});};
    // Moves he makes once, and the life he has left when he does (a little more).
    const ONCE={plate_breaks:0.79,bursting:0.08,comes_apart:0.08,into_the_dark:0.54,too_fast:0.38,saplings:0.63,forest:0.37,molten_floor:2,meltdown:0.52,eclipse:2,two_wardens:0.52,last_light:0.03,choir:0.74,last_flight:0.54,prayer:0.9,prayer_breaks:0.9,call_guards:0.92,drinks:0.92,bottle_drops:0.92,price:2,hostage:0.47};
    // Fast to where the move begins: painted at each tick, so nothing is new when it starts.
    while(n<12000){
      mc.tick(); n++; clock+=50/ +e.SPEED;
      const b=boss(); const mv=b&&b.bossMove; const id=mv&&mv.id;
      const enter=e.MOVE==='enter'&&b;
      if(id&&id!==was&&id===e.MOVE) nth++;
      was=id;
      const near=b&&(ONCE[e.MOVE]?b.hp<b.maxHp*ONCE[e.MOVE]:b.abilityCooldown<=+e.PRE*20+1);
      if(near||(b&&nth)){ paint(); pre.push(cv.toDataURL('image/png')); if(pre.length>+e.PRE*20) pre.shift(); } else if(n%4===0) paint();
      if(nth>=+e.WHICH&&id===e.MOVE) break;
      if(['victory','defeat','draw'].includes(mc.phase)) break;
    }
    const at=mc.state.tick, phase=mc.phase;
    const out=[...pre]; const log=[];
    let left=+e.POST*1000; const ms=[];
    for(let i=0;i<+e.FPS*22&&left>0;i++){
      clock+=step; acc+=step*+e.SPEED; while(acc>=50){acc-=50;mc.tick();}
      const t0=real(); paint(); g.getImageData(0,0,1,1); ms.push(real()-t0); out.push(cv.toDataURL('image/png'));
      const b=boss(); const mv=b&&b.state!=='dead'&&b.bossMove; log.push(mv?mv.id[0]+mv.t:'-');
      if(!(mv&&(mv.id===e.MOVE||mv.id===e.AND))) left-=step;
    }
    performance.now=real;
    window.__out=out;
    return {room,at,phase,nth,frames:out.length,pre:pre.length,ms:'mean '+(ms.reduce((x,y)=>x+y,0)/ms.length).toFixed(1)+' worst '+ms.sort((x,y)=>y-x).slice(0,6).map(x=>x.toFixed(0)).join(' ')+' median '+ms[ms.length>>1].toFixed(1),log:log.join(' '),units:mc.state.units.map(u=>u.defId+':'+Math.round(u.hp)+(u.state==='dead'?'+':'')).join(' ')};
  })()`);
  const dir = `${__dirname}/shots/bf_${e.TAG}`;
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  for (let i = 0; i < info.frames; i += 20) {
    const part = await a.js(`window.__out.slice(${i},${i + 20})`);
    part.forEach((p, j) => fs.writeFileSync(`${dir}/${String(i + j).padStart(4, "0")}.png`, Buffer.from(p.split(",")[1], "base64")));
  }
  return info;
};
