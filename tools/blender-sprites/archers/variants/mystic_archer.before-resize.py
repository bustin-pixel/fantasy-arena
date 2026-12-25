"""THE MYSTIC ARCHER -- the archer's body as a half caster: the legendary of the family.

What sets him apart at a glance: a purple hooded ROBE that hangs to his feet (gold at its hems and
cuffs), the face lost in the hood but for two GLOWING EYES, a pale gold HALO floating over his head,
and an ornate gold recurve bow. No quiver: as in the game's current art he carries none -- the arrow
on his string is a shaft of light.

The halo is drawn as hard pixels (it is a ring seen from above, so it is the same from all eight
sides), riding on the head: it lags a step when he walks, and goes out as he falls.
"""

_HALO = [(-2, (-3, -2, -1, 0, 1, 2, 3)), (-1, (-5, -4, 4, 5)), (0, (-6, 6)), (1, (-5, -4, 4, 5)), (2, (-3, -2, -1, 0, 1, 2, 3))]
_Y0 = {}                     # view -> the head's pixel row in the still, where the halo sits on rows 22..26
HALO_ROW = 24
_HALO_PX = {(dx, dy) for dy, xs in _HALO for dx in xs}
_HALO_IN = {(dx, dy) for dy in (-1, 0, 1) for dx in range(-5, 6) if (dx, dy) not in _HALO_PX and abs(dx) <= (3 if dy else 5)}
_HALO_RIM = {(dx + ox, dy + oy) for dx, dy in _HALO_PX for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - _HALO_PX - _HALO_IN


def _halo(fx, P, C, level=3):
    """level 3 = whole and bright; 2 = dimmer; 1 = going out: a broken ring; 0 = nothing."""
    x, y = fx.at(P["halo"])
    if P["view"] not in _Y0 and C["anim"] != "walk" and C["f"] == 0:
        _Y0[P["view"]] = y
    cy = HALO_ROW + (y - _Y0.get(P["view"], y)) - int(round(C.get("halo_up", 0.0)))
    if level <= 0 or cy < 6:
        return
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
    top_row=29,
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
