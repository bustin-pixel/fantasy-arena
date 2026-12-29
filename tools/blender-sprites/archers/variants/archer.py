"""THE ARCHER -- the family's base variant. The other three (ranger, hunter, mystic_archer) inherit
every key they do not set from the VARIANT table below, so this file is part of the family's
lock (SHARED.lock): do not edit it for the sake of another variant.

A variant file is run by ../archer.py with the kit in its namespace: math, np, the geometry
helpers (tube, superellipsoid, sweep, loft, ring, band, grid, plate, catmull, merge, moved,
mirrored, rot, unitv, hash1), and -- by the time a hook is called -- FX, project, xform, px_up,
CELL, BOT_ROW, RI. The keys are explained beside each one below; the hooks in the header of ../archer.py.

The archer: the starter bowman. A buckskin hood and cowl, an OPEN, pale face with a dark fringe,
a sleeveless buckskin tunic over bare arms, brown bracers and boots, dark hose, a strap across the
chest to the quiver on his back (gold feathers over the right shoulder), a plain longbow.
"""

VARIANT = dict(
    unit="archer",
    top_row=20,                # where the Archer's own hood point lands (outline row) at body_scale; the feet are on row 72
    # THE FAMILY'S SIZE: px a model unit, the mean of the eight views -- the Rogue's and the Outlaw's body (55.4 and 55.6:
    # the same skeleton in ../rogues/rogue.py), taken at the value that puts the Archer's hood point exactly on row 20.
    # All four variants inherit it, so the four bodies are one size; a variant's own top_row no longer sets its size.
    # (None = the old way: each variant fitted to its own top_row. The archers were 46.2 / 42.2 / 40.8 / 43.8 then.)
    body_scale=51.85,          # 2026-12-24: the same skinny build brought down to the roster's height (was 56.172, the Rogue's body: 53 px tall, read as too tall)
    outline="3e2a00",          # the darkest shade of the unit's own hue (the current archer's own outline)
    line="17141f",             # the line where one hard part stands in front of another
    ramps=dict(                # name -> (shadow, base, light, rim)
        cloak=("3a2718", "5b3f26", "7d5a36", "a37c4c"),      # (no cloak on the archer; the ranger's)
        hood=("7d5a36", "a37c4c", "c59361", "c59361"),
        mantle=("7d5a36", "a37c4c", "c59361", "c59361"),
        lip=("5b3f26", "7d5a36", "a37c4c", "a37c4c"),        # the hood's edge round the face
        trim=None,
        inside=("17141f", "3a2718", "3a2718", "3a2718"),     # the inside of the cowl and the skirt
        void=("17141f", "17141f", "17141f", "17141f"),       # the dark inside the hood, round the face
        face=("b8825e", "e0b48c", "e0b48c", "e0b48c"),
        hair=("3a2718", "5b3f26", "5b3f26", "5b3f26"),
        skin=("8a5a42", "b8825e", "e0b48c", "e0b48c"),       # the bare arms
        tunic=("6f6a55", "a89e7f", "cec3aa", "cec3aa"),
        skirt=None,            # None = the tunic's ramp
        sleeve=("8a5a42", "b8825e", "e0b48c", "e0b48c"),     # the upper arm: bare on the archer
        trouser=("17141f", "241f2e", "2a2636", "453f52"),
        leather=("3a2718", "5b3f26", "7d5a36", "a37c4c"),    # belt, strap
        boot=("3a2a22", "5d3b2e", "8a5a42", "8a5a42"),
        bracer=("3a2a22", "5d3b2e", "8a5a42", "8a5a42"),
        glove=("8a5a42", "b8825e", "e0b48c", "e0b48c"),      # the hands: bare on the archer
        metal=("725b00", "b18e00", "e8bf4c", "e8bf4c"),      # the buckle
        wood=("3a2718", "63350a", "97602b", "c59361"),       # the bow's stave
        bowgrip=("17141f", "241f2e", "2a2636", "2a2636"),
        bownock=None,          # None = the stave's ramp
        quiver=("3a2a22", "5d3b2e", "8a5a42", "8a5a42"),
        fletch=("b18e00", "e8bf4c", "e8bf4c", "e8bf4c"),     # the feathers
        shaft=("ded4b4", "ded4b4", "ded4b4", "ded4b4"),
        arrowhead=("e8bf4c", "e8bf4c", "e8bf4c", "e8bf4c"),
        coat=None,
    ),
    fx=dict(dim2="3e2a00", dim="725b00", outer="b18e00", mid="e8bf4c", core="ded4b4"),
    # eyes: `col` the inner pixel, `out` the outer one; `hot` = (inner, outer) on the release; `dim` as they go out in death.
    # shape: "wide" two pixels side by side | "slant" the outer pixel one row up | "dot" one pixel. None = no eyes drawn.
    eyes=dict(col="17141f", out="17141f", hot=("17141f", "17141f"), dim="3a2718", shape="dot", gap=3),
    face=dict(hair=(0.31, 0.006), c=(0.0, -0.028, 0.100), size=(0.192, 0.190, 0.204), eye_z=0.004),      # an open face in the hood (None = the face is lost in the hood's shadow)
    new_colours=set(),

    # ---- shape
    hood=dict(w=0.122, h=0.122, depth=0.55, peak=0.030, peak_y=0.03, lip=True, rings=None),
    cloak=dict(on=False, open=80.0, top=0.718, hem=0.215, back_drop=0.035,
               r_top=(0.110, 0.094), r_sho=(0.226, 0.172), r_hem=(0.335, 0.258),
               notches=[], folds=(7, 0.060), fold_w=1.9, trim=0.0),
    mantle=dict(on=True, drop=0.052, back=0.030, front=0.016, r=(0.172, 0.138), rag=0.0, teeth=9, trim=0.0),
    coat=None,                 # a robe's skirt from the belt down: dict(hem=z, r=(rx, ry), open=deg, notches=[...], trim=0..1)
    arm_edge=-0.060,      # a dark line round the forearm and hand where they cross the body, as on the Hunter and the Ranger
    straps=[dict(slope=-0.55, z=0.612, w=0.034)],            # across the chest: from his right shoulder (the quiver) to his left hip
    belt=dict(buckle=0.024, pouch=False),
    boots=dict(cuff=0.030),
    # the bow: len = HALF its length; profile = (share of the limb, how far back of the grip the stave is there);
    # r = the stave's radius at the grip and at the tips; flex = how far the tips come back at full draw
    bow=dict(len=0.410, profile=[(0.0, 0.0), (0.30, 0.020), (0.60, 0.066), (0.85, 0.116), (1.0, 0.150)], depth=1.0, flex=0.060,
             r=(0.027, 0.016), string="ded4b4", grip_len=0.10, nock_from=0.92),
    arrow=dict(len=0.41, head_px=2.5, fletch_px=(1.0, 5.0)),      # (px: 2.0 and (1.0, 4.0) at the old, smaller size)
    quiver=dict(on=True, foot=(0.080, 0.118, 0.470), mouth=(-0.150, 0.130, 0.745), r=0.050,
                arrows=((-0.020, 0.010, 0.060), (0.022, 0.000, 0.050), (0.000, -0.018, 0.085))),
    # THE HOLD (model space as he stands, -Y = where he faces; ONE for all eight views): the bow hand's grip, the stave's
    # direction, the way the belly faces; the string hand; the shoulders' turn (- = the bow shoulder leads); the stance.
    carry=dict(grip=(0.080, -0.330, 0.570), up=(0.15, -0.35, 0.92), belly=(0.55, -0.83, 0.0), right=(-0.150, 0.050, 0.445),
               yaw=-35.0, feet=((0.070, -0.070, 0.0, 4.0, 0.0), (-0.085, 0.055, 0.0, -42.0, 0.0))),
    aim=dict(grip=(0.0, -0.405, 0.668), up=(-0.342, 0.0, 0.940)),     # model space: the full draw; the bow canted 20 degrees, its upper limb to his right
    walk=dict(bob=[-1, -1, 0, 0, -1, -1, 0, 0], stride=0.145, lean=3.0, swing=0.050, lift=0.062, y=0.0),
    # the walking shot (the attack over the walk's legs; ../archer.py, THE WALKING SHOT). step = the share of the stance's
    # own length (or of the walk's stride, if that is shorter) each foot travels; trail = the share of the walk's rearward
    # trail the cloak / coat keeps; sway = the share of the walk's sway. Optional: stride, y (the step's middle), lift.
    walk_attack=dict(step=0.8, trail=0.3, sway=1.6),
    lay=(0.50, 0.26, 0.0),     # the bow on the ground: along the body, beside it on the camera's side, its skew
    regions=[],                # extra shading regions: (name, ramp, vote weight, t0, t1, rim?)
    extra_parts=None,          # -> [(name, geometry, region, follow)], follow in "pelvis" | "torso" | "head" | "bow" | "halo"
    decals=None,               # (names, rest, reg) -> reg: marks painted in rest space
    channels=None,             # (C, anim, f, view_deg) -> C: nudge a frame's pose channels
    ambient=None,              # (fx, P, C): idle / walk
    attack=None,               # (fx, P, C): the attack's flavour
    death=None,                # (fx, P, C): the death's flavour
)
