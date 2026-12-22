# Hub as a place — design mockups

The Home screen as a place rather than a menu. Three variants were mocked up
in a 360×720 phone frame, from lightest touch to biggest change. The units
were the game's real sprites (drawn by `renderPortrait`); the stall, forge,
notice board, banner, pit, campfire and war table were quick stand-in art.
A five-step **Player progress** stepper above the phones showed a new
player's first hour: the hub starts almost empty and each feature appears
when it first matters.

| Variant | What it did | Outcome |
|---|---|---|
| **1 — Lit Menu** | today's menu kept, but the mode cards become iron-bound plaques lit by the torches, fog drifts behind the bars, the warband stands at the gate, and Shop / Quests / Forge are round buttons along the bottom | not built (spec below) |
| **2 — Gatehouse** | the same wall and gate, with no cards: every feature is an object. The gate (with a hanging sign) is Dungeons, a red banner is Arena, a notice board is Quests; Grubbins' stall and the forge stand on the floor; Endless is a violet pit in front of the gate | **built** |
| **3 — Camp at the Gate** | a real room in perspective: the gate at the far end, Endless and Arena as doors in the side walls, the warband around a campfire with the shop, forge, quest board and a war table (the Commander) | not built (spec below) |
| **Player progress stepper** | the "growing hub": five stages, each adding features with a NEW tag, a Grubbins tip with a bouncing arrow, and a "Next" goal strip | **deferred**, not rejected (spec below) |

The pick was **2 — Gatehouse**, with three changes from the user: **no
warband on the Home screen** (the unit sprites came out), the **Commander
stays a small level badge** on the Champion plate (they declined a Commander
object), and **realistic mist** (layered drifting fractal noise behind the
bars and across the floor, replacing flat fog ovals). It is built in PR #76
as:

- `src/components/gatehouse/GatehouseScene.tsx` — the back layer (wall,
  floor, gate with mist and eyes, the sign, the board, the banner) and the
  front layer (stall, forge, pit, a veil of mist, dust motes). Both live in
  AppShell's hall so they pan with the pager.
- `src/components/gatehouse/props.tsx` — the stand-in props (`Stall`,
  `Forge`, `QuestBoard`, `ArenaBanner`, `EndlessPit`, `Label`).
- `src/components/gatehouse/mist.ts` — the mist textures.
- `src/components/gatehouse/layout.ts` — the 360×720 scene, its
  `xMidYMax meet` mapping, and the tap boxes (`HIT`).
- `src/components/gatehouse/hot.ts` — which prop is lit while its tap
  target is hovered, pressed or focused.
- `src/screens/HomeScreen.tsx` — the invisible tap buttons over the art, the
  title, the plate and the sheets; `src/screens/useHomeStatus.ts` — what the
  scene shows. Spec: `src/components/gatehouse/__tests__/gatehouse.test.ts`.

## How the build differs from the mockup

- **Fully unlocked.** No stages, NEW tags, Grubbins tips, arrow, locked
  tabs or "Next" strip: the growing hub is a later, separate piece (below).
- **The art is in the hall; the taps are buttons.** The scene is drawn in
  AppShell's hall (`.hall` behind the vignette, `.hall-front` above it) and
  HomeScreen lays invisible buttons over it with the same mapping. Tap boxes
  were tuned in the browser: the Endless box widened to fit its label, and
  the gate box cut to 410 tall so it no longer overlaps Shop and Forge (the
  spec checks that no two boxes overlap).
- **Sign subtitle**: "Descend for gold & legends", or "Build a warband to
  play" when the active warband is empty (the gate and Arena then dim). The
  mockup's floor-progress subtitles belong to the growing hub.
- **Endless label**: "Clear floor 5" while locked (dimmed, chained), "Best:
  Wave N" once there is a best run.
- **Badges are live**: the Quests dot shows fresh notices or something to
  claim, the Shop dot a shelf not yet seen today, and the Forge label a count
  of stacks the smith can merge. The mockup's dots were static.
- **Mist**: the same tileable value noise, built once into blob URLs (two
  periods side by side in one 1024×256 image, so no seam drifts past) and
  moved by CSS transforms only.
