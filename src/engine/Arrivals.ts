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
import { CLIMBS } from "./kits/demonGiantBeats";
import { BEARERS_IN, JESTER_IN, PRIESTESS_IN } from "./kits/rares/princeBeats";
import { GIANT_POS } from "./Rift";
import type { SimState } from "./CombatSystem";

/** The line monsters used to appear on; every entrance is timed against it. */
export const SPAWN_Y = 18;
/** Where one that still drops in lands: just clear of the far wall's foot. */
export const DROP_Y = 34;

/** Seconds from "this one is coming" to standing in front of the far gate. */
const GATE_SEC = 1.5;
/** A side gate shows only the last stretch of the wait. */
export const SIDE_SHOW_SEC = 1.2;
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

/** Coming up out of the floor: how long it takes, and the stretch it uses. */
const GRAVE: Record<string, { kind?: EntranceKind; sec: number; y: [number, number]; x?: [number, number] }> = {
  zombie_shambler: { sec: 1.8, y: [80, 125] },
  skeleton: { sec: 1.6, y: [130, 200] },
  skeleton_archer: { sec: 1.65, y: [134, 190] },
  // Quick: it bursts out and leaps clear.
  ghoul: { sec: 1.35, y: [146, 215] },
  // Not dug out: old bones rise round a spot, and he is standing in them.
  bonecaller: { kind: "bones", sec: 2.1, y: [123, 150] },
  // Plants grow where they stand. The pod swells slowly and is no quicker at
  // walking; the Dryad is up in a flash, after a wait nobody sees.
  spore_pod: { kind: "sprout", sec: 3, y: [92, 126] },
  dryad: { kind: "grow", sec: 1.7, y: [128, 196] },
  // Nor do these dig: sparks snap together, a ring of fire tears open, and a
  // shadow slides in from the side and stands up.
  arcane_wisp: { kind: "sparks", sec: 1.75, y: [118, 166] },
  imp: { kind: "portal", sec: 2.15, y: [128, 182] },
  cultist: { kind: "shade", sec: 2.3, y: [106, 140] },
  // Down on a chain, in a crate, and as a heap of scrap thrown in at the gate.
  clockwork_spider: { kind: "chain", sec: 1.6, y: [150, 214] },
  sentry: { kind: "crate", sec: 2.5, y: [108, 148] },
  animated_armor: { kind: "scrap", sec: 3.2, y: [160, 192] },
  // Out of the dust in a sunbeam, and as smoke from under the shut gate.
  light_wisp: { kind: "beam", sec: 1.8, y: [118, 166] },
  shadow_wraith: { kind: "smoke", sec: 2.75, y: [140, 200] },
  // Up through the floor out of cold mist; and out of the air, shadow first.
  grave_chorister: { kind: "wail", sec: 2.35, y: [118, 170] },
  gargoyle: { kind: "glide", sec: 3, y: [108, 150] },
  // Over the top of the wall, and down a rope.
  cutpurse: { kind: "rooftop", sec: 2.05, y: [122, 182] },
  knife_thrower: { kind: "rope", sec: 2.5, y: [116, 170] },
  // The rift's, when it is not their masters who call them: paw prints come burning down from the way
  // ahead, a ring of fire, a shadow with wings, sparks, a pool of lava, and two fists.
  hellhound: { kind: "prints", sec: 1.7, y: [150, 214] },
  rift_imp: { kind: "portal", sec: 2.15, y: [128, 182] },
  winged_fiend: { kind: "glide", sec: 3, y: [128, 168], x: [116, 364] },
  lost_soul: { kind: "rift_sparks", sec: 1.6, y: [118, 176] },
  lava_spitter: { kind: "lava_pool", sec: 1.9, y: [112, 156] },
  pit_brute: { kind: "two_fists", sec: 2.6, y: [138, 172], x: [110, 370] },
};
/** Out of the trees at the nearer side, and over in one bound. */
const LEAP = { sec: 1.3, in: 92, y: [150, 262] as [number, number] };
/** Lopes in through the far way, rears up and roars: seen for all of it. */
const ROAR = { sec: 2.8, y: 184 };
/** Kicks the far gate in, stands there a moment, and walks in. */
const KICK = { sec: 3.05, fan: 58, y: [88, 112] as [number, number] };
/** The doors fly open and it is half-way across the room. */
const STORM_SEC = 1.9;
/** Walks in through the far way praying, and lights a small black sun. */
const PRAY = { sec: 3.1, fan: 74, y: [112, 150] as [number, number] };
/** A charge carries further into the room than a walk. */
const CHARGE_IN = 108;
const CHARGE_SIDE_SEC = 1.5;
/** Rolls in as a ball, and needs a moment to get its legs out. */
const ROLL_SEC = 2;
/** Clear floor wanted round a hole, so nobody is dug up from under. */
const GRAVE_CLEAR = 56;

