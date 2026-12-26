// The one-time "running slowly?" offer. Watches frame times wherever the
// player is (meta/perfWatch) while graphics are on High and the offer has
// never been answered; if the device struggles, it asks — on the hub only,
// never over a battle or a guide — whether to switch to Low graphics.
// Either answer, or picking a Graphics level in Settings, settles it for good.
import { useEffect, useState } from "react";
import { createPerfWatch } from "@/meta/perfWatch";
import { getSettings, subscribeSettings, updateSettings } from "@/state/settings";
import { playSfx } from "@/audio/sfx";
import { KeepOffer } from "@/components/keep/KeepOffer";
import { usePixelArt } from "@/hooks/usePixelArt";

const owed = () => {
  const s = getSettings();
  return s.graphics === "high" && !s.lowGfxOffered;
};

export function PerfOffer({ show }: { show: boolean }) {
  const [watching, setWatching] = useState(owed);
  const [slow, setSlow] = useState(false);

  // Settled elsewhere (the Settings panel): stop watching and put it away.
  useEffect(
    () =>
      subscribeSettings(() => {
        if (!owed()) {
          setWatching(false);
          setSlow(false);
        }
      }),
    []
  );

  useEffect(() => {
    if (!watching || slow) return;
    const watch = createPerfWatch();
    let raf = 0;
    let last = 0;
    const loop = (now: number) => {
      const verdict = last ? watch.sample(now - last) : null;
      last = now;
      if (verdict === "slow") return setSlow(true);
      if (verdict === "done") return setWatching(false);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [watching, slow]);

  const pixel = usePixelArt();
  if (!slow || !show) return null;
  const answer = (low: boolean) => {
    playSfx("uiSelect");
    updateSettings(low ? { graphics: "low", lowGfxOffered: true } : { lowGfxOffered: true });
  };
  if (pixel) return <KeepOffer onAnswer={answer} />;
  return (
    <div className="perf-offer" role="dialog" aria-label="Graphics suggestion">
      <p className="perf-offer-text">
        The game seems to be running slowly on this device. <b>Low graphics</b> is
        smoother. You can change it any time in Settings.
      </p>
      <div className="perf-offer-row">
        <button type="button" className="perf-offer-no" onClick={() => answer(false)}>
          Keep High
        </button>
        <button type="button" className="guide-next" onClick={() => answer(true)}>
          Switch to Low
        </button>
      </div>
    </div>
  );
}
