// ============================================================================
// RoomGuests — whoever was hiding in a treasure room (data/roomSecrets) comes out:
// the mimic, or the treasure goblin. The room has no waves; MatchController runs the
// simulation from the tap until one side is done, and goes back to being a quiet room.
// ============================================================================

import type { ChestTier } from "@/meta/economy";
import type { TierId } from "@/data/tiers";
import { suitOf, type RoomSecret } from "@/data/roomSecrets";
import type { Unit, Vec2 } from "@/types";
import { floorStatMultipliersIn, monsterLevelFor, type Dungeon } from "@/data/dungeons";
import { createUnit } from "@/entities/createUnit";
import { pops } from "./kits/treasureGoblin";
import { wakes } from "./kits/rares/mimic";
import { makeRare } from "./kits/rares/moves";
import type { SimState } from "./CombatSystem";

/** What became of it: the mimic is dead, the goblin was brought down, or he got away. */
export type GuestFate = "slain" | "caught" | "fled";

/** A unit's middle over its feet, and so over the foot of the chest it was. */
const FEET = 26;

export interface Where {
  dungeon: Dungeon;
  floor: number;
  tier: TierId;
  /** The chest it was, or sat in, and what that one is made of. */
  chest: Vec2;
  made: ChestTier;
}

/** The mimic's strength against its row in data/units, by difficulty (win tests,
 *  2026-12-27: about one ordinary floor's fight in a single body). */
const MIMIC_LIFE: Record<TierId, number> = { normal: 1, hard: 1.1, elite: 1.12 };
const MIMIC_BLOW: Record<TierId, number> = { normal: 1, hard: 1.17, elite: 1.22 };

/** What the goblin can take: so many seconds of this warband's own blows. On his way
 *  through the room a band gets in 6 to 13 of them, by who is in it (measured 2026-12-27).
 *  With the luck spread this wide about six in ten are caught, and no kind of band is
 *  hopeless at it (the worst, one fighter in front of three behind, still has one in four). */
const GOBLIN_HOLDS = [3, 14.5] as const;

export function letOut(state: SimState, secret: RoomSecret, where: Where): Unit {
  const { dungeon, floor, tier, chest, made } = where;
  const at = { x: chest.x, y: chest.y - FEET };
  const mimic = secret.kind === "mimic";
  const unit = createUnit(mimic ? "mimic" : "treasure_goblin", "enemy", at, monsterLevelFor(dungeon, "rare", tier));
  const deep = floorStatMultipliersIn(dungeon, floor);
  if (mimic) {
    unit.maxHp = unit.hp = Math.round(unit.maxHp * deep.hp * MIMIC_LIFE[tier]);
    unit.damage = Math.round(unit.damage * deep.dmg * MIMIC_BLOW[tier]);
    unit.rare = makeRare(tier, unit.damage, unit.moveSpeed);
    unit.rare.suit = suitOf(made);
    unit.bossMove = wakes(unit);
  } else {
    unit.maxHp = unit.hp = goblinLife(state);
    unit.rare = makeRare(tier, 0, unit.moveSpeed);
    unit.bossMove = pops(unit, secret.way ?? "e");
  }
  // It has been seen (and heard) coming.
  unit.entered = true;
  state.units.push(unit);
  return unit;
}

/** What he can take is measured by who is after him, so that no kind of warband is
 *  hopeless at it: their own blows, for so long as they can get at him on his way. */
function goblinLife(state: SimState): number {
  const mods = state.teamMods.player;
  let life = 0;
  for (const u of state.units) {
    if (u.team !== "player" || u.state === "dead") continue;
    const each = (u.damage * mods.dmgMult) / Math.max(0.2, u.attackSpeed * mods.atkDelayMult * (u.itemMods?.atkDelayMult ?? 1));
    life += each * (u.range > 80 ? 1.3 : 0.45);
  }
  const [lo, hi] = GOBLIN_HOLDS;
  return Math.max(20, Math.round(life * state.rng.float(lo, hi)));
}
