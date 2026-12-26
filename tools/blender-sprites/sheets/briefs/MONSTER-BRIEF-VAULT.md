# Monster sprites: the fifth dungeon (The Sealed Vault)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Cultist.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The Depths, The Bonefields, The Wilds and The Overgrowth are done and in the game. The Sealed Vault: "a quarantined hall
of loosed magic; its wards strain against the arcana within." Roster: Arcane Wisp, Imp, Vault Cultist, the boss Rune
Golem and the rare Archmage (already approved, NOT to be touched). `vault-hand-drawn.png` (this folder) shows how the
game draws them today beside the Knight and the Ogre at the same scale: on the left with its older pixel art where there
is some, on the right by hand. That is the source for character and colour. Draw functions: `drawArcaneWisp`, `drawImp`,
`drawCultist`, `drawRuneGolem` in `src/assets/sprites.ts`; kit: `src/engine/kits/runeGolem.ts`. `vault-rooms.png` shows
the four rooms they fight in.

| folder (yours, write only there) | unit | a copy of the approved model to start from |
|---|---|---|
| `vault_imp/` | `imp` | `void_imp.py` (the Warlock's imp), as `imp.py` |
| `vault_wisp/` | `arcane_wisp` | `void_imp.py` too (it hovers and carries a flame), as `arcane_wisp.py` |
| `cultist/` | `cultist` | `bonecaller.py`, as `cultist.py` (`warlock/`, `lich/`, `mages/` are worth reading) |
| `rune_golem/` | `rune_golem` (boss) | `abomination.py`, as `rune_golem.py` (`elder_treant/` was built from it too) |

First prove your copy redraws the approved unit exactly (one run into a scratch folder, compare the pictures with the
game's in `public/sprites/pixel/blender/`), then make it the new creature. `run.sh` runs it. The camera, light, outline,
palette and export steps must stay, the body is yours to build. No body part of the old unit may be left recognisable
(the Imp is the exception: see below).

## COLOUR IS THE RISK HERE. Read this twice.

A dark, cold, blue room full of dark, cold, blue things. The floors, sampled: slate `#283038` (nearly all of it), blue-grey
slabs `#303848`, dark navy tiles `#182840`, blue tiles `#284068` up to `#406088`, purple-grey bricks `#303058`, and
glowing violet crystals `#7c5cff` standing about. Every creature must read at a glance, at 1x, on ALL of them. So: a real
light side (cold light from the upper left, two or three tones above the floor), a near-black outline, and one accent
nothing on the floor has. Never a mid-dark body without a pale edge. Look at every sheet on `#283038`, on `#182840` AND on
`#406088`, not on grey. Grim, worn, a little menacing. Not cute, not a cartoon.

## The creatures

- **Imp** (80 cell, flies, ranged). The owner: "for these imps, I want them to be blue so instead of red fire blue". It
  is the Void Imp's kin and keeps its approved body, size (25 px of figure, hovering), pose, wingbeat, clips and timing:
  the owner likes it. What changes: skin a strong cold blue `#2563eb` with lit edges going to `#7db4ff` and shadows to
  `#132a6b`; wings darker, blue-black membranes with visible lighter finger bones; the flame over its right hand BLUE
  FIRE (`#1d4ed8` rim, `#38bdf8`, `#a5f3fc`, white-hot heart); bone-pale horns and claws; eyes small and hot, pale yellow
  `#fde68a`, so that not everything is blue. Two small marks of its own so it is not only a recolour: a notch torn out of
  the left wing's edge, and longer, more swept-back horns. No walk_attack (it flies).
- **Arcane Wisp** (80 cell, flies, ranged, the smallest thing in the dungeon). Loosed magic, not an animal: no face, no
  limbs. A jagged little star of violet light, `#7c5cff` going to `#4c1d95` at the points, round a WHITE-HOT core `#f5f0ff`
  set a little forward of the middle, with two or three short crackling arcs `#c4b5fd` round it, a tail of torn light
  streaming off behind (that is how all eight facings are told apart: the core leads, the tail trails), and one small
  broken rune shard, dull gold `#d6b25e`, circling it once per loop on a tilted ring (behind it for half of the way). The
  star is about 16 px across, 24 to 26 px with its arcs, hovering so that its middle is 24 px above the ground. It must
  not be mistaken for the violet crystals in the rooms: the white core and the movement do that. Alpha is only 0 or 255, so
  no soft halo: the game adds the glow. Arcs change shape slowly (each shape at least two frames). Attack: it draws in small and
  tight, then flares forward on frame 3. Walk: leans into it, longer tail. Death: it swells, bursts, gutters to a few
  sparks; the gold shard drops, breaks and lies there: that is the corpse.
- **Vault Cultist** (80 cell, ranged caster, walks: 56 files, with `walk_attack`). A gaunt robed zealot of human height (49 px
  from the hem to the peak of the hood, facing s), neither clearly man nor woman. A tall, stiff, pointed hood that stands
  up like a spade blade (the diamond of the hand-drawn one), nothing under it but black and two violet eyes `#c4b5fd`;
  a long robe in dark violet `#3b2a52` with a lit side going up to `#8f7ab8` and cold pale edges, hem torn into points,
  wide sleeves; a stole down the front in tarnished silver-grey `#a9b0c4` with a few carved marks, and a big old iron
  vault key on a short chain at the belt. Between the two raised hands, in front of the chest, floats its sigil: a glowing
  violet ring with a triangle in it, about 9 px across, seen in true perspective (a flat disc facing where the Cultist
  faces: a full ring from the front, edge-on and thin from the side, hidden behind the body from the back). No staff, no
  weapon. Not to be confused with the Warlock (horns, black and red, staff), the Necromancer or the Bonecaller. Attack:
  the hands draw the sigil in to the chest, then push it out at arm's length; it flares on frame 3, held, and comes back.
  Death: the sigil snaps and goes out, it folds to its knees and falls forward; the empty-looking robe lies flat, hood and
  key still to be made out.
- **Rune Golem** (BOSS, 160 cell, anchor (80, 152), melee, lumbering). A hulking giant of vault stone. Keep the character
  of the old pixel art (`public/sprites/pixel/rune_golem_*.png`): huge boulder shoulders, arms to the knees with fists like
  anvils, a small sunken head with no neck, short thick legs. Hard, hewn, chipped blocks with flat lit planes, not
  round balls and not muscles: slate `#4a5568` with planes lit to `#8e9bb0` and `#c3ccd9` on the upper left, deep joints
  `#161b26`, cracks, a little frost-pale dust in the seams. Runes cut DEEP into the stone and glowing `#38bdf8` with a
  `#d6f4ff` heart: one big one on the chest (the brightest thing on it), smaller ones on the shoulders, forearms and the
  backs of the fists, a line of three down the back so it reads from behind; two slit eyes in a heavy brow, the same light. Two bands
  of old dark bronze `#8a6a3a` with rivets, one round each wrist. 118 to 124 px tall facing s, at most 145 px wide; 3 px
  clear everywhere. It is drawn at battlefield size, so twice the detail of the small ones. Idle: the runes swell and dim
  slowly, all together, two or three steps of brightness, no flicker; it breathes like something heavy. Walk: each foot is PUT down, the
  whole mass drops onto it. Attack: the right arm goes up over the head, the fist comes straight down in front like a
  hammer, held, runes bright on frame 3. Death: the runes go out one after another, it sags to its knees, comes apart at the
  joints and is a heap of blocks with the head on top, dead grey; all inside the cell.

Eight real facings each, nothing mirrored. 48 files each (56 for the Cultist).

## One extra strip each, for how it enters the battle (the owner picked these)

The game moves the picture and adds shadows, dust, cracks, fire and light itself, and the floors differ from room to room:
draw ONLY the body, the ground point on the anchor. Same palette, outline, light and size as the unit; the last frame
equals the `s` still. Put them in `out/enter/`. A bigger square cell for the strip only is fine if needed, anchor
(cell/2, cell-8): say so.

- `arcane_wisp_s_gather.png`, 12 frames. Sparks have been spinning in the air and snap together (the game draws the loose sparks). 0
  a white point of 3 px where its middle will be; 1 the point with two short arcs; 2 a 7 px core; 3 a 10 px core, arcs
  reaching out; 4 it all sucks back in to a hard bright 5 px dot; 5 it bursts open, too big, every point and arc out;
  6 a bit too small; 7 a bit too big; 8 nearly itself, no tail yet; 9 the gold shard comes round from behind; 10 the tail
  streams out; 11 the still.
- `imp_s_portal.png`, 15 frames. It climbs out of an upright ring of blue fire that faces the viewer. The game draws the ring:
  its black mouth is an oval 26 px wide and 38 px high, its middle 19 px above the ground point; the ring stands behind the
  imp, except that in frames 0 to 4 the game cuts off everything outside the mouth. 0 only the two eyes, in the dark of the
  mouth; 1 eyes and the tips of the horns; 2 the head in shadow colours, two claws hooked over the lower rim (4 px above
  the ground point, 7 px left and right of the middle); 3 the head lit, looks to its right; 4 looks to its left; 5 it
  heaves itself up, shoulders through, wings folded tight; 6 half out, leaning at the viewer; 7 out, a ball, still
  folded, dropping 3 px; 8 the wings snap wide open; 9 they beat down, it rises; 10 blue fire catches over its right hand;
  11 the flame at full size, a grin; 12, 13 settling; 14 the still.
- `cultist_s_rise.png`, 15 frames. A shadow with nobody in it has slid across the floor and stopped (the game draws the
  flat shadow, about 26 x 9 px); the Cultist stands up out of it. 0 a low black bulge, 5 px high, 18 wide; 1 the peak of the hood, 13 px; 2 the
  hood, 24 px, all one near-black with only a thin violet rim light; 3 the shoulders, 36 px; 4 too tall and thin, 55 px,
  like a pulled thread, still black; 5 it widens to the robe's full shape, 51 px; 6 the black drains down off the hood;
  7 off the shoulders; 8 off the hem: full colour, head bowed deep, hands in the sleeves, no eyes; 9 held; 10 the head comes up,
  black under the hood; 11 the eyes light; 12 the hands come apart; 13 the sigil opens between them, small; 14 the still.
- `rune_golem_s_crash.png`, 20 frames, 160 cell. It drops from the ceiling (the game moves it down and draws the shadow,
  the broken floor and the dust). 0, 1 falling, a boulder: knees and fists drawn up, head down, runes dark, two slightly
  different tilts; 2 IMPACT: squashed as low as it goes, one knee and the right fist driven into the floor, left arm thrown
  back; 3 rebound, a little higher; 4 settled in that crouch, head down, dead grey, no light anywhere; 5 the chest rune
  kindles; 6 light runs out to the shoulders; 7 down the forearms and fists; 8 the eyes ignite, head still down; 9 the head
  lifts and looks at the viewer; 10 the fist comes up off the floor; 11, 12, 13 it straightens in three heavy stages; 14
  taller than its still, chest out, arms spread and a little back, every rune blazing; 15, 16 held like that (will loop with
  14); 17 the shoulders drop; 18 nearly there; 19 the still.
  Report the five greys of your stone, dark to light, as hex: the game's broken floor pieces must sit well beside them.

## Learned on the last four dungeons (check yours for the same before you report)

- Flicker: eyes, scars, runes, cracks, rivets and other small marks are decided once per view from the still. Nothing
  appears for a single frame. Runes are the danger here: a rune keeps its exact shape on its stone in every frame of a
  clip; only its brightness steps, and all together.
- A limb that vanishes into a body of the same colour: keep a tone step or a line between them. Stone on stone, and a
  dark sleeve on a dark robe, do this in every attack.
- A hood's dark opening keeps one shape per view and is carried by the hood.
- Which way it faces must be clear at 1x in all eight views. From behind (n) there is no face: the shape and the marks
  on the back have to carry it.
- Bosses fight in front of a dark wall as well as on the floor.

## Check and report

- `node tools/blender-sprites/sheets/briefs/moncheck.cjs <id> <folder>` must say `problems: none` (any cell size).
- `lineup.png`: `node tools/blender-sprites/sheets/briefs/lineup.cjs <out.png> <still> <still> ...` with your `se` still
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Imp: `void_imp_se`; Cultist: `warlock_se`,
  `necromancer_se`, `bonecaller_se`; boss: `abomination_se`, `elder_treant_se`).
- `floors.png`: the eight stills at 2x on `#283038`, `#182840` and `#406088`.
- `out/all.gif` and one contact sheet of the entrance strip at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, what you decided yourself, honest weak spots, what you could not check.
