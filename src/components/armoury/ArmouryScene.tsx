import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import type { ItemLoadouts } from "@/types";
import { getUnitDef } from "@/data/units";
import { MAX_DECK } from "@/utils/constants";
import { PortraitCanvas } from "./PortraitCanvas";
import { GearPips } from "./GearPips";

/** Pedestal centres on the 360px-wide stage (the mockup's coordinates). */
const XS = [54, 119, 184, 249];
/** A press held this long without moving picks the unit up. */
const HOLD_MS = 220;
/** …or moving this far (px) does, straight away. */
const DRAG_PX = 7;

interface Props {
  deck: string[];
  warbandIndex: number;
  warbandCount: number;
  onSwitchWarband: (i: number) => void;
  /** The selected pedestal unit (lifted, with its Info / Remove bar). */
  selected: string | null;
  /** Placing mode: the collection unit waiting for a pedestal, and the only
   *  legal target when the one-Legendary rule narrows it (else null). */
  placing: string | null;
  onlyTarget: string | null;
  /** Ring this pedestal's plaque briefly (it just arrived or moved). */
  flash: string | null;
  loadouts: ItemLoadouts;
  /** Unworn item copies — the satchel's badge. */
  unworn: number;
  tip: string;
  /** Pick-up-and-drag is off while placing, equipping or with the bag open. */
  dragEnabled: boolean;
  onTapUnit: (defId: string) => void;
  onTapEmpty: () => void;
  onSwap: (from: number, to: number) => void;
  onOpenBag: () => void;
  /** The bar under the selected pedestal unit. */
  bar: ReactNode;
}

/** Pin an element's CSS loop to the document timeline (start = `offsetMs`),
 *  so every copy of that loop shares ONE phase. A sprite that (re)appears on a
 *  pedestal — after a warband switch or leaving equip mode — joins the bob
 *  exactly where it would have been, instead of starting it over. */
function usePhaseLock<T extends HTMLElement>(offsetMs = 0) {
  const ref = useRef<T>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || typeof el.getAnimations !== "function") return;
    for (const a of el.getAnimations()) a.startTime = offsetMs;
  }, [offsetMs]);
  return ref;
}

/** One unit standing on a pedestal: the outer span lifts on selection, the
 *  inner one bobs on the shared clock, so neither ever restarts the other. */
function StandSprite({ defId }: { defId: string }) {
  const bob = usePhaseLock<HTMLSpanElement>();
  return (
    <span className="armoury-stand-lift">
      <span className="armoury-stand-bob" ref={bob}>
        <PortraitCanvas defId={defId} size={62} transparent />
      </span>
    </span>
  );
}

/** Torchlight pooling on the wall (on the shared clock, so leaving and
 *  re-entering the scene — equip mode — doesn't restart its pulse). */
function TorchGlow({ left, offsetMs }: { left: number; offsetMs: number }) {
  const glow = usePhaseLock<HTMLElement>(offsetMs);
  return <i className="armoury-tglow" ref={glow} style={{ left }} />;
}

/** The dashed "+" on an empty pedestal (its glow on the shared clock too). */
function EmptySlotButton({ left, onTap }: { left: number; onTap: () => void }) {
  const glow = usePhaseLock<HTMLButtonElement>();
  return (
    <button
      ref={glow}
      type="button"
      className="armoury-empty"
      style={{ left }}
      aria-label="Empty warband slot"
      onClick={(e) => {
        e.stopPropagation();
        onTap();
      }}
    >
      +
    </button>
  );
}

interface Press {
  i: number;
  pointerId: number;
  startX: number;
  startY: number;
  moved: boolean;
  timer: number;
}

/** The top of the Armoury: the active warband on four stone pedestals, the
 *  1 / 2 / 3 warband switch, and the bag satchel. Hold and drag a pedestal
 *  unit onto another to swap the two; a press without movement stays a tap.
 *  Every pedestal element is keyed by its SLOT, so swapping or selecting never
 *  remounts a sprite — the idle bob keeps its phase. */
