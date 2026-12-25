// The attack's review sheets for one or more units of the rogue family (no dependencies):
//
//   node tools/blender-sprites/rogues/attack_sheets.cjs rogue outlaw assassin trickster
//
// For each unit, in rogues/out/<unit>/:
//   attack_compare.png  for each view (s, se, e, ne, n, nw, w, sw): the OLD strip (rogues/out_before_stab/<unit>/)
//                       above the NEW one, 3x on #3a3a40, a dark bar between the views
//   attack.gif          4x, all eight views in a grid (s se e ne / n nw w sw) playing the new attack
const fs = require("fs"), path = require("path"), zlib = require("zlib"), cp = require("child_process");
const HERE = __dirname, DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], C = 80, K = 3, GAP = 8;
function decode(file){const b=fs.readFileSync(file);let p=8,w,h,ct,bd,idat=[],plte,trns;
 while(p<b.length){const len=b.readUInt32BE(p),type=b.toString("ascii",p+4,p+8),d=b.subarray(p+8,p+8+len);
  if(type==="IHDR"){w=d.readUInt32BE(0);h=d.readUInt32BE(4);bd=d[8];ct=d[9]}else if(type==="IDAT")idat.push(d);else if(type==="PLTE")plte=d;else if(type==="tRNS")trns=d;p+=12+len}
 const raw=zlib.inflateSync(Buffer.concat(idat));const ch={0:1,2:3,3:1,4:2,6:4}[ct];const bpp=ch*(bd/8);const stride=w*bpp;
 const out=Buffer.alloc(w*h*4);let prev=Buffer.alloc(stride);let q=0;
 for(let y=0;y<h;y++){const f=raw[q++];const line=Buffer.from(raw.subarray(q,q+stride));q+=stride;
  for(let i=0;i<stride;i++){const a=i>=bpp?line[i-bpp]:0,bb=prev[i],c=i>=bpp?prev[i-bpp]:0;let v=line[i];
   if(f===1)v+=a;else if(f===2)v+=bb;else if(f===3)v+=(a+bb)>>1;else if(f===4){const pa=Math.abs(bb-c),pb=Math.abs(a-c),pc=Math.abs(a+bb-2*c);v+=(pa<=pb&&pa<=pc)?a:(pb<=pc?bb:c)}line[i]=v&255}
  for(let x=0;x<w;x++){const o=(y*w+x)*4;if(ct===6){line.copy(out,o,x*4,x*4+4)}else if(ct===2){out[o]=line[x*3];out[o+1]=line[x*3+1];out[o+2]=line[x*3+2];out[o+3]=255}else if(ct===3){const i=line[x];out[o]=plte[i*3];out[o+1]=plte[i*3+1];out[o+2]=plte[i*3+2];out[o+3]=trns&&i<trns.length?trns[i]:255}}
  prev=line}
 return {w,h,ct,bd,data:out}}
const TB = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
const crc = (b) => { let c = -1; for (const x of b) c = TB[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
const chunk = (t, d) => { const o = Buffer.alloc(12 + d.length); o.writeUInt32BE(d.length, 0); o.write(t, 4, "ascii"); d.copy(o, 8); o.writeUInt32BE(crc(o.subarray(4, 8 + d.length)), 8 + d.length); return o; };
function writePng(file, w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) Buffer.from(rgba.buffer, rgba.byteOffset + y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1);
  const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 6;
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
}
function blit(dst, W, src, dx, dy, k) {
  for (let y = 0; y < src.h; y++) for (let x = 0; x < src.w; x++) {
    const i = (y * src.w + x) * 4; if (src.data[i + 3] < 128) continue;
    for (let b = 0; b < k; b++) for (let a = 0; a < k; a++) dst.set([src.data[i], src.data[i + 1], src.data[i + 2], 255], ((dy + y * k + b) * W + dx + x * k + a) * 4);
  }
}
for (const unit of process.argv.slice(2)) {
  const now = path.join(HERE, "out", unit), was = path.join(HERE, "out_before_stab", unit);
  // ---- old above new, view by view
  const W = 8 * C * K, rowH = 2 * C * K + GAP, H = DIRS.length * rowH - GAP;
  const img = new Uint8Array(W * H * 4);
  for (let i = 0; i < W * H; i++) img.set([0x3a, 0x3a, 0x40, 255], i * 4);
  DIRS.forEach((d, r) => {
    blit(img, W, decode(path.join(was, `${unit}_${d}_attack.png`)), 0, r * rowH, K);
    blit(img, W, decode(path.join(now, `${unit}_${d}_attack.png`)), 0, r * rowH + C * K, K);
    if (r < DIRS.length - 1) for (let y = 0; y < GAP; y++) for (let x = 0; x < W; x++) img.set([0x1c, 0x1c, 0x20, 255], ((r * rowH + 2 * C * K + y) * W + x) * 4);
  });
  writePng(path.join(now, "attack_compare.png"), W, H, img);
  // ---- the gif: the eight strips under grid names, through the sheets' own gif writer
  fs.mkdirSync(path.join(HERE, "scratch"), { recursive: true });
  const tmp = fs.mkdtempSync(path.join(HERE, "scratch", "atk-"));
  DIRS.forEach((d, i) => fs.copyFileSync(path.join(now, `${unit}_${d}_attack.png`), path.join(tmp, `${unit}_r${Math.floor(i / 4)}_c${i % 4}.png`)));
  cp.execFileSync(process.execPath, [path.join(HERE, "..", "sheets", "gif-all.cjs"), path.join(now, "attack.gif"), `--unit=${unit}`, "--cell=80", "--scale=4",
    "--bg=3a3a40", "--dirs=r0,r1", "--anims=c0,c1,c2,c3", tmp], { stdio: "inherit" });
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`[${unit}] attack_compare.png (${W}x${H}), attack.gif`);
}
