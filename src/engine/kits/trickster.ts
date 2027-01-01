// Trickster (defId "trickster") — an epic anti-caster disruptor and the last
// stealther. It enters stealthed (onSpawn), reveals on any strike and restarts a
// short re-cloak countdown (onBeforeAttack), melts back into stealth when that
// countdown lapses (onTick), and Shadow Steps to interrupt a nearby cast
// (onReactTick — the pre-idle reactive slot). Its `shadow_step` ability slot is a
// passive (reactive, no active cast), so the cast pipeline leaves it alone. Dodges
// half of all hits (Slippery, kits/slippery.ts).
//   Decoy (Epic) — whenever it hides, a demon made of its shadow stands up where it stood and taunts the foes
//                 (kit `shadow_demon`, below): whoever was after it goes on hitting that. And every so often it hides in the middle of a fight:
//                 who never stops striking would never get to it otherwise. (Only with somebody after it, but for the
//                 Legendary, who strikes out of hiding for a clone.)
//   Shadow Clones (Legendary) — every strike out of hiding leaves a shadow of itself that fights on.
import type { Unit } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, MATCH_TIME_SEC, secToTicks } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { along } from "@/engine/Reach";
import { applyEffect, isStealthed, isWarded, makeEffect } from "../StatusEffectSystem";
import { hasPlace } from "../Called";
import { rollDodge } from "./slippery";
import { knows, learned } from "@/data/promotions";
import { grownHit, rankedTicks } from "../Growth";

// Shadow Step is a reactive interrupt: a large reaction radius so it polices casts
// across most of the board, a short interrupting stun, light damage (its value is
// denial, not burst), and a cooldown so casters can bait it.
const TRICKSTER_REACH = 400;
const TRICKSTER_KICK_DAMAGE = 20;
const TRICKSTER_STUN_SEC = 0.75;
const TRICKSTER_COOLDOWN_SEC = 6;
const TRICKSTER_RECLOAK_SEC = 1.5;

export const DEMON = "shadow_demon";
export const CLONE = "shadow_clone";
export const DEMON_SEC = 3;
/** The last of that it falls in on itself. */
export const DEMON_FALL_SEC = 0.5;

/** The Trickster's shadow, stood up: it roars at them till its time is up or it is hacked to pieces, and nothing is left of it. */
export const shadowDemonKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    if (unit.recloakTimer === secToTicks(DEMON_SEC)) {
      for (const e of ctx.enemies) {
        if (e.state === "dead" || e.growth || dist(e.pos, unit.pos) > 170 || (e.targetUid && e.targetUid !== unit.spawnedBy)) continue;
        applyEffect(e, makeEffect("taunt", { source: unit.uid, durationSec: DEMON_SEC }));
        e.tauntedByUid = unit.uid;
      }
    }
    if (--unit.recloakTimer <= 0) ctx.devour(unit);
  },
  // (Falling already, it cannot be made to fall once more.)
  onWouldDie(unit) {
    if (unit.recloakTimer > secToTicks(DEMON_FALL_SEC)) return false;
    unit.hp = 1;
    return true;
  },
};

const clonesOf = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.defId === CLONE && a.spawnedBy === unit.uid && a.state !== "dead");
/** Three at a time is all it has (engine/Called): where there are three clones, the weakest of them falls apart for the demon. */
function leaveDemon(unit: Unit, ctx: KitCtx): void {
  if (!hasPlace(unit, ctx.allies)) {
    const weak = clonesOf(unit, ctx).sort((a, b) => a.hp - b.hp || (a.uid < b.uid ? -1 : 1))[0];
    if (weak) { weak.hp = 0; weak.state = "dead"; }
  }
  ctx.spawnUnit(DEMON, unit.team, { ...unit.pos }, (d) => (d.recloakTimer = secToTicks(DEMON_SEC)), true);
}
function leaveClone(unit: Unit, ctx: KitCtx): void {
  if (!hasPlace(unit, ctx.allies)) return;
  const side = unit.attackCount % 2 ? 1 : -1;
  ctx.spawnUnit(CLONE, unit.team, { x: clamp(unit.pos.x + side * 34, unit.radius, FIELD_WIDTH - unit.radius), y: clamp(unit.pos.y + (unit.team === "player" ? 14 : -14), unit.radius, FIELD_HEIGHT - unit.radius) }, undefined, true);
}

function reveal(unit: Unit): void {
  unit.effects = unit.effects.filter((e) => e.type !== "stealth");
  unit.recloakTimer = secToTicks(TRICKSTER_RECLOAK_SEC);
}

