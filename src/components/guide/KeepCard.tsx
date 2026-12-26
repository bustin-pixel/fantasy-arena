// ============================================================================
// The guide's card in the pixel look: iron and parchment, with whoever keeps
// the place leaning out over the top of it. The layout is cardPlan.ts; this
// draws it, and gives the layers round it (ring, arrow) the same art pixels.
// ============================================================================

import { useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode, type Ref } from "react";
import type { Speaker } from "@/meta/guides";
import { button, clipped, dither, dot, ellipse, plate, rect, text as write, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "@/components/keep/art";
import { useClock, useMotion } from "@/components/keep/clock";
import { fitShell } from "@/components/keep/fit";
import { iron } from "@/components/keep/sheetArt";
import { ALCOVE, BOARD, BUTTON, buttonWidth, cardPlan, FACE, FACE_FPS, faceAt, LINE, plainText, SIGN, signWordsX, SPEAKER_NAME, talkFor, type CardPlan, type Run } from "./cardPlan";

interface Scale {
  k: number;
  view: number;
}
const measure = (): Scale => {
  const { k, view } = fitShell(window.innerWidth, window.innerHeight, window.devicePixelRatio || 1);
  return { k, view };
};
/** The art pixel the menus are drawn at in this window. */
function useScale(): Scale {
  const [at, setAt] = useState(measure);
  useEffect(() => {
    const again = () => setAt((cur) => ((next) => (next.k === cur.k && next.view === cur.view ? cur : next))(measure()));
    window.addEventListener("resize", again);
    return () => window.removeEventListener("resize", again);
  }, []);
  return at;
}

export interface CardProps {
  cardRef?: Ref<HTMLDivElement>;
  speaker: Speaker;
  text: string;
  /** The dungeon's path signs, listed under the text. Keep the array itself
   *  the same between renders: the layout is worked out from it. */
  signs?: readonly { src: string; text: string }[];
  /** Step dots: how many, and which one is lit. Omitted for a single card. */
  steps?: number;
  index?: number;
  /** "next"/"done" draw the button; "try" the Try it label; none = no foot. */
  action?: "next" | "done" | "try";
  onNext?: () => void;
  /** A tap on the card itself, outside its button. */
  onTap?: () => void;
  /** Does not take taps (the dungeon cards sit beside the game). */
  passive?: boolean;
}

/** The fixed layer the guides are drawn on. */
export function GuideFrame({ kind, children }: { kind: "guide" | "intro" | "delve"; children: ReactNode }) {
  const { k } = useScale();
  return (
    <div className="guide-layer keep" data-kind={kind} style={{ "--u": `${k}px` } as CSSProperties}>
      {children}
    </div>
  );
}

// --- drawing ----------------------------------------------------------------

function words(g: Ctx, lines: readonly Run[][], x: number, y: number): void {
  lines.forEach((line, i) => {
    let at = x;
    for (const r of line) at += write(g, r.s, at, y + i * LINE, r.name ? "q" : "k") + 1;
  });
}

/** What glows behind each of them: his candle, his coins, his fire. */
const GLOW: Record<Speaker, readonly [Ink, Ink]> = { archivist: ["m", "V"], grubbins: ["w", "x"], smith: ["o", "e"] };

function drawCard(g: Ctx, p: CardPlan, who: Speaker): void {
  const { plate: q, alcove: a, sheet: s } = p;
  iron(g, q.x, q.y, q.w, q.h);
  for (const x of [q.x + 1, q.x + q.w - 3]) for (const y of [q.y + 1, q.y + q.h - 3]) {
    rect(g, x, y, 2, 2, "h");
    dot(g, x, y, "H");
  }
  // The niche the speaker stands in.
  rect(g, a.x, a.y, a.w, a.h, "k");
  const [far, near] = GLOW[who];
  dither(g, a.x + 1, a.y + 1, a.w - 2, a.h - 2, far, 4);
  clipped(g, a.x + 1, a.y + 1, a.w - 2, a.h - 2, () => {
    ellipse(g, a.x + (a.w >> 1), a.y + 20, 25, 27, far, 2);
    ellipse(g, a.x + (a.w >> 1), a.y + 18, 21, 22, near, 2);
  });
  // The parchment, with its tail towards him.
  rect(g, s.x, s.y, s.w, s.h, "k");
  rect(g, s.x + 1, s.y + 1, s.w - 2, s.h - 2, "C");
  rect(g, s.x + 1, s.y + 1, s.w - 2, 1, "D");
  rect(g, s.x + 1, s.y + 1, 1, s.h - 2, "D");
  rect(g, s.x + 1, s.y + s.h - 2, s.w - 2, 1, "B");
  dither(g, s.x + 2, s.y + s.h - 4, s.w - 4, 2, "B", 4);
  words(g, p.lines, p.words.x, p.words.y);
  for (const sign of p.signs) words(g, sign.lines, signWordsX(p), sign.wordsAt);
}

/** Over the portrait: the tail that comes to him, and the board with his name. */
function drawFront(g: Ctx, p: CardPlan, who: Speaker, boardY: number): void {
  const { alcove: a, sheet: s } = p;
  const top = s.y + 22;
  for (let i = 0; i < 6; i++) {
    const n = 6 - i;
    rect(g, s.x - n, top + i, n + 1, 1, "k");
    rect(g, s.x - n + 1, top + i, n, 1, "C");
  }
  rect(g, s.x - 6, top - 1, 7, 1, "k");
  rect(g, s.x - 1, top + 6, 2, 1, "k");
  const h = a.y + a.h - boardY;
  rect(g, a.x, boardY - 1, a.w, 1, "k");
  rect(g, a.x, boardY, a.w, h, "y");
  rect(g, a.x, boardY, a.w, 2, "z");
  rect(g, a.x, boardY + 2, a.w, 1, "x");
  for (let y = boardY + BOARD + 1; y < a.y + a.h; y += 11) rect(g, a.x, y, a.w, 1, "x");
  for (let y = boardY + 5; y < a.y + a.h - 1; y += 4) rect(g, a.x + 3 + ((y * 7) % 23), y, 9 + ((y * 5) % 11), 1, "x");
  rect(g, a.x, a.y + a.h - 1, a.w, 1, "k");
  rect(g, a.x, boardY - 1, 1, h + 1, "k");
  rect(g, a.x + a.w - 1, boardY - 1, 1, h + 1, "k");
  const name = SPEAKER_NAME[who];
  const w = textWidth(name) + 6;
  const x = a.x + ((a.w - w) >> 1);
  plate(g, x, boardY + 1, w, 11, "k", "h", "K");
  write(g, name, x + 3, boardY + 3, "H", { shadow: "K" });
}

function dots(g: Ctx, n: number, on: number): void {
  for (let i = 0; i < n; i++) {
    rect(g, i * 7, 0, 5, 5, "k");
    rect(g, i * 7 + 1, 1, 3, 3, i === on ? "H" : "3");
    if (i === on) dot(g, i * 7 + 1, 1, "F");
  }
}

// --- the speaker ------------------------------------------------------------

/** Head and shoulders, behind the board and in front of the frame. */
function Portrait({ who, words: said, x, rows }: { who: Speaker; words: string; x: number; rows: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = usePicture("guides");
  const { life, weather } = useMotion();
  const until = useRef(0);
  useLayoutEffect(() => {
    until.current = performance.now() / 1000 + talkFor(said);
  }, [who, said]);
  const w = ALCOVE - 2;
  useClock(
    ref, life ? FACE_FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art) return;
      const f = life ? faceAt(who, t, t < until.current, weather) : 0;
      g.clearRect(0, 0, w, rows);
      g.drawImage(art, f * FACE.w + ((FACE.w - w) >> 1), FACE.row[who] * FACE.h, w, rows, 0, 0, w, rows);
    },
    [art, who, rows, weather]
  );
  return <Box x={x} y={0} w={w} h={rows}><canvas ref={ref} width={w} height={rows} className="px-canvas" aria-hidden /></Box>;
}

