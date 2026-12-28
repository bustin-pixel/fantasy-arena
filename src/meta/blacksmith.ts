// ============================================================================
// The Blacksmith — smith services as pure meta folds over the inventory
// algebra. Save fields of its own: `starmetal` (v21) and `smith` (v24: his XP,
// talents, losing streaks and cracked pieces, meta/smith); everything else
// reads/writes gold / soulShards / items / loadouts.
// Services: FORGE (two copies and a fee make one better piece, or fail, and a
// failure may crack a copy a step down), MEND (a cracked copy back up, once he has
// learned it), SALVAGE (melt one free copy into gold), COMMISSION (buy a chosen
// base line at uncommon 1★, never fails), and FORGE ALL (chain every GOLD-only merge to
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
  prevItemKey,
  type ItemKey,
  type ItemQuality,
} from "@/data/items";
import {
  availableCount,
  bestFound,
  canCombine,
  combineFold,
  holdersOf,
  mergeCostFor,
  unitsLosingFuel,
  type InventorySlice,
} from "./inventory";
import { COMMISSION_PRICE, FORGE_FAIL_CHANCE, LEGENDARY_SHARDS_BACK, SALVAGE_GOLD, STARMETAL_PRICE } from "./economy";
import { canCrack, freshSmith, SMITH_FAIL_LESSON, SMITH_XP, SMITH_XP_CAP, smithMods, type SmithSave } from "./smith";

// ---------------------------------------------------------------------------
// Forge — two copies and a fee, and a chance it goes wrong.
// ---------------------------------------------------------------------------

/** made: one better piece. master: one two steps better (Masterwork). spare: one
 *  better piece, and one of the two copies left over (Spare Parts).
 *  failed: the fee is gone, both copies come back. cracked: the fee is gone and one
 *  of the copies comes back a step lower. */
export type ForgeOutcome = "made" | "master" | "spare" | "failed" | "cracked";
/** Whether something better came of it. */
export const cameOut = (o: ForgeOutcome): boolean => o === "made" || o === "master" || o === "spare";
/** The quality two `key` copies are to become, or null when fully upgraded. */
const making = (key: ItemKey): ItemQuality | null => {
  const next = nextItemKey(key);
  return next === null ? null : parseItemKey(next)!.quality;
};

/** Whether Starmetal is any use on this stack: only work that makes a
 *  legendary piece. */
export function takesStarmetal(key: ItemKey): boolean {
  const next = nextItemKey(key);
  return next != null && parseItemKey(next)!.quality === "legendary";
}

/** What a masterwork from two `key` copies would be, or null where there can be
 *  none: it never makes a Legendary, nor a better one. */
export function masterKey(key: ItemKey): ItemKey | null {
  const next = nextItemKey(key);
  const up = next && nextItemKey(next);
  return up && parseItemKey(up)!.quality !== "legendary" ? up : null;
}

/** The chance (0..1) that forging two `key` copies fails for THIS player, the
 *  smith's talents and his losing streak counted in. Nothing at stake for the
 *  pair he gave away, or under Starmetal. */
export function forgeRisk(slice: InventorySlice, key: ItemKey, starmetal = false): number {
  const quality = making(key);
  if (quality == null || slice.guides?.forgeGift === key) return 0;
  if (starmetal && takesStarmetal(key)) return 0;
  const m = smithMods(slice.smith);
  if (quality === "uncommon" && m.oldHabits) return 0;
  const off = m.steady + m.learns * (slice.smith?.streak[quality] ?? 0) + (quality === "legendary" ? m.legend : 0);
  // Rounded, so a sum of hundredths never leaves a sliver of a chance behind.
  return Math.max(0, Math.round((FORGE_FAIL_CHANCE[quality] - off) * 1000) / 1000);
}

/** One failure in so many cracks a copy of `key`; 0 = it can't happen. */
export const crackOneIn = (slice: InventorySlice, key: ItemKey): number => (canCrack(key) ? smithMods(slice.smith).crackOneIn : 0);

/** What a failed forge of `key` keeps of its fee: half of a Legendary's shards are
 *  safe for everybody, and Save the Scraps gives back part of the rest. */
export function feeLost(slice: InventorySlice, key: ItemKey): { gold: number; shards: number } {
  const cost = mergeCostFor(slice, key) ?? { gold: 0, shards: 0 };
  const kept = 1 - smithMods(slice.smith).scraps;
  return { gold: Math.round(cost.gold * kept), shards: Math.round(cost.shards * (1 - LEGENDARY_SHARDS_BACK) * kept) };
}

/** Rolls one forge. Always takes three numbers off `next`, so what a later roll
 *  sees never depends on how an earlier one went. */
export function rollForge(slice: InventorySlice, key: ItemKey, next: () => number, starmetal = false): ForgeOutcome {
  const [fail, crack, luck] = [next(), next(), next()];
  if (fail < forgeRisk(slice, key, starmetal)) {
    const n = crackOneIn(slice, key);
    return n > 0 && crack < 1 / n ? "cracked" : "failed";
  }
  const m = smithMods(slice.smith);
  const master = masterKey(key) ? m.master : 0;
  // Spare Legendary copies would be free Legendaries.
  const spare = parseItemKey(key)?.quality === "legendary" ? 0 : m.spare;
  return luck < master ? "master" : luck < master + spare ? "spare" : "made";
}

