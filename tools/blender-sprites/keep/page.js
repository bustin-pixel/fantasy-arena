// The Black Keep screens as pictures: Blender's scenes (out/) with the interface over them. Served at /mockups/keep.html by the dev server. MOCKUP ONLY.
import { glyph, textWidth } from "/src/components/pixel/font.ts";
import * as kit from "/src/components/pixel/kit.ts";
const face = o => o.face || (o.b ? "bold" : "body");
// the game's own lettering and item boxes in place of the old mockup's
window.tw = (s, b) => textWidth(String(s), typeof b === "string" ? b : b ? "bold" : "body");
window.T = (s, x, y, c, o = {}) => kit.text(g, String(s), x | 0, y | 0, c, { face: face(o), align: { c: "center", r: "right" }[o.al], shadow: o.sh, outline: o.ol });
window.frame = (x, y, w, h, r) => kit.rarityFrame(g, x, y, w, h, r);
const W = 195, H = 422, NPH = 4, IM = {}, MASK = {}, AT = {}, note = [];
const load = src => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = src + "?" + Date.now(); });
const DIR = "/tools/blender-sprites/keep/out/";
const PNG = {}, DESK = (await Promise.all(Array.from({ length: 24 }, (_, i) => load(DIR + (i ? "desk_" + i : "desk") + ".png")))).map((m, i, a) => m || a[0]), VAULT = (await Promise.all([0, 1, 2, 3].map(p => load(DIR + "vault" + (p ? "_" + p : "") + ".png")))).map((m, i, a) => m || a[0]); for (const n of ["desk", "vault"]) AT[n] = await (await fetch(DIR + n + ".json?" + Date.now())).json();
for (const n of ["home", "hall", "case", "covers", "scribe"]) {
  IM[n] = (await Promise.all(Array.from({ length: NPH }, (_, p) => load(DIR + n + (p ? "_" + p : "") + ".png")))).filter(Boolean);
  const m = await load(DIR + n + "_mask.png"), c = new OffscreenCanvas(m.width, m.height), x = c.getContext("2d"); x.drawImage(m, 0, 0); MASK[n] = x.getImageData(0, 0, m.width, m.height).data;
  if (!["home", "hall"].includes(n)) AT[n] = await (await fetch(DIR + n + ".json?" + Date.now())).json();
}
const SEQ = [0, 1, 2, 3, 1, 0, 3, 2], scene = n => g.drawImage(IM[n][SEQ[Math.floor(TIME * 7 + .01) % 8] % IM[n].length], 0, 0);
// chains and locks go back on top of whatever was lettered under them
const TMP = new OffscreenCanvas(W, 392), locksOver = n => { const x = TMP.getContext("2d", { willReadFrequently: true }); x.clearRect(0, 0, W, 392); x.drawImage(IM[n][0], 0, 0); const d = x.getImageData(0, 0, W, 392), m = MASK[n]; for (let i = 0; i < W * 392; i++) if (!m[i * 4 + 2]) d.data[i * 4 + 3] = 0; x.putImageData(d, 0, 0); g.drawImage(TMP, 0, 0); };
// cold mist: behind the bars, and low over the stones in front of the gate
const h2 = (i, j) => { const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return v - Math.floor(v); }, vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (h2(i, j) * (1 - a) + h2(i + 1, j) * a) * (1 - b) + (h2(i, j + 1) * (1 - a) + h2(i + 1, j + 1) * a) * b; };
const B4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
function mist(t) { const m = MASK.home; if (!window.LOOP) t = Math.floor(t * 10) / 10;
  for (let y = 205; y < 345; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4, deep = m[i], gr = m[i + 1]; if (!deep && !gr) continue;
    const N_ = t => vn(x / 17 - t * .32, y / 6 + t * .06) * .62 + vn(x / 8 + t * .22, y / 3.4) * .38, L = window.LOOP, n = L ? N_(t) * (1 - t / L) + N_(t - L) * (t / L) : N_(t), dx = Math.abs(x - 97);
    let v = deep ? .18 + (y - 205) / 90 * .72 : Math.max(0, .92 - (y - 289) / 34 - Math.max(0, dx - 26) / 46); v = v * (n * 1.75 - .28) * 4.2 + B4[(y & 3) * 4 + (x & 3)] / 16; const q = Math.min(4, Math.floor(v)); if (q <= 0) continue;
    g.fillStyle = `rgba(${deep ? "104,122,152" : "128,142,166"},${[0, .13, .25, .37, .48][q]})`; g.fillRect(x, y, 1, 1); } }

