// The Wildheart, as the rare of the Overgrowth: its pulse, its thorns and the two
// dryads out of its corpse as before.
//   Open Heart — hurt, it opens its chest: it mends fast, and "takes 50% less damage"
//     (the user).
//   Bramble Wave — a wall of thorns rolls down the whole floor, with one gap in it.
//   Sapping Roots — it draws on two of them at once, until it has been hurt enough.
import type { Box, BossMove, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { FIELD_HEIGHT, FIELD_WIDTH } from "@/utils/constants";
import { clamp, dist } from "@/utils/math";
import { wildheartKit } from "../wildheart";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { inMark, leapFree } from "../../BossMoves";
import { whole } from "../../BossStrength";
import { HEART_BEAT, HEART_OPENS, HEART_TICKS, SAP_EVERY, SAP_TAKES, SAP_TICKS, WAVE_GOES, WAVE_ROLLS, WAVE_TICKS, WAVE_TOP } from "./beats";
import { at, band, blow, by, inReach, lost, middle, rareKit, up, type Power } from "./moves";

const HEART = { below: 0.7, takes: 0.5 };
const MENDS: Power = [0.028, 0.032, 0.036];
const WAVE: Power = [1.5, 2, 2.3];
const GAP = 66;
const SAP: Power = [0.32, 0.42, 0.48];
const SAP_LETS_GO = 0.06;
/** So much farther from it lands whoever is tapped loose. */
const SAP_OUT = 26;

const heartOpen = (unit: Unit): boolean => unit.bossMove?.id === "open_heart" && unit.bossMove.t >= HEART_OPENS;

/** How far down the room the thorns are. */
export const waveAt = (t: number): number => WAVE_TOP + (FIELD_HEIGHT - WAVE_TOP) * clamp((t - WAVE_GOES) / WAVE_ROLLS, 0, 1);

function wave(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t <= WAVE_GOES) return;
  const [was, is] = [waveAt(mv.t - 1), waveAt(mv.t)];
  for (const e of ctx.enemies) {
    if (!inReach(e) || mv.struck?.includes(e.uid) || e.pos.y < was || e.pos.y > is + 6) continue;
    (mv.struck ??= []).push(e.uid);
    if (!inMark(mv.mark!, e.pos)) continue;
    ctx.dealDamage(e, blow(unit, WAVE), unit);
    if (up(e)) applyEffect(e, makeEffect("slow", { source: unit.uid, durationSec: 2.5, magnitude: 0.5 }));
  }
}

function sap(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.over || mv.t < SAP_TAKES) return;
  if (mv.t === SAP_TAKES) {
    mv.life = unit.hp + unit.shieldHp;
    for (const uid of mv.ties!) ctx.unitsByUid.get(uid)!.tiedTo = unit.uid;
  }
  mv.ties = mv.ties!.filter((uid) => up(ctx.unitsByUid.get(uid) ?? unit) && ctx.unitsByUid.has(uid));
  const hurt = lost(unit, mv) >= SAP_LETS_GO;
  if (hurt || mv.ties.length === 0 || mv.t >= SAP_TICKS - 8) {
    mv.over = { t: mv.t, how: hurt ? "hurt" : "fed" };
    mv.ticks = mv.t + 8;
    return;
  }
  if ((mv.t - SAP_TAKES) % SAP_EVERY !== 0) return;
  mv.hitAt = mv.t;
  for (const uid of mv.ties) {
    const e = ctx.unitsByUid.get(uid)!;
    applyEffect(e, makeEffect("slow", { source: unit.uid, durationSec: 0.7, magnitude: 0.5 }));
    if (!inReach(e)) continue;
    const n = blow(unit, SAP);
    ctx.dealDamage(e, n, unit);
    ctx.heal(unit, n * 2);
    // (What it wins back is not to hide what it has lost.)
    mv.life! += n * 2;
  }
}

export const rareWildheartKit = rareKit(
  wildheartKit,
  [
    { id: "open_heart", every: 15, start: (unit) => (unit.hp <= unit.maxHp * HEART.below ? { ticks: HEART_TICKS, stopBefore: HEART_TICKS - 6, aim: { x: unit.pos.x, y: unit.pos.y + 1 } } : null), step(unit, mv, ctx) {
      const t = mv.t - HEART_OPENS;
      if (t <= 0 || t % HEART_BEAT !== 0 || mv.t > HEART_TICKS - 6) return;
      ctx.heal(unit, Math.round(whole(unit) * by(unit, MENDS)));
      mv.hitAt = mv.t;
    } },
    { id: "bramble_wave", every: 12, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      if (foes.length === 0) return null;
      // Not where they stand, but near enough to make it.
      const side = ctx.rng.next() < 0.5 ? 1 : -1;
      const mid = middle(foes).x;
      const to = mid + side * 84;
      const x = clamp(to < GAP + 16 || to > FIELD_WIDTH - GAP - 16 ? mid - side * 84 : to, GAP + 12, FIELD_WIDTH - GAP - 12);
      const but: Box = { x0: x - GAP, x1: x + GAP, y0: 40, y1: FIELD_HEIGHT + 60, round: 8 };
      return { ticks: WAVE_TICKS + WAVE_ROLLS, stopBefore: WAVE_GOES, aim: { x: unit.pos.x, y: unit.pos.y + 60 }, mark: { kind: "thorns", pos: { x, y: WAVE_TOP }, r: 0, but, at: WAVE_GOES + WAVE_ROLLS } };
    }, step: wave },
    { id: "sapping_roots", every: 14, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies).filter(inReach);
      if (foes.length === 0) return null;
      // The nearest and the farthest: nobody can stand in front of both.
      const two = foes.length > 1 ? [foes[0], foes[foes.length - 1]] : foes;
      return { ticks: SAP_TICKS, stopBefore: SAP_TAKES, aim: at(two[0].pos), ties: two.map((e) => e.uid) };
    }, step: sap },
  ],
  {
    modifyIncomingDamage: (unit, amount) => (heartOpen(unit) ? amount * HEART.takes : amount),
    // Its roots come off whoever is tapped loose, and drink on from the other.
    tornFree(unit, prey) {
      const mv = unit.bossMove!;
      mv.ties = mv.ties!.filter((uid) => uid !== prey.uid);
      leapFree(prey, unit.pos, dist(unit.pos, prey.pos) + SAP_OUT);
    },
  }
);
