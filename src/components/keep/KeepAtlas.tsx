// ============================================================================
// The Dungeon Atlas: the land under the moon, dark where the
// road is still barred and clouded over where nobody has been, with the leftmost
// unit of the warband walking it as a miniature. A tap on a dungeon walks there
// and opens its own page: the path down to the lair, and the card to enter by.
// Its rules and words are components/atlas/atlasRules.
// ============================================================================

import { useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { Vec2 } from "@/types";
import { playSfx } from "@/audio/sfx";
import { dungeonFirst } from "@/boot/dungeonArt";
import { advisedLevel, LOCKED_FLOOR, lockedWords, marginNotes, openQuest, owedUnlocks, warbandLevel } from "@/components/atlas/atlasRules";
import { markAllSeen } from "@/components/atlas/atlasSeen";
import { floorNodes, hash01, markerNodeId, trailSamples, worldNodes, type TrailNode } from "@/data/atlasLayout";
import { getDungeon, type Dungeon } from "@/data/dungeons";
import { RIFT } from "@/data/rift";
import type { TierId } from "@/data/tiers";
import { useGameState } from "@/state/GameStateContext";
import { highestClearedFloorOf, riftOpen } from "@/state/persistence";
import { prefersReducedMotion } from "@/utils/motion";
import { icon, ICONS, rect, text, textWidth, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { drawWide } from "@/components/pixel/pictures";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "./art";
import { CREST, floorsAt, HEAD, headLines, headRows, landFit, namePlate, opensAt, placeAt, ROADS, route, slips, stones, tapBox, worldFit, type NamePlate, type Slip } from "./atlasPlan";
import { LEFT, TORN, WORLD } from "./atlasSheets";
import { useClock, useMotion } from "./clock";
import { country, floorMark, floorSize, onward, questSeal, stone, stoneRow, underCloud } from "./country";
import { cardRows, LandCard } from "./LandCard";
import { Mini, type Walk } from "./Mini";
import { Overlay } from "./Overlay";
import { MARK } from "./panelArt";
import { KeepScale, Notice, usePage } from "./parts";
import { inked, paper, plainButton, SHEET_MARK } from "./sheetArt";
import { knob, wornPlate } from "./ui";
import { W, type PageFit } from "./fit";

type Phase = "enter" | "open" | "level-out" | "level-in" | "closing";
const CLOSE_MS = 200;
const LEVEL_MS = 240;
const SHAKE_MS = 380;
const NOTICE_MS = 2200;
/** The new stretch of road is laid in this long. */
const LAY_MS = 750;
/** The mountain over the Fallen Cathedral, the first time it is seen open: up to it, the clouds draw
 *  off, it stands there whole, tears in steps, and the demon castle comes up in the fire. */
const RIFT_MS = { look: 1500, lift: 2000, whole: 700, step: 460, rise: 170, burns: 1300 };

/** Where the miniature was left standing, for the next time the map is opened. */
let leftAt: string | null = null;

const wait = (ms: number) => new Promise<void>((done) => window.setTimeout(done, ms));

interface Props {
  /** Start a fresh RUN in this dungeon at the picked difficulty tier (the
   *  "Enter Dungeon" button). The RNG "hunt for the boss" descent begins at
   *  floor 1 and stays in the battle screen floor-to-floor — the atlas is no
   *  longer visited between floors. */
  /** `key`: the key it is entered with, on top of Elite; 0 = none. */
  onEnterDungeon: (dungeonId: string, tier: TierId, key: number) => void;
  onClose: () => void;
}

export function KeepAtlas({ onEnterDungeon, onClose }: Props) {
  const { save } = useGameState();
  const [landId, setLandId] = useState<string | null>(null);
  const [floor, setFloor] = useState(1);
  const [phase, setPhase] = useState<Phase>("enter");
  const [card, setCard] = useState(false);
  const [shaking, setShaking] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ words: string; n: number } | null>(null);
  const [walk, setWalk] = useState<Walk | null>(null);
  // New roads owed since the map was last open: worked out once, so nothing is
  // celebrated twice.
  const [owed, setOwed] = useState(() => owedUnlocks(save));
  const [laying, setLaying] = useState<number | null>(null);
  /** The map as it was before the last road opened, until the fog has lifted. */
  const [before, setBefore] = useState<{ nodes: TrailNode[]; clear: boolean } | null>(null);
  /** While the rift opens: how far (steps of TORN), under cloud still at -1. */
  const [tear, setTear] = useState<number | null>(null);

  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const closing = useRef(false);
  const saveRef = useRef(save);
  saveRef.current = save;

  // Until its road is laid, the map stands as it did before the boss fell.
  const nodes = useMemo(() => {
    const fresh = new Set(owed.map((p) => p.fromId));
    const rift = riftOpen(save) && !owed.some((p) => p.unlockedIds.includes(RIFT.id));
    return worldNodes((id) => (fresh.has(id) ? 0 : highestClearedFloorOf(save, id)), rift).map((n): TrailNode => (fresh.has(n.id) ? { ...n, state: "completed" } : n));
  }, [save, owed]);
  const [stands, setStands] = useState(() => {
    if (owed.length) return owed[0].fromId;
    return leftAt && nodes.some((n) => n.id === leftAt && n.state !== "locked") ? leftAt : markerNodeId(nodes);
  });

  /** The mountains are out of the clouds. */
  const clear = nodes.some((n) => n.id === RIFT.id) || (tear !== null && tear >= 0);
  const dungeon = landId === null ? null : getDungeon(landId), advised = dungeon ? advisedLevel(save, dungeon, "normal") : 0;
  const warbandLv = warbandLevel(save);
  const hero = save.deck[0];

  // Its pictures come before the other dungeons', if they aren't here yet.
  useEffect(() => {
    if (landId) dungeonFirst(landId);
  }, [landId]);

  // --- coming and going ---
  useEffect(() => {
    playSfx("mapRustle");
    const t = window.setTimeout(() => setPhase((p) => (p === "enter" ? "open" : p)), 20);
    return () => clearTimeout(t);
  }, []);
  const standsRef = useRef(stands);
  standsRef.current = stands;
  // However it is left, what the save shows by now counts as seen.
  useEffect(
    () => () => {
      markAllSeen(saveRef.current);
      leftAt = standsRef.current;
    },
    []
  );
  const close = () => {
    if (closing.current) return;
    closing.current = true;
    playSfx("uiClose");
    setPhase("closing");
    window.setTimeout(onClose, prefersReducedMotion() ? 0 : CLOSE_MS);
  };
  const closeCard = () => {
    playSfx("uiClose");
    setCard(false);
  };
  /** Turns to another page of the atlas and calls `landed` once it lies open. */
  const turnTo = (to: string | null, landed: () => void) => {
    if (prefersReducedMotion()) {
      setLandId(to);
      landed();
      return;
    }
    setPhase("level-out");
    window.setTimeout(() => {
      setLandId(to);
      setPhase("level-in");
      window.setTimeout(() => {
        setPhase((p) => (p === "level-in" ? "open" : p));
        landed();
      }, LEVEL_MS);
    }, LEVEL_MS);
  };
  const toWorld = () => {
    playSfx("uiTap");
    setCard(false);
    setWalk(null);
    turnTo(null, () => {});
  };
  // Escape peels it: the card, the dungeon's page, the map.
  const peel = () => {
    if (phase === "level-out" || phase === "level-in") return;
    if (card) closeCard();
    else if (landId !== null) toWorld();
    else close();
  };

  // --- the miniature ---
  /** Walks a line, or is simply there. */
  const walkOn = (line: Vec2[], there: () => void) => {
    if (line.length < 2 || !hero || prefersReducedMotion()) {
      there();
      return;
    }
    setWalk({ line, done: () => { setWalk(null); there(); } });
  };

  // --- taps ---
  const refuse = (id: string, words: string) => {
    playSfx("chainRattle");
    setShaking(id);
    setNotice((was) => ({ words, n: (was?.n ?? 0) + 1 }));
  };
  useEffect(() => {
    if (!shaking) return;
    const t = window.setTimeout(() => setShaking(null), SHAKE_MS);
    return () => clearTimeout(t);
  }, [shaking, notice?.n]);
  useEffect(() => {
    if (!notice) return;
    const t = window.setTimeout(() => setNotice(null), NOTICE_MS);
    return () => clearTimeout(t);
  }, [notice]);

  const busy = laying !== null || phase === "level-out" || phase === "level-in";
  const onPlace = (n: TrailNode) => {
    if (busy) return;
    if (n.state === "locked") return refuse(n.id, lockedWords(n));
    playSfx("uiSelect");
    walkOn(route(stands, n.id), () => {
      setStands(n.id);
      setFloor(1);
      turnTo(n.id, () => setCard(true));
    });
  };
  const onFloor = (n: TrailNode, line: (to: number) => Vec2[]) => {
    if (busy) return;
    if (n.state === "locked") return refuse(n.id, LOCKED_FLOOR);
    playSfx("uiSelect");
    const to = Number(n.id.split(":")[1]);
    setCard(true);
    walkOn(line(to), () => setFloor(to));
  };

  // --- a new road ---
  useEffect(() => {
    const next = owed[0];
    if (phase !== "open" || landId !== null || !next) return;
    const goal = next.unlockedIds.length === 1 ? next.unlockedIds[0] : next.fromId;
    const open = () => setOwed((rest) => rest.slice(1));
    if (prefersReducedMotion()) {
      setStands(goal);
      open();
      return;
    }
    let live = true;
    void (async () => {
      setLaying(0);
      setStands(next.fromId);
      if (next.unlockedIds.includes(RIFT.id)) {
        setTear(-1);
        await wait(RIFT_MS.look);
        if (!live) return;
        playSfx("heatRises");
        setBefore({ nodes, clear: false });
        setTear(0);
        await wait(RIFT_MS.lift + RIFT_MS.whole);
        for (let i = 1; i <= TORN.steps && live; i++) {
          if (i < TORN.up) playSfx("floorGives");
          else if (i === TORN.up) playSfx("armDrags");
          else if (i === TORN.steps) playSfx("fireRoars");
          setTear(i);
          await wait(i < TORN.up ? RIFT_MS.step : i < TORN.steps ? RIFT_MS.rise : RIFT_MS.burns);
        }
      } else await wait(450);
      const most = Math.max(...next.unlockedIds.map((id) => stones(ROADS.get(id)!.line).length));
      for (let i = 1; i <= most && live; i++) {
        setLaying(i);
        await wait(LAY_MS / most);
      }
      if (!live) return;
      // A fork leaves it at the crossroads.
      if (goal !== next.fromId) await new Promise<void>((there) => walkOn(route(next.fromId, goal), there));
      if (!live) return;
      playSfx("unlockFanfare");
      setStands(goal);
      // (Over the rift the clouds have gone already.)
      setBefore(next.unlockedIds.includes(RIFT.id) ? null : { nodes, clear: false });
      open();
      setLaying(null);
      setTear(null);
    })();
    return () => {
      live = false;
      setLaying(null);
      setTear(null);
    };
    // `nodes` only changes with `owed` here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, landId, owed]);

  const { cols, view } = page;
  const land = dungeon && landId !== null;
  const lines = land ? headLines(dungeon.entryHint, view) : [];
  const head = land ? headRows(lines.length) : HEAD;
  return (
    <Overlay pageRef={pageRef} className={`dungeon-atlas keep-atlas phase-${phase}`} onClose={peel}>
      <div className="keep-all" role="dialog" aria-label={land ? dungeon.name : "Dungeon Atlas"} onClick={(e) => e.stopPropagation()}>
        {land ? (
          <Land
            key={landId} dungeon={dungeon} page={page} head={head} floor={floor} walk={walk} hero={hero} shaking={shaking} onFloor={onFloor}
            card={cardRows(save, dungeon, warbandLv)}
          >
            {(at) => card && <LandCard x={at.x} y={at.y} dungeon={dungeon} save={save} warbandLv={warbandLv} onEnter={(tier, key) => onEnterDungeon(dungeon.id, tier, key)} onClose={closeCard} />}
          </Land>
        ) : (
          <World
            nodes={nodes} before={before} clear={clear} tear={tear} page={page} stands={stands} walk={walk} hero={hero} shaking={shaking} onPlace={onPlace}
            laying={laying === null ? null : { ids: owed[0]?.unlockedIds ?? [], n: laying }}
          />
        )}
        {/* While it walks, a tap anywhere is a wish to be there already. */}
        {walk && !card && laying === null && <button type="button" className="px-tap keep-hurry" aria-label="Skip the walk" onClick={walk.done} />}
        <Box className="keep-map-head" x={0} y={0} w={cols} h={head + 1}>
          <PixelCanvas w={cols} h={head + 1} deps={[landId, warbandLv, advised, lines.join()]} draw={(g) => (land ? landHead(g, cols, view, head, dungeon, advised, lines, warbandLv) : worldHead(g, cols, warbandLv))} />
          <h2 className="px-sr">{land ? `${dungeon.name}. Recommended: Lv ${advised}+. ${dungeon.entryHint}` : `Dungeon Atlas. Your warband: Lv ${warbandLv}`}</h2>
          {land && (
            <Tap className="atlas-back keep-act" x={5} y={4} w={46} h={17} label="Back to the atlas" onTap={toWorld}>
              <PixelCanvas w={46} h={18} deps={[]} draw={(g) => plainButton(g, 46, 17, "Atlas", SHEET_MARK.back)} />
            </Tap>
          )}
          <Tap className="keep-act keep-map-close" x={view - 20} y={5} w={15} h={16} label="Close the atlas" onTap={close}>
            <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
          </Tap>
        </Box>
        <Box className="px-label keep-map-notice" x={0} y={head + 1} w={cols} h={1}>
          <Notice cols={cols} view={view} hung>{notice?.words ?? ""}</Notice>
        </Box>
      </div>
    </Overlay>
  );
}

// --- the plates over the map ------------------------------------------------

type G = CanvasRenderingContext2D;
function worldHead(g: G, cols: number, warbandLv: number): void {
  wornPlate(g, -2, -2, cols + 4, HEAD + 2, true);
  rect(g, 0, HEAD, cols, 1, "K");
  text(g, "Dungeon Atlas", 7, 5, "D", { shadow: "k" });
  text(g, `Your warband: Lv ${warbandLv}`, 7, 15, "H", { shadow: "k" });
}

function landHead(g: G, cols: number, view: number, h: number, d: Dungeon, advised: number, lines: readonly string[], warbandLv: number): void {
  wornPlate(g, -2, -2, cols + 4, h + 2, true);
  rect(g, 0, h, cols, 1, "K");
  text(g, d.name, 57, 5, "D", { shadow: "k" });
  const under = warbandLv < d.levels.normal;
  const at = 57 + text(g, `Recommended: Lv ${advised}+`, 57, 15, under ? "E" : "H", { shadow: "k" });
  const more = "\u00b7 underleveled";
  if (under && at + 4 + textWidth(more) < view - 24) text(g, more, at + 4, 15, "E", { shadow: "k" });
  lines.forEach((l, i) => text(g, l, 7, 24 + i * 8, "C", { face: "narrow", shadow: "k" }));
}

// --- the world ---------------------------------------------------------------

const PLATE_INK: Record<TrailNode["state"], [face: Ink, hi: Ink, lo: Ink, ink: Ink]> = {
  current: ["x", "H", "h", "F"],
  completed: ["b", "d", "a", "D"],
  locked: ["1", "3", "K", "6"],
};
function drawName(g: G, n: TrailNode, p: NamePlate, x: number, y: number): void {
  if (n.uncharted) {
    text(g, n.label, x + (p.w >> 1) + 1, y + 2, "6", { align: "center", shadow: "K" });
    return;
  }
  const [face, hi, lo, ink] = PLATE_INK[n.state];
  const { w, h } = p;
  rect(g, x + 1, y, w - 2, h, "k");
  rect(g, x, y + 1, w, h - 2, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, face);
  rect(g, x + 1, y + 1, w - 2, 1, hi);
  rect(g, x + 1, y + h - 2, w - 2, 1, lo);
  if (n.state === "completed") icon(g, MARK.check, x + 4, y + 4);
  if (n.state === "locked") icon(g, ICONS.lock, x + 4, y + 2);
  p.L.forEach((l, i) => text(g, l, x + p.lead + 5 + ((w - p.lead - 9 - textWidth(l, p.face)) >> 1), y + 3 + i * 9, ink, { face: p.face, shadow: "K" }));
}
export const placeLabel = (n: TrailNode) => (n.uncharted ? "Uncharted region" : n.state === "locked" ? `${n.label}, locked` : n.state === "completed" ? `${n.label}, cleared` : n.label);
const signOf = (nodes: readonly TrailNode[]) => nodes.map((n) => `${n.state}${n.uncharted}`).join();

interface WorldProps {
  nodes: TrailNode[];
  before: { nodes: TrailNode[]; clear: boolean } | null;
  clear: boolean;
  tear: number | null;
  page: PageFit;
  stands: string;
  walk: Walk | null;
  hero: string | undefined;
  shaking: string | null;
  onPlace: (n: TrailNode) => void;
  /** The roads being laid, and how many stones of each lie already. */
  laying: { ids: string[]; n: number } | null;
}
function World({ nodes, before, clear, tear, page, stands, walk, hero, shaking, onPlace, laying }: WorldProps) {
  const k = useContext(KeepScale);
  const scroll = useRef<HTMLDivElement>(null);
  const { cols, view, rows } = page;
  const fit = worldFit(page);
  const { ox, up, tall } = fit;
  const notes = useMemo(() => slips(marginNotes(nodes), nodes, { ox, view }), [nodes, ox, view]);
  const at = placeAt(stands);

  // It opens on the miniature; from there the hand has it.
  const first = useRef(0);
  first.current = opensAt(page, up, stands);
  useLayoutEffect(() => {
    scroll.current?.scrollTo({ top: first.current * k });
  }, [k, tall]);
  // But for the mountain: that has to be seen. (Without motion it simply lies open, and he is there.)
  useLayoutEffect(() => {
    if (stands === RIFT.id && prefersReducedMotion()) scroll.current?.scrollTo({ top: first.current * k });
  }, [stands, k]);
  const looksUp = tear !== null;
  useEffect(() => {
    if (looksUp) scroll.current?.scrollTo({ top: opensAt({ rows }, up, RIFT.id) * k, behavior: "smooth" });
  }, [looksUp, rows, up, k]);

  return (
    <div ref={scroll} className="keep-map" style={{ top: `calc(${HEAD} * var(--u))` }}>
      <div className={`keep-map-in${tear !== null && tear > 0 ? ` keep-quake q${tear % 2}` : ""}`} style={{ height: `calc(${tall} * var(--u))`, transformOrigin: `calc(${ox + at.x} * var(--u)) calc(${up + at.y - 14} * var(--u))` }}>
        {before && <Country nodes={before.nodes} clear={before.clear} cols={cols} tall={tall} ox={ox} up={up} />}
        {before && !before.clear && <Glow wide={cols > W} ox={ox} up={up} />}
        <Country key={`${signOf(nodes)}${clear}`} nodes={nodes} clear={clear} cols={cols} tall={tall} ox={ox} up={up} lifting={before !== null} whole={tear !== null} />
        {clear ? (tear ?? TORN.steps) > 0 && <Torn step={tear ?? TORN.steps} ox={ox} up={up} /> : <Glow wide={cols > W} ox={ox} up={up} />}
        {laying && laying.n > 0 && (
          <Box className="px-label" x={ox} y={up - CREST} w={W} h={CREST + WORLD.h}>
            <PixelCanvas w={W} h={CREST + WORLD.h} deps={[laying.n, laying.ids.join()]} draw={(g) => laying.ids.forEach((id) => stones(ROADS.get(id)!.line).slice(0, laying.n).forEach(({ x, y }) => stone(g, { x, y: y + CREST }, true)))} />
          </Box>
        )}
        {notes.map((s) => <Note key={s.id} slip={s} up={up} />)}
        {nodes.map((n) => {
          const box = tapBox(n, { ox, view });
          const name = namePlate(n, { ox, view });
          return (
            <button
              key={n.id} type="button" data-node-id={n.id} aria-label={placeLabel(n)} aria-disabled={n.state === "locked"} aria-current={n.id === stands ? "location" : undefined}
              className={`px-tap atlas-node ${n.state}${n.uncharted ? " uncharted" : ""}${shaking === n.id ? " keep-shake" : ""}`}
              style={boxStyle({ ...box, y: box.y + up })} onClick={() => onPlace(n)} onPointerEnter={() => n.state === "current" && playSfx("mapWhisper")}
            >
              <Box x={name.x - box.x} y={name.y - box.y} w={name.w} h={name.h}>
                <PixelCanvas w={name.w} h={name.h} deps={[n.state, n.uncharted, n.label]} draw={(g) => drawName(g, n, name, 0, 0)} />
              </Box>
            </button>
          );
        })}
        <div className="keep-mini-lane" style={{ transform: `translate(calc(${ox} * var(--u)), calc(${up} * var(--u)))` }}>{hero && <Mini id={hero} at={at} walk={walk} />}</div>
      </div>
    </div>
  );
}

/** The Burning Rift on the map: its mountain as it tears, the demon castle coming up in it, and
 *  the fire round that from then on. */
function Torn({ step, ox, up }: { step: number; ox: number; up: number }) {
  const strip = usePicture("rift");
  const ref = useRef<HTMLCanvasElement>(null);
  const { weather } = useMotion();
  const { x, y, w, h, steps, fires } = TORN;
  const burns = step >= steps;
  useClock(ref, burns && weather ? 6 : 0, (t) => {
    const g = ref.current?.getContext("2d");
    if (!g || !strip) return;
    g.clearRect(0, 0, w, h);
    g.drawImage(strip, (burns ? steps + (Math.floor(t * 6 + 0.01) % fires) : step) * w, 0, w, h, 0, 0, w, h);
  }, [strip, step, burns, weather]);
  return (
    <Box className="px-label" x={ox + x} y={up + y} w={w} h={h}>
      <canvas ref={ref} width={w} height={h} className="keep-torn" aria-hidden />
    </Box>
  );
}
/** Until then: something red under the clouds, coming and going. */
function Glow({ wide, ox, up }: { wide: boolean; ox: number; up: number }) {
  const fog = usePicture(wide ? "atlas_fog_wide" : "atlas_fog");
  const left = wide ? LEFT : 0;
  return (
    <Box className="px-label keep-glow" x={ox + Math.max(TORN.x, -left)} y={up + TORN.y} w={TORN.w} h={TORN.h}>
      <PixelCanvas w={TORN.w} h={TORN.h} deps={[fog, left]} draw={(g) => fog && underCloud(g, fog, left)} />
    </Box>
  );
}

interface CountryProps {
  nodes: TrailNode[];
  /** Nothing hides the mountains. */
  clear: boolean;
  cols: number;
  tall: number;
  ox: number;
  up: number;
  lifting?: boolean;
  /** The mountain has not torn yet (the picture has it open): the clouds take their time over it. */
  whole?: boolean;
}
function Country({ nodes, clear, cols, tall, ox, up, lifting, whole }: CountryProps) {
  const wide = cols > W;
  const land = usePicture(wide ? "world_wide" : "world");
  const fog = usePicture(wide ? "atlas_fog_wide" : "atlas_fog");
  const strip = usePicture("rift");
  return (
    <Box className={`px-label${lifting ? " keep-lift" : ""}${whole ? " slow" : ""}`} x={0} y={0} w={cols} h={tall}>
      <PixelCanvas
        w={cols} h={tall} deps={[land, fog, strip, ox, up, signOf(nodes), clear, whole]}
        draw={(g) => {
          rect(g, 0, 0, cols, tall, "k");
          if (!land || !fog) return;
          const y0 = up - WORLD.up;
          drawWide(g, country(nodes, land, fog, wide ? LEFT : 0, clear), 0, WORLD.rows, wide ? ox - LEFT : 0, y0, cols);
          onward(g, cols, tall, y0, WORLD.rows);
          g.save();
          g.translate(ox, up);
          if (whole && clear && strip) g.drawImage(strip, 0, 0, TORN.w, TORN.h, TORN.x, TORN.y, TORN.w, TORN.h);
          for (const n of nodes) {
            const road = ROADS.get(n.id);
            if (road && !n.uncharted) stoneRow(g, road.line, n.state !== "locked");
          }
          g.restore();
        }}
      />
    </Box>
  );
}

function Note({ slip, up }: { slip: Slip; up: number }) {
  const [w, h] = [slip.w + 3, slip.h + 4];
  return (
    <Box className="px-label" x={slip.x} y={slip.y + up - 1} w={w} h={h}>
      <PixelCanvas
        w={w} h={h} deps={[slip.id, slip.L.join()]}
        draw={(g) => {
          paper(g, 0, 1, slip.w, slip.h, 1 + Math.floor(hash01(slip.id) * 40));
          inked(g, slip.L, 5, 6, "k", "narrow", 8);
        }}
      />
      <p className="px-sr">{slip.L.join(" ")}</p>
    </Box>
  );
}

// --- a dungeon's own page ----------------------------------------------------

/** How far below its first floor the miniature comes in from. */
const DOORSTEP = 26;

interface LandProps {
  dungeon: Dungeon;
  page: PageFit;
  head: number;
  floor: number;
  walk: Walk | null;
  hero: string | undefined;
  shaking: string | null;
  /** Rows of its card. */
  card: number;
  onFloor: (n: TrailNode, line: (to: number) => Vec2[]) => void;
  children: (at: Vec2) => ReactNode;
}
function Land({ dungeon, page, head, floor, walk, hero, shaking, card, onFloor, children }: LandProps) {
  const { save } = useGameState();
  const { cols, tall } = page;
  const wide = cols > W;
  const pic = usePicture(`floor_${dungeon.id}${wide ? "_wide" : ""}`);
  const fit = landFit(page, head, card);
  const h = tall - head;
  const cleared = highestClearedFloorOf(save, dungeon.id);
  const { nodes, spots, runs } = useMemo(() => {
    const spots = floorsAt(dungeon.id, dungeon.floors);
    return { nodes: floorNodes(dungeon, cleared), spots, runs: trailSamples(spots) };
  }, [dungeon, cleared]);
  const quest = openQuest(dungeon, save);
  const line = (to: number) => (to >= floor ? runs.slice(floor - 1, to - 1).flat() : runs.slice(to - 1, floor - 1).flat().reverse());

  // It comes in by the road from below.
  const [arrival, setArrival] = useState<Walk | null>(() => {
    if (prefersReducedMotion()) return null;
    const { x, y } = spots[0];
    return { line: [{ x, y: y + DOORSTEP }, { x, y }], done: () => setArrival(null) };
  });

  return (
    <>
      <Box className="keep-land" x={0} y={head} w={cols} h={h}>
        <Box className="px-label" x={0} y={0} w={cols} h={h}>
          <PixelCanvas
            w={cols} h={h} deps={[pic, fit.ox, cleared]}
            draw={(g) => {
              rect(g, 0, 0, cols, h, "k");
              if (pic) {
                drawWide(g, pic, 0, pic.height, wide ? fit.ox - LEFT : 0, 0, cols);
                onward(g, cols, h, 0, pic.height);
              }
              g.save();
              g.translate(fit.ox, 0);
              runs.forEach((run, i) => stoneRow(g, run, i < cleared, 10, 8));
              g.restore();
            }}
          />
        </Box>
        {nodes.map((n, i) => {
          const boss = n.boss === true;
          const p = spots[i];
          const r = floorSize(boss) + 3;
          const s = r * 2 + 1;
          const pinned = quest !== null && quest !== undefined && quest.floor === i + 1;
          return (
            <button
              key={n.id} type="button" data-node-id={n.id} aria-label={n.state === "locked" ? "Uncharted step, locked" : boss ? "The Lair" : n.label} aria-disabled={n.state === "locked"}
              className={`px-tap atlas-node keep-floor ${n.state}${boss ? " boss" : ""}${shaking === n.id ? " keep-shake" : ""}`}
              style={boxStyle({ x: Math.round(p.x) + fit.ox - r, y: Math.round(p.y) - r, w: s, h: s })} onClick={() => onFloor(n, line)}
            >
              <Box x={0} y={-6} w={s + 6} h={s + 6}>
                <PixelCanvas
                  w={s + 6} h={s + 6} deps={[n.state, boss, pinned]}
                  draw={(g) => {
                    floorMark(g, r, r + 6, n.state, boss);
                    if (pinned) questSeal(g, r + 5, 0);
                  }}
                />
              </Box>
            </button>
          );
        })}
        <div className="keep-mini-lane" style={{ transform: `translate(calc(${fit.ox} * var(--u)), 0)` }}>
          {hero && <Mini id={hero} at={spots[floor - 1] ?? spots[0]} walk={walk ?? arrival} />}
        </div>
      </Box>
      {children(fit.card)}
    </>
  );
}
