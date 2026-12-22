// ============================================================================
// DelveGuide — the guide's cards BETWEEN the floors of a dungeon run. Never
// during a fight, and none of them blocks or dims: the player just taps the
// real control. Rendered by BattleScreen, which knows the ceremony stage; the
// wording and the seen-ids live in meta/guides.
//
//   · Floor cleared — the first floor ever won: a ring on Continue Deeper.
//   · The chest     — a big arrow over EVERY unopened reward chest, for every
//                     player, always (a friend found the chest hard to see:
//                     the warband gathers in front of it). The very first
//                     chest also gets a ring and "Tap the chest".
//   · The paths     — one card for the exit arrows, a line per sign on screen.
//   · The boss lair — the first time "Enter the Lair" comes up.
//
// The chest is keyed off the ceremony's "chest" stage and outroChestPoints(),
// never off the result card, so one rule covers an ordinary floor's chest,
// the boss's chest (which stands before the Dungeon Cleared card) and a
// treasure room's three. Under reduced motion there is no floor chest at all
// (the result card opens it), so there is nothing to point at.
// ============================================================================

import {
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type RefObject,
} from "react";
import { createPortal } from "react-dom";
import { useGameState } from "@/state/GameStateContext";
import { GameIcon } from "@/components/icons/GameIcon";
import { OMEN_META, type OmenArrow, type OmenDir } from "@/data/encounters";
import type { CeremonyStage } from "@/hooks/ceremony";
import {
  DELVE,
  DELVE_TEXT,
  OMEN_TEXT,
  pathsCard,
  type OmenSign,
} from "@/meta/guides";
import { fieldTransform } from "@/utils/constants";
import { GuideArrow, GuideCard, rich } from "./GuideCard";
import { boxAround, findVisible, place, placeCard, type Box } from "./layout";

interface Props {
  /** A dungeon run (never Arena or Endless). */
  active: boolean;
  stage: CeremonyStage;
  /** The victory card with Continue Deeper on it is up. */
  canContinue: boolean;
  nextIsBoss: boolean;
  omens: Record<OmenDir, OmenArrow>;
  /** Every reward chest on the floor, in world coordinates. */
  chestPoints: () => {
    index: number;
    point: { x: number; y: number };
    opened: boolean;
  }[];
  canvasRef: RefObject<HTMLCanvasElement>;
}

interface DelveCard {
  text: string;
  /** Path signs to list under the text. */
  signs?: OmenSign[];
  /** What to ring: every visible match gets its own ring (up to three). */
  ring: string;
  pos?: "top";
}

const ARROW_W = 42;
const ARROW_H = 45;

