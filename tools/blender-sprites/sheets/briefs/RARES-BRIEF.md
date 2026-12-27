# The nine rares: half again as big, and the poses of their new moves (2026-12-27)

The user: "I would like to increase how big the rare encounters are" and "I want them to be strong and hard to kill".
The nine are approved figures. **You change their size and you add poses. You do not restyle anything**: same model, same
colours, same proportions, same weapon in the same hand. Read `SPRITE-BRIEF-COMMON.md`, `MONSTER-BRIEF.md` and the part on
your rare in its dungeon's brief first: every rule there holds (eight real facings, nothing mirrored, weapon in the right hand in
all eight, blades edge-on from straight in front or behind, swings end level, no flicker, no one-frame details).

## 1. Bigger

| id | folder | now (S view) | factor | cell of the ordinary clips | foot point |
|---|---|---|---|---|---|
| slime | `slime_knight/blob.py` (its big slime) | 50x39 in 80 | 1.8 | 144 | 72,136 |
| slime_grown | the same slime, fatter with what it has taken in | - | 2.16 | 176 | 88,168 |
| lich | `lich/` | 47x61 in 80 | 1.5 | 120 | 60,112 |
| apex_beast, apex_beast_rage | `wilds_bears/` | 48x79 in 112 | 1.27 | 144 | 72,136 |
| wildheart | `wildheart/` | 66x67 in 96 | 1.5 | 144 | 72,136 |
| archmage_rare | `archmage/` | 46x46 in 80 | 1.5 | 120 | 60,112 |
| ancient_automaton | `ancient_automaton/` | 56x60 in 80 | 1.5 | 120 | 60,112 |
| eclipse_herald | `spire_herald/` | 66x60 in 80 | 1.5 | 120 | 60,112 |
| penitent | `cathedral_penitent/` | 44x55 in 80 | 1.5 | 120 | 60,112 |
| silencer | `den_silencer/` | 42x54 in 112 | 1.5 | 168 | 84,160 |

- **Render the model at the larger scale; never enlarge a finished picture.** The pixels stay as big as everybody's, so there
  is room for more of them: folds, links, bark, teeth. Outlines stay one pixel.
- Whatever the model stamps in fixed pixels (eyes, scars, teeth, stitches, glints, glyphs) grows with him: an eye of two
  pixels becomes one of three. Look at the face first, next to the old one enlarged. This is where it goes wrong.
- A cell that turns out too small gets the next multiple of 8 (three pixels of air on every side in every frame); foot point always
  (cell / 2, cell - 8). Say so in your report.
- Everything he has now, under the same file names as in his present `out` folder: still, idle, walk, attack, walk_attack
  (if he has one), death, corpses, all eight views, same number of frames. And his **entrance strip(s)** in `enter/`: the
  ones named in the table of section 3, redrawn at the new scale, same frames in the same order; the cell grows by the factor.
- First prove that your copy of the model at factor 1 redraws the installed pictures byte for byte (or say what differs).

## 2. The poses of his moves

Each clip: all eight views, one strip `<id>_<dir>_<clip>.png`, frames side by side, **one cell size for all his move clips** (as
wide as the widest needs, a multiple of 8, foot point (cell / 2, cell - 8)). "loop" = these frames are shown in turn for a second or
more, 0.2 to 0.3 s each: small, living differences, nothing that comes and goes. Capitals = the moment it happens; make that
one unmistakable, with the whole body behind it. The first frame grows out of the still and the last one is nearly the still
again, because the game cuts straight between them. Big, readable silhouettes: these are watched on a phone. **No light, smoke, sparks, rings,
shadows on the floor or flying things in the pictures** (the game draws those), except glow that sits on the body itself.
How a clip is made from an approved model without touching it: `boss_moves/bandit_moves.py` (patches the source, adds
poses). Put yours in `boss_moves/<id>_moves.py`, output in `boss_moves/out_rare/`.

**slime** (and the same for `slime_grown`)
- `gulp` 5: 0 sinks and spreads, 1 a dark maw opens towards where it faces, 2 reared up, the maw as wide as it goes, 3 SNAPS SHUT
  over somebody, 4 settles, round and fat
