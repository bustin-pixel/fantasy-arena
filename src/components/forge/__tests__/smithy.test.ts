// The Smithy's rules that a screenshot can't hold: every piece in the game has
// its art, everything he or a panel can say can be written, the page works in
// any window, and each job's sounds, blows and flights keep to one timetable.

import { describe, expect, it } from "vitest";
import type { ItemSlot } from "@/types";
import { canWrite, glyph, textWidth, wrapText, type Face } from "@/components/pixel/font";
import { bubbleSize } from "@/components/pixel/kit";
import { describeItemKey, ITEM_LINES, ITEM_QUALITIES, makeItemKey } from "@/data/items";
import { getUnitDef, UNITS } from "@/data/units";
import { GUIDES } from "@/meta/guides";
import { SMITH_BARKS } from "@/screens/smithBarks";
import { forgeFold, planForgeAll, type ForgeOutcome } from "@/meta/blacksmith";
import { STARMETAL_PRICE } from "@/meta/economy";
import { SMITH_BRANCH_IDS, SMITH_BRANCHES, SMITH_LEVEL_CAP, SMITH_TALENTS, SMITH_XP_CAP, smithTalentsOf } from "@/meta/smith";
import { detailPlan } from "@/components/keep/sheetFit";
import { BADGE_W, badgeAt, DETAIL_H, SMITH_PAGE, smithOffer, smithSays } from "../SmithTalents";
import type { SmithAct } from "../act";
import { DEFAULT_SAVE, type PlayerSave } from "@/state/persistence";
import { PIECE, pieceAt } from "../art";
import { CELL, CELL_ROW, fitForge, forgeLayout, RACKS, RAIL, ROOM, SERVICES, STRIP, UP, W, WING } from "../layout";
import { forgeOdds, resultOf, runOdds } from "../odds";
import { commissionLayout, forgeOffer, stock, stockWords } from "../panels";
import { bySlot, racksDuring } from "../racks";
import { CANDLES, FIRE, HEAD, LAMPS, PIECES, POSE, SHAKE, SMITH, STRIKE, WIDE_CANDLES, WIDE_LAMPS } from "../sheets";
import { AT_REST, beatsFor, beatsOf, FPS, idleMood, lightsAt, MOST_BLOWS, moodAt, neckFrame, pickPieces, revealMs, strikeFrame, turn, WORK, type Mood } from "../smith";

const lines = Object.keys(ITEM_LINES);
// Not a literal, because the project has no Node types.
const { readFileSync } = await import("node:fs" as string);
/** Width and height from a PNG's header. */
const size = (name: string) => {
  const b = readFileSync(`public/sprites/forge/smithy/${name}.png`);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
};

describe("the art", () => {
  it("has a picture for every item in the game, relics too", () => {
    expect(lines.filter((id) => pieceAt(id) < 0)).toEqual([]);
    expect(new Set(PIECES).size).toBe(PIECES.length);
  });

  it("is the size the code cuts it up by", () => {
    expect(size("items")).toEqual({ w: PIECE * PIECES.length, h: PIECE * 4 });
    expect(size("fire")).toEqual({ w: FIRE.w * 10, h: FIRE.h * 2 });
    expect(size("lamps")).toEqual({ w: LAMPS.w, h: LAMPS.h * 4 });
    expect(size("candles")).toEqual({ w: CANDLES.w, h: CANDLES.h * 4 });
    expect(size("wide_lamps")).toEqual({ w: WIDE_LAMPS.w, h: WIDE_LAMPS.h * 4 });
    expect(size("wide_candles")).toEqual({ w: WIDE_CANDLES.w, h: WIDE_CANDLES.h * 4 });
    expect(size("room")).toEqual({ w: W, h: ROOM });
    expect(size("wide")).toEqual({ w: W + 2 * WING, h: ROOM + UP });
    // The lights are flames only. A patch the size of a wall makes the room flicker.
    expect(Math.max(LAMPS.w * LAMPS.h, CANDLES.w * CANDLES.h)).toBeLessThan(120);
    expect([WIDE_LAMPS.w, WIDE_CANDLES.w]).toEqual([W + 2 * WING, W + 2 * WING]);
    const smith = size("smith");
    expect(smith.w).toBe(SMITH.w * 8);
    expect(Math.max(...STRIKE, ...HEAD, ...SHAKE, ...Object.values(POSE))).toBeLessThan((smith.h / SMITH.h) * 8);
  });
});