/** One array, so that no signs is the same thing at every render. */
const NONE: NonNullable<CardProps["signs"]> = [];
export function KeepCard({ cardRef, speaker: who, text, signs = NONE, steps = 1, index = 0, action, onNext, onTap, passive }: CardProps) {
  const { k, view } = useScale();
  const many = steps > 1;
  const p = useMemo(() => cardPlan(view, text, signs.map((s) => s.text), many || action != null), [view, text, signs, many, action]);
  const right = p.sheet.x + p.sheet.w;
  // He is seen down to the board; under a long speech the board is a desk.
  const board = Math.min(p.alcove.y + p.alcove.h - BOARD, FACE.h);
  const label = action === "done" ? "GOT IT" : "NEXT";
  const bw = buttonWidth(label);
  return (
    <div
      className={`guide-keep${passive ? " passive" : ""}`} ref={cardRef} role="status" aria-live="polite" data-speaker={who} onClick={onTap}
      style={{ width: p.w * k, height: p.h * k }}
    >
      <Box x={0} y={0} w={p.w} h={p.h}><PixelCanvas w={p.w} h={p.h} deps={[p, who]} draw={(g) => drawCard(g, p, who)} /></Box>
      <Portrait who={who} words={text} x={p.alcove.x + 1} rows={board} />
      <Box x={0} y={0} w={p.sheet.x + 2} h={p.h}><PixelCanvas w={p.sheet.x + 2} h={p.h} deps={[p, who]} draw={(g) => drawFront(g, p, who, board)} /></Box>
      {p.signs.map((s, i) => (
        <img
          key={signs[i].src} src={signs[i].src} alt="" draggable={false} className="guide-sign"
          style={boxStyle({ x: p.words.x - SIGN.left, y: s.y - SIGN.top, w: 28, h: 32 })}
        />
      ))}
      <span className="px-sr">{`${SPEAKER_NAME[who]}: ${[text, ...signs.map((s) => s.text)].map(plainText).join(" ")}`}</span>
      {p.foot != null && many && (
        <Box x={p.sheet.x + 1} y={p.foot + 5} w={steps * 7 - 2} h={5}><PixelCanvas w={steps * 7 - 2} h={5} deps={[steps, index]} draw={(g) => dots(g, steps, index)} /></Box>
      )}
      {p.foot != null && action === "try" && (
        <Box x={right - 42} y={p.foot + 3} w={42} h={9}><PixelCanvas w={42} h={9} deps={[]} draw={(g) => write(g, "TRY IT", 40, 1, "H", { face: "bold", align: "right", shadow: "K" })} /></Box>
      )}
      {p.foot != null && (action === "next" || action === "done") && (
        <button
          type="button" className="px-tap guide-go" style={boxStyle({ x: right - bw, y: p.foot, w: bw, h: BUTTON + 1 })} aria-label={action === "done" ? "Got it" : "Next"}
          onClick={(e) => {
            // The card's own tap handler must not count this twice.
            e.stopPropagation();
            onNext?.();
          }}
        >
          <PixelCanvas w={bw} h={BUTTON + 1} deps={[label]} draw={(g) => button(g, 0, 0, bw, BUTTON, label, "gold")} />
        </button>
      )}
    </div>
  );
}

