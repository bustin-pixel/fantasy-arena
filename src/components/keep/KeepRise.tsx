// ============================================================================
// Up a quality, on a unit's own page: what it still needs, what it would be, and the
// moment it happens, in its own alcove. The rules are meta/promotion, what it then is
// data/promotions.
// ============================================================================

import { useEffect, useMemo, useRef, useState } from "react";
import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";
import { ABILITIES } from "@/data/abilities";
import { getDungeon } from "@/data/dungeons";
import { HEART_PIECES } from "@/data/milestones";
import { NINTH } from "@/data/sealStory";
import { TIER_LABEL } from "@/data/tiers";
import { YARD } from "@/data/yard";
import { lookOf, newMovesOf } from "@/data/promotions";
import { RARITIES } from "@/data/rarities";
import { getUnitDef } from "@/data/units";
import { hasStance } from "@/assets/imageSprites";
import { wornBody, wornRarity } from "@/assets/wardrobe";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import type { LookRoad, Road } from "@/meta/promotion";
import { unitFacts, type SkillFact } from "@/meta/unitFacts";
import type { ItemLoadout, Quality, Rarity } from "@/types";
import { button, clipped, dim, dither, ellipse, icon, ICONS, nails, RARITY_INK, rect, stoneWall, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintAlcove, useAlcove } from "./art";
import { useClock, useWeather } from "./clock";
import type { Block } from "./KeepUnit";
import { drawSkill, frame, heading, levelTag, LINE, lines, MARK, skillPlan, tag, type SkillPlan } from "./panelArt";
import { BODY, COL, PLATE_H } from "./panelFit";
import { ALCOVE } from "./panelSheets";
import { Overlay } from "./Overlay";
import { Paper, usePage } from "./parts";
import { foeBox, gauge } from "./sheetArt";
import { drawBody, paceOf } from "./sprites";
import { wornPlate } from "./ui";

/** What a unit's page has to know of it. (The sheet keeps the one it was opened with: the
 *  save is a step further before the change has been seen.) */
export interface RiseStore {
  road: Road;
  gold: number;
  onPromote: () => void;
}

const BAR: Record<Road["to"], readonly [Ink, Ink, Ink]> = { rare: ["U", "u", "U"], epic: ["V", "v", "V"], legendary: ["h", "H", "h"] };
/** Nine faces, big enough to know them, in two rows; the count is the tenth. */
const FACE = 32;
const FACES = { row: 5, step: 34, h: FACE * 2 + 2 };
/** The one at the bottom of a dungeon. */
const bossOf = (dungeonId: string): string => getDungeon(dungeonId).tiers.slice(-1)[0].boss;
/** Whoever has its seal: the King of the Rogue's Den has sold his. */
const keeperOf = (dungeonId: string): string => bossOf(dungeonId === NINTH ? YARD.id : dungeonId);
const label = (r: Rarity) => RARITIES[r].label;

/** "46 / 99" against the right edge, green and ticked once it is all there. */
function tally(g: Ctx, right: number, y: number, s: string, done: boolean): void {
  if (done) icon(g, MARK.check, right - 7, y);
  text(g, s, right - (done ? 11 : 0), y, done ? "l" : "D", { align: "right", shadow: "K" });
}

/** Lines of plain words. */
const words = (key: string, s: string, ink: Ink = "B"): Block => {
  const L = wrapText(s, BODY.w);
  return { key, h: L.length * LINE, gap: 5, say: s, deps: [s], draw: (g) => lines(g, L, 0, 0, ink) };
};
/** "7,930 / 13,000"; over a million only the first two figures: "734,512 / 1.5M". */
export function counted(have: number, need: number): string {
  const short = (n: number) => (n < 1e6 ? amount(n) : `${Math.floor(n / 1e5) / 10}M`);
  return `${short(Math.min(have, need))} / ${short(need)}`;
}

/** The road to its next quality: its three milestones and what it costs; or, for whoever carries
 *  the lamp, whose seals have to break. `onLook` shows what it would be. */
