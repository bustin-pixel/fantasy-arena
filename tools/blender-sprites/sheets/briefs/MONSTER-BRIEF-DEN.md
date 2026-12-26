# Monster sprites: the ninth and last dungeon (The Rogue's Den)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Knife Thrower.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The first eight dungeons are done. The Rogue's Den: "a lantern-lit warren of cutthroats and coin; the guild does not welcome
guests." `den-hand-drawn.png` (this folder) shows how the game draws them today, by hand, beside the
Knight and the Ogre at the same scale (the left half is what counts). That is the source for character and colour. `den-rooms.png`
shows the four rooms they fight in; the boss always fights in the fourth, his hall with the red carpet.

| folder (yours, write only there) | unit | a copy of the approved model to start from | draw function in `src/assets/sprites.ts` |
|---|---|---|---|
| `den_cutpurse/` | `cutpurse` | `rogues/rogue.py`, as `cutpurse.py` | `drawCutpurse` |
| `den_thrower/` | `knife_thrower` | `rogues/rogue.py`, as `knife_thrower.py` | `drawKnifeThrower` |
| `den_bruiser/` | `den_bruiser` | `ogre/ogre.py`, as `den_bruiser.py` | `drawDenBruiser` |
| `den_silencer/` | `silencer` (the rare) | `rogues/rogue.py`, as `silencer.py` | `drawSilencer` |
| `den_guard/` | `den_guard` (not a unit: a bandit who only walks through two entrances) | `rogues/rogue.py`, as `den_guard.py` | none |
| `den_king/` | `bandit_king` (boss) | `bloater/bloater.py` (huge man), as `bandit_king.py`; `ogre/ogre.py`, `rune_golem/rune_golem.py` | `drawBanditKing` |

