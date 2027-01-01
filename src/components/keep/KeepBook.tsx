// ============================================================================
// A Compendium book in the pixel look. It comes up off its shelf shut, its
// cover swings open, and a leaf turns over to the first pages; swipes and the
// arrows turn more of them, and closing it runs back the way it came. The book
// itself is one canvas (bookShow.ts). What can be tapped or pointed at lies
// over it as real buttons, under the names the guides know.
// ============================================================================

import { Fragment, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type MouseEvent, type PointerEvent, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { playSfx } from "@/audio/sfx";
import type { BookDef } from "@/components/compendium/books";
import { usePieces } from "@/components/forge/art";
import { button, dot, plate, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap, type Place } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import type { PlayerSave } from "@/state/persistence";
import { prefersReducedMotion } from "@/utils/motion";
import { usePicture } from "./art";
import type { Spot } from "./bookInk";
import { layBook, spotsOf } from "./bookPages";
import { airborne, bindBook, bookFit, drawClosing, drawOpening, drawReading, MARGIN, pageAt, printBook, shaken, type Flight, type Halfway } from "./bookShow";
import { CLOSING, during, OPENING, swing, TURN_MS } from "./bookStage";
import { KeepItem } from "./KeepItem";
import { coverOnShelf } from "./KeepLibrary";
import { KeepScale, usePage } from "./parts";
import { knob } from "./ui";

export interface BookProps {
  book: BookDef;
  save: PlayerSave;
  /** True while a unit's panel is open on top: Escape is for that one. */
  keysSuspended?: boolean;
  onOpenUnit: (defId: string) => void;
  onClose: () => void;
  /** What moves on a page of its own accord, over the printed one (Spot.own). */
  own?: (spot: Spot) => ReactNode;
}

/** Coming up off the shelf, its cover opening, open to be read, going back. */
type Stage = "rise" | "opening" | "open" | "closing";
type Act = { is: "opening" | "reading"; t0: number } | { is: "closing"; t0: number; from: Halfway };
/** One turn may start this soon after another, the same way. */
const TURN_GAP = 130;
/** How far a finger must travel, mostly sideways, to turn a page. */
const SWIPE_PX = 44;

export function KeepBook({ book, save, keysSuspended = false, onOpenUnit, onClose, own }: BookProps) {
  const pageRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const k = useContext(KeepScale);
  const size = usePage(pageRef);
  const { cols, tall } = size;
  const pieces = usePieces();
  const scenes = usePicture("scenes");
  const nine = usePicture("nine");
  const epoch = useSpriteEpoch();

  const fit = useMemo(() => bookFit(size), [size]);
  const leaves = useMemo(() => layBook(book, save, fit.room, MARGIN.spine), [book, save, fit]);
  // Bound once a size: `book` itself is rebuilt whenever the save changes.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const still = useMemo(() => bindBook(book, fit, nine), [book.id, book.locks?.join(), fit, nine]);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const art = useMemo(() => printBook(book, still, fit, leaves, { pieces, scenes, nine }), [still, leaves, pieces, scenes, nine, epoch]);
  const artRef = useRef(art);
  artRef.current = art;
  const motes = useMemo(() => shaken(fit), [fit]);
  const spreads = leaves.length >> 1;
  const wanted = book.leadsTo ? leaves.findIndex((l) => l.heading === book.leadsTo) >> 1 : 0;

  const [stage, setStage] = useState<Stage>("rise");
  const [idx, setIdx] = useState(0);
  const [turning, setTurning] = useState(false);
  const [itemSel, setItemSel] = useState<string | null>(null);

  // --- what is on the canvas ---

  const act = useRef<Act>({ is: "opening", t0: 0 });
  const flights = useRef<Flight[]>([]);
  const at = useRef(0);
  const shelf = useRef<Place | null>(null);
  const raf = useRef(0);
  const ahead = useRef(art.ahead);
  const timers = useRef<number[]>([]);
  const after = (ms: number, f: () => void) => timers.current.push(window.setTimeout(f, ms));

  /** Paints this moment; true while something is still moving. */
  const paint = (): boolean => {
    const g = canvasRef.current?.getContext("2d", { willReadFrequently: true });
    if (!g) return false;
    const now = performance.now();
    const a = act.current;
    g.clearRect(0, 0, cols, tall);
    if (a.is === "opening") {
      drawOpening(g, art, fit, shelf.current, motes, now - a.t0);
      // One piece a frame, or as many as were painted before.
      for (const job of ahead.current) {
        if (now - a.t0 < job.at) break;
        job.paint();
        ahead.current = ahead.current.slice(1);
        if (performance.now() - now > 3) break;
      }
    }
    else if (a.is === "closing") drawClosing(g, art, fit, shelf.current, a.from, now - a.t0);
    else drawReading(g, art, fit, at.current, flights.current, now, shelf.current);
    return a.is !== "reading" || flights.current.some(airborne(now));
  };
  const live = useRef(paint);
  live.current = paint;
  const wake = useCallback(() => {
    cancelAnimationFrame(raf.current);
    const frame = () => {
      raf.current = live.current() ? requestAnimationFrame(frame) : 0;
    };
    frame();
  }, []);
  // Drawn again when its size, its pages or a picture in them change.
  useLayoutEffect(() => {
    shelf.current = coverOnShelf(book.id, k);
    ahead.current = art.ahead;
    if (act.current.t0) live.current();
  }, [art, cols, tall, k, book.id]);

  // --- turning ---

  const turn = (dir: 1 | -1) => {
    const now = performance.now();
    const to = at.current + dir;
    if (act.current.is !== "reading" || to < 0 || to >= spreads) return;
    const air = flights.current.filter(airborne(now));
    const last = air[air.length - 1];
    if (last && (last.dir !== dir || now - last.t0 < TURN_GAP)) return;
    playSfx("pageFlip");
    at.current = to;
    setIdx(to);
    if (prefersReducedMotion()) flights.current = [];
    else {
      flights.current = [...air, { n: dir === 1 ? to - 1 : to, dir, t0: now }];
      setTurning(true);
      after(TURN_MS + 10, () => {
        if (flights.current.some(airborne(performance.now()))) return;
        setTurning(false);
        artRef.current.warm(at.current);
      });
    }
    wake();
  };
  const turnRef = useRef(turn);
  turnRef.current = turn;

  /** On from the first pages to where something new stands, a leaf after another. */
  const leaf = useRef(() => {});
  leaf.current = () => {
    const to = book.openAt ? leaves.findIndex((l) => l.heading === book.openAt) >> 1 : 0;
    if (at.current >= to) return setStage("open");
    turn(1);
    after(TURN_GAP + 10, () => leaf.current());
  };

  // --- opening and closing ---

  const news = useRef(1);
  news.current = Math.max(1, book.openAt ? leaves.findIndex((l) => l.heading === book.openAt) >> 1 : 1);
  /** Straight to the first pages, or to what is new. */
  const settle = useCallback(() => {
    timers.current.forEach(clearTimeout);
    act.current = { is: "reading", t0: 1 };
    flights.current = [];
    const to = news.current;
    at.current = to;
    setIdx(to);
    setStage("open");
    wake();
  }, [wake]);

  useEffect(() => {
    shelf.current = coverOnShelf(book.id, k);
    if (prefersReducedMotion()) {
      playSfx("bookOpen");
      settle();
    } else {
      act.current = { is: "opening", t0: performance.now() };
      wake();
      after(OPENING.cover[0], () => {
        playSfx("bookOpen");
        setStage("opening");
      });
      after(OPENING.first[0], () => {
        act.current = { is: "reading", t0: 1 };
        turnRef.current(1);
      });
      after(OPENING.first[1], () => leaf.current());
    }
    return () => {
      timers.current.forEach(clearTimeout);
      cancelAnimationFrame(raf.current);
    };
    // It opens once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const close = () => {
    const a = act.current;
    if (a.is === "closing") return;
    timers.current.forEach(clearTimeout);
    const now = performance.now();
    const ms = now - a.t0;
    const from: Halfway = a.is === "reading" ? { cover: 1, lift: 1, idx: at.current } : { cover: swing(during(ms, OPENING.cover)), lift: during(ms, OPENING.lift), idx: -1 };
    const still = prefersReducedMotion();
    // Not open yet: it only has to go back.
    const head = from.cover > 0 ? 0 : CLOSING.drop[0];
    act.current = { is: "closing", t0: now - head, from };
    setStage("closing");
    if (still || !from.cover) playSfx("bookClose");
    else after(CLOSING.cover[1] - 60, () => playSfx("bookClose"));
    after(still ? 0 : CLOSING.drop[1] - head, onClose);
    if (!still) wake();
  };

  // --- keys ---

  const keys = useRef({ close, itemSel, keysSuspended });
  keys.current = { close, itemSel, keysSuspended };
  const dropItem = () => {
    playSfx("uiClose");
    setItemSel(null);
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || keys.current.keysSuspended) return;
      if (keys.current.itemSel) dropItem();
      else keys.current.close();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.classList.remove("modal-open");
    };
  }, []);
  // A unit's panel takes this off as it goes; the page behind stays frozen
  // while the book is open.
  useEffect(() => {
    if (!keysSuspended) document.body.classList.add("modal-open");
  }, [keysSuspended]);

  // Laid out anew for another window: find the same heading again.
  const place = useRef({ leaves, heading: "" });
  if (place.current.leaves === leaves) place.current.heading = leaves[idx * 2]?.heading ?? "";
  useLayoutEffect(() => {
    if (place.current.leaves === leaves) return;
    const { heading } = place.current;
    place.current.leaves = leaves;
    // The save changed, not the window: the reader stays where they are.
    if (!at.current || leaves[at.current * 2]?.heading === heading) return;
    const i = leaves.findIndex((l) => l.heading === heading && heading !== "");
    at.current = Math.min(spreads - 1, Math.max(1, i >> 1));
    flights.current = [];
    setIdx(at.current);
    live.current();
  }, [leaves, spreads]);

  // --- fingers ---

  const down = useRef<{ x: number; y: number } | null>(null);
  const swiped = useRef(false);
  /** Only a press that began beside the book closes it. */
  const beside = useRef(false);
  const onUp = (e: PointerEvent) => {
    const d = down.current;
    down.current = null;
    if (!d) return;
    const [dx, dy] = [e.clientX - d.x, e.clientY - d.y];
    if (Math.abs(dx) < SWIPE_PX || Math.abs(dx) <= Math.abs(dy) * 1.4) return;
    swiped.current = true;
    turn(dx < 0 ? 1 : -1);
  };
  const eatClick = (e: MouseEvent) => {
    if (!swiped.current) return;
    swiped.current = false;
    e.preventDefault();
    e.stopPropagation();
  };

  const tapped = (s: Spot) => {
    if (s.unit) {
      playSfx("compendiumReveal");
      onOpenUnit(s.unit);
    } else if (s.item) {
      playSfx("uiSelect");
      setItemSel(s.item);
    }
  };

  const { board, room, cx, top, nav } = fit;
  const tome = { x: cx - board.w, y: top, w: board.w * 2, h: board.h };
  const count = `${idx + 1} / ${spreads}`;
  const wide = Math.max(textWidth(`${spreads} / ${spreads}`), 30) + 12;
  const row = { x: board.w - (wide >> 1) - 40, y: nav - top, w: wide + 80, h: 20 };

  return (
    <>
      {createPortal(
        <div
          className={`screen px-screen keep-page keep-over keep-book ${stage}${turning ? " turning" : ""}`} style={{ "--u": `${k}px` } as CSSProperties}
          onPointerDown={(e) => { beside.current = stage !== "rise" && !(e.target as Element).closest(".book-tome"); }}
          onClick={() => {
            if (beside.current) close();
            beside.current = false;
          }}
        >
          <div className="keep-over-page" ref={pageRef}>
            <div className="px-box px-label" style={boxStyle({ x: 0, y: 0, w: cols, h: tall })}><canvas ref={canvasRef} width={cols} height={tall} className="px-canvas" aria-hidden /></div>
            {stage !== "rise" && (
              <div className="px-box book-tome" role="dialog" aria-label={book.title} style={boxStyle(tome)} onClick={(e) => e.stopPropagation()}>
                <div
                  className="px-box book-spread" style={boxStyle({ x: 0, y: 0, w: tome.w, h: tome.h })}
                  onPointerDown={(e) => {
                    down.current = { x: e.clientX, y: e.clientY };
                    swiped.current = false;
                  }}
                  onPointerUp={onUp} onPointerCancel={() => (down.current = null)} onClickCapture={eatClick}
                  onClick={() => act.current.is === "opening" && settle()}
                >
                  {(["left", "right"] as const).map((side, i) => {
                    const leaf = leaves[idx * 2 + i];
                    const p = pageAt(fit, side);
                    return (
                      <Box key={side} className={`book-page ${side}`} x={p.x - tome.x} y={p.y - top} w={room.w} h={room.h}>
                        {leaf?.words && <p className="px-sr">{leaf.words}</p>}
                        {leaf && spotsOf(leaf).map((s, n) => (s.own && own ? stage === "open" && !turning && <Fragment key={s.own}>{own(s)}</Fragment> : <SpotBox key={`${idx} ${n}`} spot={s} onTap={tapped} />))}
                      </Box>
                    );
                  })}
                </div>
                <Tap className="detail-close book-close" x={tome.w - 17} y={-20} w={16} h={17} label="Close the book" onTap={close}>
                  <PixelCanvas w={16} h={17} deps={[]} draw={(g) => knob(g, 0, 0, 16, "iron", CROSS)} />
                </Tap>
                <Box className="book-nav" {...row}>
                  <Arrow x={0} label="Previous pages" off={idx === 0 || stage !== "open"} onTap={() => turn(-1)} />
                  <Box className="book-nav-count" x={40} y={2} w={wide} h={16}>
                    <PixelCanvas
                      w={wide} h={16} deps={[count]}
                      draw={(g) => {
                        plate(g, 0, 0, wide, 15, "a", "c", "K");
                        text(g, count, wide >> 1, 4, "D", { align: "center", shadow: "K" });
                      }}
                    />
                    <span className="px-sr" aria-live="polite">{`Pages ${count}`}</span>
                  </Box>
                  <Arrow x={row.w - 34} label="Next pages" flip off={idx === spreads - 1 || stage !== "open"} lit={idx < wanted} onTap={() => turn(1)} />
                </Box>
              </div>
            )}
          </div>
        </div>,
        document.body
      )}
      {itemSel && <KeepItem lineId={itemSel} save={save} onClose={dropItem} />}
    </>
  );
}

