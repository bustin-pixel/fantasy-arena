// ============================================================================
// The Bag: an open satchel with everything the player owns
// in it, a tile to a stack. Tapping one closes it into equipping (KeepEquip).
// ============================================================================

import { useMemo, useRef, useState } from "react";
import type { ItemLoadouts, ItemSlot } from "@/types";
import { ITEM_SLOTS, parseItemKey, type ItemKey } from "@/data/items";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { bagKeys } from "@/meta/armoury";
import { availableCount, holdersOf } from "@/meta/inventory";
import { plate, RARITY_INK, rect, stars, text, textWidth, wrapText, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePieces, type Pieces } from "@/components/forge/art";
import { cardName } from "@/components/shop/goods";
import { usePicture } from "./art";
import { Overlay, Scroll } from "./Overlay";
import { boxed, holderLines, MARK } from "./panelArt";
import { bagFit, FLAP, TILE } from "./panelFit";
import { SATCHEL } from "./panelSheets";
import { usePage } from "./parts";
import { drawFace } from "./sprites";
import { knob } from "./ui";

export const TAB_LABEL: Record<ItemSlot, string> = {
  weapon: "Weapons",
  armor: "Armor",
  trinket: "Trinkets",
};

interface BagProps {
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  onPick: (key: ItemKey) => void;
  onClose: () => void;
}

export const BAG_FOOT = "Tap an item, then tap a unit to equip it. Merging and salvaging stay at the Forge.";
export const bagEmpty = (slot: ItemSlot) => `No ${TAB_LABEL[slot].toLowerCase()} yet. Items come from chests, the Shop and the Forge.`;