// ------------------------------------------------------------------ Home ---
function home() { scene("home"); mist(TIME);
  T("FANTASY ARENA", 98, 151, "k", { b: 1, al: "c" }); T("FANTASY ARENA", 97, 150, "H", { b: 1, al: "c" });
  T("DUNGEONS", 97, 171, "F", { b: 1, al: "c", sh: "K" }); T("Descend for", 97, 181, "D", { al: "c", sh: "K" }); T("gold & legends", 97, 190, "D", { al: "c", sh: "K" });
  tag(24, 252, "QUESTS"); badge(43, 247, "!"); tag(171, 252, "ARENA"); tag(33, 341, "SHOP"); badge(48, 336, "!"); tag(165, 341, "FORGE"); badge(183, 336, "2");
  tag(97, 367, "ENDLESS", { c: "v", hi: "V" }); T("Best: Wave 12", 97, 380, "C", { al: "c", ol: "K" });
  champPlate(3, 3, 84); goldPill(96, 5, "12,480"); gemPill(149, 5, "86"); ibtn(W - 18, 3, 15, IC.cog, "sec"); tabbar(392, 1); }
function champPlate(x, y, w) { plate(x, y, w, 25, { riv: 0 }); R(x + 3, y + 3, 19, 19, "k"); R(x + 4, y + 4, 17, 17, "a"); R(x + 4, y + 4, 17, 1, "G"); R(x + 4, y + 4, 1, 17, "G"); R(x + 4, y + 20, 17, 1, "h"); R(x + 20, y + 4, 1, 17, "h"); D(x + 5, y + 5, 15, 8, "m", 2); S(IC.helm, x + 7, y + 7);
  T("CHAMPION", x + 25, y + 4, "D", { b: 1, sh: "K" }); R(x + 24, y + 13, 34, 10, "k"); R(x + 25, y + 14, 32, 8, "w"); R(x + 25, y + 14, 32, 1, "G"); R(x + 25, y + 21, 32, 1, "h"); R(x + 25, y + 14, 1, 8, "G"); R(x + 56, y + 14, 1, 8, "h"); S(["..H..", ".HHH.", "HHGHH", ".HGH.", "H...H"], x + 27, y + 15); T("LV 7", x + 34, y + 15, "H"); T("24W", x + 61, y + 15, "C"); }

