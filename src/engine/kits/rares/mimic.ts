// The mimic: one of a treasure room's three chests was none (data/roomSecrets). It stands
// up on long wrong legs, with long wrong arms, and fights the whole warband by itself.
//   Tongue Lash — along a line on the floor, at whoever is farthest: hauled into its teeth.
//   Snap Shut — the lid goes down and hardly anything gets through; it bursts open and
//     bites all round, and then hangs open for a while: that is when to hit it.
//   Coin Spit — a fan of sharp gold.
//   Spider Crawl (Hard, Elite) — down on all fours and round the edge of the room, then on
//     top of the weakest of them from the other side.
//   Too Many Arms (Elite) — four more from behind it, each with somebody in it. One after
//     another goes up to its mouth, is bitten and spat out. Whoever waits his turn can still
//     fight, and enough of that makes it let go.
// Everything is shown first, and nothing holds it (BOSS_WARDS, data/units).
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "../UnitKit";
import { getUnitDef } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { along, inMark, leapTo, MARK_DEPTH, onAir, throwClear } from "../../BossMoves";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import {
  ARMS, ARMS_BURST, ARMS_HAUL, ARMS_LEFT, ARMS_MOST, ARMS_R, ARMS_WAITS, COINS_FLY, COINS_HALF, COINS_R, COINS_TICKS, CRAWL_DROPS, CRAWL_LANDS, CRAWL_LEAPS,
  CRAWL_R, CRAWL_TICKS, MEAL_BITE, MEAL_NEXT, MEAL_OUT, MEAL_UP, SHUT_BURSTS, SHUT_CLOSES, SHUT_LIT, SHUT_R, SHUT_TICKS, TONGUE_BITES, TONGUE_GOES, TONGUE_HAULS, TONGUE_LETS_GO, TONGUE_LONG, TONGUE_MISSED, TONGUE_OUT, TONGUE_R, TONGUE_TICKS, WAKE_BITES, WAKE_STANDS, WAKE_TICKS,
} from "./beats";
import { at, band, blow, inReach, inRoom, lost, nearest, rareKit, reach, span, toWall, up, wayTo, type Power } from "./moves";

const WAKE: Power = [0.9, 1, 1.1];
const WAKE_FAR = 92;
const TONGUE: Power = [2.1, 2.5, 2.8];
const SHUT: Power = [1.7, 2.1, 2.3];
/** How much gets through the lid; and through the teeth while it hangs open. */
const SHUT_LETS = 0.12;
const GAPES = 1.5;
const COINS: Power = [1.4, 1.7, 1.9];
const CRAWL: Power = [0, 2.3, 2.6];
const CRAWL_LETS = 0.5;
const BITES: Power = [0, 0, 1.8];
const ARMS_LET_GO = 0.11;
/** Tapped loose: so much farther from it than he was, and at least so far. */
const TORN = 44;
const TORN_TO = 104;

const hittable = (e: Unit): boolean => inReach(e) && !e.heldBy;

/** It wakes as it was tapped: this is its first move, and it makes it once. */
export const wakes = (unit: Unit): BossMove => ({
  id: "mimic_wakes", t: 0, ticks: WAKE_TICKS, stopBefore: 0, from: at(unit.pos), aim: { x: unit.pos.x, y: unit.pos.y + 1 }, untouchable: true,
});
function wake(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === WAKE_BITES) {
    // Whoever had come close to see what is in it. That makes room, too.
    for (const e of ctx.enemies) {
      if (!inReach(e) || span(unit.pos, e.pos) > WAKE_FAR) continue;
      ctx.dealDamage(e, blow(unit, WAKE), unit);
      if (up(e)) throwClear(e, unit.pos, 112);
    }
  }
  if (mv.t === WAKE_STANDS) mv.untouchable = undefined;
}

