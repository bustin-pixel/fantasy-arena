// ============================================================================
// The battle's buttons, wherever they stand: on the bar and over the field, or
// at the arena's sides on a computer (WarSides).
// ============================================================================

import { useState } from "react";
import type { BattleUiState } from "@/hooks/useBattleEngine";
import { SPELLS } from "@/meta/commander";
import { getSettings, speedOpen, SPEEDS, updateSettings } from "@/state/settings";
import { playSfx } from "@/audio/sfx";
import { button, icon, ICONS, rect, text, textWidth } from "@/components/pixel/kit";
import { Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { knob } from "@/components/keep/ui";
import { WAR_MARK } from "./art";

interface At {
  x: number;
  y: number;
}

export function Leave({ x, y, onExit }: At & { onExit: () => void }) {
  return (
    <Tap className="war-small" x={x} y={y} w={17} h={18} label="Leave battle" onTap={onExit}>
      <PixelCanvas w={17} h={18} deps={[]} draw={(g) => knob(g, 0, 0, 17, "iron", WAR_MARK.close)} />
    </Tap>
  );
}

export function Sound({ x, y }: At) {
  const [muted, setMuted] = useState(getSettings().muted);
  return (
    <Tap
      className="war-small" x={x} y={y} w={17} h={18} label={muted ? "Unmute audio" : "Mute audio"} pressed={muted}
      onTap={() => {
        setMuted(updateSettings({ muted: !getSettings().muted }).muted);
        // Only heard when the sound comes back, which says so.
        playSfx("uiSelect");
      }}
    >
      <PixelCanvas w={17} h={18} deps={[muted]} draw={(g) => knob(g, 0, 0, 17, "iron", muted ? WAR_MARK.mute : WAR_MARK.sound)} />
    </Tap>
  );
}

export const REGROUP_W = 72;
export function Regroup({ x, y, onTap }: At & { onTap: () => void }) {
  return (
    <Tap
      className="war-press" x={x} y={y} w={REGROUP_W} h={18} label="Regroup: place your warband yourself"
      onTap={() => {
        playSfx("uiSelect");
        onTap();
      }}
    >
      <PixelCanvas
        w={REGROUP_W} h={18} deps={[]}
        draw={(g) => {
          button(g, 0, 0, REGROUP_W, 17, "", "iron");
          icon(g, WAR_MARK.again, 9, 5);
          text(g, "REGROUP", 20, 5, "D", { face: "bold", shadow: "k" });
        }}
      />
    </Tap>
  );
}

const half = (s: number): boolean => s % 1 > 0;
const speedW = (s: number): number => (half(s) ? 27 : 19);
const speedX = (i: number): number => SPEEDS.slice(0, i).reduce((x, s) => x + speedW(s) + 2, 0);
/** (On a phone the longest spell of the commander has the rest of the row.) */
export const SPEEDS_W = speedX(SPEEDS.length) - 2;
/** 2.5x hangs under a padlock until this dungeon has been beaten on this difficulty
 *  (`fast`): a tap on it then only says so. */
export function Speeds({ x, y, speed, fast, onSpeed, onShut }: At & { speed: number; fast: boolean; onSpeed: (s: number) => void; onShut: () => void }) {
  return (
    <>
      {SPEEDS.map((s, i) => (
        <Tap
          key={s} className="war-press" x={x + speedX(i)} y={y} w={speedW(s)} h={20}
          label={`Speed ${s}\u00d7${speedOpen(s, fast) ? "" : ", locked"}`} pressed={speed === s}
          onTap={() => {
            if (!speedOpen(s, fast)) {
              playSfx("uiDeny");
              return onShut();
            }
            playSfx("uiSelect", 1 + i * 0.1);
            onSpeed(s);
          }}
        >
          <PixelCanvas
            w={speedW(s)} h={20} deps={[speed === s, fast]}
            draw={(g) => {
              const on = speed === s;
              knob(g, 0, 0, speedW(s), on ? "ember" : "iron", "", 19);
              if (!speedOpen(s, fast)) {
                text(g, String(s), 2, 6, "6", { face: "bold", shadow: "k" });
                return icon(g, ICONS.lock, speedW(s) - 9, 5);
              }
              text(g, String(s), half(s) ? 3 : 5, 6, on ? "F" : "D", { face: "bold", shadow: on ? "o" : "k" });
              text(g, "\u00d7", half(s) ? 21 : 12, 7, on ? "E" : "6", { shadow: on ? "o" : "k" });
            }}
          />
        </Tap>
      ))}
    </>
  );
}

type Charge = NonNullable<BattleUiState["commanderSpell"]>;
export const spellWidth = (spell: Charge["spell"]): number => textWidth(SPELLS[spell].name, "bold") + 25;
/** The commander's one charge a battle: spent, it stays and greys. */
export function Spell({ x, y, spell, onCast }: At & { spell: Charge; onCast: () => void }) {
  const w = spellWidth(spell.spell);
  const { name, description } = SPELLS[spell.spell];
  return (
    <Tap
      className={`war-press cmd-spell${spell.ready ? " ready" : ""}`} x={x} y={y} w={w} h={20} disabled={!spell.ready}
      label={`${name}: ${description}`} title={description}
      onTap={() => {
        playSfx("uiConfirm");
        onCast();
      }}
    >
      <PixelCanvas
        w={w} h={20} deps={[spell.spell, spell.ready]}
        draw={(g) => {
          button(g, 0, 0, w, 19, "", spell.ready ? "ember" : "off");
          icon(g, WAR_MARK.crown, 6, 6);
          if (!spell.ready) WAR_MARK.crown.forEach((r, j) => [...r].forEach((c, i) => c !== "." && rect(g, 6 + i, 6 + j, 1, 1, "4")));
          text(g, name, 19, 6, spell.ready ? "F" : "5", { face: "bold", shadow: spell.ready ? "o" : undefined });
        }}
      />
    </Tap>
  );
}
