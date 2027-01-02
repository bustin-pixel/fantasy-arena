// What the King's Hand does looks like (kits/rares/kingsHand).
//   • Too quick to see: dark shapes of him stay behind for a moment, and a thin line of fire.
//   • Through the Shadow: his burning shadow slides over the floor to whoever has a ring of embers round its feet.
//   • Two of Them: a chain out of the one hand, a bolt out of the other; the chain stays round it.
//   • The Cracked Seal: embers run from the crack in it to the rift beside him; knocked away it spins off, and lies there.
//   • Cloak of Fire: a ring of flames that turns round him, half of it behind him, half before.
import type { BossMove, Unit, Vec2 } from "@/types";
import { dir8Index, getMoveFrame } from "@/assets/imageSprites";
import { HAND_BOLT, HAND_CHAIN, HAND_SEAL, HAND_STAB } from "@/assets/handPoints";
import { picture } from "@/engine/EntrancePixels";
import {
  CHAINED_SEC, CUTS, CUTS_GO, CUT_EACH, CUT_TICKS, RIFT_OPEN, RIFT_OPENS, SEAL_HELD, SHADOW_RISES, SHADOW_STABS, SINK_TICKS, TWO_LANDS, TWO_THROWS, WHIRL_ENDS, WHIRL_GOES,
} from "@/engine/kits/rares/handBeats";
import { secToTicks } from "@/utils/constants";
import { FIRE } from "./fire";
import { atFeet, chain, clamp01, css, disc, grit, hash, laneMark, offset, roundMark, turn, type Ctx, type Pose, type RareLook, type Standing, type Watch } from "./core";

const HOT = "255,138,60";
const SMOKE = ["#0d0a10", "#352b36", "#8f4a26"] as const;
const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const point = (of: readonly (readonly [number, number])[], mv: BossMove): Vec2 => ({ x: of[facing(mv)][0], y: of[facing(mv)][1] });
const away = (mv: BossMove): boolean => mv.aim.y < mv.from.y - 6;

/** One frame of a strip of cells, `ax`, `ay` of it on x, y. */
function put(c: Ctx, name: string, w: number, h: number, ax: number, ay: number, f: number, x = 0, y = 0): void {
  const img = picture(name);
  if (img && f >= 0) c.drawImage(img, f * w, 0, w, h, Math.round(x) - ax, Math.round(y) - ay, w, h);
}
const sealFlies = (c: Ctx, f: number, x: number, y: number): void => put(c, "seal_fly", 24, 24, 12, 12, f, x, y);

/** He is down in the floor, and only his shadow is to be seen. */
export const sunk = (mv: BossMove): boolean => mv.id === "through_shadow" && mv.t >= SINK_TICKS && mv.t < SHADOW_RISES;

/** Where he has just been: `n` dark shapes of him, the first of them the first to go, and a line of fire. */
function trail(on: Watch, from: Vec2, to: Vec2, n: number): void {
  const d = offset(from, to, on.ratio);
  const dir = dir8Index(to.x - from.x, to.y - from.y);
  const L = Math.max(1, Math.hypot(d.x, d.y));
  on.leave(from, 0.42, {
    stand: Array.from({ length: n }, (_, i) => {
      const p = i / n;
      return { dy: (d.y * p) / on.ratio, draw: (c: Ctx, s: number) => {
        const f = getMoveFrame("kings_hand", dir, "dash", 3 + (i % 3));
        const q = clamp01(1 - (s - 0.05 * i) / 0.26);
        if (!f || q <= 0) return;
        c.globalAlpha = 0.5 * q;
        c.drawImage(f.img, f.sx, 0, f.cell, f.cell, Math.round(d.x * p) - f.ax, Math.round(d.y * p) - f.ay, f.cell, f.cell);
        c.globalAlpha = 1;
      } };
    }),
    over: (c, s) => {
      const q = clamp01(s / 0.34);
      for (let e = 10; e < L && q < 1; e += 2) {
        if (hash(e + on.seed) < q) continue;
        const w = Math.max(1, Math.round(4 * (1 - q) * Math.min(1, (L - e) / 40)));
        c.fillStyle = css(FIRE[Math.max(0, 4 - Math.floor(q * 4) - (e % 6 === 0 ? 1 : 0))]);
        c.fillRect(Math.round((d.x * e) / L), Math.round((d.y * e) / L - 30 - (w >> 1)), 3, w);
      }
    },
  });
}

