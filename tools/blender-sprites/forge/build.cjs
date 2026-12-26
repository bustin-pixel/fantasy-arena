// node build.cjs [1 2 3] [gif] [all]  -> public/mockups/forge.html (self-contained), out/forge<n>.png stills, out/forge<n>.gif, out/forges.png side by side
const fs = require("fs"), path = require("path"), vm = require("vm"), K = require("../chests/sheet.cjs"), { enc, blank } = require("../grubbins/png.cjs"), R0 = path.join(__dirname, "../../..");
const D = path.join(__dirname, "out"), PUB = path.join(R0, "public/mockups"), f = n => path.join(D, n), hx = h => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
const W = 195, NP = 20, IMG = {}, META = {};
// ---- fire and molten metal, painted a pixel at a time over the masks; 20 phases, 10 a second, no seam
const hash = (a, b, s) => { const v = Math.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); };
const noise = (x, y, py, s) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v), m = q => ((q % py) + py) % py, h = (p, q) => hash(p, m(q), s); return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b; };
const FIRE = ["1c0c0c", "3a120c", "7a210c", "bf4a12", "ec861f", "ffbe48", "ffe58e", "fffbe2"].map(hx), LAVA = ["5a160c", "9c2c0c", "d9540f", "f58a1e", "ffc04a", "ffe58e", "fffbe2"].map(hx);
const step = (v, L) => L[Math.max(0, Math.min(L.length - 1, Math.floor(v * L.length)))];
function fire(x, y, b, ph, seed, heat) { // b = [x0, y0, x1, y1] of the mouth
  const w = (b[2] - b[0] + 1) / 2, cx = (b[0] + b[2]) / 2, H = b[3] - b[1] + 1, nx = (x - cx) / w, h = (b[3] - y) / H, n1 = noise(x / 5.2 + seed, (y + ph * 3) / 6, 10, seed), n2 = noise(x / 2.4 + seed, (y + ph * 4) / 4, 20, seed + 3), n3 = noise(x / 9 + seed, (y + ph * 2) / 10, 4, seed + 7);
  return step(heat + .30 - h * 1.02 - nx * nx * .34 + (n1 - .5) * .62 + (n2 - .5) * .30 + (n3 - .5) * .42, FIRE); }
function lava(kind, a, c, ph) { return kind === 2 ? step(.60 + (noise((a + ph * 2.1) / 7, c / 2.2, 1e6, 0) * 0 + noise(c / 2.2, (a + ph * 2.1) / 7, 6, 2) - .5) * .75 + (noise(c / 1.6 + 9, (a + ph * 4.2) / 4.2, 20, 5) - .5) * .35, LAVA)
  : step(.66 + (noise(c / 1.7, (a - ph * 6.3) / 9, 14, 4) - .5) * .70 + (noise(c / 1.1 + 5, (a - ph * 8) / 5, 32, 6) - .5) * .28, LAVA); }
