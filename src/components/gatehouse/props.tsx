// ============================================================================
// Gatehouse props — the stand-in art from the approved mockup
// (public/mockups/hub-place.html, variant "2 — Gatehouse"), ported to JSX
// unchanged. The stall, forge, board, banner and pit are QUICK MOCK ART: the
// user knows, and proper art is a later step (mocked up before it is wired in).
//
// Local coordinates: the stall and forge stand on (0, 0) bottom-centre, the
// board and pit are centred on (0, 0), the banner hangs from its rod at (0, 0).
// `p` is the id prefix of the <svg> the prop is drawn in (gradients).
// ============================================================================

import type { CSSProperties } from "react";

const spark = (dx: number, delay = 0): CSSProperties =>
  ({ ["--dx" as string]: `${dx}px`, animationDelay: `${delay}s` }) as CSSProperties;

/** Gradients the props use, defined once per <svg> under prefix `p`. */
export function PropDefs({ p }: { p: string }) {
  return (
    <defs>
      <radialGradient id={`${p}glow`} cx="0.5" cy="0.5" r="0.5">
        <stop offset="0" stopColor="#ffb066" stopOpacity="0.6" />
        <stop offset="0.42" stopColor="#c85a1e" stopOpacity="0.22" />
        <stop offset="1" stopColor="#c85a1e" stopOpacity="0" />
      </radialGradient>
      <radialGradient id={`${p}violet`} cx="0.5" cy="0.5" r="0.5">
        <stop offset="0" stopColor="#d8b4fe" />
        <stop offset="0.55" stopColor="#7e22ce" />
        <stop offset="1" stopColor="#1e0b33" />
      </radialGradient>
      <linearGradient id={`${p}vbeam`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#a855f7" stopOpacity="0" />
        <stop offset="1" stopColor="#a855f7" stopOpacity="0.6" />
      </linearGradient>
      <linearGradient id={`${p}wood`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#5a2d1a" />
        <stop offset="1" stopColor="#26100a" />
      </linearGradient>
      <linearGradient id={`${p}cloth`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#a82424" />
        <stop offset="1" stopColor="#5a0f0f" />
      </linearGradient>
    </defs>
  );
}

/** A rounded name tag under a prop. `badge` adds a gold dot, `count` a gold
 *  number disc, `suffix` a second, smaller line of text after the name. */
export function Label({
  x,
  y,
  text,
  badge,
  count,
  suffix,
  color,
  stroke,
}: {
  x: number;
  y: number;
  text: string;
  badge?: boolean;
  count?: number;
  suffix?: string;
  color?: string;
  stroke?: string;
}) {
  const w = Math.round(text.length * 7.4 + 22 + (suffix ? suffix.length * 4.9 + 6 : 0));
  const h = 19;
  const cx = x + w / 2 - 2;
  const cy = y - h / 2 + 1;
  return (
    <g className="gh-lbl">
      <rect
        x={x - w / 2}
        y={y - h / 2}
        width={w}
        height={h}
        rx={9.5}
        fill="#17100a"
        stroke={stroke ?? "#7a5c28"}
        strokeWidth={1.2}
      />
      <text x={x} y={y + 4.7} className="gh-lbl-t" style={color ? { fill: color } : undefined}>
        {text}
        {suffix && (
          <tspan className="gh-lbl-s" dx={6}>
            {suffix}
          </tspan>
        )}
      </text>
      {badge && !count && (
        <circle className="gh-pip" cx={cx} cy={cy} r={4.5} fill="#f5b301" stroke="#17100a" strokeWidth={1.5} />
      )}
      {count != null && count > 0 && (
        <g>
          <circle cx={cx} cy={cy} r={7} fill="#f5b301" stroke="#17100a" strokeWidth={1.5} />
          <text x={cx} y={cy + 3} className="gh-count">
            {count > 9 ? "9+" : count}
          </text>
        </g>
      )}
    </g>
  );
}

export function Stall({ p }: { p: string }) {
  const awning = Array.from({ length: 6 }, (_, i) => {
    const t0 = -54 + i * 18;
    const t1 = t0 + 18;
    const b0 = -62 + i * (124 / 6);
    const b1 = b0 + 124 / 6;
    return (
      <path
        key={i}
        d={`M${t0},-116 L${t1},-116 L${b1.toFixed(1)},-92 Q${((b0 + b1) / 2).toFixed(1)},-79 ${b0.toFixed(1)},-92 Z`}
        fill={i % 2 ? "#e3d3a6" : "#9c2424"}
        stroke="#1a0b06"
        strokeWidth={0.8}
      />
    );
  });
  return (
    <g>
      <ellipse cx="0" cy="1" rx="60" ry="7" fill="#000" opacity=".5" />
      <rect x="-46" y="-104" width="92" height="64" fill="#1c1218" />
      <rect x="-50" y="-110" width="6" height="110" rx="1.5" fill="#3b2616" />
      <rect x="44" y="-110" width="6" height="110" rx="1.5" fill="#3b2616" />
      <circle className="gh-glow" cx="34" cy="-74" r="30" fill={`url(#${p}glow)`} />
      <path d="M-13,-62 L-36,-74 L-15,-51 Z M13,-62 L36,-74 L15,-51 Z" fill="#6f9a3a" />
      <ellipse cx="0" cy="-58" rx="15" ry="14" fill="#7dab44" />
      <path d="M-15,-56 A15,14 0 0 0 15,-56 A15,9 0 0 1 -15,-56 Z" fill="#5f8a33" opacity=".6" />
      <rect x="-10" y="-89" width="20" height="16" rx="2" fill="#2a1830" />
      <rect x="-15" y="-75" width="30" height="4.5" rx="2" fill="#2a1830" />
      <rect x="-10" y="-80" width="20" height="3.5" fill="#f5b301" />
      <g className="gh-blink">
        <ellipse cx="-6" cy="-60" rx="3.6" ry="4" fill="#ffe27a" />
        <ellipse cx="6" cy="-60" rx="3.6" ry="4" fill="#ffe27a" />
        <circle cx="-5.4" cy="-59.5" r="1.5" fill="#1a140d" />
        <circle cx="6.6" cy="-59.5" r="1.5" fill="#1a140d" />
      </g>
      <circle cx="6" cy="-60" r="5.3" fill="none" stroke="#f5b301" strokeWidth="1.1" />
      <path d="M-7,-50 Q0,-45 7,-50" stroke="#2d3f18" strokeWidth="1.6" fill="none" strokeLinecap="round" />
      <path d="M-3,-48.5 l1.5,3 l1.5,-3 z" fill="#f3ead2" />
      <rect x="-54" y="-44" width="108" height="44" rx="3" fill={`url(#${p}wood)`} />
      <path d="M-27,-40 V0 M0,-40 V0 M27,-40 V0" stroke="#1a0b06" strokeWidth="1.4" opacity=".7" />
      <rect x="-57" y="-49" width="114" height="8" rx="2.5" fill="#7a4526" />
      <rect x="-57" y="-49" width="114" height="2" rx="1" fill="#b87a4a" opacity=".7" />
      <rect x="-39" y="-62" width="5" height="6" fill="#d8cfb8" />
      <circle cx="-36.5" cy="-53" r="6" fill="#c2353b" />
      <circle cx="-38.5" cy="-55" r="1.6" fill="#ff9aa0" opacity=".85" />
      <rect x="-24" y="-60" width="15" height="11" rx="2" fill="#6b3a20" stroke="#f5b301" strokeWidth="1" />
      <ellipse cx="34" cy="-50" rx="7" ry="2.6" fill="#b8860b" />
      <ellipse cx="34" cy="-53" rx="7" ry="2.6" fill="#f5b301" />
      <ellipse cx="34" cy="-56" rx="7" ry="2.6" fill="#ffd451" />
      {awning}
      <path d="M-62,-92 H62" stroke="#000" strokeWidth="2" opacity=".25" />
      <line x1="34" y1="-88" x2="34" y2="-80" stroke="#2c2c32" strokeWidth="1.5" />
      <rect x="30" y="-80" width="8" height="11" rx="2" fill="#ffcf70" stroke="#2c2c32" strokeWidth="1" />
    </g>
  );
}

export function Forge({ p }: { p: string }) {
  return (
    <g>
      <ellipse cx="0" cy="1" rx="58" ry="7" fill="#000" opacity=".5" />
      <rect x="18" y="-118" width="18" height="24" fill="#33393f" stroke="#1c2228" strokeWidth="1.2" />
      <path d="M2,0 V-74 L10,-96 H44 L52,-74 V0 Z" fill="#3f474e" stroke="#1c2228" strokeWidth="1.5" />
      <path
        d="M2,-24 H52 M2,-50 H52 M2,-74 H52 M27,-24 V0 M15,-50 V-24 M39,-50 V-24 M27,-74 V-50"
        stroke="#23292f"
        strokeWidth="1.2"
      />
      <path d="M12,-5 V-30 A15,15 0 0 1 42,-30 V-5 Z" fill="#160c08" />
      <circle className="gh-glow" cx="27" cy="-22" r="52" fill={`url(#${p}glow)`} />
      <g className="gh-flame">
        <path d="M27,-42 C37,-29 39,-20 27,-7 C15,-20 17,-29 27,-42 Z" fill="#d9591b" />
        <path d="M27,-34 C34,-25 35,-18 27,-8 C19,-18 20,-25 27,-34 Z" fill="#f4a015" />
        <path d="M27,-26 C31,-20 31,-15 27,-9 C23,-15 23,-20 27,-26 Z" fill="#ffdd57" />
      </g>
      <rect x="-44" y="-20" width="30" height="20" rx="3" fill="#4a2e1a" />
      <ellipse cx="-29" cy="-20" rx="15" ry="4" fill="#6b4426" />
      <path
        d="M-52,-40 H-12 L-3,-36 L-12,-33 H-20 Q-22,-27 -17,-22 H-41 Q-36,-27 -38,-33 H-46 Q-52,-34 -52,-40 Z"
        fill="#6a747e"
        stroke="#20262c"
        strokeWidth="1.2"
      />
      <path d="M-50,-39 H-13" stroke="#c3ced9" strokeWidth="1.4" opacity=".85" />
      <g transform="rotate(-30 -28 -46)">
        <rect x="-29.7" y="-62" width="3.4" height="22" rx="1" fill="#7a4a26" />
        <rect x="-36" y="-67" width="16" height="8.5" rx="1.5" fill="#98a2ac" stroke="#20262c" strokeWidth=".8" />
      </g>
      <circle className="gh-spark" cx="-30" cy="-42" r="1.5" fill="#ffd76a" style={spark(-9)} />
      <circle className="gh-spark" cx="-24" cy="-42" r="1.3" fill="#ffb347" style={spark(8, 0.5)} />
      <circle className="gh-spark" cx="-34" cy="-42" r="1.2" fill="#fff0b0" style={spark(-3, 1)} />
      <circle className="gh-spark" cx="27" cy="-34" r="1.4" fill="#ffd76a" style={spark(5, 0.8)} />
    </g>
  );
}

export function QuestBoard() {
  return (
    <g>
      <path d="M-44,-34 L0,-47 L44,-34 L44,-29 L-44,-29 Z" fill="#3b2616" stroke="#1a0f08" strokeWidth="1.2" />
      <rect x="-39" y="-30" width="78" height="62" rx="3" fill="#4a2e1a" stroke="#1a0f08" strokeWidth="1.5" />
      <rect x="-34" y="-25" width="68" height="52" rx="2" fill="#2e1c10" />
      <path d="M-34,-8 H34 M-34,10 H34" stroke="#22140b" strokeWidth="1.2" />
      <g transform="rotate(-5 -18 -8)">
        <rect x="-30" y="-21" width="24" height="28" fill="#ece3cf" />
        <path d="M-27,-13 h18 M-27,-8 h18 M-27,-3 h12" stroke="#8a7a5c" strokeWidth="1.2" />
        <circle cx="-18" cy="-19" r="2" fill="#b3261e" />
      </g>
      <g transform="rotate(4 14 -8)">
        <rect x="2" y="-21" width="27" height="22" fill="#e2d6ba" />
        <path d="M6,-13 h19 M6,-8 h14" stroke="#8a7a5c" strokeWidth="1.2" />
        <circle cx="15" cy="-19" r="2" fill="#1f3a6e" />
      </g>
      <g transform="rotate(-2 8 16)">
        <rect x="-9" y="6" width="32" height="17" fill="#f0e8d6" />
        <path d="M-5,12 h17 M-5,17 h12" stroke="#8a7a5c" strokeWidth="1.2" />
        <circle cx="18" cy="17" r="3.6" fill="#b3261e" />
      </g>
    </g>
  );
}

function CrossedSword({ angle }: { angle: number }) {
  return (
    <g transform={`rotate(${angle})`}>
      <rect x="-1.8" y="-26" width="3.6" height="40" fill="#e8edf2" />
      <path d="M-1.8,-26 L0,-32 L1.8,-26 Z" fill="#e8edf2" />
      <rect x="-7" y="12" width="14" height="3" fill="#f5b301" />
      <rect x="-1.6" y="15" width="3.2" height="8" fill="#7a4a26" />
    </g>
  );
}

export function ArenaBanner({ p }: { p: string }) {
  return (
    <g>
      <line x1="-34" y1="0" x2="34" y2="0" stroke="#2c2c32" strokeWidth="5" strokeLinecap="round" />
      <circle cx="-34" cy="0" r="4" fill="#d9a441" />
      <circle cx="34" cy="0" r="4" fill="#d9a441" />
      <g className="gh-sway">
        <path d="M-28,2 H28 V104 L0,88 L-28,104 Z" fill={`url(#${p}cloth)`} stroke="#f5b301" strokeWidth="2" />
        <path d="M-22,8 H22 V92 L0,80 L-22,92 Z" fill="none" stroke="#d9a441" strokeWidth=".8" opacity=".6" />
        <g transform="translate(0 44)">
          <CrossedSword angle={35} />
          <CrossedSword angle={-35} />
        </g>
      </g>
    </g>
  );
}

/** The Endless pit: a grate over violet light. `chained` = still locked. */
export function EndlessPit({ p, chained }: { p: string; chained: boolean }) {
  return (
    <g>
      <ellipse cx="0" cy="0" rx="50" ry="16" fill="#454d55" stroke="#1c2228" strokeWidth="1.5" />
      <ellipse cx="0" cy="0" rx="41" ry="12" fill="#0a0612" />
      <ellipse className="gh-pulse gh-pitbeam" cx="0" cy="1" rx="38" ry="10.5" fill={`url(#${p}violet)`} />
      <path
        className="gh-pulse gh-pitbeam"
        d="M-36,0 Q-30,-46 -16,-66 H16 Q30,-46 36,0 Z"
        fill={`url(#${p}vbeam)`}
      />
      <path
        d="M-24,-9.5 V9.5 M-8,-11.7 V11.7 M8,-11.7 V11.7 M24,-9.5 V9.5 M-40,0 H40"
        stroke="#5d6570"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <circle className="gh-spark gh-pitbeam" cx="-14" cy="-4" r="1.6" fill="#e9d5ff" style={spark(-5, 0.2)} />
      <circle className="gh-spark gh-pitbeam" cx="12" cy="-4" r="1.4" fill="#d8b4fe" style={spark(6, 0.9)} />
      {chained && (
        <g>
          <path d="M-44,-11 L44,11 M-44,11 L44,-11" stroke="#9aa3ad" strokeWidth="3.4" strokeDasharray="6 3" />
          <rect x="-7" y="-6" width="14" height="12" rx="2.5" fill="#8a949e" stroke="#20262c" />
          <path d="M-4,-6 v-3 a4,4 0 0 1 8,0 v3" fill="none" stroke="#8a949e" strokeWidth="2" />
        </g>
      )}
    </g>
  );
}
