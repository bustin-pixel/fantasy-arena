// node still.cjs : in his 24 frames only he, his quill and the flames may change; every other pixel is taken from the first frame
const K = require("../chests/sheet.cjs"), { enc } = require("../grubbins/png.cjs"), fs = require("fs"), D = require("path").join(__dirname, "out/"), nm = i => "desk" + (i ? "_" + i : ""), F = [], M = [];
for (let i = 0; i < 24; i++) { F.push(K.decode(D + nm(i) + ".png")); M.push(K.decode(D + nm(i) + "_mask.png")); }
const { w, h } = F[0], live = m => { const o = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (m.data[(y * w + x) * 4] > 128) for (const [a, b] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + a, Y = y + b; if (X >= 0 && Y >= 0 && X < w && Y < h) o[Y * w + X] = 1; } return o; }, L = M.map(live); let back = 0;
for (let q = 1; q < 24; q++) { for (let i = 0; i < w * h; i++) if (!L[q][i] && !L[0][i]) for (let c = 0; c < 3; c++) { if (F[q].data[i * 4 + c] !== F[0].data[i * 4 + c]) back++; F[q].data[i * 4 + c] = F[0].data[i * 4 + c]; } fs.writeFileSync(D + nm(q) + ".png", enc(F[q])); }
console.log("put back", back, "values");
