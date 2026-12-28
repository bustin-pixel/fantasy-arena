// ============================================================================
// SmithyScene — the smith at his anvil. Two canvases on one 20-a-second clock:
// the room (painted, with his frames, the fire and the lights over it), and
// over the whole window a clear one for work in hand: copies leaving the rack,
// sparks, the finished piece going home. The second is only touched while
// something is in the air.
//
// The scene owns the clang of each blow, the bellows before a great one and the
// crack of a failed copy; BlacksmithScreen owns the coins and the reveal,
// timed by the same beats (smith.ts). He only swings when there is an order.
// ============================================================================

import { useEffect, useRef, type RefObject } from "react";
import { playSfx } from "@/audio/sfx";
import type { SmithAct } from "./act";
import { drawWide } from "@/components/pixel/pictures";
import { icon, ICONS, RARITY_INK, stars, text, type Ctx } from "@/components/pixel/kit";
import { parseItemKey, prevItemKey, type ItemQuality } from "@/data/items";
import { prefersReducedMotion } from "@/utils/motion";
import { cameOut } from "@/meta/blacksmith";
import { CRACK, crackOpen, piece, type ForgeArt, type WideForgeArt } from "./art";
import { burst, drift, FLASH, flare, gather, halo, rays, ring, smoke, sparks, SPARKS, twinkle } from "./fx";
import { UP, WING } from "./layout";
import { orderedQuality, AT_REST, beatsFor, FLY, FPS, idleMood, lightsAt, MELT, moodAt, neckFrame, strikeFrame, TOSS, turn, type Beats } from "./smith";
import { CANDLES, FIRE, LAMPS, POSE, SMITH, WIDE_CANDLES, WIDE_LAMPS } from "./sheets";

/** Where the blows land, where a piece stands on the anvil, the fire's heart. */
const BLOW = { x: 97, y: 121 };
const FOOT = 123;
const HEARTH = { x: 36, y: 104 };

export interface Spot {
  x: number;
  y: number;
}
interface Props {
  art: ForgeArt | null;
  /** The built-out room, when this window shows any of it and it has loaded. */
  wide: WideForgeArt | null;
  /** Columns and rows of forge on show, rows in the window, the column the
   *  middle of the room starts at, and the room's row at the top. */
  cols: number;
  rows: number;
  windowRows: number;
  mid: number;
  top: number;
  act: SmithAct | null;
  /** Bump to make him pleased for a beat. */
  cheer: number;
  /** Where the piece that was tapped stood, before it left the rack. */
  from: RefObject<Spot | null>;
  /** The middle of a piece's alcove in the window, if it is on the page. */
  where: (key: string) => Spot | null;
  /** How far the forge itself has been scrolled away, in rows. */
  scrolled: () => number;
  /** Where the gold goes. */
  purseX: number;
  /** It shows how the work came out. */
  onReveal: () => void;
  /** A piece has reached its alcove. */
  onHome: (key: string) => void;
  /** Everything is put away: he can take another order. */
  onFree: () => void;
}

interface Job {
  act: SmithAct;
  beats: Beats;
  start: number;
  from: Spot | null;
  heard: number;
  homed: number;
  /** Moments that come once: the bellows, a crack, the reveal, being free. */
  past: Set<string>;
}

const ease = (k: number): number => (k <= 0 ? 0 : k >= 1 ? 1 : k * k * (3 - 2 * k));
/** Green and blue work: no embers, no light drawn into it. */
const plain = (q: ItemQuality): boolean => q === "uncommon" || q === "rare";
const qualityOf = (act: SmithAct): ItemQuality => (act.kind !== "montage" && act.toKey ? parseItemKey(act.toKey)?.quality : undefined) ?? "rare";
/** What he works at until it shows (a masterwork keeps its luck to itself). */
const orderedOf = (act: SmithAct): ItemQuality => (act.kind !== "montage" ? orderedQuality(act) : undefined) ?? "rare";
const lineOf = (key: string | undefined): string => (key ? parseItemKey(key)?.lineId ?? "" : "");
/** Of a craft or a run, did it come to nothing? */
const wentWrong = (act: SmithAct) => (act.tally ? (act.tally.made === 0 ? "failed" : "made") : act.outcome ?? "made");
/** From a to b in an arc, `k` of the way. */
const arc = (a: Spot, b: Spot, k: number, lift: number): Spot => {
  const e = ease(k);
  return { x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e - Math.sin(e * Math.PI) * lift };
};

