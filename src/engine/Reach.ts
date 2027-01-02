// ============================================================================
// How near two foes stand, and from how far a blow lands. Every unit takes up a
// circle of 32 px, which fits the pixel units one above the other: they are some
// 65 px tall. But they are only a third of that across, and a weapon reaches about
// 45 px, so side by side they fought with a gap between them and struck the air
// (the user, 2026-12-28). So between foes a step sideways counts for more than one
// up or down: 64 "apart" is still where two bodies touch, 80 where a blow lands.
// ============================================================================
import { demonOf, standsFirm } from "@/data/units";
import type { Unit, Vec2 } from "@/types";
import { dist } from "@/utils/math";

/** Longer than they are broad. */
const LONG = new Set(["boar", "wolf", "dire_wolf", "razorback", "grizzly", "thornbeast", "giant_rat", "hellhound", "ash_crawler"]);
/** The room a boss or rare takes up, from its middle to its side, measured on the picture so that whoever fights it
 *  stands at its edge and not on its belly, its arm or its head (the user, 2026-12-28). The slimmer ones: `SLIM`. */
const ROOM: Record<string, number> = {
  bloater: 53,
  dire_alpha: 66,
  rune_golem: 48,
  forge_golem: 39,
  bandit_king: 47,
  demon_king: 52,
  demon_giant: 130, // from hand to hand
  slime: 46,
  apex_beast: 58,
  demon_prince: 32,
  kings_hand: 30,
};
const SLIM = 34;
/** One of the Fallen Prince's own with the burning crown on: twice as broad as it was. */
const CHAMPION = 64;
/** Half the room its body takes up from side to side. */
function half(u: Unit): number {
  const who = demonOf(u.defId);
  if (who === "pit_brute") return 44;
  if (standsFirm(u)) return ROOM[u.defId] ?? SLIM;
  if (u.crowned) return CHAMPION;
  return u.transformed || LONG.has(who) ? 28 : 22;
}
/** How much more a step sideways counts between these two. Friends leave each other room to be seen. */
export const sideways = (a: Unit, b: Unit): number => (a.team === b.team ? 1 : (a.radius + b.radius) / (half(a) + half(b)));

/** How far apart two bodies are, where 64 is touching. */
export const bodyDist = (a: Unit, b: Unit): number => Math.hypot((b.pos.x - a.pos.x) * sideways(a, b), b.pos.y - a.pos.y);
/** The same for a blow; an arrow flies as far one way as the other. */
export const strikeDist = (u: Unit, target: Unit): number => (u.range > 80 ? dist(u.pos, target.pos) : bodyDist(u, target));
/** How many px along `v` (length 1) make `far` of `bodyDist`. */
export const along = (a: Unit, b: Unit, v: Vec2, far: number): number => far / Math.hypot(v.x * sideways(a, b), v.y);
