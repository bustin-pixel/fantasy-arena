// The three shop screens, 195 x 422 art pixels. Runs after the Black Keep kit (T, TT, R, S, plate, btn...) in the page and in Node.
// MOCKUP ONLY. Every feature here is in the game's shop today: purses, 4 daily goods, one 200-gold re-roll, 6 closed packs.
const GOODS=[["Soldier's Blade",'rare',250,0,'WEAPON'],['Bulwark Shield','rare',250,2,'ARMOR'],['Ember Charm','epic',750,3,'TRINKET'],['Hexblade','epic',750,1,'WEAPON']];
const PACKS=[['Fistful of Shards','40',4,'gem'],['Pouch of Shards','110',5,'gem'],['Casket of Shards','260',6,'gem'],['Coin Purse','1,200',7],['Coin Chest','3,200',8],["Dragon's Hoard",'8,000',9]];
const LOOP=8;
function img(k,sx,sy,sw,sh,dx,dy){g.drawImage(IMG[k],sx,sy,sw,sh,dx|0,dy|0,sw,sh)}
// a 40 px goods cell, its foot (cell row 34) at y, centred on x
function good(i,x,y){img('goods',i*40,0,40,40,x-20,y-34)}
// what he is doing: 0 rest 1 breath 2 blink 3 ear 4,5 tap 6,7 pleased
function mood(t){t=((t%LOOP)+LOOP)%LOOP;if(t<1.7)return Math.floor(t/.28)%2?7:6;if((t>3.1&&t<3.24)||(t>4.62&&t<4.76))return 2;
  if((t>4.0&&t<4.16)||(t>4.3&&t<4.42))return 3;if(t>4.9&&t<6.1)return[4,0,5,0][Math.floor((t-4.9)/.11)%4];return Math.floor(t/.95)%2}
const talking=t=>{t=((t%LOOP)+LOOP)%LOOP;return t<2.6};
const FLIP=6.2,FLIPN=36; // when he flips his coin, and for how many twentieths of a second
function scene(n,t,box){const h=IMG['room'+n].height;img('room'+n,0,0,195,h,0,0);const[x0,y0,x1,y1]=box,q=Math.floor((((t%LOOP)+LOOP)%LOOP-FLIP)*20);
  if(n===1&&q>=0&&q<FLIPN)img('flip',q*(x1-x0),0,x1-x0,y1-y0,x0,y0);else img('gob'+n,mood(t)*(x1-x0),0,x1-x0,y1-y0,x0,y0);
  const p=Math.floor(t*7)%4;if(p)img('fl'+n,0,(p-1)*h,195,h,0,0)}
function glint(x,y,t,at,c){const q=((t-at)%LOOP+LOOP)%LOOP;if(q>.5)return;const k=q<.12||q>.38?0:q<.2||q>.3?1:2;P(x,y,c||'D');for(let i=1;i<=k;i++){P(x-i,y,i<k?'D':'F');P(x+i,y,i<k?'D':'F');P(x,y-i,i<k?'D':'F');P(x,y+i,i<k?'D':'F')}}
function bubble(x,y,lines,tx,ty){const w=Math.max(...lines.map(l=>tw(l)))+10,h=lines.length*10+5;
  if(ty>y&&ty<y+h){const L=tx-(x+w);for(let i=-1;i<=L;i++){const hw=Math.round((1-i/L)*4);R(x+w+i,ty-hw-1,1,hw*2+3,'k')}}
  // tail first, then the box over its root
  const side=ty>y&&ty<y+h,n=side?0:Math.abs(ty-(ty>y?y+h:y)),bx=Math.max(x+6,Math.min(x+w-12,tx+(tx<x?8:0)));
  if(!side)for(let i=0;i<=n;i++){const k=i/n,yy=ty>y?y+h-1+i:y-i,cx=Math.round(bx+(tx-bx)*k),hw=Math.round((1-k)*4);R(cx-1,yy,hw+3,1,'k')}
  R(x+1,y,w-2,h,'k');R(x,y+1,w,h-2,'k');R(x+1,y+1,w-2,h-2,'C');R(x+1,y+1,w-2,1,'D');R(x+1,y+h-2,w-2,1,'B');
  for(let i=0;i<=n-2;i++){const k=i/n,yy=ty>y?y+h-1+i:y-i,cx=Math.round(bx+(tx-bx)*k),hw=Math.round((1-k)*4);R(cx,yy,hw+1,1,i?'C':'C')}
  if(side){const L=tx-(x+w);for(let i=-1;i<L-1;i++){const hw=Math.round((1-i/L)*4);R(x+w+i,ty-hw,1,hw*2+1,'C')}}
  lines.forEach((l,i)=>T(l,x+5,y+4+i*10,'k'))}
