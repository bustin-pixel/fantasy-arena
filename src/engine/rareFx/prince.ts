// What the Fallen Prince does looks like (kits/rares/prince), and what his court does (kits/princeCourt).
//   • Kneel!: his word rolls out over the floor.
//   • Father's Shadow: the King stands up out of a pool of black; the floor splits where his sword comes down.
//   • Duel: a ring of flames, one beside the other. • Burning Step: fire in his tracks.
//   • Torrent: fire out of the point of his sword, all the way to the wall.
//   • The oath: a circle of blood round the Priestess, and drops that run from her bowl to him.
//   • The crown: a ball of fire from his hand to somebody's head, and there it stays.
//   • Beaten: a piece of his own crown springs off, and lies there glowing.
import type { BossMove, Unit, Vec2 } from "@/types";
import { dir8Index, spriteHeight } from "@/assets/imageSprites";
import { JESTER_THROWS, PRIESTESS_HANDS, PRINCE_AIMS, PRINCE_PALM } from "@/assets/princePoints";
import { picture } from "@/engine/EntrancePixels";
import { crownOf } from "@/engine/TwistFx";
import { ringOn } from "@/engine/Duel";
import {
  BOMB_LANDS, BOMB_LEAVES, CALLS_AT, CROWN_LANDS, CROWN_LEAVES, DUEL_ENDS, DUEL_R, DUEL_SHUTS, FLICKS, HEAL_BEGINS, HEAL_TICKS, KNEEL_SAYS, LUNGES, LUNGE_LIT, OATH_SWORN,
  SACRIFICE_STABS, SACRIFICE_STANDS, SHADOW_GROWS, SHADOW_LIFTS, SHADOW_STRIKES, SHADOW_TICKS, STEPS_GO, STEP_TICKS, TORRENT_AIMS, TORRENT_POURS, TORRENT_RUNS, TORRENT_STOPS,
} from "@/engine/kits/rares/princeBeats";
import { FIRE } from "./fire";
import { atFeet, clamp01, css, disc, ease, FEET, FLOOR_DUST, grit, hash, laneMark, MARK_DEPTH, offset, ring, seedOf, TAU, turn, type Ctx, type Pose, type RareLook, type Rgb, type Scene, type Standing, type Watch } from "./core";

const BLOOD: readonly Rgb[] = [[74, 9, 15], [122, 15, 24], [192, 31, 42], [240, 84, 90]];
const HOT = "255,138,60";
/** How far down over a head twice its size the crown sits: past the horns of a helmet, between those of a veil. */
const SITS: Readonly<Record<string, number>> = { shield_bearer: 11, blood_priestess: 20, blood_bat: 12, court_jester: 14 };
const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);

// --- little pictures ----------------------------------------------------------------------

/** One frame of a strip of cells, `ax`, `ay` of it on x, y. */
function put(c: Ctx, name: string, w: number, h: number, ax: number, ay: number, f: number, x: number, y: number, from = 0, to = h): void {
  const img = picture(name);
  if (img && to > from) c.drawImage(img, f * w, from, w, to - from, Math.round(x) - ax, Math.round(y) - ay + from, w, to - from);
}
const TONGUES = [["flame_a", 16, 26], ["flame_b", 14, 20], ["flame_c", 10, 14]] as const;
/** One flame on the floor, never quite like the next; `size` 0 (the big ones) to 2. */
export function flame(c: Ctx, x: number, y: number, clock: number, seed: number, size: number): void {
  const [name, w, h] = TONGUES[size];
  put(c, name, w, h, w >> 1, h, Math.floor(clock * (9 + 3 * hash(seed)) + 6 * hash(seed + 3.3)) % 6, x, y);
}

// --- the shadow of the King ------------------------------------------------------------------

