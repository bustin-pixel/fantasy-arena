// ============================================================================
// CORE TYPES
// All shared types for the deterministic combat slice live here.
// These are intentionally framework-agnostic (no React) so the engine can be
// lifted onto a Node.js/Colyseus server unchanged for multiplayer.
// ============================================================================

import type { CommanderMods, SpellId } from "@/meta/commander"; // type-only: meta/commander imports nothing

export type Rarity = "uncommon" | "rare" | "epic" | "legendary";
/** What a unit can be promoted to (data/promotions). */
export type Quality = Exclude<Rarity, "uncommon">;

/** Something a unit does in battle that is counted (engine/Deeds, data/milestones). */
export type { DeedId } from "@/data/milestones";
export type Deeds = Partial<Record<import("@/data/milestones").DeedId, number>>;

export type Team = "player" | "enemy";

/** Finite states a unit can occupy. Transitions go through the state machine. */
export type UnitState =
  | "idle"
  | "moving"
  | "attacking"
  | "casting"
  | "stunned"
  | "dead";

export type StatusEffectType =
  | "burn"
  | "slow"
  | "stun"
  | "shield"
  | "haste"
  | "war_cry"
  /** An Arcane Mage's Time Warp: it strikes and casts so much faster. */
  | "time_warp"
  | "poison"
  | "curse"
  | "regen"
  | "polymorph"
  | "silence"
  | "stealth"
  | "death_immune"
  | "taunt"
  | "fear"
  /** Its feet are held: it can do anything but walk (the Lich's ring of the dead). */
  | "snare";

export type AbilityId =
  | "crushing_slam"
  | "lifesteal"
  | "kiting_leap"
  | "taunt_roar"
  | "aegis"
  | "fireball"
  | "frost_blast"
  | "ambush"
  | "charge"
  | "bloodrage"
  | "fear_aura"
  | "slime_split"
  | "mystic_shift"
  | "momentum"
  | "multishot"
  | "whirlwind"
  | "arcane_barrage"
  | "blessing"
  | "deploy_turret"
  | "chain_lightning"
  | "mend"
  | "venom"
  | "shadow_step"
  | "curse"
  | "rejuvenation"
  | "flash_heal"
  | "renew"
  | "polymorph"
  | "mend_beast"
  | "scatter_trap"
  | "summon_wolves"
  | "summon_imps"
  | "gelatinous_guard"
  | "divide_reconvene"
  | "killing_spree"
  | "divine_light"
  | "sanctuary"
  | "forsworn_sanctuary"
  | "resurrection"
  | "grand_grimoire"
  // Bespoke dungeon boss / rare-catalyst abilities.
  | "call_of_the_wild"
  | "in_his_jaws"
  | "belly_flop"
  | "putrid_spew"
  | "hook_and_drag"
  | "root_cage"
  | "rune_slam"
  | "furnace_breath"
  | "three_arrows"
  | "judgement"
  | "fan_of_knives"
  | "whisper"
  | "carry_off"
  | "crushing_fist"
  | "holds_feet"
  | "soul_dive"
  | "kneel"
  | "through_shadow" // the King's Hand's
  | "blood_heal"
  | "jester_hops"
  | "apex_predator"
  | "verdant_pulse"
  | "sentry_protocol"
  | "umbral_veil"
  | "false_bottom"
  | "sticky_fingers"
  // What a promotion brings (data/promotions).
  | "intercept"
  | "oathkeeper"
  | "mercy"
  | "miracle"
  | "steadfast"
  | "shared_mend"
  | "pinning_arrow"
  | "visage_ranger"
  | "visage_knight"
  | "visage_cleric"
  | "steady_aim"
  | "falcon"
  | "no_arrow_wasted"
  | "full_quiver"
  | "ricochet"
  | "thick_skin"
  | "execute"
  | "war_cry"
  | "fighting_spirit"
  | "bladestorm"
  | "maelstrom"
  | "soul_link"
  | "dark_pact"
  | "rift_call"
  | "blood_gift"
  | "second_wind"
  | "bulwark_of_faith"
  | "kindling"
  | "frostbite"
  | "paralyze"
  | "blink"
  | "vanish"
  | "quick_hands"
  | "cloak"
  | "cleave"
  | "last_stand"
  | "undying_rage"
  | "wide_swing"
  | "ground_breaker"
  // …and what the nine others will get, once they have their looks.
  | "blast"
  | "out_of_ashes"
  | "ice_shield"
  | "blizzard"
  | "bouncing_bolt"
  | "thundercloud"
  | "rising_power"
  | "time_warp"
  | "back_to_dark"
  | "death_blow"
  | "deep_poison"
  | "toxic_cloud"
  | "decoy"
  | "shadow_clones"
  | "cleansing"
  | "holy_ground"
  | "prayer_shield"
  | "great_hymn";

export interface Vec2 {
  x: number;
  y: number;
}

// ---------------------------------------------------------------------------
// Data definitions (loaded from /data, never mutated at runtime)
// ---------------------------------------------------------------------------

export interface AbilityDef {
  id: AbilityId;
  name: string;
  description: string;
  /** Cooldown in seconds. */
  cooldown: number;
  /** Cast (wind-up) time in seconds before the effect fires. Absent/0 = instant.
   *  A cast shows a cast bar and is interrupted by a stun/fear (the mages). */
  castTimeSec?: number;
}

/** Creature-type tags for tribal mechanics — data, like `school` and
 *  `wardedAgainst`, so the engine reads them without defId branches. The Slime
 *  Knight's Absorb Bones keys on "skeleton"; future holy-vs-undead effects can
 *  key on "undead". A skeleton carries BOTH. */
export type UnitTag = "undead" | "skeleton";

/** Targeting personality — a fixed, per-unit preference that reorders the
 *  CANDIDATE choice inside acquireTarget's steps 2 (lowest-HP in range) and 4
 *  (nearest). Taunt and the retaliation rules are never overridden. Absent on
 *  a UnitDef ⇒ "brawler" (today's exact behavior). Display copy lives in
 *  data/tendencies.ts; the type lives here so the engine reads it off the
 *  Unit without importing the data layer. */
export type TendencyId =
  | "brawler"
  | "backline_stalker"
  | "executioner"
  | "bodyguard"
  | "spellwrath"
  | "big_game"
  | "faithbane"
  | "focus_fire"
  | "lone_wolf";

