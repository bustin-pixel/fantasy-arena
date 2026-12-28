// The Slime, as the rare of the Depths: it splits and it bursts as before (kits/slime).
//   Swallow — it throws itself at whoever is closest and shuts over it. In the belly the
//     acid works, until it has been hurt enough or has had enough of it.
//   Big Bounce — three leaps, a shadow on the floor for each.
//   Pull Together — it calls its small ones back (and sheds a few if it has too few).
//     Each one that gets there mends it and makes it bigger, for good.
import type { BossMove, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { dir, dist } from "@/utils/math";
import { catchable } from "../direAlpha";
import { slimeKit } from "../slime";
import { inMark, leapFree, onAir, thickest, throwClear } from "../../BossMoves";
import { whole } from "../../BossStrength";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { ACID_EVERY, BELLY_HOLDS, BOUNCE_AIR, BOUNCE_CROUCH, BOUNCE_FLAT, BOUNCE_R, BOUNCES, CALL_GOES, CALL_MOST, GULP_LEAPS, GULP_SHUTS, SPIT_TICKS } from "./beats";
import { at, blow, by, called, inReach, inRoom, lost, nearest, rareKit, up, type Begins, type Power } from "./moves";

const ACID: Power = [0.3, 0.9, 1.2];
const SPITS_AT: Power = [0.06, 0.07, 0.08];
const BOUNCE: Power = [1.1, 3.4, 4.6];
/** What each small one that comes home gives it (of its life), and how many it has room for. */
const HOME: Power = [0.05, 0.055, 0.06];
const GROWS = { most: 4, blow: 0.08, sheds: 3, life: 0.05, runs: 62, out: 150 };

function swallow(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  if (mv.preyUid === undefined) {
    if (mv.t <= GULP_LEAPS) {
      const prey = nearest(unit, ctx.enemies).find(catchable);
      if (!prey) {
        mv.over = { t: mv.t, how: "missed" };
        mv.ticks = mv.t + 6;
        return;
      }
      mv.wants = prey.uid;
      mv.aim = at(prey.pos);
      if (mv.t < GULP_LEAPS) return;
      const far = Math.min(170, Math.max(0, dist(unit.pos, prey.pos) - 6));
      const v = dir(unit.pos, prey.pos);
      mv.from = at(unit.pos);
      mv.aim = { x: unit.pos.x + v.x * far, y: unit.pos.y + v.y * far };
      mv.air = [GULP_LEAPS, GULP_SHUTS];
    }
    unit.pos = onAir(mv);
    if (mv.t < GULP_SHUTS - 1) return;
    const prey = nearest(unit, ctx.enemies).find(catchable);
    mv.wants = undefined;
    if (!prey || dist(unit.pos, prey.pos) > 46) {
      mv.over = { t: mv.t, how: "missed" };
      mv.ticks = mv.t + 8;
      return;
    }
    mv.preyUid = prey.uid;
    mv.caught = at(prey.pos);
    mv.caughtAt = mv.t;
    mv.life = unit.hp + unit.shieldHp;
    prey.heldBy = unit.uid;
    prey.chargeTicks = 0;
    prey.castTicks = prey.castTicksMax = 0;
    prey.castTargetUid = null;
    mv.aim = { x: unit.pos.x, y: unit.pos.y + 60 };
    ctx.spawnFloatingText(prey, "Swallowed!", "crit");
    return;
  }
  const prey = ctx.unitsByUid.get(mv.preyUid);
  const held = mv.t - mv.caughtAt!;
  const gone = !prey || !up(prey);
  const hurt = lost(unit, mv) >= by(unit, SPITS_AT);
  if (gone || hurt || held >= BELLY_HOLDS) {
    if (prey && up(prey)) {
      ctx.spawnFloatingText(prey, "Spat out!", "heal");
      throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 104, 22);
    }
    mv.preyUid = undefined;
    mv.over = { t: mv.t, how: gone ? "fed" : hurt ? "hurt" : "flung" };
    mv.ticks = mv.t + SPIT_TICKS;
    return;
  }
  prey.pos = { x: unit.pos.x, y: unit.pos.y + 1 };
  if (held % ACID_EVERY === 0) ctx.dealDamage(prey, blow(unit, ACID), unit);
}

