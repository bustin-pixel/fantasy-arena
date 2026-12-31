// The Penitent, as the rare of the Fallen Cathedral: Flash Heal and Renew as before.
//   The call — "he should summon units from the fallen cathedral as well" (the user): a
//     Heretic Zealot bursts through the doors, a Grave Chorister rises from its grave.
//   Ash Feathers — a fan of them, which stick in the floor and then fly back to him.
//   Last Rites — he kneels over two of the fallen of this room, and they stand up again.
//   Chains of Guilt — two are pinned where they stand, until he has been hurt enough.
//   The Fall — up out of reach, a shadow on the floor, and down.
import type { BossMove, MarkShape, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { priestKit } from "../priest";
import { along, inMark, leapFree, thickest, throwClear } from "../../BossMoves";
import { dist } from "@/utils/math";
import { catchable } from "../direAlpha";
import { unmoved } from "../../StatusEffectSystem";
import {
  CHAINS_CATCH, CHAINS_EVERY, CHAINS_HOLD, CHAINS_LEFT, CRY_HEARD, CRY_TICKS, FALL_GONE, FALL_LANDS, FALL_R, FALL_TICKS, FALLEN_IN, FEATHER_APART, FEATHER_FAR, FEATHER_R,
  FEATHERS, FEATHERS_FLY, FEATHERS_HOME, FEATHERS_OUT, FEATHERS_TICKS, RITES_HEARD, RITES_TICKS,
} from "./beats";
import { at, band, blow, called, inReach, inRoom, lost, middle, rareKit, toWall, up, wayTo, type Power } from "./moves";

const ZEALOT = { life: 0.13, hits: 1.1 };
const CHORISTER = { life: 0.1, hits: 1 };
const FEATHER: Power = [1.15, 1.5, 1.7];
const RITES = { two: 2, life: 0.5 };
const CHAINS: Power = [0.4, 0.5, 0.58];
const CHAINS_BREAK = 0.05;
/** So much farther from him lands whoever is tapped loose. */
const CHAINS_OUT = 34;
const FALL: Power = [2.2, 2.8, 3.2];

const ownCalled = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.guards === unit.uid);

function call(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== CRY_HEARD) return;
  const mine = (n: { life: number; hits: number }) => (u: Unit): void => {
    called(unit, u, n.life, n.hits);
    u.guards = unit.uid;
  };
  ctx.callIn("heretic_zealot", "zealot", FALLEN_IN[0], mine(ZEALOT));
  ctx.callIn("grave_chorister", "chorister", FALLEN_IN[1], mine(CHORISTER));
}

/** How far out along their lines the feathers are. */
export function featherAt(t: number): number {
  if (t < FEATHERS_FLY) return 0;
  if (t < FEATHERS_HOME) return Math.min(1, (t - FEATHERS_FLY) / FEATHERS_OUT);
  return Math.max(0, 1 - (t - FEATHERS_HOME) / FEATHERS_OUT);
}
function feathers(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === FEATHERS_HOME) mv.struck = [];
  const [was, is] = [featherAt(mv.t - 1), featherAt(mv.t)];
  if (was === is) return;
  const [lo, hi] = [Math.min(was, is) - 0.03, Math.max(was, is) + 0.03];
  for (const m of mv.marks!.slice(0, FEATHERS)) {
    for (const e of ctx.enemies) {
      const u = along(m, e.pos);
      if (!inReach(e) || mv.struck!.includes(e.uid) || !inMark(m, e.pos, 3) || u < lo || u > hi) continue;
      mv.struck!.push(e.uid);
      ctx.dealDamage(e, blow(unit, FEATHER), unit);
    }
  }
}

/** Who of them lies there and can be called back: the latest to fall first. */
const fallen = (unit: Unit, ctx: KitCtx): Unit[] =>
  [...ctx.unitsByUid.values()].filter((u) => u.team === unit.team && u !== unit && u.state === "dead" && !u.eaten && !u.growth && !u.rare && !u.bossTier && !SUMMONED_UNIT_IDS.has(u.defId) && !getUnitDef(u.defId).immovable).reverse();

function rites(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== RITES_HEARD) return;
  for (const uid of mv.ties!) {
    const u = ctx.unitsByUid.get(uid);
    if (u && !up(u)) ctx.revive(u, RITES.life);
  }
}

