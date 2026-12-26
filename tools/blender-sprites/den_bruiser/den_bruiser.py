"""The Den Bruiser (unit id `den_bruiser`) -- the Rogue's Den's muscle: a huge bald man with nothing in his hands but brass.

  tools/blender-sprites/den_bruiser/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4]

It began as a copy of the approved Ogre (../ogre/ogre.py), which it redrew byte for byte (48 files of 48) before anything was changed.
The pictures are made by the family's younger engine (raycore.py: the same camera, light, ray cast, per-pixel decision, outline and
export; denkit.py: joints, loop, output). The body, the clothes, the palette, the poses and the way in are new.

WHO HE IS
  Shoulders like a door, a small bald head sunk between them, arms like hams with an inked double band on each upper arm. A scarred
  hide vest open over a hairy chest, a cord of teeth round the neck, a wide belt with a brass plate, dark trousers, iron-toed boots,
  brass knuckles on both fists. A broken nose, black stubble, a scar down over the RIGHT eye. The skin carries him on these floors.

WHAT KEEPS THE SMALL THINGS STEADY
  The head moves in whole pixels. Eyes, brows, scar, mouth, teeth, chest hair and the scars on his back are stamps: which pixels a view
  shows is decided once, from the still, and they are only carried along.

Output (./out, the game's contract): cell 80, alpha 0 or 255, anchor (40, 72); den_bruiser_<dir>.png, _{idle,walk,attack,death}.png
(8 frames), den_bruiser_corpse_<dir>.png, all eight dirs rendered for real.
out/enter/den_bruiser_s_kick.png: 20 frames, cell 96, anchor (48, 88).
"""

import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from denkit import *  # noqa: E402,F401,F403
from raycore import _pw  # noqa: E402

