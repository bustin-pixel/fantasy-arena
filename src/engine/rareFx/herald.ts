// The Eclipse Herald's big moves, in gold and in violet: two discs out and back, two who
// trade places, a black moon over his head, and two rings that go through the whole room.
import type { BossMove, Unit } from "@/types";
import { FIELD_WIDTH } from "@/utils/constants";
import { bigSpriteHeight, dir8Index, moveHeight } from "@/assets/imageSprites";
import { discAt } from "@/engine/kits/rares/herald";
import { DISCS_FLY, DISCS_OUT, DISCS_WAIT, MOON_RISES, PLACES_SWAP, RING_FAR, RING_GROWS, RINGS_GO } from "@/engine/kits/rares/beats";
import { atFeet, clamp01, css, disc, ease, FEET, grit, hash, inside, laneMark, MARK_DEPTH, offset, pixelLine, ring, steps, TAU, turn, type Ctx, type RareLook, type Rgb, type Scene } from "./core";

const SUN: Rgb[] = [[255, 251, 230], [253, 230, 138], [251, 191, 36], [185, 121, 26], [74, 44, 12]];
const MOON: Rgb[] = [[226, 216, 255], [160, 130, 255], [98, 70, 200], [48, 38, 108], [13, 10, 30]];
/** Where his hands let the two discs go and catch them again: gold, then violet, from his feet, in each of the eight views. */
const THROWN = [[[27, -54], [38, -68], [27, -81], [0, -87], [-27, -81], [-38, -68], [-27, -54], [0, -49]], [[-27, -54], [0, -49], [27, -54], [38, -68], [27, -81], [0, -87], [-27, -81], [-38, -68]]];
const CAUGHT = [[[29, -55], [27, -67], [9, -74], [-14, -73], [-29, -64], [-27, -52], [-9, -45], [14, -46]], [[-29, -55], [-14, -46], [9, -45], [27, -52], [29, -64], [14, -73], [-9, -74], [-27, -67]]];
const INK = { gold: "251,191,36", violet: "120,84,230" } as const;

function sun(c: Ctx, x: number, y: number, t: number, r = 10): void {
  const a0 = (Math.floor(t) % 4) * (TAU / 32);
  for (const [w, ink] of [[4, SUN[4]], [2, SUN[2]]] as const) {
    c.fillStyle = css(ink);
    for (let i = 0; i < 8; i++) {
      const a = a0 + (i / 8) * TAU;
      pixelLine(c, [[x + Math.cos(a) * r - w / 2, y + Math.sin(a) * r - w / 2], [x + Math.cos(a) * (r + 5) - w / 2, y + Math.sin(a) * (r + 5) - w / 2]], w, true);
    }
  }
  disc(c, x, y, r + 1, r + 1, css(SUN[4]));
  disc(c, x, y, r, r, css(SUN[2]));
  disc(c, x, y, r - 3, r - 3, css(SUN[1]));
  disc(c, x - 2, y - 2, r - 7, r - 7, css(SUN[0]));
}
/** The dark one: a crescent, that turns with it. */
function crescent(c: Ctx, x: number, y: number, t: number, r = 12): void {
  const a = (Math.floor(t) % 8) * (TAU / 8);
  disc(c, x, y, r + 1, r + 1, css(MOON[4]));
  disc(c, x, y, r, r, css(MOON[1]));
  disc(c, x + Math.cos(a) * 2, y + Math.sin(a) * 2, r - 2, r - 2, css(MOON[2]));
  disc(c, x + Math.cos(a) * 5, y + Math.sin(a) * 5, r - 4, r - 4, css(MOON[4]));
  c.fillStyle = css(MOON[0]);
  for (const b of [-0.5, 0, 0.5]) c.fillRect(Math.round(x - Math.cos(a + b) * (r - 1)), Math.round(y - Math.sin(a + b) * (r - 1)), 2, 2);
}

/** Over his head: black, with a burning rim that runs out with its time. */
function moon(c: Ctx, y: number, r: number, left: number, clock: number): void {
  disc(c, 0, y, r + 7, r + 7, `rgba(${MOON[2]},0.16)`);
  disc(c, 0, y, r + 4, r + 4, `rgba(${MOON[1]},0.2)`);
  const n = Math.round(r * 7);
  for (let i = 0; i < n; i++) {
    const a = -TAU / 4 + (i / n) * TAU;
    const on = i / n < left;
    c.fillStyle = on ? css(MOON[i % 9 === Math.floor(clock * 6) % 9 ? 0 : 1]) : css(MOON[3]);
    const d = r + (on ? 1 + hash(i * 3 + Math.floor(clock * 5)) * 2.2 : 0);
    c.fillRect(Math.round(Math.cos(a) * d) - 1, Math.round(y + Math.sin(a) * d) - 1, on ? 3 : 2, on ? 3 : 2);
  }
  disc(c, 0, y, r, r, "#07050f");
  disc(c, -r * 0.3, y - r * 0.3, r * 0.4, r * 0.35, "#120e22");
}
const MOON_R = 17;
/** Where it hangs (px from his feet), last we looked. */
const hung = new Map<string, { x: number; y: number }>();
/** Over his head and clear of his health bar, however high a move takes that; where there is
 *  no room for it under the top of the screen, beside his head, on the side of the middle. */
