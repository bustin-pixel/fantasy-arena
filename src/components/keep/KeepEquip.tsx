// ============================================================================
// Equipping from the Bag: the piece in hand on a banner that
// stays put, and every unit the player owns under it, with what each would take
// off and what would change.
// ============================================================================

import { wornRarity } from "@/assets/wardrobe";
import { useRef } from "react";
import { describeItemKey, parseItemKey, type ItemKey, type ItemQuality } from "@/data/items";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { equipDelta } from "@/meta/armoury";
import { availableCount, holdersOf } from "@/meta/inventory";
import type { ItemLoadout, ItemLoadouts } from "@/types";
import { button, clipped, icon, nails, plate, RARITY_INK, rarityFrame, rect, stars, stoneWall, text, textWidth, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePieces } from "@/components/forge/art";
import { boxed, drawStarred, LINE, lines, MARK, starred, warbandTag, type Starred } from "./panelArt";
import { equipFit } from "./panelFit";
import { usePage } from "./parts";
import { drawUnit } from "./sprites";
import { wornPlate } from "./ui";

interface EquipProps {
  itemKey: ItemKey;
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  /** Owned units to list, in display order. */
  units: string[];
  /** The active warband (rows get a "Warband" tag). */
  deck: string[];
  levelOf: (defId: string) => number;
  /** The row that just received the item (a brief green ring). */
  flash: string | null;
  onGive: (defId: string) => void;
  onDone: () => void;
}

