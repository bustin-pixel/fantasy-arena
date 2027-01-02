// Put a boss's own move clips (engine/BossMoves, drawn by engine/BossFx) into the game's sprites.
//   node tools/blender-sprites/check/install_moves.cjs <unit id> <folder with <id>_<dir>_<clip>.png> <clip> [<clip> ...]
// Copies the strips beside its others and names them under `moves` in its row of manifest.json, with a cell of their
// own: they are wider and taller than the unit's ordinary ones. The foot point is 48 rows up from the bottom, or FOOT=8
// (the beasts' models put the ground there).
const fs = require("fs"), path = require("path"), { put } = require("./squeeze.cjs");
const [id, dir, ...clips] = process.argv.slice(2);
const root = path.join(__dirname, "../../..");
const out = path.join(root, "public/sprites/pixel/blender"), file = path.join(root, "public/sprites/pixel/manifest.json");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const text = fs.readFileSync(file, "utf8"), man = JSON.parse(text);
if (!man[id] || !clips.length) throw new Error("which unit, and which clips?");
let cell = 0;
// All eight, or only those there are: a move he always faces us for, or one that only a scene asks for.
const dirsOf = (clip) => DIRS.filter((d) => fs.existsSync(path.join(dir, `${id}_${d}_${clip}.png`)));
const sets = Object.fromEntries(clips.map((clip) => [clip, Object.fromEntries(dirsOf(clip).map((d) => {
  const name = `${id}_${d}_${clip}.png`, b = fs.readFileSync(path.join(dir, name));
  const w = b.readUInt32BE(16), h = b.readUInt32BE(20);
  if ((cell && h !== cell) || w % h) throw new Error(`${name} is ${w}x${h}`);
  cell = h;
  return [d, { file: "blender/" + name, frames: w / h }];
}))]));
for (const clip of clips) for (const d of dirsOf(clip)) put(path.join(dir, `${id}_${d}_${clip}.png`), path.join(out, `${id}_${d}_${clip}.png`));
man[id] = { ...man[id], version: Math.floor(Date.now() / 1000), moves: { cell, anchor: [cell / 2, cell - Number(process.env.FOOT ?? 48)], clips: sets } };
fs.writeFileSync(file, JSON.stringify(man, null, /^\{\r?\n(\s+)/.exec(text)?.[1] ?? 0) + (text.endsWith("\n") ? "\n" : ""));
console.log(`${id}: ${clips.map((c) => `${c} ${Object.values(sets[c])[0].frames} (${Object.keys(sets[c]).join(" ")})`).join(", ")} frames, cell ${cell}`);
