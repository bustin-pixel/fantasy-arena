// ============================================================================
// CounterShop — "The Counter": the shop screen in pixel art, shown whenever
// pixel sprites are on. It only draws and routes taps; ShopScreen owns the
// stock, the prices, the barks and every purchase.
//
// Everything sits on one grid of art pixels, 195 across on a phone and as many
// as fit in any other window (layout.ts). Each control is a
// real button with a small still canvas for its face, so the guides can ring
// it, a keyboard can reach it, and nothing repaints until its own data changes.
// The class names shop-card / shop-grid / shop-reroll / shop-detail-buy are the
// guides' anchors (meta/guides.ts).
// ============================================================================

import { useRef, type CSSProperties } from "react";
import {
  bubbleSize, button, clipped, dim, icon, ICONS, nails, plate, RARITY_INK, rarityFrame, rect,
  speech, stoneWall, text, textWidth, wrapText, type ButtonKind, type Ctx,
} from "@/components/pixel/kit";
import { amount, Box, HomeButton, Purse, purseSpots, Tap, useFit } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { describeItemKey, ITEM_LINES, makeItemKey } from "@/data/items";
import { getUnitDef } from "@/data/units";
import { SHOP_PREMIUM_PACKS, SHOP_REROLL_COST } from "@/meta/economy";
import { shopPriceFor, type ShopSlotOffer } from "@/meta/shop";
import type { PlayerSave } from "@/state/persistence";
import { useShopArt, useWideArt, type ShopArt } from "./art";
import { CounterScene } from "./CounterScene";
import { cardName, GOOD, itemCell, packCell, packLift, packLines, type Cell } from "./goods";
import { counterLayout, fitScreen, spread, W } from "./layout";

interface Props {
  save: PlayerSave;
  stock: ShopSlotOffer[];
  /** Slots already bought today. */
  bought: number[];
  /** The guides' gift: the first piece costs nothing. */
  firstFree: boolean;
  /** Slot that has just sold, for its little pop. */
  justBought: number | null;
  /** Slot whose details are open. */
  inspect: number | null;
  rerollBlocked: boolean;
  rerollNote: string;
  bark: { text: string; nonce: number } | null;
  /** Bumped by a sale: Grubbins is pleased. */
  reactNonce: number;
  onHome: () => void;
  onReroll: () => void;
  onInspect: (slotIdx: number) => void;
  onCloseInspect: () => void;
  onBuy: (slotIdx: number) => void;
  onPack: () => void;
}

