"""The Heretic Zealot (unit id `heretic_zealot`) -- the Fallen Cathedral's common blade: a starved fanatic at a dead run.

  tools/blender-sprites/cathedral_zealot/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4]

It began as a copy of the approved Vault Cultist (../cultist/cultist.py), which it redrew byte for byte (56 files of 56) before
anything was changed. The camera, the light, the ray cast, the per-pixel decision, the outline and the export are that pipeline's
(raycore.py); the body, the clothes, the palette, the poses and the way in are new, and nothing of the Cultist is in it.

WHO IT IS
  Low, crooked, all legs and elbows. A short hooded robe of dried-wine red, torn off at the knees; thin bare grey legs bound in rags,
  bare feet; a rope belt. On the chest, in tarnished gold, a ring with a stroke through it. In the hood nothing but black and two
  small burning yellow eyes; its point hangs down behind. A long curved bone-white knife in the RIGHT hand; from the LEFT wrist
  trails a broken chain of three links.

WHAT KEEPS THE SMALL THINGS STEADY
  The hood moves in whole pixels. The eyes, the mark on the chest and the links of the chain are stamps: their pixels are chosen once
  per view and only carried along.

Output (./out, the game's contract): cell 80, alpha 0 or 255, anchor (40, 72); heretic_zealot_<dir>.png, _{idle,walk,attack,death}.png
(8 frames), heretic_zealot_corpse_<dir>.png, all eight dirs rendered for real.
out/enter/heretic_zealot_{s,e,w}_run.png: 12 frames, cell 80: 0..5 a wild sprint (a loop), 6..10 it brakes and comes up, 11 the still.

Model axes: X = side (+X is its LEFT), -Y = front, Z = up. Everything is written in sprite pixels: pt(x, y, rows), where `rows` is a
height as the picture shows it.
"""

import math
import os
import subprocess
import sys
import time

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from raycore import *          # noqa: E402,F401,F403

T0 = time.time()
UNIT = "heretic_zealot"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
TOP_ROW, BOT_ROW = 24, 72      # the top of the hood and the soles in the s still (outline rows): 49 px
U = 1.0 / 44.0                 # one sprite pixel in model units (the camera is fitted to it below)
C30 = math.cos(ELEV)


def pt(x, y, r):
    return np.array([x * U, y * U, r * U / C30])


def ptube(secs, **kw):
    """tube() with sections in pixels: (rows, rx, ry[, cx, cy])."""
    return tube([(s[0] * U / C30,) + tuple(v * U for v in s[1:]) for s in secs], **kw)


def utube(secs, **kw):
    """tube() with all in plain pixels of length."""
    return tube([tuple(v * U for v in s) for s in secs], **kw)


# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "robe":   ("2e1016", "4c1d24", "6e2731", "8a2f3a", "c05a5a"),
    "crease": ("2e1016",) * 5,
    "fray":   ("4c1d24", "6e2731", "8a2f3a", "c05a5a", "c05a5a"),
    "inside": ("1c0a0e",) * 5,
    "void":   ("0f080a",) * 5,
    "skin":   ("3f3b43", "66616a", "8f8a92", "b7b2b4", "b7b2b4"),
    "rag":    ("5a4a3a", "8a7759", "b39e78", "cdbd98", "cdbd98"),
    "ragl":   ("5a4a3a",) * 5,
    "rope":   ("5a4a3a", "8a7759", "cdbd98", "cdbd98", "cdbd98"),
    "bone":   ("8d8570", "bdb498", "e8e2cf", "fffaf0", "fffaf0"),
    "grip":   ("1c0a0e", "3a2a24", "5a4a3a", "8a7759", "8a7759"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("robe", "robe", 1.0, -0.30, 0.10, 0.46, 1, True),
    ("sleeve", "robe", 1.0, -0.30, 0.08, 0.44, 1, True),
    ("cowl", "robe", 1.0, -0.30, 0.10, 0.48, 1, True),
    ("hood", "robe", 1.0, -0.25, 0.12, 0.50, 1, False),
    ("lip", "fray", 1.3, -0.40, 0.10, 0.55, 0, False),
    ("crease", "crease", 1.2, 0, 9, 9, 0, False),
    ("inside", "inside", 0.8, 0, 9, 9, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("skin", "skin", 1.2, -0.25, 0.25, 0.62, 0, False),
    ("rag", "rag", 1.2, -0.25, 0.25, 0.66, 0, False),
    ("ragl", "ragl", 1.0, 0, 9, 9, 0, False),
    ("rope", "rope", 1.3, -0.15, 0.45, 9, 0, False),
    ("bone", "bone", 1.4, -0.35, 0.05, 0.50, 0, False),
    ("grip", "grip", 1.2, -0.20, 0.35, 0.80, 0, False),
]
GROUPS = ["", "skirt", "torso", "cowl", "hood", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r",
          "belt", "tails", "knife"]
rig = Rig("0d0a0e", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_EYE, C_EYE2 = rig.ci("ffe35a"), rig.ci("e8912a")
C_GOLD, C_GOLD2 = rig.ci("f6c453"), rig.ci("a9782c")
C_IRON, C_IRON2 = rig.ci("b4bcc8"), rig.ci("6d7482")

# ------------------------------------------------------------------- parts ----
HIP = pt(0, 0.6, 21.0)
WST = pt(0, 0.4, 22.6)
NECK = pt(0, -0.2, 36.2)
SHO = pt(6.2, 0.4, 33.6)
HJ = pt(3.0, 0.6, 20.0)
UA, FA = 9.4 * U, 9.6 * U
TH, SH = 12.6 * U, 12.8 * U
SK_NU, SK_NV = 168, 20
SK_TOP = 23.4


def hem_r(a):
    """The torn edge of the skirt: rows above the ground; long rags and deep tears."""
    return 12.4 + 1.3 * math.sin(5 * a + 0.8) + 1.0 * math.sin(9 * a + 2.0) + 3.6 * max(0.0, math.sin(4 * a + 0.3)) ** 7 + 3.0 * max(0.0, math.sin(3 * a + 4.0)) ** 9


def skirt_fn(u, v):
    a = 2 * math.pi * u
    r = SK_TOP - (SK_TOP - hem_r(a)) * v
    rx, ry = 4.9 + 4.4 * v, 4.2 + 3.7 * v
    fold = 1.0 + (0.004 + 0.075 * v) * math.cos(8 * a + 0.5) + 0.030 * v * math.cos(3 * a + 1.0)
    return tuple(pt(rx * fold * math.sin(a), 0.4 - ry * fold * math.cos(a), r))


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
rig.part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center)
rig.part("torso", ptube([(21.2, 4.9, 4.2, 0, 0.4), (26.0, 5.0, 4.3, 0, 0.2), (30.5, 5.9, 4.6), (33.2, 6.1, 4.5), (35.0, 4.6, 3.6, 0, 0.2), (37.4, 2.4, 2.0, 0, 0.0)], seg=28), "robe", group="torso")
rig.part("belt", ptube([(21.6, 5.0, 4.4, 0, 0.4), (22.0, 5.8, 5.1, 0, 0.4), (23.0, 5.8, 5.1, 0, 0.4), (23.4, 5.0, 4.4, 0, 0.4)], seg=28, sub=1, caps=(False, False)), "rope", group="belt",
         center=axis_center, caster=False)
KNOT = pt(3.4, -4.2, 22.3)
_ta = [tuple(KNOT + pt(0.5 * i / 8, -0.4 - 1.6 * i / 8, -9.0 * i / 8)) for i in range(9)]
_tb = [tuple(KNOT + pt(0.9 + 1.4 * i / 8, -0.2 - 0.9 * i / 8, -5.5 * i / 8)) for i in range(9)]
_tr = lambda t: (0.58 + 0.40 * math.exp(-((t - 0.90) / 0.10) ** 2)) * U
rig.part("tails", merge(sweep(_ta, _tr, seg=6, up=(0, 1, 0)), sweep(_tb, _tr, seg=6, up=(0, 1, 0)),
                        superellipsoid(2.4 * U, 2.2 * U, 2.4 * U, U=10, V=6, c=tuple(KNOT))), "rope", group="tails", caster=False, center=path_center(_ta, _tb))


def cowl_fn(u, v):
    """The torn collar of the hood over the shoulders: short in front, so the mark shows; ragged points on the shoulders and behind."""
    a = 2 * math.pi * u
    ca = math.cos(a)
    rag = 1.5 * max(0.0, math.sin(6 * a + 1.1)) ** 3 + 1.0 * max(0.0, math.sin(11 * a)) ** 3
    low = 33.8 - 2.6 * (0.5 - 0.5 * ca) - 2.4 * abs(math.sin(a)) ** 2 + rag
    r = 37.8 - (37.8 - low) * v
    k = math.sin(0.5 * math.pi * min(v * 1.25, 1.0))
    rx, ry = 3.6 + 5.0 * k + 0.5 * v, 3.2 + 3.0 * k + 0.4 * v
    return tuple(pt(rx * math.sin(a), 0.2 - ry * ca, r))


rig.part("cowl", band(cowl_fn, 96, 10), "cowl", "inside", group="cowl", center=axis_center, caster=False)

# ---- the hood: small, soft, its point fallen over behind; a ragged egg-shaped mouth
_HOOD = [(36.0, 6.7, 5.8, -0.1), (37.2, 7.1, 6.6, -0.3), (39.2, 7.3, 7.0, -0.5), (41.6, 7.1, 7.1, -0.1), (43.9, 6.2, 6.6, 0.7), (45.9, 4.6, 5.3, 1.7), (47.2, 2.6, 3.2, 2.6), (47.4, 0.05, 0.05, 2.9)]
OPEN_C, OPEN_H, OPEN_W = 40.5, 4.7, 5.6
HOOD_NU = 72


def open_w(r):
    t = (r - OPEN_C) / OPEN_H
    return OPEN_W * math.sqrt(1 - t * t) * (1.0 - 0.18 * t) if abs(t) < 1 else 0.0


_rows = catmull(_HOOD, 6)


def _hood_pt(j, a):
    r, rx, ry, cy = _rows[j]
    return tuple(pt(rx * math.sin(a), cy - ry * math.cos(a) - 0.7 * max(math.cos(a), 0.0) ** 6, r))


def _hood_edge(j):
    row = _rows[j]
    w = open_w(row[0])
    return math.asin(min(w / max(row[1], 1e-6), 0.98)) if w > 0 else 0.0


_V, _F = [], []
for _j in range(len(_rows)):
    _ae = _hood_edge(_j)
    for _i in range(HOOD_NU + 1):
        _V.append(_hood_pt(_j, _ae + (2 * math.pi - 2 * _ae) * _i / HOOD_NU))
    if _j:
        for _i in range(HOOD_NU):
            _a = (_j - 1) * (HOOD_NU + 1) + _i
            _F.append((_a, _a + 1, _a + HOOD_NU + 2, _a + HOOD_NU + 1))
rig.part("hood", (_V, _F), "hood", "void", group="hood", center=path_center([tuple(pt(0, _r[3], _r[0])) for _r in _rows]))
_tl = catmull([tuple(pt(*p)) for p in ((0.6, 3.4, 43.4), (3.0, 6.6, 42.6), (5.8, 9.4, 39.4), (7.8, 10.4, 35.4), (9.0, 10.0, 32.0))], 4)      # its point, fallen over behind
rig.part("tail", sweep(_tl, lambda t: float(np.interp(t, [0, 0.25, 0.6, 0.9, 1.0], [3.7, 3.2, 2.1, 1.1, 0.4])) * U, seg=14, up=(1, 0, 0)), "hood", group="hood", center=path_center(_tl))
_op = [j for j in range(len(_rows)) if _hood_edge(j) > 0]
_edge = [_hood_pt(j, _hood_edge(j)) for j in _op]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.10 * U, p[2]) for p in _edge]
    _pp = [(0.0, _pp[0][1] - 0.2 * U, _pp[0][2] - 0.4 * U)] + _pp + [(0.0, _pp[-1][1] - 0.2 * U, _pp[-1][2] + 0.4 * U)]
    rig.part(_nm, sweep(_pp, 0.55 * U, seg=6, up=(0, 1, 0)), "lip", group="hood", caster=False, center=path_center(_pp))
