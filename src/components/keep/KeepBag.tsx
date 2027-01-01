// ============================================================================
// The Bag: an open satchel with everything the player owns
// in it, a tile to a stack. Tapping one closes it into equipping (KeepEquip).
// Beside the gear lie the materials, from the first one the player ever held
// (meta/materials): a tap on one of those only says what it is for.
// ============================================================================

import { useMemo, useRef, useState } from "react";
import type { ItemLoadouts, ItemSlot } from "@/types";
import { playSfx } from "@/audio/sfx";
import { ITEM_SLOTS, parseItemKey, type ItemKey } from "@/data/items";
import { HEART_PIECES } from "@/data/milestones";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { bagKeys } from "@/meta/armoury";
import { availableCount, holdersOf } from "@/meta/inventory";
import { isStone, materialCount, materialName, materialsListed, materialWords, piecesSay, type MaterialId, type MaterialSlice } from "@/meta/materials";
import { stoneLevel } from "@/meta/stones";
import { button, dim, nails, plate, RARITY_INK, rect, stars, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePieces, type Pieces } from "@/components/forge/art";
import { cardName } from "@/components/shop/goods";
import { stoneBox, stoneGives, stoneInk, useStoneArt, type StoneArt } from "@/components/shop/stones";
import { usePicture } from "./art";
import { drawPouch, lumpBox, POUCH_W } from "./lumps";
import { Overlay, Scroll } from "./Overlay";
import { boxed, holderLines, LINE, lines, MARK } from "./panelArt";
import { bagFit, FLAP, TILE } from "./panelFit";
import { SATCHEL } from "./panelSheets";
import { Paper, usePage } from "./parts";
import { drawFace } from "./sprites";
import { knob } from "./ui";

export const TAB_LABEL: Record<ItemSlot, string> = {
  weapon: "Weapons",
  armor: "Armor",
  trinket: "Trinkets",
};

/** The fourth tab, where there is one. A phone shows a pouch in its place. */
export const MATERIALS_TAB = "Materials";

interface BagProps {
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  /** Hearts, Starmetal and XP Stones, and which of them there has ever been. */
  materials: MaterialSlice;
  /** Everybody's XP: the best of them sets the level XP Stones stop at. */
  unitXp: Record<string, number>;
  onPick: (key: ItemKey) => void;
  onClose: () => void;
}

export const BAG_FOOT = "Tap an item, then tap a unit to equip it. Merging and salvaging stay at the Forge.";
export const MATERIALS_FOOT = "Tap one to read what it is for and where more come from.";
export const bagEmpty = (slot: ItemSlot) => `No ${TAB_LABEL[slot].toLowerCase()} yet. Items come from chests, the Shop and the Forge.`;

