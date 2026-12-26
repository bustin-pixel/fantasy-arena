// node build.cjs [gif]  -> public/mockups/grubbins-shop.html (self-contained), out/shop<n>.png stills, out/shop<n>.gif
const fs = require("fs"), path = require("path"), vm = require("vm"), zlib = require("zlib"); const K = require("../chests/sheet.cjs");
const D = path.join(__dirname, "out"), PUB = path.join(__dirname, "../../../public/mockups"), f = n => path.join(D, n);
const crcT = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0 >>> 0; for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };
const chunk = (t, d) => { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length); b.write(t, 4, "ascii"); d.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, 8 + d.length)), 8 + d.length); return b; };
function enc(m) { const raw = Buffer.alloc((m.w * 4 + 1) * m.h); for (let y = 0; y < m.h; y++) m.data.copy(raw, y * (m.w * 4 + 1) + 1, y * m.w * 4, (y + 1) * m.w * 4); const i = Buffer.alloc(13); i.writeUInt32BE(m.w); i.writeUInt32BE(m.h, 4); i[8] = 8; i[9] = 6;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", i), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]); }
const blank = (w, h) => ({ w, h, data: Buffer.alloc(w * h * 4) });
const put = (dst, src, dx, dy) => { for (let y = 0; y < src.h; y++) src.data.copy(dst.data, ((dy + y) * dst.w + dx) * 4, y * src.w * 4, (y + 1) * src.w * 4); };
const BOX = { 1: [40, 48, 156, 142], 2: [40, 58, 156, 158], 3: [40, 28, 156, 190] }, IMG = { goods: K.decode(f("goods.png")) };
for (const n of [1, 2, 3]) {
  const bg = IMG["room" + n] = K.decode(f(`room${n}.png`)), [x0, y0, x1, y1] = BOX[n], w = x1 - x0, h = y1 - y0;
  // his frames, kept only where they differ from the room
  const g = IMG["gob" + n] = blank(w * 8, h); for (let i = 0; i < 8; i++) { const a = K.decode(f(`_r${n}f${i}.png`)); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (n === 1 && x + x0 > 137) break; /* past his ear tip nothing may flicker */ const p = (y * w + x) * 4, b = ((y + y0) * bg.w + x + x0) * 4; if (a.data.readUInt32BE(p) !== bg.data.readUInt32BE(b)) a.data.copy(g.data, (y * w * 8 + i * w + x) * 4, p, p + 4); } }
  const l = IMG["fl" + n] = blank(bg.w, bg.h * 3); for (let k = 0; k < 3; k++) { const a = K.decode(f(`_l${n}p${k + 1}.png`)); for (let i = 0; i < bg.w * bg.h; i++) if (a.data.readUInt32BE(i * 4) !== bg.data.readUInt32BE(i * 4)) a.data.copy(l.data, (k * bg.w * bg.h + i) * 4, i * 4, i * 4 + 4); }
}
{ // the coin flip: 36 frames, 20 a second, again only what differs from the room
  const bg = IMG.room1, w = 116, h = 94, N = 36, g = IMG.flip = blank(w * N, h); for (let i = 0; i < N; i++) { const a = K.decode(f(`_flip${String(i).padStart(2, "0")}.png`)); for (let y = 0; y < h; y++) for (let x = 0; x <= 97; x++) { const p = (y * w + x) * 4, b = ((y + 48) * bg.w + x + 40) * 4; if (a.data.readUInt32BE(p) !== bg.data.readUInt32BE(b)) a.data.copy(g.data, (y * w * N + i * w + x) * 4, p, p + 4); } }
}
const src = fs.readFileSync(path.join(PUB, "ui-remake/black-keep.html"), "utf8").split("\n"), from = src.findIndex(l => l.startsWith("// 1. palette")), to = src.findIndex(l => l.startsWith("// 5. sprites"));
const kit = src.slice(from - 1, to - 1).join("\n"), ui = fs.readFileSync(path.join(__dirname, "ui.js"), "utf8");
// ---- the page
const uri = Object.entries(IMG).map(([k, m]) => `${k}:'data:image/png;base64,${enc(m).toString("base64")}'`).join(",\n");
fs.writeFileSync(path.join(PUB, "grubbins-shop.html"), `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Grubbins' shop: three mockups</title>
<style>html,body{margin:0;background:#0f0d13;color:#c6bca1;font:14px/1.4 Consolas,Menlo,monospace}main{display:flex;flex-wrap:wrap;gap:24px;justify-content:center;padding:16px 0 40px}figure{margin:0}figcaption{margin:0 0 8px;font-size:16px;color:#e6c868}
canvas{display:block;width:390px;height:844px;image-rendering:pixelated}nav{display:none;position:sticky;top:0;z-index:1}@media(max-width:820px){main{padding:0;gap:0}figcaption{padding:10px;margin:0}}</style></head><body><main id="m"></main><script>
${kit}
const SRC={${uri}},IMG={};
${ui}
Promise.all(Object.entries(SRC).map(([k,s])=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>{IMG[k]=i;ok()};i.onerror=no;i.src=s}))).then(()=>{
  const only=+new URLSearchParams(location.search).get('only'),L=SHOPS.filter(s=>!only||s[0]===only).map(([n,name,fn])=>{const fig=document.createElement('figure'),cap=document.createElement('figcaption'),c=document.createElement('canvas');c.width=195;c.height=422;cap.textContent=n+'  '+name;if(!only)fig.append(cap);fig.append(c);m.append(fig);return[c.getContext('2d'),fn]});
  let last=-1;const loop=ms=>{const f=Math.floor(ms/50);if(f!==last){last=f;for(const[x,fn]of L){g=x;fn(f/20+.001)}}requestAnimationFrame(loop)};requestAnimationFrame(loop)});
</script></body></html>
`);
console.log("page", Math.round(fs.statSync(path.join(PUB, "grubbins-shop.html")).size / 1024), "KB");
// ---- the same drawing code in Node, for stills and GIFs
class Ctx { constructor() { this.c = K.canvas(195, 422, "000000"); this.cl = [0, 0, 195, 422]; this.st = []; } save() { this.st.push(this.cl); } restore() { this.cl = this.st.pop(); } beginPath() {} rect(x, y, w, h) { this.r = [x, y, x + w, y + h]; } clip() { const a = this.cl, b = this.r; this.cl = [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])]; }
  set fillStyle(v) { this.rgb = parseInt(v.slice(1), 16); }
  fillRect(x, y, w, h) { const [a, b, c, d] = this.cl; for (let j = Math.max(y, b); j < Math.min(y + h, d); j++) for (let i = Math.max(x, a); i < Math.min(x + w, c); i++) this.c.px.writeUIntBE(this.rgb, (j * 195 + i) * 3, 3); }
  drawImage(m, sx, sy, sw, sh, dx, dy) { const [a, b, c, d] = this.cl; for (let j = 0; j < sh; j++) { const Y = dy + j; if (Y < b || Y >= d) continue; for (let i = 0; i < sw; i++) { const X = dx + i; if (X < a || X >= c) continue; const p = ((sy + j) * m.w + sx + i) * 4; if (m.data[p + 3]) m.data.copy(this.c.px, (Y * 195 + X) * 3, p, p + 3); } } } }