export function KeepEquip({ itemKey, items, loadouts, units, deck, levelOf, flash, onGive, onDone }: EquipProps) {
  const rootRef = useRef<HTMLDivElement>(null);
  const page = usePage(rootRef);
  const pieces = usePieces();
  const epoch = useSpriteEpoch();
  const p = parseItemKey(itemKey);
  if (!p) return null;
  const { cols, tall } = page;
  const slot = p.line.slot;
  const free = availableCount(items, loadouts, itemKey);
  const moving = free <= 0;
  const fit = equipFit(page);
  const top = bannerPlan(itemKey, moving ? holdersOf(loadouts, itemKey) : null, fit.w);
  const words = moving ? "Every copy is being worn. Tap a unit to move it there." : `Tap a unit to give it this ${slot}.`;
  const hint = wrapText(words, fit.w - 12);

  // Rows beside each other are as tall as the tallest of them.
  const plans = units.map((d) => rowPlan(d, itemKey, levelOf(d), loadouts[d], fit.row));
  const rows: { y: number; h: number }[] = [];
  let y = 6 + hint.length * LINE + 3;
  for (let i = 0; i < plans.length; i += fit.per) {
    const h = Math.max(...plans.slice(i, i + fit.per).map((r) => r.h));
    rows.push({ y, h });
    y += h + 2;
  }

  return (
    <div className="screen px-screen keep-page armoury" ref={rootRef}>
      <h1 className="px-sr">{`${moving ? "Moving" : "Equipping"} ${p.line.name}`}</h1>
      <div className="keep-wall">
        <Box x={0} y={0} w={cols} h={tall}>
          <PixelCanvas w={cols} h={tall} deps={[]} draw={(g) => stoneWall(g, 0, 0, cols, tall, 11)} />
        </Box>
      </div>
      <div className="keep-stage pinned" style={{ height: `calc(${top.h} * var(--u))` }}>
        <Box className="px-label" x={0} y={0} w={cols} h={top.h + 2}>
          <PixelCanvas
            w={cols} h={top.h + 2} deps={[pieces, itemKey, moving, top.h, top.small.join(), free, fit.x]}
            draw={(g) => {
              wornPlate(g, -2, -2, cols + 4, top.h + 4);
              nails(g, 4, top.h - 3, cols - 6, 12);
              boxed(g, pieces, itemKey, fit.x + 4, 5, 48, 50, 38, "full");
              stars(g, fit.x + 28, 46, p.star);
              const tx = fit.x + BANNER_X;
              lines(g, top.small, tx, 5, "C");
              drawStarred(g, top.name, tx, top.nameY, RARITY_INK[p.quality].c);
              for (const e of top.effects) lines(g, e.L, tx, e.y, "l", "narrow", 8);
              if (!moving) text(g, `${free} left`, fit.x + fit.w - 23, 25, "F", { align: "center", shadow: "K" });
            }}
          />
          <p className="px-sr">{`${top.small.join(" ")}. ${p.quality}, ${p.star} star. ${describeItemKey(itemKey).join(". ")}. ${moving ? "" : `${free} left`}`}</p>
        </Box>
        <Tap className="armoury-hold-done keep-act" x={fit.x + fit.w - 42} y={4} w={38} h={18} label="Done" onTap={onDone}>
          <PixelCanvas w={38} h={18} deps={[]} draw={(g) => button(g, 0, 0, 38, 17, "DONE", "ember")} />
        </Tap>
      </div>
      <div className="keep-under" style={{ height: `calc(${y + 8} * var(--u))` }}>
        <Box className="px-label" x={0} y={6} w={cols} h={hint.length * LINE}>
          <PixelCanvas w={cols} h={hint.length * LINE} deps={[words, fit.x, fit.w]} draw={(g) => hint.forEach((l, i) => text(g, l, fit.x + (fit.w >> 1), i * LINE, "D", { align: "center", shadow: "k" }))} />
          <p className="px-sr">{words}</p>
        </Box>
        {units.map((d, i) => {
          const plan = plans[i];
          const { y: at, h } = rows[Math.floor(i / fit.per)];
          const worn = plan.worn;
          const go = worn ? "Wearing" : moving ? "Move here" : loadouts[d]?.[slot] ? "Swap" : "Equip";
          return (
            <Tap
              key={d} className={`armoury-urow${worn ? " worn" : ""}${flash === d ? " just" : ""}`} x={fit.x + 3 + (i % fit.per) * (fit.row + 3)} y={at} w={fit.row} h={h}
              label={`${getUnitDef(d).name}, level ${levelOf(d)}. ${plan.say}. ${go}`} disabled={worn} onTap={() => onGive(d)}
            >
              <PixelCanvas w={fit.row} h={h + 1} deps={[itemKey, plan.say, moving, deck.includes(d), levelOf(d), epoch]} draw={(g) => drawRow(g, d, fit.row, h, plan, levelOf(d), deck.includes(d), go)} />
            </Tap>
          );
        })}
      </div>
    </div>
  );
}

// --- the piece in hand ------------------------------------------------------

const BANNER_X = 57;
export interface BannerPlan {
  small: string[];
  name: Starred;
  nameY: number;
  effects: { y: number; L: string[] }[];
  h: number;
}
/** What the banner says, `w` columns wide. `wearers` when every copy is worn. */
export function bannerPlan(key: ItemKey, wearers: string[] | null, w: number): BannerPlan {
  const p = parseItemKey(key)!;
  // Beside Done, and under it.
  const near = w - BANNER_X - 46;
  const far = w - BANNER_X - 5;
  const small = wrapText(wearers ? `Moving \u00b7 worn by ${wearers.map((d) => getUnitDef(d).name).join(", ")}` : `Equipping \u00b7 ${p.line.slot}`, near);
  const fits = textWidth(p.line.name) + 3 + p.star * 6 <= near;
  const nameY = 5 + small.length * LINE;
  const name = starred(p.line.name, p.star, near, fits ? "body" : "narrow");
  let y = nameY + name.L.length * LINE + 1;
  const effects = describeItemKey(key).map((e) => {
    const at = { y, L: wrapText(e, y < 32 ? near : far, "narrow") };
    y += at.L.length * 8;
    return at;
  });
  return { small, name, nameY, effects, h: Math.max(61, y + 5) };
}

// --- a unit -----------------------------------------------------------------

