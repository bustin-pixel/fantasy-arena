// Rune Golem — the Sealed Vault boss, a wall of stone that comes off him in plates.
//   Runic Plating — three plates, each good for a fifth of every blow. At 75, 50 and
//     25 % of his life one of them cracks, glows and bursts (marked first: whoever is
//     quick steps back). With each one gone he swings faster.
// Its big moves (engine/BossMoves: marked first; nothing holds a boss, BOSS_WARDS in
// data/units):
//   Rune Slam — every mode. Lines of runes run out from him to the walls like the
//     spokes of a wheel. His fists come down and they all go off.
//   Shifting Ward — Hard and Elite, on Normal below half his life. His runes turn magic aside, then weapons, in turn
//     (`Unit.ward`).
//   Reforge — Elite. The pieces of a burst plate lie on the floor (`rune_plate`,
//     `Unit.growth`). Those still whole after a while he calls back onto him, and each
//     is a third of a plate.
import type { BossMove, MarkShape, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef } from "@/data/units";
import { FIELD_WIDTH } from "@/utils/constants";
import { dist } from "@/utils/math";
import { inMark, isAirborne, MARK_DEPTH } from "../BossMoves";
import { hardMove, whole } from "../BossStrength";
import { applyEffect, makeEffect } from "../StatusEffectSystem";
import { CALL_HOME, CALL_LIFTS, CALL_TICKS, PIECES_LIE, PLATE_BURSTS, PLATE_TICKS, SLAM_FALLS, SLAM_TICKS, WARD_EVERY, WARD_FIRST } from "./runeGolemBeats";

export const PLATES = 3;
const DR_PER_PLATE = 0.2; // what each plate keeps off him
const HASTE_PER_PLATE = 0.15; // +15% attack speed for each one gone

/** How many spokes, half as wide as each, and the blow, in times his own. */
const SLAM = {
  normal: { n: 6, r: 22, blow: 1.8 },
  hard: { n: 8, r: 22, blow: 2.4 },
  elite: { n: 8, r: 22, blow: 2.8 },
};
const SLAM_STUN_SEC = 0.6;
/** Which way the wheel is turned: so many ways are tried. */
const TURNS = 8;

/** How far a bursting plate reaches, and its blow. */
const PLATE_R = 105;
const PLATE = { normal: 0.9, hard: 1.1, elite: 1.2 };
const PLATE_STUN_SEC = 0.8;

/** What gets through a ward, from whom it is up against. */
const WARD_LETS = { normal: 0.6, hard: 0.5, elite: 0.55 };

/** A piece of a plate: its life (part of his). So many blows smash any of them,
 *  however weak the arm. */
const PIECE_LIFE = 0.07;
const PIECE_BLOWS = 10;
const PIECES = 3;
/** …and how far off they land: farther where the walls leave no room. */
const PIECES_FAR = [118, 178];

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit): boolean => e.state !== "dead";
export const platesOn = (unit: Unit): number => unit.plates ?? PLATES;

function wear(unit: Unit, plates: number): void {
  unit.plates = Math.max(0, Math.min(PLATES, plates));
  // attackSpeed is seconds between blows: faster is a smaller number.
  unit.attackSpeed = getUnitDef(unit.defId).attackSpeed / (1 + (PLATES - unit.plates) * HASTE_PER_PLATE);
}

/** The way he looks: at whom he fights. */
function facing(unit: Unit, ctx: KitCtx): Vec2 {
  const t = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
  return t && up(t) ? at(t.pos) : { x: unit.pos.x, y: unit.pos.y + 1 };
}

/** From him to the wall, `a` round from the right. The floor is seen at a slant. */
function spoke(from: Vec2, a: number, r: number): MarkShape {
  const dx = Math.cos(a);
  const dy = Math.sin(a) * MARK_DEPTH;
  const far = Math.min(
    Math.abs(dx) < 1e-6 ? Infinity : ((dx > 0 ? FIELD_WIDTH - 8 : 8) - from.x) / dx,
    Math.abs(dy) < 1e-6 ? Infinity : ((dy > 0 ? 706 : 92) - from.y) / dy
  );
  return { kind: "rune", pos: at(from), to: { x: from.x + dx * Math.max(1, far), y: from.y + dy * Math.max(1, far) }, r, at: SLAM_FALLS };
}

/** The wheel, turned so that it lies under as many of them as it can. */
function wheel(unit: Unit, ctx: KitCtx): MarkShape[] {
  const { n, r } = SLAM[unit.bossTier ?? "normal"];
  let best: MarkShape[] = [];
  let most = -1;
  for (let k = 0; k < TURNS; k++) {
    const marks = Array.from({ length: n }, (_, i) => spoke(unit.pos, ((i + k / TURNS) / n) * Math.PI * 2, r));
    const under = ctx.enemies.filter((e) => up(e) && marks.some((m) => inMark(m, e.pos))).length;
    if (under > most) {
      most = under;
      best = marks;
    }
  }
  return best;
}

/** Everybody in one of `marks` is hit, and dazed if it hurt. */
function strike(unit: Unit, marks: readonly MarkShape[], blow: number, stunSec: number, ctx: KitCtx): void {
  for (const e of ctx.enemies) {
    if (!up(e) || isAirborne(e) || !marks.some((m) => inMark(m, e.pos))) continue;
    const had = e.hp + e.shieldHp;
    ctx.dealDamage(e, Math.round(unit.damage * blow), unit);
    if (e.hp > 0 && e.hp + e.shieldHp < had) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: stunSec }));
  }
}

/** Where the pieces of a plate come down: round him, well apart, clear of the walls
 *  and of what lies there already. */
