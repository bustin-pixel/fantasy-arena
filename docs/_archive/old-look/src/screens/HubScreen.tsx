// ============================================================================
// The Armoury — the Collection page. The active warband stands on four stone
// pedestals beside the bag; the units below are the ones NOT in this warband.
// Tap any unit to enlarge it: Info / Use in the collection, Info / Remove on a
// pedestal. Hold and drag a pedestal unit onto another to swap them. 1 2 3
// switch between three saved warbands (save v19). The bag opens an item-first
// equip flow. Every rule that decides what is legal lives in pure, specced
// code: persistence.sanitizeDeck (deck rules), meta/armoury (use / place /
// swap), meta/inventory.giveItem (equip / move a worn item), and
// GameStateContext.purchaseUnit (prices, quest gates, gold).
// ============================================================================

import { useEffect, useMemo, useRef, useState } from "react";
import { DECKABLE_UNIT_IDS, getUnitDef } from "@/data/units";
import { questForUnlock } from "@/data/dungeons";
import { rarityRank, RARITY_ORDER, RARITIES } from "@/data/rarities";
import { parseItemKey, type ItemKey } from "@/data/items";
import type { Rarity } from "@/types";
import { UnitDetail } from "@/components/UnitDetail";
import { ArmouryScene } from "@/components/armoury/ArmouryScene";
import { ArmouryCard } from "@/components/armoury/ArmouryCard";
import { ActionBar, type BarButton, type BarSpec } from "@/components/armoury/ActionBar";
import { BagSheet } from "@/components/armoury/BagSheet";
import { EquipMode } from "@/components/armoury/EquipMode";
import { levelFromXp } from "@/meta/leveling";
import { UNLOCK_PRICES } from "@/meta/economy";
import { availableCount, holdersOf } from "@/meta/inventory";
import { onlyTarget, placeInto, swapSlots, useLabel, useOutcome } from "@/meta/armoury";
import { MAX_DECK } from "@/utils/constants";
import { WARBAND_COUNT } from "@/state/persistence";
import { useGameState } from "@/state/GameStateContext";
import { playSfx } from "@/audio/sfx";
import { usePixelArt } from "@/hooks/usePixelArt";
import { KeepArmoury } from "@/components/keep/KeepArmoury";
import { KeepEquip } from "@/components/keep/KeepEquip";

const fmt = (n: number) => n.toLocaleString("en-US");
const nameOf = (id: string) => getUnitDef(id).name;
/** How long a notification stays up (the next action clears it sooner). */
const TOAST_MS = 2400;
/** How long the "just arrived" ring stays on a unit. */
const FLASH_MS = 1900;

interface Toast {
  text: string;
  warn: boolean;
}

