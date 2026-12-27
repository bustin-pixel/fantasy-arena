// What the treasure goblin looks like at work (kits/treasureGoblin does it): up out of the
// gold in the chest, off across the room with gold dropping out of the sack, a nose
// thumbed on the threshold. Brought down, all of it rolls over the floor.
import type { BossMove, Unit, Vec2 } from "@/types";
import type { ArenaStage } from "@/engine/ArenaStage";
import { GOBLIN_GONE, GOBLIN_JEERS, POP_AT, POP_HOPS, POP_LANDS } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, css, dust, FLOOR_DUST, grit, hash, TAU, type Ctx, type RareLook, type Rgb } from "./core";

const GOLD: Rgb[] = [[255, 240, 170], [246, 196, 76], [190, 128, 40]];
/** The picture he is in from tick `t` on. */
export const frameAt = (at: readonly number[], t: number): number => at.reduce((f, from, i) => (t >= from ? i : f), 0);
/** Until which picture he sits in the gold; and how much lower than on the floor he is then,
 *  and still with his knees on the front of the chest. */
const OUT = 5;
const DEEP = 10;
/** The front of the chest, without the gold. */
const EDGE = Array.from({ length: 72 }, () => 16);
/** The gold in front of him, heaped up against his belly: 17 rows over the floor at the
 *  chest's front, and a few coins more in the middle. */
const HEAP = Array.from({ length: 72 }, (_, i) => Math.max(17, Math.round(21 - ((i - 35.5) / 9) ** 2 + 1.6 * hash(Math.floor(i / 2) * 7.1) - 0.8)));
/** Ticks for one round of his legs. */
const STRIDE = 6;
/** The gold tooth in the grin, from his feet. */
const TOOTH = { x: -3, y: -40 };

const runs = (mv: BossMove): boolean => !!mv.air && mv.t < mv.air[1];

/** One coin on its way down from `(x, y)`, two hops, and lying there. */
function coin(c: Ctx, s: number, seed: number, from: Vec2, wide: number, fade: number): void {
  const [u, v] = [hash(seed), hash(seed + 7.7)];
  const q = clamp01(s / 0.75);
  const hop = q < 0.5 ? 1 - (q / 0.5) ** 2 : q < 0.8 ? 0.22 * (1 - ((q - 0.65) / 0.15) ** 2) : q < 1 ? 0.07 * (1 - ((q - 0.9) / 0.1) ** 2) : 0;
  const x = Math.round(from.x + (u - 0.5) * wide * q);
  const y = Math.round((v - 0.4) * wide * 0.45 * q + from.y * hop);
  c.globalAlpha = fade;
  c.fillStyle = "#1c1206";
  c.fillRect(x - 2, y - 2, 5, 4);
  // It turns over while it is in the air.
  const flat = q >= 1 || Math.floor(s * 14 + u * 4) % 2 === 0;
  c.fillStyle = css(GOLD[1]);
  c.fillRect(x - 1, y - (flat ? 1 : 2), flat ? 3 : 2, flat ? 2 : 3);
  c.fillStyle = css(GOLD[0]);
  c.fillRect(x - 1, y - (flat ? 1 : 2), 1, 1);
  c.globalAlpha = 1;
}

/** Where he is once he is over the threshold: out through his way, and no longer in the
 *  same room. Null before that. */
export function slips(u: Unit, stage: ArenaStage, frac: number): { pos: Vec2; dir: "w" | "e" } | null {
  const mv = u.bossMove;
  if (u.defId !== "treasure_goblin" || mv?.id !== "goblin_runs" || !mv.over || !mv.caught || u.state === "dead") return null;
  const dir = mv.aim.x > mv.from.x ? "e" : "w";
  const { beyond } = stage.way(dir, 0);
  const p = clamp01((mv.t + frac - mv.over.t - GOBLIN_JEERS) / (GOBLIN_GONE - GOBLIN_JEERS));
  return { dir, pos: { x: mv.caught.x + (beyond.x - mv.caught.x) * p, y: mv.caught.y + (beyond.y - mv.caught.y) * Math.min(1, p * 2) } };
}
const jeers = (mv: BossMove): boolean => !!mv.over && mv.t < mv.over.t + GOBLIN_JEERS;

