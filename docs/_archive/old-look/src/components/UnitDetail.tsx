import { useEffect, useRef, useState } from "react";
import { getUnitDef } from "@/data/units";
import { RARITIES } from "@/data/rarities";
import { renderPortrait } from "@/engine/Renderer";
import { usePixelArt } from "@/hooks/usePixelArt";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { MAX_DECK } from "@/utils/constants";
import { UNLOCK_PRICES } from "@/meta/economy";
import { describeItemKey, ITEM_SLOTS, parseItemKey } from "@/data/items";
import { TENDENCIES } from "@/data/tendencies";
import { holdersOf } from "@/meta/inventory";
import { deckOffer, unitFacts, wearable, type StatId } from "@/meta/unitFacts";
import { ItemIcon } from "@/components/ItemIcon";
import { GameIcon } from "@/components/icons/GameIcon";
import { KeepUnit } from "@/components/keep/KeepUnit";
import { playSfx } from "@/audio/sfx";
import type { ItemLoadouts, ItemSlot } from "@/types";

export interface UnitDetailProps {
  defId: string;
  deck: string[];
  onToggle: (id: string) => void;
  onClose: () => void;
  /** Compendium mode: pure lore page — hides the deck count and the
   *  add/remove footer (monsters can't join a warband anyway). */
  readonly?: boolean;
  /** Locked-unit mode: the footer offers Unlock (at the rarity price) instead
   *  of Add. `gold` gates affordability; `onBuy` performs the purchase. */
  locked?: boolean;
  gold?: number;
  onBuy?: () => void;
  /** Overrides the unlock price (e.g. a rare-spawn quest discount). Defaults
   *  to the unit's rarity price. */
  unlockPrice?: number;
  /** When a locked unit isn't purchasable yet (its unlock quest isn't done),
   *  this hint replaces the Unlock button and explains how to earn it. */
  lockHint?: string;
  /** The unit's total battle XP. Enables the level chip, the XP bar, and the
   *  leveled Health/Damage readouts. Omit (Compendium monsters, locked units)
   *  to hide all level UI. */
  totalXp?: number;
  /** Equipment (hub only): the item inventory + all loadouts, with equip /
   *  unequip callbacks scoped to THIS unit. Omit any of the four (Compendium,
   *  locked units) to hide the Equipment section. */
  items?: Record<string, number>;
  loadouts?: ItemLoadouts;
  onEquip?: (key: string) => void;
  onUnequip?: (slot: ItemSlot) => void;
}

const ART_SIZE = 120;

const STAT_FILL: Record<StatId, string> = {
  hp: "#86efac",
  dmg: "#fb923c",
  atk: "#fcd34d",
  move: "#7dd3fc",
  range: "#5dcaa5",
};

/** The inspect-before-you-equip sheet. Tapping a picker row opens THIS rather
 *  than equipping outright, so a player reads exactly what a piece does — and
 *  what it would displace — before committing. Same shape as the Shop's shelf
 *  sheet (they share the .shop-detail / .equip-detail styles): the game already
 *  teaches "tap an item, read it, then commit". */
