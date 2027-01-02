import { useEffect, useRef, useState, type CSSProperties } from "react";
import { HubScreen } from "@/screens/HubScreen";
import { YARD } from "@/data/yard";
import { HomeScreen } from "@/screens/HomeScreen";
import { CompendiumScreen } from "@/screens/CompendiumScreen";
import { KeepAtlas } from "@/components/keep/KeepAtlas";
import { KeepFresh } from "@/components/keep/KeepFresh";
import { KeepQuests } from "@/components/keep/KeepQuests";
import { KeepSettings } from "@/components/keep/KeepSettings";
import type { BattleMode } from "@/hooks/useBattleEngine";
import type { TierId } from "@/data/tiers";
import { playSfx } from "@/audio/sfx";
import { useGameState } from "@/state/GameStateContext";
import { taleOwed } from "@/meta/seals";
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
  onEnterDungeon: (dungeonId: string, tier: TierId, key: number) => void;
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
  const { save } = useGameState();
  const trackRef = useRef<HTMLDivElement>(null);
  // The Black Keep sizes its three pages and the tab bar with one pixel,
  // measured here.
  const shellRef = useRef<HTMLDivElement>(null);
  const keep = useFit(shellRef, fitShell);
  // Pending "restore scroll-snap" timeout from the last drag (see endDrag).
  const snapTimer = useRef<number | null>(null);
  // Lets the pages' animations run again once a slide has come to rest (see
  // holdScene).
  const sceneTimer = useRef<number | null>(null);
  // Which page the pager rests on (lands on Home, the centre). A ref, not
  // state: it flips halfway through every slide, and re-rendering the shell
  // (all three screens) right then costs the slide a frame. showPage updates
  // the one thing that shows it, the tab bar.
  const pageRef = useRef(1);
  const navRef = useRef<HTMLElement>(null);
  const showPage = (idx: number) => {
    if (pageRef.current === idx) return;
    pageRef.current = idx;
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
  // Not with the first seal in hand: then it is the Archivist who has to be seen first (on Home he
  // calls for it), and what the map has to show it shows when the gate is next tapped.
  const mapFirst = openAtlasWorld && !taleOwed(save);
  const [atlasOpen, setAtlasOpen] = useState<boolean>(mapFirst);

  // A dungeon-clear arrival while the shell is already mounted.
  useEffect(() => {
    if (!openAtlasWorld) return;
    if (mapFirst) setAtlasOpen(true);
    else onAtlasConsumed?.();
    // Only ever on the arrival: `mapFirst` turns true by itself once the story has been told.
    // eslint-disable-next-line react-hooks/exhaustive-deps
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

  // The pages' fires, mist and idling units stop while the pager moves, so
  // they don't compete with the slide, and pick up where they left off after.
  // No React state: a slide must not re-render anything.
  const SCENE_REST_MS = 140;
  const holdScene = () => {
    holdClock(true);
    if (sceneTimer.current !== null) clearTimeout(sceneTimer.current);
    sceneTimer.current = window.setTimeout(() => {
      sceneTimer.current = null;
      holdClock(false);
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
  }, []);

  // Derive the active page from scroll position for the tab bar.
  const onScroll = () => {
    const track = trackRef.current;
    if (!track) return;
    holdScene();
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
    // ⚠ React sends what happens in a page's portals (an open book, a unit's Info, the
    // Bag) through here too, though they lie over the pages and not in them.
    if (!track.contains(e.target as Node)) return;
    // What has a drag of its own (the pedestals, the cards) keeps its gesture.
    if ((e.target as HTMLElement).closest(".armoury-stand, [data-carry]")) return;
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
      {settingsOpen && <KeepSettings onClose={() => setSettingsOpen(false)} />}
      {questsOpen && (
        <KeepQuests onClose={() => { playSfx("uiClose"); setQuestsOpen(false); }} />
      )}
      {atlasOpen && (
        <KeepAtlas
          onEnterDungeon={(dungeonId, tier, key) => {
            closeAtlas();
            onEnterDungeon(dungeonId, tier, key);
          }}
          onClose={closeAtlas}
        />
      )}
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
            onFightStranger={() => onEnterDungeon(YARD.id, save.seals.round, 0)}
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
      <TabBar ref={navRef} tabs={PAGES} cols={keep.cols} view={keep.view} active={page} onGo={onTab} />
      <KeepFresh />
    </div>
    </KeepScale.Provider>
  );
}
