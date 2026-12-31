// ============================================================================
// Collection in the pixel look: the armoury of the Black Keep. HubScreen owns
// every rule; this draws the active warband on its pedestals (they stay put
// while there is room), the warband and filter plate under them, and the cards
// scrolling beneath. A wider window shows more of the hall and more cards to a
// row.
// ============================================================================

import { wornRarity } from "@/assets/wardrobe";
import { useContext, useEffect, useMemo, useRef, useState, type CSSProperties, type MouseEvent, type ReactNode, type RefObject } from "react";
import type { ItemLoadout, ItemLoadouts, Rarity } from "@/types";
import { getUnitDef } from "@/data/units";
import { ITEM_SLOTS, parseItemKey } from "@/data/items";
import { RARITIES, RARITY_ORDER } from "@/data/rarities";
import { MAX_DECK } from "@/utils/constants";
import { fetchFirst } from "@/assets/imageSprites";
import { playSfx } from "@/audio/sfx";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { onlyTarget } from "@/meta/armoury";
import { useCarry, type Carry } from "@/components/armoury/useCarry";
import { button, clipped, ellipse, icon, ICONS, plate, rarityFrame, RARITY_INK, rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintRoom, usePanelsAhead, useRoom } from "./art";
import { useClock, useMotion } from "./clock";
import { armouryLayout, CARD, CARD_FOOT, HALL_TOP, OFF, PED, placeUnder, PLATE, inView, sidestep, STAGE, type PageFit } from "./fit";
import { KeepScale, Lane, Purses, usePage, useReveal } from "./parts";
import { drawHeld, drawUnit, GRIP, heightOf, paceOf, reachOf, SWING } from "./sprites";
import { ART, chip, chipWidth, fitted, gearMarks, glow, goldPrice, knob, stud, studWidth, pedestalName } from "./ui";

export interface BarButton {
  label: string;
  /** "gold" = the highlighted second action (Use / Remove / Unlock / Yes);
   *  "off" = shown but dimmed (Unlock when gold is short — still tappable so
   *  it can say how much is needed). */
  tone?: "plain" | "gold" | "off";
  ariaLabel?: string;
  onClick: () => void;
}

/** The two small buttons under an enlarged unit. */
export interface BarSpec {
  buttons: BarButton[];
  /** A one-line question above the buttons (the Unlock confirm). */
  prompt?: string;
}

export interface CardView {
  id: string;
  owned: boolean;
  level: number;
  loadout: ItemLoadout | undefined;
  /** Locked: its price in gold, or null while its quest isn't done. */
  price: number | null;
  affordable: boolean;
}
interface Props {
  deck: string[];
  warbandIndex: number;
  warbandCount: number;
  onSwitchWarband: (i: number) => void;
  /** The enlarged unit, on a pedestal or in the cards, and its bar. */
  selected: string | null;
  bar: BarSpec | null;
  /** The card waiting for a pedestal, and the only one it may take. */
  placing: string | null;
  onlyTarget: string | null;
  flash: string | null;
  loadouts: ItemLoadouts;
  unworn: number;
  /** Whoever can go up a quality: marked, and its page says how. */
  rising: readonly string[];
  gold: number;
  shards: number;
  /** Words for the lane: what to do next, or what just happened. */
  tip: string;
  notice: { text: string; warn: boolean } | null;
  dragEnabled: boolean;
  onTapUnit: (id: string) => void;
  onTapEmpty: () => void;
  /** Carried from one pedestal to another, and from the cards to a pedestal. */
  onSwap: (from: number, to: number) => void;
  onDropCard: (id: string, on: number) => void;
  /** Carried off the pedestals and let go. */
  onTakeOut: (id: string) => void;
  onOpenBag: () => void;
  scope: "owned" | "all";
  rarity: Rarity | null;
  onScope: (s: "owned" | "all") => void;
  onRarity: (r: Rarity) => void;
  cards: CardView[];
  onTapCard: (id: string) => void;
  /** Said where the cards would be when there are none. */
  emptyText: string;
  onBackground: (e: MouseEvent) => void;
}

/** The row they stand on. */
const FEET = 94;
/** The part of a pedestal and whoever stands there that can be pressed. */
const STAND = { y: 34, w: 46, h: 80 };

