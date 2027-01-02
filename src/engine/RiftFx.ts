// ============================================================================
// RiftFx — the rift, from the hole the Fallen King falls into (engine/DemonFx draws that one)
// to the pit the Chained Giant stands in, and where on the screen he is.
//
//   • While he climbs, the edge breaks out under his hands: a second, far bigger pit opens where
//     the hole was, and the throne goes down into it. From then on this is the pit.
//   • He stands in the middle of its nearer edge, the lip. In the fight that is a spot on the
//     field (engine/Rift); on the screen it is where the lip is DRAWN, which is as many
//     sprite pixels from the King's feet as his hole was deep, on every size of screen.
//   • Dead, he is ash: his skull rolls to the feet of the first of the band, and the fire goes out.
//
// Presentation only: it reads snapshots.
// ============================================================================
import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { getMoveFrame } from "@/assets/imageSprites";
import { SKULL_FALLS } from "@/assets/giantPoints";
import { EDGE_GOES, HAULS, SLAMS, GIANT_ROARS } from "@/engine/EntranceGiant";
import { throne, throneHere } from "@/engine/EntranceRift";
import { clamp01, dust, ease, grit, hash, type Ctx, type Rgb } from "@/engine/EntrancePixels";
import { inSpritePixels } from "@/engine/PixelPass";
import { realClock } from "@/engine/Clock";
import { deadFor, shakeRoom } from "@/engine/MotionFx";
import { KING_Y } from "@/engine/Arrivals";
import { isGiant } from "@/engine/Rift";
import { FIELD_WIDTH } from "@/utils/constants";

const FEET = 26;
const TICK = 50;
/** From the King's feet down to the nearer edge of his hole's pictures, and to that of the pit: the lip. */
const LIP_BELOW = 44;
/** The lip is never drawn higher up the room than this, or his horns are cut off on a computer. */
const LIP_LOW = 306;
const STONE: Rgb[] = [[90, 80, 84], [58, 52, 56], [122, 110, 112]];
const DUST: Rgb = [112, 98, 96];

// --- what is going on in it --------------------------------------------------------------------

interface Rift {
  /** The lip, on the field; and where it was while it was the King's hole. */
  lip: Vec2;
  /** He climbs, so many ms; -1 before; Infinity once he is up. */
  climbs: number;
  /** Seconds since he fell; null while he stands (or is not here yet). */
  ashes: number | null;
  giant: Unit | null;
}
let rift: Rift | null = null;
/** What has already shaken the room. */
let shook = 0;
let sank = false;

/** Strikes and heaves that go through the floor, in ms of the climb. */
const QUAKES: readonly (readonly [ms: number, amp: number])[] = [
  ...SLAMS.map((at) => [at, 7] as const), ...HAULS.map((at) => [at, 2.5] as const), [EDGE_GOES, 12] as const, [GIANT_ROARS, 8] as const, [GIANT_ROARS + 460, 6] as const, [GIANT_ROARS + 920, 4] as const,
].sort((a, b) => a[0] - b[0]);

export function observeRift(snap: BattleSnapshot, now: number, frac: number, ratio: number, fresh: boolean): void {
  if (fresh) {
    rift = null;
    sank = false;
  }
  const king = snap.units.find((u) => u.defId === "demon_king" && u.state === "dead" && u.demon?.opens);
  const giant = snap.units.find(isGiant) ?? null;
  const comes = snap.arrivals?.find((a) => isGiant(a.unit));
  if (!king && !giant) {
    rift = null;
    return;
  }
  const climbs = giant ? Infinity : comes ? (comes.age - (comes.ticks - comes.shown) + frac) * TICK : -1;
  const from = { x: king?.pos.x ?? FIELD_WIDTH / 2, y: (king?.pos.y ?? KING_Y) + FEET + LIP_BELOW / ratio };
  const down = giant ? 1 : ease(clamp01((climbs - EDGE_GOES) / 560));
  rift = { lip: { x: from.x, y: from.y + (Math.max(LIP_LOW, from.y) - from.y) * down }, climbs, ashes: giant?.state === "dead" ? deadFor(giant, now) : null, giant };
  if (climbs < 0) shook = 0;
  else if (climbs < Infinity)
    while (shook < QUAKES.length && climbs >= QUAKES[shook][0]) {
      // (One that is long past, on a screen that has just come back, is over.)
      if (climbs - QUAKES[shook][0] < 200) shakeRoom(now, QUAKES[shook][1]);
      shook++;
    }
  if (rift.ashes !== null && !sank && rift.ashes > SKULL_AT) {
    sank = true;
    shakeRoom(now, 7);
  }
}

