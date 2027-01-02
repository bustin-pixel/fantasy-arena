// ============================================================================
// Renderer
// Pure presentation. It reads a BattleSnapshot and paints it. It contains NO
// game logic and never mutates simulation state — it only consumes it. This is
// the boundary the spec requires: "Canvas rendering should only display the
// current game state."
// ============================================================================

import type { BattleSnapshot, Unit, Vec2 } from "@/types";
import { FIELD_WIDTH, PLAYER_ZONE, SEC_PER_TICK, fieldTransform } from "@/utils/constants";
import { bigness, bodyOf } from "@/assets/bodies";
import { drawUnitSprite, footOf, uidPhase01 } from "@/assets/sprites";
import { afterBlow, attackOf, bigSpriteHeight, dir8Index, hasAura, moveHeight, roomOf, spriteHeight } from "@/assets/imageSprites";
import { tipOf } from "@/assets/shotTips";
import type { GateDir } from "@/assets/arenaArt";
import type { ArenaStage, Passing } from "@/engine/ArenaStage";
import type { EntranceFx } from "@/engine/EntranceFx";
import { armOver } from "@/engine/BanditFx";
import { drawClawMarks } from "@/engine/ClawMarks";
import { drawTapFeet, drawTaps } from "@/engine/TapFx";
import { crownOf, drawFires, drawShielding } from "@/engine/TwistFx";
import { bossPose, drawBossGround, drawBossOver, heldFacing, atItsFeet, holderOf, observeBossMoves, onItsWay } from "@/engine/BossFx";
import { outOfSight } from "@/engine/DireAlphaFx";
import { PIECE_DOWN } from "@/engine/kits/runeGolemBeats";
import { drawPiece, drawWard, PIECE_TOP } from "@/engine/RuneFx";
import { drawSinger, flightLooks, SINGER_TOP } from "@/engine/SeraphFx";
import { drawSoulJar, prayedFor, rareFaces, rareHides, rareMoveClip, rareStanding, rareTint } from "@/engine/RareFx";
import { slips } from "@/engine/rareFx/goblin";
import { JAR_DOWN, JAR_TOP } from "@/engine/rareFx/lich";
import { mixedTurn } from "@/engine/MixedSwings";
import { drawOath } from "@/engine/OathFx";
import { aimedAt, drawFalcons, drawFalconShadows, observeFalcons } from "@/engine/FalconFx";
import { cameLooking, climbsAt, drawClimb, drawGates, drawPact, gatesIn, observeGates } from "@/engine/GateFx";
import { axeFalls, chopOf, drawAxeGround, drawAxeOver, observeAxes } from "@/engine/AxeFx";
import { drawBroken, drawStones, drawSwing, leapLooks, leapOf, observeOgres } from "@/engine/OgreFx";
import { blowFalls, drawNineBody, drawNineGround, drawNineOver, inAshes, nineOf, observeNine, shadowTint } from "@/engine/NineFx";
import { drawPatchGround, drawPatchOver, observePatches } from "@/engine/PatchFx";
import { drawCries, drawHeat, drawRoar, observeCries, roarOf } from "@/engine/CryFx";
import { drawPull, drawWind, observeStorms, WHIRL, whirlOf } from "@/engine/StormFx";
import { STEADY_MOST } from "@/engine/kits/archer";
import { mysticTurn, observeMystic } from "@/engine/MysticShots";
import { drawGrowth, growthTop } from "@/engine/TreantFx";
import { drawPuff, isSheep, observeSheep, puffArea } from "@/engine/SheepFx";
import { gunClip, observeGuns } from "@/engine/Shouldered";
import { HOP_TICKS, observeSpree, spreeFaces, spreeLeft, spreeSmoke } from "@/engine/SpreeFx";
import { isPolymorphed, shownAs } from "@/engine/StatusEffectSystem";
import {
  fallPhase,
  motionParticles,
  observeMotion,
  shakeOffset,
  unitMotion,
} from "@/engine/MotionFx";
import { boltStart, shotsInAir, type Bodies } from "@/engine/ShotFx";
import { GIANT_SWING_SEC, SWING_SEC, swingAt } from "@/engine/Swing";
import { gaitOf, type Gait } from "@/engine/Gait";
import {
  castPhase,
  drawSpellGround,
  drawSpellOverlay,
  drawUnitBack,
  drawUnitFront,
  observeSpells,
  spellArea,
  unitSpell,
  wearsSpell,
} from "@/engine/SpellFx";
import {
  drawCrated,
  drawSummonBack,
  drawSummonGround,
  drawSummonOverlay,
  isArriving,
  observeSummons,
  summonArea,
  unitSummon,
  type SummonTint,
} from "@/engine/SummonFx";
import { drawHeatBar } from "@/engine/ForgeFx";
import { bodyLeft } from "@/engine/WardenFx";
import { clipToHole, kingClings, kingFalls, turnedTint } from "@/engine/DemonFx";
import { throne } from "@/engine/EntranceRift";
import { HAND_Y, KING_Y } from "@/engine/Arrivals";
import { strangerWaits } from "@/engine/EntranceHand";
import { clock } from "@/engine/Clock";
import { isGiant } from "@/engine/Rift";
import { blowClip, depthOf, fingersOver, numberAt } from "@/engine/GiantFx";
import { fireBefore, giantEnds, overEdgeNow, skullRolls, throneGoes } from "@/engine/RiftFx";
import { drawSealGround, drawSealLight, observeSeal, type SealShow } from "@/engine/SealFx";
import { drawDark, drawSceneGround, sceneStanding, type SceneShow } from "@/engine/SceneFx";
import { around, inSpritePixels, PixelLayer, pixelPass, spritePixel, type Area } from "@/engine/PixelPass";
import {
  type Ail,
  pixelAils,
  pixelBar,
  pixelFlame,
  pixelLogs,
  pixelNumber,
  pixelPin,
  pixelTrap,
  pixelVent,
} from "@/engine/PixelMarks";
import { CHEST_CELL, CHEST_FOOT, CHEST_X, chestPicture } from "@/assets/chestPixels";
import { getUnitDef } from "@/data/units";
import type { ChestTier } from "@/meta/economy";
import { getSettings } from "@/state/settings";

type Ctx = CanvasRenderingContext2D;

// Sprite geometry in normalized sprite space (see assets/sprites.ts): a body
// spans roughly head y≈-27 to feet y≈+26 around the draw origin. Bosses are
// drawn enlarged and anchored at their feet, so the extra height rises upward;
// the HP bar / status icons follow the top of the enlarged sprite.
const SPRITE_HEAD = 27;
const SPRITE_FEET = 26;

/** Screen pixels to one sprite pixel. Set once a frame. */
let inPixels = 1;
/** Sprite pixels to one unit of the field. */
let pixelRatio = 1;
/** The top of the screen, in field units. */
let screenTop = 0;
/** How far the clock is into the next tick, 0..1. */
let tickFrac = 0;
/** Rows a big sprite rises at the height of a step. */
const WALK_BOB = 4;
/** Draws one small soft piece in the units' own pixels. */
const piece = (ctx: Ctx, area: Area, draw: (c: Ctx) => void): void => pixelPass(ctx, inPixels, area, draw);

