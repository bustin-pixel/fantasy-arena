"""THE ROGUE -- the family's base variant. The other three (outlaw, assassin, trickster) inherit
every key they do not set from the VARIANT table below, so this file is part of the family's
lock (SHARED.lock): do not edit it for the sake of another variant.

A variant file is run by ../rogue.py with the kit in its namespace: math, np, the geometry
helpers (tube, superellipsoid, sweep, loft, ring, band, grid, plate, catmull, merge, moved,
mirrored, rot, unitv, hash1), and -- by the time a hook is called -- FX, project, xform, px_up,
CELL, BOT_ROW, RI. See ../FAMILY-NOTES.md for every key and hook.

The rogue: a slim hooded figure in a dark poison-green cloak with a ragged hem, brown
leathers, a strap across the chest, two curved daggers held point-down, yellow-lime eyes in the
dark of the hood, a vial of venom at the belt. Venom: a drop falls from the right blade now
and then; the slash throws a few drops off both.
"""


# ------------------------------------------------------------------ hooks ----
def ambient_rogue(fx, P, C):
    """A drop of venom gathers at the point of the right dagger and falls. Loop: 8 frames; nothing on frame 0."""
    if not C["calm"] or C["anim"] not in ("idle", "walk") or not fx.seen(P["tip_r"]):
        return
    x, y = fx.at(P["tip_r"])
    f = C["f"]
    if f == 2:
        fx.px(x, y + 1, FX.MID, front=True)
    elif f == 3:
        fx.px(x, y + 2, FX.MID, front=True)
        fx.px(x, y + 1, FX.OUTER, front=True)
    elif f == 4:
        fx.px(x, y + 4, FX.MID, front=True)
    elif f == 5:
        fx.px(x, y + 7, FX.OUTER, front=True)


def attack_rogue(fx, P, C):
    """Venom thrown off both blades as they cut: three drops beyond each point on the hit, two more the frame after."""
    f = C["f"]
    if f not in (3, 4):
        return
    cx, cy = fx.at(P["chest"])
    for tip, seed in ((P["tip_r"], 1), (P["tip_l"], 5)):
        x, y = fx.at(tip)
        dx, dy = x - cx, y - cy
        n = max(math.hypot(dx, dy), 1.0)
        ux, uy = dx / n, dy / n
        if f == 3:
            for k, (d, s) in enumerate(((3, 0.0), (5, 1.4), (6, -1.5))):
                fx.px(round(x + ux * d - uy * s), round(y + uy * d + ux * s), FX.MID if k < 2 else FX.OUTER)
        else:
            for k, (d, s) in enumerate(((6, 0.8), (9, -1.2))):
                fx.px(round(x + ux * d - uy * s), round(y + uy * d + ux * s) + 1, FX.OUTER if k == 0 else FX.DIM)


def parts_rogue():
    """A vial of venom hung from the belt, on his right hip in front."""
    glass = superellipsoid(0.044, 0.044, 0.070, 0.8, 0.8, U=8, V=6, c=(-0.096, -0.082, 0.442))
    cork = superellipsoid(0.030, 0.030, 0.024, U=8, V=4, c=(-0.096, -0.082, 0.482))
    return [("vial", glass, "venom", "pelvis"), ("cork", cork, "leather", "pelvis")]


