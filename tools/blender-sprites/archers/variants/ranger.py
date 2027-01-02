"""THE RANGER -- the archer's body in a deep forest-green cowl and a long dark cloak.

What sets him apart at a glance: the LONG CLOAK down to his calves, the face lost in the hood's
shadow (no eyes), a leather satchel on his right hip, pale feathers over the shoulder, and a taller
recurve bow (the tips curl forward). Brooding: nothing on him is bright. His body is the family's size
(body_scale in variants/archer.py); his hood's point lands on row 19 or 20.
"""


def parts_ranger():
    """A leather satchel on his right hip in front (clear of the string hand), with its flap."""
    bag = superellipsoid(0.104, 0.070, 0.104, 0.7, 0.7, U=10, V=6, c=(-0.108, -0.098, 0.418))
    flap = superellipsoid(0.112, 0.078, 0.052, 0.7, 0.7, U=10, V=4, c=(-0.108, -0.100, 0.452))
    return [("satchel", bag, "leather", "pelvis"), ("satchflap", flap, "bracer", "pelvis")]


VARIANT = dict(
    unit="ranger",
    # (no top_row: the size is the family's body_scale. Before the resize he was fitted to top_row=32, 42.2 px a unit.)
    outline="291508",
    line="0d0b12",
    ramps=dict(
        cloak=("1b1f1a", "2c3023", "3d4d37", "4e654a"),
        hood=("1b1f1a", "2c3023", "3d4d37", "4e654a"),
        mantle=("2c3023", "3d4d37", "4e654a", "4e654a"),
        lip=("2c3023", "3d4d37", "4e654a", "4e654a"),
        inside=("0d0b12", "17141f", "17141f", "17141f"),
        void=("0d0b12", "0d0b12", "0d0b12", "0d0b12"),
        tunic=("5b3f26", "7d5a36", "a37c4c", "a37c4c"),
        sleeve=("1b1f1a", "2c3023", "3d4d37", "3d4d37"),
        trouser=("0d0b12", "17141f", "241f2e", "2a2636"),
        leather=("291508", "3a2718", "5b3f26", "7d5a36"),
        boot=("17141f", "3a2718", "5b3f26", "5b3f26"),
        bracer=("3a2a22", "5d3b2e", "8a5a42", "8a5a42"),
        glove=("8a5a42", "b8825e", "e0b48c", "e0b48c"),      # bare hands
        metal=("241f2e", "453f52", "4a4f5c", "4a4f5c"),      # dull steel
        wood=("291508", "63350a", "97602b", "97602b"),
        quiver=("291508", "3a2718", "5b3f26", "5b3f26"),
        fletch=("a37c4c", "c59361", "e0b48c", "e0b48c"),
        shaft=("c59361", "c59361", "c59361", "c59361"),
        arrowhead=("e0b48c", "e0b48c", "e0b48c", "e0b48c"),
    ),
    fx=dict(dim2="291508", dim="3a2718", outer="a37c4c", mid="c59361", core="e0b48c"),
    eyes=None,
    face=None,
    new_colours={"1b1f1a", "3d4d37"},                         # the two greens between the cloak's own tones

    hood=dict(w=0.106, h=0.114, depth=1.0, peak=0.050),
    cloak=dict(on=True, open=88.0, hem=0.135, back_drop=0.030, r_sho=(0.190, 0.152), r_hem=(0.236, 0.204),
               notches=[(150, 26, 0.040), (-120, 22, 0.030)], folds=(7, 0.060)),
    mantle=dict(drop=0.066, back=0.030, front=0.018, r=(0.170, 0.136), rag=0.35, teeth=7),
    arm_edge=-0.060,      # a dark line round the forearm and hand where they cross the body, as on the Hunter
    straps=[dict(slope=0.55, z=0.612, w=0.032)],              # the satchel's strap: from his left shoulder to his right hip
    belt=dict(buckle=0.020, pouch=False),
    bow=dict(len=0.455, profile=[(0.0, 0.0), (0.26, 0.030), (0.56, 0.100), (0.80, 0.160), (0.93, 0.162), (1.0, 0.118)],
             flex=0.050, r=(0.026, 0.015), string="a89e7f"),
    quiver=dict(foot=(0.085, 0.208, 0.500), mouth=(-0.150, 0.186, 0.778), r=0.046),      # on his back, over the cloak
    extra_parts=parts_ranger,
)