function reroll(x,y){x-=5;btn(x,y,80,16,'','sec');T('REROLL',x+5,y+4,'D',{b:true,sh:'k'});const p=x+76-tw('200');T('200',p,y+4,'H',{sh:'k'});S(IC.gold,p-11,y+3)}
// thin pixel ring
function ring(cx,cy,rx,ry,c){for(let y=-ry;y<=ry;y++){const hw=n=>Math.round(rx*Math.sqrt(Math.max(0,1-(n*n)/((ry+.5)*(ry+.5))))),a=hw(y),b=Math.abs(y)===ry?0:Math.min(a-1,hw(Math.abs(y)+1));R(cx-a,cy+y,a-b+(b?0:1),1,c);R(cx+b,cy+y,a-b+1,1,c)}}
function topbar(){btn(3,3,tw('← HOME',true)+10,14,'← HOME','sec');goldPill(195-4-tw('12,480')-13,4,'12,480');gemPill(195-4-tw('12,480')-13-9-tw('86')-11,4,'86')}
function sign(cx,y,w,s,drop){const x=cx-(w>>1),h=15;chainV(x+9,y-drop,drop);chainV(x+w-11,y-drop,drop);
  R(x+2,y+h,w-2,2,'K');R(x,y,w,h,'k');R(x+1,y+1,w-2,h-2,'y');R(x+1,y+1,w-2,1,'z');R(x+1,y+h-2,w-2,1,'x');R(x+1,y+7,w-2,1,'x');
  const r=rng(w*13+y);for(let i=0;i<w/4;i++)R(x+6+Math.floor(r()*(w-16)),y+2+Math.floor(r()*(h-4)),2+Math.floor(r()*5),1,r()<.5?'x':'z');
  for(const q of[x+1,x+w-5]){R(q,y+1,4,h-2,'b');R(q,y+1,1,h-2,'d');P(q+2,y+3,'6');P(q+2,y+h-4,'6')}
  T(s,cx,y+4,'F',{b:true,al:'c',ol:'w'})}
function closed(x,y){const w=tw('COMING SOON',true)+17;R(x-w,y,w,11,'k');R(x-w+1,y+1,w-2,9,'a');R(x-w+1,y+1,w-2,1,'c');S(IC.lock,x-w+2,y+1);T('COMING SOON',x-3,y+2,'C',{b:true,al:'r',sh:'K'});return w}
function centre(lines,cx,y,c,o){lines.forEach((l,i)=>T(l,cx,y+i*9,c,Object.assign({al:'c'},o)))}
const amount=(cx,y,p)=>price(cx,y,p[1],p[3]||'gold',p[3]?'t':'H','c');
const split=n=>{const w=n.split(' ');return w.length===3?[w[0]+' '+w[1],w[2]]:w.length===2?w:[n]};

// ------------------------------------------------------------- 1  the counter
function shop1(t){uiBack(0,170,195,252,11);scene(1,t,[40,48,156,142]);
  glint(17,120,t,2.2);glint(33,116,t,5.4);glint(98,59+62,t,3.9);
  R(0,168,195,1,'K');plate(0,169,195,5,{wear:0,hi2:0});nails(5,171,188,12);
  topbar();
  if(talking(t))bubble(110,44,['Fresh stock!','Barely cursed.'],119,82);
  T("TODAY'S SHELF",5,180,'H',{b:true,sh:'k'});reroll(116,178);
  T('Re-rolls the whole shelf.',5,194,'B',{sh:'k'});T('New stock at midnight.',5,203,'B',{sh:'k'});
  GOODS.forEach((it,i)=>{const x=3+(i%2)*95,y=214+(i>>1)*46,q=RAR[it[1]];plate(x,y,94,44,{wear:0,f:'a',hi:'c',lo:'K',hi2:0});
    frame(x+3,y+3,40,38,it[1],{floor:0});clip(x+5,y+5,36,34,()=>good(it[3],x+23,y+39-(it[3]===2?1:3)));
    wrap(it[0],47).forEach((l,j)=>T(l,x+46,y+5+j*9,'D',{sh:'K'}));T(q.name,x+46,y+24,q.c,{sh:'K'});price(x+46,y+33,it[2],'gold','H')});
  T('PREMIUM VAULT',5,310,'H',{b:true,sh:'k'});closed(191,308);
  T('For real coin. The mint isn’t open yet.',5,321,'B',{sh:'k'});
  PACKS.forEach((p,i)=>{const x=3+(i%3)*63.5|0,y=331+Math.floor(i/3)*45;plate(x,y,62,44,{wear:0,f:'1',hi:'3',lo:'K',hi2:0});R(x+2,y+2,58,23,'k');good(p[2]+10,x+17,y+([7,9].includes(p[2])?21:23));
    R(x+2,y+25,58,1,'3');T(p[1],x+58,y+9,p[3]?'t':'H',{al:'r',sh:'k'});centre(split(p[0]),x+31,y+27,'C',{sh:'K'})})}

