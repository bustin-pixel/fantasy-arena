// ============================================================================
// Turned — somebody the Fallen King has whispered to (kits/demonKing): its eyes are red,
// and for a while it goes for its own.
//
//   • It walks to whoever of its friends is nearest and strikes with its plain weapon. It
//     casts nothing, and it does not dodge what is on the floor.
//   • Nobody goes for IT: its friends cannot, the King's own have no need to.
//   • It ends when its time is up, when it is tapped awake (engine/Taps), when the King
//     falls, or when there is no friend left to go for.
//
// It stays on its own team all the time, so who has lost, and who is whose, never changes.
// ============================================================================
import type { Unit } from "@/types";
import { dist } from "@/utils/math";
import { isAirborne } from "./BossMoves";

/** Whom it can go for: not what was only called up, as long as there is anybody else. */
export function itsOwn(unit: Unit, alive: readonly Unit[]): Unit[] {
  return alive.filter((e) => e !== unit && e.team === unit.team && e.state !== "dead" && !e.turned && !e.heldBy && !e.growth && !isAirborne(e));
}

/** One tick of it: who it goes for, or nobody, and then it is awake. */
export function stepTurned(unit: Unit, alive: readonly Unit[], byUid: Map<string, Unit>): Unit | null {
  const it = unit.turned!;
  const own = itsOwn(unit, alive);
  const by = byUid.get(it.by);
  if (++it.t > it.ticks || !by || by.state === "dead" || own.length === 0) {
    unit.turned = undefined;
    unit.targetUid = null;
    return null;
  }
  const now = own.find((e) => e.uid === unit.targetUid);
  // It sees one of them through, unless that one gets well away.
  const next = [...own].sort((a, b) => dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
  const foe = now && dist(unit.pos, now.pos) < dist(unit.pos, next.pos) + 60 ? now : next;
  unit.targetUid = foe.uid;
  return foe;
}