/** A unit's battlefield sprite enlargement (bosses and rares). 1 for normal units. */
const bossScaleOf = bigness;
/** Whose pixel art a unit is drawn from: a polymorphed one is a sheep. */
function artOf(u: Unit): string {
  return isSheep(u.uid) ? "sheep" : bodyOf(u);
}
/** Screen-y of the top of a unit's drawn sprite. For an enlarged boss the sprite
 *  grows up from its feet, so the head sits higher than the collision radius. */
function spriteTopY(u: Unit): number {
  const bs = bossScaleOf(u);
  const crown = u.crowned && crownOf.get(u.uid);
  if (crown) return Math.max(u.pos.y + SPRITE_FEET + (crown.y - 16) / pixelRatio, screenTop + 14);
  const top = u.pos.y - SPRITE_FEET * (bs - 1) - SPRITE_HEAD * bs;
  // A boss painted at its own size is a whole number of screen pixels to each
  // of its own, so how tall it stands on the field depends on the screen.
  let tall = bigSpriteHeight(artOf(u), looking.get(u.uid));
  if (!tall) return top;
  // (The Chained Giant is no enlarged boss: close over his horns.)
  if (isGiant(u)) return Math.max(screenTop + 14, u.pos.y + SPRITE_FEET - tall / pixelRatio);
  // A rare that rears up in one of its moves takes the bar up with it.
  const clip = u.state === "dead" ? null : rareMoveClip(u);
  if (clip) tall += Math.max(0, moveHeight(artOf(u), looking.get(u.uid) ?? 0, clip) - tall) * Math.min(1, u.bossMove!.t / 4);
  const head = u.pos.y + SPRITE_FEET - (tall + WALK_BOB) / pixelRatio;
  // Close under the top of the screen the bar stays on it.
  return Math.min(top, Math.max(head, screenTop + 14));
}

/** Does its bar have to go by the picture rather than by its radius? */
function standsTall(u: Unit): boolean {
  return bossScaleOf(u) > 1 || bigSpriteHeight(artOf(u)) > 0;
}

/** The floor is left as it was drawn: only the ground a unit may be placed on is
 *  marked, and only while there is one to place. */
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
  // Bosses get a wider bar sitting above their enlarged sprite.
  const w = bs > 1 ? 34 * bs : 34;
  pixelBar(ctx, inPixels, pixelRatio, u, u.pos.x, barTop(u), w);
  const mv = u.bossMove;
  if (mv?.heat === undefined) return;
  inSpritePixels(ctx, inPixels, u.pos.x, barTop(u) - HEAT_ROW / pixelRatio, (g) => drawHeatBar(g, mv, u.effects.some((e) => e.cold), Math.round(w * pixelRatio)));
}
/** The Forge Golem's heat goes over his bar, and what ails him over that. */
const HEAT_ROW = 12;
/** How high up the bar is over something that is no unit's own picture, in sprite pixels. */
const thingTop = (u: Unit): number | null => {
  // A piece of the Abomination lies on the floor.
  if (u.limb) return u.limb === "arm" ? 54 : 40;
  if (!u.growth) return null;
  return u.growth.kind === "plate" ? PIECE_TOP : u.growth.kind === "singer" ? SINGER_TOP : u.growth.kind === "jar" ? JAR_TOP : growthTop(u.growth);
};
const barTop = (u: Unit): number => {
  const top = thingTop(u);
  if (top !== null) return u.pos.y + SPRITE_FEET - top / pixelRatio;
  return standsTall(u) ? spriteTopY(u) - 10 : u.pos.y - u.radius - 14;
};

/** As tall as people are, in sprite pixels. */
const MAN = 49;
/** Where shots leave a unit and where they hit it, as it is drawn this moment. */
const bodiesAt = (now: number): Bodies => ({
  tip(u, spell) {
    const body = bodyOf(u);
    const which = spell ? 0 : (mysticTurn(u) ?? mixedTurn(u))?.landed ?? attackOf(body, u.attackCount);
    const at = tipOf(body, looking.get(u.uid) ?? DIR_S, which, isDisplacing(u));
    const { pos } = onItsWay(u, tickFrac);
    return at && { x: pos.x + at[0] / pixelRatio, y: pos.y + footOf(u.defId) + at[1] / pixelRatio - unitSpell(u, now).lift };
  },
  heart(u) {
    const tall = thingTop(u) ?? (spriteHeight(artOf(u), looking.get(u.uid) ?? DIR_S) || MAN);
    const { pos } = onItsWay(u, tickFrac);
    return { x: pos.x, y: pos.y + footOf(u.defId) - (0.55 * tall) / pixelRatio };
  },
});

/** How far from him the head of the Ogre's club goes round, in sprite pixels: he is bigger at every step. */
const swingWide = (u: Unit): number => (artOf(u) === "ogre_legendary" ? 79 : 70);

/** Whom an Archer keeps shooting at, and how sharp his next arrow is (Steady Aim). */
let aimed: ReadonlyMap<string, number> = new Map();

/** It is decided, and nothing ticks any more: what held somebody lets go (see drawTaps). */
let decided = false;
const holds = (e: Unit["effects"][number]): boolean => e.type === "stun" || e.type === "snare";

