// ============================================================================
// The pixel Settings, worked out in art pixels before anything is drawn: every
// line of the panel with its place, in one column on a phone and two in a wider
// window. What the switches do is in components/settings/useSettings.
// ============================================================================

import type { GameSettings } from "@/state/settings";
import { BACKUP_NOTE, GUIDES_NOTE, RESET_SURE, RESTORE_SURE, VERSION } from "@/components/settings/useSettings";
import { textWidth, wrapText, type ButtonKind, type Ink } from "@/components/pixel/kit";
import type { PageFit } from "./fit";
import { LINE } from "./panelArt";

// --- the panel --------------------------------------------------------------

const EDGE = 3;
/** The turning wheels over it. */
export const WORKS_H = 74;
export interface SettingsFit {
  two: boolean;
  x: number;
  y: number;
  w: number;
  h: number;
  /** Where each column starts in what scrolls, and how wide it is. */
  cols: number[];
  col: number;
  body: { x: number; y: number; w: number; h: number };
}
export function settingsFit({ view, rows }: Pick<PageFit, "view" | "rows">): SettingsFit {
  const two = view >= 400;
  const w = two ? Math.min(484, view - 8) : 187;
  const h = Math.min(rows - 6, two ? 340 : 460);
  const inner = w - EDGE * 2;
  const col = two ? Math.floor((inner - 6 - 6 - 6) / 2) : inner - 12;
  return {
    two, x: (view - w) >> 1, y: (rows - h) >> 1, w, h, col, cols: two ? [6, 6 + col + 6] : [5],
    body: { x: EDGE, y: EDGE + WORKS_H + 1, w: inner, h: h - EDGE * 2 - WORKS_H - 1 },
  };
}

// --- its lines --------------------------------------------------------------

type Flag = "muted" | "damageNumbers" | "screenShake" | "keepAwake" | "reduceMotion" | "pixelArt";
type Volume = "musicVol" | "sfxVol";
export type Control =
  | { kind: "toggle"; id: Flag; on: boolean }
  | { kind: "slider"; id: Volume; v: number; off: boolean }
  | { kind: "seg"; id: "defaultSpeed" | "graphics"; options: string[]; on: number };
export const TOGGLE = { w: 28, h: 13 };
export const SLIDER = { w: 90, h: 15, knob: 13 };
const segWidth = (s: string) => Math.max(20, textWidth(s) + 10);
/** The choices of a line, right-aligned in `w` columns. */
export function segSpots(options: readonly string[], w: number): { x: number; w: number }[] {
  const ws = options.map(segWidth);
  let x = w - 4 - ws.reduce((a, b) => a + b + 1, -1);
  return ws.map((sw) => {
    const spot = { x, w: sw };
    x += sw + 1;
    return spot;
  });
}
const controlWidth = (c: Control, w: number) => (c.kind === "toggle" ? 34 : c.kind === "slider" ? SLIDER.w + 6 : w - segSpots(c.options, w)[0].x + 2);

export type ButtonId = "copy" | "restore" | "confirm" | "reset" | "replayAll";
interface At {
  x: number;
  y: number;
  w: number;
  h: number;
}
export type Line = At &
  (
    | { kind: "head"; s: string; ink: Ink }
    | { kind: "set"; label: string; small: string[]; control: Control }
    | { kind: "note"; L: string[]; ink: Ink; center?: boolean; id: string }
    | { kind: "button"; id: ButtonId; words: string; L: string[]; plain: boolean; look: ButtonKind; disabled?: boolean }
    | { kind: "code"; id: "manual" | "restore" }
    | { kind: "fold"; open: boolean }
    | { kind: "guide"; id: string; title: string; seen: boolean }
  );

export interface SettingsNow {
  s: GameSettings;
  copied: "no" | "yes" | "manual";
  restoring: boolean;
  restoreError: string;
  restoreArmed: boolean;
  resetArmed: boolean;
  /** Whether the list of guides is open, and what is in it. */
  open: boolean;
  guides: { id: string; title: string; seen: boolean }[];
}

