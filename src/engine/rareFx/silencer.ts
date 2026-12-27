// The Silencer's big moves: a red thread to whoever is next, a cloud nobody can see into,
// three shadows that stand up behind them, and a black knife.
import type { BossMove, Unit } from "@/types";
import { dir8Index, getMoveFrame, type PixelFrame } from "@/assets/imageSprites";
import { clump } from "@/engine/EntrancePixels";
import { HUSH_HITS, HUSH_THROWS, SHADES_STAB, SMOKE_BURSTS, SMOKE_R, SMOKE_SHOWN, THREAD_CUTS } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, closing, css, disc, dust, ease, grit, hash, inside, kept, MARK_DEPTH, offset, pixelLine, ring, roundMark, TAU, turn, type Ctx, type RareLook, type Rgb, type Scene, type Standing } from "./core";

const RED: Rgb[] = [[255, 190, 170], [255, 59, 48], [190, 24, 24], [74, 12, 16]];
const SHADE: Rgb[] = [[126, 116, 158], [70, 62, 98], [40, 35, 60], [20, 17, 32], [8, 7, 12]];
const SMOKE = ["", "#33313d", "#3f3d4b", "#4c4a5a", "#5b596b"];
const FOG: Rgb = [84, 80, 98];

const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);

/** His hands (px from his feet; the way he looks, in the order of the strips): the left one
 *  with the thread, picture by picture, and the right one as the knife leaves it. */
type Hands = readonly (readonly [number, number])[];
const SPINS: Hands = [[4, -41], [15, -44], [18, -50], [10, -56], [-4, -56], [-15, -54], [-18, -47], [-10, -43]];
const DRAWN: Hands = [[14, -54], [21, -60], [18, -68], [1, -72], [-14, -68], [-22, -62], [-16, -54], [-1, -51]];
const CROUCHED: Hands = [[4, -30], [23, -34], [28, -44], [17, -54], [-4, -56], [-23, -52], [-28, -41], [-17, -32]];
const THROWN: Hands = [[1, -24], [24, -34], [37, -47], [30, -60], [14, -68], [-20, -66], [-37, -49], [-28, -35]];
const FROM_BEHIND = [3, 4, 5];
const hand = (of: Hands, mv: BossMove): { x: number; y: number } => {
  const [x, y] = of[facing(mv)];
  return { x, y };
};
/** Where the thread leaves his hand (the same moments as its pictures below). */
const holds = (mv: BossMove): { x: number; y: number } => hand(mv.over || mv.t < 5 ? SPINS : mv.t < THREAD_CUTS - 6 ? DRAWN : CROUCHED, mv);
const spins = (mv: BossMove, t: number): boolean => mv.id === "red_thread" && t < THREAD_CUTS && !mv.over;
function thread(s: Scene, u: Unit, mv: BossMove, t: number): void {
  const prey = s.units.find((e) => e.uid === mv.wants);
  if (!prey) return;
  atFeet(s, u.pos, (c) => {
    const a = holds(mv);
    const to = offset(u.pos, prey.pos, s.ratio);
    const [there, p] = [clamp01((t - 4) / 5), t / THREAD_CUTS];
    const sag = 26 * (1 - ease(p * 1.3));
    const at = (v: number): [number, number] => [a.x + (to.x - a.x) * v, a.y + (to.y - 28 - a.y) * v + sag * Math.sin(v * Math.PI)];
    const pts = Array.from({ length: 17 }, (_, i) => at((there * i) / 16));
    c.fillStyle = "rgba(20,4,8,0.7)";
    pixelLine(c, pts.map(([x, y]) => [x - 1, y - 1]), p > 0.6 ? 5 : 4, true);
    c.fillStyle = css(RED[p > 0.75 ? 1 : 2]);
    pixelLine(c, pts, p > 0.6 ? 3 : 2, true);
    // Something runs along it, faster and faster.
    for (let i = 0; i < 3; i++) {
      const v = (t * (0.02 + 0.05 * p) + i / 3) % 1;
      if (v > there) continue;
      const [x, y] = at(v);
      c.fillStyle = css(RED[0]);
      c.fillRect(Math.round(x) - 1, Math.round(y) - 1, 3, 3);
    }
    const [x, y] = at(there);
    disc(c, x, y, 3, 3, css(RED[3]));
    disc(c, x, y, 2, 2, css(RED[1]));
  });
}

