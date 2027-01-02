// The King's Hand: the stranger beside the gate who has the ninth seal (data/yard). He is the boss of
// that one fight, but he fights like a rare: moves in turn, and marks that ask for one nobody has
// seen yet (`Unit.rare`, stamped by the WaveController). The user picked his moves, 2026-12-29:
// docs/road-to-legendary-plan.md.
//   He is quick - he does not walk to anybody far off: a blur, and he is there (`blur`).
//   Quicker Than Sight - five lines light up, end to end; then he is through all of them.
//   Through the Shadow - he sinks into his own burning shadow, it slides to somebody, he comes up
//     behind and stabs. Tapped in time it turns round and blocks (engine/Taps "block"), and he reels.
//   Two of Them - chains round one of them (sixteen taps), a bolt that stuns another (eight).
//   The Cracked Seal - he holds up the ninth seal and cracks it: a rift beside him, and imps climb
//     out until it is tapped shut ("shut") or the seal is struck out of his hand.
//   Cloak of Fire - he spins, and his cloak drags them in and burns them, until they leap clear.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "../UnitKit";
import { FIELD_WIDTH } from "@/utils/constants";
import { dir, dist } from "@/utils/math";
import { inMark } from "../../BossMoves";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import {
  BLUR_REST, BLUR_TICKS, CHAINED_SEC, CHAINED_TAPS, CUTS, CUTS_GO, CUTS_TICKS, CUT_EACH, CUT_FAR, CUT_LIT, CUT_R, CUT_TICKS, IMPS, IMP_EVERY, IMP_IN, KNOCKED_TICKS, REELS, RIFT_ASIDE,
  RIFT_OPEN, RIFT_OPENS, SEAL_LEAVES, SEAL_SHUTS, SHADOW_REACH, SHADOW_RISES, SHADOW_STABS, SHADOW_THERE, SINK_TICKS, STRIKE_TICKS, STUNNED_SEC, TWO_LANDS, TWO_THROWS, TWO_TICKS, WHIRL_BURNS,
  WHIRL_ENDS, WHIRL_GOES, WHIRL_R, WHIRL_REACH, WHIRL_TICKS,
} from "./handBeats";
import { at, band, inReach, inRoom, lost, middle, rareKit, reach, span, toWall, up, wayTo } from "./moves";

/** What each does, in times his own blow. */
export const BLOW = { cut: 1.15, stab: 3.4, bolt: 0.8, whirl: 0.42, burn: 0.1 };
/** Reeling after a blocked stab, or without his seal, he takes so many times as much. */
const OPEN = 1.5;
/** Part of his life (as it was before BossStrength made more of it) that has to go before the
 *  seal flies out of his hand. */
const LOOSENS = 0.14;
/** His imps: part of his life, and of his blow; and no more of them than this at once. */
const IMP = { life: 0.016, hits: 0.3, most: 9 };
/** Field px a tick at the middle of the whirl; half as much at its far edge. */
const DRAGS = 5.4;

/** He comes to a stop so far short of whoever he goes for. */
const SHORT = 46;
const imps = (unit: Unit, ctx: KitCtx): number => ctx.allies.filter((a) => a.master === unit.uid && up(a)).length + (unit.demon?.coming.length ?? 0);

/** Somebody far off: he is there before he is seen to go. */
function blur(unit: Unit, ctx: KitCtx): void {
  const prey = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
  if (!prey || !inReach(prey) || prey.heldBy || dist(unit.pos, prey.pos) < 120) return;
  const v = dir(unit.pos, prey.pos);
  const far = dist(unit.pos, prey.pos) - SHORT;
  unit.bossMove = { id: "blur", t: 0, ticks: BLUR_TICKS + 1, stopBefore: 0, from: at(unit.pos), aim: { x: unit.pos.x + v.x * far, y: unit.pos.y + v.y * far }, air: [0, BLUR_TICKS] };
  unit.chargeTicks = 0;
  unit.demon!.turn = BLUR_REST;
}
const along = (unit: Unit, a: Vec2, b: Vec2, k: number): void => {
  unit.pos = { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k };
};

// --- Quicker Than Sight ---------------------------------------------------------------------------