First prove your copy redraws the approved unit exactly (one run into a scratch folder, compare the pictures with the
game's in `public/sprites/pixel/blender/`), then make it the new creature. Write your own `run.sh` like the one beside the
model. The camera, light, outline, palette and export steps must stay, the body is yours to build. No body part of the old
unit may be left recognisable.

## COLOUR IS THE RISK HERE. Read this twice.

Brown and black people on brown and black floors by lantern light. The floors, sampled: trodden earth `#404030` over dark stone `#302020`, `#202020` (room 1); brown boards `#403020`, `#503020` with a lamp-lit
`#805020` (room 2); grey cobbles `#303030`, `#404040` with lit `#705040` (room 3); violet-black slabs `#201030`, `#202030` with a crimson carpet `#702030` (room 4, the boss). Every creature must read at a glance, at 1x, on ALL of
them. So: a real light side (light from the upper left, two or three tones above the floor), a near-black outline, one strong accent. Skin helps: show it. Black cloth gets a cold blue-grey light side, never plain black. Look at every
sheet on `#404030`, on `#503020`, on `#805020`, on `#404040`, on `#201030` AND on `#702030`. Grim, dirty, dangerous. Not cute, not a cartoon.

They must also not be mistaken for the player's own thieves: `rogue`, `outlaw`, `assassin`, `trickster` (deep hoods, long coats, two daggers).

## The creatures

- **Cutpurse** (80 cell, melee, the fastest). A small wiry street thief, a head shorter than the rest: 42 px facing s. No hood: a head of messy dark hair under a tied bandana, a black eye mask with two bright eyes, a grin; a patched jerkin of dusk violet-grey `#3b3347` lit to `#7a6c92` with ochre patches, rolled sleeves, bare forearms, knee
  breeches, bare shins, soft shoes; a long ragged rust-red scarf `#c2502e` streaming behind; a bulging loot sack of tan leather `#a9773f` slung on the back with a glint of coins `#d4a017`; one short bright shiv in the RIGHT hand. Idle: bouncing on the toes, looks over the shoulder once a loop. Walk: a bent, scurrying
  run, sack bouncing. Attack: two quick jabs in one clip, the second one, on frame 3, reaches furthest, level. Death: trips, falls over the sack, coins roll; the corpse beside a burst sack with a few coins.
- **Knife Thrower** (80 cell, ranged, walks: 56 files, with `walk_attack`). A lean circus killer, 49 px, tight oiled leather of blue-black `#2c333d` lit to `#66758a`, a flat black cap, the lower face behind a RED mask `#c8332b` whose two tails flutter at the nape; pale skin round the eyes; a bandolier of six bright knives across the chest with venom-lime `#84cc16` tips; long
  thin legs, high boots; bare fingers. A knife always in the RIGHT hand, held by the blade, ready. Idle: rolls the knife over the fingers in four or more soft steps. Walk: light, sideways-ish, on the balls of the feet. Attack: arm back past the ear, throws straight ahead on frame 3 (the game draws the knife: the hand is EMPTY from frame 3), then
  the hand takes the next one from the bandolier. Death: spins, drops on one hip, slumps; cap off.
- **Den Bruiser** (80 cell, melee, slow). The guild's muscle: a huge bald man, 58 px tall, much broader than the Knight, no weapon. Bare arms like hams, tattooed bands on the upper arms, a scarred brown hide vest `#5b4632` lit `#93714c` open over a hairy chest, a necklace of teeth, a wide belt with a brass plate `#c98a3d`, brass
  knuckles on both fists, dark trousers, iron-toed boots; a broken nose, a scar over one eye (fixed place!), a black beard stubble. Skin `#b98058` lit `#e4b184`, shade `#7a4a35`: the skin carries him on these floors. He must read as a MAN, not as the Ogre (green, belly, club). Idle: fists up low, shoulders rolling, breathing. Walk: rolling
  heavy gait, arms out from the body. Attack: a big RIGHT hook that ends straight ahead, level, frame 3. Death: takes it on the chin, stands a moment, falls backwards like a tree.
- **The Silencer** (the rare; melee, very fast; 80 cell). The guild's executioner. 54 px tall facing s, a long narrow figure in a black cloak `#1c1a22` with a cold light side `#565468`, `#8b89a3` on the edges; a high-pointed deep hood and in it a featureless BLACK MASK, smooth, with only two thin slanted RED slits; a single red thread
  `#ef4444` stitched across the mask where the mouth would be. Two long straight narrow blades, dark steel with a RED glowing edge `#ff3b30`/`#b91c1c`, one in each hand, held low and outward, points down. A thin red cord as belt. Utterly still, a shape cut out of the night. NOT the Assassin (hooded, short daggers), NOT the Shadow Wraith. Idle: nothing
  moves but the hem of the cloak and, slowly, the light along the blades. Walk: glides with long low steps, blades trailing behind. Attack: both blades cross in front, right over left, ending level, frame 3. Death: falls on its knees, the mask cracks, folds forward, the cloak over it; two blades on the floor, their red gone out.
- **The guard** (`den_guard`, 80 cell). A plain hired bandit, human height 49 px, the sort you forget: a sleeveless leather jerkin `#6b4a30` lit `#a87a4c`, a dull green shirt `#4d5a3a`, a leather cap, a dirty yellow-brown neckerchief over the mouth, a short club at the belt, empty hands. He must look different from all the others. ONLY these, all 8 frames of 80 unless said: `den_guard_s_walk.png`,
  `den_guard_n_walk.png`, `den_guard_e_walk.png`, `den_guard_w_walk.png` (the same walk, eight frames, a loop); `den_guard_s.png`, `den_guard_e.png`, `den_guard_w.png` (one frame each: standing at attention, hands at the belt); `den_guard_s_fall.png`: 0 stops in his step; 1 jerks upright, eyes wide; 2 the same, held; 3 the knees go; 4 on his knees; 5 tips forward; 6 lands on his
  face; 7 lies there, flat, face down, about 40 px long (this one stays on the floor for a while). No blood. Put them in `den_guard/out/enter/`.
- **The Bandit King** (BOSS, 160 cell, anchor (80,152), `authoredScale 2`, melee, 48 files). The owner: "he should be MASSIVE". A mountain of a man in stolen finery: shoulders like a door, a big hard belly, 120 to 126 px tall facing s with the crown, up to 135 px broad, 3 px clear everywhere (the sabre too). A coat of wine-stained leather `#4a2c3a`, shade `#24131c`, lit `#8a5468`, bright edge `#c08a9a`, with a
  matted fur collar, open over a bare scarred chest hung with gold: two chains, a medallion; a belt with a buckle like a plate, a fat purse, a bracer of gold on the left arm, rings; dark trousers, turned-down boots; a bull neck, small mean eyes under a heavy brow, the lower face behind a RED mask `#c8332b` with two tails; on the bald head a GOLD CROWN `#e8b04b`, straight points, a red and a green stone, a bit too small for him.
  In the RIGHT hand a falchion as long as his leg, broad towards the end, bright steel `#dfe6ee` with a nicked edge. Skin `#b07a55` lit `#dda37a`. Gold and skin carry him on these floors. He must read as a man of flesh and greed, not the Ogre and not the Bloater. Idle: heavy breath, the medallion swings, he rolls the
  wrist with the falchion. Walk: a wide swagger, each step lands. Attack: falchion up over the right shoulder, one mighty chop, ending LEVEL in front of him, frame 3, held. Death: staggers, the crown falls off and rolls, he goes on one knee, then crashes on his belly; the crown lies before him.

Eight real facings each, nothing mirrored. 48 files each (56 for the Knife Thrower; the guard only what is listed).

## Extra strips, for how they enter the battle (the owner picked these)

The game moves the picture and adds shadows, light, mist, ropes, dust, sparks and doors itself, and the floors differ from room to room:
draw ONLY what is asked. Same palette, outline, light and size as the unit; the last frame equals the `s` still. Put them in
`out/enter/`. A bigger square cell for a strip is fine where said or needed, anchor (cell/2, cell-8): say so.

- `cutpurse_s_drop.png`, 16 frames, 80 cell. He drops from the top of the back wall (the game moves him; frames 0 to 4 are in the air). 0 crouching on the edge like a cat, hands between the feet, looking down at the viewer; 1 pushes off; 2 falling, arms up, scarf and sack above him; 3 the same, a second shape; 4 legs reach
  down; 5 touches down, deep in the knees; 6 to 9 one roll forward over the RIGHT shoulder towards the viewer (tucked, upside down, back, feet), sack and scarf going with him; 10 comes up on one knee, left hand on the floor; 11 the shiv flicks out, a glint; 12 springs up; 13 tosses the shiv; 14 nearly; 15 the still.
- `knife_thrower_s_rope.png`, 16 frames, 80 cell. A rope drops from above and he slides down it with ONE hand (the game draws the rope and moves him; **report the pixel of the hand that holds it for frames 0 to 4: it must be the same pixel in all five, straight above his middle**). 0 to 3 hanging by the LEFT hand high over his head, one knee drawn up, the right arm out to the side with
  a knife, mask tails streaming up, a slow turn of the body in four shapes that loop; 4 looks down, legs reach for the floor; 5 lands in the knees, still holding on; 6 lets go, hand open above him; 7 straight; 8 tugs the rope once (hand up); 9 hand down; 10, 11 the knife spins once round his finger; 12 catches it by the
  blade; 13 bows a little, mocking; 14 nearly; 15 the still.
- `den_bruiser_s_kick.png`, 20 frames, 96 cell. He kicks the gate in (the game throws the leaves open on frame 1). 0 the knee drawn up to the chest, the sole of the boot to the viewer; 1 the KICK: leg straight out at the viewer, boot huge; 2 the same, held; 3 the foot comes down hard, he stands in the opening, legs apart; 4 looks round slowly, head to one side; 5 to the other;
  6 brings the fists together before the chest; 7 cracks the knuckles of the right hand in the left palm; 8 the same, pressed; 9 changes over; 10 cracks the left; 11 the same, pressed; 12 rolls the neck to one side; 13 to the other; 14 lets the arms hang, grins; 15 to 18 rolls the shoulders, fists up; 19 the still.
- `silencer_s_reveal.png`, 14 frames, 96 cell. A guard walks in, stops and falls; the Silencer was standing right behind him. 0 a tall black shape standing upright, cloak closed all round it, hood bowed, no eyes, no blades, only the cold edge of the cloak; 1 the same, the hem settles; 2 two red slits light up; 3 the hood lifts;
  4 the cloak parts, the RIGHT blade comes out, its red edge dark; 5 the edge lights from the hilt to the point; 6 the LEFT blade; 7 its edge lights; 8 both held crossed before the mask; 9 the same; 10 drawn apart in one flick, cloak thrown back; 11 sinks into its stance; 12 nearly; 13 the still.
- The King: his guards walk in and step aside, and then he has to get his bulk through a door that is far too small for him. The owner: "he should be massive and can barely fit outside the door, climbing out of it, following his guards in". Two strips of the same 22 frames, 160 cell: `bandit_king_s_door.png` holds what is IN FRONT of
  the wall, `bandit_king_s_door_in.png` what is BEHIND it, darkened the deeper it stands. The wall is an upright plane through the anchor's ground line; the doorway is an arch only 56 px wide and 56 px high, foot on the anchor row, middle on the anchor column. The game cuts the second strip to that arch and lays the first over all of it.
  So nothing of him may be drawn outside the arch until it has come through the plane. On a wide screen only the lowest 45 px of the doorway are seen: keep the interesting things low. 0 the arch full of him, bent double, only the belt buckle, the chains and the edge of the falchion glint in the dark; 1 two small eyes and the crown come down into the arch from above, upside-down V of the brow, he peers out; 2 the LEFT hand comes out and grips the
  frame on the viewer's right, four thick ringed fingers; 3 the RIGHT hand, holding the falchion, pushes out low on the viewer's left and stabs the blade into the floor outside; 4 the head comes out, crown first, sideways, scraping; 5 one shoulder; stuck; 6 he strains (the game shakes, stones trickle); 7 strains harder, eyes shut; 8 the shoulder is
  through; 9 the belly: stuck again; 10 draws it in; 11 pops through; 12 the right leg over the sill, planted; 13 leaning on the falchion he drags the other leg after him; from here on the anchor is his own ground point, a full step in front of the wall; 14 out, on one knee, bent; 15 stands up, and up; 16 his full height, head thrown back; 17 pulls the falchion out of the
  floor; 18 sets the crown straight with two fingers of the left hand; 19 laughs, belly shaking, falchion raised; 20 the same, second shape (they alternate); 21 the still. Frames 14 to 21 are empty in the `_in` strip. **Report from which frame on everything of him is in front.** All of it inside the 160 cell.

## Learned on the last eight dungeons (check yours for the same before you report)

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
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Cutpurse: `rogue_se`; Thrower: `outlaw_se`,
  `trickster_se`; Bruiser: `ogre_se`, `berserker_se`; Silencer: `assassin_se`; King: `bloater_se`).
- `floors.png`: the eight stills at 2x on `#404030`, `#503020`, `#805020`, `#404040`, `#201030` and `#702030`.
- `out/all.gif` and one contact sheet of the entrance strips at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, the numbers asked for in bold above, what you decided yourself, honest weak spots, what you
  could not check.
