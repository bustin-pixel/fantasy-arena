// ============================================================================
// The Armoury (Collection screen) — pure warband + item-first equip rules.
// HubScreen binds these to GameStateContext; Vitest exercises them headlessly.
// The deck rules themselves (owned, no dupes, max four) are
// persistence.sanitizeDeck's — everything here is shaped so its output already
// passes them, and the state setters re-sanitize anyway (belt and braces).
// No React, no engine imports.
// ============================================================================

// (The item-first equip / move-a-worn-item action is inventory.giveItem — it
// lives with the references ≤ counts invariant it preserves.)

import type { ItemLoadout, ItemSlot } from "@/types";
import { getUnitDef } from "@/data/units";
import { ITEM_QUALITIES, parseItemKey, resolveLoadoutMods, type ItemKey } from "@/data/items";
import { levelStatMultipliers } from "@/meta/leveling";
import { MAX_DECK } from "@/utils/constants";

/** What the bar's second button does for an owned unit not in the warband.
 *  - "join": there is room — it takes the next free pedestal (`deck` is the result).
 *  - "place": the warband is full — the player picks a pedestal. */
export type UseOutcome = { kind: "join"; deck: string[] } | { kind: "place" };

export function useOutcome(deck: readonly string[], id: string): UseOutcome {
  return deck.length < MAX_DECK ? { kind: "join", deck: [...deck, id] } : { kind: "place" };
}

/** Put `id` on `target`'s pedestal (placing mode). Null when illegal: the
 *  target isn't in the warband, or `id` already is. */
export function placeInto(
  deck: readonly string[],
  id: string,
  target: string
): string[] | null {
  const i = deck.indexOf(target);
  if (i < 0 || deck.includes(id)) return null;
  const next = [...deck];
  next[i] = id;
  return next;
}

/** A card let go over pedestal `slot`: it takes the place of whoever stands there,
 *  or joins if nobody does. Null: it is in there already. */
export function dropInto(deck: readonly string[], id: string, slot: number): { deck: string[]; out: string | null } | null {
  if (deck.includes(id)) return null;
  const there = deck[slot];
  if (there) return { deck: placeInto(deck, id, there)!, out: there };
  return deck.length < MAX_DECK ? { deck: [...deck, id], out: null } : null;
}

/** Hold-and-drag: the two pedestals trade units; everyone else stays put.
 *  Out-of-range or equal indices return the deck unchanged (a copy). */
export function swapSlots(deck: readonly string[], i: number, j: number): string[] {
  const next = [...deck];
  if (i === j || !(i in next) || !(j in next)) return next;
  [next[i], next[j]] = [next[j], next[i]];
  return next;
}

// ---------------------------------------------------------------------------
// Item-first equip (the Bag): the stat readout on each unit row
// ---------------------------------------------------------------------------

/** A unit's shown HP / damage with a given loadout — the same nested rounding
 *  as meta/unitFacts and the engine bake (level first, then items). */
export function shownStats(
  defId: string,
  level: number,
  loadout: ItemLoadout | undefined
): { hp: number; dmg: number } {
  const def = getUnitDef(defId);
  const mult = levelStatMultipliers(level);
  const mods = resolveLoadoutMods(loadout);
  return {
    hp: Math.round(Math.round(def.hp * mult.hp) * (mods?.hpMult ?? 1)),
    dmg: Math.round(Math.round(def.damage * mult.dmg) * (mods?.dmgMult ?? 1)),
  };
}

/** What equipping `key` on `defId` would change: a short readout for the
 *  equip row, and whether anything goes DOWN (shown in orange). Empty text
 *  when neither HP nor damage moves (a utility item) — the row then shows the
 *  item's own effect line instead. */
export function equipDelta(
  defId: string,
  level: number,
  loadout: ItemLoadout | undefined,
  key: ItemKey
): { text: string; down: boolean } {
  const p = parseItemKey(key);
  if (!p) return { text: "", down: false };
  const a = shownStats(defId, level, loadout);
  const b = shownStats(defId, level, { ...loadout, [p.line.slot]: key });
  const parts: string[] = [];
  if (a.dmg !== b.dmg) parts.push(`DMG ${a.dmg} → ${b.dmg}`);
  if (a.hp !== b.hp) parts.push(`HP ${a.hp} → ${b.hp}`);
  return { text: parts.join(" · "), down: b.dmg < a.dmg || b.hp < a.hp };
}

/** Owned stacks in one slot, best first: quality, then stars, then name. */
export function bagKeys(items: Record<string, number>, slot: ItemSlot): ItemKey[] {
  return Object.keys(items)
    .filter((k) => (items[k] ?? 0) > 0 && parseItemKey(k)?.line.slot === slot)
    .sort((a, b) => {
      const pa = parseItemKey(a)!;
      const pb = parseItemKey(b)!;
      return (
        ITEM_QUALITIES.indexOf(pb.quality) - ITEM_QUALITIES.indexOf(pa.quality) ||
        pb.star - pa.star ||
        pa.line.name.localeCompare(pb.line.name)
      );
    });
}
