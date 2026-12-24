// round2_compare.png: the eight stills of round 1 (out_r1) above the eight of round 2 (out), 4x on dark, with the
// current game sprite's se and ne at the left end of each row.   node round2.cjs
const fs = require("fs"), zlib = require("zlib"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
function crc32(buf) { let c, crc = ~0; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 0xff; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; } return ~crc >>> 0; }
function chunk(type, data) { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td)); return Buffer.concat([len, td, crc]); }
function encode(w, h, rgba) { const raw = Buffer.alloc((w * 4 + 1) * h); for (let y = 0; y < h; y++) rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 6; return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]); }
const PIX = path.join(__dirname, "..", "..", "..", "public", "sprites", "pixel");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], S = 4, CW = 64, CH = 64, X0 = 8, Y0 = 12, BG = [0x3a, 0x3a, 0x40];
const rows = ["out_r1", "out"].map((d) => [path.join(PIX, "skeleton_se.png"), path.join(PIX, "skeleton_ne.png")].concat(DIRS.map((v) => path.join(__dirname, d, `skeleton_${v}.png`))));
const W = 10 * CW * S, H = 2 * CH * S, buf = Buffer.alloc(W * H * 4);
for (let i = 0; i < W * H; i++) { buf[i * 4] = BG[0]; buf[i * 4 + 1] = BG[1]; buf[i * 4 + 2] = BG[2]; buf[i * 4 + 3] = 255; }
rows.forEach((row, r) => row.forEach((file, c) => { const im = decode(file); for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { const p = ((Y0 + y) * im.w + X0 + x) * 4; if (!im.data[p + 3]) continue; for (let dy = 0; dy < S; dy++) for (let dx = 0; dx < S; dx++) { const q = ((r * CH * S + y * S + dy) * W + (c * CW + x) * S + dx) * 4; buf[q] = im.data[p]; buf[q + 1] = im.data[p + 1]; buf[q + 2] = im.data[p + 2]; } } }));
for (let y = 0; y < H; y++) for (const xx of [2 * CW * S - 2, 2 * CW * S - 1]) { const q = (y * W + xx) * 4; buf[q] = buf[q + 1] = buf[q + 2] = 0x60; }
fs.writeFileSync(path.join(__dirname, "out", "round2_compare.png"), encode(W, H, buf));
console.log("round2_compare.png", W + "x" + H);
