// ============================================================================
// Keystones - what comes after Elite, and has no end.
//
// Whoever has cleared a dungeon on Elite holds its key: +1, +2, +3 ... A key is a number
// on top of Elite and not a fourth difficulty: a run at a key has Elite's boss, with all
// of his moves, and Elite's `might`. What a key brings:
//
//   higher monsters   +1 is level 85, every further + two levels: +8 is 99, and on it goes
//                     (a warband ends at 99, its gear and its stars do not)
//   more of them      every + brings 5 % more to every room, up to twice as many at +20;
//                     never more than nine at a time, for phones' sake
//   twists            one from +2, a second from +5, told on the dungeon's card
//
// A run that ends in the boss's death turns the key up one, two if nobody of the warband
// fell on the way. One that does not turns it down one, never under +1.
//
// A NEW DUNGEON needs nothing here: it has a key as soon as its Elite is cleared, and that
// key starts at half the highest one held. If its boss can take hold of somebody (his kit
// has a `tornFree`), give it `bossGrips` (data/dungeons), or Iron Grip never comes up.
//
// All picked by the user, 2026-12-27 (docs/level-99-plan.md). Pure; no dice.
// ============================================================================

/** The monsters' level at +1, and what every further + adds. */
export const KEY_LEVEL = 85;
export const KEY_STEP = 2;
export const keyLevel = (key: number): number => KEY_LEVEL + KEY_STEP * (key - 1);

const MORE_PER_KEY = 0.05;
const MORE_AT_MOST = 2;
/** So many times the monsters a room has without a key (0: none). */
export const keyCrowd = (key: number): number => Math.min(MORE_AT_MOST, 1 + MORE_PER_KEY * key);
/** How many more of them may be up at once. */
export const keyRoom = (key: number): number => (key >= 10 ? 2 : key >= 5 ? 1 : 0);

export type TwistId = "raging" | "bodyguards" | "iron_grip" | "burning_ground";
/** (Each has to fit on one line of the dungeon's card.) */
export const TWISTS: Record<TwistId, { name: string; says: string }> = {
  raging: { name: "Raging", says: "faster below a third of his life" },
  bodyguards: { name: "Bodyguards", says: "two big ones shield the boss" },
  iron_grip: { name: "Iron Grip", says: "12 taps to get free, more pain" },
  burning_ground: { name: "Burning Ground", says: "the dead leave fire" },
};
/** How much faster a raging boss is. */
export const RAGE = 1.5;
const ORDER: readonly TwistId[] = ["raging", "burning_ground", "bodyguards", "iron_grip"];
export const FIRST_TWIST = 2;
export const SECOND_TWIST = 5;

/** The twists of a dungeon at a key: always the same ones, so whoever fails at +6 knows what
 *  to bring to the next +6. Each + brings another; the id sees to it that not every dungeon
 *  has the same ones at the same key. */
export function twistsOf(dungeon: { id: string; bossGrips?: true }, key: number): TwistId[] {
  if (key < FIRST_TWIST) return [];
  const all = ORDER.filter((t) => t !== "iron_grip" || dungeon.bossGrips);
  const n = all.length;
  const i = (key + [...dungeon.id].reduce((s, c) => (s * 27 + c.charCodeAt(0)) % 97, 0)) % n;
  if (key < SECOND_TWIST) return [all[i]];
  // Not always the same two together.
  return [all[i], all[(i + 1 + (Math.floor(key / n) % (n - 1))) % n]];
}

export const keyAfterWin = (key: number, anyFell: boolean): number => key + (anyFell ? 1 : 2);
export const keyAfterLoss = (key: number): number => Math.max(1, key - 1);
/** The key of a dungeon that has never been tried at one. */
export const firstKey = (held: readonly number[]): number => Math.max(1, Math.floor(Math.max(0, ...held) / 2));
