// ============================================================================
// The Smithy's panels: a piece's details, the commission book, and the questions
// before a Forge All and before buying Starmetal. Each is as tall as its words need and scrolls
// in a window too short for it.
// ============================================================================

import { useState, type ReactNode } from "react";
import type { ItemSlot } from "@/types";
import {
  button, clipped, darkFrame, ICONS, nails, plate, RARITY_INK, rarityFrame, rect, stars, tallButton, text,
  textWidth, wrapText, type ButtonKind, type Ctx, type Ink, type Price,
} from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { BASE_LINES_BY_SLOT, describeItemKey, ITEM_LINES, makeItemKey, nextItemKey, parseItemKey, QUALITY_LABEL } from "@/data/items";
import { getUnitDef } from "@/data/units";
import { canMend, canSalvage, COMMISSION_QUALITY, COMMISSION_STAR, crackedCopies, mendPrice, salvageValue, takesStarmetal, type ForgeAllPlan } from "@/meta/blacksmith";
import { COMMISSION_PRICE, STARMETAL_PRICE } from "@/meta/economy";
import { availableCount, bestFound, canCombine, holdersOf, mergeCostFor, unitsLosingFuel, type FoundGear } from "@/meta/inventory";
import { smithMods } from "@/meta/smith";
import type { PlayerSave } from "@/state/persistence";
import { piece, veiledPiece, type ForgeArt } from "./art";
import type { Fit } from "./layout";
import { forgeOdds, runOdds } from "./odds";

const names = (ids: string[]) => ids.map((id) => getUnitDef(id).name).join(", ");
/** Panels are this wide, or as wide as a phone allows. */
const PANEL_W = 183;
const PAD = 9;

// --- shared pieces ----------------------------------------------------------

/** The face of a two-line button, and of the two services under the forge. */
export function ServiceFace({ w, label, n, kind, anvil, coin = "gold", gold = "" }: {
  w: number; label: string; n: string; kind: ButtonKind; anvil?: boolean; coin?: Price["kind"] | null;
  /** Gold on top of a price in another coin. */
  gold?: string;
}) {
  const price = !coin ? n : gold ? [{ n, kind: coin }, { n: gold, kind: "gold" as const }] : { n, kind: coin };
  return <PixelCanvas w={w} h={26} deps={[label, n, kind, coin, gold]} draw={(g) => tallButton(g, 0, 0, w, 25, label, kind, price, anvil ? ICONS.anvil : undefined)} />;
}
function Small({ x, y, w, h = 19, label, say, kind = "iron", className = "", disabled, onTap }: {
  x: number; y: number; w: number; h?: number; label: string; say: string; kind?: ButtonKind; className?: string; disabled?: boolean; onTap: () => void;
}) {
  const face = disabled ? "off" : kind;
  return (
    <Tap className={className} x={x} y={y} w={w} h={h} label={say} disabled={disabled} onTap={onTap}>
      <PixelCanvas w={w} h={h} deps={[label, face]} draw={(g) => button(g, 0, 0, w, h - 1, label, face)} />
    </Tap>
  );
}

function Panel({ w, h, k, name, className = "", edge, deps, draw, onClose, children }: {
  w: number; h: number; k: number; name: string; className?: string; edge: Ink; deps: unknown[]; draw: (g: Ctx) => void; onClose: () => void; children: ReactNode;
}) {
  return (
    <div className="smith-detail-overlay px-overlay" onClick={onClose}>
      <div className={`px-panel ${className}`} role="dialog" aria-label={name} onClick={(e) => e.stopPropagation()} style={{ width: w * k, height: h * k }}>
        <PixelCanvas
          w={w} h={h} deps={deps}
          draw={(g) => {
            rect(g, 0, 0, w, h, "k");
            rect(g, 1, 1, w - 2, h - 2, edge);
            plate(g, 2, 2, w - 4, h - 4, "a", "c", "K");
            nails(g, 6, 4, w - 12, 12);
            draw(g);
          }}
        />
        {children}
      </div>
    </div>
  );
}

