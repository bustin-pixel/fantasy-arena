// ============================================================================
// A unit's Info: it stands in a torchlit alcove with its gear
// hung on the boards beside it, its page under its name. A wide window opens
// the page in two. The words and numbers are meta/unitFacts; the class
// names are what the guides look for.
// ============================================================================

import { wornQuality, wornRarity } from "@/assets/wardrobe";
import { Fragment, useMemo, useRef, useState, type ReactNode } from "react";
import type { ItemLoadout, ItemLoadouts, ItemSlot } from "@/types";
import { playSfx } from "@/audio/sfx";
import { describeItemKey, ITEM_SLOTS, parseItemKey, type ItemKey } from "@/data/items";
import { TENDENCIES } from "@/data/tendencies";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { UNLOCK_PRICES } from "@/meta/economy";
import { holdersOf } from "@/meta/inventory";
import type { LookRoad } from "@/meta/promotion";
import { deckOffer, unitFacts, wearable, type UnitFacts } from "@/meta/unitFacts";
import { MAX_DECK } from "@/utils/constants";
import { button, clipped, dim, dither, dot, ellipse, icon, ICONS, nails, plate, RARITY_INK, rect, stars, stoneWall, text, textWidth, wrapText, type ButtonKind } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { useCarry, type Carry } from "@/components/armoury/useCarry";
import { piece, usePieces, type Pieces } from "@/components/forge/art";
import { useStoneArt } from "@/components/shop/stones";
import type { StoneId } from "@/meta/economy";
import { FPS, paintAlcove, useAlcove } from "./art";
import { useClock, useWeather } from "./clock";
import { Overlay, Scroll } from "./Overlay";
import { boxed, capital, drawList, drawPick, drawRole, drawSkill, drawStarred, drawStat, drawXp, frame, heading, levelTag, LINE, lines, listed, listHeight, MARK, PICK_BUTTON, pickPlan, roleLines, skillPlan, SLOT_MARK, starred, STAT_H, tag, XP_H } from "./panelArt";
import { BODY, COL, infoFit, nicheFor, PLATE_H } from "./panelFit";
import { ALCOVE } from "./panelSheets";
import { lookBlocks, RiseSheet, roadBlocks, type RiseStore } from "./KeepRise";
import { stoneBlocks, StoneSheet, type StoneStore } from "./KeepStones";
import { Paper, usePage } from "./parts";
import { drawUnit, heightOf, paceOf, sunk } from "./sprites";
import { knob, wornPlate } from "./ui";

export interface UnitDetailProps {
  defId: string;
  deck: string[];
  /** Takes it into the warband or out. Without it that is not offered: at the
   *  fire of a dungeon the band is what it is. */
  onToggle?: (id: string) => void;
  onClose: () => void;
  /** Compendium mode: pure lore page — hides the deck count and the
   *  add/remove footer (monsters can't join a warband anyway). */
  readonly?: boolean;
  /** Locked-unit mode: the footer offers Unlock (at the rarity price) instead
   *  of Add. `gold` gates affordability; `onBuy` performs the purchase. */
  locked?: boolean;
  gold?: number;
  onBuy?: () => void;
  /** Overrides the unlock price (e.g. a rare-spawn quest discount). Defaults
   *  to the unit's rarity price. */
  unlockPrice?: number;
  /** When a locked unit isn't purchasable yet (its unlock quest isn't done),
   *  this hint replaces the Unlock button and explains how to earn it. */
  lockHint?: string;
  /** The unit's total battle XP. Enables the level chip, the XP bar, and the
   *  leveled Health/Damage readouts. Omit (Compendium monsters, locked units)
   *  to hide all level UI. */
  totalXp?: number;
  /** Equipment (hub only): the item inventory + all loadouts, with equip /
   *  unequip callbacks scoped to THIS unit. Omit any of the four (Compendium,
   *  locked units) to hide the Equipment section. */
  items?: Record<string, number>;
  loadouts?: ItemLoadouts;
  onEquip?: (key: string) => void;
  onUnequip?: (slot: ItemSlot) => void;
  /** The XP Stones owned, to be used on it. Omit (Compendium, locked units) for none. */
  stones?: StoneStore;
  /** The way to its next quality. Omit (Compendium, locked units, in a dungeon) for none. */
  rise?: RiseStore;
  /** A Legendary's spare looks and how far it is towards each (meta/promotion looksOf). None,
   *  or omitted: it has no more milestones. */
  looks?: readonly LookRoad[];
}

