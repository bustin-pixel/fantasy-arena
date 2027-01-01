// The Lich, as the rare of the Bonefields: Raise Dead, Curse and Terrify as before (he
// shares them with the Necromancer, but raises one skeleton at a time, not two).
//   Ring of the Dead — "he should snare all units and summon 5 skeletons in a circle
//     around the warband" (the user): everybody's feet are held, and they are ringed.
//   Grave Hands — circles light up, dead hands take hold of whoever is still there.
//   Soul Jar — once: the blow that kills him sends his soul into a jar on the floor.
//     Smashed in time he is gone; if not he stands up again.
import type { BossMove, Unit } from "@/types";
import type { KitCtx } from "../UnitKit";
import { secToTicks } from "@/utils/constants";
import { lichKit } from "../necromancer";
import { inMark } from "../../BossMoves";
import { whole } from "../../BossStrength";
import { applyEffect, makeEffect } from "../../StatusEffectSystem";
import { HANDS_GRAB, HANDS_HOLD, HANDS_R, HANDS_TICKS, JAR_MOST, RETURN_TICKS, RING_BONES, RING_R, RING_RISES, RING_TICKS, SOUL_FLIES } from "./beats";
import { at, band, blow, by, inReach, inRoom, middle, rareKit, reach, up, type Power } from "./moves";

const SNARE_SEC: Power = [2.6, 3.2, 3.6];
const BONES = { life: 0.055, hits: 0.55, most: 5 };
const HANDS: Power = [0.9, 1.2, 1.4];
const HANDS_FOR: Power = [3, 4, 4];
const JAR = { life: 0.4, back: 0.33, out: 128 };

function ringOfDead(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== RING_RISES) return;
  for (const e of ctx.enemies) {
    if (inReach(e)) applyEffect(e, makeEffect("snare", { source: unit.uid, durationSec: by(unit, SNARE_SEC), taps: true }));
  }
  const mid = mv.aim;
  for (let i = 0; i < RING_BONES; i++) {
    const p = inRoom(reach(mid, -Math.PI / 2 + (i / RING_BONES) * Math.PI * 2, RING_R));
    ctx.spawnUnit("skeleton", unit.team, p, (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * BONES.life));
      u.damage = Math.max(1, Math.round(unit.damage * BONES.hits));
    }, true);
  }
}

function graveHands(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t !== HANDS_GRAB) return;
  mv.struck = [];
  for (const e of ctx.enemies) {
    if (!inReach(e) || !mv.marks!.some((m) => inMark(m, e.pos))) continue;
    mv.struck.push(e.uid);
    ctx.dealDamage(e, blow(unit, HANDS), unit);
    if (up(e)) applyEffect(e, makeEffect("stun", { source: unit.uid, durationSec: HANDS_HOLD / secToTicks(1), taps: true }));
  }
}

const jarOf = (unit: Unit, ctx: KitCtx): Unit | undefined => ctx.allies.find((a) => a.growth?.kind === "jar" && a.growth.by === unit.uid);

function soulJar(unit: Unit, mv: BossMove, ctx: KitCtx): void {
  if (mv.t === SOUL_FLIES) {
    ctx.spawnUnit("soul_jar", unit.team, mv.aim, (u) => {
      u.hp = u.maxHp = Math.max(1, Math.round(whole(unit) * JAR.life));
      u.growth = { kind: "jar", by: unit.uid, t: 0 };
    }, true);
    return;
  }
  if (mv.t <= SOUL_FLIES + 1) return;
  const jar = jarOf(unit, ctx);
  if (!jar) {
    ctx.spawnFloatingText(unit, "The jar is broken!", "crit");
    mv.over = { t: mv.t, how: "missed" };
    ctx.dealDamage(unit, unit.maxHp, ctx.unitsByUid.get(mv.slayerUid ?? "") ?? unit);
    return;
  }
  jar.growth!.t++;
  if (mv.t < JAR_MOST) return;
  ctx.devour(jar);
  unit.bossMove = { id: "soul_returns", t: 0, ticks: RETURN_TICKS, stopBefore: 0, from: mv.from, aim: { x: mv.from.x, y: mv.from.y + 1 }, caught: mv.aim, untouchable: true };
}

export const rareLichKit = rareKit(
  lichKit,
  [
    { id: "ring_of_dead", every: 19, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies);
      if (foes.length === 0 || ctx.allies.filter((a) => a.defId === "skeleton").length > BONES.most) return null;
      return { ticks: RING_TICKS, stopBefore: RING_RISES, aim: inRoom(middle(foes), RING_R * 0.7) };
    }, step: ringOfDead },
    { id: "grave_hands", every: 9, start: (unit, ctx) => {
      const foes = band(unit, ctx.enemies).slice(0, by(unit, HANDS_FOR));
      if (foes.length === 0) return null;
      return { ticks: HANDS_TICKS, stopBefore: HANDS_GRAB, aim: middle(foes), marks: foes.map((e) => ({ kind: "hands", pos: at(e.pos), r: HANDS_R, at: HANDS_GRAB })) };
    }, step: graveHands },
  ],
  {
    onWouldTakeDamage: (unit) => (unit.bossMove?.id === "soul_jar" && !unit.bossMove.over) || unit.bossMove?.id === "soul_returns",
    onWouldDie(unit, source, ctx) {
      const rare = unit.rare!;
      if (rare.used.soul_jar || unit.bossMove?.id === "soul_jar") return false;
      rare.used.soul_jar = 1;
      unit.hp = 1;
      unit.effects = [];
      unit.castTicks = unit.castTicksMax = 0;
      // Away from them, where there is room.
      const mid = middle(ctx.enemies);
      const side = unit.pos.x >= mid.x === unit.pos.x < 330 ? 1 : -1;
      const to = inRoom({ x: unit.pos.x + side * JAR.out, y: unit.pos.y + (unit.pos.y < 200 ? 26 : -26) }, 44);
      unit.bossMove = { id: "soul_jar", t: 0, ticks: JAR_MOST + 1, stopBefore: 0, from: at(unit.pos), aim: to, untouchable: true, slayerUid: source.uid };
      return true;
    },
  },
  {
    soul_jar: soulJar,
    soul_returns(unit, mv, ctx) {
      if (mv.t !== mv.ticks - 1) return;
      unit.hp = Math.max(1, Math.round(unit.maxHp * JAR.back));
      ctx.spawnFloatingText(unit, "He rises again!", "crit");
    },
  }
);
