// The Penitent's big moves: feathers of ash that stick in the floor and come back, chains
// from his wrists, a prayer over the fallen, and his own fall.
import type { BossMove, Unit } from "@/types";
import { dir8Index, getMoveFrame } from "@/assets/imageSprites";
import { cry } from "@/engine/EntranceWilds";
import { CHAINS_CATCH, CRY_HEARD, FALL_GONE, FALL_LANDS, FALL_RISES, FEATHERS, FEATHERS_FLY, FEATHERS_HOME, RITES_HEARD } from "@/engine/kits/rares/beats";
import { featherAt } from "@/engine/kits/rares/penitent";
import { atFeet, chain, clamp01, closing, crash, css, disc, dust, ease, FLOOR_DUST, grit, hash, kept, laneMark, links, MARK_DEPTH, offset, pixelLine, ring, roundMark, TAU, TICK, timeRing, turn, type Ctx, type RareLook, type Rgb, type Scene } from "./core";

const ASH: Rgb[] = [[244, 238, 226], [207, 198, 184], [125, 116, 104], [58, 45, 42], [18, 13, 13]];
const EMBER: Rgb[] = [[255, 222, 150], [255, 138, 60], [190, 62, 28]];
const HOLY: Rgb = [217, 197, 148];
const IRON = [css(ASH[4]), "#6b6460", "#a39a92"] as const;
/** His wrists as he throws the chains and as he holds them (px from his feet; the way he
 *  looks, in the order of the strips). */
type Wrists = readonly (readonly [number, number, number, number])[];
const THROWS: Wrists = [[-13, -34, 12, -34], [8, -33, 27, -42], [24, -40, 26, -53], [26, -50, 9, -60], [13, -58, -12, -60], [-8, -59, -27, -52], [-24, -53, -26, -41], [-26, -42, -9, -34]];
const HOLDS: Wrists = [[-8, -36, 8, -36], [1, -34, 12, -40], [10, -36, 10, -45], [12, -41, 1, -48], [8, -43, -8, -43], [-1, -47, -12, -42], [-10, -45, -10, -36], [-13, -41, -1, -35]];
/** Where the feathers leave his wings, and where he cries from (px over his feet). */
const WINGS = 64;
const MOUTH = -42;

// --- feathers --------------------------------------------------------------------------

const WAYS = 32;
/** A feather with its point in the middle of the picture, flying `i` of 32 ways round. */
const feathers = kept((i: number) => {
  const cv = document.createElement("canvas");
  cv.width = cv.height = 60;
  const c = cv.getContext("2d")!;
  c.translate(30, 30);
  const a = (i / WAYS) * TAU;
  const [ux, uy] = [Math.cos(a), Math.sin(a)];
  const vane = (grow: number, ink: (side: number, d: number) => string) => {
    for (let d = 3 - grow; d <= 24 + grow; d += 0.5) {
      const w = Math.max(0, 4.6 * Math.sin((clamp01((d - 1) / 25)) ** 0.7 * Math.PI)) + grow;
      for (let v = -w; v <= w; v += 0.5) {
        c.fillStyle = ink(v, d);
        c.fillRect(Math.round(-ux * d - uy * v - ux * Math.abs(v) * 0.7), Math.round(-uy * d + ux * v - uy * Math.abs(v) * 0.7), 1, 1);
      }
    }
  };
  vane(1, () => css(ASH[4]));
  vane(0, (v, d) => (d > 20 ? css(EMBER[1]) : Math.floor(d / 3 + (v > 0 ? 0.5 : 0)) % 4 === 0 ? css(ASH[3]) : css(ASH[v < 0 ? 1 : 2])));
  c.fillStyle = css(ASH[0]);
  pixelLine(c, [[0, 0], [-ux * 22, -uy * 22]], 1, true);
  return cv;
});
const feather = (c: Ctx, x: number, y: number, a: number): void => c.drawImage(feathers(((Math.round((a / TAU) * WAYS) % WAYS) + WAYS) % WAYS), Math.round(x) - 30, Math.round(y) - 30);

