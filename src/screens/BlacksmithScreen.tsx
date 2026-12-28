// ============================================================================
// BlacksmithScreen — the Forge. A full-screen App view (the ShopScreen
// pattern). What it looks like is "The Smithy" (components/forge/SmithyForge);
// the gear, plans and services (Forge, Salvage, Commission, Forge All) come
// from here.
//
// Everything is commit-first-then-theater (the Bag's grant-then-reveal rule):
// a forge's luck is rolled here, the pure fold lands in the save immediately,
// then the scene plays its sequence and one scheduled timeout fires the reveal
// cues at the scene's beat (components/forge/smith). All mutations go through
// the context's folds; this component only routes taps, plays sounds, and makes
// the smith swing.
// ============================================================================

import { useEffect, useMemo, useRef, useState } from "react";
import { useGameState } from "@/state/GameStateContext";
import type { SmithAct } from "@/components/forge/act";
import { pickPieces, revealMs } from "@/components/forge/smith";
import { bySlot as sortRacks } from "@/components/forge/racks";
import { SmithyForge } from "@/components/forge/SmithyForge";
import { makeItemKey, nextItemKey, parseItemKey } from "@/data/items";
import { canCombine } from "@/meta/inventory";
import {
  cameOut,
  canMend,
  COMMISSION_QUALITY,
  COMMISSION_STAR,
  canSalvage,
  FINE_QUALITY,
  forgeFold,
  masterKey,
  maxCommission,
  planForgeAll,
  rollCommission,
  rollForge,
  rollForgeAll,
  runForgeAll,
  salvageValue,
} from "@/meta/blacksmith";
import { STARMETAL_PRICE } from "@/meta/economy";
import { smithLevel } from "@/meta/smith";
import { playSfx, type SfxKey } from "@/audio/sfx";
import { playStinger } from "@/audio/music";
import { prefersReducedMotion } from "@/utils/motion";
import { generateSeed, RNG } from "@/utils/rng";
import { SMITH_BARKS, type SmithBark } from "./smithBarks";

interface Props {
  onExit: () => void;
}

const BARK_MS = 2600;
/** He grumbles aloud for these; over a plain forge the reveal chime is enough. */
const BARK_VOICE: Partial<Record<SmithBark, SfxKey>> = {
  greet: "smithGreet",
  bare: "smithGruff",
  upgraded: "smithHappy",
  commission: "smithHappy",
  montage: "smithGruff",
  failed: "smithGruff",
  cracked: "smithGruff",
  master: "smithHappy",
  spare: "smithHappy",
  fine: "smithHappy",
  mended: "smithHappy",
  levelup: "smithHappy",
  mixed: "smithGruff",
  starmetal: "smithHappy",
};

