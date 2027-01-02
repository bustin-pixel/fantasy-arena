# Progress & Roadmap

Forward-looking only — what's planned, deferred, and open. For what's already
**done** and why, read the git history (`git log --oneline`, `gh pr list`) — that's
the source of truth, so this file deliberately doesn't duplicate it.

> **🔨 BUILT, UNSHIPPED — Endless audit 2** (branch `feat/endless-audit-2`, cut
> from master at the PR #72 merge; NOT merged). Full handoff:
> [`docs/handoff-endless-audit-2.md`](docs/handoff-endless-audit-2.md); reasoning
> in `NOTES.md` §4l. Answers *"too easy from wave 1–88, then the scaling got to
> insane numbers"* — one defect, since the curve's growth RATE rose linearly
> forever: flat for a strong warband until the mid-30s, then ×7.8e13 by wave 88,
> past the point where enemy HP is even an exact integer.
>
> **It replaced a doctrine.** Every earlier version of this curve ended in an
> ever-accelerating closer, justified by "a boon arrives every wave, so any fixed
> rate eventually loses". True of an UNBOUNDED boon economy — so the economy is
> bounded instead: every boon completes at a rank cap, the rate boons have
> `capPct`, Bounty Hunter has a run-total cap, and one legendary plus one mythic
> is the whole deep allowance. The curve is then free to be a gentle
> piecewise-linear rate.
>
> **And toughness stopped being HP.** A maxed warband is ~2000× a bare one, so
> nothing under ~×1000 kills it — which on the bar alone is a boss with millions
> of HP. `endlessWaveToughness` hides most of it as damage mitigation instead
> (`shownHpMult / damageTakenMult` is exactly the curve, so it is presentation,
> not balance): a wave-70 boss reads 143k rather than 8.5m.
>
> Measured, 100 seeds: median **74**, reach-100 **10.0%**, 0% truncated.
>
> **Before touching it:** read the traps in the handoff. The expensive ones —
> excluding a boon tier from the pool leaks its weight into a flat fallback draw;
> an exhausted boon pool stalls any loop that only ever picks; mitigation caps at
> ~80× because damage is rounded to integers; swarm size saturates at
> `MAX_MELEE_SURROUND`; and **recalibrate LAST**, after every economy change.
>
> Still open: nobody has watched a wave (all numbers are headless); 34% of runs
> still end on the stall clock (genuine deadlocks — more time provably doesn't
> help, but the HUD never shows the clock, so surfacing it would make those
> endings legible); and the reward curve is still untouched, so a 100-wave run
> pays roughly 2× a 45-wave one.

> **✅ The architecture deepening batch SHIPPED** (PR #65, merge `6d5a4e9`,
> 2026-07-17, deploy hash-verified). Six refactors, no gameplay change, 663 tests.
> Two hazards it left behind that are worth knowing before you touch the area:
> **item swing effects resolve in a FIXED order that is simulation, not layout**
> (`engine/items/swingEffects.ts` header explains why a kind-keyed loop would be a
> bug), and **adding a dungeon is guarded by `data/__tests__/dungeonFacets.test.ts`**
> — a red line there is the checklist.
>
> **Deferred: the sprites art registry** — splitting `assets/sprites.ts`'s 83-case
> `switch (def.id)` into a per-defId registry. Cut deliberately: it buys locality
> only (no bug fixed, no coverage gained, no feature unblocked). Plan + the
> exceptions to preserve live in the `architecture-refactor-batch` memory if it's
> ever wanted.

> **✅ SHIPPED PR #67 (2026-07-17): level cap 30 + per-dungeon difficulty tiers.**
> `LEVEL_CAP` 10→30 (same XP curve — 21,750 to max; old capped saves load as
> Lv 10 of 30), the Normal chain's `monsterLevel` re-spread 1→20 (forks at 20,
> bosses 21), and a per-dungeon Normal/Hard/Elite ladder picked on the atlas
> sheet (`FloorInfoPanel` pills; clear a dungeon's Normal → its Hard → its
> Elite). Tiers re-band monster LEVELS only (`data/tiers.ts`: Hard 25–30,
> Elite 30–40 — deliberately past the player cap; fork Elite boss Lv **41**),
> pay ×2/×3 XP+gold, bump chests +1/+2, and each tier's first boss kill is a
> real first clear (gold + shards, `TIER_REWARDS` in economy.ts). Save **v14**
> (`DungeonProgress.clearedTiers`). Invariants in NOTES §8. Sweep the tiers
> with `SWEEP=1 SWEEP_TIER=hard|elite npm test -- winrateSweep`.
>
> **Deferred: prestige / cosmetic ascension.** Cap 30 + the tier ladder carry
> the long game; revisit prestige as its own slice once players saturate Elite.

> **✅ SHIPPED PR #67 (2026-07-17): descent march-in + Regroup.** Dungeon floors
> 2+ auto-field the warband on the *previous floor's deploy-time marks* (a walk-in
> cinematic — the twin of the walk-off), then the normal 3s countdown runs with a
> **Regroup** button that drops back to manual placement. Uniform incl. the boss
> lair; floor 1 stays manual; within-one-run only (`DungeonRun.formation`, never
> persisted — **no save bump**). Capture reads the `deployments` log (live
> positions are scattered by the outro by hand-off time); fielded at construction
> behind an `introHold` that makes the deployment tick a no-op until the walk-in
> releases it. 712 tests (+11 `formation.test.ts`; F3 = byte-identical to manually
> placing the same marks). ⚠ walk-in + floor-2 button need a **device eyeball**
> (preview pane suspends rAF). Memory: `descent-march-in-formation-built`.

> **✅ SHIPPED PR #67 (2026-07-17): boss "brace up" cinematic.** The mid-battle
> sibling of the march-in: when a boss (or the rare quest catalyst) telegraphs onto
> a cleared field, the sim FREEZES and the survivors pull back into a centered
> horizontal row at the arena mid-line to face the entrance; the fight then resumes
> **from that row** (a real, deterministic gameplay change — user-picked over a
> cosmetic snap-back). Covers **Depths boss + rare AND Endless boss + rare** via one
> shared trigger (a boss/rare `state.waveBanner` on a clear field — clear in all
> four cases). The freeze is the in-battle twin of the march-in hold: frozen ticks
> touch no sim state, the engine snaps survivors to a deterministic row on release
> (`computeBraceRow`/`applyBraceRow`), and a `BOSS_BRACE_FAILSAFE_SEC` failsafe auto-
> releases headlessly — so boss floors still resolve AND stay byte-reproducible. 718
> tests (+6 `brace.test.ts`). Lives entirely in `MatchController` + the hook
> (`OutroCinematic.braceToRow`, a `braceRef`); no UI/App changes. ⚠ the retreat
> cinematic needs a **device eyeball**. Memory: `boss-brace-cinematic-built`.

