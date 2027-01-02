// ============================================================================
// Who has two attacks and mixes them at random. Asked for on 2026-12-28 for the
// Cleric: his second one should come "randomly, not one after the other". So it
// turns up now and again, about every third attack and after a different number of
// ordinary ones each time, and never twice in a row.
//
// Presentation only: the fight is the same whichever he shows. Nothing is rolled
// here: each attack has a number that follows from who he is, where he first stood
// and which attack it is, so a replay shows the same fight picture for picture.
// ============================================================================
import type { Unit } from "@/types";
import type { Turn } from "@/engine/MysticShots";
import { isWide } from "@/engine/kits/ogre";
import { learned } from "@/data/promotions";

const AT_RANDOM: ReadonlySet<string> = new Set(["healer", "visage_cleric"]);

/** An own number for every fighter, made the first time it is drawn. */
const own = new WeakMap<Unit, number>();
function numberOf(u: Unit): number {
  let n = own.get(u);
  if (n === undefined) {
    n = 2166136261;
    for (const c of `${u.uid}:${Math.round(u.pos.x)}:${Math.round(u.pos.y)}`) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
    own.set(u, n);
  }
  return n;
}

/** Attack `n` of somebody, on a scale without rhyme or reason. */
function roll(who: number, n: number): number {
  let t = (who + Math.imul(n, 0x6d2b79f5)) | 0;
  t = Math.imul(t ^ (t >>> 15), 1 | t);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return (t ^ (t >>> 14)) >>> 0;
}

/** Is attack `n` (the first is 1) the second kind? When its number tops both its neighbours': one in
 *  three does, and never two side by side. */
export const isSecond = (who: number, n: number): boolean => n > 0 && roll(who, n) > roll(who, n - 1) && roll(who, n) >= roll(who, n + 1);

/** Null for everybody else: they take their attacks in turn. */
export function mixedTurn(u: Unit): Turn | null {
  // The Knight's rush ends in a blow with his shield, his second attack; then in turn again.
  if (u.raised?.slam === u.attackCount) return { landed: 1, next: u.attackCount % 2 };
  // An Ogre that has the Wide Swing: that is his second attack, and he strikes with it when it is one.
  if (learned(u, "wide_swing")) return { landed: isWide(u, u.attackCount) ? 1 : 0, next: isWide(u, u.attackCount + 1) ? 1 : 0 };
  // (On a Killing Spree every hop is a blow: a stab, a cut, a stab.)
  if (u.spreeTicks > 0) return { landed: (u.spreeIndex + 1) % 2, next: u.spreeIndex % 2 };
  if (!AT_RANDOM.has(u.defId)) return null;
  const who = numberOf(u);
  return { landed: isSecond(who, u.attackCount) ? 1 : 0, next: isSecond(who, u.attackCount + 1) ? 1 : 0 };
}
