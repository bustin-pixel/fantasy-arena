// ============================================================================
// What the Forge tells you before you pay: the chance it fails with this smith,
// what a failure costs, and what Starmetal does about it.
// ============================================================================

import type { SmithAct } from "./act";
import { amount } from "@/components/pixel/page";
import { nextItemKey, parseItemKey, QUALITY_LABEL } from "@/data/items";
import { cameOut, crackOneIn, feeLost, forgeRisk, takesStarmetal, type ForgeAllPlan, type ForgeOutcome } from "@/meta/blacksmith";
import { mergeCostFor, type InventorySlice } from "@/meta/inventory";

export const percent = (p: number): string => `${Math.round(p * 100)}%`;
const ONE_IN: Record<number, string> = { 4: "four", 6: "six", 8: "eight" };

export interface Odds {
  /** 0..1 */
  chance: number;
  text: string;
}
/** The odds for forging two `key` copies, or null when it is fully upgraded. */
export function forgeOdds(slice: InventorySlice, key: string, starmetal: boolean): Odds | null {
  if (!nextItemKey(key)) return null;
  const chance = forgeRisk(slice, key, starmetal);
  if (slice.guides?.forgeGift === key) return { chance, text: "This first one can't fail." };
  if (chance === 0) return { chance, text: starmetal && takesStarmetal(key) ? "With Starmetal it can't fail." : parseItemKey(nextItemKey(key)!)!.quality === "uncommon" ? "He never fails at Uncommon work." : "He can't fail this one." };
  const { quality, star } = parseItemKey(key)!;
  const n = crackOneIn(slice, key);
  const cracks = n > 0
    ? `One failure in ${ONE_IN[n]} cracks a copy, and it drops a step.`
    : quality === "legendary"
      ? "Legendary pieces never crack."
      : quality === "epic" && star === 3
        ? "Hardened: it can't crack."
        : "Both copies are safe.";
  return { chance, text: `Fails ${percent(chance)} of the time, and ${lossWords(slice, key)}. ${cracks}` };
}

/** What a failure costs. */
function lossWords(slice: InventorySlice, key: string): string {
  const cost = mergeCostFor(slice, key)!;
  const lost = feeLost(slice, key);
  if (cost.shards > 0) {
    const gold = cost.gold === 0 ? "" : lost.gold === cost.gold ? ` and all ${amount(cost.gold)} gold` : ` and ${amount(lost.gold)} of the ${amount(cost.gold)} gold`;
    return `${amount(lost.shards)} of the ${amount(cost.shards)} shards${gold} are lost`;
  }
  return lost.gold === cost.gold ? "the fee is lost" : `${amount(lost.gold)} of the ${amount(cost.gold)} gold is lost`;
}

/** What a Forge All is in for. */
export function runOdds(slice: InventorySlice, plan: ForgeAllPlan): string {
  // One step of each quality will do: with this smith they all have the same odds.
  const one = new Map(plan.steps.map((s) => [parseItemKey(s.to)!.quality, s.from]));
  const each = (["uncommon", "rare", "epic"] as const).flatMap((q) => {
    const chance = one.has(q) ? forgeRisk(slice, one.get(q)!) : 0;
    return chance > 0 ? [`${QUALITY_LABEL[q]} ${percent(chance)}`] : [];
  });
  return each.length ? `Chance to fail: ${each.join(", ")}. A failed pair costs its fee and isn't tried again.` : "";
}

/** How a finished job came out, in words. */
export function resultOf(act: SmithAct): string {
  if (act.kind === "salvage") return "";
  if (act.tally) {
    const { made, master, spare, failed, cracked } = act.tally;
    return [
      `${made} made`, master ? `${master} of them a masterwork` : "", spare ? `${spare} cop${spare === 1 ? "y" : "ies"} left over` : "",
      failed ? `${failed} failed` : "", cracked ? `${cracked} failed and cracked a copy` : "",
    ].filter(Boolean).join(", ") + ".";
  }
  const said: Partial<Record<ForgeOutcome, string>> = {
    failed: "The forge failed. Both copies are safe.",
    cracked: "The forge failed, and one copy cracked. It drops a step.",
    master: "A masterwork, two steps better.",
    spare: "One of the two copies is left over.",
  };
  const how = act.outcome ?? "made";
  if (!cameOut(how)) return said[how]!;
  const it = act.toKey ? parseItemKey(act.toKey) : null;
  if (!it) return "";
  const extra = said[how] ?? (act.fine ? `${act.fine === (act.count ?? 1) && act.fine === 1 ? "It" : act.fine} came out Rare.` : "");
  return `${act.mend ? "Mended" : "Made"}: ${it.line.name}, ${QUALITY_LABEL[it.quality]} ${it.star} star${it.star > 1 ? "s" : ""}${(act.count ?? 1) > 1 ? `, \u00d7${act.count}` : ""}.${extra ? ` ${extra}` : ""}`;
}
