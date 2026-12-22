import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import type { ItemLoadouts, ItemSlot } from "@/types";
import { ITEM_QUALITIES, ITEM_SLOTS, parseItemKey, type ItemKey } from "@/data/items";
import { RARITIES } from "@/data/rarities";
import { getUnitDef } from "@/data/units";
import { availableCount, holdersOf } from "@/meta/inventory";
import { ItemIcon } from "@/components/ItemIcon";
import { PortraitCanvas } from "./PortraitCanvas";

const TAB_LABEL: Record<ItemSlot, string> = {
  weapon: "Weapons",
  armor: "Armor",
  trinket: "Trinkets",
};

interface Props {
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  onPick: (key: ItemKey) => void;
  onClose: () => void;
}

/** Owned stacks in one slot, best first: quality, then stars, then name. */
export function bagKeys(items: Record<string, number>, slot: ItemSlot): ItemKey[] {
  return Object.keys(items)
    .filter((k) => (items[k] ?? 0) > 0 && parseItemKey(k)?.line.slot === slot)
    .sort((a, b) => {
      const pa = parseItemKey(a)!;
      const pb = parseItemKey(b)!;
      return (
        ITEM_QUALITIES.indexOf(pb.quality) - ITEM_QUALITIES.indexOf(pa.quality) ||
        pb.star - pa.star ||
        pa.line.name.localeCompare(pb.line.name)
      );
    });
}

/** The Armoury bag: a tile per item stack with its count, how many are unworn
 *  and who wears the rest. Tapping an item closes the sheet into equip mode.
 *  Merging and salvaging stay at the Forge. The sheet stays mounted while
 *  open, so switching tabs never replays its slide-in. */
export function BagSheet({ items, loadouts, onPick, onClose }: Props) {
  const [tab, setTab] = useState<ItemSlot>("weapon");

  // Freeze the pager behind the sheet, like the unit detail panel does.
  useEffect(() => {
    document.body.classList.add("modal-open");
    return () => document.body.classList.remove("modal-open");
  }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  const total = useMemo(
    () => Object.values(items).reduce((n, c) => n + Math.max(0, c), 0),
    [items]
  );
  const unworn = useMemo(
    () =>
      Object.keys(items).reduce((n, k) => n + availableCount(items, loadouts, k), 0),
    [items, loadouts]
  );
  const keys = bagKeys(items, tab);

  // Portalled to <body>: inside the pager it would sit in the pager's stacking
  // context, UNDER the tab bar, which would hide the bottom of the sheet.
  return createPortal(
    <div className="armoury-sheet-overlay" onClick={onClose}>
      <div
        className="armoury-sheet"
        role="dialog"
        aria-label="Bag"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="armoury-sheet-grab" />
        <div className="armoury-sheet-head">
          <b>Bag</b>
          <span>
            {unworn} unworn · {total} item{total === 1 ? "" : "s"}
          </span>
          <button
            type="button"
            className="armoury-sheet-x"
            aria-label="Close the bag"
            onClick={onClose}
          >
            ✕
          </button>
        </div>
        <div className="armoury-sheet-tabs" role="tablist">
          {ITEM_SLOTS.map((s) => {
            const n = bagKeys(items, s).reduce((acc, k) => acc + items[k], 0);
            return (
              <button
                key={s}
                type="button"
                role="tab"
                aria-selected={tab === s}
                className={tab === s ? "on" : undefined}
                onClick={() => setTab(s)}
              >
                {TAB_LABEL[s]} {n}
              </button>
            );
          })}
        </div>
        <div className="armoury-tiles">
          {keys.length === 0 && (
            <p className="armoury-tiles-empty">
              No {TAB_LABEL[tab].toLowerCase()} yet. Items come from chests, the
              Shop and the Forge.
            </p>
          )}
          {keys.map((k) => {
            const p = parseItemKey(k)!;
            const free = availableCount(items, loadouts, k);
            const hs = holdersOf(loadouts, k);
            return (
              <button key={k} type="button" className="armoury-tile" onClick={() => onPick(k)}>
                <ItemIcon itemKey={k} size={54} />
                <b style={{ color: RARITIES[p.quality].color }}>{p.line.name}</b>
                <span className={`armoury-tile-own${free ? "" : " none"}`}>
                  ×{items[k]} · {free ? `${free} unworn` : "all worn"}
                </span>
                <span className="armoury-tile-holders">
                  {hs.length ? (
                    <>
                      {hs.slice(0, 3).map((d) => (
                        <PortraitCanvas key={d} defId={d} size={20} />
                      ))}
                      <em>{hs.length === 1 ? getUnitDef(hs[0]).name : `${hs.length} units`}</em>
                    </>
                  ) : (
                    <i>no one wears it</i>
                  )}
                </span>
              </button>
            );
          })}
        </div>
        <p className="armoury-sheet-foot">
          Tap an item, then tap a unit to equip it. Merging and salvaging stay at
          the Forge.
        </p>
      </div>
    </div>,
    document.body
  );
}
