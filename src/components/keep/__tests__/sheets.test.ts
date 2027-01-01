// What the board, the War Table, the Profile and the Settings promise at every
// window: whatever the game can put on them fits, every letter of it is one we
// can write, and nothing lies on anything else.

import { describe, expect, it, vi } from "vitest";
import { offerOf, pointsWords, SHUT_GATE, SHUT_WORDS } from "@/components/commander/useWarTable";
import { canWrite, textWidth, wrapText } from "@/components/pixel/font";
import { NO_TITLES } from "@/components/profile/useProfile";
import { CHEST_LABEL } from "@/meta/economy";
import { cardName } from "@/components/shop/goods";
import { VERSION } from "@/components/settings/useSettings";
import { ITEM_LINES } from "@/data/items";
import { DECKABLE_UNIT_IDS, UNITS } from "@/data/units";
import { TITLES } from "@/meta/bestiaryRewards";
import { BRANCH_IDS, buyTalent, commanderXpForNext, commanderXpIntoLevel, COMMANDER_LEVEL_CAP, SPELLS, TALENTS, talentPointsForLevel, totalCommanderXpForLevel, type SpellId } from "@/meta/commander";
import type { ChestTier } from "@/meta/economy";
import { REPLAYABLE_GUIDES, welcomeQuest } from "@/meta/guides";
import { rollDailyBoard, type ActiveQuest, type QuestNotice } from "@/meta/quests";
import { rollWeeklyBoard, SAGA_THEMES, type WeeklyQuest } from "@/meta/questCycles";
import { rollChest } from "@/meta/rewards";
import { MAX_USERNAME_LENGTH } from "@/state/persistence";
import { getSettings } from "@/state/settings";
import { lootPlan } from "../KeepLoot";
import { gapAt } from "../NameField";
import { acceptedSheet, BARE, boardFit, contractSheet, hang, headRoom, offerSheet, PAD, relicPlan, sagaSheet, sheetPlan, SURE, sweepSheet, type SheetDef } from "../questPlan";
import { segSpots, settingsFit, settingsPlan, SLIDER, titleFace, titleRoom, type Line, type SettingsNow } from "../settingsPlan";
import { stampWidth } from "../sheetArt";
import { BRANCHES_H, branchLabel, branchWidth, detailPlan, EDGES, FRAME_PIC, ICON, iconGrid, OPENING, PAGE, pairFit, PLATE_H, RESPEC, RESPEC_COINS, RESPEC_SURE, RESPEC_W, spellPlan, standAt, TABLE_PIC, talentName, titlePlan } from "../sheetFit";
import { fitPage } from "../fit";
import { FRESH, freshPlan } from "../freshPlan";
import { pages as tabs, reach } from "./helpers";

vi.mock("@/engine/Renderer", () => ({ renderPortrait: () => {} }));

/** The sheets lie over the whole window, tab bar and all. */
const pages = tabs.map(({ name, k, w, h }) => ({ name, page: fitPage(k, w, h) }));

interface Rect { x: number; y: number; w: number; h: number }
const meet = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const fits = (L: readonly string[], w: number, face: "body" | "narrow" | "bold" = "body") => L.every((l) => canWrite(l) && textWidth(l, face) <= w);
/** What doesn't hold, by name, so one failure doesn't hide the others. */
const wrong: string[] = [];
const check = (ok: boolean, who: string) => { if (!ok && wrong.length < 12) wrong.push(who); };
const none = () => { expect(wrong.splice(0)).toEqual([]); };

// --- the board --------------------------------------------------------------

