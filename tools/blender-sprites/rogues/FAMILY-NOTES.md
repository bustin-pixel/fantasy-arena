# The rogue family — notes for variant builders

Four units, ONE body: **rogue**, **outlaw**, **assassin**, **trickster**. `rogue.py` is the shared body
(proportions, rig, poses, timing, ray caster, shading, output). Each unit is a small table in
`variants/<unit id>.py`. Whatever a variant does not set, it inherits from the Rogue's table
(`variants/rogue.py`). All four are finished.

Style rules: `../necromancer/STYLE-NOTES.md`. Sister families built the same way: `../mages/`, `../knight2/`.

## Render

Git Bash, from the game checkout (`fantasy-arena-endless`). Headless only; a full run is about 15 s.

```bash
BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$BL" -b --factory-startup -P tools/blender-sprites/rogues/rogue.py -- --variant outlaw
```

- `--variant rogue|outlaw|assassin|trickster` (default rogue) → `rogues/out/<unit id>/`
- `--quick` stills only · `--dirs se,ne` · `--anims idle,attack` · `--no-gif`  (any of the first three is a
  *partial* run: no roster-palette report, no sheets of all eight, no gif, no family sheet)
- `--family` only rebuilds `rogues/out/family.png` and `family_1x.png` from the four rendered folders
- `--probe` prints where the parts land in each still · `--dbg-px se,attack,4,33,35` prints what won that pixel
  (region / group / depth) and its neighbours
- `--relock` see "The lock" — **not for variant builders**

A full run writes the 48 game files (`<id>_<dir>.png`, `<id>_<dir>_{idle,walk,attack,death}.png`,
`<id>_corpse_<dir>.png`, eight directions) and the review sheets:

| file | what to look at |
|---|---|
| `compare.png` | current sprite, then new, for se and ne; 4x on dark and on sand |
| `eight.png`, `at_1x.png` | the eight stills at 4x; and at the game's size beside the current two |
| `lineup.png` | the se still beside necromancer, orc, mage, warlock, knight |
| `corpses.png` | the eight corpses |
| `_views/stills.png`, `_views/zoom_<dir>.png` | stills at 4x; one still at 8x |
| `_views/sheet_<anim>.png` | one clip, all eight directions, 3x |
| `_views/<anim>_<dir>.png` | one clip in one direction, 5x, frames 0-3 over 4-7 |
| `all.gif` | everything moving, a row a direction |
| `attack_compare.png`, `attack.gif` | the old double slash above the stab, view by view (3x); the stab in all eight views (4x). Built by `node tools/blender-sprites/rogues/attack_sheets.cjs rogue outlaw assassin trickster` from `out_before_stab/` and `out/` |
| `../family.png`, `../family_1x.png` | the four units' se, ne, s, n stills side by side |

Read the run's report too: colours used (limit 32), colours outside the roster palette that are not in
`new_colours`, alpha values, body height against the current sprite, the no-pop pixel counts, margins,
flicker.

## The lock

`SHARED.lock` holds a fingerprint of `rogue.py` + `variants/rogue.py`. Every run checks it first and
**stops before writing anything** if either file has changed. So: a variant builder edits **only
`variants/<own id>.py`**. If the run stops, undo the change to the shared files.

A change that the whole family needs (a new key, a bug in the body) is made once, deliberately, with
`--relock` — after which **all four** variants must be re-rendered. Ask for it; do not do it for the
sake of one unit.

### Relocked 2026-12-24: the outlaw's coat hangs flat behind him

