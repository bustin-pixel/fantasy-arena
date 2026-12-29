// Put a unit's second attack and its run (tools/blender-sprites/sheets/briefs/MOVES-BRIEF.md) into the game's sprites.
//   node tools/blender-sprites/check/install_second.cjs <unit id> <folder with <id>_<dir>_attack2.png> [--run]
// --run: only its run (<id>_<dir>_run.png), which goes under `run` (engine/Gait says when it is shown).
// Copies the strips, and the walking ones (<id>_<dir>_walk_attack2.png) if there are any, beside its others and names
// them in its row of manifest.json: `attack_alts` and `walk_attack_alts`. The rest of the row stays as it was. A unit
// takes its attacks in turn, unless engine/MysticShots or engine/MixedSwings says which it is. One who shoots needs eight
// more tips (`SECOND` in src/assets/shotTips.ts, where all that are drawn so far have theirs; check/tips.cjs shows them).
const fs = require("fs"), path = require("path"), { put, read } = require("./squeeze.cjs");
const [id, dir, how] = process.argv.slice(2), runs = how === "--run";
const root = path.join(__dirname, "../../.."), file = path.join(root, "public/sprites/pixel/manifest.json");
const text = fs.readFileSync(file, "utf8"), man = JSON.parse(text), row = man[id];
if (!row || !dir) throw new Error("which unit, and from where?");
if (!runs && row.attack_alts?.length && !row.attack_alts[0].s.file.endsWith("_attack2.png")) throw new Error(`${id} has a second attack already`);
// All of them are drawn to strike or let go in picture 3, a caster's too, whose first attack does so in 4 or 5 (hits.cjs).
const LETS_GO = 3;
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const set = (clip) => Object.fromEntries(DIRS.map((d) => {
  const name = `${id}_${d}_${clip}.png`, from = path.join(dir, name), { w, h } = read(fs.readFileSync(from));
  if (h !== row.cell || w !== 8 * h) throw new Error(`${name} is ${w}x${h}`);
  put(from, path.join(root, "public/sprites/pixel/blender", name));
  return [d, { file: "blender/" + name, frames: 8, ...(runs ? {} : { hit: LETS_GO }) }];
}));
if (runs) row.run = set("run");
else row.attack_alts = [set("attack2")];
if (!runs && fs.existsSync(path.join(dir, `${id}_s_walk_attack2.png`))) row.walk_attack_alts = [set("walk_attack2")];
row.version = Math.floor(Date.now() / 1000);
fs.writeFileSync(file, JSON.stringify(man, null, /^\{\r?\n(\s+)/.exec(text)?.[1] ?? 0) + (text.endsWith("\n") ? "\n" : ""));
console.log(runs ? `${id}: run` : `${id}: second attack${row.walk_attack_alts ? ", standing and walking" : ""}`);
