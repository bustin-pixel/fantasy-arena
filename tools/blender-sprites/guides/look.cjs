// a big look at some of out/*.png, side by side:   node look.cjs <save as> <scale> <file> ...
const K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs"), fs = require("fs"), path = require("path"), O = path.join(__dirname, "out"), [as, s, ...f] = process.argv.slice(2), S = +s;
const P = f.map(n => K.decode(path.join(O, n + ".png"))), W = P.reduce((n, p) => n + p.w + 4, 0), H = Math.max(...P.map(p => p.h)), o = blank(W * S, H * S);
for (let i = 0; i < o.data.length; i += 4) o.data.writeUInt32BE(0x2a2a36ff, i);
let at = 0; for (const p of P) { for (let y = 0; y < p.h * S; y++) for (let x = 0; x < p.w * S; x++) { const q = ((y / S | 0) * p.w + (x / S | 0)) * 4; if (p.data[q + 3]) p.data.copy(o.data, (y * o.w + at * S + x) * 4, q, q + 4); } at += p.w + 4; }
fs.writeFileSync(path.join(O, as + ".png"), enc(o)); console.log(as, o.w + "x" + o.h);
