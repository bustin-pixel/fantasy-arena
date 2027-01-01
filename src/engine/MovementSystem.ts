// ============================================================================
// MovementSystem
// Moves units toward their target until in attack range, resolves collisions
// (no overlap), and enforces the melee surround cap (max 3 attackers around a
// target) by parking overflow attackers at a queue distance.
//
// Deterministic: processes units in a fixed order, no randomness.
// ============================================================================

import { getUnitDef, GROUND_GIVEN, holdsGround, standsFirm } from "@/data/units";
import type { FloorMark, Team, Unit, Vec2 } from "@/types";
import {
  FIELD_HEIGHT,
  FIELD_WIDTH,
  MAX_MELEE_SURROUND,
  SEC_PER_TICK,
} from "@/utils/constants";
import { clamp, dir, dist } from "@/utils/math";
import { along, bodyDist, sideways, strikeDist } from "./Reach";
import { isAirborne, stepsInto, wayRound } from "./BossMoves";
import { keepRing } from "./Duel";
import { isGiant, keepOut } from "./Rift";
import { isFeared, isStealthed, moveSpeedMultiplier, unstoppable } from "./StatusEffectSystem";
import type { TeamMods } from "./CombatSystem";

// Overlap (px) left uncorrected by collision resolution, so units at rest in a
// crowd don't get shoved a sub-pixel amount every tick (which looked like jitter).
const COLLISION_SLOP = 1.5;
/** A knight who finds himself under a boss slides out from there, so far a tick. */
const MAKES_WAY = 5;
/** A rare is half again as tall: its head is not to be up in the wall. */
const RARE_HEADROOM = 104;
/** In a Bladestorm the Warrior goes so much faster. */
const STORM_PACE = 1.45;

/** Count how many enemies are already in melee contact with `target`. */
function meleeAttackerCount(
  target: Unit,
  units: Unit[],
  excludeUid: string
): number {
  let count = 0;
  const contact = target.radius * 2 + 6;
  for (const u of units) {
    if (u.uid === excludeUid) continue;
    if (u.state === "dead" || u.team === target.team) continue;
    if (bodyDist(u, target) <= contact) count++;
  }
  return count;
}

/** Nobody bumps into who is in the air, nor into a piece of the Abomination: those
 *  crawl between everybody's feet. Whoever sits in a cage of roots is inside it, and whoever climbs out of
 *  a Warlock's rift still in that; and a Warlock's bat that is full of blood flies over everybody's head, right
 *  up to him. (The Fallen Prince's never get nearer to him than anybody else, and so he never drinks: with that
 *  put right he wins about 52 fights in 100 where it is 42. Left alone until the user has a say.) */
const apart = (u: Unit, caged: ReadonlySet<string>): boolean => u.state === "dead" || !!u.climbs || (!!u.raised?.leap && unstoppable(u)) || (!!u.comesHome && u.defId === "pact_bat") || isAirborne(u) || !!u.limb || u.growth?.kind === "plate" || caged.has(u.uid);

/** Resolve overlap between all living units by pushing them apart. A boss or
 *  a rare (`standsFirm`) stays put and the other one gives way all the way;
 *  two of them still split it, or they would stand inside each other.
 *  A knight who stands still (`holdsGround`) is moved only a part of the way by an enemy, who gives way
 *  for the rest of it. His own side he makes room for like anybody. */