// ------------------------------------------------------------ Collection ---
const PIP = { w: ["kkkkk", "kccck", "kcXck", "kcXck", "kkkkk"] }, QC = { rare: "u", epic: "v", legendary: "H" };
/** weapon, armor, trinket: a diamond, a shield, a ring, lit in the piece's quality or left hollow */
const SHAPE = [["..#..", ".###.", "#####", ".###.", "..#.."], ["#####", "#####", "#####", ".###.", "..#.."], [".###.", "##.##", "#...#", "##.##", ".###."]];
function pips(x, y, gear, down) { gear.forEach((q, i) => { const X = x + (down ? 0 : i * 9), Y = y + (down ? i * 8 : 0); SHAPE[i].forEach((r, j) => [...r].forEach((ch, k) => { if (ch === "#") for (const [a, b] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) R(X + k + a, Y + j + b, 1, 1, "k"); })); SHAPE[i].forEach((r, j) => [...r].forEach((ch, k) => ch === "#" && R(X + k, Y + j, 1, 1, q ? QC[q] : "3"))); if (q) R(X + (i === 2 ? 1 : 2), Y + (i === 2 ? 0 : 1), 1, 1, "D"); }); }
const fitT = (s, cx, y, c, max, o = {}) => T(s, cx, y, c, { al: "c", ...o, face: tw(s) <= max ? "body" : "narrow" });
const BAND = [["knight", ["rare", "rare", null]], ["orc", ["epic", null, null]], ["necromancer", ["legendary", "epic", "rare"]], ["ice_mage", [null, null, null]]];
const GRID = [["warrior", 5, ["rare", null, null]], ["rogue", 6, ["epic", null, "rare"]], ["fire_mage", 3, [null, null, null]], ["mage", 4, [null, null, null]], ["warlock", 7, ["rare", "rare", null]], ["trickster", 2, [null, null, null]], ["assassin", 0, 1200], ["archmage", 0, 4000], ["outlaw", 0, null]];
Object.assign(UNITS, { electric_mage: { n: "Electric Mage", r: "epic" } });
function unitCard(x, y, w, h, id, lv, gear, big) { const u = UNITS[id], cx = x + (w >> 1), fy = y + h - 15, own = lv > 0; kit.rarityFrame(g, x, y, w, h, u.r); EL(cx, fy, 12, 3, "K", 2);
  clip(x + 2, y - 14, w - 4, h + 2, () => spr(id, "se", cx, fy, { anim: own ? "idle" : undefined, grey: !own, ph: x })); R(x + 2, y + h - 13, w - 4, 11, "k"); R(x + 2, y + h - 13, w - 4, 1, RAR[u.r].d); fitT(u.n, cx, y + h - 10, own ? "D" : "6", w - 6);
  if (own) { T("Lv " + lv, x + 4, y + 4, "H", { face: "narrow", ol: "k" }); pips(x + w - 9, y + 5, gear, true); }
  else { R(cx - 8, y + 12, 17, 17, "k"); R(cx - 7, y + 13, 15, 15, "1"); R(cx - 7, y + 13, 15, 1, "3"); S(IC.lock, cx - 3, y + 16); if (gear) price(cx, y + 32, gear.toLocaleString("en-US"), "gold", gear > 12480 ? "Q" : "H", "c"); } }
const UP_C = 13, UP_A = 14, up = (n, fn) => { g.save(); g.translate(0, -n); fn(); g.restore(); };
function collection() { up(UP_C, () => { scene("hall"); BAND.forEach(([id, gear], i) => { const cx = 26 + i * 48; EL(cx, 106, 12, 3, "K", 2); spr(id, "s", cx, 107, { anim: "idle", ph: i * 3 }); });
  BAND.forEach(([id, gear], i) => { const cx = 26 + i * 48; const nm = UNITS[id].n, L = tw(nm) > 40 && nm.includes(" ") ? nm.split(" ") : [nm]; L.forEach((l, j) => fitT(l, cx, (L.length > 1 ? 128 : 133) + j * 9, "D", 46, { ol: "K" })); pips(cx - 11, 147, gear); });
  goldPill(110, UP_C + 4, "12,480"); gemPill(163, UP_C + 4, "86");
  let y = 154; plate(-2, y, W + 4, 34, { hi2: 0, wear: 0, f: "a", hi: "b", lo: "K" }); y += 3; T("WARBAND", 5, y + 4, "C", { sh: "K" }); ibtn(52, y, 15, null, "pri", "1"); ibtn(69, y, 15, null, "sec", "2"); ibtn(86, y, 15, null, "sec", "3"); T("4/4", 107, y + 4, "B"); btn(146, y, 44, 15, "BAG", "sec", { icon: IC.bag }); badge(186, y - 3, "4");
  let cx = 3; [["Owned"], ["All", 1], ["Rare", 0, "u"], ["Epic", 0, "v"], ["Legendary", 0, "H"]].forEach(c => { cx += chip(cx, y + 17, c[0], c[1], c[2]) + 3; });
  clip(0, 188, W, 188 + UP_C, () => { const sel = 1; GRID.forEach(([id, lv, gear], i) => { if (i !== sel) unitCard(3 + (i % 3) * 64, 195 + (i / 3 | 0) * 67, 61, 63, id, lv, gear); }); const [id, lv, gear] = GRID[sel], x = 3 + (sel % 3) * 64 - 3, Y = 195 - 4; selGlow(x, Y, 67, 70); unitCard(x, Y, 67, 70, id, lv, gear, true); actbar(x + 33, Y + 72, "USE", "gold"); }); });
  lane("Rogue: tap Use to add"); tabbar(392, 0); }