const CROSS = ["66...66", "666.666", ".66666.", "..666..", ".66666.", "666.666", "66...66"];
const ARROW = ["....DD", "...DDk", "..DDk.", ".DDk..", "..DD..", "...DD.", "....DD"];
function drawArrow(g: Ctx, flip: boolean, off: boolean, lit: boolean): void {
  button(g, 0, 0, 34, 19, "", off ? "off" : lit ? "gold" : "iron");
  ARROW.forEach((r, j) => [...r].forEach((c, i) => c !== "." && dot(g, 14 + (flip ? 5 - i : i), 6 + j, (off ? (c === "D" ? "4" : "2") : lit ? (c === "D" ? "k" : "H") : c) as Ink)));
}
function Arrow({ x, label, flip = false, off, lit = false, onTap }: { x: number; label: string; flip?: boolean; off: boolean; lit?: boolean; onTap: () => void }) {
  return (
    <Tap className={`book-arrow${lit ? " lit" : ""}`} x={x} y={0} w={34} h={20} label={label} disabled={off} onTap={onTap}>
      <PixelCanvas w={34} h={20} deps={[off, lit]} draw={(g) => drawArrow(g, flip, off, lit)} />
    </Tap>
  );
}

function SpotBox({ spot, onTap }: { spot: Spot; onTap: (s: Spot) => void }) {
  const inside = spot.inside?.map((s, i) => <SpotBox key={i} spot={s} onTap={onTap} />);
  if (!spot.label) return <Box className={spot.cls} x={spot.x} y={spot.y} w={spot.w} h={spot.h}>{inside}</Box>;
  return <Tap className={spot.cls} x={spot.x} y={spot.y} w={spot.w} h={spot.h} label={spot.label} disabled={spot.shut} onTap={() => onTap(spot)}>{inside}</Tap>;
}
