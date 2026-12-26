// node wide.cjs look            : stitches out/_w_e_0..8.png -> out/_wide.png and a 2x picture, and says how far the approved middle has moved
// export.cjs packs the game's copies after "bash wide.sh all"
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("../grubbins/png.cjs");
const O = path.join(__dirname, "out"), G = path.join(__dirname, "../../../public/sprites/forge/smithy"), HALF = 270, UP = 60, W = 195, N = 9;
const px = (m, i) => m.data.readUInt32BE(i * 4), stitch = s => { const p = Array.from({ length: N }, (_, i) => K.decode(path.join(O, `_w_${s}_${i}.png`))), m = blank(p.reduce((a, i) => a + i.w, 0), p[0].h); let x = 0; for (const i of p) { put(m, i, x, 0); x += i.w; } return m; };
// how many of the middle's pixels are not the approved picture's; where
const diff = (w, room) => { let bad = 0, b = [999, 999, -1, -1]; for (let y = 0; y < room.h; y++) for (let x = 0; x < W; x++) if (px(w, (y + UP) * w.w + x + HALF) !== px(room, y * W + x)) { bad++; b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)]; } return [bad, b]; };
module.exports = { stitch, diff, HALF, UP, W, G, O, px, K, enc, blank, put };
if (require.main === module) {
  const w = stitch("e"), r = K.decode(path.join(O, "light1_00.png")), [bad, b] = diff(w, r); fs.writeFileSync(path.join(O, "_wide.png"), enc(w)); console.log("wide", w.w + "x" + w.h, "middle differs by", bad, bad ? b : "");
  const c = K.canvas(w.w * 2, w.h * 2, "000000"); K.blit(c, w, 0, 0, w.w, w.h, 0, 0, 2); K.png(path.join(O, "_wide2x.png"), c);
}
