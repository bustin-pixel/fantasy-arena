// ============================================================================
// What a unit's Info panel says about it: its level, its numbers with level and
// gear counted in, its abilities, what its deck button does, and which pieces
// it could wear. Pure lookups shared by both looks of the panel.
// ============================================================================

import { movesOf } from "@/data/promotions";
import { ABILITIES } from "@/data/abilities";
import { describeItemMods, describeLuckyCoin, parseItemKey, resolveLoadoutMods, type ItemKey } from "@/data/items";
import { DECKABLE_UNIT_IDS, getUnitDef, isMelee } from "@/data/units";
import type { ItemLoadout, ItemLoadouts, ItemSlot, Quality, UnitDef } from "@/types";
import { FIELD_WIDTH, MAX_DECK } from "@/utils/constants";
import { availableCount } from "./inventory";
import { grown, levelFromXp, nextRankAt, RANK_POWER, RANK_SOONER, rankAt, xpForNext, xpIntoLevel } from "./leveling";
import { shownStats } from "./armoury";

// Roster maxima, used to normalize the stat bars so a value reads relative to
// the rest of the cast (computed once: the unit data is static).
const CAST = DECKABLE_UNIT_IDS.map(getUnitDef);
const MAX_HP = Math.max(...CAST.map((d) => d.hp));
const MAX_DMG = Math.max(...CAST.map((d) => d.damage));
const MIN_ATK = Math.min(...CAST.map((d) => d.attackSpeed));
const MAX_MOVE = Math.max(...CAST.map((d) => d.moveSpeed));

type RangeTier = "Melee" | "Medium" | "Long";
/** Range shows as three discrete buckets, driving BOTH the readout text and the
 *  bar fill. Keying the bar off the raw range value made Medium units nearly
 *  fill the track (their reach sits close to the roster max). */
function rangeTier(def: UnitDef): RangeTier {
  if (isMelee(def)) return "Melee";
  return def.range <= FIELD_WIDTH * 0.31 ? "Medium" : "Long";
}
const RANGE_PART: Record<RangeTier, number> = { Melee: 0.25, Medium: 0.5, Long: 1 };

export type StatId = "hp" | "dmg" | "atk" | "move" | "range";
export interface StatFact {
  id: StatId;
  label: string;
  /** How full its bar is, 0 to 1. Always the BASE stat, so units stay
   *  comparable across levels. */
  part: number;
  value: string;
  /** What level and gear added ("+32"), if anything. */
  bonus?: string;
}
export interface SkillFact {
  name: string;
  /** Active = it does something on a timer: a cooldown OR a cast bar (the
   *  Seraph's once-per-battle Resurrection has no cooldown, only a 1s cast). */
  kind: "Active" | "Passive" | "Hard" | "Elite";
  cast?: number;
  cooldown?: number;
  text: string;
  /** A playable unit's own ability: what its rank does, and the level of the next. */
  rank?: string;
}
export interface UnitFacts {
  level: number;
  /** Null when no XP was given (Compendium creatures, locked units). `need` is
   *  null at the top level. */
  xp: { into: number; need: number | null } | null;
  /** What all its gear does together, a line each. */
  gear: string[];
  stats: StatFact[];
  skills: SkillFact[];
}

const tenth = (n: number): number => Math.round(n * 10) / 10;

/** An ability's words with its numbers as they are at this level: {d25} is damage, {h32}
 *  health, {h6*4} four times that; {r3} goes up with the rank alone, {w8} is a wait it
 *  shortens. */
export function spoken(words: string, level: number, rank: number): string {
  return words.replace(/\{([dhrw])(\d+)(?:\*(\d+))?\}/g, (_, kind: string, n: string, times = "1") => {
    if (kind === "r") return String(tenth(+n * (1 + RANK_POWER * rank)));
    if (kind === "w") return String(tenth(+n * (1 - RANK_SOONER * rank)));
    return String(grown(kind === "d" ? "dmg" : "hp", +n, level, rank) * +times);
  });
}

function rankLine(level: number, waits: boolean): string {
  const [rank, next] = [rankAt(level), nextRankAt(level)];
  const does = (r: number) => `${Math.round(RANK_POWER * r * 100)}% stronger${waits ? `, ready ${Math.round(RANK_SOONER * r * 100)}% sooner` : ""}`;
  if (!rank) return `At Lv ${next}: ${does(1)}.`;
  return `Rank ${rank}: ${does(rank)}.${next ? ` Rank ${rank + 1} at Lv ${next}.` : ""}`;
}

