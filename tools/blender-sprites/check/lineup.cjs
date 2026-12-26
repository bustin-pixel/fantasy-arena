// Creatures side by side on one ground line, without a browser: node lineup.cjs <out.png> <scale> <id> <id> ...   (se view)
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const { decode } = require("../sheets/briefs/png.cjs");
const root = path.join(__dirname, "../../../public/sprites/pixel/");
const manifest = JSON.parse(fs.readFileSync(root + "manifest.json"));
const units = manifest.units || manifest;
const [, , out, sc, ...ids] = process.argv, S = +sc, UP = 142, DOWN = 14, GAP = 10, BG = [0x4a, 0x4a, 0x3c];
const pics = ids.map((id) => { const m = units[id], a = decode(root + m.still.se), feet = m.anchor ? m.anchor[1] : 72; let l = a.w, r = 0; for (let y = 0; y < a.h; y++) for (let x = 0; x < a.w; x++) if (a.data[(y * a.w + x) * 4 + 3]) { l = Math.min(l, x); r = Math.max(r, x); } return { a, feet, l, r }; });
const W = pics.reduce((n, p) => n + p.r - p.l + 1 + GAP, GAP), H = UP + DOWN, px = Buffer.alloc(W * H * 3); for (let i = 0; i < px.length; i++) px[i] = BG[i % 3];
let at = GAP; for (const { a, feet, l, r } of pics) { for (let y = 0; y < a.h; y++) for (let x = l; x <= r; x++) { const s = (y * a.w + x) * 4, Y = y - feet + UP; if (a.data[s + 3] && Y >= 0 && Y < H) a.data.copy(px, (Y * W + at + x - l) * 3, s, s + 3); } at += r - l + 1 + GAP; }
const w = W * S, h = H * S, raw = Buffer.alloc((w * 3 + 1) * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) px.copy(raw, y * (w * 3 + 1) + 1 + x * 3, (Math.floor(y / S) * W + Math.floor(x / S)) * 3, (Math.floor(y / S) * W + Math.floor(x / S)) * 3 + 3);
const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t), d]), n = Buffer.alloc(4), c = Buffer.alloc(4); n.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(b)); return Buffer.concat([n, b, c]); };
const hd = Buffer.alloc(13); hd.writeUInt32BE(w, 0); hd.writeUInt32BE(h, 4); hd[8] = 8; hd[9] = 2;
fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", hd), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))])); console.log(out, w, h);