rig.part("dark", superellipsoid(12.4 * U, 11.6 * U, 13.0 * U, U=16, V=10, c=tuple(pt(0, 0.2, 40.4))), "void", group="hood", caster=False)
HOOD_PARTS = ("hood", "tail", "lip_l", "lip_r", "dark")
EYE = pt(2.4, -6.0, 40.7)
MARK = pt(0, -4.6, 27.8)

# ---- the arms: a torn sleeve to the elbow, a bare thin forearm bound at the wrist, a bony hand
for _s in "rl":
    rig.part(f"arm_{_s}", utube([(1.2, 1.4, 1.5), (-0.4, 2.5, 2.6), (-4.0, 2.5, 2.7), (-8.0, 2.7, 3.0), (-10.2, 2.9, 3.4)], seg=20, caps=(True, False)), "sleeve", "inside", group=f"arm_{_s}",
             center=axis_center, caster=False)
    rig.part(f"fore_{_s}", merge(utube([(-0.6, 1.5, 1.6), (2.0, 1.9, 1.9), (5.0, 1.6, 1.6), (9.6, 1.25, 1.25)], seg=14)), "skin", group=f"fore_{_s}", caster=False, center=axis_center)
_fist = superellipsoid(3.5 * U, 3.5 * U, 3.6 * U, 0.8, 0.8, U=12, V=8, c=(0, 0, 0.6 * U))
rig.part("hand_r", _fist, "skin", group="hand_r", caster=False)
_FING = [((-1.1, 0, 2.0), (-1.9, -0.5, 5.0)), ((0.0, 0, 2.2), (0.0, -0.7, 5.6)), ((1.1, 0, 2.0), (1.9, -0.5, 5.0)), ((-1.2, -0.3, 0.6), (-3.0, -1.2, 2.6))]
_fg, _fs = [superellipsoid(3.0 * U, 2.2 * U, 3.4 * U, 0.8, 0.8, U=10, V=6, c=(0, 0, 1.0 * U))], [((0, 0, 0), (0, 0, 2.2 * U))]
for _a, _b in _FING:
    _a, _b = tuple(np.array(_a) * U), tuple(np.array(_b) * U)
    _fg.append(sweep([_a, tuple((np.array(_a) + _b) / 2 + (0, 0.3 * U, 0)), _b], lambda t: (0.62 - 0.18 * t) * U, seg=6))
    _fs.append((_a, _b))
rig.part("hand_l", merge(*_fg), "skin", group="hand_l", caster=False, center=seg_center(*_fs))

# ---- the legs: hip to knee, knee to ankle, the foot (origin at the ankle)
for _s in "lr":
    rig.part(f"leg_{_s}", utube([(1.0, 1.6, 1.6), (0.0, 2.5, 2.6), (-6.0, 2.1, 2.2), (-11.0, 1.8, 1.9), (-12.6, 2.1, 2.2), (-13.8, 1.3, 1.4)], seg=16), "skin", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(0.8, 1.2, 1.2), (0.0, 1.9, 2.0), (-3.6, 1.9, 2.1, 0, 0.4), (-7.0, 1.7, 1.8, 0, 0.2), (-11.6, 1.45, 1.5), (-13.2, 1.3, 1.4)], seg=16), "skin", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", merge(superellipsoid(3.3 * U, 7.6 * U, 2.6 * U, 0.8, 0.85, U=12, V=6, c=(0.0, -1.9 * U, -0.9 * U))), "skin", group=f"foot_{_s}", caster=False)
ANK = 2.0 * C30                # the ankle above the sole, in rows

