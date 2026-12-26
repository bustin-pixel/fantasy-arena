// ============================================================================
// Where the guide's ring and card sit — DOM measuring shared by GuideLayer and
// DelveGuide. Everything is in viewport pixels (the layer is position: fixed).
// ============================================================================

export interface Box {
  l: number;
  t: number;
  w: number;
  h: number;
}

/** querySelectorAll that never throws: a selector this browser cannot parse
 *  (`:has()` on an old one) just matches nothing, and the step falls back. */
export function findAll(selector: string): HTMLElement[] {
  try {
    return [...document.querySelectorAll<HTMLElement>(selector)].filter(
      (el) => !el.closest(".guide-layer")
    );
  } catch {
    return [];
  }
}

const onScreen = (el: Element) => el.getClientRects().length > 0;

/** Every match that is actually laid out (not display:none / detached). */
export function findVisible(selector: string): HTMLElement[] {
  return findAll(selector).filter(onScreen);
}

export const isPresent = (selector: string) => findVisible(selector).length > 0;

/** The elements a step rings: the first match, or every match for `all`;
 *  the fallback selector when the main one matches nothing. */
export function anchorEls(step: {
  anchor?: string;
  fallback?: string;
  all?: boolean;
}): HTMLElement[] {
  if (!step.anchor) return [];
  let els = findVisible(step.anchor);
  if (els.length === 0 && step.fallback) els = findVisible(step.fallback);
  return step.all ? els : els.slice(0, 1);
}

/** The box around `els`, padded, kept inside the window. Null when there is
 *  nothing to ring. */
export function boxAround(els: readonly Element[], pad = 6): Box | null {
  if (els.length === 0) return null;
  let l = Infinity;
  let t = Infinity;
  let r = -Infinity;
  let b = -Infinity;
  for (const el of els) {
    const c = el.getBoundingClientRect();
    l = Math.min(l, c.left);
    t = Math.min(t, c.top);
    r = Math.max(r, c.right);
    b = Math.max(b, c.bottom);
  }
  const W = window.innerWidth;
  const H = window.innerHeight;
  l = Math.max(3, l - pad);
  t = Math.max(3, t - pad);
  r = Math.min(W - 3, r + pad);
  b = Math.min(H - 3, b + pad);
  if (r - l < 8 || b - t < 8) return null;
  return { l, t, w: r - l, h: b - t };
}

export function place(el: HTMLElement | null, box: Box): void {
  if (!el) return;
  el.style.left = `${box.l}px`;
  el.style.top = `${box.t}px`;
  el.style.width = `${box.w}px`;
  el.style.height = `${box.h}px`;
}

/** Room left under the card for the tab bar / the battle's card tray. */
const FOOT = 50;
/** The pixel tab bar grows with the window. */
const footRoom = (): number =>
  Math.max(FOOT, document.querySelector<HTMLElement>(".pager-nav")?.offsetHeight ?? 0);
const GAP = 12;
/** Clear space kept between the card and the control it explains. */
const CLEAR = 44;
/** Never slide the card up under the top bar. */
const HEAD = 56;

/** The card's top edge: above the tab bar by default; it hops out of the way
 *  when it would cover the ringed control. `pos: "top"` pins it to the top
 *  (the floor-cleared card, so the rewards and both buttons stay visible). */
export function cardTop(
  cardHeight: number,
  box: Box | null,
  pos?: "top"
): number {
  const H = window.innerHeight;
  if (pos === "top") return 4;
  const rest = H - footRoom() - GAP - cardHeight;
  // Nearly the whole window is ringed: there is nowhere to hop to.
  if (box && box.h > H * 0.8) return Math.max(4, rest);
  if (!box || box.t + box.h + CLEAR <= rest) return Math.max(4, rest);
  const above = box.t - cardHeight - CLEAR;
  if (above > HEAD) {
    // Low on the screen: sit just above it. Otherwise as low as still clears.
    return box.t > H / 2 ? Math.max(HEAD, above) : Math.min(above, rest);
  }
  return Math.max(4, Math.min(box.t + box.h + CLEAR, H - cardHeight - 6));
}

/** Position the card: centred, at `cardTop`. The pixel card brings its own
 *  width; the wood one is never wider than a phone. */
export function placeCard(
  card: HTMLElement | null,
  box: Box | null,
  pos?: "top"
): void {
  if (!card) return;
  const W = window.innerWidth;
  let width = card.offsetWidth;
  if (!card.classList.contains("guide-keep")) {
    width = Math.min(W - 24, 440);
    card.style.width = `${width}px`;
  }
  card.style.left = `${Math.round((W - width) / 2)}px`;
  card.style.top = `${Math.round(cardTop(card.offsetHeight || 70, box, pos))}px`;
}

/** Home with nothing open on top of it: the Home tab is the active page and
 *  one of the Gatehouse's own tap targets is the topmost thing at its centre
 *  (any sheet, the atlas, a ceremony or a battle would cover it). */
export function homePlain(): boolean {
  if (!document.querySelector(".pager-tab:nth-child(2).active")) return false;
  if (document.querySelector(".screen.battle")) return false;
  const hit =
    document.querySelector(".gatehouse-hit.quests") ??
    document.querySelector(".gatehouse-hit.gate");
  if (!hit) return false;
  const r = hit.getBoundingClientRect();
  const top = document
    .elementsFromPoint(r.left + r.width / 2, r.top + r.height / 2)
    .find((el) => !el.closest(".guide-layer"));
  return !!top && (top === hit || hit.contains(top));
}