const [SHADE_W, SHADE_H, SHADE_X, SHADE_Y] = [320, 520, 160, 262];
/** So far under his feet the point of his sword lies. */
const TIP = 172;
function shadeFrame(t: number): number {
  if (t < SHADOW_GROWS) return Math.min(3, Math.floor((t * 4) / SHADOW_GROWS));
  if (t < SHADOW_LIFTS) return 3;
  if (t < SHADOW_LIFTS + 9) return 4 + Math.floor((t - SHADOW_LIFTS) / 3);
  if (t < SHADOW_STRIKES - 2) return turn(t, 6, 7, 2);
  if (t < SHADOW_STRIKES) return 9;
  const d = t - SHADOW_STRIKES;
  return d < 3 ? 10 : d < 9 ? turn(d, 3, 11, 2) : Math.min(15, 13 + Math.floor((d - 9) / 2.5));
}
/** He is taller than a computer screen has room for at the far end of the hall: there he stands so much
 *  nearer (sprite px) that his face is seen. Settled as he comes up, so that a shaking room does not move him. */
let nearer = 0;
function comesNearer(s: Scene, feet: number, t: number): number {
  if (t > 2) return nearer;
  const m = s.ctx.getTransform();
  const top = -m.f / m.d;
  return (nearer = Math.round(Math.max(0, Math.min(112, SHADE_Y - 2 - (feet + FEET - top) * s.ratio))));
}
/** The floor splits from the point of his sword on, `p` of the way, `heat` 1 to 0. */
function fissure(c: Ctx, from: number, to: number, p: number, heat: number, seed: number, clock: number): void {
  const end = from + (to - from) * p;
  for (let y = from; y < end; y++) {
    const x = Math.round(5 * Math.sin(y * 0.09 + seed) + 3 * Math.sin(y * 0.31 + seed * 2));
    const w = 2 + Math.round(4 * hash(Math.floor(y / 3) + seed) * Math.min(1, (to - y) / 60));
    c.fillStyle = "rgba(14,8,10,0.92)";
    c.fillRect(x - w - 1, y, w * 2 + 3, 1);
    if (heat <= 0) continue;
    c.fillStyle = css(FIRE[Math.max(0, Math.min(4, Math.round(heat * 3.4 + (hash(Math.floor(y / 5) + Math.floor(clock * 8)) - 0.4))))]);
    c.fillRect(x - w + 1, y, w * 2 - 1, 1);
  }
}

// --- the torrent --------------------------------------------------------------------------------

/** Out of the point of his sword, `near` to `far` along the way there (px): in lumps that roll on. */
function pours(c: Ctx, tip: Vec2, to: Vec2, near: number, far: number, wide: number, clock: number, seed: number): void {
  const L = Math.max(1, Math.hypot(to.x - tip.x, to.y - tip.y));
  const [ux, uy] = [(to.x - tip.x) / L, (to.y - tip.y) / L];
  const step = 9;
  const roll = (clock * 330) % step;
  const n0 = Math.floor((clock * 330) / step);
  const lumps: { x: number; y: number; r: number; hot: number }[] = [];
  for (let d = near + roll; d < Math.min(L, far); d += step) {
    const id = Math.round((d - roll) / step) - n0;
    // Thin at the point of the sword, as broad as the line before long, ragged at its front.
    const open = Math.min(1, 0.18 + d / 95) * (far - d < 40 ? 0.45 + (0.55 * (far - d)) / 40 : 1);
    for (let j = 0; j < 3; j++) {
      const h = hash(seed + id * 3.7 + j * 11.1);
      const side = (h - 0.5) * 1.35 * wide * open;
      const up = -3 * hash(id * 1.9 + j) * open;
      lumps.push({ x: tip.x + ux * d - uy * side, y: tip.y + uy * d + ux * side * 0.8 + up, r: (3 + 8.5 * open) * (0.7 + 0.5 * hash(id * 5.3 + j)), hot: 1 - Math.abs(h - 0.5) * 1.5 });
    }
  }
  for (const [i, less, over] of [[0, -1.5, 0], [1, 0.4, 0], [2, 2.4, 0.15], [3, 4.6, 0.42], [4, 7, 0.66]] as const)
    for (const l of lumps) if (l.hot >= over && l.r - less > 0.8) disc(c, l.x, l.y, l.r - less, (l.r - less) * 0.84, css(FIRE[i]));
}
const tipOf = (mv: BossMove): Vec2 => {
  const [x, y] = PRINCE_AIMS[facing(mv)];
  return { x, y };
};
/** Looking away from us he stands before what he does. */
const away = (mv: BossMove): boolean => mv.aim.y < mv.from.y - 6;