describe("the words", () => {
  it("can all be written in the pixel typeface", () => {
    const said = [
      ...lines.flatMap((id) => [
        ITEM_LINES[id].name,
        ITEM_LINES[id].desc,
        ...ITEM_QUALITIES.flatMap((q) => [1, 2, 3].flatMap((s) => describeItemKey(makeItemKey(id, q, s)))),
      ]),
      ...Object.values(UNITS).map((d) => d.name),
      ...Object.values(SMITH_BARKS).flat(),
      ...lines.flatMap((id) => ITEM_QUALITIES.flatMap((q) => [1, 2, 3].flatMap((st) => [false, true].map((on) => forgeOdds({ ...DEFAULT_SAVE, starmetal: 1 }, makeItemKey(id, q, st), on)?.text ?? "")))),
      runOdds(DEFAULT_SAVE, planForgeAll({ items: { "soldiers_blade:rare:1": 8, "soldiers_blade:rare:3": 2 }, loadouts: {}, gold: 9999, soulShards: 0 })),
      ...SMITH_TALENTS.flatMap((t) => [t.name, t.description, smithOffer(t, DEFAULT_SAVE.smith).gate ?? "", smithOffer(t, DEFAULT_SAVE.smith).label]),
      ...SMITH_BRANCH_IDS.flatMap((b) => [SMITH_BRANCHES[b].label, SMITH_BRANCHES[b].blurb]),
      ...[1, 2, 20].flatMap((l) => [0, 1, 4].map((free) => smithSays(free, l))),
      "\u2212 + \u00d7 \u00b7 \u2192 , . ? ( ) :",
    ];
    expect(said.filter((s) => !canWrite(s))).toEqual([]);
  });

  it("names every item in bold letters that can be read, inside its panel", () => {
    // A letter with a gap in it keeps one in bold: an m once came out a solid block.
    const gaps = (ch: string, face: Face) => {
      const on = new Set(glyph(ch, face).px.map(([x, y]) => `${x},${y}`));
      return glyph(ch, face).px.filter(([x, y]) => !on.has(`${x + 1},${y}`) && [...Array(8).keys()].some((d) => on.has(`${x + 2 + d},${y}`))).length;
    };
    for (const ch of "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz") if (gaps(ch, "body") > 2) expect(gaps(ch, "bold"), ch).toBeGreaterThan(0);
    for (const id of lines) {
      const rows = wrapText(ITEM_LINES[id].name, 113, "bold");
      expect(rows.length, id).toBeLessThanOrEqual(2);
      for (const r of rows) expect(textWidth(r, "bold"), r).toBeLessThanOrEqual(113);
    }
  });

  it("fit his bubble beside his face", () => {
    for (const line of Object.values(SMITH_BARKS).flat()) {
      const rows = wrapText(line, 64);
      expect(rows.length, line).toBeLessThanOrEqual(4);
      expect(bubbleSize(rows).w, line).toBeLessThanOrEqual(W - 2 - 119);
    }
  });
});

