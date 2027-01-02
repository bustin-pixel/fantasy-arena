// ============================================================================
// What the party boxes at a computer's left side show (WarParty): for each of the
// player's own who has come in, how much is left of it, what it is casting, how long
// each of its abilities still needs, and the pets it has out. Read off the fight, never
// written to it.
// ============================================================================

import { movesOf } from "@/data/promotions";
import { ABILITIES } from "@/data/abilities";
import { CALLED_DEMONS, getUnitDef, SUMMONED_UNIT_IDS, VISAGE_IDS } from "@/data/units";
import { shownAs } from "@/engine/StatusEffectSystem";
import type { AbilityId, Quality, StatusEffectType, Unit } from "@/types";
import { secToTicks } from "@/utils/constants";

/** An ability that takes time to come back, or comes once a fight. */
export interface PartyTimer {
  name: string;
  /** Ticks until it is ready (0 = it is). */
  left: number;
  /** How far back it is, 0..1. */
  part: number;
  /** "on": going on right now; "spent": it comes once, and has. */
  state: "ready" | "cooling" | "on" | "spent";
}
/** One it has called up, still about. */
export interface PartyPet {
  defId: string;
  /** How much is left of it, 0..1. */
  part: number;
}
export interface PartyMember {
  defId: string;
  /** Found on the way down (data/survivors): not the player's yet, and has gear of nobody's. */
  guest?: boolean;
  /** Whose face it shows: the Slime Knight's blobs while he is in pieces. */
  face: string;
  level: number;
  hp: number;
  maxHp: number;
  shield: number;
  dead: boolean;
  cast: { name: string; part: number } | null;
  ails: (StatusEffectType | "bleed")[];
  timers: PartyTimer[];
  pets: PartyPet[];
}
export interface Party {
  members: PartyMember[];
  /** Nobody's in the warband: what an Endless boon sends along each wave. */
  loose: PartyPet[];
}
/** Stands for those in the list of boxes, after the warband. */
export const LOOSE = "loose";

/** The fight as a timer sees it. */
interface Scene {
  tick: number;
  mine: readonly Unit[];
}
interface Timer {
  name: string;
  /** Ticks until it is ready. */
  left?: (u: Unit, s: Scene) => number;
  /** It comes once a fight: has it been? */
  spent?: (u: Unit) => boolean;
  on?: (u: Unit) => boolean;
}
const by = (id: AbilityId, left: Timer["left"]): Timer => ({ name: ABILITIES[id].name, left });
/** The unit's own ability, on the clock the engine keeps for everybody. */
const own = (u: Pick<Unit, "defId">): Timer => by(getUnitDef(u.defId).ability, (x) => x.abilityCooldown);

const RAISE = secToTicks(5); // kits/necromancer: on the fight's own clock, for all of them
const blink = by("blink", (u) => u.blinkCooldown);
const once = (id: AbilityId, spent: Timer["spent"]): Timer => ({ name: ABILITIES[id].name, spent });

/** A Mage's, or a Warlock's demons: only once they have fallen does the time run. */
const ghost = (id: AbilityId, q: Quality, is = (defId: string): boolean => defId === id): Timer =>
  by(id, (u, s) => (s.mine.some((x) => is(x.defId) && x.spawnedBy === u.uid && x.state !== "dead") ? 0 : u.raised?.waits[q] ?? 0));

/** The moves a unit is promoted to that take time to come back, or come once a fight. The
 *  others are always there: nothing to wait for. */
