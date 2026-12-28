// ============================================================================
// The pixel notice board, worked out in art pixels before anything is drawn:
// what each sheet pinned to it says, how tall that makes it, and where the
// sheets hang. The rules themselves are in components/quests/useQuestBoard.
// ============================================================================

import { describeQuest, questLocation, WELCOME_QUEST_ID, WELCOME_QUEST_TITLE, type ActiveQuest, type QuestNotice } from "@/meta/quests";
import { describeWeekly, isFinalStage, type MonthlySagaState, type SagaTheme, type WeeklyQuest } from "@/meta/questCycles";
import { QUEST_ACTIVE_MAX, SAGA_FINALE_CHEST, WEEKLY_SWEEP_CHEST_TIER, type ChestTier } from "@/meta/economy";
import { DIFFICULTY_LABEL, KIND_TITLE, WEEKLY_TITLE, type BoardTab } from "@/components/quests/useQuestBoard";
import { CHEST_LABEL } from "@/meta/economy";
import { purseWidth, textWidth, wrapText, type ButtonKind } from "@/components/pixel/kit";
import { BOARD } from "./atlasSheets";
import { W, type PageFit } from "./fit";
import { LINE } from "./panelArt";
import { stampWidth, type StampKind } from "./sheetArt";

const num = (n: number) => n.toLocaleString("en-US");

// --- what a sheet says ------------------------------------------------------

export interface Act {
  id: "claim" | "accept" | "abandon" | "yes" | "no";
  label: string;
  kind: ButtonKind;
  /** The names the guides know the buttons by. */
  className: string;
  disabled?: boolean;
}
export interface SheetDef {
  id: string;
  seed: number;
  className: string;
  title: string;
  stamp?: [words: string, kind: StampKind];
  /** The saga's stages: to come, under way, done. */
  dots?: (0 | 1 | 2)[];
  /** Told before the ask. */
  lore?: string;
  ask: string;
  /** Told after it. */
  where?: string;
  count?: [n: number, goal: number];
  pips?: boolean[];
  gold?: number;
  shards?: number;
  chest?: ChestTier;
  act?: Act;
  /** "Abandon?", asked in the button's place. */
  asking?: boolean;
  /** Gilt edges: something here waits to be claimed. */
  lit?: boolean;
  faded?: boolean;
}
const CLAIM: Act = { id: "claim", label: "CLAIM", kind: "gold", className: "quest-btn claim" };
export const SURE: { words: string; acts: Act[] } = {
  words: "Abandon?",
  acts: [
    { id: "yes", label: "YES", kind: "ember", className: "quest-btn danger" },
    { id: "no", label: "NO", kind: "iron", className: "quest-btn" },
  ],
};
/** The same sheet always hangs the same way. */
const seedOf = (id: string) => [...id].reduce((n, ch) => (n * 31 + ch.charCodeAt(0)) % 997, 7);
const whereOf = (q: QuestNotice) => {
  const at = questLocation(q);
  return at ? `Found in ${at}` : undefined;
};

