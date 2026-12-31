# The gear ladder

Asked for on 2026-12-28, after the keystones: "the rewards need to make more sense now with the difficulty, I want legendaries to be
really rare. How can we balance gear progression now with how the new dungeons work". Built the same day. How it works in the code:
NOTES §4o.

## What was wrong

Levels take 60 hours; gear took 20 to 30. The first Legendary came after about 5 hours, still on Normal, and by hour 22 to 33 all twelve
pieces (four units, three each) were Legendary. Most came out of treasure rooms on Elite and in the keys, the rest out of the forge,
where a Legendary cost 20 Soul Shards and one key run paid 15. Nothing was left to look for after level 99, and Hard and Elite had been
set for bands in Legendary gear.

## Picked by the user

| question | pick |
|---|---|
| How rare | really rare: about 2 at level 99, 6 after 100 hours, a full set after 200 hours or more |
| Where they drop | key bosses only (the Reliquary, 1 of 3 to choose from), the higher the key the better the chance; the forge stays, for far more shards |
| Ordinary rooms | fewer, better: past Normal most pay gold and XP; gear comes from bosses, treasure rooms and the goblin |
| Bad luck | say nothing: no number on the card and no guarantee |

## The ladder

Measured with the game's own reward, shop and forge code: 40 players, 80 % of runs won, half of all gold spent on gear.

| after | worn by the warband | Legendaries of 12 |
|---|---|---|
| 8 h, end of Normal | Epic ★ | 0 |
| 22 h, end of Hard | Epic ★★ | 0 |
| 45 h, end of Elite | Epic ★★★ | 1 (forged) |
| 61 h, level 99 | Epic ★★★ | 2 to 3 |
| 100 h | | 5 to 6 |
| 150 h | | 9 |
| 200 h | | 10 |
| 300 h | | 11 to 12, nearly all ★ |

Half come from key bosses, half from the forge.

## What changed

| | before | now |
|---|---|---|
| Legendary in an Arcane chest / Dragon's Hoard | 10 % / 30 % | never |
| Epic in a Golden / Arcane / Dragon's | 30 / 55 / 55 % | 1 / 3 / 10 % |
| The Reliquary | 1 in 2,000 of any dungeon chest; the month's last quest | a key's boss: 0.4 % at +1, +0.1 for every key, at most 2 % |
| A boss beaten before | a chest in 2 of 5 kills | a chest every time, always with a piece: Silver, Golden, Arcane by mode |
| A room past Normal | nearly always a piece | a piece in 1 of 25 |
| A treasure room past Normal | up to three pieces, up to a Dragon's Hoard | one piece, up to an Arcane chest |
| Forging Epic ★ / ★★ / ★★★ | 400 / 600 / 900 gold | 600 / 1,500 / 4,000 gold |
| Forging Legendary ★ / ★★ / ★★★ | 20 / 30 / 50 shards | 500 / 500 / 750 shards, then 1,000 / 1,000 / 1,500 (the same day, below) |
| Shards for a key | 4 + key | 2 + a third of the key |
| Shards in Arcane / Dragon's / Reliquary | 35 % of 3–6 / 60 % of 6–12 / 250 | 10 % of 1–2 / 20 % of 1–3 / 50 |
| An Epic at Grubbins's | 750 gold | 1,500 gold |
| The month's last quest | the Reliquary | a Dragon's Hoard and 100 shards |

What a player owns already stays.

**Left as it was:** Endless wave 100 still pays a Reliquary, every time.

## Uncommon, the green one (added the same day)

Asked for right after: "I would like to add "green" or "uncommon" gear as well the same Rare items except a step below Rare quality in
stats etc". All 27 pieces have it; the numbers below are mine, to be judged by the user.

| | Uncommon ★ / ★★ / ★★★ | Rare ★ |
|---|---|---|
| main bonus of a weapon or armor | 3 / 4 / 5 % | 6 % |
| second bonus | about a third to four fifths of Rare ★ | |
| fee for two into one | 20 / 40 / 80 gold, the last one makes a Rare ★ | 100 gold |
| fails (since changed, see "The forge and the smith's talents") | never; the last one 5 %, like all Rare work | 5 % |
| melts for | 5 / 10 / 20 gold | 40 gold |

The shop and the smith's gift stay at Rare. Worn for the first hour or two, then it feeds the forge.

## The forge and the smith's talents (the same day)

"Lets take another look at the failing system and get something a little more optimized now with the new commision and uncommon loot".
Measured first: failing hardly mattered, about one failure every two hours, and Starmetal made nearly every Legendary certain. The user's picks:

| | before | now |
|---|---|---|
| fails, Uncommon / Rare / Epic / Legendary work | 0 / 5 / 15 / 30 % | 25 / 30 / 40 / 50 % |
| a failed Legendary | all shards lost | half of them come back |
| one failure in four | destroys a copy | a copy drops one step (never Epic ★★★ or Legendary) |
| Starmetal from a boss | 1 in 100 | 1 in 300 |
| making a Legendary better | 1,000 / 1,500 shards | the same (their question; first ★★ between 100 and 200 hours) |

