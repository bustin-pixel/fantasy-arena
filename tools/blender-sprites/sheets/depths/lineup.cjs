// node tools/blender-sprites/sheets/depths/lineup.cjs  -> sheets/depths/lineup.png
// The Depths' monsters beside the roster's yardsticks: se stills on one ground line, 3x, hard pixels, on #3a3a40.
const fs = require("fs"), path = require("path");
const { encode, decode } = require("../../druid_beasts/scratch/sheet.cjs");
const T = path.join(__dirname, "..", ".."), G = path.join(T, "..", "..", "public", "sprites", "pixel", "blender");
const list = [
  path.join(G, "outlaw_se.png"), path.join(G, "skeleton_se.png"),
  path.join(T, "druid_beasts/out/giant_rat/giant_rat_se.png"),
  path.join(T, "zombie_shambler/out/zombie_shambler_se.png"),
  path.join(T, "bloater/out/bloatling/bloatling_se.png"),
  path.join(T, "bloater/out/bloater/bloater_se.png"),
  path.join(T, "slime_knight/out/slime/slime_se.png"),
  path.join(T, "slime_knight/out/slime_clone/slime_clone_se.png"),
  path.join(G, "ogre_se.png"),
];
const S = 3, PAD = 8, GAP = 6;
const figs = list.map(f => { const im = decode(f); let t = 1e9, b = -1, l = 1e9, r = -1;
  for (let y = 0; y < im.h; y++) for (let x = 0; x < im.w; x++) if (im.data[(y * im.w + x) * 4 + 3]) { t = Math.min(t, y); b = Math.max(b, y); l = Math.min(l, x); r = Math.max(r, x); }
  return { im, t, l, w: r - l + 1, h: im.h - 8 - t + 1, feet: im.h - 8 }; });
const maxH = Math.max(...figs.map(f => f.h)) + 4;
const W = (figs.reduce((a, f) => a + f.w, 0) + GAP * (figs.length - 1) + 2 * PAD) * S, H = (maxH + 2 * PAD) * S;
const out = Buffer.alloc(W * H * 4);
for (let i = 0; i < W * H; i++) { out[i * 4] = 0x3a; out[i * 4 + 1] = 0x3a; out[i * 4 + 2] = 0x40; out[i * 4 + 3] = 255; }
let x0 = PAD; const ground = PAD + maxH - 1;
for (const f of figs) { const { im } = f;
  for (let y = f.t; y < im.h; y++) for (let x = f.l; x < f.l + f.w; x++) { const p = (y * im.w + x) * 4; if (!im.data[p + 3]) continue;
    const ox = x0 + x - f.l, oy = ground - (f.feet - y); if (oy < 0 || oy >= H / S) continue;
    for (let sy = 0; sy < S; sy++) for (let sx = 0; sx < S; sx++) { const q = ((oy * S + sy) * W + ox * S + sx) * 4; out[q] = im.data[p]; out[q + 1] = im.data[p + 1]; out[q + 2] = im.data[p + 2]; } }
  x0 += f.w + GAP; }
fs.writeFileSync(path.join(__dirname, "lineup.png"), encode(W, H, out));
console.log("lineup.png", W + "x" + H, figs.map(f => f.h).join(" "));
