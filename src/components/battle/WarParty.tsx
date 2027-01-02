// ============================================================================
// The party on a computer: a box for each of the player's own, hung under the
// clock at the arena's left side. A face, what is left of it, what it is
// casting, its abilities filling up until they are ready again, and the pets it
// has out (party.ts reads all that off the fight). While the band sits at the
// fire a box opens its unit's Info, to change its gear for the next room.
// ============================================================================

import { wornQuality, wornRarity } from "@/assets/wardrobe";
import { useRef } from "react";
import { getUnitDef } from "@/data/units";
import { ailMark, levelPlate } from "@/engine/PixelMarks";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { TICK_RATE } from "@/utils/constants";
import { dim, icon, rarityFrame, RARITY_INK, rect, text, textWidth, type Ctx, type Ink } from "@/components/pixel/kit";
import { Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { useClock } from "@/components/keep/clock";
import { iron, SHEET_MARK } from "@/components/keep/sheetArt";
import { drawFace } from "@/components/keep/sprites";
import { fitted } from "@/components/keep/ui";
import { WAR_MARK } from "./art";
import { SIDE_W } from "./fit";
import { casts, LOOSE, petsOf, timersOf, type Party, type PartyMember, type PartyPet, type PartyTimer } from "./party";

/** Rows of chain between two boxes. */
const LINKS = 5;
const PORTRAIT = 24;
interface Track {
  x: number;
  w: number;
}
/** Life and spell beside the portrait; the abilities under it, the whole box wide, for
 *  their names. */
export const BESIDE: Track = { x: PORTRAIT + 9, w: SIDE_W - PORTRAIT - 12 };
const UNDER: Track = { x: 6, w: SIDE_W - 9 };
/** Rows of one bar, and from one to the next. */
const BAR = 9;
const STEP = 10;
const FPS = 20;
/** A pet's face in its frame, and the row they stand in. */
const PET = 16;
const PET_ROW = PET + 1;
/** So many have a bar beside their face; more of them have it across its foot. */
const ROOMY = 3;
const MOST = 6;

/** Rows over the first of the abilities: portrait, or name, life and spell. */
const headRows = (defId: string): number => (casts(defId) ? 35 : PORTRAIT + 8);
export const boxRows = (defId: string): number =>
  defId === LOOSE ? 16 + PET_ROW + 3 : headRows(defId) + timersOf(defId, wornQuality(defId)).length * STEP + (petsOf(defId, wornQuality(defId)) ? PET_ROW : 0) + 3;
/** Rows of all of them, the chains between them too. */
export const partyRows = (ids: readonly string[]): number => ids.reduce((n, id) => n + boxRows(id) + LINKS, 0);

interface Props {
  /** Who has come in, in the order of the warband. */
  ids: readonly string[];
  now: () => Party;
  x: number;
  y: number;
  /** Rows there are for it. */
  room: number;
  /** Only at the fire. */
  onOpen?: (defId: string) => void;
}
export function WarParty({ ids, now, x, y, room, onOpen }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const shown = useRef("");
  const epoch = useSpriteEpoch();
  const h = partyRows(ids);
  const w = SIDE_W + 2;
  // On a low window all of it is a little smaller.
  const times = Math.min(1, room / h);
  const all = ids.join();
  const rest = !!onOpen;
  const guests = now().members.flatMap((m) => (m.guest ? m.defId : []));
  const tops = ids.map((_, i) => partyRows(ids.slice(0, i)) + LINKS);
  useClock(
    ref,
    FPS,
    () => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      const { members, loose } = now();
      const party = members.filter((m) => ids.includes(m.defId));
      const looks = `${epoch}:${rest}:${all}:${party.map(lookOf).join("|")}:${petLook(loose)}`;
      if (looks === shown.current) return;
      shown.current = looks;
      g.clearRect(0, 0, w, h);
      let top = 0;
      for (const m of party) {
        chains(g, top);
        box(g, m, top + LINKS, rest && !m.guest);
        top += LINKS + boxRows(m.defId);
      }
      if (!ids.includes(LOOSE)) return;
      chains(g, top);
      iron(g, 1, top + LINKS + 1, SIDE_W, boxRows(LOOSE) - 2);
      text(g, "Companions", UNDER.x + 1, top + LINKS + 6, "C", { shadow: "K" });
      petRow(g, loose, top + LINKS + 16, "some");
    },
    [all, epoch, h, rest]
  );
  return (
    <div className="px-box war-side war-party" role="group" aria-label="Your warband" style={boxStyle({ x: x - 1 + ((w * (1 - times)) >> 1), y, w: w * times, h: h * times })}>
      <canvas ref={ref} width={w} height={h} className="px-canvas" aria-hidden />
      <span className="px-sr">{ids.map((id) => (id === LOOSE ? "Companions" : getUnitDef(id).name)).join(", ")}</span>
      {onOpen && ids.map((id, i) => {
        if (id === LOOSE || guests.includes(id)) return null;
        const [say, tall] = [`${getUnitDef(id).name}: info and gear`, boxRows(id)];
        return (
          <Tap key={id} className="war-unit" x={0} y={tops[i] * times} w={w * times} h={tall * times} label={say} title={say} onTap={() => onOpen(id)}>
            <PixelCanvas
              w={w} h={tall} deps={[tall]}
              draw={(g) => {
                for (const [bx, by, bw, bh] of [[1, 1, w - 2, 1], [1, tall - 2, w - 2, 1], [1, 1, 1, tall - 2], [w - 2, 1, 1, tall - 2]]) rect(g, bx, by, bw, bh, "F");
              }}
            />
          </Tap>
        );
      })}
    </div>
  );
}

