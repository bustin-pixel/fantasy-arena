"""THE OUTLAW (legendary) -- the richest of the four.

Inherits everything it does not set from variants/rogue.py (see ../FAMILY-NOTES.md). What makes him the outlaw:
NO cloak from the shoulders. A dusk-grey DUSTER instead -- a long coat, waisted at the belt, its skirt (the family's
cloak sheet, hung from the belt) open in front and split up the back into two tails, with lighter grey facings down the front, brass edging at the hem, a half-belt with two brass
buttons behind -- under a short gold-edged shoulder cape and a low, broad hood. Amber eyes; a big brass buckle;
turned-back cuffs with a brass band; long straight daggers with wide gilded guards.
Ambient: a glint on the right dagger's guard. Each stab leaves a short gold streak and strikes a few sparks off its point.
"""


# ---- the duster's skirt is the family's CLOAK sheet, hung from the belt instead of the shoulders: so it opens, flares,
# sways and lies down in death like the others' cloaks do.
SK_OPEN = 20.0             # degrees each side of the front that it stands open
SK_TOP, SK_HEM, SK_BACK = 0.512, 0.135, 0.015
SK_VENT = (180.0, 12.0, 0.260)      # the split up the back: (degrees, width, height)
SK_TRIM = 0.017
SK_R = ((0.121, 0.102), (0.142, 0.120), (0.214, 0.178))     # the sheet's half widths (x, y): at the belt, just under it, at the hem
# ... but BEHIND him the coat hangs flat: from the belt it falls close to straight down his back, a slight drape out to
# the hem (the cloak's r_back: the back half's own depth at the same three heights). As deep behind as in front
# (0.102, 0.120, 0.178), and trailing with the hem as he walked, it stood out behind him like a bustle.
SK_R_BACK = (0.102, 0.109, 0.142)
SK_BACK_WALK = 0.040       # the walk: the hem trails 0.052 +- 0.012 behind him; the BACK hangs this much less far back (it keeps the swing)
SK_BACK_SWAY = 0.30        # a blow: the back takes this share of the hem's sway back
SK_PLEATS = ((84.3, 0.26), (144.3, 0.16), (-155.7, 0.16), (-95.7, 0.26))     # the tails' pleats, in the sheet's own valleys: (degrees, where it starts)


def _skirt_d(x, y, z):
    """Degrees round from the front of a point of the skirt in rest space (the sheet's own angle)."""
    yy = y - 0.006
    d = np.degrees(np.arctan2(x / 1.19, -yy))
    back = yy > 0
    if back.any():           # the back half is shallower (SK_R_BACK): undo that at the point's own height to find its angle
        vs = [0.0, 0.16, 1.0]
        for _ in range(4):       # (its height down the sheet depends on the hem there, so on the angle: settle it)
            v = np.clip((SK_TOP - z) / np.maximum(SK_TOP - _skirt_hem(d), 1e-6), 0.0, 1.0)
            deep = np.interp(v, vs, [r_[1] for r_ in SK_R]) / np.interp(v, vs, SK_R_BACK)
            d = np.where(back, np.degrees(np.arctan2(x / 1.19, -yy * deep)), d)
    return d


def _skirt_hem(d, vent=True):
    """The hem's height at d degrees round from the front (as rogue.py cuts it); vent=False: as if it were not split."""
    back = np.exp(-(((180.0 - np.abs(d)) / 70.0) ** 2))
    z = SK_HEM - SK_BACK * back + 0.010 * np.sin(d * 0.21 + 1.3)
    if not vent:
        return np.maximum(z, SK_HEM)                            # (a cut in the hem also holds the rest of it at SK_HEM or above)
    c, w, dep = SK_VENT
    dd = np.abs((d - c + 180.0) % 360.0 - 180.0)
    return np.maximum(z, SK_HEM + dep * np.maximum(0.0, 1.0 - dd / w))


