import type { AbilityDef, AbilityId } from "@/types";

// Cooldowns here mirror the design spec. The actual *effects* are implemented
// in engine/AbilitySystem.ts — this file is pure data so abilities can be
// rebalanced without touching logic.

export const ABILITIES: Record<AbilityId, AbilityDef> = {
  crushing_slam: {
    id: "crushing_slam",
    name: "Crushing Slam",
    description: "Slams the target for +{d25} damage and stuns it for 1.5s.",
    cooldown: 5,
  },
  lifesteal: {
    id: "lifesteal",
    name: "Lifesteal",
    description: "Its basic attacks heal it for 40% of the damage they deal.",
    cooldown: 0,
  },
  charge: {
    id: "charge",
    name: "Charge",
    description: "Charges a distant enemy, slamming it for bonus damage.",
    cooldown: 7,
  },
  kiting_leap: {
    id: "kiting_leap",
    name: "Kiting Leap",
    description: "Leaps backward when a melee enemy closes in.",
    cooldown: 6,
  },
  taunt_roar: {
    id: "taunt_roar",
    name: "Taunting Roar",
    description:
      "Forces nearby enemies to attack it for 2.5s and raises a shield that absorbs {h45} damage, +{h10} per foe taunted.",
    cooldown: 8,
  },
  aegis: {
    id: "aegis",
    name: "Mana-Siphon Shield",
    description:
      "Passive: soaks most incoming magic damage, banking it as a growing shield.",
    cooldown: 0,
  },
  fireball: {
    id: "fireball",
    name: "Fireball",
    description: "Hurls a fireball for {d25} burst damage.",
    cooldown: 4,
    castTimeSec: 0.8,
  },
  frost_blast: {
    id: "frost_blast",
    name: "Frost Blast",
    description: "Blasts the target for {d20} damage and slows it 50% for 2.5s.",
    cooldown: 5,
    castTimeSec: 0.8,
  },
  ambush: {
    id: "ambush",
    name: "Ambush",
    description:
      "Its first strike out of hiding stuns the target for {r3}s.",
    cooldown: 0,
  },
  mend: {
    id: "mend",
    name: "Mend",
    description: "Heals the most-wounded ally in range for {h32}.",
    cooldown: 5,
    castTimeSec: 1.5,
  },
  venom: {
    id: "venom",
    name: "Venom",
    description:
      "Passive: its blades drip with poison — every strike envenoms the target, dealing damage over time (refreshes on each hit, does not stack).",
    cooldown: 0,
  },
  shadow_step: {
    id: "shadow_step",
    name: "Shadow Step",
    description:
      "When an enemy nearby begins casting, blinks to it and kicks — interrupting the cast and dealing light damage.",
    cooldown: 6,
  },
  curse: {
    id: "curse",
    name: "Curse",
    description:
      "Afflicts an enemy with a withering curse — damage over time ({d2*11} over 5.5s). Long cooldown.",
    cooldown: 14,
    castTimeSec: 1.5,
  },
  summon_wolves: {
    id: "summon_wolves",
    name: "Summon Wolves",
    description: "Calls a spirit wolf to fight alongside it. Up to three at a time.",
    cooldown: 10,
    castTimeSec: 0.5,
  },
  summon_imps: {
    id: "summon_imps",
    name: "Summon Imp",
    description:
      "Tears open a rift and calls a void imp, a ranged minion that fights until it falls. Up to three at a time.",
    cooldown: 10,
    castTimeSec: 0.5,
  },
  rejuvenation: {
    id: "rejuvenation",
    name: "Rejuvenation",
    description:
      "Instant: lays a healing-over-time on an injured ally — {h6} HP every 2s for 8s ({h6*4} total).",
    cooldown: 16,
  },
  flash_heal: {
    id: "flash_heal",
    name: "Flash Heal",
    description:
      "A 1s prayer that restores {h22} HP to the most-wounded ally in range (itself included).",
    cooldown: 3,
    castTimeSec: 1,
  },
  renew: {
    id: "renew",
    name: "Renew",
    description:
      "Instant: lays a healing-over-time on the most-wounded ally in range — {h5} HP every 1s for 6s ({h5*6} total).",
    cooldown: 6,
  },
  divine_light: {
    id: "divine_light",
    name: "Divine Light",
    description:
      "A 1.5s prayer that pours {h35} HP into EVERY teammate (itself included), then blankets them all in a renewing glow — {h2} HP every 1s for 6s ({h2*6} more each).",
    cooldown: 10,
    castTimeSec: 1.5,
  },
  sanctuary: {
    id: "sanctuary",
    name: "Sanctuary",
    description:
      "Instant: bathes the whole team in a +{h20} absorb bubble (itself included), stacking on any existing shield, capped at {h40} per ally.",
    cooldown: 11,
  },
  // Seraphiel's: the same prayer, as strong as it was before the Seraph's was toned down.
  forsworn_sanctuary: {
    id: "forsworn_sanctuary",
    name: "Sanctuary",
    description:
      "Instant: bathes the whole team in a +{h55} absorb bubble (itself included), stacking on any existing shield, capped at {h150} per ally.",
    cooldown: 11,
  },
  resurrection: {
    id: "resurrection",
    name: "Resurrection",
    description:
      "A 1s prayer that brings a fallen hero back to life at half HP. Once per battle (summons don't count as heroes).",
    // Once per battle: the kit gates it on a spent-flag, not this cooldown.
    cooldown: 0,
    castTimeSec: 1,
  },
  polymorph: {
    id: "polymorph",
    name: "Polymorph",
    description:
      "Transforms a non-summoned enemy into a harmless sheep for {r7}s — it can't act until it reverts. Long cooldown.",
    cooldown: 20,
    castTimeSec: 1,
  },
  mend_beast: {
    id: "mend_beast",
    name: "Mend Beast",
    description:
      "Instant: heals its boar over time — {h5} HP every 1s for 6s ({h5*6} total).",
    cooldown: 10,
  },
  scatter_trap: {
    id: "scatter_trap",
    name: "Scatter Trap",
    description:
      "Scatters traps on the ground ahead of it. The first enemy to step on a trap is caught and stunned for 7s.",
    cooldown: 12,
  },
  bloodrage: {
    id: "bloodrage",
    name: "Bloodrage",
    description:
      "Passive: the lower its health, the more damage and attack speed it gains. Each kill restores 5% of its maximum health.",
    cooldown: 0,
  },
  fear_aura: {
    id: "fear_aura",
    name: "Terrify",
    description: "Channels a terrifying wail — nearby enemies flee in terror for 1s, unable to attack. Bosses fear nothing.",
    cooldown: 7,
    castTimeSec: 1.2,
  },
  slime_split: {
    id: "slime_split",
    name: "Split",
    description:
      "Passive: spawns a weaker clone each time it loses 25% HP. Every slime bursts for AoE on death.",
    cooldown: 0,
  },
  gelatinous_guard: {
    id: "gelatinous_guard",
    name: "Gelatinous Guard",
    description:
      "Sheathes itself in a rubbery ooze that absorbs the next {h45} damage. Refreshes off cooldown while it fights.",
    cooldown: 8,
  },
  divide_reconvene: {
    id: "divide_reconvene",
    name: "Divide & Reconvene",
    description:
      "On death it bursts and flings out 3 slime blobs that ignore the fight and ooze back to its corpse. Cut them all down before one arrives (they burst when killed) or the knight is reborn at half HP — and each rebirth flings one fewer blob (3 → 2 → 1), so a fully-intercepted knight stays dead.",
    cooldown: 0,
  },
  killing_spree: {
    id: "killing_spree",
    name: "Killing Spree",
    description:
      "Charges up over its first {w10}s alive (a gold bar fills under its health — it still moves and fights while it charges). At full it erupts into a 5s spree, blinking between enemies and striking each one, all while immune to every source of damage and crowd control — stuns included. {w60}s cooldown.",
    cooldown: 60,
  },
  // The Mystic Archer's headline passive is now `momentum`; `mystic_shift` is kept
  // only as the projectile tag that drives the Light/Dark on-hit resolution (its
  // name/description are no longer surfaced in the UI). The Light Form / Dark Form
  // *traits* in data/units.ts explain the form mechanic instead.
  mystic_shift: {
    id: "mystic_shift",
    name: "Light & Dark",
    description:
      "Passive: shifts between two forms. Each shot marks its target; at 3 marks the foe detonates and the Archer flips to its other form.",
    cooldown: 0,
  },
  whirlwind: {
    id: "whirlwind",
    name: "Whirlwind",
    description:
      "In melee it spins its claymore in a full circle — striking every enemy in reach for its damage and leaving them bleeding for {d3*4} more over 2s ({d3} every 0.5s, refreshes each spin).",
    cooldown: 0,
  },
  multishot: {
    id: "multishot",
    name: "Multishot",
    description:
      "Passive: every second shot looses three arrows at once, striking up to three different enemies.",
    cooldown: 0,
  },
  momentum: {
    id: "momentum",
    name: "Momentum",
    description:
      "Passive: every time it shifts between Light and Dark, its attack speed ramps up by 15% — stacking up to +75%.",
    cooldown: 0,
  },
  arcane_barrage: {
    id: "arcane_barrage",
    name: "Arcane Barrage",
    description: "Rapidly fires 3 arcane missiles in quick succession at a single target.",
    cooldown: 6,
    castTimeSec: 0.6,
  },
  grand_grimoire: {
    id: "grand_grimoire",
    name: "Grand Grimoire",
    description:
      "Each cast rips a random page from the grimoire: Fireball, Frost Blast, Chain Lightning, Arcane Barrage, Polymorph, Mirror Image (a fragile illusion double), or the jackpot — Twincast, which casts two of the others back to back.",
    cooldown: 6,
    castTimeSec: 0.8,
  },
  blessing: {
    id: "blessing",
    name: "Blessing",
    description: "Shields itself and nearby allies for {h40} absorb and heals them for {h15}. The shields do not add up.",
    cooldown: 8,
  },
  deploy_turret: {
    id: "deploy_turret",
    name: "Deploy Turret",
    description: "Builds a turret beside it that rolls along with the fight until destroyed. Up to three at a time.",
    cooldown: 9,
  },
  chain_lightning: {
    id: "chain_lightning",
    name: "Chain Lightning",
    description:
      "Casts for ~2s, then arcs a bolt through up to 5 nearby enemies for heavy damage. Interrupted if stunned mid-cast.",
    cooldown: 8,
    castTimeSec: 2,
  },

  // ---- bespoke dungeon boss / rare-catalyst abilities ----------------------
  call_of_the_wild: {
    id: "call_of_the_wild",
    name: "Call of the Wild",
    description:
      "Passive: at 66% and 33% HP it howls — two dire wolves lope in, the whole pack surges, and nearby enemies recoil in fear for 1s.",
    cooldown: 0,
  },
  in_his_jaws: {
    id: "in_his_jaws",
    name: "In His Jaws",
    description:
      "Crouches and stares at the weakest of your warband, never the same one twice running. Then he rushes it, picks it up in his teeth and shakes it. Tap it fast to pull it loose. Hurt enough, he drops it by himself.",
    cooldown: 11,
  },
  belly_flop: {
    id: "belly_flop",
    name: "Belly Flop",
    description:
      "Leaps onto the thickest of your warband and lands on his belly: heavy damage and a short stun for everyone in the marked circle. They run clear by themselves, if they are quick enough.",
    cooldown: 9,
  },
  putrid_spew: {
    id: "putrid_spew",
    name: "Putrid Spew",
    description:
      "Belches a toxic cloud over the target's cluster: damage, a lingering poison, and a 40% slow.",
    cooldown: 7, // in turn with Hook and Drag: each comes every 14s
  },
  hook_and_drag: {
    id: "hook_and_drag",
    name: "Hook and Drag",
    description:
      "Whirls the hook on its chain and throws it at the unit farthest away. Whoever is still in the marked circle is hurt and dragged into its stench. Tap them fast to pull them off it.",
    cooldown: 7,
  },
  root_cage: {
    id: "root_cage",
    name: "Root Cage",
    description:
      "Cracks close in round the nearest unit, and roots weave shut over it. It can do nothing and is squeezed until the others hack the cage apart, or you tap it loose.",
    cooldown: 10,
  },
  rune_slam: {
    id: "rune_slam",
    name: "Rune Slam",
    description:
      "Lines of runes light up from him to the walls, like the spokes of a wheel. Then both fists come down and every line goes off: heavy damage and a short stun. Your units step into the gaps by themselves.",
    cooldown: 10,
  },
  furnace_breath: {
    id: "furnace_breath",
    name: "Furnace Breath",
    description:
      "The grate in his chest goes white and a wide cone lights up on the floor before him. Then he pours fire over all of it: heavy damage, and whoever is hit burns. Your units step out to the sides by themselves.",
    cooldown: 10,
  },
  three_arrows: {
    id: "three_arrows",
    name: "Three Arrows",
    description:
      "Three circles light up on the floor under your units. He shoots three arrows straight up, and they crash down in the circles one after another for heavy damage. Your units step out by themselves.",
    cooldown: 10,
  },
  judgement: {
    id: "judgement",
    name: "Judgement",
    description:
      "A beam of light falls on one of your units and follows it, while the others get out of its way. Then it stops, the floor lights up, and a pillar of golden fire strikes the spot. Your units step out by themselves.",
    cooldown: 10,
  },
  fan_of_knives: {
    id: "fan_of_knives",
    name: "Fan of Knives",
    description:
      "Five lines light up on the floor, fanned out from his hand; then five poisoned knives fly along them. In turn with it he calls his guards.",
    cooldown: 9,
  },
  whisper: {
    id: "whisper",
    name: "Whisper",
    description:
      "He whispers to one of your units and its eyes turn red: it goes for its own friends for five seconds, unless you tap it awake. In turn with it he brands somebody, and calls his demons.",
    cooldown: 6.5,
  },
  kneel: {
    id: "kneel",
    name: "Kneel!",
    description: "One word, and your whole warband is stunned. One tap gets a unit back up. In turn with it he makes his other moves, and calls his demons.",
    cooldown: 17,
  },
  through_shadow: {
    id: "through_shadow",
    name: "Through Shadow",
    description:
      "He sinks into his own burning shadow; it slides to one of your units, and he comes up behind it with his dagger. Tap the unit in time and it turns round and blocks. In turn with it he makes his other moves.",
    cooldown: 9,
  },
  blood_heal: {
    id: "blood_heal",
    name: "Blood for the Prince",
    description: "Blood flows out of her bowl and to the Prince, and he heals. While she lives he cannot die.",
    cooldown: 6,
  },
  jester_hops: {
    id: "jester_hops",
    name: "Now You See Me",
    description: "A flame swallows him, and he is standing behind your warband. His fire bombs go off where they land: tap a unit out of the way.",
    cooldown: 7,
  },
  carry_off: {
    id: "carry_off",
    name: "Carry Off",
    description:
      "It dives on one of your units, shuts its talons round its shoulders and flies off with it, until it lets it fall. Tap the unit to tear it loose.",
    cooldown: 11,
  },
  crushing_fist: {
    id: "crushing_fist",
    name: "Crushing Fist",
    description:
      "His hand hangs over one of your units, comes down and shuts; then he holds it before his face and squeezes. Tap the unit to break his grip, or hurt him enough. In turn with it he sweeps the floor with his arm, and calls his demons.",
    cooldown: 6.5,
  },
  holds_feet: {
    id: "holds_feet",
    name: "Hold On",
    description:
      "It shuts both hands round the ankles of one of your units, which cannot walk until the crawler is dead. Tap the unit to pull it free.",
    cooldown: 4,
  },
  soul_dive: {
    id: "soul_dive",
    name: "Dive",
    description:
      "It screams, dives at one of your units and bursts where it comes down. Shoot it first, or tap the unit out of the way.",
    cooldown: 1.5,
  },
  apex_predator: {
    id: "apex_predator",
    name: "Apex Predator",
    description:
      "Passive: its opening pounce stuns the prey for 1s, and every kill it makes permanently ramps its attack speed (+12% each, up to +72%).",
    cooldown: 0,
  },
  verdant_pulse: {
    id: "verdant_pulse",
    name: "Verdant Pulse",
    description:
      "Passive: every 6s it pulses life, healing the whole grove; its thorns bite back at melee attackers; and it buds two dryads when it falls.",
    cooldown: 0,
  },
  sentry_protocol: {
    id: "sentry_protocol",
    name: "Sentry Protocol",
    description:
      "Passive: rebuilds a turret every 8s (up to two). While any turret stands, its wards cut incoming damage 40% — destroy them to expose the core.",
    cooldown: 0,
  },
  umbral_veil: {
    id: "umbral_veil",
    name: "Umbral Veil",
    description:
      "Drapes a shroud over the target's cluster: a 2.5s silence and a 30% slow.",
    cooldown: 12,
  },
  false_bottom: {
    id: "false_bottom",
    name: "False Bottom",
    description: "It was never a chest.",
    cooldown: 0,
  },
  sticky_fingers: {
    id: "sticky_fingers",
    name: "Sticky Fingers",
    description: "What was in the chest is in his sack.",
    cooldown: 0,
  },
  // Promotions (data/promotions).
  // ---- what Rare brings (the older ones were theirs from the start until 2026-12-30) ----
  steadfast: {
    id: "steadfast",
    name: "Steadfast",
    description: "As long as his Taunting Roar holds, he takes a quarter less damage.",
    cooldown: 0,
  },
  shared_mend: {
    id: "shared_mend",
    name: "Shared Mend",
    description: "Mend also heals the next friend in need, for {h16}.",
    cooldown: 0,
  },
  pinning_arrow: {
    id: "pinning_arrow",
    name: "Pinning Arrow",
    description: "Every fourth arrow goes into the leg: the foe walks and strikes 40% slower for 2s.",
    cooldown: 0,
  },
  visage_ranger: {
    id: "visage_ranger",
    name: "Visage of a Ranger",
    description:
      "A ghostly Ranger shoots beside the Mage, every second time three arrows. It has half a Ranger's damage and a third of his health. When it falls, it comes back after a while.",
    cooldown: 12,
  },
  visage_knight: {
    id: "visage_knight",
    name: "Visage of a Knight",
    description:
      "A ghostly Knight joins them: it fights at the front, and its roar makes foes attack it. It has a third of a Knight's damage and a quarter of his health. When it falls, it comes back after a while.",
    cooldown: 20,
  },
  visage_cleric: {
    id: "visage_cleric",
    name: "Visage of a Cleric",
    description:
      "A ghostly Cleric joins them and mends whoever is hurt worst, a third as strongly as a real one. All three ghosts stay; one that falls comes back after a while.",
    cooldown: 20,
  },
  steady_aim: {
    id: "steady_aim",
    name: "Steady Aim",
    description: "Every arrow into the same foe hits a tenth harder than the one before, up to half again as hard. A new target starts from nothing.",
    cooldown: 0,
  },
  falcon: {
    id: "falcon",
    name: "Falcon",
    description: "A falcon circles over the field. Every {w6}s it dives on the weakest foe, wherever it stands, for {d30} damage.",
    cooldown: 6,
  },
  bladestorm: {
    id: "bladestorm",
    name: "Bladestorm",
    description: "For 5s it never stops spinning and walks right through the foes. Its cuts are lighter then, and heal once a turn. No stun, fear, grip or push can stop it. Again after {w28}s.",
    cooldown: 28,
  },
  maelstrom: {
    id: "maelstrom",
    name: "Maelstrom",
    description: "Its Bladestorm reaches half as far again, and the wind sucks foes in from all around. Bosses and rares stand firm.",
    cooldown: 0,
  },
  dark_pact: {
    id: "dark_pact",
    name: "Dark Pact",
    description: "Nearly dead, it gives up one of its imps and gets a third of its health back. Again after {w12}s.",
    cooldown: 12,
  },
  rift_call: {
    id: "rift_call",
    name: "Call of the Rift",
    description:
      "It opens a burning rift, and demons climb out and fight for you: hounds, imps, a Pit Brute, a Court Jester or any other of the eleven kinds, never the same twice running. Once they have fallen, others come after {w25}s.",
    cooldown: 25,
    castTimeSec: 1.5,
  },
  blood_gift: {
    id: "blood_gift",
    name: "Shared Blood",
    description: "Blood flows out of her bowl to whoever of yours is hurt most, and heals.",
    cooldown: 7,
  },
  no_arrow_wasted: {
    id: "no_arrow_wasted",
    name: "No Arrow Wasted",
    description: "With fewer foes in range than arrows, the spare ones of a Multishot hit the first foe too, for half damage each.",
    cooldown: 0,
  },
  full_quiver: {
    id: "full_quiver",
    name: "Full Quiver",
    description: "Its Multishot is five arrows instead of three.",
    cooldown: 0,
  },
  ricochet: {
    id: "ricochet",
    name: "Ricochet",
    description: "Every arrow that hits glances off and flies on to one more foe close by, for a quarter of its damage.",
    cooldown: 0,
  },
  thick_skin: {
    id: "thick_skin",
    name: "Thick Skin",
    description: "The more foes crowd it, the less it feels: every one close by takes a tenth off each blow, up to four tenths.",
    cooldown: 0,
  },
  execute: {
    id: "execute",
    name: "Execute",
    description: "It lifts a huge axe of light over a foe in reach that is below a quarter of its health, and ends it in one blow. Bosses and rares take a triple blow instead.",
    cooldown: 8,
    castTimeSec: 0.6,
  },
  war_cry: {
    id: "war_cry",
    name: "War Cry",
    description: "It roars, and for 5s the whole warband moves and strikes a quarter faster. Its own blows heal it for all they do. Again after {w20}s.",
    cooldown: 20,
    castTimeSec: 0.6,
  },
  fighting_spirit: {
    id: "fighting_spirit",
    name: "Fighting Spirit",
    description: "Every foe a spin hits heals the Warrior for {h4}.",
    cooldown: 0,
  },
  soul_link: {
    id: "soul_link",
    name: "Soul Link",
    description: "Half of every blow that hits the Warlock goes to one of its imps instead, as long as one is alive.",
    cooldown: 0,
  },
  second_wind: {
    id: "second_wind",
    name: "Second Wind",
    description: "Once a battle, the first hit that would leave it at a quarter of its health or less heals it to full instead.",
    cooldown: 0,
  },
  bulwark_of_faith: {
    id: "bulwark_of_faith",
    name: "Bulwark of Faith",
    description: "Blessing's shields add up, and go on top of other shields (the Knight's Roar, the Aegis Knight's own), up to {h150} a friend.",
    cooldown: 0,
  },
  kindling: {
    id: "kindling",
    name: "Kindling",
    description: "Every third basic attack sets the target on fire: {d7} damage a second for 3s.",
    cooldown: 0,
  },
  frostbite: {
    id: "frostbite",
    name: "Frostbite",
    description: "Every second basic attack freezes the target for 2s.",
    cooldown: 0,
  },
  paralyze: {
    id: "paralyze",
    name: "Paralyze",
    description: "Everybody its Chain Lightning strikes is stunned for 0.8s.",
    cooldown: 0,
  },
  blink: {
    id: "blink",
    name: "Blink",
    description: "When a melee attacker closes in, the mage blinks a safe distance away.",
    cooldown: 5,
  },
  vanish: {
    id: "vanish",
    name: "Vanish",
    description: "Once a battle, the first deadly blow leaves it at 1 health instead: hidden, and nothing can kill it for 2.5s.",
    cooldown: 0,
  },
  quick_hands: {
    id: "quick_hands",
    name: "Quick Hands",
    description: "It stabs a third faster at a foe that is poisoned.",
    cooldown: 0,
  },
  cloak: {
    id: "cloak",
    name: "Cloak",
    description: "About 1.5s after its last strike it is hidden again, and nobody can aim at it until the next.",
    cooldown: 0,
  },
  cleave: {
    id: "cleave",
    name: "Cleave",
    description: "Each swing also strikes every other enemy in melee range, not just its target.",
    cooldown: 0,
  },

  // ---- …Epic… ----
  last_stand: {
    id: "last_stand",
    name: "Last Stand",
    description: "Once a battle, a blow that would kill it leaves it at 1 health instead, and nothing can kill it for 5s: long enough to rage back from the brink.",
    cooldown: 0,
  },
  undying_rage: {
    id: "undying_rage",
    name: "Undying Rage",
    description: "As long as its Last Stand lasts, every blow it strikes heals it for all it does: it can fight its way back to life.",
    cooldown: 0,
  },
  wide_swing: {
    id: "wide_swing",
    name: "Wide Swing",
    description: "Every third blow sweeps its club through everybody who stands in front of it, and all of them take it in full.",
    cooldown: 0,
  },
  ground_breaker: {
    id: "ground_breaker",
    name: "Ground Breaker",
    description:
      "It leaps to where the foes stand thickest and smashes the floor: everybody close by takes {d30} damage and is stunned for 1.5s. Bosses and rares are hurt, but keep their feet. Again after {w18}s.",
    cooldown: 18,
  },
  // (The nine who have no looks for it yet: written, and nobody has them. data/promotions does not name them.)
  blast: {
    id: "blast",
    name: "Blast",
    description: "Its Fireball bursts where it strikes: everybody beside its target takes half of it.",
    cooldown: 0,
  },
  out_of_ashes: {
    id: "out_of_ashes",
    name: "Out of the Ashes",
    description: "Once a battle, the blow that would kill it burns it down to ashes instead. Out of them it stands up again with half its health, and the flames burn everybody close by for {d30}.",
    cooldown: 0,
  },
  ice_shield: {
    id: "ice_shield",
    name: "Ice Shield",
    description: "Ice grows round it and soaks {h50} damage. As long as it holds, whoever strikes the mage is slowed by 40% for 2s. Again after {w14}s.",
    cooldown: 14,
  },
  blizzard: {
    id: "blizzard",
    name: "Blizzard",
    description: "A snowstorm over half the field: for 5s everybody in it is hurt and slowed, and at the end whoever is still in it freezes for 2s. Bosses and rares do not freeze. Again after {w32}s.",
    cooldown: 32,
    castTimeSec: 1.2,
  },
  bouncing_bolt: {
    id: "bouncing_bolt",
    name: "Bouncing Bolt",
    description: "With too few foes for all five strikes its Chain Lightning comes back: it always strikes five times.",
    cooldown: 0,
  },
  thundercloud: {
    id: "thundercloud",
    name: "Thundercloud",
    description: "A black cloud hangs over the foes for 8s and strikes one of them every second for {d20} damage. Again after {w22}s.",
    cooldown: 22,
    castTimeSec: 1,
  },
  rising_power: {
    id: "rising_power",
    name: "Rising Power",
    description: "Every Arcane Barrage has one missile more than the last, up to seven.",
    cooldown: 0,
  },
  time_warp: {
    id: "time_warp",
    name: "Time Warp",
    description: "For 8s time runs faster for your whole warband: everybody strikes and casts a third faster. Again after {w26}s.",
    cooldown: 26,
    castTimeSec: 1,
  },
  back_to_dark: {
    id: "back_to_dark",
    name: "Back to the Dark",
    description: "Every kill hides it again, and the next strike out of hiding stuns like the first.",
    cooldown: 0,
  },
  death_blow: {
    id: "death_blow",
    name: "Death Blow",
    description: "A foe in reach that is below a fifth of its health dies at once. Bosses and rares take a triple blow instead.",
    cooldown: 2,
    castTimeSec: 0.5,
  },
  deep_poison: {
    id: "deep_poison",
    name: "Deep Poison",
    description: "Every stab puts more poison in the wound, up to five times.",
    cooldown: 0,
  },
  toxic_cloud: {
    id: "toxic_cloud",
    name: "Toxic Cloud",
    description: "It throws a flask where the foes stand thickest. The green cloud hangs there for 6s and poisons everybody in it. Again after {w14}s.",
    cooldown: 14,
    castTimeSec: 0.45,
  },
  decoy: {
    id: "decoy",
    name: "Decoy",
    description: "Whenever it hides, its shadow stands up as a demon and taunts the foes round it for 3s. Every {w8}s it does so in the middle of a fight.",
    cooldown: 8,
  },
  shadow_clones: {
    id: "shadow_clones",
    name: "Shadow Clones",
    description: "Every strike out of hiding leaves a shadow of itself that fights on. Up to three at a time, with little health.",
    cooldown: 0,
  },
  cleansing: {
    id: "cleansing",
    name: "Cleansing",
    description: "Its Blessing also takes fire, poison, slowness and fear off everybody it reaches.",
    cooldown: 0,
  },
  holy_ground: {
    id: "holy_ground",
    name: "Holy Ground",
    description: "It drives its weapon into the floor, and the floor round it glows for 8s: friends on it heal, foes on it burn. Again after {w24}s.",
    cooldown: 24,
    castTimeSec: 0.8,
  },
  prayer_shield: {
    id: "prayer_shield",
    name: "Prayer Shield",
    description: "Before a friend needs healing it shields the one most foes go for: the shield soaks {h30} damage. Again after {w12}s.",
    cooldown: 12,
  },
  great_hymn: {
    id: "great_hymn",
    name: "Great Hymn",
    description: "When your warband is hurt it sings for 5s, and every second everybody heals {h12}. Again after {w28}s.",
    cooldown: 28,
    castTimeSec: 0.4,
  },
  intercept: {
    id: "intercept",
    name: "Intercept",
    description:
      "Runs to a melee enemy that goes for one of your shooters or healers, or for anybody on your side under 70% health, and slams it with his shield for {d20} damage. It is dazed for 0.8s and must fight him for 4s.",
    cooldown: 10,
  },
  mercy: {
    id: "mercy",
    name: "Mercy",
    description: "A friend about to fall, under 30% health, is healed at once for {h64}, twice a Mend, wherever they stand.",
    cooldown: 15,
  },
  miracle: {
    id: "miracle",
    name: "Miracle",
    description: "Once a battle, when your warband is down to half its health, everybody still standing is healed to full.",
    cooldown: 0,
    castTimeSec: 1,
  },
  oathkeeper: {
    id: "oathkeeper",
    name: "Oathkeeper",
    description:
      "Once a battle, one of yours who would die does not: 1 health is left, and nothing can kill it for 3s. The Knight takes that blow himself, up to a third of his health, and whoever dealt it must fight him for 4s.",
    cooldown: 0,
  },
};