/** Everything the eye can tell apart: it is painted again only when that changes. */
function lookOf(m: PartyMember): string {
  const part = (p: number) => Math.round(p * UNDER.w);
  return [
    m.face, m.level, m.dead, Math.ceil(m.hp), m.maxHp, Math.round(m.shield), m.cast ? m.cast.name + part(m.cast.part) : "", m.ails.join("+"),
    ...m.timers.map((t) => t.state + part(t.part) + seconds(t)), petLook(m.pets),
  ].join();
}
const petLook = (pets: readonly PartyPet[]): string => pets.map((p) => p.defId + Math.round(p.part * UNDER.w)).join();
const seconds = (t: PartyTimer): number => Math.ceil(t.left / TICK_RATE);

function chains(g: Ctx, y: number): void {
  for (const x of [14, SIDE_W - 11]) {
    rect(g, x - 2, y, 5, LINKS, "k");
    for (let i = 0; i < LINKS; i++) rect(g, x - 1 + (i % 2), y + i, i % 2 ? 1 : 3, 1, i % 2 ? "5" : "4");
  }
}

type Fill = readonly [light: Ink, body: Ink, dark: Ink];
const HEALTH: Fill = ["l", "J", "L"];
const SHIELD: Fill = ["D", "5", "4"];
const CAST: Fill = ["F", "G", "h"];
const TIMER: Record<PartyTimer["state"], { fill: Fill; ink: Ink }> = {
  ready: { fill: ["u", "U", "m"], ink: "D" },
  cooling: { fill: ["c", "b", "a"], ink: "6" },
  on: { fill: ["E", "f", "e"], ink: "F" },
  spent: { fill: ["2", "2", "1"], ink: "4" },
};

/** A groove with something in it. */
function groove(g: Ctx, { x, w }: Track, y: number): void {
  rect(g, x, y, w, BAR, "k");
  rect(g, x + 1, y + 1, w - 2, BAR - 2, "1");
}
function filled(g: Ctx, x: number, y: number, w: number, [light, body, dark]: Fill): void {
  rect(g, x, y + 1, w, BAR - 2, body);
  rect(g, x, y + 1, w, 1, light);
  rect(g, x, y + BAR - 2, w, 1, dark);
}

