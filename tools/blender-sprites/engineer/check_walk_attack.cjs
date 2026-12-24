// Independent check of the Engineer's walk_attack strips (shares no code with the builder).
//   node check_walk_attack.cjs [folder = out/engineer]
// The 48 game files byte for byte against public/sprites/pixel/blender (read only) and against out_before_walkattack;
// the 8 new strips: size, alpha 0/255, no colour the unit does not already use, row 79 empty, nothing below row 72,
// >= 3 px clear left/right/top, every frame step and the loop 7 -> 0 changes something, no facing a mirror of another;
// and against the attack moved down by the bob (BOB below, px the body is DOWN on each frame): pixels differing above
// the legs (row HIP + bob), the margins, and (for information only: a near foot stepping forward shows lower in the picture than
// the far one it replaces) how far the left and right edges of rows 68+ stand from the attack's.
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const D = path.resolve(process.argv[2] || path.join(__dirname, "out", "engineer"));
const GAME = path.join(__dirname, "..", "..", "..", "public", "sprites", "pixel", "blender"), BEFORE = path.join(__dirname, "out_before_walkattack", "engineer");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], MIRROR = { s: "s", n: "n", se: "sw", sw: "se", e: "w", w: "e", ne: "nw", nw: "ne" };
const DOWN = [1, 0, 0, 1, 1, 0, 0, 1], HIP = 58;
let bad = 0; const fail = (m) => { bad++; console.log("  FAIL " + m); };
const old = fs.readdirSync(GAME).filter((f) => /^engineer_.*\.png$/.test(f));
let g = 0, b = 0;
for (const f of old) { const mine = fs.readFileSync(path.join(D, f)); if (mine.equals(fs.readFileSync(path.join(GAME, f)))) g++; if (mine.equals(fs.readFileSync(path.join(BEFORE, f)))) b++; }
console.log(`the game's engineer files: ${old.length}; byte-identical here: ${g}; byte-identical to the backup: ${b}`);
if (old.length !== 48 || g !== 48 || b !== 48) fail("the 48 existing files are not all identical");
const px = (im, f, x, y) => { const i = (y * im.w + f * 80 + x) * 4; return im.data[i + 3] ? (im.data[i] << 16) | (im.data[i + 1] << 8) | im.data[i + 2] : -1; };
const known = new Set(), fresh = new Set(), alphas = new Set();
for (const f of old) { const m = decode(path.join(D, f)); for (let i = 0; i < m.data.length; i += 4) if (m.data[i + 3]) known.add((m.data[i] << 16) | (m.data[i + 1] << 8) | m.data[i + 2]); }
let minL = 99, minR = 99, minT = 99, n = 0;
for (const d of DIRS) {
  const p = path.join(D, `engineer_${d}_walk_attack.png`);
  if (!fs.existsSync(p)) { fail("missing " + p); continue; }
  n++;
  const W = decode(p), A = decode(path.join(D, `engineer_${d}_attack.png`)), M = decode(path.join(D, `engineer_${MIRROR[d]}_walk_attack.png`));
  if (W.w !== 640 || W.h !== 80) fail(`${d}: ${W.w}x${W.h}`);
  for (let i = 0; i < W.data.length; i += 4) { alphas.add(W.data[i + 3]); if (W.data[i + 3]) { const c = (W.data[i] << 16) | (W.data[i + 1] << 8) | W.data[i + 2]; if (!known.has(c)) fresh.add(c); } }
  const up = [], low = [], bot = [], feet = [];
  let mirror = MIRROR[d] !== d;
  for (let f = 0; f < 8; f++) {
    let x0 = 99, x1 = -1, y0 = 99, y1 = -1, above = 0, below = 0, step = 0, fw0 = 99, fw1 = -1, fa0 = 99, fa1 = -1;
    for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) {
      const w = px(W, f, x, y), a = y - DOWN[f] >= 0 ? px(A, f, x, y - DOWN[f]) : -1;
      if (w >= 0) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); if (y >= 68) { fw0 = Math.min(fw0, x); fw1 = Math.max(fw1, x); } }
      if (a >= 0 && y >= 68) { fa0 = Math.min(fa0, x); fa1 = Math.max(fa1, x); }
      if (w !== a) (y < HIP + DOWN[f] ? above++ : below++);
      if (w !== px(W, (f + 1) % 8, x, y)) step++;
      if (mirror && w !== px(M, f, 79 - x, y)) mirror = false;
    }
    if (y1 > 72) fail(`${d} frame ${f}: pixels down to row ${y1}`);
    if (x0 < 3 || 79 - x1 < 3 || y0 < 3) fail(`${d} frame ${f}: margins left ${x0} right ${79 - x1} top ${y0}`);
    if (!step) fail(`${d}: frame ${f} -> ${(f + 1) % 8} changes nothing`);
    if (!below) fail(`${d} frame ${f}: the legs are the attack's`);
    minL = Math.min(minL, x0); minR = Math.min(minR, 79 - x1); minT = Math.min(minT, y0);
    up.push(above); low.push(below); bot.push(y1); feet.push(`${fw0 - fa0 >= 0 ? "+" : ""}${fw0 - fa0}/${fw1 - fa1 >= 0 ? "+" : ""}${fw1 - fa1}`);
  }
  if (mirror) fail(`${d} is an exact mirror of ${MIRROR[d]}`);
  console.log(`${d.padStart(2)}: px differing from the attack moved down by the bob, above row ${HIP}+bob: [${up}] = ${up.reduce((a, c) => a + c, 0)}; below: [${low}]; lowest row: [${bot}]; rows 68+ left/right edge against the attack's: [${feet.join(" ")}]`);
}
console.log(`strips ${n}/8; alpha values {${[...alphas].sort((a, c) => a - c)}}; colours the unit did not already use: ${fresh.size}; smallest margins: left ${minL}, right ${minR}, top ${minT}`);
if (n !== 8) fail("strip count");
if ([...alphas].some((a) => a !== 0 && a !== 255)) fail("alpha other than 0/255");
if (fresh.size) fail("new colours: " + [...fresh].map((c) => c.toString(16).padStart(6, "0")));
console.log(bad ? `\n${bad} FAILURE(S)` : "\nALL CHECKS PASSED");
process.exit(bad ? 1 : 0);
