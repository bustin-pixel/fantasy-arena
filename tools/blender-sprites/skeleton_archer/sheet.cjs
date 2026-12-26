// Review helper: tile PNGs (or crops) in a grid on a flat background, enlarged with hard pixels.
//   node sheet.cjs <out.png> <scale> <bg hex> <cols> <in.png>[:x0,y0,x1,y1] ...
const fs = require("fs"), zlib = require("zlib");
const { decode } = require(process.env.TEMP + "/png.cjs");
function crc32(buf) { let c, crc = ~0; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 0xff; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; } return ~crc >>> 0; }
function chunk(type, data) { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); }
function encode(w, h, rgba) { const raw = Buffer.alloc((w * 4 + 1) * h); for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); } const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 6; return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]); }
const [out, sc, bgh, colsS, ...ins] = process.argv.slice(2);
const S = Number(sc), COLS = Number(colsS), bg = bgh.match(/../g).map((h) => parseInt(h, 16));
const tiles = ins.map((a) => { const m = a.match(/^(.*?)(?::(\d+),(\d+),(\d+),(\d+))?$/); const im = decode(m[1]); const r = m[2] !== undefined ? [+m[2], +m[3], +m[4], +m[5]] : [0, 0, im.w, im.h]; return { im, r }; });
const tw = Math.max(...tiles.map((t) => (t.r[2] - t.r[0]) * S)), th = Math.max(...tiles.map((t) => (t.r[3] - t.r[1]) * S));
const rows = Math.ceil(tiles.length / COLS), W = tw * COLS, H = th * rows;
const buf = Buffer.alloc(W * H * 4);
for (let i = 0; i < W * H; i++) { buf[i * 4] = bg[0]; buf[i * 4 + 1] = bg[1]; buf[i * 4 + 2] = bg[2]; buf[i * 4 + 3] = 255; }
tiles.forEach(({ im, r }, i) => { const ox = (i % COLS) * tw, oy = Math.floor(i / COLS) * th;
  for (let y = r[1]; y < r[3]; y++) for (let x = r[0]; x < r[2]; x++) { const p = (y * im.w + x) * 4, a = im.data[p + 3] / 255; if (!a) continue; for (let dy = 0; dy < S; dy++) for (let dx = 0; dx < S; dx++) { const q = ((oy + (y - r[1]) * S + dy) * W + ox + (x - r[0]) * S + dx) * 4; for (let k = 0; k < 3; k++) buf[q + k] = Math.round(im.data[p + k] * a + bg[k] * (1 - a)); } } });
fs.writeFileSync(out, encode(W, H, buf));
console.log(out, W + "x" + H);
