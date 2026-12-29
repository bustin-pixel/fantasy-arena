import type { BossMove } from "@/types";
import { BOMB_LEAVES, HEAL_BEGINS, HEAL_TICKS, HOP_GONE, HOP_THERE } from "@/engine/kits/rares/princeBeats";

/** Which picture one of his court is in, during a move of its own. */
export function courtClip(mv: BossMove): [clip: string | null, frame: number] {
  const { t } = mv;
  if (mv.id === "blood_heal") return ["heal", t < HEAL_BEGINS ? Math.min(1, Math.floor(t / 5)) : t > HEAL_TICKS - 7 ? 6 + (t > HEAL_TICKS - 4 ? 1 : 0) : 2 + (Math.floor(t / 4) % 4)];
  if (mv.id === "bomb_throw") return ["attack", t < BOMB_LEAVES ? Math.floor((t * 3) / BOMB_LEAVES) : Math.min(7, 3 + Math.floor((t - BOMB_LEAVES) / 3))];
  if (t < HOP_GONE) return ["vanish", Math.min(9, Math.floor((t * 10) / HOP_GONE))];
  if (t < HOP_THERE) return ["vanish", 9];
  return ["enter", Math.min(11, Math.floor(((t - HOP_THERE) * 12) / 20))];
}
