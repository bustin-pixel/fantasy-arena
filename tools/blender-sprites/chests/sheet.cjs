// node tools/blender-sprites/chests/sheet.cjs  -> out/chests.png (labelled), out/chests.gif (opening), out/lineup.png
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/pixel/blender");
function decode(file) { const b = fs.readFileSync(file); let p = 8, w, h; const id = [];
  while (p < b.length) { const n = b.readUInt32BE(p), t = b.toString("ascii", p + 4, p + 8), d = b.subarray(p + 8, p + 8 + n);
    if (t === "IHDR") { w = d.readUInt32BE(0); h = d.readUInt32BE(4); if (d[8] !== 8 || d[9] !== 6) throw new Error("not RGBA8: " + file); } else if (t === "IDAT") id.push(d); p += 12 + n; }
  const r = zlib.inflateSync(Buffer.concat(id)), s = w * 4, o = Buffer.alloc(s * h);
  for (let y = 0; y < h; y++) { const f = r[y * (s + 1)]; for (let x = 0; x < s; x++) { const v = r[y * (s + 1) + 1 + x], a = x > 3 ? o[y * s + x - 4] : 0, u = y ? o[(y - 1) * s + x] : 0, c = x > 3 && y ? o[(y - 1) * s + x - 4] : 0;
    let q = 0; if (f === 1) q = a; else if (f === 2) q = u; else if (f === 3) q = (a + u) >> 1; else if (f === 4) { const k = a + u - c, pa = Math.abs(k - a), pb = Math.abs(k - u), pc = Math.abs(k - c); q = pa <= pb && pa <= pc ? a : pb <= pc ? u : c; } o[y * s + x] = v + q; } }
  return { w, h, data: o }; }
const crcT = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0 >>> 0; for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };
const chunk = (t, d) => { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length); b.write(t, 4, "ascii"); d.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, 8 + d.length)), 8 + d.length); return b; };
function png(f, c) { const raw = Buffer.alloc((c.w * 3 + 1) * c.h); for (let y = 0; y < c.h; y++) c.px.copy(raw, y * (c.w * 3 + 1) + 1, y * c.w * 3, (y + 1) * c.w * 3);
  const i = Buffer.alloc(13); i.writeUInt32BE(c.w); i.writeUInt32BE(c.h, 4); i[8] = 8; i[9] = 2;
  fs.writeFileSync(f, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", i), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))])); }
const hx = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
const canvas = (w, h, bg) => { const c = { w, h, px: Buffer.alloc(w * h * 3) }; rect(c, 0, 0, w, h, bg); return c; };
function rect(c, x, y, w, h, col) { const [r, g, b] = hx(col); for (let j = Math.max(0, y); j < Math.min(c.h, y + h); j++) for (let i = Math.max(0, x); i < Math.min(c.w, x + w); i++) { const q = (j * c.w + i) * 3; c.px[q] = r; c.px[q + 1] = g; c.px[q + 2] = b; } }
// blit a region of an image (sx, sy, sw, sh) at (dx, dy), S times bigger, hard pixels
function blit(c, im, sx, sy, sw, sh, dx, dy, S) { for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) { const p = ((sy + y) * im.w + sx + x) * 4; if (!im.data[p + 3]) continue;
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const X = dx + x * S + i, Y = dy + y * S + j; if (X < 0 || Y < 0 || X >= c.w || Y >= c.h) continue; const q = (Y * c.w + X) * 3; im.data.copy(c.px, q, p, p + 3); } } }
// the ground shadow the game draws under things: a flat ellipse, in whole art pixels
function shadow(c, cx, cy, rx, ry, S, col) { for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) if ((x / (rx + 0.5)) ** 2 + (y / (ry + 0.5)) ** 2 <= 1) rect(c, cx + x * S, cy + y * S, S, S, col); }
const F = { A: "01110 10001 10001 11111 10001 10001 10001", B: "11110 10001 10001 11110 10001 10001 11110", C: "01111 10000 10000 10000 10000 10000 01111", D: "11110 10001 10001 10001 10001 10001 11110", E: "11111 10000 10000 11110 10000 10000 11111", H: "10001 10001 10001 11111 10001 10001 10001", I: "111 010 010 010 010 010 111", L: "10000 10000 10000 10000 10000 10000 11111", N: "10001 11001 10101 10101 10011 10001 10001", O: "01110 10001 10001 10001 10001 10001 01110", Q: "01110 10001 10001 10001 10101 10010 01101", R: "11110 10001 10001 11110 10100 10010 10001", U: "10001 10001 10001 10001 10001 10001 01110", Y: "10001 10001 01010 00100 00100 00100 00100", 1: "010 110 010 010 010 010 111", 2: "01110 10001 00001 00110 01000 10000 11111", 3: "11110 00001 00001 01110 00001 00001 11110", " ": "000 000 000 000 000 000 000" };
function text(c, s, x, y, S, col) { for (const ch of s) { const g = F[ch].split(" "); g.forEach((r, j) => [...r].forEach((v, i) => v === "1" && rect(c, x + i * S, y + j * S, S, S, col))); x += (g[0].length + 1) * S; } return x; }
// frames: [{ c: canvas, dl: hundredths of a second }] -> a looping GIF, one shared palette
function gif(file, frames) {
  const pal = new Map(), ix = frames.map(({ c }) => { const o = Buffer.alloc(c.w * c.h); for (let i = 0; i < o.length; i++) { const k = c.px.readUIntBE(i * 3, 3); if (!pal.has(k)) pal.set(k, pal.size); o[i] = pal.get(k); } return o; });
  if (pal.size > 256) throw new Error("too many colours " + pal.size);
  const lzw = px => { const out = []; let cur = 0, nb = 0, size = 9, next = 258, dict = new Map(); const put = v => { cur |= v << nb; nb += size; while (nb >= 8) { out.push(cur & 255); cur >>>= 8; nb -= 8; } }; put(256); let p = px[0];
    for (let i = 1; i < px.length; i++) { const k = p * 256 + px[i]; const e = dict.get(k); if (e !== undefined) { p = e; continue; } put(p); if (next < 4096) { dict.set(k, next++); if (next - 1 === 1 << size && size < 12) size++; } else { put(256); dict = new Map(); next = 258; size = 9; } p = px[i]; } put(p); put(257); if (nb) out.push(cur & 255); return Buffer.from(out); };
  const { w, h } = frames[0].c, u16 = v => [v & 255, v >> 8], ct = Buffer.alloc(768); [...pal.keys()].forEach((k, i) => ct.writeUIntBE(k, i * 3, 3));
  const parts = [Buffer.from("GIF89a"), Buffer.from([...u16(w), ...u16(h), 0xf7, 0, 0]), ct, Buffer.from([0x21, 0xff, 11, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0])];
  frames.forEach(({ dl }, i) => { parts.push(Buffer.from([0x21, 0xf9, 4, 4, ...u16(dl), 0, 0, 0x2c, 0, 0, 0, 0, ...u16(w), ...u16(h), 0, 8])); const d = lzw(ix[i]); for (let p = 0; p < d.length; p += 255) { const s = d.subarray(p, p + 255); parts.push(Buffer.from([s.length]), s); } parts.push(Buffer.from([0])); });
  parts.push(Buffer.from([0x3b])); fs.writeFileSync(file, Buffer.concat(parts)); console.log(path.basename(file), w + "x" + h, frames.length, "frames", pal.size, "colours", Math.round(fs.statSync(file).size / 1024) + " KB"); }
