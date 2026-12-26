// ============================================================================
// Renderer
// Pure presentation. It reads a BattleSnapshot and paints it. It contains NO
// game logic and never mutates simulation state — it only consumes it. This is
// the boundary the spec requires: "Canvas rendering should only display the
// current game state."
// ============================================================================

import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import {
  ENEMY_ZONE,
  FIELD_HEIGHT,
  FIELD_WIDTH,
  PLAYER_ZONE,
  fieldTransform,
} from "@/utils/constants";
import { drawUnitSprite, uidPhase01 } from "@/assets/sprites";
import { bigSpriteHeight, dir8Index, hasPixelArt } from "@/assets/imageSprites";
import type { GateDir } from "@/assets/arenaArt";
import type { ArenaStage, Passing } from "@/engine/ArenaStage";
import type { EntranceFx } from "@/engine/EntranceFx";
import { drawPuff, isSheep, observeSheep, puffArea } from "@/engine/SheepFx";
import { isPolymorphed } from "@/engine/StatusEffectSystem";
import {
  fallPhase,
  motionParticles,
  observeMotion,
  shakeOffset,
  unitMotion,
} from "@/engine/MotionFx";
import {
  drawSpellGround,
  drawSpellOverlay,
  drawSpellProjectile,
  drawUnitBack,
  drawUnitFront,
  observeSpells,
  projectileArc,
  spellArea,
  unitSpell,
  wearsSpell,
} from "@/engine/SpellFx";
import {
  drawSummonBack,
  drawSummonGround,
  drawSummonOverlay,
  isArriving,
  observeSummons,
  summonArea,
  unitSummon,
  type SummonTint,
} from "@/engine/SummonFx";
import { around, inSpritePixels, PixelLayer, pixelPass, spritePixel, type Area } from "@/engine/PixelPass";
import {
  pixelAils,
  pixelBar,
  pixelFlame,
  pixelLogs,
  pixelNumber,
  pixelTrap,
  pixelVent,
} from "@/engine/PixelMarks";
import { CHEST_CELL, CHEST_FOOT, CHEST_X, chestPicture } from "@/assets/chestPixels";
import { drawStatusIcon, hasStatusIcon } from "@/assets/statusIcons";
import { getUnitDef } from "@/data/units";
import {
  ARENA_THEMES,
  type ArenaTheme,
  type ArenaThemeId,
} from "@/assets/arenaThemes";
import { drawChest, VIEW_W, type Sparkle } from "@/assets/chestArt";
import type { ChestTier } from "@/meta/economy";
import { getSettings } from "@/state/settings";
import { prefersReducedMotion } from "@/utils/motion";

type Ctx = CanvasRenderingContext2D;

// Sprite geometry in normalized sprite space (see assets/sprites.ts): a body
// spans roughly head y≈-27 to feet y≈+26 around the draw origin. Bosses are
// drawn enlarged and anchored at their feet, so the extra height rises upward;
// the HP bar / status icons follow the top of the enlarged sprite.
const SPRITE_HEAD = 27;
const SPRITE_FEET = 26;

/** Screen pixels to one sprite pixel while everything is drawn in pixels, else 0
 *  (Settings → Pixel sprites off). Set once a frame. */
let inPixels = 0;
/** Sprite pixels to one unit of the field. */
let pixelRatio = 1;
/** The top of the screen, in field units. */
let screenTop = 0;
/** Rows a big sprite rises at the height of a step. */
const WALK_BOB = 4;
/** Draws one small soft piece, in pixels when the rest is. */
function piece(ctx: Ctx, area: Area, draw: (c: Ctx) => void): void {
  if (inPixels) pixelPass(ctx, inPixels, area, draw);
  else draw(ctx);
}

/** A unit's battlefield sprite enlargement (bosses only). 1 for normal units. */
function bossScaleOf(u: Unit): number {
  return getUnitDef(u.defId).battleScale ?? 1;
}
/** Whose pixel art a unit is drawn from: a polymorphed one is a sheep. */
function artOf(u: Unit): string {
  return isSheep(u.uid) ? "sheep" : u.defId;
}
/** Screen-y of the top of a unit's drawn sprite. For an enlarged boss the sprite
 *  grows up from its feet, so the head sits higher than the collision radius. */
function spriteTopY(u: Unit): number {
  const bs = bossScaleOf(u);
  const top = u.pos.y - SPRITE_FEET * (bs - 1) - SPRITE_HEAD * bs;
  // A boss painted at its own size is a whole number of screen pixels to each
  // of its own, so how tall it stands on the field depends on the screen.
  const tall = inPixels ? bigSpriteHeight(artOf(u), looking.get(u.uid)) : 0;
  if (!tall) return top;
  const head = u.pos.y + SPRITE_FEET - (tall + WALK_BOB) / pixelRatio;
  // Close under the top of the screen the bar stays on it.
  return Math.min(top, Math.max(head, screenTop + 14));
}

/** Does its bar have to go by the picture rather than by its radius? */
function standsTall(u: Unit): boolean {
  return bossScaleOf(u) > 1 || (inPixels > 0 && bigSpriteHeight(artOf(u)) > 0);
}

// Static theme backdrops, pre-rendered once per theme to offscreen canvases.
const bgCache = new Map<ArenaThemeId, HTMLCanvasElement>();

function getBackground(theme: ArenaTheme): HTMLCanvasElement {
  let bg = bgCache.get(theme.id);
  if (!bg) {
    bg = document.createElement("canvas");
    bg.width = FIELD_WIDTH;
    bg.height = FIELD_HEIGHT;
    theme.build(bg.getContext("2d")!);
    bgCache.set(theme.id, bg);
  }
  return bg;
}

/** Deployment bands + midline. Drawn in BUFFER space so they span the full
 *  width (edge-to-edge), with world-Y mapped through the fit transform so they
 *  still line up with the centered world layer. */
function drawZones(
  ctx: Ctx,
  theme: ArenaTheme,
  bufW: number,
  scale: number,
  offsetY: number
): void {
  const y = (worldY: number): number => offsetY + worldY * scale;
  ctx.save();
  ctx.fillStyle = theme.zoneTop;
  ctx.fillRect(0, y(ENEMY_ZONE.top), bufW, (ENEMY_ZONE.bottom - ENEMY_ZONE.top) * scale);
  ctx.fillStyle = theme.zoneBottom;
  ctx.fillRect(0, y(PLAYER_ZONE.top), bufW, (PLAYER_ZONE.bottom - PLAYER_ZONE.top) * scale);
  // midline
  ctx.strokeStyle = theme.midline;
  ctx.lineWidth = 1;
  ctx.setLineDash([6, 6]);
  ctx.beginPath();
  ctx.moveTo(0, y(FIELD_HEIGHT / 2));
  ctx.lineTo(bufW, y(FIELD_HEIGHT / 2));
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.restore();
}

/** In a pixel arena the floor is left as it was drawn: only the ground a unit
 *  may be placed on is marked, and only while there is one to place. */
function drawPlacing(ctx: Ctx, scale: number, offsetX: number, offsetY: number): void {
  const k = Math.max(1, Math.round(scale));
  const top = Math.round(offsetY + PLAYER_ZONE.top * scale);
  const h = Math.round((PLAYER_ZONE.bottom - PLAYER_ZONE.top) * scale);
  ctx.save();
  ctx.fillStyle = "rgba(226,190,120,0.07)";
  // The field's own width, or the canvas's where that is narrower.
  const x0 = Math.max(0, Math.round(offsetX));
  const w = Math.min(ctx.canvas.width, Math.round(FIELD_WIDTH * scale));
  ctx.fillRect(x0, top, w, h);
  ctx.fillStyle = "rgba(226,190,120,0.42)";
  for (const y of [top, top + h - k]) {
    for (let x = 3 * k; x < w; x += 12 * k) ctx.fillRect(x0 + x, y, Math.min(6 * k, w - x), k);
  }
  ctx.restore();
}

