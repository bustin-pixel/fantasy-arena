// Eclipse Warden — the Eclipse Spire boss, an archer of light and dark. His shots are
// the Mystic Archer's (kits/mysticArcher): marks that go off at three, a change of form
// each time, and Momentum with every change.
// His big moves (engine/BossMoves; the user picked them, 2026-12-27):
//   Three Arrows — every mode. Three circles light up under the band, he shoots at the
//     sky, and the arrows come down in them one after another.
//   Eclipse — Hard and Elite, on Normal below half his life (`Unit.warden.sky`). The floor is half gold, half violet.
//     One half lights up and burns, then the other. He goes on shooting meanwhile.
//   Two Wardens — Elite, once, at half his life. He comes apart into a golden one (this
//     unit) and a violet one (`dusk_warden`), each with a life of his own. The golden
//     one calls the arrows, the violet one the eclipse. When one falls, his light goes
//     over into the other, who is both from then on: faster, and hits harder.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp } from "@/utils/math";
import { inClearing } from "../Brambles";
import { inMark, isAirborne, MARK_DEPTH, onAir } from "../BossMoves";
import { hardMove, owes } from "../BossStrength";
import { mysticArcherKit } from "./mysticArcher";
import {
  APART, ARROW_EVERY, ARROW_LANDS, ARROW_R, ARROWS_LEAVE, ARROWS_TICKS, ECLIPSE_EVERY, ECLIPSE_FIRST, eclipseNow, HALF_TICK, HALVES_PART, HALVES_STAND,
  LIGHT_ARRIVES, LIGHT_TICKS, PART_TICKS, SAFE, SKY_SPLITS, SKY_TICKS,
} from "./eclipseWardenBeats";

/** What an arrow does, in times his own blow. */
const ARROW_BLOW = { normal: 3, hard: 3.2, elite: 3 };
/** What the burning half does each time, and how often the halves change. */
const SKY = { normal: { burns: 0.75, turns: 2 }, hard: { burns: 0.9, turns: 2 }, elite: { burns: 0.6, turns: 3 } };
/** Two Wardens: the life of each (of all he had), and how hard each hits. */
const EACH = { life: 0.26, blow: 0.48 };
/** The last one: how much harder and faster than he was before they came apart. */
const BOTH = { blow: 1.15, faster: 1.35 };

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";
const byName = (a: Unit, b: Unit): number => (a.uid < b.uid ? -1 : 1);
const inReach = (e: Unit): boolean => up(e) && !isAirborne(e) && e.spreeTicks <= 0;

/** Where the three come down: on three of them, another first each time. With fewer
 *  than three, the rest fall right beside them, where they would run to. */
export function arrowSpots(foes: readonly Unit[], turn: number): Vec2[] {
  const out: Vec2[] = [];
  const free = (p: Vec2) => out.every((o) => Math.hypot(o.x - p.x, (o.y - p.y) / MARK_DEPTH) >= ARROW_R * 0.9);
  for (let i = 0; i < foes.length && out.length < 3; i++) {
    const p = at(foes[(i + turn) % foes.length].pos);
    if (free(p)) out.push(p);
  }
  for (let i = 0; i < 24 && out.length < 3 && foes.length > 0; i++) {
    const p = foes[(i + turn) % foes.length].pos;
    const a = (i + turn) * 0.764 * Math.PI;
    const q = { x: p.x + Math.cos(a) * ARROW_R * 1.35, y: p.y + Math.sin(a) * ARROW_R * 1.35 * MARK_DEPTH };
    if (q.x >= 30 && q.x <= FIELD_WIDTH - 30 && q.y >= 120 && q.y <= 680 && free(q)) out.push(q);
  }
  return out;
}

function stepArrows(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  mv.marks!.forEach((m) => {
    if (mv.t !== m.at) return;
    for (const e of ctx.enemies) {
      if (inReach(e) && inMark(m, e.pos)) ctx.dealDamage(e, Math.round(unit.damage * ARROW_BLOW[unit.bossTier ?? "normal"]), unit);
    }
  });
}

/** The floor in two halves, for as long as it lasts. */
function stepSky(unit: Unit, ctx: KitCtx): void {
  const w = unit.warden!;
  const now = eclipseNow(w.sky!);
  if (!now) {
    w.sky = undefined;
    // Not an arrow on its heels.
    unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(1.5));
    return;
  }
  if (now.burning && now.since % HALF_TICK === 0) {
    for (const e of ctx.enemies) {
      if (inReach(e) && !inClearing(SAFE[now.side], e.pos)) ctx.dealDamage(e, Math.max(1, Math.round(unit.damage * SKY[unit.bossTier!].burns)), unit);
    }
  }
  w.sky!.t++;
}

/** The half most of them stand on. */
const thickSide = (foes: readonly Unit[]): "left" | "right" => {
  const left = foes.filter((e) => up(e) && e.pos.x < FIELD_WIDTH / 2).length;
  return left * 2 >= foes.filter(up).length ? "left" : "right";
};

