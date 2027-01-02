// What promoted units have in common: a move with a cast bar of its own on the one cast bar
// there is, and a piece of floor that belongs to them for a while (Blizzard, Thundercloud,
// Toxic Cloud, Holy Ground). Whoever laid it carries it: it goes out when they fall.
import type { KitCtx } from "./UnitKit";
import type { AbilityId, Patch, Unit, Vec2 } from "@/types";
import { ABILITIES } from "@/data/abilities";
import { learned } from "@/data/promotions";
import { secToTicks } from "@/utils/constants";
import { abilityCastTimeTicks } from "../AbilitySystem";
import { inMark } from "../BossMoves";
import { rankedTicks } from "../Growth";
import { isIncapacitated, isSilenced } from "../StatusEffectSystem";

/** The Legendary move `what`, from the first moment of its cast on: true while the unit is at it. Whoever is stunned out of
 *  it begins again. Not before `first` seconds of the fight. */
export function ownCast(unit: Unit, what: AbilityId, first: number, wants: () => boolean, done: () => void): boolean {
  const { raised } = unit;
  if (!raised || unit.state === "dead") return false;
  if (raised.casts === what && unit.castTicks > 0) {
    unit.state = "casting";
    if (--unit.castTicks > 0) return true;
    raised.casts = undefined;
    unit.castTicksMax = 0;
    raised.waits.legendary = rankedTicks(unit, ABILITIES[what].cooldown);
    done();
    return true;
  }
  if (raised.casts === what) raised.casts = undefined;
  if (!learned(unit, what)) return false;
  raised.waits.legendary ??= secToTicks(first);
  if (unit.castTicks > 0 || raised.waits.legendary || isIncapacitated(unit) || isSilenced(unit) || !wants()) return false;
  raised.casts = what;
  unit.castTicks = unit.castTicksMax = abilityCastTimeTicks(what);
  unit.castTargetUid = null;
  unit.state = "casting";
  return true;
}

export const lay = (unit: Unit, kind: Patch["kind"], at: Vec2, r: number, sec: number): void => {
  unit.raised!.patch = { kind, x: at.x, y: at.y, r, left: secToTicks(sec), all: secToTicks(sec) };
};
export const onPatch = (p: Patch, u: Unit): boolean => u.state !== "dead" && inMark({ pos: p, r: p.r }, u.pos);

/** One tick of it. `each` comes every `every` ticks (the first after as many), `ends` with the last one. */
export function stepPatch(unit: Unit, ctx: KitCtx, every: number, each: (p: Patch, foes: Unit[]) => void, ends?: (p: Patch, foes: Unit[]) => void): void {
  const p = unit.raised?.patch;
  if (!p) return;
  p.left--;
  const foes = ctx.enemies.filter((e) => onPatch(p, e));
  if ((p.all - p.left) % every === 0) each(p, foes);
  if (p.left > 0) return;
  ends?.(p, foes);
  unit.raised!.patch = undefined;
}
