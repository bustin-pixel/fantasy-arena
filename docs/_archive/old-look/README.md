# The old look, archived 2026-12-26

A copy of the hand-drawn (vector) art the game wore before the pixel remake, kept when it was taken out of the game.
Nothing here is loaded, built, type-checked or tested. Every file is exactly as it stood in commit `9ed7c6f`, the last
one with both looks in it, under the path it had then. To see it running, check that commit out and switch
Settings > Pixel sprites off.

## What is where (all under `src/`)

| What | Where |
|---|---|
| Units and monsters | `assets/sprites.ts` (one `draw<Name>` each); `engine/MotionFx.ts` moved them |
| Arenas | `assets/arenaThemes.ts` |
| Chests | `assets/chestArt.ts` |
| Battle: bars, status icons, zones, campfire | `engine/Renderer.ts`, `assets/statusIcons.ts`, `components/BattleHud.tsx`, `CardTray`, `BattleUnitTip`, `BoonPickOverlay`, `RewardPanel`, `FloorLootReveal`, `ChestLoot` |
| Home | `components/gatehouse/`, `DungeonGate`, `DungeonVines`, `DungeonWall`, `ProfilePlate`, `CurrencyPills` |
| Collection, bag, equipping, unit info | `components/armoury/`, `UnitDetail` |
| Compendium | `components/compendium/` (`BookOverlay`, `splashArt`), `screens/CompendiumScreen.tsx` |
| Dungeon map | `components/atlas/`, `data/atlasBiomes.ts` |
| Forge and shop | `screens/BlacksmithScreen.tsx`, `ShopScreen.tsx`, `components/BlacksmithScene.tsx`, `GrubbinsScene.tsx`, `GrubbinsPixelScene.tsx` |
| Panels | `components/QuestBoardSheet.tsx`, `ProfileSheet`, `CommanderSheet`, `SettingsPanel`, `guide/GuideCard` |
| Icons | `components/ItemIcon.tsx`, `components/icons/` |
| The switch between the two looks | `state/settings.ts` (`pixelArt`), `hooks/usePixelArt.ts` |
| Styles | `styles.css` |

`GrubbinsPixelScene.tsx` needed the libraries `pixi.js` 8.19 and `pixi-filters` 6.1, which went with it.

Test files carry an extra `.txt` so the test run leaves them alone.

## `public/sprites/pixel/`

968 early pixel sheets the game had stopped using: the first four-view sets (`ne`, `nw`, `se`, `sw`) of the units that
were redrawn since, their fallen bodies, and the stocky Knight (`stout/`).

The old fallen bodies were archived earlier: `docs/_archive/corpseArt.ts`.

`blender/turret_*.png` (added 2027-01-02): the turret on a stone pedestal with a golden dome, which the Ancient Automaton still
built after the Engineer's had become sentries out of a crate. `turret.manifest.json` is its row of the manifest.
