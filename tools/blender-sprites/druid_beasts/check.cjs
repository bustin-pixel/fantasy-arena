// node check.cjs <unit id> ...   -- an independent check of out/<id>/ against the output contract (shares no code with beast.py)
const fs = require("fs"), path = require("path");
const { decode } = require(process.env.TEMP + "/png.cjs");
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], CLIPS = ["idle", "walk", "attack", "death"];
let failed = 0;
for (const id of process.argv.slice(2)) {
  const dir = path.join(__dirname, "out", id), bad = [], colours = new Set();
  const want = [];
  for (const d of DIRS) { want.push(`${id}_${d}.png`, `${id}_corpse_${d}.png`); for (const c of CLIPS) want.push(`${id}_${d}_${c}.png`); }
  const have = fs.readdirSync(dir).filter(f => f.startsWith(id + "_") && f.endsWith(".png"));
  if (have.length !== 48) bad.push(`game files: ${have.length}, not 48`);
  for (const f of want) if (!have.includes(f)) bad.push("missing " + f);
  const im = {};
  for (const f of want.filter(f => have.includes(f))) im[f] = decode(path.join(dir, f));
  const cell = (p, k) => { const o = Buffer.alloc(80 * 80 * 4); for (let y = 0; y < 80; y++) p.data.copy(o, y * 320, (y * p.w + k * 80) * 4, (y * p.w + k * 80 + 80) * 4); return o; };
  let minL = 99, minR = 99, minT = 99, low = 0, stillLow = [], hSe = null;
  for (const [f, p] of Object.entries(im)) {
    const strip = /_(idle|walk|attack|death)\.png$/.test(f);
    if (p.h !== 80 || p.w !== (strip ? 640 : 80)) bad.push(`${f}: ${p.w}x${p.h}`);
    for (let k = 0; k < p.w / 80; k++) {
      const c = cell(p, k); let top = 99, bot = -1, l = 99, r = -1;
      for (let y = 0; y < 80; y++) for (let x = 0; x < 80; x++) {
        const o = (y * 80 + x) * 4, a = c[o + 3];
        if (a !== 0 && a !== 255) bad.push(`${f} cell ${k}: alpha ${a}`);
        if (!a) continue;
        colours.add((c[o] << 16) | (c[o + 1] << 8) | c[o + 2]);
        top = Math.min(top, y); bot = Math.max(bot, y); l = Math.min(l, x); r = Math.max(r, x);
      }
      if (bot < 0) { bad.push(`${f} cell ${k}: empty`); continue; }
      if (bot >= 79) bad.push(`${f} cell ${k}: row 79 is not empty`);
      if (l < 3 || 79 - r < 3 || top < 3) bad.push(`${f} cell ${k}: margins L ${l} R ${79 - r} T ${top}`);
      minL = Math.min(minL, l); minR = Math.min(minR, 79 - r); minT = Math.min(minT, top); low = Math.max(low, bot);
      if (!strip && !f.includes("corpse")) { stillLow.push(bot); if (f === `${id}_se.png`) hSe = [top, bot, l, r]; }
    }
  }
  for (const d of DIRS) {
    const st = im[`${id}_${d}.png`], g = c => im[`${id}_${d}_${c}.png`];
    if (!st || CLIPS.some(c => !g(c)) || !im[`${id}_corpse_${d}.png`]) continue;
    if (!cell(g("idle"), 0).equals(st.data)) bad.push(`${d}: idle frame 0 is not the still`);
    if (!cell(g("attack"), 0).equals(st.data)) bad.push(`${d}: attack frame 0 is not the still`);
    if (!cell(g("attack"), 7).equals(st.data)) bad.push(`${d}: attack frame 7 is not the still`);
    if (!cell(g("death"), 7).equals(im[`${id}_corpse_${d}.png`].data)) bad.push(`${d}: the corpse is not the last death frame`);
    for (const e of DIRS) if (e !== d && im[`${id}_${e}.png`]) {       // no view is another one mirrored
      const o = im[`${id}_${e}.png`].data; let same = true;
      for (let y = 0; y < 80 && same; y++) for (let x = 0; x < 80; x++) if (st.data.readUInt32LE((y * 80 + x) * 4) !== o.readUInt32LE((y * 80 + 79 - x) * 4)) { same = false; break; }
      if (same) bad.push(`${d} is ${e} mirrored`);
    }
  }
  if (colours.size > 32) bad.push(`${colours.size} colours`);
  if (stillLow.some(b => b !== 72)) bad.push(`stills' lowest rows: ${stillLow.join(" ")}`);
  console.log(`${id}: ${have.length} game files, ${colours.size} colours, least margins L ${minL} R ${minR} T ${minT}, lowest row anywhere ${low}, ` +
    `se still rows ${hSe && hSe[0]}..${hSe && hSe[1]} cols ${hSe && hSe[2]}..${hSe && hSe[3]} -> ${bad.length ? "FAILED" : "all checks passed"}`);
  bad.slice(0, 30).forEach(b => console.log("   " + b));
  failed += bad.length;
}
process.exit(failed ? 1 : 0);
