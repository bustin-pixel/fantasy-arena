// ============================================================================
// UnitKit — the per-unit-mechanics seam (see docs/adr/0001-unitkit-seam.md)
//
// One stateless kit per defId in a static registry. CombatSystem loops over a
// kit's hooks instead of testing defId string literals; the AI (MatchController)
// and the cast pipeline read the same kit. A kit implements only what it needs.
//
// Coexistence during the strangler-fig migration: every seam call in the engine
// PREFERS the kit and falls back to the old hardcoded path for un-migrated units
// (`if (kit?.hook) …  else <old branch>`). While the registry is empty every
// guard is false, so the engine runs byte-identical — the digest() gate. A
// unit's old branches are deleted in the SAME commit its kit is born, so a
// mechanic never fires twice.
//
// KitCtx IS the engine's AbilityContext: it carries the single HP funnel
// (dealDamage / heal), the summon/vfx/floating-text spawners, and the subject's
// live enemies/allies. Kits mutate ONLY through it — never touch unit.hp or the
// targeting directly (the determinism guardrails).
// ============================================================================

import type { BossMove, Projectile, Unit, Vec2 } from "@/types";
import type { AbilityContext } from "../AbilitySystem";
import { abominationKit } from "./abomination";
import { aegisKnightKit } from "./aegisKnight";
import { arcaneMageKit } from "./arcaneMage";
import { mirrorImageKit } from "./archMage";
import { archerKit } from "./archer";
import { assassinKit } from "./assassin";
import { banditKingKit } from "./banditKing";
import { berserkerKit } from "./berserker";
import { bloaterKit, bloatlingKit } from "./bloater";
import { boarKit } from "./boar";
import { bonecallerKit } from "./bonecaller";
import { clericKit } from "./cleric";
import { direAlphaKit } from "./direAlpha";
import { druidKit } from "./druid";
import { eclipseWardenKit } from "./eclipseWarden";
import { elderTreantKit, rootCageKit, saplingKit } from "./elderTreant";
import { electricMageKit } from "./electricMage";
import { engineerKit } from "./engineer";
import { choirSingerKit, fallenSeraphKit } from "./fallenSeraph";
import { fireMageKit } from "./fireMage";
import { forgeGolemKit } from "./forgeGolem";
import { holyKnightKit } from "./holyKnight";
import { hunterKit } from "./hunter";
import { iceMageKit } from "./iceMage";
import { knightKit } from "./knight";
import { mageKit } from "./mage";
import { mysticArcherKit } from "./mysticArcher";
import { necromancerKit } from "./necromancer";
import { ogreKit } from "./ogre";
import { orcKit } from "./orc";
import { outlawKit } from "./outlaw";
import { priestKit } from "./priest";
import { rangerKit } from "./ranger";
import { rogueKit } from "./rogue";
import { runeGolemKit, runePlateKit } from "./runeGolem";
import { seraphKit } from "./seraph";
import { slimeCloneKit } from "./slime";
import { demonKingKit } from "./demonKing";
import { hellhoundKit, riftImpKit } from "./demons";
import { bloodBatKit, bloodPriestessKit, courtJesterKit, shieldBearerKit } from "./princeCourt";
import { kingsHandKit } from "./rares/kingsHand";
import { demonPrinceKit } from "./rares/prince";
import { demonGiantKit } from "./demonGiant";
import { ashCrawlerKit, lavaSpitterKit, lostSoulKit, pitBruteKit } from "./giantDemons";
import { wingedFiendKit } from "./wingedFiend";
import { rareSlimeKit } from "./rares/slime";
import { rareLichKit } from "./rares/lich";
import { rareApexKit } from "./rares/apexBeast";
import { rareWildheartKit } from "./rares/wildheart";
import { archmageDoubleKit, rareArchmageKit } from "./rares/archmage";
import { rareAutomatonKit } from "./rares/automaton";
import { rareHeraldKit } from "./rares/herald";
import { rarePenitentKit } from "./rares/penitent";
import { mimicKit } from "./rares/mimic";
import { rareSilencerKit } from "./rares/silencer";
import { slimeKnightKit, slimeBlobKit } from "./slimeKnight";
import { treasureGoblinKit } from "./treasureGoblin";
import { shadowDemonKit, tricksterKit } from "./trickster";
import { warlockKit } from "./warlock";
import { calledKits } from "./calledDemons";
import { warriorKit } from "./warrior";
import { zombieShamblerKit } from "./zombieShambler";