/** What ails a unit, in a row over its bar. */
function drawStatusIcons(ctx: Ctx, u: Unit): void {
  const sharp = aimed.get(u.uid);
  const skin = u.state === "dead" ? 0 : u.raised?.skin ?? 0;
  if (u.effects.length === 0 && !sharp && !skin) return;
  const marks: Ail[] = u.effects.filter((e) => !decided || !holds(e)).map((e) => (e.pin && !e.cold ? "pin" : shownAs(e)));
  if (skin) marks.push(`skin${skin}` as Ail);
  if (sharp) marks.push(sharp >= 1 ? "aim3" : sharp > 0.5 ? "aim2" : "aim1");
  pixelAils(ctx, inPixels, marks, u.pos.x, barTop(u) - (3 + (u.bossMove?.heat === undefined ? 0 : HEAT_ROW)) / pixelRatio);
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
export function facingOf(u: Unit, posByUid: Map<string, Vec2>): number {
  const kept = u.state === "dead" || isPolymorphed(u) || isSheep(u.uid) ? looking.get(u.uid) : undefined;
  if (kept !== undefined) return kept;
  // A boss looks where its big move goes, and whoever runs from one, where it runs.
  const mv = u.bossMove;
  const own = rareFaces(u) ?? spreeFaces(u);
  if (own !== null) return own;
  if (mv?.id === "last_flight") return dir8Index(flightLooks(mv).x, flightLooks(mv).y);
  if (mv) return mv.untouchable ? looking.get(u.uid) ?? DIR_S : dir8Index(mv.aim.x - mv.from.x, mv.aim.y - mv.from.y);
  // Blown away it still faces what hit it; of its own will it looks where it leaps.
  if (u.thrown) {
    const { from, to, leap } = u.thrown;
    return leap ? dir8Index(to.x - from.x, to.y - from.y) : dir8Index(from.x - to.x, from.y - to.y);
  }
  if (u.heldBy) return heldFacing(u);
  // (A Warlock's bat, on its way to him with what it drank.)
  const home = u.comesHome && u.defId === "pact_bat" ? posByUid.get(u.comesHome) : undefined;
  if (home) return dir8Index(home.x - u.pos.x, home.y - u.pos.y);
  if (u.limb && u.homeAnchor) return dir8Index(u.homeAnchor.x - u.pos.x, u.homeAnchor.y - u.pos.y);
  const goes = u.runTo ?? (u.runsBack ? u.post : undefined);
  if (goes && u.animState === "moving") return dir8Index(goes.x - u.pos.x, goes.y - u.pos.y);
  // In fear it turns its back on what scares it and gets away.
  const scare = u.animState === "moving" ? u.effects.find((e) => e.type === "fear") : undefined;
  const from = scare && posByUid.get(scare.source);
  if (from) return dir8Index(u.pos.x - from.x, u.pos.y - from.y);
  const leaps = leapLooks(u);
  if (leaps) return dir8Index(leaps.x, leaps.y);
  // (An Orc's axe of light need not be meant for the one it is fighting.)
  const falls = axeFalls(u) ?? blowFalls(u);
  if (falls) return falls.x === u.pos.x && falls.y === u.pos.y ? looking.get(u.uid) ?? DIR_S : dir8Index(falls.x - u.pos.x, falls.y - u.pos.y);
  // A charge need not go for whoever it was fighting (a boar rushes to its Hunter's side).
  const rush = u.chargeTicks > 0 && u.chargeTargetUid ? posByUid.get(u.chargeTargetUid) : undefined;
  const t = rush ?? (u.targetUid ? posByUid.get(u.targetUid) : undefined);
  // (What a Warlock called looks at its foe from the first moment, and does not turn round.)
  const up = cameLooking(u, t, looking.get(u.uid));
  if (up !== null) return up;
  if (!t) return u.team === "player" ? DIR_N : DIR_S;
  return dir8Index(t.x - u.pos.x, t.y - u.pos.y);
}

/** The way each unit on the field was last drawn (index into `DIRS`). */
const looking = new Map<string, number>();
/** Who runs and who walks (engine/Gait). */
const gaits = new Map<string, Gait>();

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
  for (const uid of gaits.keys()) {
    if (!live.has(uid)) gaits.delete(uid);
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
  const now = clock();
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

/** Struck on the run a moment ago: the blow is still to be seen (it lasted one tick
 *  before the unit was off after its target again). */
const BLOW_TICKS = 5;
const justStruck = (u: Unit): boolean =>
  (u.animState === "moving" || (!!u.post && u.animState === "idle")) && u.range <= 80 && !!u.swingEvery && u.attackCooldown > u.swingEvery - Math.min(BLOW_TICKS, u.swingEvery * 0.4);

/** On its feet with ground to cover while it fights: whoever shoots. (One who fights hand
 *  to hand is only pushed about in the crowd, and must not tread on the spot for it.) */
const shootsOnTheMove = (u: Unit): boolean => u.range > 80 && isDisplacing(u);

const strideSec = (u: Unit): number => WALK_STRIDE_SEC * (u.moveSpeed > 0 ? BASE_MOVE_SPEED / u.moveSpeed : 1);

/** Added to the phase of whoever stands between two blows (engine/Swing). One number, so
 *  that a pose held for a moment (MotionFx) keeps what it is a phase of. */
const REST = 2;

/** `left` of `every` ticks to go to its next blow. */
function blowPhase(u: Unit, left: number, every: number): number {
  const wait = every * SEC_PER_TICK;
  const walks = shootsOnTheMove(u);
  let lasts = bigness(u) > 1 ? GIANT_SWING_SEC : SWING_SEC;
  // No time for a step in between: a hurried one would look like a stumble.
  if (walks && wait - lasts < strideSec(u) * 0.6) lasts = wait;
  const { phase, rest } = swingAt(wait - left * SEC_PER_TICK, wait, lasts, afterBlow(artOf(u)));
  if (!rest) return phase;
  if (!walks) return REST + ((rest.since / IDLE_BREATH_SEC) % 1);
  // Whole steps, so that the feet are where the next blow finds them.
  return REST + (((rest.since / rest.of) * Math.max(1, Math.round(rest.of / strideSec(u)))) % 1);
}

/**
 * How far through its current pixel animation a unit is, 0..1 (REST more between two blows).
 *
 * Death runs on real time (MotionFx), so the blow that ends a fight is seen
 * through to the ground; the last frame IS the corpse pose. An attack runs off the
 * measured swing interval, so a hasted or Tempo-stacked unit's animation speeds
 * up exactly in step with how often it actually hits; a slow one takes no longer
 * over it than a blow should (engine/Swing).
 */
function animPhaseOf(u: Unit, now: number): number {
  if (u.state === "dead") return fallPhase(u, now) * (1 - (u.reforms ?? prayedFor(u, now)?.up ?? 0));
  if (u.spreeTicks > 0) return blowPhase(u, spreeLeft(u, tickFrac), HOP_TICKS);
  const cast = u.bossMove ? null : castPhase(u, now);
  if (u.animState === "attacking" || u.animState === "casting" || cast !== null) {
    const max = swingPeriodTicks(u);
    // Cooldown counts DOWN from max after each swing, so phase runs 0->1
    // across the interval with the blow at the start.
    const own = max <= 0 ? 0 : blowPhase(u, u.attackCooldown, max);
    // A blow in the same breath as the spell takes its own time over the rest.
    return cast === null || (cast < 0.5 && own < 0.2) ? own : cast;
  }
  if (justStruck(u)) return blowPhase(u, u.attackCooldown, u.swingEvery!);
  if (u.animState === "moving") {
    // A walk cycle is a LOOP with no natural end, so it runs on a fixed stride
    // period rather than an ability timer. Faster units cover ground quicker,
    // so scale the cadence with moveSpeed to stop the feet sliding.
    const stride = strideSec(u);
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
  const t = clock() + uidPhase01(u.uid) * 10;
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
 * Auras cannot be probed through `renderBattle`: the sprites animate off the
 * same wall clock, so "diff a band around the unit" measures the sprite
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

/** A spell is cast with the pictures of the first of its attacks. */
const SPELL = { landed: 0, next: 0 };
/** What goes over whoever a boss holds, till that one is drawn. */
const arms = new Map<string, () => void>();

/** Facing these ways (assets/imageSprites DIRS) an arrow in the leg stands out to the left. */
const PIN_LEFT: ReadonlySet<number> = new Set([4, 5, 6, 7]);
/** …and in which they point up: it came from ahead of him, and he is seen from behind. */
const PIN_HIGH: ReadonlySet<number> = new Set([3, 4, 5]);

/** `pass`: this one is inside a way of the arena (engine/ArenaStage) — how dark
 *  it is there, how faded; no health bar or status icons in there. */
function drawUnit(ctx: Ctx, u: Unit, dir8: number, now: number, pass?: Passing | null): void {
  if (u.eaten || inAshes(u)) return;
  const clings = kingClings(u, now);
  if (clings) return inSpritePixels(ctx, inPixels, u.pos.x, u.pos.y + SPRITE_FEET, clings);
  // Called every frame even mid-freeze: it keeps learning the swing period.
  const phase = animPhaseOf(u, now);
  if (u.climbs && u.state !== "dead" && drawClimb(ctx, inPixels, u, tickFrac, phase)) return;
  const mo = unitMotion(u, dir8, phase, now);
  // The floor gives way under the Fallen King: he does not fade.
  const falls = kingFalls(u, now);
  // A fallen body that has finished fading draws NOTHING.
  // The Chained Giant turns to ash, and that takes its time (engine/RiftFx).
  const ends = giantEnds(u, now);
  if (ends === "gone") return;
  if (isGiant(u)) mo.dx = mo.dy = mo.lift = 0;
  const called = prayedFor(u, now)?.see ?? 0;
  if (mo.hidden && !called && !falls && ends === null) return;
  // A summon's entrance (engine/SummonFx): its rift, crate or sprout stands in
  // the unit's depth slot behind the body, and the body may not be out yet.
  if (isArriving(u.uid) && !drawCrated(ctx, u, now, inPixels, pixelRatio, screenTop)) piece(ctx, around(null, u.pos.x, u.pos.y, 80, 100, 90), (c) => drawSummonBack(c, u, now));
  const sf = unitSummon(u, now);
  if (sf.hidden) return;
  ctx.save();
  const stealthed = u.effects.some((e) => e.type === "stealth");
  if (u.state === "dead") {
    ctx.globalAlpha = falls || ends !== null ? 1 : Math.max(mo.alpha * bodyLeft(u), called);
  } else if (stealthed) {
    // Ghostly while vanished — faintly visible to the player, untargetable to foes.
    ctx.globalAlpha = 0.3;
  }
  // In the Slime's belly, or caught in a stopped clock (engine/RareFx).
  const look2 = rareTint(u, holderOf(u), tickFrac) ?? turnedTint(u, now) ?? shadowTint(u);
  ctx.globalAlpha *= sf.alpha * (pass?.alpha ?? 1) * (look2?.alpha ?? 1);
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
  let sword: (() => void) | null = null;
  if (falls) {
    if (falls.gone) return ctx.restore();
    clipToHole(ctx, u.pos.x, feet, pixelRatio);
    // (He has his back to us, or his other side: it goes down beyond him.)
    if (mo.dir8 >= 3 && mo.dir8 <= 6) inSpritePixels(ctx, inPixels, u.pos.x, feet, (g) => falls.sword(g, mo.dir8));
    else sword = () => inSpritePixels(ctx, inPixels, u.pos.x, feet, (g) => falls.sword(g, mo.dir8));
    ctx.translate(0, falls.sink / pixelRatio);
  }
  // Spell effects on this body (engine/SpellFx): a caster floats while it
  // charges, a slam bounces its victim, heals and casts tint the sprite.
  const sp = unitSpell(u, now);
  const pose = bossPose(u, tickFrac, now);
  const leaps = leapOf(u, artOf(u), mo.dir8, tickFrac);
  const lift = mo.lift + sp.lift + sf.lift + (pose?.lift ?? 0) + (leaps?.lift ?? 0);

  const bs = bossScaleOf(u);
  ctx.save();
  ctx.translate(0, -lift);
  const worn = wearsSpell(u, now);
  const near = around(null, u.pos.x, u.pos.y, 40 * bs, 66 * bs, 38);
  // Wisps behind the body, then stun stars on the far side of the head.
  if (worn || AURA_BY_ID[u.defId]) {
    piece(ctx, near, (c) => {
      drawAura(c, u, false);
      drawUnitBack(c, u, now);
    });
  }
  ctx.restore();

  const whirl = whirlOf(u, mo.dir8, now);
  const chops = chopOf(u, artOf(u), mo.dir8);
  const roars = chops ? null : roarOf(u, artOf(u), mo.dir8);
  drawWind(ctx, inPixels, u, false);
  drawHeat(ctx, inPixels, u, false, now);
  drawSwing(ctx, inPixels, u, false, swingWide(u), now);
  const nine = nineOf(u, artOf(u), mo.dir8, now);
  drawNineBody(ctx, inPixels, u, false, MAN, now);

  const resting = mo.animPhase >= REST;
  const strikes = u.animState === "attacking" && !resting && !u.bossMove && ends === null ? blowClip(u, mo.animPhase) : null;
  const fires = u.animState === "attacking" || u.animState === "casting";
  const gun = gunClip(u, resting ? mo.animPhase - REST : mo.animPhase, u.animState === "attacking" && !resting, resting ? shootsOnTheMove(u) : u.animState === "moving" || (fires && isDisplacing(u)));
  // (The pictures go with its spell just now, and not with a blow: see animPhaseOf.)
  const conjures = !u.bossMove && u.state !== "dead" && castPhase(u, now) === phase;
  const opts = {
    dir8: whirl ?? mo.dir8,
    turn: conjures ? SPELL : mysticTurn(u, fires && !resting && mo.animPhase >= afterBlow(artOf(u))) ?? mixedTurn(u),
    animPhase: resting ? mo.animPhase - REST : mo.animPhase,
    resting,
    displacing: resting ? shootsOnTheMove(u) : isDisplacing(u),
    running: gaits.get(u.uid)?.running,
    struck: justStruck(u) || (castPhase(u, now) !== null && !u.bossMove),
    sheep: isSheep(u.uid),
    lift,
    move: u.posed ?? (pose?.clip ? { clip: pose.clip, frame: pose.frame } : whirl !== null ? { clip: "attack", frame: WHIRL } : leaps ? leaps : chops ? chops : roars ? roars : nine ? nine : falls ? { clip: "fall", frame: falls.frame } : ends !== null ? { clip: "death", frame: ends } : strikes ? { clip: strikes[0], frame: strikes[1] } : gun),
    turned: pose?.turned,
    // (Two of a kind do not crackle as one.)
    clock: (now + uidPhase01(u.uid)) * 1000,
  };
  // Its own moves take more room than it does standing.
  const wide = pose || bs > 1 ? bs * 1.35 : bs;
  ctx.save();
  if (pose?.half) {
    const { side, past } = pose.half;
    ctx.beginPath();
    ctx.rect(side < 0 ? u.pos.x - 300 : u.pos.x - past, feet - 400, 300 + past, 500);
    ctx.clip();
  }
  // Head first in the mimic's mouth.
  if (pose?.under !== undefined) {
    ctx.beginPath();
    ctx.rect(u.pos.x - 120, pose.under, 240, 400);
    ctx.clip();
  }
  // Down in the gold of the chest it is climbing out of.
  if (pose?.rim) {
    const { rim } = pose;
    const x = (i: number) => u.pos.x + (i - rim.length / 2) / pixelRatio;
    ctx.beginPath();
    ctx.moveTo(x(0), feet - 400);
    rim.forEach((high, i) => {
      ctx.lineTo(x(i), feet - high / pixelRatio);
      ctx.lineTo(x(i + 1), feet - high / pixelRatio);
    });
    ctx.lineTo(x(rim.length), feet - 400);
    ctx.clip();
  }
  // Entrance and spell tints first, the white hit flash on top (it must
  // always read).
  const tints: SummonTint[] = [...sf.tints, ...sp.tints];
  if (look2) tints.push(look2);
  const flash: SummonTint | null = mo.white > 0 ? { color: "#ffffff", a: mo.white } : null;
  if (flash) tints.push(flash);
  if (pass && pass.dark > 0) tints.push({ color: "#0b090d", a: pass.dark });
  // (See-through, it is laid on in one piece: what plays round it must not show through the body.)
  const whole = ctx.globalAlpha < 1 && hasAura(artOf(u));
  const body = (sprite: (c: Ctx) => void, washes = tints) => {
    if (stealthed) washes = [];
    if (washes.length === 0 && !whole) return sprite(ctx);
    // All of the picture has to fit, or the top of it is missing for as long as it is washed.
    const own = roomOf(artOf(u));
    const side = Math.max(52 * wide, own ? own.side / pixelRatio : 0);
    const up = Math.max(72 * wide, own ? own.up / pixelRatio - SPRITE_FEET : 0);
    const down = Math.max(38 * wide, own ? own.down / pixelRatio + SPRITE_FEET : 0);
    drawTinted(ctx, u.pos.x, u.pos.y, side, up + lift, down, washes, sprite);
  };
  const drawn = (part?: "under" | "body" | "over") => (c: Ctx) => drawUnitSprite(c, u, u.pos.x, u.pos.y, part ? { ...opts, part } : opts);
  // The flames of his pit stand before the Chained Giant, but not before an arm that hangs over its edge.
  const flames = isGiant(u) && !pass;
  const hangs = !!opts.move && overEdgeNow(opts.move.clip, opts.move.frame);
  if (flames && hangs) fireBefore(ctx, inPixels);
  // A blow makes the body flash, not all the light or the shadows that play round it.
  if (flash && !stealthed && hasAura(artOf(u))) {
    const calm = tints.filter((t) => t !== flash);
    body(drawn("under"), calm);
    body(drawn("body"));
    body(drawn("over"), calm);
  } else body(drawn());
  if (flames && !hangs) fireBefore(ctx, inPixels);
  // With somebody in his arm: the arm and the blade once more, over them.
  const fingers = fingersOver(u, now);
  if (fingers || armOver(u)) {
    const [there, alpha] = [ctx.getTransform(), ctx.globalAlpha];
    arms.set(u.uid, () => {
      ctx.save();
      ctx.setTransform(there);
      ctx.globalAlpha = alpha;
      body((c) => drawUnitSprite(c, u, u.pos.x, u.pos.y, { ...opts, bare: true, move: { clip: fingers ?? "hold_over", frame: opts.move!.frame } }));
      ctx.restore();
    });
  }
  ctx.restore();

  ctx.save();
  ctx.translate(0, -lift);
  // One faint wisp drifting in front, the shield bubble (it replaced the flat
  // ring) and the near stun stars.
  if (worn || AURA_BY_ID[u.defId]) {
    piece(ctx, near, (c) => {
      drawAura(c, u, true);
      drawUnitFront(c, u, now);
    });
  }
  ctx.restore();
  drawWind(ctx, inPixels, u, true);
  drawHeat(ctx, inPixels, u, true, now);
  drawSwing(ctx, inPixels, u, true, swingWide(u), now);
  drawNineBody(ctx, inPixels, u, true, spriteHeight(artOf(u), mo.dir8) || MAN, now);
  if (roars) drawRoar(ctx, inPixels, u, 34, now);
  // An arrow through the leg, till it can walk again.
  if (!opts.sheep && u.state !== "dead" && u.effects.some((e) => e.pin)) pixelPin(ctx, inPixels, u.pos.x + (PIN_LEFT.has(mo.dir8) ? -3 : 3), feet - lift - 11, PIN_LEFT.has(mo.dir8), !PIN_HIGH.has(mo.dir8));
  if (falls && sword) {
    ctx.translate(0, -falls.sink / pixelRatio);
    sword();
  }
  const smoke = puffArea(u);
  if (smoke) piece(ctx, smoke, (c) => drawPuff(c, u));

  ctx.restore();

  // Mid-entrance (still in the ground, still flying in) the bar waits.
  // So does one who has swallowed the blow that kills him: he has no life left to show.
  // (In a scene nothing hides a knife that only just misses, or a wrench at its work.)
  if (u.state !== "dead" && sf.bars && !pass && !u.posed && !u.bossMove?.untouchable) {
    // Whoever hangs in the Bandit King's arm has it under them: over them is his face.
    const under = holderOf(u)?.bossMove?.id === "hostage" ? 66 : 0;
    const high = (pose?.lift ?? 0) + (leaps?.lift ?? 0);
    const up = high ? { ...u, pos: { x: u.pos.x, y: u.pos.y - high + under } } : u;
    drawHealthBar(ctx, up);
    drawStatusIcons(ctx, up);
  }
}

// The post-victory campfire is drawn in TWO passes so it composites correctly
// with the walking warband:
//   • pixelLogs — the ground glow + logs + embers. These lie flat on
//     the floor, so they draw with the ground decals (traps), UNDER every unit
//     — a hero walking across the fire steps over the logs, never behind them.
//   • pixelFlame — the flame (lit) or the rising smoke (doused). These
//     stand up off the ground, so they slot into the unit y-sort: a hero in
//     front of the fire occludes it, one behind is occluded by it.
// Presentation-only — the outro passes the position; the sim knows nothing.

// A reward chest sitting ON the arena floor during the continue-deeper outro.
// It is drawn under every unit, exactly how the fire's logs work: a low prop the
// band gathers in front of and then files past on the way out. Y-sorting it meant
// the exit walk (up-field, across the chest's own y) put the chest ON TOP
// of the departing heroes. A hero steps over the chest, never behind it — the
// same trade the campfire logs already make. Its art is assets/chestPixels.
export interface FloorChest {
  x: number;
  y: number;
  tier: ChestTier;
  /** ms since the open tap (0 = closed idle). */
  t: number;
  opening: boolean;
  /** Free-running clock for idle aura motion — rises whether or not the chest
   *  has been tapped (see drawChest's `ambientMs`). Only the legendary tier
   *  reads it; the outro advances it every frame. */
  clock: number;
  /** Open, and there is nothing left in it. */
  empty?: boolean;
}

/** The chest, its foot on the world anchor (c.x, c.y). It carries its own light
 *  and shadow. */
function drawFloorChest(ctx: Ctx, c: FloorChest): void {
  const pic = chestPicture(`${c.x}:${c.y}`, c.tier, c.opening ? c.t : 0, c.clock, c.empty);
  // Null while its strip is still on its way.
  if (pic) inSpritePixels(ctx, inPixels, c.x, c.y, (g) => g.drawImage(pic, -CHEST_X, -CHEST_FOOT, CHEST_CELL, CHEST_CELL));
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
    // A chain of violet lights from the Warlock to his imp: that one takes it.
    case "link": {
      if (!v.to) break;
      const far = Math.hypot(v.to.x - v.pos.x, v.to.y - v.pos.y);
      // A chain hanging from one to the other: the blow runs down it, and it is gone.
      const n = Math.max(4, Math.round(far / 6));
      ctx.globalAlpha = Math.min(1, (1 - t) * 2.5);
      for (const [grow, ink] of [[1, "#140a28"], [0, v.color]] as const) {
        for (let i = 1; i < n; i++) {
          const q = i / n;
          const lit = Math.abs(q - t * 1.6) < 0.14;
          const [w, h] = lit ? [6, 5] : i % 2 ? [5, 3] : [3, 3];
          ctx.fillStyle = lit && !grow ? "#f3eaff" : ink;
          ctx.fillRect(v.pos.x + (v.to.x - v.pos.x) * q - w / 2 - grow, v.pos.y + (v.to.y - v.pos.y) * q + Math.sin(Math.PI * q) * 9 - h / 2 - grow, w + 2 * grow, h + 2 * grow);
        }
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

/** `under`: how many came of the same moment before it, on the same unit. They stand in a pile. */
function drawFloatingText(ctx: Ctx, ft: BattleSnapshot["floatingTexts"][number], on: Unit | undefined, under: number): void {
  const up = numberAt(ft.id, on, on && holderOf(on), pixelRatio);
  pixelNumber(ctx, inPixels, ft.value, ft.kind, ft.pos.x + (up?.x ?? 0), ft.pos.y + (up?.y ?? 0) - Math.min(under, 3) * NUMBER_ROW, 1 - ft.life / ft.maxLife);
}
const NUMBER_ROW = 9;

function drawTrap(ctx: Ctx, t: BattleSnapshot["traps"][number]): void {
  if (t.rider?.effectType === "burn") pixelVent(ctx, inPixels, t.x, t.y, clock());
  else pixelTrap(ctx, inPixels, t.x, t.y);
}

/** Presentation-only overlays the outro layers onto the resolved match. */
export interface RenderExtras {
  /** What lies under this room's boss, and who carries the lamp (engine/SealFx). */
  seal?: SealShow | null;
  /** World-space campfire, drawn y-sorted with the units. `doused` swaps the
   *  flame for charred logs + a rising smoke wisp. */
  campfire?: { x: number; y: number; doused?: boolean } | null;
  /** A scripted scene's dark, round its last light (engine/SceneFx). */
  dark?: SceneShow["dark"];
  /** …and what holds somebody in it. */
  props?: SceneShow["props"];
  /** World-space reward chest(s) on the arena floor, y-sorted with the units.
   *  One during the continue-deeper reward beat; three in a treasure room. */
  chests?: FloorChest[] | null;
  /** Pixel-sprite facings (index into `DIRS`) by uid, for units a walk
   *  cinematic is directing. They win over `facingOf`, which looks at the
   *  unit's battle target — a corpse, or nothing, once the fight is over. */
  facings?: ReadonlyMap<string, number> | null;
  /** The arena this battle is fought in. Until its picture is in, the field
   *  stays dark; if it will not load, the fight goes on over a plain floor. */
  stage?: ArenaStage | null;
  /** Draws the monsters still on their way in. Needs `stage`. */
  entrances?: EntranceFx | null;
  /** How far the clock is into the next tick, 0..1 (0 while it is held). */
  tickFrac?: number;
  /** The way the band is leaving by. */
  leaving?: GateDir | null;
  /** Who is fading away, and how much of them still shows (0..1), by uid. */
  fading?: ReadonlyMap<string, number> | null;
  /** Numbers that were in the air when the fight was held up: they are not left hanging there. */
  hushed?: ReadonlySet<string> | null;
  /** The player has a unit to place: show where it can go. */
  placing?: boolean;
  /** The first of the player's warband, by defId. */
  hero?: string;
}

/** The floor of an arena whose picture will not load: the units must show on it. */
const PLAIN_FLOOR = "#2a2630";

/** What lies on the ground, and what flies over everyone. */
const groundLayer = new PixelLayer();
const overLayer = new PixelLayer();

/** The Fallen King's throne: he sits on it until he gets up (engine/EntranceRift draws that), and it stays. */
function throneIn(ctx: Ctx, snap: BattleSnapshot): { y: number; draw: () => void }[] {
  const his = (u: Unit) => u.defId === "demon_king";
  if (snap.arrivals?.some((a) => his(a.unit))) return [];
  const goes = throneGoes();
  if (goes === "gone") return [];
  if (goes) return [{ y: KING_Y - 8, draw: () => goes(ctx, inPixels) }];
  const who = snap.units.some(his) ? "empty" : "asleep";
  return [{ y: KING_Y - 8, draw: () => inSpritePixels(ctx, inPixels, FIELD_WIDTH / 2, KING_Y + SPRITE_FEET, (g) => throne(g, who)) }];
}

/** The stranger in front of the keep: there from the first moment, until he throws his cloak open
 *  (engine/EntranceHand). `came`: the fight in which he has. */
let came: { tick: number; yes: boolean } = { tick: 0, yes: false };
function strangerIn(ctx: Ctx, snap: BattleSnapshot): { y: number; draw: () => void }[] {
  const his = (u: Unit) => u.defId === "kings_hand";
  came = { tick: snap.tick, yes: (came.yes && snap.tick >= came.tick) || snap.units.some(his) || !!snap.arrivals?.some((a) => his(a.unit)) };
  return came.yes ? [] : [{ y: HAND_Y, draw: () => inSpritePixels(ctx, inPixels, FIELD_WIDTH / 2, HAND_Y + SPRITE_FEET, (g) => strangerWaits(g)) }];
}

/** Paint a full frame. */
export function renderBattle(ctx: Ctx, snap: BattleSnapshot, extras?: RenderExtras): void {
  const bufW = ctx.canvas.width;
  const bufH = ctx.canvas.height;
  const { scale, offsetX, offsetY } = fieldTransform(bufW, bufH);
  const now = clock();
  inPixels = spritePixel(scale);
  pixelRatio = scale / inPixels;
  screenTop = -offsetY / scale;
  tickFrac = extras?.tickFrac ?? 0;

  // Battle motion (engine/MotionFx): read this snapshot's hits, kills, turns
  // and arrivals before anything draws. Then the spell effects (engine/SpellFx):
  // heals landing, casts charging and going off, impacts, shields, stuns. Then
  // the summon entrances (engine/SummonFx): skeletons rising, imps through rifts.
  const stage = extras?.stage ?? null;
  const arena = stage && stage.prepare(bufW, bufH) ? stage : null;
  const waiting = !!stage && !arena && !stage.failed;
  observeMotion(snap, now, !!arena);
  observeSpells(snap, now);
  observeBossMoves(snap, now, pixelRatio, tickFrac);
  observeSeal(snap, extras?.seal, now, pixelRatio);
  observeSheep(snap, now);
  observeSpree(snap, now, tickFrac);
  observeGuns(snap, now);
  observeMystic(snap);
  observeSummons(snap, now, !!arena);
  aimed = aimedAt(snap.units, STEADY_MOST);
  decided = snap.phase !== "battle" && snap.phase !== "deployment";
  observeGates(snap, now);
  observeStorms(snap, tickFrac, now, (uid) => looking.get(uid) ?? DIR_S);
  observeCries(snap, now);
  observeAxes(snap, now);
  observeOgres(snap, now);
  observeNine(snap, now);
  observePatches(snap, now);
  observeFalcons(snap, tickFrac, now, (u) => (0.86 * (thingTop(u) ?? (spriteHeight(artOf(u), looking.get(u.uid) ?? DIR_S) || MAN))) / pixelRatio - footOf(u.defId));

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
  if (arena && coming && getSettings().screenShake) {
    shake.x += (coming.shake.x * arena.pixel) / scale;
    shake.y += (coming.shake.y * arena.pixel) / scale;
  }
  // A boss too tall for a short window: the view tilts up to him.
  const tilt = arena && coming ? coming.tilt : 0;
  shake.y += tilt / scale;
  const shaking = shake.x !== 0 || shake.y !== 0;
  const still = getSettings().graphics !== "high";
  const backdrop = () => {
    if (arena) arena.drawRoom(ctx, now, still);
    else {
      ctx.fillStyle = waiting ? "#0b090d" : PLAIN_FLOOR;
      ctx.fillRect(0, 0, bufW, bufH);
    }
  };
  if (shaking) backdrop();
  ctx.save();
  if (shaking) ctx.translate(shake.x * scale, shake.y * scale);

  // --- Fill layer: the room spans the WHOLE buffer, so the arena reaches the
  // screen edges with no black letterbox bars. ---
  backdrop();
  if (arena && tilt > 0) arena.drawLoft(ctx, tilt);
  if (!waiting && extras?.placing) drawPlacing(ctx, scale, offsetX, offsetY);

  // --- World layer: everything positional lives in the fixed 480×720 world
  // space, translated + uniformly scaled so the fight sits centered and
  // undistorted; the margin either side is filled by the layer above. ---
  ctx.save();
  ctx.translate(offsetX, offsetY);
  ctx.scale(scale, scale);

  // What the boss has done to it, on its way past.
  if (arena) drawClawMarks(ctx, inPixels, arena);

  // The holes, puddles and rubble the monsters' entrances leave on the floor.
  if (coming) for (const draw of coming.ground) draw(ctx);

  // Where a boss is about to strike, and what his last one left (engine/BossFx).
  drawBossGround(ctx, inPixels, snap, tickFrac, now, arena?.floor() ?? { x0: 0, y0: 90, x1: FIELD_WIDTH });

  drawSealGround(ctx, inPixels, extras?.seal, now);

  // What a key puts on it (engine/Twists).
  drawFires(ctx, inPixels, snap, tickFrac, now, pixelRatio);
  drawShielding(ctx, inPixels, snap.units, now);

  // (Whoever was held when the last of them fell stays held: nothing ticks any more. But there is nothing left to tap.)
  const toTap = snap.phase === "battle" ? snap.units : [];
  drawTapFeet(ctx, inPixels, toTap, tickFrac, now);

  // Ground-level markers under the units.
  for (const t of snap.traps) drawTrap(ctx, t);

  // The outro campfire's glow + logs are ground clutter — draw them with the
  // decals, UNDER every unit, so a hero walking across the fire steps over the
  // logs. Its flame/smoke (below) rise off the ground and instead join the
  // unit y-sort so front heroes occlude them.
  const camp = extras?.campfire;
  if (camp) pixelLogs(ctx, inPixels, camp.x, camp.y, now, camp.doused ?? false);

  // The reward chest is ground clutter too. The band gathers in FRONT of it
  // (nearer the camera) so it still reads as standing behind them, and when they
  // file out up-field they step over it instead of vanishing behind it. Still
  // y-sorted among THEMSELVES, so a treasure room's hoard keeps its depth if the
  // spread ever tightens enough for them to overlap.
  for (const c of [...(extras?.chests ?? [])].sort((a, b) => a.y - b.y)) drawFloorChest(ctx, c);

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
    // So do rune circles, scorch marks, frost and cracks.
    drawSpellGround(c, now);
    // And the summon entrances' marks: graves, rift glow, skids, puddles, petals.
    drawSummonGround(c, now);
  };
  const busy = joined(spellArea(), summonArea());
  let low = busy;
  for (const d of particles.dusts) low = around(low, d.x, d.y, 50, 10, 44);
  groundLayer.draw(ctx, inPixels, low, now, drawGround);
  drawGates(ctx, inPixels, now);
  drawPull(ctx, inPixels);
  drawCries(ctx, inPixels, now);
  drawAxeGround(ctx, inPixels, now);
  drawBroken(ctx, inPixels, now);
  drawPatchGround(ctx, inPixels, now);
  drawNineGround(ctx, inPixels, snap, now);
  drawSceneGround(ctx, inPixels, extras?.props, now, pixelRatio);
  drawFalconShadows(ctx, inPixels);

  const drawList: { y: number; draw: () => void }[] = [];
  // Whoever is inside the far way, or among trees — coming in, or the band on its
  // way out — is drawn before what stands in front of that way. The doors at the
  // sides stand in the room, so they are sorted in like anybody else.
  const inWay: { y: number; way: GateDir; draw: () => void }[] = [];
  const apart = (way: GateDir) => way === "n" || !!arena?.grown(way);
  const leaving = extras?.leaving ?? null;
  for (const it of snap.units) {
    // The treasure goblin gets away through a side way, too.
    const out = arena ? slips(it, arena, tickFrac) : null;
    const u = out ? { ...it, pos: out.pos } : onItsWay(it, tickFrac);
    const going = arena && leaving && u.team === "player" && u.state !== "dead";
    const pass = going ? arena.passing(leaving, u.pos) : out ? arena!.passing(out.dir, u.pos) : null;
    // No health bars from the moment they set off, nor on whoever fades away.
    const fade = extras?.fading?.get(u.uid);
    const how = pass ?? (going || fade !== undefined ? { dir: leaving ?? "n", dark: 0, alpha: fade ?? 1 } : null);
    const look = extras?.facings?.get(u.uid) ?? facingOf(u, posByUid);
    looking.set(u.uid, look);
    gaits.set(u.uid, gaitOf(u, u.targetUid ? posByUid.get(u.targetUid) : undefined, snap.tick, gaits.get(u.uid)));
    if (outOfSight(it) || rareHides(it)) continue;
    if (u.growth) {
      // A cage stands round whoever is in it: half of it behind, half in front.
      if (u.growth.kind === "cage") drawList.push({ y: u.pos.y - 0.01, draw: () => void drawGrowth(ctx, inPixels, u, false, tickFrac, now) });
      drawList.push({
        y: u.pos.y + 0.01,
        draw: () => {
          if (u.growth!.kind === "plate") drawPiece(ctx, inPixels, u, snap.units.find((o) => o.uid === u.growth!.by), tickFrac, now, pixelRatio);
          else if (u.growth!.kind === "singer") drawSinger(ctx, inPixels, u, tickFrac, now);
          else if (u.growth!.kind === "jar") drawSoulJar(ctx, inPixels, u, tickFrac, now);
          else drawGrowth(ctx, inPixels, u, true, tickFrac, now);
          if (u.state === "dead" || (u.growth!.kind === "plate" && u.growth!.t < PIECE_DOWN) || (u.growth!.kind === "jar" && u.growth!.t < JAR_DOWN)) return;
          drawHealthBar(ctx, u);
          drawStatusIcons(ctx, u);
        },
      });
      continue;
    }
    const by = holderOf(u)?.uid;
    const under = atItsFeet(u);
    const draw = () => {
      drawUnit(ctx, u, look, now, how);
      if (by) arms.get(by)?.();
      for (const c of under) arms.get(c.uid)?.();
    };
    if (pass) arena!.brush({ x: u.pos.x, y: u.pos.y + 26 }, now, 1);
    if (pass && apart(pass.dir)) inWay.push({ y: u.pos.y, way: pass.dir, draw });
    else drawList.push({ y: climbsAt(u, tickFrac) ?? depthOf(u, posByUid.get(u.bossMove?.wants ?? "")), draw });
    if (u.ward) for (const near of [false, true]) drawList.push({ y: u.pos.y + (near ? 0.01 : -0.01), draw: () => drawWard(ctx, inPixels, u, near, tickFrac, now) });
  }
  const skull = skullRolls(snap.units, extras?.hero, now, pixelRatio);
  if (skull) drawList.push({ y: skull.y, draw: () => skull.draw(ctx, inPixels) });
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
      draw: () => pixelFlame(ctx, inPixels, camp.x, camp.y, now, camp.doused ?? false),
    });
  }
  // Arrows and fireballs, from the tips of bows and staffs (engine/ShotFx).
  const bodies = bodiesAt(now);
  drawList.push(...shotsInAir(ctx, inPixels, pixelRatio, snap, bodies, tickFrac, now));
  // Chains, thorns, smoke: what a rare's move puts between them (engine/RareFx).
  drawList.push(...rareStanding(ctx, inPixels, snap.units.map((u) => onItsWay(u, tickFrac)), tickFrac, now, arena?.floor() ?? { x0: 0, y0: 90, x1: FIELD_WIDTH }));
  drawList.push(...gatesIn(ctx, inPixels, now));
  drawList.push(...spreeSmoke(ctx, inPixels, now));
  drawList.push(...sceneStanding(ctx, inPixels, extras?.props, now, pixelRatio));
  if (arena?.room === "rift4") drawList.push(...throneIn(ctx, snap));
  if (arena?.room === "yard") drawList.push(...strangerIn(ctx, snap));
  drawList.sort((a, b) => a.y - b.y);
  for (const item of drawList) item.draw();
  arms.clear();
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
    drawSpellOverlay(c, now, (u) => bodies.tip(u, true));
    // Summon entrances: flying dirt, embers, leaves, sparks, goo, sparkles.
    drawSummonOverlay(c, now);

    // A vfx with a `look` is drawn by SpellFx instead (it keeps its kind only
    // for its sound).
    for (const v of snap.vfx) if (!v.look && v.kind !== "oath" && v.kind !== "pact") drawVfx(c, startOf(v));
  };
  // Lightning comes out of the staff that called it.
  const startOf = (v: BattleSnapshot["vfx"][number]) => (v.kind === "lightning" && v.fromUid ? { ...v, pos: boltStart(v, snap.units.find((u) => u.uid === v.fromUid), bodies) } : v);
  let high = busy;
  for (const s of particles.sparks) high = around(high, s.x, s.y, 22, 22, 22);
  for (const v of snap.vfx) {
    if (v.look || v.kind === "oath" || v.kind === "pact") continue;
    high = around(high, v.pos.x, v.pos.y, 40, v.fromUid ? 90 : 40, 40);
    if (v.to) high = around(high, v.to.x, v.to.y, 20, 20, 20);
  }
  drawAxeOver(ctx, inPixels, now);
  drawStones(ctx, inPixels, now);
  drawNineOver(ctx, inPixels, now);
  drawPatchOver(ctx, inPixels, snap, tickFrac, now);
  drawBossOver(ctx, inPixels, snap, tickFrac, now, (side, y) => arena?.edge(side, y) ?? { x: side < 0 ? 0 : FIELD_WIDTH, y }, arena?.floor() ?? { x0: 0, y0: 90, x1: FIELD_WIDTH }, barTop);
  drawFalcons(ctx, inPixels, snap.tick, tickFrac);
  overLayer.draw(ctx, inPixels, high, now, drawOver);
  drawSealLight(ctx, inPixels, extras?.seal, now, pixelRatio);
  for (const v of snap.vfx) {
    if (v.kind !== "oath" && v.kind !== "pact") continue;
    const behind = snap.units.find((u) => u.uid === v.uid);
    if (v.kind === "pact") {
      drawPact(ctx, inPixels, v.pos, behind?.pos ?? v.to!, (v.maxLife - v.life + tickFrac) * SEC_PER_TICK, now);
      continue;
    }
    const { x, y } = behind ? onItsWay(behind, tickFrac).pos : v.pos;
    drawOath(ctx, inPixels, x, y, (v.maxLife - v.life + tickFrac) * SEC_PER_TICK, v.maxLife * SEC_PER_TICK);
  }
  drawTaps(ctx, inPixels, toTap, tickFrac, now, pixelRatio, (u) => barTop(onItsWay(u, tickFrac)));
  if (getSettings().damageNumbers) {
    const piles = new Map<string, number>();
    for (const ft of snap.floatingTexts) {
      if (extras?.hushed?.has(ft.id)) continue;
      const pile = `${ft.uid} ${ft.life}`;
      const under = piles.get(pile) ?? 0;
      piles.set(pile, under + 1);
      drawFloatingText(ctx, ft, snap.units.find((u) => u.uid === ft.uid), under);
    }
  }

  ctx.restore(); // world layer
  ctx.restore(); // screen shake
  if (extras?.dark) drawDark(ctx, inPixels, pixelRatio, extras.dark, { scale, offsetX, offsetY });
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
