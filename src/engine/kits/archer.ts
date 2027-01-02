// Archer (defId "archer") — a ranged kiter.
//   Pinning Arrow (Rare) — every fourth arrow slows whoever it hits.
//   Steady Aim (Epic) — each arrow into the same foe hits a tenth harder than the one
//                 before, up to half again as hard.
//   Falcon (Legendary) — a falcon circles over the field and dives on the weakest foe every
//                 6s, wherever it stands. It does so whatever state he is in, but alive;
//                 nobody can hit it, so it is no unit (drawn by engine/FalconFx).
// From the start:
//   Kiting Leap — an instant ability (6s cooldown) that hops ~130px directly away
//                 from a melee enemy closing into threat range, buying space to keep
//                 firing. Only fires when such a threat exists (returns false
//                 otherwise so the cooldown isn't wasted); can't leap from an unseen
//                 (stealthed) attacker.
// No cast time, so it fires through the instant-cast seam (fireAbility, gated on
// stun/silence exactly like the old tryCastAbility path). No defId gating.
import type { Unit } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { ABILITIES } from "@/data/abilities";
import { learned } from "@/data/promotions";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { isStealthed } from "../StatusEffectSystem";
import { grownHit, rankedTicks, rankPower } from "../Growth";
import { targetable } from "../TargetingSystem";

const STEADY = 0.1;
export const STEADY_MOST = 5;

const TALONS = 30;
/** Its first dive comes sooner than the others. */
const FIRST_SEC = 3;
/** From where it circles down to its prey. */
export const DIVE_SEC = 0.6;
/** The prey fell to somebody else on the way: it is ready again this soon. */
export const MISSED_SEC = 1;

/** Whom it goes for: the one with the least health left. What was only called up comes after
 *  all the others, and what merely grows there it leaves alone. */
function prey({ enemies }: KitCtx): Unit | null {
  let best: Unit | null = null;
  const called = (u: Unit): number => (SUMMONED_UNIT_IDS.has(u.defId) ? 1 : 0);
  for (const e of enemies) {
    if (e.state === "dead" || e.growth || !targetable(e)) continue;
    const less = best ? called(e) - called(best) || e.hp - best.hp : -1;
    if (less < 0 || (less === 0 && e.uid < best!.uid)) best = e;
  }
  return best;
}

function flyFalcon(unit: Unit, ctx: KitCtx): void {
  const { raised } = unit;
  if (!raised || !learned(unit, "falcon")) return;
  raised.waits.legendary ??= secToTicks(FIRST_SEC);
  const { dive } = raised;
  if (dive) {
    const foe = ctx.enemies.find((e) => e.uid === dive.uid && e.state !== "dead");
    if (foe && --dive.left > 0) return;
    raised.dive = undefined;
    if (foe) ctx.dealDamage(foe, grownHit(unit, TALONS), unit);
    else raised.waits.legendary = Math.min(raised.waits.legendary, secToTicks(MISSED_SEC));
    return;
  }
  if (raised.waits.legendary) return;
  const foe = prey(ctx);
  if (!foe) return;
  raised.dive = { uid: foe.uid, left: secToTicks(DIVE_SEC) };
  raised.waits.legendary = rankedTicks(unit, ABILITIES.falcon.cooldown);
}

export const archerKit: UnitKit = {
  roleClass: "ranged",

  // Steady Aim.
  blowPower(unit, foe) {
    if (!learned(unit, "steady_aim")) return 1;
    const { aim } = unit.raised!;
    const n = aim?.uid === foe.uid ? Math.min(aim.n + 1, STEADY_MOST) : 0;
    unit.raised!.aim = { uid: foe.uid, n };
    return 1 + n * STEADY;
  },

  onTick: flyFalcon,

  fireAbility(ctx) {
    const { unit, enemies } = ctx;
    // Only leap if a melee enemy is closing in.
    const threatRange = unit.radius * 2.4;
    const threat = enemies.find(
      (e) =>
        e.state !== "dead" &&
        !isStealthed(e) && // can't leap away from an unseen attacker
        getUnitDef(e.defId).range <= 80 &&
        dist(unit.pos, e.pos) <= threatRange
    );
    if (!threat) return false;

    // Leap away from the threat (~2 tiles ≈ 130px), clamped to field.
    const away = dir(threat.pos, unit.pos);
    const leap = 130 * rankPower(unit);
    unit.pos.x = clamp(unit.pos.x + away.x * leap, unit.radius, FIELD_WIDTH - unit.radius);
    unit.pos.y = clamp(unit.pos.y + away.y * leap, unit.radius, FIELD_HEIGHT - unit.radius);
    ctx.did?.("leaps");
    ctx.spawnVfx({
      kind: "frost",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.25),
      maxLife: secToTicks(0.25),
      color: "#fde68a",
    });
    return true;
  },
};
