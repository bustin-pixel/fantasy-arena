"""The Silencer (unit id `silencer`) -- the rare of the Rogue's Den, the guild's executioner.

  tools/blender-sprites/den_silencer/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4 | --big 1.5 [--cell 168]]

  --big 1.5 is him as the dungeon meets him since 2026-12-27: the same model rendered half again as large (-> out_big/, cell 168, ground point
  (84, 160); the way in: cell 144, (72, 136)). What is stamped or counted in whole pixels has its own larger drawing (BIG below): the slits, the
  thread, the stitches on his back, the crack, the piece of the mask, the red a blade leaves behind it.

It began as a copy of the approved rogue family (../rogues/rogue.py), which it redrew byte for byte (the Assassin, 48 files of 48) before
anything was changed. The camera, light, ray cast, per-pixel decision, outline and export are the roster's (raycore.py, denfig.py); the
body, clothes, palette, poses and the way in are new, and nothing of the rogue is in it.

WHO IT IS
  A long narrow shape in a black cloak with a cold light side. A high pointed hood; in it no face but a smooth black mask, two thin
  slanted red slits, and a red thread stitched across where the mouth would be. Two long straight narrow blades, dark steel with a
  glowing red edge, one in each hand, held low and outward: a pommel, a fist round the
  grip, a pale guard, and only then the blade, at an angle to the forearm (CARRY). It has two attacks, used in turn: the one-two stab and the
  crossing cut. A thin red cord for a belt.

WHAT KEEPS THE SMALL THINGS STEADY
  The hood moves in whole pixels. The slits, the thread, the crack and the stitch on its back are stamps: their pixels are chosen once per
  view and only carried along. The red of a blade is coloured by the place along the blade, not by the light.

Output (./out, the game's contract): cell 112, alpha 0 or 255, anchor (56, 104); silencer_<dir>.png, _{idle,walk,attack,attack_slash,death}.png (8 frames),
silencer_corpse_<dir>.png, all eight dirs rendered for real. out/enter/silencer_s_reveal.png: 14 frames, cell 96, anchor (48, 88).

Model axes: X = side (+X is its LEFT), -Y = front, Z = up. Everything is written in sprite pixels: pt(x, y, rows).
"""

import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from raycore import *          # noqa: E402,F401,F403
from denfig import *           # noqa: E402,F401,F403

UNIT = "silencer"
SC = float(arg("--big", 1))    # 1: the Silencer as he was approved; 1.5: the rare, half again as big
BIG = SC > 1
CELL = int(arg("--cell", 8 * math.ceil(14 * SC)))      # 112: 80 was too narrow for a blade of 24 px at the end of an outstretched arm; it is no bigger for it
TOP_ROW = 19 if not BIG else 73 - int(round(54 * SC))      # the point of the hood in the s still (outline row): 54 px, or 81
if BIG and "--out" not in ARGV:
    ARGV += ["--out", os.path.join(HERE, "out_big")]

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "cloak":  ("1c1a22", "343241", "565468", "6f6d86", "8b89a3"),
    "hood":   ("1c1a22", "343241", "565468", "6f6d86", "a9a7c0"),
    "crease": ("1c1a22",) * 5,
    "lining": ("15131c",) * 5,
    "suit":   ("15131c", "24222e", "343241", "565468", "565468"),
    "mask":   ("0b0a10", "15131c", "24222e", "565468", "565468"),
    "void":   ("0b0a10",) * 5,
    "cord":   ("7f1d1d", "b91c1c", "ef4444", "ef4444", "ef4444"),
    "steel":  ("2b2f3a", "434857", "6c7486", "a9b2c2", "a9b2c2"),
    "redge":  ("b91c1c",) * 5,
    "wrap":   ("24222e", "343241", "565468", "8b89a3", "8b89a3"),
    "hilt":   ("6c7486", "a9b2c2", "a9b2c2", "d5dbe6", "d5dbe6"),
    "glove":  ("343241", "565468", "8b89a3", "a9a7c0", "a9a7c0"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("cloak", "cloak", 1.0, 0.02, 0.50, 0.80, 1, True),
    ("mantle", "cloak", 1.0, 0.05, 0.56, 0.84, 1, True),
    ("sleeve", "cloak", 1.0, -0.02, 0.44, 0.78, 1, False),
    ("hood", "hood", 1.0, 0.04, 0.55, 0.84, 1, False),
    ("crease", "crease", 1.2, 0, 9, 9, 0, False),
    ("lining", "lining", 0.8, 0, 9, 9, 0, False),
    ("suit", "suit", 1.0, 0.05, 0.55, 0.90, 0, True),
    ("mask", "mask", 1.2, 0.10, 0.60, 0.86, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("cord", "cord", 1.1, -0.10, 0.50, 9, 0, False),
    ("steel", "steel", 1.2, -0.45, 0.25, 0.80, 0, False),
    ("redge", "redge", 1.15, 0, 9, 9, 0, False),
    ("wrap", "wrap", 1.1, 0.0, 0.42, 0.86, 0, False),
    ("hilt", "hilt", 1.7, -0.30, 0.30, 0.86, 0, False),
    ("glove", "glove", 1.1, -0.20, 0.35, 0.80, 0, False),
]
if BIG:                        # room for a second, softer set of folds between the deep ones
    RAMPS["fold"] = (RAMPS["cloak"][1],) * 5
    REGIONS = [r if r[0] != "crease" else r[:2] + (1.7,) + r[3:] for r in REGIONS] + [("fold", "fold", 1.5, 0, 9, 9, 0, False)]      # (thin lines win their pixels: they never break into dots)
GROUPS = ["", "cloak", "mantle", "hood", "torso", "skirt", "cord", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r",
          "foot_l", "foot_r", "blade_r", "blade_l"]
rig = Rig("08070c", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_RED, C_RED2, C_HOT, C_DIM = rig.ci("ff3b30"), rig.ci("b91c1c"), rig.ci("ffb09a"), rig.ci("4a141a")
C_THR, C_THR2, C_CRACK, C_VOID = rig.ci("ef4444"), rig.ci("7f1d1d"), rig.ci("a9a7c0"), rig.ci("0b0a10")
C_GLOW = rig.ci("4a141a")

# ------------------------------------------------------------------- bones ----
HIP, WST, NECK = pt(0, 0.4, 22.5), pt(0, 0.3, 25.0), pt(0, -0.1, 37.0)
SHO, HJ = pt(4.8, 0.4, 34.6), pt(2.3, 0.4, 21.6)
BN = Bones(HIP, WST, NECK, SHO, HJ, 9.8 * U, 9.8 * U, 11.9 * U, 11.9 * U)

# ------------------------------------------------------------------- parts ----
rig.part("torso", ptube([(20.6, 3.9, 3.3, 0, 0.4), (25.0, 3.5, 3.0, 0, 0.3), (30.5, 4.4, 3.5), (34.6, 4.5, 3.2), (36.4, 2.6, 2.2), (38.6, 1.8, 1.7)], seg=24), "suit", group="torso")


# ---- the narrow coat under the cloak: split in front, down to the shins
SKN, SKV, SK_TOP = 96, 14, 25.4


def skirt_fn(u, v):
    a = 2 * math.pi * u
    low = 11.0 + 1.2 * math.sin(6 * a + 0.8) + 7.0 * max(0.0, math.cos(a)) ** 10
    r = SK_TOP - (SK_TOP - low) * v
    f = 1.0 + 0.05 * v * math.cos(7 * a)
    return tuple(pt((3.8 + 1.9 * v) * f * math.sin(a), 0.4 - (3.3 + 1.6 * v) * f * math.cos(a), r))


SK_A = np.array([2 * math.pi * (i / SKN) for _ in range(SKV + 1) for i in range(SKN)])
rig.part("skirt", band(skirt_fn, SKN, SKV), "suit", "lining", group="skirt", center=axis_center)

# ---- the cloak: open in front; its shape is worked out anew for every pose (cloak_pts), v = 0 at the neck, 1 at the hem
CLU, CLV, CL_TOP, CL_WST = 150, 30, 36.6, 25.0
_uu, _vv = np.meshgrid(np.arange(CLU + 1) / CLU, np.arange(CLV + 1) / CLV)
CU, CV = _uu.ravel(), _vv.ravel()


def hem_r(u):
    """The torn hem: rows above the ground; long points, a few deep tears."""
    t = 9.0 * u
    saw = 1.0 - np.abs(2.0 * (t - np.floor(t)) - 1.0)          # 1 in the middle of a rag, 0 between two
    n = np.floor(t)
    deep = 1.6 + 1.9 * np.abs(np.sin(n * 2.4 + 1.0))
    return 1.2 + deep * (1.0 - saw) ** 1.2 + 0.9 * np.abs(np.sin(n * 1.7))


def cloak_pts(gap=(0.50, 0.62), slim=1.0, flut=0.0, ph=0.0):
    """Rest shape of the cloak: (x, y, rows) for every vertex, and its angle (0 = front)."""
    ga = gap[0] + (gap[1] - gap[0]) * CV
    a = ga + (2 * math.pi - 2 * ga) * CU
    r = CL_TOP - (CL_TOP - hem_r(CU)) * CV
    rx = np.interp(r, [0, 8, 16, 26, 32, 34.6, 36.0, 36.8], [8.9, 8.2, 7.2, 6.3, 6.2, 5.6, 4.2, 2.8]) * slim
    ry = np.interp(r, [0, 8, 16, 26, 32, 34.6, 36.0, 36.8], [7.6, 6.9, 6.0, 5.3, 5.0, 4.4, 3.4, 2.4]) * slim
    low = np.clip((30.0 - r) / 30.0, 0, 1)
    f = 1.0 + 0.085 * low * np.cos(9 * a + 0.4) + flut * low * np.sin(4 * a + ph)
    return np.stack([rx * f * np.sin(a), 0.5 - ry * f * np.cos(a), r], 1), a


_c0, _a0 = cloak_pts()
_cf = []
for _j in range(CLV):
    for _i in range(CLU):
        _k = _j * (CLU + 1) + _i
        _cf.append((_k, _k + 1, _k + CLU + 2, _k + CLU + 1))
rig.part("cloak", ([tuple(pt(*p)) for p in _c0], _cf), "cloak", "lining", group="cloak", center=axis_center, rest=np.stack([CU, CV, _c0[:, 2]], 1))


def mantle_fn(u, v):
    """Two layers' worth of shoulder: a short cape in sharp points, longest over the arms and down the back."""
    a = 2 * math.pi * u
    t = 8.0 * u + 0.5
    saw = 1.0 - abs(2.0 * (t - math.floor(t)) - 1.0)
    low = 32.6 - 2.2 * abs(math.sin(a)) - 1.4 * (0.5 - 0.5 * math.cos(a)) - 3.2 * saw + 1.2
    r = 38.6 - (38.6 - low) * v
    k = math.sin(0.5 * math.pi * min(v * 1.25, 1.0))
    return tuple(pt((3.0 + 4.3 * k + 0.5 * v) * math.sin(a), 0.4 - (2.8 + 2.9 * k + 0.4 * v) * math.cos(a), r))


rig.part("mantle", band(mantle_fn, 128, 12), "mantle", "lining", group="mantle", center=axis_center, caster=False)

# ---- the hood: high, narrow, drawn out to a point; a tall pointed mouth
_HOOD = [(35.6, 5.4, 5.0, 0.0), (37.0, 6.4, 6.0, -0.2), (40.0, 6.9, 6.5, -0.3), (43.4, 6.6, 6.5, -0.2), (46.4, 5.4, 5.6, 0.4), (49.0, 3.7, 4.2, 1.3), (51.4, 2.1, 2.6, 2.3), (53.6, 0.9, 1.1, 3.3), (54.6, 0.15, 0.2, 3.8)]
OPEN_LO, OPEN_HI, OPEN_W = 36.4, 48.2, 5.4
HNU = 72


def open_w(r):
    t = (r - OPEN_LO) / (OPEN_HI - OPEN_LO)
    if not 0 < t < 1:
        return 0.0
    return OPEN_W * (math.sin(math.pi * min(t / 0.76, 1.0) * 0.5) ** 0.55 if t < 0.38 else 1.0 - 0.96 * ((t - 0.38) / 0.62) ** 1.7)


_rows = catmull(_HOOD, 6)


def _hood_pt(j, a):
    r, rx, ry, cy = _rows[j]
    return tuple(pt(rx * math.sin(a), cy - ry * math.cos(a) - 0.7 * max(math.cos(a), 0.0) ** 6, r))


def _hood_edge(j):
    w = open_w(_rows[j][0])
    return math.asin(min(w / max(_rows[j][1], 1e-6), 0.98)) if w > 0 else 0.0


_V, _F = [], []
for _j in range(len(_rows)):
    _ae = _hood_edge(_j)
    for _i in range(HNU + 1):
        _V.append(_hood_pt(_j, _ae + (2 * math.pi - 2 * _ae) * _i / HNU))
    if _j:
        for _i in range(HNU):
            _a = (_j - 1) * (HNU + 1) + _i
            _F.append((_a, _a + 1, _a + HNU + 2, _a + HNU + 1))
rig.part("hood", (_V, _F), "hood", "void", group="hood", center=path_center([tuple(pt(0, _r[3], _r[0])) for _r in _rows]))
_op = [j for j in range(len(_rows)) if _hood_edge(j) > 0]
_edge = [_hood_pt(j, _hood_edge(j)) for j in _op]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.10 * U, p[2]) for p in _edge]
    _pp = [(0.0, _pp[0][1] - 0.2 * U, _pp[0][2] - 0.4 * U)] + _pp + [(0.0, _pp[-1][1] - 0.2 * U, _pp[-1][2] + 0.4 * U)]
    rig.part(_nm, sweep(_pp, 0.50 * U, seg=6, up=(0, 1, 0)), "hood", group="hood", caster=False, center=path_center(_pp))