/** The context every kit hook receives (the engine's AbilityContext). For the
 *  HP-funnel hooks the subject (`ctx.unit`) is the victim/killer; for the acting
 *  hooks it is the unit taking its turn. */
export type KitCtx = AbilityContext;

export interface UnitKit {
  /** Tactical class the AI reads for positioning + counter-pick scoring. A *fact*
   *  about the unit; the *opinions* about matchups stay in MatchController. */
  roleClass?: "melee" | "ranged" | "support" | "assassin";

  // --- lifecycle ---
  /** Fired when the unit enters the field, from BOTH deploy (MatchController) and
   *  the summon flush (CombatSystem). It gets no KitCtx: deploy runs outside the
   *  combat funnel (no dealDamage/heal), and the only spawn behavior — opening
   *  stealth — just needs the unit + the directly-imported applyEffect. */
  onSpawn?(unit: Unit): void;
  /** Fired the tick the unit dies — may re-enter dealDamage (Bloater / Slime
   *  death burst). Runs inside the HP funnel's death branch. */
  onDeath?(unit: Unit, ctx: KitCtx): void;

  // --- tick: the engine owns the skeleton; these are its two ordered slots ---
  /** Pre-gate maintenance — runs every tick, even while stunned (timers, periodic
   *  passives like Raise Dead / Field Repairs, per-tick stat recompute, threshold
   *  transforms). Determinism forces this to stay pre-gate (see ADR decision 3). */
  onTick?(unit: Unit, ctx: KitCtx): void;
  /** Post-target, POST-idle: only when the unit still has a live target (or is
   *  mid-cast) — the instant acts that need something to act on (Rejuvenation, the
   *  Necromancer's custom dual-cast). Return `true` to signal the kit OWNS this
   *  unit's cast pipeline (the Necromancer's dual Curse/Terrify on one bar): the
   *  engine then bypasses its standard cast-handling chain, and locks the unit for
   *  the tick while that cast is mid-flight. An instant act (Druid Rejuvenation)
   *  returns void and falls through to the standard chain. */
  onActTick?(unit: Unit, ctx: KitCtx): boolean | void;
  /** Post-target, PRE-idle: reactive acts that fire even when the unit's committed
   *  target just died — they react to the wider board (Trickster Shadow Step
   *  interrupts any nearby caster; Arcane Blink dodges a closing melee threat).
   *  Runs at a separate call site BEFORE the target-dead idle-out. */
  onReactTick?(unit: Unit, ctx: KitCtx): void;

  // --- HP funnel (called from inside dealDamage / heal) ---
  /** Full-negate veto, run at the very top of dealDamage (before shield /
   *  mitigation). Return true to make the hit whiff entirely — no HP change, no
   *  flash, no floating number; the kit spawns its own text. Only called for
   *  positive incoming damage (the rogue family's 50% dodge; the Outlaw's Killing Spree immunity).
   *  May draw ctx.rng (deterministic). Distinct from modifyIncomingDamage, which
   *  scales a hit that still lands. */
  onWouldTakeDamage?(unit: Unit, amount: number, source: Unit, ctx: KitCtx): boolean;
  /** Transform an incoming heal before it lands (Druid bear form 1.5x). */
  modifyIncomingHeal?(unit: Unit, amount: number, ctx: KitCtx): number;
  /** Reduce an incoming hit before HP is applied (Aegis magic soak → 0.25x).
   *  Paired with onDamaged for the post-hit shield bank (open contract 1). */
  modifyIncomingDamage?(
    unit: Unit,
    amount: number,
    source: Unit,
    ctx: KitCtx
  ): number;
  /** Fired after a hit lands and the unit survives (Slime split; Aegis bank). */
  onDamaged?(unit: Unit, amount: number, source: Unit, ctx: KitCtx): void;
  /** Veto run BEFORE the generic death_immune check when hp hits 0; return true if
   *  the kit kept the unit alive (Ogre Second Wind / Vanish / Last Stand). */
  onWouldDie?(unit: Unit, source: Unit, ctx: KitCtx): boolean;
  /** Fired on the KILLER when its blow kills `victim` (Berserker Bloodthirst). */
  onKill?(source: Unit, victim: Unit, ctx: KitCtx): void;
  /** Death OBSERVER: fired on every OTHER living unit when `victim` dies, any
   *  team, any killer — after the victim's own onDeath, so corpse bursts resolve
   *  first (Slime Knight Absorb Bones: slurp enemy skeletons dying in its aura).
   *  The observer filters team/tags/radius itself. Dispatch iterates units in
   *  array (uid) order — deterministic. */
  onUnitDeath?(unit: Unit, victim: Unit, killer: Unit, ctx: KitCtx): void;