describe("his talents", () => {
  const says = smithTalentsOf("steady")[0];
  it("fit a phone's window without scrolling, and nothing changes the page's height", () => {
    expect(SMITH_PAGE.w).toBeLessThanOrEqual(W - 8);
    expect(SMITH_PAGE.h).toBeLessThanOrEqual(332); // 390 x 664, Safari with its bars
    for (const t of SMITH_TALENTS) for (let ranks = 0; ranks <= t.maxRanks; ranks++) {
      const smith = { ...DEFAULT_SAVE.smith, xp: SMITH_XP_CAP, talents: { [t.id]: ranks } };
      expect(detailPlan(t, smithOffer(t, smith), SMITH_PAGE.w - 10).h, t.id).toBeLessThanOrEqual(DETAIL_H);
    }
  });
  it("say what can be done about each", () => {
    const at = (xp: number, talents = {}) => smithOffer(says, { ...DEFAULT_SAVE.smith, xp, talents });
    expect(at(0)).toMatchObject({ gate: null, buyable: false, label: "No points" });
    expect(at(SMITH_XP_CAP)).toMatchObject({ gate: null, buyable: true, label: "Teach (1 pt)" });
    expect(at(SMITH_XP_CAP, { [says.id]: says.maxRanks })).toMatchObject({ buyable: false, label: "Maxed" });
    expect(smithOffer(smithTalentsOf("master").slice(-1)[0], { ...DEFAULT_SAVE.smith, xp: SMITH_XP_CAP }).gate).toBe("Needs 6 points in Master's Work");
  });
  it("leave his plate room for any level, and it stays clear of HOME in the lowest scene", () => {
    for (let l = 1; l <= SMITH_LEVEL_CAP; l++) expect(4 + textWidth("Smith") + 4 + textWidth(String(l)) + 4).toBeLessThanOrEqual(BADGE_W);
    for (const [w, h] of [[320, 480], [390, 664], [390, 844], [844, 390], [1920, 1080]]) {
      const fit = fitForge(w, h, 1);
      expect(badgeAt(forgeLayout(fit, { weapon: 4, armor: 4, trinket: 4 }).scene), `${w}x${h}`).toBeGreaterThan(24);
    }
  });
});