const LINE = 10;
const write = (g: Ctx, lines: string[], x: number, y: number, c: Ink) => lines.forEach((l, i) => text(g, l, x, y + i * LINE, c, { shadow: "K" }));
/** A list of effects with a stud before each: its height, and drawing it. */
const listH = (items: string[][]) => items.reduce((n, l) => n + l.length * LINE + 2, 0);
function list(g: Ctx, items: string[][], x: number, y: number, c: Ink): void {
  for (const l of items) {
    rect(g, x + 1, y + 2, 3, 3, c);
    write(g, l, x + 9, y, c);
    y += l.length * LINE + 2;
  }
}
/** A warning's red-edged note: its height, and drawing it. */
const noteH = (lines: string[]) => (lines.length ? lines.length * LINE + 9 : 0);
function note(g: Ctx, lines: string[], w: number, y: number): void {
  if (!lines.length) return;
  rect(g, PAD - 1, y, w - 2 * PAD + 2, lines.length * LINE + 5, "k");
  rect(g, PAD, y + 1, 2, lines.length * LINE + 3, "f");
  rect(g, PAD + 2, y + 1, w - 2 * PAD - 2, lines.length * LINE + 3, "o");
  write(g, lines, PAD + 7, y + 4, "F");
}

// --- a piece's details ------------------------------------------------------

const TEXT_X = 62;

interface Offer {
  ok: boolean;
  label: string;
  price: string;
  coin: Price["kind"] | null;
  /** The gold on top of the shards, if it takes both. */
  gold: string;
}
/** What the Forge button says and asks for this stack. */
export function forgeOffer(save: PlayerSave, key: string): Offer {
  // What THIS player pays: nothing for the pair the smith gave away.
  const cost = mergeCostFor(save, key);
  const check = canCombine(save, key);
  const shards = (cost?.shards ?? 0) > 0;
  const coin = shards ? "gem" : "gold";
  const price = cost ? amount(shards ? cost.shards : cost.gold) : "";
  const gold = cost && shards && cost.gold > 0 ? amount(cost.gold) : "";
  if (check.ok) return cost && cost.gold === 0 && cost.shards === 0 ? { ok: true, label: "FORGE 2 \u2192 1", price: "Free", coin: null, gold } : { ok: true, label: "FORGE 2 \u2192 1", price, coin, gold };
  if (check.reason === "copies") return { ok: false, label: "NEED 2 COPIES", price, coin, gold };
  if (check.reason === "gold") return { ok: false, label: "NOT ENOUGH GOLD", price, coin, gold };
  if (check.reason === "shards") return { ok: false, label: "NOT ENOUGH SHARDS", price, coin, gold };
  return { ok: false, label: "FULLY UPGRADED", price: "", coin: null, gold };
}

const inWords = (o: Offer): string => `${o.price}${o.coin === "gem" ? " shards" : o.coin ? " gold" : ""}${o.gold ? ` and ${o.gold} gold` : ""}`;

