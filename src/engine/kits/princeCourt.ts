// The Fallen Prince's demons. None of them outlives him.
//   Blood Priestess - stands at the side of the room, and sends him blood out of her bowl. As long as she
//     lives he cannot die (kits/rares/prince), so whoever shoots goes for her, and in the end all of them.
//   Shield Bearer - they stand between him and whoever comes for him, shields on the floor, and take
//     part of what is meant for him.
//   Blood Bat - bites, and when it is full it flies home with it: he drinks. Killed on the way it brings nothing.
//   Court Jester - never where he was: a flame swallows him, another spits him out behind them. His bombs
//     go off where they land.
import type { Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";
import { dist } from "@/utils/math";
import { inMark, isAirborne, thickest } from "../BossMoves";
import { ringOn } from "../Duel";
import { goesOutWith } from "./demons";
import { BOMB_LANDS, BOMB_R, BOMB_TICKS, HEAL_BEGINS, HEAL_EVERY, HEAL_TICKS, HOP_GONE, HOP_STANDS, HOP_THERE, HOP_TICKS } from "./rares/princeBeats";

const at = (p: Vec2): Vec2 => ({ x: p.x, y: p.y });
const up = (e: Unit | undefined): e is Unit => !!e && e.state !== "dead";
const masterOf = (unit: Unit, ctx: KitCtx): Unit | undefined => {
  const by = unit.master ? ctx.unitsByUid.get(unit.master) : undefined;
  return up(by) ? by : undefined;
};

// --- Blood Priestess -------------------------------------------------------------------------------

/** Part of his life in every drop, and there are seven of them. */
const DROP = 0.003;
export const bloodPriestessKit: UnitKit = {
  roleClass: "support",
  onTick(unit, ctx) {
    if (goesOutWith(unit, ctx)) return;
    unit.post ??= at(unit.pos);
  },
  fireAbility(ctx) {
    const { unit } = ctx;
    const by = masterOf(unit, ctx);
    if (!by || by.hp >= by.maxHp * 0.97) return false;
    unit.bossMove = { id: "blood_heal", t: 0, ticks: HEAL_TICKS, stopBefore: 0, from: at(unit.pos), aim: at(by.pos), wants: by.uid };
    return true;
  },
  stepMove(unit, mv, ctx) {
    const by = masterOf(unit, ctx);
    if (!by) return;
    mv.aim = at(by.pos);
    if (mv.t >= HEAL_BEGINS && mv.t < HEAL_TICKS - 6 && (mv.t - HEAL_BEGINS) % HEAL_EVERY === 0) ctx.heal(by, Math.max(1, Math.round(by.maxHp * DROP * (unit.crowned ? 2 : 1))));
  },
};

// --- Shield Bearer ---------------------------------------------------------------------------------

/** One step before him, a little to either side. */
const BEFORE = 50;
const ASIDE = 30;
export const shieldBearerKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    if (goesOutWith(unit, ctx)) return;
    const by = masterOf(unit, ctx);
    // (While he is behind his fire, or dashing about, they fight like anybody else.)
    if (!by || ringOn(by.bossMove) || by.bossMove?.id === "burning_step") {
      unit.post = unit.guards = undefined;
      return;
    }
    const foe = by.targetUid ? ctx.unitsByUid.get(by.targetUid) : undefined;
    const to = up(foe) ? foe.pos : { x: by.pos.x, y: by.pos.y + 60 };
    const far = Math.max(1, dist(by.pos, to));
    const [vx, vy] = [(to.x - by.pos.x) / far, (to.y - by.pos.y) / far];
    const mates = ctx.allies.filter((a) => a.defId === unit.defId && a.master === unit.master);
    const side = mates.length > 0 && mates[0].uid < unit.uid ? 1 : -1;
    const spot = {
      x: Math.max(30, Math.min(FIELD_WIDTH - 30, by.pos.x + vx * BEFORE - vy * ASIDE * side)),
      y: Math.max(100, Math.min(FIELD_HEIGHT - 50, by.pos.y + vy * BEFORE + vx * ASIDE * side)),
    };
    // They do not shuffle about after every step of his.
    if (!unit.post || dist(unit.post, spot) > 26) unit.post = spot;
    unit.guards = by.uid;
  },
};

