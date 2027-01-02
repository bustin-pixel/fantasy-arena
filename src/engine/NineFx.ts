// ============================================================================
// The Epic and Legendary moves of the four Mages, the Assassin, the Rogue, the Trickster, the Holy
// Knight and the Priest, as far as they are on a body or go off in one moment (what lies on the floor
// or hangs over it: engine/PatchFx).
//   nineOf    — the picture somebody makes such a move in, from strips of its own.
//   the rest  — bursts, slashes, ice, dials, light.
// Presentation only: it goes by the simulation's clock and never writes to it.
// ============================================================================
import type { AbilityId, BattleSnapshot, Unit, VfxLook } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import { clamp01, clump, hash } from "@/engine/EntrancePixels";
import { BLOW_TICKS } from "@/engine/kits/assassin";
import { ASHES } from "@/engine/kits/fireMage";
import { FLASK_TICKS } from "@/engine/kits/rogue";
import { CLONE, DEMON, DEMON_FALL_SEC, DEMON_SEC } from "@/engine/kits/trickster";
import { inSpritePixels } from "@/engine/PixelPass";
import { HIT_FLASH_TICKS, SEC_PER_TICK, secToTicks } from "@/utils/constants";

type Ctx = CanvasRenderingContext2D;
const TAU = Math.PI * 2;
const FEET = 26;
const SLANT = 0.8;

const FIRE = ["#fff3b8", "#ffc23c", "#f2711c", "#a32c10", "#4a1410"] as const;
const ICE = ["#ffffff", "#d6f1ff", "#8fcdf0", "#4a8fc2", "#234f78"] as const;
const TIME = ["#f5f0ff", "#c9b3ff", "#8f6be8", "#4d3199", "#22154a"] as const;
const LIGHT = ["#ffffff", "#fff3c4", "#f5cf6b", "#a8781f", "#5c3d10"] as const;
const BLOOD = ["#ffffff", "#ffb3a6", "#e23a2e", "#8f1414", "#3d0a0c"] as const;
/** Edge first, then dark to light (EntrancePixels.clump). */
const FLAMES = ["#4a1410", "#a32c10", "#f2711c", "#ffc23c", "#fff3b8"] as const;
const SOOT = ["#120f14", "#231d26", "#3a313d", "#574b58", "#7a6c78"] as const;
const DUSK = ["#0d0b16", "#191428", "#2a2142", "#43356a", "#6a58a0"] as const;

/** So long each of them is to be seen, in seconds. */
const LASTS: Partial<Record<VfxLook, number>> = {
  blast: 0.62, rebirth: 0.95, ice_shield: 0.4, frozen: 2, warp: 0.9, rehide: 0.55, death_blow: 0.42, cleansed: 0.75, prayer: 0.95,
};
interface Burst {
  look: VfxLook;
  at: number;
  x: number;
  y: number;
  uid?: string;
  r: number;
  way: number;
  seed: number;
}
let bursts: Burst[] = [];
const seen = new Set<string>();
/** The Priest's song: the beats still running out. */
let beats: { at: number; x: number; y: number }[] = [];
const sung = new Map<string, number>();
let lastTick = -1;
let lastWall = -Infinity;

/** Once a frame, before anybody is drawn. */
export function observeNine(snap: BattleSnapshot, now: number): void {
  if (snap.tick < lastTick || now - lastWall > 1) {
    [bursts, beats] = [[], []];
    seen.clear();
    sung.clear();
  }
  [lastTick, lastWall] = [snap.tick, now];
  bursts = bursts.filter((b) => now - b.at < LASTS[b.look]!);
  beats = beats.filter((b) => now - b.at < 1.1);
  for (const v of snap.vfx) {
    if (!v.look || !LASTS[v.look] || seen.has(v.id)) continue;
    seen.add(v.id);
    bursts.push({ look: v.look, at: now, x: v.pos.x, y: v.pos.y, uid: v.uid, r: v.r ?? 0, way: v.to ? Math.atan2(v.pos.y - v.to.y, v.pos.x - v.to.x) : 0, seed: hash(v.pos.x * 1.9 + v.pos.y) * 71 });
  }
  for (const u of snap.units) {
    const left = u.state === "dead" ? 0 : u.raised?.hymn ?? 0;
    const beat = Math.ceil((left * SEC_PER_TICK) / 0.5);
    if (left && sung.get(u.uid) !== beat) beats.push({ at: now, x: u.pos.x, y: u.pos.y });
    if (left) sung.set(u.uid, beat);
    else sung.delete(u.uid);
  }
  for (const b of bursts) {
    const u = b.uid && b.look !== "blast" && b.look !== "death_blow" ? snap.units.find((q) => q.uid === b.uid) : undefined;
    if (u) [b.x, b.y] = [u.pos.x, u.pos.y];
  }
}

