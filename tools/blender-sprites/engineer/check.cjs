// Independent check of the finished sprite files (shares no code with the builders).
//   node check.cjs            checks out/engineer (id engineer) and out/turret (id turret)
//   node check.cjs <id> <dir>   checks one other folder, e.g. engineer out/engineer_short
// Per unit: 48 files, sizes, alpha 0/255 only, <= 32 colours, row 79 empty, >= 3 px clear left/right/top in every
// cell, nothing below row 72, the still stands on row 72, idle 0 = attack 0 = attack 7 = still, corpse = death 7,
// no facing is the mirror of another; turret only: walk strip = idle strip.
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], ANIMS = ["idle", "walk", "attack", "death"];
const MIRROR = { s: "s", n: "n", se: "sw", sw: "se", e: "w", w: "e", ne: "nw", nw: "ne" };
let bad = 0;
const fail = (m) => { bad++; console.log("  FAIL " + m); };
function cell(im, i) {                      // -> {px: Uint8Array(80*80*4)} of cell i of a strip (or the whole still)
  const out = new Uint8Array(80 * 80 * 4);
  for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) {
    const s = (y * im.w + i * 80 + x) * 4, d = (y * 80 + x) * 4;
    for (let k = 0; k < 4; k++) out[d + k] = im.data[s + k];
  }
  return out;
}
const diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2] || a[i + 3] !== b[i + 3]) n++; return n; };
const flip = (a) => { const o = new Uint8Array(a.length); for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) for (let k = 0; k < 4; k++) o[(y * 80 + x) * 4 + k] = a[(y * 80 + 79 - x) * 4 + k]; return o; };
function bounds(c) { let x0 = 99, x1 = -1, y0 = 99, y1 = -1; for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) if (c[(y * 80 + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x0, x1, y0, y1 }; }
const SETS = process.argv.length > 3 ? [[process.argv[2], process.argv[3]]] : [["engineer", "out/engineer"], ["turret", "out/turret"]];
for (const [id, dir] of SETS) {
  console.log(`== ${id} (${dir})`);
  const D = path.join(__dirname, dir), colours = new Set(), alphas = new Set();
  const want = [];
  for (const d of DIRS) { want.push([`${id}_${d}.png`, 80]); for (const a of ANIMS) want.push([`${id}_${d}_${a}.png`, 640]); want.push([`${id}_corpse_${d}.png`, 80]); }
  const im = {}; let have = 0, minL = 99, minR = 99, minT = 99, maxB = 0, worst = "", cells = 0;
  for (const [f, w] of want) {
    const p = path.join(D, f);
    if (!fs.existsSync(p)) { fail("missing " + f); continue; }
    have++;
    const m = decode(p); im[f] = m;
    if (m.w !== w || m.h !== 80) fail(`${f} is ${m.w}x${m.h}, wanted ${w}x80`);
    for (let i = 0; i < m.data.length; i += 4) { alphas.add(m.data[i + 3]); if (m.data[i + 3]) colours.add((m.data[i] << 16) | (m.data[i + 1] << 8) | m.data[i + 2]); }
    for (let i = 0; i < m.w / 80; i++) {
      const c = cell(m, i), b = bounds(c); cells++;
      if (b.x1 < 0) { fail(`${f} cell ${i} is empty`); continue; }
      const L = b.x0, R = 79 - b.x1, T = b.y0;
      if (Math.min(L, R, T) < Math.min(minL, minR, minT)) worst = `${f} cell ${i}`;
      minL = Math.min(minL, L); minR = Math.min(minR, R); minT = Math.min(minT, T); maxB = Math.max(maxB, b.y1);
      if (L < 3 || R < 3 || T < 3) fail(`${f} cell ${i}: margins left ${L} right ${R} top ${T}`);
      if (b.y1 > 72) fail(`${f} cell ${i}: pixels down to row ${b.y1} (ground row is 72)`);
      if (b.y1 === 79) fail(`${f} cell ${i}: row 79 is not empty`);
    }
  }
  console.log(`  files ${have}/48; cells ${cells}; alpha values {${[...alphas].sort((a, b) => a - b)}}; colours ${colours.size}`);
  if (have !== 48) fail("file count");
  if ([...alphas].some((a) => a !== 0 && a !== 255)) fail("alpha other than 0/255");
  if (colours.size > 32) fail("more than 32 colours");
  console.log(`  smallest margins anywhere: left ${minL}, right ${minR}, top ${minT} (${worst}); lowest row used ${maxB}`);
  const heights = [];
  for (const d of DIRS) {
    const st = im[`${id}_${d}.png`]; if (!st) continue;
    const s = cell(st, 0), b = bounds(s); heights.push(`${d} ${b.y0}..${b.y1}`);
    if (b.y1 !== 72) fail(`${d} still: lowest row ${b.y1}, wanted 72`);
    const eq = (name, f, i, what) => { const m = im[f]; if (!m) return; const n = diff(cell(m, i), what); if (n) fail(`${f} frame ${i} differs from ${name} in ${n} px`); };
    eq("the still", `${id}_${d}_idle.png`, 0, s); eq("the still", `${id}_${d}_attack.png`, 0, s); eq("the still", `${id}_${d}_attack.png`, 7, s);
    const co = im[`${id}_corpse_${d}.png`]; if (co) eq("the corpse", `${id}_${d}_death.png`, 7, cell(co, 0));
    if (id === "turret" && im[`${id}_${d}_walk.png`] && im[`${id}_${d}_idle.png`]) for (let i = 0; i < 8; i++) eq("idle", `${id}_${d}_walk.png`, i, cell(im[`${id}_${d}_idle.png`], i));
    if (id !== "turret" && im[`${id}_${d}_walk.png`]) { let mv = 0; for (let i = 0; i < 8; i++) mv += diff(cell(im[`${id}_${d}_walk.png`], i), cell(im[`${id}_${d}_walk.png`], (i + 1) % 8)) > 0; if (mv < 8) fail(`${d} walk: only ${mv}/8 steps change anything`); }
    const at = im[`${id}_${d}_attack.png`]; if (at && diff(cell(at, 3), s) === 0) fail(`${d} attack frame 3 is the still`);
    const mo = im[`${id}_${MIRROR[d]}.png`];
    if (mo && MIRROR[d] !== d) { const n = diff(flip(s), cell(mo, 0)); if (n === 0) fail(`${d} still is an exact mirror of ${MIRROR[d]}`); else if (d < MIRROR[d]) console.log(`  ${d} vs mirrored ${MIRROR[d]}: ${n} px differ`); }
  }
  console.log("  still rows: " + heights.join(", "));
}
console.log(bad ? `\n${bad} FAILURE(S)` : "\nALL CHECKS PASSED");
process.exit(bad ? 1 : 0);