- **Plate**: the compact Champion plate with the Commander level as a small
  crest (`GameIcon`), not the mockup's SVG crest.
- **Spacing**: the title sits 46px down so it clears the currency pills; the
  tap toast sits at 166px so it never covers the hint.

## Player progress — the growing hub (deferred)

Deferred by the user to its own piece, together with a scripted first battle.
The unlock order was my proposal and **is not decided**; existing saves would
start fully unlocked.

| Stage | What appears | Sign subtitle | "Next" strip |
|---|---|---|---|
| 1. First visit | only the gate, the four starter units and the Champion plate; Collection and Compendium tabs show a padlock | Descend for gold & legends | Enter the Depths |
| 2. After first win | the gold pill; the Collection tab unlocks | The Depths · floor 2 | Clear floor 2 — Grubbins opens his shop |
| 3. Floors 2–3 | Grubbins' Shop, the Forge and the Quest board | The Depths · floor 3 | Clear floor 4 — the Arena opens |
| 4. Floor 4 | the Arena banner, the Commander crest on the plate, the shard pill, the Compendium tab; the Endless pit appears dimmed and chained | The Depths · floor 5 | Clear floor 5 — the Endless pit unseals |
| 5. Floor 5+ | Endless unchained — everything open (what a returning player sees) | The Depths · floor 6 | The Depths, floor 6 |

How it behaved:

- An element tagged with stage *N* is hidden before *N*. At exactly *N* it
  pops in (scale 0.5 → 1 with an overshoot, 0.8s) and wears a red **NEW**
  tag; after that it is plain.
- A locked nav tab shows a padlock instead of its name; on the stage it
  unlocks it shows a red NEW dot and lighter text.
- "Dim until" desaturates a prop (`saturate(.3) brightness(.62)`) and fades
  the pit's beam; the chains are drawn only while it is dimmed.
- **Grubbins' tip**: a parchment card 54px above the tab bar with Grubbins'
  face, and a bouncing gold arrow over the thing to tap. Stage 1 (arrow on
  the sign): *"Your warband's ready, Champion. Tap the **gate** to head
  down."* Stage 2 (arrow on the Collection tab, card raised to 92px): *"Not
  bad! Open **Collection** to swap units and see what each one does."* No tip
  from stage 3 on.
- **"Next" strip**: a pill centred under the plate (top 117px in the
  Gatehouse), gold "NEXT" caps then the goal.

```css
.goal { position: absolute; left: 50%; transform: translateX(-50%); white-space: nowrap; font-size: 10.5px; color: #d8cdb6;
  background: rgba(8,6,4,.72); border: 1px solid #57432c; border-radius: 999px; padding: 3px 11px; }
.goal span { color: #f5b301; font-weight: 700; margin-right: 4px; text-transform: uppercase; letter-spacing: .05em; font-size: 9px; }

.tip { position: absolute; left: 14px; right: 14px; bottom: 54px; min-height: 42px; display: flex; align-items: center; gap: 9px;
  padding: 6px 12px 6px 8px; background: linear-gradient(180deg, #f3ead6, #dccfae); color: #1a140d; border-radius: 10px;
  border: 2px solid #8a6f3e; box-shadow: 0 8px 18px rgba(0,0,0,.6); font-size: 11.5px; line-height: 1.3; pointer-events: none; }
.tip b { font-family: "Grenze Gotisch", serif; font-size: 13px; }
.ptr { position: absolute; width: 28px; height: 30px; pointer-events: none; animation: ptr 0.9s ease-in-out infinite;
  filter: drop-shadow(0 0 6px rgba(245,179,1,.9)) drop-shadow(0 2px 2px rgba(0,0,0,.8)); }
@keyframes ptr { 0%,100% { transform: translateY(-7px); } 50% { transform: translateY(0); } }

@keyframes pop { 0% { opacity: 0; transform: scale(.5); } 100% { opacity: 1; transform: scale(1); } }
.fresh { transform-box: fill-box; transform-origin: 50% 100%; animation: pop .8s cubic-bezier(.2,1.5,.4,1) both; }
.dim { filter: saturate(.3) brightness(.62); }
```