UNIT = "den_bruiser"
TOP_ROW = 15                   # the top of the bald head in the s still: 58 px with the outline

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "skin":    ("7a4a35", "b98058", "d09a6e", "e4b184", "f5d2a8"),
    "stubble": ("33261b", "5a4038", "7d5a49", "7d5a49", "7d5a49"),
    "ink":     ("33434f", "33434f", "4b6070", "5f778a", "5f778a"),
    "vest":    ("33261b", "5b4632", "78593c", "93714c", "b8946a"),
    "vestl":   ("33261b",) * 5,
    "stitch":  ("93714c", "b8946a", "b8946a", "b8946a", "b8946a"),
    "belt":    ("18161d", "33261b", "5b4632", "78593c", "78593c"),
    "brass":   ("5b4632", "a86f2e", "d99a45", "ffd98a", "ffd98a"),
    "trouser": ("18161d", "2c2a35", "474452", "63606f", "7c798a"),
    "boot":    ("18161d", "33261b", "5b4632", "78593c", "78593c"),
    "scar":    ("a13d36",) * 5,
    "tooth":   ("b7a98a", "f4ecd6", "f4ecd6", "f4ecd6", "f4ecd6"),
    "hair":    ("7a4a35",) * 5,
    "iron":    ("474452", "7c798a", "b2bac5", "e6ebf0", "e6ebf0"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("skin", "skin", 1.0, -0.10, 0.36, 0.72, 1, False),
    ("arm", "skin", 1.0, -0.12, 0.32, 0.68, 1, False),
    ("face", "skin", 1.1, -0.12, 0.34, 0.74, 1, False),
    ("stubble", "stubble", 1.0, -0.25, 0.20, 0.62, 0, False),
    ("ink", "ink", 1.1, -0.20, 0.25, 0.62, 0, False),
    ("vest", "vest", 1.0, -0.25, 0.22, 0.60, 1, False),
    ("vestl", "vestl", 1.0, 0, 9, 9, 0, False),
    ("stitch", "stitch", 1.1, 0.0, 9, 9, 0, False),
    ("belt", "belt", 1.0, -0.25, 0.22, 0.70, 0, False),
    ("brass", "brass", 1.4, -0.35, 0.05, 0.58, 0, False),
    ("trouser", "trouser", 1.0, -0.42, 0.18, 0.58, 1, True),
    ("sole", "belt", 1.0, -0.45, 0.30, 9, 0, False),
    ("nail", "iron", 1.3, -0.9, -0.5, 9, 0, False),
    ("boot", "boot", 1.0, -0.25, 0.18, 0.60, 0, False),
    ("scar", "scar", 1.2, 0, 9, 9, 0, False),
    ("tooth", "tooth", 1.3, -0.2, 9, 9, 0, False),
    ("hair", "hair", 0.9, 0, 9, 9, 0, False),
    ("iron", "iron", 1.3, -0.20, 0.35, 0.86, 0, False),
]
GROUPS = ["", "torso", "vest", "hips", "belt", "neck", "head", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
rig = Rig("120c0c", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_SHADE, C_BASE, C_LIT = rig.ci("7a4a35"), rig.ci("b98058"), rig.ci("e4b184")
C_TOOTH, C_TOOTH2 = rig.ci("f4ecd6"), rig.ci("b7a98a")
C_SCAR = rig.ci("a13d36")
C_DARK, C_STUB = rig.ci("33261b"), rig.ci("5a4038")
C_PALE, C_WHITE, C_GUT = rig.ci("f5d2a8"), rig.ci("e6ebf0"), rig.ci("b8946a")

# -------------------------------------------------------------------- parts ---
J = Human(hip=(0, 0.6, 21.5), waist=(0, 0.6, 24.0), neck=(0, -0.6, 42.0), sho=(12.6, 0.4, 37.6), hj=(4.9, 0.6, 21.0), ua=11.6, fa=11.4, th=13.0, sh=12.6, ank=3.0, toe=4.6)

_TOR = [(20.0, 8.6, 7.0, 0, 0.6, 2.3), (24.0, 8.9, 7.4, 0, 0.3, 2.3), (28.0, 9.9, 8.2, 0, -0.3, 2.3), (32.0, 11.4, 8.2, 0, 0.0, 2.4), (36.0, 12.8, 7.9, 0, 0.4, 2.5), (39.0, 12.2, 6.8, 0, 0.8, 2.4), (41.6, 7.6, 5.4, 0, 0.6, 2.2), (43.6, 5.2, 4.9, 0, 0.2, 2.0), (45.0, 4.6, 4.6, 0, 0.0, 2.0)]


def tor_at(r):
    for a, b in zip(_TOR, _TOR[1:]):
        if a[0] <= r <= b[0]:
            t = (r - a[0]) / (b[0] - a[0])
            return [a[k] + (b[k] - a[k]) * t for k in range(6)]
    return list(_TOR[0] if r < _TOR[0][0] else _TOR[-1])


_pecs = [superellipsoid(11.4 * U, 6.0 * U, 8.4 * U / C30, 0.9, 0.9, U=18, V=10, c=tuple(pt(sg * 5.3, -5.5, 35.0))) for sg in (-1, 1)]
rig.part("torso", ptube(_TOR, seg=40), "skin", group="torso", center=axis_center)
rig.part("pec_l", _pecs[0], "skin", group="torso")
rig.part("pec_r", _pecs[1], "skin", group="torso")
rig.part("hips", ptube([(15.6, 3.0, 3.4, 0, 0.6), (17.4, 8.2, 6.8, 0, 0.6), (21.0, 9.0, 7.4, 0, 0.6), (24.0, 8.8, 7.2, 0, 0.5)], seg=28), "trouser", group="hips", center=axis_center)
rig.part("belt", ptube([(21.4, 8.8, 7.2, 0, 0.5), (21.8, 9.9, 8.4, 0, 0.4), (25.4, 9.9, 8.5, 0, 0.2), (25.8, 8.8, 7.2, 0, 0.2)], seg=36, sub=1, caps=(False, False)), "belt", group="belt", center=axis_center, caster=False)
rig.part("plate", superellipsoid(6.6 * U, 1.8 * U, 5.6 * U / C30, 0.45, 0.45, U=20, V=10, c=tuple(pt(0, -8.6, 23.5))), "brass", group="belt", caster=False)

# ---- the hide vest: a shell round the back, open in front, cut out for the arms, its hem torn
VE_NU, VE_NV = 80, 16


def vest_fn(i, j):
    u, v = i / VE_NU, j / VE_NV
    s = (u - 0.5) * 2                                    # -1 .. 1 round the back, the free edges in front
    gap = 0.50 - 0.10 * math.sin(math.pi * min(v * 1.2, 1.0)) + 0.10 * v
    a = math.pi - s * (math.pi - gap)                     # pi at the back
    top = 42.4 - 6.4 * abs(math.sin(a)) ** 3
    low = 22.6 + 0.7 * math.sin(7 * a + 0.6) + 0.5 * math.sin(13 * a) - 0.9 * max(-math.cos(a), 0)
    r = top - (top - low) * v
    q = tor_at(min(r, 43.0))
    e = 2.0 / 2.3
    front = max(math.cos(a), 0.0)
    pec = 2.3 * front ** 0.7 * math.exp(-((r - 35.0) / 4.4) ** 2)
    flare = 1.0 + 0.10 * max(v - 0.7, 0) / 0.3
    k = 1.25 + 0.35 * math.sin(math.pi * v)
    return tuple(pt((q[1] + k) * flare * _pw(math.sin(a), e), q[4] - (q[2] + k + pec) * flare * _pw(math.cos(a), e), r))


_vV = [vest_fn(i, j) for j in range(VE_NV + 1) for i in range(VE_NU + 1)]
_vF = [(j * (VE_NU + 1) + i, j * (VE_NU + 1) + i + 1, (j + 1) * (VE_NU + 1) + i + 1, (j + 1) * (VE_NU + 1) + i) for j in range(VE_NV) for i in range(VE_NU)]
VEST_U = np.array([(i / VE_NU, j / VE_NV, 0.0) for j in range(VE_NV + 1) for i in range(VE_NU + 1)])      # its own map: round, down
rig.part("vest", (_vV, _vF), "vest", "vestl", group="vest", center=axis_center, caster=False, rest=VEST_U)

# ---- the head: bald, small for him, a jaw like a brick; brow, bent nose, ears
_HEAD = [(42.4, 3.4, 3.6, 0, -1.8, 2.4), (43.4, 5.2, 5.2, 0, -1.7, 2.7), (45.4, 6.1, 6.0, 0, -1.3, 2.6), (48.0, 6.2, 6.2, 0, -0.8, 2.3), (50.4, 6.0, 6.2, 0, -0.4, 2.1), (51.7, 5.5, 5.7, 0, -0.2, 2.0), (52.7, 4.6, 4.8, 0, -0.1, 2.0), (53.4, 3.4, 3.6, 0, 0.0, 2.0), (53.8, 2.0, 2.2, 0, 0.0, 2.0), (53.95, 0.1, 0.1, 0, 0.0, 2.0)]
rig.part("head", ptube(_HEAD, seg=36), "face", group="head", center=lambda p: (0.0, 0.0, p[2]))
rig.part("brow", superellipsoid(10.0 * U, 3.0 * U, 2.0 * U, 0.8, 0.7, U=16, V=8, c=tuple(pt(0, -6.0, 49.6))), "face", group="head", caster=False)
rig.part("nose", merge(superellipsoid(2.2 * U, 3.0 * U, 2.8 * U, U=10, V=6, c=tuple(pt(0.5, -7.2, 48.2))), superellipsoid(3.0 * U, 4.0 * U, 2.4 * U, U=10, V=6, c=tuple(pt(-0.5, -7.8, 46.8)))), "face", group="head", caster=False,
         center=tuple(pt(0, -6.4, 47.8)))
for _s, _sg in (("l", 1), ("r", -1)):
    rig.part(f"ear_{_s}", superellipsoid(1.8 * U, 2.6 * U, 3.8 * U, U=10, V=6, c=tuple(pt(_sg * 6.6, -0.2, 47.6))), "face", group="head", caster=False)
HEAD_PARTS = ("head", "brow", "nose", "ear_l", "ear_r")

# ---- the arms like hams; a fist with a brass bar across it, and an open hand for the way in
for _s in "rl":
    rig.part(f"arm_{_s}", utube([(4.6, 1.8, 2.0), (3.6, 4.0, 4.4), (0.6, 5.3, 5.7), (-3.2, 5.0, 5.3), (-7.0, 4.5, 4.8), (-10.6, 3.7, 4.0), (-12.6, 2.6, 2.8)], seg=24), "arm", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-1.6, 2.4, 2.4), (0.0, 3.9, 3.9), (3.2, 4.5, 4.6), (6.6, 3.9, 4.0), (9.6, 3.1, 3.2), (11.6, 3.0, 3.1)], seg=22), "arm", group=f"fore_{_s}", caster=False, center=axis_center)
    _sg = -1.0 if _s == "r" else 1.0
    rig.part(f"hand_{_s}", merge(ublob(7.8, 7.4, 7.0, (0, 0, 2.6), 0.7, 0.7, 16, 10), ublob(2.6, 3.0, 5.0, (-_sg * 3.2, -2.0, 1.8), 0.8, 0.8)), "arm", group=f"hand_{_s}", caster=False, center=seg_center(((0, 0, 0), (0, 0, 3.0 * U))))
    rig.part(f"brass_{_s}", ublob(8.6, 2.9, 2.8, (0, -0.5, 5.4), 0.6, 0.6, 16, 8), "brass", group=f"hand_{_s}", caster=False)
    rig.part(f"handopen_{_s}", merge(ublob(7.2, 3.4, 6.4, (0, 0, 3.0), 0.7, 0.8, 14, 8), ublob(6.8, 2.8, 4.6, (0, -0.7, 7.2), 0.7, 0.9, 14, 8), ublob(2.6, 2.6, 5.2, (-_sg * 4.0, -1.0, 3.6), 0.8, 0.8)), "arm", group=f"hand_{_s}", caster=False,
             center=seg_center(((0, 0, 0), (0, -0.4 * U, 8.0 * U))))

