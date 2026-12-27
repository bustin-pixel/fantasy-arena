// node cdp.cjs steps.cjs   (steps.cjs exports async ({goto, js, shot, tap, sleep, size}) => ...)
const http=require("http"),fs=require("fs"),path=require("path");const PORT=+(process.env.PORT||9444);
const get=(p,m="GET")=>new Promise((r,j)=>{const q=http.request({port:PORT,path:p,method:m,host:"127.0.0.1"},s=>{let d="";s.on("data",c=>d+=c);s.on("end",()=>r(JSON.parse(d)))});q.on("error",j);q.end()});
(async()=>{let list=(await get("/json/list")).filter(t=>t.type==="page");const own=!!process.env.OWN,t=(!own&&list[0])||await get("/json/new?about:blank","PUT"); // OWN=1: a tab of its own, so several can run at once
const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let id=0;const wait=new Map();const errs=[];const hear=new Map();
ws.onmessage=e=>{const m=JSON.parse(e.data);if(m.method)hear.get(m.method)?.(m.params);if(m.id){const w=wait.get(m.id);wait.delete(m.id);m.error?w[1](new Error(m.error.message)):w[0](m.result)}else if(m.method==="Runtime.exceptionThrown")errs.push(m.params.exceptionDetails.exception?.description?.slice(0,400)||m.params.exceptionDetails.text);else if(m.method==="Runtime.consoleAPICalled"&&m.params.type==="error")errs.push("console: "+m.params.args.map(a=>a.value||a.description).join(" ").slice(0,300))};
const send=(method,params={})=>new Promise((r,j)=>{const i=++id;wait.set(i,[r,j]);ws.send(JSON.stringify({id:i,method,params}))});
await send("Page.enable");await send("Runtime.enable");const sleep=ms=>new Promise(r=>setTimeout(r,ms));let S={w:390,h:844,d:1};
const api={sleep,send,errs,on:(m,f)=>hear.set(m,f),
size:async(w,h,d=1,mobile=w<700)=>{S={w,h,d};await send("Emulation.setDeviceMetricsOverride",{width:w,height:h,deviceScaleFactor:d,mobile})},
goto:async u=>{await send("Page.navigate",{url:u});await sleep(1500)},
js:async x=>{const r=await send("Runtime.evaluate",{expression:x,awaitPromise:true,returnByValue:true,userGesture:true});if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value},
shot:async(f,clip)=>{const r=await send("Page.captureScreenshot",{format:"png",...(clip?{clip:{...clip,scale:clip.scale||1}}:{})});fs.writeFileSync(path.join(__dirname,"shots",f+".png"),Buffer.from(r.data,"base64"))},
tap:async(x,y)=>{for(const type of["mousePressed","mouseReleased"])await send("Input.dispatchMouseEvent",{type,x,y,button:"left",clickCount:1});},
click:async sel=>api.js(`(()=>{const q=${JSON.stringify(sel)};const b=[...document.querySelectorAll('button,[role=button]')].find(e=>(e.getAttribute('aria-label')||'').includes(q)||e.textContent.includes(q));if(!b)return 'none: '+[...document.querySelectorAll('button')].map(e=>e.getAttribute('aria-label')||e.textContent).join(' | ').slice(0,600);b.click();return 'ok'})()`)};
try{const out=await require(path.resolve(process.argv[2]))(api);if(out!==undefined)console.log(typeof out==="string"?out:JSON.stringify(out))}catch(e){console.log("ERR",e.message)}
if(errs.length)console.log("page errors:",[...new Set(errs)].slice(0,6).join("\n"));ws.close();if(own)await new Promise(r=>http.get({port:PORT,path:"/json/close/"+t.id,host:"127.0.0.1"},s=>{s.resume();s.on("end",r)}).on("error",r));process.exit(0)})();
