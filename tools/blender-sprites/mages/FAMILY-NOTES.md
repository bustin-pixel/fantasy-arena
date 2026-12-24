# The mage family — notes for the element agents

One script, `mage.py`, draws five units on ONE body: `mage` (plain), `fire_mage`, `ice_mage`,
`arcane_mage`, `electric_mage`. The plain mage is finished. The other four are a first pass.

## Render one element

```
cd "C:/Users/skyse/OneDrive/Documents/fantasy-arena-endless"
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup \
    -P tools/blender-sprites/mages/mage.py -- --element fire
```

`--element plain|fire|ice|arcane|electric` (default plain) writes `mages/out/<unit id>/`. A full run
takes about 15 s (all eight directions are rendered) and also rebuilds `mages/out/family.png` and
`mages/out/family_left.png`. While working: `--quick` (stills only), `--dirs se,ne`, `--anims attack`,
`--no-gif`. `--family` only rebuilds the two family sheets.

Look at, in `out/<unit>/`: `compare.png`, `ns_views.png`, `eight.png` (the eight stills in compass
order n ne e se s sw w nw, 4x, on dark and on sand), `lineup.png`, `preview.gif`, `all.gif` (eight rows:
se ne s e n sw w nw), and in `_views/`: `stills.png`, `zoom_<dir>.png` (8x), `sheet_<clip>.png` (every
rendered view of a clip, a row each), `<clip>_<dir>.png` (4x, one clip in one view), `at_1x.png`, `flicker_idle_se.png`.

## How mage.py is organised

1. **The per-element block** (top, between the two `####` banners). A key-by-key description of
   an entry, then one section per element under a `# ==== element: <name>` line: its hook functions
   (`head_<el>`, `ambient_<el>`, `cast_<el>`, optionally `death_<el>` and others) and its table
   (`FIRE = derive(PLAIN, {...})`). Whatever a table does not mention is inherited from `PLAIN`.
2. **The shared mage** (everything after `END OF THE PER-ELEMENT BLOCK`): body, proportions, rig,
   poses, timing, ray caster, shading, reports, output.

### Where an element agent edits

Only its own section: from `# ==== element: fire` down to the line before the next `# ====`
banner. Everything an element may change has a key or a hook there:

