// node lineup_boar.cjs  -> out/boar/lineup.png
// The boar's se still beside its master the Hunter, the Druid's wolf and the bear: one scale (3x), hard pixels, on #3a3a40.
// (lineup.cjs is the wolf's and the bear's own sheet and is left alone.)
const fs = require("fs"), path = require("path");
const { encode, decode } = require("./scratch/sheet.cjs");
const root = path.join(__dirname, "..", "..", "..");
const game = id => path.join(root, "public", "sprites", "pixel", "blender", id + "_se.png");
const mine = id => path.join(__dirname, "out", id, id + "_se.png");
const files = [game("hunter"), mine("boar"), mine("wolf"), mine("summoner_bear")];
const ims = files.map(f => decode(f));
const C = 80, N = ims.length, S = 3, PAD = 6, STEP = 68;          // the cells overlap a little: the figures stand shoulder to shoulder
const W = (STEP * (N - 1) + C) * S + 2 * PAD, H = C * S + 2 * PAD;
const out = Buffer.alloc(W * H * 4);
for (let i = 0; i < W * H; i++) { out[i * 4] = 0x3a; out[i * 4 + 1] = 0x3a; out[i * 4 + 2] = 0x40; out[i * 4 + 3] = 255; }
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
fs.writeFileSync(path.join(__dirname, "out", "boar", "lineup.png"), encode(W, H, out));
console.log("out/boar/lineup.png", W, H);
