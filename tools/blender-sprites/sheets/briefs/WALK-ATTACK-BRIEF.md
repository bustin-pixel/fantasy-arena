# The walking attack (walk_attack) for a ranged unit

Read `SPRITE-BRIEF-COMMON.md` (same folder as this file) first: it has the
machine, the output contract, the owner's art rules and the report format. This
file is the task.

## What the owner asked for

Ranged units in this game keep moving while they attack (they back away from
whatever gets close, or step forward, and keep firing). The game then draws the
attack clip while the unit's position slides, so the unit glides with its feet
planted. The owner had this fixed for the four archers and liked it, and has
now asked: "can we get all ranged units a walking while attacking like we did
the archers". You are adding that one clip to the unit(s) named in your task.

## How the game uses the clip (already wired, do not touch game code)

- Strip name: `<unit id>_<dir>_walk_attack.png`, 8 frames, 640 x 80, all eight
  dirs (s se e ne n nw w sw), same contract as the other strips.
- The game draws it IN PLACE OF the basic attack while the unit is attacking
  and moving, at the SAME frame index, and can swap between `attack` and
  `walk_attack` at any frame. The attack's hit frame is index 3 in both.
- It is used for basic attacks only (a unit stands still for an ability cast).
- One clip serves stepping forward and backing away: the unit keeps facing its
  target either way.

## What the clip must be

The reference is the archers' implementation, already approved. Read the header
note and the section "THE WALKING SHOT" in
`tools/blender-sprites/archers/archer.py` (search for `walk_attack`), then do
the same thing in your script in whatever way fits its structure:

1. From the hips up it IS the attack, frame for frame: same pose channels, same
   staff or weapon, same cast effects, flares and timing. Ideally the upper
   body comes out as the attack's own pixels, lowered by the walk's bob in
   WHOLE pixels on the frames the walk dips.
2. Under it, the walk: one whole walk cycle over the 8 frames so it loops from
   frame 7 to frame 0. For a robed unit the walk reads through the hem's sway,
   the feet showing under it and the bob, exactly as that unit's own walk does.
3. A shorter, quieter step than the full walk, staying inside the footprint of
   the attack stance, because the same clip plays while backing away. Cut down
   anything that trails behind a forward walk (cloak or robe streaming back).
4. Nothing is reseated: the figure stands where the attack stands, the anchor
   and feet row are the attack's, margins as the attack has them.
5. No new colours beyond what the unit already uses unless unavoidable (say so).
6. A unit that hovers or flies instead of walking: the same idea with its
   flying cycle (wing beat, hover bob) under the attack. If its attack already
   keeps that motion going so that a walk_attack would be the same picture, do
   not invent a difference: say so in the report and deliver no clip.
7. Whatever your script does to keep a face, eyes or trim steady in idle, walk
   and attack must cover walk_attack too.

## The safe-edit method (required)

1. Back up before changing anything: copy the script to
   `<script>.before-walkattack.py` and the output folder to
   `out_before_walkattack/` (inside your builder folder).
2. Prove the unchanged script reproduces the game's files: every
   `<unit id>_*.png` in `public/sprites/pixel/blender/` (48 a unit) must be
   byte-identical to your fresh render. If it is not, stop and report that.
3. Add `walk_attack` as a new clip. Do not change idle, walk, attack, death,
   the stills or the corpses.
4. Prove the 48 existing files of every unit your script draws are still
   byte-identical after your change. This matters more than anything else in
   the task. A family script with a `SHARED.lock` needs `--relock` once for a
   shared change: then re-render every unit of the family and prove all of them.
5. Write the 8 new strips into your builder's normal output folder next to the
   other strips. Do NOT copy anything into `public/`, do not edit the manifest,
   no git.

## Deliver

- The 8 `*_walk_attack.png` strips per unit.
- `walk_attack_compare.png` in the output folder: for dirs s, se, e, n, w the
  attack strip directly above the walk_attack strip, 3x, hard pixels, on
  `#3a3a40`. One per unit (a family may stack its units in one image).
- A report of at most 200 words per unit: what you built, the proof counts
  (reproduced n of 48 before; identical n of 48 after), per view how many
  pixels of the upper body differ from the attack moved down by the bob, any
  frame you are not happy with, anything you decided that was not asked, and
  what you could not check (you cannot watch it move).

One pass. No second round, no alternatives. Other builders are working in
sibling folders at the same time: write only inside your own builder folder,
and make sure no Blender process of yours is left running when you finish.
