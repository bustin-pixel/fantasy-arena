// Animated GIF preview (no dependencies). Copy of ../sheets/gif-all.cjs with --grid=N added.
//
//   node tools/blender-sprites/orc/gif.cjs <out.gif> [--cell=160] [--scale=1] [--bg=4b4f57] <folder> [<folder> ...]
//
// One row per folder of strips (orc_<dir>_<anim>.png, 8 frames of
// cell x cell). Columns are walk se, walk ne, attack se, attack ne. --scale enlarges with hard pixel
// edges (for low-resolution pixel sprites). Plays at 10 frames a second.
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const root = __dirname;
const argv = process.argv.slice(2);
const opt = (name, dflt) => {
  const a = argv.find((x) => x.startsWith("--" + name + "="));
  return a ? a.slice(name.length + 3) : dflt;
};
const [outFile, ...variants] = argv.filter((a) => !a.startsWith("--"));
const folderOf = (v) =>
  v.includes("/") || v.includes("\\") ? path.resolve(v) : path.join(root, "variants", v, "out");
const UNIT = opt("unit", "orc");
const ANIMS = opt("anims", "idle,walk,attack,death").split(",");
const ROWS = opt("dirs", "se,ne").split(","); // one row per direction, one column per animation
const SRC = Number(opt("cell", 160)); // size of one frame in the strips
const SCALE = Number(opt("scale", 1));
const CELL = SRC * SCALE; // size of one frame in the GIF
const FRAMES = 8;
const BG = opt("bg", "4b4f57").match(/../g).map((h) => parseInt(h, 16));

function decodePng(file) {
  const b = fs.readFileSync(file);
  let p = 8, w, h, ct, bd;
  const idat = [];
  while (p < b.length) {
    const len = b.readUInt32BE(p), type = b.toString("ascii", p + 4, p + 8);
    const d = b.subarray(p + 8, p + 8 + len);
    if (type === "IHDR") { w = d.readUInt32BE(0); h = d.readUInt32BE(4); bd = d[8]; ct = d[9]; }
    else if (type === "IDAT") idat.push(d);
    p += 12 + len;
  }
  if (ct !== 6 || bd !== 8) throw new Error(`${file}: need 8-bit RGBA, got type ${ct} depth ${bd}`);
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * 4, out = Buffer.alloc(w * h * 4);
  let prev = Buffer.alloc(stride), q = 0;
  for (let y = 0; y < h; y++) {
    const f = raw[q++], line = Buffer.from(raw.subarray(q, q + stride));
    q += stride;
    for (let i = 0; i < stride; i++) {
      const a = i >= 4 ? line[i - 4] : 0, up = prev[i], c = i >= 4 ? prev[i - 4] : 0;
      let v = line[i];
      if (f === 1) v += a;
      else if (f === 2) v += up;
      else if (f === 3) v += (a + up) >> 1;
      else if (f === 4) {
        const pa = Math.abs(up - c), pb = Math.abs(a - c), pc = Math.abs(a + up - 2 * c);
        v += pa <= pb && pa <= pc ? a : pb <= pc ? up : c;
      }
      line[i] = v & 255;
    }
    line.copy(out, y * stride);
    prev = line;
  }
  return { w, h, data: out };
}

// ---- compose the frames (RGB, on the floor colour) -------------------------
const GRID = Number(opt("grid", 0)); // --grid=N: the cells (dir x anim, dirs outermost) flow into rows of N
const NCELL = ROWS.length * ANIMS.length;
const W = (GRID ? GRID : ANIMS.length) * CELL, H = (GRID ? Math.ceil(NCELL / GRID) : ROWS.length) * CELL;
const frames = Array.from({ length: FRAMES }, () => {
  const f = Buffer.alloc(W * H * 3);
  for (let i = 0; i < W * H; i++) { f[i * 3] = BG[0]; f[i * 3 + 1] = BG[1]; f[i * 3 + 2] = BG[2]; }
  return f;
});
ROWS.forEach((dir, r0) => {
  ANIMS.forEach((anim, c0) => {
    const k = r0 * ANIMS.length + c0, r = GRID ? Math.floor(k / GRID) : r0, c = GRID ? k % GRID : c0;
    if (dir === "-") return; // a blank cell (the middle of a compass grid)
    const im = decodePng(path.join(folderOf(variants[0]), `${UNIT}_${dir}_${anim}.png`));
    for (let f = 0; f < FRAMES; f++)
      for (let y = 0; y < CELL; y++)
        for (let x = 0; x < CELL; x++) {
          const sx = Math.floor(x / SCALE), sy = Math.floor(y / SCALE);
          const s = (sy * im.w + f * SRC + sx) * 4, a = im.data[s + 3] / 255;
          if (a === 0) continue;
          const d = ((r * CELL + y) * W + c * CELL + x) * 3;
          for (let k = 0; k < 3; k++) frames[f][d + k] = Math.round(im.data[s + k] * a + BG[k] * (1 - a));
        }
  });
});

