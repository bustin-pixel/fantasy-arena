"""THE CLERIC (unit id `healer`, rare) -- a stout, bearded village priest in gold-ochre.

Everything that tells him from the Priest is in this table; the body, the rig, the poses and the shading are
healer.py's and are the same for both. What makes him the Cleric: he is WIDE and short, with a paunch; a flat pale
cap with a wide brim sits on his bare head like a halo; a full brown beard; a pale scapular down his front and his
back, a cross on each; a rope belt with its ends hanging; big brown boots; a crozier whose head is a GOLDEN CROOK.
"""

VARIANT = dict(
    unit="healer",
    scale=45.0,                 # px per model unit
    outline="2a1500",           # the current Cleric's own outline: the darkest shade of his gold
    deep="5d3900",              # the robe's fourth, deepest tone
    ramps=dict(  # shadow, base, light, rim / glow
        robe=("926500", "c7943b", "ebc483", "ebc483"),
        panel=("a89e7f", "ded4b4", "ded4b4", "ded4b4"),
        trim=("5d3900", "926500", "c7943b", "c7943b"),
        cross=("926500", "c7943b", "c7943b", "c7943b"),
        hood=("926500", "c7943b", "ebc483", "fde68a"),       # (no hood: unused)
        inside=("17141f", "17141f", "17141f", "17141f"),
        cap=("ebc483", "ded4b4", "dde3ec", "dde3ec"),
        hair=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        skin=("8a5a42", "b8825e", "e0b48c", "e0b48c"),
        wood=("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
        gold=("926500", "c7943b", "ebc483", "fde68a"),
        gleam=("fde68a", "fde68a", "fde68a", "fde68a"),
        halo=("926500", "c7943b", "ebc483", "fde68a"),       # (no halo: unused)
        rope=("5b3f26", "7d5a36", "a37c4c", "a37c4c"),
        boot=("3a2718", "5d3b2e", "8a5a42", "8a5a42"),
    ),
    fx=dict(halo="c7943b", halo2="926500", ray="ebc483", hot="fde68a", core="dde3ec", white="dde3ec"),
    new_colours=("fde68a",),    # the unit's accent in src/data/units.ts
    build=dict(wide=1.12, tall=-0.015, belly=0.16, hunch=2.0),
    skirt=dict(rx0=0.232, rx1=0.318, ry0=0.200, ry1=0.276, fold=0.060, front_lift=0.066, curve=0.8),
    boot=1.18,
    sleeve=1.06, cuff=0.106, hand=1.15,
    head=dict(
        # (z, rx, ry, cx, cy): a full, bushy beard down onto the chest
        beard=[(0.548, 0.016, 0.014, 0.0, -0.205), (0.578, 0.080, 0.046, 0.0, -0.218), (0.625, 0.124, 0.072, 0.0, -0.204),
               (0.668, 0.134, 0.084, 0.0, -0.166), (0.704, 0.112, 0.070, 0.0, -0.136)],
        hair=((0.312, 0.300, 0.280), (0.0, 0.040, 0.020)),
        cap=dict(z=0.126, crown=0.112, h=0.030, brim=0.186, th=0.022, shine=(-0.030, -0.010, 0.085)),
    ),
    staff=dict(r=0.024, top=0.330, bands=[(0.305, 0.022), (-0.200, 0.016)],
               crook=dict(region="gold", cx=0.0, cz=0.107, a0=-90.0, a1=215.0, r0=0.092, r1=0.078, th0=0.034, th1=0.026)),
    decals=dict(panel=dict(w=0.098, z0=0.085, back=True),
                cross=dict(z=0.492, t=0.015, up=0.046, down=0.062, arm=0.046, back=True),
                rope_end=dict(x=(0.118, 0.150), w=0.011, z0=0.255)),
    pose=dict(grip_x=-0.430, lh=(0.215, -0.235, 0.425), shift=0.007, idle_roll=1.0, feet_y=-0.190),
    glint_w=0.10,
)