export interface UnitDef {
  id: string;
  name: string;
  rarity: Rarity;
  hp: number;
  damage: number;
  /** Seconds between attacks. */
  attackSpeed: number;
  /** Pixels per simulation second. */
  moveSpeed: number;
  /** Attack range in pixels. */
  range: number;
  ability: AbilityId;
  /** Secondary abilities beyond the primary `ability`, for multi-ability units
   *  (e.g. the Necromancer's Terrify alongside Curse). Shown in the detail panel
   *  with their own Active/Passive tag + cast/cooldown, same as the primary. */
  abilities?: AbilityId[];
  /** Fraction of basic-attack damage healed back (0..1). Passive; independent
   *  of the ability slot, so a unit can have both lifesteal and an active. */
  lifesteal?: number;
  /** The body's color, for what flies off it (goo, splashes). */
  color: string;
  /** Hex accent for ability effects/projectiles. */
  accent: string;
  role: string;
  /** Damage school of this unit's attacks/abilities. Absent = physical. */
  school?: "physical" | "magic";
  /** Status effects this unit is immune to (e.g. the Aegis Knight's Warded ward
   *  against burn/slow/poison). A static resistance, so it lives in data like
   *  `school` — StatusEffectSystem drops a warded effect at application. */
  wardedAgainst?: StatusEffectType[];
  /** Immune to these as well when it comes as a rare (`Unit.rare`), for the one that is
   *  also somebody's own unit: the Archmage. He stands his ground then too. */
  rareWards?: StatusEffectType[];
  /** Frost still leaves its chill on it, though it is immune to being slowed. */
  feelsCold?: boolean;
  /** If set, this unit's basic shot plants an on-hit rider every Nth attack (the
   *  Ice Mage's every-2nd freeze, the Fire Mage's every-3rd burn). Data, like
   *  `wardedAgainst`: performBasicAttack attaches `rider` to the shot's projectile
   *  and stepProjectiles applies it — no per-unit `defId` branch. */
  /** `move`: it has to have learned that first (data/promotions). */
  basicShotRider?: { everyNthAttack: number; rider: ShotRider; move?: AbilityId };
  /** What it is by nature, whatever it has learned: on its panel beside its tendency,
   *  not among its moves (the rogue family hides and dodges). */
  nature?: { name: string; text: string; /** An enemy pushes it back less far while it stands (`holdsGround`, data/units). */ firm?: true };
  /** Creature-type tags (the whole Bonefields roster is "undead"; raised bones
   *  are also "skeleton"). Absent = untyped. */
  tags?: UnitTag[];
  /** Targeting personality (see TendencyId). Declarative data like `school` /
   *  `wardedAgainst` — never a kit hook. Absent = "brawler". */
  tendency?: TendencyId;
  /** Battlefield-only sprite magnification so bosses tower over rank-and-file
   *  units. Presentation only: read by the Renderer/sprite draw, NEVER by the
   *  simulation — collision `radius` and the digest are untouched. It does not
   *  apply to the fixed-size hub portrait, so unit cards stay uniform. Absent = 1. */
  battleScale?: number;
  /** Stands its ground: a crowd never shoves it (whoever bumps into it gives way)
   *  and a hit does not rock it back. The dungeon bosses, the rares and the mimic. Ask
   *  `standsFirm` (data/units), which knows the Archmage as well. */
  immovable?: boolean;
  /** How near the far wall it goes (field y): a tall one that keeps its distance would
   *  back its head off the top of a computer screen. Absent = right up to it. */
  headroom?: number;
  /** The circle it takes up, if not everybody's 32 px. */
  radius?: number;
  /** Human-readable passive traits (engine-coded behaviors) for the detail UI. */
  /** `only`: a big move the boss has from this mode up (its tag in the panel). A "Hard" one
   *  comes on Normal too, once he is down to half his life (BossStrength.hardMove). */
  traits?: { name: string; description: string; only?: "Hard" | "Elite" }[];
}

// ---------------------------------------------------------------------------
// Runtime simulation state (mutated only by the engine, deterministically)
// ---------------------------------------------------------------------------

export interface ActiveStatusEffect {
  type: StatusEffectType;
  /** Remaining duration in ticks. */
  ticksLeft: number;
  /** For DoT effects: ticks between damage applications. */
  tickInterval?: number;
  /** Countdown to next DoT application. */
  tickCountdown?: number;
  /** Damage per DoT application. */
  damagePerTick?: number;
  /** Heal per HoT application (e.g. the Druid's Rejuvenation). */
  healPerTick?: number;
  /** Multiplier (e.g. 0.5 for 50% slow). */
  magnitude?: number;
  /** Charges remaining (e.g. shield blocks). */
  charges?: number;
  /** Deep Poison: so many stabs deep. */
  piles?: number;
  /** Frost did this. */
  cold?: true;
  /** A boss's or a rare's, and a long one: enough taps shake it off (engine/Taps). */
  taps?: true;
  /** An arrow in the leg did this (Pinning Arrow): it is to be seen there. */
  pin?: true;
  /** Not venom but a wound: works like any poison, and shows as blood. */
  bleeds?: true;
  /** …and one tap is enough. */
  once?: true;
  /** …or it takes this many: the chains of the King's Hand, which are to be seen round it. */
  need?: number;
  chains?: true;
  source: string; // unit id that applied it
}

/** What a promoted unit has laid on the floor, or hung over it (kits/ground). */
export interface Patch {
  kind: "blizzard" | "thundercloud" | "toxic_cloud" | "holy_ground";
  x: number;
  y: number;
  r: number;
  left: number;
  all: number;
}

/** So many times the life on its bar, its blow, and what of a hit gets through to it. */
export interface Horde {
  hp: number;
  dmg: number;
  taken: number;
}

/** A live combatant in the simulation. */
export interface Unit {
  /** Stable runtime id (deterministic, assigned at deploy). */
  uid: string;
  /** Made its own way in (engine/Arrivals): presentation must not play a second
   *  arrival when it joins the fight. */
  entered?: boolean;
  defId: string;
  team: Team;
  state: UnitState;

  pos: Vec2;
  /** Facing: -1 left, 1 right (for sprite flip). */
  facing: number;

  hp: number;
  maxHp: number;

  /** Unit level, fixed at spawn — hp/maxHp/damage above already have the
   *  level multipliers baked in (meta/leveling, applied by createUnit).
   *  Summons inherit their creator's level via the spawn queue. */
  level: number;

  // resolved stats (copied from def, modifiable by effects later)
  damage: number;
  attackSpeed: number;
  moveSpeed: number;
  range: number;
  radius: number;

  ability: AbilityId;

  /** Targeting personality, copied off the UnitDef at createUnit so the
   *  per-tick acquireTarget never re-derives it. Absent = "brawler". */
  tendency?: TendencyId;

