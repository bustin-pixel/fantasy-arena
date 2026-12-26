// The Silencer's new pictures (cell 112) against the ones before the grip was changed (cell 80), cut to the same 80 px.
//   node den_silencer/check.cjs <new folder> [<old folder>] [anims]      -> pixels that differ, frame by frame
const fs = require('fs'), path = require('path'), { decode } = require('../sheets/briefs/png.cjs');
const [, , A, B = path.join(__dirname, 'out_before_grip'), an = 'still,idle,walk,death'] = process.argv;
const DIRS = ['s', 'se', 'e', 'ne', 'n', 'nw', 'w', 'sw'];
for (const a of an.split(',')) for (const d of DIRS) {
  const n = `silencer_${d}${a === 'still' ? '' : '_' + a}.png`, p = decode(path.join(A, n)), q = decode(path.join(B, n)), c = p.h, k = q.h, o = (c - k) / 2, out = [];
  for (let f = 0; f < q.w / k; f++) {
    let diff = 0;
    for (let y = 0; y < c; y++) for (let x = 0; x < c; x++) {
      const i = (y * p.w + f * c + x) * 4, X = x - o, Y = y - (c - k), inn = X >= 0 && X < k && Y >= 0;
      const j = inn ? (Y * q.w + f * k + X) * 4 : -1, u = p.data[i + 3], v = inn ? q.data[j + 3] : 0;
      if (u !== v || (u && (p.data[i] !== q.data[j] || p.data[i + 1] !== q.data[j + 1] || p.data[i + 2] !== q.data[j + 2]))) diff++;
    }
    out.push(diff);
  }
  console.log(a, d, out.join(' '));
}
