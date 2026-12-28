// ============================================================================
// XP Stones on a unit's page: the ones you own under its XP bar, and what one
// would do for this unit before it is used. Nothing is shown to a player who has
// none. The rules are meta/stones.
// ============================================================================

import { playStinger } from "@/audio/music";
import { playSfx } from "@/audio/sfx";
import { getUnitDef } from "@/data/units";
import { XP_STONES, type StoneId } from "@/meta/economy";
import { levelFromXp, levelStatMultipliers, xpForNext, xpIntoLevel } from "@/meta/leveling";
import { STONE_GAP, STONE_ORDER, stoneLevel, stonesOwned, stoneUse, type StoneBag } from "@/meta/stones";
import { button, nails, plate, rect, text, textWidth, wrapText, type Ink } from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { stoneBox, stoneGives, stoneInk, type StoneArt } from "@/components/shop/stones";
import type { Block } from "./KeepUnit";
import { heading, LINE, lines, tag } from "./panelArt";
import { BODY } from "./panelFit";
import { Paper } from "./parts";

/** What a unit's page has to know of them. */
export interface StoneStore {
  bag: StoneBag;
  /** Everybody's XP: the best of them sets the limit. */
  unitXp: Record<string, number>;
  boost: Record<string, number>;
  onUse: (id: StoneId) => void;
}

const BOX = 40;
const rooms = (n: number) => `${n} more room${n === 1 ? "" : "s"} won`;

/** Double XP still running, and the stones to be used. */
export function stoneBlocks(defId: string, store: StoneStore, art: StoneArt | null, onRead: (id: StoneId) => void): Block[] {
  const { w } = BODY;
  const blocks: Block[] = [];
  const left = store.boost[defId] ?? 0;
  if (left > 0) {
    const s = `Double XP: ${rooms(left)}`;
    blocks.push({
      key: "boost", className: "detail-boost px-label", h: 9, gap: 5, say: s, deps: [s],
      draw: (g) => {
        rect(g, 1, 2, 3, 3, "l");
        text(g, s, 8, 0, "l", { shadow: "K" });
      },
    });
  }
  if (stonesOwned(store.bag) === 0) return blocks;
  blocks.push({ key: "title stones", h: 8, gap: 4, say: "XP Stones", deps: [], draw: (g) => heading(g, "XP STONES", 0, 0, w) });
  if (!stoneUse(store, "small", defId)) {
    const limit = stoneLevel(store.unitXp);
    const words = limit > 1
      ? `They stop at level ${limit}, ${STONE_GAP} under your highest unit.`
      : `They work ${STONE_GAP} levels or more under your highest unit.`;
    const L = wrapText(words, w);
    blocks.push({ key: "no stones", h: L.length * LINE, gap: 5, say: words, deps: [words], draw: (g) => lines(g, L, 0, 0, "B") });
    return blocks;
  }
  blocks.push({
    key: "stones", h: BOX, gap: 6,
    own: (y) =>
      STONE_ORDER.filter((id) => store.bag[id]).map((id, i) => {
        const n = `x${store.bag[id]}`;
        return (
          <Tap key={id} className="keep-stone" x={BODY.x + i * (BOX + 2)} y={y} w={BOX} h={BOX} label={`Use a ${XP_STONES[id].name}, ${store.bag[id]} owned`} onTap={() => onRead(id)}>
            <PixelCanvas
              w={BOX} h={BOX} deps={[art, n]}
              draw={(g) => {
                stoneBox(g, art, id, 0, 0, BOX, BOX, 33, true);
                tag(g, BOX - 2 - textWidth(n, "narrow") - 6, 2, n, "a", "c", "D");
              }}
            />
          </Tap>
        );
      }),
  });
  return blocks;
}

