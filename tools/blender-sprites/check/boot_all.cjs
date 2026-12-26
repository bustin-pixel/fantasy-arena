// A first visit, a second one, an update, and a connection that drops: the loading screen on the finished build (serve.cjs on 5392)
module.exports=async a=>{const U="http://127.0.0.1:5392/",out=[];await a.size(390,844,2);await a.send("Network.enable");const net=(o={})=>a.send("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1,...o});
const count=async r=>JSON.stringify(await a.js(`fetch("/__count${r?"?reset":""}",{cache:"no-store"}).then(r=>r.json())`));
const state=()=>a.js("(()=>{const e=document.querySelector('canvas[role=progressbar]');return [e?+(e.getAttribute('aria-valuenow')||0):-1,document.querySelector('#root')?.childElementCount||0]})()").catch(()=>[-2,0]);
const visit=async(name,{until=45,at}={})=>{const t0=Date.now();a.send("Page.navigate",{url:U});await a.sleep(150);let saw=false,max=-1,back=0;for(;;){const [p,r]=await state();if(p>=0){saw=true;if(p<max)back++;max=Math.max(max,p)}if(at)await at(p);if(r&&p===-1)break;if(Date.now()-t0>until*1000){out.push(name+" STILL NOT IN after "+until+"s at "+p);return}await a.sleep(40)}const t=((Date.now()-t0)/1000).toFixed(1);await a.sleep(900);await net();await a.shot("boot_"+name);out.push(`${name}: in the game after ${t}s, gate ${saw?"shown to "+max+"%":"not shown"}, went backwards ${back}, server ${await count(true)}, stored ${await a.js("localStorage.getItem('fantasy-arena/art')")}`)};
await net();await a.goto(U+"boot/gate.png");await a.send("Network.clearBrowserCache");await a.js("localStorage.clear()");await count(true);
await visit("first");await visit("second");await a.js("localStorage.setItem('fantasy-arena/art','older')");await visit("update");
// a slow line that dies at 40%
await a.goto(U+"boot/gate.png");await a.send("Network.clearBrowserCache");await a.js("localStorage.removeItem('fantasy-arena/art')");await count(true);let cut=0;await net({latency:20,downloadThroughput:60*125000});
await visit("dropped",{until:40,at:async p=>{if(p>=40&&!cut){cut=Date.now();await net({offline:true})}}}).catch(e=>out.push("dropped: "+e.message));out.push("cut "+(cut?"yes":"no"));await net();await visit("after_drop");
return "\n"+out.join("\n")};
