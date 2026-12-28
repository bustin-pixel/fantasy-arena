// ============================================================================
// What the battle's pieces share: their size in art pixels, and a panel over
// everything. BattleScreen gives them all one --u (fit.ts).
// ============================================================================

import { createContext, useCallback, useContext, useMemo, type RefObject } from "react";
import { useFit } from "@/components/pixel/page";
import { fitKeep } from "@/components/keep/fit";
import { fitWar, sidesOf, slimTray, type Sides } from "./fit";

/** Screen pixels to one art pixel. */
export const WarScale = createContext(1);

/** Columns painted and wholly visible, and the same for rows. */
export function useSize(ref: RefObject<HTMLElement>, times = 1): { cols: number; view: number; tall: number; rows: number } {
  const k = useContext(WarScale) * times;
  return useFit(
    ref,
    useCallback((w: number, h: number) => ({ cols: Math.ceil(w / k - 0.01), view: Math.floor(w / k + 0.01), tall: Math.ceil(h / k - 0.01), rows: Math.floor(h / k + 0.01) }), [k])
  );
}
/** The battle's pixel size, and where its furniture goes in this window: panels
 *  at the arena's sides, or a bar and a tall or a slim tray. `keep` is the pixel
 *  size of the Collection's panels here. Measured on its root. */
export function useWarFit(ref: RefObject<HTMLElement>): { k: number; keep: number; rows: number; slim: boolean; sides: Sides | null } {
  const { k, keep, rows, slim, left, right } = useFit(ref, warFit);
  const sides = useMemo(() => (left < 0 ? null : { left, right }), [left, right]);
  return { k, keep, rows, slim, sides };
}
/** A finger is not a mouse: this is what sets a tablet apart from a small
 *  laptop, whose windows are the same size. */
export const mouse = () => window.matchMedia?.("(hover: hover) and (pointer: fine)").matches ?? false;
const warFit = (w: number, h: number, dpr: number) => {
  const k = fitWar(w, h, dpr);
  return { k, keep: fitKeep(w, h, dpr).k, rows: Math.floor(h / k + 0.01), slim: slimTray(w, h), ...(sidesOf(w, h, k, mouse()) ?? { left: -1, right: -1 }) };
};
