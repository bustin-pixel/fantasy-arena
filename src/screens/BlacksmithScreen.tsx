// ============================================================================
// BlacksmithScreen — the Forge. A full-screen App view (the ShopScreen
// pattern): animated smith set piece up top, the inventory + smith services
// below. Two looks, one forge: with pixel sprites on (the default) it is "The
// Smithy" (components/forge/SmithyForge); with them off, the hand-drawn screen
// at the foot of this file. Both get the same gear, plans and services from
// here. This ABSORBS the old BagSheet — inventory browsing, merge (now
// "Forge"), plus the new Salvage / Commission / Forge All services.
//
// Everything is commit-first-then-theater (the Bag's grant-then-reveal rule):
// a forge's luck is rolled here, the pure fold lands in the save immediately, then the scene plays its
// sequence and one scheduled timeout fires the reveal cues at the scene's
// exported beat. All mutations go through the context's folds; this component
// only routes taps, plays sounds, and makes the smith swing.
// ============================================================================

import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { ItemSlot } from "@/types";
import { useGameState } from "@/state/GameStateContext";
import {
  BlacksmithScene,
  COMMISSION_REVEAL_MS,
  craftRevealMs,
  SALVAGE_MS,
  SCENE_ASPECT,
  montageTotalMs,
  type SmithAct,
} from "@/components/BlacksmithScene";
import { pickPieces, revealMs } from "@/components/forge/smith";
import { forgeOdds, resultOf, runOdds } from "@/components/forge/odds";
import { bySlot as sortRacks } from "@/components/forge/racks";
import { SmithyForge } from "@/components/forge/SmithyForge";
import { GoldPill, ShardPill } from "@/components/CurrencyPills";
import { GameIcon } from "@/components/icons/GameIcon";
import { ItemIcon } from "@/components/ItemIcon";
import {
  BASE_LINES_BY_SLOT,
  describeItemKey,
  ITEM_LINES,
  makeItemKey,
  nextItemKey,
  parseItemKey,
} from "@/data/items";
import {
  availableCount,
  canCombine,
  countReferences,
  mergeCostFor,
  unitsLosingFuel,
} from "@/meta/inventory";
import {
  COMMISSION_QUALITY,
  COMMISSION_STAR,
  canSalvage,
  maxCommission,
  planForgeAll,
  rollForge,
  rollForgeAll,
  runForgeAll,
  salvageValue,
  takesStarmetal,
} from "@/meta/blacksmith";
import { COMMISSION_PRICE, STARMETAL_PRICE } from "@/meta/economy";
import { RARITIES } from "@/data/rarities";
import { getUnitDef } from "@/data/units";
import { playSfx, type SfxKey } from "@/audio/sfx";
import { playStinger } from "@/audio/music";
import type { PlayerSave } from "@/state/persistence";
import { usePixelArt } from "@/hooks/usePixelArt";
import { prefersReducedMotion } from "@/utils/motion";
import { generateSeed, RNG } from "@/utils/rng";
import { SMITH_BARKS, type SmithBark } from "./smithBarks";

interface Props {
  onExit: () => void;
}

const SLOT_LABELS: Record<ItemSlot, string> = {
  weapon: "Weapons",
  armor: "Armor",
  trinket: "Trinkets",
};

const BARK_MS = 2600;
/** He grumbles aloud for these; over a plain forge the reveal chime is enough. */
const BARK_VOICE: Partial<Record<SmithBark, SfxKey>> = {
  greet: "smithGreet",
  bare: "smithGruff",
  upgraded: "smithHappy",
  commission: "smithHappy",
  montage: "smithGruff",
  failed: "smithGruff",
  broke: "smithGruff",
  mixed: "smithGruff",
  starmetal: "smithHappy",
};