/** The smith after one forge towards `quality`: wiser, twice so for a failure. */
function taught(smith: SmithSave, quality: ItemQuality, ok: boolean): SmithSave {
  const { [quality]: before = 0, ...streak } = smith.streak;
  return {
    ...smith,
    xp: Math.min(SMITH_XP_CAP, smith.xp + SMITH_XP[quality] * (ok ? 1 : SMITH_FAIL_LESSON)),
    streak: ok ? streak : { ...streak, [quality]: before + 1 },
  };
}

/** Moves ONE copy of `from` to `to`. A free copy goes first; if every copy is worn,
 *  one wearer's changes on them, so references never outnumber copies. */
function swapCopy(slice: InventorySlice, from: ItemKey, to: ItemKey): Pick<InventorySlice, "items" | "loadouts"> {
  const items = { ...slice.items, [from]: slice.items[from] - 1, [to]: (slice.items[to] ?? 0) + 1 };
  if (items[from] <= 0) delete items[from];
  if (availableCount(slice.items, slice.loadouts, from) > 0) return { items, loadouts: slice.loadouts };
  const wearer = holdersOf(slice.loadouts, from).pop();
  if (!wearer) return { items, loadouts: slice.loadouts };
  return { items, loadouts: { ...slice.loadouts, [wearer]: { ...slice.loadouts[wearer], [parseItemKey(from)!.line.slot]: to } } };
}

/** The forge fold, for an outcome already rolled. Pays the fee, or what a failure
 *  costs of it, uses up the Starmetal if some was thrown in (which no failure can
 *  come of), and teaches the smith. Returns the slice unchanged when it can't go
 *  ahead. */
export function forgeFold(slice: InventorySlice, key: ItemKey, outcome: ForgeOutcome = "made", starmetal = false): InventorySlice {
  if (!canCombine(slice, key).ok) return slice;
  const held = slice.starmetal ?? 0;
  if (starmetal && (held < 1 || !takesStarmetal(key))) return slice;
  const left = starmetal ? held - 1 : held;
  const how = starmetal && !cameOut(outcome) ? "made" : outcome;
  const smith = taught(slice.smith ?? freshSmith(), making(key)!, cameOut(how));
  if (cameOut(how)) return { ...combineFold(slice, key, { to: how === "master" ? masterKey(key) : null, uses: how === "spare" ? 1 : 2 }), starmetal: left, smith };
  const lost = feeLost(slice, key);
  const purse = { gold: slice.gold - lost.gold, soulShards: slice.soulShards - lost.shards, starmetal: left };
  if (how !== "cracked" || !canCrack(key)) return { items: slice.items, loadouts: slice.loadouts, ...purse, smith };
  const low = prevItemKey(key)!;
  return { ...swapCopy(slice, key, low), ...purse, smith: { ...smith, cracked: { ...smith.cracked, [low]: (smith.cracked[low] ?? 0) + 1 } } };
}

// ---------------------------------------------------------------------------
// Mend: a copy that cracked, back up a step without a second one. A talent.
// ---------------------------------------------------------------------------

/** How many copies of `key` cracked down from the next step and still lie there. */
export const crackedCopies = (slice: InventorySlice, key: ItemKey): number => Math.min(slice.smith?.cracked[key] ?? 0, slice.items[key] ?? 0);

/** What mending one costs: the gold fee of forging two of them. */
export const mendPrice = (slice: InventorySlice, key: ItemKey): number => mergeCostFor(slice, key)?.gold ?? 0;

