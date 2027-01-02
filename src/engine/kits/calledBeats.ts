// Whom a Warlock's rift may let out, how many of them at once, and how long they take
// (kits/calledDemons; drawn by engine/GateFx, heard in audio/sfx).
import type { Unit, Vec2 } from "@/types";
import { CALLED_DEMONS } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp } from "@/utils/math";

/** The small ones come as a pack: one hound or one bat alone would be a poor answer. */
export const CALLS: Readonly<Record<string, number>> = {
  pact_hound: 2, pact_imp: 3, pact_fiend: 1, pact_crawler: 2, pact_soul: 3, pact_brute: 1,
  pact_spitter: 1, pact_priestess: 1, pact_bearer: 2, pact_bat: 3, pact_jester: 1,
};
/** Shoulder to shoulder: so far to either side of the middle of the rift, by how many there are. */
export const ABREAST: Readonly<Record<number, readonly number[]>> = { 1: [0], 2: [-20, 20], 3: [0, -26, 26] };
/** …and one after the other. */
export const APART_TICKS = 5;

/** Till it has climbed out. The brute hauls himself up on his fists. */
const BRUTE_TICKS = secToTicks(1.55);
const TICKS = secToTicks(1.2);
export const climbTicks = (defId: string): number => (defId === "pact_brute" ? BRUTE_TICKS : TICKS);
export const LAST_CLIMB = Math.max(...Object.keys(CALLED_DEMONS).map((id) => climbTicks(id) + ((CALLS[id] ?? 1) - 1) * APART_TICKS));

/** What a burning floor does to a foe every half a second, in blows of the Lava Spitter that lit it. (To us
 *  it does a part of our life; a boss has far too much of that.) */
export const CALLED_FIRE = 0.35;

// --- where it opens, and over which side of it they come -----------------------------------------
// They look at the foe from the first moment (the user, 2026-12-30: no turning round when they are
// summoned). So the rift lies between the Warlock and the foe, and they come out over its far side;
// and where a foe is too near for that, it opens beside him.

/** Half as wide and half as deep as it is (sprite pixels, which are about as big as the field's). */
export const [RIFT_X, RIFT_Y] = [46, 18];
/** The eight ways, as the pictures count them: 0 is towards us, then round over our right. */
const H = Math.SQRT1_2;
const WAY: readonly Vec2[] = [{ x: 0, y: 1 }, { x: H, y: H }, { x: 1, y: 0 }, { x: H, y: -H }, { x: 0, y: -1 }, { x: -H, y: -H }, { x: -1, y: 0 }, { x: -H, y: H }];
/** Steeper than this it is no longer a slant (the cotangent of an eighth of a half turn). */
const STEEP = 1 + Math.SQRT2;
/** Which of them that is. (Without an angle in it, so it is the same on every machine.) */
export function wayTo(dx: number, dy: number): number {
  const [ax, ay] = [Math.abs(dx), Math.abs(dy)];
  if (ay >= ax * STEEP) return dy < 0 ? 4 : 0;
  if (ax >= ay * STEEP) return dx < 0 ? 6 : 2;
  return dy > 0 ? (dx > 0 ? 1 : 7) : dx > 0 ? 3 : 5;
}
/** The middle of the rift from him, for each way. Upwards it has to clear his own head. */
const FROM_HIM: readonly Vec2[] = [{ x: 0, y: 50 }, { x: 60, y: 40 }, { x: 74, y: 0 }, { x: 64, y: -64 }, { x: 0, y: -98 }, { x: -64, y: -64 }, { x: -74, y: 0 }, { x: -60, y: 40 }];