/** The edge has broken out: it is the Giant's pit now, and no longer the King's hole. */
export const pitOpen = (): boolean => !!rift && rift.climbs >= EDGE_GOES;
/** He climbs just now: nobody may hurry past it, at whatever speed the fight goes. */
export const climbing = (snap: Pick<BattleSnapshot, "arrivals">): boolean => !!snap.arrivals?.some((a) => isGiant(a.unit));

/** Where on the field somebody stands whose feet are drawn on the lip. */
export const onTheLip = (): Vec2 | null => rift && { x: rift.lip.x, y: rift.lip.y - FEET };

// --- the pit -----------------------------------------------------------------------------------

/** One picture out of a strip of his, its foot point where the pen is. */
export function part(g: Ctx, clip: string, frame: number): void {
  const f = getMoveFrame("demon_giant", 0, clip, frame);
  if (f) g.drawImage(f.img, f.sx, 0, f.cell, f.high ?? f.cell, -f.ax, -f.ay, f.cell, f.high ?? f.cell);
}
/** Is he here, with all that belongs to him? */
export const giantHere = (): boolean => getMoveFrame("demon_giant", 0, "climb", 0) !== null;

const OPENS_MS = 95;
/** After he has fallen the fire sinks, picture by picture (s). */
const DIES_EACH = 0.34;

export function drawPit(ctx: Ctx, k: number): void {
  if (!rift || rift.climbs < EDGE_GOES) return;
  const { climbs, ashes } = rift;
  inSpritePixels(ctx, k, rift.lip.x, rift.lip.y, (g) => {
    const f = Math.floor((climbs - EDGE_GOES) / OPENS_MS);
    if (f < 8) return part(g, "pit_opens", f);
    const out = ashes === null ? -1 : Math.floor((ashes - SKULL_AT) / DIES_EACH);
    if (out >= 0) part(g, "pit_dies", Math.min(5, out));
    else part(g, "pit", Math.floor(realClock() * 8) % 8);
  });
}

/** An arm of his, or his skull, hangs over the edge in these pictures: then the flames are behind him. */
const OVER_EDGE: Readonly<Record<string, readonly [from: number, to: number]>> = {
  climb: [6, 14], palm: [3, 5], palm2: [3, 5], deal: [2, 8], sweep: [2, 12], sweep2: [2, 12], grab: [4, 7], grab2: [4, 7], death: [18, 22],
};
export const overEdgeNow = (clip: string, frame: number): boolean => frame >= (OVER_EDGE[clip]?.[0] ?? 99) && frame <= OVER_EDGE[clip][1];

/** What stands before him in his pit: the tips of the flames. */
export function fireBefore(ctx: Ctx, k: number): void {
  if (!rift || rift.climbs < EDGE_GOES + 8 * OPENS_MS || (rift.ashes !== null && rift.ashes > SKULL_AT)) return;
  // (It burns on while he waits for his answer.)
  inSpritePixels(ctx, k, rift.lip.x, rift.lip.y, (g) => part(g, "fire", Math.floor(realClock() * 9 + 3) % 8));
}