/** The Trickster's Decoy: it tears itself up out of the shadow, roars at them, and falls in on itself when its time is up. */
function demonOfShadow(u: Unit, own: (clip: string, frame: number) => { clip: string; frame: number } | null): { clip: string; frame: number } | null {
  const [age, RISE, ROAR, FALL] = [secToTicks(DEMON_SEC) - u.recloakTimer, 10, 20, secToTicks(DEMON_FALL_SEC)];
  if (u.recloakTimer <= FALL) return own("death", Math.min(7, Math.floor(((FALL - u.recloakTimer) / FALL) * 8)));
  if (age < RISE) return own("rise", Math.floor((age / RISE) * 8));
  if (age < RISE + ROAR) return own("taunt", Math.floor(((age - RISE) / ROAR) * 8));
  return u.hitFlash > 0 ? own("hurt", Math.min(7, Math.floor((1 - u.hitFlash / HIT_FLASH_TICKS) * 8))) : null;
}
const CASTS: ReadonlySet<AbilityId> = new Set<AbilityId>(["blizzard", "thundercloud", "time_warp"]);
/** The picture it makes its move in, or null; `art`: whose strips it is drawn from. Nothing for a body without such strips, but for the ashes. */
export function nineOf(u: Unit, art: string, dir: number, now: number): { clip: string; frame: number } | null {
  const own = (clip: string, frame: number) => (getMoveFrame(art, dir, clip, 0) ? { clip, frame } : null);
  if (u.defId === DEMON && u.state !== "dead") return demonOfShadow(u, own);
  const r = u.raised;
  if (!r || u.state === "dead") return null;
  if (r.ashes !== undefined) {
    if (r.ashes < ASHES.down) return { clip: "death", frame: Math.floor((r.ashes / ASHES.down) * 8) };
    return own("cast", r.ashes < ASHES.over - 6 ? 4 : 6);
  }
  const p = u.castTicksMax > 0 && u.castTicks > 0 ? 1 - u.castTicks / u.castTicksMax : null;
  if (p !== null && r.casts && CASTS.has(r.casts)) return own("cast", p < 0.12 ? 1 : p < 0.25 ? 2 : p > 0.93 ? 6 : 3 + (Math.floor(now * 9) % 3));
  if (p !== null && r.casts === "toxic_cloud") return own("throw", p < 0.5 ? 1 : 2);
  if (r.flask) return own("throw", Math.min(7, 3 + Math.floor((r.flask.t / FLASK_TICKS) * 5)));
  if (p !== null && r.casts === "death_blow") return own("execute", p < 0.4 ? 1 : 2);
  if (r.blow?.left) return own("execute", Math.min(7, 3 + Math.floor((1 - r.blow.left / BLOW_TICKS) * 5)));
  if (p !== null && r.casts === "holy_ground") return own("plant", p < 0.3 ? 1 : p < 0.5 ? 2 : p < 0.62 ? 3 : p < 0.94 ? 4 + (Math.floor(now * 7) & 1) : 6);
  if (r.hymn || (p !== null && r.casts === "great_hymn")) return own("hymn", Math.floor(now * 7) % 8);
  return null;
}
/** Burnt down to a heap: there is no body to draw. */
export const inAshes = (u: Unit): boolean => u.state !== "dead" && u.raised?.ashes !== undefined && u.raised.ashes >= ASHES.down && u.raised.ashes < ASHES.burst + 1;
/** A shadow of him is dark, and you can see through it. */
export const shadowTint = (u: Unit): { color: string; a: number; alpha: number } | null => (u.defId === CLONE ? { color: "#2b1f55", a: 0.66, alpha: 0.86 } : null);
/** Whom it means to end: he bends over them. */
export const blowFalls = (u: Unit): { x: number; y: number } | null => (u.state !== "dead" && u.raised?.blow && (u.raised.blow.left || u.castTicks > 0) ? u.raised.blow : null);