rig.part("dark", pball(11.4, 10.0, 14.0, (0, 0.8, 42.0), nu=16, nv=10), "void", group="hood", caster=False)
rig.part("mask", pball(9.6, 9.4, 13.2, (0, -1.0, 41.4), n1=0.9, n2=0.9, nu=18, nv=12), "mask", group="hood", caster=False)
HEAD = ("hood", "lip_l", "lip_r", "dark", "mask")
EYE, MOUTH = pt(2.9, -5.6, 43.4), pt(0, -5.7, 38.8)
STITCH = pt(0, 6.2, 34.0)

# ---- the cord: a thin red line round the waist, two ends hanging
rig.part("cord", ptube([(24.2, 3.6, 3.1, 0, 0.3), (24.5, 4.3, 3.8, 0, 0.3), (25.3, 4.3, 3.8, 0, 0.3), (25.6, 3.6, 3.1, 0, 0.3)], seg=28, sub=1, caps=(False, False)), "cord", group="cord", center=axis_center, caster=False)
KNOT = pt(1.7, -3.9, 24.4)
_ta = [tuple(KNOT + pt(0.2 + 0.4 * i / 8, -0.5 - 1.2 * i / 8, -9.5 * i / 8)) for i in range(9)]
_tb = [tuple(KNOT + pt(0.7 + 1.5 * i / 8, -0.3 - 0.8 * i / 8, -5.5 * i / 8)) for i in range(9)]
_tr = lambda t: (0.40 + 0.25 * math.exp(-((t - 0.92) / 0.08) ** 2)) * U
rig.part("tails", merge(sweep(_ta, _tr, seg=6, up=(0, 1, 0)), sweep(_tb, _tr, seg=6, up=(0, 1, 0)), ball(1.5, 1.4, 1.6, tuple(KNOT / U), nu=8, nv=6)), "cord", group="cord", caster=False,
         center=path_center(_ta, _tb))

# ---- arms: a narrow black sleeve, the forearm bound, a gloved fist. legs: bound shins, soft boots
for _s in "rl":
    rig.part(f"arm_{_s}", utube([(1.2, 1.2, 1.3), (-0.4, 1.9, 2.1), (-5.0, 1.75, 1.9), (-9.8, 1.7, 1.8), (-11.0, 1.0, 1.1)], seg=16), "sleeve", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-1.2, 1.1, 1.1), (0.4, 1.7, 1.8), (5.0, 1.65, 1.7), (9.4, 1.3, 1.3)], seg=16), "wrap", group=f"fore_{_s}", center=axis_center, caster=False)
    rig.part(f"hand_{_s}", ball(3.0, 3.1, 3.4, (0, 0, 0.4), 0.8, 0.8, 12, 8), "glove", group=f"hand_{_s}", caster=False)
