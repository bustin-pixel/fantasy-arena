// Cleric (defId "healer", shown as "Cleric") — a backline support healer.
//   Shared Mend (Rare) — a Mend also heals the next friend in need, for half.
//   Mercy (Epic) — every 15s a friend about to fall is healed at once, twice as strong,
//          wherever they stand and whatever he is doing (epicAtOnce).
//   Miracle (Legendary) — once a fight, with the warband down to half its health: a 1s
//          cast, and everybody still standing is healed to full.
// From the start:
//   Mend — a 1.5s cast (5s cooldown) that heals the most-wounded ally in range
//          (including itself) for 32. The heal lands on cast COMPLETION; the Cleric
//          only BEGINS the wind-up when someone actually needs healing, so it never
//          freezes mid-field channeling a heal that would land on nobody.
// The Mage's ghost of him has the Mend, a third as strong.
// Mend is a cast-time ability: the engine owns the cast bar (begin / tick / fire on
// completion), and the kit supplies the two decisions — wantsToCast (the begin-cast
// gate) and fireAbility (the effect fired when the cast finishes).
import type { Unit } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS, VISAGE_IDS } from "@/data/units";
import { secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { grownHeal } from "../Growth";
import { learned } from "@/data/promotions";
import { abilityCastTimeTicks } from "../AbilitySystem";
import { isSilenced, isStunned } from "../StatusEffectSystem";

const MEND = 32;
/** Shared Mend: what the next one in need gets. */
const SHARED = MEND / 2;
const MERCY = MEND * 2;
/** Under this share of its health a friend is about to fall. */
const FALLING = 0.3;
/** Miracle: when the warband, taken together, is down to this share of its health. */
const DOWN_TO = 0.5;

// The most-wounded ally within heal range (including self), or null if no one needs
// healing. Shared by wantsToCast (so the Cleric doesn't begin its cast at full HP)
// and fireAbility (re-evaluated on completion, since the pick may shift mid-cast).
function mendTarget(ctx: KitCtx, but?: Unit): Unit | null {
  const { unit, allies } = ctx;
  const candidates = [unit, ...allies].filter(
    (u) => u.state !== "dead" && u.hp < u.maxHp && !u.growth && u !== but
  );
  if (candidates.length === 0) return null;

  const healRange = unit.range + unit.radius;
  const inRange = candidates.filter((u) => dist(unit.pos, u.pos) <= healRange);
  const pool = inRange.length > 0 ? inRange : but ? [] : [unit];
  if (pool.length === 0) return null;

  // Most-wounded by missing HP; uid tiebreak keeps it deterministic.
  let best = pool[0];
  let bestMissing = best.maxHp - best.hp;
  for (const u of pool) {
    const missing = u.maxHp - u.hp;
    if (missing > bestMissing || (missing === bestMissing && u.uid < best.uid)) {
      best = u;
      bestMissing = missing;
    }
  }
  return bestMissing > 0 ? best : null;
}

function mend(ctx: KitCtx, who: Unit, health: number): void {
  ctx.heal(who, grownHeal(ctx.unit, health));
  ctx.spawnVfx({
    kind: "shield_pop",
    pos: { x: who.pos.x, y: who.pos.y - 4 },
    life: secToTicks(0.5),
    maxLife: secToTicks(0.5),
    color: getUnitDef(ctx.unit.defId).accent,
    look: "heal",
    uid: who.uid,
    fromUid: ctx.unit.uid,
  });
}

const own = (u: Unit): boolean => !SUMMONED_UNIT_IDS.has(u.defId) && !u.growth;
/** Under the Eclipse Herald's black moon nothing heals: he keeps these two for later. */
const inVain = (ctx: KitCtx): boolean => ctx.enemies.some((e) => e.rare?.moon);

function grace(ctx: KitCtx, who: Unit, look: "mercy" | "miracle"): void {
  const life = secToTicks(0.5);
  ctx.spawnVfx({ kind: "grace", look, pos: { x: who.pos.x, y: who.pos.y - 4 }, life, maxLife: life, color: getUnitDef(ctx.unit.defId).accent, uid: who.uid, fromUid: ctx.unit.uid });
}

function halfGone({ unit, allies }: KitCtx): boolean {
  let [left, all] = [0, 0];
  for (const u of [unit, ...allies]) if (own(u)) [left, all] = [left + u.hp, all + u.maxHp];
  return left <= all * DOWN_TO;
}

export const clericKit: UnitKit = {
  roleClass: "support",

  // Mercy.
  epicAtOnce: true,
  epicMove(unit, ctx) {
    if (inVain(ctx)) return false;
    let who: Unit | null = null;
    for (const a of ctx.allies) {
      if (!own(a) || a.hp >= a.maxHp * FALLING) continue;
      const less = who ? a.hp / a.maxHp - who.hp / who.maxHp : -1;
      if (less < 0 || (less === 0 && a.uid < who!.uid)) who = a;
    }
    if (!who) return false;
    ctx.heal(who, grownHeal(unit, MERCY));
    grace(ctx, who, "mercy");
    ctx.spawnFloatingText(unit, "Mercy!", "crit");
    return true;
  },

  // Miracle: a cast of its own on the one cast bar. (Stunned out of it, he begins again.)
  onActTick(unit, ctx) {
    const { raised } = unit;
    if (!raised || unit.state === "dead") return false;
    if (raised.casts === "miracle" && unit.castTicks > 0) {
      unit.castTicks--;
      if (unit.castTicks > 0) {
        unit.state = "casting";
        return true;
      }
      raised.casts = undefined;
      unit.castTicksMax = 0;
      if (inVain(ctx)) return true;
      raised.spent.legendary = true;
      for (const u of [unit, ...ctx.allies]) {
        if (u.growth) continue;
        ctx.heal(u, u.maxHp - u.hp);
        grace(ctx, u, "miracle");
      }
      ctx.spawnFloatingText(unit, "Miracle!", "crit");
      return true;
    }
    raised.casts = undefined;
    if (unit.castTicks > 0 || raised.spent.legendary || !learned(unit, "miracle")) return false;
    if (isStunned(unit) || isSilenced(unit) || inVain(ctx) || !halfGone(ctx)) return false;
    raised.casts = "miracle";
    unit.castTicks = unit.castTicksMax = abilityCastTimeTicks("miracle");
    unit.castTargetUid = null;
    unit.state = "casting";
    return true;
  },

  // Only commit the long wind-up when there's a wounded ally to land it on.
  wantsToCast(ctx) {
    return mendTarget(ctx) != null;
  },

  // Fired when the cast completes: heal the (re-evaluated) most-wounded ally for 32.
  fireAbility(ctx) {
    const best = mendTarget(ctx);
    if (!best) return false;
    const next = learned(ctx.unit, "shared_mend") ? mendTarget(ctx, best) : null;
    mend(ctx, best, VISAGE_IDS.has(ctx.unit.defId) ? Math.round(MEND / 3) : MEND);
    if (next) mend(ctx, next, SHARED);
    return true;
  },
};
