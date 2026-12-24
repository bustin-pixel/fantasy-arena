// Independent check of the Bloater / Bloatling sprite files. Uses none of the builder's code:
// it only reads the PNGs that were written.
//   node check.cjs            (both units)
//   node check.cjs bloater    (one)
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const UNITS = { bloater: 160, bloatling: 80 };
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const CLIPS = ["idle", "walk", "attack", "death"];
const OUTLINE = "262a12";
let bad = 0;
const fail = (m) => { bad++; console.log("  FAIL " + m); };

function cell(im, f, C) {            // -> Uint8 view of one cell, as rows of RGBA
  const out = Buffer.alloc(C * C * 4);
  for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) {
    const s = (y * im.w + f * C + x) * 4;
    out[(y * C + x) * 4] = im.data[s]; out[(y * C + x) * 4 + 1] = im.data[s + 1];
    out[(y * C + x) * 4 + 2] = im.data[s + 2]; out[(y * C + x) * 4 + 3] = im.data[s + 3];
  }
  return out;
}
const same = (a, b) => Buffer.compare(a, b) === 0;
function box(c, C) {                 // bounding box of the opaque pixels
  let x0 = C, x1 = -1, y0 = C, y1 = -1;
  for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) if (c[(y * C + x) * 4 + 3]) {
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  return { x0, x1, y0, y1 };
}
function flip(c, C) {
  const o = Buffer.alloc(c.length);
  for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) c.copy(o, (y * C + (C - 1 - x)) * 4, (y * C + x) * 4, (y * C + x) * 4 + 4);
  return o;
}
function diff(a, b) { let n = 0; for (let i = 0; i < a.length; i += 4) if (a[i] !== b[i] || a[i + 1] !== b[i + 1] || a[i + 2] !== b[i + 2] || a[i + 3] !== b[i + 3]) n++; return n; }

