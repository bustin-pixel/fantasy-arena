// A job for the smith to act out: what went in, what came out, how many.

import type { ForgeOutcome } from "@/meta/blacksmith";
import type { InventorySlice } from "@/meta/inventory";

export type SmithActKind = "craft" | "montage" | "salvage" | "commission";

export interface SmithAct {
  /** Bump to trigger; a new nonce preempts a running sequence. */
  nonce: number;
  kind: SmithActKind;
  /** craft: the fuel key (two icons slide in); salvage: the melted key. */
  fromKey?: string;
  /** craft/commission: the result key that rises glowing. */
  toKey?: string;
  /** montage: total merges. commission:
   *  how many were made. */
  count?: number;
  /** craft: quality crossed — bigger, gold-tinted finish. */
  qualityUp?: boolean;
  /** craft: how it came out. Absent = made. */
  outcome?: ForgeOutcome;
  /** craft: a lump of Starmetal went in with the copies. */
  starmetal?: boolean;
  /** montage: the pieces to show at the anvil (what was made,
   *  or the copies that failed), how each came out, and the whole run's count.
   *  craft / commission: the racks as they stood, so they keep the outcome
   *  quiet until he has finished. */
  pieces?: string[];
  outcomes?: ForgeOutcome[];
  tally?: Record<ForgeOutcome, number>;
  before?: Pick<InventorySlice, "items" | "loadouts">;
}