const dot = (g: Ctx, ink: string, x: number, y: number, w = 1, h = 1): void => {
  g.fillStyle = ink;
  g.fillRect(Math.round(x), Math.round(y), w, h);
};
const put = (g: Ctx, pic: HTMLCanvasElement, x: number, foot: number): void => g.drawImage(pic, Math.round(x - pic.width / 2), Math.round(foot - pic.height + 3));
function ring(g: Ctx, r: number, thick: number, ink: string, gone = 0, seed = 0, up = 0): void {
  const n = Math.ceil(r * TAU * 0.8);
  for (let i = 0; i < n; i++) {
    if (gone && hash(Math.floor((i / n) * 44) + seed) < gone) continue;
    const a = (i / n) * TAU;
    dot(g, ink, Math.cos(a) * r, Math.sin(a) * r * SLANT - up, Math.min(2, thick), thick);
  }
}
/** A tongue of flame, `h` high, standing on (x, y). */
function tongue(g: Ctx, x: number, y: number, w: number, h: number, bend: number): void {
  for (let j = 0; j < h; j++) {
    const q = j / h;
    const wide = w * (j < 3 ? 0.45 + 0.17 * j : q < 0.25 ? 0.7 + q : 1 - Math.pow((q - 0.25) / 0.75, 1.3)) * 0.5;
    if (wide < 0.4) break;
    const cx = x + Math.sin(q * 3 + bend) * w * 0.28 * q;
    dot(g, FIRE[3], cx - wide - 1, y - j, wide * 2 + 2, 1);
    dot(g, FIRE[2], cx - wide, y - j, Math.max(1, wide * 2), 1);
    if (q < 0.7 && wide > 1) dot(g, FIRE[1], cx - wide * 0.55, y - j, Math.max(1, wide * 1.1), 1);
    if (q < 0.42 && wide > 2) dot(g, FIRE[0], cx - wide * 0.25, y - j, Math.max(1, wide * 0.5), 1);
  }
}