for _s in "lr":
    rig.part(f"leg_{_s}", utube([(1.0, 1.4, 1.5), (-1.0, 2.2, 2.4), (-6.0, 2.0, 2.1), (-11.9, 1.7, 1.8), (-13.0, 1.0, 1.1)], seg=14), "suit", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(1.0, 1.0, 1.1), (-0.6, 1.8, 1.9), (-4.0, 1.8, 2.0, 0, 0.3), (-10.5, 1.4, 1.5), (-12.6, 1.4, 1.5)], seg=14), "wrap", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", ball(3.0, 7.4, 2.6, (0, -1.8, -0.9), 0.8, 0.85, 12, 6), "suit", group=f"foot_{_s}", caster=False)

# ---- the blades: origin in the fist, +Z along the blade, +X the side of the red edge; long, straight, narrow
BL_L = 24.0
BLADE = ("steel", "edge_", "grip_", "hilt_")
GUARD = (6.4, 2.6, 1.2)        # clear of the fist, so the hand is seen to close round a grip


def blade_geo(x0, x1, th, tip):
    """A straight plate from x0 to x1 (pixels), its end cut slantwise at `tip` (the lengths of either side)."""
    V, F = [], []
    secs = [(4.4, 0.0), (9.0, 0.0), (17.0, 0.0), (1.0, 1.0)]
    for z, e in secs:
        za, zb = (z, z) if not e else tip
        t = th if not e else 0.25
        V += [(x0 * U, -t * U, za * U), (x1 * U, -t * U, zb * U), (x1 * U, t * U, zb * U), (x0 * U, t * U, za * U)]
    for i in range(3):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            F.append((a, b, b + 4, a + 4))
    F += [(3, 2, 1, 0), (12, 13, 14, 15)]
    return V, F


for _s in "rl":
    _c = seg_center(((0, 0, 0), (0, 0, BL_L * U)))
    rig.part(f"steel_{_s}", blade_geo(-1.10, 0.42, 0.62, (20.6, 22.6)), "steel", group=f"blade_{_s}", smooth=False, caster=False)
    rig.part(f"edge_{_s}", blade_geo(0.42, 1.38, 0.50, (22.6, BL_L)), "redge", group=f"blade_{_s}", smooth=False, caster=False)
    rig.part(f"grip_{_s}", utube([(-3.8, 0.8, 0.8), (-3.2, 0.95, 0.95), (4.0, 0.9, 0.9)], seg=8, sub=1), "wrap", group=f"blade_{_s}", caster=False, center=seg_center(((0, 0, -4 * U), (0, 0, 2 * U))))
    rig.part(f"hilt_{_s}", merge(ball(*GUARD, (0.1, 0, 4.1), 0.6, 0.8, 12, 6), ball(2.1, 2.1, 1.9, (0, 0, -5.0), nu=8, nv=6)), "hilt", group=f"blade_{_s}", caster=False,
             center=seg_center(((-1.6 * U, 0, 4.1 * U), (1.6 * U, 0, 4.1 * U)), ((0, 0, -5.2 * U), (0, 0, -4.8 * U))))
rig.freeze()
PN, PARTS = rig.pn, rig.parts

ARMS = ["arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
INNER = ["torso", "skirt", "cord"]
rig.set_gap(INNER, INNER, 9.0, both=True)
rig.set_gap("torso", "mantle", 0.010)
rig.set_gap(["cloak"] + ARMS, "mantle", 0.010)
rig.set_gap(["mantle", "cloak"] + ARMS + INNER, "hood", 0.010)
rig.set_gap(INNER + LEGS, "cloak", 0.010)
rig.set_gap("cloak", INNER + LEGS, 0.030)
rig.set_gap(LEGS, "skirt", 0.010)
rig.set_gap("skirt", LEGS, 0.012)
rig.set_gap(["cloak", "mantle", "hood"] + INNER, ARMS, 0.012)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    rig.set_gap(["cloak", "mantle", "hood"] + INNER + ARMS + LEGS, f"blade_{_s}", 0.010)
    rig.set_gap(f"blade_{_s}", f"hand_{_s}", 9.0, both=True)
rig.set_gap("blade_l", "blade_r", 0.004)
rig.set_gap("blade_r", "blade_l", 0.004)

FOLDS = [(0.10, 0.30), (0.21, 0.42), (0.315, 0.34), (0.42, 0.46), (0.53, 0.32), (0.63, 0.46), (0.735, 0.36), (0.85, 0.40)]
FOLD_W = 0.0085
SOFT = [(0.155, 0.60), (0.368, 0.64), (0.475, 0.74), (0.583, 0.62), (0.793, 0.66)] if BIG else []


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    cl = (pidx == PN["cloak"]) & ~backf
    u, v = rest[:, 0], rest[:, 1]
    for u0, top in SOFT:
        reg[cl & (v > top) & (np.abs(u - u0 + 0.006 * np.sin(8 * v)) < 0.0085)] = RI["fold"]
    for u0, top in FOLDS:
        reg[cl & (v > top) & (np.abs(u - u0 - 0.008 * np.sin(9 * v)) < FOLD_W)] = RI["crease"]
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    hd = (pidx == PN["hood"]) & (reg == RI["hood"])
    reg[hd & (y > 0.5) & (np.abs(x + 0.55) < 0.50) & (r < 49.5)] = RI["crease"]
    for s in "lr":             # the binding of forearms and shins
        q = (pidx == PN[f"shin_{s}"]) & (((z + 0.5 * x) % 3.0) < 0.9) & (z > -11.5)
        reg[q] = RI["suit"]
        q = (pidx == PN[f"fore_{s}"]) & (((z + 0.5 * x) % 3.0) < 0.9)
        reg[q] = RI["suit"]
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0)
VIEW_YAW = {0: 0.0, 45: -12.0, 90: -30.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 30.0, 315: 12.0}      # the hood turns a little to the picture, so the mask shows
FEET0 = ((3.4, -2.6, 0.0, 12.0, 0.0), (-3.4, 0.8, 0.0, -14.0, 0.0))
HAND0, BLS0 = (9.8, -4.0, 20.4), (0.80, -0.60, 0.10)      # the left hand's; the right is its mirror image (the fallen, the way in)
# How the two blades are carried, view by view: the arm hangs a little bent, and the blade stands out of the fist at a good angle to the
# forearm (40 degrees and more), on the picture as well as in the model -- a blade that runs on from the forearm looks as if it grew out of it.
# (hand, blade, how far the flat is turned to the camera) as a LEFT hand has them; "far" and "near" to the camera.
_FAR, _BACK = ((9.4, -1.6, 20.0), (0.50, -0.79, -0.34), 0.0), ((9.4, -1.4, 19.8), (0.58, -0.50, -0.64), 0.2)
_SIDE, _FRONT, _REAR = ((9.4, -1.8, 20.0), (0.30, -0.93, -0.14), 0.8), ((9.4, -1.8, 20.2), (0.10, -0.96, -0.22), 0.5), ((9.4, -1.6, 20.0), (0.50, -0.79, -0.34), 0.5)
_OVER = ((9.0, -6.4, 21.8), (0.40, -0.88, -0.24), 0.5)
CARRY = {0: (_FAR, _FAR), 45: (_FAR, _FRONT), 90: (_OVER, _SIDE), 135: (_FAR, _REAR), 180: (_BACK, _BACK), 225: (_REAR, _FAR), 270: (_SIDE, _OVER), 315: (_FRONT, _FAR)}      # (left, right)


def flat_to(ax, sd, deg, k):
    """The side of the blade, turned by the share k so that its flat (and the width of the guard) faces the camera."""
    ax = unitv(ax)
    sd = np.array(sd, dtype=float)
    sd = unitv(sd - ax * float(sd @ ax))
    c = np.cross(ax, rot("z", deg).T @ VIEW)
    if k <= 0 or np.linalg.norm(c) < 0.05:
        return tuple(sd)
    c = unitv(c)
    return tuple(unitv(sd * (1 - k) + c * (k if float(c @ sd) >= 0 else -k)))


def carry(deg):
    (l, la, lk), (r_, ra, rk) = CARRY[deg]
    m = lambda v: (-v[0], v[1], v[2])
    return dict(lh=("t", l), rh=("t", m(r_)), axl=la, axr=m(ra), sdl=flat_to(la, BLS0, deg, lk), sdr=flat_to(m(ra), m(BLS0), deg, rk))


def pair(p, k="t"):
    return (k, (-p[0], p[1], p[2])), (k, tuple(p))


