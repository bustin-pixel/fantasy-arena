# treasure_goblin: what is in out/ (rebuild: `bash run.sh`, then `node check.cjs`)
Every frame is a 96 x 96 cell, foot point (48, 88), strips run left to right. Head top 40 px over the foot row; with sack and candles the south still is 63 px.
Eight real facings (s se e ne n nw w sw). Copy only `treasure_goblin*.png` (50 files); the rest of out/ is for looking at.
- `treasure_goblin_<dir>.png` still = idle 0 = attack 0 = attack 7 = death 0.
- `_idle` 8, loop: 0-1 weight on one foot, 2 over to the other, 3-5 looks over his shoulder and hugs the sack's rope, 6-7 back.
- `_walk` 8, loop, a flat-out run: 0 and 4 longest stride, 1 and 5 landing (lowest), 2 and 6 passing, 3 and 7 highest. The sack bounces a beat behind.
- `_attack` 8, a flinch, he hits nobody: 1 jumps with fright, 2 hauls the sack round, 3 down behind it with eyes shut, 4 peeps, 5 looks, 6 back up, 7 still.
- `_death` 8: 1 trips, 2 the sack flies over his head, 3 lands on his face, 4 the sack bursts, 5 crown and coins roll out, 6 = 7 dazed on his belly.
- `treasure_goblin_corpse_<dir>.png` = death 7. The burst sack, coins and crown are part of the picture.
South only, same cell and foot point:
- `treasure_goblin_s_pop.png` 9, plays once. Chest rim = 30 rows over the foot row, so for frames 0-4 show ONLY cell rows 0 to 57.
  0 ears and eyes, 1 up to the chin, 2 up with his arms full, FREEZES (hold it), 3 blink (short), 4 THE GRIN (hold it).
  5 knees up on the rim, 6 in the air, 7 lands low, 8 sack on his back, looks sideways: draw these whole, in front of the chest.
  His height is already in the frames (5 is about 29 rows up, 6 about 18): do not move him as well. 0-4 end above the foot row, hidden by the chest.
  The sack is first seen in 5; frames 0-4 show him with loot in his arms and no sack.
- `treasure_goblin_s_cheer.png` 4, loop: thumbs his nose, fingers and ears wiggle.