export function KeepUnit(p: UnitDetailProps) {
  const { defId, items, loadouts, onEquip, onUnequip } = p;
  const def = getUnitDef(defId);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const pieces = usePieces();
  const stoneArt = useStoneArt();
  // Which slot's list is open, and the piece from it being read.
  const [slot, setSlot] = useState<ItemSlot | null>(null);
  const [reading, setReading] = useState<ItemKey | null>(null);
  // The XP Stone being held up to it.
  const [stone, setStone] = useState<StoneId | null>(null);
  const stones = p.readonly || p.locked ? undefined : p.stones;
  // Its two pages: what it is and does, or its way to the next quality.
  const [side, setSide] = useState<Side>("him");
  // Looking at what it would be one quality up.
  const [rise, setRise] = useState<RiseStore | null>(null);
  // What the slot held when its list was opened: that piece stays on top of the list,
  // so taking it off and putting it back are the same spot.
  const [first, setFirst] = useState<ItemKey | undefined>();
  const panel = useRef<HTMLDivElement>(null);
  const gear = !p.readonly && !p.locked && items && loadouts && onEquip && onUnequip ? { items, loadouts, onEquip, onUnequip } : null;
  const loadout = gear?.loadouts[defId];
  const quality = p.locked ? null : wornQuality(defId);
  const facts = useMemo(() => unitFacts(defId, p.totalXp, loadout, quality), [defId, p.totalXp, loadout, quality]);

  const wear = (key: ItemKey) => {
    playSfx("uiEquip");
    gear?.onEquip(key);
    setReading(null);
    setSlot(null);
  };
  /** Its list stays open (or opens), to put something else there. */
  const takeOff = (s: ItemSlot) => {
    playSfx("uiUnequip");
    if (slot !== s) setFirst(loadout?.[s]);
    gear?.onUnequip(s);
    setReading(null);
    setSlot(s);
  };
  // A piece is dragged onto the unit to wear it, and off it to take it away.
  const carry = useCarry<Lug>({
    enabled: !!gear && !reading && !stone && !rise,
    over: (x, y) => {
      const r = panel.current?.getBoundingClientRect();
      if (!r) return null;
      const u = r.width / at.w;
      const [px, py] = [(x - r.left) / u - at.left, (y - r.top) / u];
      return px > -4 && px < COL + 4 && py > -6 && py < 3 + niche + 8 ? "on" : null;
    },
    onPick: () => playSfx("uiSelect"),
    onDrop: ({ key, slot: s, worn }, to) => {
      if (worn ? to === null : to !== null) worn ? takeOff(s) : wear(key);
    },
  });
  const { held } = carry;

  const foot = footPlan(p);
  const about = aboutBlocks({ defId, facts, gear, slot, first, pieces, grab: carry.grab, onRead: (key) => { playSfx("uiTap"); setReading(key); }, onWear: wear, onTakeOff: takeOff, stones: stones && stoneBlocks(defId, stones, stoneArt, (id) => { playSfx("uiTap"); setStone(id); }) });
  const miles = p.rise ? stack(roadBlocks(defId, p.rise, () => { playSfx("uiOpen"); setRise(p.rise!); }), 7, 0)
    : p.looks?.length ? stack(lookBlocks(p.looks), 7, 0) : null;
  const onRoad = !!miles && side === "road" && !slot;
  const tabs = miles ? TABS_H : 0;
  const skills = skillBlocks(facts);
  useSpriteEpoch();
  const niche = nicheFor(heightOf(defId) - sunk(defId));
  // (The two buttons stand under the part they change: all of it, or the second column.)
  const at = infoFit(page, about.h, skills.h + tabs, foot.h, niche);
  const { body } = at;
  const down = at.two ? 0 : tabs;

  return (
    <Overlay pageRef={pageRef} className="detail-overlay" onClose={p.onClose}>
      <div ref={panel} className={`px-box detail-modal${held ? " carrying" : ""}`} role="dialog" aria-label={`${def.name} details`} style={boxStyle(at)} onClick={(e) => e.stopPropagation()}>
        <Tap className="detail-close keep-small" x={at.left + 164} y={6} w={15} h={16} label="Close" onTap={p.onClose}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        <Box className="keep-back px-label" x={-1} y={-1} w={at.w + 2} h={at.h + 2}>
          <PixelCanvas
            w={at.w + 2} h={at.h + 2} deps={[wornRarity(defId), at.two]}
            draw={(g) => {
              frame(g, 1, 1, at.w, at.h, wornRarity(defId));
              const wall = (x: number, y: number, h: number, seed: number) => {
                clipped(g, x, y, COL, h, () => {
                  stoneWall(g, x, y, COL, h, seed);
                  dim(g, x, y, COL, h, 0.78, 1);
                });
              };
              wall(1 + at.left, 1 + body.y, body.h, 7);
              if (!at.two) return;
              const [x, y, h] = [at.left + COL + 1, 4, at.h - 6];
              rect(g, x, y, 5, h, "k");
              rect(g, x + 1, y, 1, h, "c");
              rect(g, x + 2, y, 2, h, "b");
              for (let j = 6; j < h - 2; j += 14) dot(g, x + 2, y + j, "6");
              wall(1 + at.right, 4, h, 19);
            }}
          />
        </Box>

        <Stage id={defId} x={at.left} grey={!!p.locked} niche={niche} />
        {gear && ITEM_SLOTS.map((s) => (
          <Slot
            key={s} slot={s} x={at.left} worn={loadout?.[s]} open={slot === s} pieces={pieces} grab={carry.grab}
            // Its piece is in the hand, or would go here.
            away={!!held?.worn && held.slot === s} calls={held && !held.worn && held.slot === s ? (carry.to ? "now" : "here") : null}
            onTap={() => { playSfx("uiTap"); setFirst(loadout?.[s]); setSlot(slot === s ? null : s); setReading(null); }}
          />
        ))}
        <NamePlate x={at.left} y={3 + niche} id={defId} level={facts.xp ? facts.level : null} inDeck={p.readonly || !p.onToggle ? null : p.deck.length} />
        <Scroll x={at.left} y={body.y} w={COL} h={body.h - down} tall={onRoad && !at.two ? miles.h : about.h + (at.two ? 0 : skills.h)} from={`${slot} ${side}`} inner={carry.list}>
          {onRoad && !at.two ? miles.show(0) : (
            <>
              {about.show(0)}
              {!at.two && skills.show(about.h)}
            </>
          )}
        </Scroll>
        {at.two && (
          <Scroll x={at.right} y={3} w={COL} h={at.h - 6 - tabs} tall={onRoad ? miles.h : skills.h} from={side}>
            {onRoad ? miles.show(0) : skills.show(0)}
          </Scroll>
        )}
        {miles && (
          <Pages
            x={at.two ? at.right : at.left} y={at.two ? at.h - 3 - tabs : body.y + body.h - down}
            on={onRoad ? "road" : "him"} ready={!!p.rise?.road.ready}
            onPick={(s) => { playSfx("uiTap"); setSlot(null); setReading(null); setSide(s); }}
          />
        )}
        <Foot {...p} plan={foot} x={at.left} y={body.y + body.h} />
      </div>
      {held && <Lugged lug={held} carry={carry} pieces={pieces} />}
      {gear && slot && reading && (
        <Sheet
          itemKey={reading} slot={slot} defId={defId} level={facts.level} {...gear} pieces={pieces} page={page}
          onEquip={() => wear(reading)}
          onUnequip={() => takeOff(slot)}
          onClose={() => { playSfx("uiClose"); setReading(null); }}
        />
      )}
      {stones && stone && <StoneSheet id={stone} defId={defId} store={stones} art={stoneArt} page={page} onClose={() => { playSfx("uiClose"); setStone(null); }} />}
      {rise && <RiseSheet {...rise} defId={defId} level={facts.level} skills={unitFacts(defId, p.totalXp, loadout, rise.road.to).skills} page={page} onClose={() => { playSfx("uiClose"); setRise(null); }} />}
    </Overlay>
  );
}