export function DetailPanel({ itemKey, save, busy, art, k, onForge, onMend, onSalvage, onBuy, onClose }: {
  itemKey: string; save: PlayerSave;
  /** He is on another job, and takes one at a time. */
  busy: boolean;
  art: ForgeArt | null; k: number; onForge: (starmetal: boolean) => void; onMend: () => void; onSalvage: () => void; onBuy: () => void; onClose: () => void;
}) {
  const [star, setStar] = useState(false);
  const it = parseItemKey(itemKey)!;
  const q = RARITY_INK[it.quality];
  const next = nextItemKey(itemKey);
  const up = next ? parseItemKey(next)! : null;
  const offer = busy ? { ...forgeOffer(save, itemKey), ok: false, label: "HE'S AT WORK" } : forgeOffer(save, itemKey);
  // Only work that makes a legendary piece has any use for Starmetal.
  const grand = takesStarmetal(itemKey);
  const held = save.starmetal;
  const using = star && held > 0;
  const odds = forgeOdds(save, itemKey, using);
  const losing = offer.ok ? unitsLosingFuel(save, itemKey) : [];
  const melt = canSalvage(save, itemKey);
  const allWorn = !melt.ok && melt.reason === "equipped";
  const worth = salvageValue(itemKey);
  const holders = holdersOf(save.loadouts, itemKey);
  // A copy that cracked down to here, once he knows how to mend one.
  const cracks = smithMods(save.smith).mends ? crackedCopies(save, itemKey) : 0;
  const mendFee = mendPrice(save, itemKey);
  const mendable = canMend(save, itemKey).ok && !busy;

  const W = PANEL_W;
  const inner = W - 2 * PAD;
  const side = W - TEXT_X - 8;
  const title = wrapText(it.line.name, side, "bold");
  const have = `Owned \u00d7${save.items[itemKey]} \u00b7 ${availableCount(save.items, save.loadouts, itemKey)} free`;
  const worn = holders.length ? `Worn by ${names(holders)}` : "";
  const counts = [...wrapText(have, side), ...wrapText(worn, side)];
  const relic = it.line.dungeonId ? "Dungeon relic" : "";
  const effects = describeItemKey(itemKey);
  const nextEffects = next ? describeItemKey(next) : [];
  const desc = wrapText(it.line.desc, inner);
  const does = effects.map((e) => wrapText(e, inner - 10));
  const will = nextEffects.map((e) => wrapText(e, inner - 18));
  const risk = odds ? wrapText(odds.text, inner - 8) : [];
  const care = losing.length ? `Uses gear equipped on ${names(losing)}. ${getUnitDef(losing[0]).name} keeps the upgraded item.` : "";
  const careLines = care ? wrapText(care, inner - 10) : [];
  const stuck = allWorn ? wrapText("Every copy is equipped. Unequip one to salvage it.", inner - 10) : [];

  const tierY = 11 + title.length * LINE + 2;
  const countsY = tierY + LINE + (relic ? LINE : 0);
  const descY = Math.max(62, countsY + counts.length * LINE + 5);
  const doesY = descY + desc.length * LINE + 5;
  const nextY = doesY + listH(does) + 5;
  const riskY = nextY + 15 + listH(will) + 3;
  const nextH = next ? 15 + listH(will) + 5 + risk.length * LINE : 14;
  const careY = nextY + nextH + 6;
  const stuckY = careY + noteH(careLines);
  const starY = stuckY + noteH(stuck);
  const mendY = starY + (grand ? 28 : 0);
  const goY = mendY + (cracks > 0 ? 28 : 0);
  const meltY = goY + (next ? 29 : 0);
  const h = meltY + 26 + 8;

  return (
    <Panel
      w={W} h={h} k={k} name={`${it.line.name} details`} className="smith-detail" edge={q.c} onClose={onClose}
      deps={[art, itemKey, have, worn, care, allWorn, odds?.text]}
      draw={(g) => {
        rarityFrame(g, 8, 9, 48, 48, it.quality);
        clipped(g, 11, 12, 42, 42, () => piece(g, art, it.lineId, 32, 47));
        stars(g, 32, 50, it.star);
        title.forEach((l, i) => text(g, l, TEXT_X, 11 + i * LINE, "D", { face: "bold", shadow: "K" }));
        const tw = text(g, q.name, TEXT_X, tierY, q.c, { shadow: "K" });
        stars(g, TEXT_X + tw + 5 + ((it.star * 6 - 1) >> 1), tierY + 2, it.star);
        if (relic) text(g, relic, TEXT_X, tierY + LINE, "E", { shadow: "K" });
        write(g, counts, TEXT_X, countsY, "B");
        write(g, desc, PAD, descY, "C");
        list(g, does, PAD, doesY, "l");
        rect(g, PAD - 1, nextY - 1, inner + 2, nextH + 1, "k");
        rect(g, PAD, nextY, inner, nextH - 1, "1");
        rect(g, PAD, nextY, inner, 1, "K");
        if (up) {
          const n = RARITY_INK[up.quality];
          const a = text(g, "Next:", PAD + 4, nextY + 4, "B", { shadow: "k" });
          const b = text(g, n.name, PAD + 4 + a + 4, nextY + 4, n.c, { shadow: "k" });
          stars(g, PAD + 4 + a + 4 + b + 5 + ((up.star * 6 - 1) >> 1), nextY + 6, up.star);
          list(g, will, PAD + 4, nextY + 16, "t");
          rect(g, PAD + 3, riskY - 2, inner - 6, 1, "3");
          write(g, risk, PAD + 4, riskY + 1, odds && odds.chance === 0 ? "l" : "E");
        } else {
          const t = "Fully upgraded";
          const x = (W - textWidth(t) - 24) >> 1;
          text(g, t, x, nextY + 3, "H", { shadow: "k" });
          stars(g, x + textWidth(t) + 15, nextY + 5, 3);
        }
        note(g, careLines, W, careY);
        note(g, stuck, W, stuckY);
      }}
    >
      <div className="px-sr">
        <p>{it.line.name}, {QUALITY_LABEL[it.quality]} {it.star} of 3 stars. {relic}</p>
        <p>{it.line.desc}</p>
        <ul>{effects.map((e) => <li key={e}>{e}</li>)}</ul>
        {up && <p>Next: {QUALITY_LABEL[up.quality]} {up.star} of 3 stars</p>}
        <ul>{nextEffects.map((e) => <li key={e}>{e}</li>)}</ul>
        <p>{odds?.text}</p>
        <p>{care}</p>
      </div>
      <Box className="smith-detail-counts px-label" x={TEXT_X - 2} y={countsY - 2} w={side + 4} h={counts.length * LINE + 2}>
        <span className="px-sr">{have}. {worn}</span>
      </Box>
      {grand && (
        <Tap
          className="smith-star-btn" x={PAD - 1} y={starY} w={inner - 56} h={26} disabled={held < 1 || busy} pressed={using} onTap={() => setStar(!star)}
          label={held < 1 ? "Add Starmetal: you have none" : `Add Starmetal so it can't fail, you have ${amount(held)}`}
        >
          <ServiceFace w={inner - 56} label={using ? "STARMETAL IN" : "ADD STARMETAL"} n={held < 1 ? "you have none" : `${amount(using ? held - 1 : held)} left`} kind={held < 1 || busy ? "off" : using ? "gold" : "iron"} coin="star" />
        </Tap>
      )}
      {grand && (
        <Tap
          className="smith-star-buy" x={PAD + inner - 54} y={starY} w={55} h={26} disabled={save.soulShards < STARMETAL_PRICE} onTap={onBuy}
          label={`Buy one Starmetal for ${amount(STARMETAL_PRICE)} Soul Shards`}
        >
          <ServiceFace w={55} label="BUY 1" n={amount(STARMETAL_PRICE)} kind={save.soulShards < STARMETAL_PRICE ? "off" : "iron"} coin="gem" />
        </Tap>
      )}
      {cracks > 0 && (
        <Tap
          className="smith-mend-btn" x={PAD - 1} y={mendY} w={inner + 2} h={26} disabled={!mendable} onTap={onMend}
          label={`Mend one cracked copy for ${amount(mendFee)} gold, ${cracks} cracked`}
        >
          <ServiceFace w={inner + 2} label={cracks > 1 ? `MEND 1 OF ${cracks} CRACKED` : "MEND THE CRACK"} n={amount(mendFee)} kind={mendable ? "iron" : "off"} />
        </Tap>
      )}
      {next && (
        <Tap
          className="smith-forge-btn" x={PAD - 1} y={goY} w={inner + 2} h={26} disabled={!offer.ok} onTap={() => onForge(using)}
          label={busy ? "The smith is at work" : offer.ok ? `Forge 2 into 1, ${inWords(offer)}` : `${offer.label.toLowerCase()}, costs ${inWords(offer)}`}
        >
          <ServiceFace w={inner + 2} label={offer.label} n={offer.price} kind={offer.ok ? "ember" : "off"} coin={offer.coin} gold={offer.gold} anvil />
        </Tap>
      )}
      <Small x={PAD - 1} y={meltY} w={58} h={26} label="CLOSE" say="Close" onTap={onClose} />
      <Tap
        className="smith-salvage-btn" x={PAD + 60} y={meltY} w={inner - 59} h={26} disabled={!melt.ok || busy} onTap={onSalvage}
        label={melt.ok ? `Salvage 1 for ${worth} gold` : allWorn ? "All copies equipped, unequip one first" : "Salvage"}
      >
        <ServiceFace w={inner - 59} label={allWorn ? "ALL EQUIPPED" : "SALVAGE 1"} n={worth === null ? "" : `+${amount(worth)}`} kind={melt.ok && !busy ? "gold" : "off"} />
      </Tap>
    </Panel>
  );
}