describe("the page", () => {
  const FULL_BAG = { weapon: 12, armor: 9, trinket: 14 };
  const page = (w: number, h: number, dpr: number, bag: Record<ItemSlot, number> = FULL_BAG) => {
    const fit = fitForge(w, h, dpr);
    return { ...fit, ...forgeLayout(fit, bag) };
  };

  it("matches the approved mockup at a phone's full height", () => {
    const p = page(390, 844, 3);
    expect(p).toMatchObject({ k: 2, cols: W, view: W, rows: 422, top: 0, scene: ROOM, mid: 0, pinned: true });
    expect(p.all).toEqual({ x: 4, w: 101 });
    expect(p.commission).toEqual({ x: 108, w: 83 });
    expect([p.racks[0].x, p.racks[0].per]).toEqual([4, 5]);
    expect([0, 1, 2, 3, 4].map((i) => p.racks[0].at(i).x)).toEqual([0, 37, 75, 113, 151]);
  });

  it("fills every window, edge to edge, with nothing cut off or overlapping", () => {
    for (let w = 300; w <= 3840; w += w < 1400 ? 37 : 211) {
      for (let h = 360; h <= 2160; h += h < 1100 ? 53 : 197) {
        for (const dpr of [1, 1.25, 1.5, 2, 3]) {
          const p = page(w, h, dpr);
          const at = `${w}x${h} at ${dpr}`;
          expect(p.cols * p.k, at).toBeGreaterThanOrEqual(w - 0.5);
          expect(p.view * p.k, at).toBeLessThanOrEqual(w + 0.5);
          expect(p.view, at).toBeGreaterThanOrEqual(W);
          expect(p.mid, at).toBeGreaterThanOrEqual(0);
          expect(p.scene + RAIL + STRIP + p.under, at).toBeGreaterThanOrEqual(p.rows);
          // Kept still, the forge and the services always leave the racks two rows.
          if (p.pinned) expect(p.rows - p.scene - RAIL - STRIP, at).toBeGreaterThanOrEqual(RACKS + 2 * CELL.h);
          // He, the anvil and the bubble are never cropped away.
          expect(p.top, at).toBeGreaterThanOrEqual(-UP);
          expect(p.top, at).toBeLessThanOrEqual(22);
          expect(p.top + p.scene, at).toBeGreaterThanOrEqual(160);
          expect(p.all.x, at).toBeGreaterThanOrEqual(0);
          expect(p.commission.x, at).toBeGreaterThan(p.all.x + p.all.w);
          expect(p.commission.x + p.commission.w, at).toBeLessThanOrEqual(p.view);
          p.racks.forEach((r, i) => {
            expect(r.x, at).toBeGreaterThanOrEqual(0);
            expect(r.x + r.w, at).toBeLessThanOrEqual(p.view);
            expect(r.y, at).toBeGreaterThanOrEqual(0);
            expect(r.y + r.h, at).toBeLessThanOrEqual(p.under);
            const last = r.at(FULL_BAG[r.slot] - 1);
            expect(last.y + CELL.h, at).toBeLessThanOrEqual(r.h);
            expect(r.at(r.per - 1).x + CELL.w, at).toBeLessThanOrEqual(r.w);
            expect(r.at(1).x, at).toBeGreaterThan(CELL.w);
            const next = p.racks[i + 1];
            if (next) expect(next.y >= r.y + r.h || next.x >= r.x + r.w, at).toBe(true);
          });
        }
      }
    }
    expect(CELL_ROW).toBeGreaterThan(CELL.h);
    expect(STRIP).toBeGreaterThan(SERVICES + 26);
  });

  it("hides empty racks, and leaves room for the words when all are", () => {
    expect(page(390, 844, 3, { weapon: 3, armor: 0, trinket: 1 }).racks.map((r) => r.slot)).toEqual(["weapon", "trinket"]);
    const bare = page(390, 844, 3, { weapon: 0, armor: 0, trinket: 0 });
    expect(bare.racks).toEqual([]);
    expect(bare.words.x + bare.words.w).toBeLessThanOrEqual(W);
  });

  it("keeps the commission book on a phone's screen, with its buttons", () => {
    for (const [w, h] of [[390, 844], [390, 664], [375, 667], [412, 915], [1280, 800], [1920, 950], [526, 769]]) {
      const fit = fitForge(w, h, 1.5);
      const book = commissionLayout(fit);
      expect(book.h, `${w}x${h}`).toBeLessThanOrEqual(fit.rows);
      expect(book.W, `${w}x${h}`).toBeLessThanOrEqual(fit.view);
      expect(book.shelves.flatMap((s) => s.lines)).toHaveLength(19);
    }
  });

  it("tells how many of a pattern you have, plain ones and upgraded ones apart", () => {
    const say = (items: Record<string, number>) => stockWords(stock(items, "hexblade"));
    const [plain, starred, epic] = [makeItemKey("hexblade", "uncommon", 1), makeItemKey("hexblade", "uncommon", 2), makeItemKey("hexblade", "epic", 1)];
    expect(say({})).toBe("None in your bag now");
    expect(say({ [makeItemKey("soldiers_blade", "rare", 1)]: 5 })).toBe("None in your bag now");
    expect(say({ [plain]: 3 })).toBe("Owned \u00d73");
    expect(say({ [plain]: 1, [starred]: 2, [epic]: 1 })).toBe("Owned \u00d71 \u00b7 3 more upgraded");
    expect(say({ [epic]: 1 })).toBe("Owned \u00d71 \u00b7 upgraded");
    expect(say({ [starred]: 2, [epic]: 2 })).toBe("Owned \u00d74 \u00b7 all upgraded");
  });
});

