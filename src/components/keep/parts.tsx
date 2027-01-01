// ============================================================================
// What more than one of the Black Keep's tabs is built from: the shared pixel
// size, the purses, the notice lane and the tab bar itself.
// ============================================================================

import { createContext, forwardRef, useCallback, useContext, useEffect, type ReactNode, type RefObject } from "react";
import { prefersReducedMotion } from "@/utils/motion";
import { dither, purseWidth, rect, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Purse, useFit } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { fitPage, TABS, W, type PageFit } from "./fit";
import { deskCalls } from "@/meta/seals";
import { useGameState } from "@/state/GameStateContext";
import { ART, nails, stud, wornPlate, wrapText } from "./ui";

/** Screen pixels to one art pixel, measured once for the tab bar and all three
 *  pages (AppShell provides it). */
export const KeepScale = createContext(1);

export function usePage(ref: RefObject<HTMLElement>): PageFit {
  const k = useContext(KeepScale);
  return useFit(ref, useCallback((w: number, h: number) => fitPage(k, w, h), [k]));
}

/** A smaller panel over an open one, in the middle of the page: it scrolls if the
 *  window is too short, and a tap beside it closes it. */
export function Paper({ w, h, page, label, onClose, children }: { w: number; h: number; page: { view: number; rows: number }; label: string; onClose: () => void; children: ReactNode }) {
  return (
    <div className="keep-sheet" onClick={(e) => { e.stopPropagation(); onClose(); }}>
      <div className="keep-sheet-in" style={{ height: `calc(${Math.max(page.rows, h + 8)} * var(--u))` }}>
        <div className="px-box" role="dialog" aria-label={label} style={boxStyle({ x: (page.view - w) >> 1, y: Math.max(4, (page.rows - h) >> 1), w, h })} onClick={(e) => e.stopPropagation()}>
          {children}
        </div>
      </div>
    </div>
  );
}

/** Scrolls `ref` just far enough to show these rows (null: leave it be). The
 *  first `head` rows of the page are covered by what is pinned there. */
export function useReveal(ref: RefObject<HTMLElement>, rows: [top: number, bottom: number] | null, head: number): void {
  const k = useContext(KeepScale);
  const [top, bottom] = rows ?? [-1, -1];
  useEffect(() => {
    const el = ref.current;
    if (!el || bottom < 0) return;
    const now = el.scrollTop / k;
    const want = Math.min(Math.max(now, bottom - el.clientHeight / k), top - head);
    if (Math.abs(want - now) > 0.5) el.scrollTo({ top: want * k, behavior: prefersReducedMotion() ? "auto" : "smooth" });
  }, [ref, k, top, bottom, head]);
}

/** Gold and Soul Shards against `right`, or one under the other when a full
 *  purse would run into what ends at `left`. */
export function Purses({ left, right, gold, shards }: { left: number; right: number; gold: number; shards: number }) {
  const [g, s] = [amount(gold), amount(shards)];
  const shardsAt = right - purseWidth(s, "gem");
  const goldAt = shardsAt - 9 - purseWidth(g, "gold");
  const beside = goldAt > left + 3;
  // A fortune in full if there is room for it, else in thousands.
  const purse = beside || right - purseWidth(g, "gold") > left + 3 ? g : `${amount(Math.floor(gold / 1000))}K`;
  return (
    <>
      <Purse x={beside ? goldAt : right - purseWidth(purse, "gold")} amount={purse} kind="gold" label={`${g} gold`} />
      <Purse x={shardsAt} y={beside ? 4 : 17} amount={s} kind="gem" label={`${s} Soul Shards`} />
    </>
  );
}

interface NoticeProps {
  cols: number;
  view: number;
  children: string;
  warn?: boolean;
}
/** A band across the page with a line or two on it, its foot on the row it is
 *  given (or its head, `hung` from there). */
