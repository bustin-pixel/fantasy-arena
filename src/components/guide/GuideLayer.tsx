// ============================================================================
// GuideLayer — draws the new-player guides over the menus.
//
// Mounted once in App (beside DevPanel) so it survives the shell / battle /
// shop / forge view swaps, and portalled to <body> above every sheet. It
// lives outside the screens on purpose: no screen reports what it has open,
// so the layer WATCHES the page instead — a guide starts when its `root`
// selector appears, and a step rings whatever its `anchor` selector matches.
//
// What to show is decided by meta/guides (pure, tested). This file only:
//   · polls the page (TICK_MS) to start a guide, notice a try-it step's next
//     control, and show / put away a Home introduction;
//   · measures the ringed control every frame and positions the ring, the
//     dim, the tap-blockers and the card around it;
//   · turns taps into guideStep() events.
//
// Two behaviours:
//   · A GUIDE dims and blocks. Only the ringed control of a try-it step takes
//     taps (four blockers sit around the hole, so the tap is the player's own
//     real tap). No Skip; Escape is swallowed so the sheet underneath cannot
//     close and strand the guide.
//   · An INTRODUCTION (Home) never dims or blocks. Any tap puts it away and
//     still lands; it comes back the next time Home is showing with nothing
//     over it, until the player opens the place it points at.
// ============================================================================

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { createPortal } from "react-dom";
import { useGameState } from "@/state/GameStateContext";
import {
  FORGE_GIFT_LINES,
  GUIDE_BY_ID,
  guideStep,
  MAX_SEEK,
  nextGuide,
  nextIntro,
  PLACES,
  speakerOf,
  startGuide,
  type GuideDef,
  type GuideEvent,
  type GuideRun,
  type GuideStep,
  type IntroDef,
} from "@/meta/guides";
import { usePicture } from "@/components/keep/art";
import { GuideCard } from "./GuideCard";
import { GuideFrame } from "./KeepCard";
import {
  anchorEls,
  boxAround,
  findAll,
  findVisible,
  homePlain,
  isPresent,
  place,
  placeCard,
  type Box,
} from "./layout";

const TICK_MS = 100;
/** Home must sit plain this long before an introduction appears (lets a
 *  page swipe or a closing sheet settle). */
const INTRO_SETTLE_MS = 700;
/** How long a Next / Got it card is up before a tap anywhere moves it on. */
const TAP_ON_AFTER_MS = 350;