function tongue(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (mv.t === TONGUE_GOES + TONGUE_OUT) {
    // Whom it was meant for, if he is still on the line; or whoever else is, farthest out.
    const lane = mv.mark!;
    const there = ctx.enemies.filter((e) => hittable(e) && !getUnitDef(e.defId).immovable && inMark(lane, e.pos))
      .sort((a, b) => Number(b.uid === mv.wants) - Number(a.uid === mv.wants) || along(lane, b.pos) - along(lane, a.pos) || (a.uid < b.uid ? -1 : 1))[0];
    if (!there) {
      mv.over = { t: mv.t, how: "missed" };
      mv.ticks = TONGUE_MISSED;
      return;
    }
    mv.preyUid = there.uid;
    mv.caught = at(there.pos);
    mv.caughtAt = mv.t;
    there.heldBy = unit.uid;
    there.chargeTicks = 0;
    there.castTicks = there.castTicksMax = 0;
    there.castTargetUid = null;
    return;
  }
  if (!prey || prey.heldBy !== unit.uid || !mv.caught || mv.over) return;
  if (up(prey)) prey.pos = hauled(mv, unit.pos, mv.t + 1);
  if (mv.t !== TONGUE_BITES) return;
  prey.heldBy = undefined;
  mv.over = { t: mv.t, how: "fed" };
  mv.hitAt = mv.t;
  ctx.dealDamage(prey, blow(unit, TONGUE), unit);
  // (Spat out again, a step away.)
  if (up(prey)) throwClear(prey, unit.pos, 58);
}
/** Where whoever is on the tongue is, `t` ticks into it: slowly at first. */
export function hauled(mv: BossMove, home: Vec2, t: number): Vec2 {
  const from = mv.caught!;
  const p = Math.min(1, Math.max(0, (t - mv.caughtAt!) / TONGUE_HAULS)) ** 1.6;
  const l = Math.hypot(home.x - from.x, home.y - from.y) || 1;
  const far = Math.max(0, l - 26) / l;
  return { x: from.x + (home.x - from.x) * far * p, y: from.y + (home.y - from.y) * far * p };
}

function shut(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== SHUT_BURSTS) return;
  mv.hitAt = mv.t;
  for (const e of ctx.enemies) {
    if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
    ctx.dealDamage(e, blow(unit, SHUT), unit);
    if (up(e) && !e.heldBy && !getUnitDef(e.defId).immovable) throwClear(e, unit.pos, SHUT_R + 22);
  }
}

function coins(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== COINS_FLY) return;
  mv.hitAt = mv.t;
  for (const e of ctx.enemies) if (inReach(e) && inMark(mv.mark!, e.pos)) ctx.dealDamage(e, blow(unit, COINS), unit);
}

// --- all fours ---
const EDGE = { x0: 40, y0: 128, x1: 440, y1: 610 };
const [WIDE, DEEP] = [EDGE.x1 - EDGE.x0, EDGE.y1 - EDGE.y0];
const ROUND = 2 * (WIDE + DEEP);
/** So far along the edge of the room, clockwise from its upper left corner. */
function edgeAt(s: number): Vec2 {
  const q = ((s % ROUND) + ROUND) % ROUND;
  if (q < WIDE) return { x: EDGE.x0 + q, y: EDGE.y0 };
  if (q < WIDE + DEEP) return { x: EDGE.x1, y: EDGE.y0 + q - WIDE };
  if (q < 2 * WIDE + DEEP) return { x: EDGE.x1 - (q - WIDE - DEEP), y: EDGE.y1 };
  return { x: EDGE.x0, y: EDGE.y1 - (q - 2 * WIDE - DEEP) };
}
const edgeNear = (p: Vec2): number => {
  let [best, near] = [0, Infinity];
  for (let s = 0; s < ROUND; s += 10) {
    const d = dist(p, edgeAt(s));
    if (d < near) [best, near] = [s, d];
  }
  return best;
};
/** From where it stood to the edge, and a good half of the way round. */
const REACHES_EDGE = 9;
const RUNS = ROUND * 0.46;
function crawlsAt(mv: BossMove, t: number): Vec2 {
  const [start, way] = [mv.caught!, mv.hop!];
  const s0 = edgeNear(start);
  if (t <= CRAWL_DROPS) return at(start);
  const q = t - CRAWL_DROPS;
  const first = edgeAt(s0);
  if (q < REACHES_EDGE) return { x: start.x + ((first.x - start.x) * q) / REACHES_EDGE, y: start.y + ((first.y - start.y) * q) / REACHES_EDGE };
  return edgeAt(s0 + way * RUNS * ((q - REACHES_EDGE) / (CRAWL_LEAPS - CRAWL_DROPS - REACHES_EDGE)));
}
/** On from where it is now: the way it looks, and how it is drawn between two ticks. */
function goesOn(unit: Unit, mv: BossMove, here: Vec2, next: Vec2): void {
  unit.pos = here;
  if (dist(here, next) > 0.5) [mv.from, mv.aim, mv.air] = [at(here), next, [mv.t + 1, mv.t + 2]];
}
const weakest = (unit: Unit, ctx: KitCtx): Unit | undefined =>
  band(unit, ctx.enemies).filter(hittable).sort((a, b) => a.hp + a.shieldHp - (b.hp + b.shieldHp) || (a.uid < b.uid ? -1 : 1))[0];

