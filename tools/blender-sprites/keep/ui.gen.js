// written by ui.cjs
// 1. palette + pixel primitives (integer fillRect only: nothing is ever anti-aliased)
// ============================================================================
const C={K:'#08080c',k:'#111118',1:'#1c1c25',2:'#2a2a35',3:'#3d3e4a',4:'#565865',5:'#767a86',6:'#a0a5ae',
  a:'#1a2230',b:'#2b3648',c:'#435066',d:'#6a7a92',
  w:'#20150f',x:'#382417',y:'#543822',z:'#7a5632',R:'#8f4b26',
  o:'#330d12',p:'#5a151b',q:'#872126',Q:'#b5392f',
  m:'#1a2946',M:'#2c426b',
  h:'#7a5e22',G:'#b8913a',H:'#e6c868',
  B:'#8a826f',C:'#c6bca1',D:'#efe8d2',
  e:'#7c2410',f:'#cc4a1a',E:'#f39128',F:'#ffd978',
  U:'#27507a',u:'#4f8cc4',V:'#4a2f78',v:'#9164cc',
  j:'#1b2a1c',L:'#2e4424',J:'#46622c',l:'#7fae45',t:'#63cfc8'};
const PAL_ORDER='Kk123456abcdwxyzRopqQmMhGHBCDefEFUuVvjLJlt';
let g=null, TIME=0;
function R(x,y,w,h,c){if(w<=0||h<=0)return;g.fillStyle=C[c];g.fillRect(x|0,y|0,w|0,h|0)}
function P(x,y,c){g.fillStyle=C[c];g.fillRect(x|0,y|0,1,1)}
// ordered dither test: p=2 half, 3 three-quarters, 4 quarter, 8 eighth, 1 solid
function dz(i,j,p){switch(p){case 1:return true;case 2:return((i+j)&1)===0;case 3:return!((i&1)&&(j&1));
  case 4:return(j&1)===0&&((i+(j&2?1:0))&1)===0;case 8:return((i&3)===0&&(j&3)===0)||((i&3)===2&&(j&3)===2);
  case 16:return(i&3)===0&&(j&3)===0;default:return true}}
function D(x,y,w,h,c,p){x|=0;y|=0;w|=0;h|=0;g.fillStyle=C[c];for(let j=y;j<y+h;j++)for(let i=x;i<x+w;i++)if(dz(i,j,p||2))g.fillRect(i,j,1,1)}
// filled pixel ellipse (optionally dithered)
function EL(cx,cy,rx,ry,c,p){cx|=0;cy|=0;g.fillStyle=C[c];for(let dy=-ry;dy<=ry;dy++){const hw=Math.floor(rx*Math.sqrt(Math.max(0,1-(dy*dy)/(ry*ry+.01)))+.5);
  if(!p||p===1)g.fillRect(cx-hw,cy+dy,hw*2+1,1);else for(let i=cx-hw;i<=cx+hw;i++)if(dz(i,cy+dy,p))g.fillRect(i,cy+dy,1,1)}}
function clip(x,y,w,h,fn){g.save();g.beginPath();g.rect(x|0,y|0,w|0,h|0);g.clip();fn();g.restore()}
function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}}
// stepped glow: rings of ember (or any ramp) laid down as dither, never blurred
function glow(cx,cy,r,cols,flat){const ry=n=>Math.max(1,Math.round(n*(flat||1)));
  EL(cx,cy,Math.round(r*.8),ry(r*.8),cols[0],4);EL(cx,cy,Math.round(r*.6),ry(r*.6),cols[0],2);
  if(cols[1]){EL(cx,cy,Math.round(r*.5),ry(r*.5),cols[1],4);EL(cx,cy,Math.round(r*.3),ry(r*.3),cols[1],2)}
  if(cols[2])EL(cx,cy,Math.round(r*.16),ry(r*.16),cols[2],2)}
// string-art: rows of palette keys, '.' is empty
function S(art,x,y,flip){for(let j=0;j<art.length;j++){const row=art[j];for(let i=0;i<row.length;i++){const ch=row[flip?row.length-1-i:i];if(ch!=='.'&&ch!==' '){g.fillStyle=C[ch];g.fillRect(x+i,y+j,1,1)}}}}

