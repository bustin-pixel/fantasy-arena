// ============================================================================
// What the Collection's panels are drawn from (a unit's Info, the Bag, equipping
// from it): their frame, a piece's name with its stars, the marks beside the
// stats, and the blocks of a unit's page. Every block says how tall it is, so
// the layout and the drawing can't disagree.
// ============================================================================

import type { ItemSlot } from "@/types";
import { describeItemKey, parseItemKey, type ItemKey, type ItemQuality } from "@/data/items";
import type { SkillFact, StatFact, StatId } from "@/meta/unitFacts";
import { clipped, dither, dot, icon, plate, RARITY_INK, rarityFrame, rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import type { Face } from "@/components/pixel/font";
import { piece, type Pieces } from "@/components/forge/art";

// --- marks ------------------------------------------------------------------

export const MARK = {
  hp: [".QQ.QQ.", "QDQQQQq", "QQQQQQq", "QQQQQqq", ".QQQqq.", "..Qqq..", "...q..."],
  dmg: [".....66", "....6D6", "...6D6.", "z.6D6..", ".zD6...", ".Gz....", "G..z..."],
  atk: ["GGGGGGG", ".5DDD5.", "..5D5..", "...F...", "..5F5..", ".5FFF5.", "GGGGGGG"],
  move: [".zzz...", ".zyy...", ".zyy...", ".zyyy..", ".zyyyyy", "zzyyyyy", "xx.xxxx"],
  range: ["zz.....", ".5z....", ".5.z...", "66666DD", ".5.z...", ".5z....", "zz....."],
  check: ["......l", ".....ll", "l...ll.", "ll.ll..", ".lll...", "..l...."],
  cast: ["GGGGG", ".5D5.", "..F..", ".5F5.", "GGGGG"],
  cooldown: ["..66.6", ".6..66", "6..666", "6....6", ".6..6.", "..66.."],
  close: ["66...66", "666.666", ".66666.", "..666..", ".66666.", "666.666", "66...66"],
  /** A Demon Heart: black, and still burning in its cracks. */
  /** A fifth of the one below. */
  demonPiece: ["..kkk....", ".kqQqk...", "kqQHqqk..", ".kqqGHk..", "..kqGqk..", "..kqqk...", "...kqk...", "....k...."],
  demon: [".kkk.kkk.", "kqQqkqQqk", "kQqHqqGqk", "kqqGHqqqk", "kkqqGHqkk", ".kkqqGkk.", "..kkqkk..", "...kkk..."],
} as const satisfies Record<string, readonly string[]>;

/** What an empty slot is for. */
export const SLOT_MARK: Record<ItemSlot, readonly string[]> = {
  weapon: ["........33", ".......343", "......343.", ".....343..", "3...343...", "33.343....", ".3333.....", "..333.....", ".33.33....", "33...3...."],
  armor: ["3333.33333", "3444344443", "3444344443", "3333333333", "3444344443", "3444344443", ".34434443.", ".34434443.", "..334433..", "....33...."],
  trinket: ["....33....", "...3443...", "..34..43..", ".34....43.", "34......43", ".34....43.", "..34..43..", "...3443...", "....33....", ".........."],
};

const STARLET = ["..#..", "#####", ".###.", ".#.#."];
function starlets(g: Ctx, x: number, y: number, n: number): void {
  for (let s = 0; s < n; s++) STARLET.forEach((r, j) => [...r].forEach((c, i) => c === "#" && dot(g, x + s * 6 + i, y + j, "H")));
}

// --- words ------------------------------------------------------------------

export const LINE = 9;
export const capital = (s: string) => s[0].toUpperCase() + s.slice(1);
export function lines(g: Ctx, L: readonly string[], x: number, y: number, c: Ink, face: Face = "body", step = LINE): void {
  L.forEach((l, i) => text(g, l, x, y + i * step, c, { face, shadow: "K" }));
}

/** A name with its stars behind it: they never stand alone unless the last word
 *  leaves them no room. */
export interface Starred {
  L: string[];
  star: number;
  face: Face;
}
export function starred(name: string, star: number, max: number, face: Face = "body"): Starred {
  const L = wrapText(name, max, face);
  if (textWidth(L[L.length - 1], face) + 2 + star * 6 > max) L.push("");
  return { L, star, face };
}
export function drawStarred(g: Ctx, { L, star, face }: Starred, x: number, y: number, ink: Ink): void {
  lines(g, L, x, y, ink, face);
  const last = L[L.length - 1];
  starlets(g, x + (last ? textWidth(last, face) + 3 : 0), y + (L.length - 1) * LINE + 1, star);
}

const tagWidth = (s: string) => textWidth(s, "narrow") + 6;
/** A small label: a rarity, Active / Passive, Warband. */
export function tag(g: Ctx, x: number, y: number, s: string, face: Ink, edge: Ink, ink: Ink): number {
  const w = tagWidth(s);
  rect(g, x, y, w, 10, "k");
  rect(g, x + 1, y + 1, w - 2, 8, face);
  rect(g, x + 1, y + 1, w - 2, 1, edge);
  text(g, s, x + 3, y + 2, ink, { face: "narrow" });
  return w;
}
export function warbandTag(g: Ctx, cx: number, y: number): void {
  tag(g, cx - (tagWidth("Warband") >> 1), y, "Warband", "o", "f", "E");
}
export function levelTag(g: Ctx, x: number, y: number, level: number): number {
  const s = `Lv ${level}`;
  const w = textWidth(s) + 6;
  rect(g, x, y, w, 10, "k");
  rect(g, x + 1, y + 1, w - 2, 8, "x");
  rect(g, x + 1, y + 1, w - 2, 1, "G");
  text(g, s, x + 3, y + 2, "F");
  return w;
}
export function heading(g: Ctx, s: string, x: number, y: number, w: number): void {
  const tw = text(g, s, x, y, "H", { face: "bold", shadow: "k" });
  rect(g, x + tw + 6, y + 3, w - tw - 6, 1, "3");
  rect(g, x + tw + 6, y + 4, w - tw - 6, 1, "K");
}
/** A list with a stud before each: every item's lines, their height, drawing. */
export const listed = (items: readonly string[], max: number) => items.map((s) => wrapText(s, max - 8));
export const listHeight = (L: string[][], gap = 1) => L.reduce((n, l) => n + l.length * LINE + gap, 0);
export function drawList(g: Ctx, L: string[][], x: number, y: number, gap = 1): void {
  for (const l of L) {
    rect(g, x, y + 2, 3, 3, "l");
    lines(g, l, x + 8, y, "l");
    y += l.length * LINE + gap;
  }
}

// --- frames -----------------------------------------------------------------

/** The iron a panel is framed in, its line in a quality. (x, y, w, h) is the
 *  frame; its shadow stands one pixel outside. */
export function frame(g: Ctx, x: number, y: number, w: number, h: number, q: ItemQuality): void {
  const { c, d } = RARITY_INK[q];
  rect(g, x + 1, y - 1, w - 2, h + 2, "K");
  rect(g, x - 1, y + 1, w + 2, h - 2, "K");
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, c);
  rect(g, x + 1, y + h - 2, w - 2, 1, d);
  rect(g, x + w - 2, y + 1, 1, h - 2, d);
  plate(g, x + 2, y + 2, w - 4, h - 4, "a", "c", "K");
}