const MOVES: Partial<Record<AbilityId, Timer>> = {
  second_wind: once("second_wind", (u) => u.secondWindUsed),
  last_stand: { ...once("last_stand", (u) => u.lastStandUsed), on: (u) => !!u.raised?.rage },
  vanish: once("vanish", (u) => u.vanishUsed),
  oathkeeper: once("oathkeeper", (u) => !!u.raised?.spent.legendary),
  blink,
  renew: by("renew", (u) => u.renewCooldown),
  intercept: by("intercept", (u) => u.raised?.waits.epic ?? 0),
  mercy: by("mercy", (u) => u.raised?.waits.epic ?? 0),
  miracle: once("miracle", (u) => !!u.raised?.spent.legendary),
  falcon: by("falcon", (u) => u.raised?.waits.legendary ?? 0),
  bladestorm: { ...by("bladestorm", (u) => u.raised?.waits.epic ?? 0), on: (u) => !!u.raised?.storm },
  execute: by("execute", (u) => u.raised?.waits.epic ?? 0),
  war_cry: { ...by("war_cry", (u) => u.raised?.waits.legendary ?? 0), on: (u) => u.effects.some((e) => e.type === "war_cry") },
  ground_breaker: { ...by("ground_breaker", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.leap },
  visage_ranger: ghost("visage_ranger", "rare"),
  visage_knight: ghost("visage_knight", "epic"),
  visage_cleric: ghost("visage_cleric", "legendary"),
  decoy: by("decoy", (u) => u.raised?.waits.epic ?? 0),
  holy_ground: { ...by("holy_ground", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.patch },
  toxic_cloud: { ...by("toxic_cloud", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.patch },
  dark_pact: by("dark_pact", (u) => u.raised?.waits.epic ?? 0),
  thundercloud: { ...by("thundercloud", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.patch },
  out_of_ashes: { ...once("out_of_ashes", (u) => !!u.raised?.spent.legendary), on: (u) => u.raised?.ashes !== undefined },
  ice_shield: { ...by("ice_shield", (u) => u.raised?.waits.epic ?? 0), on: (u) => !!u.raised?.ice },
  blizzard: { ...by("blizzard", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.patch },
  time_warp: { ...by("time_warp", (u) => u.raised?.waits.legendary ?? 0), on: (u) => u.effects.some((e) => e.type === "time_warp" && e.source === u.uid) },
  death_blow: by("death_blow", (u) => u.raised?.waits.legendary ?? 0),
  prayer_shield: by("prayer_shield", (u) => u.raised?.waits.epic ?? 0),
  great_hymn: { ...by("great_hymn", (u) => u.raised?.waits.legendary ?? 0), on: (u) => !!u.raised?.hymn },
  rift_call: ghost("rift_call", "legendary", (id) => !!CALLED_DEMONS[id]),
};

/** Whoever has more, or something else, than the ability in its row of data/units. */
const TIMERS: Record<string, readonly Timer[]> = {
  trickster: [by("shadow_step", (u) => u.shadowCooldown)],
  outlaw: [{ name: "Killing Spree", left: (u) => u.ultChargeMax - u.ultCharge, on: (u) => u.spreeTicks > 0 }],
  archmage: [own({ defId: "archmage" }), blink],
  summoner: [own({ defId: "summoner" }), by("rejuvenation", (u) => u.rejuvCooldown)],
  hunter: [
    own({ defId: "hunter" }),
    { name: "Scatter Trap", left: (u) => u.trapCooldown },
    // (His clock stands still while there is a boar about.)
    { name: "Call Boar", left: (u, s) => (s.mine.some((x) => x.defId === "boar" && x.state !== "dead") ? 0 : u.boarCooldown) },
  ],
  necromancer: [
    by("curse", (u) => u.curseCooldown),
    by("fear_aura", (u) => u.abilityCooldown),
    { name: "Raise Dead", left: (_, s) => (RAISE - (s.tick % RAISE)) % RAISE },
  ],
  seraph: [
    by("divine_light", (u) => u.abilityCooldown),
    by("sanctuary", (u) => u.sanctuaryCooldown),
    { name: ABILITIES.resurrection.name, spent: (u) => u.resurrectionUsed },
  ],
};
const born = (defId: string): readonly Timer[] => TIMERS[defId] ?? (ABILITIES[getUnitDef(defId).ability].cooldown > 0 ? [own({ defId })] : []);
/** What `defId` has on a timer: nothing, for those who only have a knack. `to`: with what it
 *  has been promoted to. */
export function timersOf(defId: string, to?: Quality | null): readonly Timer[] {
  const moves = movesOf(defId, to);
  // (A Legendary Warrior's storm goes by the name he calls it.)
  const great = moves.includes("maelstrom");
  return [...born(defId), ...moves.flatMap((id) => (id === "bladestorm" && great ? { ...MOVES[id]!, name: ABILITIES.maelstrom.name } : MOVES[id] ?? []))];
}
/** Whether it ever winds up a spell: then its box has a bar for it. */
export const casts = (defId: string): boolean => (ABILITIES[getUnitDef(defId).ability].castTimeSec ?? 0) > 0;

/** Who calls up something that fights at his side, and whether it is ever more than one. */
const PETS: Record<string, "one" | "some"> = { hunter: "one", summoner: "some", warlock: "some", engineer: "some", necromancer: "some", archmage: "some", [LOOSE]: "some" };
export function petsOf(defId: string, to?: Quality | null): "one" | "some" | null {
  if (PETS[defId]) return PETS[defId];
  const moves = movesOf(defId, to);
  if (moves.includes("decoy")) return moves.includes("shadow_clones") ? "some" : "one";
  const ghosts = moves.filter((id) => VISAGE_IDS.has(id)).length;
  return ghosts > 1 ? "some" : ghosts ? "one" : null;
}

/** Two of them wind up more than one: which one it is shows by whom it is meant for. */
function spell(u: Unit): string {
  if (u.raised?.casts) return ABILITIES[u.raised.casts].name;
  if (u.defId === "necromancer") return ABILITIES[u.castTargetUid ? "curse" : "fear_aura"].name;
  if (u.defId === "seraph") return ABILITIES[u.castTargetUid ? "resurrection" : "divine_light"].name;
  return ABILITIES[getUnitDef(u.defId).ability].name;
}

/** Follows one fight. How long an ability takes to come back is what its clock was set
 *  to, so whatever shortens it (items, boons, the commander) is in it without asking. */
export class PartyWatch {
  private readonly full = new Map<string, { last: number; max: number }>();
  private readonly known = new Map<string, PartyMember>();
  /** Who everybody is, by uid: a pet outlives its owner, and his body. */
  private readonly who = new Map<string, string>();

  constructor(private readonly deck: readonly string[]) {}

  /** In the order of the warband, whoever has come in so far. */
  see(units: readonly Unit[], tick: number): Party {
    const scene: Scene = { tick, mine: units.filter((u) => u.team === "player") };
    const pets = new Map<string, PartyPet[]>([[LOOSE, []]]);
    for (const u of scene.mine) this.who.set(u.uid, u.defId);
    // (Whoever was found on the way down has a box after theirs, and its own pets in it: data/survivors, data/feuds.)
    const boxed = new Set([...this.deck, ...scene.mine.flatMap((u) => (u.survivor ? u.defId : []))]);
    for (const u of scene.mine) {
      // (The Slime Knight's blobs are himself.)
      if (u.state === "dead" || !SUMMONED_UNIT_IDS.has(u.defId) || u.defId === "slime_squire") continue;
      const maker = (u.spawnedBy && this.who.get(u.spawnedBy)) || LOOSE;
      const of = boxed.has(maker) ? maker : LOOSE;
      if (!pets.has(of)) pets.set(of, []);
      pets.get(of)!.push({ defId: u.defId === "turret" ? "sentry" : u.defId, part: Math.max(0, Math.min(1, u.hp / u.maxHp)) });
    }
    const members: PartyMember[] = [];
    for (const defId of boxed) {
      const all = scene.mine.filter((u) => u.defId === defId);
      const u = all.find((x) => x.state !== "dead") ?? all[all.length - 1];
      if (u) this.known.set(defId, this.look(u, scene));
      const m = this.known.get(defId);
      if (!m) continue;
      members.push({ ...m, ...(u ? {} : { hp: 0, shield: 0, dead: true, cast: null, ails: [] }), pets: pets.get(defId) ?? [] });
    }
    return { members, loose: pets.get(LOOSE)! };
  }

  private look(u: Unit, scene: Scene): PartyMember {
    const blobs = u.state === "dead" && u.defId === "slime_knight" ? scene.mine.filter((x) => x.defId === "slime_squire" && x.state !== "dead") : [];
    const sum = (of: (x: Unit) => number) => blobs.reduce((n, x) => n + of(x), 0);
    const pieces = blobs.length > 0;
    const dead = u.state === "dead" && !pieces;
    const down = dead || pieces;
    return {
      defId: u.defId,
      ...(u.survivor && { guest: true }),
      face: pieces ? "slime_squire" : u.defId,
      level: u.level,
      hp: pieces ? sum((x) => x.hp) : dead ? 0 : u.hp,
      maxHp: pieces ? sum((x) => x.maxHp) : u.maxHp,
      shield: down ? 0 : u.shieldHp,
      dead,
      cast: !down && u.castTicks > 0 && u.castTicksMax > 0 ? { name: spell(u), part: 1 - u.castTicks / u.castTicksMax } : null,
      ails: down ? [] : [...new Set(u.effects.map(shownAs))].filter((t) => t !== "shield"),
      timers: timersOf(u.defId, u.raised?.to).map((t) => this.time(u, t, scene)),
      pets: [],
    };
  }

  private time(u: Unit, t: Timer, scene: Scene): PartyTimer {
    if (t.spent && !t.on?.(u)) return t.spent(u) ? { name: t.name, left: 0, part: 0, state: "spent" } : { name: t.name, left: 0, part: 1, state: "ready" };
    if (t.on?.(u)) return { name: t.name, left: 0, part: 1, state: "on" };
    const left = Math.max(0, t.left!(u, scene));
    const key = `${u.uid} ${t.name}`;
    const was = this.full.get(key);
    const max = left > (was?.last ?? 0) ? left : was?.max ?? 0;
    this.full.set(key, { last: left, max });
    return left > 0 ? { name: t.name, left, part: 1 - left / max, state: "cooling" } : { name: t.name, left: 0, part: 1, state: "ready" };
  }
}