const everyone = { unlockedUnits: DECKABLE_UNIT_IDS, seenEnemies: Object.keys(UNITS), endlessUnlocked: true, tiersUnlocked: true } as unknown as Parameters<typeof rollWeeklyBoard>[1];
const DAILY: QuestNotice[] = [];
for (let day = 0; day < 700; day++) DAILY.push(...rollDailyBoard(day, day % 3, everyone));
const WEEKLY: WeeklyQuest[] = [];
for (let week = 0; week < 300; week++) WEEKLY.push(...rollWeeklyBoard(week, everyone));
const taken = (q: QuestNotice, done: boolean): ActiveQuest => ({ ...q, progress: done ? q.goal : 0 });
const SHEETS: SheetDef[] = [
  ...[welcomeQuest(), ...DAILY.map((q) => taken(q, false))].flatMap((q) => [acceptedSheet({ ...q, progress: 0 }, false), acceptedSheet({ ...q, progress: 0 }, true), acceptedSheet({ ...q, progress: q.goal }, false)]),
  ...DAILY.flatMap((q) => [offerSheet(q, true), offerSheet(q, false)]),
  ...WEEKLY.flatMap((q) => [contractSheet(q, false), contractSheet({ ...q, progress: q.goal }, false), contractSheet({ ...q, progress: q.goal }, true)]),
  sweepSheet([true, false, false], false, false), sweepSheet([true, true, true], false, true), sweepSheet([true, true, true], true, false),
  ...SAGA_THEMES.flatMap((t) => [...t.stages, null].flatMap((stage, i) => [0, stage?.goal ?? 0].map((progress) => sagaSheet({ month: 0, stage: i, progress }, t)))),
];
const boards = pages.map(({ name, page }) => ({ name, page, fit: boardFit(page) }));

