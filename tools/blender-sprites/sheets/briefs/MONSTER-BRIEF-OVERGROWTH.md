# Monster sprites: the fourth dungeon (The Overgrowth)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Dryad.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The Depths, The Bonefields and The Wilds are done and in the game. The Overgrowth: "a blighted grove run wild: brambles,
spores, and an ancient heart beating at its center." Roster: Thornbeast, Spore Pod, Dryad, the boss Elder Treant and the
rare Wildheart. `overgrowth-hand-drawn.png` (this folder) shows how the game draws them today beside the Knight and the
Ogre at the same scale: the source for character and colour. The draw functions are `drawThornbeast`, `drawSporePod`,
`drawDryad`, `drawWildheart`, `drawElderTreant` in `src/assets/sprites.ts`; kits: `src/engine/kits/elderTreant.ts`,
`wildheart.ts`. `overgrowth-rooms.png` shows the four rooms they fight in.

| folder (yours, write only there) | unit | a copy of the approved model to start from |
|---|---|---|
| `grove_thornbeast/` | `thornbeast` | `beast.py` + `variants/razorback.py` (the four-legged rig) |
| `grove_pod/` | `spore_pod` | `blob.py` (the slime) |
| `dryad/` | `dryad` | `druid.py` (`skeleton_archer/`, `bonecaller/` are worth reading too) |
| `wildheart/` | `wildheart` (rare) | `ogre.py` |
| `elder_treant/` | `elder_treant` (boss) | `abomination.py` (160 px boss) |