// ---------------------------------------------------------- 2  the night cart
function shop2(t){for(const[y,h,c]of[[0,6,'K'],[6,4,'k'],[10,6,'m']])R(0,y,195,h,c);
  scene(2,t,[40,58,156,158]);
  sign(97,27,132,"GRUBBINS' PAWN-DEN",11);topbar();glint(36,137,t,2.6);glint(48,143,t,5.0);glint(47,117,t,6.4);
  if(talking(t))bubble(4,69,['Fresh','stock!','Barely','cursed.'],60,103);
  T("TODAY'S SHELF",6,155,'F',{b:true,ol:'w'});T('New stock at midnight.',6,165,'D',{ol:'w'});reroll(118,156);
  GOODS.forEach((it,i)=>{const x=4+(i%2)*95.5|0,y=177+(i>>1)*54,q=RAR[it[1]];
    good(it[3],x+20,y+46);
    // a scrap of paper nailed up beside it
    const px=x+39,py=y+5,h=41;R(px,py,51,h,'k');R(px+1,py+1,49,h-2,'C');R(px+1,py+1,49,1,'D');R(px+1,py+h-2,49,1,'B');P(px+1,py+h-2,'k');P(px+49,py+1,'k');P(px+48,py+h-2,'k');R(px+24,py-1,3,3,'k');P(px+25,py,'6');
    wrap(it[0],44).forEach((l,j)=>T(l,px+26,py+4+j*9,'k',{al:'c'}));T(q.name,px+26,py+22,q.d,{al:'c',b:true});R(px+4,py+30,43,1,'B');S(IC.gold,px+10,py+31);T(String(it[2]),px+22,py+32,'w',{b:true})});
  T('PREMIUM VAULT',6,289,'F',{b:true,ol:'w'});closed(192,287);T('For real coin. The mint isn’t open yet.',97,300,'D',{al:'c',ol:'w'});
  PACKS.forEach((p,i)=>{const x=(3+(i%3)*63.4)|0,y=310+Math.floor(i/3)*49;good(p[2]+10,x+18,y+26);T(p[1],x+56,y+11,p[3]?'t':'H',{al:'r',ol:'K'});
    R(x+3,y+26,55,18,'k');R(x+4,y+27,53,16,'x');R(x+4,y+27,53,1,'y');centre(split(p[0]),x+31,y+27,'C',{sh:'w'})});}

// ------------------------------------------------------------- 3  the hoard
function shop3(t){scene(3,t,[40,28,156,190]);
  const flo=k=>Math.round(Math.sin(t*1.6+k*1.7)*1.2);
  const at=[[28,117],[167,117],[31,209],[163,209]];
  glint(76,150,t,1.2);glint(120,168,t,2.9);glint(66,190,t,4.4);glint(108,185,t,5.7);glint(90,206,t,6.6);glint(140,226,t,3.5);glint(97,231,t,.4);
  GOODS.forEach((it,i)=>{const[x,y]=at[i],q=RAR[it[1]];
    // a ring of its rarity on the stone, and motes of it rising
    ring(x,y,15,3,q.d);ring(x,y-1,15,3,q.c);
    good(it[3],x,y-3+flo(i));
    for(let m=0;m<4;m++){const k=((t*.45+m*.25+i*.13)%1);P(x-13+((m*17+i*5)%27),y-2-Math.round(k*30),k<.7?q.c:q.d)}
    // its plaque hangs on the shaft
    const w=50,px=Math.max(2,Math.min(143,x-25)),py=y+15,L=wrap(it[0],47),h=32,ly=L.length<2?5:0;plate(px,py,w,h,{wear:0,f:'a',hi:q.c,lo:q.d,hi2:0});L.forEach((l,j)=>T(l,px+25,py+3+ly+j*9,'D',{al:'c',sh:'K'}));price(px+25,py+h-10,it[2],'gold','H','c')});
  sign(97,23,132,"GRUBBINS' PAWN-DEN",9);{const w=88;R(97-44,42,w,12,'k');R(97-43,43,w-2,10,'w');R(97-43,43,w-2,1,'x');chainV(60,40,3);chainV(133,40,3);T("TODAY'S SHELF",97,45,'H',{b:true,al:'c',sh:'k'})}topbar();
  if(talking(t))bubble(113,58,['Fresh stock!','Barely cursed.'],117,108);
  T('New stock at',5,263,'C',{ol:'K'});T('midnight.',5,272,'C',{ol:'K'});reroll(118,263);
  T('PREMIUM VAULT',5,285,'H',{b:true,ol:'K'});closed(191,283);
  PACKS.forEach((p,i)=>{const x=[4,67,131][i%3],w=[59,61,60][i%3],y=296+Math.floor(i/3)*55,cx=x+(w>>1);good(p[2]+10,x+17,y+([7,9].includes(p[2])?26:27));T(p[1],x+w-3,y+13,p[3]?'t':'H',{al:'r',ol:'K'});
    centre(split(p[0]),cx,y+31,'C',{ol:'K'})});
  T('For real coin. The mint isn’t open yet.',97,409,'C',{al:'c',ol:'K'})}
const SHOPS=[[1,'The Counter',shop1],[2,'The Night Cart',shop2],[3,'The Hoard',shop3]];
