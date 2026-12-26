import type { ReactNode } from "react";
import type { ItemLoadout } from "@/types";
import { getUnitDef } from "@/data/units";
import { RARITIES } from "@/data/rarities";
import { GameIcon } from "@/components/icons/GameIcon";
import { PortraitCanvas } from "./PortraitCanvas";
import { GearPips } from "./GearPips";

interface Props {
  defId: string;
  owned: boolean;
  /** Shown on owned cards (Lv badge). */
  level: number;
  loadout: ItemLoadout | undefined;
  /** Locked cards: the gold price once it can be bought, or null for a
   *  quest-gated unit whose quest isn't done (padlock only). */
  price: number | null;
  affordable: boolean;
  selected: boolean;
  /** This card is the unit being placed into a full warband. */
  placing: boolean;
  /** Briefly ring the card (it just came back to the collection). */
  flash: boolean;
  onTap: () => void;
  /** The Info / Use bar, rendered under the card while selected. */
  bar?: ReactNode;
}

/** One unit in the Armoury's collection grid. No buttons until tapped: the
 *  tap enlarges it and the screen supplies the action bar beneath. */
export function ArmouryCard({
  defId,
  owned,
  level,
  loadout,
  price,
  affordable,
  selected,
  placing,
  flash,
  onTap,
  bar,
}: Props) {
  const def = getUnitDef(defId);
  const rarity = RARITIES[def.rarity];
  return (
    <div
      role="button"
      tabIndex={0}
      aria-pressed={selected}
      aria-label={`${def.name}${owned ? "" : ", locked"}`}
      // For the Legendaries guide, which starts when one of these is tapped.
      data-rarity={def.rarity}
      className={`armoury-card${owned ? "" : " locked"}${selected ? " big" : ""}${
        placing ? " placing" : ""
      }${flash ? " just" : ""}`}
      style={{ "--rc": rarity.color } as React.CSSProperties}
      onClick={onTap}
      onKeyDown={(e) => {
        if (e.target !== e.currentTarget) return;
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onTap();
        }
      }}
    >
      {owned && <span className="armoury-card-lv">Lv {level}</span>}
      <PortraitCanvas defId={defId} size={54} transparent className="armoury-card-art" />
      <span className="armoury-card-name">{def.name}</span>
      <span className="armoury-card-rarity">{rarity.label}</span>
      {owned ? (
        <GearPips loadout={loadout} />
      ) : price != null ? (
        <span className={`armoury-price${affordable ? "" : " no"}`}>
          <GameIcon name="locked" />
          {price.toLocaleString("en-US")}g
        </span>
      ) : (
        <span className="armoury-price lock-only">
          <GameIcon name="locked" />
        </span>
      )}
      {selected && bar}
    </div>
  );
}
