// Hold-and-drag on the pedestals, for both looks of the Collection: pick a unit
// up (a long enough press, or any real movement), carry it, drop it on another
// to swap the two. A press without movement stays a tap.

import { useEffect, useRef, useState, type PointerEvent } from "react";

/** A press held this long without moving picks the unit up. */
const HOLD_MS = 220;
/** …or moving this far (px) does, straight away. */
const DRAG_PX = 7;

interface Press {
  i: number;
  pointerId: number;
  startX: number;
  startY: number;
  moved: boolean;
  timer: number;
}

interface Options {
  enabled: boolean;
  /** Which occupied pedestal other than `from` is under the pointer, or -1. */
  targetAt: (x: number, y: number, from: number) => number;
  /** Put the carried unit's picture under the pointer. */
  placeGhost: (x: number, y: number) => void;
  onSwap: (from: number, to: number) => void;
}

export function usePedestalDrag({ enabled, targetAt, placeGhost, onSwap }: Options) {
  const press = useRef<Press | null>(null);
  const dragEndAt = useRef(-1e9);
  /** The pedestal being carried from, and the one it would drop on. */
  const [dragFrom, setDragFrom] = useState<number | null>(null);
  const [over, setOver] = useState(-1);
  const overRef = useRef(-1);

  // A drag in flight when the deck changes underneath (warband switch) is void.
  useEffect(() => {
    return () => {
      if (press.current) clearTimeout(press.current.timer);
    };
  }, []);

  const begin = (x: number, y: number) => {
    const p = press.current;
    if (!p) return;
    clearTimeout(p.timer);
    setDragFrom(p.i);
    overRef.current = -1;
    setOver(-1);
    // The ghost mounts on the next render; position it then.
    requestAnimationFrame(() => placeGhost(x, y));
  };

  const finish = (e: PointerEvent, cancelled: boolean) => {
    const p = press.current;
    if (!p || e.pointerId !== p.pointerId) return;
    clearTimeout(p.timer);
    press.current = null;
    try {
      e.currentTarget.releasePointerCapture(p.pointerId);
    } catch {
      // already released
    }
    if (dragFrom === null) return; // a plain tap: onClick selects
    const target = overRef.current;
    setDragFrom(null);
    setOver(-1);
    overRef.current = -1;
    if (!p.moved && target < 0) return; // held but never moved: still a tap
    dragEndAt.current = performance.now(); // swallow the click after release
    if (cancelled || target < 0) return;
    onSwap(p.i, target);
  };

  const onPointerDown = (e: PointerEvent, i: number) => {
    if (!enabled || e.button > 0) return;
    if (press.current) clearTimeout(press.current.timer);
    const x = e.clientX;
    const y = e.clientY;
    press.current = {
      i,
      pointerId: e.pointerId,
      startX: x,
      startY: y,
      moved: false,
      timer: window.setTimeout(() => {
        if (press.current && dragFrom === null) begin(x, y);
      }, HOLD_MS),
    };
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {
      // capture unsupported — the drag still works while over the stand
    }
  };

  const onPointerMove = (e: PointerEvent) => {
    const p = press.current;
    if (!p || e.pointerId !== p.pointerId) return;
    if (!p.moved && Math.hypot(e.clientX - p.startX, e.clientY - p.startY) > DRAG_PX) {
      p.moved = true;
      if (dragFrom === null) begin(e.clientX, e.clientY);
    }
    if (dragFrom === null && !p.moved) return;
    placeGhost(e.clientX, e.clientY);
    const t = targetAt(e.clientX, e.clientY, p.i);
    if (t !== overRef.current) {
      overRef.current = t;
      setOver(t);
    }
  };

  return {
    dragFrom,
    over,
    /** The handlers for pedestal `i`'s button. */
    handlers: (i: number) => ({
      onPointerDown: (e: PointerEvent) => onPointerDown(e, i),
      onPointerMove,
      onPointerUp: (e: PointerEvent) => finish(e, false),
      onPointerCancel: (e: PointerEvent) => finish(e, true),
    }),
    /** The click that trails a drop: not a tap. */
    justDropped: () => performance.now() - dragEndAt.current < 80,
  };
}
