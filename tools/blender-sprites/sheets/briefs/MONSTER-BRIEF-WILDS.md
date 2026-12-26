# Monster sprites: the third dungeon (The Wilds)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.

## Where this stands

The Depths and The Bonefields are done and in the game. The Wilds: "untamed hunting grounds where the whole pack
answers to one apex beast." Its rooms are a pine-forest trail, a stream meadow, an autumn palisade camp and a dark
rocky den strewn with bones. Roster: Dire Wolf, Grizzly, Razorback, the boss Dire Alpha, and the rare Apex Beast.

The owner called the Druid's bear and Spirit Wolf "perfect" and approved the Hunter's boar. All three come from one
four-legged rig (`druid_beasts/beast.py` + `variants/*.py`). The Wilds' creatures are built on a copy of it:

| folder (yours, write only there) | units | start from |
|---|---|---|
| `wilds_wolves/` | `dire_wolf`, `dire_alpha` (boss) | `druid_beasts/variants/wolf.py` |
| `wilds_bears/` | `grizzly`, `apex_beast` (rare) | `druid_beasts/variants/summoner_bear.py` |
| `wilds_razorback/` | `razorback` | `druid_beasts/variants/boar.py` |

Your folder already holds `beast.py` (your own copy: you may add opt-in switches to it), `run.sh`, `gif.cjs`. Read
the head of `beast.py` first. `run.sh <id> --quick` draws stills only; a full unit takes about 15 to 40 s. Copy the
starting variant in as `variants/<id>.py` and make it the new creature. `V["cell"]` sets the cell: 80 by default.

**Apart from the Dire Wolf, they must not look like recolours.** The Druid's wolf, the Druid's bear and the Hunter's boar fight in the same
battles, on the player's side. A player must tell them apart at game size, at a glance: another
silhouette (hackles, mane, hump, spines, bulk, ears, tail), another palette, another face, another attitude.

`wilds-hand-drawn.png` (this folder) shows how the game draws them today, beside the Knight and the Ogre at the same
scale: the source for character and colour. The draw functions are `drawDireWolf`, `drawGrizzly`, `drawRazorback`,
`drawDireAlpha`, `drawApexBeast` in `src/assets/sprites.ts`; kits: `src/engine/kits/direAlpha.ts`, `apexBeast.ts`.

## The creatures

