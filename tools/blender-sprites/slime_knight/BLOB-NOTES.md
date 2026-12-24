# blob.py: adding a slime variant

`blob.py` draws every armless slime from one row of the `VARIANTS` table at the top of the file.
Only `slime_squire` ("Slime Blob") exists. `slime_clone` ("Slimeling") and the boss `slime` are not built.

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