// --- its two pages ----------------------------------------------------------

type Side = "him" | "road";
const SIDES: readonly { side: Side; label: string; say: string }[] = [
  { side: "him", label: "ABILITIES", say: "Stats and abilities" },
  { side: "road", label: "MILESTONES", say: "Milestones" },
];
const TABS_H = 22;
/** Which of them is open; the milestones shine once the next quality can be had. */
function Pages({ x, y, on, ready, onPick }: { x: number; y: number; on: Side; ready: boolean; onPick: (s: Side) => void }) {
  const w = (COL - 9) >> 1;
  return (
    <Box className="detail-pages" x={x} y={y} w={COL} h={TABS_H}>
      <Box className="keep-back px-label" x={0} y={0} w={COL} h={TABS_H}>
        <PixelCanvas w={COL} h={TABS_H} deps={[]} draw={(g) => plate(g, 0, 0, COL, TABS_H, "b", "d", "a")} />
      </Box>
      {SIDES.map(({ side, label, say }, i) => {
        const shines = side === "road" && ready;
        return (
          <Tap key={side} className="keep-act" x={3 + i * (w + 3)} y={2} w={w} h={18} label={shines ? `${say}: ready` : say} pressed={on === side} onTap={() => onPick(side)}>
            <PixelCanvas w={w} h={18} deps={[on === side, shines]} draw={(g) => button(g, 0, 0, w, 17, label, on === side ? "ember" : shines ? "gold" : "iron")} />
          </Tap>
        );
      })}
    </Box>
  );
}