First prove your copy redraws the approved unit exactly (one run, compare the pictures with the game's), then make it
the new creature. The script is already named after your unit; `run.sh` runs it. Use as much of the model as helps: its camera, light, outline,
palette and export steps must stay, the body is yours to build. No body part of the old unit may be left recognisable.

## COLOUR IS THE RISK HERE. Read this twice.

Green creatures on green floors, brown ones on a brown floor. The floors, sampled: moss `#2c3b30`, green-grey stone
`#35463e`, dark planks and pools, and (the boss room) red-brown heartwood `#4b3020`. Every creature must read at a
glance, at 1x, on ALL of them. So: a real light side (cold light from the upper left, two or three tones above the
floor), a near-black outline, and one accent nothing on the floor has. Never a mid green body without a pale edge.
Look at every sheet on `#2c3b30` AND on `#4b3020`, not on grey.
Grim, worn, a little menacing: rot, thorns, old bark, sickly light. Not a cartoon tree, not a cute mushroom.

## The creatures

- **Thornbeast** (80 cell, melee, quick). A low charger made of brambles: thick dark vines wound round a lean, hunched
  beast, so its hide is a weave, not fur. `#3f6b2f` going to near-black green in the gaps, moss dapples, long curved
  thorns `#8fae52` going to bone-pale tips along the back and shoulders, two thorn tusks, a blunt wedge head, burning
  yellow-green eyes `#c6f76a`. 36 to 40 px tall facing s with its thorns, 52 to 56 px long facing e: smaller and leaner
  than the Razorback. It must not look like the Hunter's boar or the Razorback painted green: other head, other back,
  a trailing vine tail. Attack: ducks and rips upward with the tusks, thorns flaring.
- **Spore Pod** (80 cell, melee, barely creeps). A squat, swollen, sick mushroom: a huge sagging cap `#6b7f3a` with
  a lit upper left, pale glowing spore blisters `#d9f99d` (fixed places; they may brighten and dim slowly), torn gills
  under the rim, a fat pale stalk, stubby root feet. In the shadow under the rim two dim eyes and a sagging mouth, only
  on its front, so all eight facings can be told apart. 42 to 46 px tall, cap 38 to 42 px wide. Attack: the cap heaves
  back and slams forward, a small burst of spores at the rim on frames 3 to 5, inside the cell. Death: it bursts and
  collapses into a deflated heap. No arms.
- **Dryad** (80 cell, ranged healer, walks on legs: 56 files, with `walk_attack`). A slender tree spirit, human height
  (49 px to the top of its leaves, facing s), neither clearly man nor woman. Skin of smooth bark, deep leaf green
  `#2f6b4a` with pale birch-like light on it, a gown of bark plates and hanging moss that opens into root feet, a mane of
  pale mint leaves `#bbf7d0`, calm glowing eyes `#eafff0`, long twig fingers. In the RIGHT hand, in all eight facings, a
  glowing white-mint blossom held up at shoulder height; no staff. Not to be confused with the Druid (green robe,
  staff), the Cleric or the Seraph. Attack (also its healing): the blossom is drawn in to the chest, then held out and
  flares on frame 3.
- **Wildheart** (rare, 96 cell, anchor (48, 88), melee, slow). The heart of the grove: a broad, hunched spirit of
  split golden heartwood `#6b5327`, chest cracked open round a burning golden heart `#facc15`, glowing sap running in
  cracks from it to the limbs, thorns on shoulders and forearms, long branch arms ending in twig claws, root legs, a
  crown of golden autumn leaves, white-gold eyes under a heavy brow. 62 to 68 px tall. It must read as a rare thing: the
  brightest creature in the grove. The heart beats in the idle (two sizes, slow, no flicker). Attack: both claws up,
  then raked straight down, held, the heart flaring on frame 3. Death: the light runs out of the cracks, it splits and
  falls apart into a dark husk with two small green buds on it.
- **Elder Treant** (BOSS, 160 cell, anchor (80, 152), melee, ponderous). An ancient walking tree: a thick twisted
  trunk with deep bark furrows, `#5b4327` with ash-grey light so it stands off the brown floor, gnarled root-claw legs,
  two heavy branch arms ending in clawed twigs, a craggy, lopsided, half-dead canopy (dark leaf masses with bare
  antler-like branches sticking out, NOT round balls, not broccoli), hanging moss, shelf fungus, old axe scars. A face
  carved into the bark: heavy brow, deep hollows with burning amber eyes `#fde68a`, a cracked maw. 116 to 124 px tall
  facing s, at most 145 px wide; 3 px clear everywhere. It is drawn at battlefield size, so twice the detail. Attack:
  the right branch arm goes up and back, smashes straight down in front, held, twigs splayed. Walk: roots drag and
  plant, the canopy sways late. Death: the eyes gutter out, it leans, splits and crashes down into a heap of trunk,
  boughs and leaves, all inside the cell.

Eight real facings each, nothing mirrored. 48 files each (56 for the Dryad).

## One extra strip each, for how it enters the battle (the owner picked these)

The game moves the picture and adds earth, dust, cracks and light itself, and the floors differ from room to room: draw
ONLY the body, the ground point on the anchor. Same palette, outline, light and size as the unit; the last frame equals
that view's still. Put them in `out/<id>/enter/` (or `out/enter/`). A bigger square cell for the strip only is fine if
needed, anchor (cell/2, cell-8): say so.

- `thornbeast_s_roll.png`, `_e_roll.png`, `_w_roll.png`, 14 frames. It rolls in as a ball of thorns: 0 to 7 one full
  turn of the tight, spiky ball (about 30 px across, resting on the ground, turning the way it travels: toward the
  viewer for s, to the right for e, to the left for w; the turning must be readable: a tusk, an eye, a pale vine that
  goes round); 8 it slows, the ball cracks open; 9 half unrolled, forelegs out; 10 down on all fours, low, thorns flat;
  11 shakes one way, every thorn flaring out; 12 the other way; 13 the still.
- `spore_pod_s_sprout.png`, 16 frames. 0 a bare bump of cap, 5 px high; 1 a button pushing up; 2, 3 a small thin
  mushroom, 14 then 20 px; 4 to 11 it swells to full size in four gulps, each one a frame too fat and a frame settled;
  12 the whole cap squashed down; 13 sprung up, stretched, blisters bright (the game lets the spore cloud go here); 14
  settling; 15 the still.
- `dryad_s_grow.png`, 14 frames. The owner: it "should sprout out of the ground and grow amazingly fast". Time-lapse
  growth: 0 the green tip of a shoot; 1 a shoot of 12 px; 2 a whip of 34 px with two leaves; 3 taller than the Dryad,
  thin, bent by its own speed; 4 it thickens, bark runs up it in a twist; 5 a slim closed trunk; 6 the trunk has a waist
  and shoulders, arms still wrapped round it; 7 the arms peel off and unfold; 8 the leaves burst open on its head; 9 it
  sways back, leaves flying out wide; 10 upright, eyes shut; 11 eyes open; 12 the blossom opens in its right hand; 13 the
  still.
- `wildheart_s_heart.png`, 18 frames, 96 cell. 0, 1, 2 the golden heart alone in the air at the height of its chest:
  small, big, middle (they will loop as a beat; the game lifts it out of the floor); 3 first slivers of wood curve round
  it like ribs; 4, 5 a trunk grows down and up from it; 6 root legs reach the ground; 7 arms branch out; 8 the head; 9
  the crown of leaves bursts out; 10 the wood closes until only the cracked chest glows; 11 the eyes kindle; 12 arms
  thrown up, everything blazing; 13, 14 held like that (will loop); 15 arms coming down; 16 nearly there; 17 the still.
- `elder_treant_s_weave.png`, 18 frames, 160 cell. Roots have crept over the floor from every side of the room (the game
  draws those) and meet at the anchor: 0 three or four thick root ends arch up and grip each other, 20 px high; 1 more of
  them, coiling, 40 px; 2 a twisting column, 62 px; 3 84 px, strands crossing, dark gaps between them; 4 two bundles
  swing out as arms; 5 the arms reach wide, twig claws spread; 6 the weave tightens, the gaps close into bark; 7 bare
  branches shoot out of the top; 8 leaves burst from them, half a canopy; 9 the full canopy, a bit too big; 10 the face
  sinks into the bark, hollows dark; 11 the eyes light up; 12 it rears back, arms wide; 13, 14, 15 a groaning roar held
  (will loop; maw open, leaves shaking); 16 settling; 17 the still. In frames 0 to 6 roots come into the foot of it from
  all sides, about 40 px to each side of the anchor.
  Report the five colours of your roots, dark to light, as hex: the game's floor roots must match.

## Learned on the last three dungeons (check yours for the same before you report)

- Flicker: eyes, scars, thorns, blisters, leaves and other small marks are decided once per view from the still. Nothing
  appears for a single frame. Leaf masses are the danger here: a canopy must not boil. Move it as whole clumps.
- A limb that vanishes into a body of the same colour: keep a tone step or a line between them. Wood on wood does this
  in every attack.
- Mane, leaves or thorns clipping through the head or an arm.
- Facing s and n are the hard views for a four-legged beast (seen end-on): clear head, shoulders and feet; look there
  first. Facing n of the plant folk: no face, so the shape of the back has to carry it.
- Which way it faces must be clear at 1x in all eight views.
- Bosses fight in front of a dark wall as well as on the floor.

## Check and report

- `node tools/blender-sprites/sheets/briefs/moncheck.cjs <id> <folder>` must say `problems: none` (any cell size).
- `lineup.png`: `node tools/blender-sprites/sheets/briefs/lineup.cjs <out.png> <still> <still> ...` with your `se` still
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Thornbeast: `razorback_se`, `boar_se`;
  Spore Pod: `slime_se`; Dryad: `summoner_se`, `healer_se`; Wildheart: `ogre_se`; boss: `abomination_se`).
- `floors.png`: the eight stills at 2x on `#2c3b30`, `#35463e` and `#4b3020`.
- `out/<id>/all.gif` and one contact sheet of the entrance strip at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, what you decided yourself, honest weak spots, what you could not check.
