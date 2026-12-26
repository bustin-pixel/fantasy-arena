const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs"), D = path.join(__dirname, "out"), [n, N, as = n] = process.argv.slice(2);
for (const [src, out] of [[n, as], [n + "_mask", as + "_mask"]]) { const f = k => path.join(D, `_${src}_${String(k).padStart(2, "0")}.png`); if (!fs.existsSync(f(0))) continue;
  const p = Array.from({ length: +N }, (_, k) => K.decode(f(k))), o = blank(p[0].w, p.reduce((h, q) => h + q.h, 0)); let y = 0; for (const q of p) { q.data.copy(o.data, y * o.w * 4); y += q.h; }
  fs.writeFileSync(path.join(D, out + ".png"), enc(o)); for (let k = 0; k < +N; k++) fs.unlinkSync(f(k)); console.log(out, o.w + "x" + o.h); }