The NEW tag on an SVG label was a red rounded rect (30×13, `#b3261e`) with
8px bold white "NEW", 8px above the label's top-right corner. The arrow and
Grubbins' face:

```html
<!-- arrow, point down -->
<svg viewBox="0 0 28 30" width="28" height="30"><path d="M14 29L2 12h7V1h10v11h7z" fill="#f5b301" stroke="#17100a" stroke-width="1.5" stroke-linejoin="round"/></svg>
<!-- Grubbins -->
<svg viewBox="-20 -24 40 40" width="30" height="30"><path d="M-12,-2 L-19,-11 L-9,2 Z M12,-2 L19,-11 L9,2 Z" fill="#6f9a3a"/><ellipse cx="0" cy="2" rx="12" ry="11" fill="#7dab44"/><rect x="-8" y="-21" width="16" height="12" rx="2" fill="#2a1830"/><rect x="-12" y="-10" width="24" height="3.5" rx="1.7" fill="#2a1830"/><rect x="-8" y="-14" width="16" height="3" fill="#f5b301"/><ellipse cx="-4.5" cy="0" rx="2.8" ry="3.2" fill="#ffe27a"/><ellipse cx="4.5" cy="0" rx="2.8" ry="3.2" fill="#ffe27a"/><circle cx="-4" cy=".5" r="1.2" fill="#1a140d"/><circle cx="5" cy=".5" r="1.2" fill="#1a140d"/><path d="M-5,8 Q0,11.5 5,8" stroke="#2d3f18" stroke-width="1.4" fill="none" stroke-linecap="round"/></svg>
```

## 1 — Lit Menu (not built)

From the mockup harness (`public/mockups/hub-place.html`, since deleted).
Today's Home layout, dressed up: brick wall with vines, the gate at 0.72
scale filling the top half, torches either side, the four warband sprites
standing at the gate (feet at y 570, x 105 / 155 / 205 / 255, 60px), and over
that the title, the Champion plate (276×50 at 42,98), a Commander row
(276×40 at 42,154), three stacked plaques from y 204 (Dungeons, Arena,
Endless — 58px tall, 8px apart), a "Warband ›" tag at y 576, and three round
buttons at y 608 (Shop at x 16, Quests at 154, Forge at 292). Dust motes rose
from both torches.

The plaques — dark wood with four brass rivets and a warm torch-lit glow on
both edges that breathes:

