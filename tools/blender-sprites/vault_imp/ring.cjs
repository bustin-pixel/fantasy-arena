// node ring.cjs <strip.png> <out.png> <scale> [bg] : the portal strip over a rough stand-in of the game's ring (mine, only to judge the strip)
const { decode, encode } = require("./sheet.cjs"); const fs = require("fs");
const [, , f, out, sc, bg = "283038"] = process.argv; const S = +sc, im = decode(f), c = im.h, n = im.w / c, cols = 5, CW = 64, CH = 64, X0 = 8, Y0 = 14;
const W = CW * cols * S, H = CH * Math.ceil(n / cols) * S, px = Buffer.alloc(W * H * 4); const h = s => s.match(/../g).map(v => parseInt(v, 16));
for (let k = 0; k < n; k++) for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { const X = x + X0 + .5, Y = y + Y0 + .5; let col = h(bg);
  const d = Math.hypot((X - 40) / 13, (Y - 53) / 19), d2 = Math.hypot((X - 40) / 17, (Y - 53) / 23); const inside = d < 1;
  if (k < 13) { if (d2 < 1) col = h("1d4ed8"); if (d2 < .93) col = h("38bdf8"); if (d2 < .86) col = h("a5f3fc"); if (inside) col = h("05070f"); }
  const p = ((y + Y0) * im.w + k * c + x + X0) * 4; if (im.data[p + 3] && (k > 4 || inside)) col = [im.data[p], im.data[p + 1], im.data[p + 2]];
  for (let sy = 0; sy < S; sy++) for (let sx = 0; sx < S; sx++) { const o = (((Math.floor(k / cols) * CH + y) * S + sy) * W + ((k % cols) * CW + x) * S + sx) * 4; px[o] = col[0]; px[o + 1] = col[1]; px[o + 2] = col[2]; px[o + 3] = 255; } }
fs.writeFileSync(out, encode(W, H, px)); console.log(out, W, H);
