// A run stops at the three path signs: nothing may leave the player asked to
// choose a path with none to see.

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { pathSignSrc, preloadPathSigns } from "@/assets/arenaArt";
import { PLAIN, PLAIN_SIZE } from "@/components/ExitChoiceOverlay";
import { textWidth } from "@/components/pixel/font";
import { OMEN_META, type Omen } from "@/data/encounters";

// Node's own, untyped here (the project has no Node types).
const { existsSync } = await import("node:fs" as string);

// It needs a browser canvas as it loads, and nothing here draws.
vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

const OMENS = Object.keys(OMEN_META) as Omen[];
const EVERY = OMENS.flatMap((o) => (["n", "w", "e"] as const).flatMap((d) => [pathSignSrc(o, d), pathSignSrc(o, d, true)]));

describe("the path signs", () => {
  it.each(EVERY)("%s is there", (src) => {
    expect(existsSync(`public${src}`)).toBe(true);
  });

  it.each(OMENS)("has a plain stand-in for %s that fits its board", (omen) => {
    const { say } = PLAIN[omen];
    expect(textWidth(say, "bold")).toBeLessThanOrEqual(PLAIN_SIZE.w - 8);
  });

  describe("fetched ahead", () => {
    let asked: { src: string; complete: boolean; naturalWidth: number }[] = [];
    beforeEach(() => {
      asked = [];
      vi.stubGlobal("Image", class {
        src = "";
        complete = false;
        naturalWidth = 0;
        constructor() {
          asked.push(this);
        }
      });
    });
    afterEach(() => vi.unstubAllGlobals());

    it("asks for each once, and again only for one that failed", () => {
      preloadPathSigns();
      expect(asked.map((i) => i.src).sort()).toEqual([...EVERY].sort());
      asked.forEach((img, i) => Object.assign(img, { complete: true, naturalWidth: i === 4 ? 0 : 64 }));
      const failed = asked[4].src;
      preloadPathSigns();
      expect(asked.slice(EVERY.length).map((i) => i.src)).toEqual([failed]);
    });
  });
});