const ROW_X = 49;
/** Columns from its button to the right edge, and before the button. */
export const ROW_END = 45;
const CLEAR = 3;
export interface RowPlan {
  worn: boolean;
  /** What it has on there now, and whether that comes off. */
  now: (Starred & { quality: ItemQuality }) | null;
  empty: string;
  change: { L: string[]; down: boolean };
  say: string;
  h: number;
}
export function rowPlan(id: string, key: ItemKey, level: number, loadout: ItemLoadout | undefined, w: number): RowPlan {
  const slot = parseItemKey(key)!.line.slot;
  const has = loadout?.[slot];
  const cur = has ? parseItemKey(has) : null;
  const worn = has === key;
  const room = w - ROW_X - ROW_END - CLEAR;
  const now = cur && { ...starred(cur.line.name, cur.star, room, "narrow"), quality: cur.quality };
  const delta = equipDelta(id, level, loadout, key);
  const all = delta.text || describeItemKey(key, level)[0] || "";
  // One change to a line when they don't fit side by side.
  const L = worn ? [] : textWidth(all, "narrow") <= room ? [all] : (delta.text ? all.split(" \u00b7 ") : [all]).flatMap((s) => wrapText(s, room, "narrow"));
  const n = (now ? now.L.length + (worn ? 0 : 1) : 1) + L.length;
  const say = `${cur ? `${cur.line.name}${worn ? "" : " will come off"}` : `Empty ${slot} slot`}${worn ? "" : `. ${all}`}`;
  return { worn, now, empty: `Empty ${slot} slot`, change: { L, down: delta.down }, say, h: Math.max(53, 14 + n * LINE + 3) };
}

const LEVEL_GAP = 5;
/** Columns its name and level take. They have the top line to themselves: the
 *  Warband label stands under it. */
export const nameWidth = (name: string, level: number) => ROW_X + textWidth(name, "bold") + LEVEL_GAP + textWidth(`Lv ${level}`, "narrow");

function drawRow(g: Ctx, id: string, w: number, h: number, { worn, now, empty, change }: RowPlan, level: number, inDeck: boolean, go: string): void {
  const def = getUnitDef(id);
  rect(g, 1, h, w - 2, 1, "K");
  plate(g, 0, 0, w, h, worn ? "1" : "a", worn ? "3" : "c", "K");
  rarityFrame(g, 3, 3, 42, 47, wornRarity(id));
  clipped(g, 5, 5, 38, 43, () => drawUnit(g, id, 24, 58, 0, { boxed: true }));

  const named = text(g, def.name, ROW_X, 4, "D", { face: "bold", shadow: "K" });
  text(g, `Lv ${level}`, ROW_X + named + LEVEL_GAP, 4, "H", { face: "narrow", shadow: "K" });
  let y = 14;
  if (now) {
    drawStarred(g, now, ROW_X, y, RARITY_INK[now.quality].c);
    y += now.L.length * LINE;
    if (!worn) {
      text(g, "will come off", ROW_X, y, "B", { face: "narrow", shadow: "K" });
      y += LINE;
    }
  } else {
    text(g, empty, ROW_X, y, "5", { shadow: "K" });
    y += LINE;
  }
  lines(g, change.L, ROW_X, y, change.down ? "E" : "l", "narrow");

  const bx = w - ROW_END;
  if (inDeck) warbandTag(g, bx + 21, 14);
  if (worn) {
    icon(g, MARK.check, bx + 18, 28);
    text(g, go, bx + 21, 38, "l", { face: "narrow", align: "center" });
  } else if (go === "Move here") {
    button(g, bx, 25, 42, 26, "", "gold");
    text(g, "MOVE", bx + 21, 29, "k", { face: "bold", align: "center" });
    text(g, "HERE", bx + 21, 39, "k", { face: "bold", align: "center" });
  } else button(g, bx, 30, 42, 17, go.toUpperCase(), "gold");
}
