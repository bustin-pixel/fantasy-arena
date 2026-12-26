# Monster sprites: the seventh dungeon (The Eclipse Spire)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Acolyte or the Warden.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The first six dungeons are done. The Eclipse Spire: "a tower where light and dark war without end: motes, shades, and the Warden
between them." `spire-hand-drawn.png` (this folder) shows how the game draws them today, by hand, beside the
Knight and the Ogre at the same scale (the left half is what counts). That is the source for character and colour. `spire-rooms.png`
shows the four rooms they fight in; the boss always fights in the fourth, on the broken tower top under the black sun.

| folder (yours, write only there) | unit | a copy of the approved model to start from | draw function in `src/assets/sprites.ts` |
|---|---|---|---|
| `spire_wisp/` | `light_wisp` | `vault_wisp/arcane_wisp.py`, as `light_wisp.py` | `drawLightWisp` |
| `spire_wraith/` | `shadow_wraith` | `seraph/seraph.py` (it has wings), as `shadow_wraith.py`; `vault_imp/imp.py` for hovering | `drawShadowWraith` |
| `spire_acolyte/` | `eclipse_acolyte` | `cultist/cultist.py`, as `eclipse_acolyte.py` | `drawEclipseAcolyte` |
| `spire_herald/` | `eclipse_herald` (the rare) | `seraph/seraph.py`, as `eclipse_herald.py` | `drawEclipseHerald` |
| `spire_warden/` | `eclipse_warden` (boss) | `archers/archer.py` (its `mystic_archer` variant), as `eclipse_warden.py`; `rune_golem/rune_golem.py` for how a 160 cell is exported | `drawEclipseWarden` |