/** From one of them through the next, five times over: nobody twice running, if there are others. */
function lines(unit: Unit, ctx: KitCtx): BossMove["marks"] {
  const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.growth);
  const seen = new Map<string, number>();
  let from = at(unit.pos);
  let last = "";
  return Array.from({ length: CUTS }, (_, i) => {
    const next = [...foes].sort((a, b) => (seen.get(a.uid) ?? 0) - (seen.get(b.uid) ?? 0) || Number(a.uid === last) - Number(b.uid === last) || dist(from, a.pos) - dist(from, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
    const goal = next?.pos ?? { x: FIELD_WIDTH / 2, y: 380 };
    let to = toWall(from, wayTo(from, goal), CUT_FAR);
    if (span(from, to) < 90) to = toWall(from, wayTo(from, { x: FIELD_WIDTH / 2, y: 380 }), CUT_FAR);
    to = inRoom(to, 46);
    if (next) seen.set((last = next.uid), (seen.get(next.uid) ?? 0) + 1);
    const m = { kind: "cut" as const, pos: from, to, r: CUT_R, since: i * CUT_LIT, at: CUTS_GO + i * CUT_EACH };
    from = at(to);
    return m;
  });
}
function cuts(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const i = Math.floor((mv.t - CUTS_GO) / CUT_EACH);
  if (mv.t < CUTS_GO) {
    mv.aim = at(mv.marks![0].to!);
    return;
  }
  if (i >= CUTS) return;
  const m = mv.marks![i];
  const t = mv.t - CUTS_GO - i * CUT_EACH;
  if (t === 0) {
    [mv.from, mv.aim, mv.hop, mv.struck] = [at(m.pos), at(m.to!), i, []];
    mv.untouchable = true;
  }
  if (t >= CUT_TICKS) return;
  const was = at(unit.pos);
  along(unit, m.pos, m.to!, (t + 1) / CUT_TICKS);
  for (const e of ctx.enemies) {
    if (!inReach(e) || e.heldBy || mv.struck!.includes(e.uid) || !inMark({ pos: was, to: unit.pos, r: CUT_R }, e.pos)) continue;
    mv.struck!.push(e.uid);
    ctx.dealDamage(e, Math.round(unit.damage * BLOW.cut), unit);
  }
  if (i === CUTS - 1 && t === CUT_TICKS - 1) mv.untouchable = undefined;
}

// --- Through the Shadow -----------------------------------------------------------------------------

/** Behind it, seen from where he went down; or beside it, with a wall there. */
function behind(from: Vec2, prey: Vec2): Vec2 {
  const way = wayTo(from, prey);
  for (const turn of [0, 0.7, -0.7, 1.4, -1.4, Math.PI]) {
    const p = reach(prey, way + turn, 30);
    const q = inRoom(p, 26);
    if (Math.hypot(p.x - q.x, p.y - q.y) < 4) return p;
  }
  return inRoom(prey, 26);
}
function shadow(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.t === SINK_TICKS) mv.untouchable = mv.away = true;
  if (!prey || !up(prey)) {
    // Nobody there any more: he comes up where his shadow is.
    if (mv.t < SHADOW_RISES) mv.t = SHADOW_RISES;
    if (mv.t >= SHADOW_RISES + 4) mv.untouchable = mv.away = undefined;
    return;
  }
  if (mv.t > SINK_TICKS && mv.t <= SHADOW_RISES) {
    const to = mv.t < SHADOW_THERE ? prey.pos : behind(mv.from, prey.pos);
    along(unit, unit.pos, to, 1 / Math.max(1, (mv.t < SHADOW_THERE ? SHADOW_THERE : SHADOW_RISES) - mv.t + 1));
  }
  if (mv.t >= SHADOW_RISES) {
    [mv.from, mv.aim] = [at(unit.pos), at(prey.pos)];
    // (It stands where it is while he does it.)
    prey.runTo = undefined;
  }
  if (mv.t === SHADOW_RISES + 4) mv.untouchable = mv.away = undefined;
  if (mv.t !== SHADOW_STABS) return;
  if (mv.parried) {
    mv.over = { t: mv.t, how: "missed" };
    mv.ticks = mv.t + REELS;
    ctx.spawnFloatingText(prey, "Blocked!", "heal");
    prey.targetUid = unit.uid;
  } else if (inReach(prey) && !prey.heldBy && dist(unit.pos, prey.pos) < SHADOW_REACH) {
    mv.struck = [prey.uid];
    ctx.dealDamage(prey, Math.round(unit.damage * BLOW.stab), unit);
  }
}

// --- Two of Them ------------------------------------------------------------------------------------

