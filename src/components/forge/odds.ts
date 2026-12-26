// ============================================================================
// What the Forge tells you before you pay: the chance it fails, what a failure
// costs, and what Starmetal does about it. Both looks of the Forge say it with
// these words.
// ============================================================================

import type { SmithAct } from "@/components/BlacksmithScene";
import { nextItemKey, parseItemKey } from "@/data/items";
import { RARITIES } from "@/data/rarities";
import { canBreak, forgeRisk, takesStarmetal, type ForgeAllPlan, type ForgeOutcome } from "@/meta/blacksmith";
import { FORGE_FAIL_CHANCE } from "@/meta/economy";
import type { InventorySlice } from "@/meta/inventory";

export const percent = (p: number): string => `${Math.round(p * 100)}%`;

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
  if (chance === 0) return { chance, text: "With Starmetal it can't fail." };
  const breaks = canBreak(key)
    ? "One failure in four breaks a copy too."
    : takesStarmetal(key) && parseItemKey(key)!.quality === "epic"
      ? "Hardened: it can't break."
      : "Legendary pieces never break.";
  return { chance, text: `Fails ${percent(chance)} of the time, and the fee is lost. ${breaks}` };
}

/** What a Forge All is in for. */
export function runOdds(plan: ForgeAllPlan): string {
  const made = new Set(plan.steps.map((s) => parseItemKey(s.to)!.quality));
  const each = (["rare", "epic"] as const).filter((q) => made.has(q)).map((q) => `${RARITIES[q].label} work fails ${percent(FORGE_FAIL_CHANCE[q])} of the time`);
  return each.length ? `${each.join(", ")}. A failed pair costs its fee and isn't tried again.` : "";
}

/** How a finished job came out, in words. */
export function resultOf(act: SmithAct): string {
  if (act.kind === "salvage") return "";
  if (act.tally) {
    const { made, failed, broke } = act.tally;
    return [`${made} made`, failed ? `${failed} failed` : "", broke ? `${broke} failed and broke a copy` : ""].filter(Boolean).join(", ") + ".";
  }
  const said: Record<ForgeOutcome, string> = {
    made: "",
    failed: "The forge failed. Both copies are safe.",
    broke: "The forge failed, and one copy broke.",
  };
  const how = act.outcome ?? "made";
  if (how !== "made") return said[how];
  const it = act.toKey ? parseItemKey(act.toKey) : null;
  return it ? `Made: ${it.line.name}, ${RARITIES[it.quality].label} ${it.star} star${it.star > 1 ? "s" : ""}${(act.count ?? 1) > 1 ? `, \u00d7${act.count}` : ""}.` : "";
}
