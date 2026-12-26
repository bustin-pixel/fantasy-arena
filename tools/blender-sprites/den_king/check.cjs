// Independent check of the Bandit King's sprite files. Uses none of the builder's code: it only reads the PNGs.
//   node check.cjs [folder]
const fs = require("fs"), path = require("path");
const { decode } = require("../sheets/briefs/png.cjs");
const U = "bandit_king", C0 = 224, DOOR = 160, OUTLINES = new Set(["150a0e"]), GN = 22, IN_LAST = 12, dir = path.resolve(process.argv[2] || path.join(__dirname, "out"));
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIPS = ["idle", "walk", "attack", "death"];
let C = C0, bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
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
    const m = Math.min(b.x0, C - 1 - b.x1, b.y0, C - 1 - b.y1); if (m < minM[0]) minM = [m, `${name}#${k}`]; if (m < 3) fail(`${name} ${k} margin ${m}`);
    if (b.y1 > C - 8 + floor) fail(`${name} ${k} lowest row ${b.y1}`); }
  return L; };
const S = {};
for (const d of DIRS) { S[d] = { still: scan(`${U}_${d}.png`, 1, 0)[0], corpse: scan(`${U}_corpse_${d}.png`, 1, 4)[0] }; for (const a of CLIPS) S[d][a] = scan(`${U}_${d}_${a}.png`, 8, a === "death" ? 4 : 0); }
C = DOOR; const G = scan(`enter/${U}_s_door.png`, GN, 4, true), GI = scan(`enter/${U}_s_door_in.png`, GN, 4, true);
C = C0; const cut = (b) => { const o = Buffer.alloc(DOOR * DOOR * 4); for (let y = 0; y < DOOR; y++) b.copy(o, y * DOOR * 4, ((y + C0 - DOOR) * C0 + (C0 - DOOR) / 2) * 4, ((y + C0 - DOOR) * C0 + (C0 + DOOR) / 2) * 4); return o; };
if (diff(G[GN - 1], cut(S.s.still))) fail("the door strip does not end on the still");
G.forEach((c, f) => { if (f >= 2 && box(c).x1 < 0) fail(`door ${f} empty`); }); GI.forEach((c, f) => { if ((box(c).x1 < 0) !== (f > IN_LAST)) fail(`door_in ${f} ${f > IN_LAST ? "not " : ""}empty`); });
// the falchion that stands in the floor may not move: its lowest steel pixels in frames 3 to 12, and in 13 to 16
const steel = (c) => { let x0 = C, x1 = -1, y1 = -1; for (let y = 120; y < C; y++) for (let x = 0; x < 50; x++) if (["6c7789", "9daab8", "dfe6ee"].includes(hex(c, (y * C + x) * 4)) && c[(y * C + x) * 4 + 3]) { if (y > y1) { y1 = y; x0 = x; x1 = x; } else if (y === y1) x1 = x; } return `${x0}-${x1}@${y1}`; };
C = DOOR; console.log("foot of the falchion in the floor, frames 3..16:", G.slice(3, 17).map(steel).join(" ")); C = C0;
console.log(`colours ${cols.size} (both door strips included); smallest margin ${minM[0]} (${minM[1]})`); if (cols.size > 32) fail("over 32 colours");
const eyes = (c) => { let n = 0; for (let y = 0; y < C; y++) for (let x = 1; x < C - 1; x++) { const i = (y * C + x) * 4; if (c[i + 3] && hex(c, i) === "fff3c4" && OUTLINES.has(hex(c, i - 4)) | OUTLINES.has(hex(c, i + 4)) ) n++; } return n; };
for (const d of DIRS) { const q = S[d], b = box(q.still);
  if (diff(q.still, q.idle[0])) fail(d + " idle 0"); if (diff(q.still, q.attack[0])) fail(d + " attack 0"); if (diff(q.still, q.attack[7])) fail(d + " attack 7"); if (diff(q.still, q.death[0])) fail(d + " death 0");
  if (diff(q.corpse, q.death[7])) fail(d + " corpse"); if (diff(q.death[6], q.death[7])) fail(d + " death 6/7"); if (b.y1 !== C - 8) fail(`${d} feet on ${b.y1}`);
  let off = 0; for (let y = 1; y < C - 1; y++) for (let x = 1; x < C - 1; x++) { const i = (y * C + x) * 4; if (q.still[i + 3] && (!q.still[i - 1] || !q.still[i + 7] || !q.still[i + 3 - C * 4] || !q.still[i + 3 + C * 4]) && !OUTLINES.has(hex(q.still, i))) off++; } if (off) fail(`${d}: ${off} edge pixels not outline`);
  const red = (c) => { let n = 0; for (let i = 0; i < c.length; i += 4) if (c[i + 3] && ["c8332b", "e8604a", "8f1f22"].includes(hex(c, i))) n++; return n; }, gold = (c) => { let n = 0; for (let i = 0; i < c.length; i += 4) if (c[i + 3] && ["c88c34", "e8b04b", "ffd97a"].includes(hex(c, i))) n++; return n; };
  const cb = box(q.corpse);
  console.log(`${d.padEnd(2)} still ${b.x1 - b.x0 + 1} x ${b.y1 - b.y0 + 1}, corpse ${cb.x1 - cb.x0 + 1} x ${cb.y1 - cb.y0 + 1}; red px idle ${q.idle.map(red)} | walk ${q.walk.map(red)}; gold px idle ${q.idle.map(gold)} | walk ${q.walk.map(gold)}`); }
for (const [a, b] of [["e", "w"], ["se", "sw"], ["ne", "nw"]]) { const f = Buffer.alloc(C * C * 4), B = S[b].still; for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) B.copy(f, (y * C + C - 1 - x) * 4, (y * C + x) * 4, (y * C + x) * 4 + 4); const n = diff(S[a].still, f); console.log(`${a} against ${b} mirrored: ${n} px differ`); if (n < 500) fail("a mirror"); }
console.log(bad ? `${bad} FAILURE(S)` : "all checks passed"); process.exit(bad ? 1 : 0);
