"""THE TRICKSTER -- an anti-caster disruptor: the showman of the four.

Inherits everything it does not set from variants/rogue.py (see ../FAMILY-NOTES.md). What makes him the trickster:
a bright VIOLET cloak thrown back off the chest, long and full, over BLACK clothes with a brown strap; a clean teal
line along the cloak's hem, a teal clasp on the chest, teal eyes, teal cutting edges on two curved daggers, gilt wrist bands, slate boots.
His RIGHT dagger, the long one, is carried RAISED at the shoulder, the point up (the cocky carry of the game's
current sprite) -- in the right hand in all eight views; the left one, shorter, hangs low. The shortest of the four
(hood point on row 24). Ambient: a teal mote gathers at the point of the raised blade, flares and drifts up.
"""


def ambient_trickster(fx, P, C):
    """A teal mote gathers at the point of the raised blade, flares and drifts up. Loop: 8 frames; nothing on frame 0."""
    if not C["calm"] or not fx.seen(P["tip_r"]):
        return
    x, y = fx.at(P["tip_r"])
    f = C["f"]
    if f == 2:
        fx.px(x, y - 2, FX.MID, front=True)
    elif f == 3:
        fx.sparkle(x, y - 3, 1, front=True)
    elif f == 4:
        fx.px(x, y - 5, FX.MID, front=True)
        fx.px(x, y - 4, FX.OUTER, front=True)
    elif f == 5:
        fx.px(x + 1, y - 7, FX.OUTER, front=True)
    elif f == 6:
        fx.px(x + 1, y - 9, FX.DIM, front=True)


def attack_trickster(fx, P, C):
    """A teal spark thrown off the stabbing point as each stab lands, and a mote of it further on the frame after."""
    st = P["stab"]
    if not st:
        return
    (x, y), (ux, uy) = st["px"], st["u"]
    d = 5 if st["age"] == 0 else 9
    while d > 1 and not (4 <= round(x + ux * d) <= CELL - 5 and 4 <= round(y + uy * d) <= BOT_ROW - 1):
        d -= 1                   # nearer the point where the cell's edge would cut the spark off
    fx.sparkle(round(x + ux * d), round(y + uy * d), 1 if st["age"] == 0 else 0, front=st["front"])


def parts_trickster():
    """A teal clasp where the cloak is pinned, at the top of his chest."""
    return [("clasp", superellipsoid(0.058, 0.040, 0.058, U=8, V=6, c=(0.0, -0.104, 0.642)), "gem", "torso")]


def decals_trickster(names, rest, reg):
    """A gilt band at each wrist (the current sprite has them)."""
    reg = reg.copy()
    z = rest[:, 2]
    reg[((names == "fa_r") | (names == "fa_l")) & (z < -0.092)] = RI["metal"]
    return reg


def channels_trickster(C, anim, f, view_deg):
    """Idle: the raised blade wags a little, the wrist loose. Walk, seen from behind: the hem swings back less,
    so that it does not lie over his boots (the step must show under the long cloak). Attack: the cloak flares
    wider."""
    if anim == "walk" and view_deg in (135, 180, 225):
        C["sway"] = (C["sway"][0], C["sway"][1] * 0.3)
    if anim == "attack" and 1 <= f <= 6:
        C["flare"] = C["flare"] * 1.35           # the full cloak swirls wider on each stab
    if anim == "idle":
        ph = 2 * math.pi * f / 8
        C["R"]["A"] = unitv(C["R"]["A"] + np.array([0.07 * (math.sin(ph - 1.9) - math.sin(-1.9)), 0.0, 0.0]))
    return C


