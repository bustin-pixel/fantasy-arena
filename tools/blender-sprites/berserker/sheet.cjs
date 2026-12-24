// Review-sheet helper: node sheet.cjs <out.png> [--scale=4] [--bg=3a3a40] [--crop=x0,y0,x1,y1] <row1a.png,row1b.png> <row2...>
// Each positional arg is one row: comma-separated PNGs laid left to right. Hard pixels.
const fs = require("fs"), zlib = require("zlib");
const { decode } = require(process.env.TEMP + "/png.cjs");
const argv = process.argv.slice(2);
const opt = (n, d) => { const a = argv.find((x) => x.startsWith("--" + n + "=")); return a ? a.slice(n.length + 3) : d; };
const [out, ...rows] = argv.filter((a) => !a.startsWith("--"));
const S = Number(opt("scale", 4));
const bgs = opt("bg", "3a3a40").split(",").map((h) => h.match(/../g).map((x) => parseInt(x, 16)));
const imgs = rows.map((r) => r.split(",").map((f) => decode(f)));
const rowW = imgs.map((r) => r.reduce((a, i) => a + i.w, 0)), rowH = imgs.map((r) => Math.max(...r.map((i) => i.h)));
const W = Math.max(...rowW) * S, H = rowH.reduce((a, b) => a + b, 0) * S * bgs.length;
const buf = Buffer.alloc(W * H * 4);
let y0 = 0;
for (const bg of bgs) {
  for (let ri = 0; ri < imgs.length; ri++) {
    for (let y = 0; y < rowH[ri] * S; y++) for (let x = 0; x < W; x++) { const o = ((y0 + y) * W + x) * 4; buf[o] = bg[0]; buf[o + 1] = bg[1]; buf[o + 2] = bg[2]; buf[o + 3] = 255; }
    let x0 = 0;
    for (const im of imgs[ri]) {
      for (let y = 0; y < im.h; y++) for (let x = 0; x < im.w; x++) {
        const s = (y * im.w + x) * 4; if (im.data[s + 3] < 128) continue;
        for (let dy = 0; dy < S; dy++) for (let dx = 0; dx < S; dx++) { const o = ((y0 + y * S + dy) * W + x0 + x * S + dx) * 4; buf[o] = im.data[s]; buf[o + 1] = im.data[s + 1]; buf[o + 2] = im.data[s + 2]; }
      }
      x0 += im.w * S;
    }
    y0 += rowH[ri] * S;
  }
}
function crc(b) { let c, t = crc.t || (crc.t = Array.from({ length: 256 }, (_, n) => { c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; })); c = 0xffffffff; for (const x of b) c = t[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function chunk(t, d) { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); }
const raw = Buffer.alloc((W * 4 + 1) * H);
for (let y = 0; y < H; y++) { raw[y * (W * 4 + 1)] = 0; buf.copy(raw, y * (W * 4 + 1) + 1, y * W * 4, (y + 1) * W * 4); }
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 6;
fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
console.log(out, W + "x" + H);
