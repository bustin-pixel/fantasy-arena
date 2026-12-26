// The two pictures the Collection's panels stand on, from out/ into the game:   for p in 0 1 2 3: bash keep.sh panels alcove alcove[_p] ~p ; bash keep.sh panels satchel ; node export_panels.cjs
// public/sprites/keep/alcove.png, alcove_fx.png (three other pictures of each torch, one under the other), satchel.png
// src/components/keep/panelSheets.ts: their sizes and where the torches burn.
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/keep"), load = n => K.decode(path.join(O, n + ".png")), px = (m, i) => m.data.readUInt32BE(i * 4);
const save = (n, m) => { const b = enc(m); fs.writeFileSync(path.join(G, n + ".png"), b); console.log(n, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10, "KB"); };
const P = [0, 1, 2, 3].map(p => load("alcove" + (p ? "_" + p : ""))), a = P[0], half = a.w >> 1;
// everything that differs between the four, left torch and right
const T = [[0, half], [half, a.w]].map(([from, to]) => { const b = [1e9, 1e9, -1, -1]; for (let y = 0; y < a.h; y++) for (let x = from; x < to; x++) if (P.some(q => px(q, y * a.w + x) !== px(a, y * a.w + x))) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); } return { x: b[0], y: b[1], w: b[2] - b[0] + 1, h: b[3] - b[1] + 1 }; });
if (T.some(t => t.w > 24 || t.h > 34)) { console.log("more than the flames moves", T); process.exit(1); }
const step = Math.max(...T.map(t => t.h)), fx = blank(T[0].w + T[1].w, step * 3); let at = 0; for (const t of T) { for (let p = 0; p < 3; p++) for (let j = 0; j < t.h; j++) P[p + 1].data.copy(fx.data, ((p * step + j) * fx.w + at) * 4, ((t.y + j) * a.w + t.x) * 4, ((t.y + j) * a.w + t.x + t.w) * 4); t.at = at; at += t.w; }
const s = load("satchel"); save("alcove", a); save("alcove_fx", fx); save("satchel", s);
fs.writeFileSync(path.join(__dirname, "../../../src/components/keep/panelSheets.ts"), `// Written by tools/blender-sprites/keep/export_panels.cjs with the pictures it packs.

import type { Patch } from "./sheets";

/** The niche behind a unit's Info. */
export const ALCOVE = { w: ${a.w}, h: ${a.h} } as const;
/** Its two torches: three other pictures of each on alcove_fx.png, \`step\` rows
 *  apart. */
export const TORCHES: { step: number; flames: readonly Patch[] } = {
  step: ${step},
  flames: [${T.map(t => `[${[t.x, t.y, t.w, t.h, t.at].join(", ")}]`).join(", ")}],
};
/** The open satchel, on nothing. */
export const SATCHEL = { w: ${s.w}, h: ${s.h} } as const;
`); console.log(T);