/** On the floor, under everybody. */
export function drawNineGround(ctx: Ctx, k: number, snap: BattleSnapshot, now: number): void {
  const field = ctx.getTransform().a / k;
  for (const b of bursts) {
    const age = now - b.at;
    const t = age / LASTS[b.look]!;
    inSpritePixels(ctx, k, b.x, b.y + FEET, (g) => {
      if (b.look === "blast" || b.look === "rebirth") {
        // Fire runs out over the floor as far as it burns, and leaves it black for a moment.
        const far = b.r * field;
        const q = clamp01(age / 0.24);
        const r = far * (1 - (1 - q) * (1 - q));
        if (t < 0.9) for (let i = 0; i < far * 1.6; i++) {
          const a = hash(i * 3.3 + b.seed) * TAU;
          const d = Math.sqrt(hash(i * 5.1 + b.seed)) * r * 0.94;
          if (hash(i * 2.2 + b.seed) > 1.15 - t) continue;
          dot(g, i % 3 ? FIRE[4] : FIRE[3], Math.cos(a) * d, Math.sin(a) * d * SLANT, 3, 1);
        }
        if (q < 1) {
          ring(g, r, 3, FIRE[2]);
          ring(g, r - 2, 2, FIRE[1], 0.2, b.seed);
          ring(g, r - 5, 1, FIRE[0], 0.5, b.seed);
        }
      } else if (b.look === "warp") {
        const q = clamp01(age / 0.5);
        if (q < 1) {
          const r = 12 + 150 * (1 - (1 - q) * (1 - q));
          ring(g, r, 2, TIME[1], q * 0.6, b.seed);
          ring(g, r - 3, 1, TIME[2], q * 0.7, b.seed + 3);
        }
        dial(g, 34 * clamp01(age / 0.12) * (t > 0.75 ? 1 - (t - 0.75) * 4 : 1), now * 9, now * 1.6, true);
      }
    });
  }
  for (const b of beats) {
    const q = (now - b.at) / 1.1;
    inSpritePixels(ctx, k, b.x, b.y + FEET, (g) => {
      ring(g, 10 + 130 * q, q < 0.5 ? 2 : 1, LIGHT[q < 0.35 ? 1 : 2], q * 0.75, b.x);
    });
  }
  for (const u of snap.units) {
    if (u.state === "dead") continue;
    if (u.effects.some((e) => e.type === "time_warp")) inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => dial(g, 17, now * 6, now, false));
    const a = u.raised?.ashes;
    if (a !== undefined && a >= ASHES.down - 3) {
      inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
        // What is left of it, with a glow inside that grows.
        const q = clamp01((a - ASHES.down) / (ASHES.burst - ASHES.down));
        const wide = (y: number) => Math.round(18 * Math.sqrt(Math.max(0, 1 - y / 12)) + 2 * hash(y + 3));
        for (let y = -1; y < 12; y++) dot(g, SOOT[0], -wide(Math.max(0, y)) - 1, -y - 1, wide(Math.max(0, y)) * 2 + 2, 2);
        for (let y = 0; y < 11; y++) {
          const w = wide(y);
          dot(g, SOOT[y < 2 ? 2 : 3], -w, -y, w * 2, 1);
          dot(g, SOOT[4], -w + 1, -y, Math.max(2, Math.round(w * 0.8)), 1);
          for (let x = -w; x < w; x += 3) if (hash(x * 1.3 + y * 7.1) < 0.3) dot(g, SOOT[1], x, -y, 2, 1);
        }
        for (let i = 0; i < 16; i++) {
          const [x, y] = [(hash(i * 3.7) * 2 - 1) * 14, -hash(i * 5.3) * 8];
          if (hash(i * 9.1) < 0.25 + 0.75 * q) dot(g, FIRE[(i + Math.floor(now * 8)) % 3 === 0 ? 1 : 2], x * (1 + y / 9), y, i & 1 ? 2 : 1, 1);
        }
        for (let i = 0; i < 5; i++) if (q > 0.15 + i * 0.13) tongue(g, (i - 2) * 6, -4 - 3 * (2 - Math.abs(i - 2)), 5 + 3 * q, (6 + 16 * q) * (0.8 + 0.2 * Math.sin(now * 13 + i * 2)), now * 9 + i);
      });
    }
  }
}

/** A clock's face lying on the floor. */
function dial(g: Ctx, r: number, long: number, short: number, big: boolean): void {
  if (r < 4) return;
  ring(g, r, big ? 2 : 1, TIME[big ? 2 : 3]);
  if (big) ring(g, r - 3, 1, TIME[1]);
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * TAU;
    const from = r * (i % 3 ? 0.84 : 0.7);
    for (let j = from; j < r - 1; j++) dot(g, TIME[i % 3 ? 2 : 1], Math.cos(a) * j, Math.sin(a) * j * SLANT);
  }
  for (const [a, len, ink] of [[long, r * 0.78, TIME[0]], [short, r * 0.5, TIME[1]]] as const) for (let j = 0; j < len; j++) dot(g, ink, Math.cos(a) * j, Math.sin(a) * j * SLANT, big ? 2 : 1, 1);
}

/** A block of ice: you see through every other pixel of it, but its edges are whole; at the end it cracks. */
export function iceBlock(g: Ctx, w: number, h: number, seed: number, cracked: boolean): void {
  for (let y = 0; y < h; y++) {
    const cut = y < 4 ? 4 - y : y > h - 4 ? y - h + 4 : 0;
    const half = w - cut - (hash(Math.floor(y / 5) + seed) > 0.6 ? 1 : 0);
    dot(g, ICE[3], -half, -y, 2, 1);
    dot(g, ICE[3], half - 2, -y, 2, 1);
    dot(g, ICE[1], -half + 2, -y, 1, 1);
    for (let x = -half + 3; x < half - 2; x++) if ((x + y) & 1 && (y & 1 || (x - y + 60) % 18 < 4)) dot(g, ICE[(x - y + 60) % 18 < 4 ? 0 : 2], x, -y);
  }
  dot(g, ICE[1], -w + 5, -h + 1, w * 2 - 10, 1);
  dot(g, ICE[3], -w + 3, 0, w * 2 - 6, 1);
  if (cracked) for (let i = 0; i < 26; i++) dot(g, ICE[0], (hash(Math.floor(i / 3) + seed) - 0.5) * 22 + (i % 3) * 2, -h * 0.9 + i * (h / 30), 2, 1);
}