function resolveCollisions(units: Unit[], posts: readonly Post[] = []): void {
  const firm = units.map(standsFirm);
  const holds = units.map(holdsGround);
  // (Nor does whoever the Bandit King holds in front of him, sits in the Slime's belly or
  // hangs in one of the mimic's arms, or waits for the Prince's sword; nor the mimic itself while it sits on somebody.)
  const caged = new Set(
    units.flatMap((u) => {
      const held = u.growth?.holds ?? (["hostage", "swallow", "sacrifice"].includes(u.bossMove?.id ?? "") ? u.bossMove!.preyUid : undefined);
      if (u.state === "dead") return [];
      if (u.bossMove?.id === "too_many_arms") return u.bossMove.ties ?? [];
      return held ? [held] : u.bossMove?.id === "spider_crawl" ? [u.uid] : [];
    })
  );
  for (let i = 0; i < units.length; i++) {
    const a = units[i];
    if (apart(a, caged)) continue;
    for (let j = i + 1; j < units.length; j++) {
      const b = units[j];
      if (apart(b, caged)) continue;
      // (The parts of one Slime Knight run together: they do not keep each other from it.)
      if (a.homeAnchor && b.homeAnchor) continue;
      // (A Bladestorm goes through everybody but whoever stands firm.)
      if ((unstoppable(a) && !firm[j]) || (unstoppable(b) && !firm[i])) continue;
      // (The Chained Giant's own climb out between his arms.)
      if (a.team === b.team && (isGiant(a) || isGiant(b))) continue;
      const dx = b.pos.x - a.pos.x;
      const dy = b.pos.y - a.pos.y;
      const minDist = a.radius + b.radius;
      const real = Math.hypot(dx, dy);
      let d = Math.hypot(dx * sideways(a, b), dy);
      if (d === 0) {
        // Deterministic nudge based on uid ordering.
        if (firm[j] && !firm[i]) a.pos.x -= 0.5;
        else b.pos.x += 0.5;
        d = 0.5;
      }
      // Ignore tiny overlaps (slop) so units settled in a crowd aren't shoved a
      // fraction of a pixel every tick — that micro-correction read as jitter.
      const penetration = (minDist - d) * (real > 0 ? real / d : 1);
      if (penetration > COLLISION_SLOP) {
        let aShare = firm[i] === firm[j] ? penetration / 2 : firm[i] ? 0 : penetration;
        let bShare = penetration - aShare;
        const nx = dx / (real || d);
        const ny = dy / (real || d);
        if (a.team !== b.team && holds[i] !== holds[j]) {
          const [knight, other] = holds[i] ? [a, b] : [b, a];
          const boss = firm[i] || firm[j];
          const given = (penetration / 2) * GROUND_GIVEN;
          const [gives, rest] = boss ? [Math.min(penetration, MAKES_WAY), 0] : [given, penetration - given];
          [aShare, bShare] = holds[i] ? [gives, rest] : [rest, gives];
          if (!boss) {
            // (Dead ahead of him one would only push: off to the side, if it is on its way past him; and the
            // first of a row that queues up straight behind it makes a start, so that the row comes round him.)
            const past = other.targetUid !== knight.uid && other.state === "moving";
            if (Math.abs(nx) < (past ? 0.25 : 0.03)) other.pos.x += (other.pos.x < knight.pos.x ? -1 : 1) * (past ? 1.2 : 0.5);
          }
        }
        a.pos.x -= nx * aShare;
        a.pos.y -= ny * aShare;
        b.pos.x += nx * bShare;
        b.pos.y += ny * bShare;
      }
    }
  }
  // Whatever stands in the room for good: one goes round it, by whichever side is nearer.
  for (const p of posts) {
    for (const u of units) {
      if (apart(u, caged)) continue;
      const [dx, dy] = [u.pos.x - p.x, u.pos.y - p.y];
      const far = p.r + u.radius;
      const d = Math.hypot(dx, dy);
      if (d >= far) continue;
      // (Dead ahead of it, one would only push: off to the side, then.)
      const [nx, ny] = d < 0.01 ? [1, 0] : [dx / d, dy / d];
      const side = Math.abs(nx) < 0.25 ? (nx < 0 ? -1.2 : 1.2) : 0;
      u.pos.x = p.x + nx * far + side;
      u.pos.y = p.y + ny * far;
    }
  }
  // Keep everyone inside the field.
  for (const u of units) {
    u.pos.x = clamp(u.pos.x, u.radius, FIELD_WIDTH - u.radius);
    u.pos.y = clamp(u.pos.y, Math.max(u.radius, getUnitDef(u.defId).headroom ?? 0, u.rare ? RARE_HEADROOM : 0), FIELD_HEIGHT - u.radius);
  }
}

/** How near a melee unit walks up to its target: just outside body contact (both
 *  radii) rather than exactly on the collision boundary, where the per-tick
 *  push-apart would jitter it. Overflow attackers hold back at a queue ring; a piece
 *  of the Abomination bumps into nobody, so one may stand right over it. */
