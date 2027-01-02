import type { StatusEffectType, Unit, UnitDef } from "@/types";
import { FIELD_THIRD, FIELD_WIDTH } from "@/utils/constants";

// ============================================================================
// UNIT DATABASE
// Every stat lives here. The engine reads these — nothing is hardcoded in
// systems. Ranges that the spec describes relative to the field are resolved
// to pixels here so the data stays declarative.
//
// melee range = UNIT_RADIUS*2-ish contact distance (~70px center-to-center; side by side ~50: engine/Reach)
// ============================================================================

// melee range is the contact distance at which melee units stop and swing.
// With a 32px unit radius (64px body-to-body), 48 keeps them nearly touching.
export const MELEE = 48;

// Nothing holds a dungeon boss, a rare or the mimic (the user, 2026-12-27): no stun, slow,
// snare, silence, fear or sheep. A Taunt is no such thing, it only tells him whom to hit: a tank still tanks him.
// Burn, poison and curse hurt him as they hurt anybody.
const BOSS_WARDS: StatusEffectType[] = ["stun", "slow", "snare", "silence", "fear", "polymorph"];

// The rogue family (the user, 2026-12-30): not a move of theirs, it is how they are, from the first day on.
const SHADOWS = {
  name: "Slippery",
  text: "Starts every battle hidden, and dodges half of all blows.",
};

// The knights (the user, 2026-12-31: "Can't be pushed back by enemies", "when he's attacking and standing
// still"; 2027-01-01: "less push back not no push back at all"; on the move he gives way like anybody).
// What it covers: `holdsGround`, below.
const HONOUR = {
  name: "Stand Your Ground",
  text: "Enemies push it back only half as far while it attacks or stands still.",
  firm: true,
} as const;