export function roadBlocks(defId: string, { road, gold }: Omit<RiseStore, "onPromote">, onLook: () => void): Block[] {
  const { w } = BODY;
  const { deeds, seals, hearts, open, ready, to, sold, round } = road;
  const title = `TO ${label(to).toUpperCase()}`;
  const blocks: Block[] = [{ key: "title road", className: "detail-road px-label", h: 8, gap: 4, say: title, deps: [title], draw: (g) => heading(g, title, 0, 0, w) }];
  for (const { deed, says, have, need } of deeds) {
    const done = have >= need;
    const count = counted(have, need);
    blocks.push({
      key: deed, className: "detail-deed px-label", h: 17, gap: 4, say: `${says}: ${count}`, deps: [count, says],
      draw: (g) => {
        text(g, says, 0, 0, "C", { shadow: "K" });
        tally(g, w, 0, count, done);
        gauge(g, 0, 10, w, have, need, BAR[to]);
      },
    });
  }
  if (seals) {
    const what = "Seals broken with this unit";
    const done = seals.filter((d) => d.broken).length;
    // (The ninth comes last, whichever of the others are still whole.)
    const next = seals.find((d) => !d.broken && d.id !== NINTH) ?? seals.find((d) => !d.broken);
    blocks.push(
      { key: "wins", h: 8, gap: 2, say: `${what}: ${done} of ${seals.length}`, deps: [what], draw: (g) => text(g, what, 0, 0, "C", { shadow: "K" }) },
      { key: "nine", h: FACES.h, gap: 3, say: seals.map((d) => `${getDungeon(d.id).name}${d.broken ? ", broken" : ""}`).join(". "), deps: [done, seals.filter((d) => hasStance(keeperOf(d.id))).length], draw: (g) => {
        const at = (i: number): [x: number, y: number] => [(i % FACES.row) * FACES.step, Math.floor(i / FACES.row) * FACES.step];
        seals.forEach((d, i) => foeBox(g, keeperOf(d.id), d.broken, ...at(i), FACE, d.broken ? "G" : "3"));
        const [x, y] = at(seals.length);
        text(g, `${done}`, x + (FACE >> 1), y + 7, "D", { face: "bold", align: "center", shadow: "K" });
        text(g, `of ${seals.length}`, x + (FACE >> 1), y + 18, "C", { align: "center", shadow: "K" });
      } },
    );
    if (next) blocks.push(words("next", next.id === NINTH && sold ? "Next: the stranger at the gate" : `Next: ${getDungeon(next.id).name}, ${TIER_LABEL[round ?? "normal"]}`));
    blocks.push(words("ninth", "The ninth seal makes it Legendary on the spot."));
  }
  if (!open) {
    blocks.push(words("later", `Its ${label(to)} form comes later. What it does counts already.`));
    return blocks;
  }
  if (!seals) {
    const [rich, price] = [gold >= road.gold, `${amount(road.gold)} gold`];
    if (hearts) {
      const got = hearts.have >= hearts.need;
      const count = `${Math.min(hearts.have, hearts.need)} / ${hearts.need}`;
      blocks.push({ key: "heart", h: 9, gap: got ? 5 : 2, say: `Demon Heart: ${count}`, deps: [count], draw: (g) => {
        icon(g, MARK.demon, 0, 0);
        text(g, "Demon Heart", 13, 1, "C", { shadow: "K" });
        tally(g, w, 1, count, got);
      } });
      if (!got) {
        const left = HEART_PIECES - hearts.pieces;
        blocks.push(words("whose", hearts.pieces ? `${hearts.pieces} of ${HEART_PIECES} pieces. The Fallen King has the other ${left === 1 ? "one" : left}.` : `The Fallen King leaves a piece behind, and on Elite a whole one. ${HEART_PIECES} pieces make one.`));
      }
    }
    blocks.push({ key: "price", h: 9, gap: 5, say: price, deps: [price, rich], draw: (g) => {
      icon(g, ICONS.gold, 0, 0);
      text(g, price, 13, 1, "C", { shadow: "K" });
      if (rich) icon(g, MARK.check, w - 7, 1);
    } });
    if (road.carries !== undefined) blocks.push(words("carries", `It carries the lamp: ${road.carries} of 9 seals broken. All nine make it Legendary on the spot.`));
    if (road.lamp && !road.earned) blocks.push(words("lamp", "Or by the nine seals: the oldest book in the Compendium knows more."));
  }
  const say = ready ? "PROMOTE" : `SEE ITS ${label(to).toUpperCase()} FORM`;
  blocks.push({
    key: "rise", h: 18, gap: 7,
    own: (y) => (
      <Tap key="rise" className="keep-act detail-rise" x={BODY.x} y={y} w={w} h={18} label={ready ? `Promote ${getUnitDef(defId).name} to ${label(to)}` : `See the ${label(to)} ${getUnitDef(defId).name}`} onTap={onLook}>
        <PixelCanvas w={w} h={18} deps={[say]} draw={(g) => button(g, 0, 0, w, 17, say, ready ? "gold" : "iron")} />
      </Tap>
    ),
  });
  return blocks;
}