  /** Multiplier applied to incoming damage (1 = normal, 0.5 = take half). */
  damageTakenMult: number;
  /** True once a shapeshifter (Druid) has transformed; transform is one-way. */
  transformed: boolean;
  /** True once the Assassin's death-cheat (Vanish) has been spent this match. */
  vanishUsed: boolean;
  /** Assassin Ambush: true until its first strike (opening stealth + stun). */
  ambushReady: boolean;
  /** True once the Ogre's Second Wind full-heal has triggered this match. */
  secondWindUsed: boolean;
  /** True once the Berserker's Last Stand death-cheat has been spent this life. */
  lastStandUsed: boolean;
  /** Endless "Last Breath" boon: a per-wave cheat-death charge. The controller
   *  refreshes it each wave start; the damage funnel consumes it on a fatal blow. */
  cheatDeathReady: boolean;
  /** Endless "Bounty Hunter" boon: max HP gained from bounties THIS wave, and the
   *  wave's opening max HP that the per-wave cap is measured against. Both are
   *  reset at each wave start by the EndlessController; 0 everywhere else. */
  bountyWaveGain: number;
  bountyBaseHp: number;
  /** The same boon's RUN-total ledger: max HP gained from bounties across the
   *  whole run, and the max HP at the run's first wave that BOUNTY_TOTAL_CAP_FRAC
   *  is measured against. Latched once and never reset — a per-wave cap alone
   *  still compounds without limit, which is the thing the endless curve cannot
   *  afford (see the curve preamble in data/endless.ts). */
  bountyRunGain: number;
  bountyRunBase: number;
  /** Opt in to lossless damage: this unit CARRIES sub-point damage between hits
   *  instead of rounding each one. Set only where a unit resists most of what it
   *  takes — deep Endless monsters — because without it a hit small enough to
   *  round to zero lands forever and the wave deadlocks. Left false everywhere
   *  else so Arena and the Depths keep their shipped arithmetic exactly. */
  carryDamage: boolean;
  /** The fraction currently carried (only meaningful when carryDamage). */
  dmgCarry: number;
  /** One of an Endless wave, or called up by one: what the wave made of it (engine/Horde). */
  horde?: Horde;
  /** Number of split-clones the slime has already spawned (caps splitting). */
  splitsSpawned: number;
  /** Slime Knight rebirth counter: 0 for a fresh knight, +1 each reincarnation.
   *  Drives the decaying split (4 - stage blobs spawned on death) and caps it. */
  rebornStage: number;
  /** Set on a Slime Knight's split blob: the corpse point it oozes back toward to
   *  reincarnate the knight. A unit with a homeAnchor ignores combat entirely
   *  (never acquires a target, never attacks); MovementSystem walks it home and the
   *  blob's kit resolves arrival. Null/absent for every normal unit. */
  homeAnchor?: Vec2 | null;
  /** uid of the unit whose kit spawned this one mid-battle (a summon, a split,
   *  a howl's wolves, a death's dryads). Presentation only: the Renderer's
   *  summon entrances (engine/SummonFx) read it to know what just arrived and
   *  where it came from. No sim logic reads it. Absent for deployed units and
   *  wave arrivals. */
  spawnedBy?: string;
  /** Sent along by an Endless boon (Kennel Master, War Machine), nobody's own. It takes no
   *  place from what the warband calls up itself (CombatSystem's flushSpawns). */
  boonPet?: boolean;
  /** Found on the way through this dungeon (data/survivors): it fights along, and is no card of
   *  the warband's. */
  survivor?: true;
  /** One of data/rivals: fights for the other side today, and is nobody's monster; on the player's side it is
   *  the Orc, who fights for himself (engine/KillRace). */
  rival?: true;
  /** Fallen, and a scripted scene has it back: from 0, it lies there, to 1, it is up again the way it went
   *  down. Presentation only. */
  reforms?: number;
  /** It is not over with this one when it falls: its body stays where it is (data/feuds). */
  yields?: true;
  /** Mystic Archer's stance: "light" (single-target) or "dark" (chain AoE). */
  mysticForm: "light" | "dark";
  /** Mystic Archer Momentum: stacks gained per form shift (capped at 5 =
   *  +75% attack speed). */
  momentumStacks: number;
  /** The blow it came with, for those whose `damage` is worked out afresh every tick
   *  (Berserker, Eclipse Herald). */
  baseDamage?: number;
  /** Affliction stacks ON this unit from a Mystic Archer (per-target). */
  lightStacks: number;
  darkStacks: number;
  /** Bespoke-boss phase counter: how many HP-threshold transitions have fired
   *  (Dire Alpha's howls at 66/33%, the Rune Golem's shattering plates at
   *  75/50/25%, the Bandit King's smoke escapes at 60/30%). Like splitsSpawned,
   *  but for phase gates rather than splits. 0 for every non-boss. */
  bossPhase: number;
  /** Bespoke-boss permanent stack counter — a running total that ramps a stat
   *  (the Apex Beast's per-kill Frenzy). 0 for every non-boss. */
  bossStacks: number;
  /** The boss of a dungeon: the mode it is fought in, and so which of its big moves it has
   *  (engine/BossMoves, engine/BossStrength). Absent everywhere else, Endless included. */
  bossTier?: "normal" | "hard" | "elite";
  /** How many times the life of its row a dungeon's boss or rare has (engine/BossStrength). */
  tough?: number;
  /** …and how many times the damage (what it has of its own in `damage` already). */
  fierce?: number;
  /** …and how many times that what a tap would have kept off somebody. Whoever has this kills
   *  nobody from full life with one blow (engine/BossStrength). */
  missed?: number;
  /** The marks on its health bar, the highest first: it cannot be hurt past one yet. */
  marks?: BossMark[];
  /** At a key (engine/Twists): the boss's two bodyguards, while one of them stands, and when
   *  he last said that nothing gets through to him. */
  guarded?: { by: string[]; told: number };
  /** One of those two (uid of him). */
  shields?: string;
  /** So many times the usual size it is drawn at. */
  bulk?: number;
  /** Under a third of his life, at a key that makes him rage. */
  raging?: true;
  /** The rare of its dungeon. */
  rare?: RareState;
  /** One of a rare's own, on its way back to it (uid of it). */
  comesHome?: string;
  /** Not the Archmage at all, but one of his pictures (uid of him): one hit and it breaks. */
  pictureOf?: string;
  /** A mirror image of the vault's Archmage: as big as he is. */
  asBig?: true;
  /** In a scripted scene (hooks/TalkScene), never in a fight: the picture of its own it is shown in,
   *  whatever it is doing, and how many times the usual size it is drawn just now. */
  posed?: { clip: string; frame: number };
  shrunk?: number;
  /** The big move this boss is in the middle of. A boss that burst apart keeps
   *  it: its body falls the way the move left it. */
  bossMove?: BossMove;
  /** The way out of a marked patch of floor, and which mark it is. */
  runTo?: Vec2 & { from: string };
  /** uid of the last one the Dire Alpha went for: never the same twice running. */
  lastPrey?: string;
  /** uid of the boss that has hold of this unit: it can do nothing. */
  heldBy?: string;
  /** uid of the one whose roots drink from it: it can walk and fight. */
  tiedTo?: string;
  /** The step it took on its own feet this tick (MovementSystem). */
  stride?: Vec2;
  /** Ticks from its last blow to the next, as set when it struck. */
  swingEvery?: number;
  /** Blown off its feet and on its way through the air (BossMoves.throwClear); `high`:
   *  how far over the floor it was when it went (somebody had it in his arm). */
  thrown?: { from: Vec2; to: Vec2; t: number; ticks: number; high?: number; /** Of its own will: tapped, it jumps clear. */ leap?: true };
  /** Held, and tapped: how many times, and how many it takes (engine/Taps). */
  struggle?: { taps: number; need: number };
  /** The marks it has seen for itself, as it leapt out of one: it stays out of them. */
  knows?: string[];
  /** Eaten whole: nothing of it is left to see. */
  eaten?: boolean;
  /** Which piece of the Abomination this one is (kits/abomination). */
  limb?: Limb;
  /** Grown by the Elder Treant (or off the Rune Golem's back), and there to be cut
   *  down: it does nothing but what its kit says. */
  growth?: Growth;
  /** The Rune Golem's: how many plates he has on (none given = all three), in thirds. */
  plates?: number;
  /** …and what his runes turn aside just now: ticks since they turned (below 0 = not yet). */
  ward?: { against: "magic" | "weapons"; t: number };
  /** The Forge Golem's: the lava on the floor (ticks since each opened), and ticks to
   *  the next. */
  forge?: { pools: { x: number; y: number; t: number }[]; next: number };
  /** The Eclipse Warden's: ticks to his next eclipse, and the one that is on. Once he has
   *  come apart: which of the two this is ("both" = the last one, with all the light in
   *  him), uid of the other, and how hard he hit while he was whole. */
  warden?: { next: number; sky?: Eclipse; half?: "light" | "dark" | "both"; other?: string; whole?: number };
  /** Seraphiel's: ticks to his next prayer, how long he leaves his big moves be, and
   *  until he says again that nothing gets through. */
  seraph?: { pray: number; rest: number; told: number };
  /** The Bandit King's: how many turns his knives and his guards have had, ticks to his
   *  next price and how long he leaves his big moves be; who has hurt him how much;
   *  ticks since he whistled for his guards, while they are on their way or on watch;
   *  and whose head has a price on it, and since when. */
  king?: { turns: number; price: number; rest: number; hurt: Record<string, number>; watch?: number; bounty?: { uid: string; t: number } };
  /** One of his guards (uid of him), and where it has to stand just now. */
  guards?: string;
  post?: Vec2;
  /** Risen from the dead in Endless, it runs back to where it took its stand (`post`) before it fights on;
   *  it gives up at this tick, if they do not let it through. */
  runsBack?: number;
  /** One of the two who came for the gold (uid of him). */
  hunter?: string;
  /** uid of the one with a price on its head: no other will do. */
  hunts?: string;
  /** The Fallen King's (kits/demonKing): his moves since he last called anybody; ticks until each demon he
   *  has called is here; the mark he has put on somebody, and whom he marked last; and where
   *  and when the last one went off. */
  demon?: { turn: number; coming: number[]; brand?: { uid: string; t: number; pos: Vec2 }; last?: string; burst?: { pos: Vec2; tick: number };
    /** The Chained Giant: which hand struck last (0 his right, 1 his left). */
    hand?: 0 | 1;
    /** …and which he has lifted for the next blow. */
    next?: 0 | 1;
    /** The King, in his own room: the floor has broken open under him (engine/Rift). */
    opens?: true;
    /** …and on Normal that is the end of him: in which tick the fire has him, and the room is won. */
    gone?: number };
  /** One of his demons (uid of him): it goes out when he falls. */
  master?: string;
  /** The Fallen Prince has shut a ring of fire round the two of them (uid of him: engine/Duel). */
  duels?: string;
  /** He has crowned it: twice the size, and twice as strong. */
  crowned?: true;
  /** He has whispered in its ear: it goes for its own (engine/Turned). */
  turned?: { by: string; t: number; ticks: number };
  /** It wears his burning mark; tapped, it has set off away from the others (`post`). */
  branded?: { by: string; ran?: true };
  /** The Elder Treant's: the forest is closing in on this room. */
  brambles?: Brambles;
  /** Somebody fell near the Abomination while it was busy: who, and until when they
   *  are of any use to it. */
  fresh?: { uid: string; until: number };
  /** Arcane Mage: ticks until Blink (defensive teleport) is ready again. */
  blinkCooldown: number;
  /** Trickster: ticks until Shadow Step (reactive interrupt-blink) is ready. */
  shadowCooldown: number;
  /** Trickster: ticks until it melts back into stealth after acting (0 = idle). */
  recloakTimer: number;
  /** Necromancer: ticks until its big Curse (DoT) cast is ready again. */
  curseCooldown: number;
  /** Druid: ticks until Rejuvenation (instant HoT) is ready again. */
  rejuvCooldown: number;
  /** Priest: ticks until Renew (instant HoT) is ready again. */
  renewCooldown: number;
  /** Seraph: ticks until Sanctuary (team-wide absorb bubble) is ready again. */
  sanctuaryCooldown: number;
  /** Seraph: true once its once-per-battle Resurrection cast has been spent. */
  resurrectionUsed: boolean;
  /** Druid: ticks of Bear Form's 80% damage reduction left (0 = expired). */
  bearGuardTimer: number;
  /** Hunter: ticks until it can re-summon its boar after the boar dies. */
  boarCooldown: number;
  /** Hunter: ticks until it can lay another set of Scatter Traps. */
  trapCooldown: number;
  /** Arcane Mage: missiles left to fire in the current Arcane Barrage volley
   *  (0 = not firing). The volley streams out one missile at a time. */
  barrageShots: number;
  /** Arcane Mage: ticks until the next missile in the volley. */
  barrageTimer: number;
  /** Arcane Mage: the target locked for the whole volley (all 3 hit it). */
  barrageTargetUid: string | null;
  /** Outlaw Killing Spree: the ultimate's charge meter, in ticks. ultChargeMax
   *  is 0 for every non-ult unit (the Renderer draws no bar and the charge logic
   *  is off); the Outlaw's kit sets it to 10s at spawn, then the 60s cooldown
   *  after each spree. When ultCharge reaches ultChargeMax the kit arms a spree. */
  ultCharge: number;
  ultChargeMax: number;
  /** Outlaw Killing Spree: ticks remaining in an ACTIVE spree (0 = not spreeing).
   *  Gates the engine driver (stepKillingSpree), the movement skip, and the
   *  funnel's full-damage immunity. */
  spreeTicks: number;
  /** Outlaw Killing Spree: ticks until the next blink-strike in the spree. */
  spreeJumpTimer: number;
  /** Outlaw Killing Spree: round-robin cursor into the uid-sorted enemy list, so
   *  successive blinks bounce across every foe deterministically. */
  spreeIndex: number;
  /** …and the tick it last said that it cannot be hurt in it. */
  saidImmune?: number;
  /** Electric Mage: ticks left in the Chain Lightning cast (0 = not casting).
   *  Drives the cast bar; a stun/fear mid-cast resets it (interrupt). */
  castTicks: number;
  /** Electric Mage: the cast's full duration, for the cast-bar proportion. */
  castTicksMax: number;
  /** Electric Mage: target locked at the start of the cast (blast origin). */
  castTargetUid: string | null;
  /** Mirror Image: ticks until the illusion dissolves. ABSENT for every real
   *  unit (like the item fields), so existing sims stay byte-identical; stamped
   *  by the Arch Mage's summon init and counted down by the illusion's kit. */
  lifespanTicks?: number;

