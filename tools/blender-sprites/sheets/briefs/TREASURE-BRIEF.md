# Treasure rooms: the mimic, the treasure goblin, his hideout (2026-12-27)

The plan with every pick of the owner: `docs/treasure-rooms-plan.md` (read it once). First read `SPRITE-BRIEF-COMMON.md` and
`MONSTER-BRIEF.md`: every rule there holds (eight real facings, nothing mirrored, hard pixels, one-pixel dark outline, no flicker, no
detail that shows in one frame only, attacks straight down the centre when facing straight towards or away, no lunge). There are three
jobs, each with its own builder and its own folder. Nothing goes into `public/` or `src/`; no git; no packages; at most two Blender
processes at once each. Never write this PC's folder names into a file.

**No light, smoke, sparks, rings, floor shadows or flying things in the pictures** (the game draws those). Each clip: one strip
`<id>_<dir>_<clip>.png`, frames side by side. "loop" = these frames are shown in turn for a second or more, 0.2 to 0.3 s each: small, living
differences. Capitals = the moment it happens: make that one unmistakable, with the whole body behind it. Watched on a phone: big,
readable silhouettes. The first frame of a move grows out of the still, the last is nearly the still again.

## Job 1: `mimic` (folder `mimic/`)

The owner: "I want the mimic to stand up with long grotesque arms and legs."
A treasure room has three chests; one is this. Shut, it cannot be told from a real one. Tapped, it bites, and then it gets up.

- **Its body IS the chest of the room**: the model of `chests/tiers.py` (`build()`, `paint()`), at exactly its size there (about 44 x 34 px). Four
  suits with the same limbs, poses and frames: `mimic` (silver), `mimic_gold`, `mimic_arcane`, `mimic_dragon`. Now it must be seen from all eight sides:
  give the chest a plain, right back and sides in its own style (hinges, straps going round).
- **The lid is its mouth**: long uneven yellow-white fangs along both rims, wet dark red inside, a fat tongue; the eyes are two pale sick lights deep in
  the dark under the lid (fixed places: they may not twinkle).
- **The limbs are the horror**: two arms and two legs, far too long and too thin for it, grey-pink corpse skin, too many knuckles, knees and elbows
  a little wrong, big hands with long fingers and black nails, long bare feet. They come out from under the box. The arms reach the floor when it
  stands. It stands taller than a man: about 84 to 92 px from the foot row to the top of the shut lid (Knight 49, Ogre 60). Spindly, not a brute.
- Ordinary set for each suit: still, `idle` 8 (hangs between its limbs, breathing, a finger tapping, the lid lifting a crack), `walk` 8 (long, crooked,
  spidery strides on legs and knuckles), `attack` 8 (the whole chest thrown forward and down on its long legs, lid wide, JAWS SHUT on frame 3), `death` 8 (the
  knees go, the limbs fold up under it, it drops and tips, the lid breaks off its hinges; the last frame lies still: an empty broken chest and
  curled limbs, like a dead spider), `mimic_corpse_<dir>.png`. Cell 144, foot point (72, 136); bigger if it must (a multiple of 8, foot point always
  cell / 2, cell - 8, three pixels of air on every side).
- `wake` 12, **south only**, foot point and cell as the ordinary set: 0 the shut chest exactly as `public/sprites/chests/<suit>.png` cell 0 draws it, standing on the
  floor (its foot row = the foot row; compare pixel by pixel), 1 the lid up a crack: dark, two eyes, tips of teeth, 2 THE LID FLIES OPEN, all teeth and tongue, thrown
  forward, 3 JAWS SHUT, 4 long fingers feel out from under the box on both sides, 5 two hands flat on the floor, arms bent, 6 it heaves up, the box
  hanging between the shoulders, 7 one leg unfolds, 8 the other, swaying, 9 full height, 10 the lid wide open, howling, 11 nearly the still.
- Move clips, all eight views, one cell for all of them (as wide as the widest needs):
  - `tongue` 6: 0 rears back, the lid lifts, 1-2 loop, mouth wide, the tongue curled in it, trembling, 3 THROWN FORWARD, mouth as wide as it goes (the game draws the
    tongue from the middle of the mouth), 4 leans far back, hauling, mouth open, 5 JAWS SHUT
  - `shut` 6: 0 drops down onto folded limbs, 1-2 loop, shut tight, both hands clamped over the lid, shaking, 3 BURSTS OPEN, limbs flung wide, 4-5 loop, hangs open and
    exhausted, tongue lolling over the rim, panting
  - `spit` 4: 0 leans back, the box swells, 1-2 loop, shaking, coins showing between the teeth, 3 THROWN FORWARD, SPITS (no flying coins)
  - `crawl` 8, loop: low on all fours, belly of the box almost on the floor, all four limbs bent the wrong way, elbows and knees higher than the lid, scuttling fast
  - `pounce` 5: 0 crouched, gathered, 1 IN THE AIR, limbs spread, mouth wide (its lowest point stays on the foot row: the game lifts it), 2 LANDS, everything folded over the
    victim, JAWS SHUT, 3 worries it, 4 nearly the still
  - `arms` 6: 0 crouches, the lid bulges, 1 THE LID BURSTS OPEN as wide as it goes, 2-3 loop, planted wide, straining, mouth wide open upward, 4 JAWS SNAP half shut, 5 nearly the
    still. (Four more arms reach out of the mouth, up to 250 px long: the game draws them.)
