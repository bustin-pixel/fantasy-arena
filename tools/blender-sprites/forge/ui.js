// The three Forge screens, 195 x 422 art pixels. Runs after the Black Keep kit in the page and in Node. MOCKUP ONLY.
// Every feature here is in the game's Forge today: purses, Forge All, Commission, stacks by slot with stars, counts and an E for worn.
const LOOP=8,NP=20,W0=195;
const PLAN={1:{ta:3.55,hits:[.8,1.55,2.3],end:3.05,spot:[97,121],foot:123,lines:['Good steel.','What’s next?'],bub:[119,59,116,84]},
            2:{ta:3.45,hits:[.9,1.65,2.4],end:3.25,spot:[91,146],foot:147,lines:['Strong.','Again?'],bub:[64,36,66,73]},
            3:{ta:3.5,hits:[.8,1.55,2.3],end:3.0,spot:[97,126],foot:128,lines:['MORE IRON.'],bub:[122,58,112,71]}};
const mod=(a,n)=>((a%n)+n)%n;
function img(k,sx,sy,sw,sh,dx,dy){g.drawImage(IMG[k],sx,sy,sw,sh,dx|0,dy|0,sw,sh)}
// which of his frames shows at t
function poseAt(n,t){const p=PLAN[n],a=t-p.ta;if(a>=0&&a<p.end)return String(Math.min(Math.floor(a*20+.001),Math.round(p.end*20)-1)).padStart(2,'0');
  if(t<2.1)return Math.floor(t/.3)%2?'gladup':'glad';if(t>2.55&&t<p.ta)return'look';if(a>=p.end)return a<p.end+.35?'look':Math.floor(t/.3)%2?'gladup':'glad';if(t>2.28&&t<2.42)return'blink';return'rest'}
function smith(n,t){const m=META[n],i=m.map[poseAt(n,t)],[x0,y0,w,h]=m.box,ph=Math.floor(t*10+.001)%NP,d=m.door&&m.door[i];
  if(d){const[ax,ay]=m.at[i];for(const[x,y,q]of d)img('door',ph*40+x-ax,y-ay,q,1,x0+x,y0+y)}
  img('sm'+n,i*w,0,w,h,x0,y0)}
const FLICK=[[0,0,4,4,0,1,1,0,2,2,0,0,1,3,1,0,0,4,2,0],[0,1,1,0,2,2,4,0,0,3,3,1,0,4,4,0,2,0,3,0]];   // which picture of the lantern, and of the candles, ten a second
function room(n,t){const p=PLAN[n],h=IMG['base'+n].height,ph=Math.floor(t*10+.001)%NP;img('base'+n,0,0,W0,h,0,0);
  if(n===1)META.lit.forEach(([k,x,y,w,q],i)=>{const j=FLICK[i][ph];if(j)img(k,j*w,0,w,q,x,y)});
  if(p.hits.some(q=>{const d=t-p.ta-q;return d>=-.001&&d<.099}))img('flash'+n,0,0,W0,h,0,0);
  const f=META[n].fx;if(f)img('fx'+n,ph*f[2],0,f[2],f[3],f[0],f[1])}
