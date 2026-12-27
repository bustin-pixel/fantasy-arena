# blob.py: adding a slime variant

`blob.py` draws every armless slime from one row of the `VARIANTS` table at the top of the file.
Three rows exist: `slime_squire` ("Slime Blob", the Slime Knight's), and for the first dungeon `slime` ("Slime") and
`slime_clone` ("Slimeling"). See "The Depths" at the end for what the last two added.

## To add one

1. Add a row to `VARIANTS`, keyed by the game's unit id (the id is the file name prefix and the
   default output folder, `out/<id>/`).
2. Run it: `BLOB=1 bash run.sh --variant <id>` (or `blender -b --factory-startup -P blob.py -- --variant <id>`).
3. Read the log. It prints the measured size of each still, the top and bottom row of every frame,
   a `WARNING` line for any frame that breaks the 3 px margin or goes below row 72, and the
   frame-equality counts (attack 0 and 7 against the still, death 6 against 7).

## The row

| key | what it is | slime_squire |
|---|---|---|
| `name` | display name, for the log only | Slime Blob |
| `width`, `height` | size at rest in px, outline included, fitted on the se still | 22, 20 (measured: 23 wide, 20 to 22 tall by view) |
| `pal` | `outline`, `deep`, `shade`, `body`, `lit`, `light`, `gloss`, `eye`, `shine` (hex, no #; `shine` may be `None`) | greens from the unit data and the Slime Knight's ooze |
| `eye` | one eye, (width, height) in px | (2, 3) |
| `eye_at` | where an eye sits on the dome, (side, height), 0..1 | (0.40, 0.50) |
| `lobes`, `skirt` | lobes of the foot; how far it spreads past the dome, as a part of the radius | 3, 0.20 |
| `lean` | how far the top sits forward of the foot | 0.14 |
| `crawl` | reach and gather of the walk, as a part of its length | 0.15 |
| `core` | draw a darker core through the gel | False |
| `bubbles` | bubbles rising in the idle | 2 |
| `drops` | drops thrown when it bursts | 4 |

A new variant normally changes `width`, `height`, `pal` and `eye`, and keeps the rest.

## Size

- The hand-drawn game draws the Slime Blob at 0.6 of `drawSlime`, 0.51 of the Slime Knight's body
  height. The pixel Slime Knight's body is 44 px (rows 29 to 72), so the blob was set to about 21 px.
  Scale other variants from the same hand-drawn ratios.
- The clips grow past the rest size. Measured on `slime_squire` over all eight views: the widest
  frame (death) is 32 px against 23 at rest (1.4x) and the tallest (death, the burst) is 25 px
  against 21 (1.2x). The attack peaks at 1.3x of the rest height in the model.
- The cell is 80x80 with 3 px clear left, right and top, and the ground on row 72: 74 px of width
  and 70 px of height at most. With the growth above, a variant at rest should stay under about
  52 px wide and 56 px tall, or the death and attack keys in `channels()` need smaller values for it.
  The warnings in the log say when a frame is over.
- The review sheets crop to the bottom middle of the cell for small blobs; `CROP` switches to the
  whole cell when `width` > 36 or `height` > 34.

## What does not scale by itself

These are drawn in fixed pixels, whatever the size:

- the outline (1 px);
- the gloss: a 2x2 window and one dot (in `shade()`); a blob twice the size probably wants a larger one;
- the bubbles (1 px each);
- the eyes: set `eye` in the row.

`core=True` has code but was switched off for `slime_squire` (at 21 px it swallowed the eyes); it has
not been looked at on a larger blob.

## Colours

`slime_squire` uses 8 colours: 0e3b23 008623 2b9d54 3ec46f 72dc98 a7f3c0 c9f9d8 17141f. The limit is
32 per unit. `72dc98` and the outline `0e3b23` are not in the unit data; they were added as a mid
tone and as the darkest shade of the same hue.

## Kept the same for every variant

Eight real views (the body turns under a fixed camera and light), no eyes from n, ne and nw, the
nearest point of the foot pinned to row 72 in every frame, frame 0 of idle and attack and frame 7 of
attack equal to the still, the corpse equal to the last death frame.

## The Depths: `slime` and `slime_clone`

Added as two rows. Everything they do differently is switched on by optional keys of the row; a row without them
(`slime_squire`) runs the old code path. Proved: the script before the change and the script after it both reproduce
the game's 48 `slime_squire` files (`public/sprites/pixel/blender/slime_squire_*.png`), pixel for pixel and byte for
byte. The script as it was is kept as `blob.before-depths.py`. Check again after any change:

    blender -b --factory-startup -P blob.py -- --variant slime_squire --out scratch/proof --no-gif
    node scratch/proof.cjs scratch/proof ../../../public/sprites/pixel/blender slime_squire     (wants 48 of 48)

| | slime | slime_clone | slime_squire |
|---|---|---|---|
| hand-drawn `drawSlime` scale | 1.0 | 0.7 | 0.6 |
| row `width` x `height` | 46 x 40 | 26 x 24 | 22 x 20 |
| measured at rest (by view) | 47-54 wide, 39-42 tall | 26-28 wide, 24-26 tall | 23 wide, 20-22 tall |
| cell / anchor | 80 / (40, 72) | 80 / (40, 72) | 80 / (40, 72) |

Size of the Slime: by the squire's ratio it is 21 / 0.6 = 35 px; by the hand-drawn knight (40 units tall, the slime 35)
on the 53 px human yardstick it is 46 px. It was set to 40: the top of it is level with a human's shoulder. At 40 the
widest frame (the death) still leaves 3 px or more at the sides of an 80 px cell; at 46 it would not, and the row
would need a 96 px cell (CELL is still a constant in the script).

Optional keys (all default to the old behaviour):

| key | what it does |
|---|---|
| `mesh` | (round, up) resolution of the dome; a big blob needs more than 40 x 22 |
| `profile` | the dome's profile exponent (2.5) |
| `skirt_pow`, `lob_pow`, `lob`, `lob3` | how low the foot's spread and its lobes stay, how deep the lobes are, and a slow third wave so that a wide foot or puddle is not a regular star |
| `eye_shape`, `eye_shut`, `eye_far`, `eye_far_shut` | a drawn eye, as rows of characters: `e` eye, `p` pupil, `s` shine, `k` dark rim, `.` nothing. Written for the eye whose inner corner is on the right, mirrored for the other. `eye_far` is the narrow shape for an eye seen edge-on |
| `pal`: `pupil`, `core`, `core2` | pupil colour; the core seen through the gel and its middle |
| `core_z`, `core_size` | height of the core in the dome; (half width in radii, half height of the dome, size of its middle) |
| `gloss`, `gloss_flat`, `gloss_dir` | the window of light as (dy, dx) offsets, the same for the puddle, and the direction on the dome that carries it |
| `bubble_at` | a list of (side, size in px, phase): more bubbles, in their own columns |
| `attack="slam"` | a real blow for a slime that fights |
| `drop_far`, `drop_size` | how far the burst throws its drops and how big they are |
| `beside` | roster units for `lineup.png` (the monster lineup: their se stills from the game, then every blob, 3x) |

Rules the drawn eyes follow (they exist because of flicker):

- An eye rides one fixed point of the surface (two vertices and a weight found on the dome at rest), so it never hops
  from vertex to vertex as the body deforms.
- Whether an eye is shown, which way it is mirrored, whether it is the narrow shape and how far it is moved in from the
  edge of the body are decided once a view, on the still, and held for every frame of every clip of that view. Shown
  and narrow are read off the model, so a view and its mirror view agree. The log prints the decision for each view,
  and `NOT ALL ON THE BODY` if a shape could not be placed whole.
- From the hit to the burst the eyes are shut (two frames), then gone: they never change for a single frame.

Also only for rows with these keys: the gloss stays on the dome (never on a spread foot), the foot takes no "light"
tone, the foot's shade is cleaned into a band, a tone that stands as one pixel or as a line one pixel wide is
absorbed, a bubble inside the core is drawn quietly, and attack and death frames are not shaded with the frame before
them in mind (in the big moves that left streaks). `core=True` now draws the core by darkening what is in front of it
one tone (its middle two), and the puddle keeps a darker stain.

Colours: `slime` 11 (041f0d 052f17 07401f 08502a 0a6130 0f823b 16a34a 4fca66 c4f5a6 b9d334 0d0b12), `slime_clone` 9
(0b3d1e 12893d 16a34a 22c55e 62dd6a a6ee84 e2fbc4 b9d334 0d0b12). The unit colours are 16a34a and 22c55e; b9d334 (the
eyes) is the old pixel Slime's eye colour.

## Half again as big: `blob_big.py` (the rares, 2026-12-27)

`blob_big.py` reads `blob.py`, patches it and draws the rare Slime at 1.8 (`--unit slime`, cell 144, foot point 72,136) and
`slime_grown` at 2.16 (cell 176, foot point 88,168) into `out_big/`. `blob.py` itself is unchanged, so the Slimeling and the
squire are too. At `--factor 1 --cell 80` it still gives the 48 pictures of the 80 px Slime, pixel for pixel.

- Same mesh, fit, light and colours. Drawn anew, because they are stamped in pixels: the eyes, the window of light, the bubbles
  (rings now), the light along the rim (2 px). The outline stays 1 px.
- `slime_grown`: the same foot and face; `FAT` swells the dome over the foot, the core is larger, two more bubbles.
- `settle` and `pieces` remove patches of a tone that are too small to stay, and in a loop hold on to those that were there:
  that is what keeps a big body from twinkling.

Its moves: `../boss_moves/slime_rare_moves.py` (gulp, belly, spit, bounce, call; both units) into `../boss_moves/out_rare/`.
