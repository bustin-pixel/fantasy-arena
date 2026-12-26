// node tools/blender-sprites/chests/anim.cjs  -> out/open_<id>.gif and out/open_frames.png
// The opening as the game would play it (its beats: a 0.38 s rattle, a 0.34 s swing, then the burst), in hard pixels.
const path = require("path"), { decode, png, canvas, rect, blit, shadow, text, gif } = require("./sheet.cjs");
const O = path.join(__dirname, "out"), BG = "3a3a40", SH = "2c2c32", CX = 8, CY = 8, CW = 66, CH = 68;
const IDS = [["ironbound", "1"], ["reliquary", "2"], ["bonebound", "3"]];
const hx = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)), mix = (a, b, t) => hx(a).map((v, i) => Math.round(v + (hx(b)[i] - v) * t).toString(16).padStart(2, "0")).join("");
const rnd = i => { const v = Math.sin(i * 12.9898 + 4.1414) * 43758.5453; return v - Math.floor(v); };
const GLOW = [mix(BG, "ffcf70", 0.10), mix(BG, "ffcf70", 0.20), mix(BG, "ffcf70", 0.34)];
const LX = 40 - CX, LY = 48 - CY;            // the middle of the loot, in the crop
// 30 motes thrown up out of the box as the lid lands
const M = Array.from({ length: 30 }, (_, i) => ({ x: LX + (rnd(i) - 0.5) * 26, y: LY - 2 + rnd(i + 50) * 4, vx: (rnd(i + 100) - 0.5) * 26, vy: -(26 + rnd(i + 150) * 44), born: rnd(i + 200) * 0.28, life: 0.6 + rnd(i + 250) * 0.8, col: ["fff4cf", "ffd978", "f0b84a"][i % 3] }));
const GL = [[-13, 1, 0.1], [6, -3, 0.45], [13, 3, 0.8], [-3, 3, 1.15], [-9, -2, 1.5], [9, 1, 1.85]];   // glints on the coin
function frame(im, f, t, S) {                // f = which render, t = seconds since the lid landed (negative before)
  const c = canvas(CW * S, CH * S, BG), dot = (x, y, col) => rect(c, Math.round(x) * S, Math.round(y) * S, S, S, col);
  if (t >= -0.16) {                          // light behind the chest: three flat steps, a flash that settles
    const k = t < 0 ? 0.72 + (t + 0.16) * 1.75 : t < 0.12 ? 1 : 1 - (t - 0.12) * 0.62;      // gone about a second later, behind the lid
    if (k > 0.5) [32, 27, 21].forEach((r, i) => shadow(c, (LX + 3) * S, (LY - 9) * S, Math.round(r * k), Math.round(r * k * 0.92), S, GLOW[i]));
  }
  shadow(c, 33 * S, 60 * S, 25, 5, S, SH);
  blit(c, im, f * 80 + CX, CY, CW, CH, 0, 0, S);
  if (t >= 0) {
    for (const [x, y, b] of GL) { const a = t - b; if (a < 0 || a > 0.3) continue; dot(LX + x, LY + y, "ffffff"); if (a > 0.07 && a < 0.22) for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dot(LX + x + i, LY + y + j, "fff4cf"); }
    for (const m of M) { const a = t - m.born; if (a < 0 || a > m.life) continue; const x = m.x + m.vx * a, y = m.y + m.vy * a + 30 * a * a; dot(x, y, a / m.life > 0.7 ? "b97f28" : m.col); if (a / m.life < 0.35) dot(x, y + 1, "e5ad3c"); }
  }
  return c;
}
const T = []; T.push([0, -9, 90]);
for (const f of [1, 2, 3, 4, 1, 2, 3, 4]) T.push([f, -9, 5]);
for (let i = 0; i < 9; i++) T.push([5 + i, (i - 8) * 0.04, 4]);
for (let i = 1; i <= 32; i++) T.push([13, i * 0.07, 7]);
T.push([13, 3, 60]);
const ims = IDS.map(([id]) => decode(path.join(O, id + "_smooth.png")));
IDS.forEach(([id], k) => gif(path.join(O, "open_" + id + ".gif"), T.map(([f, t, dl]) => ({ c: frame(ims[k], f, t, 8), dl }))));
{ const S = 4, pick = [[0, -9], [2, -9], [6, -0.28], [8, -0.12], [13, 0.10], [13, 0.45], [13, 0.9], [13, 3]], c = canvas(CW * S * 4, (CH * S + 12) * 2, BG);
  pick.forEach(([f, t], i) => { const g = frame(ims[0], f, t, S), x0 = (i % 4) * CW * S, y0 = (i >> 2) * (CH * S + 12) + 6; for (let y = 0; y < g.h; y++) g.px.copy(c.px, ((y0 + y) * c.w + x0) * 3, y * g.w * 3, (y + 1) * g.w * 3); text(c, String(1 + (i % 3)).slice(0, 0), 0, 0, 1, BG); });
  png(path.join(O, "open_frames.png"), c); }