const ease=k=>k<=0?0:k>=1?1:k*k*(3-2*k);
const HOT=['D','F','F','E','E','f','e'];
function sparks(n,t){const p=PLAN[n],[x,y]=p.spot;p.hits.forEach((q,j)=>{const a=t-p.ta-q;if(a<0||a>.8)return;const r=rng(n*97+j*31),N=n===3?60:46,hw=n===1?11:n===2?12:15;
    if(a<.15){const f=Math.floor(a*20+.01);for(let i=0;i<10;i++){const side=i%2?1:-1,th=(.03+.85*r()*r()+(i<2?0:.08)),o=hw-1+f*6,L=[13,10,5][f]*(.45+.75*r())*(1-th*.4);for(let q=0;q<L;q++)R(x+side*Math.cos(th)*(o+q),y+1-Math.sin(th)*(o+q),q<L*.35&&f<2?2:1,1,q<L*.35?'D':q<L*.7?'F':'E')}if(f<2)for(let i=-hw-4;i<=hw+4;i++)if(Math.abs(i)>hw-2){P(x+i,y+1,'D');P(x+i,y+2,'F')}}
    for(let i=0;i<N;i++){const th=-Math.PI*(.04+.92*r()),v=(50+130*r())*(n===3?1.15:1),life=.28+.5*r(),k=a/life;if(k>=1){continue}const vx=Math.cos(th)*v,vy=Math.sin(th)*v*.92,at=b=>[Math.round(x+Math.sign(vx)*hw*(a<.25?.9:.75)+vx*b),Math.round(y+vy*b+150*b*b)];
      const c=HOT[Math.min(6,Math.floor(k*7))],[a1,b1]=at(a);for(const q of[.03,.015]){const[a2,b2]=at(Math.max(0,a-q));P(a2,b2,HOT[Math.min(6,Math.floor(k*7)+(q>.02?3:1))])}if(k<.45&&i%3===0)R(a1,b1,2,2,c);else P(a1,b1,c)}})}
// embers drifting up off a fire
function drift(t,x,y,w,h,n,seed){const r=rng(seed);for(let i=0;i<n;i++){const T=[2,2.667,4][Math.floor(r()*3)],o=r()*T,k=mod(t+o,T)/T,sx=x+r()*w,am=2+r()*4,f=1+Math.floor(r()*3);if(k<.03)continue;P(sx+Math.sin(k*f*6.28+i)*am,y-k*h*(.5+r()*.5),k<.35?'F':k<.6?'E':k<.8?'f':'e')}}
function smoke(t,x,y,seed,strong){const r=rng(seed);for(let i=0;i<5;i++){const T=4,k=mod(t+i*.8+r()*.3,T)/T,yy=y-k*44,rr=Math.round(2+k*7),xx=x+Math.sin(k*5+i)*3+k*6;EL(xx,yy,rr,Math.round(rr*.8),k<.3?'5':k<.65?'4':'3',k<.3?2:k<.65?4:8)}}
function halo(x,y,r,c,c2,t){const q=r+Math.round(Math.sin(t*6.28)*1.2);EL(x,y,q,q,c,4);EL(x,y,Math.round(q*.72),Math.round(q*.72),c,2);EL(x,y,Math.round(q*.42),Math.round(q*.42),c2,2)}
const STAR=['.kkk.','kkHkk','kHHHk','kkHkk','.kkk.'],S5=['..H..','HHHHH','.HHH.','.H.H.'];
function stars(cx,y,n){const w=n*6-1;let x=cx-(w>>1);for(let i=0;i<n;i++){for(const[dx,dy]of[[-1,0],[1,0],[0,-1],[0,1],[1,1],[-1,1]])S5.forEach((r,j)=>{for(let q=0;q<5;q++)if(r[q]==='H')P(x+q+dx,y+j+dy,'k')});S(S5,x,y);x+=6}}
// two copies leave the rack, meet on the anvil in a flash; the finished piece rises, waits, then goes home
function forging(n,t,from,to){const p=PLAN[n],[ax]=p.spot,foot=p.foot,t0=2.65,t1=p.ta-.12,it=ITEM_AT.soldiers_blade,put=(x,y)=>img('items',it*40,0,40,40,x-20,y-34);
  if(t>=t0&&t<t1){const k=(t-t0)/(t1-t0);for(const s of[-1,1]){const e=ease(Math.min(k*1.5,1)),m=ease(Math.max(0,(k-.72)/.28)),bx=ax+s*21*(1-m),x=from[0]+(bx-from[0])*e,y=from[1]+16+(foot-from[1]-16)*e-Math.sin(e*3.14)*10;put(x,y)}}
  const f=t-t1;if(f>=0&&f<.2){const s=f<.05?18:f<.1?25:f<.15?18:10,cy=foot-9;for(let i=-s;i<=s;i++){const e=1-Math.abs(i)/s,h=Math.round(s*.85*e*e*e),q=Math.round(s*.4*e*e);R(ax+i,cy-h,1,h*2+1,h<2?'E':'F');if(q>0)R(ax+i,cy-Math.min(q,h),1,Math.min(q,h)*2+1,'D')}}
  const r0=p.ta+p.hits[2]+.34,a=t-r0;if(a>=0){const up=ease(a/.45),home=7.55;let x=ax,y=foot+3-up*9;
    if(t>home){const e=ease((t-home)/.43);x+=(to[0]-x)*e;y+=(to[1]+16-y)*e-Math.sin(e*3.14)*8}
    else{if(a<.12)halo(x,y-14,20,'F','D',t);y+=Math.round(Math.sin(t*3.9)*.8);img('glow',Math.floor(t*4)%2*40,0,40,40,x-20,y-34);
      if(a>.2){const r=rng(5);for(let i=0;i<7;i++){const k=mod(t*1.25+r(),1),th=r()*6.28;if(k<.5)(k>.15&&k<.35?[[0,0],[1,0],[-1,0],[0,1],[0,-1]]:[[0,0]]).forEach(([p,q])=>P(x+Math.cos(th)*17+p,y-14+Math.sin(th)*15+q,p||q?'F':'D'))}}}
    put(x,y);if(t<home&&a>.2)stars(x,foot+5,2)}}
