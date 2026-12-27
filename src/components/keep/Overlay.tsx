// ============================================================================
// What the Collection's panels open in: a page of its own art pixels over the
// whole window, and a list that scrolls inside a panel, fading where it goes on.
// ============================================================================

import { useContext, useEffect, useLayoutEffect, useRef, type CSSProperties, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";
import { prefersReducedMotion } from "@/utils/motion";
import { dither, rect } from "@/components/pixel/kit";
import { Box, boxStyle, type Place } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { drawFade, FADE } from "./panelArt";
import { KeepScale } from "./parts";

interface OverlayProps {
  /** Measured for the layout (usePage). */
  pageRef: RefObject<HTMLDivElement>;
  className: string;
  onClose: () => void;
  children: ReactNode;
}
/** Portalled to <body>: inside the pager it would sit in the pager's stacking
 *  context, UNDER the tab bar. A tap beside the panel and Escape close it. */
export function Overlay({ pageRef, className, onClose, children }: OverlayProps) {
  const k = useContext(KeepScale);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  // Freeze the pager behind it.
  useEffect(() => {
    document.body.classList.add("modal-open");
    return () => document.body.classList.remove("modal-open");
  }, []);
  return createPortal(
    <div className={`screen px-screen keep-page keep-over ${className}`} style={{ "--u": `${k}px` } as CSSProperties} onClick={onClose}>
      <div className="keep-over-page" ref={pageRef}>{children}</div>
    </div>,
    document.body
  );
}

interface ScrollProps extends Place {
  /** Rows of what is inside. */
  tall: number;
  /** Goes back to the top when this changes. */
  from?: unknown;
  /** Rows to bring into view when they change. */
  show?: [top: number, bottom: number] | null;
  className?: string;
  /** Columns from the right edge to the bar. */
  bar?: number;
  /** What scrolls, for whoever has to hold it still. */
  inner?: RefObject<HTMLDivElement>;
  children: ReactNode;
}
export function Scroll({ x, y, w, h, tall, from, show, className = "", bar = 1, inner: held, children }: ScrollProps) {
  const outer = useRef<HTMLDivElement>(null);
  const own = useRef<HTMLDivElement>(null);
  const inner = held ?? own;
  const thumb = useRef<HTMLDivElement>(null);
  const more = tall > h;
  const size = Math.max(8, Math.round(((h - 6) * h) / Math.max(tall, 1)));

  // The bar and the fades follow the finger without drawing anything again.
  const follow = () => {
    const [el, box] = [inner.current, outer.current];
    if (!el || !box) return;
    const room = el.scrollHeight - el.clientHeight;
    const at = room > 0 ? Math.min(1, el.scrollTop / room) : 0;
    box.toggleAttribute("data-above", more && el.scrollTop > 1);
    box.toggleAttribute("data-below", more && el.scrollTop < room - 1);
    if (thumb.current) thumb.current.style.transform = `translateY(calc(${(at * (h - 6 - size)).toFixed(2)} * var(--u)))`;
  };
  // In braces: newer Chromes hand back a promise here, which React would take
  // for a clean-up.
  useLayoutEffect(() => {
    inner.current?.scrollTo({ top: 0 });
  }, [from]);
  const [top, bottom] = show ?? [-1, -1];
  useEffect(() => {
    const el = inner.current;
    if (!el || bottom < 0) return;
    const u = el.clientHeight / h;
    const now = el.scrollTop / u;
    const want = Math.min(Math.max(now, bottom - h), top);
    if (Math.abs(want - now) > 0.5) el.scrollTo({ top: want * u, behavior: prefersReducedMotion() ? "auto" : "smooth" });
  }, [top, bottom, h]);
  useLayoutEffect(follow);

  return (
    <div ref={outer} className={`px-box keep-scroll-box ${className}`} style={boxStyle({ x, y, w, h })}>
      <div ref={inner} className="keep-scroll" onScroll={follow}>
        <div className="keep-scroll-in" style={{ height: `calc(${Math.max(tall, 1)} * var(--u))` }}>{children}</div>
      </div>
      {more && (
        <>
          <Box className="keep-fade-above px-label" x={0} y={0} w={w} h={3}><PixelCanvas w={w} h={3} deps={[]} draw={(g) => dither(g, 0, 0, w, 3, "K", 2)} /></Box>
          <Box className="keep-fade-below px-label" x={0} y={h - FADE} w={w} h={FADE}><PixelCanvas w={w} h={FADE} deps={[]} draw={(g) => drawFade(g, w)} /></Box>
          <Box className="px-label" x={w - bar - 2} y={3} w={3} h={h - 6}>
            <PixelCanvas w={3} h={h - 6} deps={[]} draw={(g) => rect(g, 0, 0, 3, h - 6, "K")} />
            <div ref={thumb} className="keep-thumb" style={{ height: `calc(${size} * var(--u))` }} />
          </Box>
        </>
      )}
    </div>
  );
}
