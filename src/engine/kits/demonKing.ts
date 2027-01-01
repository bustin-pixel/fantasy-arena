// The Fallen King — the first half of the last fight. He was waiting on his throne, and
// the fire he lost it to still answers him:
//   Whisper — he whispers to the strongest of them, and its eyes turn red: for five seconds
//     it goes for its own (`Unit.turned`, engine/Turned), or until it is tapped awake.
//   The Brand — a burning mark on one of them; after four seconds it goes off, and hurts
//     everybody near it. Tapped, that one runs clear of the others (`Unit.branded`).
//   His demons — he roars, and they come: three Hellhounds, four Cinder Imps, a Winged
//     Fiend. Never more of them at once than the floor holds; when he falls, they go out.
// On Normal the fire he falls into is the end of him; on Hard and Elite he climbs out of it again, without his chain.
// (The user picked all of it, 2026-12-29 and 31: docs/road-to-legendary-plan.md.)
import type { BossMove, Unit, Vec2 } from "@/types";
import type { CalledIn } from "../Arrivals";
import type { KitCtx, UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { dist } from "@/utils/math";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { KING_Y } from "../Arrivals";
import { strikeDist } from "../Reach";
import { unstoppable } from "../StatusEffectSystem";
import { inMark, isAirborne } from "../BossMoves";
import { atMark, strengthen, whole } from "../BossStrength";
import { GIANT_IN } from "./demonGiantBeats";
import { BRANDS, BRAND_BURNS, BRAND_R, BRAND_TICKS, CALLS, CALL_TICKS, FIEND_IN, HOUNDS_IN, IMPS_IN, SINKS, TURNED_TICKS, WHISPERS, WHISPER_TICKS } from "./demonKingBeats";

type KingMove = "whisper" | "brand" | "calls_hounds" | "calls_imps" | "calls_fiend";
const ALL: readonly KingMove[] = ["calls_hounds", "calls_imps", "calls_fiend", "whisper", "brand"];
const CALLS_THEM = ALL.slice(0, 3);
/** After two of these he calls somebody. Which of them, and whom, nobody knows beforehand: the same
 *  band never has the same fight twice. */
const ON_THEM = ALL.slice(3);

/** Whom he calls: how many, where from and when, and how strong (parts of his life, and of his blow). */
const CALLED: Record<"calls_hounds" | "calls_imps" | "calls_fiend", { id: string; who: readonly CalledIn[]; at: readonly number[]; life: number; hits: number }> = {
  calls_hounds: { id: "hellhound", who: ["hound_1", "hound_2", "hound_3"], at: HOUNDS_IN, life: 0.045, hits: 0.4 },
  calls_imps: { id: "rift_imp", who: ["imp_1", "imp_2", "imp_3", "imp_4"], at: IMPS_IN, life: 0.03, hits: 0.13 },
  calls_fiend: { id: "winged_fiend", who: ["fiend"], at: [FIEND_IN], life: 0.13, hits: 0.6 },
};
/** So many of them at once, on the floor or on their way. */
export const MOST_DEMONS = 8;

/** What the mark does as it goes off, in times his own blow: to whoever wears it, and to whoever is near. */
const BRAND = { own: 1, near: 3.6 };

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit | undefined): e is Unit => !!e && e.state !== "dead";
/** Somebody he can say a word to, or burn. */
const within = (e: Unit): boolean => up(e) && !unstoppable(e) && !e.turned && !e.branded && !e.heldBy && !isAirborne(e) && e.spreeTicks <= 0 && !e.growth && !e.effects.some((f) => f.type === "stealth");
const band = (ctx: KitCtx): Unit[] => ctx.enemies.filter((e) => up(e) && !SUMMONED_UNIT_IDS.has(e.defId) && !e.growth);

/** One of the first two of a list. */
const eitherOf = (list: Unit[], ctx: KitCtx): Unit | undefined => list[list.length > 1 && ctx.rng.next() < 0.4 ? 1 : 0];