function two(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== TWO_LANDS) return;
  mv.pair!.forEach((uid, i) => {
    const e = ctx.unitsByUid.get(uid);
    if (!e || !inReach(e) || e.heldBy) return;
    if (i) ctx.dealDamage(e, Math.round(unit.damage * BLOW.bolt), unit);
    if (!up(e)) return;
    applyEffect(e, makeEffect("stun", i
      ? { source: unit.uid, durationSec: STUNNED_SEC, taps: true }
      : { source: unit.uid, durationSec: CHAINED_SEC, taps: true, need: CHAINED_TAPS, chains: true }));
    ctx.spawnFloatingText(e, i ? "Stunned!" : "Chained!", "crit");
  });
}

// --- The Cracked Seal -------------------------------------------------------------------------------

function shutRift(unit: Unit, mv: BossMove, how: "hurt" | "missed"): void {
  mv.over = { t: mv.t, how };
  mv.ticks = mv.t + (how === "hurt" ? KNOCKED_TICKS : SEAL_LEAVES);
  unit.struggle = undefined;
}
function seal(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) return;
  if (mv.t === RIFT_OPENS) mv.life = unit.hp + unit.shieldHp;
  if (mv.t < RIFT_OPEN) return;
  if (lost(unit, mv) >= LOOSENS) {
    ctx.spawnFloatingText(unit, "He dropped it!", "crit");
    return shutRift(unit, mv, "hurt");
  }
  if (mv.t >= SEAL_SHUTS) return shutRift(unit, mv, "missed");
  const n = mv.t - RIFT_OPEN;
  if (n % IMP_EVERY !== 4 || imps(unit, ctx) >= IMP.most) return;
  const foot = mv.spots![0];
  const side = Math.floor(n / IMP_EVERY) % 2 ? 1 : -1;
  ctx.callIn("rift_imp", "out_of_rift", IMP_IN, (u) => {
    u.hp = u.maxHp = Math.max(1, Math.round(unit.maxHp * IMP.life));
    u.damage = Math.max(1, Math.round(unit.damage * IMP.hits));
    u.damageTakenMult = unit.damageTakenMult;
    u.carryDamage = unit.carryDamage;
    u.master = unit.uid;
  }, { x: foot.x + side * 16, y: foot.y + 34 });
  unit.demon!.coming.push(IMP_IN);
}

// --- Cloak of Fire ----------------------------------------------------------------------------------

function whirl(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < WHIRL_GOES || mv.t >= WHIRL_ENDS) return;
  const m = mv.marks![1];
  for (const e of ctx.enemies) {
    // Whoever leaps clear is through with it.
    if (e.thrown?.leap && !mv.struck!.includes(e.uid)) mv.struck!.push(e.uid);
    if (!inReach(e) || e.heldBy || e.growth || e.moveSpeed <= 0) continue;
    const d = span(e.pos, unit.pos);
    if (d < WHIRL_REACH && d > 44 && !mv.struck!.includes(e.uid)) {
      const v = dir(e.pos, unit.pos);
      const pull = DRAGS * (1 - 0.5 * (d / WHIRL_REACH));
      e.pos = { x: e.pos.x + v.x * pull, y: e.pos.y + v.y * pull };
    }
    if ((mv.t - WHIRL_GOES) % WHIRL_BURNS !== WHIRL_BURNS - 1 || !inMark(m, e.pos)) continue;
    ctx.dealDamage(e, Math.round(unit.damage * BLOW.whirl), unit);
    if (up(e)) applyEffect(e, makeEffect("burn", { source: unit.uid, durationSec: 3, damagePerTick: Math.max(1, Math.round(unit.damage * BLOW.burn)), tickIntervalSec: 0.5 }));
  }
}

const base: UnitKit = { roleClass: "melee" };
const more: UnitKit = {
  onTick(unit, ctx) {
    const d = (unit.demon ??= { turn: 0, coming: [] });
    d.coming = d.coming.map((n) => n - 1).filter((n) => n > 0);
    if (d.turn > 0) d.turn--;
    else if (!unit.bossMove && !unit.thrown) blur(unit, ctx);
  },
  modifyIncomingDamage: (unit, amount) => (unit.bossMove?.over ? amount * OPEN : amount),
};

