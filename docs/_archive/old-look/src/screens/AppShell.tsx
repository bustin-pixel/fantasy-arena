import { useEffect, useRef, useState, type CSSProperties } from "react";
import { HubScreen } from "@/screens/HubScreen";
import { HomeScreen } from "@/screens/HomeScreen";
import { CompendiumScreen } from "@/screens/CompendiumScreen";
import { DungeonWall } from "@/components/DungeonWall";
import { DungeonVines } from "@/components/DungeonVines";
import { GatehouseBack, GatehouseFront } from "@/components/gatehouse/GatehouseScene";
import { SettingsPanel } from "@/components/SettingsPanel";
import { QuestBoardSheet } from "@/components/QuestBoardSheet";
import { DungeonAtlas } from "@/components/atlas/DungeonAtlas";
import { GoldPill, ShardPill } from "@/components/CurrencyPills";
import type { BattleMode } from "@/hooks/useBattleEngine";
import type { TierId } from "@/data/tiers";
import { GameIcon } from "@/components/icons/GameIcon";
import { playSfx } from "@/audio/sfx";
import { usePixelArt } from "@/hooks/usePixelArt";
import { useFit } from "@/components/pixel/page";
import { fitShell } from "@/components/keep/fit";
import { holdClock } from "@/components/keep/clock";
import { KeepScale, TabBar } from "@/components/keep/parts";

interface Props {
  /** Launch a non-dungeon battle (Arena / Endless) from a Home mode card.
   *  Dungeon dives go through onEnterDungeon (the atlas), not this. */
  onBattle: (mode: BattleMode) => void;
  /** Start a fresh dungeon RUN at floor 1, at the picked difficulty tier
   *  (the atlas "Enter Dungeon" button). */
  onEnterDungeon: (dungeonId: string, tier: TierId) => void;
  /** Open Grubbins' shop — a full-screen App view, like Battle (not a sheet). */
  onOpenShop: () => void;
  /** Open the Blacksmith's forge — the items home, a full-screen App view. */
  onOpenBlacksmith: () => void;
  /** After a dungeon is CLEARED, auto-open the atlas world map so its unlock
   *  ceremony (the newly-revealed next dungeon) plays. */
  openAtlasWorld?: boolean;
  /** The auto-open was honored — App clears the flag. */
  onAtlasConsumed?: () => void;
}

// Page order: Collection (0) ← Home (1) → Compendium (2). Home is the landing.
const PAGES = ["Collection", "Home", "Compendium"] as const;

/**
 * Horizontal swipe pager built on native CSS scroll-snap (buttery touch on
 * mobile, near-zero JS). On desktop, native scroll only responds to trackpad /
 * tabs, so we add mouse click-and-drag to swipe: snap is disabled during the
 * drag and restored on release, snapping to the nearest page.
 *
 * Battle is NOT a page here — it's a full-screen overlay owned by App, so the
 * pager never fights the finger mid-fight.
 */
