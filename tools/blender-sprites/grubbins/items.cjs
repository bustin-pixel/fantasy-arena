// packs out/_it_<id>.png into out/items.png (40 px cells, one row, items.py's order) and out/_items.png (a big labelled sheet)
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("./png.cjs");
const f = n => path.join(__dirname, "out", n), ids = [...fs.readFileSync(path.join(__dirname, "items.py"), "utf8").match(/ITEMS = dict\(([\s\S]*?)\)\n\nFIT/)[1].matchAll(/(\w+)=/g)].map(m => m[1]);
// the card shows columns 2-37 and rows 3-36: sit each item in the middle of that. The four approved in the mockup keep their places.
const FIXED = { soldiers_blade: 0, hexblade: 0, ember_charm: 0, bulwark_shield: 2 };
const seat = (m, n) => { let a = 40, b = 0; for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) if (m.data[(y * 40 + x) * 4 + 3]) { a = Math.min(a, y); b = Math.max(b, y); } const d = FIXED[n] ?? Math.round((39 - a - b) / 2), o = blank(40, 40);
  let cut = 0; for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) if (m.data[(y * 40 + x) * 4 + 3]) { const Y = y + d; if (Y < 3 || Y > 36 || x < 2 || x > 37) cut++; if (Y >= 0 && Y < 40) m.data.copy(o.data, (Y * 40 + x) * 4, (y * 40 + x) * 4, (y * 40 + x) * 4 + 4); } if (cut) console.log(n, "loses", cut, "px to the frame"); return o; };
const all = ids.map(n => seat(K.decode(f(`_it_${n}.png`)), n)), row = blank(40 * ids.length, 40); all.forEach((m, i) => put(row, m, i * 40, 0)); fs.writeFileSync(f("items.png"), enc(row));
const Z = 5, o = K.canvas(7 * (40 * Z + 6), 3 * (40 * Z + 6), "2b3648"); all.forEach((m, i) => { const X = (i % 7) * (40 * Z + 6), Y = (i / 7 | 0) * (40 * Z + 6); K.rect(o, X, Y, 40 * Z, 40 * Z, "1a2230"); K.blit(o, m, 0, 0, 40, 40, X, Y, Z); });
K.png(f("_items.png"), o); console.log(ids.length, "items", ids.join(" "));
