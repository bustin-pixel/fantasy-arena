// ============================================================================
// ENDLESS MODE — survival config
// Declarative tuning for the endless survival mode: how waves escalate, when the
// milestone bosses arrive, and which dungeon each 5-wave cycle themes itself on.
// Pure data + pure curve helpers (no engine / React / DOM). The EndlessController
// reads these to build each wave; nothing here runs inside the tick loop.
//
// A run is an unbounded sequence of waves grouped into 5-wave CYCLES:
//   slot 1,2 — fodder    slot 3 — rare miniboss    slot 4 — fodder    slot 5 — boss
// Each cycle borrows one dungeon's fodder pool + boss (rotation shuffled per run
// seed), so the horde's flavor rotates as you descend. After the rare and
// after the boss the run pauses for a warband boon pick (see data/boons.ts).
// ============================================================================

import { DUNGEON_IDS, getDungeon, tierForFloorIn, type Dungeon } from "./dungeons";
import { RIFT } from "./rift";
import { TIER_IDS, TIER_LABEL, type TierId } from "./tiers";

export const ENDLESS_CYCLE_LEN = 5;

/** The capstone wave. Clearing it COMPLETES the run — the only victory endless
 *  can produce — and pays the Legendary Reliquary. The player may then bank it
 *  or press on: nothing stops the waves continuing past here and the curve keeps
 *  climbing, so "endless" stays honest for anyone who wants it.
 *
 *  Won by good boon picks, and hardly ever without (the user, 2027-01-01; the measured
 *  shares are in NOTES 4r). */
export const ENDLESS_FINAL_WAVE = 100;

/** The whole warband is fielded at once (like Depths). */
export const ENDLESS_PLAYER_ACTIVE = 4;

/** Concurrent enemy cap at the start of a run — deliberately BELOW the Depths' 12.
 *  Endless gives the player no reserves (dead is dead), so the early swarm must
 *  stay a fair 4-vs-N fight rather than a 4-vs-12 grind. The wave budget below is
 *  the length dial; this is the PRESSURE dial. */
export const ENDLESS_ENEMY_ACTIVE = 12;

/** …and what it grows to, deep in a run. THE OTHER HALF OF THE DIFFICULTY, and
 *  the reason the stat curve gets to stay gentle.
 *
 *  A 4-unit warband fighting 8 at once is outnumbered 2:1; at 15 it is nearly
 *  4:1, and being outnumbered is worth vastly more than the same pressure
 *  delivered as bigger numbers on fewer bodies — combat here is Lanchester-ish, so
 *  concentration beats magnitude. The sweep is blunt about it: a maxed warband
 *  shrugged off a stat curve four ORDERS of magnitude steeper than this one and
 *  ran to the harness cap, because 8 attackers simply cannot land enough hits per
 *  second no matter how hard each one hits.
 *
 *  This is the honest way to make deep waves lethal while keeping every number on
 *  screen readable: send more of them, not bigger ones. Raising this is also far
 *  cheaper for the player to READ than another zero on an HP bar. */
export const ENDLESS_ENEMY_ACTIVE_DEEP = 20;

/** Waves over which the concurrent cap ramps from ENDLESS_ENEMY_ACTIVE to
 *  ENDLESS_ENEMY_ACTIVE_DEEP. Starts after the warm-up so the opening waves are
 *  untouched, and finishes about where the stat curve reaches its own peak. */
export const ENDLESS_SWARM_START = 12;
export const ENDLESS_SWARM_FULL = 55;

/** Concurrent enemies allowed at `wave`. Whole bodies, so it steps rather than
 *  slides — the player sees the horde thicken every few waves. */
export function endlessEnemyActive(wave: number): number {
  if (wave <= ENDLESS_SWARM_START) return ENDLESS_ENEMY_ACTIVE;
  if (wave >= ENDLESS_SWARM_FULL) return ENDLESS_ENEMY_ACTIVE_DEEP;
  const t = (wave - ENDLESS_SWARM_START) / (ENDLESS_SWARM_FULL - ENDLESS_SWARM_START);
  return Math.round(
    ENDLESS_ENEMY_ACTIVE + (ENDLESS_ENEMY_ACTIVE_DEEP - ENDLESS_ENEMY_ACTIVE) * t
  );
}

