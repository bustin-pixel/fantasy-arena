# Collection + Bag — design mockups

Three ways to put the Bag (the item inventory) on the Collection tab. All
three were live in a 360×720 phone frame: open the bag, tap an item, then tap
a unit to equip it. Item names, effects, icons (`drawItemIcon`) and unit
sprites (`renderPortrait`) were the game's real ones; the player (owned
units, levels, items, gold) was made up. A ten-step "Jump all three to" bar
above the phones set every phone to one moment of the flow.

Shared by all three: every unit card shows **three gear pips** (weapon
diamond, armor shield, trinket circle) lit in the item's quality colour, and
owned units come first.

| Variant | What it did | Outcome |
|---|---|---|
| **1 — Bag Button** | a Bag button in the header (with a count of unworn items) opens the bag as a sheet; tap an item and the roster turns into a list of your units, each showing what would change | not built as a whole — its sheet and unit list are the ones the Armoury uses (below) |
| **2 — Bag Tray** | the bag is always open as a tray docked above the tabs; tap an item and the unit cards themselves light up as targets, so the tab never changes shape | not built (spec below) |
| **3 — Armoury** | the active warband stands on four stone pedestals beside a satchel hung on the wall, and is not repeated in the grid below; tap a unit to enlarge it with Info / Use (grid) or Info / Remove (pedestal); hold and drag to swap two pedestals; buttons 1 2 3 switch between three saved warbands; locked units show a padlock and price | **built** |

The pick was **3 — Armoury**. It is built in PR #76 as:

- `src/screens/HubScreen.tsx` — the Collection screen: state, filters, the
  bars, buying, equipping, the toast lane above the tab bar.
- `src/components/armoury/ArmouryScene.tsx` — the pedestals, plaques, the
  satchel, the warband buttons and hold-and-drag; `ArmouryCard.tsx`,
  `ActionBar.tsx`, `GearPips.tsx`, `PortraitCanvas.tsx`.
- `src/components/armoury/BagSheet.tsx` (the bag) and `EquipMode.tsx` (the
  unit list while holding an item) — both first drawn for variant 1.
- `src/meta/armoury.ts` (warband rules: Use, or Swap when a second
  Legendary can only replace the first; placing; slot swaps; the stat change
  an item makes) and `src/meta/inventory.ts` (who wears an item, free
  copies, giving or moving one).
- Save v19 in `src/state/persistence.ts`: `warbands` (three) plus
  `activeWarband`; `deck` mirrors the active warband. Gear is stored per
  unit, so it follows a unit into any warband.

## How the build differs from the mockup

- **Unlock asks first.** Tap Unlock and the bar becomes "Spend Ng? No /
  Yes"; Yes buys it with the unlock fanfare. Short of gold, Unlock says how
  much is needed. The mockup bought on the first tap.
