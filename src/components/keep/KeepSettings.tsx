// ============================================================================
// The Settings in the pixel look: brass wheels over a list of iron switches.
// Same rules and words as the hand-drawn panel (components/settings/useSettings).
// ============================================================================

import { useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import type { SettingsProps } from "@/components/SettingsPanel";
import { useSettings } from "@/components/settings/useSettings";
import { REPLAYABLE_GUIDES } from "@/meta/guides";
import { button, dim, dither, dot, icon, plate, rect, stoneWall, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { usePicture } from "./art";
import { WORKS } from "./atlasSheets";
import { Overlay, Scroll } from "./Overlay";
import { LINE, lines, MARK } from "./panelArt";
import { usePage } from "./parts";
import { REPLAY, segSpots, settingsFit, settingsPlan, SLIDER, titleFace, TOGGLE, WORKS_H, type ButtonId, type Control, type Line } from "./settingsPlan";
import { head, iron, SHEET_MARK } from "./sheetArt";
import { knob, wornPlate } from "./ui";

export function KeepSettings({ onClose }: SettingsProps) {
  const p = useSettings(onClose);
  const [open, setOpen] = useState(false);
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const fit = settingsFit(page);
  const inner = fit.body.w;
  const wide = inner > WORKS.narrow.w;
  const works = usePicture(wide ? "works_wide" : "works");
  const guides = REPLAYABLE_GUIDES.map((g) => ({ id: g.id, title: g.title, seen: p.save.guides.seen.includes(g.id) }));
  const plan = settingsPlan({ ...p, open, guides }, fit);

  const press: Record<ButtonId, () => void> = {
    copy: p.copyBackup, restore: p.toggleRestoring, confirm: p.restoreBackup, reset: p.reset,
    replayAll: () => {
      playSfx("uiSelect");
      p.replayGuide("all");
    },
  };
  /** The same sounds and side effects as the hand-drawn switches. */
  const change = (c: Control, v: number) => {
    if (c.kind === "slider") return p.set({ [c.id]: v / 100 });
    if (c.kind === "toggle") {
      if (c.id !== "muted") playSfx("uiSelect");
      p.set({ [c.id]: !c.on });
      if (c.id === "muted") playSfx("uiSelect");
      return;
    }
    if (c.id === "defaultSpeed") {
      playSfx("uiSelect", 1 + v * 0.1);
      return p.set({ defaultSpeed: (v + 1) as 1 | 2 | 3 });
    }
    playSfx("uiSelect");
    // Choosing either one answers the "running slowly?" offer.
    p.set({ graphics: v === 0 ? "high" : "low", lowGfxOffered: true });
  };

  const show = (l: Line) => {
    const place = { x: l.x, y: l.y, w: l.w, h: l.h };
    switch (l.kind) {
      case "head":
        return (
          <Box key={`h-${l.s}`} {...place}>
            <PixelCanvas w={l.w} h={l.h} deps={[l.s]} draw={(g) => head(g, l.s, 0, 0, l.w, l.ink)} />
            <h3 className="px-sr">{l.s}</h3>
          </Box>
        );
      case "note":
        return (
          <Box key={`n-${l.id}`} {...place}>
            <PixelCanvas
              w={l.w} h={l.h} deps={[l.L.join(), l.ink]}
              draw={(g) => (l.center ? l.L.forEach((s, i) => text(g, s, l.w >> 1, i * LINE, l.ink, { align: "center", shadow: "K" })) : lines(g, l.L, 0, 0, l.ink))}
            />
            <p className="px-sr" role={l.id === "error" ? "alert" : undefined}>{l.L.join(" ")}</p>
          </Box>
        );
      case "set":
        return <SetLine key={l.label} {...place} label={l.label} small={l.small} control={l.control} onChange={(v) => change(l.control, v)} />;
      case "button":
        return (
          <Tap key={`b-${l.id}`} className={`keep-set-${l.id}`} {...place} label={l.words} disabled={l.disabled} onTap={press[l.id]}>
            <PixelCanvas
              w={l.w} h={l.h} deps={[l.L.join(), l.look]}
              draw={(g) => {
                button(g, 0, 0, l.w, l.h - 1, l.plain ? "" : l.L[0], l.look);
                if (l.plain) l.L.forEach((s, i) => text(g, s, (l.w >> 1) + 1, 5 + i * LINE, l.look === "ember" ? "F" : "D", { align: "center", shadow: l.look === "ember" ? "o" : "k" }));
              }}
            />
          </Tap>
        );
      case "code":
        return <Code key={l.id} {...place} manual={l.id === "manual"} value={l.id === "manual" ? p.backupCode : p.restoreText} onChange={p.typeRestore} />;
      case "fold":
        return (
          <button
            key="fold" type="button" className="px-tap settings-guides" aria-expanded={l.open} aria-label="Replay a guide" style={boxStyle(place)}
            onClick={() => {
              playSfx("uiTap");
              setOpen(!l.open);
            }}
          >
            <PixelCanvas
              w={l.w} h={l.h} deps={[l.open]}
              draw={(g) => {
                plate(g, 0, 0, l.w, l.h, "b", "d", "a");
                text(g, "Replay a guide", 7, 6, "D", { shadow: "k" });
                (l.open ? ["#####", ".###.", "..#.."] : ["#..", "##.", "###", "##.", "#.."]).forEach((r, j) => [...r].forEach((c, i) => c === "#" && dot(g, l.w - 13 + i, (l.open ? 8 : 7) + j, "H")));
              }}
            />
          </button>
        );
      case "guide":
        return (
          <Box key={`g-${l.id}`} {...place}>
            <PixelCanvas
              w={l.w} h={l.h} deps={[l.title]}
              draw={(g) => {
                plate(g, 0, 0, l.w, l.h, "1", "3", "K");
                text(g, l.title, 7, 6, "D", { face: titleFace(l.title, l.w), shadow: "K" });
              }}
            />
            <Tap
              className="settings-guide-btn keep-act" x={l.w - REPLAY.w - 3} y={2} w={REPLAY.w} h={15} disabled={!l.seen} label={`${l.seen ? "Replay" : "Ready"}: ${l.title}`}
              onTap={() => {
                playSfx("uiSelect");
                p.replayGuide(l.id);
              }}
            >
              <PixelCanvas w={REPLAY.w} h={15} deps={[l.seen]} draw={(g) => button(g, 0, 0, REPLAY.w, 14, REPLAY.label(l.seen), l.seen ? "iron" : "off")} />
            </Tap>
          </Box>
        );
    }
  };

  return (
    <Overlay pageRef={pageRef} className="keep-settings" onClose={p.close}>
      <div className="px-box settings-modal" role="dialog" aria-label="Settings" style={boxStyle(fit)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={-1} y={-1} w={fit.w + 2} h={fit.h + 2}>
          <PixelCanvas
            w={fit.w + 2} h={fit.h + 2} deps={[works, inner]}
            draw={(g) => {
              const { x, y } = fit.body;
              const edge = x + 1;
              iron(g, 1, 1, fit.w, fit.h);
              rect(g, edge - 1, edge - 1, inner + 2, fit.h - x * 2 + 2, "k");
              if (works) g.drawImage(works, (works.width - inner) >> 1, 0, inner, WORKS_H, edge, edge, inner, WORKS_H);
              stoneWall(g, edge, y + 1, inner, fit.body.h, 3);
              dim(g, edge, y + 1, inner, fit.body.h, 0.72, 1);
              const s = "Settings";
              const pw = textWidth(s) + 34;
              const px = edge + ((inner - pw) >> 1);
              wornPlate(g, px, edge + 28, pw, 19, true);
              icon(g, SHEET_MARK.cog, px + 9, edge + 34);
              text(g, s, px + 21, edge + 34, "D", { shadow: "k" });
            }}
          />
          <h2 className="px-sr">Settings</h2>
        </Box>
        <Scroll className="settings-body" {...fit.body} tall={plan.tall}>{plan.lines.map(show)}</Scroll>
        <Tap className="detail-close keep-small" x={fit.w - 20} y={5} w={15} h={16} label="Close settings" onTap={p.close}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
      </div>
    </Overlay>
  );
}

// --- one setting ------------------------------------------------------------

interface SetProps {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  small: string[];
  control: Control;
  /** A slider's new value 0..100, a choice's number; a switch just turns. */
  onChange: (v: number) => void;
}
function SetLine({ label, small, control: c, onChange, ...place }: SetProps) {
  const { w, h } = place;
  const cy = (h - TOGGLE.h) >> 1;
  const face = (
    <PixelCanvas
      w={w} h={h} deps={[label, small.join(), c.kind === "toggle" ? c.on : c.kind === "slider" ? `${c.v}${c.off}` : ""]}
      draw={(g) => {
        plate(g, 0, 0, w, h, "1", "3", "K");
        const ty = (h - 7 - small.length * 8) >> 1;
        text(g, label, 7, ty, "D", { shadow: "K" });
        small.forEach((l, i) => text(g, l, 7, ty + 9 + i * 8, "B", { face: "narrow", shadow: "K" }));
        if (c.kind === "toggle") drawToggle(g, w - 33, cy, c.on);
        if (c.kind === "slider") {
          drawSlider(g, w - SLIDER.w - 5, cy - 1, SLIDER.w, c.v);
          if (c.off) dim(g, w - SLIDER.w - 5, 1, SLIDER.w, h - 2, 0.45, 0.1);
        }
      }}
    />
  );
  if (c.kind === "toggle") {
    // The whole line turns it, as its label always has.
    return <button type="button" role="switch" aria-checked={c.on} aria-label={[label, ...small].join(", ")} className="px-tap settings-row" style={boxStyle(place)} onClick={() => onChange(0)}>{face}</button>;
  }
  if (c.kind === "slider") {
    return (
      <Box className="settings-row" {...place}>
        {face}
        <Box className="keep-slide" x={w - SLIDER.w - 5} y={0} w={SLIDER.w} h={h}>
          <input
            type="range" min={0} max={100} value={Math.round(c.v * 100)} disabled={c.off} aria-label={label} onChange={(e) => onChange(Number(e.target.value))}
            onPointerUp={() => c.id === "sfxVol" && playSfx("sword")}
          />
        </Box>
      </Box>
    );
  }
  const spots = segSpots(c.options, w);
  return (
    <div className="px-box settings-row" role="group" aria-label={label} style={boxStyle(place)}>
      {face}
      {c.options.map((s, i) => {
        const on = i === c.on;
        return (
          <Tap key={s} className="settings-seg-btn keep-act" x={spots[i].x} y={cy - 1} w={spots[i].w} h={15} pressed={on} label={`${label}: ${s}`} onTap={() => onChange(i)}>
            <PixelCanvas w={spots[i].w} h={15} deps={[s, on]} draw={(g) => drawChoice(g, spots[i].w, s, on)} />
          </Tap>
        );
      })}
    </div>
  );
}

function drawToggle(g: Ctx, x: number, y: number, on: boolean): void {
  const { w, h } = TOGGLE;
  rect(g, x, y, w, h, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "1");
  rect(g, x + 1, y + 1, w - 2, 1, "K");
  rect(g, x + 1, y + h - 2, w - 2, 1, "3");
  if (on) {
    rect(g, x + 2, y + 2, 14, 9, "L");
    rect(g, x + 2, y + 2, 14, 1, "J");
    dither(g, x + 4, y + 4, 10, 5, "l", 4);
  }
  const kx = on ? x + 15 : x + 1;
  const [face, light, dark] = on ? (["G", "H", "h"] as const) : (["4", "5", "2"] as const);
  rect(g, kx - 1, y - 1, 13, 15, "k");
  rect(g, kx, y, 11, 13, face);
  rect(g, kx, y, 11, 1, light);
  rect(g, kx, y, 1, 13, light);
  rect(g, kx, y + 12, 11, 1, dark);
  for (let i = 0; i < 3; i++) rect(g, kx + 3 + i * 2, y + 3, 1, 7, dark);
}

const RING = ["...###...", ".#######.", ".#######.", "####.####", "###...###", "####.####", ".#######.", ".#######.", "...###..."];
/** A brass ring on a rail, `v` of the way along. */
function drawSlider(g: Ctx, x: number, y: number, w: number, v: number): void {
  const room = w - SLIDER.knob;
  rect(g, x, y + 4, w, 6, "k");
  rect(g, x + 1, y + 5, w - 2, 4, "1");
  const f = Math.round(room * v);
  rect(g, x + 1, y + 5, f + 4, 4, "G");
  rect(g, x + 1, y + 5, f + 4, 1, "H");
  rect(g, x + 1, y + 8, f + 4, 1, "h");
  for (let i = 0; i <= 4; i++) rect(g, x + 6 + Math.round((room * i) / 4), y + 12, 1, 2, "4");
  const kx = x + f;
  RING.forEach((r, j) => [...r].forEach((c, i) => c === "#" && rect(g, kx + i + 1, y + j + 1, 3, 3, "k")));
  RING.forEach((r, j) => [...r].forEach((c, i) => dot(g, kx + i + 2, y + j + 2, c === "#" ? (j < 3 ? "H" : j > 6 ? "h" : "G") : i > 2 && i < 6 && j > 2 && j < 6 ? "x" : "k")));
}

function drawChoice(g: Ctx, w: number, s: string, on: boolean): void {
  rect(g, 0, 0, w, 15, "k");
  rect(g, 1, 1, w - 2, 13, on ? "p" : "b");
  rect(g, 1, 1, w - 2, 1, on ? "E" : "d");
  rect(g, 1, 13, w - 2, 1, on ? "o" : "a");
  text(g, s, (w >> 1) + 1, 4, on ? "F" : "C", { align: "center", shadow: "k" });
}

/** The backup code: one to copy by hand, or one to paste. */
function Code({ manual, value, onChange, ...place }: { x: number; y: number; w: number; h: number; manual: boolean; value: string; onChange: (s: string) => void }) {
  const { w, h } = place;
  const empty = !manual && !value;
  return (
    <div className="px-box keep-code" style={boxStyle(place)}>
      <PixelCanvas
        w={w} h={h} deps={[empty]}
        draw={(g) => {
          rect(g, 0, 0, w, h, "k");
          rect(g, 1, 1, w - 2, h - 2, "1");
          rect(g, 1, 1, w - 2, 1, "K");
          rect(g, 1, h - 2, w - 2, 1, "3");
          if (empty) text(g, "Paste a backup code", 6, 6, "4");
        }}
      />
      <textarea
        className="settings-backup-box" readOnly={manual} value={value} spellCheck={false} aria-label={manual ? "Backup code" : "Backup code to restore"}
        onFocus={(e) => manual && e.currentTarget.select()} onChange={(e) => onChange(e.target.value)}
      />
    </div>
  );
}
