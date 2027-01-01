// What the battle's own furniture promises at every window: the bar, the
// reserves and the panels fit, the arena keeps the height on a computer, and
// every word on them can be written in the pixel typeface.

import { describe, expect, it, vi } from "vitest";
import { CHEST_CELL } from "@/assets/chestPixels";
import { itemLadder } from "@/components/compendium/itemLadder";
import { exists, pages, size } from "@/components/keep/__tests__/helpers";
import { lootPlan } from "@/components/keep/KeepLoot";
import { canWrite, textWidth, wrapText, type Face } from "@/components/pixel/font";
import { BOONS, boonStackSummary } from "@/data/boons";
import { ENDLESS_FINAL_WAVE } from "@/data/endless";
import { ITEM_LINES } from "@/data/items";
import { DECKABLE_UNIT_IDS, getUnitDef, UNITS } from "@/data/units";
import { CHEST_LABEL } from "@/meta/economy";
import type { ChestContent } from "@/meta/rewards";
import { SPELLS } from "@/meta/commander";
import { getDungeon } from "@/data/dungeons";
import { TIER_IDS } from "@/data/tiers";
import { resultWords } from "@/meta/resultWords";
import { DEFAULT_SAVE } from "@/state/persistence";
import { tagsOf } from "../WarBar";
import { cast, GOLD, GREAT_ROWS } from "../art";
import { SPEEDS_W, spellWidth } from "../controls";
import { BAR, fitWar, reservesFit, reserveSpots, reserveWidth, SIDE_W, sideHand, sidesOf, SLIM_TRAY, slimTray, slimWidth, TRAY, WAR_W } from "../fit";
import { boonChip, boonChipWidth, rowsOf } from "../Flow";
import { CHAIN, PLATE_ROWS, RESERVES_HEAD, SCORE_H, SUM_AIR, sumsAt } from "../WarSides";
import { boonsWide } from "../WarBoons";
import { boonSums, type BoonsOwned } from "@/engine/BoonSums";
import { identityTeamMods } from "@/engine/CombatSystem";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

const windows = pages.map(({ name, w, h, dpr }) => ({ name, w, h, dpr, k: fitWar(w, h, dpr), slim: slimTray(w, h) }));
/** The four that ask for the most room: no hand can be wider. */
const widest = (wide: (id: string) => number) => [...DECKABLE_UNIT_IDS].sort((a, b) => wide(b) - wide(a)).slice(0, 4);

describe("the boons' box at a computer's side", () => {
  /** Every line there is, with every boon finished, and the ones that climb as long as they can get. */
  const all = (melee: number): BoonsOwned => ({
    before: identityTeamMods(),
    now: {
      ...identityTeamMods(), dmgMult: 99.99, magicDmgMult: 3, atkDelayMult: 0.1, damageTakenMult: 0.1, shotDmg: 1, execute: 1.5, bossDmg: 2, bossGuard: 0.88, festering: 2, shieldFury: 2,
      lastStand: 0.88, sweep: 2, tapShield: 2, killHealPct: 0.125, thornsFrac: 2, bountyPct: 0.0125, critEveryNth: 3, maxHpRend: 0.125, hitHeal: melee, shotHeal: 0.125, lastBreath: true, lastBreathAt: 0.3, summonStatPct: 10,
      abilityCooldownMult: 0.1, onHitRiders: [{ effectType: "poison", everyNth: 1, durationSec: 4, ofBlow: 1 }, { effectType: "stun", everyNth: 2, durationSec: 1 }],
    },
    life: 99.99, regen: 0.125, shield: 2, climbs: { damage: true, speed: true }, companions: [{ defId: "wolf", count: 3 }, { defId: "turret", count: 3 }], rises: 3, spell: true,
  });

  it("has room for every line, name and number beside each other", () => {
    const lines = [...boonSums(all(0.2)), ...boonSums(all(0.125)), ...boonSums({ ...all(0), rises: Infinity })];
    expect(lines.filter((s) => textWidth(s.label) + textWidth(s.value) + 4 > SIDE_W - SUM_AIR * 2).map((s) => `${s.label} ${s.value}`)).toEqual([]);
  });

  it("stands clear of the boon pick, in every window that has the sides", () => {
    for (const { name, w, h, k } of windows) {
      const at = sidesOf(w, h, k, true);
      if (!at) continue;
      const view = Math.floor(w / k + 0.01);
      const { x, over } = sumsAt(at, 3);
      // (Only a window as small as a phone's may have no room beside the cards: it stays in the dark there.)
      expect(over || w < 1000, name).toBe(true);
      if (over) expect(x, name).toBeGreaterThanOrEqual((view + boonsWide(view, 3)) / 2);
      expect(x + SIDE_W, name).toBeLessThanOrEqual(view);
      expect(sumsAt(at, 0)).toEqual({ x: at.right, over: false });
    }
  });
});

