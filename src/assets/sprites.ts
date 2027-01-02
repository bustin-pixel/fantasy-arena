// ============================================================================
// Unit sprites
// Draws one unit on the battle canvas: its shadow, and the right picture out of
// its strips (assets/imageSprites) for what it is doing and which way it looks.
// Everything here is presentation: nothing is read back by the simulation.
//
// (The hand-drawn units this file used to hold are in docs/_archive/old-look.)
// ============================================================================

import type { Unit } from "@/types";
import { demonOf, getUnitDef, VISAGE_IDS } from "@/data/units";
import { bigness, bodyOf } from "@/assets/bodies";
import { inRage } from "@/engine/rareFx/apex";
import { burnsOrange, inOrange, inViolet } from "@/engine/RuneFx";
import { twisted } from "@/engine/TwistFx";
import { heatIn, inHeat } from "@/engine/ForgeFx";
import { bodyLeft } from "@/engine/WardenFx";
import { allHere, auraOf, getMoveFrame, getPixelFrame, type PixelFrame } from "@/assets/imageSprites";
import { inLight } from "@/assets/glow";

type Ctx = CanvasRenderingContext2D;

/** A small stable 0..1 from a unit's uid, so identical units don't breathe in
 *  lockstep. */
export function uidPhase01(uid: string | undefined): number {
  if (!uid) return 0;
  let h = 0;
  for (let i = 0; i < uid.length; i++) h = (h * 31 + uid.charCodeAt(i)) % 1009;
  return h / 1009;
}

interface DrawOpts {
  /** Which of the 8 facings to draw (index into `DIRS`). Derived in the Renderer
   *  from the unit's position and its target's — deliberately NOT read off
   *  `Unit.facing`, which is 1-bit sim state covered by the determinism digest
   *  and must not be widened. */
  dir8: number;
  /** 0..1 through the current animation. The Renderer owns the timing so the
   *  registry stays a pure lookup. */
  animPhase: number;
  /** True when the unit is physically sliding this frame (Renderer-derived
   *  from snapshot positions — the sim's single-state machine can't express
   *  "attacking AND moving", but ranged kiting/advancing does exactly that).
   *  Selects the walk_attack strip during an attack; units without that art
   *  fall back to the plain attack strip inside getPixelFrame. */
  displacing: boolean;
  /** On its way at a run and not at a walk (engine/Gait). */
  running?: boolean;
  /** Walking again, but the blow it has just struck is still to be seen. */
  struck?: boolean;
  /** Between two blows, with time to spare: it stands, or walks if it is on the move. */
  resting?: boolean;
  /** Which of its attacks the last blow was and the next will be, if it does not take them
   *  in turn (engine/MysticShots). */
  turn?: { landed: number; next: number } | null;
  /** Drawn as a sheep? The battle says so itself: the body changes inside the
   *  smoke, a moment after the spell (engine/SheepFx). */
  sheep: boolean;
  /** Body raised off the ground, world px (engine/MotionFx, SpellFx, SummonFx).
   *  The SHADOW stays down and shrinks, which is what sells the height. */
  lift: number;
  /** A boss in the middle of a big move: the clip and frame of it (engine/BossFx). */
  move?: { clip: string; frame: number } | null;
  /** Lying across somebody's jaws: a quarter turn about its middle. */
  turned?: boolean;
  /** No shadow: a piece of a body that is drawn already. */
  bare?: boolean;
  /** Only what plays round it behind it (its shadow too), only itself, or only what plays before it. */
  part?: "under" | "body" | "over";
  /** Milliseconds, for what plays round it on a clock of its own (assets/imageSprites auraOf). */
  clock: number;
}

/** Ground-shadow ellipse at the humanoid foot line — the default for most units. */
const DEFAULT_SHADOW = { y: 26, rx: 18, ry: 6 };
/** Per-unit shadow tuning (keyed by `def.id`). Low or small creatures whose feet
 *  sit higher than the humanoid default need it raised and tightened so it hugs
 *  their feet instead of floating below as a detached puddle. */