function guilt(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over || mv.t < CHAINS_CATCH) return;
  if (mv.t === CHAINS_CATCH) {
    mv.life = unit.hp + unit.shieldHp;
    mv.holds = mv.ties!.filter((uid) => catchable(ctx.unitsByUid.get(uid)));
    for (const uid of mv.holds) {
      const e = ctx.unitsByUid.get(uid)!;
      e.heldBy = unit.uid;
      e.chargeTicks = 0;
      e.castTicks = e.castTicksMax = 0;
      e.castTargetUid = null;
      ctx.spawnFloatingText(e, "Chained!", "crit");
    }
  }
  const held = (mv.holds ?? []).filter((uid) => up(ctx.unitsByUid.get(uid) ?? unit) && ctx.unitsByUid.get(uid)?.heldBy === unit.uid);
  mv.holds = held;
  const hurt = lost(unit, mv) >= CHAINS_BREAK;
  if (hurt || held.length === 0 || mv.t >= CHAINS_CATCH + CHAINS_HOLD) {
    if (hurt) for (const uid of held) ctx.spawnFloatingText(ctx.unitsByUid.get(uid)!, "Free!", "heal");
    mv.over = { t: mv.t, how: hurt ? "hurt" : "fed" };
    mv.ties = held;
    mv.holds = [];
    mv.ticks = mv.t + CHAINS_LEFT;
    return;
  }
  if (mv.t === CHAINS_CATCH || (mv.t - CHAINS_CATCH) % CHAINS_EVERY !== 0) return;
  mv.hitAt = mv.t;
  for (const uid of held) ctx.dealDamage(ctx.unitsByUid.get(uid)!, blow(unit, CHAINS), unit);
}

function fall(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === FALL_GONE) {
    const to = thickest(unit, ctx.enemies, 900, FALL_R);
    mv.away = mv.untouchable = true;
    mv.aim = inRoom(to?.pos ?? unit.pos, 54);
    mv.mark = { kind: "fall", pos: mv.aim, r: FALL_R, since: FALL_GONE + 1, at: FALL_LANDS };
  }
  if (mv.t !== FALL_LANDS) return;
  unit.pos = at(mv.aim);
  mv.away = mv.untouchable = undefined;
  mv.aim = { x: unit.pos.x, y: unit.pos.y + 1 };
  for (const e of ctx.enemies) {
    if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
    ctx.dealDamage(e, blow(unit, FALL), unit);
    if (up(e) && !e.heldBy && !unmoved(e)) throwClear(e, unit.pos, 138);
  }
}

export const rarePenitentKit = rareKit(priestKit, [
  { id: "ash_feathers", every: 9, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies);
    if (foes.length === 0) return null;
    const way = wayTo(unit.pos, middle(foes));
    const lanes: Omit<MarkShape, "at">[] = Array.from({ length: FEATHERS }, (_, i) => ({ kind: "feather", pos: at(unit.pos), to: toWall(unit.pos, way + (i - (FEATHERS - 1) / 2) * FEATHER_APART, FEATHER_FAR), r: FEATHER_R }));
    return { ticks: FEATHERS_TICKS, stopBefore: FEATHERS_FLY, aim: middle(foes), struck: [], marks: [...lanes.map((m) => ({ ...m, at: FEATHERS_FLY })), ...lanes.map((m) => ({ ...m, since: FEATHERS_FLY + FEATHERS_OUT, at: FEATHERS_HOME }))] };
  }, step: feathers },
  { id: "call_the_fallen", every: 20, start: (unit, ctx) => (ownCalled(unit, ctx).length < 2 ? { ticks: CRY_TICKS, stopBefore: CRY_HEARD, aim: { x: unit.pos.x, y: unit.pos.y + 1 } } : null), step: call },
  { id: "chains_of_guilt", every: 13, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter(catchable);
    if (foes.length < 2) return null;
    // Those who hit hardest.
    const two = [...foes].sort((a, b) => b.damage / b.attackSpeed - a.damage / a.attackSpeed || (a.uid < b.uid ? -1 : 1)).slice(0, 2);
    return { ticks: CHAINS_CATCH + CHAINS_HOLD + CHAINS_LEFT + 4, stopBefore: CHAINS_CATCH, aim: middle(two), ties: two.map((e) => e.uid) };
  }, step: guilt },
  { id: "the_fall", every: 12, start: (unit, ctx) => {
    const to = thickest(unit, ctx.enemies, 900, FALL_R);
    return to ? { ticks: FALL_TICKS, stopBefore: 8, aim: at(to.pos) } : null;
  }, step: fall },
  { id: "last_rites", every: 22, start: (unit, ctx) => {
    const two = fallen(unit, ctx).slice(0, RITES.two);
    return two.length > 0 && unit.hp < unit.maxHp * 0.85 ? { ticks: RITES_TICKS, stopBefore: RITES_HEARD, aim: { x: unit.pos.x, y: unit.pos.y + 1 }, ties: two.map((u) => u.uid) } : null;
  }, step: rites },
], {
  // One of them is tapped out of the chains: he keeps the other.
  tornFree(unit, prey) {
    const mv = unit.bossMove!;
    mv.holds = mv.holds!.filter((uid) => uid !== prey.uid);
    leapFree(prey, unit.pos, dist(unit.pos, prey.pos) + CHAINS_OUT);
  },
});
