// node loop.cjs strip.png out.gif [frames 24] [cs a frame 14] : a page's strip (195x422 cells, 8 a row) as a GIF at twice the size
const { gif, big, K } = require("./gif.cjs"), fs = require("fs"), [src, out, n = 24, dl = 14] = process.argv.slice(2), m = K.decode(fs.realpathSync(src)), W = 195, H = 422, frames = [], seen = new Set();
for (let i = 0; i < +n; i++) { const c = K.canvas(W, H, "000000"), X = (i % 8) * W, Y = (i / 8 | 0) * H; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const p = ((Y + y) * m.w + X + x) * 4; m.data.copy(c.px, (y * W + x) * 3, p, p + 3); seen.add(m.data[p] << 16 | m.data[p + 1] << 8 | m.data[p + 2]); } frames.push({ c0: c, c: big(c, 2), dl: +dl }); }
console.log(out, seen.size, "colours"); gif(out, frames);