export function acceptedSheet(q: ActiveQuest, asking: boolean): SheetDef {
  const done = q.progress >= q.goal;
  return {
    id: q.id, seed: seedOf(q.id), className: `quest-card active${done ? " complete" : ""}`,
    title: q.id === WELCOME_QUEST_ID ? WELCOME_QUEST_TITLE : KIND_TITLE[q.kind],
    stamp: done ? ["COMPLETE", "done"] : [DIFFICULTY_LABEL[q.difficulty], q.difficulty],
    ask: describeQuest(q), where: whereOf(q), count: [q.progress, q.goal], gold: q.gold, chest: q.chestTier,
    act: done ? CLAIM : { id: "abandon", label: "ABANDON", kind: "iron", className: "quest-btn subtle" },
    asking: asking && !done, lit: done,
  };
}
export const offerSheet = (q: QuestNotice, slotsFree: boolean): SheetDef => ({
  id: q.id, seed: seedOf(q.id), className: "quest-card", title: KIND_TITLE[q.kind], stamp: [DIFFICULTY_LABEL[q.difficulty], q.difficulty],
  ask: describeQuest(q), where: whereOf(q), gold: q.gold, chest: q.chestTier,
  act: { id: "accept", label: slotsFree ? "ACCEPT" : "SLOTS FULL", kind: slotsFree ? "ember" : "off", className: "quest-btn accept", disabled: !slotsFree },
});
export function contractSheet(q: WeeklyQuest, claimed: boolean): SheetDef {
  const done = q.progress >= q.goal;
  const ready = done && !claimed;
  return {
    id: q.id, seed: seedOf(q.id), className: `quest-card weekly${ready ? " complete" : ""}`, title: WEEKLY_TITLE[q.kind],
    stamp: claimed ? ["COLLECTED", "gone"] : done ? ["COMPLETE", "done"] : ["Weekly", "weekly"],
    ask: describeWeekly(q), count: [q.progress, q.goal], gold: q.gold, chest: q.chestTier, act: ready ? CLAIM : undefined, lit: ready, faded: claimed,
  };
}
export const sweepSheet = (claimed: boolean[], collected: boolean, earned: boolean): SheetDef => ({
  id: "sweep", seed: 31, className: `quest-card sweep${earned ? " complete" : ""}`, title: "Weekly Sweep",
  stamp: collected ? ["COLLECTED", "gone"] : ["Bonus", "bonus"], ask: "Complete every contract this week", pips: claimed,
  chest: WEEKLY_SWEEP_CHEST_TIER, act: earned ? CLAIM : undefined, lit: earned, faded: collected,
});
export function sagaSheet(saga: MonthlySagaState, theme: SagaTheme): SheetDef {
  const stage = theme.stages[saga.stage];
  const base = {
    id: "saga", seed: 41, className: "quest-card saga", title: theme.title, lore: theme.flavor,
    dots: theme.stages.map((_, i): 0 | 1 | 2 => (i < saga.stage ? 2 : i === saga.stage ? 1 : 0)),
  };
  if (!stage) return { ...base, ask: "Saga complete \u2014 a new tale begins on the 1st." };
  const ready = saga.progress >= stage.goal;
  return {
    ...base, className: `quest-card saga${ready ? " complete" : ""}`, ask: `Stage ${saga.stage + 1} of ${theme.stages.length} \u2014 ${stage.desc}`, count: [saga.progress, stage.goal],
    gold: stage.gold, shards: stage.shards || undefined, chest: isFinalStage(saga) ? SAGA_FINALE_CHEST : undefined, act: ready ? CLAIM : undefined, lit: ready,
  };
}
/** All of it in one breath, for those who can't see it. */
export function spoken(q: SheetDef): string {
  const pay = [q.gold && `${num(q.gold)} gold`, q.shards && `${q.shards} Soul Shards`, q.chest && CHEST_LABEL[q.chest]].filter(Boolean).join(", ");
  return [
    q.title, q.stamp?.[0], q.lore, q.ask, q.where, q.count && `${num(Math.min(...q.count))} of ${num(q.count[1])}`,
    q.pips && `${q.pips.filter(Boolean).length} of ${q.pips.length} collected`, pay && `Pays ${pay}`,
  ].filter(Boolean).join(". ");
}

// --- how it is laid out -----------------------------------------------------

