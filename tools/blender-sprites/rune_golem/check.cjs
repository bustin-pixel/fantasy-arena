// Independent check of the Rune Golem sprite files. Uses none of the builder's code: it only reads the PNGs.
//   node check.cjs
const fs = require("fs"), path = require("path");
const { decode } = require("../sheets/briefs/png.cjs");
const U = "rune_golem", C = 160, OUTLINE = "0a0d13", WN = 20, dir = path.join(__dirname, "out");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIPS = ["idle", "walk", "attack", "death"];
const LIGHT = new Set(["17324d", "1f6f9f", "1b4b70", "38bdf8", "d6f4ff", "2b86b8", "86dcff", "ffffff"]);      // colours only the runes and the eyes use
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const cell = (im, f) => { const o = Buffer.alloc(C * C * 4); for (let y = 0; y < C; y++) im.data.copy(o, y * C * 4, (y * im.w + f * C) * 4, (y * im.w + f * C + C) * 4); return o; };
const hex = (c, i) => ((c[i] << 16) | (c[i + 1] << 8) | c[i + 2]).toString(16).padStart(6, "0");
const box = (c) => { let x0 = C, x1 = -1, y0 = C, y1 = -1; for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) if (c[(y * C + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x0, x1, y0, y1 }; };
const diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (a.readUInt32LE(i) !== b.readUInt32LE(i) && (a[i + 3] || b[i + 3])) n++; return n; };
const want = []; for (const d of DIRS) { want.push(`${U}_${d}.png`, `${U}_corpse_${d}.png`); for (const a of CLIPS) want.push(`${U}_${d}_${a}.png`); }
const have = fs.readdirSync(dir).filter((f) => f.startsWith(U + "_") && f.endsWith(".png"));
console.log(`files ${have.length}, wanted ${want.length}`);
for (const f of want) if (!have.includes(f)) fail("missing " + f); for (const f of have) if (!want.includes(f)) fail("extra " + f);
const cols = new Set(), S = {}; let minM = [1e9, ""];
const scan = (name, n, floor) => { const im = decode(path.join(dir, name)); if (im.w !== n * C || im.h !== C) fail(`${name} is ${im.w}x${im.h}`); const L = [];
  for (let k = 0; k < n; k++) { const c = cell(im, k); L.push(c); const b = box(c); if (b.x1 < 0) { fail(`${name} ${k} empty`); continue; }
    for (let i = 0; i < c.length; i += 4) { if (c[i + 3] !== 0 && c[i + 3] !== 255) fail(`${name} ${k} soft alpha`); if (c[i + 3]) cols.add(hex(c, i)); }
    const m = Math.min(b.x0, C - 1 - b.x1, b.y0); if (m < minM[0]) minM = [m, `${name}#${k}`]; if (m < 3) fail(`${name} ${k} margin ${m}`);
    if (b.y1 > C - 8 + floor) fail(`${name} ${k} lowest row ${b.y1}`); if (b.y1 >= C - 1) fail(`${name} ${k} last row not empty`); }
  return L; };
for (const d of DIRS) { S[d] = { still: scan(`${U}_${d}.png`, 1, 0)[0], corpse: scan(`${U}_corpse_${d}.png`, 1, 0)[0] }; for (const a of CLIPS) S[d][a] = scan(`${U}_${d}_${a}.png`, 8, a === "attack" ? 6 : 0); }
const crash = scan(`enter/${U}_s_crash.png`, WN, 4);
if (diff(crash[WN - 1], S.s.still)) fail("the crash does not end on the still");
console.log(`colours ${cols.size} (crash included); smallest margin ${minM[0]} (${minM[1]})`); if (cols.size > 32) fail("over 32 colours");
const lit = (c) => { let n = 0; for (let i = 0; i < c.length; i += 4) if (c[i + 3] && LIGHT.has(hex(c, i))) n++; return n; };
// the share of frame b's runes whose shape (light or not, 5x5 round each lit pixel) is found in the still, moved by whole pixels
const rigid = (a, b, R) => { const m = (c, x, y) => (x < 0 || y < 0 || x >= C || y >= C) ? 0 : (c[(y * C + x) * 4 + 3] && LIGHT.has(hex(c, (y * C + x) * 4)) ? 1 : 0);
  const A = new Uint8Array(C * C), B = new Uint8Array(C * C); for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) { A[y * C + x] = m(a, x, y); B[y * C + x] = m(b, x, y); }
  let ok = 0, n = 0; for (let y = 10; y < C - 10; y++) for (let x = 10; x < C - 10; x++) { if (!B[y * C + x]) continue; n++; let hit = false;
    for (let sy = -R; sy <= R && !hit; sy++) for (let sx = -R; sx <= R && !hit; sx++) { let e = true; for (let v = -2; v <= 2 && e; v++) for (let u = -2; u <= 2; u++) { const ay = y + v + sy, ax = x + u + sx; if (B[(y + v) * C + x + u] !== (ax < 0 || ay < 0 || ax >= C || ay >= C ? 0 : A[ay * C + ax])) { e = false; break; } } hit = e; } if (hit) ok++; }
  return n ? 100 * ok / n : 100; };
for (const d of DIRS) { const q = S[d], b = box(q.still);
  if (diff(q.still, q.idle[0])) fail(d + " idle 0"); if (diff(q.still, q.attack[0])) fail(d + " attack 0"); if (diff(q.still, q.attack[7])) fail(d + " attack 7"); if (diff(q.still, q.death[0])) fail(d + " death 0");
  if (diff(q.corpse, q.death[7])) fail(d + " corpse"); if (diff(q.death[6], q.death[7])) fail(d + " death 6/7"); if (b.y1 !== C - 8) fail(`${d} feet on ${b.y1}`);
  if (lit(q.corpse)) fail(d + " the corpse still glows");
  let off = 0; for (let y = 1; y < C - 1; y++) for (let x = 1; x < C - 1; x++) { const i = (y * C + x) * 4; if (q.still[i + 3] && (!q.still[i - 1] || !q.still[i + 7] || !q.still[i + 3 - C * 4] || !q.still[i + 3 + C * 4]) && hex(q.still, i) !== OUTLINE) off++; } if (off) fail(`${d}: ${off} edge pixels not outline`);
  console.log(`${d.padEnd(2)} still ${b.x1 - b.x0 + 1} x ${b.y1 - b.y0 + 1}; lit pixels idle ${q.idle.map(lit)} | walk ${q.walk.map(lit)} | attack ${q.attack.map(lit)} | death ${q.death.map(lit)}; rune shapes the still's: idle ${Math.min(...q.idle.map((c) => rigid(q.still, c, 3))).toFixed(0)}%, walk ${Math.min(...q.walk.map((c) => rigid(q.still, c, 9))).toFixed(0)}% at worst`); }
for (const [a, b] of [["e", "w"], ["se", "sw"], ["ne", "nw"]]) { const f = Buffer.alloc(C * C * 4), B = S[b].still; for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) B.copy(f, (y * C + C - 1 - x) * 4, (y * C + x) * 4, (y * C + x) * 4 + 4); const n = diff(S[a].still, f); console.log(`${a} against ${b} mirrored: ${n} px differ`); if (n < 500) fail("a mirror"); }
console.log(bad ? `${bad} FAILURE(S)` : "all checks passed"); process.exit(bad ? 1 : 0);