/** The throne goes with the floor it stands on: it tips over backwards and is gone. Null: it stands (or never was). */
const TIPS = 620;
const tipped = new Map<number, HTMLCanvasElement>();
const SEAT = 200;
export function throneGoes(): ((ctx: Ctx, k: number) => void) | "gone" | null {
  if (!rift || rift.climbs < EDGE_GOES + 60) return null;
  const t = rift.climbs - EDGE_GOES - 60;
  if (t > TIPS || !throneHere()) return "gone";
  const { lip } = rift;
  return (ctx, k) =>
    inSpritePixels(ctx, k, lip.x, lip.y, (g) => {
      const q = t / TIPS;
      const step = Math.min(5, Math.floor(q * 6));
      let cv = tipped.get(step);
      if (!cv) {
        // Turned about its foot, in whole steps, every pixel still a square one.
        cv = document.createElement("canvas");
        cv.width = cv.height = SEAT * 2;
        const c = cv.getContext("2d")!;
        c.imageSmoothingEnabled = false;
        c.translate(SEAT, SEAT);
        c.rotate((-step * 9 * Math.PI) / 180);
        throne(c, "empty");
        tipped.set(step, cv);
      }
      g.save();
      g.beginPath();
      g.rect(-300, -600, 600, 598);
      g.clip();
      g.drawImage(cv, -SEAT + Math.round(6 * q), -LIP_BELOW - SEAT + Math.round(250 * q * q));
      g.restore();
      grit(g, t, { at: 40, y: -70, n: 26, colors: STONE, vx: 90, vy: 130, seed: 9, spread: 60 });
    });
}

/** Over everybody: what the edge breaking throws up. */
export function drawRiftOver(ctx: Ctx, k: number): void {
  if (!rift || rift.climbs < 0 || rift.climbs === Infinity) return;
  const t = rift.climbs;
  inSpritePixels(ctx, k, rift.lip.x, rift.lip.y, (g) => {
    SLAMS.forEach((at, i) => {
      const x = [-64, 64, -106, 106][i];
      dust(g, t, { at, x, y: 6, n: 11, r: 34, life: 620, color: DUST, seed: 3 + i });
      grit(g, t, { at, x, y: 2, n: 16, colors: STONE, vx: 80, vy: 120, seed: 20 + i, spread: 22, lie: 500 });
    });
    for (const s of [-1, 1]) {
      dust(g, t, { at: EDGE_GOES, x: s * 112, y: -8, n: 14, r: 46, life: 900, color: DUST, seed: 40 + s });
      dust(g, t, { at: EDGE_GOES + 180, x: s * 60, y: -70, n: 14, r: 50, life: 900, color: DUST, seed: 44 + s });
    }
    grit(g, t, { at: EDGE_GOES, y: -20, n: 60, colors: STONE, vx: 170, vy: 190, seed: 77, spread: 120, lie: 300 });
  });
}

// --- his end -----------------------------------------------------------------------------------

/** How long each picture of it is there, in s. */
const ENDS = [
  0.18, 0.24, 0.42, 0.2, 0.2, 0.2, 0.26, 0.34, 0.3, 0.32, 0.18, 0.18, 0.18, 0.18, 0.18, 0.18, 0.18, 0.18, 0.18, 0.4, 0.55, 0.22, 0.3, 0,
] as const;
const upTo = (f: number): number => ENDS.slice(0, f).reduce<number>((s, d) => s + d, 0);
/** The cracks run through him; he looks at his hands; his arms fall; only the skull is left; it falls. */
export const CRACKS_AT = upTo(3);
export const HANDS_GO = upTo(8);
export const ARMS_FALL = upTo(10);
export const SKULL_AT = upTo(22);
/** It rolls so long, rocks, and lies there; its last two sparks go out. */
const ROLLS = 1.5;
const ROCKS = 0.45;
const LOOKS = 0.8;
export const SKULL_LIES = upTo(23) + ROLLS + ROCKS;
export const GIANT_GONE = SKULL_LIES + LOOKS + 0.7;

/** Which picture of his end it is; null when he has not come to it, "gone" when only the skull is left of him. */
export function giantEnds(u: Unit, now: number): number | "gone" | null {
  if (!isGiant(u) || u.state !== "dead") return null;
  const t = deadFor(u, now);
  if (t >= upTo(23)) return "gone";
  let f = 0;
  for (let s: number = ENDS[0]; s <= t; s += ENDS[++f]);
  return f;
}

/** Half of what the skull takes up from side to side, and somebody of the band, on the field; and the room the
 *  chest needs in the middle. */