// ============================================================================
// 2. bitmap fonts: a 5x7 body face (drawn here, glyph by glyph), its bold, and a
//    10x14 title face made from it with a pixel-rounding pass (all hard pixels)
// ============================================================================
const FONT_SRC=`
A .XXX. X...X X...X XXXXX X...X X...X X...X
B XXXX. X...X X...X XXXX. X...X X...X XXXX.
C .XXX. X...X X.... X.... X.... X...X .XXX.
D XXXX. X...X X...X X...X X...X X...X XXXX.
E XXXXX X.... X.... XXXX. X.... X.... XXXXX
F XXXXX X.... X.... XXXX. X.... X.... X....
G .XXX. X...X X.... X.XXX X...X X...X .XXXX
H X...X X...X X...X XXXXX X...X X...X X...X
I XXX .X. .X. .X. .X. .X. XXX
J ..XXX ...X. ...X. ...X. ...X. X..X. .XX..
K X...X X..X. X.X.. XX... X.X.. X..X. X...X
L X.... X.... X.... X.... X.... X.... XXXXX
M X...X XX.XX X.X.X X.X.X X...X X...X X...X
N X...X XX..X X.X.X X..XX X...X X...X X...X
O .XXX. X...X X...X X...X X...X X...X .XXX.
P XXXX. X...X X...X XXXX. X.... X.... X....
Q .XXX. X...X X...X X...X X.X.X X..X. .XX.X
R XXXX. X...X X...X XXXX. X.X.. X..X. X...X
S .XXXX X.... X.... .XXX. ....X ....X XXXX.
T XXXXX ..X.. ..X.. ..X.. ..X.. ..X.. ..X..
U X...X X...X X...X X...X X...X X...X .XXX.
V X...X X...X X...X X...X X...X .X.X. ..X..
W X...X X...X X...X X.X.X X.X.X XX.XX X...X
X X...X X...X .X.X. ..X.. .X.X. X...X X...X
Y X...X X...X .X.X. ..X.. ..X.. ..X.. ..X..
Z XXXXX ....X ...X. ..X.. .X... X.... XXXXX
0 .XXX. X...X X..XX X.X.X XX..X X...X .XXX.
1 ..X.. .XX.. ..X.. ..X.. ..X.. ..X.. .XXX.
2 .XXX. X...X ....X ...X. ..X.. .X... XXXXX
3 XXXX. ....X ....X .XXX. ....X ....X XXXX.
4 ...X. ..XX. .X.X. X..X. XXXXX ...X. ...X.
5 XXXXX X.... XXXX. ....X ....X X...X .XXX.
6 .XXX. X.... X.... XXXX. X...X X...X .XXX.
7 XXXXX ....X ...X. ..X.. ..X.. ..X.. ..X..
8 .XXX. X...X X...X .XXX. X...X X...X .XXX.
9 .XXX. X...X X...X .XXXX ....X ....X .XXX.
a ..... ..... .XXX. ....X .XXXX X...X .XXXX
b X.... X.... XXXX. X...X X...X X...X XXXX.
c .... .... .XXX X... X... X... .XXX
d ....X ....X .XXXX X...X X...X X...X .XXXX
e ..... ..... .XXX. X...X XXXXX X.... .XXX.
f ..XX .X.. XXX. .X.. .X.. .X.. .X..
g ..... ..... .XXXX X...X X...X X...X .XXXX ....X .XXX.
h X.... X.... XXXX. X...X X...X X...X X...X
i X . X X X X X
j ..X ... ..X ..X ..X ..X ..X X.X .X.
k X... X... X..X X.X. XX.. X.X. X..X
l X. X. X. X. X. X. .X
m ..... ..... XX.X. X.X.X X.X.X X.X.X X.X.X
n ..... ..... XXXX. X...X X...X X...X X...X
o ..... ..... .XXX. X...X X...X X...X .XXX.
p ..... ..... XXXX. X...X X...X X...X XXXX. X.... X....
q ..... ..... .XXXX X...X X...X X...X .XXXX ....X ....X
r .... .... X.XX XX.. X... X... X...
s .... .... .XXX X... .XX. ...X XXX.
t .X.. .X.. XXX. .X.. .X.. .X.. ..XX
u ..... ..... X...X X...X X...X X...X .XXXX
v ..... ..... X...X X...X X...X .X.X. ..X..
w ..... ..... X...X X.X.X X.X.X X.X.X .X.X.
x ..... ..... X...X .X.X. ..X.. .X.X. X...X
y ..... ..... X...X X...X X...X X...X .XXXX ....X .XXX.
z ..... ..... XXXXX ...X. ..X.. .X... XXXXX
. . . . . . . X
, .. .. .. .. .. .X .X X.
: . . X . . X .
; .. .. .X .. .. .X .X X.
! X X X X X . X
? .XXX. X...X ....X ...X. ..X.. ..... ..X..
' X X . . . . .
" X.X X.X ... ... ... ... ...
- ... ... ... XXX ... ... ...
+ ... ... .X. XXX .X. ... ...
/ ..X ..X .X. .X. .X. X.. X..
( .X X. X. X. X. X. .X
) X. .X .X .X .X .X X.
% XX..X XX..X ...X. ..X.. .X... X..XX X..XX
= ... ... XXX ... XXX ... ...
& .XX.. X..X. X.X.. .X... X.X.X X..X. .XX.X
> ... X.. .X. ..X .X. X.. ...
< ... ..X .X. X.. .X. ..X ...
# .X.X. .X.X. XXXXX .X.X. XXXXX .X.X. .X.X.
_ .... .... .... .... .... .... XXXX
`;
const FONT={},FONTB={},FONTT={};
(function(){
  const add=(ch,rows)=>{const w=rows[0].length;const px=[];rows.forEach((r,j)=>{for(let i=0;i<w;i++)if(r[i]==='X')px.push([i,j])});FONT[ch]={w,px,rows}};
  for(const line of FONT_SRC.split('\n')){if(line.length<3)continue;add(line[0],line.slice(2).split(' '))}
  add(' ',['...','...','...','...','...','...','...']);
  add('\u00b7',['.','.','.','X','.','.','.']);            // middle dot
  add('\u00d7',['...','...','X.X','.X.','X.X','...','...']); // multiply
  add('\u2190',['.....','..X..','.X...','XXXXX','.X...','..X..','.....']); // left arrow
  add('\u2192',['.....','..X..','...X.','XXXXX','...X.','..X..','.....']); // right arrow
  add('\u2019',FONT["'"].rows);
  // bold: each pixel smeared one to the right; M N W get hand-fixed shapes so they stay open
  const BF={M:['XX...XX','XXX.XXX','XXXXXXX','XX.X.XX','XX...XX','XX...XX','XX...XX'],
            W:['XX...XX','XX...XX','XX...XX','XX.X.XX','XXXXXXX','XXX.XXX','XX...XX'],
            N:['XX..XX','XXX.XX','XXX.XX','XXXXXX','XX.XXX','XX.XXX','XX..XX'],
            m:['......','......','XXX.X.','XXXXXXX'.slice(0,6)+'X','XX.X.XX','XX.X.XX','XX.X.XX']};
  for(const ch in FONT){const gl=FONT[ch];let rows;
    if(BF[ch]&&ch!=='m')rows=BF[ch];
    else rows=gl.rows.map(r=>{let o='';for(let i=0;i<=gl.w;i++)o+=(r[i]==='X'||r[i-1]==='X')?'X':'.';return o});
    const w=rows[0].length,px=[];rows.forEach((r,j)=>{for(let i=0;i<w;i++)if(r[i]==='X')px.push([i,j])});FONTB[ch]={w,px,rows}}
  // title face: the plain glyph doubled, with stair-steps rounded off (EPX), so strokes are 2 px
  for(const ch in FONT){const gl=FONT[ch],w=gl.w,h=gl.rows.length;const at=(i,j)=>i>=0&&j>=0&&i<w&&j<h&&gl.rows[j][i]==='X';const px=[];
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const p=at(i,j),A=at(i,j-1),B=at(i+1,j),Cc=at(i-1,j),Dd=at(i,j+1);
      const o1=(Cc===A&&Cc!==Dd&&A!==B)?A:p,o2=(A===B&&A!==Cc&&B!==Dd)?B:p,o3=(Dd===Cc&&Dd!==B&&Cc!==A)?Cc:p,o4=(B===Dd&&B!==A&&Dd!==Cc)?Dd:p;
      if(o1)px.push([i*2,j*2]);if(o2)px.push([i*2+1,j*2]);if(o3)px.push([i*2,j*2+1]);if(o4)px.push([i*2+1,j*2+1])}
    FONTT[ch]={w:w*2,px}}
})();
function tw(s,bold){const F=bold?FONTB:FONT;let w=0;for(const ch of s)w+=(F[ch]||F['?']).w+1;return w-1}
// T: body text. o.b bold, o.al 'c'|'r', o.sh shadow colour key, o.ol outline colour key
function T(s,x,y,c,o){o=o||{};s=String(s);const F=o.b?FONTB:FONT;const W=tw(s,o.b);if(o.al==='c')x-=W>>1;else if(o.al==='r')x-=W;x|=0;y|=0;
  const pass=(dx,dy,col)=>{g.fillStyle=C[col];let cx=x+dx;for(const ch of s){const gl=F[ch]||F['?'];for(const p of gl.px)g.fillRect(cx+p[0],y+dy+p[1],1,1);cx+=gl.w+1}};
  if(o.ol){for(const[dx,dy]of[[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[1,-1],[-1,1],[1,1]])pass(dx,dy,o.ol)}
  if(o.sh)pass(1,1,o.sh);pass(0,0,c);return W}
function ttw(s){let w=0;for(const ch of s)w+=(FONTT[ch]||FONTT['?']).w+2;return w-2}
// TT: title text, outlined, with a three-step metal fill (light top, dark foot)
function TT(s,x,y,o){o=o||{};const cols=o.cols||['D','H','G'];const W=ttw(s);if(o.al==='c')x-=W>>1;else if(o.al==='r')x-=W;x|=0;y|=0;
  const each=fn=>{let cx=x;for(const ch of s){const gl=FONTT[ch]||FONTT['?'];fn(gl,cx);cx+=gl.w+2}};
  g.fillStyle=C[o.ol||'k'];each((gl,cx)=>{for(const p of gl.px)g.fillRect(cx+p[0]-1,y+p[1]-1,3,4)});
  each((gl,cx)=>{for(const p of gl.px){g.fillStyle=C[p[1]<4?cols[0]:p[1]<10?cols[1]:cols[2]];g.fillRect(cx+p[0],y+p[1],1,1)}});return W}
function wrap(s,maxW,bold){const out=[];let line='';for(const word of s.split(' ')){const t=line?line+' '+word:word;if(tw(t,bold)>maxW&&line){out.push(line);line=word}else line=t}if(line)out.push(line);return out}
function para(s,x,y,maxW,c,lh,o){const L=wrap(s,maxW,o&&o.b);L.forEach((l,i)=>T(l,x,y+i*(lh||10),c,o));return L.length*(lh||10)}

// ============================================================================
// 3. icons (string-art)
// ============================================================================
const IC={
 gold:['..kkkkk..','.kHHHGGk.','kHHGGGGhk','kHGGhGGhk','kHGGhGGhk','kHGGhGGhk','kGGGGGhhk','.kGhhhhk.','..kkkkk..'],
 gem:['...k...','..kDk..','.kDttk.','kDtttUk','kDtttUk','kttttUk','.kttUk.','..kUk..','...k...'],
 sword:['.......kk','......kDk','.....kDCk','....kDCk.','kk.kDCk..','kGkDCk...','.kGGk....','kykGk....','kk.kk....'],
 shield:['.kkkkkkk.','kddcccbbk','kdccccbbk','kdccHbbak','kdcHHHbak','kccbHbbak','.kcbbbak.','..kbbak..','...kak...','....k....'],
 heart:['.kk...kk.','kQQk.kqqk','kQDQkQqqk','kQQQQQqpk','kQQQQqqpk','.kQQqqpk.','..kQqpk..','...kpk...','....k....'],
 lock:['..kkk..','.kdddk.','kdk.kck','kdk.kck','kkkkkkk','kHGGGhk','kGGkGhk','kGGkhhk','kkkkkkk'],
 cog:['...666...','.6.6d6.6.','..66d66..','666dkd666','6ddk.kdd6','666dkd6dd','..66d6d..','.6.6d6.d.','...66d...'],
 bag:['..kkkkk..','.kzk.kyk.','.kzkkkyk.','kzzzyyyxk','kzkkkkkxk','kzyyGyyxk','kyyyGyxxk','kyyxxxxxk','.kkkkkkk.'],
 keep:['kkk.kkk.kkk','kdk.kdk.kck','kdkkkdkkkck','kdddddccccb'.slice(0,10)+'k','kddkkkkkcbk','kdkKKKKKkbk','kdkKEKEKkbk','kdkKKKKKkbk','kkkkkkkkkkk'],
 helm:['...kkkkk...','..kdddcck..','.kdddcccbk.','.kddccccbk.','.kkkkkkkkk.','.kKKkdkKKk.','.kdckdkcbk.','.kdckdkcbk.','..kckkkbk..','...kk.kk...'],
 book:['.kkkkkkkk..','kQqqqqqqpk.','kQqqGGqqpk.','kQqGqqGqpk.','kQqqGGqqpk.','kQqqqqqqpk.','kQqqqqqqpk.','kkkkkkkkkCk','.kCCCCCCCCk','..kkkkkkkk.'],
 skull:['..kkkkk..','.kDDDDCk.','kDDDDDCCk','kDkkDkkCk','kDkkDkkCk','kDDDkDCCk','.kDDDCCk.','.kDkDkCk.','..kkkkk..'],
 boot:['..kkkk...','..kyyxk..','..kyyxk..','..kyyxk..','.kkyyxkk.','kzyyyyxxk','kzyyyxxxk','kkkkkkkkk'],
 haste:['k...k....','kk..kk...','kDk.kDk..','kDDkkDDk.','kDk.kDk..','kk..kk...','k...k....'],
 range:['...kkk...','.kk.D.kk.','k...D...k','kDD.Q.DDk','k...D...k','.kk.D.kk.','...kkk...'],
 star:['...k...','..kHk..','kkkHkkk','kHHHHGk','.kHGGk.','kHGkGGk','kkk.kkk'],
 bang:['.kkk.','kFFFk','kFEFk','kFEFk','.kEk.','.kkk.','kFEk.'.slice(0,4)+'k','.kkk.'],
 x:['kk...kk','kDk.kDk','.kDkDk.','..kDk..','.kDkDk.','kDk.kDk','kk...kk'],
 note:['...kk..','...kDk.','...kDDk','...kDk.','.kkkD..'.slice(0,5)+'k.','kDDDk..','kDDDk..','.kkk...'],
 scroll:['.kkkkkkk.','kCDDDDDCk','.kDBBBDk.','.kDDDDDk.','.kDBBDDk.','.kDDDDDk.','kCDDDDDCk','.kkkkkkk.'],
 anvil:['kkkkkkkkk.','kddddcccbk','.kkdccbkk.','...kcbk...','..kdccbk..','.kdcccbbk.','.kkkkkkkk.'],
 swords:['kk.....kk','kDk...kDk','.kDk.kDk.','..kDkDk..','...kDk...','..kDkDk..','kGkk.kkGk','.kGk.kGk.','kyk...kyk','kk.....kk'],
 pit:['..kkkkk..','.kKKKKKk.','kKkKkKkKk','kKKvKvKKk','kKkKkKkKk','.kKKKKKk.','..kkkkk..'],
};

// ============================================================================
// 4. materials + components
// ============================================================================
function rivet(x,y){R(x,y,2,2,'d');P(x,y,'6');P(x+1,y+1,'c');P(x+2,y+1,'k');R(x+1,y+2,2,1,'k')}
// riveted iron plate. o.riv corner rivets, o.f/hi/lo recolour, o.wear 0 to keep it clean, o.seam y offsets of plate seams
function plate(x,y,w,h,o){o=o||{};const f=o.f||'b',hi=o.hi||'c',lo=o.lo||'a';
  R(x,y,w,h,'k');R(x+1,y+1,w-2,h-2,f);
  R(x+1,y+1,w-2,1,hi);R(x+1,y+1,1,h-2,hi);R(x+1,y+h-2,w-2,1,lo);R(x+w-2,y+1,1,h-2,lo);
  if(o.hi2!==0)R(x+1,y+1,Math.min(w-2,Math.max(3,w>>2)),1,o.hi2||'d');
  if(o.wear!==0&&w>10&&h>8){const r=rng(x*31+y*17+w*7+h);const n=(w*h)>>6;for(let i=0;i<n;i++){const px=x+3+Math.floor(r()*(w-8)),py=y+3+Math.floor(r()*(h-6));const l=1+Math.floor(r()*3);R(px,py,l,1,r()<.6?lo:hi)}
    for(let i=0;i<(w*h>>10);i++){const px=x+4+Math.floor(r()*(w-14)),py=y+4+Math.floor(r()*(h-10));D(px,py,5+Math.floor(r()*6),3+Math.floor(r()*3),lo,4)}}
  if(o.seam)for(const sy of o.seam){R(x+1,y+sy,w-2,1,lo);R(x+1,y+sy+1,w-2,1,hi);for(let rx=x+6;rx<x+w-6;rx+=Math.max(14,(w-12)>>2))rivet(rx,y+sy+3)}
  if(o.riv){for(const[rx,ry]of[[x+3,y+3],[x+w-5,y+3],[x+3,y+h-5],[x+w-5,y+h-5]])rivet(rx,ry)}}
// recessed socket (pills, bars, slots)
function socket(x,y,w,h,f){R(x+1,y,w-2,h,'k');R(x,y+1,w,h-2,'k');R(x+1,y+1,w-2,h-2,f||'a');R(x+1,y+1,w-2,1,'K');R(x+1,y+h-2,w-2,1,'c')}
// coursed stone. Tones come off a ladder, so light is chosen per block (never a dither wash):
//   o.base  ladder index of the ordinary block face (3)      o.lv(x,y) -> -2..+2 light level for a block
//   o.lights [{x,y,r}] torch-lit blocks swap to the warm ladder
const COLD=['K','k','1','2','3','4','5','6'],WARM=['K','k','w','x','y','z','R','E'],ICE=['K','k','a','b','c','d','6','D'],BAS=['K','K','k','1','2','3','4','5'];
function wall(x,y,w,h,o){o=o||{};let ch=o.ch||8;const bw0=o.bw||13,r=rng(o.seed||7),B=o.base==null?3:o.base,lad0=o.ladder||COLD;
  const cl=n=>n<0?0:n>7?7:n;
  clip(x,y,w,h,()=>{R(x,y,w,h,lad0[cl(B-2)]);
    for(let row=0,yy=y;yy<y+h;row++,yy+=ch){if(o.chs)ch=o.chs[row%o.chs.length];let xx=x-((row&1)?5+Math.floor(r()*5):Math.floor(r()*4));
      while(xx<x+w){const bw=bw0+Math.floor(r()*(o.bv==null?8:o.bv)),v=r(),bx=xx+bw/2,by=yy+ch/2;
        let lv=o.lv?o.lv(bx,by):0,lad=lad0;
        if(o.lights)for(const L of o.lights){const d=Math.hypot(bx-L.x,(by-L.y)*(L.sy||1));if(d<L.r){lad=L.lad||WARM;lv=Math.max(lv,0)+(d<L.r*.4?1:d<L.r*.72?0:-1);break}}
        const fi=cl(B+lv+(v<(o.dark==null?.14:o.dark)?-1:v<(o.light==null?.82:o.light)?0:1)),base=lad[fi],hi=lad[cl(fi+1)],lo=lad[cl(fi-1)],mo=lad[cl(B+lv-2)];
        R(xx-1,yy-1,bw+1,ch+1,mo);R(xx,yy,bw-1,ch-1,base);if(o.flat){R(xx,yy,Math.min(bw-1,2+((xx*7+yy*3)%6)),1,hi);if(((xx+yy)%5)===0)R(xx,yy,1,2,hi)}else{R(xx,yy,bw-1,1,hi);R(xx,yy,1,ch-2,hi)}
        if(o.tex!==0&&r()<.5)D(xx+2,yy+2,bw-4,ch-4,lo,8);
        const np=Math.floor(r()*3);for(let i=0;i<np;i++){const px=xx+2+Math.floor(r()*Math.max(1,bw-5)),py=yy+2+Math.floor(r()*Math.max(1,ch-4));P(px,py,lo);if(r()<.4)P(px+1,py+1,hi)}
        if(r()<.07){let cx=xx+2+Math.floor(r()*Math.max(1,bw-5));for(let i=1;i<ch-1;i++){P(cx,yy+i,mo);if(r()<.5)cx+=r()<.5?-1:1}}
        if(o.moss&&r()<o.moss){D(xx,yy+ch-3,bw-1,2,'L',2);D(xx+1,yy+ch-4,bw-4,1,'j',2);if(r()<.5)P(xx+2+Math.floor(r()*4),yy+ch-4,'J')}
        xx+=bw}}})}
// flat flagstones seen from above (floor). Same idea as wall but wider, lower contrast
function flags(x,y,w,h,o){o=Object.assign({ch:9,bw:15,bv:9,base:2,flat:1,light:.96,chs:[12,16,10,14,11]},o||{});o.bw=Math.max(o.bw,20);o.bv=Math.max(o.bv,18);o.dark=Math.min(o.dark==null?.22:o.dark,.22);wall(x,y,w,h,o)}
function chainV(x,y,len){for(let i=0;i<len;i++){const m=i%4;if(m===0||m===1){P(x,y+i,'d');P(x+1,y+i,'c');P(x+2,y+i,'k')}else if(m===2){P(x-1,y+i,'c');P(x+2,y+i,'b');P(x+3,y+i,'k')}else{P(x-1,y+i,'c');P(x+2,y+i,'b');P(x+3,y+i,'k');}}
  for(let i=2;i<len;i+=4){P(x,y+i,'k');P(x+1,y+i,'k');P(x,y+i+1,'k');P(x+1,y+i+1,'k')}}
function chainH(x,y,len){for(let i=0;i<len;i++){const m=i%4;if(m<2){P(x+i,y,'d');P(x+i,y+1,'c');P(x+i,y+2,'k')}else{P(x+i,y-1,'c');P(x+i,y+2,'b');P(x+i,y+3,'k');P(x+i,y,'k');P(x+i,y+1,'k')}}}
function nails(x,y,w,step){for(let i=x;i<x+w;i+=step||8){P(i,y,'d');P(i+1,y,'k');P(i,y+1,'k')}}
// forged button
const BK={pri:{t:'q',b:'p',hi:'E',hl:'f',lo:'o',tx:'F',sh:'o'},sec:{t:'c',b:'b',hi:'d',hl:'d',lo:'a',tx:'D',sh:'k'},
  gold:{t:'G',b:'h',hi:'H',hl:'H',lo:'x',tx:'k',sh:null},dis:{t:'2',b:'2',hi:'3',hl:'3',lo:'1',tx:'4',sh:null}};
function btn(x,y,w,h,label,kind,o){o=o||{};const k=BK[kind||'sec'];
  R(x+1,y,w-2,h,'k');R(x,y+1,w,h-2,'k');R(x+1,y+h,w-2,1,'K');
  const hh=(h-2)>>1;R(x+1,y+1,w-2,hh,k.t);R(x+1,y+1+hh,w-2,h-2-hh,k.b);
  if(kind!=='dis')D(x+1,y+hh,w-2,2,k.b,2);
  R(x+2,y+1,w-4,1,k.hi);R(x+1,y+2,1,h-4,k.hl);R(x+2,y+h-2,w-4,1,k.lo);R(x+w-2,y+2,1,h-4,k.lo);
  if(kind==='pri'){P(x+2,y+2,'F');P(x+w-3,y+2,'E')}
  if(kind!=='dis'&&w>24){P(x+3,y+h-3,k.lo);P(x+w-4,y+h-3,k.lo)}
  let lw=tw(label,true)+(o.icon?o.icon[0].length+3:0);let tx=x+((w-lw)>>1);const ty=y+((h-7)>>1);
  if(o.icon){S(o.icon,tx,y+((h-o.icon.length)>>1));tx+=o.icon[0].length+3}
  T(label,tx,ty,k.tx,{b:true,sh:k.sh})}
// small square forged button with an icon or a single glyph
function ibtn(x,y,s,icon,kind,label){const k=BK[kind||'sec'];R(x+1,y,s-2,s,'k');R(x,y+1,s,s-2,'k');R(x+1,y+s,s-2,1,'K');R(x+1,y+1,s-2,s-2,k.b);R(x+1,y+1,s-2,(s-2)>>1,k.t);
  R(x+2,y+1,s-4,1,k.hi);R(x+1,y+2,1,s-4,k.hl);R(x+2,y+s-2,s-4,1,k.lo);R(x+s-2,y+2,1,s-4,k.lo);
  if(icon)S(icon,x+((s-icon[0].length)>>1),y+((s-icon.length)>>1));if(label)T(label,x+(s>>1)+1,y+((s-7)>>1),k.tx,{b:true,al:'c',sh:k.sh})}
function pill(x,y,w,icon,str,col){socket(x,y,w,11);S(icon,x-2,y+1);T(str,x+w-3,y+2,col||'D',{al:'r'})}
function goldPill(x,y,str){pill(x,y,tw(str)+13,IC.gold,str)}
function gemPill(x,y,str){const w=tw(str)+11;socket(x,y,w,11);S(IC.gem,x-1,y+1);T(str,x+w-3,y+2,'D',{al:'r'})}
// price tag: coin/gem + number, no socket
function price(x,y,n,kind,col,al){const ic=kind==='gem'?IC.gem:IC.gold;const w=ic[0].length+2+tw(String(n));if(al==='c')x-=w>>1;else if(al==='r')x-=w;S(ic,x,y-1);T(String(n),x+ic[0].length+2,y,col||'H',{sh:'k'});return w}
function bar(x,y,w,frac,cols,ticks){socket(x,y,w,7,'K');const fw=Math.round((w-4)*frac);R(x+2,y+2,fw,3,cols[1]);R(x+2,y+2,fw,1,cols[2]);R(x+2,y+4,fw,1,cols[0]);if(fw>1)P(x+1+fw,y+3,cols[2]);
  if(ticks)for(let i=1;i<ticks;i++)R(x+2+Math.round((w-4)*i/ticks),y+2,1,3,'K')}
// label tag hung under a place on the home screen
function tag(cx,y,label,o){o=o||{};const w=tw(label,true)+10,x=cx-(w>>1);plate(x,y,w,11,{wear:0,f:o.f||'a',hi:o.hi||'c',lo:'K',hi2:0});P(x+2,y+5,'d');P(x+w-3,y+5,'d');T(label,cx,y+2,o.c||'D',{b:true,al:'c',sh:'K'});return w}
function badge(x,y,str){ // ember alert diamond/roundel
  x-=2;y-=2;R(x+2,y,7,11,'k');R(x,y+2,11,7,'k');R(x+1,y+1,9,9,'k');R(x+2,y+1,7,9,'E');R(x+1,y+2,9,7,'E');R(x+2,y+1,7,1,'F');R(x+1,y+2,1,4,'F');R(x+2,y+9,7,1,'f');R(x+9,y+5,1,4,'f');T(str||'!',x+6,y+2,'k',{al:'c',b:(str||'!')==='!'});
}
const RAR={rare:{c:'u',d:'U',bg:['m','k'],name:'RARE'},epic:{c:'v',d:'V',bg:['V','k'],name:'EPIC'},legendary:{c:'H',d:'h',bg:['x','k'],name:'LEGENDARY'}};
// rarity frame: border weight and furniture differ as well as colour, so it reads without colour too
function frame(x,y,w,h,rar,o){o=o||{};const q=RAR[rar];
  R(x,y,w,h,'k');
  // alcove
  R(x+2,y+2,w-4,h-4,'1');{const ah=Math.round((h-4)*.62),mx=x+(w>>1),my=y+2+Math.round(ah*.62);R(x+2,y+2,w-4,ah,q.bg[1]);
    clip(x+2,y+2,w-4,ah,()=>{EL(mx,my,Math.round(w*.42),Math.round(ah*.6),q.bg[0],4);EL(mx,my,Math.round(w*.32),Math.round(ah*.46),q.bg[0],2);EL(mx,my,Math.round(w*.2),Math.round(ah*.3),q.bg[0],1)})}
  if(o.floor!==0){const fy=y+2+Math.round((h-4)*.62);R(x+2,fy,w-4,h-4-(fy-y-2),'2');R(x+2,fy,w-4,1,'3');D(x+2,fy+2,w-4,h-6-(fy-y),'1',4)}
  // border
  R(x+1,y+1,w-2,1,q.c);R(x+1,y+1,1,h-2,q.c);R(x+1,y+h-2,w-2,1,q.d);R(x+w-2,y+1,1,h-2,q.d);
  if(rar==='rare'){for(const[cx,cy]of[[x+1,y+1],[x+w-3,y+1],[x+1,y+h-3],[x+w-3,y+h-3]]){R(cx,cy,2,2,'d');P(cx,cy,'6')}}
  if(rar==='epic'){R(x+2,y+2,w-4,1,q.d);R(x+2,y+2,1,h-4,q.d);for(const[cx,cy]of[[x,y],[x+w-3,y],[x,y+h-3],[x+w-3,y+h-3]]){R(cx,cy,3,3,'k');P(cx+1,cy+1,q.c)}
    const mx=x+(w>>1);R(mx-2,y,5,3,'k');P(mx,y,'k');R(mx-1,y+1,3,1,q.c);P(mx,y+2,q.c);P(mx,y+1,'D')}
  if(rar==='legendary'){R(x+2,y+2,w-4,1,'h');R(x+2,y+2,1,h-4,'h');R(x+2,y+h-3,w-4,1,'x');R(x+w-3,y+2,1,h-4,'x');
    for(const[cx,cy,fx,fy]of[[x,y,1,1],[x+w-1,y,-1,1],[x,y+h-1,1,-1],[x+w-1,y+h-1,-1,-1]]){for(let i=0;i<5;i++){P(cx+fx*i,cy,'k');P(cx,cy+fy*i,'k')}
      for(let i=1;i<5;i++){P(cx+fx*i,cy+fy,'H');P(cx+fx,cy+fy*i,'H')}P(cx+fx*2,cy+fy*2,'G');P(cx+fx*3,cy+fy*2,'h');P(cx+fx*2,cy+fy*3,'h')}
    const mx=x+(w>>1);R(mx-3,y-1,7,4,'k');R(mx-2,y,5,2,'H');P(mx,y-1,'k');R(mx-1,y,3,2,'E');P(mx,y,'F');P(mx,y+2,'G')}}
// bottom tab bar (phone)
function tabbar(y,active,W){W=W||195;plate(0,y,W,30,{hi2:0});R(0,y-1,W,1,'K');nails(4,y+3,W-6,10);
  const tabs=[['COLLECTION',IC.helm],['HOME',IC.keep],['COMPENDIUM',IC.book]],twd=Math.floor(W/3);
  tabs.forEach((t,i)=>{const x=i*twd,cx=x+(twd>>1),on=i===active;
    if(i>0){R(x,y+5,1,21,'a');R(x+1,y+5,1,21,'c')}
    if(on){R(x+3,y+2,twd-5,27,'k');R(x+4,y+3,twd-7,25,'a');D(x+4,y+3,twd-7,8,'e',4);D(x+4,y+3,twd-7,4,'e',2);R(x+4,y+3,twd-7,1,'E');R(x+8,y+2,twd-15,1,'F');R(x+4,y+27,twd-7,1,'c')}
    S(t[1],cx-(t[1][0].length>>1),y+(on?6:6));T(t[0],cx,y+19,on?'F':'C',{al:'c',sh:'K'})})}
// toast: lives in the lane just above the tab bar, never over a control
function toast(y,msg,W,icon,x0){W=W||195;const w=tw(msg)+16+(icon?10:0),x=(x0||0)+((W-w)>>1);R(x+1,y,w-2,13,'k');R(x,y+1,w,11,'k');R(x+1,y+1,w-2,11,'1');R(x+1,y+1,3,11,'E');R(x+1,y+1,3,1,'F');R(x+4,y+1,w-5,1,'3');
  let tx=x+8;if(icon){S(icon,tx,y+2);tx+=icon[0].length+3}T(msg,tx,y+3,'D')}
// quiet dressed-stone backdrop for menu screens
function uiBack(x,y,w,h,seed){wall(x,y,w,h,{seed:seed||3,base:2,ch:12,bw:20,bv:14,dark:.45,light:2,tex:0,flat:1})}
function sect(label,y,x,w){x=x==null?5:x;w=w||185;const lw=T(label,x,y,'B');R(x+lw+4,y+3,w-lw-4,1,'3');nails(x+lw+8,y+3,w-lw-10,12)}

// ============================================================================
// 5. sprites (the game's own PNGs, drawn 1:1; cell 80 px, feet at cell y=72, centre x=40)
// ============================================================================
const IMGS={};let pending=0,dirty=true;
function img(name){let im=IMGS[name];if(!im){im=IMGS[name]=new Image();im.ok=false;pending++;im.onload=()=>{im.ok=true;pending--;dirty=true};im.onerror=()=>{pending--};im.src='/sprites/pixel/blender/'+name+'.png'}return im}
const GREY={};
function greyOf(name,im){if(GREY[name])return GREY[name];const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);
  try{const d=x.getImageData(0,0,c.width,c.height),ramp=['k','1','2','3','4'].map(k=>C[k]).map(h=>[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)]);
    for(let i=0;i<d.data.length;i+=4){if(d.data[i+3]<128){d.data[i+3]=0;continue}const l=(d.data[i]*.3+d.data[i+1]*.59+d.data[i+2]*.11);const q=ramp[l<26?0:l<60?1:l<105?2:l<160?3:4];d.data[i]=q[0];d.data[i+1]=q[1];d.data[i+2]=q[2];d.data[i+3]=255}
    x.putImageData(d,0,0)}catch(e){}
  return GREY[name]=c}
