// The reserves at every kind of window: TAG, SIZES="393x682x3;820x1180x2;1920x1080x1", DECK, DUN. While placing, then a fight at the first size.
module.exports=async a=>{const {TAG="tray",SIZES="393x682x2;820x1180x1;1280x720x1;1920x1080x1",DECK="knight,archer,arcane_mage,warrior",DUN="The Depths",LV=14}=process.env;
const U="http://127.0.0.1:5288/",sizes=SIZES.split(";").map(s=>s.split("x").map(Number));const [W,H,D]=sizes[0];
const until=async(q,n=60)=>{for(let i=0;i<n;i++){if(await a.js(q))return true;await a.sleep(150)}return false};const ready="document.querySelectorAll('button').length>10";
await a.size(W,H,D);await a.goto(U);await until(ready);
await a.js(`(async()=>{const k='fantasy-arena/save/v1',s=JSON.parse(localStorage[k]);const g=await import('/src/meta/guides.ts');const l=await import('/src/meta/leveling.ts');s.guides=g.veteranGuides(20);s.deck=${JSON.stringify(DECK.split(","))};s.unlockedUnits=[...new Set([...s.unlockedUnits,...s.deck])];s.warbands&&(s.warbands[s.activeWarband||0]=[...s.deck]);for(const u of s.unlockedUnits)s.unitXp[u]=l.totalXpForLevel(${LV});for(const d in s.dungeons)s.dungeons[d]={...s.dungeons[d],highestClearedFloor:0};localStorage[k]=JSON.stringify(s)})()`);
await a.goto(U);await until(ready);await a.sleep(500);await a.click("Dungeons: open");await a.sleep(1200);
await a.js(`(()=>{const b=[...document.querySelectorAll('button')].filter(e=>(e.getAttribute('aria-label')||'').startsWith(${JSON.stringify(DUN)})&&!(e.getAttribute('aria-label')||'').includes('book'));b[b.length-1].click()})()`);
const go="[...document.querySelectorAll('button')].find(b=>/enter dungeon|descend again/i.test((b.getAttribute('aria-label')||'')+b.textContent))";await until("!!"+go);await a.click("Normal");await a.sleep(200);await a.js(go+".click()");
await until("!!document.querySelector('.field-canvas')");await a.sleep(1100);
// Which of the arena's pictures it is drawn in.
const PIC=`(async()=>{const A=await import('/src/engine/ArenaStage.ts'),c=document.querySelector('.field-canvas');return 'drawn in '+A.pickSize(c.width,c.height).size+''})()`;
const box=()=>a.js("(()=>{const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();return {x:b.left,y:b.top,w:b.width,h:b.height}};return {f:r('.field-canvas'),t:r('.war-tray'),n:[...document.querySelectorAll('.war-tray .war-reserve')].map(e=>{const b=e.getBoundingClientRect();return Math.round(b.width)+'x'+Math.round(b.height)}).join(' ')}})()");
await a.js("[...document.querySelectorAll('button')].filter(b=>b.textContent.trim().endsWith('dev')).forEach(b=>b.style.display='none')");for(const [w,h,d] of sizes){await a.size(w,h,d||1);await a.sleep(700);await a.shot(`${TAG}_${w}x${h}`);const b=await box();console.log(`${w}x${h} tray ${b.t?Math.round(b.t.h):"-"} field ${Math.round(b.f.h)} fight x${Math.min(b.f.w/480,b.f.h/720).toFixed(3)} taps ${b.n} | ${await a.js(PIC)}`)}
if(process.env.PLACE==="0")return;await a.size(W,H,D);await a.sleep(400);
const second=await a.js("(()=>{const e=document.querySelectorAll('.war-reserve')[2];if(!e)return 'none';e.click();return e.getAttribute('aria-label')})()");console.log("tapped",second);await a.sleep(300);await a.shot(TAG+"_picked");
for(const [x,y] of [[140,470],[340,470],[240,455],[240,560]]){const {f}=await box(),s=Math.min(f.w/480,f.h/720);await a.tap(f.x+(f.w-480*s)/2+x*s,f.y+(f.h-720*s)/2+y*s);await a.sleep(250);if(x===340)await a.shot(TAG+"_two")}
await a.sleep(600);await a.shot(TAG+"_count");await a.sleep(6500);await a.shot(TAG+"_fight")};
