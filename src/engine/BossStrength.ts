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
// level. They were tuned by win tests (docs/level-99-plan.md): a boss lives about 90
// seconds, a rare about 60. Only the WaveController calls `strengthen`: a boss in Endless
// has none of it.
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
  // (A new player's first dungeon: on Normal those two hit no harder than their row says.)
  bloater: { life: [3.1, 2.08, 2.15], blow: [1, 0.71, 0.71], marks: [["belly_flop", 0.85, 0.85, 0.85], ["feast", 0.5, 0.5, 0.5]] },
  abomination: { life: [3.4, 2.61, 2.2], blow: [0.58, 0.87, 0.98], marks: [["spew", 0.85, 0.85, 0.85], ["hook_and_drag", 0.65, 0.65, 0.65]] },
  dire_alpha: { life: [3.2, 2.62, 2.71], blow: [0.46, 0.58, 0.62], marks: [["in_his_jaws", 0.85, 0.85, 0.85], ["into_the_dark", 0.5, 0.5, 0.5], ["too_fast", 0, 0, 0.33]] },
  elder_treant: { life: [1.1, 1.47, 1.77], blow: [0.72, 1.26, 1.46], marks: [["root_cage", 0.85, 0.85, 0.85], ["saplings", 0.5, 0.6, 0.6], ["forest", 0, 0, 0.33]] },
  rune_golem: { life: [2.1, 1.45, 1.31], blow: [1.4, 1.6, 0.98], marks: [["rune_slam", 0.87, 0.87, 0.87], ["plate_breaks", 0.75, 0.75, 0.75], ["plate_breaks", 0.5, 0.5, 0.5], ["plate_breaks", 0.25, 0.25, 0.25]] },
  forge_golem: { life: [3.3, 3.2, 3.08], blow: [0.82, 0.81, 0.7], marks: [["furnace_breath", 0.85, 0.85, 0.85], ["molten_floor", 0.5, 0.7, 0.7], ["meltdown", 0, 0, 0.5]] },
  eclipse_warden: { life: [3.7, 3.56, 3.23], blow: [0.26, 0.35, 0.43], marks: [["three_arrows", 0.85, 0.85, 0.85], ["eclipse", 0.5, 0.7, 0.7], ["two_wardens", 0, 0, 0.5]] },
  fallen_seraph: { life: [3.71, 3.24, 2.58], blow: [0.86, 1.17, 1.3], marks: [["judgement", 0.9, 0.9, 0.9], ["prayer", 0.75, 0.8, 0.8], ["choir", 0.5, 0.7, 0.7], ["last_flight", 0, 0, 0.5], ["choir", 0, 0.3, 0.3]] },
  bandit_king: { life: [2.63, 2.5, 2.64], blow: [0.57, 0.95, 1.15], marks: [["fan_of_knives", 0.9, 0.9, 0.9], ["call_guards", 0.75, 0.75, 0.75], ["price", 0.5, 0.6, 0.6], ["hostage", 0, 0, 0.45]] },
  // The last one (data/rift). Alone on Normal, and with half of the Giant's moves on Hard; measured
  // 2026-12-31 with six bands three levels over his demons: three fights in four are won on Normal (half at
  // his own level), seven in ten on Hard. The whole of it on Elite is meant to be all but
  // unbeatable: one fight in ten for four raised Legendaries three levels over him, nine in ten at level 99.
  demon_king: { life: [3.6, 3.8, 4.5], blow: [1.55, 2, 2.9], marks: [["calls_hounds", 0.93, 0.93, 0.93], ["whisper", 0.82, 0.82, 0.82], ["brand", 0.7, 0.7, 0.7], ["calls_imps", 0.55, 0.55, 0.55], ["calls_fiend", 0.4, 0.4, 0.4]] },
  demon_giant: { life: [2.5, 2.5, 3.8], blow: [2.9, 2.9, 4.85], marks: [["calls_crawlers", 0, 0.9, 0.93], ["arm_sweep", 0, 0.75, 0.84], ["crushing_fist", 0, 0.55, 0.74], ["calls_souls", 0, 0.35, 0.62], ["the_deal", 0, 0, 0.5], ["calls_spitters", 0, 0, 0.4], ["calls_brute", 0, 0, 0.3]] },
  // The rares.
  slime: { life: [2.7, 1.21, 0.85], blow: [1, 0.92, 1.18], marks: 3 },
  lich: { life: [2.1, 1.31, 1.11], blow: [0.74, 0.77, 0.84], marks: 2 },
  apex_beast: { life: [3.4, 2.41, 2.58], blow: [1.28, 1.27, 1.47], marks: 3 },
  wildheart: { life: [1.9, 1.32, 0.93], blow: [1.56, 1.73, 1.89], marks: 3 },
  archmage: { life: [2.6, 2.46, 2.54], blow: [0.66, 0.98, 1.19], marks: 5 },
  ancient_automaton: { life: [2.8, 2.94, 2.72], blow: [1.15, 1.31, 1.56], marks: 3 },
  eclipse_herald: { life: [2.9, 2.81, 2.52], blow: [0.74, 0.67, 0.82], marks: 4 },
  penitent: { life: [3.42, 3.29, 3.73], blow: [0.58, 1.26, 1.58], marks: 5 },
  silencer: { life: [2.46, 2.47, 2.51], blow: [0.92, 1.15, 1.31], marks: 4 },
  demon_prince: { life: [2.3, 3.2, 3.7], blow: [2.3, 3.8, 4.3], marks: 8 },
  // (The boss of the yard, who fights like a rare.)
  kings_hand: { life: [3.6, 5, 5.9], blow: [2.8, 4.2, 4.9], marks: 5 },
};

/** The last of a rare's marks stands here. */
const RARE_LAST = 0.25;
/** So long he stands at a mark, whatever else he does there, without a chance to make the move. */
const STANDS = secToTicks(4);

/** Before anything else is done to him: a rare remembers how hard it struck as it came. */
export function strengthen(unit: Unit, mode: Mode): void {
  const row = STRENGTH[unit.defId];
  if (!row) return;
  const i = COLUMN[mode];
  unit.tough = row.life[i];
  unit.maxHp = unit.hp = Math.round(unit.maxHp * row.life[i]);
  unit.fierce = row.blow[i];
  unit.damage = Math.max(1, Math.round(unit.damage * unit.fierce));
  const { marks } = row;
  unit.marks =
    typeof marks === "number"
      ? Array.from({ length: marks }, (_, k) => ({ at: 1 - ((1 - RARE_LAST) * (k + 1)) / marks }))
      : marks.filter((m) => m[1 + i]).map((m) => ({ at: m[1 + i] as number, move: m[0] }));
}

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