/** One of the strongest of them, but not the same twice running; and nobody who has no friend left. */
function listens(unit: Unit, ctx: KitCtx): Unit | undefined {
  const all = band(ctx);
  if (all.length < 2) return undefined;
  const able = all.filter((e) => within(e) && e.damage > 0 && e.moveSpeed > 0);
  const fresh = able.filter((e) => e.uid !== unit.lastPrey);
  const blow = (e: Unit): number => e.damage / Math.max(0.2, e.attackSpeed);
  return eitherOf((fresh.length > 0 ? fresh : able).sort((a, b) => blow(b) - blow(a) || (a.uid < b.uid ? -1 : 1)), ctx);
}

/** Whoever has the most friends about it; not the same twice running either. */
function burns(unit: Unit, ctx: KitCtx): Unit | undefined {
  const able = band(ctx).filter(within);
  const fresh = able.filter((e) => e.uid !== unit.demon?.last);
  const near = (e: Unit): number => ctx.enemies.filter((o) => up(o) && inMark({ pos: e.pos, r: BRAND_R + 30 }, o.pos)).length;
  return eitherOf((fresh.length > 0 ? fresh : able).sort((a, b) => near(b) - near(a) || dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1)), ctx);
}

const demonsOf = (unit: Unit, ctx: KitCtx): number => ctx.allies.filter((a) => a.master === unit.uid).length + (unit.demon?.coming.length ?? 0);

/** Begin this one, if there is any use in it. */
function begin(unit: Unit, id: KingMove, ctx: KitCtx): boolean {
  const from = at(unit.pos);
  if (id === "whisper" || id === "brand") {
    // One mark at a time, and one voice.
    if (id === "brand" ? unit.demon!.brand : ctx.enemies.some((e) => e.turned)) return false;
    const prey = id === "brand" ? burns(unit, ctx) : listens(unit, ctx);
    if (!prey) return false;
    unit.bossMove = { id, t: 0, ticks: id === "brand" ? BRAND_TICKS : WHISPER_TICKS, stopBefore: id === "brand" ? BRANDS : WHISPERS, from, aim: at(prey.pos), wants: prey.uid };
    return true;
  }
  if (demonsOf(unit, ctx) + CALLED[id].who.length > MOST_DEMONS) return false;
  // (One Winged Fiend is enough for anybody.)
  if (id === "calls_fiend" && ctx.allies.some((a) => a.defId === "winged_fiend")) return false;
  unit.bossMove = { id, t: 0, ticks: CALL_TICKS, stopBefore: CALLS, from, aim: { x: unit.pos.x, y: unit.pos.y + 60 } };
  return true;
}

function stepAt(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  const prey = ctx.unitsByUid.get(mv.wants!);
  if (mv.t < mv.stopBefore) {
    if (up(prey)) mv.aim = at(prey.pos);
    return;
  }
  if (mv.t !== mv.stopBefore || !prey || !within(prey)) return;
  if (mv.id === "whisper") {
    unit.lastPrey = prey.uid;
    prey.turned = { by: unit.uid, t: 0, ticks: TURNED_TICKS };
    prey.castTicks = prey.castTicksMax = 0;
    prey.castTargetUid = null;
    prey.chargeTicks = 0;
    ctx.spawnFloatingText(prey, "Turned!", "crit");
  } else {
    unit.demon!.last = prey.uid;
    unit.demon!.brand = { uid: prey.uid, t: 0, pos: at(prey.pos) };
    prey.branded = { by: unit.uid };
    ctx.spawnFloatingText(prey, "Branded!", "crit");
  }
}

function stepCall(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== CALLS) return;
  const c = CALLED[mv.id as keyof typeof CALLED];
  c.who.forEach((who, i) => {
    ctx.callIn(c.id, who, c.at[i], (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * c.life));
      u.damage = Math.max(1, Math.round(unit.damage * c.hits));
      u.damageTakenMult = unit.damageTakenMult;
      u.carryDamage = unit.carryDamage;
      u.master = unit.uid;
    });
    unit.demon!.coming.push(c.at[i]);
  });
}

/** Whoever wears it is rid of it. */
function goesOut(unit: Unit, ctx: KitCtx): void {
  const b = unit.demon?.brand;
  const e = b && ctx.unitsByUid.get(b.uid);
  if (e) {
    e.branded = undefined;
    e.post = undefined;
  }
  if (unit.demon) unit.demon.brand = undefined;
}