/** Per-wave stalemate backstop (seconds). The clock resets to this at each wave
 *  start; running it out ends the run. NOTE this is a STALL timer, not a DPS
 *  check — the EndlessController refreshes it whenever the warband makes progress
 *  (see ENDLESS_STALL_TIME_SEC), so a slow-but-winning wave is never punished. */
export const ENDLESS_WAVE_TIME_SEC = 120;

/** How long the warband may make NO progress at all before the run is called.
 *  "Progress" is defined in EndlessController.trackProgress: an enemy died, the
 *  spawn queue drained, or the live enemy HP pool hit a new low for this wave.
 *
 *  WHY A STALL TIMER: the flat 120s clock was killing runs that were still
 *  winning. In the 2026-07-28 baseline 13-25% of all runs — and after the curve
 *  retune 63-100% of STRONG runs — ended in `timeout` rather than a wipe, while
 *  mean wave duration was only 13-21s. Deep waves aren't slow; a defensive build
 *  simply can't burst a lone boss inside a fixed two minutes, and dying to a
 *  hidden timer while visibly winning reads as an arbitrary wall.
 *
 *  Deliberately NOT "scale the time limit with the wave": that re-creates the
 *  problem in a second currency, and any mismatch between the two curves silently
 *  re-caps the tail. A stall timer is curve-independent — it never punishes a
 *  wave that is progressing, at any wave number, forever. */
export const ENDLESS_STALL_TIME_SEC = 45;

/** Absolute per-wave ceiling. The stall timer alone would let an unkillable-but-
 *  chippable stalemate (a boss regenerating exactly as fast as you damage it,
 *  making a "new low" every few seconds) run forever. Nothing legitimate takes
 *  eight minutes on one wave. */
export const ENDLESS_WAVE_HARD_CAP_SEC = 480;

/** Fraction of MISSING hp healed at each intermission. */
export const ENDLESS_INTERMISSION_HEAL = 0.3;

/** Berserker's Rhythm: attack-speed bonus gained per second in a wave, and the
 *  cap. Resets to 0 at each wave start. */
export const ENDLESS_RHYTHM_PER_SEC = 0.04;
export const ENDLESS_RHYTHM_MAX = 0.6;

/** Momentum: damage gained per wave cleared without a warband death, and the most of it. */
export const ENDLESS_MOMENTUM_PER_WAVE = 0.05;
export const ENDLESS_MOMENTUM_MAX = 1.5;

/** Boon rerolls a run starts with, and how often it earns another. Per-run, no
 *  regeneration — a resource to spend, not a slot machine. */
export const ENDLESS_REROLLS_START = 2;
export const ENDLESS_REROLL_EVERY_WAVES = 10;

/** Skipping a boon heals this extra fraction of missing HP instead. Makes "none
 *  of these help me" a real choice — survival now, power later — and gives the
 *  permanent-attrition problem a second answer besides Second Chance. Shares the
 *  0.9 clamp with the intermission heal. */
export const ENDLESS_SKIP_HEAL_PCT = 0.25;

/** The rares (wave 3 of each cycle): every dungeon's own. */
export const ENDLESS_RARE_POOL: readonly string[] = DUNGEON_IDS.flatMap((id) => getDungeon(id).quest?.spawnId ?? []);

/** A boon is the reward for a rare and for a boss: after waves 3 and 5 of every cycle the fight stops
 *  and the player picks. The other waves follow one on the other. (The user, 2027-01-01: "maybe we can
 *  make it so you can only ever pick a book every 3 waves or something"; after every wave, as it was,
 *  every run ended with every boon there is, and no pick mattered.) */
export const endlessPauses = (wave: number): boolean => endlessWaveKind(wave) !== "fodder";

export type EndlessWaveKind = "fodder" | "rare" | "boss";

/** 1-based cycle number for a wave (waves 1–5 = cycle 1, 6–10 = cycle 2, …). */
export function endlessCycle(wave: number): number {
  return Math.floor((wave - 1) / ENDLESS_CYCLE_LEN) + 1;
}

/** Position within the current 5-wave cycle (1..5). */
export function endlessWaveInCycle(wave: number): number {
  return ((wave - 1) % ENDLESS_CYCLE_LEN) + 1;
}

