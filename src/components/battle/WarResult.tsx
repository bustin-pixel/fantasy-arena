// ============================================================================
// How the battle ended, and what it paid: the arms over a ribbon, the gold, each
// unit's climb, whoever joined, the chest if it wasn't opened on the floor. The
// rewards scroll if the window is short; the way on never does.
// ============================================================================

import { wornRarity } from "@/assets/wardrobe";
import { memo, useContext, useRef, useState } from "react";
import type { BattleRewards } from "@/meta/rewards";
import type { BoonTally } from "@/engine/EndlessController";
import { bestiaryLines, type BestiaryLine, type ResultWords } from "@/meta/resultWords";
import { nextTier, TIER_LABEL, type TierId } from "@/data/tiers";
import { DUNGEON_IDS, isApart } from "@/data/dungeons";
import { getUnitDef } from "@/data/units";
import type { filledBy, HeartSave } from "@/meta/promotion";
import { HEART_PIECES } from "@/data/milestones";
import { RIFT } from "@/data/rift";
import { FOUND_SAYS } from "@/data/sealStory";
import type { SealNews } from "@/meta/seals";
import { LEVEL_CAP, levelFromXp, levelStatMultipliers, xpForNext, xpIntoLevel } from "@/meta/leveling";
import { commanderLevelFromXp, commanderXpForNext, commanderXpIntoLevel, TALENTS_SHUT } from "@/meta/commander";
import { useCountUp } from "@/hooks/useCountUp";
import { giftsOf, useRewardStings, useXpReveal, type ChestPhase } from "@/hooks/useRewardReveal";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { CHEST_CELL } from "@/assets/chestPixels";
import { ChestSprite } from "@/components/ChestSprite";
import { CHEST_LABEL } from "@/meta/economy";
import { button, icon, ICONS, plate, RARITY_INK, rect, text, textWidth, wrapText, type Ctx, type Ink } from "@/components/pixel/kit";
import { amount, Box, boxStyle, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { LINE, MARK, tag } from "@/components/keep/panelArt";
import { Loot, lootPlan } from "@/components/keep/KeepLoot";
import { Scroll } from "@/components/keep/Overlay";
import { gauge, iron, stamp, stampWidth } from "@/components/keep/sheetArt";
import { drawFace } from "@/components/keep/sprites";
import { fitted } from "@/components/keep/ui";
import { emblem, halo, ribbon, WAR_MARK } from "./art";
import { BOON_CHIP, boonChip, boonChipWidth, drawBoonChip, Flow, rowsOf } from "./Flow";
import { useSize, WarScale } from "./parts";

const W = 182;
/** Columns between the panel's edge and what is in it. */
const PAD = 11;
const IN = W - PAD * 2;
/** Rows of the arms and the ribbon, which stay put. */
const HEAD = 56;
const BUTTON = 20;

/** One deck unit's XP movement this battle (both values pre-clamped by the
 *  same addXp the grant used, so the animation ends exactly on the saved value). */
export interface XpGain {
  defId: string;
  before: number;
  after: number;
  /** A Double XP Stone paid it more than the others. */
  doubled?: boolean;
}

export interface WayOn {
  label: string;
  /** The one the player most likely wants. */
  main?: boolean;
  go: () => void;
}
interface Props {
  words: ResultWords;
  boons: readonly BoonTally[];
  rewards: BattleRewards | null;
  mode: string;
  dungeonId: string;
  tier: TierId;
  hideChest: boolean;
  xpGains: XpGain[];
  commanderGain: { before: number; after: number };
  ways: WayOn[];
  /** What it did for the Nine Seals (meta/seals). */
  seal?: SealNews | null;
  /** Milestones this battle has filled (meta/promotion). */
  filled: ReturnType<typeof filledBy>;
  /** The Demon Hearts as they are after it, where the Fallen King left something behind. */
  hearts: HeartSave | null;
}

export function WarResult({ words, boons, rewards, ways, ...rest }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const { view, rows } = useSize(ref);
  const say = words.say.join("");
  const body = new Flow(IN, 1);
  body.say("say", say, "C");
  if (boons.length > 0) {
    const chips = boons.map((b) => boonChip(b, false));
    const at = rowsOf(chips.map(boonChipWidth), IN, 3);
    const lines = at[at.length - 1].row + 1;
    body.gap(4).draw("boons", lines * (BOON_CHIP + 2), [chips.join()], (g) =>
      chips.forEach((s, i) => drawBoonChip(g, at[i].x, at[i].row * (BOON_CHIP + 2), s, boons[i].rarity)), chips.join(", "));
  }
  const [paid, setPaid] = useState(0);
  const foot = ways.length * (BUTTON + 2) + 5;
  const tall = body.y + paid + 3;
  const h = Math.min(rows - 6, HEAD + tall + foot + 6);
  const room = h - HEAD - foot - 6;
  const x = (view - W) >> 1;
  return (
    <div className="war-cover" ref={ref}>
      <div className={`px-box war-panel result-${words.tone}`} style={boxStyle({ x, y: (rows - h) >> 1, w: W, h })} role="dialog" aria-label={words.title}>
        <Box className="px-label" x={-2} y={-2} w={W + 4} h={h + 4}>
          <PixelCanvas
            w={W + 4} h={h + 4} deps={[h, words.title, words.tone]}
            draw={(g) => {
              iron(g, 2, 2, W, h);
              // Light behind the arms: warm for a win, none for a loss.
              const lit: Ink = words.tone === "lost" ? "K" : words.tone === "drawn" ? "b" : "e";
              halo(g, 2 + (W >> 1), 24, 58, 30, lit, 6, HEAD - 1);
              rect(g, 5, HEAD - 1, W - 6, 1, "K");
              rect(g, 5, HEAD, W - 6, 1, "c");
              // A crown needs two more rows over it.
              emblem(g, 2 + (W >> 1), words.tone === "crowned" ? 11 : 9, words.tone);
              ribbon(g, 2 + (W >> 1), 36, words.title.toUpperCase(), words.tone, W);
            }}
          />
          <h2 className="px-sr">{words.title}</h2>
        </Box>
        <Scroll x={PAD - 2} y={HEAD + 1} w={IN + 4 + (tall > room ? 4 : 0)} h={room} tall={tall} bar={0}>
          <Box x={2} y={0} w={IN} h={tall}>
            {body.out}
            {rewards && <Paid key="paid" y={body.y + 4} rewards={rewards} onTall={setPaid} {...rest} />}
          </Box>
        </Scroll>
        <Box className="result-actions" x={PAD + 14} y={h - foot + 1} w={IN - 28} h={foot - 4}>
          {ways.map((way, i) => (
            <Tap key={way.label} className={`war-press ${way.main ? "btn-gold" : "way-back"}`} x={0} y={i * (BUTTON + 2)} w={IN - 28} h={BUTTON} label={way.label} onTap={way.go}>
              <PixelCanvas w={IN - 28} h={BUTTON} deps={[way.label, way.main]} draw={(g) => button(g, 0, 0, IN - 28, BUTTON - 1, way.label.toUpperCase(), way.main ? "gold" : "iron")} />
            </Tap>
          ))}
        </Box>
      </div>
    </div>
  );
}

const LINE_INK: Record<BestiaryLine["kind"], Ink> = { discovery: "t", boss: "f", slayer: "E", book: "H" };

/** Everything the battle paid, from row `y` down. */
function Paid({ y, rewards, mode, dungeonId, tier, hideChest, xpGains, commanderGain, seal, filled, hearts, onTall }: Omit<Props, "words" | "boons" | "ways" | "rewards"> & { y: number; rewards: BattleRewards; onTall: (rows: number) => void }) {
  const k = useContext(WarScale);
  const [phase, setPhase] = useState<ChestPhase>("closed");
  const gold = useCountUp(rewards.gold, true);
  const gifts = giftsOf(rewards, mode, dungeonId, tier);
  useRewardStings(rewards, gifts.length, phase);
  const f = new Flow(IN, y);

  if (rewards.key) {
    const { from, to } = rewards.key;
    const s = to === from ? `Key +${to}` : `Key +${from} \u2192 +${to}`;
    f.draw("key", 14, [s], (g) => stamp(g, (IN - stampWidth(s)) >> 1, 0, s, to > from ? "done" : "gone"), s);
  }
  // The last boss of a difficulty opens the next, everywhere.
  const opens = rewards.firstClear && dungeonId === RIFT.id ? nextTier(tier) : null;
  if (opens) {
    const s = `${TIER_LABEL[opens]} is open!`;
    f.draw("opens", 14, [s], (g) => stamp(g, (IN - stampWidth(s)) >> 1, 0, s, "done"), s);
  }
  if (seal?.king) f.say("over", opens ? "In every dungeon. The Archivist is waiting for you." : "The Archivist is waiting for you.", "B", { face: "narrow" });
  // (The rift and the yard are none of the nine: their first time is the next difficulty, or a seal.)
  if (rewards.firstClear && !(dungeonId && isApart(dungeonId))) {
    const s = mode === "endless" ? "New best!" : tier === "normal" ? "First clear!" : `First ${TIER_LABEL[tier]} clear!`;
    f.draw("first", 14, [s], (g) => stamp(g, (IN - stampWidth(s)) >> 1, 0, s, "done"), s);
  }
  if (seal?.found) {
    const s = FOUND_SAYS.stamp;
    f.draw("seal", 14, [s], (g) => stamp(g, (IN - stampWidth(s)) >> 1, 0, s, "done"), s);
    f.say("sealnote", FOUND_SAYS.note, "B", { face: "narrow" });
  } else if (seal?.broke) {
    const s = `Seal broken: ${seal.next.broken.length} of ${DUNGEON_IDS.length}`;
    f.draw("seal", 14, [s], (g) => stamp(g, (IN - stampWidth(s)) >> 1, 0, s, "done"), s);
  }
  if (seal?.sold) {
    f.draw("sold", 14, ["sold"], (g) => stamp(g, (IN - stampWidth("No seal here")) >> 1, 0, "No seal here", "gone"), "No seal here");
    f.say("soldnote", "He sold it. The Archivist will want to know.", "B", { face: "narrow" });
  }
  if (seal?.risen && seal.hero) f.say("risen", `The ${getUnitDef(seal.hero).name} turns Legendary!`, RARITY_INK.legendary.c);
  const sum = (key: string, art: readonly string[], s: string, full: string, ink: Ink) => {
    // Placed for the full sum, so it doesn't wander while it counts.
    const x = (IN - textWidth(full, "bold") - art[0].length - 4) >> 1;
    f.draw(key, 12, [s], (g) => {
      icon(g, art, x, 1);
      text(g, s, x + art[0].length + 4, 2, ink, { face: "bold", shadow: "k" });
    }, full);
  };
  sum("gold", ICONS.gold, `+${gold} gold`, `+${rewards.gold} gold`, "H");
  if (rewards.shards > 0) sum("shards", ICONS.gem, `+${rewards.shards} Soul Shards`, `+${rewards.shards} Soul Shards`, "t");
  if (rewards.starmetal) {
    sum("star", ICONS.star, `+${rewards.starmetal} Starmetal`, `+${rewards.starmetal} Starmetal`, "F");
    f.say("starnote", "A Legendary forge that can\u2019t fail", "B", { face: "narrow" });
  }
  if (rewards.heartPieces && hearts) {
    const n = rewards.heartPieces;
    const s = n === HEART_PIECES ? "+1 Demon Heart" : `+${n} Demon Heart ${n === 1 ? "piece" : "pieces"}`;
    sum("heart", n === HEART_PIECES ? MARK.demon : MARK.demonPiece, s, s, "Q");
    const note = n === HEART_PIECES || hearts.pieces < n
      ? `${n === HEART_PIECES ? "It makes" : "That is a whole one! It makes"} a Legendary of a unit that has earned it`
      : `${hearts.pieces} of ${HEART_PIECES}: ${HEART_PIECES} pieces make a whole one`;
    f.say("heartnote", note, "B", { face: "narrow" });
  }
  for (const { defId, says, need } of filled) f.say(`filled${defId}${says}`, `${getUnitDef(defId).name}: ${amount(need)} ${says[0].toLowerCase()}${says.slice(1)}!`, "l");
  if (rewards.xp > 0 && xpGains.length > 0) f.gap(3).put(climbRows(xpGains), (at) => <Climb key="xp" y={at} xp={rewards.xp} gains={xpGains} />);
  if (commanderGain.after > commanderGain.before) f.put(24, (at) => <Commander key="cmd" y={at} gain={commanderGain} />);
  if (gifts.length || rewards.questUnlocks?.length || rewards.bestiary) f.rule("rule");
  for (const id of gifts) f.say(`gift${id}`, `New recruit: ${getUnitDef(id).name}!`, RARITY_INK[getUnitDef(id).rarity].c);
  if (rewards.questUnlocks?.length) {
    const many = rewards.questUnlocks.length > 1;
    f.say("quest", `${rewards.questUnlocks.map((id) => getUnitDef(id).name).join(" & ")} discovered \u2014 recruit ${many ? "them" : "it"} in your Collection!`, "v");
  }
  for (const l of rewards.bestiary ? bestiaryLines(rewards.bestiary) : []) f.gap(1).put(noteRows(l), (at) => <Note key={l.key} y={at} line={l} />);
  if (rewards.chest && !hideChest) {
    const { tier: chest, contents } = rewards.chest;
    const label = `${phase === "closed" ? "Open " : ""}${CHEST_LABEL[chest]}`;
    const loot = lootPlan(contents, 0, 4, IN);
    const h = Math.max(76, loot.h);
    f.gap(2).put(h, (at) =>
      phase === "open" ? (
        <Box key="loot" x={0} y={at} w={IN} h={h}><Loot plan={loot} w={IN} h={h} /></Box>
      ) : (
        <button
          key="chest" type="button" className={`px-tap reward-chest${phase === "closed" ? "" : " opened"}`} aria-label={`Open ${CHEST_LABEL[chest]}`}
          style={boxStyle({ x: 10, y: at, w: IN - 20, h: 76 })} onClick={() => phase === "closed" && setPhase("opening")}
        >
          {/* The sparks need the empty rows over the lid; the panel doesn't. */}
          <span className="war-chest"><ChestSprite tier={chest} opening={phase !== "closed"} width={CHEST_CELL * k} onOpened={() => setPhase("open")} /></span>
          <Box className="px-label" x={0} y={66} w={IN - 20} h={9}>
            <PixelCanvas w={IN - 20} h={9} deps={[label]} draw={(g) => text(g, label, (IN - 20) >> 1, 0, "D", { align: "center", shadow: "K" })} />
          </Box>
        </button>
      )
    );
  }
  const tall = f.y - y + 4;
  const told = useRef(-1);
  if (told.current !== tall) {
    told.current = tall;
    // The panel round it is as tall as this turns out to be.
    queueMicrotask(() => onTall(tall));
  }
  return <>{f.out}</>;
}

// --- experience -------------------------------------------------------------

const ROW = 24;
const willRise = (g: XpGain) => levelFromXp(g.after) > levelFromXp(g.before);
const climbRows = (gains: readonly XpGain[]) => 12 + gains.reduce((n, g) => n + ROW + (willRise(g) ? 9 : 0), 0);
function Climb({ y, xp, gains }: { y: number; xp: number; gains: XpGain[] }) {
  const shown = useXpReveal(gains);
  const head = `+${xp} XP each`;
  let at = 12;
  return (
    <Box className="px-label reward-xp" x={0} y={y} w={IN} h={climbRows(gains)}>
      <Box x={0} y={0} w={IN} h={9}>
        <PixelCanvas w={IN} h={9} deps={[head]} draw={(g) => {
          const w = textWidth(head);
          text(g, head, IN >> 1, 0, "E", { align: "center", shadow: "K" });
          for (const x of [0, ((IN + w) >> 1) + 6]) rect(g, x, 3, ((IN - w) >> 1) - 6, 1, "3");
        }} />
        <span className="px-sr">{head}</span>
      </Box>
      {gains.map((g, i) => {
        const top = at;
        at += ROW + (willRise(g) ? 9 : 0);
        const need = xpForNext(shown[i]);
        const done = shown[i] >= g.after;
        return (
          <XpRow
            key={g.defId} y={top} id={g.defId} from={levelFromXp(g.before)} to={levelFromXp(g.after)} level={levelFromXp(shown[i])}
            fill={Math.round((IN - 28) * (need === null ? 1 : xpIntoLevel(shown[i]) / need))} top={need === null} done={done} doubled={g.doubled === true}
          />
        );
      })}
    </Box>
  );
}
const XpRow = memo(function XpRow({ y, id, from, to, level, fill, top, done, doubled }: { y: number; id: string; from: number; to: number; level: number; fill: number; top: boolean; done: boolean; doubled: boolean }) {
  const def = getUnitDef(id);
  const epoch = useSpriteEpoch();
  const rose = to > from && done;
  const h = ROW + (to > from ? 9 : 0);
  const [a, b] = [levelStatMultipliers(from), levelStatMultipliers(to)];
  const now = `HP ${Math.round(def.hp * a.hp)}\u2192${Math.round(def.hp * b.hp)} \u00b7 DMG ${Math.round(def.damage * a.dmg)}\u2192${Math.round(def.damage * b.dmg)}`;
  // "Level up!" has the mark's place on the first line: here, as long as there is room.
  const risen = [doubled ? `${now} \u00b7 XP x2` : now, doubled ? `${now} \u00b7 x2` : now, now].find((s) => textWidth(s, "narrow") <= IN - 26) ?? now;
  return (
    <Box x={0} y={y} w={IN} h={h}>
      <PixelCanvas
        w={IN} h={h} deps={[id, level, fill, rose, epoch]}
        draw={(g) => {
          plate(g, 0, 0, 22, 22, "1", RARITY_INK[wornRarity(id)].c, RARITY_INK[wornRarity(id)].d);
          drawFace(g, id, 2, 2, 18);
          climbHead(g, def.name, `Lv ${level}`, level >= LEVEL_CAP, rose ? "Level up!" : top ? "Max" : "", doubled && !rose);
          gauge(g, 26, 13, IN - 26, fill, IN - 28, rose ? ["J", "l", "L"] : ["f", "E", "e"], "1");
          if (rose) text(g, risen, 26, 23, "l", { face: "narrow", shadow: "K" });
        }}
      />
      <span className="px-sr">{`${def.name}, level ${to}${to > from ? `, level up. ${now}` : ""}${doubled ? ", double XP" : ""}`}</span>
    </Box>
  );
});
/** Its name, a word on how it did, its level at the far end. */
function climbHead(g: Ctx, name: string, level: string, top: boolean, note: string, doubled = false): void {
  const lw = textWidth(level) + 6;
  rect(g, IN - lw, 1, lw, 10, "k");
  rect(g, IN - lw + 1, 2, lw - 2, 8, "x");
  rect(g, IN - lw + 1, 2, lw - 2, 1, top ? "F" : "G");
  text(g, level, IN - lw + 3, 3, top ? "H" : "F");
  const xw = doubled ? textWidth("XP x2", "narrow") + 8 : 0;
  const nw = xw + (note ? textWidth(note, "narrow") + 6 : 0);
  const { s, face } = fitted(name, IN - 26 - lw - nw - 6);
  text(g, s, 26, 3, "D", { face, shadow: "K" });
  if (doubled) tag(g, IN - lw - xw, 1, "XP x2", "L", "J", "l");
  if (note) tag(g, IN - lw - nw - 2, 1, note, note === "Max" ? "x" : "L", note === "Max" ? "h" : "J", note === "Max" ? "H" : "l");
}

/** The account's own bar. A new level is a talent point to spend, unless those are shut. */
function Commander({ y, gain }: { y: number; gain: { before: number; after: number } }) {
  // After the units' bars have started moving.
  const [xp] = useXpReveal([gain], 700, commanderLevelFromXp);
  const level = commanderLevelFromXp(xp);
  const need = commanderXpForNext(xp);
  const fill = Math.round((IN - 28) * (need === null ? 1 : commanderXpIntoLevel(xp) / need));
  const rose = level > commanderLevelFromXp(gain.before);
  return (
    <Box className="px-label" x={0} y={y} w={IN} h={ROW}>
      <PixelCanvas
        w={IN} h={ROW} deps={[level, fill, rose]}
        draw={(g) => {
          plate(g, 0, 0, 22, 22, "o", "G", "x");
          icon(g, WAR_MARK.crown, 7, 8);
          climbHead(g, "Commander", String(level), need === null, rose ? (TALENTS_SHUT ? "Level up!" : "Talent point!") : need === null ? "Max" : "");
          gauge(g, 26, 13, IN - 26, fill, IN - 28, ["G", "F", "h"], "1");
        }}
      />
      <span className="px-sr">{`Commander, level ${commanderLevelFromXp(gain.after)}${rose ? (TALENTS_SHUT ? ", level up" : ", a talent point to spend") : ""}`}</span>
    </Box>
  );
}

// --- the Compendium's payouts -----------------------------------------------

const payWidth = (l: BestiaryLine) => 10 + textWidth(`+${l.gold}`, "narrow") + (l.shards ? 12 + textWidth(`+${l.shards}`, "narrow") : 0);
const noteLines = (l: BestiaryLine) => wrapText(`${l.lead}: ${l.name}`, IN - payWidth(l) - 6, "narrow");
const noteRows = (l: BestiaryLine) => noteLines(l).length * LINE + 1;
function Note({ y, line }: { y: number; line: BestiaryLine }) {
  const lines = noteLines(line);
  const h = noteRows(line);
  return (
    <Box className="px-label" x={0} y={y} w={IN} h={h}>
      <PixelCanvas
        w={IN} h={h} deps={[line.key]}
        draw={(g) => {
          lines.forEach((l, i) => text(g, l, 0, 1 + i * LINE, LINE_INK[line.kind], { face: "narrow", shadow: "K" }));
          let x = IN;
          if (line.shards) {
            icon(g, ICONS.gem, x - 7, 0);
            x -= 9 + textWidth(`+${line.shards}`, "narrow");
            text(g, `+${line.shards}`, x, 1, "t", { face: "narrow", shadow: "K" });
            x -= 3;
          }
          icon(g, ICONS.gold, x - 9, 0);
          text(g, `+${line.gold}`, x - 11, 1, "H", { face: "narrow", align: "right", shadow: "K" });
        }}
      />
      <span className="px-sr">{`${line.lead}: ${line.name}, ${line.gold} gold${line.shards ? `, ${line.shards} Soul Shards` : ""}`}</span>
    </Box>
  );
}
