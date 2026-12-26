// node itemsheet.cjs -> out/itemsheet.png: every shop item and vault pack, big, with the game's own names, frames and lettering
const path = require("path"), K = require("../chests/sheet.cjs"), R = path.join(__dirname, "../../..");
require(path.join(R, "node_modules/esbuild")).buildSync({ stdin: { contents: `export * as kit from "@/components/pixel/kit"; export * as goods from "@/components/shop/goods"; export { ITEM_LINES, BASE_LINES_BY_SLOT } from "@/data/items"; export { SHOP_PREMIUM_PACKS } from "@/meta/economy";`, resolveDir: R, loader: "ts" }, bundle: true, format: "cjs", platform: "node", alias: { "@": path.join(R, "src") }, outfile: path.join(__dirname, "out/_kit.cjs"), logLevel: "error" });
const { kit, goods, ITEM_LINES, BASE_LINES_BY_SLOT, SHOP_PREMIUM_PACKS } = require("./out/_kit.cjs"), im = K.decode(path.join(R, "public/sprites/shop/counter/goods.png"));
const S = 5, COLS = 4, CW = 56, CH = 68, HEAD = 16, W = COLS * CW + 8;
const groups = [...Object.entries(BASE_LINES_BY_SLOT).map(([s, ids]) => [{ weapon: "WEAPONS", armor: "ARMOR", trinket: "TRINKETS" }[s], ids.map(id => ({ cell: goods.itemCell(id), name: ITEM_LINES[id].name }))]),
  ["VAULT PACKS", SHOP_PREMIUM_PACKS.map(p => ({ cell: goods.packCell(p.id), name: p.label, lift: goods.packLift(p.id), pack: true }))]];
const H = groups.reduce((a, g) => a + HEAD + Math.ceil(g[1].length / (g[0] === "VAULT PACKS" ? 3 : COLS)) * CH, 6);
const c = K.canvas(W * S, H * S, "0c0c13"), clips = [];
const g = { fillStyle: "#000", save() { clips.push([...(clips.at(-1) || [0, 0, W, H])]); }, restore() { clips.pop(); }, beginPath() {}, rect(...r) { this.r = r; }, clip() { const [x, y, w, h] = this.r, t = clips.at(-1); t[0] = Math.max(t[0], x); t[1] = Math.max(t[1], y); t[2] = Math.min(t[2], x + w); t[3] = Math.min(t[3], y + h); },
  fillRect(x, y, w, h) { const t = clips.at(-1) || [0, 0, W, H], a = Math.max(x, t[0]), b = Math.max(y, t[1]), e = Math.min(x + w, t[2]), f = Math.min(y + h, t[3]); if (e > a && f > b) K.rect(c, a * S, b * S, (e - a) * S, (f - b) * S, this.fillStyle.slice(1)); } };
let y = 4;
for (const [title, list] of groups) {
  const n = title === "VAULT PACKS" ? 3 : COLS, cw = (W - 8) / n; kit.text(g, title, 6, y + 3, "H", { face: "bold", shadow: "k" }); y += HEAD;
  list.forEach((it, i) => { const row = Math.floor(i / n), inRow = Math.min(n, list.length - row * n), cx = Math.round(4 + cw * (i % n) + cw / 2 + (n - inRow) * cw / 2), t = y + row * CH;
    if (it.pack) { kit.plate(g, cx - 24, t, 48, 46, "1", "3", "K"); } else kit.rarityFrame(g, cx - 24, t, 48, 46, "rare");
    K.blit(c, im, it.cell.x, it.cell.y, 40, 40, (cx - 20) * S, (t + 3 - (it.lift || 0)) * S, S);
    const face = it.name.split(" ").some(w => kit.textWidth(w) > cw - 4) ? "narrow" : "body"; kit.wrapText(it.name, cw - 4, face).forEach((l, j) => kit.text(g, l, cx, t + 48 + j * 9, "D", { align: "center", shadow: "K", face })); });
  y += Math.ceil(list.length / n) * CH;
}
K.png(path.join(__dirname, "out/itemsheet.png"), c); console.log(c.w + "x" + c.h, groups.map(g => g[0] + " " + g[1].length).join(", "));
