// A player with one finger, for tests and win counts: he sees a thing to tap after a third
// of a second, and taps about seven times a second. Whoever stands in a mark comes before
// whoever is held, and of those the one whose mark goes off first.
import { marksOf, threatTo } from "@/engine/BossMoves";
import { tappable } from "@/engine/Taps";
import type { MatchController } from "@/engine/MatchController";
import { secToTicks } from "@/utils/constants";

export function tapper(sees = secToTicks(0.35), between = 3) {
  const since = new Map<string, number>();
  let ready = 0;
  let tick = 0;
  const count = { free: 0, leap: 0, block: 0, shut: 0 };
  return {
    count,
    /** Before every tick of the fight. */
    look(mc: MatchController): void {
      tick++;
      const { units } = mc.state;
      const all = tappable(units);
      const now = new Set(all.map((t) => `${t.unit.uid}:${t.use}`));
      for (const k of since.keys()) if (!now.has(k)) since.delete(k);
      for (const k of now) if (!since.has(k)) since.set(k, tick);
      if (tick < ready) return;
      const marks = marksOf(units);
      const left = ({ unit, use }: (typeof all)[number]): number => {
        const m = use === "leap" ? threatTo(unit, marks, true) : null;
        // (A dagger in the back comes before anything that only holds somebody.)
        return m ? m.at - m.t : use === "block" ? 20 : use === "free" ? 1000 : 2000;
      };
      const seen = all.filter((t) => tick - since.get(`${t.unit.uid}:${t.use}`)! >= sees).sort((a, b) => left(a) - left(b));
      if (!seen[0] || !mc.tapUnit(seen[0].unit.uid)) return;
      count[seen[0].use]++;
      ready = tick + between;
    },
  };
}