// --- the arrow over a reward chest -------------------------------------------

const ARROW = { w: 19, h: 20 };
/** Pointing down; the stylesheet turns it over when it has to point up. */
function drawArrow(g: Ctx): void {
  rect(g, 5, 0, 9, 11, "k");
  for (let i = 0; i < 10; i++) rect(g, i, 9 + i, 19 - i * 2, 1, "k");
  rect(g, 0, 9, 19, 2, "k");
  rect(g, 6, 1, 7, 9, "G");
  for (let i = 0; i < 8; i++) rect(g, 2 + i, 10 + i, 15 - i * 2, 1, "G");
  rect(g, 6, 1, 7, 1, "F");
  rect(g, 6, 1, 2, 9, "H");
  rect(g, 11, 2, 2, 8, "h");
  for (let i = 0; i < 7; i++) {
    dot(g, 2 + i, 10 + i, "H");
    rect(g, 15 - i, 10 + i, 2, 1, "h");
  }
  rect(g, 2, 10, 4, 1, "F");
}
export function KeepArrow({ arrowRef }: { arrowRef?: Ref<HTMLDivElement> }) {
  return (
    <div className="guide-arrow" ref={arrowRef} aria-hidden style={{ width: `calc(${ARROW.w} * var(--u))`, height: `calc(${ARROW.h} * var(--u))` }}>
      <PixelCanvas w={ARROW.w} h={ARROW.h} deps={[]} draw={drawArrow} />
    </div>
  );
}