export function Notice({ cols, view, children: words, warn, hung }: NoticeProps & { hung?: boolean }) {
  const most = Math.min(view, 300) - 6;
  const face = textWidth(words) <= most ? "body" : "narrow";
  const lines = words ? wrapText(words, most, face) : [];
  const h = 5 + lines.length * 9;
  const w = Math.min(cols, Math.max(W, ...lines.map((l) => textWidth(l, face) + 16)));
  const ink: Ink = warn ? "E" : "C";
  return (
    <>
      <span className="px-sr" role="status">{words}</span>
      {lines.length > 0 && (
        <Box x={(cols - w) >> 1} y={hung ? 0 : -h} w={w} h={h}>
          <PixelCanvas
            w={w} h={h} deps={[words, ink]}
            draw={(g) => {
              rect(g, 0, 0, w, h, "k");
              rect(g, w > W ? 1 : 0, 1, w > W ? w - 2 : w, h - 1, "1");
              rect(g, 0, 1, w, 1, "3");
              lines.forEach((l, i) => text(g, l, w >> 1, 5 + i * 9, ink, { face, align: "center", shadow: "K" }));
            }}
          />
        </Box>
      )}
    </>
  );
}
/** Notices live in a lane of their own at the foot of the page, right above the
 *  tab bar, where no control sits. */
export const Lane = (p: NoticeProps) => <div className="keep-lane"><Notice {...p} /></div>;

// --- the tab bar ------------------------------------------------------------

const TAB_ART = { Collection: ART.helm, Home: ART.keep, Compendium: ART.book } as const;
export type Tab = keyof typeof TAB_ART;

function tab(g: Ctx, name: Tab, w: number, on: boolean): void {
  const cx = w >> 1;
  if (on) {
    rect(g, 3, 2, w - 5, 27, "k");
    rect(g, 4, 3, w - 7, 25, "a");
    dither(g, 4, 3, w - 7, 8, "e", 4);
    dither(g, 4, 3, w - 7, 4, "e", 2);
    rect(g, 4, 3, w - 7, 1, "E");
    rect(g, 8, 2, w - 15, 1, "F");
    rect(g, 4, 27, w - 7, 1, "c");
  }
  const art = TAB_ART[name];
  art.forEach((row, j) => [...row].forEach((ch, i) => ch !== "." && rect(g, cx - (row.length >> 1) + i, 6 + j, 1, 1, ch as Ink)));
  text(g, name.toUpperCase(), cx, 19, on ? "F" : "C", { align: "center", shadow: "K" });
}

/** Somebody there can go up a quality; or the Archivist has something, in the black book or in his hands. (Its own, so that nothing else of the bar is drawn
 *  again whenever the save changes.) */
function Rising({ x, tab: name }: { x: number; tab: Tab }) {
  const { rising, save } = useGameState();
  if (name === "Collection" ? !rising.length : name !== "Compendium" || !deskCalls(save)) return null;
  return <Box className="keep-pip" x={x} y={2} w={11} h={11}><PixelCanvas w={11} h={11} deps={[]} draw={(g) => stud(g, 0, 0, "!")} /></Box>;
}

interface TabBarProps {
  tabs: readonly Tab[];
  cols: number;
  view: number;
  /** The tab that is lit as it mounts; AppShell moves `.active` itself, so a
   *  slide draws nothing again. */
  active: number;
  onGo: (i: number) => void;
}
export const TabBar = forwardRef<HTMLElement, TabBarProps>(function TabBar({ tabs, cols, view, active, onGo }, ref) {
  const w = Math.floor(view / tabs.length);
  return (
    <nav className="pager-nav px-screen keep-nav" aria-label="Pages" ref={ref}>
      {tabs.map((name, i) => (
        <button
          key={name} type="button" className={`px-tap pager-tab${active === i ? " active" : ""}`} aria-label={name} aria-current={active === i}
          style={boxStyle({ x: i * w, y: 0, w, h: TABS })} onClick={() => onGo(i)}
        >
          <span className="keep-tab-off"><PixelCanvas w={w} h={TABS} deps={[name]} draw={(g) => tab(g, name, w, false)} /></span>
          <span className="keep-tab-on"><PixelCanvas w={w} h={TABS} deps={[name]} draw={(g) => tab(g, name, w, true)} /></span>
          <Rising tab={name} x={(w >> 1) + 7} />
        </button>
      ))}
      {/* Last, though it lies under them: the guides count the tabs from the first child. */}
      <Box className="keep-nav-plate" x={0} y={0} w={cols} h={TABS}>
        <PixelCanvas
          w={cols} h={TABS} deps={[w]}
          draw={(g) => {
            wornPlate(g, 0, 0, cols, TABS);
            nails(g, 4, 3, cols - 6, 10);
            for (let i = 1; i < tabs.length; i++) {
              rect(g, i * w, 5, 1, 21, "a");
              rect(g, i * w + 1, 5, 1, 21, "c");
            }
          }}
        />
      </Box>
    </nav>
  );
});
