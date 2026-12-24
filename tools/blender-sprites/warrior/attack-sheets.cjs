// The warrior's attack (the whirlwind), for review (no dependencies; adapted from ../knight2/attack-sheets.cjs):
//
//   node tools/blender-sprites/warrior/attack-sheets.cjs <new folder> [<old folder>]
//
// Reads warrior_<dir>_attack.png (8 frames of 80 x 80) for the eight directions and writes into <new folder>:
//   attack.gif          4x, the eight views in a grid (s se e ne / n nw w sw), 10 frames a second, the carry held at the end
//   attack_compare.png  (only with <old folder>) 3x on #3a3a40: for each view, in compass order, the old strip above the new
//   carry_compare.png   (only while ./out_before_carry is there) 4x on #3a3a40: the eight stills in three rows (before the carry
//                       became one, round one of the one carry, now), each column under its view
//   ns_compare.png      (only while ./out_true_before_ns and ../orc/true/out are there) 4x on #3a3a40: for s, then n, three
//                       rows (left from the knight's script; not made for the warrior, who has no such folder)
const fs = require("fs");
const path = require("path");
const zlib = require("zlib");

const [NEW, OLD] = process.argv.slice(2).map((p) => path.resolve(p));
const DIRS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"];
const CELL = 80, FRAMES = 8, BG = [0x3a, 0x3a, 0x40];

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

function encodePng(file, W, H, rgb) {
  const raw = Buffer.alloc((W * 3 + 1) * H);
  for (let y = 0; y < H; y++) rgb.copy(raw, y * (W * 3 + 1) + 1, y * W * 3, (y + 1) * W * 3);
  const T = [];
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; }
  const crc = (b) => { let c = ~0; for (const v of b) c = T[(c ^ v) & 255] ^ (c >>> 8); return (~c) >>> 0; };
  const chunk = (t, d) => {
    const l = Buffer.alloc(4); l.writeUInt32BE(d.length);
    const td = Buffer.concat([Buffer.from(t), d]);
    const c = Buffer.alloc(4); c.writeUInt32BE(crc(td));
    return Buffer.concat([l, td, c]);
  };
  const ih = Buffer.alloc(13); ih.writeUInt32BE(W, 0); ih.writeUInt32BE(H, 4); ih[8] = 8; ih[9] = 2;
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih),
    chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
}

// one frame of a strip, enlarged with hard edges, on to an RGB canvas
function blit(dst, W, im, frame, x0, y0, scale) {
  for (let y = 0; y < CELL * scale; y++)
    for (let x = 0; x < CELL * scale; x++) {
      const s = (Math.floor(y / scale) * im.w + frame * CELL + Math.floor(x / scale)) * 4;
      if (!im.data[s + 3]) continue;
      const d = ((y0 + y) * W + x0 + x) * 3;
      dst[d] = im.data[s]; dst[d + 1] = im.data[s + 1]; dst[d + 2] = im.data[s + 2];
    }
}
const canvas = (W, H) => { const f = Buffer.alloc(W * H * 3); for (let i = 0; i < W * H; i++) { f[i * 3] = BG[0]; f[i * 3 + 1] = BG[1]; f[i * 3 + 2] = BG[2]; } return f; };

// a 3 x 5 face for the labels
const GLYPH = { S: "111100111001111", E: "111100110100111", N: "110101101101101", W: "101101101111111", O: "111101101101111",
  L: "100100100100111", D: "110101101101110", " ": "000000000000000", R: "110101110101101", C: "111100100100111",
  B: "110101110101110", F: "111100110100100", A: "010101111101101", T: "111010010010010" };
function label(dst, W, text, x0, y0, k, col) {
  [...text].forEach((ch, i) => {
    const g = GLYPH[ch] || GLYPH[" "];
    for (let j = 0; j < 15; j++) if (g[j] === "1")
      for (let y = 0; y < k; y++) for (let x = 0; x < k; x++) {
        const d = ((y0 + Math.floor(j / 3) * k + y) * W + x0 + i * 4 * k + (j % 3) * k + x) * 3;
        dst[d] = col[0]; dst[d + 1] = col[1]; dst[d + 2] = col[2];
      }
  });
}

