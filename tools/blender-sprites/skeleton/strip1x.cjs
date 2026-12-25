// Game-size check: the current strips above the new ones, at 1x and 2x, on the dark and the sand floor.
//   node strip1x.cjs <out.png> <dir> [<dir> ...]     (reads ../../../public/sprites/pixel and ./out)
const fs = require("fs"), zlib = require("zlib"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
function crc32(buf) { let c, crc = ~0; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 0xff; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; } return ~crc >>> 0; }
function chunk(type, data) { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); }
function encode(w, h, rgba) { const raw = Buffer.alloc((w * 4 + 1) * h); for (let y = 0; y < h; y++) rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 6; return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]); }
const [out, ...dirs] = process.argv.slice(2);
const PIX = path.join(__dirname, "..", "..", "..", "public", "sprites", "pixel"), NEW = path.join(__dirname, "out");
const ANIMS = ["idle", "walk", "attack", "death"], S = Number(process.env.SCALE || 1), CW = 56, CH = 60, X0 = 12, Y0 = 16;
const rows = [];
for (const d of dirs) for (const a of ANIMS) for (const src of [PIX, NEW]) { const f = path.join(src, `skeleton_${d}_${a}.png`); if (fs.existsSync(f)) rows.push(decode(f)); }
const BGS = [[0x3a, 0x3a, 0x40], [0xb3, 0x9a, 0x6e]];
const W = 8 * CW * S * 2, H = rows.length * CH * S, buf = Buffer.alloc(W * H * 4);
rows.forEach((im, r) => { for (let b = 0; b < 2; b++) for (let f = 0; f < 8; f++) for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { const sx = f * 80 + X0 + x, sy = Y0 + y, p = (sy * im.w + sx) * 4, a = im.data[p + 3] / 255; for (let dy = 0; dy < S; dy++) for (let dx = 0; dx < S; dx++) { const q = ((r * CH * S + y * S + dy) * W + (b * 8 * CW + f * CW + x) * S + dx) * 4; for (let k = 0; k < 3; k++) buf[q + k] = Math.round(im.data[p + k] * a + BGS[b][k] * (1 - a)); buf[q + 3] = 255; } } });
fs.writeFileSync(out, encode(W, H, buf));
console.log(out, W + "x" + H, rows.length + " rows");