// --- his court -----------------------------------------------------------------------------------

const courtOf = (units: readonly Unit[], u: Unit): Unit[] => units.filter((o) => o.master === u.uid && o.state !== "dead");
/** The circle of the oath: round her, and round him. */
function oath(c: Ctx, r: number, clock: number, lit: number): void {
  c.globalAlpha = lit;
  ring(c, r, BLOOD[0], 0, 1, 3);
  ring(c, r, BLOOD[2], 0.45, Math.floor(clock * 3), 2);
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * TAU + clock * 0.5;
    const [x, y] = [Math.round(Math.cos(a) * r), Math.round(Math.sin(a) * r * MARK_DEPTH)];
    c.fillStyle = css(BLOOD[0]);
    c.fillRect(x - 2, y - 2, 5, 4);
    c.fillStyle = css(BLOOD[3]);
    c.fillRect(x - 1, y - 1, 2, 2);
  }
  c.globalAlpha = 1;
}
/** Blood on its way from her bowl to his chest, drop after drop, in a high arc. */
function bloodRuns(s: Scene, from: Unit, to: Unit, mv: BossMove, t: number): void {
  atFeet(s, from.pos, (c) => {
    const [hx, hy] = PRIESTESS_HANDS[facing(mv)];
    const end = offset(from.pos, to.pos, s.ratio);
    end.y -= 58;
    const last = HEAL_TICKS - 4;
    for (let i = 0; i < 40; i++) {
      const born = HEAL_BEGINS - 6 + i * 1.1;
      const q = (t - born) / 11;
      if (q <= 0 || q >= 1 || born > last - 9) continue;
      const wave = 5 * Math.sin(i * 1.7 + q * 7);
      const x = hx + (end.x - hx) * q + wave * 0.6;
      const y = hy + (end.y - hy) * q - 46 * Math.sin(Math.PI * q) + wave * 0.4;
      const z = i % 3 === 0 ? 4 : 3;
      c.fillStyle = css(BLOOD[0]);
      c.fillRect(Math.round(x) - (z >> 1) - 1, Math.round(y) - (z >> 1) - 1, z + 2, z + 2);
      c.fillStyle = css(BLOOD[i % 4 === 0 ? 3 : 2]);
      c.fillRect(Math.round(x) - (z >> 1), Math.round(y) - (z >> 1), z, z);
    }
  });
}
function bomb(s: Scene, u: Unit, mv: BossMove, t: number): void {
  if (t < BOMB_LEAVES || t >= BOMB_LANDS) return;
  const q = (t - BOMB_LEAVES) / (BOMB_LANDS - BOMB_LEAVES);
  atFeet(s, mv.from, (c) => {
    const [x, y] = JESTER_THROWS[facing(mv)];
    const to = offset(mv.from, mv.mark!.pos, s.ratio);
    put(c, "jester_bomb", 16, 16, 8, 8, Math.floor(t / 2) % 4, x + (to.x - x) * q, y + (to.y - 4 - y) * q - 70 * 4 * q * (1 - q) * 0.8);
  });
}

// --- all of it ---------------------------------------------------------------------------------------

/** 1, 2; 3 to 5 in turn as long as it takes; 6, 7. `on`: the tick it happens. */
const held = (t: number, ticks: number, on: number, each = 4): number =>
  t < on * 0.3 ? 0 : t < on * 0.65 ? 1 : t < on ? 2 : t > ticks - 3 ? 7 : t > ticks - 7 ? 6 : 3 + (Math.floor((t - on) / each) % 3);
