# Summon entrances — design mockups

Until this, every summon arrived the same way: MotionFx's small hop and dust
puff beside its summoner. Nine entrances were mocked up, one per summon, each
shown in the battle view and in a close-up with a "Today" toggle for comparison:

| # | Entrance | Who | What it does | Outcome |
|---|---|---|---|---|
| 1 | **Grave Rise** | Skeleton (Necromancer, Bonecaller) | the ground cracks open on a violet glow; the skeleton claws up out of the hole, wobbling, dirt flying and violet wisps rising | **built** |
| 2 | **Hellfire Rift** | Void Imp (Warlock) | an upright oval of fire tears open; the imp steps out, growing and burning from black into its colours; the rift snaps shut with a flash and embers, leaving a scorch | **built** |
| 3 | **Spirit Bloom** | Spirit Wolf (Druid) | leaves and motes spiral in to a point and flash; the wolf forms as a pale glowing spirit, then the leaves scatter and fall | **built** |
| 4 | **Charge In** | Boar (Hunter) | the boar barrels in from behind the Hunter, kicking up dust, skids to a stop with skid marks and a dirt spray, then snorts | **built** |
| 5 | **Crate Drop** | Turret (Engineer, Ancient Automaton) | a supply crate falls and squashes, bursts into boards and sparks, and the turret ratchets up out of it with a glint | **built** |
| 6 | **Goo Fling** | Slime split, Bloatling, Slime Squire | the blob arcs out of its parent, lands with a splat and jiggles; a puddle and drips mark the way | **built** |
| 7 | **Split Off** | Mirror Image (Archmage) | the image slides out of the Archmage, washed blue, with a white shimmer band rising through it, ripples and sparkles | **built** |
| 8 | **Pack Arrives** | Dire Wolf (Dire Alpha's howl) | sound rings come off the Alpha's head; the wolves lope in from either side and skid to a stop | **built** |
| 9 | **Final Bloom** | Dryad (Wildheart's death) | a sprout and bud push up, pink petals open flat on the ground, and the dryad rises out of the flower in a gold glow | **built** |

The pick was **"Build all nine"**. It is built as `src/engine/SummonFx.ts`
(memo + drawing, presentation only), wired into `src/engine/Renderer.ts` and
`src/engine/MotionFx.ts`. Spec: `src/engine/__tests__/summonFx.test.ts`.

## How the build hooks into the sim

- `Unit.spawnedBy`: the uid of the unit whose kit spawned it. Stamped in
  CombatSystem's `flushSpawns` from both `spawnUnit` closures. Nothing in the
  sim reads it, and the determinism digest doesn't include it.
- Who gets an entrance: by defId, only while `phase === "battle"`, and only if
  it is a real summon (`SUMMONED_UNIT_IDS`) or has `spawnedBy`. Dire wolves and
  dryads are also ordinary wave monsters; without `spawnedBy` they keep the
  drop-in.
- The kits' old summon flashes (Warlock rift ring, Engineer slam at the
  turret, Druid / Slime / Bloater / Archmage frost burst) are tagged
  `look: "summon"`, so the flat shape is no longer drawn but the sound plays.

## How the build differs from the mockup

- **Positions come from the kits**, not the mockup's fixed layout: run-ins come
  from the far side of whoever made the summon (a Hunter's boar from behind
  the Hunter); with no maker to go by, from behind the summon itself. Goo and
  the Mirror Image start at the spawner's position as it stood that frame.
- **The howl** is drawn once per Alpha (it spawns two wolves), off its head,
  sized by its battle scale. It follows the Alpha as it moves and turns: in a
  real fight the Alpha often turns right after howling, and rings left where
  its head had been came off its tail.
- **The Wildheart's gold glow** is drawn once per death (it leaves two dryads).
- **HP bars and status icons** wait until the body has settled (0.2s for the
  Mirror Image up to ~0.6s for a dryad).
- **Pixel art** can't be scaled without smearing, so it skips the imp's growth
  and the squash/stretch. The clipping, tints and everything around the body
  still play.
- **A summon killed mid-entrance** drops its body motion and falls like
  anything else; its ground marks and particles finish.
- **Reduced motion**: summons just appear (no entrance, no pop).
- **Already on the field** when the battle screen opens (or after a long gap /
  backgrounded tab): just there, nothing replays.

## Timings (seconds from the summon's first frame)

| Entrance | Body hidden until | Body settled | Tail (marks / particles) |
|---|---|---|---|
| Grave | 0.04 | 0.54 (rises 52px) | hole fades 0.8–1.5 |
| Rift | 0.08 | 0.38 (scale 0.4→1) | rift shuts 0.4–0.52, embers to ~0.8 |
| Spirit | 0.10 | 0.30 (glow fades by 0.64) | leaves fall to ~1.34 |
| Charge | — | 0.30 + 0.18 skid | dust and skid marks to ~1.5 |
| Crate | 0.28 (crate lands 0.20) | 0.52 | boards and sparks to ~0.83, glint 0.5–0.8 |
| Goo | — | 0.30 + 0.18 squash + jiggle to 0.7 | puddle fades 0.9–1.8 |
| Split | — | 0.30 slide | shimmer to 0.48, ripples to ~0.76 |
| Lope | — | 0.34 + 0.18 skid | dust and skid marks to ~1.5 |
| Bloom | 0.26 | 0.60 (rises 48px) | petals fade 0.9–1.6 |
