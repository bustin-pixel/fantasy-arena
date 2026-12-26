// ============================================================================
// The Blacksmith — smith services as pure meta folds over the inventory
// algebra. The only save field of its own is `starmetal` (v21); everything else
// reads/writes gold / soulShards / items / loadouts.
// Services: FORGE (two copies and a fee make one better piece, or fail),
// SALVAGE (melt one free copy into gold), COMMISSION (buy a chosen base line at
// rare 1★, never fails), and FORGE ALL (chain every GOLD-only merge to
// fixpoint — shard fees are never auto-spent; legendary-tier merges stay
// a deliberate manual act). Acquisition numbers live in meta/economy.ts.
//
// Luck is rolled BEFORE the fold (rollForge, on the screen's own RNG) and
// handed in as an outcome, so the folds themselves stay pure and repeatable.
// meta/ never imports state/, engine/, or React (the shop.ts discipline);
// folds take a structural slice and are StrictMode-safe (no-op → same ref).
// ============================================================================

import {
  ITEM_LINES,
  ITEM_QUALITIES,
  makeItemKey,
  nextItemKey,
  parseItemKey,
  type ItemKey,
  type ItemQuality,
} from "@/data/items";
import {
  availableCount,
  canCombine,
  combineFold,
  holdersOf,
  mergeCost,
  mergeCostFor,
  unitsLosingFuel,
  type InventorySlice,
} from "./inventory";
import { COMMISSION_PRICE, FORGE_BREAK_CHANCE, FORGE_FAIL_CHANCE, SALVAGE_GOLD, STARMETAL_PRICE } from "./economy";

// ---------------------------------------------------------------------------
// Forge — two copies and a fee, and a chance it goes wrong.
// ---------------------------------------------------------------------------

/** made: one better piece. failed: the fee is gone, both copies come back.
 *  broke: the fee is gone and so is one of the copies. */
export type ForgeOutcome = "made" | "failed" | "broke";

/** Whether `key` can break in a failed forge. Epic 3★ has hardened. */
export function canBreak(key: ItemKey): boolean {
  const p = parseItemKey(key);
  return !!p && (p.quality === "rare" || (p.quality === "epic" && p.star < 3));
}

/** Whether Starmetal is any use on this stack: only work that makes a
 *  legendary piece. */
export function takesStarmetal(key: ItemKey): boolean {
  const next = nextItemKey(key);
  return next != null && parseItemKey(next)!.quality === "legendary";
}

/** The chance (0..1) that forging two `key` copies fails for THIS player.
 *  Nothing at stake for the pair the smith gave away, or under Starmetal. */
export function forgeRisk(slice: InventorySlice, key: ItemKey, starmetal = false): number {
  const next = nextItemKey(key);
  if (next == null || slice.guides?.forgeGift === key) return 0;
  if (starmetal && takesStarmetal(key)) return 0;
  return FORGE_FAIL_CHANCE[parseItemKey(next)!.quality];
}

/** Rolls one forge. Always takes two numbers off `next`, so what a later roll
 *  sees never depends on how an earlier one went. */
export function rollForge(slice: InventorySlice, key: ItemKey, next: () => number, starmetal = false): ForgeOutcome {
  const fails = next() < forgeRisk(slice, key, starmetal);
  const breaks = next() < FORGE_BREAK_CHANCE;
  return !fails ? "made" : breaks && canBreak(key) ? "broke" : "failed";
}

/** Takes ONE copy of `key` away. A free copy goes first; if every copy is worn,
 *  the last wearer (sorted) loses theirs, so references never outnumber copies. */
