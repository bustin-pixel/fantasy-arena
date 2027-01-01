// ============================================================================
// ENDLESS MODE — warband boons
// The party-wide upgrades offered after each endless wave. Pure data + a pure,
// seeded offer roller (no engine / React / DOM). The EndlessController applies a
// chosen boon's `effects`; the overlay renders its name/description/rarity.
//
// A boon's `effects` compose from a small closed set the controller knows how to
// apply. Most fold into SimState.teamMods (read at the combat funnels, so they
// survive kits that recompute unit stats every tick and cover summons for free).
//
// THE LIST WAS MADE ANEW ON 2027-01-01 (the user: "one mode that can be won with good boon
// picks, also balance or delete make new boons for balance"). What it stands on (NOTES 4r):
//
//   • Every card does something for THIS warband, every time. What nobody in it could use is
//     not offered (`offerIf`), and what only works together with another boon comes once that
//     one is owned (`needs`).
//   • Nothing is a flat number. Shields, mending and poison are parts of the warband's own health
//     and blows, so they are worth the same at wave 5 and at wave 95, and the horde's curve is
//     in none of them.
//   • A rank is worth about what its colour promises, measured (src/__verify__/mine/endless-boons).
//   • There are many more ranks than picks to buy them with, a boon pays most when it is completed,
//     and one of the three cards always goes on with a boon that has been begun. So whoever makes a
//     few boons whole goes much deeper than whoever takes a bit of everything, to the last wave.
//     (Looked up in others of the kind on the user's word: Vampire Survivors and Survivor.io have
//     few slots, and the great step comes when a skill is full; Hades has its pairs.)
//
// EVERY BOON COMPLETES. A boon is bought in `maxStacks` RANKS, each buying an
// ascending share of the headline written on its card, and the copy that reaches
// 100% is the last one ever offered. Legendary and mythic go further: one boon of
// each tier per run, full stop. Whatever grows by itself (Ascendant, Momentum, Bounty Hunter)
// has a ceiling. All of it exists to make total player power BOUNDED, which is the only reason
// the wave curve in `endless.ts` can be gentle and still guarantee every run ends. Read the
// curve preamble there before loosening anything here.
// ============================================================================

import { RNG } from "@/utils/rng";
import type { StatusEffectType } from "@/types";
import { BOUNTY_TOTAL_CAP_FRAC, ENDLESS_MOMENTUM_MAX, ENDLESS_MOMENTUM_PER_WAVE } from "./endless";

export type BoonRarity =
  | "common"
  | "rare"
  | "epic"
  | "legendary"
  | "mythic";

/** Wave from which legendary boons — the deep-run payoffs — start appearing at all.
 *  Individual boons gate themselves further with `minWave`.
 *
 *  Legendary and mythic are EXCLUSIVE SLOTS: a run may own one boon of each tier
 *  and no more, ever. Once one is taken its whole tier stops being offered — the
 *  weight is zeroed and redistributed, not merely filtered, or the offer roller's
 *  empty-candidates fallback would quietly hand the freed weight to a uniform
 *  draw over everything else (which could even deal out a mythic on a legendary
 *  roll). See boonSlotsUsed / boonRarityWeights. */
export const ENDLESS_LEGENDARY_WAVE = 20;

/** Wave from which MYTHIC boons can appear: the rarest tier in the game. Deliberately late and
 *  deliberately thin in the offer table: a run that draws one should feel like it was chosen. */
export const ENDLESS_MYTHIC_WAVE = 35;

/** Enemies below this HP fraction take the Executioner bonus. */
export const EXECUTE_BELOW = 0.5;
/** Last Stand: below this share of their health. */
export const LAST_STAND_BELOW = 0.5;
/** Sweeping Blows: every so many attacks. */
export const SWEEP_EVERY = 2;

/** SimState.teamMods fields a boon can move. `value` is always the buff MAGNITUDE
 *  (a positive fraction); FOLDS says which way it goes. A NEGATIVE value flips the
 *  direction — Reckless raises damage-taken with a negative reduction. */
export type TeamModField =
  | "dmgMult"
  | "atkDelayMult"
  | "damageTakenMult"
  | "abilityCooldownMult"
  | "magicDmgMult"
  | "hitHeal"
  | "shotHeal"
  | "shotDmg"
  | "execute"
  | "summonStatPct"
  | "bossDmg"
  | "bossGuard"
  | "festering"
  | "shieldFury"
  | "lastStand"
  | "sweep";

/** How the ranks of a field come together: times 1 + v, divided by 1 + v, times 1 - v, or added. */
export const FOLDS: Record<TeamModField, "up" | "sooner" | "down" | "sum"> = {
  dmgMult: "up", magicDmgMult: "up", atkDelayMult: "sooner", damageTakenMult: "down", abilityCooldownMult: "down",
  hitHeal: "sum", shotHeal: "sum", shotDmg: "sum", execute: "sum", summonStatPct: "sum", bossDmg: "sum", bossGuard: "sum", festering: "sum", shieldFury: "sum", lastStand: "sum", sweep: "sum",
};