function lane(...rows) { const h = 5 + rows.length * 9, y = 392 - h; R(0, y - 1, W, 1, "k"); R(0, y, W, h, "1"); R(0, y, W, 1, "3"); rows.forEach((s, i) => T(s, 97, y + 4 + i * 9, "C", { al: "c", sh: "K", face: tw(s) > 189 ? "narrow" : "body" })); }

// ------------------------------------------------------------ Compendium ---
const MARK = { depths: ["...........", "..aa.......", ".aAAa.aaa..", ".AAAAAAAAa.", "AAkAAAAAAAa", "AAAAAAAAAAA", ".aAAAAAAAaA", "..AaaaAAa.A", "..a.a..a..A", ".........A.", "..........."], bonefields: ["..AAAAAAA..", ".AAAAAAAAA.", ".AAAAAAAAA.", ".AkkAAAkkA.", ".AkkAAAkkA.", ".AAAAkAAAA.", "..AAkkkAA..", "..aAAAAAa..", "...AkAkA...", "...aAaAa..."], wilds: ["...AA.AA...", "...AA.AA...", ".AA.....AA.", ".AA.AAA.AA.", "...AAAAA...", "..AAAAAAA..", "..AAAAAAA..", "..AAa.aAA.."], overgrowth: [".........AA", "......AAAA.", "....AAAAaA.", "...AAAAaAA.", "..AAAAaAAA.", "..AAAaAAA..", "..AAaAAAA..", "..AaAAAA...", "..aAAA.....", ".a.........", "a.........."], sealed_vault: [".....A.....", ".....A.....", "....AAA....", "....AAA....", "..AAAaAAA..", "AAAAaaaAAAA", "..AAAaAAA..", "....AAA....", "....AAA....", ".....A.....", ".....A....."], deep_forge: ["....AAA....", ".AA.AAA.AA.", ".AAAAAAAAA.", "..AAAAAAA..", "AAAA...AAAA", "AAAA...AAAA", "AAAA...AAAA", "..AAAAAAA..", ".AAAAAAAAA.", ".AA.AAA.AA.", "....AAA...."], eclipse_spire: ["...AAAA....", "..AAAa.....", ".AAAa......", "AAAAa......", "AAAAa.....A", "AAAAa.....A", "AAAAAa...aA", ".AAAAAaaAA.", "..AAAAAAA..", "...AAAAA..."], fallen_cathedral: [".....A.....", "....AAA....", ".....A.....", "....AAA....", "...AAAAA...", "..AAA.AAA..", ".AAAA.AAAA.", ".AA.AAA.AA.", ".AA.A.A.AA.", ".AAAA.AAAA.", ".AAAA.AAAA."], rogues_den: [".....A.....", "....AAa....", "....AAa....", "....AAa....", "....AAa....", "....AAa....", "..AAAAAAA..", ".....a.....", ".....a.....", "....AAA...."],
  heroes: ["A.........A", "AA.......AA", ".AA.....AA.", "..AA...AA..", "...AA.AA...", "....AAA....", "a..AA.AA..a", ".aAA...AAa.", "..aa...aa..", ".a.aa.aa.a.", "a.........a"], tendencies: ["...AAAAA...", ".AAA...AAA.", "AA..AAA..AA", "A..AAaAA..A", "A..AaaaA..A", "AA..AaA..AA", ".AAA...AAA.", "...AAAAA..."], boons: [".AAA...AAA.", "AAAAA.AAAAA", "AA..AAA..AA", "AA...A...AA", "AA..AAA..AA", "AAAAA.AAAAA", ".AAA...AAA."], items: ["..AAAAAAA..", ".AAaAAAaAA.", "AAaAAAAAaAA", "aaaaaaaaaaa", ".AAAAaAAAA.", "..AAAaAAA..", "...AAaAA...", "....AaA....", ".....A....."] };