/** A unit in the hand: off its pedestal `from`, or (-1) out of its card. */
interface Lifted {
  id: string;
  from: number;
}
type Grab = Carry<Lifted>["grab"];
/** Who has just been let go, when (seconds, the menus' clock), and from how many rows up. */
interface Landed {
  id: string;
  at: number;
  high: number;
}
const LANDING = 0.34;
/** Rows it is above its pedestal, or its box, at the time `t`: down, and one small hop. */
function fall(landed: Landed, t: number): number {
  const a = t - landed.at;
  if (a >= LANDING) return 0;
  if (a < 0.14) return Math.round(landed.high * (1 - (Math.max(0, a) / 0.14) ** 2));
  return a < 0.2 ? 0 : Math.round(3 * Math.sin(((a - 0.2) / 0.14) * Math.PI));
}

export function KeepArmoury(p: Props) {
  const rootRef = useRef<HTMLDivElement>(null);
  const page = usePage(rootRef);
  usePanelsAhead();
  const { cols, view, mid } = page;
  const at = armouryLayout(page, p.cards.length);
  const onPedestal = p.selected && p.deck.includes(p.selected) ? p.selected : null;

  const stageRef = useRef<HTMLElement>(null);
  const carry = useCarry<Lifted>({
    enabled: p.dragEnabled,
    over: (x, y, { from }) => {
      const r = stageRef.current?.getBoundingClientRect();
      if (!r) return null;
      const q = STAGE / r.height;
      const place = placeUnder((x - r.left) * q - mid, (y - r.top) * q, from, p.deck.length);
      return place === null ? null : String(place);
    },
    onPick: () => playSfx("uiSelect"),
    onDrop: ({ id, from }, to) => {
      if (to === OFF) p.onTakeOut(id);
      else if (to === null) playSfx("uiClose"); // back to where it was
      else if (from < 0) p.onDropCard(id, Number(to));
      else p.onSwap(from, Number(to));
      setLanded({ id, at: performance.now() / 1000, high: to === OFF || (to === null && from < 0) ? 8 : from < 0 ? 11 : 5 });
    },
  });
  // Let go, it drops the last bit onto its pedestal, or into its box.
  const [landed, setLanded] = useState<Landed | null>(null);
  useEffect(() => {
    if (!landed) return;
    const t = window.setTimeout(() => setLanded(null), LANDING * 1000 + 100);
    return () => clearTimeout(t);
  }, [landed]);
  const { held } = carry;
  const off = carry.to === OFF;
  const to = carry.to === null || off ? -1 : Number(carry.to);

  // The chosen card's bar may open under the tab bar: bring it into view.
  const chosen = held ? -1 : p.cards.findIndex((c) => c.id === p.selected);
  const spot = chosen < 0 ? null : at.at(chosen).y;
  useReveal(rootRef, spot !== null ? [STAGE + spot - 12, STAGE + spot + CARD.h + 47] : (p.placing || held) && !at.pinned ? [0, STAGE] : null, at.pinned ? STAGE : 0);

  return (
    <div className="screen px-screen keep-page armoury" ref={rootRef} onClick={p.onBackground}>
      <h1 className="px-sr">Collection</h1>
      <LowerWall page={page} from={at.pinned ? STAGE : 0} />
      <Stage {...p} page={page} pinned={at.pinned} selected={onPedestal} stageRef={stageRef} grab={carry.grab} held={held} to={to} landed={landed} />
      <div className="keep-under" ref={carry.list} style={{ height: `calc(${at.under} * var(--u))` }}>
        {p.cards.map((c, i) => (
          <Card
            key={c.id} {...c} {...at.at(i)} selected={p.selected === c.id} placing={p.placing === c.id} flash={p.flash === c.id} up={p.rising.includes(c.id)} onTap={p.onTapCard}
            grab={c.owned ? carry.grab : undefined} away={held?.id === c.id} landed={landed?.id === c.id ? landed : null}
            bar={p.selected === c.id && p.bar && !held ? <Bar {...p.bar} cx={CARD.w >> 1} y={CARD.h + 9} lo={2 - at.at(i).x} hi={view - 2 - at.at(i).x} /> : undefined}
          />
        ))}
        {p.cards.length === 0 && (
          <Box x={mid} y={24} w={195} h={20}>
            <PixelCanvas
              w={195} h={20} deps={[p.emptyText]}
              draw={(g) => wrapText(p.emptyText, 180).forEach((l, i) => text(g, l, 97, 1 + i * 10, "C", { align: "center", shadow: "K" }))}
            />
            <span className="px-sr">{p.emptyText}</span>
          </Box>
        )}
      </div>
      <Lane cols={cols} view={view} warn={p.notice?.warn}>{p.notice?.text ?? p.tip}</Lane>
      {held && <Ghost key={held.id} lifted={held} carry={carry} off={off} />}
    </div>
  );
}