- For those arms: `mimic_hand_open.png` and `mimic_hand_grip.png`, one strip each of eight pictures, cell 40, wrist at (20, 20), the hand pointing away from it to s, se, e, ne, n, nw, w,
  sw; same skin, big, long fingers; `open` reaching, `grip` closed round something about 18 px thick.
- Points the game needs, in `mimic_points.json` (px from the foot point, y up negative, for each of the eight views and each frame): the middle of the mouth in `tongue`, `spit`
  and `arms`; the top of the picture in every clip (for its health bar).

## Job 2: `treasure_goblin` (folder `goblin/`)

Grubbins the shopkeeper's no-good cousin (**Grubbins as he looks in the shop now**, the user's word: `public/sprites/shop/counter/grubbins.png`, 8 frames of 116 x 94, drawn by `grubbins/gob.py`; NOT the old `public/sprites/pixel/grubbins_s*.png` of July): the same skin, the same long torn ears,
nose, amber slit eyes and one gold tooth, but skinny and ragged: a black mask band over the eyes, patched trousers tied with rope, bare big feet, a torn
waistcoat too large for him. On his back a **patched sack bigger than he is**, bulging, something golden sticking out. He is never armed and never fights: he grins, and
he runs.
- About 40 px from the foot row to the top of his head from the south, ears wider than his shoulders; the sack rises over his head. Cell 96, foot point (48, 88).
- Still; `idle` 8 (shifts from foot to foot, looks over his shoulder, ears twitching, hugs the sack); `walk` 8 = **a flat-out run**: huge steps, knees high, leaning into it,
  the sack bouncing half a beat behind; `death` 8 (trips, the sack flies over his head and bursts at the seam, he lands on his face, coins and a crown roll out,
  one ear twitches; the last frame: flat on his belly, dazed, beside the burst sack; no blood); `treasure_goblin_corpse_<dir>.png` = that last frame.
- Attack: he has none. Still give `attack` 8 (the checks want it): he flinches, sack held in front of him.
- `pop` 9, **south only**, same cell and foot point: he sits in an open chest. The game draws the chest and cuts him off at its rim (30 rows above the foot row), so draw him whole,
  crouched on the foot row: 0 only the ears and the eyes are above row 30, 1 up to the chin, 2 up to the waist, both arms full of cups, chains and a crown, HE FREEZES, eyes wide,
  3 the same, one blink, 4 THE GRIN, gold tooth, eyes narrow, 5 knees up on the rim (from here on he is drawn whole, in front of the chest), 6 hops, in the air,
  7 lands low, 8 swings the sack onto his back, already looking sideways.
- `cheer` 4, south only, loop: the band has lost him; he looks back out of the way he left by, grinning, thumbing his nose.

## Job 3: the hideout, a room, and the map sign (folder `arenas/`; read `NOTES.md` 11b "arenas" and the headers of `bake.py`, `pack.cjs`, `rooms3.py`, `signs.py`)

- **`hideout`**: one new room in a new file `arenas/rooms4.py` (an `ALL4`, joined in `bake.py` like the others), sizes tall, w1, w2, w3, with the three ways out like every dungeon room (n, w, e).
  The treasure goblin's den, dug out under the dungeon: crooked timber props and planks over raw earth and old brick; a low, warm place. Everything in it is stolen: along the walls (never in the
  middle) heaps of coins, crowns, candlesticks, a portrait hung askew with a moustache painted on it, a suit of armour used as a coat rack, a harp, rolled carpets,
  barrels, a hammock, a barrel for a stove, washing on a line, patched curtains or crooked doors in the ways. Lanterns and candles in mismatched holders. Warm light, dark
  corners, few colours, the same big pixels and floor contrast as the other rooms.
- **The floor stays calm**: units stand and three chests stand in the middle (field 480 x 720; chests around x 128 to 352, y 317 to 330; the fire at 240, 396). Nothing tall there, no gold on the
  floor in the middle, light enough that dark units read on it and dull enough that gold chests do.
- Rules of every room: fits any window, no black bars, side walls and gates always on the screen, nobody walks over a door (leaves swing into the room and stand beside the way), nothing hangs cut off at the edge
  (`check/waycut.cjs`). The far way's lintel as in the other rooms (a body up to 62 px goes through).
- **The map sign**: `map` beside safe, ominous, treasure in `signs.py`: the same iron plate and point, trim of old parchment gold; on the felt a torn scrap of yellow map, **a dotted line winding across it to a red X**. It must be
  told from the other three at a glance at 56 px wide on a phone. `out/signs/map_<n|w|e>[_lit].png`, the other signs byte for byte as they are.
- Deliver in `arenas/out/bake/` and `arenas/out/signs/`, then pack into a folder of your own (`OUT=<your folder> node pack.cjs hideout`), not into `public/`. Pictures of the room shut and with all three ways open, at
  phone size and 1920 x 1080 (`arenas/mock.cjs` or your own sheet), with a Knight and a chest standing in the middle for scale.

## Before you report (all three)

- Look at every picture yourself, enlarged and at game size, on a dark and on a light floor: every view of every clip. `moncheck.cjs` for jobs 1 and 2 (`problems: none`).
- **One pass, with an honest list of weak points.** Fix what is plainly broken; do not start over for taste.
- Final message, short: folders, cells, foot points, frames per clip, heights, weak points, anything you added that was not asked for, anything you could not check.