The owner's fix ("the outlaw's butt is jutting out"): his coat skirt is the family's cloak sheet hung from the
belt, as deep behind as in front, and its back trailed out with the hem in the walk and the blows. Flattening
only the back needed two things the body did not have, so `cloak_shape()` got them, both **off unless a
variant asks**: the cloak key `r_back` and the pose channel `sway_b` (see Keys and Hooks). The same edit went
into the archived `rogue.before-stab.py`, because the game still ships the old double slash as
`<id>_<dir>_attack_slash.png`. Locks: `SHARED.lock` 78e537498497 → 6cdfe4b1641b, `SHARED.before-stab.lock`
7662c612ee09 → 75660764c90b. Proved after the change: rogue, assassin and trickster render byte-identical to
the game's copies, 56 of 56 files each (48 from the stab build, the 8 slash strips from the slash build).
Backups: `rogue.before-coat.py`, `SHARED.before-coat.lock`, `variants/outlaw.before-coat.py`,
`variants_before_stab/outlaw.before-coat.py`, `out_before_coat/`, and the before-stab pair in `scratch/coat/`.

Outlaw (`variants/outlaw.py` and the same lines in `variants_before_stab/outlaw.py`): `SK_R_BACK` =
(0.102, 0.109, 0.142) — the back's depth at the belt, just under it, at the hem (it was the front's 0.102,
0.120, 0.178); `SK_BACK_WALK` = 0.040 — in the walk the back hangs that much less far back than the hem's
0.052 ± 0.012 and keeps the swing; `SK_BACK_SWAY` = 0.30 — in a blow the back takes 30% of the hem's sway back.
`_skirt_d()` undoes the shallower back so the coat's decals (seams, vent, trim) stay where they were.
The hem depth is fussy: 0.142 gives a straight back edge in the e and w stills; 0.143 and up puts a 1 px
step in it, 0.137 and down nicks the e edge.

**Rebuilding the slash strips** (there was no runner): `scratch/coat/run_slash.py` runs `rogue.before-stab.py`
with `variants_before_stab/` and `SHARED.before-stab.lock`; `scratch/coat/r.sh slash <id> <out dir>`. Its
`<id>_<dir>_attack.png` are the game's `<id>_<dir>_attack_slash.png`; the outlaw's are copied, renamed, to
`out/outlaw/slash/`. `scratch/coat/cmpgame.sh` compares a render with the game's copies, `verify.cjs` checks
the cell contract, `scope.cjs` lists every changed pixel box, `coat_compare.cjs` writes `out/outlaw/coat_compare.png`.

## How rogue.py is organised (top to bottom)

1. options, `derive`, geometry helpers (`tube`, `superellipsoid`, `sweep`, `loft`, `ring`, `band`, `grid`,
   `plate`, `merge`, `moved`, `mirrored`, `rot`, `xform`, ...)
2. the variant loader, `BASE`, `V` (the merged table), the lock, paths, image i/o, `family_sheet`
3. the contract (cell 80, feet on row 72, `TOP_ROW` from the variant), the palette and `REGIONS`
4. the model: torso, hips, tunic skirt, belt, hood, mantle, cloak (`cloak_shape`, recomputed every frame),
   optional coat skirt (`coat_shape`), arms, legs, the two daggers (`dagger_parts`), the variant's extra parts
