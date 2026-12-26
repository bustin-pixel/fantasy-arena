# Monster sprites: the eighth dungeon (The Fallen Cathedral)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Penitent or Seraphiel.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The first seven dungeons are done. The Fallen Cathedral: "a desecrated sanctum where hymns curdled into heresy; something holy fell
here." `cathedral-hand-drawn.png` (this folder) shows how the game draws them today, by hand, beside the
Knight and the Ogre at the same scale (the left half is what counts). That is the source for character and colour. `cathedral-rooms.png`
shows the four rooms they fight in; the boss always fights in the fourth.

| folder (yours, write only there) | unit | a copy of the approved model to start from | draw function in `src/assets/sprites.ts` |
|---|---|---|---|
| `cathedral_zealot/` | `heretic_zealot` | `cultist/cultist.py`, as `heretic_zealot.py`; `rogues/rogue.py` for running legs and a stab | `drawHereticZealot` |
| `cathedral_chorister/` | `grave_chorister` | `vault_imp/imp.py` (it hovers), as `grave_chorister.py` | `drawGraveChorister` |
| `cathedral_gargoyle/` | `gargoyle` | `vault_imp/imp.py` (it has wings), as `gargoyle.py`; `rune_golem/rune_golem.py` for stone | `drawGargoyle` |
| `cathedral_penitent/` | `penitent` (the rare) | `seraph/seraph.py`, as `penitent.py` | `drawPenitent` (with `angelWing`, `drawHealer`) |
| `cathedral_seraphiel/` | `fallen_seraph` (boss) | `seraph/seraph.py`, as `fallen_seraph.py`; `rune_golem/rune_golem.py` for how a 160 cell is exported | `drawFallenSeraph` |

