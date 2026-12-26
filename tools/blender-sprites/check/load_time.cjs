// How long a first visit and a first dungeon take to fetch everything. MBPS, RTT (ms), SAVE=file, URL
const fs=require("fs");module.exports=async a=>{const {MBPS="9",RTT="80",URL="http://127.0.0.1:5391/",DUN="The Wilds",W="390",H="844"}=process.env;
await a.size(+W,+H,2);await a.send("Network.enable");await a.send("Network.clearBrowserCache");
await a.send("Page.addScriptToEvaluateOnNewDocument",{source:"performance.setResourceTimingBufferSize(9000)"});
// the save of the dev game, so a dungeon can be entered
await a.goto("http://127.0.0.1:5288/");const save=await a.js("JSON.stringify(Object.entries(localStorage))");
await a.goto(URL+"arenas/wilds_tall.json");await a.js(`for(const [k,v] of ${save})localStorage[k]=v`);
await a.send("Network.clearBrowserCache");const slow=()=>a.send("Network.emulateNetworkConditions",{offline:false,latency:+RTT,downloadThroughput:+MBPS*125000,uploadThroughput:250000});if(!process.env.ONLY)await slow();
const list=t0=>a.js(`JSON.stringify(performance.getEntriesByType('resource').filter(e=>e.startTime>=${t0}).map(e=>[e.name.replace(location.origin,''),Math.round(e.startTime),Math.round(e.responseEnd),e.transferSize]))`).then(JSON.parse);
const quiet=async(t0,max)=>{let n=-1,s=0,t=Date.now();while(Date.now()-t<max){await a.sleep(500);const l=await list(t0);const busy=l.length!==n;n=l.length;s=busy?0:s+1;if(s>=4)break}return list(t0)};
const say=(name,l,t0)=>{const g={};for(const [n,s,e,b] of l){const k=/pixel\//.test(n)?"units":/arenas\//.test(n)?"arenas":/sprites\/(keep|shop|forge|chests)/.test(n)?"screens":/\.js|\.css/.test(n)?"code":/font/.test(n)?"font":"other";const q=g[k]??=[0,0,0];q[0]++;q[1]+=b;q[2]=Math.max(q[2],e-t0)}console.log(name,l.length,"files",(l.reduce((x,e)=>x+e[3],0)/1e6).toFixed(2)+" MB, last in at",(Math.max(...l.map(e=>e[2]))-t0)/1000+"s");for(const k in g)console.log("   ",k.padEnd(8),g[k][0]+" files",(g[k][1]/1e6).toFixed(2)+" MB","done "+(g[k][2]/1000).toFixed(1)+"s")};
a.send("Page.navigate",{url:URL});await a.sleep(1500);let fp=null;const boot=await quiet(0,45000);
const paint=await a.js("JSON.stringify(performance.getEntriesByType('paint').map(p=>[p.name,Math.round(p.startTime)]))");say("FIRST VISIT",boot,0);console.log("    first paint",paint);
if(process.env.BATTLE){await a.click("Dungeons: open");await a.sleep(2500);await quiet(0,8000);
console.log(await a.js(`(()=>{const b=[...document.querySelectorAll('button')].filter(e=>(e.getAttribute('aria-label')||'').startsWith(${JSON.stringify(DUN)})&&!(e.getAttribute('aria-label')||'').includes('book'));b[b.length-1]?.click();return b.length})()`));await a.sleep(2500);await quiet(0,8000);await slow();
const t0=await a.js("performance.now()");console.log(await a.js("(()=>{const b=[...document.querySelectorAll('button')].find(b=>/enter dungeon|descend again/i.test((b.getAttribute('aria-label')||'')+b.textContent));b?.click();return b?.textContent})()"));await a.sleep(500);say("INTO "+DUN,await quiet(t0,45000),t0)}
await a.send("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1})};