// --- Blood Bat -------------------------------------------------------------------------------------

/** So many bites and it is full; and what that is worth to him, in parts of his life. */
const FULL = 2;
const BRINGS = 0.009;
export const bloodBatKit: UnitKit = {
  roleClass: "melee",
  onTick(unit, ctx) {
    if (goesOutWith(unit, ctx) || !unit.comesHome) return;
    const by = masterOf(unit, ctx)!;
    unit.post = at(by.pos);
    if (dist(unit.pos, by.pos) > by.radius + 14) return;
    ctx.heal(by, Math.max(1, Math.round(by.maxHp * BRINGS * (unit.crowned ? 2 : 1))));
    unit.comesHome = unit.post = undefined;
    unit.bossStacks = 0;
  },
  onAfterAttack(unit) {
    if (unit.comesHome || !unit.master || ++unit.bossStacks < FULL) return;
    unit.comesHome = unit.master;
  },
};

// --- Court Jester ----------------------------------------------------------------------------------

/** Behind the last of them, on one side of him or the other. */
function behindThem(unit: Unit, ctx: KitCtx): Vec2 {
  const foes = ctx.enemies.filter((e) => up(e) && !e.growth);
  const by = masterOf(unit, ctx) ?? (unit.spawnedBy ? ctx.unitsByUid.get(unit.spawnedBy) : undefined) ?? unit;
  let best = at(unit.pos);
  let most = -Infinity;
  for (const y of [150, 260, 380, 500, 610]) {
    for (const x of [58, 150, 240, 330, 422]) {
      const near = Math.min(...foes.map((e) => dist(e.pos, { x, y })), 200);
      // With them between him and the Prince (or the Warlock who called him), and not where he was.
      const good = Math.min(near, 110) * 2 + dist(by.pos, { x, y }) * 0.5 + Math.min(140, dist(unit.pos, { x, y })) * 0.6 - (near < 64 ? 400 : 0);
      if (good > most + 0.01) [most, best] = [good, { x, y }];
    }
  }
  return best;
}
export const courtJesterKit: UnitKit = {
  roleClass: "ranged",
  onTick(unit, ctx) {
    goesOutWith(unit, ctx);
  },
  onBasicAttack(unit, target, ctx) {
    const to = thickest(unit, ctx.enemies.filter((e) => !e.heldBy && !e.growth), unit.range + unit.radius, BOMB_R) ?? target;
    unit.bossMove = {
      id: "bomb_throw", t: 0, ticks: BOMB_TICKS, stopBefore: 0, from: at(unit.pos), aim: at(to.pos), wants: to.uid,
      mark: { kind: "bomb", pos: at(to.pos), r: BOMB_R, at: BOMB_LANDS },
    };
    return true;
  },
  fireAbility(ctx) {
    const { unit } = ctx;
    // (He throws first.)
    if (unit.attackCount === 0) return false;
    unit.bossMove = { id: "jester_hops", t: 0, ticks: HOP_TICKS, stopBefore: 0, from: at(unit.pos), aim: { x: unit.pos.x, y: unit.pos.y + 1 }, spots: [at(unit.pos)] };
    return true;
  },
  stepMove(unit, mv, ctx) {
    if (mv.id === "bomb_throw") {
      if (mv.t !== BOMB_LANDS) return;
      for (const e of ctx.enemies) if (up(e) && !isAirborne(e) && !e.heldBy && e.spreeTicks <= 0 && inMark(mv.mark!, e.pos)) ctx.dealDamage(e, unit.damage, unit);
      return;
    }
    if (mv.t === HOP_GONE) mv.untouchable = mv.away = true;
    if (mv.t === HOP_THERE) {
      unit.pos = behindThem(unit, ctx);
      mv.from = at(unit.pos);
      mv.aim = { x: unit.pos.x, y: unit.pos.y + 1 };
      mv.spots!.push(at(unit.pos));
      mv.away = undefined;
    }
    if (mv.t === HOP_STANDS) mv.untouchable = undefined;
  },
};
