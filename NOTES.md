# Developer Notes & Audit Findings

A running record of the codebase's state, gotchas, and things to watch when
extending the game. Last full audit: all 7 integrity checks passing, engine
type-clean under strict mode, determinism verified across every unit type.

---

## ✅ Checklist for adding a new unit

Two parts: **data** (stats + what the hub detail panel shows) and **behavior** (a
*kit*, if the unit does anything beyond attack + move). The hub detail panel
(`components/keep/KeepUnit.tsx`) is data-driven, so every unit must surface fully there.

1. **Stats** — define it in `data/units.ts` with full stats (hp, damage,
   attackSpeed, moveSpeed, range, role, color, accent). These render in the panel
   automatically. *Optional data-driven behavior* (no code): `basicShotRider` (an
   every-Nth-attack on-hit rider, like the Fire/Ice mages), `wardedAgainst`
   (status immunities, like the Aegis Knight), and `tags` (creature types —
   `"undead"`/`"skeleton"`; a skeleton carries BOTH. Tribal mechanics key on
   these — the Slime Knight's Absorb Bones eats `"skeleton"`-tagged enemies —
   so tag any new undead/skeletal monster or summon accordingly).
2. **Ability** — its `ability` MUST have a matching entry in `data/abilities.ts`
   (name / description / cooldown / `castTimeSec`). The panel reads
   `ABILITIES[def.ability]` (a missing entry crashes it), and the engine reads the
   cooldown + cast-time from it.
3. **Behavior — the kit.** If the unit does anything beyond a plain attack + move,
   write `engine/kits/<unit>.ts` and register it in `kits/UnitKit.ts` (keyed by
   `defId`). Implement **only** the hooks it needs and declare `roleClass`. The
   hooks: `onTick` / `onActTick` / `onReactTick`, `fireAbility` / `wantsToCast`, the
   HP-funnel hooks (`onDamaged` / `onWouldDie` / `onKill` / `modifyIncoming*`), the
   attack split (`onBeforeAttack` / `onBasicAttack` / `onAfterAttack`),
   `onProjectileHit`, `onChargeContact`, `onSpawn` / `onDeath`, and the death
   OBSERVER `onUnitDeath` (fired on every other living unit when anyone dies —
   the Slime Knight's Absorb Bones; the observer filters team/tags/radius itself). **Never edit
   `CombatSystem`/`AbilitySystem` per-unit** — they have no `defId` branches, and
   there is **no** `PASSIVE_ABILITIES` list: "passive" just means the kit defines no
   `fireAbility`. A pure-stat unit needs no kit at all. Copy an existing kit as a
   template; the interface lives in `kits/UnitKit.ts`, the design in `docs/adr/0001`.
4. **Traits** — add a `traits: [{ name, description }]` array so any passive/hidden
   behavior shows in the panel (e.g. Second Wind, Vanish, Frostbite). Pure-stat
   units can omit it.
5. **Test** — add or extend a spec in `engine/__tests__/<unit>.test.ts`.
   Does it shoot? Then it needs a projectile of its own as well (§6, "What flies").
6. **Visibility** — non-summon units appear in the hub automatically via
   `DECKABLE_UNIT_IDS` (everything not in `NON_DECK_UNITS`).
7. **Verify** — `npm run typecheck` + `npm test`, then open the unit's card in the
   hub and confirm stats, ability, and traits all show.

## ⚠️ Maintenance hazards (read before adding code)

### 1. Unit id ≠ display name for two units
The internal `id` and the player-facing `name` diverge here:

| internal id   | display name |
|---------------|--------------|
| `summoner`    | **Druid**    |
| `healer`      | **Cleric**   |

These were renamed in the UI but kept their original ids so saved decks
wouldn't break. **Always reference units by their `id`** (`"summoner"`,
`"healer"`), never by the display name. Several pieces of engine logic key off
the id literal (e.g. the UnitKit registry maps `"summoner"` → the Druid's kit).
If you ever add a unit, make the id match the name to avoid extending this trap.

### 2. Hardcoded unit-id checks in CombatSystem
**✅ MIGRATION COMPLETE** (`docs/adr/0001-unitkit-seam.md`): every unit's mechanics
moved into one kit under `src/engine/kits/` (or, for the Fire/Ice riders, into
`UnitDef` data) — **the whole list below is struck, and the cleanup shipped**: the
`dispatchAbility` switch, `tryCastAbility`/`fireCastAbility`, `PASSIVE_ABILITIES` /
`isActiveAbility`, the `AbilitySystem.wantsToCast` fallback, and `unitRoleClass`'s
ability heuristic are all deleted. Whether a unit has an active cast is now "its kit
defines `fireAbility`"; each kit declares its `roleClass`. Kept as engine plumbing
(field-gated, not `defId`): `stepCharge`, `stepArcaneBarrage`, and the free
`onProjectileHit` projectile resolver. All commits stayed digest-byte-identical.

Formerly gated by `defId` string literals in `CombatSystem.ts` (all now migrated):
- ~~`"summoner"` → Druid bear transform at 30% HP~~ — **migrated** to
  `kits/druid.ts` (onTick bear transform + guard-timer countdown, onActTick
  Rejuvenation, modifyIncomingHeal bear +50%, fireAbility Summon Wolves). First
  `onActTick` user: the seam now fires **post-idle** (after the target-dead
  idle-out, where an instant act needs a live target); the reactive **pre-idle**
  slot (Blink / Shadow Step) is a reserved call site, wired when Arcane/Trickster
  migrate.
- ~~`"ogre"` → Second Wind full-heal at 25% HP~~ — **migrated** to `kits/ogre.ts`
  (onDamaged + onWouldDie; Crushing Slam → fireAbility)
- ~~`"berserker"` → Bloodrage damage/speed scaling + melee Cleave (AoE swing)~~ —
  **migrated** to `kits/berserker.ts` (onTick Bloodrage, onWouldDie Last Stand,
  onKill Bloodthirst, onAfterAttack Cleave)
- ~~`"assassin"` → Vanish death-cheat~~ — **migrated** to `kits/assassin.ts`
  (onSpawn opening stealth + onBeforeAttack Ambush + onWouldDie Vanish). First
  `onSpawn` user — the hook is now wired in `MatchController.deploy` + the summon flush.
- ~~`"slime"` / `"slime_clone"` → split-on-damage and death explosion~~ —
  **migrated** to `kits/slime.ts` (onDamaged split → damageSpawns; onDeath burst)
- ~~`"aegis_knight"` → soaks magic, Backlash AoE, Warded~~ — **migrated** to
  `kits/aegisKnight.ts` (two-phase `modifyIncomingDamage` soak + `onDamaged` bank +
  `onAfterAttack` Backlash; `isMagicSource` moved into the kit). **Warded is now
  data-driven**: `UnitDef.wardedAgainst: StatusEffectType[]`, read in
  `StatusEffectSystem.applyEffect` — a static resistance, like `school`/`lifesteal`.
- ~~`"engineer"` → Field Repairs (defId-gated periodic heal of itself + nearby
  turrets)~~ — **migrated** to `kits/engineer.ts` (onTick Field Repairs on the 2s
  cadence + fireAbility Deploy Turret; covered by the digest guard via seeds
  777/999). `"turret"` → stationary (moveSpeed 0) ranged construct, summoned via
  Deploy Turret (a non-deck summon, like `skeleton`/`wolf`) — no kit of its own.
- ~~`"necromancer"` → custom dual-cast (Curse DoT / Terrify fear on one cast bar) +
  Raise Dead~~ — **migrated** to `kits/necromancer.ts` (onTick Raise Dead every 5s;
  onActTick runs the dual Curse/Terrify cast bar). The Necromancer OWNS its cast
  pipeline: its `onActTick` returns `true`, so the engine bypasses the standard
  cast-handling chain (and locks the unit while `castTicks > 0`) — the mechanism
  that lets `onActTick` serve both an instant act (Druid) and a full custom pipeline.
  Added `ctx.tick` to the AbilityContext (Raise Dead is synced to the global tick).
  Since 2027-01-01 he raises TWO at once: a `skeleton` in front and a `raised_archer` beside him, its own
  summon def in the Bonefields archer's pictures (`DRAWN_AS`; the monster `skeleton_archer` is untouched). With room for one
  only (he may have three, §4) he raises the sort he has fewer of. The Lich keeps raising one (`lichKit`), the Bonecaller too.
- ~~`"rogue"`~~ — **migrated** to `kits/rogue.ts` (onSpawn stealth + onBeforeAttack
  reveal + onAfterAttack Venom).
- ~~`"trickster"` → opening stealth + reveal-on-strike + re-cloak + Shadow Step~~ —
  **migrated** to `kits/trickster.ts` (onSpawn stealth, onTick re-cloak, onBeforeAttack
  reveal + re-cloak restart, **onReactTick** Shadow Step). Added the `onReactTick` hook
  — the **pre-idle reactive act slot** (fires before the target-dead idle-out, so it
  interrupts any nearby caster even when its own target just died), the first user of the
  slot reserved at the Druid. (The Arcane Mage's Blink later joined this same seam —
  `kits/arcaneMage.ts`.) The Trickster was the last stealther (Rogue
  already migrated), so the deploy-stealth `defId` branch in `MatchController` is now gone.
- ~~`"warrior"` → Whirlwind: its melee swing is replaced by an AoE spin — hits every
  enemy within melee reach (`range + radius`) for its damage and applies a
  refreshing bleed (poison-type DoT, non-stacking)~~ — **migrated** to
  `kits/warrior.ts` (onBasicAttack → true, replacing the swing with the spin + bleed;
  no lifesteal). `ability` slot stays the passive `whirlwind`.
- ~~`"ranger"` → Multishot: every second basic attack looses three arrows at once,
  each locked onto a different enemy in range (committed target + the two nearest
  others, nearest-first with a uid tiebreak). Against a lone foe only one arrow
  spawns, so it's an anti-swarm spread~~ — **migrated** to `kits/ranger.ts`
  (onBasicAttack → true, the every-2nd-shot spread). `ability` slot stays the
  passive `multishot`.
- ~~`"mystic_archer"` → Light/Dark form-tagged shots + on-hit stack/detonate
  resolution (`resolveMysticHit`) + Momentum~~ — **migrated** to
  `kits/mysticArcher.ts` (onTick Momentum recompute, onBasicAttack form shot,
  **onProjectileHit** Light/Dark stack+detonate+flip). Introduced the
  `onProjectileHit` kit hook — the *code-hook* half of projectile-on-hit,
  dispatched from `stepProjectiles` via the SOURCE unit's kit (keyed on the
  `mystic_shift` tag; the Ice/Fire *data-descriptor* half stays deferred to
  ADR-candidate 3). The Light/Dark stacks stay FLAT on the victim
  (`lightStacks`/`darkStacks`) — cross-unit state kept flat per the ADR's
  opportunistic fallback, not a `unit.kit` namespace. `ability` slot stays
  `momentum` (the headline passive in the UI; still explained by the Light Form /
  Dark Form *traits*).
- ~~`"hunter"` → Boar Companion (auto-summon) + Scatter Trap laying + Mend Beast~~ —
  **migrated** to `kits/hunter.ts` (onTick boar re-summon + trap laying via the new
  `ctx.spawnTrap`; fireAbility Mend Beast). Added `spawnTrap` to the ctx spawn family;
  the generic trap TRIGGER (stun on step-on) stays plumbing in CombatSystem over
  `state.traps`. **The Boar is now migrated too** (`kits/boar.ts`, below).
- ~~`"orc"` → Charge (arm) + `"boar"` → guard-charge (arm) + the `stepCharge`
  contact effect (Orc slam / Boar taunt)~~ — **migrated** via a charge-system refactor:
  `stepCharge` is now the shared, **defId-free** dash driver (field-gated on
  `chargeTicks`, like `stepArcaneBarrage`); the kits arm the rush (`kits/orc.ts`
  fireAbility / `kits/boar.ts` onTick, guarded to keep its old post-gate spot) and
  resolve the impact via the new **`onChargeContact`** hook. Orc `castCharge` left the
  dispatch switch. Guard-covered (Orc seed 20260626, Boar via the Hunter in 777/999);
  `orc.test.ts` + `boar.test.ts` added.
- ~~`"zombie_shambler"` → Numbing Bite~~ — **migrated** to `kits/zombieShambler.ts`
  (onAfterAttack: 30% move+attack slow for 2s). First UnitKit migration.
- ~~`"bloater"` → Putrid Burst: on death it ruptures — 30 AoE damage + a poison
  DoT to every enemy within 110px (same one-shot safety as the slime burst)~~ —
  **migrated** to `kits/bloater.ts` (onDeath, fired by the same seam as the Slime
  burst; not in the digest guard, so `bloater.test.ts` is its safety net). Depths
  tier-1 boss, never in a deck. (The Giant Rat is pure stats — no gate.)
- ~~`"arcane_mage"` → the Blink defensive teleport + the Arcane Barrage arm~~ —
  **migrated** to `kits/arcaneMage.ts` (onReactTick Blink on its own `blinkCooldown`;
  fireAbility ARMS the 3-shot volley). The Arcane Barrage **streamer**
  (`stepArcaneBarrage`, firing the queued missiles via `barrageShots`/`barrageTimer`/
  `barrageTargetUid`) **stays in CombatSystem** — it's field-gated on `barrageShots`,
  not `defId`, so like `stepCharge` it's engine plumbing the kit only arms (the same
  split as the Hunter's traps). Basic attack is the default ranged shot.
- ~~`"fire_mage"` / `"ice_mage"` → every-Nth-attack burn/freeze riders (the
  `onHitStunSec`/`onHitBurn` projectile fields set via `defId` in performBasicAttack)~~
  — **migrated**: the casts (`fireball`/`frost_blast`) moved to `kits/fireMage.ts` /
  `kits/iceMage.ts` (fireAbility), and the riders became **pure `UnitDef` data**
  (`basicShotRider: { everyNthAttack, rider }`, like `wardedAgainst`). The projectile now
  carries a generic `rider: ShotRider` descriptor — the DATA half of projectile-on-hit
  (the Mystic's `onProjectileHit` kit hook is the CODE half) — applied generically in
  `stepProjectiles`. The `fireball`/`frost_blast` impacts still resolve in the shared
  `onProjectileHit` resolver, keyed on the ability tag (like `arcane_barrage`). **This was
  the last per-unit `defId` branch — the migration is complete.**

This worked but wasn't data-driven — hence the UnitKit migration above (ADR
0001), which replaces the "consider a per-unit passive-traits field" idea with
one stateless kit per `defId` behind a seam.

### 3. Ability slot vs. passive properties
`lifesteal` started as an *ability* but is now also a unit *property*
(`def.lifesteal: number`). The Orc has `ability: "charge"` AND `lifesteal: 0.4`.
**Passive vs. active is now decided by the kit, not an allowlist:** a unit has an
active cast *iff* its kit defines `fireAbility`. The old `PASSIVE_ABILITIES` set /
`isActiveAbility` footgun (remember-to-add-your-passive-or-it-wastes-cycles) is
GONE — a passive unit simply has no `fireAbility`, so the cast seam skips it. (The
Arcane Mage is an example of a unit with two abilities: an *active* slot — Arcane
Barrage via `fireAbility` — plus a *second* one, Blink, that runs off its own
`blinkCooldown` in `onReactTick`.)

**The `lifesteal` filler convention is display-load-bearing:** summons and Depths
monsters use `ability: "lifesteal"` as a "never casts" placeholder, and
The info panel HIDES that slot unless the unit actually sets `def.lifesteal` (only
the Orc does). So a monster's real kit must live in `traits` — which the
Compendium's lore page shows — and giving a unit the lifesteal slot without
`def.lifesteal` means it displays no ability at all (correct for monsters,
a bug for a deckable hero).

### 4. Three places for each unit that calls somebody (`engine/Called.ts`, since 2027-01-01)
Asked for: "allow each unit to have a maximum of three units at a time everywhere". A unit of a warband, ours or the arena's
other one, has three places of its own; until then the whole side shared three (`activeCaps[team] + 3`) and a second summoner
called into the void. `flushSpawns` counts by `spawnedBy`, and **everything a unit calls counts**: wolves and turrets, but the
Mage's ghosts, the Warlock's demons and the Trickster's shadows too. What a boon of Endless sends along (`Unit.boonPet`) is
nobody's and is not counted.
- **Nobody calls in vain**: with three up the Druid, the Engineer and the Warlock do not begin the cast (`hasPlace`), they fight on.
- **Warlock**: once he has the Call of the Rift he keeps one place for it (two imps at the most) and picks among the demons there
  is room for. **Trickster**: three clones up and its demon due, the weakest clone falls apart for it.
- **The Slime Knight** coming back is not called by anybody, so a full field no longer keeps it away.
- **A horde's monsters are not meant**: what they call in shares the room of their side, as before: three over its concurrent cap
  (dungeons 7, so 10; slimes and bloatlings five over), `most` with a key (9) and in Endless (20).
- Measured (Hard and Elite, three dungeons, rooms and bosses; arena; Endless), before and after: one summoner the same; Necromancer +
  Druid + Engineer on Elite bosses 50 → 92 %, in the arena 50 → 75 %, Endless wave 54 → 73; four of them 41 → 74. Warbands of as many
  Legendary heroes without a summoner: 92 %, 63 %, 69; so they have caught up, not run ahead.