/** Somebody's shadow standing up: all of it dark, but for what glows red in it. */
const shades = kept((key: string) => {
  const [img, sx, cell] = frames.get(key)!;
  const cv = document.createElement("canvas");
  cv.width = cv.height = cell;
  const c = cv.getContext("2d", { willReadFrequently: true })!;
  c.drawImage(img, sx, 0, cell, cell, 0, 0, cell, cell);
  const px = c.getImageData(0, 0, cell, cell);
  const d = px.data;
  for (let i = 0; i < d.length; i += 4) {
    if (d[i + 3] < 40) continue;
    const l = (d[i] * 3 + d[i + 1] * 5 + d[i + 2] * 2) / 10;
    const ink = d[i] > 190 && d[i + 1] < 110 ? RED[1] : SHADE[l > 130 ? 1 : l > 70 ? 2 : l > 25 ? 3 : 4];
    [d[i], d[i + 1], d[i + 2]] = ink;
  }
  c.putImageData(px, 0, 0);
  return cv;
});
const frames = new Map<string, [HTMLImageElement, number, number]>();
function shadeOf(f: PixelFrame): HTMLCanvasElement {
  const key = `${f.img.src.length}:${f.img.src.slice(-40)}:${f.sx}`;
  if (!frames.has(key)) frames.set(key, [f.img, f.sx, f.cell]);
  return shades(key);
}

/** One stroke of a blade across somebody: thin at both ends, there and gone. */
function cut(c: Ctx, s: number, flip: number): void {
  const q = s / 0.24;
  if (q < 0 || q >= 1) return;
  const [from, to] = [clamp01(q * 1.6 - 0.6), clamp01(q * 4)];
  for (const [ink, wide] of [[css(RED[3]), 4.4], [css(RED[1]), 2.8], ["#fff0ea", 1.3]] as const) {
    c.fillStyle = ink;
    for (let v = from; v <= to; v += 0.02) {
      const w = Math.round(wide * Math.sin(v * Math.PI) * (1 - 0.6 * q));
      if (w < 1) continue;
      const [x, y] = [flip * (-23 + 46 * v), -46 + 36 * v - 7 * Math.sin(v * Math.PI)];
      c.fillRect(Math.round(x - w / 2), Math.round(y - w / 2), w, w);
    }
  }
}

/** How much of the cloud there is. */
const thick = (mv: BossMove, t: number): number => Math.min(ease((t - SMOKE_BURSTS) / 7), clamp01((mv.ticks - t) / 12));
const puffs = Array.from({ length: 58 }, (_, i) => {
  const a = hash(i * 3.7) * TAU;
  const d = Math.sqrt(hash(i * 5.9)) * 0.94;
  return { x: Math.cos(a) * d, y: Math.sin(a) * d * MARK_DEPTH, r: 9 + 3 * Math.floor(3 * hash(i * 7.1)), kind: i % 4, low: i % 5 < 3 };
});
function puff(c: Ctx, i: number, R: number, grown: number, clock: number, alpha: number): void {
  const p = puffs[i];
  // Each swells, drifts off and thins out, and another comes up where it was.
  const q = (clock / (1.7 + 0.9 * hash(i * 2.3)) + hash(i * 9.1)) % 1;
  const art = clump(p.r + 3 * Math.floor(q * 3), p.kind, SMOKE);
  const spread = 0.35 + 0.65 * grown;
  const [x, y] = [p.x * R * spread + 16 * (q - 0.5) * (i % 2 ? 1 : -1), p.y * R * spread - 11 * q];
  c.globalAlpha = alpha * clamp01(grown * 1.4) * Math.sin(q * Math.PI) ** 0.7;
  c.drawImage(art, Math.round(x - art.width / 2), Math.round(y - art.height / 2));
  c.globalAlpha = 1;
}