  // timers (in ticks)
  attackCooldown: number;
  abilityCooldown: number;
  /** Ticks remaining in current cast/attack windup. */
  actionTimer: number;
  /** Count of basic attacks landed, for alternating on-hit effects
   *  (e.g. the Ice Mage freezing on every second attack). */
  attackCount: number;

  targetUid: string | null;
  /** uid of unit currently attacking this one (for target priority). */
  attackedByUid: string | null;
  /** uid of a unit that has taunted this one — forces target until taunt expires. */
  tauntedByUid: string | null;
  /** Orc Charge: ticks remaining in an active rush (0 = not charging). */
  chargeTicks: number;
  /** Orc Charge: uid of the unit currently being charged, or null. */
  chargeTargetUid: string | null;
  /** Absorb shield (overhealth): soaks damage before HP. Shown as a silver bar. */
  shieldHp: number;
  /** Max absorb shield, for rendering the silver segment proportionally. */
  shieldHpMax: number;

  // ---- equipment (items) — ALL fields absent for an unequipped unit, so an
  // itemless sim stays byte-identical to pre-items builds (digest identity). --
  /** Resolved item modifiers ACTIVE on this unit (dmg/hp already baked at
   *  createUnit). Set only when latentItems.owner === defId. */
  itemMods?: ItemMods;
  /** The equipment pair this unit CARRIES (inert): its creator's mods + the
   *  defId that owns them. Rides spawn stamps like `level`, so a Slime
   *  Knight's blob can hand the knight's gear back to the reborn knight while
   *  a skeleton never activates its necromancer's sword. */
  latentItems?: { mods: ItemMods; owner: string };
  /** Windlash Tempo: consecutive-hit stacks on the current tempo target. */
  tempoStacks?: number;
  tempoTargetUid?: string | null;
  /** Runic Barrier: ticks until the shield re-forms. */
  barrierCountdown?: number;
  /** Phasecloak: true once the one-shot below-half stealth has fired. */
  stealthTriggerUsed?: boolean;

