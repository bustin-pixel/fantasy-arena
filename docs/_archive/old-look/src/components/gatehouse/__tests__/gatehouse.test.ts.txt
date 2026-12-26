import { describe, expect, it } from "vitest";
import { GH_H, GH_W, HIT, gatehouseFrame, type HotKey } from "../layout";
import { MIST_SPECS, mistSampler, paintMist } from "../mist";

describe("gatehouseFrame (xMidYMax meet)", () => {
  it("fills a phone-shaped shell exactly", () => {
    expect(gatehouseFrame(360, 720)).toEqual({ s: 1, ox: 0, oy: 0 });
  });

  it("is limited by width on a tall phone and sits on the bottom edge", () => {
    const f = gatehouseFrame(375, 900);
    expect(f.s).toBeCloseTo(375 / 360);
    expect(f.ox).toBeCloseTo(0);
    expect(f.oy + GH_H * f.s).toBeCloseTo(900);
  });

  it("is limited by height on a wide window and centres the scene", () => {
    const f = gatehouseFrame(1280, 720);
    expect(f.s).toBe(1);
    expect(f.ox).toBe((1280 - GH_W) / 2);
    expect(f.oy).toBe(0);
  });

  it("never goes negative for an unmeasured (0 x 0) shell", () => {
    expect(gatehouseFrame(0, 0).s).toBe(0);
  });
});

describe("tap targets", () => {
  const keys = Object.keys(HIT) as HotKey[];

  it("lie inside the scene", () => {
    for (const k of keys) {
      const [x, y, w, h] = HIT[k];
      expect(x, k).toBeGreaterThanOrEqual(0);
      expect(y, k).toBeGreaterThanOrEqual(0);
      expect(x + w, k).toBeLessThanOrEqual(GH_W);
      expect(y + h, k).toBeLessThanOrEqual(GH_H);
    }
  });

  it("never overlap, so one tap means one place", () => {
    for (let i = 0; i < keys.length; i++) {
      for (let j = i + 1; j < keys.length; j++) {
        const [ax, ay, aw, ah] = HIT[keys[i]];
        const [bx, by, bw, bh] = HIT[keys[j]];
        const overlap = ax < bx + bw && bx < ax + aw && ay < by + bh && by < ay + ah;
        expect(overlap, `${keys[i]} / ${keys[j]}`).toBe(false);
      }
    }
  });
});

describe("mist textures", () => {
  it("wrap horizontally, so a drifting band shows no seam", () => {
    for (const [seed, fade] of MIST_SPECS) {
      const sample = mistSampler(seed, fade);
      for (let y = 0.05; y < 1; y += 0.1) {
        expect(sample(1, y)).toBeCloseTo(sample(0, y), 9);
        expect(sample(1.25, y)).toBeCloseTo(sample(0.25, y), 9);
      }
    }
  });

  it("are deterministic and carry real mist", () => {
    const a = paintMist(3, true, 64, 32);
    const b = paintMist(3, true, 64, 32);
    expect(a).toEqual(b);
    let max = 0;
    for (let k = 3; k < a.length; k += 4) max = Math.max(max, a[k]);
    expect(max).toBeGreaterThan(100);
  });
});
