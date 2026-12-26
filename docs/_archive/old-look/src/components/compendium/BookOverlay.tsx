// ============================================================================
// BookOverlay — the library's open-book ceremony. A tapped spine becomes a
// tome that scales up and swings its cover open (CSS 3D, phased by chained
// timeouts), revealing two-page spreads. Page turns animate a
// real flipping leaf (front face = the outgoing right page, back face = the
// incoming left page) over the static pages beneath. Monster pages reuse the
// bestiary's 3-tier reveal; the boss showcase closes every dungeon book; the
// items book pages hand off to ItemDetailPane. Defeated monsters bubble up
// via onOpenUnit — the screen renders the existing UnitDetail on top.
//
// That is the hand-drawn look. With pixel sprites on, keep/KeepBook opens
// instead, under the same props and class names.
// ============================================================================

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { getUnitDef, SLAYER_MONSTER_IDS } from "@/data/units";
import {
  SLAYER_DMG_PER_LEVEL,
  SLAYER_LEVEL_CAP,
  slayerLevelFromKills,
  slayerProgress,
} from "@/meta/slayer";
import { RARITIES } from "@/data/rarities";
import { ITEM_LINES, makeItemKey } from "@/data/items";
import { BOONS, boonMaxStacks } from "@/data/boons";
import { rarityColor } from "@/components/BoonPickOverlay";
import { renderPortrait } from "@/engine/Renderer";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { ItemIcon } from "@/components/ItemIcon";
import { playSfx } from "@/audio/sfx";
import type { BestiaryEntry, PlayerSave } from "@/state/persistence";
import { ownsLine, shadeHex, type BookPage } from "./books";
import { ItemDetailPane } from "./ItemDetailPane";
import { drawSplash } from "./splashArt";
import { KeepBook, type BookProps } from "@/components/keep/KeepBook";
import { usePixelArt } from "@/hooks/usePixelArt";

// --- the bestiary 3-tier reveal (same contract the flat compendium had) -----

type RevealTier = "undiscovered" | "encountered" | "defeated";

function tierOf(entry: BestiaryEntry | undefined): RevealTier {
  if (entry?.defeated) return "defeated";
  if (entry?.encountered) return "encountered";
  return "undiscovered";
}

/** Silhouette fills for the two hidden tiers (drawn over the card art bg). */
const SILHOUETTE: Record<Exclude<RevealTier, "defeated">, string> = {
  undiscovered: "#0d0b08",
  encountered: "#4a4438",
};

// Portrait bitmap sizes; CSS scales the canvas to the card, so these just set
// resolution (96 matches the old flat grid — crisp at every card width).
const ART = 96;
const BOSS_ART = 120;

/** How long the cover-open transition waits behind the scale-in. */
const PULL_MS = 380;
const CLOSE_MS = 450;
/** Must match the .book-flip keyframes duration in styles.css. */
const FLIP_MS = 560;

// ---------------------------------------------------------------------------
// Cards
// ---------------------------------------------------------------------------

function Portrait({
  defId,
  tier,
  size,
}: {
  defId: string;
  tier: RevealTier;
  size: number;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const spriteEpoch = useSpriteEpoch();
  // Paint BEFORE the browser shows the frame (not useEffect, which runs after):
  // a page turn mounts fresh card canvases as the leaf lands, and a one-frame
  // blank canvas reads as a flicker of the cards on mobile.
  useLayoutEffect(() => {
    const ctx = ref.current?.getContext("2d");
    if (!ctx) return;
    renderPortrait(
      ctx,
      defId,
      size,
      tier === "defeated" ? undefined : { silhouette: SILHOUETTE[tier] }
    );
  }, [defId, tier, size, spriteEpoch]);
  return <canvas ref={ref} width={size} height={size} className="card-canvas" />;
}

/** An oil-vignette painting, sized to whatever box CSS gives it. Painted once
 *  per book (the splash PRNG is seeded, so repaints are identical anyway).
 *  `cover` marks the portrait book-cover box, where some paintings crop a
 *  plate-scale cutout instead of squeezing (see COVER_FOCAL in splashArt). */
function SplashArt({
  bookId,
  className,
  cover,
}: {
  bookId: string;
  className: string;
  cover?: boolean;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  // Layout effect: paint the splash before the frame is shown so a page turn
  // never flashes a blank plate (same reason as Portrait above).
  useLayoutEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const w = canvas.clientWidth || 200;
    const h = canvas.clientHeight || 130;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawSplash(ctx, bookId, w, h, { cover });
  }, [bookId, cover]);
  return <canvas ref={ref} className={className} aria-hidden />;
}

