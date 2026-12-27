// The treasure goblin: he sat in the best chest of a treasure room (data/roomSecrets), and
// what was in it is now in his sack. He never fights. He freezes, grins, hops out and runs:
// across the room and back, round everybody, and out by one of the side ways. The warband
// goes after him by itself; brought down in time, he pays for it (screens/BattleScreen).
import type { BossMove, Unit, Vec2 } from "@/types";
import type { KitCtx, UnitKit } from "./UnitKit";
import { FIELD_WIDTH, SEC_PER_TICK, secToTicks } from "@/utils/constants";
import { dist } from "@/utils/math";
import { onAir } from "../BossMoves";
import { isIncapacitated, moveSpeedMultiplier } from "../StatusEffectSystem";
import { GOBLIN_GONE, POP_HOPS, POP_LANDS, POP_TICKS } from "./rares/beats";
import { rareKit } from "./rares/moves";

/** How far in front of the chest he lands. */
const HOPS = 46;
/** Level with the side ways, a unit's middle; and where he is as good as out. */
export const WAY_Y = 308;
const OUT = 30;
const SLOWED = 0.5;
const STUCK_MOST = secToTicks(2);
/** His way for the door on the right, from the middle of the room: the longer the more of
 *  them get a blow in. */
const RUN: readonly Vec2[] = [{ x: 132, y: 430 }, { x: 352, y: 500 }, { x: 120, y: 566 }, { x: 384, y: 432 }, { x: FIELD_WIDTH - OUT, y: WAY_Y }];
export const goblinRun = (way: "w" | "e"): Vec2[] => RUN.map((p) => (way === "e" ? { ...p } : { x: FIELD_WIDTH - p.x, y: p.y }));

/** Up he comes, out of the chest at \`pos\`. */
export const pops = (unit: Unit, way: "w" | "e"): BossMove => ({
  id: "goblin_pops", t: 0, ticks: POP_TICKS + 1, stopBefore: 0, from: { ...unit.pos }, aim: { x: unit.pos.x, y: unit.pos.y + HOPS }, untouchable: true, away: true, air: [POP_HOPS, POP_LANDS], hop: way === "e" ? 1 : -1,
});

function pop(unit: Unit, mv: BossMove): void {
  if (mv.t >= POP_HOPS && mv.t < POP_LANDS) unit.pos = onAir(mv);
  if (mv.t === POP_LANDS) mv.untouchable = undefined;
  if (mv.t < POP_TICKS) return;
  unit.bossMove = {
    id: "goblin_runs", t: 0, ticks: 20 * 60, stopBefore: 0, from: { ...unit.pos }, aim: { x: unit.pos.x + mv.hop!, y: unit.pos.y }, away: true,
    spots: goblinRun(mv.hop! > 0 ? "e" : "w"), hop: 0,
  };
}

/** So far along what is left of his way. */
function onward(pos: Vec2, spots: readonly Vec2[], hop: number, step: number): { pos: Vec2; hop: number } {
  let [here, i, left] = [pos, hop, step];
  while (i < spots.length) {
    const d = dist(here, spots[i]);
    if (d > left) return { pos: { x: here.x + ((spots[i].x - here.x) / d) * left, y: here.y + ((spots[i].y - here.y) / d) * left }, hop: i };
    [here, left, i] = [{ ...spots[i] }, left - d, i + 1];
  }
  return { pos: here, hop: i };
}

function run(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over) {
    if (mv.t >= mv.over.t + GOBLIN_GONE) ctx.devour(unit);
    return;
  }
  const spots = mv.spots!;
  // (Drawn on his way from here to the next: `goesOn` in kits/rares/mimic does the same.)
  if (mv.air?.[0] === mv.t) unit.pos = { ...mv.aim };
  if (mv.hop! >= spots.length) {
    // Over the threshold, and nobody is quick enough now.
    mv.over = { t: mv.t, how: "missed" };
    mv.untouchable = true;
    mv.caught = { ...unit.pos };
    [mv.from, mv.aim, mv.air] = [{ ...unit.pos }, { x: unit.pos.x + (unit.pos.x > FIELD_WIDTH / 2 ? 1 : -1), y: unit.pos.y }, undefined];
    return;
  }
  // (He wriggles: what slows others slows him half as much, and he is only ever stopped
  // for so long.)
  const stuck = isIncapacitated(unit) && (mv.gain ?? 0) < STUCK_MOST;
  if (stuck) mv.gain = (mv.gain ?? 0) + 1;
  const step = stuck ? 0 : unit.moveSpeed * (1 - (1 - moveSpeedMultiplier(unit)) * SLOWED) * SEC_PER_TICK;
  if (step <= 0) return;
  const next = onward(unit.pos, spots, mv.hop!, step);
  mv.hop = next.hop;
  [mv.from, mv.aim, mv.air] = [{ ...unit.pos }, next.pos, [mv.t + 1, mv.t + 2]];
  unit.facing = next.pos.x >= unit.pos.x ? 1 : -1;
}

const own: UnitKit = { roleClass: "melee" };
export const treasureGoblinKit = rareKit(own, [], {}, { goblin_pops: pop, goblin_runs: run });