export function scattered(from: Vec2, lying: readonly Vec2[], turn: number): Vec2[] {
  const out: Vec2[] = [];
  const spots: Vec2[] = [];
  for (const far of PIECES_FAR) {
    if (spots.length >= 5) break;
    for (let i = 0; i < 12; i++) {
      const a = ((i + turn) / 12) * Math.PI * 2;
      const p = { x: from.x + Math.cos(a) * far, y: from.y + Math.sin(a) * far * MARK_DEPTH };
      if (p.x >= 34 && p.x <= FIELD_WIDTH - 34 && p.y >= 124 && p.y <= 672) spots.push(p);
    }
  }
  while (out.length < PIECES && spots.length > 0) {
    const room = (p: Vec2) => Math.min(400, ...[...lying, ...out].map((o) => dist(o, p)));
    let best = 0;
    for (let i = 1; i < spots.length; i++) if (room(spots[i]) > room(spots[best]) + 0.01) best = i;
    out.push(spots.splice(best, 1)[0]);
  }
  return out;
}

const piecesOf = (unit: Unit, ctx: KitCtx): Unit[] => ctx.allies.filter((a) => a.growth?.kind === "plate" && a.growth.by === unit.uid && up(a));

function stepPlate(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== PLATE_BURSTS) return;
  unit.bossPhase++;
  wear(unit, platesOn(unit) - 1);
  ctx.spawnFloatingText(unit, "CRACK!", "crit");
  strike(unit, [mv.mark!], PLATE[unit.bossTier ?? "normal"], PLATE_STUN_SEC, ctx);
  if (unit.bossTier !== "elite") return;
  for (const p of scattered(unit.pos, piecesOf(unit, ctx).map((u) => u.pos), unit.bossPhase)) {
    ctx.spawnUnit("rune_plate", unit.team, p, (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * PIECE_LIFE));
      u.growth = { kind: "plate", by: unit.uid, t: 0 };
    });
  }
}

function stepCall(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t <= CALL_LIFTS) {
    const pieces = piecesOf(unit, ctx);
    if (pieces.length === 0) {
      // Nothing left to call.
      unit.bossMove = undefined;
      unit.castTicks = unit.castTicksMax = 0;
      return;
    }
    if (mv.t < CALL_LIFTS) return;
    mv.spots = pieces.map((u) => at(u.pos));
    mv.gain = pieces.length;
    for (const u of pieces) ctx.devour(u);
  } else if (mv.t === CALL_HOME) {
    wear(unit, platesOn(unit) + mv.gain! / PIECES);
    ctx.spawnFloatingText(unit, "Reforged!", "crit");
  }
}

export const runeGolemKit: UnitKit = {
  roleClass: "melee",

  modifyIncomingDamage(unit, amount, source) {
    const soak = 1 - platesOn(unit) * DR_PER_PLATE;
    const w = unit.ward;
    const stopped = !!w && !!unit.bossTier && w.t >= 0 && (getUnitDef(source.defId).school === "magic") === (w.against === "magic");
    return amount * soak * (stopped ? WARD_LETS[unit.bossTier!] : 1);
  },

  onTick(unit, ctx) {
    if (unit.ward || hardMove(unit)) {
      const w = (unit.ward ??= { against: "magic", t: -WARD_FIRST });
      if (++w.t >= WARD_EVERY) unit.ward = { against: w.against === "magic" ? "weapons" : "magic", t: 0 };
      if (unit.ward.t === 0) ctx.spawnFloatingText(unit, `Warded: ${unit.ward.against}`, "crit");
    }
    if (unit.bossMove) return;
    const from = at(unit.pos);
    const left = unit.hp / unit.maxHp;
    // Struck through: the next plate goes, stunned or not.
    if (unit.bossPhase < PLATES && left <= 0.75 - 0.25 * unit.bossPhase) {
      unit.castTicks = unit.castTicksMax = 0;
      unit.bossMove = { id: "plate_breaks", t: 0, ticks: PLATE_TICKS, stopBefore: 0, from, aim: facing(unit, ctx), mark: { kind: "plate", pos: from, r: PLATE_R, at: PLATE_BURSTS } };
      return;
    }
    if (!piecesOf(unit, ctx).some((u) => u.growth!.t >= PIECES_LIE)) return;
    unit.bossMove = { id: "reforge", t: 0, ticks: CALL_TICKS, stopBefore: CALL_LIFTS, from, aim: { x: from.x, y: from.y + 1 } };
  },

  fireAbility(ctx) {
    const { unit } = ctx;
    const marks = wheel(unit, ctx);
    unit.bossMove = { id: "rune_slam", t: 0, ticks: SLAM_TICKS, stopBefore: SLAM_FALLS, from: at(unit.pos), aim: facing(unit, ctx), marks };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "rune_slam") {
      if (mv.t === SLAM_FALLS) strike(unit, mv.marks!, SLAM[unit.bossTier ?? "normal"].blow, SLAM_STUN_SEC, ctx);
      return;
    }
    if (mv.id === "plate_breaks") stepPlate(unit, mv, ctx);
    else stepCall(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t === mv.ticks - 1) unit.abilityCooldown = Math.max(unit.abilityCooldown, 40);
  },
};

/** A piece of a plate: it lies there. */
export const runePlateKit: UnitKit = {
  modifyIncomingDamage: (unit, amount) => Math.max(amount, unit.maxHp / PIECE_BLOWS),
  onTick(unit, ctx) {
    const g = unit.growth;
    if (!g) return;
    g.t++;
    const his = ctx.unitsByUid.get(g.by);
    if (!his || !up(his)) ctx.devour(unit);
  },
};