export const PAD = 7;
export const BUTTON_H = 15;
export const buttonWidth = (label: string) => textWidth(label, "bold") + 14;
export interface SheetPlan {
  w: number;
  h: number;
  title: string[];
  lore: string[];
  ask: string[];
  where: string[];
  /** The row each part starts on. */
  at: { title: number; lore: number; ask: number; where: number; count: number; pips: number; pay: number; act: number };
  /** What it pays, left to right. */
  pay: { kind: "gold" | "gem" | "chest"; x: number; s: string }[];
  /** The buttons as they stand now, and where "Abandon?" is written. */
  acts: (Act & { x: number; w: number })[];
  question: { x: number; y: number } | null;
}
export function sheetPlan(q: SheetDef, w: number): SheetPlan {
  const max = w - PAD * 2;
  const beside = q.stamp ? stampWidth(q.stamp[0]) + 4 : q.dots ? q.dots.length * 8 + 4 : 0;
  const title = wrapText(q.title, max - beside);
  const lore = q.lore ? wrapText(q.lore, max) : [];
  const ask = wrapText(q.ask, max);
  const where = q.where ? wrapText(q.where, max) : [];

  const pay: SheetPlan["pay"] = [];
  let x = PAD;
  const put = (kind: "gold" | "gem" | "chest", s: string) => {
    pay.push({ kind, x, s });
    x += 12 + textWidth(s) + 6;
  };
  if (q.gold) put("gold", num(q.gold));
  // (Next to a chest there is no room for the words; its gem says it.)
  if (q.shards) put("gem", q.chest ? `${q.shards}` : `${q.shards} Soul Shards`);
  if (q.chest) put("chest", CHEST_LABEL[q.chest]);
  const bw = q.act ? buttonWidth(q.act.label) : 0;
  // What it pays and its button share a row if there is room.
  const apart = q.act !== undefined && x - 6 + 4 + bw > w - PAD + 2;

  let y = 6;
  const at = { title: y, lore: 0, ask: 0, where: 0, count: 0, pips: 0, pay: 0, act: 0 };
  y += title.length * LINE + 2;
  at.lore = y;
  y += lore.length * LINE + (lore.length ? 1 : 0);
  at.ask = y;
  y += ask.length * LINE;
  at.where = y;
  y += where.length * LINE + 1;
  at.count = y;
  if (q.count) y += 11;
  at.pips = y;
  if (q.pips) y += 10;
  at.pay = y + (q.act && !apart ? 4 : 1);
  if (pay.length) y += q.act && !apart ? 0 : 12;
  at.act = y;
  if (q.act) y += 18;

  const now = q.asking ? SURE.acts : q.act ? [q.act] : [];
  let right = w - PAD + 2;
  const acts = [...now].reverse().map((a) => {
    const aw = buttonWidth(a.label);
    right -= aw;
    const spot = { ...a, x: right, w: aw };
    right -= 3;
    return spot;
  }).reverse();
  // Asked where the pay stood, or in a row of its own under it.
  const question = q.asking ? { x: PAD, y: at.act + 4 } : null;
  return { w, h: y + 3, title, lore, ask, where, at, pay: question && !apart ? [] : pay, acts, question };
}

// --- where the sheets hang --------------------------------------------------

export interface BoardFit {
  wide: boolean;
  x: number;
  y: number;
  w: number;
  h: number;
  close: { x: number; y: number };
  title: { x: number; y: number };
  /** The purse ends here. */
  purse: number;
  tabs: { x: number; y: number };
  body: { x: number; y: number; w: number; h: number };
  /** Columns of sheets, and how wide a sheet is. */
  per: number;
  sheet: number;
  /** Where the i-th column starts, in the body. */
  colAt: (i: number) => number;
}
export const TAB_W = 48;
const GAP = 6;
/** Rows at the foot of the board that belong to its frame. */
export const FOOT = 14;
export function boardFit({ view, rows }: Pick<PageFit, "view" | "rows">): BoardFit {
  const wide = view >= 230;
  const w = wide ? Math.min(view, BOARD.wide.w) & ~1 : W;
  const h = Math.min(rows, wide ? BOARD.wide.h : BOARD.narrow.h);
  const side = wide ? 16 : 11;
  const inner = w - side * 2;
  const per = wide ? (w >= 520 ? 3 : w >= 356 ? 2 : 1) : 1;
  const sheet = Math.min(230, Math.floor((inner - GAP * (per - 1)) / per));
  const start = (inner - per * sheet - GAP * (per - 1)) >> 1;
  const body = { x: side - 3, y: 82, w: inner + 6, h: h - 82 - 12 };
  return {
    wide, x: (view - w) >> 1, y: (rows - h) >> 1, w, h,
    close: { x: w - 20, y: wide ? 34 : 5 }, title: wide ? { x: 26, y: 40 } : { x: 12, y: 48 }, purse: wide ? w - 28 : w - 9,
    tabs: { x: (w - TAB_W * 3 - 4) >> 1, y: 62 }, body, per, sheet, colAt: (i) => 3 + start + i * (sheet + GAP),
  };
}