export function KeepBag({ items, loadouts, onPick, onClose }: BagProps) {
  const [tab, setTab] = useState<ItemSlot>("weapon");
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const leather = usePicture("satchel");
  const pieces = usePieces();
  const epoch = useSpriteEpoch();
  const count = useMemo(() => {
    const total = Object.values(items).reduce((n, c) => n + Math.max(0, c), 0);
    const unworn = Object.keys(items).reduce((n, k) => n + availableCount(items, loadouts, k), 0);
    return `${unworn} unworn \u00b7 ${total} item${total === 1 ? "" : "s"}`;
  }, [items, loadouts]);
  const keys = bagKeys(items, tab);
  const at = bagFit(page, keys.length);
  const { w, h, tabs, tiles } = at;

  return (
    <Overlay pageRef={pageRef} className="armoury-sheet-overlay" onClose={onClose}>
      <div className="px-box armoury-sheet" role="dialog" aria-label="Bag" style={boxStyle(at)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={0} y={0} w={w} h={h}>
          <PixelCanvas
            w={w} h={h} deps={[leather, count]}
            draw={(g) => {
              if (leather) satchel(g, leather, w, h);
              const at = 14 + text(g, "Bag", 14, 34, "D", { shadow: "k" });
              text(g, count, at + 9, 34, "D", { shadow: "w" });
              const L = wrapText(BAG_FOOT, w - 22, "narrow");
              L.forEach((l, i) => text(g, l, w >> 1, h - (L.length > 2 ? 29 : 25) + i * 9, "D", { align: "center", shadow: "w", face: "narrow" }));
            }}
          />
          <h2 className="px-sr">Bag. {count}</h2>
        </Box>
        <Tap className="armoury-sheet-x keep-small" x={w - 24} y={29} w={15} h={16} label="Close the bag" onTap={onClose}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        <div className="px-box armoury-sheet-tabs" role="tablist" style={boxStyle({ x: tabs.x, y: FLAP, w: tabs.w * 3 + 4, h: 16 })}>
          {ITEM_SLOTS.map((s, i) => {
            const label = `${TAB_LABEL[s]} ${bagKeys(items, s).reduce((n, k) => n + items[k], 0)}`;
            return (
              <button
                key={s} type="button" role="tab" className="px-tap keep-act" aria-selected={tab === s} aria-label={label}
                style={boxStyle({ x: i * (tabs.w + 2), y: 0, w: tabs.w, h: 16 })} onClick={() => setTab(s)}
              >
                <PixelCanvas w={tabs.w} h={16} deps={[label, tab === s]} draw={(g) => drawTab(g, tabs.w, label, tab === s)} />
              </button>
            );
          })}
        </div>
        <Scroll className="armoury-tiles" x={8} y={tiles.y} w={w - 16} h={tiles.h} tall={keys.length ? tiles.tall : 0} from={tab} bar={0}>
          {keys.length === 0 && <Nothing w={w - 16} words={bagEmpty(tab)} />}
          {keys.map((k, i) => {
            const { x, y } = tiles.at(i);
            return <Tile key={k} x={x - 8} y={y} itemKey={k} owned={items[k]} free={availableCount(items, loadouts, k)} holders={holdersOf(loadouts, k)} pieces={pieces} epoch={epoch} onPick={onPick} />;
          })}
        </Scroll>
      </div>
    </Overlay>
  );
}

/** A hundred trinkets still fit on a phone's tab. */
export const tabFace = (label: string, w: number) => (textWidth(label) <= w - 2 ? "body" : "narrow");
function drawTab(g: Ctx, w: number, label: string, on: boolean): void {
  rect(g, 1, 0, w - 2, 16, "k");
  rect(g, 0, 1, w, 14, "k");
  rect(g, 1, 1, w - 2, 14, on ? "p" : "x");
  rect(g, 1, 1, w - 2, 1, on ? "E" : "z");
  rect(g, 1, 14, w - 2, 1, on ? "o" : "w");
  text(g, label, w >> 1, 5, on ? "F" : "C", { face: tabFace(label, w), align: "center", shadow: "k" });
}

function Nothing({ w, words }: { w: number; words: string }) {
  const L = wrapText(words, Math.min(w, 200) - 16);
  return (
    <Box className="px-label" x={0} y={14} w={w} h={L.length * 10}>
      <PixelCanvas w={w} h={L.length * 10} deps={[words]} draw={(g) => L.forEach((l, i) => text(g, l, w >> 1, i * 10, "C", { align: "center", shadow: "K" }))} />
      <p className="px-sr">{words}</p>
    </Box>
  );
}

/** The satchel at any size: its corners as they are, more of its middle. */
function satchel(g: Ctx, art: HTMLImageElement, w: number, h: number): void {
  const END = 84;
  /** Columns of the middle that repeat without a seam. */
  const STEP = 22;
  const [TOP, FOOT] = [74, 60];
  const row = (sy: number, sh: number, dy: number, dh: number) => {
    for (let j = 0; j < dh; j += sh) {
      const n = Math.min(sh, dh - j);
      const put = (sx: number, cw: number, dx: number) => g.drawImage(art, sx, sy, cw, n, dx, dy + j, cw, n);
      put(0, END, 0);
      for (let x = END; x < w - END; x += STEP) put(END, Math.min(STEP, w - END - x), x);
      put(SATCHEL.w - END, END, w - END);
    }
  };
  row(0, TOP, 0, TOP);
  row(TOP, SATCHEL.h - TOP - FOOT, TOP, h - TOP - FOOT);
  row(SATCHEL.h - FOOT, FOOT, h - FOOT, FOOT);
}

interface TileProps {
  x: number;
  y: number;
  itemKey: ItemKey;
  owned: number;
  free: number;
  holders: string[];
  pieces: Pieces | null;
  epoch: number;
  onPick: (key: ItemKey) => void;
}
function Tile({ x, y, itemKey, owned, free, holders, pieces, epoch, onPick }: TileProps) {
  const p = parseItemKey(itemKey)!;
  const { w, h } = TILE;
  const names = holders.map((d) => getUnitDef(d).name).join(", ");
  return (
    <Tap
      className="armoury-tile" x={x} y={y} w={w} h={h} onTap={() => onPick(itemKey)}
      label={`${p.line.name}, ${p.quality}, ${p.star} star. ${owned} owned, ${free ? `${free} unworn` : "all worn"}. ${names ? `Worn by ${names}` : "No one wears it"}`}
    >
      <PixelCanvas
        w={w} h={h + 1} deps={[pieces, itemKey, owned, free, names, epoch]}
        draw={(g) => {
          const cx = w >> 1;
          const q = RARITY_INK[p.quality];
          rect(g, 1, h, w - 2, 1, "K");
          plate(g, 0, 0, w, h, "w", "z", "K");
          rect(g, 1, h - 2, w - 2, 1, "x");
          boxed(g, pieces, itemKey, 3, 3, w - 6, 40, 34, "small");
          stars(g, cx, 37, p.star);
          text(g, `\u00d7${owned}`, w - 6, 7, "D", { align: "right", outline: "k" });
          const { lines, face } = cardName(p.line.name, w - 3);
          lines.forEach((l, i) => text(g, l, cx + 1, 46 + i * 9 + (lines.length < 2 ? 4 : 0), q.c, { face, align: "center", shadow: "K" }));
          text(g, free ? `${free} unworn` : "all worn", cx + 1, 65, free ? "l" : "B", { align: "center", shadow: "K", face: "narrow" });

          // Who wears the rest.
          const y0 = 76;
          rect(g, 3, y0 - 1, w - 6, 1, "x");
          if (!holders.length) {
            ["no one", "wears it"].forEach((l, i) => text(g, l, cx + 1, y0 + 3 + i * 9, "B", { align: "center", face: "narrow", shadow: "K" }));
            return;
          }
          const shown = holders.slice(0, 2);
          // The first stands in front.
          for (let i = shown.length - 1; i >= 0; i--) {
            const fx = 4 + i * 10;
            rect(g, fx, y0 + 2, 18, 18, "k");
            rect(g, fx + 1, y0 + 3, 16, 16, "a");
            drawFace(g, shown[i], fx + 1, y0 + 3, 16);
          }
          const nx = 14 + shown.length * 10;
          const L = holders.length > 1 ? [String(holders.length), "units"] : holderLines(getUnitDef(holders[0]).name, w - 2 - nx);
          L.forEach((l, i) => text(g, l, nx, y0 + (L.length > 1 ? 3 : 8) + i * 9, "C", { face: "narrow", shadow: "K" }));
        }}
      />
    </Tap>
  );
}