```css
.card { position: relative; display: flex; align-items: center; gap: 12px; width: 276px; height: 58px; padding: 0 14px 0 10px;
  text-align: left; border-radius: 12px; border: 2px solid #57432c;
  background: linear-gradient(180deg, #35271b 0%, #221810 55%, #160e08 100%);
  box-shadow: inset 0 1px 0 rgba(236,227,207,.16), inset 0 -3px 0 rgba(0,0,0,.4), 0 9px 16px rgba(0,0,0,.6), 0 2px 0 #0b0704; }
.card::before { content: ""; position: absolute; inset: 3px; border-radius: 8px; pointer-events: none;   /* rivets */
  background:
    radial-gradient(circle at 5px 5px, #cdb78f 0 1.5px, #5c4a30 1.6px 2.6px, transparent 2.8px),
    radial-gradient(circle at calc(100% - 5px) 5px, #cdb78f 0 1.5px, #5c4a30 1.6px 2.6px, transparent 2.8px),
    radial-gradient(circle at 5px calc(100% - 5px), #cdb78f 0 1.5px, #5c4a30 1.6px 2.6px, transparent 2.8px),
    radial-gradient(circle at calc(100% - 5px) calc(100% - 5px), #cdb78f 0 1.5px, #5c4a30 1.6px 2.6px, transparent 2.8px); }
.card::after { content: ""; position: absolute; inset: 0; border-radius: 10px; pointer-events: none;     /* torchlight */
  background: linear-gradient(90deg, rgba(255,160,80,.16), transparent 28%, transparent 72%, rgba(255,160,80,.16));
  animation: glowp 1.7s ease-in-out infinite; }
@keyframes glowp { 0%,100% { opacity: .9; } 50% { opacity: .55; } }
.card.dng { border-color: #f5b301; box-shadow: inset 0 1px 0 rgba(236,227,207,.16), inset 0 -3px 0 rgba(0,0,0,.4),
  0 0 22px rgba(245,179,1,.24), 0 9px 16px rgba(0,0,0,.6); }      /* Dungeons, the main action */
.card.end { border-color: #a855f7; }  .card.end b { color: #c4b5fd; }
.card.dim { filter: grayscale(.7) brightness(.7); border-color: #57432c; }
.card b { display: block; font-family: "Grenze Gotisch", serif; font-size: 19px; line-height: 20px; color: #f5b301; }
.card small { display: block; font-size: 11px; color: #9aa3ad; }

/* the round icon on each plaque */
.medal { flex: 0 0 auto; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center;
  background: radial-gradient(circle at 35% 30%, #3b2c1f, #120c07 75%); border: 2px solid #d9a441;
  box-shadow: inset 0 2px 4px rgba(0,0,0,.7), 0 2px 4px rgba(0,0,0,.6); }

/* Shop / Quests / Forge along the bottom; .dot = something new */
.fab { position: absolute; top: 608px; width: 52px; height: 52px; display: flex; flex-direction: column; align-items: center;
  justify-content: center; gap: 1px; border-radius: 16px; border: 2px solid #f5b301;
  background: linear-gradient(180deg, #2c2118, #191209);
  box-shadow: inset 0 1px 0 rgba(236,227,207,.08), 0 0 20px rgba(245,179,1,.2), 0 6px 16px rgba(0,0,0,.5); }
.fab em { font-style: normal; font-family: "Grenze Gotisch", serif; font-size: 9.5px; font-weight: 700; color: #f5b301; }
.fab .dot { position: absolute; top: -5px; right: -5px; width: 13px; height: 13px; border-radius: 50%; background: #f5b301; border: 2px solid #17100a; }

/* the Commander row and the "Warband ›" tag */
.cmd { position: absolute; left: 42px; top: 154px; width: 276px; height: 40px; display: flex; align-items: center; gap: 10px;
  padding: 0 12px; text-align: left; background: rgba(8,6,4,.62); border: 1px solid #57432c; border-radius: 12px; }
.wb-tag { position: absolute; left: 134px; width: 92px; top: 576px; height: 18px; text-align: center; font-family: "Grenze Gotisch", serif;
  font-weight: 700; font-size: 13px; line-height: 16px; color: #f5b301; background: #17100a; border: 1px solid #7a5c28; border-radius: 999px; }
```

Plaque icons were 24px SVGs — a skull (Dungeons), crossed swords (Arena) and
an infinity loop (Endless); the round buttons used a coin bag, a "!" and a
hammer. The game's `GameIcon` set covers all of these now.

## 3 — Camp at the Gate (not built)

From the same harness. One-point perspective, vanishing point at the gate:

- **Back wall**: small brick (the brick pattern at 0.42 scale) in the rect
  78,150 → 282,380, darkened 30%; the gate at `translate(180 380) scale(0.33)`
  on it, with the eyes; the "Dungeons" label at 180,268 (92 wide) on the gate.
- **Side walls**: the polygon below, mirrored for the right wall, with
  perspective brick courses. **Doors** cut into them: Endless on the left
  (violet glow, chains, two violet sparks, label at 42,232), Arena on the
  right (ember glow, crossed swords and two red pennants, label at 320,232).
- **Floor**: `78,380 282,380 360,480 360,720 0,720 0,480`, perspective
  flagstone lines, a warm campfire glow ellipse (180,590, 200×92) and fog
  along the back.
- **People and props**, back to front: archer and mage behind the fire (feet
  y 546, x 138 / 222, 46px, mage flipped); Shop stall at (50,556) and Forge
  at (310,556), both 0.8; the campfire at (180,584); knight and warrior in
  front (feet y 608, x 112 / 248, 68px, warrior flipped); a "Warband" label at
  180,603 that opened Collection; the quest board on a post at (48,626) 0.66;
  the War Table (the Commander) at (300,647) 0.72. Motes rose from the fire.

The stall, forge and board are the Gatehouse ones (`props.tsx`); the gate is
`GateArt` from `DungeonGate.tsx`. The pieces only this variant had:

