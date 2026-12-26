// node tools/blender-sprites/chests/tiers.cjs  -> out/chest_<tier>.gif (six), out/chests_all.gif, out/chests_frames.png, out/chests_lineup.png
// Puts the light, sparks and idle life on the renders of tiers.py, all in whole art pixels. Beats are the game's own
// (chestArt.ts): 0.38 s of rattle, 0.34 s of lid, then the burst; each tier keeps the game's glow and spark colours.
const path = require("path"), { decode, png, canvas, rect, text, gif } = require("./sheet.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/pixel/blender"), BG = "3a3a40", SH = "2a2a30";
const T = { wooden: { glow: "f0d78a", sp: ["f0d78a", "dfb968", "fff2c8"], n: 14 }, silver: { glow: "cfe4ff", sp: ["ffffff", "a9c8f0", "e3eeff"], n: 18 }, gold: { glow: "ffe08a", sp: ["ffe9a0", "ffd24d", "fff6d8"], n: 24 },
  arcane: { glow: "b18cff", sp: ["c9a8ff", "8f6cff", "f0e6ff"], n: 26, aura: 1 }, dragon: { glow: "ff9440", sp: ["ffb347", "ff6b35", "ffe08a", "ff9440"], n: 28, aura: 1 },
  legendary: { glow: "fff0b4", sp: ["ffffff", "fff2b0", "ffd76e", "a8e6ff", "ffb3f0", "c8ffd8"], n: 48, aura: 2 } };
const W = 80, H = 80, CX = 40, LY = 53, GY = 71;                  // the loot's middle; the ground line
const hx = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)), mix = (a, b, t) => hx(a).map((v, i) => Math.round(v + (hx(b)[i] - v) * t).toString(16).padStart(2, "0")).join("");
const rnd = i => { const v = Math.sin(i * 12.9898 + 4.1414) * 43758.5453; return v - Math.floor(v); };
const STEP = process.argv[2] === "all" ? 0.07 : 0.05, TAU = Math.PI * 2;
const im = {}; for (const k of Object.keys(T)) im[k] = decode(path.join(O, "tier_" + k + ".png"));
const LOOP = 2.4;                                                 // seconds in one idle loop: everything alive repeats on it

// f = which render, t = seconds since the lid landed (negative before), c = the free-running clock
function scene(tier, f, t, c) {
  const p = T[tier], px = new Array(W * H).fill(null), L = new Float32Array(W * H), leg = tier === "legendary", ph = (c / LOOP) * TAU;
  const dot = (x, y, col) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && y >= 0 && x < W && y < H) px[y * W + x] = col; };
  const lit = (r, k, q = 0.9, cy = LY - 6) => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const d = Math.hypot(x + 0.5 - CX, (y + 0.5 - cy) / q) / r; if (d < 1) L[y * W + x] += k * (1 - d); } };
  const burst = t < -0.17 ? 0 : t < 0 ? (t + 0.17) / 0.17 : Math.max(0.30, 1 - t * 0.75), open = f < 12 ? 0 : Math.min(1, (f - 11) / 6);
  if (p.aura) lit(leg ? 38 + 2 * Math.sin(ph) : 34, (leg ? 0.26 : 0.20) + 0.04 * Math.sin(ph));
  if (burst) lit(leg ? 40 : 37, (leg ? 0.62 : 0.50) * burst);
  if (leg) for (const [n, sp, len, k] of [[12, 1, 39, 0.13], [8, -1, 30, 0.09]]) for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {   // two fans of light turning against each other
    const dx = x + 0.5 - CX, dy = y + 0.5 - (LY - 6), d = Math.hypot(dx, dy), a = Math.atan2(dy, dx) / TAU * n - sp * (c / LOOP) * 2, i = Math.floor(a + 0.5), reach = len * (((i % 2) + 2) % 2 ? 0.72 : 1);
    if (d < reach && Math.abs(a - i) < 0.13) L[y * W + x] += k * (1 + open * 0.5 + burst) * (1 - d / reach); }
  if (leg && t >= 0 && t < 0.6) { const k = t / 0.6, r = 14 + 26 * (1 - (1 - k) ** 2); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (Math.abs(Math.hypot(x + 0.5 - CX, (y + 0.5 - LY + 4) / 0.86) - r) < 1.7 - k) L[y * W + x] += 0.45 * (1 - k); }   // a ring of light punches out behind it
  const out = []; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const s = ((x + 0.5 - CX) / 24.5) ** 2 + ((y + 0.5 - GY - 0.5) / 4.6) ** 2 <= 1; out.push([s ? SH : BG, L[y * W + x]]); }
  const motes = front => { if (!p.aura) return; const n = leg ? 7 : 5; for (let i = 0; i < n; i++) {
      if (leg) { const a = ph + i / n * TAU, z = Math.sin(a); if ((z > 0) !== front) continue; dot(CX + Math.cos(a) * (25 + (i % 3) * 4), LY - 5 + z * (9 + (i % 2) * 4), p.sp[i % 6]); if (front && i % 2) dot(CX + Math.cos(a) * (25 + (i % 3) * 4) + 1, LY - 5 + z * (9 + (i % 2) * 4), p.sp[(i + 1) % 6]); }
      else if (front) { const q = (c / LOOP + i / n) % 1, x = CX + (rnd(i + (tier === "dragon" ? 9 : 40)) - 0.5) * 50 + Math.sin(ph + i * 2) * 1.6; if (q < 0.85) dot(x, 68 - q * (tier === "dragon" ? 34 : 28), q > 0.6 ? mix(p.sp[1], BG, 0.35) : p.sp[i % 3]); } } };   // rune dust, embers
  motes(false);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const q = (y * im[tier].w + f * 80 + x) * 4; if (im[tier].data[q + 3]) px[y * W + x] = im[tier].data.subarray(q, q + 3).toString("hex"); }
  motes(true);
  const glint = (x, y, a) => { if (a < 0 || a > 0.32) return; dot(x, y, "ffffff"); if (a > 0.07 && a < 0.25) for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dot(x + i, y + j, mix(p.glow, "ffffff", 0.4)); if (a > 0.12 && a < 0.2) for (const [i, j] of [[2, 0], [-2, 0], [0, 2], [0, -2]]) dot(x + i, y + j, p.glow); };
  if (!p.aura && t < -1) { glint(CX + 18, 43, (c % LOOP) - 0.7); glint(CX - 3, 61, (c % LOOP) - 1.15); }      // the plain ones catch the light now and then
  if (t >= 0) {
    [[-13, 1, 0.12], [6, -3, 0.5], [13, 2, 0.9], [-3, 2, 1.3], [-9, -1, 1.7], [9, 0, 2.1], [-14, 1, 2.6], [3, -2, 3.1]].forEach(([x, y, b]) => glint(CX + x, LY + y, t - b));
    for (let i = 0; i < p.n; i++) { const a = t - rnd(i + 200) * (leg ? 0.42 : 0.25), life = leg ? 0.9 + rnd(i + 250) * 1.0 : 0.55 + rnd(i + 250) * 0.7; if (a < 0 || a > life) continue;
      const x = CX + (rnd(i) - 0.5) * (leg ? 38 : 28) + (rnd(i + 100) - 0.5) * (leg ? 44 : 24) * a, y = LY - 1 + rnd(i + 50) * 3 - (24 + rnd(i + 150) * (leg ? 52 : 38)) * a + 16 * a * a, k = a / life, col = p.sp[i % p.sp.length];
      dot(x, y, k > 0.72 ? mix(col, BG, 0.45) : col); if (k < 0.45) dot(x, y + 1, mix(col, p.sp[1], 0.5)); if (k < 0.3 && i % 3 === 0) { dot(x + 1, y, col); dot(x - 1, y, col); } }
  }
  return px.map((v, i) => v || (out[i][1] > 0.02 ? mix(out[i][0], p.glow, Math.min(0.7, Math.round(out[i][1] / STEP) * STEP)) : out[i][0]));
}
// [render, seconds since the lid landed, clock, hundredths on screen]. The clock passes whole idle loops, so the GIF joins up.
const SEQ = []; { let c = 0; const add = (f, t, dl) => { SEQ.push([f, t, c, dl]); c += dl / 100; };
  for (let i = 0; i < 16; i++) add((i >> 1) % 8, -9, 15);
  for (const f of [8, 9, 10, 11, 8, 9, 10, 11]) add(f, -1.0, 5);
  for (let i = 0; i < 9; i++) add(12 + i, (i - 8) * 0.04, 4);
  let t = 0; for (let i = 0; i < 14; i++) { t += 0.06; add(21, t, 6); }
  while (c < 4 * LOOP - 0.04) { t += 0.1; add(21 + Math.floor((c % LOOP) / LOOP * 8), t, 10); } }