describe("the smith's timetable", () => {
  const DOWN = STRIKE[16];
  it("plays the approved swing, and any number of blows, landing each on time", () => {
    // Three blows with the full draw before the last is the picked film itself.
    for (let i = 0; i < STRIKE.length; i++) expect(strikeFrame(i / FPS, 3, 0.4)).toBe(STRIKE[i]);
    expect(STRIKE.filter((f) => f === DOWN)).toHaveLength(3);
    for (let n = 1; n <= 8; n++) {
      for (const wind of n > 1 ? [0, 0.4, 0.8] : [0]) {
        const at = `${n} blows, ${wind}`;
        const hits = Array.from({ length: n }, (_, i) => 0.8 + 0.75 * i + (i === n - 1 ? wind : 0));
        for (const h of hits) expect(strikeFrame(h, n, wind), at).toBe(DOWN);
        const seen = Array.from({ length: Math.round((hits[n - 1] + 1.4) * FPS) }, (_, i) => strikeFrame(i / FPS, n, wind));
        // The hammer touches the anvil for each of them and no more often.
        expect(seen.filter((f, i) => f === DOWN && seen[i - 1] !== DOWN), at).toHaveLength(n);
        // Every frame follows on from the one before it: nothing is jumped.
        const next = new Set(STRIKE.slice(1).map((f, i) => `${STRIKE[i]}>${f}`));
        for (let i = 1; i < seen.length; i++) if (seen[i] !== seen[i - 1]) expect(next.has(`${seen[i - 1]}>${seen[i]}`), `${at}: ${seen[i - 1]}>${seen[i]}`).toBe(true);
        expect(strikeFrame(hits[n - 1] + 9, n, wind)).toBe(STRIKE[STRIKE.length - 1]);
      }
    }
  });

  it("takes longer over better work, up to ten seconds for a legendary", () => {
    const whole = (q: keyof typeof WORK) => beatsOf("craft", 1, q).landed;
    expect(whole("rare")).toBeCloseTo(4.6, 0.5);
    expect(whole("epic")).toBeCloseTo(7, 0.5);
    expect(whole("legendary")).toBeGreaterThan(9.7);
    expect(whole("legendary")).toBeLessThan(10.3);
    expect(["uncommon", "rare", "epic", "legendary"].map((q) => beatsOf("craft", 1, q as "rare").hits.length)).toEqual([2, 3, 5, 8]);
    // By the piece being made: two rare \u2605\u2605\u2605 make an epic.
    const craft = { kind: "craft", fromKey: "soldiers_blade:rare:3", toKey: "soldiers_blade:epic:1" } as const;
    expect(beatsFor(craft)).toEqual(beatsOf("craft", 1, "epic"));
    // However it comes out, it takes the same time to find out.
    for (const outcome of ["made", "master", "spare", "failed", "cracked"] as const) expect(beatsFor({ ...craft, outcome })).toEqual(beatsFor(craft));
    // A masterwork, which comes out an Epic, is worked like the Rare that was ordered.
    const lucky = { kind: "craft", fromKey: "soldiers_blade:rare:2", toKey: "soldiers_blade:epic:1", outcome: "master" } as const;
    expect(beatsFor(lucky)).toEqual(beatsOf("craft", 1, "rare"));
    // Nobody who asked for less motion is made to wait for it.
    expect(beatsFor({ ...craft, toKey: "soldiers_blade:legendary:1" }, true)).toEqual(beatsOf("craft", 1, "uncommon"));
  });

  it("runs each job in order: he looks, swings, it shows, it goes home, he is free", () => {
    for (const kind of ["craft", "commission", "montage", "salvage"] as const) {
      for (const q of ITEM_QUALITIES) {
        const b = beatsOf(kind, 4, q);
        const last = b.hits[b.hits.length - 1] ?? 0;
        expect(b.reveal, kind).toBeGreaterThan(last);
        expect(b.landed, kind).toBeGreaterThanOrEqual(b.home);
        expect(b.free, kind).toBeGreaterThanOrEqual(b.landed);
        expect(b.end, kind).toBeGreaterThan(b.free);
        if (kind === "salvage") continue;
        // Time enough to turn from beaming to the work, before the hammer goes up.
        expect(b.swing * FPS, kind).toBeGreaterThanOrEqual(HEAD.length);
        // He has shouldered the hammer again before he takes another order.
        expect(moodAt(kind, b, b.free), kind).toBe("glad");
        expect(moodAt(kind, b, b.free, "failed"), kind).toBe("sorry");
      }
    }
    expect(revealMs({ kind: "montage", count: 4 })).toBe(Math.round(beatsOf("montage", 4).reveal * 1000));
    expect(beatsOf("montage", 40).hits).toHaveLength(MOST_BLOWS);
  });

  it("only ever lifts the hammer for an order", () => {
    const still = new Set<number>([...HEAD, POSE.rest, POSE.breath, POSE.blink]);
    let neck = AT_REST;
    for (let i = 0; i < 60 * FPS; i++) {
      neck = turn(neck, idleMood(i / FPS));
      expect(still.has(neckFrame(neck, i / FPS))).toBe(true);
    }
    for (const f of STRIKE.slice(1, -1)) expect(still.has(f)).toBe(false);
  });

  it("turns his head a step at a time, whatever he turns to", () => {
    const moods: Mood[] = ["glad", "look", "sorry", "rest", "sorry", "glad", "rest", "look", "glad", "sorry", "look"];
    let neck = AT_REST;
    const beside = (x: number, y: number) => {
      const ok = (row: readonly number[], wrap = false) => row.some((f, i) => f === x && (row[i + 1] === y || row[i - 1] === y || (wrap && row[(i + 1) % row.length] === y)));
      return x === y || ok(HEAD) || ok(SHAKE, true);
    };
    let was = HEAD[neck.at];
    for (const mood of moods) {
      for (const long of [5, 13, 60]) {
        for (let i = 0; i < long; i++) {
          neck = turn(neck, mood);
          const f = neck.shake ? SHAKE[Math.floor(neck.shake / 2) % SHAKE.length] : HEAD[neck.at];
          expect(beside(was, f), `${mood}: ${was} to ${f}`).toBe(true);
          was = f;
        }
      }
    }
    // He gets where he was going, and stops shaking his head.
    for (let i = 0; i < 60; i++) neck = turn(neck, "glad");
    expect([POSE.glad, POSE.gladup]).toContain(neckFrame(neck, 0));
    for (let i = 0; i < 99; i++) neck = turn(neck, "sorry");
    expect(neckFrame(neck, 0)).toBe(POSE.look);
  });

  it("has the first free forge on its shelf before its guide gives up waiting", () => {
    // The alcove only answers to the guide once the piece is standing in it.
    const pair = "ember_charm:rare:1";
    const steps = GUIDES.find((g) => g.id === "forge")!.steps({ ...DEFAULT_SAVE, items: { [pair]: 2 }, guides: { ...DEFAULT_SAVE.guides, forgeGift: pair } });
    const forging = steps.findIndex((s) => s.anchor === ".smith-forge-btn");
    expect(steps[forging + 1].anchor).toContain('data-key="ember_charm:rare:2"');
    expect(steps[forging].wait).toBeGreaterThan(beatsOf("craft").landed * 1000 + 500);
    // …and says that later ones can go wrong.
    expect(steps[forging + 1].text).toMatch(/can <b>fail<\/b>/);
  });

  it("shows a long run by six pieces spread over it, ending on the last", () => {
    const run = Array.from({ length: 23 }, (_, i) => `k${i}`);
    const shown = pickPieces(run);
    expect(shown).toHaveLength(MOST_BLOWS);
    expect(new Set(shown).size).toBe(MOST_BLOWS);
    expect(shown[MOST_BLOWS - 1]).toBe("k22");
    expect(pickPieces(run.slice(0, 4))).toEqual(run.slice(0, 4));
  });

  it("gutters the lantern and the candles apart", () => {
    const beats = Array.from({ length: 20 }, (_, i) => lightsAt(i / 10));
    expect(new Set(beats.map((b) => b.lamp)).size).toBe(5);
    expect(new Set(beats.map((b) => b.candle)).size).toBe(5);
    expect(beats.some((b) => b.lamp !== b.candle)).toBe(true);
  });
});

