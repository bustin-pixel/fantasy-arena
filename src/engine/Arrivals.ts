// ============================================================================
// Arrivals — monsters on their WAY IN.
//
// A dungeon's horde used to appear on the top edge of the field. Now each one
// makes an entrance (through a gate, up out of the floor, out of a puddle...),
// and until that is over it is not in the fight: it sits in `state.arrivals`,
// already created and scaled, and joins `state.units` when its time is up.
//
// The rule that keeps the difficulty where it was: a monster joins at the
// moment, and at the depth, it would have WALKED to from the old spawn line.
// Coming up out of the ground halfway down the arena therefore takes as long as
// strolling there did (the first part of the wait is simply not shown).
//
// Deterministic and React-free like the rest of the engine: where and how one
// enters is a pure function of its id and the x the wave director rolled for
// it, so the wave RNG is drawn exactly as before. The PICTURE of an entrance is
// presentation only (engine/EntranceFx), driven by `age`.
// ============================================================================

import type { Arrival, EntranceKind, Unit, Vec2 } from "@/types";
import { getUnitDef } from "@/data/units";
import { FIELD_WIDTH, secToTicks } from "@/utils/constants";
import type { SimState } from "./CombatSystem";

/** The line monsters used to appear on; every entrance is timed against it. */
export const SPAWN_Y = 18;
/** Where one that still drops in lands: just clear of the far wall's foot. */
export const DROP_Y = 34;

/** Seconds from "this one is coming" to standing in front of the far gate. */
const GATE_SEC = 1.5;
/** A side gate shows only the last stretch of the wait. */
const SIDE_SHOW_SEC = 1.2;
/** The side gates' own height on the field, and how far in one stops. */
const SIDE_Y = 334;
const SIDE_IN = 70;
/** Rolled this close to an edge, a quick one takes that side's gate (about one
 *  in four). Slow ones never do: the side gates are half-way to the band, and
 *  they would have to be kept waiting for ten seconds to make that fair. */
const SIDE_ROLL = 105;
const SIDE_MIN_SPEED = 60;
/** Anything drawn larger than this does not fit through a gate. */
const GATE_MAX_SCALE = 1.25;

/** Climbing out of the floor: how long it takes, and the stretch it uses. */
const GRAVE: Record<string, { sec: number; y: [number, number] }> = {
  zombie_shambler: { sec: 1.8, y: [80, 125] },
  skeleton: { sec: 1.6, y: [130, 200] },
};
/** Clear floor wanted round a hole, so nobody is dug up from under. */
const GRAVE_CLEAR = 56;

/** Entrances that begin with the boss banner rather than after it. */
const TELEGRAPHED: Record<string, { kind: EntranceKind; sec: number; at: (roll: number) => Vec2 }> = {
  // Puddles seep up, run together and stand up.
  slime: { kind: "puddle", sec: 3.7, at: (roll) => ({ x: Math.max(140, Math.min(340, roll)), y: 110 }) },
  // Too fat for the gate: he strains, sticks, and takes the archway with him.
  bloater: { kind: "squeeze", sec: 4.6, at: () => ({ x: FIELD_WIDTH / 2, y: 82 }) },
};

/** True for the ones whose entrance IS the announcement (see above). */
export function entersOnTelegraph(defId: string): boolean {
  return defId in TELEGRAPHED;
}

interface Plan {
  kind: EntranceKind;
  pos: Vec2;
  /** Ticks until it joins the fight, and how many of those are shown. */
  ticks: number;
  shown: number;
}

function planGrave(state: SimState, defId: string, roll: number, speed: number): Plan {
  const g = GRAVE[defId];
  const others: Vec2[] = [
    ...state.units.filter((u) => u.state !== "dead").map((u) => u.pos),
    ...state.arrivals.map((a) => a.unit.pos),
  ];
  let best: Vec2 | null = null;
  let bestGap = -1;
  for (let i = 0; i < 3; i++) {
    const f = (roll * 0.618034 + i / 3) % 1;
    const p = { x: roll, y: Math.round(g.y[0] + f * (g.y[1] - g.y[0])) };
    let gap = Infinity;
    for (const o of others) gap = Math.min(gap, Math.hypot(o.x - p.x, o.y - p.y));
    if (gap > bestGap) {
      best = p;
      bestGap = gap;
    }
    if (gap >= GRAVE_CLEAR) break;
  }
  const pos = best!;
  const shown = secToTicks(g.sec);
  return { kind: "grave", pos, shown, ticks: Math.max(shown, secToTicks((pos.y - SPAWN_Y) / speed)) };
}

/** How `defId` comes in, or null when it still drops in (bosses too big for a
 *  gate, until their own entrances are drawn). `roll` is the wave's x roll. */
function planFor(state: SimState, defId: string, roll: number): Plan | null {
  const def = getUnitDef(defId);
  const t = TELEGRAPHED[defId];
  if (t) {
    const ticks = secToTicks(t.sec);
    return { kind: t.kind, pos: t.at(roll), ticks, shown: ticks };
  }
  const speed = Math.max(20, def.moveSpeed);
  if (defId in GRAVE) return planGrave(state, defId, roll, speed);
  if ((def.battleScale ?? 1) > GATE_MAX_SCALE) return null;

  const west = roll < SIDE_ROLL;
  if (speed >= SIDE_MIN_SPEED && (west || roll > FIELD_WIDTH - SIDE_ROLL)) {
    const shown = secToTicks(SIDE_SHOW_SEC);
    return {
      kind: west ? "west" : "east",
      pos: { x: west ? SIDE_IN : FIELD_WIDTH - SIDE_IN, y: SIDE_Y },
      shown,
      ticks: Math.max(shown, secToTicks((SIDE_Y - SPAWN_Y) / speed)),
    };
  }
  // The far gate, then fanning out toward the side it was rolled for.
  const y = Math.max(70, Math.min(170, SPAWN_Y + speed * GATE_SEC));
  const fan = Math.min(100, (y - 34) * 0.9);
  const x = FIELD_WIDTH / 2 + Math.max(-fan, Math.min(fan, roll - FIELD_WIDTH / 2));
  const ticks = secToTicks(GATE_SEC);
  return { kind: "north", pos: { x, y }, ticks, shown: ticks };
}

/** Send a freshly made monster in. `unit` is fully scaled and levelled; only
 *  its position is decided here. */
export function sendIn(state: SimState, unit: Unit, roll: number): void {
  const p = planFor(state, unit.defId, roll);
  if (!p) {
    unit.pos = { x: roll, y: DROP_Y };
    state.units.push(unit);
    return;
  }
  unit.pos = { x: p.pos.x, y: p.pos.y };
  unit.entered = true;
  state.arrivals.push({ unit, kind: p.kind, age: 0, ticks: p.ticks, shown: p.shown });
}

/** One tick for everybody still on the way in; those who have arrived join the
 *  fight, in the order they were sent. Call before stepSimulation. */
export function stepArrivals(state: SimState): void {
  if (state.arrivals.length === 0) return;
  const waiting: Arrival[] = [];
  for (const a of state.arrivals) {
    a.age++;
    if (a.age >= a.ticks) state.units.push(a.unit);
    else waiting.push(a);
  }
  state.arrivals = waiting;
}
