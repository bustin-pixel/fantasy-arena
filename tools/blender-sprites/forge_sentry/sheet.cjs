// review sheets (used for vault_imp and vault_wisp). Hard pixels, any scale.
//   node sheet.cjs grid <out.png> <scale> <bg,bg> <cols> [--crop=x,y,w,h] <png[@all|@0,3,5]>...
//   node sheet.cjs floors <out.png> <id> <dir>          the eight stills at 2x on the vault's three floors
//   node sheet.cjs clips <out.png> <id> <dir> <anim> <scale> <bg> [crop]   eight views x eight frames of one clip
const fs = require("fs"), zlib = require("zlib"), path = require("path");
const { decode } = require("../sheets/briefs/png.cjs");
const T = (() => { const t = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
const crc = b => { let c = ~0; for (const v of b) c = T[(c ^ v) & 255] ^ (c >>> 8); return (~c) >>> 0; };
const ch = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
function encode(W, H, px) { const raw = Buffer.alloc((W * 4 + 1) * H); for (let y = 0; y < H; y++) { raw[y * (W * 4 + 1)] = 0; px.copy(raw, y * (W * 4 + 1) + 1, y * W * 4, (y + 1) * W * 4); }
  const ih = Buffer.alloc(13); ih.writeUInt32BE(W, 0); ih.writeUInt32BE(H, 4); ih[8] = 8; ih[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), ch("IHDR", ih), ch("IDAT", zlib.deflateSync(raw)), ch("IEND", Buffer.alloc(0))]); }
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], FLOORS = "303040,202020,503020,706040";
function grid(out, S, bgs, cols, items, gap = 0) {
  const w = items[0].w + gap, h = items[0].h + gap, rows = Math.ceil(items.length / cols);
  const W = w * cols * S, H1 = h * rows * S, H = H1 * bgs.length, px = Buffer.alloc(W * H * 4);
  bgs.forEach((bg, b) => { const c = bg.match(/../g).map(v => parseInt(v, 16));
    for (let i = b * H1 * W; i < (b + 1) * H1 * W; i++) { px[i * 4] = c[0]; px[i * 4 + 1] = c[1]; px[i * 4 + 2] = c[2]; px[i * 4 + 3] = 255; }
    items.forEach((it, k) => { const ox = (k % cols) * w, oy = Math.floor(k / cols) * h;
      for (let y = 0; y < it.h; y++) for (let x = 0; x < it.w; x++) { const p = ((y + it.y0) * it.im.w + it.x0 + x) * 4; if (!it.im.data[p + 3]) continue;
        for (let sy = 0; sy < S; sy++) for (let sx = 0; sx < S; sx++) { const o = ((b * H1 + (oy + y) * S + sy) * W + (ox + x) * S + sx) * 4; px[o] = it.im.data[p]; px[o + 1] = it.im.data[p + 1]; px[o + 2] = it.im.data[p + 2]; } } }); });
  fs.writeFileSync(out, encode(W, H, px)); console.log(out, W + "x" + H); }
function items(files, crop) { const o = []; for (const f of files) { const [p, spec] = f.split("@"), im = decode(p), c = im.h, k = crop || [0, 0, c, c];
  const fr = spec === undefined ? [0] : spec === "all" ? [...Array(im.w / c).keys()] : spec.split(",").map(Number);
  for (const n of fr) o.push({ im, x0: n * c + k[0], y0: k[1], w: k[2], h: k[3] }); } return o; }
module.exports = { encode, decode, grid, items, DIRS, FLOORS };
if (require.main === module) { const [cmd, ...a] = process.argv.slice(2);
  if (cmd === "grid") { const cr = a.find(v => v.startsWith("--crop=")), b = a.filter(v => !v.startsWith("--")); grid(b[0], +b[1], b[2].split(","), +b[3], items(b.slice(4), cr && cr.slice(7).split(",").map(Number)), 1); }
  if (cmd === "floors") { const [out, id, dir] = a; grid(out, 2, FLOORS.split(","), 8, items(DIRS.map(d => path.join(dir, `${id}_${d}.png`)))); }
  if (cmd === "clips") { const [out, id, dir, an, s, bg, cr] = a; grid(out, +s, [bg], 8, items(DIRS.map(d => path.join(dir, `${id}_${d}_${an}.png@all`)), cr && cr.split(",").map(Number)), 1); }
}
