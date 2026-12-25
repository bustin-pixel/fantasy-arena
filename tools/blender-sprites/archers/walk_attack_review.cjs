// Review sheets for the walking shot (walk_attack), built from the strips in out/<id>/ (no dependencies).
//
//   node tools/blender-sprites/archers/walk_attack_review.cjs
//
//   out/walk_attack_review.png    the Archer: for se, ne, e, w, s, n -- walk, attack and walk_attack one above another, 3x
//                                 (it was walk_attack_compare.png: that name is now the OLD-above-NEW sheet of
//                                 scratch/chunky/strips_compare.cjs)
//   out/walk_attack.gif           all four units, the walk_attack clip looping: a row a direction, a column a unit, 3x
//
// PNG decoder: %TEMP%/png.cjs (as the other helpers here use). The GIF writer is the one of ../sheets/gif-all.cjs.
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const P = require(process.env.TEMP + "/png.cjs");
const OUT = path.join(__dirname, "out");
const UNITS = ["archer", "ranger", "hunter", "mystic_archer"];
const BG = [0x3a, 0x3a, 0x40], BG2 = [0x44, 0x44, 0x4b];
const strip = (u, d, a) => P.decode(path.join(OUT, u, `${u}_${d}_${a}.png`));

// ---- a tiny 3 x 5 pixel face for the labels ---------------------------------
const GLYPH = {
  a: "010101111101101", c: "011100100100011", e: "111100110100111", k: "101101110101101", l: "100100100100111",
  n: "110101101101101", s: "011100010001110", t: "111010010010010", w: "101101111111101", _: "000000000000111",
  i: "111010010010111", r: "110101110101101", h: "101101111101101", u: "101101101101111", g: "011100101101011",
  m: "101111111101101", y: "101101010010010", d: "110101101101110", o: "010101101101010", " ": "000000000000000",
};
function text(cv, s, x, y, k, col) {
  for (const ch of s) {
    const g = GLYPH[ch] || GLYPH[" "];
    for (let i = 0; i < 15; i++) if (g[i] === "1")
      for (let b = 0; b < k; b++) for (let a = 0; a < k; a++) {
        const X = x + (i % 3) * k + a, Y = y + Math.floor(i / 3) * k + b;
        if (X >= 0 && X < cv.w && Y >= 0 && Y < cv.h) cv.data.set(col, (Y * cv.w + X) * 3);
      }
    x += 4 * k;
  }
}
const canvas = (w, h) => { const d = Buffer.alloc(w * h * 3); for (let i = 0; i < w * h; i++) d.set(BG, i * 3); return { w, h, data: d }; };
const fill = (cv, x, y, w, h, c) => { for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) cv.data.set(c, ((y + b) * cv.w + x + a) * 3); };
function blit(cv, im, sx, sy, sw, sh, dx, dy, k) {
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
    const i = ((sy + y) * im.w + sx + x) * 4;
    if (!im.data[i + 3]) continue;
    for (let b = 0; b < k; b++) for (let a = 0; a < k; a++) cv.data.set([im.data[i], im.data[i + 1], im.data[i + 2]], ((dy + y * k + b) * cv.w + dx + x * k + a) * 3);
  }
}

// ---- PNG (RGB) ----------------------------------------------------------------
const CRC = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c; });
const crc = (b) => { let c = -1; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; };
const chunk = (t, d) => { const o = Buffer.alloc(12 + d.length); o.writeUInt32BE(d.length, 0); o.write(t, 4, "ascii"); d.copy(o, 8); o.writeUInt32BE(crc(o.subarray(4, 8 + d.length)), 8 + d.length); return o; };
function writePng(file, cv) {
  const raw = Buffer.alloc((cv.w * 3 + 1) * cv.h);
  for (let y = 0; y < cv.h; y++) cv.data.copy(raw, y * (cv.w * 3 + 1) + 1, y * cv.w * 3, (y + 1) * cv.w * 3);
  const ih = Buffer.alloc(13); ih.writeUInt32BE(cv.w, 0); ih.writeUInt32BE(cv.h, 4); ih[8] = 8; ih[9] = 2;
  fs.writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ih), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]));
  console.log(`${file}: ${cv.w}x${cv.h}`);
}