const SHADOW_BY_ID: Record<string, typeof DEFAULT_SHADOW> = {
  // Rat feet bottom out at ~y18.5; the default y26 puddle reads as detached.
  giant_rat: { y: 19.5, rx: 12, ry: 4 },
  // Abomination is drawn 1.25× at the call site; drop + widen the shadow so it
  // sits under the scaled-up feet instead of cutting through its shins.
  abomination: { y: 28, rx: 22, ry: 6.5 },
  // Same 1.25× call-site scaling as the Abomination.
  fallen_seraph: { y: 28, rx: 22, ry: 6.5 },
  bandit_king: { y: 28, rx: 22, ry: 6.5 },
  demon_king: { y: 27, rx: 36, ry: 9 },
  // He stands in the rift: there is no floor for a shadow of his.
  demon_giant: { y: 26, rx: 0, ry: 0 },
  // On the wing, broad.
  winged_fiend: { y: 26, rx: 21, ry: 5 },
  blood_bat: { y: 26, rx: 10, ry: 3 },
  shield_bearer: { y: 26, rx: 20, ry: 6 },
  // Airborne — it hovers, so the shadow sits on the ground below the talons.
  gargoyle: { y: 24, rx: 12, ry: 4 },
  // Hunched grappler; feet bottom out around y23.5.
  den_bruiser: { y: 24, rx: 15, ry: 5 },
  // Lunging thrower; feet bottom out around y21.
  knife_thrower: { y: 24, rx: 13, ry: 4.5 },
  // Drawn 0.9× at the call site; tighten so it hugs the smaller body.
  cutpurse: { y: 21.5, rx: 11, ry: 4 },
};

/** How far under a unit's own spot its feet stand on the field. */
export const footOf = (defId: string): number => (SHADOW_BY_ID[demonOf(defId)] ?? DEFAULT_SHADOW).y;

/** The body it is on; till all of that is here, the one it came with. */
function bodyHere(unit: Unit): string {
  const body = bodyOf(unit);
  return body === unit.defId || allHere(body) || !allHere(unit.defId) ? body : unit.defId;
}

/**
 * Blit one pixel-sprite cell so it lands on whole device pixels at a whole
 * multiple of its authored size.
 *
 * Pixel art survives integer upscaling and nothing else: a fractional scale
 * makes some source pixels two screen pixels wide and others three, which
 * shimmers as a unit walks, and smoothing turns the 1px outline into grey mush.
 * So this ignores the caller's transform for the DRAW and uses it only to
 * locate the target — it reads the composite matrix, projects the sprite's foot
 * anchor into device space, rounds, then blits axis-aligned under identity.
 *
 * Working off the composite matrix (rather than the caller's logical
 * coordinates) is what keeps the hop, the boss enlargement and the field
 * transform all applied — they are already baked into it.
 *
 * `footY` is the ground line in the caller's local space; the sprite's authored
 * anchor is pinned there, so a unit's feet land exactly where its
 * shadow ellipse was drawn.
 *
 * Scale is clamped at 1x: below that we would be downscaling, which
 * destroys it.
 *
 * Art painted at boss size (`frame.authoredScale` > 1) is the one exception to
 * "use the composite scale". The transform still carries the boss enlargement
 * (`bossScale`), and it is still what places the feet, but the pixels are
 * already that big: such a sprite draws at the same multiple as the ordinary
 * units beside it.
 */
function blitPixelFrame(ctx: Ctx, frame: PixelFrame, footY: number, bossScale: number, turned = false, shrinks = false): void {
  const m = ctx.getTransform();
  // Local (0, footY) through [a c e; b d f].
  const anchorDX = m.c * footY + m.e;
  const anchorDY = m.d * footY + m.f;
  // Vertical axis magnitude: the horizontal one carries the facing flip's sign,
  // and the 8 facings are pre-rendered, so we never want that mirror here.
  // The hair on top: a 1080p window is exactly 1.5, and a boss's enlargement
  // divided back out of it came to 1.4999, which drew the boss at half size.
  const raw = Math.hypot(m.b, m.d) + 1e-6;
  let k = Math.max(1, Math.round(raw));
  if (frame.authoredScale > 1) {
    const unitK = Math.max(1, Math.round(raw / bossScale + 1e-6));
    k = bossScale > 1 ? unitK : unitK / frame.authoredScale;
  }
  // On the way from a big body down to a small one: whole pixels would make a single jump of it.
  if (shrinks) k = (Math.max(1, Math.round(raw / bossScale)) * bossScale) / frame.authoredScale;

  ctx.save();
  // save/restore covers the transform AND imageSmoothingEnabled; globalAlpha is
  // untouched, so the death fade and stealth ghosting still apply.
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  // A fractional multiple only arises for boss-size art shown small; smoothing
  // is the lesser evil there (nearest-neighbour would drop whole pixel rows).
  ctx.imageSmoothingEnabled = !(shrinks && k > 1) && !Number.isInteger(k);
  // Geometry comes off the FRAME, not the module constants — the manifest is
  // the source of truth for how big a cell is and where its foot anchor sits,
  // so widening the cell needs no change here and two units may differ.
  const { cell, ax, ay } = frame;
  const high = frame.high ?? cell;
  if (turned) {
    ctx.translate(Math.round(anchorDX), Math.round(anchorDY) - MIDDLE * k);
    ctx.rotate(-Math.PI / 2);
    ctx.drawImage(frame.img, frame.sx, 0, cell, cell, -ax * k, (MIDDLE - ay) * k, cell * k, cell * k);
    ctx.restore();
    return;
  }
  ctx.drawImage(
    frame.img,
    frame.sx,
    0,
    cell,
    high,
    Math.round(anchorDX - ax * k),
    Math.round(anchorDY - ay * k),
    cell * k,
    high * k
  );
  ctx.restore();
}