/** How far the rift is open. */
function riftFrame(mv: BossMove, t: number): number {
  if (t < RIFT_OPENS) return -1;
  if (mv.over) return t - mv.over.t < 10 ? 11 + Math.floor((t - mv.over.t) / 2) : -1;
  return t < RIFT_OPEN ? Math.floor(((t - RIFT_OPENS) * 5) / (RIFT_OPEN - RIFT_OPENS)) : 5 + (Math.floor(t / 2) % 6);
}
const ringFrame = (t: number): number => (t < WHIRL_GOES - 4 ? -1 : t < WHIRL_GOES ? Math.floor((t - WHIRL_GOES + 4) * 0.75) : t < WHIRL_ENDS ? 3 + (Math.floor(t / 1.4) % 6) : t < WHIRL_ENDS + 6 ? 9 + Math.floor((t - WHIRL_ENDS) / 2) : -1);
const chainsOn = (o: Unit) => (o.state === "dead" ? undefined : o.effects.find((e) => e.chains));
const CHAINED = secToTicks(CHAINED_SEC);

export const handLook: RareLook = {
  clip(mv): Pose {
    const { id, t, ticks, over } = mv;
    const down = (n: number): number => (t > ticks - 3 ? 7 : t > ticks - 7 ? 6 : n);
    if (id === "blur") return ["dash", 3 + (t % 3)];
    if (id === "cuts") {
      if (t < CUTS_GO) return ["dash", t < 4 ? 1 : 2];
      const [i, d] = [Math.floor((t - CUTS_GO) / CUT_EACH), (t - CUTS_GO) % CUT_EACH];
      return ["dash", i < CUTS ? (d < CUT_TICKS ? 3 + (d % 3) : 6) : t > ticks - 4 ? 7 : 6];
    }
    if (id === "through_shadow") {
      if (over) return ["blocked", t < over.t + 2 ? 0 : t < over.t + 5 ? 1 : t < over.t + 9 ? 2 : t > ticks - 3 ? 7 : t > ticks - 7 ? 6 : t > ticks - 11 ? 5 : turn(t, 6, 3, 2)];
      if (t < SHADOW_RISES) return ["sink", Math.min(7, Math.floor((t * 8) / SINK_TICKS))];
      return ["strike", t < SHADOW_STABS ? Math.min(3, Math.floor(((t - SHADOW_RISES) * 4) / (SHADOW_STABS - SHADOW_RISES - 2))) : t < SHADOW_STABS + 4 ? 4 : down(5)];
    }
    if (id === "two_of_them") return ["two", t < TWO_THROWS * 0.4 ? 1 : t < TWO_THROWS ? 2 : t < ticks - 5 ? turn(t - TWO_THROWS, 4, 3, 3) : t < ticks - 2 ? 6 : 7];
    if (id === "cracked_seal") {
      if (over?.how === "hurt") return ["hit", Math.min(7, t - over.t < 6 ? Math.floor((t - over.t) / 2) : t > ticks - 4 ? 7 : t > ticks - 12 ? 5 + Math.floor((t - ticks + 12) / 4) : turn(t, 6, 3, 2))];
      if (over) return ["seal", t - over.t < 6 ? 6 : 7];
      return ["seal", t < SEAL_HELD ? Math.min(2, Math.floor((t * 3) / SEAL_HELD)) : turn(t, 4, 3, 3)];
    }
    return ["whirl", t < WHIRL_GOES ? (t < 3 ? 0 : t < 12 ? 1 : 2) : t < WHIRL_ENDS ? 3 + (Math.floor(t / 1.5) % 6) : Math.min(11, 9 + Math.floor((t - WHIRL_ENDS) / 3))];
  },

  faces: (mv) => (mv.id === "cloak_of_fire" ? 0 : null),

  watch(u, mv, on) {
    const { seed } = on;
    on.once("blur", mv?.id === "blur" && mv.t >= 1, () => trail(on, mv!.from, mv!.aim, 3));
    for (let i = 0; i < CUTS; i++)
      on.once(`cut${i}`, mv?.id === "cuts" && mv.t >= CUTS_GO + i * CUT_EACH + 1, () => {
        const m = mv!.marks![i];
        trail(on, m.pos, m.to!, 4);
        on.shake(2);
      });
    on.once("parried", mv?.id === "through_shadow" && !!mv.over, () => {
      const [x, y] = [point(HAND_STAB, mv!).x * 0.7, point(HAND_STAB, mv!).y - 16];
      on.leave(u.pos, 0.7, { over: (c, s) => {
        grit(c, s * 1000, { at: x, y, n: 20, colors: [FIRE[4], FIRE[3], FIRE[2]], vx: 170, vy: 150, seed, spread: 4, lie: 120 });
        if (s < 0.12) disc(c, x, y, 9 - s * 50, 9 - s * 50, css(FIRE[4]));
      } });
      on.shake(5);
    });
    on.once("thrown", mv?.id === "two_of_them" && mv.t >= TWO_LANDS, () => {
      const hit = on.units.find((o) => o.uid === mv!.pair![1]);
      if (hit) on.leave(hit.pos, 0.5, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -26, n: 16, colors: [FIRE[4], FIRE[2], FIRE[1]], vx: 120, vy: 110, seed, spread: 7, lie: 100 }) });
      on.shake(3);
    });
    on.once("cracks", mv?.id === "cracked_seal" && mv.t >= RIFT_OPENS, () => {
      const p = point(HAND_SEAL, mv!);
      on.leave(u.pos, 0.6, { over: (c, s) => grit(c, s * 1000, { at: p.x, y: p.y, n: 14, colors: [FIRE[4], FIRE[3], [96, 84, 92]], vx: 100, vy: 80, seed, spread: 4, lie: 200 }) });
      on.shake(3);
    });
    on.once("spins", mv?.id === "cloak_of_fire" && mv.t >= WHIRL_GOES, () => on.shake(3));
    // Its chains burst: links fly.
    for (const o of on.units) on.ends(`chains${o.uid}`, !on.over && !!chainsOn(o), () => on.leave(o.pos, 0.4, { over: (c, s) => put(c, "hand_chains", 80, 80, 40, 68, Math.min(13, 10 + Math.floor(s * 10))) }));
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks) if (!m.now) atFeet(s, m.pos, (c) => void (m.to ? laneMark(c, m, s, HOT) : roundMark(c, m, s, HOT)));
    if (mv?.id !== "through_shadow") return;
    const shuts = t - SHADOW_STABS - 3;
    const f = shuts > 0 ? 3 - Math.floor(shuts / 2) : t < SINK_TICKS * 0.6 ? Math.floor((t * 4) / (SINK_TICKS * 0.6)) : 4 + (Math.floor(t / 2) % 6);
    if (f >= 0) atFeet(s, u.pos, (c) => put(c, "hand_shadow", 80, 40, 40, 20, f));
    const prey = t >= SINK_TICKS - 4 && t < SHADOW_STABS && !mv.parried ? s.units.find((o) => o.uid === mv.wants && o.state !== "dead") : undefined;
    if (prey) atFeet(s, prey.pos, (c) => put(c, "hand_mark", 96, 48, 48, 24, Math.floor(s.clock / 0.09) % 4));
  },

  standing(s, u, mv, t) {
    const out: Standing[] = [];
    for (const o of s.units) {
      const e = s.over ? undefined : chainsOn(o);
      if (!e) continue;
      const since = CHAINED - e.ticksLeft + s.frac;
      const f = since < 8 ? Math.min(3, Math.floor(since / 2)) : 4 + (Math.floor(s.clock * 10) % 6);
      out.push({ y: o.pos.y - 0.02, draw: () => atFeet(s, o.pos, (c) => put(c, "hand_chains_back", 80, 80, 40, 68, f)) });
      out.push({ y: o.pos.y + 0.02, draw: () => atFeet(s, o.pos, (c) => put(c, "hand_chains", 80, 80, 40, 68, f)) });
    }
    if (mv?.id === "cloak_of_fire") {
      const f = ringFrame(t);
      if (f >= 0) {
        out.push({ y: u.pos.y - 0.03, draw: () => atFeet(s, u.pos, (c) => put(c, "hand_ring_back", 288, 144, 144, 72, f)) });
        out.push({ y: u.pos.y + 0.03, draw: () => atFeet(s, u.pos, (c) => put(c, "hand_ring_front", 288, 144, 144, 72, f)) });
      }
    }
    if (mv?.id === "cracked_seal") {
      const f = riftFrame(mv, t);
      if (f >= 0) out.push({ y: mv.spots![0].y, draw: () => atFeet(s, mv.spots![0], (c) => put(c, "hand_rift", 112, 96, 56, 72, f)) });
    }
    if (mv?.id === "two_of_them" && t >= TWO_THROWS && t < TWO_LANDS + 6) {
      const q = clamp01((t - TWO_THROWS) / (TWO_LANDS - TWO_THROWS));
      out.push({ y: u.pos.y + (away(mv) ? -0.03 : 0.03), draw: () => atFeet(s, u.pos, (c) => {
        const [one, other] = mv.pair!.map((uid) => s.units.find((o) => o.uid === uid));
        if (one) {
          const to = offset(u.pos, one.pos, s.ratio);
          chain(c, point(HAND_CHAIN, mv), { x: to.x, y: to.y - 24 }, q, 10 * (1 - q), SMOKE);
        }
        if (!other || q >= 1) return;
        const [a, b] = [point(HAND_BOLT, mv), offset(u.pos, other.pos, s.ratio)];
        for (let i = 4; i >= 0; i--) {
          const p = q - i * 0.07;
          if (p < 0) continue;
          const [x, y] = [a.x + (b.x - a.x) * p, a.y + (b.y - 24 - a.y) * p];
          const r = 7 - i * 1.2;
          disc(c, x, y, r, r, css(FIRE[1]));
          disc(c, x, y, r - 2, r - 2, css(FIRE[i > 2 ? 2 : 3]));
          if (i === 0) disc(c, x, y, 2.5, 2.5, css(FIRE[4]));
        }
      }) });
    }
    return out;
  },

  over(s, u, mv, t) {
    if (mv?.id !== "cracked_seal") return;
    const from = point(HAND_SEAL, mv);
    const over = mv.over;
    if (over?.how === "hurt") {
      // It spins away over the floor, lies there, and leaps back into his hand.
      const d = t - over.t;
      const back = t - (mv.ticks - 7);
      const lies = { x: (from.x < 0 ? -1 : 1) * 62, y: 14 };
      const q = back > 0 ? 1 - clamp01(back / 5) : clamp01(d / 11);
      const f = Math.floor(s.clock * 14) % 6;
      atFeet(s, u.pos, (c) => (q < 1 ? sealFlies(c, f, from.x + (lies.x - from.x) * q, from.y + (lies.y - 6 - from.y) * q - 66 * Math.sin(Math.PI * q)) : put(c, "seal_ninth", 32, 24, 16, 16, Math.floor(d / 2) % 14 > 6 ? 0 : Math.floor(d / 2) % 14, lies.x, lies.y)));
      return;
    }
    if (over || t < RIFT_OPENS) return;
    // Embers, one behind the other, out of the crack in the seal and into the rift.
    atFeet(s, u.pos, (c) => {
      const to = offset(u.pos, mv.spots![0], s.ratio);
      to.y -= 26;
      for (let i = 0; i < 12; i++) {
        const q = (s.clock * 1.5 + i / 12) % 1;
        const [x, y] = [from.x + (to.x - from.x) * q, from.y + (to.y - from.y) * q - 14 * Math.sin(Math.PI * q) + 3 * Math.sin(i * 2.4)];
        c.fillStyle = css(FIRE[1 + (i % 3)]);
        c.fillRect(Math.round(x) - 1, Math.round(y) - 1, i % 3 ? 2 : 3, i % 3 ? 2 : 3);
      }
    });
  },
};