const BOOK = { depths: ["The Depths", "9fd4bb", 5, 5], bonefields: ["The Bonefields", "e3d9b8", 6, 7], wilds: ["The Wilds", "e0b573", 2, 6], overgrowth: ["The Overgrowth", "a8e07f"], sealed_vault: ["The Sealed Vault", "ffd873"], deep_forge: ["The Deep Forge", "ff9d4d"], eclipse_spire: ["The Eclipse Spire", "c4aeff"], fallen_cathedral: ["The Fallen Cathedral", "ffd76a"], rogues_den: ["The Rogue's Den", "e8b04b"], heroes: ["Heroes of the Arena", "f5b301", 14, 29], tendencies: ["The Book of Tendencies", "e09c5f", 0, 0], boons: ["The Book of Boons", "c9a2ff", 0, 0], items: ["Arms & Relics", "e8c06a", 9, 27] };
const mul = (h, k) => `rgb(${[0, 2, 4].map(i => Math.round(parseInt(h.slice(i, i + 2), 16) * k)).join(",")})`, dot = (x, y, c) => { g.fillStyle = c; g.fillRect(x, y, 1, 1); };
function mark(id, cx, cy, k = 1) { const m = MARK[id], [, col] = BOOK[id], x0 = cx - (m[0].length >> 1), y0 = cy - (m.length >> 1), put = (dx, dy, f) => m.forEach((r, j) => [...r].forEach((ch, i) => ch !== "." && f(x0 + i + dx, y0 + j + dy, ch))); put(1, 1, (x, y) => dot(x, y, "rgba(8,8,12,.75)")); put(0, 0, (x, y, ch) => dot(x, y, ch === "k" ? "#111118" : mul(col, (ch === "A" ? 1 : .62) * k))); }
/** lettering in a colour of its own, across or down a spine */
function lettering(s, x, y, col, { f = "body", al = "left", down = false, shade = "rgba(8,8,12,.8)" } = {}) { const w = textWidth(s, f); let o = al === "center" ? -(w >> 1) : al === "right" ? -w : 0; const P_ = []; for (const ch of s) { const gl = glyph(ch, f); for (const [px, py] of gl.px) P_.push(down ? [x + 3 - py, y + o + px] : [x + o + px, y + py]); o += gl.w + 1; } for (const [a, b] of P_) dot(a + 1, b + 1, shade); for (const [a, b] of P_) dot(a, b, col); return w; }
const words = (s, max, f) => { const out = []; let l = ""; for (const w of s.split(" ")) { const t = l ? l + " " + w : w; if (textWidth(t, f) > max && l) { out.push(l); l = w; } else l = t; } out.push(l); return out; };
function plaque(cx, y, s) { const w = textWidth(s, "narrow") + 6; R(cx - (w >> 1), y, w, 10, "k"); R(cx - (w >> 1) + 1, y + 1, w - 2, 8, "x"); R(cx - (w >> 1) + 1, y + 1, w - 2, 1, "h"); T(s, cx, y + 2, "F", { al: "c", face: "narrow" }); }
function head() { plate(0, 0, W, 20, { hi2: 0 }); TT("COMPENDIUM", 5, 3); T("Bestiary, heroes", 190, 2, "B", { al: "r", face: "narrow" }); T("& relics", 190, 11, "B", { al: "r", face: "narrow" }); }
const HINT = ["Face a creature to sight it;", "slay one to record its lore."], shut = id => BOOK[id].length < 3;
function bookcase() { scene("case"); for (const [id, [x0, y0, x1, y1]] of Object.entries(AT.case)) { const [name, col, a, b] = BOOK[id], h = y1 - y0, cx = (x0 + x1) >> 1, r = f => Math.round(y1 - h * f), k = shut(id) ? .62 : 1; mark(id, cx, r(.875), k);
    const top = r(.79) + 1, bot = r(b ? .235 : .235) - 2, room = bot - top; let f = "body", L = words(name, room, f); if (L.length > 3 || L.some(l => textWidth(l, f) > room - 3)) { f = "narrow"; L = words(name, room, f); } if (L.some(l => textWidth(l, f) > room) || L.length > 3) note.push(`${name}: ${L} in ${room}`);
    L.forEach((l, i) => lettering(l, cx + Math.round(((L.length - 1) / 2 - i) * 9), top + (room >> 1), mul(col, k), { f, al: "center", down: true })); if (b) plaque(cx, r(.14) - 5, `${a}/${b}`); }
  locksOver("case"); head(); lane(...HINT); tabbar(392, 2); }