/** The wall behind the cards: it stays while they scroll. */
function LowerWall({ page: { cols, tall, mid }, from }: { page: PageFit; from: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = useRoom("hall", cols);
  const rows = Math.max(1, tall - from);
  useClock(
    ref, 0,
    () => {
      const g = ref.current?.getContext("2d");
      if (g && art) paintRoom(g, "hall", art, { cols, rows, mid, top: HALL_TOP + STAGE }, 0);
    },
    [art, cols, rows, mid]
  );
  return (
    <div className="keep-wall">
      <Box x={0} y={from} w={cols} h={rows}><canvas ref={ref} width={cols} height={rows} className="px-canvas" aria-hidden /></Box>
    </div>
  );
}

// --- the pedestals ----------------------------------------------------------

function Stage(p: Props & { page: PageFit; pinned: boolean; stageRef: RefObject<HTMLElement>; grab: Grab; held: Lifted | null; to: number; landed: Landed | null }) {
  const { deck, stageRef, held, to, landed, selected, page: { cols, view, mid } } = p;
  useSpriteEpoch(); // (how far they reach is known once their pictures are here)
  const dragging = !!held;
  // A card in the hand is one waiting for a pedestal, too.
  const placing = held ? (held.from < 0 ? held.id : null) : p.placing;
  const only = held && placing ? onlyTarget(deck, placing) : p.onlyTarget;
  const legal = (id: string) => !!placing && (!only || only === id);

  return (
    <section ref={stageRef} style={{ height: `calc(${STAGE} * var(--u))` }} className={`keep-stage${p.pinned ? " pinned" : ""}${dragging ? " dragging" : ""}`} aria-label="Warband">
      <Hall
        cols={cols} view={view} mid={mid} deck={deck}
        lit={deck.map((id, i) => (held ? to === i && (!placing || legal(id)) : id === selected || legal(id) || p.flash === id))}
        grey={deck.map((id) => !!placing && !legal(id))}
        lifted={held ? (placing && !legal(deck[to]) ? -1 : to) : selected ? deck.indexOf(selected) : -1}
        away={held ? held.from : -1}
        calls={held && placing && !only ? deck.length : -1} here={!!held && to === deck.length}
        landed={landed}
      />
      <Purses left={0} right={view - 4} gold={p.gold} shards={p.shards} />
      <Names cols={cols} mid={mid} deck={deck} loadouts={p.loadouts} />
      {Array.from({ length: MAX_DECK }, (_, i) => {
        const id = deck[i];
        const x = placeOf(mid, i, view, id);
        if (!id) return <Tap key={i} className="armoury-empty" x={x - 23} y={48} w={46} h={78} label="Empty warband slot" onTap={p.onTapEmpty}>{null}</Tap>;
        return (
          <div key={i} className="keep-slot">
            <button
              type="button" className="px-tap armoury-stand" style={boxStyle({ x: x - (STAND.w >> 1), ...STAND })} aria-pressed={selected === id}
              aria-label={placing ? `Put ${getUnitDef(placing).name} in place of ${getUnitDef(id).name}` : `Select ${getUnitDef(id).name}`}
              {...p.grab({ id, from: i })}
              onClick={() => p.onTapUnit(id)}
            />
            {p.rising.includes(id) && <Up x={x + 12} y={42} />}
            <Box className="armoury-plaque" x={x - 23} y={113} w={46} h={28}>
              {ITEM_SLOTS.map((slot, n) => {
                const worn = p.loadouts[id]?.[slot];
                const line = worn ? parseItemKey(worn)?.line : undefined;
                return <span key={slot} className={`gear-pip ${slot}`} title={line ? line.name : `Empty ${slot} slot`} style={boxStyle({ x: 11 + n * 9, y: 20, w: 7, h: 8 })} />;
              })}
            </Box>
            {selected === id && !dragging && p.bar && (
              <div className="armoury-bar-anchor"><Bar {...p.bar} cx={x} y={95} lo={2} hi={view - 2} /></div>
            )}
          </div>
        );
      })}
      <Plate {...p} />
      {dragging && <span className="px-sr" role="status">Drop on a pedestal</span>}
    </section>
  );
}

/** The middle of whoever stands on that pedestal, or of the pedestal while it is free. */
const placeOf = (mid: number, i: number, view: number, id?: string): number => inView(mid + PED(i), view, (id && reachOf(id)) || [0, 0]);
/** The hall and the four who stand in it, breathing. */
function Hall({ cols, view, mid, deck, lit, grey, lifted, away, calls, here, landed }: {
  cols: number; view: number; mid: number; deck: string[]; lit: boolean[]; grey: boolean[]; lifted: number;
  /** Whose unit is in the hand; the free place that waits for the one that is, and it is over it. */
  away: number; calls: number; here: boolean;
  landed: Landed | null;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = useRoom("hall", cols);
  const epoch = useSpriteEpoch();
  const { life, weather } = useMotion();
  const who = deck.join();
  useEffect(() => fetchFirst(who ? who.split(",") : []), [who]);
  useClock(
    ref, life ? paceOf(landed ? FPS * 3 : FPS, deck) : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art) return;
      paintRoom(g, "hall", art, { cols, rows: STAGE, mid, top: HALL_TOP }, weather ? t : 0);
      for (let i = 0; i < MAX_DECK; i++) {
        const id = deck[i];
        const x = placeOf(mid, i, view, id);
        if (!id) {
          if (i === calls) {
            if (here) ellipse(g, x, FEET - 1, 15, 4, "E", 2);
            ring(g, x, FEET - 1, 17, 5, here ? "F" : "E", !here);
          }
          rect(g, x - 5, FEET - 9, 11, 5, "k");
          rect(g, x - 2, FEET - 12, 5, 11, "k");
          rect(g, x - 4, FEET - 8, 9, 3, "x");
          rect(g, x - 1, FEET - 11, 3, 9, "x");
          rect(g, x - 4, FEET - 8, 9, 1, "H");
          rect(g, x - 1, FEET - 11, 1, 9, "H");
          continue;
        }
        ellipse(g, x, FEET - 1, 12, 3, "K", 2);
        const up = i === lifted ? 3 : life && landed && id === landed.id ? fall(landed, t) : 0;
        if (i !== away) drawUnit(g, id, x, FEET - up, t, { lag: i * 3, lit: lit[i], grey: grey[i] });
      }
    },
    [art, cols, view, mid, who, lit.join(), grey.join(), lifted, away, calls, here, landed, life, epoch, weather]
  );
  return <Box x={0} y={0} w={cols} h={STAGE}><canvas ref={ref} width={cols} height={STAGE} className="px-canvas" aria-hidden /></Box>;
}