export function SmithyScene(p: Props) {
  const roomRef = useRef<HTMLCanvasElement>(null);
  const airRef = useRef<HTMLCanvasElement>(null);
  const born = useRef(performance.now());
  const clock = () => Math.floor(((performance.now() - born.current) / 1000) * FPS + 1e-6) / FPS;
  const job = useRef<Job | null>(null);
  const neck = useRef(AT_REST);
  /** When he was last left to himself, and until when he beams at a visitor. */
  const alone = useRef(0);
  const beaming = useRef(0);
  // The clock below outlives a render, so it reads these through a ref.
  const live = useRef(p);
  live.current = p;

  const lastAct = useRef(0);
  useEffect(() => {
    const { act, from } = live.current;
    if (!act || act.nonce === lastAct.current) return;
    lastAct.current = act.nonce;
    job.current = { act, beats: beatsFor(act, prefersReducedMotion()), start: clock(), from: from.current, heard: 0, homed: 0, past: new Set() };
    beaming.current = 0;
  }, [p.act]);

  const lastCheer = useRef(0);
  useEffect(() => {
    if (p.cheer === lastCheer.current) return;
    lastCheer.current = p.cheer;
    if (job.current) return;
    alone.current = clock();
    beaming.current = alone.current + 2.1;
  }, [p.cheer]);

  const { art, wide, cols, rows, windowRows, mid, top } = p;
  useEffect(() => {
    const g = roomRef.current?.getContext("2d");
    const air = airRef.current?.getContext("2d");
    if (!g || !air) return;
    const still = prefersReducedMotion();
    let raf = 0;
    let last = -1;
    let clear = true;

    const paint = () => {
      raf = requestAnimationFrame(paint);
      const t = clock();
      if (t === last) return;
      // A window that was hidden is a long way behind; his head needn't be.
      const steps = last < 0 ? 1 : Math.min(8, Math.round((t - last) * FPS));
      last = t;

      let j = job.current;
      if (j && t - j.start >= j.beats.end) {
        settle(j, Infinity); // a window that was hidden can jump straight here
        job.current = j = null;
        alone.current = t;
      }
      const a = j ? t - j.start : 0;
      if (j) {
        hear(j, a);
        settle(j, a);
      }
      const pleased = !j && t < beaming.current;

      if (art) {
        const went = j ? wentWrong(j.act) : "made";
        const mood = j ? moodAt(j.act.kind, j.beats, a, went) : pleased ? "glad" : idleMood(t - alone.current);
        let pose: number;
        if (still) pose = j ? (a >= j.beats.reveal && cameOut(went) ? POSE.glad : POSE.look) : pleased ? POSE.glad : POSE.rest;
        else if (mood === "swing") {
          pose = strikeFrame(a - j!.beats.swing, j!.beats.hits.length, j!.beats.wind);
          neck.current = AT_REST; // how the swing leaves him
        } else {
          for (let i = 0; i < steps; i++) neck.current = turn(neck.current, mood);
          pose = neckFrame(neck.current, t);
        }
        paintRoom(g, t, pose, still);
      }

      const busy = j !== null;
      if (busy || !clear) {
        air.clearRect(0, 0, cols, windowRows + 1);
        clear = !busy;
      }
      if (!j) return;
      const y0 = -top - live.current.scrolled();
      paintWork(air, j, a, t, y0, still);
      if (!still) {
        const better = orderedOf(j.act);
        const n = j.beats.hits.length;
        j.beats.hits.forEach((h, i) => {
          const b = a - h;
          if (b < 0 || b >= SPARKS) return;
          const heat = plain(better) ? 0 : (i / (n - 1)) * (better === "legendary" ? 0.8 : 0.45) + (i === n - 1 ? 0.5 : 0);
          sparks(air, mid + BLOW.x, y0 + BLOW.y, b, 97 + i * 31 + j!.act.nonce * 7, 1 + heat);
        });
      }
    };

    /** What the work sounds like by `a` seconds in. */
    const hear = (j: Job, a: number) => {
      const { hits, gather, wind, reveal } = j.beats;
      const { kind, outcome, outcomes, pieces = [] } = j.act;
      const once = (name: string, at: number, sound: () => void) => {
        if (a < at || j.past.has(name)) return;
        j.past.add(name);
        // Nothing for what went by while the window was hidden.
        if (a < at + 0.5) sound();
      };
      const due = hits.filter((h) => a >= h).length;
      if (due > j.heard) {
        // One clang however many blows went by. Better work climbs as it goes,
        // and the last blow comes down hard.
        const rate = hits.length <= 3 || kind === "montage" ? [1, 1.05, 0.97][due % 3] : due === hits.length ? 0.82 : 0.92 + (0.18 * (due - 1)) / (hits.length - 2);
        playSfx("anvil", rate);
      }
      j.heard = due;
      if (wind > 0) once("bellows", gather, () => playSfx("bellows", 0.85));
      if (outcome === "cracked") once("crack", reveal + 0.1, () => playSfx("forgeBreak"));
      if (kind === "montage") {
        pieces.forEach((_, i) => {
          if (outcomes?.[i] === "failed") once(`fail${i}`, hits[i], () => playSfx("forgeFail"));
          if (outcomes?.[i] === "cracked") once(`break${i}`, hits[i], () => playSfx("forgeBreak"));
        });
      }
    };

    /** Tells the page what has just happened: how it came out, pieces reaching
     *  their alcoves, and that he is done. */
    const settle = (j: Job, a: number) => {
      const { kind, pieces = [], outcomes = [], toKey, fromKey, outcome = "made" } = j.act;
      if (a >= j.beats.reveal && !j.past.has("reveal")) {
        j.past.add("reveal");
        live.current.onReveal();
      }
      const homes = kind === "montage" ? j.beats.hits.map((h) => h + TOSS + FLY) : kind === "salvage" ? [] : [j.beats.landed];
      while (j.homed < homes.length && a >= homes[j.homed]) {
        const key = kind === "montage" ? (cameOut(outcomes[j.homed] ?? "made") ? pieces[j.homed] : undefined) : cameOut(outcome) ? toKey : fromKey;
        if (key) live.current.onHome(key);
        j.homed++;
      }
      if (a >= j.beats.free && !j.past.has("free")) {
        j.past.add("free");
        live.current.onFree();
      }
    };

    const paintRoom = (g: Ctx, t: number, pose: number, still: boolean) => {
      if (!art) return;
      const x0 = wide ? mid - WING : mid;
      const y0 = wide ? -top - UP : -top;
      const over = (small: HTMLImageElement, big: HTMLImageElement | undefined, at: typeof LAMPS, bigAt: typeof LAMPS, n: number) => {
        if (wide && big) drawWide(g, big, n * bigAt.h, bigAt.h, x0, y0 + bigAt.y, cols);
        else g.drawImage(small, 0, n * at.h, at.w, at.h, x0 + at.x, y0 + at.y, at.w, at.h);
      };
      const whole = { x: 0, y: 0, w: 195, h: art.room.height };
      const wholeWide = { x: 0, y: 0, w: 0, h: wide?.wide.height ?? 0 };
      over(art.room, wide?.wide, whole, wholeWide, 0);
      const { fire, lamp, candle } = still ? { fire: 0, lamp: 0, candle: 0 } : lightsAt(t);
      // Only the flames gutter. The light they throw on the walls stays still:
      // repainting it brick by brick made the whole room flicker.
      if (lamp) over(art.lamps, wide?.wide_lamps, LAMPS, WIDE_LAMPS, lamp - 1);
      if (candle) over(art.candles, wide?.wide_candles, CANDLES, WIDE_CANDLES, candle - 1);
      g.drawImage(art.fire, (fire % 10) * FIRE.w, Math.floor(fire / 10) * FIRE.h, FIRE.w, FIRE.h, mid + FIRE.x, FIRE.y - top, FIRE.w, FIRE.h);
      if (!still) drift(g, t, mid + 24, 112 - top, 30, 46, 7, 5);
      g.drawImage(art.smith, (pose % 8) * SMITH.w, Math.floor(pose / 8) * SMITH.h, SMITH.w, SMITH.h, mid + SMITH.x, SMITH.y - top, SMITH.w, SMITH.h);
    };

    /** A finished piece on its way to its alcove; if that is off the page, up
     *  and away. */
    const goHome = (g: Ctx, key: string, from: Spot, k: number) => {
      const to = live.current.where(key) ?? { x: from.x, y: -30 };
      const at = arc(from, { x: to.x, y: to.y + 15 }, k, 8);
      piece(g, art, lineOf(key), at.x, at.y);
    };

    const paintWork = (g: Ctx, j: Job, a: number, t: number, y0: number, still: boolean) => {
      const { kind, fromKey, toKey, count = 1, pieces = [], outcomes = [], outcome = "made", starmetal, tally, qualityUp, mend, fine = 0 } = j.act;
      const { beats } = j;
      const seed = j.act.nonce * 13;
      const anvil = { x: mid + BLOW.x, y: y0 + FOOT };

      if (kind === "salvage") {
        const hearth = { x: mid + HEARTH.x, y: y0 + HEARTH.y };
        if (a < MELT) {
          const at = arc(j.from ? { x: j.from.x, y: j.from.y + 15 } : anvil, { x: hearth.x, y: hearth.y + 9 }, still ? 0 : a / MELT, 14);
          piece(g, art, lineOf(fromKey), at.x, at.y, a > MELT * 0.6 ? "small" : "full");
          return;
        }
        if (still) return;
        flare(g, hearth.x, hearth.y, a - MELT);
        // Its worth, up out of the fire and into the purse.
        for (let i = 0; i < 5; i++) {
          const k = (a - MELT - 0.08 - i * 0.06) / 0.5;
          if (k <= 0 || k >= 1) continue;
          const at = arc(hearth, { x: live.current.purseX + 4, y: 9 - live.current.scrolled() }, k, 16 + i * 5);
          icon(g, ICONS.gold, Math.round(at.x) - 4, Math.round(at.y) - 4);
        }
        return;
      }

      if (kind === "montage") {
        beats.hits.forEach((h, i) => {
          const b = a - h;
          const key = pieces[i];
          if (!key || b < 0) return;
          const how = outcomes[i] ?? "made";
          if (!cameOut(how)) {
            // A pair that failed: one copy shows in the smoke, and may crack in it.
            if (b >= CRACK + 0.85) return;
            if (how === "cracked" && !still && b < TOSS + 0.15) crackOpen(g, art, lineOf(key), anvil.x, anvil.y - 2, b + 0.15, seed + i);
            else if (b < TOSS) piece(g, art, lineOf(key), anvil.x, anvil.y - 2);
            if (!still) smoke(g, anvil.x, anvil.y - 4, b, seed + i);
            return;
          }
          if (b >= TOSS + FLY) return;
          const up = { x: anvil.x, y: anvil.y - 4 - ease(b / 0.25) * 30 };
          if (b < TOSS || still) {
            piece(g, art, lineOf(key), up.x, up.y, "rimWide");
            piece(g, art, lineOf(key), up.x, up.y);
          } else goHome(g, key, up, (b - TOSS) / FLY);
        });
        // What the whole run came to, if any of it went wrong.
        if (tally && tally.failed + tally.cracked > 0 && a >= beats.home) {
          const said = [`${tally.made} MADE`, tally.failed ? `${tally.failed} FAILED` : "", tally.cracked ? `${tally.cracked} CRACKED` : ""].filter(Boolean);
          text(g, said.join("  "), anvil.x, anvil.y + 8, "F", { face: "bold", align: "center", outline: "k" });
        }
        return;
      }

      const quality = (a < beats.reveal ? orderedOf : qualityOf)(j.act);
      const ink = RARITY_INK[quality].c;
      // Two copies leave the rack and meet on the anvil in a flash.
      if (kind === "craft" && a < beats.swing) {
        const k = still ? 1 : a / beats.swing;
        for (const side of mend ? [0] : [-1, 1]) {
          const apart = 21 * (1 - ease((k - 0.72) / 0.28));
          const from = j.from ? { x: j.from.x, y: j.from.y + 15 } : { x: anvil.x + side * 90, y: anvil.y };
          const at = arc(from, { x: anvil.x + side * apart, y: anvil.y }, k * 1.5, 10);
          piece(g, art, lineOf(fromKey), at.x, at.y);
        }
        if (starmetal) {
          // The star comes down between them.
          const at = arc({ x: anvil.x + 34, y: y0 + 24 }, { x: anvil.x, y: anvil.y - 6 }, k * 1.15, 4);
          if (!still) twinkle(g, t * 3, at.x, at.y, 6, 9, "F");
          icon(g, ICONS.star, Math.round(at.x) - 4, Math.round(at.y) - 4);
        }
      }
      if (!still && a >= beats.swing && a - beats.swing < FLASH) burst(g, anvil.x, anvil.y - 9, a - beats.swing);

      // Better work heats up as he goes: embers off the billet, then light drawn
      // into it before the last blow.
      if (!still && !plain(quality) && a > beats.hits[0] && a < beats.reveal) {
        const heat = beats.hits.filter((h) => a >= h).length / beats.hits.length;
        drift(g, t, anvil.x - 12, anvil.y - 3, 24, 20 + 30 * heat, Math.round(heat * (quality === "legendary" ? 14 : 8)), 41);
        if (starmetal) twinkle(g, t * 1.4, anvil.x, anvil.y - 6, Math.round(3 + heat * 7), 18, "F");
        const last = beats.hits[beats.hits.length - 1];
        gather(g, anvil.x, anvil.y - 6, (a - beats.gather) / (last - beats.gather - 0.1), ink);
        if (a >= last && a < last + 0.1) halo(g, anvil.x, anvil.y - 4, 24, "F", "D");
        ring(g, anvil.x, anvil.y - 5, a - last, ink);
      }

      const b = a - beats.reveal;
      if (b < 0 || !toKey) return;
      const flown = (a - beats.home) / FLY;

      if (!cameOut(outcome)) {
        // The metal has gone dead. The pair lies there in the smoke, one of them
        // cracked if it went badly, and goes back to its racks.
        const line = lineOf(fromKey);
        const low = outcome === "cracked" ? prevItemKey(fromKey!) : null;
        // The cracked one first: its crack only shows on what is already drawn.
        for (const side of [1, -1]) {
          const at = { x: anvil.x + side * 13, y: anvil.y + 1 };
          if (a < beats.home || (still && a < beats.landed)) {
            if (low && side === 1) crackOpen(g, art, line, at.x, at.y, still ? 9 : b, seed);
            else piece(g, art, line, at.x, at.y);
          } else if (a < beats.landed) goHome(g, low && side === 1 ? low : fromKey!, at, flown);
        }
        if (!still) smoke(g, anvil.x, anvil.y - 2, b, seed);
        if (b > 0.15) {
          text(g, low ? "IT CRACKED" : "IT FAILED", anvil.x, anvil.y + 7, "E", { face: "bold", align: "center", outline: "k" });
          const rest = low ? "One copy drops a step" : "Both copies are safe";
          text(g, rest, anvil.x, anvil.y + 18, "D", { align: "center", outline: "k" });
        }
        return;
      }

      // What he made of them rises hot off the anvil, waits, and goes home.
      if (a >= beats.landed) return;
      const line = lineOf(toKey);
      const great = !plain(quality) || !!qualityUp;
      const up = still ? 1 : ease(b / 0.45);
      const foot = anvil.y + 3 - up * (quality === "legendary" ? 15 : 9) + (still ? 0 : Math.round(Math.sin(t * 3.9) * 0.8));
      const aside = { x: anvil.x + 25, y: anvil.y + 1 };
      if (a >= beats.home) {
        if (!still && outcome === "spare") goHome(g, fromKey!, aside, flown);
        if (!still) goHome(g, toKey, { x: anvil.x, y: foot }, flown);
        return;
      }
      if (outcome === "spare") piece(g, art, lineOf(fromKey), aside.x, aside.y, "small");
      if (!still && quality === "legendary") rays(g, anvil.x, foot - 14, b, beats.home - a, "H");
      if (!still && b < 0.12) halo(g, anvil.x, foot - 14, great ? 26 : 20, "F", "D");
      if (!still && great) ring(g, anvil.x, foot - 14, b, ink);
      if (!still && quality === "legendary") ring(g, anvil.x, foot - 14, b - 0.22, "F");
      piece(g, art, line, anvil.x, foot, !still && Math.floor(t * 4) % 2 ? "rimWide" : "rim");
      if (!still && b > 0.2) twinkle(g, t, anvil.x, foot - 14, great ? 12 : 7, great ? 21 : 17);
      piece(g, art, line, anvil.x, foot);
      if (b > 0.2 || still) {
        const q = RARITY_INK[quality];
        const master = outcome === "master";
        if (great || master) text(g, master ? "MASTERWORK" : q.name, anvil.x, anvil.y + 3, q.c, { face: "bold", align: "center", outline: "k" });
        const starsAt = anvil.y + (great || master ? 14 : 5);
        stars(g, anvil.x, starsAt, parseItemKey(toKey)?.star ?? 1);
        const luck = outcome === "spare" ? "One copy left over" : fine > 0 ? (count === 1 ? "It came out Rare" : `${fine} came out Rare`) : "";
        if (luck) text(g, luck, anvil.x, starsAt + 9, "F", { align: "center", outline: "k" });
        if (kind === "commission" && count > 1) text(g, `\u00d7${count}`, anvil.x + 20, foot - 10, "D", { face: "bold", outline: "k" });
      }
    };

    paint();
    return () => cancelAnimationFrame(raf);
  }, [art, wide, cols, rows, windowRows, mid, top]);

  return (
    <>
      <canvas
        ref={roomRef} width={cols} height={rows} className="px-canvas" role="img"
        aria-label="The smith, a bald dwarf with a braided beard, at his anvil beside the fire"
      />
      <canvas
        ref={airRef} width={cols} height={windowRows + 1} className="px-canvas smith-fx" aria-hidden
        style={{ width: `calc(${cols} * var(--u))`, height: `calc(${windowRows + 1} * var(--u))` }}
      />
    </>
  );
}
