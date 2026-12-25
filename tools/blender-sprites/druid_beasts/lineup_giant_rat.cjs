// node lineup_giant_rat.cjs  -> out/giant_rat/lineup.png
// The rat's se still beside the Outlaw, the Skeleton and the Ogre (the game's files): one scale (3x), hard pixels, on #3a3a40.
// (lineup.cjs and lineup_boar.cjs are the other beasts' own sheets and are left alone.)
// node lineup_giant_rat.cjs review -> scratch_rat/lineup_review.png: the same row with the wolf and the boar added, at 1x and 2x, on dark and on sand.
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const { decode } = require(process.env.TEMP + "/png.cjs");
function crc32(buf) { let c, crc = ~0; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 255; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xEDB88320 : c >>> 1; crc = (crc >>> 8) ^ c; } return ~crc >>> 0; }
function chunk(t, d) { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length, 0); b.write(t, 4, "ascii"); d.copy(b, 8); b.writeUInt32BE(crc32(b.subarray(4, 8 + d.length)), 8 + d.length); return b; }
function encode(w, h, data) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; data.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); }
  const ih = Buffer.alloc(13); ih.writeUInt32BE(w, 0); ih.writeUInt32BE(h, 4); ih[8] = 8; ih[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}
const root = path.join(__dirname, "..", "..", "..");
const game = id => path.join(root, "public", "sprites", "pixel", "blender", id + "_se.png");
const mine = path.join(__dirname, "out", "giant_rat", "giant_rat_se.png");
const C = 80;
function row(files, S, STEP, bg) {
  const ims = files.map(f => decode(f)), N = ims.length, PAD = 6;
  const W = (STEP * (N - 1) + C) * S + 2 * PAD, H = C * S + 2 * PAD, out = Buffer.alloc(W * H * 4);
  for (let i = 0; i < W * H; i++) { out[i * 4] = bg[0]; out[i * 4 + 1] = bg[1]; out[i * 4 + 2] = bg[2]; out[i * 4 + 3] = 255; }
  ims.forEach((im, i) => {
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) {
      const o = (y * C + x) * 4;
      if (im.data[o + 3] < 128) continue;
      for (let dy = 0; dy < S; dy++) for (let dx = 0; dx < S; dx++) {
        const q = ((PAD + y * S + dy) * W + PAD + (i * STEP + x) * S + dx) * 4;
        out[q] = im.data[o]; out[q + 1] = im.data[o + 1]; out[q + 2] = im.data[o + 2];
      }
    }
  });
  return { W, H, out };
}
if (process.argv[2] === "review") {
  const files = [game("wolf"), mine, game("boar"), game("outlaw"), game("skeleton"), game("ogre")];
  const parts = [row(files, 1, 60, [0x3a, 0x3a, 0x40]), row(files, 1, 60, [0xb3, 0x9a, 0x6e]), row(files, 2, 60, [0x3a, 0x3a, 0x40]), row(files, 2, 60, [0xb3, 0x9a, 0x6e])];
  const W = Math.max(...parts.map(p => p.W)), H = parts.reduce((a, p) => a + p.H, 0), out = Buffer.alloc(W * H * 4, 0);
  for (let i = 0; i < W * H; i++) { out[i * 4] = 0x20; out[i * 4 + 1] = 0x20; out[i * 4 + 2] = 0x24; out[i * 4 + 3] = 255; }
  let y0 = 0;
  for (const p of parts) { for (let y = 0; y < p.H; y++) p.out.copy(out, ((y0 + y) * W) * 4, y * p.W * 4, (y + 1) * p.W * 4); y0 += p.H; }
  fs.writeFileSync(path.join(__dirname, "scratch_rat", "lineup_review.png"), encode(W, H, out));
  console.log("scratch_rat/lineup_review.png", W, H);
} else {
  const r = row([mine, game("outlaw"), game("skeleton"), game("ogre")], 3, 68, [0x3a, 0x3a, 0x40]);   // the cells overlap a little: the figures stand shoulder to shoulder
  fs.writeFileSync(path.join(__dirname, "out", "giant_rat", "lineup.png"), encode(r.W, r.H, r.out));
  console.log("out/giant_rat/lineup.png", r.W, r.H);
}