function bubble(b,lines){const[x,y,tx,ty]=b,w=Math.max(...lines.map(l=>tw(l)))+10,h=lines.length*10+5,left=tx<x;
  if(ty>y&&ty<y+h){const L=left?x-tx:tx-x-w;for(let i=-1;i<=L;i++){const hw=Math.round((1-i/L)*4);R(left?x-1-i:x+w+i,ty-hw-1,1,hw*2+3,'k')}}
  else for(let i=0;i<=Math.abs(ty-y-h);i++){const k=i/Math.abs(ty-y-h),q=Math.round(x+8+(tx-x-8)*k),hw=Math.round((1-k)*4);R(q-1,y+h-1+i,hw+3,1,'k')}
  R(x+1,y,w-2,h,'k');R(x,y+1,w,h-2,'k');R(x+1,y+1,w-2,h-2,'C');R(x+1,y+1,w-2,1,'D');R(x+1,y+h-2,w-2,1,'B');
  if(ty>y&&ty<y+h){const L=left?x-tx:tx-x-w;for(let i=-1;i<L-1;i++){const hw=Math.round((1-i/L)*4);R(left?x-1-i:x+w+i,ty-hw,1,hw*2+1,'C')}}
  else for(let i=0;i<=Math.abs(ty-y-h)-2;i++){const k=i/Math.abs(ty-y-h),q=Math.round(x+8+(tx-x-8)*k),hw=Math.round((1-k)*4);R(q,y+h-2+i,hw+1,1,'C')}
  lines.forEach((l,i)=>T(l,x+5,y+4+i*10,'k'))}
const talking=t=>t>.15&&t<2.15;
function topbar(){btn(3,3,tw('← HOME',true)+10,14,'← HOME','sec');goldPill(195-4-tw('12,480')-13,4,'12,480');gemPill(195-4-tw('12,480')-13-9-tw('86')-11,4,'86')}
// a two-line forged button: what it does, what it costs
function big(x,y,w,label,cost,kind,icon){btn(x,y,w,25,'',kind);const lw=tw(label,true)+(icon?12:0);let lx=x+((w-lw)>>1);if(icon){S(IC[icon],lx,y+3);lx+=12}T(label,lx,y+5,kind==='pri'?'F':'D',{b:true,sh:kind==='pri'?'o':'k'});price(x+(w>>1),y+15,cost,'gold','H','c')}
const small=(id,x,y)=>img('small',ITEM_AT[id]*40,0,40,40,x-20,y-34);
function tagE(x,y){R(x,y,8,10,'k');R(x+1,y+1,6,8,'J');R(x+1,y+1,6,1,'l');T('E',x+2,y+2,'D')}
function count(x,y,n){if(n>1)T('×'+n,x,y,'D',{al:'r',ol:'k'})}
function pop(cx,cy,w,h,t){if(t>.45&&t<7.96)return;const k=t>7.9?0:t/.45;const c=k<.3?'D':k<.6?'F':'E',o=Math.round(k*4);R(cx-(w>>1)-o,cy-(h>>1)-o,w+o*2,1,c);R(cx-(w>>1)-o,cy+(h>>1)+o,w+o*2,1,c);R(cx-(w>>1)-o,cy-(h>>1)-o,1,h+o*2,c);R(cx+(w>>1)+o,cy-(h>>1)-o,1,h+o*2+1,c)}
const picked=t=>t>2.2&&t<3.4;
const SLOTS=[['WEAPONS','weapon'],['ARMOR','armor'],['TRINKETS','trinket']];