describe("the battle's window", () => {
  it("always shows a phone's width, in whole pixels where there is room", () => {
    for (const { name, w, h, dpr, k } of windows) {
      expect(w / k, name).toBeGreaterThanOrEqual(WAR_W - 0.01);
      if (w <= 440 && h > w) continue;
      // Whole, unless that would make the pieces round the fight too small.
      const whole = Math.abs(k * dpr - Math.round(k * dpr)) < 1e-6;
      expect(whole || Math.floor(k * dpr) / dpr < 1.6, name).toBe(true);
    }
  });

  it("leaves the arena four fifths of the height, and nearly all of it on a computer", () => {
    for (const { name, w, h, k, slim } of windows) {
      const arena = 1 - ((BAR + (slim ? SLIM_TRAY : TRAY)) * k) / h;
      expect(arena, name).toBeGreaterThan(w >= 1000 && h >= 700 ? 0.86 : 0.8);
    }
  });

  it("makes the fight on a phone nearly as big as its width allows", () => {
    // Taller than 2:3 with the bars off, the width decides; browser bars and all.
    for (const [w, h] of [[393, 682], [390, 664], [390, 844], [430, 739], [360, 640], [412, 780]]) {
      const field = h - (BAR + TRAY) * fitWar(w, h, 3);
      expect(Math.min(w / 480, field / 720) / (w / 480), `${w}x${h}`).toBeGreaterThan(0.94);
    }
  });
});

describe("the panels at the arena's sides", () => {
  const computers = windows.map((win) => ({ ...win, at: sidesOf(win.w, win.h, win.k, true) }));

  it("never come up under a finger, whatever the size", () => {
    for (const { name, w, h, k } of windows) expect(sidesOf(w, h, k, false), name).toBeNull();
  });

  it("take over on every full-screen computer window, and only where they fit", () => {
    for (const { name, w, h, k, at } of computers) {
      if (w >= 1280 && w / h >= 1.6) expect(at, name).not.toBeNull();
      if (!at) continue;
      const cols = Math.floor(w / k + 0.01);
      const field = ((h / 720) * 480) / k;
      expect(at.left, name).toBeGreaterThanOrEqual(3);
      expect(at.right + SIDE_W, name).toBeLessThanOrEqual(cols - 3);
      // Clear of the field, and of the walls beside it.
      expect(at.left + SIDE_W, name).toBeLessThan((cols - field) / 2 - 8);
      expect(at.right, name).toBeGreaterThan((cols + field) / 2 + 8);
      // The score, the Endless engines and the spell under each other on the
      // left; four reserves and the speeds on the right.
      const rows = Math.floor(h / k + 0.01);
      expect(CHAIN + SCORE_H + 7 + 32, name).toBeLessThan(rows - 28);
      expect(CHAIN + RESERVES_HEAD + 4 * PLATE_ROWS + 6, name).toBeLessThan(rows - 28);
    }
  });

  it("hold everybody's name and every spell", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const { w, face } = sideHand([id]);
      expect(slimWidth(id, face), id).toBeLessThanOrEqual(w);
    }
    for (const id of Object.keys(SPELLS) as (keyof typeof SPELLS)[]) expect(spellWidth(id), id).toBeLessThanOrEqual(SIDE_W + 12);
  });

  it("leave the speeds their room, beside the longest spell on a phone too", () => {
    expect(SPEEDS_W).toBeLessThanOrEqual(SIDE_W);
    for (const id of Object.keys(SPELLS) as (keyof typeof SPELLS)[]) expect(3 + spellWidth(id) + SPEEDS_W + 3, id).toBeLessThan(WAR_W);
  });
});

