// ============================================================================
// The Gatehouse — the Home screen as a place (approved mockup: variant
// "2 — Gatehouse"; archived in docs/hub-place-mockups.md). This is the ART only,
// drawn in AppShell's hall so it pans 1:1 with the wall when you swipe. It is
// aria-hidden decoration: the tap targets are HomeScreen's invisible buttons,
// laid over the art with the same mapping (gatehouse/layout.ts).
//
// Two layers, like the mockup: the back (floor, gate, mist, sign, wall props)
// sits under the shell's vignette; the front (stall, forge, pit, a thin veil
// of mist, dust motes) sits above it, so the floor props aren't darkened.
// ============================================================================

import type { CSSProperties, ReactNode } from "react";
import { GateArt } from "@/components/DungeonGate";
import { useHomeStatus } from "@/screens/useHomeStatus";
import { GH_ASPECT, GH_VIEWBOX, type HotKey } from "./layout";
import { useGatehouseHot } from "./hot";
import { useMistTextures } from "./mist";
import { ArenaBanner, EndlessPit, Forge, Label, PropDefs, QuestBoard, Stall } from "./props";

/** The floor line: the gate and the props stand on it (scene units). */
const FLOOR_Y = 566;
/** How far the floor, its lines and the floor mist reach past the 360-wide
 *  scene, so a wide screen never shows an edge. */
const WIDE = 2000;

const hash = (i: number, k = 0) => {
  const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453;
  return s - Math.floor(s);
};

/** A prop that lights up while its tap target is hovered, pressed or focused,
 *  and greys out when it can't be used right now. */
function Hot({ k, dim, children }: { k: HotKey; dim?: boolean; children: ReactNode }) {
  const hot = useGatehouseHot();
  const cls = `gh-hot${dim ? " gh-dim" : ""}${hot === k && !dim ? " gh-lit" : ""}`;
  return <g className={cls}>{children}</g>;
}

/** How often the mist behind the gate's bars moves (see MistBand). */
const MIST_STEPS_PER_SEC = 10;

/** One drifting band of mist: a 2-period texture slid by one period, forever.
 *  `wide` repeats it (whole periods, so the phase is unchanged) to cover the
 *  floor past the scene's edges. */
function MistBand({
  url,
  x,
  y,
  tile,
  h,
  dur,
  dir,
  op,
  wide,
}: {
  url: string;
  x: number;
  y: number;
  tile: number;
  h: number;
  dur: number;
  dir: 1 | -1;
  op: number;
  wide?: boolean;
}) {
  const x0 = dir > 0 ? x - tile : x;
  const shift = wide ? Math.ceil(1200 / tile) * tile : 0;
  const copies = 1 + shift / tile;
  const style = {
    ["--tile" as string]: `${dir > 0 ? tile : -tile}px`,
    animationDuration: `${dur}s`,
    animationDelay: `-${(dur * 0.37).toFixed(1)}s`,
    // The mist behind the gate's bars stays in the SVG, where every move of
    // it repaints the gate. It drifts well under a pixel a frame, so it moves
    // ten times a second instead of sixty: the same drift to the eye, a sixth
    // of the repaints. Ten a second because the delays above are tenths of a
    // second, which keeps every band stepping on the same frames.
    ...(wide ? null : { animationTimingFunction: `steps(${Math.round(dur * MIST_STEPS_PER_SEC)})` }),
  } as CSSProperties;
  return (
    <g opacity={op}>
      <g className="gh-mist" style={style}>
        {Array.from({ length: copies }, (_, i) => (
          <image
            key={i}
            href={url}
            x={x0 - shift + i * 2 * tile}
            y={y}
            width={tile * 2}
            height={h}
            preserveAspectRatio="none"
          />
        ))}
      </g>
    </g>
  );
}

/** Whether the floor's mist can be drawn as layers of its own (container
 *  query units place them on the scene). Where it can't, it stays in the SVG. */
const LAYERED =
  typeof CSS !== "undefined" && typeof CSS.supports === "function" && CSS.supports("width", "1cqw");

/** A band of mist as a layer of its own: the same texture, place, drift and
 *  phase as MistBand, but an HTML box slid by a transform, so the phone
 *  moves a picture it has already drawn instead of repainting the scene under
 *  it every frame. Lives in a .gh-mist-layer (styles.css maps scene units). */
function MistLayerBand({
  url,
  y,
  tile,
  h,
  dur,
  dir,
  op,
}: {
  url: string;
  y: number;
  tile: number;
  h: number;
  dur: number;
  dir: 1 | -1;
  op: number;
}) {
  const style = {
    ["--t" as string]: tile,
    ["--y" as string]: y,
    ["--h" as string]: h,
    ["--dir" as string]: dir,
    backgroundImage: `url(${url})`,
    opacity: op,
    animationDuration: `${dur}s`,
    animationDelay: `-${(dur * 0.37).toFixed(1)}s`,
  } as CSSProperties;
  return <div className={`gh-mist gh-mist-band${dir > 0 ? " fwd" : ""}`} style={style} />;
}

