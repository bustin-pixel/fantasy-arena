// The count before a battle can be tapped along (the user, 2026-12-31): one number a tap,
// and the fight that follows is the one that would have come anyway.
import { describe, expect, it } from "vitest";
import { MatchController } from "@/engine/MatchController";
import { digest } from "./helpers";

const DECK = ["knight", "archer", "fire_mage", "ogre"];

/** Both warbands in place, the three seconds just begun. */
function counting(mode: "arena" | "depths", seed = 7): MatchController {
  const mc =
    mode === "arena"
      ? new MatchController(seed, DECK, ["ogre", "archer", "healer", "knight"])
      : new MatchController(seed, DECK, [], { mode: "depths", floor: 2 });
  for (let i = 0; i < 400 && mc.startCountdownSec() === null; i++) {
    const next = mc.nextCard("player");
    if (next && mc.canDeploy("player")) mc.deploy("player", next, { x: 90 + mc.countActive("player") * 100, y: 600 });
    mc.tick();
  }
  expect(mc.startCountdownSec()).toBe(3);
  return mc;
}
const play = (mc: MatchController): MatchController => {
  for (let i = 0; i < 9000 && !["victory", "defeat", "draw"].includes(mc.phase); i++) mc.tick();
  return mc;
};

describe("tapping the count before a battle along", () => {
  it("goes on by one number a tap, and begins at the third", () => {
    const mc = counting("depths");
    expect(mc.hurryStart()).toBe(true);
    expect(mc.startCountdownSec()).toBe(2);
    expect(mc.hurryStart()).toBe(true);
    expect(mc.startCountdownSec()).toBe(1);
    expect(mc.hurryStart()).toBe(true);
    expect(mc.phase).toBe("deployment");
    mc.tick();
    expect(mc.phase).toBe("battle");
  });

  it("leaves off only what is left of the number that shows", () => {
    const mc = counting("depths");
    for (let i = 0; i < 25; i++) mc.tick();
    expect(mc.startCountdownSec()).toBe(2);
    mc.hurryStart();
    expect(mc.startCountdownSec()).toBe(1);
  });

  it("does nothing while units are being placed, nor in the battle", () => {
    const mc = new MatchController(7, DECK, [], { mode: "depths", floor: 2 });
    expect(mc.hurryStart()).toBe(false);
    const on = counting("depths");
    for (let i = 0; i < 100; i++) on.tick();
    expect(on.phase).toBe("battle");
    const was = digest(on.state);
    expect(on.hurryStart()).toBe(false);
    expect(digest(on.state)).toBe(was);
  });

  it.each(["arena", "depths"] as const)("changes nothing about the fight that follows (%s)", (mode) => {
    const calm = play(counting(mode));
    const tapped = counting(mode);
    tapped.hurryStart();
    for (let i = 0; i < 7; i++) tapped.tick();
    tapped.hurryStart();
    tapped.hurryStart();
    play(tapped);
    expect(tapped.phase).toBe(calm.phase);
    expect(digest(tapped.state)).toBe(digest(calm.state));
  });
});