// --- past Legendary ---------------------------------------------------------

export const LOOKS_TITLE = "MORE LOOKS";
/** Under the heading: what the bars are for, and that nobody can wear one yet. */
export const LOOKS_WORDS = "Each one earns it another look. The looks themselves come later. What it does counts already.";
/** In place of the count, once it is full. */
export const LOOK_EARNED = "earned";
/** A Legendary's spare looks, one milestone to each (meta/promotion looksOf): its name, what
 *  is counted and how far that has come. Nothing can be done here but read. */
export function lookBlocks(looks: readonly LookRoad[]): Block[] {
  const { w } = BODY;
  const blocks: Block[] = [
    { key: "title looks", className: "detail-looks px-label", h: 8, gap: 4, say: LOOKS_TITLE, deps: [], draw: (g) => heading(g, LOOKS_TITLE, 0, 0, w) },
    words("looks", LOOKS_WORDS),
  ];
  for (const { id, name, says, have, need, earned } of looks) {
    const count = earned ? LOOK_EARNED : counted(have, need);
    blocks.push({
      key: `look ${id}`, className: "detail-look px-label", h: 27, gap: 6, say: `${name}. ${says}: ${count}`, deps: [name, says, count],
      draw: (g) => {
        text(g, name, 0, 0, earned ? "l" : "H", { shadow: "K" });
        text(g, says, 0, 10, "C", { shadow: "K" });
        tally(g, w, 10, count, earned);
        gauge(g, 0, 20, w, have, need, BAR.legendary);
      },
    });
  }
  return blocks;
}

// --- what it would be -------------------------------------------------------

const W = 175;
const SHOW = { x: 8, y: 9, w: W - 16, h: 78 };

interface SheetProps extends RiseStore {
  defId: string;
  level: number;
  /** Everything it could do up there (meta/unitFacts). */
  skills: readonly SkillFact[];
  page: { view: number; rows: number };
  onClose: () => void;
}
/** What that step brings: one move, or two. */
export const newMoves = (defId: string, to: Quality, skills: readonly SkillFact[]): SkillFact[] =>
  newMovesOf(defId, to).map((id) => skills.find((s) => s.name === ABILITIES[id].name)!);
/** One under the other, and how high that is. */
const BETWEEN = 3;
const movePlans = (moves: readonly SkillFact[], w: number): { plans: SkillPlan[]; h: number } => {
  const plans = moves.map((m) => skillPlan(m, w));
  return { plans, h: plans.reduce((n, p) => n + p.h + BETWEEN, -BETWEEN) };
};
function drawMoves(g: CanvasRenderingContext2D, w: number, moves: readonly SkillFact[], plans: readonly SkillPlan[]): void {
  g.save();
  moves.forEach((m, i) => {
    drawSkill(g, w, m, plans[i]);
    g.translate(0, plans[i].h + BETWEEN);
  });
  g.restore();
}
const headed = (moves: readonly SkillFact[]): string => (moves.length > 1 ? "NEW MOVES" : "NEW MOVE");
const saidOf = (moves: readonly SkillFact[]): string => `New move${moves.length > 1 ? "s" : ""}: ${moves.map((m) => `${m.name}. ${m.text}`).join(" ")}`;
/** First the two looks side by side and the new move, then the change itself. It is paid
 *  for, and saved, at the very moment it changes: the page behind changes with it. */
export function RiseSheet(p: SheetProps) {
  const { defId, road, skills, page } = p;
  // (Who it was, before the save says otherwise.)
  const [was] = useState(() => ({ body: wornBody(defId), rarity: wornRarity(defId) }));
  const [rising, setRising] = useState(false);
  const moves = newMoves(defId, road.to, skills);
  if (rising) return <Rising defId={defId} level={p.level} was={was} to={road.to} moves={moves} page={page} onTurn={p.onPromote} onClose={p.onClose} />;
  return <Look {...p} was={was} moves={moves} onPromote={() => setRising(true)} />;
}
const NOTHING = () => {};
/** A seal has done it (the first: Rare, the ninth: Legendary), without a question or a price. The save says so
 *  already; `from` is what it was before (null: as it was born). */