function crawl(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  let prey = ctx.unitsByUid.get(mv.wants!);
  // (Somebody else got him: then it is the next weakest.)
  if (mv.t < CRAWL_LEAPS && (!prey || !up(prey))) {
    prey = weakest(unit, ctx);
    mv.wants = prey?.uid ?? mv.wants;
    if (mv.mark) mv.mark.follows = mv.wants;
  }
  if (prey && up(prey) && mv.mark && mv.t <= CRAWL_LEAPS) mv.mark.pos = at(prey.pos);
  if (mv.t < CRAWL_LEAPS) {
    mv.away = true;
    goesOn(unit, mv, crawlsAt(mv, mv.t), crawlsAt(mv, mv.t + 1));
    return;
  }
  if (mv.t === CRAWL_LEAPS) {
    mv.from = at(unit.pos);
    // Right behind him.
    const to = prey && up(prey) ? prey.pos : mv.mark!.pos;
    const l = dist(unit.pos, to) || 1;
    mv.aim = inRoom({ x: to.x + ((unit.pos.x - to.x) / l) * 14, y: to.y + ((unit.pos.y - to.y) / l) * 14 });
    mv.air = [CRAWL_LEAPS, CRAWL_LANDS];
  }
  if (mv.t < CRAWL_LANDS) {
    unit.pos = onAir(mv);
    return;
  }
  // It sits on him for a moment, and flings him away.
  if (mv.t === mv.ticks - 2) for (const e of ctx.enemies) if (inReach(e) && !e.heldBy && !getUnitDef(e.defId).immovable && dist(e.pos, unit.pos) < 60) throwClear(e, unit.pos, 72);
  if (mv.t !== CRAWL_LANDS) return;
  mv.away = undefined;
  mv.hitAt = mv.t;
  for (const e of ctx.enemies) {
    if (!inReach(e) || !inMark(mv.mark!, e.pos)) continue;
    ctx.dealDamage(e, Math.round(blow(unit, CRAWL) * (e.uid === mv.wants ? 1 : 0.5)), unit);
  }
}

// --- four more of them ---
/** Where it holds the one its `i`th arm has: near enough for both to reach each other. */
export function armSpot(home: Vec2, way: number): Vec2 {
  return inRoom({ x: home.x + Math.cos(way) * 52, y: home.y + Math.sin(way) * 52 * MARK_DEPTH }, 20);
}
function letGo(uid: string, unit: Unit, ctx: KitCtx): void {
  const e = ctx.unitsByUid.get(uid);
  if (e) e.effects = e.effects.filter((f) => f.type !== "snare" || f.source !== unit.uid);
}
/** Which arm's catch it eats first, and so on: from both sides in turn. */
const COURSES = [0, 3, 1, 2];
/** How high its mouth is (field units): from there they fall. */
const MOUTH_HIGH = 34;
/** Where the one it is about to eat is, `since` ticks after it took him up. From behind
 *  it he comes round its side. */