export function standoff(unit: Unit, target: Unit, units: Unit[]): number {
  if (target.limb) return 48;
  const crowded = meleeAttackerCount(target, units, unit.uid) >= MAX_MELEE_SURROUND;
  return target.radius + unit.radius + (crowded ? 28 : 8);
}

/**
 * A melee unit within reach of a target that is getting away, between two blows:
 * does it walk after it? Without this it stood until the target was a hair out of
 * reach, took one step, stood again: a stutter, four times a second.
 *
 * So: swing (feet planted), walk right up to it, plant the feet, swing. Behind one
 * that is about as fast as itself it keeps walking until the blow is due. It never
 * holds a blow back: whoever is in reach with the weapon ready strikes.
 */
export function follows(unit: Unit, target: Unit, units: Unit[], d: number, reach: number): boolean {
  if (unit.range > 80 || unit.moveSpeed <= 0 || !target.stride) return false;
  const near = standoff(unit, target, units);
  // Whoever comes walking does not stop on the very edge of its reach.
  if (unit.state === "moving" && d > Math.max(near, reach - EDGE)) return true;
  const v = dir(unit.pos, target.pos);
  const pace = Math.hypot(target.stride.x, target.stride.y);
  const gains = Math.hypot(target.stride.x * sideways(unit, target), target.stride.y);
  // Already walking, it goes by how fast the other one is: somebody who runs in a
  // circle gets nearer one tick and farther the next.
  const walking = unit.state === "moving";
  if ((walking ? pace : target.stride.x * v.x + target.stride.y * v.y) < 0.05) return false;
  const left = unit.attackCooldown;
  const every = Math.max(unit.swingEvery ?? left, 1);
  // Time to raise the weapon, if the target will still be in reach by then.
  if (left <= every * PLANT && d + gains * left <= reach) return false;
  if (walking) {
    // Right behind them it walks on for as long as that takes it anywhere.
    const own = unit.stride ? Math.hypot(unit.stride.x, unit.stride.y) : 0;
    const step = unit.moveSpeed * SEC_PER_TICK * 0.4;
    return d > near || (pace > step && own > step);
  }
  return every - left >= every * PLANT && d > near + (reach - near) / 3;
}
/** The part of a swing it stands for, after the blow and before the next. */
const PLANT = 0.3;
const EDGE = 5;

/** Something nobody walks through: a treasure room's chests, while there is a fight. */
export interface Post extends Vec2 {
  r: number;
}

export interface MovementContext {
  units: Unit[];
  posts?: readonly Post[];
  unitsByUid: Map<string, Unit>;
  /** Per-team move-speed mods (Endless boons). Identity/undefined = no change. */
  teamMods?: { player: TeamMods; enemy: TeamMods };
  /** Floor that is about to be hit (engine/BossMoves): nobody walks into it. */
  marks?: readonly FloorMark[];
}

/** Team move-speed multiplier for a unit (1 when no mods are supplied). */
function teamMoveMult(
  team: Team,
  teamMods: MovementContext["teamMods"]
): number {
  return teamMods ? teamMods[team].moveSpeedMult : 1;
}

/** Equipment move-speed multiplier (Wanderer's Cloak) — 1 for unequipped
 *  units, so itemless sims stay byte-identical. */
function itemMoveMult(unit: Unit): number {
  return unit.itemMods?.moveSpeedMult ?? 1;
}

/** Whoever has risen runs back to its place this much faster than it walks. */
const RUNS_BACK = 1.6;

/**
 * Advance movement for one tick. A unit moves only if it is in the `moving`
 * state (the CombatSystem decides state each tick before this runs).
 */