const crop = { x: 0, y: 3, w: 80, h: 75 };
function draw(c, s, x0, y0, S) { for (let y = 0; y < crop.h; y++) for (let x = 0; x < crop.w; x++) { const v = s[(y + crop.y) * W + x + crop.x]; if (v !== BG) rect(c, x0 + x * S, y0 + y * S, S, S, v); } }
const only = process.argv[2];
if (only && T[only]) gif(path.join(O, "chest_" + only + ".gif"), SEQ.map(([f, t, k, dl]) => { const c = canvas(crop.w * 7, crop.h * 7, BG); draw(c, scene(only, f, t, k), 0, 0, 7); return { c, dl }; }));
const K = Object.keys(T);
if (only === "all") gif(path.join(O, "chests_all.gif"), SEQ.map(([f, t, k, dl]) => { const c = canvas(crop.w * 3 * 4, crop.h * 2 * 4, BG); K.forEach((n, i) => draw(c, scene(n, f, t, k), (i % 3) * crop.w * 4, (i / 3 | 0) * crop.h * 4, 4)); return { c, dl }; }));
if (only === "sheets") {
  const pick = [3, 17, 27, 30, 33, 37, 44, SEQ.length - 2], S = 3, c = canvas(crop.w * S * pick.length, crop.h * S * 6, BG);
  K.forEach((n, j) => pick.forEach((i, q) => draw(c, scene(n, ...SEQ[i].slice(0, 3)), q * crop.w * S, j * crop.h * S, S))); png(path.join(O, "chests_frames.png"), c);
  const who = ["knight_s", 0, 1, 2, "archer_s", 3, 4, 5, "necromancer_s"], cw = 48, l = canvas(who.length * cw * 4, 66 * 4, BG);
  who.forEach((w, i) => { const m = typeof w === "string" ? decode(path.join(G, w + ".png")) : im[K[w]]; for (let y = -3; y <= 3; y++) for (let x = -24; x <= 24; x++) if ((x / (typeof w === "string" ? 13 : 24)) ** 2 + (y / 3.5) ** 2 <= 1) rect(l, (i * cw + 24 + x) * 4, (60 + y) * 4, 4, 4, SH);
    for (let y = 12; y < 78; y++) for (let x = 16; x < 64; x++) { const q = (y * m.w + x) * 4; if (m.data[q + 3]) rect(l, (i * cw + x - 16) * 4, (y - 12) * 4, 4, 4, m.data.subarray(q, q + 3).toString("hex")); } }); png(path.join(O, "chests_lineup.png"), l);
}