export function GuideLayer() {
  const { save, markGuidesSeen, grantWelcomeQuest, grantForgeGift } =
    useGameState();
  const saveRef = useRef(save);
  saveRef.current = save;
  // The speakers' portraits, here before the first card is.
  usePicture("guides");

  // The guide being walked (a ref for the timers, state for the render).
  const runRef = useRef<GuideRun | null>(null);
  const [run, setRunState] = useState<GuideRun | null>(null);
  // A step's `pre` click is settling: block taps, show nothing yet.
  const [held, setHeld] = useState(false);
  // The current step's control is on screen (decides ring vs. plain card).
  const [anchored, setAnchored] = useState(false);
  const anchoredRef = useRef(false);
  // The introduction card on Home, when one is up.
  const [intro, setIntroState] = useState<IntroDef | null>(null);
  const introRef = useRef<IntroDef | null>(null);

  const holdUntil = useRef(0);
  const waitSince = useRef(0);
  const scrolled = useRef(false);
  /** Clicks a step's `seek` still has. */
  const seeks = useRef(0);
  /** A click the layer made itself (a step's `pre`) — not the player's tap. */
  const selfClick = useRef(false);
  /** The guide about to start, and since when its root has been on screen. */
  const candidate = useRef<{ id: string; since: number } | null>(null);
  /** Places a guide already finished in this visit (one guide per visit). */
  const blocked = useRef(new Set<string>());
  /** The guide that finished most recently, until another starts: a guide
   *  that `follows` it may run straight on, even in a blocked place. */
  const lastDone = useRef<string | null>(null);
  const introMem = useRef({
    id: null as string | null,
    away: false,
    sawBusy: false,
    plainSince: 0,
  });

  /** The ringed control's box as last measured (null = nothing ringed). */
  const boxRef = useRef<Box | null>(null);
  /** What the last frame placed, so an unchanged frame writes nothing. */
  const placedKey = useRef("");
  const holeRef = useRef<HTMLDivElement>(null);
  const ringRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const blockRefs = useRef<(HTMLDivElement | null)[]>([]);

  const setRun = (r: GuideRun | null) => {
    runRef.current = r;
    setRunState(r);
  };
  const setIntro = (i: IntroDef | null) => {
    if (introRef.current === i) return;
    introRef.current = i;
    setIntroState(i);
  };

  /** Click a control for the player. False when it isn't there, or is off. */
  const press = (selector: string): boolean => {
    const el = findAll(selector)[0];
    if (!el || (el instanceof HTMLButtonElement && el.disabled)) return false;
    selfClick.current = true;
    try {
      el.click();
    } finally {
      selfClick.current = false;
    }
    return true;
  };
  /** One more page towards what the step talks about, unless it is here. */
  const seek = (step: GuideStep): boolean => {
    if (!step.seek || !step.anchor || seeks.current <= 0) return false;
    if (isPresent(step.anchor)) return false;
    seeks.current--;
    return press(step.seek);
  };

  /** A step comes up: do its `pre` clicks, then hold the card while the
   *  screen settles. */
  const enterStep = (r: GuideRun) => {
    const step = r.steps[r.index];
    let clicked = false;
    for (const sel of step.pre ?? []) if (press(sel)) clicked = true;
    seeks.current = MAX_SEEK;
    if (seek(step)) clicked = true;
    holdUntil.current = clicked ? performance.now() + (step.settle ?? 300) : 0;
    setHeld(clicked);
    scrolled.current = false;
    // Assume the control is there; the first measure corrects it in the same
    // frame, so a try-it step never flashes a Next button.
    anchoredRef.current = !!step.anchor;
    setAnchored(!!step.anchor);
  };

  const apply = useCallback(
    (event: GuideEvent) => {
      const cur = runRef.current;
      if (!cur) return;
      const out = guideStep(cur, event);
      if ("done" in out) {
        if (out.done === "finished") {
          markGuidesSeen([cur.id]);
          blocked.current.add(GUIDE_BY_ID[cur.id].place);
          lastDone.current = cur.id;
        }
        setRun(null);
        return;
      }
      if (out.run === cur) return;
      setRun(out.run);
      if (out.run.phase === "wait") waitSince.current = performance.now();
      else if (out.run.index !== cur.index) enterStep(out.run);
    },
    [markGuidesSeen]
  );

  /** Start `def`: hand over its gift first (the steps depend on it), then
   *  walk. Returning early after a gift lets the save update; the next tick
   *  comes straight back here. */
  const begin = (def: GuideDef) => {
    const s = saveRef.current;
    if (def.gift === "quest" && s.guides.gifts.quest) {
      grantWelcomeQuest();
      return;
    }
    if (def.gift === "forge" && s.guides.gifts.forge) {
      // The roll happens here, outside the save fold (which must stay pure).
      const pick = Math.floor(Math.random() * FORGE_GIFT_LINES.length);
      grantForgeGift(FORGE_GIFT_LINES[pick]);
      return;
    }
    candidate.current = null;
    lastDone.current = null;
    const out = startGuide(def, s);
    // Walking in uses up the place's introduction, card up or not.
    const ids = def.intro ? [def.intro] : [];
    if ("done" in out) {
      markGuidesSeen([...ids, def.id]);
      return;
    }
    if (ids.length > 0) markGuidesSeen(ids);
    setRun(out.run);
    enterStep(out.run);
  };

  const tick = () => {
    const now = performance.now();
    const s = saveRef.current;

    // One guide per visit: a place frees up once the player has left it.
    for (const p of [...blocked.current]) {
      if (!isPresent(PLACES[p])) blocked.current.delete(p);
    }

    const cur = runRef.current;
    if (cur) {
      setIntro(null);
      // The place closed under the guide (a reload, a dev reset): drop it
      // unseen, so it plays again on the next visit.
      if (findAll(GUIDE_BY_ID[cur.id].root).length === 0) {
        apply({ kind: "lost" });
        return;
      }
      if (holdUntil.current && now >= holdUntil.current) {
        const at = cur.steps[cur.index];
        if (seek(at)) {
          holdUntil.current = now + (at.settle ?? 300);
        } else {
          holdUntil.current = 0;
          setHeld(false);
        }
      }
      if (cur.phase === "wait") {
        const step = cur.steps[cur.index];
        const next = cur.steps[cur.index + 1];
        const since = now - waitSince.current;
        const sign = next?.arrive ?? next?.anchor;
        // The next step has arrived once ITS control is up. Its fallback
        // only counts when the wait runs out: the fallback is often already
        // on screen (the chest's panel while the lid is still swinging), and
        // moving on early would point at something not there yet.
        const timedOut = since >= (step.wait ?? 2500);
        if (
          next &&
          since >= (next.settle ?? 350) &&
          sign &&
          findVisible(sign).length > 0
        ) {
          apply({ kind: "arrived" });
        } else if (timedOut && next && anchorEls(next).length > 0) {
          apply({ kind: "arrived" });
        } else if (timedOut) {
          apply({
            kind: "timeout",
            anchorPresent: anchorEls(step).length > 0,
          });
        }
      }
      return;
    }

    const def = nextGuide(s, isPresent, blocked.current, lastDone.current);
    if (def) {
      setIntro(null);
      const c = candidate.current;
      if (!c || c.id !== def.id) {
        candidate.current = { id: def.id, since: now };
        return;
      }
      if (now - c.since < (def.settle ?? 500)) return;
      // First launch waits for a plain Home (not a sheet the player opened).
      if (def.firstLaunch && !homePlain()) return;
      begin(def);
      return;
    }
    candidate.current = null;

    // ---- the Home introduction ------------------------------------------
    const next = nextIntro(s);
    const mem = introMem.current;
    if (!next) {
      mem.id = null;
      setIntro(null);
      return;
    }
    if (mem.id !== next.id) {
      mem.id = next.id;
      mem.away = false;
      mem.sawBusy = false;
      mem.plainSince = 0;
    }
    if (!homePlain()) {
      // Dropped at once when anything covers Home or the view leaves it.
      mem.plainSince = 0;
      if (mem.away) mem.sawBusy = true;
      setIntro(null);
      return;
    }
    if (!mem.plainSince) mem.plainSince = now;
    // Put away, then Home was left and is plain again: bring it back.
    if (mem.away && mem.sawBusy) {
      mem.away = false;
      mem.sawBusy = false;
    }
    setIntro(
      !mem.away && now - mem.plainSince >= INTRO_SETTLE_MS ? next : null
    );
  };
  const tickRef = useRef(tick);
  tickRef.current = tick;

  useEffect(() => {
    const id = window.setInterval(() => tickRef.current(), TICK_MS);
    return () => window.clearInterval(id);
  }, []);

  // ---- taps and keys -------------------------------------------------------
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      const target = e.target instanceof Element ? e.target : null;
      if (!target || target.closest(".guide-layer") || selfClick.current) return;
      const cur = runRef.current;
      if (cur) {
        // Only a try-it step lets a tap through, and only through its hole.
        // Count it when it landed on the ringed control (by element, or by
        // position for a tap in the ring's padding) — not a click on
        // something drawn above the layer, like the dev panel.
        const step = cur.steps[cur.index];
        if (cur.phase !== "show" || !step.tap) return;
        const box = boxRef.current;
        const inBox =
          box != null &&
          e.clientX >= box.l &&
          e.clientX <= box.l + box.w &&
          e.clientY >= box.t &&
          e.clientY <= box.t + box.h;
        if (inBox || anchorEls(step).some((el) => el.contains(target))) {
          apply({ kind: "tapped" });
        }
        return;
      }
      // Arena / Endless have no guide: tapping the banner is "opening" it.
      const next = nextIntro(saveRef.current);
      if (next && !next.guide && findAll(next.anchor).some((el) => el.contains(target))) {
        markGuidesSeen([next.id]);
      }
    };
    // Any tap puts an introduction away. The layer never takes the tap, so
    // it still does whatever it normally would (the card swallows its own).
    const onDown = () => {
      if (!introRef.current) return;
      introMem.current.away = true;
      introMem.current.sawBusy = false;
      setIntro(null);
    };
    // No way out of a guide: Escape must not close the sheet under it.
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || !runRef.current) return;
      e.stopImmediatePropagation();
      e.preventDefault();
    };
    window.addEventListener("click", onClick, true);
    window.addEventListener("pointerdown", onDown, true);
    window.addEventListener("keydown", onKey, true);
    return () => {
      window.removeEventListener("click", onClick, true);
      window.removeEventListener("pointerdown", onDown, true);
      window.removeEventListener("keydown", onKey, true);
    };
  }, [apply, markGuidesSeen]);

  // While a guide is up the page pager must not be swiped away from under it
  // (styles.css stops the touch scroll; AppShell's mouse drag checks this).
  const guiding = run != null;
  useEffect(() => {
    document.body.classList.toggle("guide-on", guiding);
    return () => document.body.classList.remove("guide-on");
  }, [guiding]);

  // ---- measuring -----------------------------------------------------------
  const step = run ? run.steps[run.index] : null;
  const showing = run != null && run.phase === "show" && !held;

  const measure = () => {
    let box: Box | null = null;
    if (showing && step) {
      const els = anchorEls(step);
      // Bring a control below the fold into view once (the Forge's racks).
      if (els[0] && !scrolled.current) {
        scrolled.current = true;
        const r = els[0].getBoundingClientRect();
        if (r.top < 60 || r.bottom > window.innerHeight - 60) {
          els[0].scrollIntoView({ block: "center" });
        }
      }
      box = boxAround(els);
    } else if (intro) {
      box = boxAround(anchorEls({ anchor: intro.anchor }));
    } else {
      boxRef.current = null;
      return;
    }
    boxRef.current = box;
    // Nothing moved since the last frame: leave the page alone. (Writing the
    // same positions again every frame still costs a phone a layout pass.)
    const key = box
      ? `${box.l},${box.t},${box.w},${box.h},${window.innerWidth},${window.innerHeight}`
      : "none";
    // The card's own height too: a late font can change it without a render.
    const cardH = cardRef.current?.offsetHeight ?? 0;
    if (`${key}|${cardH}` === placedKey.current) return;
    placedKey.current = `${key}|${cardH}`;
    if (!!box !== anchoredRef.current) {
      anchoredRef.current = !!box;
      setAnchored(!!box);
    }
    if (box) {
      place(holeRef.current, box);
      place(ringRef.current, box);
      const W = window.innerWidth;
      const H = window.innerHeight;
      const right = box.l + box.w;
      const bottom = box.t + box.h;
      const around: Box[] = [
        { l: 0, t: 0, w: W, h: box.t },
        { l: 0, t: bottom, w: W, h: Math.max(0, H - bottom) },
        { l: 0, t: box.t, w: box.l, h: box.h },
        { l: right, t: box.t, w: Math.max(0, W - right), h: box.h },
      ];
      around.forEach((b, i) => place(blockRefs.current[i], b));
    }
    placeCard(cardRef.current, box);
  };
  const measureRef = useRef(measure);
  measureRef.current = measure;

  // Once right after every render (so nothing is ever drawn unplaced), then
  // every frame: Home's tap targets move while the pager scrolls, sheets
  // slide in, the atlas pans.
  useLayoutEffect(() => {
    // A render may have changed the card or what is drawn: place it afresh.
    placedKey.current = "";
    measureRef.current();
  });
  const active = showing || intro != null;
  useEffect(() => {
    if (!active) return;
    let raf = 0;
    const loop = () => {
      measureRef.current();
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [active]);

  // A card with a Next / Got it button also moves on with a tap anywhere.
  // Not in its first moments, so the tap that brought it up (or a double
  // tap) cannot carry straight through it.
  const shownAt = useRef(0);
  useEffect(() => {
    if (showing) shownAt.current = performance.now();
  }, [showing, step]);
  const tapOn = () => {
    if (performance.now() - shownAt.current < TAP_ON_AFTER_MS) return;
    apply({ kind: "next" });
  };

  /** A tap on a locked-out part of the screen: the ring answers with a quick
   *  pulse, so the player sees where to tap instead of nothing happening. */
  const nudge = () => {
    ringRef.current?.animate?.(
      [
        { transform: "scale(1)" },
        { transform: "scale(1.14)" },
        { transform: "scale(1)" },
      ],
      { duration: 320, easing: "ease-out" }
    );
  };

  if (run && step) {
    // The player's own tap goes through the hole only when there is a
    // control to tap; a try-it step whose control is missing becomes a
    // plain Next step, so a guide can never trap the player.
    const live = showing && step.tap === true && anchored;
    const last = run.index === run.steps.length - 1;
    return createPortal(
      <GuideFrame kind="guide">
        {showing && anchored && <div className="guide-hole" ref={holeRef} />}
        {showing && !anchored && !step.anyTap && <div className="guide-veil" />}
        {live ? (
          [0, 1, 2, 3].map((i) => (
            <div
              key={i}
              className="guide-block"
              ref={(el) => {
                blockRefs.current[i] = el;
              }}
              onClick={nudge}
            />
          ))
        ) : (
          <div
            className="guide-block full"
            onClick={
              !showing ? undefined : step.anyTap ? () => apply({ kind: "next" }) : tapOn
            }
          />
        )}
        {showing && anchored && <div className="guide-ring" ref={ringRef} />}
        {showing && (
          <GuideCard
            cardRef={cardRef}
            speaker={speakerOf(run.id)}
            text={step.text}
            steps={run.steps.length}
            index={run.index}
            action={
              live ? "try" : step.anyTap ? undefined : last ? "done" : "next"
            }
            onNext={() => apply({ kind: "next" })}
            onTap={live ? undefined : tapOn}
            passive={step.anyTap}
          />
        )}
      </GuideFrame>,
      document.body
    );
  }

  if (intro) {
    return createPortal(
      <GuideFrame kind="intro">
        {anchored && <div className="guide-ring" ref={ringRef} />}
        <GuideCard cardRef={cardRef} speaker={speakerOf(intro.id)} text={intro.text(save)} />
      </GuideFrame>,
      document.body
    );
  }

  return null;
}