- `belly` 4, loop: round and fat, wobbling; the game draws a unit (about 36x50 px, half see-through) over the middle of it,
  so the body must be at least 56 wide and 60 high there, and calm inside
- `spit` 3: 0 squeezes itself thin in the middle, 1 THE MAW BURSTS OPEN, 2 falls back, wobbling
- `bounce` 7: 0 squashed, 1 squashed flat, trembling, 2 SHOOTS UP, drawn long, 3 a ball in the air, 4 drawn long, coming down,
  5 SPLAT, very flat and wide, 6 nearly itself (in the air its lowest point stays on the foot row: the game lifts it)
- `call` 5: 0 dips, 1-2 loop, shivering in waves, 3 SWELLS as something runs into it, 4 nearly itself

**lich**
- `raise` 4: 0 both arms start up, 1-2 loop, arms wide and high, staff high, robe stirring, 3 STAFF THRUST UP, head back
- `strike` 5: 0 staff lifted, 1-2 loop, lifted high in both hands, 3 ITS FOOT SLAMMED ON THE FLOOR, he is bent over it, 4 holds
- `crumble` 5: 0 staggers, 1 his knees go, 2 the robe falls in, bones tumble, 3 A HEAP, skull on top, 4 the heap lies, eyes out
- `rise` 6: 0 the heap stirs, eyes light, 1 bones draw together, 2 the skull lifts, 3 the robe fills, 4 up, bent, 5 nearly the still
- a thing of its own: `soul_jar` (still, idle of 8 and `soul_jar_corpse_s.png`, south only, cell 80, foot point 40,72): a jar of bone and dark
  glass, about 26x32 px, his violet light turning inside it; broken it is shards and a stopper

**apex_beast**
- a second full set, `apex_beast_rage` (still, idle, walk, attack, death, corpses): the same bear in a rage: eyes burning red (bigger, a
  hot middle), hackles up along the back, lips drawn off the teeth, the fur a little darker and redder. The moves below: normal set only, but
  in `rage` the eyes burn from frame 1 on
- `rage` 5: 0 head low, 1 rears up, 2-3 loop, ROARS at the sky, shaking, 4 drops onto all fours
- `slam` 7: 0 gathers itself, 1 rears, 2-3 loop, at full height, both paws over its head, 4 BOTH PAWS SLAM DOWN, 5 stays low, 6 nearly the still
- `swipes` 6: 0 left paw drawn back, 1 LEFT PAW ALL THE WAY ACROSS, 2 right paw back, 3 RIGHT PAW ACROSS, 4 up, both paws high, 5 BOTH DOWN AHEAD

**wildheart**
- `heart` 6: 0 hands go to its chest, 1 the bark cracks open, 2-3-4 loop, wide open, the golden heart bare and beating, 5 closes
- `raise` 5: 0 both hands down to the floor, 1-2 loop, arms in to the elbows, straining, 3 TEARS THEM UP, arms high, 4 holds
- `sap` 5: 0 drives both arms into the floor, 1-2-3 loop, light runs up its arms to the heart, 4 pulls them out

**archmage_rare** (whatever he holds stays in his hands)
- `summon` 4: 0 the book before him, 1-2 loop, the free hand (or the staff) draws circles, 3 THE HAND FLUNG OPEN
- `well` 4: 0 leans in, hand out, palm down, 1-2 loop, presses down on something that pushes back, 3 THE HAND SNAPS SHUT
- `clock` 4: 0 lifts the staff (or the book) up, 1-2 loop, holds it level over his head, turning a little, 3 STRIKES THE FLOOR
- `meteors` 5: 0 the book thrown open, 1-2 loop, looks up, arm to the sky, 3 THE ARM COMES DOWN, 4 holds
- `split` 4: 0 arms cross on his chest, 1 crossed, head bowed, 2 FLUNG WIDE, 3 nearly the still

**ancient_automaton**
- `beam` 4: 0 leans in, 1 its eye blazes, 2-3 loop, FIRING, braced, shaking
- `steam` 3: 0 draws its arms in, vents open, 1-2 loop, shaking, joints glowing
- `spin` 8 (south only), loop: the top half goes round once in the eight frames, arms straight out; the legs stand
- `overheat` 4: 0 lurches to a stop, 1-2 loop, slumped, arms hanging, joints and grille red-hot, 3 straightens
- `fist` 6: 0 the right arm comes up and points, 1 pointed, glowing at the wrist, 2 FIRED: no fist on the arm, thrown back by it, 3 waits, the
  empty arm out, 4 THE FIST CLAMPS BACK ON, 5 nearly the still
