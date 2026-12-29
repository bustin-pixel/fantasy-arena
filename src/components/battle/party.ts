// ============================================================================
// What the party boxes at a computer's left side show (WarParty): for each of the
// player's own who has come in, how much is left of it, what it is casting, how long
// each of its abilities still needs, and the pets it has out. Read off the fight, never
// written to it.
// ============================================================================

import { movesOf } from "@/data/promotions";
import { ABILITIES } from "@/data/abilities";
import { getUnitDef, SUMMONED_UNIT_IDS } from "@/data/units";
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
  /** Whose face it shows: the Slime Knight's blobs while he is in pieces. */
  face: string;
  level: number;
  hp: number;
  maxHp: number;
  shield: number;
  dead: boolean;
  cast: { name: string; part: number } | null;
  ails: StatusEffectType[];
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
const blink: Timer = { name: "Blink", left: (u) => u.blinkCooldown };

/** Whoever has more, or something else, than the ability in its row of data/units. */
const TIMERS: Record<string, readonly Timer[]> = {
  ogre: [own({ defId: "ogre" }), { name: "Second Wind", spent: (u) => u.secondWindUsed }],
  berserker: [{ name: "Last Stand", spent: (u) => u.lastStandUsed }],
  assassin: [{ name: "Vanish", spent: (u) => u.vanishUsed }],
  trickster: [by("shadow_step", (u) => u.shadowCooldown)],
  outlaw: [{ name: "Killing Spree", left: (u) => u.ultChargeMax - u.ultCharge, on: (u) => u.spreeTicks > 0 }],
  arcane_mage: [own({ defId: "arcane_mage" }), blink],
  archmage: [own({ defId: "archmage" }), blink],
  summoner: [own({ defId: "summoner" }), by("rejuvenation", (u) => u.rejuvCooldown)],
  hunter: [
    own({ defId: "hunter" }),
    { name: "Scatter Trap", left: (u) => u.trapCooldown },
    // (His clock stands still while there is a boar about.)
    { name: "Call Boar", left: (u, s) => (s.mine.some((x) => x.defId === "boar" && x.state !== "dead") ? 0 : u.boarCooldown) },
  ],
  priest: [own({ defId: "priest" }), by("renew", (u) => u.renewCooldown)],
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
 *  has been promoted to (the move of a Legendary comes once a fight). */
export const timersOf = (defId: string, to?: Quality | null): readonly Timer[] => [
  ...born(defId),
  ...movesOf(defId, to).map((id, i): Timer =>
    i ? { name: ABILITIES[id].name, spent: (u) => !!u.raised?.spent.legendary } : by(id, (u) => u.raised?.waits.epic ?? 0)
  ),
];
/** Whether it ever winds up a spell: then its box has a bar for it. */
export const casts = (defId: string): boolean => (ABILITIES[getUnitDef(defId).ability].castTimeSec ?? 0) > 0;

/** Who calls up something that fights at his side, and whether it is ever more than one. */
const PETS: Record<string, "one" | "some"> = { hunter: "one", summoner: "some", warlock: "some", engineer: "some", necromancer: "some", archmage: "some", [LOOSE]: "some" };
export const petsOf = (defId: string): "one" | "some" | null => PETS[defId] ?? null;

/** Two of them wind up more than one: which one it is shows by whom it is meant for. */
function spell(u: Unit): string {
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
    for (const u of scene.mine) {
      // (The Slime Knight's blobs are himself.)
      if (u.state === "dead" || !SUMMONED_UNIT_IDS.has(u.defId) || u.defId === "slime_squire") continue;
      const maker = (u.spawnedBy && this.who.get(u.spawnedBy)) || LOOSE;
      const of = this.deck.includes(maker) ? maker : LOOSE;
      if (!pets.has(of)) pets.set(of, []);
      pets.get(of)!.push({ defId: u.forged ? "sentry" : u.defId, part: Math.max(0, Math.min(1, u.hp / u.maxHp)) });
    }
    const members: PartyMember[] = [];
    for (const defId of new Set(this.deck)) {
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
      face: pieces ? "slime_squire" : u.defId,
      level: u.level,
      hp: pieces ? sum((x) => x.hp) : dead ? 0 : u.hp,
      maxHp: pieces ? sum((x) => x.maxHp) : u.maxHp,
      shield: down ? 0 : u.shieldHp,
      dead,
      cast: !down && u.castTicks > 0 && u.castTicksMax > 0 ? { name: spell(u), part: 1 - u.castTicks / u.castTicksMax } : null,
      ails: down ? [] : [...new Set(u.effects.map((e) => e.type))].filter((t) => t !== "shield"),
      timers: timersOf(u.defId, u.raised?.to).map((t) => this.time(u, t, scene)),
      pets: [],
    };
  }

  private time(u: Unit, t: Timer, scene: Scene): PartyTimer {
    if (t.spent) return t.spent(u) ? { name: t.name, left: 0, part: 0, state: "spent" } : { name: t.name, left: 0, part: 1, state: "ready" };
    if (t.on?.(u)) return { name: t.name, left: 0, part: 1, state: "on" };
    const left = Math.max(0, t.left!(u, scene));
    const key = `${u.uid} ${t.name}`;
    const was = this.full.get(key);
    const max = left > (was?.last ?? 0) ? left : was?.max ?? 0;
    this.full.set(key, { last: left, max });
    return left > 0 ? { name: t.name, left, part: 1 - left / max, state: "cooling" } : { name: t.name, left: 0, part: 1, state: "ready" };
  }
}
