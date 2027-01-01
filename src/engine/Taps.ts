// ============================================================================
// Taps — what the player's finger does in a fight with a boss, a rare or the mimic.
//
//   Break free   Whoever is held can be tapped loose: a ring round it fills with
//                every tap, and when it is full it is out (`gripOn` says of what):
//                  held   in somebody's hand, jaws, belly, chains or cage: the holder
//                         loses his grip (his kit's `tornFree`)
//                  tied   by roots that drink from it, though it can walk: the same
//                  stuck  stunned, snared or a sheep by a boss's or a rare's doing, for
//                         longer than a moment (`taps` on the effect): it shakes that off
//                  turned the Fallen King has whispered to it: it wakes
//   Leap clear   Whoever stands in floor that is about to be hit jumps out of it at
//                a tap. It would walk out by itself too, but on Hard and Elite it is
//                slower to notice (NOTICE in engine/BossMoves). Whoever wears his burning mark
//                carries it off, away from the others.
//   Block        Whoever the King's Hand is about to stab from behind turns round at a tap.
//   Shut         The rift out of the ninth seal: ten taps on the rift itself, and it is shut.
//                (The one unit on the other side that can be tapped: whoever holds it open.)
//
// A tap is an input like the commander's spell: MatchController.tapUnit logs it with
// its tick and stepSimulation takes it at the top of the next one (takeTaps). Same
// seed and same taps, same fight. `tapUse` is asked by the fight, the screen and the
// drawing alike, so whatever shows a ring can be tapped.
//
// A new boss: his marks can be leapt out of as they are. A kit that takes hold of somebody
// needs a `tornFree`; a stun of his of a second or more gets `taps: true`, and lasts two
// seconds at least, or there is no time for eight of them.
// ============================================================================

import type { FloorMark, Unit, Vec2 } from "@/types";
import { CALLED_DEMONS } from "@/data/units";
import { carryClear, hasMoves, leapClear, leapTo, marksOf, stillHeld, stillTied, threatTo } from "./BossMoves";
import { getKit, type KitCtx } from "./kits/UnitKit";
import { RIFT_TAPS } from "./kits/rares/handBeats";
import { openRift, stabs, tapsRiftShut } from "./kits/rares/kingsHand";
import { isIncapacitated, isSnared } from "./StatusEffectSystem";

/** (Twelve under Iron Grip: engine/Twists.) */
export const TAPS_TO_FREE = 8;

export type TapUse = "free" | "leap" | "block" | "shut";
export interface TapInput {
  tick: number;
  uid: string;
}

export type Grip = { kind: "held" | "tied"; by: Unit } | { kind: "stuck" | "turned" };
/** How many taps it takes to get this one loose: `need`, but for the Fallen Prince's "Kneel!" and
 *  the chains of the King's Hand. */
export const tapsFor = (unit: Unit, need: number): number => (unit.effects.some((e) => e.once) ? 1 : Math.max(need, ...unit.effects.map((e) => e.need ?? 0)));
/** What eight taps would pull it out of. */
export function gripOn(unit: Unit, byUid: Map<string, Unit>): Grip | null {
  const by = stillHeld(unit, byUid) ? byUid.get(unit.heldBy!) : undefined;
  if (by) return getKit(by.defId)?.tornFree ? { kind: "held", by } : null;
  if (stillTied(unit, byUid)) return { kind: "tied", by: byUid.get(unit.tiedTo!)! };
  if (unit.turned) return { kind: "turned" };
  return !unit.thrown && unit.effects.some((e) => e.taps) ? { kind: "stuck" } : null;
}

/** (A rival Warlock's demons are no boss: against them there are no taps, as there are none against ours.) */
const called = (by: Unit | undefined): boolean => !!by && !!CALLED_DEMONS[by.defId];