const STRIDE = 3;

function goesOff(o: Unit, on: Watch): void {
  const m = o.state === "dead" ? undefined : o.bossMove;
  on.once(`bang${o.uid}`, m?.id === "bomb_throw" && m.t >= BOMB_LANDS, () => {
    on.leave(m!.mark!.pos, 1.6, {
      ground: (c, _s, f) => {
        c.globalAlpha = f * 0.8;
        disc(c, 0, 0, 24, 12, "rgba(20,10,10,0.55)");
        ring(c, 26, FIRE[0], 0.5, on.seed, 2);
        c.globalAlpha = 1;
      },
      over: (c, s) => { const f = Math.floor(s / 0.07); if (f < 8) put(c, "jester_blast", 96, 96, 48, 66, f, 0, 0); },
    });
    on.shake(3);
  });
}

/** Those of his court that a Warlock has called (kits/calledDemons), who have no Prince. */
export const calledLook: Pick<RareLook, "watch" | "over"> = {
  watch: (u, _mv, on) => goesOff(u, on),
  over(s, u, mv, t) {
    if (mv?.id === "bomb_throw") bomb(s, u, mv, t);
    const to = mv?.id === "blood_heal" ? s.units.find((o) => o.uid === mv.wants) : undefined;
    if (to) bloodRuns(s, u, to, mv!, t);
  },
};