  // --- ability: has-an-active-cast <=> fireAbility is defined ---
  /** Fire the unit's active ability EFFECT. The engine still owns the cast
   *  pipeline (cooldown, cast bar, interrupt) and reads timing from ABILITIES. */
  fireAbility?(ctx: KitCtx): boolean;
  /** Whether the unit has a reason to begin its cast this tick (Cleric Mend won't
   *  commit its wind-up with no wounded ally in range). */
  wantsToCast?(ctx: KitCtx): boolean;

  /** One tick of a big move (engine/BossMoves). `fireAbility` starts one by
   *  putting it on `unit.bossMove`; from then on it is the unit's whole turn, stun
   *  or no stun, until its ticks are up. `move.t` is the tick being done. */
  stepMove?(unit: Unit, move: BossMove, ctx: KitCtx): void;
  /** Whoever it has hold of has been tapped loose (engine/Taps): it lets go. A kit
   *  without this one holds on, whatever the player does. */
  tornFree?(unit: Unit, prey: Unit, ctx: KitCtx): void;

  /** A turn all its own, before a stun, a fear or anything else that holds it is asked about (the
   *  Warrior's Bladestorm, a demon that is still climbing out). True if it took it. `clear` sends it out of a marked patch of floor and says
   *  whether it stood in one; `safe`: would it be out of every marked patch there? */
  ownTurn?(unit: Unit, ctx: KitCtx, clear: () => boolean, safe: (at: Vec2) => boolean): boolean;

  // --- promotions (data/promotions): only ever asked of a unit that has the move ---
  /** The move its promotion to Epic gave it, ready and free to be made (no stun, no
   *  silence, not in the quiet first seconds). Comes before its own ability's turn. True if it
   *  was made: the engine starts the wait. `safe`: would it be out of every marked patch there? */
  epicMove?(unit: Unit, ctx: KitCtx, safe: (at: Vec2) => boolean): boolean;
  /** …and it takes no time: it can be made in the middle of a cast or on the run, and
   *  whatever the unit was doing goes on. */
  epicAtOnce?: true;
  /** One of its own side is about to die of `blow`, and nothing of its own has saved it.
   *  Whoever steps in says how much of the blow it takes on itself (and shows it); the ally is left with
   *  1 health. Whatever state they are in, but alive. */
  onAllyWouldDie?(unit: Unit, ally: Unit, killer: Unit, blow: number, ctx: KitCtx): number | null;
  /** It gets up again by itself after this death: nobody need save it. */
  comesBack?(unit: Unit): boolean;

  // --- basic-attack timing split (open contract 2) ---
  /** Before the swing resolves (Assassin Ambush: opening stun + reveal). */
  onBeforeAttack?(unit: Unit, target: Unit, ctx: KitCtx): void;
  /** What the default swing, now struck at `target`, is worth against that one: 1 as usual (the
   *  Archer's Steady Aim). Asked once a swing. */
  blowPower?(unit: Unit, target: Unit): number;
  /** REPLACE the default swing entirely; return true if it did (Mystic / Ranger /
   *  Warrior do their own thing instead of a plain hit). */
  onBasicAttack?(unit: Unit, target: Unit, ctx: KitCtx): boolean;
  /** After the default MELEE swing lands (Venom / Cleave / Backlash / Numbing
   *  slow). Ranged on-hit riders (Ice freeze / Fire burn) are a projectile
   *  descriptor — a separate ADR — not this hook. */
  onAfterAttack?(unit: Unit, target: Unit, ctx: KitCtx): void;