export function RiseOver({ defId, from, to = "legendary", totalXp, loadout, onClose }: { defId: string; from: Quality | null; to?: Quality; totalXp: number; loadout?: ItemLoadout; onClose: () => void }) {
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const [was] = useState<Was>(() => ({ body: lookOf(defId, from ?? undefined), rarity: from ?? getUnitDef(defId).rarity }));
  const facts = useMemo(() => unitFacts(defId, totalXp, loadout, to), [defId, totalXp, loadout, to]);
  return (
    <Overlay pageRef={pageRef} className="rise-over" onClose={NOTHING}>
      <Rising defId={defId} level={facts.level} was={was} to={to} moves={newMoves(defId, to, facts.skills)} page={page} onTurn={NOTHING} onClose={onClose} />
    </Overlay>
  );
}
interface Was {
  body: string;
  rarity: Rarity;
}

/** What it costs, and whether any of it is missing; or how many seals are broken, which is free. */
export function priceOf({ seals, hearts, gold: price }: Road, gold: number): { s: string; art?: readonly string[]; short: boolean }[] {
  if (seals) return [{ s: `${seals.filter((d) => d.broken).length} of ${seals.length} seals broken`, short: false }];
  return [
    { s: `${amount(price)} gold`, art: ICONS.gold, short: gold < price },
    ...(hearts ? [{ s: hearts.need > 1 ? `${hearts.need} Demon Hearts` : "Demon Heart", art: MARK.demon, short: hearts.have < hearts.need }] : []),
  ];
}
export function lookPlan(defId: string, road: Road, moves: readonly SkillFact[]) {
  const w = SHOW.w;
  const { plans, h: high } = movePlans(moves, w);
  const note = wrapText(`In the Arena only the first of your warband fights as ${label(road.to)}.`, w);
  const moveY = SHOW.y + SHOW.h + 20;
  const noteY = moveY + high + 5;
  const priceY = noteY + note.length * LINE + 4;
  return { plans, note, moveY, noteY, priceY, h: priceY + 13 + 27 };
}
function Look({ defId, road, gold, was, moves, page, onPromote, onClose }: SheetProps & { was: Was; moves: readonly SkillFact[] }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const epoch = useSpriteEpoch();
  const def = getUnitDef(defId);
  const look = lookOf(defId, road.to);
  const { plans, note, moveY, noteY, priceY, h } = lookPlan(defId, road, moves);
  const q = RARITY_INK[road.to];
  const cost = priceOf(road, gold).map((p) => p.s + (p.short ? "!" : "")).join();
  const wall = useMemo(() => {
    const c = document.createElement("canvas");
    [c.width, c.height] = [SHOW.w, SHOW.h];
    const g = c.getContext("2d")!;
    stoneWall(g, 0, 0, SHOW.w, SHOW.h, 11);
    dim(g, 0, 0, SHOW.w, SHOW.h, 0.62, 1);
    return c;
  }, []);
  useClock(
    ref, paceOf(FPS, [was.body, look]),
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      const { w, h } = SHOW;
      rect(g, 0, 0, w, h, "k");
      clipped(g, 1, 1, w - 2, h - 2, () => {
        g.drawImage(wall, 0, 0);
        const [a, b, foot] = [40, w - 41, 63];
        ellipse(g, b, foot - 24, 34, 34, q.glow, 4);
        ellipse(g, b, foot - 24, 24, 26, q.glow, 2);
        for (const [x, body, rarity] of [[a, was.body, was.rarity], [b, look, road.to]] as const) {
          ellipse(g, x, foot, 13, 3, "K", 2);
          drawBody(g, body, x, foot, t);
          const s = label(rarity);
          tag(g, x - ((textWidth(s, "narrow") + 6) >> 1), 66, s, "K", RARITY_INK[rarity].c, RARITY_INK[rarity].c);
        }
        // From the one to the other.
        for (let i = 0; i < 3; i++) {
          const x = (w >> 1) - 9 + i * 7;
          for (let j = -4; j <= 4; j++) rect(g, x + 4 - Math.abs(j), foot - 24 + j, 2, 1, i === 2 ? "H" : i ? "G" : "h");
        }
      });
    },
    [epoch, defId]
  );
  return (
    <Paper w={W} h={h} page={page} label={`${def.name} as ${label(road.to)}`} onClose={onClose}>
      <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
        <PixelCanvas
          w={W + 2} h={h + 2} deps={[defId, cost, h]}
          draw={(g) => {
            g.save();
            g.translate(1, 1);
            frame(g, 0, 0, W, h, road.to);
            nails(g, 6, 4, W - 12, 12);
            heading(g, headed(moves), 8, SHOW.y + SHOW.h + 8, W - 16);
            g.save();
            g.translate(8, moveY);
            drawMoves(g, W - 16, moves, plans);
            g.restore();
            lines(g, note, 9, noteY, "B");
            // What it takes, side by side in the middle.
            const all = priceOf(road, gold);
            let x = (W - all.reduce((n, p) => n + textWidth(p.s) + (p.art ? 12 : 0) + 10, -10)) >> 1;
            for (const p of all) {
              if (p.art) icon(g, p.art, x, priceY);
              x += p.art ? 12 : 0;
              text(g, p.s, x, priceY + 1, p.short ? "Q" : "F", { shadow: "K" });
              x += textWidth(p.s) + 10;
            }
            g.restore();
          }}
        />
      </Box>
      <Box className="px-label" {...SHOW}><canvas ref={ref} width={SHOW.w} height={SHOW.h} className="px-canvas" aria-hidden /></Box>
      <p className="px-sr">{`${label(was.rarity)} to ${label(road.to)}. ${saidOf(moves)} ${note.join(" ")} ${priceOf(road, gold).map((p) => p.s).join(", ")}.`}</p>
      <Tap className="keep-act" x={8} y={h - 26} w={58} h={19} label="Close" onTap={onClose}>
        <PixelCanvas w={58} h={19} deps={[]} draw={(g) => button(g, 0, 0, 58, 18, "CLOSE", "iron")} />
      </Tap>
      <Tap className="keep-act" x={71} y={h - 26} w={W - 79} h={19} label={road.ready ? "Promote" : "Not yet"} disabled={!road.ready} onTap={onPromote}>
        <PixelCanvas w={W - 79} h={19} deps={[road.ready]} draw={(g) => button(g, 0, 0, W - 79, 18, road.ready ? "PROMOTE" : "NOT YET", road.ready ? "gold" : "off")} />
      </Tap>
    </Paper>
  );
}