function vault() { scene("covers"); for (const [id, [x0, y0, x1, y1]] of Object.entries(AT.covers)) { const [name, col, a, b] = BOOK[id], cx = (x0 + x1) >> 1, h = y1 - y0, k = shut(id) ? .7 : 1; if (!shut(id)) mark(id, cx, Math.round(y1 - h * .53) - 1); if (b) plaque(cx, y1 - 12, `${a}/${b}`);
    const max = y1 > 300 ? 47 : 62; let f = "body", L = words(name, max, f); if (L.length > 2) { f = "narrow"; L = words(name, max, f); } if (L.length > 2) note.push(`${name}: ${L}`); L.forEach((l, i) => { for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1]]) lettering(l, cx + dx, y1 + 2 + i * 9 + dy, "#08080c", { f, al: "center", shade: "#08080c" }); lettering(l, cx, y1 + 2 + i * 9, shut(id) ? "#8a826f" : "#efe8d2", { f, al: "center" }); }); }
  head(); lane(...HINT); tabbar(392, 2); }
function pile() { scene("scribe"); for (const [id, [x0, y0, x1, y1]] of Object.entries(AT.scribe)) { const [name, col, a, b] = BOOK[id], y = Math.round((y0 + y1) / 2), k = shut(id) ? .66 : 1; mark(id, 38, y, k); const w = lettering(name, 48, y - 3, mul(col, k), { f: b && textWidth(name, "body") > 96 ? "narrow" : "body" }); if (b) plaque(166, y - 5, `${a}/${b}`); if (48 + w > (b ? 148 : shut(id) ? 160 : 175)) note.push(name + " ends " + (48 + w)); }
  locksOver("scribe"); kit.speech(g, 127, 22, ["Face a", "creature to", "sight it;", "slay one to", "record its", "lore."], 133, 84); for (let i = 0; i < 9; i++) { R(127 - i, 72 + i, 2, 10 - i, "k"); if (i < 8) R(127 - i, 73 + i, 2, Math.max(1, 8 - i), "C"); } head(); tabbar(392, 2); }