# ---- the knife: origin in the fist, +Z out along the blade, the blade curving towards +X; a long one of bone
KN_L, KN_N = 19.0, 14
_kc, _kV, _kF = [], [], []
for _i in range(KN_N + 1):
    _t = _i / KN_N
    _an = math.radians(-10 + 52 * _t)
    if _i == 0:
        _kc.append(np.array([-0.6, 0.0, 2.0]))
    else:
        _kc.append(_kc[-1] + np.array([math.sin(_an), 0, math.cos(_an)]) * KN_L / KN_N)
    _w = float(np.interp(_t, [0, 0.08, 0.35, 0.7, 0.9, 1.0], [1.35, 1.65, 1.95, 1.65, 0.95, 0.10]))
    _n = np.array([math.cos(_an), 0, -math.sin(_an)])
    _kV += [tuple((_kc[-1] + _n * _w) * U), tuple((_kc[-1] + np.array([0, 0.75, 0]) * (1 - 0.7 * _t)) * U), tuple((_kc[-1] - _n * _w) * U), tuple((_kc[-1] - np.array([0, 0.75, 0]) * (1 - 0.7 * _t)) * U)]
    if _i:
        for _k in range(4):
            _a, _b = (_i - 1) * 4 + _k, (_i - 1) * 4 + (_k + 1) % 4
            _kF.append((_a, _b, _b + 4, _a + 4))
rig.part("knife", (_kV, _kF), "bone", group="knife", smooth=False, caster=False, center=path_center([tuple(p * U) for p in _kc]))
_gp = [(0.4 * U, 0, -2.6 * U), (0.1 * U, 0, 0.0), (-0.6 * U, 0, 2.2 * U)]
rig.part("grip", merge(sweep(_gp, 1.05 * U, seg=8, up=(0, 1, 0)), superellipsoid(3.0 * U, 2.0 * U, 1.5 * U, U=8, V=6, c=(-0.6 * U, 0, 2.2 * U))), "grip", group="knife", caster=False, center=path_center(_gp))
KN_TIP = _kc[-1] * U
rig.freeze()
PN, PARTS = rig.pn, rig.parts