/** The edge of a pedestal's top, lit: here is room. */
function ring(g: Ctx, cx: number, cy: number, rx: number, ry: number, c: Ink, dashed: boolean): void {
  const inside = (i: number, j: number) => (i * i) / (rx * rx) + (j * j) / (ry * ry) <= 1.02;
  for (let j = -ry; j <= ry; j++) {
    for (let i = -rx; i <= rx; i++) {
      if (!inside(i, j) || (inside(i - 1, j) && inside(i + 1, j) && inside(i, j - 1) && inside(i, j + 1))) continue;
      if (!dashed || ((i + rx) >> 1) % 2 === 0) rect(g, cx + i, cy + j, 1, 1, c);
    }
  }
}

/** Who stands there, on one line or two, and what each of them wears. */
function Names({ cols, mid, deck, loadouts }: { cols: number; mid: number; deck: string[]; loadouts: ItemLoadouts }) {
  const worn = deck.map((id) => ITEM_SLOTS.map((s) => loadouts[id]?.[s] ?? "").join()).join("|");
  return (
    <Box className="px-label" x={0} y={108} w={cols} h={PLATE - 108}>
      <PixelCanvas
        w={cols} h={PLATE - 108} deps={[mid, deck.join(), worn]}
        draw={(g) => {
          for (let i = 0; i < MAX_DECK; i++) {
            const id = deck[i];
            const x = mid + PED(i);
            const lines = pedestalName(id ? getUnitDef(id).name : "Empty");
            lines.forEach(({ s, face }, j) => {
              text(g, s, x, (lines.length > 1 ? 7 : 12) + j * 9, id ? "D" : "6", { align: "center", outline: "K", face });
            });
            if (id) gearMarks(g, x - 11, 26, loadouts[id]);
          }
        }}
      />
    </Box>
  );
}