# ------------------------------------------------------------------ table ----
VARIANT = dict(
    unit="rogue",
    top_row=24,                # (since the family was resized 2026-12-24; the strips in the game were made at it)  # the hood's point in the game's current se still (outline row); the feet are on row 72
    outline="111d1e",          # the darkest shade of the unit's own hue (the current rogue's own dark green)
    line="0d0b12",             # the line where one hard part stands in front of another
    ramps=dict(                # name -> (shadow, base, light, rim)
        cloak=("15292a", "223d3b", "2f5550", "5f8f7c"),
        hood=None,             # None = the cloak's ramp
        mantle=None,           # None = the cloak's ramp
        lip=("223d3b", "2f5550", "3f6c62", "5f8f7c"),        # the hood's edge round the face
        trim=None,             # the band at the cloak's hem and the mantle's edge; None = no band
        inside=("0d0b12", "15292a", "15292a", "15292a"),     # the inside of the cloak
        void=("0d0b12", "0d0b12", "0d0b12", "0d0b12"),       # the face in the hood
        tunic=("17141f", "241f2e", "362b26", "4f3f2a"),
        sleeve=("17141f", "241f2e", "2a2636", "453f52"),
        trouser=("17141f", "241f2e", "2a2636", "453f52"),
        leather=("3a2718", "5b3f26", "7d5a36", "a37c4c"),    # belt, strap, bracers, pouch
        boot=("211911", "3a2718", "5b3f26", "7d5a36"),
        bracer=("211911", "3a2718", "5b3f26", "7d5a36"),     # None = the leather's ramp
        glove=("3a2718", "5b3f26", "7d5a36", "a37c4c"),
        metal=("7b551c", "b08d3a", "e3c06f", "e3c06f"),      # buckle, clasp, guards, pommels
        blade=("667080", "8d97a6", "b4bdc9", "dde3ec"),
        edge=("8d97a6", "b4bdc9", "dde3ec", "dde3ec"),
        wrap=("17141f", "241f2e", "241f2e", "241f2e"),       # the daggers' grips
        coat=None,             # the coat's skirt (only where `coat` is set); None = the cloak's ramp
        venom=("646100", "84cc16", "b9d334", "b9d334"),      # (the rogue's own: the vial)
    ),
    fx=dict(dim2="2e3100", dim="646100", outer="84cc16", mid="b9d334", core="dde3ec"),
    # eyes: `col` the inner pixel, `out` the outer one; `hot` = (inner, outer) on the blow; `dim` as they go out in death.
    # shape: "wide" two pixels side by side | "slant" the outer pixel one row up | "dot" one pixel.
    eyes=dict(col="b9d334", out="84cc16", hot=("dde3ec", "b9d334"), dim="646100", shape="wide", gap=3),
    trail=("646100", "84cc16", "b4bdc9", "dde3ec"),          # the slash's smear, oldest end to the blade
    new_colours={"15292a", "223d3b", "2f5550", "3f6c62", "5f8f7c", "84cc16"},    # not in the roster's master palette, on purpose (84cc16 = the unit's accent)

    # ---- shape
    hood=dict(w=0.128, h=0.126, depth=0.94, peak=0.078, peak_y=0.0, lip=True, rings=None),
    cloak=dict(on=True, open=40.0, top=0.718, hem=0.215, back_drop=0.035,
               r_top=(0.110, 0.094), r_sho=(0.226, 0.172), r_hem=(0.335, 0.258),
               notches=[(70, 7, 0.045), (86, 8, 0.075), (104, 7, 0.040), (126, 10, 0.095), (150, 8, 0.050), (172, 9, 0.085),
                        (-164, 8, 0.045), (-142, 10, 0.100), (-118, 7, 0.040), (-98, 9, 0.080), (-78, 7, 0.045)],
               folds=(7, 0.060), fold_w=1.9, trim=0.0),
    mantle=dict(on=True, drop=0.105, back=0.045, front=0.020, r=(0.246, 0.186), rag=0.034, teeth=9, trim=0.0),
    coat=None,                 # a coat's skirt from the belt down: dict(hem=z, r=(rx, ry), open=deg, notches=[...], trim=0..1)
    strap=dict(on=True, slope=-0.55, z=0.612, w=0.034),      # across the chest: from his right shoulder to his left hip
    belt=dict(buckle=0.024, pouch=True),
    boots=dict(cuff=0.030),
    # daggers: len = blade length, w = half width, curve = how far the point sweeps back, guard = the cross-guard's length;
    # up = where the blade starts above the fist's centre (the guard sits there: clear of the hand, so that the hand is seen to close
    # round a grip), guard_h = how thick the guard is, guard_reg = its shading region ("metal").
    dagger=dict(len=0.205, w=0.024, curve=0.014, guard=0.112, pommel=0.022, grip=0.045, up=0.054, guard_h=0.028),
    dagger_l=dict(),           # what differs in the LEFT hand's dagger (it stays in the left hand in all eight views)
    carry=dict(),              # per view angle: dict(R=(G, A, show), L=(G, A, show)) -- overrides rogue.py's CARRY
    regions=[("venom", "venom", 1.6, -0.20, 0.45, False)],   # extra shading regions: (name, ramp, vote weight, t0, t1, rim?)
    extra_parts=parts_rogue,   # -> [(name, geometry, region, follow)], follow in "pelvis" | "torso" | "head" | "dag_r" | "dag_l"
    decals=None,               # (names, rest, reg) -> reg: marks painted in rest space
    channels=None,             # (C, anim, f, view_deg) -> C: nudge a frame's pose channels
    ambient=ambient_rogue,     # (fx, P, C): idle / walk
    attack=attack_rogue,       # (fx, P, C): the attack's flavour (the smear itself is shared)
    death=None,                # (fx, P, C): the death's flavour
)