export function BlacksmithScreen({ onExit }: Props) {
  const { save, forgeItems, buyStarmetal, salvageItem, commissionItems, forgeAll } =
    useGameState();

  // Owned stacks grouped by slot, in line-declaration → quality → star order.
  const bySlot = useMemo(() => sortRacks(save.items), [save.items]);
  const totalStacks = Object.values(bySlot).reduce((n, g) => n + g.length, 0);

  // The Forge All dry-run — button label, confirm panel, and the commit all
  // read the same walk, so preview ≡ result.
  const plan = useMemo(() => planForgeAll(save), [save]);

  // Which look: the same Settings flag that swaps the unit roster.
  const pixelArt = usePixelArt();

  // The smith's speech bubble. Only The Smithy has a mouth to say it with.
  const [bark, setBark] = useState<{ text: string; nonce: number } | null>(null);
  const [cheer, setCheer] = useState(0);
  const barkCounts = useRef<Partial<Record<SmithBark, number>>>({});
  const barkTimer = useRef<number | null>(null);
  const say = (kind: SmithBark) => {
    const n = barkCounts.current[kind] ?? 0;
    barkCounts.current[kind] = n + 1;
    const lines = SMITH_BARKS[kind];
    setBark((b) => ({ text: lines[n % lines.length], nonce: (b?.nonce ?? 0) + 1 }));
    const voice = BARK_VOICE[kind];
    // A little rate jitter so repeat barks don't sound stamped out.
    if (voice) playSfx(voice, 0.95 + Math.random() * 0.1);
    if (barkTimer.current !== null) window.clearTimeout(barkTimer.current);
    barkTimer.current = window.setTimeout(() => setBark(null), BARK_MS);
  };
  const hush = () => {
    if (barkTimer.current !== null) window.clearTimeout(barkTimer.current);
    setBark(null);
  };
  const greeted = useRef(false);
  useEffect(() => {
    if (!pixelArt) return;
    const tm = window.setTimeout(() => {
      if (greeted.current) return; // already put to work
      greeted.current = true;
      say(totalStacks === 0 ? "bare" : "greet");
      setCheer((n) => n + 1);
    }, 450);
    return () => {
      window.clearTimeout(tm);
      hush();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pixelArt]);

  // The Forge's own luck: a fresh stream each visit, never the match RNG.
  const luck = useRef<RNG | null>(null);
  const roll = () => (luck.current ??= new RNG(generateSeed())).next();

  // ---- the scene's act trigger ---------------------------------------------
  const [act, setAct] = useState<SmithAct | null>(null);

  // One pending reveal cue, synced to the scene's exported beats. Latest wins:
  // the fold is already committed, so an interrupted reveal loses nothing.
  const revealTimer = useRef<number | null>(null);
  // How it came out, in words, for the hand-drawn look (The Smithy draws it).
  const [verdict, setVerdict] = useState("");
  const scheduleReveal = (ms: number, sfx: SfxKey, bark: SmithBark, stinger = false, words = "") => {
    if (revealTimer.current !== null) window.clearTimeout(revealTimer.current);
    greeted.current = true;
    setVerdict("");
    hush(); // he doesn't talk while he hammers
    revealTimer.current = window.setTimeout(() => {
      playSfx(sfx);
      if (stinger) playStinger("levelup");
      if (pixelArt) say(bark);
      setVerdict(words);
    }, ms);
  };
  useEffect(
    () => () => {
      if (revealTimer.current !== null) window.clearTimeout(revealTimer.current);
    },
    []
  );

  // ---- overlays -------------------------------------------------------------
  const [selected, setSelected] = useState<string | null>(null);
  const [commissionOpen, setCommissionOpen] = useState(false);
  const [commissionPick, setCommissionPick] = useState<string | null>(null);
  const [commissionQty, setCommissionQty] = useState(1);
  const [confirmForgeAll, setConfirmForgeAll] = useState(false);
  const [buying, setBuying] = useState(false);

  // How many commissions the wallet affords — the stepper ceiling / Max target.
  const commissionMax = Math.max(1, maxCommission(save));

  // A selected stack that got consumed (forged/salvaged away) clears itself.
  useEffect(() => {
    if (selected && !(save.items[selected] > 0)) setSelected(null);
  }, [save.items, selected]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      // Escape peels one layer: question → picker → detail → the Forge itself.
      if (buying) setBuying(false);
      else if (confirmForgeAll) setConfirmForgeAll(false);
      else if (commissionOpen) setCommissionOpen(false);
      else if (selected !== null) setSelected(null);
      else onExit();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [buying, confirmForgeAll, commissionOpen, selected, onExit]);

  // Scene sizing: fill the column width, capped to half the viewport height so
  // the pinned forge (sticky, see .smith-scene-wrap) always leaves at least
  // half the screen for the scrolling inventory. It deliberately does NOT
  // shrink to fit the inventory anymore — a full bag used to squeeze the forge
  // down to a stamp; the screen scrolls under the pinned forge instead.
  const wrapRef = useRef<HTMLDivElement>(null);
  const [sceneW, setSceneW] = useState(0);
  const measure = () => {
    const wrapW = wrapRef.current?.clientWidth ?? 0;
    const maxH = window.innerHeight * 0.5; // forge caps at half the viewport
    const target = Math.min(wrapW, Math.floor(maxH * SCENE_ASPECT));
    setSceneW((w) => (Math.abs(w - target) > 1 ? target : w));
  };
  useEffect(() => {
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(measure);

  // Brief pop on the grid cell of a fresh forge/commission result.
  const [justForged, setJustForged] = useState<string | null>(null);
  useEffect(() => {
    if (justForged === null) return;
    const tm = window.setTimeout(() => setJustForged(null), 700);
    return () => window.clearTimeout(tm);
  }, [justForged]);

  const bumpAct = (next: Omit<SmithAct, "nonce">) =>
    setAct((a) => ({ ...next, nonce: (a?.nonce ?? 0) + 1 }));

  // ---- the services (commit first, then theater) ----------------------------
  const forge = (key: string, starmetal: boolean) => {
    const to = nextItemKey(key);
    if (!to || !canCombine(save, key).ok) return; // button gates; belt-and-braces
    const qualityUp = parseItemKey(key)!.quality !== parseItemKey(to)!.quality;
    const outcome = rollForge(save, key, roll, starmetal);
    forgeItems(key, outcome, starmetal); // commit FIRST
    playSfx("coinSpend");
    const job = {
      kind: "craft", fromKey: key, toKey: to, qualityUp, outcome, starmetal,
      before: { items: save.items, loadouts: save.loadouts },
    } as const;
    bumpAct(job);
    const ms = pixelArt ? revealMs(job, prefersReducedMotion()) : craftRevealMs(to);
    if (outcome === "made") scheduleReveal(ms, "itemReveal", qualityUp ? "upgraded" : "forged", qualityUp);
    else scheduleReveal(ms, "forgeFail", outcome, false, resultOf({ ...job, nonce: 0 }));
    setJustForged(outcome === "made" ? to : null);
    setSelected(null); // clear the stage — the anvil is the show
  };

  const askStarmetal = (open: boolean) => {
    playSfx(open ? "uiOpen" : "uiClose");
    setBuying(open);
  };
  const buyOneStarmetal = () => {
    if (save.soulShards < STARMETAL_PRICE) {
      playSfx("uiDeny");
      return;
    }
    buyStarmetal();
    playSfx("coinSpend");
    if (pixelArt) say("starmetal");
    setBuying(false);
  };

  const salvage = (key: string) => {
    const value = salvageValue(key);
    if (value == null || !canSalvage(save, key).ok) return;
    salvageItem(key); // commit FIRST
    bumpAct({ kind: "salvage", fromKey: key });
    scheduleReveal(pixelArt ? revealMs({ kind: "salvage" }) : SALVAGE_MS, "coinSpend", "salvage");
    setSelected(null);
  };

  const commitCommission = () => {
    if (!commissionPick) return;
    const n = Math.min(commissionQty, maxCommission(save));
    if (n < 1) {
      playSfx("uiDeny");
      return;
    }
    const key = makeItemKey(commissionPick, COMMISSION_QUALITY, COMMISSION_STAR);
    commissionItems(commissionPick, n); // commit FIRST (whole batch, atomic)
    playSfx("coinSpend");
    bumpAct({ kind: "commission", toKey: key, count: n, before: { items: save.items, loadouts: save.loadouts } });
    scheduleReveal(pixelArt ? revealMs({ kind: "commission", toKey: key }) : COMMISSION_REVEAL_MS, "itemReveal", "commission");
    setJustForged(key);
    setCommissionOpen(false);
  };

  const commitForgeAll = () => {
    if (plan.steps.length === 0) return;
    const outcomes = rollForgeAll(save, plan, roll);
    const { results } = runForgeAll(save, outcomes);
    forgeAll(outcomes); // commit FIRST
    playSfx("coinSpend");
    const tally = { made: 0, failed: 0, broke: 0 };
    for (const r of results) tally[r.outcome]++;
    const shown = pickPieces(results);
    const job = {
      kind: "montage", count: results.length, tally,
      pieces: shown.map((r) => (r.outcome === "made" ? r.to : r.from)),
      outcomes: shown.map((r) => r.outcome),
    } as const;
    bumpAct(job);
    const wrong = tally.failed + tally.broke > 0;
    scheduleReveal(
      pixelArt ? revealMs(job) : montageTotalMs(results.length),
      tally.made > 0 ? "itemReveal" : "forgeFail",
      !wrong ? "montage" : tally.made > 0 ? "mixed" : "failed",
      false,
      wrong ? resultOf({ ...job, nonce: 0 }) : ""
    );
    setConfirmForgeAll(false);
    setSelected(null);
  };

  const openDetail = (key: string) => {
    playSfx("uiSelect");
    setSelected(key);
  };

  const goHome = () => {
    playSfx("uiClose");
    onExit();
  };
  const askForgeAll = () => {
    playSfx("uiOpen");
    setConfirmForgeAll(true);
  };
  const openCommission = () => {
    playSfx("uiOpen");
    setCommissionPick(null);
    setCommissionQty(1);
    setCommissionOpen(true);
  };
  const pickPattern = (lineId: string) => {
    playSfx("uiSelect");
    setCommissionPick(lineId);
  };
  const setQty = (n: number) => {
    playSfx("uiSelect");
    setCommissionQty(Math.min(commissionMax, Math.max(1, n)));
  };

  if (pixelArt) {
    return (
      <SmithyForge
        save={save} plan={plan} act={act} bark={bark} cheer={cheer}
        selected={selected} confirming={confirmForgeAll} buying={buying}
        commission={{ open: commissionOpen, pick: commissionPick, qty: commissionQty, max: commissionMax }}
        onHome={goHome}
        onSelect={(key) => (key === null ? setSelected(null) : openDetail(key))}
        onForge={forge} onSalvage={salvage} onAskStarmetal={askStarmetal} onBuyStarmetal={buyOneStarmetal}
        onAskForgeAll={(open) => (open ? askForgeAll() : setConfirmForgeAll(false))} onForgeAll={commitForgeAll}
        onCommission={(open) => (open ? openCommission() : setCommissionOpen(false))}
        onPick={pickPattern} onQty={setQty} onCommit={commitCommission}
      />
    );
  }

  return (
    <div className="smith-screen">
      <div className="smith-scene-wrap" ref={wrapRef}>
        {sceneW > 0 && <BlacksmithScene width={sceneW} act={act} />}
        <div className="smith-header">
          <button
            type="button"
            className="smith-back"
            onClick={goHome}
            aria-label="Back to Home"
          >
            ← Home
          </button>
          <div className="smith-pills">
            <ShardPill />
            <GoldPill />
          </div>
        </div>
        <h1 className="smith-title">The Forge</h1>
      </div>

      <div className="smith-body">
        {verdict && <p className="smith-verdict" role="status">{verdict}</p>}
        <div className="smith-actions">
          <button
            type="button"
            className="smith-service"
            disabled={plan.steps.length === 0}
            onClick={askForgeAll}
            title={
              plan.steps.length === 0
                ? "Nothing gold-mergeable right now — shard-fee work stays manual."
                : `${plan.steps.length} merges, ${plan.totalGold} gold total`
            }
          >
            <GameIcon name="forge" /> Forge All ×{plan.steps.length} —{" "}
            <GameIcon name="gold" /> {plan.totalGold.toLocaleString()}
          </button>
          <button
            type="button"
            className="smith-service"
            onClick={openCommission}
          >
            Commission… — <GameIcon name="gold" /> {COMMISSION_PRICE}
          </button>
        </div>

        {totalStacks === 0 && (
          <p className="smith-empty">
            The racks are bare — chests from battles, dungeons and endless
            milestones drop gear (dungeon bosses guard their own signature
            relics). Or commission the smith to forge a piece from scratch.
          </p>
        )}

        {(Object.keys(bySlot) as ItemSlot[]).map((slot) =>
          bySlot[slot].length === 0 ? null : (
            <section className="smith-section" key={slot}>
              <h3 className="smith-section-title">{SLOT_LABELS[slot]}</h3>
              <div className="smith-grid">
                {bySlot[slot].map((key) => {
                  const count = save.items[key];
                  const equipped = countReferences(save.loadouts, key);
                  return (
                    <button
                      key={key}
                      type="button"
                      className={`smith-cell${
                        justForged === key ? " just-forged" : ""
                      }`}
                      data-key={key}
                      onClick={() => openDetail(key)}
                      aria-label={ITEM_LINES[parseItemKey(key)!.lineId].name}
                    >
                      <ItemIcon itemKey={key} size={56} />
                      {count > 1 && <span className="smith-count">×{count}</span>}
                      {equipped > 0 && (
                        <span className="smith-equipped" title="Equipped">
                          E{equipped > 1 ? equipped : ""}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </section>
          )
        )}
      </div>

      {selected !== null && save.items[selected] > 0 && (
        <SmithDetail
          key={selected}
          itemKey={selected}
          count={save.items[selected]}
          save={save}
          onForge={(starmetal) => forge(selected, starmetal)}
          onBuy={() => askStarmetal(true)}
          onSalvage={() => salvage(selected)}
          onClose={() => setSelected(null)}
        />
      )}

      {commissionOpen && (
        <div
          className="smith-detail-overlay"
          onClick={() => setCommissionOpen(false)}
        >
          <div
            className="smith-detail smith-commission"
            role="dialog"
            aria-label="Commission the smith"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="smith-panel-title">Commission the Smith</h3>
            <p className="smith-panel-note">
              Any base pattern, forged fresh at {RARITIES[COMMISSION_QUALITY].label}{" "}
              ★, and it never fails. Dungeon relics can&rsquo;t be commissioned — bosses guard those.
            </p>
            {(Object.keys(SLOT_LABELS) as ItemSlot[]).map((slot) => (
              <div key={slot}>
                <h4 className="smith-section-title">{SLOT_LABELS[slot]}</h4>
                <div className="smith-com-grid">
                  {BASE_LINES_BY_SLOT[slot].map((lineId) => {
                    const key = makeItemKey(
                      lineId,
                      COMMISSION_QUALITY,
                      COMMISSION_STAR
                    );
                    return (
                      <button
                        key={lineId}
                        type="button"
                        className={`smith-com-card${
                          commissionPick === lineId ? " selected" : ""
                        }`}
                        onClick={() => pickPattern(lineId)}
                      >
                        <ItemIcon itemKey={key} size={44} hideStars />
                        <span className="smith-com-name">
                          {ITEM_LINES[lineId].name}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
            {/* Fixed-height (3-line) preview — flavour clamps to 1 line, stats
                to 2 — so picking a pattern NEVER resizes the panel. */}
            <div className="smith-com-desc">
              {commissionPick ? (
                <>
                  <span className="smith-com-flavor">
                    {ITEM_LINES[commissionPick].desc}
                  </span>
                  <span className="smith-com-stats">
                    {describeItemKey(
                      makeItemKey(commissionPick, COMMISSION_QUALITY, COMMISSION_STAR)
                    ).join(" · ")}
                  </span>
                </>
              ) : (
                <span className="smith-com-desc-empty">
                  Pick a pattern to preview it — forged fresh at{" "}
                  {RARITIES[COMMISSION_QUALITY].label} ★.
                </span>
              )}
            </div>
            <div className="smith-detail-actions smith-com-actions">
              <button
                type="button"
                className="btn smith-close smith-com-close"
                onClick={() => setCommissionOpen(false)}
              >
                Close
              </button>
              <div className="smith-com-buy">
                <div className="smith-com-qty" role="group" aria-label="How many">
                  <button
                    type="button"
                    className="smith-qty-btn"
                    aria-label="One fewer"
                    disabled={commissionQty <= 1}
                    onClick={() => setQty(commissionQty - 1)}
                  >
                    −
                  </button>
                  <span className="smith-qty-n" aria-live="polite">
                    ×{commissionQty}
                  </span>
                  <button
                    type="button"
                    className="smith-qty-btn"
                    aria-label="One more"
                    disabled={commissionQty >= commissionMax}
                    onClick={() => setQty(commissionQty + 1)}
                  >
                    +
                  </button>
                  <button
                    type="button"
                    className="smith-qty-max"
                    disabled={commissionQty >= commissionMax}
                    onClick={() => setQty(commissionMax)}
                  >
                    Max
                  </button>
                </div>
                <button
                  type="button"
                  className={`btn btn-gold smith-com-commit${
                    save.gold < COMMISSION_PRICE * commissionQty ? " cant" : ""
                  }`}
                  disabled={
                    !commissionPick ||
                    save.gold < COMMISSION_PRICE * commissionQty
                  }
                  onClick={commitCommission}
                >
                  Commission{commissionQty > 1 ? ` ×${commissionQty}` : ""} —{" "}
                  <GameIcon name="gold" />{" "}
                  {(COMMISSION_PRICE * commissionQty).toLocaleString()}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {buying && (
        <div className="smith-detail-overlay" onClick={() => askStarmetal(false)}>
          <div className="smith-detail" role="dialog" aria-label="Buy Starmetal" onClick={(e) => e.stopPropagation()}>
            <h3 className="smith-panel-title">Buy Starmetal?</h3>
            <p className="smith-panel-note">
              A glowing lump of metal from a fallen star. Melt one into the forge and a
              Legendary piece can&rsquo;t fail. Dungeon bosses carry one, very rarely.
            </p>
            <p className="smith-warning">
              <GameIcon name="warning" /> This spends {STARMETAL_PRICE.toLocaleString()} of your{" "}
              {save.soulShards.toLocaleString()} Soul Shards.
            </p>
            <div className="smith-detail-actions">
              <button type="button" className="btn smith-close" onClick={() => askStarmetal(false)}>
                Cancel
              </button>
              <button type="button" className="btn btn-gold" disabled={save.soulShards < STARMETAL_PRICE} onClick={buyOneStarmetal}>
                Buy 1 — <GameIcon name="shard" /> {STARMETAL_PRICE.toLocaleString()}
              </button>
            </div>
          </div>
        </div>
      )}

      {confirmForgeAll && (
        <div
          className="smith-detail-overlay"
          onClick={() => setConfirmForgeAll(false)}
        >
          <div
            className="smith-detail"
            role="dialog"
            aria-label="Forge everything"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="smith-panel-title">Forge everything?</h3>
            <p className="smith-panel-note">
              {plan.steps.length} merge{plan.steps.length === 1 ? "" : "s"} for{" "}
              <GameIcon name="gold" /> {plan.totalGold.toLocaleString()}. {runOdds(plan)} Shard-fee work (legendary tier)
              is left for your own hand.
            </p>
            {plan.touchesEquipped && (
              <p className="smith-warning">
                <GameIcon name="warning" /> Uses gear your units are wearing —
                upgrades stay equipped where possible.
              </p>
            )}
            <div className="smith-detail-actions">
              <button
                type="button"
                className="btn smith-close"
                onClick={() => setConfirmForgeAll(false)}
              >
                Cancel
              </button>
              <button type="button" className="btn btn-gold" onClick={commitForgeAll}>
                <GameIcon name="forge" /> Forge All
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// The item detail overlay — the BagSheet detail pane reborn as a floating
// panel (the shop-inspect pattern), with Forge AND Salvage actions.
// ---------------------------------------------------------------------------

interface SmithDetailProps {
  itemKey: string;
  count: number;
  save: PlayerSave;
  onForge: (starmetal: boolean) => void;
  onBuy: () => void;
  onSalvage: () => void;
  onClose: () => void;
}

function SmithDetail({
  itemKey,
  count,
  save,
  onForge,
  onBuy,
  onSalvage,
  onClose,
}: SmithDetailProps) {
  const p = parseItemKey(itemKey)!;
  const rarity = RARITIES[p.quality];
  const next = nextItemKey(itemKey);
  // What THIS player pays: nothing for the pair the smith gave away.
  const cost = mergeCostFor(save, itemKey);
  const onTheHouse = cost != null && cost.gold === 0 && cost.shards === 0;
  const check = canCombine(save, itemKey);
  const [star, setStar] = useState(false);
  const using = star && save.starmetal > 0;
  const odds = forgeOdds(save, itemKey, using);
  const losing = unitsLosingFuel(save, itemKey);
  const free = availableCount(save.items, save.loadouts, itemKey);
  const melt = canSalvage(save, itemKey);
  const meltValue = salvageValue(itemKey);
  const holders = Object.keys(save.loadouts)
    .filter((defId) => {
      const l = save.loadouts[defId];
      return l.weapon === itemKey || l.armor === itemKey || l.trinket === itemKey;
    })
    .sort();

  const costLabel: ReactNode = cost ? (
    onTheHouse ? (
      "free"
    ) : cost.shards > 0 ? (
      <>
        <GameIcon name="shard" /> {cost.shards} shards
      </>
    ) : (
      <>
        <GameIcon name="gold" /> {cost.gold}g
      </>
    )
  ) : (
    ""
  );
  const blockLabel: ReactNode = check.ok
    ? null
    : check.reason === "copies"
      ? "Need 2 copies"
      : check.reason === "gold"
        ? `Need ${cost?.gold}g`
        : check.reason === "shards"
          ? (
            <>
              Need <GameIcon name="shard" /> {cost?.shards} shards
            </>
          )
          : check.reason === "capped"
            ? "Fully upgraded"
            : null;

  return (
    <div className="smith-detail-overlay" onClick={onClose}>
      <div
        className="smith-detail"
        style={{ borderColor: rarity.color }}
        role="dialog"
        aria-label={`${p.line.name} details`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="smith-detail-head">
          <ItemIcon itemKey={itemKey} size={64} />
          <div className="smith-detail-title">
            <span className="smith-detail-name" style={{ color: rarity.color }}>
              {p.line.name}
            </span>
            <span className="smith-detail-tier">
              {rarity.label} {"★".repeat(p.star)}
              {p.line.dungeonId && (
                <span className="smith-detail-sig"> · dungeon relic</span>
              )}
            </span>
            <span className="smith-detail-counts">
              Owned ×{count} · {free} free
              {holders.length > 0 &&
                ` · worn by ${holders.map((id) => getUnitDef(id).name).join(", ")}`}
            </span>
          </div>
        </div>
        <p className="smith-detail-desc">{p.line.desc}</p>
        <ul className="smith-detail-effects">
          {describeItemKey(itemKey).map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>

        {next && (
          <div className="smith-next">
            <div className="smith-next-head">
              Next: {RARITIES[parseItemKey(next)!.quality].label}{" "}
              {"★".repeat(parseItemKey(next)!.star)}
            </div>
            <ul className="smith-detail-effects next">
              {describeItemKey(next).map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
            {odds && <p className={`smith-odds${odds.chance === 0 ? " sure" : ""}`}>{odds.text}</p>}
          </div>
        )}
        {!next && (
          <div className="smith-maxed">Fully upgraded — legendary ★★★</div>
        )}

        <div className="smith-detail-buttons">
          {takesStarmetal(itemKey) && (
            <div className="smith-star-row">
              <button type="button" className="btn" aria-pressed={using} disabled={save.starmetal < 1} onClick={() => setStar(!star)}>
                <GameIcon name="starmetal" /> {using ? "Starmetal added" : "Add Starmetal"} ({save.starmetal})
              </button>
              <button type="button" className="btn" disabled={save.soulShards < STARMETAL_PRICE} onClick={onBuy}>
                Buy 1 — <GameIcon name="shard" /> {STARMETAL_PRICE.toLocaleString()}
              </button>
            </div>
          )}
          {next && (
            <button
              type="button"
              className="btn btn-add smith-forge-btn"
              disabled={!check.ok}
              onClick={() => onForge(using)}
            >
              {check.ok ? (
                <>
                  <GameIcon name="forge" /> Forge 2 → 1 ({costLabel})
                </>
              ) : (
                blockLabel ?? "Forge"
              )}
            </button>
          )}
          {check.ok && losing.length > 0 && (
            <span className="smith-warning">
              <GameIcon name="warning" /> Uses gear equipped on{" "}
              {losing.map((id) => getUnitDef(id).name).join(", ")} —{" "}
              {getUnitDef(losing[0]).name} keeps the upgraded item
            </span>
          )}
          <button
            type="button"
            className="btn smith-salvage-btn"
            disabled={!melt.ok}
            onClick={onSalvage}
          >
            {melt.ok
              ? (
                <>
                  Salvage 1 — +<GameIcon name="gold" /> {meltValue}
                </>
              )
              : melt.ok === false && melt.reason === "equipped"
                ? "All copies equipped — unequip first"
                : "Salvage"}
          </button>
          <button type="button" className="btn smith-close" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