// ------------------------------------------------------------- 1  the smithy
const C1=(i,y)=>[4+i*37.6|0,y];
function forge1(t){t=mod(t,LOOP);uiBack(0,177,195,246,11);room(1,t);drift(t,24,112,30,46,7,5);smith(1,t);
  R(0,177,195,1,'K');plate(0,178,195,5,{wear:0,hi2:0});nails(5,180,188,12);topbar();
  big(4,187,101,'FORGE ALL ×'+FA.n,FA.gold,'pri','anvil');big(108,187,83,'COMMISSION','500','sec');
  const ys=[[217,227],[310,320],[361,371]];let from,to;
  SLOTS.forEach(([name,k],s)=>{T(name,5,ys[s][0],'H',{b:true,sh:'k'});const x=5+tw(name,true)+5;R(x,ys[s][0]+3,190-x,1,'3');R(x,ys[s][0]+4,190-x,1,'k');
    INV[k].forEach((it,i)=>{const row=Math.floor(i/5);if(s===1&&row>0)return;if(s===2&&row>0)return;const[x,y]=C1(i%5,ys[s][1]+row*41),cx=x+18;frame(x,y,36,39,it.q,{floor:0});clip(x+3,y+3,30,33,()=>small(it.id,cx,y+30));stars(cx,y+32,it.s);count(x+34,y+3,it.n);if(it.e)tagE(x+2,y+2);
      if(k==='weapon'&&i===0){from=[cx,y+20];if(picked(t))for(const o of[1,2]){R(x-o,y-o,36+o*2,1,'F');R(x-o,y+38+o,36+o*2,1,'F');R(x-o,y-o,1,39+o*2,'F');R(x+35+o,y-o,1,39+o*2,'F')}}if(k==='weapon'&&i===1){to=[cx,y+20];pop(cx,y+19,36,39,t)}})});
  forging(1,t,from,to);sparks(1,t);if(talking(t))bubble(PLAN[1].bub,PLAN[1].lines)}