/** Entrances that begin with the boss banner rather than after it. */
const TELEGRAPHED: Record<string, { kind: EntranceKind; sec: number; shown?: number; at: (roll: number) => Vec2 }> = {
  // Puddles seep up, run together and stand up.
  slime: { kind: "puddle", sec: 3.7, at: (roll) => ({ x: Math.max(140, Math.min(340, roll)), y: 110 }) },
  // Too fat for the gate: he strains, sticks, and takes the archway with him.
  // He lands far enough in for his head to be on a full 1080p screen.
  bloater: { kind: "squeeze", sec: 5.2, shown: 4.6, at: () => ({ x: FIELD_WIDTH / 2, y: 114 }) },
  // Comes up in pieces, and puts itself together. Far enough down for its head
  // to be on the screen in a wide window, so the banner has a moment alone.
  abomination: { kind: "gather", sec: 5.6, shown: 4.6, at: () => ({ x: FIELD_WIDTH / 2, y: 126 }) },
  // A circle burns itself into the ground and he rises through it.
  lich: { kind: "rite", sec: 4.2, at: (roll) => ({ x: Math.max(120, Math.min(360, roll)), y: 132 }) },
  // Too fast to see: out of the dark, round the den from wall to wall, a skid.
  dire_alpha: { kind: "streak", sec: 4.7, at: () => ({ x: FIELD_WIDTH / 2, y: 128 }) },
  // The mound in the middle of the den was asleep.
  apex_beast: { kind: "wake", sec: 4.4, at: (roll) => ({ x: Math.max(150, Math.min(330, roll)), y: 150 }) },
  // Light runs together under the floor; a heart comes up, wood grows round it.
  wildheart: { kind: "heart", sec: 4.8, at: (roll) => ({ x: Math.max(130, Math.min(350, roll)), y: 130 }) },
  // Roots creep in from every side of the room and weave themselves into it.
  elder_treant: { kind: "weave", sec: 6.1, shown: 5.6, at: () => ({ x: FIELD_WIDTH / 2, y: 132 }) },
  // The wrong spot, the wrong spot again, and there: room for a copy either side.
  archmage: { kind: "images", sec: 4.3, at: (roll) => ({ x: Math.max(178, Math.min(302, roll)), y: 132 }) },
  // Drops from the ceiling, and lights up in its own dust.
  rune_golem: { kind: "crash", sec: 5.6, shown: 5.1, at: () => ({ x: FIELD_WIDTH / 2, y: 140 }) },
  // Its core floats in and calls its parts through the side gates. Never in the
  // middle: that is where the boss of its floor comes to stand.
  ancient_automaton: {
    kind: "core",
    sec: 5,
    shown: 4.6,
    at: (roll) => ({ x: roll < FIELD_WIDTH / 2 ? Math.max(112, Math.min(144, roll)) : Math.max(336, Math.min(368, roll)), y: 132 }),
  },
  // The shut gate glows, sags, and he tears it open.
  forge_golem: { kind: "melt", sec: 6.3, shown: 6.2, at: () => ({ x: FIELD_WIDTH / 2, y: 134 }) },
  // A dark half and a light one, by opposite side gates; they meet and are one.
  eclipse_herald: { kind: "halves", sec: 5.4, shown: 5.2, at: (roll) => ({ x: Math.max(180, Math.min(300, roll)), y: 168 }) },
  // Falls out of the sky, stays down a while, and pulls itself up.
  penitent: { kind: "plunge", sec: 4.9, shown: 4.6, at: (roll) => ({ x: Math.max(140, Math.min(340, roll)), y: 148 }) },
  // Feathers first; then he sinks down, and the gold in him goes out.
  fallen_seraph: { kind: "descend", sec: 6.3, shown: 6.2, at: () => ({ x: FIELD_WIDTH / 2, y: 150 }) },
  // A guard walks in, stops and falls. It was right behind him.
  silencer: { kind: "behind", sec: 4.6, shown: 4.4, at: (roll) => ({ x: Math.max(150, Math.min(330, roll)), y: 140 }) },
  // Two guards, and then he climbs out of a door far too small for him.
  bandit_king: { kind: "retinue", sec: 7.7, shown: 7.6, at: () => ({ x: FIELD_WIDTH / 2, y: 148 }) },
  // On his throne since before anybody came in; his eyes light up, and he stands.
  demon_king: { kind: "throne", sec: 5.6, at: () => ({ x: FIELD_WIDTH / 2, y: KING_Y }) },
  // A portal cracks open in the floor, fire erupts, and he rises up out of it, slowly.
  demon_prince: { kind: "hell_portal", sec: 5.6, at: (roll) => ({ x: Math.max(170, Math.min(310, roll)), y: 172 }) },
  // He has stood there since they came out of the gate, in his cloak; then he throws it open.
  kings_hand: { kind: "cloaked", sec: 4.6, at: () => ({ x: FIELD_WIDTH / 2, y: HAND_Y }) },
  // Three arrows of light; he kneels where the third one strikes.
  eclipse_warden: { kind: "arrows", sec: 5.3, shown: 5.1, at: () => ({ x: FIELD_WIDTH / 2, y: 148 }) },
};