function drawHealthBar(ctx: Ctx, u: Unit): void {
  const bs = bossScaleOf(u);
  const h = 4;
  // Bosses get a wider bar sitting above their enlarged sprite; normal units
  // keep the exact original bar (radius-relative), byte-for-byte unchanged.
  const w = bs > 1 ? 34 * bs : 34;
  const x = u.pos.x - w / 2;
  const y = standsTall(u) ? spriteTopY(u) - 10 : u.pos.y - u.radius - 14;
  if (inPixels) {
    pixelBar(ctx, inPixels, pixelRatio, u, u.pos.x, y, w);
    return;
  }
  const pct = Math.max(0, u.hp / u.maxHp);
  ctx.fillStyle = "rgba(0,0,0,0.6)";
  ctx.fillRect(x - 1, y - 1, w + 2, h + 2);
  ctx.fillStyle = u.team === "player" ? "#4ade80" : "#f87171";
  ctx.fillRect(x, y, w * pct, h);

  // Absorb shield (overhealth): a silver segment after the HP fill. Sized
  // relative to max HP and clamped so a big bubble fills toward the bar end.
  if (u.shieldHp > 0) {
    const shieldPct = Math.min(1, u.shieldHp / u.maxHp);
    const startX = x + w * pct;
    const drawW = Math.min(w * shieldPct, w - w * pct);
    if (drawW > 0) {
      ctx.fillStyle = "#cbd5e1"; // silver
      ctx.fillRect(startX, y, drawW, h);
      ctx.fillStyle = "rgba(255,255,255,0.5)";
      ctx.fillRect(startX, y, drawW, 1);
    }
  }

  ctx.strokeStyle = "rgba(0,0,0,0.4)";
  ctx.lineWidth = 0.5;
  ctx.strokeRect(x, y, w, h);

  // Level badge: a tiny gold number left of the bar for any unit above level 1
  // (player deck levels, arena AI mirror, inherited summons). Reads only the
  // snapshot's Unit.level — level-1 fields render exactly as before.
  if (u.level > 1) {
    const bx = x - 12;
    const by = y - 3;
    ctx.fillStyle = "rgba(0,0,0,0.65)";
    ctx.fillRect(bx, by, 10, 9.5);
    ctx.fillStyle = "#ffd75e";
    ctx.font = "bold 7px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(String(u.level), bx + 5, by + 5.2);
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
  }

  // Cast bar (Electric Mage's Chain Lightning wind-up): a thin yellow bar just
  // below the HP bar that fills as the cast completes.
  if (u.castTicks > 0 && u.castTicksMax > 0) {
    const cy = y + h + 2;
    const ch = 3;
    const progress = 1 - u.castTicks / u.castTicksMax;
    ctx.fillStyle = "rgba(0,0,0,0.6)";
    ctx.fillRect(x - 1, cy - 1, w + 2, ch + 2);
    ctx.fillStyle = "#fde047";
    ctx.fillRect(x, cy, w * progress, ch);
  }

  // Ultimate charge bar (Outlaw's Killing Spree): a gold meter under the HP bar,
  // filling as the ult charges (and refilling through its cooldown). It glows
  // red-hot and full while a spree is active. ultChargeMax is 0 for every other
  // unit, so this draws only for the Outlaw. (No overlap with the cast bar — the
  // Outlaw never uses the engine's cast pipeline.)
  if ((u.ultChargeMax ?? 0) > 0) {
    const cy = y + h + 2;
    const ch = 3;
    const spreeing = (u.spreeTicks ?? 0) > 0;
    const progress = spreeing ? 1 : Math.min(1, u.ultCharge / u.ultChargeMax);
    ctx.fillStyle = "rgba(0,0,0,0.6)";
    ctx.fillRect(x - 1, cy - 1, w + 2, ch + 2);
    ctx.fillStyle = spreeing ? "#f87171" : "#fbbf24";
    ctx.fillRect(x, cy, w * progress, ch);
  }
}

/** Status pips above a unit's head. Drawn icons (assets/statusIcons), not
 *  glyphs — see that module for why they stay this coarse. */
const STATUS_ICON_PX = 13;
const STATUS_ICON_GAP = 14;

function drawStatusIcons(ctx: Ctx, u: Unit): void {
  if (u.effects.length === 0) return;
  const tall = standsTall(u);
  const iconY = tall ? spriteTopY(u) - 22 : u.pos.y - u.radius - 20;
  const shown = u.effects.filter((e) => hasStatusIcon(e.type));
  if (inPixels) {
    // A bar's own line of room over the bar.
    const bar = tall ? spriteTopY(u) - 10 : u.pos.y - u.radius - 14;
    pixelAils(ctx, inPixels, shown.map((e) => e.type), u.pos.x, bar - 3 / pixelRatio);
    return;
  }
  // Centre the row on the unit rather than growing rightward off its shoulder.
  const startX = u.pos.x - ((shown.length - 1) * STATUS_ICON_GAP) / 2;
  shown.forEach((e, i) => {
    drawStatusIcon(ctx, e.type, startX + i * STATUS_ICON_GAP, iconY, STATUS_ICON_PX);
  });
}

/** Seconds for one full walk cycle at BASE_MOVE_SPEED. Tuned by eye against the
 *  8-frame strips: much faster and the ogre skitters, much slower and it slides. */
const WALK_STRIDE_SEC = 0.9;
const BASE_MOVE_SPEED = 40;
/** Seconds for one full idle breath. Slow on purpose — the generated clip is a
 *  shallow chest rise, and running it fast reads as panting. */
const IDLE_BREATH_SEC = 3.2;

/** Index into `DIRS` for the two down-field/up-field defaults. */
const DIR_S = 0;
const DIR_N = 4;

/**
 * Which way a unit is looking, as one of the 8 pixel-sprite facings.
 *
 * Derived here rather than stored on the unit: `Unit.facing` is 1-bit sim
 * state, read by several kits and covered by the determinism digest, so
 * widening it to 8 directions would change match fingerprints for a purely
 * cosmetic reason.
 *
 * A unit faces whatever it is targeting — which also reads correctly while
 * closing distance, since units move toward their target.
 *
 * With NO target it faces the enemy side rather than the camera. That covers
 * the moment a unit is deployed, before it has acquired anything: the player's
 * zone is down-field (PLAYER_ZONE is the high-y band) so its units look N, and
 * the enemy's look S. Defaulting everything to S made freshly placed units
 * stand with their backs to the fight.
 *
 * The dead keep looking the way they fell, wherever their killer walks to; and
 * a sheep, which has no target, the way it looked before it was one.
 */
function facingOf(u: Unit, posByUid: Map<string, Vec2>): number {
  const kept = u.state === "dead" || isPolymorphed(u) || isSheep(u.uid) ? looking.get(u.uid) : undefined;
  if (kept !== undefined) return kept;
  const t = u.targetUid ? posByUid.get(u.targetUid) : undefined;
  if (!t) return u.team === "player" ? DIR_N : DIR_S;
  return dir8Index(t.x - u.pos.x, t.y - u.pos.y);
}

/** The way each unit on the field was last drawn (index into `DIRS`). */
const looking = new Map<string, number>();

/**
 * Per-unit swing length, in ticks, learned by watching `attackCooldown`.
 *
 * ⚠ `Unit.attackSpeed` is the DELAY IN SECONDS between attacks, not a rate —
 * CombatSystem uses it as `attackCooldown = secToTicks(attackSpeed * …)`. It is
 * also only the BASE: haste/slow, item attack-delay, Tempo stacks and the
 * commander's rhythm bonus all multiply into the real interval, and none of
 * those are recoverable from the snapshot.
 *
 * So rather than recomputing it, watch the cooldown. It is reset to its full
 * value the tick an attack fires and counts down to zero, so a RISE means a new
 * swing began and the value at that moment is the true interval. Presentation
 * only — nothing here feeds the sim.
 */
const swingTicks = new Map<string, { max: number; last: number }>();

function swingPeriodTicks(u: Unit): number {
  const seen = swingTicks.get(u.uid);
  if (!seen) {
    swingTicks.set(u.uid, { max: u.attackCooldown, last: u.attackCooldown });
    return u.attackCooldown;
  }
  // A rise can only mean the cooldown was just re-armed by a fresh attack.
  if (u.attackCooldown > seen.last) seen.max = u.attackCooldown;
  seen.last = u.attackCooldown;
  return seen.max;
}

/** Drop learned swing timings for units no longer on the field, so the map does
 *  not grow across matches. Called once per frame with the live roster. */
function pruneSwingTicks(live: Set<string>): void {
  for (const uid of swingTicks.keys()) {
    if (!live.has(uid)) swingTicks.delete(uid);
  }
  for (const uid of lastPos.keys()) {
    if (!live.has(uid)) lastPos.delete(uid);
  }
  for (const uid of looking.keys()) {
    if (!live.has(uid)) looking.delete(uid);
  }
}

/**
 * Is this unit physically sliding right now? Presentation-only, derived by
 * watching snapshot positions frame to frame (same pattern as swingTicks —
 * the sim's single-state machine can't say "attacking AND moving", but a
 * kiting or advancing ranged unit is exactly that, and it should draw the
 * walk_attack strip rather than planting its feet).
 *
 * ⚠ STICKY window, not a per-frame compare: the canvas paints at rAF rate
 * while positions only change on 20/s sim ticks, so a raw "moved since last
 * frame" flickers false on the repeated frames between ticks. Movement seen
 * within the last DISPLACE_HOLD_SEC counts as still moving.
 */
const lastPos = new Map<string, { x: number; y: number; t: number }>();
const DISPLACE_HOLD_SEC = 0.15; // ~3 sim ticks

function isDisplacing(u: Unit): boolean {
  const now = performance.now() / 1000;
  const seen = lastPos.get(u.uid);
  if (!seen) {
    lastPos.set(u.uid, { x: u.pos.x, y: u.pos.y, t: -Infinity });
    return false;
  }
  const moved = Math.abs(u.pos.x - seen.x) + Math.abs(u.pos.y - seen.y) > 0.01;
  if (moved) {
    seen.x = u.pos.x;
    seen.y = u.pos.y;
    seen.t = now;
  }
  return now - seen.t < DISPLACE_HOLD_SEC;
}

/**
 * How far through its current pixel animation a unit is, 0..1.
 *
 * Death runs on real time (MotionFx), so the blow that ends a fight is seen
 * through to the ground; the last frame IS the corpse pose. An attack runs off the
 * measured swing interval, so a hasted or Tempo-stacked unit's animation speeds
 * up exactly in step with how often it actually hits.
 */
