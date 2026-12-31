// ============================================================================
// The Profile: the chosen unit in a gilt frame with its name
// and title on a plate, and under (or beside) it the name to write, the titles
// earned and every icon. Its rules are components/profile/useProfile.
// ============================================================================

import { wornRarity } from "@/assets/wardrobe";
import { useRef } from "react";
import { NO_TITLES, useProfile } from "@/components/profile/useProfile";
import { getAvatar, DEFAULT_AVATAR_ID } from "@/meta/avatars";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { titleLabel } from "@/meta/bestiaryRewards";
import { MAX_USERNAME_LENGTH } from "@/state/persistence";
import { canWrite } from "@/components/pixel/font";
import { button, clipped, dim, ellipse, icon, ICONS, plate, rarityFrame, rect, stoneWall, text, textWidth, type Ctx } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { FPS, usePicture } from "./art";
import { FRAME } from "./atlasSheets";
import { useClock, useMotion } from "./clock";
import { NameField } from "./NameField";
import { Overlay, Scroll } from "./Overlay";
import { lines, MARK } from "./panelArt";
import { usePage } from "./parts";
import { head, iron } from "./sheetArt";
import { EDGES, FOOT_H, FRAME_PIC, ICON, iconGrid, NAMED, OPENING, PAGE, pairFit, STAND, standAt, titlePlan } from "./sheetFit";
import { drawFace, drawUnit, heightOf, paceOf, reachOf } from "./sprites";
import { chip, glow, knob } from "./ui";