/** A piece in its alcove, `foot` rows under the top of the frame. */
export function boxed(g: Ctx, art: Pieces | null, key: ItemKey, x: number, y: number, w: number, h: number, foot: number, cut: "full" | "small"): void {
  const p = parseItemKey(key);
  if (!p) return;
  rarityFrame(g, x, y, w, h, p.quality);
  clipped(g, x + 3, y + 3, w - 6, h - 6, () => piece(g, art, p.line.id, x + (w >> 1), y + foot, cut));
}

// --- the blocks of a unit's page --------------------------------------------

/** Its role, and beside it (or under it, if the two are too long) its tendency. */
export function roleLines(role: string, tendency: string, w: number): { beside: boolean; h: number } {
  const beside = textWidth(`${role} \u00b7 ${tendency}`) <= w;
  return { beside, h: beside ? LINE : LINE * 2 };
}
export function drawRole(g: Ctx, role: string, tendency: string, beside: boolean): void {
  const at = text(g, beside ? `${role} \u00b7 ` : role, 0, 0, "D", { shadow: "K" });
  text(g, tendency, beside ? at + 1 : 0, beside ? 0 : LINE, "E", { shadow: "K" });
}

export const XP_H = 17;
export function drawXp(g: Ctx, w: number, into: number, need: number | null, level: number): void {
  rect(g, 0, 0, w, 7, "k");
  rect(g, 1, 1, w - 2, 5, "1");
  const f = Math.round((w - 2) * (need === null ? 1 : into / need));
  rect(g, 1, 1, f, 5, "f");
  rect(g, 1, 1, f, 2, "E");
  rect(g, 1, 5, f, 1, "e");
  if (f > 2) rect(g, f, 1, 1, 5, "F");
  text(g, need === null ? "Max level" : `${into} / ${need} XP to Lv ${level + 1}`, w, 9, "C", { align: "right", shadow: "K" });
}

