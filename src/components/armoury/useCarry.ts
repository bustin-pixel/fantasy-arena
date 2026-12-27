// Picking something up and carrying it to a place, for the Collection: a unit
// from its card or its pedestal, a piece of gear from its list or its slot.
// A press without movement stays a tap. In a list that scrolls, a finger has to
// rest on it first (a finger that moves straight away is scrolling); a mouse,
// and anything that lies still, picks up as soon as it moves.

import { useEffect, useLayoutEffect, useRef, useState, type PointerEvent as Press, type RefObject } from "react";

/** A press held this long without moving picks it up. */
const HOLD_MS = 220;
/** …or moving this far (px) does, straight away. */
const DRAG_PX = 7;
/** The click that trails a drop comes within this. */
const TRAIL_MS = 80;

interface Options<T> {
  enabled: boolean;
  /** The name of the place under the pointer, or null. */
  over: (x: number, y: number, what: T) => string | null;
  onPick?: (what: T) => void;
  /** Let go over a place, or (null) over none. Not called when it is called off. */
  onDrop: (what: T, to: string | null) => void;
}

export interface Carry<T> {
  /** What is in the hand, and the place it would go to if it were let go now. */
  held: T | null;
  to: string | null;
  /** Carried by a finger, which hides what is under it. */
  touch: boolean;
  /** Where the pointer is now; where it took hold, and of what (null: nothing is held). */
  at: RefObject<{ x: number; y: number }>;
  grip: { x: number; y: number; box: DOMRect } | null;
  /** For the picture under the pointer: it is moved without drawing anything again. */
  ghost: RefObject<HTMLDivElement>;
  /** For whatever can be picked up; `scrolls`: it lies in a list a finger scrolls. */
  grab: (what: T, scrolls?: boolean) => { onPointerDown: (e: Press) => void; "data-carry": string };
  /** For the list itself: it must not scroll while something is carried. */
  list: RefObject<HTMLDivElement>;
}

export function useCarry<T>(options: Options<T>): Carry<T> {
  const live = useRef(options);
  live.current = options;
  const [held, setHeld] = useState<{ what: T; touch: boolean; grip: { x: number; y: number; box: DOMRect } } | null>(null);
  const [to, setTo] = useState<string | null>(null);
  const ghost = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const at = useRef({ x: 0, y: 0 });
  /** Ends the press under way, whatever it was. */
  const stop = useRef<(() => void) | null>(null);
  const carrying = useRef(false);

  const place = () => {
    if (ghost.current) ghost.current.style.transform = `translate3d(${at.current.x}px, ${at.current.y}px, 0)`;
  };
  // The picture appears a render later than the pick: put it under the pointer.
  useLayoutEffect(place, [held]);
  useEffect(() => () => stop.current?.(), []);

  // ⚠ Must listen from the start: iOS ignores one added once the finger is down.
  useEffect(() => {
    const el = list.current;
    if (!el) return;
    const still = (e: TouchEvent) => {
      if (carrying.current && e.cancelable) e.preventDefault();
    };
    el.addEventListener("touchmove", still, { passive: false });
    return () => el.removeEventListener("touchmove", still);
  });

  const press = (e: Press, what: T, scrolls: boolean) => {
    // A second finger, another button, or a guide that holds the page still.
    if (!live.current.enabled || e.button > 0 || stop.current || document.body.classList.contains("guide-on")) return;
    const el = e.currentTarget;
    const { pointerId, clientX: x0, clientY: y0 } = e;
    const touch = e.pointerType !== "mouse";
    let moved = false;
    let zone: string | null = null;
    at.current = { x: x0, y: y0 };

    const pick = () => {
      clearTimeout(timer);
      if (carrying.current) return;
      carrying.current = true;
      try {
        el.setPointerCapture(pointerId); // a mouse may leave the window
      } catch {
        // it is only for that
      }
      live.current.onPick?.(what);
      setHeld({ what, touch, grip: { x: x0, y: y0, box: el.getBoundingClientRect() } });
      setTo(null);
    };
    const end = () => {
      clearTimeout(timer);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", off);
      window.removeEventListener("blur", end);
      window.removeEventListener("contextmenu", noMenu, true);
      stop.current = null;
      if (!carrying.current) return;
      carrying.current = false;
      setHeld(null);
      setTo(null);
    };
    const mine = (m: PointerEvent) => m.pointerId === pointerId;
    const move = (m: PointerEvent) => {
      if (!mine(m)) return;
      at.current = { x: m.clientX, y: m.clientY };
      if (!moved && Math.hypot(m.clientX - x0, m.clientY - y0) > DRAG_PX) {
        moved = true;
        if (!carrying.current && scrolls && touch) return end(); // scrolling
        pick();
      }
      if (!carrying.current) return;
      place();
      const next = live.current.over(m.clientX, m.clientY, what);
      if (next !== zone) setTo((zone = next));
    };
    const up = (m: PointerEvent) => {
      if (!mine(m)) return;
      const drop = carrying.current && moved;
      end();
      if (!drop) return; // held but never moved: still a tap
      swallowClick();
      live.current.onDrop(what, zone);
    };
    const off = (m: PointerEvent) => {
      if (mine(m)) end();
    };
    // A long press on a phone would open the browser's own menu.
    const noMenu = (m: Event) => {
      if (touch) m.preventDefault();
    };
    const timer = window.setTimeout(pick, HOLD_MS);
    stop.current = end;
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", off);
    window.addEventListener("blur", end);
    window.addEventListener("contextmenu", noMenu, true);
  };

  return {
    held: held?.what ?? null,
    to,
    touch: !!held?.touch,
    at,
    grip: held?.grip ?? null,
    ghost,
    list,
    grab: (what, scrolls = false) => ({ onPointerDown: (e) => press(e, what, scrolls), "data-carry": "" }),
  };
}

/** The click that trails a drop is nobody's: not a tap on what was carried, nor
 *  one beside the panel, which would close it. */
function swallowClick(): void {
  const eat = (e: Event) => {
    e.stopPropagation();
    e.preventDefault();
  };
  window.addEventListener("click", eat, { capture: true, once: true });
  setTimeout(() => window.removeEventListener("click", eat, true), TRAIL_MS);
}
