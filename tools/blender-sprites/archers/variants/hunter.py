"""THE HUNTER -- the archer's body as the beastmaster: a dark olive hood, a pale FUR MANTLE and a long cape.

What sets him apart at a glance: the pale, shaggy FUR MANTLE over both shoulders (the one bright thing on
him, and it shows from all eight sides), the long CAPE of the Ranger's cut hanging from under it, a dark
olive hood with the face lost in its shadow, an olive jerkin with two thin tan straps CROSSED on the chest,
leather bracers and gloves, and a short, thick bow. His body is the family's size (body_scale in
variants/archer.py); his hood's point lands on row 20.

The pose, the body, the bow and its carry are the family's (../archer.py and variants/archer.py): nothing here
touches them. The cape is the shared body's cloak with the Ranger's own numbers. The fur is the shared mantle,
made wider and longer, with three things of his own: tone thresholds for fur (the "mantle" region given again
in `regions`), tufts painted on it (decals_hunter), and a pad on each shoulder and an underside (parts_hunter).
"""

_FUR_TOP, _FUR_DROP = 0.734, 0.090


def decals_hunter(names, rest, reg):
    """The fur's tufts: short leaning strokes of a darker tone, painted in rest space (they ride with the mantle)."""
    reg = reg.copy()
    fur = ((names == "mantle") | (names == "furcap_l") | (names == "furcap_r")) & (reg == RI["mantle"])
    if not fur.any():
        return reg
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    d = np.degrees(np.arctan2(x, -(y - 0.004)))
    zr = (_FUR_TOP - z) / _FUR_DROP                       # 0 at the neck .. 1 at the hem
    u = (d + 180.0) / 360.0 * 19.0 + 0.8 * zr             # 19 locks round the shoulders, each leaning a little (14 at the old, smaller size)
    k = np.floor(u).astype(int)
    fr = u - k
    hh = np.array([hash1(int(k_) + 5) for k_ in k.tolist()])
    z0 = 0.16 + 0.34 * hh
    reg[fur & (zr > 0.80)] = RI["furlow"]                 # the hem's own shade: the fur rolls under
    reg[fur & (fr < 0.44) & (zr > z0) & (zr < z0 + 0.50)] = RI["furtuft"]
    return reg


def parts_hunter():
    """The fur's underside and its shoulders. The mantle is a shell: seen from under its hem (a body on the
    ground) it would be hollow. This closes it, above the hem's notches, where no standing view can see it."""
    lid = band(lambda u, v: ((0.100 + 0.090 * v) * math.sin(2 * math.pi * u), -(0.080 + 0.070 * v) * math.cos(2 * math.pi * u) + 0.004, 0.684), 32, 1)
    # ... and a pad of it on each shoulder, so that an arm reaching forward comes out from UNDER the fur, not through it
    caps = [("furcap_" + n, superellipsoid(0.124, 0.124, 0.100, U=12, V=8, c=(sx * 0.146, 0.0, 0.686)), "mantle", "torso")
            for n, sx in (("l", 1.0), ("r", -1.0))]
    return [("furlid", lid, "mantle", "torso")] + caps


_GREEN = ("1f230e", "2e3515", "404a1d", "5a6928")

VARIANT = dict(
    unit="hunter",
    # (no top_row: the size is the family's body_scale. Before the resize he was fitted to top_row=34, 40.8 px a unit.)
    outline="1e1b0b",
    line="17141f",
    ramps=dict(
        cloak=_GREEN,
        hood=_GREEN,
        lip=("2e3515", "404a1d", "5a6928", "5a6928"),
        mantle=("a89e7f", "cec3aa", "ded4b4", "ded4b4"),     # the fur
        furtuft=("6f6a55", "6f6a55", "6f6a55", "6f6a55"),
        furlow=("9d9173", "9d9173", "9d9173", "9d9173"),
        trim=("3a2718", "5b3f26", "7d5a36", "7d5a36"),       # the cape's worn hide hem
        inside=("291508", "3a2718", "3a2718", "3a2718"),     # the cape's hide lining
        void=("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
        tunic=("2e3515", "404a1d", "5a6928", "5a6928"),
        sleeve=("2e3515", "404a1d", "5a6928", "5a6928"),
        trouser=("17141f", "3a2718", "5b3f26", "5b3f26"),
        leather=("3a2718", "5b3f26", "7d5a36", "a37c4c"),
        tstrap=("7d5a36", "a37c4c", "c59361", "c59361"),     # the crossed straps
        boot=("17141f", "3a2a22", "5d3b2e", "8a5a42"),
        bracer=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        glove=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        metal=("7d5a36", "a37c4c", "e0b48c", "e0b48c"),
        wood=("3a2718", "5b3f26", "7d5a36", "a37c4c"),
        bowgrip=("9d9173", "cec3aa", "ded4b4", "ded4b4"),
        quiver=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        fletch=("9d9173", "cec3aa", "ded4b4", "ded4b4"),
        shaft=("a89e7f", "a89e7f", "a89e7f", "a89e7f"),
        arrowhead=("ded4b4", "ded4b4", "ded4b4", "ded4b4"),
    ),
    fx=dict(dim2="1e1b0b", dim="43461e", outer="9d9173", mid="cec3aa", core="ded4b4"),
    eyes=None,
    face=None,                                               # the face is lost in the hood's shadow, as in the game's own art
    new_colours={"1f230e", "2e3515", "404a1d", "5a6928"},    # his own hunter greens (darker and richer than the roster's olive)

    hood=dict(w=0.106, h=0.108, depth=0.80, peak=0.036),
    # the Ranger's cape, cut for cut (length, shoulders, hem, folds); only the hem is more worn
    cloak=dict(on=True, open=88.0, hem=0.135, back_drop=0.030, r_sho=(0.190, 0.152), r_hem=(0.236, 0.204),
               notches=[(150, 26, 0.040), (-120, 22, 0.030), (178, 12, 0.026), (-158, 14, 0.034), (112, 12, 0.026)],
               folds=(7, 0.060), trim=0.026),
    mantle=dict(drop=_FUR_DROP, back=0.016, front=0.070, r=(0.212, 0.166), rag=0.030, teeth=10),
    arm_edge=-0.060,      # a dark line round the forearm and hand where they cross the body: the glove is the sleeve's brown
    straps=[dict(slope=-0.55, z=0.578, w=0.026, region="tstrap"), dict(slope=0.55, z=0.578, w=0.026, region="tstrap")],
    belt=dict(buckle=0.024, pouch=False),
    bow=dict(len=0.360, profile=[(0.0, 0.0), (0.30, 0.026), (0.60, 0.078), (0.85, 0.128), (1.0, 0.160)],
             r=(0.031, 0.018), string="ded4b4", grip_len=0.16),
    quiver=dict(foot=(0.085, 0.208, 0.500), mouth=(-0.150, 0.186, 0.778), r=0.046),      # on his back, over the cape
    # "mantle" again: the same region with the fur's own tone thresholds (more of the middle tone, a shadow under it)
    regions=[("tstrap", "tstrap", 1.4, -0.25, 0.60, False), ("mantle", "mantle", 1.0, 0.12, 0.74, True),
             ("furtuft", "furtuft", 2.0, 9.0, 9.0, False), ("furlow", "furlow", 1.0, 9.0, 9.0, False)],
    extra_parts=parts_hunter,
    decals=decals_hunter,
)