for (const m of Object.values(IMG)) { m.width = m.w; m.height = m.h; }
function gifDelta(file, frames) {
  const pal = new Map(), ix = frames.map(({ c }) => { const o = Buffer.alloc(c.w * c.h); for (let i = 0; i < o.length; i++) { const k = c.px.readUIntBE(i * 3, 3); if (!pal.has(k)) pal.set(k, pal.size); o[i] = pal.get(k); } return o; });
  for (let i = ix.length - 1; i > 0; i--) for (let q = 0; q < ix[i].length; q++) if (ix[i][q] === ix[i - 1][q]) ix[i][q] = 255;
  if (pal.size > 255) throw new Error("too many colours " + pal.size);
  const lzw = px => { const out = []; let cur = 0, nb = 0, size = 9, next = 258, dict = new Map(); const put = v => { cur |= v << nb; nb += size; while (nb >= 8) { out.push(cur & 255); cur >>>= 8; nb -= 8; } }; put(256); let p = px[0];
    for (let i = 1; i < px.length; i++) { const k = p * 256 + px[i]; const e = dict.get(k); if (e !== undefined) { p = e; continue; } put(p); if (next < 4096) { dict.set(k, next++); if (next - 1 === 1 << size && size < 12) size++; } else { put(256); dict = new Map(); next = 258; size = 9; } p = px[i]; } put(p); put(257); if (nb) out.push(cur & 255); return Buffer.from(out); };
  const { w, h } = frames[0].c, u16 = v => [v & 255, v >> 8], ct = Buffer.alloc(768); [...pal.keys()].forEach((k, i) => ct.writeUIntBE(k, i * 3, 3));
  const parts = [Buffer.from("GIF89a"), Buffer.from([...u16(w), ...u16(h), 0xf7, 0, 0]), ct, Buffer.from([0x21, 0xff, 11, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0])];
  frames.forEach(({ dl }, i) => { parts.push(Buffer.from([0x21, 0xf9, 4, i ? 5 : 4, ...u16(dl), 255, 0, 0x2c, 0, 0, 0, 0, ...u16(w), ...u16(h), 0, 8])); const d = lzw(ix[i]); for (let p = 0; p < d.length; p += 255) { const s = d.subarray(p, p + 255); parts.push(Buffer.from([s.length]), s); } parts.push(Buffer.from([0])); });
  parts.push(Buffer.from([0x3b])); fs.writeFileSync(file, Buffer.concat(parts)); console.log(path.basename(file), w + "x" + h, frames.length, "frames", pal.size, "colours", Math.round(fs.statSync(file).size / 1024) + " KB"); }