  /** It has been promoted (data/promotions). Absent for everybody as they started.
   *  `waits`: ticks until the move of that step is ready again; `spent`: it comes once
   *  a fight, and has. `slam`: the number of blows it had struck when its last rush
   *  landed (which attack that was drawn as: engine/MixedSwings). `holds`: ticks the
   *  Knight's Roar still holds (Steadfast). `casts`: which of its moves the cast bar is for,
   *  when it is not its own ability. `aim`: whom the Archer has been shooting at and how many
   *  arrows in a row that makes (Steady Aim). `dive`: his falcon is on its way down to that
   *  one, and strikes in so many ticks. `storm`: the Warrior's Bladestorm: ticks it still lasts,
   *  and whom he is on his way through. `gate`: the middle of the Warlock's open rift. `called`: whom he
   *  called out of it last. `skin`: how many foes stand close about the Orc (Thick Skin). `roars`: his War Cry
   *  (or the roar of a Berserker's Last Stand) still rings out, for so many ticks. `rage`: ticks that Last
   *  Stand still lasts. `leap`: the Ogre's Ground Breaker: from where to where, and how many ticks he has been at
   *  it. `axe`: his Execute: whom he has lifted it over, where that one
   *  stands, and, once it has come down, for how many ticks he is still bent over it. */
  raised?: {
    to: Quality;
    waits: Partial<Record<Quality, number>>;
    spent: Partial<Record<Quality, boolean>>;
    slam?: number;
    holds?: number;
    casts?: AbilityId;
    aim?: { uid: string; n: number };
    dive?: { uid: string; left: number };
    storm?: { left: number; uid?: string; past?: boolean; side?: -1 | 1 };
    gate?: Vec2;
    called?: string;
    skin?: number;
    roars?: number;
    rage?: number;
    leap?: { from: Vec2; to: Vec2; t: number };
    axe?: { uid: string; x: number; y: number; left: number };
    // Of the nine (kits/ground and their own kits). `patch`: a piece of floor, or the air over it, that is its own for a
    // while. `ashes`: ticks since it burnt down. `ice`: ticks its Ice Shield still holds. `bolt`: a Chain Lightning on
    // its way. `power`: so many Barrages so far. `blow`: whom its Death Blow is meant for. `flask`: thrown, from where
    // to where, and how many ticks it has flown. `hymn`: ticks it still sings.
    patch?: Patch;
    ashes?: number;
    ice?: number;
    bolt?: { uid: string; from: Vec2; left: number; wait: number; dmg: number; hits: Record<string, number> };
    power?: number;
    blow?: { uid: string; x: number; y: number; left: number };
    flask?: { from: Vec2; to: Vec2; t: number };
    hymn?: number;
  };
  /** A demon that a Warlock has called is on its way up out of the rift: ticks until it has climbed out. */
  climbs?: number;
  /** …and which way it looks from the first moment (0 = towards us, then round by S-E, E, N-E …), over which
   *  side of the rift it comes, where the middle of that is, and how far beside it it comes up. */
  cameUp?: { looks: number; over: number; rift: Vec2; side: number };

  effects: ActiveStatusEffect[];

  // ---- presentation-only fields (read by renderer, ignored by sim logic) --
  /** Ticks of hit-flash remaining (the Renderer flashes the sprite white). */
  hitFlash: number;
  /** Animation phase accumulator (seconds), advanced by AnimationSystem. */
  animTime: number;
  animState: UnitState;
  /** Death fade 0..1 (1 = fully gone). */
  deathFade: number;
}

/** The DATA half of projectile-on-hit: the status effect a basic shot plants on
 *  impact, plus its impact vfx and the projectile's tint while it carries the
 *  rider (the Ice Mage's freeze, the Fire Mage's burn). Pure data, like
 *  `wardedAgainst` — the Mystic Archer's `onProjectileHit` kit hook is the CODE
 *  half. `source` is filled from the firing projectile at impact. */
export interface ShotRider {
  effectType: StatusEffectType;
  durationSec: number;
  damagePerTick?: number;
  tickIntervalSec?: number;
  magnitude?: number;
  /** None: an arrow in the leg, which stays there as long as it slows. */
  vfxKind?: VfxKind;
  /** Both the projectile's tint and the impact-vfx color. */
  color: string;
}

/** Which big move (their kits do them: engine/BossMoves). */
/** One of them: at which part of its life, and for which move (a rare's: for any that has
 *  not been seen yet). */
export interface BossMark {
  at: number;
  /** (The Spew is over in a moment and has no wind-up: it is not a BossMove.) */
  move?: BossMoveId | "spew";
  /** Ticks it has stood there with nothing to do. */
  waited?: number;
}

export type BossMoveId =
  | "belly_flop" | "feast" | "bursting" // the Bloater
  | "hook_and_drag" | "fresh_parts" | "comes_apart" | "gets_up" // the Abomination
  | "in_his_jaws" | "into_the_dark" | "too_fast" // the Dire Alpha
  | "root_cage" | "saplings" | "forest" // the Elder Treant
  | "rune_slam" | "plate_breaks" | "reforge" // the Rune Golem
  | "furnace_breath" | "molten_floor" | "meltdown" | "boils_over" | "cools_off" // the Forge Golem
  | "three_arrows" | "eclipse" | "two_wardens" | "last_light" // the Eclipse Warden
  | "judgement" | "prayer" | "prayer_breaks" | "choir" | "last_flight" // Seraphiel
  | "fan_of_knives" | "call_guards" | "drinks" | "bottle_drops" | "price" | "hostage" // the Bandit King
  | "whisper" | "brand" | "calls_hounds" | "calls_imps" | "calls_fiend" // the Fallen King
  | "carry_off" // his Winged Fiend
  | "arm_sweep" | "crushing_fist" | "the_deal" | "calls_crawlers" | "calls_souls" | "calls_brute" | "calls_spitters" // the Chained Giant
  | "holds_feet" | "soul_dive" // his Ash Crawlers and Lost Souls
  | "blood_heal" | "bomb_throw" | "jester_hops" // the Fallen Prince's Blood Priestess and Court Jester
  | RareMoveId;

/** The big moves of the nine rares (engine/kits/rares). */
export type RareMoveId =
  | "swallow" | "big_bounce" | "pull_together" // the Slime
  | "ring_of_dead" | "grave_hands" | "soul_jar" | "soul_returns" // the Lich
  | "blood_rage" | "quake" | "three_swipes" // the Apex Beast
  | "open_heart" | "bramble_wave" | "sapping_roots" // the Wildheart
  | "call_wisps" | "gravity_well" | "time_stop" | "meteor_rain" | "four_of_him" // the Archmage
  | "sweeping_beam" | "overclock" | "overheats" | "rocket_fist" // the Ancient Automaton
  | "sun_and_moon" | "trading_places" | "dark_moon" | "ring_of_twilight" // the Eclipse Herald
  | "call_the_fallen" | "ash_feathers" | "last_rites" | "chains_of_guilt" | "the_fall" // the Penitent
  | "red_thread" | "smoke_bomb" | "shadow_doubles" | "hush" // the Silencer
  | "kneel" | "fathers_shadow" | "duel" | "burning_step" | "torrent" // the Fallen Prince
  | "blood_oath" | "sacrifice" | "crown_champion" | "calls_shields" | "calls_bats" | "calls_jester" // …and with his demons
  | "blur" | "cuts" | "through_shadow" | "two_of_them" | "cracked_seal" | "cloak_of_fire" // the King's Hand, who has the ninth seal
  // …and of what a treasure room may be hiding (data/roomSecrets).
  | "mimic_wakes" | "tongue_lash" | "snap_shut" | "coin_spit" | "spider_crawl" | "too_many_arms"
  | "goblin_pops" | "goblin_runs";

/** What makes a monster the rare of its dungeon, and what it keeps in mind between its
 *  big moves (engine/kits/rares/moves). Stamped by whoever sends it in: the same creature
 *  met anywhere else has none of this, nor its size. */
