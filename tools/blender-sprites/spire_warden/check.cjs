// Independent check of the Eclipse Warden's files. Uses none of the builder's code: it only reads the PNGs.
//   node check.cjs
const fs = require("fs"), path = require("path");
const { decode } = require("../sheets/briefs/png.cjs");
const U = "eclipse_warden", C = 160, dir = path.join(__dirname, "out");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIPS = ["idle", "walk", "attack", "walk_attack", "death"];
let bad = 0;
const fail = (m) => { bad++; console.log("  FAIL " + m); };
const hex = (c, i) => ((c[i] << 16) | (c[i + 1] << 8) | c[i + 2]).toString(16).padStart(6, "0");

function cells(name, n, size) {
  const im = decode(path.join(dir, name));
  if (im.w !== n * size || im.h !== size) fail(`${name} is ${im.w}x${im.h}`);
  return [...Array(n).keys()].map((f) => {
    const o = Buffer.alloc(size * size * 4);
    for (let y = 0; y < size; y++) im.data.copy(o, y * size * 4, (y * im.w + f * size) * 4, (y * im.w + f * size + size) * 4);
    return o;
  });
}
function box(c, size) {
  let x0 = size, x1 = -1, y0 = size, y1 = -1;
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) if (c[(y * size + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  return { x0, x1, y0, y1 };
}
const diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if ((a[i + 3] || b[i + 3]) && a.readUInt32LE(i) !== b.readUInt32LE(i)) n++; return n; };

// ---- the files
const want = [];
for (const d of DIRS) { want.push(`${U}_${d}.png`, `${U}_corpse_${d}.png`); for (const a of CLIPS) want.push(`${U}_${d}_${a}.png`); }
const have = fs.readdirSync(dir).filter((f) => f.startsWith(U + "_") && f.endsWith(".png"));
console.log(`files ${have.length}, wanted ${want.length}`);
for (const f of want) if (!have.includes(f)) fail("missing " + f);
for (const f of have) if (!want.includes(f)) fail("extra " + f);

// ---- every frame: alpha, colours, margins, the ground row
const cols = new Set();
let least = [1e9, ""];
function scan(name, n, size, below) {
  const L = cells(name, n, size);
  L.forEach((c, k) => {
    const b = box(c, size);
    if (b.x1 < 0) return fail(`${name} ${k} empty`);
    for (let i = 0; i < c.length; i += 4) { if (c[i + 3] !== 0 && c[i + 3] !== 255) fail(`${name} ${k} soft alpha`); if (c[i + 3]) cols.add(hex(c, i)); }
    const m = Math.min(b.x0, size - 1 - b.x1, b.y0);
    if (m < least[0]) least = [m, `${name} frame ${k}`];
    if (m < 3) fail(`${name} ${k} margin ${m}`);
    if (b.y1 > size - 8 + below) fail(`${name} ${k} lowest row ${b.y1}`);
  });
  return L;
}
const S = {};
for (const d of DIRS) {
  const q = (S[d] = { still: scan(`${U}_${d}.png`, 1, C, 0)[0], corpse: scan(`${U}_corpse_${d}.png`, 1, C, 4)[0] });
  for (const a of CLIPS) q[a] = scan(`${U}_${d}_${a}.png`, 8, C, a === "death" ? 4 : 1);
  if (diff(q.still, q.idle[0])) fail(d + " idle 0 is not the still");
  if (diff(q.still, q.attack[0]) || diff(q.still, q.attack[7])) fail(d + " attack 0/7 is not the still");
  if (diff(q.still, q.death[0])) fail(d + " death 0 is not the still");
  if (diff(q.death[6], q.death[7]) || diff(q.corpse, q.death[7])) fail(d + " death 6/7/corpse differ");
  const b = box(q.still, C);
  if (b.y1 !== C - 8) fail(`${d} feet on row ${b.y1}`);
  // loops: the step from the last frame to the first is no bigger than the biggest step inside
  const step = (L) => L.map((c, f) => diff(c, L[(f + 1) % 8]));
  const lp = ["idle", "walk", "walk_attack"].map((a) => { const s = step(q[a]); return `${a} ${s[7]} (inside up to ${Math.max(...s.slice(0, 7))})`; });
  console.log(`${d.padEnd(2)} still ${b.x1 - b.x0 + 1} x ${b.y1 - b.y0 + 1}; px changing from last frame to first: ${lp.join(", ")}`);
}
const K = scan(`enter/${U}_s_kneel.png`, 16, C, 3), A = scan(`enter/${U}_arrow.png`, 4, 96, 0);
if (diff(K[15], S.s.still)) fail("the kneel strip does not end on the still");
if (box(K[10], C).y0 >= box(S.s.still, C).y0) fail("kneel 10 is not taller than the still");
console.log(`arrow: ${A.map((c) => { const b = box(c, 96); return `${b.x1 - b.x0 + 1}x${b.y1 - b.y0 + 1} to row ${b.y1}`; }).join(", ")}`);
console.log(`colours ${cols.size} (entrance strips included); smallest margin ${least[0]} (${least[1]})`);
if (cols.size > 32) fail("over 32 colours");
for (const [a, b] of [["e", "w"], ["se", "sw"], ["ne", "nw"]]) {
  const f = Buffer.alloc(C * C * 4);
  for (let y = 0; y < C; y++) for (let x = 0; x < C; x++) S[b].still.copy(f, (y * C + C - 1 - x) * 4, (y * C + x) * 4, (y * C + x) * 4 + 4);
  const n = diff(S[a].still, f);
  console.log(`${a} against ${b} mirrored: ${n} px differ`);
  if (n < 500) fail("a mirror");
}
console.log(bad ? `${bad} FAILURE(S)` : "all checks passed");
process.exit(bad ? 1 : 0);
