// The Winged Fiend — one of the Fallen King's, and the only one that takes somebody away:
//   Carry Off — it rises over one of them, dives, shuts its talons round its shoulders and flies
//     about with it; after a while it lets it fall. Tapped, whoever it has is out of its
//     grip; hurt badly enough, it opens its feet by itself.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_WIDTH, SEC_PER_TICK } from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { leapFree, throwClear } from "../BossMoves";
import { catchable } from "./direAlpha";
import { goesOutWith } from "./demons";
import { CARRIES, DIVES, DIVE_TICKS, REELS } from "./demonKingBeats";

const CARRY = {
  /** What the fall does, in times its own blow. */
  falls: 3.4,
  /** Part of its life it has to lose to let go. */
  drop: 0.3,
  /** Field px a second with somebody in its feet. */
  flies: 46,
  /** As high as its feet carry somebody (HAULED in engine/DemonFx): it falls from where it hung. */
  high: 34,
};

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
/** (Whoever is branded has trouble enough; and the last one standing is left to the others.) */
const fits = (e: Unit | undefined): e is Unit => catchable(e) && !e.heldBy && !e.turned && !e.branded && !e.growth;

function pick(unit: Unit, ctx: KitCtx): Unit | undefined {
  const band = ctx.enemies.filter((e) => e.state !== "dead" && !SUMMONED_UNIT_IDS.has(e.defId) && !e.growth);
  if (band.length < 2) return undefined;
  const able = band.filter(fits);
  const fresh = able.filter((e) => e.uid !== unit.lastPrey);
  // Whoever stands alone at the back is easiest to get at.
  return (fresh.length > 0 ? fresh : able).sort((a, b) => b.range - a.range || dist(unit.pos, a.pos) - dist(unit.pos, b.pos) || (a.uid < b.uid ? -1 : 1))[0];
}

function letsGo(unit: Unit, mv: BossMove, prey: Unit | undefined, how: NonNullable<BossMove["over"]>["how"]): void {
  if (prey) prey.heldBy = undefined;
  mv.preyUid = undefined;
  mv.over = { t: mv.t, how };
  mv.ticks = mv.t + REELS;
  mv.air = [mv.air![0], mv.ticks];
  mv.from = at(unit.pos);
  mv.aim = { x: unit.pos.x, y: unit.pos.y + 0.01 };
}

/** Away from the others, and round when it comes to a wall. */
function away(unit: Unit, prey: Unit, ctx: KitCtx): Vec2 {
  const rest = ctx.enemies.filter((e) => e !== prey && e.state !== "dead" && !e.growth);
  const mid = rest.length > 0 ? { x: rest.reduce((n, e) => n + e.pos.x, 0) / rest.length, y: rest.reduce((n, e) => n + e.pos.y, 0) / rest.length } : { x: FIELD_WIDTH / 2, y: 420 };
  const v = dir(mid, unit.pos);
  const step = CARRY.flies * SEC_PER_TICK;
  return { x: clamp(unit.pos.x + v.x * step, 56, FIELD_WIDTH - 56), y: clamp(unit.pos.y + v.y * step, 170, 600) };
}

export const wingedFiendKit: UnitKit = {
  roleClass: "melee",

  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },

  fireAbility(ctx) {
    const { unit } = ctx;
    const prey = pick(unit, ctx);
    if (!prey) return false;
    unit.lastPrey = prey.uid;
    unit.bossMove = {
      id: "carry_off", t: 0, ticks: DIVES + DIVE_TICKS + CARRIES + 2, stopBefore: DIVES, from: at(unit.pos), aim: at(prey.pos), wants: prey.uid,
      air: [DIVES, DIVES + DIVE_TICKS + CARRIES + 2],
    };
    return true;
  },

  stepMove(unit, mv, ctx) {
    if (mv.over) return;
    if (mv.preyUid === undefined) {
      const prey = ctx.unitsByUid.get(mv.wants!);
      if (!prey || prey.state === "dead" || (mv.t >= DIVES && !catchable(prey))) return letsGo(unit, mv, undefined, "missed");
      if (mv.t < DIVES) {
        mv.aim = at(prey.pos);
        return;
      }
      // Straight at it: so much of what is left of the way every tick.
      const left = DIVES + DIVE_TICKS - mv.t;
      mv.from = at(unit.pos);
      unit.pos = { x: unit.pos.x + (prey.pos.x - unit.pos.x) / left, y: unit.pos.y + (prey.pos.y - unit.pos.y) / left };
      mv.aim = { x: unit.pos.x, y: unit.pos.y + 0.01 };
      if (left > 1) return;
      if (!fits(prey)) return letsGo(unit, mv, undefined, "missed");
      mv.preyUid = prey.uid;
      mv.caughtAt = mv.t;
      mv.caught = at(prey.pos);
      mv.life = unit.hp + unit.shieldHp;
      prey.heldBy = unit.uid;
      prey.chargeTicks = 0;
      prey.castTicks = prey.castTicksMax = 0;
      prey.castTargetUid = null;
      ctx.spawnFloatingText(prey, "Snatched!", "crit");
      return;
    }
    const prey = ctx.unitsByUid.get(mv.preyUid);
    if (!prey || prey.state === "dead") return letsGo(unit, mv, prey, "fed");
    const to = away(unit, prey, ctx);
    mv.from = at(unit.pos);
    mv.aim = { x: to.x, y: to.y + 0.01 };
    unit.pos = to;
    prey.pos = at(to);
    if (mv.life! - unit.hp - unit.shieldHp >= unit.maxHp * CARRY.drop) {
      ctx.spawnFloatingText(prey, "Let go!", "crit");
      throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 40, CARRY.high);
      letsGo(unit, mv, prey, "hurt");
    } else if (mv.t - mv.caughtAt! >= CARRIES) {
      ctx.dealDamage(prey, Math.round(unit.damage * CARRY.falls), unit);
      if (up(prey)) throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 26, CARRY.high);
      letsGo(unit, mv, prey, "flung");
    }
  },

  tornFree(unit, prey) {
    letsGo(unit, unit.bossMove!, prey, "hurt");
    leapFree(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 60);
  },

  onDeath(unit, ctx) {
    const prey = unit.bossMove?.preyUid ? ctx.unitsByUid.get(unit.bossMove.preyUid) : undefined;
    if (!prey) return;
    prey.heldBy = undefined;
    throwClear(prey, { x: unit.pos.x, y: unit.pos.y - 8 }, 30, CARRY.high);
  },
};
const up = (e: Unit): boolean => e.state !== "dead";
