// ============================================================================
// A line to type in, in our own letters. A real text field lies over the
// painted one, so the phone's keyboard, pasting and selecting all work; its own
// letters and caret don't show unless the text holds one we can't write.
// ============================================================================

import { useRef, useState } from "react";
import { canWrite } from "@/components/pixel/font";
import { rect, text, textWidth } from "@/components/pixel/kit";
import { Box, boxStyle } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";

const H = 17;
/** Columns before its first letter. */
const IN = 6;

/** The letter gap nearest to `x` columns into the text. */
export function gapAt(s: string, x: number): number {
  let best = 0;
  for (let i = 1; i <= s.length; i++) if (Math.abs(textWidth(s.slice(0, i)) - x) < Math.abs(textWidth(s.slice(0, best)) - x)) best = i;
  return best;
}

interface Props {
  x: number;
  y: number;
  w: number;
  label: string;
  value: string;
  max: number;
  /** Shown, dimmed, while it is empty. */
  placeholder: string;
  onChange: (s: string) => void;
  onEnter: () => void;
}
export function NameField({ x, y, w, label, value, max, placeholder, onChange, onEnter }: Props) {
  const field = useRef<HTMLInputElement>(null);
  const [marked, setMarked] = useState<[from: number, to: number] | null>(null);
  const ours = canWrite(value);
  const ghost = canWrite(placeholder);
  const follow = () => {
    const el = field.current;
    setMarked(el && document.activeElement === el ? [el.selectionStart ?? 0, el.selectionEnd ?? 0] : null);
  };
  const [from, to] = marked ?? [-1, -1];
  return (
    <div className="px-box keep-field" style={boxStyle({ x, y, w, h: H })}>
      <PixelCanvas
        w={w} h={H} deps={[value, placeholder, ours, from, to]}
        draw={(g) => {
          rect(g, 0, 0, w, H, "k");
          rect(g, 1, 1, w - 2, H - 2, "1");
          rect(g, 1, 1, w - 2, 1, "K");
          rect(g, 1, H - 2, w - 2, 1, marked ? "G" : "3");
          if (!ours) return;
          const at = (i: number) => IN + textWidth(value.slice(0, i));
          if (to > from) rect(g, at(from), 3, at(to) - at(from), 11, "U");
          if (value) text(g, value, IN, 5, "D");
          else if (ghost) text(g, placeholder, IN, 5, "4");
        }}
      />
      {ours && from >= 0 && from === to && (
        // `key`: it shows at once after every letter.
        <Box key={`${value}${from}`} className="keep-caret px-label" x={IN + textWidth(value.slice(0, from))} y={4} w={1} h={9} />
      )}
      <input
        ref={field} type="text" className={`profile-name-input${ours ? "" : " plain"}`} aria-label={label} value={value} maxLength={max} placeholder={placeholder}
        autoComplete="off" spellCheck={false}
        onChange={(e) => {
          onChange(e.target.value);
          follow();
        }}
        onSelect={follow} onFocus={follow} onBlur={() => setMarked(null)} onKeyUp={follow}
        onClick={(e) => {
          // A tap goes by our letters, not by the ones that don't show.
          const el = e.currentTarget;
          if (ours && el.selectionStart === el.selectionEnd) {
            const r = el.getBoundingClientRect();
            const i = gapAt(value, ((e.clientX - r.left) / r.width) * w - IN);
            el.setSelectionRange(i, i);
          }
          follow();
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter") onEnter();
        }}
      />
    </div>
  );
}
