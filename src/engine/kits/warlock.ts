// Warlock (defId "warlock") — the roster's only non-legendary summoner, whose pets are all ranged.
//   Summon Imp  — its only cast (0.5s wind-up, ⟳10s): a void imp claws out of a
//                 rift beside the Warlock, one at a time (two until 2027-01-01, the user). The engine owns the cast pipeline; the
//                 kit just supplies the effect on completion (fireAbility).
//   Soul Link (Rare) — half of every blow that hits it goes to its healthiest imp.
//   Dark Pact (Epic) — nearly dead, it gives up its weakest imp for a third of its health.
//   Call of the Rift (Legendary) — a cast of its own on the one cast bar: a rift opens in the floor, and one
//                 of the eleven kinds of demon from the last dungeon climbs out, the small ones in
//                 a pack (kits/calledDemons). Which one is chance. They stay until they fall.
//
// They stay until they fall, so a second and a third join the first as the fight goes on:
// flushSpawns caps a team at activeCap + 3 living units (5 in the Arena, 7 in the Depths),
// and past that the summon is silently dropped.
import type { KitCtx, UnitKit } from "./UnitKit";
import { CALLED_DEMONS, getUnitDef } from "@/data/units";
import { ABILITIES } from "@/data/abilities";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import type { Unit, Vec2 } from "@/types";
import { learned } from "@/data/promotions";
import { abilityCastTimeTicks } from "../AbilitySystem";
import { ABREAST, APART_TICKS, CALLS, climbTicks, comesOut, nearestTo, riftFor } from "./calledBeats";
import { bearersTake, GUARDS } from "./calledDemons";
import { CALLED_MAX, calledBy, hasPlace } from "../Called";
import { rankedTicks } from "../Growth";
import { isSilenced, isStunned } from "../StatusEffectSystem";

// An imp comes out on the Warlock's facing side, the first one high, the next one low, so
// that two do not stand in one another. Offsets are fixed (never rng) — same seed, same rift.
const RIFT_OFFSET_X = 34;
const RIFT_OFFSET_Y = 22;

/** Soul Link: a blow smaller than this goes over without being seen. */
const SHOWN_FROM = 5;

const impsOf = (unit: Unit, allies: readonly Unit[]): number => allies.filter((a) => a.defId === "void_imp" && a.spawnedBy === unit.uid && a.state !== "dead").length;
/** The imp of his that has most left, for the next blow; or least. */
function impOf(unit: Unit, allies: readonly Unit[], most: boolean): Unit | null {
  let best: Unit | null = null;
  for (const a of allies)
    if (a.defId === "void_imp" && a.spawnedBy === unit.uid && a.state !== "dead" && (!best || (most ? a.hp > best.hp : a.hp < best.hp) || (a.hp === best.hp && a.uid < best.uid))) best = a;
  return best;
}

/** Dark Pact: at so little of its health, and what it gets for an imp. */
const NEARLY_DEAD = 0.3;
const PACT = 1 / 3;
export const PACT_SEC = 0.95;

const demonsOf = (unit: Unit, allies: readonly Unit[]): boolean => allies.some((a) => !!CALLED_DEMONS[a.defId] && a.spawnedBy === unit.uid && a.state !== "dead");
/** The side the foes come from. */
const homeOf = (unit: Unit): 1 | -1 => (unit.team === "player" ? -1 : 1);
/** Whom they go for, and look at from the first moment: his bearers, whoever is after him. */
function foeOf(who: string, unit: Unit, at: Vec2, ctx: KitCtx): Unit | undefined {
  const after = who === "pact_bearer" ? ctx.enemies.filter((e) => e.targetUid === unit.uid && dist(e.pos, unit.pos) < GUARDS) : [];
  return nearestTo(at, after.length ? after : ctx.enemies);
}
/** Any of them there is room for beside his imps, but not whom he had the last time. */
function calls(unit: Unit, at: Vec2, ctx: KitCtx): void {
  const room = CALLED_MAX - calledBy(unit.uid, ctx.allies);
  const who = ctx.rng.pick(Object.keys(CALLS).filter((id) => id !== unit.raised!.called && CALLS[id] <= room));
  if (!who) return;
  unit.raised!.called = who;
  const foe = foeOf(who, unit, at, ctx);
  ABREAST[CALLS[who]].forEach((side, i) => {
    const { pos, over, looks } = comesOut(who, at, side, foe?.pos, homeOf(unit));
    ctx.spawnUnit(who, unit.team, pos, (u) => {
      u.climbs = climbTicks(who) + i * APART_TICKS;
      u.cameUp = { looks, over, rift: { ...at }, side };
      u.targetUid = foe?.uid ?? null;
    }, true);
  });
}

