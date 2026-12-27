# The mimic: files, frames, foot points
Suits: `mimic` (silver chest), `mimic_gold`, `mimic_arcane`, `mimic_dragon`; same limbs, poses and frames. Strips in `out/`, frames side by side. Views: s se e ne n nw w sw.
Foot point = (cell / 2, cell - 8). **Ordinary set and wake: cell 144, foot (72, 136). The six moves: cell 176, foot (88, 168). Hands: cell 40, wrist (20, 20).**
Ordinary: `<id>_<dir>.png`, `_idle` 8, `_walk` 8, `_attack` 8 (jaws shut on frame 3; 0 and 7 are the still), `_death` 8 (6 = 7 = `<id>_corpse_<dir>.png`).
**`<id>_s_wake.png`** 12, south only: 0 the shut chest (the room's `chests/<suit>.png` cell 0, pixel for pixel, bottom on the foot row: that picture's (40, 72) is our foot point) · 1 lid up a crack, eyes,
tips of teeth · 2 LID FLIES OPEN · 3 JAWS SHUT · 4 fingers feel out from under the box · 5 hands flat · 6 heaves up · 7 one leg · 8 the other · 9 full height · 10 howls · 11 nearly the still.
Moves, `<id>_<dir>_<clip>.png`, all eight views (loop = shown in turn while it lasts):
- `tongue` 6: 0 rears back · 1-2 loop, tongue curled, trembling · 3 THROWN FORWARD, mouth widest, no tongue drawn: the game's starts at the mouth point · 4 hauls · 5 JAWS SHUT
- `shut` 6: 0 drops onto folded limbs · 1-2 loop, hands clamped over the lid · 3 BURSTS OPEN · 4-5 loop, exhausted, tongue out
- `spit` 4: 0 leans back, swells · 1-2 loop, coins between the teeth · 3 SPITS (no flying coins drawn)
- `crawl` 8: loop, low on all fours, elbows and knees above the lid
- `pounce` 5: 0 gathered · 1 IN THE AIR, lowest point on the foot row: lift it yourself · 2 LANDS, jaws shut · 3 worries it · 4 nearly the still
- `arms` 6: 0 lid bulges · 1 BURSTS OPEN · 2-3 loop, straining, mouth wide · 4 SNAPS half shut · 5 nearly the still
**Mouth**: `mimic_points.json` → `mouth[clip][view][frame]` = [x, y] from the foot point (y up is negative) for tongue, spit, arms; the same in all suits. From behind (ne n nw) the mouth is hidden by the chest: draw tongue and arms under the sprite there.
**Health bar**: `top[clip][view][frame]` = highest pixel; the dragon chest has horns, so it has its own list, `topDragon`.
**Hands** `mimic_hand_open.png`, `mimic_hand_grip.png`: 8 pictures, pointing away from the wrist to s se e ne n nw w sw; skin tones, dark to light, for the arms you draw: 1a1118 (outline) 594852 86727a b0a0a0 d8ccc6.
In a wide pose the nearest hand or foot may reach up to 4 px below the foot row, never more: crawl, shut, arms, pounce and death are drawn a few pixels higher in the views and frames that need it. The last frame of tongue, pounce and arms is within 1 px of the foot row, so it goes back to the still without a hop. The hands stay put in the attack.
Height of the still above the foot row: 90 px facing south, 92 facing north (top of the lid); in the other views the camera shows more of its length: 105 to 116.
Made by `run.sh` (Blender): `geo.py`, `chestbody.py`, `mimic.py`, `poses.py`. Checks: `check.cjs`, `cmp0.cjs`, `steady.cjs`, `feet.cjs`, `floor.py`. Points: `points.cjs`.
