// The Chained Giant's demons. None of them outlives him.
//   Ash Crawler — drags itself up to somebody, and shuts both hands round its ankles: that one
//     stays where it is, and is bitten, until the crawler is dead or it is tapped free.
//   Lost Soul — hangs in the air a while and screams; then it dives at one of them, and
//     bursts where it comes down. Whoever is tapped out of the way in time is not there.
//   Pit Brute — slow, and hard to kill; both fists come down, and knock back whoever is under them.
//   Lava Spitter — stays back; where one of its gobs lands the floor burns for a while.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { dist } from "@/utils/math";
import { inMark, isAirborne, throwClear } from "../BossMoves";
import { bodyDist } from "../Reach";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { BITES, HOLDS, SCREAMS, SHAKEN, SOUL_DIVES, SOUL_R } from "./demonGiantBeats";
import { catchable } from "./direAlpha";
import { goesOutWith } from "./demons";

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit | undefined): e is Unit => !!e && e.state !== "dead";

// --- Ash Crawler ---------------------------------------------------------------------------------

const BITE = 0.45;
/** Whoever it had can walk again. */
function lets(unit: Unit, prey: Unit | undefined): void {
  if (prey) {
    prey.effects = prey.effects.filter((e) => !(e.type === "snare" && e.source === unit.uid));
    if (prey.tiedTo === unit.uid) prey.tiedTo = undefined;
  }
  const mv = unit.bossMove;
  if (!mv || mv.over) return;
  mv.ties = [];
  mv.over = { t: mv.t, how: "hurt" };
  mv.ticks = mv.t + SHAKEN;
}

export const ashCrawlerKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },

  fireAbility(ctx) {
    const { unit } = ctx;
    // (One pair of hands is enough for anybody's feet.)
    const prey = ctx.enemies
      .filter((e) => catchable(e) && !e.tiedTo && !e.heldBy && !e.turned && e.moveSpeed > 0 && !e.effects.some((f) => f.type === "snare") && bodyDist(unit, e) <= unit.range + unit.radius)
      .sort((a, b) => dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
    if (!prey) return false;
    unit.bossMove = { id: "holds_feet", t: 0, ticks: HOLDS, stopBefore: 0, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid, ties: [prey.uid] };
    prey.tiedTo = unit.uid;
    prey.chargeTicks = 0;
    applyEffect(prey, makeEffect("snare", { source: unit.uid, durationSec: 7 }));
    ctx.spawnFloatingText(prey, "Held!", "crit");
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.over) return;
    const prey = ctx.unitsByUid.get(mv.wants!);
    // (It may have been blown out of its hands, or be up in the air.)
    if (!up(prey) || isAirborne(prey) || prey.heldBy || bodyDist(unit, prey) > unit.range + unit.radius + 16) return lets(unit, prey);
    mv.aim = at(prey.pos);
    if (mv.t % BITES === BITES - 1) ctx.dealDamage(prey, Math.max(1, Math.round(unit.damage * BITE)), unit);
    if (mv.t >= mv.ticks - 1) lets(unit, prey);
  },

  tornFree(unit, prey) {
    lets(unit, prey);
  },

  onDeath(unit, ctx) {
    lets(unit, ctx.unitsByUid.get(unit.bossMove?.wants ?? ""));
  },
};

// --- Lost Soul -----------------------------------------------------------------------------------

/** They spread out over the band: whom the fewest of the others are after, the nearest of those. */
function diveAt(unit: Unit, ctx: KitCtx): Unit | undefined {
  const after = (e: Unit): number => ctx.allies.filter((a) => a.defId === unit.defId && a.bossMove?.wants === e.uid).length + (SUMMONED_UNIT_IDS.has(e.defId) ? 1 : 0);
  return ctx.enemies
    .filter((e) => up(e) && !e.growth && !e.heldBy && !e.effects.some((f) => f.type === "stealth"))
    .sort((a, b) => after(a) - after(b) || dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
}

function soulDives(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.t < SCREAMS) {
    // The ring goes about with it, until it dives: then it is where it is.
    if (up(prey) && mv.t < SCREAMS - 8) mv.mark!.pos = mv.aim = at(prey.pos);
    return;
  }
  const p = Math.min(1, (mv.t + 1 - SCREAMS) / SOUL_DIVES);
  unit.pos = { x: mv.from.x + (mv.aim.x - mv.from.x) * p * p, y: mv.from.y + (mv.aim.y - mv.from.y) * p * p };
  if (p < 1) return;
  unit.demon = { turn: 0, coming: [], burst: { pos: at(mv.aim), tick: ctx.tick } };
  for (const e of ctx.enemies) if (up(e) && !isAirborne(e) && !e.heldBy && e.spreeTicks <= 0 && inMark({ pos: mv.aim, r: SOUL_R }, e.pos)) ctx.dealDamage(e, unit.damage, unit);
  unit.shieldHp = 0;
  ctx.dealDamage(unit, unit.maxHp * 20, unit);
}

export const lostSoulKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },
  fireAbility(ctx) {
    const { unit } = ctx;
    const prey = diveAt(unit, ctx);
    if (!prey) return false;
    const mark = { kind: "soul" as const, pos: at(prey.pos), r: SOUL_R, at: SCREAMS + SOUL_DIVES };
    unit.bossMove = { id: "soul_dive", t: 0, ticks: SCREAMS + SOUL_DIVES + 1, stopBefore: 0, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid, mark, air: [SCREAMS, SCREAMS + SOUL_DIVES + 1] };
    return true;
  },
  stepMove: soulDives,
};

// --- Pit Brute -----------------------------------------------------------------------------------

const SMASH = { r: 44, beside: 0.6, far: 92 };
export const pitBruteKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },
  onAfterAttack(unit, target, ctx) {
    unit.demon = { turn: 0, coming: [], burst: { pos: at(target.pos), tick: ctx.tick } };
    const near = ctx.enemies.filter((e) => e !== target && up(e) && !isAirborne(e) && !e.heldBy && e.spreeTicks <= 0 && inMark({ pos: target.pos, r: SMASH.r }, e.pos));
    for (const e of near) ctx.dealDamage(e, Math.round(unit.damage * SMASH.beside), unit);
    for (const e of [target, ...near]) if (up(e) && !e.heldBy && !e.growth && e.moveSpeed > 0) throwClear(e, unit.pos, SMASH.far, 12);
  },
};

// --- Lava Spitter --------------------------------------------------------------------------------

export const lavaSpitterKit: UnitKit = {
  roleClass: "ranged",
  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },
  onBasicAttack(unit, target, ctx) {
    ctx.spawnProjectile({
      pos: at(unit.pos), target: at(target.pos), targetUid: target.uid, speed: 230, damage: unit.damage, team: unit.team, sourceUid: unit.uid,
      ability: "lifesteal", color: "#f5821f", angle: 0, basic: true, burnsFloor: true,
    });
    return true;
  },
};
