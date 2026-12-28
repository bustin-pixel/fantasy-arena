// The Counter's rules that a screenshot can't hold: every piece the shop can
// ever sell has its art and a name that fits, every line it can show can be
// written in the pixel typeface, and the page works at any phone's height.

import { describe, expect, it } from "vitest";
import { canWrite, textWidth } from "@/components/pixel/font";
import { BASE_LINES_BY_SLOT, describeItemKey, ITEM_LINES, makeItemKey } from "@/data/items";
import { UNITS } from "@/data/units";
import { SHOP_PREMIUM_PACKS } from "@/meta/economy";
import { BARKS } from "@/screens/shopBarks";
import { cardName, itemCell, NAME_W, packCell, packLines } from "../goods";
import { cheerStart, FLIP_FRAMES, isPleased, poseAt } from "../grubbins";
import { counterLayout, fitScreen, FULL, ROOM, spread, STONES, UP, W } from "../layout";
import { STONE_NOTE } from "../StoneShelf";
import { stoneGives } from "../stones";
import { STONE_ORDER, stoneWords } from "@/meta/stones";
import { XP_STONES } from "@/meta/economy";

const pool = Object.values(BASE_LINES_BY_SLOT).flat();

describe("the shelf", () => {
  it("has art for every line the shop can roll, one cell each", () => {
    const cells = pool.map((id) => itemCell(id));
    expect(cells).not.toContain(null);
    expect(new Set(cells.map((c) => c!.x)).size).toBe(pool.length);
    expect(SHOP_PREMIUM_PACKS.every((p) => packCell(p.id))).toBe(true);
  });

  it("fits every name in two lines beside its alcove", () => {
    for (const id of pool) {
      const { lines, face } = cardName(ITEM_LINES[id].name);
      expect(lines.length, id).toBeLessThanOrEqual(2);
      for (const l of lines) {
        expect(textWidth(l, face), `${id}: ${l}`).toBeLessThanOrEqual(NAME_W);
      }
    }
    expect(cardName("Giant Slayer Idol").lines).toEqual(["Giant", "Slayer Idol"]);
    expect(cardName("Stormpiercer").lines).toEqual(["Storm-", "piercer"]);
    for (const p of SHOP_PREMIUM_PACKS) {
      for (const l of packLines(p.label)) expect(textWidth(l), l).toBeLessThanOrEqual(58);
    }
  });

  it("can write everything it may have to say", () => {
    const said = [
      ...pool.flatMap((id) => [
        ITEM_LINES[id].name,
        ITEM_LINES[id].desc,
        ...describeItemKey(makeItemKey(id, "rare", 1)),
        ...describeItemKey(makeItemKey(id, "epic", 1)),
      ]),
      ...Object.values(UNITS).map((d) => d.name),
      ...Object.values(BARKS).flat(),
      ...STONE_ORDER.flatMap((id) => [XP_STONES[id].name, stoneGives(id), ...[1, 40].flatMap((lv) => [stoneWords(id, lv).lore, ...stoneWords(id, lv).does])]),
    ];
    expect(said.filter((s) => !canWrite(s))).toEqual([]);
  });
});

describe("the XP Stones", () => {
  it("fit what they give and cost on a phone's narrow cards", () => {
    expect(textWidth(STONE_NOTE)).toBeLessThanOrEqual(W - 8);
    for (const id of STONE_ORDER) {
      expect(textWidth(stoneGives(id, true)), id).toBeLessThanOrEqual(43);
      expect(11 + textWidth(XP_STONES[id].price.toLocaleString("en-US")), id).toBeLessThanOrEqual(43);
      const { lines, face } = cardName(XP_STONES[id].name);
      for (const l of lines) expect(textWidth(l, face), l).toBeLessThanOrEqual(NAME_W);
    }
  });
});

