// ============================================================================
// Where everything on the pixel map goes, in art pixels: the roads and the way
// a miniature walks them, the plates with the names, the lore notes, and how
// the map and a dungeon's own page fit a window. No drawing here, so the specs
// can check every save and every window without a browser.
// ============================================================================

import type { Vec2 } from "@/types";
import { floorTrailPoints, trailSamples, worldTrailPlan, WORLD_POINTS, type TrailNode } from "@/data/atlasLayout";
import { textWidth, wrapText, type Face } from "@/components/pixel/font";
import type { DungeonFacts } from "@/components/atlas/atlasRules";
import { RIFT } from "@/data/rift";
import { LANDS, TORN, WORLD } from "./atlasSheets";
import { W, type PageFit } from "./fit";

type Page = Pick<PageFit, "view" | "rows">;

// --- the lie of the land ----------------------------------------------------

/** Where a dungeon's road meets it, on the 195 columns every window shows. */
export const placeAt = (id: string): Vec2 => ({ x: WORLD_POINTS[id].x * W, y: WORLD_POINTS[id].y * WORLD.h });
/** The floors of one dungeon close up, from the entrance to the lair. */
export function floorsAt(id: string, floors: number): Vec2[] {
  const { top, foot } = LANDS[id];
  return floorTrailPoints(id, floors).map(({ x, y }) => ({ x: x * W, y: top + ((y - 0.1) / 0.8) * (foot - top) }));
}

/** The rift's road goes from the Fallen Cathedral round its left side and up into the
 *  mountains (painted by tools/blender-sprites/keep/lands.py, BENDS). */
const UP_FROM = "fallen_cathedral";
const BENDS: Vec2[] = [{ x: 15, y: 33 }, { x: 8, y: 6 }, { x: 14, y: -20 }];
/** The road into each dungeon from the one before it. */
export const ROADS: ReadonlyMap<string, { from: string; line: Vec2[] }> = new Map(
  (() => {
    const { trunk, branches } = worldTrailPlan();
    return [
      ...[trunk, ...branches].flatMap((run) => trailSamples(run.map(placeAt)).map((line, i) => [run[i + 1], { from: run[i], line }] as const)),
      [RIFT.id, { from: UP_FROM, line: trailSamples([placeAt(UP_FROM), ...BENDS, placeAt(RIFT.id)]).flat() }] as const,
    ];
  })()
);

export function lengthOf(line: readonly Vec2[]): number {
  let n = 0;
  for (let i = 1; i < line.length; i++) n += Math.hypot(line[i].x - line[i - 1].x, line[i].y - line[i - 1].y);
  return n;
}
/** The point `far` along a line, and which way it runs there. */
export function along(line: readonly Vec2[], far: number): Vec2 & { dx: number; dy: number } {
  let left = far;
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1], line[i]];
    const [dx, dy] = [b.x - a.x, b.y - a.y];
    const n = Math.hypot(dx, dy);
    if (left <= n || i === line.length - 1) {
      const t = n ? Math.min(1, left / n) : 0;
      return { x: a.x + dx * t, y: a.y + dy * t, dx, dy };
    }
    left -= n;
  }
  return { ...line[0], dx: 0, dy: 0 };
}
/** A lit or unlit stone every six pixels, clear of what stands at each end. */
export function stones(line: readonly Vec2[], start = 5, end = 3): Vec2[] {
  const out: Vec2[] = [];
  for (let far = start, n = lengthOf(line); far < n - end; far += 6) out.push(along(line, far));
  return out;
}

/** The way from one dungeon to another by road. */
export function route(from: string, to: string): Vec2[] {
  const back = (id: string): string[] => {
    const up = ROADS.get(id)?.from;
    return up ? [id, ...back(up)] : [id];
  };
  const [a, b] = [back(from), back(to)];
  const meet = a.find((id) => b.includes(id))!;
  const down = a.slice(0, a.indexOf(meet)).flatMap((id) => [...ROADS.get(id)!.line].reverse());
  const up = b.slice(0, b.indexOf(meet)).reverse().flatMap((id) => ROADS.get(id)!.line);
  return [...down, ...up];
}

// --- fitting a window -------------------------------------------------------