// o.anim 'idle'|'attack'|'walk' (8-frame strips), o.frame fixed frame, o.ph phase, o.grey locked look
function spr(id,dir,cx,fy,o){o=o||{};const name=id+'_'+dir+(o.anim?'_'+o.anim:'');const im=img(name);if(!im.ok)return;
  const n=Math.max(1,Math.round(im.width/80));const fr=o.frame!=null?o.frame%n:(o.anim?Math.floor(TIME*(o.fps||7)+(o.ph||0))%n:0);
  g.drawImage(o.grey?greyOf(name,im):im,fr*80,0,80,80,(cx|0)-40,(fy|0)-72,80,80)}
const GHOST={};
function ghostOf(name,im){if(GHOST[name])return GHOST[name];const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);
  try{const d=x.getImageData(0,0,c.width,c.height);for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++){const o=(j*c.width+i)*4;if(d.data[o+3]<128||((i+j)&1))d.data[o+3]=0;else d.data[o+3]=255}x.putImageData(d,0,0)}catch(e){}
  return GHOST[name]=c}
function deployGhost(id,dir,cx,fy,label){for(let a=0;a<32;a++){if(a%4>1)continue;const an=a/32*Math.PI*2;P(Math.round(cx+Math.cos(an)*14),Math.round(fy+Math.sin(an)*5),'H')}
  const im=img(id+'_'+dir);if(im.ok)g.drawImage(ghostOf(id+'_'+dir,im),0,0,80,80,cx-40,fy-72,80,80);
  const b=Math.round(Math.sin(TIME*4));S(['kkkkkkk','kHHHHHk','.kHHHk.','..kHk..','...k...'],cx-3,fy-62+b);if(label)T(label,cx,fy+8,'H',{al:'c',ol:'k'})}