export const princeLook: RareLook = {
  clip(mv): Pose {
    const { id, t, ticks, over } = mv;
    if (id === "kneel") return ["kneel", held(t, ticks, KNEEL_SAYS)];
    if (id === "torrent") return ["torrent", t < 4 ? 1 : t < TORRENT_POURS ? turn(t, 5, 2, 2) : t < TORRENT_STOPS ? turn(t, 2, 4, 2) : t > ticks - 3 ? 7 : 6];
    if (id === "burning_step") {
      const goes = STEPS_GO.some((n) => t >= n && t < n + STEP_TICKS);
      if (goes) return ["dash", turn(t, 2, 3, 3)];
      const next = STEPS_GO.find((n) => t < n);
      const since = t - (STEPS_GO.filter((n) => n + STEP_TICKS <= t).pop() ?? -99) - STEP_TICKS;
      if (since < 5) return ["dash", 6];
      return ["dash", next === undefined ? 7 : next - t > 8 ? 1 : 2];
    }
    if (id === "blood_oath") return ["oath", held(t, ticks, OATH_SWORN)];
    if (id === "calls_bats") return ["flick", t < 4 ? 0 : t < FLICKS - 4 ? 1 : t < FLICKS ? 2 : t < FLICKS + 6 ? 3 + Math.floor((t - FLICKS) / 3) : t > ticks - 3 ? 7 : t > ticks - 6 ? 6 : 5];
    if (id === "sacrifice") return t < SACRIFICE_STANDS ? ["walk", Math.floor(t / STRIDE) % 8] : ["stab", t < SACRIFICE_STABS - 5 ? 1 : t < SACRIFICE_STABS ? 2 : t > ticks - 3 ? 7 : t > ticks - 6 ? 6 : turn(t - SACRIFICE_STABS, 3, 3, 3)];
    if (id === "duel") {
      if (over || t >= DUEL_ENDS) return ["duel", 7];
      if (t < DUEL_SHUTS + 8) return ["duel", t < 3 ? 0 : t < 6 ? 1 : t < 10 ? 2 : t < DUEL_SHUTS - 2 ? 3 : t < DUEL_SHUTS + 5 ? turn(t, 4, 4, 2) : 6];
      const lit = LUNGES.map((n) => n + LUNGE_LIT).find((n) => t < n + 9 && t > n - LUNGE_LIT);
      if (lit === undefined) return ["duel", 7];
      const d = t - lit;
      return ["attack2", d < -9 ? 0 : d < -4 ? 1 : d < 0 ? 2 : d < 3 ? 3 : d < 5 ? 4 : d < 7 ? 5 : 6];
    }
    // His shadow, his crown, his demons: an open hand with fire in it.
    const on = id === "fathers_shadow" ? SHADOW_GROWS : id === "crown_champion" ? CROWN_LEAVES : CALLS_AT;
    if (id === "fathers_shadow" && t >= SHADOW_STRIKES - 3) return ["kneel", t < SHADOW_STRIKES ? 2 : t > ticks - 3 ? 7 : t > ticks - 6 ? 6 : turn(t, 4, 3, 3)];
    return ["call", t < on * 0.4 ? 1 : t > ticks - 3 ? 7 : t > ticks - 6 ? 6 : 2 + (Math.floor(t / 3) % 4)];
  },

  faces: (mv) => (mv.id === "fathers_shadow" || mv.id.startsWith("calls_shields") || mv.id === "calls_jester" ? 0 : null),

  watch(u: Unit, mv: BossMove | undefined, on: Watch) {
    const { seed, ratio } = on;
    on.once("kneel", mv?.id === "kneel" && mv.t >= KNEEL_SAYS, () => {
      // His word goes out over the floor, and dust jumps where a knee comes down.
      on.leave(u.pos, 0.9, {
        ground: (c, s) => {
          for (const [k, i] of [[0, 3], [0.09, 1], [0.17, 0]] as const) {
            const q = clamp01((s - k) / 0.62);
            if (q > 0 && q < 1) ring(c, 30 + 330 * ease(q), FIRE[i], 0.25 + 0.6 * q, seed + k * 100, i === 3 ? 3 : 2);
          }
        },
      });
      for (const e of on.units) if (e.team !== u.team && e.state !== "dead" && e.effects.some((x) => x.once)) on.leave(e.pos, 0.6, { over: (c, s) => grit(c, s * 1000, { at: 60, n: 8, colors: [FLOOR_DUST, FIRE[1]], vx: 60, vy: 70, seed: seed + e.pos.x, spread: 14 }) });
      on.shake(5);
    });
    on.once("struck", mv?.id === "fathers_shadow" && mv.t >= SHADOW_STRIKES, () => {
      const m = mv!.mark!;
      const len = (m.to!.y - m.pos.y) * ratio;
      on.leave(m.pos, 3.4, {
        ground: (c, s, f) => {
          c.globalAlpha = f;
          fissure(c, TIP - 30 + nearer, len + 14, clamp01(s / 0.14), 1 - s / 1.5, seed % 7, s);
          c.globalAlpha = 1;
        },
        over: (c, s) => {
          for (let i = 0; i < 9; i++) grit(c, s * 1000, { at: 12 * i, y: 20 + ((len - 20) * i) / 8, n: 7, colors: [FLOOR_DUST, FIRE[2], FIRE[1]], vx: 120, vy: 130, seed: seed + i * 7, spread: 12, lie: 300 });
        },
        stand: Array.from({ length: 14 }, (_, i) => {
          const y = TIP - 20 + nearer + ((len - TIP - nearer + 26) * i) / 13;
          return { dy: y / ratio, draw: (c: Ctx, s: number) => {
            const q = (s - 0.02 - i * 0.012) / (0.55 + 0.4 * hash(i + seed));
            if (q > 0 && q < 1) flame(c, (hash(seed + i * 3) - 0.5) * 22, y, s + 5, i * 2.3 + seed, q < 0.6 ? 0 : q < 0.82 ? 1 : 2);
          } };
        }),
      });
      on.shake(9);
    });
    on.once("shuts", !!mv && ringOn(mv), () => on.shake(4));
    LUNGES.forEach((n, i) =>
      on.once(`lunge${i}`, mv?.id === "duel" && !mv.over && mv.t >= n + LUNGE_LIT, () => {
        const m = mv!.marks?.[0];
        if (!m) return;
        const to = offset(m.pos, m.to!, ratio);
        on.leave(m.pos, 0.32, { over: (c, s) => {
          // One thin line of fire, all the way across.
          const q = clamp01(s / 0.3);
          const L = Math.hypot(to.x, to.y);
          for (let d = 26; d < L; d += 2) {
            if (hash(d + seed) < q) continue;
            const w = Math.max(1, Math.round(5 * (1 - q) * Math.min(1, (L - d) / 40)));
            c.fillStyle = css(FIRE[Math.max(0, 4 - Math.floor(q * 4) - (d % 6 === 0 ? 1 : 0))]);
            c.fillRect(Math.round((to.x * d) / L), Math.round((to.y * d) / L - 26 - (w >> 1)), 3, w);
          }
        } });
        on.shake(2);
      })
    );
    STEPS_GO.forEach((n, i) =>
      on.once(`step${i}`, mv?.id === "burning_step" && mv.t >= n + 1, () => {
        const m = mv!.marks?.[i];
        if (!m) return;
        const to = offset(m.pos, m.to!, ratio);
        const N = Math.max(4, Math.round(Math.hypot(to.x, to.y) / 11));
        on.leave(m.pos, 0.95, { stand: Array.from({ length: N }, (_, j) => {
          const [x, y] = [(to.x * j) / (N - 1) + (hash(seed + j) - 0.5) * 9, (to.y * j) / (N - 1) + (hash(seed + j * 3) - 0.5) * 7];
          return { dy: y / ratio, draw: (c: Ctx, s: number) => {
            const q = (s - (0.22 * j) / N) / (0.35 + 0.35 * hash(j + seed));
            if (q > 0 && q < 1) flame(c, x, y, s + 3, j * 1.7 + seed, q < 0.5 ? 0 : q < 0.8 ? 1 : 2);
          } };
        }) });
        on.shake(2);
      })
    );
    on.once("stab", mv?.id === "sacrifice" && mv.t >= SACRIFICE_STABS, () => {
      const at = mv!.aim;
      on.leave(at, 0.9, { over: (c, s) => { grit(c, s * 1000, { at: 0, y: -14, n: 24, colors: [BLOOD[2], BLOOD[1], FIRE[2], BLOOD[3]], vx: 110, vy: 130, seed, spread: 9, lie: 200 }); } });
      on.shake(4);
    });
    on.once("crowned", mv?.id === "crown_champion" && mv.t >= CROWN_LANDS, () => {
      on.leave(mv!.aim, 0.6, { ground: (c, s) => { const q = clamp01(s / 0.45); if (q < 1) ring(c, 16 + 56 * ease(q), FIRE[3], 0.2 + 0.7 * q, seed, 3); } });
      on.shake(3);
    });
    on.once("sworn", mv?.id === "blood_oath" && mv.t >= OATH_SWORN, () => on.leave(u.pos, 0.8, { ground: (c, s) => { const q = clamp01(s / 0.7); if (q < 1) ring(c, 18 + 70 * ease(q), BLOOD[2], 0.15 + 0.75 * q, seed, 3); } }));
    // A piece of his crown springs off as he falls, and lies there.
    on.ends("alive", u.state !== "dead", () => {
      // (To the side where nobody stands on it.)
      const free = (way: number): number => Math.min(...on.units.filter((o) => o.state !== "dead").map((o) => Math.hypot(o.pos.x - u.pos.x - (way * 60) / on.ratio, (o.pos.y - u.pos.y - 14) * 1.4)), 120) - (Math.abs(u.pos.x + (way * 60) / on.ratio - 240) > 200 ? 200 : 0);
      const side = free(-1) > free(1) ? -1 : 1;
      on.leave(u.pos, 900, {
        over: (c, s) => {
          const q = clamp01((s - 0.55) / 0.55);
          if (q <= 0 || q >= 1) return;
          put(c, "crown_piece", 28, 20, 14, 18, Math.floor(s * 14) % 8, side * 60 * q, 12 * q - 88 * (1 - q) - 60 * q * (1 - q));
        },
        ground: (c, s) => {
          if (s < 1.1) return;
          const hop = s < 1.3 ? Math.round(6 * Math.sin(((s - 1.1) / 0.2) * Math.PI)) : 0;
          const glow = clamp01((s - 1.2) / 0.4) * (0.75 + 0.25 * Math.sin(s * 3));
          disc(c, side * 60, 10, 25, 11, `rgba(${FIRE[1]},${0.22 * glow})`);
          disc(c, side * 60, 10, 18, 8, `rgba(${FIRE[2]},${0.3 * glow})`);
          disc(c, side * 60, 10, 11, 5, `rgba(${FIRE[3]},${0.35 * glow})`);
          put(c, "crown_piece", 28, 20, 14, 18, s % 2.6 < 0.8 ? Math.floor(((s % 2.6) / 0.8) * 8) : 0, side * 60, 12 - hop);
        },
      });
    });

    // The court: a bomb goes off; somebody full of blood is home.
    for (const o of on.units) if (o.master === u.uid && o.defId === "court_jester") goesOff(o, on);
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks) {
      if (m.now) continue;
      if (m.to) atFeet(s, m.pos, (c) => void laneMark(c, m, s, m.kind === "shadow" ? "150,40,24" : HOT));
    }
    if (mv?.id === "fathers_shadow" && t < SHADOW_TICKS) {
      // His sword lies on the floor: whoever stands there stands on it.
      const f = shadeFrame(t);
      const low = comesNearer(s, mv.mark!.pos.y, t);
      atFeet(s, mv.mark!.pos, (c) => put(c, "father_shadow", SHADE_W, SHADE_H, SHADE_X, SHADE_Y, f, 0, low, SHADE_Y + 4));
    }
    if (mv && ringOn(mv)) atFeet(s, mv.caught!, (c) => { ring(c, DUEL_R * s.ratio, FIRE[0], 0, 1, 4); ring(c, DUEL_R * s.ratio, FIRE[2], 0.35, Math.floor(s.clock * 8), 2); });
    if (mv?.id === "torrent" && t >= TORRENT_POURS - 2) {
      const lane = mv.marks![1];
      const to = offset(lane.pos, lane.to!, s.ratio);
      atFeet(s, lane.pos, (c) => {
        // The floor is black, and glows, where it runs.
        const L = Math.hypot(to.x, to.y);
        const far = Math.min(1, ((t - TORRENT_POURS + 1) * TORRENT_RUNS * s.ratio) / L);
        for (let d = 0.12; d < far; d += 6 / L) disc(c, to.x * d + (hash(d * 91) - 0.5) * 8, to.y * d, 13 + 5 * hash(d * 37), 7, "rgba(24,10,10,0.28)");
      });
    }
    if (!mv && u.state === "dead") return;
    const court = courtOf(s.units, u);
    const nun = court.find((o) => o.defId === "blood_priestess");
    if (nun) for (const [o, r] of [[nun, 26], [u, 34]] as const) atFeet(s, o.pos, (c) => oath(c, r, s.clock, 0.85));
  },

  standing(s, u, mv, t) {
    const out: Standing[] = [];
    if (mv?.id === "fathers_shadow") {
      const f = shadeFrame(t);
      const low = comesNearer(s, mv.mark!.pos.y, t);
      out.push({ y: mv.mark!.pos.y + low / s.ratio, draw: () => atFeet(s, mv.mark!.pos, (c) => put(c, "father_shadow", SHADE_W, SHADE_H, SHADE_X, SHADE_Y, f, 0, low, 0, SHADE_Y + 4)) });
    }
    if (mv?.id === "duel" && mv.caught) {
      // One after the other they shoot up from the two sides, and go out the same way.
      const R = DUEL_R * s.ratio;
      const n = Math.round((TAU * R) / 8.5);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * TAU + 0.03 * Math.sin(i * 7);
        const late = Math.abs(Math.cos(a / 2 + TAU / 8)) * 6;
        const on = t - DUEL_SHUTS - late;
        const off = (mv.over ? t - mv.over.t : t - DUEL_ENDS) - 3 * hash(i);
        if (on < 0 || off > 6) continue;
        const [x, y] = [Math.cos(a) * R, Math.sin(a) * R * MARK_DEPTH];
        const size = on < 2 || off > 3 ? 2 : on < 4 || off > 0 ? 1 : hash(i * 3.1) < 0.3 ? 1 : 0;
        out.push({ y: mv.caught.y + y / s.ratio, draw: () => atFeet(s, mv.caught!, (c) => flame(c, x, y + 2, s.clock, i * 1.37, size)) });
      }
    }
    if (mv?.id === "torrent" && t >= TORRENT_AIMS && t < TORRENT_STOPS + 4) {
      out.push({ y: u.pos.y + (away(mv) ? -0.03 : 0.03), draw: () => atFeet(s, mv.from, (c) => {
        const tip = tipOf(mv);
        if (t < TORRENT_POURS) {
          // It gathers at the point of his sword.
          const q = (t - TORRENT_AIMS) / (TORRENT_POURS - TORRENT_AIMS);
          const r = 2 + 6 * q + (Math.floor(t / 2) % 2);
          for (const [i, less] of [[1, 0], [2, 1.5], [3, 3], [4, 5]] as const) if (r > less) disc(c, tip.x, tip.y, r - less, r - less, css(FIRE[i]));
          return;
        }
        const lane = mv.marks![1];
        const to = offset(lane.pos, lane.to!, s.ratio);
        // (It comes down from the height of his arm to the height of a belly.)
        to.y -= 16;
        const far = (t - TORRENT_POURS + 1) * TORRENT_RUNS * s.ratio;
        const near = t > TORRENT_STOPS ? (t - TORRENT_STOPS) * 90 : 0;
        pours(c, tip, to, near, far, mv.marks![1].r * s.ratio * 1.5, s.clock, seedOf(u.uid));
      }) });
    }
    return out;
  },

  over(s, u, mv, t) {
    // While it lasts he smoulders with what he took.
    if (u.state !== "dead" && u.rare?.fury)
      atFeet(s, u.pos, (c) => {
        for (let i = 0; i < 12; i++) {
          const q = (s.clock * (0.9 + 0.5 * hash(i)) + hash(i * 3.7)) % 1;
          c.fillStyle = css(FIRE[Math.max(1, 4 - Math.floor(q * 4))]);
          c.fillRect(Math.round((hash(i * 5.1 + Math.floor(s.clock * 0.9 + hash(i * 3.7))) - 0.5) * 58 + 3 * Math.sin(q * 6 + i)), Math.round(-14 - 92 * q), q < 0.5 ? 3 : 2, q < 0.5 ? 3 : 2);
        }
      });
    if (mv?.id === "crown_champion" && t >= CROWN_LEAVES && t < CROWN_LANDS) {
      const q = (t - CROWN_LEAVES) / (CROWN_LANDS - CROWN_LEAVES);
      const one = s.units.find((o) => o.uid === mv.wants);
      atFeet(s, u.pos, (c) => {
        const [x, y] = PRINCE_PALM[facing(mv)];
        const to = offset(u.pos, one?.pos ?? mv.aim, s.ratio);
        put(c, "crown_flies", 24, 24, 12, 12, Math.floor(t / 2) % 4, x + (to.x - x) * q, y + (to.y - (one ? spriteHeight(one.defId) : 50) - y) * q - 60 * Math.sin(Math.PI * q));
      });
    }
    for (const o of courtOf(s.units, u)) {
      const m = o.bossMove;
      const mt = m ? m.t + s.frac : 0;
      if (o.crowned) atFeet(s, o.pos, (c) => { const at = crownOf.get(o.uid); if (at) put(c, "champion_crown", 30, 22, 15, 21, Math.floor(s.clock * 9) % 6, at.x, at.y + (SITS[o.defId] ?? 8)); });
      if (m?.id === "blood_heal") bloodRuns(s, o, u, m, mt);
      if (m?.id === "bomb_throw") bomb(s, o, m, mt);
    }
  },
};
