// Independent check of the berserker output: reads the PNGs only, shares no code with the builder.
const fs = require('fs'), path = require('path');
const { decode } = require(process.env.TEMP + '/png.cjs');
const OUT = path.join(__dirname, 'out'), U = 'berserker', DIRS = ['s','se','e','ne','n','nw','w','sw'];
let bad = 0; const fail = m => { bad++; console.log('FAIL ' + m); };
const want = [];
for (const d of DIRS) { want.push([`${U}_${d}.png`, 80]); for (const a of ['idle','walk','attack','death']) want.push([`${U}_${d}_${a}.png`, 640]); want.push([`${U}_corpse_${d}.png`, 80]); }
const have = fs.readdirSync(OUT).filter(f => f.startsWith(U + '_') && f.endsWith('.png'));
if (have.length !== 48) fail(`file count ${have.length}`);
const colours = new Set(); let minM = [99, 99, 99], minAt = ['', '', ''], low = 0, lowAt = '';
const img = {};
for (const [f, w] of want) {
  const p = path.join(OUT, f); if (!fs.existsSync(p)) { fail('missing ' + f); continue; }
  const im = decode(p); img[f] = im;
  if (im.w !== w || im.h !== 80) fail(`${f} size ${im.w}x${im.h}`);
  for (let c = 0; c < im.w / 80; c++) {
    let x0 = 80, x1 = -1, y0 = 80, y1 = -1;
    for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) {
      const i = (y * im.w + c * 80 + x) * 4, a = im.data[i + 3];
      if (a !== 0 && a !== 255) fail(`${f} cell ${c} alpha ${a}`);
      if (a) { colours.add((im.data[i] << 16 | im.data[i + 1] << 8 | im.data[i + 2]).toString(16).padStart(6, '0'));
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    }
    if (x1 < 0) { fail(`${f} cell ${c} empty`); continue; }
    if (y1 >= 79) fail(`${f} cell ${c} row 79 used`);
    const m = [x0, 79 - x1, y0];
    m.forEach((v, k) => { if (v < 3) fail(`${f} cell ${c} margin ${'LRT'[k]} ${v}`); if (v < minM[k]) { minM[k] = v; minAt[k] = `${f}#${c}`; } });
    if (y1 > low) { low = y1; lowAt = `${f}#${c}`; }
    if (!/attack/.test(f) && y1 > 72) fail(`${f} cell ${c} below ground row: ${y1}`);
  }
}
const cell = (im, c) => { const o = Buffer.alloc(80 * 80 * 4); for (let y = 0; y < 80; y++) im.data.copy ? Buffer.from(im.data.buffer, im.data.byteOffset).copy(o, y * 320, (y * im.w + c * 80) * 4, (y * im.w + c * 80 + 80) * 4) : 0; return o; };
const same = (a, b) => Buffer.compare(a, b) === 0;
for (const d of DIRS) {
  const st = img[`${U}_${d}.png`], id = img[`${U}_${d}_idle.png`], at = img[`${U}_${d}_attack.png`], de = img[`${U}_${d}_death.png`], co = img[`${U}_corpse_${d}.png`];
  if (!st || !id || !at || !de || !co) continue;
  const s = cell(st, 0);
  if (!same(s, cell(id, 0))) fail(`${d}: idle frame 0 != still`);
  if (!same(s, cell(at, 0))) fail(`${d}: attack frame 0 != still`);
  if (!same(s, cell(at, 7))) fail(`${d}: attack frame 7 != still`);
  if (!same(cell(co, 0), cell(de, 7))) fail(`${d}: corpse != last death frame`);
  if (same(cell(id, 0), cell(id, 4))) fail(`${d}: idle does not move`);
}
// no view is a mirror of another
const flip = b => { const o = Buffer.alloc(b.length); for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) b.copy(o, (y * 80 + 79 - x) * 4, (y * 80 + x) * 4, (y * 80 + x) * 4 + 4); return o; };
for (const [a, b] of [['se','sw'],['e','w'],['ne','nw']]) if (img[`${U}_${a}.png`] && same(flip(cell(img[`${U}_${a}.png`], 0)), cell(img[`${U}_${b}.png`], 0))) fail(`${a} is a mirror of ${b}`);
if (colours.size > 32) fail(`colours ${colours.size}`);
// ground point: lowest solid row of each still, and the still's height
const rows = {}; for (const d of DIRS) { const im = img[`${U}_${d}.png`]; let y0 = 80, y1 = -1; for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) if (im.data[(y * 80 + x) * 4 + 3]) { if (y < y0) y0 = y; if (y > y1) y1 = y; } rows[d] = `${y0}..${y1}`; if (y1 !== 72) fail(`${d} still feet on row ${y1}`); }
console.log(`files ${have.length}, colours ${colours.size}, min margins L ${minM[0]} (${minAt[0]}) R ${minM[1]} (${minAt[1]}) T ${minM[2]} (${minAt[2]}), lowest row ${low} (${lowAt})`);
console.log('still rows', JSON.stringify(rows));
console.log(bad ? `${bad} FAILURES` : 'ALL CHECKS PASS');
