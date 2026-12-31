// ============================================================================
// The Orc's War Cry (kits/orc): he throws back his head and roars, the floor shakes outward
// from under him in rings, and as they come by everybody on his side is on fire for the
// fight: short strokes of heat go up round them for as long as it lasts.
// The Berserker's Last Stand (kits/berserker) goes the same way, in the red of blood and close about
// him: one roar, two rings, and he burns for as long as nothing can kill him; at Legendary twice as high.
// Presentation only: it goes by the simulation's clock and never writes to it.
// ============================================================================
import type { BattleSnapshot, Unit } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import { clamp01, hash } from "@/engine/EntrancePixels";
import { ROAR_TICKS } from "@/engine/kits/orc";
import { RAGE_ROAR, undying } from "@/engine/kits/berserker";
import { inSpritePixels } from "@/engine/PixelPass";
import { SEC_PER_TICK } from "@/utils/constants";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
const FEET = 26;
/** The heat of it, light to dark. */
const HEAT = ["#ffe9b0", "#ffc04a", "#f0861e", "#a83c10"] as const;
const BLOOD = ["#ffb39a", "#f2503a", "#b81d1a", "#6b0d10"] as const;
type Inks = typeof HEAT | typeof BLOOD;
const raging = (u: Unit): boolean => u.defId === "berserker";
const inksOf = (u: Unit): Inks => (raging(u) ? BLOOD : HEAT);
const roarFor = (u: Unit): number => (raging(u) ? RAGE_ROAR : ROAR_TICKS);
/** The rings on the floor: how far they go (field units), how long one takes, and how long after the one before. */
const FAR = 250;
const NEAR = 120;
const RING_SEC = 0.62;
const NEXT_SEC = 0.13;
const RINGS = 3;
const SPEED = FAR / RING_SEC;
const SLANT = 0.55;

interface Cry {
  uid: string;
  at: number;
  x: number;
  y: number;
  far: number;
  inks: Inks;
}
let cries: Cry[] = [];
/** Since when it has been in them, how strong it burns now (0..1). */
const hot = new Map<string, { from: number; heat: number }>();
let lastTick = -1;
let lastWall = -Infinity;

/** Once a frame, before anybody is drawn. */
export function observeCries(snap: BattleSnapshot, now: number): void {
  const fresh = snap.tick < lastTick || now - lastWall > 1;
  if (fresh) {
    cries = [];
    hot.clear();
  }
  const dt = fresh ? 0 : now - lastWall;
  [lastTick, lastWall] = [snap.tick, now];
  cries = cries.filter((c) => now - c.at < RING_SEC + NEXT_SEC * RINGS);
  for (const u of snap.units) {
    if (u.raised?.roars && !cries.some((c) => c.uid === u.uid)) cries.push({ uid: u.uid, at: now - (roarFor(u) - u.raised.roars) * SEC_PER_TICK, x: u.pos.x, y: u.pos.y, far: raging(u) ? NEAR : FAR, inks: inksOf(u) });
    const on = snap.phase === "battle" && u.state !== "dead" && (!!u.raised?.rage || u.effects.some((e) => e.type === "war_cry"));
    let h = hot.get(u.uid);
    if (!h) {
      if (!on) continue;
      // (It gets to them as the first ring does.)
      const by = u.raised?.rage ? undefined : cries.find((c) => c.inks === HEAT && snap.units.some((o) => o.uid === c.uid && o.team === u.team));
      h = { from: by ? by.at + Math.min(RING_SEC, Math.hypot(u.pos.x - by.x, u.pos.y - by.y) / SPEED) : now, heat: 0 };
      hot.set(u.uid, h);
    }
    if (now < h.from) continue;
    h.heat = clamp01(h.heat + (on ? 5 : -3) * dt);
    if (!on && h.heat === 0) hot.delete(u.uid);
  }
}

/** The picture he roars in, or null; `art`: whose strips he is drawn from. A body that has none of its own holds the axe high. */
export function roarOf(u: Unit, art: string, dir: number): { clip: string; frame: number } | null {
  const r = u.raised;
  if (!r || u.state === "dead" || (!r.roars && !(r.casts === "war_cry" && u.castTicks > 0))) return null;
  const own = !!getMoveFrame(art, dir, "roar", 0);
  if (!r.roars) {
    const p = 1 - u.castTicks / Math.max(1, u.castTicksMax);
    return own ? { clip: "roar", frame: Math.min(2, Math.floor(p * 3)) } : { clip: "attack", frame: Math.min(HIGH, Math.floor(p * 3)) };
  }
  if (!own) return { clip: "attack", frame: HIGH };
  return { clip: "roar", frame: r.roars <= 2 ? 7 : r.roars === roarFor(u) ? 3 : 4 + (Math.floor((roarFor(u) - r.roars) / 2) % 3) };
}
const HIGH = 1;