- **Three quarters of the life in its row** (`CALLED_LIFE`, the same day: "scale down summons a bit make them more fragile except for the
  warlocks legendary rift summons"): everybody a warband's unit calls, blows untouched; not the rift's demons, not the Slime Knight's blobs.
  It is taken in `flushSpawns`, not in the rows: the Ancient Automaton builds the same turret, the rare Archmage splits into the same image, the
  Lich raises the same bones. The wolves and turrets of the boons (`PET`) a quarter less too. Words that name a helper's health count it in
  (the turret's 53, the Mage's ghosts). Measured, 18 fights a cell, before and after: Necromancer + Druid rooms 94 → 78 % on Hard and
  94 → 83 % on Elite, arena 90 → 83 %; three summoners Elite bosses 89 → 83 %; the rest within chance, a few points of health less at the end.
- Speed at its worst (four Legendary summoners, both companion boons, 16 foes, phone size, the processor slowed down six times): 32
  frames a second; 55 with the starters.

### 4b. Depths floor rebalance (2026-07-05) — how the difficulty is tuned
Two dials in `data/depths.ts`: `waveBudget` (25 + 3×floor — LENGTH) and
`floorStatMultipliers` (+8% HP / +5% dmg per floor past 1, linear — DIFFICULTY;
applied at spawn in `WaveController`, bosses included, so bestiary stats stay
floor-1-true). Boss floors keep 70% of budget as fodder (halving it made floor
5 EASIER than floor 4). Depths runs on `DEPTHS_MATCH_TIME_SEC` (300s) because
timeout-while-outnumbered = defeat. Headless winrate sweep (starter deck,
30 seeds/floor, harness pattern: deploy 4 + tick to terminal): floor 1
100%/82%HP → floor 3 100%/63% → floor 4 77%/34% → floor 5 80% (starter) but
37% (knight/warrior/healer/fire_mage) — deck choice brackets the boss coin
flip. Bloater was buffed 380hp/16 → 800hp/28 as part of this. If you retune,
re-run a sweep like that rather than eyeballing. The reusable harness now lives
at `engine/__tests__/winrateSweep.test.ts` (SKIPPED by default; `SWEEP=1 npm
test -- winrateSweep`) — it sweeps every dungeon×floor at a chosen level/gear
tier and prints winrate tables. Prefer it over hand-run drivers.

Sloughing Mass (2026-07-05): the Bloater then gained the Slime's split — a
Bloatling (200hp/14dmg, `bloatling`, weaker Putrid Burst) sloughs off at each
25% HP threshold, up to 3. That's ~600 effective HP + 3 extra bursts on top of
the numbers above, so the floor-5 winrates in the sweep are now stale — re-run
before retuning anything in this tier. Bloatlings spawn at BASE stats (no
floor multiplier — the kit's `spawnUnit` path is floor-blind, same as every
summon), and they share the slime-clone's raised summon-cap headroom (+5) in
CombatSystem so splits aren't swallowed on a crowded boss floor.

### 4c. Boss-floor wave gating (2026-07-06) — the boss is a climax, not a swarm
On a boss floor the fodder no longer shares the field with the boss. The
`WaveController` (`engine/WaveController.ts`) is a small state machine for boss
floors: the whole fodder pool must be fully CLEARED (no living enemies) before
anything else; then the rare one (if it rolled) enters ALONE, then the
boss. The rare
and the boss are each preceded by a ~2s telegraph banner (`BOSS_TELEGRAPH_SEC` /
`BOSS_BANNER_SEC`, `data/depths.ts`): `state.waveBanner` (a `WaveBanner`) rides the
snapshot to `WarHud`'s centered banner. Its great letters come from `battle/art.ts` `word()`, which
needs room for tails (g, j, p, q, y): with capitals' rows only, "Apex Beast" crashed the screen. Non-boss floors keep the
continuous trickle (`stepTrickle`). Invariants preserved: monster composition +
spawn positions are byte-identical to the old single-queue build (SAME RNG call
order — only the pacing changed), and the un-spawned boss still counts as an
`enemyReserve`, so the win check never fires during the telegraph lull. Applies to
every dungeon's boss floors, the Depths included. Knobs: `BOSS_TELEGRAPH_SEC` /
`BOSS_BANNER_SEC`. Tests: the `depths.test.ts` boss-floor drain helpers now CLEAR
the field each step so the gated fodder pool / rare / boss advance (a static drain
stalls forever); the "boss-floor pacing" describe covers the gated pool +
rare→boss telegraph order. ⚠ Banner display is timed in SIM TICKS, so at
3× the on-screen flash is ~1/3 the wall-clock time (a screenshot-capture gotcha).

### 4d. Progression retune (2026-07-13) — the whole chain is now winnable
The `winrateSweep` harness revealed the post-Depths chain was tuned for a
near-max warband: at "just-arrived" power every themed dungeon swept **0–6%**,
and **every boss floor swept 0%** — a 4-unit deck cannot beat a sustained cap-12
swarm below legendary gear. (The old Depths-only sweep never caught this.) The
retune brings the chain to a smooth, monotonic-ish ramp that a leveled/geared
warband clears, keeping the swarm feel and a real grind. Levers pulled (all
sweep-tuned — re-run `SWEEP=1 npm test -- winrateSweep` before touching them):

- **Enemy active cap `12 → 7`** (`constants.ts` `DEPTHS_ENEMY_ACTIVE`) — the
  single biggest lever. 4-vs-12 was unwinnable at mid power regardless of level;
  4-vs-7 keeps the horde feel and is beatable. (Summon-cap headroom rides it:
  `flushSpawns` cap = `activeCaps + 3` = 10, so Bloater/Slime splits still fit.)
- **Wave budget `25 + 3f → 20 + 2f`** (all dungeons' `budgetBase`/`budgetPerFloor`
  in `dungeons.ts`) — shorter floors, so a 4-deck isn't grinding a sustained swarm
  long enough to lose the attrition war on F2–F4.
- **Floor scaling `0.08hp/0.05dmg → 0.06hp/0.04dmg`** (`depths.ts`
  `DEPTHS_HP_PER_FLOOR`/`DMG`) — the per-floor multiplier compounds with the
  elite-level bake on bosses; at 0.08 deep-floor boss HP was inflated so far that
  mid-tier boss floors were 0% even at their intended gear.
- **Boss-floor fodder share `0.7 → 0.45`** (`depths.ts` `BOSS_FLOOR_FODDER_SHARE`)
  — the boss is the climax, not a fodder slog; the warband reaches it fresher with
  time to burn its HP. (This re-introduces the "boss floor can be easier than the
  floor before it" the old note warned about — accepted: the boss, not the horde,
  is the point.)
- **Bonefields roster thinned** (`skeleton_archer 2→3`, `bonecaller 4→5` cost) —
  it was a pathological outlier (cheap ranged + raise-dead = a self-replenishing
  kiting swarm, harder than the all-melee Wilds after it).
- **Two Stage-B boss mechanics softened** as over-tuned initials: Dire Alpha howl
  fear `1s → 0.5s` (a full fear chain-locked the player out of damaging it),
  Elder Treant Regrowth `2.5%/s → 1.5%/s` (was an un-burstable wall; burning still
  stops it entirely).

Post-retune sweep (representative deck knight/fire_mage/berserker/healer, level
descent-modeled `min(10, monsterLv+1+floor)`, gear per tier; 16 seeds/cell —
winrates, not exact):

| dungeon (gear) | F1 | F2 | F3 | F4 | F5 boss |
|---|---|---|---|---|---|
| depths (none) | 100 | 100 | 100 | 100 | 100 |
| bonefields (none) | 94 | 69 | 63 | 56 | 94 |
| wilds (none) | 100 | 100 | 75 | 31 | ~20* |
| overgrowth (rare2) | 100 | 100 | 88 | 63 | ~20* |
| sealed_vault (rare2) | 94 | 75 | 31 | 6 | 63 |
| deep_forge (epic1) | 100 | 75 | 63 | 13 | 31 |
| eclipse_spire (epic1) | 100 | 88 | 50 | 13 | ~10* |
| fallen_cathedral (leg1) | 100 | 100 | 100 | 100 | 75 |
| rogues_den (leg1) | 100 | 100 | 100 | 94 | 31 |

Still-open tuning (left for the next sweep pass — the harness is the tool): a few
boss floors (*wilds/overgrowth/eclipse_spire, Rogue's Den's Bandit King) are a
notch too hard for their intended gear tier — they read as a "farm one more gear
tier" gate rather than a coin-flip, which is a legit grind gate (replay chests +
shop + quest board feed the gear), but ~40–50% would be nicer. Sealed Vault's
F3–F4 dip is partly intended matchup (its horde is all `school:"magic"` — the
Aegis Knight's soak is the answer, which a generic sweep deck lacks).

### 4e. Economy + acquisition retune (2026-07-13)
- **Replay gold scales with dungeon depth** (`economy.ts` `replayGoldFor`, by the
  dungeon's Normal level; Depths 24 → forks 100), so farming the late chain stays
  worthwhile.
- **Boss-replay chests** (`economy.ts` `BOSS_CHEST`, since 2026-12-28; it was a 40 %
  chance before): a beaten boss leaves the chest of the MODE every time, with a piece
  of gear for certain and the signature-line roll intact. See §4o.
- **Starter is all-rare** (`STARTER_UNIT_IDS` knight/healer/archer/mage, picked by the user
  2026-12-28; the Warrior went to The Depths as its gift, in the Cleric's place; save v25 lets
  whoever played before keep the Warrior, and the Cleric comes on top) and
  **every dungeon gifts a unit on a first clear** (`Dungeon.milestoneUnlocks`,
  `floor → unitId`, read via `milestoneUnlocksFor` — a dungeon owns its own
  facets). INVARIANT (rewards.test): a unit a dungeon's fusion quest REQUIRES is
  a starter or gifted at/before that dungeon's quest — you always own the key
  before the lock. Save **v12** retro-grants gifts for cleared floors
  (`persistence.migrateSave`).
- **A dungeon owns its facets** (`data/dungeons.ts`): `bossChestTier`,
  `capstone`, and `milestoneUnlocks` live on the def (they used to be parallel
  `Record<dungeonId, …>` maps in `meta/rewards` + `meta/economy`). The facets
  that CAN'T move — `DUNGEON_TRACKS` (audio/music), the books' `SCENES`
  (compendium), `WORLD_POINTS`/`LANDS` (atlas) — all sit in layers that
  import `data/dungeons`, so moving them would cycle. Every one of those lookups
  **falls back silently** (Depths music, no scene, no pin), so
  `data/__tests__/dungeonFacets.test.ts` asserts each dungeon has an entry.
  **Adding a dungeon? A red line there is the checklist.**

### 4f. Bespoke boss kits (2026-07-13) — engine-contract changes
The 10 copy-paste boss/rare kits (`abomination`/`dire_alpha`/`elder_treant`/
`rune_golem`/`forge_golem`/`bandit_king` bosses + `apex_beast`/`wildheart`/
`ancient_automaton`/`eclipse_herald` rares) each got a purpose-built kit
(`engine/kits/*.ts`, registered in `UnitKit.ts`). Three contract changes worth
knowing:
- **Traps carry a rider now.** `Trap` gained `rider?: ShotRider` + `sourceUid?`
  (`types/index.ts`); the trigger in `CombatSystem` applies the rider via the
  shared `applyItemRider` when present, else the default 7s stun. Absent field ⇒
  the Hunter's stun trap is byte-identical. Lets the Forge Golem lay burn vents
  with no defId branch.
- **Two new flat Unit fields**: `bossPhase` (HP-threshold phases fired — Dire Alpha
  howls, Rune Golem plate shatters, Bandit King smoke, Apex Beast one-shot Pounce
  marker) and `bossStacks` (Apex Frenzy per-kill ramp). Init 0 in `createUnit`;
  the ADR's opportunistic-flat-field convention.
- **Seraph resurrection widened**: `fallenHero()` now skips only `SUMMONED_UNIT_IDS`
  (was deckable-only), so the `fallen_seraph` boss revives its fallen MONSTER
  wave-mates (its signature moment) while the player Seraph is unchanged in
  practice. `bossRevamp.test.ts` covers all 10 kits + the trap rider + the rez.
- **`onSpawn` gotcha**: `WaveController.spawnMonster` does NOT call `kit.onSpawn`
  (only deploy / summon-flush / endless do). Dungeon boss/rare openers must arm
  themselves elsewhere (Apex Beast's Pounce uses a `bossPhase` one-shot in
  `onBeforeAttack`, not `onSpawn`). The Silencer's opening stealth is a
  pre-existing casualty of this — unrelated to the revamp.

### 4g. Endless deep retune (2026-07-28) — the sweep baseline
*(Superseded by 4r, 2027-01-01: the curve, the boon numbers and the win rates here are history; the reasons still hold.)*

A playtester reported a hard wall at wave ~40 with "no ramp up after that".
Confirmed, measured, and now reproducible: **`src/engine/__tests__/endlessSweep.test.ts`**
(SWEEP-gated, sibling of `winrateSweep`). The 2026-07-11 retune's 320-run sweep
lived in a scratchpad and was never committed, which is exactly why this
regressed unnoticed — this one is in the repo. Shared scaffolding (gear ladder,
player-power tiers, percentile helpers) lives in `__tests__/sweepKit.ts`.

```bash
SWEEP=1 SWEEP_ONLY=shape npm test -- endlessSweep   # curve table, instant, no sim
SWEEP=1 npm test -- endlessSweep                    # full matrix + ceiling (~2 min)
```

**The diagnosis.** `endlessWaveStatMultipliers` multiplied its curve by a doubly
exponential deep term, `(1.05 + 0.01·(w−25))^(w−25)`. What matters is not its
size but its *slope*: the waves a stronger warband buys is `≈ ln2 / L′`, where
`L′` is the local net growth rate at the death point.

| wave | 25 | 30 | 35 | **40** | 45 |
|---|---|---|---|---|---|
| waves bought per 2× warband | 17.1 | 2.3 | 1.5 | **1.1** | 0.9 |

At wave 40 **doubling your warband's power buys one wave**. That is the wall, and
it's why no amount of levelling or gear helped.

**Baseline (4 decks × 3 power tiers × 5 pick policies × 8 seeds, + a 40-seed
ceiling probe).** Starting power moves the *floor* enormously and the *ceiling*
not at all — fresh/balanced/first-pick medians ~11, maxed/elite/oracle ~41, but
every cell lands in 36–41 regardless. The ceiling probe is the clearest picture:

```
median 41, p75 43, p90 44, max 77
38,39,39,39,39,40,40,40,40,40,40,40,40,40,40,40,40,40,41,41,41,41,41,41,41,
41,41,41,43,43,43,43,43,43,43,44,44,45,57,77
```

37 of 40 seeds inside 38–45. A distribution with no tail *is* a wall, whatever
the median says.

**Secondary findings the baseline surfaced:**
- **13–25% of runs die to `timeout`, not to damage** — the run ends on the 120s
  wave clock while the warband is still alive. But mean wave duration is only
  13–23s, so this is not general slowness: it's a stalemate (nothing killable in
  reach) and it reads to a player as a completely arbitrary death.
- **A shipped crash**, found on the harness's first full run: a flat kit
  damage-reflect traded against fractional thorns recursed until the stack blew.
  Fixed in `CombatSystem` (`MAX_DAMAGE_CHAIN`) — see the commit and the
  `invariants.test.ts` regression. Reachable in the Overgrowth too, not just
  Endless.
- **Harness gotcha**: with the default `SWEEP_SEEDS=8`, `p90` and `max` are the
  same order statistic. Read `p75` for the body of the distribution, or raise the
  seed count.

### 4h. Endless deep retune (2026-07-28) — what shipped and how it's tuned
*(Superseded by 4r, 2027-01-01: the curve, the boon numbers and the win rates here are history; the reasons still hold.)*

Five changes, in the order they were made and swept (each re-swept on its own so
every movement is attributable):

1. **The curve** — `endlessWaveStatMultipliers` is now a true exponential
   (`1.045` hp / `1.031` dmg per wave, tracking the old curve within a few percent
   through wave 25) × a late super-exponential closer `exp(K·o·(o+1)/2)` past
   `ENDLESS_SURGE_START`. The per-cycle `step` term is gone (it only added a
   sawtooth). **Two knobs: `SURGE_START` sets where the median lands, `SURGE_K`
   sets the spread.** Small K = long tail; the old curve's effective K was ~4×
   today's, which is what collapsed everyone onto wave 40.
2. **The wave clock is a stall detector**, not a DPS check. It refreshes whenever
   the warband makes progress — measured as a high-watermark of enemy HP *removed*
   (`maxHp − hp` summed), which is what makes it work on a BOSS wave where there
   is only one thing to kill. A fresh spawn contributes 0 so the trickle can't
   fake progress; watermarking means a boss that heals back everything you land
   correctly never registers. Absolute 480s per-wave ceiling behind it.
3. **Flat boons scale** with the wave (two anchors, `endlessBoonDefenseScale` /
   `endlessBoonOffenseScale`). The controller stores an UNSCALED base and rebuilds
   the live value at each wave start — so `applyWaveStartBoons` is now the single
   writer for `waveShield`/`regen`/`killHeal`/`onHitRiders`. **Bounty Hunter is
   the exception**: permanent max HP per kill can't ride the enemy curve without
   compounding into invulnerability, so it became a % of the killer's own max HP
   with a per-wave cap.
4. **Rarity odds keep climbing** past wave 11 instead of freezing, plus a
   `mythic` tier and a `minWave` gate.
5. **Reroll / skip / five deep-tier boons.** `ascendant` is the tail-maker — the
   only boon that raises the warband's growth RATE rather than its level.

**Final calibration (`SURGE_START` 22, `SURGE_K` 0.013).** Ceiling probe = elite
deck, maxed level/gear/commander, perfect drafting, 40 seeds:

| | baseline | after |
|---|---|---|
| median | 41 | 55 |
| p90 | 44 | 71 |
| max | 77 | 107 |
| spread | **38–45** | **45–107** |
| ended by timeout | 5% | 10% |

The spread is the whole point — 7 waves of tail became 62. Across the matrix,
weak drafts land ~35–45, competent mid-power runs ~40–62, god-runs 70–107.

**Retuning it later:** run `SWEEP=1 SWEEP_ONLY=shape` (instant) for the curve
table, then the full sweep. Move `SURGE_START` for the median and `SURGE_K` for
the spread, one at a time. ⚠ **Anything that buffs the player moves the median a
long way** — adding the boon changes above pushed every run past the harness's
120-wave cap and needed K to go from 0.005 to 0.013. Always recalibrate LAST.

### 4i. The Legendary Reliquary + the Endless wave-100 capstone (2026-07-28)
A sixth chest tier above `dragon`, and the run-completion that pays it.

**`legendary` is deliberately NOT in `CHEST_TIER_ORDER`.** That array drives
`bumpChestTier`, and Elite content bumps **+2** — an Elite Spire first clear
would otherwise hand out the capstone chest routinely. Excluding it means no
bump can ever climb in; the tier is reachable exactly two ways:
- clearing `ENDLESS_FINAL_WAVE` (100) in Endless, and
- the boss of a key, by `relicChance` (§4o; until 2026-12-28 it was 1 in 2000 on any
  dungeon chest, and the month's last quest paid one).

The prize lives **inside** the chest (2500 gold, 50 shards, a guaranteed
legendary-quality item, a guaranteed unit) rather than alongside it, so it pays
identically from either source. The roll has its own XOR-salted stream (`RELIC_SALT`
— the house idiom, cf. `0x5eed` Lucky Coin), so it perturbs neither the coin roll nor
`rollChest`'s stream. (`bumpChestTier` leaves the tier alone: a Lucky Coin used to
make a wooden chest of it.)

**⚠ Two places a new chest tier breaks WITHOUT a compile error:**
`quests.ts` `VALID_TIERS` (a whitelist — an omission silently nulls persisted
quest rewards on load), and its picture, `public/sprites/chests/<tier>.png`
(`assets/chestPixels.ts` just draws nothing until one arrives).

**The capstone, and why it can't cause an accidental victory.** Endless was
architecturally forbidden from resolving to `victory`: `reservesSentinel` pins
`enemyReserves` to 1 so the "enemies dead AND no reserves" check can never fire
(the field is genuinely empty at every intermission). That sentinel is
**unchanged** — the capstone victory is set *explicitly* by
`MatchController.finishEndless()`, never inferred from the field, so the mid-run
protection still holds by construction. The check also sits **before** the
wave-clock intercept, or the 480s hard cap would steal a slow capstone kill.

Clearing wave 100 doesn't force a stop: declining simply never calls
`finishEndless`, the waves continue, and the results card still reads
"conquered" because it keys off the **wave count**, not the phase.

Repeatable on purpose — at ~3.5% of runs even at max power it can't be farmed.

**Testing gotcha:** god-mode healing alone canNOT drive a run to wave 100 —
first-offer drafting leaves the warband unable to out-damage a wave-88 horde and
the stall detector correctly ends the run. The capstone specs fell every monster
on spawn; they test the plumbing, not combat.

### 4j. Mythic boons (2026-07-28) — the first tier tuned to a MEASURED target
*(Superseded by 4r, 2027-01-01: the curve, the boon numbers and the win rates here are history; the reasons still hold.)*

The old top boon tier was renamed **mythic → legendary** (so the word matches
units, items and chests), and a genuinely rarer **mythic** tier sits above it.
Ladder: common → rare → epic → legendary → mythic.

Mythic is the only content in the repo designed against a number rather than a
feel: the brief was "raise the chance of reaching wave 100 by ~10 points". The
`endlessSweep` ceiling probe prints reach odds directly, so it was tuned by
measurement (200 seeds per iteration, best-play `greedy` policy, max power):

| | before | after |
|---|---|---|
| reach wave 100 | 3.5% | **12.0%** |
| reach wave 90 | 8.0% | 22.5% |
| reach wave 70 | 34% | 61% |
| runs that never ended | 0% | 0% |

Three boons, each attacking a different reason deep runs end — **Apotheosis**
(outgrows the curve: Ascendant's mechanic at ~2× the slope), **Undying Legion**
(refuses to lose bodies: raises *every* corpse each wave), **Worldbreaker**
(ignores how fat the horde got: rends a % of the target's max HP).

**⚠ THE LESSON, worth more than the numbers.** Worldbreaker's first cut was an
uncapped % of max HP. That makes **time-to-kill independent of enemy HP**, which
silently deletes the entire HP half of the difficulty curve — measured, **69% of
god-tier runs sailed past wave 300 without dying**, i.e. the immortality problem
the whole curve design exists to prevent. It now caps at `MAX_HP_REND_CAP_MULT`
(2×) of the hit it rides on, which keeps the flavour while leaving time-to-kill a
growing function of enemy HP.

**Any future enemy-relative effect (% max HP, % current HP, flat-per-enemy true
damage) has this same failure mode and must be bounded by something the PLAYER
scales, not the enemy.** A fixed-rate player buff always loses to the
accelerating surge; an enemy-relative one does not.

### 4k. Sweep policies — the archetypes were a strawman (2026-07-28)
*(Superseded by 4r, 2027-01-01: the curve, the boon numbers and the win rates here are history; the reasons still hold.)*

The sweep's drafting policies scored `rarityScore` (0–4) **plus +10 for matching
the build's preferred axis**. Fit therefore outranked rarity by miles: `bruiser`
would take a **common** damage boon over a **mythic** Apotheosis. No player
drafts that way, and it made both archetypes look unplayable.

Fixed by scaling rarity ×10 and capping the fit bonus at `FIT_BONUS` (4) — always
less than one rarity step, so preference breaks ties between comparable cards but
never argues you out of a rarer one. Also added three **hybrid** policies that
steer toward whichever axis the warband is currently short of (using the `owned`
list, which had been threaded through the policy signature and never used).

Reach-wave-100 odds, 200 seeds each, max power — **no balance change between
these two columns, only the scoring fix**:

| policy | before | after |
|---|---|---|
| hybridOff (2:1 offence, mixed) | — | **26.5%** |
| turtle | **0%** | 17.5% |
| hybrid (self-correcting) | — | 17.5% |
| bruiser | **0%** | 16.5% |
| hybridDef | — | 15.5% |
| greedy (chase rarity) | 14.5% | 14.5% |
| first (take the leftmost) | 12.0% | 12.0% |
| oracle (rigid "best boons" list) | 4.0% | 4.0% |

**This reversed a conclusion I had already written down.** On the old numbers the
two dumbest policies won and I recorded that drafting "punished thinking". It
doesn't: a thought-out mixed build (26.5%) nearly doubles naive rarity-chasing
(14.5%). The earlier finding was an artifact of the broken scoring.

`oracle` is now the worst policy in the set and that is *informative*, not a bug:
following a fixed preference ranking regardless of what your warband lacks loses
badly to adapting. The ceiling probe's default moved from `oracle` to `hybridOff`
so the headline number reflects good play.

⚠ **Before concluding anything from a sweep policy, check the policy is a fair
model of a player.** A balance number is only as honest as the behaviour it
assumes.

### 4l. Endless audit 2 (2026-07-28) — a bounded economy, and toughness that isn't HP
*(Superseded by 4r, 2027-01-01: the curve, the boon numbers and the win rates here are history; the reasons still hold.)*


The report: *"too easy from wave 1–88, then the scaling got to insane numbers."*
Both halves were the same defect — the curve's growth RATE climbed linearly and
forever, so it was flat for a strong warband until the mid-30s and then ×7.8e13
by wave 88, past the point where enemy `maxHp` is even an exact integer (2^53
lands at waves 85–89). Three things came out of fixing it, and two of them
contradicted the plan we started from.

**1. Player power is now BOUNDED, and that is what lets the curve be gentle.**
Every previous version of this curve ended in an accelerating "closer", justified
by: a boon arrives every wave, so against any FIXED rate a stacked build wins
outright and the run never ends. That was true *of an unbounded boon economy*.
Now every boon completes — `maxStacks` ranks, each buying an ascending share
(25/35/40) of the headline on its card, and the copy that reaches 100% is the
last ever offered — the two rate boons have `capPct`, Bounty Hunter has a
RUN-total cap (the per-wave cap bounded nothing; +25% a wave is still an
exponential), and **one legendary plus one mythic is the entire deep allowance**.

⚠ Excluding a tier from the offer POOL is not enough. The weight stays in the
table, and every roll landing on the dead tier falls through `rollBoonOffers`'
empty-candidates fallback — a flat draw across everything that ignores the rarity
curve and can deal a *mythic* on a legendary roll. Zero the weight and
redistribute (`boonRarityWeights(wave, closed)`), with the pool filter as belt.

⚠ A deep run now genuinely EXHAUSTS the pool, around wave 70. That is the
intended terminal state, not a bug — but anything that drives a run in a loop
(the sweep harness, the spec drive helpers) must handle an empty offer set by
skipping, or it stalls in an intermission it can never answer and reports every
seed at the same wave with cause `tickcap`. That reads exactly like a difficulty
wall and is nothing of the kind. It cost an hour.

**2. Small numbers and a wave-70 death are incompatible — by scaling HP.** The
ceiling probe was blunt: at ×30-by-wave-100, EVERY seed at EVERY power tier, with
even the deliberately-bad `first` drafting policy, ran to the harness cap and
never died. A maxed warband (lvl 30 + three legendary items + full commander) is
~2000× a bare one, so nothing below ~×1000 enemy stats kills it, and ×1000 on the
HP bar is a boss with millions of HP.

The way out is to stop printing it all on the bar. `endlessWaveToughness` splits
the curve into visible HP and hidden **damage mitigation**, with
`shownHpMult / damageTakenMult` exactly equal to the curve's multiplier — so
effective toughness, time-to-kill, pacing and every sweep number are unchanged
(measured: median 117 → 112, inside noise) while a wave-70 boss reads 143k
instead of 8.5m.

⚠ **Mitigation has a hard ceiling of ~80×, and it is not a taste call.** Damage
is rounded to whole numbers at the funnel; push reduction past that and an
ordinary hit rounds to ZERO and the monster is literally unkillable. Lifting it
means making damage fractional first. Known side effect: lifesteal and thorns are
percentages of damage *dealt*, and dealt damage is now the mitigated number, so
both are worth less deep. The sweep is tuned with that in place.

**3. More monsters, not bigger ones — but it saturates.** (Numbers superseded by 4r: 12 → 20, budget cap 180.)
The horde thickens with depth (8 → 14 concurrent, budget cap 40 → 120). Concurrency is the pressure dial,
but it only bites once the budget can field that many bodies: with 40 points in
the queue there were never 14 monsters to have on the field, and raising one
without the other did *nothing*. It also saturates around 14 regardless —
`MAX_MELEE_SURROUND` is 3, so against 4 units only ~12 melee attackers can ever
be swinging. Swarm size cannot substitute for stats past that point.

**Calibrated** at 100 seeds, `hybridOff`, elite deck, maxed power:
`median 77, p75 87, p90 97, max 122 | 54% wipe / 46% timeout / 0% capped`,
reach odds w70 65% · w80 42% · w90 18% · **w100 7%** — against a brief of median
65–80 and ~10% reach-100. Rates: warm-up 0.035 to wave 10 (waves 1–9 are
byte-identical to before, so a fresh warband's opening is untouched), ramping to a
0.114 peak at wave 32, easing to 0.155 forever. **Peak sets the median, sustain
sets the tail** — they are the two knobs, and the response is steep: 0.112 → 0.130
moved the median from 89 to 44.

**THE INVARIANT THAT REPLACES THE OLD ONE**: player power must stay bounded. Any
new boon, item or kit granting SUSTAINED per-wave growth with no ceiling breaks
the termination argument outright and re-opens the immortal-run hole this mode has
now fallen into three times. Cap it at the source; do not answer it by steepening
the curve.

Replay note: old recorded runs no longer replay byte-identically (the offer
sequence changes once a tier slot is spent). Accepted — solo game, no user-facing
replay viewer, and nothing pins old logs.

**The stall clock stays — measured, not assumed.** It was ending ~46% of runs,
which looked like the "dying while winning" failure §4g warns about, so it was
put on trial properly:

| experiment | median | outcome |
|---|---|---|
| clock disabled entirely | **77** | 0% timeout, but **25% of runs never terminate** |
| stall 45s → 120s, cap 480s → 900s | 74 | 46% → 33% timeout |
| mitigation removed (diagnostic) | 61 | 46% → **8%** timeout |
| damage carry, clock untouched | 74 | 46% → 34% timeout |
| carry + stall 110s / cap 900s | 74 | 33% — *doubling the window bought nothing* |

Three things fall out, and the first is the important one. **The clock was never
deciding where runs end** — the median is 74–77 in every row, including with the
clock switched off. It only decided how the ending was LABELLED. Second, most of
those timeouts were an arithmetic artifact, not a difficulty wall: sub-point hits
against 98%-mitigated monsters rounded to zero, so the warband literally could not
damage them (see the carry note in `dealDamage`). Third, what survives is a real
deadlock — a warband too weak to clear the wave that also refuses to die — and
more time provably does not resolve it, so a SHORTER clock is strictly better UX
than a longer one. 45s/480s kept.

⚠ The damage carry is **opt-in per unit** (`Unit.carryDamage`), not global. The
global version is defensible arithmetic and it fixes Endless just as well, but
measured over 80 seeds it moved Depths boss-floor winrates by 1–4 points. A fix
for one mode must not quietly retune two shipped ones — with the flag scoped, the
whole-dungeon winrate sweep is byte-identical to before the change.

Still open, if the 34% ever feels bad in play: the endless HUD never shows the
wave clock at all, so a run ending on it is unexplained from the player's side.
Surfacing the stall countdown once it starts running would turn it from a
mystery into a fair warning — that is a presentation fix, not a balance one.

### 4m. Boss moves (2026-12-26) — announced first, more of them on Hard and Elite
Until now a tier only raised monster levels. A boss now also has big moves: one in every
mode, a second on Hard (since 2026-12-28 on Normal too, below half his life), a third on Elite (approved list in `progress.md`; the Bloater, the
Abomination, the Dire Alpha, the Elder Treant, the Rune Golem, the Forge Golem, the Eclipse Warden, Seraphiel and the Bandit King: all nine are built). `engine/BossMoves.ts` is the shared part, the kit does the move itself.
- **How one starts:** the kit's `fireAbility` puts a `BossMove` on the unit and returns true. From
  then on `stepBossMove` owns the boss's whole turn (called before the stun gate) and calls the
  kit's `stepMove` once a tick, until `ticks` run out. Only when the one it is meant for
  dies before `stopBefore` is it off ("Stopped!": the Bloatling in the Bloater's hand). Where a section below still
  speaks of a stun stopping a boss, a rare or the mimic, it was so until 2026-12-27.
- **Nothing holds a dungeon boss, a rare or the mimic** (the user, 2026-12-27: "unstunnable and immune to all cc",
  then "rares and mimic too"): `BOSS_WARDS` in `data/units.ts` (stun, slow, snare, silence, fear, polymorph) is the
  `wardedAgainst` of all of them and the Dusk Warden. The Archmage has it as `rareWards`, which counts only with
  `Unit.rare` on him: the player's own is held like anybody. A new boss or rare gets it too (`bossControl.test.ts`, `immovable.test.ts`). A **Taunt is not control**
  and still turns him, burn, poison and curse still hurt him. Frost: `feelsCold` (the Forge Golem alone) keeps the
  chill with no slow in it, or the frost could not cool his Meltdown. The Trickster does not Shadow Step to a boss's
  cast and the Hunter's trap stays set under one. The treasure goblin (that is how one
  catches him) and everybody's helpers can still be held.
  Boss floor, 100 fights, ten warbands, nine bosses, mean before → after: Normal 87 → 85, Hard 89 → 86, Elite 79 → 75.
  It costs the bands that lived off control: four stunners (Rogue's Den Elite 76 → 34, Wilds Hard 92 → 66),
  Aegis Knight + Ranger + Ice Mage + Priest (Overgrowth Normal 81 → 0, Elite 89 → 12: the slow kept their tank up).
  Rares, floor 4, the same way: Normal 90 → 88, Hard 99 → 98, Elite 92 → 89. The mimic: Normal 100 → 99, Hard 95 → 85,
  Elite 81 → 69 (the user: "Keep it"); the Aegis Knight's band falls to nearly nothing against it from Hard on, four casters by a half.
- **Marks are never stored.** `marksOf(units)` reads them off the bosses, for the fight and for the
  Renderer alike, so what is drawn is what is hit. The floor is seen at a slant: a mark is
  `MARK_DEPTH` (0.8) as deep as wide. Test a spot with `inMark`, never with `dist`.
- **Units step clear by themselves:** half a second to notice, then the shortest way out
  (`runClear`), and none walks into a mark it has seen. Slow feet in the middle do not make it.
- **Taps** (`engine/Taps.ts`, step 2 of `docs/level-99-plan.md`, 2026-12-27; all nine bosses, all nine rares, the mimic). *Break free*
  (`gripOn`): eight taps on whoever is *held* (`heldBy`: the holder's `tornFree`; a kit without it cannot be tapped), *tied* (`tiedTo`:
  roots drink from it, though it walks and fights) or *stuck* (an effect with `taps: true`: a stun, a snare or a sheep of theirs that
  lasts longer than a moment). It comes away with a hop, and is out of every such effect at once. *Leap clear:*
  one tap on whoever stands in a mark, and it jumps the way `runClear` would walk, 0.35 s in the air (`thrown.leap`: no
  mark hurts it, it is not stunned), and stays out of every mark lit just then (`Unit.knows`). Out of half a room (`but`) it takes
  two or three taps, 150 px each; over a beam that swings round it leaps to the near side (`sweeps`: 1 or -1, which way). They notice
  every mark after 0.5 / 0.9 / 1.3 s by mode (`NOTICE`, on the mark as `notice`); what burns or tears already (lava, brambles, the dark
  half) at once. A mark that goes over the floor bit by bit names whom it has passed (`done`): no TAP for them.
  An input like the commander's spell: `MatchController.tapUnit` logs tick and uid (`ReplayData.taps`), `takeTaps` runs at the
  top of the next tick. **There are three speeds: 1x, 1.5x and 2.5x, and 2.5x is locked in a dungeon until it has been beaten on that
  difficulty** (the user, 2026-12-28; `speedsOpen` in `state/persistence.ts`, frozen when the battle opens): until then
  it runs at 1x if the default speed in Settings is a locked one. **1.5x is never locked** (the user, 2026-12-31, after trying
  1.25x and 1.1x as the base speed: 1x stays real 1x, the faster one is a choice; 2.5x took the place of 2x and 3x the same day). `SPEEDS` and `speedOpen(speed, beaten)` in
  `state/settings.ts` are the list and the rule for the buttons, the Settings page and the battle. Only the clock in `useBattleEngine`
  knows the speed, the simulation never does: seconds in texts and tests are the fight's own. **The count before a battle can be
  tapped along** (the user, 2026-12-31), one number a tap: `MatchController.hurryStart` runs the ticks up to the next number at
  once instead of leaving them out, so the fight stays the same and nothing is logged. While it counts a unit's card opens at a
  long press (`tapsNow`); not online. (`startCountdownSec` stays 0 all through the battle: ask for the phase too.) A key is Elite, so it is always open there; the arena
  and Endless are too. `tappable(units)` is asked by the fight, the screen, the clock (anything faster drops to 1x) and
  `TapFx.ts`, so what shows a ring can be tapped. On the screen `tapAt` comes before the unit's card; taps in the 0.6 s
  after the last useful one are swallowed. **In such a fight a quick tap never opens a card** (the user, 2026-12-27: "a conflict
  with taping the unit and the info box"): one too early, too late, beside the unit or on the boss does nothing, the card takes a
  press of 0.42 s (`tapsBusy`, `press` in BattleScreen; all of the boss's room, `tapFight` elsewhere) and shuts by itself when
  somebody has to be tapped. The same as long as there are chests to open, after a won fight and in a treasure room, the goblin
  and the mimic with it (the user, same day: "on the loot goblins info box pops up as well"). Everywhere else, the fire included, a
  tap opens it as before. **The mimic:** its tongue hauls for 2 s
  (was 0.65), its hands take 2 s up to its mouth (was 0.65), so that there is time for eight taps; whoever waits in its other hands
  cannot be tapped, he can still fight. Won at +3 levels, twelve bands, before → without a tap → with taps: Normal 97 → 97 → 100, Hard
  81 → 75 → 97, Elite 71 → 64 → 96. **Lengthened for it:** the Abomination's hook hauls 2 s (0.6), dead hands hold 2.6 s (1.4), Time Stop
  3 / 3.5 / 4 s (2 / 2.5 / 2.8), the Apex Beast's quake and the Automaton's fist daze 2.4 s (1.1, 1.2), the Herald's swap 2 s (1). Left as
  they were, for they were long enough: cage, belly, hostage, chains, sapping roots, the Lich's snare, the rare Archmage's sheep.
  Stuns under a second cannot be tapped, nor the Lich's 1 s fear. **For the next boss:** his marks can be leapt out of as they are; a kit that
  takes hold gets `tornFree`, a stun of a second or more `taps: true` and two seconds at least; see that his blows skip whoever is
  in the air (`isAirborne`), give him a line in `tapsAll.test.ts`, then count wins with `__tests__/tapper.ts` (one finger, sees
  after 0.35 s, seven taps a second) and without.
- **`unit.bossTier`** is stamped by WaveController on Hard and Elite dungeon bosses only. Absent
  means Normal, Endless and everywhere else: the first move and nothing more.
- **Bloater** (`kits/bloater.ts`): *Belly Flop* 1.8 s from mark to landing, every 9 s; mark 95 / 115 / 120
  wide from the middle, 1.6 / 2.8 / 3.5 times his blow by mode (a move costs him the blows he would
  have struck, so Hard and Elite need the bigger one) and a 0.6 s stun for whoever is hurt. *Feast*
  (Hard): holds one of his Bloatlings for 2 s, then heals by all the life it had left; the band goes
  for the one in his hand; never twice running. *Bursting* (Elite): the killing blow leaves him at
  1 HP, untouchable, swelling for 3 s; then 5 times his blow in a mark 240 wide from the middle, and
  the last hitter gets the kill.
- **Abomination** (`kits/abomination.ts`): Putrid Spew and *Hook and Drag* in turn, one every 7 s
  (the Spew alone came every 10 s). The hook flies at whoever is farthest away (110 to 470 px): 1.25 s
  from mark to bite, mark 56 / 60 / 64, 0.8 / 1.6 / 1.7 times his blow by mode. The mark's size decides
  who is quick enough (58 px/s does not make it, 70 does), so change it with care. Whoever is caught is
  `heldBy` him, dragged to 62 px in front of him and stunned 0.8 s more. The chain flies over heads:
  nobody can stand in its way. *Fresh Parts* (Hard): somebody who is not a summon falls within 150 px,
  so he spends 1.8 s pulling (a stun stops it) and then has 12 % of his life back and a quarter of his
  first damage more, for good; twice at most (`bossStacks`, which is also how many arms he is drawn
  with). *Comes Apart* (Elite, once): the killing blow leaves an untouchable trunk and four `sewn_limb`
  units (`Unit.limb` says which), 6.5 % of his life each, that crawl home in about 9 s. The burst
  throws everybody within 180 px of him back to 200 (the user, 2026-12-26: room for the pieces), no
  harm done: `throwClear` in `BossMoves.ts`, `Unit.thrown` while they fly (0.55 s, they can do
  nothing). Any boss's move can use it. Everybody in
  reach goes for them; they bump into nobody (or the trunk itself would keep them out). Each one home is
  8 % of his life; none, and he is dead and the last hitter on him has the kill.
- **Dire Alpha** (`kits/direAlpha.ts`; when what happens is in `direAlphaBeats.ts`, on its own so that
  `sfx.ts` can read it: a sound file that imports a kit brings the registry in too early and the game
  does not start). *In His Jaws*, every 11 s: 0.9 s staring at the one with the least life left (never the
  same twice running, a summoned one only for want of another, whoever taunts him first of all), then he
  rushes it, 0.6 / 0.8 / 0.9 times his blow by mode, and shakes it twice a second for 0.2 / 0.4 / 0.4.
  He lets go once he has lost 7 / 8 / 9 % of his life or it is tapped loose; else after 6 / 7 / 8 s he flings it.
  (Until the taps, 2026-12-27: 0.35 / 0.45 / 0.5 for 3 / 3.5 / 4 s. Boss floor of the Wilds at +3 levels, ten bands, before →
  without a tap → with taps: Normal 70 → 73 → 74, Hard 74 → 67 → 88, Elite 41 → 12 → 70. Final numbers with step 3.)
  *Into the Dark* (Hard, once, at half): untouchable (`away`), two wolves, two lanes across the room
  1.3 s after they light up, 1.7 / 1.9 times his blow. *Too Fast to See* (Elite, once, at a third): six
  passes from wall to wall in 3 s, each line lit for 1 s, 4 times his blow, always over other floor. A
  stun in the wind-up only puts these two off.
- **Lanes:** a `MarkShape` with `to` is a strip (`lane`, `rip`), and a move can have several (`BossMove.marks`,
  each with its own `since`/`at`). `runClear` will not step out of one into the next if it can help it.
- **His looks, the Dire Alpha's:** `engine/DireAlphaFx.ts`. While he is `away` his body is not drawn as a
  unit at all but as his way in is (`drawStreak`, EntranceStreak). `TEETH` says where his mouth is in each
  picture of the `jaws` clip; whoever is in it is drawn a quarter turn round (`DrawOpts.turned`), or
  hanging upright when he is seen from the side.
- **His win tests**, boss floor of the Overgrowth, 60 fights, the five warbands (ref / start / slow / shots / stun)
  **and three with a single tank** (Knight, Berserker or Aegis Knight, two shooters and a healer), before → after:
  Normal Lv11 0/2/98/100/5 + 38/2/48 → 53/37/95/100/35 + 42/0/70, Lv13 5/12/100/100/38 + 70/32/67 → 88/80/100/100/68
  + 70/5/87, Lv15 17/17/100/100/62 + 82/35/73 → 90/95/100/100/83 + 80/15/93. Hard Lv28 one legendary
  35/97/100/100/100 + 100/100/100 → 85/100/100/100/98 + 92/60/95, Lv30 two 95/100/100/100/100 + 100/100/100 →
  100/100/100/100/100 + 100/83/100. Elite Lv30 two 18/97/100/100/95 + 100/98/100 → 63/98/98/100/95 + 72/10/92, three
  65/100/100/100/98 + 100/100/100 → 83/100/100/100/95 + 93/60/97. A Berserker as the only tank is his favourite
  meal. **Test bosses that take one unit out of the fight with single-tank bands too.**
- **Elder Treant** (`kits/elderTreant.ts`; timings in `elderTreantBeats.ts`, for the same reason as the Dire
  Alpha's). *Root Cage*, every 10 s, instead of Grasping Roots: a ring closes round whoever stands nearest to
  him (a taunter first of all) for 1.2 s, then roots weave shut over it. The cage is a unit of its own
  (`root_cage`, `Unit.growth`), 7.5 / 5.5 / 6 % of his life by mode: whoever is in it is `heldBy` it, does nothing
  and is squeezed for 0.4 of his blow every 0.6 s, until the others hack it open or 4 s are over. **Four blows open
  any cage**, however weak the arm, and he turns back on whoever is out: without that a band with one tank
  had only its shooters and healer to cut him out and never won again (Normal Lv13: 65 → 0 %). With nobody left to
  hack it opens by itself after 2.4 s, or a lone kiter's fight never ends. *Saplings* (Hard, once,
  below 60 %): three `sapling` units, 5 / 5.5 % of his life each, that give him 0.8 / 1 % of his life back a
  second; fire does them double. *The Forest Closes In* (Elite, once, at a third): `Unit.brambles` counts on
  whatever he does; five steps, one every 2.2 s, each lit for 1.3 s first, down to a clearing 268 x 232 round
  where he called; 0.6 of his blow every half second to whoever stands in them. They choke his own saplings.
- **What a boss grows** (`Unit.growth`) never acts: CombatSystem gives it its `onTick` and no more. It counts
  for no team cap (`BOSS_PARTS`), bumps into nobody and no cleric heals it. `TargetingSystem.toCut` sends the
  band at it: a cage near by first, then the nearest sapling; whoever fights him hand to hand stays on
  him while others can go.
- **Brambles** are one mark, "everything but this box" (`MarkShape.but`, shape in `engine/Brambles.ts`). His own
  side keeps out of them too.
- **The Elder Treant's looks:** `engine/TreantFx.ts`. The saplings are strips from his own model
  (`arenas/fx/elder_treant_sapling_*`); the cage, the glowing roots and the brambles are painted once
  each into small canvases and kept. The cage is drawn twice, behind and in front of whoever is in it.
- **His win tests**, boss floor of the Overgrowth, 60 fights (before: 40), ref / start / slow / shots / stun, before →
  after: Normal Lv11 0/3/98/100/8 → 8/20/72/100/32, Lv13 8/13/100/100/40 → 43/52/93/100/65, Lv15
  18/18/100/100/55 → 53/78/95/100/82. Hard Lv28 one legendary 35/98/100/100/100 → 38/97/100/100/92, Lv30 two
  95/100/100/100/100 → 83/100/100/100/98, three 95/100/100/100/100 → 93/100/100/100/100. Elite Lv30 two
  25/98/100/100/93 → 7/95/93/100/90, three 65/100/100/100/98 → 30/100/100/100/92. Endless as far as before.
- **Rune Golem** (`kits/runeGolem.ts`; timings in `runeGolemBeats.ts`, for the same reason as the Dire Alpha's).
  *Rune Slam*, about every 10 s: 6 / 8 / 8 lines, 44 px wide, from him to the walls, lit for 1.2 s; 1.8 / 2.4 / 2.8 times
  his blow and a 0.6 s stun. The wheel is turned to lie under as many of the band as it can. *Runic Plating* (every
  mode, as before at 75, 50 and 25 % of his life) now warns first: 1.1 s of cracks in a circle of 105, then 0.9 / 1.1 / 1.2
  times his blow and 0.8 s of stun; a stun does not stop it. *Shifting Ward* (Hard): from 3 s in, he takes 0.5 (Elite
  0.55) of magic, then of weapons, changing every 5 s; blue is against magic, orange against weapons
  (`Unit.ward`). *Reforge* (Elite): a burst plate leaves three `rune_plate` pieces, 7 % of his life each and **never
  more than ten blows**; after 4 s he calls (1.3 s, a stun makes him start over) and each piece still whole
  brings a third of the plate back.
- **The Rune Golem's looks:** `engine/RuneFx.ts`, and three more bodies in his manifest, one per plate lost
  (`rune_golem_plates2/1/0`, chosen in `assets/bodies.ts`; needed on Normal too). Till a body's pictures are here
  the unit stays on the one it came with (`bodyHere` in `assets/sprites.ts`). His orange runes are a recolour made at run
  time, not pictures.
- **Every picture is stored small (2026-12-26, a standing rule from the user: all units, and all new art):** a colour list
  instead of four bytes a pixel, the units 50.6 → 18.1 MB with every pixel the same. `check/install.cjs` and
  `check/install_moves.cjs` do it by themselves (`check/squeeze.cjs`, which reads each one back before it writes it);
  run `squeeze.cjs` on anything copied into `public/` by hand. `pack.test.ts` fails if one is forgotten. So a
  picture in `public/` is no longer byte for byte what Blender wrote: compare pixels, not files.
- **His win tests**, boss floor of the Sealed Vault, 60 fights, ref / start / slow / shots / stun / one Knight / one
  Berserker / one Aegis Knight / magic only / weapons only; mean of the ten, before → after: Normal Lv11 85 → 91, Lv13
  96 → 98, Lv15 98 → 99. Hard Lv28 rare gear 83 → 79, one legendary 99 → 95 (37 → 50 s), Lv30 two 100 → 98.
  Elite Lv30 one 93 → 88 (44 → 75 s), two 97 → 91, three 100 → 94 (35 → 62 s). Only `ref` (Knight, Fire Mage,
  Berserker, Cleric) falls far: Elite 30 → 2, 68 → 20, 98 → 43.
- **Forge Golem** (`kits/forgeGolem.ts`; timings in `forgeGolemBeats.ts`, for the same reason as the Dire Alpha's).
  *Furnace Breath*, about every 10 s, instead of Magma Vents: a cone 285 long (`MarkShape.arc`), turned to catch as
  many as it can, lit for 1.5 s; the fire runs down it in a quarter of a second and pours for 0.9 s more, 2.2 / 2.6 / 2.8
  times his blow once each and 2 s of burning, also for whoever walks in late. Units stop 12 px clear of a cone.
  *Molten Floor* (Hard): from 5 s in, every 11 s, 2 vents (Elite 3) open under the band after 1.3 s and stay lava
  for good (`Unit.forge.pools`, 38 px, most 10 / 14), always with room to walk between; 0.4 / 0.45 of his blow every half
  second. *Meltdown* (Elite, once, at half his life): `BossMove.heat` starts at 0.45 and rises faster and faster; a hit
  takes 0.1 off (a quarter of that within 0.35 s of the last full one, or fast weapons would end it at once),
  frost 0.008 a tick for as long as it is on him (`ActiveStatusEffect.cold`). Full: `boils_over`, a ring that
  crosses the room at 440 px/s, 5 times his blow, then 3 s spent. Empty: `cools_off`, 3.5 s out cold and 30 % more
  damage taken. His old Overheat (faster below half his life) stays.
- **Lava that stays is walked round:** `wayRound` in `BossMoves.ts` steps along a pool's edge. Both the walk
  (`MovementSystem`) and the check whether a unit is kept from its target (`barred`, `CombatSystem`) ask it; without
  the second a unit behind a pool stood there for ever. `runClear` never picks a way out that ends under a boss, or a
  tank pushes at it for ever (that alone cost `ref` 17 to 25 % of its wins). Units stop 5 px off the rim, and
  the pools are drawn at 0.9 of what burns, so that they are seen to stand on stone.
- **The Forge Golem's looks:** `engine/ForgeFx.ts`. Fire is painted a point at a time into a small picture 22 times
  a second (`blaze`), out of one noise table made while he comes in; it keeps the fight's own time, so at 3x it is out
  when the rules say so. The cone, the lava and his red-to-white pictures are painted once and kept.
- **His win tests**, boss floor of the Deep Forge, 40 fights, the ten warbands as for the Rune Golem; mean, before →
  after: Normal Lv14 84 → 86, Lv16 89 → 91, Lv18 93 → 96. Hard Lv28 one legendary 99 → 96. Elite Lv30 two 97 → 94, three
  99 → 97. Nine of the ten cool him in time in 80 to 100 % of fights, in 2.5 to 8 s; `ref` (Knight, Fire
  Mage, Berserker, Cleric: slow, no frost) in 50 to 64 %, and falls furthest: Hard 88 → 65, Elite 65 → 53, 93 → 73.
  Endless as far as before (median wave 14 / 13 / 19, before 14 / 12 / 19).
- **Eclipse Warden** (`kits/eclipseWarden.ts`; timings in `eclipseWardenBeats.ts`). *Three Arrows*, about every 10 s: up to
  three marks 60 wide under the band, 1.4 s of warning, then one arrow every 0.35 s, 3 / 3.2 / 3 times his blow. *Eclipse* (Hard,
  Elite), 6 s in and 8 s after the last: the floor in two halves (`unit.warden.sky`, read with `eclipseNow`), the
  fuller one lit for 2.3 s (the next ones 1.5 s) and then burning for 1.8 s, 0.9 / 0.6 of his blow every 0.45 s; 2 turns, on Elite 3. He goes on
  shooting while it lasts. The mark is the odd one out: `kind: "half"` has no middle, only `but`, the box that is safe. About
  three in four are over the line when it starts to burn, slow and healing ones least. *Two Wardens* (Elite, once, at half his life):
  he cannot be hurt while he parts, then he is the golden one (the arrows) and `dusk_warden` the violet one (the eclipse), each with 0.26 of his
  life and 0.48 of his blow. When one falls the other takes in his light (`last_light`): 1.15 of the blow, 1.35 the speed, both moves.
  A Warden is no kill in the ledger while the other one stands (`battleEnemyLedger`).
- **He keeps his head on the screen:** `UnitDef.headroom` (114) is how near the far wall a unit goes. He keeps his distance, and
  used to back up until a 1080p screen cut his head off, bow, black sun and all.
- **His looks:** `engine/WardenFx.ts`; his other bodies are `eclipse_warden_light`, `_dark` and `_both` (`dusk_warden` has no
  pictures of its own). While the two slide apart each is cut off at the line between them (`BossPose.half`). The suits are
  only palettes: `tools/blender-sprites/boss_moves/warden_suits.py`; "both" shades every frame in the two of them and puts them together down his middle.
- **His win tests**, boss floor of the Eclipse Spire, 40 fights, ten warbands, mean, before → after: Normal Lv18 58 → 67,
  Lv21 63 → 75. Hard Lv30 one legendary 73 → 85, two 90 → 95. Elite Lv30 two 67 → 68, three 73 → 79. A little easier than he was, most
  of all for bands with one tank (Elite, three legendaries: `oneK` 8 → 55): he used to do nothing but shoot, faster and faster, and every
  move costs him shots. Down most: four mages on Elite with two legendaries, 93 → 63. Endless exactly as before (median wave 14 / 13 / 19).
- **Seraphiel** (`kits/fallenSeraph.ts`, no longer the playable Seraph's kit, whose bubbles and one Resurrection he still
  uses: `seraphTurn`; timings in `fallenSeraphBeats.ts`). *Judgement*: a beam on whoever has most of the band round it
  (never the same twice running), 1.3 s with it, then it stops and 1.2 s later a pillar 58 wide from the middle strikes there, 4.6 / 3.6 / 3.6 times
  his blow. A mark with `follows` is one the others keep away from and the one in it cannot shake off. *Prayer*: at 7 s and then every 14 s, once he is below
  85 % of his life: 2.6 s for the ring to fill, then 15 % of its life to each of his side; a tenth of his own life lost in that time (bubble
  counted) breaks it and he reels for 1.7 s. *Choir* (Hard, Elite; at 70 and at 30 %): two `choir_singer` (`unit.growth`), a tenth of his life each and
  never more than ten blows, sing for 10 s; while one sings nothing hurts him. They die for good, a silence or a stun shuts one up while it lasts.
  *Last Flight* (Elite, once, at half): `untouchable` for 7.5 s, four lanes 42 wide from the middle, each lit 1.3 s ahead (`kind: "light"`), 2.2 times his
  blow, then down in the middle, 3 times and a 0.6 s stun inside 88, and he is dazed for 2.2 s.
- **His looks:** `engine/SeraphFx.ts`; poses `boss_moves/seraph_moves.py`. The singers are the Grave Chorister's body (`OTHER_BODIES`). In the air he is
  drawn higher than he stands (`flightLift`), lower near the far wall or a computer's screen cuts his halo off.
- **His win tests**, boss floor of the Fallen Cathedral, 40 fights, ten warbands, mean, before → after: Normal Lv19 60 → 65, Lv20 61 → 66, Lv22 with one
  legendary 95 → 99. Hard Lv30 one legendary 89 → 90, two 95 → 96. Elite Lv30 two 75 → 72, three 84 → 82. Up most: four stunners on Normal, 70 → 88 (his moves
  can be stopped). Down most: `ref` on Elite, 57 → 35. Endless as before (median wave 14 / 13 / 21).
- **The Bandit King** (`kits/banditKing.ts`, timings in `banditKingBeats.ts`; Smoke Bomb stays). His two moves for every mode come in turn, knives first.
  *Fan of Knives*: five lines 0.31 rad apart, lit 1 s, then a knife 11 wide along each, 2 / 1.8 / 1.8 times his blow and his poison. *Call the Guards*: below 90 % of
  his life he whistles; two real `den_bruiser` (`unit.guards`, 0.12 of his life each) run to a post in front of him (`unit.post`) and shove everybody inside 124 out to 165.
  Behind them he drinks six gulps of 4 % each; 8 % of his life lost while he does (`mv.cracks`), a stun, or both guards down ends it. *Price on a Head* (Hard, Elite; at 14 s, then
  18 s after the last one is off): on whoever has hurt him the most, two real `cutpurse` (`unit.hunter`, 0.06 of his life) off the roof; he and his side go for the marked one until both are
  down or 16 s are over. *Hostage* (Elite, once, below 45 %): he rushes whoever is closest and holds it (`unit.heldBy`) for 5 s; half of what hits him hits it instead;
  4 % of his life lost, or a stun, makes him let go, else he cuts it (1.5 times his blow). Either way it is `thrown` clear, from the height of his arm (`thrown.high`).
- **His looks:** `engine/BanditFx.ts`; poses `boss_moves/bandit_moves.py`. Whoever he holds stands between two pictures of him: the hold, and `hold_over` (only the arm and the
  blade), drawn right after the hostage (`arms` in the Renderer). The hostage's health bar hangs under it, over it is his face. The poster shows the unit's own face (`drawFace`).
  His `headroom` is 148, where he comes to stand on his way in.
- **His win tests**, boss floor of the Rogue's Den, 40 fights, ten warbands, mean, before → after: Normal Lv19 39 → 46, Lv20 43 → 49, Lv22 with one legendary 89 → 92. Hard Lv30
  one legendary 76 → 75, two 89 → 86. Elite Lv30 two 59 → 58, three 70 → 69. The fights last 6 to 21 s longer. Up most: one tank (`oneB` on Elite 0 → 23). Down most: `ref`,
  Hard with two legendaries 63 → 35. 22 to 35 % of the hostages die, 16 to 35 % of the marked ones. Endless about as before (median wave 14 / 13 / 19 → 14 / 13 / 21).
- **The Abomination's looks:** `assets/bodies.ts` says whose strips a unit is drawn from (`bodyOf`) and what else has
  to be fetched with it (`OTHER_BODIES`: read by the loading plan and, on Hard and Elite, by the battle).
  The hook, its chain and the threads are not in his pictures: `engine/AbominationFx.ts` draws them.
- **The Abomination's win tests**, boss floor of the Bonefields, as below, before → after: Normal Lv3
  15/12/100/100/5 → 25/43/100/100/7, Lv6 75/57/100/100/43 → 82/87/100/100/32, Lv10 100/97/100/100/90 →
  97/98/100/100/82. Hard Lv28 rare gear 8/100/100/100/77 → 0/100/100/100/52, Lv30 legendary gear all
  100 → all 100. Elite Lv30 legendary gear 98/100/100/100/100 → 40/100/100/100/100, two legendaries all
  100 → 95/100/100/100/100. Endless, four warbands, 12 runs each: the same medians.
- **The Bloater's win tests, boss floor, 60 fights, five warbands (ref / start / slow / shots / stun), before → after:**
  Normal Lv1 95/85/100/100/22 → 93/93/100/100/23, Lv3 98/98/100/100/42 → 97/95/100/100/38, Lv7
  100/100/100/100/80 → 100/100/100/100/83. Hard Lv28 rare gear 25/100/100/100/65 → 15/100/100/100/55,
  Lv30 legendary gear all 100 → all 100. Elite Lv30 legendary gear all 100 → 90/100/100/100/100, with
  clearly less life left (slow 67 → 53 %, shots 91 → 78 %).
- **Endless, old against new:** no change worth the name. Strong warbands (16 runs) reach wave 82, before 77;
  weaker ones (24 runs each) 10 / 16 / 20 / 25, before 10 / 15 / 18 / 25 (medians).
- **Marks and strength** (2026-12-28, step 3 of `docs/level-99-plan.md`; `engine/BossStrength.ts`, specs in
  `bossStrength.test.ts`). One table, `STRENGTH`: life and blow by mode for every dungeon's boss and rare, and the marks on
  his health bar. `WaveController.spawnMonster` calls `strengthen`; Endless does not, so nothing here touches it.
  - **A mark stands for a move:** `resolveDamage` cuts what would take him past it ("Not yet!" once, no number meanwhile),
    `shown` takes it off as soon as the move has been made (from `stepBossMove` once `mv.t` passes `stopBefore`), wherever his
    bar is. A boss's mark names its move, a rare's asks for one nobody has seen. If the chance does not come it goes
    after 4 s, so a mark never holds for good. What waits for its cooldown (`CASTS`) is ready at once at the mark; a move with
    its own condition asks `owes(unit, id)` as well. **A new big move needs a row there and one of those two.**
    At a mark his cooldown is nothing, so a kit that makes *another* move when the one it owes finds nobody makes it at every tick
    (the Abomination did: 94 blows in four seconds on a band of melee units, reported by players 2027-01-01). Owing a move, make that one or none.
  - `Unit.fierce` is the blow: it is on `damage` and in `grownHit`, so poison, lava and lights follow it. `Unit.tough` is the
    life: **measure any part of his life by `whole(unit)`, not `maxHp`** (a cage, a prayer to break, what he mends), or it grows
    with the length of the fight. `hardMove(unit)` = Hard and Elite, or Normal at half and below.
  - `bossTier` is now set on Normal too. Drawn in `PixelMarks.pixelBar` (gold notches, the one he stands at lighter).
  - **A tap that did not come is dear** (2027-01-01, "maybe make the tap damage more punishing if you don't tap"; then "yes both").
    `Unit.missed` (third column group of `STRENGTH`, the nine bosses and nine rares only) multiplies what a *kit* deals to somebody who is
    held, tied, or stands in floor that one had marked: `dearer` in `BossMoves`, put between every kit and the funnel in `CombatSystem`
    (`byKit`). Plain blows, projectiles and poison never pass there. A new boss gets it by himself, if he strikes through
    `ctx.dealDamage` and his floor is in `mv.marks` / `mv.mark` or `marksOf`.
  - **No blow of theirs kills from full life:** `atMost` stops each at 80 % of the victim's life, in the funnel, before shields.
  - Not for the Fallen King, the Giant, the Prince, the King's Hand and the mimic (no `missed`, so no cap either), nor in Endless.
  - Numbers came from a search with the warband a player has at that stage (levels, qualities and gear in
    `docs/audit-2027-01-01/audit.html`, no commander points; six bands that can be had by then, the Bloater and the Slime with the starting four
    at level 3 without gear; +3 levels): `src/__verify__/mine/boss-tune.test.ts` (`WHO=boss|rare`, `CHECK=1`, `ONLY=`, `GRID=`; `src/__verify__` and the audit's folder are on the PC only, not in the repository). Won with nobody
    tapping / a slow finger / a quick one, on other seeds than the search's: bosses 85 / 96 / 98 on Normal, 62 / 90 / 94 on Hard, 34 / 89 / 95 on
    Elite, in about 90 s; rares 87 / 93 / 97, 57 / 87 / 95, 36 / 79 / 95, in about 60 s. The average hides the bands: Knight, Cleric, Holy Knight, Warlock wins nearly always. Against the Elder Treant a slow finger saves nothing.
- **Drawing** (`engine/BossFx.ts`, presentation only): `bossPose` picks the clip and frame, the ground
  layer draws marks, cracks and puddles, the top layer dust and flying bits. The clips are a separate
  `moves` block in the sprite manifest (cell 240 for the Bloater, his own cell is 160). Whoever is held
  is drawn at the boss's hand (`HOLD`, one offset per facing), not where the fight has it, and he only
  eats to his sides or front so the hand can be seen.
- **Tools:** `boss_moves/<boss>_moves.py` draws the clips from the approved model, `check/install_moves.cjs
  <id> <folder>` installs them, `check/bossfilm.cjs` films one move frame by frame in about 13 s
  (`DUN= MOVE=belly_flop|… TIER= LV= GEAR= SEED=`), `check/play_tier.cjs` plays the real game in a
  mode (`TIER=Hard`), against much weaker monsters than the real Hard and Elite, so that it gets to the end.

- **Keystones** (2026-12-28, step 5 of `docs/level-99-plan.md`; rules in `data/keys.ts`, twists in `engine/Twists.ts`, drawn by
  `engine/TwistFx.ts`; specs in `data/__tests__/keys.test.ts` and `engine/__tests__/keys.test.ts`, the win rates in
  `keySweep.test.ts`, which only runs with `KEYS=`). A key is a **number on top of Elite, not a fourth `TierId`**: `tier` stays
  `"elite"` and `key` (0 = none) goes beside it from `DungeonRun.key` to `MatchOptions.key` and the rewards. A match without
  one is the same to the byte.
  - **The save** (`dungeons[id].key`, no new version: a missing one means +1). Read it with `keyOf(save, id)`: 0 until Elite is
    cleared, and a dungeon never played at a key starts at half the highest one held. It is written in two places only: the
    reward grant (`turnKey`, with `BattleRewards.key`) and `dropKey`, for somebody who walks out. Closing the app costs nothing.
  - **Clean** (two up) = nobody fell in the whole run: `bandFell()` of each room, carried on by `goDeeper({fell})`.
  - **Crowd:** `keyCrowd` more to a room, and at once 7, 8 from +5, 9 from +10. On a key `activeCaps.most` stops at nine whatever
    is *called in* as well (Bonecaller, brood); Endless and the three modes have no such stop. The room's clock grows with the crowd.
  - **Raging** wants `unit.fierce`, so it is the boss's and the rare's: a new boss who counts a wait of his own (not a cooldown or
    `rare`) needs a line in `hurry`. **Bodyguards:** `boss.guarded` turns every blow aside and takes him off the target list;
    `unit.shields` marks the two. **Iron Grip:** only where `Dungeon.bossGrips` says so (a kit with `tornFree`); a test plays real
    fights to see that the list is right. **Burning Ground:** at most nine fires, and they are `marks` like lava, so a unit walks out by itself.
  - The guards are 1.5 times as big without a new picture: every pixel three times (Scale3x), then every second one. Kept per
    frame in `RuneFx.kept`, like the pale line and the red of a raging one.
  - **What it was tuned to** (nine bosses, five bands, +3 levels up to 99, 10 fights each, nobody taps / well tapped; single fights,
    not whole runs), set again for the gear ladder (§4o). All in Epic ★★★: +1 53 / 88 %, +5 32 / 73, +8 33 / 74. Legendary ★: +5
    56 / 83, +8 49 / 86, +11 24 / 64. Legendary ★★★: +8 64 / 94, +11 38 / 78, +15 14 / 57. Those bands were all Uncommon. With the qualities a player has
    by then and the bosses of 2027-01-01 (`src/__verify__/mine/boss-keys.test.ts`): Epic ★★★ +1 53 / 98, +5 38 / 88; Legendary ★ +8 61 / 97, +11 39 / 88;
    Legendary ★★★ +11 56 / 97, +15 22 / 80. The rooms of a key need no number of their own: with Elite's `rooms` (§8) they are won as
    picked, Epic ★★★ 97 / 87 / 69 % at +1 / +5 / +8, Legendary ★ 100 / 99 / 83 at +5 / +8 / +11, ★★★ 100 / 97 / 64 at +8 / +11 / +15 (`room-keys.test.ts`).
  - To look at one: the git-ignored `mockups/try.html?boss=wilds&tier=%2B5&twist=raging,bodyguards`.

### 4o. The gear ladder (2026-12-28) — a Legendary is really rare
The user: "I want legendaries to be really rare", and rewards that fit the harder dungeons. Before, the first came after 5 hours
and all twelve pieces were Legendary by hour 22 to 33 of the 60 to level 99. Numbers and picks: `docs/gear-ladder.md`.
- **One step of gear per mode:** Epic ★ at the end of Normal, ★★ after Hard, ★★★ after Elite; Legendaries in the keys. Rooms (`might`),
  bosses and rares (`BossStrength`) and the mimic are all set for a band in THAT gear (`WEARS` in `mightSweep.test.ts`). Give out better
  gear anywhere, and Hard and Elite are too easy; so whatever pays gear has to keep to the ladder.
- **Where a Legendary comes from:** the boss of a key (`relicChance`: 0.4 % at +1, 0.1 more for every +, 2 % at most), two Epic ★★★ in the
  forge for 1,000 Soul Shards, and Endless wave 100. `ITEM_QUALITY_WEIGHTS` has none in any other chest; a spec says so. The game does
  NOT tell of the chance (the user picked "Say nothing"). One Reliquary in three holds the dungeon's own piece besides, a Legendary too
  (`SIGNATURE_DROP_CHANCE`); the choice of three waits on the quest board.
- **Who pays gear:** a boss a piece every time (`BOSS_CHEST` by mode, `keyChest`; the first kill still goes by the dungeon), a treasure room
  past Normal one piece, in its best chest, the goblin's sack and hideout; an ordinary room past Normal in one of 25
  (`ROOM_ITEM_CHANCE`, 4 %), and bad luck there does not count (`itemPity`). It goes by mode and key, so a new dungeon joins by itself.
- **Uncommon, the green one (2026-12-28, the user: "the same Rare items except a step below Rare quality in stats").** Gear has four
  qualities, units still three: `ItemQuality = "uncommon" | Rarity` (`data/items.ts`), names in `QUALITY_LABEL`, not `RARITIES`. Every
  ladder table has a row for it in front, so a quality INDEX is one higher than it was (`LEG` = 3). Same names, pictures and kinds of
  bonus, ★★★ just under Rare ★ (a spec reads every line), no signature. Most of what
  drops is green: Wooden all, Silver 95 %, Golden 80 %, Arcane 60 %, Dragon's none; `noGreen` keeps it out of the rooms past Normal. Two ★★★ make a Rare ★. Making green work
  never fails, and melts for 5 / 10 / 20 gold. The shop and the smith's gift start at Rare as before; commissions are Uncommon ★.
- **Drops are small change; the climb is paid in gold** (2026-12-28, after "Too many rares and epics are still dropping"). Rares and Epics
  out of chests were cut to a fifth in Normal, to less than half after it, and a band still wears nearly the same, because merges and
  commissions set the pace. So a change to gold (income, fees, `COMMISSION_PRICE`) moves the ladder far more than a change to drops.
- **Found gear** (2026-12-28, the user; save v23, `found`: line → best quality ever held). `withFound` writes it down and wraps EVERY
  `setSave` in `GameStateContext`, so a new source of gear needs nothing; it never shrinks, though the piece is sold or broken. Ask it with
  `bestFound` (the bag counts too). Two things go by it: the smith copies only lines in it, and Arms & Relics shows a line never found as
  a dark shape called ??? (`darkFrame`, `veiledPiece`) and keeps ??? in every quality above the best one held (`Step.known`). The forge's
  "Next" preview, Grubbins's shelf and a choice of three still say what a piece does: it is about to be paid for or picked.
- **Gold is the brake on Epics** (1,000 / 2,000 / 5,000 for ★ / ★★ / ★★★ since 2026-12-30, the user; 600 / 1,500 / 4,000 before), **shards on Legendaries**, with 5,000 / 7,500 / 10,000 gold on top since the same day (100 shards a step since 2026-12-30, the user; 1,000 / 1,000 / 1,500 from 2026-12-28; 500 / 500 / 750 before). At 6,000 gold nobody ever got to
  Epic ★★★; at 3,500 everybody did by hour 33.

### 4n. The rares (2026-12-27) — half again as big, 33 big moves, in every mode
The nine rare encounters were a slightly stronger monster that lived 8 to 21 seconds. The user picked
new moves for each from a list ("I want them to be strong and hard to kill. They should be able to use
them at all modes"), on top of what each could do before.
- **What makes a rare:** `sendAsRare(unit, tier)` (`kits/rares/index.ts`), called by WaveController and
  EndlessController. It stamps `unit.rare` and gives it the extra life in the `LIFE` table. Nothing goes
  by the id alone: an Archmage in a warband, and the Slime's or Lich's kin elsewhere, have none of it.
  The Archmage is the one rare that is also a playable unit, so ask `isVaultMage(u)` (`assets/bodies.ts`).
- **`rareKit(base, moves, more, ends)`** (`kits/rares/moves.ts`) puts moves on top of a kit. They are
  `BossMove`s and go through the same machine as a boss's (marks, "Stopped!", units stepping clear); they
  take turns, each with its own wait (`every`), and a breath of 2.8 / 2.4 / 2.1 s lies between two.
  `urgent` ones wait for neither. All numbers that differ by mode are triples (Normal, Hard, Elite) and
  count in the rare's own blows. When things happen is in `beats.ts`, on its own, for the same reason as the
  bosses' beats: sounds and pictures read it without pulling in the registry.
- **Who does what** (`kits/rares/<rare>.ts` says it in full at its top):
  *Slime* Swallow, Big Bounce, Pull Together. *Lich* Ring of the Dead (roots everybody, five skeletons in a circle),
  Grave Hands, Soul Jar (once: 0.4 of his life in a jar, 6 s to break it, or he stands up with a third).
  *Apex Beast* Blood Rage (at half and at a fifth of its life; twice as fast, takes 40 % less), Quake, Three Swipes.
  *Wildheart* Open Heart (takes half, mends), Bramble Wave (one gap), Sapping Roots. *Archmage* three wisps, Gravity Well,
  Time Stop, Meteor Rain, Four of Him. *Automaton* Sweeping Beam, Overclock (then it stands hot for 2.6 s and takes half as much
  again), Rocket Fist. *Eclipse Herald* Sun and Moon, Trading Places, Dark Moon (no healing), Ring of Twilight.
  *Penitent* calls a Zealot and a Chorister, Ash Feathers, Last Rites, Chains of Guilt, The Fall.
  *Silencer* Red Thread, Smoke Bomb, Shadow Doubles, Hush.
- **New small parts others can use:** the status `snare` (feet held, hands free), `ctx.callIn` (a monster comes in by
  its own way), `ctx.revive`, `ctx.devour`, `unit.comesHome`, `unit.pictureOf`; and `heal` does nothing under `rare.moon`.
- **Two old faults put right for the rares only:** the Silencer's Killing Spree never filled up in a dungeon,
  whatever his panel said (monsters are not deployed, and only deploying armed it); and the Eclipse Herald set his
  blow back to his level 1 figure at every change of face.
- **How they are drawn:** `engine/RareFx.ts` joins one file per rare in `engine/rareFx/` (`clip` which picture of a move,
  `lift`, `watch` what is left behind once, `ground` / `standing` / `over`). `observe`-style effects are keyed, so a
  frame that is skipped loses nothing. Size: `battleScale` in `data/units.ts` is what the *old* art is enlarged by until
  its own is installed; the new art is drawn at the larger size and carries `authoredScale`, so its pixels are
  as big as everybody's. `bigness(u)` is the one place that answers "how big". Other bodies: `slime_grown`,
  `apex_beast_rage`, `archmage_rare`, `soul_jar` (`OTHER_BODIES`). Where a hand, an eye or a wrist is in a move (`THROWN`, `KICKS`, …)
  comes from the `<rare>_points.json` the drawing script writes next to its clips (`boss_moves/out_rare/`): redraw a clip and copy them again. A rare's bar goes up with it when a move makes it taller
  (`moveHeight`). The Dark Moon hangs over that bar, and beside the Herald's head where the screen ends too soon (`moonAt`).
  The mirror image an Archmage of the vault makes is as big as he is (`asBig`).
- **Tuning:** ten bands of four, monsters at their level, before and after. The aim was a fight of about 25 s that a good
  band wins and a thin one can lose; bands with a single tank lose most, on Normal above all. `LIFE` is the first thing to turn
  (the Slime's goes by mode as well: on Hard and Elite it was over in a few seconds). Endless is where it was: the same bands
  reach the same waves with the old rares and with the new.

### 4p. The Burning Rift: its way down, the Fallen King, the Chained Giant, the Fallen Prince (2026-12-29)

- **Where:** `data/rift.ts` (`RIFT`) is a `Dungeon` that is NOT in `DUNGEONS`: those are the chain that Endless, the quests, the keys and the
  Compendium's books go by. `getDungeon("rift")` finds it, `RIFT_IDS` in `data/units.ts` are its monsters (no slayer list, no book yet).
  Every difficulty has its own rows: levels 39 / 61 / 85. No keys. `quarryAlone` keeps others out of the Prince's hall.
- **It opens** once a round, on that round's difficulty, when all nine seals are broken (§4q): `riftOpen(save, tier?)` in `state/persistence`. Dev panel: "Unlock all dungeon modes" opens everything for good (the nine as beaten on all three, the rift open and unbeaten); "The Burning Rift: Let it open" shows it on any save, and plays the opening again.
- **On the map** the mountains go on for `WORLD.up` rows OVER the old top (row 0 is where it was, so no other place moved): `UP_FROM` and `BENDS` in `keep/atlasPlan.ts` are
  its road, `country.ts` lays the clouds with the red glow over it while it is shut, `KeepAtlas` has the opening (`RIFT_MS`: clouds draw off, the mountain tears, the demon castle
  comes up in the fire from picture `TORN.up` on, the road is laid). `rift.png` is the strip: whole, tearing, the castle rising, and from picture `TORN.steps` the castle in its
  flames, six pictures round and round. The castle is `tools/blender-sprites/keep/castle.py`, on the map and on the dungeon's own page alike. `opensAt` opens the map where it always did unless the marker stands up there.
  Pictures: `keep/lands.py` and `export_atlas.cjs`.
- **The way down** is four rooms and the throne, always (`riftWay`: one sign, "Go Deeper"; no treasure rooms, no shorter way): `rift` the Burning Pass, `rift2` the Nine Cells,
  `rift5` the Fallen Heroes, `rift3` the Prince's hall (he is at home in 15 %), `rift4` the throne room. Each has a `tiers` row of its own. The demons come in at the far end
  (`GRAVE` in `engine/Arrivals.ts`; hounds' prints and souls' sparks start in the way ahead, `WAY_DOWN` in `EntranceFx`). Rooms measured with eleven bands at level 88: all won,
  77 to 86 % of the band's life left. Its pictures load last of all in the background (`boot/plan.ts`). Music: the Cathedral's up to the throne.
- **The throne room: his words and his music** (2026-12-31; the user picked "King 2"). `engine/KingWakes.ts` reads off a
  snapshot how far he has woken; the bubbles, the music and the band that names him all go by it, and the simulation knows
  nothing of any of them. The first time on each difficulty (`kingHeard`, save v30) he tells the story of `data/kingStory`:
  `useBattleEngine` ticks no further at `KING_TELLS_AT` until `WarKing` has been tapped through, so the fight is the same
  whether anybody listened or not. After that it is one line that waits for nobody. What he says about his son comes
  first, in the bubble and not in the band. His sparks go on while he talks (`kingTells` in EntranceRift); his waking is
  always shown at 1x. `BOSS INCOMING` comes as he gets up, not before.
- **His last words** (2026-12-31, the user's wish: on Hard and on Elite, as he clings to the edge). The same way: the first
  time on each difficulty (`kingLast` in the save) `useBattleEngine` ticks no further at the two `KING_HOLDS`, up on both arms
  and then by his fingertips, until he has been tapped through. `KingClings` stops HIM there (`kingHangs`; `held` takes the time
  out of his fall again, so it goes on from the same picture) while flames, sparks and the band's breathing go on. Everything
  that goes by how far he has fallen must ask `kingDownFor` (DemonFx), never `deadFor`; his sounds do too (`KING_FALLS`
  in sfx). After that one line, `kingCries`, and nothing waits. On Normal he goes without a word. Numbers in the air when it
  stops are put away (`hushed`).
- **The Giant IS the Fallen King** (the user, 2026-12-31: "I want him to be the one that becomes unchained and turns into the
  giant"). The nine seals were his chain, and the chain kept him small; the last of it breaks as he falls (`chainBreaks`, 0.8 s
  after he has landed, Hard and Elite) and he climbs out at his real size. Nobody sees him change. No text may speak of
  something else down there. The chains on the Giant are what is left of it.
- **Recorded music.** The three pieces are sound files (`public/music/*.m4a`, AAC, 0.9 MB each), unlike every other track:
  played live they cost 17 to 33 s of work a minute. Notes in `tools/music/lastFight.js`; to make a file, open
  `/tools/music/make.html` on the dev server and call `await make("k2")`, then save `OUT`. Each holds half a second of the
  loop before and after it, so the loop closes however much silence a decoder puts in front: `loopStart` is 0.5 s and the
  loop's length is exact to the sample (`audio/recordings.ts`; the same numbers, or there is a click every time round).
  Fetched on entering the rift, unpacked in the throne room, dropped on leaving (20 MB each unpacked). If a file cannot be
  had, a made-up track stands in. `audio/riftScore.ts` has the cues: dark while he sits, drums only as he grips the sword,
  his piece on the picture in which he stands, silence as he falls (the dark one again under his last words, if they are
  heard out), then "Out of the Pit" (the user's pick, `g2`) as the Giant's first hand comes down on the edge. His file is
  fetched only on Hard and Elite, as the King gets up. Tests: `kingWakes.test.ts`. Try page: `?boss=rift&tier=…`, `&told` past
  his story, `&again` for the second visit.
- **To try:** `public/mockups/try.html` with `?way=rift&tier=elite` (from the first room), `?map=rift` (the opening), `?boss=rift&tier=elite`, `?rare=rift&tier=elite`.
- **Him** (`kits/demonKing.ts`, times in `demonKingBeats.ts`): Whisper, The Brand, and three calls. After two of the first kind comes a call;
  which one is drawn from the seeded rng, so no two fights are alike. The marks on his bar (`BossStrength`) see to it that all five are shown.
  Never more than `MOST_DEMONS` alive; all of them go out with him (`Unit.master`, `goesOutWith`).
- **Whisper** = `Unit.turned` (`engine/Turned.ts`): it stays on its own TEAM and goes for its nearest friend with its plain weapon. Nobody can
  target it (`targetable`). Ends by time, by taps (`gripOn` → "turned"), with his death, or when no friend is left.
- **The Brand** = `Unit.branded` + `demon.brand`: a floor mark that `follows` its bearer. A tap makes the bearer leap clear of the OTHERS
  (`carryClear`), not out of the mark; `post` holds it there till it goes off. The ring (86) has to be wider than two bodies side by side (64).
- **Winged Fiend** (`kits/wingedFiend.ts`): `mv.from`/`mv.aim` are the way of ONE tick, so the drawing can go on between two (`DemonFx.flying`).
- **His end:** he kneels (his `death` strip), the floor cracks at 1.9 s, goes from under his knee just before 2.75 s and gives way then: he loses his footing and falls (`KingDrops.ts`: his `fall` strip, a move clip in all eight views, how fast, the slabs, the sword on its own from `arenas/fx/demon_king_sword_fall.png`; he does not fade like other bodies); then he clings to the nearer edge (`KingClings.ts`: all its times, the grit, the claw marks, the stone that breaks out; strip `arenas/fx/demon_king_s_cling.png`, 16 pictures, cut off level at 34 px under the middle of the hole, so `nearRim` in `DemonFx.ts` is a level lip there), and it is over at `KING_GONE`. The band backs off
  (`backsOff` in `hooks/OutroCinematic.ts`), the chest waits for it (`bossDownMs` in `hooks/ceremony.ts`) and stands in front of the hole.
  The Giant climbs out of there (below).
- **He keeps to his throne** (`keepsToHisThrone` in `kits/demonKing.ts`): never more than a step or two from it, so the pit always opens at the same spot.
- **How hard, the whole fight (level 88, best gear but not all of it, 10 bands x 9 fights, good taps):** any ten bands 7 % (1 % without taps), ten bands led by
  a starting hero 16 %; the King falls in about half of them. A won fight takes about four and a half minutes. Two tanks and two healers do best (up to more than half),
  a band with one fighter in front hardly ever wins.
- **Art:** `tools/blender-sprites/demon/`: `king_full` (cell 320, 24 rows under his feet), `fiend_full` (176, 12), `hound_full` (96, 16): `install.cjs … --below=<rows>`,
  then `install_moves.cjs` with `FOOT=<rows>` and `install_second.cjs` for his second blow. The throne room is `room_full` (`rift4_*`, no gates); his platform
  is drawn for `KING_Y` (232) in `engine/Arrivals.ts`, so the two move together. The imp is `void_imp` in other colours
  (`demon/imp/coal.cjs`: run it again if the Warlock's imp changes). `assets/demonPoints.ts` = palm, mouth, talons, measured on the pictures.

**The Chained Giant** (`kits/demonGiant.ts`, times in `demonGiantBeats.ts`; every pick is the user's, in `docs/road-to-legendary-plan.md`)
- **One fight, two bars:** the King's `onDeath` calls him in (`Arrivals.callIn`), so the room is not won with the King. He stands at `GIANT_POS`, always the
  same spot, never moves, and nobody can go behind `EDGE_Y`: the pit is a floor mark (`Rift.ts`, kind `rift`) whose `but` is the floor that is left. Until he is up the
  band keeps further back (`BACK`): his hands come down there.
- **Sweep** (mark: an `arc`) and **Crushing Fist** cost a share of the victim's OWN life (`SWEEP.takes`, `FIST`), so a mage and a knight fear them alike. Plain blows go
  by `BossStrength`. `demon.next` is the hand that strikes next, chosen before the blow, for the picture's sake.
- **The Deal** (`Deal.ts`): `MatchController.tick` stands still while `dealOpen`; the answer goes in through `answerDeal` (an input like a tap: a replay has to keep it).
  Who pays is the one with the most life, never the last one standing. `Clock.ts`: drawings go by `clock()`, which stands still with it; his own fire goes by `realClock()`.
- **His demons** (`kits/giantDemons.ts`), never more than `MOST_OF_HIS`: crawlers (`holds_feet`: whoever is held cannot walk, a tap or a kill frees it), souls (dive and burst),
  Spitters (gobs burn on the floor), Brutes (fists knock back). All go out with him.
- **What is drawn where:** `RiftFx.ts` the pit, his flames, the climb, his end, the skull; `GiantFx.ts` blows, marks, the ankles; `EntranceGiant.ts` the ways in. A strip in
  the manifest may carry `box: [w, h, ax, ay]`: a clip in a cell of its own (`check/install_boxed.cjs`, name ALL clips every time). `assets/giantPoints.ts` is measured on the
  pictures: draw them again and fill it again. `OVER_EDGE` says in which frames his hands lie on the near floor, that is, over the band.
- **Art:** `demon/giant_full` (still, idle, blows, call, climb, offer, pit, flames) and `demon/giant_moves` (sweeps, fist, death, skull), each with a `NOTES.md` that says what is in
  every picture; the four demons are `crawler_full`, `soul_full`, `spitter_full`, `brute_full`. The lip is at row 320 of the cell in blows, offer and fist, 330 in the sweeps, 376 elsewhere.
- **Large cell, ordinary creature:** the Winged Fiend and the Pit Brute carry `authoredScale: 1` (`install.cjs … --big=1`). With the 2 that a cell of 160 gets by itself they come in at full
  size and fight at half of it, for they have no `battleScale`.
- **Traps:** his row needs `corpse: {}`; the white flash is an eighth as strong on him; his health bar has a place of its own in `spriteTopY`; the boss banner hangs lower (`quiet`).


**The Fallen Prince**, the rift's rare (`kits/rares/prince.ts`, his court `kits/princeCourt.ts`, times in `princeBeats.ts`; picks in the same plan)
- **Where:** `RIFT.rare` names him with `chance: 0`: he is not rolled by the room, `riftWay` sends the band to him (`rare_spawn`) or not. His hall is `rift3`, room 4 of 5.
- **What he gives:** `WaveController.sonFell` (rift, `suppressQuestRare`): the King starts without `CROWN_TAKES` (a quarter) of his life, the marks above that are gone, and his banner has a line
  (`WaveBanner.says`, `KING_ON_HIS_SON`). So any fight with the King that is NOT after the Prince must have `suppressQuestRare: false`.
- **Eleven moves through `rareKit`.** `blood_oath` is `urgent` (at 80 % and 27 % of his life), the rest take turns. **Kneel!** is a plain `stun` effect with `taps` and `once` (one tap frees that one):
  no picture of a kneeling unit exists, on the user's word. **Duel** (`Duel.ts`): `ringOn` is true only while `mv.caught` is set; who is in it has `Unit.duels`; `keepRing` keeps bodies on their
  side, `walledOff` blows, `TargetingSystem` targets; healing gets in. **Sacrifice** heals only 5 %, once a stab; its victim
  is `heldBy` him but keeps its place: `resolveCollisions` leaves it out (he shoved it to the wall) and `BossFx` does not hang it in his fist.
- **Blood Oath:** `onWouldDie` leaves him 1 life as long as a Priestess of his lives; units see that (`OATH_BELOW` in `TargetingSystem`) and turn to her.
- **Crown a Champion:** `Unit.crowned` and `bulk = 2` (truly twice the size: `TwistFx.doubled`; a bodyguard's `grown` is 1.5). The crown sits where `SITS` in `rareFx/prince.ts` says and
  follows the head picture by picture (`crownOf`); `Reach.CHAMPION` gives him a boss's room.
- **How hard (elite, level 88, the King's gear):** with good taps 84 % for bands led by a starting unit, 59 % for any mix; without taps 5 to 13 %. 70 to 105 s (14 fights a band). He heals 9 to 14 % of his life in a whole fight.
  With the piece of the crown the King falls in 68 % instead of 48 % (bands with a starting hero: 93 instead of 56); the whole last fight is won in 8 instead of 7 % (23 instead of 18).
  So the piece helps against the King, hardly against the Giant.
- **Drawn by** `rareFx/prince.ts` (all moves, the court's too, and the piece of the crown), `EntrancePrince.ts` (the ways in), `PrinceFx.ts` (which picture the court is in), points in `assets/princePoints.ts`.
  The King's shadow is taller than a computer screen has room for: `comesNearer` lets it stand lower there; the mark on the floor stays where it is.
- **Art:** `demon/prince_full` (cell 200, 12 rows under the feet, `--big=1.5`: he is `battleScale` 1.5 like the other rares), `demon/prince_moves` (256, `FOOT=24`), `demon/court_robe`, `demon/court_wild`,
  `demon/prince_fx`, the hall `demon/hall_full`; each has a `NOTES.md`.
- **The banner** stands low for him (`WaveBanner.low`), or it would cover the portal. **His floor waits** 4.6 s before the result panel (`CeremonyCtx.lastDownMs`): the crown piece springs off to the free side,
  the notice comes at 1.3 s and is gone before the panel, so it cannot lie across the chest's text.
- An entrance is drawn only when EVERY picture on its list is there (`EntrancePrince`): one missing file and nobody sees a portal.

### 4o. Treasure rooms: the mimic, the goblin, and the boss that comes nearer (2026-12-27)
All picks are the user's, with the numbers, in `docs/treasure-rooms-plan.md`.
- **The boss comes nearer:** `goDeeper(run, sign)` (`data/dungeonRun.ts`) is the only way a run goes on. An ominous SIGN takes one
  floor off `bossDepth` (whatever was behind it), never below `NEAREST_BOSS` (4) or onto the floor just entered. `bossNearness` gives
  2, 1 or 0; `engine/ClawMarks.ts` cuts the marks in the room's own floor colour (`WET` lists those that would lie in water or
  lava), `audio/behindTheGate.ts` has a voice for every boss (a spec fails if a new boss has none).
- **What a treasure room hides** is settled when it is entered, from the run's seed: `roomSecret` (`data/roomSecrets.ts`). Never
  both, never in a player's first treasure room, never in the hideout.
- **They come out of the chest:** `MatchController.letOutGuest` puts one unit in the room (`engine/RoomGuests.ts`) and only then does the
  room run its simulation. `guestNow().fate` is slain / caught / fled; the screen shows it and calls `guestGone()`. The floor is
  lost only if the whole warband falls (ceremony event `fell`). `state.posts` are the shut chests, which everybody walks round.
- **The mimic** is a rare in the code (`kits/rares/mimic.ts`, moves through `rareKit`), with a table of its own for life and blows by
  mode. `unit.rare.suit` says of which metal; it must match the chest it was, so `suitOf` goes by the chest's tier. Tongue, hands and
  the four extra arms are drawn by `rareFx/mimic.ts` from the points in `tools/blender-sprites/mimic/mimic_points.json`:
  draw the art again and copy them again.
  **Too Many Arms:** they come from BEHIND it (the user, 2026-12-27): the upper arm is drawn behind its body, the forearm with whoever
  it has. `mv.ties` are its four hands from left to right ("" = empty). One after another is `heldBy` it, goes to its mouth
  (`served`, `inItsHand`), gets one bite and is spat out; `COURSES` is the order. So: as many bites as it caught. `WAKE-AND-MOVES.md` there says what every frame is.
- **The goblin sits IN the gold:** `rim` in `rareFx/goblin.ts` is the outline of the gold in front of him (it cuts him off), `DEEP` how far
  he is let down. Both go by the open chest's picture: draw the chests again and look at him again, in gold, arcane and dragon.
- **The goblin** (`kits/treasureGoblin.ts`) has as many seconds of THIS warband's own blows to live as `GOBLIN_HOLDS` says, or slow and
  short-armed bands would never get him. He always runs at 1x speed, whatever the player's is.
- **Loot is paid chest by chest** (`applyChestGrant`, `grantChest`): walk out early and what is still shut stays behind.
- **The map** makes one of the next three ways `omen-map` (`withMap` in `data/encounters.ts`); the boss waits a floor for it. The
  hideout is one more room, `arenas/hideout_*`, the same under every dungeon.
- **One mimic a run** (the user, 2026-12-27): once there was one, `run.mimicMet` keeps treasure ROOMS off the signs, from that room's own exits on
  (`assignOmens(…, allowTreasureRoom)`); that path is a plain road then. Vaults (a fight with a better chest) wear the same treasure sign and stay.
- **How rare:** `GOBLIN_CHANCE` 1 in 10, `MIMIC_CHANCE` 20/40/60/80 % by treasure room within the run.
- **A trap:** the simulation stops at the tick the last enemy dies. Whoever is `thrown` or `heldBy` just then hung in the air for good;
  `settleField` (hooks/OutroCinematic) now brings them down, and the walk-out clears both.
- **A trap:** the white hit flash goes through a small canvas (`drawTinted`), which was sized by the unit, not by
  its picture. A body on a large cell without `battleScale` lost its top with every hit. It now asks `roomOf` (`imageSprites.ts`).

### 4q. The Nine Seals, three rounds (2026-12-29; three rounds since 2026-12-31)

Picks and what nobody wants: `docs/road-to-legendary-plan.md`. Rules: `meta/seals.ts` (pure). Words: `data/sealStory.ts`. `save.seals` (since v27; rounds since v30).

- **Three rounds** (the user, 2026-12-31): Normal, Hard, Elite. A round = the nine dungeons, the stranger (King's Hand), the last boss in the rift, all on the round's
  difficulty (`seals.round`). **Only when the last boss is dead does the next difficulty open**, in every dungeon at once: `tierOpen(save, dungeon, tier)`; `DungeonProgress.open`
  keeps what a save from before v30 had open. Each round makes another starter Legendary (`before` = who has been; `canCarry`). `sealNews` looks at the round's difficulty only (a key counts as Elite).
  Normal: the King falls and is gone (`demon.gone`, `kits/demonKing`). Hard: he climbs back as the Giant with four moves (`ON_HARD` in `kits/demonGiant`). Elite: the whole fight, and only there
  is he two levels stronger after each win.
- **The chest of the King's Hand** (the user, 2027-01-01: "can we make the demon rogue drop a legendary item of your choosing instead of the archivist giving you it?", on "a card that says hes gathered loot from previous
  warbands trying to break the 9th seal"): with the ninth seal one piece is owed (`lootOwed`: finished rounds + this one's ninth seal > `taken`), and `takeLoot` adds any one Legendary piece with one star. In the yard the floor
  chest wears the Legendary look; what is in it floats up first, then the card (`keep/KeepKept.tsx`, words `LOOT`). With LATER it stays on the result card ("See What He Kept") and then stands on Home where he leaned
  (`loot` in `KeepHome`), through the next round if need be. Whoever paid him finds it there too. `sanitizeSeals` reads the old `given`.
- **The Archivist's last word** ends a round: when `kingFell` and not `done` (`roundOver`), he calls ("!" on him and on the tab, a bubble); the story's last pages come first (`lastWordWaits`), then
  `keep/KeepLastWord.tsx`, and `endRound` starts the next one. He gives nothing away any more.
- **Everything by round:** the stranger's level (35 / 60 / 85), the chapters, the bosses' words, his words. His price is the same in all three.

- **The first seal, and the story** (the user, 2027-01-01: "I don't want it to show you that you get a legendary item or legendary unit I want it to be a surprise"; "only after you find the first seal from the first boss, have the archivist be surprised
  about the seal and then have him tell you about the book"). Under the first of the nine bosses to fall on Normal lies a seal whoever stands in front: `sealNews` gives `found: true` with `hero: null`, it cracks in the floor and its light goes nowhere
  (`sealBeats` / `sealSec` with `flies = false`), and the result card says what was found. Home then has one card only (`i-knock`), and on the Compendium page the scene begins by itself (`taleOwed`, `keep/KeepSeal.tsx`, words `FOUND`): five lines, no way round
  them (and with that seal in hand a beaten dungeon leads Home, not to the map: `mapFirst` in `AppShell`; the map shows its new road when the gate is next tapped), then the book opens at the King's tale (`TALE`: The King, The Fire, What Came Back, The Chain; Normal only, `plates_tale.py` draws them). Whoever takes the lamp goes **from Uncommon to Rare on the spot** (`sparked`, `RiseOver to=`), never on loading a save.
  The hero breaks a seal from any place in the warband (the user, 2027-01-01: it should not "matter who is in the front of the warband"); nobody is moved about.
  **What is told, and what is not** (the user, same day, after seeing the first version: it "doesn't explain or guide the player to the selection of the lamp, maybe it should explain how the unit can become a legendary hero but nothing about any legendary item"):
  that all nine seals make the hero Legendary is said where the lamp is given (the page, the guide `lamp`, the page afterwards, the hero's own Milestones page: `Road.carries`), and not before; that there is a Legendary piece of gear in the stranger's chest is said **nowhere** before it is open. `seals.test` holds the texts to both.
  The way there: the arrow for the next pages is gold and nudges until the lamp's page (`BookDef.leadsTo`), then four cards over the faces, the last one a tap on one of them. Whoever shuts the book without choosing hears about it at the desk (`LAMP_LINES`, `lampWaits`) and on Home after the next battle (`i-lamp`).
- **The sign over the gate** names the dungeon of the next seal (`nextSeal`) once somebody carries the lamp; "gold & legends" before, after, and while the stranger has the last one.
- **The hero.** The first boss beaten starts the knocking (`knocking`); on Hard and Elite it starts with the round. The Archivist's black book asks who carries the lamp: one of `HEROES`, for this round and for good;
  nobody twice, and nobody who is Legendary already unless all are. Bosses beaten on the round's difficulty before the lamp was given count as broken at once (`openedBy`).
- **A seal** breaks on a win of its dungeon on the round's difficulty with the hero in the deck, in any place (`sealNews`, folded into the save by `battleGrant` in one write with the rest).
- **The ninth** makes the hero Legendary on the spot (`risen`): "Rise to Legendary" on the result card after the yard, or in the stranger's window when he was paid.
- **On the floor** (`engine/SealFx.ts`, looks only): the ceremony waits for `sealIn` + `sealSec`. While a seal is at stake the hero's body stays lying
  (`MotionFx.keepsLying`): the light has to find somebody. The boss speaks as he comes and as he falls (`WarWords`), only then.
- **The ninth** is not under the Bandit King (`sold`). From that win on the stranger leans beside the gate (`strangerWaits`); he does business when the other eight are
  broken (`strangerDeals`): a fight with the hero in the warband (`strangerFights`), or 1,000,000 gold (`STRANGER_PRICE`; the user, 2026-12-31: "near impossible to bribe him", and no gear any more).
  A lost fight costs nothing (`fought` only changes his greeting). Panel `keep/KeepStranger.tsx`, his pictures and clips `keep/stranger.ts`.
- **The yard** (`data/yard.ts`) is a `Dungeon` apart, like the rift (`isApart`): one room, monsters at level 35 / 60 / 85, he a level above. He is `kings_hand`
  (`kits/rares/kingsHand.ts`, times `handBeats.ts`, looks `rareFx/hand.ts`, way in `EntranceHand.ts`), a boss built out of `RareMove`s.
  His sheets: `install.cjs kings_hand … --below=12`; without it he stands four pixels too low.
- **The book** (`compendium/blackBook.ts`, `keep/ninePages.ts`, `KeepNine.tsx`): chapters come as the story goes (`chaptersOf`), `read` remembers what has been seen, and it
  leafs by itself to the first thing that is new; a lock springs open the first time its page lies open.
  The lamp page shows the four whole only where a box is `WHOLE` wide; on a phone it shows their faces (`lampPlan().faces`), so no staff is ever cut off.
- **The King's end** sets `kingFell`, whoever stands in front (else a round could never end): the last page of the book. Every win over him gives a Demon Heart or pieces of one (§8b).
- **How hard the ends of the rounds are** (2026-12-31, six bands, three levels above, a quick finger, 36 to 48 fights each): the King on Normal, when he was level 36, 77 % (slow finger 63 %, at his own level 50 %), King and Giant
  on Hard 72 %, Elite not known from that run (its script never answered the Deal, so no fight ended: see below); the stranger 88 / 78 / 73 % (slow finger 42 / 42 / 25 %), the Prince 79 / 83 / 67 %. Both were easier on Elite than on Hard (100 %) until their Elite numbers, older than the units' Legendary moves, were raised the same day.
- **Elite, measured with the Legendary Knight** (2026-12-30, three bands, good taps, 34 fights each): King as he first is, warband level 88: 6 % won; level 93 with Legendary
  gear 37 %; level 99 with the best gear 81 %, after two wins over him 69 %, after four 48 %, at his full strength 28 %.
- **Several Legendaries in one band** (2026-12-31, six bands a group, quick finger, 24 to 30 fights; the Deal answered). The numbers of 2026-12-30 above are older than the other units' Epic and Legendary moves and no longer hold:
  King and Giant on Elite at level 88 now fall to three raised and one born 67 to 71 % (slow finger 54 %), to four raised 97 %, to one raised and three Epics 46 %; at 99 to everybody. Monsters made stronger in life and blows, the Giant too:
  x1.3 33 to 42 % (four born 63 %), x1.45 4 to 21 % (67 %), x1.6 4 to 17 % (46 %). On Normal at 41 a raised hero with one born 70 %, two 93 %, three 100 % (x1.3 still 100 %); on Hard at 64 60 / 83 / 100 % (x1.3 92 %). The other bosses are won 90 to 100 %
  a level above them with one born, with four always.
- **No limit on Legendaries, and what it costs** (the user, 2026-12-31: "an entire warband made up of legendary units"). Any four may go together, born or raised. If there is at least one in the warband, a dungeon's plain monsters
  have 10 % more life and strike 10 % harder, once, however many there are: `pressOf` (data/promotions), put into `state.press` by `MatchController` in `mode "depths"` only, used by `WaveController.spawnMonster` for `kind "fodder"`.
  Not the boss, the rare, the mimic, the goblin, the guards at a key, whoever a boss calls, Endless or the arena. The player is never told ("an invisible stat line"): no text in the game names it, `atlas.test.ts` holds the card to it.
  The way there (2027-01-01, all the user's): 10 % for each past the first on everything, then 5 %, then plain monsters only, then flat. (10 % for each, bosses too, made the last fight harder with every Legendary: Hard at 64, 77 % won
  with one, 29 % with four. Do not go back to it.) Arena rivals: `rivalBudget`, born Legendaries only, one fewer than the player's.
- **The Elite King on his own** (2027-01-01; about one in ten at 88 for a full Legendary warband): King life 4.5 (was 3.8), blow 2.9 (1.85), Giant life 3.8 (3.2), blow 4.85 (3.1). Won, quick finger, 24 to 48 fights, at 88 / 93 / 99: four raised
  13 / 29 / 100 %, three raised and one born 19 / 38 / 83 %, one raised and three Epics 0 / - / 83 %, four born 74 / - / 92 % (five bands with a Seraph or the like win nearly all, the sixth none); slow finger, four raised 4 % at 88.
  The last fight on Hard at 64 is won by four raised 97 %.
- **The King on Normal is level 39** (the user, 2026-12-31: "take into account people grinding before even getting to the rift", slightly harder than the first two on Hard, which are 35 and 38; he was 36).
  Straight through, a band comes at 37 to 39; an hour more is about two levels. Won of 36 to 48 fights, with a Legendary hero, three Rares, ★ Epic and ★★ Rare gear, a quick finger, by the band's level: 37 44 %, 39 50 %,
  40 81 % (the rank at 40), 42 83 %, 44 88 %, 46 97 %; slow finger 42 69 %, 46 86 %. At 36 he had been 78 % at 39 and 94 % at 41. His rooms are all won at 39, the Prince 75 %. The same bands beat the bosses of Hard Depths
  and Hard Bonefields every time from level 37 on, with three quarters of their life left or more; Hard Wilds 72 % at 37, 94 % at 41.
- `Dungeon.won` is what the result card says instead of "the dungeon is yours".
- **To try:** `public/mockups/try.html` with `?seals=knock&book`, `?seals=2&book&read`, `?boss=wilds&tier=normal&seals=2`, `?seals=5&sold`, `?seals=8` (also `&poor`, `&behind`, `&fought`),
  `?boss=yard&tier=elite&seals=8`, `?boss=rift&tier=hard`, `?map=rift&tier=normal`, `?seals=king&read=all&book` (the gift). `&round=normal|hard|elite` picks the round.
- **Measured** (his fight, epic gear with three stars, two levels above him, 8 fights a band): 83 % with a starting unit in front and good taps, 45 % with any other mix, 0 to 3 % without taps.

### 4r. Endless as one climb (2027-01-01)

Asked for: "rebalance endless based on our new warband skews and boss mechanics with normal elite hard etc even +keys"; not scaled to what is
unlocked, "one mode that can be won with good boon picks"; the rift's demons and bosses in the high waves; picks further apart; the boon list
rebuilt; turrets and wolves that come along; the raised run back; no Chained Giant.

- **Stages** (`endlessStage`, data/endless): waves 1-20 Normal, 21-40 Hard, 41-60 Elite (the moves of bosses and rares by `bossTier` / `sendAsRare`),
  from 61 the keys with their twists, +1 and one more every cycle, +8 before the capstone. The same for everybody: nothing reads the save.
- **Climb** (`ENDLESS_CLIMB`): growth a wave in logs, .037 / .065 / .068; bosses and rares .01 more from wave 50 (`endlessBigOneMult`), because the
  hordes also get more numerous. Every boss and rare has its own row in `IN_ENDLESS` (BossStrength), measured so that it is as hard as the hordes
  around it. *Retuning them after changing the climb only cancels the change out:* set the rows at one climb, then leave them.
- **The hordes** (asked for the same day: "the amount of monsters coming per wave isn't enough", "I want more on screen as well"): they came one
  by one every half second and were cut down as they came, 3 to 7 ever there. Now in groups (`endlessGroup`, half of what there is room for; the next
  once all of it fits), room for 12, later 20 (`endlessEnemyActive`), budget 9 + 3 a wave up to 180. Counted in whole runs with those on their way in:
  12 at once from wave 6, 16-20 from wave 40; in all 7 in wave 1, 22 in wave 12, 52 in wave 32, 85 in wave 52. Each is weaker for it
  (`ENDLESS_EACH`, .75 of the life and .9 of the blow; rares and bosses not), set so that runs end where they did. *The blow is the dial:* between .4
  and 1 the median of a warband fresh from Normal goes from wave 54 to 35. What pays by the kill pays less, there are almost twice as many: Bloodfeast
  2.5 %, Bounty Hunter .4 %, Soul Harvest 5 %. Nobody is called in past 20 (`most`). Speed: 16 up at phone size, the processor slowed down six
  times, 55 frames a second. On a phone "Enemy 19" and "Wave 54" share the bar without their dot (`tagsOf` in WarBar).
- **Picks** only after the rare (3rd wave) and the boss (5th) of a cycle (`endlessPauses`): 40 in 100 waves, far fewer than there are boons. The
  other waves follow on each other; between them nobody is healed or raised except by boons.
- **The rift** (`endlessRiftFloor`): cycles 12, 16 and 20 = waves 56-60, 76-80, 96-100, through its five rooms; the Prince, every other time the
  King's Hand; the Fallen King. In Endless he falls for good (`unit.horde` in kits/demonKing), as on Normal. From 61 a third of every horde is demons.
- **Boons**: rank shares 20/50/100 % (three ranks) and 35/100 % (two), so finishing one pays most; the first card always goes on with a boon already
  begun. Gone: Fleetfoot, Overheal Ward, Field Medicine, Deep Cuts, Unbowed. New: Second Nature, Trophy Hunter, Steady Hands, Arcane Flood, Pack
  Leader, Sweeping Blows, Last Stand, Festering Wounds (with Venom), Shield Wall (with Bulwark). Worth in logs, finished: commons .11-.22, rares
  .2-.33, epics .3-.45, Undying Legion .75.
- **Wolves and turrets** (`spawnPets`): whoever still stands goes on, mended and re-sized; only the fallen are replaced. Wolves come in beside the
  starting places, turrets drop in an Engineer's crate beside a unit and roll along at 75 (his own roll too, as fast as he walks).
- **The raised** (Phoenix Pact, Undying Legion, Second Chance, a Seraph) run back to their starting place before they fight on (`sentBack`:
  `post` + `runsBack`, given up after 7 s). Endless only.
- **Won is won** (`state.waveWon`): once the last enemy of a wave is down nothing hurts the warband. Before, arrows in the air and the called
  fiend's landing went on hitting, and killed, while the King sank. His whole fall is seen (`lastOneDown`).
- **The clock** (`foesSeen`): whenever somebody new appears, progress counts from there. The Eclipse Warden who becomes two is whole again, and the
  clock ended runs that were winning. Mending Aura now lasts as long as a wave can (it stopped after 120 s).
- **Whole runs, human-speed taps, the six warbands of `REAL`**: good picks win (wave 100 beaten) 24 of 48 for the strongest (three Legendary heroes, level 99, Legendary gear; median past 100, 39 min),
  14 of 48 for a warband that has just finished Elite (median 93), 0 of 24 fresh from Hard (69) and 0 of 24 fresh from Normal (37). Random picks:
  1 of 48 (76) and 0 of 48 (59). Bosses last 16-42 s and are beaten 94-100 % of the time there. The gap between good and random picks grows with the depth.
- **Your boons** (`engine/BoonSums.ts`, `BoonBox` in WarSides; computer only): what all the boons come to, at the right side during the fight, in full light
  beside the cards while the next is picked. Read off the live `teamMods` against what they were before the first boon, so Momentum, Siege Train, Soul
  Harvest and Rhythm climb there too, and ranks that multiply show their true product (Arcane Flood finished: +348 %, not the card's +200 %). A new kind of
  boon needs a line there: a test picks every boon and wants at least one.
- **Tests that start at level 1 die in wave 2**: `RUN` in endless.test.ts has level 50, `runTo(wave)` goes straight to a wave.

### 4s. Survivors and rivals: how units join (2027-01-01)

Units are not in chests any more. What is left of lost warbands is found on the way down, in a scripted scene, walks along
wounded, and joins with the dungeon's first clear (`milestoneUnlocks`, as before: nobody can be missed).

- **Data**: `data/survivors.ts`. Who, where (`room` or `boss`), how (the staging), the lines, the clue. Everybody in it MUST
  also be one of that dungeon's `milestoneUnlocks` (tested), except who `needs` somebody: the Ice Mage is thawed only by a
  band with the Fire Mage in it (`stuck` otherwise), and can be found on any difficulty.
  `tells` may depend on who walks along; `last` is what they say when the boss is down. Lines at most 110 characters. Nobody in The Depths speaks of
  seals: that story begins with the first broken one.
- **The run** (`data/dungeonRun.ts`): `lost`, `along`, `found`. One a room, from the second on, in rooms with a fight; the boss
  waits (`bossDepth`) until everybody is found. `makeRun` gets whom the player owns only on Normal and without a key; with
  `null` a run is what it always was.
- **The sim**: `MatchOptions.survivors`, a match input (in the replay). `placeSurvivors` draws nothing from the RNG.
  `Unit.survivor` takes no place of the band (`countActive`) and no gear. `WOUNDED` is what they have left; `MADE_UP` is what the
  monsters get for each of them. **Weaker survivors do not make a room harder** (a body that takes hits is what helps),
  so it is `MADE_UP` (`madeUp(dungeon, tier)`) that keeps a dungeon as it was. The Depths, level 1 and 3 starters without
  gear: boss 119 s and 53 % health left, with company and without. The other eight on Normal, the warband of that
  stage: rooms 98 to 100 % won (90 to 100 % without), bosses 90 to 100 % (88 to 100 %). A better equipped band gains less from
  a wounded helper, hence the smaller numbers there.
- **Rivals** (`data/rivals.ts`): the Orc hunts in The Wilds and makes a contest of it (next point); the Assassin comes for
  the lamp, in three dungeons from The Overgrowth on (`save.ambushes`), and changes sides the third time; the Warlock waits in The Fallen Cathedral (`GROUND`), once there is a lamp, in any round. Nobody in The
  Depths, the Bonefields, the rift or on a key, nor where two are lost. `whoIsThere` decides, `run.facing` is the room,
  `MatchOptions.rival` the match input. `ALONE` is what one is worth, **`crowd` how many monsters are left beside it**: the
  Assassin with a full room was won 2 to 27 % of the time, now 90 to 100 % (Warlock 92 to 100 %). It is no monster of the dungeon
  (`battleEnemyLedger`), and never falls for good: `startBeaten` gets it up again before the seal and the chest. A rival's body does not fade
  (`lingerOf` in MotionFx), and it gets up by its own death clip running backwards (`Unit.reforms`), the Warlock slowly: the King
  lets go of him. The Assassin comes and goes in the cloud of Polymorph (`TalkScene.smoke`, `drawCloud` in SheepFx).
- **The Orc's contest** (`engine/KillRace.ts`, `state.race`): two seconds into a fight he comes in by a side way, on the
  player's side and nobody's (`Unit.rival`: no place, no deeds, no box, and `evaluateOutcome` counts the band without him). From
  then on every monster struck dead counts, for him or for the band and all it called up. More or as many, and he walks along and joins; fewer, and he
  runs off and is there again on the next visit (`goDeeper` gets `outdone`). The boss waits until he has come (`holdsUpBoss`),
  for he is nowhere else. The sim stands still while he talks (`bargesNow`), the score is `Race` in WarHud. `ALONE.orc`
  holds both ends: his blow decides the contest, `crowd` and `more` (at a time) keep the room as hard as without him. Bands of
  the stage on Normal: 77 % of the contests won without the Ogre along, 87 % with him; rooms 90 to 93 % won (90 to 96 %
  without the Orc), 61 % health left (52 to 67 %). His blow works in steps (so many blows to a monster), so measure after any change: at 3.8
  instead of 3.4 only 38 % were won.
- **The scenes**: `hooks/TalkScene.ts` (walks, strikes, whose line it is), `hooks/scenes.ts` and `scenesFound.ts` (one class a
  staging), `scenesRivals.ts` (arrivals, and beaten). They play
  while the march-in holds the sim, on real units; everything the sim owns is put back before the fight is let go, so a
  scene can never change one. Dark rooms, eyes, chains, ice, cables and circles: `engine/SceneFx.ts`. Hiding is taken off while a scene plays (a
  Trickster nobody can see tells no story). Bubbles: `components/battle/WarTalk.tsx`; a unit's `pos`
  is its FEET. A bubble goes under its speaker when it would hide whoever is spoken to.
- **After the boss** `startFarewell` runs before the seal and the chest (`goOn` in BattleScreen).
- `save.met`: who has been found once. They say one line the next time, and the Archivist's list (`BookPage.lost`, front of
  Heroes of the Arena) begins with the first of them.
- **Chests**: `CHEST_PURSE` (150 gold) as often as there was a unit (`CHEST_PURSE_CHANCE`): what a unit paid that was owned already.
- **Feuds** (`data/feuds.ts`, 2027-01-02): the ten born Legendary are won on **Hard and nowhere else** (no keys). Each is fighting its
  dungeon's rare one when the band walks in. `feudWaits` decides, `run.feud` carries it, `MatchOptions.feud` is the match input (in the replay).
  The rare room is then the only place the rare one is met: none at the boss (`suppressQuestRare`), and `FEUD_CHANCE` (0.4 per choice
  of paths instead of 0.28) keeps a descent as likely to meet it (41 %). Once everybody there is won, the rare one on Hard is as it was.
  - `placeFeud`: the rare one stands on the field from the first tick (`placeFoe`), its enemy beside it (`Unit.survivor`, `yields`), and the
    room's other monsters come on top. **Left at that the rooms were much harder** (43 % won instead of 72 %), because the rare one
    used to come late. `left` (the helper's health and blows) and `crowd` (how many of the others) are measured for each room: 73 % won and
    49 % health left with them, 70 % and 45 % in the same rooms without (six bands of the stage, levels 38 to 62). Since the owner found the
    Mystic Archer's "a little too easy" and the Seraph's "too easy as well" those two are harder than that on purpose: 52 and 57 % by those bands,
    91 and 83 % by the four starters with a player who taps in time (before: 97 and 97). More of his own health did nothing at the Cathedral;
    what did was `foe`, the rare one's blows 1.2 times as hard. Without a single tap it was still won 8 times in 10 (the owner noticed): the Seraph mends
    everybody at once. So `slow` 1.8 there, on what a tap would have kept off somebody. After the Seraph itself was toned down that night the room is
    left .9, crowd .8, foe .9, slow 1.8: four starters win 81 % tapping in time, 63 % late, 27 % never.
  - **The Seraph toned down** (the owner: "Tone it down"): Divine Light 100 -> 35 and its glow 6 -> 2, Sanctuary 55 up to 150 -> 20 up to 40 (it leaves
    a bigger shield alone now). Before, any band with it won 97 to 100 % of Elite bosses without a single tap; the heal alone did 81, the bubble alone 90,
    so both had to go down. Now 63 % with Knight, Archer, Mage (the Cleric in its place: 23, a Priest: 33), 37 with Warrior, Orc, Ranger; with taps 95 to 99.
    Arena 80 -> 62 % beside three starters. Seraphiel keeps the old bubble (`FORSWORN_SANCTUARY`, and its own text). Measure with `stage-unit` (BAND=).
    **Always measure a room with no taps at all too**; the other eight are won 6 to 38 % that way.
  - `hooks/scenesFeuds.ts`: nine stagings on `Feuding`, and `settledScene` after the win. They spar while the march-in holds the sim:
    `Stage.shoot`/`strikeForShow` show shots and blows that hurt nobody, `settles()` puts both back as the fight knows them before its first tick
    (tested: the same fight to the last byte, whether anybody listened or not). `BattleSnapshot.staged` lets ShotFx draw them.
  - Won, they join on the spot and for nothing (`recruits`), fallen or not: they get up first. In the Sealed Vault the rare one is the
    Archmage, and joins together with the Aegis Knight. Lost: one line the next time (`again`). Nobody walks along for the rest of the run.
  - At the fire they say that they go ahead to the keep (`fire`; in the Vault the Archmage answers, `then`), and when the band takes its path they
    leave at the bottom, the way the band came (`goesHome` in `OutroCinematic`).
  - `Unit.posed` (clip and frame) and `Unit.shrunk` are for scenes only and gone before the fight: the Engineer's wrench (`tinker`, drawn facing east
    only) and the open Automaton; the Outlaw's `dodge_l`, `dodge_r`, `duck` in time with each stab, through the count as well; the Archmage's spell.
    `shrunk` is the one size that is not held to whole pixels (`blitPixelFrame`), or it would be a single jump. No health bar over whoever is posed.
  - What a scene throws about for a moment (smoke, sparks, a bang with soot, lights) is a `Brief` (`TalkScene.shows`, drawn in `SceneFx`).
- To look: `mockups/try.html?found=<unit>` (`all` for The Depths from the first room), `&again` for somebody met before;
  `found=<one of the ten>` opens its feud on Hard; `found=ice_mage&band=knight,healer,archer,fire_mage` thaws; `found=assassin&beaten=0..2`, `found=warlock`, `found=orc`.

### 5. The Depths spawns bypass the deploy() path
`WaveController` (the PvE horde director) pushes monsters into `state.units`
directly — no deck bookkeeping, no deployment records (waves rebuild
deterministically from seed + floor, so replays don't need them). Its queue
doubles as `enemyReserves`, which is what keeps a momentarily-cleared board
from counting as victory while monsters are still waiting off-screen. It owns
a private RNG stream, so Depths never perturbs Arena determinism.

### 6. Sprite art is presentation-only
`assets/sprites.ts` puts one unit on the battle canvas: its shadow, and the right picture out of
its strips (`assets/imageSprites.ts`, manifest in `public/sprites/pixel/`). Only the read-only
`Renderer` calls it. Changes there never touch determinism.
- **There is no other look to fall back on** (since 2026-12-26), so nobody may depend on their whole
  set of pictures. `getPixelFrame` draws from whatever is here: the clip if it is, else a still
  turned the right way, else the one picture of the unit standing and facing us. That picture of
  EVERYBODY comes in one file of its own (`stances.pack`), fetched at the gate and decoded once
  the hub is up (`preloadEverybody`).
- **The game never asks for a unit's PNGs one by one** (since 2026-12-26). They stay separate files
  in `public/`, drawn and installed as ever; the build (and the dev server, on the fly) puts each
  unit's into one `<id>.pack` and the entrances' into `arenas/fx.pack` (`build/packs.ts`, read by
  `assets/pack.ts`). Nobody edits a pack. Why: a first visit asked for about 4,400 files, and
  Netlify then stopped answering that connection for minutes (measured on the live site
  2026-12-26). ⚠ So do not add pictures by the hundred as files of their own.
- **What fails is tried four times in about 3 s** (`assets/loadImage.ts`: units, rooms,
  entrances, chests, menus), then again every 4 s, past the browser's cache. What came is kept.
- **A battle's clock stands still until it can be seen** (`hooks/firstSight.ts`): its room, one
  picture of everybody in it and its monsters' entrances. No longer than 8 s, never in PvP, and
  units can be placed meanwhile. The fighters' other pictures are asked for after that, so
  that they do not hold up the room. Try it with pictures blocked: `Network.setBlockedURLs`.
- **A new unit or monster needs its strips in the manifest** before it can be seen at all, and
  a line in `SHADOW_BY_ID` if it is big or flies.
- **The clips carry all of a body's motion.** `Unit.facing` is 1-bit sim state; which of the eight
  views to draw comes from the target's position (`dir8` in `Renderer`).
- **What flies (2026-12-27): `engine/ShotFx.ts`.** Everybody who shoots has a projectile of their own: arrows in
  each archer's colours, flame, ice, bone, a slug, a spinning knife. They are painted in code as whole pixels
  (`assets/shots.ts`: `SHOT_OF` says who shoots what, `LOADED` the burning, freezing or poisoned one, `SPELL_SHOT`
  the spells') and leave the staff, the string, the muzzle or the hand (`assets/shotTips.ts`, eight views each) for the
  middle of the target's body. Presentation only: the simulation's shot still slides over the floor from middle to
  middle, and all that is read from it is how much of its way is left.
  - **The picture that lets go of it is `hit` in the manifest**, the same one standing and walking: 3 for bows, guns
    and throwers, 4 for casters (their light bursts one picture after the staff is up), 5 for three of them.
    `check/hits.cjs` holds the list and writes it; `install.cjs` asks it. ⚠ `getPixelFrame(…, "attack", phase)` starts
    at that picture. Whoever counts pictures (an entrance that shows a swing) uses `getAttackFrame(id, dir, i)`.
  - **The Engineer's turrets roll** (the owner, 2027-01-02): he sets their `moveSpeed` to his own as he builds one (`kits/engineer.ts`); in the row it is
    still 0, for the Ancient Automaton's, which stand guard. They walk and shoot like any shooter, on the sentry's own strips. They set off while the crate
    is still opening, so `SummonFx` lets them catch up with themselves out of it (`ROLLS_OUT`). Measured where he can be had (Hard from the Deep Forge
    on, and Elite; `stage-unit`, Knight, Cleric, Mage and him, geared for it): rooms all won either way, with the same life left, 5 s sooner; bosses fall in
    108 s instead of 135 on Hard; Elite bosses without a single tap 48 -> 66 % won. (Of the ten that is third: Seraph 96, Druid 68.) His feud room: no change.
  - **The Engineer's gun stays at his shoulder** while he goes on firing (the owner, 2027-01-02; `engine/Shouldered.ts`, looks only). It comes up when somebody is
    within 60 px of his range, stays up between shots, on the move and from foe to foe, and goes down 1.2 s after the last reason for it. His clips under
    `moves`: `raise`, `aim`, `fire`, and the same three walking (`engineer/shoulder/shoulder.py`, a layer over `arm/engineer.py`, which is the one that matches
    the game). Seen from his right and from behind (e, ne, n) the gun sits at the right shoulder, clear of the head, with the elbow out (`ATT_R`; the
    owner could see neither the arm nor the gun there); his `attack` strips and the muzzle in `shotTips.ts` follow. No second attack any more: a shot from the hip
    would take the gun down (kept in `docs/_archive/engineer-hip-shot`).
  - **Second attacks (2026-12-28).** `attack_alts` / `walk_attack_alts` in the manifest take turns with the main one, swing by
    swing: so the Ranger's second is on every second shot, the very ones his volley goes off on. The Mystic Archer's belongs to the
    shot that sets an enemy off, and his marks sit on the enemy: `engine/MysticShots.ts` looks ahead and says which to show
    (every third shot on one target; the count starts over with the next). The Cleric's comes at random (`engine/MixedSwings.ts`:
    about one in three, never twice running, worked out from who he is and which attack it is, so a replay looks the same); while
    he casts his heal he always holds up the staff. Where a shot leaves in a second attack: `SECOND` in `shotTips.ts`, measured for
    every shooter that has one drawn (`SECOND_WALKING` for the Hunter, who kneels for it only when he stands; `check/tips.cjs` with
    the word `second` draws them). They all let go in picture 3, also a caster's whose first attack does so in 4 or 5. Put one in with `check/install_second.cjs <id> <folder>`;
    `install.cjs` afterwards keeps it. All 32 playable units and summons that had one attack now have two; a mirror image takes
    the Archmage's in turn (`bodyOf` says it is on his strips).
  - **Runs (2026-12-28).** `run` in the manifest, for the 17 that fight hand to hand (`install_second.cjs <id> <folder> --run`);
    whoever has none walks (`getPixelFrame(…, "run")` falls back). `engine/Gait.ts` says who runs, looks only: from 80 px before it
    can strike, walking the last 28; always in a charge, out of a marked patch and in fear (turned away from what scares it: `facingOf`; since 2026-12-28 a charger flees too, and charges on after); never slowed, held up by others
    (under a third of its speed: nobody gallops on the spot) or with nobody to go to (the way to the next room); a step once
    changed is kept half a second. Nobody is any faster for it. A run has the stride of the walk and the same foot in the same
    picture, so it can change at any step: keep that in every new one. Whoever charges looks at `chargeTargetUid`, not at
    its own target (`facingOf`): the boar rushed to its Hunter's side sideways (the user spotted it).
  - **Both arms stay in sight through a shot (2026-12-28).** A hand that flies straight back, or an elbow under a hood, a fur or a
    wide sleeve, looks like a missing arm. After the release the string hand goes back OUTSIDE the hood; under a deep collar the
    forearm is drawn over it (`draw_over` in `archers/archer.py`). Look at all eight views, picture by picture, 1 to 5.
  - **No knees through a long robe (2026-12-28).** Under a robe that hangs to the feet the walk's knees break through the cloth
    as dark patches. The Mystic Archer's hidden legs are drawn next to nothing wide (`P_COAT` in `archers/archer.py`); the shoes stay.
  - **No elbow through a cloak (2026-12-28).** An arm drawn back for a blow breaks through the cloth behind him as a brown patch. In the
    rogue family `tuck()` (`rogues/rogue.py`) holds it just inside cloak and shoulder cape; the forearm that comes out in front, or
    past the edge from behind, stays free. Not for arms that hang outside on purpose (the Assassin, the Silencer).
  - **No thigh through a tunic (2026-12-28).** A tunic's skirt modelled as a stiff ring round the hips lets the thighs out as a dark patch
    under the belt. `over_thighs()` (`archers/archer.py`) lays it over them, frame by frame; a belt pouch goes out with it. For the
    Archer, the Ranger and the Hunter; the Mystic Archer wears a robe.
  - **A hand may not melt into the arm (2026-12-28).** Glove, sleeve and what lies behind in one colour lose the hand as soon as it moves.
    The user picked a dark line round forearm and hand where they cross the body over a lighter glove: `arm_edge` in
    `archers/variants/hunter.py`, `ranger.py` and `archer.py`. The others inherit the Archer's file, so the Mystic Archer has `arm_edge=None`.
  - **Hair stays inside the hood (2026-12-28).** The Archer's fringe was a whole cap, a little bigger than the hood: dots on
    the back of the head, a dash on its side. `in_opening()` in `archers/archer.py` keeps it to the hood's opening.
  - **How long a blow takes: `engine/Swing.ts`.** The pictures of an attack used to be spread over the whole wait for
    the next one, so whoever strikes rarely did it in slow motion. Now a blow takes 1.2 seconds at most (giants 1.5),
    lands when the simulation says so, and in what is left its owner stands and breathes, or walks if a shooter is on
    the move. An attack has to begin in the standing picture, or there is a jump (`swingArt.test` looks at everybody's).
  - **A caster's pictures go with the spell** (`castPhase` in `SpellFx`): the staff goes up, waits, and the spell leaves
    it as it bursts. What is still charging when the fight ends goes out: the clock stands still from then on.
  - **A new unit that shoots** needs a row in `SHOT_OF` (or an old look; `RAISED_SHOT` for one that a promotion gives, by its new body), its eight tips, and its `hit` if it is a
    caster. `check/tips.cjs <out.png> 3 <id>` draws the eight views with a ruler to read the tips from, and a cross on
    what is written down. `shotFx.test` fails for whoever has none.
- **The hand-drawn art is kept, not deleted:** `docs/_archive/old-look/` (its README says what is
  where). Nothing loads it. `9ed7c6f` is the last commit with both looks in it.

### 7. The economy is meta-layer only (and its invariants)
Rewards/chests/unlocks (Economy slice 1) never touch the sim. Rules that keep it
sound:
- **Every number lives in `src/meta/economy.ts`** — prices, gold rewards, chest
  odds, milestone unlocks. Tune there, nowhere else. `src/meta/` must never
  import from `state/`, `engine/`, or React (types-only imports are fine).
- **Chest rolls are pure + seeded** (`src/meta/rewards.ts`): the drop-time seed
  is stored on the `ChestResult`, so a server can re-roll and verify. Never
  `Math.random()` in reward logic.
- **Grants happen exactly once**: BattleScreen's `recordedRef` guards the
  battle-end effect, and `grantBattleRewards` folds EVERYTHING (gold, chest
  contents, floor progress, milestone) into ONE `setSave`. Keep `setSave`
  updaters pure — StrictMode runs them twice in dev; roll first, then fold.
- **deck ⊆ unlockedUnits** is enforced in `sanitizeDeck` (persistence) AND
  `setDeck` routes through it. New units added post-v3 arrive locked for
  everyone — only the one-time v2→v3 migration grandfathers everything.
- **Grant-then-reveal**: rewards are committed before the results overlay
  animates; the chest tap is ceremony, so leaving early can't lose loot.
- **The ten born Legendary** (`BORN_LEGENDARY`, `data/feuds.ts`) are in no chest and have no price (`purchaseUnit` refuses
  them): each is won by beating the rare one of its dungeon on Hard, in the room where it is fighting it already (§4s,
  Feuds). Until 2027-01-02 the rare one made them buyable for 2,500 gold (`questUnlocks`, `QUEST_LOCKED_UNITS`): gone.
- **Dungeons are data** (`data/dungeons.ts`): a `Dungeon` owns its tiers/boss/
  scaling/budget/theme/floors + one `rare` (`RareSpawn`). The Depths is
  `DUNGEONS.depths` (wraps the legacy `depths.ts` tuning unchanged → byte-identical
  waves; that's why `depths.ts` still exports the Depths globals + the shared
  `DepthsTier`/`RareSpawn` shapes). WaveController, MatchController (`dungeonId`
  opt), `computeBattleRewards` (`dungeonId`), `FloorPickerSheet`, and the new
  `DungeonMapSheet` are all dungeon-driven; the depths branch reads `dungeon.theme`.
  **Save v6**: `save.dungeons` (per-dungeon `{highestClearedFloor}` map, via
  `highestClearedFloorOf`) replaced the single `save.depths`; `migrateSave` copies the
  legacy field into `dungeons.depths`. Adding a themed dungeon = a `DUNGEONS` row
  (incl. its `levels`, its `might` + `gate` link into the chain — see §8) + its
  monsters (kits/sprites reuse existing draws) + its `rare` (and a feud in `data/feuds.ts`, if
  somebody is to be won there).
  All six themed dungeons are built (PR #50). **The dungeons form a gated chain**
  (registry order = chain order: Depths → Bonefields → Wilds → Overgrowth →
  Sealed Vault → Deep Forge → Eclipse Spire), each `gate: {dungeonId, floor}`
  requiring the previous dungeon's floor 5. `isDungeonUnlocked` NEVER re-locks a
  dungeon that has its own cleared progress (pre-chain saves may hold
  out-of-order clears). Boss-floor first-clear chests grade up the chain via
  `bossChestTierFor` (rewards.ts): Depths silver → themed gold → Deep Forge
  arcane → Eclipse Spire dragon — then the difficulty tier bumps that grade up
  the ladder (`effectiveBossChestTier`: Hard +1, Elite +2, clamped at dragon),
  so arcane/dragon also drop from Hard/Elite runs and deep endless milestones.

### 8. Unit levels are a match INPUT; summons inherit via the spawn queue

Unit XP/levels (save v8, `save.unitXp` — TOTAL XP per defId; the level is ALWAYS
derived via `meta/leveling.levelFromXp`, never stored) scale hp/damage only.
Rules that keep the system sound:

- **The road to 99** (the user, 2026-12-27; plan and picks in `docs/level-99-plan.md`).
  Every number lives in `src/meta/leveling.ts`: levels 1–30 are what they always were
  (+5 % health, +3 % damage of level 1 each; 50 × level XP), from 30 on every level is
  2 % on top of the last, and the XP step climbs by 3 % of itself a level (508,800 in
  all). The pacing is an executable spec in `meta/__tests__/leveling.test.ts`.
- **Every fixed amount grows** (`engine/Growth.ts`). A kit never deals, heals, shields or
  poisons with a bare number: `grownHit(unit, 25)`, `grownHeal(unit, 32)`,
  `grownRider`; what gear or a spell does goes through `levelHit` / `levelHeal` (the
  wearer's level, no rank). A share of max health or of the unit's own damage already
  grows. `growth.test.ts` reads the source for bare numbers. A number in an ability's
  WORDS is written `{d25}` (damage), `{h32}` (health), `{h6*4}` (four times that),
  `{r3}` (rank alone) or `{w8}` (a wait the rank shortens), and `unitFacts.spoken`
  says it at the unit's level; gear's words take the wearer's level
  (`describeItemKey(key, level)`; shop, forge and book quote level 1).
- **Ability ranks** at 20, 40, 60, 80, 99, warband units only: 8 % stronger, 3 % sooner
  each. They ride in `grownHit`/`grownHeal` and `rankedTicks`, never in basic attacks. A
  summoner's rank goes to what it calls (`calledPct`). Monsters and rares have none.
- **A unit whose damage is worked out anew each tick** (Berserker, Eclipse Herald, the
  Druid's bear) starts from `unit.baseDamage`, what it was placed with, not from the
  data row, or level and weapon would not count.
- **XP Stones** (2026-12-28, save v22: `stones`, `xpBoost`). Rules are pure folds in `meta/stones.ts`, prices in
  `meta/economy.ts` (`XP_STONES`, with what was measured). `STONE_GAP` keeps stones AND double XP five levels under
  the best unit. **Everybody's XP from a fight goes through `payUnits`**: `battleGrant` saves it and `BattleScreen`
  shows it from the XP and boosts frozen as the room began, so the two cannot differ. `paysDouble(ctx)` says which
  fights count (dungeon rooms won; a treasure room passes `hoard: true`). Stones used at the fire count from the next
  room on, because each room reads its levels as it starts. Specs: `meta/__tests__/stones.test.ts`, `battleGrant.test.ts`.
- **The bake happens in ONE place**: `createUnit(defId, team, pos, level)`.
  Level 1 is the exact identity, so unleveled sims are byte-identical to
  pre-leveling builds. Levels are a deterministic match input (like the seed):
  `MatchOptions.unitLevels`, frozen by BattleScreen at mount (useState
  initializer — re-deriving from live save after the grant would re-create the
  match under the results screen) and recorded in `ReplayData.unitLevels`.
- **Summons inherit their creator's level via the spawn-queue `level` stamp**
  (both `pendingSpawns` and `state.damageSpawns` in CombatSystem carry it;
  `flushSpawns` bakes it before `init` runs, so inits that derive from maxHp —
  Slime Knight rebirth — scale correctly). This is FREE for any kit using
  `ctx.spawnUnit`. A NEW spawn path that calls `createUnit` directly must
  choose a level explicitly (endless boon pets deliberately stay level 1 —
  they scale by the wave curve instead).
- **Dungeon monsters have REAL levels too**: `Dungeon.levels` says them for each mode
  (Normal 1–34, Hard 35–59, Elite 60–84), rares and bosses one higher
  (`monsterLevelFor`), through the same `createUnit` bake, so badges and tooltips
  render and their summons inherit. The numbers are the dungeon's own, not worked out
  from its place in the chain: a new dungeon can go anywhere without moving another.
  `recommendedLevel` (three over its monsters) is what the atlas prints.
- **Tuning a dungeon's rooms: `Dungeon.might`**, one number a mode, times the health and
  blows of everything in it (WaveController and the mimic in RoomGuests). Legendary gear
  is worth several times a bare band, so equal levels alone were won 100 % on Hard and
  Elite. It is measured, not guessed: `MIGHT=<dungeon> npx vitest run mightSweep` plays
  five bands three levels over the monsters, in the gear of that stretch, and looks for
  93 % of rooms won. At one level over it is a gamble, at eight a stroll. Every dungeon
  but the Depths climbs half as steeply from floor to floor as the Depths do
  (`HP_PER_FLOOR` …), or the deep rooms were a wall.
- **`Dungeon.rooms`: the plain rooms once more on top** (2027-01-01, "yes rooms too"). `mightSweep` plays its bands without a quality, all
  Uncommon; once units go up to Epic and Legendary nothing from the Deep Forge on Hard onward could be lost (99–100 %). So the last four dungeons
  on Hard and all nine on Elite have a second number, 1.09 to 1.21, found with the warband of that stage (`src/__verify__/mine/room-tune.test.ts`:
  `GRID=1,1.1,1.2`, `FIND=1`, `ONLY=id:tier`; 93 % again, 92–98 on other seeds). **Only for plain rooms:** the boss's and the rare's are set
  one by one (`BossStrength`), the mimic has his own, a cursed one is hard as it is. Set `rooms`, not `might`, for this: `might` moves all of those too.
  Keys play with Elite's. The rift has none: its rooms are meant to be won.
- The per-floor multiplier and might stay a SEPARATE post-bake on top of the level
  (nested rounding: `round(round(def × level) × floor × might)`; tests asserting exact
  stats must nest, not flatten).
- **Endless looks at nobody's level** (since 2027-01-01, 4r): its monsters stay level 1 and its one climb is the
  same for every warband. (Until then they grew with a warband past its 30th level, `EndlessController.grown`, gone.) The **arena mirror** is
  unchanged: the enemy deck is at the player's average level (`MatchController.enemyLevel`).
- **The difficulty TIER is the third frozen match input** (save v14): picked on
  the dungeon card (`LandCard` pills), stamped into `DungeonRun.tier`, and
  plumbed `MatchOptions.tier → WaveController → monsterLevelFor` exactly like
  `unitLevels` — it never draws RNG, so one seed spawns the identical
  composition/positions at every tier (spec-guarded). `TIER_REWARDS`
  (economy.ts) owns every tier reward number (gold mults ×2/×3, chest bumps
  +1/+2, per-tier boss first-clear shards). The per-dungeon ladder (clear
  on Normal, Hard, Elite) persists as `DungeonProgress.clearedTiers`
  monotonic flags (`isTierCleared`/`highestUnlockedTier`); Normal's cleared
  signal stays `highestClearedFloor` — the gate chain and the world map never read
  tiers. **Endless opens with the last boss of Normal** (the user, 2027-01-01: "endless to only
  activate after beating the normal story"), together with Hard: one rule, `storyBeaten` in
  `data/rift.ts`, for the pit on Home, the Archivist's word, and the daily, weekly and monthly quests. Milestone gifts grant on the NORMAL fold branch only;
  `replayGoldFor` keeps reading the NORMAL level (the tier's goldMult
  layers on top — feeding the tier's level would double-dip). `ReplayData` is
  deliberately NOT extended with tier: depths runs already aren't
  replay-reconstructable (it omits dungeonId/floor/encounter too).
- **XP rides the reward fold**: `computeBattleRewards().xp` → whole-deck fold
  in `grantBattleRewards` via `addXp` (the SAME clamp the results card's preview
  uses — preview must always equal the persisted value). What a room pays goes by the
  level of its monsters (`xpPay`: 1 at level 1, 5.15 at 84), rounded first, then the loss
  fraction rounds off that; Arena and Endless go by the warband's own level.

### 8b. A promoted unit (2026-12-28; everybody up to Rare since 2026-12-30, Epic and Legendary the Knight and the Cleric)

- **Everybody but the ten born Legendaries is born Uncommon** (`rarity` in `data/units`), with one move; one more at every step. What each step teaches
  is `PROMOTIONS` (all 19 have `rare`; `stepOpen(id, to)` says whether a step is built). Quests, chests and the enemy's decks go by the born rarity.
- **A kit asks for its moves**: `knows(unit, move)` for a move that existed before (true for whoever is not in `PROMOTIONS`, so monsters that share a kit,
  the Dryad or the Penitent, keep all of theirs), `learned(unit, move)` for a new one (never true for a monster). A new kit with steps must do the same.
- **Old saves keep what they own** (v29, `keptQualities`): a Rare or Epic from before stays one. `unitQuality` says it, not `data/units`.
- **An Epic from before without a new Epic move** keeps the moves he had. `stepOpen` is false for his next step until it is built.
- **In the arena** the rest of the band fights as Uncommon. The other side's first unit comes at the quality of yours, as far as it has steps (`mirrorQualities`).
- **The Mage's ghost** (`visage_ranger`, `VISAGE_IDS`) is a unit of its own that borrows the Ranger's kit and pictures, painted over in `RuneFx` (`inViolet`).
  It does not count towards the cap in `flushSpawns`. Its first shot waits until it has formed.
- **To try it**: the try page's `?rise` (green Knight, ready), `?rise=half`, `?rise=rare`, `?rise=rarehalf`, `?rise=all`, `?rise=moves` (`&fight`, `&deck=a,b,c,d`, `&lv=`).

- **Quality is a match INPUT** like levels and gear: `MatchController`'s `unitQuality`, stamped as `unit.raised = {to, waits, spent}` in
  `deploy()` for the player's side, kept in the replay. No `raised` = the unit it was born as, and every `raised` check is behind that,
  so a fight without promotions is the same to the last byte.
- **The table is `data/promotions.ts`**: move and body for each quality (`also`: a second move of the same step, as the Orc has at Epic: Thick Skin and Execute). `arenaQualities(deck, all)` is the arena rule (only the
  first of the deck keeps it, the rest fight as Uncommon); the controller applies it itself, so no caller can forget.
- **Kit seams** (`kits/UnitKit.ts`): `epicMove(unit, ctx, safe)` after `onReactTick` (its wait is `raised.waits.epic`, counted down by
  `CombatSystem`); `onAllyWouldDie(unit, ally, killer, blow, ctx)`, asked in uid order in `dealDamage` once nothing of the ally's own
  saved it, returns how much of the blow the saviour takes; `comesBack(unit)` for one who gets up again by himself (the Slime Knight), who
  is never saved. `epicAtOnce: true` = the Epic move takes no time (the Cleric's Mercy): asked before the unit steps out of a mark, in the middle
  of a cast too, and whatever it was doing goes on. A second cast on the one cast bar says whose it is in `raised.casts` (Miracle, from
  `onActTick`), which is the name the party box shows. `onChargeContact` may return true: that WAS its blow, so its next swing waits a full turn.
- **`soon: true`** in `PROMOTIONS` = the move is built, the look is not (nobody at the moment): whoever fights at that quality (try page) has it, `stepOpen` is false, so nobody
  goes up to it, no rival comes with it, and he cannot be the hero of the seals (`heroIsReady`).
- **Ghosts of our own units** (the Mage): `VISAGE_OF` in `data/units.ts` says whose kit, body and stance each has; `inViolet` paints it (steel and white cloth on a
  darker scale). A ghost shares a kit but has none of its promoted moves: `learned()` is false for it.
- **Something that comes with a unit but is no unit** (the Archer's falcon): `brings:` in `PROMOTIONS` fetches its pictures, `install.cjs --flies` puts them in (no death, no
  corpse), `raised.dive` is all the simulation knows of it, and `engine/FalconFx.ts` flies it. `blowPower(unit, target)` is the kit seam for a blow that is worth more or less.
- **A turn nothing can take away**: `ownTurn(unit, ctx, clear, safe)` in a kit runs before stuns, targets and blows; true = that was its turn. The Warrior's Bladestorm
  (`raised.storm`) and a called demon that is still climbing out (`unit.climbs`) use it. Whoever has no target in such a turn is turned to a side of its own (`facingOf`), so the storm calls `updateTarget`, and a called demon gets its target when it is called. In the storm `unstoppable(unit)` is true: no stun, slow, fear, sheep, silence or snare, no
  grip, pull or throw. A spin in the storm can be his last (thorns), and `onDeath` ends the storm: look again before going on with it. **Whoever writes a new grip or push asks `unmoved(unit)`** (engine/StatusEffectSystem), never `getUnitDef(id).immovable`.
- **Called by a promoted unit, one at a time** (the Mage's ghosts, the Warlock's demons): they count toward its three places like anybody it calls (§4). `DRAWN_AS` says whose pictures
  it wears; only the ghosts are painted violet (`VISAGE_IDS`). 
  The Warlock's eleven are `CALLED_DEMONS` in data/units (`pact_hound` and so on, made from the rift's rows at `CALLED_STRENGTH`); ask `demonOf(id)` wherever something goes by the rift's own id.
  Packs and climbing times are in `kits/calledBeats.ts`, what is different on our side in `kits/calledDemons.ts`. A new demon of the rift needs a line in each, a `Way` in GateFx, a beat in sfx and its
  face in `FACES`. Taps, rings and `tapFight` leave them out: they are no bosses.
  **They never turn round** (the user's wish): `riftFor` and `comesOut` in calledBeats say where the rift opens, where each lands and which way it looks (`unit.cameUp`), all of it in the simulation;
  `cameLooking` in GateFx keeps it so, and `outOfTheRift` takes whoever stands before it (`isAhead`) if its foe fell or went past.
  Climbs of their own are `arenas/fx/climb_<id>.png`, eight rows for the eight ways, put together by `check/climbs.cjs`. A demon without one just rises in its standing picture.
  While it climbs it is drawn at the depth of the rift (`climbsAt`), not of the place where it lands.
  The rift, the climb and the pact are drawn by `engine/GateFx.ts`, the Warrior's wind by `engine/StormFx.ts`.
- **Once a fight** is `raised.spent`. A dungeon room makes its units anew; Endless does not, so `EndlessController` clears it each wave.
- **The look**: `bodyOf(unit)` on the field; in menus `assets/wardrobe.ts` (`wornBody`, `wornRarity`). A battle puts on what is worn in
  THAT fight (`useWardrobe`): in the arena a Legendary Knight further back shows his born look in his box too.
- A new body needs all 64 pictures (stand, walk, run, both attacks), and its name in `gait.test.ts`.
- **A look too big for a card** (the Epic and the Legendary Ogre; a card takes 56 x 69 px): the same look drawn a little smaller, standing and facing us only (`ogre_epic_box`, `ogre_legendary_box`,
  `install.cjs <body>_box <folder> --south --flies`), named in `IN_A_BOX` in `components/keep/sprites.ts` and drawn with `boxed: true`. Never shrink the sprite itself. Pedestal, own page and fight show
  the full size. The books' plates go by the look, not the unit (`plateOf` in `bookPages.ts`); `keep.test.ts` says which look needs a taller one.
- **What moves round a body without a rest is an `aura`, not part of its strips** (2026-12-31, the user: the Electric Mage's lightning stood still whenever a pose was held). `aura` in the manifest row: strips that run under and over the body on the clock of the field, each hung on its feet, chest, hat or staff; where those are in each picture stands in `pins`. `auraOf` in `assets/imageSprites.ts`, painted by `drawUnitSprite`. The Electric Mage has one at Epic and at Legendary. In the menus `around` (`components/keep/sprites.ts`) draws it, its strips come with `stances.pack`, and `paceOf` has a stage repainted often enough for it (the menus' own 7 a second make it stutter); a card that stands still shows it as one still picture (`STILL`). A look with an aura is installed like any other: `install.cjs` reads its `aura.json`.
- **Stand Your Ground (2026-12-31, `standYourGround.test.ts`).** What every knight is by nature, as Slippery is the rogues': `UnitDef.nature` with `firm`, asked through `holdsGround(u)`. While he takes no step of
  his own (`stride`), an enemy moves him only half as far as anybody else (`GROUND_GIVEN`, since 2027-01-01: "less push back not no push back at all"; until then not at all): in the crowd, which gives way for the
  rest (MovementSystem), by a hit that rocks him (MotionFx), and by a move that throws everybody back: half the way, and sooner on his feet. Measured: enemies shove him 46 % as far as with no such trait in
  the rooms of dungeons and 40 % in Endless; 1,536 fights each way are won as often as with no push at all, so his health stayed. **A new move that
  throws back calls `pushBack` (BossMoves); one that lets go of somebody it held calls `throwClear`**: him it has to put down somewhere, a knight too, and the Prince's ring of fire still puts everybody
  outside. Grabs and pulls work on him. Under a boss's body he slides out, 5 px a tick: the boss never moves.
  It costs the plain Knight rooms (57 in 100 down to 50, over 1,152 fights each way): nobody wastes a swing on stepping after him. So he has 230 health, not 200 (55 in 100), and the Mage's ghost of him 77 (a third). Both natures have a page at the end of the Book of Tendencies (`NATURES`, data/tendencies).
- **All nineteen have their Epic and Legendary since 2026-12-31**; `data/nextMoves.ts`, where moves waited for their looks, is gone. A new unit: its line in `data/promotions.ts`, its bodies, sounds
  (`CAST_SOUND` goes by the move), a timer in `components/battle/party.ts`.
- **What a unit makes out of itself** (the Trickster's `shadow_demon` and `shadow_clone`, `SUMMONED_UNIT_IDS` in `data/units.ts`): a clone is drawn as its owner (`DRAWN_AS`), dark and without the aura; whoever
  can call something needs a row in his party box too (`petsOf` in `components/battle/party.ts`) and the small face a line in `FACES` (`components/keep/sprites.ts`).
- The trial (`state/trial.ts`, the dev panel's switch) is `{}` in a real build. It lies on top of what the save has earned.

**The way up** (`meta/promotion.ts`, pure; save v29: `deeds`, `hearts`, `unitQuality`): milestones, since 2026-12-30. No copies, no Hard wins, no level.

- **The table** is `data/milestones.ts`: three milestones a unit, each with a count for Rare, Epic and Legendary; the bars never start again.
  Eight units have another bar for the Rare step, because the move it counts comes with Rare (`first` / `then`). Rare also takes 250 gold (1,000 until 2026-12-31), Epic 5,000 gold, Legendary 40,000 gold and one Demon Heart.
- **Where the numbers come from:** computer-played bands, about 40 runs a stage, through Normal, Hard, Elite and keys: how often each unit does each
  thing in an hour. All three bars fill at about hour 15 for Epic and hour 60 (level 99) for Legendary.
  Rare is meant to come easily (the user, 2026-12-31): about 45 minutes, some five runs, for the whole band at once. It was 4 hours on paper and 5 to 12 for a real beginner: the first
  dungeons have fewer foes and more lost fights. So its numbers are measured with green bands in the first five dungeons on Normal, one and five levels above the monsters. Whoever changes a kit (a cooldown, a
  dodge chance) changes how fast its bars fill: look at its row again. Words on the page must fit beside the full count (`panels.test.ts`).
- **Counting** is the simulation's: a kit says `ctx.did?.("taunts")`, `CombatSystem` notes blows, kills, saves and dodges in `SimState.deeds`, and
  `engine/Deeds.ts` adds the wins, flawless wins and bosses at the end. A boss counts for the whole warband (the deck) once he is dead, for who has fallen
  too, and even if the fight is lost afterwards (the user, 2026-12-31; `bossFell`); a win counts only for who still stands. Lost fights count too, in every mode. Helpers count for whoever called them.
  `battleGrant` folds it in with the rest in one write. Old saves start at nothing: nobody wrote it down.
- **A Demon Heart** comes from the last boss, whoever stood in front: a whole one on Elite, two pieces on Hard, one on Normal (`PIECES_ON`); five pieces make a Heart (`HEART_PIECES`, `addPieces`). On Elite he is two levels stronger after each win (`kingRise`, up to level 99;
  `MatchOptions.bossRise`). `hearts.won` is how often on Elite, `hearts.held` what is left to spend, `hearts.pieces` what lies beside it.
- **Whoever carries the lamp** needs none of it for Legendary: the ninth seal does it on the spot, for nothing, from whatever quality (`risen` in `meta/seals.ts`).
- `Road.open` asks that `PROMOTIONS[id]` has the form: whoever has none yet counts already and cannot go up.
- **Two layers of clothes** in `assets/wardrobe.ts`: `wear` (everyday, the provider sets it on every change of the save) and `wearHere` (the battle that is on,
  `null` when it is over). With one layer a save during an arena fight would have dressed everybody again.
- **The screen**: `components/keep/KeepRise.tsx`. The section on a unit's page is ordinary blocks (`roadBlocks`); it moves to the top once `road.ready`. The gold
  is paid at `TURN`, the moment he changes, so the page behind changes with him; the sheet cannot be closed before `TOLD`.
- To try it: the try page's `?rise=all` (Legendary with a Heart; `&poor`: without), `&near` on any boss (one short of a milestone),
  or "+1/3 of its milestones" and "+1 Demon Heart" in the dev panel.
- **Past Legendary: its spare looks** (2027-01-01, the user: "new milestones for units that already are legendary for
  future skin unlocks from the unused legendary upgrades"). The 51 looks in `docs/_archive/skins` that have a Legendary
  form (`data/looks.ts` `SPARE_LOOKS`, by unit, ids = the archive's folders) each take ONE milestone: one of the unit's
  own three, in turn, counted on past the Legendary number by a quarter of it a look (`LOOK_STEP`; about 15 more hours
  in the warband each, since Legendary was measured at about 60). `looksOf` in `meta/promotion.ts` derives it all from
  `save.deeds`: nothing is paid and no field was added, so **a number in `data/looks.ts` must never be raised once
  players have earned by it** (a look would be un-earned). Only for a unit that IS Legendary; the ten born Legendary
  have no spare looks and still no Milestones page. The page (`lookBlocks` in `KeepRise.tsx`) names each look, shows
  its bar and says "earned"; `filledBy` announces it after the battle like any milestone. **Nobody can wear one: there
  is no skin system, no picture of a spare look is shipped, and the numbers, the order and the words are Claude's
  (not picked by the user).**

### 9. Items are a match INPUT; the inventory is stack counts

Equipment (save v9: `soulShards`, `items`, `loadouts`) follows the leveling
playbook — one bake point, deterministic match input — plus its own invariants:

- **The inventory is STACK COUNTS**, `save.items[ItemKey]` where `ItemKey` is
  `"lineId:quality:star"`; instances are fungible, and `save.loadouts`
  REFERENCE keys. The one invariant everything preserves:
  `references(loadouts, K) ≤ items[K]` (equipped copies stay inside the
  counts). Every mutation is a pure fold in `meta/inventory.ts`
  (`combineFold`'s repair pass keeps the merged result equipped on the first
  orphaned unit, sorted-defId order); `migrateSave` re-enforces it via
  `sanitizeItems`/`sanitizeLoadouts`. Don't add per-instance state — that's a
  schema migration and a new invariant surface.
- **The numbers are split on purpose**: item POWER (ladders, effects,
  `resolveItemMods`) lives in `data/items.ts`; item ACQUISITION (drop odds,
  quality weights, merge costs, shard rewards/drip) lives in
  `meta/economy.ts`. Tune in the right file.
- **Every weapon/armor line carries a fixed SUB-STAT** (the `SUB` table in
  `data/items.ts`) at ALL qualities, kept at legendary alongside the
  signature — that's what makes rare/epic picks distinct (trinkets have
  none; they're already unique per tier). A sub must never share a field
  with its own line's signature (`mods()` returns a plain object — a shared
  field silently OVERWRITES via spread, it doesn't fold), and its ladder
  must be non-decreasing along the 12-step merge path (flat seams ok). The
  sub-stats spec block in `items.test.ts` enforces both, plus "no two
  same-slot lines read identically at rare 1★" — a new line can't ship as
  a clone.
- **Items bake at `createUnit` only** — nested rounding, LEVEL FIRST:
  `round(round(def × lvlMult) × itemMult)`. `meta/unitFacts.ts` mirrors this exact
  math so the panel equals the battlefield. No loadout = no `latentItems`/
  `itemMods` fields at all ⇒ an itemless sim is byte-identical to pre-items
  builds (`items.test.ts` digest-identity specs guard this).
- **Loadouts ride the level channel**: `MatchOptions.itemLoadouts`, frozen by
  BattleScreen at mount, resolved ONCE in the MatchController constructor,
  recorded in `ReplayData.itemLoadouts`.
- **Gear does NOT inherit; identity does.** Spawn queues carry the creator's
  `latentItems` pair `{mods, owner}` inert; `createUnit` activates it only
  when `owner === defId` — that's how the Slime Knight's rebirth keeps its
  sword through the blob hop while skeletons/wolves/turrets stay bare. The
  ONE deliberate exception is the Summoner's Sigil (`sigilPct` on the spawn
  entry → flat stat bump in `flushSpawns`, before `init`, skipped for
  self-respawns).
- **Funnel reads mirror the TeamMods list** (all `?.`-guarded on
  `unit.itemMods`): dealDamage (execute/giant-slayer/pack-tactics ×,
  damage/magic taken ×, thorns, spell feedback, kill heal/haste, elemental
  detonations off the dying unit's status SOURCES), attack cooldown
  (`atkDelayMult` + Tempo stacks), performBasicAttack (crit cadence, riders —
  ranged via `Projectile.itemRider`, a SECOND slot so innate `basicShotRider`s
  are never displaced — double strike, chain, Nth bonus, poison spread),
  per-tick upkeep (regen/runic barrier, pre-gate so they tick while stunned),
  cast sites (`cooldownMult`, `abilityStartsReady` bypasses the opening
  grace), MovementSystem (`moveSpeedMult`). Item on-hit/swing effects apply to
  DEFAULT swings only — a kit that replaces its swing (Mystic Archer) gets
  stat mults but not procs.
- **AoE radii must clear unit bodies**: units are 32px-radius circles parked
  ~64–72px apart center-to-center, so any item nova/splash radius under ~80px
  can NEVER reach an adjacent enemy (the detonation radii are 90–100 for this
  reason).
- **Shards are monotonic first-time signals, no claims ledger**: depths
  `firstClear` per floor/boss/capstone + fresh endless 5-wave milestones
  (`freshMilestonesCrossed`), all computed inside `computeBattleRewards`; the
  repeatable drip is a seeded `{kind:"shards"}` chest roll. Don't add a
  claimed-grants ledger — the high-water marks already make the fold
  exactly-once.
- **`rollChest` appends its item-era rolls AFTER the legacy gold/unit rolls**,
  so any pre-items seed still produces its old contents byte-identically
  (rewards.test.ts asserts this). New chest content kinds must keep appending.
- **The arena item mirror is enemy-side only** (`arenaMirrorMultipliers` →
  flat hp/dmg mods with `owner = defId`, so the normal bake applies): derived
  purely from the replay inputs, identity when nothing is equipped. PvE enemy
  tuning is untouched by design — the player's own gear DOES apply everywhere.
  Only stat-shaped mods mirror (hp, damage, attack speed, damage taken);
  weapon/armor sub-stats outside those four (execute, giant-slayer, magic
  resist, move, lifesteal, kill heal, CDR, summon stats, crit cadence) are
  accepted drift — the mirror approximates, like `TRINKET_MIRROR_PCT`.
- **The Lucky Coin is the ONLY meta-read item**: `computeBattleRewards` takes
  `itemLoadouts` just for it (gold boost + a chest-tier upgrade rolled on a
  SEPARATE seeded stream, `RNG(chestSeed ^ 0x5eed)`, so chest contents stay
  stable). Combat never sees it.

### 10. The shop's stock is DERIVED, never stored

Grubbins' shop (save v10: `shop: { day, rerolls, bought }`) sells a daily
shelf that is re-rolled from its inputs everywhere it's needed:

- **Never persist the stock.** `rollDailyStock(dayIndex, rerolls)`
  (`meta/shop.ts`) is pure/seeded; the UI renders it and `applyShopPurchase`
  re-derives it, so what you see is exactly what the fold grants — no second
  source of truth, no claims ledger (hazard 9's shard rule, same reasoning).
- **Dungeon-signature exclusion is by pool construction, not a filter**:
  the roll draws from `BASE_LINES_BY_SLOT`, which already omits every
  `dungeonId` line.
- **The quality ceiling is epic ON PURPOSE** (user-locked design decision):
  legendary quality stays a merge/dungeon achievement. `ShopQuality` is
  `"rare" | "epic"` — widening it is a design change, not a refactor.
- **`bought[]` indexes into the CURRENT (day, rerolls) stock** — that's why
  `applyShopReroll` refuses after the day's first purchase (a reroll would
  relabel what "sold" points at). Keep that guard.
- **The impure edge is `dayIndexLocal()`** (local calendar day → integer),
  computed by CALLERS like `generateSeed()`; the folds take `todayIdx` as an
  argument so the specs stay clock-free. Clock changes re-roll the shelf —
  accepted for a local solo game whose save is hand-editable anyway.
- **Prices live in `meta/economy.ts`** (`SHOP_PRICES` / `SHOP_REROLL_COST` /
  `SHOP_EPIC_CHANCE`), per the hazard-9 power/acquisition split, deliberately
  above what a chest holds of the same. The
  premium shelf (`SHOP_PREMIUM_PACKS`) is a DISPLAY-ONLY coming-soon stub —
  no grant path exists on purpose; real payments arrive with accounts.

Specs: `meta/__tests__/shop.test.ts`; v10 migration cases in
`state/__tests__/persistence.test.ts`.

**The shop's screen is The Counter** (2026-12-24). `ShopScreen` keeps every rule and hands
`components/shop/CounterShop.tsx` the results.
- Everything is drawn in art pixels on canvases inside real `<button>`s.
  `layout.ts` fits it to any window: a phone shows the middle 195 columns
  (`room.png`); anything bigger shows more of the same room (`wide.png`, only
  loaded then) and spreads the cards, four to a row once there is width. Short
  windows crop the room before the page scrolls, and then `.shop-stage` (Grubbins,
  the purses, the shelf's heading with REROLL) stays put over the goods, as in the
  Forge (the user's wish, 2026-12-26). The bubble comes last in it.
- `wide.png`'s middle must stay identical to `room.png`, because Grubbins'
  frames are pasted over both. `bash wide.sh all` in the tools folder renders it
  and refuses to pack if the middle changed.
- Words use the pixel typeface in `components/pixel/font.ts`, which only has the
  letters in it. **A new shop item needs a picture** (`items.py`, then
  `export.cjs` in `tools/blender-sprites/grubbins/`) and a place in `goods.ts`;
  `components/shop/__tests__/counter.test.ts` fails if the picture, a letter or
  room for the name is missing.
- The class names the shop guide points at (`.shop-card`, `.shop-grid`,
  `.shop-reroll`, `.shop-detail-buy`) must stay.
- **XP Stones** (2026-12-28) have their own section between shelf and vault: `StoneShelf.tsx`, places in
  `layout.ts` (`stoneHead`, `stones`), the drawing and its colours in `stones.ts`, shared with a unit's page
  (`keep/KeepStones.tsx`). Their classes are `shop-stones` / `shop-stone` / `keep-stone`, not `shop-card`, so the
  guide's first card stays the shelf's. The picture: `stones.py` in Blender, then `stones.cjs` packs four 40 px cells.
  Both panels of the shop are one `DetailPanel.tsx`.

### 10b. Weekly contracts + the monthly saga (save v18, 2026-07-28)

`meta/questCycles.ts` layers two longer cadences over the daily board. Same
"derive, normalize lazily, gate on committed state" discipline as §10, with
three deliberate departures worth knowing before you touch it:

- **Weekly contracts are PERSISTED, not derived.** They carry progress, and
  re-deriving on read would let a mid-week unlock (a new unit, a newly seen
  enemy) silently re-target a contract already in flight. Daily *offers* stay
  derived; only these snapshots are stored.
- **The tick happens in `applyBattleGrant`, which NORMALIZES first.** A battle
  fought after Monday rollover by a player who hasn't opened the board rolls
  the new week's contracts and credits them in the same atomic write. Drop that
  normalize and progress silently vanishes for anyone who plays before
  visiting the board. `BattleGrantCtx.cycles` is REQUIRED for the same reason —
  an optional field that a caller forgets is exactly this bug.
- **`endless_waves` is CUMULATIVE**, unlike the daily `endless_wave` kind's
  single-run high-water mark. Two kinds, two semantics, one letter apart. The saga deals its Endless
  stage to everybody, so until Endless is open a dungeon floor won counts as three waves there
  (`ROOM_IN_WAVES`); otherwise a player would be stuck on it for the month.

Claim gates are re-derived from the normalized state, never trusted from the
UI: a board left open across midnight Monday would otherwise show a live sweep
button and pay a Dragon's Hoard against a fresh, empty board. Sweep eligibility
tests `quests.every(q => claimed.includes(q.id))` rather than comparing
lengths, so a duplicate or stale id can't fake a perfect week.

**Economy consequence, deliberate:** the weekly sweep makes the Dragon's Hoard
*repeatable* — softening the "arcane/dragon stay dungeon-capstone achievements"
rule in `economy.ts`. It holds a Rare or an Epic, never a Legendary (§4o); the
Reliquary stays out of reach of the bump ladder, the weekly loop and the month's
last quest, which pays a Dragon's Hoard and 100 shards.

**Every legendary chest now pays a relic CHOICE, not a rolled item.**
`rollChest` emits `{kind:"item_choice", options}` (one line per slot, so the
three are always distinct) for the `legendary` tier only — every other tier's
RNG stream, and so every legacy seed, is untouched. `foldChestContents` banks it
as a `pendingPicks` queue rather than granting an item, because the reveal
contains a decision the fold can't make; `resolvePendingPick` grants at 1★ when
the player chooses. Two traps this creates: `nextItemPity` must count
`item_choice` as an item (otherwise the richest chest in the game BUMPS the
dry-streak counter), and the queue must stay a queue — a single slot would let
a second Reliquary erase an unclaimed, already-paid-for pick.

Specs: `meta/__tests__/questCycles.test.ts`; clock helpers in `shop.test.ts`;
v18 cases in `state/__tests__/persistence.test.ts`.

### 11. The Blacksmith: pure folds, two save fields (Starmetal v21, the smith himself v24)

The Forge (BlacksmithScreen + `meta/blacksmith.ts`) replaced the Bag as the
items home and added Salvage / Commission / Forge All. Every fold works on
`gold`, `soulShards`, `items`, `loadouts`, `starmetal` (v21) and `smith`
(v24: `xp`, `talents`, `streak`, `cracked`).

- **Forging can fail (the user's numbers, 2026-12-28).** By the quality being
  MADE: Uncommon 25%, Rare 30%, Epic 40%, Legendary 50% (`FORGE_FAIL_CHANCE`).
  A failure loses the gold, or half the shards (`feeLost`), and gives both
  copies back, except that one failure in four also CRACKS a copy: it drops one
  step (`prevItemKey`). `canCrack` (smith.ts): not the green ★, which has no
  step below it, nor Epic ★★★ ("hardened"), nor Legendary. A spare cracks before
  a worn one, and the last wearer goes on wearing theirs. The free first forge
  and commissions never fail. Outcomes: `made | master | spare | failed |
  cracked`; ask `cameOut(o)`, never `=== "made"`.
- **The smith (`meta/smith.ts`)**: 20 levels, XP from merges only, double for a
  failure; a point a level; the tree is data (`SMITH_TALENTS`) and
  `smithMods(smith)` is the one place that turns ranks into numbers. **No talent
  may ever hand out a Legendary** (the user's gear ladder): `masterKey` refuses
  one, and a spec tries every piece with everything taught. `streak` counts
  failures in a row per quality (Learns From It), `cracked` which pieces came
  down a step (Mend the Crack); `tidyCracks` runs on EVERY `setSave`, so a
  cracked piece that was sold or merged is forgotten.
- **He gives nothing away before he is done**: his XP on the plate, the racks and
  how long he hammers must be the same for every outcome (`orderedQuality`: a
  masterwork is worked as the piece that was ordered). Specs hold the last two.
- **His page and plate** are `components/forge/SmithTalents.tsx`; the tree itself
  (`keep/talents.tsx`) is shared with the War Table, so look at both after a
  change. The page keeps one height whatever is picked and must fit 332 rows
  (390×664 on a phone); a longer description makes it taller: the spec tells.
- **Starmetal** makes one Legendary forge certain (`takesStarmetal`: epic ★★★ and
  up). It drops from 1 in 300 beaten dungeon bosses, first clear or replay, on its
  own salted stream (`STARMETAL_SALT`, so no other reward moved), or costs
  1,000 Soul Shards.
- **The folds stay pure; the luck comes in from outside.** `BlacksmithScreen`
  owns an RNG seeded per visit and calls `rollForge` / `rollForgeAll`, then hands
  the outcomes to `forgeFold` / `forgeAllFold`. Never roll inside a `setSave`
  updater: React may run it twice.
- **What the player is told lives in `components/forge/odds.ts`**, for both looks
  of the Forge. Change a chance in `economy.ts` and the wording follows.
- **Salvage yields gold ONLY, never shards** (a shard yield would be a
  gold→shards pump on the premium currency), and only a FREE copy melts
  (`availableCount ≥ 1` — the smith never strips worn gear). The `SALVAGE_GOLD`
  table's rules are executable spec in `meta/__tests__/blacksmith.test.ts`:
  monotone in power order, strictly below every acquisition price, and
  `salvage(next) ≤ 2·salvage(cur) + goldFee(cur)` on every merge rung (gold-
  equality tolerated only where shards burn) so merge fees always evaporate.
- **Forge All is gold-only by design** — any rung whose fee has `shards > 0`
  (epic 3★→legendary, legendary star-ups) is skipped, so the player's premium
  currency is never auto-spent; legendary work stays a manual act. It walks
  keys in CANONICAL order (quality ↑ → star ↑ → line declaration order, never
  `Object.keys` insertion order) to fixpoint, and `planForgeAll`/`forgeAllFold`
  share one private walk so the preview always equals the commit. It tries each
  planned pair once: a failed pair is not retried, whatever needed its result is
  skipped with its fee kept, and it never spends more than the preview said.
- **Commission has no luck in it** but Fine Commission's (`rollCommission`) (chosen line the player has FOUND, flat `COMMISSION_PRICE` = 250 (the user's; 1,000 until 2026-12-30), uncommon 1★;
  until 2026-12-28 any line, rare 1★, 500; base pool only — dungeon-signature lines refused like the shop's pool), so
  there's no roll-before-fold dance. Its page tells what you have already (`stock`, 2026-12-27): the number on a
  pattern counts the plain ones, as he forges them and as two of them merge; the words add the upgraded ones.
- **Commit-first-then-theater still holds**: the fold lands, then the
  smith's act (`SmithyScene`) plays and one scheduled timeout fires the reveal cues
  at the scene's exported beats (`craftRevealMs` etc.). The SCENE owns
  frame-synced anvil/quench clangs; the SCREEN owns transactional cues.
- The Home FAB pip is `forgeableStackCount` — stacks with an OK merge right
  now (any currency), so it self-clears; it deliberately counts shard-fee
  merges that Forge All would skip.

Specs: `meta/__tests__/blacksmith.test.ts`.

**The Forge's screen is The Smithy** (2026-12-24). `BlacksmithScreen` keeps every rule and
hands `components/forge/SmithyForge.tsx` the results. It is built like The Counter (§10) from
the same shared pieces in `components/pixel/` (`page.tsx`: window fitting, buttons, purses;
`pictures.ts`: loading and the mirrored wide room).
- **`forge/smith.ts` is the one timetable.** Blows, flights, the reveal sound
  (`revealMs`) and the smith's frames all come from `beatsOf`. Change a beat there,
  never with a second timer. FIRST, GAP and TAIL must match FIRST1, GAP1 and
  TAIL1 in the tools' `smiths.py`; after changing the swing run `frames.sh`, then
  `node export.cjs`.
- **Better work takes longer** (`WORK`): Rare 3 blows (4.6 s until it is on the
  rack), Epic 5 (7 s), Legendary 8 with a long last draw (10 s). Less motion
  gives every quality the Rare length. An outcome never changes the length.
- **He only swings for an order.** Idle is breathing, blinking and looking round.
  His head has eight steps (`HEAD`) and `turn` moves it one step a frame, so any
  pose runs into any other; a spec fails if a step is jumped.
- The save still changes first, so `forge/racks.ts` decides what the racks may
  show: during a forge they look identical whether it is going to work, fail or
  break. He takes one order at a time (`busy`) for the same reason. While a piece
  is in the air its
  cell has `data-spot` but **no `data-key`**, which is how the first-forge guide
  knows to wait; its `wait` must stay longer than a craft takes (a spec checks).
- **Lights: only the flames move.** The light on the walls stays still. The first
  build also relit the bricks with every flicker and every blow, and the whole room
  flashed; `export.cjs` packs just the flames and a spec keeps the patches small.
- The page is `overflow: clip`, not `hidden`: hidden would stop the forge from
  staying put while the racks scroll. Forge All and Commission stay with him (the
  user's wish, 2026-12-26): their `STRIP` is the foot of `.smith-stage`, first in it so
  that work in hand flies over them, and before the bubble, which comes and goes.
- **A new item needs a picture here too**, dungeon relics included (`relics.py` or
  the shop's `items.py`, then `node export.cjs` in `tools/blender-sprites/forge/`,
  which also writes `forge/sheets.ts`). `forge/__tests__/smithy.test.ts` fails if
  a picture or a letter is missing.
- The guide's class names (`.smith-service`, `.smith-section`, `.smith-cell`,
  `.smith-detail-counts`, `.smith-forge-btn`, `.smith-salvage-btn`) are kept on both
  screens.

### 11b. The Black Keep: Home, Collection, Compendium, the panels, the atlas and battles

(2026-12-25) `HomeScreen`, `HubScreen` and `CompendiumScreen` keep every rule and
hand `components/keep/` (`KeepHome`, `KeepArmoury`, `KeepLibrary`) the results.
The hand-drawn screens and the "Pixel sprites" setting that switched to them were archived on
2026-12-26 (`docs/_archive/old-look/`). Only the dev panel is still plain HTML.

- **One pixel size for the shell.** `AppShell` measures itself with `fitShell` and
  gives the tab bar and all three pages the same `--u`; a page only works out its
  own columns and rows (`usePage`). All sizing is in `keep/fit.ts`. A phone shows
  the middle 195 columns; wider windows show more of the same room, up to ten
  cards a row and 3, 5 or 9 tomes a shelf. Past a picture's ends, only its empty
  parts are mirrored (`drawWide`'s `band`, `SPARE` in `art.ts`), so an ultrawide
  never shows a second gate or tomes that do not exist.
- **Cards face south and fit.** Every unit stands wholly inside its card at full
  size (`CARD`, `CARD_FOOT`, `sidestep`). `keep/__tests__/keep.test.ts` reads the
  real sprites and fails if a new one is too tall or too wide: make the card
  taller, never shrink the sprite.
- **One clock** (`keep/clock.ts`) paints everything that moves, only what is on
  screen, and stops while the pages slide. Its -1px margin matters: the next
  tab's page touches this one's edge, and touching counts as seen. Low graphics
  stops flames and mist; less motion stops everything.
- **Only flames change the scene.** The light on the walls never does.
- **Class names are for the guides.** `.armoury-stand`, `.gatehouse-hit`,
  `.shelf-book` and the like carry no styling here: `.keep-page.keep-page .px-box`
  resets them, so a new rule for such a piece needs `.keep-page.keep-page` too.
  The Compendium's DOM order matters: the dungeon row is the first child of its
  parent and the pinned four are the last of theirs.
- **A new dungeon needs** a tome in the vault pictures (`archivist.py`, then
  `node export.cjs` in `tools/blender-sprites/keep/`, which also writes
  `keep/sheets.ts`) and a mark in `keep/marks.ts`. The spec fails without them.

**The panels.** `KeepUnit` (also the Compendium's creatures), `KeepBag` and `KeepEquip` read
their facts from `meta/unitFacts.ts` (level, stats with gear, skills, the deck button), and
`bagKeys` and `equipDelta` in `meta/armoury.ts`.

- Sizes are in `keep/panelFit.ts`, the drawing of rows, tags and stats in
  `keep/panelArt.ts`. A plan function (`skillPlan`, `pickPlan`, `rowPlan`,
  `bannerPlan`) wraps the words and says how tall the piece is; the drawing only
  follows it. `panels.test.ts` runs every unit, creature, piece and window size
  through them, so a long new name fails there, not on a phone.
- A boss taller than the info panel's alcove (the Elder Treant) raises it: `nicheFor` adds
  whole courses of wall over the arch (`paintAlcove`), and everybody else's panel stays as it was.
- `Overlay` portals to `<body>` and sets its own `--u`, because the shell's does
  not reach there. In a layout effect, never return what `scrollTo` returns: new
  Chromes hand back a promise and React takes it for a clean-up and crashes.
- One taller than the arch (the Bloater) stands in front of the pedestal.
- **⚠ React sends a portal's events up through its React parents.** An open book or panel hangs on
  `<body>`, yet its presses still reached the pager behind it, and a mouse dragged the tabs along under
  an open book (user, 2026-12-27). `AppShell.onPointerDown` asks `track.contains(e.target)` first;
  any other handler on the pager has to do the same.
- **A slot's list** (user, 2026-12-27): what it holds lies on top with REMOVE, every other piece has EQUIP, and a
  tap on the rest of a row reads it. Taken off, a piece stays on top (`pickOrder`) and the list stays open, so
  putting it back is the same spot. `pickPlan` wraps the words short beside the button and long below it.
- The guides need `.detail-role`, `.detail-xp`, `.detail-stats`, `.detail-section`,
  `.detail-lockhint`, `.art-slot`, `.armoury-sheet-tabs` (its first three children
  are the tabs), `.armoury-tile`, `.armoury-urow` and `.armoury-hold-done`, and
  `.detail-close` as a direct child of `.detail-modal`.
- **The bag's fourth tab, Materials** (2027-01-01, the user: "build it"; save v31). Demon Hearts with their pieces,
  Starmetal and the XP Stones, each with what it is for and where more come from; nothing is spent there, they are
  used where they always were (the unit's page, the Forge). Rules and words: `meta/materials.ts`; pictures:
  `components/keep/lumps.ts`; the tab, tiles and sheet: `KeepBag.tsx`.
  - **No spoilers**: a material is listed only once the player has held one (`save.everHeld`; a heart counts
    from its first piece), and the tab itself is missing until then. `withEverHeld` wraps EVERY write of the save
    (the setter in `GameStateContext`, beside `withFound`) and `migrateSave` gives an older save what it holds
    now. Once held, a material stays listed at ×0, dimmed (the heart as its shadow).
  - **The three gear tabs must not move for a player without materials**: `tabsFit(w, false)` is the old layout to
    the pixel. With a fourth tab a wide bag has four equal word tabs, a phone keeps the three words at fixed
    widths (`SLOT_TABS`, wide enough for "Weapons 999") and gets a small pouch for the fourth. The three are still
    the only children of `.armoury-sheet-tabs` (the guides count them); the fourth is its sibling
    `.armoury-sheet-lumps` inside one `role="tablist"` wrapper.
  - Gold and Soul Shards stay in the purse at the top: they are not materials.
- Names are in plain letters, not doubled ones (the user's choice). The pictures
  come from `panels.py`, then `node export_panels.cjs`.

**Picking things up** (2026-12-27) is one hook, `components/armoury/useCarry.ts`: a unit from its card or its
pedestal, a piece of gear from its list or its slot.

- A mouse picks up as soon as it moves. A finger in a list that scrolls has to rest 220 ms first; one that moves
  straight away is scrolling or changing the page. A press without movement stays a tap, and nothing can be
  picked up while a guide talks (`body.guide-on`).
- ⚠ The list's `touchmove` listener has to be there before the finger lands: iOS ignores one added later, and the page
  would scroll away under what is carried.
- What a drop does is a pure rule: `dropInto` in `meta/armoury.ts` (joins, takes a place, or tells which
  Legendary it has to replace). A card let go anywhere else goes back. Gear: anywhere on the alcove puts it
  on; a worn piece let go off the alcove comes off.
- **Off a pedestal** (the user, 2026-12-27) a unit stays in the hand where it was taken, a few rows up and never lower
  than it stood (`hold` in `Ghost`, from the press point in `useCarry`'s `grip`); only one from a card hangs by its
  collar. Let go under the pedestals or beside them it leaves the warband (`placeUnder` in `fit.ts`), and a REMOVE
  tag says so while it is held there. A drag the phone breaks off never takes anybody out.
- The warband's buttons are **Equip / Remove**, a card's Info / Use. Equip opens the same panel as Info.
- **No hints about dragging at the foot of the page** (the user, 2026-12-27), neither on a tap nor while something is
  carried: the lit pedestal and the REMOVE tag say it. The lane there is for what has just happened or was refused,
  and for "Tap a pedestal" when Use needs a choice.
- **The unit squirms** (`drawHeld` in `keep/sprites.ts`): its own walk frames for the kicking legs, every row pushed
  aside by whole pixels, no new pictures. `.keep-held` pulls it out of its box, the box stays behind empty, and
  `fall` in `KeepArmoury` drops it the last bit onto the pedestal. With less motion it hangs still.

**The open book** is `KeepBook`.

- One canvas fills the window at one canvas pixel per art pixel. `bookPages.ts`
  lays a book out for the window (`layBook`), `bookShow.ts` prints every page once
  (`printBook`) and draws the opening and the page turns from those prints.
- A phone's pages are small, so a long page is split over several rather than cut
  off. `book.test.ts` lays out every book at every window size.
- **First-page scenes** are chunky on purpose (the user asked for a 16-bit look):
  one picture pixel is `BIG` = 2 art pixels, flat colours, black outlines. All 13
  are in `public/sprites/keep/scenes.png`; `scenes.ts` cuts the part that fits the
  frame, and `START` there keeps a moon or a window from being cut off at the top.
- To change one: `bash keep.sh plates <book> plate_<book>` in
  `tools/blender-sprites/keep/` (`plates.py`, `plates2.py`, surfaces in `chunk.py`),
  then `node plates.cjs`, which also writes `sceneSheet.ts`. A new dungeon's book
  needs a scene too; the spec fails without one.

**The Commander's talents are shut for now** (the user, 2027-01-01): `TALENTS_SHUT` in `meta/commander.ts`. Levels climb and
every point, spent or not, stays in the save; nothing is spent, taken back or brought to a battle (`commanderInBattle`), no point
shows on Home (`freeTalentPoints`), the War Table can be read under its padlocks, and its guide and introduction wait. To open
it again set it to false; nothing else. The rules in that file do not ask, only who uses them does.

**Quests, War Table, Profile, Settings.** A hook holds the state, the sounds and the rules; the
panel only draws.

| Rules | Panel | Its sizes |
|---|---|---|
| `quests/useQuestBoard` | `KeepQuests`, `KeepLoot` | `questPlan.ts` |
| `commander/useWarTable` | `KeepCommander` | `sheetFit.ts` |
| `profile/useProfile` | `KeepProfile`, `NameField` | `sheetFit.ts` |
| `settings/useSettings` | `KeepSettings` | `settingsPlan.ts` |

- A new rule goes in the hook. A new setting needs a line in `settingsPlan`.
- `sheets.test.ts` puts every quest, talent, title and setting through every window
  size: words that don't fit, letters we can't write and pieces that overlap all
  fail there.
- These panels cover the tab bar, so they are fitted to the whole window
  (`fitPage(k, w, h)`), not to the page between the bars.
- `NameField` is a real input under painted letters, with its own caret. Letters
  our font lacks show in the system font. Sliders are real range inputs too, over a
  painted rail; the thumb's width in CSS must stay `SLIDER.knob`.

**The Dungeon Atlas.** `KeepAtlas` (map and dungeon pages), `LandCard` (the card),
`Mini` (the miniature). Rules are shared in `atlas/atlasRules.ts`; places, roads and
fits are in `atlasPlan.ts`.

- **The miniature** is `save.deck[0]`, the leftmost unit of the warband, drawn from
  its own sprite at a smaller size (`miniature.ts`). It is the one place a sprite is
  shrunk, at the user's request. It walks `route(from, to)` along the roads, 1.8 s at
  most, and a tap skips the walk. With less motion it is simply there.
- It draws on its own small canvas, so the map under it is never painted again.
- New roads are celebrated once: `owedUnlocks` compares the save with what was seen
  (`fantasy-arena:atlas-seen:v2`).
- **A new dungeon needs** a place in `data/atlasLayout.ts` and on the map
  (`lands.py`, `world` and `world_w`), and a close-up (`floor_<id>`), then
  `node export_atlas.cjs`, which writes `atlasSheets.ts`. `atlas.test.ts` fails
  without them.
- The panels' own scenes (board, table, frame, wheels) come from `sheets.py` and the
  same exporter.

**Arenas, ways out and entrances.** If a room's picture fails to load, the fight goes on over a
plain dark floor while it is asked for again. `arenaThemes.ts` only names the places and picks one.

- **Pictures:** `public/arenas/<room>_<size>.png` plus a `.json` (flames in three more
  phases, ways opening in seven steps, what stands in front of someone in a way).
  Loaded one at a time by `assets/arenaArt.ts`, never all at once: the set is 28 MB.
  Sizes: `tall` for windows narrower than the field, `w1`/`w2`/`w3` for wider ones.
- **Rooms:** every dungeon has four. Floor 1 is room 1, the boss is in room 4, and the
  floors between go round 2-3-1 or 3-2-1 by the run's seed, so two in a row always
  differ. Arena and PvP use `solo_<room>`, which has no ways. Endless uses
  the Depths' first room, with its gates.
- **`engine/ArenaStage.ts`** fits the room to the canvas. Art pixels are whole screen
  pixels where they can be. In a short window the room shrinks with the field, so its
  ways stay where the band walks, and scenery past the picture's ends is carried on
  mirrored: no window has dark bands. `.battle.wide` gives the canvas the whole width.
- **The sheep** (whoever Polymorph takes) has its own pixel pictures under the id `sheep`, which is no
  unit: only a still, an idle, a death and a corpse, as a sheep cannot walk or strike. `drawUnitSprite` in
  `sprites.ts` and `artOf` in `Renderer.ts` swap it in; it keeps looking the way its victim looked. Drawn
  by `tools/blender-sprites/sheep/`, installed with `install.cjs … --stands`, filmed with `check/sheep.cjs`.
  A puff of smoke hides the change both ways (`SheepFx.ts`): the body swaps 0.14 s after the spell, inside
  the smoke, so the drawing asks `isSheep(uid)` and not the effects. Its colours are tones `PixelPass` keeps.
- **The side walls are always on the screen** (`pickSize`). A window only a little wider than the
  field (a big phone, once the tray got small) used to get a wide window's room, whose walls stand
  farther out than it could show: no walls, no side ways (user, 2026-12-26). `arenaDoors.test.ts` tries
  every window; `check/edges.cjs` shows one. The user's own phone is 440 wide, about 763 tall.
- **The doors at the sides stand in the room.** Their two leaves swing towards the fight, so
  each is a piece of its own (`backs`, `covers`, on the rows `leaf`), and the Renderer sorts them
  in among the bodies (`ArenaStage.doors`): whoever walks between them goes in front of the
  farther one and behind the nearer. As plain floor they looked walked over (user, 2026-12-26).
  `bake.py <room>:<size>:leaves` cuts them again without redrawing a room.
- **What rolls aside must fit its picture.** A far way's steps are cut out 72 px to each side of its middle; the
  Sealed Vault's round door and the Dire Alpha's boulder roll further and were sliced off (user, 2026-12-26).
  `WIDE` in `arenas/bake.py` widens the right side per room; `check/waycut.cjs` finds such cuts in every room,
  `check/waysteps.cjs` shows one way step by step.
- **Ways that are trees never open** (user's rule: a whole tree sliding aside looked wrong). Every
  tree there is a whole picture of its own, black line included: still, and in three shaken poses (`trees` in the
  picture's JSON). Shaking only the leaves left the line standing (user, 2026-12-27), because it lies on what is
  behind the tree. So a way in which something moves is put together anew: `clear` (the room without that way's
  trees), then all of them, far ones first. Standing still nothing is drawn, and the room is the same picture as ever.
  `engine/Thicket.ts` shakes the ones somebody touches (`ArenaStage.brush`), drops leaves, and draws
  those nearer than a walker in front of him. The Wilds' rooms 1 and 2 (all three ways) and the
  Overgrowth's 1 and 3 (the sides) are like that: `RUSTLE` in `arenas/bake.py` and `arenas/pack.cjs`;
  `node trees.cjs <room> <size>` lays the poses over the room.
- **Whatever the room shows behind a tree must also stand behind it** (`row`), or it jumps in front of it as soon as
  somebody walks between the two (`Thicket.front` draws the nearer pieces over a walker again). The brambles of the
  Overgrowth's room 1 did (user, 2026-12-27: "the other trees had the same issue"): they grow from tree to tree, so no
  one row fits them. They are cut into strips now, each on its own row; `as` names the strip that leads, all of them take
  its pose, and they only lean. `pack.cjs` puts the rows right for every room and `arenaTrees.test.ts` checks it.
- **A way inside something big needs all of it as cover.** Whoever stood in the Overgrowth's hollow trunk, already dark,
  showed as black patches ON the bark above the opening: only a narrow strip covered them. The cover of that way holds the
  trunk's whole front and the hanging roots (`bake.py`, `nm == "overgrowth"`). Look at the last frames of a way, once all are in.
- **Arrivals are simulation** (`engine/Arrivals.ts`: seeded, ordered by uid), so they are
  part of the replay. The pictures of them are not (`engine/EntranceFx.ts`). A monster
  still arriving can neither be hit nor act. Every boss and rare enters during the
  boss banner, and everybody who lives in a dungeon has a way in (`arrivals.test.ts` checks it). The Bonefields' two
  rites (Bonecaller, Lich) and the Abomination's timing are in `engine/EntranceBones.ts`, the
  Wilds' beasts in `engine/EntranceWilds.ts` (the Dire Alpha's run in `engine/EntranceStreak.ts`), the Overgrowth's plants in
  `engine/EntranceGrove.ts`, the Vault's in `engine/EntranceVault.ts`, the Forge's in
  `engine/EntranceForge.ts`, the Spire's in `engine/EntranceSpire.ts`, the Cathedral's in
  `engine/EntranceCathedral.ts`, the Den's in `engine/EntranceDen.ts`, the shared pixel helpers in
  `engine/EntrancePixels.ts`. Sounds: one row per way in in `BEATS` (`audio/sfx.ts`).
- **Nothing may appear out of thin air** (user's rule, 2026-12-26): whatever comes in, parts and props
  too, is seen coming from a gate, over the wall, out of the sky or through the floor.
- **The Forge Golem melts the far gate** (`GateMelt`): the shut gate is cut out of the room's own picture
  (`ArenaStage.farDoor`), heated, sagged and torn by code; `GAP` follows his hands in the strip, picture
  by picture. The hole stays, and `stage.ruined` keeps the gate's cover from being drawn over it.
- **The Bandit King is taller than a computer's window is above the gate**, so the view tilts up while he
  climbs out and comes back down as he steps forward (`EntranceLayers.tilt`, rows of the screen;
  `ArenaStage.drawLoft` draws the wall going up into the dark, which needs a room whose top row is
  plain wall). A phone shows enough wall and never tilts. What of him is still inside the doorway is a
  second strip, `bandit_king_s_door_in`, cut to the opening's shape (`Doorway`).
- **The Bandit King's cell is 224 px, not 160** (anchor 112,216): his slash needs the arm and the sword at full
  stretch, 105 px from his feet. He is no bigger for it; his two door strips stay 160, for the game cuts them
  to the doorway. The steel in the air behind the blade is part of the strips (`draw_trail` in his script).
- **The Silencer has two attacks**, taken in turn like the rogues': `attack` is the one-two stab, `attack_alts` the
  crossing cut. `check/install.cjs` writes that row by itself when `<id>_<dir>_attack_slash.png` is there. His cell is
  112 px (anchor 56,104) for the reach of the stab; he is no bigger for it, and his entrance strip stays 96.
  `check/duel.cjs` films any creature striking from every side.
- **What stays on the floor a while** (the Sentry's crate, the Silencer's guard) goes through `holeFor`,
  like the pits.
- **Burning vents:** a trap with a burn rider (the Forge Golem's) is drawn as a glowing crack
  (`pixelVent`), not as a Hunter's bear trap. Looks only.
- **Smoke, mist and dust in heaps** are built from `clump` in `EntrancePixels.ts` (lit from the upper left, four
  tones). For a mist, draw the clumps to one canvas and that canvas half see-through; clump by clump it
  looks like a ring of stones.
- **A killing blow lets go of the freeze** (`unitMotion` in `MotionFx.ts`): a unit killed while still frozen
  from the blow before used to show its lying pose for a moment before it fell.
- **The ring of fire** (`engine/FireRing.ts`) is one drawing in two colours: blue for the Vault's
  Imp coming in, red for the Void Imps the Warlock summons (`SummonFx.ts`, only with pixel
  sprites). A change to it shows in both.
- **The Rune Golem's landing:** `LANDS` in `EntranceVault.ts` is the one moment the drop, the
  crater, the dust, the shake and the sound all use. Its crater (`craterArt`) is a beaten-in
  floor, not the pit that things climb out of (`holeArt`).
- **The Elder Treant's roots** (`rootNet`) are drawn by code, not a strip: how far they have to
  creep depends on the window. Their five colours (`ROOT`) are the ones of its own picture.
  Painted 20 times a second onto a canvas of their own.
- **Boss-size art on every screen:** sprite pixels are whole screen pixels, so how tall a
  boss stands in field units depends on the window. The health bar is placed from the art's
  measured height (`bigSpriteHeight`), and an entrance should land a boss at y 114 or
  lower, or its head is off a 1080p screen. Film entrances at 1920×1080 too.
- **Remaking a dungeon:** the whole process is the `/dungeon` command (a skill on the main
  PC only: `.claude/` is git-ignored). Its tools are in `tools/blender-sprites/check/`
  (README there): filming entrances, playing a dungeon, installing a finished creature.
- **Only what belongs underground comes up through the floor** (undead, skeletons, roots and
  shoots): the user's rule. Everybody else leaps, charges, drops or steps out of the dark.
- **The user picks each monster's entrance** from a menu before it is drawn (`/dungeon`).
- **A beast taller than 64 px** that is not a boss (the Apex Beast) also gets its health bar
  from its measured height (`standsTall` in `Renderer.ts`, one height per view), and a taller plate in the open
  book (`TALL`, `BROAD` in `keep/bookPages.ts`). A smaller one whose halo or crown the usual bar
  would cross is named in `REACHES_UP` (`assets/imageSprites.ts`): look at 1920x1080, where the art is
  drawn larger than on a phone.
- **Faces in small boxes** (dungeon card): `drawFace` starts at the top of the sprite; whoever carries the
  head lower has a line in `FACES` (`keep/sprites.ts`). A foe not met yet shows the same face in shadow; the
  boss of a cleared dungeon always counts as met.
- **A boss on an ordinary creature's card** (the Book of Tendencies names the Bandit King) is a portrait,
  crown and face (`isBust` in `keep/bookPages.ts`). Across the fold, both halves of a boss page have equally
  tall headings (`headingBlock`).
- **A new monster's entrance:** a row in `Arrivals.ts` and a drawing in `EntranceFx.ts`. It joins
  no sooner than it would have walked there (`arrivals.test.ts` checks). Anything without one walks in through a gate; oversized bosses drop in.
  **The boss banner covers the middle of the room for its first 2.7 s** (`BOSS_BANNER_SEC`), and `check/ent.cjs` does not
  draw it: look at a boss's entrance in a real fight (`check/play_tier.cjs` with `FILM=1`). Do not solve it by letting the
  boss join later: 6.5 s instead of 4.7 s took the Wilds' boss on Hard from 20 % to 7 % wins (best gear but one, 150
  fights). The Dire Alpha keeps his 4.7 s; what matters happens above the banner or after it.
- **The finished build** can be played too: `vite preview` on a build, then `check/play_build.cjs`.
- **Signs:** `public/arenas/signs/`, placed by `ArenaStage.signSpots()`. They are fetched when the
  battle starts (`preloadPathSigns`), and a plain labelled board stands in for one that will not
  load: with the server gone the player was once asked to choose a path with none to see. No sign may ever
  look different for the fusion-quest rare (see `assignOmens`).
- **Redrawing:** `tools/blender-sprites/arenas/`: scenes in `arenas.py` and `rooms1-3.py`,
  `exits.py` for the ways, then `bake.sh` and `node pack.cjs`. Entrances are in
  `tools/blender-sprites/entrances/`. The dev server does not watch `tools/` (thousands of
  files kept it busy), so a change there needs a reload.

**The battle itself** (`components/battle/`). Wording, timing and sounds live outside the drawing:
`meta/resultWords`, `hooks/useRewardReveal`, `hooks/useCountdownSound`,
`components/compendium/itemLadder`.

- **One pixel size for all of it:** `fit.ts` `fitWar`, handed down as `WarScale` and
  `--u`. It is smaller than the menus' on purpose: the fight comes first.
- **Two reserves trays.** Upright phones get heads and shoulders over their names (`TRAY`,
  40 rows); a window lying down or 700px and wider gets a strip of faces with the names
  beside them (`slimTray`, 29 rows). Both are sized for the whole deck, not for who is
  left, so the field never moves. On a phone the height left over decides how big the
  fight is: every row added to that tray shrinks it (it was 93 rows with whole units until
  2026-12-26, and the fight a fifth smaller; the user asked for the room).
- **On a full-screen computer window there is no bar and no tray** (`fit.ts` `sidesOf`):
  the field takes the whole height and `WarSides` hangs the clock, counts, leave and sound
  on the left and the reserves with the placing time on the right, over the scenery past
  the side walls. `WarHud` moves its own buttons there too. It needs a mouse as the main
  pointer AND the room: size alone cannot tell a tablet lying down from a small laptop.
  `controls.tsx` holds the buttons both layouts share.
- **The party boxes** (`WarParty.tsx`, asked for 2026-12-27) hang under the clock there, and only there:
  one box for each of the player's own who has come in, in the order of the warband. Portrait, level, life with its
  shield, what ails it, a bar for the spell it winds up, and one bar for each ability that recharges or comes once
  a fight. `party.ts` reads that off the fight and never writes to it (a test holds the digests side by side).
  How long a recharge takes is what its clock was last set to, so items, boons and the commander need no mention.
  **A new unit** whose abilities run on another clock than `abilityCooldown` needs a row in `TIMERS`,
  and one who calls up pets a row in `PETS`: they stand small at the foot of its box (`Unit.spawnedBy` says whose they
  are, also after he has fallen), up to three with a bar beside the face, up to six with it across, then "+3". The
  wolves and turrets of Endless boons are nobody's and get a box of their own, "Companions".
  They paint themselves 20 times a second at most, and only when something changed, without a React render.
- **Changing gear at the fire** (asked for 2026-12-27): while the ceremony stands at `choice` the band's gear can be
  changed. On a computer a unit's party box opens its Info, the Collection's own panel (`KeepUnit` without `onToggle`:
  nobody leaves the warband there); a small bag on the box says so. A bag panel hung on the right first and went the
  same day. Phones and tablets have no party boxes: there a BAG button in the corner of the field opens `WarBag.tsx`,
  which is not there for who owns nothing. Both write `save.loadouts` as the Collection does. A match freezes its
  loadouts at mount, so a swap counts from the next room. They offer what `wearable` offers: a piece whose every copy
  somebody else wears has to come off them first. Neither is in Endless or the arena (no fire).
- **The Compendium's desk is one picture** (`KeepLibrary.tsx` `Desk`): the Archivist, his speech
  bubble and the four desk books' emblems, counts and names. As canvases of their own over the
  moving, sticky desk they were missing on an iPhone (2026-12-26) and nowhere else; every iPhone
  browser is WebKit, which none of our checks run. Words that must show go into the moving picture.
- **A face in a small square** (`keep/sprites.ts` `drawFace`: reserves, results, bag, Home's
  nameplate, the avatar picker, the dungeon card) is centred on the eyes by `FACES`, one row
  for each playable unit and for monsters whose head is not on top. A new or redrawn unit
  needs its row, or its hat or crest fills the square; `check/faces.cjs` with `PICK=1` lays
  the heads out under a ruler, without it shows every square.
- **Panels are laid out by `Flow`**: each block says how many rows it takes, so drawing and
  tap targets agree. Results keep their buttons at the foot while the rewards scroll.
  Keep the class names `result-actions`, `btn-gold`, `lair-enter`, `path-sign`,
  `reward-chest` and `item-pane-ladder`: the guides point at them.
- **On the field** (`engine/PixelPass`, `PixelMarks`, `assets/chestPixels`): spells,
  auras, bars, words, traps, remains and the chest are painted small and blown up to the
  size of the units' own pixels.
- The crash screen (`ErrorBoundary`) only borrows the colours: it must work when the
  pixel kit is what broke.

### 12. New-player guides (save v20) — a layer over the game, not in it

Whoever keeps a place teaches it: **Grubbins** the shop, **the Smith** the
forge, and **the Archivist** (the candle-headed scribe of the Compendium)
everything else, Home and the dungeons included. Nothing is locked or hidden
except the first launch; the guides only explain. The whole thing sits OUTSIDE
the screens:

- **Speakers.** `GuideDef.speaker` ("grubbins" | "smith"; left out = the
  Archivist), read through `speakerOf(id)`. Write in the speaker's voice:
  the Archivist is dry and patient ("I know the rest. I won't tell."),
  Grubbins speaks of himself by name and says "ya", the smith is short.
- **The card is `KeepCard`.** Its layout is pure (`cardPlan.ts`); its letters are the bitmap
  face, which has **no ★ or ✓** (they print as "?"), and `components/guide/__tests__/card.test.ts`
  holds every line up against the face and every window.
- **Portraits:** `public/sprites/keep/guides.png`, one row a speaker, 54×74
  each, rendered from the same models as their rooms by
  `tools/blender-sprites/guides/` (`busts.sh`, then `export.cjs`). They talk
  while a card is new, then idle; motion off holds one picture.
- **How far a thing is into a book depends on the window**, so a step there
  names `seek` (the Next pages button) instead of a fixed `pre` click: the
  layer turns pages until the step's `anchor` is on screen. `arrive` names what
  shows that a tap has landed when the next `anchor` only comes up after that
  step's own `pre` (equipping from the Bag: the unit's row turns "worn").

- **Rules are pure and tested** — `meta/guides.ts` holds every card's wording
  (`INTROS`, `GUIDES`, `DELVE_TEXT`), which one is next (`nextIntro`,
  `nextGuide`), the walk through a guide (`guideStep`, a small state
  machine) and the save folds. Specs: `meta/__tests__/guides.test.ts`.
- **`components/guide/GuideLayer.tsx`** is mounted once in `App.tsx` and
  portalled to `document.body`. It finds controls by CSS selector and watches
  the page on a 100ms tick, so no screen reports its state to it. A guide
  dims the screen and blocks taps except through the hole over a "try it"
  control (the player's real tap does the real thing). An introduction on
  Home never blocks.
- **`components/guide/DelveGuide.tsx`** (inside `BattleScreen`) draws the
  between-floor cards and the arrow over every reward chest. The arrow keys
  off `outroStage === "chest"` + `outroChestPoints()`, never the result
  card, so the boss's chest and a treasure room's three are covered. The
  arrow is for every player, always; it is not tied to `guides.seen`.

**Pacing invariants (do not break):**

- One introduction per return to Home from a battle (`guides.battles` vs
  `guides.introAt`), each only when its `ready(save)` holds, earliest first.
  Putting a card away never uses it up; only opening the place does.
- One guide per visit to a place (`PLACES`); a book, the unit panel and the
  dungeon are their own places. **One exception, asked for by the user:** a
  guide may name the guides it `follows`, and then runs straight on from them
  even in a place that has had its guide. It gives the first Collection
  visit its run: Your warband (tap a unit, tap Equip) → Unit details (the
  panel: tendency, XP, stats, abilities, gear slots) → Gear, when a piece is
  owned (the panel's last card is about gear slots, so the Bag comes next) →
  Back to Home (`roster`: one card, a tap on the Home tab that sends the
  player back for the next battle; its cards on Remove and drag, the three
  warbands and the All chip were taken out on 2026-12-28, asked for: leave them
  out. `noReplay` keeps it off the list in Settings). Each follows the one before; `roster` also follows `unit` for a
  player with nothing to equip, and Gear is listed first so it wins when
  both could. `GuideLayer` keeps
  the last finished guide in `lastDone` until another starts.
- **Legendaries (`legend`) is not part of that run** (the user's call): it
  plays when the player taps ANY Legendary that is still a rumor, and
  explains the system on that unit — one card on the tapped card, then its
  panel opens by itself on the rumor. Its root is the tapped card
  (`.armoury-card.locked.big[data-rarity="legendary"]:has(.lock-only)`;
  `KeepArmoury` sets `data-rarity`), which is also its own place, so it can
  play in a Collection visit that has had its guide.
- **A guide frame that moved nothing writes nothing.** `measure` runs every
  frame while a card is up; it now skips the style writes when the ringed
  box, the window and the card's height are unchanged (`placedKey`, reset on
  every render).
- **Two first-run scripts** (asked for by the user), both read in
  `BattleScreen` from pure helpers in `meta/guides.ts`:
  `firstItemOwed` — until a new player owns a piece (and has not had Gear),
  every chest's item roll is forced through the existing pity valve
  (`rollChest` `forceItem`), so the Bag guide has something to equip;
  `firstPathsOwed` — until the paths card has been shown, floor 1's exit
  arrows come from `showcaseOmens` (`data/encounters.ts`): the safe road, a
  cursed floor and a treasure ROOM, one each, never a rare quarry. Veteran
  saves have both ids seen, so neither ever applies to them.
- **First launch explains the dungeon's panel** (asked for by the user).
  Welcome ends on the Depths tap; "Reading the atlas" (`atlas2`) then plays on
  the open panel (what a dungeon is, tiers and level, who lives there, what
  the boss is worth and the rumor) and ends on the Enter Dungeon tap. That
  last step exists only before the first battle, so a replay from Settings
  never forces a descent. Side effect: `welcome` is seen from the Depths tap,
  so a reload between that tap and Enter Dungeon lands on a plain Home with
  no pointers; opening The Depths again resumes the panel guide.
- **A tap anywhere moves a Next / Got it card on** (asked for by the user),
  the card itself included; the button stays. Not in the card's first 350 ms
  (`TAP_ON_AFTER_MS`), so a double tap cannot skip a card unread. A try-it
  step still wants its ringed control: a tap elsewhere only pulses the ring.
- **No Skip, and never a trap.** A try-it step whose control is missing
  becomes a Next button; a tap that leads nowhere is forgiven once, then the
  guide moves on; if the place closes under a guide it is dropped unseen.
- **The order of the first visits** (2027-01-01): the seal and its story, then Collection, gear, the stall, the forge, the quest board, and only then the Compendium's shelves
  (`justTold` keeps the `shelf` guide out of the visit the story was told in, and for as long as the book has news), Commander, Arena, Endless. One a visit, as ever.
- **Going up a quality** (`rise`, card `i-rise`): the first time somebody of the warband has the milestones and the gold for it, from the pedestal to the second page of its panel. It ends beside the
  button: paying is the player's. Not for anybody who has sent a unit up before (`risesNow`; the hero's free step does not count), so old saves never see it. Not in the replay list.
- The boss card (`DELVE_TEXT.lair`) is where tapping is taught: TAP lights up over somebody, tap there.
- No card during a fight. Cards never cost the player anything.
- Saves from before v20 start with every guide seen and no gifts
  (`veteranGuides`). Settings → Guides replays any of them; a replay never
  re-gives a gift.

**The three gifts** (each once per save, `guides.gifts` = still owed):

| Gift | Where the rule lives |
|---|---|
| A pinned, already-complete quest (`q:welcome`) | `withWelcomeQuest`; `meta/quests.ts` keeps it out of the three-quest limit |
| The first shop piece is free | `shopPriceFor` / `applyShopPurchase` in `meta/shop.ts` |
| Two copies of a random basic Rare ★ piece and a free merge | `withForgeGift`; `mergeCostFor` in `meta/inventory.ts` waives the fee for that one key (`guides.forgeGift`) |

**Adding a guide:**

1. Add a `GuideDef` to `GUIDES` in `meta/guides.ts`: `id`, `title`,
   `place`, `root` (the selector that means "this place is open") and one to
   five `steps`. Text is plain with `<b>` only, 190 characters at most (the
   spec checks both). `GUIDES` is in START order: when several roots are on
   screen the first one plays, so put deeper guides before their parent.
2. A step's `anchor` is a selector for the control to ring; `tap: true`
   makes it a try-it step. Prefer an existing class; add a `data-guide`
   attribute only when nothing stable exists. `pre` clicks something first
   (close a sheet, turn a tab); `fallback` is ringed when the anchor is not
   there; `wait` is how long a try-it tap may take to show the next control.
3. If the Archivist should point the way from Home, add an `IntroDef` to
   `INTROS` with a `ready(save)` and set the guide's `intro` to its id.
4. Add the id to `REPLAY_ORDER` so Settings lists it in a sensible place.
5. Walk it in the browser on a new save (DevPanel → "Reset guides (and
   gifts)"). **Selectors are the fragile part**: renaming a class a guide
   points at silently turns that step into a card with no ring, so grep
   `meta/guides.ts` when renaming UI classes.

Dev note: editing `meta/guides.ts` while the dev server is running can
hot-swap the game-state module and log "useGameState must be used within
GameStateProvider" once. Reload the page; it is not a real error.

---

## Architecture reminders (the good patterns to preserve)

- **The engine is React-free and deterministic.** Everything under `src/engine`,
  `src/data`, `src/utils`, `src/entities` has zero React imports and never calls
  `Math.random()` (all randomness flows through the seeded `RNG`). This is what
  makes headless testing and future server-authority possible. Keep it that way.
- **All HP changes funnel through `dealDamage` / `heal`** in CombatSystem. Shields,
  lifesteal, damage reduction, death triggers, floating numbers — one place.
  Add new on-damage/on-death effects there, not scattered around.
- **All target changes go through TargetingSystem.** Priority favours a target
  we can hit *now*: taunt → in-range attacker → lowest-HP in range → out-of-range
  attacker → nearest. Units re-acquire when a target dies/stealths; if it only
  drifts out of range they switch only when another enemy is in range, else they
  commit to chasing it (no flip-flop between two far targets). Fear is handled
  separately (feared units flee in MovementSystem, can't acquire targets).
- **A fighter in a crowd stays on one of them** (`TargetingSystem.settled`, 2026-12-28). Melee units and ordinary monsters
  used to turn to each foe in reach that landed a hit: 119 turns a minute with two or more on them, now about 12. They leave
  theirs when it falls, gets away or hides, for a taunt or a boss's mark, or, once, when it is busy with others and somebody
  else is really after them. Shooters still turn on whoever hits them (about once a second in a crowd), and so do bosses,
  rares and the mimic (`standsFirm`). Ten bands, every boss and rare in every mode, 400 fights each: the wins stay the same
  (mean +0.1 to +0.4). With the bosses in as well only the Elder Treant moves (Hard 60 to 54, Elite 34 to 25, Normal 83 to 89).
- **How near two foes stand** (`engine/Reach.ts`, 2026-12-28). A unit's `radius` (32) dates from the big old art: right for the
  pixel units above and below each other (they are 65 px tall), far too much side by side, where blows struck the air. So
  between foes a step sideways counts for more: `bodyDist` / `strikeDist` instead of `dist` wherever two bodies touch or a
  blow is measured, and the old numbers stay (64 touches, 80 is in reach). Blows from the side now land from 51 px instead of
  72 (middle value), up and down as before. Friends keep their 64 all round, or they cover each other. `half` says how broad
  somebody is: a new four-legged monster goes into `LONG`. **Bosses and rares get the room their picture takes up** (`ROOM`; the slimmer ones
  share `SLIM`): the user found them too close, with units standing on the Bloater's belly and the Dire Alpha's head. A new broad
  boss needs a row: the way from its middle to its side in the pictures facing east and west, less about 14. Arrows fly by
  `dist` as ever. The parts of a Slime Knight on their way home do not push each other. Ten bands against every boss and rare in
  every mode, 400 fights each: within 3 wins in 100 of before; the Bloater and Forge Golem (Hard), Rune Golem (Elite), Apex
  Beast and Wildheart trimmed back in `BossStrength`. Spec: `reach.test.ts`.
- **Melee units follow, they do not stutter** (`MovementSystem.follows`, 2026-12-26).
  In reach meant "stand", a hair out of reach meant "walk", so behind anybody who backed
  away a melee unit stopped and went up to 10 times a second. Now it swings, walks right up
  to the target (`standoff`), plants its feet for the last 30 % of the swing and strikes;
  behind somebody as fast as itself it walks on until the blow is due. It never holds a blow
  back, and against a target that stands still every blow falls on the same tick as before.
  Counted over 13 hours of simulated fights: 21.9 stutters a minute per melee unit → 2.3
  (monsters too). Wins over 78 match-ups (9 dungeons, 4 warbands, arena): 74.3 % → 74.1 %.
  `Unit.stride` is the step its own feet took last tick, `swingEvery` the ticks from blow to
  blow. A blow struck on the run stays in the picture for 5 ticks (`Renderer.justStruck`), and
  the sword sound now comes with the blow (`audio/sfx.ts`). Spec: `meleeFollow.test.ts`; film
  an ordinary fight with `check/fightfilm.cjs` (`DECK= THEM= FROM= SEC=`).
- **Bosses, rares and the mimic cannot be pushed** (the nine dungeon bosses since 2026-12-25,
  the nine rares and the mimic since 2026-12-28, all asked for). Ask `standsFirm(u)` (`data/units.ts`):
  `UnitDef.immovable`, or the Archmage when he comes as a rare; the player's own gives way.
  Collisions are the only thing in the sim that shoves a unit; whoever overlaps
  one of them gives way entirely. MotionFx also skips the hit slide and hop. **Whoever
  leaps must land the blow while still `isAirborne` (`t === air[1] - 1`)**: a tick later it is
  solid and pushes its target out from under itself (the Slime's bounce hit nobody). A new
  boss or rare needs the flag (`__tests__/immovable.test.ts` checks every dungeon's). Nor
  can anything hold them (`BOSS_WARDS`, same spec), and the Necromancer does not spend
  Terrify when only a boss is in reach.
- **The renderer only reads state, never mutates it.** Presentation-only fields
  (hitFlash, animTime, deathFade) are advanced by AnimationSystem.
- **Battle motion lives in `engine/MotionFx.ts`** (hit-stop, white hit flash,
  knockback, hit hops, sparks, kill/crit screen shake, toppling deaths,
  drop-in arrivals). Turns stay an instant flip — a paper-flip turn was built
  and removed at the user's request; don't bring it back. It diffs consecutive
  snapshots on the wall clock and never writes them. Gotchas: a hit is read
  off `hitFlash` RISING at a new tick (the killing blow zeroes it, so a kill
  is read off the `state` change instead); a burn/poison tick is told apart
  by its effect's `tickCountdown` having just re-armed, and gets a soft flash
  with no knock.
  A fallen body lingers ~2.1s before fading (3.6s for a boss) and leaves the floor clear:
  the hand-drawn remains that took its place are gone (the user's wish, 2026-12-26; kept in
  `docs/_archive/corpseArt.ts`). The body fade AND the pixel death clip (`fallPhase`) are timed by MotionFx, NOT
  `deathFade`: the sim stops on the blow that ends a fight, so anything timed by
  sim ticks freezes for whoever took it, which on a boss floor is often the boss.
  After that blow
  `settleField` (hooks/OutroCinematic) finishes the last swings and numbers, and
  `BOSS_DOWN_MS` / `LAST_DOWN_MS` (hooks/ceremony) hold the chest or result card
  back. Lengthen a boss's fall (`BIG_FALL_SEC`) and `BOSS_DOWN_MS` together.
  Spec: `__tests__/motionFx.test.ts`; variants: `docs/sprite-motion-mockups.md`.
- **After a won dungeon room only the warband goes on** (the user's wish, 2026-12-26). Summons
  still standing fade at once and leave `state.units` (`dismissSummons`), before the card or
  the chest; fallen ones stay down. `warband()` (hooks/OutroCinematic) says who is who: no
  `spawnedBy`, except that the reborn Slime Knight, who has one, takes his old body's place.
  A new unit that comes back as a new body works by itself if it keeps its `defId`.
- **Spell effects live in `engine/SpellFx.ts`** (heal light + ribbons, heal-over-time
  glow, cast rune circles / release flashes, arcing shots, Fireball / Frost Blast
  impacts, ground slams, shield bubbles, stun stars). Same rules as MotionFx:
  reads snapshots on the wall clock, never writes them. The sim only TAGS what it
  already spawns: `Vfx.look` + `uid`/`fromUid`, and `FloatingText.uid`/`tick`.
  Gotchas: (1) when tagging a new vfx with a `look`, KEEP its `kind` — the sound
  (`audio/sfx`) keys off `kind`, and the Renderer stops drawing the flat shape
  for any vfx with a `look`. (2) A new heal source gets the heal look only if it
  tags its vfx `look: "heal"` (cast) or `"heal_hot"` (HoT laid on); HoT ticks
  are tagged by the heal funnel's `tick` flag from the regen loop. Lifesteal is
  deliberately untagged (the wisps were rejected). (3) The bubble follows
  `shieldHp` (and the legacy `shield` status), so ANY absorb grant shows one.
  (4) A cast "release" is a cast bar ending with the caster alive and not
  stunned/feared/polymorphed — kits that own their cast pipeline (Necromancer,
  Seraph) get it for free as long as they use `castTicks`/`castTicksMax`.
  Spec: `__tests__/spellFx.test.ts`; variants: `docs/spell-effects-mockups.md`.
- **A Killing Spree is drawn by `engine/SpreeFx.ts`** (the Outlaw's and the Silencer's): the sim only puts him beside the next one every half second.
  The smoke he leaves by begins four ticks before he goes, so he is gone in the thick of it; a smaller one is behind him where he comes out. Each hop is
  a whole blow that lands as he arrives (`blowPhase`), stab and cut in turn, and he looks at whoever he struck. No smoke when nobody else is left.
  "Immune" is written over him once a second at most.
- **Summon entrances live in `engine/SummonFx.ts`** (skeletons rise from graves,
  imps step out of a fire rift, wolves form from leaves, the boar charges in, the
  turret's crate drops and bursts (every turret is a Deep Forge sentry in its own crate since 2027-01-02, the Ancient Automaton's too:
  `DRAWN_AS`, `quickCrate` in `EntranceForge`; what it fires meanwhile leaves as the crate opens; the old one is in `docs/_archive/old-look`), slime splits are flung out, the Mirror Image
  slides off the Archmage, the Dire Alpha's pack runs in, the Wildheart's dryads
  rise from flowers). Same rules as MotionFx/SpellFx. The sim only stamps
  `Unit.spawnedBy` (the spawner's uid) in `flushSpawns`, for every kit
  `spawnUnit`; nothing in the sim reads it. Gotchas: (1) the entrance is picked
  by defId (`ENTRANCE_BY_ID`), only mid-battle, and only for real summons
  (`SUMMONED_UNIT_IDS`) or a unit with `spawnedBy` — so a WAVE's dire wolves and
  dryads still drop in. A new summon gets MotionFx's generic pop until it is
  added to `ENTRANCE_BY_ID`. (2) MotionFx skips its pop/drop for anything
  `entranceOf` claims — change the two together. (3) The kits' own summon
  flashes (Warlock rift ring, Engineer slam, Druid/Slime/Bloater/Archmage
  frost) are tagged `look: "summon"`: no shape drawn, the sound still plays.
  (4) Every body motion settles in ~0.5s because summons fight from their first
  tick; the HP bar waits until then. Pixel art skips the imp's scale and the
  squashes. Spec: `__tests__/summonFx.test.ts`; notes:
  `docs/summon-entrances-mockups.md`.

## Reusable systems now available for future units
- **Cast-time abilities** (the cast bar): give an active ability `castTimeSec` in
  `data/abilities.ts` and CombatSystem winds up a cast before the effect fires —
  the unit locks in place (vulnerable), a stun/fear interrupts it (fizzle), and
  the Renderer draws a cast bar from `castTicks`/`castTicksMax`. The effect is
  fired via `fireCastAbility` on completion (same cast function as instant casts).
  Used by all four mages (fireball, frost_blast, arcane_barrage, chain_lightning).
- **Status effect framework** (StatusEffectSystem): burn, slow, stun, shield,
  haste, poison, silence, stealth, death_immune, taunt, fear. Adding a new
  status is a one-line type addition + handling where it matters.
- **Summoning** (spawnUnit / pendingSpawns + damageSpawns queues) — proven by
  wolves, skeletons, slime clones.
- **Absorb shield / overhealth** (shieldHp / shieldHpMax) — silver health-bar
  segment, soaks before HP. Currently only the Knight uses it; any unit can.
- **Forced targeting** (tauntedByUid) and **flee behavior** (fear) — reusable
  crowd control.
- **One-time passives** (vanishUsed, secondWindUsed, splitsSpawned, transformed)
  — pattern for "happens once per match at a threshold."

## Known cosmetic-only items (not bugs)
- `sprites.ts` has a few unused color params in draw functions — intentional
  uniform signatures for readability; harmless, won't error under the project's
  real tsconfig.
- `shield_block` ability is currently UNUSED — no unit has it (the Knight moved
  to `taunt_roar`). It's kept as clean, reusable logic for a future tank, and is
  clearly marked as unused in both AbilitySystem.ts and abilities.ts. If a unit
  ever claims it, just set `ability: "shield_block"` in data. If you'd rather
  drop it, remove the type entry, the dispatch case, the cast function, and the
  ability definition together.
- Build script is `vite build` only (no `tsc` gate) so a stray React-types issue
  can't block a deploy. Run `npm run typecheck` separately for strict checking.

## Keeping the code fresh (avoid stale references)
When changing a value or renaming something, grep for it across `src/` and fix
the *comments and section headers* too, not just the logic. Past stale traps
that were cleaned up: "Beastmaster" (renamed to Druid), bear "takes half damage"
(it's 80% reduction now), and the orphaned `shield_block`. A quick sweep after
any balance/rename change keeps comments honest so future edits aren't misled.

## Balance snapshot (1v1, last audit)
Druid is intentionally dominant (~100%, "balance be damned" per design choice).
The rest cluster reasonably. The Druid, Necromancer and Berserker are
scaling/situational units that the quick-resolution audits tend to *under*-rate;
they perform better in long, messy fights than 1v1 numbers suggest. Re-audit
2v2 after any balance change — it's closer to real play than 1v1.

### Arena pacing + AI decks (full-match audit, 2026-07)
Measured historically with a 300-auto-played-match arena harness (that
`balanceAudit.test.ts` file no longer exists; the live headless sweeper is
`engine/__tests__/winrateSweep.test.ts`, PvE-focused but the same deploy-and-
tick-to-terminal pattern — extend it if you need the arena numbers again):
- **Reinforcement pacing is symmetric** via `REINFORCE_GRACE_SEC` (1.2s): both the
  player's mid-battle auto-deploy grace and the AI's redeploy cooldown. The old
  split (player 2.5s / AI 0.7s) let the AI snowball every player death 2-v-1 —
  mirror matches (identical decks) were 29% player win; symmetric 1.2s → 36%,
  0.7s → 41%. The residual gap is AI counter-picking + tactical positioning.
- **AI decks are budget-generated** (`generateEnemyDeck`): rare 1 / epic 2 /
  legendary 4 (`cost` in rarities.ts), budget band 5/6/7 weighted toward 6 (the
  starter deck's cost). Legendaries only fit at budget 7 escorted by three rares
  (~9% of decks, down from 32% unbounded); the **Druid is priced out** (cost 5 in
  `UNIT_COST_OVERRIDES`) until a progression layer passes bigger budgets.
  Starter-deck win rate vs AI went 72.7% → 88% with the boss-fight lottery gone
  (vs-legendary bucket: 43% → 82%).
- Ranger/Warrior are structurally Arena-weak (anti-swarm kits capped by the
  2-concurrent-enemy field): their deck audits 40% vs AI post-fix (was 25%).
  Accepted as PvE-swarm specialists — their kits pay off at Swarm's enemy-8 cap.

## Testing approach
The engine is tested with **Vitest** — run `npm test`. Specs live in
`src/engine/__tests__/` (`invariants.test.ts`, `arcaneMage.test.ts`, plus shared
`helpers.ts`). They run headlessly (node env, no DOM/React) and exploit the pure,
deterministic engine. The key invariants to re-verify after any combat change:
1. Determinism — same seed + inputs ⇒ identical result, run twice (the
   `digest()` fingerprint in `helpers.ts` makes this a one-line assert).
2. No crashes — every unit in `DECKABLE_UNIT_IDS` can fight (covered by a
   table-driven `it.each`).
3. Unit cap holds — peak simultaneous units ≤ 8-ish (not yet asserted; add a
   spec if you touch summoning).

When testing a new unit, copy the `arcaneMage.test.ts` pattern: build a
`battleState`, `place` the unit + a `makeDummy` target, step, and assert. Dummy
gotcha: don't use a unit whose ability grants a shield (e.g. the Knight) — the
shield silently soaks the damage you're trying to measure.

## Hub slide performance (2026-12-22)

Two rules keep the slide between Home, Collection and Compendium smooth:

- `AppShell.holdScene` stops the pages' one clock (`holdClock`, `keep/clock.ts`) on every pager
  scroll event and lets it go 140ms after the last one. No React state.
- **The pager's page is a ref, not state** (`AppShell.showPage`). It flips halfway through every
  slide; as state it re-rendered all three screens right then. The tab bar is updated by class.

## Settings added 2026-12-22 (Graphics, motion, backup)

All in `state/settings.ts` (own storage key, so a save reset or a restored
backup never touches them).

- **`graphics: "high" | "low"`** replaced the old `ambientFx` toggle (a stored
  `ambientFx` is ignored). Low = no battlefield accents (`Renderer`), a 1x
  battle canvas (`BattleScreen`), the battlefield PAINTED 30 times a second
  (`useBattleEngine`; the sim and the sounds keep their pace), and no mist or moving
  flames in the menus (`weather` in `keep/clock.ts`). The pictures keep their
  resolution (fractional scaling ruins pixel art).
- **No "Reduce motion"** (the user, 2027-01-01: "remove the reduce motion option, i want the game to
  function how i intend it"). The option, `utils/motion.ts`, the CSS rules and the device's own
  reduced-motion setting are all out: everybody gets the same game. It used to skip whole parts of
  it (the chest on the floor, for a while even the choice of the way on), which players took for
  bugs. Do not bring it back, and do not check `prefers-reduced-motion` anywhere. A stored
  `reduceMotion` is ignored. Graphics Low and Screen shake stay.
- **`screenShake`, `damageNumbers`** are read in `Renderer` only.
- **`keepAwake`** → `hooks/useWakeLock` in `BattleScreen`. The browser may
  refuse (it does in the desktop preview pane); the game carries on.
- **No "Larger text".** Tried as a root font-size bump (112.5%) and removed
  the same day: it only reaches sizes written in rem, so px sizes, SVG labels
  and the battle canvas stayed put and the result looked uneven. Doing it
  properly means sizing those too.
- **Save backup** (`state/backup.ts`, pure): `FA1:` + base64 of the save JSON.
  A pasted code goes through `migrateSave`; a newer-version code is refused, and so is one from
  before the fresh start (next).
  The panel writes it and reloads in the same click, because the running game
  would otherwise write its own save back.
- **The fresh start** (the user, 2027-01-01: "is there a way to reset progress on everyone's save?", "everything"; save v32).
  Saves are on the players' own devices, so the game does it itself: `KEY` in `state/persistence.ts` names a new slot,
  `fantasy-arena/save/v2`, and nobody's old one (`BEFORE`, v1) is read any more. Everybody begins anew once, name included;
  the settings have a key of their own and stay. The old save lies on the device untouched, so reading `BEFORE` when there is
  no v2 (and going through `migrateSave`, which still knows every version) would bring it back, and so would putting the old
  build back. A tab with the old game still in it writes there and cannot touch the new save. Whoever had an old save is told
  why on Home (`KeepFresh`, words in `freshPlan.ts`) before any guide speaks, until BEGIN is tapped (`fantasy-arena/fresh-start`).
  Backup codes below v32 (`FRESH_START`) are refused. The atlas's "already celebrated" key went to v2 with it. Do not change the slot
  again for a new version of the save: that is what `version` is for.
- **The slow-device offer** (`meta/perfWatch.ts` + `components/PerfOffer`):
  three 4s windows in a row averaging over 26ms a frame, gaps over 250ms thrown
  away, and it stops after 3 minutes. Asked once (`lowGfxOffered`), on the hub
  only. Picking a Graphics level in Settings also settles it.
- **Build line** at the bottom of Settings: `vite.config.ts` defines
  `__BUILD_INFO__` (Netlify's `COMMIT_REF`, else `git rev-parse`, and the
  build date); `utils/buildInfo.ts` formats it.

## Loading screen (2026-12-25, `src/boot`)

`index.html` runs `src/boot/boot.ts` (11 KB gzipped), not the game. **Every visit and
every refresh comes in by the gate** (`gate.ts`; the user's wish, 2026-12-26). A browser
that has the hub's pictures is through in about a second: the hub is mounted behind the
bars, and they rise as its pictures come (`drawn.ts`, 8 s at most). ⚠ Mounted is not
drawn: without that wait a refresh showed black, then signs on black, then the hub. A
picture the hub needs has to load through `pictures()` or `getStance` to be waited for.
A browser that has not got them waits at the gate while `loadArt.ts` fetches them: the menus, every playable unit and
the solo arenas, **the whole of the Depths** (every player's first dungeon; the user's wish, 2026-12-26)
and one picture of everybody (`plan.ts`). The other dungeons' rooms and the rest of their monsters follow once the
player is inside (`dungeonArt.ts`), and any dungeon opened on the
map jumps the queue (`dungeonFirst`).

- **What is in the gate** is Home itself (`keep/home.py`), drawn at half size by `hub()` in
  `tools/blender-sprites/loading/scenes.py` and laid in by `pack.cjs`, which also prints
  `HUB_FLAMES` and the height of `FIRE` for `gate.ts`. ⚠ Change Home's picture and this one
  has to be drawn again. `check/gate_look.cjs` shows the screen at any size and progress.
- **How the download happens only once:** `localStorage["fantasy-arena/art"]` (and `art-dungeons` for
  the second part, which carries on next visit if cut short) holds the art version,
  a hash of the pictures (`build/artList.ts`). A code-only deploy never brings the
  download back; one that changes pictures does, and fetches only those.
- **The pictures stay in the browser's own cache** under their usual addresses
  (`Cache-Control` for `/sprites` and `/arenas` in `netlify.toml`). The loader asks
  with `cache: "no-cache"`, which is what brings changed ones up to date. Nothing
  else in the game had to change. ⚠ The list must hold the game's addresses **letter
  for letter**: packs carry a `?v=` stamp, and without it every one of them
  was downloaded twice. `check/boot_bg.cjs` (PART=order) counts files fetched twice.
- **New art:** unit sheets (through the manifest), entrance strips and arenas are listed by
  themselves. A new FOLDER of pictures must be added to `FOLDERS` in
  `build/artList.ts`, or it loads late as it used to.
- One of the four arena shapes is fetched, chosen by `arenaShape` (battle/fit.ts)
  from the battle's own layout rules; change the bar or tray there and it follows.
- **The bar counts bytes as they come**, not whole files: some are two megabytes. A file is
  given up on after 20 s in which nothing came for ANY file (one may just be waiting its
  turn), and a server that says 403, 429 or 503 is asked again.
- It never locks anyone out: four goes at a file, then the game does without; with
  no connection at all it lets the player in and finishes on the next visit.
- **Menus draw stances, battles draw units** (`assets/imageSprites.ts`). A unit has about 50
  pictures; a menu needs one, facing us (`getStance`). `start()` asks for every playable
  unit's, so the Collection is ready before it is opened; the other pictures follow two units
  at a time, the warband's first (`fetchFirst`). ⚠ In a menu use `getStance`/`hasStance`, not
  `getPixelFrame`: it fetches all 50 before anything shows.
- **Only the warband on its pedestals breathes** in the Collection (the user's wish,
  2026-12-26); the cards under it are painted once.
- See the first visit again in dev: `/?gate`. `check/refresh_film.cjs` films a refresh picture
  by picture (SIZE, CPU, MBPS); `check/first_visit.cjs` times both on a built copy. Checks: `tools/blender-sprites/check/boot_all.cjs`
  (first, second, update, dropped), `arenasize.cjs`, `boot_film.cjs`, on `serve.cjs`
  (a finished build served with netlify.toml's headers).
- Measured 2026-12-26 on a built copy, first visit on a tall phone: 183 requests (19.6 MB) to
  the hub and 277 (44.5 MB) with every dungeon; before the packs 2,551 and 4,437. On a
  1080p computer 200 and 301. At 4 Mbps the phone is in the hub after 40 s (52 before).
  A refresh: about 1.3 s and 6 to 14 requests.