function loseCopy(slice: InventorySlice, key: ItemKey): Pick<InventorySlice, "items" | "loadouts"> {
  const items = { ...slice.items, [key]: slice.items[key] - 1 };
  if (items[key] <= 0) delete items[key];
  if (availableCount(slice.items, slice.loadouts, key) > 0) return { items, loadouts: slice.loadouts };
  const wearer = holdersOf(slice.loadouts, key).pop();
  if (!wearer) return { items, loadouts: slice.loadouts };
  const worn = { ...slice.loadouts[wearer] };
  delete worn[parseItemKey(key)!.line.slot];
  return { items, loadouts: { ...slice.loadouts, [wearer]: worn } };
}

/** The forge fold, for an outcome already rolled. Pays the fee whatever
 *  happens, and uses up the Starmetal if some was thrown in (which only a
 *  "made" can come of). Returns the slice unchanged when it can't go ahead. */
export function forgeFold(slice: InventorySlice, key: ItemKey, outcome: ForgeOutcome = "made", starmetal = false): InventorySlice {
  if (!canCombine(slice, key).ok) return slice;
  const held = slice.starmetal ?? 0;
  if (starmetal && (held < 1 || !takesStarmetal(key))) return slice;
  const left = starmetal ? held - 1 : held;
  if (starmetal || outcome === "made") return { ...combineFold(slice, key), starmetal: left };
  const cost = mergeCostFor(slice, key)!;
  const kept = outcome === "broke" && canBreak(key) ? loseCopy(slice, key) : { items: slice.items, loadouts: slice.loadouts };
  return { ...kept, gold: slice.gold - cost.gold, soulShards: slice.soulShards - cost.shards, starmetal: left };
}

/** Buys one lump of Starmetal from the smith. */
export function buyStarmetalFold<S extends InventorySlice>(save: S): S {
  if (save.soulShards < STARMETAL_PRICE) return save;
  return { ...save, soulShards: save.soulShards - STARMETAL_PRICE, starmetal: (save.starmetal ?? 0) + 1 };
}

// ---------------------------------------------------------------------------
// Salvage — melt ONE free (unequipped) copy into gold.
// ---------------------------------------------------------------------------

export type SalvageBlock = "invalid" | "none" | "equipped";

/** Gold returned for melting one copy of `key`; null for malformed keys. */
export function salvageValue(key: ItemKey): number | null {
  const p = parseItemKey(key);
  if (!p) return null;
  return SALVAGE_GOLD[p.quality][p.star - 1];
}

/** Whether one copy of `key` can be melted right now. `equipped` means every
 *  owned copy is worn — the smith never rips gear off a unit's back. */
export function canSalvage(
  slice: InventorySlice,
  key: ItemKey
): { ok: true } | { ok: false; reason: SalvageBlock } {
  if (!parseItemKey(key)) return { ok: false, reason: "invalid" };
  if ((slice.items[key] ?? 0) < 1) return { ok: false, reason: "none" };
  if (availableCount(slice.items, slice.loadouts, key) < 1) {
    return { ok: false, reason: "equipped" };
  }
  return { ok: true };
}

/** The salvage fold: remove one copy (delete the stack at 0), add the gold.
 *  Loadouts are untouched — the free-copy gate preserves references ≤ counts
 *  by construction. Returns `save` unchanged when blocked. */
export function salvageFold<S extends InventorySlice>(save: S, key: ItemKey): S {
  if (!canSalvage(save, key).ok) return save;
  const items = { ...save.items };
  items[key] = (items[key] ?? 0) - 1;
  if (items[key] <= 0) delete items[key];
  return { ...save, items, gold: save.gold + salvageValue(key)! };
}

// ---------------------------------------------------------------------------
// Commission — pay gold, receive a CHOSEN base-pool line at rare 1★. No RNG,
// so there is nothing to roll-before-fold; dungeon-signature lines stay a
// dungeon achievement (excluded exactly like the shop's pool).
// ---------------------------------------------------------------------------

export const COMMISSION_QUALITY: ItemQuality = "rare";
export const COMMISSION_STAR = 1;

export type CommissionBlock = "invalid" | "gold";

/** Whether `lineId` can be commissioned right now. `invalid` covers unknown
 *  lines AND dungeon-signature lines (never craftable). */
