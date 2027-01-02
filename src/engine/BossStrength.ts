// ============================================================================
// BossStrength - how strong a dungeon's boss and its rare are in each mode, and the
// marks on their health bar.
//
// A mark stands for a move. Nobody can hurt him past a mark until he has made that move:
// so every move is seen, however strong the warband (the user picked this, 2026-12-27).
// A mark goes as soon as its move has been made, wherever his bar is. If he stands at one
// and gets no chance to make the move (nobody in reach of it), it goes after STANDS ticks.
//
// `life` and `blow` (all the damage he does) come on top of his row in data/units and of his
// level; `missed` once more on top, on what a tap would have kept off somebody. They were
// tuned by win tests with the warband a player really has by then (2027-01-01, NOTES 4m): a
// boss lives about 90 seconds, a rare about 60; with nobody tapping 85 / 60 / 35 % are won.
// The WaveController calls `strengthen`, and the EndlessController with the numbers of IN_ENDLESS.
//
// What he raises, mends or has to lose is measured in parts of `whole(unit)`: his life
// as it was before `life` made more of it. So his cage does not get harder to cut
// open, nor his prayer to break, only because the fight lasts longer.
// ============================================================================
import type { BossMark, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";

type Move = NonNullable<BossMark["move"]>;
export type Mode = "normal" | "hard" | "elite";
/** On Normal, on Hard, on Elite. */
type Power = readonly [normal: number, hard: number, elite: number];
const COLUMN = { normal: 0, hard: 1, elite: 2 } as const;

interface Strength {
  life: Power;
  blow: Power;
  /** What a tap would have kept off somebody (his hold, the floor he has marked) strikes this
   *  much harder on top of `blow`: see `dearer`. */
  missed?: Power;
  /** A boss's: each move, and at which part of his life its mark is (0: not in that mode).
   *  A rare's: how many moves it has. Its marks do not say which: each asks for one more
   *  that nobody has seen yet. */
  marks: readonly (readonly [Move, ...Power])[] | number;
}

const AS_IS: Power = [1, 1, 1];
export const STRENGTH: Record<string, Strength> = {
  // The bosses. What comes at the killing blow (Bursting, Comes Apart) needs no mark, and
  // what the band can keep him from has none: Fresh Parts takes somebody to fall, Reforge a
  // piece nobody has smashed.
  // (A new player's first dungeon is measured with the starting four, at level 3 and without gear.)
  bloater: { life: [1.7, 1.91, 2.17], blow: [1.17, 0.93, 1.14], missed: [1.35, 1.89, 1.5], marks: [["belly_flop", 0.85, 0.85, 0.85], ["feast", 0.5, 0.5, 0.5]] },
  abomination: { life: [3.05, 2.52, 2.23], blow: [0.82, 1.07, 1.53], missed: [2.4, 2.15, 2.3], marks: [["spew", 0.85, 0.85, 0.85], ["hook_and_drag", 0.65, 0.65, 0.65]] },
  dire_alpha: { life: [2.82, 2.56, 2.71], blow: [0.51, 0.74, 0.81], missed: [2.3, 1.45, 1.75], marks: [["in_his_jaws", 0.85, 0.85, 0.85], ["into_the_dark", 0.5, 0.5, 0.5], ["too_fast", 0, 0, 0.33]] },
  elder_treant: { life: [0.75, 1.33, 1.5], blow: [0.93, 1.4, 1.75], missed: [2.5, 2.3, 3.2], marks: [["root_cage", 0.85, 0.85, 0.85], ["saplings", 0.5, 0.6, 0.6], ["forest", 0, 0, 0.33]] },
  rune_golem: { life: [2, 1.65, 1.35], blow: [1.66, 2.3, 1.2], missed: [2.4, 2.2, 1.35], marks: [["rune_slam", 0.87, 0.87, 0.87], ["plate_breaks", 0.75, 0.75, 0.75], ["plate_breaks", 0.5, 0.5, 0.5], ["plate_breaks", 0.25, 0.25, 0.25]] },
  forge_golem: { life: [2.99, 3.2, 3.2], blow: [0.97, 1.01, 0.84], missed: [2, 1.3, 1.5], marks: [["furnace_breath", 0.85, 0.85, 0.85], ["molten_floor", 0.5, 0.7, 0.7], ["meltdown", 0, 0, 0.5]] },
  eclipse_warden: { life: [3.22, 3.5, 3.6], blow: [0.33, 0.44, 0.52], missed: [1.6, 1.4, 1.5], marks: [["three_arrows", 0.85, 0.85, 0.85], ["eclipse", 0.5, 0.7, 0.7], ["two_wardens", 0, 0, 0.5]] },
  fallen_seraph: { life: [3.11, 3.28, 2.55], blow: [0.97, 1.57, 1.68], missed: [1.3, 1.85, 2.4], marks: [["judgement", 0.9, 0.9, 0.9], ["prayer", 0.75, 0.8, 0.8], ["choir", 0.5, 0.7, 0.7], ["last_flight", 0, 0, 0.5], ["choir", 0, 0.3, 0.3]] },
  bandit_king: { life: [2.05, 2.6, 2.45], blow: [0.93, 1.55, 1.8], missed: [2.5, 2.6, 2.5], marks: [["fan_of_knives", 0.9, 0.9, 0.9], ["call_guards", 0.75, 0.75, 0.75], ["price", 0.5, 0.6, 0.6], ["hostage", 0, 0, 0.45]] },
  // The last one (data/rift). Alone on Normal, and with half of the Giant's moves on Hard; measured
  // 2026-12-31 with six bands three levels over his demons: three fights in four are won on Normal (half at
  // his own level), seven in ten on Hard. The whole of it on Elite is meant to be all but
  // unbeatable: one fight in ten for four raised Legendaries three levels over him, nine in ten at level 99.
  demon_king: { life: [3.6, 3.8, 4.5], blow: [1.55, 2, 2.9], marks: [["calls_hounds", 0.93, 0.93, 0.93], ["whisper", 0.82, 0.82, 0.82], ["brand", 0.7, 0.7, 0.7], ["calls_imps", 0.55, 0.55, 0.55], ["calls_fiend", 0.4, 0.4, 0.4]] },
  demon_giant: { life: [2.5, 2.5, 3.8], blow: [2.9, 2.9, 4.85], marks: [["calls_crawlers", 0, 0.9, 0.93], ["arm_sweep", 0, 0.75, 0.84], ["crushing_fist", 0, 0.55, 0.74], ["calls_souls", 0, 0.35, 0.62], ["the_deal", 0, 0, 0.5], ["calls_spitters", 0, 0, 0.4], ["calls_brute", 0, 0, 0.3]] },
  // The rares.
  slime: { life: [1.85, 0.97, 0.9], blow: [1.28, 1, 1.38], missed: [1.75, 1.25, 1.15], marks: 3 },
  lich: { life: [1.47, 1, 0.95], blow: [0.8, 1.2, 1.35], missed: [2.8, 2, 2.4], marks: 2 },
  apex_beast: { life: [3.05, 2.55, 2.9], blow: [1.57, 1.67, 1.88], missed: [2.45, 1.5, 1.7], marks: 3 },
  wildheart: { life: [1.4, 1.2, 1.25], blow: [1.77, 2.1, 2.17], missed: [1.75, 1.4, 1.8], marks: 3 },
  archmage: { life: [2.25, 2.34, 2.45], blow: [0.84, 1.17, 1.62], missed: [2.6, 1.9, 2], marks: 5 },
  ancient_automaton: { life: [2.5, 2.8, 2.8], blow: [1.56, 1.77, 2.15], missed: [1.75, 1.75, 1.5], marks: 3 },
  eclipse_herald: { life: [2.35, 2.85, 2.95], blow: [0.84, 0.84, 1], missed: [2.5, 2.1, 1.6], marks: 4 },
  penitent: { life: [2.6, 3.1, 3.1], blow: [1.4, 1.88, 2.22], missed: [1.75, 2.3, 2], marks: 5 },
  silencer: { life: [2.25, 2.6, 2.5], blow: [1.48, 1.57, 1.63], missed: [1.7, 2.5, 2.35], marks: 4 },
  demon_prince: { life: [2.3, 3.2, 3.7], blow: [2.3, 3.8, 4.3], marks: 8 },
  // (The boss of the yard, who fights like a rare.)
  kings_hand: { life: [3.6, 5, 5.9], blow: [2.8, 4.2, 4.9], marks: 5 },
};

/** The last of a rare's marks stands here. */
const RARE_LAST = 0.25;
/** So long he stands at a mark, whatever else he does there, without a chance to make the move. */
const STANDS = secToTicks(4);

/** In Endless every one of them can come at any wave, and the wave's own curve is the rest of his strength,
 *  so there they are weighed against each other: about 45 seconds for a boss and 30 for a rare. What is not
 *  here is as above. Measured 2027-01-01 (NOTES 4r). */
export const IN_ENDLESS: Record<string, Partial<Pick<Strength, "life" | "blow" | "missed">>> = {
  // The bosses.
  bloater: { life: [1.83, 3.29, 13.75], blow: [4.11, 2.09, 1.05] },
  abomination: { life: [2.49, 4.2, 6.22], blow: [2.18, 1.04, 1.12] },
  dire_alpha: { life: [1.88, 2.03, 2.54], blow: [2.52, 2.19, 1.14] },
  elder_treant: { life: [1.35, 1.65, 12.99], blow: [3.4, 3.77, 2.59] },
  rune_golem: { life: [1.63, 1.28, 9.4], blow: [5.52, 3.52, 1] },
  forge_golem: { life: [2.24, 2.59, 5.47], blow: [2.57, 1.38, 0.8] },
  eclipse_warden: { life: [3.41, 4.61, 16.54], blow: [0.91, 0.75, 0.45] },
  fallen_seraph: { life: [2.75, 2.55, 8.62], blow: [3.73, 3.35, 2.54] },
  bandit_king: { life: [1.94, 1.71, 6.85], blow: [2.38, 2, 2.02] },
  // The rares.
  slime: { life: [1.53, 1.34, 3.76], blow: [5.83, 1.99, 2.6] },
  lich: { life: [1.29, 1.38, 4.21], blow: [5.04, 2.11, 1.45] },
  apex_beast: { life: [1.45, 1.61, 2.68], blow: [4.61, 3.19, 1.94] },
  wildheart: { life: [0.54, 0.82, 6.96], blow: [9.86, 4.8, 1.89] },
  archmage: { life: [0.84, 0.7, 1.84], blow: [3.27, 2.17, 1.85] },
  ancient_automaton: { life: [1.15, 1.16, 2.58], blow: [4.59, 2.5, 1.97] },
  eclipse_herald: { life: [1.68, 1.85, 2.76], blow: [2.59, 1.35, 0.88] },
  penitent: { life: [0.92, 0.96, 3.26], blow: [5.53, 3.11, 2.66] },
  silencer: { life: [0.65, 0.63, 1.15], blow: [2.96, 1.79, 1.77] },
  // The rift's, who are met there from Elite on only.
  demon_king: { life: [13, 13, 13], blow: [0.48, 0.48, 0.48] },
  demon_prince: { life: [2.65, 2.65, 2.65], blow: [2.54, 2.54, 2.54] },
  kings_hand: { life: [17.27, 17.27, 17.27], blow: [0.94, 0.94, 0.94] },
};

/** Before anything else is done to him: a rare remembers how hard it struck as it came. */
export function strengthen(unit: Unit, mode: Mode): void {
  const own = STRENGTH[unit.defId];
  if (!own) return;
  const row = unit.horde ? { ...own, ...IN_ENDLESS[unit.defId] } : own;
  const i = COLUMN[mode];
  unit.tough = row.life[i];
  unit.maxHp = unit.hp = Math.round(unit.maxHp * row.life[i]);
  unit.fierce = row.blow[i];
  unit.damage = Math.max(1, Math.round(unit.damage * unit.fierce));
  unit.missed = row.missed?.[i];
  const { marks } = row;
  unit.marks =
    typeof marks === "number"
      ? Array.from({ length: marks }, (_, k) => ({ at: 1 - ((1 - RARE_LAST) * (k + 1)) / marks }))
      : marks.filter((m) => m[1 + i]).map((m) => ({ at: m[1 + i] as number, move: m[0] }));
}

/** One blow of a boss or a rare takes no more of anybody's life than this. */
const MOST_AT_ONCE = 0.8;
/** What is left of a blow for him who takes it: nobody falls from full life to one of them. */
export const atMost = (target: Unit, source: Unit, dmg: number): number =>
  source.missed === undefined || source.team === target.team ? dmg : Math.min(dmg, Math.floor(target.maxHp * MOST_AT_ONCE));

/** What his life is measured by when a part of it is meant. */
export const whole = (unit: Unit): number => unit.maxHp / (unit.tough ?? 1);

/** On Normal a boss's Hard move joins in once he is down to half. */
export const hardMove = (unit: Unit): boolean => !!unit.bossTier && (unit.bossTier !== "normal" || unit.hp <= unit.maxHp / 2);

const lifeAt = (unit: Unit, m: BossMark): number => Math.max(1, Math.floor(unit.maxHp * m.at));
/** Down to where he can be hurt. */
export const holdsAt = (unit: Unit): number => (unit.marks?.length ? lifeAt(unit, unit.marks[0]) : 0);
/** Does he stand at a mark this moment? */
export const atMark = (unit: Unit): boolean => !!unit.marks?.length && unit.hp <= lifeAt(unit, unit.marks[0]);
/** …and is this the move it asks for? Then he need not wait for its time. */
export const owes = (unit: Unit, move: Move): boolean => atMark(unit) && unit.marks![0].move === move;

/** He has made that move: its mark goes. (A rare's: the next one.) */
export function shown(unit: Unit, move: Move): void {
  if (!unit.marks?.length) return;
  if (unit.rare) {
    if (unit.rare.shown?.includes(move)) return;
    (unit.rare.shown ??= []).push(move);
    unit.marks.shift();
    return;
  }
  const i = unit.marks.findIndex((m) => m.move === move);
  if (i >= 0) unit.marks.splice(i, 1);
}

/** Those he makes when his turn to cast comes: at the mark it has come. */
const CASTS: ReadonlySet<Move | undefined> = new Set<Move>([
  "belly_flop", "feast", "spew", "hook_and_drag", "in_his_jaws", "root_cage", "rune_slam", "furnace_breath", "three_arrows", "judgement", "fan_of_knives", "call_guards",
  "whisper", "brand", "calls_hounds", "calls_imps", "calls_fiend",
  "arm_sweep", "crushing_fist", "the_deal", "calls_crawlers", "calls_souls", "calls_brute", "calls_spitters",
]);
/** One tick of standing at a mark. */
export function stepMarks(unit: Unit): void {
  if (!atMark(unit)) return;
  const m = unit.marks![0];
  const now = unit.bossMove?.id;
  // He is at it.
  if (now && (unit.rare ? !unit.rare.shown?.includes(now) : now === m.move)) return;
  if (!now && CASTS.has(m.move)) unit.abilityCooldown = 0;
  m.waited = (m.waited ?? 0) + 1;
  if (m.waited > STANDS) unit.marks!.shift();
}