function stepBrand(unit: Unit, ctx: KitCtx): void {
  const b = unit.demon!.brand;
  if (!b) return;
  const e = ctx.unitsByUid.get(b.uid);
  if (!up(e)) {
    goesOut(unit, ctx);
    return;
  }
  b.pos = at(e.pos);
  if (++b.t < BRAND_BURNS) return;
  goesOut(unit, ctx);
  unit.demon!.burst = { pos: b.pos, tick: ctx.tick };
  const near = ctx.enemies.filter((o) => o !== e && up(o) && !isAirborne(o) && o.spreeTicks <= 0 && inMark({ pos: b.pos, r: BRAND_R }, o.pos));
  ctx.dealDamage(e, Math.round(unit.damage * BRAND.own), unit);
  for (const o of near) ctx.dealDamage(o, Math.round(unit.damage * BRAND.near), unit);
}

/** In his own room he does not leave his throne: a step or two towards whoever comes for him, and back again. (So the floor
 *  always breaks open in front of it, and there is room round that for what climbs out: engine/Rift.) */
const HOME: Vec2 = { x: FIELD_WIDTH / 2, y: KING_Y };
const STEPS = 26;
function keepsToHisThrone(unit: Unit, ctx: KitCtx): void {
  if (!unit.bossTier) return;
  const foe = unit.targetUid ? ctx.unitsByUid.get(unit.targetUid) : undefined;
  // How far from it he would stand to reach that one.
  const off = up(foe) ? dist(unit.pos, HOME) + Math.max(0, strikeDist(unit, foe) - unit.range - unit.radius) : Infinity;
  unit.post = off <= STEPS + (unit.post ? 0 : 6) ? undefined : HOME;
}

export const demonKingKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    const d = (unit.demon ??= { turn: 0, coming: [] });
    d.coming = d.coming.map((n) => n - 1).filter((n) => n > 0);
    stepBrand(unit, ctx);
    keepsToHisThrone(unit, ctx);
  },

  // At a mark on his health bar the move it stands for; else one there is any use in: two on them, then a call.
  fireAbility(ctx) {
    const { unit } = ctx;
    if (!unit.demon) return false;
    const asked = atMark(unit) ? unit.marks![0].move : undefined;
    if (asked && ALL.includes(asked as KingMove) && begin(unit, asked as KingMove, ctx)) return true;
    const shuffled = (list: readonly KingMove[]): KingMove[] => list.map((id) => ({ id, n: ctx.rng.next() })).sort((a, b) => a.n - b.n).map(({ id }) => id);
    const [on, calls] = [shuffled(ON_THEM), shuffled(CALLS_THEM)];
    const next = [...(unit.demon.turn >= 2 ? [...calls, ...on] : [...on, ...calls])].find((id) => begin(unit, id, ctx));
    if (next) unit.demon.turn = CALLS_THEM.includes(next) ? 0 : unit.demon.turn + 1;
    return !!next;
  },

  stepMove(unit, mv, ctx) {
    if (mv.id === "whisper" || mv.id === "brand") stepAt(unit, mv, ctx);
    else stepCall(unit, mv, ctx);
    // Never one big move straight on another.
    if (mv.t === mv.ticks - 1) unit.abilityCooldown = Math.max(unit.abilityCooldown, secToTicks(2.5));
  },

  onDeath(unit, ctx) {
    goesOut(unit, ctx);
    for (const e of ctx.enemies) if (e.turned?.by === unit.uid) e.turned = undefined;
    // In his own room the floor breaks, and he falls…
    if (!unit.bossTier || !unit.demon) return;
    unit.demon.opens = true;
    // (On Normal that is the end of him, and in Endless: no Giant there, the user, 2027-01-01.)
    if (unit.bossTier === "normal" || unit.horde) {
      unit.demon.gone = ctx.tick + SINKS;
      return;
    }
    // …and something climbs out.
    ctx.callIn("demon_giant", "giant", GIANT_IN, (u) => {
      // (Out of the very hole.)
      u.pos.x = unit.pos.x;
      strengthen(u, unit.bossTier!);
      u.bossTier = unit.bossTier;
      u.damageTakenMult = unit.damageTakenMult;
      u.carryDamage = unit.carryDamage;
    });
  },
};