- **Dire Wolf** (80 cell). The owner asked for a RECOLOUR of the Spirit Wolf: the same body, size and clips, only the
  colours change. A darker, colder slate-grey pelt (`#5b6470`/`#c7ccd4`), near-black saddle, neutral outline, dull
  amber eyes (NOT green, NOT red: red is the Alpha's).
- **Dire Alpha** (BOSS, 160 cell, anchor (80, 152)). A giant near-black dire wolf, `#3f4550` going to black, blood-red
  eyes `#ef4444`, a great mane of spiked hackles, a scarred muzzle and an old slash across the flank, bone-white
  fangs, heavy paws. 100 to 112 px tall facing s (ear tips), up to 150 px long facing e; keep 3 px clear everywhere.
  It is drawn at battlefield size, so it carries twice the detail: strands and clumps in the mane, toes, claws, a
  wet nose, eyes of 2 to 3 px with a glow pixel (the rig paints one-pixel eyes: add an opt-in for bigger ones). Do not
  just scale up the Dire Wolf. Attack: rears its head and tears down in a savage bite, held, with a shake.
- **Grizzly** (80 cell). A wild brown bear, `#7a5a34`/`#e8d3ad`: silver-tipped shoulder hump (the bear's trademark),
  dished face, small round ears, long pale claws, shaggy belly, an old scar over one eye. About the size of the
  Druid's bear (50 px tall facing s, 68 px long facing e) or a touch heavier. Heavy one-paw swipe.
- **Apex Beast** (rare, 112 cell, anchor (56, 104)). The great predator: a colossal, ancient bear, about 1.4 times the
  Grizzly (about 70 px tall facing s, up to 100 px long). `#6b4a2a`/`#f5e0b8`, amber burning eyes, four parallel old
  claw scars down the chest, a snaggled underbite of great fangs, long bone claws, moss and a broken spear or arrows
  grown into the hump. Attack: a crushing pounce with both forepaws (it stuns): half-rears, slams. Not just a larger
  Grizzly.
- **Razorback** (80 cell). A huge bristling brute, `#5a3f2c`/`#d9c2a3`: a ridge of long PALE bone-coloured quills down
  the spine (the Hunter's boar has a short black ridge), scarred dark hide caked with mud, a massive shoulder, little
  mean eyes, two long curved tusks and one of them broken short. About 10% bigger than the Hunter's boar (44 px tall
  facing s, 59 px long facing e). An upward gore.

All five: melee, walk on legs, no walk_attack. 48 files each, eight real facings, nothing mirrored.

## One extra strip each, for how it enters the battle

The game moves and lifts the picture itself: draw the body in place, the ground point on the anchor, exactly like the
other clips (paws never below the anchor row; in the air the body is simply drawn in its flying pose with its lowest
paw near that row). Same palette, outline, light and size as the unit; the last frame equals that view's still. Put
them in `out/<id>/enter/`. If a pose needs more headroom use a bigger square cell for the strip only, anchor
(cell/2, cell-8), and say so.

- `dire_wolf_e_leap.png` and `dire_wolf_w_leap.png`, 8 frames: 0 crouched low in hiding, head down, eyes ahead; 1 it
  gathers, rump down; 2 launching, forelegs off the ground; 3 rising, stretched; 4 full stretch in the air; 5 coming
  down, forelegs reaching; 6 landed, front low, rump high, absorbing it; 7 the still.
- `dire_alpha_s_howl.png`, 10 frames: 0 the still; 1 head sinks, hackles rise; 2 head swings up; 3 thrown right back,
  muzzle to the sky, jaws open; 4, 5, 6 the howl held (throat and jaw quiver, mane ripples; these three will loop); 7
  the head comes down; 8 a snarl straight at the viewer, all teeth; 9 the still.
- `grizzly_s_rear.png`, 8 frames: 0 it brakes, front low; 1 weight goes back; 2 rising; 3 up on its hind legs; 4, 5
  standing tall, arms spread, roaring (these two will loop); 6 dropping forward; 7 the still.
- `apex_beast_s_wake.png`, 12 frames: 0 asleep, curled down on its belly with its head tucked, so overgrown (moss,
  earth, dead leaves on its back) that it could be a boulder or a mound; 1 the mound swells (a breath); 2 an eye opens,
  burning; 3 the head lifts, earth sliding off; 4 forelegs push up; 5 standing, half the growth gone; 6 it shakes one
  way; 7 the other way, clean now; 8 rears; 9, 10 the roar (will loop); 11 the still.
- `razorback_s_charge.png`, `_e_charge.png`, `_w_charge.png`, 6 frames: 0 to 3 a gallop that loops; 4 skidding to a
  stop, forelegs braced, haunches down; 5 the still.

## Learned on the last two dungeons (check yours for the same before you report)

- Flicker: eyes, scars, teeth, claws, quills and other small marks are decided once per view from the still. Nothing
  appears for a single frame. `beast.py` has `eyes_by_still` and `stamps` for this.
- A limb that vanishes into the body of the same colour during an attack: keep a tone step or a line between them.
- Fur, mane or quills clipping through the head, or the head through the chest, when the neck bends.
- Facing s and n are the hard views for a four-legged beast (it is seen end-on): give them a clear head, shoulders and
  paws and look at them first.
- Dark on dark: the Alpha fights in a dark den. Its outline and rim light must keep it readable on `#2b2c33`.

## Check and report

- `node tools/blender-sprites/sheets/briefs/moncheck.cjs <id> <folder>` must say `problems: none` (any cell size).
- `lineup.png`: `node tools/blender-sprites/sheets/briefs/lineup.cjs <out.png> <still> <still> ...` with your `se`
  still(s) beside the game's `knight_se`, `wolf_se` or `summoner_bear_se` or `boar_se`, and `ogre_se`
  (`public/sprites/pixel/blender/`); for the boss add `abomination_se`.
- `out/<id>/all.gif` (the rig writes it) and one contact sheet of each entrance strip at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, what you decided yourself, honest weak spots, what you could not check.