for (const unit of (process.argv[2] ? [process.argv[2]] : Object.keys(UNITS))) {
  const C = UNITS[unit], dir = path.join(__dirname, "out", unit);
  console.log(`== ${unit}: cell ${C}, anchor (${C / 2}, ${C - 8})  [${dir}]`);
  const want = [];
  for (const d of DIRS) {
    want.push(`${unit}_${d}.png`, `${unit}_corpse_${d}.png`);
    for (const a of CLIPS) want.push(`${unit}_${d}_${a}.png`);
  }
  const have = fs.readdirSync(dir).filter((f) => f.startsWith(unit + "_") && f.endsWith(".png"));
  const missing = want.filter((f) => !have.includes(f)), extra = have.filter((f) => !want.includes(f));
  if (missing.length) fail("missing: " + missing.join(" "));
  if (extra.length) fail("unexpected: " + extra.join(" "));
  console.log(`  files: ${have.length} (wanted ${want.length})`);
  const colours = new Set(), alphas = new Set();
  let minL = 1e9, minR = 1e9, minT = 1e9, where = {}, cells = 0;
  const C_ = {};                       // every cell, by name
  for (const f of want) {
    if (missing.includes(f)) continue;
    const im = decode(path.join(dir, f));
    const strip = CLIPS.some((a) => f.endsWith(`_${a}.png`));
    const n = strip ? 8 : 1;
    if (im.w !== n * C || im.h !== C) fail(`${f}: ${im.w}x${im.h}, wanted ${n * C}x${C}`);
    for (let i = 0; i < im.data.length; i += 4) {
      alphas.add(im.data[i + 3]);
      if (im.data[i + 3]) colours.add(((im.data[i] << 16) | (im.data[i + 1] << 8) | im.data[i + 2]).toString(16).padStart(6, "0"));
    }
    for (let k = 0; k < n; k++) {
      const c = cell(im, k, C); cells++;
      C_[strip ? `${f}#${k}` : f] = c;
      const b = box(c, C);
      if (b.x1 < 0) { fail(`${f} frame ${k}: empty`); continue; }
      if (b.y1 >= C - 1) fail(`${f} frame ${k}: the last row is not empty`);
      if (b.y1 > C - 8) fail(`${f} frame ${k}: pixels below the ground row (lowest row ${b.y1})`);
      const L = b.x0, R = C - 1 - b.x1, T = b.y0;
      if (L < 3 || R < 3 || T < 3) fail(`${f} frame ${k}: margins L ${L} R ${R} T ${T}`);
      if (L < minL) { minL = L; where.L = `${f}#${k}`; } if (R < minR) { minR = R; where.R = `${f}#${k}`; } if (T < minT) { minT = T; where.T = `${f}#${k}`; }
    }
  }
  console.log(`  cells checked: ${cells}`);
  console.log(`  alpha values: ${[...alphas].sort((a, b) => a - b).join(", ")}` + ([...alphas].every((a) => a === 0 || a === 255) ? "" : "   <-- not hard"));
  if (![...alphas].every((a) => a === 0 || a === 255)) fail("alpha other than 0 / 255");
  console.log(`  colours: ${colours.size}` + (colours.size > 32 ? "   <-- over 32" : ""));
  if (colours.size > 32) fail("more than 32 colours");
  console.log(`  smallest margins over every cell: left ${minL} (${where.L}), right ${minR} (${where.R}), top ${minT} (${where.T})`);
  for (const d of DIRS) {
    const st = C_[`${unit}_${d}.png`]; if (!st) continue;
    const b = box(st, C);
    const eq = (name, k) => C_[`${unit}_${d}_${name}.png#${k}`];
    if (!same(st, eq("idle", 0))) fail(`${d}: idle frame 0 is not the still (${diff(st, eq("idle", 0))} px)`);
    if (!same(st, eq("attack", 0))) fail(`${d}: attack frame 0 is not the still (${diff(st, eq("attack", 0))} px)`);
    if (!same(st, eq("attack", 7))) fail(`${d}: attack frame 7 is not the still (${diff(st, eq("attack", 7))} px)`);
    if (!same(C_[`${unit}_corpse_${d}.png`], eq("death", 7))) fail(`${d}: the corpse is not the last death frame`);
    if (!same(eq("death", 6), eq("death", 7))) fail(`${d}: death frames 6 and 7 differ (${diff(eq("death", 6), eq("death", 7))} px)`);
    if (b.y1 !== C - 8) fail(`${d}: the still's lowest row is ${b.y1}, wanted ${C - 8}`);
    // the body's outline: every opaque pixel of the still that touches transparency is the outline colour
    let edge = 0, off = 0;
    for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) {
      const i = (y * C + x) * 4; if (!st[i + 3]) continue;
      const tr = (xx, yy) => xx < 0 || yy < 0 || xx >= C || yy >= C || !st[(yy * C + xx) * 4 + 3];
      if (tr(x - 1, y) || tr(x + 1, y) || tr(x, y - 1) || tr(x, y + 1)) {
        edge++;
        if (((st[i] << 16) | (st[i + 1] << 8) | st[i + 2]).toString(16).padStart(6, "0") !== OUTLINE) off++;
      }
    }
    // feet planted: the ground row of every attack frame is the still's
    const lows = []; for (let k = 0; k < 8; k++) lows.push(box(eq("attack", k), C).y1);
    if (lows.some((v) => v !== C - 8)) fail(`${d}: attack lowest rows ${lows.join(",")}`);
    const wl = []; for (let k = 0; k < 8; k++) wl.push(box(eq("walk", k), C).y1);
    console.log(`  ${d.padEnd(2)} still ${b.x1 - b.x0 + 1} x ${b.y1 - b.y0 + 1} px, rows ${b.y0}..${b.y1}, cols ${b.x0}..${b.x1}; edge pixels ${edge}, not outline colour ${off}; ` +
      `walk 7->0 changes ${diff(eq("walk", 7), eq("walk", 0))} px, idle 7->0 ${diff(eq("idle", 7), eq("idle", 0))} px; walk lowest rows ${wl.join(",")}`);
    if (off) fail(`${d}: ${off} edge pixels of the still are not the outline colour`);
  }
  // no view is a mirror of another
  for (const [a, b] of [["e", "w"], ["se", "sw"], ["ne", "nw"], ["s", "s"], ["n", "n"]]) {
    const A = C_[`${unit}_${a}.png`], B = C_[`${unit}_${b}.png`]; if (!A || !B) continue;
    const n = diff(A, flip(B, C));
    console.log(`  ${a} against ${b} mirrored: ${n} px differ` + (n === 0 ? "   <-- a mirror" : ""));
    if (n === 0 && a !== b) fail(`${a} is a mirror of ${b}`);
  }
  for (const f of ["all.gif", "lineup.png", "eight.png", "corpses.png", "compare.png"])
    console.log(`  ${f}: ${fs.existsSync(path.join(dir, f)) ? fs.statSync(path.join(dir, f)).size + " bytes" : "MISSING"}`);
}
console.log(bad ? `\n${bad} FAILURE(S)` : "\nall checks passed");
process.exit(bad ? 1 : 0);