/** Where the Fallen King stands when he has got up from his throne. */
export const KING_Y = 232;
/** …and where the King's Hand waits in front of the keep. */
export const HAND_Y = 176;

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
  from?: Arrival["from"];
}

/** The clearest of three spots down `y`, at `x`: never on somebody's head. */
function clearSpot(state: SimState, x: number, roll: number, y: [number, number]): Vec2 {
  const others: Vec2[] = [
    ...state.units.filter((u) => u.state !== "dead").map((u) => u.pos),
    ...state.arrivals.map((a) => a.unit.pos),
  ];
  let best: Vec2 = { x, y: y[0] };
  let bestGap = -1;
  for (let i = 0; i < 3; i++) {
    const f = (roll * 0.618034 + i / 3) % 1;
    const p = { x, y: Math.round(y[0] + f * (y[1] - y[0])) };
    let gap = Infinity;
    for (const o of others) gap = Math.min(gap, Math.hypot(o.x - p.x, o.y - p.y));
    if (gap > bestGap) {
      best = p;
      bestGap = gap;
    }
    if (gap >= GRAVE_CLEAR) break;
  }
  return best;
}

function planGrave(state: SimState, defId: string, roll: number, speed: number): Plan {
  const g = GRAVE[defId];
  const pos = clearSpot(state, g.x ? Math.max(g.x[0], Math.min(g.x[1], roll)) : roll, roll, g.y);
  const shown = secToTicks(g.sec);
  const from = g.kind === "shade" ? (roll < FIELD_WIDTH / 2 ? "w" : "e") : undefined;
  return { kind: g.kind ?? "grave", from, pos, shown, ticks: Math.max(shown, secToTicks((pos.y - SPAWN_Y) / speed)) };
}

/** How `defId` comes in, or null when it still drops in (bosses too big for a
 *  gate, until their own entrances are drawn). `roll` is the wave's x roll. */