export type BoonEffect =
  | { type: "teamMod"; field: TeamModField; value: number }
  | { type: "maxHp"; pct: number }
  /** Mending Aura: this much of each one's max HP, every second. */
  | { type: "regen"; pctPerSec: number }
  /** Bulwark: a shield of this much of each one's max HP at every wave's start. */
  | { type: "waveShield"; pct: number }
  | { type: "revive"; hpPct: number }
  /** Thornmail: reflect `frac` of incoming damage back at the attacker. */
  | { type: "thorns"; frac: number }
  /** Bloodfeast: each kill heals the whole warband by this much of their max HP. */
  | { type: "killHeal"; pct: number }
  /** Bounty Hunter: each kill grants the killer this FRACTION of its own max HP,
   *  permanently, capped per wave (BOUNTY_WAVE_CAP_FRAC) and per run. */
  | { type: "bounty"; pctOfMax: number }
  /** Last Breath: once per wave, a fatal blow leaves the unit at this much of its max HP. */
  | { type: "lastBreath"; hpPct: number }
  /** Overkill: every Nth attack deals double. */
  | { type: "crit"; everyNth: number }
  /** Berserker's Rhythm: attack speed ramps over a wave, resets each wave. */
  | { type: "rhythm" }
  /** Momentum: more damage for the run each wave cleared with no death, up to a ceiling. */
  | { type: "momentum" }
  /** Steady Hands: when the player taps somebody out of danger, everybody gets a shield of this much of max HP. */
  | { type: "tapShield"; pct: number }
  /** Thunderclap / Venom Coating: every Nth attack plants a status rider. `ofBlow`: what it does a
   *  second, as a part of the blow. `elseAgain`: whoever it cannot hold is struck again instead. */
  | {
      type: "onHitRider";
      effectType: StatusEffectType;
      everyNth: number;
      durationSec: number;
      ofBlow?: number;
      elseAgain?: true;
    }
  /** Kennel Master / War Machine: companions at the start of each wave. */
  | { type: "waveSummon"; defId: string; count: number }
  // --- legendary / deep tier ---
  /** Ascendant: an immediate bump, plus MORE of it every wave cleared after. The
   *  only boon whose RATE improves rather than its level.
   *
   *  `capPct` is the TOTAL the per-wave part may ever accrue, and it is not
   *  optional: an uncapped compounding rate is unbounded player growth, which no
   *  enemy curve gentle enough to keep numbers readable can ever out-run. */
  | { type: "ascendant"; basePct: number; perWavePct: number; capPct: number }
  /** Warlord's Horn: the commander's battle spell recharges every wave. */
  | { type: "spellRecharge" }
  /** Phoenix Pact / Undying Legion: the fallen rise again in the middle of the wave, as long as
   *  somebody still stands. So many of each wave, or without `times` everybody, every time. */
  | { type: "phoenix"; hpPct: number; times?: number }
  /** Siege Train: outgoing damage climbs the longer the current wave lasts, up to `cap`. */
  | { type: "siege"; pctPer10Sec: number; cap: number }
  /** Soul Harvest: each kill adds outgoing damage for the rest of the wave. */
  | { type: "killStack"; dmgPct: number }
  // --- mythic ---
  /** Worldbreaker: every hit also tears out a fraction of the target's MAX HP, up to
   *  MAX_HP_REND_CAP_MULT times the hit itself. */
  | { type: "maxHpRend"; frac: number };

/** What the warband can make use of: cards for somebody who is not there are not dealt. */
export interface BandTraits {
  /** The commander has a battle spell. */
  spell?: boolean;
  magic?: boolean;
  melee?: boolean;
  ranged?: boolean;
  /** Somebody in it calls helpers. */
  helpers?: boolean;
}

export interface BoonDef {
  id: string;
  name: string;
  rarity: BoonRarity;
  /** Card text for a COMPLETED boon — every number here is the headline total,
   *  what you own once all `maxStacks` ranks are bought. The Book of Boons quotes
   *  this; an offer card quotes `describe` with the rank's own share instead. */
  description: string;
  /** Card text for a share of the headline. `step` is the slice this card is talking
   *  about — the rank's own increment on an offer card. Present on every boon with ranks. */
  describe?: (step: BoonStackStep) => string;
  effects: BoonEffect[];
  /** Offer gate. "allyDead" boons are only offered when a warband unit is down
   *  (and never appear otherwise); the others only to a band that can use them. */
  offerIf?: "allyDead" | keyof BandTraits;
  /** Works only together with this other boon, and is offered once that is owned. */
  needs?: string;
  /** How many copies of this boon a run may own — its RANKS. Each rank buys a
   *  share of the headline (see STACK_SCHEDULES); the last one completes it at
   *  exactly 100% and the boon leaves the offer pool for good. Defaults to 1.
   *
   *  This cap is not a balance tweak, it is the load-bearing half of a proof: the
   *  wave curve only guarantees that runs END because total player power is
   *  BOUNDED. Raising a cap is fine, an uncapped growth channel re-opens the
   *  immortal-run hole — see NOTES 4l. */
  maxStacks?: number;
  /** Earliest wave this boon may be offered. */
  minWave?: number;
}

/** What share of a boon's headline each rank has bought, cumulatively. The last
 *  entry is always exactly 1 — a completed boon is its headline, never more.
 *
 *  Increments ASCEND: the first copy is a down-payment and the one that completes it pays
 *  the most. Repeat-picking is meant to read as committing to a build, and it makes a
 *  finished boon feel finished. */
const STACK_SCHEDULES: Record<number, readonly number[]> = {
  1: [1],
  2: [0.35, 1],
  3: [0.2, 0.5, 1],
};

