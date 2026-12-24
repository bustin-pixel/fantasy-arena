"""THE ASSASSIN (epic, burst / backline) -- black over a violet heart.

Inherits everything it does not set from variants/rogue.py (see ../FAMILY-NOTES.md). What makes him the assassin:
the leanest silhouette of the four -- a close, sharp hood and a NARROW black cape that hangs down his back only
(his arms are outside it), its hem cut in a swallow-tail fork, so the VIOLET tunic and sleeves with the belt show
all down his front. Violet piping on the cowl and round the forked hem (and a violet lining) is what tells him from
behind: the only one of the four whose back is black, and the only hem that is not level. A dark violet wrap over
the lower face under pale slanted eyes; dark brown leather; dark steel, no brass; two long straight stilettos, the
one on the side he faces held out point-first. A glint runs out along that blade; each stab streaks violet.
The Trickster is violet over black with teal: he is black over violet, and nothing on him is teal or gilt.

Not done here, because it needs the shared script: a lower, coiled stance (the `channels` hook is inside the
height fit, so a crouch only rescales him), and a hem that drops into points (`notches` can only raise it).
"""


def parts_assassin():
    """The wrap drawn up over the lower face, inside the hood: a curved sheet below the eyes."""
    a0 = math.radians(78.0)

    def wrap_fn(u, v):
        a = -a0 + 2 * a0 * u
        return (0.088 * math.sin(a), -0.066 - 0.068 * math.cos(a), 0.000 + 0.074 * v)

    return [("facewrap", grid(wrap_fn, 10, 3), "scarf", "head")]


def _lead(P):
    """The blade he holds out: the hand on the side he faces (see `carry`)."""
    return "l" if P["view"] in (45, 90, 135) else "r"


def ambient_assassin(fx, P, C):
    """A glint runs out along the blade he holds out and flares violet at its point. Loop: 8 frames; nothing on frame 0."""
    f = C["f"]
    if not C["calm"] or f not in (3, 4, 5, 6):
        return
    n = _lead(P)
    tip, hand = P["tip_" + n], P["hand_" + n]
    if not fx.seen(tip):
        return
    if f == 3:
        x, y = fx.at(hand * 0.45 + tip * 0.55)
        fx.px(x, y, FX.CORE, front=True)
        return
    x, y = fx.at(hand * 0.14 + tip * 0.86)          # (the last pixel of a point this thin is not drawn)
    if f == 4:
        fx.px(x, y, FX.CORE, front=True)
    elif f == 5:
        fx.sparkle(x, y, 1, front=True)
    else:
        fx.sparkle(x, y, 0, front=True)


def attack_assassin(fx, P, C):
    """A pale violet spark struck off the stabbing point as each stab lands."""
    st = P["stab"]
    if not st or st["age"] != 0:
        return
    (x, y), (ux, uy) = st["px"], st["u"]
    d = 5                        # beyond the point -- nearer where the cell's edge would cut the spark off
    while d > 1 and not (4 <= round(x + ux * d) <= CELL - 5 and 4 <= round(y + uy * d) <= BOT_ROW - 1):
        d -= 1
    fx.sparkle(round(x + ux * d), round(y + uy * d), 1, front=st["front"])


