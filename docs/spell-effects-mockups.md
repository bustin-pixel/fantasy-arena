# Spell effects — design mockups

More depth for spells, heals and their impacts, on top of the sprite motion
(`docs/sprite-motion-mockups.md`). Four areas were mocked up, each as a
"Now" (the game's drawing at the time) beside a "New" box, on scripted scenes:

| Area | What the "New" box did | Outcome |
|---|---|---|
| **1 — Heals** | a ribbon of light from the healer, a shaft of light, a golden glow on the sprite and rising sparkles; heal-over-time ticks get a soft green glow, a floor ring and rising "+" motes | **built** |
| **1b — Lifesteal** | red wisps pulled out of the victim into the attacker, and a red glow on the attacker | **rejected** — lifesteal stays a bare green number (code kept below) |
| **2 — Casting wind-up** | a rune circle drawing itself under the caster, energy spiralling into the hand, the caster lifting and tinting, then a release flash (ring + rays) and a quick drop | **built** |
| **3 — Spells in flight + impacts** | shots fly on a shallow arc with a floor shadow; the Fireball has an ember trail and bursts into a flash, a ring of fire, embers, smoke and a scorch; Frost Blast is an ice crystal that shatters into bouncing shards and leaves a frosty patch; slowed units look icy | **built** |
| **4 — Slams, shields, stuns** | a ground slam with a shockwave, cracks, dust, debris and a bounce on the victim; a glassy shield bubble that ripples where it is struck and shatters when broken; stun stars that circle the head in front of and behind it | **built** |

The pick was **"everything except the lifesteal one"**. It is built as
`src/engine/SpellFx.ts` (memo + drawing, presentation only), wired into
`src/engine/Renderer.ts`. Spec: `src/engine/__tests__/spellFx.test.ts`.

## How the build hooks into the sim

The engine only **tags** what it already spawns. No numbers, timing or
targeting changed:

- `Vfx.look` (`"heal" | "heal_hot" | "fireball" | "frost_blast" | "ground_slam"`)
  plus `Vfx.uid` (the unit it lands on) and `Vfx.fromUid` (who sent it). The
  vfx keeps its old `kind`, because `audio/sfx` plays its sound by kind. When
  `look` is set, the Renderer skips the flat `kind` shape and SpellFx draws it.
  - `heal`: Cleric/Dryad Mend, Priest/Penitent Flash Heal, Seraph Divine Light
    and Resurrection, Holy Knight Blessing. (Seraph Sanctuary is a shield
    grant, so it keeps the plain ring.)
  - `heal_hot`: Priest Renew, Druid Rejuvenation, Hunter Mend Beast.
  - `fireball` / `frost_blast`: `AbilitySystem.onProjectileHit`.
  - `ground_slam`: the Ogre's Crushing Slam.
- `FloatingText.uid` (every number now names its unit) and `FloatingText.tick`
  (set only by the heal-over-time loop, through the heal funnel's new optional
  `tick` argument). Lifesteal, item regen and the rest stay untagged, so they
  get nothing new.
- Everything else is read off consecutive snapshots: cast bars (`castTicks` /
  `castTicksMax`) ending with the caster still free = a release, ending while
  stunned/feared/polymorphed/dead = a fizzle (the circle fades, no flash);
  `shieldHp` (and the older one-hit `shield` status) = the bubble; `stun` = the
  stars; `slow` = the icy tint; projectile ids = the arc.

## How the build differs from the mockup

- **The bubble follows `shieldHp`.** Nothing applies the old `shield` status any
  more; every real shield is the absorb pool (Taunting Roar, Blessing,
  Sanctuary, Slime Knight's guard, Aegis Knight, Bulwark, overheal, commander
  and endless shields). The bubble gets fainter as the pool drains. A struck
  bubble ripples on the attacker's side; one that is struck to zero shatters;
  one that is spent any other way fades. It replaced the flat grey shield ring.
- **Every shot arcs**, not only the mockup's three: arc height is 13% of the
  flight, capped at 24px, and the nose follows the arc. Arrows keep their old
  look, now on the arc.
- **Self-heals skip the ribbon** (a ribbon needs somewhere to come from). A
  heal on someone else waits the 0.14s the ribbon takes to arrive.
- **Bosses**: effects anchor at the feet and scale with `battleScale`, like the
  Renderer's other boss overlays.
- **Reduced motion**: the caster lift and the slam bounce stay at zero; the
  rest is light and colour, so it stays.
- **Already on the field** when the battle screen opens (or after a long gap /
  backgrounded tab): just appears, nothing replays.

## The rejected lifesteal wisps (kept for revival)

Ported from the harness. `from` / `to` are the two bodies' centres, `u` is
seconds since the hit; `glow`, `quadPt` and `ease` are the helpers already in
`SpellFx.ts`. It also tinted the attacker `#f87171` at
`0.45 * (1 - (u - 0.24) / 0.35)` for `0.24 <= u < 0.59`. Reviving it needs a
presentation tag on lifesteal's heal text (e.g. `FloatingText.leechFromUid`) in
`AbilitySystem.applyLifesteal` and the CombatSystem lifesteal path.

```js
/** Lifesteal: red wisps pulled from the victim into the attacker. */
function leechWisps(ctx, from, to, u) {
  if (u < 0 || u > 0.5) return;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  if (u < 0.15) glow(ctx, from.x, from.y, 8, "239,68,68", 0.6 * (1 - u / 0.15), "254,202,202");
  for (let j = 0; j < 4; j++) {
    const p1 = { x: (from.x + to.x) / 2, y: Math.min(from.y, to.y) - 10 - j * 5 };
    for (let k = 0; k < 4; k++) {
      const uu = (u - j * 0.045 - k * 0.018) / 0.26;
      if (uu < 0 || uu > 1) continue;
      const q = quadPt(from, p1, to, ease(uu));
      const r = (2.2 - k * 0.45) * (k ? 1 : 1.1);
      ctx.fillStyle = k ? `rgba(239,68,68,${0.55 - k * 0.12})` : "rgba(254,202,202,0.95)";
      ctx.beginPath(); ctx.arc(q.x, q.y + Math.sin(uu * 9 + j) * 1.5, r, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.restore();
}
```
