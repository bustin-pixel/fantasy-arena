// The three guides' portraits, from out/ into the game: public/sprites/keep/guides.png, one row a speaker, eight frames to a row (54 x 74 each).
//   archivist 0-3 the candle's flames, 4-7 the same with his jaw down
//   grubbins  rest, breath, blink, an ear up, talking x2        smith  rest, breath, blink, pleased, talking x2
// RUN  bash busts.sh, then node export.cjs      (src/components/guide/cardPlan.ts knows the rows and the frames)
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("../grubbins/png.cjs"), O = path.join(__dirname, "out"), W = 54, H = 74;
const o = blank(W * 8, H * 3); [["archivist", 8], ["grubbins", 6], ["smith", 6]].forEach(([who, n], r) => { for (let i = 0; i < n; i++) { const p = K.decode(path.join(O, `_${who}_${i}.png`)); if (p.w !== W || p.h !== H) throw new Error(who + i + " is " + p.w + "x" + p.h); put(o, p, i * W, r * H); } });
const b = enc(o); fs.writeFileSync(path.join(__dirname, "../../../public/sprites/keep/guides.png"), b); console.log("guides", o.w + "x" + o.h, Math.round(b.length / 102.4) / 10, "KB");