export function ArmouryScene(props: Props) {
  const {
    deck,
    warbandIndex,
    warbandCount,
    onSwitchWarband,
    selected,
    placing,
    onlyTarget,
    flash,
    loadouts,
    unworn,
    tip,
    dragEnabled,
    onTapUnit,
    onTapEmpty,
    onSwap,
    onOpenBag,
    bar,
  } = props;

  const stageRef = useRef<HTMLDivElement>(null);
  const ghostRef = useRef<HTMLDivElement>(null);
  const press = useRef<Press | null>(null);
  const dragEndAt = useRef(-1e9);
  const [dragFrom, setDragFrom] = useState<number | null>(null);
  const [over, setOver] = useState(-1);
  const overRef = useRef(-1);

  // A drag in flight when the deck changes underneath (warband switch) is void.
  useEffect(() => {
    return () => {
      if (press.current) clearTimeout(press.current.timer);
    };
  }, []);

  const placeGhost = (x: number, y: number) => {
    const g = ghostRef.current;
    if (g) g.style.transform = `translate3d(${x - 31}px, ${y - 42}px, 0) scale(1.18)`;
  };

  /** Which occupied pedestal (not the dragged one) the pointer is over. */
  const targetAt = (x: number, y: number, from: number): number => {
    const stage = stageRef.current;
    if (!stage) return -1;
    const r = stage.getBoundingClientRect();
    const k = r.width / 360; // the stage may be scaled on narrow screens
    const sx = (x - r.left) / k;
    const sy = (y - r.top) / k;
    if (sy < 60 || sy > 215) return -1;
    let best = -1;
    let bd = 33;
    XS.forEach((cx, i) => {
      const d = Math.abs(sx - cx);
      if (d < bd && i < deck.length && i !== from) {
        bd = d;
        best = i;
      }
    });
    return best;
  };

  const begin = (x: number, y: number) => {
    const p = press.current;
    if (!p) return;
    clearTimeout(p.timer);
    setDragFrom(p.i);
    overRef.current = -1;
    setOver(-1);
    // The ghost mounts on the next render; position it then.
    requestAnimationFrame(() => placeGhost(x, y));
  };

  const finish = (e: React.PointerEvent, cancelled: boolean) => {
    const p = press.current;
    if (!p || e.pointerId !== p.pointerId) return;
    clearTimeout(p.timer);
    press.current = null;
    try {
      e.currentTarget.releasePointerCapture(p.pointerId);
    } catch {
      // already released
    }
    if (dragFrom === null) return; // a plain tap: onClick selects
    const target = overRef.current;
    setDragFrom(null);
    setOver(-1);
    overRef.current = -1;
    if (!p.moved && target < 0) return; // held but never moved: still a tap
    dragEndAt.current = performance.now(); // swallow the click after release
    if (cancelled || target < 0) return;
    onSwap(p.i, target);
  };

  const onPointerDown = (e: React.PointerEvent, i: number) => {
    if (!dragEnabled || e.button > 0) return;
    if (press.current) clearTimeout(press.current.timer);
    const x = e.clientX;
    const y = e.clientY;
    press.current = {
      i,
      pointerId: e.pointerId,
      startX: x,
      startY: y,
      moved: false,
      timer: window.setTimeout(() => {
        if (press.current && dragFrom === null) begin(x, y);
      }, HOLD_MS),
    };
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {
      // capture unsupported — the drag still works while over the stand
    }
  };

  const onPointerMove = (e: React.PointerEvent) => {
    const p = press.current;
    if (!p || e.pointerId !== p.pointerId) return;
    if (!p.moved && Math.hypot(e.clientX - p.startX, e.clientY - p.startY) > DRAG_PX) {
      p.moved = true;
      if (dragFrom === null) begin(e.clientX, e.clientY);
    }
    if (dragFrom === null && !p.moved) return;
    placeGhost(e.clientX, e.clientY);
    const t = targetAt(e.clientX, e.clientY, p.i);
    if (t !== overRef.current) {
      overRef.current = t;
      setOver(t);
    }
  };

  const dragging = dragFrom !== null;
  const shownTip = dragging ? "Drop on another pedestal to swap" : tip;

  return (
    <section className={`armoury-scene${dragging ? " dragging" : ""}`}>
      <h1 className="title armoury-title">Collection</h1>
      <div className="armoury-wbsel" role="group" aria-label="Saved warbands">
        <small>
          Warband · {deck.length}/{MAX_DECK}
        </small>
        {Array.from({ length: warbandCount }, (_, i) => (
          <button
            key={i}
            type="button"
            className={`armoury-wbt${i === warbandIndex ? " on" : ""}`}
            aria-label={`Warband ${i + 1}`}
            aria-pressed={i === warbandIndex}
            onClick={() => onSwitchWarband(i)}
          >
            {i + 1}
          </button>
        ))}
      </div>
      <span className="armoury-tip" aria-live="polite">
        {shownTip}
      </span>

      <div className="armoury-stage" ref={stageRef}>
        <TorchGlow left={-40} offsetMs={0} />
        <TorchGlow left={230} offsetMs={500} />
        {XS.map((x, i) => {
          const id = deck[i];
          const on = !!id && selected === id;
          const legal = !!id && !!placing && (!onlyTarget || onlyTarget === id);
          const ring = on ? "sel" : legal ? "tgt" : "";
          return (
            <div key={i} className="armoury-slot">
              <Pedestal
                x={x}
                n={i + 1}
                lit={!!id}
                ring={ring}
                over={over === i}
              />
              {id ? (
                <>
                  <button
                    type="button"
                    className={`armoury-stand${on ? " sel" : ""}${
                      placing && !legal ? " blocked" : ""
                    }${dragFrom === i ? " lifted" : ""}`}
                    style={{ left: x - 31 }}
                    aria-pressed={on}
                    aria-label={
                      placing
                        ? `Put ${getUnitDef(placing).name} in place of ${getUnitDef(id).name}`
                        : `Select ${getUnitDef(id).name}`
                    }
                    onPointerDown={(e) => onPointerDown(e, i)}
                    onPointerMove={onPointerMove}
                    onPointerUp={(e) => finish(e, false)}
                    onPointerCancel={(e) => finish(e, true)}
                    onClick={(e) => {
                      e.stopPropagation();
                      if (performance.now() - dragEndAt.current < 80) return;
                      onTapUnit(id);
                    }}
                  >
                    <StandSprite defId={id} />
                  </button>
                  <div
                    className={`armoury-plaque${flash === id ? " just" : ""}`}
                    style={{ left: x - 33 }}
                  >
                    <b>{getUnitDef(id).name}</b>
                    <GearPips loadout={loadouts[id]} />
                  </div>
                  {on && !dragging && (
                    <div className="armoury-bar-anchor" style={{ left: x - 49.5 }}>
                      {bar}
                    </div>
                  )}
                </>
              ) : (
                <>
                  <EmptySlotButton left={x - 21} onTap={onTapEmpty} />
                  <div className="armoury-plaque empty" style={{ left: x - 33 }}>
                    <b>Empty</b>
                  </div>
                </>
              )}
            </div>
          );
        })}
        <button
          type="button"
          className="armoury-satchel"
          aria-label={`Open the bag (${unworn} unworn)`}
          onClick={(e) => {
            e.stopPropagation();
            onOpenBag();
          }}
        >
          <Satchel />
          {unworn > 0 && <i className="armoury-count">{unworn}</i>}
          <em>Bag</em>
        </button>
      </div>

      {dragging && deck[dragFrom] && (
        <div className="armoury-dragghost" ref={ghostRef} aria-hidden>
          <PortraitCanvas defId={deck[dragFrom]} size={62} transparent />
        </div>
      )}
    </section>
  );
}

