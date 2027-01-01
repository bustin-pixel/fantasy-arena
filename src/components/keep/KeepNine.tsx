// ============================================================================
// What moves on the pages of the black book while it lies open: a lock that springs open
// the first time its page is seen, and the four who could carry the lamp. The page under
// them is printed with the same pictures standing still (ninePages).
// ============================================================================

import { useEffect, useRef, useState } from "react";
import { playSfx } from "@/audio/sfx";
import type { SealPage } from "@/components/compendium/books";
import { Box, Tap } from "@/components/pixel/page";
import { PixelCanvas } from "@/components/pixel/PixelCanvas";
import { getUnitDef } from "@/data/units";
import { useSpriteEpoch } from "@/hooks/useSpriteEpoch";
import { canCarry, type SealSlice } from "@/meta/seals";
import { prefersReducedMotion } from "@/utils/motion";
import { FPS, usePicture } from "./art";
import type { Spot } from "./bookInk";
import { useClock, useMotion } from "./clock";
import { drawLamp, drawLock, lampPlan, LAMP_SAYS, LOCK_FRAMES } from "./ninePages";

/** The lock holds, shakes twice, and gives: picture and how long it stands. */
const SPRING: readonly [frame: number, ms: number][] = [[0, 520], [1, 80], [2, 80], [1, 80], [2, 80], [0, 260], [1, 70], [2, 70], [3, 110], [4, 120], [5, 140], [6, 180]];

export function LockPlay({ spot, seal }: { spot: Spot; seal: SealPage }) {
  const nine = usePicture("nine");
  const [i, setI] = useState(prefersReducedMotion() ? SPRING.length : 0);
  const f = SPRING[i]?.[0] ?? LOCK_FRAMES - 1;
  useEffect(() => {
    if (i >= SPRING.length) return;
    const [frame, ms] = SPRING[i];
    if (i === 1 || i === 6) playSfx("chainRattle");
    if (frame === 3) playSfx("lockSpring");
    const timer = window.setTimeout(() => setI(i + 1), ms);
    return () => window.clearTimeout(timer);
  }, [i]);
  return <Box className="nine-lock px-label" x={spot.x} y={spot.y} w={spot.w} h={spot.h}><PixelCanvas w={spot.w} h={spot.h} deps={[nine, f, seal.id]} draw={(g) => drawLock(g, nine, seal, f, 0, 0)} /></Box>;
}

export function LampPick({ spot, save, onChoose }: { spot: Spot; save: SealSlice; onChoose: (id: string) => void }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [step, setStep] = useState<0 | 1 | 2>(0);
  const { life } = useMotion();
  const epoch = useSpriteEpoch();
  const plan = lampPlan(spot.w, spot.h);
  useClock(
    ref, life && picked ? FPS : 0,
    (t) => {
      const g = ref.current?.getContext("2d");
      if (!g) return;
      g.clearRect(0, 0, plan.w, plan.h);
      drawLamp(g, save, plan, 0, picked, step, t);
    },
    [save, picked, step, epoch, spot.w]
  );
  const press = () => {
    if (!picked) return;
    if (step === 1) {
      playSfx("uiSelect");
      setStep(2);
    } else onChoose(picked);
  };
  const { button: b } = plan;
  return (
    <Box className="nine-lamp" x={spot.x} y={spot.y} w={plan.w} h={plan.h}>
      <Box className="px-label" x={0} y={0} w={plan.w} h={plan.h}><canvas ref={ref} width={plan.w} height={plan.h} className="px-canvas" aria-hidden /></Box>
      {plan.cells.map((c) => {
        const { name } = getUnitDef(c.id);
        const can = canCarry(save, c.id);
        return (
          <Tap
            key={c.id} className="nine-hero" x={c.x} y={c.y} w={c.w} h={c.h} label={can ? name : `${name}: ${save.seals.before.includes(c.id) ? "has carried it" : "not yours yet"}`} disabled={!can}
            onTap={() => {
              playSfx("uiSelect");
              setPicked(c.id);
              setStep(1);
            }}
          >{null}</Tap>
        );
      })}
      <Tap className="nine-give" x={b.x} y={b.y} w={b.w} h={b.h} label={LAMP_SAYS[step]} disabled={!step} onTap={press}>{null}</Tap>
    </Box>
  );
}