# ---- the legs: short and thick; boots with an iron toe
for _s in "lr":
    rig.part(f"leg_{_s}", utube([(2.0, 3.0, 3.4), (0.0, 5.0, 5.4), (-4.0, 4.9, 5.2), (-9.0, 4.0, 4.3), (-12.4, 3.5, 3.8), (-14.6, 2.6, 2.8)], seg=22), "trouser", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(1.6, 2.4, 2.6), (0.0, 3.6, 3.8), (-3.0, 3.8, 4.1), (-5.0, 3.9, 4.2), (-5.4, 4.3, 4.6), (-7.0, 4.2, 4.5), (-7.4, 3.7, 4.0), (-12.0, 3.6, 3.9), (-13.4, 2.8, 3.0)], seg=22), "boot", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", merge(ublob(7.0, 11.6, 4.6, (0, -2.4, -0.7), 0.7, 0.75, 16, 8), ublob(6.6, 6.0, 5.6, (0, 1.4, -0.2), 0.8, 0.8)), "boot", group=f"foot_{_s}", caster=False)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

ARMS = ["arm_r", "arm_l", "fore_r", "fore_l"]
HANDS = ["hand_r", "hand_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
BODY = ["torso", "vest", "hips", "belt"]
rig.set_gap(BODY, BODY, 9.0)
rig.set_gap("torso", "vest", 0.012)
rig.set_gap("torso", "belt", 0.010)
rig.set_gap("hips", ["vest", "belt"], 0.010)
rig.set_gap(BODY, "head", 0.016)
rig.set_gap(BODY + ["head"], ARMS + HANDS, 0.020)
rig.set_gap(ARMS + HANDS, ["head"] + BODY, 0.020)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 0.070, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 0.060, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    rig.set_gap([f"leg_{_s}"], ["hips"], 9.0, both=True)
rig.set_gap(LEGS, ["belt", "vest"], 0.012)
for _a, _b in (("l", "r"), ("r", "l")):
    rig.set_gap([f"leg_{_a}", f"shin_{_a}", f"foot_{_a}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.022)
rig.set_gap("hand_r", ["hand_l", "fore_l"], 0.016)
rig.set_gap("hand_l", ["hand_r", "fore_r"], 0.016)


def decals(pidx, rest, reg, backf):
    """The stubble, the inked bands, the vest's stitched edges and its seam behind, the iron toes, the boot straps, the belt's holes."""
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    hd = pidx == PN["head"]
    jaw = 47.0 + 1.2 * np.clip((y + 3.0) / 3.0, 0, 1)
    reg[hd & (r < jaw) & (y < 1.4)] = RI["stubble"]
    for s in "rl":
        a = pidx == PN[f"arm_{s}"]
        wob = 0.55 * np.sin(5 * np.arctan2(x, y))
        reg[a & (np.abs(z + 4.3 + wob) < 0.75)] = RI["ink"]
        reg[a & (np.abs(z + 7.0 + wob) < 0.75)] = RI["ink"]
        w = pidx == PN[f"fore_{s}"]
        reg[w & (z > 7.0) & (z < 10.6)] = RI["belt"]             # a strap round the wrist
        f = pidx == PN[f"foot_{s}"]
        reg[f & (y < -4.0)] = RI["iron"]
        so = f & (z < -2.3)                                       # the sole, for whoever gets to see it: nails, the gap before the heel
        reg[so] = RI["sole"]
        reg[so & (((x + 0.75) % 2.4) < 1.0) & (((y + 0.2) % 2.4) < 1.0) & (np.abs(x) < 2.6)] = RI["nail"]
        reg[so & (y > 0.2) & (y < 1.3)] = RI["vestl"]
        sh = pidx == PN[f"shin_{s}"]
        reg[sh & (z > -4.8)] = RI["trouser"]
    v = (pidx == PN["vest"]) & ~backf
    uu, vv = rest[:, 0], rest[:, 1]
    edge = np.minimum(uu, 1 - uu)
    reg[v & (edge < 0.030)] = RI["vestl"]
    reg[v & (edge < 0.030) & ((vv * 7.0) % 1.0 < 0.42)] = RI["stitch"]
    reg[v & (np.abs(uu - 0.5) < 0.034) & (vv > 0.12) & ((vv * 5.5) % 1.0 < 0.26)] = RI["stitch"]
    reg[v & (np.abs(uu - 0.5) < 0.010) & (vv > 0.10)] = RI["vestl"]
    return reg


# -------------------------------------------------------------------- poses ---
VIEW_YAW = {0: 0.0, 45: -10.0, 90: -22.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 22.0, 315: 10.0}
FEET0 = ((8.0, -2.6, 0.0, 20.0, 0.0), (-8.2, 1.6, 0.0, -24.0, 0.0))
RH0, LH0 = ("t", (-14.6, -12.0, 33.4)), ("t", (13.8, -13.4, 36.0))
IN = dict(dir=(0.42, -0.86, 0.10), ref=(0, 0, -1))            # the fists turned a little in, the brass forward
IN_L = dict(dir=(-0.42, -0.86, 0.10), ref=(0, 0, -1))


def base_pose():
    return dict(b=(0.0, 0.8, 0.0), pel=(-4.0, 3.0, 0.0), tor=(-3.0, 6.0, 0.0), h=(0.0, 4.0, 0.0), hd=(0, 0), rigid=True, feet=FEET0, knee=(0.45, 0.45), rh=RH0, lh=LH0, er=(-1.0, 0.45, 0.10), el=(1.0, 0.45, 0.10),
                hand_r=IN, hand_l=IN_L, open_r=False, open_l=False, shrug_r=(0, 0, 0), shrug_l=(0, 0, 0), turn=0.0, cx=0.0, lie=0.0, eyes=1, mouth=0, tilt=None, big_r=1.0, breath=0.0)


def tread(p, x, toe, y0, stride, lift, duty=0.58):
    """One foot through a heavy stride: down on the heel, flat, pushed off."""
    p %= 1.0
    if p <= duty:
        t = p / duty
        return (x, y0 - stride / 2 + stride * t, 0.0, toe, -12.0 * max(0.2 - t, 0) / 0.2 + 22.0 * max(t - 0.72, 0.0) / 0.28)
    t = (p - duty) / (1 - duty)
    return (x * (1 + 0.12 * math.sin(math.pi * t)), y0 + stride / 2 - stride * ease(t), lift * math.sin(math.pi * t), toe, 22.0 * (1 - t) * (1 - t) - 12.0 * t * t)


def channels(anim, f, deg=0):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # he breathes with the whole chest; first one shoulder rolls, then the other; the fists stay up, low
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        C.update(b=(0.7 * s, 0.8, 0.0), tor=(-3.0 + 2.6 * s, 6.0 - 1.0 * (1 - c) * 0.5, 1.6 * s), hd=(0, up), breath=0.5 - 0.5 * c,
                 shrug_r=(0.0, 0.5 * s, 0.9 * (0.5 - 0.5 * c) + 1.1 * max(s, 0)), shrug_l=(0.0, -0.5 * s, 0.9 * (0.5 - 0.5 * c) + 1.1 * max(-s, 0)),
                 rh=("t", (RH0[1][0], RH0[1][1] - 0.8 * s, RH0[1][2] + 1.3 * max(s, 0) + 0.3 * (1 - c))), lh=("t", (LH0[1][0], LH0[1][1] + 0.8 * s, LH0[1][2] + 1.3 * max(-s, 0) + 0.3 * (1 - c))))
    elif anim == "walk":
        # a rolling gait: the weight falls onto each foot, the arms hang out from the body and swing against it
        bob = [-1, -1, 0, 1, -1, -1, 0, 1][f]
        fl, fr = tread(f / FRAMES, 6.6, 14.0, -0.6, 13.0, 4.4), tread(f / FRAMES + 0.5, -6.6, -14.0, -0.6, 13.0, 4.4)
        C.update(b=(1.7 * math.sin(ph + 0.5), 0.0, bob), pel=(-7.0 * c, 6.0, 3.0 * math.sin(ph + 0.5)), tor=(13.0 * c, 7.0, -4.5 * math.sin(ph + 0.5)), h=(0.0, 5.0, 0.0), feet=(fl, fr), knee=(0.40, 0.40),
                 rh=("t", (-19.0, -3.6 + 6.0 * c, 24.6 + 1.6 * abs(c))), lh=("t", (19.0, -3.6 - 6.0 * c, 24.6 + 1.6 * abs(c))), er=(-0.8, 0.8, 0.0), el=(0.8, 0.8, 0.0),
                 hand_r=dict(dir=(0.05, -0.62, -0.78), ref=(0.3, -0.8, 0)), hand_l=dict(dir=(-0.05, -0.62, -0.78), ref=(-0.3, -0.8, 0)))
    elif anim == "attack":
        return hook(int(f) % FRAMES)
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "kick":
        return kick(int(f))
    return C


GUARD = dict(lh=("t", (8.6, -13.0, 36.0)), el=(0.9, 0.2, -0.6), hand_l=dict(dir=(-0.55, -0.35, 0.75), ref=(0, -1, 0)))


def hook(i):
    """1, 2 the right fist goes out and back, the whole body wound up behind it; 3 the hook, level, dead ahead; 4 held; 5, 6 back."""
    C = base_pose()
    if i in (0, 7):
        return channels("idle", 0)
    if i == 1:
        C.update(b=(-0.8, 1.2, -1.0), pel=(-12.0, 3.0, 0.0), tor=(-22.0, 5.0, 2.0), h=(3.0, 6.0, 2.0), rh=("t", (-22.0, -4.0, 31.0)), er=(-0.5, 0.9, 0.2), hand_r=dict(dir=(-0.35, -0.75, 0.35), ref=(0, 0, -1)), shrug_r=(0, 0.6, 1.0), **GUARD)
    elif i == 2:
        C.update(b=(-1.4, 2.0, -2.0), pel=(-18.0, 2.0, 2.0), tor=(-38.0, 3.0, 4.0), h=(5.0, 7.0, 3.0), rh=("t", (-29.0, -3.0, 36.0)), er=(-0.2, 1.0, 0.1), hand_r=dict(dir=(-0.60, -0.72, 0.20), ref=(0, 0, -1)), shrug_r=(0, 1.2, 1.6), mouth=1, **GUARD)
    elif i in (3, 4):
        k = i - 3
        C.update(b=(0.8, -1.8, -2.4 - 0.6 * k), pel=(20.0, 8.0, 0.0), tor=(36.0 + 4 * k, 10.0 + 1.0 * k, -2.0), h=(-3.0, 8.0, -3.0), feet=(FEET0[0], (-8.2, 1.6, 0.0, -10.0, 18.0)), knee=(0.45, 0.10),
                 rh=("w", (0.6 + 1.0 * k, -27.5, 36.0 - 1.0 * k)), er=(-1.0, 0.15, 0.10), hand_r=dict(dir=(0.34 + 0.12 * k, -0.94, 0.0), ref=(0, 0, -1)), shrug_r=(0, -1.6, 0.8),
                 lh=("t", (13.0, -8.0, 31.0)), el=(0.8, 0.7, -0.2), hand_l=dict(dir=(-0.45, -0.70, 0.50), ref=(0, 0, -1)), mouth=1)
    elif i == 5:
        C.update(b=(0.4, -0.6, -1.4), pel=(9.0, 6.0, 0.0), tor=(17.0, 8.0, 0.0), h=(0.0, 6.0, 0.0), rh=("t", (-10.6, -16.0, 32.0)), er=(-1.0, 0.2, 0.0), lh=("t", (14.0, -10.0, 29.0)))
    else:
        C.update(b=(0.1, 0.3, -0.4), pel=(0.0, 4.0, 0.0), tor=(4.0, 6.5, 0.0), rh=("t", (-13.6, -12.6, 28.4)), lh=("t", (14.2, -11.6, 28.0)))
    return C


# How far he turns while he goes over, so that the fallen man is seen whole
LIE = {0: 40.0, 45: 20.0, 90: 0.0, 135: -12.0, 180: -38.0, 225: 14.0, 270: 0.0, 315: -20.0}


def death(i, deg):
    """1 it takes him on the chin; 2 he stands a moment, the arms come down; 3, 4 over backwards, stiff as a tree; 5 he lands, bounces; 6 = 7."""
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    C = base_pose()
    C.update(turn=LIE[deg] * [0, 0, 0.12, 0.35, 0.75, 1.0, 1.0][i], cx=[0, 0, 0, 0.15, 0.6, 1.0, 1.0][i], hand_r=None, hand_l=None)
    if i == 1:
        C.update(b=(0.0, 1.6, -0.6), pel=(4.0, -3.0, 0.0), tor=(10.0, -12.0, 3.0), h=(24.0, -30.0, 12.0), rh=("t", (-21.0, -8.0, 33.0)), lh=("t", (21.0, -7.0, 32.0)), er=(-0.7, 0.6, -0.3), el=(0.7, 0.6, -0.3), eyes=2, mouth=1, rigid=False)
    elif i == 2:
        C.update(b=(0.0, 0.8, 0.4), pel=(0.0, 0.0, 0.0), tor=(2.0, 2.0, -3.0), h=(4.0, 10.0, -8.0), rh=("t", (-17.4, -1.0, 17.0)), lh=("t", (17.4, -1.0, 17.0)), er=(-0.6, 0.9, 0.0), el=(0.6, 0.9, 0.0), eyes=0, rigid=False)
    else:
        tl = [0, 0, 0, 17.0, 52.0, 88.0, 90.0][i]
        sp = [0, 0, 0, 0.15, 0.6, 1.0, 1.0][i]
        C.update(rigid=False, hang=True, tilt=(tl, 0.0), tpiv=(0.0, 4.0, 0.0), b=(0.0, 0.6, 0.6), pel=(0.0, 0.0, 0.0), tor=(0.0, -2.0 if i < 5 else (4.0 if i == 5 else 0.0), 0.0), h=(8.0 * sp, [0, 0, 0, 4.0, 14.0, -12.0, 0.0][i], 14.0 * sp),
                 rh=("t", (-17.6 - 8.0 * sp, -1.0 + 6.6 * sp - (5.0 if i == 5 else 0), 17.0 + 16.0 * sp)), lh=("t", (17.6 + 8.6 * sp, -1.0 + 6.6 * sp - (6.0 if i == 5 else 0), 17.0 + 9.0 * sp)), er=(-0.6, 0.6, 0.4), el=(0.6, 0.6, 0.2), eyes=0,
                 feet=((7.0 + 2.0 * sp, 0.4, 0.0, 16.0 + 20 * sp, 0.0), (-7.0 - 1.5 * sp, 0.8 - (3.0 if i == 5 else 0), 1.0 * sp, -16.0 - 24 * sp, 0.0)), knee=(0.3, 0.3), lie=1.0 if i >= 5 else 0.6)
    return C


# ---- the way in: he kicks the gate open and takes his time
KN = 20
PALM = dict(dir=(-0.80, -0.25, 0.52), ref=(-0.5, 0.2, -0.8))


def kick(i):
    C = base_pose()
    if i >= KN - 1:
        return channels("idle", 0)
    SOLE = ((0.0, 1.0, 0.10), (0.0, -0.10, 1.0))
    if i == 0:                 # the knee drawn up to the chest, the sole to the viewer
        C.update(b=(3.0, 2.4, -0.4), pel=(8.0, -10.0, 3.0), tor=(-6.0, -4.0, 2.0), h=(0.0, 14.0, 0.0), feet=((4.4, 1.6, 0.0, 22.0, 0.0), (-4.0, -10.0, 26.0, 0.0, 0.0)), foot_r=SOLE, big_r=1.40, knee=(0.3, (-0.25, -0.7, 0.9)),
                 rh=("t", (-19.0, -5.0, 29.0)), lh=("t", (18.0, -8.0, 31.0)), er=(-0.8, 0.7, 0.0), el=(0.8, 0.7, 0.0), mouth=1)
    elif i in (1, 2):          # the kick: the leg straight out at the viewer
        k = i - 1
        C.update(b=(3.4, 0.6, -1.0 - 0.4 * k), pel=(10.0, -20.0, 5.0), tor=(-4.0, -8.0 + 2.0 * k, 2.0), h=(0.0, 24.0, 0.0), feet=((4.0, 2.6, 0.0, 26.0, 0.0), (-2.4, -29.0, 31.0 - 1.0 * k, 0.0, 0.0)), foot_r=SOLE, big_r=1.95, knee=(0.4, (-0.2, -0.3, 1.0)),
                 rh=("t", (-23.0, 2.0, 30.0 + k)), lh=("t", (22.0, -2.0, 33.0 + k)), er=(-0.6, 0.9, 0.0), el=(0.6, 0.9, 0.0), hand_r=None, hand_l=None, mouth=1)
    elif i == 3:               # down hard, in the open gate
        C.update(b=(0.0, -0.6, -3.4), pel=(-4.0, 9.0, 0.0), tor=(-3.0, 8.0, 0.0), h=(0.0, 4.0, 0.0), feet=((10.0, -1.0, 0.0, 24.0, 0.0), (-10.0, -4.0, 0.0, -24.0, 0.0)), knee=(0.7, 0.7), rh=("t", (-19.0, -5.0, 24.0)), lh=("t", (19.0, -4.0, 24.0)), mouth=1)
    else:
        WIDE = ((9.0, -1.8, 0.0, 22.0, 0.0), (-9.4, -2.0, 0.0, -24.0, 0.0))
        C["feet"] = WIDE
        LOW = dict(rh=("t", (-18.4, -3.4, 22.6)), lh=("t", (18.4, -3.4, 22.6)), er=(-0.8, 0.8, 0.0), el=(0.8, 0.8, 0.0), hand_r=dict(dir=(0.05, -0.62, -0.78), ref=(0.3, -0.8, 0)), hand_l=dict(dir=(-0.05, -0.62, -0.78), ref=(-0.3, -0.8, 0)))
        if i in (4, 5):        # a slow look round, the head on one side
            q = 1.0 if i == 4 else -1.0
            C.update(b=(0.6 * q, 0.4, -0.6), tor=(4.0 * q, 5.0, 0.0), h=(40.0 * q, 6.0, -7.0 * q), **LOW)
        elif i == 6:           # the fists meet before the chest
            C.update(b=(0, 0.4, -0.4), tor=(0, 7.0, 0), rh=("t", (-6.0, -15.6, 38.0)), lh=("t", (6.0, -15.6, 38.0)), er=(-1.0, 0.0, -0.1), el=(1.0, 0.0, -0.1), hand_r=dict(dir=(1.0, -0.12, 0.05), ref=(0, 0, -1)), hand_l=dict(dir=(-1.0, -0.12, 0.05), ref=(0, 0, -1)))
        elif i in (7, 8, 9, 10, 11):      # the knuckles of the right hand in the left palm; changed over; the left in the right
            left = i >= 10
            press = i in (8, 11)
            rh, lh = (-6.0, -15.4, 37.4), (6.4, -16.2, 37.6)
            fi, pa = dict(dir=(1.0, -0.20, 0.10), ref=(0, 0, -1)), dict(dir=(-0.86, 0.10, 0.50), ref=(-0.5, 0.0, -0.86))
            if i == 9:
                C.update(rh=("t", (-8.4, -14.6, 38.4)), lh=("t", (8.4, -14.6, 38.0)), hand_r=dict(dir=(0.55, -0.30, 0.75), ref=(0, -1, 0)), hand_l=dict(dir=(-0.55, -0.30, 0.75), ref=(0, -1, 0)), open_r=True, open_l=True)
            elif left:
                C.update(rh=("t", (-lh[0], lh[1], lh[2])), lh=("t", (-rh[0], rh[1], rh[2])), hand_r=dict(dir=(0.86, 0.10, 0.50), ref=(0.5, 0.0, -0.86)), hand_l=dict(dir=(-1.0, -0.20, 0.10), ref=(0, 0, -1)), open_r=True)
            else:
                C.update(rh=("t", rh), lh=("t", lh), hand_r=fi, hand_l=pa, open_l=True)
            q = -1.0 if left else 1.0
            C.update(b=(0, 0.4, -0.4 - (0.8 if press else 0)), tor=(3.0 * q, 7.0 + (3.0 if press else 0), 0), h=(-6.0 * q, 6.0 + (5.0 if press else 0), 3.0 * q), er=(-1.0, 0.0, -0.1), el=(1.0, 0.0, -0.1))
            if press:
                for k_ in ("rh", "lh"):
                    x_, y_, r_ = C[k_][1]
                    C[k_] = ("t", (x_ * 0.80, y_ + 1.2, r_ - 1.0))
                C.update(shrug_r=(0, -0.6, 1.6), shrug_l=(0, -0.6, 1.6))
        elif i in (12, 13):    # the neck to one side, to the other
            q = 1.0 if i == 12 else -1.0
            C.update(b=(0, 0.4, -0.4), tor=(0, 5.0, -2.0 * q), h=(6.0 * q, 2.0, 24.0 * q), rigid=False, shrug_r=(0, 0, 1.2 if q < 0 else -0.6), shrug_l=(0, 0, 1.2 if q > 0 else -0.6), **LOW)
        elif i == 14:          # the arms hang; he grins
            C.update(b=(0, 0.4, 0.0), tor=(0, 5.0, 0), h=(0.0, 3.0, 0.0), mouth=2, **LOW)
        else:                  # 15 to 18: the shoulders roll, the fists come up
            t = (i - 14) / 5.0
            a = 2 * math.pi * (i - 14) / 4.0
            lo_r, lo_l = LOW["rh"][1], LOW["lh"][1]
            C.update(b=(0, 0.4 + 0.4 * t, -0.3), pel=(-4.0 * t, 3.0, 0), tor=(5.0 * math.sin(a) - 3.0 * t, 5.0 + t, 0), feet=mix(WIDE, FEET0, max(0.0, (t - 0.55) / 0.45)), mouth=2 if i < 17 else 0,
                     rh=("t", tuple(lerp(lo_r, RH0[1], ease(t)))), lh=("t", tuple(lerp(lo_l, LH0[1], ease(t)))), er=tuple(lerp((-0.8, 0.8, 0.0), (-1.0, 0.45, 0.10), t)), el=tuple(lerp((0.8, 0.8, 0.0), (1.0, 0.45, 0.10), t)),
                     hand_r=dict(dir=tuple(lerp((0.05, -0.62, -0.78), IN["dir"], ease(t))), ref=(0.2, -0.3, -0.9)), hand_l=dict(dir=tuple(lerp((-0.05, -0.62, -0.78), IN_L["dir"], ease(t))), ref=(-0.2, -0.3, -0.9)),
                     shrug_r=(0, -1.2 * math.cos(a), 1.6 * max(math.sin(a), 0)), shrug_l=(0, 1.2 * math.cos(a), 1.6 * max(-math.sin(a), 0)))
    return C


def grid(x0, y0, rows):
    return [(x0 + i, y0 + j, ch) for j, row in enumerate(rows) for i, ch in enumerate(row) if ch != "."]


# the mouth where it is not simply shut: 1 the teeth clenched, 2 a grin
MOUTH = {1: {"s": grid(-4, 2, ["kttttk", "kkkkkk"]), "se": grid(-5, 2, ["kttttk", "kkkkkk"]), "e": grid(-6, 2, ["ktttk", ".kkk."])},
         2: {"s": grid(-5, 2, ["k......k", ".kttttk.", "..kkkk.."]), "se": grid(-6, 2, ["k.....k", ".ktttk.", "..kkk.."]), "e": grid(-6, 2, ["k...k", ".ttk."])}}
for _m in MOUTH.values():
    _m["sw"] = [(-1 - x, y, ch) for x, y, ch in _m["se"]]
    _m["w"] = [(-1 - x, y, ch) for x, y, ch in _m["e"]]

CX = {}
EYE = pt(2.6, -6.2, 48.7)
NOSE = pt(0.0, -7.0, 47.6)
CHEST = pt(0, -8.8, 36.0)
BACK = pt(0, 8.0, 33.0)

# The small marks, drawn by hand for each side they are seen from. Every point is counted from the pixel of its anchor (nose, chest, back).
#   k near black, o dark brown, h shade, d base, l lit, L pale, w white of the eye, s scar
FACE = {      # anchor: the tip of the nose
    "s": grid(-6, -7, ["...s.......",
                       "...s.......",
                       ".oos....oo.",
                       "..soo..oo..",
                       "..swk..kw..",
                       ".....Ld....",
                       ".s..Lld....",
                       "...hlldh...",
                       "....hhh....",
                       "...kkkkkk..",
                       "..k......k."]),
    "se": grid(-8, -6, ["...s......",
                        "...s......",
                        ".oso...oo.",
                        "..sooo.o..",
                        "..swkdLk..",
                        "..s..dLl..",
                        ".....dllL.",
                        "......hhh.",
                        "....kkkkk.",
                        "...k......"]),
    "e": grid(-10, -5, [".....s....",
                        ".....s....",
                        "hh..soo...",
                        "o.h..soo..",
                        "h.h..swk..",
                        ".hh..s....",
                        ".......hh.",
                        ".....kkkk."]),
    "ne": grid(-9, 0, ["..hh.", ".hod.", ".hh.."]),
    "n": grid(-3, 5, [".dddd.", "h....h", ".hhhh."]),
}
FACE["sw"] = [(-1 - x, y, "o" if ch == "s" and y == -4 else "o" if ch == "s" and y == -3 else ch) for x, y, ch in FACE["se"] if not (ch == "s" and y in (-6, -5, -2, -1))] + [(-1, -5, "s"), (-1, -6, "s"), (-2, -1, "s")]
FACE["w"] = [(-1 - x, y, "o" if ch == "s" else ch) for x, y, ch in FACE["e"] if not (ch == "s" and y in (-5, -4, -1, 0))]
FACE["nw"] = [(-1 - x, y, ch) for x, y, ch in FACE["ne"]]

# the cord with its teeth, and the hair under it; anchor: the middle of the chest.   t tooth, T its point
CHESTS = {
    "s": grid(-3, -6, ["o........o",
                       ".o......o.",
                       ".toooooto.",
                       ".T.t.t..T.",
                       "...T.T....",
                       ".h......h.",
                       "..hhoohh..",
                       "...hooh...",
                       "....oh....",
                       "....h.....",
                       "....o....."]),
    "se": grid(-6, -6, ["o.......o",
                        ".o.....o.",
                        ".tooooto.",
                        ".T.t.tT..",
                        "...T.T...",
                        ".h.....h.",
                        "..hhooh..",
                        "...hoh...",
                        "....o....",
                        "....h...."]),
    "e": grid(-5, -4, ["oo..", ".to.", ".Tto", "..T."]),
}
CHESTS["sw"] = [(-1 - x, y, ch) for x, y, ch in CHESTS["se"]]
CHESTS["w"] = [(-1 - x, y, ch) for x, y, ch in CHESTS["e"]]

# the back of the vest: the old gashes (the seam and its gut stitches are painted on the hide itself); anchor: between
# the shoulder blades
BACKS = {
    "n": grid(-10, -6, ["............v........",
                        ".............v...v...",
                        "..............v...v..",
                        "...........v...v...v.",
                        "............v...v....",
                        ".............v...v...",
                        "..............v......",
                        "...............v....."]),
    "ne": grid(-5, -6, ["..............",
                        "....v.........",
                        ".....v..v.....",
                        "......v..v....",
                        "...v...v......",
                        "....v...v.....",
                        ".....v........",
                        "......v......."]),
}
BACKS["nw"] = [(x + 1, y, ch) for x, y, ch in BACKS["ne"]]


def side_of(v):
    """Which way a direction looks in the picture: s, se, e ..."""
    a = math.degrees(math.atan2(float(v[0]), -float(v[1])))
    b = abs(a)
    return "s" if b < 25 else ("se" if a > 0 else "sw") if b < 68 else ("e" if a > 0 else "w") if b < 112 else ("ne" if a > 0 else "nw") if b < 152 else "n"


class Bruiser:
    name, top_row, rigid = UNIT, TOP_ROW, ("head",)
    thin = ()
    rig = rig
    cam = Cam(1.0 / U, 64.0)

    def __init__(self):
        self.side = {}

    lying = False

    def decals(self, pidx, rest, reg, backf):
        reg = decals(pidx, rest, reg, backf)
        if self.lying:                     # shut eyes, brows, the mouth, the scar, the cord of teeth: painted on, so that they lie down with him
            x, y, r = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U * C30
            h = (pidx == PN["head"]) & (y < 0) | (pidx == PN["brow"])
            reg[h & (np.abs(r - 49.9 + 0.25 * np.abs(x)) < 0.55) & (np.abs(x) > 1.2) & (np.abs(x) < 4.6)] = RI["stubble"]
            reg[h & (np.abs(r - 47.9) < 0.50) & (np.abs(x) > 1.5) & (np.abs(x) < 4.2)] = RI["vestl"]
            reg[h & (np.abs(r - 45.0) < 0.55) & (np.abs(x) < 3.0)] = RI["vestl"]
            reg[h & (np.abs(x + 3.4 - 0.25 * (r - 49.0)) < 0.55) & (r > 46.8) & (r < 51.8) & (y < -2.0)] = RI["scar"]
            t = np.isin(pidx, [PN["torso"], PN["pec_l"], PN["pec_r"]]) & (y < 0)
            c = 36.4 + 0.055 * x * x
            reg[t & (np.abs(r - c) < 0.45) & (np.abs(x) < 7.5)] = RI["vestl"]
            reg[t & (r < c - 0.3) & (r > c - 2.4) & (np.abs(x) < 5.6) & ((x + 0.7) % 2.8 < 1.4)] = RI["tooth"]
            reg[t & (np.abs(x) < 0.32 * (r - 27.5)) & (np.abs(x) < 3.0) & (r > 28.5) & (r < 33.2)] = RI["hair"]
        return reg

    def pose(self, anim, f, deg, probe=False):
        cam = self.cam
        C = channels(anim, f, deg)
        vy = VIEW_YAW[deg] * (1.0 if anim != "death" else [1, 0.6, 0.6, 0.3, 0, 0, 0, 0][int(f)])
        j = J.solve(C, deg, cam, vy)
        for s_ in "lr":                    # a foot aimed by hand: the kick
            if C.get("foot_" + s_):
                S_, K_, A_, FM = j["legs"][s_]
                j["legs"][s_] = (S_, K_, A_, T(A_) @ R4(aim((0, 0, 1), (0, -1, 0), *C["foot_" + s_])))
        ROOT, BP, BT, HW = j["ROOT"], j["BP"], j["BT"], j["HW"]
        W = np.zeros((rig.nv, 3))
        gone = xform(ROOT @ BT, pt(0, 0, 30))
        for p in PARTS:
            n, V, sl = p["name"], p["V"], p["sl"]
            if n in HEAD_PARTS:
                W[sl] = xform(HW, V)
                continue
            if n in ("torso", "pec_l", "pec_r", "vest"):
                if C["breath"]:            # the chest fills
                    V = V.copy()
                    k = np.exp(-((V[:, 2] * C30 / U - 34.0) / 6.0) ** 2) * C["breath"]
                    V[:, 0] *= 1 + 0.030 * k
                    V[:, 1] *= 1 + 0.060 * k
                Vr = xform(BT, V)
            elif n in ("hips", "belt", "plate"):
                Vr = xform(BP, V)
            else:
                k, s2 = n.rsplit("_", 1)
                if k in ("hand", "brass") and C["open_" + s2] or k == "handopen" and not C["open_" + s2]:
                    W[sl] = gone
                    continue
                if k == "foot" and s2 == "r" and C["big_r"] != 1.0:
                    V = V * C["big_r"]
                Vr = J.limb_part("hand_" + s2 if k in ("brass", "handopen") else n, V, j)
            W[sl] = xform(ROOT, Vr)
        move = np.zeros(3)
        if probe:
            return W
        self.lying = anim == "death" and f not in (0, 2)       # the head thrown back: the face is painted on
        if anim == "death" and f > 0:
            if deg not in CX:              # lying, the whole of him stands in the middle of the cell
                xs = self.pose("death", 6, deg, probe=True)[:, 0]
                CX[deg] = -0.5 * float(xs.min() + xs.max())
            move[0] = CX[deg] * C["cx"]
            if C["tilt"]:                  # nothing of him goes into the floor
                W[:, 2] -= min(float(W[:, 2].min()), 0.0)
            over = (BOT_ROW - 0.05 - cam.ay) / cam.s + float((W @ UPV).min())
            move[1] = max(-over, 0.0) / math.sin(ELEV)
        W += move
        if anim != "death":
            over = (cam.cell - 8 - 0.05 - cam.ay) / cam.s + W @ UPV
            W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
        R3 = ROOT[:3, :3]
        lat = float((R3 @ np.array([1.0, 0, 0])) @ VIEW)
        far = [f"{n}_{s_}" for n in ("leg", "shin", "foot", "arm", "fore") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if not C["tilt"] else []
        BW = ROOT @ BT
        mv = lambda M, q: xform(M, q) + move
        return dict(W=W, C=C, deg=deg, anim=anim, f=f, far=far, eyes=(mv(HW, EYE * (-1, 1, 1)), mv(HW, EYE)), nose=mv(HW, NOSE), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), up=HW[:3, :3] @ np.array([0, 0, 1.0]),
                    chest=mv(BW, CHEST), cfwd=BW[:3, :3] @ np.array([0, -1.0, 0]), back=mv(BW, BACK))

    # ---- the small marks
    COL = dict(k=C_OUT, o=C_STUB, h=C_SHADE, d=C_BASE, l=C_LIT, L=C_PALE, w=C_WHITE, s=C_SCAR, t=C_TOOTH, T=C_TOOTH2, p=C_GUT, v=C_DARK)

    def plan(self, P, S):
        self.side[P["deg"]] = (side_of(P["fwd"]), side_of(P["cfwd"]))
        if S is not None and "--dbg" in ARGV:
            print("dbg", P["deg"], self.side[P["deg"]], "nose", self.cam.project(P["nose"]), "chest", self.cam.project(P["chest"]), "back", self.cam.project(P["back"]))

    def put(self, img, ok, at, marks):
        N = img.shape[0]
        x0, y0 = (int(math.floor(v + 1e-6)) for v in self.cam.project(at))
        for dx, dy, ch in marks:
            x, y = x0 + dx, y0 + dy
            if 0 < x < N and 0 < y < N and ok[y, x]:
                img[y, x] = self.COL[ch]

    def stamps(self, img, S, B, P):
        C, g = P["C"], S["g"]
        inner = S["solid"] & (img != C_OUT)
        steady = P["anim"] in ("idle", "walk")
        fs, cs = self.side[P["deg"]] if steady else (side_of(P["fwd"]), side_of(P["cfwd"]))
        if P["anim"] == "death" and P["f"] not in (0, 2):
            return                         # lying, the face and the teeth are painted on the body itself (decals)
        if P["anim"] == "attack":
            fs = self.side[P["deg"]][0]
        self.put(img, inner & (g == rig.gi("torso")), P["chest"], CHESTS.get(cs, []))
        self.put(img, inner & (g == rig.gi("vest")), P["back"], BACKS.get(cs, []))
        face = FACE[fs]
        if C["eyes"] == 0:                 # shut
            face = [(x, y, "h" if ch in "wk" and y == -3 + (fs in ("se", "sw")) * 1 - (fs in ("e", "w")) * -2 else ch) for x, y, ch in face]
        if C["mouth"] and fs in ("s", "se", "sw", "e", "w"):
            # the mouth open: clenched teeth (1), a grin (2)
            my = 2 if fs != "e" and fs != "w" else 2
            face = [(x, y, ch) for x, y, ch in face if y <= 1] + MOUTH[C["mouth"]][fs]
        self.put(img, inner & (g == rig.gi("head")), P["nose"], face)

    def over(self, img, S, B, P):
        """A bald crown is round: one or two pixels standing alone on top of it are taken off."""
        y = int(np.argmax((img != -1).any(1)))
        x = np.nonzero(img[y] != -1)[0]
        if len(x) <= 2 and (img[y, x] == C_OUT).all() and (S["g"][y + 1, x] == rig.gi("head")).all():
            img[y, x] = -1
            img[y + 1, x] = C_OUT
        return None


u = Bruiser()
st = Studio(u, HERE)
st.fit(("head",), ("foot_l", "foot_r"))
st.run([("kick", KN, 96)])
os._exit(0)