// --- a piece in the hand ----------------------------------------------------

/** A piece being dragged: out of the list, or (`worn`) off its slot. */
interface Lug {
  key: ItemKey;
  slot: ItemSlot;
  worn: boolean;
}
type Grab = Carry<Lug>["grab"];

function Lugged({ lug, carry, pieces }: { lug: Lug; carry: Carry<Lug>; pieces: Pieces | null }) {
  const p = parseItemKey(lug.key)!;
  const does = lug.worn ? (carry.to ? "" : "REMOVE") : carry.to ? "EQUIP" : "";
  // Over the finger, or it would hide it.
  const up = carry.touch ? 58 : 26;
  return (
    <div className="keep-ghost" ref={carry.ghost} aria-hidden>
      <Box className="keep-pop" x={-32} y={-up} w={64} h={58}>
        <PixelCanvas
          w={64} h={58} deps={[lug.key, pieces, does]}
          draw={(g) => {
            const { c, glow } = RARITY_INK[p.quality];
            ellipse(g, 32, 26, 23, 21, glow, 2);
            boxed(g, pieces, lug.key, 14, 4, 36, 40, 30, "small");
            rect(g, 14, 4, 36, 1, c);
            stars(g, 32, 38, p.star);
            if (!does) return;
            const w = textWidth(does, "bold") + 10;
            button(g, 32 - (w >> 1), 45, w, 12, does, lug.worn ? "iron" : "gold");
          }}
        />
      </Box>
    </div>
  );
}

// --- the alcove -------------------------------------------------------------

/** Where a unit's feet go. */
const FEET = { x: 90, y: 91 };
/** A giant steps down in front of the pedestal, or its head would be cut off. */
export const footing = (up: number) => Math.max(FEET.y, up + 2);

function Stage({ id, x, grey, niche }: { id: string; x: number; grey: boolean; niche: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = useAlcove();
  const epoch = useSpriteEpoch();
  const weather = useWeather();
  const q = RARITY_INK[wornRarity(id)];
  useClock(
    ref, paceOf(FPS, [grey ? null : id]),
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art) return;
      const [cx, foot] = [FEET.x, footing(heightOf(id) - sunk(id)) + sunk(id)];
      const more = niche - ALCOVE.h;
      paintAlcove(g, art, weather ? t : 0, more);
      clipped(g, cx - 32, 22 + more, 65, 66, () => {
        ellipse(g, cx, 62 + more, 27, 30, q.glow, 4);
        ellipse(g, cx, 64 + more, 19, 23, q.glow, 2);
      });
      ellipse(g, cx, foot, 13, 3, "K", 2);
      drawUnit(g, id, cx, foot, t, { grey });
      if (!grey) return;
      rect(g, cx - 8, 94, 17, 17, "k");
      rect(g, cx - 7, 95, 15, 15, "1");
      rect(g, cx - 7, 95, 15, 1, "3");
      icon(g, ICONS.lock, cx - 3, 98);
    },
    [art, id, grey, epoch, weather, niche]
  );
  return (
    <Box className="px-label" x={x} y={3} w={ALCOVE.w} h={niche}>
      <canvas ref={ref} width={ALCOVE.w} height={niche} className="px-canvas" aria-hidden />
    </Box>
  );
}

