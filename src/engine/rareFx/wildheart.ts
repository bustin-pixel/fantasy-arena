// The Wildheart's big moves: golden light at every beat of its bare heart; a wall of
// thorns that rolls down the room, with one way through; roots that drink from two of them.
import type { BossMove, Unit } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { CLUMP_FOOT, CLUMP_W, clumpArt, drawTie } from "@/engine/TreantFx";
import { HEART_BEAT, HEART_OPENS, HEART_TICKS, SAP_EVERY, SAP_TAKES, WAVE_GOES, WAVE_ROLLS, WAVE_TOP } from "@/engine/kits/rares/beats";
import { waveAt } from "@/engine/kits/rares/wildheart";
import { FIELD_HEIGHT } from "@/utils/constants";
import { atFeet, clamp01, css, disc, dust, ease, FEET, FLOOR_DUST, grit, hash, inPixels, mending, offset, pixelLine, RED, ring, seedOf, TAU, turn, type Ctx, type RareLook, type Rgb, type Scene, type Standing } from "./core";

const SUN: Rgb[] = [[255, 246, 206], [250, 204, 21], [217, 138, 26], [133, 97, 31]];
const LEAF: Rgb[] = [[143, 174, 82], [94, 128, 52], [58, 84, 40]];
const EARTH: Rgb[] = [[90, 68, 50], [128, 108, 84], [60, 46, 36]];
const GOLDEN = ["#7a4a10", "#f7b733", "#fff2b8"] as const;
/** Where its bared heart hangs in each of the eight views (px from its feet)… */
const HEART: readonly (readonly [number, number])[] = [[0, -54], [9, -57], [13, -63], [9, -65], [0, -63], [-9, -63], [-13, -63], [-9, -58]];
/** …and where its arms go into the floor. */
const ARMS: readonly (readonly [readonly [number, number], readonly [number, number]])[] = [
  [[-19, 0], [19, 0]], [[0, 1], [27, -12]], [[19, -4], [19, -23]], [[27, -11], [0, -24]], [[19, -18], [-19, -18]], [[-1, -23], [-27, -10]], [[-19, -23], [-19, -4]], [[-27, -14], [0, 0]],
];
const viewOf = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const fromBehind = (view: number): boolean => view > 2 && view < 6;
/** Broken earth where an arm has gone in: over the arm's end, in front of it. */
function burrow(c: Ctx, mv: BossMove, alpha: number): void {
  c.globalAlpha = alpha;
  for (const [i, [x, y]] of ARMS[viewOf(mv)].entries()) {
    disc(c, x, y + 1, 9, 4, css(EARTH[2]));
    for (let k = 0; k < 11; k++) {
      const a = (k / 11) * TAU + 0.3 * hash(k + i * 13);
      c.fillStyle = css(EARTH[k % 3 === 0 ? 1 : 0]);
      const s = 2 + Math.round(2 * hash(k * 3.1 + i));
      c.fillRect(Math.round(x + Math.cos(a) * 9 - s / 2), Math.round(y + 1 + Math.sin(a) * 4 - s / 2), s, s);
    }
  }
  c.globalAlpha = 1;
}

/** The floor of the room, in the field's measure: the thorns go from wall to wall. */
const wide = (s: Scene): readonly [number, number] => [Math.min(0, s.room.x0), Math.max(480, s.room.x1)];

