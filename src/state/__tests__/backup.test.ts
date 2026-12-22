// Save backup codes: a round trip is lossless, and nothing a player can paste
// breaks the game.
import { describe, expect, it } from "vitest";
import { decodeBackup, encodeBackup } from "@/state/backup";
import { DEFAULT_SAVE, migrateSave } from "@/state/persistence";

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
    const old = { version: 3, gold: 50, deck: ["knight"] };
    const code = "FA1:" + btoa(JSON.stringify(old));
    const back = decodeBackup(code);
    expect(back.ok).toBe(true);
    if (back.ok) {
      expect(back.save.version).toBe(DEFAULT_SAVE.version);
      expect(back.save.gold).toBe(50);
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

  it("reports a code the migration cannot read, instead of throwing", () => {
    // Valid base64, valid JSON, a version: but a field whose shape makes
    // migrateSave throw. That must come back as an error, not an exception.
    const codeOf = (obj: unknown) => "FA1:" + btoa(JSON.stringify(obj));
    // (btoa is Latin-1 only, so a plain new save rather than played().)
    const base = JSON.parse(JSON.stringify(migrateSave(null)));
    for (const junk of [
      { ...base, questUnlocks: 5 },
      { ...base, unlockedUnits: "knight" },
      { version: DEFAULT_SAVE.version, unlockedUnits: {} },
    ]) {
      expect(decodeBackup(codeOf(junk))).toEqual({
        ok: false,
        error: "That code is damaged or incomplete.",
      });
    }
  });

  it("never hands back junk in wins, losses or gold", () => {
    const codeOf = (obj: unknown) => "FA1:" + btoa(JSON.stringify(obj));
    // (btoa is Latin-1 only, so a plain new save rather than played().)
    const base = JSON.parse(JSON.stringify(migrateSave(null)));
    const back = decodeBackup(codeOf({ ...base, wins: {}, losses: [1, 2], gold: "abc" }));
    expect(back.ok).toBe(true);
    if (back.ok) {
      expect(back.save.wins).toBe(0);
      expect(back.save.losses).toBe(0);
      expect(back.save.gold).toBe(0);
    }
  });
});