function box(g: Ctx, m: PartyMember, top: number, rest: boolean): void {
  const def = getUnitDef(m.defId);
  const rows = boxRows(m.defId);
  const { x, w } = BESIDE;
  const inside = w - 2;
  iron(g, 1, top + 1, SIDE_W, rows - 2);

  const [px, py] = [6, top + 5];
  rarityFrame(g, px, py, PORTRAIT, PORTRAIT, wornRarity(m.defId));
  drawFace(g, m.face, px + 2, py + 2, PORTRAIT - 4);
  if (m.dead) {
    dim(g, px + 1, py + 1, PORTRAIT - 2, PORTRAIT - 2, 0.4, 0);
    icon(g, SHEET_MARK.skull, px + ((PORTRAIT - 7) >> 1), py + ((PORTRAIT - 7) >> 1));
  }
  if (m.level > 1) g.drawImage(levelPlate(m.level), px - 1, py + PORTRAIT - 7);

  // What ails it, at the end of its name; the first ones where there is no room for all.
  // At the fire nothing does any more: there the bag says that the box opens.
  const marks = rest ? [] : m.ails.map(ailMark).filter((c) => c !== null);
  const bag = rest ? WAR_MARK.bag[0].length + 1 : 0;
  const least = fitted(def.name, inside, ["narrow"]);
  const spare = Math.max(0, Math.floor((w - textWidth(least.s, least.face) - 2) / 11));
  const seen = marks.slice(0, spare);
  const name = fitted(def.name, w - seen.length * 11 - bag - 1);
  text(g, name.s, x, top + 6, m.dead ? "5" : RARITY_INK[wornRarity(m.defId)].c, { face: name.face, shadow: "K" });
  seen.forEach((c, i) => g.drawImage(c, x + w - (i + 1) * 11, top + 3));
  if (rest) icon(g, WAR_MARK.bag, x + w - bag + 1, top + 4);

  let y = top + 15;
  groove(g, BESIDE, y);
  const part = m.maxHp > 0 ? m.hp / m.maxHp : 0;
  const n = part > 0 ? Math.max(1, Math.round(inside * Math.min(1, part))) : 0;
  filled(g, x + 1, y, n, HEALTH);
  // A shield goes on where the health ends; what there is no room for lies along the
  // health's own foot, so that one on a whole unit is seen too.
  const shield = Math.min(inside, Math.round((inside * m.shield) / m.maxHp));
  const s = Math.min(inside - n, shield);
  if (s > 0) filled(g, x + 1 + n, y, s, SHIELD);
  if (shield > s) {
    rect(g, x + 1 + n - (shield - s), y + BAR - 4, shield - s, 1, SHIELD[0]);
    rect(g, x + 1 + n - (shield - s), y + BAR - 3, shield - s, 2, SHIELD[1]);
  }
  const mid = x + (w >> 1);
  text(g, m.dead ? "Fallen" : `${Math.ceil(m.hp)}/${Math.round(m.maxHp)}`, mid, y + 1, m.dead ? "5" : "D", { face: "narrow", align: "center", shadow: "k" });
  if (casts(m.defId)) {
    y += STEP;
    groove(g, BESIDE, y);
    if (m.cast) {
      filled(g, x + 1, y, Math.round(inside * m.cast.part), CAST);
      text(g, fitted(m.cast.name, inside - 2, ["narrow"]).s, mid, y + 1, "D", { face: "narrow", align: "center", shadow: "w" });
    }
  }
  const [ux, room] = [UNDER.x, UNDER.w - 2];
  y = top + headRows(m.defId);
  for (const t of m.timers) {
    groove(g, UNDER, y);
    const { fill, ink } = TIMER[t.state];
    filled(g, ux + 1, y, t.state === "spent" ? room : Math.round(room * t.part), fill);
    const say = t.state === "cooling" ? `${seconds(t)}s` : "";
    const wide = say ? text(g, say, ux + room, y + 1, "D", { face: "narrow", align: "right", shadow: "k" }) + 2 : 0;
    text(g, fitted(t.name, room - 3 - wide, ["narrow"]).s, ux + 4, y + 1, ink, { face: "narrow", shadow: "k" });
    y += STEP;
  }
  const pets = petsOf(m.defId, wornQuality(m.defId));
  if (pets) petRow(g, m.pets, y, pets);
  if (m.dead && m.timers.length) dim(g, ux, top + headRows(m.defId), UNDER.w, m.timers.length * STEP, 0.6, 0.2);
}

/** The pets, small, side by side at the foot of their owner's box: a face and a bar of
 *  health each. Its row is there without any, or the boxes under it would jump about. */
function petRow(g: Ctx, pets: readonly PartyPet[], y: number, many: "one" | "some"): void {
  const { x, w } = UNDER;
  if (pets.length === 0) {
    rect(g, x, y, w, PET, "k");
    rect(g, x + 1, y + 1, w - 2, PET - 2, "1");
    return;
  }
  const over = pets.length > MOST ? pets.length - MOST + 1 : 0;
  const shown = over ? pets.slice(0, MOST - 1) : pets;
  const roomy = pets.length <= ROOMY;
  const slot = many === "one" ? w : roomy ? Math.floor((w + 2) / ROOMY) : Math.floor((w + 1) / MOST);
  shown.forEach((p, i) => {
    const at = x + i * slot;
    rect(g, at, y, PET, PET, "k");
    rect(g, at + 1, y + 1, PET - 2, PET - 2, "2");
    drawFace(g, p.defId, at + 1, y + 1, PET - 2);
    const [bx, by, bw, bh] = roomy ? [at + PET, y + 5, (many === "one" ? w : slot - 2) - PET, 7] : [at, y + PET - 5, PET, 5];
    rect(g, bx, by, bw, bh, "k");
    rect(g, bx + 1, by + 1, bw - 2, bh - 2, "1");
    const n = Math.max(1, Math.round((bw - 2) * p.part));
    rect(g, bx + 1, by + 1, n, bh - 2, HEALTH[1]);
    rect(g, bx + 1, by + 1, n, 1, HEALTH[0]);
    rect(g, bx + 1, by + bh - 2, n, 1, HEALTH[2]);
  });
  if (over) text(g, `+${over}`, x + (MOST - 1) * slot + (PET >> 1), y + 5, "D", { face: "narrow", align: "center", shadow: "k" });
}
