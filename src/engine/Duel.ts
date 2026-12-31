// ============================================================================
// Duel - the ring of fire the Fallen Prince shuts round himself and one of the band (kits/rares/prince).
// For as long as it burns nobody else can reach him, and nobody walks in or out: whoever stands
// where it comes down is blown out of it. Healing gets in, and so do his bats.
// ============================================================================
import { demonOf } from "@/data/units";
import type { BossMove, Unit, Vec2 } from "@/types";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";
import { MARK_DEPTH } from "./BossMoves";
import { DUEL_ENDS, DUEL_R } from "./kits/rares/princeBeats";

/** Is it burning? */
export const ringOn = (mv: BossMove | undefined): boolean => !!mv && mv.id === "duel" && !!mv.caught && !mv.over && mv.t < DUEL_ENDS;
/** Behind his fire: only the one he duels gets at him. */
export const walledOff = (u: Unit, by: Unit | undefined): boolean => ringOn(u.bossMove) && by?.duels !== u.uid;
/** Whoever this one duels with, while it lasts. */
export function duelsWith(unit: Unit, byUid: Map<string, Unit>): Unit | undefined {
  const by = unit.duels ? byUid.get(unit.duels) : undefined;
  return by && by.state !== "dead" && ringOn(by.bossMove) ? by : undefined;
}

/** As near to it as anybody can get: there they wait. */
export const atTheRing = (u: Unit, by: Unit): boolean => walledOff(u, by) && Math.hypot(by.pos.x - u.bossMove!.caught!.x, (by.pos.y - u.bossMove!.caught!.y) / MARK_DEPTH) < DUEL_R + 32;

/** So much clear floor on either side of the flames. */
const INSIDE = 16;
const OUTSIDE = 20;
const FLYING = new Set(["blood_bat"]);

/** `p`, or the nearest place on the right side of the ring. */
export function sideOf(c: Vec2, p: Vec2, within: boolean): Vec2 {
  const [x, y] = [p.x - c.x, (p.y - c.y) / MARK_DEPTH];
  const far = Math.hypot(x, y);
  const r = within ? DUEL_R - INSIDE : DUEL_R + OUTSIDE;
  if (within ? far <= r : far >= r) return p;
  const [vx, vy] = far < 0.5 ? [0, 1] : [x / far, y / far];
  const to = { x: c.x + vx * r, y: c.y + vy * r * MARK_DEPTH };
  // (No floor that way: along the wall, then.)
  if (!within && (to.x < 24 || to.x > FIELD_WIDTH - 24)) return { x: Math.max(24, Math.min(FIELD_WIDTH - 24, to.x)), y: c.y + (vy < 0 ? -1 : 1) * Math.sqrt(Math.max(0, r * r - (Math.max(24, Math.min(FIELD_WIDTH - 24, to.x)) - c.x) ** 2)) * MARK_DEPTH };
  return { x: to.x, y: Math.min(FIELD_HEIGHT - 40, to.y) };
}

/** The last thing in a tick's movement. */
export function keepRing(units: readonly Unit[]): void {
  const by = units.find((u) => u.state !== "dead" && ringOn(u.bossMove));
  if (!by) return;
  const c = by.bossMove!.caught!;
  for (const u of units) {
    if (u === by || u.state === "dead" || FLYING.has(demonOf(u.defId)) || u.heldBy) continue;
    const within = u.duels === by.uid;
    if (u.thrown) {
      // (A leap in there comes down in there.)
      if (within) u.thrown.to = sideOf(c, u.thrown.to, true);
      continue;
    }
    u.pos = { ...sideOf(c, u.pos, within) };
  }
}