/** A body's middle, sprite pixels over its feet. */
export const MIDDLE = 24;

/** Draw a unit centered at (cx, cy) in the current canvas. */
export function drawUnitSprite(ctx: Ctx, unit: Unit, cx: number, cy: number, opts: DrawOpts): void {
  const def = getUnitDef(unit.defId);
  // Bosses render larger. Presentation only — the sim never reads battleScale, so
  // collision `radius` and the determinism digest are untouched.
  const scale = bigness(unit);

  // Three bodies are not the unit's own, and draw from ANOTHER one's strips:
  //   - A polymorphed unit is a sheep, whoever it was: `sheep`. It has no walk
  //     and no attack, because a sheep only stands there (or falls over).
  //   - Bear Form has its own body under the id `summoner_bear`.
  //   - Mirror Image is a translucent 0.95× copy of the Archmage, so it borrows
  //     the Archmage's strips (assets/bodies; see the mirror handling at the blit below).
  const artId = opts.sheep
    ? "sheep"
    : def.id === "summoner" && unit.transformed
      ? "summoner_bear"
      : bodyHere(unit);

  // UnitState is idle/moving/attacking/casting/stunned/dead. A cast is an
  // attack as far as the art is concerned; stunned holds the idle pose.
  const state =
    unit.state === "dead"
      ? "dead"
      : opts.sheep
        ? "idle"
        : unit.animState === "attacking" || unit.animState === "casting" || opts.struck
          ? opts.resting
            ? opts.displacing
              ? "walk"
              : "idle"
            : opts.displacing
              ? "walk_attack"
              : "attack"
          : unit.animState === "moving"
            ? opts.running
              ? "run"
              : "walk"
            : "idle";
  const frame =
    (opts.move && getMoveFrame(artId, opts.dir8, opts.move.clip, opts.move.frame)) ||
    getPixelFrame(artId, opts.dir8, state, opts.animPhase, opts.turn ?? unit.attackCount ?? 0);

  // ⚠ The clips carry all of a body's own motion. A lunge on top of them was
  // tried and the reviewer rejected it ("I do not like the lunge"); do not
  // reintroduce it without asking.
  const sh = SHADOW_BY_ID[demonOf(def.id)] ?? DEFAULT_SHADOW;
  ctx.save();
  // Anchor an enlarged boss by its feet (shadow line) so it stands on the same
  // spot a normal unit would — the extra height rises UPWARD instead of sinking
  // the sprite into the ground.
  ctx.translate(cx, cy - sh.y * (scale - 1));
  ctx.scale(scale, scale);

  // Drawn BEFORE the lift below, so it stays on the ground under a hop. It is
  // also all there is of a unit whose pictures are still on their way.
  const shrink = opts.bare || (opts.part && opts.part !== "under") ? 0 : Math.max(0.4, 1 - opts.lift / 80);
  ctx.save();
  ctx.globalAlpha = 0.25 * shrink * bodyLeft(unit);
  ctx.fillStyle = "#000";
  ctx.beginPath();
  ctx.ellipse(0, sh.y, sh.rx * shrink, sh.ry * shrink, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  if (frame) {
    if (opts.lift) ctx.translate(0, -opts.lift / scale);
    // The Mirror Image must still read as an illusion, at a glance.
    if (def.id === "mirror_image") {
      ctx.globalAlpha *= 0.65;
      ctx.scale(0.95, 0.95);
    }
    const ghost = VISAGE_IDS.has(def.id) && !opts.sheep;
    if (ghost) ctx.globalAlpha *= 0.72;
    const hot = opts.sheep ? 0 : heatIn(unit);
    const as = ghost ? inViolet(frame, def.id) : hot > 0 ? inHeat(frame, hot) : burnsOrange(unit) && !opts.sheep ? inOrange(frame) : unit.rare?.rage && unit.bossMove && !opts.sheep ? inRage(frame) : frame;
    // (A Trickster's shadow of itself has no shadows of its own.)
    const round = opts.bare || opts.turned || def.id === "shadow_clone" ? null : auraOf(frame, opts.clock);
    const { part } = opts;
    const shrinks = unit.shrunk !== undefined;
    if (!part || part === "under") for (const f of round?.under ?? []) blitPixelFrame(ctx, f, sh.y, scale, false, shrinks);
    if (!part || part === "body") blitPixelFrame(ctx, twisted(unit, round?.glow ? inLight(as, round.glow) : as), sh.y, scale, opts.turned, shrinks);
    if (!part || part === "over") for (const f of round?.over ?? []) blitPixelFrame(ctx, f, sh.y, scale, false, shrinks);
  }
  ctx.restore();
}
