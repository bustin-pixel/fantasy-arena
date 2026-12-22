// Settings specs — focused on the one-time "pixel art ships OFF" migration,
// because a plain default flip does NOT reach existing players: updateSettings
// persists the whole object, so anyone who ever hit mute already has the old
// `pixelArt: true` on disk.
//
// The module caches its settings in a module-level variable, so every case
// resets the registry and re-imports to get a cold load.
import { beforeEach, describe, expect, it, vi } from "vitest";

const KEY = "fantasy-arena/settings/v1";
const MARKER = "fantasy-arena/settings/pixel-default-off";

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

describe("pixel art ships off", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("defaults to off on a brand-new install", async () => {
    installStorage();
    const { getSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(false);
  });

  it("forces off a player who already has pixelArt true stored", async () => {
    // Exactly what a live player gets today from hitting mute on the battle
    // HUD: the whole object written out, pixelArt included.
    const map = installStorage({
      [KEY]: JSON.stringify({ musicVol: 0.5, muted: true, pixelArt: true }),
    });
    const { getSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(false);
    // and it is written back, so the next load agrees
    expect(JSON.parse(map.get(KEY)!).pixelArt).toBe(false);
    expect(map.get(MARKER)).toBe("1");
    // unrelated settings survive the migration
    expect(getSettings().musicVol).toBe(0.5);
    expect(getSettings().muted).toBe(true);
  });

  it("runs only once — a later deliberate opt-in survives", async () => {
    const map = installStorage({
      [KEY]: JSON.stringify({ pixelArt: true }),
      [MARKER]: "1",
    });
    const { getSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(true);
    expect(JSON.parse(map.get(KEY)!).pixelArt).toBe(true);
  });

  it("still lets the toggle turn it on", async () => {
    installStorage();
    const { getSettings, updateSettings } = await freshSettings();
    expect(getSettings().pixelArt).toBe(false);
    expect(updateSettings({ pixelArt: true }).pixelArt).toBe(true);
    expect(getSettings().pixelArt).toBe(true);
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

describe("a stored value that is not a settings object", () => {
  beforeEach(() => {
    vi.resetModules();
  });

  it("falls back to the defaults, the JSON literal null included", async () => {
    // `null` parses fine and used to be read as the settings object, so every
    // getSettings threw (and updateSettings with it: nothing could repair it).
    for (const raw of ["null", "5", "true", '"text"', "[]", "[null]", "{not json"]) {
      const map = installStorage({ [KEY]: raw, [MARKER]: "1" });
      const { getSettings, lowGraphics, updateSettings } = await freshSettings();
      expect(() => getSettings(), raw).not.toThrow();
      expect(getSettings(), raw).toMatchObject({
        musicVol: 0.8,
        sfxVol: 0.8,
        muted: false,
        defaultSpeed: 1,
        graphics: "high",
      });
      expect(lowGraphics()).toBe(false);
      // The next change writes a real object over the bad value.
      expect(updateSettings({ muted: true }).muted).toBe(true);
      expect(JSON.parse(map.get(KEY)!).muted).toBe(true);
    }
  });
});