describe("the racks, while he works", () => {
  const EPIC2 = "soldiers_blade:epic:2";
  const EPIC3 = "soldiers_blade:epic:3";
  const start = (items: Record<string, number>): PlayerSave => ({ ...DEFAULT_SAVE, gold: 9999, soulShards: 999, items, loadouts: { knight: { weapon: EPIC2 }, archer: { weapon: EPIC2 } } });
  const run = (before: PlayerSave, outcome: ForgeOutcome) => {
    const save = { ...before, ...forgeFold(before, EPIC2, outcome) } as PlayerSave;
    const act: SmithAct = { nonce: 1, kind: "craft", fromKey: EPIC2, toKey: EPIC3, outcome, before: { items: before.items, loadouts: before.loadouts } };
    return { save, act };
  };

  it("look exactly the same however it is going to come out", () => {
    for (const items of [{ [EPIC2]: 2 }, { [EPIC2]: 5 }, { [EPIC2]: 2, [EPIC3]: 1 }] as Record<string, number>[]) {
      const views = (["made", "master", "spare", "failed", "cracked"] as const).map((o) => {
        const { save, act } = run(start(items), o);
        return JSON.stringify(racksDuring(save, act, "working"));
      });
      expect(new Set(views).size).toBe(1);
      const { save, act } = run(start(items), "made");
      const seen = racksDuring(save, act, "working");
      expect(seen.items[EPIC2]).toBe(items[EPIC2] - 2); // a place kept, even at none
      expect(seen.items[EPIC3]).toBe(items[EPIC3]); // nothing about a new one
    }
  });

  it("then keep a place for what is still in the air, and end as the save has it", () => {
    const at = (o: ForgeOutcome) => {
      const { save, act } = run(start({ [EPIC2]: 2 }), o);
      expect(racksDuring(save, act, "away")).toBe(save);
      return racksDuring(save, act, "shown").items;
    };
    expect(at("made")).toEqual({ [EPIC3]: 0 });
    expect(at("failed")).toEqual({ [EPIC2]: 0 });
    expect(at("cracked")).toEqual({ [EPIC2]: 0, "soldiers_blade:epic:1": 0 });
    expect(at("spare")).toEqual({ [EPIC2]: 0, [EPIC3]: 0 });
    // Forge All: only what was made is on its way, and it lands a piece at a time.
    const save = start({ [EPIC2]: 1, [EPIC3]: 2 });
    const act: SmithAct = { nonce: 1, kind: "montage", pieces: [EPIC3, EPIC2, EPIC3], outcomes: ["made", "failed", "made"] };
    expect(racksDuring(save, act, "working").items).toEqual({ [EPIC2]: 1, [EPIC3]: 0 });
    expect(racksDuring(save, act, "working", { [EPIC3]: 1 }).items).toEqual({ [EPIC2]: 1, [EPIC3]: 1 });
  });

  it("are sorted by line, then quality, then stars", () => {
    expect(bySlot({ [EPIC3]: 1, "soldiers_blade:legendary:1": 1, [EPIC2]: 0, "soldiers_blade:rare:3": 1 }).weapon).toEqual(["soldiers_blade:rare:3", EPIC2, EPIC3, "soldiers_blade:legendary:1"]);
  });
});