describe("the reserves", () => {
  it("are big enough for a finger", () => {
    // The whole height of the tray takes the tap; on the smallest phone too.
    for (const { name, w, h, k, slim } of windows) {
      if (slim || w <= 320) continue;
      const wide = DECKABLE_UNIT_IDS.map((id) => (face: Face) => reserveWidth(id, face)).sort((a, b) => b("narrow") - a("narrow"));
      const { times } = reservesFit(wide.slice(0, 4), Math.floor(w / k + 0.01));
      expect(TRAY * k * times, `${name} ${h}`).toBeGreaterThanOrEqual(44);
    }
  });

  it("fit side by side, even the four widest", () => {
    for (const { name, w, k, slim } of windows) {
      const wide = (id: string) => (face: Face) => (slim ? slimWidth : reserveWidth)(id, face);
      for (const by of ["body", "narrow"] as const) {
        const hand = widest((id) => wide(id)(by)).map(wide);
        const { face, times } = reservesFit(hand, Math.floor(w / k + 0.01));
        const widths = hand.map((f) => f(face));
        const view = Math.floor(w / (k * times) + 0.01);
        const at = reserveSpots(widths, view);
        expect(at[0], name).toBeGreaterThanOrEqual(0);
        expect(at[3] + widths[3], name).toBeLessThanOrEqual(view);
        expect(times, name).toBeGreaterThan(0.75);
      }
    }
  });
});

describe("the banner", () => {
  it("can write every name in great letters, tails and all", () => {
    let foot = 0;
    const g = { fillStyle: "", fillRect: (_x: number, y: number, _w: number, h: number) => (foot = Math.max(foot, y + h)) };
    for (const { name } of Object.values(UNITS))
      for (const times of [0, 1]) {
        foot = 0;
        cast(g as unknown as CanvasRenderingContext2D, name, 150, 0, times, GOLD);
        // The letters, and the shadow round them.
        expect(foot, name).toBeGreaterThan(0);
        expect(foot, name).toBeLessThanOrEqual((GREAT_ROWS << times) + 2);
      }
  });
});

describe("the results", () => {
  const ends = [
    ...["victory", "defeat", "draw"].flatMap((phase) => [true, false].map((isBoss) => ({ mode: "depths", phase, isBoss, waves: 0, best: 0, retired: false }))),
    ...[0, 1, 7, ENDLESS_FINAL_WAVE, ENDLESS_FINAL_WAVE + 9].flatMap((waves) => [true, false].map((retired) => ({ mode: "endless", phase: "defeat", isBoss: false, waves, best: 12, retired }))),
  ].map(resultWords);

  it("say how it ended, in letters we have and a ribbon that holds them", () => {
    for (const { title, say } of ends) {
      expect(canWrite(title.toUpperCase()), title).toBe(true);
      expect(canWrite(say.join("")), title).toBe(true);
      expect(textWidth(title.toUpperCase(), "bold"), title).toBeLessThanOrEqual(182 - 20 - 6);
    }
    expect(ends.map((e) => e.title)).toEqual(expect.arrayContaining(["Victory", "Defeat", "Draw", "Dungeon Cleared!", "Run Over", "Run Complete", "Endless Conquered"]));
  });

  it("say it in the rift's and the yard's own words, and only when they are won", () => {
    for (const id of ["rift", "yard"]) for (const tier of TIER_IDS) {
      const won = getDungeon(id).won?.[tier];
      const said = (phase: string) => resultWords({ mode: "depths", phase, isBoss: true, waves: 0, best: 0, retired: false, won });
      expect(said("victory")).toMatchObject({ title: won!.title, tone: "crowned", say: [won!.say] });
      expect(said("defeat").title).toBe("Defeat");
      expect(canWrite(won!.title.toUpperCase() + won!.say), id).toBe(true);
      expect(textWidth(won!.title.toUpperCase(), "bold"), id).toBeLessThanOrEqual(182 - 20 - 6);
    }
  });

  it("count waves right", () => {
    const say = (waves: number, best: number, retired = false) => resultWords({ mode: "endless", phase: "defeat", isBoss: false, waves, best, retired }).say.join("");
    expect(say(1, 4)).toBe("Your warband cleared 1 wave and fell on wave 2. Best: 4");
    expect(say(5, 4, true)).toBe("You banked your winnings after 5 waves. Best: 5");
    expect(say(ENDLESS_FINAL_WAVE + 3, 0)).toContain(`pressed on to ${ENDLESS_FINAL_WAVE + 3}`);
  });

  it("have a picture of every chest", () => {
    for (const tier of Object.keys(CHEST_LABEL)) {
      const file = `chests/${tier}.png`;
      expect(exists(file), file).toBe(true);
      expect(size(file)).toEqual([29 * CHEST_CELL, CHEST_CELL]);
    }
  });

  it("lay a chest's contents out inside the room they are given", () => {
    const all: ChestContent[] = [
      { kind: "gold", amount: 1234 }, { kind: "item", lineId: "golem_core", quality: "legendary" }, { kind: "item", lineId: "hexblade", quality: "rare" },
      { kind: "duplicate", unitId: "arcane_mage", gold: 300 }, { kind: "unit", unitId: "electric_mage" }, { kind: "shards", amount: 12 },
    ];
    // A third of the smallest phone, up to the whole of a panel.
    for (const w of [56, 84, 120, 150, 160, 172]) {
      const plan = lootPlan(all, 0, 0, w);
      for (const i of plan.items) {
        expect(i.x, `${w}`).toBeGreaterThanOrEqual(0);
        expect(i.x + 52, `${w}`).toBeLessThanOrEqual(w);
      }
      for (const { s } of plan.said) expect(textWidth(s), `${w} ${s}`).toBeLessThanOrEqual(w);
    }
  });
});