export function CounterShop(p: Props) {
  const art = useShopArt();

  // The art-pixel grid follows the window.
  const rootRef = useRef<HTMLDivElement>(null);
  const fit = useFit(rootRef, fitScreen);
  const at = counterLayout(fit);
  const bigger = fit.cols > W || at.top < 0;
  const wideArt = useWideArt(bigger);
  const inner = at.ui - 6;
  const across = fit.wide ? 4 : 2;
  const cards = spread(across, inner, 1, 94);
  const packsAcross = fit.wide ? 6 : 3;
  const packs = spread(packsAcross, inner, 1.5, 62);

  // He grins at the greeting too, not only at a sale.
  const greeted = useRef(false);
  if (p.bark) greeted.current = true;

  const gold = amount(p.save.gold);
  const shards = amount(p.save.soulShards);
  const purses = purseSpots(fit.view, gold, shards);
  const px = (n: number) => n * fit.k;
  /** Rows from the counter's trim to the foot of the shelf's heading. */
  const head = at.cards - at.scene;
  const scrolls = at.pinned && at.height > fit.rows;

  return (
    <div className="shop-screen shop-counter px-screen" ref={rootRef} style={{ "--u": `${fit.k}px`, scrollPaddingTop: at.pinned ? px(at.cards + 2) : 0 } as CSSProperties}>
      <div className="px-page shop-page" style={{ width: px(fit.cols) }}>
        <h1 className="px-sr">Grubbins&rsquo; Pawn-Den</h1>
        <div className={`shop-stage${at.pinned ? " pinned" : ""}`} style={{ height: px(at.cards) }}>
          <Box x={0} y={at.scene} w={fit.cols} h={head}>
            <PixelCanvas w={fit.cols} h={head} deps={[scrolls]} draw={(g) => drawBack(g, fit.cols, head, scrolls)} />
          </Box>
          <Box x={0} y={0} w={fit.cols} h={at.scene}>
            <CounterScene art={art} wide={bigger ? wideArt : null} cols={fit.cols} rows={at.scene} mid={at.mid} top={at.top} cheer={p.reactNonce + (greeted.current ? 1 : 0)} />
          </Box>

          <HomeButton className="shop-back" onTap={p.onHome} />
          <Purse x={purses.shards} amount={shards} kind="gem" label={`${shards} Soul Shards`} />
          <Purse x={purses.gold} amount={gold} kind="gold" label={`${gold} gold`} />

          <Tap
            className="shop-reroll" x={at.uiX + at.ui - 84} y={at.shelfHead} w={80} h={17} disabled={p.rerollBlocked} title={p.rerollNote}
            label={`Reroll the shelf for ${SHOP_REROLL_COST} gold`} onTap={p.onReroll}
          >
            <PixelCanvas w={80} h={17} deps={[p.rerollBlocked]} draw={(g) => drawReroll(g, p.rerollBlocked)} />
          </Tap>
          {/* After the button, so its note runs over the button's shadow row. */}
          <Box className="px-label" x={at.uiX} y={at.shelfHead} w={at.ui} h={34}>
            <PixelCanvas w={at.ui} h={34} deps={[p.rerollNote]} draw={(g) => drawShelfHead(g, p.rerollNote)} />
            <h2 className="px-sr">Today&rsquo;s Shelf</h2>
            <p className="px-sr">{p.rerollNote} New stock at midnight.</p>
          </Box>

          {p.bark && <Bark key={p.bark.nonce} line={p.bark.text} mid={at.mid} top={at.top} />}
        </div>

        <div className="shop-under" style={{ height: px(at.height - at.cards) }}>
          {/* One row more than fits, for the part of a row left at the foot. */}
          <Box x={0} y={0} w={fit.cols} h={at.height - at.cards + 1}>
            <PixelCanvas w={fit.cols} h={at.height - at.cards + 1} deps={[head]} draw={(g) => drawWall(g, fit.cols, at.height - at.cards + 1, head)} />
          </Box>
          <Box className="shop-grid" x={at.uiX + 3} y={0} w={inner} h={fit.wide ? 44 : 90}>
            {p.stock.map((offer) => {
              const i = offer.slotIdx;
              const name = ITEM_LINES[offer.lineId].name;
              const sold = p.bought.includes(i);
              const cant = !sold && p.save.gold < shopPriceFor(p.save, offer);
              const free = p.firstFree && !sold;
              return (
                <Tap
                  key={i}
                  className={`shop-card${sold ? " sold" : ""}${p.justBought === i ? " just-bought" : ""}`}
                  x={cards.at(i % across)} y={Math.floor(i / across) * 46} w={cards.w} h={44}
                  label={
                    sold ? `${name}, sold (tap to view)`
                    : free ? `View ${name}, free, your first piece`
                    : `View ${name}, ${offer.price} gold`
                  }
                  onTap={() => p.onInspect(i)}
                >
                  <PixelCanvas
                    w={cards.w} h={44} deps={[art, offer.lineId, offer.quality, offer.price, sold, cant, free]}
                    draw={(g) => drawCard(g, cards.w, art, offer, name, { sold, cant, free })}
                  />
                </Tap>
              );
            })}
          </Box>

          <Box x={at.uiX} y={at.vaultHead - at.cards} w={at.ui} h={24}>
            <PixelCanvas w={at.ui} h={24} deps={[]} draw={(g) => drawVaultHead(g, at.ui)} />
            <h2 className="px-sr">Premium Vault</h2>
            <p className="px-sr">Soul Shards and gold, for real coin. The mint isn&rsquo;t open yet: coming soon.</p>
          </Box>
          <Box className="shop-grid shop-premium-grid" x={at.uiX + 3} y={at.packs - at.cards} w={inner} h={fit.wide ? 44 : 89}>
            {SHOP_PREMIUM_PACKS.map((pack, i) => (
              <Tap
                key={pack.id} className="shop-card shop-pack" x={packs.at(i % packsAcross)} y={Math.floor(i / packsAcross) * 45} w={packs.w} h={44}
                label={`${pack.label}: ${amount(pack.amount)} ${pack.kind}, coming soon`} onTap={p.onPack}
              >
                <PixelCanvas w={packs.w} h={44} deps={[art]} draw={(g) => drawPack(g, packs.w, art, pack)} />
              </Tap>
            ))}
          </Box>
        </div>
      </div>

      {p.inspect !== null && p.stock[p.inspect] && (
        <Details
          save={p.save} offer={p.stock[p.inspect]} sold={p.bought.includes(p.inspect)} firstFree={p.firstFree}
          art={art} k={fit.k} onClose={p.onCloseInspect} onBuy={p.onBuy}
        />
      )}
    </div>
  );
}

