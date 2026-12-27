// Grubbins as the shop shows him now: a frame of grubbins.png laid over room.png at 40,48 (the frames hold only what changes; his rest is in the room).
//   node shopgrub.cjs frame out.png      -> 116 x 94, art pixels
const {decode}=require("../sheets/briefs/png.cjs"),{enc}=require("../grubbins/png.cjs"),fs=require("fs"),path=require("path");
const D=path.join(__dirname,"../../../public/sprites/shop/counter"),room=decode(path.join(D,"room.png")),g=decode(path.join(D,"grubbins.png")),f=+process.argv[2],W=116,H=94,o=Buffer.alloc(W*H*4);
for(let y=0;y<H;y++)for(let x=0;x<W;x++){const q=(y*W+x)*4,p=(y*g.w+f*W+x)*4,r=((y+48)*room.w+x+40)*4;const s=g.data[p+3]?[g.data,p]:[room.data,r];for(let c=0;c<4;c++)o[q+c]=s[0][s[1]+c]}
fs.writeFileSync(process.argv[3],enc({w:W,h:H,data:o}));
