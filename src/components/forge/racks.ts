// ============================================================================
// What stands on the racks while he works. The save changes the moment a job is
// given, but the racks must not give away how it came out: two copies leave,
// and nothing else moves until he has finished.
// ============================================================================

import type { ItemSlot } from "@/types";
import type { SmithAct } from "./act";
import { ITEM_LINES, ITEM_QUALITIES, parseItemKey, prevItemKey } from "@/data/items";
import { cameOut } from "@/meta/blacksmith";
import type { InventorySlice } from "@/meta/inventory";

export type Racks = Pick<InventorySlice, "items" | "loadouts">;
/** A job is hidden, then shown in the air over the anvil, then put away. */
export type Phase = "working" | "shown" | "away";

const less = (items: Record<string, number>, key: string, n: number): Record<string, number> => ({ ...items, [key]: Math.max(0, (items[key] ?? 0) - n) });

/** The racks as they should look. A count of 0 is a place kept for a piece that
 *  is out at the anvil. `home` counts Forge All's pieces already put away. */
export function racksDuring(save: Racks, act: SmithAct | null, phase: Phase, home: Record<string, number> = {}): Racks {
  if (!act || phase === "away" || act.kind === "salvage") return save;
  const { kind, fromKey, toKey, before, outcome = "made", count = 1, mend, fine = 0, fineKey } = act;
  if (kind === "montage") {
    let items = save.items;
    const out: Record<string, number> = {};
    act.pieces?.forEach((key, i) => {
      if (cameOut(act.outcomes?.[i] ?? "made")) out[key] = (out[key] ?? 0) + 1;
    });
    for (const key of Object.keys(out)) items = less(items, key, Math.max(0, out[key] - (home[key] ?? 0)));
    return { items, loadouts: save.loadouts };
  }
  if (phase === "working") {
    if (!before) return save;
    return { items: kind === "craft" && fromKey ? less(before.items, fromKey, mend ? 1 : 2) : before.items, loadouts: before.loadouts };
  }
  let { items } = save;
  if (kind === "craft" && !cameOut(outcome)) {
    // The pair is still on the anvil, one of them a step lower if it cracked.
    const low = outcome === "cracked" ? prevItemKey(fromKey!) : null;
    items = less(items, fromKey!, low ? 1 : 2);
    return { items: low ? less(items, low, 1) : items, loadouts: save.loadouts };
  }
  const mixed = fine > 0 && fineKey !== undefined && fineKey !== toKey;
  if (toKey) items = less(items, toKey, mixed ? count - fine : count);
  if (mixed) items = less(items, fineKey, fine);
  if (outcome === "spare") items = less(items, fromKey!, 1);
  return { items, loadouts: save.loadouts };
}

const LINE_ORDER = Object.keys(ITEM_LINES);
/** Stacks by slot, each in line → quality → star order. */
export function bySlot(items: Record<string, number>): Record<ItemSlot, string[]> {
  const groups: Record<ItemSlot, string[]> = { weapon: [], armor: [], trinket: [] };
  for (const key of Object.keys(items)) {
    const p = parseItemKey(key);
    if (p) groups[p.line.slot].push(key);
  }
  const rank = (key: string) => {
    const p = parseItemKey(key)!;
    return LINE_ORDER.indexOf(p.lineId) * 100 + ITEM_QUALITIES.indexOf(p.quality) * 10 + p.star;
  };
  for (const slot of Object.keys(groups) as ItemSlot[]) groups[slot].sort((a, b) => rank(a) - rank(b));
  return groups;
}