BODY = ["torso", "skirt", "cowl", "belt", "tails"]
ARMS = ["arm_r", "arm_l", "fore_r", "fore_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
rig.set_gap("torso", ["skirt", "belt", "tails"], 9.0, both=True)
rig.set_gap("skirt", ["belt", "tails"], 9.0, both=True)
rig.set_gap("belt", "tails", 9.0, both=True)
rig.set_gap("torso", "cowl", 0.010)
rig.set_gap(["arm_r", "arm_l"], "cowl", 0.010, both=True)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
rig.set_gap(BODY + ARMS + ["hand_r", "hand_l"], "hood", 0.012)
rig.set_gap(BODY, ARMS + ["hand_l", "hand_r"], 0.014)
rig.set_gap(LEGS, "skirt", 0.010)
rig.set_gap("skirt", LEGS, 0.010)
for _a in "lr":
    _b = "r" if _a == "l" else "l"
    rig.set_gap([f"leg_{_a}", f"shin_{_a}", f"foot_{_a}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.020)
rig.set_gap(BODY + ARMS + LEGS + ["hood", "hand_l"], "knife", 0.012)
rig.set_gap("knife", "hand_r", 9.0, both=True)
rig.set_gap("hood", ARMS + ["hand_r", "hand_l"], 0.014)

FOLDS = [(math.radians(d), t) for d, t in ((28, 20.0), (66, 22.0), (104, 19.0), (140, 22.5), (180, 20.0), (214, 22.5), (250, 19.0), (290, 22.0), (330, 20.0))]


def decals(pidx, rest, reg, backf):
    """The folds, the frayed hems, the wraps round shins and wrists."""
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    sk = (pidx == PN["skirt"]) & ~backf
    a = np.arctan2(x / 9.3, -(y - 0.4) / 7.9)
    for a0, top in FOLDS:
        da = np.abs((a - a0 - 0.06 * np.sin(0.5 * r) + math.pi) % (2 * math.pi) - math.pi)
        reg[sk & (r < top) & (da < 0.065)] = RI["crease"]
    hd = (pidx == PN["hood"]) & (reg == RI["hood"])           # the seam down the back of the hood
    reg[hd & (y > 1.0) & (np.abs(x) < 0.5) & (r < 43.0)] = RI["crease"]
    for s, sg in (("l", 1.0), ("r", -1.0)):
        sh = pidx == PN[f"shin_{s}"]                          # rags wound round the shin, not the same on both
        lo, hi = (-12.4, -2.6) if s == "l" else (-12.4, -5.0)
        q = sh & (z > lo) & (z < hi)
        reg[q] = RI["rag"]
        reg[q & (((z + 0.30 * sg * x + (0.0 if s == "l" else 1.3)) % 3.3) < 0.95)] = RI["ragl"]
        fo = pidx == PN[f"fore_{s}"]
        q = fo & (z > (6.2 if s == "r" else 4.6)) & (z < 9.2)
        reg[q] = RI["rag"]
        reg[q & (((z + 0.3 * x) % 2.9) < 0.8)] = RI["ragl"]
        if s == "r":
            th = pidx == PN["leg_r"]
            reg[th & (z < -11.0) & (z > -13.4)] = RI["rag"]
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0)
VIEW_YAW = {0: 0.0, 45: -12.0, 90: -30.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 30.0, 315: 12.0}      # the hood turns a little to the picture, so its mouth shows
FEET0 = ((5.4, -3.4, 0.0, 16.0, 0.0), (-5.6, 2.2, 0.0, -24.0, 0.0))      # left, right: x, y, rows, toes out, heel up
KN0 = dict(ax=(-0.40, -0.16, 0.90), side=(0.55, -0.83, 0.0))
RH0, LH0 = ("t", (-12.8, -6.6, 25.2)), ("t", (11.8, -0.4, 20.6))


VIEW_SIDE = {0: (0.85, -0.45, 0.25), 135: (0.90, 0.0, 0.35)}      # which way its curve lies: never edge-on to the viewer
RUN_SIDE = {0: (0.90, 0.30, 0.60)}
RUN_KNIFE = {0: (-0.55, -0.30, 0.78), 45: (-0.12, -0.62, 0.77), 225: (-0.76, -0.10, 0.64), 315: (-0.55, -0.40, 0.74)}      # and where it points in the run: never straight at the viewer
VIEW_HAND = {90: -2.6, 270: -4.0}      # from the side the fist is held a little further out, or the hood would hide the knife


def curl(ax, deg):
    """Which way the held knife's curve runs, for a blade pointing along ax: it cuts with the OUTSIDE of the curve, so the point always
    sweeps back from the blow -- up when the blade is level before him, behind him when it stands upright, never forward like a hook.
    (Every pose's own `side` used to say, and in half the clips it said the wrong way round.) The flat is turned towards the viewer."""
    ax = unitv(ax)
    if deg % 180 == 0 and ax[1] < -0.9:            # the blow straight at the viewer or away from him: edge-on, a thin line down the centre
        return tuple(unitv(np.array([0.12, ax[2], -ax[1]])))
    n = unitv(np.array([0.0, ax[2], -ax[1]])) + np.array([0.45, 0.0, 0.0])        # a quarter turn back from the blade in his own upright plane, and a little inward
    n = unitv(n - ax * float(n @ ax))
    c = np.cross(ax, rot("z", deg).T @ VIEW)
    if np.linalg.norm(c) < 0.05:
        return tuple(n)
    c = unitv(c)
    return tuple(unitv(n * 0.35 + c * (0.65 if float(c @ n) >= 0 else -0.65)))


def base_pose(deg=0):
    return dict(b=(0.0, 0.8, 0.0), pel=(0.0, 4.0, 0.0), tor=(0.0, 11.0, 0.0), h=(0.0, 5.0, 0.0), rigid=True, feet=FEET0, rh=("t", (RH0[1][0], RH0[1][1] + VIEW_HAND.get(deg, 0.0), RH0[1][2])), lh=LH0, kn=dict(KN0, side=VIEW_SIDE.get(deg, KN0["side"])), er=(-0.6, 0.6, -1.0), el=(0.9, 0.7, 0.0),
                sway=(0.0, 0.0), flare=0.0, flut=(0.10, 0.0), lift=0.0, lie=0.0, turn=0.0, cx=0.0, chain=((0.15, 0.10, -1.0), (0.05, 0.0, -1.0)), eyes=1, knee=(0.16, 0.10), hd=(0, 0), free=None, kd=(0, 0), crush=1.0)


def foot_run(p, x, toe, y0, stride, lift, duty=0.36):
    """One foot through a stride of the run, p = 0 where it lands: planted and carried back, then flung up behind and swung through."""
    p %= 1.0
    if p <= duty:
        t = p / duty
        return (x, y0 - stride / 2 + stride * t, 0.0, toe, 34.0 * max(t - 0.55, 0.0) / 0.45)
    t = (p - duty) / (1 - duty)
    return (x * (1 - 0.35 * math.sin(math.pi * t)), y0 + stride / 2 - stride * ease(t) + 3.0 * math.sin(math.pi * t) * (1 - t), lift * math.sin(math.pi * min(t * 1.12, 1.0)) ** 0.9 * (1.15 - 0.55 * t), toe,
            34.0 + 40.0 * math.sin(math.pi * min(t * 1.6, 1.0)) - 52.0 * t)


def mixp(A, B, t):
    """Between two poses."""
    if isinstance(A, dict):
        return {k: mixp(A[k], B[k], t) for k in A}
    if isinstance(A, tuple):
        return tuple(mixp(a, b, t) for a, b in zip(A, B)) if len(A) == len(B) and A[:1] != B[:1] or not isinstance(A[0], str) else (A[0], mixp(A[1], B[1], t)) if A[0] == B[0] else (A if t < 0.5 else B)
    if isinstance(A, bool) or A is None or isinstance(A, str):
        return A if t < 0.5 else B
    return A * (1 - t) + B * t


def channels(anim, f, deg=0):
    C = base_pose(deg)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # it cannot stand still: the weight goes from foot to foot, the head jerks, the knife trembles by a pixel
        w = [0, 0.6, 1.0, 1.0, 0.3, -0.6, -1.0, -0.6][f]
        C.update(b=(1.1 * w, 0.8, [0, 0, -1, -1, 0, 0, -1, -1][f]), pel=(0.0, 4.0, 1.4 * w), tor=(1.5 * w, 11.0, -2.6 * w), hd=([0, 0, 0, 1, 1, 0, 0, 0][f], [0, 0, 0, 0, 0, -1, -1, 0][f]),
                 kd=(0, [0, 1, 1, 0, 0, 1, 1, 0][f]), sway=(0.5 * math.sin(ph - 0.8), 0.2 * math.sin(ph - 1.6)), flut=(0.16, ph),
                 chain=((0.15 + 0.10 * math.sin(ph - 0.6), 0.10, -1.0), (0.05 + 0.22 * math.sin(ph - 1.4), 0.0, -1.0)))
    elif anim == "walk":
        # low and headlong: long strides, the body thrown forward, everything loose flying behind
        bob = [0, -1, 0, 1, 0, -1, 0, 1][f]
        fl, fr = foot_run(f / FRAMES, 2.8, 6.0, -1.0, 17.0, 7.5), foot_run(f / FRAMES + 0.5, -2.8, -6.0, -1.0, 17.0, 7.5)
        C.update(b=(0.0, -1.0, bob - 1.0), pel=(-9.0 * c, 14.0, 0.0), tor=(16.0 * c, 20.0, 2.0 * s), h=(0.0, 4.0, 0.0), feet=(fl, fr), knee=(0.05, 0.05),
                 rh=("t", (-12.0 + 0.8 * c, -7.6 + VIEW_HAND.get(deg, 0.0) - (2.0 if deg == 270 else 3.8) * c, 25.6 - 0.4 * c)), lh=("t", (10.6 + 1.0 * c, 4.6 + 4.6 * c, 26.4 + 1.6 * c)), er=(-0.8, 0.7, -0.1), el=(0.8, 0.5, 0.5),
                 kn=dict(ax=tuple(np.array(RUN_KNIFE.get(deg, (-0.50, -0.58, 0.64))) + (0, -0.08 * c, 0)), side=RUN_SIDE.get(deg, (0.45, -0.60, -0.55) if deg not in RUN_KNIFE else (0.62, -0.78, 0.0))), sway=(-0.8 * math.sin(ph - 0.7), 4.6 + 0.8 * math.cos(2 * ph - 0.6)), flare=0.06, flut=(0.70, 2 * ph), lift=2.4 + 1.0 * math.cos(2 * ph - 1.0),
                 chain=((0.20, 1.0, -0.55 + 0.25 * math.cos(ph - 0.8)), (0.10, 1.0, -0.05 + 0.45 * math.cos(ph - 1.6))))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0, deg)
        UPP = dict(rh=("t", (-8.0, 0.6, 44.4)), kn=dict(ax=(-0.14, 0.50, 0.85), side=(0.62, -0.78, 0.0)), er=(-0.9, 0.2, 0.2), lh=("t", (9.0, -9.0, 31.0)), el=(0.9, 0.2, -0.3),
                   chain=((0.0, -0.3, -1.0), (0.1, 0.35, -1.0)))
        DWN = dict(rh=("w", (-2.0, -17.0, 22.0)), kn=dict(ax=(0.02, -1.0, 0.0), side=(0.35, 0.0, -0.94)), er=(-0.8, 0.5, 0.35), lh=("t", (11.0, 5.0, 25.0)), el=(0.8, 0.6, 0.3),
                   chain=((0.3, 0.9, -0.5), (0.2, 0.9, 0.1)))
        if i == 1:             # the knife goes up, the body coils
            C.update(b=(0.0, 0.6, -1.0), pel=(-6.0, 3.0, 0.0), tor=(-14.0, 6.0, 0.0), h=(4.0, 3.0, 0.0), **dict(UPP, rh=("t", (-10.4, -4.0, 40.0)), kn=dict(ax=(-0.24, 0.0, 1.0), side=(0.62, -0.78, 0.0)), lh=("t", (10.4, -5.0, 28.0))))
        elif i == 2:           # over the right shoulder, as high as it goes
            C.update(b=(0.0, 1.0, 1.0), pel=(-10.0, 0.0, 0.0), tor=(-22.0, -3.0, 0.0), h=(6.0, -3.0, 0.0), sway=(0.0, -0.6), **UPP)
        elif i == 3:           # and down: the whole back behind it, the blade level
            C.update(b=(0.0, -1.6, -3.0), pel=(10.0, 16.0, 0.0), tor=(22.0, 24.0, 0.0), h=(-4.0, 16.0, 0.0), sway=(0.0, 2.6), flare=0.10, flut=(0.4, 1.0), lift=1.6, **DWN)
        elif i == 4:           # it stays in, a row deeper
            C.update(b=(0.0, -1.6, -4.0), pel=(10.0, 17.0, 0.0), tor=(22.0, 25.0, 0.0), h=(-4.0, 17.0, 0.0), sway=(0.0, 1.2), flare=0.06, flut=(0.3, 1.8), lift=0.6,
                     **dict(DWN, rh=("w", (-2.0, -16.6, 21.0)), chain=((0.2, 0.5, -1.0), (0.1, 0.6, -0.6))))
        elif i == 5:           # torn out again
            C.update(b=(0.0, -0.8, -2.4), pel=(6.0, 11.0, 0.0), tor=(12.0, 19.0, 0.0), h=(-2.0, 11.0, 0.0), sway=(0.0, -0.4), rh=("t", (-7.6, -10.6, 26.0)), kn=dict(ax=(-0.10, -0.82, 0.46), side=(0.5, -0.6, -0.6)),
                     lh=("t", (11.4, 3.0, 23.4)), chain=((0.1, 0.0, -1.0), (0.0, -0.3, -1.0)))
        else:
            C.update(b=(0.0, -0.3, -1.0), pel=(2.0, 6.0, 0.0), tor=(4.0, 15.0, 0.0), h=(0.0, 8.0, 0.0), rh=("t", (-10.4, -7.6, 27.0)), kn=dict(ax=(-0.24, -0.54, 0.80) if deg != 225 else (-0.44, -0.26, 0.86), side=(0.6, -0.8, 0.0)),      # (nw: beside the hood, or one pixel of it shows above)
                     chain=((0.12, 0.05, -1.0), (0.0, -0.15, -1.0)))
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "run":
        return run_in(int(f), deg)
    return C


# Where the body lies: turned towards the picture's width, so that a fallen figure is seen whole (as the family's rogue falls)
LIE = {0: 62.0, 45: 74.0, 90: 84.0, 135: 104.0, 180: 118.0, 225: 256.0, 270: 276.0, 315: 288.0}


def death(i, deg):
    """1 struck, it stumbles, arms flung out; 2 the knife goes, the knees give; 3 on its knees; 4 it pitches over; 5 on its face, bounces; 6 = 7 it lies, the knife out of reach."""
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    C = base_pose()
    tw = [0, 0.12, 0.36, 0.60, 0.84, 1.0, 1.0][i]
    C.update(turn=(LIE[deg] - deg) * tw, cx=[0, 0, 0.15, 0.40, 0.80, 1.0, 1.0][i])
    hid = LIE[deg] > 180       # its right side is the far one: there the knife slides further off, clear of the body
    kx, ky = (-26.0, -7.0) if hid else (-15.0, -19.0)
    lying = dict(p=(kx, ky, 0.9), ax=(-0.42, -0.90, 0.0), side=(-0.90, 0.42, 0.0)) if not hid else dict(p=(kx, ky, 0.9), ax=(-0.22, 0.97, 0.0), side=(0.97, 0.22, 0.0))
    if i == 1:
        C.update(b=(0.6, 1.4, -1.0), pel=(0.0, -4.0, 3.0), tor=(-10.0, -12.0, -5.0), h=(8.0, -14.0, 6.0), rh=("t", (-15.0, -3.0, 36.0)), lh=("t", (15.0, -2.0, 35.0)), er=(-0.6, 0.6, -0.6), el=(0.6, 0.6, -0.6),
                 kn=dict(ax=(-0.72, -0.10, 0.68), side=(0.6, -0.6, 0.4)), sway=(0.0, -2.0), flare=0.08, chain=((0.8, -0.3, -0.5), (0.9, 0.0, 0.2)), eyes=2)
    elif i == 2:
        C.update(b=(0.0, -1.0, -5.0), pel=(0.0, 10.0, -3.0), tor=(6.0, 18.0, 4.0), h=(-6.0, 14.0, -4.0), rh=("t", (-13.0, -9.0, 25.0)), lh=("t", (13.0, -6.0, 26.0)), sway=(0.0, 1.0), flut=(0.4, 1.0),
                 feet=((4.6, -3.0, 0.0, 14.0, 10.0), (-4.6, 6.0, 0.0, -16.0, 40.0)), free=dict(p=(-16.0 + 0.4 * (kx + 15.0), -14.0, 13.0), ax=(-0.75, -0.55, -0.30), side=(-0.5, 0.8, 0.2)), chain=((0.4, 0.2, -1.0), (0.3, 0.3, -0.8)))
    elif i == 3:
        C.update(rigid=False, b=(0.0, -2.0, -11.0), pel=(0.0, 16.0, 0.0), tor=(-4.0, 20.0, 0.0), h=(6.0, 14.0, 6.0), rh=("t", (-10.0, -8.0, 21.0)), lh=("t", (11.0, -6.0, 21.0)), sway=(0.0, 2.0),
                 feet=((4.4, 12.0, 0.6, 8.0, 80.0), (-4.4, 13.0, 0.6, -8.0, 80.0)), free=dict(lying, p=(kx + 1.5, ky + 3.0, 2.6), ax=(-0.60, -0.78 if not hid else 0.6, 0.18)), chain=((0.3, 0.0, -1.0), (0.4, 0.2, -0.7)))
    elif i == 4:
        C.update(rigid=False, b=(0.0, -4.0, -13.0), pel=(0.0, 48.0, 0.0), tor=(-4.0, 24.0, 2.0), h=(6.0, -8.0, 4.0), rh=("w", (-10.0, -22.0, 3.0)), lh=("w", (10.0, -20.0, 3.0)), sway=(0.0, 2.0), lie=0.5,
                 crush=0.90, feet=((5.4, 14.0, 0.8, 18.0, 85.0), (-4.0, 16.6, 0.8, -8.0, 85.0)), free=dict(lying, p=(kx, ky + 1.0, 0.9)), chain=((0.4, -0.8, -0.2), (0.6, -0.8, 0.0)))
    else:
        u = 1.0 if i == 5 else 0.0
        C.update(rigid=False, b=(0.0, -6.0, -16.4 + 1.2 * u), pel=(3.0, 84.0 - 4 * u, 0.0), tor=(-5.0, 4.0 - 8.0 * u, 2.0), h=(10.0, -6.0 - 10.0 * u, 8.0), rh=("w", (-10.0, -31.0, 1.4 + 1.5 * u)), lh=("w", (12.5, -20.0, 1.4 + 1.0 * u)),
                 er=(-0.9, 0.0, 0.5), el=(0.95, 0.3, 0.3), lie=1.0, sway=(0.0, 0.0), flare=0.16, eyes=0, knee=(0.5, 0.5),
                 crush=0.62 + 0.10 * u, feet=((8.4, 14.6, 1.0, 34.0, 88.0), (-3.4, 19.4, 1.0, -8.0, 88.0)), free=dict(lying), chain=((0.8, -0.5, 0.0), (0.4, -0.9, 0.0)))
    return C


# ---- the way in: it storms through the doors, knife high; brakes, falls over its own speed, comes up with the knife before its face
RN = 12


def run_in(i, deg):
    C = base_pose(deg)
    if i >= RN - 1:
        return channels("idle", 0, deg)
    if i < 6:
        ph = 2 * math.pi * i / 6
        s, c = math.sin(ph), math.cos(ph)
        bob = [0, -1, 1, 0, -1, 1][i]
        fl, fr = foot_run(i / 6, 2.6, 8.0, -0.5, 21.0, 10.5, 0.34), foot_run(i / 6 + 0.5, -2.6, -8.0, -0.5, 21.0, 10.5, 0.34)
        C.update(b=(0.0, 0.0, bob - 1.0), pel=(-12.0 * c, 12.0, 0.0), tor=(10.0 * c, 16.0, 3.0 * s), h=(0.0, -12.0, 3.0 * s), feet=(fl, fr), knee=(0.05, 0.05),
                 rh=("s", (-3.0 + 0.8 * s, 0.4 + 1.2 * c, 14.6)), kn=dict(ax=(0.05 + 0.10 * s, 0.50 + 0.10 * c, 0.80), side=(0.30, -0.95, 0.0) if deg else (0.95, -0.25, 0.0)), er=(-1.0, 0.3, 0.0),
                 lh=("t", (13.0, 4.0 + 6.0 * c, 29.0 + 2.6 * c)), el=(0.7, 0.4, 0.6), sway=(-1.2 * math.sin(ph - 0.7), 6.6 + 1.0 * math.cos(2 * ph - 0.6)), flare=0.10, flut=(1.0, 2 * ph), lift=3.4 + 1.2 * math.cos(2 * ph - 1.0),
                 chain=((0.4, 1.0, -0.30 + 0.5 * math.cos(ph - 0.8)), (0.2, 1.0, 0.30 + 0.6 * math.cos(ph - 1.6))))
    elif i in (6, 7):          # heels in, thrown back, the robe flies on ahead
        k = i - 6
        C.update(b=(0.0, 3.6 + 0.6 * k, -3.4 - 3.0 * k), pel=(-6.0, -14.0 - 2 * k, 0.0), tor=(-6.0, -14.0 + 3 * k, 0.0), h=(4.0, -10.0 + 4 * k, 0.0), feet=((4.8, -10.5 - 1.6 * k, 0.6, 12.0, -28.0), (-4.6, -6.0 - 1.6 * k, 0.6, -14.0, -28.0)),
                 rh=("s", ((-7.0, 3.0, 11.0), (-9.0, 1.0, 8.0))[k]), kn=dict(ax=((-0.30, 0.10, 0.95), (-0.45, -0.10, 0.88))[k], side=(0.6, -0.8, 0.0)), er=(-0.9, 0.3, 0.2),
                 lh=("t", (14.0, -8.0, 35.0 - 2 * k)), el=(0.8, 0.5, -0.3), sway=(0.0, -5.4 + 1.6 * k), flare=0.08, flut=(0.8, 1.0 + 2 * k), lift=-0.6, chain=((0.3, -1.0, 0.2 - 0.6 * k), (0.2, -1.0, 0.4 - 0.9 * k)))
    elif i == 8:               # over its own feet, the left hand on the floor
        C.update(b=(0.0, 2.0, -7.0), pel=(0.0, 40.0, 0.0), tor=(-10.0, 26.0, 0.0), h=(6.0, 22.0, 0.0), feet=((4.8, -6.0, 0.0, 14.0, 0.0), (-4.8, 8.0, 0.0, -16.0, 42.0)),
                 lh=("w", (6.0, -15.5, 1.6)), el=(0.95, 0.1, 0.3), rh=("s", (-9.0, 8.0, 7.0)), er=(-0.7, 0.2, 0.7), kn=dict(ax=(-0.45, 0.30, 0.84), side=(0.6, -0.8, 0.0)), sway=(0.0, 3.0), flare=0.05, lift=1.6, flut=(0.5, 2.0),
                 chain=((0.6, -0.6, -0.2), (0.7, -0.3, 0.0)))
    elif i == 9:               # up again, the knife before its face
        C.update(b=(0.0, 0.8, -4.6), pel=(0.0, 14.0, 0.0), tor=(6.0, 17.0, 0.0), h=(0.0, 12.0, 0.0), rh=("w", (-4.6, -14.0 - (4.5 if deg == 270 else 0.0), 25.0)), kn=dict(ax=(0.12, -0.10, 1.0), side=(0.7, -0.7, 0.0)), er=(-0.95, 0.2, -0.2),
                 lh=("t", (12.6, -3.0, 24.0)), sway=(0.0, -0.8), flut=(0.3, 2.4), chain=((0.0, -0.3, -1.0), (0.0, -0.4, -1.0)))
    else:
        C.update(b=(0.0, 0.3, -1.6), pel=(0.0, 7.0, 0.0), tor=(2.0, 14.0, 0.0), h=(0.0, 8.0, 0.0), rh=("t", (-9.8, -8.4, 28.0)), kn=dict(ax=(-0.18, -0.34, 0.92), side=(0.65, -0.76, 0.0)), sway=(0.0, 0.3),
                 chain=((0.2, 0.2, -1.0), (0.1, 0.2, -1.0)))
    return C


def ik2(S, Tg, l1, l2, pole):
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc


def push_out(P, A, B, r, up=0.0):
    """Cloth is kept off a limb: what is nearer to the bone A-B than r is moved out to r."""
    ab = B - A
    t = np.clip(((P - A) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    q = A + ab * t[:, None]
    d = P - q
    n = np.linalg.norm(d, axis=1)
    m = n < r
    P[m] = q[m] + d[m] / np.maximum(n[m], 1e-6)[:, None] * r
    return P


CX = {}


def pose(anim, f, deg, probe=False):
    C = channels(anim, f, deg)
    ROOT = R4(rot("z", deg + C["turn"]))
    BP = T(pt(*C["b"])) @ T(HIP) @ R4(ypr(*C["pel"])) @ T(-HIP)
    BT = BP @ T(WST) @ R4(ypr(*C["tor"])) @ T(-WST)
    hy, hp, hr = C["h"]
    vy = VIEW_YAW[deg] * (1.0 if anim != "death" else [1, 0.8, 0.4, 0, 0, 0, 0, 0][int(f)])
    if C["rigid"]:             # the hood moves in whole pixels
        d = xform(ROOT, xform(BT, NECK)) - xform(ROOT, NECK)
        dx, dy = round(d[0] * cam.s) + C["hd"][0], round(float(d @ UPV) * cam.s) + C["hd"][1]
        HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(NECK) @ R4(ypr(hy + vy, hp, hr)) @ T(-NECK)
    else:
        HW = ROOT @ BT @ T(NECK) @ R4(ypr(hy + vy, hp, hr)) @ T(-NECK)
    W = np.zeros((rig.nv, 3))
    # the arms
    limbs, hand = {}, {}
    for s_, sg, key, pk in (("r", -1.0, "rh", "er"), ("l", 1.0, "lh", "el")):
        S_ = xform(BT, SHO * (sg, 1, 1))
        kind, v = C[key]
        tgt = xform(BT, pt(*v)) if kind == "t" else S_ + pt(*v) if kind == "s" else pt(*v)
        if s_ == "r" and C["kd"][1]:
            tgt = tgt + pt(0, 0, C["kd"][1])
        E_, H_ = ik2(S_, tgt, UA, FA, C[pk])
        limbs[s_], hand[s_] = (S_, E_, H_), H_
    # the legs
    legs = {}
    for k, (s_, sg) in enumerate((("l", 1.0), ("r", -1.0))):
        x, y, z, toe, heel = C["feet"][k]
        M = T(pt(x, y, z)) @ R4(rot("z", toe) @ rot("x", heel))        # on the ball of the foot when the heel is up
        piv = np.array([0, -4.0 * U, 0]) if heel > 0 else np.array([0, 1.4 * U, 0])
        FM = T(pt(x, y, z)) @ R4(rot("z", toe)) @ T(piv) @ R4(rot("x", heel)) @ T(-piv) @ T((0, 0, 2.2 * U))
        A_ = FM[:3, 3]
        S_ = xform(BP, HJ * (sg, 1, 1))
        kx = C["knee"][k]
        K_, A2 = ik2(S_, A_, TH, SH, (sg * kx * 2.2 + 0.0, -1.0, 0.15) if C["lie"] < 0.9 else (sg * 0.9, -0.1, 0.35))
        FM[:3, 3] = A2
        legs[s_] = (S_, K_, A2, FM)
    # the knife
    if C["free"]:
        fr = C["free"]
        KM = T(pt(*fr["p"])) @ R4(aim((0, 0, 1), (1, 0, 0), fr["ax"], fr["side"]))
    else:
        KM = T(hand["r"]) @ R4(aim((0, 0, 1), (1, 0, 0), C["kn"]["ax"], curl(C["kn"]["ax"], deg + C["turn"])))
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in HOOD_PARTS:
            W[p["sl"]] = xform(HW, V)
            if C["crush"] != 1.0:      # an emptier, softer hood once it lies on the floor
                Z = W[p["sl"]][:, 2]
                nz = np.maximum(Z, 0.0) * (C["crush"] if n != "tail" else max(1.0 - 1.45 * (1 - C["crush"]), 0.0)) + 0.1 * U
                if n == "tail":        # its point slides down beside it
                    W[p["sl"]] += np.outer(0.55 * (Z - nz), ROOT[:3, 0])
                W[p["sl"], 2] = nz
            continue
        if n in ("torso", "cowl"):
            Vr = xform(BT, V)
        elif n == "belt":
            Vr = xform(BP, V)
        elif n == "skirt":
            h01 = np.clip((V[:, 2] - pt(0, 0, 9.0)[2]) / pt(0, 0, SK_TOP - 9.0)[2], 0, 1)
            low = (1.0 - h01) ** 1.3
            stiff = np.maximum(ease_np((h01 - 0.55) / 0.45), C["lie"])[:, None]
            hang = V + (xform(BP, WST) - WST)
            P = xform(BP, V) * stiff + hang * (1 - stiff)
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph)) * U
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph + 0.8)) * U
            mid = P[:, :2].mean(0)
            P[:, :2] = mid + (P[:, :2] - mid) * (1.0 + low * C["flare"])[:, None]
            P[:, 2] += low * (0.5 - 0.5 * np.cos(SK_A)) * C["lift"] * 1.1 * U + low * amp * 0.5 * np.sin(4 * SK_A + fph) * U
            for s_ in "lr":
                S_, K_, A_, _m = legs[s_]
                P = push_out(P, S_, K_, 3.3 * U)
                P = push_out(P, K_, A_, 2.9 * U)
            P[:, 2] = np.maximum(P[:, 2], 0.10 * U)
            if C["lie"] > 0:   # cloth on a body that lies: it settles
                P[:, 2] = np.minimum(P[:, 2], lerp(9.9, float(legs["l"][0][2]) + 3.4 * U + 9.9 * (1 - C["lie"]), 1.0))
            Vr = P
        elif n == "tails":
            w = np.clip((KNOT[2] - V[:, 2]) / pt(0, 0, 9.0)[2], 0, 1)
            P = xform(BP, V) if C["lie"] > 0.4 else V + (xform(BP, KNOT) - KNOT)
            P[:, 0] += w ** 1.5 * (1.2 * C["sway"][0] + 0.5 * math.sin(C["flut"][1]) * min(C["flut"][0] * 4, 1)) * U
            P[:, 1] += w ** 1.5 * (0.5 * C["sway"][1]) * U
            P[:, 2] = np.maximum(P[:, 2], 0.5 * U)
            P[:, 1] -= w * 2.2 * U
            Vr = P
        elif n[:3] == "leg":
            S_, K_, A_, FM = legs[n[-1]]
            Vr = xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), K_ - S_, (0, -1, 0.3))), V)
        elif n[:4] == "shin":
            S_, K_, A_, FM = legs[n[-1]]
            Vr = xform(T(K_) @ R4(aim((0, 0, -1), (0, -1, 0), A_ - K_, (0, -1, 0.3))), V)
        elif n[:4] == "foot":
            Vr = xform(legs[n[-1]][3], V)
        elif n in ("knife", "grip"):
            Vr = xform(KM, V)
        else:
            s_ = n[-1]
            S_, E_, H_ = limbs[s_]
            if n[:3] == "arm":
                Vr = xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), E_ - S_, (0, -1, 0.3))), V)
            elif n[:4] == "fore":
                Vr = xform(T(E_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0, 0, -1))), V)
            elif s_ == "r":
                Vr = xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0, -1, 0))), V)
            else:
                Vr = xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), unitv(H_ - E_), (0, 0, -1))), V)
        W[p["sl"]] = xform(ROOT, Vr)
    # the chain: three links on from the wrist
    wr = lerp(limbs["l"][2], limbs["l"][1], 0.10)
    d0, d1 = C["chain"]
    links, q = [], wr + unitv(d0) * 1.0 * U
    for k in range(3):
        d = unitv(lerp(d0, d1, k / 2.0))
        c_ = q + d * 2.1 * U
        c_[2] = max(c_[2], 0.8 * U)
        links.append((xform(ROOT, c_), ROOT[:3, :3] @ d))
        q = c_ + d * 1.9 * U
    move = np.zeros(3)
    if anim == "death" and f > 0:
        if f in (6, 7) and probe:
            return W
        if deg not in CX:      # lying, the whole of it stands in the middle of the cell
            xs = pose("death", 6, deg, probe=True)[:, 0]
            CX[deg] = -0.5 * float(xs.min() + xs.max())
        move[0] = CX[deg] * C["cx"]
    if anim == "death" and f > 0 or anim == "run" and f >= 6:          # what lies or slides there stays ON the ground row: moved back whole, never squashed
        over = (BOT_ROW - 0.05 - cam.ay) / cam.s + float((W @ UPV).min())
        move[1] = max(-over, 0.0) / math.sin(ELEV)
    W += move
    if anim not in ("death",):
        over = (BOT_ROW - 0.05 - cam.ay) / cam.s + W @ UPV
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    R3 = ROOT[:3, :3]
    lat = float((R3 @ np.array([1.0, 0, 0])) @ VIEW)
    far = [f"{n}_{s_}" for n in ("arm", "fore", "hand", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if C["lie"] < 0.9 else []
    BW = ROOT @ BT
    return dict(W=W, C=C, deg=deg, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), far=far,
                mark=xform(BW, MARK) + move, mfwd=BW[:3, :3] @ np.array([0, -1.0, 0]), links=[(a + move, b) for a, b in links], anim=anim, f=f)


def ease_np(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def fit():
    """In the s still the hood's top lands on row TOP_ROW + 1 and the lower sole on row BOT_ROW - 1 (the outline takes a row each way)."""
    global cam
    for _ in range(3):
        W = pose("idle", 0, 0)["W"]
        h = W @ UPV
        top, bot = float(max(h[PARTS[PN[n]]["sl"]].max() for n in ("hood", "tail"))), float(min(h[PARTS[PN["foot_r"]]["sl"]].min(), h[PARTS[PN["foot_l"]]["sl"]].min()))
        s = (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)
        cam = Cam(s, TOP_ROW + 1 - 0.25 + s * top)


fit()
AY0 = cam.ay
print(f"[{UNIT}] model: {len(PARTS)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit (drawn for {1 / U:.0f}), origin row {cam.ay:.2f}")

# --------------------------------------------------------------- the picture ---
EYE_PLAN = {}


def eye_plan(P):
    """The two burning eyes as this view shows them: slanting down to the middle; the inner pixel burns brightest."""
    if float(P["fwd"] @ VIEW) < 0.10:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    sp = abs(ax - bx)
    if sp >= 3.6:
        return dict(w=6, px=[(0, 0, 0), (1, 0, 1), (1, 1, 1), (4, 0, 1), (4, 1, 1), (5, 0, 0)])
    if sp >= 2.2:
        return dict(w=5, px=[(0, 0, 0), (1, 0, 1), (1, 1, 1), (4, 0, 1), (4, 1, 1)] if P["fwd"][0] > 0 else [(0, 0, 1), (0, 1, 1), (3, 0, 1), (3, 1, 1), (4, 0, 0)])
    return dict(w=2, px=[(0, 0, 0), (1, 0, 1), (1, 1, 1)] if P["fwd"][0] > 0 else [(0, 0, 1), (0, 1, 1), (1, 0, 0)])


def eye_corner(P, plan):
    (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    return int(math.floor(0.5 * (ax + bx) - 0.5 * plan["w"] + 0.5 + 1e-6)) + plan.get("dx", 0), int(math.floor(0.5 * (ay + by)))


DARK_R = (RI["void"],)


def eye_seat(P, S):
    """Slide the pair sideways, once per view, to where the most of it stands in the still's own opening."""
    plan = EYE_PLAN[P["deg"]]
    if plan:
        x0, y0 = eye_corner(P, plan)
        dark = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] in DARK_R
        score = lambda d: sum(2 * dark(x0 + d + x, y0 + y) + 0.5 * dark(x0 + d + x - 1, y0 + y) + 0.5 * dark(x0 + d + x + 1, y0 + y) for x, y, _ in plan["px"]) - 0.3 * abs(d)
        plan["dx"] = max(range(-4, 5), key=score)


# the mark: a ring with a stroke through it, drawn by hand for the front and for the two diagonals
MARKS = {0: ["..###.#", ".#...#.", "#...#.#", "#..#..#", "#.#...#", ".#...#.", "#.###.."],
         45: [".##.", "#..#", "#.##", "##.#", "#..#", ".##."],
         315: [".##.", "#..#", "#.##", "##.#", "#..#", ".##."]}


def mark_px(P):
    deg = P["deg"]
    if deg not in MARKS or float(P["mfwd"] @ VIEW) < 0.12:
        return {}
    G = MARKS[deg]
    h, w = len(G), len(G[0])
    x, y = cam.project(P["mark"])
    x0, y0 = int(math.floor(x - 0.5 * w + 0.5 + 1e-6)), int(math.floor(y - 0.5 * h + 0.5))
    return {(x0 + i, y0 + j): (C_GOLD if i + j < 0.62 * (w + h) else C_GOLD2) for j in range(h) for i in range(w) if G[j][i] == "#"}


V_RING = [(0, -2, 1), (-1, -1, 1), (1, -1, 0), (-1, 0, 1), (1, 0, 0), (-1, 1, 1), (1, 1, 0), (0, 2, 0)]                    # a link seen flat: 3 x 5, a hole of 1 x 3
H_RING = [(-2, 0, 1), (-1, -1, 1), (0, -1, 1), (1, -1, 1), (2, 0, 0), (-1, 1, 0), (0, 1, 0), (1, 1, 0)]


def chain_px(P):
    """-> {(x, y): (colour, depth)}: link, link on edge, link."""
    out = {}
    pr = [(cam.project(a), 6.0 - float(a @ VIEW), b) for a, b in P["links"]]
    for k, ((x, y), dep, b) in enumerate(pr):
        vx, vy = float(b[0]), float(b @ UPV)
        vert = abs(vy) >= 0.8 * abs(vx)
        x0, y0 = int(math.floor(x + 1e-6)), int(math.floor(y + 1e-6))
        if k == 1:
            px = [(0, -1, 1), (0, 0, 1), (0, 1, 0)] if vert else [(-1, 0, 1), (0, 0, 1), (1, 0, 0)]
        else:
            px = V_RING if vert else H_RING
        for dx, dy, c in px:
            out[(x0 + dx, y0 + dy)] = (C_IRON if c else C_IRON2, dep)
    # joined up: no gap between a link and the next
    pts_ = [(int(math.floor(x + 1e-6)), int(math.floor(y + 1e-6)), dep) for (x, y), dep, _ in pr]
    return out


def paint(B, P, prev=None):
    C = P["C"]
    CELL = cam.cell
    S = rig.shade(B, prev, rigid=("hood",) if C["rigid"] else (), darker=P["far"], thin=("knife", "fore_l", "fore_r", "shin_l", "shin_r", "tails"))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    # ---- the mark on the chest: only where the chest itself is seen
    ch = solid & np.isin(g, [rig.gi("torso")]) & (reg == RI["robe"])
    for (x, y), col in mark_px(P).items():
        if 0 < x < CELL and 0 < y < CELL and ch[y, x]:
            img[y, x] = col
    # ---- the eyes
    plan = EYE_PLAN.get(P["deg"])
    if plan and C["eyes"] and float(P["fwd"] @ VIEW) > 0.10:
        x0, y0 = eye_corner(P, plan)
        for dx, dy, hot in plan["px"]:
            x, y = x0 + dx, y0 + dy
            if 0 < x < CELL and 0 < y < CELL and solid[y, x] and reg[y, x] in DARK_R and S["img"][y, x] != C_OUT:
                img[y, x] = C_EYE if hot and C["eyes"] == 1 else C_EYE2
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # ---- the chain
    cp = chain_px(P)
    cm = np.zeros((CELL, CELL), dtype=bool)
    for (x, y), (col, dep) in cp.items():
        if 1 < x < CELL - 1 and 1 < y < BOT_ROW and not (solid[y, x] and B["dep"][y, x] < dep - 0.02 and g[y, x] not in (rig.gi("fore_l"),)):
            cm[y, x] = True
    e = grow(cm) & ~cm
    e[BOT_ROW + 1:] = False
    img[e] = C_OUT
    for (x, y), (col, dep) in cp.items():
        if 1 < x < CELL - 1 and 1 < y < CELL - 1 and cm[y, x]:
            img[y, x] = col
    img[:1], img[-1:] = -1, -1
    hs = np.zeros((CELL, CELL))
    hs[cm] = 1.0
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], hs[..., None]], -1)
    return img, S, ref


