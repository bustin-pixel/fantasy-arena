// Save backup codes: a round trip is lossless, and nothing a player can paste
// breaks the game.
import { describe, expect, it } from "vitest";
import { decodeBackup, encodeBackup } from "@/state/backup";
import { DEFAULT_SAVE, FRESH_START, migrateSave } from "@/state/persistence";

const played = () => {
  const s = migrateSave(null);
  s.username = "Zoë the Brave ⚔";
  s.gold = 4321;
  s.wins = 7;
  return s;
};

describe("save backup", () => {
  it("round-trips a save exactly, non-ASCII names included", () => {
    const save = played();
    const code = encodeBackup(save);
    expect(code.startsWith("FA1:")).toBe(true);
    const back = decodeBackup(code);
    expect(back.ok).toBe(true);
    if (back.ok) expect(back.save).toEqual(migrateSave(save));
  });

  it("survives the line breaks and spaces a notes app adds", () => {
    const code = encodeBackup(played());
    const wrapped = "  " + code.replace(/(.{40})/g, "$1\n ") + "\n";
    const back = decodeBackup(wrapped);
    expect(back.ok && back.save.gold).toBe(4321);
  });

  it("brings an old backup up to the current version", () => {
    const old = { version: FRESH_START, gold: 50, deck: ["knight"] };
    const code = "FA1:" + btoa(JSON.stringify(old));
    const back = decodeBackup(code);
    expect(back.ok).toBe(true);
    if (back.ok) {
      expect(back.save.version).toBe(DEFAULT_SAVE.version);
      expect(back.save.gold).toBe(50);
    }
  });

  it("refuses one from before everybody started afresh", () => {
    for (const version of [3, 24, 31]) {
      const back = decodeBackup("FA1:" + btoa(JSON.stringify({ version, gold: 50, deck: ["knight"] })));
      expect(back).toEqual({ ok: false, error: expect.stringMatching(/before everyone started afresh/) });
    }
  });

  it("refuses what is not a usable backup, and says why", () => {
    const bad = (code: string) => {
      const r = decodeBackup(code);
      expect(r.ok).toBe(false);
      return r.ok ? "" : r.error;
    };
    expect(bad("")).toMatch(/Paste/);
    expect(bad("hello there")).toMatch(/isn't a Fantasy Arena backup/);
    expect(bad("FA1:%%%not-base64%%%")).toMatch(/damaged/);
    expect(bad("FA1:" + btoa("not json"))).toMatch(/damaged/);
    expect(bad("FA1:" + btoa("[1,2,3]"))).toMatch(/damaged/);
    expect(bad("FA1:" + btoa('{"gold":5}'))).toMatch(/damaged/);
    // Half a code (cut off when copying).
    expect(bad(encodeBackup(played()).slice(0, 60))).toMatch(/damaged/);
    // From a newer game than this one.
    const newer = { ...played(), version: DEFAULT_SAVE.version + 1 };
    expect(bad(encodeBackup(newer))).toMatch(/newer version/);
  });
});