First prove your copy redraws the approved unit exactly (one run into a scratch folder, compare the pictures with the
game's in `public/sprites/pixel/blender/`), then make it the new creature. Write your own `run.sh` like the one beside the
model. The camera, light, outline, palette and export steps must stay, the body is yours to build. No body part of the old
unit may be left recognisable.

## COLOUR IS THE RISK HERE. Read this twice.

A dim, cold church. The floors, sampled: blue-grey slabs `#202030`, `#303040`, `#304050` in all four rooms, with `#101020` cracks; a wine-red carpet
`#301020` down the middle of room 1; dark green grass `#203030`, `#304030` (room 2); candle-lit brown `#504030` (room 3); a glowing golden crater in the middle of room 4.
Every creature must read at a glance, at 1x, on ALL of them. So: a real light side (light from the upper left, two or three tones above the floor), a
near-black outline, one accent. A grey ghost and a grey gargoyle on a grey floor are the hard cases: the ghost goes PALE, the stone goes WARM. Look at every
sheet on `#202030`, on `#304050`, on `#301020`, on `#304030` AND on `#504030`. Grim, worn, menacing. Not cute, not a cartoon.

## The creatures

- **Heretic Zealot** (80 cell, melee, FAST). A starved fanatic at a dead run, human height (49 px to the top of the hood facing s), neither clearly man nor woman. A short ragged
  hooded robe of dried-wine red `#4c1d24`, lit `#8a2f3a`, bright edge `#c05a5a`, torn off at the knees, thin bare grey legs wrapped in rags, bare feet; a rope belt; on the
  chest in tarnished gold `#f6c453` a circle with a stroke through it (their mark, as in the drawing); in the hood black and two small burning yellow eyes. A long curved
  bone-white knife `#e8e2cf` in the RIGHT hand; the LEFT hand trails a broken chain of three links from the wrist. Must not be mistaken for the `cultist` (tall stiff hood, long robe): this one is low, short-skirted, all legs and elbows.
  Idle: twitches, weight from foot to foot, the knife trembles by one pixel in soft steps. Walk: a low, headlong run, robe flying. Attack: knife up over the right shoulder, a fast
  downward stab, frame 3, ending LEVEL. Death: stumbles, falls on its knees, then on its face, the knife skitters away.
- **Grave Chorister** (80 cell, ranged, it hovers: 48 files, undead). A dead choirboy's shroud still singing: a pale hooded shroud, faded grey-blue `#8b93a7` in the shade, `#c3cce0`, lit
  `#eef3ff`, that hangs from a small round head and frays into nothing below (three or four ragged tips, 6 px off the ground); two round black eyes and a tall black OPEN MOUTH, wide open when it sings; long limp sleeves;
  the right hand carries a stub of yellow candle `#f0c25a` in a little dish with a small flame that burns cold blue `#7db4ff` with a white heart; round the neck the remains of a white choir collar. About 46 px from tips to the top
  of the head. Sad and wrong, not a bedsheet ghost for children: hollow cheeks, a tilted head, the shroud torn. Idle: sways, the mouth opens and closes slowly. Walk (hover): leans, streams behind. Attack: draws itself in, throws the head back, mouth
  as wide as it goes on frame 3 (the game draws the shot). Death: the flame goes out, the shroud drops empty over nothing; an empty shroud with the candle lying beside it.
- **Gargoyle** (80 cell if it fits with 3 px clear, else 96; melee, slow, 48 files). Waking stone, off the roof of this church. It WALKS, crouched, on its hind feet and knuckles, wings half folded on its back: broad slab chest, long heavy arms with stone claws, short bent hind legs, a thin tail with a
  spade end, a flat snarling face with a heavy brow, two short horns, long ears, cold white-blue eyes `#c9d8ff`. Weathered WARM granite: `#57534e`, lit `#8f877c`, bright planes `#c7bda9`, deep `#2b2825`; chipped edges, two deep cracks, a
  little moss `#5f7a4a` in the folds and a white streak down one shoulder. 46 px to the top of the horns crouching, wings folded up to 52 px high and 56 px wide facing s. It is STONE: hard planes, no soft muscle. NOT the Rune Golem (blocks with glowing runes), NOT the Imp. Idle: almost none: it is a
  statue that breathes, the eyes dim and brighten, once a loop the head turns a little. Walk: heavy, one limb at a time, knuckles down, wings rocking. Attack: rears up, wings snap open, the RIGHT claw comes down and across, ending level, frame 3. Death: the eyes go out, cracks run, it falls into
  five or six lumps of stone, a horned head on top.
- **The Penitent** (the rare; healer, ranged, walks: 56 files, with `walk_attack`; 80 cell if it fits, else 96 (say so)). An angel who fell and is sorry. Human height without the wings (50 px to the top of the hood facing s): a long, plain, once white robe, ash-dusted `#cfc6b8`, lit `#f4eee2`,
  shade `#7d7468`, singed black at the hem, a rope belt, a cold blue cross `#9db8ff` on the front panel; a pale hood, the face in its shadow, bowed, eyes closed (two short light lines); over the head a thin COLD BLUE halo `#9db8ff` with
  a gap broken out of it. The wings: big but RUINED, burnt feathers black-brown `#2a211f`, `#4a3a36`, with ember-red `#b4532a` along a few torn edges, half of the feathers gone, hanging low and folded, the tips dragging at the height of the hem. In the RIGHT hand a tall
  bishop's crook of pale wood with a small blue light in the bend. Sorrowful, dignified. NOT the Seraph (white and gold, proud, wings up), NOT the Cleric or the Priest. Idle: a slow breath, the halo's light goes round softly. Walk: slow, leaning on the crook, wings trailing.
  Attack / heal: lifts the crook, the light in the bend flares on frame 3. Death: sinks on its knees, folds the hands, the halo goes out, the wings close over it: a heap of black feathers with the crook beside it.
- **Seraphiel the Forsworn** (BOSS, id `fallen_seraph`, 160 cell, anchor (80,152), `authoredScale 2`, ranged, walks: 56 files, with `walk_attack`). What the Penitent is sorry for, he is proud of. A giant in the ruin of holy armour and vestments: a long robe of ash-violet `#3f3348`, shade `#1b1522`, lit planes
  `#7a6a8c`, pale edge `#b9a8c9`; over it a broad stiff front panel of dirty ivory `#e9dfc8` with a cross in tarnished gold `#e8b04b`; a breastplate and high pointed pauldrons of blackened gold; a hood drawn deep over a face that is only BLACK with two narrow burning
  gold eyes; a wide sash of rope. TWO burned wings, huge: long blade-like feathers, black-violet `#241c2c` with `#4a3d52` planes, glowing ember edges `#c2571f` going to `#f0a040` on the tips of the lowest row, spread half open behind him, ragged. Over the head a broad heavy
  halo of gold, cracked through in two places. In the RIGHT hand a great staff like a bishop's crook as tall as he is, dark gold, a burning gold orb in the bend. 118 to 124 px tall facing s with the halo, wings at most 150 px across, 3 px clear everywhere. From behind the wings and the halo carry him. Twice the detail of the small ones.
  Idle: the wings open and close like a slow breath, embers creep along the feather edges in four or more soft steps. Walk: a slow, upright, terrible stride. Attack: raises the staff, brings it forward, the orb flares on frame 3. Death: the halo breaks in two and falls, the wings
  burn away from the tips, he sinks on his knees and then forward, a dark robe under charred feathers, half a halo leaning on it.

Eight real facings each, nothing mirrored. 48 files each (56 for the Penitent and Seraphiel).

## Extra strips, for how they enter the battle (the owner picked these)

The game moves the picture and adds shadows, light, mist, ropes, dust, sparks and doors itself, and the floors differ from room to room:
draw ONLY what is asked. Same palette, outline, light and size as the unit; the last frame equals the `s` still. Put them in
`out/enter/`. A bigger square cell for a strip is fine where said or needed, anchor (cell/2, cell-8): say so.

- The Zealot: the doors fly open and it storms in, knife high. Three strips of 12 frames, 80 cell: `heretic_zealot_s_run.png`, `heretic_zealot_e_run.png`, `heretic_zealot_w_run.png`. 0 to 5 one loop of a wild sprint in that direction, wilder than its walk, the RIGHT arm with the knife
  held high over its head, mouthless scream (the hood thrown back a little); 6 it brakes, heels dug in, leaning far back, robe flying forward; 7 the same, slid lower; 8 it pitches forward, left hand on the floor; 9 comes up with the knife before its face; 10 nearly; 11 the still of that direction.
- `grave_chorister_s_rise.png`, 16 frames, 80 cell. It floats up through the floor; the floor is a level plane at the anchor row: draw only what is ABOVE it, cut off cleanly there. (The game draws cold mist round the spot.) 0 only the small blue flame, just above the floor; 1 the flame higher, the
  tips of the fingers holding the dish; 2 the hand; 3 the top of the hood beside it; 4 the head down to the eyes, eyes closed; 5 the whole face, mouth shut; 6 the shoulders; 7 the chest; 8 to the waist, the sleeves come free; 9 most of the shroud; 10 all of it, hanging too high, 6 px above its still; 11 the eyes open;
  12, 13 the WAIL: head back, mouth as tall as it goes, sleeves lifted, two shapes that will alternate; 14 sinks; 15 the still.
- The Gargoyle glides in: its winged shadow circles over the floor, then it lands. `gargoyle_shadow.png`: 8 frames, 64 cell, its silhouette from STRAIGHT ABOVE with wings spread, gliding, flat black `#000000`, alpha 255 or 0, middle in the middle of the cell, heading in the order s, se, e, ne, n, nw, w, sw, about 52 px across the wings and squashed to 60 % in height (it lies on the floor).
  `gargoyle_s_land.png`, 14 frames, 112 cell: 0, 1 high in the air coming at the viewer from above, wings spread as wide as they go (up to 100 px), claws forward, two wing shapes; 2 wings thrown back to brake, hind feet first; 3 IMPACT on all fours, body flat, wings up; 4 the same, pressed 2 px lower, head down between
  the shoulders; 5 the wings come down and spread over the floor; 6 the head lifts, eyes blazing; 7 snarls at the viewer; 8 the wings shake off dust, half folded; 9 folded; 10 pushes itself up on its knuckles; 11 a little too high; 12 nearly; 13 the still.
- `penitent_s_fall.png`, 18 frames, 112 cell. It falls from the sky trailing burning feathers (the game draws the trail, the fire and the dust). 0, 1 falling head down and backwards, robe and wings streaming UP, limp, two shapes; 2 it has turned over, feet down, wings flung up; 3 IMPACT on both knees, bent double, hands on the floor, the wings
  crash down to both sides; the crook falls beside it; 4 the same, pressed lower; 5, 6 it stays like that, breathing (two shapes, they alternate); halo out; 7 the right hand gropes for the crook; 8 has it; 9 plants it upright; 10 the head lifts a little; 11 one foot under it; 12 pulls itself up on the crook, shaking; 13 half up; 14 standing, bent; 15 the
  halo lights, thin; 16 nearly; 17 the still.
- `fallen_seraph_s_sink.png`, 18 frames, 192 cell (anchor (96,184)) so the wings can be spread to 184 px. He sinks down from above, slowly (the game moves him). 0 to 3 hanging in the air, upright, feet together and pointing down, arms a little open, staff in the right hand, the wings spread WIDE, a slow beat in four shapes that loop, and everything bathed in GOLD: as if he were still holy:
  robe ivory and gold, feathers gold-white, halo whole and bright; 4 the toes touch the floor; 5 he stands, wings still wide; now the gold goes out from the feet upward: 6 the hem has turned ash-violet; 7 up to the waist; 8 up to the chest, the lower feathers black; 9 the head; 10 the wings black to the tips, embers run along the feather edges;
  11 the halo cracks, its light dirty; 12 the head sinks, all dark; 13 the two gold eyes open; 14 the wings beat once, hard, forward; 15 folding back; 16 nearly; 17 the still.

All of it inside the cell.

## Learned on the last seven dungeons (check yours for the same before you report)

- Flicker: eyes, stars, seams, feathers, holes in a wing and other small marks are decided once per view from the still. Nothing
  appears for a single frame.
- A limb that vanishes into a body of the same colour: keep a tone step or a line between them. Dark on dark does this in every attack.
- Which way it faces must be clear at 1x in all eight views. From behind (n) there is no face: the shape and the marks
  on the back have to carry it.
- Thin things (horns, string, halo, claws) one pixel thinner than you think, but never broken into dots.
- Wings: the far wing one tone darker than the near one; facing e and w one wing is seen whole, the other only as an edge behind it.
- Bosses fight in front of a wall as well as on the floor.

## Check and report

- `node tools/blender-sprites/sheets/briefs/moncheck.cjs <id> <folder>` must say `problems: none` (any cell size).
- `lineup.png`: `node tools/blender-sprites/sheets/briefs/lineup.cjs <out.png> <still> <still> ...` with your `se` still
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Zealot: `cultist_se`, `rogue_se`; Chorister:
  `priest_se`; Gargoyle: `imp_se`, `rune_golem_se`; Penitent: `seraph_se`, `priest_se`; Seraphiel: `seraph_se`, `rune_golem_se`).
- `floors.png`: the eight stills at 2x on `#202030`, `#304050`, `#301020`, `#304030` and `#504030`.
- `out/all.gif` and one contact sheet of the entrance strips at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, what you decided yourself, honest weak spots, what you could not check.