# -------------------------------------------------------------------- render --
cells, refs, IDLE0 = {}, {}, {}


def seat(deg):
    """Every direction stands on the same ground row."""
    cam.ay = AY0
    cam.ay = BOT_ROW - 0.1 + cam.s * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for _ in range(4):
        P = pose("idle", 0, deg)
        EYE_PLAN[deg] = eye_plan(P)
        img, _s, _r = paint(rig.cast(P["W"], cam, decals), P)
        if np.nonzero(img >= 0)[0].max() >= BOT_ROW:
            break
        cam.ay += 0.3
    eye_seat(P, _s)
    CX.pop(deg, None)


enter = {}
for dname, deg in DIRS:
    if ENTER_ONLY and dname not in ("s", "e", "w"):
        continue
    seat(deg)
    for anim in (["idle"] if QUICK or ENTER_ONLY else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (rig.cast(P["W"], cam, decals), P)
        state, start = None, 0
        if anim in ("attack", "death") and dname in IDLE0:
            cells[(dname, anim, 0)], refs[(dname, anim, 0)], state = IDLE0[dname]
            start = 1
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs[start:]:
                img, state, ref = paint(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)], refs[(dname, anim, f)] = img, ref
                if anim == "idle" and f == 0 and _pass == 1:
                    IDLE0[dname] = (img, ref, state)
        if anim == "attack" and dname in IDLE0:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = IDLE0[dname][0].copy(), IDLE0[dname][1]
        if anim == "death" and not QUICK:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, anim, 6)].copy(), refs[(dname, anim, 6)]
    # ---- the way in: s, e, w
    if dname in ("s", "e", "w") and (ENTER_ONLY or not PARTIAL):
        bufs = [pose("run", f, deg) for f in range(RN - 1)]
        bufs = [(rig.cast(P["W"], cam, decals), P) for P in bufs]
        state, fr = None, {}
        for _pass in range(2):
            for f in range(6):
                fr[f], state, _r = paint(bufs[f][0], bufs[f][1], state)
        for f in range(6, RN - 1):
            fr[f], state, _r = paint(bufs[f][0], bufs[f][1], state)
        fr[RN - 1] = cells[(dname, "idle", 0)]
        enter[dname] = [fr[f] for f in range(RN)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)