/** Copies of this boon a run may own. */
export const boonMaxStacks = (boon: BoonDef): number => boon.maxStacks ?? 1;

/** How many copies of `id` sit in a run's pick log. */
export function boonCopiesOwned(owned: Iterable<string>, id: string): number {
  let n = 0;
  for (const picked of owned) if (picked === id) n++;
  return n;
}

/** One rank's slice of a boon's headline: the share it adds (`frac`), and the
 *  cumulative shares either side of it — which integer-valued effects need, since
 *  they must be rounded from the running total or N ranks won't sum to N. */
export interface BoonStackStep {
  frac: number;
  cumBefore: number;
  cumAfter: number;
}

/** The whole headline in one slice — a completed boon, as the Book quotes it. */
export const FULL_STACK_STEP: BoonStackStep = {
  frac: 1,
  cumBefore: 0,
  cumAfter: 1,
};

/** An integer effect's contribution for one rank. Rounded off the CUMULATIVE
 *  total on both sides, so the ranks always sum to exactly `total` — rounding each
 *  increment on its own is how you end up with three wolves from a two-wolf boon. */
export const boonIntStep = (total: number, step: BoonStackStep): number =>
  Math.round(total * step.cumAfter) - Math.round(total * step.cumBefore);

/** One rank's share of the headline. `copyIndex` is 0-based: the copy about to be
 *  bought, given `copyIndex` are already owned.
 *
 *  Out-of-range copies pay the FULL headline. That case is reachable by exactly
 *  one boon — Second Chance, which the caller force-offers whenever an ally is
 *  down and which is deliberately repeatable: every revive is a whole revive. No
 *  pool boon can get here, because the offer filter drops it at `maxStacks`. */
export function boonStackStep(boon: BoonDef, copyIndex: number): BoonStackStep {
  const schedule = STACK_SCHEDULES[boonMaxStacks(boon)] ?? STACK_SCHEDULES[1];
  if (copyIndex < 0 || copyIndex >= schedule.length) return FULL_STACK_STEP;
  const cumBefore = copyIndex === 0 ? 0 : schedule[copyIndex - 1];
  const cumAfter = schedule[copyIndex];
  return { frac: cumAfter - cumBefore, cumBefore, cumAfter };
}

/** Cumulative share owned after `copies` picks (1 once complete). */
export function boonStackFraction(boon: BoonDef, copies: number): number {
  const schedule = STACK_SCHEDULES[boonMaxStacks(boon)] ?? STACK_SCHEDULES[1];
  if (copies <= 0) return 0;
  return schedule[Math.min(copies, schedule.length) - 1];
}

/** Percent that keeps one decimal only when rounding would lie about it — rank
 *  increments land on numbers like 6.5% far more often than round ones. */
export const pct = (x: number): string => {
  const v = x * 100;
  return Math.abs(v - Math.round(v)) < 0.05 || v >= 20
    ? `${Math.round(v)}%`
    : `${v.toFixed(1)}%`;
};

/** A card with its numbers: for the whole boon, and for one rank's share of each. */
const says = (totals: readonly number[], say: (...n: string[]) => string): Pick<BoonDef, "description" | "describe"> => ({
  description: say(...totals.map(pct)),
  describe: (s) => say(...totals.map((n) => pct(n * s.frac))),
});
/** …and one that counts heads. */
const counts = (total: number, say: (n: number) => string): Pick<BoonDef, "description" | "describe"> => ({
  description: say(total),
  describe: (s) => say(boonIntStep(total, s)),
});

/** HEADLINE VALUES — a completed boon, all ranks bought. THE tuning surface: retuned as a SET,
 *  for together they have to add up to a warband the wave curve can still eventually out-grow.
 *  After any change: endless-boons for what each is worth, endless-power for the sum (NOTES 4r). */
const H = {
  hardy: 0.55,
  sharpened: 0.42,
  quickened: 0.45,
  stoneskin: 0.28,
  mendingAura: 0.025,
  secondNature: 0.5,
  bulwark: 1.3,
  vampirism: 0.05,
  warBanner: 0.75,
  juggernaut: 0.85,
  marksmans: 1,
  venom: 1,
  bloodfeast: 0.025,
  thornmail: 0.35,
  recklessDmg: 1.5,
  recklessTax: 0.35,
  kennel: 3,
  trophy: 1,
  unbowed: 0.35,
  arcane: 2,
  packLeader: 1.2,
  steadyHands: 1,
  titansHp: 0.9,
  titansDmg: 0.25,
  bloodlustSpeed: 0.6,
  bloodlustLifesteal: 0.02,
  aegis: 0.5,
  overwhelm: 1.1,
  executionerAll: 0.5,
  executioner: 1.5,
  bounty: 0.004,
  lastBreath: 0.6,
  warMachine: 3,
  soulHarvest: 0.05,
  sweeping: 1.6,
  festering: 1.2,
  shieldWall: 1.1,
  lastStand: 0.6,
} as const;

const mod = (field: TeamModField, value: number): BoonEffect => ({ type: "teamMod", field, value });

