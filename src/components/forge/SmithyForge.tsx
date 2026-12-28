// ============================================================================
// SmithyForge — "The Smithy": the Forge in pixel art, shown whenever pixel
// sprites are on. It only draws and routes taps; BlacksmithScreen owns the
// gear, the prices, the smith's lines and every piece of work.
//
// Everything sits on one grid of art pixels, 195 across on a phone and as many
// as fit in any other window (layout.ts). Each control is a real button with a
// small still canvas for its face. The class names smith-service / smith-section
// / smith-cell / smith-detail-counts / smith-forge-btn / smith-salvage-btn are
// the guides' anchors (meta/guides.ts).
//
// The save changes the moment a job is given, but the racks keep quiet about how
// it came out until he has finished (racks.ts), and he takes one order at a time
// so that nobody misses it.
// ============================================================================

import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import type { ItemSlot } from "@/types";
import type { SmithAct } from "./act";
import {
  bubbleSize, clipped, dim, nails, plate, rarityFrame, rect, purseWidth, speech, stars as starRow, stoneWall,
  text, textWidth, wrapText, type Ctx,
} from "@/components/pixel/kit";
import { amount, Box, HomeButton, Purse, purseSpots, Tap, useFit } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { parseItemKey, QUALITY_LABEL } from "@/data/items";
import { cameOut, type ForgeAllPlan } from "@/meta/blacksmith";
import { COMMISSION_PRICE } from "@/meta/economy";
import { countReferences } from "@/meta/inventory";
import { smithPoints, smithPointsSpent } from "@/meta/smith";
import type { PlayerSave } from "@/state/persistence";
import { piece, useForgeArt, useWideForgeArt, type ForgeArt } from "./art";
import { CELL, fitForge, forgeLayout, RACK_HEAD, RAIL, SERVICES, STRIP, W } from "./layout";
import { resultOf } from "./odds";
import { BuyPanel, CommissionPanel, ConfirmPanel, DetailPanel, ServiceFace } from "./panels";
import { bySlot, racksDuring, type Phase } from "./racks";
import { SmithBadge, SmithTalents } from "./SmithTalents";
import { SmithyScene, type Spot } from "./SmithyScene";

export interface SmithyForgeProps {
  save: PlayerSave;
  plan: ForgeAllPlan;
  /** The piece of work he is on (or was last on). */
  act: SmithAct | null;
  bark: { text: string; nonce: number } | null;
  /** Bumped by a greeting: he looks pleased. */
  cheer: number;
  /** Stack whose details are open. */
  selected: string | null;
  confirming: boolean;
  /** Asking before 1,000 shards go on a lump of Starmetal. */
  buying: boolean;
  /** His talents are open. */
  teaching: boolean;
  /** The commission panel: open, the pattern picked, how many, and the most the
   *  purse allows. */
  commission: { open: boolean; pick: string | null; qty: number; max: number };
  onHome: () => void;
  onSelect: (key: string | null) => void;
  onForge: (key: string, starmetal: boolean) => void;
  onMend: (key: string) => void;
  onTeaching: (open: boolean) => void;
  onTeach: (talentId: string) => void;
  onRespec: () => void;
  onAskStarmetal: (open: boolean) => void;
  onBuyStarmetal: () => void;
  onSalvage: (key: string) => void;
  onAskForgeAll: (open: boolean) => void;
  onForgeAll: () => void;
  onCommission: (open: boolean) => void;
  onPick: (lineId: string) => void;
  onQty: (n: number) => void;
  onCommit: () => void;
}

const SLOT_LABELS: Record<ItemSlot, string> = { weapon: "Weapons", armor: "Armor", trinket: "Trinkets" };
const BARE =
  "The racks are bare. Chests from battles, dungeons and endless milestones drop gear (dungeon bosses guard their own signature relics). Once you have found a basic piece, the smith can make you more of it.";
/** The ← HOME button ends here. */
const HOME_END = 50;
/** How long a piece's alcove jumps when it lands. */
const POP_MS = 700;

