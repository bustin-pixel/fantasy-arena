// node mock.cjs phone|wide|check : the arenas with real units standing on them, where the game would put them -> out/_mock_*.png
const fs=require("fs"),path=require("path"),K=require("../chests/sheet.cjs"),{enc,blank}=require("../grubbins/png.cjs"),D=path.join(__dirname,"out"),SP=path.join(__dirname,"../../../public/sprites/pixel"),MAN=require(path.join(SP,"manifest.json"));
const FONT=(()=>{const s=fs.readFileSync(path.join(__dirname,"../keep/ui.gen.js"),"utf8"),a=s.indexOf("const FONT_SRC=`")+16,F={};for(const l of s.slice(a,s.indexOf("`",a)).split("\n"))if(l.length>2)F[l[0]]=l.slice(2).split(" ");return F})();
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const dot=(o,x,y,c,a=1)=>{x|=0;y|=0;if(x<0||y<0||x>=o.w||y>=o.h)return;const i=(y*o.w+x)*4;for(let k=0;k<3;k++)o.data[i+k]=Math.round(o.data[i+k]*(1-a)+c[k]*a);o.data[i+3]=255};
const rect=(o,x,y,w,h,c,a)=>{for(let j=0;j<h;j++)for(let i=0;i<w;i++)dot(o,x+i,y+j,c,a)};
const text=(o,s,x,y,c,k=2)=>{for(const ch of s){const g=FONT[ch]||FONT["?"];if(ch===" "){x+=4*k;continue}g.forEach((r,j)=>[...r].forEach((q,i)=>{if(q==="X")rect(o,x+i*k,y+j*k,k,k,c)}));x+=(g[0].length+1)*k}return x};
const width=(s,k=2)=>[...s].reduce((a,ch)=>a+(ch===" "?4:(FONT[ch]||FONT["?"])[0].length+1)*k,-k);
const over=(o,q,dx,dy)=>{for(let y=0;y<q.h;y++)for(let x=0;x<q.w;x++){const i=(y*q.w+x)*4,a=q.data[i+3]/255;if(a)dot(o,dx+x,dy+y,[q.data[i],q.data[i+1],q.data[i+2]],a)}};
const cache={},load=f=>cache[f]??=K.decode(f);
function unit(o,id,anim,dir,fr,cx,fy,team,hp){
  const m=MAN[id],s=m[anim];let file,n=1;if(anim==="still")file=s[dir];else{const e=s[dir];file=e.file;n=e.frames}
  const q=load(path.join(SP,file)),c=m.cell,cut=blank(c,c);for(let y=0;y<c;y++)q.data.copy(cut.data,y*c*4,(y*q.w+(fr%n)*c)*4,(y*q.w+(fr%n+1)*c)*4);
  const big=c>100,rx=big?26:14.6,ry=big?9:4.9;for(let y=-10;y<=10;y++)for(let x=-28;x<=28;x++){const d=Math.hypot(x/rx,y/ry);if(d<1)dot(o,cx+x,fy+y,[4,4,8],d<.7?.5:.34)}
  over(o,cut,Math.round(cx-m.anchor[0]),Math.round(fy-m.anchor[1]));
  let top=c;for(let y=0;y<c&&top===c;y++)for(let x=0;x<c;x++)if(cut.data[(y*c+x)*4+3]>40){top=y;break}
  const w=28,bx=Math.round(cx-w/2),by=Math.round(fy-Math.max(58,Math.min(m.anchor[1]-top+7,big?130:62)));rect(o,bx-1,by-1,w+2,5,[0,0,0],.75);rect(o,bx,by,Math.round(w*hp),3,hex(team?"#4ade80":"#f87171"))
}
// who stands where: [id, animation, facing, frame, world x, world y, mine?, health]
const cast=(a,b,c,d)=>[[a,"attack","s",2,196,250,0,.7],[b,"idle","s",0,350,150,0,1],[c,"attack","n",2,206,352,1,.55],[d,"idle","n",0,118,560,1,.9]];
const ARENAS=[["depths","The Depths",cast("zombie_shambler","bloater","knight","arcane_mage")],["bonefields","The Bonefields",cast("skeleton","necromancer","holy_knight","healer")],["wilds","The Hunting Grounds",cast("wolf","summoner_bear","warrior","ranger")],["overgrowth","The Overgrowth",cast("boar","summoner","berserker","hunter")],["sealed_vault","The Sealed Vault",cast("aegis_knight","archmage","rogue","engineer")],["deep_forge","The Deep Forge",cast("ogre","fire_mage","aegis_knight","archer")],
["eclipse_spire","The Eclipse Spire",cast("assassin","seraph","knight","electric_mage")],["fallen_cathedral","The Fallen Cathedral",cast("holy_knight","priest","slime_knight","warlock")],["shadow_pit","The Shadow Pit",cast("outlaw","trickster","warrior","mystic_archer")],["grassField","Greenfield",cast("orc","archer","knight","mage"),"greenfield"],["colosseum","Sunfall Colosseum",cast("berserker","holy_knight","aegis_knight","fire_mage")],["glade","Elderwood Glade",cast("wolf","ranger","rogue","summoner")],
["sanctum","The Arcane Sanctum",cast("knight","archmage","warrior","ice_mage")],["emberdeep","The Emberdeep Forge",cast("ogre","warlock","holy_knight","mage")],["frostveil","Frostveil Citadel",cast("warrior","ice_mage","berserker","priest")],["mire","The Witchlight Mire",cast("skeleton","necromancer","knight","hunter")],["fey_court","The Feywild Court",cast("trickster","seraph","orc","healer")],["crystal_hollow","The Crystal Hollow",cast("void_imp","electric_mage","slime_knight","engineer")]];
function battle(a,W,H){
  const f=a[3]||a[0],q=K.decode(path.join(D,f+(W===390?"":`_${W}x${H}`)+".png")),o=blank(W,H);q.data.copy(o.data);const s=Math.min(W/480,H/720),ox=(W-480*s)/2,oy=(H-720*s)/2,X=x=>ox+x*s,Yy=y=>oy+y*s,x0=Math.round(X(0)),x1=Math.round(X(480))-1;
  const dash=(y,c,on,off,al)=>{for(let x=x0+3;x<x1-3;x++)if((x-x0-3)%(on+off)<on)dot(o,x,y,hex(c),al)};dash(Math.round(Yy(288)),"#a83a38",3,4,.75);dash(Math.round(Yy(432)),"#4a78a8",3,4,.75);
  for(const u of [...a[2]].sort((p,r)=>p[5]-r[5]))unit(o,u[0],u[1],u[2],u[3],X(u[4]),Yy(u[5]+26),u[6],u[7]);return o
}
const sheet=(list,W,H,cols,as)=>{const g=10,hd=26,rows=Math.ceil(list.length/cols),o=blank(cols*(W+g)+g,rows*(H+hd+g)+g);rect(o,0,0,o.w,o.h,[11,9,13]);list.forEach((a,i)=>{const x=g+(i%cols)*(W+g),y=g+(i/cols|0)*(H+hd+g);text(o,a[1],x+((W-width(a[1]))>>1),y+4,hex("#d8c9a0"));const b=battle(a,W,H);for(let r=0;r<H;r++)b.data.copy(o.data,((y+hd+r)*o.w+x)*4,r*W*4,(r+1)*W*4)});fs.writeFileSync(path.join(D,as+".png"),enc(o));console.log(as,o.w+"x"+o.h)};
const mode=process.argv[2]||"phone";
if(mode==="phone")for(let i=0;i<3;i++)sheet(ARENAS.slice(i*6,i*6+6),390,668,3,"_mock_phone"+(i+1));
if(mode==="wide")for(let i=0;i<3;i++)sheet(ARENAS.slice(i*6,i*6+6),1280,544,2,"_mock_wide"+(i+1));
if(mode==="one"){const a=ARENAS.find(q=>(q[3]||q[0])===process.argv[3]),[w,h]=(process.argv[4]||"390x668").split("x").map(Number);sheet([a],w,h,1,"_mock_"+process.argv[3]+"_"+w)}
if(mode==="size"){const [w,h]=process.argv[3].split("x").map(Number);for(let i=0;i<3;i++)sheet(ARENAS.slice(i*6,i*6+6),w,h,3,"_mock_size"+(i+1))}
