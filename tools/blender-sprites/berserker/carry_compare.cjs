// out/carry_compare.png: BEFORE (out_before_carry) above AFTER (out).
// Each block: the eight stills at 4x; then walk frame 2 and attack frames 0-3, for se and for w, at 4x.
// Under both: the same cells at 1x, before above after. Reads the PNGs only.
const fs = require('fs'), zlib = require('zlib'), path = require('path');
const { decode } = require(process.env.TEMP + '/png.cjs');
const U = 'berserker', DIRS = ['s', 'se', 'e', 'ne', 'n', 'nw', 'w', 'sw'];
const cells = dir => {
  const im = f => decode(path.join(__dirname, dir, f));
  const r1 = DIRS.map(d => [im(`${U}_${d}.png`), 0]);
  const r2 = [];
  for (const d of ['se', 'w']) { r2.push([im(`${U}_${d}_walk.png`), 2]); for (let f = 0; f < 4; f++) r2.push([im(`${U}_${d}_attack.png`), f]); }
  return [r1, r2];
};
const K = 4, COLS = 10, W = COLS * 80 * K, BAR = 12;
const H = 4 * 80 * K + 3 * BAR + 2 * 80;
const out = Buffer.alloc(W * H * 4);
const fill = (x0, y0, w, h, c) => { for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) { const i = (y * W + x) * 4; out[i] = c[0]; out[i + 1] = c[1]; out[i + 2] = c[2]; out[i + 3] = 255; } };
const blit = (im, c, x0, y0, k) => { for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) { const i = (y * im.w + c * 80 + x) * 4; if (!im.data[i + 3]) continue; fill(x0 + x * k, y0 + y * k, k, k, [im.data[i], im.data[i + 1], im.data[i + 2]]); } };
const DARK = [0x38, 0x38, 0x40], SAND = [0xb3, 0x9b, 0x6d], RED = [0x9a, 0x2b, 0x2b], GREEN = [0x3f, 0x8f, 0x4f];
let y = 0;
for (const [dir, bg, bar] of [['out_before_carry', DARK, RED], ['out', DARK, GREEN]]) {
  fill(0, y, W, BAR, bar); y += BAR;                       // red bar = before, green bar = after
  for (const row of cells(dir)) { fill(0, y, W, 80 * K, bg); row.forEach(([im, c], n) => blit(im, c, n * 80 * K, y, K)); y += 80 * K; }
}
fill(0, y, W, BAR, [0, 0, 0]); y += BAR;
for (const dir of ['out_before_carry', 'out']) {            // 1x: before above after, on sand
  fill(0, y, W, 80, SAND); const [r1, r2] = cells(dir); [...r1, ...r2].forEach(([im, c], n) => blit(im, c, n * 80, y, 1)); y += 80;
}
// ---- PNG out
const crc = b => { let c, t = crc.t || (crc.t = Array.from({ length: 256 }, (_, n) => { c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; })); c = 0xffffffff; for (const v of b) c = t[(c ^ v) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (t, d) => { const l = Buffer.alloc(4); l.writeUInt32BE(d.length); const td = Buffer.concat([Buffer.from(t), d]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]); };
const raw = Buffer.alloc((W * 4 + 1) * H); for (let r = 0; r < H; r++) out.copy(raw, r * (W * 4 + 1) + 1, r * W * 4, (r + 1) * W * 4);
const ih = Buffer.alloc(13); ih.writeUInt32BE(W, 0); ih.writeUInt32BE(H, 4); ih[8] = 8; ih[9] = 6;
fs.writeFileSync(path.join(__dirname, 'out', 'carry_compare.png'), Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ih), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]));
console.log('carry_compare.png', W + 'x' + H);