First prove your copy redraws the approved unit exactly (one run into a scratch folder, compare the pictures with the
game's in `public/sprites/pixel/blender/`), then make it the new creature. Write your own `run.sh` like the one beside the
model. The camera, light, outline, palette and export steps must stay, the body is yours to build. No body part of the old
unit may be left recognisable.

## COLOUR IS THE RISK HERE. Read this twice.

Half this dungeon is midnight blue and violet, half is sunset orange, and the cast is midnight blue, violet and gold. The
floors, sampled: grey stone `#404040` and `#605050` with a warm patch `#706030`, and night blue `#203040`, `#303050` (room 1, half and half);
deep blue `#202040`, `#203050`, `#101030` (room 2); orange-brown boards `#805030`, `#604030`, with sunlit
`#c08040` (room 3); purple-black `#201030`, `#202030` (room 4, the boss). Every creature must read at a
glance, at 1x, on ALL of them. So: a real light side (light from the upper left, two or three tones above the floor), a
near-black outline, one accent. Dark creatures carry a PALE EDGE along the lit side of everything (lavender `#b9a6e8` or
moon-white `#d8dcf4`), gold ones a dark core line. Look at every sheet on `#202040`, on `#201030`, on `#805030`, on `#c08040`
AND on `#404040`, not on grey. Grim, worn, a little menacing. Not cute, not a toy.

## The creatures

- **Light Wisp** (80 cell, flies, ranged, the smallest here). A mote broken off the sun: no face, no limbs. A small round
  core, white-hot `#fffbeb`, in a ball of molten gold `#fcd34d` with `#f59e0b` below and a thin rim of `#b45309`, and EIGHT short straight
  sun-rays round it, long and short in turn, turning slowly; behind it two or three trailing flecks of gold (that is how the facings
  are told apart: the core sits forward, the flecks trail). A tiny black disc, 3 px, slides across the core's face
  once per loop like a planet before the sun. About 24 px across with its rays, its middle 24 px above the ground. NOT the
  Arcane Wisp (`arcane_wisp`: a jagged violet star with a rune shard): round, calm, golden, regular. On the sunset floor gold on orange: the
  `#b45309`/`#5a2a08` rim and the outline must hold it. Alpha is only 0 or 255: no soft halo, the game adds the glow. Attack: the rays
  draw in, then all shoot out long and forward on frame 3. Walk: leans into it, the flecks longer. Death: the black disc stops
  in front of the core and covers it, a ring of light, then dark; a black cinder drops and lies there with one ember: the corpse.
- **Shadow Wraith** (80 cell, melee, FAST, it hovers: no legs). A horned hood over a floating ragged cloak: two long horns that
  curve up and inward, the face a black hole with two violet eyes `#a970ff` (heart `#e9d5ff`), tattered wings of shadow spread wide, all
  points and holes; the cloak tapers to three or four ragged tips that never touch the ground. Give it what the drawing lacks: two long
  thin claw hands on bone-thin arms, near-black, which come out of the cloak to strike. Near-black violet `#17102b`, `#2a2140`, planes to `#4b3a78`, and
  a hard lavender edge `#a78bdc` to `#cbb8f5` on the lit side of horns, wings and folds: without it the thing is gone in rooms 2 and 4. About 56 px to
  the tips of the horns, wings 58 px wide at most facing s, the lowest tip 5 px above the ground. NOT a bat, NOT the Void Imp, NOT the Seraph in black. Idle: the
  wings breathe, the tips of the cloak crawl. Walk (hover): leans well forward, wings swept back, cloak streaming. Attack: wings flare up, it
  rakes with the RIGHT claw across and down, ending level, frame 3. Death: the eyes go out, it caves in like an empty cloth, the wings fold
  over, a black rag with two horns lying in it: the corpse.
- **Eclipse Acolyte** (80 cell, ranged caster, walks: 56 files, with `walk_attack`). A twilight priest, human height (49 px to the peak of the hood facing s), neither clearly
  man nor woman. A broad, soft, deep hood with a DIAMOND-shaped opening (not the tall stiff point of the Vault Cultist), wide bell
  sleeves, a robe in layers: outer `#4c1d95` lit to `#8b5cf6`, inner panel down the front half night blue `#1e1b4b`, half pale gold `#d9b45a`, split down the
  middle; a gold hem of little crescents. In the shadow of the hood one gold eye and one violet eye. No staff, no book: between the hands, before the
  chest, hangs a small ECLIPSE: a black disc 7 px across with a thin gold corona `#fcd34d`/`#fff3b0` whose licks change shape softly. That is its
  weapon and its mark. From behind: on the back a gold sun half covered by a crescent. Must not be mistaken for the `cultist`, the `warlock` or the `void`
  things. Idle: the eclipse turns, the sleeves breathe. Walk: gliding, small steps, the feet hardly seen. Attack: draws the disc in to the chest, pushes it
  out with both hands on frame 3, the corona flares (the game draws the shot). Death: the disc drops out of the hands and shatters, the robe
  folds down over it; the corpse is an empty heap of robe with the hood on top.
- **Eclipse Herald** (the rare; ranged, slow, it hovers: 48 files; 80 cell if it fits with 3 px clear, else 96). A tall calm spirit of dawn: a long smooth robe that is a
  COLUMN of light blue, `#0ea5e9` lit to `#a5e8ff`, shade `#0b4a7a`, falling to ragged tips without feet; a smooth face without mouth, pale blue,
  two calm white-gold eyes; over the head a thin golden halo, a ring tilted a little. One wing of LIGHT, on its LEFT side: broad golden feathers
  `#fde68a`, `#fbbf24`, edges `#b9791a`; one wing of DARK, on its RIGHT side: the same wing in night, `#161230`, `#2e2658`, with a moon-white edge. Over the open right hand a small
  dark moon, over the open left hand a small sun. The wings stay on their own sides in all eight views (facing s the dark one is on the
  viewer's left). 60 px tall, wings up to 66 px across. Serene and a little terrible: the most beautiful thing in this dungeon. NOT the Seraph (white
  and gold armour, two white wings). Idle: the wings open and close slowly, the two orbs drift one up, one down. Walk (hover): leans, robe streams. Attack: brings
  both hands together before the chest, sun and moon touch, flash on frame 3, hands part. Death: the halo falls and rolls off, the two
  wings come away and sink, the robe sinks into itself; a blue cloth, a gold feather, a black feather.
- **Eclipse Warden** (BOSS, 160 cell, anchor (80,152), `authoredScale 2`, ranged, walks: 56 files, with `walk_attack`). A giant archer of dusk, guard of the border between
  day and night. A long armoured coat of indigo `#3730a3`, shade `#17144a`, lit planes `#6d63d8`, a pale edge `#b4b8ff`, split up the front, ragged at the
  hem, with two gold bands running from the neck to the hem like in the drawing; broad layered pauldrons; a closed round
  helm with ONE wide golden slit of light and on top of it a golden crescent, horns up; gauntlets and greaves of dark steel with gold
  edges; half a cloak over the RIGHT shoulder down to the calves, night blue, with a scatter of six fixed gold stars. The BOW, in the LEFT hand: as tall as his chest is high from the ground,
  a great recurve of solid golden light `#fcd34d` with a `#fff6d0` heart and a dark `#8a5a12` edge, a pale string; arrows of light appear on the
  string when he draws. All of the owner's bow rules from the archers hold (which limb is in front of the leg, arm never vanishes in the body, the string goes to the hand, straight
  down the centre facing s and n). 118 to 124 px tall facing s with the crest, 3 px clear everywhere (the bow too: in e and w it must not leave the cell). Boss
  size, so twice the detail of the small ones. He is a man in armour, stern, not a wizard. NOT the Mystic Archer enlarged. Idle: he stands,
  cloak and hem breathe, the bow's light travels slowly along its limbs in four or more soft steps. Walk: long heavy strides, the bow low. Attack: draws to
  the cheek, looses on frame 3, the upper limb kicks. `walk_attack` like the archers'. Death: the bow goes out like a lamp, he goes down on one knee, the helm's slit dims,
  he falls forward; the cloak settles over him, the bow lies dark beside him.

