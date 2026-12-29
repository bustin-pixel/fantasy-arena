// The map, the nine dungeons close up, and what the Quests, Commander, Profile and Settings panels stand on, from out/ into the game:
//   for p in world world_w rift_0 .. rift_16 floor_<each id>: bash keep.sh lands $p ; for p in board board_w table frame works works_w: bash keep.sh sheets $p ; node export_atlas.cjs
// public/sprites/keep/<name>.png and <name>_wide.png; atlas_fog.png and atlas_fog_wide.png: the clouds over what nobody has seen yet.
// src/components/keep/atlasSheets.ts: their sizes, and where each dungeon's path runs.
const fs = require("fs"), path = require("path"), zlib = require("zlib"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/keep"), load = n => K.decode(path.join(O, n + ".png"));
const crcT = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; }), crc = b => { let c = ~0 >>> 0; for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };
const chunk = (t, d) => { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length); b.write(t, 4, "ascii"); d.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, 8 + d.length)), 8 + d.length); return b; };
/** with a palette when it has few enough colours: about half the size */
function small(m) {
  const at = new Map(), n = m.w * m.h, ix = Buffer.alloc(n); for (let i = 0; i < n; i++) { let c = m.data.readUInt32BE(i * 4); if (!(c & 255)) c = 0; let k = at.get(c); if (k === undefined) { k = at.size; if (k > 255) return enc(m); at.set(c, k); } ix[i] = k; }
  const cs = [...at.keys()], ih = Buffer.alloc(13); ih.writeUInt32BE(m.w); ih.writeUInt32BE(m.h, 4); ih[8] = 8; ih[9] = 3; const raw = Buffer.alloc((m.w + 1) * m.h); for (let y = 0; y < m.h; y++) ix.copy(raw, y * (m.w + 1) + 1, y * m.w, (y + 1) * m.w);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("PLTE", Buffer.from(cs.flatMap(c => [c >>> 24, (c >>> 16) & 255, (c >>> 8) & 255]))), chunk("tRNS", Buffer.from(cs.map(c => c & 255))), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]);
}
let sum = 0; const save = (n, m) => { const b = small(m); sum += b.length; fs.writeFileSync(path.join(G, n + ".png"), b); console.log(n, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10, "KB"); };
const crop = (m, x, y, w, h) => { const o = blank(w, h); for (let j = 0; j < h; j++) m.data.copy(o.data, j * w * 4, ((y + j) * m.w + x) * 4, ((y + j) * m.w + x + w) * 4); return o; };
const LEFT = 172, UP = 182, IDS = ["depths", "bonefields", "wilds", "overgrowth", "sealed_vault", "deep_forge", "eclipse_spire", "fallen_cathedral", "rogues_den", "rift"], py = fs.readFileSync(path.join(__dirname, "lands.py"), "utf8");
const W1 = load("world"), W2 = load("world_w"); save("world", W1); save("world_wide", W2);
// the Burning Rift: whole, three steps of its tearing open, seven of the castle coming up, and its fire in six
const RS = Array.from({ length: 17 }, (_, n) => n).map(n => load("rift_" + n)), strip = blank(RS[0].w * RS.length, RS[0].h); RS.forEach((m, i) => { for (let y = 0; y < m.h; y++) m.data.copy(strip.data, (y * strip.w + i * m.w) * 4, y * m.w * 4, (y + 1) * m.w * 4); }); save("rift", strip);
const F = Object.fromEntries(IDS.map(id => { const m = load("floor_" + id); save("floor_" + id, crop(m, LEFT, 0, 195, m.h)); save(`floor_${id}_wide`, m); const [, top, foot] = py.match(new RegExp(`\n    ${id}=\\((\\d+), (\\d+),`)); return [id, { top: +top, foot: +foot, rows: m.h }]; }));
for (const [a, b] of [["board", "board"], ["board_w", "board_wide"], ["table", "table"], ["frame", "frame"], ["works", "works"], ["works_w", "works_wide"]]) save(b, load(a));
// ---- the clouds: heaps of round puffs, each lit from above, the lower ones in front
const hs = (a, b, s) => { const v = Math.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); }, vn = (x, y, s) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, q = t => t * t * (3 - 2 * t), a = hs(i, j, s), b = hs(i + 1, j, s), c = hs(i, j + 1, s), d = hs(i + 1, j + 1, s); return (a + (b - a) * q(u)) + ((c + (d - c) * q(u)) - (a + (b - a) * q(u))) * q(v); };
const bay4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(v => (v + .5) / 16), PAL = [[13, 16, 25], [21, 27, 41], [32, 41, 59], [47, 58, 80], [66, 79, 103]];
const bank = (c, r) => { let v = 0, best = -1e9; for (const [sx, sy, R, sd, lift] of [[30, 17, 15, 1, 0], [17, 11, 9, 2, .6]]) { const i0 = Math.floor(c / sx), j0 = Math.floor(r / sy); for (let j = j0 - 1; j <= j0 + 1; j++) for (let i = i0 - 1; i <= i0 + 1; i++) { const x = (i + .5 + (hs(i, j, sd) - .5) * 1.1 + (j & 1) * .5) * sx, y = (j + .5 + (hs(i, j, sd + 5) - .5) * 1.0) * sy, q = R * (.6 + hs(i, j, sd + 9) * .75), dx = (c - x) / q, dy = (r - y) / (q * .72), d = dx * dx + dy * dy; if (d < 1) { const front = y + lift * 6 + Math.sqrt(1 - d) * 4; if (front > best) { best = front; v = 1.75 - dy * 1.5 - dx * .5 + (hs(i, j, sd + 3) - .5) * .7; } } } } return v + (vn(c / 34, r / 24, 21) - .5) * 2.6; };
const fog = (left, w) => { const o = blank(w, W1.h); for (let y = 0; y < o.h; y++) for (let k = 0; k < w; k++) { const v = Math.max(0, Math.min(4, Math.floor(bank(k - left, y - UP) + (bay4[(y & 3) * 4 + (k & 3)] - .5) * .5))); o.data.set([...PAL[v], 255], (y * w + k) * 4); } return o; }; save("atlas_fog", fog(0, 195)); save("atlas_fog_wide", fog(LEFT, W2.w));
const s = n => { const m = load(n); return `{ w: ${m.w}, h: ${m.h} }`; };
fs.writeFileSync(path.join(__dirname, "../../../src/components/keep/atlasSheets.ts"), `// Written by tools/blender-sprites/keep/export_atlas.cjs with the pictures it packs.

/** Columns of a _wide picture left of the 195 a phone shows. */
export const LEFT = ${LEFT};
/** The map of all nine: \`up\` rows of country above the ${396} that the places
 *  are spread over (WORLD_POINTS), and as much below as it takes. */
export const WORLD = { rows: ${W1.h}, up: ${UP}, h: 396 } as const;
/** Each dungeon close up: its lair's row on the path and its first floor's. */
export const LANDS: Record<string, { rows: number; top: number; foot: number }> = {
${IDS.map(id => `  ${id}: { rows: ${F[id].rows}, top: ${F[id].top}, foot: ${F[id].foot} },`).join("\n")}
};
/** The Burning Rift on that map: one picture's size and where it lies, on the
 *  places' own columns and rows. Whole, then tearing open; from picture up the
 *  demon castle rises in it; from picture steps it stands, its fire in six. */
export const TORN = { x: -20, y: -140, w: ${RS[0].w}, h: ${RS[0].h}, up: 4, steps: 11, fires: 6 } as const;
/** The notice board, narrow and wide; the War Table; the gilt frame; the wheels
 *  behind the Settings, narrow and wide. */
export const BOARD = { narrow: ${s("board")}, wide: ${s("board_w")} } as const;
export const TABLE = ${s("table")} as const;
export const FRAME = ${s("frame")} as const;
export const WORKS = { narrow: ${s("works")}, wide: ${s("works_w")} } as const;
`); console.log(Math.round(sum / 1024), "KB in all");