/** The chain that is seen when a blow goes over: how long, and its colour (not the imps' fire). */
const LINK_SEC = 0.5;
const LINK_INK = "#a677f5";

export const warlockKit: UnitKit = {
  roleClass: "ranged",

  // (His Shield Bearers first.) Soul Link: one of his imps takes half of it, whatever that does to the imp.
  modifyIncomingDamage(unit, whole, source, ctx) {
    const amount = bearersTake(unit, whole, source, ctx);
    const half = Math.floor(amount / 2);
    const imp = half > 0 && learned(unit, "soul_link") ? impOf(unit, ctx.allies, true) : null;
    if (!imp) return amount;
    if (half >= SHOWN_FROM)
      ctx.spawnVfx({ kind: "link", pos: { x: unit.pos.x, y: unit.pos.y }, to: { x: imp.pos.x, y: imp.pos.y }, life: secToTicks(LINK_SEC), maxLife: secToTicks(LINK_SEC), color: LINK_INK });
    ctx.dealDamage(imp, half, source);
    return amount - half;
  },

  // Dark Pact.
  epicAtOnce: true,
  epicMove(unit, ctx) {
    // (Under the Eclipse Herald's black moon nothing heals: it keeps its imp.)
    if (unit.hp > unit.maxHp * NEARLY_DEAD || ctx.enemies.some((e) => e.rare?.moon)) return false;
    const imp = impOf(unit, ctx.allies, false);
    if (!imp) return false;
    const life = secToTicks(PACT_SEC);
    ctx.spawnVfx({ kind: "pact", pos: { ...imp.pos }, to: { ...unit.pos }, life, maxLife: life, color: getUnitDef(unit.defId).accent, uid: unit.uid });
    ctx.devour(imp);
    ctx.heal(unit, Math.round(unit.maxHp * PACT));
    ctx.spawnFloatingText(unit, "Dark Pact!", "crit");
    return true;
  },

  // While its demons are about, the next ones do not get any nearer.
  onTick(unit, ctx) {
    if (learned(unit, "rift_call") && demonsOf(unit, ctx.allies)) unit.raised!.waits.legendary = rankedTicks(unit, ABILITIES.rift_call.cooldown);
  },

  // Call of the Rift. (Stunned out of the cast, it begins again.)
  onActTick(unit, ctx) {
    const { raised } = unit;
    if (!raised || unit.state === "dead") return false;
    if (raised.casts === "rift_call" && unit.castTicks > 0) {
      unit.castTicks--;
      if (unit.castTicks > 0) {
        unit.state = "casting";
        return true;
      }
      const at = raised.gate!;
      raised.casts = raised.gate = undefined;
      unit.castTicksMax = 0;
      raised.waits.legendary = rankedTicks(unit, ABILITIES.rift_call.cooldown);
      calls(unit, at, ctx);
      return true;
    }
    raised.casts = raised.gate = undefined;
    if (unit.castTicks > 0 || raised.waits.legendary || !learned(unit, "rift_call") || isStunned(unit) || isSilenced(unit)) return false;
    raised.casts = "rift_call";
    raised.gate = riftFor(unit.pos, ctx.enemies, homeOf(unit));
    unit.castTicks = unit.castTicksMax = abilityCastTimeTicks("rift_call");
    unit.castTargetUid = null;
    unit.state = "casting";
    return true;
  },

  // (Three at a time is all he has, engine/Called: once he can open the rift he keeps one place for
  // whoever comes out of it.)
  wantsToCast: ({ unit, allies }) => hasPlace(unit, allies) && (!learned(unit, "rift_call") || impsOf(unit, allies) < CALLED_MAX - 1),

  // Fires on cast completion (the engine drives the wind-up + the cooldown from
  // ABILITIES).
  fireAbility(ctx) {
    const { unit } = ctx;
    const has = impsOf(unit, ctx.allies);
    const pos = {
      x: clamp(unit.pos.x + (unit.facing >= 0 ? RIFT_OFFSET_X : -RIFT_OFFSET_X), 40, FIELD_WIDTH - 40),
      y: clamp(unit.pos.y + (has % 2 ? RIFT_OFFSET_Y : -RIFT_OFFSET_Y), 40, FIELD_HEIGHT - 40),
    };
    ctx.spawnUnit("void_imp", unit.team, pos);
    ctx.did?.("helpers");
    // The rift's sound. Its look is the imp's own entrance (engine/SummonFx).
    ctx.spawnVfx({
      kind: "shield_pop",
      pos: { ...pos },
      life: secToTicks(0.5),
      maxLife: secToTicks(0.5),
      color: getUnitDef(unit.defId).accent,
      look: "summon",
    });
    return true;
  },
};