// ------------------------------------------------------------ 2  the foundry
const ROW2=[230,292,354];
function forge2(t){t=mod(t,LOOP);room(2,t);drift(t,100,150,40,80,9,3);drift(t,176,300,18,90,8,9);
  {const r=rng(8);for(let i=0;i<9;i++){const T=.5,k=mod(t+r()*T,T)/T,a=-3.14*(.15+.7*r()),v=16+20*r();P(116+Math.cos(a)*v*k*T*2,160+Math.sin(a)*v*k*T*2+60*k*k*.5,k<.5?'F':'E')}}
  smith(2,t);topbar();
  plate(2,202,176,27,{wear:1,f:'2',hi:'4',lo:'1',hi2:0});big(4,203,92,'FORGE ALL ×'+FA.n,FA.gold,'pri');big(99,203,77,'COMMISSION','500','sec');
  let from,to;
  SLOTS.forEach(([name,k],s)=>{const y0=ROW2[s];T(name,5,y0+2,'F',{b:true,ol:'K'});const more=INV[k].length>5;if(more){T('1-5 of '+INV[k].length,164,y0+2,'C',{al:'r',ol:'K'});T('>',172,y0+2,'F',{b:true,al:'c',ol:'K'})}
    INV[k].slice(0,5).forEach((it,i)=>{const x=3+i*35,y=y0+11,cx=x+17,q=RAR[it.q];
      // an iron mould with the glow of the metal under it
      R(x,y,34,36,'k');R(x+1,y+1,32,34,'3');R(x+1,y+1,32,1,'5');R(x+1,y+1,1,34,'4');R(x+32,y+1,1,34,'2');R(x+3,y+3,28,30,'k');R(x+4,y+4,26,28,'K');
      const gl=Math.floor(mod(t*5+i*3+s*5,4));D(x+4,y+24,26,8,'e',4);D(x+4,y+28,26,4,'e',2);D(x+4,y+30+(gl===2?-1:0),26,2+(gl===2?1:0),'f',2);
      R(x+3,y+3,28,1,q.d);R(x+3,y+3,1,30,q.d);R(x+30,y+3,1,30,q.c);R(x+3,y+32,28,1,q.c);
      if(it.q!=='rare')for(const[a,b]of[[x+3,y+3],[x+29,y+3],[x+3,y+31],[x+29,y+31]]){R(a-1,b-1,4,4,'k');R(a,b,2,2,q.c)}
      small(it.id,cx,y+29);stars(cx,y+30,it.s);count(x+33,y+2,it.n);if(it.e)tagE(x+1,y+1);
      if(k==='weapon'&&i===0){from=[cx,y+18];if(picked(t))for(const o of[0,1]){R(x-o,y-o,34+o*2,1,'F');R(x-o,y+35+o,34+o*2,1,'F');R(x-o,y-o,1,36+o*2,'F');R(x+33+o,y-o,1,36+o*2,'F')}}if(k==='weapon'&&i===1){to=[cx,y+18];pop(cx,y+18,34,36,t)}})});
  forging(2,t,from,to);sparks(2,t);if(talking(t))bubble(PLAN[2].bub,PLAN[2].lines)}

// ------------------------------------------------------------ 3  the furnace
const LOCK=[[2,64],[66,129],[131,193]],SHELF=[264,313,362,411];
function forge3(t){t=mod(t,LOOP);room(3,t);smoke(t,66,36,4);smoke(t,130,36,9);smith(3,t);drift(t,78,140,40,54,8,6);
  {const a=PLAN[3].hits.map(q=>t-PLAN[3].ta-q).find(a=>a>=0&&a<.4);if(a!==undefined)for(const x of[66,131])for(let i=0;i<7;i++){const r=rng(i*7+x);P(x-5+r()*10,36-a*70*(.4+r()),a<.15?'F':a<.28?'E':'f')}}
  topbar();big(4,177,101,'FORGE ALL ×'+FA.n,FA.gold,'pri','anvil');big(108,177,83,'COMMISSION','500','sec');
  let from,to;
  SLOTS.forEach(([name,k],s)=>{const[a,b]=LOCK[s],mx=(a+b)>>1;T(name,mx,209,'H',{b:true,al:'c',ol:'k'});
    INV[k].slice(0,8).forEach((it,i)=>{const cx=a+17+(i%2)*29,f=SHELF[i>>1],q=RAR[it.q];
      R(cx-9,f-3,19,3,q.d);R(cx-9,f-3,19,1,q.c);D(cx-13,f-26,27,20,q.d,16);small(it.id,cx,f-4);
      R(cx-12,f,25,7,'k');R(cx-11,f+1,23,5,q.d);R(cx-11,f+1,23,1,q.c);stars(cx,f+2,it.s);count(cx+14,f-31,it.n);if(it.e)tagE(cx-14,f-32);
      if(k==='weapon'&&i===0){from=[cx,f-16];if(picked(t)){R(cx-14,f-33,29,1,'F');R(cx-14,f+7,29,1,'F');R(cx-14,f-33,1,41,'F');R(cx+14,f-33,1,41,'F')}}if(k==='weapon'&&i===1){to=[cx,f-16];pop(cx,f-13,29,40,t)}})});
  forging(3,t,from,to);sparks(3,t);if(talking(t))bubble(PLAN[3].bub,PLAN[3].lines)}
const SHOPS=[[1,'The Smithy',forge1],[2,'The Foundry',forge2],[3,'The Furnace',forge3]];