describe("the odds", () => {
  const save: PlayerSave = { ...DEFAULT_SAVE, starmetal: 1, guides: { ...DEFAULT_SAVE.guides, forgeGift: null } };
  const odds = (key: string, star = false) => forgeOdds(save, `soldiers_blade:${key}`, star)?.text;
  it("are told before he is paid", () => {
    expect(odds("uncommon:1")).toBe("Fails 25% of the time, and the fee is lost. Both copies are safe.");
    expect(odds("rare:1")).toBe("Fails 30% of the time, and the fee is lost. One failure in four cracks a copy, and it drops a step.");
    expect(odds("rare:3")).toMatch(/^Fails 40%.*drops a step\.$/);
    expect(odds("epic:3")).toBe("Fails 50% of the time, and 50 of the 100 shards and all 5,000 gold are lost. Hardened: it can't crack.");
    expect(odds("legendary:2")).toMatch(/^Fails 50%.*50 of the 100 shards and all 10,000 gold are lost\. Legendary pieces never crack\.$/);
    expect(odds("legendary:3")).toBeUndefined();
    expect(odds("epic:3", true)).toBe("With Starmetal it can't fail.");
    expect(odds("rare:1", true)).toMatch(/^Fails 30%/);
    const taught = { ...save, smith: { ...save.smith, talents: { steady_hand: 5, old_habits: 1, save_the_scraps: 5, soft_hammer: 2 } } };
    expect(forgeOdds(taught, "soldiers_blade:uncommon:1", false)?.text).toBe("He never fails at Uncommon work.");
    expect(forgeOdds(taught, "soldiers_blade:rare:1", false)?.text).toBe("Fails 20% of the time, and 125 of the 250 gold is lost. One failure in eight cracks a copy, and it drops a step.");
    expect(forgeOdds(taught, "soldiers_blade:epic:3", false)?.text).toMatch(/^Fails 40% of the time, and 25 of the 100 shards and 2,500 of the 5,000 gold are lost\./);
    const gift = { ...save, guides: { ...save.guides, forgeGift: "soldiers_blade:rare:1" } };
    expect(forgeOdds(gift, "soldiers_blade:rare:1", false)).toEqual({ chance: 0, text: "This first one can't fail." });
  });
  it("and what came of it after", () => {
    const craft: SmithAct = { nonce: 1, kind: "craft", fromKey: "soldiers_blade:rare:3", toKey: "soldiers_blade:epic:1" };
    expect(resultOf(craft)).toBe("Made: Soldier's Blade, Epic 1 star.");
    expect(resultOf({ ...craft, outcome: "failed" })).toMatch(/Both copies are safe/);
    expect(resultOf({ ...craft, outcome: "cracked" })).toMatch(/one copy cracked/);
    expect(resultOf({ ...craft, outcome: "spare" })).toBe("Made: Soldier's Blade, Epic 1 star. One of the two copies is left over.");
    expect(resultOf({ nonce: 1, kind: "montage", tally: { made: 5, master: 0, spare: 0, failed: 1, cracked: 1 } })).toBe("5 made, 1 failed, 1 failed and cracked a copy.");
    expect(resultOf({ nonce: 1, kind: "montage", tally: { made: 5, master: 1, spare: 2, failed: 0, cracked: 0 } })).toBe("5 made, 1 of them a masterwork, 2 copies left over.");
    expect(resultOf({ nonce: 1, kind: "commission", toKey: "soldiers_blade:uncommon:1", count: 3, fine: 1, fineKey: "soldiers_blade:rare:1" })).toBe("Made: Soldier's Blade, Uncommon 1 star, \u00d73. 1 came out Rare.");
    expect(resultOf({ ...craft, mend: true })).toBe("Mended: Soldier's Blade, Epic 1 star.");
    expect(STARMETAL_PRICE).toBe(1000);
  });
});

