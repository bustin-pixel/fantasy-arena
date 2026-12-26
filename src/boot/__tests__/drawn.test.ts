import { describe, expect, it } from "vitest";
import { drawn } from "@/boot/drawn";

/** Runs it over `left` pictures still to come, frame by frame, 16 ms each. */
async function run(left: (frame: number) => number) {
  let frames = 0;
  const shares: number[] = [];
  await drawn((s) => shares.push(s), () => left(frames), async () => void frames++, () => frames * 16);
  return { frames, shares };
}

describe("waiting for the hub to be drawn", () => {
  it("does not take the moment before the game asks for a finished hub", async () => {
    // Nothing on its way yet, then five pictures, then they are here.
    const { frames, shares } = await run((n) => (n < 2 ? 0 : Math.max(0, 7 - n)));
    expect(frames).toBe(9);
    expect(shares[shares.length - 1]).toBe(1);
  });
  it("is quick when everything is here already", async () => {
    expect((await run(() => 0)).frames).toBe(3);
  });
  it("lets the player in when a picture never comes", async () => {
    expect((await run(() => 1)).frames * 16).toBe(8000);
  });
});