function moonAt(s: Scene, u: Unit, mv: BossMove | undefined, t: number): { x: number; y: number } {
  const stands = bigSpriteHeight(u.defId);
  const rears = mv ? moveHeight(u.defId, dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y), heraldLook.clip(mv, u)[0]) : 0;
  const tall = stands + Math.max(0, rears - stands) * clamp01(t / 4);
  const above = tall + 36;
  const screen = s.ctx.getTransform();
  const space = (u.pos.y + FEET + screen.f / screen.d) * s.ratio;
  const tight = ease((above + MOON_R + 7 - space) / 18);
  const side = Math.max(-1, Math.min(1, (FIELD_WIDTH / 2 - u.pos.x) / 12));
  return { x: Math.round(54 * tight * side), y: -Math.round(above + (Math.min(tall, space - MOON_R - 9) - above) * tight) };
}

/** One of the two rings: fire, or a cold mist that creeps. */
function twilight(c: Ctx, R: number, gold: boolean, clock: number, alpha: number, see: (x: number, y: number) => boolean): void {
  const n = Math.max(16, Math.round((R * TAU) / (gold ? 6 : 4.6)));
  const t = clock * 7;
  const spots = Array.from({ length: n }, (_, i) => {
    const a = ((i + 0.6 * hash(i * 3.1)) / n) * TAU;
    const [ux, uy] = [Math.cos(a), Math.sin(a) * MARK_DEPTH];
    return { i, ux, uy, x: ux * R, y: uy * R };
  }).filter((p) => see(p.x, p.y));
  c.globalAlpha = alpha;
  // Layer by layer, so that it runs together into one.
  if (gold) {
    // Tongues that lick up and bend, none like the next.
    const tongue = (i: number) => 9 + 6 * Math.sin(t + i * 2.1) + 7 * hash(i * 1.7);
    for (const [ink, wide, part, up] of [[SUN[4], 5, 1, 1], [SUN[3], 4, 1, 0], [SUN[2], 3, 0.72, 0], [SUN[1], 2, 0.42, 0], [SUN[0], 1, 0.22, 0]] as const) {
      c.fillStyle = css(ink);
      for (const { i, x, y } of spots) {
        const h = tongue(i) * part + up;
        const bend = 2.4 * Math.sin(t * 0.8 + i * 1.3);
        for (let q = 0; q < h; q += 2) {
          const w = Math.max(1, Math.round(wide * 1.5 * (1 - q / h) ** 0.7));
          c.fillRect(Math.round(x + bend * (q / h) - w / 2), Math.round(y - q), w, 2);
        }
      }
    }
  } else
    // A cold mist, low, that rolls over itself.
    for (const [ink, r, dy, see2] of [[MOON[4], 8, 0, 0.7], [MOON[3], 7, -1, 0.75], [MOON[2], 5, -2, 0.65], [MOON[1], 2.4, -4, 0.75]] as const) {
      c.fillStyle = css(ink);
      c.globalAlpha = alpha * see2;
      for (const { i, x, y } of spots) {
        const s = r * (0.75 + 0.35 * Math.sin(t * 0.5 + i * 1.9));
        disc(c, x + 3 * Math.sin(t * 0.3 + i), y + dy - 3 * hash(i * 4.7), s, s * 0.6, css(ink));
      }
    }
  c.globalAlpha = alpha;
  // What trails behind it.
  for (const { i, ux, uy } of spots) {
    const v = (t * 0.17 + hash(i * 5.3)) % 1;
    const r = R - 5 - 24 * v;
    if (r < 8 || i % 2) continue;
    c.fillStyle = css(gold ? SUN[v < 0.5 ? 2 : 3] : MOON[v < 0.5 ? 1 : 2]);
    c.fillRect(Math.round(ux * r), Math.round(uy * r - 7 * v), v < 0.6 ? 2 : 1, v < 0.6 ? 2 : 1);
  }
  c.globalAlpha = 1;
}

