// The Smithy's art, from out/ into the game. Run after render.sh 1, relics.py and "bash wide.sh all" (which calls it): node export.cjs
// public/sprites/forge/smithy/
//   room.png     195 x 178, the forge with nobody in it (his shadow kept)
//   smith.png    his different frames, 8 to a row                               fire.png    the hearth, 20 phases 10 a second, 10 to a row
//   lamps.png    the lantern flame's 4 other pictures, one under the other      candles.png the candles', on their own clock
//   wide*.png    the same three for the built-out room, 735 x 238 (room.png starts at 270,60)
// Only the flames themselves move. The renders also relight the walls, brick by brick, and that must NOT be packed: ten
// times a second it makes the whole room flicker. The same goes for the flash of a blow, which lit half the wall.
//   items.png    27 pieces across (goods.ts's 19, then the 8 relics), 40 px cells: full size, three quarters, and the two rings of its hot rim
// src/components/forge/sheets.ts: where everything sits, written from the same data.
const fs = require("fs"), path = require("path"), { IMG, META } = require("./build.cjs"), { stitch, diff, HALF, UP, W, G, O, px, K, enc, blank } = require("./wide.cjs");
fs.mkdirSync(G, { recursive: true }); const hx = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
const save = (n, m) => { const b = enc(m); fs.writeFileSync(path.join(G, n + ".png"), b); console.log(n, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10, "KB"); };
const cut = (m, x, y, w, h, o, X, Y) => { for (let j = 0; j < h; j++) m.data.copy(o.data, ((Y + j) * o.w + X) * 4, ((y + j) * m.w + x) * 4, ((y + j) * m.w + x + w) * 4); };
const regrid = (m, n, across) => { const w = m.w / n, o = blank(w * across, m.h * Math.ceil(n / across)); for (let i = 0; i < n; i++) cut(m, i * w, 0, w, m.h, o, (i % across) * w, (i / across | 0) * m.h); return o; };
const S = META[1], [sx, sy, sw, sh] = S.box, [fx, fy, fw, fh] = S.fx, nf = IMG.sm1.w / sw;
save("room", IMG.base1); save("smith", regrid(IMG.sm1, nf, 8)); save("fire", regrid(IMG.fx1, 20, 10));
// where the flames are: x0, y0, x1, y1 in the built-out room; the first of each is the one a phone shows
const FLAMES = { lamps: [[385, 98, 392, 107], [92, 98, 99, 107], [176, 98, 183, 107], [552, 98, 559, 107], [636, 98, 643, 107]], candles: [[287, 122, 297, 130], [25, 161, 28, 168], [523, 160, 527, 167], [678, 82, 683, 89]] };
const inside = (name, x, y) => FLAMES[name].some(([a, b, c, d]) => x >= a && x <= c && y >= b && y <= d), lit = {};
for (const [k, x, y, w, h] of META.lit) { const name = k === "litL" ? "lamps" : "candles", [a, b, c, d] = FLAMES[name][0], at = { x: a - HALF, y: b - UP, w: c - a + 1, h: d - b + 1 }, o = blank(at.w, at.h * 4); for (let p = 1; p < 5; p++) cut(IMG[k], p * w + at.x - x, at.y - y, at.w, at.h, o, 0, (p - 1) * at.h); save(name, o); lit[name] = at; }
// ---- the built-out room
const e = stitch("e"), empty = K.decode(path.join(O, "light1_00.png")), fill = (s, e) => { const a = stitch(s); for (let i = 0; i < a.w * a.h; i++) if (px(a, i) === 0xff00ffff) e.data.copy(a.data, i * 4, i * 4, i * 4 + 4); return a; };
const wide = fill("s", e), [bad, box] = diff(wide, IMG.base1); console.log("middle differs by", bad, bad ? box : ""); if (bad > 60) { console.log("TOO MANY: something new is lighting or shading the middle"); process.exit(1); }
// what is left is the odd pixel at the seam: the approved pictures win
const put = (m, src, X, Y) => { for (let y = 0; y < src.h; y++) src.data.copy(m.data, ((y + Y) * m.w + X) * 4, y * src.w * 4, (y + 1) * src.w * 4); };
const only = (a, b, ok = () => true) => { const o = blank(a.w, a.h); for (let i = 0; i < a.w * a.h; i++) if (px(a, i) !== px(b, i) && ok(i)) a.data.copy(o.data, i * 4, i * 4, i * 4 + 4); return o; };
const lights = {};
for (const [k, name] of [["L", "lamps"], ["C", "candles"]]) { const small = K.decode(path.join(G, name + ".png")), at = lit[name], L = [1, 2, 3, 4].map(p => only(stitch(k + p), e, i => inside(name, i % e.w, i / e.w | 0)));
  L.forEach((m, p) => { const o = blank(at.w, at.h); cut(small, 0, p * at.h, at.w, at.h, o, 0, 0); put(m, o, at.x + HALF, at.y + UP); });
  FLAMES[name].forEach(([a, b, c, d], i) => { const n = L.map(m => { let q = 0; for (let y = b; y <= d; y++) for (let x = a; x <= c; x++) if (m.data[(y * m.w + x) * 4 + 3]) q++; return q; }); if (n.filter(Boolean).length < 3) { console.log("no flame in", name, i, n); process.exit(1); } });
  const v = Math.min(...FLAMES[name].map(f => f[1])), d = Math.max(...FLAMES[name].map(f => f[3])), h = d - v + 1, o = blank(e.w, h * 4); L.forEach((m, p) => cut(m, 0, v, e.w, h, o, 0, p * h)); lights[name] = { m: o, at: { x: 0, y: v, w: e.w, h } }; }