const SLAYER_ROMAN = ["", "I", "II", "III", "IV", "V"];

/** The compendium slayer track: lifetime kills → slayer level → bonus damage
 *  vs exactly this monster. Renders nothing for untracked defIds (heroes on
 *  the treatise/heroes pages, quest-catalyst rares), so callers can attach it
 *  to any revealed card unconditionally. */
function SlayerTrack({ defId, kills }: { defId: string; kills: number }) {
  if (!SLAYER_MONSTER_IDS.has(defId)) return null;
  const { level, into, needed } = slayerProgress(kills);
  const mastered = level >= SLAYER_LEVEL_CAP;
  const fillPct = mastered ? 100 : (into / (into + (needed ?? 1))) * 100;
  return (
    <span className="book-slayer">
      <span className="book-slayer-row">
        <span>{level > 0 ? `Slayer ${SLAYER_ROMAN[level]}` : "Slayer"}</span>
        {level > 0 && (
          <span className="book-slayer-bonus">
            +{Math.round(level * SLAYER_DMG_PER_LEVEL * 100)}%
          </span>
        )}
      </span>
      <span className="book-slayer-bar" aria-hidden>
        <span className="book-slayer-fill" style={{ width: `${fillPct}%` }} />
      </span>
      <span className="book-slayer-sub">
        {mastered ? `${kills} slain · Mastered` : `${kills} slain · ${needed} to next`}
      </span>
    </span>
  );
}

function MonsterCard({
  defId,
  tier,
  kills,
  onOpen,
}: {
  defId: string;
  tier: RevealTier;
  kills: number;
  onOpen: (defId: string) => void;
}) {
  const def = getUnitDef(defId);
  const rarity = RARITIES[def.rarity];
  const revealed = tier === "defeated";
  // Mastery gilding: a slayer-capped monster's card wears a gold frame — the
  // visible trophy for 200 kills (trackable monsters only; heroes never gild).
  const mastered =
    revealed &&
    SLAYER_MONSTER_IDS.has(defId) &&
    slayerLevelFromKills(kills) >= SLAYER_LEVEL_CAP;
  return (
    <button
      type="button"
      className={`comp-card book-card ${tier}${mastered ? " mastered" : ""}`}
      style={{ borderColor: revealed ? rarity.color : "#8a6a3a55" }}
      onClick={revealed ? () => onOpen(defId) : undefined}
      disabled={!revealed}
      aria-label={
        revealed
          ? `${def.name} — view lore`
          : tier === "encountered"
            ? `${def.name} — defeat one to unlock`
            : "Undiscovered"
      }
    >
      <Portrait defId={defId} tier={tier} size={ART} />
      <span className="card-name">{tier === "undiscovered" ? "???" : def.name}</span>
      {!revealed && (
        <span className="comp-hint-tag">{tier === "encountered" ? "Sighted" : "Unknown"}</span>
      )}
      {revealed && <SlayerTrack defId={defId} kills={kills} />}
    </button>
  );
}

function ItemCard({
  lineId,
  owned,
  onPick,
}: {
  lineId: string;
  owned: boolean;
  onPick: (lineId: string) => void;
}) {
  const line = ITEM_LINES[lineId];
  return (
    <button
      type="button"
      className="comp-card book-card item defeated"
      style={{ borderColor: line.dungeonId ? "#f5b301" : "#8a6a3a55" }}
      onClick={() => onPick(lineId)}
      aria-label={`${line.name} — view details`}
    >
      <ItemIcon itemKey={makeItemKey(lineId, "rare", 1)} size={ART - 20} hideStars />
      <span className="card-name">{line.name}</span>
      <span className="comp-hint-tag">{owned ? "Owned ✓" : "Unfound"}</span>
    </button>
  );
}

/** One Endless boon as a treatise row (Book of Boons): rarity-inked name, the
 *  full card text, and the offer quirks (unique / needs-a-fallen-ally) spelled
 *  out. Plain rules reference — nothing to tap, nothing to unlock. */