const comps = (m, test) => { const seen = new Uint8Array(m.w * m.h), out = []; for (let i = 0; i < m.w * m.h; i++) { if (seen[i] || !test(i)) continue; const st = [i], px = []; seen[i] = 1; while (st.length) { const q = st.pop(); px.push(q); const x = q % m.w, y = q / m.w | 0; for (const [a, b] of [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]]) { const k = b * m.w + a; if (a >= 0 && b >= 0 && a < m.w && b < m.h && !seen[k] && test(k)) { seen[k] = 1; st.push(k); } } } out.push(px); } return out; };
for (const n of [1, 2, 3]) {
  const base = IMG["base" + n] = K.decode(f(`base${n}.png`)), fl = K.decode(f(`flash${n}.png`)), m = K.decode(f(`mask${n}.png`)), H = base.h;
  const F = IMG["flash" + n] = blank(W, H); for (let i = 0; i < W * H; i++) if (fl.data.readUInt32BE(i * 4) !== base.data.readUInt32BE(i * 4)) fl.data.copy(F.data, i * 4, i * 4, i * 4 + 4);
  for (let y = 1; y < H - 1; y++) for (let x = 0; x < W; x++) { const q = (y * W + x) * 4, u = q - W * 4, d = q + W * 4; if (!m.data[q] && m.data[u] === 3 && m.data[d] === 3) { m.data[q] = 3; m.data[q + 1] = m.data[u + 1] + 1 & 255; m.data[q + 2] = m.data[u + 2]; } } // no seam where the metal goes over the edge
  // fire + lava
  const kind = i => m.data[i * 4]; let x0 = W, y0 = H, x1 = -1, y1 = -1; for (let i = 0; i < W * H; i++) if (kind(i)) { const x = i % W, y = i / W | 0; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  let fx = null;
  if (x1 >= 0) { const w = x1 - x0 + 1, h = y1 - y0 + 1, S = IMG["fx" + n] = blank(w * NP, h); fx = [x0, y0, w, h];
    const set = (i, ph, c) => { const x = i % W - x0 + ph * w, y = (i / W | 0) - y0, p = (y * S.w + x) * 4; S.data[p] = c[0]; S.data[p + 1] = c[1]; S.data[p + 2] = c[2]; S.data[p + 3] = 255; };
    let groups = comps(m, i => kind(i) === 1); if (n === 1) groups = groups.length ? [groups.flat()] : []; if (n === 2) { const L = groups.flat().filter(i => i % W < 98), Q = groups.flat().filter(i => i % W >= 98); groups = [L, Q]; }
    groups.forEach((px, s) => { if (!px.length) return; const b = [Math.min(...px.map(i => i % W)), Math.min(...px.map(i => i / W | 0)), Math.max(...px.map(i => i % W)), Math.max(...px.map(i => i / W | 0))]; if (n === 2) { b[0] = s ? 124 : 20; b[2] = s ? 175 : 71; } for (const i of px) for (let ph = 0; ph < NP; ph++) set(i, ph, fire(i % W, i / W | 0, b, ph, s * 13 + n, n === 2 ? .50 : .74)); });
    for (let i = 0; i < W * H; i++) if (kind(i) > 1) for (let ph = 0; ph < NP; ph++) set(i, ph, lava(kind(i), m.data[i * 4 + 1], m.data[i * 4 + 2], ph)); }
  if (n === 1) { // candles and lantern: four more pictures of their light, only the pixels that change; the two flicker on their own
    const px = (m, i) => m.data.readUInt32BE(i * 4); META.lit = [];
    for (const [k, names] of [["litL", ["00", "01", "02", "03", "04"]], ["litC", ["00", "10", "20", "30", "40"]]]) { const L = names.map(p => K.decode(f(`light1_${p}.png`))); let u = W, v = H, r = -1, d = -1; const ch = (p, i) => px(L[p], i) !== px(L[0], i) && px(L[0], i) === px(base, i); let cnt = [0, 0, 0, 0, 0];
      for (let p = 1; p < 5; p++) for (let i = 0; i < W * H; i++) { const x = i % W, y = i / W | 0; if (ch(p, i)) { cnt[p]++; u = Math.min(u, x); r = Math.max(r, x); v = Math.min(v, y); d = Math.max(d, y); } }
      const w = r - u + 1, h = d - v + 1, S = IMG[k] = blank(w * 5, h); for (let p = 1; p < 5; p++) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y + v) * W + x + u; if (ch(p, i)) L[p].data.copy(S.data, (y * S.w + p * w + x) * 4, i * 4, i * 4 + 4); }
      META.lit.push([k, u, v, w, h]); console.log(k, "columns", u, r, "rows", v, d, "pixels that change", cnt.slice(1).join(" ")); } }
  // his frames: drop the ones that come twice, pack the rest in one row
  const names = fs.readdirSync(D).filter(a => a.startsWith(`_f${n}_`) && a.endsWith(".png")).map(a => a.slice(4, -4)).sort(), fr = names.map(a => K.decode(f(`_f${n}_${a}.png`))), J = names.map(a => JSON.parse(fs.readFileSync(f(`_f${n}_${a}.json`))));
  const fw = fr[0].w, fh = fr[0].h; let a0 = fw, b0 = fh, a1 = 0, b1 = 0; for (const a of fr) for (let y = 0; y < fh; y++) for (let x = 0; x < fw; x++) if (a.data[(y * fw + x) * 4 + 3]) { a0 = Math.min(a0, x); a1 = Math.max(a1, x); b0 = Math.min(b0, y); b1 = Math.max(b1, y); }
  const w = a1 - a0 + 1, h = b1 - b0 + 1, uniq = [], map = {}, door = [], BX = { 1: [22, 22], 2: [0, 22], 3: [2, 14] }[n], key = new Map();
  names.forEach((nm, i) => { const c = blank(w, h); for (let y = 0; y < h; y++) fr[i].data.copy(c.data, y * w * 4, ((y + b0) * fw + a0) * 4, ((y + b0) * fw + a1 + 1) * 4); for (let p = 0; p < w * h * 4; p += 4) if (c.data[p] === 255 && c.data[p + 1] === 0 && c.data[p + 2] === 255) c.data.writeUInt32BE(1, p); const k = c.data.toString("base64"); if (!key.has(k)) { key.set(k, uniq.length); uniq.push(c); const runs = []; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (c.data.readUInt32BE((y * w + x) * 4) === 1) { let q = x; while (q < w && c.data.readUInt32BE((y * w + q) * 4) === 1) c.data.writeUInt32BE(0, (y * w + q++) * 4); runs.push([x, y, q - x]); x = q; } door.push(runs.length ? runs : null); } map[nm] = key.get(k); });
  const S = IMG["sm" + n] = blank(w * uniq.length, h); uniq.forEach((c, i) => { for (let y = 0; y < h; y++) c.data.copy(S.data, (y * S.w + i * w) * 4, y * w * 4, (y + 1) * w * 4); });
  META[n] = { box: [BX[0] + a0, BX[1] + b0, w, h], map, fx, door: door.some(Boolean) ? door : null }; console.log("forge", n, names.length, "frames,", uniq.length, "different,", w + "x" + h);
}
{ // the golem's belly: a square of fire that sits behind the hole in his frames; the hole only ever shows part of it
  const D3 = META[3].door, ext = r => [Math.min(...r.map(a => a[0])), Math.min(...r.map(a => a[1])), Math.max(...r.map(a => a[0] + a[2]))], rs = ext(D3[META[3].map.rest]); META[3].at = D3.map(r => { if (!r) return null; const e = ext(r); return [e[2] - rs[2] + rs[0] - 3, e[1] - 3]; }); const S = IMG.door = blank(40 * NP, 40);
  D3.forEach((r, i) => r && r.forEach(a => { if (a[1] - META[3].at[i][1] >= 40 || a[0] < META[3].at[i][0] || a[0] + a[2] > META[3].at[i][0] + 40) console.log("belly fire too small in frame", i, a, META[3].at[i]); }));
  for (let ph = 0; ph < NP; ph++) for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) { const c = fire(x, y, [0, 0, 39, 39], ph, 5, .92), p = (y * S.w + ph * 40 + x) * 4; S.data[p] = c[0]; S.data[p + 1] = c[1]; S.data[p + 2] = c[2]; S.data[p + 3] = 255; } }