export function KeepProfile({ onClose }: { onClose: () => void }) {
  const p = useProfile(onClose);
  const { save } = p;
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const wall = usePicture("frame");
  const epoch = useSpriteEpoch();

  const fit = pairFit(page, 420, FRAME_PIC, { h: 286, pic: FRAME.h });
  const { two, right } = fit;
  const w = PAGE - 10;
  const titles = titlePlan(p.titles.map((id) => ({ id, label: titleLabel(id) ?? id })), NO_TITLES, w);
  const gridW = two ? right.w - 10 : w;
  const grid = iconGrid(p.icons.length, gridW);

  // Rows of what scrolls on the left (or only) page.
  const at = { name: 6, title: 40, icon: 40 + 11 + titles.h + 7 };
  const gridAt = at.icon + 13;
  const face = (getAvatar(save.avatarId) ?? getAvatar(DEFAULT_AVATAR_ID)!).portraitDefId;

  const icons = (x: number, y: number) => (
    <div className="px-box avatar-grid" role="listbox" aria-label="Choose an icon" style={boxStyle({ x, y, w: gridW, h: grid.h })}>
      {p.icons.map((id, i) => {
        const def = getUnitDef(id);
        const locked = !save.unlockedUnits.includes(id);
        const on = id === save.avatarId;
        return (
          <button
            key={id} type="button" role="option" aria-selected={on} disabled={locked} title={locked ? `${def.name} \u2014 unlock to wear` : def.name} aria-label={locked ? `${def.name} (locked)` : def.name}
            className={`px-tap avatar-cell${on ? " selected" : ""}${locked ? " locked" : ""}`} style={boxStyle({ ...grid.at(i), w: ICON.w, h: ICON.h })} onClick={() => p.wearIcon(id)}
          >
            <Box className="px-label" x={-2} y={-2} w={ICON.w + 4} h={ICON.h + 4}>
              <PixelCanvas
                w={ICON.w + 4} h={ICON.h + 4} deps={[id, on, locked, epoch]}
                draw={(g) => {
                  g.save();
                  g.translate(2, 2);
                  if (on) glow(g, 0, 0, ICON.w, ICON.h);
                  rarityFrame(g, 0, 0, ICON.w, ICON.h, wornRarity(id));
                  // As tall as the frame is inside, and trimmed to its width.
                  drawFace(g, id, 2, 3, ICON.h - 5, -1);
                  g.restore();
                  if (!locked) return;
                  dim(g, 2, 2, ICON.w, ICON.h, 0.38, 0.1);
                  rect(g, ICON.w - 10, ICON.h - 11, 11, 11, "k");
                  icon(g, ICONS.lock, ICON.w - 8, ICON.h - 10);
                }}
              />
            </Box>
          </button>
        );
      })}
    </div>
  );

  return (
    <Overlay pageRef={pageRef} className="keep-profile" onClose={p.commitAndClose}>
      <div className="px-box profile-sheet" role="dialog" aria-label="Edit profile" style={boxStyle(fit)} onClick={(e) => e.stopPropagation()}>
        <Box className="px-label" x={-1} y={-1} w={fit.w + 2} h={fit.h + 2}>
          <PixelCanvas
            w={fit.w + 2} h={fit.h + 2} deps={[two]}
            draw={(g) => {
              const [iw, ih] = [fit.w - EDGES * 2, fit.h - EDGES * 2];
              iron(g, 1, 1, fit.w, fit.h);
              g.save();
              g.translate(1, 1);
              rect(g, EDGES - 1, EDGES - 1, iw + 2, ih + 2, "k");
              stoneWall(g, EDGES, EDGES, iw, ih, 5);
              dim(g, EDGES, EDGES, iw, ih, 0.72, 1);
              rect(g, EDGES, fit.under, PAGE, 1, "k");
              if (two) rect(g, EDGES + PAGE, EDGES, 1, ih, "k");
              g.restore();
            }}
          />
          <h2 className="px-sr">Your Profile</h2>
        </Box>
        <Portrait id={face} wall={wall} h={fit.pic} name={p.draft.trim() || save.username} title={titleLabel(save.title)} epoch={epoch} />

        <Scroll x={EDGES} y={fit.under + 1} w={PAGE} h={(two ? fit.h - EDGES : fit.foot) - fit.under - 1} tall={two ? at.icon : gridAt + grid.h + 3}>
          <Heading s="Name" x={5} y={at.name} w={w} />
          <NameField
            x={5} y={at.name + 11} w={w} label="Name" value={p.draft} max={MAX_USERNAME_LENGTH} placeholder={save.username} onChange={p.setDraft} onEnter={p.commitAndClose}
          />
          <Heading s="Title" x={5} y={at.title} w={w} />
          {titles.none.length > 0 ? (
            <Box className="profile-title-empty" x={5} y={at.title + 11} w={w} h={titles.h}>
              <PixelCanvas w={w} h={titles.h} deps={[]} draw={(g) => lines(g, titles.none, 0, 0, "C")} />
              <p className="px-sr">{NO_TITLES}</p>
            </Box>
          ) : (
            <div className="px-box title-grid" role="listbox" aria-label="Choose a title" style={boxStyle({ x: 5, y: at.title + 11, w, h: titles.h })}>
              {titles.chips.map((c) => {
                const on = save.title === c.id;
                return (
                  <button
                    key={c.id ?? "none"} type="button" role="option" aria-selected={on} aria-label={c.s} className={`px-tap keep-chip title-cell${on ? " selected" : ""}`}
                    style={boxStyle({ x: c.x, y: c.y, w: c.w, h: 13 })} onClick={() => p.wearTitle(c.id)}
                  >
                    <PixelCanvas w={c.w} h={13} deps={[c.s, on]} draw={(g) => chip(g, c.s, on)} />
                  </button>
                );
              })}
            </div>
          )}
          {!two && <Heading s="Icon" x={5} y={at.icon} w={w} />}
          {!two && icons(5, gridAt)}
        </Scroll>
        {two && (
          <>
            <Heading s="Icon" x={right.x + 5} y={EDGES + 7} w={right.w - 28} />
            <Scroll x={right.x} y={EDGES + 19} w={right.w} h={fit.foot - EDGES - 19} tall={grid.h + 5}>{icons(5, 3)}</Scroll>
          </>
        )}

        <Tap className="detail-close keep-small" x={fit.w - EDGES - 17} y={EDGES + 2} w={15} h={16} label="Close" onTap={p.commitAndClose}>
          <PixelCanvas w={15} h={16} deps={[]} draw={(g) => knob(g, 0, 0, 15, "iron", MARK.close)} />
        </Tap>
        <Box x={right.x} y={fit.foot} w={right.w} h={FOOT_H}>
          <PixelCanvas w={right.w} h={FOOT_H} deps={[]} draw={(g) => plate(g, 0, 0, right.w, FOOT_H, "b", "d", "a")} />
          <Tap className="keep-done" x={3} y={3} w={right.w - 6} h={18} label="Done" onTap={p.commitAndClose}>
            <PixelCanvas w={right.w - 6} h={18} deps={[]} draw={(g) => button(g, 0, 0, right.w - 6, 17, "DONE", "gold")} />
          </Tap>
        </Box>
      </div>
    </Overlay>
  );
}