/** Red wherever they will roll; the way through stays clear, with leaves that point there. */
function drawWarning(s: Scene, mv: BossMove, t: number): void {
  const { but } = mv.mark!;
  const [x0, x1] = wide(s);
  const from = t <= WAVE_GOES ? WAVE_TOP : waveAt(t);
  if (from >= FIELD_HEIGHT) return;
  const p = clamp01(t / WAVE_GOES);
  inPixels(s.ctx, { x: but!.x0, y: from + FEET }, s.k, (c) => {
    const H = Math.round((FIELD_HEIGHT + 60 - from) * s.ratio);
    const gap = Math.round((but!.x1 - but!.x0) * s.ratio);
    const [L, R] = [Math.round((x0 - but!.x0) * s.ratio), Math.round((x1 - but!.x0) * s.ratio)];
    c.globalAlpha = clamp01(t / 4);
    for (const [a, b] of [[L, 0], [gap, R]] as const) {
      c.fillStyle = `rgba(${RED},0.12)`;
      c.fillRect(a, 0, b - a, H);
      c.fillStyle = `rgba(${RED},0.16)`;
      c.fillRect(a, 0, b - a, Math.round(H * p));
    }
    for (const x of [0, gap]) {
      c.fillStyle = "rgba(28,8,8,0.7)";
      c.fillRect(x - 2, 0, 4, H);
      c.fillStyle = css(RED);
      c.fillRect(x - 1, 0, 2, H);
    }
    // Here!
    const n = 5;
    for (let i = 0; i < n; i++) {
      const y = Math.round(((i + 0.5) / n) * H);
      const on = (Math.floor(t / 4) - i + 50) % n === 0;
      c.fillStyle = css(LEAF[on ? 0 : 2]);
      for (let j = 0; j < 7; j++) {
        c.fillRect(gap / 2 - 13 + j * 2, y - j, 3, 3);
        c.fillRect(gap / 2 + 11 - j * 2, y - j, 3, 3);
      }
    }
    c.globalAlpha = 1;
  });
}

/** One row of them, at `y` in the room; over and over as they roll. */
function hedge(s: Scene, mv: BossMove, t: number, late: number): Standing {
  const { but } = mv.mark!;
  const y = t < WAVE_GOES ? WAVE_TOP : waveAt(t);
  return {
    y: y - late * 14,
    draw: () => {
      const [x0, x1] = wide(s);
      const up = clamp01((t - 6 - late * 5) / (WAVE_GOES - 14));
      if (up <= 0) return;
      const gone = clamp01((t - WAVE_GOES - WAVE_ROLLS + 2) / 4);
      inPixels(s.ctx, { x: but!.x0, y: y - late * 14 + FEET }, s.k, (c) => {
        const gap = (but!.x1 - but!.x0) * s.ratio;
        const [L, R] = [(x0 - but!.x0) * s.ratio, (x1 - but!.x0) * s.ratio];
        const size = up < 0.4 ? 0 : up < 0.75 ? 1 : 2;
        const rolls = Math.max(0, t - WAVE_GOES);
        const every = 30;
        c.globalAlpha = 1 - gone;
        const put = (x: number, i: number) => {
          // Rolling: each hops in its turn, and is another one each time it is down.
          const beat = rolls / 5 + hash(i * 2.3 + late) * 2;
          const hop = rolls > 0 ? Math.round(9 * Math.abs(Math.sin(beat * Math.PI))) : 0;
          const kind = (i * 3 + (late ? 2 : 0) + Math.floor(beat)) % 7;
          c.drawImage(clumpArt((kind + 7) % 7, size), Math.round(x) - CLUMP_W / 2, Math.round(-CLUMP_FOOT - hop + 6 * hash(i * 5.1)));
        };
        for (let x = -22, i = 1; x > L - 20; x -= every, i++) put(x - late * 9, i);
        for (let x = gap + 22, i = 40; x < R + 20; x += every, i++) put(x + late * 9, i);
        c.globalAlpha = 1;
      });
    },
  };
}

function drain(c: Ctx, e: Unit, t: number): void {
  // Fast to the floor, by the feet.
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * TAU + seedOf(e.uid);
    const pts = Array.from({ length: 9 }, (_, j) => {
      const u = j / 8;
      return [Math.cos(a + u * 1.9) * (22 - 13 * u) - 1, Math.sin(a + u * 1.9) * (22 - 13 * u) * 0.5 - 15 * u] as [number, number];
    });
    c.fillStyle = "#1c1108";
    pixelLine(c, pts.map(([x, y]) => [x - 1, y - 1]), 4, true);
    c.fillStyle = "#5f4a30";
    pixelLine(c, pts, 2, true);
    const q = 8 - (Math.floor(t / 2 + i * 2) % 9);
    c.fillStyle = GOLDEN[1];
    c.fillRect(Math.round(pts[q][0]), Math.round(pts[q][1]), 2, 2);
  }
}