// ---- what is on the racks: a made-up bag, sorted and priced by the game's own code
require(path.join(R0, "node_modules/esbuild")).buildSync({ stdin: { contents: `export * from "@/data/items"; export { planForgeAll } from "@/meta/blacksmith";`, resolveDir: R0, loader: "ts" }, bundle: true, format: "cjs", platform: "node", alias: { "@": path.join(R0, "src") }, outfile: f(`_game${process.pid}.cjs`), logLevel: "error" });
const G = require(f(`_game${process.pid}.cjs`)); fs.unlinkSync(f(`_game${process.pid}.cjs`)); const BAG = [["soldiers_blade", "rare", 1, 3], ["soldiers_blade", "rare", 2, 1], ["bloodletter_axe", "epic", 1, 1, 1], ["stormpiercer", "rare", 3, 2], ["hexblade", "legendary", 1, 1, 1], ["twinfang_daggers", "rare", 2, 1], ["windlash_saber", "epic", 2, 1],
  ["squires_plate", "rare", 1, 2], ["bulwark_shield", "epic", 1, 1, 1], ["wanderers_cloak", "rare", 2, 2, 1], ["golem_core", "epic", 3, 1], ["phasecloak", "legendary", 2, 1, 1],
  ["ember_charm", "epic", 1, 1, 1], ["frostbite_locket", "rare", 1, 1], ["venom_fang", "rare", 3, 1], ["quicksilver_band", "epic", 2, 1, 1], ["chrono_amulet", "legendary", 1, 1], ["lucky_coin", "rare", 1, 4]];
