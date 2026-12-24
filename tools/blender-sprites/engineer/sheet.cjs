// node sheet.cjs <out.png> <scale> <bg hex> <file|/|file@x,y,w,h> ...   ("NL" starts a new row)
// Review-sheet helper: lays PNGs out in rows on a flat background, enlarged with hard pixels.
const fs = require("fs"), zlib = require("zlib");
const { decode } = require(process.env.TEMP + "/png.cjs");
const [out, scaleS, bgS, ...items] = process.argv.slice(2);
const S = Number(scaleS), bg = bgS.match(/../g).map((h) => parseInt(h, 16));
const rows = [[]];
for (const it of items) {
  if (it === "NL") { rows.push([]); continue; }
  const [file, crop] = it.split("@");
  const im = decode(file);
  let x = 0, y = 0, w = im.w, h = im.h;
  if (crop) [x, y, w, h] = crop.split(",").map(Number);
  rows[rows.length - 1].push({ im, x, y, w, h });
}
const W = Math.max(...rows.map((r) => r.reduce((a, c) => a + c.w, 0))) * S;
const H = rows.reduce((a, r) => a + Math.max(0, ...r.map((c) => c.h)), 0) * S;
const px = Buffer.alloc(W * H * 4);
for (let i = 0; i < W * H; i++) { px[i * 4] = bg[0]; px[i * 4 + 1] = bg[1]; px[i * 4 + 2] = bg[2]; px[i * 4 + 3] = 255; }
let oy = 0;
for (const r of rows) {
  let ox = 0;
  for (const c of r) {
    for (let j = 0; j < c.h; j++) for (let i = 0; i < c.w; i++) {
      const s = ((c.y + j) * c.im.w + c.x + i) * 4;
      if (c.im.data[s + 3] < 128) continue;
      for (let dj = 0; dj < S; dj++) for (let di = 0; di < S; di++) {
        const d = (((oy + j) * S + dj) * W + (ox + i) * S + di) * 4;
        px[d] = c.im.data[s]; px[d + 1] = c.im.data[s + 1]; px[d + 2] = c.im.data[s + 2];
      }
    }
    ox += c.w;
  }
  oy += Math.max(0, ...r.map((c) => c.h));
}
const crcT = (() => { const t = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc = (b) => { let c = 0xffffffff; for (const x of b) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
const ih = Buffer.alloc(13); ih.writeUInt32BE(W, 0); ih.writeUInt32BE(H, 4); ih[8] = 8; ih[9] = 6;
const raw = Buffer.alloc((W * 4 + 1) * H);
for (let y = 0; y < H; y++) px.copy(raw, y * (W * 4 + 1) + 1, y * W * 4, (y + 1) * W * 4);
fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
console.log(out, W + "x" + H);