describe("the notice board", () => {
  it("hangs in every window with room for its name and a fortune", () => {
    for (const { name, page, fit } of boards) {
      check(fit.x >= 0 && fit.y >= 0 && fit.x + fit.w <= page.view && fit.y + fit.h <= page.rows, `outside ${name}`);
      check(fit.sheet >= 150 && fit.body.h >= 180, `cramped in ${name}: ${fit.sheet} by ${fit.body.h}`);
      check(headRoom(fit, "9,999,999") >= 5, `purse in ${name}`);
      check(fit.colAt(0) >= 2 && fit.colAt(fit.per - 1) + fit.sheet + 3 <= fit.body.w, `columns in ${name}`);
    }
    none();
  });

  it("has room on a sheet for every quest there is, in every state", () => {
    const widths = [...new Set(boards.flatMap(({ fit }) => [fit.sheet, Math.min(fit.colAt(fit.per - 1) + fit.sheet - fit.colAt(0), 240)]))];
    const seen = new Set<string>();
    for (const w of widths) {
      for (const q of SHEETS) {
        const key = JSON.stringify([w, { ...q, id: "", seed: 0 }]);
        if (seen.has(key)) continue;
        seen.add(key);
        const p = sheetPlan(q, w);
        const who = `${q.title}: ${q.ask} (${q.stamp?.[0]}, ${w})`;
        const max = w - PAD * 2;
        check(fits([...p.lore, ...p.ask, ...p.where], max), `words of ${who}`);
        check(fits(p.title, max - (q.stamp ? stampWidth(q.stamp[0]) : (q.dots?.length ?? 0) * 8)), `title of ${who}`);
        check(!q.stamp || canWrite(q.stamp[0]), `stamp of ${who}`);
        const end = Math.max(PAD, ...p.pay.map(({ x, s }) => x + 12 + textWidth(s)));
        check(end <= w - PAD && p.pay.every(({ s }) => canWrite(s)), `pay of ${who}`);
        check(p.acts.every((a) => a.x >= PAD && a.x + a.w <= w - 3 && canWrite(a.label) && textWidth(a.label, "bold") <= a.w - 8), `buttons of ${who}`);
        const left = Math.min(w, ...p.acts.map((a) => a.x));
        const row = p.pay.length > 0 && p.acts.length > 0 && Math.abs(p.at.pay - p.at.act) < 8;
        check(!row || end + 3 <= left, `pay under the button of ${who}`);
        check(!p.question || p.question.x + textWidth(SURE.words) + 3 <= left, `question of ${who}`);
        if (q.count) check(max - textWidth(`${q.count[1].toLocaleString("en-US")} / ${q.count[1].toLocaleString("en-US")}`) - 5 >= 40, `bar of ${who}`);
      }
    }
    none();
    expect(seen.size).toBeGreaterThan(500);
  });

  it("never hangs one over another", () => {
    for (const { name, fit } of boards) {
      for (let i = 0; i < 40; i++) {
        const day = DAILY.slice(i * 4, i * 4 + 4);
        for (const tab of ["daily", "weekly", "monthly"] as const) {
          for (const n of [0, 1, 3]) {
            const h = hang(fit, {
              tab, accepted: day.slice(0, n).map((q, j) => acceptedSheet(taken(q, j === 1), j === 0)), offers: i % 5 ? day.slice(n).map((q) => offerSheet(q, n < 3)) : [],
              contracts: WEEKLY.slice(i * 3, i * 3 + 3).map((q) => contractSheet(q, false)), saga: sagaSheet({ month: 0, stage: 0, progress: 0 }, SAGA_THEMES[i % SAGA_THEMES.length]),
            });
            const all: Rect[] = [
              ...h.sheets.map(({ x, y, plan }) => ({ x, y, w: plan.w, h: plan.h })),
              ...h.heads.map((l) => ({ x: l.x, y: l.y, w: l.w, h: l.note && textWidth(l.s) + 6 + textWidth(l.note) > l.w ? 16 : 7 })),
              ...(h.bare ? [{ ...h.bare, h: wrapText(BARE, h.bare.w).length * 9 }] : []),
            ];
            const who = `${tab}, ${n} accepted, ${name}`;
            all.forEach((a, j) => all.slice(j + 1).forEach((b) => check(!meet(a, b), `overlap: ${who}`)));
            check(all.every((r) => r.x >= 0 && r.x + r.w <= fit.body.w && r.y + r.h <= h.tall), `outside: ${who}`);
          }
        }
      }
    }
    expect(canWrite(BARE)).toBe(true);
    none();
  });

  it("can name every relic there is to choose", () => {
    for (const { fit } of boards) {
      const p = relicPlan(fit.colAt(fit.per - 1) + fit.sheet - fit.colAt(0));
      check(p.at(2).x + p.tile.w <= p.w - PAD + 1 && p.tile.w >= 46, `tiles ${p.w}`);
      for (const line of Object.values(ITEM_LINES)) {
        const n = cardName(line.name, p.tile.w - 3);
        check(n.lines.length <= 2 && fits(n.lines, p.tile.w - 1, n.face), `${line.name} in ${p.tile.w}`);
      }
    }
    none();
  });

  it("shows whatever comes out of a chest", () => {
    const least = Math.min(...boards.map(({ fit }) => fit.h));
    for (const tier of Object.keys(CHEST_LABEL) as ChestTier[]) {
      for (let seed = 1; seed < 400; seed++) {
        const p = lootPlan(rollChest(seed, tier, seed % 2 ? DECKABLE_UNIT_IDS : ["knight"], { forceItem: seed % 3 === 0 }), 438, 24);
        check(p.h + 18 <= least - 8, `${tier} ${seed} is ${p.h} tall`);
        check(p.items.every((i) => i.x >= 0 && i.x + 52 <= 172), `${tier} ${seed}: items`);
        check(fits(p.said.map((l) => l.s), 160), `${tier} ${seed}: ${p.said.map((l) => l.s).join(" / ")}`);
      }
    }
    none();
  });
});

// --- the War Table ----------------------------------------------------------