VARIANT = dict(
    unit="assassin",
    top_row=22,                # the current assassin's hood point in se
    outline="0d0b12",
    line="0d0b12",
    ramps=dict(
        # the black: three tones that can be told apart, and a cool rim that holds him on the dark ground
        cloak=("17141f", "241f2e", "332c3f", "6b6478"),
        lip=("241f2e", "332c3f", "453f52", "6b6478"),
        trim=("38195d", "4f2d79", "704698", "704698"),
        scarf=("1b162f", "2a1247", "38195d", "704698"),      # the wrap over his face
        inside=("0d0b12", "2a1247", "2a1247", "2a1247"),     # the cape is lined violet: it shows where the cape lies open (a corpse)
        tunic=("38195d", "4f2d79", "704698", "8158ab"),      # the violet tunic ...
        sleeve=("38195d", "4f2d79", "704698", "8158ab"),     # ... and its sleeves
        trouser=("0d0b12", "17141f", "241f2e", "332c3f"),
        leather=("211911", "3a2718", "5b3f26", "7d5a36"),    # belt: dark brown
        boot=("17141f", "211911", "3a2718", "5b3f26"),
        bracer=("17141f", "211911", "3a2718", "5b3f26"),
        glove=("211911", "3a2718", "5b3f26", "5b3f26"),
        metal=("241f2e", "453f52", "667080", "8d97a6"),      # dark steel fittings, no brass
    ),
    fx=dict(dim2="1b162f", dim="38195d", outer="704698", mid="c084fc", core="dde3ec"),
    eyes=dict(col="dde3ec", out="c084fc", hot=("dde3ec", "dde3ec"), dim="704698", shape="slant", gap=3),
    trail=("38195d", "704698", "c084fc", "c084fc"),          # the thrust's streak: violet all the way, no white in it
    new_colours={"c084fc", "2a1247"},                         # c084fc = the unit's accent

    hood=dict(w=0.118, h=0.124, peak=0.100),                 # close and sharp
    cloak=dict(open=92.0, hem=0.225, back_drop=0.0, r_sho=(0.190, 0.150), r_hem=(0.218, 0.196),
               notches=[(180, 30, 0.175), (92, 58, 0.090), (-92, 58, 0.090)], folds=(6, 0.050), trim=0.032),
    mantle=dict(drop=0.060, back=0.0, front=0.020, r=(0.212, 0.162), rag=0.0, teeth=1, trim=0.020),
    strap=dict(on=False),
    belt=dict(buckle=0.018, pouch=False),
    dagger=dict(len=0.240, w=0.017, curve=0.0, guard=0.070, pommel=0.016),
    # the carry: the hand on the side he faces holds its blade out, point forward and down; the other hangs by the hip.
    # (Mirrored between the views on his two sides, as the family does: the hands are never swapped.)
    carry={0: dict(),
           45: dict(R=((-0.192, -0.150, 0.452), (-0.22, -0.26, -0.94), 0.7), L=((0.150, -0.215, 0.488), (0.14, -0.84, -0.52), 0.7)),
           315: dict(R=((-0.150, -0.215, 0.488), (-0.14, -0.84, -0.52), 0.7), L=((0.192, -0.150, 0.452), (0.22, -0.26, -0.94), 0.7)),
           90: dict(R=((-0.150, -0.140, 0.456), (-0.05, -0.36, -0.93), 0.5), L=((0.130, -0.200, 0.505), (0.05, -0.90, -0.42), 0.5), c_open=0.0),
           270: dict(L=((0.150, -0.140, 0.456), (0.05, -0.36, -0.93), 0.5), R=((-0.130, -0.200, 0.505), (-0.05, -0.90, -0.42), 0.5), c_open=0.0),
           135: dict(R=((-0.236, -0.100, 0.440), (-0.26, -0.20, -0.94), 0.7), L=((0.228, -0.130, 0.450), (0.30, -0.30, -0.90), 0.7), c_open=0.0),
           180: dict(R=((-0.236, -0.085, 0.438), (-0.26, -0.10, -0.96), 0.7), L=((0.236, -0.085, 0.438), (0.26, -0.10, -0.96), 0.7), c_open=0.0),
           225: dict(R=((-0.228, -0.130, 0.450), (-0.30, -0.30, -0.90), 0.7), L=((0.236, -0.100, 0.440), (0.26, -0.20, -0.94), 0.7), c_open=0.0)},
    regions=[("scarf", "scarf", 1.2, 0.00, 0.60, True)],
    extra_parts=parts_assassin,
    ambient=ambient_assassin,
    attack=attack_assassin,
)
