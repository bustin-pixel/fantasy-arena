// ============================================================================
// The Burning Rift - the tear in the mountains over the Fallen Cathedral, where the last boss of the
// game waits (docs/road-to-legendary-plan.md). Not one of DUNGEONS: those are the chain that Endless,
// the quests, the keys and the Compendium's books go by, and it is none of theirs. It has one
// difficulty, no key, and one way through it: four rooms, and then the King's.
// `getDungeon` finds it; when its mountain opens is state/persistence riftOpen.
// ============================================================================
import { RNG } from "@/utils/rng";
import { LEVEL_CAP } from "@/meta/leveling";
import type { DepthsTier } from "./depths";
import type { Dungeon } from "./dungeons";
import type { OmenArrow } from "./encounters";

/** The piece of his son's crown the band carries into the throne room: so much of the King's life is gone
 *  before he has got up. */
export const CROWN_TAKES = 0.25;
/** He never stays dead: each time he comes back two levels higher than the last, as high as anybody can get. */
export const kingRise = (timesBeaten: number): number => Math.min(LEVEL_CAP - (RIFT.levels.elite + 1), 2 * timesBeaten);
/** All he has to say about it. */
export const KING_ON_HIS_SON = "My son's crown? He broke everything I gave him.";

/** The room that is his son's, and how often he is at home. */
const PRINCES_HALL = 4;
const PRINCE_AT_HOME = 0.15;

const room = (floor: number, monsters: DepthsTier["monsters"]): DepthsTier => ({ floors: [floor, floor], monsters, boss: "demon_king" });

export const RIFT: Dungeon = {
  id: "rift",
  name: "The Burning Rift",
  theme: "rift",
  only: "elite",
  floors: 5,
  tiers: [
    room(1, { hellhound: 4, winged_fiend: 11 }), // The Burning Pass
    room(2, { lost_soul: 3, rift_imp: 3, winged_fiend: 10 }), // The Nine Cells
    room(3, { hellhound: 3, lava_spitter: 5 }), // The Fallen Heroes
    room(4, { rift_imp: 3, winged_fiend: 9, pit_brute: 10 }), // The Prince's hall
    // (Nobody costs little enough to come before the King.)
    room(5, { hellhound: 3 }),
  ],
  // Always the same way down: four rooms and the throne.
  bossMinFloor: 5,
  bossMaxFloor: 5,
  bossFloorInterval: 5,
  bossFloorFodderShare: 0,
  // Measured 2026-12-29 with eleven bands of level 88, five fights each, no taps: every room is won, with
  // 77 to 86 % of the band's life left, like the last rooms of the cathedral.
  budgetBase: 44,
  budgetPerFloor: 3,
  hpPerFloor: 0,
  dmgPerFloor: 0,
  // Whoever gets here has won on Elite nine times: level 84 and over.
  levels: { normal: 85, hard: 85, elite: 85 },
  might: { normal: 1, hard: 1, elite: 1 },
  // (He is met on the way down, alone, and never in the King's own room; and he unlocks nobody.)
  quest: { floor: PRINCES_HALL, spawnId: "demon_prince", chance: 0, requires: [], unlocks: [], price: 0, hint: "" },
  quarryAlone: true,
  won: { title: "His Reign Ends", say: "The Fallen King is dead, and nobody is left on his throne." },
  entryHint: "The seals are broken. Somebody is sitting down there, and has been waiting for you.",
  bossGrips: true,
  // Two of him, one after the other, and twenty seconds between them.
  clockSec: 480,
};

const SALT = 0x7e11_f1fe;
/** The one way on from a room of the rift: deeper. The Fallen Prince may be at home in the next. */
export function riftWay(seed: number, nextFloor: number): OmenArrow {
  const home = nextFloor === PRINCES_HALL && new RNG((seed ^ SALT) >>> 0).next() < PRINCE_AT_HOME;
  return { kind: home ? "rare_spawn" : "normal", omen: "safe" };
}