/** The lines of each column, one under the other. */
export function settingsPlan(now: SettingsNow, fit: Pick<SettingsFit, "two" | "col" | "cols">): { lines: Line[]; tall: number } {
  const { s } = now;
  const w = fit.col;
  const lines: Line[] = [];
  let [x, y, tall] = [fit.cols[0], 7, 0];

  const head = (words: string, ink: Ink = "H") => {
    lines.push({ kind: "head", s: words, ink, x, y, w, h: LINE });
    y += 11;
  };
  const set = (label: string, small: string, control: Control) => {
    const L = small ? wrapText(small, w - controlWidth(control, w) - 12, "narrow") : [];
    const h = Math.max(21, 14 + L.length * 8);
    lines.push({ kind: "set", label, small: L, control, x, y, w, h });
    y += h + 2;
  };
  const toggle = (label: string, small: string, id: Flag) => set(label, small, { kind: "toggle", id, on: s[id] });
  const slider = (label: string, id: Volume) => set(label, "", { kind: "slider", id, v: s[id], off: s.muted });
  const note = (id: string, words: string, ink: Ink, after = 3) => {
    const L = wrapText(words, w - 2);
    lines.push({ kind: "note", id, L, ink, x: x + 1, y, w: w - 2, h: L.length * LINE });
    y += L.length * LINE + after;
  };
  const push = (id: ButtonId, words: string, look: ButtonKind, bx = x, bw = w, disabled = false) => {
    // One line in capitals, or a smaller one or two where that is too long.
    const one = words.toUpperCase();
    const plain = textWidth(one, "bold") > bw - 8;
    const L = plain ? wrapText(words, bw - 10) : [one];
    const h = L.length > 1 ? 27 : 18;
    lines.push({ kind: "button", id, words, L, plain, look, disabled, x: bx, y, w: bw, h });
    return h;
  };
  const gap = () => (y += 5);

  head("Audio");
  toggle("Mute all", "", "muted");
  slider("Music", "musicVol");
  slider("Effects", "sfxVol");
  gap();
  head("Battle");
  set("Default speed", "", { kind: "seg", id: "defaultSpeed", options: ["1\u00d7", "2\u00d7", "3\u00d7"], on: s.defaultSpeed - 1 });
  toggle("Damage numbers", "", "damageNumbers");
  toggle("Screen shake", "on kills and crits", "screenShake");
  toggle("Keep screen awake", "during battles", "keepAwake");
  gap();
  if (fit.two) [x, y, tall] = [fit.cols[1], 7, y];
  head("Visuals");
  set("Graphics", "Low runs smoother", { kind: "seg", id: "graphics", options: ["High", "Low"], on: s.graphics === "high" ? 0 : 1 });
  toggle("Reduce motion", "stills the scenery", "reduceMotion");
  toggle("Pixel sprites", "off = original hand-drawn art", "pixelArt");
  gap();

  head("Save backup");
  note("backup", BACKUP_NOTE, "C", 4);
  const [copy, restore] = [now.copied === "yes" ? "Copied" : "Copy backup code", now.restoring ? "Cancel" : "Restore from code"];
  const half = (w - 3) >> 1;
  // Beside each other if the longer words of both would fit so.
  const beside = Math.max(textWidth("COPY BACKUP CODE", "bold"), textWidth("RESTORE FROM CODE", "bold")) <= half - 8;
  const copyRows = push("copy", copy, "iron", x, beside ? half : w);
  if (!beside) y += copyRows + 2;
  y += push("restore", restore, "iron", beside ? x + w - half : x, beside ? half : w) + 4;
  const code = (id: "manual" | "restore") => {
    lines.push({ kind: "code", id, x, y, w, h: 46 });
    y += 49;
  };
  if (now.copied === "manual") code("manual");
  if (now.restoring) {
    code("restore");
    if (now.restoreError) note("error", now.restoreError, "E");
    y += push("confirm", now.restoreArmed ? RESTORE_SURE : "Restore this backup", now.restoreArmed ? "ember" : "iron") + 4;
  }
  y += 3;

  head("Guides");
  lines.push({ kind: "fold", open: now.open, x, y, w, h: 19 });
  y += 21;
  if (now.open) {
    y += 1;
    note("guides", GUIDES_NOTE, "C");
    for (const g of now.guides) {
      lines.push({ kind: "guide", ...g, x, y, w, h: 19 });
      y += 21;
    }
    y += push("replayAll", "Replay all", "iron") + 4;
  }
  y += 4;

  head("Danger", "Q");
  y += push("reset", now.resetArmed ? RESET_SURE : "Reset all progress", "ember") + 6;
  // The build on a line of its own where the two don't fit one.
  const cut = VERSION.indexOf(" \u00b7 ");
  const L = textWidth(VERSION) <= w || cut < 0 ? wrapText(VERSION, w) : [VERSION.slice(0, cut), ...wrapText(VERSION.slice(cut + 3), w)];
  lines.push({ kind: "note", id: "version", L, ink: "5", center: true, x, y, w, h: L.length * LINE });
  y += L.length * LINE + 6;
  return { lines, tall: Math.max(tall, y) };
}

/** The button at the end of a guide's line. */
export const REPLAY = { w: 50, label: (seen: boolean) => (seen ? "REPLAY" : "READY") };
/** Its title before that, in the narrow letters if it must. */
export const titleRoom = (w: number) => w - REPLAY.w - 3 - 7 - 3;
export const titleFace = (title: string, w: number) => (textWidth(title) <= titleRoom(w) ? "body" : "narrow");
