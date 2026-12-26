// Recolour single pixels of a finished strip (a mark that shows for one frame only: see flicker.cjs).
//   node dot.cjs <file.png> "x,y=r,g,b;x,y=r,g,b"      x counts along the whole strip. Then install.cjs again.
const fs = require("fs"), zlib = require("zlib"), { decode } = require("../sheets/briefs/png.cjs");
const [file, list] = process.argv.slice(2), a = decode(file);
for (const one of list.split(";").filter(Boolean)) {
  const [at, to] = one.split("=").map((s) => s.split(",").map(Number)), i = (at[1] * a.w + at[0]) * 4;
  console.log(at.join(","), [...a.data.subarray(i, i + 4)].join(","), "->", to.join(","));
  a.data.set(to, i);
}
const raw = Buffer.alloc(a.h * (a.w * 4 + 1));
for (let y = 0; y < a.h; y++) a.data.copy(raw, y * (a.w * 4 + 1) + 1, y * a.w * 4, (y + 1) * a.w * 4);
const part = (type, d) => {
  const b = Buffer.concat([Buffer.from(type), d]), n = Buffer.alloc(4), c = Buffer.alloc(4);
  n.writeUInt32BE(d.length); c.writeUInt32BE(zlib.crc32(b));
  return Buffer.concat([n, b, c]);
};
const head = Buffer.alloc(13); head.writeUInt32BE(a.w, 0); head.writeUInt32BE(a.h, 4); head[8] = 8; head[9] = 6;
fs.writeFileSync(file, Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), part("IHDR", head), part("IDAT", zlib.deflateSync(raw, { level: 9 })), part("IEND", Buffer.alloc(0))]));