const LIST: readonly BoonDef[] = [
  // -- Common: one small stat bump each. -----------------------------------
  { id: "hardy", name: "Hardy", rarity: "common", maxStacks: 3, ...says([H.hardy], (n) => `+${n} max HP to the whole warband (and heal the gain).`), effects: [{ type: "maxHp", pct: H.hardy }] },
  { id: "sharpened", name: "Sharpened Steel", rarity: "common", maxStacks: 3, ...says([H.sharpened], (n) => `+${n} attack damage to the whole warband.`), effects: [mod("dmgMult", H.sharpened)] },
  { id: "quickened", name: "Quickened", rarity: "common", maxStacks: 3, ...says([H.quickened], (n) => `+${n} attack speed to the whole warband.`), effects: [mod("atkDelayMult", H.quickened)] },
  { id: "stoneskin", name: "Stoneskin", rarity: "common", maxStacks: 3, ...says([H.stoneskin], (n) => `The warband takes ${n} less damage.`), effects: [mod("damageTakenMult", H.stoneskin)] },
  { id: "mending_aura", name: "Mending Aura", rarity: "common", maxStacks: 3, ...says([H.mendingAura], (n) => `The warband regains ${n} of its max HP a second in combat.`), effects: [{ type: "regen", pctPerSec: H.mendingAura }] },
  { id: "second_nature", name: "Second Nature", rarity: "common", maxStacks: 3, ...says([H.secondNature], (n) => `Abilities are ready again ${n} sooner.`), effects: [mod("abilityCooldownMult", H.secondNature)] },

  // -- Rare: one real mechanic, or a big stat. ------------------------------
  { id: "war_banner", name: "War Banner", rarity: "rare", maxStacks: 3, ...says([H.warBanner], (n) => `+${n} attack damage to the whole warband.`), effects: [mod("dmgMult", H.warBanner)] },
  { id: "juggernaut", name: "Juggernaut", rarity: "rare", maxStacks: 3, ...says([H.juggernaut], (n) => `+${n} max HP to the whole warband (and heal the gain).`), effects: [{ type: "maxHp", pct: H.juggernaut }] },
  { id: "bulwark", name: "Bulwark", rarity: "rare", maxStacks: 3, ...says([H.bulwark], (n) => `Everybody starts each wave with a shield worth ${n} of their max HP.`), effects: [{ type: "waveShield", pct: H.bulwark }] },
  { id: "vampirism", name: "Vampirism", rarity: "rare", maxStacks: 3, offerIf: "melee", ...says([H.vampirism], (n) => `Every attack of a melee unit heals it for ${n} of its max HP.`), effects: [mod("hitHeal", H.vampirism)] },
  { id: "marksmans_focus", name: "Marksman's Focus", rarity: "rare", maxStacks: 3, offerIf: "ranged", ...says([H.marksmans], (n) => `Ranged units do ${n} more damage.`), effects: [mod("shotDmg", H.marksmans)] },
  { id: "second_chance", name: "Second Chance", rarity: "rare", offerIf: "allyDead", description: "Revive a fallen ally at 50% HP.", effects: [{ type: "revive", hpPct: 0.5 }] },
  { id: "venom_coating", name: "Venom Coating", rarity: "rare", maxStacks: 3, ...says([H.venom], (n) => `Attacks poison: ${n} of the blow every second, for 4 seconds.`), effects: [{ type: "onHitRider", effectType: "poison", everyNth: 1, durationSec: 4, ofBlow: H.venom }] },
  { id: "bloodfeast", name: "Bloodfeast", rarity: "rare", maxStacks: 3, ...says([H.bloodfeast], (n) => `Each kill heals the whole warband for ${n} of their max HP.`), effects: [{ type: "killHeal", pct: H.bloodfeast }] },
  { id: "thornmail", name: "Thornmail", rarity: "rare", maxStacks: 3, ...says([H.thornmail], (n) => `Reflect ${n} of the damage your warband takes back at attackers.`), effects: [{ type: "thorns", frac: H.thornmail }] },
  { id: "reckless", name: "Reckless", rarity: "rare", maxStacks: 3, ...says([H.recklessDmg, H.recklessTax], (a, b) => `+${a} damage, but your warband takes ${b} more damage.`), effects: [mod("dmgMult", H.recklessDmg), mod("damageTakenMult", -H.recklessTax)] },
  { id: "overkill", name: "Overkill", rarity: "rare", description: "Every 3rd attack strikes for double damage.", effects: [{ type: "crit", everyNth: 3 }] },
  { id: "kennel_master", name: "Kennel Master", rarity: "rare", maxStacks: 3, ...counts(H.kennel, (n) => `Start each wave with ${n === 1 ? "a spirit wolf" : `${n} spirit wolves`} at your side.`), effects: [{ type: "waveSummon", defId: "wolf", count: H.kennel }] },
  { id: "trophy_hunter", name: "Trophy Hunter", rarity: "rare", maxStacks: 3, ...says([H.trophy, H.unbowed], (a, b) => `+${a} damage to bosses and rares, and they do ${b} less to your warband.`), effects: [mod("bossDmg", H.trophy), mod("bossGuard", H.unbowed)] },
  { id: "steady_hands", name: "Steady Hands", rarity: "rare", maxStacks: 3, ...says([H.steadyHands], (n) => `When you tap somebody out of danger, the whole warband gets a shield worth ${n} of their max HP.`), effects: [{ type: "tapShield", pct: H.steadyHands }] },
  { id: "arcane_flood", name: "Arcane Flood", rarity: "rare", maxStacks: 3, offerIf: "magic", ...says([H.arcane], (n) => `+${n} magic damage.`), effects: [mod("magicDmgMult", H.arcane)] },
  { id: "pack_leader", name: "Pack Leader", rarity: "rare", maxStacks: 3, offerIf: "helpers", ...says([H.packLeader], (n) => `Everybody your warband calls to its side is ${n} stronger.`), effects: [mod("summonStatPct", H.packLeader)] },

  // -- Epic: what a build is made of. ---------------------------------------
  { id: "titans_blood", name: "Titan's Blood", rarity: "epic", maxStacks: 3, ...says([H.titansHp, H.titansDmg], (a, b) => `+${a} max HP and +${b} damage to the whole warband.`), effects: [{ type: "maxHp", pct: H.titansHp }, mod("dmgMult", H.titansDmg)] },
  { id: "bloodlust", name: "Bloodlust", rarity: "epic", maxStacks: 3, ...says([H.bloodlustSpeed, H.bloodlustLifesteal], (a, b) => `+${a} attack speed, and every attack heals ${b} of max HP.`), effects: [mod("atkDelayMult", H.bloodlustSpeed), mod("hitHeal", H.bloodlustLifesteal), mod("shotHeal", H.bloodlustLifesteal)] },
  { id: "aegis", name: "Aegis", rarity: "epic", maxStacks: 3, ...says([H.aegis], (n) => `The warband takes ${n} less damage.`), effects: [mod("damageTakenMult", H.aegis)] },
  { id: "overwhelm", name: "Overwhelm", rarity: "epic", maxStacks: 3, ...says([H.overwhelm], (n) => `+${n} attack damage to the whole warband.`), effects: [mod("dmgMult", H.overwhelm)] },
  { id: "sweeping_blows", name: "Sweeping Blows", rarity: "epic", maxStacks: 3, ...says([H.sweeping], (n) => `Every 2nd attack also strikes everybody close to the target for ${n} of the blow.`), effects: [mod("sweep", H.sweeping)] },
  { id: "thunderclap", name: "Thunderclap", rarity: "epic", description: "+30% damage, and every 2nd attack stuns. Whoever cannot be stunned is struck a second time.", effects: [mod("dmgMult", 0.3), { type: "onHitRider", effectType: "stun", everyNth: 2, durationSec: 1.5, elseAgain: true }] },
  { id: "executioner", name: "Executioner", rarity: "epic", maxStacks: 3, ...says([H.executionerAll, H.executioner], (a, b) => `+${a} damage, and another +${b} to enemies below ${pct(EXECUTE_BELOW)} HP.`), effects: [mod("dmgMult", H.executionerAll), mod("execute", H.executioner)] },
  { id: "last_stand", name: "Last Stand", rarity: "epic", maxStacks: 3, ...says([H.lastStand], (n) => `Below ${pct(LAST_STAND_BELOW)} HP your units take ${n} less damage.`), effects: [mod("lastStand", H.lastStand)] },
  { id: "bounty_hunter", name: "Bounty Hunter", rarity: "epic", maxStacks: 2, ...says([H.bounty], (n) => `Each kill grows the slayer's max HP by ${n} for the rest of the run, up to double.`), effects: [{ type: "bounty", pctOfMax: H.bounty }] },
  { id: "last_breath", name: "Last Breath", rarity: "epic", description: `Once per wave, a fatal blow leaves a unit at ${pct(H.lastBreath)} HP instead.`, effects: [{ type: "lastBreath", hpPct: H.lastBreath }] },
  { id: "berserkers_rhythm", name: "Berserker's Rhythm", rarity: "epic", description: "Attack speed climbs the longer a wave lasts, resetting each wave.", effects: [{ type: "rhythm" }] },
  { id: "momentum", name: "Momentum", rarity: "epic", description: `+${pct(ENDLESS_MOMENTUM_PER_WAVE)} damage for the rest of the run each wave cleared with no death, up to +${pct(ENDLESS_MOMENTUM_MAX)}.`, effects: [{ type: "momentum" }] },
  { id: "war_machine", name: "War Machine", rarity: "epic", maxStacks: 3, ...counts(H.warMachine, (n) => `${n === 1 ? "A turret drops" : `${n} turrets drop`} in beside your units and ${n === 1 ? "rolls" : "roll"} along with them. Lost ones are replaced each wave.`), effects: [{ type: "waveSummon", defId: "turret", count: H.warMachine }] },
  { id: "soul_harvest", name: "Soul Harvest", rarity: "epic", minWave: 15, maxStacks: 3, ...says([H.soulHarvest], (n) => `Each kill grants +${n} warband damage for the rest of the wave.`), effects: [{ type: "killStack", dmgPct: H.soulHarvest }] },
  { id: "festering_wounds", name: "Festering Wounds", rarity: "epic", maxStacks: 3, needs: "venom_coating", ...says([H.festering], (n) => `Poisoned enemies take ${n} more damage.`), effects: [mod("festering", H.festering)] },
  { id: "shield_wall", name: "Shield Wall", rarity: "epic", maxStacks: 3, needs: "bulwark", ...says([H.shieldWall], (n) => `Whoever has a shield strikes ${n} harder.`), effects: [mod("shieldFury", H.shieldWall)] },

  // -- Legendary: one per run. ----------------------------------------------
  { id: "warlords_horn", name: "Warlord's Horn", rarity: "legendary", minWave: 20, offerIf: "spell", description: "Your commander's battle spell recharges at the start of every wave.", effects: [{ type: "spellRecharge" }] },
  { id: "ascendant", name: "Ascendant", rarity: "legendary", minWave: 20, description: "+20% max HP and damage now — and +2.5% more of each per wave cleared, up to +40%.", effects: [{ type: "ascendant", basePct: 0.2, perWavePct: 0.025, capPct: 0.4 }] },
  { id: "phoenix_pact", name: "Phoenix Pact", rarity: "legendary", minWave: 20, description: "The first three to fall in each wave rise again after 3 seconds with full HP.", effects: [{ type: "phoenix", hpPct: 1, times: 3 }] },
  { id: "siege_train", name: "Siege Train", rarity: "legendary", minWave: 20, description: "+80% damage for every 10 seconds the current wave has lasted, up to +400%. Resets each wave.", effects: [{ type: "siege", pctPer10Sec: 0.8, cap: 4 }] },

  // -- Mythic: one per run. -------------------------------------------------
  { id: "apotheosis", name: "Apotheosis", rarity: "mythic", minWave: ENDLESS_MYTHIC_WAVE, description: "+25% max HP and damage now — and +4% more of each per wave cleared, up to +80%.", effects: [{ type: "ascendant", basePct: 0.25, perWavePct: 0.04, capPct: 0.8 }] },
  { id: "undying_legion", name: "Undying Legion", rarity: "mythic", minWave: 40, description: "Whoever falls rises again after 3 seconds with 50% HP, as long as one of you still stands.", effects: [{ type: "phoenix", hpPct: 0.5 }] },
  { id: "worldbreaker", name: "Worldbreaker", rarity: "mythic", minWave: 40, description: "Every hit also tears out 30% of the target's max HP, up to five times the blow. Every attack heals 5% of max HP.", effects: [{ type: "maxHpRend", frac: 0.3 }, mod("hitHeal", 0.05), mod("shotHeal", 0.05)] },
];
export const BOONS: Record<string, BoonDef> = Object.fromEntries(LIST.map((b) => [b.id, b]));