- `ancient_automaton_fist.png`: the fist alone, flying away from him, eight frames (s, se, e, ne, n, nw, w, sw), cell 48, its middle at 24,24

**eclipse_herald**
- `discs` 6: 0 a golden disc in one hand, a violet one in the other, 1 wound back, 2 THROWN, 3-4 loop, empty hands open, waiting, 5 CAUGHT, one in each hand
- `swap` 4: 0 hands out to either side, gold light in one palm, violet in the other, 1-2 loop, his arms begin to cross, 3 CROSSED, the lights have changed hands
- `moon` 4: 0 arms start up, 1-2 loop, holds up something heavy over his head, 3 lets it go, arms apart
- `ring` 4: 0 hands together, 1-2 loop, bent over the light between his palms, 3 ARMS FLUNG WIDE

**penitent**
- `call` 4: 0 lifts his chained hands, 1-2 loop, head back, cries out to the sky, 3 BOTH FISTS DOWN
- `feathers` 6: 0 the wings fold round him, 1-2 loop, wrapped up, trembling, 3 THE WINGS BURST OPEN, 4 wide, leaning back, 5 draws in hands and wings: come back
- `pray` 5: 0 onto his knees, 1-2-3 loop, kneeling, hands folded, head bowed, 4 looks up, arms apart
- `guilt` 5: 0 both wrists drawn back, 1 THROWN FORWARD, 2-3 loop, leans back and hauls on two chains (the game draws them from his wrists), 4 nearly the still
- `fall` 7: 0 crouches, wings up, 1 THE WINGS BEAT DOWN, he leaves the floor, 2 in the air, wings wide, 3 falling, wings swept back, 4 HITS THE FLOOR on
  one knee, wings flung wide, 5 stays down, 6 nearly the still (in the air his lowest point stays on the foot row: the game lifts him)

**silencer** (the blade's grip as it is now: it was fixed at the user's wish)
- `thread` 4: 0 draws a red thread off his glove, 1-2 loop, holds it taut before the mask, 3 low, about to go
- `stab` 4: 0 the blade drawn back high, 1 STABS, arm and blade in one line, 2 holds it there, 3 nearly the still
- `smoke` 4: 0 a black pellet in his left hand, 1 the arm up, 2 THROWN AT THE FLOOR, 3 the cloak over his face
- `doubles` 4: 0 draws the cloak round him, 1-2 loop, shivering, 3 THE CLOAK FLUNG WIDE
- `hush` 4: 0 a finger to the mask, 1 the other arm back, a small black knife in it, 2 THROWN, 3 the arm all the way through

## 3. Entrance strips (in `public/arenas/fx` now; the code that plays them is `src/engine/Entrance*.ts`, read-only for you)

apex_beast_s_wake; wildheart_s_heart; ancient_automaton_parts, ancient_automaton_s_core; eclipse_herald_dark, _light, _s_merge;
penitent_s_fall; silencer_s_reveal. Slime, Lich and Archmage have none (they use their ordinary pictures). In the report: the old and
the new cell of each, and every distance in the entrance code that has to grow with it (file, line, now, new).

## 4. Check, then report

- `moncheck.cjs` on the ordinary set (`problems: none`), and look yourself at: every still old (enlarged) beside new; the face in all eight views;
  every move clip in all eight views on one sheet; idle and walk for anything that shows in one frame only. A loop may not twinkle.
- Nothing goes into `public/` or `src/`; no git; no packages. At most three Blender processes at once. Do not write this PC's folder names into any file that could be committed.
- **One pass, with an honest list of its weak points.** Fix what is plainly broken (clipping, missing arm, blade the wrong way), do not start over for taste.
- Final message, short: folders, cells, foot points, frames per clip, how high he stands from the south now (rows above the foot row), the entrance numbers, where in each clip a
  hand / mouth / eye / wrist is that the game has to draw from (sprite px from the foot point, for each of the eight views: only what section 2 says the game draws), weak points.
