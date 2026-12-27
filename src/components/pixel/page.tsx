// ============================================================================
// What every pixel screen is built from: a grid of art pixels (--u screen
// pixels each) that follows the window, boxes and real buttons placed on it,
// the purses and the way home. The words on a control are painted, so each one
// carries a label for screen readers.
// ============================================================================

import { useLayoutEffect, useState, type CSSProperties, type PointerEvent, type ReactNode, type RefObject } from "react";
import { button, purse, purseWidth, textWidth, type Price } from "./kit";
import { PixelCanvas } from "./PixelCanvas";

/** Follows the size of `ref`'s element. `fit` must be a plain function of the
 *  size, and its result a flat object of numbers and flags. */
export function useFit<T extends object>(ref: RefObject<HTMLElement>, fit: (width: number, height: number, dpr: number) => T): T {
  const [size, setSize] = useState(() => fit(window.innerWidth, window.innerHeight, window.devicePixelRatio || 1));
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const measure = () => {
      const next = fit(el.clientWidth, el.clientHeight, window.devicePixelRatio || 1);
      setSize((cur) => ((Object.keys(next) as (keyof T)[]).every((k) => cur[k] === next[k]) ? cur : next));
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [ref, fit]);
  return size;
}

export const amount = (n: number) => n.toLocaleString("en-US");

export interface Place {
  /** Place and size in art pixels, inside the nearest box. */
  x: number;
  y: number;
  w: number;
  h: number;
}
const u = (n: number) => `calc(${n} * var(--u))`;
/** For an element that places itself (a card, something with its own handlers). */
export const boxStyle = ({ x, y, w, h }: Place): CSSProperties => ({ left: u(x), top: u(y), width: u(w), height: u(h) });

interface BoxProps extends Place {
  className?: string;
  children?: ReactNode;
}
export function Box({ className, children, ...r }: BoxProps) {
  return <div className={`px-box${className ? ` ${className}` : ""}`} style={boxStyle(r)}>{children}</div>;
}

interface TapProps extends Place {
  className: string;
  label: string;
  title?: string;
  disabled?: boolean;
  /** For a choice that stays chosen. */
  pressed?: boolean;
  /** data-key, for the guides; data-spot, for finding it again on screen. */
  dataKey?: string;
  spot?: string;
  /** For something that can also be picked up and carried (armoury/useCarry). */
  hold?: { onPointerDown: (e: PointerEvent) => void };
  onTap: () => void;
  children: ReactNode;
}
export function Tap({ className, label, title, disabled, pressed, dataKey, spot, hold, onTap, children, ...r }: TapProps) {
  return (
    <button
      type="button" className={`px-tap ${className}`} style={boxStyle(r)} aria-label={label} aria-pressed={pressed}
      data-key={dataKey} data-spot={spot} title={title} disabled={disabled} {...hold} onClick={onTap}
    >
      {children}
    </button>
  );
}

export function Purse({ x, y = 4, amount: n, kind, label }: { x: number; y?: number; amount: string; kind: Price["kind"]; label: string }) {
  const w = purseWidth(n, kind) + 2;
  return (
    <Box x={x - 2} y={y} w={w} h={11}>
      <PixelCanvas w={w} h={11} deps={[n, kind]} draw={(g) => purse(g, n, kind)} />
      <span className="px-sr">{label}</span>
    </Box>
  );
}
/** Both purses, right-aligned in `view` columns: where each one starts. */
export function purseSpots(view: number, gold: string, shards: string): { gold: number; shards: number } {
  const at = view - 4 - purseWidth(gold, "gold");
  return { gold: at, shards: at - 9 - purseWidth(shards, "gem") };
}

const HOME = "\u2190 HOME";
export function HomeButton({ className, onTap }: { className: string; onTap: () => void }) {
  const w = textWidth(HOME, "bold") + 10;
  return (
    <Tap className={className} x={3} y={3} w={w} h={15} label="Back to Home" onTap={onTap}>
      <PixelCanvas w={w} h={15} deps={[]} draw={(g) => button(g, 0, 0, w, 14, HOME, "iron")} />
    </Tap>
  );
}
