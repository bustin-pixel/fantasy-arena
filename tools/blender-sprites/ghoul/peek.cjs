// ASCII view of a sprite: node peek.cjs <png> [x0 y0 x1 y1]  (letters by brightness; '.' transparent)
const { decode } = require(process.env.TEMP + "/png.cjs");
const a = process.argv.slice(2), im = decode(a[0]);
const [x0, y0, x1, y1] = a.length >= 5 ? a.slice(1, 5).map(Number) : [0, 0, im.w, im.h];
const cols = {}; const L = "#mnlLkK123456789abcdefghijpqrstuvwxyzABCDEFGHIJ";
for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const p = (y * im.w + x) * 4; if (im.data[p + 3]) { const h = im.data.slice(p, p + 3).toString("hex"); cols[h] = (cols[h] || 0) + 1; } }
const keys = Object.keys(cols).sort((p, q) => { const l = (h) => parseInt(h.slice(0, 2), 16) * 3 + parseInt(h.slice(2, 4), 16) * 6 + parseInt(h.slice(4), 16); return l(p) - l(q); });
const map = {}; keys.forEach((k, i) => (map[k] = L[i] || "?"));
console.log("    " + Array.from({ length: x1 - x0 }, (_, i) => (x0 + i) % 10).join(""));
for (let y = y0; y < y1; y++) { let s = ""; for (let x = x0; x < x1; x++) { const p = (y * im.w + x) * 4; s += im.data[p + 3] ? map[im.data.slice(p, p + 3).toString("hex")] : "."; } console.log(String(y).padStart(3) + " " + s); }
console.log(keys.map((k) => map[k] + "=" + k + ":" + cols[k]).join(" "));
