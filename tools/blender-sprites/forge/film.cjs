// A strip of the running game (w x h cells, n to a row, 20 a second) as a GIF at twice the size: node film.cjs strip.png out.gif frames w h perRow
const { gif, big, K } = require("./build.cjs"), fs = require("fs"); const [src, out, n, W, H, R] = process.argv.slice(2).map((v, i) => i < 2 ? v : +v), m = K.decode(fs.realpathSync(src)), frames = [];
for (let i = 0; i < n; i++) { const c = K.canvas(W, H, "000000"), X = (i % R) * W, Y = (i / R | 0) * H; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const p = ((Y + y) * m.w + X + x) * 4; m.data.copy(c.px, (y * W + x) * 3, p, p + 3); }
  const prev = frames[frames.length - 1]; if (prev && prev.c0.px.equals(c.px)) prev.dl += 5; else frames.push({ c0: c, c: big(c, 2), dl: 5 }); }
gif(out, frames);
