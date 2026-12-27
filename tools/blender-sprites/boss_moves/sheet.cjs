// Every frame of some strips on one sheet, on dark ground:  node sheet.cjs out.png cell cols zoom a.png b.png ...   (CUT=x,y,w,h of a cell)
const { decode } = require("../sheets/briefs/png.cjs"), zlib = require("zlib"), fs = require("fs");
const [, , out, cellS, colsS, zS, ...files] = process.argv, cell = +cellS, cols = +colsS, z = +zS;
const [cx, cy, cw, ch] = (process.env.CUT ?? `0,0,${cell},${cell}`).split(",").map(Number);
const fr = files.flatMap((f) => { const a = decode(f); return [...Array(a.w / cell)].map((_, i) => [a, i * cell]); });
const W = cols * cw * z, H = Math.ceil(fr.length / cols) * ch * z, o = Buffer.alloc((W * 4 + 1) * H);
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
  const f = fr[Math.floor(y / (ch * z)) * cols + Math.floor(x / (cw * z))], p = y * (W * 4 + 1) + 1 + x * 4;
  const px = cx + (Math.floor(x / z) % cw), py = cy + (Math.floor(y / z) % ch), q = f && (py * f[0].w + f[1] + px) * 4;
  const on = f && f[0].data[q + 3] > 0, g = py === +(process.env.GROUND ?? -1);
  for (let c = 0; c < 3; c++) o[p + c] = on ? f[0].data[q + c] : g ? 90 : [58, 58, 64][c] + (px === 0 ? 12 : 0);
  o[p + 3] = 255;
}
const crc = (b) => { let c = ~0; for (const v of b) { c ^= v; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); } return ~c >>> 0; };
const part = (t, d) => { const h = Buffer.alloc(8), e = Buffer.alloc(4); h.writeUInt32BE(d.length); h.write(t, 4); e.writeUInt32BE(crc(Buffer.concat([h.subarray(4), d]))); return Buffer.concat([h, d, e]); };
const ih = Buffer.alloc(13); ih.writeUInt32BE(W); ih.writeUInt32BE(H, 4); ih[8] = 8; ih[9] = 6;
fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part("IHDR", ih), part("IDAT", zlib.deflateSync(o)), part("IEND", Buffer.alloc(0))]));
console.log(out, W, H);