/** Stable order — the offer roller iterates this deterministically. */
export const ALL_BOON_IDS: string[] = LIST.map((b) => b.id);

/** A boon's card text for the slice of its headline being talked about: passing the rank's own
 *  `step` stops an offer card quoting the completed boon when this pick only buys a part of it.
 *  Defaults to the whole headline, which is what the Book of Boons wants. */
export function boonDescription(id: string, step: BoonStackStep = FULL_STACK_STEP): string {
  const b = BOONS[id];
  if (!b) return "";
  return b.describe ? b.describe(step) : b.description;
}

/** Roman rank numeral for the boon chips and offer cards. */
export function boonRankLabel(rank: number): string {
  return ["I", "II", "III", "IV", "V"][rank - 1] ?? String(rank);
}

// -- Player-facing stack summary ----------------------------------------------
// What the picks of one boon add up to, for the in-run "your boons" info panel. Mirrors the
// controller's fold rules (EndlessController.applyBoon) rather than an idealised formula.

const FIELD_LINE: Record<TeamModField, (n: string) => string> = {
  dmgMult: (n) => `+${n} attack damage`,
  atkDelayMult: (n) => `+${n} attack speed`,
  damageTakenMult: (n) => `\u2212${n} damage taken`,
  abilityCooldownMult: (n) => `abilities ready ${n} sooner`,
  magicDmgMult: (n) => `+${n} magic damage`,
  hitHeal: (n) => `melee units heal ${n} of max HP an attack`,
  shotHeal: (n) => `ranged units heal ${n} of max HP an attack`,
  shotDmg: (n) => `+${n} damage of ranged units`,
  execute: (n) => `+${n} damage to enemies below ${pct(EXECUTE_BELOW)} HP`,
  summonStatPct: (n) => `helpers ${n} stronger`,
  bossDmg: (n) => `+${n} damage to bosses and rares`,
  bossGuard: (n) => `\u2212${n} damage from bosses and rares`,
  festering: (n) => `+${n} damage to poisoned enemies`,
  shieldFury: (n) => `+${n} damage while shielded`,
  lastStand: (n) => `\u2212${n} damage taken below ${pct(LAST_STAND_BELOW)} HP`,
  sweep: (n) => `every ${nth(SWEEP_EVERY)} attack sweeps for ${n} of the blow`,
};