export function canCommission(
  slice: InventorySlice,
  lineId: string
): { ok: true } | { ok: false; reason: CommissionBlock } {
  const line = ITEM_LINES[lineId];
  if (!line || line.dungeonId) return { ok: false, reason: "invalid" };
  if (slice.gold < COMMISSION_PRICE) return { ok: false, reason: "gold" };
  return { ok: true };
}

/** The commission fold: deduct the flat price, grant one rare 1★ of the line.
 *  Returns `save` unchanged when blocked. */
export function commissionFold<S extends InventorySlice>(
  save: S,
  lineId: string
): S {
  if (!canCommission(save, lineId).ok) return save;
  const key = makeItemKey(lineId, COMMISSION_QUALITY, COMMISSION_STAR);
  return {
    ...save,
    gold: save.gold - COMMISSION_PRICE,
    items: { ...save.items, [key]: (save.items[key] ?? 0) + 1 },
  };
}

/** How many commissions the current gold affords right now (0..). Drives the
 *  bulk stepper's ceiling and its "Max" button. */
export function maxCommission(slice: InventorySlice): number {
  return Math.floor(slice.gold / COMMISSION_PRICE);
}

/** Bulk commission: grant `qty` copies of `lineId` at rare 1★ in one atomic
 *  fold, deducting `qty × price`. `qty` is clamped to what gold affords (and to
 *  ≥0), so the fold can never overdraw. Returns `save` unchanged when the line
 *  is invalid/dungeon-signature or the clamped quantity is 0. */
export function commissionManyFold<S extends InventorySlice>(
  save: S,
  lineId: string,
  qty: number
): S {
  const line = ITEM_LINES[lineId];
  if (!line || line.dungeonId) return save;
  const n = Math.min(Math.max(0, Math.floor(qty)), maxCommission(save));
  if (n <= 0) return save;
  const key = makeItemKey(lineId, COMMISSION_QUALITY, COMMISSION_STAR);
  return {
    ...save,
    gold: save.gold - COMMISSION_PRICE * n,
    items: { ...save.items, [key]: (save.items[key] ?? 0) + n },
  };
}

// ---------------------------------------------------------------------------
// Forge All — every gold-only merge, chained to fixpoint. One private walk
// powers both the dry-run plan (button label / confirm panel) and the fold,
// so what the preview shows is exactly what the commit does.
// ---------------------------------------------------------------------------

export interface ForgeStep {
  from: ItemKey;
  to: ItemKey;
  gold: number;
}

export interface ForgeAllPlan {
  steps: ForgeStep[];
  totalGold: number;
  /** True when some step consumes a copy a unit is wearing (the repair pass
   *  keeps upgrades equipped where possible — same rules as a single Forge). */
  touchesEquipped: boolean;
}

/** Declaration index per line id — the canonical tiebreak, matching the order
 *  lines are defined in data/items.ts (and thus the UI's grouping order). */
const LINE_IDX: Record<string, number> = {};
Object.keys(ITEM_LINES).forEach((id, i) => (LINE_IDX[id] = i));

/** The stack keys in canonical walk order: quality asc → star asc → line
 *  declaration order. Explicitly sorted — never Object.keys insertion order,
 *  which save round-trips reshuffle. */
function canonicalKeys(items: Record<string, number>): ItemKey[] {
  return Object.keys(items)
    .map((k) => ({ k, p: parseItemKey(k) }))
    .filter((x): x is { k: ItemKey; p: NonNullable<ReturnType<typeof parseItemKey>> } => x.p != null)
    .sort(
      (a, b) =>
        ITEM_QUALITIES.indexOf(a.p.quality) - ITEM_QUALITIES.indexOf(b.p.quality) ||
        a.p.star - b.p.star ||
        LINE_IDX[a.p.lineId] - LINE_IDX[b.p.lineId]
    )
    .map((x) => x.k);
}