export function AppShell({
  onBattle,
  onEnterDungeon,
  onOpenShop,
  onOpenBlacksmith,
  openAtlasWorld = false,
  onAtlasConsumed,
}: Props) {
  const trackRef = useRef<HTMLDivElement>(null);
  // The pixel look (the Black Keep) sizes its three pages and the tab bar with
  // one pixel, measured here.
  const pixelArt = usePixelArt();
  const shellRef = useRef<HTMLDivElement>(null);
  const keep = useFit(shellRef, fitShell);
  const hallRef = useRef<HTMLDivElement>(null);
  // The Gatehouse's front layer (floor props over the vignette) pans with it.
  const hallFrontRef = useRef<HTMLDivElement>(null);
  // Pending "restore scroll-snap" timeout from the last drag (see endDrag).
  const snapTimer = useRef<number | null>(null);
  // The backdrop, and the timer that lets its animations run again once a
  // slide has come to rest on Home (see holdScene).
  const bgRef = useRef<HTMLDivElement>(null);
  const sceneTimer = useRef<number | null>(null);
  // Which page the pager rests on (lands on Home, the centre). A ref, not
  // state: it flips halfway through every slide, and re-rendering the shell
  // (all three screens) right then costs the slide a frame. showPage updates
  // the two things that show it, the tab bar and the wallet cluster.
  const pageRef = useRef(1);
  const clusterRef = useRef<HTMLDivElement>(null);
  const navRef = useRef<HTMLElement>(null);
  const showPage = (idx: number) => {
    if (pageRef.current === idx) return;
    pageRef.current = idx;
    clusterRef.current?.classList.toggle("off-home", idx !== 1);
    navRef.current?.querySelectorAll(".pager-tab").forEach((tab, i) => {
      tab.classList.toggle("active", i === idx);
      tab.setAttribute("aria-current", String(i === idx));
    });
  };
  const page = pageRef.current;
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [questsOpen, setQuestsOpen] = useState(false);
  // The Dungeon Atlas overlay (always opens on the world map now): tapped open
  // by Home's Dungeons card, or auto-opened after a dungeon clear so its unlock
  // ceremony plays.
  const [atlasOpen, setAtlasOpen] = useState<boolean>(openAtlasWorld);

  // A dungeon-clear arrival while the shell is already mounted.
  useEffect(() => {
    if (openAtlasWorld) setAtlasOpen(true);
  }, [openAtlasWorld]);

  const closeAtlas = () => {
    setAtlasOpen(false);
    onAtlasConsumed?.();
  };
  // Live drag state in a ref so pointer handlers never trigger re-renders.
  const drag = useRef({
    pending: false,
    active: false,
    startX: 0,
    startLeft: 0,
    moved: false,
  });

  // Pan the dungeon "hall" 1:1 with the pager so swiping feels like walking down
  // the corridor — the gate lives at the Home position; swipe away to plain brick.
  const syncHall = (scrollLeft: number) => {
    const t = `translate3d(${-scrollLeft}px,0,0)`;
    if (hallRef.current) hallRef.current.style.transform = t;
    if (hallFrontRef.current) hallFrontRef.current.style.transform = t;
  };

  // The Gatehouse's fire, mist and dust animate INSIDE two page-sized SVGs,
  // so every frame of them repaints the whole scene. That is fine standing
  // still on Home, but it competes with a slide (and is wasted work while
  // another page is showing). So the scene holds still while the pager moves
  // and while Home is off screen, and picks up where it left off after.
  // Class only, no React state: a slide must not re-render anything.
  const SCENE_REST_MS = 140;
  const holdScene = () => {
    bgRef.current?.classList.add("still");
    holdClock(true);
    if (sceneTimer.current !== null) clearTimeout(sceneTimer.current);
    sceneTimer.current = window.setTimeout(() => {
      sceneTimer.current = null;
      holdClock(false);
      const track = trackRef.current;
      if (!track) return;
      const onHome = Math.abs(track.scrollLeft - track.clientWidth) < 2;
      bgRef.current?.classList.toggle("still", !onHome);
    }, SCENE_REST_MS);
  };
  useEffect(
    () => () => {
      if (sceneTimer.current !== null) clearTimeout(sceneTimer.current);
      holdClock(false);
    },
    []
  );

  // Jump to Home on mount without animating (direct scrollLeft, not scrollTo).
  useEffect(() => {
    const track = trackRef.current;
    if (!track) return;
    track.scrollLeft = track.clientWidth;
    syncHall(track.scrollLeft);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Derive the active page from scroll position for the tab bar, and pan the hall.
  const onScroll = () => {
    const track = trackRef.current;
    if (!track) return;
    holdScene();
    syncHall(track.scrollLeft);
    const idx = Math.round(track.scrollLeft / (track.clientWidth || 1));
    showPage(idx);
  };

  const goTo = (idx: number) => {
    const track = trackRef.current;
    if (track)
      track.scrollTo({ left: track.clientWidth * idx, behavior: "smooth" });
  };

  // --- Desktop click-and-drag to swipe. Touch/pen keep native scroll-snap. ---
  const onPointerDown = (e: React.PointerEvent) => {
    if (e.pointerType !== "mouse") return; // touch/pen: let native scroll handle it
    // A new-player guide is up: the page must not be dragged out from under
    // it (GuideLayer sets the class; styles.css stops the touch scroll).
    if (document.body.classList.contains("guide-on")) return;
    const d = drag.current;
    d.moved = false;
    d.active = false;
    d.pending = false;
    const track = trackRef.current;
    if (!track) return;
    // Elements with their own horizontal drag (deck reorder) or a modal own the
    // gesture — don't hijack it for a page swipe.
    if (
      (e.target as HTMLElement).closest(
        ".detail-overlay, .armoury-stand, .armoury-sheet-overlay"
      )
    )
      return;
    // Arm a *potential* drag only — do NOT capture the pointer or disable snap
    // yet. Capturing on press redirects the trailing click to the pager and
    // steals it from buttons/cards. We commit to a drag in onPointerMove, once
    // the pointer actually travels past the threshold.
    d.pending = true;
    d.startX = e.clientX;
    d.startLeft = track.scrollLeft;
  };

  const onPointerMove = (e: React.PointerEvent) => {
    const d = drag.current;
    if (!d.pending && !d.active) return;
    const track = trackRef.current;
    if (!track) return;
    const dx = e.clientX - d.startX;
    if (!d.active) {
      if (Math.abs(dx) < 6) return; // still might be a click — leave it alone
      // Past the threshold: commit to a drag. Now it's safe to capture + free
      // the scroll (a real swipe, not a click).
      d.active = true;
      d.moved = true;
      track.classList.add("dragging");
      // Cancel a pending snap-restore from a previous drag so it can't fire
      // mid-drag and yank the scroll back (the edge "hiccup").
      if (snapTimer.current !== null) {
        clearTimeout(snapTimer.current);
        snapTimer.current = null;
      }
      track.style.scrollSnapType = "none";
      try {
        track.setPointerCapture(e.pointerId);
      } catch {
        /* capture unsupported — drag still works locally */
      }
    }
    // Clamp to the valid range so overscrolling past the first/last page doesn't
    // fight the browser's own clamp.
    const max = track.scrollWidth - track.clientWidth;
    track.scrollLeft = Math.max(0, Math.min(max, d.startLeft - dx));
  };

  const endDrag = (e: React.PointerEvent) => {
    const d = drag.current;
    d.pending = false;
    if (!d.active) return; // never became a drag — a plain click; leave it alone
    d.active = false;
    const track = trackRef.current;
    if (!track) return;
    try {
      track.releasePointerCapture(e.pointerId);
    } catch {
      /* ignore */
    }
    track.classList.remove("dragging");
    // Snap to a page: a quarter-page drag flips to the neighbour, else it settles
    // back to where it started.
    const w = track.clientWidth || 1;
    const startPage = Math.round(d.startLeft / w);
    const dragged = track.scrollLeft - d.startLeft;
    let target = startPage;
    if (dragged > w * 0.25) target = startPage + 1;
    else if (dragged < -w * 0.25) target = startPage - 1;
    target = Math.max(0, Math.min(PAGES.length - 1, target));
    track.scrollTo({ left: w * target, behavior: "smooth" });
    // Restore mandatory snap once the settle animation finishes — tracked so the
    // next drag can cancel it before it fires mid-gesture.
    snapTimer.current = window.setTimeout(() => {
      if (trackRef.current) trackRef.current.style.scrollSnapType = "";
      snapTimer.current = null;
    }, 400);
  };

  // Suppress the click that trails a real drag, so a swipe never activates a card.
  const onClickCapture = (e: React.MouseEvent) => {
    if (drag.current.moved) {
      e.preventDefault();
      e.stopPropagation();
      drag.current.moved = false;
    }
  };

  const openSettings = () => {
    playSfx("uiOpen");
    setSettingsOpen(true);
  };
  const onTab = (i: number) => {
    playSfx("uiTap");
    goTo(i);
  };

  return (
    <KeepScale.Provider value={keep.k}>
    <div className="app-shell" ref={shellRef} style={{ "--u": `${keep.k}px` } as CSSProperties}>
      {/* Wallet + settings gear. Shown on the HOME page only (per the design) —
          faded out (not unmounted) elsewhere so a mid-swipe doesn't pop
          elements in and out. (Items live behind the Forge FAB on Home.)
          The pixel pages draw their own. */}
      {!pixelArt && <div ref={clusterRef} className={`top-right-cluster${page === 1 ? "" : " off-home"}`}>
        <ShardPill />
        <GoldPill />
        <button
          type="button"
          className="settings-btn"
          aria-label="Settings"
          onClick={openSettings}
        >
          <GameIcon name="settings" />
        </button>
      </div>}
      {settingsOpen && <SettingsPanel onClose={() => setSettingsOpen(false)} />}
      {questsOpen && (
        <QuestBoardSheet onClose={() => { playSfx("uiClose"); setQuestsOpen(false); }} />
      )}
      {atlasOpen && (
        <DungeonAtlas
          onEnterDungeon={(dungeonId, tier) => {
            closeAtlas();
            onEnterDungeon(dungeonId, tier);
          }}
          onClose={closeAtlas}
        />
      )}
      <div className={`shell-bg${pixelArt ? " plain" : ""}`} ref={bgRef} aria-hidden="true">
        {/* One continuous hall (3 pages wide) panned 1:1 with the pager. Brick
            spans it all; the Gatehouse (floor, gate, props) lives in the middle
            (Home) third. HomeScreen lays its tap targets over this art.
            The pixel pages paint their own rooms; only the equip screen still
            shows the brick. */}
        <div className="hall" ref={hallRef}>
          <DungeonWall />
          {!pixelArt && <><div className="hall-third" style={{ left: "0%" }}>
            <DungeonVines />
          </div>
          <div className="hall-third" style={{ left: "33.3333%" }}>
            <DungeonVines />
            <GatehouseBack />
          </div>
          <div className="hall-third" style={{ left: "66.6667%" }}>
            <DungeonVines />
          </div></>}
        </div>
        {/* The Gatehouse's floor props, above the shell vignette (as mocked). */}
        {!pixelArt && <div className="hall hall-front" ref={hallFrontRef}>
          <div className="hall-third" style={{ left: "33.3333%" }}>
            <GatehouseFront />
          </div>
        </div>}
      </div>
      <div
        className="pager"
        ref={trackRef}
        onScroll={onScroll}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        onClickCapture={onClickCapture}
      >
        <section className="pager-page" aria-label="Collection">
          <HubScreen />
        </section>
        <section className="pager-page" aria-label="Home">
          <HomeScreen
            onBattle={onBattle}
            onOpenBlacksmith={onOpenBlacksmith}
            onOpenShop={onOpenShop}
            onOpenQuests={() => { playSfx("uiOpen"); setQuestsOpen(true); }}
            onOpenAtlas={() => setAtlasOpen(true)}
            onOpenSettings={openSettings}
          />
        </section>
        <section className="pager-page" aria-label="Compendium">
          <CompendiumScreen />
        </section>
      </div>
      {pixelArt ? <TabBar ref={navRef} tabs={PAGES} cols={keep.cols} view={keep.view} active={page} onGo={onTab} /> : <nav className="pager-nav" aria-label="Pages" ref={navRef}>
        {PAGES.map((label, i) => (
          <button
            key={label}
            type="button"
            className={`pager-tab${page === i ? " active" : ""}`}
            aria-current={page === i}
            onClick={() => onTab(i)}
          >
            {label}
          </button>
        ))}
      </nav>}
    </div>
    </KeepScale.Provider>
  );
}
