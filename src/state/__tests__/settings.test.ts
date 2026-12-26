// Settings specs: what a stored settings file turns into on the next visit.
//
// The module caches its settings in a module-level variable, so every case
// resets the registry and re-imports to get a cold load.
import { beforeEach, describe, expect, it, vi } from "vitest";

const KEY = "fantasy-arena/settings/v1";

/** Minimal localStorage for the node test environment. */
function installStorage(seed: Record<string, string> = {}) {
  const map = new Map(Object.entries(seed));
  (globalThis as { localStorage?: unknown }).localStorage = {
    getItem: (k: string) => (map.has(k) ? map.get(k)! : null),
    setItem: (k: string, v: string) => void map.set(k, String(v)),
    removeItem: (k: string) => void map.delete(k),
    clear: () => map.clear(),
    key: (i: number) => [...map.keys()][i] ?? null,
    get length() { return map.size; },
  };
  return map;
}

async function freshSettings() {
  vi.resetModules();
  return import("@/state/settings");
}

describe("the settings added with Graphics: Low", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("default to the game as it was", async () => {
    installStorage();
    const { getSettings, lowGraphics } = await freshSettings();
    expect(getSettings()).toMatchObject({
      graphics: "high",
      reduceMotion: false,
      screenShake: true,
      damageNumbers: true,
      keepAwake: true,
      lowGfxOffered: false,
    });
    expect(lowGraphics()).toBe(false);
  });

  it("fill in for a player whose stored settings predate them", async () => {
    // The old "Ambient effects" toggle is gone (Graphics decides it now), and so
    // is "Pixel sprites": there is only the one look.
    installStorage({
      [KEY]: JSON.stringify({ musicVol: 0.3, ambientFx: false, pixelArt: false }),
    });
    const { getSettings } = await freshSettings();
    expect(getSettings().graphics).toBe("high");
    expect(getSettings().screenShake).toBe(true);
    expect(getSettings().musicVol).toBe(0.3);
    expect("ambientFx" in getSettings()).toBe(false);
    expect("pixelArt" in getSettings()).toBe(false);
  });

  it("survive a reload, and junk falls back to the defaults", async () => {
    const map = installStorage();
    const first = await freshSettings();
    first.updateSettings({ graphics: "low", screenShake: false, damageNumbers: false });
    expect(first.lowGraphics()).toBe(true);
    const again = await freshSettings();
    expect(again.getSettings()).toMatchObject({ graphics: "low", screenShake: false, damageNumbers: false });

    map.set(KEY, JSON.stringify({ graphics: "ultra", screenShake: "yes", keepAwake: 0 }));
    const junk = await freshSettings();
    expect(junk.getSettings()).toMatchObject({ graphics: "high", screenShake: true, keepAwake: true });
  });
});
