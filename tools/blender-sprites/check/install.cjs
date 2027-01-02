// Put a finished creature into the game's sprites.
//   node tools/blender-sprites/check/install.cjs <unit id> <folder with its 48 files> [--dry] [--walk-attack] [--stands]
// Copies <id>_<dir>[_idle|_walk|_attack|_death].png and <id>_corpse_<dir>.png to public/sprites/pixel/blender, any
// enter/*.png strips to public/arenas/fx, and writes the unit's row in manifest.json (cell and anchor are read off
// the pictures; a cell of 160 or more is a boss, painted at battlefield size). Other units' rows are left exactly as they were.
// <id>_<dir>_attack_slash.png in all eight views: a second attack, taken in turn with the first (`attack_alts`).
// --stands: it never walks or strikes (the sheep), so only its idle and its death are taken.
// --big=1.5: painted at that many times the usual size (the rares), whatever its cell; --big=1: one of the rank and file, on a
// large cell only because it is large (the Winged Fiend, the Pit Brute: without it they shrink to half once they fight). --south: seen from the front only (the soul jar).
// --flies: it is only ever in the air and never dies (the Archer's falcon): no death, no corpse, strips of any length.
// --south --flies: only how it stands, facing us (the big Ogres' smaller pictures for the menus' boxes).
// aura.json there: what plays round it whatever it does (assets/imageSprites auraOf), its strips and where they hang.
// --crawls: it walks but never strikes (the Abomination's pieces). --below=<rows>: the rows under its ground point (8).
const fs = require("fs"), path = require("path"), { put } = require("./squeeze.cjs"), { hitOf } = require("./hits.cjs");
const args = process.argv.slice(2), dry = args.includes("--dry"), walks = args.includes("--walk-attack");
const [id, dir] = args.filter((a) => !a.startsWith("--"));
const root = path.join(__dirname, "../../..");
const out = path.join(root, "public/sprites/pixel/blender"), fx = path.join(root, "public/arenas/fx");
const file = path.join(root, "public/sprites/pixel/manifest.json");
const DIRS = args.includes("--south") ? ["s"] : ["s", "se", "e", "ne", "n", "nw", "w", "sw"], stands = args.includes("--stands"), crawls = args.includes("--crawls"), flies = args.includes("--flies");
const below = +(args.find((a) => a.startsWith("--below=")) ?? "=8").split("=")[1];
const big = +(args.find((a) => a.startsWith("--big=")) ?? "=0").split("=")[1];
const alt = !stands && DIRS.every((d) => fs.existsSync(path.join(dir, `${id}_${d}_attack_slash.png`)));
const ANIMS = args.includes("--south") ? ["idle"] : flies ? ["idle", "walk", "attack"] : stands ? ["idle", "death"] : crawls ? ["idle", "walk", "death"] : ["idle", "walk", "attack", ...(alt ? ["attack_slash"] : []), "death", ...(walks ? ["walk_attack"] : [])];
const text = fs.readFileSync(file, "utf8"), man = JSON.parse(text);
const size = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
const names = DIRS.flatMap((d) => [`${id}_${d}.png`, ...(flies ? [] : [`${id}_corpse_${d}.png`]), ...ANIMS.map((a) => `${id}_${d}_${a}.png`)]);
const gone = names.filter((n) => !fs.existsSync(path.join(dir, n)));
if (gone.length) throw new Error("missing: " + gone.join(" "));
const cell = size(path.join(dir, `${id}_s.png`))[1];
for (const n of names) {
  const [w, h] = size(path.join(dir, n)), strip = ANIMS.some((a) => n.endsWith(`_${a}.png`));
  if (h !== cell || (flies && strip ? w % cell : w !== cell * (strip ? 8 : 1))) throw new Error(`${n} is ${w}x${h}, cell ${cell}`);
}
const b = (n) => "blender/" + n;
const row = {
  ...(stands ? { walk: {}, attack: {}, ...(DIRS.length > 1 ? {} : { death: {} }) } : crawls ? { attack: {} } : flies ? { death: {} } : {}),
  cell, anchor: [cell / 2, cell - below], ...(big || cell >= 160 ? { authoredScale: big || 2 } : {}), version: Math.floor(Date.now() / 1000), keep: 8,
  dirs: DIRS.length > 1 ? ["s", "se", "e", "ne", "n", "sw", "w", "nw"] : DIRS, mirrored: DIRS.length > 1 ? ["sw", "w", "nw"] : [],
  still: Object.fromEntries(DIRS.map((d) => [d, b(`${id}_${d}.png`)])),
  ...Object.fromEntries(ANIMS.map((a) => {
    const set = Object.fromEntries(DIRS.map((d) => [d, { file: b(`${id}_${d}_${a}.png`), frames: flies ? size(path.join(dir, `${id}_${d}_${a}.png`))[0] / cell : 8, ...(a.includes("attack") ? { hit: hitOf(id) } : {}) }]));
    return a === "attack_slash" ? ["attack_alts", [set]] : [a, set];
  })),
  ...(walks ? {} : { walk_attack: {} }),
  corpse: flies ? {} : Object.fromEntries(DIRS.map((d) => [d, b(`${id}_corpse_${d}.png`)])),
};
const round = path.join(dir, "aura.json"), aura = fs.existsSync(round) ? JSON.parse(fs.readFileSync(round, "utf8")) : null;
if (aura) {
  for (const l of aura.layers) if (size(path.join(dir, l.file)).join("x") !== `${l.cell * aura.frames}x${l.cell}`) throw new Error(`${l.file} is not ${aura.frames} pictures of ${l.cell}`);
  row.aura = { ...aura, layers: aura.layers.map((l) => ({ ...l, file: b(l.file) })) };
}
const enter = path.join(dir, "enter");
const strips = fs.existsSync(enter) ? fs.readdirSync(enter).filter((n) => n.startsWith(id + "_") && n.endsWith(".png") && !/sheet|contact|3x/.test(n)) : [];
console.log(`${id}: ${names.length} files, cell ${cell}, strips: ${strips.map((s) => s + " " + size(path.join(enter, s)).join("x")).join(", ") || "none"}`);
if (process.env.SHAPE) console.log(JSON.stringify(row));
if (!dry) {
  for (const n of names) put(path.join(dir, n), path.join(out, n));
  for (const l of aura?.layers ?? []) put(path.join(dir, l.file), path.join(out, l.file));
  for (const n of strips) put(path.join(enter, n), path.join(fx, n));
  // A boss's own moves come in by install_moves.cjs, a second attack and a run by install_second.cjs, and stay.
  const kept = Object.fromEntries(["attack_alts", "walk_attack_alts", "run", "moves"].filter((k) => man[id]?.[k] && !row[k]).map((k) => [k, man[id][k]]));
  man[id] = { ...row, ...kept };
  fs.writeFileSync(file, JSON.stringify(man, null, /^\{\r?\n(\s+)/.exec(text)?.[1] ?? 0) + (text.endsWith("\n") ? "\n" : ""));
}
