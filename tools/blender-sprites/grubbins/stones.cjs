// node stones.cjs, after stones.py: out/_st_*.png and _ss_*.png -> public/sprites/shop/counter/stones.png
// 40 px cells, a column a stone in the game's order (src/meta/stones.ts), foot on row 34: full size, then three quarters.
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("./png.cjs");
const { execFileSync } = require("child_process"), out = n => path.join(__dirname, "out", n), IDS = ["small", "large", "great", "double"];
const sheet = blank(40 * IDS.length, 80);
IDS.forEach((id, i) => ["st", "ss"].forEach((tag, r) => {
  const m = K.decode(out(`_${tag}_${id}.png`)); put(sheet, m, i * 40, r * 40);
  let edge = 0; for (let q = 0; q < 40; q++) for (const [x, y] of [[0, q], [39, q], [q, 0], [q, 39]]) if (m.data[(y * 40 + x) * 4 + 3]) edge++;
  if (edge) console.log(id, tag, "touches its cell's edge", edge);
}));
const to = path.join(__dirname, "../../../public/sprites/shop/counter/stones.png"); fs.writeFileSync(to, enc(sheet));
console.log("stones.png", sheet.w + "x" + sheet.h); execFileSync("node", [path.join(__dirname, "../check/squeeze.cjs"), to], { stdio: "inherit" });
