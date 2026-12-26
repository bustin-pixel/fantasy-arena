"""The Wilds' GRIZZLY (unit id grizzly): a wild brown bear, up on his toes and looking for a fight.
A table for ../beast.py, started from druid_beasts/variants/summoner_bear.py. Units: 1.0 is about the height of the DRUID's bear's
shoulder; forward is -Y, his left is +X.
What sets him apart from the Druid's bear: the coat is tawny and shaggy (tufts), not smooth and dark; a high silver-tipped hump over
the shoulders with the back falling away behind it; the head is carried UP, in front of the hump, so that the face shows; a dished
face with a long straw-coloured muzzle; small round ears set wide; long pale claws; dark legs; an old scar over his left eye."""
import math

_S = lambda ph: math.sin(2 * math.pi * ph)
_C = lambda ph: math.cos(2 * math.pi * ph)


def _r(i):                                   # a fixed "random" number in 0..1 for tuft number i
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


# ------------------------------------------------------------------- the coat: clumps that lie back along the body and hang down
TUFTS = []


def _t(**k):
    TUFTS.append(k)


_n = [0]


def _j(a, b):                                # a jittered value
    _n[0] += 1
    return a + (b - a) * _r(_n[0])


# the crest of the hump: ragged silver tips along the top, from the nape to behind the shoulders
for _i, (_tt, _o) in enumerate([(1.08, 0.07), (0.98, 0.125), (0.88, 0.14), (0.76, 0.11), (0.63, 0.06)]):
    _t(t=_tt, ang=_j(-10, 10), out=_o, len=_j(0.15, 0.20), w=0.090, th=0.040, way=(_j(-0.2, 0.2), -1, 0.05), lift=_j(0.040, 0.070), reg="silver", tip="tips", cut=2)
for _s in (1, -1):
    for _i, (_tt, _a, _o) in enumerate([(1.02, 34, 0.09), (0.86, 38, 0.08), (0.70, 36, 0.05)]):
        _t(t=_tt + _j(-0.03, 0.03), ang=_s * _a, out=_o, len=_j(0.17, 0.22), w=0.085, th=0.040, way=(_s * 0.35, -1, -0.3), lift=0.045, reg="silver", tip="tips", cut=3)
    # the shoulder's side: long clumps, brown
    for _i, (_tt, _a) in enumerate([(1.02, 66), (0.82, 70), (0.62, 58)]):
        _t(t=_tt, ang=_s * (_a + _j(-5, 5)), len=_j(0.19, 0.24), w=0.09, th=0.040, way=(_s * 0.2, -0.8, -0.8), lift=0.045, reg="fur")
    # the back, behind the hump
    for _i, (_tt, _a) in enumerate([(0.46, 22), (0.28, 40), (0.12, 18), (-0.05, 34)]):
        _t(t=_tt + _j(-0.03, 0.03), ang=_s * _a + _j(-6, 6), len=_j(0.16, 0.21), w=0.085, th=0.036, way=(_s * 0.15, -1, -0.2), lift=0.034, reg="fur")
    # the flank and the rump
    for _i, (_tt, _a) in enumerate([(0.42, 74), (0.20, 60), (0.02, 72), (-0.16, 52)]):
        _t(t=_tt, ang=_s * (_a + _j(-5, 5)), len=_j(0.17, 0.22), w=0.085, th=0.036, way=(_s * 0.1, -0.9, -0.7), lift=0.036, reg="fur")
    # the belly's skirt: hangs, darker, ragged
    for _i, _tt in enumerate([0.80, 0.62, 0.44, 0.27, 0.12]):
        _t(t=_tt + _j(-0.02, 0.02), ang=_s * _j(118, 134), len=_j(0.13, 0.20), w=0.075, th=0.040, way=(_s * 0.1, -0.45, -1.0), lift=0.02,
           sag=(0, 0, -0.03), reg="furdk")
    # the ruff behind the cheeks
    for _i, (_tt, _a) in enumerate([(0.62, 62), (0.66, 96), (0.60, 128)]):
        _t(host="neck", t=_tt, ang=_s * _a, len=_j(0.16, 0.20), w=0.080, th=0.040, way=(_s * 0.35, -1, -0.55), lift=0.060,
           reg="silver" if _i == 0 else "fur", **(dict(tip="tips", cut=3) if _i == 0 else {}))