5. decals (strap, buckle, cuffs, fold lines, trims, the variant's own)
6. poses: `CARRY` (how each view holds the daggers), walk, the attack tables (`ATK_BODY`, `ATK_CLOAK`, `ATK`,
   `STAB_DEFAULT` / `STAB` for the hands' poses, `HAND_SEQ` for their timing, `STREAK`), death (`LIE`, `LAY`,
   `FALL`), `channels`, `pose`
7. ray casting (`cast`), `despeck`, `FX`, shading (`shade`, which also draws the thrust's streak), `seat` (per-view scale so every view is the same height)
8. the render loop, the reports, the output

Model axes: X = side (+X is his LEFT, the right hand is −X), −Y = front, Z = up.

## What a variant file is

Plain Python, run with the kit in its namespace (`math`, `np`, the geometry helpers, `derive`, `xform`,
`lerp`, `ease`, `hash1`; and by the time a hook runs: `FX`, `project`, `px_up`, `CELL`, `BOT_ROW`, `RI`,
`EYES`, `TIP`, `VIEW`, `UPV`, `colour_of`). It must define `VARIANT = dict(...)`. Dictionaries merge key by
key over the Rogue's; anything else replaces.

### Keys

- `unit` — the game's unit id (file names and the output folder).
- `top_row` — the hood point's row in the current se still (feet are on 72). 24 for all four since 2026-12-24; before that rogue 19, outlaw 20,
  assassin 22, trickster 24. The whole body is scaled to it in every view; do not change it.
- `outline` — darkest shade of the unit's own hue; `line` — the line where one part stands before another.
- `ramps` — name → (shadow, base, light, rim): `cloak`, `hood`, `mantle`, `lip` (the hood's edge round the
  face), `trim`, `inside` (cloak lining; its base tone only shows where it lies open, on a corpse), `void`
  (the face), `tunic`, `sleeve`, `trouser`, `leather`, `boot`, `bracer`, `glove`, `metal`, `blade`, `edge`,
  `wrap`, `coat`. `None` falls back: hood/mantle/coat/trim → cloak, sleeve → tunic, bracer → leather.
  The Rogue sets `lip`, `sleeve`, `bracer` explicitly, so set them yourself.
- `fx` — the five effect tones `dim2 < dim < outer < mid < core`.
- `eyes` — `col` (inner pixel), `out` (outer pixel), `hot` (inner, outer on the blow), `dim` (going out in
  death), `shape` (`wide` | `slant` | `dot`), `gap`.
- `trail` — the thrust's streak, four tones: the tail of the two lines, their middle, their bright end beside
  the hand, and the tick ahead of the point.
- `new_colours` — colours you use on purpose that are not in the roster palette (the report lists the rest).
- `hood` — `w`, `h`, `depth`, `peak` (height of the point), `peak_y` (tips it back), `lip`, `rings` (your own loft).
- `cloak` — `on`, `open` (degrees the front stands open), `top`, `hem` (height of the hem; higher = shorter),
  `back_drop`, `r_top` / `r_sho` / `r_hem` (half widths x, y), `r_back` (optional: the BACK half's own depth y at
  the same three heights; not set = as deep as the front), `notches` [(degrees, width, depth)], `folds`
  (count, depth), `fold_w`, `trim` (band height at the hem; needs a `trim` ramp).
- `mantle` — `on`, `drop`, `back`, `front`, `r`, `rag`, `teeth`, `trim`.
- `coat` — `None`, or a skirt from the belt down: `hem`, `r`, `open`, `back_drop`, `notches`, `trim`.
- `strap` (`on`, `slope`, `z`, `w`), `belt` (`buckle`, `pouch`), `boots` (`cuff`).
- `dagger` — `len`, `w` (half width), `curve`, `guard`, `pommel`, `grip`; `dagger_l` — what differs in the
  LEFT hand's dagger.
- `carry` — per view angle (0 s, 45 se, 90 e ... 315 sw): `dict(R=(grip, blade dir, show), L=(...), c_open=deg)`.
- `stab` — the attack's hands, only what differs from the family's (see "The attack"). Per view angle, or
  `"*"` for every view: `dict(cock_r=, cock_l=, land_r=, land_l=)`, each `(grip, blade direction[, show])` in
  **model space** (−Y is his facing line, whatever the view), or the string `"carry"` (that hand waits in its
  own carry: the trickster's raised right blade). Also `seq=dict(R={frame: (from, to, how far)}, L={...})` to
  time a hand differently, and `streak=dict(len, off, lead, short, back, back2)`. Changes the attack only.
- `regions` — extra shading regions `(name, ramp, vote weight, t0, t1, rim?)`.
- `extra_parts` — function → `[(name, geometry, region, follow)]`, follow = `pelvis` | `torso` | `head` |
  `dag_r` | `dag_l`.

### Hooks

- `decals(names, rest, reg) → reg` — paint marks in rest space (a band, a patch, a seam).
- `channels(C, anim, f, view_deg) → C` — nudge one frame's pose channels (see `base_pose` for the names).
  One channel exists only for this hook: `sway_b`, the cloak's BACK's own sway back and forth (same unit as
  `sway[1]`, eased in round the flanks). Not set = the back sways with the hem, as it always did.
- `ambient(fx, P, C)` — idle and walk only (`C["calm"]`); 8-frame loop; **draw nothing on frame 0**.
- `attack(fx, P, C)` — flavour on each stab (the streak itself is shared). `P["stab"]` is `None`, or on frames
  3, 4 (left) and 5, 6 (right) a dict: `side` (`l` | `r`), `age` (0 on the landing, 1 the frame after), `px` (the
  pixel where the point LANDED), `u` (the thrust's direction on screen, unit), `front` (the point is in view:
  pass it as `front=`), `tip`, `dir`, `land`. Draw from `px` along `u`. `death(fx, P, C)` likewise.

`fx`: `px`, `disc`, `ring`, `line`, `sparkle`, `at(world point) → pixel`, `seen(world point)` (not behind the
figure — test it before drawing at a blade's point), `front=True` to draw over the figure.
`P`: `tip_r`, `tip_l`, `hand_r`, `hand_l`, `chest`, `hood_c`, `belt`, `eyes`, `view`, `stab`. `C`: `anim`, `f`, `calm`.

## What a variant must not touch

Proportions, the rig, the poses and the timing, the attack's body and beats (a variant may only re-place its
hands through `stab`), the death, the light, the shading thresholds, the cell contract — all in `rogue.py`. If a variant needs one of them changed, that is a
family change (see the lock).

## The rules (they all bite)

- Cell 80×80, feet on row 72, centred on x = 40; alpha only 0 or 255; hard pixels; ≤ 32 colours a unit;
  1 px outline in the darkest hue; three tones plus rim; light from the upper left, fixed on screen.
- Same body height as the current sprite (that is `top_row`).
- Must read on dark (#3a3a40) **and** on sand (#b39a6e). A near-black cloak needs its rim tone and some
  value range, or it is a hole on the dark ground.
- Eight real views, nothing mirrored: the right dagger is in his right hand in all eight. Any difference
  between the two daggers must hold in every view (`dagger_l`).
- Blades are thin plates: edge-on where the flat does not face the camera.
- Frame 0 of idle, attack and death is the still; the attack's last frame returns to it (the report must say
  0 px). The last two death frames are identical. The corpse is the last death frame.
- The attack: a one-two stab, LEFT hand first (lands on 3, the game's hit frame), then RIGHT (lands on 5), back
  at the carry on 7; feet planted, no step or slide; ≥ 3 px margin left, right and top. Each thrust goes
  straight along his facing line, within his own width in s and n.
- No lifesteal wisps, no red tints. Ambient effects: small, hard-pixel, loop-clean. Stealth is the game's
  business: bake no transparency.

## What to look at, every round

1. `compare.png`: clearly better than the current sprite in se and ne?
2. `lineup.png`: does it sit with necromancer, warlock, orc?
3. `at_1x.png` and `../family_1x.png`: hood, eyes, cloak, two daggers at a glance — and can the four be
   told apart at the game's size?
4. `_views/sheet_*.png`, then `_views/<anim>_<dir>.png` for anything doubtful: every frame, every view.
5. The report: colours, undeclared colours, no-pop = 0, margins ≥ 3, death 6 = 7.

## The attack

A quick one-two stab. Frames: **0** the carry (the very picture of idle 0) · **1, 2** the left hand drawn back
to the hip, the torso coiled (left shoulder back) · **3** the LEFT stab lands — the game's hit frame · **4** the
left withdraws while the right is already driving · **5** the RIGHT stab lands, the shoulders swapped · **6** it
withdraws · **7** the carry again. The game shows 3 on the hit, then 4..7, 0, 1, 2.

- Body (`ATK_BODY`): per frame (drop px, shift, pitch, twist, roll, head yaw, head pitch). The twist swaps the
  shoulders (−24° on 3, +26° on 5); the hips take `HIP_TWIST` (0.20) of it over feet that never move; the
  head counter-turns to stay on the target; a 2 px dip on each landing.
- Hands: three named poses a hand — `carry` (the view's own), `cock` (drawn back to the hip, the point forward)
  and `land`. `cock` and `land` are written in **model space** and converted into each frame's torso space, so a
  thrust stays on his facing line however far the shoulders have turned. `HAND_SEQ` says which pose each hand
  is in, or between, frame by frame. `STAB_DEFAULT` holds the poses; `STAB[view]` what a view needs of its own:
  - **s**: a point held at the camera is a dot, so the waiting hand sits at the hip with the point forward and
    down, and each stab comes down-screen on its own side of his centre line, the flat of the blade up.
  - **n**: the thrusts go up-screen at head height, each past its own side of the hood (x = ±0.19, inside the
    cloak's width); the waiting hand is held wide of the cloak, the point up.
  - **ne, nw**: the near hand waits wide of the cloak; the FAR hand's stab shows only as the blade past the hood.
- The streak (`shade`, tones from `trail`): on each landing two hard lines beside the hand, trailing back from
  mid-blade (never from the point to the guard: that makes a trident), and a bright tick ahead of the point.
- `despeck` (attack frames only): a single blade pixel glimpsed through a chink in something much nearer takes
  its neighbour's colour.

Per variant: **rogue** venom drops flung ahead of each point; **outlaw** gold streak, sparks off each point,
and facing the camera his stabs come down the open front of the duster (`stab`); **assassin** violet streak
with no white in it, one pale spark a stab; **trickster** teal streak and spark, the short LEFT blade stabs
while the long right one waits in its raised carry (`stab`: `cock_r="carry"`), then comes down and forward.

## Measured (last full runs)

Rogue: all eight stills rows 19..72 (54 px; the current se sprite is 54 px, the current ne 51 px — the family's
rule is one height in every view). Colours: rogue 25, outlaw 21, assassin 19, trickster 23.
Attack margin (left, right, top) 3 px at the least in all four (the furthest streak tick or spark; the cell
clips effects at 3 px), death 7 / 9 / 12 / 10 px. Nothing in the attack draws below row 72.
No-pop: attack 0, attack 7 and death 0 against the still = 0 px in all eight views; death 6 = death 7.
Against the double slash it replaced (`out_before_stab/`): per unit exactly the 8 `<id>_<dir>_attack.png`
differ; the other 40 game files are byte-identical.

Weak points of the stab, known: in **s** the blade is foreshortened (a short bright blade low in front, the
speed lines beside it carry the read); in **ne** the left hand and in **nw** the right hand are behind the body,
so that stab is a blade jabbing out past the hood, not an arm.

## The grip, 2026-12-26

The user, on the Assassin: "sticking out the fist". The blades ran straight on from the forearm (a bend of 0 to 9 degrees on the
picture in the far hand of most views), and the Assassin's guard was too small and too dark to show. Now:

- every hand that shows has a bend of 39 to 60 degrees between forearm and blade ON THE PICTURE standing, 28 or more walking;
- `dagger` keys: `up` (how far the guard sits clear of the fist, default `BL_UP` 0.040), `guard_h` (its thickness, 0.034),
  `guard_reg` (its colours, "metal"). The Assassin has a pale "hilt" guard and gloves a step lighter; the Rogue and the
  Trickster a wider guard; the Outlaw only a new carry;
- `scratch/grip/want.sh <id>` prints the bends of a carry table view by view (`want_<id>.json`), `same.cjs` compares old and new.
- The slash build had to change with it (same carry, same guard). Its three older variants stood at `top_row` 19, 20 and 22, from
  before the family was resized; they are at 24 now, the height the game's strips have. Always render it in full: a run with
  `--anims attack` seeds the first and last frame differently and they no longer equal the still.
- Locks: `SHARED.lock` bdd50b17c7e6, `SHARED.before-stab.lock` 3ace5f9de64d. Backups: `before_grip/`, `out_before_grip/`.
- Left as it was then: a small patch of the Rogue's elbow through the cloak in a few stab frames (put right 2026-12-28, see the last section).

## Right side up, 2026-12-28 (approved: "this version of the rogues are good"; in the local game, without the run)

The owner, on the Assassin's run: "upside down here on the left but then theyre the right side up in the right ... adjust all
rogue family animations to coincide with dagger placement". From in front both blades hung point down from the fist, in the
stand, the walk, both attacks and the fall. Now both points are level with the fist or above it in every view and clip.

- `upright/up.py` lays the new hold over `moves/rogue.py` (stand, idle, walk, stabs, death, corpse, run) and `rogue.before-stab.py`
  (the crossing cut) in memory: no shared file and no lock was changed. `RIGHT_UP` holds where the blades point, one table for all
  four. `LOW`: the Trickster no longer carries his right dagger raised at the shoulder (the owner: "I dont like how he holds this dagger
  so far out to the right here, make it like the rest of the rogues"); he has the family's fists and the family's stab now. His blades
  stay one long, one short. `up.raised.py` and `out_raised/` hold him as he was.
- `bash upright/all.sh` draws all four into `upright/out/<id>/` (64 files a unit, the cut as `_attack_slash`, the run as `_run`), about
  40 s; `node upright/check.cjs` compares them with the still, the game's colours and the cell; `bash upright/u.sh stab <id> <out> --bends walk`
  prints, per view and hand, bend / degrees the blade points up on the picture.
- From in front and behind (s, n) the first try spread the blades out like wings; the owner: "more to his side like how he runs with
  them", "more forward from the N facing sprite". So in n both run straight ahead (up the picture, side by side), in s they stand steep
  and close at his sides (a blade aimed straight at the camera is a stub). `up.wide.py` is that first try.
- Point down only for the blow itself: a stab or cut straight at the camera (s, and the near hand in se and sw) comes down-screen.
- Installed with `node upright/install.cjs` (56 files a unit, without the run; the game's old ones in `upright/before_game/`); the run comes with the other runs.
  `moves/out/<id>/` still holds the run before this.

## The elbow stays under the cloak, 2026-12-28

The owner, with a picture of the Rogue's stab: "you can see the elbow coming through the cloak here". Built, taken out again while they were
still confirming the daggers, and put in once they had: "I just want the elbow to fix on the version of rogues i okayed with the daggers at
the side". So the game and `upright/out/` hold the approved daggers with the elbow under the cloth; `upright/out_before_elbow/` is the
version without it, `elbow/before/` the scripts and locks before, `upright/before_game/` the game's strips before the daggers.
The same lines are in `rogue.py`, `rogue.before-stab.py` and `moves/rogue.py`. Locks: `SHARED.lock` be3e3839be6f,
`SHARED.before-stab.lock` cafcbe159192, `moves/SHARED.lock` 8fa4de8bd7d4.
How it works: `tuck()` (before `pose()`) holds every arm vertex that would leave through the cloth just inside it (0.022), from 95 degrees round
from the front; the near forearms seen from behind (ne, n, nw) only from 110, or they vanish. Attack clips only. `TUCK_UNDER`: rogue and trickster
cloak + mantle, outlaw the mantle only (his coat has sleeves), assassin nothing (his narrow cape leaves the arms free; tucked they went thin).

## The Outlaw dodges, 2027-01-02

The owner: "animate the outlaw rogue dodging the silencer as well so its not just his body jumping side to side". `dodge/dodge.py` adds a layer on
top of the locked family (nothing shared is changed): `dodge_l`, `dodge_r` (a deep lean with the far foot out) and `duck`, eight views each, feet on
the spot. Installed with `check/install_moves.cjs outlaw <folder> dodge_l dodge_r duck`. Only his scene in the Rogue's Den uses them.