export const heraldLook: RareLook = {
  clip({ id, t }) {
    if (id === "sun_and_moon") {
      const home = DISCS_FLY + 2 * DISCS_OUT + DISCS_WAIT - 1;
      return ["discs", t < 5 ? 0 : t < DISCS_FLY - 1 ? 1 : t < DISCS_FLY + 4 ? 2 : t < home ? turn(t, 5, 3, 2) : 5];
    }
    if (id === "trading_places") return ["swap", t < 4 ? 0 : t < PLACES_SWAP - 1 ? turn(t, 4, 1, 2) : 3];
    if (id === "dark_moon") return ["moon", t < 5 ? 0 : t < MOON_RISES - 1 ? turn(t, 4, 1, 2) : 3];
    return ["ring", t < 4 ? 0 : t < RINGS_GO - 1 ? turn(t, 4, 1, 2) : 3];
  },

  watch(u, mv, on) {
    const { seed, ratio } = on;
    on.once("thrown", mv?.id === "sun_and_moon" && mv.t >= DISCS_FLY, () => on.shake(2));
    on.once("caught", mv?.id === "sun_and_moon" && mv.t >= DISCS_FLY + 2 * DISCS_OUT + DISCS_WAIT, () =>
      on.leave(u.pos, 0.5, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -58, n: 18, colors: [SUN[1], MOON[1], SUN[0], MOON[0]], vx: 100, vy: 60, seed, spread: 26 }) })
    );
    on.once("swapped", mv?.id === "trading_places" && !!mv.spots, () => {
      mv!.spots!.forEach((p, i) => {
        const inks = i ? SUN : MOON;
        on.leave(p, 0.8, {
          ground: (c, _s, f) => {
            c.globalAlpha = f;
            ring(c, 24, inks[1], 0.15, seed, 2);
            c.globalAlpha = 1;
          },
          over: (c, s) => {
            // Strokes of light up past whoever stands there now.
            for (let j = 0; j < 9; j++) {
              const q = clamp01((s - 0.03 * (j % 4)) / 0.45);
              if (q <= 0 || q >= 1) continue;
              const x = Math.round((hash(seed + j * 3.3) - 0.5) * 44);
              const h = 34 * (1 - q) + 4;
              c.fillStyle = css(inks[j % 3]);
              c.fillRect(x, Math.round(-70 * ease(q) - h + 6), j % 3 ? 2 : 3, Math.round(h));
            }
          },
        });
      });
      const to = offset(mv!.spots![0], mv!.spots![1], ratio);
      on.leave(mv!.spots![0], 0.4, {
        over: (c, s) => {
          for (const back of [false, true]) {
            const q = ease(s / 0.22);
            const [from, till] = [clamp01(q - 0.35), clamp01(q + 0.02)];
            const at = (v: number): [number, number] => {
              const w = back ? 1 - v : v;
              return [to.x * w, to.y * w - 24 - (back ? -10 : 10) * Math.sin(v * Math.PI)];
            };
            if (s > 0.36) continue;
            c.fillStyle = css(back ? MOON[1] : SUN[1]);
            pixelLine(c, Array.from({ length: 9 }, (_, i) => at(from + ((till - from) * i) / 8)), 3, true);
          }
        },
      });
      on.shake(3);
    });
    const { moon: hangs } = u.rare!;
    on.once("moon", !!hangs, () => on.shake(3));
    on.ends("moonfall", !!hangs, () =>
      on.leave(u.pos, 0.9, {
        over: (c, s) => {
          const { x, y } = hung.get(u.uid) ?? { x: 0, y: -132 };
          grit(c, s * 1000, { at: 0, x, y, n: 30, colors: [MOON[1], MOON[2], MOON[4], MOON[0]], vx: 80, vy: 20, g: 420, seed, spread: 16 });
        },
      })
    );
    on.once("rings", mv?.id === "ring_of_twilight" && mv.t >= RINGS_GO, () => on.shake(5));
  },

  ground(s, u, mv, t, marks) {
    marks.forEach((m) => {
      const gold = m.to === mv!.marks![0].to || (m.to!.x === mv!.marks![0].to!.x && m.to!.y === mv!.marks![0].to!.y);
      atFeet(s, m.pos, (c) => laneMark(c, m, s, gold ? INK.gold : INK.violet));
    });
    if (mv?.id === "trading_places" && t < PLACES_SWAP) {
      const two = mv.ties!.map((uid) => s.units.find((o) => o.uid === uid));
      const p = clamp01(t / PLACES_SWAP);
      two.forEach((e, i) => {
        if (!e || e.state === "dead") return;
        atFeet(s, e.pos, (c) => {
          const inks = i ? MOON : SUN;
          c.globalAlpha = clamp01(t / 3);
          disc(c, 0, 0, 26, 26 * MARK_DEPTH * 0.8, `rgba(${inks[2]},0.22)`);
          for (let j = 0; j < 6; j++) {
            const a = (i ? -1 : 1) * t * (0.08 + 0.2 * p) + (j / 6) * TAU;
            const pts = [0, 0.2, 0.4, 0.6].map((d) => [Math.cos(a + d) * 27 - 1, Math.sin(a + d) * 27 * MARK_DEPTH * 0.8 - 1] as [number, number]);
            c.fillStyle = css(inks[4]);
            pixelLine(c, pts.map(([x, y]) => [x - 1, y - 1]), 4, true);
            c.fillStyle = css(inks[1]);
            pixelLine(c, pts, 2, true);
          }
          c.globalAlpha = 1;
        });
      });
      const [a, b] = two;
      if (a && b)
        atFeet(s, a.pos, (c) => {
          // Each already runs to where the other is.
          const to = offset(a.pos, b.pos, s.ratio);
          const L = Math.max(1, Math.hypot(to.x, to.y));
          for (let d = 0; d < L; d += 12) {
            const q = ((d + t * 5) % L) / L;
            for (const back of [false, true]) {
              const w = back ? 1 - q : q;
              if (w < 24 / L || w > 1 - 24 / L) continue;
              c.fillStyle = css(back ? MOON[1] : SUN[2]);
              c.fillRect(Math.round(to.x * w + (back ? 3 : -3) * (to.y / L)), Math.round(to.y * w - (back ? 3 : -3) * (to.x / L)), 3, 3);
            }
          }
        });
    }
    if (mv?.id === "ring_of_twilight" && t < RINGS_GO)
      atFeet(s, u.pos, (c) => {
        const p = clamp01(t / RINGS_GO);
        ring(c, 30 - 6 * p, SUN[2], 0.8 - 0.75 * p, 3, 2);
        ring(c, 40 - 10 * p, MOON[1], 0.9 - 0.8 * p, 5, 2);
      });
    for (const r of u.rare?.rings ?? []) {
      const now = r.t + s.frac;
      if (now <= 0) continue;
      atFeet(s, r.from, (c) => twilight(c, now * RING_GROWS * s.ratio, r.ink === "gold", s.clock, clamp01((RING_FAR - now * RING_GROWS) / 70), inside(s, r.from)));
    }
    if (u.rare?.moon && u.state !== "dead")
      // Nothing heals while it hangs there: its shadow lies on all of them.
      for (const e of s.units) {
        if (e.team === u.team || e.state === "dead") continue;
        atFeet(s, e.pos, (c) => {
          disc(c, 0, 0, 19, 9, `rgba(${MOON[4]},0.5)`);
          ring(c, 20, MOON[2], 0.3, 7, 2);
          disc(c, 0, 14, 5, 5, css(MOON[4]));
          disc(c, 0, 14, 4, 4, css(MOON[1]));
          disc(c, 2, 13, 3, 3, css(MOON[4]));
        });
      }
  },

  over(s, u, mv, t) {
    const hangs = u.state !== "dead" ? u.rare?.moon : undefined;
    const up = mv?.id === "dark_moon" && t < MOON_RISES ? ease(t / MOON_RISES) : hangs ? 1 : 0;
    const at = up > 0 ? moonAt(s, u, mv, t) : null;
    if (at) hung.set(u.uid, at);
    if (at)
      atFeet(s, u.pos, (c) => (c.translate(Math.round(at.x * up), 0), moon(c, -Math.round(78 + (-at.y - 78) * up + 2 * Math.sin(s.clock * 1.6)), Math.max(3, Math.round(MOON_R * up)), hangs ? 1 - steps((hangs.t + s.frac) / hangs.of, 60) : 1, s.clock)));
    if (mv?.id !== "sun_and_moon") return;
    const d = discAt(Math.floor(t)) + (discAt(Math.floor(t) + 1) - discAt(Math.floor(t))) * (t % 1);
    if (d <= 0) return;
    atFeet(s, mv.from, (c) => {
      mv.marks!.slice(0, 2).forEach((m, i) => {
        const to = offset(m.pos, m.to!, s.ratio);
        const back = t > DISCS_FLY + DISCS_OUT + 1;
        const hand = (back ? CAUGHT : THROWN)[i][dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y)];
        // From his hand down to the height it flies at.
        const at = (q: number) => ({ x: hand[0] * (1 - q) + to.x * q, y: hand[1] * (1 - q) + (to.y - 16) * q });
        disc(c, to.x * d, to.y * d, 13, 6, "rgba(8,5,12,0.45)");
        const flies = d < 1;
        for (let j = 6; flies && j > 0; j--) {
          const q = back ? d + j * 0.045 : d - j * 0.045;
          if (q < 0 || q > 1) continue;
          const p = at(q);
          c.globalAlpha = 0.5 * (1 - j / 7);
          disc(c, p.x, p.y, 10 - j, 10 - j, css((i ? MOON : SUN)[2]));
        }
        c.globalAlpha = 1;
        const p = at(d);
        (i ? crescent : sun)(c, p.x, p.y, t * 1.4);
      });
    });
  },
};