def base_pose():
    rh, lh = pair(HAND0)
    return dict(b=(0.0, 0.0, -0.4), pel=(0.0, 0.0, 0.0), tor=(0.0, 4.0, 0.0), h=(0.0, 4.0, 0.0), rigid=True, hd=(0, 0), feet=FEET0, knee=(0.12, 0.12), rh=rh, lh=lh, er=(-0.5, 0.9, 0.0), el=(0.5, 0.9, 0.0),
                axr=(-0.38, -0.24, -0.89), axl=(0.32, -0.48, -0.82), still=False, sdr=(-BLS0[0], BLS0[1], BLS0[2]), sdl=BLS0, turn=0.0,
                gap=(0.58, 0.86), slim=1.0, flare=0.0, heap=0.0, black=False, arc=0, shard=False, sway=(0.0, 0.0), flut=(0.012, 0.0), lift=0.0, wind=0.0,
                eyes=1, crack=0, on=(1.0, 1.0), hot=0.0, stab=None, show=(True, True), free=(None, None), low=0.0)


def both(ax, sd):
    return dict(axl=ax, axr=(-ax[0], ax[1], ax[2]), sdl=sd, sdr=(-sd[0], sd[1], sd[2]))


def hands(p, k="t"):
    rh, lh = pair(p, k)
    return dict(rh=rh, lh=lh)


def channels(anim, f, deg=0):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim in ("idle", "attack", "attack_slash"):
        C.update(carry(deg))
    if anim == "idle":         # nothing moves but the hem, and slowly the light along the blades
        C.update(sway=(1.3 * s, 0.5 * math.sin(ph - 0.9)), flut=(0.026, ph), hot=f / 8.0, still=True)
    elif anim == "walk":       # it glides: long low steps, the blades trailing, the cloak drawn out behind
        bob = [0, 0, -1, 0, 0, 0, -1, 0][f]
        fl, fr = foot_run(f / FRAMES, 2.4, 6.0, -0.5, 17.0, 3.4, 0.5, 22.0), foot_run(f / FRAMES + 0.5, -2.4, -6.0, -0.5, 17.0, 3.4, 0.5, 22.0)
        C.update(b=(0.0, -0.6, bob - 2.6), pel=(-5.0 * c, 8.0, 0.0), tor=(7.0 * c, 13.0, 0.0), h=(0.0, 5.0, 0.0), feet=(fl, fr), knee=(0.04, 0.04),
                 rh=("t", (-10.6, 4.6 - 1.2 * c, 22.8)), lh=("t", (10.6, 4.6 + 1.2 * c, 22.8)), **both((0.52, 0.68, -0.52), (0.75, -0.35, 0.55)),
                 sway=(0.7 * math.sin(ph - 0.7), 5.2 + 0.8 * math.cos(2 * ph - 0.6)), flut=(0.034, 2 * ph), lift=1.6 + 0.8 * math.cos(2 * ph - 1.0), wind=0.5, hot=(f / 8.0))
    elif anim == "attack":
        return stab(int(f) % FRAMES, deg)
    elif anim == "attack_slash":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0, deg)
        OUT1 = dict(hands((17.2, -3.0, 27.0)), **both((0.58, -0.78, -0.20), (0.75, -0.35, 0.6)))
        WING = dict(hands((16.4, 3.0, 41.0)), **both((0.34, 0.10, 0.93), (0.35, -0.90, 0.10)))
        CUT = dict(rh=("w", (-4.4, -13.6, 28.4)), lh=("w", (4.4, -12.6, 26.6)), axr=(0.72, -0.69, 0.0), axl=(-0.72, -0.69, 0.0), sdr=(-0.35, -0.40, -0.85), sdl=(0.35, -0.40, -0.85))
        if deg == 180:         # seen from behind the crossed blades would be lost before the hood: here the arms have crossed, and the blades stand out past either side of it
            CUT.update(rh=("w", (3.4, -13.2, 28.4)), lh=("w", (-3.4, -12.2, 26.6)), axr=(0.80, -0.60, 0.0), axl=(-0.80, -0.60, 0.0))
        if i == 1:
            C.update(b=(0.0, 0.4, -1.0), tor=(0.0, 0.0, 0.0), h=(0.0, 2.0, 0.0), sway=(0.0, 0.6), flut=(0.03, 1.0), **OUT1)
        elif i == 2:           # both blades out like wings, the cloak flung open
            C.update(b=(0.0, 1.0, 0.6), tor=(0.0, -8.0, 0.0), h=(0.0, -4.0, 0.0), gap=(0.8, 1.15), flare=0.40, sway=(0.0, 2.6), flut=(0.04, 2.0), lift=1.2, wind=0.6, eyes=2, **WING)
        elif i == 3:           # they cross in front, right over left, level
            C.update(b=(0.0, -1.2, -3.0), pel=(0.0, 8.0, 0.0), tor=(-8.0, 16.0, 0.0), h=(0.0, 8.0, 0.0), er=(-0.7, 0.2, 0.6), el=(0.7, 0.2, 0.2), gap=(0.6, 0.9), flare=0.25, sway=(0.0, 3.4), flut=(0.05, 3.0), lift=1.6, wind=0.4, eyes=2, arc=2, **CUT)
        elif i == 4:
            C.update(b=(0.0, -1.2, -4.0), pel=(0.0, 8.0, 0.0), tor=(-9.0, 17.0, 0.0), h=(0.0, 9.0, 0.0), er=(-0.7, 0.2, 0.6), el=(0.7, 0.2, 0.2), gap=(0.58, 0.88), flare=0.10, sway=(0.0, 1.2), flut=(0.03, 4.0), lift=0.6, eyes=2, arc=1,
                     **dict(CUT, rh=("w", (CUT["rh"][1][0] + 0.4, -13.4, 27.4)), lh=("w", (CUT["lh"][1][0] - 0.4, -12.4, 25.6))))
        elif i == 5:           # drawn apart again, low
            C.update(b=(0.0, -0.6, -2.4), pel=(0.0, 4.0, 0.0), tor=(-3.0, 11.0, 0.0), h=(0.0, 6.0, 0.0), sway=(0.0, 0.2), flut=(0.02, 5.0), rh=("t", (-6.4, -10.4, 24.0)), lh=("t", (6.4, -10.0, 23.0)), **both((0.48, -0.86, -0.12), (0.85, 0.0, 0.5)))
        else:
            C.update(b=(0.0, -0.2, -1.2), tor=(0.0, 7.0, 0.0), sway=(0.0, -0.2), flut=(0.016, 5.6), **hands((9.6, -4.4, 21.0)), **both((0.50, -0.80, -0.30), (0.82, -0.40, 0.2)))
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "reveal":
        return reveal(int(f))
    return C


# ---- the stab: a quick one-two like the rogues', the LEFT blade first, then the RIGHT, the feet planted
#   0 the carry | 1, 2 the left hand drawn back, the chest coiling | 3 the LEFT blade lands (the game's hit frame) | 4 it is drawn back while the
#   right is already driving | 5 the RIGHT blade lands, the shoulders swapped | 6 it comes back | 7 the carry
# A thrust goes straight along its facing line, so the hands are written in the figure's own ground ("w"), however far the shoulders have turned:
# (hand, blade, how far the flat is turned to the camera), as the LEFT hand has them; the right hand's are their mirror image.
STAB_BODY = {1: (0.0, 0.4, -0.8, 10.0, 2.0), 2: (0.0, 0.8, -1.4, 20.0, 0.0), 3: (0.0, -1.6, -3.0, -28.0, 14.0), 4: (0.0, -0.8, -2.0, -2.0, 9.0), 5: (0.0, -1.6, -3.0, 28.0, 14.0), 6: (0.0, -0.2, -1.2, 9.0, 7.0)}      # hips moved, twist (+ = right shoulder forward), lean
COCK, LAND = ((10.0, 1.6, 27.0), (-0.06, -0.96, -0.20), 0.6), ((2.6, -21.2, 28.8), (-0.04, -0.99, 0.02), 0.9)
STAB = {0: dict(cock=((9.8, 0.2, 26.4), (0.12, -0.97, -0.14), 0.6), land=((4.2, -19.0, 28.6), (0.0, -0.90, -0.44), 0.9)),                  # straight at the camera: down the picture, each on its own side of the centre line
        180: dict(cock=((11.4, 0.6, 27.0), (0.16, -0.84, 0.50), 0.6), land=((10.0, -18.4, 35.0), (0.0, -0.93, 0.36), 0.9))}                    # straight away from it: up past either side of the hood
