// The big moves of the Sealed Vault's Archmage: a hole in the floor that swallows light, a
// clock whose hand runs round, rocks out of the sky, and four of him.
import { CLOCK_R, CLOCK_STRIKES, METEOR_FIRST, METEOR_LIT, SPLITS, WELL_BURSTS, WELL_OPENS, WELL_R, WELL_REACH, WISPS_COME } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, crash, css, disc, ease, grit, hash, inside, MARK_DEPTH, offset, patch, pixelLine, ring, roundMark, slice, TAU, turn, type Ctx, type RareLook, type Rgb } from "./core";

const BLUE: Rgb[] = [[240, 248, 255], [150, 196, 255], [60, 120, 220], [30, 58, 138], [14, 22, 52]];
const VIOLET: Rgb[] = [[248, 226, 255], [206, 130, 255], [140, 60, 220], [74, 26, 132], [16, 6, 34]];
const GOLD: Rgb[] = [[255, 243, 196], [252, 211, 77], [184, 137, 48]];
const FIRE: Rgb[] = [[255, 246, 200], [255, 196, 70], [244, 112, 36], [168, 44, 22]];
const ROCK: Rgb[] = [[92, 74, 70], [54, 42, 44], [140, 118, 108]];
const PAGE: Rgb[] = [[240, 230, 204], [206, 190, 152], [255, 250, 236]];

/** The hole: arms of light that run down into it. */
function hole(c: Ctx, R: number, t: number, p: number): void {
  disc(c, 0, 0, R * 0.72 * p, R * 0.72 * p * MARK_DEPTH, `rgba(${VIOLET[3]},0.5)`);
  disc(c, 0, 0, R * 0.5 * p, R * 0.5 * p * MARK_DEPTH, `rgba(${VIOLET[4]},0.85)`);
  for (let arm = 0; arm < 3; arm++)
    for (let r = R * 0.94 * p; r > R * 0.22; r -= 2.2) {
      const a = (arm / 3) * TAU + t * 0.24 + (R - r) * 0.052;
      const q = 1 - r / R;
      c.fillStyle = css(VIOLET[q > 0.55 ? 0 : q > 0.25 ? 1 : 2]);
      const w = q > 0.5 ? 2 : 3;
      c.fillRect(Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * MARK_DEPTH), w, w - 1);
    }
  disc(c, 0, 0, R * 0.24 * p, R * 0.24 * p * MARK_DEPTH, "#050209");
}

const MEET = 24;
/** The clock's face: its twelve strokes, and as much of it lit as is over. */
function face(c: Ctx, R: number, p: number, alpha: number): void {
  c.globalAlpha = alpha;
  disc(c, 0, 0, R, R * MARK_DEPTH, `rgba(${BLUE[4]},0.34)`);
  const lit = Math.floor(p * MEET);
  for (let i = 0; i < lit; i++) patch(c, slice(R * 0.95, -TAU / 4 + ((i + 0.5) / MEET) * TAU, TAU / MEET / 2), [R * MARK_DEPTH, R * MARK_DEPTH], `rgba(${BLUE[1]},0.2)`);
  for (let i = 0; i < 12; i++) {
    const a = -TAU / 4 + (i / 12) * TAU;
    const big = i % 3 === 0;
    const at = (d: number): [number, number] => [Math.cos(a) * R * d - 1, Math.sin(a) * R * d * MARK_DEPTH - 1];
    c.fillStyle = css(i / 12 <= p ? (big ? GOLD[0] : BLUE[0]) : big ? GOLD[2] : BLUE[2]);
    pixelLine(c, [at(big ? 0.74 : 0.82), at(0.92)], big ? 4 : 2, true);
  }
  ring(c, R * 0.68, BLUE[2], 0.3, 5, 1);
  c.globalAlpha = 1;
}
function hand(c: Ctx, R: number, p: number, ink: Rgb): void {
  const a = -TAU / 4 + p * TAU;
  const at = (d: number, b = a): [number, number] => [Math.cos(b) * R * d, Math.sin(b) * R * d * MARK_DEPTH];
  c.fillStyle = css(BLUE[4]);
  pixelLine(c, [[at(0)[0] - 3, at(0)[1] - 2], [at(0.86)[0] - 3, at(0.86)[1] - 2]], 5, true);
  c.fillStyle = css(ink);
  pixelLine(c, [[at(0)[0] - 1, at(0)[1] - 1], [at(0.86)[0] - 1, at(0.86)[1] - 1]], 2, true);
  for (const s of [-1, 1]) pixelLine(c, [at(0.86), at(0.72, a + s * 0.09)], 2, true);
  disc(c, 0, 0, 5, 4, css(BLUE[4]));
  disc(c, 0, 0, 3, 2, css(GOLD[1]));
}