export interface RareState {
  tier: "normal" | "hard" | "elite";
  /** How hard it struck, and how fast it went, as it came in. */
  blow: number;
  speed: number;
  /** Ticks until its next big move, and which one's turn it is. */
  rest: number;
  turn: number;
  /** Ticks until each may come again. */
  waits: Partial<Record<RareMoveId, number>>;
  /** Those it has only so many of: how many it has used. */
  used: Partial<Record<RareMoveId, number>>;
  /** Those that have been seen already (engine/BossStrength). */
  shown?: BossMark["move"][];
  /** The Slime: how much of itself has come home. */
  grown?: number;
  /** The Apex Beast: ticks of its rage left. */
  rage?: number;
  /** The Ancient Automaton: ticks it is overheated for. */
  hot?: number;
  /** The Eclipse Herald: the black moon over the room, and his two rings on the floor. */
  moon?: { t: number; of: number };
  rings?: { ink: "gold" | "violet"; from: Vec2; t: number; struck: string[] }[];
  /** The Fallen Prince: ticks he still strikes harder for (Sacrifice), and which way the last blow was struck. */
  fury?: number;
  /** The mimic: what chest it passed for. */
  suit?: "silver" | "gold" | "arcane" | "dragon";
}

/** The floor in two halves, gold and violet, and one after the other burns: ticks since
 *  it began, which half is first, and how many times one burns. */
export interface Eclipse {
  t: number;
  first: "left" | "right";
  turns: number;
}

/** What the Abomination falls into. */
export type Limb = "arm" | "hook" | "head" | "leg";

/** A cage of roots with somebody in it, or a sapling that feeds him; or a piece of the
 *  Rune Golem's armour that he will want back; or one of Seraphiel's dead choir; or the
 *  jar with the Lich's soul in it. */
export interface Growth {
  kind: "cage" | "sapling" | "plate" | "singer" | "jar";
  /** uid of the one who grew it: it goes when he goes. */
  by: string;
  /** Ticks since it broke the floor. */
  t: number;
  /** uid of whoever is in the cage. */
  holds?: string;
}

/** Floor with round corners. */
export interface Box {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  round: number;
}
/** They come in from the walls (engine/Brambles): ticks since they set out, and the
 *  middle of the clearing they leave. */
export interface Brambles {
  t: number;
  to: Vec2;
}

/** The floor a big move is going to hit. */
export interface MarkShape {
  kind: "flop" | "burst" | "hook" | "lane" | "rip" | "brambles" | "rune" | "plate" | "breath" | "vent" | "lava" | "arrow" | "half" | "beam" | "pillar" | "light" | "crash" | "knife"
    // The rares' (engine/RareFx).
    | "leap" | "hands" | "quake" | "swipe" | "thorns" | "well" | "clock" | "meteor" | "sweep" | "spin" | "fist" | "disc" | "feather" | "fall" | "shade"
    // The mimic's.
    | "tongue" | "jaws" | "coins" | "snatch" | "arms"
    // The Fallen King's; and in the Chained Giant's half the hole in the floor, his arm, his palm, a soul on its way.
    | "brand" | "rift" | "arm" | "palm" | "soul"
    // The Fallen Prince's: his father's shadow, his lunge in a duel, his dash, his torrent; and the Jester's bomb.
    | "shadow" | "lunge" | "dash" | "torrent" | "bomb"
    // The King's Hand's: where he will have been, and his cloak.
    | "cut" | "whirl";
  pos: Vec2;
  /** Brambles, and half the floor in an eclipse: everything but this. */
  but?: Box;
  /** A lane: from `pos` to here, `r` to either side of the line between. */
  to?: Vec2;
  /** A cone: from `pos`, `r` long, this way round from the right and so far to either
   *  side of it (radians, on the floor itself and not as it is seen, at a slant). */
  arc?: { way: number; half: number };
  /** It goes about with this one, who does not run from it: the others do. */
  follows?: string;
  /** It swings round, with the clock (1) or against it: whoever runs from it looks again now
   *  and then. */
  sweeps?: 1 | -1;
  /** It is there for good: whoever has to get past it walks round. */
  stays?: true;
  /** Half its width; its depth is MARK_DEPTH of that. */
  r: number;
  /** The tick of the move it hits on. */
  at: number;
  /** The tick it lights up on (none = with the move). */
  since?: number;
  /** It is burning already: nobody needs a moment to see that. */
  now?: true;
}
/** One of those as it lies there now: `t` ticks since it lit up, `at` counted from there too. */
export interface FloorMark extends MarkShape {
  /** Its own name: whoever runs from it keeps to the way out he picked. */
  key: string;
  ownerUid: string;
  team: Team;
  t: number;
  /** How long they take to see it by themselves (a tap is quicker: engine/Taps). */
  notice: number;
  /** Whom it has been over already: they are through with it. */
  done?: string[];
}

/** A boss's big move. While it lasts the boss does nothing else. */
export interface BossMove {
  id: BossMoveId;
  /** Ticks since it began, and how many it takes in all. */
  t: number;
  ticks: number;
  /** A stun stops it before this tick (0 = nothing does). */
  stopBefore: number;
  /** Where it began, and where it is aimed: the way the boss faces. */
  from: Vec2;
  aim: Vec2;
  mark?: MarkShape;
  /** More than one, each with its own time. */
  marks?: MarkShape[];
  /** From `from` to `aim` between these two ticks, through everybody: a leap, a run. */
  air?: [number, number];
  /** Nobody can target it meanwhile. */
  untouchable?: boolean;
  /** Nor even bump into it: it is out of the room, or too fast to be anywhere. */
  away?: boolean;
  /** Whom it is about to go for. */
  wants?: string;
  /** The two of them: chains for the one, a bolt for the other. */
  pair?: string[];
  /** That one has seen it coming (engine/Taps "block"). */
  parried?: true;
  /** Where something is about to come up. */
  spots?: Vec2[];
  /** Whom it has hold of. */
  preyUid?: string;
  /** Where that one stood when it was caught. */
  caught?: Vec2;
  /** Who struck the blow that would have killed it. */
  slayerUid?: string;
  /** Whom it has hit already. */
  struck?: string[];
  /** How hot the Forge Golem is: at 1 he goes off, at 0 he is out. */
  heat?: number;
  /** …and when he was last hit. */
  hitAt?: number;
  /** How near the ring round Seraphiel's prayer is to breaking: at 1 it does. */
  cracks?: number;
  /** Life it is about to win back, or has so far. */
  gain?: number;
  /** When it caught somebody, and how much life it had then. */
  caughtAt?: number;
  life?: number;
  /** More than one it has hold of; and those it only draws on, who can walk. */
  holds?: string[];
  ties?: string[];
  /** A move in several goes: which this is. */
  hop?: number;
  /** What the player said to the Chained Giant's offer (engine/Deal). */
  answer?: "heal" | "blood";
  /** It has let go, or missed: when, and why. */
  over?: { t: number; how: "missed" | "hurt" | "flung" | "fed" };
}

export interface Projectile {
  id: string;
  pos: Vec2;
  target: Vec2;
  targetUid: string;
  speed: number;
  damage: number;
  team: Team;
  sourceUid: string;
  ability: AbilityId;
  color: string;
  /** rotation for rendering */
  angle: number;
  alive: boolean;
  /** On-hit rider this shot carries (Ice freeze / Fire burn), applied generically
   *  in stepProjectiles. Attached by performBasicAttack from the source's
   *  `UnitDef.basicShotRider`; absent for a plain shot. */
  rider?: ShotRider;
  /** A second rider slot for equipped-item on-hit effects (e.g. the Ember
   *  Charm's burn). Separate from `rider` so an item never displaces a unit's
   *  innate shot rider — both apply on impact. */
  itemRider?: ShotRider;
  /** This shot IS a basic attack (not an ability cast), so ranged lifesteal
   *  rides it on impact. Set at every basic-shot spawn site — the default
   *  arrow, the Twinfang extra shot, and kit-fired basics (Ranger multishot,
   *  Mystic Archer form shot) — because a kit that replaces the swing must
   *  still lifesteal exactly like the default arrow. The `ability` field can't
   *  answer this: kit shots carry their own tag ("mystic_shift"). */
  basic?: boolean;
  /** How much harder than usual it hits, 0.5 = half again (Steady Aim). Presentation only:
   *  it is in `damage` already. */
  sharp?: number;
  /** It has glanced off that one and flies on to the next (Ricochet). It does so once. */
  glanced?: string;
  /** Where it lands the floor burns for a while (the Lava Spitter's). */
  burnsFloor?: true;
}