function Floor() {
  const lines: ReactNode[] = [];
  for (let k = -32; k <= 32; k++) {
    const bx = 180 + k * 60;
    lines.push(
      <line key={`r${k}`} x1={(180 + (bx - 180) * 0.384).toFixed(1)} y1={FLOOR_Y} x2={bx} y2={720} />
    );
  }
  for (let i = 1; i <= 4; i++) {
    const y = (FLOOR_Y + 154 * Math.pow(i / 5, 1.5)).toFixed(1);
    lines.push(<line key={`h${i}`} x1={-WIDE} y1={y} x2={360 + WIDE} y2={y} />);
  }
  return (
    <g>
      <rect x={-WIDE} y={FLOOR_Y} width={360 + 2 * WIDE} height={154} fill="url(#ghb-floor)" />
      <g stroke="#0a0c0e" strokeWidth="1.5" opacity=".85">
        {lines}
      </g>
      <rect x={-WIDE} y={FLOOR_Y - 6} width={360 + 2 * WIDE} height={8} fill="#07090a" opacity=".75" />
    </g>
  );
}

/** The back layer: floor, gate (with mist and eyes behind the bars), the
 *  mist spilling over the flagstones, the Dungeons sign and the wall props. */
export function GatehouseBack() {
  const st = useHomeStatus();
  const mist = useMistTextures();
  const p = "ghb-";
  const gateInterior = (
    <>
      <ellipse cx="340" cy="930" rx="170" ry="190" fill="url(#ghb-mistglow)" />
      {mist && (
        <g className="gh-mist-in">
          <MistBand url={mist[0]} x={212} y={650} tile={430} h={300} dur={64} dir={-1} op={0.34} />
        </g>
      )}
      <g className="gh-eyes">
        <ellipse cx="322" cy="760" rx="5" ry="3" fill="#ffb347" />
        <ellipse cx="350" cy="760" rx="5" ry="3" fill="#ffb347" />
      </g>
      {mist && (
        <g className="gh-mist-in">
          <MistBand url={mist[1]} x={212} y={570} tile={540} h={380} dur={41} dir={1} op={0.42} />
        </g>
      )}
    </>
  );
  return (
    <>
    <svg className="gatehouse-svg" viewBox={GH_VIEWBOX} preserveAspectRatio={GH_ASPECT} aria-hidden="true">
      <PropDefs p={p} />
      <defs>
        <linearGradient id="ghb-floor" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#2a3037" />
          <stop offset="1" stopColor="#0e1113" />
        </linearGradient>
        <radialGradient id="ghb-mistglow" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#8fb0cf" stopOpacity="0.30" />
          <stop offset="1" stopColor="#8fb0cf" stopOpacity="0" />
        </radialGradient>
        <radialGradient id="ghb-vmist" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#a855f7" stopOpacity="0.34" />
          <stop offset="1" stopColor="#a855f7" stopOpacity="0" />
        </radialGradient>
        <radialGradient
          id="ghb-floormaskg"
          gradientUnits="userSpaceOnUse"
          cx="180"
          cy="590"
          r="215"
          gradientTransform="translate(180 590) scale(1 0.5) translate(-180 -590)"
        >
          <stop offset="0" stopColor="#fff" stopOpacity="1" />
          <stop offset="0.55" stopColor="#fff" stopOpacity="0.75" />
          <stop offset="1" stopColor="#fff" stopOpacity="0.2" />
        </radialGradient>
        <mask id="ghb-floormask" maskUnits="userSpaceOnUse" x={-WIDE} y="470" width={360 + 2 * WIDE} height="250">
          <rect x={-WIDE} y="470" width={360 + 2 * WIDE} height="250" fill="url(#ghb-floormaskg)" />
        </mask>
      </defs>

      <Floor />

      {/* The gate itself never takes a filter (it would re-filter the moving
          mist every frame): the sign below is what lights up and greys out. */}
      <g transform={`translate(180 ${FLOOR_Y}) scale(0.6) translate(-340 -934)`}>
        <GateArt interior={gateInterior} />
      </g>

      {/* Mist spilling out across the flagstones, thickest at the gate mouth. */}
      {mist && !LAYERED && (
        <g className="gh-mist-in" mask="url(#ghb-floormask)">
          <MistBand url={mist[2]} x={0} y={486} tile={560} h={160} dur={47} dir={-1} op={0.9} wide />
          <MistBand url={mist[3]} x={0} y={520} tile={700} h={142} dur={31} dir={1} op={0.72} wide />
        </g>
      )}
      {st.endlessUnlocked && !LAYERED && (
        <ellipse className="gh-pulse" cx="180" cy="614" rx="84" ry="30" fill="url(#ghb-vmist)" />
      )}

      {/* The hanging Dungeons sign (part of the gate's tap target). */}
      <Hot k="gate" dim={!st.ready}>
        <line x1="128" y1="196" x2="128" y2="276" stroke="#2c2c32" strokeWidth="2.5" strokeDasharray="4 2" />
        <line x1="232" y1="196" x2="232" y2="276" stroke="#2c2c32" strokeWidth="2.5" strokeDasharray="4 2" />
        <rect x="104" y="274" width="152" height="52" rx="6" fill={`url(#${p}wood)`} stroke="#f5b301" strokeWidth="2" />
        <rect x="108.5" y="278.5" width="143" height="43" rx="4" fill="none" stroke="#000" strokeWidth="1" opacity=".35" />
        <text x="180" y="299" className="gh-sign-t">
          Dungeons
        </text>
        <text x="180" y="314" className="gh-sign-s">
          {st.ready ? "Descend for gold & legends" : "Build a warband to play"}
        </text>
      </Hot>

      <Hot k="quests">
        <g transform="translate(43 296) scale(.92)">
          <QuestBoard />
        </g>
        <Label x={43} y={341} text="Quests" badge={st.questAlert} />
      </Hot>

      <Hot k="arena" dim={!st.ready}>
        <g transform="translate(317 236) scale(.8)">
          <ArenaBanner p={p} />
        </g>
        <Label x={317} y={337} text="Arena" />
      </Hot>
    </svg>
    {/* The floor's mist and the pit's glow, as layers over the art. Nothing
        drawn after them in the SVG reaches this low (the sign, the board and
        the banner all end above y = 345), so the stacking is unchanged. */}
    {LAYERED && (
      <div className="gh-mist-layer">
        {mist && (
          <div className="gh-mist-floor gh-mist-in">
            <MistLayerBand url={mist[2]} y={486} tile={560} h={160} dur={47} dir={-1} op={0.9} />
            <MistLayerBand url={mist[3]} y={520} tile={700} h={142} dur={31} dir={1} op={0.72} />
          </div>
        )}
        {st.endlessUnlocked && <div className="gh-pulse gh-pulse-layer" />}
      </div>
    )}
    </>
  );
}