if enter:
    rows = []
    for d, im in enter.items():
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_{d}_run.png"), np.concatenate([to_rgba(i, PAL) for i in im], 1))
        k_ = [big(flat(to_rgba(i, PAL), FLOORS[0] if (j % 6 + j // 6 + len(rows)) % 2 else "242436"), 3) for j, i in enumerate(im)]
        rows += [np.concatenate(k_[:6], 1), np.concatenate(k_[6:], 1)]
    save_rgba(os.path.join(OUT, "enter_contact_3x.png"), np.concatenate(rows, 0))

# ------------------------------------------------------------------- reports --
every = list(cells.items()) + [((d, "run", i), im) for d, v in enter.items() for i, im in enumerate(v)]
used = sorted({PAL[i] for _, v in every for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in every:
    ys, xs = np.nonzero(im >= 0)
    n_ = im.shape[0]
    if a_ == "idle" and f_ == 0:
        print(f"[{UNIT}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
    if min(xs.min(), ys.min(), n_ - 1 - xs.max()) < 3 or ys.max() > n_ - 8:
        print(f"[{UNIT}] WARNING {d_} {a_} {f_}: L {xs.min()} T {ys.min()} R {n_ - 1 - xs.max()}, bottom row {ys.max()} of {n_ - 8}")
if ENTER_ONLY:
    sys.stdout.flush()
    os._exit(0)
if not QUICK:
    for a in ANIMS:
        fl = {d: flicker(cells, refs, d, a) for d, _ in DIRS}
        print(f"[flicker] {a:11s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))

# -------------------------------------------------------------------- output --
for d, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{d}.png"), to_rgba(cells[(d, "idle", 0)], PAL))
    for a in ([] if QUICK else ANIMS):
        save_rgba(os.path.join(OUT, f"{UNIT}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1))
        if a == "death":
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], PAL))
review(OUT, UNIT, cells, PAL, [] if QUICK else ANIMS)
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", "--cell=80", "--scale=3",
                          "--bg=" + FLOORS[0], "--anims=" + ",".join(ALL_ANIMS), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip()[-300:])
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
