// Independent check of the Forge Golem sprite files. Uses none of the builder's code: it only reads the PNGs.
//   node check.cjs
const fs = require("fs"), path = require("path");
const { decode } = require("../sheets/briefs/png.cjs");
const U = "forge_golem", C = 160, OUTLINES = new Set(["0f0809", "7c1d00"]), GN = 16, dir = path.join(__dirname, "out");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIPS = ["idle", "walk", "attack", "death"];
const FIRE = new Set(["7c1d00", "f97316", "ffb43a", "fff3c4"]);
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const cell = (im, f) => { const o = Buffer.alloc(C * C * 4); for (let y = 0; y < C; y++) im.data.copy(o, y * C * 4, (y * im.w + f * C) * 4, (y * im.w + f * C + C) * 4); return o; };
const hex = (c, i) => ((c[i] << 16) | (c[i + 1] << 8) | c[i + 2]).toString(16).padStart(6, "0");
const box = (c) => { let x0 = C, x1 = -1, y0 = C, y1 = -1; for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) if (c[(y * C + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x0, x1, y0, y1 }; };
const diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (a.readUInt32LE(i) !== b.readUInt32LE(i) && (a[i + 3] || b[i + 3])) n++; return n; };
const want = []; for (const d of DIRS) { want.push(`${U}_${d}.png`, `${U}_corpse_${d}.png`); for (const a of CLIPS) want.push(`${U}_${d}_${a}.png`); }
const have = fs.readdirSync(dir).filter((f) => f.startsWith(U + "_") && f.endsWith(".png"));
console.log(`files ${have.length}, wanted ${want.length}`);
for (const f of want) if (!have.includes(f)) fail("missing " + f); for (const f of have) if (!want.includes(f)) fail("extra " + f);
const cols = new Set(); let minM = [1e9, ""];
const scan = (name, n, floor, mayBeEmpty) => { const im = decode(path.join(dir, name)); if (im.w !== n * C || im.h !== C) fail(`${name} is ${im.w}x${im.h}`); const L = [];
  for (let k = 0; k < n; k++) { const c = cell(im, k); L.push(c); const b = box(c); if (b.x1 < 0) { if (!mayBeEmpty) fail(`${name} ${k} empty`); continue; }
    for (let i = 0; i < c.length; i += 4) { if (c[i + 3] !== 0 && c[i + 3] !== 255) fail(`${name} ${k} soft alpha`); if (c[i + 3]) cols.add(hex(c, i)); }
    const m = Math.min(b.x0, C - 1 - b.x1, b.y0); if (m < minM[0]) minM = [m, `${name}#${k}`]; if (m < 3) fail(`${name} ${k} margin ${m}`);
    if (b.y1 > C - 8 + floor) fail(`${name} ${k} lowest row ${b.y1}`); if (b.y1 >= C - 1) fail(`${name} ${k} last row not empty`); }
  return L; };
// marks of one frame only: a pixel blob (8-joined, at least 4 px) of fire colour in frame f with nothing of fire within 5 px of it in the frame before and the frame after
const lit = (c) => { const m = new Uint8Array(C * C); for (let p = 0; p < C * C; p++) if (c[p * 4 + 3] && FIRE.has(hex(c, p * 4))) m[p] = 1; return m; };
const pops = (L, loop) => { const M = L.map(lit), out = [], n = L.length, R = 6;
  const near = (m, p) => { const x = p % C, y = (p - x) / C; for (let v = Math.max(0, y - R); v <= Math.min(C - 1, y + R); v++) for (let u = Math.max(0, x - R); u <= Math.min(C - 1, x + R); u++) if (m[v * C + u]) return true; return false; };
  for (let f = 0; f < n; f++) { const a = f ? f - 1 : loop ? n - 1 : -1, b = f < n - 1 ? f + 1 : loop ? 0 : -1; if (a < 0 || b < 0) continue; let k = 0; for (let p = 0; p < C * C; p++) if (M[f][p] && !near(M[a], p) && !near(M[b], p)) k++; if (k > 3) out.push(`${f}:${k}`); } return out; };
const S = {};
for (const d of DIRS) { S[d] = { still: scan(`${U}_${d}.png`, 1, 0)[0], corpse: scan(`${U}_corpse_${d}.png`, 1, 5)[0] }; for (const a of CLIPS) S[d][a] = scan(`${U}_${d}_${a}.png`, 8, a === "attack" ? 6 : a === "death" ? 5 : 0); }
const G = scan(`enter/${U}_s_gate.png`, GN, 6, true), GI = scan(`enter/${U}_s_gate_in.png`, GN, 8, true);
if (diff(G[GN - 1], S.s.still)) fail("the gate strip does not end on the still");
G.forEach((c, f) => { if (f >= 2 && box(c).x1 < 0) fail(`gate ${f} empty`); }); GI.forEach((c, f) => { if ((box(c).x1 < 0) !== (f > 5)) fail(`gate_in ${f} ${f > 5 ? "not " : ""}empty`); });
console.log(`colours ${cols.size} (both gate strips included); smallest margin ${minM[0]} (${minM[1]})`); if (cols.size > 32) fail("over 32 colours");
for (const d of DIRS) { const q = S[d], b = box(q.still);
  if (diff(q.still, q.idle[0])) fail(d + " idle 0"); if (diff(q.still, q.attack[0])) fail(d + " attack 0"); if (diff(q.still, q.attack[7])) fail(d + " attack 7"); if (diff(q.still, q.death[0])) fail(d + " death 0");
  if (diff(q.corpse, q.death[7])) fail(d + " corpse"); if (diff(q.death[6], q.death[7])) fail(d + " death 6/7"); if (b.y1 !== C - 8) fail(`${d} feet on ${b.y1}`);
  let off = 0; for (let y = 1; y < C - 1; y++) for (let x = 1; x < C - 1; x++) { const i = (y * C + x) * 4; if (q.still[i + 3] && (!q.still[i - 1] || !q.still[i + 7] || !q.still[i + 3 - C * 4] || !q.still[i + 3 + C * 4]) && !OUTLINES.has(hex(q.still, i))) off++; } if (off) fail(`${d}: ${off} edge pixels not outline`);
  const bright = (c) => { let n = 0; for (let i = 0; i < c.length; i += 4) if (c[i + 3] && ["f97316", "ffb43a", "fff3c4"].includes(hex(c, i))) n++; return n; };
  console.log(`${d.padEnd(2)} still ${b.x1 - b.x0 + 1} x ${b.y1 - b.y0 + 1}; bright fire px idle ${q.idle.map(bright)} | walk ${q.walk.map(bright)} | attack ${q.attack.map(bright)} | death ${q.death.map(bright)}; one-frame fire marks: idle [${pops(q.idle, true)}] walk [${pops(q.walk, true)}] attack [${pops(q.attack)}] death [${pops(q.death)}]`); }
console.log(`one-frame fire marks in the gate strip: [${pops(G)}]`);
for (const [a, b] of [["e", "w"], ["se", "sw"], ["ne", "nw"]]) { const f = Buffer.alloc(C * C * 4), B = S[b].still; for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) B.copy(f, (y * C + C - 1 - x) * 4, (y * C + x) * 4, (y * C + x) * 4 + 4); const n = diff(S[a].still, f); console.log(`${a} against ${b} mirrored: ${n} px differ`); if (n < 500) fail("a mirror"); }
console.log(bad ? `${bad} FAILURE(S)` : "all checks passed"); process.exit(bad ? 1 : 0);
