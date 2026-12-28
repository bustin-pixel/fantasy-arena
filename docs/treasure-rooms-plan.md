# Plan: the mimic, the treasure goblin, and a quicker way to the boss

Asked for on 2026-12-27; every pick below is the user's (question forms, same day). **Built the same day, all three parts**
("built it all") and merged in PR #86. How it works: NOTES §4o. Measured at the end: the mimic is beaten 95 of 100 times on Normal, 89
on Hard and 83 on Elite by twelve different warbands with fitting gear (those with a single tank lose most, on Elite most
of all); the goblin is caught about 61 times in 100, from 1 in 4 to nearly always depending on who is after him.
Their words: "adding a mimic chest for the treasure rooms, have it more likely to be a mimic the more you pick the
treasure room, also add a treasure goblin maybe he comes and steals the treasure. Also let's make it so the more times
you enter hard mode the faster you can get to the boss room."

## What was picked

| | pick |
|---|---|
| Boss sooner | the ominous paths of the current run, not the Hard difficulty |
| Mimic odds | grow inside one run, start over with the next |
| Spotting it | "No sign at all" |
| Prize for beating it | "nothing" |
| Its moves, every mode | Tongue Lash, Snap Shut, Coin Spit; "I want the mimic to stand up with long grotesque arms and legs" |
| One more on Hard (and Elite) | Spider Crawl |
| One more on Elite | Too Many Arms |
| Goblin's way in | sits in a chest you open |
| The theft | the warband chases him by itself |
| How often | "Rare: 1 in 10"; the sack holds a lot more to make up for it |
| Extra ideas taken | Goblin's hideout ("would you make a new path to select maybe with a map icon? dotted lines with an X"); You feel it getting close |
| His looks | Grubbins's cousin: skinny, ragged, masked, patched sack bigger than he is |

Offered and NOT picked (do not build): for the mimic Which One?, Bait, Baby mimics, Long Arms, The Room Bites, Plays Dead
and Stolen Shape; leaving chests shut, the goblin grabbing the mimic, stolen goods at Grubbins's,
the boss's own door, a richer boss chest.

## Part 1: hard paths bring the boss nearer

- Each ominous path taken moves this run's boss one floor nearer; never before floor 4, never onto the floor just entered.
- Count by the SIGN taken (`OmenArrow.omen`), not by what was behind it: a rare can hide behind an ominous sign, and that
  path must count too, or the player sees a hard path that did nothing.
- `DungeonRun` gets the new boss floor when a path is chosen (`App.onContinueDeeper` needs the sign as well as the kind).
- Simulated, 60,000 runs: always hard 6.5 -> 4.9; always treasure 6.5 -> 6.1; random 6.5 -> 5.8.
- Cost to the player: fewer floors, so fewer chests and less XP; hard floors already give a chest one step better. A
  boss met a floor sooner has about 6 % less health and 4 % less damage.
- **You feel it getting close**: two floors away, claw marks in the room; one floor away, more of them and the boss's own
  growl, muffled, from behind the gate. Uses each boss's existing voice. No flashes, no low buzz.

## Part 2: the mimic

- One mimic is the end of it: that run offers no more treasure rooms ("once you get a mimic your run should stop producing
  treasure rooms", 2026-12-27). Fights with a better chest behind the treasure sign stay.
- Chance per treasure ROOM in a run: 20 %, 40 %, 60 %, then 80 %. Always choosing treasure: a mimic in about 1 run in 4.
- One of the three chests; which one is seeded. It looks exactly like the others until tapped: then it bites.
- A player's first ever treasure room is always honest (the guides teach the signs there).
- The fight happens in the same room with the whole warband. No prize; the other chests can be opened afterwards. A loss ends the run as usual; what was opened is kept.
- Its moves, every one announced first (since 2026-12-27 nothing holds it, no stun stops one):

  | mode | move | what happens |
  |---|---|---|
  | every | Tongue Lash | a marked line, then the tongue wraps round the farthest unit and drags it into the teeth |
  | every | Snap Shut | lid down, hardly takes damage; then it bursts open and bites all round it, and takes extra damage while it gapes |
  | every | Coin Spit | a marked fan of sharp coins |
  | Hard, Elite | Spider Crawl | on all fours, limbs bent the wrong way, it scuttles round the edge of the room (half damage while it runs), a mark on the weakest unit, then it pounces from behind |
  | Elite | Too Many Arms | four more arms come out from behind it and grab up to four units. One after another is lifted to its mouth, chomped once and spat out, until all have been or enough damage (11 % of its life) or a stun makes it let go |

- Too Many Arms can hold the whole warband (four on the field), so whoever is held must still be able to hit the arm that
  holds them. Otherwise nobody could make it let go.
- Strength: about one ordinary floor's fight, as a single monster. Aim: a decent warband wins 9 times in 10 on Normal, a
  well-geared one about 9 in 10 on Hard and 8 in 10 on Elite.
- Drawing: the chest's lid is its mouth; it heaves itself up on long, thin, wrong-jointed arms and legs, taller than a
  man, smaller than the rares. Four suits, because it must match the room's chests: silver, gold, arcane, dragon.
  Eight facings: stand up, idle, walk, bite, tongue, shut, spit, crawl, pounce, the extra arms, death (falls back into a
  broken chest, shown in full).
- Engine: a treasure room does not run the simulation today (`MatchController.isTreasureRoom`), and the warband's places
  belong to the chest scene. Waking the mimic has to hand those places over and start the fight. The trickiest piece.
- Loot is granted for all three chests on entry today; it has to be granted chest by chest as each is opened.

## Part 3: the goblin and his hideout

- 1 in 10 treasure rooms, never one with a mimic, never the first ever. He sits in the best chest of the room.
- He freezes, grins, hops out with that chest's loot and runs zigzag for a side way out; he never fights. The warband
  chases by itself. Caught: the loot, plus his sack (one chest two steps better than the best in the room), plus a map.
  Escaped: that one chest is gone. Nothing the player already owns is ever taken.
- Aim: caught about 6 times in 10; no kind of warband should be hopeless (measure slow, melee-only and ranged ones).
- **The map**: catching him always drops it (he is so rare that "may drop" would mean almost never). At the next choice
  one of the three ways out carries a new sign: a scrap of map, a dotted line, a red X. If the boss would have been next,
  the boss waits one floor longer.
- **The hideout**: one new room for phone and computer, a den heaped with stolen goods. No fight and no mimic: three
  chests, each one step better than a treasure room's.
- How rare: always choosing treasure, he turns up in about 1 run in 14; choosing at random, about 1 in 39. The hideout is
  rarer still. One number to change (1 in 5 would be about 1 run in 7).

## Checks for each part

Same seed, same result; plain floors and today's treasure rooms unchanged when neither shows up; win tests for the mimic
in all three modes, single-tank warbands included; catch rate of the goblin; real plays at phone and computer size;
types, build, all tests. Look at the pictures in all eight views before showing them.

## Not in the plan unless asked

Compendium pages, quests, a guide card, or a playable mimic.