/** On the floor, under everybody. */
export function drawCries(ctx: Ctx, k: number, now: number): void {
  for (const c of cries) {
    const field = ctx.getTransform().a / k;
    inSpritePixels(ctx, k, c.x, c.y + FEET, (g) => {
      for (let i = 0; i < (c.far === FAR ? RINGS : 2); i++) {
        const t = (now - c.at - i * NEXT_SEC) / RING_SEC;
        if (t <= 0 || t >= 1) continue;
        ring(g, (18 + (c.far - 18) * t) * field, t, i, c.inks);
      }
    });
  }
}
/** Broken, thinner and darker the farther out it is. */
function ring(g: Ctx, rx: number, t: number, i: number, inks: Inks): void {
  const n = Math.ceil(rx * TAU * 0.9);
  const thick = t < 0.35 ? 3 : t < 0.7 ? 2 : 1;
  const ink = inks[Math.min(3, Math.floor(t * 3.4) + (i ? 1 : 0))];
  let [px, py] = [NaN, NaN];
  for (let j = 0; j < n; j++) {
    const a = (j / n) * TAU;
    const [x, y] = [Math.round(Math.cos(a) * rx), Math.round(Math.sin(a) * rx * SLANT)];
    if (x === px && y === py) continue;
    [px, py] = [x, y];
    // Gaps, more and more of them; and at the very end only every other pixel.
    if (hash(Math.floor((a / TAU) * 34) + i * 41.7) < 0.12 + 0.55 * t || (t > 0.8 && (x + y) & 1)) continue;
    g.fillStyle = inks === BLOOD ? "#2a0507" : "#3b1408";
    g.fillRect(x, y + thick, 1, 1);
    g.fillStyle = ink;
    g.fillRect(x, y, 1, thick);
  }
}

/** What comes out of his mouth: short strokes all round his head, farther and farther out. `head`: how high over
 *  his feet it is, in sprite pixels. */
export function drawRoar(ctx: Ctx, k: number, u: Unit, head: number, now: number): void {
  const c = cries.find((q) => q.uid === u.uid);
  if (!c || !u.raised?.roars) return;
  const t = now - c.at;
  inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
    for (let w = 0; w < 2; w++) {
      const p = (t / 0.26 + w * 0.5) % 1;
      const r = 15 + 13 * p;
      for (let i = 0; i < 11; i++) {
        const a = -Math.PI * 1.12 + (i / 10) * Math.PI * 1.24 + (w ? 0.17 : 0);
        const long = p < 0.5 ? 4 : p < 0.8 ? 3 : 1;
        g.fillStyle = c.inks[p < 0.35 ? 0 : p < 0.7 ? 1 : 2];
        for (let j = 0; j < long; j++) g.fillRect(Math.round(Math.cos(a) * (r + j)), Math.round(Math.sin(a) * (r + j) * 0.9) - head, 1, 1);
      }
    }
  });
}

/** Round whoever has heard it: behind them before them, and before them after. */
export function drawHeat(ctx: Ctx, k: number, u: Unit, front: boolean, now: number): void {
  const h = hot.get(u.uid);
  if (!h || h.heat <= 0 || u.state === "dead") return;
  const seed = hash(u.uid.length * 7.3 + u.uid.charCodeAt(u.uid.length - 1));
  const still = prefersReducedMotion();
  const wide = 13 * Math.max(1, u.radius / 32);
  // (Nothing can kill him; and at Legendary he takes his life back.)
  const [inks, high, many] = [inksOf(u), undying(u) ? 46 : 30, undying(u) ? 32 : 20];
  inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
    for (let i = 0; i < many; i++) {
      const life = (still ? 0 : now * 1.5) + hash(i * 5.9 + seed);
      const p = life % 1;
      const a = hash(i * 3.3 + Math.floor(life) * 7.1 + seed) * TAU;
      if (Math.sin(a) > 0 !== front || hash(i * 11.3 + seed) > h.heat) continue;
      const x = Math.round(Math.cos(a) * wide);
      const y = Math.round(Math.sin(a) * wide * 0.36 - 1 - high * p);
      const long = p < 0.15 ? 3 : p < 0.7 ? 6 : 3;
      for (let j = 0; j < long; j++) {
        g.fillStyle = inks[Math.min(3, (p > 0.6 ? 2 : 1) + (j > long / 2 ? 1 : 0) - (j === 0 && p < 0.5 ? 1 : 0))];
        g.fillRect(x, y + j, j > 0 && j < long - 2 && i % 3 === 0 ? 2 : 1, 1);
      }
    }
  });
}