```js
// gradients this variant added
// <radialGradient id="hm-warm" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff9a3c" stop-opacity=".5"/><stop offset=".5" stop-color="#ff7a28" stop-opacity=".14"/><stop offset="1" stop-color="#ff7a28" stop-opacity="0"/></radialGradient>
// <radialGradient id="hm-violet" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#d8b4fe"/><stop offset=".55" stop-color="#7e22ce"/><stop offset="1" stop-color="#1e0b33"/></radialGradient>
// <radialGradient id="hm-ember" cx=".5" cy=".62" r=".6"><stop offset="0" stop-color="#ffcf8a"/><stop offset=".5" stop-color="#b3331c"/><stop offset="1" stop-color="#1a0707"/></radialGradient>
// <linearGradient id="hm-floor3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#12161a"/><stop offset=".55" stop-color="#2b2a28"/><stop offset="1" stop-color="#17140f"/></linearGradient>
// <linearGradient id="hm-wall3" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#333b43"/><stop offset="1" stop-color="#191d22"/></linearGradient>
// <clipPath id="hm-f3clip"><polygon points="78,380 282,380 360,480 360,720 0,720 0,480"/></clipPath>

const lerp = (a, b, t) => a + (b - a) * t;

// left side wall with perspective brick courses; mirror with translate(360 0) scale(-1 1)
const wall3 = (() => {
  let s = `<polygon points="0,80 78,150 78,380 0,480" fill="url(#hm-wall3)"/><g stroke="#0e1114" stroke-width="1.6" opacity=".9">`;
  const N = 10;
  for (let i = 0; i <= N; i++) s += `<line x1="0" y1="${80 + i * 40}" x2="78" y2="${150 + i * 23}"/>`;
  for (let i = 0; i < N; i++) for (const x0 of [9, 27, 47, 65]) {
    const x = x0 + (i % 2 ? 8 : 0); if (x >= 78) continue; const t = x / 78;
    s += `<line x1="${x}" y1="${lerp(80 + i * 40, 150 + i * 23, t).toFixed(1)}" x2="${x}" y2="${lerp(80 + (i + 1) * 40, 150 + (i + 1) * 23, t).toFixed(1)}"/>`;
  }
  return s + `</g>`;
})();

// floor flagstones (inside clip-path hm-f3clip, stroke #0a0c0e 1.5, opacity .8)
const floorLines =
  Array.from({ length: 21 }, (_, i) => { const bx = -420 + i * 60; return `<line x1="${(180 + (bx - 180) * (95 / 435)).toFixed(1)}" y1="380" x2="${bx}" y2="720"/>`; }).join("") +
  [1, 2, 3, 4, 5, 6, 7].map((i) => { const y = (380 + 340 * Math.pow(i / 8, 1.7)).toFixed(1); return `<line x1="0" y1="${y}" x2="360" y2="${y}"/>`; }).join("");

// an arched door in the left wall; fill = "hm-violet" (Endless) or "hm-ember" (Arena, mirrored)
const door3 = (fill) => `
  <path d="M10,467 L10,296 Q10,250 36,246 Q62,243 62,288 L62,401 Z" fill="#4a525a" stroke="#1c2228" stroke-width="1.5"/>
  <path d="M17,458 L17,298 Q17,260 36,256 Q55,254 55,290 L55,409 Z" fill="#0a0612"/>
  <path class="pulse doorglow" d="M17,458 L17,298 Q17,260 36,256 Q55,254 55,290 L55,409 Z" fill="url(#${fill})"/>`;
// Endless door extras: chains at translate(36 356) rotate(-8) scale(.52 1.5) (the pit's chains),
// sparks at (30,400) and (42,380). Arena door extras: crossed swords at translate(324 300) scale(.42),
// pennants: <path d="M300,262 l-7,16 l7,-4 l7,4 z M348,268 l-6,15 l6,-4 l6,4 z" fill="#a82424" stroke="#f5b301" stroke-width=".8"/>

// origin = base of the fire. Uses the torch glow gradient and the flame / spark animations.
const campfire = `
  <ellipse cx="0" cy="3" rx="36" ry="9" fill="#000" opacity=".55"/>
  <circle class="glow" cx="0" cy="-18" r="74" fill="url(#hm-glow)"/>
  ${[-27, -16, -4, 8, 19, 28].map((x, i) => `<ellipse cx="${x}" cy="${i % 2 ? 4 : 2}" rx="6.5" ry="4" fill="#4a5158" stroke="#1c2228" stroke-width="1"/>`).join("")}
  <rect x="-21" y="-7" width="42" height="7" rx="3" fill="#4a2e1a" transform="rotate(13)"/><rect x="-21" y="-7" width="42" height="7" rx="3" fill="#5a3820" transform="rotate(-13)"/>
  <g transform="translate(-11 -1) scale(.62)"><g class="flame b"><path d="M0,-52 C14,-30 17,-20 0,2 C-17,-20 -14,-30 0,-52 Z" fill="#d9591b"/><path d="M0,-38 C10,-24 12,-16 0,0 C-12,-16 -10,-24 0,-38 Z" fill="#f4a015"/></g></g>
  <g transform="translate(12 -1) scale(.7)"><g class="flame"><path d="M0,-52 C14,-30 17,-20 0,2 C-17,-20 -14,-30 0,-52 Z" fill="#d9591b"/><path d="M0,-38 C10,-24 12,-16 0,0 C-12,-16 -10,-24 0,-38 Z" fill="#f4a015"/></g></g>
  <g class="flame"><path d="M0,-54 C14,-31 17,-20 0,2 C-17,-20 -14,-31 0,-54 Z" fill="#d9591b"/><path d="M0,-41 C10,-25 12,-16 0,0 C-12,-16 -10,-25 0,-41 Z" fill="#f4a015"/><path d="M0,-28 C6,-18 7,-10 0,-1 C-7,-10 -6,-18 0,-28 Z" fill="#ffdd57"/></g>
  <circle class="spark" cx="-6" cy="-40" r="1.5" fill="#ffd76a" style="--dx:-10px"/><circle class="spark" cx="5" cy="-44" r="1.3" fill="#ffb347" style="--dx:9px;animation-delay:.6s"/><circle class="spark" cx="0" cy="-48" r="1.2" fill="#fff0b0" style="--dx:3px;animation-delay:1.1s"/>`;

// origin = bottom-centre. A round map table with a pin route and a blue Commander pennant.
const warTable = `
  <ellipse cx="0" cy="1" rx="42" ry="6" fill="#000" opacity=".5"/>
  <rect x="-24" y="-22" width="5" height="22" fill="#3b2616"/><rect x="19" y="-22" width="5" height="22" fill="#3b2616"/>
  <ellipse cx="0" cy="-21" rx="38" ry="11" fill="#3b2616"/>
  <ellipse cx="0" cy="-24" rx="38" ry="11" fill="#5a3820" stroke="#1a0f08" stroke-width="1.2"/>
  <ellipse cx="0" cy="-25" rx="29" ry="7.5" fill="#d9c79a"/>
  <path d="M-20,-25 Q-8,-30 0,-25 T20,-26" fill="none" stroke="#b3261e" stroke-width="1.3" stroke-dasharray="3 2"/>
  <path d="M17,-28 l5,4 M22,-28 l-5,4" stroke="#1a140d" stroke-width="1.4"/>
  <circle cx="-16" cy="-27" r="3" fill="#f5b301" stroke="#1a140d" stroke-width=".8"/><circle cx="-4" cy="-24" r="2.6" fill="#1f3a6e" stroke="#1a140d" stroke-width=".8"/>
  <rect x="26" y="-84" width="3" height="62" fill="#2c2c32"/>
  <g class="sway"><path d="M29,-83 H54 L47,-73 L54,-63 H29 Z" fill="#1f3a6e" stroke="#f5b301" stroke-width="1.3"/><path d="M33,-70 l5,-5 l5,5" stroke="#f5b301" stroke-width="1.5" fill="none"/></g>`;
```

`sway` was a ±1.8° rotation about the top edge over 4.6s; `flame`, `glow`,
`spark` and `pulse` are the same animations the Gatehouse props use.
