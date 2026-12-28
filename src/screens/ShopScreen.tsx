// ============================================================================
// ShopScreen — Grubbins' Pawn-Den. A full-screen App view (the BattleScreen
// pattern, not a sheet). What it looks like is "The Counter"
// (components/shop/CounterShop); the stock, prices and barks come from here.
//
// The shelf is DERIVED every render from (todayIdx, rerolls) via meta/shop —
// never stored — so what you see is exactly what the purchase fold re-derives.
// All mutations go through the context's pure folds; this component only
// routes taps, plays sounds, and makes the goblin emote.
// ============================================================================

import { useEffect, useMemo, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import { CounterShop } from "@/components/shop/CounterShop";
import {
  dayIndexLocal,
  normalizeShopDay,
  rollDailyStock,
  shopPriceFor,
} from "@/meta/shop";
import {
  SHOP_REROLL_COST,
  SHOP_REROLLS_PER_DAY,
  XP_STONES,
  type StoneId,
} from "@/meta/economy";
import { playSfx, type SfxKey } from "@/audio/sfx";
import { BARKS, type BarkKind } from "./shopBarks";

interface Props {
  onExit: () => void;
}

const BARK_MS = 2600;

/** Gibberish mumble per bark mood — Grubbins "speaks" every bubble. */
const BARK_VOICE: Record<BarkKind, SfxKey> = {
  greet: "grubbinsGreet",
  purchase: "grubbinsHappy",
  broke: "grubbinsSad",
  soldOut: "grubbinsNeutral",
  inspect: "grubbinsNeutral",
  mint: "grubbinsHappy",
  reroll: "grubbinsHappy",
};

export function ShopScreen({ onExit }: Props) {
  const { save, visitShop, purchaseShopItem, rerollShop, buyStone } = useGameState();

  // Today's shelf, derived exactly like the purchase fold derives it.
  const todayIdx = dayIndexLocal();
  const shopView = normalizeShopDay(save.shop, todayIdx);
  // The new-player guides' gift: the first piece off the shelf costs nothing.
  const firstFree = save.guides.gifts.shop;
  const stock = useMemo(
    () => rollDailyStock(todayIdx, shopView.rerolls),
    [todayIdx, shopView.rerolls]
  );

  // Grubbins' speech bubble + pleased reaction.
  const [bark, setBark] = useState<{ text: string; nonce: number } | null>(null);
  const [reactNonce, setReactNonce] = useState(0);

  const barkCounts = useRef<Partial<Record<BarkKind, number>>>({});
  const barkTimer = useRef<number | null>(null);
  const say = (kind: BarkKind) => {
    const n = barkCounts.current[kind] ?? 0;
    barkCounts.current[kind] = n + 1;
    const lines = BARKS[kind];
    setBark((b) => ({ text: lines[n % lines.length], nonce: (b?.nonce ?? 0) + 1 }));
    // A little rate jitter so repeat barks don't sound stamped out.
    playSfx(BARK_VOICE[kind], 0.95 + Math.random() * 0.1);
    if (barkTimer.current !== null) window.clearTimeout(barkTimer.current);
    barkTimer.current = window.setTimeout(() => setBark(null), BARK_MS);
  };

  // Entering the den: roll the day forward (clears the Home FAB pip) + greet.
  useEffect(() => {
    visitShop(dayIndexLocal());
    const tm = window.setTimeout(() => say("greet"), 450);
    return () => {
      window.clearTimeout(tm);
      if (barkTimer.current !== null) window.clearTimeout(barkTimer.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Slot index of the item whose detail panel is open (null = closed).
  const [inspect, setInspect] = useState<number | null>(null);
  // Or the XP Stone's; never both.
  const [stone, setStone] = useState<StoneId | null>(null);
  const open = useRef(false);
  open.current = inspect !== null || stone !== null;

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      // Escape peels one layer: the detail panel first, then the shop itself.
      if (!open.current) return onExit();
      setInspect(null);
      setStone(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onExit]);

  // Brief pop on the card that just sold.
  const [justBought, setJustBought] = useState<number | null>(null);
  useEffect(() => {
    if (justBought === null) return;
    const tm = window.setTimeout(() => setJustBought(null), 650);
    return () => window.clearTimeout(tm);
  }, [justBought]);

  const buy = (slotIdx: number) => {
    const idx = dayIndexLocal();
    const view = normalizeShopDay(save.shop, idx);
    const offer = rollDailyStock(idx, view.rerolls)[slotIdx];
    if (view.bought.includes(slotIdx)) {
      playSfx("uiDeny");
      say("soldOut");
      return;
    }
    if (save.gold < shopPriceFor(save, offer)) {
      playSfx("uiDeny");
      say("broke");
      return;
    }
    purchaseShopItem(idx, slotIdx);
    playSfx("coinSpend");
    playSfx("itemReveal");
    setReactNonce((n) => n + 1);
    setJustBought(slotIdx);
    say("purchase");
    // Close the detail panel so the sold-card pop and Grubbins' reaction show.
    setInspect(null);
  };

  const openInspect = (slotIdx: number) => {
    playSfx("uiOpen");
    setInspect(slotIdx);
    // One sales-patter line on the FIRST inspect of a visit — window-shopping
    // gets flavor without Grubbins yammering at every single tap.
    if (!barkCounts.current.inspect) say("inspect");
  };

  const openStone = (id: StoneId) => {
    playSfx("uiOpen");
    setStone(id);
    if (!barkCounts.current.inspect) say("inspect");
  };
  /** The panel stays open, for the next one. */
  const buyOneStone = (id: StoneId) => {
    if (save.gold < XP_STONES[id].price) {
      playSfx("uiDeny");
      say("broke");
      return;
    }
    buyStone(id);
    playSfx("coinSpend");
    setReactNonce((n) => n + 1);
    say("purchase");
  };

  const rerollUsed = shopView.rerolls >= SHOP_REROLLS_PER_DAY;
  const rerollBlocked =
    rerollUsed || shopView.bought.length > 0 || save.gold < SHOP_REROLL_COST;
  const rerollNote = rerollUsed
    ? "Grubbins restocks once a day."
    : shopView.bought.length > 0
      ? "No re-rolls after a purchase."
      : save.gold < SHOP_REROLL_COST
        ? "Not enough gold to re-roll."
        : "Re-rolls the whole shelf.";

  const reroll = () => {
    if (rerollBlocked) return;
    rerollShop(dayIndexLocal());
    playSfx("coinSpend");
    say("reroll");
  };
  const goHome = () => {
    playSfx("uiClose");
    onExit();
  };

  return (
    <CounterShop
      save={save}
      stock={stock}
      bought={shopView.bought}
      firstFree={firstFree}
      justBought={justBought}
      inspect={inspect}
      stone={stone}
      rerollBlocked={rerollBlocked}
      rerollNote={rerollNote}
      bark={bark}
      reactNonce={reactNonce}
      onHome={goHome}
      onReroll={reroll}
      onInspect={openInspect}
      onCloseInspect={() => { setInspect(null); setStone(null); }}
      onBuy={buy}
      onPack={() => say("mint")}
      onStone={openStone}
      onBuyStone={buyOneStone}
    />
  );
}
