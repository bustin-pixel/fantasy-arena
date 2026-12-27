// The Apex Beast's big moves: claws you can see go through the air, a floor that breaks
// open under it, and embers off its back while it rages.
import type { PixelFrame } from "@/assets/imageSprites";
import { repainted } from "@/engine/RuneFx";
import { cry } from "@/engine/EntranceWilds";
import { QUAKE_SLAMS, RAGE_ROARS, SWIPE_AT, SWIPE_HALF, SWIPE_R } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, cracks, crash, danger, disc, drawCracks, ease, grit, hash, MARK_DEPTH, pixelLine, ring, roundMark, slice, steps, TICK, turn, type Ctx, type RareLook, type Rgb } from "./core";

const BLOOD: Rgb[] = [[255, 226, 180], [255, 122, 60], [226, 42, 26], [128, 16, 18]];
const CHIPS: Rgb[] = [[118, 82, 46], [87, 58, 33], [161, 144, 122]];

/** Four claws on their way round: from `a` to `b` of the way, `out` px over the floor. */
function claws(c: Ctx, R: number, way: number, half: number, flip: boolean, from: number, to: number, out: number, ink: string, w: number): void {
  if (to <= from) return;
  c.fillStyle = ink;
  for (const far of [0.46, 0.63, 0.8, 0.97]) {
    const pts = Array.from({ length: 13 }, (_, i) => {
      const u = from + ((to - from) * i) / 12;
      const a = way + (flip ? -1 : 1) * half * (2 * u - 1);
      const r = R * (far - 0.05 * Math.sin(u * Math.PI));
      return [Math.cos(a) * r - w / 2, Math.sin(a) * r * MARK_DEPTH - out - w / 2] as [number, number];
    });
    pixelLine(c, pts, w, true);
  }
}
/** Both paws at once: they come down ahead of it, and out. */
function rakes(c: Ctx, R: number, way: number, half: number, from: number, to: number, out: number, ink: string, w: number): void {
  if (to <= from) return;
  c.fillStyle = ink;
  for (const u of [-0.82, -0.55, -0.28, 0.28, 0.55, 0.82]) {
    const a = way + half * u;
    const at = (d: number): [number, number] => [Math.cos(a) * R * d - w / 2, Math.sin(a) * R * d * MARK_DEPTH - out * (1 - d) - w / 2];
    pixelLine(c, [at(0.3 + 0.68 * from), at(0.3 + 0.68 * to)], w, true);
  }
}

/** His fur and his eyes in his rage: the moves are drawn once, as he is without it. */
const RAGING: Readonly<Record<string, Rgb>> = {
  "118,82,46": [111, 67, 39], "87,58,33": [82, 45, 27], "58,38,22": [54, 29, 19], "38,24,14": [35, 19, 13], "61,42,29": [56, 32, 22],
  "255,180,58": [255, 59, 48], "255,224,138": [255, 170, 150], "208,106,28": [190, 24, 24], "138,61,20": [110, 14, 18],
};
export const inRage = (f: PixelFrame): PixelFrame => repainted(f, RAGING);

