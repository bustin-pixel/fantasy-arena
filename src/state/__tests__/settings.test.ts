// Settings specs — focused on the one-time "pixel art is now the default"
// migration, because a plain default flip does NOT reach existing players: the
// build before it forced the setting off and wrote `pixelArt: false` to disk.
//
// The module caches its settings in a module-level variable, so every case
// resets the registry and re-imports to get a cold load.
import { beforeEach, describe, expect, it, vi } from "vitest";

const KEY = "fantasy-arena/settings/v1";
const MARKER = "fantasy-arena/settings/pixel-default-on";
/** Left behind by the earlier build that shipped pixel art off. */
const OLD_OFF_MARKER = "fantasy-arena/settings/pixel-default-off";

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

describe("pixel art is on by default", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("defaults to on for a brand-new install", async () => {
    installStorage();
    const { getSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(true);
  });

  it("turns it on for a returning player the earlier build forced off", async () => {
    // Exactly what every live player has: the whole object written out with
    // pixelArt false, and the old marker.
    const map = installStorage({
      [KEY]: JSON.stringify({ musicVol: 0.5, muted: true, pixelArt: false }),
      [OLD_OFF_MARKER]: "1",
    });
    const { getSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(true);
    // and it is written back, so the next load agrees
    expect(JSON.parse(map.get(KEY)!).pixelArt).toBe(true);
    expect(map.get(MARKER)).toBe("1");
    // unrelated settings survive the migration
    expect(getSettings().musicVol).toBe(0.5);
    expect(getSettings().muted).toBe(true);
  });

  it("runs only once — turning it off afterwards survives a reload", async () => {
    installStorage({ [OLD_OFF_MARKER]: "1" });
    const first = await freshSettings();
    expect(first.getSettings().pixelArt).toBe(true);
    expect(first.updateSettings({ pixelArt: false }).pixelArt).toBe(false);
    const again = await freshSettings();
    expect(again.getSettings().pixelArt).toBe(false);
  });
});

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
    // The old "Ambient effects" toggle is gone: Graphics decides it now.
    installStorage({
      [KEY]: JSON.stringify({ musicVol: 0.3, ambientFx: false }),
      [MARKER]: "1",
    });
    const { getSettings } = await freshSettings();
    expect(getSettings().graphics).toBe("high");
    expect(getSettings().screenShake).toBe(true);
    expect(getSettings().musicVol).toBe(0.3);
    expect("ambientFx" in getSettings()).toBe(false);
  });

  it("survive a reload, and junk falls back to the defaults", async () => {
    const map = installStorage({ [MARKER]: "1" });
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