const INV = { weapon: [], armor: [], trinket: [] }, items = {}; for (const [id, q, s, n, e] of BAG) { const k = G.makeItemKey(id, q, s), p = G.parseItemKey(k); if (!p) throw new Error("no such item " + k); items[k] = n; INV[p.line.slot].push({ id, q, s, n, e: !!e, k }); }
const LO = Object.keys(G.ITEM_LINES), QO = ["rare", "epic", "legendary"]; for (const s in INV) INV[s].sort((a, b) => LO.indexOf(a.id) - LO.indexOf(b.id) || QO.indexOf(a.q) - QO.indexOf(b.q) || a.s - b.s);
const plan = G.planForgeAll({ items, loadouts: {}, gold: 12480, soulShards: 86 }), FA = { n: plan.steps.length, gold: plan.totalGold.toLocaleString("en-US") }; console.log("Forge All would do", FA.n, "merges for", FA.gold);
const ids = [...fs.readFileSync(path.join(__dirname, "../grubbins/items.py"), "utf8").match(/ITEMS = dict\(([\s\S]*?)\)\n\nFIT/)[1].matchAll(/(\w+)=/g)].map(m => m[1]), ITEM_AT = Object.fromEntries(ids.map((n, i) => [n, i]));
IMG.items = K.decode(path.join(__dirname, "../grubbins/out/items.png")); { // a hot rim for the piece he has just made: two rings, the outer one dimmer
  const q = ITEM_AT.soldiers_blade * 40, I = IMG.items, S = IMG.glow = blank(80, 40), on = (x, y) => x >= 0 && y >= 0 && x < 40 && y < 40 && I.data[(y * I.w + q + x) * 4 + 3] > 0;
  for (let y = 0; y < 40; y++) for (let x = 0; x < 40; x++) { let d = 9; if (!on(x, y)) for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (on(x + i, y + j)) d = Math.min(d, Math.max(Math.abs(i), Math.abs(j)) + (Math.abs(i) + Math.abs(j) > 2 ? 1 : 0)); for (const f of [0, 1]) if (d <= f + 1) { const c = hx(d === 1 ? "ffe58e" : "f58a1e"), p = (y * 80 + f * 40 + x) * 4; S.data[p] = c[0]; S.data[p + 1] = c[1]; S.data[p + 2] = c[2]; S.data[p + 3] = 255; } } }
{ const S = IMG.small = blank(40 * ids.length, 40); ids.forEach((n, i) => { const m = K.decode(f(`_sm_${n}.png`)); for (let y = 0; y < 40; y++) m.data.copy(S.data, (y * S.w + i * 40) * 4, y * 160, (y + 1) * 160); }); }
const src = fs.readFileSync(path.join(PUB, "ui-remake/black-keep.html"), "utf8").split("\n"), from = src.findIndex(l => l.startsWith("// 1. palette")), to = src.findIndex(l => l.startsWith("// 5. sprites"));
const kit = src.slice(from - 1, to - 1).join("\n"), data = `const META=${JSON.stringify(META)},INV=${JSON.stringify(INV)},FA=${JSON.stringify(FA)},ITEM_AT=${JSON.stringify(ITEM_AT)};`, ui = fs.readFileSync(path.join(__dirname, "ui.js"), "utf8");
// ---- the page
const uri = Object.entries(IMG).map(([k, m]) => `${k}:'data:image/png;base64,${enc(m).toString("base64")}'`).join(",\n");
fs.writeFileSync(path.join(PUB, "forge.html"), `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>The Forge: three mockups</title>
<style>html,body{margin:0;background:#0f0d13;color:#c6bca1;font:14px/1.4 Consolas,Menlo,monospace}main{display:flex;flex-wrap:wrap;gap:24px;justify-content:center;padding:16px 0 40px}figure{margin:0}figcaption{margin:0 0 8px;font-size:16px;color:#e6c868}
canvas{display:block;width:390px;height:844px;image-rendering:pixelated}@media(max-width:820px){main{padding:0;gap:0}figcaption{padding:10px;margin:0}}</style></head><body><main id="m"></main><script>
${kit}
${data}
const SRC={${uri}},IMG={};
${ui}
Promise.all(Object.entries(SRC).map(([k,s])=>new Promise((ok,no)=>{const i=new Image();i.onload=()=>{IMG[k]=i;ok()};i.onerror=no;i.src=s}))).then(()=>{
  const only=+new URLSearchParams(location.search).get('only'),L=SHOPS.filter(s=>!only||s[0]===only).map(([n,name,fn])=>{const fig=document.createElement('figure'),cap=document.createElement('figcaption'),c=document.createElement('canvas');c.width=195;c.height=422;cap.textContent=n+'  '+name;if(!only)fig.append(cap);fig.append(c);m.append(fig);return[c.getContext('2d'),fn]});
  let last=-1;const loop=ms=>{const f=Math.floor(ms/50);if(f!==last){last=f;for(const[x,fn]of L){g=x;fn(f/20+.001)}}requestAnimationFrame(loop)};requestAnimationFrame(loop)});
</script></body></html>
`);
console.log("page", Math.round(fs.statSync(path.join(PUB, "forge.html")).size / 1024), "KB");
// ---- the same drawing code in Node, for stills and GIFs
class Ctx { constructor() { this.c = K.canvas(195, 422, "000000"); this.cl = [0, 0, 195, 422]; this.st = []; } save() { this.st.push(this.cl); } restore() { this.cl = this.st.pop(); } beginPath() {} rect(x, y, w, h) { this.r = [x, y, x + w, y + h]; } clip() { const a = this.cl, b = this.r; this.cl = [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])]; }
  set fillStyle(v) { this.rgb = parseInt(v.slice(1), 16); }
  fillRect(x, y, w, h) { const [a, b, c, d] = this.cl; for (let j = Math.max(y, b); j < Math.min(y + h, d); j++) for (let i = Math.max(x, a); i < Math.min(x + w, c); i++) this.c.px.writeUIntBE(this.rgb, (j * 195 + i) * 3, 3); }
  drawImage(m, sx, sy, sw, sh, dx, dy) { const [a, b, c, d] = this.cl; for (let j = 0; j < sh; j++) { const Y = dy + j; if (Y < b || Y >= d) continue; for (let i = 0; i < sw; i++) { const X = dx + i; if (X < a || X >= c) continue; const p = ((sy + j) * m.w + sx + i) * 4; if (m.data[p + 3]) m.data.copy(this.c.px, (Y * 195 + X) * 3, p, p + 3); } } } }