export function served(home: Vec2, spot: Vec2, since: number): Vec2 {
  const p = Math.min(1, Math.max(0, since / MEAL_UP));
  const q = p * p * (3 - 2 * p);
  const by = spot.y < home.y ? { x: home.x + (spot.x < home.x ? -90 : 90), y: home.y + 14 } : { x: (spot.x + home.x) / 2, y: (spot.y + home.y + 6) / 2 };
  const [a, b, c] = [(1 - q) ** 2, 2 * q * (1 - q), q * q];
  return { x: a * spot.x + b * by.x + c * home.x, y: a * spot.y + b * by.y + c * (home.y + 6) };
}
/** Out of its mouth again, to the side he was taken from. */
function spitOut(e: Unit, unit: Unit, spot: Vec2, far: number, high: number): void {
  const way = wayTo(unit.pos, spot);
  throwClear(e, { x: e.pos.x - Math.cos(way), y: e.pos.y - Math.sin(way) }, far, high);
}
/** Whoever is on his way to its mouth, or in it, comes down from there. */
function dropPrey(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const e = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (e && up(e) && e.heldBy === unit.uid) spitOut(e, unit, mv.caught!, 60, MOUTH_HIGH * Math.min(1, (mv.t - mv.caughtAt!) / MEAL_UP));
  mv.preyUid = undefined;
}
function arms(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t < ARMS_BURST || mv.over) return;
  if (mv.t === ARMS_BURST) {
    mv.life = unit.hp + unit.shieldHp;
    mv.struck = [];
    const got = nearest(unit, ctx.enemies).filter((e) => hittable(e) && !getUnitDef(e.defId).immovable && inMark(mv.mark!, e.pos)).slice(0, ARMS);
    if (got.length === 0) {
      mv.over = { t: mv.t, how: "missed" };
      mv.ticks = mv.t + ARMS_LEFT + 8;
      return;
    }
    // Each is kept on the side he was on, with room between them.
    const ways = got.map((e) => wayTo(unit.pos, e.pos));
    for (let n = 0; n < 12; n++) for (let i = 0; i < ways.length; i++) for (let j = 0; j < i; j++) {
      const off = Math.atan2(Math.sin(ways[i] - ways[j]), Math.cos(ways[i] - ways[j]));
      if (Math.abs(off) < 0.8) { ways[i] += off < 0 ? -0.1 : 0.1; ways[j] -= off < 0 ? -0.1 : 0.1; }
    }
    // From left to right its arms are 0 to 3, two to a side: the outer one first.
    const row = got.map((e, i) => ({ e, to: armSpot(unit.pos, ways[i]) })).sort((a, b) => a.to.x - b.to.x || (a.e.uid < b.e.uid ? -1 : 1));
    const left = Math.min(2, Math.max(row.length - 2, row.filter((r) => r.to.x < unit.pos.x).length));
    mv.ties = Array.from({ length: ARMS }, () => "");
    mv.spots = Array.from({ length: ARMS }, () => at(unit.pos));
    row.forEach(({ e, to }, n) => {
      const i = n < left ? n : ARMS - row.length + n;
      mv.ties![i] = e.uid;
      mv.spots![i] = to;
      e.thrown = { from: at(e.pos), to, t: 0, ticks: ARMS_HAUL };
      e.runTo = undefined;
      e.chargeTicks = 0;
      e.chargeTargetUid = null;
      applyEffect(e, makeEffect("snare", { source: unit.uid, durationSec: (ARMS_MOST - ARMS_BURST) / secToTicks(1) }));
      ctx.spawnFloatingText(e, "Grabbed!", "crit");
    });
    return;
  }
  // Whoever has got out of its hands by himself (a blink, a leap) is out.
  mv.ties!.forEach((uid, i) => {
    if (!uid) return;
    const e = ctx.unitsByUid.get(uid);
    if (e && up(e) && (uid === mv.preyUid ? e.heldBy === unit.uid : !!e.thrown || dist(e.pos, mv.spots![i]) < 40)) return;
    letGo(uid, unit, ctx);
    mv.ties![i] = "";
    if (uid === mv.preyUid) mv.preyUid = undefined;
  });
  const hurt = lost(unit, mv) >= ARMS_LET_GO;
  const sated = !mv.preyUid && mv.ties!.every((uid) => !uid);
  if (hurt || sated || mv.t >= ARMS_MOST) {
    for (const uid of mv.ties!) {
      if (!uid) continue;
      letGo(uid, unit, ctx);
      if (hurt) ctx.spawnFloatingText(ctx.unitsByUid.get(uid)!, "Free!", "heal");
    }
    dropPrey(unit, mv, ctx);
    mv.over = { t: mv.t, how: hurt ? "hurt" : "fed" };
    mv.ticks = mv.t + ARMS_LEFT;
    return;
  }
  mv.ties!.forEach((uid, i) => {
    const e = ctx.unitsByUid.get(uid);
    if (!e || e.thrown || uid === mv.preyUid) return;
    e.pos = at(mv.spots![i]);
    // They hit what has hold of them.
    e.targetUid = unit.uid;
  });
  const prey = mv.preyUid ? ctx.unitsByUid.get(mv.preyUid) : undefined;
  if (!prey) {
    if (mv.t < (mv.caughtAt === undefined ? ARMS_BURST + ARMS_HAUL + ARMS_WAITS : mv.caughtAt + MEAL_NEXT)) return;
    const i = COURSES.find((n) => mv.ties![n])!;
    const next = ctx.unitsByUid.get(mv.ties![i])!;
    mv.preyUid = next.uid;
    mv.caughtAt = mv.t;
    mv.caught = at(mv.spots![i]);
    mv.hop = i;
    letGo(next.uid, unit, ctx);
    next.heldBy = unit.uid;
    next.thrown = undefined;
    next.chargeTicks = 0;
    next.castTicks = next.castTicksMax = 0;
    next.castTargetUid = null;
    return;
  }
  const since = mv.t - mv.caughtAt!;
  prey.pos = served(unit.pos, mv.caught!, since + 1);
  if (since === MEAL_BITE) {
    mv.struck!.push(prey.uid);
    mv.hitAt = mv.t;
    ctx.dealDamage(prey, blow(unit, BITES), unit);
    // (What is left of him drops out of its mouth.)
    if (!up(prey)) prey.thrown = { from: at(prey.pos), to: at(prey.pos), t: 0, ticks: 1, high: MOUTH_HIGH };
  } else if (since === MEAL_OUT) {
    spitOut(prey, unit, mv.caught!, 86, MOUTH_HIGH);
    mv.ties![mv.hop!] = "";
    mv.preyUid = undefined;
  }
}