/** `raised`: what it has been promoted to, for the moves that brought. */
export function unitFacts(defId: string, totalXp?: number, loadout?: ItemLoadout, raised: Quality | null = null): UnitFacts {
  const def = getUnitDef(defId);
  const level = totalXp !== undefined ? levelFromXp(totalXp) : 1;
  const mods = resolveLoadoutMods(loadout);
  const { hp, dmg } = shownStats(defId, level, loadout);
  const atk = def.attackSpeed * (mods?.atkDelayMult ?? 1);
  const move = Math.round(def.moveSpeed * (mods?.moveSpeedMult ?? 1));
  const range = rangeTier(def);
  // Lucky Coin is meta-only, described from its own ladder.
  const trinket = loadout?.trinket ? parseItemKey(loadout.trinket) : null;
  const coin = trinket?.lineId === "lucky_coin" ? describeLuckyCoin(trinket.quality, trinket.star) : [];
  const more = (now: number, base: number) => (now > base ? `+${now - base}` : undefined);
  // Skip the "lifesteal" filler slot (the never-casts convention for summons
  // and Depths monsters) unless the unit actually lifesteals.
  const abilities = [def.ability, ...(def.abilities ?? []), ...movesOf(defId, raised)].filter((id) => !(id === "lifesteal" && def.lifesteal == null));
  const playable = DECKABLE_UNIT_IDS.includes(defId);
  const rank = playable ? rankAt(level) : 0;

  return {
    level,
    xp: totalXp !== undefined ? { into: xpIntoLevel(totalXp), need: xpForNext(totalXp) } : null,
    gear: [...(mods ? describeItemMods(mods, level) : []), ...coin],
    stats: [
      { id: "hp", label: "Health", part: def.hp / MAX_HP, value: `${hp}`, bonus: more(hp, def.hp) },
      { id: "dmg", label: "Damage", part: def.damage / MAX_DMG, value: `${dmg}`, bonus: more(dmg, def.damage) },
      {
        id: "atk", label: "Atk speed", part: MIN_ATK / def.attackSpeed, value: `${atk.toFixed(1)}s`,
        bonus: atk < def.attackSpeed ? `+${Math.round((def.attackSpeed / atk - 1) * 100)}%` : undefined,
      },
      { id: "move", label: "Move", part: def.moveSpeed / MAX_MOVE, value: `${move}`, bonus: more(move, def.moveSpeed) },
      { id: "range", label: "Range", part: RANGE_PART[range], value: range },
    ],
    skills: [
      ...abilities.map((id, i): SkillFact => {
        const a = ABILITIES[id];
        const active = a.cooldown > 0 || !!a.castTimeSec;
        return { name: a.name, kind: active ? "Active" : "Passive", cast: a.castTimeSec || undefined, cooldown: a.cooldown > 0 ? tenth(a.cooldown * (1 - RANK_SOONER * rank)) : undefined, text: spoken(a.description, level, rank), rank: playable && i === 0 ? rankLine(level, a.cooldown > 0) : undefined };
      }),
      ...(def.traits ?? []).map((t): SkillFact => ({ name: t.name, kind: t.only ?? "Passive", text: spoken(t.description, level, rank) })),
    ],
  };
}

/** What the panel's deck button would do for this unit. */
export type DeckOffer = "in" | "full" | "legendary" | "add";
export function deckOffer(deck: readonly string[], defId: string): DeckOffer {
  if (deck.includes(defId)) return "in";
  if (deck.length >= MAX_DECK) return "full";
  const legendary = (id: string) => getUnitDef(id).rarity === "legendary";
  return legendary(defId) && deck.some(legendary) ? "legendary" : "add";
}

/** Every owned stack for a slot with a FREE copy, or the one this unit already
 *  wears. Fungible stacks: equipping just points the loadout at a key. */
export function wearable(items: Record<string, number>, loadouts: ItemLoadouts, defId: string, slot: ItemSlot): ItemKey[] {
  const current = loadouts[defId]?.[slot];
  return Object.keys(items)
    .filter((key) => parseItemKey(key)?.line.slot === slot && (key === current || availableCount(items, loadouts, key) > 0))
    .sort();
}