function rock(c: Ctx, x: number, y: number, t: number): void {
  // Fire behind it, up the way it came.
  for (let i = 11; i > 0; i--) {
    const w = 12 * (1 - i / 13) + 1;
    const wob = Math.sin(t * 2.3 + i * 1.7) * i * 0.35;
    disc(c, x + i * 2.4 + wob, y - i * 8.5, w, w * 1.1, css(FIRE[i > 8 ? 3 : i > 4 ? 2 : 1]));
  }
  disc(c, x, y, 12, 11, "#160c10");
  disc(c, x, y, 11, 10, css(ROCK[1]));
  disc(c, x - 3, y - 2, 6, 5, css(ROCK[0]));
  for (const [dx, dy, w] of [[-6, 3, 5], [2, 5, 6], [5, -3, 3], [-2, -6, 3]] as const) {
    c.fillStyle = css(FIRE[2]);
    c.fillRect(Math.round(x + dx), Math.round(y + dy), w, 2);
    c.fillStyle = css(FIRE[1]);
    c.fillRect(Math.round(x + dx), Math.round(y + dy), w - 2, 1);
  }
}
/** Ticks a rock can be seen coming. */
const DROPS = 11;

export const archmageLook: RareLook = {
  clip({ id, t }) {
    if (id === "call_wisps") return ["summon", t < 4 ? 0 : t < WISPS_COME - 1 ? turn(t, 3, 1, 2) : 3];
    if (id === "gravity_well") return ["well", t < 5 ? 0 : t < WELL_BURSTS - 1 ? turn(t, 4, 1, 2) : 3];
    if (id === "time_stop") return ["clock", t < 5 ? 0 : t < CLOCK_STRIKES - 1 ? turn(t, 5, 1, 2) : 3];
    if (id === "four_of_him") return ["split", t < 5 ? 0 : t < SPLITS - 5 ? 1 : t < SPLITS ? 2 : 3];
    const first = METEOR_FIRST + METEOR_LIT;
    return ["meteors", t < 5 ? 0 : t < first - 3 ? turn(t, 4, 1, 2) : t < first + 5 ? 3 : 4];
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("wisps", mv?.id === "call_wisps" && mv.t >= WISPS_COME, () => {
      for (const p of mv!.spots!) on.leave(p, 0.6, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -26, n: 14, colors: BLUE.slice(0, 3), vx: 80, vy: 60, g: 120, seed: seed + p.x, spread: 6 }) });
    });
    on.once("bursts", mv?.id === "gravity_well" && mv.t >= WELL_BURSTS, () => {
      const R = WELL_R * ratio;
      on.leave(mv!.mark!.pos, 1.6, {
        ground: (c, s, f) => {
          c.globalAlpha = 0.6 * f;
          disc(c, 0, 0, R * 0.6, R * 0.6 * MARK_DEPTH, css(VIOLET[4]));
          c.globalAlpha = 1;
          ring(c, R * 0.6, VIOLET[2], 1 - 0.8 * f, seed + Math.floor(s * 8), 2);
        },
        over: (c, s) => {
          if (s < 0.5) for (const [d, ink] of [[0, 0], [7, 1], [14, 2]] as const) ring(c, Math.max(4, R * (0.2 + 1.15 * ease(s / 0.42)) - d), VIOLET[ink], 0.1 + 1.6 * s, seed + d, 3);
          grit(c, s * 1000, { at: 0, n: 44, colors: VIOLET.slice(0, 4), vx: 190, vy: 160, seed, spread: 14 });
        },
      });
      on.shake(7);
    });
    on.once("strikes", mv?.id === "time_stop" && mv.t >= CLOCK_STRIKES, () => {
      const R = CLOCK_R * ratio;
      on.leave(mv!.mark!.pos, 1.3, {
        ground: (c, _s, f) => {
          face(c, R, 1, f);
          c.globalAlpha = f;
          hand(c, R, 0, GOLD[0]);
          c.globalAlpha = 1;
        },
        over: (c, s) => s < 0.4 && ring(c, R * (0.2 + 0.8 * ease(s / 0.3)), BLUE[0], 0.2 + 1.8 * s, seed, 2),
      });
      on.shake(4);
    });
    (mv?.id === "meteor_rain" ? mv.marks! : [null, null, null, null, null]).forEach((m, i) =>
      on.once(`rock${i}`, !!m && mv!.t >= m.at, () => {
        crash(on, m!.pos, m!.r, { stones: 14, shake: 4, inks: ["#5a4038", "#3c2c2a", "#8a6248"], bits: [...FIRE.slice(1), ROCK[0]], lasts: 2.6 });
        on.leave(m!.pos, 1.5, {
          over: (c, s, f) => {
            for (let j = 0; j < 6; j++) {
              const [x, y] = [(hash(seed + i * 9 + j) - 0.5) * m!.r * 1.3 * ratio, (hash(seed + i * 5 + j * 3) - 0.5) * m!.r * 0.8 * ratio];
              const h = (5 + 8 * hash(j * 3 + Math.floor(s * 9))) * f;
              disc(c, x, y - h * 0.3, 4 * f, h * 0.7, css(FIRE[3]));
              disc(c, x, y - h * 0.2, 3 * f, h * 0.5, css(FIRE[2]));
              disc(c, x, y, 1.6 * f, h * 0.3, css(FIRE[0]));
            }
          },
        });
      })
    );
    on.once("splits", mv?.id === "four_of_him" && mv.t >= SPLITS, () => {
      const from = mv!.from;
      on.leave(from, 0.55, {
        over: (c, s, f) => {
          // Four pale streaks out of one.
          for (const p of mv!.spots!) {
            const to = offset(from, p, ratio);
            for (let i = 0; i < 14; i++) {
              const q = clamp01(ease(s / 0.26) - i * 0.045);
              c.globalAlpha = f * (1 - i / 15) * 0.8;
              disc(c, to.x * q, to.y * q - 26, 7 - i * 0.4, 13 - i * 0.7, css(BLUE[i < 4 ? 0 : i < 9 ? 1 : 2]));
            }
          }
          c.globalAlpha = 1;
        },
      });
      for (const p of mv!.spots!) on.leave(p, 0.7, { over: (c, s) => grit(c, s * 1000, { at: 120, y: -30, n: 12, colors: [...PAGE, BLUE[1]], vx: 70, vy: 70, g: 160, seed: seed + p.x, spread: 12 }) });
    });
  },

  ground(s, _u, mv, t, marks) {
    if (mv?.id === "call_wisps" && t < WISPS_COME)
      for (const p of mv.spots!)
        atFeet(s, p, (c) => {
          const q = clamp01(t / WISPS_COME);
          disc(c, 0, 0, 20 * q, 20 * q * MARK_DEPTH, `rgba(${BLUE[2]},0.25)`);
          ring(c, 21, BLUE[1], 0.75 - 0.7 * q, 3 + p.x, 2);
          ring(c, 14, GOLD[1], 0.85 - 0.7 * q, 9 + p.x, 1);
        });
    for (const m of marks) {
      const see = inside(s, m.pos);
      atFeet(s, m.pos, (c) => {
        if (m.kind === "meteor") {
          const p = roundMark(c, m, s, "236,108,30");
          disc(c, 0, 0, 16 * p * p, 9 * p * p, "rgba(8,4,4,0.5)");
          return;
        }
        if (m.kind === "clock") {
          const p = roundMark(c, m, s, "80,140,230");
          const R = CLOCK_R * s.ratio;
          face(c, R, p, clamp01(t / 5));
          // It goes in strokes, as a clock does.
          hand(c, R, Math.floor(p * MEET) / MEET + (ease((p * MEET) % 1 * 3) / MEET) * (p < 1 ? 1 : 0), BLUE[0]);
          return;
        }
        roundMark(c, m, s, "150,70,230");
        const R = WELL_R * s.ratio;
        hole(c, R, t, clamp01(t / WELL_OPENS));
        if (t < WELL_OPENS) return;
        // Whatever is loose on the floor goes in.
        const far = WELL_REACH * s.ratio;
        for (let i = 0; i < 46; i++) {
          const v = t / 26 + hash(i * 3.3);
          const q = v % 1;
          const a = hash(i * 7.1 + Math.floor(v)) * TAU + q * q * 1.5;
          const r = far - (far - R * 0.3) * q * q;
          const [x, y] = [Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * MARK_DEPTH)];
          if (!see(x, y)) continue;
          c.globalAlpha = clamp01(q * 4) * 0.9;
          c.fillStyle = css(i % 4 ? VIOLET[q > 0.6 ? 1 : 2] : [139, 124, 104]);
          const L = 3 + Math.round(9 * q);
          pixelLine(c, [[x, y], [x + Math.cos(a) * L, y + Math.sin(a) * L * MARK_DEPTH]], i % 3 ? 1 : 2, true);
        }
        c.globalAlpha = 1;
      });
    }
  },

  over(s, u, mv, t) {
    if (mv?.id === "call_wisps" && t < WISPS_COME)
      for (const p of mv.spots!)
        atFeet(s, p, (c) => {
          // Sparks run together into something.
          for (let i = 0; i < 12; i++) {
            const q = clamp01(t / WISPS_COME) ** 1.6;
            const a = hash(i * 3.7) * TAU + q * 7;
            const d = (34 + 14 * hash(i)) * (1 - q) + 3;
            c.fillStyle = css(BLUE[i % 3]);
            c.fillRect(Math.round(Math.cos(a) * d), Math.round(-26 + Math.sin(a) * d * 0.8), 2, 2);
          }
        });
    if (mv?.id === "meteor_rain") {
      if (t > 3 && t < METEOR_FIRST + METEOR_LIT)
        atFeet(s, u.pos, (c) => {
          // Leaves out of his book, round and round and up.
          for (let i = 0; i < 9; i++) {
            const q = ((t - 3) / 34 + i / 9) % 1;
            const a = q * 9 + i * 2.4;
            const d = 16 + 26 * q;
            const [x, y] = [Math.round(Math.cos(a) * d), Math.round(-44 - 62 * q + Math.sin(a) * d * 0.35)];
            const flat = Math.floor(t / 2 + i) % 3;
            c.globalAlpha = clamp01(6 * q) * clamp01(4 * (1 - q)) * clamp01((t - 3) / 5);
            c.fillStyle = "#3a2c1c";
            c.fillRect(x - 4, y - (flat ? 3 : 1), 8, flat ? 6 : 3);
            c.fillStyle = css(PAGE[flat]);
            c.fillRect(x - 3, y - (flat ? 2 : 0), 6, flat ? 4 : 1);
          }
          c.globalAlpha = 1;
        });
      for (const m of mv.marks!) {
        const p = (t - m.at + DROPS) / DROPS;
        if (p <= 0 || p >= 1) continue;
        atFeet(s, m.pos, (c) => rock(c, 96 * (1 - p), -10 - 370 * (1 - p), t));
      }
    }
  },
};
/** Dust of the stopped clock round somebody it has caught: it hangs where it was. */
export function frozen(c: Ctx, seed: number): void {
  for (let i = 0; i < 12; i++) {
    const a = hash(seed + i * 3.1) * TAU;
    const d = 15 + 17 * hash(seed + i * 5.7);
    c.fillStyle = css(BLUE[i % 3]);
    c.fillRect(Math.round(Math.cos(a) * d), Math.round(-26 + Math.sin(a) * d * 0.95), i % 3 ? 2 : 3, i % 3 ? 2 : 1);
  }
}
export function stopped(c: Ctx): void {
  ring(c, 19, BLUE[1], 0, 1, 2);
  for (let i = 0; i < 4; i++) {
    c.fillStyle = css(GOLD[0]);
    c.fillRect(Math.round(Math.cos((i / 4) * TAU) * 19) - 1, Math.round(Math.sin((i / 4) * TAU) * 19 * MARK_DEPTH) - 1, 3, 3);
  }
  c.fillStyle = css(BLUE[0]);
  c.fillRect(0, -11, 1, 11);
  c.fillRect(0, 0, 8, 1);
}
/** One of his pictures breaks: glass, and the leaves of a book. */
export function broken(c: Ctx, sec: number, seed: number): void {
  grit(c, sec * 1000, { at: 0, y: -34, n: 30, colors: [...BLUE.slice(0, 3), ...PAGE], vx: 100, vy: 90, g: 260, seed, spread: 16 });
  if (sec < 0.3) ring(c, 14 + 34 * ease(sec / 0.3), BLUE[1], 0.3 + 2 * sec, seed, 2);
}