export function stepMovement(ctx: MovementContext): void {
  const { units, unitsByUid, teamMods, marks = [] } = ctx;
  const were = units.map((u) => ({ x: u.pos.x, y: u.pos.y }));

  for (const unit of units) {
    // An Orc mid-charge has its movement driven by CombatSystem (stepCharge);
    // skip it here so the dash isn't applied twice in one tick. In fear nobody
    // drives it: then it flees like anybody else, and charges on afterwards.
    if (unit.chargeTicks > 0 && !isFeared(unit)) continue;

    // An Outlaw mid-Killing-Spree is teleported by CombatSystem (stepKillingSpree);
    // skip it here so normal movement never fights the blink.
    if (unit.spreeTicks > 0) continue;

    // A boss in the middle of a big move goes where the move takes it, and so
    // does whoever it has hold of or has thrown.
    if (unit.bossMove || unit.heldBy || unit.thrown) continue;

    // --- Homing blob: ooze toward a fixed anchor, ignoring combat ----------
    // A Slime Knight split blob (homeAnchor set, no target) races back to the
    // corpse to reincarnate the knight; its arrival is resolved in the kit's
    // onTick. It idles out of the combat loop each tick (no target), so this runs
    // ahead of the normal moving-state gate below. Stunned/dead blobs hold — the
    // combat loop parks them in those states, which this branch declines to move.
    if (
      unit.homeAnchor &&
      (unit.state === "idle" || unit.state === "moving")
    ) {
      const home = unit.homeAnchor;
      const homeSpeed =
        unit.moveSpeed *
        moveSpeedMultiplier(unit) *
        teamMoveMult(unit.team, teamMods) *
        itemMoveMult(unit) *
        SEC_PER_TICK;
      if (dist(unit.pos, home) > 4) {
        const v = dir(unit.pos, home);
        unit.pos.x += v.x * homeSpeed;
        unit.pos.y += v.y * homeSpeed;
        unit.facing = v.x >= 0 ? 1 : -1;
      }
      continue;
    }

    // Movement runs in the moving state. Ranged units are also allowed to
    // reposition while attacking, so they can kite-and-shoot rather than stand
    // and trade. Stunned / casting / dead never move.
    const ranged = unit.range > 80;
    const canMove =
      unit.state === "moving" || (ranged && unit.state === "attacking");
    if (!canMove) continue;

    const speed =
      unit.moveSpeed *
      moveSpeedMultiplier(unit) *
      teamMoveMult(unit.team, teamMods) *
      itemMoveMult(unit) *
      (unstoppable(unit) ? STORM_PACE : 1) *
      SEC_PER_TICK;

    // --- Out of a marked patch of floor, by the way it picked --------------
    if (unit.runTo) {
      const left = dist(unit.pos, unit.runTo);
      const v = dir(unit.pos, unit.runTo);
      const step = Math.min(left, speed);
      unit.pos.x += v.x * step;
      unit.pos.y += v.y * step;
      if (unit.state === "moving") unit.facing = v.x >= 0 ? 1 : -1;
      continue;
    }

    // --- To its post, and back to it when it is pushed off -----------------
    if (unit.post) {
      const step = Math.min(dist(unit.pos, unit.post), speed * (unit.runsBack ? RUNS_BACK : 1));
      const v = dir(unit.pos, unit.post);
      unit.pos.x += v.x * step;
      unit.pos.y += v.y * step;
      if (Math.abs(v.x) > 0.2) unit.facing = v.x >= 0 ? 1 : -1;
      continue;
    }

    // --- Fear: flee from the source of terror -----------------------------
    const fearEffect = unit.effects.find((e) => e.type === "fear");
    if (fearEffect) {
      const fearSource = unitsByUid.get(fearEffect.source);
      if (fearSource) {
        const away = dir(fearSource.pos, unit.pos);
        unit.pos.x += away.x * speed;
        unit.pos.y += away.y * speed;
        unit.facing = away.x >= 0 ? 1 : -1;
      }
      continue; // feared units do nothing but run
    }

    const target = unit.targetUid ? unitsByUid.get(unit.targetUid) : null;
    if (!target || target.state === "dead") continue;

    const d = strikeDist(unit, target);
    const stopDist = unit.range + unit.radius * 0.5;

    const isMeleeRange = unit.range <= 80;

    // --- Ranged kiting ----------------------------------------------------
    // A ranged unit wants to keep its distance. If any enemy gets closer than
    // its comfort band, it steps directly away (while still in firing range),
    // instead of standing still and trading blows. This is what makes archers
    // and casters behave like skirmishers rather than melee.
    if (!isMeleeRange) {
      const comfort = unit.range * 0.7;
      // Find the nearest enemy (the immediate threat), not just the target.
      let nearest: Unit | null = null;
      let nd = Infinity;
      for (const e of units) {
        if (e.state === "dead" || e.team === unit.team) continue;
        if (isStealthed(e)) continue; // can't kite away from what you can't see
        const ed = dist(unit.pos, e.pos);
        if (ed < nd) {
          nd = ed;
          nearest = e;
        }
      }
      if (nearest && nd < comfort) {
        // Base retreat: directly away from the threat.
        const away = dir(nearest.pos, unit.pos);
        let mx = away.x;
        let my = away.y;

        // Corner/wall escape: if backing away would press us into an edge, add
        // a sideways (tangential) component toward whichever direction has more
        // open room, so the unit slides along the wall instead of wedging in.
        const margin = unit.radius + 36; // how close to an edge counts as "near"
        const nearLeft = unit.pos.x < margin;
        const nearRight = unit.pos.x > FIELD_WIDTH - margin;
        const nearTop = unit.pos.y < margin + (getUnitDef(unit.defId).headroom ?? 0);
        const nearBottom = unit.pos.y > FIELD_HEIGHT - margin;

        // Perpendicular to the threat direction (two candidate slide axes).
        const perpX = -away.y;
        const perpY = away.x;

        if (nearLeft || nearRight || nearTop || nearBottom) {
          // Pick the perpendicular sign that points toward open space (field center).
          const toCenterX = FIELD_WIDTH / 2 - unit.pos.x;
          const toCenterY = FIELD_HEIGHT / 2 - unit.pos.y;
          const sign =
            perpX * toCenterX + perpY * toCenterY >= 0 ? 1 : -1;
          // Blend: mostly slide along the wall, a little still away from threat.
          mx = away.x * 0.35 + perpX * sign * 1.0;
          my = away.y * 0.35 + perpY * sign * 1.0;

          // If jammed hard into a horizontal edge, force vertical escape, and
          // vice-versa, so we never keep pushing straight into the wall.
          if (nearLeft || nearRight) {
            mx = (nearLeft ? 1 : -1) * 0.3 + mx * 0.2;
            my = Math.sign(my || (toCenterY >= 0 ? 1 : -1)) * 1.0;
          }
          if (nearTop || nearBottom) {
            my = (nearTop ? 1 : -1) * 0.3 + my * 0.2;
            mx = Math.sign(mx || (toCenterX >= 0 ? 1 : -1)) * 1.0;
          }
        }

        // Normalize the move vector and step.
        const len = Math.hypot(mx, my) || 1;
        const to = { x: unit.pos.x + (mx / len) * speed, y: unit.pos.y + (my / len) * speed };
        if (!stepsInto(unit, marks, unit.pos, to)) unit.pos = to;
        unit.facing = target.pos.x >= unit.pos.x ? 1 : -1;
        continue; // handled this unit's movement
      }
    }

    // Still well within attack reach (range + radius).
    const desiredStop = isMeleeRange ? standoff(unit, target, units) : stopDist;

    // Advance toward the target in the moving state — and, for RANGED units,
    // also while attacking: they close from the edge of reach to their stop
    // distance without breaking fire (round-2 user request, 2026-07-22).
    // Melee stays moving-only: a melee unit advancing mid-swing would shove
    // through the surround ring. Deterministic — same inputs, same path;
    // digests change because positions do (advance-fire IS a gameplay
    // change; a balance sweep is on the follow-up list).
    if (
      (unit.state === "moving" || (ranged && unit.state === "attacking")) &&
      d > desiredStop
    ) {
      const v = dir(unit.pos, target.pos);
      // Right behind somebody (`follows`) it keeps their pace.
      const step = isMeleeRange && d <= unit.range + unit.radius ? Math.min(speed, along(unit, target, v, d - desiredStop)) : speed;
      const on = { x: unit.pos.x + v.x * step, y: unit.pos.y + v.y * step };
      const to = stepsInto(unit, marks, unit.pos, on) ? wayRound(unit, marks, unit.pos, on, target.pos) : on;
      if (!to) continue;
      unit.pos = to;
      unit.facing = v.x >= 0 ? 1 : -1;
    }
  }

  units.forEach((u, i) => (u.stride = { x: u.pos.x - were[i].x, y: u.pos.y - were[i].y }));
  resolveCollisions(units, ctx.posts);
  keepOut(units);
  keepRing(units);
}
