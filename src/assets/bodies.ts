// Units that are drawn from other strips than those under their own id.

import { suitOf } from "@/data/roomSecrets";
import type { ChestTier } from "@/meta/economy";
import type { Unit } from "@/types";
import { lookOf } from "@/data/promotions";
import { DRAWN_AS, getUnitDef } from "@/data/units";

/** Everything else a unit may turn into in a fight, for whoever loads pictures. */
export const OTHER_BODIES: Readonly<Record<string, readonly string[]>> = {
  abomination: ["abomination_sewn1", "abomination_sewn2", "sewn_limb_arm", "sewn_limb_hook", "sewn_limb_head", "sewn_limb_leg"],
  eclipse_warden: ["eclipse_warden_light", "eclipse_warden_dark", "eclipse_warden_both"],
  // (The dead who sing for him.)
  fallen_seraph: ["grave_chorister"],
  rune_golem: ["rune_golem_plates2", "rune_golem_plates1", "rune_golem_plates0"],
  slime: ["slime_grown"],
  lich: ["soul_jar"],
  apex_beast: ["apex_beast_rage"],
  // (Who comes back out of the hole he falls into, and what that one calls.)
  demon_king: ["demon_giant", "ash_crawler", "lost_soul", "pit_brute", "lava_spitter"],
  // (His court.)
  demon_prince: ["blood_priestess", "shield_bearer", "blood_bat", "court_jester"],
  // (What climbs out of the seal he has.)
  kings_hand: ["rift_imp"],
  // (The vault's own, and never the one in a warband.)
  archmage: ["archmage_rare"],
  // (The suits of the chests it is taken for.)
  mimic: ["mimic_gold", "mimic_arcane", "mimic_dragon"],
};
const inSuit = (suit: string | undefined): string => (suit && suit !== "silver" ? `mimic_${suit}` : "mimic");
/** Whoever might come out of these chests of a treasure room. */
export const guestBodies = (chests: readonly ChestTier[]): string[] => ["treasure_goblin", ...new Set(chests.map((t) => inSuit(suitOf(t))))];
/** Whoever the units of a warband call up on another's strips (the Engineer: a sentry of the Deep Forge). */
export const CALLED_BODIES = ["sentry"] as const;
/** Only Hard and Elite have chests like that. */
export const RICH_SUITS = ["mimic_arcane", "mimic_dragon"] as const;

/** The bosses change on Hard and Elite only, but for the Rune Golem, who loses his plates on
 *  every tier; the rares have all their moves on every one. */
const HARD_ONLY = new Set(["abomination", "eclipse_warden", "fallen_seraph"]);
export const bodiesOf = (id: string, easy: boolean): readonly string[] => (easy && HARD_ONLY.has(id) ? [] : OTHER_BODIES[id] ?? []);

/** The Sealed Vault's Archmage, or one of the pictures of him: bigger than the one that
 *  fights in a warband. */
export const isVaultMage = (u: Unit): boolean => u.defId === "archmage_double" || !!u.asBig || (u.defId === "archmage" && !!u.rare);
/** How many times the usual size it is on the field (1 for ordinary units). */
export const bigness = (u: Unit): number => (isVaultMage(u) ? 1.5 : u.bulk ?? getUnitDef(u.defId).battleScale ?? 1);

/** Whose strips its body is on: the Abomination wears what it has sewn on, and each
 *  of its pieces is a picture of its own. The Eclipse Warden comes apart into a golden and
 *  a violet one, and the last of the two is half the one, half the other. The Rune Golem
 *  goes without the plates that have burst (one that is put together again counts once it
 *  is most of one). The rares: the Slime swells with what it has taken in, the Apex Beast
 *  has red eyes while it rages (its moves are drawn once, as it is), and the vault has an
 *  Archmage of its own. The mimic is of the metal of the chest that was none. An Engineer's
 *  turrets are sentries of the Deep Forge, and a mirror image or a Mage's ghost has nothing of its own. Whoever
 *  has been promoted wears the look of the quality it fights at. */
export function bodyOf(unit: Unit): string {
  if (unit.warden?.half) return `eclipse_warden_${unit.warden.half}`;
  if (isVaultMage(unit)) return "archmage_rare";
  if (unit.defId === "mimic") return inSuit(unit.rare?.suit);
  if ((unit.rare?.grown ?? 0) >= 2) return "slime_grown";
  if (unit.rare?.rage && !unit.bossMove) return "apex_beast_rage";
  if (unit.limb) return `sewn_limb_${unit.limb}`;
  if (unit.forged) return "sentry";
  if (unit.raised) return lookOf(unit.defId, unit.raised.to);
  if (unit.defId === "mirror_image") return "archmage";
  if (DRAWN_AS[unit.defId]) return DRAWN_AS[unit.defId];
  if (unit.defId === "rune_golem" && unit.plates !== undefined && unit.plates < 2.5) return `rune_golem_plates${Math.round(unit.plates)}`;
  return unit.defId === "abomination" && unit.bossStacks > 0 ? `abomination_sewn${Math.min(2, unit.bossStacks)}` : unit.defId;
}