describe("the page", () => {
  const page = (w: number, h: number, dpr: number) => {
    const fit = fitScreen(w, h, dpr);
    return { ...fit, ...counterLayout(fit) };
  };

  it("matches the approved mockup at a phone's full height", () => {
    expect(page(390, 844, 3)).toMatchObject({
      k: 2, cols: W, view: W, rows: 422, wide: false,
      top: 0, scene: ROOM, mid: 0, uiX: 0, ui: W, shelfHead: 178, cards: 214,
      stoneHead: 306, stones: 331, vaultHead: 306 + STONES, packs: 331 + STONES, height: FULL + STONES,
    });
    expect(spread(2, 189, 1, 94)).toMatchObject({ w: 94 });
    expect([0, 1, 2].map(spread(3, 189, 1.5, 62).at)).toEqual([0, 63, 127]);
  });

  it("shows a phone the middle of the room and nothing else", () => {
    for (const [w, h] of [[320, 568], [360, 640], [360, 800], [375, 553], [390, 664], [393, 852], [412, 915], [430, 932]]) {
      const p = page(w, h, 3);
      expect([p.cols, p.mid, p.ui], `${w}x${h}`).toEqual([W, 0, W]);
      expect(p.top, `${w}x${h}`).toBeGreaterThanOrEqual(0);
    }
  });

  it("fills every window, edge to edge, with nothing cut off or overlapping", () => {
    for (let w = 300; w <= 3840; w += w < 1400 ? 37 : 211) {
      for (let h = 360; h <= 2160; h += h < 1100 ? 53 : 197) {
        for (const dpr of [1, 1.25, 1.5, 2, 3]) {
          const p = page(w, h, dpr);
          const at = `${w}x${h} at ${dpr}`;
          // The painted columns reach both sides, and what matters is inside them.
          expect(p.cols * p.k, at).toBeGreaterThanOrEqual(w - 0.5);
          expect(p.view * p.k, at).toBeLessThanOrEqual(w + 0.5);
          expect(p.uiX, at).toBeGreaterThanOrEqual(0);
          expect(p.uiX + p.ui, at).toBeLessThanOrEqual(p.view);
          expect(p.mid, at).toBeGreaterThanOrEqual(0);
          // Cards and packs never get narrower than on a phone.
          const cards = spread(p.wide ? 4 : 2, p.ui - 6, 1, 94);
          const packs = spread(p.wide ? 6 : 3, p.ui - 6, 1.5, 62);
          expect(cards.w, at).toBeGreaterThanOrEqual(94);
          expect(packs.w, at).toBeGreaterThanOrEqual(62);
          expect(cards.at(1), at).toBeGreaterThan(cards.w);
          expect(packs.at(1), at).toBeGreaterThan(packs.w);
          // Room, heading, cards, heading, packs, one under the other.
          expect(p.top, at).toBeGreaterThanOrEqual(-UP);
          expect(p.shelfHead, at).toBeGreaterThanOrEqual(p.scene + 6);
          expect(p.stoneHead, at).toBeGreaterThanOrEqual(p.cards + (p.wide ? 44 : 90));
          expect(p.stones, at).toBeGreaterThanOrEqual(p.stoneHead + 24);
          expect(p.vaultHead, at).toBeGreaterThanOrEqual(p.stones + (p.wide ? 44 : 64));
          expect(spread(4, p.ui - 6, 1, p.wide ? 94 : 45).w, at).toBeGreaterThanOrEqual(45);
          expect(p.packs + (p.wide ? 44 : 89), at).toBeLessThanOrEqual(p.height);
          expect(p.height, at).toBeGreaterThanOrEqual(p.rows);
        }
      }
    }
  });

  it("keeps Grubbins and REROLL in place on every phone held upright", () => {
    for (const [w, h] of [[320, 568], [360, 600], [360, 640], [375, 553], [390, 664], [393, 678], [412, 700], [430, 932]]) {
      const p = page(w, h, 3);
      expect(p.pinned, `${w}x${h}`).toBe(true);
      // Two rows of cards on show under the heading.
      expect(p.rows - p.cards, `${w}x${h}`).toBeGreaterThanOrEqual(90);
    }
    expect(page(844, 390, 3).pinned).toBe(false);
  });

  it("keeps the art on whole device pixels in anything bigger than a phone", () => {
    for (const [w, h, dpr] of [[526, 769, 1.5], [768, 1024, 2], [1280, 800, 1.5], [1366, 650, 1], [1920, 950, 1], [2560, 1300, 1]]) {
      const { k } = fitScreen(w, h, dpr);
      expect(k * dpr, `${w}x${h}`).toBeCloseTo(Math.round(k * dpr));
    }
    expect(page(526, 769, 1.5)).toMatchObject({ k: 2, cols: 263, wide: false });
    expect(page(1920, 950, 1)).toMatchObject({ k: 3, cols: 640, wide: true });
  });
});

describe("Grubbins", () => {
  const never = -Infinity;

  it("plays the whole flip, in order, once a loop", () => {
    const seen: number[] = [];
    for (let i = 0; i < 160; i++) {
      const p = poseAt(i / 20 + 0.001, never);
      if (p.strip === "flip") seen.push(p.frame);
    }
    expect(seen).toEqual(Array.from({ length: FLIP_FRAMES }, (_, i) => i));
  });

  it("grins at a sale, but catches a coin that is in the air first", () => {
    expect(cheerStart(2, never)).toBe(2);
    expect(isPleased(poseAt(2.1, 2))).toBe(true);
    expect(isPleased(poseAt(3.8, 2))).toBe(false);
    const from = cheerStart(7, never);
    expect(from).toBeCloseTo(8);
    expect(poseAt(7.5, from).strip).toBe("flip");
    expect(isPleased(poseAt(8.1, from))).toBe(true);
  });

  it("never joins a flip half way", () => {
    const from = cheerStart(5.5, never); // still pleased when the flip is due
    expect(isPleased(poseAt(6.5, from))).toBe(true);
    expect(poseAt(7.4, from)).toEqual({ strip: "idle", frame: 0 });
  });
});