/** Rare miniboss at cycle-slot 3, dungeon boss at slot 5, else fodder. */
export function endlessWaveKind(wave: number): EndlessWaveKind {
  const w = endlessWaveInCycle(wave);
  if (w === 5) return "boss";
  if (w === 3) return "rare";
  return "fodder";
}

// -- The difficulties on the way down ----------------------------------------
// Endless is one climb through the whole game (the user, 2027-01-01: "rebalance endless based
// on our new warband skews and boss mechanics with normal elite hard etc even +keys"):
//
//   waves  1-20  Normal     bosses and rares make the moves they make on Normal
//   waves 21-40  Hard       …the ones of Hard
//   waves 41-60  Elite      …all of them
//   waves 61-    the keys   Elite's moves and a key's twists (data/keys): +1 at 61, one more
//                           every cycle, +8 in the last cycle before the capstone
//
// The same for everybody: nothing here looks at the warband or at what has been beaten, and it
// is the boons that win it (the user, the same day: "one mode that can be won with good boon picks").

/** Waves a difficulty lasts. */
export const ENDLESS_TIER_WAVES = 20;

export interface EndlessStage {
  tier: TierId;
  /** 0: no key. */
  key: number;
}
export function endlessStage(wave: number): EndlessStage {
  const passed = Math.floor((wave - 1) / ENDLESS_TIER_WAVES);
  if (passed < TIER_IDS.length) return { tier: TIER_IDS[passed], key: 0 };
  return { tier: "elite", key: endlessCycle(wave) - (TIER_IDS.length * ENDLESS_TIER_WAVES) / ENDLESS_CYCLE_LEN };
}

/** What the waves from this one on are called, if they are harder than the last: "Hard", "Elite +2". */
export function endlessStep(wave: number): string | null {
  const [now, was] = [endlessStage(wave), endlessStage(Math.max(1, wave - 1))];
  if (now.tier === was.tier && now.key === was.key) return null;
  return now.key ? `${TIER_LABEL[now.tier]} +${now.key}` : TIER_LABEL[now.tier];
}

// -- Down to the Fallen King --------------------------------------------------
// From the end of Elite on every fourth cycle leads through the Burning Rift (data/rift): waves
// 56-60, 76-80 and 96-100. So the capstone is the Fallen King, and what he becomes. And among the
// hordes of the keys there are always some of his demons. (The user, 2027-01-01: "for high end
// waves add the rift demons and bosses as well".)

const RIFT_EVERY = ENDLESS_TIER_WAVES / ENDLESS_CYCLE_LEN;
const RIFT_FIRST = TIER_IDS.length * RIFT_EVERY;
const throughRift = (cycle: number): boolean => cycle >= RIFT_FIRST && cycle % RIFT_EVERY === 0;
/** Its rooms as five waves go through them: the Prince is at home in his hall, the King on his throne. */
const RIFT_FLOORS = [1, 2, 4, 3, RIFT.floors] as const;
/** The room of the rift this wave is fought in; 0 for none. */
export const endlessRiftFloor = (wave: number): number => (throughRift(endlessCycle(wave)) ? RIFT_FLOORS[endlessWaveInCycle(wave) - 1] : 0);

/** The demons among everybody else's hordes: from this wave on, this much of its budget. */
export const ENDLESS_DEMONS_FROM = TIER_IDS.length * ENDLESS_TIER_WAVES + 1;
export const ENDLESS_DEMONS_SHARE = 1 / 3;
export const ENDLESS_DEMONS: Record<string, number> = Object.assign({}, ...RIFT.tiers.map((t) => t.monsters));

// -- The wave curve -----------------------------------------------------------
// READ THIS BEFORE RETUNING. What decides how endless FEELS is not the SIZE of
// the multiplier at wave N, it is its local SLOPE there. Writing
//     L(w) = ln(enemyPower(w)) − ln(playerPower(w))
// a run ends when L crosses the warband's standing advantage, so the extra waves
// a 2× stronger warband buys is
//     Δwaves ≈ ln2 / L′(w_end)
// — governed entirely by the growth RATE at the death point.
//
// THE INVARIANT: player power must stay bounded. Every boon completes at a hard rank cap, the
// two rate boons have `capPct`, Bounty Hunter has BOUNTY_TOTAL_CAP_FRAC, and one legendary plus
// one mythic is the entire deep allowance (see boons.ts). A finished warband stops growing, and
// any positive enemy rate then ends the run on its own. Any new boon (or item, or kit) that grants
// SUSTAINED per-wave growth with no ceiling breaks that and the immortal-run hole re-opens: this
// mode has fallen into it twice. Cap it at the source; do not answer it here. See NOTES 4l.