- **The old Collection's Auto-fill, Randomize and Clear are gone.**
- **Filters open on Owned**, and the Rare / Epic / Legendary chips now work,
  combining with Owned / All (the mockup's rarity chips did nothing).
- **An emptied warband stays empty**, across a reload too.
- **Info opens the existing unit detail panel.**
- **Sounds**: tap, select, equip, deny, open/close, the swap shuffle, the
  fanfare. The mockup was silent.
- **Idle loops keep their phase** through re-renders with `usePhaseLock`
  (it sets each animation's `startTime`); the mockup used a shared `--now`
  CSS clock for the same thing.
- The bag sheet is portalled to `document.body` and closes with ✕, a tap on
  the scrim, or Escape.

## 1 — Bag Button (not built)

From the mockup harness (`public/mockups/collection-bag.html`, since
deleted). Today's Collection layout — title, "Your Warband" row of four
numbered cards, then the roster — with a gold **Bag** button in the header
whose corner badge counts unworn items. The bag sheet and the
holding-an-item list are built (as `BagSheet` and `EquipMode`); only the
header button was unique:

```css
.bagbtn { position: relative; display: flex; align-items: center; gap: 6px; height: 40px; padding: 0 13px 0 9px; border-radius: 13px;
  border: 2px solid #f5b301; background: linear-gradient(180deg, #2c2118, #191209); color: #f5b301;
  font-family: "Grenze Gotisch", serif; font-size: 16px; font-weight: 700;
  box-shadow: inset 0 1px 0 rgba(236,227,207,.1), 0 0 18px rgba(245,179,1,.22), 0 6px 14px rgba(0,0,0,.5); }
.cnt { position: absolute; top: -8px; right: -8px; min-width: 19px; height: 19px; padding: 0 5px; border-radius: 10px; background: #f5b301;
  color: #1a140d; font: 700 10.5px/19px "Trebuchet MS", sans-serif; text-align: center; border: 2px solid #17100a; box-sizing: content-box; }
```

## 2 — Bag Tray (not built)

From the same harness. The bag never closes: it is a tray docked between the
scrolling roster and the tab bar (gold top border). Idle, it shows "Bag",
Weapons / Armor / Trinkets chips, "N unworn", and one sideways-scrolling row
of 50px item icons, each with a "×N" count (faded when every copy is worn).
Tap an item and the tray shows what you hold ("Equipping · weapon" or
"Moving · worn by …", its effects, "N left", Done) while **the grid itself
becomes the target list**: owned cards get a pulsing dashed gold outline and
a one-line change ("+4 DMG", or "Swap · +4 DMG" when it replaces an item);
a unit already wearing it says "Wearing"; locked units fade to 28%. Toasts
sat above the tray (bottom 150px) instead of above the tab bar.

```css
.dock { flex: 0 0 auto; border-top: 2px solid #f5b301; background: linear-gradient(180deg, #2a1e13, #130d08); padding: 6px 10px 8px;
  box-shadow: 0 -8px 18px rgba(0,0,0,.55); z-index: 2; }
.dh { display: flex; align-items: center; gap: 6px; }
.dh b { font-family: "Grenze Gotisch", serif; font-size: 17px; color: #f5b301; margin-right: 2px; }
.dh span { margin-left: auto; font-size: 10px; color: #9aa3ad; }
.drow { display: flex; gap: 7px; overflow-x: auto; padding: 7px 0 0; scrollbar-width: none; }
.di { position: relative; flex: 0 0 50px; padding: 0; border: 0; background: none; border-radius: 9px; }
.di.all { opacity: .5; }                                  /* every copy worn */
.di .n { position: absolute; right: -2px; bottom: -2px; font: 700 9px/13px "Trebuchet MS", sans-serif; color: #1a140d;
  background: #f5b301; border-radius: 7px; padding: 0 4px; border: 1.5px solid #17100a; }
.dheld { display: flex; gap: 9px; align-items: center; min-height: 71px; }   /* the held item, same content as EquipMode's banner */

@keyframes tp { 0%,100% { outline-color: rgba(245,179,1,1); } 50% { outline-color: rgba(245,179,1,.35); } }
.uc.target { outline: 2px dashed #f5b301; outline-offset: 1px; cursor: pointer; animation: tp 1.2s ease-in-out infinite; }
.uc.dimmed { opacity: .28; }
.dl { font-size: 8.5px; font-weight: 700; color: #7fd28a; line-height: 11px; white-space: nowrap; }   /* the change line on a card */
.dl.sw { color: #f5b301; }                                /* "Swap · …" */
.dl.wr { color: #9aa3ad; }                                /* "Wearing" */
```

The change line came from comparing the unit's resolved HP and damage with
and without the item (`resolveItemMods` multipliers on the unit's base
stats):

```js
// L = loadouts by unit; key = held item key
function change(L, def, key) {
  const s = slotOf(key), a = stats(def, L[def]), b = stats(def, { ...L[def], [s]: key });
  const short = a.dmg !== b.dmg ? `${b.dmg > a.dmg ? "+" : ""}${b.dmg - a.dmg} DMG`
              : a.hp !== b.hp ? `${b.hp > a.hp ? "+" : ""}${b.hp - a.hp} HP` : "Equip";
  return { short, down: b.dmg < a.dmg || b.hp < a.hp };
}
// on each owned card while holding:
//   wearing it already            -> <span class="dl wr">Wearing</span>
//   slot taken by another item    -> class "target", <span class="dl sw">Swap · ${short}</span>
//   slot empty                    -> class "target", <span class="dl">${short}</span>
//   not owned                     -> class "dimmed"
```

The pick of the Armoury over the tray kept the bag as a sheet behind the
satchel and the equip step as a full unit list (variant 1's), which shows
each unit's current item and the full before → after.
