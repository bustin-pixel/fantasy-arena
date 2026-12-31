// ============================================================================
// What the results screen says, for both of its looks: how the battle ended in
// a word, and in a sentence. Pure.
// ============================================================================

import { ENDLESS_FINAL_WAVE } from "@/data/endless";
import { DUNGEONS } from "@/data/dungeons";
import { getUnitDef } from "@/data/units";
import type { BestiaryRewardResult } from "./bestiaryRewards";

export type ResultTone = "won" | "lost" | "drawn" | "crowned";
export interface ResultWords {
  title: string;
  /** The sentence in pieces: the numbers in it are the ones worth stressing. */
  say: (string | number)[];
  tone: ResultTone;
}
interface Ending {
  mode: string;
  phase: string;
  /** The dungeon's boss fell. */
  isBoss: boolean;
  /** Endless: waves cleared, the best before this run, and whether the player
   *  stopped of their own accord. */
  waves: number;
  best: number;
  retired: boolean;
  /** What this place says of it itself (data/dungeons Dungeon.won). */
  won?: { title: string; say: string };
  /** A run at a key is over with this (data/keys). */
  key?: { from: number; to: number; clean: boolean };
}
const waves = (n: number) => (n === 1 ? " wave" : " waves");
export function resultWords({ mode, phase, isBoss, waves: n, best, retired, key, won }: Ending): ResultWords {
  if (mode === "endless") {
    const top: ResultWords["say"] = [" Best: ", Math.max(best, n)];
    // Read off the wave count, not the phase: whoever pressed on past the summit
    // and fell later has still conquered it.
    if (n >= ENDLESS_FINAL_WAVE) {
      const on = n > ENDLESS_FINAL_WAVE ? [" and pressed on to ", n] : [];
      return {
        title: "Endless Conquered", tone: "crowned",
        say: ["Your warband reached the summit at wave ", ENDLESS_FINAL_WAVE, ...on, ". The Legendary Reliquary is yours.", ...top],
      };
    }
    if (retired) return { title: "Run Complete", tone: "won", say: ["You banked your winnings after ", n, `${waves(n)}.`, ...top] };
    return { title: "Run Over", tone: "lost", say: ["Your warband cleared ", n, `${waves(n)} and fell on wave ${n + 1}.`, ...top] };
  }
  if (key && phase === "victory") {
    return {
      title: "Dungeon Cleared!", tone: "crowned",
      say: key.clean ? ["The boss is slain, and nobody fell: your key goes up by two."] : ["The boss is slain, and your key goes up by one."],
    };
  }
  if (key) {
    const lost = phase === "defeat" ? "Your warband has fallen" : "Neither side could break the other";
    return { title: phase === "defeat" ? "Defeat" : "Draw", tone: phase === "defeat" ? "lost" : "drawn", say: [lost, key.to < key.from ? ", and your key drops by one." : ". Your key stays as it is."] };
  }
  if (phase === "victory") {
    if (isBoss && won) return { title: won.title, tone: "crowned", say: [won.say] };
    return mode === "depths" && isBoss
      ? { title: "Dungeon Cleared!", tone: "crowned", say: ["The boss is slain — the dungeon is yours."] }
      : { title: "Victory", tone: "won", say: ["Your warband stands triumphant."] };
  }
  return phase === "defeat"
    ? { title: "Defeat", tone: "lost", say: ["Your warband has fallen."] }
    : { title: "Draw", tone: "drawn", say: ["Neither side could break the other."] };
}

export interface BestiaryLine {
  key: string;
  kind: "discovery" | "boss" | "slayer" | "book";
  lead: string;
  name: string;
  gold: number;
  shards: number;
}
const ROMAN = ["", "I", "II", "III", "IV", "V"];
/** The Compendium's one-time payouts, a line each. */
export function bestiaryLines(b: BestiaryRewardResult): BestiaryLine[] {
  return [
    ...b.discoveries.map((d) => ({
      key: `${d.id}:${d.kind}`, kind: d.boss ? ("boss" as const) : ("discovery" as const),
      lead: d.kind === "defeat" ? "Page complete" : "New sighting", name: getUnitDef(d.id).name, gold: d.gold, shards: d.shards,
    })),
    ...b.milestones.map((m) => ({
      key: `${m.id}:${m.level}`, kind: "slayer" as const, lead: `Slayer ${ROMAN[m.level] ?? m.level}`, name: getUnitDef(m.id).name, gold: m.gold, shards: m.shards,
    })),
    ...b.completedBooks.map((c) => ({
      key: c.dungeonId, kind: "book" as const, lead: "Bestiary complete", name: DUNGEONS[c.dungeonId]?.name ?? c.dungeonId, gold: c.gold, shards: c.shards,
    })),
  ];
}