export const goblinLook: RareLook = {
  clip(mv) {
    if (mv.id === "goblin_pops") return ["pop", frameAt(POP_AT, mv.t)];
    if (jeers(mv)) return ["cheer", Math.floor(mv.t / 3) % 4];
    // Held fast by something, he hides behind his sack.
    if (!mv.over && !runs(mv)) return ["attack", 3 + (Math.floor(mv.t / 5) % 2)];
    return ["walk", Math.floor((mv.t * 8) / STRIDE) % 8];
  },
  faces: (mv) => (jeers(mv) ? 0 : null),
  lift: (mv, t, ratio) => (mv.id === "goblin_pops" ? (-DEEP * clamp01((POP_LANDS - t) / (POP_LANDS - POP_HOPS))) / ratio : 0),
  rim: (mv) => (mv.id === "goblin_pops" && mv.t < POP_HOPS ? (mv.t < POP_AT[OUT] ? HEAP : EDGE) : undefined),

  watch(u, mv, on) {
    const { seed } = on;
    on.once("up", mv?.id === "goblin_pops" && mv.t >= POP_AT[2], () =>
      on.leave(u.pos, 0.7, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -22, n: 18, colors: GOLD, vx: 60, vy: 80, seed, spread: 26 }) }));
    on.once("lands", mv?.id === "goblin_pops" && mv.t >= POP_LANDS, () =>
      on.leave(u.pos, 0.6, { over: (c, s) => { dust(c, s * 1000, { at: 0, n: 9, r: 26, color: FLOOR_DUST, seed }); grit(c, s * 1000, { at: 0, y: -20, n: 10, colors: GOLD, vx: 70, vy: 60, seed, spread: 8 }); } }));
    // Every few steps something falls out of the sack.
    if (mv?.id === "goblin_runs" && !mv.over && runs(mv)) {
      const n = Math.floor(mv.t / 7);
      on.once(`drops${n}`, true, () => on.leave(u.pos, 3.2, { ground: (c, s, fade) => coin(c, s, seed + n * 3.3, { x: 0, y: -34 }, 26, fade) }));
      const m = Math.floor(mv.t / 5);
      on.once(`steps${m}`, true, () => on.leave(u.pos, 0.4, { ground: (c, s) => dust(c, s * 1000, { at: 0, n: 3, r: 9, color: FLOOR_DUST, life: 380, seed: seed + m }) }));
    }
    on.once("down", u.state === "dead" && !u.eaten, () =>
      on.leave(u.pos, 6, {
        ground: (c, s, fade) => { for (let i = 0; i < 26; i++) coin(c, s - 0.18 - 0.012 * i, seed + i * 5.1, { x: 0, y: -46 }, 120, s > 0.18 + 0.012 * i ? fade : 0); },
      }));
  },

  over(s, u, mv, t) {
    if (mv?.id !== "goblin_pops" || t < POP_AT[4] + 1 || t > POP_AT[5] - 1) return;
    // The gold tooth catches the light.
    const p = Math.sin(clamp01((t - POP_AT[4] - 1) / (POP_AT[5] - POP_AT[4] - 2)) * Math.PI);
    atFeet(s, u.pos, (c) => {
      const L = Math.round(6 * p);
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU;
        for (let d = 0; d <= L; d++) {
          c.fillStyle = css(GOLD[d < L * 0.6 ? 0 : 1]);
          c.fillRect(TOOTH.x + Math.round(Math.cos(a) * d), TOOTH.y + DEEP + Math.round(Math.sin(a) * d), 1, 1);
        }
      }
    });
  },
};