const MOTES = [
  [55, 180],
  [305, 180],
] as const;

/** The front layer: the stall, the forge, the Endless pit, a thin veil of
 *  mist in front of them, and dust drifting up through the torchlight. */
export function GatehouseFront() {
  const st = useHomeStatus();
  const mist = useMistTextures();
  const p = "ghf-";
  const endlessSuffix = !st.endlessUnlocked
    ? "Clear floor 5"
    : st.bestWave > 0
      ? `Best: Wave ${st.bestWave}`
      : undefined;
  return (
    <>
    <svg className="gatehouse-svg" viewBox={GH_VIEWBOX} preserveAspectRatio={GH_ASPECT} aria-hidden="true">
      <PropDefs p={p} />

      <Hot k="shop">
        <g transform="translate(52 646) scale(.8)">
          <Stall p={p} />
        </g>
        <Label x={52} y={660} text="Shop" badge={st.newStock} />
      </Hot>

      <Hot k="forge">
        <g transform="translate(308 646) scale(.8)">
          <Forge p={p} />
        </g>
        <Label x={308} y={660} text="Forge" count={st.forgeable} />
      </Hot>

      <Hot k="endless" dim={!st.ready || !st.endlessUnlocked}>
        <g transform="translate(180 630) scale(.8)">
          <EndlessPit p={p} chained={!st.endlessUnlocked} />
        </g>
        <Label x={180} y={656} text="Endless" suffix={endlessSuffix} color="#c4b5fd" stroke="#5b3f8a" />
      </Hot>

      {/* A thin veil in front of the stall, forge and pit. */}
      {mist && !LAYERED && (
        <g opacity=".3">
          <g className="gh-mist-in">
            <MistBand url={mist[3]} x={0} y={586} tile={780} h={76} dur={55} dir={-1} op={1} wide />
          </g>
        </g>
      )}

      {MOTES.map(([mx, my], k) =>
        Array.from({ length: 7 }, (_, i) => (
          <circle
            key={`${k}-${i}`}
            className="gh-mote"
            cx={mx + (hash(i, k) - 0.5) * 90}
            cy={my + (hash(i, k + 5) - 0.2) * 110}
            r={1}
            style={
              {
                ["--mx" as string]: `${((hash(i, k + 9) - 0.5) * 50).toFixed(0)}px`,
                animationDuration: `${(5 + hash(i, k + 2) * 5).toFixed(1)}s`,
                animationDelay: `${(-hash(i, k + 7) * 8).toFixed(1)}s`,
              } as CSSProperties
            }
          />
        ))
      )}
    </svg>
    {/* The veil, as a layer (the dust above never drifts this low). */}
    {LAYERED && mist && (
      <div className="gh-mist-layer">
        <div className="gh-mist-in">
          <div className="gh-mist-veil">
            <MistLayerBand url={mist[3]} y={586} tile={780} h={76} dur={55} dir={-1} op={1} />
          </div>
        </div>
      </div>
    )}
    </>
  );
}