for (const m of Object.values(IMG)) { m.width = m.w; m.height = m.h; }
function gif(file, frames) { // frames: {c, dl}; only what changed is written; the rarest colours join their nearest kin past 255
  const cnt = new Map(); for (const { c } of frames) for (let i = 0; i < c.w * c.h; i += 3) { const k = c.px.readUIntBE(i * 3, 3); cnt.set(k, (cnt.get(k) || 0) + 1); }
  const order = [...cnt].sort((a, b) => b[1] - a[1]).map(a => a[0]), keep = order.slice(0, 255), near = k => { let b = 0, bd = 1e9; keep.forEach((q, i) => { const d = ((q >> 16) - (k >> 16)) ** 2 * 2 + ((q >> 8 & 255) - (k >> 8 & 255)) ** 2 * 3 + ((q & 255) - (k & 255)) ** 2; if (d < bd) { bd = d; b = i; } }); return b; }, pal = new Map(keep.map((k, i) => [k, i]));
  const ix = frames.map(({ c }) => { const o = Buffer.alloc(c.w * c.h); for (let i = 0; i < o.length; i++) { const k = c.px.readUIntBE(i * 3, 3); let v = pal.get(k); if (v === undefined) pal.set(k, v = near(k)); o[i] = v; } return o; });
  for (let i = ix.length - 1; i > 0; i--) for (let q = 0; q < ix[i].length; q++) if (ix[i][q] === ix[i - 1][q]) ix[i][q] = 255;
  const lzw = px => { const out = []; let cur = 0, nb = 0, size = 9, next = 258, dict = new Map(); const put = v => { cur |= v << nb; nb += size; while (nb >= 8) { out.push(cur & 255); cur >>>= 8; nb -= 8; } }; put(256); let p = px[0];
    for (let i = 1; i < px.length; i++) { const k = p * 256 + px[i]; const e = dict.get(k); if (e !== undefined) { p = e; continue; } put(p); if (next < 4096) { dict.set(k, next++); if (next - 1 === 1 << size && size < 12) size++; } else { put(256); dict = new Map(); next = 258; size = 9; } p = px[i]; } put(p); put(257); if (nb) out.push(cur & 255); return Buffer.from(out); };
  const { w, h } = frames[0].c, u16 = v => [v & 255, v >> 8], ct = Buffer.alloc(768); keep.forEach((k, i) => ct.writeUIntBE(k, i * 3, 3));
  const parts = [Buffer.from("GIF89a"), Buffer.from([...u16(w), ...u16(h), 0xf7, 0, 0]), ct, Buffer.from([0x21, 0xff, 11, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0])];
  frames.forEach(({ dl }, i) => { parts.push(Buffer.from([0x21, 0xf9, 4, i ? 5 : 4, ...u16(dl), 255, 0, 0x2c, 0, 0, 0, 0, ...u16(w), ...u16(h), 0, 8])); const d = lzw(ix[i]); for (let p = 0; p < d.length; p += 255) { const s = d.subarray(p, p + 255); parts.push(Buffer.from([s.length]), s); } parts.push(Buffer.from([0])); });
  parts.push(Buffer.from([0x3b])); fs.writeFileSync(file, Buffer.concat(parts)); console.log(path.basename(file), w + "x" + h, frames.length, "frames", cnt.size, "colours", Math.round(fs.statSync(file).size / 1024) + " KB"); }
