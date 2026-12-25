// Review sheets for the Engineer's walking shot (walk_attack), built from the strips in a folder (no dependencies but
// %TEMP%/png.cjs). After ../archers/walk_attack_review.cjs.
//
//   node tools/blender-sprites/engineer/walk_attack_review.cjs [folder = out/engineer] [--legs]
//
//   <folder>/walk_attack_compare.png   for s, se, e, n, w: the attack strip directly above the walk_attack strip, 3x, on #3a3a40
//   <folder>/walk_attack.gif           the clip looping, all eight directions, the attack beside it, 3x
//   --legs: also <folder>/_views/walk_attack_legs.png: walk / attack / walk_attack from the belt down, 6x, all eight directions
const fs = require("fs"), path = require("path"), zlib = require("zlib");
const P = require(process.env.TEMP + "/png.cjs");
const args = process.argv.slice(2), UNIT = "engineer";
const OUT = path.resolve(args.find((a) => !a.startsWith("--")) || path.join(__dirname, "out", UNIT));
const BG = [0x3a, 0x3a, 0x40], BG2 = [0x44, 0x44, 0x4b];
const strip = (d, a) => P.decode(path.join(OUT, `${UNIT}_${d}_${a}.png`));

const GLYPH = {
  a: "010101111101101", c: "011100100100011", e: "111100110100111", k: "101101110101101", l: "100100100100111",
  n: "110101101101101", s: "011100010001110", t: "111010010010010", w: "101101111111101", _: "000000000000111",
  i: "111010010010111", r: "110101110101101", h: "101101111101101", u: "101101101101111", g: "011100101101011",
  m: "101111111101101", y: "101101010010010", d: "110101101101110", o: "010101101101010", f: "111100110100100", " ": "000000000000000",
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
// rows of strips, one block a direction
function sheet(file, dirs, clips, K, Y0, Y1) {
  const GUT = 150, RH = (Y1 - Y0) * K, GAP = 14;
  const cv = canvas(GUT + 640 * K, 22 + dirs.length * (clips.length * RH + GAP));
  text(cv, "the shot", GUT + 3 * 80 * K + 6, 6, 2, [0xb1, 0x8e, 0x00]);
  dirs.forEach((d, r) => clips.forEach((a, c) => {
    const y = 22 + r * (clips.length * RH + GAP) + c * RH, im = strip(d, a);
    for (let f = 0; f < 8; f++) {
      if (f % 2) fill(cv, GUT + f * 80 * K, y, 80 * K, RH, BG2);
      if (73 >= Y0 && 73 < Y1) for (let x = 0; x < 80 * K; x += 2 * K) fill(cv, GUT + f * 80 * K + x, y + (73 - Y0) * K, K, 1, [90, 90, 100]);   // the ground row (72) ends here
      if (f === 3) fill(cv, GUT + f * 80 * K, y, 80 * K, 2, [0xb1, 0x8e, 0x00]);
    }
    blit(cv, im, 0, Y0, 640, Y1 - Y0, GUT, y, K);
    text(cv, a, 8, y + RH / 2 - 6, 3, a === "walk_attack" ? [0xe8, 0xbf, 0x4c] : [0xa8, 0x9e, 0x7f]);
    if (c === 0) text(cv, d, 8, y + 10, 4, [0xde, 0xd4, 0xb4]);
  }));
  writePng(file, cv);
}
sheet(path.join(OUT, "walk_attack_compare.png"), ["s", "se", "e", "n", "w"], ["attack", "walk_attack"], 3, 14, 78);
if (args.includes("--legs")) {
  fs.mkdirSync(path.join(OUT, "_views"), { recursive: true });
  sheet(path.join(OUT, "_views", "walk_attack_legs_a.png"), ["s", "se", "e", "ne"], ["walk", "attack", "walk_attack"], 3, 50, 76);
  sheet(path.join(OUT, "_views", "walk_attack_legs_b.png"), ["n", "nw", "w", "sw"], ["walk", "attack", "walk_attack"], 3, 50, 76);
}

// ---- the clip looping: a row a direction; the attack, then the walking shot --------
{
  const K = 3, CELL = 80 * K, dirs = ["s", "se", "e", "ne", "n", "nw", "w", "sw"], clips = ["attack", "walk_attack"], HEAD = 26, GUT = 44;
  const ROWS = 4, W = 2 * (GUT + clips.length * CELL), H = HEAD + ROWS * CELL;
  const frames = [];
  for (let f = 0; f < 8; f++) {
    const cv = canvas(W, H);
    dirs.forEach((d, i) => {
      const x0 = Math.floor(i / ROWS) * (GUT + clips.length * CELL), r = i % ROWS;
      clips.forEach((a, c) => {
        if ((r + c) % 2) fill(cv, x0 + GUT + c * CELL, HEAD + r * CELL, CELL, CELL, BG2);
        blit(cv, strip(d, a), f * 80, 0, 80, 80, x0 + GUT + c * CELL, HEAD + r * CELL, K);
        if (r === 0) text(cv, a, x0 + GUT + c * CELL + 8, 8, 2, [0xde, 0xd4, 0xb4]);
      });
      text(cv, d, x0 + 8, HEAD + r * CELL + CELL / 2 - 8, 3, [0xa8, 0x9e, 0x7f]);
    });
    frames.push(cv.data);
  }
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