STAB[135] = STAB[225] = dict(cock=((11.0, 1.0, 27.0), (0.06, -0.94, 0.20), 0.6), land=((4.6, -20.6, 33.0), (-0.02, -0.99, 0.04), 0.9))
STAB_SEQ = {"l": {1: ("carry", "cock", 0.8), 2: ("cock", "cock", 0), 3: ("land", "land", 0), 4: ("land", "cock", 0.75), 5: ("cock", "cock", 0), 6: ("cock", "carry", 0.8)},
            "r": {1: ("carry", "cock", 0.3), 2: ("carry", "cock", 0.7), 3: ("cock", "cock", 0), 4: ("cock", "land", 0.45), 5: ("land", "land", 0), 6: ("cock", "carry", 0.5)}}
STAB_CLOAK = {1: (0.0, 0.4, 0.0), 2: (0.02, 1.0, 0.2), 3: (0.12, 3.0, 1.2), 4: (0.08, 2.2, 0.8), 5: (0.12, 3.2, 1.2), 6: (0.03, 0.8, 0.3)}      # flare, the hem's sway back, its lift


def stab(i, deg):
    if i in (0, FRAMES - 1):
        return channels("idle", 0, deg)
    C = base_pose()
    x, y, z, tw, lean = STAB_BODY[i]
    fl, sw, li = STAB_CLOAK[i]
    C.update(b=(x, y, z), pel=(0.2 * tw, 0.3 * lean, 0.0), tor=(0.8 * tw, 0.7 * lean, 0.0), h=(0.0, 3.0 + 0.3 * lean, 0.0), flare=fl, sway=(0.0, sw), lift=li, wind=0.3 if i in (3, 4, 5) else 0.0, flut=(0.02 + 0.006 * min(i, 7 - i), float(i)),
             gap=(0.60, 0.90), eyes=2 if i in (2, 3, 4, 5) else 1, stab={3: ("l", 0), 4: ("l", 1), 5: ("r", 0), 6: ("r", 1)}.get(i))
    rest = channels("idle", 0, deg)
    BT0 = BN.skeleton(cam, rest, deg)["BT"]
    for k, s_ in enumerate("lr"):
        sg = np.array((1.0 if s_ == "l" else -1.0, 1.0, 1.0))

        def one(name):
            if name == "carry":
                p = xform(BT0, pt(*rest[s_ + "h"][1])) / U
                return np.array((p[0], p[1], p[2] * C30)), unitv(rest["ax" + s_]), np.array(rest["sd" + s_])
            p, a, show = STAB.get(deg, {}).get(name, COCK if name == "cock" else LAND)
            a = unitv(np.array(a) * sg)
            return np.array(p) * sg, a, np.array(flat_to(a, np.array((0.85, -0.10, 0.50)) * sg, deg, show))
        n0, n1, t = STAB_SEQ[s_][i]
        A, B = one(n0), one(n1)
        C[s_ + "h"] = ("w", tuple(lerp(A[0], B[0], t)))
        C["ax" + s_], C["sd" + s_] = tuple(unitv(lerp(A[1], B[1], t))), tuple(unitv(lerp(A[2], B[2], t)))
    return C


# where it comes to rest: turned across the picture, so that the fallen shape is seen from the side in every view (as the family's rogue falls)
LIE = {0: 62.0, 45: 74.0, 90: 86.0, 135: 104.0, 180: 118.0, 225: 250.0, 270: 274.0, 315: 288.0}
SHARD_AT = (-13.0, -29.0, 0.6)
SHARD = [".mmm.", "lmmmm", "lrrm.", ".m..."]
FLOOR_R = dict(p=(-13.0, -9.0, 0.9), ax=(-0.62, -0.78, 0.0), side=(-0.78, 0.62, 0.0))
FLOOR_L = dict(p=(11.0, -3.0, 0.9), ax=(0.80, -0.60, 0.0), side=(0.60, 0.80, 0.0))


def death(i, deg):
    C = death_(i)
    C["turn"] = (LIE[deg] - deg) * [0, 0.10, 0.32, 0.55, 0.80, 1.0, 1.0, 1.0][i]
    return C


def death_(i):
    """1 struck, it stiffens; 2 the blades slip from it, their light going; 3 on its knees, the mask cracks; 4 it sinks; 5 folds forward; 6 = 7 the cloak has settled over it."""
    if i == 0:
        return channels("idle", 0)
    if i == 7:
        return death_(6)
    C = base_pose()
    if i == 1:
        C.update(b=(0.0, 1.4, 0.0), pel=(0.0, -4.0, 0.0), tor=(-8.0, -13.0, 3.0), h=(6.0, -12.0, 4.0), sway=(0.0, -2.4), flut=(0.05, 1.0), eyes=2, **hands((16.0, -3.0, 27.0)), **both((0.62, -0.68, -0.38), (0.5, -0.8, 0.3)))
    elif i == 2:
        C.update(b=(0.0, -0.4, -6.0), pel=(0.0, 8.0, 0.0), tor=(4.0, 12.0, -3.0), h=(-4.0, 14.0, -3.0), feet=((3.4, 0.0, 0.0, 12.0, 16.0), (-3.4, 5.0, 0.0, -14.0, 36.0)), sway=(0.0, 1.6), flut=(0.05, 2.0), on=(0.45, 0.45), hot=-1,
                 free=(dict(p=(-14.0, -7.0, 9.0), ax=(-0.60, -0.55, -0.45), side=(-0.7, 0.7, 0.0)), dict(p=(13.0, -4.0, 9.0), ax=(0.75, -0.45, -0.45), side=(0.6, 0.8, 0.0))), **hands((11.0, -5.0, 24.0)))
    elif i == 3:
        C.update(rigid=False, b=(0.0, -2.0, -11.0), pel=(0.0, 6.0, 0.0), tor=(-3.0, 8.0, 2.0), h=(6.0, 4.0, 5.0), feet=((3.2, 11.0, 0.6, 4.0, 80.0), (-3.2, 12.0, 0.6, -4.0, 80.0)), sway=(0.0, 1.0), flut=(0.04, 3.0), low=1.0, crack=1, on=(0.0, 0.0), hot=-1,
                 free=(dict(FLOOR_R, p=(-13.0, -8.0, 2.4), ax=(-0.62, -0.74, 0.16)), dict(FLOOR_L, p=(11.0, -3.0, 2.4), ax=(0.80, -0.56, 0.16))), **hands((9.0, -4.0, 22.0)))
    elif i == 4:
        C.update(rigid=False, b=(0.0, -0.6, -14.4), pel=(0.0, 16.0, 0.0), tor=(-3.0, 24.0, 2.0), h=(4.0, 12.0, 6.0), feet=((3.2, 11.0, 0.6, 4.0, 85.0), (-3.2, 12.0, 0.6, -4.0, 85.0)), sway=(0.0, 0.4), flut=(0.03, 4.0), low=1.0, crack=2, eyes=-1, on=(0.0, 0.0), hot=-1,
                 free=(FLOOR_R, FLOOR_L), **hands((8.0, -4.0, 21.0)))
    else:
        u = 1.0 if i == 5 else 0.0
        C.update(rigid=False, heap=1.0 - 0.45 * u, b=(0.0, 4.0, -15.8 + 0.8 * u), pel=(0.0, 44.0 - 10 * u, 0.0), tor=(-4.0, 54.0 - 12 * u, 2.0), h=(14.0 - 8 * u, -12.0 + 10 * u, 6.0), shard=True, feet=((3.2, 11.0, 0.6, 4.0, 88.0), (-3.2, 12.0, 0.6, -4.0, 88.0)), low=1.0, sway=(0.0, 0.0), flut=(0.03, 4.4),
                 gap=(0.3, 0.3), crack=2, eyes=0, on=(0.0, 0.0), hot=-1, free=(FLOOR_R, FLOOR_L), rh=("w", (-7.0, -12.0, 2.0)), lh=("w", (8.0, -11.0, 2.0)), er=(-0.9, 0.0, 0.4), el=(0.9, 0.0, 0.4))
    return C