/** Rows of the plate over the map. */
export const HEAD = 26;
/** Rows of mountains over the places' own 396: every window can go up there. */
export const CREST = 136;
export interface WorldFit {
  /** Column the 195 start at. */
  ox: number;
  /** Rows of the map, and the one the places' own rows count from. A window
   *  too short for all of it scrolls. */
  tall: number;
  up: number;
}
export function worldFit({ view, rows }: Page): WorldFit {
  const spare = Math.max(0, rows - HEAD - WORLD.h - CREST);
  return { ox: (view - W) >> 1, tall: CREST + WORLD.h + spare, up: CREST + Math.max(spare >> 1, spare - (WORLD.rows - WORLD.up - WORLD.h)) };
}
/** The row of the map at the top of the window when it opens: on whoever stands at `stands`, in a
 *  window too short for all nine dungeons; and never up in the mountains unless that is where
 *  they stand. */
export function opensAt({ rows }: Pick<Page, "rows">, up: number, stands: string): number {
  const seen = rows - HEAD;
  const middle = placeAt(stands).y + up - seen / 2;
  if (stands === RIFT.id) return Math.max(0, middle);
  return seen >= WORLD.h ? up - ((seen - WORLD.h) >> 1) : Math.max(up, middle);
}

export const CARD_W = 187;
const GAP = 12;
export interface LandFit {
  /** The card beside the path, not under it. */
  two: boolean;
  ox: number;
  card: { x: number; y: number };
}
/** A dungeon's own page: `head` rows of plate, and its card `h` tall. */
export function landFit({ view, rows }: Page, head: number, h: number): LandFit {
  const two = view >= W + GAP + CARD_W + 6;
  const ox = two ? (view - W - GAP - CARD_W) >> 1 : (view - W) >> 1;
  return two
    ? { two, ox, card: { x: ox + W + GAP, y: head + Math.max(4, (rows - head - h) >> 1) } }
    : { two, ox, card: { x: (view - CARD_W) >> 1, y: rows - h - 3 } };
}

// --- names ------------------------------------------------------------------

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}
export interface NamePlate extends Rect {
  L: string[];
  face: Face;
  /** Columns before the words: a tick or a padlock. */
  lead: number;
}
/** The plate under a dungeon. The top two stand side by side, so their names
 *  take two lines. */
export function namePlate(n: Pick<TrailNode, "id" | "label" | "state" | "uncharted">, { ox, view }: { ox: number; view: number }): NamePlate {
  const p = placeAt(n.id);
  const cx = Math.round(p.x + ox);
  const y = Math.round(p.y) + 2;
  if (n.uncharted) {
    const w = textWidth(n.label) + 4;
    return { x: cx - (w >> 1), y, w, h: 12, L: [n.label], face: "body", lead: 0 };
  }
  const L = p.y < 60 ? wrapText(n.label, 60) : [n.label];
  const lead = n.state === "current" ? 0 : 10;
  const face: Face = L.length < 2 && textWidth(n.label) > 90 ? "narrow" : "body";
  const w = Math.max(...L.map((l) => textWidth(l, face))) + lead + 9;
  return { x: Math.max(2, Math.min(view - w - 2, cx - (w >> 1))), y, w, h: 4 + L.length * 9, L, face, lead };
}
/** What a tap on a dungeon may hit: its walls and its name. */
export function tapBox(n: Pick<TrailNode, "id" | "label" | "state" | "uncharted">, fit: { ox: number; view: number }): Rect {
  const p = placeAt(n.id);
  const name = namePlate(n, fit);
  const cx = Math.round(p.x + fit.ox);
  // (A castle is more to aim at than a gate.)
  const [half, high] = n.id === RIFT.id ? [44, 92] : [25, n.uncharted ? 14 : 33];
  const x = Math.min(cx - half, name.x);
  const y = Math.round(p.y) - high;
  return { x, y, w: Math.max(cx + half, name.x + name.w) - x, h: name.y + name.h - y };
}

// --- lore -------------------------------------------------------------------

