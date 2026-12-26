// ============================================================================
// The guide card and the arrow over a reward chest, in whichever look is on:
// the Black Keep's (KeepCard.tsx), or the dark wood card that goes with the
// hand-drawn screens. Either way the one speaking is whoever keeps the place
// (GuideDef.speaker). Shared by GuideLayer (menus) and DelveGuide (dungeon).
// Pure presentation: where things sit is decided by the callers (layout.ts).
// ============================================================================

import type { ReactNode, Ref } from "react";
import { usePixelArt } from "@/hooks/usePixelArt";
import type { Speaker } from "@/meta/guides";
import { SPEAKER_NAME } from "./cardPlan";
import { KeepArrow, KeepCard } from "./KeepCard";

/** `<b>…</b>` in the wording becomes a gold name; nothing else is parsed, so
 *  card text can never inject markup. */
function rich(text: string): ReactNode[] {
  return text.split(/<b>(.*?)<\/b>/g).map((part, i) =>
    i % 2 === 1 ? <b key={i}>{part}</b> : part
  );
}

/** The big bouncing arrow that points down at a reward chest. */
export function GuideArrow({ arrowRef }: { arrowRef?: Ref<HTMLDivElement> }) {
  if (usePixelArt()) return <KeepArrow arrowRef={arrowRef} />;
  return (
    <div className="guide-arrow" ref={arrowRef} aria-hidden>
      <svg viewBox="0 0 28 30" width="42" height="45">
        <path
          d="M14 29L2 12h7V1h10v11h7z"
          fill="#f5b301"
          stroke="#17100a"
          strokeWidth="1.5"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

export interface CardProps {
  cardRef?: Ref<HTMLDivElement>;
  speaker: Speaker;
  text: string;
  /** The dungeon's path signs, listed under the text. Keep the array itself
   *  the same between renders: the layout is worked out from it. */
  signs?: readonly { src: string; text: string }[];
  /** Step dots: how many, and which one is lit. Omitted for a single card. */
  steps?: number;
  index?: number;
  /** "next"/"done" draw the button; "try" the Try it label; none = no foot. */
  action?: "next" | "done" | "try";
  onNext?: () => void;
  /** A tap on the card itself, outside its button. */
  onTap?: () => void;
  /** Does not take taps (the dungeon cards sit beside the game). */
  passive?: boolean;
}

export function GuideCard(p: CardProps) {
  return usePixelArt() ? <KeepCard {...p} /> : <WoodCard {...p} />;
}

function WoodCard({
  cardRef,
  speaker,
  text,
  signs,
  steps = 1,
  index = 0,
  action,
  onNext,
  onTap,
  passive,
}: CardProps) {
  const dots = steps > 1;
  return (
    <div
      className={`guide-card${passive ? " passive" : ""}`}
      ref={cardRef}
      role="status"
      aria-live="polite"
      onClick={onTap}
    >
      <div className="guide-card-top">
        <div className={`guide-medal ${speaker}`} role="img" aria-label={SPEAKER_NAME[speaker]} />
        <div className="guide-text">
          {rich(text)}
          {signs && signs.length > 0 && (
            <div className="guide-omens">
              {signs.map((sign) => (
                <div className="guide-omen" key={sign.src}>
                  <span className="guide-omen-glyph" aria-hidden>
                    <img src={sign.src} alt="" draggable={false} />
                  </span>
                  <span>{rich(sign.text)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      {(dots || action) && (
        <div className="guide-foot">
          {dots && (
            <span className="guide-dots" aria-label={`Step ${index + 1} of ${steps}`}>
              {Array.from({ length: steps }, (_, k) => (
                <i key={k} className={k === index ? "on" : undefined} />
              ))}
            </span>
          )}
          <span className="guide-spacer" />
          {action === "try" && <span className="guide-try">Try it</span>}
          {(action === "next" || action === "done") && (
            <button
              type="button"
              className="guide-next"
              onClick={(e) => {
                // The card's own tap handler must not count this twice.
                e.stopPropagation();
                onNext?.();
              }}
            >
              {action === "done" ? "Got it" : "Next"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