const box = vm.createContext({ IMG, console, Math }); vm.runInContext(kit + "\n" + ui + "\n;globalThis.draw=(c,n,t)=>{g=c;SHOPS[n-1][2](t)}", box);
const shot = (n, t) => { const c = new Ctx(); box.draw(c, n, t); return c.c; };
const big = (c, S) => { const o = K.canvas(c.w * S, c.h * S, "000000"); for (let y = 0; y < o.h; y++) for (let x = 0; x < o.w; x++) { const p = ((y / S | 0) * c.w + (x / S | 0)) * 3; c.px.copy(o.px, (y * o.w + x) * 3, p, p + 3); } return o; };
if (process.argv.includes("all")) { // the three side by side, numbered
  vm.runInContext("globalThis.cap=(c,i)=>{g=c;R(0,0,195,30,'K');TT(SHOPS[i][0]+'',6,9,{});T(SHOPS[i][1],24,13,'H',{b:true})}", box);
  const o = K.canvas(195 * 3 + 20, 452, "08080c"); [1, 2, 3].forEach((n, i) => { const h = new Ctx(); box.cap(h, i); const x = i * 205, cp = (c, rows, y0) => { for (let y = 0; y < rows; y++) c.px.copy(o.px, ((y + y0) * o.w + x) * 3, y * 195 * 3, (y + 1) * 195 * 3); }; cp(h.c, 30, 0); cp(shot(n, 3.0), 422, 30); });
  K.png(f("shops.png"), big(o, 3)); return; }
module.exports = { shot, big };
const A = process.argv.slice(2), ns = A.filter(a => /^[123]$/.test(a)).map(Number);
for (const n of ns.length ? ns : [1, 2, 3]) {
  K.png(f(`shop${n}.png`), big(shot(n, 0.1), 4));
  if (A.includes("gif")) { const fps = 20, frames = []; for (let i = 0; i < 8 * fps; i++) { const c = shot(n, i / fps + 0.001), prev = frames[frames.length - 1]; if (prev && prev.c0.px.equals(c.px)) prev.dl += 100 / fps; else frames.push({ c0: c, c: big(c, 3), dl: 100 / fps }); } gifDelta(f(`shop${n}.gif`), frames); }
}
// node build.cjs close  -> out/flip.gif: just him and the coin, big, over and over
if (process.argv.includes("close")) { const frames = [], S = 8, X = 40, Y = 44, W = 76, H = 96; for (let i = 0; i < 48; i++) { const a = shot(1, i < 8 || i > 43 ? 3.9 : 6.2 + (i - 8) / 20 + 0.001), c = K.canvas(W * S, H * S, "000000"); for (let y = 0; y < H * S; y++) for (let x = 0; x < W * S; x++) { const p = (((y / S | 0) + Y) * 195 + (x / S | 0) + X) * 3; a.px.copy(c.px, (y * W * S + x) * 3, p, p + 3); } frames.push({ c, dl: 5 }); } gifDelta(f("flip.gif"), frames); }