describe("the War Table", () => {
  const fitsIn = pages.map(({ name, page }) => ({ name, page, fit: pairFit(page, 424, TABLE_PIC, { h: 286, pic: 88 }) }));
  it("fits every window with every talent named", () => {
    for (const { name, page, fit } of fitsIn) {
      check(fit.x >= 0 && fit.y >= 0 && fit.x + fit.w <= page.view && fit.y + fit.h <= page.rows, `outside ${name}`);
      const w = fit.two ? fit.right.w - 6 : PAGE - 4;
      const cw = branchWidth(w);
      check(cw * 3 + 6 <= w, `branches in ${name}`);
      if (fit.two) check(26 + EDGES + BRANCHES_H <= fit.foot, `the tree runs into the foot in ${name}`);
      check(fit.foot - fit.under - 1 - PLATE_H >= 120, `${fit.foot - fit.under - 1 - PLATE_H} rows to read in ${name}`);
      for (const t of TALENTS) {
        const L = talentName(t.name, cw);
        check(L.length <= 2 && fits(L, cw - 3, "narrow"), `${t.name} in ${cw}`);
      }
      for (const id of BRANCH_IDS) {
        const { s, face } = branchLabel(id, cw);
        check(14 + textWidth(s, face) <= cw - 1, `${s} in ${cw}`);
      }
      const done = fit.right.w - RESPEC_W - 9;
      check(textWidth("DONE", "bold") <= done - 10, `Done in ${name}`);
    }
    expect(textWidth(RESPEC, "bold") + 16 + textWidth(RESPEC_COINS, "bold")).toBeLessThanOrEqual(RESPEC_W - 8);
    expect(textWidth(RESPEC_SURE, "bold")).toBeLessThanOrEqual(RESPEC_W - 8);
    none();
  });

  it("says what each talent does and what it needs", () => {
    for (const t of TALENTS) {
      for (const points of [0, 1, 40]) {
        for (const alloc of [{}, { [t.id]: t.maxRanks }]) {
          const o = offerOf(t, alloc, points);
          for (const w of [PAGE - 6, PAGE - 8]) {
            const p = detailPlan(t, o, w);
            const name = 8 + textWidth(t.name) + 6 + textWidth(p.ranks);
            check(fits([...p.text, ...p.gate], w - 12) && canWrite(t.name), `${t.name}: words`);
            check(name + (p.tag === "beside" ? 12 + textWidth("KEYSTONE", "narrow") : 0) <= w - 3, `${t.name}: name`);
            check((p.button === null) === (o.gate !== null), `${t.name}: button or gate`);
          }
          check(textWidth(o.label.toUpperCase(), "bold") <= PAGE - 40, o.label);
        }
      }
    }
    none();
  });

  it("offers the same as before: gated, dear, maxed or yours to learn", () => {
    const root = TALENTS.find((t) => t.tier === 0)!;
    const deep = TALENTS.find((t) => t.branch === root.branch && t.tier === 3)!;
    expect(offerOf(root, {}, 1)).toMatchObject({ gate: null, buyable: true, label: "Learn (1 pt)" });
    expect(offerOf(root, {}, 0)).toMatchObject({ gate: null, buyable: false, label: "No points" });
    expect(offerOf(deep, {}, 1).gate).toContain("Requires 8 points in");
    let alloc = {};
    for (let i = 0; i < root.maxRanks; i++) alloc = buyTalent(alloc, root.id);
    expect(offerOf(root, alloc, 20)).toMatchObject({ gate: null, buyable: false, label: "Maxed" });
  });

  it("shut for now: every talent can be read, none learnt, and the points are still counted", () => {
    for (const t of TALENTS) {
      const o = offerOf(t, { [t.id]: 1 }, 19, true);
      expect(o).toMatchObject({ ranks: 1, buyable: false, gate: SHUT_GATE });
      for (const w of [PAGE - 6, PAGE - 8]) {
        const p = detailPlan(t, o, w);
        check(p.button === null && fits([...p.text, ...p.gate], w - 12), `${t.name}: words`);
      }
    }
    expect(pointsWords(19, 19, true)).toBe(SHUT_WORDS);
    check(fits([SHUT_WORDS], PAGE - 24), SHUT_WORDS);
    check(fits(spellPlan([], PAGE - 10, `${SHUT_WORDS}.`).none, PAGE - 10), "spells");
    none();
  });

  it("has room for any level, points and spells", () => {
    for (let level = 1; level <= COMMANDER_LEVEL_CAP; level++) {
      const xp = totalCommanderXpForLevel(level);
      const need = commanderXpForNext(xp);
      const s = need === null ? "MAX" : `${need.toLocaleString("en-US")} / ${need.toLocaleString("en-US")} XP`;
      check(PAGE - 14 - textWidth(s) - 5 >= 60 && commanderXpIntoLevel(xp) === 0, `level ${level}: ${s}`);
      const total = talentPointsForLevel(level);
      for (const free of [0, 1, total]) check(fits([pointsWords(free, total)], PAGE - (free ? 20 : 12)), pointsWords(free, total));
    }
    const all = Object.keys(SPELLS) as SpellId[];
    for (const open of [[], all.slice(0, 1), all]) {
      const p = spellPlan(open, PAGE - 10);
      check(fits(p.none, PAGE - 10) && p.chips.every((c) => c.x + c.w <= PAGE - 10 && c.y + 13 <= p.h), `spells ${open}`);
    }
    none();
  });
});