# The raised carry: (grip, blade direction, show) of the RIGHT hand, torso space. From in front the fist is beside
# the shoulder; from behind it is held wider, so that the blade stands clear of the cloak.
_UP_S = ((-0.240, -0.150, 0.630), (-0.40, -0.10, 0.91), 0.7)
_UP_SE = ((-0.290, -0.035, 0.655), (-0.60, 0.14, 0.79), 0.7)       # the near hand: out beside the shoulder, before the cloak
_UP_SW = ((-0.200, -0.150, 0.630), (-0.30, -0.25, 0.92), 0.7)      # the far hand: forward, clear of the cloak
_UP_SIDE = ((-0.190, -0.240, 0.640), (-0.10, -0.30, 0.95), 0.6)      # held out before him: clear of the face
_LO_E = ((0.130, -0.160, 0.420), (-0.62, 0.00, -0.78), 0.5)        # side on, the low blade is kept clear of the raised one
_UP_BACK = ((-0.300, -0.050, 0.630), (-0.42, -0.06, 0.90), 0.7)
_UP_N = ((-0.300, -0.050, 0.630), (0.14, -0.50, 0.86), 0.7)      # straight from behind: upright, so that it does not run on from the forearm
_UP_NW = ((-0.300, -0.050, 0.612), (-0.56, -0.06, 0.83), 0.7)      # the far hand, from behind: tipped out, the point below the hood's
# ... and from behind the LOW left blade is turned out, to show beside the wide cloak
_LO_NE = ((0.280, -0.150, 0.450), (0.70, -0.25, -0.67), 0.7)
_LO_N = ((0.292, -0.090, 0.436), (0.99, -0.05, -0.11), 0.7)
_LO_NW = ((0.290, -0.110, 0.440), (0.66, -0.75, 0.01), 0.7)

VARIANT = dict(
    unit="trickster",
    top_row=24,                # the current trickster's hood point in se
    outline="1b162f",
    line="0d0b12",
    ramps=dict(
        cloak=("38195d", "4a3471", "704698", "8158ab"),      # violet
        mantle=("4a3471", "704698", "8158ab", "8158ab"),     # the collar: a step lighter than the cloak
        lip=("4a3471", "704698", "8158ab", "8158ab"),
        trim=("2a8c82", "5eead4", "5eead4", "5eead4"),       # the teal line
        inside=("38195d", "4a3471", "4a3471", "4a3471"),     # the lining: violet too, so the open cloak frames the black
        tunic=("0d0b12", "17141f", "2a2636", "453f52"),      # black under it
        sleeve=("0d0b12", "17141f", "2a2636", "453f52"),
        trouser=("0d0b12", "17141f", "2a2636", "453f52"),
        boot=("17141f", "2a2636", "453f52", "667080"),       # slate: they must show under the hem on a dark floor
        bracer=("17141f", "241f2e", "453f52", "453f52"),
        glove=("17141f", "241f2e", "453f52", "453f52"),
        edge=("2a8c82", "5eead4", "5eead4", "dde3ec"),       # the cutting edges
        gem=("5eead4", "5eead4", "5eead4", "5eead4"),        # the clasp: one flat tone, so it cannot flicker
    ),
    fx=dict(dim2="1b162f", dim="2a4946", outer="2a8c82", mid="5eead4", core="dde3ec"),
    eyes=dict(col="5eead4", out="2a8c82", hot=("dde3ec", "5eead4"), dim="2a4946", shape="wide", gap=3),
    trail=("2a4946", "2a8c82", "5eead4", "dde3ec"),
    new_colours={"2a8c82", "5eead4"},                         # the teal: 5eead4 = the unit's accent

    hood=dict(w=0.130, h=0.122, peak=0.096, peak_y=0.030),   # a long point, tipped back
    cloak=dict(open=48.0, hem=0.195, back_drop=0.0, r_sho=(0.236, 0.180), r_hem=(0.375, 0.250),
               notches=[(180, 90, 0.028)], folds=(7, 0.075), fold_w=2.8, trim=0.036),
    mantle=dict(drop=0.105, back=0.035, rag=0.060, teeth=7, trim=0.0),
    belt=dict(buckle=0.022, pouch=False),
    dagger=dict(len=0.250, w=0.029, curve=0.024, guard=0.084),
    dagger_l=dict(len=0.165, guard=0.100, up=0.054, guard_h=0.028),
    # The stab: the short left blade first, while the long right one WAITS in its raised carry; then it comes down and
    # forward from there, and goes straight back up.
    stab={"*": dict(cock_r="carry"), "seq": dict(R={6: ("land", "carry", 0.55)})},
    carry={0: dict(R=_UP_S), 45: dict(R=_UP_SE), 315: dict(R=_UP_SW),
           90: dict(R=_UP_SIDE, L=_LO_E), 270: dict(R=_UP_SIDE),
           135: dict(R=_UP_BACK, L=_LO_NE), 180: dict(R=_UP_N, L=_LO_N), 225: dict(R=_UP_NW, L=_LO_NW)},
    regions=[("gem", "gem", 1.7, -0.30, 0.30, False)],
    extra_parts=parts_trickster,
    decals=decals_trickster,
    channels=channels_trickster,
    ambient=ambient_trickster,
    attack=attack_trickster,
)