/** One leap: down on whoever stands thickest. */
function leap(unit: Unit, foes: readonly Unit[], hop: number): Begins | null {
  const to = thickest(unit, foes, 420, BOUNCE_R);
  if (!to) return null;
  const off = BOUNCE_CROUCH[hop];
  const aim = inRoom(to.pos, 40);
  return { ticks: off + BOUNCE_AIR + (hop === BOUNCES - 1 ? BOUNCE_FLAT : 3), stopBefore: off, aim, hop, air: [off, off + BOUNCE_AIR], mark: { kind: "leap", pos: aim, r: BOUNCE_R, at: off + BOUNCE_AIR } };
}
function bounce(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const [off, down] = mv.air!;
  if (mv.t >= off && mv.t < down) unit.pos = onAir(mv);
  // The blow counts as he touches down, a tick before he is solid again: he stands his
  // ground, so from then on whoever is under him is pushed out from under him.
  if (mv.t === down - 1) {
    for (const e of ctx.enemies) {
      if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
      ctx.dealDamage(e, blow(unit, BOUNCE), unit);
      if (up(e)) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: 0.4 }));
    }
  }
  if (mv.t !== mv.ticks - 1 || mv.hop! >= BOUNCES - 1) return;
  const again = leap(unit, ctx.enemies, mv.hop! + 1);
  if (again) unit.bossMove = { id: "big_bounce", t: 0, from: at(unit.pos), ...again };
}

function callHome(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const rare = unit.rare!;
  if (mv.t < CALL_GOES) return;
  const small = ctx.allies.filter((a) => a.defId === "slime_clone");
  if (mv.t === CALL_GOES) {
    mv.gain = 0;
    const runs = (a: Unit): void => {
      a.comesHome = unit.uid;
      a.post = at(unit.pos);
      a.moveSpeed = GROWS.runs;
    };
    small.forEach(runs);
    for (let i = small.length; i < GROWS.sheds; i++) {
      // Off to the sides and behind it first: a way to go for all of them.
      const a = Math.PI * (1.15 + (i * 2.1) / GROWS.sheds) + (ctx.enemies.length % 2) * 0.4;
      const to = inRoom({ x: unit.pos.x + Math.cos(a) * GROWS.out, y: unit.pos.y - Math.sin(a) * GROWS.out }, 40);
      ctx.spawnUnit("slime_clone", unit.team, to, (u) => {
        called(unit, u, GROWS.life, 0.4);
        runs(u);
      }, true);
    }
    return;
  }
  if (mv.t === CALL_GOES + 1) return;
  let left = 0;
  for (const a of small) {
    if (a.comesHome !== unit.uid) continue;
    if (dist(a.pos, unit.pos) > unit.radius + a.radius + 8) {
      left++;
      continue;
    }
    ctx.devour(a);
    ctx.heal(unit, Math.round(whole(unit) * by(unit, HOME)));
    mv.gain!++;
    mv.hitAt = mv.t;
    if ((rare.grown ?? 0) >= GROWS.most) continue;
    rare.grown = (rare.grown ?? 0) + 1;
    unit.damage = Math.round(unit.damage * (1 + GROWS.blow));
  }
  if (left === 0 && !mv.over) {
    mv.over = { t: mv.t, how: mv.gain! > 0 ? "fed" : "missed" };
    mv.ticks = mv.t + 12;
  }
}
/** Whoever has not made it by now is on its own again. */
function letRun(unit: Unit, ctx: KitCtx): void {
  for (const a of ctx.allies) {
    if (a.comesHome !== unit.uid) continue;
    a.comesHome = undefined;
    a.post = undefined;
  }
}

export const rareSlimeKit = rareKit(
  slimeKit,
  [
    { id: "swallow", every: 13, start: (unit, ctx) => {
      const prey = nearest(unit, ctx.enemies).find(catchable);
      return prey && dist(unit.pos, prey.pos) < 210 ? { ticks: GULP_SHUTS + BELLY_HOLDS + 20, stopBefore: GULP_LEAPS, aim: at(prey.pos), wants: prey.uid } : null;
    }, step: swallow },
    { id: "big_bounce", every: 12, start: (unit, ctx) => leap(unit, ctx.enemies, 0), step: bounce },
    { id: "pull_together", every: 17, start: (unit) => (unit.hp < unit.maxHp * 0.92 ? { ticks: CALL_MOST, stopBefore: CALL_GOES, aim: { x: unit.pos.x, y: unit.pos.y + 1 } } : null), step: callHome },
  ],
  {
    onTick(unit, ctx) {
      if (unit.bossMove?.id !== "pull_together") letRun(unit, ctx);
    },
    onDeath: letRun,
    // Tapped loose: it is spat out at once.
    tornFree(unit, prey) {
      const mv = unit.bossMove!;
      mv.preyUid = undefined;
      mv.over = { t: mv.t, how: "hurt" };
      mv.ticks = mv.t + SPIT_TICKS;
      leapFree(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 104);
    },
  }
);