> **✅ The Commander SHIPPED (PR #68, 2026-07-18; built on `feature/commander`).**
> The meta centerpiece: YOU as a customizable commander above the deck. An
> account-wide XP pool (fed the same per-battle XP the deck earns, cap Lv 20 →
> 19 talent points), a 3-branch talent tree (Warlord / Guardian / Arcanist,
> tier gates at 0/2/5/8 in-branch, keystones), and one castable battle spell
> per branch (unlocked at 8 points in; Rally / Bulwark / Arcane Storm, one
> charge per battle via a HUD button). Talents resolve to a `CommanderMods`
> fold on `teamMods.player` — a deterministic match input like slayerBonuses,
> replay-recorded; arena stat-mirrors the flat talents onto the AI side so the
> fair fight holds. Save **v17** (`commanderXp`, `talents`, `equippedSpell` —
> all derived-never-stored rules; the sanitizer REPLAYS the tree's gate rules
> on load, so hand-edited/rolled-back saves self-heal). 814 tests (+37:
> meta/commander, engine commanderMods + commanderSpell, migration). UI: Home
> banner under the profile plate → CommanderSheet — titled **"The War Table"**
> (named 2026-07-18; matches the Forge/Athenaeum place-naming voice; the
> "talent points" currency word deliberately stays); results-screen commander
> XP bar. Memory: `commander-built`.
>
> **Meta decisions recorded (2026-07-18):** a "Hero" tier above Legendary with
> a 2-unit deck was considered and **REJECTED** — it devalues the legendaries
> (each is a themed dungeon's trophy), deletes the deploy-2-of-4 reserve game,
> and ripples through AI budgets/mirrors/sweeps. Deferred meta levers for
> later: **player-facing deck budget** (expose the AIDeck rare=1/epic=2/
> legendary=4 cost system — a future Hero-class unit could slot in as a
> cost-6 card, forcing the tiny-warband tradeoff emergently), **faction/tag
> synergies** (undead/skeleton tags exist), **legendary ascension** (pairs
> with the deferred prestige note).
>
> **Still open on the Commander:** a "War Tent" full-screen scene (Forge
> pattern, `/mockup` round) — the sheet ships plain for now, and since the
> screen is named "The War Table" the scene art should center on the table
> itself (campaign maps, markers, the three branch banners around it); spell
> cast VFX/SFX polish
> + a field-edge commander banner (presentation); a talent-numbers sweep once
> players saturate the tree; device eyeball of the HUD spell button feel.

**Current state:** deterministic 4v4 auto-battler, 24 deckable units (engine fully
kit-based — see `docs/adr/0001-unitkit-seam.md`), a swipeable 3-page app shell
(Collection / Home / Compendium) over a scrolling dungeon-crypt background,
click-to-inspect detail panel, in-battle tooltips, 2v2 + countdown start.
Arena (vs AI deck) + The Depths slice 1 (PvE floors 1–5 behind a floor picker —
seeded WaveController horde, fodder tier, Bloater boss on 5) + a live Compendium
(3-tier bestiary reveal) + **Economy slice 1** (save v3: gold + chests with unit
drops, locked Collection with gold purchases, floor-milestone unlocks; pure seeded
rewards module in `src/meta/`). Deployed to Netlify (auto-deploys on merge to
`master`).

---

## Game modes

### PvE mode — "The Depths" (design locked 2026-07-01; slice 1 BUILT)
A floor-based descent through the dungeon — the Home screen's gate is literally the
entrance. Each floor is a Swarm encounter; every **5th floor is a boss floor**.

**Slice 1 shipped** (see the PR / git log): seeded `WaveController` + `"depths"`
`MatchMode` (per-side `activeCaps`: player 4 / enemy 12), `data/depths.ts` tier +
budget tables, the fodder tier (Giant Rat, Zombie Shambler, + existing Skeleton;
boss **Bloater** with Putrid Burst). The floor picker + persisted progress
(`depths.highestClearedFloor`, save v3) shipped with Economy slice 1.

**Floor rebalance DONE (2026-07-05, on PR #46)** — floors were too easy/short.
Now: per-floor stat multipliers (+8% HP / +5% dmg per floor, linear — so floors
6+ escalate instead of plateauing; **unit levels are now that player
counter-curve — BUILT, see "Unit leveling" below**; items are the second lever),
waveBudget 25+3×floor (~28–40 bodies), 0.5s trickle,
enemy cap 12, Depths-specific 300s clock, Bloater 800hp/28dmg, boss floors keep
70% fodder. Tuned by headless winrate sweep (target hit: floors 1–3 comfy→
bloodied, floor 4 77%, boss floor ≈ coin flip depending on deck). Method +
numbers in NOTES.md hazard 4b. Gold bumped to match longer floors (15/floor
first-clear, 30 replay, 15 loss).

**Still to build:**
- **Remaining bestiary tiers** (each needs its monsters built first):
  - **6–10** undead: Skeleton Archers, Ghouls, Bonecaller → boss **Abomination**
    (these monsters + a rare **Lich** are now BUILT — in the separate **Bonefields**
    dungeon, below — so reuse them if The Depths itself extends to these floors)
  - **11–15** deep crypt: Spiders, Imps, Banshee, Plague Shaman → boss **Gargoyle**
  - **16–20** the throne: elite mixes, Spore Pods, Bat Swarms → boss **Lich**
- **Discrete announced waves** ("Wave 2/3" banner + lull between bursts) —
  deliberately deferred from the rebalance to the tier-2 content drop, where a
  mid-floor mix shift has new monsters to show off.
- Extras: **3-star floors** (clear without losing a unit → bonus gold, slice 3);
  **boss first-kills unlock their Compendium page**; **Endless mode** after the
  campaign works (personal-best waves on Home).

### Progression & economy — SLICE 1 SHIPPED; remaining slices below

> **Progression revamp — BUILT 2026-07-13, UNSHIPPED** (`feat/progression-revamp`).
> A `winrateSweep` harness (`engine/__tests__`, SKIPPED by default; `SWEEP=1 npm
> test -- winrateSweep`) exposed that the whole post-Depths chain was tuned for a
> near-max warband — themed dungeons swept 0–6% and **every boss floor 0%** at
> intended power (the old sweep was Depths-only). Retuned to a smooth, winnable
> ramp: enemy cap 12→7, wave budget 25+3f→20+2f, floor scaling 0.08/0.05→0.06/0.04,
> boss-floor fodder share 0.7→0.45, Bonefields roster thinned. **10 copy-paste
> boss/rare kits replaced with bespoke themed ones** (Putrid Spew, Runic Plating
> phase fight, Magma Vents, Fan of Knives, Sentry Protocol, Duality, …) + Seraph
> now revives fallen monsters. **All-rare starter** (knight/archer/warrior/mage) +
> **every dungeon gifts a unit on first clear** (`MILESTONE_UNLOCKS` is per-dungeon,
> save v12 retro-grants). **Replay gold scales with depth** + **boss-replay chests**
> (farm-for-gear loop). Fork elites reach Lv 11 (`MONSTER_LEVEL_CAP`). Full detail:
> NOTES §4d–4f. Still-open fine-tuning (a few boss floors a notch hard) noted there.

The loop is live: battle → **gold + chest** → unlock units → stronger warband →
deeper floors. All meta-layer — the sim never learns about rewards; chest contents
roll from a **drop-time seed stored on the result** (deterministic,
server-verifiable). Every tunable number lives in `src/meta/economy.ts`; the pure
reward matrix + chest roller are `src/meta/rewards.ts` (headless specs alongside).
Shipped in slice 1: save v3 (`gold`, `unlockedUnits`, `depths` progress, v2 saves
grandfathered with everything unlocked), the floor picker, chests (wooden/silver
drop today; gold data exists but drops start with deeper bosses), locked
Collection + gold purchases, milestone unlocks (floors 2–5 → Warrior/Mage/Cleric/
Berserker), duplicate drops → gold. The chest tap is now a full ceremony (PR #46):
procedural canvas sprite + rattle/lid-swing/sparkle animation + creak/jingle SFX
per tier, and the ladder tops out at five tiers — wooden → silver → gold →
**arcane → dragon** (now dropped by the chain capstones: Deep Forge / Eclipse
Spire boss first-clears, plus arcane from deep endless milestones).

#### Unit leveling — BUILT (2026-07-08, feat/unit-leveling)

Per-unit XP/levels, the player counter-curve to floor scaling. Cap 10;
+5% HP / +3% dmg per level (max +45%/+27% vs floor-5 enemies' +32%/+20%),
hp/dmg only — the exact mirror of what enemy floors bake. Whole deck earns
full XP from every mode (dungeon wins 20+10×floor, replays pay full, losses
40%, endless 10+8×wave, arena 25/10); rising cost curve 25·(L−1)·L (cap at
2250 total ≈ clearing all content + some endless). No catch-up mechanic.
Arena AI mirrors the player's average deck level. Save v8 (`unitXp`, level
always derived). All numbers in `src/meta/leveling.ts`; pacing targets are an
executable spec. Summons inherit their creator's level (NOTES hazard 8).
Surfaced: results-screen XP bars + LEVEL UP flash/stinger + stat deltas, hub
card badges, detail-panel level chip/XP bar/leveled stats, in-battle badge by
the HP bar. Design decisions in the plan file
(`plan-how-units-level-keen-dijkstra.md`) + the `unit-leveling-built` memory.

#### Dungeon monster levels + ordered chain — BUILT (2026-07-08, feat/unit-leveling)

The dungeons now form a hard gated chain (each requires the previous one's
floor 5): Depths → Bonefields → Wilds → Overgrowth → Sealed Vault → Deep Forge
→ Eclipse Spire. Monsters carry REAL visible levels through the same createUnit
bake as players (ladder 1/3/5/6/7/8/9 ≈ your arrival level walking the chain,
one level hot from the Sealed Vault on; bosses + rare catalysts +1, so the
Eclipse Warden caps at Lv 10). Floor multipliers still layer on top; Endless
stays Lv 1 (its own curve). The gate never re-locks a dungeon with its own
progress (legacy out-of-order saves). Chest capstones: Deep Forge boss
first-clear → **arcane**, Eclipse Spire → **dragon** (first wiring of the top
two tiers). Dungeon map shows "Lv N foes" chips + your warband level with an
under-leveled warning; floor picker shows the boss level + the real chest tier.
Numbers in `data/dungeons.ts` (`monsterLevel`, `ELITE_LEVEL_BONUS`, `gate`) and
`meta/rewards.ts` (`bossChestTierFor`); ladder/gate specs in
`meta/__tests__/dungeons.test.ts`. No XP retune — the leveling pacing spec
still holds.

#### Creature tags + Slime Knight anti-horde rework — BUILT (2026-07-08, feat/unit-leveling)

`UnitDef.tags` creature types ("undead"/"skeleton"; skeletons carry both) —
pure data like `wardedAgainst`, tagged across the whole undead roster. The
Slime Knight gained the counter package for the Bonefields' skeleton hordes:
**Caustic Aura** (once a second, 30% of its damage in acid to every enemy
within 90px — but a SKELETON loses 90% of its remaining hp per pulse; scales
with level, silent while stunned/feared/polymorphed) and **Absorb Bones**
(any ENEMY skeleton dying inside the aura is slurped for 20 HP, whoever
landed the kill; shown as ONE merged "Caustic Aura" panel trait). Built on a
new reusable kit seam:
`onUnitDeath` death-observer hook (fired on every other living unit from the
HP-funnel death branch, after the victim's own `onDeath`). Unlock price stays
2500g — he's a strong optional answer to the Bonefields, not a required key.
Specs in `slimeKnight.test.ts`; panel traits added.

**Remaining economy/PvE slices, in order** (slices 2 & 3 have a build-ready
handshake with file anchors + commit sequencing in
[`docs/handoff-depths-slices-2-3.md`](docs/handoff-depths-slices-2-3.md)):
1. ~~Core loop~~ — SHIPPED (this slice).
2. **Depths content:** bestiary tiers 6–10 (undead → Abomination), 11–15 (deep
   crypt → Gargoyle), 16–20 (the throne → Lich) per the approved monster list
   below; difficulty pass as the curve extends; gold-tier chests on deep bosses.
   Content work — interleaves with slices 3+.
3. **~~Bestiary rewards~~ — ✅ BUILT (save v16, on `feature/slayer-xp`):**
   one-time discovery gold (first encounter + first defeat, bosses at a
   premium band + a Soul Shard), slayer-milestone gold at each of the five
   kill thresholds (+1 shard at the cap), and per-dungeon book-completion
   gold+shards. Plus the cosmetic layer: **titles** (a slayer epithet per
   dungeon boss — "Bloaterbane", "Kingslayer" — plus **Loremaster** for a
   complete monster bestiary), worn on the profile plate and picked in the
   ProfileSheet, and a **gilded card** in the Compendium at slayer 5.
   Every stream keys off a monotonic false→true crossing, so it's
   unfarmable without a claims ledger. Architecturally this ALSO folded
   Compendium recording into `applyBattleGrant` — `recordBestiary` is gone,
   so a reveal and the gold it pays are one atomic write. Numbers in
   `meta/economy.ts` (`BESTIARY_REWARDS`, `SLAYER_MILESTONE_GOLD`); math in
   the new pure `meta/bestiaryRewards.ts`. Save **v16** adds `title` and a
   one-time retro-grant so an existing save's whole back catalog pays out.
   **Still open from this slice: 3-star floors.** NOTE: the Soul Shard
   currency itself SHIPPED with Items v1 (save v9, not the sketched v4) —
   earned from floor/boss/capstone first clears + fresh endless milestones +
   an arcane/dragon chest drip; spent on legendary-tier merges.
4. ~~**Items v1**~~ — **✅ BUILT (feat/items-v1, save v9 — bigger than the
   sketch):** 25 item lines (6 weapons / 5 armors / 8 trinkets base + 6
   dungeon-signature relics on themed boss chests), rare→epic→legendary ×
   1–3★ with **pairwise-doubling merges** (2 identical → +1★; two 3★ → next
   quality; gold fees for rare/epic work, **Soul Shards for everything
   legendary**), UnitDetail equip slots, per-unit `itemMods` engine channel
   (a deterministic match input like levels), arena enemy item mirror, Lucky
   Coin meta trinket. Invariants = NOTES §9. The Bag sheet + combine ceremony
   were later ABSORBED by the Blacksmith (2026-07-14); Combine All shipped
   there as **Forge All**. Still open: **item-assuming dungeon tier**
   (post-gear difficulty band — new content, its own slice).
5. **General Store — Grubbins' Pawn-Den (v1 BUILT, 2026-07-09, on
   feat/player-shop).** The shop identity question was settled by grilling:
   ONE general store, and the old "Soul Shop sells distinction, never battle
   power" philosophy is formally REVISED — earned gold buying power matches
   the game's existing pattern (unit unlocks, merges); the money guardrail
   moved to the IAP layer instead (premium shelf is a coming-soon STUB, no
   payments/no fake grants until an accounts/backend project exists). v1 =
   full-screen animated Grubbins scene (gritty pawn-den, mockup-picked) +
   daily 4-slot shelf (rare/epic only, 1★, from `BASE_LINES_BY_SLOT`; never
   dungeon signatures, never legendary quality) + one 200g pre-purchase
   reroll + shop theme track + coinSpend SFX; save v10 `shop` bookkeeping;
   invariants in NOTES hazard 10. **Redrawn in pixel art as "The Counter"
   (built 2026-12-24, merged in PR #82)**, same rules. Cut by the user: boosts/potions of any
   kind. **Still open for later slices:** the distinction goods this slice
   absorbed — unit skins (palette swaps — mostly cheap via `color`/`accent`,
   but the sprite glow-up added hardcoded literals — knight `KnightLivery`
   heraldry, per-mage element tints, bone/flame/steel material colours — that
   a skin for those units must also recolour) and titles/flair ("Lichslayer",
   pairs with boss first-kills) as a cosmetics TAB of this same screen, plus
   real payments. (The themed legendary dungeons that used to live in this
   slice shipped separately via PR #50 — Bonefields → Necromancer, Wilds →
   Hunter, Sealed Vault → Aegis Knight, Overgrowth → Druid, Eclipse Spire →
   Mystic Archer, Deep Forge → Engineer; every existing legendary is
   quest-exclusive, spec in the `themed-legendary-dungeons` memory. The two
   NEW legendaries got theirs 2026-07-13 — the gate chain now FORKS after the
   Eclipse Spire into The Fallen Cathedral → Seraph (Priest anchor) and The
   Rogue's Den → Outlaw (any stealth-unit anchor, the first any-of quest);
   both Lv 10 with cap-clamped elites, built + verified, UNSHIPPED on the
   compendium/bosses/HUD batch branch — see `two-endgame-dungeons-built`.)
6. **Later:** Endless mode, per-monster kill crests, trophies/ranks → Arena
   enemy-deck budget scaling via the existing `budget` param, PvP rewards
   (server-side — PvP pays nothing today by design).

#### PvE monster bestiary — APPROVED (fodder tier BUILT; build the rest)
User greenlit the full list (2026-07-01). Non-deckable — add ids to
`NON_DECK_UNITS`. Reuse shipped systems so each stays deterministic; several can
recolor existing sprites (skeleton/wolf/slime — the fodder tier did exactly this).
Fodder stat band ≈ Skeleton `45hp/8dmg` … Boar `140hp`. ~~Struck~~ = shipped:
- **Fodder:** ~~Zombie Shambler~~, ~~Giant Rat~~, ~~Skeleton~~ (all in).
- **Runners:** Ghoul (haste on ally death), Bat Swarm.
- **Ranged:** Skeleton Archer (plain arrows), Spider (poison glob), Imp (burn bolts).
- **Exploders/splitters:** ~~Bloater~~ (in — tier-1 boss), Ooze (splits, exists),
  Spore Pod (spawns sporelings on death).
- **Support (priority kills):** Bonecaller (raises skeletons — Necro's Raise Dead;
  the summon-flush cap already scales with the Depths caps, so it won't be starved),
  Banshee (fear-wail + stealth), Plague Shaman (heal + haste the horde).
- **Elites/bosses:** Abomination (huge HP, slam, one revive — Ogre slam + Second Wind),
  Gargoyle (heavy damage reduction), Lich (curse DoT + raise dead).
Good home for the dormant statuses PvE should wake: `fear`, `haste`, `stealth`
(`poison` woke up with the Bloater/fodder slice).

### PvP mode (scaffolded)
Real-time 1v1. `BattleMode "pvp"` already exists (hides fast-forward, locks the sim to
1×). Remaining work is the server-authoritative model in README "Path to multiplayer":
run `MatchController` + `CombatSystem` on Node, send deploy inputs to the server,
broadcast snapshots, keep `Renderer` client-side. The engine is already React/DOM-free
for exactly this.

---

## Systems

### Compendium — slice 2 BUILT (with the Depths batch; shell shipped in #35)
The bestiary page is real now: save v2 (`bestiary` map, versioned merge in
`persistence.ts`), meta-layer recording on battle end (`enemyLedger` in
`useBattleEngine` → `recordBestiary` on `GameStateContext`; the sim never learns),
and the 3-tier reveal (Undiscovered `???` silhouette → Encountered/Sighted named
silhouette → Defeated full lore via read-only `UnitDetail`). Two sections:
Monsters of the Depths (roster derives from `data/depths.ts` tiers, so it grows
automatically) and Heroes of the Arena (all deckables).
- ~~Per-monster kill counters~~ — shipped as Slayer XP (save v15); the cards
  now carry a slayer track, and crossing a level pays gold (save v16, above).
- Still open: Compendium `lastPage` persistence if it ever gets sub-pages.
- Still open: a **dedicated desktop battle/layout** — the shell is phone-first (gate
  tuned so torches flank on narrow screens; the battle canvas is capped at 480px, safe
  to scale up on desktop since the 480×720 sim is display-independent).

### Engine architecture — UnitKit seam ✅ SHIPPED (PR #41 merged 2026-07-03)
All per-unit behavior lives in one stateless kit per `defId` under
`src/engine/kits/` (registry `kits/UnitKit.ts`); zero `defId` branches remain in
the engine. Adding a unit is one kit file + data. Full design + hook contracts in
**`docs/adr/0001-unitkit-seam.md`**; history in the PR. Nothing left to build here —
future balance passes just use the seam (e.g. the shipped `isIncapacitated` upkeep
suppression).

### Items / equipment for units ✅ BUILT (feat/items-v1, save v9)
Shipped exactly on the old design's anchors — modifiers bake at `createUnit`
(nested rounding, level first), drops are a `{kind:"item"}` chest-content
entry from the seeded `rollChest`, loadout UI lives in the UnitDetail panel +
a new Bag sheet. What grew beyond the sketch: item LINES that persist across
rare→epic→legendary (palette-swapped, signature effect unlocks at legendary),
1–3★ pairwise merging with a combine ceremony, Soul Shards as the premium
currency for legendary-tier merges, six dungeon-signature relics, an arena
enemy item mirror, and per-unit proc effects (execute/lifesteal/thorns/
detonations/tempo/pack tactics/…). All invariants in NOTES §9; specs in
`engine/__tests__/items.test.ts` + `meta/__tests__/inventory.test.ts`.
- Still open: **item-assuming dungeon tier** (harder content band tuned for
  geared warbands). Combine All shipped as the Blacksmith's **Forge All**.

### The Blacksmith — "The Forge" (v1 BUILT 2026-07-14, unshipped)
Replaced the Bag FAB/sheet as the items home: a full-screen NPC smithy on the
ShopScreen pattern (PixiJS set piece + speech-bubble barks + services below).
BagSheet + CombineCeremony deleted; equipping stays in UnitDetail. Services:
**Forge** (the merge ladder with anvil theater — the real item icons ride the
anvil via `drawItemIcon`→Pixi textures), **Salvage** (melt a FREE copy for
gold; the yield table is executable spec — below every acquisition price, no
merge→salvage pump), **Forge All** (gold-only chain-merge to fixpoint in
canonical order; never auto-spends shards — legendary work stays manual),
**Commission** (500g → any chosen base line at rare 1★, no RNG, signatures
excluded; since 2026-12-28 1,000g → a base line already found, at uncommon 1★). Deliberately STATELESS — no new save fields, no version bump; all
folds in `meta/blacksmith.ts` over existing fields (NOTES §11). Audio:
`blacksmithTheme` ("hearth and hammer", A-rooted, anvil backbeats) + the
smith gibberish voice family (95 Hz gravel) + quench/bellows SFX. Home FAB
pip = `forgeableStackCount` (merge-ready stacks, self-clearing).
- **Redrawn in pixel art as "The Smithy" (built 2026-12-24, merged in PR #82)**: a
  dwarf smith who hammers, talks and hands the finished piece back. Same rules
  (NOTES §11).
- **Forging can fail, and Starmetal (built 2026-12-25, merged in PR #82)**: 5% / 15% /
  30% for Rare / Epic / Legendary work, one failure in four breaks a copy
  (never Epic ★★★ or Legendary). Starmetal, 1% from bosses or 1,000 shards,
  makes a Legendary forge certain. Forging takes 4.6 / 7 / 10 seconds by
  quality, and the smith only hammers when given an order. Save v21.
- Odds, breaking and Starmetal's rarity changed on 2026-12-28 with the gear ladder (below).
- Still open: "Salvage all free ×N" QoL.

### Anticipated meta systems (still out of scope)
Trophies / ranks, accounts / auth, replay-playback UI. (Gold, chests, and unit
unlocks shipped with Economy slice 1; the General Store shipped as slice 5 —
cosmetics tab + real payments remain.) The architecture
leaves room for each; persistence swaps behind `state/persistence.ts`.

---

## Content

### New unit ideas (brainstormed, not built)
Lean on the dormant `haste` / `poison` / `silence` status effects and add counterplay the
roster lacks. Follow the rarity rule (rare = 1 mechanic, epic = 2, legendary = capstone)
and the "adding a unit" checklist in `NOTES.md`.
- **Spearman** (rare) — Skewer: a thrust that pierces to the enemy behind.
- **Arbalest** (rare) — armor-piercing bolts; counters high-reduction units (Druid bear).
- **Witch Hunter** (rare) — Disrupt: every 3rd basic attack briefly Silences the
  target. Accessible anti-caster that wakes the dormant `silence` status; keep the
  silence short / single-target so it stays under the planned epic Spellbreaker.
- **Stalker** (rare) — First Strike: deploys Stealthed; its opening attack deals
  bonus damage, then it's revealed. A rare backline threat that wakes the `stealth`
  status — lighter than the epic Assassin's Vanish.
- **Marksman** (rare) — Execute: bonus damage to enemies below ~35% HP. A focus-fire
  ranged finisher; reuses the target-HP read already in the damage calc.
- **Plague Doctor** (epic) — stacking, spreading poison; shreds swarms.
- **Warlord** (epic) — War Horn grants allies haste; the first offensive support.
- **Spellbreaker** (epic) — silences casters; anti-mage.
- **Phoenix** (legendary) — immolation aura + a once-per-match rebirth.

### PIXEL sprites rebuilt in Blender — playable roster + The Depths ✅ SHIPPED (PR #80 and #81 merged 2026-12-24)
Live, and on by default. Grimdark direction. Every
sprite is rendered headless from a Blender script, in **eight real facings**
(nothing mirrored, weapons stay in the same hand).

- **Done, 42 bodies:** all 29 deckable units; their summons and forms (Skeleton,
  void imp, wolf, bear form, slime blob, turret, boar; Mirror Image borrows the
  Archmage); and The Depths (Giant Rat, Zombie Shambler, Bloater, Bloatling,
  Slime, Slimeling).
- **Walking attacks** for every ranged playable unit that walks. Flyers get none.
- **One height:** the archers and rogues stand 49 px, level with the knights and
  mages; the Berserker went up to 45. Change a unit's size by re-rendering at
  another scale, never by restyling its build (stocky archers were tried and
  rejected).
- **Bosses** are painted at battlefield size in a 160 px cell, with
  `authoredScale: 2` in the manifest so the game does not enlarge them again.
- Builders: `tools/blender-sprites/<unit>/`. Game files:
  `public/sprites/pixel/blender/` + `public/sprites/pixel/manifest.json`. This
  replaces the ComfyUI route in `docs/pixel-sprite-style.md` and the other
  `docs/pixel-*` files, which describe the older sprites.

**Next: monsters and bosses, one dungeon at a time, each shown for review first.**
- **The Bonefields (built 2026-12-25, merged in PR #82):** Skeleton Archer, Ghoul,
  Bonecaller, the Abomination and the Lich are in the local game for the user to check.
  Their scripts are only on the main PC.
- **The Wilds (built 2026-12-25, merged in PR #82):** Dire Wolf (the Druid's wolf recoloured,
  as the user asked), Grizzly, Razorback, the Dire Alpha and the rare Apex Beast, in the
  local game for the user to check.
- **The Overgrowth (built 2026-12-26, merged in PR #82):** Thornbeast, Spore Pod, Dryad, the
  rare Wildheart and the Elder Treant, in the local game for the user to check.
- **The Sealed Vault (built 2026-12-26, merged in PR #82):** Arcane Wisp, a blue Imp, the Vault
  Cultist and the Rune Golem, in the local game for the user to check. The rare Archmage kept
  the look he already had and got his own way in. The Warlock's imps now come out of the same
  new ring of fire, in red.
- **The Deep Forge (built 2026-12-26, merged in PR #82):** Clockwork Spider, Forge Sentry, Animated
  Armor, the rare Ancient Automaton and the Forge Golem, in the local game for the user to check.
- **The Eclipse Spire (built 2026-12-26, merged in PR #82):** Light Wisp, Shadow Wraith, Eclipse
  Acolyte, the rare Eclipse Herald and the Eclipse Warden, in the local game for the user to check.
- **The Fallen Cathedral (built 2026-12-26, merged in PR #82):** Heretic Zealot, Grave Chorister,
  Gargoyle, the rare Penitent and Seraphiel the Forsworn, in the local game for the user to check.
- **The Rogue's Den (built 2026-12-26, merged in PR #82):** Cutpurse, Knife Thrower, Den Bruiser, the
  rare Silencer and the Bandit King, in the local game for the user to check. **With this every
  monster and boss of all nine dungeons is redrawn.**
- **Weapons held properly (built 2026-12-26, merged in PR #82):** the Rogue, Outlaw, Assassin and
  Trickster grip their daggers (stab and slash), the Bandit King and the Silencer their blades; the
  Heretic Zealot cuts with the outside of his curved blade; the Eclipse Warden holds his bow edge-on.
- **The `/dungeon` command** runs this whole process for the next one, and first asks how
  each creature should enter, from a menu. It lives in `.claude/skills/dungeon/` on the
  main PC only.
- **The old art is archived and out of the game (built 2026-12-26, merged in PR #82):** the
  hand-drawn units, arenas, chests and screens, the "Pixel sprites" setting that switched to
  them, 968 old sprite sheets, the old styles and two libraries only the old scenes used. A full
  copy is in `docs/_archive/old-look/`. Every screen and fight was compared with the version
  before it, picture by picture.
- **Units always show (built 2026-12-26, merged in PR #82):** one lost or late picture used to
  hide a whole unit for four seconds or more. Now a unit is drawn from whatever has arrived, one
  picture of every monster comes with the loading screen, a lost picture is tried again within a
  second, and a battle waits (8 seconds at most) until its room and fighters can be seen.
  The loading screen also brings all of the Depths; the other dungeons still load while you play.
- **One file per unit (built 2026-12-26, merged in PR #83):** after PR #82 went live, a first visit
  asked for about 4,400 files and Netlify stopped answering that connection for minutes, so a
  refresh failed. The build now puts each unit's pictures into one file (about 280 requests in
  all); the pictures themselves stay separate in the project and look the same, frame by frame.
  To check on the live site: a first visit, then a refresh a few seconds later.
- **Boss moves, the first six bosses (built 2026-12-26 and 27, PR #84):** each boss gets one big move
  in every mode, a second on Hard and a third on Elite, all shown before they hit. The Bloater has
  his three: Belly Flop, Feast, Bursting. The Abomination has his: Hook and Drag, Fresh Parts (sews an
  arm on), Comes Apart. The Dire Alpha has his: In His Jaws, Into the Dark, Too Fast to See. The Elder Treant has his:
  Root Cage, Saplings, The Forest Closes In. The Rune Golem has his: Rune Slam, Shifting Ward, Reforge, and his
  plates now crack for a second before they burst. The Forge Golem has his: Furnace Breath, Molten Floor, Meltdown
  (NOTES §4m).
  The user approved a list for all nine bosses and says when the next one starts, after choosing its
  moves from a few options. With the Bandit King (below) all nine have theirs.
- **Pictures stored at under half the size (built 2026-12-26, PR #84):** same pixels, checked one by
  one in two ways. The finished game is 51 MB instead of 86, and a first visit on a phone fetches 10 MB instead
  of 24. New art gets it by itself; a test fails if it does not.
- **Melee units no longer stutter (built 2026-12-26, PR #84):** behind a target that backs
  away they walked a step, stopped, walked a step. They now swing, walk up, plant their feet and
  swing again; about a tenth of the stutters are left. Both sides, monsters and bosses too.

- **Boss moves, the seventh boss (built 2026-12-27, in PR #85, merged 2026-12-27):** the Eclipse Warden has his: Three Arrows, Eclipse (the
  floor in a gold and a violet half that burn in turn), Two Wardens (he splits; when one falls the other takes in his light
  and is half gold, half violet). NOTES §4m. Same day: the fallen angel's page in the Compendium was four pixels
  too tall on the very smallest screens; fixed.

- **Boss moves, the eighth boss (built 2026-12-27, in PR #85, merged 2026-12-27):** Seraphiel has his: Judgement (a beam follows one unit, then
  a pillar of golden fire strikes where it stopped), a prayer that can be broken, Choir (two dead singers nothing gets past while they sing), Last
  Flight (he pours fire down in lanes from the air and crashes in the middle). NOTES §4m.

- **Boss moves, the ninth and last boss (built 2026-12-27, in PR #85, merged 2026-12-27):** the Bandit King has his: Call the Guards (two
  bruisers run in and he drinks himself well behind them, until they fall or the bottle is knocked out of his hand), Price on a Head
  (a wanted poster over one unit, two cutpurses off the roof), Hostage (he holds whoever is closest in front of him as a shield). His
  Fan of Knives now lights up five lines first. NOTES §4m.

- **The nine rares (built 2026-12-27, in PR #85, merged 2026-12-27):** redrawn half again as big (the Slime a little more, the Apex Beast
  as big as a boss) and with 33 big moves the user picked, three to five each, in every mode and on top of what each did before. A fight
  with one lasts about 25 to 35 seconds instead of 12 to 20. NOTES §4n. Two old faults put right for them: the Silencer's Killing
  Spree never filled up in a dungeon, and the Eclipse Herald's blows ignored his level. Same day: the Bandit King's gold
  chains run up under his fur.

**Still open:**
- Nobody has signed off the resized units or The Depths' monsters in a real
  battle. The big bosses' health bar crossed their eyes and they were half size on a
  1080p screen; both fixed 2026-12-25 (PR #82). Same day: a
  boss killed last froze on his feet until the chest came; he now falls first. Bosses
  can no longer be pushed by a crowd or rocked back by hits,
  and fear no longer works on them.
- Known and left alone: the hood opening wobbles slightly between frames on the
  Warlock and the five mages, and the Druid's left boot toe is drawn vine-green.
- Balance: ranged units advance while firing, for the player and for 15 of the
  monsters (two bosses among them). The winrate sweep of that is still owed; it
  is the user's call, so do not run one unprompted.

### Boss moves: all nine bosses have theirs (list approved 2026-12-26, finished 2026-12-27)
Every mode has one, Hard a second, Elite a third. Endless bosses get only the first.
Thought up for the Bandit King and not picked: powder kegs with lit fuses, stealing a unit's ability,
snares, archers on the beams, three kings of whom one is real, oil and fire, lights out.

### Mimic, treasure goblin, quicker way to the boss (built 2026-12-27, merged the same day in PR #86)

All three parts of `docs/treasure-rooms-plan.md` are in the game: ominous paths bring the boss nearer (claw marks,
then its growl behind the gate), the mimic with five moves in four suits, the goblin with his map and his hideout.
How it works and what was measured: NOTES §4o. Awaiting the user's verdict.
Left out because nobody asked: Compendium pages, quests, a guide card, a playable mimic.

### Easier Collection, whole trees, what you own at the forge (built 2026-12-27, merged the same day in PR #86)

Six wishes from playing, all in the local game: units are dragged from their cards onto the pedestals (they pop out of
the box and squirm in the hand); gear is dragged onto a unit's slots, and off again; REMOVE and one-tap EQUIP in a slot's
list; the pages no longer move behind an open book; trees shake with their black outline (the Overgrowth's first room had two
faults of its own, found on a second look at every room: brambles that jumped in front of their tree, black patches on the
hollow trunk; both gone); the Commission page tells how many of each pattern you have. How it works: NOTES §11 and §11b.
After trying it, three more: a unit taken off a pedestal stays in the hand where it was grabbed, dragging it off the
pedestals takes it out of the warband, and the warband's Info button is called EQUIP. The hints about dragging at the
foot of the page were taken out again at the user's wish.
Ideas offered and not picked: what goes up or down before a swap in the info panel's list, an "Equip best" button,
taking a piece straight off another unit, a mark on gear not looked at yet, stepping to the next unit
without closing the panel.

### One foe at a time (2026-12-28; in the local game, not merged yet)

The user saw the Knight "spin in circles trying to retaliate to every single hit". Melee units and ordinary monsters now see one
foe through (NOTES, "A fighter in a crowd stays on one of them"). Bosses and shooters are as they were (the user on the bosses: "Leave bosses").

### Closer fighting (2026-12-28; in the local game, not merged yet)

The user saw the gap between two who fight side by side. Foes now stand a third closer sideways, so weapons land; up and down and
between friends nothing changed. How: `engine/Reach.ts`, NOTES (How near two foes stand). Awaiting the verdict in play.

The same day the user found that boss fights need more space: bosses and rares now get as much room as their picture is broad
("Yes, more room"), with five of them trimmed to stay as hard.

### Second attacks and runs (drawn 2026-12-28; all of them in the local game since the same day, not merged yet)

**All in (2026-12-28, local, not merged yet; the user: "Yes, all of them"):** the other 25 second attacks, in turn with the first, and
the 17 runs. When somebody runs: `engine/Gait.ts`, NOTES (Runs). Looks only, no fight changes. What follows is how it came about.

A second attack for the 32 playable units and summons that only had one, a run for the 17 that fight hand to hand (the four of the
rogue family only got the run). So far they are only drawings: the strips lie in `tools/blender-sprites/<builder>/moves/out/<id>/`,
brief and tools in `sheets/briefs/` (`MOVES-BRIEF.md`, `movecheck.cjs`, `movegif.cjs`). To put them in: `attack_alts` in the manifest (the
rotation exists), a second walking shot (`walk_attack` does not rotate yet), release points from `<id>_release.json` for the projectiles,
a `run` clip and a rule for when a melee unit runs instead of walks (neither exists yet), then squeeze and pack.

After the user's first look (2026-12-28, local, not merged yet): the Mystic Archer's (on the shot that sets an enemy off) and the
Ranger's (every second shot) are in the local game, walking ones too; `check/install_second.cjs` puts one in, tips in `SECOND`
(`shotTips.ts`). Redrawn, shown as GIFs and in the local game since (see below): the Electric Mage (throws a bolt from the free hand, no staff slam), the Druid (the same throw with green light and leaves, no staff stamp),
the Holy Knight (the cut carries on round to his sword side). The rogue family (the user: the daggers are "upside down" from the front):
both daggers right side up in every direction, standing, walking, running, in both attacks and falling. Those strips lie in
`tools/blender-sprites/rogues/upright/out/<id>/` (in the game since, see below); how to draw and install them: `rogues/FAMILY-NOTES.md`.
The four archers' string arm (2026-12-28, local, not merged yet; the user: "their arm is disappearing"): in the first attack, standing
and walking, it slid under hood, fur and robe while they drew and after they let go. Now it stays in sight in every view that
faces it (66 strips; `archers/archer.py`, `ATK_HAND` and `draw_over`; the old strips in `archers/arm/before/`).
The Mystic Archer's knees no longer poke through his robe (2026-12-28, local, not merged yet): walk and both walking shots, 24 strips;
the old ones in `archers/knees/before/`. The user likes both (2026-12-28).
The dark patch at the hip of the Archer and the Ranger is gone (2026-12-28, local, not merged yet; the user, with a picture: "could be
clipping"): their thighs stood out through the tunic, standing, walking, shooting and falling. The Hunter had the same in brown and got
the same fix (the user: "Yes, fix him too"). 184 pictures; the old ones in `archers/hip/before/game/`. The waiting second shots of the
Archer and the Hunter (`archers/moves/out/`) were drawn before it: draw them again before they go in.
The Hunter's hand got lost in his sleeve when he moved (the user, with a picture): a dark line now runs round his forearm and hand, picked
from three (dark line, lighter glove, both). 56 pictures, local, not merged yet; the old ones in `archers/line/before/`.
All 102 sprites were then measured for the same fault (2026-12-28, check only): arms on the Warlock, Lich, Berserker, Bonecaller,
Necromancer, Ranger and Trickster, legs from the side on the Assassin and the Engineer. The user looked: "these look okay actually". They stay as they are, except the Ranger: he got the Hunter's dark line the same day on request
(72 pictures, local, not merged yet; the old ones in `archers/line/before_ranger/`), and the Archer after him (56 pictures, `archers/line/before_archer/`). The Archer's hair no longer comes through the hood (`archers/hood/before/`). Tool: `check/edges/`.
The rogue family's daggers right side up are in the local game (2026-12-28, not merged yet; the user: "this version of the rogues are good"): 56
strips each for all four, without the run; the old ones in `rogues/upright/before_game/`. The Rogue's elbow no longer
comes through his cloak in the attacks (nor the Trickster's and the Outlaw's); before: `rogues/upright/out_before_elbow/`.
The second attacks of the Druid, the Electric Mage and the Holy Knight are in the local game too (2026-12-28, not merged yet; the user: "I like
all of these ... put those in now"), in turn with the first; the Druid's and the mage's walking ones as well.
The Cleric's is in the local game too (2026-12-28), at random: about every third attack, never twice running (`engine/MixedSwings.ts`);
his heal keeps the raised staff. The user also asked for all the new attacks' shots to be "rigged right": all 19 shooters looked at in
eight views, standing and walking. Wrong were the Hunter's walking shot (6 to 8 px too low) and where the Archer's and the Hunter's
arrow starts (the grip, not the nose); put right. The release points of all of them are in `shotTips.ts`, those not in the game yet too.
The Engineer's right arm was lost facing up-right (2026-12-28, the user with a screenshot; approved, not merged yet): navy sleeve on navy
coat, forearm and gun in front of his belly. There he now holds the gun level at his right side with both hands, the sleeve has a dark line and
a light edge. Eight pictures, the other seven directions untouched. The user asked whether it fits "the rest of the angles, all animations":
lay all eight directions side by side before showing a fix to one. Builder: `engineer/engineer.py` (now with the second attack); old ones in `engineer/arm/before/`.
Open: on a computer the health bar crosses the two archers' raised bows seen from behind (`REACHES_UP` in `imageSprites.ts` would lift it).

### The Engineer's turrets are the Deep Forge's (built 2026-12-28, not merged yet)

Asked for: his turrets are drawn as the Sentry and come down in its crate, in under a second (NOTES, summon entrances). Looks only:
health, damage, range and the first shot are what they were. Since 2027-01-02 every turret looks and comes like that, the Ancient Automaton's too: the old one is out (kept in docs/_archive/old-look).

### A new player starts with Knight, Cleric, Archer and Mage (built 2026-12-28, not merged yet)

The user's pick; it was Knight, Archer, Warrior and Mage. The Cleric was The Depths' gift, so the Warrior is that now.
Players from before keep the Warrior and get the Cleric as well (save v25). 60 fights a step at levels 1 to 5, bare: the four
rooms won as before but 6 to 10 s longer, the Bloater 82-90 % → 97-100 % with nobody tapping.

### Three speeds: 1x, 1.5x always open, 2.5x once beaten (built 2026-12-31, local)

The user asked whether a faster base speed would feel better, saw 1x, 1.25x and 1.5x side by side, played at 1.25x and 1.1x, then:
"lets keep everything at 1x but give the option for 1.5x without having to beat the dungeon". So 1x is real 1x, 1.5x stands beside it
without a padlock (also as the default speed in Settings). Then "just have 1x 1.5x and 2.5x": 2x and 3x are gone, 2.5x has their
padlock until the dungeon is beaten on that difficulty; a stored default of 2x or 3x becomes 2.5x. With
somebody to tap it drops to 1x like the others. NOTES (the taps section). The same day: the 3, 2, 1 before a battle can be tapped or
clicked along, one number a tap (`hurryStart`).

### 2x and 3x only where you have won before (built 2026-12-28, merged in PR #87 the same day)

Asked for: in a dungeon, 2x and 3x stay locked until it has been beaten on that difficulty. They carry a padlock, a tap
says "Beat this dungeon on Hard first", and the fight runs at 1x whatever Settings says. Keys, the arena and Endless are
not affected. NOTES (the taps section), `speedsOpen`.

### The road to level 99 (all five steps built 2026-12-27 and 28, merged in PR #87 on 2026-12-28)

Step 1: levels to 99, everything a unit does grows with it (the Berserker and the Druid's bear too),
ability ranks at 20/40/60/80/99, every dungeon with its own monster levels (Normal 1-34, Hard 35-59, Elite 60-84) and a
measured strength for each mode, XP by the monsters' level, Endless that keeps pace past 30. Step 2, the taps, is there for all
nine bosses, all nine rares and the mimic (eight taps pull a unit out of jaws, hook, cage, chains, a long stun; one tap makes a
unit leap out of a mark; 2x and 3x drop to 1x meanwhile). Step 3: bosses live about 90 s and rares about 60 s, notches on the
health bar hold him until he has shown each move, a boss's Hard move joins in on Normal below half his life, and every one is
tuned to about 85 / 60 / 35 % won without a tap (Normal / Hard / Elite; tapped well about 90 / 85 / 80; table in the plan). Step 4: XP Stones
at Grubbins's (1,000 / 5,000 / 20,000 XP for 250 / 1,200 / 4,500 gold, and double XP for ten rooms won for 200), used on a unit's
own page, stopping five levels under the best unit; save v22. Step 5: keystones, one per dungeon once its Elite is cleared (+1 is
level 85, +8 is 99, no end): 5 % more monsters with every +, a twist from +2 and a second from +5 (Raging, Bodyguards, Iron Grip,
Burning Ground), better chests and more shards; a win turns the key up one, two if nobody fell, a loss down one. Wanted later: new moves that set Hard apart again.

Levels to 99 in about 60 hours, all dungeons rebalanced, bosses of 90 s that show every move, taps to break free and to
leap clear, XP Stones, keystones after Elite. The user's picks, what was measured, every number and the order of building:
`docs/level-99-plan.md`. Unit talents are wanted later and are not part of it.

**The gear ladder (built 2026-12-28, merged in PR #87 on 2026-12-28).** "I want legendaries to be really rare": one step of gear per mode
(Epic ★ at the end of Normal, ★★ after Hard, ★★★ after Elite), Legendaries only from the boss of a key, the forge (1,000 Soul Shards)
and Endless wave 100. Rooms past Normal mostly pay gold and XP; every boss leaves a piece. Hard, Elite and the keys were set again for
bands in that gear. Picks, numbers and tables: `docs/gear-ladder.md`; code: NOTES §4o. Added the same day: Uncommon
(green) gear, every piece a step below Rare; two ★★★ make a Rare ★. Then ("Too many rares and epics are still dropping") most of what
drops became green: 3 Rares an hour in Normal instead of 16, an Epic every two hours or so past it. Commissions are Uncommon ★ for 250 (since 2026-12-30, with dearer Rare, Epic and Legendary work; first 1,000)
gold and only of pieces already found; Arms & Relics keeps a piece dark and nameless until it is found, and each quality's numbers until
one that good was held (save v23). Then the forge ("another look at the failing system"): fails 25 / 30 / 40 / 50 % by quality, a crack
costs a step instead of the piece, half the shards of a failed Legendary come back, Starmetal from 1 boss in 300; and the smith has 20 levels
of his own, earned by merging, with three branches of talents behind the plate in the bottom left corner of his scene (save v24; NOTES §11).

### Gear upgrades (PLANNED 2026-12-27, Survivor.io only, picks made, SET ASIDE 2026-12-28, nothing built)

**Set aside by the user on 2026-12-28 ("save this for later dont use anything"): kept as a plan and a mockup only,
nothing of it goes into the game until they ask for it.**

First asked for as Survivor.io's equipment upgrades combined with Conquer 2.0's; after seeing a mockup of Survivor.io's
half alone the user picked "Survivor.io only" (2026-12-27). So: two identical pieces merge as now but it NEVER FAILS
(their pick; the fail chances, breaking and Starmetal's one use go), and every piece of gear gets a level (0 to 60,
gold and the slot's own material, always works, capped by quality and stars, free to take back; about +50 % for a
fully levelled unit). Levels sit on the piece itself; a merge keeps the higher level and hands the rest back. No Epic
perk for now. "I want everything to happen in the forge screen": levels and merging in the Smithy's one screen, mocked up and
approved 2026-12-28 (`public/mockups/forge-screen.html`). Plus,
gems and Meteor Iron are dropped (the combined plan is kept in `docs/_archive/upgrade-plan-with-plus-and-gems.md`).
Starmetal keeps its rarity and stands in for the missing twin in a merge that makes a Legendary (picked 2026-12-28).
Every number, the order of building and what is still to do (measuring the prices, the forge screen at a computer's
width): `docs/upgrade-system-plan.md`. Mockup `public/mockups/survivor.html`. Build only on the user's go.

### Unit promotions (PLANNED 2026-12-28; the Knight built the same day, copies and the promotion to Epic 2026-12-29, not merged)

**The Cleric's way up, 2026-12-30, in PR #88, not merged yet.** Mercy (Epic) and Miracle (Legendary) are built and tried (`clericMoves.test.ts`), and so are his
looks, the Bishop (`healer_epic`, `healer_legendary`; `public/mockups/cleric-looks.html`): he can go all the way up, and carry the lamp in the Nine Seals quest.
**The Archer's and the Mage's, 2026-12-30, in PR #88, not merged yet.** The four moves are built and tried (`archerMoves.test.ts`, `mageMoves.test.ts`; Steady Aim, Falcon,
Visage of a Knight, Visage of a Cleric), and so are the looks the user picked: the Archer in a Robin Hood hat, tan at Epic and light green at Legendary, and the Mage as
the Stargazer (`archer_epic`, `mage_epic`, …). All four starters can go up to Legendary now, and carry the lamp in the Nine Seals quest.
**The Warrior's and the Warlock's, 2026-12-30, in PR #88, not merged yet.** The four moves are built and tried (`warriorMoves.test.ts`, `warlockMoves.test.ts`; Bladestorm,
Maelstrom, Dark Pact, Call of the Rift: any of the rift's eleven demons, four fifths as strong, each up out of the rift facing its foe). The Warlock wears the Horned Skull (`warlock_epic`, `warlock_legendary`) and can go up to Legendary. The Warrior is the Executioner
with the Warbringer's sword (`warrior_epic`, `warrior_legendary`), and can go up to Legendary too. All three of him hold the sword edge first.
**The Ranger's and the Orc's, 2026-12-30, in PR #88, not merged yet.** The four moves are built and tried (`rangerOrcMoves.test.ts`; Full Quiver, Ricochet, Thick Skin, War Cry).
Three looks each are drawn and shown (`public/mockups/ranger-looks.html`, `orc-looks.html`). The Orc's is picked and in (`orc_epic`, `orc_legendary`): the Iron Warlord, his axe and banner red, the horn beside
the axe cut short under a gold cap; it can go up to Legendary. Its Epic step brings a second move, Execute (the user: "an execute ... like a big glowing axe that executes under 25% HP"). The Ranger's three were turned down the same night ("Im not a fan of the rangers you chose"); the Phantom, picked from five ideas told in words, is his look now, in the local game with green arrows of his own; he can go up to Legendary.

**The Berserker's and the Ogre's, 2026-12-31, in PR #88, not merged yet.** The four moves are built and tried (`berserkerOgreMoves.test.ts`; Last Stand, Undying Rage, Wide Swing,
Ground Breaker). The Berserker is the Unchained (`berserker_epic`, `berserker_legendary`), the Ogre the Mountain, bigger at every quality on the user's wish (`ogre`, `ogre_rare`, `ogre_epic`,
`ogre_legendary`), both with new swings at every quality. All three Orcs swing the whole axe now (it was cut at the floor). Ten units can go up to Legendary.
**The Electric Mage's, 2026-12-31, in PR #88, not merged yet.** The Living Storm (`electric_mage_epic`, `electric_mage_legendary`), with Bouncing Bolt and Thundercloud (`electricMoves.test.ts`), their sounds
and a timer. Lightning runs round him all the time, whatever he does, on the field and in the menus (NOTES, `aura`). Eleven units could go up to Legendary then.
**The Fire, Ice and Arcane Mage's, the Assassin's and the Priest's, 2026-12-31, in PR #88, not merged yet.** The Burning Crown, the Frost King, the Golden Mask, the Night Lord and the Cardinal
(`<unit>_epic`, `<unit>_legendary`), with their ten moves (`fiveMoves.test.ts`), sounds and timers. Sixteen units can go up to Legendary now.
**The Trickster's and the Holy Knight's, 2026-12-31, in PR #88, not merged yet.** The Nightmare and the Vigil (`<unit>_epic`, `<unit>_legendary`), with Decoy (a shadow demon that taunts) and Shadow Clones,
Cleansing and Holy Ground (`shadowAndLight.test.ts`), sounds and timers. Eighteen units can go up to Legendary now.
**Stand Your Ground is half a push, 2027-01-01, on the branch of PR #88, not merged yet** ("less push back not no push back at all"): what is said below about no push at all is now half of it (`GROUND_GIVEN`, NOTES §8b).

**Stand Your Ground, 2026-12-31, in PR #88, not merged yet.** The knights (Knight, Holy Knight, Aegis Knight, Slime Knight, and the Mage's ghost of a Knight) cannot be pushed back by enemies while they stand or
strike; on the move they give way like anybody (`standYourGround.test.ts`, NOTES §8b). The Knight has 230 health for it instead of 200 (the user's yes).

**The Rogue's, 2026-12-31, in PR #88, not merged yet.** The Venomborn (`rogue_epic`, `rogue_legendary`), with Deep Poison and Toxic Cloud (`venomMoves.test.ts`), sounds and a timer. With it all nineteen
units that start Uncommon can go up to Legendary.

**For later, asked for on 2026-12-30: skins.** The looks that were drawn and not picked are kept to be unlocked or bought one day: 52. Pictures and a list of what each
still needs: `docs/_archive/skins/README.md` (local, not committed). Since 2027-01-01 a Legendary can already EARN the 51 that have a Legendary form, one milestone a look
(below). How a skin is worn, shown or chosen is not decided; the skin system itself is not built.

**Built 2027-01-01, in PR #88, not merged: milestones past Legendary.** Asked for by the user ("new milestones for units that already are legendary for future skin unlocks
from the unused legendary upgrades"). A Legendary unit's Milestones page lists its spare looks (two for the Knight, eight for the Warrior, one for the Berserker and the Ogre),
each with one milestone: one of the unit's own three, counted on (the first look a quarter past the Legendary number, the next a half, and so on). Nothing is paid, nothing can
be worn yet. The ten born Legendary have none. Numbers, order and words are Claude's: awaiting the verdict. NOTES §8b.

**Built 2027-01-01, in PR #88, not merged: the bag's Materials tab.** The user asked whether Demon Heart pieces should have a place in the bag, then "build it". A fourth tab
in the Collection's bag: Demon Hearts and their pieces, Starmetal, XP Stones; a tap says what each is for and where more come from. A material shows only once the player has
had one, and the tab is missing until then (save v31, `everHeld`). Words are Claude's: awaiting the verdict. NOTES §11b.

**Built 2027-01-01, in PR #88, not merged: the Necromancer raises two skeletons at once.** Asked for by the user ("one ranged skeleton and one melee"). Every 5 s one with a
sword in front and one with a bow beside him, up to the same summon cap of three as before. He is much stronger for it: in the Arena with the Knight, Cleric and Archer 87 to 93 %
placed first and 59 to 84 % placed last, duels 68 to 83 % (against Legendaries 36 to 70 %); rooms of the Sealed Vault at the monsters' level 24 to 88 %. With weaker skeletons
(bow 25 health / 4 damage, sword 30 / 5) he would be about where he was (75, 69, 71 and 42 %). Awaiting the verdict.

**Built 2027-01-01, in PR #88, not merged: bosses and rares are harder, above all when a tap is missed** ("maybe make the tap damage more punishing if you
don't tap", then "yes both"). Own numbers for each of the nine bosses and nine rares, found with the warband a player really has by then; what a tap would
have prevented strikes harder still, and no blow of theirs kills from full life (rules, tool and win rates in NOTES §4m). Left alone: the last fight, the King's
Hand, the Prince, the mimic. Key bosses came into line with it (untapped 53 % at +1, 22 % at +15). Awaiting the verdict.

**Built 2027-01-01, not committed: units are found, not drawn.** ("out of chests is kind of boring, maybe tie it into the lore", "I like all of this, can you build it in with a
basically a scripted scene as well?", then "Build the rest") Eleven survivors of lost warbands, a scene each in their own dungeon: they walk along, and join when the boss falls. Four who are
not lost: the Orc storms into a fight in The Wilds and counts kills against you (his arena fight is out again, "I like kill contest"), the Assassin comes for the lamp three times and then changes sides, the Ice Mage is thawed by the Fire Mage, the Warlock waits in
The Fallen Cathedral. Chests pay gold instead of units. The Archivist keeps a list. NOTES §4s, plan in `docs/survivors-plan.md`. Awaiting the verdict. Open: whether units can still be
bought for 400 gold.

**Built 2027-01-02, not committed: the ten born Legendary are won on Hard only, from the rare one they are fighting** ("earned only on hard difficulty from the rares of the
respected legendary but have a similar unique scripted scene where theyre fighting the rare already and they aid you"). Nine scenes, one a dungeon. The user's picks: met by luck
as before, with any warband, and they join for nothing. The old way (the right unit in the warband, then 2,500 gold) is out. In the Sealed Vault the Archmage and the Aegis
Knight join together. The rooms measured as hard as before. NOTES §4s (Feuds).
After the owner had played them (2027-01-02, built the same night, not committed): all ten say at the fire that they go ahead to the keep, and leave at the bottom; the Archmage
shrinks back to his own size by a spell; the Engineer works on the sleeping Automaton until it backfires and wakes; the Outlaw really dodges (new pictures); Killing Spree with
smoke and real blows, for the Silencer and the Outlaw; the Engineer keeps his gun at the shoulder while he goes on firing (his shot from the hip is out), and his turrets roll along with the fight; the Seraph heals and shields far less; the old turret is gone everywhere; the Mystic Archer's room a little harder, the Seraph's clearly. Awaiting the verdict.

**Built 2027-01-01, in PR #88 (not merged yet): Endless is one climb through the whole game** ("rebalance endless … with normal elite hard etc even +keys"; "one mode that can
be won with good boon picks"). Waves 1-20 Normal, 21-40 Hard, 41-60 Elite, then the keys from +1 to +8, the same for everybody; a boon only after every rare and every boss;
the boon list rebuilt (45: five gone, nine new, finishing one pays most); the Burning Rift at 56-60, 76-80 and 96-100 with the Prince, the King's Hand and the Fallen King (no
Chained Giant, the user's wish) and his demons among the hordes from 61. Wolves start beside the warband, turrets drop in and roll along, whoever is raised runs back to its
place first. Measured with good picks: 24 of 48 runs won by the strongest warbands, 14 of 48 by those who have just finished Elite, random picks 1 of 96. Two faults put
right on the way: the clock ended runs that were winning against the Eclipse Warden, and blows still on their way went on hurting after the last enemy fell. NOTES §4r.
On a computer a box at the right adds up what all the boons give ("combined stats of boons on the side screen").
Awaiting the verdict. Possible next, not started: every cycle in its own dungeon's room.

**Built 2027-01-01, in PR #88 (not merged yet): three places for each summoner** ("allow each unit to have a maximum of three units at a time everywhere"): its own three instead
of three for the whole side, ghosts, demons and shadows counted too; boon companions of Endless on top (NOTES §4). Then a quarter less health for everybody called, but for the
Warlock's demons of the rift ("make them more fragile").

**Built 2027-01-01, in PR #88 (not merged yet): bigger hordes in Endless** ("the amount of monsters coming per wave isn't enough", "I want more on screen as well"): in groups instead of one by
one, 12 to 20 at once instead of 3 to 7, almost twice as many in all, each a bit weaker; runs end where they did (NOTES 4r).

**Built 2027-01-01, in PR #88 (not merged yet): Endless opens only once the Normal story is beaten** ("also want endless to only activate after beating the normal story").
With the last boss of Normal, together with Hard (one rule, `storyBeaten`); it was the boss of the Depths. The sign says "Defeat the last boss", the Archivist speaks of it
when it opens, Endless quests wait for it, and the monthly saga's Endless stage counts a dungeon floor as three waves until then, so nobody is stuck. Also puts audit
finding 12 right (the sign named floor 5, which did not open it). Words and the three waves are Claude's. Awaiting the verdict.

**Built 2027-01-01, in PR #88, not merged: everybody starts afresh once** ("is there a way to reset progress on everyone's save?", "everything"). It happens by itself the
first time each player opens the new version, so for the live game when PR #88 is merged: units, gear, gold, levels, dungeons and the name go, the settings stay, and a plate on
Home says why. The old save stays on the device, unread; backup codes from before are refused. Save v32, NOTES ("The fresh start"). The words are Claude's. It also puts audit
finding 4 right (an old tab writing over the new save). Awaiting the verdict.

**Built 2027-01-01, in PR #88 (a35b74b6): the late rooms can be lost again** ("yes rooms too"). Plain rooms from the Deep Forge on Hard onward and all of Elite: 9 to 21 %
more life and damage (`Dungeon.rooms`, NOTES §8), from 99–100 % won back to about 93–95; the key rooms came into line with their plan by that alone. Whole runs by the
possible warbands, quick finger / nobody tapping: Normal 76 / 66, Hard 69 / 40, Elite 71 / 22 % cleared. Left alone: cursed rooms, the rift's, the mimic, everything on Normal
and the first five dungeons on Hard. Known, not touched: the Wilds on Hard stay a wall for two of six warbands (65 % of rooms). Awaiting the verdict.

**Built 2027-01-01, in PR #88, not merged: the Commander's talent points are locked for now** ("lock commander points for now", "also hide the commander
tutorial while it's locked"). One switch, `TALENTS_SHUT` (NOTES); for everybody, those with points already spent too, and nothing is lost. Bosses at the
stage's warband, nobody tapping, 30 fights each: with the points 99 / 100 / 100 % won on Normal / Hard / Elite, without 97 / 90 / 91 (aims 85 / 60 / 35).
`src/__verify__/mine/commander-lock.test.ts`. Opening it again is the user's word.

**Built 2027-01-01, in PR #88, not merged: the Warlock calls one imp at a time.** Asked for by the user ("change warlock to summon only one imp at a time"), read as one per
cast, every 10 s: a second and a third still join while the first lives. Duels against units of the same quality 65 / 66 / 61 / 67 % before (Uncommon to Legendary), 50 / 41 / 32 / 40 %
now; Arena with the Knight, Cleric and Archer 69 / 65 / 59 / 66 before, 59 / 49 / 31 / 46 now; rooms of the Sealed Vault on Normal 80 / 79 / 81 / 74 before, 47 / 39 / 39 / 41 now, the
Deep Forge on Hard 97 to 100 before, 90 to 95 now. His milestones follow (imps called 150 / 3,000 / 13,500, their kills 90 / 1,900 / 8,000), so the time they take stays. Awaiting the verdict.

**Audit of 2027-01-01: notes only, nothing fixed.** The user asked overnight for a full audit of the code, the balance of units, monsters and bosses, and possible bugs,
with nothing in the game changed. The report, in plain words and with a number on every finding, is `docs/audit-2027-01-01/audit.html`; the readers' full notes are beside it in
`notes/`, and the proof fights are in `src/__verify__/audit2/` (all local, not committed; each proof passes WHILE its fault exists, so a fix turns it round or deletes it; the
balance ones run only with `AUDIT=1`). The biggest: a boss's room is won on the clock by counting heads, with the boss alive; the Fallen King, the Chained Giant and the Bloater
make moves back to back at a mark (the Abomination's fault, still in those three kits); Seraphiel raises the Cathedral's rare in the boss room; a damaged save is replaced at once
with no copy; an old tab can write a v24 save over a v31 one once PR #88 is live; bosses are far easier on Hard and Elite than the aims once the warband grows in quality (the
sweeps play everybody as Uncommon). Units, measured one by one (numbers 50 to 61 of the page): a warband with the Seraph cannot lose a dungeon fight; the Aegis Knight is
the weakest of all 29; the Hunter wins Arena fights alone; one unit going from Epic to Legendary costs its warband rooms for 18 of the 19 (its move +6.7 points, the hidden tenth
-13.6); five Rare and Epic moves change nothing in dungeons; in the Arena the starters score 20 to 64 % by who stands in front and how far that unit is raised, and the game's own
reinforcement comes 1.2 s after the rival's. The page has 61 findings. Many of the combat and save findings are the 2026-12-22 audit's, back because its fixes were undone.
**Fix only what the user names by number.**

**Built 2026-12-30, in PR #88, not merged yet: the green start.** Every unit but the ten Legendaries starts Uncommon with one move and goes up through Rare (about 45 minutes and
250 gold since 2026-12-31, in PR #88, not merged; it was 4 hours and 1,000; "Bosses beaten" counts for the whole warband, the fallen too), Epic and Legendary by its milestones. All 19 can reach Rare: eleven get back a move they had, eight have a new one (Steadfast, Shared Mend, Pinning Arrow,
Visage of a Ranger, No Arrow Wasted, Fighting Spirit, Soul Link, Quick Hands). Players keep the quality of what they own. The info panel has two pages, Abilities (with the stats) and Milestones.
Save v29, NOTES §8b. Next, only on the user's word: the Epic and Legendary moves and looks, a few units at a time (every move is picked: the two tables in
`docs/unit-promotions-plan.md`).

**Built 2026-12-30, in PR #88, not merged yet: milestones instead of copies** (the user: "it should be like milestones like you said before about healing 1,000 times").
Every unit has three of its own (Knight: foes taunted, blows taken, bosses beaten), about 15 hours of fighting for Epic and 60 for Legendary; Epic takes 5,000 gold,
Legendary 40,000 gold and a Demon Heart from the Fallen King, who is two levels stronger after each win. All 19 count already; past Rare only the Knight and the Cleric have forms to turn
into. The hero of the Nine Seals turns Legendary at the ninth seal, for nothing. Save v28. Rules: NOTES §8b, `data/milestones.ts`. The rift, the King, the Giant
and the Prince below were committed on 2026-12-29 (`8535035e`, not pushed).

**Built 2026-12-31, in PR #88, not merged: the Fallen King speaks, and has his own music.** Dark music while he sits on his
throne; he tells the seals' story in bubbles (once per difficulty, then one line); "No King But Me" (King 2, the user's pick)
from the moment he stands. On Hard and on Elite he has last words as he clings to the edge of the hole, others on each: the last of
his chain breaks, and the Giant who climbs out is he himself. Then it is quiet, and "Out of the Pit" (Giant 2, the user's pick) begins as the Chained Giant's first hand comes down. NOTES §4p.

**Built 2026-12-31, in PR #88, not merged: three rounds.** The user: "you must defeat the entire 9 and the last boss to unlock the next difficulty to hard and then elite", and the quest again on each, with another starter.
Normal, Hard, Elite; each round is the nine dungeons, the stranger and the last boss in the Burning Rift, and only his end opens the next difficulty. Normal: the King alone. Hard: he climbs back as the Giant with four moves.
Elite: as it was, almost unbeatable. The stranger leaves a chest with what he took from earlier warbands: one Legendary piece of the player's choice, with one star (since 2027-01-01; before that the Archivist gave it after the last boss). Demon Hearts come in pieces below Elite (1, 2; five make one). Save v30; old saves keep what stood open.
Story and bosses' words are new for each round. The stranger has to be fought: he wants 1,000,000 gold, and takes no gear any more (the user, same day). The rift on Normal is level 39 (was 36), for people who grind first. NOTES §4q (with the win rates) and §8b.

**Built 2027-01-01, in PR #88, not merged: a new beginning.** The first boss leaves a broken seal nobody can explain; the Archivist is startled, opens the black book and tells how the Fallen King came to be (four new pages with pictures).
Only then somebody takes the lamp, and the first seal makes them Rare for nothing. He leads the player to the lamp and says that all nine seals make the one who carries it Legendary; that there is a Legendary item at the end stays a surprise (the user's wish). The sign over the gate names the next seal's dungeon, gear, stall and forge are
introduced sooner, and a new guide shows the first step from Uncommon to Rare. The second dungeon stays as hard as it was ("do not ease the start of the second dungeon"). NOTES §4q and §12.

**Built 2026-12-31, in PR #88, not merged: a whole warband of Legendaries.** Any four may go together; with at least one of them a dungeon's plain monsters are 10 % stronger, once (the player is never told), arena rivals bring one fewer than the player, and the
last boss on Elite is a good deal stronger (about one win in ten at level 88 with four raised Legendaries). NOTES "No limit on Legendaries".

**Built 2026-12-29, in PR #88, not merged yet: the Nine Seals quest.** The black book on the Archivist's desk, the choice of the hero (so far the Knight or the Cleric), a seal under eight
of the bosses with words of their own, the stranger at the gate who has the ninth (fight him, or since 2026-12-31 pay a million gold; he is the King's Hand in the yard at night),
the rift tearing open, and the hero turning Legendary at the ninth seal (since 2026-12-30). NOTES §4q. Recruitment was set aside by the user on 2026-12-30, nothing built. Next, only on the user's word: the
looks and moves of the Archer and the Mage, who can then be chosen too.

**Built:** the Epic and Legendary Knight behind a test switch ("dev" button, local build only): both looks with their own run and both
attacks, Intercept, Oathkeeper, the arena rule, bars and marks in the party boxes. He runs for anybody under 70% health, not 40%
(at 40% he hardly ever ran). Nothing changes for normal play. Rules and measurements: "Built to try" in the plan doc. Everything below
is still the plan, except how a promotion is earned (milestones, above) and the first Legendary, which comes through the Nine Seals: `docs/road-to-legendary-plan.md`.
Built of it to try (2026-12-29, in PR #88, not merged yet): the whole last fight. The Fallen King with his throne room, hellhounds, coal-black imps and
Winged Fiend; then the Chained Giant with Sweep, Crushing Fist, The Deal and his four demons. And the Fallen Prince with his four demons in a hall of his own
before the throne; the piece of his crown takes a quarter of the King's life. And the **Burning Rift on the atlas** (same day, in PR #88, not merged yet): the mountains above the
Cathedral lie under cloud with a red glow until all nine seals are broken, then the mountain splits and a demon castle in flames comes up in it. Four rooms (the Burning Pass, the Nine Cells, the Fallen Heroes, the
Prince's hall; he is at home in 15 %) and the throne, one way (every difficulty since 2026-12-31). NOTES §4p. Not built: Recruitment, the rift's own music and its Compendium pages.

Units go from Rare to Epic to Legendary: the 7 born Rare twice, the 12 born Epic once (26 promotions), each with one new
move, a new look and the next shelf of a small talent page (three shelves, about 10 points). The user's picks: the arena
rule ("the left most unit in the warband would be the 'legendary'"; the other three fall back to their born quality
there, and only there), copies from chests as the way to earn it, and a new look for each quality. Mine, to be judged: a
duplicate out of a chest gives a copy and still pays its gold; 15 copies for Epic at level 40 and 5,000 gold; 115 in all
(born Rare) or 50 (born Epic) for Legendary at level 80 and 40,000 gold; it never fails; a promotion adds no health or
damage. Measured with the game's own chest code: 8 to 33 units an hour out of chests, a starter's copies for Epic at
hour 13 to 19 and the first unit's for Legendary at about 53 with paths taken at random. The two prices are not measured
yet. Every number, the rules for the looks and what they cost (about 1,400 new pictures), the order of building (the
Knight first) and what is still open: `docs/unit-promotions-plan.md`. Build only on the user's go.

**The Knight's looks (2026-12-28):** mocked up three ways and the user picked row 1, the Crusader: a blue surcoat with
his cross on the back for Epic, a cloak with a rolled hood and a horse-tail crest for Legendary. Mockups only, not in the
game: the builder is `tools/blender-sprites/knight2/knight_looks.py` (`--look epic1` and `--look leg1`; `--look rare`
matches the game's pictures pixel for pixel), the page `public/mockups/knight-looks.html` (gitignored). The user
approved all three looks as they are the same day ("I like all three rare epic and legendary versions of the crusader
style"). **His two new moves, picked the same day: Intercept (Epic) and Oathkeeper (Legendary),** from six options
(the others: Shield Bash, Cover, Challenge, Sunder). Their rules, checked against the engine, what building them means
and what is to be measured are in the plan under "The Knight's two new moves". Nothing is built; the numbers are first
guesses. Next is the user's word on what to do first: build him to watch, a shield-slam animation, or his talent page.

### Changing gear at the fire (built 2026-12-27, merged in PR #87 on 2026-12-28)

Between two rooms of a dungeon, while the band sits at the fire, their gear can be swapped: on a computer a click on a
unit's party box opens its Info panel, as in the Collection; on phones and tablets a BAG button opens a bag. What the
last chest gave is already there. Counts from the next room. NOTES §11b, "Changing gear at the fire".

### Party boxes on a computer (built 2026-12-27, merged in PR #87 on 2026-12-28)

On a full-screen computer window each of the player's units has a box under the clock on the left: portrait, health
and shield, what ails it, a cast bar, a bar for every ability with a cooldown, and its pets with a small bar each. Phones and tablets are as they
were. NOTES §11b, "The party boxes".

### Boon pets leave room for the warband's own (built 2026-12-27, merged in PR #87 on 2026-12-28)

In Endless the wolves and turrets of Kennel Master and War Machine took up the places for summons: with both boons and
all four units alive a Druid, Warlock, Necromancer, Engineer or Hunter could call up nothing. They no longer count.
Warbands with a summoner and both boons get about one to two waves further. NOTES, "Summon caps".

### Nothing holds a boss, a rare or the mimic (built 2026-12-27, merged in PR #87 on 2026-12-28)

The nine dungeon bosses, the nine rares and the mimic are immune to stuns, slows, snares, silence, fear and the sheep (asked for: "unstunnable and
immune to all cc"). A Taunt still turns them, fire and poison still hurt them, frost still cools the Forge Golem's
meltdown. Their texts say so. Costs little on average (Normal 87 → 85 %, Hard 89 → 86, Elite 79 → 75) but a lot for
warbands built on control; no boss's numbers were changed for it. Rares lose the band a few
points (Elite 92 → 89), the mimic more (Hard 95 → 85, Elite 81 → 69). The player's own Archmage and the treasure goblin
can still be held. NOTES §11. The nine rares and the mimic cannot be pushed either since 2026-12-28 (asked for): a crowd gives way
and a hit does not rock them, as with the bosses. 15,000 fights before and after: wins 90 → 89 % on Normal, 63 → 61 on Hard, 37 → 36 on Elite
with nobody tapping; the Slime on Hard moved the most (59 → 48). The mimic's 7,000 fights stayed the same (Hard 63 → 65 %, Elite 59 → 62).

### Everybody shoots something of their own (built 2026-12-27, merged in PR #87 on 2026-12-28)

The user's wish: "like an arrow for an archer a fire ball for a mage etc and have it tie in to their attack animations".
Until then everybody shot the same small coloured dart from the middle of the body. Now 46 projectiles, painted to match
whoever shoots them, leave the string, the staff, the muzzle or the hand in the picture that lets go of them, walking or
standing; spells come out of the staff too, and casters hold it up while one is charging. How it works, and what a new
unit that shoots needs: NOTES §6, "What flies". Fights come out exactly as before.
Same day, after "does the ice mage attack animation look slower than the rest?": it did, and so did everybody who strikes
rarely. Nobody takes longer than 1.2 seconds over a blow any more (giants 1.5) and stands in between. Verdict: "Looks right". The user's verdict the same day: "looks good".

### UI remake: "Black Keep" (concept picked 2026-12-23, in progress)
A grimdark remake of the whole interface: home, menus, backgrounds and arenas.
The mockups are in `public/mockups/ui-remake/`, which git ignores, so they exist
only on the main PC.

- **Home, Collection and Compendium (built 2026-12-25, merged in PR #82)**: moonlit
  keep, armoury with pedestals, and the Archivist's desk over a vault of tomes.
  They fill any window (NOTES §11b); the Compendiums
  that were not picked are in `docs/library-compendium-mockups.md`.
- **Unit info, the bag and equipping (built 2026-12-25, merged in PR #82)**: the unit
  in a torchlit alcove, an open satchel, and the list of units to hand a piece to.
  The Compendium's creatures use the same panel. The name styles not picked are in
  `docs/keep-panels-mockups.md`.
- **Open Compendium books (built 2026-12-25, merged in PR #82)**: the same pop-up with
  a new opening and page turns, and chunky 16-bit scenes on all 13 first pages. The
  rooms drawn around the book were turned down (`docs/keep-panels-mockups.md`).
- **Quests, the War Table, Profile and Settings (built 2026-12-25, merged in PR #82)**:
  a notice board with paper sheets, a map table, a framed portrait on a banner, and
  brass wheels over iron switches.
- **Dungeon Atlas (built 2026-12-25, merged in PR #82)**: one painted map under cloud,
  a close-up page for each of the nine dungeons, and the leftmost warband unit as a
  miniature that walks the roads.
- **Battles, rewards and the last small panels (built 2026-12-25, merged in PR #82)**: top
  bar, countdown, banners, health bars, spells, remains, results, boon picker, all six
  chests, item details, the slow-device question and the crash screen (NOTES §11b). On
  computer windows the reserves tray is a slim strip, about 6% of the height, not 21%, and
  in full screen the bar and the tray go altogether: clock, counts, buttons and reserves
  hang at the arena's sides. Phones and tablets keep theirs.
- **Still in the old look:** only the dev panel.
- **Arenas and dungeon rooms (built 2026-12-25, merged in PR #82)**: 18 arenas and 27 more
  dungeon rooms, a lair for every boss, ways out that open for the band, new path signs,
  and battles that fill any window (NOTES §11b).
- **Monster entrances (built 2026-12-25, merged in PR #82)**: in the Depths, zombies and
  skeletons climb out of the ground, rats slip under the gate, the rare slime forms from
  a puddle and the Bloater breaks out of the gate. In the Bonefields, archers and ghouls
  dig out, the Bonecaller appears inside a ring of circling bones, the Lich rises through a
  burning rune circle and the Abomination comes up in pieces and puts itself together.
  In the Wilds, wolves leap out of the trees, the Grizzly rears and roars, the Razorback
  charges in and skids, the Dire Alpha tears round the den too fast to see and roars (new 2026-12-26, picked by the
  user; before, he stalked out and howled; PR #84), and the Apex Beast
  wakes under its moss. In the Overgrowth (2026-12-26, each picked by the user), the
  Thornbeast rolls in as a ball of brambles, the Spore Pod sprouts and swells, the Dryad
  shoots up out of the ground, golden light runs together under the floor and a heart rises
  that grows into the Wildheart, and roots creep in from every side and weave themselves into
  the Elder Treant. In the Sealed Vault (2026-12-26, picked by the user), sparks spin together
  into the Wisp, Imps climb out of a ring of blue fire, an empty shadow slides in and the
  Cultist stands up out of it, the Rune Golem crashes down from the ceiling, and the Archmage
  blinks to two wrong spots, leaving a pale copy at each, before the right one. In the Deep Forge (2026-12-26, picked by the user), the Spider comes down on
  a chain, the Sentry falls in an iron-bound crate that bursts open, the Armor is thrown in as scrap and
  pulls itself together, the Automaton's core rolls in and calls its parts through the side gates, and
  the Forge Golem melts the gate and squeezes through the hole. In the Eclipse Spire (same day), a
  sunbeam falls and the Wisp gathers in it, the Wraith seeps under the gate as smoke, the Acolyte walks
  in praying, a light and a dark half slide together into the Herald, and three arrows of light strike
  the floor before the Warden lands among them. In the Fallen Cathedral, Zealots burst the doors open,
  the Chorister rises from the grave in cold mist, the Gargoyle's shadow circles before it lands, the
  Penitent falls from the sky and gets up, and Seraphiel sinks down until his feet touch and the gold
  light turns dark. In the Rogue's Den, the Cutpurse jumps off the roof and rolls, the Knife Thrower
  slides down a rope, the Bruiser kicks the gate in, a guard falls over and the Silencer was standing
  behind him, and the Bandit King squeezes out of a door far too small for him after his guards. Where a
  way is trees or bushes nothing slides aside any more: they
  rustle, and monsters (and the band, leaving) push through between them. Elsewhere monsters walk in through the gates. **The user's rules:**
  only what belongs underground (undead, skeletons, roots and shoots) comes up through the floor, and
  nothing appears out of thin air.
- A PC version proper is saved for later.

### New-player guides ✅ SHIPPED (PR #77 merged 2026-12-22, save v20)
Live on the site with Grubbins on every card. **Since PR #82
(2026-12-26):** the cards in the Black Keep look, each place taught by whoever keeps
it (Grubbins the shop, the Smith the forge, the Archivist everything else), with
talking portraits and wording in each one's voice. Same guides, same order, same
gifts. Invariants and "adding a guide" are in NOTES §12; the looks that were not picked are in
`docs/guides-mockups.md`. What a new player gets, in order:

- **First launch:** Welcome → gate → The Depths, then the dungeon's panel is
  explained (what a dungeon is, tiers and level, who lives there, the boss's
  rewards and the rumor) before Enter Dungeon.
- **First dungeon is scripted twice:** every chest holds a piece of gear until
  the player owns one, and the first choice of path after floor 1 always shows
  one safe road, one ominous floor and one treasure room.
- **First Collection visit, one run:** tap a unit → tap Info → the panel
  (tendency, XP, stats, abilities, gear slots) → the Bag guide (equip the piece)
  → "Tap Home" back to the hub (the cards on Remove, the three warbands and
  the All filter were taken out 2026-12-28, asked for).
  Tapping All in the Collection now also puts out Rare, Epic or Legendary
  (`pickScope` in HubScreen, asked for the same day); Owned keeps them on.
- **Legendaries:** plays the first time any locked Legendary is tapped, and ends
  on that unit's own rumor.
- **Everything else:** one introduction per battle and a short guide inside each
  place (Quest board, Shop, Forge and anvil, Compendium and its books, War
  Table), between-floor cards in a dungeon, an arrow over every reward chest,
  and three gifts (a free quest claim, shop piece and forge).
- Tap anywhere continues a Next / Got it card. No Skip. Existing saves see
  nothing unless they replay from Settings → Guides.

**Still open:**
- Never checked: real touch through every guide on a phone.
- A player who loses their very first battle gets no chest, so the Bag guide
  waits for their next one.
- Polish: the Continue Deeper ring appears ~0.4s before the Victory card fades
  in. The unit panel says "deck" ("4/4 in deck") where the Collection says
  "warband".
- Not done, by choice: a battle tutorial (the first fight is the real floor 1),
  and the "growing hub" (features hidden until earned; spec in
  `docs/hub-place-mockups.md`).

### Hub performance on phones ✅ SHIPPED (with PR #77, 2026-12-22)
The Home scene lagged on a phone (fire, mist, and sliding between tabs). Fixed
without changing the look; the user confirmed it on their phone. Record in
NOTES "Hub slide performance". In short: the floor's mist moved out of the
Gatehouse SVG onto its own layers, the scene holds still during a slide and
while Home is off screen, the hall pans with the pager's scroll, and a slide no
longer re-renders all three screens.

**If it ever lags again**, what still repaints every frame on Home is small
(flames, sparks, dust motes, banner sway, glows). Next levers, both visible:
fewer dust motes, or dropping the front veil of mist. Rule for new scenes:
animate big or constant pieces on their own layers with `transform`/`opacity`,
never inside a page-sized SVG.

### Settings: graphics, comfort and save backup ✅ SHIPPED (PR #78 merged 2026-12-22)
Record in NOTES "Settings added
2026-12-22". New in the Settings menu: **Graphics High / Low** (replaces the
"Ambient effects" toggle), **Reduce motion** (taken out again 2027-01-01), **Screen shake**,
**Damage numbers**, **Keep screen awake** in battles, **Save backup** (copy a
code, restore from a code), and a build line at the bottom. Plus a one-time
offer of Low graphics when the game notices the device is struggling.

**Not checked yet, needs a real phone:** that the screen actually stays awake
in a battle, that Copy puts the code on the clipboard (the desktop preview
refuses both, so only the fallbacks were seen), and how much Low graphics helps.

**Dropped:** "Larger text" (a root font-size bump) was built and removed the
same day; it only scaled part of the UI. See NOTES.

### Code audit fixes — BUILT, shipped, then UNDONE the same day (2026-12-22)
A full read-only audit (re-checked by seven independent reviewers and by
reproducing bugs in the game) led to a batch of fixes. They went live with
PR #78 and were **reverted at the user's request by PR #79** a little later.
The user did not say what prompted the undo — **ask before bringing any of it
back.** `master` is file-for-file the tag **`before-audit-fixes`**.

None of the bugs below are fixed on `master`. The work is kept in history as
four commits, one per area, so each can return on its own (`git revert` the
matching revert commit, or cherry-pick the original):

| Area | Fix commit | Its revert |
|---|---|---|
| Combat | `467ffab` | `9d4625a` |
| Saves | `aae78b7` | `b771481` |
| Battle screen + sound | `dff466a` | `574d98b` |
| NOTES write-up | `7d48ba1` | `239d182` |

The full write-up (the rule each fix leaves behind, plus the list of findings
deliberately NOT fixed because they need a design call) is the NOTES section in
`7d48ba1` — read it with `git show 7d48ba1`. It is not in NOTES on `master`.

What the fixes were:
- **Combat:** Berserker Bloodrage, Eclipse Herald Duality and Druid Bear Form
  ignore level / gear / floor scaling (they recompute from the level-1 stat);
  monsters never run their kit's `onSpawn` (the Silencer never stealths or
  sprees); a poison / burn re-applied faster than its interval never ticks;
  Curse and final DoT ticks are credited to the victim; cooldown and cast-time
  reduction do nothing for the Necromancer, Seraph, Priest Renew and Druid
  Rejuvenation; Undying Will does nothing in Arena / dungeons; a Slime Knight
  can fail to reform at the summon cap and Endless loses track of the reformed
  knight; the Aegis Knight shrinks a larger ally shield.
- **Saves:** a wrong-typed `wins` / `gold` or a `null` settings value crashes
  the game; an unreadable save is silently replaced; Restore reloads even when
  the write failed; a legendary Lucky Coin downgrades the wave-100 chest.
- **Battle screen + sound:** one tap on ✕ leaves a live battle; the canvas
  reads the wrong finger on multi-touch; a render-loop error freezes the battle
  instead of showing the error screen; Reduce motion skips the between-floor
  path choice (fixed 2027-01-01, and the option itself is gone); forge music does not come back after a quality-up.

**Balance, measured (30 seeds, reference deck with a Berserker):** the combat
fixes make dungeons much easier — Deep Forge F4 13% → 77%, Wilds F4 13% → 53%,
Eclipse Spire F5 0% → 43% — almost all of it the Berserker finally using its
levels (a deck without one moved by a few points at most). So the combat fixes
should come back **together with a dungeon re-tune**, not on their own.

Never verified on a real phone: the sound fixes and the multi-touch fix.

Local only (untracked, in the working clone): `src/__verify__/` holds the
reviewers' throwaway specs for the findings that were left unfixed.

**Workflow lesson:** every pushed PR gets a Netlify preview at
`deploy-preview-<PR number>--fantasy-arena-game.netlify.app`. Hand the user
that link on push so changes can be tried on the phone BEFORE a merge.

---

## Loading screen (built 2026-12-25, merged 2026-12-26 in PR #82; on every visit and refresh)

The keep's gate under the game's name; the portcullis rises as the menus' and the
units' pictures come in, and the dungeons' follow while the player is in the hub
(NOTES, "Loading screen"). The user asked for four concepts,
then for just this: first boot only, all the files, the title and the keep. The
other three (a torchlit stair, a sword being cast, the Archivist drawing) were
drawn once and not built; the scenes are in `tools/blender-sprites/loading/scenes.py`.
Live on Netlify since 2026-12-26.

---

## Open questions / design notes
- **Balance:** the Druid is intentionally dominant; revisit if it blocks PvP fairness.
- **Arena farming:** Arena pays 40g + a wooden chest on every win (accepted for
  slice 1 — all numbers in `src/meta/economy.ts` if it needs tuning).
- **Economy numbers are straw-men** — first-pass values; tune once floors 6+ give
  the gold curve room to breathe.

---

## Keeping this fresh
Forward-looking only. When something ships, delete it here (git history records it).
Update this file + relevant memories before a context reset so the next session picks up
cleanly.