// --- the commission book ----------------------------------------------------

const SLOTS: [ItemSlot, string][] = [["weapon", "Weapons"], ["armor", "Armor"], ["trinket", "Trinkets"]];
const PATTERNS = SLOTS.flatMap(([slot]) => BASE_LINES_BY_SLOT[slot]);
const PATTERN = { w: 32, h: 33 };
const SHELF = PATTERN.h + 1;
const fresh = (lineId: string) => makeItemKey(lineId, COMMISSION_QUALITY, COMMISSION_STAR);
/** The words under the patterns for each one, so the panel never changes size. */
const blurb = (lineId: string, w: number) => ({
  desc: wrapText(ITEM_LINES[lineId].desc, w),
  stats: wrapText(describeItemKey(fresh(lineId)).join(" \u00b7 "), w),
});

/** How many of a pattern there are already: just as he forges them, and further up. */
export function stock(items: Record<string, number>, lineId: string): { same: number; better: number } {
  const same = items[fresh(lineId)] ?? 0;
  const all = Object.entries(items).reduce((n, [key, k]) => n + (parseItemKey(key)?.lineId === lineId ? k : 0), 0);
  return { same, better: all - same };
}
export const stockWords = ({ same, better }: { same: number; better: number }): string => {
  if (!same) return better ? `Owned \u00d7${better} \u00b7 ${better > 1 ? "all " : ""}upgraded` : "None in your bag now";
  return `Owned \u00d7${same}${better ? ` \u00b7 ${better} more upgraded` : ""}`;
};