// --- pieces of the page -----------------------------------------------------

/** Grubbins' speech bubble, up and to the right of him. It hangs from the same
 *  foot however long the line is, unless that would put it over the purses. */
function Bark({ line, mid, top }: { line: string; mid: number; top: number }) {
  const lines = wrapText(line, 73);
  const { w, h } = bubbleSize(lines);
  const x = Math.min(110, W - 2 - w);
  const y = Math.max(17, 69 - top - h);
  const tail = Math.max(82 - top, y + h + 5);
  return (
    <Box className="px-bark" x={mid + x} y={y} w={w} h={tail - y + 1}>
      <PixelCanvas w={w} h={tail - y + 1} deps={[line, tail - y]} draw={(g) => speech(g, 0, 0, lines, 119 - x, tail - y)} />
      <span className="px-sr" role="status">{line}</span>
    </Box>
  );
}

// --- drawing ----------------------------------------------------------------

/** Behind the shelf's heading: the iron trim under the counter, then stone, and
 *  an edge at the foot if the goods go under it. */
function drawBack(g: Ctx, w: number, h: number, edge: boolean): void {
  stoneWall(g, 0, 2, w, h - 2, 11);
  rect(g, 0, 0, w, 1, "K");
  plate(g, 0, 1, w, 5);
  nails(g, 5, 3, w - 7, 12);
  if (edge) rect(g, 0, h - 1, w, 1, "K");
}

/** The same wall further down, behind the goods: from `above` rows below the trim. */
function drawWall(g: Ctx, w: number, h: number, above: number): void {
  g.save();
  g.translate(0, -above);
  stoneWall(g, 0, 2, w, above + h - 2, 11);
  g.restore();
}

function drawShelfHead(g: Ctx, note: string): void {
  text(g, "TODAY'S SHELF", 5, 2, "H", { face: "bold", shadow: "k" });
  text(g, note, 5, 16, "B", { shadow: "k" });
  text(g, "New stock at midnight.", 5, 25, "B", { shadow: "k" });
}

function drawReroll(g: Ctx, blocked: boolean): void {
  button(g, 0, 0, 80, 16, "", "iron");
  const cost = String(SHOP_REROLL_COST);
  text(g, "REROLL", 5, 4, "D", { face: "bold", shadow: "k" });
  const x = 76 - textWidth(cost);
  text(g, cost, x, 4, "H", { shadow: "k" });
  icon(g, ICONS.gold, x - 11, 3);
  if (blocked) dim(g, 0, 0, 80, 17, 0.62, 0.15);
}

/** A cell of the goods sheet with its foot row (34) at `foot`, centred on x. */
function good(g: Ctx, art: ShopArt | null, cell: Cell | null, x: number, foot: number): void {
  if (art && cell) g.drawImage(art.goods, cell.x, cell.y, GOOD, GOOD, x - GOOD / 2, foot - 34, GOOD, GOOD);
}