function BoonRow({ boonId }: { boonId: string }) {
  const boon = BOONS[boonId];
  const color = rarityColor(boon.rarity);
  return (
    <div className="book-boon" style={{ borderLeftColor: color }}>
      <span className="book-boon-name">
        {boon.name}
        <span className="book-boon-rarity" style={{ color }}>
          {boon.rarity}
        </span>
        {/* How many times this can be taken. For the deep tiers the rule is
            stronger than "once" — taking ANY legendary closes the legendary tier
            for the whole run — so that tag REPLACES the count rather than sitting
            beside it, which just read as the same rule said twice. */}
        {boon.rarity === "legendary" || boon.rarity === "mythic" ? (
          <span className="book-boon-tag">one {boon.rarity} per run</span>
        ) : boonMaxStacks(boon) === 1 ? (
          <span className="book-boon-tag">once per run</span>
        ) : (
          <span className="book-boon-tag">{boonMaxStacks(boon)} ranks</span>
        )}
        {boon.offerIf === "allyDead" && (
          <span className="book-boon-tag">offered when an ally has fallen</span>
        )}
        {boon.offerIf === "hasSpell" && (
          <span className="book-boon-tag">needs a battle spell</span>
        )}
        {/* The deep tiers are gated by wave; without this the book would list
            blessings a player could never understand the absence of. */}
        {boon.minWave != null && (
          <span className="book-boon-tag">from wave {boon.minWave}</span>
        )}
      </span>
      <span className="book-boon-desc">{boon.description}</span>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Pages
// ---------------------------------------------------------------------------

function PageView({
  page,
  save,
  pageNo,
  onOpenUnit,
  onPickItem,
}: {
  page: BookPage;
  save: PlayerSave;
  pageNo?: number;
  onOpenUnit: (defId: string) => void;
  onPickItem: (lineId: string) => void;
}) {
  if (page.title) {
    return (
      <div className="book-pagebody book-titlepage">
        <span className="book-title-rule" aria-hidden />
        <h2 className="book-title-plate">{page.heading}</h2>
        <span className="book-title-rule" aria-hidden />
        {pageNo != null && <span className="book-pgno">{pageNo}</span>}
      </div>
    );
  }
  if (page.boss) {
    const tier = tierOf(save.bestiary[page.boss.defId]);
    const def = getUnitDef(page.boss.defId);
    const revealed = tier === "defeated";
    return (
      <div className="book-pagebody">
        <h4 className="book-page-heading">{page.heading}</h4>
        <button
          type="button"
          className={`book-bossbox ${tier}`}
          onClick={revealed ? () => onOpenUnit(page.boss!.defId) : undefined}
          disabled={!revealed}
          aria-label={revealed ? `${def.name} — view lore` : "Boss not yet slain"}
        >
          <Portrait defId={page.boss.defId} tier={tier} size={BOSS_ART} />
          <span className="book-boss-name">{tier === "undiscovered" ? "???" : def.name}</span>
          <span className="book-boss-tag">
            {revealed ? "Slain — lore recorded" : tier === "encountered" ? "Sighted" : "Awaits below"}
          </span>
          {revealed && (
            <SlayerTrack
              defId={page.boss.defId}
              kills={save.monsterKills[page.boss.defId] ?? 0}
            />
          )}
        </button>
        {page.rareTag && <div className="book-rare-tag">{page.rareTag}</div>}
        {page.note && <p className="book-page-note">{page.note}</p>}
        {pageNo != null && <span className="book-pgno">{pageNo}</span>}
      </div>
    );
  }
  return (
    <div className="book-pagebody">
      {page.heading && <h4 className="book-page-heading">{page.heading}</h4>}
      {page.sub && <p className="book-page-sub">{page.sub}</p>}
      {page.art && (
        <div className="book-splash-plate">
          <SplashArt bookId={page.art} className="book-splash-canvas" cover />
        </div>
      )}
      {page.entries.length > 0 &&
        // Boon pages are full-width treatise rows, not the 2×2 card grid
        // (pages are homogeneous — a page is either cards or boons).
        (page.entries[0].kind === "boon" ? (
          <div className="book-boons">
            {page.entries.map(
              (e) => e.kind === "boon" && <BoonRow key={e.boonId} boonId={e.boonId} />
            )}
          </div>
        ) : (
          <div className="book-cards">
            {page.entries.map((e) =>
              e.kind === "monster" ? (
                <MonsterCard
                  key={e.defId}
                  defId={e.defId}
                  kills={save.monsterKills[e.defId] ?? 0}
                  tier={
                    // Treatise pages: your own warband's instincts are no
                    // secret — owning the unit reveals its card here.
                    page.knownReveal && save.unlockedUnits.includes(e.defId)
                      ? "defeated"
                      : tierOf(save.bestiary[e.defId])
                  }
                  onOpen={onOpenUnit}
                />
              ) : e.kind === "item" ? (
                <ItemCard
                  key={e.lineId}
                  lineId={e.lineId}
                  owned={ownsLine(save, e.lineId)}
                  onPick={onPickItem}
                />
              ) : null
            )}
          </div>
        ))}
      {page.rareTag && <div className="book-rare-tag">{page.rareTag}</div>}
      {page.note && <p className="book-page-note">{page.note}</p>}
      {pageNo != null && <span className="book-pgno">{pageNo}</span>}
    </div>
  );
}

// ---------------------------------------------------------------------------
// The overlay
// ---------------------------------------------------------------------------

type Phase = "enter" | "pull" | "open" | "closing";
interface Flip {
  dir: 1 | -1;
  from: number;
  to: number;
}

export function BookOverlay(props: BookProps) {
  return usePixelArt() ? <KeepBook {...props} /> : <DrawnBook {...props} />;
}

/** `keysSuspended`: a UnitDetail is stacked on top — its own Escape handler
 *  closes it, and ours must not also close the book on the same keypress. */
function DrawnBook({ book, save, keysSuspended = false, onOpenUnit, onClose }: BookProps) {
  const [phase, setPhase] = useState<Phase>("enter");
  const [idx, setIdx] = useState(0);
  const [flip, setFlip] = useState<Flip | null>(null);
  const [itemSel, setItemSel] = useState<string | null>(null);
  const closingRef = useRef(false);
  /** Guards the one-shot opening auto-turn so it fires only on first open. */
  const autoTurnedRef = useRef(false);
  // Swipe-to-turn bookkeeping: where the pointer went down on the spread, and
  // whether that gesture became a swipe (so the click it ends with is eaten
  // instead of opening whatever card it landed on).
  const dragRef = useRef<{ x: number; y: number } | null>(null);
  const swipedRef = useRef(false);
  // Backdrop guard: only a press that STARTED on the dim backdrop may close
  // the book — a page-drag released past the tome's edge (or a click bubbling
  // out of the stacked item pane) resolves its click on the root and must not.
  const downOnBackdropRef = useRef(false);

  const beginClose = () => {
    if (closingRef.current) return;
    closingRef.current = true;
    playSfx("bookClose");
    setPhase("closing");
    window.setTimeout(onClose, CLOSE_MS);
  };

  // Entrance timeline: the tome scales up off the shelf already open to the
  // title spread (no cover swing — the book has no painted cover page). `pull`
  // starts the scale-in; `open` (a beat later) enables page turns and plays the
  // open cue.
  useEffect(() => {
    const t1 = window.setTimeout(() => setPhase("pull"), 20);
    const t2 = window.setTimeout(() => {
      playSfx("bookOpen");
      setPhase("open");
    }, PULL_MS);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, []);

  // Escape closes the item pane first, then the book (DungeonMapSheet pattern).
  const itemSelRef = useRef(itemSel);
  itemSelRef.current = itemSel;
  const suspendedRef = useRef(keysSuspended);
  suspendedRef.current = keysSuspended;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || suspendedRef.current) return;
      if (itemSelRef.current) {
        playSfx("uiClose");
        setItemSel(null);
      } else {
        beginClose();
      }
    };
    window.addEventListener("keydown", onKey);
    document.body.classList.add("modal-open");
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.classList.remove("modal-open");
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // A stacked UnitDetail removes modal-open when it unmounts (its own
  // cleanup); restore the scroll freeze while the book is still open.
  useEffect(() => {
    if (!keysSuspended) document.body.classList.add("modal-open");
  }, [keysSuspended]);

  const spreads = book.spreads;
  const doFlip = (dir: 1 | -1) => {
    if (flip || phase !== "open") return;
    const to = idx + dir;
    if (to < 0 || to >= spreads.length) return;
    playSfx("pageFlip");
    setFlip({ dir, from: idx, to });
    window.setTimeout(() => {
      setIdx(to);
      setFlip(null);
    }, FLIP_MS);
  };

  // Opening ceremony: once the tome has settled open on the title page, turn a
  // single leaf on its own so the book "opens to" its first content spread
  // (square art + denizens). One-shot — manual turns take over afterward.
  useEffect(() => {
    if (phase !== "open" || autoTurnedRef.current) return;
    autoTurnedRef.current = true;
    const t = window.setTimeout(() => doFlip(1), 480);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase]);

  // Static pages under the flipping leaf: during a forward flip the left page
  // stays on the OLD spread while the right already shows the NEW one (the
  // leaf covers the seam mid-turn); mirrored for backward.
  const leftPage = flip ? spreads[flip.dir === 1 ? flip.from : flip.to].left : spreads[idx].left;
  const rightPage = flip ? spreads[flip.dir === 1 ? flip.to : flip.from].right : spreads[idx].right;
  const leafFront = flip ? spreads[flip.dir === 1 ? flip.from : flip.to].right : null;
  const leafBack = flip ? spreads[flip.dir === 1 ? flip.to : flip.from].left : null;

  const openUnit = (defId: string) => {
    playSfx("compendiumReveal");
    onOpenUnit(defId);
  };
  const pickItem = (lineId: string) => {
    playSfx("uiSelect");
    setItemSel(lineId);
  };

  const pageProps = { save, onOpenUnit: openUnit, onPickItem: pickItem };

  /** Mostly-horizontal drag of ≥44px across the spread turns the page. */
  const SWIPE_PX = 44;
  const onSpreadDown = (e: React.PointerEvent) => {
    dragRef.current = { x: e.clientX, y: e.clientY };
    swipedRef.current = false;
  };
  const onSpreadUp = (e: React.PointerEvent) => {
    const d = dragRef.current;
    dragRef.current = null;
    if (!d) return;
    const dx = e.clientX - d.x;
    const dy = e.clientY - d.y;
    if (Math.abs(dx) >= SWIPE_PX && Math.abs(dx) > Math.abs(dy) * 1.4) {
      swipedRef.current = true;
      doFlip(dx < 0 ? 1 : -1);
    }
  };
  const onSpreadClickCapture = (e: React.MouseEvent) => {
    if (swipedRef.current) {
      swipedRef.current = false;
      e.preventDefault();
      e.stopPropagation();
    }
  };

  return (
    <div
      className={`detail-overlay book-ceremony phase-${phase}`}
      style={
        {
          "--leather": book.leather,
          "--leather-dk": shadeHex(book.leather, -45),
          "--leather-lt": shadeHex(book.leather, 30),
          "--accent": book.accent,
        } as React.CSSProperties
      }
      onPointerDown={(e) => {
        downOnBackdropRef.current = e.target === e.currentTarget;
      }}
      onClick={() => {
        if (downOnBackdropRef.current) beginClose();
        downOnBackdropRef.current = false;
      }}
    >
      <div className="book-tome" role="dialog" aria-label={book.title} onClick={(e) => e.stopPropagation()}>
        <div
          className="book-spread"
          onPointerDown={onSpreadDown}
          onPointerUp={onSpreadUp}
          onPointerCancel={() => (dragRef.current = null)}
          onClickCapture={onSpreadClickCapture}
        >
          <div className="book-page left">
            <PageView page={leftPage} pageNo={idx * 2 + 1} {...pageProps} />
          </div>
          <div className="book-page right">
            <PageView page={rightPage} pageNo={idx * 2 + 2} {...pageProps} />
          </div>
          {flip && leafFront && leafBack && (
            <div className={`book-leaf ${flip.dir === 1 ? "next" : "prev"}`} aria-hidden>
              <div className="book-leaf-face front">
                <PageView page={leafFront} {...pageProps} />
              </div>
              <div className="book-leaf-face back">
                <PageView page={leafBack} {...pageProps} />
              </div>
            </div>
          )}
        </div>

        <button className="detail-close book-close" onClick={beginClose} aria-label="Close the book">
          ✕
        </button>
        <div className="book-nav">
          <button type="button" onClick={() => doFlip(-1)} disabled={idx === 0 || !!flip} aria-label="Previous pages">
            ‹
          </button>
          <span className="book-nav-count">
            {idx + 1} / {spreads.length}
          </span>
          <button
            type="button"
            onClick={() => doFlip(1)}
            disabled={idx === spreads.length - 1 || !!flip}
            aria-label="Next pages"
          >
            ›
          </button>
        </div>
      </div>

      {itemSel && (
        <ItemDetailPane
          lineId={itemSel}
          save={save}
          onClose={() => {
            playSfx("uiClose");
            setItemSel(null);
          }}
        />
      )}
    </div>
  );
}
