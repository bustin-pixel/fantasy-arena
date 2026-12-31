import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { arenaShape } from "./components/battle/fit";
import { mouse } from "./components/battle/parts";
import { planArt, type ArtList } from "./boot/plan";
import { preloadEverybody, preloadStances } from "./assets/imageSprites";
import { wear, wornBody } from "./assets/wardrobe";
import { DECKABLE_UNIT_IDS } from "./data/units";
import { loadSave } from "./state/persistence";
import { trialQualities } from "./state/trial";
import "./styles.css";

/** What this window needs out of all the pictures. */
export const myArt = (list: ArtList) => planArt(list, arenaShape(innerWidth, innerHeight, devicePixelRatio || 1, mouse()), innerWidth < 700);

export { drawn } from "./boot/drawn";
/** Once the hub is up: one picture of every monster too, before any is met. */
export { preloadEverybody };

/** Puts the game on the page (called by boot/boot.ts, behind the loading screen). */
export function start(): void {
  wear({ ...loadSave().unitQuality, ...trialQualities });
  // The Collection's units, before anybody opens it.
  preloadStances(DECKABLE_UNIT_IDS.map(wornBody));
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );
}