/** What `count` ranks of an effect actually fold to. Deliberately not (1+v)^n: the
 *  controller folds each rank's own share separately. */
function folded(value: number, boon: BoonDef, count: number, how: "up" | "down"): number {
  let mult = 1;
  for (let i = 0; i < count; i++) mult *= 1 + (how === "up" ? 1 : -1) * value * boonStackStep(boon, i).frac;
  return Math.abs(mult - 1);
}

export function boonStackSummary(id: string, count: number): string[] {
  const boon = BOONS[id];
  if (!boon) return [];
  const maxStacks = boonMaxStacks(boon);
  const lines: string[] = [];
  if (boon.offerIf === "allyDead") {
    lines.push(count === 1 ? "Taken once." : `Taken ${count} times.`);
  } else if (maxStacks === 1) {
    lines.push("One per run.");
  } else if (count >= maxStacks) {
    lines.push(`Complete — rank ${boonRankLabel(maxStacks)} of ${boonRankLabel(maxStacks)}.`);
  } else {
    lines.push(
      `Rank ${boonRankLabel(count)} of ${boonRankLabel(maxStacks)} — ${
        maxStacks - count === 1 ? "one more copy completes it" : `${maxStacks - count} more copies complete it`
      }.`
    );
  }
  const frac = boonStackFraction(boon, count);
  for (const eff of boon.effects) {
    switch (eff.type) {
      case "teamMod": {
        const how = FOLDS[eff.field];
        if (eff.value < 0) lines.push(`+${pct(folded(-eff.value, boon, count, "up"))} damage taken`);
        else lines.push(FIELD_LINE[eff.field](pct(how === "sum" ? eff.value * frac : folded(eff.value, boon, count, how === "down" ? "down" : "up"))));
        break;
      }
      case "maxHp":
        lines.push(`+${pct(folded(eff.pct, boon, count, "up"))} max HP`);
        break;
      case "regen":
        lines.push(`${pct(eff.pctPerSec * frac)} of max HP a second in combat`);
        break;
      case "waveShield":
        lines.push(`a shield of ${pct(eff.pct * frac)} of max HP at each wave start`);
        break;
      case "revive":
        lines.push(`revived ${count === 1 ? "an ally" : `${count} allies`} at ${pct(eff.hpPct)} HP`);
        break;
      case "thorns":
        lines.push(`reflect ${pct(eff.frac * frac)} of damage taken`);
        break;
      case "killHeal":
        lines.push(`${pct(eff.pct * frac)} of max HP to the warband per kill`);
        break;
      case "bounty":
        lines.push(
          `+${(eff.pctOfMax * frac * 100).toFixed(2)}% permanent max HP to the slayer per kill`,
          `capped at +${pct(BOUNTY_TOTAL_CAP_FRAC)} max HP over the whole run`
        );
        break;
      case "tapShield":
        lines.push(`a shield of ${pct(eff.pct * frac)} of max HP for everybody when you save somebody`);
        break;
      case "onHitRider":
        lines.push(
          eff.ofBlow !== undefined
            ? `${eff.everyNth === 1 ? "every" : `every ${nth(eff.everyNth)}`} attack: ${eff.effectType} for ${pct(eff.ofBlow * frac)} of the blow a second (${eff.durationSec}s)`
            : `every ${nth(eff.everyNth)} attack: ${eff.effectType} (${eff.durationSec}s)`
        );
        break;
      case "waveSummon": {
        const n = Math.round(eff.count * frac);
        lines.push(`${n} compan${n === 1 ? "ion" : "ions"} at each wave start`);
        break;
      }
      case "ascendant":
        lines.push(
          `+${pct(folded(eff.basePct, boon, count, "up"))} max HP and damage banked`,
          `+${pct(eff.perWavePct * frac)} more of each per wave cleared`,
          `growth stops at +${pct(eff.capPct * frac)}`
        );
        break;
      case "killStack":
        lines.push(`+${pct(eff.dmgPct * frac)} damage per kill, resets each wave`);
        break;
      // The card says it all.
      case "maxHpRend":
      case "crit":
      case "lastBreath":
      case "rhythm":
      case "momentum":
      case "spellRecharge":
      case "phoenix":
      case "siege":
        break;
    }
  }
  return lines;
}

