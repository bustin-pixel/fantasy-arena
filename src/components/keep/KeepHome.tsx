// ============================================================================
// Home in the pixel look: the gate of the Black Keep by moonlight. HomeScreen
// owns every rule (what is locked, what a tap does); this draws the place and
// lays its buttons over it. The picture stands on the tab bar, so a taller
// window shows more night sky and a wider one more of the yard.
// ============================================================================

import { useEffect, useMemo, useRef } from "react";
import { getAvatar, DEFAULT_AVATAR_ID } from "@/meta/avatars";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { icon, ICONS, rect, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { canWrite } from "@/components/pixel/font";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, paintRoom, usePicture, useRoom, type Sight } from "./art";
import { useClock, useMotion } from "./clock";
import { HOME_FOOT } from "./fit";
import { maskOf, paintMist } from "./mist";
import { Lane, Purses, usePage } from "./parts";
import { MIST } from "./sheets";
import { drawFace } from "./sprites";
import { CHEST_CELL, CHEST_FOOT, CHEST_X, drawPixelChest } from "@/assets/chestPixels";
import { AT_THE_GATE, drawStranger, GROUND, leaning, PACE, STANDS } from "./stranger";
import { ART, caption, fitted, knob, stud, studWidth, tag, tagWidth, wornPlate } from "./ui";

/** What can be tapped on the Home screen. */
export type HotKey = "gate" | "quests" | "arena" | "shop" | "forge" | "endless" | "stranger" | "loot";

export interface Place {
  key: HotKey;
  label: string;
  /** Can't be used right now. */
  blocked: boolean;
  go: () => void;
  /** An alert stud on its label. */
  alert?: string;
}
interface Props {
  places: Place[];
  name: string;
  avatarId: string;
  wins: number;
  /** What a screen reader hears of the plate. */
  plateLabel: string;
  commander: { level: number; freePoints: number };
  gold: number;
  shards: number;
  endless: { open: boolean; best: number };
  /** The dungeon the next of the nine seals lies in: the sign over the gate says so. */
  nextSeal?: string;
  /** Words in the lane above the tab bar. */
  notice: string;
  onProfile: () => void;
  onCommander: () => void;
  onSettings: () => void;
}

/** Where each place stands in the phone's picture, its label's middle and top
 *  row, and its alert stud. In the order they are laid down: later ones lie
 *  over earlier ones where two touch. */
const SPOTS: Record<HotKey, { box: [x: number, y: number, w: number, h: number]; tag?: [cx: number, y: number]; stud?: [x: number, y: number] }> = {
  gate: { box: [57, 163, 82, 134] },
  quests: { box: [0, 202, 54, 63], tag: [24, 252], stud: [41, 245] },
  arena: { box: [147, 193, 48, 72], tag: [171, 252] },
  shop: { box: [0, 268, 67, 86], tag: [33, 341], stud: [46, 334] },
  forge: { box: [120, 262, 75, 92], tag: [165, 341], stud: [181, 334] },
  endless: { box: [55, 330, 86, 60], tag: [97, 367] },
  // (Only while he is there: meta/seals strangerWaits.)
  stranger: { box: [AT_THE_GATE.x - 13, AT_THE_GATE.y - 57, 30, 60], stud: [AT_THE_GATE.x + 11, AT_THE_GATE.y - 62] },
  // (And once he is gone, what he left: lootOwed.)
  loot: { box: [AT_THE_GATE.x - 22, AT_THE_GATE.y - 36, 44, 40], stud: [AT_THE_GATE.x - 27, AT_THE_GATE.y - 42] },
};
const LABELS: Partial<Record<HotKey, string>> = { quests: "QUESTS", arena: "ARENA", shop: "SHOP", forge: "FORGE", endless: "ENDLESS" };

export function KeepHome(p: Props) {
  const rootRef = useRef<HTMLDivElement>(null);
  const page = usePage(rootRef);
  const { cols, view, tall, mid } = page;
  const top = HOME_FOOT - tall;
  const sight: Sight = { cols, rows: tall, mid, top };
  const plateW = plateWidth(p, view);

  return (
    <div className="screen px-screen keep-page keep-home" ref={rootRef}>
      <h1 className="px-sr">Fantasy Arena</h1>
      {/* Stands on the tab bar: a part of a row too many goes off the top. */}
      <div className="keep-ground" style={{ height: `calc(${tall} * var(--u))` }}>
        <Yard sight={sight} open={!p.places.find((s) => s.key === "gate")?.blocked} seal={p.nextSeal} />
        <Mist x={mid + MIST.x} y={MIST.y - top} />
        {p.places.map((s) => (
          <Spot key={s.key} place={s} x={mid} y={-top} endless={p.endless} />
        ))}
        <Plate {...p} w={plateW} />
        <Purses left={3 + plateW} right={view - 21} gold={p.gold} shards={p.shards} />
        <Tap className="settings-btn" x={view - 18} y={3} w={15} h={16} label="Settings" onTap={p.onSettings}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", ART.cog)} />
        </Tap>
      </div>
      <Lane cols={cols} view={view}>{p.notice}</Lane>
    </div>
  );
}