/** The walk: repeat canonical passes, merging each key while its fee is
 *  gold-only and canCombine allows it, until a full pass applies nothing.
 *  Terminates because every merge strictly shrinks the total copy count;
 *  deterministic because the order is canonical and gold gates re-check the
 *  working balance (running dry stops later merges the same way every time). */
function walkForgeAll(slice: InventorySlice): {
  end: InventorySlice;
  plan: ForgeAllPlan;
} {
  let work: InventorySlice = {
    items: slice.items,
    loadouts: slice.loadouts,
    gold: slice.gold,
    soulShards: slice.soulShards,
  };
  const steps: ForgeStep[] = [];
  let touchesEquipped = false;
  let applied = true;
  while (applied) {
    applied = false;
    for (const key of canonicalKeys(work.items)) {
      for (;;) {
        const cost = mergeCost(key);
        if (!cost || cost.shards > 0) break; // never auto-spend shards
        if (!canCombine(work, key).ok) break;
        if (!touchesEquipped && unitsLosingFuel(work, key).length > 0) {
          touchesEquipped = true;
        }
        work = combineFold(work, key);
        steps.push({ from: key, to: nextItemKey(key)!, gold: cost.gold });
        applied = true;
      }
    }
  }
  return {
    end: work,
    plan: {
      steps,
      totalGold: steps.reduce((sum, s) => sum + s.gold, 0),
      touchesEquipped,
    },
  };
}

/** Dry-run: what Forge All would do right now. Pure — drives the button label
 *  ("×N — cost") and the confirm panel; identical to the fold by construction. */
export function planForgeAll(slice: InventorySlice): ForgeAllPlan {
  return walkForgeAll(slice).plan;
}

/** One merge of a Forge All that went ahead, and how it came out. */
export interface ForgeResult extends ForgeStep {
  outcome: ForgeOutcome;
}

/** Rolls every step of `plan`, in order. */
export function rollForgeAll(slice: InventorySlice, plan: ForgeAllPlan, next: () => number): ForgeOutcome[] {
  return plan.steps.map((s) => rollForge(slice, s.from, next));
}

/** Works through the plan with those outcomes (all "made" when none are given).
 *  A failure can leave a later step short of copies: that step is skipped, and
 *  a failed pair is not tried again, so it never costs more than the plan said. */
export function runForgeAll(slice: InventorySlice, outcomes: readonly ForgeOutcome[] = []): { end: InventorySlice; results: ForgeResult[] } {
  const { plan } = walkForgeAll(slice);
  let work: InventorySlice = { items: slice.items, loadouts: slice.loadouts, gold: slice.gold, soulShards: slice.soulShards };
  const results: ForgeResult[] = [];
  plan.steps.forEach((step, i) => {
    if (!canCombine(work, step.from).ok) return;
    const outcome = outcomes[i] ?? "made";
    const { starmetal: _, ...next } = forgeFold(work, step.from, outcome);
    work = next;
    results.push({ ...step, outcome });
  });
  return { end: work, results };
}

/** The Forge All fold. Returns `save` unchanged when nothing is forgeable. */
export function forgeAllFold<S extends InventorySlice>(save: S, outcomes: readonly ForgeOutcome[] = []): S {
  const { end, results } = runForgeAll(save, outcomes);
  if (results.length === 0) return save;
  return {
    ...save,
    items: end.items,
    loadouts: end.loadouts,
    gold: end.gold,
    soulShards: end.soulShards,
  };
}

// ---------------------------------------------------------------------------
// FAB pip — how many stacks have an OK merge right now (any currency).
// ---------------------------------------------------------------------------

/** Distinct stacks whose merge can proceed this instant. Cheap (O(#stacks));
 *  self-clears as merges complete or stop being affordable. */
export function forgeableStackCount(slice: InventorySlice): number {
  return Object.keys(slice.items).filter((k) => canCombine(slice, k).ok).length;
}