// ---------------------------------------------------------------------------
// Items — equipment modifiers resolved from data/items.ts and baked onto units.
// Like ShotRider, the TYPES live here so the engine can read them without
// importing data modules.
// ---------------------------------------------------------------------------

export type ItemSlot = "weapon" | "armor" | "trinket";

/** Triggered item effects (the DATA half; CombatSystem reads these at its
 *  existing seams — no per-item branches). All magnitudes are pre-resolved for
 *  the item's quality/star by data/items.resolveItemMods. */
export type ItemEffect =
  /** Plant `rider` on every Nth basic attack (melee: applied directly; ranged:
   *  carried via Projectile.itemRider). */
  | { kind: "onHitRider"; everyNth: number; rider: ShotRider }
  /** Enemies that die while carrying `element` (applied by the wearer) erupt:
   *  `damage` + `rider` hit enemies within `radius` of the corpse. */
  | {
      kind: "detonateOnDeath";
      element: StatusEffectType;
      damage: number;
      radius: number;
      rider?: ShotRider;
      vfxColor: string;
    }
  /** Basic hits on a poisoned target splash the wearer's poison rider to other
   *  enemies within `radius` of the target. */
  | { kind: "spreadPoisonOnAttack"; radius: number; rider: ShotRider }
  /** Every Nth basic attack also strikes the nearest OTHER enemy for `frac`
   *  of attack damage. */
  | { kind: "chainNth"; everyNth: number; frac: number }
  /** Every Nth basic attack hits twice (second hit at full damage). */
  | { kind: "doubleStrikeNth"; everyNth: number }
  /** Every Nth basic attack deals `bonus` extra damage (and optionally stuns). */
  | { kind: "nthBonusDamage"; everyNth: number; bonus: number; stunSec?: number }
  /** Kills grant the wearer haste. */
  | { kind: "hasteOnKill"; durationSec: number; magnitude: number }
  /** Consecutive hits on the same target stack attack speed (reset on retarget). */
  | { kind: "tempo"; perStack: number; maxStacks: number }
  /** +dmg dealt and -dmg taken per LIVING ally (read live at the damage funnel). */
  | { kind: "packTactics"; perAlly: number }
  /** Spawn with an absorb shield worth `frac` of max HP. */
  | { kind: "startShield"; frac: number }
  /** One-shot: first time below 50% HP, stealth for `durationSec`. */
  | { kind: "stealthBelowHalf"; durationSec: number }
  /** Regenerate `pctPerSec`% of max HP each second (through the heal funnel). */
  | { kind: "regen"; pctPerSec: number; doubledBelowHalf?: boolean }
  /** Reflect `frac` of incoming MAGIC damage back at the caster. */
  | { kind: "spellFeedback"; frac: number }
  /** An absorb shield worth `frac` of max HP that re-forms every `intervalSec`. */
  | { kind: "runicBarrier"; frac: number; intervalSec: number }
  /** The unit's ability starts the battle off cooldown. */
  | { kind: "abilityStartsReady" };

/** A unit's resolved equipment modifiers (all three slots merged). Multipliers
 *  default to 1 and additive fields to 0 — identityItemMods() in data/items.ts.
 *  dmgMult/hpMult are baked into stats at createUnit (like levels); everything
 *  else is read live at CombatSystem's existing funnel seams. */
export interface ItemMods {
  dmgMult: number;
  hpMult: number;
  /** <1 = attacks faster (multiplies seconds-between-attacks). */
  atkDelayMult: number;
  moveSpeedMult: number;
  damageTakenMult: number;
  /** Extra multiplier on incoming MAGIC-school damage. */
  magicTakenMult: number;
  /** Fraction of basic-attack damage healed back (adds to team lifesteal). */
  lifesteal: number;
  /** Fraction of received hits reflected at the attacker. */
  thornsFrac: number;
  /** Extra damage fraction vs targets below 25% HP. */
  executeBonus: number;
  /** Flat heal to the wearer on kill. */
  killHeal: number;
  /** Every Nth basic attack crits (×2). 0 = never. */
  critEveryNth: number;
  /** Multiplier on ability cooldown (<1 = faster). */
  cooldownMult: number;
  /** Extra damage fraction vs enemies with higher max HP than the wearer. */
  giantSlayerPct: number;
  /** The wearer's summons spawn with +this fraction of hp/damage. */
  summonStatPct: number;
  effects: ItemEffect[];
}

/** One unit's equipped item keys ("lineId:quality:star"), by slot. */
export interface ItemLoadout {
  weapon?: string;
  armor?: string;
  trinket?: string;
}

/** Equipped items by unit defId — a deterministic match input, like unitLevels. */
export type ItemLoadouts = Record<string, ItemLoadout>;

export type FloatingTextKind = "damage" | "heal" | "crit";

export interface FloatingText {
  id: string;
  pos: Vec2;
  value: string;
  kind: FloatingTextKind;
  /** ticks remaining */
  life: number;
  maxLife: number;
  /** Presentation only: the unit the number is on (SpellFx finds it by this). */
  uid?: string;
  /** Presentation only: a heal-over-time tick (SpellFx gives it a soft glow;
   *  untagged heals — lifesteal, item regen — stay a bare number). */
  tick?: boolean;
}

/**
 * Presentation only: asks the Renderer (engine/SpellFx) for a richer look than
 * the vfx `kind`'s flat shape. The `kind` stays as it was so its sound still
 * plays (audio/sfx keys off `kind`).
 *   heal        — a cast heal: a ribbon of light from the healer, a shaft of
 *                 light, a glow and sparkles on the target
 *   heal_hot    — a heal-over-time laid on: a ribbon, then a soft green pulse
 *   mercy, miracle — the Cleric's two great heals: as a heal, with a cross of light over
 *                 whoever is healed; the miracle also runs out from him in a ring
 *   fireball    — Fireball impact: flash, ring of fire, embers, smoke, scorch
 *   frost_blast — Frost Blast impact: shards that bounce, a frosty patch
 *   ground_slam — a slam into the floor: shockwave, cracks, dust, debris, and
 *                 the struck unit (`uid`) bounces
 *   belly_flop, boss_burst — a big move landing (engine/BossFx), `r` wide
 *   spree       — a blow of a Killing Spree. Draws nothing: engine/SpreeFx shows him
 *                 come and go
 *   summon      — the flash a kit made as it summoned. Draws nothing: the
 *                 summon's own entrance (engine/SummonFx) is the visual now
 */
export type VfxLook = "heal" | "heal_hot" | "mercy" | "miracle" | "fireball" | "frost_blast" | "ground_slam" | "belly_flop" | "boss_burst" | "summon" | "last_stand" | "wide_swing" | "ground_breaker" | "blast" | "rebirth" | "ice_shield" | "frozen" | "sky_bolt" | "warp" | "rehide" | "death_blow" | "cleansed" | "prayer" | "spree";

export type VfxKind =
  | "slam"
  /** The Knight's shield before somebody he keeps alive. */
  | "oath"
  /** The Cleric's Mercy and Miracle. */
  | "grace"
  /** What an imp takes for its Warlock, on its way to it. */
  | "link"
  /** An imp given up (`pos`), and what the Warlock gets for it (`to`). */
  | "pact"
  | "frost"
  | "burn_burst"
  | "shield_pop"
  | "death"
  | "lightning";