  /** Resolve the impact of a projectile THIS unit fired, replacing the default
   *  on-hit damage (Mystic Archer's Light/Dark stack + detonate + form flip). The
   *  engine calls it from the projectile step for the SOURCE unit's kit; the kit
   *  owns all damage/stack bookkeeping via ctx. This is the *code-hook* half of
   *  projectile-on-hit; the *data-descriptor* half (Ice/Fire riders) is still the
   *  deferred ADR-candidate 3. (Distinct from AbilitySystem's free
   *  `onProjectileHit`, which resolves cast-ability projectiles like Fireball.) */
  onProjectileHit?(unit: Unit, target: Unit, proj: Projectile, ctx: KitCtx): void;

  /** A plain shot of its own has just struck, and done what it does (the Ranger's Ricochet). */
  afterShot?(unit: Unit, target: Unit, proj: Projectile, ctx: KitCtx): void;

  /** A spell of its own that flies has just struck, and done what it does (the Fire Mage's Blast). */
  afterSpell?(unit: Unit, target: Unit, proj: Projectile, ctx: KitCtx): void;

  /** Resolve the on-contact effect when THIS unit's charge reaches its target —
   *  the Orc slams (bonus damage + stagger), the Boar taunts it off the Hunter. The
   *  shared dash driver (stepCharge) stays engine plumbing, field-gated on
   *  chargeTicks like stepArcaneBarrage; this replaces its one defId branch (the
   *  kit-arms / engine-drives split, as with the Hunter's traps). True: that was its blow,
   *  and the next comes after its usual wait. */
  onChargeContact?(unit: Unit, target: Unit, ctx: KitCtx): boolean | void;
}

export type UnitKitRegistry = Record<string /* defId */, UnitKit>;

/** The kit registry. Grows one unit at a time (strangler fig); for un-migrated
 *  units getKit returns undefined and the engine falls back to the old hardcoded
 *  path, so behavior — and digest() — is unchanged until a unit's kit is born. */