const WAYS = 32;
/** The black knife, its point in the middle of the picture, flying `i` of 32 ways round. */
const knives = kept((i: number) => {
  const cv = document.createElement("canvas");
  cv.width = cv.height = 64;
  const c = cv.getContext("2d")!;
  c.translate(32, 32);
  const a = (i / WAYS) * TAU;
  const [ux, uy] = [Math.cos(a), Math.sin(a)];
  // Along it from the point, and how wide it is there: blade, guard, grip, pommel.
  const wide = (d: number): number => (d < 5 ? 0.5 + d * 0.42 : d < 17 ? 2.6 : d < 19 ? 4.4 : d < 26 ? 1.5 : 2.4);
  const ink = (d: number, v: number): string => (d < 17 ? css(v < -0.6 ? SHADE[0] : v < 0.6 ? SHADE[1] : SHADE[3]) : d < 19 ? css(RED[2]) : d < 26 ? css(Math.floor(d) % 3 ? SHADE[3] : RED[3]) : css(RED[2]));
  for (const rim of [1.2, 0])
    for (let d = -rim; d <= 28 + rim; d += 0.4)
      for (let v = -wide(d) - rim; v <= wide(d) + rim; v += 0.4) {
        c.fillStyle = rim ? "#07060b" : ink(d, v);
        c.fillRect(Math.round(-ux * d - uy * v), Math.round(-uy * d + ux * v), 1, 1);
      }
  return cv;
});

/** Nobody sees him in there. */
export const inSmoke = (mv: BossMove): boolean => mv.id === "smoke_bomb" && !!mv.untouchable;