const SLOT = { w: 36, h: 40 };
const SLOT_AT: Record<ItemSlot, [x: number, y: number]> = { weapon: [2, 6], armor: [2, 50], trinket: [143, 50] };
function Slot({ slot, x, worn: key, open, away, calls, pieces, grab, onTap }: {
  slot: ItemSlot; x: number; worn: ItemKey | undefined; open: boolean; pieces: Pieces | null; grab: Grab; onTap: () => void;
  /** What it held is in the hand; the piece in the hand belongs here, and would go here now. */
  away: boolean; calls: "here" | "now" | null;
}) {
  const worn = away ? undefined : key;
  const p = worn ? parseItemKey(worn) : null;
  const { w, h } = SLOT;
  const [sx, sy] = SLOT_AT[slot];
  return (
    <Tap className={`art-slot art-slot-${slot}`} x={x + sx} y={sy} {...SLOT} hold={key ? grab({ key, slot, worn: true }) : undefined} label={`${capital(slot)} slot: ${p ? p.line.name : "empty"}`} title={p ? p.line.name : capital(slot)} pressed={open} onTap={onTap}>
      <Box className="px-label" x={-2} y={-2} w={w + 4} h={h + 4}>
        <PixelCanvas
          w={w + 4} h={h + 4} deps={[pieces, worn, open, calls]}
          draw={(g) => {
            if (open || calls) {
              rect(g, 0, 0, w + 4, h + 4, "k");
              rect(g, 1, 1, w + 2, h + 2, calls === "now" ? "l" : "F");
            }
            if (worn && p) {
              boxed(g, pieces, worn, 2, 2, w, h, 30, "small");
              stars(g, 2 + (w >> 1), h - 6, p.star);
              return;
            }
            rect(g, 2, 2, w, h, "k");
            rect(g, 3, 3, w - 2, h - 2, "3");
            rect(g, 4, 4, w - 4, h - 4, "K");
            rect(g, 4, 4, w - 4, 1, "k");
            dither(g, 5, 5, w - 6, h - 6, "1", 2);
            icon(g, SLOT_MARK[slot], 15, 13);
            text(g, capital(slot), 2 + (w >> 1), 29, "5", { face: "narrow", align: "center" });
          }}
        />
      </Box>
    </Tap>
  );
}

/** Its name, its rarity, its level, and how full the warband is. */
function NamePlate({ x, y, id, level, inDeck }: { x: number; y: number; id: string; level: number | null; inDeck: number | null }) {
  const def = getUnitDef(id);
  const q = RARITY_INK[wornRarity(id)];
  const count = inDeck === null ? "" : `${inDeck}/${MAX_DECK} in deck`;
  return (
    <Box className="detail-head px-label" x={x} y={y} w={COL} h={PLATE_H}>
      <h2 className="px-sr">{`${def.name}, ${wornRarity(id)}${level === null ? "" : `, level ${level}`}. ${count}`}</h2>
      <PixelCanvas
        w={COL} h={PLATE_H} deps={[id, level, count, wornRarity(id)]}
        draw={(g) => {
          wornPlate(g, 0, 0, COL, PLATE_H, true);
          text(g, def.name, 6, 5, "D", { shadow: "k" });
          const w = tag(g, 5, 16, q.name, "K", q.c, q.c);
          if (level !== null) levelTag(g, 5 + w + 3, 16, level);
          if (count) text(g, count, COL - 6, 18, "C", { align: "right", shadow: "K" });
        }}
      />
    </Box>
  );
}

// --- its page ---------------------------------------------------------------

/** Part of the page: how tall it is, and showing it from a row on. */
interface Blocks {
  h: number;
  show: (y: number) => ReactNode;
}
export interface Block {
  key: string;
  className?: string;
  h: number;
  /** Rows of nothing after it. */
  gap: number;
  /** Read out in place of the picture. */
  say?: string;
  deps?: unknown[];
  draw?: (g: CanvasRenderingContext2D) => void;
  /** Instead of a picture: controls of its own. */
  own?: (y: number) => ReactNode;
}
const stack = (blocks: Block[], top: number, foot: number): Blocks => ({
  h: blocks.reduce((n, b) => n + b.h + b.gap, top) + foot,
  show: (from) => {
    let y = from + top;
    return blocks.map((b) => {
      const at = y;
      y += b.h + b.gap;
      if (b.own) return b.own(at);
      return (
        <Box key={b.key} className={b.className} x={BODY.x} y={at} w={BODY.w} h={b.h}>
          <PixelCanvas w={BODY.w} h={b.h} deps={b.deps ?? []} draw={b.draw!} />
          <p className="px-sr">{b.say}</p>
        </Box>
      );
    });
  },
});

type Gear = { items: Record<string, number>; loadouts: ItemLoadouts; onEquip: (key: string) => void; onUnequip: (slot: ItemSlot) => void };

/** A slot's list: on top what it holds, or what it held when the list was opened
 *  (taken off, the piece stays where it was, one tap from going back on). */
export function pickOrder(all: ItemKey[], worn?: ItemKey, first?: ItemKey): ItemKey[] {
  const top = first && all.includes(first) ? first : worn;
  return [...all.filter((k) => k === top), ...all.filter((k) => k !== top)];
}

