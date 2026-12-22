// ============================================================================
// The guide card and the small pieces drawn around it (the Spotlight look):
// a dark wood card with Grubbins in a medal, and the bouncing gold arrow used
// on reward chests. Shared by GuideLayer (menus) and DelveGuide (dungeon).
// Pure presentation: where things sit is decided by the callers (layout.ts).
// ============================================================================

import type { ReactNode, Ref } from "react";

/** `<b>…</b>` in the wording becomes a gold name; nothing else is parsed, so
 *  card text can never inject markup. */
export function rich(text: string): ReactNode[] {
  return text.split(/<b>(.*?)<\/b>/g).map((part, i) =>
    i % 2 === 1 ? <b key={i}>{part}</b> : part
  );
}

/** Grubbins, small enough for the medal. */
export function GrubbinsFace({ size = 30 }: { size?: number }) {
  return (
    <svg viewBox="-20 -24 40 40" width={size} height={size} aria-hidden>
      <path d="M-12,-2 L-19,-11 L-9,2 Z M12,-2 L19,-11 L9,2 Z" fill="#6f9a3a" />
      <ellipse cx="0" cy="2" rx="12" ry="11" fill="#7dab44" />
      <rect x="-8" y="-21" width="16" height="12" rx="2" fill="#2a1830" />
      <rect x="-12" y="-10" width="24" height="3.5" rx="1.7" fill="#2a1830" />
      <rect x="-8" y="-14" width="16" height="3" fill="#f5b301" />
      <ellipse cx="-4.5" cy="0" rx="2.8" ry="3.2" fill="#ffe27a" />
      <ellipse cx="4.5" cy="0" rx="2.8" ry="3.2" fill="#ffe27a" />
      <circle cx="-4" cy=".5" r="1.2" fill="#1a140d" />
      <circle cx="5" cy=".5" r="1.2" fill="#1a140d" />
      <path
        d="M-5,8 Q0,11.5 5,8"
        stroke="#2d3f18"
        strokeWidth="1.4"
        fill="none"
        strokeLinecap="round"
      />
    </svg>
  );
}

/** The big bouncing arrow that points down at a reward chest. */
export function GuideArrow({ arrowRef }: { arrowRef?: Ref<HTMLDivElement> }) {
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

interface CardProps {
  cardRef?: Ref<HTMLDivElement>;
  text: string;
  /** Lines under the text (the dungeon's path signs). */
  children?: ReactNode;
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

export function GuideCard({
  cardRef,
  text,
  children,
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
        <div className="guide-medal">
          <GrubbinsFace />
        </div>
        <div className="guide-text">
          {rich(text)}
          {children}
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