export const kingsHandKit = rareKit(base, [
  { id: "cuts", every: 9, start: (unit, ctx) => {
    if (!band(unit, ctx.enemies).some(inReach)) return null;
    const marks = lines(unit, ctx)!;
    return { ticks: CUTS_TICKS, stopBefore: CUTS_GO, aim: at(marks[0].to!), struck: [], marks };
  }, step: cuts },
  { id: "through_shadow", every: 9, start: (unit, ctx) => {
    // The softest of them: he does not waste it on a shield.
    const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.heldBy && !e.growth && !e.effects.some((x) => x.taps));
    const prey = [...foes].sort((a, b) => a.maxHp - b.maxHp || (a.uid < b.uid ? -1 : 1)).slice(0, 2)[Math.floor(ctx.rng.next() * Math.min(2, foes.length))];
    return prey ? { ticks: STRIKE_TICKS, stopBefore: SHADOW_STABS, aim: { x: prey.pos.x, y: prey.pos.y + 0.01 }, wants: prey.uid } : null;
  }, step: shadow },
  { id: "two_of_them", every: 19, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter((e) => inReach(e) && !e.heldBy && !e.effects.some((x) => x.taps));
    if (foes.length < 2) return null;
    // Whoever is on him, and one of the others. The chain comes out of his left hand, the bolt out of
    // his right: so the one on his left gets the chain.
    const [one, ...rest] = foes;
    const other = rest[Math.floor(ctx.rng.next() * rest.length) % rest.length];
    // (Of two he leaves one to fight.)
    const pair = foes.length > 2 ? [one, other] : [one];
    const aim = middle(pair);
    const v = dir(unit.pos, aim);
    const left = (e: Unit): number => (e.pos.x - unit.pos.x) * v.y - (e.pos.y - unit.pos.y) * v.x;
    if (pair.length > 1 && left(pair[0]) < left(pair[1])) pair.reverse();
    return { ticks: TWO_TICKS, stopBefore: TWO_THROWS, aim, pair: pair.map((e) => e.uid) };
  }, step: two },
  { id: "cracked_seal", every: 21, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies);
    if (foes.length === 0) return null;
    // Beside him, where the fewest of them stand: it has to be seen, and tapped.
    const room = (p: Vec2): number => Math.min(...foes.map((e) => dist(p, e.pos)), dist(p, unit.pos) + 20);
    const spot = [[1, 6], [-1, 6], [1, -44], [-1, -44], [1, 50], [-1, 50]]
      .map(([side, y]) => inRoom({ x: unit.pos.x + side * RIFT_ASIDE, y: Math.max(170, Math.min(560, unit.pos.y + y)) }, 52))
      .reduce((a, b) => (room(b) > room(a) + 0.01 ? b : a));
    return { ticks: SEAL_SHUTS + SEAL_LEAVES, stopBefore: RIFT_OPENS, aim: middle(foes), spots: [spot] };
  }, step: seal },
  { id: "cloak_of_fire", every: 15, start: (unit, ctx) => {
    if (!ctx.enemies.some((e) => inReach(e) && span(e.pos, unit.pos) < WHIRL_REACH)) return null;
    const m = { kind: "whirl" as const, pos: at(unit.pos), r: WHIRL_R };
    return { ticks: WHIRL_TICKS, stopBefore: WHIRL_GOES, aim: { x: unit.pos.x, y: unit.pos.y + 60 }, struck: [], marks: [{ ...m, at: WHIRL_GOES }, { ...m, since: WHIRL_GOES, at: WHIRL_ENDS, now: true }] };
  }, step: whirl },
], more, {
  blur: (unit, mv) => {
    if (mv.t < BLUR_TICKS) along(unit, mv.from, mv.aim, (mv.t + 1) / BLUR_TICKS);
  },
});

/** The rift he has open, for whoever taps it (engine/Taps). */
export const openRift = (u: Unit): Vec2 | null => {
  const mv = u.state !== "dead" ? u.bossMove : undefined;
  return mv?.id === "cracked_seal" && !mv.over && mv.t >= RIFT_OPEN ? mv.spots![0] : null;
};
export const tapsRiftShut = (u: Unit): void => shutRift(u, u.bossMove!, "missed");
/** Whom he is about to stab from behind, as long as a tap still helps. */
export const stabs = (u: Unit): string | null => {
  const mv = u.state !== "dead" ? u.bossMove : undefined;
  return mv?.id === "through_shadow" && !mv.over && !mv.parried && mv.t >= SINK_TICKS && mv.t < SHADOW_STABS ? mv.wants ?? null : null;
};
