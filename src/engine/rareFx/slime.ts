// The Slime's big moves: whoever is in its belly floats there, green, with acid going up
// past him; where it comes down goo flies and lies about; small ones run home to it.
import type { BossMove } from "@/types";
import { CALL_GOES, GULP_LEAPS, GULP_SHUTS } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, closing, css, disc, ease, grit, hash, MARK_DEPTH, mending, offset, ring, roundMark, TAU, turn, wave, type Ctx, type RareLook, type Rgb } from "./core";

const GOO: Rgb[] = [[196, 245, 166], [79, 202, 102], [22, 163, 74], [10, 97, 48], [4, 31, 13]];
const [LIGHT, , MID, DEEP, LINE] = GOO.map(css);
const ACID: Rgb = [185, 211, 52];
const LEAP = 104;
const HOP = 26;
/** Whoever is in the belly: how high over its foot his feet are (sprite px). */
export const IN_BELLY = 13;

const flown = (mv: BossMove, t: number): number => (mv.air ? clamp01((t - mv.air[0]) / (mv.air[1] - mv.air[0])) : 0);

/** Goo that has come down and runs off slowly. */
function splat(c: Ctx, sec: number, fade: number, R: number, seed: number, n: number): void {
  const drops = Array.from({ length: n }, (_, i) => {
    const a = hash(seed + i * 2.3) * TAU;
    const d = R * (0.3 + 0.75 * hash(seed + i * 4.1));
    return { x: Math.cos(a) * d, y: Math.sin(a) * d * MARK_DEPTH, w: (3 + 8 * hash(seed + i * 6.7)) * ease((sec - 0.12 * hash(seed + i)) / 0.14) * (0.5 + 0.5 * fade) };
  }).filter((d) => d.w > 1);
  for (const d of drops) disc(c, d.x, d.y, d.w + 1, d.w * 0.42 + 1, LINE);
  for (const d of drops) disc(c, d.x, d.y, d.w, d.w * 0.42, DEEP);
  for (const d of drops) if (d.w > 4) disc(c, d.x - d.w * 0.2, d.y - d.w * 0.1, d.w * 0.55, d.w * 0.2, MID);
}