describe("the Forge button", () => {
  const save = (over: Partial<PlayerSave>): PlayerSave => ({ ...DEFAULT_SAVE, guides: { ...DEFAULT_SAVE.guides, forgeGift: null }, ...over });
  it("says what it costs, or what is missing", () => {
    const blade = "soldiers_blade:rare:1";
    expect(forgeOffer(save({ items: { [blade]: 2 }, gold: 5000 }), blade)).toMatchObject({ ok: true, coin: "gold" });
    expect(forgeOffer(save({ items: { [blade]: 1 }, gold: 5000 }), blade)).toMatchObject({ ok: false, label: "NEED 2 COPIES" });
    expect(forgeOffer(save({ items: { [blade]: 2 }, gold: 0 }), blade)).toMatchObject({ ok: false, label: "NOT ENOUGH GOLD" });
    const epic = "soldiers_blade:epic:3";
    // A Legendary takes shards and gold, and says both whatever is missing.
    const both = { price: "100", coin: "gem", gold: "5,000" };
    expect(forgeOffer(save({ items: { [epic]: 2 }, gold: 5000, soulShards: 0 }), epic)).toMatchObject({ ok: false, label: "NOT ENOUGH SHARDS", ...both });
    expect(forgeOffer(save({ items: { [epic]: 2 }, gold: 4999, soulShards: 100 }), epic)).toMatchObject({ ok: false, label: "NOT ENOUGH GOLD", ...both });
    expect(forgeOffer(save({ items: { [epic]: 2 }, gold: 5000, soulShards: 100 }), epic)).toMatchObject({ ok: true, ...both });
    expect(forgeOffer(save({ items: { [blade]: 2 }, gold: 5000 }), blade).gold).toBe("");
    const top = "soldiers_blade:legendary:3";
    expect(forgeOffer(save({ items: { [top]: 2 } }), top)).toMatchObject({ ok: false, label: "FULLY UPGRADED" });
    for (const l of ["NOT ENOUGH SHARDS", "FULLY UPGRADED", "FORGE 2 \u2192 1"]) expect(textWidth(l, "bold")).toBeLessThan(150);
    expect(getUnitDef("knight").name).toBeTruthy();
  });
});
