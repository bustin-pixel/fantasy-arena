// ============================================================================
// What all the boons of an Endless run come to, put together: the lines of the
// box at a computer's side (components/battle/WarSides). Read off the very
// numbers the fight uses, so what climbs while a wave lasts climbs here too.
// Only looked at, never part of the simulation.
// ============================================================================

import { LAST_STAND_BELOW, pct } from "@/data/boons";
import type { TeamMods } from "./CombatSystem";

export type SumGroup = "Attack" | "Defense" | "Healing" | "Support";
export interface BoonSum {
  group: SumGroup;
  label: string;
  value: string;
}

export interface BoonsOwned {
  /** The warband's numbers now, and as they were before its first boon. */
  now: TeamMods;
  before: TeamMods;
  /** Its max HP, against what it was. */
  life: number;
  /** HP a second and the shield of every wave, as a part of max HP. */
  regen: number;
  shield: number;
  /** Damage or attack speed that climbs by itself: its line stays though it stands at nothing. */
  climbs: { damage: boolean; speed: boolean };
  companions: readonly { defId: string; count: number }[];
  /** How many of the fallen rise in each wave. */
  rises: number;
  spell: boolean;
}

const COMPANIONS: Record<string, string> = { wolf: "Spirit wolves", turret: "Turrets" };
/** Of so many attacks one. */
const oneIn = (n: number): string => `1 in ${n}`;
/** "+85%", "-40%". */
const change = (x: number): string => `${x < 0 ? "-" : "+"}${pct(Math.abs(x))}`;

export function boonSums(o: BoonsOwned): BoonSum[] {
  const { now, before } = o;
  const out: BoonSum[] = [];
  const put = (group: SumGroup, label: string, x: number, value: string, always = false) => {
    if (always || Math.abs(x) > 1e-6) out.push({ group, label, value });
  };
  /** As much more or less than before. */
  const by = (group: SumGroup, label: string, times: number, always = false) => put(group, label, times - 1, change(times - 1), always);
  const plus = (group: SumGroup, label: string, x: number) => put(group, label, x, change(x));
  const share = (group: SumGroup, label: string, x: number) => put(group, label, x, pct(x));
  const rider = (type: string) => now.onHitRiders.find((r) => r.effectType === type);

  by("Attack", "Damage", (now.dmgMult / before.dmgMult) * (1 + now.siegeBonus + now.killStackBonus), o.climbs.damage);
  by("Attack", "Magic", now.magicDmgMult / before.magicDmgMult);
  plus("Attack", "Ranged", now.shotDmg);
  by("Attack", "Attack speed", (before.atkDelayMult / now.atkDelayMult) * (1 + now.rhythmBonus), o.climbs.speed);
  plus("Attack", "To bosses", now.bossDmg);
  plus("Attack", "To wounded", now.execute);
  plus("Attack", "To poisoned", now.festering);
  plus("Attack", "With a shield", now.shieldFury);
  put("Attack", "Double blow", now.critEveryNth, oneIn(now.critEveryNth));
  const [venom, stun] = [rider("poison"), rider("stun")];
  if (stun) put("Attack", "Stun", 1, oneIn(stun.everyNth));
  share("Attack", "Sweeping blow", now.sweep);
  if (venom) put("Attack", "Poison", 1, `${pct(venom.ofBlow ?? 0)} / s`);
  share("Attack", "Tears off HP", now.maxHpRend);

  by("Defense", "Max HP", o.life);
  by("Defense", "Damage taken", now.damageTakenMult / before.damageTakenMult);
  plus("Defense", "From bosses", -now.bossGuard);
  plus("Defense", `Under ${pct(LAST_STAND_BELOW)} HP`, -now.lastStand);
  share("Defense", "Reflected", now.thornsFrac - before.thornsFrac);
  share("Defense", "Wave shield", o.shield);
  share("Defense", "Tap shield", now.tapShield);

  share("Healing", "Each second", o.regen);
  if (now.hitHeal === now.shotHeal) share("Healing", "Each hit", now.hitHeal);
  else {
    share("Healing", "Melee hit", now.hitHeal);
    share("Healing", "Ranged hit", now.shotHeal);
  }
  share("Healing", "Each kill", now.killHealPct);
  plus("Healing", "Max HP a kill", now.bountyPct);

  by("Support", "Cooldowns", now.abilityCooldownMult / before.abilityCooldownMult);
  plus("Support", "Helpers", now.summonStatPct - before.summonStatPct);
  for (const c of o.companions) put("Support", COMPANIONS[c.defId] ?? c.defId, c.count, String(c.count));
  put("Support", "Rise again", o.rises, o.rises === Infinity ? "all" : `${o.rises} a wave`);
  put("Support", "Last Breath", Number(now.lastBreath && !before.lastBreath), `${pct(now.lastBreathAt)} HP`);
  put("Support", "Spell", Number(o.spell), "each wave");
  return out;
}
