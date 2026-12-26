// The Black Keep's rooms, from out/ into the game. Run after keep.sh (the Archivist's 24 frames) and kwide.sh (every picture, four flame phases; the
// vaults "shut" for all four and "open" once, saved as w_vaultN_open.png):   node export.cjs
// public/sprites/keep/
//   <room>.png       the middle 255 columns, all a phone needs        <room>_wide.png   all 735
//   <room>_fx.png    three other pictures of each flame, one under the other, the flames side by side
//   <vault>_open.png the nine tomes unchained, side by side           archivist.png     him writing, 24 frames, 8 to a row
//   mist.png         where mist may lie on Home: red behind the bars, green over the stones
// src/components/keep/sheets.ts: where everything sits, in columns of the middle 195 (so negative to its left) and rows of the picture.
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/keep"), HALF = 270, SIDE = 30, load = n => K.decode(path.join(O, n + ".png")), px = (m, i) => m.data.readUInt32BE(i * 4);
fs.mkdirSync(G, { recursive: true });
const save = (n, m) => { const b = enc(m); fs.writeFileSync(path.join(G, n + ".png"), b); console.log(n, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10, "KB"); };
const cut = (m, x, y, w, h, o, X, Y) => { for (let j = 0; j < h; j++) m.data.copy(o.data, ((Y + j) * o.w + X) * 4, ((y + j) * m.w + x) * 4, ((y + j) * m.w + x + w) * 4); };
const crop = (m, x, y, w, h) => { const o = blank(w, h); cut(m, x, y, w, h, o, 0, 0); return o; };
/** boxes round everything that differs between `a` and any of `others`; pixels up to `near` apart belong together */
function boxes(a, others, near = 3) {
  const on = new Uint8Array(a.w * a.h); for (const b of others) for (let i = 0; i < a.w * a.h; i++) if (px(a, i) !== px(b, i)) on[i] = 1;
  const out = [];
  for (let i = 0; i < on.length; i++) { if (!on[i]) continue; on[i] = 0; const st = [i], b = [1e9, 1e9, -1, -1]; let n = 0;
    while (st.length) { const q = st.pop(), x = q % a.w, y = (q / a.w) | 0; n++; b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y);
      for (let dy = -near; dy <= near; dy++) for (let dx = -near; dx <= near; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= a.w || Y >= a.h) continue; const k = Y * a.w + X; if (on[k]) { on[k] = 0; st.push(k); } } }
    out.push({ x: b[0], y: b[1], w: b[2] - b[0] + 1, h: b[3] - b[1] + 1, n }); }
  return out;
}
const SHEET = {}, UP = { home: 110 };
for (const s of ["home", "hall", "desk", "vault3", "vault5", "vault9"]) {
  const P = [load("w_" + s), ...[1, 2, 3].map(p => load(`w_${s}_${p}`))], F = boxes(P[0], P.slice(1)).filter(b => b.n > 2).sort((a, b) => a.x - b.x);
  const big = F.filter(b => b.w > 24 || b.h > 34); if (big.length) console.log(s, "BIG", big);
  save(s, crop(P[0], HALF - SIDE, 0, 195 + SIDE * 2, P[0].h)); save(s + "_wide", P[0]);
  const w = F.reduce((n, b) => n + b.w, 0), h = Math.max(...F.map(b => b.h)), o = blank(w, h * 3); let at = 0; for (const b of F) { for (let p = 0; p < 3; p++) cut(P[p + 1], b.x, b.y, b.w, b.h, o, at, p * h); b.at = at; at += b.w; } save(s + "_fx", o);
  SHEET[s] = { rows: P[0].h, up: UP[s] || 0, step: h, flames: F.map(b => [b.x - HALF, b.y, b.w, b.h, b.at]) }; console.log("  flames", F.length);
  if (s.startsWith("vault")) { const op = load(`w_${s}_open`), J = JSON.parse(fs.readFileSync(path.join(O, `w_${s}.json`))), ids = Object.keys(J), D = boxes(P[0], [op], 4), B = [];
    // every difference goes to the nearest book: a chain's shadow falls well outside its cover
    const near = d => ids.map(id => { const [x0, y0, x1, y1] = J[id]; const cx = d.x + d.w / 2 - HALF, cy = d.y + d.h / 2; return [Math.hypot(Math.max(x0 - cx, 0, cx - x1), Math.max(y0 - cy, 0, cy - y1)), id]; }).sort((p, q) => p[0] - q[0])[0][1];
    for (const id of ids) { const mine = D.filter(d => near(d) === id); if (!mine.length) { console.log("NO DIFFERENCE", s, id); process.exit(1); } const x = Math.min(...mine.map(d => d.x)), y = Math.min(...mine.map(d => d.y)); B.push([id, J[id], { x, y, w: Math.max(...mine.map(d => d.x + d.w)) - x, h: Math.max(...mine.map(d => d.y + d.h)) - y }]); }
    const w = B.reduce((n, [, , q]) => n + q.w, 0), h = Math.max(...B.map(([, , q]) => q.h)), o = blank(w, h); let at = 0; for (const [id, , q] of B) { cut(op, q.x, q.y, q.w, q.h, o, at, 0); for (let y = 0; y < q.h; y++) for (let x = 0; x < q.w; x++) if (!D.some(d => near(d) === id && q.x + x >= d.x && q.x + x < d.x + d.w && q.y + y >= d.y && q.y + y < d.y + d.h) || px(op, (q.y + y) * op.w + q.x + x) === px(P[0], (q.y + y) * op.w + q.x + x)) o.data.writeUInt32BE(0, (y * w + at + x) * 4); q.at = at; at += q.w; } save(s + "_open", o);
    SHEET[s].books = Object.fromEntries(B.map(([id, box, q]) => [id, { box, open: [q.x - HALF, q.y, q.w, q.h, q.at] }])); }
}
// ---- him: whatever moves in his 24 frames that is not a flame of the room's
const N = 24, D = Array.from({ length: N }, (_, i) => load("desk" + (i ? "_" + i : ""))), all = boxes(D[0], D.slice(1), 4).sort((a, b) => b.n - a.n), me = all[0]; console.log("him", me);
const him = blank(me.w * 8, me.h * 3); D.forEach((m, i) => cut(m, me.x, me.y, me.w, me.h, him, (i % 8) * me.w, ((i / 8) | 0) * me.h)); save("archivist", him);
SHEET.desk.flames = SHEET.desk.flames.filter(([x, y, w, h]) => !(x >= me.x - 1 && y >= me.y - 1 && x + w <= me.x + me.w + 1 && y + h <= me.y + me.h + 1));
const J = JSON.parse(fs.readFileSync(path.join(O, "desk.json")));
// ---- mist
const m = load("w_home_mask"), M = { x: 24, y: 205, w: 147, h: 140 }; const mm = crop(m, HALF + M.x, 110 + M.y, M.w, M.h); for (let i = 0; i < M.w * M.h; i++) { const g = mm.data[i * 4 + 1], y = (i / M.w) | 0; if (g && y + M.y < 280) mm.data[i * 4 + 1] = 0; } save("mist", mm);
// ---- where it all is
const row = a => `[${a.join(", ")}]`, lines = (a, n) => Array.from({ length: Math.ceil(a.length / n) }, (_, r) => "      " + a.slice(r * n, r * n + n).map(row).join(", ") + ",").join("\n");
fs.writeFileSync(path.join(__dirname, "../../../src/components/keep/sheets.ts"), `// Written by tools/blender-sprites/keep/export.cjs with the pictures it packs.
// Columns count from the left of the middle 195 (the part every window shows),
// so what stands to its left is negative; rows count from the picture's top.

/** x, y, width, height, and where it starts on its strip. */
export type Patch = readonly [x: number, y: number, w: number, h: number, at: number];
export interface Room {
  rows: number;
  /** Rows of the picture above the top of the approved phone picture. */
  up: number;
  /** Three other pictures of each flame on <room>_fx.png, \`step\` rows apart. */
  step: number;
  flames: readonly Patch[];
}
export interface Tome {
  box: readonly [x0: number, y0: number, x1: number, y1: number];
  /** The same tome unchained, on <vault>_open.png. */
  open: Patch;
}

/** Columns of a room's picture left of the middle 195: the small file a phone
 *  gets, and the whole of it. */
export const SIDE = ${SIDE};
export const WING = ${HALF};

export const ROOMS = {
${Object.entries(SHEET).map(([n, s]) => `  ${n}: {\n    rows: ${s.rows}, up: ${s.up}, step: ${s.step},\n    flames: [\n${lines(s.flames, 5)}\n    ],\n  },`).join("\n")}
} as const satisfies Record<string, Room>;
export type RoomName = keyof typeof ROOMS;

/** The nine dungeon tomes, three, five or nine to a row. */
export const TOMES = {
${[3, 5, 9].map(n => `  vault${n}: {\n${Object.entries(SHEET["vault" + n].books).map(([id, b]) => `    ${id}: { box: ${row(b.box)}, open: ${row(b.open)} },`).join("\n")}\n  },`).join("\n")}
} as const satisfies Record<string, Record<string, Tome>>;

/** The four pinned books in the front of his desk. */
export const PINNED = {
${Object.entries(J).map(([id, b]) => `  ${id}: ${row(b)},`).join("\n")}
} as const;
/** The Archivist writing: 24 frames, 8 to a row on archivist.png. */
export const ARCHIVIST = { x: ${me.x}, y: ${me.y}, w: ${me.w}, h: ${me.h}, frames: ${N} };
/** Where mist may lie on Home (mist.png): red behind the bars, green over the
 *  stones. Rows of the phone picture. */
export const MIST = { x: ${M.x}, y: ${M.y}, w: ${M.w}, h: ${M.h} };
`); console.log("sheets.ts");