Eight real facings each, nothing mirrored. 48 files each (56 for the Acolyte and the Warden).

## Extra strips, for how they enter the battle (the owner picked these)

The game moves the picture and adds shadows, light beams, smoke, dust, sparks and ground light itself, and the floors differ from room to room:
draw ONLY what is asked. Same palette, outline, light and size as the unit; the last frame equals the `s` still. Put them in
`out/enter/`. A bigger square cell for a strip is fine where said or needed, anchor (cell/2, cell-8): say so.

- `light_wisp_s_gather.png`, 10 frames, 80 cell. A beam of sunlight falls into the room (the game draws it and the dust that glitters in it) and the dust
  gathers. 0 four or five loose gold specks round the middle, 24 px above the ground; 1 closer, more; 2 a small knot; 3 a dull gold ball, no rays; 4 the
  heart lights; 5 the first four rays; 6 all eight, too long; 7 pulled in, small and tight; 8 nearly; 9 the still.
- `shadow_wraith_s_smoke.png`, 18 frames, 96 cell. It comes in as black smoke under the shut gate; the game moves it across the floor with frames 0 to 3. 0 to 3 a low
  flat rolling bank of black smoke on the floor, about 40 px wide and 12 px high, four shapes that run into one another as a loop, near-black violet with
  a lavender edge on the upper left of its lumps; NO eyes. 4 it stops, spreads into a flat pool, 48 wide; 5 two violet eyes open in the
  pool, low, looking at the viewer; 6 they blink; 7 the pool humps up in the middle, the eyes ride up with it; 8 the tips of the horns come out of the top; 9
  one claw hand comes out of the smoke and hooks into the floor; 10 the other; 11 it hauls itself up to the shoulders; 12 the hood and horns whole, 40 px high; 13 the wings
  tear out of the smoke, crumpled; 14 wings flung wide, wider than the still, claws spread, eyes blazing; 15 the last of the smoke drops off as ragged tips; 16 a little too low; 17 the still.
