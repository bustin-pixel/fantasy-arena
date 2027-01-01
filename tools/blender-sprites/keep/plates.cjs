// The scenes on the first pages of the Compendium's books, from out/ into the game:   for each book: bash keep.sh plates <book> plate_<book> ; node plates.cjs
// (The black book has eight, a chapter each: nine/plates.py draws them into nine/out, copied here.)
// public/sprites/keep/scenes.png: one beside the other, a pixel of theirs to a pixel of the file (the page draws them twice that size).
// src/components/keep/sceneSheet.ts: whose is where.
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs"), O = path.join(__dirname, "out"), R = path.join(__dirname, "../../..");
const all = ["heroes", "tendencies", "boons", "items", "depths", "bonefields", "wilds", "overgrowth", "sealed_vault", "deep_forge", "eclipse_spire", "fallen_cathedral", "rogues_den", "nine_names", "nine_knock", "nine_jailers", "nine_guards", "nine_stranger", "nine_rift", "nine_throne", "nine_hero", "nine_king", "nine_fire", "nine_burns", "nine_chain"], p = all.map(id => K.decode(path.join(O, `plate_${id}.png`))), { w, h } = p[0], o = blank(w * p.length, h);
p.forEach((m, i) => { if (m.w !== w || m.h !== h) throw Error(all[i] + " is " + m.w + "x" + m.h); for (let y = 0; y < h; y++) m.data.copy(o.data, (y * o.w + i * w) * 4, y * w * 4, (y + 1) * w * 4); });
const b = enc(o); fs.writeFileSync(path.join(R, "public/sprites/keep/scenes.png"), b); console.log("scenes", o.w + "x" + o.h, Math.round(b.length / 1024) + " KB", p.map((m, i) => all[i] + " " + new Set(Array.from({ length: w * h }, (_, q) => m.data.readUInt32BE(q * 4))).size).join(", "));
fs.writeFileSync(path.join(R, "src/components/keep/sceneSheet.ts"), `// Written by tools/blender-sprites/keep/plates.cjs with the pictures it packs.

/** The scenes on scenes.png, from left to right, one a book. */
export const SCENES: readonly string[] = [
${all.reduce((L, id, i) => (i % 5 ? (L[L.length - 1] += ` "${id}",`) : L.push(`  "${id}",`), L), []).join("\n")}
];
/** Each one's size in its own big pixels. */
export const SCENE = { w: ${w}, h: ${h} } as const;
`);
