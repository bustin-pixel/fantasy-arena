// node roomsheet.cjs <dungeon> [WxH] [cols] : its four rooms with a band standing in each, named -> show/rooms/<dungeon>_rooms[_WxH].png
const fs=require("fs"),path=require("path"),{enc,blank,put}=require("../grubbins/png.cjs"),W_=require("./walk.cjs");const [d,...r]=process.argv.slice(2),size=r.find(a=>/x/.test(a)),cols=+(r.find(a=>/^\d$/.test(a))||2),HD=26;
const S=["","2","3","4"].map(n=>W_.scene(d+n,[...(size?[size]:[]),"still:0","shut"])),W=S[0].W,H=S[0].H,g=8,o=blank((W+g)*cols-g,(H+HD+g)*Math.ceil(4/cols)-g);for(let i=0;i<o.w*o.h;i++)o.data.set([11,9,13,255],i*4);
S.forEach((s,i)=>{const X=(i%cols)*(W+g),Y=(i/cols|0)*(H+HD+g);s.text(o,s.title,X+((W-s.width(s.title,2))>>1),Y+6,"#d8c9a0",2);put(o,s.arrive(1610).o,X,Y+HD)});
const out=path.join(__dirname,"show/rooms");fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,d+"_rooms"+(size?"_"+size:"")+".png"),enc(o));console.log(d,o.w+"x"+o.h);