function shadow(cx,fy,rx){EL(cx,fy,rx||11,3,'K',2);EL(cx,fy,(rx||11)-4,2,'K',1)}

const SCREENS={};
function def(name,w,h,label,bg,fx){SCREENS[name]={name,w,h,label,bg,fx}}
// 8. unit data + shared menu pieces
// ============================================================================
const UNITS={knight:{n:'Knight',r:'rare'},orc:{n:'Orc',r:'epic'},necromancer:{n:'Necromancer',r:'legendary'},mage:{n:'Mage',r:'rare'},fire_mage:{n:'Fire Mage',r:'epic'},ice_mage:{n:'Ice Mage',r:'epic'},
  arcane_mage:{n:'Arcane Mage',r:'epic'},electric_mage:{n:'Elec. Mage',r:'epic'},archmage:{n:'Archmage',r:'legendary'},warlock:{n:'Warlock',r:'rare'},rogue:{n:'Rogue',r:'epic'},outlaw:{n:'Outlaw',r:'legendary'},
  assassin:{n:'Assassin',r:'epic'},trickster:{n:'Trickster',r:'epic'},aegis_knight:{n:'Aegis Knight',r:'legendary'},holy_knight:{n:'Holy Knight',r:'epic'},warrior:{n:'Warrior',r:'rare'}};
