// Ranger (defId "ranger") — a ranged anti-swarm archer.
//   No Arrow Wasted (Rare) — with fewer foes than arrows the spare ones go into
//               the one it aims at, for half.
//   Full Quiver (Epic) — five arrows a volley.
//   Ricochet (Legendary) — every arrow that hits glances off and flies on to the
//               nearest other foe, once, for a quarter.
// From the start:
//   Multishot — every second basic attack looses three arrows at once instead of
//               one, each locked onto a different enemy in range (the committed
//               target plus the two nearest others, nearest-first with a uid
//               tiebreak). Against a lone foe only one arrow finds a mark, so it's
//               a spread, not extra single-target burst.
// The `multishot` ability slot is a passive (no active cast), so the cast pipeline
// leaves it alone; the volley fully REPLACES the default shot (onBasicAttack → true).
import type { Unit } from "@/types";
import type { UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { dist } from "@/utils/math";
import { rankPower } from "../Growth";
import { targetable } from "../TargetingSystem";
import { learned } from "@/data/promotions";

/** Arrows in a volley, and with a full quiver. */
const VOLLEY = 3;
const FULL = 5;
/** No Arrow Wasted: what a spare arrow does, and how far beside the first it flies. */
const SPARE = 0.5;
const SPARE_ASIDE = 9;
/** Ricochet: what is left of an arrow that has glanced off, and how far it still flies. */
const GLANCES = 0.25;
export const GLANCE_FAR = 170;
const ARROW_SPEED = 380;

export const rangerKit: UnitKit = {
  roleClass: "ranged",

  // Replace the default shot. On even attacks add up to two extra targets picked
  // nearest-first (uid tiebreak) so the volley is deterministic. Filtering
  // ctx.enemies with the dead-skip matches the old state.units scan exactly (same
  // alive-snapshot set/order), and attackCount was already bumped by the caller.
  onBasicAttack(unit, target, ctx) {
    const def = getUnitDef(unit.defId);
    const shots: Unit[] = [target];
    const volley = learned(unit, "full_quiver") ? FULL : VOLLEY;
    if (unit.attackCount % 2 === 0) {
      const extras = ctx.enemies
        .filter(
          (e) =>
            e.state !== "dead" &&
            e.uid !== target.uid &&
            dist(unit.pos, e.pos) <= unit.range
        )
        .sort((a, b) => {
          const da = dist(unit.pos, a.pos);
          const db = dist(unit.pos, b.pos);
          if (da !== db) return da - db;
          return a.uid < b.uid ? -1 : 1;
        });
      for (const e of extras.slice(0, volley - 1)) shots.push(e);
    }
    const spare = unit.attackCount % 2 === 0 && learned(unit, "no_arrow_wasted") ? volley - shots.length : 0;
    // The volley is the ability; the arrow between two of them is a plain one.
    if (shots.length > 2) ctx.did?.("volleys");
    const damage = shots.length + spare > 1 ? Math.round(unit.damage * rankPower(unit)) : unit.damage;
    // (The spare ones fly to the left and to the right of the first, at the same foe, the later the farther out.)
    const away = Math.atan2(target.pos.y - unit.pos.y, target.pos.x - unit.pos.x) + Math.PI / 2;
    for (const [i, t] of [...shots, ...Array<Unit>(spare).fill(target)].entries()) {
      const aside = i < shots.length ? 0 : (i % 2 ? 1 : -1) * SPARE_ASIDE * Math.ceil((i - shots.length + 1) / 2);
      ctx.spawnProjectile({
        pos: { x: unit.pos.x + Math.cos(away) * aside, y: unit.pos.y + Math.sin(away) * aside },
        target: { x: t.pos.x, y: t.pos.y },
        targetUid: t.uid,
        speed: ARROW_SPEED,
        damage: i < shots.length ? damage : Math.round(damage * SPARE),
        team: unit.team,
        sourceUid: unit.uid,
        ability: "lifesteal", // sentinel: basic shot, no on-hit status
        color: def.accent,
        angle: 0,
        basic: true, // a replaced swing still lifesteals
      });
    }
    return true;
  },

  // Ricochet.
  afterShot(unit, target, proj, ctx) {
    if (proj.glanced || !learned(unit, "ricochet")) return;
    let on: Unit | null = null;
    let near = GLANCE_FAR;
    for (const e of ctx.enemies) {
      if (e.state === "dead" || e.uid === target.uid || !targetable(e)) continue;
      const d = dist(target.pos, e.pos);
      if (d < near || (d === near && on && e.uid < on.uid)) [on, near] = [e, d];
    }
    if (!on) return;
    ctx.spawnProjectile({
      pos: { ...target.pos },
      target: { ...on.pos },
      targetUid: on.uid,
      speed: ARROW_SPEED,
      damage: Math.max(1, Math.round(proj.damage * GLANCES)),
      team: unit.team,
      sourceUid: unit.uid,
      ability: "lifesteal",
      color: proj.color,
      angle: 0,
      basic: true,
      glanced: target.uid,
    });
  },
};
