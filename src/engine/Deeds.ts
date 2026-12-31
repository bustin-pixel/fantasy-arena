// ============================================================================
// What each of the player's units has done in this battle: blows it struck dead, friends it
// mended, foes it taunted. The milestones that make a unit Epic and Legendary are counted
// from it (data/milestones, meta/promotion). Written down only: nothing in the simulation
// ever reads it, so it can change no fight.
// ============================================================================

import type { DeedId, Deeds, Unit } from "@/types";
import { SUMMONED_UNIT_IDS } from "@/data/units";

/** By unit id; a warband holds nobody twice. */
export type DeedLog = Record<string, Deeds>;

export function note(log: DeedLog, unit: Pick<Unit, "team" | "defId">, deed: DeedId, n = 1): void {
  if (unit.team !== "player" || n <= 0) return;
  const own = (log[unit.defId] ??= {});
  own[deed] = (own[deed] ?? 0) + n;
}

/** A foe is dead. What was summoned earns it for whoever called it. */
export function noteKill(log: DeedLog, killer: Unit, victim: Unit, byUid: (uid: string) => Unit | undefined): void {
  if (killer.team === victim.team || victim.growth) return;
  const master = killer.spawnedBy !== undefined && SUMMONED_UNIT_IDS.has(killer.defId) ? byUid(killer.spawnedBy) : undefined;
  if (master) note(log, master, "helperKills");
  else note(log, killer, "kills");
}

/** Below this share of its health a friend is as good as dead: mending it saves it. */
const NEARLY_DEAD = 0.25;
/** `by` has mended `target`, which had `before`. */
export function noteHeal(log: DeedLog, by: Unit, target: Unit, before: number): void {
  if (by.team !== target.team || target.hp - before < 0.5) return;
  note(log, by, "heals");
  if (target !== by && before < target.maxHp * NEARLY_DEAD) note(log, by, "saves");
}

export interface BattleEnd {
  won: boolean;
  /** It was the boss of a dungeon's own room. */
  boss: boolean;
}
/** The battle is over: the log, and how it ended for each of the band. */
export function battleDeeds(log: DeedLog, units: readonly Unit[], { won, boss }: BattleEnd): DeedLog {
  const out: DeedLog = Object.fromEntries(Object.entries(log).map(([id, d]) => [id, { ...d }]));
  if (!won) return out;
  const band = units.filter((u) => u.team === "player" && !SUMMONED_UNIT_IDS.has(u.defId));
  const all = band.length > 0 && band.every((u) => u.state !== "dead");
  for (const u of band) {
    if (u.state === "dead") continue;
    note(out, u, "wins");
    if (all) note(out, u, "flawless");
    if (boss) note(out, u, "bosses");
  }
  return out;
}