**The smith learns** ("The smith can gain XP the more you forge also give him a talent tree that can help"): 20 levels, only from merging. XP
1 / 3 / 10 / 100 by the quality being made, double for a failure; level n needs 18 · (n − 1) · n in all, so 6,840 for the last. 19 points
for 27 ranks: about two of three branches. Starting over costs 150 gold. No talent can hand out a Legendary.

| Steady Hand | Soft Landing | Master's Work |
|---|---|---|
| Steady Hand ×5: 2 points less | Save the Scraps ×5: 10 % of the lost fee back | Haggler ×4: 5 % off the gold |
| Old Habits: Uncommon never fails | Soft Hammer ×2: cracks 1 in 6, 1 in 8 | Spare Parts ×2: 5 %, only one copy used |
| Learns From It ×2: 5 points less for every failure in a row | Mend the Crack: a cracked copy back up for the fee | Fine Commission ×2: 5 % come out Rare |
| | **Nothing Cracks** | Masterwork: 5 % go up two steps |
| | | **Legend Maker**: Legendary work 15 points less |

Not picked: Lucky Morning, Second Strike, Perfect Strike, Double Shift. The gates (2, 4 and 6 points in the branch), the XP and the price of
starting over are mine.

Measured with the real forge code (ten players on each road): level 6 after 8 hours, 10 after 22, 13 after 33, 15 after 45, 18 after 60, 20 by
80; full after 48 hours for whoever fails the most. Failures an hour: about 9 at the start, 3 once the green work is behind them. The first
Legendary still comes at 55 to 57 hours on every road, and the gear worn at each hour is the same as before; what grew is the gold
Epic work eats between hours 22 and 61, about 97,000 instead of 27,000.

## Fewer Rares and Epics (the same day)

"Too many rares and epics are still dropping". They were: a Rare every four minutes in every mode. What is in a chest that holds a piece,
before → now:

| chest | Uncommon | Rare | Epic |
|---|---|---|---|
| Wooden | 100 % | | |
| Silver | 60 → 95 % | 40 → 5 % | |
| Golden | 0 → 80 % | 90 → 19 % | 10 → 1 % |
| Arcane | 0 → 60 % | 75 → 37 % | 25 → 3 % |
| Dragon's Hoard | | 50 → 90 % | 50 → 10 % |

An ordinary room past Normal holds a piece in 4 of 100 (was 10), never a green one. Dropped in an hour of play, before → now:

| | Uncommon | Rare | Epic |
|---|---|---|---|
| Normal | 23 → 37 | 16 → 3 | 1.1 → 0.2 |
| Hard | 1 → 12 | 16 → 6 | 3.2 → 0.4 |
| Elite | 1 → 10 | 15 → 7.5 | 4.4 → 0.6 |
| keys | 1 → 7 | 12 → 8 | 4.6 → 0.7 |

The climb hardly moves, because gold sets it (merges, commissions), not drops: Epic ★ on most pieces and Rare ★★ to ★★★ on the rest after
Normal, Epic ★★ after Hard, ★★★ after Elite, first Legendary at 33 h, 2.5 at 61 h, 5.5 at 100 h. Without a single commission it is about
half a step behind until Elite. From the Sealed Vault to the end of Normal, and into Hard, a band wears 1 to 3 points of bonus less than
those dungeons were set for: bosses are won as often, only the last two or three rooms a few times in a hundred less. Not changed.

## Commissions, and what the book tells (the same day)

The user: "change the commission to only green lvl items and only items you have seen before. also change the info on weapons to be only
seen when you find them or unlock that tier of quality", and "hide weapons armor and trinkets you havent found too in the compendium".

The smith now copies any basic piece the player has ever held, at Uncommon ★. The price was 50 gold for an hour (my choice, the same climb
as before), then the user set it: "33 hours is still too soon for legendary what do you think? I think the commision should also be 1000 gold."
Gold is plentiful (a band earns about 12,000 an hour), so it still gets used. Measured with everything else as it is, 20 to 30 runs each:

| price | first Epic | first Legendary | Legendaries at 61 h / 100 h |
|---|---|---|---|
| Rare ★ for 500 (before) | 1.7 h | 33 h | 2.5 / 5.5 |
| Uncommon ★ for 25 | 1.2 h | 33 h | 2.7 / 6.0 |
| 50 | 1.6 h | 33 h | 2.7 / 5.4 |
| 100 | 1.7 h | 33 h | 2.4 / 5.4 |
| **1,000** | 1.7 h | 40 h | 2.6 / 5.6 |

That first one is nearly always forged (29 of 30 runs), before the first key (hour 45), because 500 Soul Shards were together by then. So the
shards decide when it comes. With 1,000 gold commissions and dearer Legendary work (the user picked 1,000 on 2026-12-28, built):

