# Pixel roster: the shared style rules

Measured from `public/sprites/pixel` (study.py / study2.py in this folder), not
guessed. These are the rules the new necromancer follows, and where it goes past
them on purpose.

## The frame

- Cell 80 x 80, RGBA, alpha only 0 or 255. No anti-aliasing, no dithering, no
  soft glow, no baked ground shadow.
- Feet anchor (40, 72): the lowest pixel row is 72 in every still of every unit.
- A standing body is about 46 px tall. The current necromancer's body, outline
  included, is rows 26..72 (47 px); its staff reaches row 22.
- Strips are 8 frames, 640 x 80.

## Build and camera

- Stocky: big head or hood, short body, about 3 heads tall. Hands and feet are
  2-4 px clusters.
- Camera roughly 20-30 degrees above the horizon (measured from the priest's
  halo and the mage's hat brim), so you see a little of the top of things.
- Light from the upper left. The lit side is the left and the top.

## Line and tone

- A 1 px outline all the way round, in the DARKEST SHADE OF THE UNIT'S OWN HUE,
  never black: necromancer #1b1531, warlock #380400, knight #1b2d4d, skeleton
  #392925, mage #161b23.
- Cloth is mostly one flat base tone. Folds are 1 px darker lines, and a small
  lighter patch sits on the lit side. Three tones a material, four at most.
- Where one part crosses another there is a 1 px dark line between them.
- Details are clusters, not single stray pixels: a 3-5 px skull, two-pixel eyes,
  a belt one or two rows thick.

## Colour

- 21-32 colours a unit.
- The whole roster's master palette is 298 colours (over the 80 x 80 stills).
  Units share their darks: #241f2e, #17141f, #2a2636, #0d0b12.
- Roster violets: #1b1531 #312748 #38195d #4b3175 #4f2d79 #704698 #8158ab #8752ae.
  Bone: #6f6a55 #a89e7f #ded4b4. Wood and leather: #3a2718 #5d3b2e #8a5a42
  #5b3f26 #7d5a36.

## Motion

- Idle moves 100-800 px a step in the current sprites, mostly a 1 px bob.
- Walk is a 1-2 px bob with the legs swapping; attack is the big one and may
  reach row 10.

## Where the new necromancer goes past the roster (on purpose)

- A rim light on the right and top edges (#8158ab), and an edge light on the
  key side, so the dark robe keeps a contour on the dark floor.
- Real volumes under the flat tones: a cowl with a lip and a hollow, a ragged
  mantle, sleeves, a tattered hem. Tones come from the form, so they stay put
  from frame to frame instead of crawling.
- A hard-pixel glow: a 1 px halo (#4f2d79) around the soul-flame, a second ring
  (#38195d) on the cast. Still alpha 0/255.
- Two colours outside the master palette, both the unit's own from
  `src/data/units.ts`: accent #a78bfa (eyes, flame) and body #3b2a52 (robe base).
- Breathing in whole pixels, hem and mantle flutter, a flame that flickers on a
  loop, a cast with a wind-up, a flare on frame 3 and a settle.