export function HubScreen() {
  const {
    save,
    setDeck,
    setActiveWarband,
    purchaseUnit,
    equipItem,
    unequipItem,
    giveItemTo,
  } = useGameState();
  const deck = save.deck;
  const unlockedUnits = save.unlockedUnits;

  const rootRef = useRef<HTMLDivElement>(null);
  const [detailId, setDetailId] = useState<string | null>(null);
  /** The enlarged unit (a pedestal unit or a collection card). */
  const [sel, setSel] = useState<string | null>(null);
  /** Placing mode: this collection unit waits for a pedestal to replace. */
  const [place, setPlace] = useState<string | null>(null);
  /** The locked unit whose Unlock is waiting for "Yes". */
  const [confirmBuy, setConfirmBuy] = useState<string | null>(null);
  const [scope, setScope] = useState<"owned" | "all">("owned");
  const [rarity, setRarity] = useState<Rarity | null>(null);
  const [bagOpen, setBagOpen] = useState(false);
  /** Equip mode: the item picked from the bag. */
  const [held, setHeld] = useState<ItemKey | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const [toast, setToast] = useState<Toast | null>(null);
  const pixelArt = usePixelArt();

  const isOwned = (id: string) => unlockedUnits.includes(id);
  const levelOf = (id: string) => levelFromXp(save.unitXp[id] ?? 0);

  // Notifications and the arrival ring clear themselves.
  useEffect(() => {
    if (!toast) return;
    const t = window.setTimeout(() => setToast(null), TOAST_MS);
    return () => clearTimeout(t);
  }, [toast]);
  useEffect(() => {
    if (!flash) return;
    const t = window.setTimeout(() => setFlash(null), FLASH_MS);
    return () => clearTimeout(t);
  }, [flash]);

  // Entering equip mode starts the list at the top (the page scrolls).
  useEffect(() => {
    if (held) rootRef.current?.closest(".pager-page")?.scrollTo({ top: 0 });
  }, [held]);

  /** Every action starts from a clean slate: no selection, no placing, no
   *  confirm, no notification (the mockup's rule — nothing lingers). */
  const reset = () => {
    setSel(null);
    setPlace(null);
    setConfirmBuy(null);
    setToast(null);
  };
  const say = (text: string, warn = false) => setToast({ text, warn });

  /** A locked unit's price right now: its rarity price, or for a quest-gated
   *  unit nothing until the quest is done, then the quest's own price. */
  const priceOf = (id: string): number | null => {
    const q = questForUnlock(id);
    if (q) return save.questUnlocks.includes(id) ? q.price : null;
    return UNLOCK_PRICES[getUnitDef(id).rarity];
  };

  // ---- the collection below the pedestals --------------------------------
  // Owned first, rarest first within each, data order on ties. The active
  // warband stands on the pedestals, so it is not repeated here.
  const rosterIds = useMemo(() => {
    const base =
      scope === "owned"
        ? DECKABLE_UNIT_IDS.filter((id) => unlockedUnits.includes(id))
        : [...DECKABLE_UNIT_IDS];
    return base
      .filter((id) => !deck.includes(id))
      .filter((id) => !rarity || getUnitDef(id).rarity === rarity)
      .sort(
        (a, b) =>
          Number(!unlockedUnits.includes(a)) - Number(!unlockedUnits.includes(b)) ||
          rarityRank(getUnitDef(b).rarity) - rarityRank(getUnitDef(a).rarity)
      );
  }, [scope, rarity, deck, unlockedUnits]);

  const unworn = useMemo(
    () =>
      Object.keys(save.items).reduce(
        (n, k) => n + availableCount(save.items, save.loadouts, k),
        0
      ),
    [save.items, save.loadouts]
  );

  // ---- actions -------------------------------------------------------------
  const openInfo = (id: string) => {
    playSfx("uiOpen");
    setConfirmBuy(null);
    setDetailId(id);
  };

  const tapCard = (id: string) => {
    const was = sel;
    const wasPlacing = place;
    reset();
    if (wasPlacing === id) {
      playSfx("uiClose"); // tapping the waiting card again cancels placing
      setSel(id);
      return;
    }
    if (was === id) return; // a second tap puts it back down
    playSfx("uiSelect");
    setSel(id);
  };

  const tapPedestalUnit = (id: string) => {
    const was = sel;
    const placing = place;
    reset();
    if (placing) {
      const only = onlyTarget(deck, placing);
      if (only && only !== id) {
        playSfx("uiDeny");
        setPlace(placing);
        say(`Only one Legendary per warband. Tap ${nameOf(only)}.`, true);
        return;
      }
      const next = placeInto(deck, placing, id);
      if (!next) return;
      playSfx("deckAdd");
      setDeck(next);
      setFlash(placing);
      say(`${nameOf(placing)} took ${nameOf(id)}'s place`);
      return;
    }
    if (was === id) return; // reordering is hold-and-drag, never tap-to-trade
    playSfx("uiSelect");
    setSel(id);
  };

  const tapEmptyPedestal = () => {
    const placing = place;
    reset();
    const only = placing ? onlyTarget(deck, placing) : null;
    if (placing && only) {
      playSfx("uiDeny");
      setPlace(placing);
      say(`Only one Legendary per warband. Tap ${nameOf(only)}.`, true);
      return;
    }
    playSfx("uiTap");
    say("Tap a unit below, then Use, to fill this slot");
  };

  const use = (id: string) => {
    reset();
    const out = useOutcome(deck, id);
    if (out.kind === "join") {
      playSfx("deckAdd");
      setDeck(out.deck);
      setFlash(id);
      say(`${nameOf(id)} joined warband ${save.activeWarband + 1}`);
    } else {
      playSfx("uiTap");
      setPlace(id);
    }
  };

  const remove = (id: string) => {
    reset();
    playSfx("deckRemove");
    setDeck(deck.filter((d) => d !== id));
    setFlash(id);
    say(`${nameOf(id)} went back to your collection`);
  };

  const swap = (from: number, to: number) => {
    const a = deck[from];
    const b = deck[to];
    reset();
    if (!a || !b) return;
    playSfx("deckShuffle");
    setDeck(swapSlots(deck, from, to));
    setFlash(a);
    say(`${nameOf(a)} and ${nameOf(b)} swapped places`);
  };

  const askUnlock = (id: string) => {
    const price = priceOf(id);
    if (price == null || isOwned(id)) return;
    setToast(null);
    if (save.gold < price) {
      playSfx("uiDeny");
      setConfirmBuy(null);
      say(`Need ${fmt(price)}g for ${nameOf(id)} (you have ${fmt(save.gold)}g)`, true);
      return;
    }
    playSfx("uiTap");
    setConfirmBuy(id);
  };

  const buy = (id: string) => {
    const price = priceOf(id);
    setConfirmBuy(null);
    if (price == null || isOwned(id) || save.gold < price) return;
    playSfx("unlockFanfare");
    purchaseUnit(id);
    setFlash(id);
    say(`${nameOf(id)} unlocked for ${fmt(price)}g`);
  };

  const switchWarband = (i: number) => {
    if (i === save.activeWarband) return;
    reset();
    playSfx("uiTap");
    setActiveWarband(i);
  };

  const openBag = () => {
    reset();
    playSfx("uiOpen");
    setBagOpen(true);
  };

  const pickItem = (key: ItemKey) => {
    playSfx("uiSelect");
    setBagOpen(false);
    setHeld(key);
  };

  const give = (to: string) => {
    if (!held) return;
    const key = held;
    const p = parseItemKey(key);
    if (!p || save.loadouts[to]?.[p.line.slot] === key) return;
    const free = availableCount(save.items, save.loadouts, key);
    const from = free > 0 ? null : holdersOf(save.loadouts, key).find((d) => d !== to) ?? null;
    if (free <= 0 && !from) return;
    setToast(null);
    playSfx("uiEquip");
    giveItemTo(to, key);
    setFlash(to);
    // Stay in equip mode while free copies remain; the last one ends it.
    if (free - 1 <= 0) {
      setHeld(null);
      say(
        from
          ? `${p.line.name} moved from ${nameOf(from)} to ${nameOf(to)}`
          : `${p.line.name} equipped to ${nameOf(to)}`
      );
    }
  };

  // Today's add/remove rules, kept for the Info panel's own footer button.
  const toggle = (id: string) => {
    if (!isOwned(id)) return;
    if (deck.includes(id)) {
      playSfx("deckRemove");
      setDeck(deck.filter((d) => d !== id));
      return;
    }
    if (deck.length >= MAX_DECK) return;
    if (getUnitDef(id).rarity === "legendary" && deck.some((d) => getUnitDef(d).rarity === "legendary"))
      return;
    playSfx("deckAdd");
    setDeck([...deck, id]);
  };

  // ---- the bars --------------------------------------------------------------
  const cardBar = (id: string): BarSpec => {
    const info: BarButton = { label: "Info", onClick: () => openInfo(id) };
    if (confirmBuy === id) {
      const price = priceOf(id) ?? 0;
      return {
        prompt: `Spend ${fmt(price)}g?`,
        buttons: [
          { label: "No", onClick: () => setConfirmBuy(null) },
          { label: "Yes", tone: "gold", ariaLabel: `Unlock ${nameOf(id)} for ${fmt(price)} gold`, onClick: () => buy(id) },
        ],
      };
    }
    if (isOwned(id)) {
      return { buttons: [info, { label: useLabel(deck, id), tone: "gold", onClick: () => use(id) }] };
    }
    const price = priceOf(id);
    if (price == null) return { buttons: [info] };
    return {
      buttons: [
        info,
        {
          label: "Unlock",
          tone: save.gold >= price ? "gold" : "off",
          onClick: () => askUnlock(id),
        },
      ],
    };
  };

  const selOnPedestal = sel != null && deck.includes(sel) ? sel : null;
  const pedestalBar: BarSpec | null = selOnPedestal
    ? {
        buttons: [
          { label: "Info", onClick: () => openInfo(selOnPedestal) },
          { label: "Remove", tone: "gold", onClick: () => remove(selOnPedestal) },
        ],
      }
    : null;

  const only = place ? onlyTarget(deck, place) : null;
  const tip = place
    ? only
      ? `One Legendary per warband: tap ${nameOf(only)} to swap`
      : `Tap a pedestal to put ${nameOf(place)} there`
    : selOnPedestal && deck.length > 1
    ? "Hold and drag a unit to reorder"
    : "";

  // Detail-panel unlock state for a quest-gated unit, as before: a "how to
  // earn it" hint until the quest is done, then its discounted price.
  const detailQuest = detailId ? questForUnlock(detailId) : undefined;
  const detailQuestDone =
    detailQuest != null && !!detailId && save.questUnlocks.includes(detailId);
  const detailLockHint = detailQuest && !detailQuestDone ? detailQuest.hint : undefined;

  // Equip-mode rows: the active warband first (in order), then the rest.
  const equipUnits = useMemo(() => {
    const rest = DECKABLE_UNIT_IDS.filter(
      (id) => unlockedUnits.includes(id) && !deck.includes(id)
    ).sort((a, b) => rarityRank(getUnitDef(b).rarity) - rarityRank(getUnitDef(a).rarity));
    return [...deck, ...rest];
  }, [deck, unlockedUnits]);

  const pickScope = (s: "owned" | "all") => {
    playSfx("uiTap");
    setScope(s);
  };
  const pickRarity = (r: Rarity) => {
    playSfx("uiTap");
    setRarity(rarity === r ? null : r);
  };
  const emptyText =
    scope === "owned" && !rarity
      ? "Every unit you own is in this warband."
      : "No units match this filter.";
  // A tap on bare background puts the enlarged unit back down.
  const onBackground = (e: React.MouseEvent) => {
    if ((e.target as HTMLElement).closest("button, [role=button], .armoury-bar")) return;
    if (sel || place || confirmBuy) {
      setSel(null);
      setPlace(null);
      setConfirmBuy(null);
    }
  };

  /** The panels that open over the page, whichever look it wears. */
  const sheets = (
    <>
      {bagOpen && (
        <BagSheet
          items={save.items}
          loadouts={save.loadouts}
          onPick={pickItem}
          onClose={() => { playSfx("uiClose"); setBagOpen(false); }}
        />
      )}

      {detailId && (
        <UnitDetail
          defId={detailId}
          deck={deck}
          onToggle={toggle}
          onClose={() => { playSfx("uiClose"); setDetailId(null); }}
          locked={!isOwned(detailId)}
          gold={save.gold}
          onBuy={() => { playSfx("unlockFanfare"); purchaseUnit(detailId); }}
          unlockPrice={detailQuest?.price}
          lockHint={detailLockHint}
          // Level UI only for owned units — a locked unit has no XP story yet.
          totalXp={isOwned(detailId) ? save.unitXp[detailId] ?? 0 : undefined}
          // Equipment slots (UnitDetail hides them for locked units itself).
          items={save.items}
          loadouts={save.loadouts}
          onEquip={(key) => equipItem(detailId, key)}
          onUnequip={(slot) => unequipItem(detailId, slot)}
        />
      )}
    </>
  );

  const equipping = held && {
    itemKey: held,
    items: save.items,
    loadouts: save.loadouts,
    units: equipUnits,
    deck,
    levelOf,
    flash,
    onGive: give,
    onDone: () => {
      playSfx("uiClose");
      setHeld(null);
    },
  };

  if (pixelArt && equipping) return <KeepEquip {...equipping} />;
  if (pixelArt) {
    return (
      <>
        <KeepArmoury
          deck={deck}
          warbandIndex={save.activeWarband}
          warbandCount={WARBAND_COUNT}
          onSwitchWarband={switchWarband}
          selected={sel}
          bar={pedestalBar ?? (sel ? cardBar(sel) : null)}
          placing={place}
          onlyTarget={only}
          flash={flash}
          loadouts={save.loadouts}
          unworn={unworn}
          gold={save.gold}
          shards={save.soulShards}
          tip={
            tip ||
            (sel && !selOnPedestal && !confirmBuy && isOwned(sel) && useLabel(deck, sel) === "Use"
              ? `${nameOf(sel)}: tap Use to add`
              : "")
          }
          notice={toast}
          dragEnabled={!place && !bagOpen && !detailId}
          onTapUnit={tapPedestalUnit}
          onTapEmpty={tapEmptyPedestal}
          onSwap={swap}
          onOpenBag={openBag}
          scope={scope}
          rarity={rarity}
          onScope={pickScope}
          onRarity={pickRarity}
          cards={rosterIds.map((id) => {
            const owned = isOwned(id);
            const price = owned ? null : priceOf(id);
            return { id, owned, level: levelOf(id), loadout: save.loadouts[id], price, affordable: price != null && save.gold >= price };
          })}
          onTapCard={tapCard}
          emptyText={emptyText}
          onBackground={onBackground}
        />
        {sheets}
      </>
    );
  }

  return (
    <div ref={rootRef} className="screen hub armoury" onClick={onBackground}>
      {equipping ? (
        <EquipMode {...equipping} />
      ) : (
        <>
          <ArmouryScene
            deck={deck}
            warbandIndex={save.activeWarband}
            warbandCount={WARBAND_COUNT}
            onSwitchWarband={switchWarband}
            selected={selOnPedestal}
            placing={place}
            onlyTarget={only}
            flash={flash}
            loadouts={save.loadouts}
            unworn={unworn}
            tip={tip}
            dragEnabled={!place && !bagOpen && !detailId}
            onTapUnit={tapPedestalUnit}
            onTapEmpty={tapEmptyPedestal}
            onSwap={swap}
            onOpenBag={openBag}
            bar={pedestalBar && <ActionBar {...pedestalBar} />}
          />

          <div className="armoury-roster-head">
            <h3>
              {scope === "owned" ? "Your Units" : "All Units"}
              <span className="roster-count">{rosterIds.length}</span>
            </h3>
            <span className="armoury-note">not in this warband</span>
          </div>
          <div className="roster-filter armoury-filter" role="group" aria-label="Filter units">
            <button
              type="button"
              className={`filter-chip${scope === "owned" ? " active" : ""}`}
              aria-pressed={scope === "owned"}
              onClick={() => pickScope("owned")}
            >
              Owned
            </button>
            <button
              type="button"
              className={`filter-chip${scope === "all" ? " active" : ""}`}
              data-guide="chip-all"
              aria-pressed={scope === "all"}
              onClick={() => pickScope("all")}
            >
              All
            </button>
            {RARITY_ORDER.map((r) => (
              <button
                key={r}
                type="button"
                className={`filter-chip${rarity === r ? " active" : ""}`}
                style={{ "--chip": RARITIES[r].color } as React.CSSProperties}
                aria-pressed={rarity === r}
                onClick={() => pickRarity(r)}
              >
                {RARITIES[r].label}
              </button>
            ))}
            <span className="armoury-goldpill" title="Your gold">
              <i />
              {fmt(save.gold)}
            </span>
          </div>

          <div className="armoury-grid">
            {rosterIds.map((id) => {
              const owned = isOwned(id);
              const price = owned ? null : priceOf(id);
              return (
                <ArmouryCard
                  key={id}
                  defId={id}
                  owned={owned}
                  level={levelOf(id)}
                  loadout={save.loadouts[id]}
                  price={price}
                  affordable={price != null && save.gold >= price}
                  selected={sel === id}
                  placing={place === id}
                  flash={flash === id}
                  onTap={() => tapCard(id)}
                  bar={sel === id ? <ActionBar {...cardBar(id)} /> : undefined}
                />
              );
            })}
            {rosterIds.length === 0 && (
              <p className="armoury-grid-empty">
                {emptyText}
              </p>
            )}
          </div>
        </>
      )}

      {/* Notifications live in their own lane just above the tab bar, where no
          control sits; the next action clears them. */}
      <div className="armoury-toast-lane">
        <div
          className={`armoury-toast${toast ? " show" : ""}${toast?.warn ? " warn" : ""}`}
          role="status"
        >
          {toast?.text ?? ""}
        </div>
      </div>

      {sheets}
    </div>
  );
}