/** What a tap on this one would do just now. */
export function tapUse(unit: Unit, marks: readonly FloorMark[], byUid: Map<string, Unit>): TapUse | null {
  if (unit.state === "dead") return null;
  if (unit.team !== "player") return openRift(unit) ? "shut" : null;
  const grip = gripOn(unit, byUid);
  if (grip) return "by" in grip && called(grip.by) ? null : "free";
  if (unit.heldBy || unit.thrown || unit.spreeTicks > 0 || isIncapacitated(unit)) return null;
  for (const by of byUid.values()) if (stabs(by) === unit.uid) return "block";
  if (unit.chargeTicks > 0 || isSnared(unit)) return null;
  if (unit.branded) return unit.branded.ran ? null : "leap";
  return threatTo(unit, marks.filter((m) => !called(byUid.get(m.ownerUid))), true) ? "leap" : null;
}

/** `at`: where to tap, if not on the unit itself; `need`: how often, if more than once. */
export interface Tappable {
  unit: Unit;
  use: TapUse;
  at?: Vec2;
  need?: number;
}
/** Everybody a tap would do something for. */
export function tappable(units: readonly Unit[]): Tappable[] {
  // (Asked every frame: most of the time nobody has hold of anybody, and nothing is marked.)
  const marks = marksOf(units);
  if (marks.length === 0 && !units.some((u) => u.heldBy || u.tiedTo || u.turned || u.effects.some((e) => e.taps) || stabs(u) || openRift(u))) return [];
  const byUid = new Map(units.map((u) => [u.uid, u]));
  return units.flatMap((unit): Tappable[] => {
    const use = tapUse(unit, marks, byUid);
    if (use === "shut") return [{ unit, use, at: openRift(unit)!, need: RIFT_TAPS }];
    return use ? [{ unit, use, ...(use === "free" && { need: tapsFor(unit, TAPS_TO_FREE) }) }] : [];
  });
}

/** Is this a fight with taps in it? As long as he stands who can be tapped away from, a
 *  quick tap is for that and nothing else: the screen opens a unit's card at a long press. */
export const tapFight = (units: readonly Unit[]): boolean => units.some((u) => u.team === "enemy" && u.state !== "dead" && hasMoves(u) && !called(u));

/** The taps since the last tick, in the order they came. */
export function takeTaps(uids: readonly string[], units: readonly Unit[], byUid: Map<string, Unit>, ctxOf: (u: Unit) => KitCtx, need = TAPS_TO_FREE, saved: (u: Unit) => void = () => {}): void {
  for (const uid of uids) {
    const unit = byUid.get(uid);
    if (!unit) continue;
    const marks = marksOf(units);
    const use = tapUse(unit, marks, byUid);
    if (use === "leap" || use === "block") saved(unit);
    if (use === "leap" && unit.branded) carryClear(unit, units, marks);
    else if (use === "leap") leapClear(unit, threatTo(unit, marks, true)!, marks, units);
    if (use === "block") {
      const by = units.find((u) => stabs(u) === unit.uid)!;
      by.bossMove!.parried = true;
    }
    if (use === "shut") {
      unit.struggle ??= { taps: 0, need: RIFT_TAPS };
      if (++unit.struggle.taps >= unit.struggle.need) tapsRiftShut(unit);
    }
    if (use !== "free") continue;
    unit.struggle ??= { taps: 0, need: tapsFor(unit, need) };
    if (++unit.struggle.taps < unit.struggle.need) continue;
    unit.struggle = undefined;
    const grip = gripOn(unit, byUid)!;
    const by = grip.kind === "held" || grip.kind === "tied" ? grip.by : unit;
    ctxOf(by).spawnFloatingText(unit, "Free!", "heal");
    saved(unit);
    if (by !== unit) getKit(by.defId)!.tornFree!(by, unit, ctxOf(by));
    unit.tiedTo = undefined;
    if (unit.turned) {
      unit.turned = undefined;
      unit.targetUid = null;
    }
    // (Whoever is stunned as well by the one who had him is out of that too.)
    unit.effects = unit.effects.filter((e) => !e.taps);
    // Where it stands, unless it was pulled out of somewhere: a hop, and it is itself again.
    if (!unit.thrown) leapTo(unit, { x: unit.pos.x, y: unit.pos.y });
  }
}
