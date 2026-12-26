// A dungeon's book in the Compendium, turned page by page.  BOOK="The Sealed Vault" W H D TURNS=8 OUT=bookpage
module.exports=async a=>{const {BOOK="The Sealed Vault",W=390,H=844,D=1,TURNS=8,OUT="bookpage"}=process.env;await a.size(+W,+H,+D);await a.goto("http://127.0.0.1:5288/");
const btn=()=>a.js("[...document.querySelectorAll('button,[role=button]')].map(b=>b.getAttribute('aria-label')||b.textContent.trim()).filter(Boolean).join(' | ')");
for(let i=0;i<50&&!(await a.js("document.querySelectorAll('button').length>10"));i++)await a.sleep(200);await a.sleep(400);
const hit=re=>a.js(`(()=>{const b=[...document.querySelectorAll('button,[role=button]')].find(b=>${re}.test((b.getAttribute('aria-label')||'')+' '+b.textContent));if(!b)return 'none';b.click();return b.getAttribute('aria-label')||b.textContent})()`);
const log=[await hit("/compendium/i")];await a.sleep(1200);log.push(await hit(`/${BOOK}/i`));await a.sleep(2200);await a.shot(OUT+"_0");
for(let i=1;i<=+TURNS;i++){const r=await hit("/next page|turn.*(forward|on|right)|next/i");if(r==='none'){log.push("no next: "+(await btn()).slice(0,400));break}await a.sleep(1100);await a.shot(OUT+"_"+i);log.push(r)}
return log};