// --- the Profile ------------------------------------------------------------

describe("the Profile", () => {
  it("stands every unit wholly in the frame", () => {
    for (const id of DECKABLE_UNIT_IDS) {
      const r = reach(id);
      const at = standAt(r.up, [r.left, r.right]);
      const foot = FRAME_PIC[0] - at.up;
      check(foot - r.up >= OPENING.y && foot <= OPENING.y + OPENING.h, `${id}: rows ${foot - r.up} to ${foot}`);
      check(at.x - r.left >= OPENING.x && at.x + r.right < OPENING.x + OPENING.w, `${id}: columns ${at.x - r.left} to ${at.x + r.right}`);
    }
    none();
  });

  it("fits every window, whatever has been earned", () => {
    const earned = Object.values(TITLES).map(({ id, label }) => ({ id, label }));
    for (const { name, page } of pages) {
      const fit = pairFit(page, 420, FRAME_PIC, { h: 286, pic: FRAME_PIC[0] });
      check(fit.x >= 0 && fit.y >= 0 && fit.x + fit.w <= page.view && fit.y + fit.h <= page.rows, `outside ${name}`);
      check(fit.foot - fit.under >= 110, `${fit.foot - fit.under} rows to read in ${name}`);
      const g = iconGrid(DECKABLE_UNIT_IDS.length, fit.two ? fit.right.w - 10 : PAGE - 10);
      DECKABLE_UNIT_IDS.forEach((_, i) => check(g.at(i).x >= 0 && g.at(i).x + ICON.w <= (fit.two ? fit.right.w - 10 : PAGE - 10) && g.at(i).y + ICON.h <= g.h, `icon ${i} in ${name}`));
    }
    const p = titlePlan(earned, NO_TITLES, PAGE - 10);
    expect(p.chips.length).toBe(earned.length + 1);
    check(p.chips.every((c) => canWrite(c.s) && c.x + c.w <= PAGE - 10), "titles");
    p.chips.forEach((a, i) => p.chips.slice(i + 1).forEach((b) => check(!meet({ ...a, h: 13 }, { ...b, h: 13 }), `${a.s} on ${b.s}`)));
    check(fits(titlePlan([], NO_TITLES, PAGE - 10).none, PAGE - 10), NO_TITLES);
    none();
  });

  it("writes the longest name there can be, and finds the letter tapped", () => {
    expect(textWidth("W".repeat(MAX_USERNAME_LENGTH))).toBeLessThanOrEqual(PAGE - 10 - 12);
    expect(gapAt("Champion", -4)).toBe(0);
    expect(gapAt("Champion", 999)).toBe(8);
    for (let i = 0; i <= 8; i++) expect(gapAt("Champion", textWidth("Champion".slice(0, i)))).toBe(i);
  });
});

