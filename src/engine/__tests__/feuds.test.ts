// Somebody is fighting the rare one already (data/feuds): a match input like the band, and the scene before it changes nothing.
import { describe, expect, it } from "vitest";
import { getDungeon } from "@/data/dungeons";
import { bigness } from "@/assets/bodies";
import { FEUDS, wonBy } from "@/data/feuds";
import { STRENGTH } from "@/engine/BossStrength";
import { feudScene, settledScene } from "@/hooks/scenesFeuds";
import { MatchController, type MatchOptions } from "@/engine/MatchController";
import { digest, runMatch } from "./helpers";

const BAND = ["knight", "healer", "archer", "mage"];
const LEVEL = 50;
const room = (dungeonId: string, feud?: boolean): MatchOptions => ({
  mode: "depths", dungeonId, floor: 4, tier: "hard", unitLevels: Object.fromEntries(BAND.map((u) => [u, LEVEL])), isBoss: false, encounter: "rare_spawn", ...(feud !== undefined && { feud }),
});
const formation = BAND.map((defId, i) => ({ defId, pos: { x: [140, 340, 200, 280][i], y: [470, 470, 560, 560][i] } }));
const WHERE = Object.keys(FEUDS);
const over = (mc: MatchController): boolean => ["victory", "defeat", "draw"].includes(mc.phase);

describe("a feud in the rare one's room", () => {
  it("leaves a room without one byte for byte as it was", () => {
    for (const id of ["depths", "sealed_vault"]) expect(digest(runMatch(77, BAND, [], room(id, false)).state)).toBe(digest(runMatch(77, BAND, [], room(id)).state));
  });

  it("has the rare one there from the start, once, and somebody at it, and the same fight twice", () => {
    for (const id of WHERE) {
      const mc = new MatchController(4242, BAND, [], room(id, true));
      const rare = getDungeon(id).rare!.spawnId;
      expect(mc.state.units.map((u) => [u.defId, u.team]).sort(), id).toEqual([[FEUDS[id].unit, "player"], [rare, "enemy"]].sort());
      const [them, foe] = [mc.state.units.find((u) => u.survivor)!, mc.state.units.find((u) => u.rare)!];
      expect([them.pos, foe.pos]).toEqual([FEUDS[id].stands.them, FEUDS[id].stands.foe]);
      expect(them.level).toBe(LEVEL);
      expect(FEUDS[id].left).toBeLessThan(1);
      // (Where whoever is there is worth a great deal, the rare one hits harder for it.)
      // (…and what a tap would have kept off somebody is dearer still: that room is not won without touching the screen.)
      expect(foe.missed, id).toBeCloseTo(STRENGTH[rare].missed![1] * (FEUDS[id].slow ?? 1), 6);
      const [a, b] = [1, 2].map(() => runMatch(4242, BAND, [], room(id, true)));
      expect(digest(a.state), id).toBe(digest(b.state));
      expect(a.state.units.filter((u) => u.rare && !u.spawnedBy).length).toBe(1);
      expect(a.getReplay().feud).toBe(true);
    }
  });

  it("is nowhere but in that room", () => {
    for (const options of [{ ...room("depths", true), encounter: "normal" as const }, { ...room("depths", true), isBoss: true, encounter: "normal" as const }]) {
      const mc = new MatchController(5, BAND, [], options);
      expect(mc.state.units.some((u) => u.survivor || u.rare)).toBe(false);
    }
  });
});

describe("the scene before it", () => {
  const play = (id: string, met: boolean | null): { mc: MatchController; said: string[] } => {
    const mc = new MatchController(99, BAND, [], { ...room(id, true), formation });
    expect(mc.isIntroHeld()).toBe(true);
    const said: string[] = [];
    const scene = met === null ? null : feudScene(mc.state, FEUDS[id], met, () => mc.releaseIntroHold());
    if (!scene) mc.releaseIntroHold();
    let left = 0;
    for (let i = 0; i < 60000 && mc.phase === "deployment"; i++) {
      scene?.step(16);
      const talk = scene?.talk();
      if (talk && said[said.length - 1] !== talk.says) said.push(talk.says), (left = 40);
      else if (talk && --left < 0) scene!.next();
      if (i % 3 === 0) mc.tick();
    }
    expect(mc.phase, id).toBe("battle");
    scene?.settles();
    // (What they were doing, they have stopped: the wrench, the dodging.)
    expect(mc.state.units.filter((u) => u.posed), id).toEqual([]);
    for (let i = 0; i < 12000 && !over(mc); i++) {
      scene?.settles();
      mc.tick();
      scene?.step(50);
    }
    return { mc, said };
  };

  it("says all of it, and the fight is the same whether anybody listened or not", () => {
    for (const id of WHERE) {
      const plain = play(id, null), heard = play(id, false), again = play(id, true);
      expect(heard.said, id).toEqual(FEUDS[id].meets.map((l) => l.says));
      expect(again.said, id).toEqual([FEUDS[id].again]);
      expect(digest(heard.mc.state), id).toBe(digest(plain.mc.state));
      expect(digest(again.mc.state), id).toBe(digest(plain.mc.state));
    }
  });

  it("and after it everybody who is won there stands, on the warband's side", () => {
    for (const id of WHERE) for (const fell of [false, true]) {
      const mc = new MatchController(99, BAND, [], { ...room(id, true), formation });
      const [them, foe] = [mc.state.units.find((u) => u.survivor)!, mc.state.units.find((u) => u.rare)!];
      for (const u of fell ? [foe, them] : [foe]) Object.assign(u, { hp: 0, state: "dead" });
      let done = false;
      const scene = settledScene(mc.state, FEUDS[id], () => (done = true))!;
      const said: string[] = [];
      for (let i = 0; i < 4000 && !done; i++) {
        scene.step(16);
        const talk = scene.talk();
        if (talk && said[said.length - 1] !== talk.says) said.push(talk.says);
        else if (talk) scene.next();
      }
      expect(done, id).toBe(true);
      expect(said, id).toEqual(FEUDS[id].beaten.map((l) => l.says));
      for (const u of wonBy(FEUDS[id])) expect(mc.state.units.filter((o) => o.defId === u && o.state !== "dead").map((o) => [o.team, o.survivor]), id).toEqual([["player", true]]);
      // Nobody is left in a pose, and the wizard has made himself small: he goes along as he will fight.
      for (const u of mc.state.units.filter((o) => o.survivor)) expect([u.posed, u.shrunk, u.rare, bigness(u)], `${id} ${u.defId}`).toEqual([undefined, undefined, undefined, 1]);
    }
  });
});