export function BlacksmithScreen({ onExit }: Props) {
  const { save, forgeItems, buyStarmetal, salvageItem, commissionItems, mendItem, teachSmith, respecSmith, forgeAll } =
    useGameState();

  // Owned stacks grouped by slot, in line-declaration → quality → star order.
  const bySlot = useMemo(() => sortRacks(save.items), [save.items]);
  const totalStacks = Object.values(bySlot).reduce((n, g) => n + g.length, 0);

  // The Forge All dry-run — button label, confirm panel, and the commit all
  // read the same walk, so preview ≡ result.
  const plan = useMemo(() => planForgeAll(save), [save]);

  // The smith's speech bubble.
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
  }, []);

  // The Forge's own luck: a fresh stream each visit, never the match RNG.
  const luck = useRef<RNG | null>(null);
  const roll = () => (luck.current ??= new RNG(generateSeed())).next();

  // ---- the scene's act trigger ---------------------------------------------
  const [act, setAct] = useState<SmithAct | null>(null);

  // One pending reveal cue, synced to the scene's exported beats. Latest wins:
  // the fold is already committed, so an interrupted reveal loses nothing.
  const revealTimer = useRef<number | null>(null);
  const scheduleReveal = (ms: number, sfx: SfxKey, bark: SmithBark, stinger = false) => {
    if (revealTimer.current !== null) window.clearTimeout(revealTimer.current);
    greeted.current = true;
    hush(); // he doesn't talk while he hammers
    revealTimer.current = window.setTimeout(() => {
      playSfx(sfx);
      if (stinger) playStinger("levelup");
      say(bark);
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
  const [teaching, setTeaching] = useState(false);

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
      if (teaching) setTeaching(false);
      else if (buying) setBuying(false);
      else if (confirmForgeAll) setConfirmForgeAll(false);
      else if (commissionOpen) setCommissionOpen(false);
      else if (selected !== null) setSelected(null);
      else onExit();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [teaching, buying, confirmForgeAll, commissionOpen, selected, onExit]);

  const bumpAct = (next: Omit<SmithAct, "nonce">) =>
    setAct((a) => ({ ...next, nonce: (a?.nonce ?? 0) + 1 }));

  /** Whether the work in hand lifts him a level. */
  const grew = (xp: number) => smithLevel(xp) > smithLevel(save.smith.xp);

  // ---- the services (commit first, then theater) ----------------------------
  const forge = (key: string, starmetal: boolean) => {
    const next = nextItemKey(key);
    if (!next || !canCombine(save, key).ok) return; // button gates; belt-and-braces
    const outcome = rollForge(save, key, roll, starmetal);
    const to = outcome === "master" ? masterKey(key)! : next;
    const qualityUp = parseItemKey(key)!.quality !== parseItemKey(to)!.quality;
    const wiser = grew(forgeFold(save, key, outcome, starmetal).smith!.xp);
    forgeItems(key, outcome, starmetal); // commit FIRST
    playSfx("coinSpend");
    const job = {
      kind: "craft", fromKey: key, toKey: to, qualityUp, outcome, starmetal,
      before: { items: save.items, loadouts: save.loadouts },
    } as const;
    bumpAct(job);
    const ms = revealMs(job, prefersReducedMotion());
    const said = outcome === "made" ? (qualityUp ? "upgraded" : wiser ? "levelup" : "forged") : wiser && outcome !== "master" ? "levelup" : outcome;
    scheduleReveal(ms, cameOut(outcome) ? "itemReveal" : "forgeFail", said, qualityUp || wiser || outcome === "master");
    setSelected(null); // clear the stage — the anvil is the show
  };

  const mend = (key: string) => {
    const to = nextItemKey(key);
    if (!to || !canMend(save, key).ok) return;
    mendItem(key); // commit FIRST
    playSfx("coinSpend");
    const job = { kind: "craft", fromKey: key, toKey: to, mend: true, before: { items: save.items, loadouts: save.loadouts } } as const;
    bumpAct(job);
    scheduleReveal(revealMs(job, prefersReducedMotion()), "itemReveal", "mended");
    setSelected(null);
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
    say("starmetal");
    setBuying(false);
  };

  const salvage = (key: string) => {
    const value = salvageValue(key);
    if (value == null || !canSalvage(save, key).ok) return;
    salvageItem(key); // commit FIRST
    bumpAct({ kind: "salvage", fromKey: key });
    scheduleReveal(revealMs({ kind: "salvage" }), "coinSpend", "salvage");
    setSelected(null);
  };

  const commitCommission = () => {
    if (!commissionPick) return;
    const n = Math.min(commissionQty, maxCommission(save));
    if (n < 1) {
      playSfx("uiDeny");
      return;
    }
    const fine = rollCommission(save, n, roll);
    const fineKey = makeItemKey(commissionPick, FINE_QUALITY, COMMISSION_STAR);
    const key = fine === n ? fineKey : makeItemKey(commissionPick, COMMISSION_QUALITY, COMMISSION_STAR);
    commissionItems(commissionPick, n, fine); // commit FIRST (whole batch, atomic)
    playSfx("coinSpend");
    bumpAct({ kind: "commission", toKey: key, count: n, fine, fineKey, before: { items: save.items, loadouts: save.loadouts } });
    scheduleReveal(revealMs({ kind: "commission", toKey: key }), "itemReveal", fine > 0 ? "fine" : "commission");
    setCommissionOpen(false);
  };

  const commitForgeAll = () => {
    if (plan.steps.length === 0) return;
    const outcomes = rollForgeAll(save, plan, roll);
    const { end, results } = runForgeAll(save, outcomes);
    const wiser = grew(end.smith!.xp);
    forgeAll(outcomes); // commit FIRST
    playSfx("coinSpend");
    const tally = { made: 0, master: 0, spare: 0, failed: 0, cracked: 0 };
    for (const r of results) {
      tally[r.outcome]++;
      if (r.outcome !== "made" && cameOut(r.outcome)) tally.made++;
    }
    const shown = pickPieces(results);
    const job = {
      kind: "montage", count: results.length, tally,
      pieces: shown.map((r) => (cameOut(r.outcome) ? r.to : r.from)),
      outcomes: shown.map((r) => r.outcome),
    } as const;
    bumpAct(job);
    const wrong = tally.failed + tally.cracked > 0;
    scheduleReveal(
      revealMs(job),
      tally.made > 0 ? "itemReveal" : "forgeFail",
      wiser ? "levelup" : !wrong ? "montage" : tally.made > 0 ? "mixed" : "failed",
      wiser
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

  return (
    <SmithyForge
      save={save} plan={plan} act={act} bark={bark} cheer={cheer}
      selected={selected} confirming={confirmForgeAll} buying={buying}
      commission={{ open: commissionOpen, pick: commissionPick, qty: commissionQty, max: commissionMax }}
      onHome={goHome}
      onSelect={(key) => (key === null ? setSelected(null) : openDetail(key))}
      teaching={teaching}
      onTeaching={(open) => {
        playSfx(open ? "uiOpen" : "uiClose");
        setTeaching(open);
      }}
      onTeach={teachSmith} onRespec={respecSmith}
      onForge={forge} onMend={mend} onSalvage={salvage} onAskStarmetal={askStarmetal} onBuyStarmetal={buyOneStarmetal}
      onAskForgeAll={(open) => (open ? askForgeAll() : setConfirmForgeAll(false))} onForgeAll={commitForgeAll}
      onCommission={(open) => (open ? openCommission() : setCommissionOpen(false))}
      onPick={pickPattern} onQty={setQty} onCommit={commitCommission}
    />
  );
}