/** Rows of its picture over its head, for what it waves about, and under its feet. */
const OVER = 25;
const UNDER = 14;
/** The one in the hand: pulled up out of its box, a size bigger, it kicks and squirms,
 *  and swings behind as it is carried about. Off a pedestal it stays in the hand just the
 *  way it was taken: hung up by the collar like the others, it dropped half its height
 *  first, which felt wrong for a swap with its neighbour (the user, 2026-12-27). */
function Ghost({ lifted: { id, from }, carry, off }: { lifted: Lifted; carry: Carry<Lifted>; off: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const k = useContext(KeepScale);
  const epoch = useSpriteEpoch();
  const { life } = useMotion();
  // Bigger by whole screen pixels, so its own stay square.
  const dpr = window.devicePixelRatio || 1;
  const u = Math.max(k, Math.round(k * dpr * 1.25) / dpr);
  const up = heightOf(id) || 50;
  const half = Math.max(...(reachOf(id) ?? [24, 24])) + SWING + 6;
  const [w, h] = [half * 2, OVER + up + UNDER];
  // Its middle and its feet from the hand, in its own rows, and how far under the top of
  // its head the hand is. Taken once, when it is picked up.
  const [hold] = useState(() => {
    const { grip, touch } = carry;
    const at = carry.at.current ?? { x: 0, y: 0 };
    const box = grip?.box ?? new DOMRect(at.x, at.y);
    const [mx, my] = [box.left + box.width / 2, box.bottom - (from < 0 ? CARD_FOOT : STAND.y + STAND.h - FEET) * k];
    let x = 0;
    let y = touch ? -5 : up - GRIP; // over a finger, which would hide it; by the collar with a mouse
    let by = GRIP;
    if (from >= 0 && grip) {
      x = Math.round((mx - grip.x) / u);
      y = Math.round((my - grip.y - (touch ? 8 : 4) * k) / u);
      by = Math.max(GRIP, Math.min(Math.round(up * 0.6), up - y));
    }
    // It starts just where it stood.
    const s = k / u;
    return { x, y, by, start: { "--fx": `${mx - at.x - x * u * s}px`, "--fy": `${my - at.y - y * u * s}px`, "--fs": s } };
  });
  const tag = textWidth("REMOVE", "bold") + 10;
  const swing = useRef({ x: NaN, lean: 0 });
  useClock(
    ref, life ? 24 : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      const s = swing.current;
      const x = carry.at.current?.x ?? 0;
      const went = Number.isNaN(s.x) ? 0 : (x - s.x) / u;
      s.x = x;
      s.lean += (Math.max(-15, Math.min(15, went * 2)) - s.lean) * 0.3;
      g.clearRect(0, 0, w, h);
      ellipse(g, half - Math.round(s.lean * 0.6), h - 5, 11, 3, "K", 2);
      drawHeld(g, id, half, OVER + hold.by, t, life ? s.lean : 0, !life, hold.by);
    },
    [id, w, h, life, epoch]
  );
  return (
    <div className="keep-ghost" ref={carry.ghost} aria-hidden>
      <div className={`keep-held${from < 0 ? "" : " stood"}`} style={{ ...hold.start, "--u": `${u}px` } as CSSProperties}>
        <Box x={hold.x - half} y={hold.y - OVER - up} w={w} h={h}><canvas ref={ref} width={w} height={h} className="px-canvas" /></Box>
        {off && (
          <Box className="keep-pop" x={hold.x - (tag >> 1)} y={hold.y + 3} w={tag} h={13}>
            <PixelCanvas w={tag} h={13} deps={[tag]} draw={(g) => button(g, 0, 0, tag, 12, "REMOVE", "iron")} />
          </Box>
        )}
      </div>
    </div>
  );
}

