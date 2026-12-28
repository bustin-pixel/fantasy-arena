// A job for the smith to act out: what went in, what came out, how many.

import type { ForgeOutcome } from "@/meta/blacksmith";
import type { InventorySlice } from "@/meta/inventory";

export type SmithActKind = "craft" | "montage" | "salvage" | "commission";

/** How a Forge All went. `made` counts every piece that came of it, the masterworks
 *  and the ones with a copy to spare among them. */
export type Tally = Record<ForgeOutcome, number>;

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
  /** craft: one cracked copy being mended, not two made into one. */
  mend?: boolean;
  /** commission: how many of them came out better than ordered, and as what. */
  fine?: number;
  fineKey?: string;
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
  tally?: Tally;
  before?: Pick<InventorySlice, "items" | "loadouts">;
}