/** What fits on the sign over the gate. */
export const SIGN_W = 74;
function Yard({ sight, open, seal }: { sight: Sight; open: boolean; seal?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = useRoom("home", sight.cols);
  const { weather } = useMotion();
  const { cols, rows, mid, top } = sight;
  useClock(
    ref, weather ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !art) return;
      paintRoom(g, "home", art, sight, t);
      // Cut into the name stone, and painted on the sign over the gate.
      const [x, y] = [mid + 97, -top];
      text(g, "FANTASY ARENA", x + 1, y + 151, "k", { face: "bold", align: "center" });
      text(g, "FANTASY ARENA", x, y + 150, "H", { face: "bold", align: "center" });
      text(g, "DUNGEONS", x, y + 171, open ? "F" : "C", { face: "bold", align: "center", shadow: "K" });
      const to = fitted(seal ?? "gold & legends", SIGN_W);
      text(g, seal ? "Next seal:" : "Descend for", x, y + 181, open ? "D" : "B", { align: "center", shadow: "K" });
      text(g, to.s, x, y + 190, open ? (seal ? "F" : "D") : "B", { face: to.face, align: "center", shadow: "K" });
    },
    [art, cols, rows, mid, top, open, seal]
  );
  return <canvas ref={ref} width={cols} height={rows} className="px-canvas" aria-hidden />;
}

function Mist({ x, y }: { x: number; y: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const img = usePicture("mist");
  const mask = useMemo(() => (img ? maskOf(img) : null), [img]);
  const { weather } = useMotion();
  useClock(
    ref, weather ? 10 : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (g && mask) paintMist(g, mask, t);
    },
    [mask]
  );
  return (
    <Box className="keep-mist" x={x} y={y} w={MIST.w} h={MIST.h}>
      <canvas ref={ref} width={MIST.w} height={MIST.h} className="px-canvas" aria-hidden />
    </Box>
  );
}

/** One place to tap, with its label hung under it. */
function Spot({ place: s, x, y, endless }: { place: Place; x: number; y: number; endless: Props["endless"] }) {
  const { box, tag: at, stud: pin } = SPOTS[s.key];
  const [bx, by, w, h] = box;
  const label = LABELS[s.key];
  const shut = s.blocked;
  const isEndless = s.key === "endless";
  const under = !isEndless ? "" : !endless.open ? "Clear floor 5" : endless.best > 0 ? `Best: Wave ${endless.best}` : "";
  // The label may hang a little outside what is tapped.
  const draw = (g: Ctx) => {
    if (!label && s.alert && pin) stud(g, pin[0] - bx + 8, pin[1] - by + 8, s.alert);
    if (!label || !at) return;
    const tw = tagWidth(label);
    const cx = at[0] - bx + 8;
    const ty = at[1] - by + 8;
    if (isEndless) tag(g, cx - (tw >> 1), ty, label, shut ? "5" : "v", shut ? "c" : "V");
    else tag(g, cx - (tw >> 1), ty, label, shut ? "5" : "D");
    if (isEndless && !endless.open) icon(g, ICONS.lock, cx - (tw >> 1) - 9, ty + 1);
    if (under) text(g, under, cx, ty + 13, shut ? "B" : "C", { align: "center", outline: "K" });
    if (s.alert && pin) stud(g, pin[0] - bx + 8 - (studWidth(s.alert) - 11), pin[1] - by + 8, s.alert);
  };
  return (
    <button
      type="button" className={`px-tap gatehouse-hit ${s.key}`} style={boxStyle({ x: x + bx, y: y + by, w, h })}
      aria-label={s.label} aria-disabled={shut || undefined} onClick={s.go}
    >
      {s.key === "stranger" && <Stranger x={AT_THE_GATE.x - GROUND.x - bx} y={AT_THE_GATE.y - GROUND.y - by} />}
      {s.key === "loot" && <HisChest x={AT_THE_GATE.x - CHEST_X - bx} y={AT_THE_GATE.y - CHEST_FOOT - by} />}
      {(label || s.alert) && (
        <Box className="keep-tag" x={-8} y={-8} w={w + 16} h={h + 16}>
          <PixelCanvas w={w + 16} h={h + 16} deps={[shut, under, s.alert]} draw={draw} />
        </Box>
      )}
    </button>
  );
}

function Stranger({ x, y }: { x: number; y: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const art = usePicture("stranger");
  const { life } = useMotion();
  useClock(
    ref, life ? PACE : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      g.clearRect(0, 0, STANDS.w, STANDS.h);
      drawStranger(g, art, life ? leaning(t) : ["idle", 0], GROUND.x, GROUND.y);
    },
    [art, life]
  );
  return (
    <Box className="keep-stranger px-label" x={x} y={y} w={STANDS.w} h={STANDS.h}>
      <canvas ref={ref} width={STANDS.w} height={STANDS.h} className="px-canvas" aria-hidden />
    </Box>
  );
}