const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const FROM_BEHIND = [3, 4, 5];
/** From each wrist to whoever is on that side. */
function chains(s: Scene, u: Unit, mv: BossMove, t: number): void {
  const p = clamp01((t - CHAINS_CATCH + 4) / 4);
  const ends = t < CHAINS_CATCH ? mv.ties! : mv.holds ?? [];
  const places = ends.map((uid) => s.units.find((o) => o.uid === uid)).filter((e) => !!e && e.state !== "dead");
  atFeet(s, u.pos, (c) => {
    const [rx, ry, lx, ly] = (t < CHAINS_CATCH + 2 ? THROWS : HOLDS)[facing(mv)];
    const wrists = [{ x: rx, y: ry }, { x: lx, y: ly }].sort((a, b) => a.x - b.x);
    const sorted = [...places].sort((a, b) => a!.pos.x - b!.pos.x);
    sorted.forEach((e, i) => {
      const to = offset(u.pos, e!.pos, s.ratio);
      const w = sorted.length > 1 ? wrists[i] : wrists[to.x > 0 ? 1 : 0];
      const hot = mv.hitAt !== undefined && t < mv.hitAt + 4;
      chain(c, w, { x: to.x, y: to.y - 26 }, p, t < CHAINS_CATCH ? 0 : 4 + 2 * Math.sin(t / 4), hot ? [css(ASH[4]), css(EMBER[2]), css(EMBER[1])] : IRON);
    });
  });
}
const pulls = (mv: BossMove, t: number): boolean => mv.id === "chains_of_guilt" && !mv.over && t > CHAINS_CATCH - 4;
/** How far over the floor he is (field px). */
const HIGH = 330;