export function KeepBag({ items, loadouts, materials, unitXp, onPick, onClose }: BagProps) {
  const [tab, setTab] = useState<ItemSlot | "materials">("weapon");
  const [reading, setReading] = useState<MaterialId | null>(null);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const leather = usePicture("satchel");
  const pieces = usePieces();
  const stoneArt = useStoneArt();
  const epoch = useSpriteEpoch();
  const count = useMemo(() => {
    const total = Object.values(items).reduce((n, c) => n + Math.max(0, c), 0);
    const unworn = Object.keys(items).reduce((n, k) => n + availableCount(items, loadouts, k), 0);
    return `${unworn} unworn \u00b7 ${total} item${total === 1 ? "" : "s"}`;
  }, [items, loadouts]);
  // Nothing of them is listed, and no tab shown, until the player has held one.
  const listed = materialsListed(materials);
  const slot = tab === "materials" ? null : tab;
  const keys = slot ? bagKeys(items, slot) : [];
  const shown = slot ? keys.length : listed.length;
  const at = bagFit(page, shown, listed.length > 0);
  const { w, h, tabs, tiles } = at;
  const foot = slot ? BAG_FOOT : MATERIALS_FOOT;
  const whole = materials.hearts.held > 0 ? HEART_PIECES : materials.hearts.pieces;

  return (
    <Overlay pageRef={pageRef} className="armoury-sheet-overlay" onClose={onClose}>
      <div className="px-box armoury-sheet" role="dialog" aria-label="Bag" style={boxStyle(at)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={0} y={0} w={w} h={h}>
          <PixelCanvas
            w={w} h={h} deps={[leather, count, foot]}
            draw={(g) => {
              if (leather) satchel(g, leather, w, h);
              const at = 14 + text(g, "Bag", 14, 34, "D", { shadow: "k" });
              text(g, count, at + 9, 34, "D", { shadow: "w" });
              const L = wrapText(foot, w - 22, "narrow");
              L.forEach((l, i) => text(g, l, w >> 1, h - (L.length > 2 ? 29 : 25) + i * 9, "D", { align: "center", shadow: "w", face: "narrow" }));
            }}
          />
          <h2 className="px-sr">Bag. {count}</h2>
        </Box>
        <Tap className="armoury-sheet-x keep-small" x={w - 24} y={29} w={15} h={16} label="Close the bag" onTap={onClose}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        {/* The guides point at the three for gear (.armoury-sheet-tabs): the fourth stands beside them. */}
        <div className="px-box" role="tablist" style={boxStyle({ x: tabs.x, y: FLAP, w: tabs.fourth ? tabs.fourth.x + tabs.fourth.w : tabs.three, h: 16 })}>
          <div className="px-box armoury-sheet-tabs" role="presentation" style={boxStyle({ x: 0, y: 0, w: tabs.three, h: 16 })}>
            {ITEM_SLOTS.map((s, i) => {
              const label = `${TAB_LABEL[s]} ${bagKeys(items, s).reduce((n, k) => n + items[k], 0)}`;
              const t = tabs.at(i);
              return (
                <button
                  key={s} type="button" role="tab" className="px-tap keep-act" aria-selected={tab === s} aria-label={label}
                  style={boxStyle({ x: t.x, y: 0, w: t.w, h: 16 })} onClick={() => setTab(s)}
                >
                  <PixelCanvas w={t.w} h={16} deps={[label, tab === s, t.w]} draw={(g) => drawTab(g, t.w, label, tab === s)} />
                </button>
              );
            })}
          </div>
          {tabs.fourth && (
            <button
              type="button" role="tab" className="px-tap keep-act armoury-sheet-lumps" aria-selected={!slot} aria-label={MATERIALS_TAB}
              style={boxStyle({ x: tabs.fourth.x, y: 0, w: tabs.fourth.w, h: 16 })} onClick={() => setTab("materials")}
            >
              <PixelCanvas w={tabs.fourth.w} h={16} deps={[tabs.fourth.word, tabs.fourth.w, !slot]} draw={(g) => drawTab(g, tabs.fourth!.w, tabs.fourth!.word ? MATERIALS_TAB : null, !slot)} />
            </button>
          )}
        </div>
        <Scroll className="armoury-tiles" x={8} y={tiles.y} w={w - 16} h={tiles.h} tall={shown ? tiles.tall : 0} from={tab} bar={0}>
          {slot && keys.length === 0 && <Nothing w={w - 16} words={bagEmpty(slot)} />}
          {keys.map((k, i) => {
            const { x, y } = tiles.at(i);
            return <Tile key={k} x={x - 8} y={y} itemKey={k} owned={items[k]} free={availableCount(items, loadouts, k)} holders={holdersOf(loadouts, k)} pieces={pieces} epoch={epoch} onPick={onPick} />;
          })}
          {!slot && listed.map((id, i) => {
            const { x, y } = tiles.at(i);
            return <LumpTile key={id} x={x - 8} y={y} id={id} count={materialCount(materials, id)} pieces={materials.hearts.pieces} whole={whole} art={stoneArt} onRead={(m) => { playSfx("uiTap"); setReading(m); }} />;
          })}
        </Scroll>
      </div>
      {reading && (
        <LumpSheet
          id={reading} count={materialCount(materials, reading)} pieces={materials.hearts.pieces} whole={whole} limit={stoneLevel(unitXp)}
          art={stoneArt} page={page} onClose={() => { playSfx("uiClose"); setReading(null); }}
        />
      )}
    </Overlay>
  );
}

/** A hundred trinkets still fit on a phone's tab. */
export const tabFace = (label: string, w: number) => (textWidth(label) <= w - 2 ? "body" : "narrow");
/** `label` null: the pouch, where a phone's row has no room for the word. */
function drawTab(g: Ctx, w: number, label: string | null, on: boolean): void {
  rect(g, 1, 0, w - 2, 16, "k");
  rect(g, 0, 1, w, 14, "k");
  rect(g, 1, 1, w - 2, 14, on ? "p" : "x");
  rect(g, 1, 1, w - 2, 1, on ? "E" : "z");
  rect(g, 1, 14, w - 2, 1, on ? "o" : "w");
  if (label === null) drawPouch(g, (w - POUCH_W) >> 1, 3, on ? "F" : "C", "k");
  else text(g, label, w >> 1, 5, on ? "F" : "C", { face: tabFace(label, w), align: "center", shadow: "k" });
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

// --- the materials ----------------------------------------------------------

/** In a word or two under its name, and in two short lines at its foot: what the whole of it
 *  is for. All of it is on its page. */
export const lumpNote = (id: MaterialId, pieces: number): string => (id === "heart" ? `${pieces}/${HEART_PIECES} pieces` : id === "starmetal" ? "at the Forge" : stoneGives(id));
const FOR = { heart: ["makes a unit", "Legendary"], starmetal: ["a forging", "can't fail"], stone: ["used on a", "unit's page"] } as const;
export const lumpFor = (id: MaterialId): readonly [string, string] => FOR[isStone(id) ? "stone" : id];
const lumpInk = (id: MaterialId): Ink => (id === "heart" ? "Q" : id === "starmetal" ? "F" : stoneInk(id).c);

/** One in its alcove: a stone as in the shop, the other two as this file's own. `whole`:
 *  fifths of the heart to show. */
function pictured(g: Ctx, art: StoneArt | null, id: MaterialId, x: number, y: number, w: number, h: number, foot: number, whole: number, small: boolean): void {
  if (isStone(id)) stoneBox(g, art, id, x, y, w, h, foot, small);
  else lumpBox(g, id, x, y, w, h, whole);
}

interface LumpProps {
  id: MaterialId;
  count: number;
  /** Pieces of the next heart, and fifths of a heart to draw. */
  pieces: number;
  whole: number;
  art: StoneArt | null;
}
function LumpTile({ x, y, id, count, pieces, whole, art, onRead }: LumpProps & { x: number; y: number; onRead: (id: MaterialId) => void }) {
  const { w, h } = TILE;
  const name = materialName(id);
  const note = lumpNote(id, pieces);
  const use = lumpFor(id);
  return (
    <Tap className="armoury-lump" x={x} y={y} w={w} h={h} onTap={() => onRead(id)} label={`${name}, ${count} owned. ${note}: ${use.join(" ")}. Read what it is for`}>
      <PixelCanvas
        w={w} h={h + 1} deps={[art, id, count, note, whole]}
        draw={(g) => {
          const cx = w >> 1;
          rect(g, 1, h, w - 2, 1, "K");
          plate(g, 0, 0, w, h, "w", "z", "K");
          rect(g, 1, h - 2, w - 2, 1, "x");
          pictured(g, art, id, 3, 3, w - 6, 40, 33, whole, true);
          // The last of them used: what is left is its place. (A heart shows that as its shadow.)
          if (count === 0 && id !== "heart") dim(g, 4, 4, w - 8, 38);
          text(g, `\u00d7${count}`, w - 6, 7, "D", { align: "right", outline: "k" });
          const { lines: L, face } = cardName(name, w - 3);
          L.forEach((l, i) => text(g, l, cx + 1, 46 + i * 9 + (L.length < 2 ? 4 : 0), lumpInk(id), { face, align: "center", shadow: "K" }));
          text(g, note, cx + 1, 65, "C", { align: "center", shadow: "K", face: "narrow" });
          rect(g, 3, 75, w - 6, 1, "x");
          use.forEach((l, i) => text(g, l, cx + 1, 79 + i * 9, "B", { align: "center", face: "narrow", shadow: "K" }));
        }}
      />
    </Tap>
  );
}

const SHEET_W = 175;
/** What one of them is for, where more come from and where it is used. Nothing is spent here. */
function LumpSheet({ id, count, pieces, whole, limit, art, page, onClose }: LumpProps & { limit: number; page: { view: number; rows: number }; onClose: () => void }) {
  const w = SHEET_W;
  const c = lumpInk(id);
  const words = materialWords(id, limit);
  const name = wrapText(materialName(id), w - 70, "bold");
  const facts: { s: string; ink: Ink }[] = [
    ...(isStone(id) ? [{ s: stoneGives(id), ink: c }] : []),
    { s: `Owned \u00d7${count}`, ink: "B" },
    ...(id === "heart" ? [{ s: piecesSay(pieces), ink: "B" as Ink }] : []),
  ];
  const body = [{ s: words.lore, ink: "C" as Ink }, ...words.does.map((s, i) => ({ s, ink: (i ? "B" : "l") as Ink }))].map(({ s, ink }) => ({ L: wrapText(s, w - 18), ink }));
  const top = 9 + Math.max(47, name.length * 10 + 2 + facts.length * LINE) + 7;
  const h = top + body.reduce((n, b) => n + b.L.length * LINE + 3, 0) + 30;
  const bw = 58;
  return (
    <Paper w={w} h={h} page={page} label={materialName(id)} onClose={onClose}>
      <Box className="px-label" x={-1} y={-1} w={w + 2} h={h + 2}>
        <PixelCanvas
          w={w + 2} h={h + 2} deps={[art, id, count, pieces, whole, limit, h]}
          draw={(g) => {
            rect(g, 0, 0, w + 2, h + 2, "k");
            g.save();
            g.translate(1, 1);
            rect(g, 0, 0, w, h, c);
            plate(g, 1, 1, w - 2, h - 2, "a", "c", "K");
            nails(g, 6, 4, w - 12, 12);
            pictured(g, art, id, 8, 9, 48, 47, 40, whole, false);
            name.forEach((l, i) => text(g, l, 62, 11 + i * 10, "D", { face: "bold", shadow: "K" }));
            facts.forEach(({ s, ink }, i) => text(g, s, 62, 12 + name.length * 10 + i * LINE, ink, { shadow: "K" }));
            let y = top;
            for (const b of body) {
              lines(g, b.L, 9, y, b.ink);
              y += b.L.length * LINE + 3;
            }
            g.restore();
          }}
        />
      </Box>
      <p className="px-sr" role="status">{`${facts.map((f) => f.s).join(". ")}. ${words.lore} ${words.does.join(" ")}`}</p>
      <Tap className="keep-act" x={(w - bw) >> 1} y={h - 26} w={bw} h={19} label="Close" onTap={onClose}>
        <PixelCanvas w={bw} h={19} deps={[]} draw={(g) => button(g, 0, 0, bw, 18, "CLOSE", "iron")} />
      </Tap>
    </Paper>
  );
}