export const UNITS: Record<string, UnitDef> = {
  ogre: {
    id: "ogre",
    name: "Ogre",
    rarity: "uncommon",
    role: "Tank Bruiser",
    hp: 250,
    damage: 15,
    attackSpeed: 2.0,
    moveSpeed: 42, // slow
    range: MELEE,
    ability: "crushing_slam",
    tendency: "big_game",
    color: "#6b8e3a",
    accent: "#c2410c",
  },
  orc: {
    id: "orc",
    name: "Orc",
    rarity: "uncommon",
    role: "Sustained Fighter",
    hp: 230,
    damage: 17,
    attackSpeed: 1.3,
    moveSpeed: 70,
    range: MELEE,
    ability: "charge",
    lifesteal: 0.4,
    color: "#557d4a",
    accent: "#22c55e",
  },
  archer: {
    id: "archer",
    name: "Archer",
    rarity: "uncommon",
    role: "Ranged DPS",
    hp: 120,
    damage: 12,
    attackSpeed: 0.85,
    moveSpeed: 78,
    range: FIELD_THIRD, // one-third battlefield width
    ability: "kiting_leap",
    color: "#a9763d",
    accent: "#facc15",
    basicShotRider: {
      move: "pinning_arrow",
      everyNthAttack: 4,
      rider: { effectType: "slow", durationSec: 2, magnitude: 0.4, color: "#e0704a" },
    },
  },
  ranger: {
    id: "ranger",
    name: "Ranger",
    rarity: "uncommon",
    role: "Volley Ranger",
    hp: 110,
    damage: 11,
    attackSpeed: 1.0,
    moveSpeed: 76,
    range: FIELD_THIRD, // one-third battlefield width, like the Archer
    ability: "multishot", // passive headline: Multishot (every 2nd shot → 3 arrows)
    color: "#39603a", // deep-cowl forest green (2026-07-05 sprite pick B)
    accent: "#fcd34d",
  },
  knight: {
    id: "knight",
    name: "Knight",
    rarity: "uncommon",
    role: "Tank",
    hp: 230, // (200 until 2026-12-31: whoever stands his ground is hit more often; see NOTES, Stand Your Ground)
    damage: 18,
    attackSpeed: 2.0,
    moveSpeed: 60,
    range: MELEE,
    ability: "taunt_roar",
    tendency: "bodyguard",
    nature: HONOUR,
    color: "#9aa3ad",
    accent: "#e2e8f0",
  },
  warrior: {
    id: "warrior",
    name: "Warrior",
    rarity: "uncommon",
    role: "Whirlwind Bruiser",
    hp: 250,
    damage: 10,
    attackSpeed: 1.4,
    moveSpeed: 58,
    range: MELEE,
    ability: "whirlwind", // passive: melee swing becomes an AoE spin + bleed
    color: "#4b5563",
    accent: "#dc2626",
  },
  fire_mage: {
    id: "fire_mage",
    name: "Fire Mage",
    rarity: "uncommon",
    role: "Damage Over Time",
    hp: 115,
    damage: 20,
    attackSpeed: 2.6,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.3, // a bit more reach so it isn't caught in melee
    ability: "fireball",
    school: "magic",
    color: "#b91c1c",
    accent: "#fb923c",
    basicShotRider: {
      move: "kindling",
      everyNthAttack: 3,
      rider: {
        effectType: "burn",
        durationSec: 3,
        damagePerTick: 7,
        tickIntervalSec: 1,
        vfxKind: "burn_burst",
        color: "#fb923c",
      },
    },
  },
  ice_mage: {
    id: "ice_mage",
    name: "Ice Mage",
    rarity: "uncommon",
    role: "Control",
    hp: 90,
    damage: 20,
    attackSpeed: 2.4,
    moveSpeed: 60,
    range: FIELD_WIDTH * 0.32, // medium
    ability: "frost_blast",
    school: "magic",
    color: "#2563eb",
    accent: "#7dd3fc",
    basicShotRider: {
      move: "frostbite",
      everyNthAttack: 2,
      rider: {
        effectType: "stun",
        durationSec: 2,
        vfxKind: "frost",
        color: "#bae6fd",
      },
    },
  },
  electric_mage: {
    id: "electric_mage",
    name: "Electric Mage",
    rarity: "uncommon",
    role: "Chain Burst",
    hp: 100,
    damage: 16,
    attackSpeed: 2.4,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.32, // medium
    ability: "chain_lightning",
    school: "magic",
    color: "#4338ca", // indigo robe
    accent: "#fde047", // electric yellow
  },
  arcane_mage: {
    id: "arcane_mage",
    name: "Arcane Mage",
    rarity: "uncommon",
    role: "Arcane Artillery",
    hp: 100,
    damage: 9, // light basic shot; the burst comes from the Arcane Barrage active
    attackSpeed: 1.2, // basic-attack cadence
    moveSpeed: 64,
    range: FIELD_WIDTH * 0.33, // medium-long
    ability: "arcane_barrage",
    school: "magic",
    color: "#6d28d9",
    accent: "#c084fc",
  },
  mage: {
    id: "mage",
    name: "Mage",
    rarity: "uncommon",
    role: "Crowd Control",
    hp: 90,
    damage: 10,
    attackSpeed: 1.6,
    moveSpeed: 60,
    range: FIELD_WIDTH * 0.3, // medium-long ranged
    ability: "polymorph",
    school: "magic",
    color: "#cbd5e1", // pale grey robe — set apart from the colored mages
    accent: "#c4b5fd", // soft lavender orb
  },
  assassin: {
    id: "assassin",
    name: "Assassin",
    rarity: "uncommon",
    role: "Burst / Backline",
    hp: 85,
    damage: 22,
    attackSpeed: 0.8, // very fast
    moveSpeed: 105, // fastest in the game — rushes
    range: MELEE,
    ability: "ambush",
    tendency: "backline_stalker",
    nature: SHADOWS,
    color: "#4b2e6b",
    accent: "#c084fc",
  },
  rogue: {
    id: "rogue",
    name: "Rogue",
    rarity: "uncommon",
    role: "Stealth Skirmisher",
    hp: 95,
    damage: 13,
    attackSpeed: 0.85, // fast
    moveSpeed: 98, // quick flanker (just under the Assassin)
    range: MELEE,
    ability: "venom",
    tendency: "backline_stalker",
    nature: SHADOWS,
    color: "#1e3a2f", // dark poison-green cloak
    accent: "#84cc16", // venom lime
  },
  trickster: {
    id: "trickster",
    name: "Trickster",
    rarity: "uncommon",
    role: "Anti-Caster Disruptor",
    hp: 100,
    damage: 16,
    attackSpeed: 0.9,
    moveSpeed: 95,
    range: MELEE,
    ability: "shadow_step",
    tendency: "spellwrath",
    nature: SHADOWS,
    color: "#241b33", // shadowed violet
    accent: "#5eead4", // trickster teal shimmer
  },
  outlaw: {
    id: "outlaw",
    name: "Outlaw",
    rarity: "legendary",
    role: "Evasive Duelist",
    hp: 120,
    damage: 17,
    attackSpeed: 0.8, // fast
    moveSpeed: 102, // fastest legendary (just under the Assassin)
    range: MELEE,
    ability: "killing_spree",
    tendency: "lone_wolf", // answers to no one — starts its own fight
    nature: SHADOWS,
    color: "#2f2a33", // dusk-grey duster
    accent: "#e8b04b", // brass / gold trim
  },
  healer: {
    id: "healer",
    name: "Cleric",
    rarity: "uncommon",
    role: "Support / Healer",
    hp: 140,
    damage: 8,
    attackSpeed: 1.6,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.3, // medium, stays back
    ability: "mend",
    color: "#cbb26a",
    accent: "#fde68a",
  },
  summoner: {
    id: "summoner",
    name: "Druid",
    rarity: "legendary",
    role: "Summoner / Shapeshifter",
    hp: 130,
    damage: 12,
    attackSpeed: 1.8,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.28,
    ability: "summon_wolves",
    abilities: ["rejuvenation"], // a second active cast
    color: "#5c4326",
    accent: "#a3e635",
    traits: [
      {
        name: "Bear Form",
        description:
          "At 30% HP it transforms into a bear: a melee bruiser that takes 80% less damage for 5s, then normal toughness. One-way. It keeps summoning and Rejuvenating, and receives 50% more healing while a bear.",
      },
    ],
  },
  // Spirit wolf — summoned by the Druid, never in a deck. Small, fast, weak.
  wolf: {
    id: "wolf",
    name: "Spirit Wolf",
    rarity: "rare",
    role: "Summoned",
    hp: 55,
    damage: 9,
    attackSpeed: 1.0,
    moveSpeed: 95,
    range: MELEE,
    ability: "lifesteal", // passive, harmless filler
    tendency: "focus_fire", // the pack mobs the pack's prey
    color: "#6b7280",
    accent: "#a3e635",
  },
  hunter: {
    id: "hunter",
    name: "Hunter",
    rarity: "legendary",
    role: "Beastmaster Ranged",
    hp: 120,
    damage: 14,
    attackSpeed: 1.0,
    moveSpeed: 70,
    range: FIELD_WIDTH * 0.34, // long range
    ability: "mend_beast",
    abilities: ["scatter_trap"], // a second active
    tendency: "big_game",
    color: "#4d7c0f", // hunter green
    accent: "#d9a441", // tan leather
    traits: [
      {
        name: "Boar Companion",
        description:
          "Fights with a pet boar. When the Hunter is attacked, the boar charges the attacker and taunts it off the Hunter — even from across the field. If the boar falls, the Hunter calls a new one after {w8}s.",
      },
    ],
  },
  // Boar — the Hunter's pet, never in a deck. A sturdy melee guard.
  boar: {
    id: "boar",
    name: "Boar",
    rarity: "rare",
    role: "Summoned",
    hp: 140,
    damage: 14,
    attackSpeed: 1.2,
    moveSpeed: 85,
    range: MELEE,
    ability: "lifesteal", // passive, harmless filler
    tendency: "focus_fire", // piles onto the Hunter's mark when not bodyguarding
    color: "#6b4423", // boar brown
    accent: "#d6d3d1", // tusks
  },
  berserker: {
    id: "berserker",
    name: "Berserker",
    rarity: "uncommon",
    role: "Scaling Bruiser",
    hp: 160,
    damage: 14,
    attackSpeed: 1.3,
    moveSpeed: 80,
    range: MELEE,
    ability: "bloodrage",
    tendency: "executioner",
    color: "#7f1d1d",
    accent: "#ef4444",
  },
  necromancer: {
    id: "necromancer",
    name: "Necromancer",
    rarity: "legendary",
    role: "Controller / Summoner",
    hp: 100,
    damage: 14,
    attackSpeed: 2.0,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.32,
    ability: "curse", // signature active
    abilities: ["fear_aura"], // Terrify — its second active cast
    school: "magic",
    tendency: "faithbane", // the unholy snuffs the holy first
    color: "#3b2a52",
    accent: "#a78bfa",
    traits: [
      {
        name: "Raise Dead",
        description:
          "Raises two skeletons at once every 5s, one that fights up close and one with a bow. Up to three at a time.",
      },
    ],
  },
  // Skeleton — raised by the Necromancer, never in a deck. Weak, expendable body.
  warlock: {
    id: "warlock",
    name: "Warlock",
    rarity: "uncommon",
    role: "Pact Summoner",
    hp: 100,
    damage: 9,
    attackSpeed: 1.7,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.3, // medium, hangs back behind its imps
    ability: "summon_imps",
    school: "magic",
    color: "#2b1b1b", // charred black robe
    accent: "#ef4444", // ember red — eyes, pentagram, staff flame
    // No traits: the pact IS Summon Imp. Traits are for mechanics the ability text doesn't
    // already surface (cf. the Priest, whose two mechanics are both actives).
  },
  void_imp: {
    id: "void_imp",
    name: "Void Imp",
    rarity: "rare",
    role: "Summoned",
    hp: 40,
    damage: 7,
    attackSpeed: 1.3,
    moveSpeed: 76,
    range: FIELD_WIDTH * 0.26, // shorter reach than its master
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#601414", // emberheart — dark maroon body, where the Sealed Vault's
    accent: "#f97316", // imp is blue; orange coal-flame in its hand
  },
  // The Mage's helper from Rare on (kits/mage): a ghost of our own Ranger, drawn from
  // his strips in the Mage's violet. Half his health and half his blow, of which
  // it keeps CALLED_LIFE of the health like everybody who is called (engine/Called).
  visage_ranger: {
    id: "visage_ranger",
    name: "Visage of a Ranger",
    rarity: "rare",
    role: "Summoned",
    hp: 55,
    damage: 6,
    attackSpeed: 1.0,
    moveSpeed: 76,
    range: FIELD_THIRD,
    ability: "multishot",
    school: "magic",
    color: "#7c3aed",
    accent: "#c4b5fd",
  },
  // …from Epic on a ghost of our Knight as well, and at Legendary one of our Cleric: a third
  // of the health and the blow of each, of the shield and of the Mend (their own kits). At half,
  // like the Ranger's, he won 94 rooms in 100 with the Knight's (2026-12-30).
  visage_knight: {
    id: "visage_knight",
    name: "Visage of a Knight",
    rarity: "epic",
    role: "Summoned",
    hp: 77,
    damage: 6,
    attackSpeed: 2.0,
    moveSpeed: 60,
    range: MELEE,
    ability: "taunt_roar",
    school: "magic",
    nature: HONOUR,
    color: "#7c3aed",
    accent: "#c4b5fd",
  },
  visage_cleric: {
    id: "visage_cleric",
    name: "Visage of a Cleric",
    rarity: "legendary",
    role: "Summoned",
    hp: 46,
    damage: 3,
    attackSpeed: 1.6,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.3,
    ability: "mend",
    school: "magic",
    color: "#7c3aed",
    accent: "#c4b5fd",
  },
  // What the Trickster leaves behind (kits/trickster): its shadow, stood up, and shadows of itself.
  shadow_demon: {
    id: "shadow_demon",
    name: "Shadow Demon",
    rarity: "epic",
    role: "Summoned",
    hp: 60,
    damage: 0,
    attackSpeed: 99,
    moveSpeed: 0,
    range: 0,
    ability: "decoy",
    immovable: true,
    color: "#38195d",
    accent: "#5eead4",
  },
  shadow_clone: {
    id: "shadow_clone",
    name: "Shadow Clone",
    rarity: "legendary",
    role: "Summoned",
    hp: 26,
    damage: 5,
    attackSpeed: 1.2,
    moveSpeed: 80,
    range: MELEE,
    ability: "shadow_clones",
    color: "#312e81",
    accent: "#818cf8",
  },
  // The Necromancer's second (the user, 2027-01-01). Deliberately its OWN def, like the
  // Warlock's imps: the Bonefields' "skeleton_archer" is a monster like any other (sheep,
  // bounties, the Compendium), this is a summon. It wears that one's pictures (DRAWN_AS).
  raised_archer: {
    id: "raised_archer",
    name: "Skeleton Archer",
    rarity: "rare",
    role: "Summoned",
    hp: 40,
    damage: 9,
    attackSpeed: 1.3,
    moveSpeed: 70,
    range: FIELD_WIDTH * 0.32,
    ability: "lifesteal", // passive filler — never casts
    tags: ["undead", "skeleton"],
    color: "#d8d2c2",
    accent: "#9bd0ff",
  },
  skeleton: {
    id: "skeleton",
    name: "Skeleton",
    rarity: "rare",
    role: "Summoned",
    hp: 45,
    damage: 8,
    attackSpeed: 1.1,
    moveSpeed: 72,
    range: MELEE,
    ability: "lifesteal", // passive filler
    tags: ["undead", "skeleton"],
    color: "#d6d3d1",
    accent: "#a78bfa",
  },
  slime: {
    id: "slime",
    name: "Slime",
    rarity: "legendary",
    role: "Splitter / Swarm",
    hp: 220,
    damage: 14,
    attackSpeed: 1.5,
    moveSpeed: 54,
    range: MELEE,
    ability: "slime_split",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    traits: [
      {
        name: "Swallow",
        description:
          "It throws itself at whoever is closest and shuts over them. In its belly acid eats at them. Tap them fast, or hurt it enough, and it spits them out.",
      },
      {
        name: "Big Bounce",
        description:
          "It squashes flat and leaps three times. A shadow on the floor shows where each one lands.",
      },
      {
        name: "Pull Together",
        description:
          "It calls its small slimes home. Each one that gets there heals it and makes it bigger for good. Cut them down on the way.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs it, or pushes it back.",
      },
    ],
    battleScale: 1.8, // the rare of its dungeon: over everybody but the boss
    color: "#16a34a",
    accent: "#86efac",
  },
  slime_knight: {
    id: "slime_knight",
    name: "Slime Knight",
    rarity: "legendary",
    role: "Undying Bruiser",
    hp: 230,
    damage: 16,
    attackSpeed: 1.7,
    moveSpeed: 55,
    range: MELEE,
    ability: "gelatinous_guard",
    abilities: ["divide_reconvene"],
    nature: HONOUR,
    color: "#2b9d54",
    accent: "#a7f3c0",
    traits: [
      {
        name: "Caustic Aura",
        description:
          "Its acid body constantly dissolves every enemy nearby — {r30}% of its damage per second. Skeletons fare far worse: each pulse melts 90% of their remaining bones, and any enemy skeleton that falls inside the aura is slurped into its body, restoring {h20} health.",
      },
    ],
  },
  mystic_archer: {
    id: "mystic_archer",
    name: "Mystic Archer",
    rarity: "legendary",
    role: "Light / Dark Ranged",
    hp: 110,
    damage: 13,
    attackSpeed: 1.0,
    moveSpeed: 72,
    range: FIELD_WIDTH * 0.34,
    ability: "momentum",
    school: "magic",
    color: "#7c3aed",
    accent: "#fcd34d",
    traits: [
      {
        name: "Light Form",
        description:
          "Single-target. Arrows mark one enemy with Light; at 3 marks it detonates for burst damage and the Archer shifts to Dark.",
      },
      {
        name: "Dark Form",
        description:
          "Area. Arrows chain to all nearby foes, marking each with Dark; 3 marks on any of them detonates and shifts the Archer back to Light.",
      },
    ],
  },
  aegis_knight: {
    id: "aegis_knight",
    name: "Aegis Knight",
    rarity: "legendary",
    role: "Anti-Magic Bulwark",
    hp: 230,
    damage: 14,
    attackSpeed: 1.7,
    moveSpeed: 52,
    range: MELEE,
    ability: "aegis",
    tendency: "spellwrath",
    nature: HONOUR,
    color: "#5b6b8a",
    accent: "#7dd3fc",
    wardedAgainst: ["burn", "slow", "poison"],
    traits: [
      {
        name: "Backlash",
        description:
          "When its shield fills with absorbed magic, its next swing releases it as an area burst.",
      },
      {
        name: "Warded",
        description: "Immune to Burn, Slow, and Poison.",
      },
    ],
  },
  holy_knight: {
    id: "holy_knight",
    name: "Holy Knight",
    rarity: "uncommon",
    role: "Support Bulwark",
    hp: 200,
    damage: 14,
    attackSpeed: 1.8,
    moveSpeed: 55,
    range: MELEE,
    ability: "blessing",
    tendency: "bodyguard",
    nature: HONOUR,
    color: "#c9a227",
    accent: "#fff4c2",
  },
  priest: {
    id: "priest",
    name: "Priest",
    rarity: "uncommon",
    role: "Support / Healer",
    hp: 125,
    damage: 8,
    attackSpeed: 1.6,
    moveSpeed: 58,
    range: FIELD_WIDTH * 0.3, // medium, stays back
    ability: "flash_heal",
    school: "magic", // holy — its smite counts as magic damage
    color: "#e6dfc4",
    accent: "#ffe08a",
  },
  seraph: {
    id: "seraph",
    name: "Seraph",
    rarity: "legendary",
    role: "Support / Raid Healer",
    hp: 130, // squishy backline capstone healer, a hair above the Priest
    damage: 7, // token attack — it heals, it doesn't fight
    attackSpeed: 1.6,
    moveSpeed: 56, // hangs back
    range: FIELD_WIDTH * 0.3, // medium, like the Priest
    ability: "divine_light", // 1.5s cast: team-wide 100 heal + renewing HoT
    abilities: ["sanctuary", "resurrection"], // team bubble + once-per-battle rez
    school: "magic", // radiant / holy
    color: "#f4ecd6", // pale ivory
    accent: "#ffd76a", // radiant gold
  },
  engineer: {
    id: "engineer",
    name: "Engineer",
    rarity: "legendary",
    role: "Fortifier",
    hp: 175,
    damage: 12,
    attackSpeed: 1.6,
    moveSpeed: 52, // slow dwarf, hangs mid-line
    range: FIELD_WIDTH * 0.22, // short-range
    ability: "deploy_turret",
    color: "#8a6a3d", // dwarven brass
    accent: "#f59e0b", // amber spark
    traits: [
      {
        name: "Field Repairs",
        description:
          "Every 2s, repairs itself and nearby turrets for {h8} HP, keeping its emplacements alive.",
      },
      {
        name: "Turret",
        description:
          "Its turrets are ranged constructs ({h53} HP) that roll along with the fight until destroyed. Up to three at a time.",
      },
    ],
  },
  // Turret — built by the Engineer, never in a deck. A ranged emplacement;
  // destructible. Stationary as the Ancient Automaton builds it; the Engineer's roll (his kit).
  turret: {
    id: "turret",
    name: "Turret",
    rarity: "rare",
    role: "Construct",
    hp: 70,
    damage: 10,
    attackSpeed: 1.2,
    moveSpeed: 0, // stationary
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    color: "#8a6a3d",
    accent: "#f59e0b",
  },
  // -------------------------------------------------------------------------
  // The Depths — PvE monsters (never in a deck; spawned by the WaveController).
  // Fodder tier, floors 1–5. Stat band ≈ Skeleton 45hp/8dmg … Boar 140hp,
  // except the Bloater, which is the tier's boss.
  // -------------------------------------------------------------------------
  giant_rat: {
    id: "giant_rat",
    name: "Giant Rat",
    rarity: "rare",
    role: "Swarming Vermin",
    hp: 30,
    damage: 5,
    attackSpeed: 0.65, // frantic nibbling
    moveSpeed: 105, // fastest thing in the dungeon
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#6d5c4d", // mangy brown-grey
    accent: "#f4a8a8", // pink ears/tail
  },
  zombie_shambler: {
    id: "zombie_shambler",
    name: "Zombie Shambler",
    rarity: "rare",
    role: "Shambling Dead",
    hp: 85,
    damage: 10,
    attackSpeed: 1.9, // slow, heavy bites
    moveSpeed: 32, // shambles
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tags: ["undead"],
    color: "#7a8f6a", // rot green
    accent: "#c9d1c0", // pallid flesh
    traits: [
      {
        name: "Numbing Bite",
        description:
          "Its bite numbs the victim — 30% slower movement and attacks for 2s.",
      },
    ],
  },
  bloater: {
    id: "bloater",
    name: "Bloater",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Bloated Horror",
    hp: 800, // rebalanced up from 380 — the winrate sweep had it folding to 4 units
    damage: 28,
    attackSpeed: 2.2,
    moveSpeed: 30, // lumbering
    range: MELEE,
    ability: "belly_flop", // and on Hard and Elite two more moves (kits/bloater)
    color: "#8a9a3b", // pus green
    accent: "#d4e157",
    wardedAgainst: BOSS_WARDS,
    traits: [
      {
        name: "Putrid Burst",
        description:
          "When it dies it ruptures — dealing 30 damage and poisoning every enemy nearby. Back away when it swells low.",
      },
      {
        name: "Sloughing Mass",
        description:
          "Each time it drops past a quarter of its health, a Bloatling sloughs off (up to 3). They rupture on death too.",
      },
      {
        name: "Feast",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half his life, he grabs one of his own Bloatlings, eats it, and heals by all the life it had left. Kill it in his hand before he swallows.",
      },
      {
        name: "Bursting",
        only: "Elite",
        description:
          "On Elite the killing blow only makes him swell. Three seconds later he bursts across half the room. Run clear.",
      },
      {
        name: "Too Big to Baa",
        description: "Far too massive to polymorph — no sheep holds this much. Nothing stuns, slows, roots, silences or scares him.",
      },
    ],
  },
  // Bloatling — sloughs off the Bloater as it's chipped down (Slime-style split).
  // Never in a deck; terminal (doesn't split further) but ruptures on death.
  bloatling: {
    id: "bloatling",
    name: "Bloatling",
    rarity: "rare",
    role: "Summoned",
    hp: 200, // ~25% of the parent, mirroring the Slime→Slimeling ratio
    damage: 14, // ~50% of the parent
    attackSpeed: 2.2,
    moveSpeed: 36, // less mass to lumber with
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#8a9a3b",
    accent: "#d4e157",
  },
  // -------------------------------------------------------------------------
  // The Bonefields — undead tier (the Necromancer's dungeon; see data/dungeons).
  // Gated behind Depths floor 5; its boss floor hosts the rare Lich fusion quest
  // (Fire Mage + Lich → Necromancer). Sprites recolor the skeleton / zombie /
  // brute bodies (the reskin pattern); the Lich reuses the Necromancer kit and
  // the Abomination has its own kit (Putrid Spew + Rot Aura).
  // -------------------------------------------------------------------------
  skeleton_archer: {
    id: "skeleton_archer",
    name: "Skeleton Archer",
    rarity: "rare",
    role: "Undead Ranged",
    hp: 40,
    damage: 9,
    attackSpeed: 1.3,
    moveSpeed: 70,
    range: FIELD_WIDTH * 0.32, // plain arrows, no rider
    ability: "lifesteal", // passive filler — never casts
    tags: ["undead", "skeleton"],
    color: "#d8d2c2", // bleached bone
    accent: "#9bd0ff", // cold blue fletching
  },
  ghoul: {
    id: "ghoul",
    name: "Ghoul",
    rarity: "rare",
    role: "Ravenous Dead",
    hp: 70,
    damage: 12,
    attackSpeed: 1.0,
    moveSpeed: 95, // lunges — far faster than a shambler
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tags: ["undead"],
    color: "#8a9b7a", // grave-rot grey-green
    accent: "#e0c48a", // jaundiced claws
  },
  bonecaller: {
    id: "bonecaller",
    name: "Bonecaller",
    rarity: "epic",
    role: "Undead Summoner",
    hp: 95,
    damage: 8,
    attackSpeed: 1.9,
    moveSpeed: 50, // hangs back and raises the dead
    range: FIELD_WIDTH * 0.28,
    ability: "lifesteal", // Raise Dead is a passive (kit onTick), not a cast
    school: "magic",
    tags: ["undead"],
    color: "#4b3f6b", // violet grave-robes
    accent: "#c4b5fd",
    traits: [
      {
        name: "Raise Dead",
        description:
          "Every 5s it claws a fresh skeleton up from the ground to fight for it, up to the battlefield's summon cap.",
      },
    ],
  },
  // Abomination — the Bonefields boss. A hulking stitched-together corpse: huge
  // HP, a poison-belching Putrid Spew, and a festering Rot Aura (kits/abomination).
  abomination: {
    id: "abomination",
    name: "Abomination",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Undead Horror",
    hp: 900,
    damage: 30,
    attackSpeed: 2.2,
    moveSpeed: 30, // lumbering
    range: MELEE,
    ability: "putrid_spew",
    abilities: ["hook_and_drag"], // and on Hard and Elite two more moves (kits/abomination)
    wardedAgainst: BOSS_WARDS,
    tags: ["undead"],
    color: "#6f7a58", // grey-green stitched flesh
    accent: "#b7c48a",
    traits: [
      {
        name: "Rot Aura",
        description:
          "The reek around it festers — anything in melee reach is poisoned every 2s.",
      },
      {
        name: "Fresh Parts",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half its life, it tears an arm off anyone who falls near it and sews it on: it heals and hits harder for good, up to twice. Don't fall near it.",
      },
      {
        name: "Comes Apart",
        only: "Elite",
        description:
          "On Elite the killing blow only bursts it to pieces. That throws everyone near it back, and the pieces crawl together again. Each one that gets there gives it life. Kill all four and it stays down.",
      },
      {
        name: "Mindless",
        description: "Too mindless to fear and too massive to polymorph. Nothing stuns, slows, roots or silences it.",
      },
    ],
  },
  // Lich — the rare Bonefields catalyst (the fusion quest's spawn). A deathless
  // lord that curses, terrifies, and raises the dead (reuses the Necromancer
  // kit). Fell it with a Fire Mage fielded to earn the Necromancer.
  lich: {
    id: "lich",
    name: "Lich",
    rarity: "legendary",
    role: "Deathless Lord",
    hp: 300,
    damage: 14,
    attackSpeed: 2.0,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.32,
    ability: "curse", // signature single-target DoT
    abilities: ["fear_aura"], // Terrify — its AoE second cast
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    tags: ["undead"],
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#2a2140", // black-violet bone
    accent: "#a78bfa",
    traits: [
      {
        name: "Raise Dead",
        description: "Every 5s it raises a skeleton to bolster its host.",
      },
      {
        name: "Curse",
        description: "Lays a heavy decaying curse on a single foe.",
      },
      {
        name: "Terrify",
        description: "Wails to send nearby enemies fleeing in fear.",
      },
      {
        name: "Ring of the Dead",
        description:
          "He snares the whole warband, and five skeletons rise in a circle round it. Tap your units loose.",
      },
      {
        name: "Grave Hands",
        description:
          "Circles light up on the floor, and dead hands hold whoever is still standing in one. Tap them loose.",
      },
      {
        name: "Soul Jar",
        description:
          "Once, he falls and hides his soul in a jar on the floor. Smash it in time, or he stands up again with a third of his life.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // -------------------------------------------------------------------------
  // The Wilds — feral beast tier (the Hunter's dungeon; see data/dungeons).
  // Gated behind Depths floor 5; its boss floor hosts the rare Apex Beast fusion
  // quest (Archer + Apex Beast → Hunter). Sprites reuse the wolf / boar / bear
  // draws; the boss and the Apex Beast each have their own kit (direAlpha / apexBeast).
  // -------------------------------------------------------------------------
  dire_wolf: {
    id: "dire_wolf",
    name: "Dire Wolf",
    rarity: "rare",
    role: "Pack Hunter",
    hp: 55,
    damage: 11,
    attackSpeed: 1.0,
    moveSpeed: 100, // runs the field down
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tendency: "focus_fire", // the pack mobs the pack's prey
    color: "#5b6470", // slate-grey pelt
    accent: "#c7ccd4",
  },
  razorback: {
    id: "razorback",
    name: "Razorback",
    rarity: "rare",
    role: "Charging Brute",
    hp: 150,
    damage: 16,
    attackSpeed: 1.6,
    moveSpeed: 70,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tendency: "focus_fire", // runs with the dire wolves' hunt
    color: "#5a3f2c", // bristly brown hide
    accent: "#d9c2a3", // tusks
  },
  grizzly: {
    id: "grizzly",
    name: "Grizzly",
    rarity: "rare",
    role: "Woodland Bruiser",
    hp: 110,
    damage: 15,
    attackSpeed: 1.5,
    moveSpeed: 60,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#7a5a34", // brown bear
    accent: "#e8d3ad",
  },
  // Dire Alpha — the Wilds boss. A pack leader that howls in wolves and fears
  // the line as it's wounded, and bleeds its prey (kits/direAlpha).
  dire_alpha: {
    id: "dire_alpha",
    name: "Dire Alpha",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Pack Alpha",
    hp: 850,
    damage: 26,
    attackSpeed: 1.3,
    moveSpeed: 78, // fast for its size
    range: MELEE,
    ability: "in_his_jaws",
    abilities: ["call_of_the_wild"], // and on Hard and Elite two more moves (kits/direAlpha)
    wardedAgainst: BOSS_WARDS,
    color: "#3f4550", // near-black dire pelt
    accent: "#ef4444", // blood-red eyes
    traits: [
      {
        name: "Savage Bite",
        description:
          "Every third strike tears a bleeding wound that festers over time.",
      },
      {
        name: "Into the Dark",
        description:
          "At half his life the dark creeps in from the walls and he slips into it. Two wolves come out. Then he charges across the room, twice, from different sides. Each lane lights up red before he comes: tap whoever stands in it and they leap clear.",
      },
      {
        name: "Too Fast to See",
        only: "Elite",
        description:
          "On Elite, at a third of his life, he tears from wall to wall as nothing but a streak. Nothing can touch him, and his claws do terrible damage to anyone on the red lines. Tap them out of there.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // Apex Beast — the rare Wilds catalyst (the fusion quest's spawn). A colossal
  // bear that opens with a stunning Pounce and frenzies faster per kill
  // (kits/apexBeast). Fell it with an Archer fielded to earn the Hunter.
  apex_beast: {
    id: "apex_beast",
    name: "Apex Beast",
    rarity: "legendary",
    role: "Great Predator",
    hp: 320,
    damage: 20,
    attackSpeed: 1.7,
    moveSpeed: 66,
    range: MELEE,
    ability: "apex_predator",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    traits: [
      {
        name: "Blood Rage",
        description:
          "At half life its eyes burn red. For a few seconds it hits twice as fast and takes less damage.",
      },
      {
        name: "Quake",
        description:
          "It rears up and slams the floor. Everybody in the circle is thrown back and dazed. Tap them awake.",
      },
      {
        name: "Three Swipes",
        description:
          "Left, right, then straight ahead. Each lights up before it comes.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs it, or pushes it back.",
      },
    ],
    battleScale: 1.27, // the rare of its dungeon: over everybody but the boss
    color: "#6b4a2a", // great brown bear
    accent: "#f5e0b8",
  },
  // -------------------------------------------------------------------------
  // The Sealed Vault — arcane tier (the Aegis Knight's dungeon; see data/dungeons).
  // Gated behind Depths floor 5; its whole horde is `school: "magic"`, so the
  // Aegis Knight's magic soak is the answer. Boss floor hosts the rare Archmage
  // fusion quest (Knight + Archmage → Aegis Knight). Casters reuse the mage
  // draws; the Archmage reuses the Arcane Mage kit; the Rune Golem has its own
  // Runic Plating phase-fight kit; the Wisp gets a new orb sprite.
  // -------------------------------------------------------------------------
  arcane_wisp: {
    id: "arcane_wisp",
    name: "Arcane Wisp",
    rarity: "rare",
    role: "Loosed Magic",
    hp: 30,
    damage: 10,
    attackSpeed: 1.2,
    moveSpeed: 82, // drifts fast
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#7c5cff", // violet mote
    accent: "#c4b5fd",
  },
  imp: {
    id: "imp",
    name: "Imp",
    rarity: "rare",
    role: "Arcane Vermin",
    hp: 48,
    damage: 11,
    attackSpeed: 1.1,
    moveSpeed: 76,
    range: FIELD_WIDTH * 0.28,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#2563eb", // cold blue, against the Warlock's red one
    accent: "#38bdf8", // and blue fire
  },
  cultist: {
    id: "cultist",
    name: "Vault Cultist",
    rarity: "rare",
    role: "Arcane Caster",
    hp: 75,
    damage: 9,
    attackSpeed: 1.6,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#3b2a52", // dark robe
    accent: "#a78bfa",
  },
  // Rune Golem — the Sealed Vault boss. A warded construct whose Runic Plating
  // starts at 60% damage reduction and sheds a plate (with a stunning Shatter
  // Pulse) each time its HP crosses 75/50/25% — a wall that turns threat
  // (kits/runeGolem).
  rune_golem: {
    id: "rune_golem",
    name: "Rune Golem",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Warded Construct",
    hp: 750,
    damage: 24,
    attackSpeed: 1.8,
    moveSpeed: 34, // lumbering
    range: MELEE,
    ability: "rune_slam", // and his plates, and on Hard and Elite two more moves (kits/runeGolem)
    wardedAgainst: BOSS_WARDS,
    color: "#4a5568", // rune-carved stone
    accent: "#38bdf8", // glowing glyphs
    traits: [
      {
        name: "Runic Plating",
        description:
          "Three plates of stone keep 60% of every blow off him. At 75, 50 and 25% of his life one of them cracks, glows and bursts, and stuns whoever still stands close. With each one gone he is easier to hurt, and quicker.",
      },
      {
        name: "Shifting Ward",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half his life, his runes turn magic aside while they glow blue, and weapons while they glow orange. They change every five seconds, so bring both.",
      },
      {
        name: "Reforge",
        only: "Elite",
        description:
          "On Elite the pieces of a broken plate lie on the floor. After a few seconds he calls them back and is armoured again, unless your warband smashes them first.",
      },
      {
        name: "Too Big to Baa",
        description: "Far too massive to polymorph — no sheep holds this much. Nothing stuns, slows, roots, silences or scares him.",
      },
    ],
  },
  // Archmage — the rare Sealed Vault catalyst AND a playable legendary. Its
  // Grand Grimoire casts a random spell drawn from every mage's book (see
  // kits/archMage.ts); Blink keeps it slippery. Fell it with a Knight fielded
  // and BOTH the Aegis Knight and the Archmage himself become buyable.
  archmage: {
    id: "archmage",
    name: "Archmage",
    rarity: "legendary",
    role: "Master of the Arcane",
    hp: 280,
    damage: 16,
    attackSpeed: 2.0,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.34,
    ability: "grand_grimoire",
    school: "magic",
    wardedAgainst: ["polymorph"],
    rareWards: BOSS_WARDS, // (the player's own is held like anybody, and pushed: standsFirm)
    color: "#1e3a8a", // deep arcane blue
    accent: "#fcd34d", // gold filigree
    traits: [
      {
        name: "Blink",
        description: "Teleports away the instant a melee attacker closes in.",
      },
      {
        name: "Above the Flock",
        description: "Too versed in transmutation to be polymorphed.",
      },
    ],
  },
  // Mirror Image — the Archmage's illusion double (Grand Grimoire roll). A
  // fragile copy that basic-attacks until it dissolves (~8s lifespan, driven
  // by its kit); never casts. Summon-only: sheep the master, not the mirage.
  mirror_image: {
    id: "mirror_image",
    name: "Mirror Image",
    rarity: "rare",
    role: "Summoned Illusion",
    hp: 60,
    damage: 9,
    attackSpeed: 2.0,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.34,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#1e3a8a",
    accent: "#93c5fd", // paler arcane shimmer than the real one's gold
  },
  // -------------------------------------------------------------------------
  // The Overgrowth — nature tier (the Druid's dungeon; see data/dungeons).
  // Gated behind Depths floor 5; boss floor hosts the rare Wildheart fusion quest
  // (Cleric + Wildheart → Druid). Dryads reuse the Cleric kit (Mend); the Elder
  // Treant and the Wildheart each have their own kit (elderTreant / wildheart);
  // new plant sprites (drawTreant / drawSporePod) + a mossy-boar reskin.
  // -------------------------------------------------------------------------
  thornbeast: {
    id: "thornbeast",
    name: "Thornbeast",
    rarity: "rare",
    role: "Bramble Charger",
    hp: 90,
    damage: 13,
    attackSpeed: 1.4,
    moveSpeed: 65,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#3f6b2f", // mossy green hide
    accent: "#8fae52", // thorns
  },
  spore_pod: {
    id: "spore_pod",
    name: "Spore Pod",
    rarity: "rare",
    role: "Rooted Bloom",
    hp: 130,
    damage: 9,
    attackSpeed: 2.0,
    moveSpeed: 24, // barely creeps
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#6b7f3a", // fungal cap
    accent: "#d9f99d", // spores
    traits: [
      {
        name: "Rooted",
        description: "A slow, swollen bloom that soaks hits at the front of the grove.",
      },
    ],
  },
  dryad: {
    id: "dryad",
    name: "Dryad",
    rarity: "epic",
    role: "Grove Healer",
    hp: 85,
    damage: 8,
    attackSpeed: 1.8,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.3,
    ability: "mend", // Cleric kit — heals the most-wounded ally in range
    color: "#2f6b4a", // deep leaf-green
    accent: "#bbf7d0",
    traits: [
      {
        name: "Mend",
        description: "Channels nature's vigor to heal the most-wounded creature nearby.",
      },
    ],
  },
  // Elder Treant — the Overgrowth boss. An ancient walking tree: colossal HP, a
  // Root Cage for whoever is nearest, and a burning-stops-it Regrowth
  // (kits/elderTreant).
  elder_treant: {
    id: "elder_treant",
    name: "Elder Treant",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Ancient Guardian",
    hp: 1000,
    damage: 26,
    attackSpeed: 2.0,
    moveSpeed: 28, // ponderous
    range: MELEE,
    ability: "root_cage", // and on Hard and Elite two more moves (kits/elderTreant)
    wardedAgainst: BOSS_WARDS,
    color: "#5b4327", // bark brown
    accent: "#4d7c0f", // canopy green
    traits: [
      {
        name: "Regrowth",
        description:
          "Below 60% HP it knits itself back together — unless it is burning, which sears the wound shut and stops the regrowth cold.",
      },
      {
        name: "Saplings",
        only: "Hard",
        description:
          "Once he is hurt (on Normal at half his life), three saplings push up out of the floor and pump life into him through their roots. Cut them down. Fire bites them twice as hard.",
      },
      {
        name: "The Forest Closes In",
        only: "Elite",
        description:
          "On Elite, at a third of his life, brambles creep in from all four walls, step by step, until only a small clearing round him is left. They tear up anyone they catch, and choke his own saplings.",
      },
      {
        name: "Too Big to Baa",
        description: "Far too massive to polymorph — no sheep holds this much. Nothing stuns, slows, roots, silences or scares him.",
      },
    ],
  },
  // Wildheart — the rare Overgrowth catalyst (the fusion quest's spawn). The
  // grove's beating heart, a treant-spirit that pulses healing, thorns melee
  // attackers, and buds dryads when it dies (kits/wildheart). Fell it with a Cleric fielded to
  // earn the Druid.
  wildheart: {
    id: "wildheart",
    name: "Wildheart",
    rarity: "legendary",
    role: "Heart of the Grove",
    hp: 300,
    damage: 18,
    attackSpeed: 1.7,
    moveSpeed: 40,
    range: MELEE,
    ability: "verdant_pulse",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#6b5327", // radiant heartwood
    accent: "#facc15", // golden sap-glow
    traits: [
      {
        name: "Thorned Hide",
        description:
          "Anything that strikes it from melee reach is torn by thorns in return.",
      },
      {
        name: "Final Bloom",
        description: "When it falls, two dryads bud from the corpse.",
      },
      {
        name: "Open Heart",
        description:
          "Its chest opens. It heals fast and takes half damage while it stands there.",
      },
      {
        name: "Bramble Wave",
        description:
          "A wall of thorns rolls down the whole floor, with one gap in it.",
      },
      {
        name: "Sapping Roots",
        description:
          "Roots drink from two of your units and heal it, until you tap them loose or it is hurt enough to let go.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs it, or pushes it back.",
      },
    ],
  },
  // -------------------------------------------------------------------------
  // The Eclipse Spire — celestial light/dark tier (the Mystic Archer's dungeon;
  // see data/dungeons). Gated behind Depths floor 5; boss floor hosts the rare
  // Eclipse Herald fusion quest (Mage + Herald → Mystic Archer). All school
  // magic. Sprites reuse the wisp / assassin / mage / mystic-archer draws (light
  // & dark tints); the Warden reuses the Mystic Archer kit and the Herald has
  // its own Duality kit (kits/eclipseHerald) — no new sprites.
  // -------------------------------------------------------------------------
  light_wisp: {
    id: "light_wisp",
    name: "Light Wisp",
    rarity: "rare",
    role: "Radiant Mote",
    hp: 32,
    damage: 11,
    attackSpeed: 1.1,
    moveSpeed: 82,
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#fcd34d", // radiant gold
    accent: "#fffbeb",
  },
  shadow_wraith: {
    id: "shadow_wraith",
    name: "Shadow Wraith",
    rarity: "rare",
    role: "Creeping Dark",
    hp: 55,
    damage: 13,
    attackSpeed: 1.0,
    moveSpeed: 92, // slips across the field
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#2a2140", // umbral shade
    accent: "#7c3aed",
  },
  eclipse_acolyte: {
    id: "eclipse_acolyte",
    name: "Eclipse Acolyte",
    rarity: "rare",
    role: "Twilight Caster",
    hp: 75,
    damage: 9,
    attackSpeed: 1.6,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#4c1d95", // twilight violet
    accent: "#c4b5fd",
  },
  // Eclipse Warden — the Spire boss. A celestial archer that shifts between Light
  // and Dark, marking and detonating its targets and ramping ever faster (reuses
  // the Mystic Archer kit).
  eclipse_warden: {
    id: "eclipse_warden",
    name: "Eclipse Warden",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    headroom: 114,
    rarity: "epic",
    role: "Warden of Dusk",
    hp: 680,
    damage: 20,
    attackSpeed: 1.2,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.34,
    ability: "three_arrows", // and on Hard and Elite two more moves (kits/eclipseWarden)
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    color: "#3730a3", // deep indigo
    accent: "#fcd34d",
    traits: [
      {
        name: "Light & Dark",
        description:
          "Its shots mark foes; at three marks they detonate and it flips form — Light single-target, Dark chaining wide.",
      },
      {
        name: "Momentum",
        description: "Every form shift makes it permanently faster.",
      },
      {
        name: "Eclipse",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half his life, the floor turns half gold, half violet. One half lights up and burns, then the other. Your units run across by themselves.",
      },
      {
        name: "Two Wardens",
        only: "Elite",
        description:
          "On Elite, once, at half his life, he comes apart into a golden and a violet Warden, each with a life of his own. When one falls, the other takes in his light: faster, and hits harder.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // The violet one of the Two Wardens, on Elite (kits/eclipseWarden): his numbers are
  // the Eclipse Warden's, and his life a share of it. Never in a deck.
  dusk_warden: {
    id: "dusk_warden",
    name: "Eclipse Warden",
    battleScale: 2.1,
    immovable: true,
    headroom: 114,
    rarity: "epic",
    role: "Summoned",
    hp: 200,
    damage: 13,
    attackSpeed: 1.2,
    moveSpeed: 55,
    range: FIELD_WIDTH * 0.34,
    ability: "three_arrows", // once both lights are in him
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    traits: [{ name: "The Violet Half", description: "Calls the eclipse. When the golden one falls, he takes in his light: faster, and hits harder." }],
    color: "#2e1065",
    accent: "#a78bfa",
  },
  // Eclipse Herald — the rare Spire catalyst (the fusion quest's spawn). A herald
  // of twin light that looses arcane volleys and blinks from melee (reuses the
  // Arcane Mage kit). Fell it with a Mage fielded to earn the Mystic Archer.
  eclipse_herald: {
    id: "eclipse_herald",
    name: "Eclipse Herald",
    rarity: "legendary",
    role: "Herald of Twin Light",
    hp: 280,
    damage: 16,
    attackSpeed: 2.0,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.34,
    ability: "umbral_veil",
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#0ea5e9", // dawn-blue
    accent: "#fde68a",
    traits: [
      {
        name: "Duality",
        description:
          "Every 6s it turns from Radiant (mending itself) to Umbral (+30% attack damage) and back.",
      },
      {
        name: "Sun and Moon",
        description:
          "A golden and a violet disc fly out along two lit lines, and come back.",
      },
      {
        name: "Trading Places",
        description:
          "Two of your units swap places, and are dazed. Tap them awake.",
      },
      {
        name: "Dark Moon",
        description:
          "A black moon hangs over him for a few seconds. While it does, nobody in your warband can be healed.",
      },
      {
        name: "Ring of Twilight",
        description:
          "Two rings roll out from him: the golden one burns, the violet one slows.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // -------------------------------------------------------------------------
  // The Deep Forge — construct tier (the Engineer's dungeon; see data/dungeons).
  // Gated behind Depths floor 5; boss floor hosts the rare Ancient Automaton
  // fusion quest (Ogre + Automaton → Engineer). Sprites reuse the turret / rat /
  // knight / brute draws (metal tints); the Forge Golem and the Ancient Automaton
  // each have their own kit (forgeGolem / ancientAutomaton) — no new sprites.
  // -------------------------------------------------------------------------
  clockwork_spider: {
    id: "clockwork_spider",
    name: "Clockwork Spider",
    rarity: "rare",
    role: "Skittering Construct",
    hp: 40,
    damage: 10,
    attackSpeed: 0.9,
    moveSpeed: 100, // scuttles fast
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#71717a", // gunmetal
    accent: "#fcd34d", // brass joints
  },
  sentry: {
    id: "sentry",
    name: "Forge Sentry",
    rarity: "rare",
    role: "Ranged Construct",
    hp: 60,
    damage: 12,
    attackSpeed: 1.4,
    moveSpeed: 45, // trundles slowly
    range: FIELD_WIDTH * 0.32,
    ability: "lifesteal", // passive filler — never casts
    color: "#8a6a3d", // dwarven brass
    accent: "#f59e0b", // amber spark
  },
  animated_armor: {
    id: "animated_armor",
    name: "Animated Armor",
    rarity: "rare",
    role: "Empty Suit",
    hp: 130,
    damage: 15,
    attackSpeed: 1.6,
    moveSpeed: 55,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#52525b", // dark steel
    accent: "#a1a1aa",
  },
  // Forge Golem — the Deep Forge boss. A colossal molten construct: huge HP,
  // a grate that breathes fire, and an Overheat that ignites its swings below
  // half HP (kits/forgeGolem).
  forge_golem: {
    id: "forge_golem",
    name: "Forge Golem",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    rarity: "epic",
    role: "Molten Colossus",
    hp: 900,
    damage: 28,
    attackSpeed: 2.0,
    moveSpeed: 30, // lumbering
    range: MELEE,
    ability: "furnace_breath", // and on Hard and Elite two more moves (kits/forgeGolem)
    wardedAgainst: BOSS_WARDS,
    feelsCold: true, // frost cools his meltdown, though it never slows him
    color: "#7c2d12", // fire-blackened iron
    accent: "#f97316", // molten glow
    traits: [
      {
        name: "Overheat",
        description:
          "Below 50% HP its core runs away with it: +40% attack speed, and its swings set the target alight.",
      },
      {
        name: "Molten Floor",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half his life, his fists crack vents open under your units, and the lava stays for the rest of the fight. The longer it takes, the less floor there is to stand on.",
      },
      {
        name: "Meltdown",
        only: "Elite",
        description:
          "On Elite, once, at half his life, he stands still and heats up. Every hit cools him a little and frost cools him a lot. Too slow, and he explodes across the whole room. In time, and he stands there cold and easier to hurt.",
      },
      {
        name: "Too Big to Baa",
        description: "Far too massive to polymorph — no sheep holds this much. Nothing stuns, slows, roots, silences or scares him.",
      },
    ],
  },
  // Ancient Automaton — the rare Deep Forge catalyst (the fusion quest's spawn).
  // A relic construct that redeploys turrets and hides behind a Fortress Core —
  // 40% damage reduction only while a turret still stands (kits/ancientAutomaton).
  // Wreck it with an Ogre fielded to earn the Engineer.
  ancient_automaton: {
    id: "ancient_automaton",
    name: "Ancient Automaton",
    rarity: "legendary",
    role: "Relic Construct",
    hp: 320,
    damage: 18,
    attackSpeed: 1.8,
    moveSpeed: 40,
    range: MELEE,
    ability: "sentry_protocol",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#78350f", // ancient bronze
    accent: "#fde68a", // gold filigree
    traits: [
      {
        name: "Fortress Core",
        description:
          "While any of its turrets still stands, its wards cut incoming damage 40% — destroy them to expose the core.",
      },
      {
        name: "Relic",
        description: "A construct from a forgotten age, built to outlast armies.",
      },
      {
        name: "Sweeping Beam",
        description:
          "Its eye fills with light, and a beam sweeps slowly from one side of the room to the other.",
      },
      {
        name: "Overclock",
        description:
          "It spins through the room three times, both fists out. Then it overheats, stands still and takes extra damage.",
      },
      {
        name: "Rocket Fist",
        description:
          "Its fist flies at whoever stands farthest away and knocks them down. Tap them awake.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs it, or pushes it back.",
      },
    ],
  },
  // -------------------------------------------------------------------------
  // The Fallen Cathedral — desecrated-sanctum tier (the Seraph's dungeon; see
  // data/dungeons). Gated behind Eclipse Spire floor 5; boss floor hosts the
  // rare Penitent fusion quest (Priest + Penitent → Seraph). The Penitent
  // reuses the Priest kit — the first SUPPORT rare, it heals its own wave —
  // and Seraphiel the boss reuses the Seraph kit (a dark mirror of the prize).
  // -------------------------------------------------------------------------
  heretic_zealot: {
    id: "heretic_zealot",
    name: "Heretic Zealot",
    rarity: "rare",
    role: "Frenzied Faithful",
    hp: 60,
    damage: 12,
    attackSpeed: 0.9, // fast, frothing swings
    moveSpeed: 88,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tendency: "faithbane", // its frenzy is for the still-faithful
    color: "#4c1d24", // wine-dark vestments
    accent: "#f6c453", // guttering candle gold
  },
  gargoyle: {
    id: "gargoyle",
    name: "Gargoyle",
    rarity: "rare",
    role: "Waking Stone",
    hp: 130,
    damage: 10,
    attackSpeed: 1.8,
    moveSpeed: 45, // grinding stone gait
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    tendency: "lone_wolf", // a solitary ambusher — picks the unclaimed fight
    color: "#57534e", // weathered granite
    accent: "#a8a29e",
  },
  grave_chorister: {
    id: "grave_chorister",
    name: "Grave Chorister",
    rarity: "rare",
    role: "Wailing Spirit",
    hp: 45,
    damage: 12,
    attackSpeed: 1.4,
    moveSpeed: 60,
    range: FIELD_WIDTH * 0.3,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    tags: ["undead"],
    color: "#8b93a7", // faded shroud grey
    accent: "#dbe4ff", // spectral glow
  },
  // Seraphiel the Forsworn — the Cathedral boss. A fallen mirror of the Seraph
  // itself: it bubbles and mends itself with the same raid-healer kit while its
  // burning blade does the arguing (reuses the Seraph kit).
  fallen_seraph: {
    id: "fallen_seraph",
    name: "Seraphiel the Forsworn",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    headroom: 114,
    rarity: "epic",
    role: "Fallen Radiance",
    hp: 640,
    damage: 22,
    attackSpeed: 1.2,
    moveSpeed: 50,
    range: FIELD_WIDTH * 0.3,
    ability: "judgement", // and on Hard and Elite two more moves (kits/fallenSeraph)
    abilities: ["forsworn_sanctuary"],
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    color: "#3f3348", // ash-stained ivory gone dusk
    accent: "#e8b04b", // tarnished halo gold
    traits: [
      {
        name: "Prayer",
        description:
          "Kneels to mend himself and his own, and a golden ring round him slowly fills. Hit him hard enough before it is full and it shatters: he staggers and heals nothing.",
      },
      {
        name: "Burned Wings",
        description:
          "What it once shielded armies with, it now spends only on itself.",
      },
      {
        name: "Choir",
        only: "Hard",
        description:
          "Twice in the fight (on Normal once, at half his life) two dead choristers climb out of the floor beside him. While either of them sings, nothing can hurt him. Your units go and silence both.",
      },
      {
        name: "Last Flight",
        only: "Elite",
        description:
          "On Elite, once, at half his life, he flies up out of reach and pours burning light down lanes that light up first. Then he crashes down in the middle and lies there dazed for a moment.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // The Penitent — the rare Cathedral catalyst (the fusion quest's spawn). A
  // fallen angel that KEEPS HEALING its own wave (reuses the Priest kit — the
  // first support rare). Grant it rest with a Priest fielded to earn the Seraph.
  penitent: {
    id: "penitent",
    name: "The Penitent",
    rarity: "legendary",
    role: "Fallen Angel",
    hp: 260,
    damage: 10,
    attackSpeed: 1.6,
    moveSpeed: 56,
    range: FIELD_WIDTH * 0.3,
    ability: "flash_heal",
    abilities: ["renew"],
    school: "magic",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#cfc6b8", // ash-dusted alabaster
    accent: "#9db8ff", // cold votive light
    traits: [
      {
        name: "Unending Vigil",
        description:
          "It cannot stop tending the fallen — Flash Heal and Renew keep its wave standing long past its welcome.",
      },
      {
        name: "Seeking Rest",
        description: "It does not flee the blade. It is waiting for the right one.",
      },
      {
        name: "Call the Fallen",
        description:
          "He cries out, and others from the cathedral come to him.",
      },
      {
        name: "Ash Feathers",
        description:
          "A fan of feathers sticks in the floor, then flies back through whoever is in the way.",
      },
      {
        name: "Last Rites",
        description:
          "He kneels over two of the fallen, and they stand up with half their life.",
      },
      {
        name: "Chains of Guilt",
        description:
          "He chains two of your units to himself, until you tap them loose or he is hurt enough to let go.",
      },
      {
        name: "The Fall",
        description:
          "He rises out of reach. Watch for his shadow: that is where he comes down.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // -------------------------------------------------------------------------
  // The Rogue's Den — thieves'-guild tier (the Outlaw's dungeon; see
  // data/dungeons). Gated behind Eclipse Spire floor 5; boss floor hosts the
  // rare Silencer fusion quest (any stealth unit + Silencer → Outlaw). The
  // Silencer reuses the Outlaw kit (a taste of dodge + Killing Spree before you
  // own it); the Bandit King has its own kit (Fan of Knives + Smoke Bomb).
  // -------------------------------------------------------------------------
  cutpurse: {
    id: "cutpurse",
    name: "Cutpurse",
    rarity: "rare",
    role: "Gutter Blade",
    hp: 42,
    damage: 10,
    attackSpeed: 0.75, // flurry of quick dagger jabs
    moveSpeed: 100, // darts across the field
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#3b3347", // patched dusk-grey hood
    accent: "#d4a017", // stolen-coin glint
  },
  knife_thrower: {
    id: "knife_thrower",
    name: "Knife Thrower",
    rarity: "rare",
    role: "Poisoned Steel",
    hp: 50,
    damage: 11,
    attackSpeed: 1.1,
    moveSpeed: 70,
    range: FIELD_WIDTH * 0.28,
    ability: "lifesteal", // passive filler — never casts
    basicShotRider: {
      everyNthAttack: 3,
      rider: {
        effectType: "poison",
        durationSec: 3,
        damagePerTick: 5,
        tickIntervalSec: 1,
        vfxKind: "burn_burst", // reused burst, tinted venom-lime
        color: "#84cc16", // venom-slick blade
      },
    },
    color: "#2c333d", // oiled leather
    accent: "#84cc16", // venom lime
  },
  den_bruiser: {
    id: "den_bruiser",
    name: "Den Bruiser",
    rarity: "rare",
    role: "Guild Muscle",
    hp: 125,
    damage: 14,
    attackSpeed: 1.7,
    moveSpeed: 50,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#5b4632", // scarred hide vest
    accent: "#c98a3d", // brass knuckles
  },
  // The Bandit King — the Den boss. A crowned cutthroat who fights dirty: knives,
  // smoke, and two big guards to drink behind; a price on a head and a hostage on
  // the harder tiers (kits/banditKing).
  bandit_king: {
    id: "bandit_king",
    name: "The Bandit King",
    battleScale: 2.1, // boss — towers over rank-and-file on the battlefield
    immovable: true,
    // (Where he comes to stand on his way in: any higher and a computer's screen cuts his crown.)
    headroom: 148,
    rarity: "epic",
    role: "Crowned Cutthroat",
    hp: 780,
    damage: 22,
    attackSpeed: 1.4,
    moveSpeed: 62,
    range: MELEE,
    ability: "fan_of_knives", // and his guards, and on Hard and Elite two more moves (kits/banditKing)
    tendency: "executioner",
    wardedAgainst: BOSS_WARDS,
    color: "#4a2c3a", // wine-stained leathers
    accent: "#e8b04b", // stolen crown gold
    traits: [
      {
        name: "Smoke Bomb",
        description:
          "At 60% and 30% HP he vanishes in smoke for 1.2s — breaking your target lock — and buries a parting knife in the nearest foe.",
      },
      {
        name: "Call the Guards",
        description:
          "He whistles, and two Den Bruisers kick the door in, run to his side and shove everybody back. Behind them he drinks and his wounds close, until both guards are down or he is hurt enough to spill it.",
      },
      {
        name: "Price on a Head",
        only: "Hard",
        description:
          "On Hard and Elite, and on Normal below half his life, he throws down a bag of gold, and a wanted poster hangs over whoever has hurt him the most. Two Cutpurses jump off the roof, and everybody goes for that one until your units cut the two down.",
      },
      {
        name: "Hostage",
        only: "Elite",
        description:
          "On Elite, once, when he is badly hurt, he grabs whoever is closest and holds a blade to its throat. Half of what hits him hurts the hostage instead, until you tap it loose or he is hurt enough to let go.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // The Fallen Prince, the rare of the rift: he may be met on the way to his father (kits/rares/prince), and
  // his four demons (kits/princeCourt).
  demon_prince: {
    id: "demon_prince",
    name: "The Fallen Prince",
    battleScale: 1.5,
    immovable: true,
    rarity: "legendary",
    role: "Heir to the Rift",
    hp: 700,
    damage: 20,
    attackSpeed: 1.2,
    moveSpeed: 72,
    range: MELEE,
    ability: "kneel", // and all the rest (kits/rares/prince)
    wardedAgainst: BOSS_WARDS,
    color: "#26242c", // black plate, never once hit
    accent: "#f5821f", // the fire on his blade
    traits: [
      {
        name: "Torrent",
        description: "He points his sword at one of your units and a line lights up; then fire pours along it and leaves whoever it hits burning. Tap the unit and it dives out of the line.",
      },
      {
        name: "Duel",
        description: "A ring of fire shuts round him and one of your units. Nobody else reaches him in there, but your healing gets in. Tap the unit when his lunge lights up.",
      },
      {
        name: "Father's Shadow",
        description: "The King's shadow grows up at the end of the room and brings its sword down on a wide strip of the floor.",
      },
      {
        name: "Burning Step",
        description: "Three quick dashes along lit lines. The floor burns behind him.",
      },
      {
        name: "Blood Oath",
        description: "While his Blood Priestess lives he cannot die, and she heals him. Your shooters go for her, and once he is nearly dead everybody does.",
      },
      {
        name: "Heir of the Court",
        description:
          "He calls Shield Bearers that take blows for him, Blood Bats that carry blood home, and a Jester with fire bombs. He crowns one of them, and it is twice as big and twice as strong; or he stabs one of them to heal and to strike harder.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // The stranger beside the gate, who has the ninth seal: the boss of the yard (data/yard, kits/rares/kingsHand).
  kings_hand: {
    id: "kings_hand",
    name: "The King's Hand",
    battleScale: 1.5,
    immovable: true,
    rarity: "legendary",
    role: "Thief of the Ninth Seal",
    hp: 700,
    damage: 20,
    attackSpeed: 1.7,
    moveSpeed: 118,
    range: MELEE,
    ability: "through_shadow", // and all the rest (kits/rares/kingsHand)
    wardedAgainst: BOSS_WARDS,
    color: "#2b2730", // dark armour under a hood
    accent: "#f5821f", // the King's crown, burnt into his chest
    traits: [
      {
        name: "Quicker Than Sight",
        description: "Five lines light up one after the other, and then he is through all of them. Tap a unit out of a line. And nobody is ever far away from him: one step, and he is there.",
      },
      {
        name: "Through Shadow",
        description: "He sinks into his own burning shadow and comes up behind one of your units with his dagger. Tap the unit in time: it turns round and blocks, he reels, and everything hurts him more.",
      },
      {
        name: "Two of Them",
        description: "He puts one of your units in chains and stuns another. Sixteen taps break the chains, eight shake off the stun.",
      },
      {
        name: "The Cracked Seal",
        description: "He holds up the ninth seal, and imps climb out of the crack in it. Tap the rift shut, or hurt him enough and the seal flies out of his hand.",
      },
      {
        name: "Cloak of Fire",
        description: "He spins, and his cloak drags your units in and burns them. Tap each of them and it leaps clear.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  blood_priestess: {
    id: "blood_priestess",
    name: "Blood Priestess",
    rarity: "epic",
    role: "Bearer of the Oath",
    hp: 120,
    damage: 9,
    attackSpeed: 2.2,
    moveSpeed: 30,
    range: FIELD_WIDTH * 0.5,
    ability: "blood_heal",
    school: "magic",
    color: "#7a0f18",
    accent: "#c01f2a",
  },
  shield_bearer: {
    id: "shield_bearer",
    name: "Shield Bearer",
    rarity: "rare",
    role: "Wall of the Court",
    hp: 160,
    damage: 10,
    attackSpeed: 1.9,
    moveSpeed: 62,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#3a363e",
    accent: "#f5821f",
  },
  blood_bat: {
    id: "blood_bat",
    name: "Blood Bat",
    rarity: "rare",
    role: "Thief of Blood",
    hp: 26,
    damage: 5,
    attackSpeed: 1.1,
    moveSpeed: 96,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#4a1420",
    accent: "#c01f2a",
  },
  court_jester: {
    id: "court_jester",
    name: "Court Jester",
    rarity: "rare",
    role: "Laughs Last",
    hp: 70,
    damage: 18,
    attackSpeed: 3.2,
    moveSpeed: 60,
    range: FIELD_WIDTH * 0.6,
    ability: "jester_hops",
    color: "#7a1b22",
    accent: "#f5821f",
  },
  // The Fallen King and his demons: the first half of the last fight (data/rift). He was
  // waiting on his throne; the fight does it all in kits/demonKing.
  demon_king: {
    id: "demon_king",
    name: "The Fallen King",
    battleScale: 2, // half as tall again as the Bandit King
    immovable: true,
    // (Any higher up the room and a computer's screen cuts off his crown.)
    headroom: 212,
    rarity: "legendary",
    role: "Lord of the Rift",
    hp: 980,
    damage: 26,
    attackSpeed: 1.5,
    moveSpeed: 46, // in no hurry
    range: MELEE,
    ability: "whisper", // and The Brand, and his demons (kits/demonKing)
    wardedAgainst: BOSS_WARDS,
    color: "#2c2a33", // soot-eaten plate
    accent: "#f5821f", // the fire in it
    traits: [
      {
        name: "The Brand",
        description:
          "A burning mark lands on one unit and goes off after four seconds, hurting everybody near it. Tap that unit and it runs clear of the others.",
      },
      {
        name: "Lord of Demons",
        description:
          "He roars, and they come: Hellhounds that run past your front line at the healer, Cinder Imps, and a Winged Fiend that carries somebody off. When he falls, they go out.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // …and what climbs out of the hole he fell into: the second half (engine/Rift, kits/demonGiant).
  demon_giant: {
    id: "demon_giant",
    name: "The Chained Giant",
    battleScale: 2,
    immovable: true,
    radius: 22, // his foes stand at the edge of the rift, right under his hands
    rarity: "legendary",
    role: "What the King Became",
    hp: 1150,
    damage: 34,
    attackSpeed: 2.1,
    moveSpeed: 0, // he is in it up to his belly, and chained
    range: MELEE,
    ability: "crushing_fist", // and Sweep, The Deal, his demons (kits/demonGiant)
    wardedAgainst: BOSS_WARDS,
    color: "#7a3323",
    accent: "#f5821f",
    traits: [
      {
        name: "Sweep",
        description:
          "His whole arm drags across the floor from one side to the other. Tap a unit as it comes and it jumps over the arm.",
      },
      {
        name: "The Deal",
        description:
          "Once, everything stops and he makes you an offer: he heals, or one of your units loses half its life for the rest of the fight. You tap your answer.",
      },
      {
        name: "Lord of the Pit",
        description:
          "He roars, and they climb in: Ash Crawlers that hold your units by the feet, Lost Souls that dive and burst, Lava Spitters, and a Pit Brute that knocks your front line back. When he falls, they go out.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  ash_crawler: {
    id: "ash_crawler",
    name: "Ash Crawler",
    rarity: "rare",
    role: "Burnt to the Waist",
    hp: 60,
    damage: 9,
    attackSpeed: 1.1,
    moveSpeed: 62,
    range: MELEE,
    ability: "holds_feet",
    color: "#a59c92",
    accent: "#f5821f",
  },
  lost_soul: {
    id: "lost_soul",
    name: "Lost Soul",
    rarity: "rare",
    role: "Burning Skull",
    hp: 24,
    damage: 26,
    attackSpeed: 1.4,
    moveSpeed: 46,
    range: MELEE,
    ability: "soul_dive",
    color: "#e4d8b8",
    accent: "#f5821f",
  },
  pit_brute: {
    id: "pit_brute",
    name: "Pit Brute",
    immovable: true,
    rarity: "epic",
    role: "Fists of Stone",
    hp: 260,
    damage: 24,
    attackSpeed: 2.6,
    moveSpeed: 34, // slow
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    wardedAgainst: ["fear", "polymorph"],
    color: "#8a3a26",
    accent: "#f5821f",
  },
  lava_spitter: {
    id: "lava_spitter",
    name: "Lava Spitter",
    rarity: "rare",
    role: "Fire in the Throat",
    hp: 80,
    damage: 10,
    attackSpeed: 3,
    moveSpeed: 40,
    range: FIELD_WIDTH * 0.55,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#8a7a3a",
    accent: "#f5821f",
  },
  hellhound: {
    id: "hellhound",
    name: "Hellhound",
    rarity: "rare",
    role: "Burnt Hunter",
    hp: 60,
    damage: 10,
    attackSpeed: 1.0,
    moveSpeed: 118, // nothing on four legs is faster
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts
    color: "#2a2528", // burnt black
    accent: "#f5821f", // the fire behind its ribs
  },
  rift_imp: {
    id: "rift_imp",
    name: "Cinder Imp",
    rarity: "rare",
    role: "Coal and Spite",
    hp: 44,
    damage: 9,
    attackSpeed: 1.3,
    moveSpeed: 76,
    range: FIELD_WIDTH * 0.28,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    color: "#2b2629", // black as coal, where the Warlock's is red and the Vault's blue
    accent: "#f5821f",
  },
  winged_fiend: {
    id: "winged_fiend",
    name: "Winged Fiend",
    rarity: "epic",
    role: "Thief of the Air",
    hp: 180,
    damage: 16,
    attackSpeed: 1.5,
    moveSpeed: 70,
    range: MELEE,
    ability: "carry_off",
    color: "#4a2338", // the colour of a bruise
    accent: "#ded4b4", // horn and talons
    traits: [
      {
        name: "Carry Off",
        description:
          "It dives on one of your units, shuts its talons round its shoulders and flies off with it, until it lets it fall. Tap the unit, or hurt the Fiend badly enough, and it is free.",
      },
    ],
  },
  // The Silencer — the rare Den catalyst (the fusion quest's spawn). The
  // guild's masked executioner (reuses the Outlaw kit: stealth deploy, 50%
  // dodge, Killing Spree). Cut it down with a stealth unit fielded — Assassin,
  // Rogue, or Trickster — to earn the Outlaw.
  silencer: {
    id: "silencer",
    name: "The Silencer",
    rarity: "legendary",
    role: "Guild Executioner",
    hp: 300,
    damage: 16,
    attackSpeed: 0.85,
    moveSpeed: 100,
    range: MELEE,
    ability: "killing_spree",
    tendency: "faithbane", // silences the prayers first
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    battleScale: 1.5, // the rare of its dungeon: over everybody but the boss
    color: "#1c1a22", // featureless black mask
    accent: "#b91c1c", // a single red thread
    traits: [
      {
        name: "Slippery",
        description:
          "Half of all blows simply never find it — a 50% chance to dodge any hit.",
      },
      {
        name: "Killing Spree",
        description:
          "Builds toward an untouchable rampage, teleporting blade-first between victims.",
      },
      {
        name: "Red Thread",
        description:
          "A red thread runs to one of your units. A moment later he stands behind it for one deadly stab, unless he is hurt enough first.",
      },
      {
        name: "Smoke Bomb",
        description:
          "Smoke fills part of the room. Nobody can aim at him in there, and he strikes out of it from another side each time.",
      },
      {
        name: "Shadow Doubles",
        description:
          "Three shadows stand up behind your units, and each stabs once.",
      },
      {
        name: "Hush",
        description:
          "A black knife at your healer or a mage, who then cannot cast for a few seconds.",
      },
      {
        name: "Unstoppable",
        description: "Nothing stuns, slows, roots, silences, scares or polymorphs him, or pushes him back.",
      },
    ],
  },
  // Slime clone — spawned when the original splits. Never in a deck. Doesn't
  // split further (terminal), but still bursts on death.
  slime_clone: {
    id: "slime_clone",
    name: "Slimeling",
    rarity: "rare",
    role: "Summoned",
    hp: 55, // ~50% of a quartered original; set explicitly at spawn anyway
    damage: 7,
    attackSpeed: 1.5,
    moveSpeed: 60,
    range: MELEE,
    ability: "slime_split", // for the death-burst; splitting is gated to originals
    color: "#22c55e",
    accent: "#bbf7d0",
  },
  // Slime Blob — flung from a dying Slime Knight. Never in a deck; carries a
  // homeAnchor and races back to the corpse (never fighting) to reincarnate the
  // knight, bursting weakly if killed en route. Damage 0: it's a pure runner.
  slime_squire: {
    id: "slime_squire",
    name: "Slime Blob",
    rarity: "rare",
    role: "Summoned",
    hp: 20, // fragile — dies in a hit or two, so splitting is a real gamble
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 34, // a slow, gooey crawl back to the corpse — easy to intercept
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    color: "#3ec46f",
    accent: "#c9f9d8",
  },
  // Sewn Limb — a piece of the Abomination, on Elite: an arm, the hook, the head or
  // a leg (`Unit.limb`), crawling home to its homeAnchor. Never fights, never in a
  // deck; its life is a share of the Abomination's own (kits/abomination).
  sewn_limb: {
    id: "sewn_limb",
    name: "Sewn Limb",
    rarity: "rare",
    role: "Summoned",
    hp: 60,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 13, // nine seconds or so to get home
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    wardedAgainst: ["fear"],
    tags: ["undead"],
    traits: [
      { name: "Crawls Home", description: "Does not fight. If it gets back to the Abomination's body, the Abomination gets up with that much more life." },
    ],
    color: "#94a295",
    accent: "#8c3a2c",
  },
  // What the Elder Treant grows (`Unit.growth`, kits/elderTreant): a cage of roots
  // round one of the warband, and on Hard and Elite the saplings that feed him. They
  // stand there to be cut down; their life is a share of his own.
  root_cage: {
    id: "root_cage",
    name: "Root Cage",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 0,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    immovable: true,
    wardedAgainst: ["fear", "polymorph"],
    traits: [{ name: "Shut In", description: "Holds one of your units and squeezes it. Hack it apart to set them free." }],
    color: "#5f4a30",
    accent: "#8f8068",
  },
  sapling: {
    id: "sapling",
    name: "Sapling",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 0,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    immovable: true,
    wardedAgainst: ["fear", "polymorph"],
    traits: [{ name: "Feeds Him", description: "Pumps life into the Elder Treant for as long as it stands. Fire bites it twice as hard." }],
    color: "#5b4327",
    accent: "#6fcf3f",
  },
  // One of Seraphiel's dead choir, on Hard and Elite (kits/fallenSeraph).
  choir_singer: {
    id: "choir_singer",
    name: "Dead Chorister",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 0,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    immovable: true,
    wardedAgainst: ["fear", "polymorph"],
    tags: ["undead"],
    traits: [{ name: "Sings for Him", description: "Nothing can hurt Seraphiel while it sings. A stun or a silence shuts it up for a moment, a few good blows for good." }],
    color: "#8b93a7",
    accent: "#fcd34d",
  },
  // The jar with the Lich's soul in it (kits/rares/lich).
  soul_jar: {
    id: "soul_jar",
    name: "Soul Jar",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 0,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    immovable: true,
    wardedAgainst: ["fear", "polymorph"],
    tags: ["undead"],
    traits: [{ name: "His Soul", description: "Smash it before the Lich stands up again, and he is gone for good." }],
    color: "#2a2140",
    accent: "#a78bfa",
  },
  // What a treasure room may be hiding (data/roomSecrets): in one of its chests…
  mimic: {
    id: "mimic",
    name: "Mimic",
    rarity: "legendary",
    role: "Never a Chest",
    hp: 1060,
    damage: 32,
    attackSpeed: 1.1,
    moveSpeed: 62,
    range: 58, // those arms
    ability: "false_bottom",
    wardedAgainst: BOSS_WARDS,
    immovable: true,
    traits: [
      { name: "Tongue Lash", description: "Its tongue shoots out along a line and drags whoever is farthest away into its teeth. Tap them fast to pull them loose." },
      { name: "Snap Shut", description: "Hides under its lid, bursts open and bites everybody round it. After that it hangs open and is hurt more." },
      { name: "Coin Spit", description: "Spits a fan of sharp gold." },
      { name: "Spider Crawl", description: "Hard and Elite: scuttles round the room on all fours and jumps the weakest of your units from the other side." },
      { name: "Too Many Arms", description: "Elite: four more arms grab whoever is near, and it brings them to its mouth one by one. Tap them out of its hand, or hurt it enough and it lets go." },
      { name: "Unstoppable", description: "Nothing stuns, slows, roots, silences, scares or polymorphs it, or pushes it back." },
    ],
    color: "#6b4a2c",
    accent: "#c9a24a",
  },
  // …or in the best of them.
  treasure_goblin: {
    id: "treasure_goblin",
    name: "Treasure Goblin",
    rarity: "legendary",
    role: "Grubbins's Cousin",
    hp: 200,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 150,
    range: MELEE,
    ability: "sticky_fingers",
    traits: [{ name: "Finders Keepers", description: "Never fights. Bring him down before he is out of the door and everything in his sack is yours." }],
    color: "#6b7c2b",
    accent: "#d9ab48",
  },
  // One of the Archmage's pictures of himself (kits/rares/archmage). It carries his name:
  // nobody is to know which is which.
  archmage_double: {
    id: "archmage_double",
    name: "Archmage",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 6,
    attackSpeed: 2.0,
    moveSpeed: 52,
    range: FIELD_WIDTH * 0.34,
    ability: "lifesteal", // passive filler — never casts
    school: "magic",
    wardedAgainst: ["polymorph"],
    traits: [{ name: "Not Him", description: "A picture of the Archmage. It breaks at the first touch." }],
    color: "#1e3a8a",
    accent: "#fcd34d",
  },
  // A piece of the Rune Golem's armour on the floor, on Elite (kits/runeGolem).
  rune_plate: {
    id: "rune_plate",
    name: "Broken Plate",
    rarity: "rare",
    role: "Summoned",
    hp: 50,
    damage: 0,
    attackSpeed: 2,
    moveSpeed: 0,
    range: MELEE,
    ability: "lifesteal", // passive filler — never casts, never attacks
    immovable: true,
    wardedAgainst: ["fear", "polymorph"],
    traits: [{ name: "Wants Back", description: "The Rune Golem will call it back onto him. Smash it first." }],
    color: "#4a5568",
    accent: "#38bdf8",
  },
};

/** Whom a Legendary Warlock may call out of the rift (kits/calledDemons), and which demon of it that is. */
export const CALLED_DEMONS: Readonly<Record<string, string>> = {
  pact_hound: "hellhound",
  pact_imp: "rift_imp",
  pact_fiend: "winged_fiend",
  pact_crawler: "ash_crawler",
  pact_soul: "lost_soul",
  pact_brute: "pit_brute",
  pact_spitter: "lava_spitter",
  pact_priestess: "blood_priestess",
  pact_bearer: "shield_bearer",
  pact_bat: "blood_bat",
  pact_jester: "court_jester",
};
/** The demon it is; anybody else is who he is. */
export const demonOf = (defId: string): string => CALLED_DEMONS[defId] ?? defId;
/** What is left of their health and of their blows on our side: a little less than they have in the
 *  rift (the user, 2026-12-30). */
export const CALLED_STRENGTH = 0.8;
for (const [id, of] of Object.entries(CALLED_DEMONS)) {
  const { hp, damage, traits: _, ...rest } = UNITS[of];
  UNITS[id] = { ...rest, id, rarity: "legendary", role: "Summoned", hp: Math.round(hp * CALLED_STRENGTH), damage: Math.round(damage * CALLED_STRENGTH) };
}
// (There is no Prince to bleed for.)
UNITS.pact_priestess.ability = "blood_gift";

export const UNIT_IDS = Object.keys(UNITS);

/** What the Archmage of the Sealed Vault can do that the one in a warband cannot
 *  (kits/rares/archmage). Shown when he is tapped in the fight. */
export const VAULT_MAGE_MOVES = ["Call Wisps", "Gravity Well", "Time Stop", "Meteor Rain", "Four of Him"] as const;

/** Units that only ever enter play as another unit's summon (Druid wolf,
 *  Necromancer skeletons, slime splits, Engineer turret, Hunter boar).
 *  This is the POLYMORPH-IMMUNITY set — sheep the master, not the minion.
 *  Depths monsters are NOT summons: they're real enemies and fair game.
 *  Adding a summon: put it here AND in NON_DECK_UNITS below. */
export const SUMMONED_UNIT_IDS = new Set<string>([
  "wolf",
  "skeleton",
  "raised_archer",
  "slime_clone",
  "slime_squire",
  "turret",
  "boar",
  "bloatling",
  "sewn_limb",
  "root_cage",
  "sapling",
  "rune_plate",
  "dusk_warden",
  "choir_singer",
  "soul_jar",
  "archmage_double",
  "mirror_image",
  // The Warlock's pact imps. Deliberately its OWN def, not the Sealed Vault's
  // "imp": that monster must stay polymorph-fair (this set grants immunity).
  "void_imp",
  "visage_ranger",
  "visage_knight",
  "visage_cleric",
  "shadow_demon",
  "shadow_clone",
  ...Object.keys(CALLED_DEMONS),
]);

/** Ghosts of our own units that a Mage has beside him, and whose. */
export const VISAGE_OF: Readonly<Record<string, string>> = { visage_ranger: "ranger", visage_knight: "knight", visage_cleric: "healer" };
export const VISAGE_IDS: ReadonlySet<string> = new Set(Object.keys(VISAGE_OF));
/** Whoever is drawn as somebody else is. (Only a Legendary Trickster leaves a shadow of itself.) */
export const DRAWN_AS: Readonly<Record<string, string>> = { ...VISAGE_OF, ...CALLED_DEMONS, shadow_clone: "trickster_legendary", raised_archer: "skeleton_archer", turret: "sentry" };

/** What a treasure room may be hiding (data/roomSecrets). No dungeon's own, so they have no
 *  page in the Compendium and are not counted there. */
export const ROOM_GUEST_IDS = new Set<string>(["mimic", "treasure_goblin"]);

/** The last fight's (data/rift). Nobody can get there yet, so nothing in the finished game
 *  speaks of them: no page in the Compendium, no count. */
export const RIFT_IDS = new Set<string>(["demon_king", "hellhound", "rift_imp", "winged_fiend", "demon_giant", "ash_crawler", "lost_soul", "pit_brute", "lava_spitter",
  "demon_prince", "blood_priestess", "shield_bearer", "blood_bat", "court_jester", "kings_hand"]);

/** Unit ids that are NOT selectable cards (summoned at runtime only, or
 *  Depths monsters spawned by the WaveController). Deck/hub filtering ONLY —
 *  for "is this a summon?" semantics use SUMMONED_UNIT_IDS. */
export const NON_DECK_UNITS = new Set<string>([
  ...SUMMONED_UNIT_IDS,
  ...ROOM_GUEST_IDS,
  ...RIFT_IDS,
  // Retired from decks 2026-07-12 (was a purchasable legendary): the Slime
  // now exists only as The Depths' floor-5 rare spawn — the Slime Knight
  // quest catalyst (RARE_SPAWN_QUESTS in data/depths.ts).
  "slime",
  "giant_rat",
  "zombie_shambler",
  "bloater",
  // The Bonefields (undead) tier.
  "skeleton_archer",
  "ghoul",
  "bonecaller",
  "abomination",
  "lich",
  // The Wilds (feral beast) tier.
  "dire_wolf",
  "razorback",
  "grizzly",
  "dire_alpha",
  "apex_beast",
  // The Sealed Vault (arcane) tier. (The Archmage — the vault's rare quest
  // catalyst — is deliberately NOT here: it doubles as its own quest reward,
  // a playable legendary once the Sealed Vault quest unlocks its purchase.)
  "arcane_wisp",
  "imp",
  "cultist",
  "rune_golem",
  // The Overgrowth (nature) tier.
  "thornbeast",
  "spore_pod",
  "dryad",
  "elder_treant",
  "wildheart",
  // The Eclipse Spire (celestial) tier.
  "light_wisp",
  "shadow_wraith",
  "eclipse_acolyte",
  "eclipse_warden",
  "eclipse_herald",
  // The Deep Forge (construct) tier.
  "clockwork_spider",
  "sentry",
  "animated_armor",
  "forge_golem",
  "ancient_automaton",
  // The Fallen Cathedral (desecrated sanctum) tier.
  "heretic_zealot",
  "gargoyle",
  "grave_chorister",
  "fallen_seraph",
  "penitent",
  // The Rogue's Den (thieves' guild) tier.
  "cutpurse",
  "knife_thrower",
  "den_bruiser",
  "bandit_king",
  "silencer",
]);

/** Monsters the compendium Slayer track counts and displays: real dungeon
 *  denizens — everything undeckable except summon-ONLY defs. The skeleton
 *  stays despite being a summon: it's ALSO a real Bonefields/Depths denizen,
 *  and slayer kills accrue only in PvE (battleGrant gates on mode), so arena
 *  Necromancer summons can't farm it. Heroes (deckable, incl. the Archmage
 *  rare-quest catalyst) are never tracked. */
export const SLAYER_MONSTER_IDS = new Set<string>(
  [...NON_DECK_UNITS].filter(
    (id) => (!SUMMONED_UNIT_IDS.has(id) && !ROOM_GUEST_IDS.has(id) && !RIFT_IDS.has(id)) || id === "skeleton"
  )
);

/** Units that can appear in a player/AI deck or the hub card grid. */
export const DECKABLE_UNIT_IDS = UNIT_IDS.filter(
  (id) => !NON_DECK_UNITS.has(id)
);

export function getUnitDef(id: string): UnitDef {
  const def = UNITS[id];
  if (!def) throw new Error(`Unknown unit def: ${id}`);
  return def;
}

/** Whether nothing pushes it: the bosses, every rare and the mimic (`UnitDef.immovable`). The Archmage
 *  only when he comes as one; the player's own gives way like anybody. */
export const standsFirm = (u: Pick<Unit, "defId" | "rare">): boolean => {
  const def = getUnitDef(u.defId);
  return def.immovable === true || (!!u.rare && def.rareWards !== undefined);
};

/** So much of an enemy's push moves a knight who holds his ground. */
export const GROUND_GIVEN = 0.5;
/** A knight who stands where he is, or strikes from there: an enemy pushes him back only so far as
 *  `GROUND_GIVEN` says, be it in the crowd (MovementSystem), with a blow (MotionFx) or with a move (`pushBack`,
 *  engine/BossMoves). Once he takes a step of his own he is like anybody. He can be seized, swallowed or pulled along at any time, and he
 *  makes way for the body of a boss, which stands firmer yet (`standsFirm`). */
export const holdsGround = (u: Pick<Unit, "defId" | "stride">): boolean =>
  getUnitDef(u.defId).nature?.firm === true && Math.hypot(u.stride?.x ?? 0, u.stride?.y ?? 0) < 0.05;

/** A unit is "melee" if its range is short. Used by AI / kiting logic. */
export function isMelee(def: UnitDef): boolean {
  return def.range <= MELEE + 1;
}