// ---- 1. the Archer: walk / attack / walk_attack one above another ---------------
{
  const K = 3, Y0 = 4, Y1 = 78, GUT = 150, RH = (Y1 - Y0) * K, GAP = 14;
  const dirs = ["se", "ne", "e", "w", "s", "n"], clips = ["walk", "attack", "walk_attack"];
  const cv = canvas(GUT + 640 * K, 22 + dirs.length * (3 * RH + GAP));
  text(cv, "the release", GUT + 3 * 80 * K + 6, 6, 2, [0xb1, 0x8e, 0x00]);
  dirs.forEach((d, r) => clips.forEach((a, c) => {
    const y = 22 + r * (3 * RH + GAP) + c * RH, im = strip("archer", d, a);
    for (let f = 0; f < 8; f++) {
      if (f % 2) fill(cv, GUT + f * 80 * K, y, 80 * K, RH, BG2);
      for (let x = 0; x < 80 * K; x += 2 * K) fill(cv, GUT + f * 80 * K + x, y + (73 - Y0) * K, K, 1, [90, 90, 100]);      // the ground row (72) ends here
      if (f === 3) fill(cv, GUT + f * 80 * K, y, 80 * K, 2, [0xb1, 0x8e, 0x00]);                                           // the release
    }
    blit(cv, im, 0, Y0, 640, Y1 - Y0, GUT, y, K);
    text(cv, a, 8, y + RH / 2 - 6, 3, a === "walk_attack" ? [0xe8, 0xbf, 0x4c] : [0xa8, 0x9e, 0x7f]);
    if (c === 0) text(cv, d, 8, y + 10, 4, [0xde, 0xd4, 0xb4]);
  }));
  writePng(path.join(OUT, "walk_attack_review.png"), cv);
}

// ---- 2. all four, the clip looping ------------------------------------------------
{
  const K = 3, CELL = 80 * K, dirs = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], HEAD = 26, GUT = 44;
  const W = GUT + UNITS.length * CELL, H = HEAD + dirs.length * CELL;
  const frames = [];
  for (let f = 0; f < 8; f++) {
    const cv = canvas(W, H);
    UNITS.forEach((u, c) => {
      text(cv, u, GUT + c * CELL + 8, 8, 2, [0xde, 0xd4, 0xb4]);
      dirs.forEach((d, r) => {
        if ((r + c) % 2) fill(cv, GUT + c * CELL, HEAD + r * CELL, CELL, CELL, BG2);
        blit(cv, strip(u, d, "walk_attack"), f * 80, 0, 80, 80, GUT + c * CELL, HEAD + r * CELL, K);
      });
    });
    dirs.forEach((d, r) => text(cv, d, 8, HEAD + r * CELL + CELL / 2 - 8, 3, [0xa8, 0x9e, 0x7f]));
    frames.push(cv.data);
  }
  // palette: every colour used (well under 256)
  const idx = new Map(), pal = [];
  for (const f of frames) for (let i = 0; i < f.length; i += 3) { const k = (f[i] << 16) | (f[i + 1] << 8) | f[i + 2]; if (!idx.has(k)) { idx.set(k, pal.length); pal.push([f[i], f[i + 1], f[i + 2]]); } }
  if (pal.length > 256) throw new Error("more than 256 colours: " + pal.length);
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
  for (const f of frames) {
    const px = new Uint8Array(W * H);
    for (let i = 0; i < W * H; i++) px[i] = idx.get((f[i * 3] << 16) | (f[i * 3 + 1] << 8) | f[i * 3 + 2]);
    parts.push(Buffer.from([0x21, 0xf9, 4, 0x04, ...u16(10), 0, 0]));
    parts.push(Buffer.from([0x2c, 0, 0, 0, 0, ...u16(W), ...u16(H), 0, 8]));
    const data = lzw(8, px);
    for (let o = 0; o < data.length; o += 255) { const c = data.subarray(o, o + 255); parts.push(Buffer.from([c.length]), c); }
    parts.push(Buffer.from([0]));
  }
  parts.push(Buffer.from([0x3b]));
  const file = path.join(OUT, "walk_attack.gif");
  fs.writeFileSync(file, Buffer.concat(parts));
  console.log(`${file}: ${W}x${H}, ${frames.length} frames at 10 a second, ${ncol} colours, ${Math.round(fs.statSync(file).size / 1024)} KB`);
}