const strips = (folder) => Object.fromEntries(DIRS.map((d) => [d, decodePng(path.join(folder, `warrior_${d}_attack.png`))]));
const now = strips(NEW);

// ---- attack_compare.png ------------------------------------------------------
if (OLD && fs.existsSync(OLD)) {
  const old = strips(OLD), S = 3, GAP = 18, LAB = 60;
  const W = LAB + FRAMES * CELL * S, GH = 2 * CELL * S + GAP, H = DIRS.length * GH;
  const img = canvas(W, H);
  DIRS.forEach((d, g) => {
    const y0 = g * GH + GAP / 2;
    for (let x = 0; x < W; x++) for (let k = 0; k < 3; k++) img[((g * GH) * W + x) * 3 + k] = 0x26;      // a rule between the views
    for (let f = 0; f < FRAMES; f++) {
      blit(img, W, old[d], f, LAB + f * CELL * S, y0, S);
      blit(img, W, now[d], f, LAB + f * CELL * S, y0 + CELL * S, S);
    }
    label(img, W, d.toUpperCase(), 8, y0 + 12, 4, [0xe9, 0xbc, 0x7a]);
    label(img, W, "OLD", 8, y0 + 110, 3, [0x8d, 0x97, 0xa6]);
    label(img, W, "NEW", 8, y0 + CELL * S + 110, 3, [0xdd, 0xe3, 0xec]);
  });
  encodePng(path.join(NEW, "attack_compare.png"), W, H, img);
  console.log(`${path.join(NEW, "attack_compare.png")}: ${W}x${H}`);
}

// ---- ns_compare.png ----------------------------------------------------------
{
  const BEFORE = path.join(__dirname, "out_true_before_ns"), ORC = path.join(__dirname, "..", "orc", "true", "out");
  const has = (f) => fs.existsSync(f);
  if (["s", "n"].every((d) => has(path.join(BEFORE, `warrior_${d}_attack.png`)) && has(path.join(ORC, `orc_${d}_attack.png`)))) {
    const S = 4, GAP = 24, LAB = 92, ROWS = 3;
    const W = LAB + FRAMES * CELL * S, GH = ROWS * CELL * S + GAP, H = 2 * GH;
    const img = canvas(W, H);
    ["s", "n"].forEach((d, g) => {
      const y0 = g * GH + GAP / 2;
      for (let x = 0; x < W; x++) for (let k = 0; k < 3; k++) img[((g * GH) * W + x) * 3 + k] = 0x26;
      const rows = [["ORC", decodePng(path.join(ORC, `orc_${d}_attack.png`)), [0x8d, 0x97, 0xa6]],
        ["BEFORE", decodePng(path.join(BEFORE, `warrior_${d}_attack.png`)), [0x8d, 0x97, 0xa6]], ["AFTER", now[d], [0xdd, 0xe3, 0xec]]];
      rows.forEach(([name, im, col], r) => {
        for (let f = 0; f < FRAMES; f++) blit(img, W, im, f, LAB + f * CELL * S, y0 + r * CELL * S, S);
        label(img, W, name, 8, y0 + r * CELL * S + 150, 3, col);
      });
      label(img, W, d.toUpperCase(), 8, y0 + 14, 5, [0xe9, 0xbc, 0x7a]);
    });
    encodePng(path.join(NEW, "ns_compare.png"), W, H, img);
    console.log(`${path.join(NEW, "ns_compare.png")}: ${W}x${H}`);
  }
}

