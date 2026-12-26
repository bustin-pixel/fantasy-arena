export interface BarButton {
  label: string;
  /** "gold" = the highlighted second action (Use / Remove / Unlock / Yes);
   *  "off" = shown but dimmed (Unlock when gold is short — still tappable so
   *  it can say how much is needed). */
  tone?: "plain" | "gold" | "off";
  ariaLabel?: string;
  onClick: () => void;
}

export interface BarSpec {
  buttons: BarButton[];
  /** A one-line question above the buttons (the Unlock confirm). */
  prompt?: string;
}

interface Props extends BarSpec {
  className?: string;
  style?: React.CSSProperties;
}

/** The small two-button bar under an enlarged unit — identical on a pedestal
 *  and under a collection card (same size, same gold second button). Presses
 *  and clicks stop here so they never select the card or start a pedestal
 *  drag underneath. Mounting plays a short pop-in once; it is not keyed on
 *  anything that changes while it stays open, so it never replays. */
export function ActionBar({ buttons, prompt, className, style }: Props) {
  return (
    <div
      className={`armoury-bar${prompt ? " confirm" : ""}${className ? ` ${className}` : ""}`}
      style={style}
      onClick={(e) => e.stopPropagation()}
      onPointerDown={(e) => e.stopPropagation()}
      role="group"
    >
      {prompt && <span className="armoury-bar-prompt">{prompt}</span>}
      <span className="armoury-bar-row">
        {buttons.map((b) => (
          <button
            key={b.label}
            type="button"
            className={b.tone && b.tone !== "plain" ? b.tone : undefined}
            aria-label={b.ariaLabel}
            onClick={b.onClick}
          >
            {b.label}
          </button>
        ))}
      </span>
    </div>
  );
}
