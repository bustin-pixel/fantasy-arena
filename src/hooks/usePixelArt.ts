import { useEffect, useState } from "react";
import { getSettings, subscribeSettings } from "@/state/settings";

/** The Pixel sprites setting, live: which of its two looks a screen wears. */
export function usePixelArt(): boolean {
  const [on, setOn] = useState(() => getSettings().pixelArt);
  useEffect(() => subscribeSettings((s) => setOn(s.pixelArt)), []);
  return on;
}