/** Shut, where he used to lean. */
function HisChest({ x, y }: { x: number; y: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const { life } = useMotion();
  useClock(
    ref, FPS,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      g.clearRect(0, 0, CHEST_CELL, CHEST_CELL);
      drawPixelChest(g, "legendary", 0, life ? t * 1000 : 0);
    },
    [life]
  );
  return (
    <Box className="keep-stranger px-label" x={x} y={y} w={CHEST_CELL} h={CHEST_CELL}>
      <canvas ref={ref} width={CHEST_CELL} height={CHEST_CELL} className="px-canvas" aria-hidden />
    </Box>
  );
}

// --- the champion's plate ---------------------------------------------------

/** Under the name: the Commander's level, the points waiting to be spent on a
 *  stud against it, then the wins. */
function record({ commander: { level, freePoints: free }, wins }: Pick<Props, "commander" | "wins">) {
  const lv = `LV ${level}`;
  const badge = textWidth(lv) + 14;
  const pip = free > 0 ? studWidth(String(free)) - 1 : 0;
  return { lv, badge, pip, won: `${wins}W`, wonAt: 27 + badge + pip };
}
/** As wide as its words need, within reason: a phone has the purses beside it,
 *  so a long name is shortened there, but never the record. */
function plateWidth(p: Props, view: number): number {
  const { won, wonAt } = record(p);
  const wide = view > 240;
  return Math.max(84, Math.min(wide ? 150 : 96, textWidth(p.name.toUpperCase(), "bold") + 29), Math.min(wide ? 150 : 116, wonAt + textWidth(won) + 6));
}

function Plate({ name, avatarId, wins, plateLabel, commander, onProfile, onCommander, w }: Props & { w: number }) {
  const epoch = useSpriteEpoch();
  // A new canvas can beat its sprite here: ask again once it has landed.
  const face = (getAvatar(avatarId) ?? getAvatar(DEFAULT_AVATAR_ID)!).portraitDefId;
  useEffect(() => undefined, [epoch]);
  const written = canWrite(name.toUpperCase());
  const label = fitted(name.toUpperCase(), w - 28, ["bold", "body", "narrow"]);
  const { freePoints: free } = commander;
  const { lv, badge, won, wonAt } = record({ commander, wins });
  const said = `Commander, level ${commander.level}${free > 0 ? `, ${free} talent point${free === 1 ? "" : "s"} to spend` : ""}`;
  return (
    <>
      <Tap className="profile-plate-edit" x={3} y={3} w={w} h={25} label={plateLabel} onTap={onProfile}>
        <PixelCanvas
          w={w} h={25} deps={[label.s, face, won, wonAt, epoch]}
          draw={(g) => {
            wornPlate(g, 0, 0, w, 25, true);
            rect(g, 3, 3, 19, 19, "k");
            rect(g, 4, 4, 17, 17, "a");
            rect(g, 5, 5, 15, 15, "m");
            if (!drawFace(g, face, 5, 5, 15)) icon(g, ART.helm, 7, 7);
            rect(g, 4, 4, 17, 1, "G");
            rect(g, 4, 4, 1, 17, "G");
            rect(g, 4, 20, 17, 1, "h");
            rect(g, 20, 4, 1, 17, "h");
            if (written) text(g, label.s, 25, 4, "D", { face: label.face, shadow: "K" });
            text(g, won, wonAt, 15, "C", { face: textWidth(won) > w - 3 - wonAt ? "narrow" : "body" });
          }}
        />
        {/* Letters ours don't have (names may hold any): the page's own type. */}
        {!written && <span className="keep-name" aria-hidden>{name}</span>}
      </Tap>
      <Tap className="profile-crest" x={27} y={16} w={badge} h={10} label={said} onTap={onCommander}>
        <PixelCanvas
          w={badge} h={10} deps={[lv, free]}
          draw={(g) => {
            rect(g, 0, 0, badge, 10, "k");
            rect(g, 1, 1, badge - 2, 8, "w");
            rect(g, 1, 1, badge - 2, 1, free > 0 ? "E" : "G");
            rect(g, 1, 1, 1, 8, free > 0 ? "E" : "G");
            rect(g, 1, 8, badge - 2, 1, "h");
            rect(g, badge - 2, 1, 1, 8, "h");
            icon(g, ART.star, 3, 2);
            text(g, lv, 10, 2, "H");
          }}
        />
        {free > 0 && (
          <Box className="keep-pip" x={badge - 1} y={-1} w={studWidth(String(free))} h={11}>
            <PixelCanvas w={studWidth(String(free))} h={11} deps={[free]} draw={(g) => stud(g, 0, 0, String(free))} />
          </Box>
        )}
      </Tap>
    </>
  );
}