/** What it wears (or the open slot's list), who it is, what level it is. */
export function aboutBlocks({ defId, facts, gear, slot, first, pieces, grab, onRead, onWear, onTakeOff, stones }: {
  defId: string; facts: UnitFacts; gear: Gear | null; slot: ItemSlot | null; pieces: Pieces | null; grab: Grab;
  /** The piece that stays on top of the list: what the slot held when it was opened. */
  first?: ItemKey;
  onRead: (key: ItemKey) => void; onWear: (key: ItemKey) => void; onTakeOff: (slot: ItemSlot) => void;
  /** Double XP and XP Stones, under its XP bar. */
  stones?: Block[];
}): Blocks {
  const { w } = BODY;
  const def = getUnitDef(defId);
  const blocks: Block[] = [];
  const title = (s: string): Block => ({ key: `title ${s}`, h: 8, gap: 3, say: s, deps: [s], draw: (g) => heading(g, s, 0, 0, w) });

  if (gear && slot) {
    const worn = gear.loadouts[defId]?.[slot];
    const all = wearable(gear.items, gear.loadouts, defId, slot);
    const keys = pickOrder(all, worn, first);
    blocks.push(title(slot.toUpperCase()));
    if (!keys.length) {
      const words = `No ${slot}s in your Bag yet \u2014 chests drop them.`;
      const L = wrapText(words, w);
      blocks.push({ key: "none", h: L.length * LINE, gap: 5, say: words, deps: [slot], draw: (g) => lines(g, L, 0, 0, "B") });
    }
    for (const key of keys) {
      const on = key === worn;
      const plan = pickPlan(key, w, on, facts.level);
      const p = parseItemKey(key)!;
      const { y: by, h: bh, ...room } = PICK_BUTTON;
      const b = on ? room.remove : room.equip;
      blocks.push({
        key, h: plan.h, gap: 1,
        own: (y) => (
          <Fragment key={key}>
            <Tap
              className="keep-pick" x={BODY.x} y={y} w={w} h={plan.h} hold={grab({ key, slot, worn: on }, true)}
              label={`${p.line.name}, ${p.quality}, ${p.star} star. ${describeItemKey(key, facts.level).join(". ")}. ${on ? "Equipped" : "View"}`} onTap={() => onRead(key)}
            >
              <PixelCanvas w={w} h={plan.h} deps={[pieces, key, on]} draw={(g) => drawPick(g, pieces, w, plan, on)} />
            </Tap>
            <Tap className="keep-act keep-small" x={BODY.x + w - b.x} y={y + by} w={b.w} h={bh} label={`${on ? "Remove" : "Equip"} ${p.line.name}`} onTap={() => (on ? onTakeOff(slot) : onWear(key))}>
              <PixelCanvas w={b.w} h={bh} deps={[on]} draw={(g) => button(g, 0, 0, b.w, bh - 1, on ? "REMOVE" : "EQUIP", on ? "iron" : "gold")} />
            </Tap>
          </Fragment>
        ),
      });
    }
    blocks[blocks.length - 1].gap = 7;
  } else if (facts.gear.length) {
    const L = listed(facts.gear, w - 1);
    blocks.push(title("EQUIPMENT"));
    blocks.push({ key: "gear", h: listHeight(L), gap: 5, say: facts.gear.join(". "), deps: [facts], draw: (g) => drawList(g, L, 1, 0) });
  }

  const t = TENDENCIES[def.tendency ?? "brawler"];
  const role = roleLines(def.role, t.name, w);
  const blurb = wrapText(t.blurb, w);
  blocks.push({ key: "role", className: "detail-role px-label", h: role.h, gap: 1, say: `${def.role}. ${t.name}.`, deps: [defId], draw: (g) => drawRole(g, def.role, t.name, role.beside) });
  blocks.push({ key: "blurb", className: "detail-tendency-blurb px-label", h: blurb.length * LINE, gap: 4, say: t.blurb, deps: [defId], draw: (g) => lines(g, blurb, 0, 0, "B") });
  // (What it does by nature goes with that, not with what it has learned.)
  if (def.nature) {
    const { name, text: does } = def.nature;
    const L = wrapText(`${name}: ${does}`, w);
    blocks[blocks.length - 1].gap = 2;
    blocks.push({ key: "nature", className: "detail-nature px-label", h: L.length * LINE, gap: 4, say: L.join(" "), deps: [defId], draw: (g) => {
      lines(g, L, 0, 0, "B");
      text(g, `${name}:`, 0, 0, "E", { shadow: "K" });
    } });
  }
  if (facts.xp) {
    const { into, need } = facts.xp;
    blocks.push({
      key: "xp", className: "detail-xp px-label", h: XP_H, gap: 5, deps: [into, need],
      say: need === null ? "Max level" : `${into} of ${need} XP to level ${facts.level + 1}`,
      draw: (g) => drawXp(g, w, into, need, facts.level),
    });
  }
  if (stones) blocks.push(...stones);
  return stack(blocks, 7, 0);
}