// ---- carry_compare.png ---------------------------------------------------------
// (only while ./out_before_carry is there) the eight stills, 4x on #3a3a40, each column under its view, three rows:
// BEFORE (out_before_carry: each view had its own heading), ROUND 1 (out_carry_r1: one carry, low and flat), NOW
{
  const ROWS = [["BEFORE", path.join(__dirname, "out_before_carry"), [0x8d, 0x97, 0xa6]], ["ROUND 1", path.join(__dirname, "out_carry_r1"), [0x8d, 0x97, 0xa6]],
    ["NOW", NEW, [0xdd, 0xe3, 0xec]]].filter(([, dir]) => DIRS.every((d) => fs.existsSync(path.join(dir, `warrior_${d}.png`))));
  if (ROWS.length > 1) {
    Object.assign(GLYPH, { U: "101101101101111", 1: "010110010010111" });
    const S = 4, TOP = 44, LAB = 124;
    const W = LAB + DIRS.length * CELL * S, H = TOP + ROWS.length * CELL * S;
    const img = canvas(W, H);
    ROWS.forEach(([name, dir, col], r) => {
      DIRS.forEach((d, i) => blit(img, W, decodePng(path.join(dir, `warrior_${d}.png`)), 0, LAB + i * CELL * S, TOP + r * CELL * S, S));
      if (r) for (let x = 0; x < W; x++) for (let k = 0; k < 3; k++) img[((TOP + r * CELL * S) * W + x) * 3 + k] = 0x26;
      label(img, W, name, 8, TOP + r * CELL * S + 150, 4, col);
    });
    DIRS.forEach((d, i) => {
      const x0 = LAB + i * CELL * S;
      label(img, W, d.toUpperCase(), x0 + CELL * S / 2 - d.length * 10, 10, 5, [0xe9, 0xbc, 0x7a]);
      if (i) for (let y = 0; y < H; y++) for (let k = 0; k < 3; k++) img[(y * W + x0) * 3 + k] = 0x26;
    });
    encodePng(path.join(NEW, "carry_compare.png"), W, H, img);
    console.log(`${path.join(NEW, "carry_compare.png")}: ${W}x${H}`);
  }
}

// ---- attack.gif --------------------------------------------------------------
{
  const S = 4, COLS = 4, W = COLS * CELL * S, H = Math.ceil(DIRS.length / COLS) * CELL * S;
  const frames = [];
  for (let f = 0; f < FRAMES; f++) {
    const img = canvas(W, H);
    DIRS.forEach((d, i) => {
      blit(img, W, now[d], f, (i % COLS) * CELL * S, Math.floor(i / COLS) * CELL * S, S);
      label(img, W, d.toUpperCase(), (i % COLS) * CELL * S + 8, Math.floor(i / COLS) * CELL * S + 8, 3, [0x66, 0x70, 0x80]);
    });
    frames.push(img);
  }
  const pal = [], idx = new Map();
  const pix = frames.map((f) => {
    const px = new Uint8Array(W * H);
    for (let i = 0; i < W * H; i++) {
      const key = (f[i * 3] << 16) | (f[i * 3 + 1] << 8) | f[i * 3 + 2];
      let p = idx.get(key);
      if (p === undefined) { p = pal.length; if (p > 255) throw new Error("more than 256 colours"); pal.push([f[i * 3], f[i * 3 + 1], f[i * 3 + 2]]); idx.set(key, p); }
      px[i] = p;
    }
    return px;
  });
  const ncol = pal.length;
  while (pal.length < 256) pal.push([0, 0, 0]);
  function lzw(minCode, px) {
    const clear = 1 << minCode, eoi = clear + 1;
    let size = minCode + 1, next = eoi + 1, table = new Map();
    const out = [];
    let cur = 0, bits = 0;
    const emit = (c) => { cur |= c << bits; bits += size; while (bits >= 8) { out.push(cur & 255); cur >>>= 8; bits -= 8; } };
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
  pix.forEach((px, f) => {
    parts.push(Buffer.from([0x21, 0xf9, 4, 0x04, ...u16(f === FRAMES - 1 ? 50 : 10), 0, 0]));      // the carry is held half a second
    parts.push(Buffer.from([0x2c, 0, 0, 0, 0, ...u16(W), ...u16(H), 0, 8]));
    const data = lzw(8, px);
    for (let o = 0; o < data.length; o += 255) { const c = data.subarray(o, o + 255); parts.push(Buffer.from([c.length]), c); }
    parts.push(Buffer.from([0]));
  });
  parts.push(Buffer.from([0x3b]));
  const out = path.join(NEW, "attack.gif");
  fs.writeFileSync(out, Buffer.concat(parts));
  console.log(`${out}: ${W}x${H}, ${FRAMES} frames, ${Math.round(fs.statSync(out).size / 1024)} KB, ${ncol} colours`);
}