export interface Vfx {
  id: string;
  kind: VfxKind;
  pos: Vec2;
  /** For line-style vfx (lightning): the far endpoint the bolt arcs to. */
  to?: Vec2;
  life: number;
  maxLife: number;
  color: string;
  /** Presentation only — see VfxLook. When set, the flat `kind` shape is not drawn. */
  look?: VfxLook;
  /** Presentation only: the unit the effect lands on, and who sent it. */
  uid?: string;
  fromUid?: string;
  /** Presentation only: how far it reaches (belly_flop, boss_burst). */
  r?: number;
}

export type MatchPhase = "deployment" | "battle" | "victory" | "defeat" | "draw";

/** A ground trap sitting until an enemy steps on it. The Hunter's Scatter Trap
 *  (bare = stun) and any that carry a `rider` (a burn) both ride this one type — the trigger in CombatSystem stays generic. */
export interface Trap {
  x: number;
  y: number;
  /** Owner's team; the trap catches units of the OTHER team. */
  team: Team;
  /** On-step status instead of the default 7s stun (e.g. a burn/poison rider).
   *  Absent = the Hunter's plain stun, byte-identical to the pre-rider build. */
  rider?: ShotRider;
  /** uid to credit the rider's DoT to (so a burn trap's ticks feed the boss's
   *  kill count). Absent = "trap" sentinel (the Hunter never needs the credit). */
  sourceUid?: string;
}

/** A transient boss-floor callout. On a boss floor the WaveController telegraphs
 *  the rare catalyst and the boss with a flashing banner; the HUD reads this off
 *  the snapshot. `ticks` counts down (cleared at 0), so it lingers briefly as the
 *  unit walks in. Null on every non-boss floor / in the Arena. */
export interface WaveBanner {
  /** "rare"/"boss" telegraph an incoming unit; "wave" announces a new Endless
   *  wave starting (name carries the headline, e.g. "Wave 7"). */
  kind: "rare" | "boss" | "wave";
  /** Display name of the incoming unit (e.g. "Lich", "Abomination"). */
  name: string;
  /** Display ticks remaining. */
  ticks: number;
  /** The fight goes on under it: nobody falls back into line for this one. */
  quiet?: true;
  /** Further down the screen: what is to be seen up there is worth seeing. */
  low?: true;
  /** Endless: what begins with this wave, in place of the usual line ("Hard from here on"). */
  news?: string;
  /** What he says to the warband. */
  says?: string;
}

export interface BattleSnapshot {
  tick: number;
  phase: MatchPhase;
  units: Unit[];
  projectiles: Projectile[];
  floatingTexts: FloatingText[];
  vfx: Vfx[];
  traps: Trap[];
  /** ticks remaining on the 2:00 match clock */
  clockTicks: number;
  /** Boss-floor telegraph banner, or null. */
  waveBanner: WaveBanner | null;
  /** A scene before the fight has something in the air (hooks/TalkScene). */
  staged?: true;
  /** Monsters still making their entrance (presentation reads `age`). Absent on
   *  snapshots that come from elsewhere (PVP). */
  arrivals?: Arrival[];
  /** The fire the dead have left, at a key that has it (engine/Twists): `t` ticks old. */
  fires?: { x: number; y: number; t: number; by: string }[];
}

/** How a dungeon monster comes into the arena (engine/Arrivals). */
export type EntranceKind =
  | "north"
  | "west"
  | "east"
  | "grave"
  | "puddle"
  | "squeeze"
  | "gather"
  | "bones"
  | "rite"
  | "leap"
  | "roar"
  | "charge"
  | "streak"
  | "wake"
  | "throne"
  | "prints"
  | "climb"
  | "over_edge"
  | "rift_sparks"
  | "two_fists"
  | "lava_pool"
  | "hell_portal"
  | "bat_cloud"
  | "fire_wall"
  | "blood_drop"
  | "tall_flame"
  /** The King's Hand: he has been standing there all along, and throws his cloak open. */
  | "cloaked"
  /** An imp out of the rift in the ninth seal. */
  | "out_of_rift"
  | "roll"
  | "sprout"
  | "grow"
  | "heart"
  | "weave"
  | "sparks"
  | "portal"
  | "shade"
  | "images"
  | "crash"
  | "chain"
  | "crate"
  | "scrap"
  | "core"
  | "melt"
  | "beam"
  | "smoke"
  | "pray"
  | "halves"
  | "arrows"
  | "storm"
  | "wail"
  | "glide"
  | "plunge"
  | "descend"
  | "rooftop"
  | "rope"
  | "kick"
  | "behind"
  | "retinue";

/** A monster on its way in: made, but not in the fight until `age` reaches
 *  `ticks`. Its `unit.pos` is where it will stand when it joins. */
export interface Arrival {
  unit: Unit;
  kind: EntranceKind;
  age: number;
  ticks: number;
  /** The last this-many ticks are the visible entrance; before that, nothing. */
  shown: number;
  /** The side it comes from, where the kind alone does not say. */
  from?: "n" | "w" | "e";
  /** Whoever called it stood here. */
  off?: Vec2;
}

/** Recorded inputs sufficient to replay a match deterministically. */
export interface DeploymentRecord {
  tick: number;
  team: Team;
  defId: string;
  pos: Vec2;
}

/** One player unit's deploy-time mark, carried between floors of a dungeon
 *  descent so the next floor can field the warband on the same spots (the
 *  march-in). An ORDERED list (not a map): deploy order fixes uid assignment,
 *  so it must be preserved, and a deck may run duplicate defIds. */
export interface FormationMark {
  defId: string;
  pos: Vec2;
}

export interface ReplayData {
  seed: number;
  deployments: DeploymentRecord[];
  playerDeck: string[];
  enemyDeck: string[];
  /** Endless mode: ordered boon-pick offer indices (the between-wave inputs).
   *  Absent/empty for Arena and Depths. */
  picks?: number[];
  /** Player unit levels by defId (a match input — re-simulation must bake the
   *  same stat multipliers). Absent = everything level 1. */
  unitLevels?: Record<string, number>;
  /** Player units promoted above the quality they were born with (a match input, like
   *  unitLevels). Absent = everybody as they were born. */
  unitQuality?: Readonly<Record<string, Quality>>;
  /** Player equipped items by defId (a match input, like unitLevels — the
   *  same loadouts must be resolved and baked on re-simulation). */
  itemLoadouts?: ItemLoadouts;
  /** Player slayer bonus table by enemy defId (a match input, like unitLevels
   *  — re-simulation must install the same damage multipliers). Absent/empty
   *  = identity. */
  slayerBonuses?: Record<string, number>;
  /** The player's resolved commander talents (a match input, like unitLevels —
   *  re-simulation must install the same teamMods folds). Absent = identity. */
  commanderMods?: CommanderMods;
  /** Commander spell casts (tick + spell) — a logged player input, like
   *  `deployments`. Absent/empty = no cast this match. */
  commanderCasts?: { tick: number; spell: SpellId }[];
  /** Taps on units held by a boss or standing in his marks (tick + uid): a logged
   *  player input too. Absent = not one that did anything. */
  taps?: { tick: number; uid: string }[];
  /** Who walks along, found on the way (a match input). Absent = nobody. */
  survivors?: string[];
  /** Who lay in wait in the room, or asked for this fight (data/rivals). */
  rival?: string;
  /** Somebody was fighting the rare one already (data/feuds). */
  feud?: true;
  /** What the player said to the Chained Giant's offer. */
  deals?: { tick: number; answer: "heal" | "blood" }[];
}