/** Where the last job has got to, and what Forge All has put away so far. */
interface Work {
  nonce: number;
  busy: boolean;
  phase: Phase;
  home: Record<string, number>;
}

export function SmithyForge(p: SmithyForgeProps) {
  const art = useForgeArt();
  const rootRef = useRef<HTMLDivElement>(null);
  const fit = useFit(rootRef, fitForge);
  // Reset while rendering, so the first paint after an order already has the two
  // copies off their rack and nothing said about the rest.
  const [work, setWork] = useState<Work>({ nonce: p.act?.nonce ?? 0, busy: false, phase: "away", home: {} });
  const fresh = p.act !== null && p.act.nonce !== work.nonce;
  if (p.act && fresh) setWork({ nonce: p.act.nonce, busy: true, phase: "working", home: {} });
  const busy = work.busy || fresh;
  const racks = racksDuring(p.save, p.act, fresh ? "working" : work.phase, work.home);
  const groups = useMemo(() => bySlot(racks.items), [racks.items]);
  // The price on Forge All would give the outcome away as well, and so would what
  // he has learned: a failure teaches him double.
  const settled = useRef({ plan: p.plan, xp: p.save.smith.xp });
  if (!busy) settled.current = { plan: p.plan, xp: p.save.smith.xp };
  const { plan } = settled.current;
  const xp = work.phase === "shown" && !fresh ? p.save.smith.xp : settled.current.xp;

  const at = forgeLayout(fit, { weapon: groups.weapon.length, armor: groups.armor.length, trinket: groups.trinket.length });
  const bigger = fit.cols > W || at.top < 0;
  const wideArt = useWideForgeArt(bigger);

  const [landed, setLanded] = useState<{ key: string; nonce: number } | null>(null);
  useEffect(() => {
    if (!landed) return;
    const tm = window.setTimeout(() => setLanded(null), POP_MS);
    return () => window.clearTimeout(tm);
  }, [landed]);
  const onReveal = () => setWork((w) => (p.act?.kind === "montage" ? w : { ...w, phase: "shown" }));
  const onHome = (key: string) => {
    setWork((w) => (p.act?.kind === "montage" ? { ...w, home: { ...w.home, [key]: (w.home[key] ?? 0) + 1 } } : { ...w, phase: "away" }));
    setLanded((l) => ({ key, nonce: (l?.nonce ?? 0) + 1 }));
  };
  const onFree = () => setWork((w) => ({ ...w, busy: false, phase: "away" }));

  /** The middle of a piece's alcove, in art pixels from the window's corner. */
  const where = (key: string): Spot | null => {
    const root = rootRef.current;
    const el = root?.querySelector(`[data-spot="${CSS.escape(key)}"]`);
    if (!root || !el) return null;
    const a = root.getBoundingClientRect();
    const b = el.getBoundingClientRect();
    return { x: (b.left + b.width / 2 - a.left) / fit.k, y: (b.top + b.height / 2 - a.top) / fit.k };
  };
  const from = useRef<Spot | null>(null);
  const take = (key: string, go: () => void) => {
    from.current = where(key);
    go();
  };

  // He is worth watching: bring the forge into view if it has scrolled off…
  useLayoutEffect(() => {
    if (p.act && !at.pinned) rootRef.current?.scrollTo({ top: 0 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.act]);
  // …or, once it shows how it came out, the alcove the piece is going to.
  useLayoutEffect(() => {
    if (work.phase !== "shown" || !at.pinned || !p.act) return;
    const key = cameOut(p.act.outcome ?? "made") ? p.act.toKey : p.act.fromKey;
    if (key) rootRef.current?.querySelector(`[data-spot="${CSS.escape(key)}"]`)?.scrollIntoView({ block: "nearest" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [work.phase]);

  const gold = amount(p.save.gold);
  const shards = amount(p.save.soulShards);
  const purses = purseSpots(fit.view, gold, shards);
  // Few ever hold any, so its purse only shows once there is some to count.
  const stars = amount(p.save.starmetal);
  const starsX = purses.shards - 9 - purseWidth(stars, "star");
  const merges = plan.steps.length;
  const cost = amount(plan.totalGold);
  const px = (n: number) => n * fit.k;
  /** Rows that stay put: the forge, the rail and the services. */
  const still = at.scene + RAIL + STRIP;

  return (
    <div
      className="smith-screen px-screen" ref={rootRef}
      style={{ "--u": `${fit.k}px`, scrollPaddingTop: at.pinned ? px(still + 2) : 0 } as CSSProperties}
    >
      <div className="px-page smith-page" style={{ width: px(fit.cols) }}>
        <h1 className="px-sr">The Forge</h1>
        <div className={`smith-stage${at.pinned ? " pinned" : ""}`} style={{ height: px(still) }}>
          {/* These first, so that work in hand flies over them. */}
          <Box x={0} y={at.scene} w={fit.cols} h={RAIL}>
            <PixelCanvas w={fit.cols} h={RAIL} deps={[]} draw={(g) => drawRail(g, fit.cols)} />
          </Box>
          <Box x={0} y={at.scene + RAIL} w={fit.cols} h={STRIP}>
            <PixelCanvas w={fit.cols} h={STRIP} deps={[]} draw={(g) => drawStrip(g, fit.cols)} />
          </Box>
          <Box className="smith-actions" x={at.all.x} y={at.scene + RAIL + SERVICES} w={at.all.w + 3 + at.commission.w} h={26}>
            <Tap
              className="smith-service" x={0} y={0} w={at.all.w} h={26} disabled={busy || merges === 0}
              title={merges === 0 ? "Nothing gold-mergeable right now. Shard-fee work stays manual." : `${merges} merge${merges === 1 ? "" : "s"}, ${cost} gold total`}
              label={busy ? "Forge All: the smith is at work" : merges === 0 ? "Forge All: nothing to merge for gold right now" : `Forge All: ${merges} merge${merges === 1 ? "" : "s"} for ${cost} gold`}
              onTap={() => p.onAskForgeAll(true)}
            >
              <ServiceFace w={at.all.w} label={`FORGE ALL \u00d7${merges}`} n={cost} kind={busy || merges === 0 ? "off" : "ember"} anvil />
            </Tap>
            <Tap
              className="smith-service" x={at.all.w + 3} y={0} w={at.commission.w} h={26} disabled={busy}
              label={busy ? "Commission: the smith is at work" : `Commission a new piece, ${amount(COMMISSION_PRICE)} gold each`} onTap={() => p.onCommission(true)}
            >
              <ServiceFace w={at.commission.w} label="COMMISSION" n={amount(COMMISSION_PRICE)} kind={busy ? "off" : "iron"} />
            </Tap>
          </Box>

          <Box x={0} y={0} w={fit.cols} h={at.scene}>
            <SmithyScene
              art={art} wide={bigger ? wideArt : null} cols={fit.cols} rows={at.scene} windowRows={fit.rows} mid={at.mid} top={at.top}
              act={p.act} cheer={p.cheer} from={from} where={where} purseX={purses.gold}
              onReveal={onReveal} onHome={onHome} onFree={onFree}
              scrolled={() => (at.pinned ? 0 : (rootRef.current?.scrollTop ?? 0) / fit.k)}
            />
          </Box>
          <HomeButton className="smith-back" onTap={p.onHome} />
          <SmithBadge scene={at.scene} xp={xp} free={smithPoints(xp) - smithPointsSpent(p.save.smith.talents)} disabled={busy} onTap={() => p.onTeaching(true)} />
          <Purse x={purses.shards} amount={shards} kind="gem" label={`${shards} Soul Shards`} />
          <Purse x={purses.gold} amount={gold} kind="gold" label={`${gold} gold`} />
          {p.save.starmetal > 0 && starsX > HOME_END && <Purse x={starsX} amount={stars} kind="star" label={`${stars} Starmetal`} />}
          <span className="px-sr" role="status">{p.act && busy && work.phase === "shown" ? resultOf(p.act) : p.act?.tally && !busy ? resultOf(p.act) : ""}</span>
          {p.bark && <Bark key={p.bark.nonce} line={p.bark.text} mid={at.mid} top={at.top} />}
        </div>

        <div className="smith-under" style={{ height: px(at.under) }}>
          {/* One row more than fits, for the part of a row left at the foot. */}
          <Box x={0} y={0} w={fit.cols} h={at.under + 1}>
            <PixelCanvas w={fit.cols} h={at.under + 1} deps={[]} draw={(g) => stoneWall(g, 0, -STRIP, fit.cols, STRIP + at.under + 1, 11)} />
          </Box>

          {at.racks.length === 0 && <Bare {...at.words} y={40 - STRIP} />}
          {at.racks.map((r) => (
            <Box key={r.slot} className="smith-section" x={r.x} y={r.y} w={r.w} h={r.h}>
              <Box x={0} y={0} w={r.w} h={RACK_HEAD}>
                <PixelCanvas w={r.w} h={RACK_HEAD} deps={[r.slot, r.w]} draw={(g) => drawRackHead(g, r.w, SLOT_LABELS[r.slot])} />
                <h2 className="px-sr">{SLOT_LABELS[r.slot]}</h2>
              </Box>
              {groups[r.slot].map((key, i) => {
                const spot = r.at(i);
                const count = racks.items[key];
                const worn = count > 0 ? countReferences(racks.loadouts, key) : 0;
                return (
                  <Tap
                    key={key} className={`smith-cell${landed?.key === key ? " just-forged" : ""}`} x={spot.x} y={spot.y} w={CELL.w} h={CELL.h}
                    spot={key} dataKey={count > 0 ? key : undefined} label={cellLabel(key, count, worn)} disabled={count === 0} onTap={() => p.onSelect(key)}
                  >
                    <PixelCanvas
                      w={CELL.w} h={CELL.h} deps={[art, key, count, worn, p.selected === key]}
                      draw={(g) => drawCell(g, art, key, count, worn, p.selected === key)}
                    />
                  </Tap>
                );
              })}
            </Box>
          ))}
        </div>
      </div>

      {p.selected !== null && racks.items[p.selected] > 0 && (
        <DetailPanel
          key={p.selected} itemKey={p.selected} save={{ ...p.save, ...racks }} busy={busy} art={art} k={fit.k} onClose={() => p.onSelect(null)}
          onForge={(starmetal) => take(p.selected!, () => p.onForge(p.selected!, starmetal))}
          onMend={() => take(p.selected!, () => p.onMend(p.selected!))}
          onSalvage={() => take(p.selected!, () => p.onSalvage(p.selected!))} onBuy={() => p.onAskStarmetal(true)}
        />
      )}
      {p.teaching && <SmithTalents smith={p.save.smith} gold={p.save.gold} k={fit.k} onTeach={p.onTeach} onRespec={p.onRespec} onClose={() => p.onTeaching(false)} />}
      {p.buying && <BuyPanel shards={p.save.soulShards} k={fit.k} onClose={() => p.onAskStarmetal(false)} onGo={p.onBuyStarmetal} />}
      {p.commission.open && (
        <CommissionPanel
          {...p.commission} gold={p.save.gold} items={p.save.items} found={p.save.found} art={art} fit={fit}
          onClose={() => p.onCommission(false)} onPick={p.onPick} onQty={p.onQty} onCommit={p.onCommit}
        />
      )}
      {p.confirming && <ConfirmPanel plan={plan} save={p.save} k={fit.k} onClose={() => p.onAskForgeAll(false)} onGo={p.onForgeAll} />}
    </div>
  );
}

// --- pieces of the page -----------------------------------------------------

const cellLabel = (key: string, owned: number, worn: number): string => {
  const it = parseItemKey(key)!;
  return `${it.line.name}, ${QUALITY_LABEL[it.quality]} ${it.star} star${it.star > 1 ? "s" : ""}, owned ${owned}${worn ? `, ${worn} equipped` : ""}`;
};

/** The smith's speech bubble, right of his face. It hangs from the same foot
 *  however long the line is, unless that would put it over the purses. */
function Bark({ line, mid, top }: { line: string; mid: number; top: number }) {
  const lines = wrapText(line, 64);
  const { w, h } = bubbleSize(lines);
  const x = Math.min(119, W - 2 - w);
  const y = Math.max(17, 74 - top - h);
  const tail = Math.max(84 - top, y + h + 5);
  // The tail points left of the box, so the picture starts where it ends.
  const left = 4;
  return (
    <Box className="px-bark" x={mid + x - left} y={y} w={w + left} h={tail - y + 1}>
      <PixelCanvas w={w + left} h={tail - y + 1} deps={[line, tail - y]} draw={(g) => speech(g, left, 0, lines, 1, tail - y)} />
      <span className="px-sr" role="status">{line}</span>
    </Box>
  );
}

function Bare({ x, w, y }: { x: number; w: number; y: number }) {
  const lines = wrapText(BARE, w - 14);
  const h = lines.length * 10 + 13;
  return (
    <Box className="smith-empty-note" x={x} y={y} w={w} h={h}>
      <PixelCanvas
        w={w} h={h} deps={[]}
        draw={(g) => {
          plate(g, 0, 0, w, h, "a", "c", "K");
          lines.forEach((l, i) => text(g, l, 7, 7 + i * 10, "C", { shadow: "K" }));
        }}
      />
      <p className="px-sr">{BARE}</p>
    </Box>
  );
}

// --- drawing ----------------------------------------------------------------

/** The iron rail between his forge and the racks. */
function drawRail(g: Ctx, w: number): void {
  rect(g, 0, 0, w, 1, "K");
  plate(g, 0, 1, w, 5);
  nails(g, 5, 3, w - 7, 12);
}

/** The wall behind the services: the top of the one behind the racks, with an
 *  edge for them to go under. */
function drawStrip(g: Ctx, w: number): void {
  stoneWall(g, 0, 0, w, STRIP, 11);
  rect(g, 0, STRIP - 1, w, 1, "K");
}

function drawRackHead(g: Ctx, w: number, title: string): void {
  const t = title.toUpperCase();
  const tw = text(g, t, 1, 1, "H", { face: "bold", shadow: "k" });
  rect(g, tw + 7, 4, w - tw - 8, 1, "3");
  rect(g, tw + 7, 5, w - tw - 8, 1, "K");
}

function drawCell(g: Ctx, art: ForgeArt | null, key: string, count: number, worn: number, picked: boolean): void {
  const it = parseItemKey(key)!;
  const h = CELL.h - 1;
  rarityFrame(g, 0, 1, CELL.w, h, it.quality);
  clipped(g, 3, 4, CELL.w - 6, h - 6, () => piece(g, art, it.lineId, CELL.w / 2, 31, "small"));
  starRow(g, CELL.w / 2, 33, it.star);
  if (worn > 0) {
    const tag = `E${worn > 1 ? worn : ""}`;
    const w = textWidth(tag) + 4;
    rect(g, 2, 3, w, 10, "k");
    rect(g, 3, 4, w - 2, 8, "J");
    rect(g, 3, 4, w - 2, 1, "l");
    text(g, tag, 4, 5, "D");
  }
  if (count > 1) text(g, `\u00d7${count}`, CELL.w - 2, 4, "D", { align: "right", outline: "k" });
  if (picked) {
    for (const [x, y, w, t] of [[0, 1, CELL.w, 1], [0, h, CELL.w, 1], [0, 1, 1, h], [CELL.w - 1, 1, 1, h]]) rect(g, x, y, w, t, "F");
  }
  // Still in the air: its place on the rack is waiting for it.
  if (count === 0) dim(g, 0, 0, CELL.w, CELL.h, 0.45, 0.3);
}
