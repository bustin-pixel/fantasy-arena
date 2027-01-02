// Warrior (defId "warrior") — a melee anti-swarm bruiser.
//   Fighting Spirit (Rare) — every foe a spin hits heals it a little.
//   Bladestorm (Epic) — for a while it never stops spinning, walks right through its foes,
//               and nothing holds, pushes or carries it off (StatusEffectSystem `unstoppable`).
//               Whoever stands firm it goes round. It still minds what is about to hit the floor.
//   Maelstrom (Legendary) — that storm reaches farther, and sucks foes in from all around.
// From the start:
//   Whirlwind — its melee swing is a full claymore spin instead of a single hit,
//               striking EVERY enemy within reach for its damage and leaving a
//               refreshing bleed (poison-type DoT) on each. No lifesteal.
// The `whirlwind` ability slot is a passive (no active cast), so the cast pipeline
// leaves it alone; the spin fully REPLACES the default swing (onBasicAttack → true).
import type { Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { ABILITIES } from "@/data/abilities";
import { getUnitDef, standsFirm } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { sideways, strikeDist } from "@/engine/Reach";
import { applyEffect, hasEffect, isStealthed, makeEffect, unmoved } from "../StatusEffectSystem";
import { grownHeal, grownHit, rankedTicks, rankPower } from "../Growth";
import { learned } from "@/data/promotions";
import { inReach } from "./rares/moves";

/** A swing through as many foes as this is one to remember. */
const WIDE = 3;
/** Fighting Spirit: this much health back for every foe in a spin. */
const SPIRIT = 4;
/** Bladestorm: how long, and one turn of it. A turn is eight pictures, one for each way it can look (engine/StormFx). */
const STORM_TICKS = secToTicks(5);
export const TURN_TICKS = 8;
/** Maelstrom: so much farther does it cut; from how far away it draws foes, how close, and how fast (px a tick). */
const GREAT = 1.5;
export const DRAWS_FROM = 190;
const DRAWS_TO = 46;
const DRAG = 2;
/** Its cuts are lighter than an ordinary spin's, and Fighting Spirit heals once a turn, not once a foe: with the
 *  whole room about it for five seconds it would never fall. */
const LIGHT = 0.6;
/** It goes on for so far past whoever it went through, and that is when it has been through. */
const BEYOND = 44;
const THROUGH = 14;
/** Round whoever stands firm it goes to and fro, so far each way. */
const SWAY = 0.6;

const reachOf = (unit: Unit): number => unit.range + unit.radius;
/** How far the storm cuts. */
export const stormReach = (unit: Unit): number => reachOf(unit) * (learned(unit, "maelstrom") ? GREAT : 1);

// Spin instead of a single swing: hit every live enemy in melee reach and leave
// a bleed on each. Iterating ctx.enemies with the dead-skip matches the old
// state.units scan exactly (enemies is the tick's alive snapshot in unit order,
// and any foe alive at swing time was alive at tick start), so it's digest-safe.
function spin(unit: Unit, ctx: KitCtx, reach = reachOf(unit)): void {
  const storms = !!unit.raised?.storm;
  let struck = 0;
  let bled = 0;
  for (const e of ctx.enemies) {
    if (e.state === "dead") continue;
    if (strikeDist(unit, e) <= reach) {
      struck++;
      if (!hasEffect(e, "poison")) bled++;
      ctx.dealDamage(e, Math.round((storms ? LIGHT : 1) * unit.damage * rankPower(unit)), unit);
      applyEffect(
        e,
        makeEffect("poison", {
          source: unit.uid,
          durationSec: 2,
          damagePerTick: grownHit(unit, 3),
          tickIntervalSec: 0.5,
          bleeds: true,
        })
      );
    }
  }
  if (struck && learned(unit, "fighting_spirit")) ctx.heal(unit, grownHeal(unit, SPIRIT) * (storms ? 1 : struck));
  ctx.did?.("poisons", bled);
  if (struck >= WIDE) ctx.did?.("cleaves");
}

/** Maelstrom: everybody about is drawn a little nearer, but for whoever stands firm, hangs in somebody's grip,
 *  is in the air or has been built where it stands. */
function suck(unit: Unit, ctx: KitCtx): void {
  for (const e of ctx.enemies) {
    if (!inReach(e) || e.heldBy || e.thrown || e.growth || e.moveSpeed <= 0 || standsFirm(e) || unmoved(e)) continue;
    const far = dist(unit.pos, e.pos);
    if (far > DRAWS_FROM || far <= DRAWS_TO) continue;
    const v = dir(e.pos, unit.pos);
    const pull = Math.min(DRAG, far - DRAWS_TO);
    e.pos = { x: e.pos.x + v.x * pull, y: e.pos.y + v.y * pull };
  }
}

// --- Bladestorm: where it goes ----------------------------------------------

/** Whom it goes through next: whoever is nearest, but not the same twice while there is another about. */
function next(unit: Unit, ctx: KitCtx): Unit | null {
  let best: Unit | null = null;
  let near = Infinity;
  for (const e of ctx.enemies) {
    if (e.state === "dead" || e.growth || isStealthed(e)) continue;
    const d = dist(unit.pos, e.pos) + (e.uid === unit.raised!.storm!.uid ? 150 : 0);
    if (d < near || (d === near && e.uid < best!.uid)) [best, near] = [e, d];
  }
  return best;
}

const inside = (unit: Unit, p: Vec2): Vec2 => ({
  x: clamp(p.x, unit.radius, FIELD_WIDTH - unit.radius),
  y: clamp(p.y, unit.radius, FIELD_HEIGHT - unit.radius),
});

/** At the edge of somebody who stands firm, a little farther round than now; back again once that is his back. */
function round(unit: Unit, foe: Unit): Vec2 {
  const storm = unit.raised!.storm!;
  const wide = sideways(unit, foe);
  const front = unit.team === "player" ? 1 : -1;
  const now = Math.atan2((unit.pos.y - foe.pos.y) * front, (unit.pos.x - foe.pos.x) * wide);
  let to = now + SWAY * (storm.side ??= 1);
  if (to > Math.PI - 0.5 || to < 0.5) {
    storm.side = -storm.side as -1 | 1;
    to = clamp(now + SWAY * storm.side, 0.5, Math.PI - 0.5);
  }
  const far = foe.radius + unit.radius + 6;
  return inside(unit, { x: foe.pos.x + (Math.cos(to) * far) / wide, y: foe.pos.y + Math.sin(to) * far * front });
}

function roam(unit: Unit, ctx: KitCtx, safe: (at: Vec2) => boolean): void {
  const storm = unit.raised!.storm!;
  const go = (to: Vec2): void => {
    const v = dir(unit.pos, to);
    const ahead = { x: unit.pos.x + v.x * 8, y: unit.pos.y + v.y * 8 };
    if (safe(ahead)) unit.runTo = { ...to, from: "storm" };
    // (It turns on the spot rather than into what is about to come down.)
    else [unit.runTo, storm.past] = [undefined, true];
  };
  const foe = storm.uid ? ctx.unitsByUid.get(storm.uid) : undefined;
  const there = unit.runTo?.from !== "storm" || dist(unit.pos, unit.runTo) < 4;
  if (foe && foe.state !== "dead" && !isStealthed(foe) && !storm.past) {
    if (standsFirm(foe)) {
      if (!there) return go(unit.runTo!);
    } else {
      if (dist(unit.pos, foe.pos) > THROUGH) {
        const v = dir(unit.pos, foe.pos);
        return go(inside(unit, { x: foe.pos.x + v.x * BEYOND, y: foe.pos.y + v.y * BEYOND }));
      }
      storm.past = true;
    }
  }
  if (storm.past && !there) return go(unit.runTo!);
  const on = next(unit, ctx);
  storm.uid = on?.uid;
  storm.past = false;
  if (!on) unit.runTo = undefined;
  else if (standsFirm(on)) go(round(unit, on));
}

export const warriorKit: UnitKit = {
  roleClass: "melee",

  onBasicAttack(unit, _target, ctx) {
    spin(unit, ctx);
    ctx.spawnVfx({
      kind: "slam",
      pos: { x: unit.pos.x, y: unit.pos.y },
      life: secToTicks(0.4),
      maxLife: secToTicks(0.4),
      color: getUnitDef(unit.defId).accent,
    });
    return true;
  },

  // Bladestorm: as soon as there is somebody in reach.
  onActTick(unit, ctx) {
    if (!learned(unit, "bladestorm") || unit.raised!.waits.epic) return false;
    const reach = stormReach(unit);
    if (!ctx.enemies.some((e) => e.state !== "dead" && !isStealthed(e) && strikeDist(unit, e) <= reach)) return false;
    unit.raised!.storm = { left: STORM_TICKS };
    unit.raised!.waits.epic = rankedTicks(unit, ABILITIES.bladestorm.cooldown);
    // (Whatever slowed it is shaken off.)
    unit.effects = unit.effects.filter((e) => !["slow", "snare", "silence"].includes(e.type));
    ctx.spawnFloatingText(unit, learned(unit, "maelstrom") ? "Maelstrom!" : "Bladestorm!", "crit");
    return true;
  },

  ownTurn(unit, ctx, clear, safe) {
    const storm = unit.raised?.storm;
    if (!storm) return false;
    // (The first turn cuts as it comes round.)
    if (--storm.left <= 0) {
      unit.raised!.storm = undefined;
      unit.runTo = undefined;
      return false;
    }
    if (learned(unit, "maelstrom")) suck(unit, ctx);
    if ((STORM_TICKS - storm.left) % TURN_TICKS === 0) spin(unit, ctx, stormReach(unit));
    // (A spin can be its last: whoever wears thorns gives some of it back.)
    if (!unit.raised!.storm) return true;
    unit.attackCooldown = Math.max(unit.attackCooldown, TURN_TICKS);
    if (!clear()) roam(unit, ctx, safe);
    return true;
  },

  onDeath(unit) {
    if (unit.raised) unit.raised.storm = undefined;
  },
};
