"""THE MYSTIC ARCHER -- the archer's body as a half caster: the legendary of the family.

What sets him apart at a glance: a purple hooded ROBE that hangs to his feet (gold at its hems and
cuffs), the face lost in the hood but for two GLOWING EYES, a pale gold HALO floating over his head,
and an ornate gold recurve bow. No quiver: as in the game's current art he carries none -- the arrow
on his string is a shaft of light.

The halo is drawn as hard pixels (it is a ring seen from above, so it is the same from all eight
sides), riding on the head: it lags a step when he walks, and goes out as he falls.
"""

# The ring, drawn for the family's size (body_scale 56): 17 x 7 px, one pixel thick -- a circle a little wider than
# the hood, seen from 30 degrees up. (At the old size, 44 px/unit, it was 13 x 5.)
_HALO = [(-3, tuple(range(-4, 5))), (-2, (-6, -5, 5, 6)), (-1, (-7, 7)), (0, (-8, 8)), (1, (-7, 7)), (2, (-6, -5, 5, 6)), (3, tuple(range(-4, 5)))]
HALO_LIFT = 6                # the ring's middle row is this far above the hood's outline row: its dark rim leaves one clear row
_HALO_PX = {(dx, dy) for dy, xs in _HALO for dx in xs}
_HALO_IN = {(dx, dy) for dy in (-2, -1, 0, 1, 2) for dx in range(-7, 8) if (dx, dy) not in _HALO_PX and abs(dx) <= (7, 6, 4)[abs(dy)]}
_HALO_RIM = {(dx + ox, dy + oy) for dx, dy in _HALO_PX for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - _HALO_PX - _HALO_IN


def _halo(fx, P, C, level=3):
    """level 3 = whole and bright; 2 = dimmer; 1 = going out: a broken ring; 0 = nothing."""
    # It rides on the hood's own outline row, frame by frame (so it keeps step with the hood's pixels whatever the
    # scale), over the head's centre column; halo_up is its lag.
    x = fx.at(P["halo"])[0]
    top = P.get("hood_row")
    if top is None:          # (no hood in the picture: where its highest point would be)
        top = fx.at(P["hood_tip"])[1] - 1
    cy = top - HALO_LIFT - int(round(C.get("halo_up", 0.0)))
    if level <= 0:
        return
    cy = max(cy, 7)          # (its rim never comes nearer the cell's top than row 3: it is held, not cut)
    for dy, xs in _HALO:
        for dx in xs:
            if level == 1 and (dx + 2 * dy) % 3 != 0:
                continue
            if level >= 3:
                tone = (FX.CORE if dx < 1 else FX.MID) if dy > 0 else (FX.MID if dx < 2 else FX.OUTER)
            else:
                tone = FX.MID if (level == 2 and dy > 0 and dx < 1) else FX.OUTER
            fx.px(x + dx, cy + dy, tone)
    if level >= 2:          # its own dark-gold rim, outside only: the ring stays open
        for dx, dy in _HALO_RIM:
            fx.px(x + dx, cy + dy, FX.DIM)


def channels_mystic(C, anim, f, view_deg):
    """The robe's hem stands still while he breathes (so the sprite's foot row never lifts)."""
    if anim == "idle" or C.get("calm") and anim != "walk":
        C["flap"], C["flare"], C["sway"] = 0.0, 0.0, (0.0, 0.0)
    return C


def ambient_mystic(fx, P, C):
    _halo(fx, P, C, 3)


def attack_mystic(fx, P, C):
    if not C["calm"]:
        _halo(fx, P, C, 3)


def death_mystic(fx, P, C):
    if not C["calm"]:
        _halo(fx, P, C, [3, 3, 2, 1, 0, 0, 0, 0][C["f"]])


VARIANT = dict(
    unit="mystic_archer",
    # (no top_row: the size is the family's body_scale. Before the resize he was fitted to top_row=29, 43.8 px a unit.)
    outline="1d1433",
    line="0d0b12",
    ramps=dict(
        hood=("332c3f", "502d78", "8952ad", "8952ad"),
        mantle=("332c3f", "502d78", "8952ad", "8952ad"),
        lip=("502d78", "8952ad", "8952ad", "8952ad"),
        trim=("7e5400", "b7893f", "e3be84", "e3be84"),       # gold at the hems
        inside=("17141f", "241f2e", "241f2e", "241f2e"),
        void=("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
        tunic=("332c3f", "502d78", "8952ad", "8952ad"),
        sleeve=("332c3f", "502d78", "8952ad", "8952ad"),
        coat=("332c3f", "502d78", "8952ad", "8952ad"),
        trouser=("17141f", "241f2e", "2a2636", "2a2636"),
        leather=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        boot=("17141f", "3a2718", "5b3f26", "5b3f26"),
        bracer=("7e5400", "b7893f", "e3be84", "e3be84"),     # gold cuffs
        glove=("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
        metal=("7e5400", "b7893f", "e3be84", "ded4b4"),
        wood=("7e5400", "b7893f", "e3be84", "ded4b4"),       # the bow is gold
        bowgrip=("332c3f", "502d78", "8952ad", "8952ad"),
        bownock=("b7893f", "e3be84", "ded4b4", "ded4b4"),
        fletch=("b7893f", "e3be84", "ded4b4", "ded4b4"),
        shaft=("e3be84", "e3be84", "e3be84", "e3be84"),      # an arrow of light
        arrowhead=("ded4b4", "ded4b4", "ded4b4", "ded4b4"),
    ),
    fx=dict(dim2="1d1433", dim="7e5400", outer="b7893f", mid="e3be84", core="ded4b4"),
    eyes=dict(col="e3be84", out="b7893f", hot=("ded4b4", "e3be84"), dim="7e5400", shape="dot", gap=3),
    face=None,
    new_colours=set(),

    hood=dict(w=0.124, h=0.130, depth=1.0, peak=0.070),
    mantle=dict(drop=0.064, back=0.024, front=0.020, r=(0.192, 0.150), rag=0.0, teeth=9, trim=0.020),
    coat=dict(hem=0.050, r=(0.212, 0.178), open=5.0, notches=[], trim=0.034),
    arm_edge=None,        # no line round the arm (the Archer has one)
    straps=[],
    belt=dict(buckle=0.026, pouch=False),
    bow=dict(len=0.440, profile=[(0.0, 0.0), (0.22, 0.036), (0.50, 0.104), (0.78, 0.156), (0.92, 0.140), (1.0, 0.084)],
             flex=0.050, r=(0.028, 0.016), string="ded4b4", grip_len=0.12, nock_from=0.86),
    quiver=dict(on=False),
    carry=dict(feet=((0.060, -0.045, 0.0, 4.0, 0.0), (-0.070, 0.040, 0.0, -30.0, 0.0))),
    walk=dict(stride=0.090, lift=0.036),
    channels=channels_mystic,
    ambient=ambient_mystic,
    attack=attack_mystic,
    death=death_mystic,
)
