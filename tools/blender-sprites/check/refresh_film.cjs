// A refresh as the player sees it: every picture the browser puts up -> shots/<NAME>_NN.png, with its time in ms.
// SIZE=390x844x1 CPU=1 MBPS=0 FOR=5000 NAME=rf PAGE= BASE=  (SAVE='{...}' lays settings over the test save's)
module.exports=async a=>{const fs=require("fs"),{SIZE="390x844x1",CPU="1",MBPS="0",FOR="5000",NAME="rf",PAGE="",BASE="http://127.0.0.1:5288/"}=process.env;const [w,h,d]=SIZE.split("x").map(Number);
await a.size(w,h,d);await a.goto(BASE+PAGE);for(let i=0;i<50&&!(await a.js("document.querySelectorAll('.pager-page button').length>10&&!document.querySelector('canvas[role=progressbar]')"));i++)await a.sleep(200);await a.sleep(1200);
await a.send("Network.enable");if(+MBPS)await a.send("Network.emulateNetworkConditions",{offline:false,latency:40,downloadThroughput:+MBPS*125000,uploadThroughput:250000});await a.send("Emulation.setCPUThrottlingRate",{rate:+CPU});
for(const f of fs.readdirSync("shots"))if(f.startsWith(NAME+"_"))fs.unlinkSync("shots/"+f);
const out=[];let last="",n=0,t0=0;a.on("Page.screencastFrame",p=>{a.send("Page.screencastFrameAck",{sessionId:p.sessionId}).catch(()=>{});if(!t0||p.data===last)return;last=p.data;const f=NAME+"_"+String(n++).padStart(3,"0");fs.writeFileSync("shots/"+f+".png",Buffer.from(p.data,"base64"));out.push(f.slice(NAME.length+1)+"@"+(Date.now()-t0))});
await a.send("Page.startScreencast",{format:"png",maxWidth:w,maxHeight:h,everyNthFrame:1});await a.sleep(300);t0=Date.now();a.send("Page.reload",{}).catch(()=>{});await a.sleep(+FOR);await a.send("Page.stopScreencast");
await a.send("Emulation.setCPUThrottlingRate",{rate:1});await a.send("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});return n+" pictures: "+out.join(" ")};
