// RGBA PNG writing, shared by the packers
const zlib = require("zlib"); const crcT = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0 >>> 0; for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };
const chunk = (t, d) => { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length); b.write(t, 4, "ascii"); d.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, 8 + d.length)), 8 + d.length); return b; };
exports.enc = m => { const raw = Buffer.alloc((m.w * 4 + 1) * m.h); for (let y = 0; y < m.h; y++) m.data.copy(raw, y * (m.w * 4 + 1) + 1, y * m.w * 4, (y + 1) * m.w * 4); const i = Buffer.alloc(13); i.writeUInt32BE(m.w); i.writeUInt32BE(m.h, 4); i[8] = 8; i[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", i), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]); };
exports.blank = (w, h) => ({ w, h, data: Buffer.alloc(w * h * 4) });
exports.put = (dst, src, dx, dy) => { for (let y = 0; y < src.h; y++) src.data.copy(dst.data, ((dy + y) * dst.w + dx) * 4, y * src.w * 4, (y + 1) * src.w * 4); };