/** Where everything in the book goes. The patterns stand under their kinds, or
 *  all together in a window too short for the headings. */
export function commissionLayout(fit: Fit) {
  // A window with the width for it gets a wider book instead of a taller one.
  const W = fit.view > PANEL_W + 40 ? Math.min(340, fit.view - 14) : PANEL_W;
  const inner = W - 2 * PAD;
  const per = Math.min(8, Math.floor((inner + 1) / (PATTERN.w + 1)));
  const pitch = Math.min(PATTERN.w + 4, (inner - PATTERN.w) / (per - 1));
  const intro = wrapText(`Any basic piece you have found, ${QUALITY_LABEL[COMMISSION_QUALITY]}, one star. Never fails. Relics come only from bosses.`, inner);
  const all = PATTERNS.map((l) => blurb(l, inner - 8));
  const wordsH = 14 + LINE + Math.max(...all.map((b) => b.desc.length + b.stats.length)) * LINE + 5;
  const plan = (kinds: { name: string; lines: readonly string[] }[]) => {
    const head = kinds.length > 1 ? 10 : 0;
    let y = 24 + intro.length * LINE + 3;
    const shelves = kinds.map((k) => {
      const at = { ...k, top: y, grid: y + head, h: Math.ceil(k.lines.length / per) * SHELF };
      y = at.grid + at.h + 3;
      return at;
    });
    const buyY = y + wordsH + (head ? 4 : 1);
    return { W, inner, per, pitch, intro, shelves, wordsY: y, wordsH, buyY, h: buyY + 22 + 26 + 8 };
  };
  const roomy = plan(SLOTS.map(([slot, name]) => ({ name, lines: BASE_LINES_BY_SLOT[slot] })));
  return roomy.h <= fit.rows - 4 ? roomy : plan([{ name: "Patterns", lines: PATTERNS }]);
}