const SKULL_HALF = 56;
const BODY_HALF = 22;
const CHEST_ROOM = 74;
/** The nearest place beside whoever it comes to where the others do not stand before its face. */
function restsAt(lip: Vec2, feet: Vec2, band: readonly Unit[]): Vec2 {
  const y = Math.max(lip.y + 52, Math.min(lip.y + 150, feet.y - 34));
  let best = { x: lip.x - CHEST_ROOM, y };
  let least = Infinity;
  for (let x = SKULL_HALF + 8; x <= FIELD_WIDTH - SKULL_HALF - 8; x += 4) {
    if (Math.abs(x - lip.x) < CHEST_ROOM) continue;
    let cost = Math.abs(x - feet.x) * 0.35;
    for (const u of band) {
      if (u.pos.y + FEET < y || u.pos.y + FEET > y + 90) continue;
      // Before the middle of the face is worse than before a cheek.
      const off = Math.abs(u.pos.x - x);
      cost += Math.max(0, SKULL_HALF + BODY_HALF - off);
    }
    if (cost < least) [least, best] = [cost, { x, y }];
  }
  return best;
}

let rests: { uid: string; at: Vec2 } | null = null;
/** The skull: from where it falls out of his last picture to the feet of `hero`, but never where the chest will stand. */
export function skullRolls(units: readonly Unit[], heroId: string | undefined, now: number, ratio: number): { y: number; draw(ctx: Ctx, k: number): void } | null {
  const giant = units.find((u) => isGiant(u) && u.state === "dead");
  if (!rift || !giant) {
    rests = null;
    return null;
  }
  const t = deadFor(giant, now) - upTo(23);
  if (t < 0) return null;
  const { lip } = rift;
  const from = { x: lip.x + SKULL_FALLS[0] / ratio, y: lip.y + (SKULL_FALLS[1] + 36) / ratio };
  if (rests?.uid !== giant.uid) {
    const band = units.filter((u) => u.team === "player" && u.state !== "dead" && !u.spawnedBy);
    const hero = band.find((u) => u.defId === heroId) ?? band[0];
    const feet = hero ? { x: hero.pos.x, y: hero.pos.y + FEET } : { x: lip.x - 70, y: lip.y + 90 };
    rests = { uid: giant.uid, at: restsAt(lip, feet, band) };
  }
  const to = rests.at;
  const q = clamp01(t / ROLLS);
  // It loses its way a little at the end, like anything heavy that rolls.
  const p = 1 - (1 - q) ** 1.8;
  const at = { x: from.x + (to.x - from.x) * p, y: from.y + (to.y - from.y) * p };
  const turnsOver = 2;
  const f = q < 1 ? Math.floor(p * 8 * turnsOver) % 8 : t < ROLLS + ROCKS ? 8 : t < ROLLS + ROCKS + LOOKS ? 9 : t < ROLLS + ROCKS + LOOKS + 0.35 ? 10 : 11;
  // Two short hops over the edge and the first flagstones.
  const hop = q < 0.45 ? Math.abs(Math.sin((q / 0.45) * Math.PI * 2)) * 9 * (1 - q) : 0;
  return {
    y: at.y - FEET,
    draw: (ctx, k) =>
      inSpritePixels(ctx, k, at.x, at.y, (g) => {
        g.globalAlpha = 0.34;
        g.fillStyle = "#070507";
        for (let y = -7; y <= 7; y++) {
          const w = Math.round((30 - hop) * Math.sqrt(1 - (y / 7.5) ** 2));
          g.fillRect(-w, y - 2, w * 2, 1);
        }
        g.globalAlpha = 1;
        g.translate(0, -36 - Math.round(hop));
        part(g, "skull", f);
        g.translate(0, 36 + Math.round(hop));
        // Ash comes off it with every turn.
        if (q < 1)
          for (let i = 0; i < 5; i++) dust(g, t * 1000, { at: i * 280, x: Math.round((to.x > from.x ? -1 : 1) * 16 * hash(i)), y: -2, n: 5, r: 14, life: 420, color: [96, 90, 92], seed: 60 + i });
      }),
  };
}
