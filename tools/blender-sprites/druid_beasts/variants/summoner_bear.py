"""The Druid's BEAR FORM (unit id summoner_bear): a massive dark-brown bear on all fours.
A table for ../beast.py. Units: 1.0 is about the height of the shoulder hump. Forward is -Y, his left is +X.
Whatever is not set here, beast.py has a default for."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)

V = dict(
    id="summoner_bear",
    s_px=36.8,                      # sprite pixels per unit
    centre_y=-0.22,                 # the body-space y that stands on x = 40 (a little ahead of the middle of the paws: the head hangs in front)
    current=dict(se=((25, 72), (9, 62)), ne=((25, 72), (20, 61))),     # the sprite the game has now: rows, cols (measured)
    outline="241712",
    ramps=dict(  # shadow, base, light, highlight
        fur=("3a2718", "5b3f26", "7d5a36", "a37c4c"),
        furdk=("25170f", "3a2718", "5b3f26", "7d5a36"),
        furdp=("17141f", "241f2e", "3a2718", "5b3f26"),          # the limbs: the current sprite's near-black
        pale=("8a5a42", "b8825e", "e1c4b2", "e1c4b2"),
        nose=("0d0b12", "17141f", "332c3f", "332c3f"),
        claw=("98909f", "b4bdc9", "dde3ec", "dde3ec"),
        mouth=("5d3b2e", "5d3b2e", "5d3b2e", "5d3b2e"),
        teeth=("a89e7f", "ded4b4", "ded4b4", "ded4b4"),
        earin=("241f2e", "241f2e", "241f2e", "241f2e"),
    ),
    eye=("0d0b12", "a37c4c"),           # the eye's pixel, and the dimmer one beside it (None: a single pixel)
    trail=("7d5a36", "b4bdc9", "dde3ec"),
    # ---- the spine
    hip=(0.36, 0.65), sho=(-0.30, 0.69), zc=0.67, lie_z=0.29,
    trunk=[(-0.34, 0.08, 0.09, -0.04), (-0.26, 0.22, 0.21, -0.01), (-0.08, 0.30, 0.275, 0.01), (0.25, 0.32, 0.285, 0.01),
           (0.60, 0.325, 0.29, 0.02), (0.90, 0.33, 0.31, 0.04), (1.10, 0.30, 0.29, 0.03), (1.20, 0.21, 0.21, 0.00),
           (1.26, 0.08, 0.09, -0.03)],
    trunk_n=2.25,
    lumps=[  # rigid masses: name, frame (P pelvis, C chest, H head, J jaw, E ears), kind, ..., region, group
        dict(name="hump", on="C", size=(0.46, 0.42, 0.30), at=(0.0, 0.05, 0.265), reg="fur", grp="body"),
        dict(name="tailstub", on="P", size=(0.12, 0.12, 0.12), at=(0.0, 0.265, 0.07), reg="fur", grp="body", caster=False),
        # the head (origin: the middle of the skull)
        dict(name="skull", on="H", size=(0.52, 0.42, 0.42), at=(0.0, 0.0, 0.03), n=(0.9, 0.9), reg="fur", grp="head"),
        dict(name="brow", on="H", sym=True, kind="cone", path=[(0.215, -0.125, 0.125), (0.12, -0.19, 0.095), (0.035, -0.215, 0.050)], r=(0.040, 0.034),
             reg="furdk", grp="head", caster=False),
        dict(name="muzzle", on="H", size=(0.225, 0.21, 0.175), at=(0.0, -0.225, -0.05), reg="pale", grp="head", caster=False),
        dict(name="nose", on="H", size=(0.10, 0.07, 0.075), at=(0.0, -0.325, -0.012), reg="nose", grp="head", caster=False),
        dict(name="jaw", on="J", size=(0.18, 0.20, 0.085), at=(0.0, -0.205, -0.14), reg="pale", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.14, 0.16, 0.03), at=(0.0, -0.215, -0.105), reg="mouth", grp="jaw", caster=False),
        dict(name="ear", on="E", sym=True, size=(0.17, 0.12, 0.17), at=(0.205, 0.04, 0.235), reg="furdk", grp="ear", caster=False),
        dict(name="fang_u", on="H", sym=True, kind="cone", path=[(0.060, -0.290, -0.110), (0.062, -0.295, -0.170)], r=(0.022, 0.008),
             reg="teeth", grp="head", caster=False),
        dict(name="fang_d", on="J", sym=True, kind="cone", path=[(0.052, -0.275, -0.115), (0.054, -0.280, -0.065)], r=(0.018, 0.007),
             reg="teeth", grp="jaw", caster=False),
    ],
    head_at=(0.0, -0.40, -0.11), head_pitch=3.0, head_scale=1.20, jaw_rest=9.0,
    tones=dict(fur=(0.06, 0.72, 9.0), furdk=(0.06, 0.70, 9.0)),          # the head's pivot, from the chest pivot
    jaw_at=(0.0, -0.09, -0.115), ear_at=(0.18, 0.04, 0.16),
    eyes=((0.130, -0.185, 0.018), (0.7, -1.0, 0.2)),      # the left eye (head space) and which way it looks; the right is mirrored
    neck=dict(at=(0.0, -0.08, 0.03), d0=(0.0, -1.0, -0.30), to=(0.0, 0.10, 0.02), d1=(0.0, -1.0, -0.40),
              secs=[(-0.5, 0.27, 0.28, 0.0), (0.0, 0.275, 0.28, 0.0), (0.5, 0.255, 0.25, 0.0), (1.0, 0.205, 0.19, 0.0), (1.5, 0.13, 0.12, 0.0)]),
    tail=None,
    # ---- the legs (tubes hang down -Z from the joint: z, half-width, half-depth)
    fore=dict(joint=(0.215, 0.02, -0.07), ua=0.31, fa=0.29, wrist=(0.0, 0.03, 0.08), pole=(0.10, 1.0, 0.0),
              ua_sec=[(0.07, 0.13, 0.17), (0.0, 0.158, 0.195), (-0.15, 0.142, 0.158), (-0.31, 0.122, 0.128)],
              fa_sec=[(0.02, 0.120, 0.122), (-0.13, 0.120, 0.122), (-0.29, 0.108, 0.112)],
              paw=dict(size=(0.235, 0.28, 0.12), at=(0.0, -0.045, 0.06)),
              claws=[((x, -0.165, 0.050), (x * 1.08, -0.232, 0.014)) for x in (-0.072, 0.0, 0.072)], claw_r=(0.024, 0.009),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    hind=dict(joint=(0.21, 0.0, -0.05), ua=0.30, fa=0.28, wrist=(0.0, 0.09, 0.08), pole=(0.08, -1.0, 0.30),
              ua_sec=[(0.08, 0.15, 0.21), (0.0, 0.185, 0.25), (-0.14, 0.158, 0.19), (-0.30, 0.128, 0.138)],
              fa_sec=[(0.02, 0.122, 0.13), (-0.13, 0.114, 0.118), (-0.28, 0.102, 0.106)],
              paw=dict(size=(0.225, 0.32, 0.12), at=(0.0, -0.03, 0.06)),
              claws=[((x, -0.170, 0.050), (x * 1.08, -0.236, 0.014)) for x in (-0.070, 0.0, 0.070)], claw_r=(0.022, 0.009),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    # x, y, toe-out (degrees; a bear's forepaws turn IN)
    paws=dict(fl=(0.235, -0.33, -8.0), fr=(-0.235, -0.28, 8.0), hl=(0.230, 0.345, 6.0), hr=(-0.230, 0.405, -6.0)),
    gaps=dict(leg_body=0.050, head_body=0.045),
    # ---- the clips: eight frames of channels each (see beast.py: apply)
    # idle: slow breathing in the flank, the chest up a pixel; he shifts his weight; a huff on 5-6
    idle=[dict(breath=b, c_z=u, head=(0.0, 0.0, 0.0), bx=0.012 * _S(f / 8), c=(0.0, 0.0, 1.2 * _S(f / 8)), h=(0.0, hp, 0.0), jaw=j)
          for f, (b, u, hp, j) in enumerate([(0.0, 0, 0, 0), (0.3, 0, 0, 0), (0.8, 1, 0, 0), (1.0, 1, 0, 0), (1.0, 1, 1, 0),
                                             (0.7, 1, 4, 7), (0.3, 0, 3, 5), (0.0, 0, 1, 0)])],
    # walk: a slow four-beat lumber, each paw landing on its own beat: LH 0, LF 2, RH 4, RF 6
    gait=dict(duty=0.68, stride=0.30, lift=0.10, flex=36.0, phase=dict(hl=0.0, fl=0.25, hr=0.5, fr=0.75), hind_fwd=0.0),
    walk=[dict(c_z=cz, p_z=pz, bx=0.030 * math.cos(2 * math.pi * (f - 1.7) / 8),
               c=(3.0 * math.cos(2 * math.pi * (f - 0.7) / 8), 0.0, 3.5 * math.cos(2 * math.pi * (f - 1.7) / 8)),
               p=(-2.5 * math.cos(2 * math.pi * (f - 2.7) / 8), 0.0, -3.0 * math.cos(2 * math.pi * (f - 0.7) / 8)),
               head=(0.012 * math.cos(2 * math.pi * (f - 2.7) / 8), 0.0, hz * 0.027), h=(4.0 * math.cos(2 * math.pi * (f - 2.2) / 8), hpt, 0.0))
          for f, (cz, pz, hz, hpt) in enumerate([(1, 0, 0, 0), (1, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2),
                                                 (1, 0, -1, 0), (1, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2)])],
    # attack: he half-rears and brings the RIGHT forepaw down in a heavy swipe; the blow is frame 3. The hind paws never move.
    attack=[
        None,
        # 1 the weight goes back on to the haunches, the forequarters start up, the right paw leaves the ground
        dict(rise=11, by=0.020, bx=0.012, p=(0, -5, 0), c=(-4, 0, -2), head=(0.0, 0.01, 0.02), h=(0, -4, 0), jaw=8,
             paws=dict(fr=(-0.04, 0.02, 0.30, 34), fl=(0.0, 0.01, 0.05, 20))),
        # 2 half reared: the chest high, the head up and roaring, the right paw cocked above his head, the left hanging
        dict(rise=33, by=0.045, bx=0.018, p=(0, -14, 0), c=(-10, 0, -6), head=(0.0, 0.02, 0.03), h=(5, 6, 0), jaw=26,
             paws=dict(fr=(-0.13, -0.16, 1.24, -55), fl=(-0.03, -0.05, 0.52, 38))),
        # 3 THE BLOW: still up on his haunches, roaring, he brings the right paw down and across to the middle in front of him, the arm straight
        dict(rise=17, by=0.020, bx=0.006, p=(0, -7, 0), c=(8, 3, 5), head=(0.03, 0.0, 0.02), h=(-6, 2, 0), jaw=30,
             paws=dict(fr=(0.10, -0.45, 0.41, 35), fl=(0.0, 0.0, 0.16, 24)), trail=1),
        # 4 he drops on to it: the paw on the ground, his weight on it: held
        dict(rise=0, by=-0.010, bz=-2, p=(0, 2, 0), c=(10, 7, 4), c_y=-0.03, head=(0.04, -0.03, -0.03), h=(-8, 8, 0), jaw=16,
             paws=dict(fr=(0.10, -0.31, 0.0, 0), fl=(0.0, 0.0, 0.0, 0))),
        dict(rise=2, by=0.0, bz=-1, p=(0, 0, 0), c=(5, 3, 2), head=(0.02, -0.015, -0.01), h=(-4, 4, 0), jaw=7,
             paws=dict(fr=(0.06, -0.17, 0.05, 16), fl=(0.0, 0.0, 0.0, 0))),
        dict(rise=1, c=(1, 0, 0), head=(0.0, 0.0, 0.0), h=(0, 1, 0), jaw=0, paws=dict(fr=(0.02, -0.05, 0.035, 8))),
        None,
    ],
    trail_bulge=(-0.10, -0.42, 0.20),
    # death: struck, the legs give, he rolls onto his side and lies still
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -4, 4), h=(6, -12, 5), jaw=14),
        dict(bzu=-0.16, c=(0, 3, -3), p=(0, 0, 3), h=(4, 6, 3), jaw=10, fall=0.10, free=0.15),
        dict(bzu=-0.24, c=(0, 2, 0), h=(0, 10, 0), jaw=8, fall=0.36, free=0.5),
        dict(bzu=-0.28, h=(0, 12, 0), jaw=6, fall=0.72, free=0.9, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=5, fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=5, fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.28, h=(0, 14, 0), jaw=5, fall=1.0, free=1.0, blink=1),
    ],
    # where the paws lie when he is down (from the joint; x is towards the side he lies on): down-side fore, hind; up-side fore, hind
    limp=dict(down_f=(0.03, -0.14, -0.50, 35), down_h=(0.03, -0.10, -0.50, 30), up_f=(0.40, -0.20, -0.36, 40), up_h=(0.40, -0.14, -0.36, 35)),
    dead_head=(0.10, -0.03, -0.05),
    turn={0: 38.0, 180: -38.0},      # he turns a little as he goes down, where he would otherwise lie end-on to the camera
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space."""
    # a dark-brown bear: only his face, the mane of his neck and the grizzled top of his shoulders are the lighter brown
    tr = names == "trunk"                    # x across, y along (0 at the hips, 1 at the shoulders), z up from the middle
    reg[tr & ~((y > 0.50) & (z > 0.13 + 0.25 * np.clip(0.8 - y, 0, 1)))] = R["furdk"]
    nk = names == "neck"
    reg[nk & (z < 0.02)] = R["furdk"]
    ear = (names == "ear_l") | (names == "ear_r")
    reg[ear & (y < 0.0) & (np.hypot(np.abs(x) - 0.205, z - 0.235) < 0.048)] = R["earin"]
    return reg
