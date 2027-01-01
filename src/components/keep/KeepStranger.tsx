// ============================================================================
// Talking to the stranger beside the gate: him close by, what he says, and what can be
// done about it. Before the other eight seals are broken he only waits; then the ninth
// is to be had in a fight, or for more gold than anybody has. The rules are meta/seals, his
// pictures stranger.ts.
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import { STRANGER } from "@/data/sealStory";
import { getUnitDef } from "@/data/units";
import { strangerDeals, strangerFights, STRANGER_PRICE } from "@/meta/seals";
import { useGameState } from "@/state/GameStateContext";
import { button, dim, ellipse, rect, text, wrapText, type ButtonKind } from "@/components/pixel/kit";
import { amount, Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { paintRoom, usePicture, useRoom } from "./art";
import { useClock, useMotion } from "./clock";
import { Overlay } from "./Overlay";
import { heading, LINE, lines } from "./panelArt";
import { Paper, usePage } from "./parts";
import { RiseOver } from "./KeepRise";
import { iron } from "./sheetArt";
import { AT_THE_GATE, drawBigSeal, drawLying, drawSpinning, drawStranger, FLIES, FLIES_AT, GONE, HAND, leaving, talking } from "./stranger";

const W = 175;
const PAD = 8;
const IN = W - PAD * 2;
/** The window onto him: a piece of Home's own picture, with him where he stands in it. */
const SHOW = { x: PAD, y: 9, w: IN, h: 88 };
const HIM = { x: 96, y: 80 };
const LIES = { x: 48, y: 78 };
const TALK_Y = SHOW.y + SHOW.h + 6;
const BUTTON = 19;
const STEP = BUTTON + 4;

type Stage = "talk" | "gold" | "refused" | "paid" | "broken" | "risen" | "after";
interface Choice {
  key: string;
  label: string;
  kind: ButtonKind;
  coins?: string;
  say: string;
  off?: boolean;
  go: () => void;
}
/** The seal whole, cracked, in two: from when. */
const CRACKS = 0.7;
const BREAKS = 1.25;

export function KeepStranger({ onFight, onRift, onLoot, onClose }: { onFight: () => void; onRift: () => void; onLoot: () => void; onClose: () => void }) {
  const { save, payStranger, refuseStranger } = useGameState();
  // (As he was when he was spoken to: paid, he is gone from the save at once.)
  const [was] = useState(() => ({ deals: strangerDeals(save.seals), fought: save.seals.fought, quality: save.unitQuality[save.seals.hero ?? ""] ?? null }));
  const [stage, setStage] = useState<Stage>("talk");
  const [told, setTold] = useState(true);
  const { life, weather } = useMotion();
  const pageRef = useRef<HTMLDivElement>(null);
  const page = usePage(pageRef);
  const { seals } = save;
  const hero = getUnitDef(seals.hero ?? "knight").name;
  const says = STRANGER[seals.round];
  const rich = save.gold >= STRANGER_PRICE;
  const price = amount(STRANGER_PRICE);

  const to = (next: Stage) => {
    playSfx(next === "talk" ? "uiClose" : "uiSelect");
    setStage(next);
  };
  const pay = () => {
    payStranger();
    playSfx("coinSpend");
    setStage("paid");
    setTold(!life);
  };
  useEffect(() => {
    const at = (s: number, go: () => void) => window.setTimeout(go, life ? s * 1000 : 0);
    const timers =
      stage === "paid" ? [at(FLIES_AT, () => playSfx("stoneToss")), at(FLIES_AT + FLIES, () => playSfx("sealRise")), at(1.35, () => playSfx("fireWhoosh")), at(GONE + 0.3, () => setTold(true))]
      : stage === "broken" ? [at(CRACKS, () => playSfx("sealCrack")), at(BREAKS, () => playSfx("sealBreak")), at(BREAKS + 0.35, () => playSfx("sealLight")), at(BREAKS + 0.7, () => setTold(true))]
      : [];
    return () => timers.forEach(clearTimeout);
  }, [stage, life]);

  const leave: Choice = { key: "leave", label: "LEAVE", kind: "iron", say: "Leave him", go: onClose };
  const back: Choice = { key: "back", label: "NOT YET", kind: "iron", say: "Not yet", go: () => to("talk") };
  const first = strangerFights(seals, save.deck);
  const [words, rows]: [string, Choice[][]] =
    stage === "gold" ? [`${price} gold for the ninth seal?`, [[back, { key: "yes", label: "PAY HIM", kind: "gold", say: `Pay ${price} gold`, go: pay }]]]
    : stage === "refused" ? [first ? says.refused : says.lamp.replace("{hero}", hero), [first ? [back, { key: "fight", label: "FIGHT", kind: "ember", say: "Fight him", go: () => { playSfx("uiConfirm"); refuseStranger(); onFight(); } }] : [{ ...back, label: "BACK", say: "Back" }]]]
    : stage === "paid" ? [says.paid, [[{ key: "take", label: "TAKE THE SEAL", kind: told ? "gold" : "off", off: !told, say: "Take the seal", go: () => { playSfx("uiSelect"); setTold(!life); setStage("broken"); } }]]]
    : stage === "broken" ? [`The ninth seal is broken, and what was in all nine goes into the ${hero}.`, [[{ key: "rise", label: "RISE TO LEGENDARY", kind: told ? "gold" : "off", off: !told, say: `The ${hero} rises to Legendary`, go: () => { playSfx("uiConfirm"); setStage("risen"); } }]]]
    : stage === "after" ? ["Behind the Fallen Cathedral, something opens. And he has left his chest by the wall.", [
        [{ key: "loot", label: "OPEN HIS CHEST", kind: told ? "gold" : "off", off: !told, say: "Open his chest", go: onLoot }],
        [{ key: "rift", label: "OPEN THE ATLAS", kind: told ? "iron" : "off", off: !told, say: "Open the Dungeon Atlas", go: onRift }],
      ]]
    : !was.deals ? [says.early, [[leave]]]
    : [was.fought ? says.again : says.deal, [
        [{ key: "gold", label: "PAY", coins: price, kind: rich ? "gold" : "off", off: !rich, say: rich ? `Pay ${price} gold` : `Pay ${price} gold: you have ${amount(save.gold)}`, go: () => to("gold") }],
        [leave, { key: "refuse", label: "REFUSE", kind: "ember", say: "Refuse, and fight him", go: () => to("refused") }],
      ]];
  const note = stage === "talk" && !was.deals ? `${seals.broken.length} of 8 seals broken` : "";
  const L = wrapText(words, IN - 4);
  const N = note ? wrapText(note, IN - 4, "narrow") : [];
  const wordsY = TALK_Y + 12;
  const rowsY = wordsY + L.length * LINE + 6;
  const noteY = rowsY + rows.length * STEP;
  const h = noteY + (N.length ? N.length * 8 + 2 : 0) + 5;
  // (He stays where he is while the answers under him change: Paper would put each in the middle.)
  const [h0] = useState(h);
  const top = Math.max(4, Math.min((page.rows - h0) >> 1, page.rows - h - 4));

  // (His window stays where it is, and is only empty while the hero has the stage.)
  const away = stage === "risen";
  return (
    <>
    <Overlay pageRef={pageRef} className="stranger-overlay" onClose={() => !away && onClose()}>
      {!away && <Paper w={W} h={h} page={{ view: page.view, rows: top * 2 + h }} label="The stranger beside the gate" onClose={() => told && onClose()}>
        <Box className="px-label" x={-1} y={-1} w={W + 2} h={h + 2}>
          <PixelCanvas
            w={W + 2} h={h + 2} deps={[words, note, h]}
            draw={(g) => {
              g.save();
              g.translate(1, 1);
              iron(g, 0, 0, W, h);
              rect(g, SHOW.x - 1, SHOW.y - 1, SHOW.w + 2, SHOW.h + 2, "k");
              heading(g, stage === "broken" || stage === "after" ? "THE NINTH SEAL" : "A STRANGER", PAD, TALK_Y, IN);
              lines(g, L, PAD + 2, wordsY, stage === "gold" ? "C" : "D");
              N.forEach((l, i) => text(g, l, W >> 1, noteY + i * 8, "B", { face: "narrow", align: "center", shadow: "K" }));
              g.restore();
            }}
          />
          <p className="px-sr" aria-live="polite">{`${words} ${note}`}</p>
        </Box>
        <Him stage={stage} life={life} weather={weather} />
        {rows.map((row, r) => {
          const each = row.length === 1 ? [IN] : [58, IN - 62];
          return row.map((c, i) => {
            const w = each[i];
            return (
              <Tap key={c.key} className={`keep-act stranger-${c.key}`} x={PAD + (i ? each[0] + 4 : 0)} y={rowsY + r * STEP} w={w} h={BUTTON} label={c.say} disabled={c.off} onTap={c.go}>
                <PixelCanvas w={w} h={BUTTON} deps={[c.label, c.kind, c.coins]} draw={(g) => button(g, 0, 0, w, BUTTON - 1, c.label, c.kind, c.coins)} />
              </Tap>
            );
          });
        })}
      </Paper>}
    </Overlay>
    {away && seals.hero && (
      <RiseOver defId={seals.hero} from={was.quality} totalXp={save.unitXp[seals.hero] ?? 0} loadout={save.loadouts[seals.hero]} onClose={() => setStage("after")} />
    )}
    </>
  );
}

/** Him at the wall; then nobody, and the seal on the stones; then the seal in your hand. */
function Him({ stage, life, weather }: { stage: Stage; life: boolean; weather: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const room = useRoom("home", IN);
  const art = usePicture("stranger");
  // (Whatever is said to him, he goes on with what he is doing; only the end starts anew.)
  const scene = stage === "paid" ? stage : stage === "broken" || stage === "after" ? "broken" : "talk";
  const since = useRef({ scene: "", t: 0 });
  useClock(
    ref, life || weather ? 16 : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g || !room) return;
      if (since.current.scene !== scene) since.current = { scene, t };
      const a = life && stage !== "after" ? t - since.current.t : 99;
      paintRoom(g, "home", room, { cols: SHOW.w, rows: SHOW.h, mid: HIM.x - AT_THE_GATE.x, top: AT_THE_GATE.y - HIM.y }, weather ? t : 0);
      if (scene === "talk") drawStranger(g, art, life ? talking(a) : ["look", 7], HIM.x, HIM.y);
      if (scene === "paid") {
        const shot = leaving(a);
        if (shot) drawStranger(g, art, shot, HIM.x, HIM.y);
        const q = (a - FLIES_AT) / FLIES;
        if (q >= 1) drawLying(g, art, a, LIES.x, LIES.y);
        else if (q >= 0) drawSpinning(g, art, Math.floor(a * 14), HIM.x + HAND.x + (LIES.x - HIM.x - HAND.x) * q, HIM.y + HAND.y + (LIES.y - 6 - HIM.y - HAND.y) * q * q);
      }
      if (scene === "broken") {
        dim(g, 0, 0, SHOW.w, SHOW.h, 0.4, 0.6);
        const [cx, cy] = [SHOW.w >> 1, SHOW.h >> 1];
        const lit = a - BREAKS;
        if (lit > 0) for (const [r, p] of [[40, 4], [32, 2], [24, 1]] as const) ellipse(g, cx, cy, Math.round(r * Math.min(1, 0.4 + lit * 2)), Math.round(r * Math.min(1, 0.4 + lit * 2)), "F", p);
        const shakes = (a > CRACKS - 0.3 && a < CRACKS) || (a > BREAKS - 0.35 && a < BREAKS) ? (Math.floor(a * 16) % 2) * 2 - 1 : 0;
        drawBigSeal(g, art, a < CRACKS ? 0 : a < BREAKS ? 1 : 2, cx + shakes, cy);
      }
    },
    [room, art, scene, life, weather]
  );
  return <Box className="px-label" {...SHOW}><canvas ref={ref} width={SHOW.w} height={SHOW.h} className="px-canvas" aria-hidden /></Box>;
}