- `eclipse_acolyte_s_pray.png`, 18 frames, 80 cell. It walks in slowly, praying. 0 to 7 one loop of its walk facing s with the HEAD BOWED (the
  opening of the hood hidden, the crown of the hood to the viewer) and the hands laid together before the chest, NO eclipse anywhere; 8 it stands, hands still together; 9 the
  hands open two pixels, a black dot between them; 10 a black disc of 4 px; 11 the disc full size, still without light; 12 a thin gold line lights along its
  left edge; 13 the whole corona, twice its usual size, gold light on the hands and on the hood's edge; 14 the head comes up; 15 the two eyes open; 16 corona back to size; 17 the still.
- The Herald comes in as two halves through opposite side gates. `eclipse_herald_light.png`, 4 frames, the unit's cell, facing w (it comes in from the right): a figure of pure golden light, slim, a robe
  and ONE raised wing (the light one, its left, on the side near the viewer), no face, drawn in only four golds `#fffbe6 #fde68a #fbbf24 #b9791a`, gliding, robe streaming back, four steps of a loop;
  `eclipse_herald_dark.png`, 4 frames, facing e (it comes in from the left): the same figure in night, `#0d0a1e #161230 #2e2658` with a moon-white edge `#c9cdf0` and the dark
  wing, its right, on the near side. `eclipse_herald_s_merge.png`, 16 frames, 112 cell: 0 both stand face to face, the DARK one on the viewer's left 22 px from the middle, the light one on the viewer's right 22 px from the middle (their
  own drawings from above, turned towards each other); 1 each reaches out a hand; 2 the fingertips touch in the middle, a white spark; 3 they step in, 12 px; 4 6 px, overlapping, each keeps its own side; 5 one figure facing s,
  left half night, right half gold, a white seam down the middle; 6 the seam blazes; 7 both wings fold round in front, a closed cocoon, half dark, half gold; 8 it rises 4 px; 9 a line of light blue in the gap; 10 the
  wings burst open, wider than the still, the body now blue; 11 settled a little, eyes closed; 12 the halo lights over the head; 13 the eyes open; 14 sun and moon light over the hands; 15 the still.
- The Warden: three arrows of light strike the floor and he comes out of the third. `eclipse_warden_arrow.png`, 4 frames, 96 cell: one great arrow of golden light, as long as
  his real ones or longer (about 70 px), seen steeply from above as it sticks in the floor at the anchor, tail up and leaning a little to the right: 0 in flight, straight, not yet in the floor (tip at the anchor); 1 struck, bent
  to one side; 2 bent to the other; 3 still. `eclipse_warden_s_kneel.png`, 16 frames, 160 cell: 0 a blazing shape of white and gold, kneeling, only a silhouette in three tones; 1 the same,
  his colours coming through from the ground up to the waist; 2 up to the neck; 3 all his own: on the RIGHT knee, head bowed, right fist on the floor, the bow upright in the left hand with its foot on the ground, cloak
  spread on the floor behind him; 4 the same, the cloak settled; 5 the slit in the helm lights; 6 the head comes up; 7 he leans on the bow, the right knee leaves the floor; 8 half up; 9 standing, bent; 10 drawn up to his full
  height, taller than the still, the cloak swings; 11 the bow lifted straight up over his head, blazing; 12 the same, the light at its brightest; 13 he lowers it; 14 nearly; 15 the still.

All of it inside the cell.

## Learned on the last six dungeons (check yours for the same before you report)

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
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Wisp: `arcane_wisp_se`; Wraith: `void_imp_se`,
  `imp_se`; Acolyte: `cultist_se`, `warlock_se`; Herald: `seraph_se`; Warden: `mystic_archer_se`, `rune_golem_se`).
- `floors.png`: the eight stills at 2x on `#202040`, `#201030`, `#805030`, `#c08040` and `#404040`.
- `out/all.gif` and one contact sheet of the entrance strips at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, the bow hand's pixel for the Warden's `s` still, what you decided yourself, honest weak spots, what you
  could not check.
