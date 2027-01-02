// ============================================================================
// What each of the player's units has done in this battle: blows it struck dead, friends it
// mended, foes it taunted. The milestones that make a unit Epic and Legendary are counted
// from it (data/milestones, meta/promotion). Written down only: nothing in the simulation
// ever reads it, so it can change no fight.
// ============================================================================

import type { DeedId, Deeds, Unit } from "@/types";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { BOSS_IDS } from "@/data/dungeons";

/** By unit id; a warband holds nobody twice. */
export type DeedLog = Record<string, Deeds>;

export function note(log: DeedLog, unit: Pick<Unit, "team" | "defId" | "rival">, deed: DeedId, n = 1): void {
  if (unit.team !== "player" || unit.rival || n <= 0) return;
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
/** The boss of the room is dead, whoever is still on the floor: both Wardens, and the Fallen
 *  King, but for Normal, only once the giant he climbs back as has fallen too. */
export function bossFell(units: readonly Unit[]): boolean {
  const his = units.filter((u) => u.team === "enemy" && (BOSS_IDS.has(u.defId) || u.defId === "demon_giant"));
  const king = his.some((u) => u.defId === "demon_king" && u.bossTier !== "normal"), giant = his.some((u) => u.defId === "demon_giant");
  return his.length > 0 && his.every((u) => u.state === "dead") && (!king || giant);
}

/** The battle is over: the log, and how it ended for each of the band. A boss counts for
 *  everybody in the warband (`deck`), on their feet or not, and even if the fight is lost to
 *  what he leaves behind (the user, 2026-12-31). A win counts only for who is still standing. */
export function battleDeeds(log: DeedLog, units: readonly Unit[], deck: readonly string[], { won, boss }: BattleEnd): DeedLog {
  const out: DeedLog = Object.fromEntries(Object.entries(log).map(([id, d]) => [id, { ...d }]));
  if (boss && (won || bossFell(units))) for (const defId of deck) note(out, { team: "player", defId }, "bosses");
  if (!won) return out;
  const band = units.filter((u) => u.team === "player" && !u.rival && !SUMMONED_UNIT_IDS.has(u.defId));
  const all = band.length > 0 && band.every((u) => u.state !== "dead");
  for (const u of band) {
    if (u.state === "dead") continue;
    note(out, u, "wins");
    if (all) note(out, u, "flawless");
  }
  return out;
}