// --- the fresh start --------------------------------------------------------

describe("the plate of the fresh start", () => {
  it("has room for its words, and whole in every window", () => {
    const { room, paras, actY, h } = freshPlan();
    for (const p of paras) check(fits(p.L, room), `words: ${p.L[0]}`);
    check(fits([FRESH.title, FRESH.act], FRESH.w - FRESH.pad * 2 - 12, "bold"), "title");
    check(actY + FRESH.button < h, "button");
    for (const { name, page } of pages) check(h + 8 <= page.rows && FRESH.w + 4 <= page.view, `outside ${name}`);
    none();
  });
});

// --- the Settings -----------------------------------------------------------

describe("the Settings", () => {
  const guides = REPLAYABLE_GUIDES.map(({ id, title }, i) => ({ id, title, seen: i % 2 === 0 }));
  const calm: SettingsNow = { s: getSettings(), copied: "no", restoring: false, restoreError: "", restoreArmed: false, resetArmed: false, open: false, guides };
  const NOW: SettingsNow[] = [
    calm, { ...calm, copied: "yes", open: true, resetArmed: true }, { ...calm, copied: "manual", restoring: true, restoreArmed: true },
    { ...calm, restoring: true, restoreError: "That backup is from a newer version of the game. Update first.", open: true },
    { ...calm, restoring: true, restoreError: "That backup is from before everyone started afresh. It can't be used any more.", open: true },
  ];
  const wordsFit = (l: Line): boolean => {
    switch (l.kind) {
      case "head": return fits([l.s], l.w - 10);
      case "note": return fits(l.L, l.w);
      case "button": return l.plain ? l.L.length <= 2 && fits(l.L, l.w - 8) : l.L.length === 1 && fits(l.L, l.w - 6, "bold");
      case "guide": return fits([l.title], titleRoom(l.w), titleFace(l.title, l.w));
      case "set": {
        const from = l.control.kind === "toggle" ? l.w - 34 : l.control.kind === "slider" ? l.w - SLIDER.w - 5 : segSpots(l.control.options, l.w)[0].x;
        return fits([l.label], from - 9) && fits(l.small, from - 9, "narrow");
      }
      default: return true;
    }
  };
  it("fit every window, whatever is open on them", () => {
    for (const { name, page } of pages) {
      const fit = settingsFit(page);
      check(fit.x >= 0 && fit.y >= 0 && fit.x + fit.w <= page.view && fit.y + fit.h <= page.rows && fit.body.h >= 130, `outside ${name}`);
      for (const [i, now] of NOW.entries()) {
        const { lines, tall } = settingsPlan(now, fit);
        lines.forEach((l, j) => {
          const who = `${l.kind} ${"id" in l ? l.id : "label" in l ? l.label : ""} (${i}, ${name})`;
          check(l.x >= 0 && l.x + l.w <= fit.body.w - 3 && l.y + l.h <= tall, `outside: ${who}`);
          check(wordsFit(l), `words: ${who}`);
          for (const m of lines.slice(j + 1)) check(!meet(l, m), `${who} on ${m.kind}`);
        });
      }
    }
    none();
  });

  it("hold every switch there is", () => {
    const { lines } = settingsPlan(calm, settingsFit(pages[6].page));
    const ids = lines.flatMap((l) => (l.kind === "set" ? [l.control.id] : []));
    expect(new Set(ids).size).toBe(ids.length);
    // Not a switch: whether the "running slowly?" offer was answered.
    expect([...ids, "lowGfxOffered"].sort()).toEqual(Object.keys(getSettings()).sort());
    expect(canWrite(VERSION)).toBe(true);
  });
});
