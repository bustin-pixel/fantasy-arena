// The bag at the fire (WarBag): what it offers whom, and that all of it fits.

import { describe, expect, it, vi } from "vitest";
import { pages } from "@/components/keep/__tests__/helpers";
import { canWrite, textWidth } from "@/components/pixel/font";
import { ITEM_LINES, ITEM_SLOTS, makeItemKey } from "@/data/items";
import { shownStats } from "@/meta/armoury";
import { ART_W, BAG_H, bagRow, bagRows, LIST_IN, LIST_Y, ownsGear, places, ROW_IN, SAYS, SHEET_W } from "../WarBag";
import { fitWar } from "../fit";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

const of = (slot: string) => Object.values(ITEM_LINES).filter((l) => l.slot === slot);
const [a, b, c] = of("weapon").map((l) => l.id);
const A = makeItemKey(a, "rare", 1);
const B = makeItemKey(b, "legendary", 2);
const C = makeItemKey(c, "epic", 1);
const list = (loadouts: Record<string, { weapon?: string }>, first?: string) => bagRows({ [A]: 1, [B]: 1, [C]: 2 }, loadouts, "knight", "weapon", 10, 96, first).map((r) => r.key);

describe("the bag at the fire", () => {
  it("offers what is free and what is on, the best first, and never another's only copy", () => {
    expect(list({})).toEqual([B, C, A]);
    expect(list({ knight: { weapon: A } })).toEqual([A, B, C]);
    expect(list({ knight: { weapon: A }, ogre: { weapon: B } })).toEqual([A, C]);
    // One of the two is left.
    expect(list({ ogre: { weapon: C } })).toEqual([B, C, A]);
  });

  it("keeps every row where it was when a piece is swapped or taken off", () => {
    const before = list({ knight: { weapon: A } }, A);
    expect(list({ knight: { weapon: C } }, A)).toEqual(before);
    expect(list({}, A)).toEqual(before);
  });

  it("says what each piece would do to the numbers, and nothing of the one that is on", () => {
    expect(bagRow(A, "knight", 10, { weapon: A }, 96).changes).toEqual([]);
    const [now, then] = [{ weapon: B }, { weapon: A }].map((l) => shownStats("knight", 10, l));
    const { changes } = bagRow(A, "knight", 10, { weapon: B }, 96);
    expect(changes[0]).toEqual({ s: `DMG -${now.dmg - then.dmg}`, down: true });
  });

  it("is only there for who owns something", () => {
    expect([ownsGear({}), ownsGear({ [A]: 0 }), ownsGear({ [A]: 1 })]).toEqual([false, false, true]);
  });

  it("fits: every word of every piece, the buttons, the faces and the slots", () => {
    {
      const w = SHEET_W - LIST_IN - ROW_IN;
      const room = w - ART_W - 3;
      for (const l of Object.values(ITEM_LINES)) for (const q of ["rare", "legendary"] as const) {
        const r = bagRow(makeItemKey(l.id, q, 3), "ogre", 30, undefined, w);
        for (const s of [...r.name, ...r.effects.flat(), ...r.changes.map((x) => x.s)]) {
          expect(canWrite(s), s).toBe(true);
          expect(textWidth(s, "narrow"), `${s} (${w})`).toBeLessThanOrEqual(room);
        }
      }
    }
    for (const s of Object.values(SAYS)) expect(textWidth(s, "narrow"), s).toBeLessThanOrEqual(ART_W - 5);
    for (const n of [1, 2, 3, 4]) {
      const p = places(n, SHEET_W - 12, 40, 2);
      expect(p.at(0)).toBeGreaterThanOrEqual(0);
      expect(p.at(n - 1) + p.w).toBeLessThanOrEqual(SHEET_W - 12);
    }
    expect(places(ITEM_SLOTS.length, SHEET_W - 12, 50, 3).w).toBeGreaterThanOrEqual(30);
  });

  it("leaves room for two pieces or more at every window", () => {
    for (const { name, w, h, dpr } of pages) {
      const rows = Math.floor(h / fitWar(w, h, dpr) + 0.01);
      const tall = Math.min(BAG_H, rows - 8);
      expect(tall - LIST_Y, name).toBeGreaterThanOrEqual(2 * 47);
    }
  });
});