# ---- the way in: it was standing right behind the guard all the time
def reveal(i):
    C = base_pose()
    CLOSED = dict(black=i < 3, b=(0.0, 0.0, 0.0), tor=(0.0, 0.0, 0.0), gap=(0.02, 0.03), slim=1.0, h=(0.0, 34.0, 0.0), eyes=0, show=(False, False), hot=-1, on=(0.0, 0.0), feet=((2.4, 0.0, 0.0, 6.0, 0.0), (-2.4, 0.6, 0.0, -6.0, 0.0)),
                  sway=(0.0, 0.0), flut=(0.0, 0.0), **hands((2.6, -1.0, 27.0)))
    OUTB = dict(p=(8.6, -7.6, 24.0), ax=(0.52, -0.62, -0.58), sd=(0.85, -0.5, 0.1))
    m = lambda v: (-v[0], v[1], v[2])
    if i <= 3:
        C.update(CLOSED)
        C.update(sway=[(1.0, 0.4), (-0.5, 0.0), (0.0, 0.0), (0.0, 0.0)][i], flut=[(0.030, 0.6), (0.014, 2.0), (0.0, 0.0), (0.0, 0.0)][i], eyes=[0, 0, 1, 2][i])
        if i == 3:
            C.update(h=(0.0, 4.0, 0.0))
    elif i <= 7:               # the right blade; its edge lights; the left; its edge lights
        C.update(CLOSED)
        C.update(h=(0.0, 4.0, 0.0), eyes=1, gap=(0.10, 0.34) if i < 6 else (0.30, 0.52), show=(True, i >= 6), on=([0, 1, 1, 1][i - 4] * 1.0, [0, 0, 0, 1][i - 4] * 1.0), hot=[-1, 0.9, -1, 0.9][i - 4],
                 rh=("t", m(OUTB["p"])), axr=m(OUTB["ax"]), sdr=m(OUTB["sd"]), sway=(0.0, 0.3), flut=(0.012, i * 0.8))
        if i >= 6:
            C.update(lh=("t", OUTB["p"]), axl=OUTB["ax"], sdl=OUTB["sd"])
    elif i <= 9:               # both crossed before the mask
        C.update(h=(0.0, 6.0, 0.0), rh=("t", (-9.4, -10.6, 30.0)), lh=("t", (9.4, -9.6, 30.0)), axr=(0.62, -0.05, 0.78), axl=(-0.62, -0.05, 0.78), sdr=(-0.86, -0.30, 0.45), sdl=(0.86, -0.30, 0.45), er=(-0.7, 0.2, -0.6), el=(0.7, 0.2, -0.6),
                 gap=(0.5, 0.7), eyes=2, hot=[0.35, 0.65][i - 8], sway=(0.0, 0.2), flut=(0.014, i * 0.8))
    elif i == 10:              # flicked apart, the cloak thrown back
        C.update(b=(0.0, -0.4, -1.4), tor=(0.0, 0.0, 0.0), h=(0.0, 2.0, 0.0), gap=(0.80, 1.20), flare=1.9, sway=(0.0, 4.0), flut=(0.05, 2.0), lift=5.0, wind=0.8, eyes=2, **hands((17.0, -2.0, 29.0)), **both((0.56, -0.78, -0.26), (0.80, -0.50, 0.2)))
    elif i == 11:              # it sinks into its stance
        C.update(b=(0.0, -0.8, -4.0), tor=(0.0, 12.0, 0.0), h=(0.0, 7.0, 0.0), gap=(0.7, 0.95), flare=0.45, sway=(0.0, 2.4), flut=(0.03, 3.0), lift=2.0, **hands((13.4, -4.0, 21.0)), **both((0.58, -0.68, -0.44), (0.80, -0.60, 0.1)))
    else:
        C.update(b=(0.0, -0.3, -1.8), tor=(0.0, 7.0, 0.0), h=(0.0, 5.0, 0.0), sway=(0.0, -0.4), flut=(0.02, 4.0), **hands((10.2, -2.4, 20.3)), **both((0.53, -0.76, -0.38), (0.80, -0.60, 0.1)))
    return C


def pose(anim, f, deg):
    C = channels(anim, f, deg)
    if C["low"] == 0 and anim == "death" and f == 0:
        anim = "idle"
    SK = BN.skeleton(cam, C, deg, VIEW_YAW[deg] * (1.0 if C["rigid"] else 0.6 if C["eyes"] else 0.0))
    ROOT, BP, BT, HW = SK["ROOT"], SK["BP"], SK["BT"], SK["HW"]
    W = np.zeros((rig.nv, 3))
    KM = {}
    for k, s_ in enumerate("rl"):
        fr = C["free"][k]
        if fr:
            KM[s_] = T(pt(*fr["p"])) @ R4(aim((0, 0, 1), (1, 0, 0), fr["ax"], fr["side"]))
        else:
            KM[s_] = T(SK["limbs"][s_][2]) @ R4(aim((0, 0, 1), (1, 0, 0), C["ax" + s_], C["sd" + s_]))
    CK, a = cloak_pts(C["gap"], C["slim"], *C["flut"])
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in HEAD:
            W[p["sl"]] = xform(HW, V)
            if C["low"] and C["eyes"] == 0:      # the empty hood lies soft on the floor
                W[p["sl"], 2] = np.maximum(W[p["sl"], 2], 0.0) * 0.80
            continue
        if C["heap"] == 1.0 and n not in ("cloak",) and n[:5] not in BLADE and n != "hand_l" or n in ("cord", "tails") and (C["gap"][0] < 0.2 or C["heap"]):
            W[p["sl"]] = xform(ROOT, np.repeat(pt(0, 0, 2.0)[None], len(V), 0))      # under the cloth
            continue
        if n in ("torso", "mantle"):
            Vr = xform(BT, V)
        elif n in ("cord", "tails"):
            Vr = xform(BP, V) if n == "cord" or C["low"] else V + (xform(BP, KNOT) - KNOT)
            if n == "tails" and not C["still"]:
                w = np.clip((KNOT[2] - V[:, 2]) / pt(0, 0, 9.0)[2], 0, 1) ** 1.4
                Vr[:, 0] += w * 0.8 * C["sway"][0] * U
                Vr[:, 1] += w * (0.45 * C["sway"][1] - 0.6) * U
        elif n == "skirt":
            h01 = np.clip((V[:, 2] - pt(0, 0, 11.0)[2]) / pt(0, 0, SK_TOP - 11.0)[2], 0, 1)
            Vr = xform(BP, V) * h01[:, None] + (V + (xform(BP, WST) - WST)) * (1 - h01[:, None])
            Vr[:, 1] += (1 - h01) * 0.7 * C["sway"][1] * U
            for s_ in "lr":
                S_, K_, A_, _m = SK["legs"][s_]
                Vr = push_out(push_out(Vr, S_, K_, 2.6 * U), K_, A_, 2.3 * U)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.3 * U)
        elif n == "cloak":
            Vr = cloak_pose(C, CK, a, SK)
        elif n[:5] in BLADE:
            k = "rl".index(n[-1])
            if C["show"][k]:
                Vr = xform(KM[n[-1]], V)
            else:
                Vr = np.repeat(xform(BT, pt(0, 0, 30.0))[None], len(V), 0)
        elif n[:4] in ("arm_", "fore", "hand") and not C["show"]["rl".index(n[-1])]:
            Vr = np.repeat(xform(BT, pt(0, 0, 30.0))[None], len(V), 0)
        else:
            Vr = BN.limb(n, V, SK)
        W[p["sl"]] = xform(ROOT, Vr)
    move = np.zeros(3)
    if C["low"]:
        W[:, 2] = np.maximum(W[:, 2], 0.0)
        move[1] = ground(W, cam, squash=False)
        W += move
    else:
        ground(W, cam)
    BW = ROOT @ BT
    lat = float(ROOT[:3, 0] @ VIEW)
    far = [f"{n}_{s_}" for n in ("arm", "fore", "hand", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if not C["low"] else []
    bl = {s_: (xform(ROOT @ KM[s_], (0, 0, 2.4 * U)) + move, xform(ROOT @ KM[s_], (0, 0, BL_L * U)) + move) for s_ in "rl"}
    return dict(W=W, C=C, deg=deg, was=pose(anim, f - 1, deg) if C["stab"] and C["stab"][1] else None, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), mouth=xform(HW, MOUTH) + move, fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), far=far, bl=bl,
                shard=xform(ROOT, pt(SHARD_AT[0] * (1 if LIE[deg] < 180 else -1), SHARD_AT[1], SHARD_AT[2])) + move, back=xform(BW, STITCH) + move, bfwd=BW[:3, :3] @ np.array([0, 1.0, 0]))