export interface Hung {
  /** Words on the bare wood over the sheets. */
  heads: { id: string; x: number; y: number; w: number; s: string; note?: string; refresh?: boolean }[];
  sheets: { def: SheetDef; plan: SheetPlan; x: number; y: number }[];
  bare: { x: number; y: number; w: number } | null;
  tall: number;
}
export interface BoardNow {
  tab: BoardTab;
  accepted: SheetDef[];
  offers: SheetDef[];
  contracts: SheetDef[];
  saga: SheetDef;
}
export const BARE = "The board is bare \u2014 new notices are pinned each day.";
/** Sheets under one another, each in the column that has come least far. */
export function hang(fit: Pick<BoardFit, "per" | "sheet" | "colAt" | "body">, now: BoardNow, from = 6): Hung {
  const out: Hung = { heads: [], sheets: [], bare: null, tall: 0 };
  const pour = (defs: SheetDef[], cols: number[], y: number, w = fit.sheet, x?: number) => {
    const foot = cols.map(() => y);
    for (const def of defs) {
      const c = foot.indexOf(Math.min(...foot));
      const plan = sheetPlan(def, w);
      out.sheets.push({ def, plan, x: x ?? fit.colAt(cols[c]), y: foot[c] });
      foot[c] += plan.h + GAP;
    }
    return Math.max(...foot);
  };
  const all = Array.from({ length: fit.per }, (_, i) => i);
  const span = (cols: number[]) => fit.colAt(cols[cols.length - 1]) + fit.sheet - fit.colAt(cols[0]);
  const head = (id: string, s: string, cols: number[], y: number, note?: string, refresh?: boolean) => {
    const w = span(cols);
    out.heads.push({ id, x: fit.colAt(cols[0]) + 2, y, w: w - 2, s, note, refresh });
    return y + (note && textWidth(s) + 6 + textWidth(note) > w ? 21 : 12);
  };

  if (now.tab === "daily") {
    const mine = now.accepted.length > 0;
    const aside = mine && fit.per > 1;
    let y = from;
    let foot = from;
    if (mine) {
      foot = pour(now.accepted, [0], head("accepted", "Accepted", [0], y, `(${now.accepted.length}/${QUEST_ACTIVE_MAX})`));
      if (!aside) y = foot + 6;
    }
    const cols = aside ? all.slice(1) : all;
    const under = head("notices", "Notices", cols, y + 2, undefined, true) + 4;
    if (now.offers.length) foot = Math.max(foot, pour(now.offers, cols, under));
    else {
      out.bare = { x: fit.colAt(cols[0]) + 2, y: under + 2, w: span(cols) - 4 };
      foot = Math.max(foot, under + 2 + wrapText(BARE, out.bare.w).length * LINE + 6);
    }
    out.tall = foot;
  } else if (now.tab === "weekly") out.tall = pour(now.contracts, all, head("contracts", "Contracts", all, from, "resets Monday"));
  else {
    // One long tale: a wide sheet in the middle.
    const w = Math.min(span(all), 240);
    const x = fit.colAt(0) + ((span(all) - w) >> 1);
    out.heads.push({ id: "saga", x: x + 2, y: from, w: w - 2, s: "Saga of the Month", note: "resets on the 1st" });
    out.tall = pour([now.saga], [0], from + (textWidth("Saga of the Month") + 6 + textWidth("resets on the 1st") > w ? 21 : 12), w, x);
  }
  return out;
}
/** The title and the purse share a row. */
export const headRoom = (fit: BoardFit, gold: string) => fit.purse - purseWidth(gold, "gold") - fit.title.x - textWidth("Bulletin Board");

// --- the relic to choose ----------------------------------------------------

export const RELIC = { title: "Choose Your Relic", ask: "The Reliquary is open. Keep one:" };
export const relicPlan = (span: number) => {
  const w = Math.min(span, 240);
  const ask = wrapText(RELIC.ask, w - PAD * 2);
  const tw = Math.floor((w - PAD * 2 - 6) / 3);
  const y = 6 + LINE + 2 + ask.length * LINE + 3;
  return { w, ask, h: y + 74 + 7, tile: { w: tw, h: 74 }, at: (i: number) => ({ x: PAD + i * (tw + 3), y }) };
};