/** On one body, drawn twice: what is behind it before it, and the rest after. `head`: how high it stands, in sprite pixels. */
export function drawNineBody(ctx: Ctx, k: number, u: Unit, front: boolean, head: number, now: number): void {
  if (u.state === "dead") return;
  const burst = bursts.find((b) => b.uid === u.uid && (b.look === "ice_shield" || b.look === "frozen" || b.look === "prayer" || b.look === "cleansed"));
  const poison = u.effects.find((e) => e.type === "poison" && e.piles);
  const ice = u.raised?.ice;
  const sings = u.raised?.hymn;
  if (!burst && !poison && !ice && !sings) return;
  inSpritePixels(ctx, k, u.pos.x, u.pos.y + FEET, (g) => {
    if (ice) {
      // Seven splinters of ice stand round it and go round slowly; new, they come in from outside.
      const come = burst?.look === "ice_shield" ? 1 - clamp01((now - burst.at) / 0.22) : 0;
      const n = 7;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * TAU + now * 0.9;
        if (Math.sin(a) > 0 !== front) continue;
        const [x, y] = [Math.cos(a) * (21 + 26 * come), Math.sin(a) * (9 + 12 * come) - 9 - (i % 3) * 5];
        const h = 9 + (i % 3) * 3;
        for (let j = 0; j < h; j++) {
          const q = Math.min(j, h - 1 - j);
          const w = Math.min(4, 1 + q);
          dot(g, ICE[4], x - w / 2 - 1, y - j, w + 2, 1);
          dot(g, front ? ICE[2] : ICE[3], x - w / 2, y - j, w, 1);
          if (w > 1) dot(g, front ? ICE[0] : ICE[2], x - w / 2, y - j, 1, 1);
        }
      }
    }
    if (poison && front) {
      // So many bubbles as there are stabs in it.
      const n = poison.piles! * 2;
      for (let i = 0; i < n; i++) {
        const q = (hash(i * 3.1) + now * 0.75) % 1;
        const x = (hash(i * 7.7) * 2 - 1) * 11 + Math.sin(now * 5 + i) * 1.5;
        const y = -6 - (head - 10) * q;
        const s = q > 0.8 ? 1 : i % 3 === 0 ? 3 : 2;
        dot(g, "#2f5a18", x - 1, y - 1, s + 2, s + 2);
        dot(g, "#a3d63c", x, y, s, s);
        if (s > 1) dot(g, "#e3f9a0", x, y);
      }
    }
    if (sings) {
      // A shaft of light on the singer, and notes going up out of it.
      if (!front) {
        for (let x = -15; x <= 15; x++) for (let y = 0; y < 84; y++) if (((x + y * 2) & 3) === 0 && Math.abs(x) < 15 - y * 0.06) dot(g, LIGHT[Math.abs(x) < 7 ? 1 : 2], x, -y);
      } else {
        for (let i = 0; i < 6; i++) {
          const q = (hash(i * 4.7) + now * 0.42) % 1;
          const x = Math.sin(i * 2.4) * (12 + 20 * q) + Math.sin(now * 3 + i) * 2;
          const y = -head * 0.7 - 34 * q;
          if (q > 0.93) continue;
          note(g, x, y, i & 1);
        }
      }
    }
    if (!burst) return;
    const t = (now - burst.at) / LASTS[burst.look]!;
    if (burst.look === "frozen" && front) {
      iceBlock(g, 17, Math.round(head + 5), burst.seed, t > 0.72);
    }
    if (burst.look === "cleansed" && front) {
      // Light comes down over it, and the dark runs off at the bottom.
      const line = -head - 6 + (head + 10) * clamp01(t * 1.7);
      for (let x = -14; x <= 14; x++) if (line < 2) {
        dot(g, LIGHT[0], x, line);
        if (x & 1) dot(g, LIGHT[1], x, line - 1, 1, 3);
        if ((x & 3) === 0) dot(g, LIGHT[2], x, line - 3, 1, 5);
      }
      for (let i = 0; i < 12; i++) {
        const a = Math.sin(i * 2.1) > 0 ? 1 : -1;
        const q = clamp01(t * 1.5 - hash(i) * 0.4);
        if (q > 0 && q < 1) dot(g, i % 3 ? "#3a313d" : "#5f9a23", a * (8 + 16 * q), -4 - (12 * hash(i * 3)) * (1 - q) + 5 * q, 2, 2);
      }
      for (let i = 0; i < 10; i++) if (t > 0.35) dot(g, LIGHT[i & 1], (hash(i * 6.1) * 2 - 1) * 15, -head * hash(i * 2.7) - 18 * (t - 0.35), 1, 2);
    }
    if (burst.look === "prayer" && front) {
      // A shield of light with a cross on it: it comes down before the friend, stands, and goes out from its edges.
      const down = clamp01(t * 4);
      const y0 = -head * 0.86 - 16 * (1 - down) * (1 - down);
      const gone = clamp01((t - 0.68) / 0.32);
      for (let y = 0; y < 30; y++) {
        const w = Math.round(y < 17 ? 12 : 12 * Math.sqrt(1 - ((y - 17) / 13) ** 2));
        for (let x = -w; x <= w; x++) {
          if (gone && hash(x * 1.7 + y * 3.1) < gone) continue;
          const edge = Math.abs(x) >= w - 1 || y < 2 || y > 28;
          const cross = Math.abs(x) <= 1 || (y > 8 && y < 12);
          if (edge) dot(g, LIGHT[Math.abs(x) >= w || y === 0 || y === 29 ? 3 : 2], x, y0 + y);
          else if (cross) dot(g, LIGHT[0], x, y0 + y);
          else if ((x + y) & 1) dot(g, LIGHT[(x + y + Math.floor(t * 60)) % 40 < 7 ? 0 : 1], x, y0 + y);
        }
      }
    }
  });
}
function note(g: Ctx, x: number, y: number, two: number): void {
  for (const [ink, o] of [[LIGHT[4], 1], [LIGHT[1], 0]] as const) {
    dot(g, ink, x - o, y - o, 3 + 2 * o, 2 + 2 * o);
    dot(g, ink, x + 2 - o, y - 6 - o, 1 + 2 * o, 7 + 2 * o);
    if (two) {
      dot(g, ink, x + 5 - o, y - 1 - o, 3 + 2 * o, 2 + 2 * o);
      dot(g, ink, x + 7 - o, y - 7 - o, 1 + 2 * o, 7 + 2 * o);
      dot(g, ink, x + 2 - o, y - 7 - o, 6 + 2 * o, 2 + 2 * o);
    } else dot(g, ink, x + 3 - o, y - 6 - o, 2 + 2 * o, 2 + 2 * o);
  }
}