export function CommissionPanel({ pick, qty, max, gold, items, found, art, fit, onClose, onPick, onQty, onCommit }: {
  pick: string | null; qty: number; max: number; gold: number; items: Record<string, number>; found: FoundGear; art: ForgeArt | null; fit: Fit;
  onClose: () => void; onPick: (lineId: string) => void; onQty: (n: number) => void; onCommit: () => void;
}) {
  const { W, inner, per, pitch, intro, shelves, wordsY, wordsH, buyY, h } = commissionLayout(fit);
  const words = pick ? blurb(pick, inner - 8) : null;
  const price = COMMISSION_PRICE * qty;
  const cant = !pick || gold < price;
  const known = (lineId: string) => bestFound({ items, found }, lineId) >= 0;
  const maxed = qty >= max;

  return (
    <Panel
      w={W} h={h} k={fit.k} name="Commission the smith" className="smith-commission" edge="h" onClose={onClose} deps={[pick, shelves.length]}
      draw={(g) => {
        text(g, "COMMISSION THE SMITH", W >> 1, 11, "H", { face: "bold", align: "center", shadow: "K" });
        write(g, intro, PAD, 24, "B");
        if (shelves.length > 1) shelves.forEach((s) => text(g, s.name, PAD, s.top, "C", { shadow: "K" }));
        rect(g, PAD - 1, wordsY, inner + 2, wordsH, "k");
        rect(g, PAD, wordsY + 1, inner, wordsH - 2, "1");
        if (pick && words) {
          text(g, ITEM_LINES[pick].name, PAD + 4, wordsY + 4, "D", { face: "bold", shadow: "k" });
          text(g, stockWords(stock(items, pick)), PAD + 4, wordsY + 15, "H", { shadow: "k" });
          write(g, words.desc, PAD + 4, wordsY + 15 + LINE, "B");
          write(g, words.stats, PAD + 4, wordsY + 15 + (1 + words.desc.length) * LINE, "l");
        } else write(g, wrapText(PATTERNS.some(known) ? "Pick a piece to see what it does. The dark ones you have yet to find." : "You have found no basic piece yet. Once you have, he can make you more of it.", inner - 8), PAD + 4, wordsY + 4, "B");
      }}
    >
      <p className="px-sr">{intro.join(" ")}</p>
      {shelves.map((s) => (
        <Box key={s.name} className="smith-shelf" x={PAD} y={s.grid} w={inner} h={s.h}>
          <h3 className="px-sr">{s.name}</h3>
          {s.lines.map((lineId, i) => (
            <Tap
              key={lineId} className="smith-com-pick" x={Math.floor((i % per) * pitch)} y={Math.floor(i / per) * SHELF} w={PATTERN.w} h={PATTERN.h} disabled={!known(lineId)}
              label={known(lineId) ? `${ITEM_LINES[lineId].name}. ${stockWords(stock(items, lineId))}` : "A piece you have not found yet"} title={known(lineId) ? ITEM_LINES[lineId].name : "Not found yet"} pressed={pick === lineId} onTap={() => onPick(lineId)}
            >
              <PixelCanvas
                w={PATTERN.w} h={PATTERN.h} deps={[art, pick === lineId, items, found]}
                draw={(g) => {
                  if (!known(lineId)) {
                    darkFrame(g, 0, 0, PATTERN.w, PATTERN.h);
                    return clipped(g, 2, 2, PATTERN.w - 4, PATTERN.h - 4, () => veiledPiece(g, art, lineId, PATTERN.w / 2, 29, "small"));
                  }
                  rarityFrame(g, 0, 0, PATTERN.w, PATTERN.h, COMMISSION_QUALITY);
                  clipped(g, 2, 2, PATTERN.w - 4, PATTERN.h - 4, () => piece(g, art, lineId, PATTERN.w / 2, 29, "small"));
                  const { same } = stock(items, lineId);
                  if (same) text(g, `\u00d7${same}`, PATTERN.w - 3, 3, "D", { align: "right", outline: "k" });
                  if (pick !== lineId) return;
                  for (const d of [0, 1]) {
                    rect(g, d, d, PATTERN.w - 2 * d, 1, "F");
                    rect(g, d, PATTERN.h - 1 - d, PATTERN.w - 2 * d, 1, "F");
                    rect(g, d, d, 1, PATTERN.h - 2 * d, "F");
                    rect(g, PATTERN.w - 1 - d, d, 1, PATTERN.h - 2 * d, "F");
                  }
                }}
              />
            </Tap>
          ))}
        </Box>
      ))}
      {words && <p className="px-sr" role="status">{ITEM_LINES[pick!].name}. {stockWords(stock(items, pick!))}. {words.desc.join(" ")} {words.stats.join(" ")}</p>}
      <Small x={PAD - 1} y={buyY} w={52} label="CLOSE" say="Close" onTap={onClose} />
      <Box className="smith-com-qty" x={W - PAD + 1 - 106} y={buyY} w={106} h={19}>
        <Small x={0} y={0} w={20} label={"\u2212"} say="One fewer" disabled={qty <= 1} onTap={() => onQty(qty - 1)} />
        <Box x={20} y={0} w={31} h={19}>
          <PixelCanvas w={31} h={19} deps={[qty]} draw={(g) => text(g, `\u00d7${qty}`, 16, 6, "D", { face: "bold", align: "center", shadow: "K" })} />
          <span className="px-sr" aria-live="polite">{qty}</span>
        </Box>
        <Small x={51} y={0} w={20} label="+" say="One more" disabled={maxed} onTap={() => onQty(qty + 1)} />
        <Small x={73} y={0} w={33} label="MAX" say="As many as I can afford" disabled={maxed} onTap={() => onQty(max)} />
      </Box>
      <Tap
        className="smith-com-commit" x={PAD - 1} y={buyY + 22} w={inner + 2} h={26} disabled={cant} onTap={onCommit}
        label={`Commission ${qty}${pick ? ` ${ITEM_LINES[pick].name}` : ""} for ${amount(price)} gold`}
      >
        <ServiceFace w={inner + 2} label={qty > 1 ? `COMMISSION \u00d7${qty}` : "COMMISSION"} n={amount(price)} kind={cant ? "off" : "ember"} anvil />
      </Tap>
    </Panel>
  );
}