function drawCard(g: Ctx, w: number, art: ShopArt | null, offer: ShopSlotOffer, name: string, s: { sold: boolean; cant: boolean; free: boolean }): void {
  const q = RARITY_INK[offer.quality];
  plate(g, 0, 0, w, 44, "a", "c", "K");
  rarityFrame(g, 3, 3, 40, 38, offer.quality);
  clipped(g, 5, 5, 36, 34, () => good(g, art, itemCell(offer.lineId), 23, 36));
  // The words share one left edge, moved over only as far as the name needs.
  const { lines, face } = cardName(name, w - 47);
  const x = Math.min(46, w - 2 - Math.max(...lines.map((l) => textWidth(l, face))));
  clipped(g, 0, 0, w - 1, 44, () => lines.forEach((l, i) => text(g, l, x, 5 + i * 9, "D", { face, shadow: "K" })));
  text(g, q.name, x, 24, q.c, { shadow: "K" });
  const price = String(offer.price);
  if (s.free) {
    // Grubbins' gift: the listed price stays readable, struck through.
    const was = text(g, price, x, 33, "B", { shadow: "k" });
    rect(g, x - 1, 36, was + 2, 1, "Q");
    text(g, "FREE", x + was + 5, 33, "l", { shadow: "k" });
  } else {
    icon(g, ICONS.gold, x, 32);
    text(g, price, x + 11, 33, s.cant ? "Q" : "H", { shadow: "k" });
  }
  if (s.sold) {
    dim(g, 1, 1, w - 2, 42, 0.55, 0.2);
    drawStamp(g, w >> 1, 20);
  }
}

/** SOLD, stamped across the card: each step along it drops a pixel. */
function drawStamp(g: Ctx, cx: number, cy: number): void {
  const label = "SOLD";
  const w = textWidth(label, "bold") + 11;
  const face = document.createElement("canvas");
  face.width = w;
  face.height = 15;
  const f = face.getContext("2d");
  if (!f) return;
  rect(f, 0, 0, w, 15, "k");
  rect(f, 1, 1, w - 2, 13, "Q");
  rect(f, 2, 2, w - 4, 11, "o");
  text(f, label, 6, 4, "Q", { face: "bold", shadow: "k" });
  const STEP = 5;
  const x = cx - (w >> 1);
  for (let i = 0; i < w; i += STEP) {
    const n = Math.min(STEP, w - i);
    g.drawImage(face, i, 0, n, 15, x + i, cy - 4 + Math.round((w - i) / STEP) - 3, n, 15);
  }
}

function drawVaultHead(g: Ctx, ui: number): void {
  text(g, "PREMIUM VAULT", 5, 4, "H", { face: "bold", shadow: "k" });
  const w = textWidth("COMING SOON", "bold") + 17;
  const x = ui - 4 - w;
  rect(g, x, 2, w, 11, "k");
  rect(g, x + 1, 3, w - 2, 9, "a");
  rect(g, x + 1, 3, w - 2, 1, "c");
  icon(g, ICONS.lock, x + 2, 3);
  text(g, "COMING SOON", ui - 7, 4, "C", { face: "bold", align: "right", shadow: "K" });
  text(g, "For real coin. The mint isn\u2019t open yet.", 5, 15, "B", { shadow: "k" });
}

function drawPack(g: Ctx, w: number, art: ShopArt | null, pack: (typeof SHOP_PREMIUM_PACKS)[number]): void {
  plate(g, 0, 0, w, 44, "1", "3", "K");
  rect(g, 2, 2, w - 4, 23, "k");
  good(g, art, packCell(pack.id), Math.round(w * 0.275), 23 - packLift(pack.id));
  rect(g, 2, 25, w - 4, 1, "3");
  text(g, amount(pack.amount), w - 4, 9, pack.kind === "shards" ? "t" : "H", { align: "right", shadow: "k" });
  packLines(pack.label).forEach((l, i) => text(g, l, w >> 1, 27 + i * 9, "C", { align: "center", shadow: "K" }));
}

// --- the details panel ------------------------------------------------------

const PANEL_W = 183;
const TEXT_X = 62;

