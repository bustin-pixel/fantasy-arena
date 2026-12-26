// node wide.cjs [pack] : stitches out/_w0..8.png -> out/wide.png, checks the approved middle. With "pack" (after "bash wide.sh all") it writes the
// game's copy: wide.png 735 x 230 (the room1 picture starts at 270,60) and wide_flames.png, the 3 other lamp phases one under the other, only what differs
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("./png.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/shop/counter"), HALF = 270, UP = 60, KEEP = 12;
const stitch = s => { const p = Array.from({ length: 9 }, (_, i) => K.decode(path.join(O, `_w${i}${s}.png`))), m = blank(p.reduce((a, i) => a + i.w, 0), p[0].h); let x = 0; for (const i of p) { put(m, i, x, 0); x += i.w; } return m; };
const w = stitch(""), room = K.decode(path.join(O, "room1.png")); let bad = 0, first = "", box = [999, 999, -1, -1];
for (let y = KEEP; y < room.h; y++) for (let x = 0; x < room.w; x++) if (w.data.readUInt32BE(((y + UP) * w.w + x + HALF) * 4) !== room.data.readUInt32BE((y * room.w + x) * 4)) { bad++; box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)]; }
// what is left is the odd outline pixel in the first and last column: the approved picture wins
if (bad > 60) console.log("TOO MANY: something new is lighting or shading the middle"); else for (let y = KEEP; y < room.h; y++) room.data.copy(w.data, ((y + UP) * w.w + HALF) * 4, y * room.w * 4, (y + 1) * room.w * 4);
fs.writeFileSync(path.join(O, "wide.png"), enc(w)); console.log("wide", w.w + "x" + w.h, Math.round(fs.statSync(path.join(O, "wide.png")).size / 1024) + " KB", "middle differs by", bad, bad ? box : "");
if (process.argv[2] === "pack") {
  if (bad > 60) process.exit(1); const f = blank(w.w, w.h * 3), one = stitch(""); let n = 0;
  for (let k = 0; k < 3; k++) { const p = stitch("p" + (k + 1)); for (let i = 0; i < w.w * w.h; i++) if (p.data.readUInt32BE(i * 4) !== one.data.readUInt32BE(i * 4)) { p.data.copy(f.data, (k * w.w * w.h + i) * 4, i * 4, i * 4 + 4); n++; } }
  for (const [name, m] of [["wide.png", w], ["wide_flames.png", f]]) { const b = enc(m); fs.writeFileSync(path.join(G, name), b); console.log(name, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10 + " KB"); } console.log("flame pixels", n);
}
