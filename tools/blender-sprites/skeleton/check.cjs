// Independent contract check for skeleton/out (shares no code with skeleton.py).   node check.cjs [dir]
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const OUT = process.argv[2] || path.join(__dirname, "out"), OLD = path.join(__dirname, "..", "..", "..", "public", "sprites", "pixel");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], ANIMS = ["idle", "walk", "attack", "death"];
let bad = 0; const fail = (m) => { bad++; console.log("FAIL " + m); };
const want = [];
for (const d of DIRS) { want.push([`skeleton_${d}.png`, 80]); for (const a of ANIMS) want.push([`skeleton_${d}_${a}.png`, 640]); want.push([`skeleton_corpse_${d}.png`, 80]); }
const have = fs.readdirSync(OUT).filter((f) => /^skeleton_.*\.png$/.test(f));
if (have.length !== 48) fail(`sprite file count ${have.length}, wanted 48`);
const im = {}, colours = new Set(); let minL = 99, minR = 99, minT = 99, lowest = 0;
const cell = (p, f) => { const o = Buffer.alloc(80 * 80 * 4); for (let y = 0; y < 80; y++) p.data.copy(o, y * 320, (y * p.w + f * 80) * 4, (y * p.w + f * 80 + 80) * 4); return o; };
const box = (c) => { let x0 = 80, x1 = -1, y0 = 80, y1 = -1; for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) if (c[(y * 80 + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x0, x1, y0, y1 }; };
for (const [f, w] of want) {
  const fp = path.join(OUT, f); if (!fs.existsSync(fp)) { fail("missing " + f); continue; }
  const p = decode(fp); im[f] = p;
  if (p.w !== w || p.h !== 80) fail(`${f} is ${p.w}x${p.h}`);
  for (let i = 0; i < p.data.length; i += 4) { const a = p.data[i + 3]; if (a !== 0 && a !== 255) { fail(`${f} alpha ${a}`); break; } if (a) colours.add((p.data[i] << 16) | (p.data[i + 1] << 8) | p.data[i + 2]); }
  for (let fr = 0; fr < w / 80; fr++) { const b = box(cell(p, fr)); if (b.x1 < 0) { fail(`${f} frame ${fr} empty`); continue; }
    if (b.y1 >= 79) fail(`${f} frame ${fr} touches row 79`); if (b.y1 > 72) fail(`${f} frame ${fr} goes below row 72 (row ${b.y1})`);
    if (b.x0 < 3 || 79 - b.x1 < 3 || b.y0 < 3) fail(`${f} frame ${fr} margin L${b.x0} R${79 - b.x1} T${b.y0}`);
    minL = Math.min(minL, b.x0); minR = Math.min(minR, 79 - b.x1); minT = Math.min(minT, b.y0); lowest = Math.max(lowest, b.y1); }
}
if (colours.size > 32) fail(`${colours.size} colours`);
const same = (a, b) => Buffer.compare(a, b) === 0;
for (const d of DIRS) {
  const st = im[`skeleton_${d}.png`], id = im[`skeleton_${d}_idle.png`], at = im[`skeleton_${d}_attack.png`], de = im[`skeleton_${d}_death.png`], co = im[`skeleton_corpse_${d}.png`], wk = im[`skeleton_${d}_walk.png`];
  if (!st || !id || !at || !de || !co) continue;
  const s0 = cell(st, 0), b = box(s0);
  if (!same(s0, cell(id, 0))) fail(`${d}: idle frame 0 is not the still`);
  if (!same(s0, cell(at, 0))) fail(`${d}: attack frame 0 is not the still`);
  if (!same(s0, cell(at, 7))) fail(`${d}: attack frame 7 is not the still`);
  if (!same(cell(co, 0), cell(de, 7))) fail(`${d}: corpse is not the last death frame`);
  if (b.y1 !== 72) fail(`${d}: still's lowest row is ${b.y1}`);
  // feet planted in the attack: the columns occupied on the ground rows 71..72 must not move
  const foot = (c) => { let s = ""; for (let y = 71; y <= 72; y++) for (let x = 0; x < 80; x++) s += c[(y * 80 + x) * 4 + 3] ? "#" : "."; return s; };
  const f0 = foot(s0); let moved = []; for (let fr = 1; fr < 7; fr++) { const f1 = foot(cell(at, fr)); let n = 0; for (let i = 0; i < f0.length; i++) if (f0[i] !== f1[i]) n++; moved.push(n); }
  // mirror test: w/nw/sw must not be the flipped e/ne/se
  const MIR = { w: "e", nw: "ne", sw: "se" }; let mir = "";
  if (MIR[d]) { const o = cell(im[`skeleton_${MIR[d]}.png`], 0); let diff = 0; for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) { const p = (y * 80 + x) * 4, q = (y * 80 + 79 - x) * 4; if (s0[p + 3] !== o[q + 3] || (s0[p + 3] && (s0[p] !== o[q] || s0[p + 1] !== o[q + 1] || s0[p + 2] !== o[q + 2]))) diff++; } mir = `  differs from flipped ${MIR[d]} in ${diff} px`; if (!diff) fail(`${d} is a mirror of ${MIR[d]}`); }
  // body height from the idle/walk-free still: rows of bone-coloured skull top to feet is the whole box only when the sword is below the skull
  let cx = 0, n = 0; for (let y = 68; y <= 72; y++) for (let x = 0; x < 80; x++) if (s0[(y * 80 + x) * 4 + 3]) { cx += x; n++; }
  console.log(`${d.padEnd(2)} still box rows ${b.y0}..${b.y1} cols ${b.x0}..${b.x1}; ground-row px changed in attack 1..6: ${moved.join(",")}${mir}`);
}
console.log(`files ${have.length}; colours ${colours.size}; smallest margins L${minL} R${minR} T${minT}; lowest row ${lowest}`);
for (const d of ["se", "ne", "sw", "nw"]) { const f = path.join(OLD, `skeleton_${d}.png`); if (fs.existsSync(f)) { const p = decode(f), b = box(cell(p, 0)); console.log(`old ${d}: rows ${b.y0}..${b.y1} (${b.y1 - b.y0 + 1} px) cols ${b.x0}..${b.x1}`); } }
console.log(bad ? `${bad} FAILURES` : "ALL CHECKS PASS");