const SHEET_W = 175;
/** One stone, held up to this unit. It stays open while there is another to use. */
export function StoneSheet({ id, defId, store, art, page, onClose }: {
  id: StoneId; defId: string; store: StoneStore; art: StoneArt | null; page: { view: number; rows: number }; onClose: () => void;
}) {
  const use = stoneUse(store, id, defId);
  const own = store.bag[id] ?? 0;
  if (!use || own === 0) return null;
  const w = SHEET_W;
  const def = getUnitDef(defId);
  const { c } = stoneInk(id);
  const now = store.unitXp[defId] ?? 0;
  const [from, to] = [levelFromXp(now), levelFromXp(use.xp)];
  const limit = stoneLevel(store.unitXp);
  const { wins } = XP_STONES[id];

  const says: { s: string; ink: Ink }[] = [];
  if (wins > 0) {
    const left = store.boost[defId] ?? 0;
    says.push({ s: `${def.name} earns double XP in the next ${wins + left} dungeon rooms it helps to win.`, ink: "l" });
    if (left > 0) says.push({ s: `${left} of them are left from the last stone.`, ink: "B" });
    says.push({ s: `Double XP stops at level ${limit}, ${STONE_GAP} under your highest unit.`, ink: "B" });
  } else {
    if (to > from) {
      const [a, b] = [levelStatMultipliers(from), levelStatMultipliers(to)];
      says.push({ s: `HP ${Math.round(def.hp * a.hp)}\u2192${Math.round(def.hp * b.hp)} \u00b7 DMG ${Math.round(def.damage * a.dmg)}\u2192${Math.round(def.damage * b.dmg)}`, ink: "l" });
    } else {
      says.push({ s: `${amount((xpForNext(use.xp) ?? 0) - xpIntoLevel(use.xp))} XP more to level ${from + 1}.`, ink: "B" });
    }
    if (use.lost > 0) says.push({ s: `Only ${amount(use.xp - now)} XP of it count: stones stop at level ${limit}.`, ink: "E" });
  }
  const step = wins > 0 ? "" : to > from ? `Level ${from} \u2192 ${to}` : `Level ${from}`;
  const name = wrapText(XP_STONES[id].name, w - 70, "bold");
  const facts = [{ s: stoneGives(id), ink: c }, { s: `Owned \u00d7${own}`, ink: "B" as Ink }, { s: `For ${def.name}`, ink: "B" as Ink }];
  const body = says.map(({ s, ink }) => ({ L: wrapText(s, w - 18), ink }));
  const top = 9 + Math.max(47, name.length * 10 + 2 + facts.length * LINE) + 7;
  const h = top + (step ? 14 : 0) + body.reduce((n, b) => n + b.L.length * LINE + 3, 0) + 30;
  return (
    <Paper w={w} h={h} page={page} label={`${XP_STONES[id].name} for ${def.name}`} onClose={onClose}>
      <Box className="px-label" x={-1} y={-1} w={w + 2} h={h + 2}>
        <PixelCanvas
          w={w + 2} h={h + 2} deps={[art, id, own, now, h]}
          draw={(g) => {
            rect(g, 0, 0, w + 2, h + 2, "k");
            g.save();
            g.translate(1, 1);
            rect(g, 0, 0, w, h, c);
            plate(g, 1, 1, w - 2, h - 2, "a", "c", "K");
            nails(g, 6, 4, w - 12, 12);
            stoneBox(g, art, id, 8, 9, 48, 47, 40);
            name.forEach((l, i) => text(g, l, 62, 11 + i * 10, "D", { face: "bold", shadow: "K" }));
            facts.forEach(({ s, ink }, i) => text(g, s, 62, 12 + name.length * 10 + i * LINE, ink, { shadow: "K" }));
            let y = top;
            if (step) {
              text(g, step, w >> 1, y, to > from ? "H" : "D", { face: "bold", align: "center", shadow: "k" });
              y += 14;
            }
            for (const b of body) {
              lines(g, b.L, 9, y, b.ink);
              y += b.L.length * LINE + 3;
            }
            g.restore();
          }}
        />
      </Box>
      <p className="px-sr" role="status">{`${facts.map((f) => f.s).join(". ")}. ${step}. ${says.map((s) => s.s).join(" ")}`}</p>
      <Tap className="keep-act" x={8} y={h - 26} w={58} h={19} label="Close" onTap={onClose}>
        <PixelCanvas w={58} h={19} deps={[]} draw={(g) => button(g, 0, 0, 58, 18, "CLOSE", "iron")} />
      </Tap>
      <Tap className="keep-act" x={71} y={h - 26} w={w - 79} h={19} label={`Use it on ${def.name}`} onTap={() => {
        if (to > from) playStinger("levelup");
        else playSfx(wins > 0 ? "boonChime" : "uiEquip");
        store.onUse(id);
      }}>
        <PixelCanvas w={w - 79} h={19} deps={[]} draw={(g) => button(g, 0, 0, w - 79, 18, "USE IT", "gold")} />
      </Tap>
    </Paper>
  );
}
