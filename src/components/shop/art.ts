// ============================================================================
// The Counter's pictures. A phone needs the five in BASE; the built-out room is
// only fetched by a window that shows more than a phone does.
// ============================================================================

import { pictures, usePictures } from "@/components/pixel/pictures";

const DIR = "/sprites/shop/counter/";
const BASE = ["room", "grubbins", "flip", "flames", "goods"] as const;
const WIDE = ["wide", "wide_flames"] as const;
export type ShopArt = Record<(typeof BASE)[number], HTMLImageElement>;
export type WideArt = Record<(typeof WIDE)[number], HTMLImageElement>;

const base = pictures(DIR, BASE);
const wide = pictures(DIR, WIDE);

/** The art, or null until it is here. The shop works without it: the names,
 *  prices and buttons are drawn, only the pictures are missing. */
export const useShopArt = (): ShopArt | null => usePictures(base);
/** The built-out room, once a window has needed it. */
export const useWideArt = (needed: boolean): WideArt | null => usePictures(wide, needed);
