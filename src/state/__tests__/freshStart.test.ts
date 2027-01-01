// Everybody starts afresh once (the user, 2027-01-01): what was saved before is neither read nor
// touched, the settings stay, the player is told once, and from then on it is a save like any.
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { pendingUnlocks, readAtlasSeen } from "@/components/atlas/atlasSeen";
import {
  DEFAULT_SAVE, freshStartTold, freshStartUntold, loadSave, migrateSave, resetSave, tierOpen, writeSave,
} from "@/state/persistence";

const OLD = "fantasy-arena/save/v1";
const SEEN = "fantasy-arena:atlas-seen:v1";
const SETTINGS = "fantasy-arena/settings/v1";
let kept: Map<string, string>;
beforeEach(() => {
  kept = new Map();
  (globalThis as { localStorage?: unknown }).localStorage = {
    getItem: (k: string) => kept.get(k) ?? null,
    setItem: (k: string, v: string) => void kept.set(k, String(v)),
    removeItem: (k: string) => void kept.delete(k),
  };
});
afterEach(() => {
  delete (globalThis as { localStorage?: unknown }).localStorage;
});

/** Somebody far along, as the game wrote it then. */
const veteran = (version: number) => JSON.stringify({
  ...migrateSave(null), version, username: "Veteran", gold: 90_000, wins: 300,
  unlockedUnits: ["knight", "healer", "archer", "ogre", "seraph"], unitXp: { knight: 500_000 },
  dungeons: { depths: { highestClearedFloor: 99, clearedTiers: { hard: true, elite: true }, open: "elite" } },
});

describe("the fresh start", () => {
  it("gives whoever had a save a new one, whatever version it was, and leaves the old one as it is", () => {
    for (const version of [3, 24, 31]) {
      kept.clear();
      const raw = veteran(version);
      kept.set(OLD, raw);
      kept.set(SEEN, JSON.stringify({ depths: 99 }));
      kept.set(SETTINGS, '{"muted":true}');
      const s = loadSave();
      expect(s).toEqual(migrateSave(null));
      expect([tierOpen(s, "depths", "normal"), tierOpen(s, "depths", "hard")]).toEqual([true, false]);
      writeSave(s);
      expect([kept.get(OLD), kept.get(SETTINGS)]).toEqual([raw, '{"muted":true}']);
      // The map celebrates again what the old save had already seen.
      expect(readAtlasSeen()).toBeNull();
      expect(pendingUnlocks({ ...s, dungeons: { ...s.dungeons, depths: { highestClearedFloor: 99 } } }, readAtlasSeen() ?? {})).toHaveLength(1);
    }
  });

  it("happens once: what is won after it stays, also with an old tab still writing", () => {
    kept.set(OLD, veteran(24));
    writeSave({ ...loadSave(), gold: 70, wins: 2 });
    expect(loadSave()).toMatchObject({ gold: 70, wins: 2, version: DEFAULT_SAVE.version });
    kept.set(OLD, veteran(24));
    expect(loadSave()).toMatchObject({ gold: 70, wins: 2 });
  });

  it("is told of until the player has read it, and only to whoever lost something by it", () => {
    expect(freshStartUntold()).toBe(false);
    kept.set(OLD, veteran(24));
    writeSave(loadSave());
    expect(freshStartUntold()).toBe(true);
    expect(freshStartUntold()).toBe(true);
    freshStartTold();
    expect(freshStartUntold()).toBe(false);
    // "Reset all progress" later on does not bring it up again.
    resetSave();
    expect([freshStartUntold(), loadSave()]).toEqual([false, migrateSave(null)]);
  });

  it("does not trip over a browser without storage", () => {
    delete (globalThis as { localStorage?: unknown }).localStorage;
    expect([freshStartUntold(), loadSave()]).toEqual([false, migrateSave(null)]);
    expect(() => freshStartTold()).not.toThrow();
  });
});