# the nape, and the throat's beard
_t(host="neck", t=0.62, ang=6, len=0.17, w=0.085, th=0.04, way=(0, -1, 0.1), lift=0.032, reg="silver", tip="tips", cut=3)
_t(host="neck", t=0.40, ang=-12, len=0.18, w=0.085, th=0.04, way=(0, -1, 0.1), lift=0.032, reg="silver", tip="tips", cut=3)
_t(host="neck", t=0.55, ang=172, len=0.15, w=0.09, th=0.04, way=(0, -0.5, -1), lift=0.03, reg="furdk")

_TX = 0.5 / (1.12 * 36.8)                    # half a pixel in the head's own units

V = dict(
    id="grizzly",
    s_px=36.8,
    centre_y=-0.22,
    current={},                      # the game has no pixel grizzly: it is drawn by hand (drawGrizzly)
    outline="24160d",
    ramps=dict(  # shadow, base, light, highlight
        fur=("55391f", "7a5a34", "9c7743", "bb9660"),
        furdk=("3a2614", "55391f", "7a5a34", "9c7743"),              # belly, throat, the backs of the ears, thighs' lower part
        furdp=("21150e", "33211a", "4a3122", "644429"),              # the dark legs
        pale=("8a6a42", "b8935c", "dcbd8a", "dcbd8a"),               # the muzzle
        silver=("6b5338", "8d7350", "ad9268", "cfb794"),             # the grizzled mantle of the hump
        tips=("ad9268", "cfb794", "e8d3ad", "e8d3ad"),               # ... and its silver tips
        nose=("17110f", "241c1b", "4a3f3f", "4a3f3f"),
        claw=("b09a72", "e8d3ad", "f6ead0", "f6ead0"),
        mouth=("5a1f1b", "5a1f1b", "5a1f1b", "5a1f1b"),
        teeth=("d8c9a0", "f6ead0", "f6ead0", "f6ead0"),
        earin=("33211a", "33211a", "33211a", "33211a"),
    ),
    regions=[("silver", 1.0, 0.04, 0.62, 9.0, 2, True), ("tips", 1.15, 0.0, 0.55, 9.0, -1, True)],
    eye=("17110f", None),
    eye_px=[(0, 0, "17110f"), (1, 0, "17110f"), (1, -1, "17110f"), (0, 1, "b8935c"), (1, 1, "9c7743")],     # a small black eye, the coat a little lighter under it
    clean_lines=6,
    specks=dict(claw=2, teeth=2, mouth=2),
    eyes_by_still=True,
    trail=("7a5a34", "cba872", "f6ead0"),
    crease=dict(gap=0.030),
    tones=dict(fur=(0.04, 0.70, 9.0), furdk=(0.04, 0.70, 9.0), pale=(-0.05, 0.42, 9.0)),
    # ---- the spine: high at the shoulders, falling away to a lower, round rump
    hip=(0.36, 0.60), sho=(-0.28, 0.70), zc=0.67, lie_z=0.29,
    trunk=[(-0.36, 0.08, 0.09, -0.05), (-0.27, 0.22, 0.20, -0.02), (-0.08, 0.30, 0.27, 0.00), (0.25, 0.32, 0.29, -0.01),
           (0.60, 0.33, 0.31, 0.01), (0.90, 0.335, 0.335, 0.05), (1.08, 0.30, 0.31, 0.04), (1.20, 0.21, 0.22, 0.00),
           (1.27, 0.08, 0.09, -0.03)],
    trunk_n=2.2,
    tufts=TUFTS,
    lumps=[
        dict(name="hump", on="C", size=(0.50, 0.52, 0.40), at=(0.0, 0.05, 0.290), reg="silver", grp="body"),
        dict(name="tailstub", on="P", size=(0.12, 0.13, 0.12), at=(0.0, 0.265, 0.06), reg="fur", grp="body", caster=False),
        # the head (origin: the middle of the skull): a broad skull, a bulging forehead, a dished bridge, a long muzzle
        dict(name="skull", on="H", size=(0.48, 0.40, 0.38), at=(0.0, 0.02, 0.03), n=(0.9, 0.9), reg="fur", grp="head"),
        dict(name="forehead", on="H", size=(0.32, 0.20, 0.18), at=(0.0, -0.105, 0.120), reg="fur", grp="head", caster=False),
        dict(name="cheek", on="H", sym=True, size=(0.17, 0.26, 0.24), at=(0.175, 0.0, -0.05), reg="fur", grp="head", caster=False),
        dict(name="brow", on="H", sym=True, kind="cone", path=[(0.200, -0.120, 0.125), (0.120, -0.185, 0.085), (0.045, -0.215, 0.040)], r=(0.036, 0.034),
             reg="fur", grp="head", caster=False),
        dict(name="muzzle", on="H", kind="cone", path=[(0.0, -0.12, -0.045), (0.0, -0.24, -0.052), (0.0, -0.355, -0.040)], r=(0.118, 0.080),
             reg="pale", grp="head", caster=False),
        dict(name="nose", on="H", size=(0.105, 0.070, 0.080), at=(0.0, -0.385, -0.005), reg="nose", grp="head", caster=False),
        dict(name="jaw", on="J", size=(0.155, 0.25, 0.080), at=(0.0, -0.205, -0.145), reg="pale", grp="jaw", caster=False),
        dict(name="gullet", on="J", size=(0.125, 0.21, 0.03), at=(0.0, -0.215, -0.108), reg="mouth", grp="jaw", caster=False),
        dict(name="ear", on="E", sym=True, size=(0.140, 0.115, 0.135), at=(0.205, 0.05, 0.200), reg="furdk", grp="ear", caster=False),
        dict(name="fang_u", on="H", sym=True, kind="cone", path=[(0.058, -0.320, -0.100), (0.060, -0.325, -0.165)], r=(0.022, 0.008),
             reg="teeth", grp="head", caster=False),
        dict(name="fang_d", on="J", sym=True, kind="cone", path=[(0.046, -0.300, -0.115), (0.048, -0.305, -0.065)], r=(0.018, 0.007),
             reg="teeth", grp="jaw", caster=False),
    ],
    head_at=(0.0, -0.43, 0.10), head_pitch=-4.0, head_scale=1.12, jaw_rest=14.0,
    jaw_at=(0.0, -0.09, -0.115), ear_at=(0.18, 0.05, 0.15),
    eyes=((0.118, -0.200, 0.045), (0.7, -1.0, 0.2)),
    stamps=[  # the old scar down over his left eye: two pale strokes with the eye between them
        dict(name="scar_u", on="H", col="e8d3ad", hide=(90, 135, 180), segs=[((0.150, -0.180, 0.125), (0.118, -0.215, 0.062))]),
        dict(name="scar_d", on="H", col="e8d3ad", hide=(90, 135, 180), segs=[((0.112, -0.200, -0.018), (0.118, -0.190, -0.045))]),
    ],
    neck=dict(at=(0.0, -0.06, 0.05), d0=(0.0, -1.0, 0.10), to=(0.0, 0.10, -0.01), d1=(0.0, -1.0, -0.10),
              secs=[(-0.5, 0.27, 0.29, 0.0), (0.0, 0.275, 0.29, 0.0), (0.5, 0.250, 0.25, -0.01), (1.0, 0.205, 0.19, 0.0), (1.5, 0.13, 0.12, 0.0)]),
    tail=None,
    fore=dict(joint=(0.215, 0.02, -0.09), ua=0.31, fa=0.29, wrist=(0.0, 0.03, 0.08), pole=(0.10, 1.0, 0.0),
              ua_sec=[(0.07, 0.13, 0.17), (0.0, 0.158, 0.195), (-0.15, 0.142, 0.158), (-0.31, 0.118, 0.124)],
              fa_sec=[(0.02, 0.116, 0.118), (-0.13, 0.116, 0.118), (-0.29, 0.104, 0.108)],
              paw=dict(size=(0.245, 0.29, 0.125), at=(0.0, -0.045, 0.062)),
              claws=[((x, -0.160, 0.060), (x * 1.10, -0.262, 0.012)) for x in (-0.080, 0.0, 0.080)], claw_r=(0.026, 0.010),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    hind=dict(joint=(0.21, 0.0, -0.04), ua=0.29, fa=0.27, wrist=(0.0, 0.09, 0.08), pole=(0.08, -1.0, 0.30),
              ua_sec=[(0.08, 0.15, 0.21), (0.0, 0.180, 0.24), (-0.14, 0.155, 0.185), (-0.29, 0.126, 0.136)],
              fa_sec=[(0.02, 0.120, 0.128), (-0.13, 0.112, 0.116), (-0.27, 0.100, 0.104)],
              paw=dict(size=(0.225, 0.32, 0.12), at=(0.0, -0.03, 0.06)),
              claws=[((x, -0.170, 0.050), (x * 1.08, -0.236, 0.014)) for x in (-0.070, 0.0, 0.070)], claw_r=(0.022, 0.009),
              lower="furdp", upper="furdk", paw_reg="furdp"),
    paws=dict(fl=(0.245, -0.35, -8.0), fr=(-0.245, -0.28, 8.0), hl=(0.230, 0.33, 6.0), hr=(-0.230, 0.41, -6.0)),
    gaps=dict(leg_body=0.100, head_body=0.045),
    # ---- the clips
    # idle: heavy breathing, the weight going from side to side; the nose lifts to test the wind (2-4), an ear flicks
    idle=[dict(breath=b, c_z=u, bx=0.012 * _S(f / 8), c=(0.0, 0.0, 1.2 * _S(f / 8)), h=(hy, hp, 0.0), jaw=j, ears=(el, er))
          for f, (b, u, hy, hp, j, el, er) in enumerate([(0.0, 0, 0, 0, 0, 0, 0), (0.4, 0, 0, -2, 0, 0, 0), (0.8, 1, 1, -5, 4, 0, 0), (1.0, 1, 2, -7, 7, 0, 18),
                                                         (1.0, 1, 2, -5, 6, 0, 6), (0.7, 1, 1, -2, 3, 0, 0), (0.3, 0, 0, 0, 0, 0, 0), (0.0, 0, 0, 0, 0, 0, 0)])],
    # walk: a rolling four-beat lumber: LH 0, LF 2, RH 4, RF 6; the hump rolls from side to side, the head swings low
    gait=dict(duty=0.68, stride=0.31, lift=0.10, flex=38.0, phase=dict(hl=0.0, fl=0.25, hr=0.5, fr=0.75), hind_fwd=0.0),
    walk=[dict(c_z=cz, p_z=pz, bx=0.034 * _C((f - 1.7) / 8),
               c=(3.5 * _C((f - 0.7) / 8), 0.0, 5.0 * _C((f - 1.7) / 8)),
               p=(-2.5 * _C((f - 2.7) / 8), 0.0, -3.5 * _C((f - 0.7) / 8)),
               head=(0.014 * _C((f - 2.7) / 8), -0.01, -0.075 + hz * 0.027), h=(5.0 * _C((f - 2.2) / 8), 4 + hpt, 0.0), jaw=9)
          for f, (cz, pz, hz, hpt) in enumerate([(1, 0, 0, 0), (1, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2),
                                                 (1, 0, -1, 0), (1, -1, 1, -1), (0, 0, 1, 0), (-1, 1, 0, 2)])],
    # attack: he heaves up, the right paw drawn back wide (1, 2), and hooks it across the front of him (3); the weight of it carries the paw
    # down in front of his other foot, and he stands over it (4, 5). The hind paws never move.
    attack=[
        None,
        dict(rise=9, by=0.020, bx=0.014, p=(0, -4, 0), c=(-6, 0, -3), head=(0.0, 0.01, 0.0), h=(3, -2, 0), jaw=10,
             paws=dict(fr=(-0.09, 0.04, 0.28, 34), fl=(0.0, 0.03, 0.05, 14))),
        dict(rise=27, by=0.040, bz=-1, bx=0.022, p=(0, -12, 0), c=(-18, 2, -9), head=(0.0, 0.03, -0.07), h=(12, 8, -4), jaw=30,
             paws=dict(fr=(-0.40, 0.16, 0.86, -30), fl=(-0.02, -0.03, 0.34, 34))),
        dict(rise=14, by=0.015, bx=0.0, p=(0, -6, 0), c=(12, 3, 5), head=(0.02, 0.0, 0.0), h=(-10, 4, 3), jaw=32,
             paws=dict(fr=(0.21, -0.38, 0.38, 25), fl=(0.0, 0.0, 0.10, 20)), trail=1),
        dict(rise=0, by=-0.010, bz=-2, p=(0, 2, 0), c=(16, 6, 6), c_y=-0.03, head=(0.03, -0.02, -0.05), h=(-12, 8, 3), jaw=18,
             paws=dict(fr=(0.24, -0.24, 0.0, 0), fl=(0.0, 0.0, 0.0, 0))),
        dict(rise=1, by=-0.004, bz=-1, p=(0, 1, 0), c=(11, 4, 4), c_y=-0.015, head=(0.02, -0.012, -0.03), h=(-8, 5, 2), jaw=9,
             paws=dict(fr=(0.18, -0.17, 0.02, 8), fl=(0.0, 0.0, 0.0, 0))),
        dict(rise=2, c=(2, 0, 0), h=(-1, 1, 0), jaw=2, paws=dict(fr=(0.05, -0.06, 0.06, 14))),
        None,
    ],
    trail_bulge=(-0.18, -0.34, 0.06),
    death=[
        None,
        dict(bz=1, by=0.02, c=(0, -5, 5), h=(8, -14, 6), jaw=24),
        dict(bzu=-0.14, c=(0, 5, -3), p=(0, 0, 3), h=(5, 4, 3), jaw=16, fall=0.10, free=0.15),
        dict(bzu=-0.22, c=(0, 3, 0), h=(0, 10, 0), jaw=12, fall=0.36, free=0.5),
        dict(bzu=-0.26, h=(0, 14, 0), jaw=8, fall=0.72, free=0.9, blink=1),
        dict(bzu=-0.26, h=(0, 16, 0), jaw=6, fall=1.04, free=1.0, blink=1),
        dict(bzu=-0.26, h=(0, 16, 0), jaw=6, fall=1.0, free=1.0, blink=1),
        dict(bzu=-0.26, h=(0, 16, 0), jaw=6, fall=1.0, free=1.0, blink=1),
    ],
    limp=dict(down_f=(0.03, -0.14, -0.50, 35), down_h=(0.03, -0.10, -0.48, 30), up_f=(0.40, -0.20, -0.36, 40), up_h=(0.40, -0.14, -0.34, 35)),
    dead_head=(0.08, -0.02, -0.27),
    turn={0: 38.0, 180: -38.0},
)


def paint(names, x, y, z, reg, R, np):
    """Marks painted in each part's own space (the trunk and the neck: x across, y along, z up from the middle)."""
    tr = names == "trunk"
    wob = 0.035 * np.sin(y * 21.0 + 1.3) + 0.025 * np.sin(y * 47.0 + x * 9.0)               # a ragged edge between two colours of coat
    reg[tr & (z < -0.12 + wob)] = R["furdk"]
    reg[tr & (y > 0.62) & (z > 0.23 + wob + 0.35 * np.clip(0.80 - y, 0, 1))] = R["silver"]
    nk = names == "neck"
    reg[nk & (z < -0.10 + wob)] = R["furdk"]
    reg[nk & (z > 0.13 + wob)] = R["silver"]
    h = names == "hump"                                                                      # (x, y, z in the chest's space)
    reg[h & (z < 0.24 + wob)] = R["fur"]
    ear = (names == "ear_l") | (names == "ear_r")
    reg[ear & (y < 0.035) & (np.hypot(np.abs(x) - 0.205, z - 0.200) < 0.042)] = R["earin"]
    for n in ("ua_fl", "ua_fr", "ua_hl", "ua_hr"):                                           # the coat's brown runs down on to the thighs
        reg[(names == n) & (z > -0.10 + 0.03 * np.sin(x * 40.0))] = R["fur"]
    return reg


# ---- the entrance: he brakes, heaves himself up on his hind legs, stands and roars with his arms spread, and drops back on to all fours.
# As he comes up his hind paws step in under him, so that he stands on the ground point and not behind it.
def _hind(d):
    return dict(hl=(0.03, -0.02 - d, 0.0), hr=(-0.03, -0.06 - d, 0.0))


def _up(jaw, roll, arm, hp):                 # standing tall, the arms up and out, the claws turned to the viewer
    return dict(rise=74, by=-0.42, bzu=0.05, p=(0, -58, 0), c=(0, 2, roll), head=(0.0, 0.12, -0.16), h=(0, 62 + hp, -roll), jaw=jaw, breath=1.0,
                ears=(16, 16), paws=dict(fl=(0.41, -0.02, 1.56 + arm, -20), fr=(-0.40, -0.10, 1.57 + arm, -20), **_hind(0.50)))


V["enter"] = dict(rear=dict(dir="s", cell=112, frames=[
    dict(rise=-5, by=0.0, bz=-3, p=(0, 6, 0), c_z=-2, c=(0, 4, 0), head=(0.0, 0.0, -0.10), h=(0, 6, 0), jaw=8,
         paws=dict(fl=(0.03, -0.10, 0.0), fr=(-0.03, -0.10, 0.0), **_hind(0.14))),
    dict(rise=12, by=-0.08, bz=-2, p=(0, -10, 0), c=(0, 0, 0), head=(0.0, 0.0, -0.04), h=(0, 6, 0), jaw=12,
         paws=dict(fl=(0.0, -0.06, 0.10, 26), fr=(0.0, -0.08, 0.10, 26), **_hind(0.24))),
    dict(rise=44, by=-0.28, p=(0, -30, 0), c=(0, 0, 0), head=(0.0, 0.02, -0.08), h=(0, 34, 0), jaw=16,
         paws=dict(fl=(0.08, -0.20, 0.66, 40), fr=(-0.08, -0.22, 0.70, 40), **_hind(0.38))),
    dict(rise=69, by=-0.42, bzu=0.05, p=(0, -54, 0), c=(0, 0, 0), head=(0.0, 0.09, -0.14), h=(0, 60, 0), jaw=22,
         paws=dict(fl=(0.34, -0.16, 1.24, 10), fr=(-0.34, -0.22, 1.28, 10), **_hind(0.50))),
    _up(38, 1.5, 0.0, -6),
    _up(44, -1.5, 0.03, -9),
    dict(rise=36, by=-0.26, p=(0, -22, 0), c=(0, 6, 0), head=(0.0, 0.0, -0.06), h=(0, 24, 0), jaw=18,
         paws=dict(fl=(0.05, -0.26, 0.50, 25), fr=(-0.05, -0.28, 0.54, 25), **_hind(0.30))),
    None,
]))