export const apexLook: RareLook = {
  clip({ id, t, ticks }) {
    if (id === "blood_rage") return ["rage", t < 4 ? 0 : t < RAGE_ROARS - 5 ? 1 : t < ticks - 5 ? turn(t, 3, 2, 2) : 4];
    if (id === "quake") return ["slam", t < 5 ? 0 : t < 10 ? 1 : t < QUAKE_SLAMS - 1 ? turn(t, 4, 2, 2) : t < QUAKE_SLAMS + 5 ? 4 : t < ticks - 4 ? 5 : 6];
    const [a, b, c] = SWIPE_AT;
    return ["swipes", t < a - 1 ? 0 : t < a + 5 ? 1 : t < b - 1 ? 2 : t < b + 5 ? 3 : t < c - 1 ? 4 : 5];
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("roars", mv?.id === "blood_rage" && mv.t >= RAGE_ROARS, () => {
      on.shake(5);
      on.leave(u.pos, 0.8, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -40, n: 30, colors: BLOOD, vx: 120, vy: 130, seed, spread: 34 }) });
    });
    on.once("slams", mv?.id === "quake" && mv.t >= QUAKE_SLAMS, () => crash(on, mv!.mark!.pos, mv!.mark!.r, { stones: 34, shake: 9, lasts: 4 }));
    SWIPE_AT.forEach((at, i) =>
      on.once(`swipe${i}`, mv?.id === "three_swipes" && mv.t >= at, () => {
        const m = mv!.marks![i];
        const { way, half } = m.arc!;
        const R = m.r * ratio;
        const draw = (c: Ctx, from: number, to: number, out: number, ink: string, w: number) => (i === 2 ? rakes(c, R, way, half, from, to, out, ink, w) : claws(c, R, way, half, i === 1, from, to, out, ink, w));
        on.leave(m.pos, 1.9, {
          // What they leave in the floor.
          ground: (c, s, f) => {
            c.globalAlpha = 0.75 * f;
            draw(c, 0, clamp01(s / 0.1), 0, "#0c0809", 2);
            c.globalAlpha = 1;
          },
          over: (c, s) => {
            const [from, to] = [clamp01((s - 0.09) / 0.13), clamp01(s / 0.12)];
            draw(c, from, to, 17, "#4a0d10", 5);
            draw(c, from, to, 17, "#ff7a3c", 3);
            draw(c, from + (to - from) * 0.35, to, 17, "#fff4e0", 1);
            const mid = R * 0.7;
            grit(c, s * 1000, { at: 60, x: Math.cos(way) * mid, y: Math.sin(way) * mid * MARK_DEPTH, n: 14, colors: CHIPS, vx: 70, vy: 80, seed: seed + i, spread: 34 });
          },
        });
        on.shake(i === 2 ? 5 : 3);
      })
    );
  },

  ground(s, u, mv, t, marks) {
    if (u.rare?.rage && u.state !== "dead")
      atFeet(s, u.pos, (c) => {
        disc(c, 0, 0, 40, 19, `rgba(${BLOOD[2]},0.14)`);
        disc(c, 0, 0, 30, 13, `rgba(${BLOOD[2]},0.18)`);
      });
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        if (m.kind === "quake") {
          const p = roundMark(c, m, s, "214,62,34");
          // The floor already gives.
          drawCracks(c, cracks(m.pos.x + m.pos.y), m.r * s.ratio, steps(p * 0.7, 8), 0.7 * clamp01(p * 3));
          return;
        }
        const i = mv!.marks!.findIndex((o) => o.arc!.way === m.arc!.way);
        const p = clamp01((m.t + s.frac) / m.at);
        const R = SWIPE_R[i] * s.ratio;
        danger(c, slice(R, m.arc!.way, SWIPE_HALF[i]), [R * MARK_DEPTH, R * MARK_DEPTH], p, clamp01((m.t + s.frac) / 3), "214,62,34");
      });
  },

  over(s, u, mv, t) {
    if (mv?.id === "blood_rage") atFeet(s, u.pos, (c) => cry(c, t * TICK, (RAGE_ROARS - 4) * TICK, 860, -62, 92, BLOOD[2]));
    if (!u.rare?.rage || u.state === "dead") return;
    // Embers off its back, and a ring that beats like a heart.
    atFeet(s, u.pos, (c) => {
      const beat = (s.clock * 2.2) % 1;
      if (beat < 0.5) ring(c, 24 + 22 * ease(beat * 2), BLOOD[2], 0.35 + beat, 3, 1);
      for (let i = 0; i < 12; i++) {
        const q = (s.clock / 0.9 + hash(i * 3.1)) % 1;
        const n = Math.floor(s.clock / 0.9 + hash(i * 3.1));
        const x = (hash(i * 5.7 + n) - 0.5) * 66 + 5 * Math.sin(q * 6 + i);
        c.globalAlpha = clamp01(5 * q) * clamp01(3 * (1 - q));
        c.fillStyle = `rgb(${BLOOD[q < 0.3 ? 0 : q < 0.65 ? 1 : 2]})`;
        const w = q < 0.5 ? 3 : 2;
        c.fillRect(Math.round(x), Math.round(-26 - 34 * hash(i * 7.3 + n) - 40 * q), w, w);
      }
      c.globalAlpha = 1;
    });
  },
};
