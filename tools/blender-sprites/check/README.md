# Check tools

Scripts that look at the game the way a player does, in an invisible Edge. They drive the local game at
`http://127.0.0.1:5288/` (dev server "quests-dev"). Pictures land in `shots/`, frames in `fr_<name>/` (both git-ignored).

Start the invisible browser once, in the background, and stop it when done:

    "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --remote-debugging-port=9444 \
      --user-data-dir="<scratchpad>/edgeprofile" --no-first-run --mute-audio --disable-background-timer-throttling about:blank

Then `PORT=9444 node cdp.cjs <script>` from this folder. One script at a time per port; for two at once start a second
browser on 9445 with its own `--user-data-dir`.

| script | what it does |
|---|---|
| `ent.cjs` | films entrances in the real arena (or, with `LEAVE=n\|w\|e` and `BAND="knight:200:330;..."`, the band going out): `LIST="dire_wolf:90:0;grizzly:240:900"` (unit : x roll : ms), `ROOM=1..4\|boss`, `DUN`, `W`, `H`, `K="x,y,w,h"` crop, `DUR`, `DT`, `SC`, `COLS`, `TIMES`, `OUT` |
| `rooms.cjs` | every room, ways shut or open: `ONLY=wilds`, `OPEN=1`, `W`, `H`. Needs `stage.html` copied to `public/mockups/` |
| `play_b.cjs` | plays a dungeon by itself: `DUN`, `W`, `H`, `LV`, `FLOORS`, `PICK`, `BOSSMIN`, `TAG` |
| `play_end.cjs`, `play_first.cjs`, `play_last.cjs` | the end of a boss floor, a first clear, a normal floor or a defeat, frame by frame |
| `play_rec.cjs` | records a run |
| `bossfilm.cjs` | one big move of a boss, frame by frame, with the time each frame took to paint: `DUN`, `MOVE`, `AND`, `TIER`, `LV`, `GEAR`, `DECK`, `SEED`, `TAG` |
| `play_tier.cjs` | plays a dungeon's boss floor in one mode and records it: `DUN`, `TIER=Normal\|Hard\|Elite`, `BOSSMIN`, `LV`, `BSPEED`, `TAG` |
| `fell.cjs` | a slain boss keeps the way it fell while its killer walks round it: `UNIT`, `OUT` |
| `foes.cjs`, `card.cjs`, `ruler.cjs` | faces: every box on the dungeon cards (`ONLY`), one real card (`DUN`, `MET`, `CLEARED`), and where a head sits in its sprite (`IDS`) |
| `faces.cjs` | every playable unit's face in each small square; with `PICK=1` (and `PART=0\|1`) the heads under a ruler, for `FACES` |
| `tray.cjs` | the reserves at any windows while placing, then a fight at the first: `TAG`, `SIZES="393x682x3;820x1180x1"`, `DECK`, `PLACE=0` |
| `desk.cjs` | the Compendium's desk at five sizes, while the Archivist talks and after; `STILL=1` with `AGAINST=<tag>` counts the pixels that changed since that run |
| `forge.cjs` | the Forge at rest and scrolled at six sizes, with what moved; `WORK=1` also films an order given while scrolled |
| `sheep.cjs` | a Mage turning `WHO` into a sheep, back again, and one that dies as a sheep; `DX`/`DY` where the Mage stands, `FILM=240` for a clip |
| `edges.cjs` | a battle's first moment at `SIZES="440x763x3"` (the user's phone): are the side walls on the screen? `DUN` |
| `leave.cjs` | the band leaving by a side way, one row a room: `ROOMS="depths:depths2;bonefields:bonefields4"`, `LEAVE`, `W`, `H`, `TIMES` |
| `shop.cjs` | Grubbins' shop at rest and scrolled at seven sizes, with what moved; `AGAINST=<tag>` counts the pixels that changed at rest since that run |
| `endsheet.cjs` | a contact sheet of a recorded run: `TAG`, `TIMES`, `CUT`, `SC`, `COLS`, `OUT` |
| `sheetr.cjs` | any pictures side by side: `ITEMS="path\|x\|y\|w\|h\|scale;..."`, `COLS`, `OUT` |

Without a browser: `hits.cjs` holds the picture in which each unit strikes or lets go of its shot and writes it into the manifest (`install.cjs` asks it for a new one), `tips.cjs <out.png> 3 <ids>` shows where each shot leaves its unit, with a ruler, `flicker.cjs <id>` lists small marks that vanish or show for one frame of a loop, `install.cjs <id> <folder>` puts a finished creature into the game, `install_moves.cjs <id> boss_moves/out <clip>…` a boss's big moves, `squeeze.cjs <files>` stores pictures small with every pixel the same, `mkgif.cjs <fr folder> <out.gif>`
makes a GIF of filmed frames, `lineup.cjs <out.png> <scale> <ids>` stands creatures side by side on one ground line, `gifchk.cjs <gifs>` checks GIFs are whole.