const HARDER = (unit: Unit): boolean => unit.rare!.tier !== "normal";
const own: UnitKit = { roleClass: "melee" };

export const mimicKit = rareKit(own, [
  { id: "tongue_lash", every: 7, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter(hittable);
    const prey = foes[foes.length - 1];
    if (!prey || span(unit.pos, prey.pos) < 70) return null;
    const way = wayTo(unit.pos, prey.pos);
    const to = toWall(unit.pos, way, Math.min(TONGUE_LONG, span(unit.pos, prey.pos) + 46));
    return { ticks: TONGUE_TICKS, stopBefore: TONGUE_GOES, aim: at(prey.pos), wants: prey.uid, mark: { kind: "tongue", pos: at(unit.pos), to, r: TONGUE_R, at: TONGUE_GOES + TONGUE_OUT } };
  }, step: tongue },
  { id: "snap_shut", every: 10, start: (unit, ctx) => {
    if (!ctx.enemies.some((e) => hittable(e) && span(unit.pos, e.pos) <= SHUT_R)) return null;
    return { ticks: SHUT_TICKS, stopBefore: SHUT_BURSTS, aim: { x: unit.pos.x, y: unit.pos.y + 1 }, mark: { kind: "jaws", pos: at(unit.pos), r: SHUT_R, since: SHUT_LIT, at: SHUT_BURSTS } };
  }, step: shut },
  { id: "coin_spit", every: 7, start: (unit, ctx) => {
    const foes = band(unit, ctx.enemies).filter(hittable);
    if (foes.length === 0) return null;
    // Where the fan has the most of them in it.
    const fans = foes.map((e) => ({ e, way: wayTo(unit.pos, e.pos) })).map(({ e, way }) => ({ e, way, n: foes.filter((o) => inMark({ pos: unit.pos, r: COINS_R, arc: { way, half: COINS_HALF } }, o.pos)).length }));
    const best = fans.reduce((a, b) => (b.n > a.n ? b : a));
    if (best.n === 0) return null;
    return { ticks: COINS_TICKS, stopBefore: COINS_FLY, aim: at(best.e.pos), mark: { kind: "coins", pos: at(unit.pos), r: COINS_R, arc: { way: best.way, half: COINS_HALF }, at: COINS_FLY } };
  }, step: coins },
  { id: "spider_crawl", every: 13, start: (unit, ctx) => {
    const prey = HARDER(unit) ? weakest(unit, ctx) : undefined;
    if (!prey) return null;
    return {
      ticks: CRAWL_TICKS, stopBefore: CRAWL_LEAPS, aim: { x: unit.pos.x, y: unit.pos.y - 1 }, wants: prey.uid, caught: at(unit.pos), hop: ctx.rng.next() < 0.5 ? 1 : -1,
      mark: { kind: "snatch", pos: at(prey.pos), r: CRAWL_R, follows: prey.uid, since: CRAWL_LEAPS - 24, at: CRAWL_LANDS },
    };
  }, step: crawl },
  { id: "too_many_arms", every: 17, start: (unit, ctx) => {
    if (unit.rare!.tier !== "elite" || !ctx.enemies.some((e) => hittable(e) && span(unit.pos, e.pos) <= ARMS_R)) return null;
    return { ticks: ARMS_MOST + ARMS_LEFT + 2, stopBefore: ARMS_BURST, aim: { x: unit.pos.x, y: unit.pos.y + 1 }, mark: { kind: "arms", pos: at(unit.pos), r: ARMS_R, at: ARMS_BURST } };
  }, step: arms },
], {
  /** Out of the coils of its tongue, or out of the hand that lifts him to its mouth. */
  tornFree(unit, prey) {
    const mv = unit.bossMove!;
    const way = wayTo(unit.pos, prey.pos);
    if (mv.id === "tongue_lash") {
      mv.over = { t: mv.t, how: "hurt" };
      mv.ticks = mv.t + TONGUE_LETS_GO;
    } else {
      mv.ties![mv.hop!] = "";
      // The next of them, then: it does not wait till it would have eaten this one.
      mv.caughtAt = mv.t - MEAL_OUT;
    }
    mv.preyUid = undefined;
    leapTo(prey, inRoom(reach(unit.pos, mv.id === "tongue_lash" ? way : wayTo(unit.pos, mv.caught!), Math.max(TORN_TO, span(unit.pos, prey.pos) + TORN))));
  },
  modifyIncomingDamage(unit, amount) {
    const mv = unit.bossMove;
    if (mv?.id === "snap_shut" && mv.t >= SHUT_CLOSES) return Math.max(1, Math.round(amount * (mv.t < SHUT_BURSTS ? SHUT_LETS : GAPES)));
    if (mv?.id === "spider_crawl" && mv.t < CRAWL_LANDS) return Math.max(1, Math.round(amount * CRAWL_LETS));
    return amount;
  },
  onDeath(unit, ctx) {
    const mv = unit.bossMove;
    if (mv?.id !== "too_many_arms") return;
    for (const uid of mv.ties ?? []) letGo(uid, unit, ctx);
    dropPrey(unit, mv, ctx);
  },
}, { mimic_wakes: wake });