describe("the boons", () => {
  const ids = Object.keys(BOONS) as (keyof typeof BOONS)[];
  it("can all be read", () => {
    for (const id of ids) {
      const { name, description } = BOONS[id];
      expect(canWrite(name) && canWrite(description), id).toBe(true);
      for (const l of wrapText(description, 118 - 14)) expect(textWidth(l), id).toBeLessThanOrEqual(118 - 14);
      for (const s of boonStackSummary(id, 2)) expect(canWrite(s), `${id}: ${s}`).toBe(true);
    }
  });

  it("stand in rows that keep to the panel and off each other", () => {
    const wide = ids.map((id) => boonChipWidth(boonChip({ id, name: BOONS[id].name, rarity: BOONS[id].rarity, count: 3, maxRank: 5 }, true)));
    for (const max of [160, 166, 356]) {
      const at = rowsOf(wide, max, 3);
      at.forEach(({ x, row }, i) => {
        expect(x).toBeGreaterThanOrEqual(0);
        expect(x + wide[i]).toBeLessThanOrEqual(max);
        const next = at[i + 1];
        if (next?.row === row) expect(next.x).toBeGreaterThanOrEqual(x + wide[i] + 3);
      });
    }
  });
});

describe("a piece's page", () => {
  it("climbs from where it starts to its peak in words we can write", () => {
    for (const id of Object.keys(ITEM_LINES)) {
      const { ladder } = itemLadder(id, DEFAULT_SAVE);
      expect(ladder.map((s) => `${s.quality}${s.star}`), id).toEqual(["uncommon1", "uncommon3", "rare3", "epic3", "legendary3"]);
      for (const s of ladder) for (const l of s.lines) expect(canWrite(l), `${id}: ${l}`).toBe(true);
      expect(canWrite(ITEM_LINES[id].desc), id).toBe(true);
    }
    // Only what the player has held is told: a found Epic opens the three rows under it.
    const known = (found: Record<string, "uncommon" | "epic">) => itemLadder("hexblade", { items: {}, found }).ladder.map((s) => s.known);
    expect(known({})).toEqual([false, false, false, false, false]);
    expect(known({ hexblade: "uncommon" })).toEqual([true, true, false, false, false]);
    expect(known({ hexblade: "epic" })).toEqual([true, true, true, true, false]);
    expect(itemLadder("golem_core", { found: {}, items: { "golem_core:rare:1": 2, "golem_core:epic:3": 1, "hexblade:rare:1": 9 } }).owned).toBe(3);
  });
});

it("every name on the strip can be written", () => {
  for (const id of DECKABLE_UNIT_IDS) expect(canWrite(getUnitDef(id).name), id).toBe(true);
});

describe("the bar over the field on a phone", () => {
  it.each(["Wave 9", "Wave 54", "Wave 100", "Wave 188"])("%s has room between a horde and a warband of a dozen", (now) => {
    const { w, foes, ours } = tagsOf(23, 12, now, true);
    expect(textWidth(foes) + 2).toBeLessThanOrEqual(w);
    expect(textWidth(ours) + 2).toBeLessThanOrEqual(w);
    expect(2 * w + textWidth(now, "bold")).toBeLessThanOrEqual(149);
  });
  it("is as it was with a clock", () => expect(tagsOf(4, 4, "1:25", false)).toEqual({ w: 52, foes: "Enemy \u00b7 4", ours: "You \u00b7 4" }));
});