/** Where whoever comes out looking that way stands in the end, from the middle of the rift. */
export function standsFrom(defId: string, dir: number, side: number): Vec2 {
  const w = WAY[dir];
  // The brute's own hole lies behind him; a crawler lies with its belly on the edge; the others land beyond it.
  const reach = defId === "pact_brute" ? { x: 33, y: RIFT_Y, on: 10 } : defId === "pact_crawler" ? { x: RIFT_X, y: RIFT_Y, on: 10 } : { x: RIFT_X + 8, y: RIFT_Y + 8, on: 2 };
  return { x: w.x * reach.x + w.y * side, y: w.y * reach.y + reach.on - w.x * side };
}
/** So far beside the way it looks a foe is still ahead of it: a little more than half way to the next of the eight. */
const AHEAD = Math.cos((40 * Math.PI) / 180);
export function isAhead(from: Vec2, looks: number, p: Vec2): boolean {
  const [dx, dy, w] = [p.x - from.x, p.y - from.y, WAY[looks]];
  return dx * w.x + dy * w.y >= AHEAD * Math.sqrt(dx * dx + dy * dy);
}
const CLIMBS_OVER: ReadonlySet<string> = new Set(["pact_brute", "pact_crawler"]);
/** Shoulder to shoulder with whoever it goes for. */
const ROOM = 64;
const far = (a: Vec2, b: Vec2): number => Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2);
/** The nearest of them; of two as near, the one that was there first. */
export const nearestTo = (p: Vec2, foes: readonly Unit[]): Unit | undefined => {
  let best: Unit | undefined;
  for (const e of foes) if (e.state !== "dead" && (!best || far(e.pos, p) < far(best.pos, p) || (far(e.pos, p) === far(best.pos, p) && e.uid < best.uid))) best = e;
  return best;
};

/** The middle of the rift. `home`: where the foes come from, as long as nobody is there. */
export function riftFor(him: Vec2, foes: readonly Unit[], home: 1 | -1): Vec2 {
  const foe = nearestTo(him, foes);
  const to = foe ? wayTo(foe.pos.x - him.x, foe.pos.y - him.y) : home > 0 ? 0 : 4;
  let best = { cost: Infinity, at: him };
  FROM_HIM.forEach((o, i) => {
    const at = { x: clamp(him.x + o.x, 52, FIELD_WIDTH - 52), y: clamp(him.y + o.y, 118, FIELD_HEIGHT - 78) };
    // As little beside the way to the foe as may be, with room for them to stand before it, and not under his own feet.
    const off = Math.min((i - to + 8) % 8, (to - i + 8) % 8);
    const s = foe ? standsFrom("", wayTo(foe.pos.x - at.x, foe.pos.y - at.y), 0) : { x: 0, y: 0 };
    const short = foe ? Math.max(0, ROOM + far(s, { x: 0, y: 0 }) - far(at, foe.pos)) : 0;
    const pushed = far(at, { x: him.x + o.x, y: him.y + o.y });
    const crowds = foe ? Math.max(0, ROOM - far(comesOut("", at, 0, foe.pos, home).pos, him)) : 0;
    const cost = off * 24 + short * 2 + pushed * 3 + crowds * 2;
    if (cost < best.cost) best = { cost, at };
  });
  return best.at;
}

/** Where one of them comes to stand, and which way it looks from the first moment. */
export function comesOut(defId: string, rift: Vec2, side: number, foe: Vec2 | undefined, home: 1 | -1): { pos: Vec2; over: number; looks: number } {
  const dir = foe ? wayTo(foe.x - rift.x, foe.y - rift.y) : home > 0 ? 0 : 4;
  const s = standsFrom(defId, dir, side);
  // With the foe that near, it lands short of it: at the worst right where it came up.
  const reach = far(s, { x: 0, y: 0 });
  const k = foe && !CLIMBS_OVER.has(defId) ? clamp((far(rift, foe) - ROOM) / reach, 0, 1) : 1;
  const w = WAY[dir];
  const mid = { x: s.x - w.y * side, y: s.y + w.x * side };
  const pos = { x: clamp(rift.x + mid.x * k + w.y * side, 24, FIELD_WIDTH - 24), y: clamp(rift.y + mid.y * k - w.x * side, 60, FIELD_HEIGHT - 40) };
  // (Whoever hauls itself over the edge looks that way; the others at the foe, each from where it lands.)
  return { pos, over: dir, looks: foe && !CLIMBS_OVER.has(defId) ? wayTo(foe.x - pos.x, foe.y - pos.y) : dir };
}
