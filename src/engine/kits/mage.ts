// Mage (defId "mage") — a ranged controller.
//   Visage of a Ranger (Rare) — a violet ghost of our Ranger stands and shoots beside
//               it. It stays until it falls and comes back 12 s later; it takes
//               nobody's place on the field (VISAGE_IDS in flushSpawns).
//   Visage of a Knight (Epic) — one of our Knight as well, in front of him: the Roar and
//               a third of his health; back after 20 s.
//   Visage of a Cleric (Legendary) — and one of our Cleric on his other side: a third
//               of a Mend; back after 20 s.
// From the start:
//   Polymorph — a 1s cast (20s cooldown) that turns the nearest non-summoned,
//               un-sheeped, visible enemy into a harmless sheep for 7s; it can't
//               act until it reverts. Only real (deckable) units can be sheeped —
//               summons (wolves/skeletons/clones/turrets) are immune.
// Cast-time ability: the engine owns the cast bar; the kit supplies wantsToCast
// (the begin-cast gate — so the Mage doesn't freeze winding up with no legal
// target) and fireAbility (the effect on completion), plus its own target picker.
import type { AbilityId, Quality, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
import { FIELD_HEIGHT, FIELD_WIDTH, secToTicks } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import {
  applyEffect,
  isPolymorphed,
  isSilenced,
  isStealthed,
  isStunned,
  makeEffect,
} from "../StatusEffectSystem";
import { rankedTicks, rankPower } from "../Growth";
import { ABILITIES } from "@/data/abilities";
import { learned } from "@/data/promotions";

/** Where a ghost comes: this far from him. The Ranger's on the side with more room. */
const BESIDE = 60;
/** It strikes, roars and casts once it is there to be seen. */
const FORMS_SEC = 0.9;
/** They come one after the other. */
const NEXT_SEC = 0.4;

/** His ghosts, one for each quality: `at` in steps of BESIDE, x toward the side with more
 *  room and y toward the enemy. */
const GHOSTS: ReadonlyArray<{ q: Quality; id: AbilityId; at: Vec2 }> = [
  { q: "rare", id: "visage_ranger", at: { x: 1, y: -0.1 } },
  { q: "epic", id: "visage_knight", at: { x: 0.3, y: 1.1 } },
  { q: "legendary", id: "visage_cleric", at: { x: -1, y: -0.2 } },
];

/** The visages: there from the start, each until it falls; and back a while after. */
function callVisages(unit: Unit, ctx: KitCtx): void {
  const { raised } = unit;
  if (!raised) return;
  const held = isStunned(unit) || isSilenced(unit) || isPolymorphed(unit);
  const side = unit.pos.x > FIELD_WIDTH / 2 ? -BESIDE : BESIDE;
  const ahead = unit.team === "player" ? -BESIDE : BESIDE;
  let called = false;
  for (const { q, id, at } of GHOSTS) {
    if (!learned(unit, id)) continue;
    if (ctx.allies.some((a) => a.defId === id && a.spawnedBy === unit.uid)) {
      raised.waits[q] = rankedTicks(unit, ABILITIES[id].cooldown);
      continue;
    }
    if (called) raised.waits[q] = Math.max(raised.waits[q] ?? 0, secToTicks(NEXT_SEC));
    if (raised.waits[q] || held) continue;
    called = true;
    const pos = { x: clamp(unit.pos.x + side * at.x, 40, FIELD_WIDTH - 40), y: clamp(unit.pos.y + ahead * at.y, 40, FIELD_HEIGHT - 40) };
    ctx.spawnUnit(id, unit.team, pos, (ghost) => {
      ghost.attackCooldown = ghost.swingEvery = secToTicks(FORMS_SEC);
      ghost.abilityCooldown = Math.max(ghost.abilityCooldown, secToTicks(FORMS_SEC));
    }, true);
  }
}

const POLYMORPH_DURATION_SEC = 7;

// Nearest legal sheep target, or null. Skips summons (sheep the master, not the
// minion — Depths monsters are real enemies, NOT summons), already-sheeped,
// stealthed, and polymorph-warded foes (bosses: don't wind up a cast that
// StatusEffectSystem would drop at application). Shared by wantsToCast (begin
// gate) and fireAbility (re-evaluated on completion). Ties broken by uid.
export function polymorphTarget(unit: Unit, enemies: Unit[]): Unit | null {
  let best: Unit | null = null;
  let bestD = Infinity;
  for (const e of enemies) {
    if (e.state === "dead") continue;
    if (SUMMONED_UNIT_IDS.has(e.defId)) continue;
    if (getUnitDef(e.defId).wardedAgainst?.includes("polymorph")) continue;
    if (isPolymorphed(e) || isStealthed(e)) continue;
    const d = dist(unit.pos, e.pos);
    if (d < bestD || (d === bestD && best != null && e.uid < best.uid)) {
      bestD = d;
      best = e;
    }
  }
  return best;
}

// Sheep the nearest legal target (re-evaluated on cast completion). Exported
// for the Archmage's Grand Grimoire, which can roll the same sheep.
export function castPolymorph(ctx: KitCtx): boolean {
  const target = polymorphTarget(ctx.unit, ctx.enemies);
  if (!target) return false;

  applyEffect(
    target,
    makeEffect("polymorph", {
      source: ctx.unit.uid,
      durationSec: POLYMORPH_DURATION_SEC * rankPower(ctx.unit),
      ...(ctx.unit.rare ? { taps: true as const } : {}),
    })
  );
  // It can't keep acting on whatever it was doing.
  if (isPolymorphed(target)) ctx.did?.("sheep");
  target.targetUid = null;
  target.castTicks = 0;
  target.castTicksMax = 0;
  ctx.spawnVfx({
    kind: "frost",
    pos: { x: target.pos.x, y: target.pos.y - 4 },
    life: secToTicks(0.5),
    maxLife: secToTicks(0.5),
    color: "#f0abfc", // magic pink poof
  });
  return true;
}

export const mageKit: UnitKit = {
  roleClass: "ranged",

  wantsToCast(ctx) {
    return polymorphTarget(ctx.unit, ctx.enemies) != null;
  },

  fireAbility: castPolymorph,

  onTick: callVisages,
};