// --- the plate --------------------------------------------------------------

function Plate(p: Props & { page: PageFit }) {
  const { cols, mid } = p.page;
  const bagW = studWidth(String(p.unworn));
  // (Six of them side by side, on the narrowest phone too.)
  let x = 1;
  const filters: { key: string; label: string; on: boolean; ink?: Ink; go: () => void }[] = [
    { key: "owned", label: "Owned", on: p.scope === "owned", go: () => p.onScope("owned") },
    { key: "all", label: "All", on: p.scope === "all", go: () => p.onScope("all") },
    ...RARITY_ORDER.map((r) => ({ key: r, label: RARITIES[r].label, on: p.rarity === r, ink: QUALITY[r], go: () => p.onRarity(r) })),
  ];
  return (
    <>
      <Box className="px-label" x={0} y={PLATE} w={cols} h={STAGE - PLATE}>
        <PixelCanvas
          w={cols} h={STAGE - PLATE} deps={[mid, p.deck.length]}
          draw={(g) => {
            plate(g, -2, 0, cols + 4, STAGE - PLATE, "a", "b", "K");
            text(g, "WARBAND", mid + 5, 7, "C", { shadow: "K" });
            text(g, `${p.deck.length}/${MAX_DECK}`, mid + 107, 7, "B");
          }}
        />
      </Box>
      <Box className="armoury-wbsel" x={mid + 3} y={PLATE + 1} w={124} h={18}>
        <span className="px-sr">{`Warband, ${p.deck.length} of ${MAX_DECK}`}</span>
        {Array.from({ length: p.warbandCount }, (_, i) => (
          <Tap key={i} className="keep-small" x={49 + i * 17} y={2} w={15} h={16} label={`Warband ${i + 1}`} pressed={i === p.warbandIndex} onTap={() => p.onSwitchWarband(i)}>
            <PixelCanvas w={15} h={16} deps={[i === p.warbandIndex]} draw={(g) => knob(g, 0, 0, 15, i === p.warbandIndex ? "ember" : "iron", String(i + 1))} />
          </Tap>
        ))}
      </Box>
      <Tap className="armoury-satchel keep-small" x={mid + 146} y={PLATE + 3} w={44} h={16} label={`Open the bag (${p.unworn} unworn)`} onTap={p.onOpenBag}>
        <PixelCanvas
          w={44} h={16} deps={[]}
          draw={(g) => {
            button(g, 0, 0, 44, 15, "", "iron");
            icon(g, ART.bag, 6, 3);
            text(g, "BAG", 18, 4, "D", { face: "bold", shadow: "k" });
          }}
        />
        {p.unworn > 0 && (
          <Box className="keep-pip" x={48 - bagW} y={-4} w={bagW} h={11}>
            <PixelCanvas w={bagW} h={11} deps={[p.unworn]} draw={(g) => stud(g, 0, 0, String(p.unworn))} />
          </Box>
        )}
      </Tap>
      <div role="group" aria-label="Filter units">
        {filters.map((f) => {
          const w = chipWidth(f.label, true);
          const left = x;
          x += w + 1;
          return (
            <button
              key={f.key} type="button" className="px-tap keep-chip" aria-pressed={f.on} aria-label={f.label}
              style={boxStyle({ x: mid + left, y: PLATE + 20, w, h: 13 })} onClick={f.go}
            >
              <PixelCanvas w={w} h={13} deps={[f.on, f.label]} draw={(g) => chip(g, f.label, f.on, f.ink, true)} />
            </button>
          );
        })}
      </div>
    </>
  );
}
const QUALITY: Record<Rarity, Ink> = { uncommon: "l", rare: "u", epic: "v", legendary: "H" };

// --- Info / Use, Equip / Remove ---------------------------------------------

