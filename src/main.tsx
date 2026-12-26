import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { arenaShape } from "./components/battle/fit";
import { mouse } from "./components/battle/parts";
import { planArt, type ArtList } from "./boot/plan";
import { preloadStances } from "./assets/imageSprites";
import { DECKABLE_UNIT_IDS } from "./data/units";
import { getSettings } from "./state/settings";
import "./styles.css";

/** What this window needs out of all the pictures. */
export const myArt = (list: ArtList) => planArt(list, arenaShape(innerWidth, innerHeight, devicePixelRatio || 1, mouse()), innerWidth < 700);

export { drawn } from "./boot/drawn";

/** Puts the game on the page (called by boot/boot.ts, behind the loading screen). */
export function start(): void {
  // The Collection's units, before anybody opens it.
  if (getSettings().pixelArt) preloadStances(DECKABLE_UNIT_IDS);
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );
}