def decals_outlaw(names, rest, reg):
    """The duster's facings, brass edge, half-belt, buttons and cuffs: all painted in rest space, so they ride the cloth."""
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    ax = np.abs(x)
    # ---- the skirt: lighter facings behind the brass edge of the opening; brass at the hem; a belt round its top;
    # behind, a half-belt with two brass buttons
    sk = (names == "cloak") & (reg != RI["inside"])
    d = _skirt_d(x, y, z)
    ad = np.abs(d)
    hz = _skirt_hem(d)
    vv = (SK_TOP - z) / np.maximum(SK_TOP - hz, 1e-6)
    reg[sk & (reg == RI["fold"])] = RI["cloak"]                 # (the family's fold marks are a ragged cloak's: his are pleats)
    for c_, v0 in SK_PLEATS:
        dd = np.abs((d - c_ + 180.0) % 360.0 - 180.0)
        reg[sk & (dd < 2.8) & (vv > v0)] = RI["fold"]
    reg[sk & (ad < SK_OPEN + 36.0)] = RI["panel"]
    reg[sk & (ad < SK_OPEN + 5.5)] = RI["trim"]
    reg[sk & (z < _skirt_hem(d, vent=False) + SK_TRIM)] = RI["trim"]       # the brass runs along the hem, not up the split
    reg[sk & (z > SK_TOP - 0.036)] = RI["leather"]
    reg[sk & (z > SK_TOP - 0.042) & (ad > 142.0) & (ad < 158.0)] = RI["trim"]
    # ---- the body of the coat stands open over a leather jerkin, a facing either side of it (the dark strap crosses both)
    to = (names == "torso") & (reg == RI["tunic"]) & (y < 0)
    reg[to & (ax <= 0.034)] = RI["vest"]
    reg[to & (ax > 0.034) & (ax < 0.088) & (z < 0.700)] = RI["panel"]
    reg[names == "tunic_skirt"] = RI["trouser"]
    # ---- the sleeves end in a turned-back cuff
    for n_ in ("r", "l"):
        reg[(names == f"fa_{n_}") & (z > -0.066)] = RI["sleeve"]
    return reg


def channels_outlaw(C, anim, f, view_deg):
    """The back of the coat does not trail out behind him with the hem (sway_b: the back's own sway; the front keeps the hem's).
    Death, where he falls on his face (ne, n, nw): the skirt is laid flat ON his back and legs and spread, instead of
    standing round them like a box (the family's cloak, hung from the belt, would do that)."""
    sy = C["sway"][1]
    if anim == "walk":
        C["sway_b"] = sy - SK_BACK_WALK
    elif not C["calm"]:          # (a blow; the still, the idle and the frames that ARE the still keep the hem's own small sway)
        C["sway_b"] = sy * SK_BACK_SWAY
    if anim == "death" and C.get("fall", 0.0) > 0:
        C["flat"] = abs(C["flat"])
        C["spread"] = C["spread"] / 0.55 * 0.9
    return C


def ambient_outlaw(fx, P, C):
    """A glint on a dagger's brass guard: the right one, or the left where the right is out of sight.
    Loop: 8 frames (a point, a four-armed star, a point); nothing on frame 0."""
    f = C["f"]
    if not C["calm"] or f not in (3, 4, 5):
        return
    for hand, tip in ((P["hand_r"], P["tip_r"]), (P["hand_l"], P["tip_l"])):
        g = hand * 0.78 + tip * 0.22
        if fx.seen(g):
            x, y = fx.at(g)
            fx.px(x, y, FX.CORE if f != 5 else FX.MID, front=True)
            if f == 4:
                for dx, dy in N4:
                    fx.px(x + dx, y + dy, FX.CORE, front=True)
                    fx.px(x + 2 * dx, y + 2 * dy, FX.MID, front=True)
            return


def attack_outlaw(fx, P, C):
    """Sparks struck off the stabbing point: three ahead of it as each stab lands, two more the frame after."""
    st = P["stab"]
    if not st:
        return
    (x, y), (ux, uy) = st["px"], st["u"]
    if st["age"] == 0:
        for k, (d, s) in enumerate(((5, 0.0), (7, 1.6), (8, -1.4))):
            fx.px(round(x + ux * d - uy * s), round(y + uy * d + ux * s), FX.CORE if k == 0 else FX.MID, front=st["front"])
    else:
        for k, (d, s) in enumerate(((8, 1.0), (11, -1.2))):
            fx.px(round(x + ux * d - uy * s), round(y + uy * d + ux * s) - 1, FX.OUTER if k == 0 else FX.DIM, front=st["front"])


