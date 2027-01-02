// ============================================================================
// Rift — the hole the Fallen King falls into and the Chained Giant stands in. The floor is
// gone from there up: his half of the fight is in front of its nearer edge.
//
//   • `opens` is stamped on the King as he dies (kits/demonKing), in his own room only.
//     From then on it is a FloorMark like lava that stays (BossMoves.marksOf): the band backs
//     away from it while he kneels, and nobody walks into it afterwards.
//   • Once the Giant is up, nobody of the band is behind the edge, whatever threw, blinked
//     or pushed him there (`keepOut`, last thing in a tick's movement).
// ============================================================================
import type { Box, FloorMark, Unit, Vec2 } from "@/types";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";

/** The middle of its nearer edge: there he is (`KING_Y` and 44 px, engine/Arrivals). */
export const GIANT_POS: Vec2 = { x: FIELD_WIDTH / 2, y: 276 };
/** The highest up the room anybody of the band can stand. */
export const EDGE_Y = 306;
/** So far they back away while the King goes down. */
const BACK_TO = 396;
/** Nobody walks past him on his way out: round him. */
const ROUND = 104;
/** (Its corners are off the screen; `round` is the most anybody can keep clear of an edge.) */
const FLOOR: Box = { x0: -200, y0: EDGE_Y, x1: FIELD_WIDTH + 200, y1: FIELD_HEIGHT + 200, round: 60 };

/** Until he is up they keep well back from it: his hands come down on the floor in front. */
const BACK: Box = { ...FLOOR, y0: BACK_TO - 24 };

/** Is `p` somewhere on his body, as he stands there? */
export const onHim = (u: Unit, p: Vec2): boolean => Math.abs(p.x - u.pos.x) < 150 && p.y > u.pos.y - 170 && p.y < EDGE_Y;
export const isGiant = (u: Unit): boolean => u.defId === "demon_giant";

export function riftMark(by: Unit, units: readonly Unit[]): FloorMark {
  return { kind: "rift", pos: { x: by.pos.x, y: by.pos.y }, r: 0, but: units.some(isGiant) ? FLOOR : BACK, stays: true, at: 0, key: `${by.uid}:rift`, ownerUid: by.uid, team: by.team, t: 0, notice: 0 };
}

/** Back from the edge; from behind the King, round him by the nearer side. */
export function backFrom(m: FloorMark, p: Vec2): Vec2 {
  const off = p.x - m.pos.x;
  const x = p.y < m.pos.y && Math.abs(off) < ROUND ? m.pos.x + (off < 0 ? -ROUND : ROUND) : p.x;
  return { x: Math.min(FIELD_WIDTH - 40, Math.max(40, x)), y: BACK_TO };
}

export function keepOut(units: readonly Unit[]): void {
  if (!units.some((u) => isGiant(u) && u.state !== "dead")) return;
  for (const u of units) if (u.team === "player" && u.state !== "dead" && !u.heldBy && !u.thrown && u.pos.y < EDGE_Y) u.pos.y = EDGE_Y;
}
