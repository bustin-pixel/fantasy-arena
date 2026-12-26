// After `run.sh apex_beast`: in the ne walk the corner of its mouth went missing for one frame (2) of the loop. Two pixels.
const { decode } = require("../sheets/briefs/png.cjs"); const fs = require("fs"), path = require("path"), zlib = require("zlib");
const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t), d]), n = Buffer.alloc(4), c = Buffer.alloc(4); n.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(b)); return Buffer.concat([n, b, c]); };
function encode(w, h, px) { const hd = Buffer.alloc(13); hd.writeUInt32BE(w, 0); hd.writeUInt32BE(h, 4); hd[8] = 8; hd[9] = 6; const raw = Buffer.alloc((w * 4 + 1) * h); for (let y = 0; y < h; y++) px.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", hd), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]); }
const f = path.join(__dirname, "out/apex_beast/apex_beast_ne_walk.png"), a = decode(f), at = (fr, x, y) => (y * a.w + fr * 112 + x) * 4;
let red; for (let y = 0; y < 112 && !red; y++) for (let x = 0; x < 112; x++) { const p = at(1, x, y), [r, g, b, A] = a.data.subarray(p, p + 4); if (A && r > 70 && r > g * 1.9 && r > b * 1.9 && g < 60) { red = [r, g, b, 255]; console.log("frame 1 red at", x, y); break; } }
for (const [x, y] of [[56 + 25, 20 + 25], [56 + 25, 20 + 26]]) { console.log("was", ...a.data.subarray(at(2, x, y), at(2, x, y) + 4)); Buffer.from(red).copy(a.data, at(2, x, y)); }
fs.writeFileSync(f, encode(a.w, a.h, a.data));
