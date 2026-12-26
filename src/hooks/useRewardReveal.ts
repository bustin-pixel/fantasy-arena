// ============================================================================
// The timing and the sounds of the results screen, shared by both of its looks.
// Everything shown was granted and saved before the screen came up.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import type { BattleRewards } from "@/meta/rewards";
import { milestoneUnlocksFor } from "@/data/dungeons";
import type { TierId } from "@/data/tiers";
import { levelFromXp } from "@/meta/leveling";
import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";

/** closed → (tap) → opening (the lid moves) → open (its contents are out). */
export type ChestPhase = "closed" | "opening" | "open";

/** Every recruit a dungeon's first clear hands over. Floor numbers are hidden in
 *  the descent and the boss sits at a random depth, so it is the whole set, and
 *  only for Normal: the harder tiers' recruits are already owned. */
export const giftsOf = (rewards: BattleRewards, mode: string, dungeonId: string, tier: TierId): string[] =>
  mode === "depths" && rewards.firstClear && tier === "normal" ? Object.values(milestoneUnlocksFor(dungeonId)) : [];

/** The stings for recruits, quests and a chest worth a fanfare, kept clear of the
 *  victory music and of each other. */
export function useRewardStings(rewards: BattleRewards, gifts: number, chestPhase: ChestPhase): void {
  useEffect(() => {
    const timers: number[] = [];
    if (gifts) timers.push(window.setTimeout(() => playSfx("unlockFanfare"), 400));
    if (rewards.questUnlocks?.length) timers.push(window.setTimeout(() => playSfx("questSting"), gifts ? 1100 : 400));
    return () => timers.forEach(clearTimeout);
    // Mount-only ceremony: rewards are frozen for this panel's lifetime.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (chestPhase !== "open") return;
    if (!rewards.chest?.contents.some((e) => e.kind === "unit" || e.kind === "item")) return;
    const t = window.setTimeout(() => playSfx("unlockFanfare"), 450);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chestPhase]);
}

interface Climb {
  before: number;
  after: number;
}
/** After a short beat, eases every bar's XP from before to after over about a
 *  second. One chime for a frame in which any of them gains a level. */
export function useXpReveal(gains: readonly Climb[], delay = 500, levelOf: (xp: number) => number = levelFromXp): number[] {
  const [shown, setShown] = useState<number[]>(() => gains.map((g) => g.before));
  const levels = useRef<number[]>(gains.map((g) => levelOf(g.before)));
  useEffect(() => {
    let raf = 0;
    const start = performance.now() + delay;
    const step = (now: number) => {
      const t = Math.min(1, Math.max(0, (now - start) / 1100));
      const eased = 1 - Math.pow(1 - t, 3);
      const next = gains.map((g) => Math.round(g.before + (g.after - g.before) * eased));
      const reached = next.map(levelOf);
      if (reached.some((lv, i) => lv > levels.current[i])) playStinger("levelup");
      levels.current = reached;
      setShown(next);
      if (t < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return shown;
}
