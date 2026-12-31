// ============================================================================
// The bag at the fire: while the band rests between two rooms their gear can be
// changed for the next one. Whose, which of their three slots, and every piece
// that could go there. For phones and tablets: a button in the corner of the
// field opens it. (On a computer a unit's box opens its Info: WarParty.)
// What is worn is the save's, as in the Collection: the next room reads it.
// ============================================================================

import { wornRarity } from "@/assets/wardrobe";
import { useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { describeItemKey, ITEM_SLOTS, parseItemKey, type ItemKey } from "@/data/items";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { bagKeys, shownStats } from "@/meta/armoury";
import { levelFromXp } from "@/meta/leveling";
import { wearable } from "@/meta/unitFacts";
import { useGameState } from "@/state/GameStateContext";
import type { ItemLoadout, ItemLoadouts, ItemSlot } from "@/types";
import { button, dither, icon, plate, RARITY_INK, rarityFrame, rect, stars, text, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePieces, type Pieces } from "@/components/forge/art";
import { TAB_LABEL } from "@/components/keep/KeepBag";
import { pickOrder } from "@/components/keep/KeepUnit";
import { Scroll } from "@/components/keep/Overlay";
import { boxed, capital, LINE, lines, SLOT_MARK } from "@/components/keep/panelArt";
import { iron } from "@/components/keep/sheetArt";
import { drawFace } from "@/components/keep/sprites";
import { knob } from "@/components/keep/ui";
import { WAR_MARK } from "./art";
import { useSize } from "./parts";

/** Rows of a face, of a slot, and of the panel over its list. */
const FACE_H = 24;
const SLOT_H = 34;
const HEAD = 21;
export const LIST_Y = HEAD + FACE_H + 4 + 20 + SLOT_H + 6;
/** Its height where there is room for all of it: it never changes with what is in the
 *  list, or it would jump about under the mouse. */
export const BAG_H = 380;
export const SHEET_W = 183;
const PAD = 6;
/** Columns the list leaves at the panel's sides, and those its rows leave in it. */
export const LIST_IN = 6;
export const ROW_IN = 4;

export const ownsGear = (items: Record<string, number>): boolean => Object.values(items).some((n) => n > 0);

const OPEN_W = 48;
/** Where the speed buttons are during a fight. */
export function WarBagButton({ onOpen }: { onOpen: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  return (
    <div className="war-hud war-news" ref={ref}>
      <Tap
        className="war-press war-bag-open" x={((view + Math.min(view, 195)) >> 1) - 3 - OPEN_W} y={rows - 22} w={OPEN_W} h={20} label="Open the bag"
        onTap={() => {
          playSfx("uiSelect");
          onOpen();
        }}
      >
        <PixelCanvas
          w={OPEN_W} h={20} deps={[]}
          draw={(g) => {
            button(g, 0, 0, OPEN_W, 19, "", "iron");
            icon(g, WAR_MARK.bag, 6, 4);
            text(g, "BAG", 22, 6, "D", { face: "bold", shadow: "k" });
          }}
        />
      </Tap>
    </div>
  );
}

/** Over the battle, until it is closed. */
export function WarBagSheet({ deck, onClose }: { deck: readonly string[]; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const h = Math.min(BAG_H, rows - 8);
  return (
    <div className="war-cover" ref={ref} onClick={onClose}>
      <div className="px-box war-panel war-bag" role="dialog" aria-label="Bag" style={boxStyle({ x: (view - SHEET_W) >> 1, y: (rows - h) >> 1, w: SHEET_W, h })} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={-2} y={-2} w={SHEET_W + 4} h={h + 4}>
          <PixelCanvas w={SHEET_W + 4} h={h + 4} deps={[h]} draw={(g) => {
            iron(g, 2, 2, SHEET_W, h);
            icon(g, WAR_MARK.bag, 2 + PAD + 1, 2 + 4);
            text(g, "Bag", 2 + PAD + 16, 2 + 6, "D", { shadow: "K" });
          }} />
        </Box>
        <Contents deck={deck} x={0} y={0} w={SHEET_W} h={h} />
        <Tap className="war-small" x={SHEET_W - 21} y={3} w={17} h={18} label="Close the bag" onTap={onClose}>
          <PixelCanvas w={17} h={18} deps={[]} draw={(g) => knob(g, 0, 0, 17, "iron", WAR_MARK.close)} />
        </Tap>
      </div>
    </div>
  );
}

/** `n` places of one width side by side in `w` columns. */
export function places(n: number, w: number, most: number, gap: number): { w: number; at: (i: number) => number } {
  const one = Math.min(most, Math.floor((w + gap) / n) - gap);
  const from = (w - (one * n + gap * (n - 1))) >> 1;
  return { w: one, at: (i) => from + i * (one + gap) };
}

function Contents({ deck, x, y, w, h }: { deck: readonly string[]; x: number; y: number; w: number; h: number }) {
  const { save, equipItem, unequipItem } = useGameState();
  const pieces = usePieces();
  const epoch = useSpriteEpoch();
  const { items, loadouts } = save;
  const [{ who, slot, first }, look] = useState<{ who: string; slot: ItemSlot; first?: ItemKey }>(() => ({ who: deck[0], slot: "weapon", first: loadouts[deck[0]]?.weapon }));
  // What the slot held when it was opened stays on top of its list: taken off or
  // swapped, it is one tap from going back on, and no row moves under a finger.
  const open = (who: string, slot: ItemSlot) => {
    playSfx("uiSelect");
    look({ who, slot, first: loadouts[who]?.[slot] });
  };
  const level = levelFromXp(save.unitXp[who] ?? 0);
  const worn = loadouts[who]?.[slot];
  const { hp, dmg } = shownStats(who, level, loadouts[who]);
  const def = getUnitDef(who);
  const inner = w - 2 * PAD;
  const faces = places(deck.length, inner, 40, 2);
  const slots = places(ITEM_SLOTS.length, inner, 50, 3);
  const nameY = HEAD + FACE_H + 4;
  const slotY = nameY + 20;
  const listW = w - LIST_IN;
  const rows = bagRows(items, loadouts, who, slot, level, listW - ROW_IN, first);
  const tall = rows.reduce((n, r) => n + r.h + 1, 0);
  const none = wrapText(`No ${TAB_LABEL[slot].toLowerCase()} free. Chests drop them.`, listW - 12);
  let top = 0;

  return (
    <div className="px-box" style={boxStyle({ x, y, w, h })}>
      <Box className="px-label" x={0} y={0} w={w} h={LIST_Y}>
        <PixelCanvas
          w={w} h={LIST_Y} deps={[who, level, hp, dmg]}
          draw={(g) => {
            text(g, def.name, PAD + 1, nameY, RARITY_INK[wornRarity(who)].c, { shadow: "K" });
            text(g, `Lv ${level}`, w - PAD - 1, nameY, "H", { face: "narrow", align: "right", shadow: "K" });
            const said = text(g, `HP ${hp}`, PAD + 1, nameY + 10, "l", { shadow: "K" });
            text(g, `DMG ${dmg}`, PAD + 1 + said + 8, nameY + 10, "E", { shadow: "K" });
          }}
        />
        <p className="px-sr">{`${def.name}, level ${level}. ${hp} health, ${dmg} damage`}</p>
      </Box>
      {deck.map((id, i) => (
        <Tap key={id} className="war-press war-bag-unit" x={PAD + faces.at(i)} y={HEAD} w={faces.w} h={FACE_H} label={getUnitDef(id).name} title={getUnitDef(id).name} pressed={id === who} onTap={() => open(id, slot)}>
          <PixelCanvas
            w={faces.w} h={FACE_H} deps={[id, id === who, faces.w, epoch]}
            draw={(g) => {
              rarityFrame(g, 1, 1, faces.w - 2, FACE_H - 2, wornRarity(id));
              const size = Math.min(18, faces.w - 4);
              drawFace(g, id, (faces.w - size) >> 1, 3, size, (faces.w - 6 - size) >> 1);
              if (id === who) lit(g, faces.w, FACE_H);
            }}
          />
        </Tap>
      ))}
      {ITEM_SLOTS.map((s, i) => {
        const key = loadouts[who]?.[s];
        const p = key ? parseItemKey(key) : null;
        return (
          <Tap
            key={s} className="war-press war-bag-slot" x={PAD + slots.at(i)} y={slotY} w={slots.w} h={SLOT_H} label={`${capital(s)} slot: ${p ? p.line.name : "empty"}`} title={p ? p.line.name : capital(s)}
            pressed={s === slot} onTap={() => open(who, s)}
          >
            <PixelCanvas w={slots.w} h={SLOT_H} deps={[pieces, key, s === slot, slots.w]} draw={(g) => drawSlot(g, pieces, s, key, slots.w, s === slot)} />
          </Tap>
        );
      })}
      <Box className="px-label" x={LIST_IN >> 1} y={LIST_Y - 2} w={listW} h={h - LIST_Y - 2}>
        <PixelCanvas w={listW} h={h - LIST_Y - 2} deps={[none.join(), rows.length === 0]} draw={(g) => {
          rect(g, 0, 0, listW, h - LIST_Y - 2, "k");
          rect(g, 1, 1, listW - 2, h - LIST_Y - 4, "1");
          if (!rows.length) none.forEach((l, i) => text(g, l, listW >> 1, 12 + i * 10, "B", { align: "center", shadow: "K" }));
        }} />
        {rows.length === 0 && <p className="px-sr">{none.join(" ")}</p>}
      </Box>
      <Scroll x={(LIST_IN >> 1) + 1} y={LIST_Y - 1} w={listW - 2} h={h - LIST_Y - 4} tall={rows.length ? tall : 0} from={`${who} ${slot}`} bar={-1}>
        {rows.map((r) => {
          const y = top;
          top += r.h + 1;
          const on = r.key === worn;
          return (
            <Tap
              key={r.key} className="war-bag-piece" x={0} y={y} w={listW - ROW_IN} h={r.h} pressed={on}
              label={`${r.say}. ${on ? "Worn: tap to take it off" : "Tap to wear it"}`}
              onTap={() => {
                playSfx(on ? "uiUnequip" : "uiEquip");
                if (on) unequipItem(who, slot);
                else equipItem(who, r.key);
              }}
            >
              <PixelCanvas w={listW - ROW_IN} h={r.h} deps={[pieces, r.key, on, r.say, listW]} draw={(g) => drawRow(g, pieces, r, listW - ROW_IN, on)} />
            </Tap>
          );
        })}
      </Scroll>
    </div>
  );
}

/** A gold line round the one that is chosen. */
function lit(g: Ctx, w: number, h: number): void {
  for (const [x, y, a, b] of [[0, 0, w, 1], [0, h - 1, w, 1], [0, 0, 1, h], [w - 1, 0, 1, h]]) rect(g, x, y, a, b, "F");
}

function drawSlot(g: Ctx, pieces: Pieces | null, slot: ItemSlot, key: ItemKey | undefined, w: number, on: boolean): void {
  const p = key ? parseItemKey(key) : null;
  if (key && p) {
    boxed(g, pieces, key, 1, 1, w - 2, SLOT_H - 2, 26, "small");
    stars(g, w >> 1, SLOT_H - 8, p.star);
  } else {
    rect(g, 1, 1, w - 2, SLOT_H - 2, "k");
    rect(g, 2, 2, w - 4, SLOT_H - 4, "3");
    rect(g, 3, 3, w - 6, SLOT_H - 6, "K");
    dither(g, 4, 4, w - 8, SLOT_H - 8, "1", 2);
    const mark = SLOT_MARK[slot];
    icon(g, mark, (w - mark[0].length) >> 1, (SLOT_H - mark.length) >> 1);
  }
  if (on) lit(g, w, SLOT_H);
}

// --- a piece in the list ----------------------------------------------------

/** Columns of its picture, with the button under it. */
export const ART_W = 36;
/** Rows between two of its effects. */
const AIR = 2;
export const SAYS = { on: "EQUIP", off: "REMOVE" };
export interface BagRow {
  key: ItemKey;
  name: string[];
  /** Each of its effects, in lines. */
  effects: string[][];
  /** What wearing it would do to the numbers; none for the one that is on. */
  changes: { s: string; down: boolean }[];
  say: string;
  h: number;
}
/** Everything this unit could have in this slot, the best first as in the Bag. */
export function bagRows(items: Record<string, number>, loadouts: ItemLoadouts, who: string, slot: ItemSlot, level: number, w: number, first?: ItemKey): BagRow[] {
  const can = new Set(wearable(items, loadouts, who, slot));
  const worn = loadouts[who]?.[slot];
  return pickOrder(bagKeys(items, slot).filter((k) => can.has(k)), worn, first).map((k) => bagRow(k, who, level, loadouts[who], w));
}
export function bagRow(key: ItemKey, who: string, level: number, loadout: ItemLoadout | undefined, w: number): BagRow {
  const p = parseItemKey(key)!;
  const room = w - ART_W - 3;
  const name = wrapText(p.line.name, room, "narrow");
  const effects = describeItemKey(key, level).map((e) => wrapText(e, room, "narrow"));
  const [now, then] = [loadout, { ...loadout, [p.line.slot]: key }].map((l) => shownStats(who, level, l));
  const changes = ([["DMG", now.dmg, then.dmg], ["HP", now.hp, then.hp]] as const).flatMap(([s, a, b]) => (a === b ? [] : [{ s: `${s} ${b > a ? "+" : "-"}${Math.abs(b - a)}`, down: b < a }]));
  const h = Math.max(47, 4 + name.length * LINE + effects.reduce((n, e) => n + e.length * 8 + AIR, 0) + changes.length * 8 + 3);
  return { key, name, effects, changes, say: [`${p.line.name}, ${p.quality}, ${p.star} star`, ...describeItemKey(key, level), ...changes.map((c) => c.s)].join(". "), h };
}
function drawRow(g: Ctx, pieces: Pieces | null, { key, name, effects, changes, h }: BagRow, w: number, on: boolean): void {
  const p = parseItemKey(key)!;
  plate(g, 0, 0, w, h, on ? "2" : "a", on ? "G" : "c", "K");
  boxed(g, pieces, key, 2, 2, ART_W - 2, 30, 24, "small");
  stars(g, 1 + (ART_W >> 1), 24, p.star);
  rect(g, 2, 33, ART_W - 2, 12, "k");
  rect(g, 3, 34, ART_W - 4, 10, on ? "b" : "G");
  rect(g, 3, 34, ART_W - 4, 1, on ? "d" : "H");
  rect(g, 3, 43, ART_W - 4, 1, on ? "a" : "h");
  text(g, SAYS[on ? "off" : "on"], 1 + (ART_W >> 1), 35, on ? "D" : "k", { face: "narrow", align: "center" });
  const x = ART_W + 2;
  lines(g, name, x, 4, RARITY_INK[p.quality].c, "narrow");
  let y = 4 + name.length * LINE;
  for (const e of effects) {
    lines(g, e, x, y, "C", "narrow", 8);
    y += e.length * 8 + AIR;
  }
  changes.forEach((c, i) => text(g, c.s, x, y + i * 8, c.down ? "E" : "l", { face: "narrow", shadow: "K" }));
}
