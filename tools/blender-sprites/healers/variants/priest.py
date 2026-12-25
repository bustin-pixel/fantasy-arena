"""THE PRIEST (unit id `priest`, epic) -- slimmer, paler, holier.

Everything that tells him from the Cleric is in this table; the body, the rig, the poses and the shading are
healer.py's and are the same for both. What makes him the Priest: he is NARROW and a little taller; a pale HOOD with
a shoulder cape instead of a cap and bare head; a thin gold HALO floating level over the hood (it follows him a frame
late, glints once a loop, and goes out when he dies); white-ivory cloth with a cool white stole down the front and a
small red-and-gold cross on the chest; a short dark beard; a DARK wooden crozier whose head is a closed RING.
"""

VARIANT = dict(
    unit="priest",
    scale=42.0,                 # px per model unit
    outline="211911",           # the current Priest's own outline
    deep="7c6c4f",              # the robe's fourth, deepest tone
    t_deep=-0.46, panel_t0=-0.25, panel_t1=9.0,
    ramps=dict(  # shadow, base, light, rim / glow
        robe=("ac9c81", "d5c9b3", "e6dfc4", "dde3ec"),
        panel=("b4bdc9", "dde3ec", "dde3ec", "dde3ec"),
        trim=("7d5a36", "a37c4c", "e3c06f", "e3c06f"),
        cross=("ad2c25", "ad2c25", "e3c06f", "e3c06f"),      # the upright is red, the arms are gold
        hood=("ac9c81", "d5c9b3", "e6dfc4", "dde3ec"),
        inside=("4f3f2a", "4f3f2a", "4f3f2a", "4f3f2a"),
        cap=("ac9c81", "d5c9b3", "e6dfc4", "dde3ec"),        # (no cap: unused)
        hair=("211911", "3a2718", "5b3f26", "5b3f26"),
        skin=("8a5a42", "b8825e", "e0b48c", "e0b48c"),
        wood=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        gold=("7d5a36", "a37c4c", "e3c06f", "ffe08a"),
        gleam=("dde3ec", "dde3ec", "dde3ec", "dde3ec"),
        halo=("b08d3a", "e3c06f", "ffe08a", "ffe08a"),
        rope=("7d5a36", "a37c4c", "e3c06f", "e3c06f"),
        boot=("241f2e", "332c3f", "453f52", "453f52"),
    ),
    fx=dict(halo="e3c06f", halo2="b08d3a", ray="e3c06f", hot="ffe08a", core="dde3ec", white="dde3ec"),
    new_colours=("ffe08a", "e6dfc4"),    # the unit's accent and its body colour in src/data/units.ts
    build=dict(wide=0.86, tall=0.0, belly=0.0, hunch=1.0, shoulder=0.90),
    skirt=dict(rx0=0.172, rx1=0.262, ry0=0.150, ry1=0.228, fold=0.070, front_lift=0.022, curve=1.0),
    sleeve=0.98, cuff=0.112, hand=1.12,
    head=dict(
        beard=[(0.590, 0.014, 0.012, 0.0, -0.188), (0.620, 0.060, 0.038, 0.0, -0.194), (0.662, 0.094, 0.058, 0.0, -0.166),
               (0.696, 0.090, 0.052, 0.0, -0.140)],
        stache=False,
        # y, rx, rz, cz, shear: a close, rounded hood (no tail), with a lip round the face
        hood=[(0.262, 0.010, 0.010, 0.690, 0.0), (0.246, 0.050, 0.046, 0.740, 0.0), (0.200, 0.100, 0.100, 0.800, 0.0),
              (0.120, 0.146, 0.166, 0.830, 0.0),
              (0.040, 0.166, 0.190, 0.826, 0.0), (-0.050, 0.172, 0.196, 0.812, 0.0), (-0.115, 0.170, 0.190, 0.800, -0.05),
              (-0.158, 0.164, 0.180, 0.790, -0.08),      # the lip's outer edge
              (-0.164, 0.132, 0.138, 0.779, -0.08)],     # ... its inner edge: the band that catches the light
        hollow=[(-0.164, 0.132, 0.138, 0.779, -0.08), (-0.100, 0.136, 0.140, 0.782, 0.0), (0.040, 0.105, 0.105, 0.786, 0.0)],
    ),
    cape=None,     # (dict(drop=, back=, rx=, ry=) gives the hood a shoulder cape; tried, and it stacked him like a snowman from behind)
    halo=dict(z=1.105, y=0.000, R=0.122, r=0.021),
    staff=dict(r=0.023, top=0.335, bands=[(0.312, 0.020)],
               crook=dict(region="gold", cx=0.0, cz=0.116, a0=-90.0, a1=270.0, r0=0.098, r1=0.098, th0=0.025, th1=0.025)),
    decals=dict(panel=dict(w=0.066, z0=0.050, back=False),
                cross=dict(z=0.500, t=0.014, up=0.046, down=0.062, arm=0.042, two=True),
                hem=(0.86, 0.94)),
    pose=dict(grip_x=-0.390, lh=(0.170, -0.215, 0.440), shift=0.0, idle_roll=0.0),
    glint_w=0.075,
)
