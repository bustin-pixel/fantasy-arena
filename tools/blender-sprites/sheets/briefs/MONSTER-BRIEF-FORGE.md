# Monster sprites: the sixth dungeon (The Deep Forge)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done)
3. this file, which WINS wherever it differs from the other two.
(`WALK-ATTACK-BRIEF.md` too if you draw the Sentry.) If `%TEMP%/png.cjs` is gone, `png.cjs` in this folder is the same.

## Where this stands

The first five dungeons are done and in the game. The Deep Forge: "a dwarven foundry gone silent; its constructs still
clank the halls, tended by one great engine." Everybody here is a MACHINE or an empty suit: metal plates, rivets, joints,
gears. Nothing here is flesh. `forge-hand-drawn.png` (this folder) shows how the game draws them today, by hand, beside
the Knight and the Ogre at the same scale (ignore the pixel turret: that is the Engineer's, approved, NOT to be touched).
That is the source for character and colour. `forge-rooms.png` shows the four rooms they fight in; the boss always fights
in the fourth, between the two carved dwarf kings.

| folder (yours, write only there) | unit | a copy of the approved model to start from | draw function in `src/assets/sprites.ts` |
|---|---|---|---|
| `forge_spider/` | `clockwork_spider` | `engineer/turret.py`, as `clockwork_spider.py` | `drawClockworkSpider` |
| `forge_sentry/` | `sentry` | `engineer/turret.py`, as `sentry.py` | `drawSentry` |
| `animated_armor/` | `animated_armor` | `knight2/knight.py`, as `animated_armor.py` | `drawAnimatedArmor` |
| `ancient_automaton/` | `ancient_automaton` (the rare) | `knight2/knight.py`, as `ancient_automaton.py` | `drawAncientAutomaton` |
| `forge_golem/` | `forge_golem` (boss) | `rune_golem/rune_golem.py`, as `forge_golem.py` | `drawForgeGolem` |

First prove your copy redraws the approved unit exactly (one run into a scratch folder, compare the pictures with the
game's in `public/sprites/pixel/blender/`), then make it the new creature. Write your own `run.sh` like the one beside the
model. The camera, light, outline, palette and export steps must stay, the body is yours to build. No body part of the old
unit may be left recognisable. `wilds_wolves/beast.py` is worth reading for legs that walk, `rune_golem/rune_golem.py`
for hard plates.

## COLOUR IS THE RISK HERE. Read this twice.

Dark metal creatures on a dark metal floor, brass ones in front of brown brick. The floors, sampled: slate plates
`#303040` with `#202030` and `#404050` (rooms 1 and 4), near-black stone `#303030`, `#202020`, `#302020` (room 2), brown
brick `#403030`, `#503020` (room 3), warm lit patches `#706040`, and channels of lava `#e06010` in rooms 1 and 3. Walls:
brown brick `#604030`, `#905040`; in the boss room old gold-brown `#404020`, `#605030`. Every creature must read at a
glance, at 1x, on ALL of them. So: a real light side (light from the upper left, two or three tones above the floor), a
near-black outline, and one accent nothing on that floor has. Never a mid-dark body without a pale edge. Look at every
sheet on `#303040`, on `#202020`, on `#503020` AND on `#706040`, not on grey. Metal is told by its light: a narrow hard
highlight along an edge, a dark next to it, a little bounce below. Grim, worn, soot in the corners, a little menacing. Not
cute, not a toy, not a cartoon.

## The creatures

- **Clockwork Spider** (80 cell, melee, scuttles fast, the smallest here). A spider made by a clockmaker: a riveted drum of
  an abdomen in dark gunmetal with pale worn edges (`#71717a` lit to `#c3c8d2`), and set in its back a brass gear
  (`#fcd34d` lit, `#a16207` shade) that turns a tooth at a time; a smaller plated front part with ONE big round lens,
  amber `#fcd34d` with a `#fff6d0` heart, two steel mandibles. Eight thin jointed steel legs with brass knees, knees
  higher than the back, ending in points. A little wind-up key at the very back tells its tail from its head at 1x.
  About 40 px across the legs facing s, back 20 px above the ground. Eight legs must be countable in the se still and must
  not turn to noise: thin, one light side, one dark, clear of each other. Walk: two sets of four in turn, quick,
  the body level. Attack: rears on the back four, front legs up, stabs both down on frame 3. Death: it spins half
  round, the legs fold in and it lies on its back, legs curled up, the lens out, the gear rolled off beside it.
  Legs are where the flicker will come from: each leg keeps its thickness and its order in front of or behind the others
  within a clip.
- **Forge Sentry** (80 cell, ranged, walks slowly: 56 files, with `walk_attack`). A squat brass drum on three short bowed
  iron legs with flat feet: brass `#8a6a3d` lit to `#e3b765`, iron bands `#4a4650`, a row of rivets round the belly; a low
  dome of a head with ONE round amber eye `#f59e0b` with a `#fff6d0` heart under a heavy brow; a short thick cannon on its
  RIGHT side, held level, dark iron with a brass muzzle ring, a dull ember in the bore; a crooked little chimney at the
  back left. About 44 px tall. It must not look like the Engineer's turret (a brass dome on a dark stone pyramid): legs, a
  drum, an eye. Idle: a slow hum, the eye narrows and opens a little, the lid of the chimney taps. Walk: a heavy waddle,
  one leg at a time, the drum rocking. Attack: the eye narrows, the barrel draws back into its sleeve; on frame 3 it
  jumps out with a small muzzle flash (the game draws the shot); it rocks back on its hind leg and settles. Death: the
  eye goes out, a leg buckles, it falls on its side and the head dome pops open on its hinge.
- **Animated Armor** (80 cell, melee). A dead dwarf-lord's guard: a full suit with NOBODY in it. Human height, 49 px facing s
  to the top of the helmet (its crest may stand 4 px above). Dark steel `#52525b` with worn, almost white edges
  (`#9aa1ae`, `#d3d8e0`): the light edges carry it on these floors. A closed bucket helmet that hovers 2 px above an EMPTY
  neck ring, a cold blue light in its eye slit (`#7dd3fc`, heart `#e0f6ff`); big ridged pauldrons, a dented breastplate split down
  the middle by a thin blue seam, a skirt of torn plates, greaves and heavy boots. Between the plates (elbows, waist,
  knees, neck) there is no body, only near-black with a thread of the same blue. A long, chipped, straight sword in the
  RIGHT hand, no shield, the left hand hanging open. No plume, no cloth except two finger-wide rags of a dark
  oxblood sash. Not to be mistaken for the Knight (blue shield, gold plume), the Holy Knight, the Aegis Knight or the
  Warrior. Idle: the plates breathe apart and together by one pixel, the helmet floats a little late. Walk: stiff,
  a doll's march, plates knocking. Attack: a heavy cut from over the right shoulder, ending LEVEL. Death: the blue goes out
  and it simply falls down as a heap of loose armour, helmet last, on top.
- **Ancient Automaton** (the rare; melee, slow; 80 cell if it fits with 3 px clear, else 96). A war machine from a forgotten age, and it does not
  touch itself: head, breastplate, pauldrons with the fists under them, waist and greaves are separate plates of old bronze
  that HANG round a spine of golden light with clear gaps between them (that is its character, keep it). Bronze `#78350f` in the shade, `#b4622a`,
  lit to `#e8a765`, a breath of verdigris `#4f8a78` in the deepest corners; fine gold filigree `#fde68a` along every
  edge; in the middle of the breastplate the core, a diamond of light `#ffd86b` with a `#fffbe6` heart; a thin spine of
  the same light in the gaps; two slanted golden eyes in a tall, narrow, crowned helm like a dwarven king's mask with a
  short square beard of bronze. 58 px tall facing s, broad shoulders, big square fists, no weapon. Noble, cold, very old: the best-looking
  thing in this dungeon. Idle: the plates drift apart and together by one or two pixels like breathing, the core swells
  with them. Walk: the greaves stride, everything above follows a little late. Attack: the right fist flies back, then
  straight ahead (a punch; the fist may leave the arm by up to 6 px on a thread of light), blow on frame 3. Death: the
  spine goes out from the top down, the plates drop one after another into a heap, the core gutters last. The heap is the corpse.
- **Forge Golem** (BOSS, 160 cell, anchor (80,152), `authoredScale 2`, melee, lumbering). A furnace that walks. Keep
  the character of the drawing: a hunched, enormous trapezoid of riveted plate, far broader at the shoulders than at the hips; in the chest
  an arched furnace mouth behind three thick bars with real fire in it; a small sunken angry head with slanted burning
  eyes and no neck; two square vents on the shoulders that breathe embers; arms like pistons down to fists like anvils;
  short column legs. Fire-blackened iron: `#2a1a18` in the shade, `#5a2a1c`, `#8a4630`, lit planes to `#c07a55`
  and a few hard cold highlights `#d9c2b0` on the upper left edges, rust in the corners. The fire: `#7c1d00`, `#f97316`,
  `#ffb43a`, `#fff3c4` at the heart. Knuckles glow in thin lines. The fire throws an orange light on the plates next to
  it (inside of the arms, under the chin, thighs): that sells it. From behind (n) it needs its own face: a round riveted boiler plate on
  the back with a glowing ring of slots, and two stub chimneys. It is NOT the Rune Golem in red: that is hewn stone in blocks,
  this is curved plate, rivets, bands, pistons, seams. 118 to 124 px tall facing s, at most 145 px wide, 3 px clear
  everywhere. It is drawn at battlefield size, so twice the detail of the small ones. Idle: the fire flickers in FOUR or more drawn
  shapes, soft steps, never one frame bright and the next dark; the chest heaves like bellows, embers glow in the vents on the
  out-breath. Walk: each foot is PUT down, the mass drops onto it. Attack: both arms are heavy, the RIGHT one goes up over
  the head, the fist comes straight down in front like a hammer, held; the fire flares on frame 3. Death: the fire chokes
  and gutters, it sinks on its knees, the chest plate falls open, coals spill out in front and go dark; a dead black hulk,
  a few coals still dull red in it.

Eight real facings each, nothing mirrored. 48 files each (56 for the Sentry).

## One extra strip each, for how it enters the battle (the owner picked these)

The game moves the picture and adds shadows, dust, chains, sparks and light itself, and the floors differ from room to room:
draw ONLY what is asked. Same palette, outline, light and size as the unit; the last frame equals the `s` still. Put them in
`out/enter/`. A bigger square cell for a strip is fine where said or needed, anchor (cell/2, cell-8): say so.

- `clockwork_spider_s_chain.png`, 12 frames, 80 cell. It is let down out of the dark on a thin chain (the game draws the chain and moves
  the picture down). While it hangs, the chain's hook sits in a ring on its back: **report the pixel of that ring for frames 0 to 4**
  (it must be the same pixel in all five). 0 hanging, a closed ball: legs folded tight round it, lens dark; 1 the same,
  turned a few degrees one way; 2 turned the other way; 3 the lens lights; 4 the front legs reach down, feeling; 5 let go: legs flung up,
  falling; 6 IMPACT: flat on the floor, legs spread as wide as they go; 7 pushed up too high on its points; 8 a little too low; 9 the
  front rises, the lens looks at the viewer; 10 nearly; 11 the still.
- `sentry_s_crate.png`, 18 frames, 112 cell, AND `sentry_crate_open.png`, one 112 cell. An iron-bound crate of dark planks with a stencilled
  gear on its front, about 44 px wide, 42 px high as seen, falls from above (the game moves it down and draws the shadow and
  dust). 0, 1 the closed crate in the air, two slightly different tilts; 2 IMPACT: squashed 2 px, one corner down; 3 rebound, a gap opens at the lid; 4
  standing still, closed; 5 amber light in the cracks between the planks; 6 the lid flips up and off to the back; 7 the four sides
  begin to fall outward like a flower, the folded Sentry between them; 8 half way down; 9 flat, bounced 1 px. From frame 10 on
  draw ONLY the Sentry: the sides and lid now lie in `sentry_crate_open.png` (exactly where frame 9 left them, flat on the
  floor round the ground point), which the game puts on the floor under it. 10 the Sentry folded: legs drawn in, drum on the
  ground, head sunk in, cannon pointing straight up along its side, eye shut; 11 a puff-less shudder; 12 the eye opens; 13 the head rises; 14 the legs push it up; 15 too high; 16 the cannon swings
  down level; 17 the still.
- `animated_armor_s_scrap.png`, 20 frames, 112 cell. The suit is thrown in through the gate as scrap (the game moves the first
  frames along an arc) and pulls itself together. No blue light anywhere until it says so. 0 to 3 in the air, a loose tumbling cluster, a quarter turn further each
  time, spreading a little: helmet, breastplate, both pauldrons, both arms, skirt, both greaves with boots, sword; its middle 24 px above
  the ground point; 4 the first pieces hit the floor; 5 everything down, bounced, sliding apart; 6 lying still, spread over about 90 x 34 px,
  the sword farthest right, the helmet on its side nearest the viewer: a heap of scrap, nothing more; 7 the same but every piece shifted or turned by one or two pixels
  (it will rattle: 6 and 7 alternate); 8 blue light wakes in the helmet's slit, still lying; 9 a thread of blue runs from
  piece to piece, they slide in to the middle; 10 the boots stand up; 11 greaves on them; 12 the skirt and breastplate settle on top; 13 the pauldrons and arms
  snap on; 14 the right hand closes on the sword and drags it in; 15 the helmet leaps up off the floor, spinning, over the neck; 16 it lands back to
  front; 17 it turns the right way round; 18 the whole suit pulls tight, taller than its still, sword up, the slit blazing; 19 the still.
- The Automaton's parts fly in from the side gates, far apart, and the game moves each one by itself:
  `ancient_automaton_parts.png`: 8 rows x 4 frames, each a 48 x 48 cell with the part's middle in the cell's middle: row 0 the core alone
  (a naked diamond of light, four steps of its pulse), then left greave, right greave, waist, breastplate, left arm
  (pauldron and fist), right arm, helm (eyes dark). The four frames of a part are one slow turn in flight, ending with frame 3
  exactly as it hangs in the `s` still. **Report for every part where its middle is in the `s` still, from the ground point.** And
  `ancient_automaton_s_core.png`, 14 frames, the unit's own cell: 0 the core alone, hovering where it will be in the chest; 1 brighter, two short threads
  reaching down; 2 both greaves have locked on (a bright line where a part has just locked); 3 settled; 4 the waist; 5 the breastplate closes round the core; 6
  settled, spine lit up to the neck; 7 the left arm; 8 the right arm; 9 settled, fists open and close; 10 the helm drops on, eyes dark; 11 the eyes light; 12 the plates all
  spring apart by 3 px, every edge blazing; 13 the still.
- The Golem melts the gate and tears it open. Two strips of the same 16 frames, 160 cell: `forge_golem_s_gate.png` holds what is IN FRONT of
  the wall, `forge_golem_s_gate_in.png` what is BEHIND it, darkened the deeper it stands (the brightest fire stays bright). The
  wall is an upright plane through the anchor's ground line; the game draws the wall, the glowing gate and the hole, cuts the second strip
  to the hole's shape (an arch 84 px wide and 84 px high, foot on the anchor row, melting wider) and lays the first over all of it. `behind` is how far the Golem's own
  ground point stands behind the wall, in sprite pixels of depth. 0 behind 26, stooped, head no higher than 70 px: in the dark only the eyes and the bars of
  the grate glow; 1 behind 22, both palms come up, glowing, to 38 px high; 2 behind 20, the fingers of both hands come THROUGH
  the plane side by side in the middle (white hot, four thick fingers each, in the front strip); 3 behind 18, the hands pulled 18 px to either
  side of the middle, straining; 4 behind 14, hands at 36 px, gripping the edges of the hole; the head comes forward between them, roaring; 5 behind 8,
  the shoulders force their way, the right fist is planted on the floor outside; 6 behind 0, the first foot outside, hunched, half out; from here the anchor
  is its own ground point: 7 out, low, both fists on the floor, drops of white-hot metal clinging to head and shoulders (six fixed
  drops, the same ones to frame 9); 8 heaving itself up; 9 standing, leaning forward, about to walk (the game now walks it to its place with
  the walk clip). 10 it stops, feet wide, arms drawn in, fire low; 11 it bends back, fire filling the whole mouth; 12, 13 the ROAR: chest out, arms
  spread, flames out between the bars and out of both shoulder vents, two different shapes (they will alternate); 14 the shoulders drop; 15
  the still. Frames 6 to 15 are empty in the `_in` strip. **Report where each hand's middle is in frames 1 to 4.** All of it inside the 160 cell.

## Learned on the last five dungeons (check yours for the same before you report)

- Flicker: eyes, rivets, seams, runes, gears and other small marks are decided once per view from the still. Nothing
  appears for a single frame. Rivets and glowing seams are the danger here: each keeps its exact shape on its plate in every frame of a
  clip; only brightness steps, and all together.
- A limb that vanishes into a body of the same colour: keep a tone step or a line between them. Iron on iron does this in every attack.
- Which way it faces must be clear at 1x in all eight views. From behind (n) there is no face: the shape and the marks
  on the back have to carry it.
- Thin things (legs, sword, chain ring) one pixel thinner than you think, but never broken into dots.
- Bosses fight in front of a wall as well as on the floor.

## Check and report

- `node tools/blender-sprites/sheets/briefs/moncheck.cjs <id> <folder>` must say `problems: none` (any cell size).
- `lineup.png`: `node tools/blender-sprites/sheets/briefs/lineup.cjs <out.png> <still> <still> ...` with your `se` still
  beside the game's `knight_se`, `ogre_se` and the unit it could be mistaken for (Spider: `giant_rat_se`; Sentry:
  `turret_se`; Armor: `warrior_se`, `aegis_knight_se`; Automaton: `holy_knight_se`; boss: `rune_golem_se`).
- `floors.png`: the eight stills at 2x on `#303040`, `#202020`, `#503020` and `#706040`.
- `out/all.gif` and one contact sheet of the entrance strip at 3x.
- One pass, your own rounds inside it (six or more cycles of render, look, fix), then stop. Report under 250 words per
  unit: sizes, cell, colours, the numbers asked for in bold above, what you decided yourself, honest weak spots, what you
  could not check.