function nth(n: number): string {
  if (n === 1) return "1st";
  if (n === 2) return "2nd";
  if (n === 3) return "3rd";
  return `${n}th`;
}

/** Rarity odds by wave — deeper runs weight harder toward rare/epic/legendary.
 *
 *  These used to FREEZE at wave 11: a wave-40 offer had exactly the same odds as
 *  a wave-11 one, so 45% of deep picks were still +10% commons while the horde's
 *  growth rate was accelerating. The player's rate of gain stopped improving at
 *  precisely the wave the enemy's started to. They now keep climbing, which is
 *  half of what gives a strong run its tail.
 *
 *  Anchored so wave 11 is unchanged (45/38/17) and nothing regresses below it. */
export function boonRarityWeights(
  wave: number,
  closed?: TierSlots
): Record<BoonRarity, number> {
  const w = baseRarityWeights(wave);
  if (!closed || (!closed.legendary && !closed.mythic)) return w;
  // A spent slot's weight must be REDISTRIBUTED, not just skipped. Merely
  // filtering the pool would leave the weight in the table, where every roll that
  // landed on the dead tier fell through to rollBoonOffers' empty-candidates
  // fallback — a flat draw over the whole pool that ignores the rarity curve
  // entirely and can even deal a mythic on a legendary roll.
  if (closed.legendary) w.legendary = 0;
  if (closed.mythic) w.mythic = 0;
  const subtotal = w.common + w.rare + w.epic + w.legendary + w.mythic;
  // common/rare/epic are never all zero at any wave, so this can't divide by 0.
  const k = 100 / subtotal;
  return {
    common: w.common * k,
    rare: w.rare * k,
    epic: w.epic * k,
    legendary: w.legendary * k,
    mythic: w.mythic * k,
  };
}

