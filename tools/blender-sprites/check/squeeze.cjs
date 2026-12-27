// Store pictures with their few colours in a list instead of four bytes a pixel: about half the size, the same pixels
// (each is read back and compared before it is written). install.cjs and install_moves.cjs do it by themselves; for
// anything else that goes into public/:   node squeeze.cjs a.png b.png ...
const fs = require("fs"), zlib = require("zlib");
const crc = (b) => { let c = ~0; for (const v of b) { c ^= v; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); } return ~c >>> 0; };
const part = (t, d) => { const h = Buffer.alloc(8), e = Buffer.alloc(4); h.writeUInt32BE(d.length); h.write(t, 4); e.writeUInt32BE(crc(Buffer.concat([h.subarray(4), d]))); return Buffer.concat([h, d, e]); };
function read(b) {
  const w = b.readUInt32BE(16), h = b.readUInt32BE(20), type = b[25], idat = []; let pal, tr;
  if (b[24] !== 8 || b[28] || (type !== 6 && type !== 3)) return null;
  for (let i = 8; i < b.length;) { const n = b.readUInt32BE(i), t = b.toString("latin1", i + 4, i + 8), d = b.subarray(i + 8, i + 8 + n); if (t === "IDAT") idat.push(d); if (t === "PLTE") pal = d; if (t === "tRNS") tr = d; i += 12 + n; }
  const bpp = type === 6 ? 4 : 1, s = w * bpp, raw = zlib.inflateSync(Buffer.concat(idat)), o = Buffer.alloc(s * h);
  for (let y = 0; y < h; y++) for (let x = 0, f = raw[y * (s + 1)]; x < s; x++) {
    const a = x >= bpp ? o[y * s + x - bpp] : 0, u = y ? o[(y - 1) * s + x] : 0, c = x >= bpp && y ? o[(y - 1) * s + x - bpp] : 0;
    const p = a + u - c, pa = Math.abs(p - a), pb = Math.abs(p - u), pc = Math.abs(p - c);
    o[y * s + x] = raw[y * (s + 1) + 1 + x] + [0, a, u, (a + u) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? u : c][f];
  }
  if (type === 6) { for (let i = 0; i < o.length; i += 4) if (!o[i + 3]) o.fill(0, i, i + 4); return { w, h, px: o }; }
  const px = Buffer.alloc(w * h * 4);
  o.forEach((v, i) => { const al = tr && v < tr.length ? tr[v] : 255; if (al) { pal.copy(px, i * 4, v * 3, v * 3 + 3); px[i * 4 + 3] = al; } });
  return { w, h, px };
}
/** The same picture, stored small; as it was where that would not save anything worth the change. */
function squeezed(b, name = "a picture") {
  const a = read(b);
  if (!a) return b;
  const ids = new Map([[0, 0]]), raw = Buffer.alloc((a.w + 1) * a.h);
  for (let y = 0; y < a.h; y++) for (let x = 0; x < a.w; x++) { const v = a.px.readUInt32BE((y * a.w + x) * 4); if (!ids.has(v)) ids.set(v, ids.size); raw[y * (a.w + 1) + 1 + x] = ids.get(v); }
  if (ids.size > 256) return b;
  const pal = Buffer.alloc(ids.size * 3), tr = Buffer.alloc(ids.size), ih = Buffer.from(b.subarray(16, 29)); ih[9] = 3;
  for (const [v, i] of ids) { pal[i * 3] = v >>> 24; pal[i * 3 + 1] = v >>> 16; pal[i * 3 + 2] = v >>> 8; tr[i] = v; }
  const out = Buffer.concat([b.subarray(0, 8), part("IHDR", ih), part("PLTE", pal), part("tRNS", tr), part("IDAT", zlib.deflateSync(raw, { level: 9, memLevel: 9 })), part("IEND", Buffer.alloc(0))]);
  if (!read(out).px.equals(a.px)) throw new Error("not the same: " + name);
  return out.length < b.length * 0.98 ? out : b;
}
/** Copies a picture to where the game has it, stored small. */
const put = (from, to) => fs.writeFileSync(to, squeezed(fs.readFileSync(from), from));
module.exports = { read, squeezed, put };
if (require.main === module) {
  let was = 0, is = 0, n = 0;
  for (const f of process.argv.slice(2)) {
    const b = fs.readFileSync(f), out = squeezed(b, f);
    was += b.length; is += out.length;
    if (out !== b) { n++; fs.writeFileSync(f, out); }
  }
  console.log(`${process.argv.length - 2} pictures, ${n} stored anew: ${(was / 1e6).toFixed(2)} MB -> ${(is / 1e6).toFixed(2)} MB`);
}
