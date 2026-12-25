// Independent contract check for zombie_shambler/out (shares no code with zombie_shambler.py).   node check.cjs [dir] [--marks]
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const args = process.argv.slice(2), MARKS = args.includes("--marks");
const OUT = args.find((a) => !a.startsWith("--")) || path.join(__dirname, "out"), U = "zombie_shambler", CELL = 80;
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], ANIMS = ["idle", "walk", "attack", "death"];
let bad = 0; const fail = (m) => { bad++; console.log("FAIL " + m); };
const want = [];
for (const d of DIRS) { want.push([`${U}_${d}.png`, CELL]); for (const a of ANIMS) want.push([`${U}_${d}_${a}.png`, CELL * 8]); want.push([`${U}_corpse_${d}.png`, CELL]); }
const have = fs.readdirSync(OUT).filter((f) => f.startsWith(U + "_") && f.endsWith(".png"));
if (have.length !== 48) fail(`sprite file count ${have.length}, wanted 48`);
for (const f of have) if (!want.some((w) => w[0] === f)) fail("unexpected file " + f);
const im = {}, colours = new Set(); let minL = 99, minR = 99, minT = 99, lowest = 0;
const cell = (p, f) => { const o = Buffer.alloc(CELL * CELL * 4); for (let y = 0; y < CELL; y++) p.data.copy(o, y * CELL * 4, (y * p.w + f * CELL) * 4, (y * p.w + f * CELL + CELL) * 4); return o; };
const box = (c) => { let x0 = CELL, x1 = -1, y0 = CELL, y1 = -1; for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) if (c[(y * CELL + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x0, x1, y0, y1 }; };
const count = (c, hex) => { const r = parseInt(hex.slice(0, 2), 16), g = parseInt(hex.slice(2, 4), 16), b = parseInt(hex.slice(4), 16); let n = 0; for (let i = 0; i < c.length; i += 4) if (c[i + 3] && c[i] === r && c[i + 1] === g && c[i + 2] === b) n++; return n; };
for (const [f, w] of want) {
  const fp = path.join(OUT, f); if (!fs.existsSync(fp)) { fail("missing " + f); continue; }
  const p = decode(fp); im[f] = p;
  if (p.w !== w || p.h !== CELL) fail(`${f} is ${p.w}x${p.h}`);
  for (let i = 0; i < p.data.length; i += 4) { const a = p.data[i + 3]; if (a !== 0 && a !== 255) { fail(`${f} alpha ${a}`); break; } if (a) colours.add((p.data[i] << 16) | (p.data[i + 1] << 8) | p.data[i + 2]); }
  for (let fr = 0; fr < w / CELL; fr++) { const c = cell(p, fr), b = box(c); if (b.x1 < 0) { fail(`${f} frame ${fr} empty`); continue; }
    for (let x = 0; x < CELL; x++) if (c[(79 * CELL + x) * 4 + 3]) { fail(`${f} frame ${fr} has pixels on row 79`); break; }
    if (b.y1 > 72) fail(`${f} frame ${fr} goes below row 72 (row ${b.y1})`);
    if (b.x0 < 3 || 79 - b.x1 < 3 || b.y0 < 3) fail(`${f} frame ${fr} margin L${b.x0} R${79 - b.x1} T${b.y0}`);
    minL = Math.min(minL, b.x0); minR = Math.min(minR, 79 - b.x1); minT = Math.min(minT, b.y0); lowest = Math.max(lowest, b.y1); }
}
if (colours.size > 32) fail(`${colours.size} colours`);
const same = (a, b) => Buffer.compare(a, b) === 0;
const diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (a[i + 3] !== b[i + 3] || (a[i + 3] && (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2]))) n++; return n; };
for (const d of DIRS) {
  const g = (s) => im[`${U}_${d}${s}.png`];
  const st = g(""), id = g("_idle"), at = g("_attack"), de = g("_death"), wk = g("_walk"), co = im[`${U}_corpse_${d}.png`];
  if (!st || !id || !at || !de || !co || !wk) continue;
  const s0 = cell(st, 0), b = box(s0);
  if (!same(s0, cell(id, 0))) fail(`${d}: idle frame 0 is not the still`);
  if (!same(s0, cell(at, 0))) fail(`${d}: attack frame 0 is not the still`);
  if (!same(s0, cell(at, 7))) fail(`${d}: attack frame 7 is not the still`);
  if (!same(s0, cell(de, 0))) fail(`${d}: death frame 0 is not the still`);
  if (!same(cell(de, 6), cell(de, 7))) fail(`${d}: death frames 6 and 7 differ`);
  if (!same(cell(co, 0), cell(de, 7))) fail(`${d}: corpse is not the last death frame`);
  if (b.y1 !== 72) fail(`${d}: still's lowest row is ${b.y1}`);
  // feet planted in the attack: what stands on the ground rows 69..72 must not move
  const foot = (c) => { let s = ""; for (let y = 69; y <= 72; y++) for (let x = 0; x < CELL; x++) s += c[(y * CELL + x) * 4 + 3] ? "#" : "."; return s; };
  const f0 = foot(s0), moved = []; for (let fr = 1; fr < 7; fr++) { const f1 = foot(cell(at, fr)); let n = 0; for (let i = 0; i < f0.length; i++) if (f0[i] !== f1[i]) n++; moved.push(n); }
  // mirror test: w/nw/sw must not be the flipped e/ne/se
  const MIR = { w: "e", nw: "ne", sw: "se" }; let mir = "";
  if (MIR[d]) { const o = cell(im[`${U}_${MIR[d]}.png`], 0); let n = 0; for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const p = (y * CELL + x) * 4, q = (y * CELL + 79 - x) * 4; if (s0[p + 3] !== o[q + 3] || (s0[p + 3] && (s0[p] !== o[q] || s0[p + 1] !== o[q + 1] || s0[p + 2] !== o[q + 2]))) n++; } mir = `  differs from flipped ${MIR[d]} in ${n} px`; if (!n) fail(`${d} is a mirror of ${MIR[d]}`); }
  console.log(`${d.padEnd(2)} still rows ${b.y0}..${b.y1} (${b.y1 - b.y0 + 1} px) cols ${b.x0}..${b.x1}; feet-row px changed in attack 1..6: ${moved.join(",")}; loop seams idle 7>0 ${diff(cell(id, 7), cell(id, 0))} px, walk 7>0 ${diff(cell(wk, 7), cell(wk, 0))} px${mir}`);
  if (MARKS) for (const [a, p] of [["idle", id], ["walk", wk], ["attack", at], ["death", de]]) {
    const row = (hex) => Array.from({ length: 8 }, (_, fr) => count(cell(p, fr), hex)).join(" ");
    console.log(`   ${a.padEnd(6)} eye ${row("dde3ec")} | socket ${row("17141f")} | rib ${row("a89e7f")} | hole ${row("3a1114")} | gore ${row("5e1a1c")}`);
  }
}
console.log(`files ${have.length}; colours ${colours.size}; smallest margins L${minL} R${minR} T${minT}; lowest row ${lowest}`);
console.log(bad ? `${bad} FAILURES` : "ALL CHECKS PASS");