export const STAT_H = 12;
/** Columns before a stat's bar, and after it for the number. */
const STAT_X = 62;
const STAT_END = 58;
const STAT_INK: Record<StatId, [body: Ink, light: Ink, dark: Ink]> = {
  hp: ["J", "l", "L"],
  dmg: ["f", "E", "e"],
  atk: ["G", "F", "h"],
  move: ["u", "t", "U"],
  range: ["v", "V", "V"],
};
/** Columns a stat's number and its bonus take. */
export const statEnd = (s: StatFact) => 4 + textWidth(s.value) + (s.bonus ? 3 + textWidth(s.bonus, "narrow") : 0);
export const STAT_ROOM = STAT_END;
export function drawStat(g: Ctx, w: number, y: number, s: StatFact): void {
  icon(g, MARK[s.id], 0, y);
  text(g, s.label, 11, y, "C", { shadow: "K" });
  const [body, light, dark] = STAT_INK[s.id];
  const [x, bw] = [STAT_X, w - STAT_X - STAT_END];
  rect(g, x, y - 1, bw, 9, "k");
  rect(g, x + 1, y, bw - 2, 7, "1");
  rect(g, x + 1, y + 7, bw - 2, 1, "3");
  const part = Math.max(0, Math.min(1, s.part));
  const f = Math.round((bw - 2) * part);
  rect(g, x + 1, y, f, 7, body);
  rect(g, x + 1, y, f, 2, light);
  rect(g, x + 1, y + 5, f, 2, dark);
  for (let i = 1; i < 10; i++) rect(g, x + 1 + Math.round(((bw - 2) * i) / 10), y, 1, 7, i / 10 < part ? dark : "k");
  const at = x + bw + 4;
  const vw = text(g, s.value, at, y, "D", { shadow: "K" });
  if (s.bonus) text(g, s.bonus, at + vw + 3, y, "l", { face: "narrow", shadow: "K" });
}

export interface SkillPlan {
  L: string[];
  /** What its rank does, under its words. */
  R: string[];
  /** Cast time and cooldown, and whether they need a line of their own. */
  meta: { mark: readonly string[]; s: string }[];
  apart: boolean;
  h: number;
}
const metaWidth = (m: SkillPlan["meta"]) => m.reduce((n, { mark, s }) => n + mark[0].length + 3 + textWidth(s, "narrow") + 6, 0);
export function skillPlan(s: SkillFact, w: number): SkillPlan {
  const meta: SkillPlan["meta"] = [];
  if (s.cast) meta.push({ mark: MARK.cast, s: `Cast ${s.cast}s` });
  if (s.cooldown) meta.push({ mark: MARK.cooldown, s: `${s.cooldown}s` });
  const L = wrapText(s.text, w - 14);
  const apart = meta.length > 0 && 8 + textWidth(s.name, "bold") + 6 + tagWidth(s.kind) + 4 + metaWidth(meta) > w - 4;
  const R = s.rank ? wrapText(s.rank, w - 14) : [];
  return { L, R, meta, apart, h: 21 + (apart ? 10 : 0) + L.length * LINE + (R.length ? R.length * LINE + 2 : 0) };
}
export function drawSkill(g: Ctx, w: number, s: SkillFact, { L, R, meta, apart, h }: SkillPlan): void {
  const on = s.kind === "Active";
  plate(g, 0, 0, w, h, "1", "3", "K");
  rect(g, 1, 1, 2, h - 2, on ? "f" : "c");
  text(g, s.name, 8, 5, "H", { face: "bold", shadow: "k" });
  tag(g, 14 + textWidth(s.name, "bold"), 4, s.kind, on ? "o" : "a", on ? "f" : "c", on ? "E" : "6");
  let x = apart ? 8 : w - 1 - metaWidth(meta);
  for (const m of meta) {
    icon(g, m.mark, x, apart ? 16 : 6);
    x += m.mark[0].length + 3;
    x += text(g, m.s, x, apart ? 15 : 5, "6", { face: "narrow" }) + 6;
  }
  const y = 17 + (apart ? 10 : 0);
  lines(g, L, 8, y, "C");
  lines(g, R, 8, y + L.length * LINE + 2, "E");
}