function animPhaseOf(u: Unit, now: number): number {
  if (u.state === "dead") return fallPhase(u, now);
  if (u.animState === "attacking" || u.animState === "casting") {
    const max = swingPeriodTicks(u);
    if (max <= 0) return 0;
    // Cooldown counts DOWN from max after each swing, so phase runs 0->1
    // across the interval with the blow at the start.
    return Math.min(1, Math.max(0, 1 - u.attackCooldown / max));
  }
  if (u.animState === "moving") {
    // A walk cycle is a LOOP with no natural end, so it runs on a fixed stride
    // period rather than an ability timer. Faster units cover ground quicker,
    // so scale the cadence with moveSpeed to stop the feet sliding.
    const stride = WALK_STRIDE_SEC * (u.moveSpeed > 0 ? BASE_MOVE_SPEED / u.moveSpeed : 1);
    return (u.animTime % stride) / stride;
  }
  // Idle breath. A LOOP like the walk, but nothing in the sim sets its cadence,
  // so it runs on a fixed period. Offset per uid because `animTime` resets on a
  // state change: without it a rank that stops moving on the same tick would
  // breathe in perfect lockstep, which reads as clockwork rather than life.
  return (u.animTime / IDLE_BREATH_SEC + uidPhase01(u.uid)) % 1;
}

/**
 * Legendary aura for the Necromancer: violet soul-wisps curling up around
 * the sprite (round-2 user request — "he's supposed to be legendary").
 *
 * Presentation-only and defId-keyed: the sim never
 * reads any of this, timing runs on the wall clock, and per-uid phase keeps
 * two necromancers from pulsing in lockstep. Drawn in two passes from
 * drawUnit — most wisps behind the body, one faint one in front — so the
 * sprite reads as standing INSIDE the haunt rather than under a sticker.
 */
type AuraKind =
  | "wisps"
  | "ward"
  | "glyphs"
  | "sparks"
  | "leaves"
  | "fletching"
  | "smoke"
  | "ooze"
  | "grove";

const AURA_BY_ID: Record<string, { kind: AuraKind; colors: string[] }> = {
  necromancer: { kind: "wisps", colors: ["#a06bff", "#7a3cff", "#c89bff"] },
  // The eight legendaries, themed to each kit (2026-07-23). Colours are pulled
  // from each UnitDef's own color/accent so the aura reads as that unit's magic
  // rather than a generic glow.
  aegis_knight: { kind: "ward", colors: ["#7dd3fc", "#bae6fd"] },
  archmage: { kind: "glyphs", colors: ["#93c5fd", "#f0abfc", "#fca5a5", "#fde68a"] },
  engineer: { kind: "sparks", colors: ["#f59e0b", "#fde68a", "#cbd5e1"] },
  hunter: { kind: "leaves", colors: ["#84cc16", "#4d7c0f", "#bef264"] },
  mystic_archer: { kind: "fletching", colors: ["#c084fc", "#fcd34d"] },
  outlaw: { kind: "smoke", colors: ["#8b8f98", "#e8b04b"] },
  slime_knight: { kind: "ooze", colors: ["#2b9d54", "#a7f3c0"] },
  summoner: { kind: "grove", colors: ["#a3e635", "#fde68a", "#b98a52"] },
};

/** `#rrggbb` -> `rgba(r,g,b,a)`. Gradients need a *matching* transparent stop. */
function auraRgba(hex: string, a: number): string {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}

/** A soft round mote — the shared vocabulary of every aura. */
function auraDot(ctx: Ctx, x: number, y: number, r: number, color: string): void {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(1, auraRgba(color, 0));
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}

/**
 * Legendary auras. Presentation-only and defId-keyed:
 * the sim never reads any of this, timing runs on the wall clock, and per-uid
 * phase keeps two copies of a unit from pulsing in lockstep. Drawn in two
 * passes from drawUnit — most of the effect behind the body, one faint element
 * in front — so the sprite reads as standing INSIDE the effect rather than
 * under a sticker.
 *
 * House rules for anything added here: alpha <= 0.3 behind and <= 0.16 in
 * front, nothing wider than the sprite, and no reads of sim state that the sim
 * could then read back. Two auras DO read the snapshot (the outlaw's spree
 * ticks, the Druid's bear flag) — that direction is fine and is what makes
 * them feel attached to the kit.
 */