const KIND = { plain: "iron", gold: "gold", off: "off" } as const;
/** The bar under a chosen unit, the same on a pedestal and under a card. */
function Bar({ prompt, buttons, cx, y, lo, hi }: BarSpec & { cx: number; y: number; lo: number; hi: number }) {
  const widths = buttons.map((b) => Math.max(35, textWidth(b.label.toUpperCase(), "bold") + 10));
  const row = widths.reduce((a, b) => a + b + 2, 4);
  const w = Math.max(row, prompt ? textWidth(prompt, "bold") + 12 : 0);
  const head = prompt ? 12 : 0;
  const h = head + 19;
  const x = Math.max(lo, Math.min(hi - w, cx - (w >> 1)));
  let left = (w - row + 6) >> 1;
  const stop = (e: { stopPropagation: () => void }) => e.stopPropagation();
  return (
    <div className="px-box armoury-bar" style={boxStyle({ x, y, w, h })} onClick={stop} onPointerDown={stop} role="group">
      <Box className="px-label" x={0} y={-3} w={w} h={h + 4}>
        <PixelCanvas
          w={w} h={h + 4} deps={[prompt, cx - x]}
          draw={(g) => {
            rect(g, 2, h + 3, w - 2, 1, "K");
            plate(g, 0, 3, w, h);
            rect(g, cx - x - 1, 0, 3, 3, "k");
            rect(g, cx - x, 1, 1, 3, "c");
            if (prompt) text(g, prompt, w >> 1, 7, "H", { face: "bold", align: "center", shadow: "K" });
          }}
        />
      </Box>
      {prompt && <span className="px-sr">{prompt}</span>}
      <span className="armoury-bar-row">
        {buttons.map((b, i) => {
          const at = left;
          left += widths[i] + 2;
          return (
            <Tap key={b.label} className="keep-act" x={at} y={head + 3} w={widths[i]} h={14} label={b.ariaLabel ?? b.label} onTap={b.onClick}>
              <PixelCanvas w={widths[i]} h={14} deps={[b.label, b.tone]} draw={(g) => button(g, 0, 0, widths[i], 13, b.label.toUpperCase(), KIND[b.tone ?? "plain"])} />
            </Tap>
          );
        })}
      </span>
    </div>
  );
}

/** An ember stud: something on its page waits for you. */
const Up = ({ x, y }: { x: number; y: number }) => (
  <Box className="keep-pip" x={x} y={y} w={11} h={11}><PixelCanvas w={11} h={11} deps={[]} draw={(g) => stud(g, 0, 0, "!")} /></Box>
);

// --- a card -----------------------------------------------------------------

/** Room round a card on its canvas, for the ember line and to grow when chosen. */
const PAD = { x: 6, top: 7, foot: 7 };
const FULL: CSSProperties = boxStyle({ x: 0, y: 0, ...CARD });

