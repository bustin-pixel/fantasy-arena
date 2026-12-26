import type { ItemLoadouts } from "@/types";
import { describeItemKey, parseItemKey, type ItemKey } from "@/data/items";
import { RARITIES } from "@/data/rarities";
import { getUnitDef } from "@/data/units";
import { availableCount, holdersOf } from "@/meta/inventory";
import { equipDelta } from "@/meta/armoury";
import { ItemIcon } from "@/components/ItemIcon";
import { PortraitCanvas } from "./PortraitCanvas";

export interface EquipProps {
  itemKey: ItemKey;
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  /** Owned units to list, in display order. */
  units: string[];
  /** The active warband (rows get a "Warband" tag). */
  deck: string[];
  levelOf: (defId: string) => number;
  /** The row that just received the item (a brief green ring). */
  flash: string | null;
  onGive: (defId: string) => void;
  onDone: () => void;
}

const stars = (n: number) => "★".repeat(n);

/** Item-first equip: the Bag closed into this. A sticky banner names the item
 *  (or "Moving", when every copy is worn) and each owned unit gets a row with
 *  what it wears in that slot and what the item would change. */
export function EquipMode({
  itemKey,
  items,
  loadouts,
  units,
  deck,
  levelOf,
  flash,
  onGive,
  onDone,
}: EquipProps) {
  const p = parseItemKey(itemKey);
  if (!p) return null;
  const slot = p.line.slot;
  const free = availableCount(items, loadouts, itemKey);
  const moving = free <= 0;
  const wearers = holdersOf(loadouts, itemKey);
  const color = RARITIES[p.quality].color;

  return (
    <div className="armoury-equip">
      <div className="armoury-hold">
        <ItemIcon itemKey={itemKey} size={46} />
        <div className="armoury-hold-tx">
          <small>
            {moving
              ? `Moving · worn by ${wearers.map((d) => getUnitDef(d).name).join(", ")}`
              : `Equipping · ${slot}`}
          </small>
          <b style={{ color }}>
            {p.line.name} {stars(p.star)}
          </b>
          <span>{describeItemKey(itemKey).join(" · ")}</span>
        </div>
        {!moving && <span className="armoury-hold-left">{free} left</span>}
        <button type="button" className="armoury-hold-done" onClick={onDone}>
          Done
        </button>
      </div>
      <p className="armoury-equip-hint">
        {moving
          ? "Every copy is being worn. Tap a unit to move it there."
          : `Tap a unit to give it this ${slot}.`}
      </p>
      {units.map((d) => {
        const def = getUnitDef(d);
        const cur = loadouts[d]?.[slot];
        const worn = cur === itemKey;
        const curP = cur ? parseItemKey(cur) : null;
        const delta = worn ? null : equipDelta(d, levelOf(d), loadouts[d], itemKey);
        const go = worn ? "Wearing ✓" : moving ? "Move here" : cur ? "Swap" : "Equip";
        return (
          <button
            key={d}
            type="button"
            className={`armoury-urow${worn ? " worn" : ""}${flash === d ? " just" : ""}`}
            style={{ "--rc": RARITIES[def.rarity].color } as React.CSSProperties}
            disabled={worn}
            onClick={() => onGive(d)}
          >
            <span className="armoury-urow-pt">
              <PortraitCanvas defId={d} size={44} />
            </span>
            <span className="armoury-urow-info">
              <span className="armoury-urow-l1">
                <b>{def.name}</b>
                <em>Lv {levelOf(d)}</em>
                {deck.includes(d) && <i className="armoury-tag">Warband</i>}
              </span>
              <span className="armoury-urow-cur">
                {curP ? (
                  <>
                    <ItemIcon itemKey={cur!} size={18} hideStars />
                    <span style={{ color: RARITIES[curP.quality].color }}>
                      {curP.line.name} {stars(curP.star)}
                    </span>
                    {worn ? "" : " will come off"}
                  </>
                ) : (
                  `Empty ${slot} slot`
                )}
              </span>
              {delta && (
                <span className={`armoury-delta${delta.down ? " down" : ""}`}>
                  {delta.text || describeItemKey(itemKey)[0] || ""}
                </span>
              )}
            </span>
            <span className="armoury-go">{go}</span>
          </button>
        );
      })}
    </div>
  );
}
