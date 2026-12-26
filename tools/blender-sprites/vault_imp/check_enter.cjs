// node check_enter.cjs <strip.png> <still.png> <frames> : size, alpha, margins, last frame = still
const { decode } = require("./sheet.cjs"); const [, , f, s, n] = process.argv, a = decode(f), b = decode(s), c = a.h; let bad = 0, soft = 0, m = 99, low = 0; const col = new Set();
for (let y = 0; y < c; y++) for (let x = 0; x < a.w; x++) { const p = (y * a.w + x) * 4, A = a.data[p + 3]; if (A && A !== 255) soft++; if (A) { col.add(a.data.readUInt32BE(p)); const X = x % c; m = Math.min(m, X, y, c - 1 - X); low = Math.max(low, y); }
  if (x >= a.w - c) { const q = (y * c + x - a.w + c) * 4; if (A !== b.data[q + 3] || (A && a.data.readUInt32BE(p) !== b.data.readUInt32BE(q))) bad++; } }
console.log(f, `${a.w}x${a.h}`, a.w === c * n ? "size ok" : "SIZE WRONG", `soft alpha ${soft}, margin ${m}, lowest row ${low}, colours ${col.size}, last frame differs from still by ${bad}px`);
