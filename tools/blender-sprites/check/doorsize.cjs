// How big each far gate is, in sprite pixels, on a phone, a laptop and a full screen: ROOMS=shadow_pit,shadow_pit2
module.exports=async a=>{await a.size(400,400,1,false);await a.goto('http://127.0.0.1:5288/');
return a.js(`(async()=>{const {ArenaStage}=await import('/src/engine/ArenaStage.ts');const R=await import('/src/engine/Renderer.ts');const C=await import('/src/utils/constants.ts');const out=[];
for(const r of ${JSON.stringify((process.env.ROOMS||'shadow_pit4').split(','))})for(const [W,H] of [[390,844],[880,1526],[1280,800],[1920,1080]]){const st=new ArenaStage(r);for(let i=0;i<80&&!st.prepare(W,H);i++)await new Promise(q=>setTimeout(q,60));
const {scale,offsetY}=C.fieldTransform(W,H);const k=Math.max(1,Math.round(scale));const d=st.farDoor();const px=st.pixel;const f=st.farFoot();
out.push([r,W+'x'+H,'scale '+scale.toFixed(2),'k '+k,'art px '+px,d?'door '+Math.round(d.cv.width*px/k)+' wide '+Math.round(-d.y*px/k)+' high':'no door','foot y '+f.y.toFixed(0),'sprite px above foot to screen top '+Math.round((f.y*scale+offsetY)/k)].join(' | '))}return out})()`)}