/** Its numbers, then everything it can do. */
export function skillBlocks(facts: UnitFacts): Blocks {
  const { w } = BODY;
  const blocks: Block[] = [{
    key: "stats", className: "detail-stats px-label", h: facts.stats.length * STAT_H + 1, gap: 3, deps: [facts],
    say: facts.stats.map((s) => `${s.label} ${s.value}${s.bonus ? ` (${s.bonus})` : ""}`).join(". "),
    draw: (g) => facts.stats.forEach((s, i) => drawStat(g, w, 1 + i * STAT_H, s)),
  }];
  for (const s of facts.skills) {
    const plan = skillPlan(s, w);
    blocks.push({
      key: s.name, className: "detail-section px-label", h: plan.h, gap: 3, deps: [facts],
      say: `${s.name}, ${s.kind.toLowerCase()}. ${plan.meta.map((m) => m.s).join(", ")} ${s.text}${s.rank ? ` ${s.rank}` : ""}`,
      draw: (g) => drawSkill(g, w, s, plan),
    });
  }
  return stack(blocks, 5, 3);
}

// --- its buttons ------------------------------------------------------------

interface FootPlan {
  h: number;
  /** How to earn a unit no gold buys. */
  hint: string[];
}
export function footPlan(p: UnitDetailProps): FootPlan {
  const hint = !p.readonly && p.locked && p.lockHint ? wrapText(p.lockHint, COL - 28) : [];
  return { hint, h: hint.length ? hint.length * LINE + 30 : 24 };
}

function Foot({ plan: { h, hint }, x, y, ...p }: UnitDetailProps & { plan: FootPlan; x: number; y: number }) {
  const price = p.unlockPrice ?? UNLOCK_PRICES[getUnitDef(p.defId).rarity];
  const alone = !!p.readonly || !p.onToggle || hint.length > 0;
  const [bx, bw] = [60, COL - 63];
  const offer = deckOffer(p.deck, p.defId);
  const buy = (p.gold ?? 0) >= price;
  const [say, label, kind, coins]: [string, string, ButtonKind, string?] = p.locked
    ? buy ? [`Unlock for ${amount(price)} gold`, "UNLOCK", "gold", amount(price)] : [`Need ${amount(price)} gold`, "NEED", "off", amount(price)]
    : offer === "in" ? ["In deck: tap to take it out", "", "iron"]
    : offer === "add" ? ["Add to deck", "ADD TO DECK", "gold"]
    : offer === "full" ? ["Deck full", "DECK FULL", "off"] : ["1 Legendary max", "1 LEGENDARY MAX", "off"];
  return (
    <Box x={x} y={y} w={COL} h={h}>
      <Box className={hint.length ? "detail-lockhint px-label" : "px-label"} x={0} y={0} w={COL} h={hint.length ? h - 22 : h}>{hint.length > 0 && <p className="px-sr">{p.lockHint}</p>}</Box>
      <Box className="keep-back px-label" x={0} y={0} w={COL} h={h}>
        <PixelCanvas
          w={COL} h={h} deps={[hint.join()]}
          draw={(g) => {
            plate(g, 0, 0, COL, h, "b", "d", "a");
            if (!hint.length) return;
            icon(g, ICONS.lock, 7, (hint.length * LINE) >> 1);
            lines(g, hint, 21, 5, "D");
          }}
        />
      </Box>
      <Tap className="keep-act" x={3} y={h - 21} w={alone ? COL - 6 : 54} h={18} label="Close" onTap={p.onClose}>
        <PixelCanvas w={alone ? COL - 6 : 54} h={18} deps={[]} draw={(g) => button(g, 0, 0, alone ? COL - 6 : 54, 17, "CLOSE", "iron")} />
      </Tap>
      {!alone && (
        <Tap
          className="keep-act" x={bx} y={h - 21} w={bw} h={18} label={say} disabled={kind === "off"}
          onTap={() => {
            if (p.locked) return p.onBuy?.();
            p.onToggle?.(p.defId);
            p.onClose();
          }}
        >
          <PixelCanvas
            w={bw} h={18} deps={[label, kind, coins]}
            draw={(g) => {
              button(g, 0, 0, bw, 17, label, kind, coins);
              if (label) return;
              const at = (bw - textWidth("IN DECK", "bold") - 11) >> 1;
              icon(g, MARK.check, at, 5);
              text(g, "IN DECK", at + 11, 5, "l", { face: "bold", shadow: "k" });
            }}
          />
        </Tap>
      )}
    </Box>
  );
}