put(wide, IMG.base1, HALF, UP); save("wide", wide); save("wide_lamps", lights.lamps.m); save("wide_candles", lights.candles.m);
// ---- the pieces
const goods = fs.readFileSync(path.join(__dirname, "../../../src/components/shop/goods.ts"), "utf8").match(/ITEM_ORDER = \[([\s\S]*?)\]/)[1].match(/\w+/g), relics = [...fs.readFileSync(path.join(__dirname, "relics.py"), "utf8").match(/RELICS = dict\(([^)]*)\)/)[1].matchAll(/(\w+)=/g)].map(m => m[1]), ids = [...goods, ...relics];
const shop = K.decode(path.join(__dirname, "../grubbins/out/items.png")), items = blank(40 * ids.length, 160);
ids.forEach((n, i) => { let full; if (i < goods.length) { full = blank(40, 40); cut(shop, i * 40, 0, 40, 40, full, 0, 0); } else full = K.decode(path.join(O, `_it_${n}.png`)); cut(full, 0, 0, 40, 40, items, i * 40, 0); cut(K.decode(path.join(O, `_sm_${n}.png`)), 0, 0, 40, 40, items, i * 40, 40);
  const on = (x, y) => x >= 0 && y >= 0 && x < 40 && y < 40 && full.data[(y * 40 + x) * 4 + 3] > 0; let edge = 0; for (let q = 0; q < 40; q++) for (const [x, y] of [[0, q], [39, q], [q, 0], [q, 39]]) if (on(x, y)) edge++; if (edge) console.log(n, "touches its cell's edge", edge);
  for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) { let d = 9; if (!on(x, y)) for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) if (on(x + k, y + j)) d = Math.min(d, Math.max(Math.abs(k), Math.abs(j)) + (Math.abs(k) + Math.abs(j) > 2 ? 1 : 0)); for (const f of [0, 1]) if (d <= f + 1) { const c = hx(d === 1 ? "ffe58e" : "f58a1e"); items.data.set([...c, 255], ((80 + f * 40 + y) * items.w + i * 40 + x) * 4); } } });
save("items", items);
// ---- where it all is
const strike = Object.keys(S.map).filter(k => /^\d+$/.test(k)).sort().map(k => S.map[k]), o = a => `{ x: ${a.x}, y: ${a.y}, w: ${a.w}, h: ${a.h} }`;
fs.writeFileSync(path.join(__dirname, "../../../src/components/forge/sheets.ts"), `// Written by tools/blender-sprites/forge/export.cjs with the pictures it packs.
// Where each patch sits in the room (room.png) or the built-out room (wide.png).

export const SMITH = ${o({ x: sx, y: sy, w: sw, h: sh })};
/** His frames, 8 to a row on smith.png. */
export const POSE = { ${["rest", "breath", "blink", "look", "glad", "gladup"].map(n => `${n}: ${S.map[n]}`).join(", ")} } as const;
/** His head, from looking down at the work, through rest, to beaming. One step
 *  a frame, so it turns instead of jumping. */
export const HEAD: readonly number[] = [${["look", "a1", "a2", "a3", "rest", "b1", "b2", "glad"].map(n => S.map[n]).join(", ")}];
/** Shaking it over a failure, from looking down and back. */
export const SHAKE: readonly number[] = [${["look", "s1", "s2", "s1", "look", "s3", "s4", "s3"].map(n => S.map[n]).join(", ")}];
/** Three blows on the anvil and back to rest, 20 frames a second, with a longer
 *  draw before the last (smith.ts says how much of that is played). */
export const STRIKE: readonly number[] = [
${Array.from({ length: Math.ceil(strike.length / 18) }, (_, r) => "  " + strike.slice(r * 18, r * 18 + 18).join(", ") + ",").join("\n")}
];
/** The hearth: 20 phases, 10 to a row on fire.png. */
export const FIRE = ${o({ x: fx, y: fy, w: fw, h: fh })};
/** Four other pictures of each flame, one under the other. The flames only: the
 *  light they throw stays still (see export.cjs). */
export const LAMPS = ${o(lit.lamps)};
export const CANDLES = ${o(lit.candles)};
export const WIDE_LAMPS = ${o(lights.lamps.at)};
export const WIDE_CANDLES = ${o(lights.candles.at)};
/** The pieces across items.png: the shop's nineteen, then the dungeons' relics. */
export const PIECES: readonly string[] = [
${Array.from({ length: Math.ceil(ids.length / 4) }, (_, r) => "  " + ids.slice(r * 4, r * 4 + 4).map(n => `"${n}"`).join(", ") + ",").join("\n")}
];
`); console.log("sheets.ts", nf, "frames");