export const silencerLook: RareLook = {
  clip(mv) {
    const { id, t, over, hitAt } = mv;
    if (id === "red_thread") {
      if (over) return ["thread", 0];
      if (t < THREAD_CUTS) return ["thread", t < 5 ? 0 : t < THREAD_CUTS - 6 ? turn(t, 7, 1, 2) : 3];
      const s = t - THREAD_CUTS;
      return ["stab", s < 8 ? 1 : s < 13 ? 2 : 3];
    }
    if (id === "smoke_bomb") {
      if (hitAt !== undefined) return ["stab", t - hitAt < 6 ? 1 : 2];
      return ["smoke", t < 4 ? 0 : t < SMOKE_BURSTS - 3 ? 1 : t < SMOKE_BURSTS ? 2 : 3];
    }
    if (id === "shadow_doubles") return ["doubles", t < 4 ? 0 : t < SHADES_STAB - 1 ? turn(t, 4, 1, 2) : 3];
    return ["hush", t < 5 ? 0 : t < HUSH_THROWS - 1 ? 1 : t < HUSH_HITS ? 2 : 3];
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("cuts", mv?.id === "red_thread" && mv.hitAt !== undefined, () => {
      const prey = on.units.find((e) => e.uid === mv!.wants);
      const from = mv!.caught!;
      const to = offset(from, u.pos, ratio);
      on.leave(from, 0.45, {
        over: (c, s) => {
          // He has gone down the thread faster than anybody saw.
          const [a, b] = [clamp01(s / 0.3), clamp01(s / 0.07)];
          if (a >= 1) return;
          for (const [w, ink] of [[7, SHADE[4]], [4, SHADE[2]], [1, RED[1]]] as const) {
            c.fillStyle = css(ink);
            pixelLine(c, [[to.x * a - w / 2, to.y * a - 34 - w / 2], [to.x * b - w / 2, to.y * b - 34 - w / 2]], w, true);
          }
        },
      });
      if (prey) on.leave(prey.pos, 0.7, { over: (c, s) => { cut(c, s, 1); cut(c, s - 0.06, -1); grit(c, s * 1000, { at: 0, y: -28, n: 22, colors: RED.slice(0, 3), vx: 110, vy: 90, seed, spread: 6 }); } });
      on.shake(7);
    });
    on.once("snaps", mv?.id === "red_thread" && mv.over?.how === "hurt", () => {
      const prey = on.units.find((e) => e.uid === mv!.wants);
      if (!prey) return;
      const [a, to] = [holds(mv!), offset(u.pos, prey.pos, ratio)];
      on.leave(u.pos, 0.8, {
        over: (c, s, f) => {
          // In two, and down.
          c.globalAlpha = f;
          c.fillStyle = css(RED[1]);
          for (const half of [0, 1]) {
            const pts = Array.from({ length: 9 }, (_, i) => {
              const v = half ? 0.52 + (0.48 * i) / 8 : (0.48 * i) / 8;
              const loose = half ? 1 - (v - 0.52) / 0.48 : v / 0.48;
              return [a.x + (to.x - a.x) * v + (half ? 1 : -1) * 34 * s * loose, Math.min(a.y + (to.y - 26 - a.y) * v + 210 * s * s * loose, to.y * v)] as [number, number];
            });
            pixelLine(c, pts, 1, true);
          }
          c.globalAlpha = 1;
        },
      });
    });
    on.once("bursts", mv?.id === "smoke_bomb" && mv.t >= SMOKE_BURSTS, () => {
      on.leave(mv!.from, 0.6, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 12, r: 46, color: FOG, life: 600, seed }) });
      on.shake(3);
    });
    const hit = mv?.id === "smoke_bomb" && mv.hitAt !== undefined && mv.t < mv.hitAt + SMOKE_SHOWN ? mv.struck!.length : 0;
    for (let i = 1; i <= 3; i++)
      on.once(`out${i}`, hit === i, () => {
        const at = mv!.aim;
        on.leave(at, 0.6, { over: (c, s) => { cut(c, s, i % 2 ? 1 : -1); grit(c, s * 1000, { at: 0, y: -28, n: 14, colors: RED.slice(0, 3), vx: 90, vy: 80, seed: seed + i, spread: 6 }); } });
        on.leave(u.pos, 0.6, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 8, r: 26, color: FOG, seed: seed + i }) });
        on.shake(3);
      });
    on.once("stab", mv?.id === "shadow_doubles" && mv.t >= SHADES_STAB, () => {
      mv!.marks!.forEach((m, i) => on.leave(m.pos, 0.6, { over: (c, s) => { cut(c, s, i % 2 ? 1 : -1); grit(c, s * 1000, { at: 0, y: -28, n: 12, colors: [RED[1], RED[2], SHADE[1]], vx: 90, vy: 80, seed: seed + i, spread: 6 }); } }));
      on.shake(5);
    });
    on.once("hushed", mv?.id === "hush" && mv.t >= HUSH_HITS, () => {
      on.leave(mv!.aim, 0.9, {
        over: (c, s) => {
          grit(c, s * 1000, { at: 0, y: -34, n: 14, colors: SHADE.slice(0, 4), vx: 80, vy: 70, seed, spread: 5 });
          if (s < 0.4) ring(c, 34 - 18 * ease(s / 0.4), SHADE[0], 0.2 + s, seed, 2);
        },
      });
      on.shake(3);
    });
  },

  ground(s, _u, mv, t, marks) {
    for (const m of marks) atFeet(s, m.pos, (c) => roundMark(c, m, s, "150,30,40"));
    if (!mv) return;
    if ((mv.id === "red_thread" && t < THREAD_CUTS && !mv.over) || (mv.id === "hush" && t < HUSH_HITS)) {
      const prey = s.units.find((e) => e.uid === mv.wants);
      if (prey && prey.state !== "dead") atFeet(s, prey.pos, (c) => closing(c, t / (mv.id === "hush" ? HUSH_HITS : THREAD_CUTS), clamp01(t / 3)));
    }
    if (mv.id === "smoke_bomb" && t >= SMOKE_BURSTS && mv.caught) {
      const see = inside(s, mv.caught);
      atFeet(s, mv.caught, (c) => {
        const [R, g] = [SMOKE_R * s.ratio, thick(mv, t)];
        disc(c, 0, 0, R * g, R * g * MARK_DEPTH, `rgba(${SHADE[3]},${(0.42 * g).toFixed(2)})`);
        puffs.forEach((p, i) => p.low && see(p.x * R, p.y * R) && puff(c, i, R, g, s.clock, 0.85));
      });
    }
  },

  standing(s, u, mv, t) {
    if (!mv) return [];
    // His back to us: the thread runs on the far side of him.
    if (spins(mv, t) && FROM_BEHIND.includes(facing(mv))) return [{ y: u.pos.y - 0.4, draw: () => thread(s, u, mv, t) }];
    if (mv.id === "smoke_bomb" && t >= SMOKE_BURSTS && mv.caught) {
      const mid = mv.caught;
      const [R, g] = [SMOKE_R * s.ratio, thick(mv, t)];
      const see = inside(s, mid);
      const out: Standing[] = puffs.flatMap((p, i) => (p.low || !see(p.x * R, p.y * R) ? [] : [{ y: mid.y + (p.y * R * g) / s.ratio, draw: () => atFeet(s, mid, (c) => puff(c, i, R, g, s.clock, 0.6)) }]));
      // All there is of him: two red eyes.
      if (mv.untouchable) out.push({ y: u.pos.y + 40, draw: () => atFeet(s, mid, (c) => {
        // (Never over the top of the cloud, or past its edge.)
        const at = offset(mid, u.pos, s.ratio);
        const out = Math.max(1, Math.hypot(at.x, (at.y - 57) / MARK_DEPTH) / (0.78 * R));
        c.translate(Math.round(at.x / out), Math.round((at.y - 57) / out));
        eyes(c, clamp01((t - SMOKE_BURSTS - 6) / 6) * g);
      }) });
      return out;
    }
    if (mv.id !== "shadow_doubles" || t < 6) return [];
    const rise = ease((t - 6) / 9);
    const gone = clamp01((t - SHADES_STAB - 5) / 5);
    return mv.spots!.flatMap((p, i) => {
      const m = mv.marks![i];
      const f = getMoveFrame("silencer", dir8Index(m.pos.x - p.x, m.pos.y - p.y), "stab", t < SHADES_STAB ? 0 : 1);
      return [{ y: p.y, draw: () => atFeet(s, p, (c) => {
        disc(c, 0, 1, 20 * rise, 8 * rise, `rgba(${SHADE[4]},${(0.8 * (1 - gone)).toFixed(2)})`);
        if (!f) return;
        const h = Math.max(1, Math.round((f.ay + 4) * rise));
        c.globalAlpha = 0.9 * (1 - gone);
        c.drawImage(shadeOf(f), 0, 0, f.cell, h, -f.ax, 4 - h, f.cell, h);
        c.globalAlpha = 1;
      }) }];
    });
  },

  over(s, u, mv, t) {
    if (mv && spins(mv, t) && !FROM_BEHIND.includes(facing(mv))) thread(s, u, mv, t);
    if (mv?.id === "hush" && t >= HUSH_THROWS && t < HUSH_HITS)
      atFeet(s, u.pos, (c) => {
        const q = (t - HUSH_THROWS) / (HUSH_HITS - HUSH_THROWS);
        const a = hand(THROWN, mv);
        const to = offset(u.pos, mv.aim, s.ratio);
        const [dx, dy] = [to.x - a.x, to.y - 30 - a.y];
        const L = Math.max(1, Math.hypot(dx, dy));
        const back = Math.min(70, L * q);
        for (const [w, ink] of [[4, SHADE[4]], [2, SHADE[1]]] as const)
          for (let i = 0; i < back; i += 3) {
            c.globalAlpha = 0.75 * (1 - i / back);
            c.fillStyle = css(ink);
            c.fillRect(Math.round(a.x + dx * q - (dx / L) * (20 + i) - w / 2), Math.round(a.y + dy * q - (dy / L) * (20 + i) - w / 2), w, w);
          }
        c.globalAlpha = 1;
        const way = ((Math.round((Math.atan2(dy, dx) / TAU) * WAYS) % WAYS) + WAYS) % WAYS;
        c.drawImage(knives(way), Math.round(a.x + dx * q) - 32, Math.round(a.y + dy * q) - 32);
      });
  },
};
/** Two red eyes, round the origin. */
function eyes(c: Ctx, alpha: number): void {
  c.globalAlpha = alpha;
  c.fillStyle = css(SHADE[4]);
  c.fillRect(-7, -1, 14, 5);
  c.fillStyle = css(RED[1]);
  c.fillRect(-5, 0, 3, 3);
  c.fillRect(3, 0, 3, 3);
  c.fillStyle = css(RED[0]);
  c.fillRect(-4, 0, 1, 1);
  c.fillRect(4, 0, 1, 1);
  c.globalAlpha = 1;
}