/** One round stone pedestal, its number carved on the front. Stand-in art. */
function Pedestal({
  x,
  n,
  lit,
  ring,
  over,
}: {
  x: number;
  n: number;
  lit: boolean;
  ring: "" | "sel" | "tgt";
  over: boolean;
}) {
  return (
    <svg
      className={`armoury-ped${over ? " over" : ""}`}
      style={{ left: x - 30 }}
      viewBox="0 0 60 38"
      width={60}
      height={38}
      aria-hidden
    >
      <ellipse cx="30" cy="29" rx="29" ry="7.5" fill="#000" opacity=".55" />
      <path d="M4 10v12a26 7 0 0052 0V10z" fill="#3a4149" stroke="#1c2228" strokeWidth="1" />
      <path d="M4 10v12a26 7 0 0012 5.5V15.5A26 7 0 014 10z" fill="#000" opacity=".22" />
      <ellipse
        cx="30"
        cy="10"
        rx="26"
        ry="7"
        fill={lit ? "#6a747e" : "#4d565f"}
        stroke={ring ? "#f5b301" : "#1c2228"}
        strokeWidth={ring ? 1.8 : 1}
        strokeDasharray={ring === "tgt" ? "5 3" : undefined}
      />
      <ellipse cx="30" cy="9.2" rx="19" ry="4.2" fill={lit ? "#8b96a0" : "#5d6770"} opacity=".5" />
      <text
        x="30"
        y="26"
        textAnchor="middle"
        fontFamily="Grenze Gotisch, serif"
        fontSize="10"
        fontWeight="700"
        fill={lit ? "#f5b301" : "#6b6254"}
      >
        {n}
      </text>
    </svg>
  );
}

/** The bag hanging on the wall. Stand-in art. */
function Satchel() {
  return (
    <svg viewBox="0 0 60 78" width={60} height={78} aria-hidden>
      <path d="M30 2v10" stroke="#2c2c32" strokeWidth="3" strokeLinecap="round" />
      <circle cx="30" cy="3" r="3" fill="#8a949e" />
      <path d="M16 30C16 14 44 14 44 30" fill="none" stroke="#6b4426" strokeWidth="4" />
      <rect x="8" y="28" width="44" height="42" rx="9" fill="#8a5a2c" stroke="#3b2616" strokeWidth="1.5" />
      <path
        d="M8 40c10 9 34 9 44 0V36a8 8 0 00-8-8H16a8 8 0 00-8 8z"
        fill="#a9683c"
        stroke="#3b2616"
        strokeWidth="1.2"
      />
      <path d="M12 62h36" stroke="#3b2616" strokeWidth="1" strokeDasharray="3 2" opacity=".7" />
      <rect x="25" y="40" width="10" height="12" rx="2" fill="#f5b301" stroke="#3b2616" strokeWidth="1.2" />
      <circle cx="30" cy="46" r="1.8" fill="#3b2616" />
    </svg>
  );
}