function drawAura(ctx: Ctx, u: Unit, front: boolean): void {
  const aura = AURA_BY_ID[u.defId];
  if (!aura || u.state === "dead") return;
  const t = performance.now() / 1000 + uidPhase01(u.uid) * 10;
  const x0 = u.pos.x;
  const y0 = u.pos.y;
  const c = aura.colors;
  ctx.save();
  switch (aura.kind) {
    case "wisps": {
      const wisps = front ? [3] : [0, 1, 2];
      for (const k of wisps) {
        // Each wisp loops its own rise; phases interleave so one is always live.
        const phase = (t * 0.45 + k * 0.27) % 1;
        const rise = phase * 30;
        const sway = Math.sin(t * 1.7 + k * 2.4) * (9 - k);
        const x = x0 + sway + (k - 1.5) * 7;
        const y = y0 - 4 - rise;
        const r = 2.2 + 1.2 * Math.sin(t * 3 + k);
        const fade = phase < 0.15 ? phase / 0.15 : 1 - (phase - 0.15) / 0.85;
        ctx.globalAlpha = (front ? 0.16 : 0.3) * Math.max(0, fade);
        auraDot(ctx, x, y, r * 2.4, c[k % c.length]);
      }
      break;
    }
    // Aegis Knight — two counter-rotating ward hexagons, the magic soak made
    // visible. Stroked (not filled) so the body stays legible through them.
    case "ward": {
      const rings = front ? [1] : [0];
      for (const k of rings) {
        const spin = t * (k === 0 ? 0.22 : -0.15) + k * 0.5;
        const rad = (k === 0 ? 21 : 14) + Math.sin(t * 0.9 + k) * 1.2;
        ctx.globalAlpha = front ? 0.14 : 0.26;
        ctx.strokeStyle = c[k % c.length];
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        for (let i = 0; i <= 6; i++) {
          const a = spin + (i / 6) * Math.PI * 2;
          // Squashed vertically: the arena reads as a ground plane, so a flat
          // ring sells "ward around the knight" better than a true circle.
          const px = x0 + Math.cos(a) * rad;
          const py = y0 - 6 + Math.sin(a) * rad * 0.55;
          if (i === 0) ctx.moveTo(px, py);
          else ctx.lineTo(px, py);
        }
        ctx.stroke();
      }
      break;
    }
    // Archmage — rune glyphs orbiting the body. Depth is real: a glyph on the
    // near half of the orbit is drawn in the FRONT pass, so the archmage stands
    // inside the ring. The colour walks the grimoire's schools on a slow timer.
    case "glyphs": {
      for (let k = 0; k < 3; k++) {
        const a = t * 0.6 + (k / 3) * Math.PI * 2;
        const near = Math.sin(a) > 0;
        if (near !== front) continue;
        const x = x0 + Math.cos(a) * 20;
        const y = y0 - 10 + Math.sin(a) * 6;
        // Each glyph drifts through the palette at its own offset, so the ring
        // is never one flat colour — the "changes colour per spell" read.
        const col = c[Math.floor(t * 0.5 + k * 1.7) % c.length];
        // ⚠ The tick strokes ON TOP of the glow, so the two alphas COMPOSITE —
        // 0.3 + 0.26 measured a 0.58 peak against the harness's <= 0.3 rule.
        // Both are budgeted for the sum, not read individually.
        ctx.globalAlpha = front ? 0.09 : 0.17;
        auraDot(ctx, x, y, 4.5, col);
        // A tiny rune tick inside the glow gives it a drawn, deliberate feel.
        // It is an X, so its two strokes cross ONE more time at the centre —
        // three alphas stack on that pixel, not two.
        ctx.globalAlpha = front ? 0.05 : 0.09;
        ctx.strokeStyle = col;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(x - 1.6, y - 1.6);
        ctx.lineTo(x + 1.6, y + 1.6);
        ctx.moveTo(x + 1.6, y - 1.6);
        ctx.lineTo(x - 1.6, y + 1.6);
        ctx.stroke();
      }
      break;
    }
    // Engineer — the workshop that follows him: steam venting up behind, the
    // odd amber spark popping in front.
    case "sparks": {
      if (front) {
        // One spark, arcing up and falling back under gravity.
        const phase = (t * 1.3) % 1;
        const x = x0 + 8 + Math.sin(t * 0.7) * 3;
        const y = y0 - 6 - (phase * 26 - phase * phase * 22);
        ctx.globalAlpha = 0.16 * (1 - phase);
        auraDot(ctx, x, y, 2.4, c[1]);
      } else {
        for (let k = 0; k < 2; k++) {
          const phase = (t * 0.4 + k * 0.5) % 1;
          const x = x0 - 9 + k * 4 + Math.sin(t * 0.8 + k * 2) * 3;
          const y = y0 - 8 - phase * 26;
          // Steam expands as it rises and thins out with it.
          ctx.globalAlpha = 0.24 * (1 - phase);
          auraDot(ctx, x, y, 3 + phase * 5, c[2]);
        }
        const sp = (t * 1.3 + 0.4) % 1;
        ctx.globalAlpha = 0.3 * (1 - sp);
        auraDot(ctx, x0 - 4 + Math.sin(t * 2) * 5, y0 - 4 - sp * 18, 2, c[0]);
      }
      break;
    }
    // Hunter — leaf motes drifting down past him, the beastmaster's woodland
    // trailing along. They fall (not rise) so he reads as moving through it.
    case "leaves": {
      const motes = front ? [2] : [0, 1];
      for (const k of motes) {
        const phase = (t * 0.3 + k * 0.37) % 1;
        const x = x0 + Math.sin(t * 0.9 + k * 2.1) * 12 + (k - 1) * 5;
        const y = y0 - 26 + phase * 32;
        ctx.globalAlpha = (front ? 0.15 : 0.28) * Math.sin(phase * Math.PI);
        // Leaves tumble as they fall — an ellipse whose rotation is the tumble.
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(t * 1.4 + k);
        ctx.fillStyle = c[k % c.length];
        ctx.beginPath();
        ctx.ellipse(0, 0, 2.6, 1.2, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
      break;
    }
    // Mystic Archer — a trailing arc of arcane fletchings, light and dark
    // alternating along it, sweeping around the body like a nocked shot's echo.
    case "fletching": {
      const n = front ? 1 : 4;
      for (let k = 0; k < n; k++) {
        const idx = front ? 0 : k;
        const a = t * 0.8 - idx * 0.35;
        const x = x0 + Math.cos(a) * 17;
        const y = y0 - 12 + Math.sin(a) * 9;
        // The trail fades along its length: the head is brightest.
        const fall = 1 - idx / 5;
        // ⚠ A chevron is one path with a corner, and the two segments overlap
        // AT the corner — stroking at 0.3 measured a 0.40 peak there. Budget
        // for the doubled pixel, not the nominal one.
        ctx.globalAlpha = (front ? 0.1 : 0.2) * fall;
        ctx.strokeStyle = c[idx % c.length];
        ctx.lineWidth = 1.3;
        // A chevron pointing along the arc — reads as fletching, not a dot.
        const dx = -Math.sin(a) * 3;
        const dy = Math.cos(a) * 3 * 0.55;
        ctx.beginPath();
        ctx.moveTo(x - dx - dy * 0.8, y - dy + dx * 0.8);
        ctx.lineTo(x + dx, y + dy);
        ctx.lineTo(x - dx + dy * 0.8, y - dy - dx * 0.8);
        ctx.stroke();
      }
      break;
    }
    // Outlaw — gunsmoke curling off him, THICKENING while Killing Spree runs.
    // The one aura that reads live kit state (`spreeTicks`), so the ultimate
    // announces itself without a HUD element.
    case "smoke": {
      const spree = (u.spreeTicks ?? 0) > 0;
      const heat = spree ? 1 : 0.45;
      const curls = front ? [2] : [0, 1];
      for (const k of curls) {
        const phase = (t * (spree ? 0.55 : 0.32) + k * 0.4) % 1;
        const x = x0 + (k - 1) * 6 + Math.sin(t * 1.1 + k * 2.3) * (4 + phase * 5);
        const y = y0 - 2 - phase * 24;
        ctx.globalAlpha = (front ? 0.16 : 0.3) * heat * (1 - phase);
        auraDot(ctx, x, y, 3 + phase * 6, spree ? c[1] : c[0]);
      }
      break;
    }
    // Slime Knight — ooze beading on the armour and dripping to the ground,
    // with a faint slick pooling at his feet. The undying gimmick, leaking.
    case "ooze": {
      if (front) {
        const phase = (t * 0.7 + 0.3) % 1;
        ctx.globalAlpha = 0.15 * (1 - phase * 0.6);
        auraDot(ctx, x0 + 5, y0 - 6 + phase * 26, 1.8, c[1]);
      } else {
        for (let k = 0; k < 2; k++) {
          const phase = (t * 0.55 + k * 0.5) % 1;
          const x = x0 - 7 + k * 13;
          // Accelerating fall: beads slowly, then drops.
          const y = y0 - 10 + phase * phase * 32;
          ctx.globalAlpha = 0.28 * (1 - phase * 0.5);
          auraDot(ctx, x, y, 2.2, c[k % c.length]);
        }
        // The slick underfoot, breathing slightly.
        ctx.globalAlpha = 0.18;
        ctx.fillStyle = c[0];
        ctx.beginPath();
        ctx.ellipse(x0, y0 + 22, 13 + Math.sin(t * 1.2) * 1.5, 4, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      break;
    }
    // Druid — pollen and fireflies blinking around him in caster form, turning
    // to drifting FUR MOTES once Bear Form triggers. Reads `transformed`, the
    // same flag the sprite switches bodies on, so the aura shifts with the kit.
    case "grove": {
      const bear = !!u.transformed;
      const motes = front ? [3] : [0, 1, 2];
      for (const k of motes) {
        const phase = (t * (bear ? 0.34 : 0.22) + k * 0.29) % 1;
        if (bear) {
          // Fur: shed outward and downward, no blink, earthy.
          const x = x0 + (k - 1.5) * 9 + Math.sin(t * 0.6 + k) * 4;
          const y = y0 - 16 + phase * 30;
          ctx.globalAlpha = (front ? 0.14 : 0.26) * Math.sin(phase * Math.PI);
          ctx.fillStyle = c[2];
          ctx.save();
          ctx.translate(x, y);
          ctx.rotate(t * 0.8 + k);
          ctx.fillRect(-1.8, -0.6, 3.6, 1.2);
          ctx.restore();
        } else {
          // Fireflies: rise, drift, and BLINK — the blink is what sells them.
          const blink = 0.45 + 0.55 * Math.sin(t * 3.1 + k * 1.9);
          const x = x0 + Math.sin(t * 0.8 + k * 1.6) * 14;
          const y = y0 - 4 - phase * 28;
          ctx.globalAlpha =
            (front ? 0.16 : 0.3) * Math.max(0, blink) * Math.sin(phase * Math.PI);
          auraDot(ctx, x, y, 2.6, c[k % 2]);
        }
      }
      break;
    }
  }
  ctx.restore();
}

/**
 * Aura internals, exposed for the browser harness (`/mockups/aura-verify.html`).
 *
 * Auras cannot be probed through `renderBattle`: the procedural sprites animate
 * off the same wall clock, so "diff a band around the unit" measures the sprite
 * as much as the aura, and a control unit does NOT read zero. Pulling the two
 * draw passes out lets the harness render an aura alone on a blank canvas,
 * where "no pixels" and "pixels that change" are unambiguous.
 */
export const __auraTest = { AURA_BY_ID, drawAura };

// One reusable offscreen for tinting a body: the white hit flash, a heal's
// glow, a caster's charge. The body is drawn into it, washed with each tint
// using source-atop (so only the sprite's own pixels change colour), and
// composited back. Grows to the largest body seen, never shrinks.
let flashCanvas: HTMLCanvasElement | null = null;

/**
 * Draw `draw` (a sprite in world space under `ctx`'s transform) washed by each
 * tint in turn (`a` 0..1; later tints sit on top). `cx/cy` + the half extents
 * bound the sprite in world px. The transform is translate + uniform scale (the
 * field transform), so the world box maps to an axis-aligned device box.
 * A tint with a `band` washes only a soft horizontal stripe at that world y
 * (the Mirror Image's shimmer) instead of the whole body.
 */
function drawTinted(
  ctx: Ctx,
  cx: number,
  cy: number,
  halfW: number,
  up: number,
  down: number,
  tints: SummonTint[],
  draw: (c: Ctx) => void
): void {
  const m = ctx.getTransform();
  const left = Math.floor(m.a * (cx - halfW) + m.e);
  const top = Math.floor(m.d * (cy - up) + m.f);
  const w = Math.ceil(m.a * halfW * 2) + 2;
  const h = Math.ceil(m.d * (up + down)) + 2;
  if (w <= 0 || h <= 0) return;
  if (!flashCanvas) flashCanvas = document.createElement("canvas");
  if (flashCanvas.width < w) flashCanvas.width = w;
  if (flashCanvas.height < h) flashCanvas.height = h;
  const f = flashCanvas.getContext("2d");
  if (!f) {
    draw(ctx);
    return;
  }
  f.setTransform(1, 0, 0, 1, 0, 0);
  f.globalAlpha = 1;
  f.globalCompositeOperation = "source-over";
  f.clearRect(0, 0, w, h);
  f.setTransform(m.a, m.b, m.c, m.d, m.e - left, m.f - top);
  draw(f);
  f.setTransform(1, 0, 0, 1, 0, 0);
  f.globalCompositeOperation = "source-atop";
  for (const t of tints) {
    if (t.a <= 0) continue;
    f.globalAlpha = Math.min(1, t.a);
    if (t.band) {
      const yc = m.d * t.band.y + m.f - top;
      const hh = Math.max(1, m.d * t.band.h);
      const g = f.createLinearGradient(0, yc - hh, 0, yc + hh);
      g.addColorStop(0, `rgba(${t.band.rgb},0)`);
      g.addColorStop(0.5, `rgba(${t.band.rgb},1)`);
      g.addColorStop(1, `rgba(${t.band.rgb},0)`);
      f.fillStyle = g;
      f.fillRect(0, yc - hh, w, hh * 2);
    } else {
      f.fillStyle = t.color;
      f.fillRect(0, 0, w, h);
    }
  }
  f.globalCompositeOperation = "source-over";
  f.globalAlpha = 1;
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(flashCanvas, 0, 0, w, h, left, top, w, h);
  ctx.restore();
}

/** `pass`: this one is inside a way of the arena (engine/ArenaStage) — how dark
 *  it is there, how faded; no health bar or status icons in there. */
function drawUnit(ctx: Ctx, u: Unit, dir8: number, now: number, pass?: Passing | null): void {
  const pixel = getSettings().pixelArt && hasPixelArt(artOf(u));
  // Called every frame even mid-freeze: it keeps learning the swing period.
  const phase = animPhaseOf(u, now);
  const mo = unitMotion(u, dir8, phase, pixel, now);
  // A fallen body that has finished fading draws NOTHING. Without this, sprites
  // that set globalAlpha internally (slime jelly, zombie rot, wisp glows) stomp
  // the fade and linger.
  if (mo.hidden) return;
  // A summon's entrance (engine/SummonFx): its rift, crate or sprout stands in
  // the unit's depth slot behind the body, and the body may not be out yet.
  if (!inPixels) drawSummonBack(ctx, u, now);
  else if (isArriving(u.uid)) piece(ctx, around(null, u.pos.x, u.pos.y, 80, 100, 90), (c) => drawSummonBack(c, u, now, true));
  const sf = unitSummon(u, now, pixel);
  if (sf.hidden) return;
  ctx.save();
  const stealthed = u.effects.some((e) => e.type === "stealth");
  if (u.state === "dead") {
    ctx.globalAlpha = mo.alpha;
  } else if (stealthed) {
    // Ghostly while vanished — faintly visible to the player, untargetable to foes.
    ctx.globalAlpha = 0.3;
  }
  ctx.globalAlpha *= sf.alpha * (pass?.alpha ?? 1);
  // Knockback slides the whole body, shadow and aura included — and so does
  // an entrance's run-in, fling or slide.
  ctx.translate(mo.dx + sf.dx, mo.dy + sf.dy);
  // Rising out of the ground (a grave, a crate, a flower): clip at the feet
  // line, then sink the body below it.
  const feet = u.pos.y + SPRITE_FEET;
  if (sf.sink > 0) {
    ctx.beginPath();
    ctx.rect(u.pos.x - 120, feet - 400, 240, 402);
    ctx.clip();
  }
  if (sf.sink !== 0) ctx.translate(0, sf.sink);
  // Growing into place (the imp out of its rift), about the feet.
  if (sf.scale !== 1) {
    ctx.translate(u.pos.x, feet);
    ctx.scale(sf.scale, sf.scale);
    ctx.translate(-u.pos.x, -feet);
  }

  // Spell effects on this body (engine/SpellFx): a caster floats while it
  // charges, a slam bounces its victim, heals and casts tint the sprite.
  const sp = unitSpell(u, now);
  const lift = mo.lift + sp.lift + sf.lift;

  const bs = bossScaleOf(u);
  ctx.save();
  ctx.translate(0, -lift);
  const worn = wearsSpell(u, now);
  const near = around(null, u.pos.x, u.pos.y, 40 * bs, 66 * bs, 38);
  // Wisps behind the body, then stun stars on the far side of the head.
  if (!inPixels || worn || AURA_BY_ID[u.defId]) {
    piece(ctx, near, (c) => {
      drawAura(c, u, false);
      drawUnitBack(c, u, now);
    });
  }
  ctx.restore();

  // A hit-stop holds the procedural pose by holding its clock.
  const body = mo.animTime === null ? u : { ...u, animTime: mo.animTime };
  const opts = {
    battle: true,
    dir8: mo.dir8,
    animPhase: mo.animPhase,
    displacing: isDisplacing(u),
    sheep: isSheep(u.uid),
    motion:
      sp.lift || sf.lift || sf.sx !== 1 || sf.sy !== 1
        ? {
            ...mo.sprite,
            lift,
            sx: (mo.sprite.sx ?? 1) * sf.sx,
            sy: (mo.sprite.sy ?? 1) * sf.sy,
          }
        : mo.sprite,
  };
  // Entrance and spell tints first, the white hit flash on top (it must
  // always read).
  const tints: SummonTint[] = [...sf.tints, ...sp.tints];
  if (mo.white > 0) tints.push({ color: "#ffffff", a: mo.white });
  if (pass && pass.dark > 0) tints.push({ color: "#0b090d", a: pass.dark });
  if (tints.length > 0 && !stealthed) {
    drawTinted(
      ctx,
      u.pos.x,
      u.pos.y,
      52 * bs,
      72 * bs + lift,
      38 * bs,
      tints,
      (c) => drawUnitSprite(c, body, u.pos.x, u.pos.y, opts)
    );
  } else {
    drawUnitSprite(ctx, body, u.pos.x, u.pos.y, opts);
  }

  ctx.save();
  ctx.translate(0, -lift);
  // One faint wisp drifting in front, the shield bubble (it replaced the flat
  // ring) and the near stun stars.
  if (!inPixels || worn || AURA_BY_ID[u.defId]) {
    piece(ctx, near, (c) => {
      drawAura(c, u, true);
      drawUnitFront(c, u, now);
    });
  }
  ctx.restore();
  const smoke = puffArea(u);
  if (smoke) piece(ctx, smoke, (c) => drawPuff(c, u));

  ctx.restore();

  // Mid-entrance (still in the ground, still flying in) the bar waits.
  if (u.state !== "dead" && sf.bars && !pass) {
    drawHealthBar(ctx, u);
    drawStatusIcons(ctx, u);
  }
}

// The post-victory campfire is drawn in TWO passes so it composites correctly
// with the walking warband:
//   • drawCampfireGround — the ground glow + logs + embers. These lie flat on
//     the floor, so they draw with the ground decals (traps), UNDER every unit
//     — a hero walking across the fire steps over the logs, never behind them.
//   • drawCampfireFlame — the flame (lit) or the rising smoke (doused). These
//     stand up off the ground, so they slot into the unit y-sort: a hero in
//     front of the fire occludes it, one behind is occluded by it.
// Presentation-only — the outro passes the position; the sim knows nothing.

/** Ground-decal pass: glow + logs + embers (always beneath the units). */
function drawCampfireGround(
  ctx: Ctx,
  x: number,
  y: number,
  t: number,
  doused: boolean
): void {
  if (inPixels) {
    pixelLogs(ctx, inPixels, x, y, t, doused);
    return;
  }
  ctx.save();
  ctx.translate(x, y);

  if (doused) {
    // Faint dying-ember glow.
    const eg = ctx.createRadialGradient(0, 2, 1, 0, 2, 20);
    eg.addColorStop(0, "rgba(200, 80, 25, 0.14)");
    eg.addColorStop(1, "rgba(200, 80, 25, 0)");
    ctx.fillStyle = eg;
    ctx.beginPath();
    ctx.ellipse(0, 2, 20, 10, 0, 0, Math.PI * 2);
    ctx.fill();

    // Charred logs (near-black with a cool ashen edge).
    for (const rot of [0.42, -0.4]) {
      ctx.save();
      ctx.rotate(rot);
      ctx.fillStyle = "#171310";
      ctx.beginPath();
      ctx.roundRect(-14, 3, 28, 6, 3);
      ctx.fill();
      ctx.fillStyle = "rgba(150, 140, 128, 0.28)";
      ctx.beginPath();
      ctx.roundRect(-13, 3, 26, 1.6, 1);
      ctx.fill();
      ctx.restore();
    }
    // A last ember pulsing in the ash.
    const ember = 0.4 + Math.sin(t * 3) * 0.25;
    ctx.fillStyle = `rgba(200, 70, 20, ${Math.max(0, ember)})`;
    ctx.beginPath();
    ctx.arc(0, 5, 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
    return;
  }

  const flick = 0.85 + Math.sin(t * 9) * 0.1 + Math.sin(t * 21) * 0.05;
  // Ground glow.
  const glow = ctx.createRadialGradient(0, 0, 2, 0, 0, 46 * flick);
  glow.addColorStop(0, "rgba(255, 170, 70, 0.42)");
  glow.addColorStop(1, "rgba(255, 170, 70, 0)");
  ctx.fillStyle = glow;
  ctx.beginPath();
  ctx.ellipse(0, 2, 46 * flick, 22 * flick, 0, 0, Math.PI * 2);
  ctx.fill();

  // Crossed logs.
  ctx.fillStyle = "#4a3320";
  for (const rot of [0.42, -0.4]) {
    ctx.save();
    ctx.rotate(rot);
    ctx.beginPath();
    ctx.roundRect(-14, 3, 28, 6, 3);
    ctx.fill();
    ctx.restore();
  }
  // Log end-grain embers.
  ctx.fillStyle = "#ff7a1e";
  ctx.beginPath();
  ctx.arc(0, 5, 2.4, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

/** Upright pass: the flame (lit) or smoke wisp (doused), y-sorted with units. */
function drawCampfireFlame(
  ctx: Ctx,
  x: number,
  y: number,
  t: number,
  doused: boolean
): void {
  if (inPixels) {
    pixelFlame(ctx, inPixels, x, y, t, doused);
    return;
  }
  ctx.save();
  ctx.translate(x, y);

  if (doused) {
    // Smoke wisp: puffs rising from the embers, drifting and thinning.
    const puffs = 4;
    for (let i = 0; i < puffs; i++) {
      const p = (t * 0.32 + i / puffs) % 1; // 0 at the embers → 1 up high
      const rise = p * 46;
      const drift = Math.sin(t * 1.3 + i * 1.7) * 6 * p;
      const r = 2.5 + p * 7;
      const alpha = Math.sin(p * Math.PI) * 0.3; // fade in then out
      if (alpha <= 0.01) continue;
      const smoke = ctx.createRadialGradient(drift, 2 - rise, 0, drift, 2 - rise, r);
      smoke.addColorStop(0, `rgba(120, 116, 110, ${alpha})`);
      smoke.addColorStop(1, "rgba(120, 116, 110, 0)");
      ctx.fillStyle = smoke;
      ctx.beginPath();
      ctx.arc(drift, 2 - rise, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
    return;
  }

  const flick = 0.85 + Math.sin(t * 9) * 0.1 + Math.sin(t * 21) * 0.05;
  const h = 26 * flick;
  // Flame body (orange over a warm tip).
  ctx.shadowColor = "rgba(255, 150, 50, 0.9)";
  ctx.shadowBlur = 16;
  const body = ctx.createLinearGradient(0, 4, 0, 4 - h);
  body.addColorStop(0, "#c25e10");
  body.addColorStop(0.55, "#f5b301");
  body.addColorStop(1, "#ffe9a8");
  ctx.fillStyle = body;
  ctx.beginPath();
  ctx.moveTo(0, 4);
  ctx.quadraticCurveTo(-9, 4 - h * 0.5, 0, 4 - h);
  ctx.quadraticCurveTo(9, 4 - h * 0.5, 0, 4);
  ctx.fill();
  // Inner core.
  ctx.shadowBlur = 0;
  ctx.fillStyle = "rgba(255, 240, 190, 0.9)";
  ctx.beginPath();
  ctx.moveTo(0, 3);
  ctx.quadraticCurveTo(-4, 3 - h * 0.45, 0, 3 - h * 0.62);
  ctx.quadraticCurveTo(4, 3 - h * 0.45, 0, 3);
  ctx.fill();
  ctx.restore();
}

// A reward chest sitting ON the arena floor during the continue-deeper outro.
// Like the campfire it draws in two passes, and for the same reason: a ground
// glow (an inviting "tap me" pulse while closed) THEN the chest body — both
// under every unit, exactly how the fire's logs work. The chest is a low prop
// the band gathers in front of and then files past on the way out; y-sorting it
// meant the exit walk (up-field, across the chest's own y) put the chest ON TOP
// of the departing heroes. A hero steps over the chest, never behind it — the
// same trade the campfire logs already make. The body art is the SHARED core
// from assets/chestArt.ts, mapped from its 120×112 box into world space.
export interface FloorChest {
  x: number;
  y: number;
  tier: ChestTier;
  /** ms since the open tap (0 = closed idle). */
  t: number;
  opening: boolean;
  /** Reveal-burst sparkles, spawned once by the outro at the open beat. */
  sparkles: Sparkle[];
  /** Free-running clock for idle aura motion — rises whether or not the chest
   *  has been tapped (see drawChest's `ambientMs`). Only the legendary tier
   *  reads it; the outro advances it every frame. */
  clock: number;
}

/** How wide the chest's 120-unit draw box maps to, in world px. */
const CHEST_DRAW_W = 58;

/** Ground pass: a soft inviting glow while the chest is still closed (drawn with
 *  the decals, under the units). The chest's own contact shadow lives in the
 *  body pass (chestArt), so this adds none. */
function drawFloorChestGround(ctx: Ctx, c: FloorChest, t: number): void {
  if (c.opening) return;
  ctx.save();
  ctx.translate(c.x, c.y);
  const pulse = 0.5 + Math.sin(t * 3.2) * 0.5;
  const g = ctx.createRadialGradient(0, -8, 2, 0, -8, 36);
  g.addColorStop(0, `rgba(255, 224, 138, ${(0.10 + pulse * 0.12).toFixed(3)})`);
  g.addColorStop(1, "rgba(255, 224, 138, 0)");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.ellipse(0, -8, 36, 26, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

/** Body pass: the chest itself, mapped from chestArt's local box so its ground
 *  contact (local 60,96) lands on the world anchor (c.x, c.y). Ground clutter
 *  like the campfire's logs — drawn before the units, never y-sorted. */
function drawFloorChestBody(ctx: Ctx, c: FloorChest): void {
  if (inPixels) {
    const pic = chestPicture(`${c.x}:${c.y}`, c.tier, c.opening ? c.t : 0, c.clock);
    // Its strip is still on its way: nothing yet, rather than the old chest.
    if (pic) inSpritePixels(ctx, inPixels, c.x, c.y, (g) => g.drawImage(pic, -CHEST_X, -CHEST_FOOT, CHEST_CELL, CHEST_CELL));
    return;
  }
  const s = CHEST_DRAW_W / VIEW_W;
  ctx.save();
  ctx.translate(c.x, c.y);
  ctx.scale(s, s);
  ctx.translate(-60, -96);
  drawChest(ctx, c.tier, c.opening ? c.t : 0, c.sparkles, c.clock);
  ctx.restore();
}

/** A basic shot (an arrow). Fireball and Frost Blast are drawn by SpellFx;
 *  every shot flies on the same shallow arc, nose along its path. */
function drawProjectile(ctx: Ctx, p: BattleSnapshot["projectiles"][number]): void {
  const arc = projectileArc(p);
  ctx.save();
  ctx.translate(p.pos.x, p.pos.y - arc.lift);
  ctx.rotate(arc.angle);
  ctx.strokeStyle = p.color;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(-6, 0);
  ctx.lineTo(6, 0);
  ctx.stroke();
  ctx.fillStyle = p.color;
  ctx.beginPath();
  ctx.moveTo(6, 0);
  ctx.lineTo(2, -2);
  ctx.lineTo(2, 2);
  ctx.fill();
  ctx.restore();
}

// A jagged lightning bolt between two points. Per-frame jitter makes it flicker
// (reads as electricity). Render-only — Math.random here never touches the sim.
function drawBolt(
  ctx: Ctx,
  from: { x: number; y: number },
  to: { x: number; y: number }
): void {
  const segments = 6;
  ctx.beginPath();
  ctx.moveTo(from.x, from.y);
  for (let i = 1; i < segments; i++) {
    const f = i / segments;
    const jx = (Math.random() - 0.5) * 14;
    const jy = (Math.random() - 0.5) * 14;
    ctx.lineTo(from.x + (to.x - from.x) * f + jx, from.y + (to.y - from.y) * f + jy);
  }
  ctx.lineTo(to.x, to.y);
  ctx.stroke();
}

function drawVfx(ctx: Ctx, v: BattleSnapshot["vfx"][number]): void {
  const t = 1 - v.life / v.maxLife;
  ctx.save();
  ctx.globalAlpha = 1 - t;
  switch (v.kind) {
    case "slam": {
      ctx.strokeStyle = v.color;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(v.pos.x, v.pos.y, 6 + t * 26, 0, Math.PI * 2);
      ctx.stroke();
      break;
    }
    case "frost":
    case "burn_burst": {
      ctx.fillStyle = v.color;
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * Math.PI * 2;
        const r = t * 20;
        ctx.beginPath();
        ctx.arc(v.pos.x + Math.cos(a) * r, v.pos.y + Math.sin(a) * r, 3 * (1 - t), 0, Math.PI * 2);
        ctx.fill();
      }
      break;
    }
    case "shield_pop": {
      ctx.strokeStyle = v.color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(v.pos.x, v.pos.y, 10 + t * 18, 0, Math.PI * 2);
      ctx.stroke();
      break;
    }
    case "death": {
      ctx.fillStyle = v.color;
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2;
        const r = t * 24;
        ctx.globalAlpha = (1 - t) * 0.7;
        ctx.fillRect(v.pos.x + Math.cos(a) * r, v.pos.y + Math.sin(a) * r, 3, 3);
      }
      break;
    }
    case "lightning": {
      if (v.to) {
        // Wide faint glow, then a bright white core — both jagged and flickering.
        ctx.globalAlpha = (1 - t) * 0.35;
        ctx.strokeStyle = v.color;
        ctx.lineWidth = 4;
        drawBolt(ctx, v.pos, v.to);
        ctx.globalAlpha = 1 - t;
        ctx.strokeStyle = "#ffffff";
        ctx.lineWidth = 1.5;
        drawBolt(ctx, v.pos, v.to);
      }
      break;
    }
  }
  ctx.restore();
}

const joined = (a: Area | null, b: Area | null): Area | null =>
  a && b
    ? { x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1) }
    : a ?? b;

/** Settings → Screen shake off. */
const NO_SHAKE = { x: 0, y: 0 };

function drawFloatingText(ctx: Ctx, ft: BattleSnapshot["floatingTexts"][number]): void {
  const t = 1 - ft.life / ft.maxLife;
  if (inPixels) {
    pixelNumber(ctx, inPixels, ft.value, ft.kind, ft.pos.x, ft.pos.y, t);
    return;
  }
  ctx.save();
  ctx.globalAlpha = 1 - t;
  ctx.font = "bold 14px 'Trebuchet MS', sans-serif";
  ctx.textAlign = "center";
  const color =
    ft.kind === "heal" ? "#4ade80" : ft.kind === "crit" ? "#fbbf24" : "#fca5a5";
  ctx.fillStyle = color;
  ctx.strokeStyle = "rgba(0,0,0,0.7)";
  ctx.lineWidth = 3;
  const y = ft.pos.y - t * 22;
  ctx.strokeText(ft.value, ft.pos.x, y);
  ctx.fillText(ft.value, ft.pos.x, y);
  ctx.restore();
}

/** Paint a full frame. */
function drawTrap(ctx: Ctx, t: BattleSnapshot["traps"][number]): void {
  if (inPixels) {
    if (t.rider?.effectType === "burn") pixelVent(ctx, inPixels, t.x, t.y, performance.now() / 1000);
    else pixelTrap(ctx, inPixels, t.x, t.y);
    return;
  }
  ctx.save();
  ctx.translate(t.x, t.y);
  // steel jaw ring
  ctx.strokeStyle = "#9ca3af";
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.arc(0, 0, 9, 0, Math.PI * 2);
  ctx.stroke();
  // teeth around the ring
  ctx.fillStyle = "#d1d5db";
  for (let a = 0; a < Math.PI * 2 - 0.01; a += Math.PI / 4) {
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * 7, Math.sin(a) * 7);
    ctx.lineTo(Math.cos(a + 0.2) * 13, Math.sin(a + 0.2) * 13);
    ctx.lineTo(Math.cos(a + 0.4) * 7, Math.sin(a + 0.4) * 7);
    ctx.closePath();
    ctx.fill();
  }
  // pressure plate
  ctx.fillStyle = "#6b4423";
  ctx.beginPath();
  ctx.arc(0, 0, 4, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

/** Presentation-only overlays the outro layers onto the resolved match. */
export interface RenderExtras {
  /** World-space campfire, drawn y-sorted with the units. `doused` swaps the
   *  flame for charred logs + a rising smoke wisp. */
  campfire?: { x: number; y: number; doused?: boolean } | null;
  /** World-space reward chest(s) on the arena floor, y-sorted with the units.
   *  One during the continue-deeper reward beat; three in a treasure room. */
  chests?: FloorChest[] | null;
  /** Pixel-sprite facings (index into `DIRS`) by uid, for units a walk
   *  cinematic is directing. They win over `facingOf`, which looks at the
   *  unit's battle target — a corpse, or nothing, once the fight is over. */
  facings?: ReadonlyMap<string, number> | null;
  /** The pixel arena this battle is fought in. Until its picture is in, the
   *  field stays dark; if it will not load (or pixel sprites are off) the old
   *  backdrop is drawn instead. */
  stage?: ArenaStage | null;
  /** Draws the monsters still on their way in. Needs `stage`. */
  entrances?: EntranceFx | null;
  /** How far the clock is into the next tick, 0..1 (0 while it is held). */
  tickFrac?: number;
  /** The way the band is leaving by. */
  leaving?: GateDir | null;
  /** Who is fading away, and how much of them still shows (0..1), by uid. */
  fading?: ReadonlyMap<string, number> | null;
  /** The player has a unit to place: show where it can go. */
  placing?: boolean;
}

/** What lies on the ground, and what flies over everyone, in the pixel look. */
const groundLayer = new PixelLayer();
const overLayer = new PixelLayer();

export function renderBattle(
  ctx: Ctx,
  snap: BattleSnapshot,
  themeId: ArenaThemeId = "grassField",
  extras?: RenderExtras
): void {
  const theme = ARENA_THEMES[themeId];
  const bufW = ctx.canvas.width;
  const bufH = ctx.canvas.height;
  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const now = performance.now() / 1000;
  inPixels = getSettings().pixelArt ? spritePixel(scale) : 0;
  pixelRatio = inPixels ? scale / inPixels : 1;
  screenTop = -offsetY / scale;

  // Battle motion (engine/MotionFx): read this snapshot's hits, kills, turns
  // and arrivals before anything draws. Then the spell effects (engine/SpellFx):
  // heals landing, casts charging and going off, impacts, shields, stuns. Then
  // the summon entrances (engine/SummonFx): skeletons rising, imps through rifts.
  const stage = getSettings().pixelArt ? extras?.stage ?? null : null;
  const arena = stage && stage.prepare(bufW, bufH) ? stage : null;
  const waiting = !!stage && !arena && !stage.failed;
  observeMotion(snap, now, !!arena);
  observeSpells(snap, now);
  observeSheep(snap, now);
  observeSummons(snap, now, !!arena);

  // Whoever is still coming in: worked out first, because an entrance opens
  // ways and can shake the room.
  const coming =
    arena && extras?.entrances
      ? extras.entrances.layers(snap.arrivals ?? [], now, extras.tickFrac ?? 0, Math.max(1, Math.round(scale)), (c, u, d, pass) =>
          drawUnit(c, u, d, now, pass)
        )
      : null;
  if (arena && extras?.leaving) arena.open(extras.leaving, now);

  // Screen shake on kills and crits shifts the whole frame. The background is
  // painted once unshifted first, so the strip the shake uncovers at the edge
  // shows arena rather than the last frame.
  const shake = getSettings().screenShake ? { ...shakeOffset(now) } : { ...NO_SHAKE };
  if (arena && coming && getSettings().screenShake && !prefersReducedMotion()) {
    shake.x += (coming.shake.x * arena.pixel) / scale;
    shake.y += (coming.shake.y * arena.pixel) / scale;
  }
  // A boss too tall for a short window: the view tilts up to him.
  const tilt = arena && coming ? coming.tilt : 0;
  shake.y += tilt / scale;
  const shaking = shake.x !== 0 || shake.y !== 0;
  const still = getSettings().graphics !== "high" || prefersReducedMotion();
  const backdrop = () => {
    if (arena) arena.drawRoom(ctx, now, still);
    else if (waiting) {
      ctx.fillStyle = "#0b090d";
      ctx.fillRect(0, 0, bufW, bufH);
    } else ctx.drawImage(getBackground(theme), 0, 0, FIELD_WIDTH, FIELD_HEIGHT, 0, 0, bufW, bufH);
  };
  if (shaking) backdrop();
  ctx.save();
  if (shaking) ctx.translate(shake.x * scale, shake.y * scale);

  // --- Fill layer: background + ambient accents + zones span the WHOLE buffer,
  // so the arena reaches the screen edges with no black letterbox bars. The
  // buffer is sized to the display box's aspect (BattleScreen), and the
  // background art is abstract, so stretching it to fill is imperceptible. ---
  backdrop();
  if (arena && tilt > 0) arena.drawLoft(ctx, tilt);
  if (!stage || stage.failed) drawZones(ctx, theme, bufW, scale, offsetY);
  else if (arena && extras?.placing) drawPlacing(ctx, scale, offsetX, offsetY);

  // Ambient theme animation (candle/torch flames, embers, fireflies, glyphs).
  // These belong to the BACKDROP — each animated flame sits on a static base
  // that `build()` paints into the background (see arenaThemes: "flames animate
  // in accents"), and side-wall sconces sit at the very edges. So accents must
  // share the background's STRETCH-to-fill transform, NOT the world transform —
  // otherwise the flame drifts off its candle when the arena widens. Kept in
  // the original order (over the zone tints, under the units) so the blend is
  // byte-identical to before once the buffer is 480×720.
  if (getSettings().graphics === "high" && (!stage || stage.failed)) {
    ctx.save();
    ctx.scale(bufW / FIELD_WIDTH, bufH / FIELD_HEIGHT);
    theme.accents?.(ctx, performance.now() / 1000);
    ctx.restore();
  }

  // --- World layer: everything positional lives in the fixed 480×720 world
  // space, translated + uniformly scaled so the fight sits centered and
  // undistorted; the margin either side is filled by the layer above. ---
  ctx.save();
  ctx.translate(offsetX, offsetY);
  ctx.scale(scale, scale);

  // The holes, puddles and rubble the monsters' entrances leave on the floor.
  if (coming) for (const draw of coming.ground) draw(ctx);

  // Ground-level markers under the units.
  for (const t of snap.traps) drawTrap(ctx, t);

  // The outro campfire's glow + logs are ground clutter — draw them with the
  // decals, UNDER every unit, so a hero walking across the fire steps over the
  // logs. Its flame/smoke (below) rise off the ground and instead join the
  // unit y-sort so front heroes occlude them.
  const camp = extras?.campfire;
  if (camp) drawCampfireGround(ctx, camp.x, camp.y, now, camp.doused ?? false);

  // The reward chest is ground clutter, glow AND body — the same treatment as
  // the fire's logs. The band gathers in FRONT of it (nearer the camera) so it
  // still reads as standing behind them, and when they file out up-field they
  // step over it instead of vanishing behind it.
  const chests = extras?.chests;
  if (chests) {
    // (The pixel chest carries its own light.)
    if (!inPixels) for (const c of chests) drawFloorChestGround(ctx, c, now);
    // Still y-sorted among THEMSELVES, so a treasure room's hoard keeps its
    // depth if the spread ever tightens enough for them to overlap.
    for (const c of [...chests].sort((a, b) => a.y - b.y)) {
      drawFloorChestBody(ctx, c);
    }
  }

  // Draw units sorted by y for simple depth ordering. The campfire's upright
  // flame/smoke slots in as a pseudo-unit at the fire's base, so heroes below
  // it occlude it and those behind sit behind.
  // One lookup table per frame so each unit can find what it is facing without
  // rescanning the roster (and without the sim having to store a direction).
  const posByUid = new Map(snap.units.map((u) => [u.uid, u.pos]));
  const onField = new Set(posByUid.keys());
  pruneSwingTicks(onField);

  // Landing and toppling dust lies on the ground, under every body.
  const particles = motionParticles(now);
  const drawGround = (c: Ctx) => {
    for (const d of particles.dusts) drawDust(c, d.x, d.y, d.p);
    // So do rune circles, scorch marks, frost, cracks and the shadows of shots.
    drawSpellGround(c, snap, now);
    // And the summon entrances' marks: graves, rift glow, skids, puddles, petals.
    drawSummonGround(c, now, inPixels > 0);
  };
  const busy = inPixels ? joined(spellArea(snap), summonArea()) : null;
  if (inPixels) {
    let area = busy;
    for (const d of particles.dusts) area = around(area, d.x, d.y, 50, 10, 44);
    groundLayer.draw(ctx, inPixels, area, now, drawGround);
  } else drawGround(ctx);

  const drawList: { y: number; draw: () => void }[] = [];
  // Whoever is inside the far way, or among trees — coming in, or the band on its
  // way out — is drawn before what stands in front of that way. The doors at the
  // sides stand in the room, so they are sorted in like anybody else.
  const inWay: { y: number; way: GateDir; draw: () => void }[] = [];
  const apart = (way: GateDir) => way === "n" || !!arena?.grown(way);
  const leaving = extras?.leaving ?? null;
  for (const u of snap.units) {
    const going = arena && leaving && u.team === "player" && u.state !== "dead";
    const pass = going ? arena.passing(leaving, u.pos) : null;
    // No health bars from the moment they set off, nor on whoever fades away.
    const fade = extras?.fading?.get(u.uid);
    const how = pass ?? (going || fade !== undefined ? { dir: leaving ?? "n", dark: 0, alpha: fade ?? 1 } : null);
    const look = extras?.facings?.get(u.uid) ?? facingOf(u, posByUid);
    looking.set(u.uid, look);
    const draw = () => drawUnit(ctx, u, look, now, how);
    if (pass) arena!.brush({ x: u.pos.x, y: u.pos.y + 26 }, now, 1);
    if (pass && apart(pass.dir)) inWay.push({ y: u.pos.y, way: pass.dir, draw });
    else drawList.push({ y: u.pos.y, draw });
  }
  for (const b of coming?.bodies ?? []) {
    const draw = () => b.draw(ctx);
    if (b.way && apart(b.way)) inWay.push({ y: b.y, way: b.way, draw });
    else drawList.push({ y: b.y, draw });
  }
  // The picture's own pieces are measured in screen pixels.
  const between = (draw: () => void) => {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, shaking ? shake.x * scale : 0, shaking ? shake.y * scale : 0);
    draw();
    ctx.restore();
  };
  for (const door of arena?.doors() ?? []) {
    drawList.push({ y: door.y, draw: () => between(() => door.draw(ctx)) });
  }
  if (arena && inWay.length > 0) {
    inWay.sort((a, b) => a.y - b.y);
    for (const way of ["n", "w", "e"] as const) {
      const here = inWay.filter((q) => q.way === way);
      if (here.length === 0) continue;
      const trees = arena.grown(way);
      here.forEach((q, i) => {
        q.draw();
        // Each walks between the trees: those nearer than he is cover him.
        if (trees) between(() => arena.drawTrees(ctx, way, q.y, here[i + 1]?.y ?? Infinity));
      });
      if (!trees) between(() => arena.drawCover(ctx, way));
    }
  }
  if (camp) {
    drawList.push({
      y: camp.y,
      draw: () => drawCampfireFlame(ctx, camp.x, camp.y, now, camp.doused ?? false),
    });
  }
  drawList.sort((a, b) => a.y - b.y);
  for (const item of drawList) item.draw();
  if (arena) {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, shaking ? shake.x * scale : 0, shaking ? shake.y * scale : 0);
    arena.drawLeaves(ctx, now);
    ctx.restore();
  }

  const drawOver = (c: Ctx) => {
    // Hit sparks burst in front of the bodies.
    for (const s of particles.sparks) drawSpark(c, s.x, s.y, s.p);
    // Heal light, casting energy, impact embers and shards, slam dust.
    drawSpellOverlay(c, now);
    // Summon entrances: flying dirt, embers, leaves, sparks, goo, sparkles.
    drawSummonOverlay(c, now, inPixels > 0);

    // A vfx with a `look` is drawn by SpellFx instead (it keeps its kind only
    // for its sound).
    for (const v of snap.vfx) if (!v.look) drawVfx(c, v);
    for (const p of snap.projectiles) {
      if (!drawSpellProjectile(c, p, now)) drawProjectile(c, p);
    }
  };
  if (inPixels) {
    let area = busy;
    for (const s of particles.sparks) area = around(area, s.x, s.y, 22, 22, 22);
    for (const v of snap.vfx) {
      if (v.look) continue;
      area = around(area, v.pos.x, v.pos.y, 40, 40, 40);
      if (v.to) area = around(area, v.to.x, v.to.y, 20, 20, 20);
    }
    overLayer.draw(ctx, inPixels, area, now, drawOver);
  } else drawOver(ctx);
  if (getSettings().damageNumbers) {
    for (const ft of snap.floatingTexts) drawFloatingText(ctx, ft);
  }

  ctx.restore(); // world layer
  ctx.restore(); // screen shake
  // A new room comes up out of the dark, and the one behind sinks back into it.
  if (arena) arena.drawFade(ctx, now);
}

/** A hit spark: a white core and eight rays flying outward, `p` 0..1. */
function drawSpark(ctx: Ctx, x: number, y: number, p: number): void {
  const k = 1 - p;
  ctx.save();
  ctx.strokeStyle = `rgba(255,246,200,${k})`;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4 + 0.3;
    const r0 = 3 + p * 5;
    const r1 = 6 + p * 11;
    ctx.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0);
    ctx.lineTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1);
  }
  ctx.stroke();
  ctx.fillStyle = `rgba(255,255,255,${k})`;
  ctx.beginPath();
  ctx.arc(x, y, 5 * k, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

/** A ground dust puff kicked up by a landing or a fall; `y` is the unit's
 *  position, the puff sits at its feet. `p` 0..1. */
function drawDust(ctx: Ctx, x: number, y: number, p: number): void {
  const k = 1 - p;
  const feet = y + SPRITE_FEET - 2;
  ctx.save();
  ctx.fillStyle = `rgba(185,170,145,${0.3 * k})`;
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    const side = i % 2 ? 1 : -1;
    const spread = 4 + i * 3 + p * 25;
    const px = x + side * spread;
    const py = feet - p * 4 - (i % 3);
    const r = 2 + p * 5;
    ctx.moveTo(px + r, py);
    ctx.arc(px, py, r, 0, Math.PI * 2);
  }
  ctx.fill();
  ctx.restore();
}

/** Draw a single unit portrait into a small canvas context (for card art).
 *  `silhouette` blacks the sprite out to the given fill — the Compendium's
 *  undiscovered/encountered reveal tiers. */
export function renderPortrait(
  ctx: Ctx,
  defId: string,
  size: number,
  opts?: {
    silhouette?: string;
    charge?: number;
    live?: boolean;
    transparent?: boolean;
    /** Vertical anchor below the canvas centre (in canvas px). Larger = the sprite
     *  sits lower in the frame. Defaults to 2 — roughly centred, since a sprite's
     *  origin sits near its body centre. Contexts override: the avatar raises it
     *  for a head-focused crop; the detail panel tunes it around its ground shadow. */
    anchorOffset?: number;
  }
): void {
  const def = getUnitDef(defId);
  const anchorY = size / 2 + (opts?.anchorOffset ?? 2);
  ctx.clearRect(0, 0, size, size);
  // `transparent` leaves the canvas cleared so the sprite renders PNG-style on
  // whatever sits behind it (the detail panel's torch-lit alcove) — no square.
  if (!opts?.transparent) {
    const grad = ctx.createLinearGradient(0, 0, 0, size);
    grad.addColorStop(0, "#2c2118");
    grad.addColorStop(1, "#1a140d");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, size, size);
  }
  // Fake a unit object just for the portrait pose.
  const fake = {
    defId,
    facing: 1,
    animState: "idle" as const,
    animTime: 0,
    attackSpeed: def.attackSpeed,
    state: "idle" as const,
    uid: 0,
    // Optional charge showcase: fake a banked shield so a unit whose signature
    // is a chargeable shield (Aegis Knight) can animate it in the detail panel.
    shieldHp: (opts?.charge ?? 0) * 120,
    shieldHpMax: opts?.charge != null ? 120 : 0,
  } as unknown as Unit;

  if (opts?.silhouette) {
    // Draw the sprite on an offscreen canvas, then flood its opaque pixels
    // with the silhouette color and blit the shadow over the background.
    const off = document.createElement("canvas");
    off.width = size;
    off.height = size;
    const octx = off.getContext("2d");
    if (!octx) return;
    drawUnitSprite(octx, fake, size / 2, anchorY, {
      scale: size / 70,
      staticPose: true,
    });
    octx.globalCompositeOperation = "source-in";
    octx.fillStyle = opts.silhouette;
    octx.fillRect(0, 0, size, size);
    ctx.drawImage(off, 0, 0);
    return;
  }

  drawUnitSprite(ctx, fake, size / 2, anchorY, {
    scale: size / 70,
    staticPose: !opts?.live,
  });
}