VARIANT = dict(
    unit="outlaw",
    top_row=24,                # the current outlaw's hood point in se
    outline="291500",          # the current outlaw's own warm outline
    line="0d0b12",
    ramps=dict(
        cloak=("2a2636", "453f52", "615b65", "98909f"),      # the duster's skirt (the cloak sheet): a cool shadow, dusk grey, a lit grey
        hood=("17141f", "2a2636", "453f52", "6b6478"),       # the hood and the shoulder cape: a tone under the duster
        mantle=("17141f", "2a2636", "453f52", "6b6478"),
        lip=("241f2e", "2a2636", "453f52", "6b6478"),
        trim=("7b551c", "b08d3a", "e8b04b", "e8b04b"),       # brass edging
        inside=("0d0b12", "453f52", "453f52", "453f52"),     # the lining: it shows where the skirt lies open (the corpse)
        tunic=("2a2636", "453f52", "615b65", "98909f"),      # the duster's body ...
        sleeve=("2a2636", "453f52", "615b65", "98909f"),     # ... and its sleeves
        panel=("453f52", "6b6478", "98909f", "98909f"),      # (his own) the lighter facings down the front, the cuffs
        trouser=("0d0b12", "17141f", "241f2e", "2a2636"),      # and the shirt
        vest=("3a2718", "5b3f26", "7d5a36", "7d5a36"),       # (his own) the leather jerkin under the coat
        leather=("211911", "3a2718", "5b3f26", "7d5a36"),    # belt and strap: dark, against the jerkin and the coat
        boot=("211911", "3a2718", "5b3f26", "7d5a36"),
        bracer=("453f52", "615b65", "6b6478", "98909f"),     # the turned-back cuff, a tone over the sleeve
        glove=("211911", "3a2718", "5b3f26", "7d5a36"),
        metal=("7b551c", "b08d3a", "e8b04b", "e3c06f"),
    ),
    fx=dict(dim2="3a2718", dim="7b551c", outer="b08d3a", mid="e8b04b", core="ded4b4"),
    eyes=dict(col="e8b04b", out="b08d3a", hot=("ded4b4", "e8b04b"), dim="7b551c", shape="wide", gap=3),
    trail=("7b551c", "b08d3a", "e8b04b", "dde3ec"),          # the thrust's streak: brass, then gold beside the hand; the steel's own flash ahead of the point
    new_colours={"e8b04b"},                                  # e8b04b = the unit's accent

    hood=dict(w=0.132, h=0.118, peak=0.060),                 # lower and broader than the rogue's
    cloak=dict(on=True, open=SK_OPEN, top=SK_TOP, hem=SK_HEM, back_drop=SK_BACK,
               r_top=SK_R[0], r_sho=SK_R[1], r_hem=SK_R[2], r_back=SK_R_BACK,
               notches=[SK_VENT], folds=(6, 0.050), fold_w=1.9, trim=0.0),
    mantle=dict(drop=0.088, back=0.062, r=(0.222, 0.170), rag=0.0, teeth=7, trim=0.016),
    coat=None,
    # the carry: seen from the front the hands hang wide of the coat, so its facings show; and the skirt is a coat's,
    # not a cloak's: it is not thrown back off the arms in the side and back views
    # Facing the camera his stabs come down the open front of the duster, over the dark legs: on the pale skirt the
    # steel would be lost.
    stab={0: dict(land_r=((-0.055, -0.345, 0.545), (0.0, -0.93, -0.37), 1.0),
                  land_l=((0.055, -0.345, 0.570), (0.0, -0.93, -0.37), 1.0))},
    carry={0: dict(R=((-0.186, -0.150, 0.462), (-0.66, -0.54, -0.53)), L=((0.192, -0.140, 0.450), (0.66, -0.54, -0.53))),
           45: dict(R=((-0.196, -0.140, 0.464), (-0.58, -0.34, -0.74)), L=((0.150, -0.176, 0.456), (0.48, -0.86, -0.16))),
           90: dict(R=((-0.150, -0.150, 0.462), (-0.66, -0.17, -0.74)), L=((0.130, -0.185, 0.480), (0.03, -0.97, 0.26)), c_open=8.0),
           135: dict(R=((-0.290, -0.110, 0.440), (-0.66, -0.75, 0.01)), L=((0.250, -0.130, 0.450), (-0.51, 0.03, -0.86)), c_open=8.0),
           180: dict(R=((-0.272, -0.080, 0.425), (-0.98, 0.01, -0.21)), L=((0.272, -0.080, 0.425), (0.98, 0.01, -0.21)), c_open=0.0),
           225: dict(R=((-0.250, -0.130, 0.450), (0.51, 0.03, -0.86)), L=((0.290, -0.110, 0.440), (0.66, -0.75, 0.01)), c_open=8.0),
           270: dict(R=((-0.130, -0.185, 0.480), (-0.03, -0.97, 0.26)), L=((0.150, -0.150, 0.462), (0.66, -0.17, -0.74)), c_open=8.0),
           315: dict(R=((-0.150, -0.176, 0.456), (-0.48, -0.86, -0.16)), L=((0.196, -0.140, 0.464), (0.58, -0.34, -0.74)))},
    belt=dict(buckle=0.036, pouch=False),                    # (a pouch would only push through the coat)
    dagger=dict(len=0.225, w=0.022, curve=0.0, guard=0.130, pommel=0.024),      # a matched pair: long, straight, a broad gilded cross-guard
    regions=[("panel", "panel", 1.0, 0.05, 0.70, False), ("vest", "vest", 1.0, 0.05, 0.78, False)],
    extra_parts=None,
    decals=decals_outlaw,
    channels=channels_outlaw,
    ambient=ambient_outlaw,
    attack=attack_outlaw,
)