function EquipItemSheet({
  itemKey,
  slot,
  defId,
  items,
  loadouts,
  onEquip,
  onUnequip,
  onClose,
}: {
  itemKey: string;
  slot: ItemSlot;
  defId: string;
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  onEquip: () => void;
  onUnequip: () => void;
  onClose: () => void;
}) {
  const p = parseItemKey(itemKey);
  if (!p) return null;
  const rarity = RARITIES[p.quality];
  const current = loadouts[defId]?.[slot];
  const worn = current === itemKey;
  // What this equip would displace — an occupied slot swaps silently otherwise.
  const replaced = !worn && current ? parseItemKey(current) : null;
  const owned = items[itemKey] ?? 0;
  // Other units wearing this exact key: fungible stacks, so "worn by Knight"
  // is the difference between a spare copy and stealing one off a teammate.
  const holders = holdersOf(loadouts, itemKey).filter((id) => id !== defId);
  return (
    <div className="equip-detail-overlay" onClick={onClose}>
      <div
        className="equip-detail"
        role="dialog"
        aria-label={`${p.line.name} details`}
        style={{ borderColor: rarity.color }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="equip-detail-head">
          <ItemIcon itemKey={itemKey} size={56} hideStars />
          <div className="equip-detail-title">
            <span className="equip-detail-name" style={{ color: rarity.color }}>
              {p.line.name} {"★".repeat(p.star)}
            </span>
            <span className="equip-detail-tier">
              {rarity.label} {slot}
              {p.line.dungeonId && " · dungeon relic"}
            </span>
            <span className="equip-detail-owned">
              {owned > 0 ? `Owned ×${owned}` : "Not owned"}
              {holders.length > 0 &&
                ` · worn by ${holders
                  .map((id) => getUnitDef(id).name)
                  .join(", ")}`}
            </span>
          </div>
        </div>
        <p className="equip-detail-desc">{p.line.desc}</p>
        <ul className="equip-detail-effects">
          {describeItemKey(itemKey).map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
        {worn && (
          <p className="equip-detail-note">
            Already in this unit&rsquo;s {slot} slot.
          </p>
        )}
        {replaced && (
          <p className="equip-detail-note">
            Replaces {replaced.line.name} {"★".repeat(replaced.star)}.
          </p>
        )}
        <div className="equip-detail-actions">
          <button type="button" className="btn equip-detail-cancel" onClick={onClose}>
            Close
          </button>
          <button
            type="button"
            className={`btn equip-detail-go${worn ? " remove" : " btn-gold"}`}
            onClick={worn ? onUnequip : onEquip}
          >
            {worn ? "Unequip" : "Equip"}
          </button>
        </div>
      </div>
    </div>
  );
}

/** The inline "pick an item for this slot" list: every owned stack of the
 *  slot's type with a FREE copy (or the one this unit already wears), plus a
 *  Remove row. Fungible stacks — equipping just points the loadout at a key.
 *  A row opens the sheet above; only the explicit Remove row acts outright. */
function EquipPicker({
  slot,
  defId,
  items,
  loadouts,
  onInspect,
  onUnequip,
}: {
  slot: ItemSlot;
  defId: string;
  items: Record<string, number>;
  loadouts: ItemLoadouts;
  onInspect: (key: string) => void;
  onUnequip: () => void;
}) {
  const current = loadouts[defId]?.[slot];
  const options = wearable(items, loadouts, defId, slot);
  return (
    <div className="equip-picker">
      {options.length === 0 && !current && (
        <div className="equip-picker-empty">
          No {slot}s in your Bag yet — chests drop them.
        </div>
      )}
      {options.map((key) => {
        const p = parseItemKey(key)!;
        return (
          <button
            key={key}
            type="button"
            className={`equip-option${key === current ? " current" : ""}`}
            onClick={() => onInspect(key)}
          >
            <ItemIcon itemKey={key} size={40} />
            <span className="equip-option-body">
              <span
                className="equip-option-name"
                style={{ color: RARITIES[p.quality].color }}
              >
                {p.line.name} {"★".repeat(p.star)}
              </span>
              <span className="equip-option-desc">
                {describeItemKey(key).join(" · ")}
              </span>
            </span>
            <span className="equip-option-action">
              {key === current ? "Equipped" : "View"}
            </span>
          </button>
        );
      })}
      {current && (
        <button type="button" className="equip-option remove" onClick={onUnequip}>
          <span className="equip-option-body">
            <span className="equip-option-name">Empty the slot</span>
          </span>
          <span className="equip-option-action">Unequip</span>
        </button>
      )}
    </div>
  );
}

function StatBar({
  label,
  pct,
  value,
  fill,
  bonus,
}: {
  label: string;
  pct: number;
  value: string;
  fill: string;
  /** Level-granted gain shown as a green suffix (e.g. "+32"). The bar itself
   *  stays normalized to BASE stats so units stay comparable across levels. */
  bonus?: string;
}) {
  return (
    <div className="stat-row">
      <span className="stat-label">{label}</span>
      <div className="stat-track">
        <div
          className="stat-fill"
          style={{ width: `${Math.max(0, Math.min(100, pct))}%`, background: fill }}
        />
      </div>
      <span className="stat-value">
        {value}
        {bonus && <span className="stat-bonus"> {bonus}</span>}
      </span>
    </div>
  );
}

/** A unit's Info panel, in whichever look the game wears. */
export function UnitDetail(props: UnitDetailProps) {
  return usePixelArt() ? <KeepUnit {...props} /> : <DrawnUnitDetail {...props} />;
}

function DrawnUnitDetail({
  defId,
  deck,
  onToggle,
  onClose,
  readonly,
  locked,
  gold = 0,
  onBuy,
  unlockPrice,
  lockHint,
  totalXp,
  items,
  loadouts,
  onEquip,
  onUnequip,
}: UnitDetailProps) {
  const def = getUnitDef(defId);
  const price = unlockPrice ?? UNLOCK_PRICES[def.rarity];
  const rarity = RARITIES[def.rarity];
  // Equipment (hub-owned units only). Which slot's picker is open, and which
  // item from it the player is currently reading (null = no sheet).
  const [pickerSlot, setPickerSlot] = useState<ItemSlot | null>(null);
  const [inspectKey, setInspectKey] = useState<string | null>(null);
  const equipEnabled =
    !readonly && !locked && items != null && loadouts != null && !!onEquip && !!onUnequip;
  const loadout = equipEnabled ? loadouts[defId] : undefined;
  const { level, xp, gear: equipSummary, stats, skills } = unitFacts(defId, totalXp, loadout);
  const xpNeed = xp?.need ?? null;
  const canvasRef = useRef<HTMLCanvasElement>(null);

  const spriteEpoch = useSpriteEpoch();
  useEffect(() => {
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    // Living portrait: every unit's detail panel animates its idle sprite —
    // glow pulses, plume/cape sway, caster orbs, ooze, etc. — via a render loop
    // (staticPose off). The Aegis Knight additionally cycles its shield charge,
    // whose VFX is otherwise invisible at rest.
    let raf = 0;
    const start = performance.now();
    const loop = (now: number) => {
      const opts: {
        live: true;
        charge?: number;
        transparent: true;
        anchorOffset: number;
      } = {
        live: true,
        transparent: true,
        // Raise the pose so the ground shadow clears the canvas bottom edge and
        // the unit reads centred in the alcove (default anchor sits too low here).
        anchorOffset: 1,
      };
      if (defId === "aegis_knight") {
        const cyc = ((now - start) / 1000) % 4.2;
        opts.charge = cyc < 3 ? cyc / 3 : 1; // fill over 3s, hold armed ~1.2s
      }
      renderPortrait(ctx, defId, ART_SIZE, opts);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [defId, spriteEpoch]);

  // Close on Escape.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  // Freeze the background scroll while the panel is open (it scrolls internally
  // if its content overflows). Prevents the page behind from scrolling under it.
  useEffect(() => {
    document.body.classList.add("modal-open");
    return () => document.body.classList.remove("modal-open");
  }, []);

  const offer = deckOffer(deck, defId);
  const addLabel = { in: "✓ In deck", full: "Deck full", legendary: "1 Legendary max", add: "Add to deck" }[offer];
  const addDisabled = offer === "full" || offer === "legendary";
  const addClass = offer === "in" ? "btn btn-add in-deck" : "btn btn-add";

  return (
    <div className="detail-overlay" onClick={onClose}>
      <div
        className="detail-modal"
        role="dialog"
        aria-label={`${def.name} details`}
        style={{ borderColor: rarity.color }}
        onClick={(e) => e.stopPropagation()}
      >
        <button className="detail-close" onClick={onClose} aria-label="Close">
          ✕
        </button>

        <div className="detail-art">
          <canvas ref={canvasRef} width={ART_SIZE} height={ART_SIZE} />
          {/* Item slots live on the portrait itself: weapon top-left, armor
              bottom-left, trinket bottom-right. Tapping one opens the picker
              in the body below. */}
          {equipEnabled &&
            ITEM_SLOTS.map((slot) => {
              const key = loadout?.[slot];
              const p = key ? parseItemKey(key) : null;
              return (
                <button
                  key={slot}
                  type="button"
                  className={`art-slot art-slot-${slot}${pickerSlot === slot ? " open" : ""}`}
                  style={p ? { borderColor: RARITIES[p.quality].color } : undefined}
                  onClick={() => {
                    playSfx("uiTap");
                    setPickerSlot(pickerSlot === slot ? null : slot);
                    setInspectKey(null); // never carry one slot's sheet into another
                  }}
                  aria-label={`${slot} slot`}
                  title={p ? p.line.name : slot[0].toUpperCase() + slot.slice(1)}
                >
                  {key && p ? (
                    <ItemIcon itemKey={key} size={38} />
                  ) : (
                    <span className="art-slot-glyph" aria-hidden>
                      {slot === "weapon" ? (
                        <GameIcon name="weapon" />
                      ) : slot === "armor" ? (
                        <GameIcon name="armor" />
                      ) : (
                        // The trinket slot keeps its lozenge — there's no one
                        // object a trinket IS, so a drawn icon would mislead.
                        "◈"
                      )}
                    </span>
                  )}
                </button>
              );
            })}
        </div>

        {/* The slot picker (and the gear summary) drops down directly under
            the portrait, right where the tapped slot lives. */}
        {equipEnabled && (pickerSlot !== null || equipSummary.length > 0) && (
          <div className="equip-dropdown">
            <div className="detail-skill-head">
              <span className="detail-skill-name">
                {pickerSlot
                  ? pickerSlot[0].toUpperCase() + pickerSlot.slice(1)
                  : "Equipment"}
              </span>
            </div>
            {pickerSlot ? (
              <EquipPicker
                // Remount per slot: the list scrolls now, and React would
                // otherwise reuse the instance and carry one slot's scroll
                // offset into the next.
                key={pickerSlot}
                slot={pickerSlot}
                defId={defId}
                items={items!}
                loadouts={loadouts!}
                onInspect={(key) => {
                  playSfx("uiTap");
                  setInspectKey(key);
                }}
                onUnequip={() => {
                  playSfx("uiUnequip");
                  onUnequip!(pickerSlot);
                  setPickerSlot(null);
                }}
              />
            ) : (
              <ul className="equip-effects">
                {equipSummary.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* Read-then-commit sheet for the tapped row. Mounted INSIDE the modal
            so its clicks stop at the modal's handler and never reach the unit
            overlay's close-on-backdrop. */}
        {equipEnabled && pickerSlot !== null && inspectKey !== null && (
          <EquipItemSheet
            itemKey={inspectKey}
            slot={pickerSlot}
            defId={defId}
            items={items!}
            loadouts={loadouts!}
            onEquip={() => {
              playSfx("uiEquip");
              onEquip!(inspectKey);
              setInspectKey(null);
              setPickerSlot(null);
            }}
            onUnequip={() => {
              playSfx("uiUnequip");
              onUnequip!(pickerSlot);
              setInspectKey(null);
              setPickerSlot(null);
            }}
            onClose={() => {
              playSfx("uiClose");
              setInspectKey(null);
            }}
          />
        )}

        <div className="detail-body">
          <div className="detail-head">
            <span className="detail-name">{def.name}</span>
            <span
              className="detail-rarity"
              style={{ color: rarity.color, borderColor: rarity.color }}
            >
              {rarity.label}
            </span>
            {totalXp !== undefined && (
              <span className={`detail-level${xpNeed === null ? " max" : ""}`}>
                Lv {level}
              </span>
            )}
            {!readonly && (
              <span className="detail-deckcount">
                {deck.length}/{MAX_DECK} in deck
              </span>
            )}
          </div>
          {/* Role · Tendency epithet — every unit shows its targeting
              personality here (Brawler included), with the registry blurb as
              a quiet teaching line. Derived from data/tendencies.ts, never
              duplicated into def.traits. */}
          <div className="detail-role">
            {def.role}
            <span className="detail-role-tendency">
              {" · "}
              {TENDENCIES[def.tendency ?? "brawler"].name}
            </span>
          </div>
          <div className="detail-tendency-blurb">
            {TENDENCIES[def.tendency ?? "brawler"].blurb}
          </div>

          {xp && (
            <div className="detail-xp">
              <div className="detail-xp-bar">
                <div
                  className="detail-xp-fill"
                  style={{
                    width: `${
                      (xpNeed === null ? 1 : xp.into / xpNeed) * 100
                    }%`,
                  }}
                />
              </div>
              <span className="detail-xp-text">
                {xpNeed === null
                  ? "Max level"
                  : `${xp.into} / ${xpNeed} XP to Lv ${level + 1}`}
              </span>
            </div>
          )}

          <div className="detail-stats">
            {stats.map((s) => (
              <StatBar
                key={s.id}
                label={s.label}
                pct={s.part * 100}
                value={s.value}
                bonus={s.bonus}
                fill={STAT_FILL[s.id]}
              />
            ))}
          </div>

          {skills.map((s) => (
            <div className="detail-section" key={s.name}>
              <div className="detail-skill-head">
                <span className="detail-skill-name">{s.name}</span>
                <span className={`detail-tag ${s.kind === "Active" ? "active" : "passive"}`}>
                  {s.kind}
                </span>
                {(s.cast || s.cooldown) && (
                  <span className="detail-skill-meta">
                    {s.cast ? (
                      <span className="detail-cd" title="Cast time">
                        ⏲ Cast {s.cast}s
                      </span>
                    ) : null}
                    {s.cooldown ? (
                      <span className="detail-cd" title="Cooldown">
                        ⟳ {s.cooldown}s
                      </span>
                    ) : null}
                  </span>
                )}
              </div>
              <div className="detail-skill-text">{s.text}</div>
            </div>
          ))}
        </div>

        <div className="detail-footer">
          <button className="btn btn-close-ghost" onClick={onClose}>
            Close
          </button>
          {!readonly && locked && lockHint && (
            <span className="detail-lockhint">
              <GameIcon name="locked" /> {lockHint}
            </span>
          )}
          {!readonly && locked && !lockHint && (
            <button
              className="btn btn-add btn-buy"
              disabled={gold < price}
              onClick={onBuy}
            >
              {gold >= price ? `Unlock — ${price}g` : `Need ${price}g`}
            </button>
          )}
          {!readonly && !locked && (
            <button
              className={addClass}
              disabled={addDisabled}
              onClick={() => {
                onToggle(defId);
                onClose();
              }}
            >
              {addLabel}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