| what | key |
|---|---|
| palette | `ramps`, `outline`, `fx`, `eyes`, `new_colours` |
| hat: band, brim, tip, ornament | `hat` (`spine`, `tail_from`, `brim_r`, `tilt`, `droop`, `notches`, `band`, `patch`, `ornament`) |
| robe trim and sigil | `robe` (`hem`, `hem_band`, `panel`, `runes`, `clasp`), `decals`, `stamps`, `regions` |
| staff shaft and head | `ramps.wood` / `ramps.metal`, `staff.head` (a function returning geometry) |
| extra geometry (icicles, a chain…) | `extra_parts` (follows `"torso"`, `"head"` or `"staff"`) |
| ambient idle/walk effect | `ambient` |
| cast effect on the hit frame | `cast` |
| death flavour | `death`, `orb_dark`, `ramps.orb_dead` |
| a pose nudge for one element | `channels` (use sparingly; never the body's size) |

### What it must not touch

- The header, the `PLAIN` section (the other four inherit it), `derive`, the `ELEMENTS` line, and
  everything below the END banner.
- **This is enforced.** `SHARED.lock` holds a fingerprint of all of that. If it changes, the script
  stops before writing anything and says so. Undo the change. Only a change agreed for the whole
  family goes in with `--relock`, followed by a re-render of all five.
- Several agents share this one file: change it with small, targeted edits inside your own
  section. Never rewrite the whole file, and never reformat it.
- If a hook is missing, do not patch the shared code for your element: ask for the hook for all five.

## Measured facts of the shared body (the same for all five)

- Cell 80 x 80, alpha 0/255, no ground shadow. Anchor (40, 72): the centre line is between
  columns 39 and 40, the lowest pixel of every still is on row 72.
- Scale `S_PX = 42` px per model unit, fixed. It is never fitted to an element.
- Body without hat and staff, rows (height): s 39..72 (34), se 37..71 (35), e 37..72 (36),
  ne 41..72 (32), n 41..72 (32).
- With the plain hat: s 26..72 (47 px), se 23..72 (50), e 22..72 (51), ne 24..72 (49),
  n 25..72 (48). The game's current mage is 49 (se) and 48 (ne).
- se still columns 22..56. Smallest margin to the cell edge, plain mage: attack 5 px (s, frame 3,
  left), death 4 px (e, frame 5, left). The top margin on the cast is 18 px (plain) — a taller staff
  head or a bigger burst eats into it; the script prints the margins every full run.
- With the plain hat, the left views: nw 19..72 (54 px), w 23..72 (50), sw 20..72 (53) — the hat is
  where it is in the other views (top row 25); the extra height is the staff head, see below.
- Staff: RIGHT hand in every view, all eight. Picture side: s left, se left, e right (held in front
  of him), ne right, n right, nw right, w left (held in front of him), sw left.
  **Nothing is mirrored any more** — see "The eight directions".
- Pouch on his left hip, scroll case across the back from the right shoulder. One body: only the
  camera turns.
- Attack: hit on frame 3. Frames 0 and 7 are pixel copies of idle frame 0 (no pop). Death frame 0
  is idle frame 0, frame 7 is frame 6; the corpse is frame 7.

## The eight directions (true left-facing views, 2026-12-23)

`ALL_DIRS` lists eight views and `MIRROR` is empty: sw (315), w (270) and nw (225) are rendered from
the one body like the rest. Before, they were mirror images of se / e / ne, which put the staff in
his LEFT hand. The three left views come LAST in `ALL_DIRS` on purpose: the other five are computed
exactly as before (their 30 files a unit are byte-identical to the mirrored-era render; kept in
`out_before_trueleft/`, with `mage.before-trueleft.py` and `SHARED.before-trueleft.lock`).

What is keyed by view, and the left-view entries:

| table | nw 225 | w 270 | sw 315 |
|---|---|---|---|
| `VIEW_TWEAK` | `h_yaw 0, reach 1, gy 0, raise_ 0.05, fwd 1` | `h_yaw 14, reach 0.30, gy -0.38, raise_ 0.45, fwd 0.45` | `h_yaw 12, reach 1, gy 0, raise_ 0.20, fwd 1` |
| `FALL_DIR` (corpse falls away from the staff) | -1 (to the picture's left) | +1 | +1 |
| `HAT_LAND` | `(0.38, 0.12, 1)` | `(-0.36, 0.12, -1)` | `(-0.36, 0.12, -1)` |

- **The far side stands higher.** His right hand is on the FAR side of the body in nw, w and sw, so
  the staff is drawn about 6 px higher than in the near-side views (true perspective at a 30 degree
  camera; do not "fix" it). The price is headroom: the cast raise is tamed (`raise_` 0.05 / 0.45 /
  0.20 against 1.0 in se, e, ne), or the elements' bursts leave the cell.
- **w.** At rest the staff would stand straight behind him with only its head over the hat (an orb
  floating above his head). So he holds it in front of him, to the picture's left: `gy` moves the
  grip forward until the head is clear of the brim, `reach 0.30` keeps it near his centre line so
  it stays low and upright. The whole shaft shows; the foot is about 6 px above the hem's lowest
  point (far-side ground contact). The head turns 14 degrees to the camera, as in e.
- **sw.** Staff on the picture's left, beyond his shoulder; both eyes show (head turned 12 degrees,
  as in se). **nw.** Staff on the picture's right, beyond his shoulder; the lower shaft and the hand
  are behind the body and the scroll case.
- Element code keyed by view: electric `_el_side(C)` (the staff's side of the picture: -1 for
  s se sw w, +1 for e ne n nw), the chain-bolt sign (`180, 225`), and `_EL_CAST` entries for 225 /
  270 / 315 (the strokes leap outward, none rises more than 12 px). Fire: `_FIRE_TOP = 5` — no ember
  or fireball spark is drawn above row 5 (it only bites in the left views: the ember stream loses
  its last step and the fireball its two top sparks). Ice and arcane: nothing is keyed by view; their
  effects are 3D or screen-space and needed no change.
- Measured, left views (smallest margin to the cell edge, attack / death): plain 7 / 5, fire 4 / 5,
  ice 7 / 4, arcane 5 / 4, electric 4 / 4 — none below what the other five views already keep
  (plain 5 / 4, fire 4 / 4, ice 4 / 3, arcane 5 / 3, electric 4 / 4). No-pop 0 px in all eight
  views of all five. Idle flicker over a still picture 0.0..0.9 (the other views: 0.0..1.8).
- Known soft spots: ice w — the brim icicle at 50 degrees hangs right beside the single profile
  eye (`_ICE_BRIM` was chosen for the mirrored days; moving it changes s and se too). nw — little
  cast raise, the staff hand is hidden. w — the electric fork is thin edge-on (correct). Left-view
  casts rise less than the right-view ones.
- `out/<unit>/left_compare.png` (old mirrored beside new true, for sw, w, nw: idle 0, walk 2,
  attack 3, death 7) is built by `scratch/left_compare.sh`, not by mage.py.

## The walking cast (walk_attack, 2026-12-24)

A fifth clip, `<unit>_<dir>_walk_attack.png` (8 frames, all eight dirs). The game draws it in place of the attack
while a mage casts ON THE MOVE, at the same frame index, and may swap between the two at any frame.

- It lives in the shared part (search mage.py for `THE WALKING CAST`): `WA_BOB`, `WA_FEET`, `WA_SWAY / WA_TRAIL /
  WA_KNEE`, `walk_under()`, a few lines at the top of `pose()` and in the render loop. No element section was
  touched and no element needs a hook for it.
- From the sash up it IS the attack: `pose("walk_attack", f)` takes the attack's own channels (frames 0 and 7: the
  idle's first frame, as the attack does), runs the element's `channels` hook with `anim = "attack"` / `"idle"`,
  and only then lays the walk under it. The hooks see `C["anim"]`, `C["f"]`, `C["calm"]` exactly as in the attack,
  so every ambient and cast effect comes out as the attack's. **An element hook must never test for
  `"walk_attack"`: it never sees that name.**
- Under it: one cycle of the walk's feet (left lands on 0, right on 4), knees and hem sway. The step is about half
  the walk's and lands where the casting stance stands; the hem's rearward trail is cut to a third (the same clip
  plays while he backs away). Staff, arms, mantle, hat tip and pouch are the attack's.
- The bob is the walk's at half depth: one pixel down on frames 1 and 5. Those frames are cast with the body where
  the attack has it and the ground RAISED a pixel (`C["ground"]`), then the picture is moved down a pixel: the
  upper body is the attack's own pixels, one row lower. Frames 0, 7 and 3 (the hit) do not dip.
- The run prints, per view, the pixels that differ from the attack moved down by the bob, above the sash | below it
  (above: 0 in most views, at most 7 over the eight frames), and writes `out/<unit>/walk_attack_compare.png`
  (attack above walk_attack for s, se, e, n, w, 3x) and `walk_attack.gif` (attack beside walk_attack, eight rows).
- Proof kept: the 48 older files of each of the five are byte-identical to before (`out_before_walkattack/`,
  `mage.before-walkattack.py`, `SHARED.before-walkattack.lock`; `scratch/wa/check.cjs` is the independent check).
- Soft spots: from behind (n, ne, nw) and in w no boot shows, so the walk reads only through the hem and the
  one-pixel bob; here and there a boot shows as a single pixel under the hem.

## Rules that bite

- `C["calm"]` is true on every frame that shows the resting pose (idle, walk, attack 0 and 7).
  An ambient effect must test `C["calm"]`, not `C["anim"]`, or the attack pops. The script's
  no-pop check prints the differing pixels (must be 0).
- An ambient effect must loop over 8 frames (`C["f"]`, `C["ph"]`).
- Effects are drawn BEHIND the figure unless `front=True`.
- Staff head geometry is in staff space: origin at the grip, +Z up the shaft, the shaft ends at
  z = 0.335. Return `orb=(x, y, z)` — the point the effects and the glow start from.
- A hat spine thinner than radius 0.02 disappears between the rays. The bend is real 3D:
  check it in all eight views, it can point straight at the camera in one of them.
- At most 32 colours, three tones a material plus a rim, outline = the darkest shade of the unit's
  own hue. Take colours from the roster's master palette (`mages/study/pal.py` lists it by hue)
  and declare anything else in `new_colours`. The run prints the count and the strays.
- Flat things are thin edge-on (the electric fork in e and w): that is correct, leave it.

## State of each element

**plain (`mage`)** — finished: 28 colours, 1 outside the roster palette (`c4b5fd`, the unit's
accent). Known soft spots: in n and ne the hat is a dome with a nub (the cone is foreshortened);
in e the orb stands close to the brim; the corpse's bare head is large.

**fire (`fire_mage`)** — first pass: red palette, iron brazier with a coal, a hard-pixel flame,
one rising ember, five-point burst. 31 colours — one to spare. Still needs: the original's
jagged, scorched hem and its stream of embers; a hat of its own; a cast that reads as fire rather
than a star; a death (the flame guttering, smoke); the bare head on the corpse is brown and reads
as a sack — give `hair` a grey ramp or a hood line.

**ice (`ice_mage`)** — first pass: blue palette, pale frost trim, a three-shard crystal (flat
faces), falling frost, six-point burst. 29 colours. Still needs: the original's six radial spikes
and icicle hem; frost on the brim and shoulders; the teal sash is a placeholder; a death
(the crystal cracking); the crystal's facets flicker-checked in walk.

**arcane (`arcane_mage`)** — first pass: violet and gold, an orb floating in a gold ring, the
original's three orbiting motes, ring burst. 27 colours. Still needs: distance from the
necromancer and warlock purples (gold does some of it); sigils instead of plain runes; the
ring is thin edge-on in e; a death.

**electric (`electric_mage`)** — first pass: indigo and yellow, a brass two-tined fork, a crackle,
bolts on the cast. 29 colours, 2 outside the roster palette (`4338ca`, `fde047`: the unit's own
colours). Smallest attack margin is 3 px (s, frame 3: a bolt). Still needs: more distance from
arcane in the dark tones; arcs along the robe as in the original; a death.

For all four only the family stills, the attack sheet and one death sheet were looked at; idle
and walk were not checked frame by frame, and nothing was polished.

## Files

- `mage.py` — the script. `SHARED.lock` — the fingerprint of its shared part (`820af08df8ea` since the
  walking cast; `6cc017f060f2` since the true left views; before that `b37ada09fc5c`).
- `mage.before-walkattack.py`, `SHARED.before-walkattack.lock`, `out_before_walkattack/` — the state before the
  walking cast. `scratch/wa/` — its tools (`full.sh` renders the five and proves the 240 files, `check.cjs`).
- `mage.before-trueleft.py`, `SHARED.before-trueleft.lock`, `out_before_trueleft/` — the state before
  the true left views (mirrored sw / w / nw), kept for comparison.
- `gif.cjs` — builds preview.gif (current sprite above, new below). `study.py`, `study/` — contact
  sheets and measurements of the five current sprites, and the roster palette by hue.
- `out/<unit>/` — sprites (56 a unit: 8 directions x still, idle, walk, attack, death, corpse, walk_attack) and
  review pictures. `out/family.png` — the five side by side. `out/family_left.png` — the five in sw,
  w and nw.
- `scratch/` — review tools of the true-left pass (`sheet.cjs`, `rev.sh`, `proof.sh`, `measure2.cjs`,
  `left_compare.sh`).