export const UNIT_KITS: UnitKitRegistry = {
  abomination: abominationKit, // Bonefields boss: Putrid Spew, Rot Aura, and its big moves
  aegis_knight: aegisKnightKit,
  // (The nine rares: what they always did, and their big moves on top — see kits/rares.)
  ancient_automaton: rareAutomatonKit, // Deep Forge catalyst: Sentry Protocol + Fortress Core (bespoke)
  apex_beast: rareApexKit, // The Wilds catalyst: Pounce + Apex Frenzy (bespoke)
  arcane_mage: arcaneMageKit,
  archer: archerKit,
  archmage_double: archmageDoubleKit, // one of the rare Archmage's pictures of himself
  archmage: rareArchmageKit, // Sealed Vault catalyst + playable legendary: Grand Grimoire + Blink
  ash_crawler: ashCrawlerKit, // the Chained Giant's: has somebody by the feet
  assassin: assassinKit,
  bandit_king: banditKingKit, // Rogue's Den boss: Fan of Knives + Smoke Bomb (bespoke)
  berserker: berserkerKit,
  bloater: bloaterKit,
  bloatling: bloatlingKit,
  boar: boarKit,
  bonecaller: bonecallerKit, // Bonefields: Raise Dead (skeletons)
  demon_giant: demonGiantKit, // …and its second: Sweep, Crushing Fist, The Deal, his demons
  demon_king: demonKingKit, // the last fight's first half: Whisper, The Brand, his demons
  dire_alpha: direAlphaKit, // The Wilds boss: Call of the Wild + Savage Bite (bespoke)
  dryad: clericKit, // The Overgrowth: Mend (grove healer, reused)
  eclipse_herald: rareHeraldKit, // Eclipse Spire catalyst: Umbral Veil + Duality (bespoke)
  dusk_warden: eclipseWardenKit, // …and his violet half, on Elite
  eclipse_warden: eclipseWardenKit, // Eclipse Spire boss: Three Arrows, the eclipse, two of him
  elder_treant: elderTreantKit, // The Overgrowth boss: Regrowth, and his big moves
  electric_mage: electricMageKit,
  engineer: engineerKit,
  choir_singer: choirSingerKit, // Seraphiel's
  fallen_seraph: fallenSeraphKit, // Fallen Cathedral boss: Judgement, his choir, his last flight
  fire_mage: fireMageKit,
  forge_golem: forgeGolemKit, // Deep Forge boss: Furnace Breath, lava, Meltdown
  healer: clericKit,
  kings_hand: kingsHandKit, // the boss of the yard, who has the ninth seal: too quick, his shadow, chains, the rift, his cloak
  demon_prince: demonPrinceKit, // the rare of the rift: Kneel!, Father's Shadow, Duel, Burning Step, Torrent, his court
  blood_priestess: bloodPriestessKit, // the Fallen Prince's
  shield_bearer: shieldBearerKit,
  blood_bat: bloodBatKit,
  court_jester: courtJesterKit,
  hellhound: hellhoundKit, // the Fallen King's: past everybody, at the healer
  holy_knight: holyKnightKit,
  hunter: hunterKit,
  ice_mage: iceMageKit,
  knight: knightKit,
  lava_spitter: lavaSpitterKit, // the Chained Giant's
  lost_soul: lostSoulKit, // the Chained Giant's: dives, and bursts
  lich: rareLichKit, // Bonefields catalyst: raise + Curse + Terrify (reused)
  mage: mageKit,
  mimic: mimicKit, // a treasure room's third chest (data/roomSecrets)
  mirror_image: mirrorImageKit, // the Archmage's illusion double (timed dissolve)
  mystic_archer: mysticArcherKit,
  necromancer: necromancerKit,
  ogre: ogreKit,
  orc: orcKit,
  outlaw: outlawKit,
  pit_brute: pitBruteKit, // the Chained Giant's
  ...calledKits, // …and those a Warlock calls
  penitent: rarePenitentKit, // Fallen Cathedral catalyst: Flash Heal + Renew — heals its wave (reused)
  priest: priestKit,
  ranger: rangerKit,
  rift_imp: riftImpKit, // the Fallen King's
  rogue: rogueKit,
  root_cage: rootCageKit, // the Elder Treant's, round somebody
  rune_golem: runeGolemKit, // Sealed Vault boss: Rune Slam, plates that burst, wards
  rune_plate: runePlateKit, // a piece of one, on Elite
  sapling: saplingKit, // the Elder Treant's
  seraph: seraphKit,
  silencer: rareSilencerKit, // Rogue's Den catalyst: dodge + stealth + Killing Spree (reused)
  slime: rareSlimeKit,
  slime_clone: slimeCloneKit,
  slime_knight: slimeKnightKit,
  slime_squire: slimeBlobKit,
  summoner: druidKit,
  treasure_goblin: treasureGoblinKit, // …and who sits in the best one
  trickster: tricksterKit,
  shadow_demon: shadowDemonKit, // the Trickster's Decoy
  visage_cleric: clericKit, // …of the Cleric: a third of a Mend
  visage_knight: knightKit, // …of the Knight: the Roar and a third of its shield
  visage_ranger: rangerKit, // the Mage's ghost of him: a volley every second time, and no more than that
  warlock: warlockKit, // pact summoner: two void imps per cast
  warrior: warriorKit,
  wildheart: rareWildheartKit, // The Overgrowth catalyst: Verdant Pulse + Thorned Hide + Final Bloom (bespoke)
  winged_fiend: wingedFiendKit, // the Fallen King's: Carry Off
  zombie_shambler: zombieShamblerKit,
};

/** The kit for a defId, or undefined if the unit hasn't been migrated yet. */
export function getKit(defId: string): UnitKit | undefined {
  return UNIT_KITS[defId];
}