/** Down the middle: this one goes left and is gold, the other goes right and is violet. */
function stepParting(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const w = unit.warden!;
  if (mv.t >= mv.air![0] && mv.t < mv.air![1]) unit.pos = onAir(mv);
  if (mv.t !== HALVES_PART || w.half) return;
  const life = Math.max(1, Math.round(unit.maxHp * EACH.life));
  w.half = "light";
  // Each has a life of his own from here on.
  unit.marks = undefined;
  w.whole = unit.damage;
  unit.mysticForm = "light";
  unit.hp = unit.maxHp = life;
  unit.damage = Math.max(1, Math.round(unit.damage * EACH.blow));
  const mate: BossMove = { ...mv, t: mv.t + 1, aim: { x: mv.aim.x + APART * 2, y: mv.aim.y } };
  ctx.spawnUnit("dusk_warden", unit.team, { x: mv.from.x * 2 - unit.pos.x, y: unit.pos.y }, (u) => {
    u.hp = u.maxHp = life;
    u.damage = unit.damage;
    u.bossTier = unit.bossTier;
    u.fierce = unit.fierce;
    u.missed = unit.missed;
    u.bossStacks = 1;
    u.momentumStacks = unit.momentumStacks;
    u.mysticForm = "dark";
    u.facing = unit.facing;
    u.state = "casting";
    u.warden = { next: Math.max(w.next, secToTicks(5)), half: "dark", whole: w.whole, other: unit.uid };
    u.bossMove = mate;
    w.other = u.uid;
  });
}

/** The other one's light is all in him now. */
function stepLight(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== LIGHT_ARRIVES) return;
  const w = unit.warden!;
  w.half = "both";
  unit.damage = Math.round((w.whole ?? unit.damage) * BOTH.blow);
  ctx.spawnFloatingText(unit, "Stronger!", "crit");
}

export const eclipseWardenKit: UnitKit = {
  ...mysticArcherKit,

  onTick(unit, ctx) {
    mysticArcherKit.onTick!(unit, ctx); // Momentum
    const w = (unit.warden ??= { next: ECLIPSE_FIRST });
    if (w.half === "both") unit.attackSpeed /= BOTH.faster;
    if (!unit.bossTier) return;
    if (w.sky) stepSky(unit, ctx);
    else if (owes(unit, "eclipse")) w.next = 0;
    else if (w.next > 0 && hardMove(unit)) w.next--;
    if (unit.bossMove) return;
    const from = at(unit.pos);
    const other = w.other ? ctx.unitsByUid.get(w.other) : undefined;
    if (other && !up(other) && w.half !== "both") {
      unit.bossMove = { id: "last_light", t: 0, ticks: LIGHT_TICKS, stopBefore: 0, from, aim: at(other.pos) };
      return;
    }
    if (!ctx.enemies.some(up)) return;
    if (unit.bossTier === "elite" && unit.bossStacks === 0 && unit.hp <= unit.maxHp / 2) {
      unit.bossStacks = 1;
      w.sky = undefined;
      // Room for them both.
      const mid = clamp(from.x, APART + 34, FIELD_WIDTH - APART - 34);
      unit.bossMove = {
        id: "two_wardens", t: 0, ticks: PART_TICKS, stopBefore: 0, from, aim: { x: mid - APART, y: from.y },
        air: [HALVES_PART, HALVES_STAND], untouchable: true,
      };
    } else if (w.next === 0 && !w.sky && w.half !== "light" && hardMove(unit)) {
      unit.bossMove = { id: "eclipse", t: 0, ticks: SKY_TICKS, stopBefore: SKY_SPLITS, from, aim: { x: from.x, y: from.y + 1 } };
    }
  },

  // The golden one is light and nothing else, the violet one dark.
  onProjectileHit(unit, target, proj, ctx) {
    mysticArcherKit.onProjectileHit!(unit, target, proj, ctx);
    const half = unit.warden?.half;
    if (half === "light" || half === "dark") unit.mysticForm = half;
  },

  wantsToCast: ({ unit }) => unit.warden?.half !== "dark" && !unit.warden?.sky,

  fireAbility(ctx) {
    const { unit } = ctx;
    if (unit.warden?.half === "dark" || unit.warden?.sky) return false;
    const foes = ctx.enemies.filter((e) => inReach(e) && !e.effects.some((f) => f.type === "stealth")).sort(byName);
    const spots = arrowSpots(foes, unit.bossPhase);
    if (spots.length === 0) return false;
    unit.bossPhase++;
    const marks = spots.map((pos, i): MarkShape => ({ kind: "arrow", pos, r: ARROW_R, at: ARROW_LANDS + ARROW_EVERY * i }));
    unit.bossMove = { id: "three_arrows", t: 0, ticks: ARROWS_TICKS, stopBefore: ARROWS_LEAVE, from: at(unit.pos), aim: at(spots[0]), marks };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "three_arrows") stepArrows(unit, mv, ctx);
    else if (mv.id === "eclipse" && mv.t === SKY_SPLITS) {
      unit.warden!.next = ECLIPSE_EVERY;
      unit.warden!.sky = { t: 0, first: thickSide(ctx.enemies), turns: SKY[unit.bossTier!].turns };
    } else if (mv.id === "two_wardens") stepParting(unit, mv, ctx);
    else if (mv.id === "last_light") stepLight(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t !== mv.ticks - 1) return;
    unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
    if (unit.warden) unit.warden.next = Math.max(unit.warden.next, secToTicks(2.5));
  },
};
