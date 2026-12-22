// Which build this is, for the last line of the Settings panel: after a
// deploy, it tells a player (or us, on a phone) whether they have the new one.
// vite.config.ts fills __BUILD_INFO__ in at build time.

declare const __BUILD_INFO__: { commit: string; date: string } | undefined;

const info = typeof __BUILD_INFO__ !== "undefined" ? __BUILD_INFO__ : undefined;

/** e.g. "build 37861aa · 22 Dec 2026"; empty when the build didn't say. */
export const BUILD_LABEL: string = info
  ? [info.commit && `build ${info.commit}`, info.date].filter(Boolean).join(" · ")
  : "";
