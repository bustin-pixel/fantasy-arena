import type { ItemLoadout } from "@/types";
import { ITEM_SLOTS, parseItemKey } from "@/data/items";
import { RARITIES } from "@/data/rarities";

/** Three tiny gear pips (weapon ◆, armor ⬟, trinket ●), each lit in the
 *  equipped item's quality colour, or dark when the slot is empty. */
export function GearPips({ loadout }: { loadout: ItemLoadout | undefined }) {
  return (
    <span className="gear-pips">
      {ITEM_SLOTS.map((slot) => {
        const key = loadout?.[slot];
        const p = key ? parseItemKey(key) : null;
        return (
          <i
            key={slot}
            className={`gear-pip ${slot}${p ? " on" : ""}`}
            style={
              p
                ? ({ "--c": RARITIES[p.quality].color } as React.CSSProperties)
                : undefined
            }
            title={p ? p.line.name : `Empty ${slot} slot`}
          />
        );
      })}
    </span>
  );
}
