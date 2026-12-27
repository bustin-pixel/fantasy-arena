// puts together mimic_points.json out of what the renderer measured (scratch/pts_*.json): node points.cjs
const fs = require("fs"), D = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], all = {};
for (const f of fs.readdirSync("scratch").filter((f) => /^pts_mimic.*\.json$/.test(f)).sort((a, b) => fs.statSync("scratch/" + a).mtimeMs - fs.statSync("scratch/" + b).mtimeMs)) { const id = f.match(/^pts_(mimic(?:_gold|_arcane|_dragon)?)_/)[1], j = JSON.parse(fs.readFileSync("scratch/" + f)); all[id] ??= {}; for (const c in j) all[id][c] = { ...(all[id][c] || {}), ...j[c] }; }
const order = ["still", "idle", "walk", "attack", "death", "wake", "tongue", "shut", "spit", "crawl", "pounce", "arms"], pick = (id, c, k) => Object.fromEntries(D.filter((d) => all[id][c][d]).map((d) => [d, all[id][c][d].map((q) => q[k])]));
for (const id in all) for (const c of order) if (!all[id][c]) throw id + " has no " + c;
const same = (a, b, k, C) => C.every((c) => JSON.stringify(pick(a, c, k)) === JSON.stringify(pick(b, c, k))), M = ["tongue", "spit", "arms"];
for (const id of ["mimic_gold", "mimic_arcane", "mimic_dragon"]) console.log(id, "mouth like silver:", same("mimic", id, "mouth", M), " top like silver:", same("mimic", id, "top", order));
const tops = (id) => Object.fromEntries(order.map((c) => [c, pick(id, c, "top")]));
const o = { note: "Pixels from the foot point (x to the right, y up is negative), one entry per frame. Foot point: cell/2, cell-8.", cell: { ordinary: 144, wake: 144, moves: 176, hands: 40 }, foot: { ordinary: [72, 136], wake: [72, 136], moves: [88, 168], handWrist: [20, 20] },
  handOrder: D, frames: Object.fromEntries(order.map((c) => [c, Object.values(all.mimic[c])[0].length])), mouth: Object.fromEntries(M.map((c) => [c, pick("mimic", c, "mouth")])), top: tops("mimic"), topDragon: tops("mimic_dragon") };
const txt = JSON.stringify(o, null, 1).replace(/\[\s+(-?\d+),\s+(-?\d+)\s+\]/g, "[$1, $2]").replace(/\[\s*((?:(?:-?\d+|\[-?\d+, -?\d+\]),?\s*)+)\]/g, (m, a) => "[" + a.replace(/\s+/g, " ").trim() + "]");
JSON.parse(txt); fs.writeFileSync("mimic_points.json", txt + "\n"); console.log("mimic_points.json", txt.length, "characters");