/** Growth a wave, in logs, on life and on blow alike: until wave `to` by `rate`. One climb for
 *  everybody, measured with the warbands players have from the end of the Normal story on and with
 *  good boon picks (NOTES 4r). HP and damage
 *  move together: their SPLIT sets how runs end, their PRODUCT how deep they go. */
export const ENDLESS_CLIMB: { to: number; rate: number }[] = [
  { to: 20, rate: 0.037 },
  { to: 40, rate: 0.065 },
  { to: Infinity, rate: 0.068 },
];

/** Per-axis log growth rate for the step INTO `wave`. */
export const endlessWaveGrowthRate = (wave: number): number => ENDLESS_CLIMB.find((c) => wave <= c.to)!.rate;

/** Per-wave stat multipliers for spawned enemies, applied at spawn. */
export function endlessWaveStatMultipliers(wave: number): { hp: number; dmg: number } {
  let exponent = 0;
  for (let w = 2; w <= wave; w++) exponent += endlessWaveGrowthRate(w);
  const mult = Math.exp(exponent);
  return { hp: mult, dmg: mult };
}

/** The deep hordes come in greater numbers as well, and a boss is always alone: so that he does not
 *  fall behind them he grows this much faster from here on, a rare likewise. */
const BIG_ONES_FROM = 50, BIG_ONES_RATE = 0.01;
export const endlessBigOneMult = (wave: number): number => Math.exp(Math.max(0, wave - BIG_ONES_FROM) * BIG_ONES_RATE);

// -- How toughness is SPLIT between HP and mitigation -------------------------
// The curve above says how tough a wave-N monster must be. It does NOT say that
// the toughness has to be printed on the HP bar, and printing all of it there is
// what made deep waves unreadable: a maxed warband only dies once the horde is
// ~2000x its base stats, which on the bar alone means a boss with millions of HP.
//
// So most of it becomes DAMAGE MITIGATION instead. Effective toughness is
// identical — `shownHpMult / damageTakenMult` is exactly the curve's multiplier,
// so time-to-kill, pacing and every sweep number are unchanged — but the bar
// reads in the tens of thousands where it used to read in the millions, and the
// floating damage numbers shrink to match. Nothing about the FIGHT changes; only
// the digits do.
//
// WHY THERE IS A FLOOR ON MITIGATION: damage is rounded to whole numbers at the
// funnel. Push reduction far enough and an ordinary hit rounds to ZERO and the
// monster becomes literally unkillable — so mitigation can only ever hide about
// 40x of toughness, and anything past that has to go back onto the bar. That is a
// hard engine constraint, not a tuning preference; lifting it means making damage
// fractional first.
//
// KNOWN SIDE EFFECT: lifesteal and thorns are percentages of damage DEALT, and
// dealt damage is now the mitigated number, so both are worth less against
// heavily-resistant deep monsters than they were. That is a real balance shift
// and the sweep is tuned with it in place.

/** Exponent that splits the curve between the visible bar and hidden mitigation.
 *  1.0 = all HP (the old behaviour), lower = more of it hidden as resistance.
 *  Chosen so mitigation reaches its floor around the wave a strong run ends, which
 *  is exactly where the numbers most needed shrinking. */
export const ENDLESS_HP_SHOWN_POWER = 0.52;

/** Least fraction of incoming damage a scaled monster may take — the rounding
 *  floor described above. 0.025 is a 40x reduction. */
export const ENDLESS_MIN_DAMAGE_TAKEN = 0.012;

/** The curve's toughness for `wave`, split into what the bar shows and what the
 *  monster resists. `shownHpMult / damageTakenMult` always equals the curve's own
 *  multiplier, so this is presentation, not balance. */
