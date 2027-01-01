// ============================================================================
// The yard before the keep, at night: where the stranger who has the ninth seal is
// fought, if the player would rather not pay him (docs/road-to-legendary-plan.md). One
// room and one fight: a level over the last dungeons of its difficulty, and on Elite as hard as
// a +1 key. Like the rift it is none of DUNGEONS: no map
// shows it, no quest and no key goes by it; the way in is the man beside the gate
// (meta/seals strangerDeals). `getDungeon` finds it.
// ============================================================================
import type { Dungeon } from "./dungeons";
import { KEY_LEVEL } from "./keys";

const WON = { title: "Victory", say: "The ninth seal is yours. Behind the Fallen Cathedral, something opens." };

export const YARD: Dungeon = {
  id: "yard",
  name: "The Keep's Yard",
  theme: "yard",
  floors: 1,
  // (Nobody comes with him: the imps are what gets out of the ninth seal, and his kit calls them.)
  tiers: [{ floors: [1, 1], monsters: { rift_imp: 3 }, boss: "kings_hand" }],
  bossMinFloor: 1,
  bossMaxFloor: 1,
  bossFloorInterval: 1,
  bossFloorFodderShare: 0,
  budgetBase: 0,
  budgetPerFloor: 0,
  hpPerFloor: 0,
  dmgPerFloor: 0,
  levels: { normal: 35, hard: 60, elite: KEY_LEVEL },
  might: { normal: 1, hard: 1, elite: 1 },
  won: { normal: WON, hard: WON, elite: WON },
  entryHint: "He is leaning beside your own gate, and he has what you need.",
  bossGrips: true,
};