const INFO={orc:{role:'Sustained Fighter',tend:'Brawler',blurb:'Fights whatever is in front of it.',hp:230,dmg:17,as:1.3,mv:70,rng:'Melee',ab:'Charge',cd:7,abd:'Charges a distant enemy, slamming it for bonus damage.',tr:'Lifesteal',trd:'Heals for 40% of the damage its basic attacks deal.',lv:6,xp:[340,500],gear:['Bloodletter Axe',null,null]},
  knight:{role:'Tank',tend:'Answers for Allies',blurb:'Turns on whoever is harming its companions.',hp:200,dmg:18,as:2.0,mv:60,rng:'Melee',ab:'Taunting Roar',cd:8,abd:'Forces nearby enemies to attack it for 2.5s and raises a shield that absorbs 45 damage, +10 per foe taunted.',tr:null,lv:4,xp:[120,300],gear:["Soldier's Blade","Squire's Plate",null]}};
const ITEM={
 blade:['..........kk.','.........kDk.','........kDCk.','.......kDCk..','......kDCk...','.....kDCk....','.k..kDCk.....','kGkkDCk......','.kGGCk.......','..kGGk.......','.kykGGk......','kyk.kkGk.....','kk....kk.....'],
 axe:['...kkk..kk...','.kkdddkkzk...','kdddddckzk...','k6dddcckzk...','kdddcccbzk...','kddcccbkzk...','.kkcbbkkqk...','...kkk.kqk...','.......kyk...','.......kyk...','.......kyk...','.......kyk...','.......kkk...'],
 plate:['.kk.......kk.','kddkk...kkcbk','k6ddckkkccbbk','.kdddcccccbk.','.kddcccccbbk.','..kdccHccbk..','..kdccGccbk..','..kdcccccbk..','.kddcccccbbk.','.kdcccccccak.','.kkkkkkkkkkk.'],
 shield:['.kkkkkkkkkkk.','k6dddcMcbbbbk','kdddccMcbbbak','kddcccMccbbak','kMMMMMGMMMMMk','kdcccMGMcbbak','kdcccbMbbbbak','.kcccbMbbbak.','.kccbbMbbaak.','..kcbbMbaak..','...kbbMaak...','....kbaak....','.....kkk.....'],
 charm:['...kkkkkkk...','..kGk...kGk..','.kGk.....kGk.','.kGk.....kGk.','..kGk...kGk..','...kGk.kGk...','....kGkGk....','....kkEkk....','...kfEFEfk...','...kfEFDfk...','....kfEfk....','.....kfk.....','......k......'],
 coin:['...kkkkkk....','..kHHHHGGk...','.kHHGGGGGhk..','kHHGGhhGGGhk.','kHGGhGGhGGhk.','kHGGhGGGGGhk.','kHGGhGGhGGhk.','kHGGGhhGGGhk.','.kGGGGGGGhk..','..kGhhhhhk...','...kkkkkk....'],
 sack:['....kkkk.....','...kzyyxk....','....kGGk.....','...kzyyxk....','..kzzyyyxk...','.kzzyyHyyxk..','.kzyyHGHyxk..','.kzyyyHyyxk..','.kyyyyyyxxk..','..kyyxxxxk...','...kkkkkk....'],
 chest:['.kkkkkkkkkkk.','kzzyyyGyyyxxk','kzyyyyGyyyyxk','kbbbbbGbbbbbk','kkkkkkHkkkkkk','kyyyykHkyyyxk','kyyyyyGyyyyxk','kyyxxxGxxxxxk','kkkkkkkkkkkkk'],
};
function chip(x,y,label,on,col){const w=tw(label)+8;R(x+1,y,w-2,13,'k');R(x,y+1,w,11,'k');R(x+1,y+1,w-2,11,on?'p':'a');if(on){R(x+1,y+1,w-2,1,'E');R(x+1,y+11,w-2,1,'o')}else{R(x+1,y+1,w-2,1,'c');R(x+1,y+11,w-2,1,'K')}T(label,x+4,y+3,on?'F':(col||'C'));return w}
// round stone pedestal, lit from the upper left; rarity shows as an inlaid band
function pedestal(cx,ty,rar,o){o=o||{};const q=rar?RAR[rar]:null,rx=o.rx||17,ry=6,hh=o.h||9;
  EL(cx+2,ty+hh+4,rx+4,ry,'K',2);EL(cx,ty+hh+2,rx+3,ry+1,'k');EL(cx,ty+hh+1,rx+2,ry,'2');EL(cx-1,ty+hh,rx+1,ry-1,'3');
  for(let i=hh;i>=1;i--)EL(cx,ty+i+1,rx+1,ry+1,'k');
  for(let i=hh;i>=1;i--)EL(cx,ty+i,rx,ry,'2');
  clip(cx-rx,ty,7,hh+ry+2,()=>{for(let i=hh;i>=1;i--)EL(cx,ty+i,rx,ry,'4')});clip(cx-rx+7,ty,9,hh+ry+2,()=>{for(let i=hh;i>=1;i--)EL(cx,ty+i,rx,ry,'3')});clip(cx+rx-8,ty,9,hh+ry+2,()=>{for(let i=hh;i>=1;i--)EL(cx,ty+i,rx,ry,'1')});
  for(let dx=-rx;dx<=rx;dx++){const yy=ty+(hh>>1)+1+Math.round(ry*Math.sqrt(Math.max(0,1-dx*dx/(rx*rx))));if(q){P(cx+dx,yy,dx<rx*.3?q.c:q.d);if(dx%6===0)P(cx+dx,yy,'D')}else P(cx+dx,yy,'1')}
  for(const dx of [-10,-2,7,13]){const yy=ty+Math.round(ry*Math.sqrt(Math.max(0,1-dx*dx/(rx*rx))));R(cx+dx,yy+1,1,(hh>>1)-1,'1')}
  EL(cx,ty,rx+1,ry+1,'k');EL(cx,ty,rx,ry,'4');EL(cx-2,ty-1,rx-3,ry-2,'5',2);EL(cx+3,ty+2,rx-6,ry-4,'3',2);
  for(let dx=-rx+2;dx<0;dx++){const yy=ty-Math.round(ry*Math.sqrt(Math.max(0,1-dx*dx/(rx*rx))));P(cx+dx,yy+1,'6')}
  if(o.empty){for(let a=0;a<20;a+=2){const an=a/20*Math.PI*2;P(Math.round(cx+Math.cos(an)*(rx-5)),Math.round(ty+Math.sin(an)*(ry-2)),'G')}R(cx-2,ty,5,1,'H');R(cx,ty-2,1,5,'H')}}