function planFor(state: SimState, defId: string, roll: number): Plan | null {
  const def = getUnitDef(defId);
  const t = TELEGRAPHED[defId];
  if (t) {
    const ticks = secToTicks(t.sec);
    return { kind: t.kind, pos: t.at(roll), ticks, shown: secToTicks(t.shown ?? t.sec) };
  }
  const speed = Math.max(20, def.moveSpeed);
  if (defId in GRAVE) return planGrave(state, defId, roll, speed);
  if ((def.battleScale ?? 1) > GATE_MAX_SCALE) return null;

  const wait = (y: number, shown: number) => ({ shown, ticks: Math.max(shown, secToTicks((y - SPAWN_Y) / speed)) });
  if (defId === "dire_wolf") {
    const w = roll < FIELD_WIDTH / 2;
    const pos = clearSpot(state, w ? LEAP.in : FIELD_WIDTH - LEAP.in, roll, LEAP.y);
    return { kind: "leap", from: w ? "w" : "e", pos, ...wait(pos.y, secToTicks(LEAP.sec)) };
  }

  const west = roll < SIDE_ROLL;
  const charges = defId === "razorback";
  const rolls = defId === "thornbeast";
  const storms = defId === "heretic_zealot";
  if (speed >= SIDE_MIN_SPEED && (west || roll > FIELD_WIDTH - SIDE_ROLL)) {
    const far = charges || rolls || storms ? CHARGE_IN : SIDE_IN;
    return {
      kind: charges ? "charge" : rolls ? "roll" : storms ? "storm" : west ? "west" : "east",
      from: west ? "w" : "e",
      pos: { x: west ? far : FIELD_WIDTH - far, y: SIDE_Y },
      ...wait(SIDE_Y, secToTicks(rolls ? ROLL_SEC : charges || storms ? CHARGE_SIDE_SEC : SIDE_SHOW_SEC)),
    };
  }
  if (defId === "grizzly") {
    const pos = { x: Math.max(140, Math.min(340, roll)), y: ROAR.y };
    return { kind: "roar", from: "n", pos, ...wait(pos.y, secToTicks(ROAR.sec)) };
  }
  const slow = defId === "eclipse_acolyte" ? PRAY : defId === "den_bruiser" ? KICK : null;
  if (slow) {
    const x = FIELD_WIDTH / 2 + Math.max(-slow.fan, Math.min(slow.fan, roll - FIELD_WIDTH / 2));
    const pos = clearSpot(state, x, roll, slow.y);
    return { kind: slow === PRAY ? "pray" : "kick", from: "n", pos, ...wait(pos.y, secToTicks(slow.sec)) };
  }
  // The far gate, then fanning out toward the side it was rolled for.
  const sec = rolls ? ROLL_SEC : storms ? STORM_SEC : GATE_SEC;
  const y = Math.max(70, Math.min(170, SPAWN_Y + speed * sec));
  const fan = Math.min(100, (y - 34) * 0.9);
  const x = FIELD_WIDTH / 2 + Math.max(-fan, Math.min(fan, roll - FIELD_WIDTH / 2));
  const ticks = secToTicks(sec);
  return { kind: charges ? "charge" : rolls ? "roll" : storms ? "storm" : "north", from: "n", pos: { x, y }, ticks, shown: ticks };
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
  state.arrivals.push({ unit, kind: p.kind, age: 0, ticks: p.ticks, shown: p.shown, from: p.from });
}

/** Those a boss calls in the middle of the fight: the first guard kicks the far gate in,
 *  the second comes through behind him; two thieves jump off the wall. (The Penitent's:
 *  one bursts through the doors, one rises from the grave.) */
export type CalledIn = "guard" | "second_guard" | "hunter" | "second_hunter" | "zealot" | "chorister" | "guard_west" | "guard_east"
  | "hound_1" | "hound_2" | "hound_3" | "imp_1" | "imp_2" | "imp_3" | "imp_4" | "fiend"
  | "giant" | "crawler_1" | "crawler_2" | "crawler_3" | "soul_1" | "soul_2" | "soul_3" | "soul_4" | "soul_5" | "brute" | "spitter_1" | "spitter_2"
  | "priestess" | "bearer_1" | "bearer_2" | "bat_1" | "bat_2" | "bat_3" | "bat_4" | "jester" | "out_of_rift";