function Heading({ s, x, y, w }: { s: string; x: number; y: number; w: number }) {
  return (
    <Box x={x} y={y} w={w} h={9}>
      <PixelCanvas w={w} h={9} deps={[s]} draw={(g) => head(g, s, 0, 0, w)} />
      <h3 className="px-sr">{s}</h3>
    </Box>
  );
}

interface PortraitProps {
  id: string;
  wall: HTMLImageElement | null;
  h: number;
  name: string;
  title: string | null;
  epoch: number;
}
/** The unit whose icon is worn, whole, as it breathes; the name as it is being
 *  written and the title that is worn on a plate under it. */
function Portrait({ id, wall, h, name, title, epoch }: PortraitProps) {
  const ref = useRef<HTMLCanvasElement>(null);
  const { life } = useMotion();
  const ours = canWrite(name);
  const w = Math.min(PAGE - 8, Math.max(ours ? textWidth(name) : 100, title ? textWidth(title) : 0) + 20);
  const plateH = title ? 24 : 15;
  const y = h - NAMED;
  useClock(ref, paceOf(life ? FPS : 0, [id]), (t) => {
    const g = ref.current?.getContext("2d");
    if (!g || !wall) return;
    g.drawImage(wall, 7, FRAME.h - h, PAGE, h, 0, 0, PAGE, h);
    const at = standAt(heightOf(id, true), reachOf(id, true) ?? [0, 0]);
    clipped(g, OPENING.x, h - FRAME.h + OPENING.y, OPENING.w, OPENING.h, () => {
      ellipse(g, at.x, h - at.up, 20, 4, "K", 2);
      drawUnit(g, id, at.x, h - at.up, t, { boxed: true });
    });
    namePlate(g, STAND.x - (w >> 1), y, w, plateH, ours ? name : "", title);
  }, [id, wall, h, name, title, epoch]);
  return (
    <Box className="px-label" x={EDGES} y={EDGES} w={PAGE} h={h}>
      <canvas ref={ref} width={PAGE} height={h} className="px-canvas" aria-hidden />
      {!ours && <span className="keep-plain" style={boxStyle({ x: STAND.x - (w >> 1) + 6, y: y + 3, w: w - 12, h: 10 })} aria-hidden>{name}</span>}
      <p className="px-sr">{name}{title ? `, ${title}` : ""}</p>
    </Box>
  );
}
function namePlate(g: Ctx, x: number, y: number, w: number, h: number, name: string, title: string | null): void {
  rect(g, x + 1, y, w - 2, h, "k");
  rect(g, x, y + 1, w, h - 2, "k");
  rect(g, x + 1, y + 1, w - 2, h - 2, "h");
  rect(g, x + 1, y + 1, w - 2, 1, "H");
  rect(g, x + 2, y + 2, w - 4, h - 4, "x");
  for (const [i, j] of [[3, 3], [w - 5, 3], [3, h - 5], [w - 5, h - 5]]) rect(g, x + i, y + j, 2, 2, "H");
  const cx = x + (w >> 1) + 1;
  text(g, name, cx, y + 4, "F", { align: "center", shadow: "k" });
  if (title) text(g, title, cx, y + 13, "C", { align: "center", shadow: "k" });
}