const box = vm.createContext({ IMG, console, Math }); vm.runInContext(kit + "\n" + data + "\n" + ui + "\n;globalThis.draw=(c,n,t)=>{g=c;SHOPS[n-1][2](t)}", box);
const shot = (n, t) => { const c = new Ctx(); box.draw(c, n, t); return c.c; };
const big = (c, S, X = 0, Y = 0, w = c.w, h = c.h) => { const o = K.canvas(w * S, h * S, "000000"); for (let y = 0; y < o.h; y++) for (let x = 0; x < o.w; x++) { const p = (((y / S | 0) + Y) * c.w + (x / S | 0) + X) * 3; c.px.copy(o.px, (y * o.w + x) * 3, p, p + 3); } return o; };
module.exports = { shot, big, gif, K, IMG, META };
if (require.main === module) {
  const A = process.argv.slice(2), ns = A.filter(a => /^[123]$/.test(a)).map(Number);
  if (A.includes("all")) { vm.runInContext("globalThis.cap=(c,i)=>{g=c;R(0,0,195,30,'K');TT(SHOPS[i][0]+'',6,9,{});T(SHOPS[i][1],24,13,'H',{b:true})}", box);
    const o = K.canvas(195 * 3 + 20, 452, "08080c"); [1, 2, 3].forEach((n, i) => { const h = new Ctx(); box.cap(h, i); const x = i * 205, cp = (c, rows, y0) => { for (let y = 0; y < rows; y++) c.px.copy(o.px, ((y + y0) * o.w + x) * 3, y * 195 * 3, (y + 1) * 195 * 3); }; cp(h.c, 30, 0); cp(shot(n, 2.5), 422, 30); }); K.png(f("forges.png"), big(o, 3)); }
  for (const n of ns) { K.png(f(`forge${n}.png`), big(shot(n, 2.5), 4));
    if (A.includes("gif")) { const fps = 20, frames = []; for (let i = 0; i < 8 * fps; i++) { const c = shot(n, i / fps + 0.001), prev = frames[frames.length - 1]; if (prev && prev.c0.px.equals(c.px)) prev.dl += 100 / fps; else frames.push({ c0: c, c: big(c, 2), dl: 100 / fps }); } gif(f(`forge${n}.gif`), frames); } } }
