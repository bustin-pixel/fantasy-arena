// node lineup.cjs  -> out/lineup.png (and a copy in each unit's folder)
// The bear and the wolf beside the knight, the mage, the orc and the ogre: the se stills at 4x and at 1x, on dark and on sand.
const fs = require("fs"), path = require("path");
const { encode, decode } = require("./scratch/sheet.cjs");
const root = path.join(__dirname, "..", "..", "..");
const game = id => path.join(root, "public", "sprites", "pixel", "blender", id + "_se.png");
const mine = id => path.join(__dirname, "out", id, id + "_se.png");
const files = [game("knight"), game("mage"), mine("wolf"), mine("summoner_bear"), game("orc"), game("ogre")];
const ims = files.map(f => decode(f));
const C = 80, N = ims.length, BIG = 4, PAD = 8;
const W = N * C * BIG + 2 * PAD, H = 2 * (C * BIG + C) + 5 * PAD;
const out = Buffer.alloc(W * H * 4);
const BG = [[0x3a, 0x3a, 0x40], [0xb0, 0x98, 0x6c]];
const px = (x, y, r, g, b) => { const o = (y * W + x) * 4; out[o] = r; out[o + 1] = g; out[o + 2] = b; out[o + 3] = 255; };
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) px(x, y, ...BG[y < H / 2 ? 0 : 1]);
function blit(im, x0, y0, s) {
  for (let y = 0; y < im.h; y++) for (let x = 0; x < im.w; x++) {
    const o = (y * im.w + x) * 4;
    if (im.data[o + 3] < 128) continue;
    for (let dy = 0; dy < s; dy++) for (let dx = 0; dx < s; dx++) px(x0 + x * s + dx, y0 + y * s + dy, im.data[o], im.data[o + 1], im.data[o + 2]);
  }
}
for (let half = 0; half < 2; half++) {
  const y0 = half * (H / 2) + PAD;
  ims.forEach((im, i) => {
    blit(im, PAD + i * C * BIG, y0, BIG);
    blit(im, PAD + i * C * BIG + (C * BIG - C) / 2, y0 + C * BIG + PAD, 1);
  });
}
const png = encode(W, H, out);
for (const f of ["out/lineup.png", "out/wolf/lineup.png", "out/summoner_bear/lineup.png"]) fs.writeFileSync(path.join(__dirname, f), png);
console.log("lineup.png", W, H);