function Details({ save, offer, sold, firstFree, art, k, onClose, onBuy }: {
  save: PlayerSave;
  offer: ShopSlotOffer;
  sold: boolean;
  firstFree: boolean;
  art: ShopArt | null;
  k: number;
  onClose: () => void;
  onBuy: (slotIdx: number) => void;
}) {
  const line = ITEM_LINES[offer.lineId];
  const key = makeItemKey(offer.lineId, offer.quality, 1);
  const q = RARITY_INK[offer.quality];
  const owned = save.items[key] ?? 0;
  const wearers = Object.keys(save.loadouts)
    .filter((id) => {
      const l = save.loadouts[id];
      return l.weapon === key || l.armor === key || l.trinket === key;
    })
    .map((id) => getUnitDef(id).name);
  const cant = !sold && save.gold < shopPriceFor(save, offer);
  const effects = describeItemKey(key);

  // The panel is as tall as its words need.
  const side = PANEL_W - TEXT_X - 8;
  const name = wrapText(line.name, side, "bold");
  const have = owned > 0 ? `Owned \u00d7${owned}` : "Not owned yet";
  const worn = wearers.length ? `Worn by ${wearers.join(", ")}` : "";
  const facts = [`${q.name} ${offer.slot.toUpperCase()}`, ...wrapText(have, side), ...wrapText(worn, side)];
  const desc = wrapText(line.desc, PANEL_W - 18);
  const does = effects.map((e) => wrapText(e, PANEL_W - 28));
  const headH = Math.max(46, name.length * 10 + 3 + facts.length * 10);
  const descY = 9 + headH + 7;
  const doesY = descY + desc.length * 10 + 6;
  const buttonsY = doesY + does.reduce((n, l) => n + l.length * 10 + 2, 0) + 6;
  const h = buttonsY + 18 + 8;

  const [buyLabel, buyKind, coins]: [string, ButtonKind, string?] =
    sold ? ["SOLD", "off"]
    : firstFree ? ["TAKE IT (FREE)", "ember"]
    : ["BUY", cant ? "off" : "gold", String(offer.price)];
  const buyW = PANEL_W - 16 - 58 - 5;

  return (
    <div className="shop-detail-overlay px-overlay" onClick={onClose}>
      <div
        className="px-panel" role="dialog" aria-label={`${line.name} details`} onClick={(e) => e.stopPropagation()}
        style={{ width: PANEL_W * k, height: h * k }}
      >
        <PixelCanvas
          w={PANEL_W} h={h} deps={[art, key, have, worn]}
          draw={(g) => {
            rect(g, 0, 0, PANEL_W, h, "k");
            rect(g, 1, 1, PANEL_W - 2, h - 2, q.c);
            plate(g, 2, 2, PANEL_W - 4, h - 4, "a", "c", "K");
            nails(g, 6, 4, PANEL_W - 12, 12);
            rarityFrame(g, 8, 9, 48, 46, offer.quality);
            clipped(g, 11, 12, 42, 40, () => good(g, art, itemCell(offer.lineId), 32, 46));
            name.forEach((l, i) => text(g, l, TEXT_X, 11 + i * 10, "D", { face: "bold", shadow: "K" }));
            facts.forEach((l, i) => text(g, l, TEXT_X, 14 + (name.length + i) * 10, i === 0 ? q.c : "B", { shadow: "K" }));
            desc.forEach((l, i) => text(g, l, 9, descY + i * 10, "C", { shadow: "K" }));
            let y = doesY;
            for (const l of does) {
              rect(g, 11, y + 2, 3, 3, "l");
              l.forEach((s, i) => text(g, s, 19, y + i * 10, "l", { shadow: "K" }));
              y += l.length * 10 + 2;
            }
          }}
        />
        <div className="px-sr">
          <p>{line.name}, {offer.quality} {offer.slot}. {have}. {worn}</p>
          <p>{line.desc}</p>
          <ul>{effects.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
        <Tap className="shop-detail-close" x={8} y={buttonsY} w={58} h={19} label="Close" onTap={onClose}>
          <PixelCanvas w={58} h={19} deps={[]} draw={(g) => button(g, 0, 0, 58, 18, "CLOSE", "iron")} />
        </Tap>
        <Tap
          className="shop-detail-buy" x={71} y={buttonsY} w={buyW} h={19} disabled={sold}
          label={sold ? "Sold" : firstFree ? "Take it, free" : `Buy for ${offer.price} gold`} onTap={() => onBuy(offer.slotIdx)}
        >
          <PixelCanvas w={buyW} h={19} deps={[buyLabel, buyKind, coins]} draw={(g) => button(g, 0, 0, buyW, 18, buyLabel, buyKind, coins)} />
        </Tap>
      </div>
    </div>
  );
}