export type MendBlock = "untaught" | "whole" | "gold";
export function canMend(slice: InventorySlice, key: ItemKey): { ok: true } | { ok: false; reason: MendBlock } {
  if (!smithMods(slice.smith).mends) return { ok: false, reason: "untaught" };
  if (crackedCopies(slice, key) < 1) return { ok: false, reason: "whole" };
  if (slice.gold < mendPrice(slice, key)) return { ok: false, reason: "gold" };
  return { ok: true };
}
/** Lifts one cracked copy of `key` back to where it was. The same save when blocked. */
export function mendFold<S extends InventorySlice>(save: S, key: ItemKey): S {
  if (!canMend(save, key).ok) return save;
  const { [key]: n, ...rest } = save.smith!.cracked;
  return {
    ...save, ...swapCopy(save, key, nextItemKey(key)!),
    gold: save.gold - mendPrice(save, key),
    smith: { ...save.smith!, cracked: n > 1 ? { ...rest, [key]: n - 1 } : rest },
  };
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
// Commission — pay gold, receive a CHOSEN base-pool line at uncommon 1★: a copy
// of a piece the player has had before (the user, 2026-12-28; until then any
// line, at rare). It never fails. The one thing left to luck is Fine Commission, a
// talent of the smith's that turns some of them out Rare (rollCommission);
// dungeon-signature lines stay a dungeon achievement (excluded exactly like the
// shop's pool).
// ---------------------------------------------------------------------------

export const COMMISSION_QUALITY: ItemQuality = "uncommon";
export const COMMISSION_STAR = 1;
/** What a fine one comes out as. */
export const FINE_QUALITY: ItemQuality = "rare";

export type CommissionBlock = "invalid" | "unfound" | "gold";

/** Whether `lineId` can be commissioned right now. `invalid` covers unknown
 *  lines AND dungeon-signature lines (never craftable), `unfound` a line the
 *  player has never held a piece of. */
export function canCommission(
  slice: InventorySlice,
  lineId: string
): { ok: true } | { ok: false; reason: CommissionBlock } {
  const line = ITEM_LINES[lineId];
  if (!line || line.dungeonId) return { ok: false, reason: "invalid" };
  if (bestFound(slice, lineId) < 0) return { ok: false, reason: "unfound" };
  if (slice.gold < COMMISSION_PRICE) return { ok: false, reason: "gold" };
  return { ok: true };
}

/** The commission fold: deduct the flat price, grant one uncommon 1★ of the line.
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

/** How many of `qty` commissions come out fine. One number off `next` for each. */
export function rollCommission(slice: InventorySlice, qty: number, next: () => number): number {
  const { fine } = smithMods(slice.smith);
  let n = 0;
  for (let i = 0; i < qty; i++) if (next() < fine) n++;
  return n;
}

/** Bulk commission: grant `qty` copies of `lineId` at uncommon 1★ in one atomic
 *  fold (`fine` of them at rare), deducting `qty × price`. `qty` is clamped to what gold affords (and to
 *  ≥0), so the fold can never overdraw. Returns `save` unchanged when the line
 *  is invalid/dungeon-signature/never found or the clamped quantity is 0. */
export function commissionManyFold<S extends InventorySlice>(
  save: S,
  lineId: string,
  qty: number,
  fine = 0
): S {
  const line = ITEM_LINES[lineId];
  if (!line || line.dungeonId || bestFound(save, lineId) < 0) return save;
  const n = Math.min(Math.max(0, Math.floor(qty)), maxCommission(save));
  if (n <= 0) return save;
  const good = Math.min(n, Math.max(0, fine));
  const items = { ...save.items };
  for (const [quality, many] of [[COMMISSION_QUALITY, n - good], [FINE_QUALITY, good]] as const) {
    const key = makeItemKey(lineId, quality, COMMISSION_STAR);
    if (many > 0) items[key] = (items[key] ?? 0) + many;
  }
  return { ...save, gold: save.gold - COMMISSION_PRICE * n, items };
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
/** Only what a Forge All looks at and changes. Not the guides: their free pair is
 *  for a forge of its own. */
const bench = (s: InventorySlice): InventorySlice => ({ items: s.items, loadouts: s.loadouts, gold: s.gold, soulShards: s.soulShards, smith: s.smith });

function walkForgeAll(slice: InventorySlice): {
  end: InventorySlice;
  plan: ForgeAllPlan;
} {
  let work = bench(slice);
  const steps: ForgeStep[] = [];
  let touchesEquipped = false;
  let applied = true;
  while (applied) {
    applied = false;
    for (const key of canonicalKeys(work.items)) {
      for (;;) {
        const cost = mergeCostFor(work, key);
        if (!cost || cost.shards > 0) break; // never auto-spend shards
        if (!canCombine(work, key).ok) break;
        if (!touchesEquipped && unitsLosingFuel(work, key).length > 0) {
          touchesEquipped = true;
        }
        work = { ...combineFold(work, key), smith: work.smith };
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

/** Rolls every step of the plan, in order, as the run goes: he learns from one
 *  failure to the next, so each roll has to see what became of the one before.
 *  A step the run will skip still takes its place, and its numbers. */
export function rollForgeAll(slice: InventorySlice, plan: ForgeAllPlan, next: () => number): ForgeOutcome[] {
  let work = bench(slice);
  return plan.steps.map((s) => {
    const outcome = rollForge(work, s.from, next);
    work = forgeFold(work, s.from, outcome);
    return outcome;
  });
}

/** Works through the plan with those outcomes (all "made" when none are given).
 *  A failure can leave a later step short of copies: that step is skipped, and
 *  a failed pair is not tried again, so it never costs more than the plan said. */
export function runForgeAll(slice: InventorySlice, outcomes: readonly ForgeOutcome[] = []): { end: InventorySlice; results: ForgeResult[] } {
  const { plan } = walkForgeAll(slice);
  let work = bench(slice);
  const results: ForgeResult[] = [];
  plan.steps.forEach((step, i) => {
    if (!canCombine(work, step.from).ok) return;
    const outcome = outcomes[i] ?? "made";
    work = forgeFold(work, step.from, outcome);
    results.push({ ...step, to: outcome === "master" ? masterKey(step.from)! : step.to, outcome });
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
    smith: end.smith,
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