interface CardProps extends CardView {
  x: number;
  y: number;
  selected: boolean;
  placing: boolean;
  flash: boolean;
  onTap: (id: string) => void;
  up: boolean;
  /** One you own can be picked up; `away`: it is in the hand, and its box is empty. */
  grab?: Grab;
  away: boolean;
  /** Just let go: it drops back in. */
  landed: Landed | null;
  bar?: ReactNode;
}
function Card({ id, owned, level, loadout, price, affordable, x, y, selected, placing, flash, up, onTap, grab, away, landed, bar }: CardProps) {
  const def = getUnitDef(id);
  const ref = useRef<HTMLCanvasElement>(null);
  const epoch = useSpriteEpoch();
  const [cw, ch] = [CARD.w + PAD.x * 2, CARD.h + PAD.top + PAD.foot];
  const worn = ITEM_SLOTS.map((s) => loadout?.[s] ?? "").join();
  // Chosen, it grows by three pixels a side and four up.
  const box = selected ? { x: PAD.x - 3, y: PAD.top - 4, w: CARD.w + 6, h: CARD.h + 7 } : { x: PAD.x, y: PAD.top, ...CARD };
  const cx = box.x + (box.w >> 1);
  // They stand on the name, wholly inside the frame.
  const foot = box.y + box.h - CARD_FOOT;

  const [under, above] = useMemo(() => {
    const sheet = (draw: (g: Ctx) => void) => {
      const c = document.createElement("canvas");
      c.width = cw;
      c.height = ch;
      draw(c.getContext("2d")!);
      return c;
    };
    const name = fitted(def.name, box.w - 6);
    return [
      sheet((g) => {
        if (selected || placing) glow(g, box.x, box.y, box.w, box.h);
        rarityFrame(g, box.x, box.y, box.w, box.h, wornRarity(def.id));
        ellipse(g, cx, foot, 12, 3, "K", 2);
      }),
      sheet((g) => {
        const strip = box.y + box.h - 13;
        rect(g, box.x + 2, strip, box.w - 4, 11, "k");
        rect(g, box.x + 2, strip, box.w - 4, 1, RARITY_INK[wornRarity(def.id)].d);
        text(g, name.s, cx, strip + 3, owned ? "D" : "6", { face: name.face, align: "center" });
        if (owned) {
          text(g, `Lv ${level}`, box.x + 4, box.y + 4, "H", { face: "narrow", outline: "k" });
          gearMarks(g, box.x + box.w - 9, box.y + 5, loadout, true);
          return;
        }
        rect(g, cx - 8, box.y + 24, 17, 17, "k");
        rect(g, cx - 7, box.y + 25, 15, 15, "1");
        rect(g, cx - 7, box.y + 25, 15, 1, "3");
        icon(g, ICONS.lock, cx - 3, box.y + 28);
        if (price !== null) goldPrice(g, cx, box.y + 45, price.toLocaleString("en-US"), affordable ? "H" : "Q");
      }),
    ];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, owned, level, worn, price, affordable, selected, placing, wornRarity(id)]);

  // Painted once: only the warband on its pedestals breathes. (Except while somebody
  // is pulled out of it, or drops back in.)
  const left = useRef(0);
  const { life } = useMotion();
  const drops = life ? landed : null;
  useClock(
    ref, away ? 20 : drops ? 30 : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      g.clearRect(0, 0, cw, ch);
      g.drawImage(under, 0, 0);
      if (away) {
        left.current ||= t;
        g.drawImage(above, 0, 0);
        burst(g, cx, foot - 26, t - left.current);
        return;
      }
      left.current = 0;
      const x = cx + sidestep(box.w, reachOf(id, true) ?? [0, 0]);
      clipped(g, box.x + 2, box.y + 2, box.w - 4, box.h - 4, () => drawUnit(g, id, x, foot - (drops ? fall(drops, t) : 0), drops ? 0 : t, { grey: !owned, boxed: true }));
      g.drawImage(above, 0, 0);
    },
    [under, above, epoch, away, drops]
  );

  return (
    <div
      className={`px-box armoury-card${owned ? "" : " locked"}${selected ? " big" : ""}${placing ? " placing" : ""}${flash ? " just" : ""}${away ? " away" : ""}`}
      // For the Legendaries guide, which starts when one of these is tapped.
      data-rarity={def.rarity} style={boxStyle({ x, y, ...CARD })}
    >
      <button type="button" className="px-tap" style={FULL} aria-pressed={selected} aria-label={cardLabel(def.name, owned, level, price)} {...grab?.({ id, from: -1 }, true)} onClick={() => onTap(id)}>
        <Box className="px-label" x={-PAD.x} y={-PAD.top} w={cw} h={ch}><canvas ref={ref} width={cw} height={ch} className="px-canvas" aria-hidden /></Box>
      </button>
      {up && !away && <Up x={CARD.w - (selected ? 5 : 8)} y={selected ? -7 : -4} />}
      {!owned && price === null && <span className="lock-only" hidden />}
      {bar}
    </div>
  );
}
/** Out of its box with a jerk: strokes fly from where it stood, `a` seconds ago. */
function burst(g: Ctx, x: number, y: number, a: number): void {
  if (a > 0.3) return;
  const far = 13 + a * 62;
  const long = Math.max(1, Math.round(7 - a * 22));
  for (let i = 0; i < 12; i++) {
    const [c, s] = [Math.cos((i / 12) * Math.PI * 2 + 0.26), Math.sin((i / 12) * Math.PI * 2 + 0.26)];
    for (let r = 0; r < long; r++) rect(g, Math.round(x + c * (far + r)), Math.round(y + s * (far + r) * 1.15), 1, 1, r < 2 ? "F" : "H");
  }
}
const cardLabel = (name: string, owned: boolean, level: number, price: number | null): string =>
  owned ? `${name}, level ${level}` : `${name}, locked${price === null ? "" : `, ${price.toLocaleString("en-US")} gold`}`;