export function endlessWaveToughness(wave: number): {
  shownHpMult: number;
  damageTakenMult: number;
} {
  const total = endlessWaveStatMultipliers(wave).hp;
  const damageTakenMult = Math.max(
    ENDLESS_MIN_DAMAGE_TAKEN,
    Math.pow(total, ENDLESS_HP_SHOWN_POWER - 1)
  );
  return { shownHpMult: total * damageTakenMult, damageTakenMult };
}

/** Bounty Hunter's RUN-TOTAL ceiling: the most max HP a single unit may ever gain
 *  from bounties, as a fraction of its max HP at the run's first wave.
 *
 *  The per-wave cap (BOUNTY_WAVE_CAP_FRAC) alone bounds nothing — +25% a wave IS
 *  exponential growth, just a politer exponential, and unbounded player growth is
 *  exactly what forces a curve steep enough to make deep-wave numbers unreadable.
 *  This is the second half of that cap and the reason the boon can stay generous
 *  early. See the curve preamble above. */
export const BOUNTY_TOTAL_CAP_FRAC = 1.0;

/** Fodder budget for a wave (the length dial; the concurrent cap paces it). Much
 *  smaller than a Depths FLOOR budget — a wave is a bite-sized skirmish the 4
 *  reserve-less units clear, heal from, then face a slightly bigger one. Rare and
 *  boss waves ignore this; their single unit spawns alone. */
export function endlessWaveBudget(wave: number): number {
  return Math.min(ENDLESS_BUDGET_MAX, 9 + 3 * wave);
}

/** The most a single fodder wave may ever be worth. Was 40, which saturated at
 *  wave 18 — every fodder wave from there to infinity had an IDENTICAL body
 *  count, and the only thing that ever changed again was the stat multiplier.
 *  That is also why raising the concurrent cap alone did nothing: with 40 points
 *  of monsters in the queue there were never 15 bodies to have on the field.
 *
 *  Now it keeps climbing to wave ~68. Together with endlessEnemyActive this makes
 *  a deep wave genuinely a HORDE rather than the same eight monsters wearing
 *  bigger numbers, and it is what lets the stat curve stay readable. */
export const ENDLESS_BUDGET_MAX = 180;

// -- In groups ----------------------------------------------------------------
// One by one, every half second, the warband cut them down as they came: of the eight to fourteen
// there is room for, three to six were ever there. (The user, 2027-01-01: "the amount of monsters
// coming per wave isn't enough".) So they come as a group, one close behind the other, and the next
// group as soon as there is room for all of it; there are half as many again, and each is weaker.

/** How many come together in this wave. */
export const endlessGroup = (wave: number): number => Math.round(endlessEnemyActive(wave) / 2);
/** Seconds from one of a group to the next. */
export const ENDLESS_GROUP_GAP_SEC = 0.1;
/** What one of a horde has of the life and the blow its wave is worth: measured so that runs end where
 *  they did when they came one by one (NOTES 4r). Not for bosses and rares, they come alone. */
export const ENDLESS_EACH = { hp: 0.75, dmg: 0.9 };

/** The dungeon a cycle draws its fodder pool + boss from. `rotation` is the
 *  per-run-shuffled DUNGEON_IDS; cycle c uses rotation[(c-1) % len]. */
export function dungeonForCycle(rotation: readonly string[], cycle: number): Dungeon {
  if (throughRift(cycle)) return RIFT;
  return getDungeon(rotation[(cycle - 1) % rotation.length]);
}

/** Who comes in a fodder wave, and what each costs. */
export const endlessFodder = (dungeon: Dungeon, wave: number): Record<string, number> => tierForFloorIn(dungeon, Math.max(1, endlessRiftFloor(wave))).monsters;

/** A cycle's rare: the dungeon's own; in the rift the Prince, and every other time the King's Hand.
 *  Null means "draw from ENDLESS_RARE_POOL instead" (a dungeon without one). */
export const themedRareFor = (dungeon: Dungeon, cycle = 1): string | null =>
  dungeon.id === RIFT.id && (cycle / RIFT_EVERY) % 2 === 0 ? "kings_hand" : dungeon.quest?.spawnId ?? null;

/** The full rotation is just every dungeon; the controller shuffles it per run. */
export const ENDLESS_ROTATION_BASE: readonly string[] = DUNGEON_IDS;
