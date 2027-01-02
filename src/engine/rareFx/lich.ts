// The Lich's big moves: a violet circle round them all and bones at five of its corners;
// dead hands out of the floor; and his soul, in a jar.
import type { BossMove, Unit } from "@/types";
import { getPixelFrame } from "@/assets/imageSprites";
import { cry } from "@/engine/EntranceWilds";
import { HANDS_GRAB, HANDS_HOLD, JAR_MOST, RING_BONES, RING_R, RING_RISES, SOUL_FLIES, SOUL_LANDS } from "@/engine/kits/rares/beats";
import { inRoom, reach } from "@/engine/kits/rares/moves";
import { atFeet, clamp01, css, disc, dust, ease, FEET, FLOOR_DUST, grit, hash, inPixels, kept, links, MARK_DEPTH, offset, ring, roundMark, seedOf, stamp, TAU, timeRing, TICK, turn, type Ctx, type Left, type RareLook, type Rgb } from "./core";

const SOUL: Rgb[] = [[248, 220, 255], [216, 120, 255], [150, 54, 214], [84, 26, 130], [34, 10, 56]];
const BONE = { b: "#d9cfb2", l: "#f2ead2", d: "#a89a7c", k: "#5e5242" };
const EARTH: Rgb[] = [[90, 68, 50], [60, 46, 36], [128, 108, 84]];

// --- the hands -----------------------------------------------------------------------

