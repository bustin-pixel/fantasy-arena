// climbs.cjs [id ...]: the ways up out of a Warlock's rift (engine/GateFx), one picture for each demon: a row for every way it may look
// (s se e ne n nw w sw), out of the strips <id>_<way>_enter.png its own folder has drawn; only the pictures the game shows.
// The brute's hole follows in his rows, open and in four steps till it is shut.
// Drawn with: brute_full  ./rb.sh enter.py --dir <way> --frames 2,3,4,5,6,7,8,9,10,11,12 --hole 0,1,2,3,4      hound_full  ./rb.sh hound.py --clips enter
//             soul_full  ./rb.sh soul.py --clips enter --dirs s,se,e,ne,n,nw,w,sw        court_robe  ./rb.sh shield_bearer.py --clips enter --turned 1
//             court_wild  ./rb.sh court_jester.py --clips enter --turned                 crawler_full  ./run1.sh --clips enter --turned
const fs = require("fs"), path = require("path");
const { encode, decode } = require("../sheets/briefs/pngx.cjs");
const { squeezed } = require("./squeeze.cjs");
const D = path.resolve(__dirname, "../demon"), FX = path.resolve(__dirname, "../../../public/arenas/fx");
const WAYS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const from = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
const ALL = { pit_brute: ["brute_full", from(2, 12), { hole: from(0, 4), side: 12, top: 24 }], hellhound: ["hound_full", from(2, 7)], lost_soul: ["soul_full", from(3, 9)], shield_bearer: ["court_robe", from(0, 7)], court_jester: ["court_wild", from(0, 11)], ash_crawler: ["crawler_full", from(0, 19)] };
for (const id of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(ALL)) {
  const [dir, own, { hole = [], side = 0, top = 0 } = {}] = ALL[id];
  const cells = [...own.map((f) => ["enter", f]), ...hole.map((f) => ["hole", f])];
  let n = 0, o = null;
  WAYS.forEach((w, row) => {
    const p = decode(path.join(D, dir, "out", `${id}_${w}_enter.png`)), h = hole.length ? decode(path.join(D, dir, "out", w === "s" ? `${id}_hole.png` : `${id}_hole_${w}.png`)) : null;
    // (What is empty in every picture, at its sides and over it, is left out.)
    if (!o) { n = p.h - 2 * side; if (p.h - top !== n) throw new Error("not square"); o = Buffer.alloc(cells.length * n * 8 * n * 4); }
    // (Towards us the crawler has nothing under the floor that is seen.)
    cells.forEach(([what, f], i) => {
      const q = what === "hole" ? h : p, m = q.h;
      for (let y = 0; y < m; y++) for (let x = 0; x < m && (f + 1) * m <= q.w; x++) {
        const a = (y * q.w + f * m + x) * 4;
        if (!q.data[a + 3]) continue;
        if (x < side || x >= m - side || y < top) throw new Error(`${id} ${w} ${what} ${f}: ${x},${y} would be lost`);
        q.data.copy(o, ((row * n + y - top) * cells.length * n + i * n + x - side) * 4, a, a + 4);
      }
    });
  });
  const png = squeezed(encode(cells.length * n, 8 * n, o), id);
  fs.writeFileSync(path.join(FX, `climb_${id}.png`), png);
  console.log(`climb_${id}.png: ${cells.length} x 8 pictures of ${n}, ${(png.length / 1024).toFixed(0)} KB`);
}
