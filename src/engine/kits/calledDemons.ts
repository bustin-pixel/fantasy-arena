// The demons of the rift on our side: a Legendary Warlock calls them (kits/warlock). Each of them
// fights as it does down there (kits/demons, giantDemons, princeCourt, wingedFiend) with a
// little less health and a little less of a blow (data/units CALLED_STRENGTH), and stays when he
// falls. What is different:
//   Pit Brute       its fists hit whoever stands beside its target too, and throw nobody about
//   Blood Priestess  sends her blood to whoever of the warband is hurt most
//   Shield Bearers   go for whoever goes for the Warlock, and take part of what is meant for him
//   Blood Bats       bring him what they drink
import type { Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { inMark, isAirborne } from "../BossMoves";
import { targetable, updateTarget } from "../TargetingSystem";
import { isAhead, nearestTo } from "./calledBeats";
import { ashCrawlerKit, lavaSpitterKit, lostSoulKit } from "./giantDemons";
import { hellhoundKit, riftImpKit } from "./demons";
import { bloodBatKit, bloodPriestessKit, courtJesterKit, shieldBearerKit } from "./princeCourt";
import { HEAL_BEGINS, HEAL_EVERY, HEAL_TICKS } from "./rares/princeBeats";
import { wingedFiendKit } from "./wingedFiend";

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (u: Unit | undefined): u is Unit => !!u && u.state !== "dead";
const callerOf = (unit: Unit, ctx: KitCtx): Unit | undefined => {
  const by = unit.spawnedBy ? ctx.unitsByUid.get(unit.spawnedBy) : undefined;
  return up(by) ? by : undefined;
};

/** She has thrown at a foe before she turns back to heal somebody: else she would go round on the spot. */
const FIRST_GIFT = secToTicks(2.5);

/** So much farther away somebody may be who stands before it, when it is out and its foe has gone past it. */
const RATHER = 90;
/** First out of the floor, where it can be hit but does nothing. It looks already at whom it will go for
 *  (kits/warlock). It never turns round there: if that one falls or has moved on, it takes who is before it. */
const outOfTheRift = (kit: UnitKit, own: Partial<UnitKit> = {}): UnitKit => ({
  ...kit,
  ...own,
  ownTurn(unit, ctx) {
    if (!unit.climbs) return false;
    unit.climbs--;
    unit.attackCooldown = Math.max(unit.attackCooldown, 6);
    if (own.fireAbility) unit.abilityCooldown = FIRST_GIFT;
    const foe = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
    const { cameUp } = unit;
    if (cameUp && (!up(foe) || (!unit.climbs && !isAhead(unit.pos, cameUp.looks, foe.pos)))) {
      const before = nearestTo(unit.pos, ctx.enemies.filter((e) => targetable(e) && isAhead(unit.pos, cameUp.looks, e.pos)));
      if (before && (!up(foe) || dist(before.pos, unit.pos) < dist(foe.pos, unit.pos) + RATHER)) unit.targetUid = before.uid;
    }
    if (!up(unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined)) updateTarget(unit, ctx.unitsByUid, ctx.enemies);
    return true;
  },
});

/** Shoulder to shoulder is 64. */
const SMASH = { r: 68, beside: 0.6 };
const brute: UnitKit = {
  roleClass: "melee",
  onAfterAttack(unit, target, ctx) {
    for (const e of ctx.enemies)
      if (e !== target && up(e) && !isAirborne(e) && !e.heldBy && e.spreeTicks <= 0 && inMark({ pos: target.pos, r: SMASH.r }, e.pos)) ctx.dealDamage(e, Math.round(unit.damage * SMASH.beside), unit);
  },
};

/** Part of the life of whoever gets it in each of six drops; and only somebody who misses some. */
const DROP = 0.02;
const HURT = 0.85;
const priestess: Partial<UnitKit> = {
  onTick: undefined,
  fireAbility(ctx) {
    const { unit } = ctx;
    const part = (u: Unit): number => u.hp / u.maxHp;
    const [who] = ctx.allies
      .filter((a) => up(a) && !SUMMONED_UNIT_IDS.has(a.defId) && !a.heldBy && part(a) < HURT)
      .sort((a, b) => part(a) - part(b) || (a.uid < b.uid ? -1 : 1));
    if (!who) return false;
    unit.bossMove = { id: "blood_heal", t: 0, ticks: HEAL_TICKS, stopBefore: 0, from: at(unit.pos), aim: at(who.pos), wants: who.uid };
    return true;
  },
  stepMove(_unit, mv, ctx) {
    const who = ctx.unitsByUid.get(mv.wants!);
    if (!up(who)) return;
    mv.aim = at(who.pos);
    if (mv.t >= HEAL_BEGINS && mv.t < HEAL_TICKS - 6 && (mv.t - HEAL_BEGINS) % HEAL_EVERY === 0) ctx.heal(who, Math.max(1, Math.round(who.maxHp * DROP)));
  },
};

/** What each of them takes of a blow that is meant for him, as long as it is so near; and how near to him a
 *  foe has to come for them to turn on it. */
export const GUARDS = 190;
const SOAKS = { part: 0.25, within: 130, guards: GUARDS };
export function bearersTake(unit: Unit, amount: number, source: Unit, ctx: KitCtx): number {
  let left = amount;
  for (const a of ctx.allies) {
    if (a.defId !== "pact_bearer" || a.spawnedBy !== unit.uid || !up(a) || a.climbs || a.heldBy || dist(a.pos, unit.pos) > SOAKS.within) continue;
    const his = Math.floor(amount * SOAKS.part);
    if (his <= 0) continue;
    left -= his;
    ctx.dealDamage(a, his, source);
  }
  return left;
}
const bearer: Partial<UnitKit> = {
  onTick(unit, ctx) {
    const by = callerOf(unit, ctx);
    const near = by ? ctx.enemies.filter((e) => up(e) && e.targetUid === by.uid && dist(e.pos, by.pos) < SOAKS.guards) : [];
    unit.hunts = near.sort((a, b) => dist(a.pos, by!.pos) - dist(b.pos, by!.pos) || (a.uid < b.uid ? -1 : 1))[0]?.uid;
  },
};

/** So many bites and it is full; and what that is worth to him, in parts of his life. */
const FULL = 2;
const BRINGS = 0.05;
const bat: Partial<UnitKit> = {
  onTick(unit, ctx) {
    if (!unit.comesHome) return;
    const by = callerOf(unit, ctx);
    if (by) {
      unit.post = at(by.pos);
      if (dist(unit.pos, by.pos) > by.radius + 14) return;
      ctx.heal(by, Math.max(1, Math.round(by.maxHp * BRINGS)));
    }
    unit.comesHome = unit.post = undefined;
    unit.bossStacks = 0;
  },
  onAfterAttack(unit, _target, ctx) {
    if (unit.comesHome) return;
    unit.bossStacks = Math.min(FULL, unit.bossStacks + 1);
    const by = callerOf(unit, ctx);
    if (by && by.hp < by.maxHp && unit.bossStacks >= FULL) unit.comesHome = by.uid;
  },
};

export const calledKits: Readonly<Record<string, UnitKit>> = {
  pact_hound: outOfTheRift(hellhoundKit),
  pact_imp: outOfTheRift(riftImpKit),
  pact_fiend: outOfTheRift(wingedFiendKit),
  pact_crawler: outOfTheRift(ashCrawlerKit),
  pact_soul: outOfTheRift(lostSoulKit),
  pact_brute: outOfTheRift(brute),
  pact_spitter: outOfTheRift(lavaSpitterKit),
  pact_priestess: outOfTheRift(bloodPriestessKit, priestess),
  pact_bearer: outOfTheRift(shieldBearerKit, bearer),
  pact_bat: outOfTheRift(bloodBatKit, bat),
  pact_jester: outOfTheRift(courtJesterKit),
};