export const wildheartLook: RareLook = {
  clip(mv) {
    const { id, t, over } = mv;
    if (id === "open_heart") return ["heart", t < 4 ? 0 : t < HEART_OPENS ? 1 : t < HEART_TICKS - 6 ? 2 + (Math.floor(((t - HEART_OPENS) % HEART_BEAT) / 3.4) % 3) : 5];
    if (id === "bramble_wave") return ["raise", t < 5 ? 0 : t < WAVE_GOES - 1 ? turn(t, 5, 1, 2) : t < WAVE_GOES + 8 ? 3 : 4];
    return ["sap", over ? 4 : t < 5 ? 0 : turn(t, 4, 1, 3)];
  },

  watch(u, mv, on) {
    const { seed } = on;
    const beat = mv?.id === "open_heart" && mv.hitAt !== undefined ? mv.hitAt : -1;
    for (const k of [0, 1])
      on.once(`beat${k}`, beat >= 0 && mv!.t < beat + 4 && ((beat - HEART_OPENS) / HEART_BEAT) % 2 === k, () =>
        on.leave(u.pos, 0.8, {
        ground: (c, s) => s < 0.6 && ring(c, 22 + 62 * ease(s / 0.6), SUN[1], 0.15 + 0.8 * (s / 0.6), seed, 2),
        over: (c, s) => mending(c, s, seed + beat, 90, 62, css(SUN[1]), 10),
      })
    );
    on.once("goes", mv?.id === "bramble_wave" && mv.t >= WAVE_GOES, () => on.shake(6));
    on.once("rolls", mv?.id === "bramble_wave" && mv.t >= WAVE_GOES + 14, () => on.shake(3));
    for (const e of on.units)
      on.once(`hit${e.uid}`, mv?.id === "bramble_wave" && !!mv.struck?.includes(e.uid) && e.state !== "dead" && Math.abs(e.pos.y - waveAt(mv.t)) < 40, () =>
        on.leave(e.pos, 0.8, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -18, n: 14, colors: [...LEAF, EARTH[1]], vx: 90, vy: 90, seed: seed + e.pos.x, spread: 14 }) })
      );
    on.once("takes", mv?.id === "sapping_roots" && mv.t >= SAP_TAKES, () => {
      for (const e of on.units)
        if (mv!.ties!.includes(e.uid)) on.leave(e.pos, 0.7, { over: (c, s) => { dust(c, s * 1000, { at: 0, n: 7, r: 26, color: FLOOR_DUST, seed }); grit(c, s * 1000, { at: 0, n: 12, colors: EARTH, vx: 60, vy: 90, seed }); } });
      on.shake(3);
    });
    for (const e of on.units)
      on.ends(`has${e.uid}`, mv?.id === "sapping_roots" && !mv.over && mv.t >= SAP_TAKES && mv.ties!.includes(e.uid), () => {
        if (!e.thrown?.leap) return;
        const from = e.thrown.from;
        const to = offset(from, u.pos, on.ratio);
        on.leave(from, 0.6, {
          ground: (c, s) => s < 0.4 && drawTie(c, to, seedOf(e.uid) % 97, 1 - ease(s / 0.4), false, 0, GOLDEN),
          over: (c, s) => grit(c, s * 1000, { at: 0, n: 14, colors: [...LEAF, EARTH[1]], vx: 70, vy: 90, seed }),
        });
      });
  },

  ground(s, u, mv, t) {
    if (mv?.id === "open_heart" && t > HEART_OPENS - 2)
      atFeet(s, u.pos, (c) => {
        const b = 0.5 + 0.5 * Math.cos(((t - HEART_OPENS) / HEART_BEAT) * TAU);
        const w = Math.round(4 * b);
        disc(c, 0, 0, 54 + w, 25 + w / 2, `rgba(${SUN[1]},0.13)`);
        disc(c, 0, 0, 38 + w, 17 + w / 2, `rgba(${SUN[1]},0.17)`);
      });
    if (mv?.id === "bramble_wave") drawWarning(s, mv, t);
    if (mv?.id === "sapping_roots")
      for (const uid of mv.ties!) {
        const e = s.units.find((o) => o.uid === uid);
        if (!e || e.state === "dead") continue;
        const there = mv.over ? 1 - clamp01((t - mv.over.t) / 7) : clamp01(t / SAP_TAKES);
        // (`drawTie` runs from its end to where it starts: from the prey to him.)
        atFeet(s, e.pos, (c) => {
          if (t < SAP_TAKES) disc(c, 0, 0, 22, 14, `rgba(${RED},${(0.2 * clamp01(t / 4)).toFixed(2)})`), ring(c, 22, RED, 0.15, 3, 2);
          drawTie(c, offset(e.pos, { x: u.pos.x, y: u.pos.y }, s.ratio), seedOf(uid) % 97, there, t >= SAP_TAKES && !mv.over, s.clock, GOLDEN);
        });
      }
  },

  standing(s, _u, mv, t) {
    if (mv?.id === "bramble_wave") return [hedge(s, mv, t, 1), hedge(s, mv, t, 0)];
    if (mv?.id !== "sapping_roots" || t < SAP_TAKES || mv.over) return [];
    return mv.ties!.flatMap((uid) => {
      const e = s.units.find((o) => o.uid === uid);
      return e && e.state !== "dead" ? [{ y: e.pos.y + 0.5, draw: () => atFeet(s, e.pos, (c) => drain(c, e, t)) }] : [];
    });
  },

  over(s, u, mv, t) {
    if (mv?.id === "open_heart" && t > HEART_OPENS - 3 && t < HEART_TICKS - 5)
      atFeet(s, u.pos, (c) => {
        // Rays out of its chest, longer at every beat; motes drift in to it.
        const b = ((t - HEART_OPENS + HEART_BEAT) % HEART_BEAT) / HEART_BEAT;
        const far = 25 + 20 * (1 - ease(b));
        const [hx, hy] = HEART[viewOf(mv)];
        const hid = fromBehind(viewOf(mv));
        for (let i = 0; i < (hid ? 0 : 14); i++) {
          const a = (i / 14) * TAU + 0.13;
          const [ux, uy] = [Math.cos(a), Math.sin(a)];
          const L = far * (i % 2 ? 0.7 : 1);
          c.fillStyle = css(SUN[i % 2 ? 2 : 1]);
          pixelLine(c, [[hx + ux * 19, hy + uy * 19], [hx + ux * L, hy + uy * L]].map(([x, y]) => [x - 1, y - 1] as [number, number]), 2, true);
        }
        for (let i = 0; i < 10; i++) {
          const q = (t / 20 / 1.1 + hash(i * 3.3)) % 1;
          const a = hash(i * 7.7) * TAU;
          const d = 74 * (1 - ease(q)) + (hid ? 26 : 8);
          c.globalAlpha = Math.sin(q * Math.PI);
          c.fillStyle = css(SUN[i % 2]);
          c.fillRect(Math.round(hx + Math.cos(a) * d), Math.round(hy + Math.sin(a) * d * 0.9), 2, 2);
        }
        c.globalAlpha = 1;
      });
    if ((mv?.id === "bramble_wave" && t >= 5 && t < WAVE_GOES + 2) || (mv?.id === "sapping_roots" && t >= 4 && !mv.over))
      atFeet(s, u.pos, (c) => burrow(c, mv, clamp01((t - 3) / 3)));
    if (mv?.id === "sapping_roots" && mv.hitAt !== undefined && t < mv.hitAt + SAP_EVERY - 2 && !mv.over)
      atFeet(s, u.pos, (c) => mending(c, (t - mv.hitAt!) / 20, mv.hitAt!, 80, 54, css(SUN[1]), 5));
  },
};
