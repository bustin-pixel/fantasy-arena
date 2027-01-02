// Where a unit's shot leaves it (src/assets/shotTips.ts), on the picture that lets go of it, in all eight views.
//   node tools/blender-sprites/check/tips.cjs <out.png> <scale> <id,id,...> [walk] [second]
// walk: its walking attack instead; second: its second attack (`SECOND` there)
// A cross on the place that is written down (none yet: no cross), and lines every ten pixels from the spot its feet stand
// on (the two red ones), so that a new unit's eight pairs can be read off: right of the red line is +x, above it is -y.
const fs = require("fs"), path = require("path"), zlib = require("zlib"), { read } = require("./squeeze.cjs");
const root = path.join(__dirname, "../../.."), art = path.join(root, "public/sprites/pixel");
const [, , out, scale = "3", ids = "archer", ...how] = process.argv, k = +scale, walk = how.includes("walk"), second = how.includes("second");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIP = walk ? "walk_attack" : "attack";
const clipOf = (one) => (second ? one?.[CLIP + "_alts"]?.[0] : one?.[CLIP]);
const man = JSON.parse(fs.readFileSync(path.join(art, "manifest.json"), "utf8"));
const part = (type, d) => { const b = Buffer.concat([Buffer.from(type), d]), n = Buffer.alloc(4), c = Buffer.alloc(4); n.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(b)); return Buffer.concat([n, b, c]); };
function png(w, h, px) {
  const head = Buffer.alloc(13), raw = Buffer.alloc((w * 4 + 1) * h);
  head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 6;
  for (let y = 0; y < h; y++) px.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), part("IHDR", head), part("IDAT", zlib.deflateSync(raw)), part("IEND", Buffer.alloc(0))]);
}

import("file:///" + path.join(root, "src/assets/shotTips.ts").replace(/\\/g, "/")).then(({ tipOf }) => {
  const rows = ids.split(",").filter((id) => clipOf(man[id]) || console.log(id, "has no", CLIP));
  const cell = Math.max(...rows.map((id) => man[id].cell)) + 1, w = cell * 8 * k, h = cell * rows.length * k;
  const px = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) px.writeUInt32LE(0xff504846, i * 4);
  const dot = (x, y, r, g, b, a = 1) => {
    for (let v = 0; v < k; v++) for (let u = 0; u < k; u++) {
      const at = ((y * k + v) * w + x * k + u) * 4;
      if (at < 0 || at >= px.length) continue;
      [r, g, b].forEach((c, i) => (px[at + i] = px[at + i] * (1 - a) + c * a));
    }
  };
  rows.forEach((id, row) => DIRS.forEach((d, col) => {
    const one = man[id], strip = clipOf(one)[d];
    if (!strip) return;
    const { w: wide, px: p } = read(fs.readFileSync(path.join(art, strip.file))), [x0, y0] = [col * cell, row * cell], [ax, ay] = one.anchor;
    for (let y = 0; y < one.cell; y++) for (let x = 0; x < one.cell; x++) {
      const at = (y * wide + (strip.hit ?? 3) * one.cell + x) * 4;
      if (p[at + 3] > 8) dot(x0 + x, y0 + y, p[at], p[at + 1], p[at + 2]);
      const [i, j] = [(x - ax) % 10 === 0, (y - ay) % 10 === 0];
      if (i || j) dot(x0 + x, y0 + y, x === ax || y === ay ? 255 : 0, x === ax || y === ay ? 70 : 255, x === ax || y === ay ? 70 : 255, 0.22);
    }
    const tip = tipOf(id, col, second ? 1 : 0);
    if (tip) for (let i = -5; i <= 5; i++) if (Math.abs(i) > 1) for (const [x, y] of [[i, 0], [0, i]]) dot(x0 + Math.floor(ax + tip[0]) + x, y0 + Math.floor(ay + tip[1]) + y, 0, 255, 255);
  }));
  fs.writeFileSync(out, png(w, h, px));
  console.log(out, w + "x" + h, rows.map((id) => id + (tipOf(id, 0) ? "" : " (no tips)")).join(" "));
});