def cloak_pose(C, CK, a, SK):
    """The cloak hangs from the shoulders: down to the waist it goes with the chest, below that it falls, blows back, and lies on the floor where the floor is."""
    BP, BT = SK["BP"], SK["BT"]
    r = CK[:, 2]
    zc = np.maximum(r, CL_WST)
    ringp = np.stack([CK[:, 0], CK[:, 1], zc], 1) * U
    ringp[:, 2] /= C30
    P = xform(BT, ringp)
    drop = np.maximum(CL_WST - r, 0.0)            # rows of cloth below the waist
    low = np.clip(drop / CL_WST, 0, 1)
    # the ring at the waist in its own place against the ring of this row: the widening of the skirt of the cloak
    P[:, 2] -= drop * U / C30
    P[:, 0] += low ** 1.4 * C["sway"][0] * U
    P[:, 1] += low ** 1.4 * C["sway"][1] * U + low ** 1.2 * C["wind"] * 1.2 * np.sin(5 * a + C["flut"][1]) * U
    P[:, 2] += low ** 1.5 * np.clip(-np.cos(a), 0, 1) * C["lift"] * U
    if C["flare"]:
        k = 1.0 + C["flare"] * low ** 1.2
        P[:, 0] *= k
        P[:, 1] = 0.5 * U + (P[:, 1] - 0.5 * U) * (1 + 0.4 * (k - 1))
        P[:, 2] += C["flare"] * low ** 1.6 * np.abs(np.sin(a)) * 4.0 * U
    for s_ in "lr":
        S_, K_, A_, _m = SK["legs"][s_]
        P = push_out(push_out(P, S_, K_, 3.0 * U), K_, A_, 2.6 * U)
    if C["low"]:
        exc = np.maximum(0.25 * U - P[:, 2], 0.0)
        d = np.stack([np.sin(a), -np.cos(a)], 1)
        d = d + np.array([0.0, 0.55])             # it lies out behind more than in front
        P[:, 0] += d[:, 0] * exc * 0.42
        P[:, 1] += d[:, 1] * exc * 0.42
        P[:, 2] = np.maximum(P[:, 2], (0.3 + 0.9 * (0.5 + 0.5 * np.cos(9 * a)) * np.clip(1.0 - exc / (6 * U), 0, 1)) * U)
    else:
        P[:, 2] = np.maximum(P[:, 2], 0.2 * U)
    if C["heap"]:              # the cloth over what lies under it: a long low mound, highest over the back, torn points all round on the floor
        q = CV ** 0.72
        saw = np.abs(2.0 * (9.0 * CU - np.floor(9.0 * CU)) - 1.0)
        rr = q * (1.0 + 0.10 * np.cos(5 * a + 0.6) - 0.16 * saw * np.clip((CV - 0.8) / 0.2, 0, 1))
        x, y = (12.8 - 0.20 * np.clip(-np.cos(a), -1, 1)) * rr * np.sin(a), 0.5 - 17.5 * rr * np.cos(a)
        z = (1.0 - ease_np(q / 0.90)) * np.interp(y, [-16, -9, -1, 6, 15], [7.0, 8.6, 11.0, 13.0, 8.0]) + 1.0 * np.sin(6 * a + 4.0 * CV) * np.sin(math.pi * np.clip(q, 0, 1)) + 0.5
        P = lerp(P, np.stack([x, y, z], 1) * U, C["heap"])
    return P


# --------------------------------------------------------------- the picture ---
PLAN = {}


def grid(rows):
    """A small drawing -> [(dx, dy, bright?)]: r bright, d dim."""
    return [(i, j, int(ch == "r")) for j, r_ in enumerate(rows) for i, ch in enumerate(r_) if ch != "."]


flipped = lambda rows: [r_[::-1] for r_ in rows]
# half again as big, the slits and the thread's stitches are drawn anew: whole face, turned a little, from the side (looking to the picture's right)
SLITS = {"front": ["dr........rd", ".rrr....rrr.", "...r....r..."], "three": ["dr......r", ".rrr..rr.", "...r..r.."], "side": ["dr..", ".rrr", "...r"]}
SEWN = {"front": ["rdrrdr", ".d..d."], "three": ["rrdrrd", "..d..d"], "side": ["rrdr", "..d."]}


def eye_plan(P):
    """The two slits as this view shows them, slanting down to the middle, and the thread's stitches below: (dx, dy, bright?)."""
    if float(P["fwd"] @ VIEW) < 0.10:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    sp = abs(ax - bx)
    if BIG:
        k = "front" if sp >= 4.6 * SC else "three" if sp >= 3.0 * SC else "side"
        way = (lambda rows: rows) if P["fwd"][0] > 0 or k == "front" else flipped
        return dict(w=len(SLITS[k][0]), px=grid(way(SLITS[k])), tw=len(SEWN[k][0]), th=grid(way(SEWN[k])))
    if sp >= 4.6:
        return dict(w=8, px=[(0, 0, 0), (1, 0, 1), (2, 1, 1), (5, 1, 1), (6, 0, 1), (7, 0, 0)], tw=6, th=[1, 0, 1, 0, 1, 0])
    if sp >= 3.0:
        return dict(w=6, px=[(0, 0, 0), (1, 1, 1), (2, 1, 1), (4, 1, 1), (5, 0, 1)] if P["fwd"][0] > 0 else [(0, 0, 1), (1, 1, 1), (3, 1, 1), (4, 1, 1), (5, 0, 0)], tw=5, th=[1, 0, 1, 0, 1])
    return dict(w=3, px=[(0, 0, 0), (1, 0, 1), (2, 1, 1)] if P["fwd"][0] > 0 else [(0, 1, 1), (1, 0, 1), (2, 0, 0)], tw=3, th=[1, 0, 1])


def corner(P, plan):
    (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    return int(math.floor(0.5 * (ax + bx) - 0.5 * plan["w"] + 0.5 + 1e-6)) + plan.get("dx", 0), int(math.floor(0.5 * (ay + by)))


def mcorner(P, plan):
    mx, my = cam.project(P["mouth"])
    return int(math.floor(mx - 0.5 * plan["tw"] + 0.5 + 1e-6)) + plan.get("mx", 0), int(math.floor(my))


SLIDE = range(-4, 5) if not BIG else range(-6, 7)


FACE = (RI["mask"], RI["void"])


def seat_hook(P, S):
    """Once per view, from the still: the slits and the thread slide sideways to where most of them stands on the mask."""
    if S is None:
        PLAN[P["deg"]] = eye_plan(P)
        return
    plan = PLAN[P["deg"]]
    if plan:
        on = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] in FACE and not S["line"][y, x]
        x0, y0 = corner(P, plan)
        plan["dx"] = max(SLIDE, key=lambda d: sum(2 * on(x0 + d + x, y0 + y) + 0.5 * on(x0 + d + x - 1, y0 + y) + 0.5 * on(x0 + d + x + 1, y0 + y) for x, y, _ in plan["px"]) - 0.3 * abs(d))
        x0, y0 = mcorner(P, plan)
        plan["mx"] = max(SLIDE, key=lambda d: sum(2 * on(x0 + d + x, y0) + 0.5 * on(x0 + d + x - 1, y0) + 0.5 * on(x0 + d + x + 1, y0) for x in range(plan["tw"])) - 0.3 * abs(d))


ARC = [(t / 90.0) for t in range(91)] if not BIG else [(t / 180.0) for t in range(181)]
ARC_D = (0.0, -1.1) if not BIG else (0.0, -0.75, -1.5)


def arc_px(P):
    """The red the edges leave behind them in the cut: two flat crescents in front of it. -> {(x, y): (k, depth)}, k 1 at the tail .. 3 at the blade."""
    out = {}
    if not P["C"]["arc"]:
        return out
    ROOT = R4(rot("z", P["deg"]))
    for sg in (-1.0, 1.0):
        for t in ARC:
            if not (0.14 if P["C"]["arc"] == 2 else 0.42) < t < 0.74:
                continue
            an = math.radians(-100 + 126 * t)
            rad = 27.0 + 1.0 * t
            for dr in (ARC_D[:-1] if t < 0.36 else ARC_D):
                q = xform(ROOT, pt(-sg * (rad + dr) * math.sin(an), -4.0 - (rad + dr) * math.cos(an), lerp(33.0, 28.0 if sg < 0 else 26.4, t)))
                x, y = cam.project(q)
                k = 3 if t > 0.52 and dr == 0.0 else 2 if t > 0.30 else 1
                key = (int(math.floor(x)), int(math.floor(y)))
                if key not in out or out[key][0] < k:
                    out[key] = (k if P["C"]["arc"] == 2 else 1, 6.0 - float(q @ VIEW))
    return out


