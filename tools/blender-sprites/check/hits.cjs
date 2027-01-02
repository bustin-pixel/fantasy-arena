// In which picture of its attack (0-7) a unit strikes, or lets go of its shot: `hit` in manifest.json.
//   node tools/blender-sprites/check/hits.cjs [--dry]     puts them there, for the attack and the walking attack alike
// Bows, guns, throwers and everybody who fights hand to hand: 3. A caster's staff is at its brightest in 3 and bursts into
// sparks in 4, and that is when the shot leaves it; three of them hold the light one picture longer.
const LATE = {
  4: "fire_mage ice_mage electric_mage arcane_mage mage mage_epic mage_legendary electric_mage_epic electric_mage_legendary fire_mage_epic fire_mage_legendary ice_mage_epic ice_mage_legendary arcane_mage_epic arcane_mage_legendary priest_epic priest_legendary warlock warlock_epic warlock_legendary necromancer archmage archmage_rare healer healer_epic healer_legendary priest summoner bonecaller lich cultist dryad eclipse_acolyte fallen_seraph",
  5: "seraph eclipse_herald penitent",
};
const late = new Map(Object.entries(LATE).flatMap(([n, ids]) => ids.split(" ").map((id) => [id, +n])));
exports.hitOf = (id) => late.get(id) ?? 3;

if (require.main === module) {
  const fs = require("fs"), file = require("path").join(__dirname, "../../../public/sprites/pixel/manifest.json");
  const text = fs.readFileSync(file, "utf8"), man = JSON.parse(text), said = [];
  for (const [id, row] of Object.entries(man)) {
    const n = exports.hitOf(id);
    for (const clip of ["attack", "walk_attack"]) {
      const views = Object.values(row[clip] ?? {}), was = [...new Set(views.map((v) => v.hit))];
      if (!views.length || (was.length === 1 && was[0] === n)) continue;
      for (const v of views) v.hit = n;
      said.push(`${id} ${clip}: ${was.map((w) => w ?? "none").join("/")} -> ${n}`);
    }
  }
  console.log(said.join("\n") || "nothing to change");
  if (!process.argv.includes("--dry") && said.length) fs.writeFileSync(file, JSON.stringify(man, null, /^\{\r?\n(\s+)/.exec(text)?.[1] ?? 0) + (text.endsWith("\n") ? "\n" : ""));
}