function card(x,y,w,h,id,o){o=o||{};const u=UNITS[id],fy=y+h-16,cx=x+(w>>1);
  frame(x,y,w,h,u.r);
  if(!o.locked&&!o.nospr)EL(cx,fy,11,3,'K',2);
  if(!o.nospr)clip(x+2,y-14,w-4,h+10,()=>spr(id,o.dir||'se',cx,fy,{grey:o.locked}));
  {const nl=wrap(u.n,w-6),sh=2+nl.length*9;R(x+2,y+h-2-sh,w-4,sh,'k');R(x+2,y+h-2-sh,w-4,1,RAR[u.r].d);nl.forEach((l,i)=>T(l,cx,y+h-sh+i*9,o.locked?'5':'D',{al:'c'}))}
  if(o.locked){D(x+2,y+3,w-4,h-16,'k',4);R(cx-7,y+9,15,15,'k');R(cx-6,y+10,13,13,'1');S(IC.lock,cx-3,y+12);
    if(o.price)price(cx,y+28,o.price,'gold',o.afford===false?'Q':'H','c');else T('QUEST',cx,y+28,'C',{al:'c',ol:'k'})}}
function selGlow(x,y,w,h){R(x-2,y-1,w+4,h+2,'k');R(x-1,y-2,w+2,h+4,'k');R(x-1,y-1,w+2,h+2,'E');R(x,y-1,w,1,'F');R(x-1,y,1,h>>1,'F');R(x,y+h,w,1,'f');R(x+w,y+(h>>1),1,h>>1,'f')}
function actbar(cx,y,l2,k2,minX){const b2=Math.max(35,tw(l2,true)+10),w=43+b2,x=Math.max(minX||0,cx-(w>>1));R(x+2,y+19,w-2,1,'K');plate(x,y,w,19,{wear:0});R(cx-1,y-3,3,3,'k');P(cx,y-2,'c');btn(x+3,y+3,35,13,'INFO','sec');btn(x+40,y+3,b2,13,l2,k2||'gold')}