export const penitentLook: RareLook = {
  clip(mv) {
    const { id, t, over } = mv;
    if (id === "call_the_fallen") return ["call", t < 4 ? 0 : t < CRY_HEARD - 1 ? turn(t, 4, 1, 2) : 3];
    if (id === "ash_feathers") return ["feathers", t < 4 ? 0 : t < FEATHERS_FLY - 1 ? turn(t, 4, 1, 2) : t < FEATHERS_FLY + 5 ? 3 : t < FEATHERS_HOME ? 4 : 5];
    if (id === "last_rites") return ["pray", t < 5 ? 0 : t < RITES_HEARD - 1 ? turn(t, 6, 1, 3) : 4];
    if (id === "chains_of_guilt") return ["guilt", over ? 4 : t < CHAINS_CATCH - 3 ? 0 : t < CHAINS_CATCH + 2 ? 1 : turn(t, 4, 2, 2)];
    return ["fall", t < FALL_RISES - 3 ? 0 : t < FALL_RISES + 2 ? 1 : t < FALL_GONE ? 2 : t < FALL_LANDS ? 3 : t < FALL_LANDS + 4 ? 4 : t < mv.ticks - 5 ? 5 : 6];
  },

  lift: (mv, t) => (mv.id === "the_fall" && t > FALL_RISES && t < FALL_LANDS ? HIGH * clamp01((t - FALL_RISES) / (FALL_GONE - FALL_RISES)) ** 1.7 : 0),

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("cries", mv?.id === "call_the_fallen" && mv.t >= CRY_HEARD, () => on.shake(5));
    on.once("fly", mv?.id === "ash_feathers" && mv.t >= FEATHERS_FLY, () => {
      on.leave(u.pos, 0.8, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -WINGS, n: 26, colors: [...ASH.slice(0, 3), EMBER[1]], vx: 110, vy: 60, g: 200, seed, spread: 20 }) });
      on.shake(3);
    });
    on.once("stick", mv?.id === "ash_feathers" && mv.t >= FEATHERS_FLY + 6, () => {
      for (const m of mv!.marks!.slice(0, FEATHERS)) on.leave(m.to!, 0.4, { over: (c, s) => grit(c, s * 1000, { at: 0, n: 5, colors: [FLOOR_DUST, ASH[2]], vx: 40, vy: 60, seed: seed + m.to!.x, spread: 2 }) });
    });
    on.once("heard", mv?.id === "last_rites" && mv.t >= RITES_HEARD, () => {
      for (const e of on.units)
        if (mv!.ties!.includes(e.uid))
          on.leave(e.pos, 1.1, {
            ground: (c, _s, f) => {
              c.globalAlpha = f;
              ring(c, 28, HOLY, 0.1, seed, 2);
              c.globalAlpha = 1;
            },
            over: (c, s) => {
              for (let i = 0; i < 12; i++) {
                const q = clamp01((s - 0.04 * (i % 5)) / 0.6);
                if (q <= 0 || q >= 1) continue;
                c.fillStyle = css(i % 3 ? HOLY : ASH[0]);
                c.fillRect(Math.round((hash(seed + i * 3) - 0.5) * 50), Math.round(-72 * ease(q)), 2, Math.round(16 * (1 - q)) + 2);
              }
            },
          });
      on.shake(3);
    });
    on.once("catch", mv?.id === "chains_of_guilt" && mv.t >= CHAINS_CATCH && !!mv.holds?.length, () => {
      for (const e of on.units) if (mv!.holds!.includes(e.uid)) on.leave(e.pos, 0.5, { over: (c, s) => { grit(c, s * 1000, { at: 0, y: -26, n: 12, colors: [EMBER[0], ASH[1], EMBER[1]], vx: 90, vy: 60, seed: seed + e.pos.x, spread: 8 }); if (s < 0.25) ring(c, 40 - 24 * ease(s / 0.25), ASH[1], 0.3, seed, 2); } });
      on.shake(4);
    });
    // The links drop where they hung.
    const drops = (e: Unit): void => {
      const to = offset(u.pos, e.thrown?.from ?? e.pos, ratio);
      on.leave(u.pos, 1.1, {
        over: (c, s, f) => {
          c.globalAlpha = f;
          for (let i = 1; i < 12; i++) {
            const q = i / 12;
            const y = Math.min(0, -38 + 14 * q + 300 * (s + 0.02 * hash(i)) ** 2);
            const [px, py] = [Math.round(to.x * q + (hash(seed + i) - 0.5) * 30 * s), Math.round(to.y * q + y)];
            c.fillStyle = IRON[0];
            c.fillRect(px - 3, py - 2, 7, 5);
            c.fillStyle = IRON[i % 2 ? 1 : 2];
            c.fillRect(px - 2, py - 1, 5, 3);
          }
          c.globalAlpha = 1;
        },
      });
    };
    on.once("breaks", mv?.id === "chains_of_guilt" && !!mv.over, () => on.units.forEach((e) => mv!.ties!.includes(e.uid) && drops(e)));
    for (const e of on.units) on.ends(`has${e.uid}`, mv?.id === "chains_of_guilt" && !!mv.holds?.includes(e.uid), () => e.thrown?.leap && drops(e));
    on.once("up", mv?.id === "the_fall" && mv.t >= FALL_RISES, () => {
      on.leave(mv!.from, 0.8, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 14, r: 52, color: FLOOR_DUST, life: 760, seed }) });
      on.shake(3);
    });
    on.once("down", mv?.id === "the_fall" && mv.t >= FALL_LANDS, () => crash(on, mv!.mark!.pos, mv!.mark!.r, { stones: 26, shake: 9, bits: [...ASH.slice(1, 4), EMBER[1]], lasts: 3.6 }));
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        if (m.to) return laneMark(c, m, s, "255,138,60");
        const p = roundMark(c, m, s, "255,170,90");
        // The shadow of somebody coming down.
        disc(c, 0, 0, (10 + 26 * p) * s.ratio, (5 + 12 * p) * s.ratio, `rgba(8,5,8,${(0.25 + 0.4 * p).toFixed(2)})`);
      });
    if (mv?.id === "chains_of_guilt" && t < CHAINS_CATCH)
      for (const uid of mv.ties!) {
        const e = s.units.find((o) => o.uid === uid);
        if (e && e.state !== "dead") atFeet(s, e.pos, (c) => closing(c, t / CHAINS_CATCH, clamp01(t / 3)));
      }
    if (mv?.id === "last_rites" && t < RITES_HEARD)
      for (const uid of mv.ties!) {
        const e = s.units.find((o) => o.uid === uid);
        if (!e || e.state !== "dead") continue;
        atFeet(s, e.pos, (c) => {
          const p = clamp01(t / RITES_HEARD);
          c.globalAlpha = clamp01(t / 5);
          disc(c, 0, 0, 28, 28 * MARK_DEPTH * 0.7, `rgba(${HOLY},${(0.12 + 0.2 * p).toFixed(2)})`);
          timeRing(c, 30, p, HOLY, MARK_DEPTH * 0.7);
          c.globalAlpha = 1;
        });
        // A thread of light from his hands to each of them.
        atFeet(s, u.pos, (c) => {
          const to = offset(u.pos, e.pos, s.ratio);
          for (let i = 0; i < 18; i++) {
            const q = (i / 18 + t / 60) % 1;
            c.fillStyle = css(i % 3 ? HOLY : ASH[0]);
            c.globalAlpha = Math.sin(q * Math.PI) * clamp01(t / 8);
            c.fillRect(Math.round(to.x * q), Math.round(-26 * (1 - q) + to.y * q - 14 * Math.sin(q * Math.PI)), 2, 2);
          }
          c.globalAlpha = 1;
        });
      }
  },

  standing(s, u, mv, t) {
    if (mv?.id === "chains_of_guilt") {
      // His back to us: his hands, and the chains, are on the far side of him.
      const far = pulls(mv, t) && FROM_BEHIND.includes(facing(mv)) ? [{ y: u.pos.y - 0.4, draw: () => chains(s, u, mv, t) }] : [];
      return far.concat((mv.holds ?? []).flatMap((uid) => {
        const e = s.units.find((o) => o.uid === uid);
        if (!e || e.state === "dead") return [];
        const hot = mv.hitAt !== undefined && t < mv.hitAt + 4;
        const inks = hot ? ([css(ASH[4]), css(EMBER[2]), css(EMBER[1])] as const) : IRON;
        return [false, true].map((front) => ({ y: e.pos.y + (front ? 0.4 : -0.4), draw: () => atFeet(s, e.pos, (c) => { links(c, -20, 15, 5, inks, front); links(c, -31, 14, 5, inks, front); }) }));
      }));
    }
    if (mv?.id !== "ash_feathers" || t < FEATHERS_FLY + 5 || t >= FEATHERS_HOME) return [];
    return mv.marks!.slice(0, FEATHERS).map((m) => {
      const to = offset(m.pos, m.to!, s.ratio);
      const a = Math.atan2(to.y + WINGS, to.x);
      // (It shivers once it is time to go home.)
      const q = t > FEATHERS_HOME - 7 ? Math.round(Math.sin(t * 2.4 + to.x)) : 0;
      return { y: m.to!.y, draw: () => atFeet(s, m.to!, (c) => { disc(c, 0, 1, 7, 3, "rgba(8,5,8,0.45)"); feather(c, q, 1, a); }) };
    });
  },

  over(s, u, mv, t) {
    if (!mv) return;
    if (mv.id === "call_the_fallen") atFeet(s, u.pos, (c) => cry(c, t * TICK, (CRY_HEARD - 2) * TICK, 760, MOUTH, 84, HOLY));
    if (mv.id === "ash_feathers") {
      const whole = Math.floor(t);
      const [now, next] = [featherAt(whole), featherAt(whole + 1)];
      if (now === next) return;
      const d = now + (next - now) * (t - whole);
      atFeet(s, mv.from, (c) => {
        for (const m of mv.marks!.slice(0, FEATHERS)) {
          const to = offset(m.pos, m.to!, s.ratio);
          const at = (q: number) => ({ x: to.x * q, y: to.y * q - WINGS * (1 - q) });
          const p = at(d);
          const a = Math.atan2(to.y + WINGS, to.x) + (next < now ? Math.PI : 0);
          const tail = at(clamp01(d + (next < now ? 0.16 : -0.16)));
          c.globalAlpha = 0.5;
          c.fillStyle = css(EMBER[1]);
          pixelLine(c, [[tail.x, tail.y], [p.x, p.y]], 2, true);
          c.globalAlpha = 1;
          feather(c, p.x, p.y, a);
        }
      });
    }
    if (pulls(mv, t) && !FROM_BEHIND.includes(facing(mv))) chains(s, u, mv, t);
    if (mv.id === "last_rites" && t < RITES_HEARD)
      atFeet(s, u.pos, (c) => {
        // Ash falls round him, slowly, as he prays.
        for (let i = 0; i < 12; i++) {
          const v = t / 62 + hash(i * 3.1);
          const q = v % 1;
          c.globalAlpha = Math.sin(q * Math.PI);
          c.fillStyle = css(i % 4 ? ASH[1] : EMBER[0]);
          c.fillRect(Math.round((hash(i * 5.3 + Math.floor(v)) - 0.5) * 84 + 4 * Math.sin(q * 8 + i)), Math.round(-96 + 94 * q), 2, 2);
        }
        c.globalAlpha = 1;
      });
    // Down out of the sky.
    const down = (t - FALL_LANDS + 6) / 6;
    if (mv.id === "the_fall" && down > 0 && down < 1)
      atFeet(s, mv.aim, (c) => {
        const f = getMoveFrame("penitent", 0, "fall", 3);
        const y = -HIGH * s.ratio * (1 - down) ** 0.8;
        c.globalAlpha = 0.5;
        for (const x of [-22, -9, 8, 21]) {
          c.fillStyle = css(x % 2 ? ASH[2] : EMBER[1]);
          c.fillRect(x, Math.round(y - 150), 2, 90);
        }
        c.globalAlpha = 1;
        if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, Math.round(y) - f.ay, f.cell, f.cell);
      });
  },
};
/** He is out of reach, and out of sight. */
export const aloft = (mv: BossMove): boolean => mv.id === "the_fall" && !!mv.away;