// Blink to the nearest VISIBLE enemy that's mid-cast within reach and kick it —
// the stun fizzles the in-flight cast (the cast-fizzle rule cancels it when the
// stunned victim is processed). Returns true if it fired.
function shadowStep(unit: Unit, ctx: KitCtx): boolean {
  let victim: Unit | null = null;
  let bestD = Infinity;
  for (const e of ctx.enemies) {
    if (e.state === "dead" || e.castTicks <= 0) continue; // only mid-cast foes
    if (isStealthed(e)) continue; // can't react to an unseen caster
    if (isWarded(e, "stun")) continue; // a boss casts on: keep the kick for one it stops
    const d = dist(unit.pos, e.pos);
    if (d <= TRICKSTER_REACH && d < bestD) {
      bestD = d;
      victim = e;
    }
  }
  if (!victim) return false;

  // Land just short of the victim, along the line of approach.
  let toward = dir(unit.pos, victim.pos);
  if (toward.x === 0 && toward.y === 0) {
    toward = { x: 0, y: unit.team === "player" ? -1 : 1 };
  }
  const standoff = along(unit, victim, toward, unit.radius + victim.radius - 4);
  unit.pos.x = clamp(victim.pos.x - toward.x * standoff, unit.radius, FIELD_WIDTH - unit.radius);
  unit.pos.y = clamp(victim.pos.y - toward.y * standoff, unit.radius, FIELD_HEIGHT - unit.radius);
  unit.facing = victim.pos.x >= unit.pos.x ? 1 : -1;

  // Kick: light damage + a short stun (the stun fizzles the in-flight cast).
  ctx.did?.("kicks");
  ctx.dealDamage(victim, grownHit(unit, TRICKSTER_KICK_DAMAGE), unit);
  applyEffect(victim, makeEffect("stun", { source: unit.uid, durationSec: TRICKSTER_STUN_SEC }));

  // Revealed by the strike; start the re-cloak countdown so it vanishes again.
  reveal(unit);

  ctx.spawnVfx({
    kind: "slam",
    pos: { x: victim.pos.x, y: victim.pos.y },
    life: secToTicks(0.4),
    maxLife: secToTicks(0.4),
    color: getUnitDef(unit.defId).accent,
  });
  return true;
}

export const tricksterKit: UnitKit = {
  roleClass: "melee",

  onSpawn(unit) {
    applyEffect(
      unit,
      makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC })
    );
  },

  // Re-cloak: a beat after it last struck, it melts back into stealth. Pre-gate
  // (runs even while stunned), matching the pre-refactor placement.
  onTick(unit, ctx) {
    if (unit.recloakTimer > 0 && knows(unit, "cloak")) {
      unit.recloakTimer--;
      if (unit.recloakTimer === 0 && !isStealthed(unit)) {
        applyEffect(
          unit,
          makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC })
        );
        if (learned(unit, "decoy")) leaveDemon(unit, ctx);
      }
    }
  },

  epicMove(unit, ctx) {
    if (isStealthed(unit) || !ctx.enemies.some((e) => e.state !== "dead" && (e.targetUid === unit.uid || learned(unit, "shadow_clones")) && dist(e.pos, unit.pos) <= 120)) return false;
    unit.recloakTimer = 0;
    unit.attackedByUid = null;
    applyEffect(unit, makeEffect("stealth", { source: unit.uid, durationSec: MATCH_TIME_SEC }));
    leaveDemon(unit, ctx);
    ctx.spawnFloatingText(unit, "Decoy!", "heal");
    ctx.spawnVfx({ kind: "death", pos: { ...unit.pos }, life: secToTicks(0.5), maxLife: secToTicks(0.5), color: getUnitDef(unit.defId).accent, look: "rehide", uid: unit.uid });
    return true;
  },
  epicAtOnce: true,

  // Reveal on the strike (a no-op once already revealed) + restart the re-cloak
  // countdown, so it slips back into stealth a beat after it stops swinging.
  onBeforeAttack(unit, _target, ctx) {
    if (learned(unit, "shadow_clones") && isStealthed(unit)) leaveClone(unit, ctx);
    reveal(unit);
  },

  // Slippery: half of all incoming hits miss (shared by the rogue family).
  onWouldTakeDamage(unit, _amount, _source, ctx) {
    return rollDodge(unit, ctx);
  },

  // Pre-idle reactive slot: Shadow Step interrupts a nearby cast even when the
  // Trickster's own committed target just died (hence onReactTick, not onActTick).
  onReactTick(unit, ctx) {
    if (unit.shadowCooldown > 0) return;
    if (shadowStep(unit, ctx)) {
      unit.shadowCooldown = rankedTicks(unit, TRICKSTER_COOLDOWN_SEC);
    }
  },
};