// --- questions --------------------------------------------------------------

function AskPanel({ name, title, words, care, cancel, go, k, onClose, onGo }: {
  name: string; title: string; words: string; care: string; cancel: string;
  go: { className: string; label: string; say: string; price: Price; ok: boolean; anvil?: boolean };
  k: number; onClose: () => void; onGo: () => void;
}) {
  const W = PANEL_W;
  const inner = W - 2 * PAD;
  const lines = wrapText(words, inner);
  const careLines = care ? wrapText(care, inner - 10) : [];
  const careY = 26 + lines.length * LINE + 5;
  const goY = careY + noteH(careLines) + 1;
  return (
    <Panel
      w={W} h={goY + 26 + 8} k={k} name={name} className="smith-confirm" edge="f" onClose={onClose} deps={[words, care]}
      draw={(g) => {
        text(g, title, W >> 1, 11, "H", { face: "bold", align: "center", shadow: "K" });
        write(g, lines, PAD, 26, "C");
        note(g, careLines, W, careY);
      }}
    >
      <p className="px-sr">{words} {care}</p>
      <Small x={PAD - 1} y={goY} w={58} h={26} label={cancel} say="Cancel" onTap={onClose} />
      <Tap className={go.className} x={PAD + 60} y={goY} w={inner - 59} h={26} label={go.say} disabled={!go.ok} onTap={onGo}>
        <ServiceFace w={inner - 59} label={go.label} n={go.price.n} coin={go.price.kind} kind={go.ok ? "ember" : "off"} anvil={go.anvil} />
      </Tap>
    </Panel>
  );
}

export function ConfirmPanel({ plan, save, k, onClose, onGo }: { plan: ForgeAllPlan; save: PlayerSave; k: number; onClose: () => void; onGo: () => void }) {
  const n = plan.steps.length;
  const cost = amount(plan.totalGold);
  return (
    <AskPanel
      name="Forge everything" title="FORGE EVERYTHING?" k={k} cancel="CANCEL" onClose={onClose} onGo={onGo}
      words={`${n} merge${n === 1 ? "" : "s"} for ${cost} gold. ${runOdds(save, plan)} Shard-fee work (legendary tier) is left for your own hand.`}
      care={plan.touchesEquipped ? "Uses gear your units are wearing. Upgrades stay equipped where possible." : ""}
      go={{ className: "smith-all-go", label: "FORGE ALL", say: `Forge all for ${cost} gold`, price: { n: cost, kind: "gold" }, ok: true, anvil: true }}
    />
  );
}

export function BuyPanel({ shards, k, onClose, onGo }: { shards: number; k: number; onClose: () => void; onGo: () => void }) {
  const cost = amount(STARMETAL_PRICE);
  return (
    <AskPanel
      name="Buy Starmetal" title="BUY STARMETAL?" k={k} cancel="CANCEL" onClose={onClose} onGo={onGo}
      words={`A glowing lump of metal from a fallen star. Melt one into the forge and a Legendary piece can't fail. Dungeon bosses carry one, very rarely.`}
      care={`This spends ${cost} of your ${amount(shards)} Soul Shards.`}
      go={{ className: "smith-star-go", label: "BUY 1", say: `Buy one Starmetal for ${cost} Soul Shards`, price: { n: cost, kind: "gem" }, ok: shards >= STARMETAL_PRICE }}
    />
  );
}
