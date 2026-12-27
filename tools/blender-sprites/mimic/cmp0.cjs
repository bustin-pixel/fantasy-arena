// wake frame 0 against the room's own shut chest, pixel by pixel:  node cmp0.cjs [folder]
const path = require("path"), { decode } = require("../sheets/briefs/png.cjs"), dir = path.resolve(process.argv[2] || path.join(__dirname, "out"));
for (const [suit, id] of [["silver", "mimic"], ["gold", "mimic_gold"], ["arcane", "mimic_arcane"], ["dragon", "mimic_dragon"]]) {
  let a; try { a = decode(path.join(dir, id + "_s_wake.png")); } catch { console.log(id, "missing"); continue; }
  const b = decode(path.join(__dirname, "../../../public/sprites/chests", suit + ".png")), c = a.h, dx = c / 2 - 40, dy = c - 8 - 72; let bad = 0, n = 0;
  for (let y = 0; y < c; y++) for (let x = 0; x < c; x++) { const u = x - dx, v = y - dy, p = (y * a.w + x) * 4, inn = u >= 0 && v >= 0 && u < 80 && v < 80, q = (v * b.w + u) * 4; const A = a.data[p + 3], B = inn ? b.data[q + 3] : 0; if (B) n++;
    if (A !== B || (A && (a.data[p] !== b.data[q] || a.data[p + 1] !== b.data[q + 1] || a.data[p + 2] !== b.data[q + 2]))) bad++; }
  console.log(id, "chest pixels", n, "different", bad);
}
