# The road to level 99: plan (2026-12-27; all five steps built by 2026-12-28, merged in PR #87 on 2026-12-28)

Asked for by the user: rebalance all dungeons, unit levels up to 99, a longer road, bosses and rares that live
long enough to use everything they have, and taps that matter in those fights. Picks were made in three question forms.

## What the user picked

| | pick |
|---|---|
| The climb | about 60 hours for one warband; quick up to 30 as now |
| Dungeons | Normal 1-35, Hard 35-60, Elite 60-85, then keystones +1, +2, +3 ... with a twist, up to 99 and past it; must take new dungeons later |
| Boss length | about 90 s at the right level, rares about 60 s |
| Far too strong | marks on his health bar: he cannot drop below one until he has made that move |
| Grabbed, stunned, trapped | tap the unit fast: a ring fills, 6 to 8 taps and it is out |
| Warned moves | tap a unit and it leaps clear (the other three ideas were not picked: timed tap on the boss, smash the weak spot, tap what flies) |
| Weight of tapping | "mix of A and B", read as: Normal can be won without; it decides close fights on Hard; Elite and keystones need it |
| Where | bosses, rares, the mimic; 2x and 3x drop to 1x while there is something to tap |
| Other units | "XP Stones that can be purchased to give xp and also Double XP stones that give a buff to the lower lvl unit" |
| Level-ups | ability ranks at 20, 40, 60, 80, 99. Talents are for another time ("I want to eventually incorporate unit talents") |
| A lost key | drops one level; a win raises it one, two if nobody died |
| Key twists | more monsters in every room with every + (the user's own, always on), Raging, Bodyguards, Iron Grip, Burning Ground |

## What was measured (scratch copies, no game file changed)

- **Bosses live 16 to 54 s, rares 12 to 36 s** (five warbands at the right level, 50 fights each). A maxed warband
  kills a Normal boss in 12 to 21 s. Most rares do not get through all their moves; the Penitent showed all five in 0 to 17 % of its fights.
- **Fights change with the level, because many amounts never grow.** About 30 heals, shields, ability hits and
  poisons are fixed numbers (the Cleric heals 32 at level 1 and at level 30). Same Dire Alpha, equal levels, Cleric warband:
  33 % won at 5, 28 % at 30, 3 % at 60, 0 % at 95 with only heals and hits growing.
- **The Berserker never grows.** His damage is set back to 14 every tick, so neither his level nor his weapon counts
  (level 30 with a legendary blade: 41 when placed, 14 in the fight). The Druid's bear is fixed at 26 the same way.
  This was fixed in the audit of 2026-12-22, which the user had undone; it came back with step 1 on their yes.
- **With every one of those growing, a fight stays the same:** 65 / 85 / 88 / 80 % at 5 / 30 / 60 / 95 for the same warband.
- **Health for 90 s** (first values, to be measured again after step 1): Bloater x3.5, Abomination x3, Dire Alpha x3.2,
  Elder Treant x2, Rune Golem x2, Forge Golem x3.5, Eclipse Warden x4, Seraphiel x2.5 to 3.3, Bandit King x2.3 on Normal
  (his guards and bottle upset the search on Hard and Elite: do him by hand). Rares x1.5 to x4 for 60 s.
  Blows then have to come down on Normal (x0.25 to x0.9) and may go up on Elite (up to x1.6).

## The numbers

### Growth
- Levels 1 to 30 stay exactly as they are. From 30 on every level gives 2 % more health and 2 % more damage, on top of
  each other, so a lead of five levels is worth the same 10 % at 40 and at 90, and fights do not get longer.
  Knight: 200 health and 18 damage at 1, 490 / 34 at 30, about 890 / 61 at 60, about 1,920 / 132 at 99.
- Every fixed amount grows with whoever uses it. This includes the Berserker and the bear.
- Ability ranks at 20, 40, 60, 80, 99: each 8 % stronger and ready 3 % sooner. A unit without an active ability gets
  it on its passive. The info panel shows the next one.

### XP
- Up to 30 the ladder is unchanged (50 x level), so nobody's level moves. After that `50 x level x (1 + 0.03 x (level - 30))`: 508,800 in all.
- What a room pays goes by the monsters' level instead of the mode: today's pay x (1 + (level - 1) / 20).
- With about 9 minutes a run and a fifth of the time lost in defeats: 30 after 6 h, 50 after 14, 75 after 34, 99 after 61.

### Dungeon levels (monsters; boss and rare one higher)

| | Depths | Bonefields | Wilds | Overgrowth | Sealed Vault | Deep Forge | Eclipse Spire | Cathedral, Rogue's Den |
|---|---|---|---|---|---|---|---|---|
| Normal | 1 | 5 | 10 | 14 | 18 | 23 | 28 | 34 |
| Hard | 35 | 38 | 41 | 44 | 47 | 50 | 54 | 59 |
| Elite | 60 | 63 | 66 | 69 | 72 | 75 | 79 | 84 |

- **New dungeons:** the three numbers are written on the dungeon itself instead of worked out from its place in the
  chain. A new one takes any numbers: between two, beside one, or after the last. No other dungeon, level or save
  moves. It joins the keystones at once, and its own key starts at half your highest.
- Everything cleared stays cleared. Somebody at 30 who has Hard and Elite open keeps them open, but they are 35 to 85
  now: the card's "Recommended" says so.

- **Strength (`might`, added while building step 1):** in legendary gear Hard and Elite were won 100 % at equal levels.
  So each dungeon has a number a mode for the health and blows of everything in it, measured so that a band three
  levels over the monsters wins 93 % of the rooms from the second to the seventh:

| | Depths | Bonefields | Wilds | Overgrowth | Sealed Vault | Deep Forge | Eclipse Spire | Cathedral | Rogue's Den |
|---|---|---|---|---|---|---|---|---|---|
| Normal | 1 | 1.1 | 1 | 1.15 | 1.1 | 1 | 1.1 | 1.35 | 1.3 |
| Hard | 1.8 | 1.65 | 1.4 | 1.7 | 1.5 | 1.5 | 1.65 | 1.65 | 1.6 |
| Elite | 2.15 | 2 | 1.65 | 1.9 | 1.7 | 1.7 | 1.85 | 1.9 | 1.85 |

  Past the Depths a run also gets harder from floor to floor half as steeply as before. "Recommended" on the map is
  three levels over the monsters. For a new dungeon `mightSweep.test.ts` finds the numbers in a minute or two.

### Bosses and rares
- A mark on the health bar for every move he has in that mode. He stops at a mark until that move has been made.
- Aim at the right level, without a single tap: Normal 85 % won, Hard 60 %, Elite 35 %. With good tapping: Hard about 85 %, Elite about 75 %.
- One table with health and blows per boss and mode, like `LIFE` for the rares.
- **On Normal his Hard move joins in under half his health** (the user, 2026-12-27: "you can add the hard ability to normal
  we can make more later"): most bosses had one big move there, and 90 s of one move would drag. New moves that set Hard
  apart again are for later. Built with the bosses in step 3.

### Taps
- **Break free:** jaws, hook, belly, cage, hostage, grave hands, the Lich's snare, Time Stop, chains, roots, the mimic's tongue
  and mouth, any stun of a second or more. A ring round the unit, 8 taps. Untouched it lasts about twice as long as now.
- **Leap clear:** tap a unit in marked floor and it jumps out. They still walk out alone, but notice later: 0.5 s on
  Normal (as now), 0.9 s on Hard, 1.3 s on Elite and keys.
- A tap on a unit with nothing to do for it opens its card, as now. The place to hit is at least a finger wide on a phone.
- Taps are inputs of the engine with their tick, like the Commander's spell: same seed and same taps, same fight.
- Checked with a player that never taps and one that taps after 0.35 s, phone and computer.

### XP Stones, at Grubbins's, always in stock

| | gives | gold |
|---|---|---|
| Small XP Stone | 1,000 XP | 250 |
| Large XP Stone | 5,000 XP | 1,200 |
| Great XP Stone | 20,000 XP | 4,500 |
| Double XP Stone | double XP in the next 10 rooms won | 200 (planned: 500) |

Used on a unit in its info panel. They stop five levels below your highest unit, so they bring others up and never
carry the front one. From 1 to 60: about 27,000 gold.

Measured 2026-12-28, over whole runs with a fifth of them lost: an hour pays about 2,000-5,400 XP and 5,000 gold on Normal,
5,500-7,900 XP and 11,000 gold on Hard, 8,000-10,400 XP and 19,000 gold on Elite. So a Great Stone is the XP of four to ten
hours on Normal for one hour's gold, and of two hours on Elite for a quarter of an hour's: those three prices stayed. Ten
rooms of double XP are worth about 600 XP extra in the Depths, 850 in the Wilds, 1,550 in the Den, 1,600-2,300 on Hard and
2,300-3,000 on Elite. For 500 gold Small Stones would beat that all through Normal, so it costs 200.

Double XP counts dungeon rooms won in a fight (no treasure rooms, Arena, Endless or losses). It keeps to the stones' limit,
and a win with nothing extra to give uses no room up. The Commander is not doubled.

### Keystones
- Open for a dungeon once its Elite is cleared. One key per dungeon. +1 is level 85, every further + two levels: +8 is 99, and it goes on.
- Every + also brings 5 % more monsters in every room (up to double at +20), at most nine at a time, for phones' sake.
- One twist from +2, a second from +5, shown before you go in: Raging (under a third of his health half again as fast),
  Bodyguards (two big ones shield him until they fall), Iron Grip (12 taps instead of 8, and more pain), Burning Ground (the dead leave fire).
- Better chests and more shards the higher the key.

### What else it touches
- Endless: its monsters follow the warband's level, as the Arena's already do, or a level 99 band would walk through it.
- The Commander stays at 20. Save went to version 22 with the stones; the keys needed no new one. Items are percentages and grow by themselves.

## Order of building, each step playable
1. Growth: every fixed amount, 99, XP, ability ranks, dungeon levels, the rooms tuned again, Endless. **Built 2026-12-27.**
2. Taps, tried on one boss first (the Dire Alpha: he grabs, and marks the floor), then on everybody. **Built 2026-12-27**: the
   Dire Alpha and the mimic first ("Yes, feels right"), then the other eight bosses and the nine rares. Where step 3 starts from, %
   won by ten bands at +3 levels, before the taps / nobody taps / well tapped (aim for bosses, without and with: Normal 85, Hard 60
   and 85, Elite 35 and 75). The mimic: 97 / 97 / 100, 81 / 75 / 97, 71 / 64 / 96.

   | | Normal | Hard | Elite |
   |---|---|---|---|
   | Bloater | 99 / 100 / 100 | 92 / 70 / 96 | 66 / 21 / 96 |
   | Abomination | 99 / 99 / 99 | 90 / 76 / 95 | 64 / 47 / 83 |
   | Dire Alpha (had his taps first) | – / 71 / 74 | – / 68 / 89 | – / 15 / 74 |
   | Elder Treant | 78 / 81 / 93 | 77 / 81 / 94 | 74 / 75 / 88 |
   | Rune Golem | 100 / 100 / 100 | 99 / 95 / 100 | 98 / 11 / 100 |
   | Forge Golem | 100 / 100 / 100 | 99 / 95 / 100 | 98 / 40 / 100 |
   | Eclipse Warden | 92 / 86 / 93 | 52 / 48 / 64 | 51 / 42 / 53 |
   | Seraphiel | 70 / 73 / 89 | 88 / 80 / 95 | 83 / 49 / 90 |
   | Bandit King | 59 / 60 / 69 | 76 / 70 / 90 | 69 / 58 / 78 |
   | Slime | 100 / 100 / 100 | 78 / 58 / 96 | 40 / 36 / 78 |
   | Lich | 93 / 93 / 98 | 95 / 74 / 94 | 71 / 41 / 78 |
   | Apex Beast | 100 / 100 / 100 | 100 / 100 / 100 | 99 / 91 / 99 |
   | Wildheart | 97 / 96 / 98 | 81 / 75 / 81 | 68 / 59 / 81 |
   | Archmage | 96 / 98 / 99 | 100 / 96 / 100 | 98 / 91 / 99 |
   | Automaton | 99 / 100 / 100 | 100 / 100 / 100 | 96 / 98 / 100 |
   | Herald | 98 / 98 / 98 | 80 / 65 / 87 | 80 / 51 / 81 |
   | Penitent | 63 / 60 / 60 | 91 / 90 / 93 | 82 / 83 / 88 |
   | Silencer | 62 / 63 / 63 | 87 / 85 / 91 | 68 / 60 / 74 |

3. Bosses and rares: marks, health, blows, one by one. (Their strength, and that of the rooms on Hard and Elite, was set again the same day for lesser gear: `docs/gear-ladder.md`.) **Built 2026-12-28** ("Start step 3"): `src/engine/BossStrength.ts`,
   NOTES §4m "Marks and strength". % won by the same ten bands at +3 levels, nobody taps / well tapped (70 fights each), and how
   long a won fight lasts (the middle one, nobody tapping):

   | | Normal | Hard | Elite |
   |---|---|---|---|
   | Bloater | 91 / 94, 76 s | 59 / 93, 84 s | 40 / 99, 88 s |
   | Abomination | 89 / 90, 88 s | 61 / 87, 88 s | 33 / 76, 87 s |
   | Dire Alpha | 81 / 83, 89 s | 63 / 74, 89 s | 27 / 74, 88 s |
   | Elder Treant | 86 / 93, 89 s | 61 / 80, 91 s | 53 / 64, 94 s |
   | Rune Golem | 87 / 90, 90 s | 84 / 91, 87 s | 36 / 100, 96 s |
   | Forge Golem | 83 / 91, 89 s | 59 / 97, 87 s | 37 / 99, 87 s |
   | Eclipse Warden | 86 / 91, 90 s | 64 / 80, 84 s | 34 / 70, 89 s |
   | Seraphiel | 83 / 84, 94 s | 53 / 86, 87 s | 34 / 81, 89 s |
   | Bandit King | 87 / 90, 93 s | 71 / 76, 86 s | 41 / 63, 94 s |
   | Slime | 100 / 100, 48 s | 61 / 91, 56 s | 37 / 73, 49 s |
   | Lich | 81 / 93, 61 s | 59 / 90, 60 s | 44 / 83, 58 s |
   | Apex Beast | 89 / 91, 60 s | 63 / 89, 61 s | 37 / 90, 67 s |
   | Wildheart | 80 / 89, 63 s | 51 / 76, 62 s | 34 / 64, 58 s |
   | Archmage | 84 / 90, 57 s | 66 / 86, 55 s | 41 / 86, 53 s |
   | Automaton | 84 / 94, 59 s | 60 / 97, 64 s | 34 / 90, 60 s |
   | Herald | 80 / 84, 58 s | 60 / 86, 62 s | 34 / 73, 63 s |
   | Penitent | 76 / 70, 59 s | 66 / 74, 58 s | 36 / 64, 58 s |
   | Silencer | 87 / 86, 58 s | 64 / 76, 59 s | 46 / 56, 61 s |
   | Mimic (Bonefields) | 97 / 100, 30 s | 69 / 92, 45 s | 48 / 87, 46 s |

   On average bosses 86 / 90, 64 / 85, 37 / 81 and rares 85 / 89, 61 / 85, 38 / 75. The averages hide the bands: a long fight
   favours one with a tank and a healer, and on Elite bands without a healer mostly lose. Tapping helps least against the
   Elder Treant, the Bandit King and the Silencer on Elite, and not at all against the Penitent on Normal. A few fights a hundred
   run into the room's 5:00 (Penitent, Wildheart, Automaton): a longer clock did not win them, so it stayed.
4. XP Stones. **Built 2026-12-28.** Sold in a section of their own between the shelf and the vault; used on a unit's page, in the
   Collection or (on a computer) at the fire, where they count from the next room on.
5. Keystones. (What they pay and how hard they are in which gear is out of date here: `docs/gear-ladder.md`.) **Built 2026-12-28** ("Start step 5"): `src/data/keys.ts`, `src/engine/Twists.ts`, NOTES §4m "Keystones". % of single
   boss fights won by five bands with full Legendary gear, +3 levels up to 99 (20 fights each), nobody taps / well tapped:

   | | +1 (85) | +5 (93) | +8 (99) | +11 (105) |
   |---|---|---|---|---|
   | Bloater | 80 / 100 | 40 / 100 | 40 / 100 | 5 / 85 |
   | Abomination | 65 / 85 | 45 / 60 | 45 / 65 | 15 / 40 |
   | Dire Alpha | 65 / 100 | 45 / 95 | 35 / 85 | 5 / 25 |
   | Elder Treant | 85 / 85 | 70 / 65 | 60 / 65 | 25 / 50 |
   | Rune Golem | 55 / 100 | 30 / 100 | 40 / 100 | 15 / 75 |
   | Forge Golem | 75 / 100 | 75 / 100 | 30 / 100 | 10 / 50 |
   | Eclipse Warden | 50 / 80 | 30 / 65 | 35 / 60 | 20 / 25 |
   | Seraphiel | 30 / 85 | 25 / 75 | 20 / 65 | 5 / 30 |
   | Bandit King | 75 / 85 | 30 / 50 | 40 / 45 | 5 / 5 |
   | all | 64 / 91 | 43 / 79 | 38 / 76 | 12 / 43 |

   Rooms are won nearly always up to +5, about 80 % at +8 and 40 % at +11. A won run pays about 7 shards at +1, 15 at +5, 18 at +8
   (Elite: 1), and a Legendary piece in 1 of 8 runs up to +4, in 2 of 5 from +5 on (Elite: 1 in 20).

   Settled while building, not among the picks: the boss at a key always pays an Arcane chest (a Dragon's Hoard from +5) and
   4 + key shards; walking out counts as lost, after a question, but not at +1 or before the first fight; two up means nobody
   fell in the whole run; eight at once from +5, nine from +10; twists are fixed for a dungeon and a key, no weekly change; Iron
   Grip only where the boss takes hold of somebody (Bonefields, Wilds, Overgrowth, Rogue's Den).