| shards for Legendary ★ / ★★ / ★★★ | first one | off a key boss | at 61 h / 100 h / 200 h |
|---|---|---|---|
| 500 / 500 / 750 (before) | 40 h | 1 in 30 | 2.6 / 5.6 / 10.6 |
| 800 / 800 / 1,200 | 45 h | 1 in 30 | 1.7 / 4.1 / 9.1 |
| **1,000 / 1,000 / 1,500 (now)** | 56 h | 5 in 30 | 1.5 / 3.1 / 8.8 |
| 1,500 / 1,500 / 2,000 | 81 h | 17 in 30 | 0.3 / 2.7 / 7.1 |

## Cheaper commissions, dearer work (2026-12-30)

The user: "Can we reduce the commision to 250gold just increase the forge cost at higher rarity, ask me what values you think are good". Built
with their picks. Gold for making each step, a failure loses it as before:

| | ★ | ★★ | ★★★ |
|---|---|---|---|
| Uncommon | 250 (commission, was 1,000) | 20 | 40 |
| Rare | 100 (was 80) | 250 (was 100) | 500 (was 200) |
| Epic | 1,000 (was 600) | 2,000 (was 1,500) | 5,000 (was 4,000) |
| Legendary, on top of 1,000 / 1,000 / 1,500 shards | 5,000 (was 0) | 7,500 (was 0) | 10,000 (was 0) |

Measured, 30 players each, half their gold going to units:

| | half the band's gear Epic ★★★ | all of it | Legendaries at 61 h / 100 h |
|---|---|---|---|
| before | 37 h | 55 h | 2.4 / 5.4 |
| commission at 250, nothing else | 31 h | 50 h | 2.6 / 5.3 |
| **the user's picks** | 34 h | 55 h | 1.9 / 4.8 |
| Epics at 2,500 / 5,000 / 10,000 instead | never | never | 1.4 / 3.6 |

Then, the same day: "reduce the crystal cost to 100". Every Legendary step takes 100 Soul Shards now (and the gold above); a failure loses 50.
Measured the same way:

| shards for ★ / ★★ / ★★★ | first Legendary | Legendaries at 61 h / 100 h |
|---|---|---|
| 1,000 / 1,000 / 1,500 | 44 h | 1.9 / 4.8 |
| 500 / 500 / 750 | 38 h | 3.2 / 7.2 |
| 300 / 300 / 450 | 37 h | 4.0 / 8.4 |
| **100 / 100 / 100 (now)** | 37 h | 7.5 / 11.6 |

Gold and pairs of Epic ★★★ are the brake from here on, no longer the shards. A bought Starmetal (1,000 shards) saves 50 shards and the gold.

## The dungeons, set again for that gear

`might` (rooms), before → now. Normal changed only in the last two.

| | Normal | Hard | Elite |
|---|---|---|---|
| Depths | 1 | 1.8 → 1.4 | 2.15 → 1.55 |
| Bonefields | 1.1 | 1.65 → 1.25 | 2 → 1.5 |
| Wilds | 1 | 1.4 → 1.25 | 1.65 → 1.25 |
| Overgrowth | 1.15 | 1.7 → 1.35 | 1.9 → 1.45 |
| Sealed Vault | 1.1 | 1.5 → 1.2 | 1.7 → 1.25 |
| Deep Forge | 1 | 1.5 → 1.15 | 1.7 → 1.25 |
| Eclipse Spire | 1.1 | 1.65 → 1.25 | 1.85 → 1.3 |
| Fallen Cathedral | 1.35 → 1.05 | 1.65 → 1.2 | 1.9 → 1.25 |
| Rogue's Den | 1.3 → 1.05 | 1.6 → 1.15 | 1.85 → 1.25 |

Bosses, rares and the mimic were searched again for the same aims as before (a boss about 90 s, a rare about 60). Won by ten bands in the
gear of that stretch, three levels up, nobody taps / well tapped (40 fights each):

| | Hard before | Hard now | Elite before | Elite now |
|---|---|---|---|---|
| bosses | 64 / 85 | 65 / 81 | 37 / 81 | 35 / 76 |
| rares | 61 / 85 | 62 / 84 | 38 / 75 | 36 / 73 |

The keys use Elite's numbers. Rooms / boss with nobody tapping / well tapped, in % (nine dungeons, five bands, 10 fights each):

| all four in | +1 | +5 | +8 | +11 | +15 |
|---|---|---|---|---|---|
| Epic ★★★ | 97 / 53 / 88 | 87 / 32 / 73 | 71 / 33 / 74 | | |
| Legendary ★ | | 99 / 56 / 83 | 97 / 49 / 86 | 76 / 24 / 64 | |
| Legendary ★★★ | | | 100 / 64 / 94 | 97 / 38 / 78 | 61 / 14 / 57 |

So Epic ★★★ carries to about +5, and each step of Legendary gear about three keys further.