// ------------------------------------------------ the Archivist over the vault ---
const DH = 209, FOOT = 392, VIEW = FOOT - DH + UP_A, VH = 262, NAMES = { tendencies: ["The Book of", "Tendencies"], boons: ["The Book", "of Boons"], heroes: ["Heroes of", "the Arena"], items: ["Arms &", "Relics"] };
const caption = (L, cx, y, f, ink) => L.forEach((l, i) => { for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1]]) lettering(l, cx + dx, y + i * 9 + dy, "#08080c", { f, al: "center", shade: "#08080c" }); lettering(l, cx, y + i * 9, ink, { f, al: "center" }); });
window.SCROLL = 0; window.TALK = 1;
function archivist() { const f = Math.floor(TIME * 7 + .01), s = Math.round(window.SCROLL); up(UP_A, () => {
  clip(0, DH, W, VIEW, () => { g.drawImage(VAULT[SEQ[f % 8]], 0, DH - s); for (const [id, [x0, y0, x1, y1]] of Object.entries(AT.vault)) { const [name, , a, b] = BOOK[id], cx = (x0 + x1) >> 1, Y = DH - s + y1, h = y1 - y0; if (!shut(id)) mark(id, cx, Math.round(Y - h * .53) - 1); if (b) plaque(cx, Y - 12, `${a}/${b}`); caption(words(name, 62, "body"), cx, Y + 2, "body", shut(id) ? "#8a826f" : "#efe8d2"); }
    D(0, DH, W, 5, "K", 2); R(0, DH, W, 2, "K"); });
  g.drawImage(DESK[f % 24], 0, 0); for (const [id, [x0, y0, x1, y1]] of Object.entries(AT.desk)) { const [, , a, b] = BOOK[id], cx = (x0 + x1) >> 1; mark(id, cx, Math.round(y1 - (y1 - y0) * .53) - 1); if (b) plaque(cx, y1 - 11, `${a}/${b}`); const L = NAMES[id]; caption(L, cx, 191, "narrow", "#efe8d2"); }
  R(0, DH - 1, W, 1, "k"); if (window.TALK) { kit.speech(g, 127, 22, ["Face a", "creature to", "sight it;", "slay one to", "record its", "lore."], 133, 84); for (let i = 0; i < 7; i++) { R(127 - i, 62 + i, 2, 8 - i, "k"); if (i < 6) R(127 - i, 63 + i, 2, Math.max(1, 6 - i), "C"); } }
  }); tabbar(392, 2); }

const PAGES = [["arch", "The Archivist over the vault", archivist], ["home", "Home", home], ["collection", "Collection", collection], ["comp1", "Compendium 1 - The Great Case", bookcase], ["comp2", "Compendium 2 - The Vault of Covers", vault], ["comp3", "Compendium 3 - The Archivist", pile]], CAN = {};
for (const [id, label] of PAGES) { const d = document.createElement("div"); d.textContent = label; const c = document.createElement("canvas"); c.width = W; c.height = H; d.appendChild(c); document.body.appendChild(d); CAN[id] = c; }
window.paint = t => { TIME = t; for (const [id, , fn] of PAGES) { g = CAN[id].getContext("2d", { willReadFrequently: true }); g.imageSmoothingEnabled = false; try { fn(); } catch (e) { console.error(id, e); note.push(id + ": " + e); } } return note.splice(0); };
window.send = async (id, name, s = 3) => { const c = document.createElement("canvas"); c.width = W * s; c.height = H * s; const x = c.getContext("2d"); x.imageSmoothingEnabled = false; x.drawImage(CAN[id], 0, 0, W * s, H * s); await fetch("http://127.0.0.1:5299/" + name + ".png", { method: "POST", body: await (await fetch(c.toDataURL())).blob() }); };
/** a strip of n frames, for a looping film */
window.strip = async (id, name, n = 24, per = 8, each = () => {}, fps = 7) => { window.LOOP = n / fps; const c = document.createElement("canvas"); c.width = W * per; c.height = H * Math.ceil(n / per); const x = c.getContext("2d"); for (let i = 0; i < n; i++) { each(i); window.paint((i + .02) / fps); x.drawImage(CAN[id], (i % per) * W, (i / per | 0) * H); } window.LOOP = 0; await fetch("http://127.0.0.1:5299/" + name + ".png", { method: "POST", body: await (await fetch(c.toDataURL())).blob() }); };
/** the Archivist's film: he speaks, the vault scrolls down, waits, and comes back */
window.film = i => { const t = i / 14, e = u => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); }; window.TALK = t < 3.0; window.SCROLL = (VH - VIEW) * (e((t - 3.4) / 1.9) - e((t - 7.7) / 1.6)); };
window.ready = true; const loop = ms => { window.paint(ms / 1000); setTimeout(() => requestAnimationFrame(loop), 90); }; if (!/still/.test(location.search)) requestAnimationFrame(loop);
