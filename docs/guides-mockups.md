# New-player guides — look mockups

Three looks were mocked for Grubbins' guide cards (harness: the real game on a
brand-new save inside a phone frame, with a clickable walk through the whole
journey). **Look 2, Spotlight, was chosen and built**: `src/components/guide/`
and the "New-player guides" block in `src/styles.css`. The pacing, wording,
gifts and rules that came out of the same mockup rounds are in NOTES §12 and
`src/meta/guides.ts`; this file only keeps the two looks that were not picked.

## The looks

| # | Name | What it was |
|---|------|-------------|
| 1 | Grubbins' Note | The parchment note and bouncing arrow from the earlier hub mockup (`docs/hub-place-mockups.md`). Nothing dims: the game stays fully visible and a dashed gold outline marks the spot. The arrow points at every control, not only the chest. |
| **2** | **Spotlight (CHOSEN)** | In a guide the screen dims and only the control being explained stays lit, inside a glowing ring. A dark wood card with Grubbins in a medal. Introductions on Home never dim. |
| 3 | Lantern Strip | The quietest: a slim strip docked above the tab bar and a breathing outline on the control, with a small "tap" tag. No Grubbins, no dimming. |

All three shared the card behaviour that shipped: the card sits above the tab
bar and hops out of the way when it would cover the control; step dots; a
"TRY IT" label on steps the player does themselves.

## Look 1 — Grubbins' Note (not built)

```css
.l1.card { padding: 8px 12px 8px 9px; background: linear-gradient(180deg, #f3ead6, #dccfae); color: var(--ink); border-radius: 10px; border: 2px solid #8a6f3e; box-shadow: 0 8px 18px rgba(0,0,0,.6); font-size: 13px; line-height: 1.32; }
.l1 .top { display: flex; gap: 9px; align-items: center; }
.l1 .foot { margin-top: 6px; padding-top: 6px; border-top: 1px solid rgba(90,66,30,.35); color: #6b5226; }
.l1 .next { background: #3a2a18; color: #f6e7bd; border: 1px solid #1a140d; border-radius: 7px; padding: 4px 14px; font-family: var(--display); font-weight: 700; font-size: 14px; }
.l1 .try { color: #8a4b12; }
.ring1 { position: absolute; border-radius: 12px; border: 2px dashed rgba(245,179,1,.85); box-shadow: 0 0 14px rgba(245,179,1,.35); }
```

Card markup: Grubbins' face (34px) beside the text, then the foot row (dots,
spacer, Next or TRY IT).

## Look 3 — Lantern Strip (not built)

```css
.l3.card { left: 0; right: 0; padding: 9px 12px 9px 14px; background: rgba(10,8,6,.93); color: var(--parchment); border-top: 2px solid var(--gold-soft); border-bottom: 1px solid #3a2f24; font-size: 12.8px; line-height: 1.34; }
.l3 .txt b { color: var(--gold); }
.l3 .foot { margin-top: 6px; color: var(--gold-soft); }
.l3 .next { background: none; border: 0; color: var(--gold); font-family: var(--display); font-weight: 700; font-size: 16px; padding: 0 2px; }
.l3 .try { color: var(--gold); }
.ring3 { position: absolute; border-radius: 10px; outline: 2px solid var(--gold); outline-offset: 0; animation: breathe 1.3s ease-in-out infinite; }
@keyframes breathe { 0%,100% { outline-offset: 0; opacity: 1; } 50% { outline-offset: 5px; opacity: .55; } }
.tag3 { position: absolute; background: var(--gold); color: #1a140d; font-family: var(--display); font-weight: 700; font-size: 12px; padding: 0 7px; border-radius: 999px; white-space: nowrap; }
```

The strip is full width with no face; the "tap" tag floats just above the
ringed control on try-it steps and on introductions.

## What changed between the mockup and the build

- **No Skip.** Every look had a Skip button in the first rounds; it was removed
  for all guides, and the build adds a safety valve instead (a try-it step whose
  control is missing becomes a Next button).
- **First launch is locked** to the ringed control until the first battle starts.
- **The chest arrow** is on every reward chest for every player; only the very
  first chest also gets the ring and the "Tap the chest" card.
- Found while building against the real screens rather than the harness:
  - The Bag opens on Weapons, so the Gear guide turns to the first tab that
    holds a piece (the free shop piece is often a trinket or armor).
  - A quest chest's panel is on screen before its loot is, so a step waits for
    its real control and only settles for a fallback when the wait runs out.
  - The unit-details guide only plays on a unit the player owns: the same panel
    shows Compendium creatures, which have no gear slots.

## Lesson

The harness walked every card with scripted taps, which hid timing: the real
game animates between most steps (a lid swinging, a page turning, a sheet
closing). Each guide had to be walked in the real game on a new save before it
could be called working.