// ---- 256-colour palette: the most used 15-bit colour bins ------------------
const bins = new Map();
for (const f of frames)
  for (let i = 0; i < f.length; i += 3) {
    const key = ((f[i] >> 3) << 10) | ((f[i + 1] >> 3) << 5) | (f[i + 2] >> 3);
    let e = bins.get(key);
    if (!e) bins.set(key, (e = [0, 0, 0, 0]));
    e[0]++; e[1] += f[i]; e[2] += f[i + 1]; e[3] += f[i + 2];
  }
const top = [...bins.entries()].sort((a, b) => b[1][0] - a[1][0]).slice(0, 256);
const pal = top.map(([, e]) => [Math.round(e[1] / e[0]), Math.round(e[2] / e[0]), Math.round(e[3] / e[0])]);
while (pal.length < 256) pal.push([0, 0, 0]);
const nearest = new Map(top.map(([k], i) => [k, i]));
function index(r, g, b) {
  const key = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
  let i = nearest.get(key);
  if (i === undefined) {
    let best = 1e9;
    for (let p = 0; p < top.length; p++) {
      const d = (pal[p][0] - r) ** 2 + (pal[p][1] - g) ** 2 + (pal[p][2] - b) ** 2;
      if (d < best) { best = d; i = p; }
    }
    nearest.set(key, i);
  }
  return i;
}

// ---- GIF89a ---------------------------------------------------------------
function lzw(minCode, px) {
  const clear = 1 << minCode, eoi = clear + 1;
  let size = minCode + 1, next = eoi + 1, table = new Map();
  const out = [];
  let cur = 0, bits = 0;
  const emit = (c) => {
    cur |= c << bits; bits += size;
    while (bits >= 8) { out.push(cur & 255); cur >>>= 8; bits -= 8; }
  };
  emit(clear);
  let prefix = px[0];
  for (let i = 1; i < px.length; i++) {
    const k = px[i], key = (prefix << 8) | k, hit = table.get(key);
    if (hit !== undefined) { prefix = hit; continue; }
    emit(prefix);
    if (next === 4096) { emit(clear); next = eoi + 1; size = minCode + 1; table = new Map(); }
    else { if (next >= 1 << size) size++; table.set(key, next++); }
    prefix = k;
  }
  emit(prefix); emit(eoi);
  if (bits > 0) out.push(cur & 255);
  return Buffer.from(out);
}
const u16 = (n) => [n & 255, n >> 8];
const parts = [Buffer.from("GIF89a"), Buffer.from([...u16(W), ...u16(H), 0xf7, 0, 0]), Buffer.from(pal.flat())];
parts.push(Buffer.from([0x21, 0xff, 0x0b, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0]));
for (const f of frames) {
  const px = new Uint8Array(W * H);
  for (let i = 0; i < W * H; i++) px[i] = index(f[i * 3], f[i * 3 + 1], f[i * 3 + 2]);
  parts.push(Buffer.from([0x21, 0xf9, 4, 0x04, ...u16(10), 0, 0]));
  parts.push(Buffer.from([0x2c, 0, 0, 0, 0, ...u16(W), ...u16(H), 0, 8]));
  const data = lzw(8, px);
  for (let o = 0; o < data.length; o += 255) {
    const chunk = data.subarray(o, o + 255);
    parts.push(Buffer.from([chunk.length]), chunk);
  }
  parts.push(Buffer.from([0]));
}
parts.push(Buffer.from([0x3b]));
fs.writeFileSync(outFile, Buffer.concat(parts));
console.log(`${outFile}: ${W}x${H}, ${FRAMES} frames, ${Math.round(fs.statSync(outFile).size / 1024)} KB, ${bins.size} colour bins`);