export interface Slip extends Rect {
  id: string;
  L: string[];
}
const NARROWEST = 52;
const meets = (a: Rect, b: Rect, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;
/** Slips of paper pinned beside the dungeons they tell of, wherever nothing
 *  else stands; one that finds no such place stays off the map. */
export function slips(notes: readonly { nodeId: string; text: string }[], nodes: readonly TrailNode[], fit: { ox: number; view: number }): Slip[] {
  const taken: Rect[] = nodes.flatMap((n) => {
    const p = placeAt(n.id);
    const cx = Math.round(p.x + fit.ox);
    if (n.id === RIFT.id) return [namePlate(n, fit), { x: TORN.x + 14 + fit.ox, y: TORN.y, w: TORN.w - 28, h: TORN.h }];
    return n.uncharted ? [namePlate(n, fit)] : [namePlate(n, fit), { x: cx - 27, y: Math.round(p.y) - (p.y > 100 && p.y < 120 ? 84 : 48), w: 54, h: 48 }];
  });
  // The roads that show: nothing is laid over them either.
  for (const n of nodes) {
    const road = ROADS.get(n.id);
    if (road && !n.uncharted) for (const s of stones(road.line)) taken.push({ x: Math.round(s.x + fit.ox) - 3, y: Math.round(s.y) - 3, w: 6, h: 6 });
  }
  const [from, to] = [Math.max(3, fit.ox - 120), Math.min(fit.view - 3, fit.ox + W + 120)];
  const out: Slip[] = [];
  for (const note of notes) {
    const p = placeAt(note.nodeId);
    let best: { slip: Slip; far: number } | null = null;
    for (const w of [96, 84, 74, 64, 57, NARROWEST]) {
      const L = wrapText(note.text, w - 11, "narrow");
      if (L.some((l) => textWidth(l, "narrow") > w - 11)) continue;
      const h = L.length * 8 + 8;
      for (let x = from; x + w <= to; x += 3) {
        for (let y = note.nodeId === RIFT.id ? 3 - CREST : 3; y + h <= WORLD.h - 3; y += 3) {
          const slip = { id: note.nodeId, L, x, y, w, h };
          // Beside its dungeon, not somewhere along the way; wide sooner than long.
          const far = Math.hypot(x + w / 2 - p.x - fit.ox, (y + h / 2 - p.y + 14) * 1.3) + h * 0.35;
          if ((best && far >= best.far) || taken.some((t) => meets(slip, t, 1))) continue;
          best = { slip, far };
        }
      }
    }
    if (!best) continue;
    out.push(best.slip);
    taken.push(best.slip);
  }
  return out;
}

// --- a dungeon's page -------------------------------------------------------

/** The lore line under its name. */
export const headLines = (hint: string, view: number) => wrapText(hint, view - 14, "narrow");
export const headRows = (lines: number) => 24 + lines * 8;

export interface CardPlan {
  h: number;
  level: string[];
  /** Side of a foe's box, and how many stand in a row. */
  foe: number;
  abreast: number;
  twists: string[];
  reward: string[];
  bonus: string[];
  gift: string[];
  secret: string[];
  /** The row each block starts on. */
  at: { tiers: number; level: number; foes: number; twists: number; reward: number; secret: number; enter: number };
}
export const CARD_PAD = 7;
/** Why a difficulty is shut stands in one line, beside a lock. */
export const whyFace = (why: string): "body" | "narrow" => (textWidth(why) <= CARD_W - CARD_PAD * 2 - 11 ? "body" : "narrow");
export function cardPlan(f: DungeonFacts, warbandLv: number): CardPlan {
  const w = CARD_W - CARD_PAD * 2;
  const level = [`Recommended: Lv ${f.recommended}+`, ...(f.underleveled ? [`Your warband is Lv ${warbandLv}`] : [])];
  // (More than fit side by side in boxes big enough for a face stand in two rows, a little
  // smaller: the whole way down has to stay in view over the card.)
  const deep = f.foes.length > 7 ? 2 : 1;
  const abreast = Math.ceil(f.foes.length / deep);
  const foe = Math.min(deep > 1 ? 29 : 32, Math.floor((w + 3) / abreast) - 3);
  const twists = f.twists.flatMap((t) => wrapText(t, w, "narrow"));
  const reward = wrapText(f.reward, w - (f.cleared ? 10 : 0));
  const bonus = f.bonus ? wrapText(f.bonus, w) : [];
  const gift = f.gift ? wrapText(f.gift, w) : [];
  const secret = f.secret ? wrapText(f.secret, w, "narrow") : [];
  const at = { tiers: 20, level: f.tiers.length ? 38 : 21, foes: 0, twists: 0, reward: 0, secret: 0, enter: 0 };
  at.foes = at.level + 3 + level.length * 9;
  at.twists = at.foes + deep * (foe + 14);
  at.reward = at.twists + (twists.length ? twists.length * 8 + 3 : 0);
  at.secret = at.reward + (reward.length + bonus.length + gift.length) * 9 + 1;
  at.enter = at.secret + secret.length * 8 + 2;
  return { h: at.enter + 25, level, foe, abreast, twists, reward, bonus, gift, secret, at };
}