/** Over everybody. */
export function drawNineOver(ctx: Ctx, k: number, now: number): void {
  const field = ctx.getTransform().a / k;
  for (const b of bursts) {
    const age = now - b.at;
    const t = age / LASTS[b.look]!;
    inSpritePixels(ctx, k, b.x, b.y + FEET, (g) => {
      if (b.look === "blast") {
        // A ball of fire that goes to pieces, and tongues thrown out of it.
        const q = clamp01(age / 0.34);
        for (let i = 0; i < 9; i++) {
          const a = (i / 9) * TAU + b.seed;
          const d = 8 + 34 * q * (0.6 + 0.6 * hash(i + b.seed));
          const size = Math.round((9 + 5 * hash(i * 3 + b.seed)) * (q < 0.3 ? 0.6 + q : 1 - (q - 0.3) * 1.25));
          if (size > 1) put(g, clump(size, i % 4, q < 0.62 ? FLAMES : SOOT), Math.cos(a) * d, -14 + Math.sin(a) * d * 0.7 - 10 * q);
        }
        if (q < 0.5) put(g, clump(Math.round(15 - 14 * q), 1, FLAMES), 0, -8);
        for (let i = 0; i < 18; i++) {
          const a = hash(i * 4.4 + b.seed) * TAU;
          const d = b.r * field * (0.35 + 0.65 * hash(i * 2.6 + b.seed)) * clamp01(age / 0.4);
          const up = 30 * Math.sin(Math.PI * clamp01(age / 0.5)) * hash(i + b.seed);
          if (t < 0.95) dot(g, FIRE[t < 0.5 ? 0 : t < 0.75 ? 1 : 2], Math.cos(a) * d, Math.sin(a) * d * SLANT - 10 * (1 - t) - up, t < 0.6 ? 3 : 2, t < 0.6 ? 3 : 2);
        }
      } else if (b.look === "rebirth") {
        // A pillar of fire with two wings to it.
        const q = clamp01(age / 0.18);
        const out = clamp01((t - 0.5) / 0.5);
        for (const s of [-1, 1])
          for (let i = 0; i < 9; i++) {
            const a = 0.15 + i * 0.15;
            const long = (24 + 5.4 * i) * q * (1 - out * out);
            for (let j = 8; j < long; j++) {
              const e = j / long;
              const [x, y] = [s * Math.cos(a) * j, -26 - Math.sin(a) * j + 9 * e * e];
              const w = e > 0.8 ? 1 : 3;
              dot(g, FIRE[e > 0.75 ? 3 : e > 0.5 ? 2 : e > 0.25 ? 1 : 0], x, y, w, w);
            }
          }
        for (const i of [-2, 2, -1, 1, 0]) tongue(g, i * 7, 4 - Math.abs(i) * 2, 17 * (1 - out * 0.7), (70 - Math.abs(i) * 17) * (0.94 + 0.06 * Math.sin(now * 31 + i * 2)) * q * (1 - out), now * 14 + i);
        for (let i = 0; i < 26; i++) {
          const p = clamp01(t * 1.3 - 0.3 * hash(i));
          if (p > 0 && p < 1) dot(g, FIRE[1 + (i % 2)], (hash(i * 3.9) * 2 - 1) * (22 + 26 * p), -10 - 74 * p * (0.5 + 0.5 * hash(i * 5)), p < 0.6 ? 2 : 1, 2);
        }
      } else if (b.look === "rehide") {
        for (let i = 0; i < 8; i++) {
          const a = (i / 8) * TAU + b.seed;
          const d = 7 + 17 * t;
          const size = Math.round((10 - 2 * (i & 1)) * (t < 0.25 ? 0.5 + 2 * t : 1.33 - 1.33 * t));
          if (size > 1) put(g, clump(size, i % 4, DUSK), Math.cos(a) * d, -10 + Math.sin(a) * d * 0.55 - 12 * t);
        }
      } else if (b.look === "death_blow") {
        // Two cuts across each other: the first is there at once, the second a moment later.
        for (const [n, tilt] of [[0, 0.72], [1, -0.72]] as const) {
          const q = clamp01((age - n * 0.07) / 0.07);
          const out = clamp01((age - n * 0.07 - 0.16) / 0.18);
          if (q <= 0 || out >= 1) continue;
          const long = 40;
          for (let j = -long + 2 * long * out * 0.6; j < -long + 2 * long * q; j++) {
            const e = Math.abs(j) / long;
            const w = Math.max(1, Math.round(5 * (1 - e * e) * (1 - out)));
            const [x, y] = [(n ? -1 : 1) * Math.cos(tilt) * j * (n ? -1 : 1), -24 + Math.sin(tilt) * j];
            dot(g, BLOOD[4], x, y - w / 2 - 1, 2, w + 2);
            dot(g, BLOOD[2], x, y - w / 2, 2, w);
            if (w > 2) dot(g, BLOOD[0], x, y - w / 2 + 1, 2, Math.max(1, w - 3));
          }
        }
        for (let i = 0; i < 14; i++) {
          const a = hash(i * 3.7 + b.seed) * TAU;
          const d = 8 + 34 * t * (0.5 + hash(i + b.seed));
          dot(g, BLOOD[2 + (i & 1)], Math.cos(a) * d, -24 + Math.sin(a) * d * 0.8 + 16 * t * t, t < 0.6 ? 2 : 1, t < 0.6 ? 2 : 1);
        }
      }
    });
  }
}