// --- reading a piece before wearing it --------------------------------------

const SHEET_W = 175;
function Sheet({ itemKey, slot, defId, level, items, loadouts, pieces, page, onEquip, onUnequip, onClose }: {
  itemKey: ItemKey; slot: ItemSlot; defId: string; level: number; items: Record<string, number>; loadouts: ItemLoadouts; pieces: Pieces | null;
  page: { view: number; rows: number }; onEquip: () => void; onUnequip: () => void; onClose: () => void;
}) {
  const p = parseItemKey(itemKey)!;
  const q = RARITY_INK[p.quality];
  const w = SHEET_W;
  const worn: ItemLoadout[ItemSlot] = loadouts[defId]?.[slot];
  const on = worn === itemKey;
  // What it would take the place of: an occupied slot swaps silently otherwise.
  const old = !on && worn ? parseItemKey(worn) : null;
  const wearers = holdersOf(loadouts, itemKey).filter((id) => id !== defId).map((id) => getUnitDef(id).name);
  const have = `Owned \u00d7${items[itemKey] ?? 0}${wearers.length ? ` \u00b7 worn by ${wearers.join(", ")}` : ""}`;
  const effects = describeItemKey(itemKey, level);

  const side = w - 62 - 8;
  const name = wrapText(p.line.name, side, "bold");
  const facts = [...wrapText(`${q.name} ${slot.toUpperCase()}`, side).map((s) => ({ s, ink: q.c })), ...(p.line.dungeonId ? [{ s: "Dungeon relic", ink: "B" as const }] : []), ...wrapText(have, side).map((s) => ({ s, ink: "B" as const }))];
  const desc = wrapText(p.line.desc, w - 18);
  const does = listed(effects, w - 20);
  const note = on ? wrapText(`Already in this unit's ${slot} slot.`, w - 18) : [];
  const swap = old ? starred(`Replaces ${old.line.name}`, old.star, w - 18) : null;
  const descY = 9 + Math.max(47, name.length * 10 + 2 + facts.length * LINE) + 7;
  const doesY = descY + desc.length * LINE + 6;
  const noteY = doesY + listHeight(does, 2) + 3;
  const tail = note.length || swap?.L.length || 0;
  const h = noteY + (tail ? tail * LINE + 5 : 0) + 28;

  return (
    <Paper w={w} h={h} page={page} label={`${p.line.name} details`} onClose={onClose}>
      <Box className="px-label" x={-1} y={-1} w={w + 2} h={h + 2}>
        <PixelCanvas
          w={w + 2} h={h + 2} deps={[pieces, itemKey, have, worn]}
          draw={(g) => {
            g.save();
            g.translate(1, 1);
            frame(g, 0, 0, w, h, p.quality);
            nails(g, 6, 4, w - 12, 12);
            boxed(g, pieces, itemKey, 8, 9, 48, 47, 37, "full");
            stars(g, 32, 48, p.star);
            name.forEach((l, i) => text(g, l, 62, 11 + i * 10, "D", { face: "bold", shadow: "K" }));
            facts.forEach(({ s, ink }, i) => text(g, s, 62, 12 + name.length * 10 + i * LINE, ink, { shadow: "K" }));
            lines(g, desc, 9, descY, "C");
            drawList(g, does, 11, doesY, 2);
            lines(g, note, 9, noteY, "B");
            if (swap) drawStarred(g, swap, 9, noteY, "E");
            g.restore();
          }}
        />
      </Box>
      <p className="px-sr">{`${have}. ${p.line.desc} ${effects.join(". ")}. ${note.join(" ")}${old ? `Replaces ${old.line.name}.` : ""}`}</p>
      <Tap className="keep-act" x={8} y={h - 26} w={58} h={19} label="Close" onTap={onClose}>
        <PixelCanvas w={58} h={19} deps={[]} draw={(g) => button(g, 0, 0, 58, 18, "CLOSE", "iron")} />
      </Tap>
      <Tap className="keep-act" x={71} y={h - 26} w={w - 79} h={19} label={on ? "Remove" : "Equip"} onTap={on ? onUnequip : onEquip}>
        <PixelCanvas w={w - 79} h={19} deps={[on]} draw={(g) => button(g, 0, 0, w - 79, 18, on ? "REMOVE" : "EQUIP", on ? "iron" : "gold")} />
      </Tap>
    </Paper>
  );
}
