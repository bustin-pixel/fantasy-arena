// The Ancient Automaton's big moves: a beam out of its eye that burns a line into the
// floor; it spins, fists out, through the room, and steam when it has overdone it; a fist on fire.
import type { BossMove, Vec2 } from "@/types";
import { dir8Index } from "@/assets/imageSprites";
import { picture } from "@/engine/EntrancePixels";
import { BEAM_FIRES, BEAM_LONG, BEAM_SWEEPS, FIST_BACK, FIST_FIRES, FIST_OUT, SPIN_LIT, SPIN_R, STEAM_TICKS } from "@/engine/kits/rares/beats";
import { beamWay, fistAt } from "@/engine/kits/rares/automaton";
import { toWall } from "@/engine/kits/rares/moves";
import { atFeet, clamp01, css, danger, disc, dust, ease, grit, hash, laneMark, MARK_DEPTH, offset, pixelLine, ring, slice, TAU, turn, type Ctx, type RareLook, type Rgb, type Scene } from "./core";

const HOT: Rgb[] = [[255, 251, 230], [253, 224, 120], [255, 150, 40], [206, 66, 22], [96, 24, 16]];
const STEAM: Rgb = [206, 200, 196];
const STEAMS = ["#d8d2cc", "#b4aca8", "#8e8684"];
const BRASS: Rgb[] = [[211, 160, 74], [168, 112, 42], [255, 216, 107], [90, 40, 13]];
/** Where its eyes are as the beam leaves them, from its feet, in each of the eight views. */
const EYE = [[0, -56], [18, -62], [26, -71], [18, -80], [0, -79], [-18, -78], [-26, -71], [-18, -64]];
/** Its right wrist: pointing, thrown up as the fist leaves, and held out for it to come home. */
const AIMS = [[-26, -36], [6, -33], [34, -41], [43, -57], [26, -67], [-27, -68], [-34, -68], [-43, -53]];
const KICKS = [[-35, -59], [-13, -52], [17, -52], [36, -63], [35, -73], [13, -86], [-17, -87], [-36, -78]];
const WAITS = [[-27, -36], [5, -33], [33, -41], [43, -56], [27, -66], [-26, -68], [-33, -68], [-43, -54]];

const puffs = (c: Ctx, sec: number, n: number, wide: number, foot: number, high: number, seed: number, strength: number): void => {
  for (let i = 0; i < n; i++) {
    const v = sec / 1.05 + hash(seed + i * 3.1);
    const q = v % 1;
    const x = (hash(seed + i * 5.3 + Math.floor(v)) - 0.5) * wide * (1 + q);
    const r = (4 + 7 * q) * strength;
    c.globalAlpha = 0.62 * clamp01(q * 6) * (1 - q) * strength + 0.1 * (1 - q);
    disc(c, x, foot - high * q, r, r * 0.8, STEAMS[i % 3]);
    disc(c, x - r * 0.3, foot - high * q - r * 0.3, r * 0.5, r * 0.35, "#f0ece6");
  }
  c.globalAlpha = 1;
};

const facing = (mv: BossMove): number => dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
const at = (of: readonly (readonly number[])[], mv: BossMove): Vec2 => ({ x: of[facing(mv)][0], y: of[facing(mv)][1] });
/** Where the beam meets the wall at tick `t`, from his feet (sprite px). */
const endOf = (s: Scene, mv: BossMove, t: number) => offset(mv.from, toWall(mv.from, beamWay(mv, t), BEAM_LONG), s.ratio);

