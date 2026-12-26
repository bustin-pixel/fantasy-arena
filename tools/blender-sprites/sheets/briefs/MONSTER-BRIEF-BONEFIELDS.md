# Monster sprites: the second dungeon (The Bonefields)

Read, in this order, in the same folder as this file:
1. `SPRITE-BRIEF-COMMON.md` (the machine, the output contract, the owner's art rules, how to work)
2. `MONSTER-BRIEF.md` (how monsters are done; written for the first dungeon)
3. this file, which WINS wherever it differs from the other two.

## Where this stands

The first dungeon's monsters (Giant Rat, Zombie Shambler, Bloater boss, Bloatling, Slime, Slimeling) were
built with `MONSTER-BRIEF.md`, the owner looked at them and had them committed without changes. Their
builders are good templates: `tools/blender-sprites/zombie_shambler/`, `bloater/` (the boss),
`druid_beasts/variants/giant_rat.py`, `slime_knight/blob.py`.

This batch is The Bonefields: "a haunted barrow of the restless dead, and something older still
commanding them." Roster: Skeleton (done), Skeleton Archer, Ghoul, Bonecaller, the boss Abomination, and a
rare Lich. All are undead. They should look like one dungeon: bleached bone, grave rot, violet grave
magic, and sit beside the approved Skeleton (`public/sprites/pixel/blender/skeleton_*.png`) and
Necromancer (`necromancer_*.png`).

## SIZE: this changed today. Use these numbers, not the ones in MONSTER-BRIEF.md

After playing, the owner had every slim human family brought to ONE height. The roster's human height is
now **about 49 px tall facing south** in the 80 px cell: head or hood point on row 24, feet on row 72.
(Knight and Warrior 50 with plume, Mage and Cleric 47 to 48, rogues and archers 49, Skeleton 45, Ogre 55.)
- A human-sized monster stands 45 to 49 px. Hunched creatures stand lower by their posture, not by a
  smaller body.
- Keep natural proportions for the creature. Do NOT squash a body to make it "chunky": a build with a
  shortened torso and an enlarged head was tried today and rejected, because raised arms vanished into
  the head and hair and collars clipped through.
- A boss is painted at battlefield size in a **160 px cell, anchor (80, 152)**, about twice a human
  (the Bloater is 106 to 111 px tall and wide). The game's manifest marks it `authoredScale: 2`; you
  only need to report cell and anchor. Keep 3 px clear of the cell edge in every frame.

## Ranged monsters walk while they attack

Any ranged monster that walks on legs also needs the walking attack: 8 more strips,
`<id>_<dir>_walk_attack.png`, 8 frames, hit on frame 3 (56 files in all). Read `WALK-ATTACK-BRIEF.md`
in this folder and do it the same way the playable casters and archers did: the attack from the hips up
frame for frame, a shortened walk cycle under it, nothing reseated. A monster that floats or hovers and
does not move its legs needs none; say which you chose and why.

## Faults the owner caught today on other sprites (check yours for the same before reporting)

- An arm that disappears into the body or head during an attack (same colour, no outline or shade step
  between arm and torso; or the arm drawn behind the head).
- Hair, hood, collar or fur clipping through the head or an arm.
- One-frame flicker of small details (eyes, a hood's opening, trinkets, a bow string).
State in your report that you checked the attack and walking-attack strips in all eight views for these.

## Lineup

`lineup.png`: your unit's south-east still beside the game's Knight, Skeleton, Necromancer and Ogre
south-east stills (game files), same scale, 3x, hard pixels, on #3a3a40. For the boss add the Bloater
(`bloater_se.png`, a 160 px cell).