def stab_px(P):
    """The red a thrust leaves beside the blade: two thin lines trailing back from the point, a spark just ahead of it; one frame later their last glimmer where it landed."""
    st = P["C"]["stab"]
    if not st:
        return {}
    (ax, ay), (bx, by) = (cam.project(q) for q in (P if st[1] == 0 else P["was"])["bl"][st[0]])
    L = math.hypot(bx - ax, by - ay)
    dx, dy, k = (bx - ax) / L, (by - ay) / L, min(L / 20.0 / SC, 1.0) * SC
    out = {}
    for off, back, n in ((3.3, 3.0, 13.0), (-3.3, 7.0, 9.0)) if not BIG else ((4.7, 4.5, 13.0), (5.5, 6.5, 8.0), (-4.7, 10.5, 9.0), (-5.5, 11.5, 5.0)):
        for i in range(int(n * k * 2) if st[1] == 0 else int(n * k)):
            t = back + (0.5 * i if st[1] == 0 else 0.5 * i + 0.4 * n * k)
            key = (int(math.floor(bx - dx * t - dy * off)), int(math.floor(by - dy * t + dx * off)))
            out.setdefault(key, C_DIM if st[1] else C_RED2 if t < back + 0.45 * n * k else C_THR2 if t < back + 0.8 * n * k else C_DIM)
    if st[1] == 0:
        for t, c in ((2.2, C_RED2), (3.2, C_RED), (4.2, C_THR2)) if not BIG else ((2.2, C_RED2), (3.2, C_RED), (4.2, C_RED), (5.2, C_RED2), (6.2, C_THR2)):
            out[(int(math.floor(bx + dx * t)), int(math.floor(by + dy * t)))] = c
    return out


XST = {180: ["r...r", ".r.r.", "..d..", ".r.r.", "r...r"], 135: ["r..r", ".rr.", ".dd.", "r..r"], 225: ["r..r", ".rr.", ".dd.", "r..r"]}      # two crossed stitches on its back
CRACK = [(0, -3), (1, -2), (0, -1), (1, 0), (2, 1), (1, 2), (2, 3)]
if BIG:
    XST = {180: ["r.....r", ".r...r.", "..r.r..", "...d...", "..r.r..", ".r...r.", "r.....r"], 135: ["r....r", ".r..r.", "..rr..", "..dd..", ".r..r.", "r....r"], 225: ["r....r", ".r..r.", "..rr..", "..dd..", ".r..r.", "r....r"]}
    CRACK = [(0, -5), (1, -4), (1, -3), (0, -2), (0, -1), (1, 0), (2, 1), (2, 2), (1, 3), (2, 4), (2, 5)]
    SHARD = ["..mmmm..", ".lmmmmm.", "lmmmmmmm", "lmrrmmm.", ".lmrrm..", "..mm...."]


def paint(B, P, prev=None):
    C, N = P["C"], cam.cell
    S = rig.shade(B, prev, rigid=("hood",) if C["rigid"] else (), darker=GROUPS[1:] if C["black"] else P["far"] + (["cloak", "hood", "mantle"] if C["heap"] else []), thin=("blade_r", "blade_l", "cord"))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    # ---- the red of the blades: by the place along the blade
    redm = np.zeros(solid.shape, dtype=bool)
    for k, s_ in enumerate("rl"):
        if not C["show"][k]:
            continue
        m = solid & (reg == RI["redge"]) & (g == rig.gi(f"blade_{s_}"))
        a_, b_ = P["bl"][s_]
        t = ((B["pos"] - a_) @ (b_ - a_)) / float((b_ - a_) @ (b_ - a_))
        on = t <= C["on"][k] + 1e-6 if C["on"][k] > 0 else np.zeros(solid.shape, dtype=bool)
        img[m] = C_DIM
        img[m & on] = C_RED
        img[m & on & (t > 0.93)] = C_RED2
        if C["hot"] >= 0:
            img[m & on & (np.abs(t - (-0.06 + 1.12 * C["hot"])) < 0.075)] = C_HOT
        redm |= m & on
    # ---- the stitches on its back
    deg = P["deg"]
    if deg in XST and float(P["bfwd"] @ VIEW) > 0.2 and C["low"] == 0:
        G = XST[deg]
        x, y = cam.project(P["back"])
        x0, y0 = int(math.floor(x - 0.5 * len(G[0]) + 0.5 + 1e-6)), int(math.floor(y - 0.5 * len(G) + 0.5))
        for j, r_ in enumerate(G):
            for i, ch in enumerate(r_):
                if ch != "." and solid[y0 + j, x0 + i] and g[y0 + j, x0 + i] == rig.gi("mantle"):
                    img[y0 + j, x0 + i] = C_THR if ch == "r" else C_THR2
    # ---- the slits, the thread, the crack
    plan = PLAN.get(deg)
    if plan and float(P["fwd"] @ VIEW) > 0.10:
        ok = lambda x, y: 0 < x < N and 0 < y < N and solid[y, x] and reg[y, x] in FACE and not S["line"][y, x]
        x0, y0 = mcorner(P, plan)
        for i, j, b in plan["th"] if BIG else [(i, 0, b) for i, b in enumerate(plan["th"])]:
            if ok(x0 + i, y0 + j) and C["eyes"] != 0:
                img[y0 + j, x0 + i] = C_THR if b else C_THR2
        x0, y0 = corner(P, plan)
        if C["crack"]:
            cx = x0 + (plan["w"] // 2 if plan["w"] > 3 else 1)
            for dx, dy in CRACK[: len(CRACK) if C["crack"] > 1 else len(CRACK) - (2 if BIG else 1)]:
                if ok(cx + dx - 1, y0 + dy + 1):
                    img[y0 + dy + 1, cx + dx - 1] = C_CRACK
        if C["eyes"]:
            for dx, dy, hot in plan["px"]:
                if ok(x0 + dx, y0 + dy):
                    img[y0 + dy, x0 + dx] = (C_RED if hot or C["eyes"] == 2 else C_RED2) if C["eyes"] > 0 else C_THR2
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    img[ringm & grow(redm)] = C_GLOW             # the edge burns into the dark round it
    arcm = np.zeros(solid.shape)
    for (x, y), (k, dep) in arc_px(P).items():
        if 3 < x < N - 4 and 3 < y < N - 8 and not (solid[y, x] and B["dep"][y, x] < dep) and not redm[y, x] and g[y, x] not in (rig.gi("blade_r"), rig.gi("blade_l")):
            img[y, x] = (C_DIM, C_THR2, C_RED2)[k - 1]
            arcm[y, x] = k
    for (x, y), c in stab_px(P).items():
        if 3 < x < N - 4 and 3 < y < N - 8 and not solid[y, x]:
            img[y, x] = c
            arcm[y, x] = 1 + c / 100.0
    img[:1], img[-1:] = -1, -1
    img[N - 7:] = -1
    if C["shard"]:             # a piece of the mask on the floor
        x, y = cam.project(P["shard"])
        x0, y0 = int(math.floor(x)) - len(SHARD[0]) // 2, int(math.floor(y)) - len(SHARD) // 2
        if P["deg"] + C["turn"] > 180:
            G = [r_[::-1] for r_ in SHARD]
        else:
            G = SHARD
        px = {(x0 + i, y0 + j): ch for j, r_ in enumerate(G) for i, ch in enumerate(r_) if ch != "."}
        for (x, y) in px:
            for dy, dx in N4:
                if (x + dx, y + dy) not in px and y + dy <= N - 8 and not solid[y + dy, x + dx]:
                    img[y + dy, x + dx] = C_OUT
        for (x, y), ch in px.items():
            if solid[y, x] and B["dep"][y, x] < 6.0 - float(P["shard"] @ VIEW):
                continue
            img[y, x] = {"m": rig.ci("24222e"), "l": rig.ci("565468"), "r": C_THR2}[ch]
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], (redm * (1.0 + C["hot"]) + arcm)[..., None]], -1)
    return img, S, ref


den = Den(UNIT, HERE, rig, cam, pose, paint, decals, seat_hook, anims=("idle", "walk", "attack", "attack_slash", "death"),
          enters=[dict(name=f"{UNIT}_s_reveal", dir="s", n=14, cell=int(round(96 * SC)), anim="reveal", still=True)], cell=CELL)
den.fit(TOP_ROW, HEAD, ("foot_l", "foot_r"))
den.run()