export const automatonLook: RareLook = {
  clip({ id, t, hop, ticks }) {
    if (id === "sweeping_beam") return ["beam", t < 6 ? 0 : t < BEAM_FIRES ? 1 : t < BEAM_FIRES + BEAM_SWEEPS ? turn(t, 2, 2, 2) : t < ticks - 4 ? 1 : 0];
    if (id === "overclock") {
      if (hop === 0 && t < STEAM_TICKS) return ["steam", t < 5 ? 0 : turn(t, 3, 1, 2)];
      // Up to speed, then too fast to follow.
      const run = t - (hop === 0 ? STEAM_TICKS : 0);
      return ["spin", (run < SPIN_LIT && hop === 0 ? Math.floor((run * run) / 11) : run) % 8];
    }
    if (id === "overheats") return ["overheat", t < 4 ? 0 : t < ticks - 6 ? turn(t, 6, 1, 2) : 3];
    const back = FIST_FIRES + FIST_OUT + FIST_BACK;
    return ["fist", t < 5 ? 0 : t < FIST_FIRES ? 1 : t < FIST_FIRES + 4 ? 2 : t < back - 1 ? 3 : t < back + 4 ? 4 : 5];
  },

  watch(u, mv, on) {
    const { seed } = on;
    on.once("beams", mv?.id === "sweeping_beam" && mv.t >= BEAM_FIRES, () => on.shake(4));
    const runs = mv?.id === "overclock" && mv.t >= mv.air![0];
    for (let i = 0; i < 3; i++)
      on.once(`run${i}`, runs && mv!.hop === i, () => {
        on.leave(mv!.from, 0.7, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 12, r: 44, color: STEAM, life: 640, seed: seed + i }) });
        on.shake(3);
      });
    for (const e of on.units)
      on.once(`cut${e.uid}`, runs && !!mv!.struck?.includes(e.uid), () => on.leave(e.pos, 0.6, { over: (c, s) => grit(c, s * 1000, { at: 0, y: -26, n: 18, colors: HOT.slice(0, 3), vx: 130, vy: 90, seed: seed + e.pos.x, spread: 6 }) }));
    on.once("stops", mv?.id === "overheats", () => {
      on.leave(u.pos, 0.9, { over: (c, s) => dust(c, s * 1000, { at: 0, n: 16, r: 58, color: STEAM, life: 820, seed, up: 22 }) });
      on.shake(4);
    });
    on.once("fires", mv?.id === "rocket_fist" && mv.t >= FIST_FIRES, () => {
      const w = at(KICKS, mv!);
      on.leave(u.pos, 0.6, { over: (c, s) => { dust(c, s * 1000, { at: 0, x: w.x, y: w.y, n: 9, r: 24, color: STEAM, seed }); grit(c, s * 1000, { at: 0, x: w.x, y: w.y, n: 16, colors: HOT.slice(0, 4), vx: 90, vy: 60, seed, spread: 4 }); } });
      on.shake(4);
    });
    on.once("hits", mv?.id === "rocket_fist" && !!mv.struck?.length, () => {
      const e = on.units.find((o) => o.uid === mv!.struck![0]);
      if (e) on.leave(e.pos, 0.6, { over: (c, s) => { ring(c, 12 + 32 * ease(s / 0.25), HOT[1], 0.2 + 2.4 * s, seed, 3); grit(c, s * 1000, { at: 0, y: -24, n: 20, colors: [...BRASS, HOT[1]], vx: 110, vy: 110, seed, spread: 8 }); } });
      on.shake(6);
    });
    on.once("back", mv?.id === "rocket_fist" && mv.t >= FIST_FIRES + FIST_OUT + FIST_BACK, () => {
      const w = at(WAITS, mv!);
      on.leave(u.pos, 0.5, { over: (c, s) => grit(c, s * 1000, { at: 0, x: w.x, y: w.y, n: 12, colors: HOT.slice(0, 3), vx: 80, vy: 60, seed: seed + 3, spread: 4 }) });
    });
  },

  ground(s, u, mv, t, marks) {
    for (const m of marks)
      atFeet(s, m.pos, (c) => {
        if (m.to) return laneMark(c, m, s, m.kind === "fist" ? "255,150,40" : "214,62,34");
        const R = BEAM_LONG * s.ratio;
        const p = t < BEAM_FIRES ? clamp01(t / BEAM_FIRES) : 1;
        const { way, half } = m.arc!;
        // (No farther than the walls.)
        c.save();
        c.beginPath();
        const x0 = (s.room.x0 - m.pos.x) * s.ratio;
        const x1 = (s.room.x1 - m.pos.x) * s.ratio;
        const y0 = (s.room.y0 - m.pos.y - 26) * s.ratio;
        c.rect(x0, y0, x1 - x0, 1200);
        c.clip();
        danger(c, slice(R, way, half), [Math.min(R, -y0) , R * MARK_DEPTH], p, 0.85 * clamp01(t / 4), "236,108,30");
        c.restore();
      });
    if (mv?.id === "sweeping_beam" && t >= BEAM_FIRES)
      atFeet(s, u.pos, (c) => {
        // What it has burnt into the floor, along the wall and up to where it is.
        const now = Math.min(t, BEAM_FIRES + BEAM_SWEEPS);
        const line = [];
        for (let q = BEAM_FIRES; q < now; q++) line.push({ q, ...endOf(s, mv, q) });
        line.push({ q: now, ...endOf(s, mv, now) });
        for (const [w, old] of [[6, 1e3], [4, 15], [3, 8], [2, 3]] as const) {
          c.fillStyle = w === 6 ? "#120b0a" : css(HOT[w === 4 ? 3 : w === 3 ? 2 : 1]);
          pixelLine(c, line.filter((p) => t - p.q <= old).map((p) => [p.x - w / 2, p.y - w / 2]), w, true);
        }
      });
    if (mv?.id === "overheats")
      atFeet(s, u.pos, (c) => {
        disc(c, 0, 0, 44, 21, `rgba(${HOT[3]},0.16)`);
        disc(c, 0, 0, 31, 14, `rgba(${HOT[2]},0.18)`);
      });
  },

  over(s, u, mv, t) {
    if (!mv) return;
    atFeet(s, u.pos, (c) => {
      if (mv.id === "sweeping_beam") {
        const eye = at(EYE, mv);
        if (t < BEAM_FIRES) {
          // It fills: light from all round into one spot.
          const q = clamp01(t / BEAM_FIRES);
          for (let i = 0; i < 14; i++) {
            const v = (t / 11 + i / 14) % 1;
            const a = hash(i * 3.3) * TAU;
            const d = 30 * (1 - v) + 3;
            c.fillStyle = css(HOT[v > 0.6 ? 0 : 2]);
            c.fillRect(Math.round(eye.x + Math.cos(a) * d), Math.round(eye.y + Math.sin(a) * d), 2, 2);
          }
          disc(c, eye.x, eye.y, 2 + 5 * q, 2 + 5 * q, css(HOT[2]));
          disc(c, eye.x, eye.y, 1 + 3 * q, 1 + 3 * q, css(HOT[0]));
          return;
        }
        if (t > BEAM_FIRES + BEAM_SWEEPS) return;
        const e = endOf(s, mv, t);
        const w = clamp01((t - BEAM_FIRES) / 2) * clamp01((BEAM_FIRES + BEAM_SWEEPS - t) / 3);
        const shake = Math.floor(t) % 2;
        for (const [ink, wide] of [[HOT[3], 9 + shake], [HOT[2], 7], [HOT[1], 4 + shake], [HOT[0], 2]] as const) {
          const W = Math.max(1, Math.round(wide * w));
          c.fillStyle = css(ink);
          if (ink === HOT[3]) c.globalAlpha = 0.65;
          pixelLine(c, [[eye.x - W / 2, eye.y - W / 2], [e.x - W / 2, e.y - 6 - W / 2]], W, true);
          c.globalAlpha = 1;
        }
        disc(c, eye.x, eye.y, 6, 6, css(HOT[1]));
        disc(c, eye.x, eye.y, 4, 4, css(HOT[0]));
        disc(c, e.x, e.y - 5, 12, 8, css(HOT[2]));
        disc(c, e.x, e.y - 5, 7, 5, css(HOT[0]));
        for (let i = 0; i < 10; i++) {
          const v = (t / 7 + hash(i * 2.7)) % 1;
          const a = -Math.PI * hash(i * 9.1 + Math.floor(t / 7 + hash(i * 2.7)));
          c.fillStyle = css(HOT[v < 0.4 ? 0 : 2]);
          c.fillRect(Math.round(e.x + Math.cos(a) * 34 * v), Math.round(e.y - 6 + Math.sin(a) * 30 * v + 18 * v * v), 2, 2);
        }
        return;
      }
      if (mv.id === "overclock") {
        const run = t - (mv.hop === 0 ? STEAM_TICKS : 0);
        if (run < 0) return puffs(c, t / 20, 12, 60, -30, 62, 3, clamp01(t / 8));
        // The way its fists go: strokes that chase each other round it.
        const R = SPIN_R * s.ratio;
        const speed = clamp01(run / SPIN_LIT);
        for (let i = 0; i < 3; i++)
          for (let j = 0; j < 11; j++) {
            const a = run * (0.35 + 0.55 * speed) + (i / 3) * TAU - j * 0.09;
            c.globalAlpha = (1 - j / 11) * (0.35 + 0.65 * speed);
            c.fillStyle = css(j < 3 ? HOT[0] : j < 7 ? BRASS[2] : BRASS[0]);
            const w = j < 5 ? 3 : 2;
            c.fillRect(Math.round(Math.cos(a) * R), Math.round(-40 + Math.sin(a) * R * 0.42), w, w);
          }
        c.globalAlpha = 1;
        if (run < SPIN_LIT) return;
        const back = offset(mv.aim, mv.from, 1);
        const L = Math.max(1, Math.hypot(back.x, back.y));
        for (let i = 0; i < 14; i++) {
          const v = (t / 5 + hash(i * 3.9)) % 1;
          const d = 12 + 70 * v;
          c.fillStyle = css(HOT[v < 0.35 ? 0 : v < 0.7 ? 1 : 3]);
          c.fillRect(Math.round((back.x / L) * d + (hash(i * 5.1) - 0.5) * 36), Math.round((back.y / L) * d - 4 - 12 * hash(i * 7.7) + 10 * v * v), 2, 2);
        }
        return;
      }
      if (mv.id === "overheats") return puffs(c, t / 20, 14, 66, -34, 66, 9, clamp01((mv.ticks - t) / 12));
      if (mv.id !== "rocket_fist") return;
      const wrist = at(t < FIST_FIRES ? AIMS : t < FIST_FIRES + FIST_OUT ? KICKS : WAITS, mv);
      if (t < FIST_FIRES) {
        const q = clamp01(t / FIST_FIRES);
        for (let i = 0; i < 7; i++) {
          const v = (t / 9 + hash(i * 3)) % 1;
          c.globalAlpha = q * (1 - v);
          disc(c, wrist.x + (hash(i * 5) - 0.5) * 14, wrist.y - 16 * v, 2 + 3 * v, 2 + 2 * v, STEAMS[i % 3]);
        }
        c.globalAlpha = 1;
        return;
      }
      const p = fistAt(t);
      if (p <= 0 || t > FIST_FIRES + FIST_OUT + FIST_BACK) return;
      const to = offset(mv.from, mv.aim, s.ratio);
      const f = { x: wrist.x + (to.x - wrist.x) * p, y: wrist.y + (to.y - 18 - wrist.y) * p };
      const L = Math.max(1, Math.hypot(to.x - wrist.x, to.y - 18 - wrist.y));
      const [ux, uy] = [(to.x - wrist.x) / L, (to.y - 18 - wrist.y) / L];
      disc(c, to.x * p, to.y * p, 12, 5, "rgba(8,5,8,0.45)");
      // Out on fire; home on a thread of smoke.
      const out = t < FIST_FIRES + FIST_OUT;
      for (let i = 10; i > 0; i--) {
        const w = (out ? 8 : 4) * (1 - i / 12);
        disc(c, f.x - ux * (12 + i * 5) + Math.sin(t * 3 + i) * 1.5, f.y - uy * (12 + i * 5), w, w * 0.85, out ? css(HOT[i > 7 ? 3 : i > 3 ? 2 : 1]) : STEAMS[i % 3]);
      }
      const img = picture("ancient_automaton_fist");
      const cell = img ? img.naturalHeight : 0;
      if (img && cell) c.drawImage(img, dir8Index(ux, uy) * cell, 0, cell, cell, Math.round(f.x - cell / 2), Math.round(f.y - cell / 2), cell, cell);
      else {
        disc(c, f.x, f.y, 9, 9, "#170a05");
        disc(c, f.x, f.y, 8, 8, css(BRASS[1]));
        disc(c, f.x - 2, f.y - 2, 4, 4, css(BRASS[2]));
      }
    });
  },
};