export function DelveGuide({
  active,
  stage,
  canContinue,
  nextIsBoss,
  omens,
  chestPoints,
  canvasRef,
}: Props) {
  const { save, markGuidesSeen } = useGameState();
  // Read through refs inside the effects below: marking a card seen must not
  // re-run the effect that is showing it.
  const seenRef = useRef(save.guides.seen);
  seenRef.current = save.guides.seen;
  const omensRef = useRef(omens);
  omensRef.current = omens;

  const [card, setCard] = useState<DelveCard | null>(null);
  // This is the first chest the player has ever been shown.
  const [firstChest, setFirstChest] = useState(false);
  // An unopened chest is standing on the floor right now.
  const [chestUp, setChestUp] = useState(false);
  const chestUpRef = useRef(false);

  const chestStage = active && stage === "chest";

  // Which card this moment calls for. A card is marked seen as it appears and
  // stays up until the moment passes (the next stage change).
  useEffect(() => {
    const seen = seenRef.current;
    let next: DelveCard | null = null;
    const marks: string[] = [];
    if (active && canContinue) {
      if (!seen.includes(DELVE.floor)) {
        next = {
          text: DELVE_TEXT.floor,
          ring: ".result-actions .btn-gold",
          pos: "top",
        };
        marks.push(DELVE.floor);
      }
    } else if (active && stage === "choice") {
      if (nextIsBoss) {
        if (!seen.includes(DELVE.lair)) {
          next = { text: DELVE_TEXT.lair, ring: ".lair-enter" };
          marks.push(DELVE.lair);
        }
      } else {
        const o = omensRef.current;
        const paths = pathsCard(seen, [o.up.omen, o.left.omen, o.right.omen]);
        if (paths) {
          next = {
            text: paths.head,
            signs: paths.signs,
            ring: paths.signs.map((s) => `.exit-arrow.omen-${s}`).join(", "),
          };
          marks.push(...paths.marks);
        }
      }
    }
    setCard(next);
    if (marks.length > 0) markGuidesSeen(marks);
  }, [active, stage, canContinue, nextIsBoss, markGuidesSeen]);

  useEffect(() => {
    if (!chestStage) {
      setFirstChest(false);
      return;
    }
    if (!seenRef.current.includes(DELVE.chest)) {
      setFirstChest(true);
      markGuidesSeen([DELVE.chest]);
    }
  }, [chestStage, markGuidesSeen]);

  const ringRefs = useRef<(HTMLDivElement | null)[]>([]);
  const arrowRefs = useRef<(HTMLDivElement | null)[]>([]);
  const cardRef = useRef<HTMLDivElement>(null);

  /** World → screen for the chest boxes (BattleScreen.handleTap's inverse). */
  const chestBoxes = (): Box[] => {
    const canvas = canvasRef.current;
    if (!canvas) return [];
    const rect = canvas.getBoundingClientRect();
    const { scale, offsetX, offsetY } = fieldTransform(
      canvas.width,
      canvas.height
    );
    const X = (wx: number) =>
      rect.left + ((offsetX + wx * scale) / canvas.width) * rect.width;
    const Y = (wy: number) =>
      rect.top + ((offsetY + wy * scale) / canvas.height) * rect.height;
    return chestPoints()
      .filter((c) => !c.opened)
      .map(({ point }) => ({
        l: X(point.x - 36),
        t: Y(point.y - 50),
        w: X(point.x + 36) - X(point.x - 36),
        h: Y(point.y + 14) - Y(point.y - 50),
      }));
  };

  const showChestCard = chestStage && firstChest && chestUp;

  const measure = () => {
    const boxes: Box[] = chestStage ? chestBoxes() : [];
    if (chestStage && boxes.length > 0 !== chestUpRef.current) {
      chestUpRef.current = boxes.length > 0;
      setChestUp(boxes.length > 0);
    }
    // One arrow per unopened chest; it goes when the chest is opened.
    for (let i = 0; i < 3; i++) {
      const arrow = arrowRefs.current[i];
      if (!arrow) continue;
      const b = boxes[i];
      if (!b) {
        arrow.style.display = "none";
        continue;
      }
      const below = b.t < ARROW_H + 14; // no room above: point up from below
      arrow.classList.toggle("up", below);
      arrow.style.display = "block";
      arrow.style.left = `${b.l + b.w / 2 - ARROW_W / 2}px`;
      arrow.style.top = `${below ? b.t + b.h + 6 : b.t - ARROW_H - 6}px`;
    }
    // Rings: the first chest's box, or whatever the card points at.
    const ringBoxes: Box[] = card
      ? findVisible(card.ring)
          .slice(0, 3)
          .map((el) => boxAround([el], 5))
          .filter((b): b is Box => b != null)
      : showChestCard
        ? boxes
        : [];
    for (let i = 0; i < 3; i++) {
      const ring = ringRefs.current[i];
      if (!ring) continue;
      const b = ringBoxes[i];
      ring.style.display = b ? "block" : "none";
      if (b) place(ring, b);
    }
    if (ringBoxes.length === 0) {
      placeCard(cardRef.current, null, card?.pos);
      return;
    }
    const l = Math.min(...ringBoxes.map((b) => b.l));
    const t = Math.min(...ringBoxes.map((b) => b.t));
    const r = Math.max(...ringBoxes.map((b) => b.l + b.w));
    const bt = Math.max(...ringBoxes.map((b) => b.t + b.h));
    placeCard(cardRef.current, { l, t, w: r - l, h: bt - t }, card?.pos);
  };
  const measureRef = useRef(measure);
  measureRef.current = measure;

  const live = chestStage || card != null;
  useLayoutEffect(() => {
    if (live) measureRef.current();
  });
  useEffect(() => {
    if (!live) return;
    let raf = 0;
    const loop = () => {
      measureRef.current();
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [live]);

  if (!live) return null;

  return createPortal(
    <div className="guide-layer" data-kind="delve">
      {[0, 1, 2].map((i) => (
        <div
          key={i}
          className="guide-ring"
          ref={(el) => {
            ringRefs.current[i] = el;
          }}
        />
      ))}
      {chestStage &&
        [0, 1, 2].map((i) => (
          <GuideArrow
            key={i}
            arrowRef={(el) => {
              arrowRefs.current[i] = el;
            }}
          />
        ))}
      {card && (
        <GuideCard cardRef={cardRef} text={card.text} passive>
          {card.signs && (
            <div className="guide-omens">
              {card.signs.map((sign) => (
                <div className="guide-omen" key={sign}>
                  <span className="guide-omen-glyph" aria-hidden>
                    <GameIcon name={OMEN_META[sign].glyph} />
                  </span>
                  <span>{rich(OMEN_TEXT[sign])}</span>
                </div>
              ))}
            </div>
          )}
        </GuideCard>
      )}
      {!card && showChestCard && (
        <GuideCard cardRef={cardRef} text={DELVE_TEXT.chest} passive />
      )}
    </div>,
    document.body
  );
}
