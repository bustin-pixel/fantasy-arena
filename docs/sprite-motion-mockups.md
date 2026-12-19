# Sprite motion — design mockups

"3D-feeling" motion layered onto the existing 2D sprites (both the code-drawn
art and the pixel strips), with no new art. Four variants were mocked up on a
scripted Knight-vs-Orc duel, beside a "Current" box showing the game's existing
motion:

| Variant | What it did | Outcome |
|---|---|---|
| **1 — Impact** | hit-stop freeze, white hit flash, knockback, hit sparks, screen shake, a crouch before each swing (code-drawn only) | **built** |
| **2 — Depth** | hits pop units up while the shadow stays down, paper-flip turns, toppling death with a bounce, drop-in respawn with a squash + dust | **built**, except the paper-flip turn (built, then removed — see below) |
| **3 — Flair** | sword swooshes, afterimage trails, torch/brazier light that rims the sprites | **not built** (code kept below) |
| **4 — Everything** | 1 + 2 + 3 | — |

The pick was **"everything except the flair"** — 1 + 2 together. It is built as
`src/engine/MotionFx.ts` (the motion state, read off consecutive snapshots),
the `SpriteMotion` draw option in `src/assets/sprites.ts` (lift with a grounded
shadow, squash/stretch, topple), and `src/engine/Renderer.ts` (white flash via an offscreen +
`source-atop`, sparks, dust, screen shake, corpse timing). Spec:
`src/engine/__tests__/motionFx.test.ts`.

## How the build differs from the mockup

The mockup was one scripted duel; a real 4v4 needed a few calls:

- **Screen shake** only on **kills** (3.2px) and **crits** (1.6px), at most
  one every 0.4s. Shaking on every hit, as the duel did, would never stop in a
  full brawl.
- **Hit-stop is per unit**: the struck unit, and its attacker when it is in
  melee reach, hold their pose for 65ms (140ms on a kill). The simulation never
  pauses, so match timing is untouched.
- **Burn/poison ticks** get a softer flash and no knockback, hop, spark or
  freeze.
- **Arrivals**: deployed units and wave arrivals drop in from 64px; summons
  (`SUMMONED_UNIT_IDS`) appearing mid-battle get a small 14px pop instead.
  Whatever is already on the field when the battle screen opens just appears.
- **Deaths**: the body stays down ~2.1s, then fades over 0.4s while the corpse
  decal fades in (it used to fade out over 0.6s).
- The **red hit-flash disc is gone**; the white flash replaces it.
- `prefers-reduced-motion` turns off the shake, hops and drop-ins.
- **No paper-flip turn.** It was built (a 0.15s squeeze to a sliver showing
  the old side, then widening on the new one, pixel art included), seen in
  the game, and removed at the user's request: turns are the instant flip the
  game always had. Don't bring it back.

## 3 — Flair (not built)

From the mockup harness (`public/mockups/sprite-motion.html`, since deleted).
Coordinates are world px; `lerp`, `ease`, `clamp01` are the usual helpers.

**Sword swoosh** — a tapered crescent sweeping from up-behind to down-front,
thickest at its leading edge, drawn additively. Start it 0.1s before the blow
lands and run it 0.26s; `p` is 0..1 across that.

```js
function drawSwoosh(ctx, x, y, f, p, rgb) {   // f = facing ±1; rgb e.g. "200,225,255"
  const A0 = -2.2, A1 = 1.0, R = 26;
  const head = lerp(A0, A1, ease(clamp01(p * 1.8)));
  const tail = lerp(A0, A1, ease(clamp01(p * 1.8 - 0.5)));
  if (head - tail < 0.02) return;
  const a = 1 - clamp01((p - 0.35) / 0.65);
  ctx.save();
  ctx.translate(x, y);           // unit x + f*8, body centre y
  ctx.scale(f, 1);
  ctx.globalCompositeOperation = "lighter";
  const steps = 14;
  for (let i = 0; i < steps; i++) {
    const t0 = i / steps, t1 = (i + 1) / steps;
    const a0 = lerp(tail, head, t0), a1 = lerp(tail, head, t1);
    const w = 2 + 7 * t1;
    ctx.fillStyle = `rgba(${rgb},${0.6 * a * t1})`;
    ctx.beginPath();
    ctx.arc(0, 0, R, a0, a1);
    ctx.arc(0, 0, R - w, a1, a0, true);
    ctx.closePath();
    ctx.fill();
  }
  ctx.strokeStyle = `rgba(255,255,255,${0.9 * a})`;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(0, 0, R - 0.5, lerp(tail, head, 0.4), head);
  ctx.stroke();
  ctx.restore();
}
```

**Afterimages** — while a unit walks (or slides from a knockback), redraw it
at its positions 0.21s, 0.14s and 0.07s ago at alpha 0.12, 0.20 and 0.30,
before the body itself. In the game that needs a short per-unit position
history (the Renderer's `lastPos` memo is the natural home).

**Rim lighting** — each light source (`x, y, color`) washes the sprite with its
colour at `0.16 × I` (`source-atop`), then adds a bright rim on the edge facing
the light: the silhouette filled with the light's colour, minus the silhouette
shifted 1.6px away from the light. `I = clamp01(1 - dist / 240) × flicker`,
with `flicker = 0.86 + 0.09·sin(13t + 2i) + 0.05·sin(29t + i)`.

```js
// S = offscreen holding the sprite alone; R = a second offscreen.
rc.drawImage(S, 0, 0);
rc.globalCompositeOperation = "source-in";
rc.fillStyle = light.color;
rc.fillRect(0, 0, R.width, R.height);
rc.globalCompositeOperation = "destination-out";
rc.drawImage(S, ux * shift, uy * shift);   // (ux, uy) = unit vector light -> unit
```

⚠ That uses `destination-out`, which the house style bans on the game's
layered canvas. It is safe only on a private offscreen like `R` above.
Composite the result back with plain `source-over`. The arena themes would
also need to say where their torches are.