function baseRarityWeights(wave: number): Record<BoonRarity, number> {
  if (wave < 6) {
    return { common: 75, rare: 22, epic: 3, legendary: 0, mythic: 0 };
  }
  if (wave < 11) {
    return { common: 60, rare: 30, epic: 10, legendary: 0, mythic: 0 };
  }
  // Anchored at wave 11 (over = 0 there), so the old freeze point keeps exactly
  // its old odds and nothing below it regresses.
  const over = wave - 11;
  const legendary = Math.min(22, Math.max(0, (wave - ENDLESS_LEGENDARY_WAVE) * 0.8));
  // Mythic starts later and climbs slower than anything else, and caps low — it
  // is meant to be the tier you remember drawing, not one you plan around.
  const mythic = Math.min(12, Math.max(0, (wave - ENDLESS_MYTHIC_WAVE) * 0.55));
  const epic = Math.min(42, 17 + over * 0.75);
  // Rare's cap is aligned with epic's (both land at wave ~44). Letting rare keep
  // climbing after epic had capped stole share back from the deep tiers and made
  // the deep share dip slightly — the one thing this curve must not do.
  const rare = Math.min(43, 38 + over * 0.15);
  const nonCommon = mythic + legendary + epic + rare;
  // Commons never vanish entirely — a floor of COMMON_FLOOR keeps the small
  // steady picks in the pool. Squeeze the others PROPORTIONALLY to make room
  // rather than clamping common, so the five always total exactly 100 and the
  // deep-tier share stays monotonically increasing (clamping made it dip right
  // at the boundary, since the implied total drifted past 100).
  const COMMON_FLOOR = 8;
  if (nonCommon <= 100 - COMMON_FLOOR) {
    return { common: 100 - nonCommon, rare, epic, legendary, mythic };
  }
  const k = (100 - COMMON_FLOOR) / nonCommon;
  return {
    common: COMMON_FLOOR,
    rare: rare * k,
    epic: epic * k,
    legendary: legendary * k,
    mythic: mythic * k,
  };
}

function rollRarity(wave: number, rng: RNG, closed?: TierSlots): BoonRarity {
  const w = boonRarityWeights(wave, closed);
  const total = w.common + w.rare + w.epic + w.legendary + w.mythic;
  let r = rng.next() * total;
  if (r < w.common) return "common";
  r -= w.common;
  if (r < w.rare) return "rare";
  r -= w.rare;
  if (r < w.epic) return "epic";
  r -= w.epic;
  if (r < w.legendary) return "legendary";
  return "mythic";
}

/** Which exclusive tier slots a run has already spent. Derived from the pick log
 *  rather than latched, so it stays a pure function of the run's inputs — the
 *  same property that lets a run be replayed from (seed, ordered actions). */
export interface TierSlots {
  legendary: boolean;
  mythic: boolean;
}

export function boonSlotsUsed(owned: Iterable<string>): TierSlots {
  const slots: TierSlots = { legendary: false, mythic: false };
  for (const id of owned) {
    const rarity = BOONS[id]?.rarity;
    if (rarity === "legendary") slots.legendary = true;
    else if (rarity === "mythic") slots.mythic = true;
  }
  return slots;
}

/**
 * The three boon ids offered after clearing `wave`. Fully seeded from `rng`
 * (never Math.random) so an offer sequence is replayable. Slots are distinct.
 * When a warband unit is dead the third slot is forced to the revive boon; when
 * none is dead, offer-gated boons are excluded entirely. The first slot goes on with a boon
 * already begun, if there is one.
 *
 * `owned` is the run's ORDERED pick log, not a set: ranks are counted from it, so
 * a boon leaves the pool once its `maxStacks` copies are bought (and a spent
 * legendary/mythic slot closes its whole tier). Two independent exclusions, and
 * both are also applied to the rarity WEIGHTS in boonRarityWeights — the pool
 * filter alone would leak the dead tier's weight into the fallback draw below.
 *
 * A very deep run can genuinely exhaust this pool — every boon completed is the
 * intended terminal state of a bounded economy, not a bug — in which case fewer
 * than `slots` offers come back and the intermission is a heal-and-move-on. The
 * UI has an empty state for exactly this.
 */
export function rollBoonOffers(
  wave: number,
  rng: RNG,
  hasDead: boolean,
  owned: readonly string[] = [],
  band: BandTraits = {}
): string[] {
  const closed = boonSlotsUsed(owned);
  const pool = ALL_BOON_IDS.filter((id) => {
    const b = BOONS[id];
    if (boonCopiesOwned(owned, id) >= boonMaxStacks(b)) return false;
    if (b.rarity === "legendary" && closed.legendary) return false;
    if (b.rarity === "mythic" && closed.mythic) return false;
    if ((b.minWave ?? 0) > wave) return false;
    if (b.needs && !owned.includes(b.needs)) return false;
    // "allyDead" boons never come from the pool (the caller forces the slot).
    return b.offerIf === undefined || (b.offerIf !== "allyDead" && !!band[b.offerIf]);
  });
  const offers: string[] = [];
  // One that has been begun, to go on with.
  const begun = pool.filter((id) => owned.includes(id));
  if (begun.length > 0) offers.push(rng.pick(begun));
  const slots = hasDead ? 2 : 3;
  let guard = 0;
  while (offers.length < slots && guard < 100) {
    guard++;
    const rarity = rollRarity(wave, rng, closed);
    let cands = pool.filter(
      (id) => BOONS[id].rarity === rarity && !offers.includes(id)
    );
    if (cands.length === 0) cands = pool.filter((id) => !offers.includes(id));
    if (cands.length === 0) break;
    offers.push(rng.pick(cands));
  }
  if (hasDead) offers.push("second_chance");
  return offers;
}