module.exports = { decode, png, canvas, rect, blit, shadow, text, gif };
if (require.main !== module) return;
const BG = "3a3a40", SH = "2c2c32", D = [["ironbound", "1", "IRONBOUND"], ["reliquary", "2", "RELIQUARY"], ["bonebound", "3", "BONEBOUND"]];
const im = D.map(d => decode(path.join(O, d[0] + "_open.png")));
// crop of a cell: 58 wide from x 12, 58 tall from row 18
const CX = 12, CY = 18, CW = 58, CH = 58;
{ const S = 8, L = 76, c = canvas(CW * S * 2 + 40, (CH * S + L) * 3 + 20, BG);
  D.forEach((d, k) => { const y = 10 + k * (CH * S + L); rect(c, 0, y + (k ? 0 : 0), c.w, 2, k ? "55555e" : BG); let x = text(c, d[1], 24, y + 20, 7, "e7c590"); text(c, d[2], x + 18, y + 24, 6, "d9d9de");
    [0, 7].forEach((f, i) => { const x0 = 12 + i * (CW * S + 16), y0 = y + L; shadow(c, x0 + 29 * S, y0 + 50 * S, 25, 5, S, SH); blit(c, im[k], f * 80 + CX, CY, CW, CH, x0, y0, S); }); });
  png(path.join(O, "chests.png"), c); }
{ const S = 5, who = [["knight_se", 0], [0], ["archer_se", 0], [1], ["necromancer_se", 0], [2], ["skeleton_se", 0]], cw = 46, c = canvas(who.length * cw * S + 20, 72 * S, BG);
  who.forEach((w, i) => { const isC = typeof w[0] === "number", m = isC ? im[w[0]] : decode(path.join(G, w[0] + ".png")), x0 = 10 + i * cw * S - (80 - cw) / 2 * S;
    shadow(c, x0 + 40 * S, 62 * S + (isC ? -6 * S : 0), isC ? 24 : 13, isC ? 5 : 3, S, SH); blit(c, m, 0, 8, 80, 72, x0, 0 - 2 * S, S); });
  png(path.join(O, "lineup.png"), c); }
// GIF
{ const S = 6, seq = [[0, 110], [1, 5], [2, 5], [1, 5], [2, 5], [0, 4], [3, 7], [4, 6], [5, 6], [6, 7], [7, 170]];
  const frames = seq.map(([f, dl]) => { const c = canvas(CW * S * 3 + 24, CH * S + 70, BG); D.forEach((d, k) => { const x0 = 6 + k * (CW * S + 6), y0 = 64; text(c, d[1], x0 + CW * S / 2 - 12, 14, 6, "e7c590"); shadow(c, x0 + 29 * S, y0 + 50 * S, 25, 5, S, SH); blit(c, im[k], f * 80 + CX, CY, CW, CH, x0, y0, S); }); return { c, dl }; });
  gif(path.join(O, "chests.gif"), frames); }
