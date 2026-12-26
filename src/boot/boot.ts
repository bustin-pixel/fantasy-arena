// ============================================================================
// The first thing that runs. Every visit comes in by the gate, which opens on a
// hub that is drawn. A browser that has the hub's pictures is through in a
// moment; one that has not waits while they come in: the first time it is here,
// and after an update that changed some. The later dungeons' follow once the player is
// inside.
// ============================================================================

import { loadDungeons } from "./dungeonArt";
import { openGate } from "./gate";
import { loadArt } from "./loadArt";
import type { ArtList, ArtPlan } from "./plan";

const HUB = "fantasy-arena/art";
const DUNGEONS = "fantasy-arena/art-dungeons";
const game = () => import("@/main");

function have(key: string): boolean {
  // Dev only: /?gate shows it again.
  if (import.meta.env.DEV && new URLSearchParams(location.search).has("gate")) return false;
  try {
    return localStorage.getItem(key) === __ART_VERSION__;
  } catch {
    return false;
  }
}
function keep(key: string): void {
  try {
    localStorage.setItem(key, __ART_VERSION__);
  } catch {
    // It will ask again next time.
  }
}

async function plan(): Promise<ArtPlan> {
  const { myArt } = await game();
  const list: ArtList = await (await fetch(`${import.meta.env.BASE_URL}art.json`, { cache: "no-cache" })).json();
  return myArt(list);
}
/** What goes wrong here costs a picture its head start, nothing more. */
const shrug = (e: unknown) => console.error("Loading:", e);

async function theRest(from: Promise<ArtPlan>): Promise<void> {
  if (!have(DUNGEONS) && (await loadDungeons((await from).dungeons))) keep(DUNGEONS);
}

async function enter(): Promise<void> {
  const back = have(HUB);
  const gate = openGate(back);
  try {
    // ⚠ The gate has to be on the page before the game's code runs: that takes
    // a moment, and nothing is painted while it does.
    await gate.up;
    // The code comes first: it is small, and knows what it needs.
    const { start, drawn, preloadEverybody } = await game();
    let all: Promise<ArtPlan> | null = null;
    if (back) {
      // The hub is put together behind the bars.
      start();
      await drawn(gate.progress);
      await gate.lift();
    } else {
      all = plan();
      await all.then(async ({ hub }) => (await loadArt(hub, gate.progress)) && keep(HUB)).catch(shrug);
      await gate.lift();
      start();
      await drawn();
    }
    preloadEverybody();
    await gate.leave();
    // Home's own pictures first.
    if (all) theRest(all).catch(shrug);
    else if (!have(DUNGEONS)) setTimeout(() => theRest(plan()).catch(shrug), 2000);
  } catch (e) {
    shrug(e);
    gate.stuck();
  }
}

void enter();