/** Reaching up, and closed on something: the thumb to the right. */
const HAND = {
  open: ["..b...b....", "..b.b.b....", "..b.b.b.b..", "b.b.b.b.b..", "b.bbbbb.b..", "bbbllbb.b.b", ".bblllbbb.b", ".bblllbbbbb", "..bbbbbbbd.", "...bbbbbd..", "....bbd....", "....bbd....", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd..."],
  shut: ["...........", "...bbb.....", "..bb.bbb...", "..b.bb.bbb.", ".bb.b.bb.b.", ".bbbbbb.bb.", ".blllbbbb..", ".blllbbbbb.", ".bbbbbbb.bb", "..bbbbbd..b", "...bbbd....", "....bbd....", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd...", "...bb.bd..."],
};
const hands = kept((key: string) => {
  const art = stamp(HAND[key.startsWith("open") ? "open" : "shut"], BONE);
  if (!key.endsWith("-")) return art;
  const cv = document.createElement("canvas");
  [cv.width, cv.height] = [art.width, art.height];
  const c = cv.getContext("2d")!;
  c.scale(-1, 1);
  c.drawImage(art, -art.width, 0);
  return cv;
});
/** One of them at x, y on the floor: `up` of it is out. */
function hand(c: Ctx, x: number, y: number, up: number, shut: boolean, left: boolean): void {
  if (up <= 0.03) return;
  const art = hands(`${shut ? "shut" : "open"}${left ? "-" : ""}`);
  const h = Math.max(2, Math.round(art.height * clamp01(up)));
  const [X, Y] = [Math.round(x), Math.round(y)];
  disc(c, X, Y, 8, 3, "#120d0c");
  c.drawImage(art, 0, 0, art.width, h, X - (art.width >> 1), Y - h + 1, art.width, h);
  c.fillStyle = css(EARTH[0]);
  c.fillRect(X - 7, Y, 4, 2);
  c.fillRect(X + 3, Y + 1, 5, 2);
  c.fillStyle = css(EARTH[2]);
  c.fillRect(X - 6, Y, 2, 1);
}
/** How long they are up, seconds. */
const [HAVE_HIM, HAVE_NOBODY] = [HANDS_HOLD * TICK, 0.75];
/** Six round somebody they have, or a clump of them that has caught nothing; `from` seconds
 *  after they broke the floor. */
function graspers(seed: number, caught: boolean, R: number, from = 0): NonNullable<Left["stand"]> {
  return Array.from({ length: caught ? 6 : 5 }, (_, i) => {
    const a = (i / (caught ? 6 : 5)) * TAU + 0.3 + hash(seed + i) * 0.4;
    const d = caught ? 17 : R * (0.15 + 0.5 * hash(seed + i * 3));
    const [x, y] = [Math.cos(a) * d, Math.sin(a) * d * 0.5];
    const late = 0.05 * hash(seed + i * 5);
    return {
      dy: caught ? Math.sin(a) * 9 : y * 0.8,
      draw: (c, age) => {
        const s = age + from;
        const lasts = caught ? HAVE_HIM : HAVE_NOBODY;
        const up = Math.min(ease((s - late) / 0.12), ease((lasts - s) / 0.25));
        // (Pulling at him.)
        const pull = caught && s > 0.25 ? Math.round(Math.sin(s * 14 + i) * 0.7) : 0;
        hand(c, x, y + 2 + pull, up, s > late + 0.16, caught ? Math.cos(a) > 0 : i % 2 === 0);
      },
    };
  });
}

// --- his soul -------------------------------------------------------------------------------

/** A flame with a face in it, its middle at x, y; `lean` px of tail to the left. */
function soul(c: Ctx, x: number, y: number, sec: number, lean = 0): void {
  for (let i = 9; i > 0; i--) {
    const w = 6.5 * (1 - i / 11);
    disc(c, x - lean * (i / 9) + Math.sin(sec * 11 + i) * 1.4, y - i * 1.6 * (lean ? 0.5 : 1), w, w, css(SOUL[i > 5 ? 3 : 2]));
  }
  disc(c, x, y, 7, 7, css(SOUL[4]));
  disc(c, x, y, 6, 6, css(SOUL[1]));
  disc(c, x, y - 1, 4, 4, css(SOUL[0]));
  c.fillStyle = css(SOUL[4]);
  c.fillRect(Math.round(x) - 3, Math.round(y) - 2, 2, 3);
  c.fillRect(Math.round(x) + 1, Math.round(y) - 2, 2, 3);
  c.fillRect(Math.round(x) - 1, Math.round(y) + 2, 2, 1);
}
const CHEST = 40;

/** Rows of the jar over the floor: its bar goes over that. */
export const JAR_TOP = 42;
/** Ticks until it stands where he has thrown it. */
export const JAR_DOWN = SOUL_LANDS - SOUL_FLIES;
/** The jar he hides it in, and what is left of it. False: that is gone too. */
export function drawJar(ctx: Ctx, k: number, u: Unit, frac: number, gone: number): boolean {
  const lies = 2.6;
  if (gone > lies) return false;
  const t = u.growth!.t + frac;
  inPixels(ctx, { x: u.pos.x, y: u.pos.y + FEET }, k, (c) => {
    const put = (state: "idle" | "dead", phase: number) => {
      const f = getPixelFrame("soul_jar", 0, state, phase);
      if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, -f.ax, -f.ay, f.cell, f.cell);
    };
    if (gone >= 0) {
      c.globalAlpha = clamp01((lies - gone) / 0.6);
      put("dead", 1);
      // What was in it gets away.
      // (Not when he has called it home: then it is on its way to him.)
      if (gone < 0.9 && !u.eaten) soul(c, Math.sin(gone * 7) * 7, -18 - 60 * gone, gone);
      c.globalAlpha = 1;
      if (gone < 0.6) grit(c, gone * 1000, { at: 0, y: -14, n: 26, colors: [SOUL[1], SOUL[2], [217, 207, 178], SOUL[0]], vx: 100, vy: 130, seed: seedOf(u.uid), spread: 8 });
      return;
    }
    // (It is thrown there first: `over` below.)
    const here = t - JAR_DOWN;
    if (here < 0) return;
    const p = clamp01(here / (JAR_MOST - SOUL_LANDS));
    const hot = p > 0.7;
    disc(c, 0, 0, 30, 13, `rgba(${SOUL[1]},0.16)`);
    disc(c, 0, 0, 21, 9, `rgba(${SOUL[1]},0.22)`);
    timeRing(c, 32, p, hot ? [255, 96, 96] : SOUL[1]);
    disc(c, 0, 1, 13, 5, "rgba(8,5,12,0.5)");
    // The nearer he is to getting up, the harder it rattles.
    c.save();
    if (hot) c.translate(Math.round(Math.sin(t * 1.9)), 0);
    put("idle", (t / 20 / 1.6) % 1);
    c.restore();
  });
  return true;
}

/** The hold of his hands on this one, if they have it. */
const graspOn = (e: Unit, u: Unit) => (e.state === "dead" || e.thrown ? undefined : e.effects.find((f) => f.type === "stun" && f.taps && f.source === u.uid));

export const lichLook: RareLook = {
  standing: (s, u) =>
    s.units.flatMap((e) => {
      const has = s.over ? undefined : graspOn(e, u);
      if (!has) return [];
      const age = Math.max(0, HANDS_HOLD - has.ticksLeft + s.frac) * TICK;
      return graspers(seedOf(e.uid), true, 0).map((h) => ({ y: e.pos.y + h.dy, draw: () => atFeet(s, e.pos, (c) => h.draw(c, age, 1)) }));
    }),

  clip({ id, t }) {
    if (id === "ring_of_dead") return ["raise", t < 4 ? 0 : t < RING_RISES - 1 ? turn(t, 4, 1, 2) : 3];
    if (id === "grave_hands") return ["strike", t < 5 ? 0 : t < HANDS_GRAB - 1 ? turn(t, 4, 1, 2) : t < HANDS_GRAB + 8 ? 3 : 4];
    if (id === "soul_jar") return ["crumble", t < 4 ? 0 : t < 8 ? 1 : t < 12 ? 2 : t < 20 ? 3 : 4];
    return ["rise", Math.min(5, Math.floor(t / 5))];
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("rises", mv?.id === "ring_of_dead" && mv.t >= RING_RISES, () => {
      const R = RING_R * ratio;
      on.leave(mv!.aim, 1.1, {
        ground: (c, _s, f) => {
          c.globalAlpha = f;
          ring(c, R, SOUL[1], 0, 1, 2);
          ring(c, R - 7, SOUL[2], 0.3, 5, 1);
          c.globalAlpha = 1;
        },
        over: (c, s) => s < 0.45 && ring(c, R * (1 - 0.8 * ease(s / 0.45)), SOUL[0], 0.3 + 0.6 * (s / 0.45), seed, 2),
      });
      on.shake(5);
    });
    on.once("grabs", mv?.id === "grave_hands" && mv.t >= HANDS_GRAB, () => {
      for (const m of mv!.marks!) on.leave(m.pos, 0.8, { stand: graspers(seed + m.pos.x, false, m.r * ratio) });
      on.shake(4);
    });
    // Tapped loose, dead in their hands, or the fight is over: they sink back.
    for (const e of on.units)
      on.ends(`has${e.uid}`, !on.over && !!graspOn(e, u), () => {
        if (on.over || e.thrown || e.state === "dead") on.leave(e.thrown?.from ?? e.pos, 0.3, { stand: graspers(seedOf(e.uid), true, 0, HAVE_HIM - 0.25) });
      });
    on.once("fell", mv?.id === "soul_jar" && mv.t >= 12, () => {
      on.leave(u.pos, 1, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 12, r: 46, color: FLOOR_DUST, life: 700, seed }) });
      on.shake(4);
    });
    on.once("jar", mv?.id === "soul_jar" && mv.t >= SOUL_LANDS, () => on.leave(mv!.aim, 0.6, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 7, r: 24, color: FLOOR_DUST, seed }) }));
    on.once("back", mv?.id === "soul_returns" && mv.t >= mv.ticks - 3, () => {
      on.leave(u.pos, 0.9, {
        over: (c, s) => {
          ring(c, 20 + 90 * ease(s / 0.6), SOUL[1], 0.2 + 0.8 * clamp01(s / 0.6), seed, 2);
          grit(c, s * 1000, { at: 0, y: -30, n: 26, colors: SOUL.slice(0, 4), vx: 110, vy: 120, seed, spread: 16 });
        },
      });
      on.shake(5);
    });
  },

  ground(s, _u, mv, t, marks) {
    if (mv?.id === "ring_of_dead" && t < RING_RISES + 1) {
      const p = clamp01(t / RING_RISES);
      const R = RING_R * s.ratio;
      atFeet(s, mv.aim, (c) => {
        // It is drawn round them, from both sides at once, and closes in front.
        disc(c, 0, 0, R, R * MARK_DEPTH, `rgba(${SOUL[2]},${(0.16 * p).toFixed(3)})`);
        const n = Math.round(R * 4);
        for (let i = 0; i < n; i++) {
          const a = -TAU / 4 + (i % 2 ? 1 : -1) * (i / n) * (TAU / 2);
          if (i / n > p * 1.25) break;
          const [x, y] = [Math.cos(a), Math.sin(a) * MARK_DEPTH];
          c.fillStyle = DARK_LINE;
          c.fillRect(Math.round(x * (R + 2)) - 1, Math.round(y * (R + 2)) - 1, 3, 3);
          c.fillStyle = css(SOUL[1]);
          c.fillRect(Math.round(x * R), Math.round(y * R), 2, 2);
          c.fillStyle = css(SOUL[2]);
          if (i % 5) c.fillRect(Math.round(x * (R - 8)), Math.round(y * (R - 8)), 1, 1);
        }
      });
      // Where the bones will stand up.
      for (let i = 0; i < RING_BONES; i++) {
        const lit = clamp01(p * 1.5 - (i % 3) * 0.12);
        if (lit <= 0) continue;
        atFeet(s, inRoom(reach(mv.aim, -Math.PI / 2 + (i / RING_BONES) * TAU, RING_R)), (c) => {
          disc(c, 0, 0, 17 * lit + 1, 9 * lit + 1, "#0d0a0e");
          disc(c, 0, 0, 16 * lit, 8 * lit, css(SOUL[4]));
          disc(c, 0, 0, 9 * lit, 4 * lit, css(SOUL[3]));
          ring(c, 21, SOUL[1], 0.55 - 0.4 * lit, 11 + i, 2);
          c.fillStyle = css(EARTH[2]);
          for (let j = 0; j < 7; j++) c.fillRect(Math.round((hash(i * 9 + j) - 0.5) * 34), Math.round((hash(i * 7 + j * 3) - 0.5) * 14 - 2 * lit * (Math.floor(t / 2 + j) % 2)), 2, 2);
        });
      }
    }
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        const p = roundMark(c, m, s, "126,196,92");
        // Fingers already feel about.
        for (let i = 0; i < 5; i++) {
          const out = 0.34 * ease((p - 0.35 - 0.1 * hash(i * 3 + m.pos.x)) / 0.4);
          const [a, d] = [hash(i * 5 + m.pos.x) * TAU, m.r * s.ratio * (0.2 + 0.55 * hash(i * 7 + m.pos.y))];
          hand(c, Math.cos(a) * d, Math.sin(a) * d * MARK_DEPTH, out + 0.04 * (Math.floor(t / 3 + i) % 2), false, i % 2 === 0);
        }
      });
  },

  over(s, u, mv, t) {
    if (mv?.id === "ring_of_dead") atFeet(s, u.pos, (c) => cry(c, t * TICK, (RING_RISES - 2) * TICK, 560, -60, 56, SOUL[1]));
    if (mv?.id === "soul_jar") {
      const p = (t - SOUL_FLIES + 4) / (SOUL_LANDS - SOUL_FLIES + 4);
      if (p > 0 && p < 1)
        atFeet(s, u.pos, (c) => {
          const to = offset(u.pos, mv.aim, s.ratio);
          const at = (q: number) => ({ x: to.x * q, y: -CHEST + (to.y + CHEST - 14) * q - 70 * 4 * q * (1 - q) });
          const f = getPixelFrame("soul_jar", 0, "idle", (t / 32) % 1);
          const [a, b] = [at(p), at(Math.max(0, p - 0.14))];
          disc(c, to.x * p, to.y * p, 5 + 7 * p, 2 + 3 * p, "rgba(8,5,12,0.45)");
          // The jar flies ahead, his soul after it.
          soul(c, b.x, b.y, t / 20, to.x * 0.1);
          if (f) c.drawImage(f.img, f.sx, 0, f.cell, f.cell, Math.round(a.x) - f.ax, Math.round(a.y) - f.ay + 14, f.cell, f.cell);
        });
      // …and a thread of it goes back to what is left of him.
      if (t >= SOUL_LANDS && !mv.over)
        atFeet(s, mv.aim, (c) => {
          const to = offset(mv.aim, u.pos, s.ratio);
          for (let i = 0; i < 16; i++) {
            const q = (i / 16 + t / 130) % 1;
            c.globalAlpha = Math.sin(q * Math.PI) * 0.8;
            c.fillStyle = css(SOUL[i % 3 ? 2 : 1]);
            c.fillRect(Math.round(to.x * q), Math.round(-16 + (to.y - 4) * q + Math.sin(q * 9 + t / 9) * 5), 2, 2);
          }
          c.globalAlpha = 1;
        });
    }
    if (mv?.id === "soul_returns" && mv.caught) {
      const p = t / 11;
      if (p < 1)
        atFeet(s, mv.caught, (c) => {
          const to = offset(mv.caught!, u.pos, s.ratio);
          const q = ease(p);
          soul(c, to.x * q, -20 + (to.y - 12) * q - 46 * 4 * q * (1 - q), t / 20, -to.x * 0.12);
        });
    }
  },
};
const DARK_LINE = "rgba(18,8,28,0.7)";
/** How he lies there when the jar is smashed: as he lay before. */
export const lichDead = (mv: BossMove): [string, number] | null => (mv.id === "soul_jar" ? ["crumble", 4] : null);
/** Round the feet of whoever cannot walk. */
export const shackle = (c: Ctx, front: boolean): void => links(c, 0, 17, 7, [css(SOUL[4]), css(SOUL[1]), css(SOUL[2])], front);