// --- and there it is --------------------------------------------------------

/** Seconds until it is the other one, and until everything about it is told. */
const TURN = 1.5;
const TOLD = 2.4;
/** How white it is, `a` seconds in: up to the change and down from it. */
const GLARE: readonly [until: number, white: number][] = [[0.9, 0], [1.1, 0.25], [1.3, 0.5], [TURN - 0.06, 0.8], [TURN + 0.1, 1], [TURN + 0.22, 0.7], [TURN + 0.36, 0.4], [TURN + 0.5, 0.2]];
const glare = (a: number): number => GLARE.find(([until]) => a < until)?.[1] ?? 0;

export function risingPlan(moves: readonly SkillFact[]) {
  const { plans, h: high } = movePlans(moves, BODY.w);
  const top = 3 + ALCOVE.h + PLATE_H;
  return { plans, top, h: top + 19 + high + 6 + 24 };
}
function Rising({ defId, level, was, to, moves, page, onTurn, onClose }: { defId: string; level: number; was: Was; to: Road["to"]; moves: readonly SkillFact[]; page: SheetProps["page"]; onTurn: () => void; onClose: () => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const start = useRef<number | null>(null);
  const art = useAlcove();
  const epoch = useSpriteEpoch();
  const weather = useWeather();
  const def = getUnitDef(defId);
  const [turned, setTurned] = useState(false);
  const [told, setTold] = useState(false);
  const { plans, top, h } = risingPlan(moves);
  const w = COL + 6;
  useEffect(() => {
    playSfx("chestShine");
    const turn = window.setTimeout(() => {
      playStinger("levelup");
      onTurn();
      setTurned(true);
    }, TURN * 1000);
    const tell = window.setTimeout(() => setTold(true), TOLD * 1000);
    return () => {
      clearTimeout(turn);
      clearTimeout(tell);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useClock(
    ref, 30,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art) return;
      const a = t - (start.current ??= t);
      const now = a >= TURN;
      const q = RARITY_INK[now ? to : was.rarity];
      const [cx, foot] = [90, 91];
      paintAlcove(g, art, weather ? t : 0);
      clipped(g, cx - 32, 22, 65, 66, () => {
        ellipse(g, cx, 62, 27, 30, q.glow, 4);
        ellipse(g, cx, 64, 19, 23, q.glow, 2);
      });
      // Light runs out over the pedestal as it changes.
      const out = a - TURN;
      if (out > 0 && out < 0.6) ellipse(g, cx, foot, Math.round(13 + out * 34), Math.round(3 + out * 9), q.c, out < 0.3 ? 2 : 4);
      ellipse(g, cx, foot, 13, 3, "K", 2);
      drawBody(g, now ? lookOf(defId, to) : was.body, cx, foot, t, glare(a));
      sparks(g, cx, foot - 25, a, RARITY_INK[to].c);
    },
    [art, epoch, weather]
  );

  const q = turned ? to : was.rarity;
  return (
    <Paper w={w} h={h} page={page} label={`${def.name} is ${label(to)}`} onClose={() => told && onClose()}>
      <Box className="px-label" x={-1} y={-1} w={w + 2} h={h + 2}>
        <PixelCanvas
          w={w + 2} h={h + 2} deps={[q, told, h]}
          draw={(g) => {
            g.save();
            g.translate(1, 1);
            frame(g, 0, 0, w, h, q);
            clipped(g, 3, top, COL, h - top - 3, () => {
              stoneWall(g, 3, top, COL, h - top - 3, 7);
              dim(g, 3, top, COL, h - top - 3, 0.78, 1);
            });
            g.translate(3, 3 + ALCOVE.h);
            wornPlate(g, 0, 0, COL, PLATE_H, true);
            text(g, def.name, 6, 5, "D", { shadow: "k" });
            const ink = RARITY_INK[q];
            levelTag(g, 5 + tag(g, 5, 16, ink.name, "K", ink.c, ink.c) + 3, 16, level);
            if (told) {
              g.translate(BODY.x, PLATE_H + 7);
              heading(g, headed(moves), 0, 0, BODY.w);
              g.translate(0, 12);
              drawMoves(g, BODY.w, moves, plans);
            }
            g.restore();
          }}
        />
      </Box>
      <Box className="px-label" x={3} y={3} w={ALCOVE.w} h={ALCOVE.h}><canvas ref={ref} width={ALCOVE.w} height={ALCOVE.h} className="px-canvas" aria-hidden /></Box>
      <p className="px-sr" role="status">{turned ? `${def.name} is ${label(to)} now. ${saidOf(moves)}` : ""}</p>
      {told && (
        <Tap className="keep-act" x={8} y={h - 24} w={w - 16} h={19} label="Done" onTap={onClose}>
          <PixelCanvas w={w - 16} h={19} deps={[]} draw={(g) => button(g, 0, 0, w - 16, 18, "DONE", "gold")} />
        </Tap>
      )}
    </Paper>
  );
}
/** They gather into it from all sides, and fly off it as it changes. */
function sparks(g: Ctx, x: number, y: number, a: number, ink: Ink): void {
  for (let i = 0; i < 46; i++) {
    const at = a - i * 0.026;
    if (at < 0 || at > 0.42) continue;
    const far = 52 * (1 - (at / 0.42) ** 2) + 4;
    const [c, s] = [Math.cos(i * 2.4), Math.sin(i * 2.4)];
    for (let r = 5; r >= 0; r--) rect(g, Math.round(x + c * (far + r)), Math.round(y + s * (far + r) * 0.9), r < 2 ? 2 : 1, r < 2 ? 2 : 1, r < 2 ? "F" : ink);
  }
  const out = a - TURN;
  if (out < 0 || out > 0.75) return;
  for (let i = 0; i < 30; i++) {
    const last = 0.45 + (i % 5) * 0.07;
    if (out > last) continue;
    const far = 12 + (28 + (i % 7) * 5) * (1 - (1 - out / last) ** 2);
    const [px, py] = [x + Math.cos(i * 2.4 + 0.5) * far, y + Math.sin(i * 2.4 + 0.5) * far * 0.9 + out * out * 26];
    const s = out < last * 0.55 && i % 3 === 0 ? 2 : 1;
    rect(g, Math.round(px), Math.round(py), s, s, out < last * 0.4 ? "F" : ink);
  }
}