export const slimeLook: RareLook = {
  clip(mv) {
    const { id, t, over } = mv;
    if (id === "big_bounce") {
      const [off, down] = mv.air!;
      if (t < 3) return ["bounce", 0];
      if (t < off) return ["bounce", turn(t, 3, 0, 2)];
      if (t < off + 4) return ["bounce", 2];
      if (t < down - 5) return ["bounce", 3];
      if (t < down) return ["bounce", 4];
      return ["bounce", t < down + 6 ? 5 : 6];
    }
    if (id === "pull_together") {
      if (over) return ["call", 4];
      return ["call", t < 4 ? 0 : mv.hitAt !== undefined && t < mv.hitAt + 6 ? 3 : turn(t, 4, 1, 2)];
    }
    if (over) {
      const s = t - over.t;
      return over.how === "missed" || over.how === "fed" ? ["gulp", 4] : ["spit", s < 2 ? 0 : s < 8 ? 1 : 2];
    }
    if (mv.caughtAt !== undefined) {
      const s = t - mv.caughtAt;
      return s < 3 ? ["gulp", 3] : s < 8 ? ["gulp", 4] : ["belly", turn(s, 5, 0, 4)];
    }
    return ["gulp", t < 4 ? 0 : t < GULP_LEAPS - 4 ? 1 : 2];
  },

  lift(mv, t) {
    const p = flown(mv, t);
    return (mv.id === "big_bounce" ? LEAP : HOP) * 4 * p * (1 - p);
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("shut", mv?.id === "swallow" && mv.caughtAt !== undefined, () => {
      on.leave(u.pos, 1.6, { ground: (c, s, f) => splat(c, s, f, 44, seed, 7), over: (c, s) => grit(c, s * 1000, { at: 0, y: -24, n: 18, colors: GOO.slice(0, 4), vx: 80, vy: 90, seed, spread: 16 }) });
      on.shake(3);
    });
    on.once("spat", mv?.id === "swallow" && (mv.over?.how === "hurt" || mv.over?.how === "flung"), () =>
      on.leave(u.pos, 2.4, { ground: (c, s, f) => splat(c, s, f, 74, seed + 3, 12), over: (c, s) => grit(c, s * 1000, { at: 0, y: -34, n: 34, colors: GOO.slice(0, 4), vx: 130, vy: 120, seed: seed + 5, spread: 12 }) })
    );
    const down = mv?.id === "big_bounce" && mv.t >= mv.air![1];
    for (let i = 0; i < 3; i++)
      on.once(`down${i}`, down && mv!.hop === i, () => {
        const R = mv!.mark!.r * ratio;
        on.leave(mv!.aim, 3, {
          ground: (c, s, f) => splat(c, s, f, R * 0.86, seed + i * 11, 20),
          over: (c, s) => {
            wave(c, s, R, 10, 40, 0.42, [MID, DEEP, css(GOO[1])], seed + i);
            grit(c, s * 1000, { at: 0, n: 30, colors: GOO.slice(0, 4), vx: 120, vy: 150, seed: seed + i * 7, spread: 26 });
          },
        });
        on.shake(6);
      });
    for (let i = 1; i <= 8; i++)
      on.once(`home${i}`, mv?.id === "pull_together" && (mv.gain ?? 0) >= i, () =>
        on.leave(u.pos, 0.9, {
          over: (c, s) => {
            if (s < 0.4) ring(c, 26 + 46 * ease(s / 0.4), GOO[1], 0.2 + 0.7 * (s / 0.4), seed + i, 2);
            mending(c, s, seed + i, 96, 60);
          },
        })
      );
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        roundMark(c, m, s, "122,190,60");
        const p = flown(mv!, t);
        if (p > 0) disc(c, 0, 0, (18 + 28 * p) * s.ratio, (8 + 13 * p) * s.ratio, `rgba(4,14,8,${0.25 + 0.35 * p})`);
      });
    if (mv?.id === "swallow" && mv.wants && !mv.over) {
      const prey = s.units.find((e) => e.uid === mv.wants);
      if (prey) atFeet(s, prey.pos, (c) => closing(c, t / GULP_SHUTS, clamp01(t / 3)));
    }
    if (mv?.id === "pull_together" && !mv.over) {
      // It draws in what is its own: ripples that run to it, and a trail from each of them.
      atFeet(s, u.pos, (c) => {
        for (let i = 0; i < 3; i++) {
          const q = (t / 22 + i / 3) % 1;
          c.globalAlpha = Math.sin(q * Math.PI) * 0.8 * clamp01(t / 5);
          ring(c, (150 - 116 * q) * s.ratio, GOO[2], 0.45, 7 + i, 2);
        }
        c.globalAlpha = 1;
      });
      for (const a of s.units) {
        if (a.comesHome !== u.uid || a.state === "dead" || t < CALL_GOES) continue;
        atFeet(s, a.pos, (c) => {
          const to = offset(a.pos, u.pos, s.ratio);
          const L = Math.hypot(to.x, to.y);
          for (let d = (t * 1.6) % 13; d < L - 34; d += 13) {
            disc(c, (to.x * d) / L, (to.y * d) / L, 3, 1.5, LINE);
            disc(c, (to.x * d) / L, (to.y * d) / L, 2, 1, css(GOO[1]));
          }
          ring(c, 17, GOO[0], 0.3, 3, 1);
        });
      }
    }
  },

  over(s, u, mv, t) {
    if (mv?.id !== "swallow" || mv.caughtAt === undefined || mv.over) return;
    // What it does to him: bubbles, up past him and gone at the top of it.
    atFeet(s, u.pos, (c) => {
      const sec = (t - mv.caughtAt!) / 20;
      for (let i = 0; i < 9; i++) {
        const q = (sec / 1.1 + hash(i * 3.7)) % 1;
        const [x, y] = [(hash(i * 5.3) - 0.5) * 46 + 3 * Math.sin(q * 9 + i), -12 - 46 * q];
        const r = 1 + 2 * hash(i * 2.9);
        c.globalAlpha = clamp01(4 * q) * clamp01(5 * (1 - q));
        disc(c, x, y, r + 1, r + 1, DEEP);
        disc(c, x, y, r, r, css(i % 3 ? GOO[1] : ACID));
        c.fillStyle = LIGHT;
        c.fillRect(Math.round(x - r * 0.4), Math.round(y - r * 0.5), 1, 1);
      }
      c.globalAlpha = 1;
    });
  },
};