const CALLED_IN: Record<CalledIn, { kind: EntranceKind; at: Vec2; shown?: number; from?: Arrival["from"] }> = {
  guard: { kind: "kick", at: { x: FIELD_WIDTH / 2 - 34, y: 104 } },
  second_guard: { kind: "north", at: { x: FIELD_WIDTH / 2 + 34, y: 104 }, shown: secToTicks(1.2) },
  hunter: { kind: "rooftop", at: { x: 130, y: 146 } },
  second_hunter: { kind: "rooftop", at: { x: FIELD_WIDTH - 130, y: 146 } },
  zealot: { kind: "storm", at: { x: FIELD_WIDTH / 2, y: 136 } },
  chorister: { kind: "wail", at: { x: 128, y: 168 } },
  // The Fallen King's: burning paw prints from behind his throne, rings of fire, a shadow.
  hound_1: { kind: "prints", at: { x: 92, y: 292 } },
  hound_2: { kind: "prints", at: { x: FIELD_WIDTH - 92, y: 292 } },
  hound_3: { kind: "prints", at: { x: 168, y: 330 } },
  imp_1: { kind: "portal", at: { x: 96, y: 196 } },
  imp_2: { kind: "portal", at: { x: FIELD_WIDTH - 96, y: 196 } },
  imp_3: { kind: "portal", at: { x: 58, y: 250 } },
  imp_4: { kind: "portal", at: { x: FIELD_WIDTH - 58, y: 250 } },
  fiend: { kind: "glide", at: { x: FIELD_WIDTH - 118, y: 232 } },
  // What the King becomes: he climbs out of the hole he fell into. His own come over its edge, up
  // out of its fire, and through the floor.
  giant: { kind: "climb", at: GIANT_POS, shown: CLIMBS },
  crawler_1: { kind: "over_edge", at: { x: 176, y: 292 }, shown: secToTicks(1.3) },
  crawler_2: { kind: "over_edge", at: { x: FIELD_WIDTH - 176, y: 292 }, shown: secToTicks(1.3) },
  crawler_3: { kind: "over_edge", at: { x: FIELD_WIDTH / 2, y: 292 }, shown: secToTicks(1.3) },
  soul_1: { kind: "rift_sparks", at: { x: 128, y: 262 }, shown: secToTicks(1.6) },
  soul_2: { kind: "rift_sparks", at: { x: FIELD_WIDTH - 128, y: 262 }, shown: secToTicks(1.6) },
  soul_3: { kind: "rift_sparks", at: { x: 72, y: 296 }, shown: secToTicks(1.6) },
  soul_4: { kind: "rift_sparks", at: { x: FIELD_WIDTH - 72, y: 296 }, shown: secToTicks(1.6) },
  soul_5: { kind: "rift_sparks", at: { x: FIELD_WIDTH / 2, y: 300 }, shown: secToTicks(1.6) },
  brute: { kind: "two_fists", at: { x: FIELD_WIDTH / 2, y: 470 }, shown: secToTicks(2.6) },
  spitter_1: { kind: "lava_pool", at: { x: 62, y: 352 }, shown: secToTicks(1.9) },
  spitter_2: { kind: "lava_pool", at: { x: FIELD_WIDTH - 62, y: 352 }, shown: secToTicks(1.9) },
  // The Fallen Prince's: she steps out of a whirl of bats; two shields come through a line of flames
  // before him; every drop off his blade grows wings; and a grin in a tall flame.
  priestess: { kind: "bat_cloud", at: { x: 84, y: 226 }, shown: PRIESTESS_IN },
  bearer_1: { kind: "fire_wall", at: { x: FIELD_WIDTH / 2 - 34, y: 236 }, shown: BEARERS_IN },
  bearer_2: { kind: "fire_wall", at: { x: FIELD_WIDTH / 2 + 34, y: 236 }, shown: BEARERS_IN },
  bat_1: { kind: "blood_drop", at: { x: 150, y: 240 } },
  bat_2: { kind: "blood_drop", at: { x: 210, y: 250 } },
  bat_3: { kind: "blood_drop", at: { x: 270, y: 250 } },
  bat_4: { kind: "blood_drop", at: { x: 330, y: 240 } },
  jester: { kind: "tall_flame", at: { x: FIELD_WIDTH - 110, y: 200 }, shown: JESTER_IN },
  // An imp climbs out of the ninth seal (it is told where the rift is).
  out_of_rift: { kind: "out_of_rift", at: { x: FIELD_WIDTH / 2, y: 260 } },
  // A key's bodyguards (engine/Twists): one by each side way, whoever they are.
  guard_west: { kind: "west", at: { x: SIDE_IN, y: SIDE_Y }, shown: secToTicks(SIDE_SHOW_SEC), from: "w" },
  guard_east: { kind: "east", at: { x: FIELD_WIDTH - SIDE_IN, y: SIDE_Y }, shown: secToTicks(SIDE_SHOW_SEC), from: "e" },
};
export function callIn(state: SimState, unit: Unit, who: CalledIn, ticks: number, at?: Vec2): void {
  const c = CALLED_IN[who];
  unit.pos = { ...(at ?? c.at) };
  unit.entered = true;
  const by = unit.master ? state.units.find((u) => u.uid === unit.master) : undefined;
  state.arrivals.push({ unit, kind: c.kind, age: 0, ticks, shown: Math.min(ticks, c.shown ?? ticks), from: c.from ?? "n", ...(by && { off: { ...(c.kind === "out_of_rift" ? by.bossMove?.spots?.[0] ?? by.pos : by.pos) } }) });
}

/** One tick for everybody still on the way in; those who have arrived join the
 *  fight, in the order they were sent. Call before stepSimulation. */
export function stepArrivals(state: SimState): void {
  if (state.arrivals.length === 0) return;
  const waiting: Arrival[] = [];
  for (const a of state.arrivals) {
    // (Whoever was called by one who has fallen since does not come.)
    if (a.unit.master && !state.units.some((u) => u.uid === a.unit.master && u.state !== "dead")) continue;
    a.age++;
    if (a.age >= a.ticks) state.units.push(a.unit);
    else waiting.push(a);
  }
  state.arrivals = waiting;
}