// --- a slot's list ----------------------------------------------------------

/** Columns of a row before its words, and after them for its button: a piece that is
 *  worn has Remove, any other Equip. */
const ROW_X = 40;
const ROW_END = { equip: 44, remove: 53 };
export const PICK_BUTTON = { equip: { x: 41, w: 38 }, remove: { x: 48, w: 45 }, y: 4, h: 16 };
export interface PickPlan {
  key: ItemKey;
  name: Starred;
  effects: string[];
  h: number;
}
export function pickPlan(key: ItemKey, w: number, worn = false, level = 1): PickPlan {
  const p = parseItemKey(key)!;
  // The button stands beside the name too.
  const name = starred(p.line.name, p.star, w - ROW_X - (worn ? ROW_END.remove : ROW_END.equip));
  const all = describeItemKey(key, level);
  // Beside the button (and the "Equipped" under it) lines are shorter than below it.
  const clear = worn ? 34 : PICK_BUTTON.y + PICK_BUTTON.h;
  const room = (i: number) => w - ROW_X - (effectRow(name, i) < clear ? (worn ? ROW_END.remove : ROW_END.equip) : 5);
  const flow = (parts: string[]): string[] => {
    const L: string[] = [];
    for (const part of parts) {
      let line = "";
      for (const word of part.split(" ")) {
        const more = line ? `${line} ${word}` : word;
        if (line && textWidth(more, "narrow") > room(L.length)) {
          L.push(line);
          line = word;
        } else line = more;
      }
      L.push(line);
    }
    return L;
  };
  // An effect to a line; a piece with many has them run on.
  const apart = flow(all);
  const effects = apart.length + name.L.length <= 4 ? apart : flow([all.join(" \u00b7 ")]);
  return { key, name, effects, h: Math.max(40, effectRow(name, effects.length) + 2) };
}
/** The row of the picture its i-th line of effects starts on. */
export const effectRow = (name: Starred, i: number): number => 5 + name.L.length * LINE + i * 8;
export function drawPick(g: Ctx, art: Pieces | null, w: number, { key, name, effects, h }: PickPlan, worn: boolean): void {
  const p = parseItemKey(key)!;
  plate(g, 0, 0, w, h, worn ? "m" : "1", worn ? "M" : "3", "K");
  boxed(g, art, key, 2, 2, 34, 36, 30, "small");
  drawStarred(g, name, ROW_X, 4, RARITY_INK[p.quality].c);
  lines(g, effects, ROW_X, effectRow(name, 0), "C", "narrow", 8);
  if (!worn) return;
  text(g, "Equipped", w - 5, 27, "l", { face: "narrow", align: "right" });
  icon(g, MARK.check, w - 14 - textWidth("Equipped", "narrow"), 26);
}

// --- edges of a list that goes on -------------------------------------------

export const FADE = 9;
export function drawFade(g: Ctx, w: number): void {
  dither(g, 0, 0, w, 4, "K", 4);
  dither(g, 0, 4, w, 5, "K", 2);
}

/** The one who wears it, in the little room beside its face: a line, a line to
 *  a word, or one long word split by a hyphen. */
export function holderLines(name: string, room: number): string[] {
  const fits = (s: string) => textWidth(s, "narrow") <= room;
  if (fits(name)) return [name];
  const words = name.split(" ");
  if (words.length > 1 && words.every(fits)) return wrapText(name, room, "narrow");
  let at = name.length - 1;
  while (at > 2 && !fits(`${name.slice(0, at)}-`)) at--;
  at = Math.min(at, Math.ceil(name.length / 2) + 1);
  return [`${name.slice(0, at)}-`, name.slice(at)];
}
