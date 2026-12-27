"""The Penitent (unit id `penitent`) -- the rare of the Fallen Cathedral: an angel who fell and is sorry.

  tools/blender-sprites/cathedral_penitent/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4 | --big 1.5]

It began as a copy of the approved Seraph (../seraph/seraph.py), which it redrew byte for byte (48 files of 48) before anything was
changed. The camera, the light, the ray cast, the per-pixel decision, the outline and the export are that pipeline's (raycore.py);
the body, the wings, the palette, the poses and the way in are new, and nothing of the Seraph is in it.

WHO IT IS
  A long plain robe, once white, dusted with ash, singed black at the hem; a rope belt; a cold blue cross on the front panel. A pale
  hood, bowed; in its shadow a dim face with the eyes closed. Over it a thin cold blue halo with a gap broken out of it. Two big
  RUINED wings, black-brown, half of the feathers gone, a few torn edges still ember red, hang folded behind it, the tips at the
  hem. The left hand lies on the heart; the right one holds a bishop's crook of pale wood with a small blue light in the bend.

HOW THE WINGS ARE MADE
  Bones (arm, hand) and feathers, every feather a narrow roof of its own along a curve, so that it has a lit and a dark side. A pose
  gives the bones and the way the feathers fall; the heap of the death is the same feathers laid over a dome. The left wing and the
  right one have lost different feathers.

WHAT KEEPS THE SMALL THINGS STEADY
  The hood is RIGID in idle, walk and attack: it keeps its orientation and follows the neck in whole pixels. The eyes are a stamp in
  its shadow, the halo and the light in the crook are stamps too; which side of the halo is broken belongs to the body, so the gap
  turns with it from view to view.

Output (./out, the game's contract): cell 80, alpha 0 or 255, anchor (40, 72); penitent_<dir>.png, _{idle,walk,attack,death,
walk_attack}.png (8 frames), penitent_corpse_<dir>.png, all eight dirs rendered for real.
out/enter/penitent_s_fall.png: 18 frames, cell 112, anchor (56, 104).

--big 1.5: the rare as the dungeon meets it since 2026-12-27, the same model rendered half again as large (cell 120, ground point (60, 112); the
way in cell 168, ground point (84, 160)), into out_big/. What is stamped or counted in whole pixels (eyes, halo, the light in the crook, thin
lines, steps of the breath and the bob) has its own larger version there: look for BIG.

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
UNIT = "penitent"
SC = float(arg("--big", 1))    # 1: the Penitent as it was approved; 1.5: the rare, half again as big
BIG = SC != 1
CELL = int(arg("--cell", 80 if not BIG else 8 * math.ceil(80 * SC / 8)))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out" if not BIG else "out_big")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death", "walk_attack"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BOT_ROW = CELL - 8
TOP_ROW = BOT_ROW + 1 - (50 if not BIG else round(50 * SC))      # the top of the hood and the hem in the s still (outline rows): 50 px (75)
U = 1.0 / 44.0                 # one sprite pixel in model units (the camera is fitted to it below)
C30 = math.cos(ELEV)


def pt(x, y, r):
    return np.array([x * U, y * U, r * U / C30])


def pts(a):
    return np.asarray(a, dtype=float) * (U, U, U / C30)


def ptube(secs, **kw):
    """tube() with sections in pixels: (rows, rx, ry[, cx, cy])."""
    return tube([(s[0] * U / C30,) + tuple(v * U for v in s[1:]) for s in secs], **kw)


# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "robe":   ("7d7468", "a89e90", "cfc6b8", "f4eee2", "f4eee2"),
    "panel":  ("a89e90", "cfc6b8", "f4eee2", "f4eee2", "f4eee2"),
    "crease": ("7d7468",) * 5,
    "ash":    ("4a413c", "7d7468", "7d7468", "a89e90", "a89e90"),
    "singe":  ("17110f", "2a211f", "2a211f", "4a3a36", "4a3a36"),
    "inside": ("2a211f",) * 5,
    "void":   ("120e12",) * 5,
    "face":   ("2b2226", "2b2226", "4b3d3e", "6d5a55", "6d5a55"),
    "rope":   ("5a4527", "8c6f42", "b89a66", "b89a66", "b89a66"),
    "wood":   ("7a6240", "a98f60", "d9c594", "f4eee2", "f4eee2"),
    "skin":   ("6d5a55", "a08a7e", "cdb7a6", "cdb7a6", "cdb7a6"),
    "cross":  ("5f78c8", "9db8ff", "9db8ff", "9db8ff", "9db8ff"),
    "fea":    ("2a211f", "3a2d2a", "4a3a36", "6e5850", "8c7468"),
    "feb":    ("17110f", "2a211f", "3a2d2a", "4a3a36", "6e5850"),
    "cov":    ("2a211f", "3a2d2a", "4a3a36", "6e5850", "8c7468"),
    "fline":  ("17110f",) * 5,
    "ember":  ("7a3420", "b4532a", "b4532a", "e08a44", "b4532a"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("robe", "robe", 1.0, -0.25, 0.28, 0.66, 1, True),
    ("sleeve", "robe", 1.0, -0.20, 0.30, 0.66, 1, True),
    ("mantle", "robe", 1.0, -0.20, 0.30, 0.70, 1, True),
    ("hood", "robe", 1.0, -0.15, 0.32, 0.70, 1, False),
    ("lip", "robe", 1.4, -0.60, 0.05, 0.45, 0, False),
    ("panel", "panel", 1.0, -0.10, 0.36, 9, 0, True),
    ("crease", "crease", 1.2, 0, 9, 9, 0, False),
    ("ash", "ash", 1.0, -0.30, 0.45, 0.70, 0, True),
    ("singe", "singe", 1.1, -0.30, 0.50, 0.72, 0, True),
    ("inside", "inside", 0.8, 0, 9, 9, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("face", "face", 0.9, -0.60, 0.42, 0.78, 0, False),
    ("rope", "rope", 1.5, -0.15, 0.45, 9, 0, False),
    ("wood", "wood", 1.3, -0.20, 0.25, 0.86, 0, False),
    ("skin", "skin", 1.5, -0.20, 0.35, 9, 0, False),
    ("cross", "cross", 1.6, -0.15, 9, 9, 0, False),
    ("fea", "fea", 1.0, -0.20, 0.30, 0.56, 1, False),
    ("feb", "feb", 1.0, -0.20, 0.30, 0.56, 1, False),
    ("cov", "cov", 1.0, -0.20, 0.30, 0.56, 1, False),
    ("fline", "fline", 1.15, 0, 9, 9, 0, False),
    ("ember", "ember", 1.7, -0.10 if not BIG else -0.50, 0.40, 0.75, 0, False),      # (larger, its two darker tones would take turns)
]
GROUPS = ["", "skirt", "torso", "mantle", "hood", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "foot_l", "foot_r", "belt", "tails",
          "crook", "wing_l", "wing_r"]
rig = Rig("0d0a0e", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_BLUE, C_HOT, C_LOW, C_DIM = rig.ci("9db8ff"), rig.ci("eef4ff"), rig.ci("5f78c8"), rig.ci("34427c")
C_EYE, C_VOID = rig.ci("cfc6b8"), rig.ci("120e12")

# ------------------------------------------------------------------- parts ----
WAIST_R = 26.0
Z_W = WAIST_R * U / C30
NECK = pt(0, 0.4, 37.0)
SHO = pt(6.4, 0.5, 35.4)
UA, FA = 8.8 * U, 9.2 * U
SK_NU, SK_NV = 168, 22
SK_TOP = 27.4


def noise(a):
    return 1.2 * np.sin(3 * a + 1.0) + 0.9 * np.sin(7 * a + 2.3) + 0.5 * np.sin(13 * a)


def hem_r(a):
    """The torn edge: rows above the ground."""
    return 0.5 + 2.0 * max(0.0, math.sin(6 * a + 0.4)) ** 5 + 2.8 * max(0.0, math.sin(5 * a + 2.0)) ** 9


def skirt_fn(u, v):
    a = 2 * math.pi * u
    r = SK_TOP - (SK_TOP - hem_r(a)) * v
    rx, ry = 5.6 + 5.0 * v ** 1.15, 4.8 + 4.0 * v ** 1.15
    fold = 1.0 + (0.004 + 0.048 * v) * math.cos(7 * a + 0.5) + 0.020 * v * math.cos(4 * a + 1.0)
    return tuple(pt(rx * fold * math.sin(a), -ry * fold * math.cos(a), r))


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
rig.part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center)
rig.part("torso", ptube([(25.0, 5.6, 4.8), (30.0, 6.0, 5.0), (34.0, 6.6, 4.9), (35.8, 5.4, 3.8, 0, 0.6), (36.8, 2.4, 1.8, 0, 1.2)], seg=28), "robe", group="torso")
rig.part("mantle", ptube([(31.2, 8.9, 6.9, 0, 0.3), (33.2, 8.6, 6.7, 0, 0.3), (35.2, 7.4, 5.9, 0, 0.3), (36.4, 5.0, 4.0, 0, 1.0), (37.0, 2.6, 2.0, 0, 1.6)],
                         seg=36, caps=(False, False)), "mantle", "inside", group="mantle", center=axis_center, caster=False)
rig.part("belt", ptube([(24.8, 5.7, 4.9), (25.4, 6.7, 5.8), (26.6, 6.7, 5.8), (27.2, 5.7, 4.9)], seg=28, sub=1, caps=(False, False)), "rope", group="belt", center=axis_center, caster=False)
KNOT = pt(4.6, -4.4, 25.6)
_ta = [tuple(KNOT + pt(0.5 * i / 8, -0.4 - 2.6 * i / 8, -13.5 * i / 8)) for i in range(9)]
_tb = [tuple(KNOT + pt(1.0 + 1.6 * i / 8, -0.2 - 1.7 * i / 8, -9.0 * i / 8)) for i in range(9)]
_tr = lambda t: (0.80 + 0.45 * math.exp(-((t - 0.86) / 0.10) ** 2)) * U
rig.part("tails", merge(sweep(_ta, _tr, seg=6, up=(0, 1, 0)), sweep(_tb, _tr, seg=6, up=(0, 1, 0)),
                        superellipsoid(2.6 * U, 2.4 * U, 2.6 * U, U=10, V=6, c=tuple(KNOT))), "rope", group="tails", caster=False, center=path_center(_ta, _tb))

# ---- the hood: soft, round, drooping a little at the back; an egg-shaped mouth
_HOOD = [(33.4, 8.2, 7.4, 0.2), (35.2, 7.7, 7.0, 0.0), (37.8, 7.3, 6.7, -0.2), (41.0, 7.6, 7.2, -0.4), (44.0, 7.3, 7.4, 0.0), (46.8, 6.1, 6.8, 1.0), (49.0, 4.4, 5.4, 2.4), (50.4, 2.5, 3.4, 4.0), (50.9, 0.8, 1.2, 5.2), (51.0, 0.02, 0.02, 5.4)]
OPEN_C, OPEN_H, OPEN_W = 42.8, 6.4, 5.8
HOOD_NU = 72


def open_w(r):
    t = (r - OPEN_C) / OPEN_H
    return OPEN_W * math.sqrt(1 - t * t) * (1.0 - 0.22 * t) if abs(t) < 1 else 0.0


_rows = catmull(_HOOD, 6)


def _hood_pt(row, a):
    r, rx, ry, cy = row
    return tuple(pt(rx * math.sin(a), cy - ry * math.cos(a) - 0.7 * max(math.cos(a), 0.0) ** 6, r))


def _hood_edge(row):
    w = open_w(row[0])
    return math.asin(min(w / max(row[1], 1e-6), 0.98)) if w > 0 else 0.0


_V, _F = [], []
for _j, _r in enumerate(_rows):
    _ae = _hood_edge(_r)
    for _i in range(HOOD_NU + 1):
        _V.append(_hood_pt(_r, _ae + (2 * math.pi - 2 * _ae) * _i / HOOD_NU))
    if _j:
        for _i in range(HOOD_NU):
            _a = (_j - 1) * (HOOD_NU + 1) + _i
            _F.append((_a, _a + 1, _a + HOOD_NU + 2, _a + HOOD_NU + 1))
rig.part("hood", (_V, _F), "hood", "void", group="hood",
         center=lambda p: (0.0, float(np.interp(p[2] * C30 / U, [r[0] for r in _HOOD], [r[3] for r in _HOOD])) * U, p[2]))
_op = [r for r in _rows if _hood_edge(r) > 0]
_edge = [_hood_pt(r, _hood_edge(r)) for r in _op]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.10 * U, p[2]) for p in _edge]
    _pp = [(0.0, _pp[0][1] - 0.2 * U, _pp[0][2] - 0.4 * U)] + _pp + [(0.0, _pp[-1][1] - 0.2 * U, _pp[-1][2] + 0.4 * U)]
    rig.part(_nm, sweep(_pp, 0.55 * U, seg=6, up=(0, 1, 0)), "lip", group="hood", caster=False, center=path_center(_pp))
rig.part("dark", superellipsoid(12.8 * U, 11.8 * U, 20.0 * U, U=16, V=10, c=tuple(pt(0, 0.8, 41.4))), "void", group="hood", caster=False)
rig.part("face", superellipsoid(8.0 * U, 9.0 * U, 11.6 * U, U=18, V=12, c=tuple(pt(0, -1.1, 40.8))), "face", group="hood", caster=False)
HOOD_PARTS = ("hood", "lip_l", "lip_r", "dark", "face")
EYE = pt(2.3, -5.4, 42.0)

# ---- the arms
_FS = [(-1.4, 1.5, 1.5, 0, 0), (-0.3, 2.3, 2.4, 0, 0), (2.8, 2.6, 3.1, 0, -0.7), (6.0, 2.9, 4.0, 0, -1.7), (9.2, 3.3, 5.0, 0, -2.8)]
_FSU = [tuple(v * U for v in s) for s in _FS]
for _s in "rl":
    rig.part(f"arm_{_s}", tube([(1.2 * U, 1.6 * U, 1.7 * U), (-0.4 * U, 2.7 * U, 2.8 * U), (-0.5 * UA, 2.7 * U, 2.8 * U), (-UA, 2.4 * U, 2.5 * U), (-UA - 1.2 * U, 1.4 * U, 1.5 * U)], seg=20),
             "sleeve", "crease", group=f"arm_{_s}", center=axis_center, caster=False)
    _p = rig.part(f"fore_{_s}", tube(_FSU, seg=28, sub=3, caps=(True, False)), "sleeve", "crease", group=f"fore_{_s}", caster=False,
                  center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _FSU], [r[4] for r in _FSU])), p[2]))
    _p["V"][:, 2] += 0.30 * np.minimum(_p["V"][:, 1], 0.0) * np.clip(_p["V"][:, 2] / (9.0 * U), 0, 1)
rig.part("hand_r", superellipsoid(3.6 * U, 3.6 * U, 3.8 * U, 0.8, 0.8, U=12, V=8, c=(0, 0, 0.8 * U)), "skin", group="hand_r", caster=False)
_FING = [((-1.1, 0, 2.2), (-1.3, -0.2, 4.6)), ((0.0, 0, 2.4), (0.0, -0.2, 5.2)), ((1.1, 0, 2.2), (1.3, -0.2, 4.7)), ((-1.2, -0.3, 0.6), (-2.6, -0.8, 2.6))]
_fg = [superellipsoid(3.2 * U, 2.0 * U, 3.6 * U, 0.8, 0.8, U=10, V=6, c=(0, 0, 1.2 * U))]
_fs = [((0, 0, 0), (0, 0, 2.4 * U))]
for _a, _b in _FING:
    _a, _b = tuple(np.array(_a) * U), tuple(np.array(_b) * U)
    _fg.append(sweep([_a, _b], 0.72 * U, seg=6, up=(1, 0, 0)))
    _fs.append((_a, _b))
rig.part("hand_l", merge(*_fg), "skin", group="hand_l", caster=False, center=seg_center(*_fs))
_foot = superellipsoid(3.4 * U, 7.4 * U, 2.6 * U, 0.8, 0.9, U=12, V=6, c=(0.0, -1.4 * U, 1.3 * U))
rig.part("foot_l", _foot, "skin", group="foot_l", caster=False)
rig.part("foot_r", _foot, "skin", group="foot_r", caster=False)

# ---- the crook: origin at its foot, +Z up the shaft, the bend curls towards +X
CK_L, CK_R = 58.0, 4.3
_shaft = [(0.0, 0.0, CK_L * U * i / 10) for i in range(11)]
_bend = [((CK_R - (CK_R - 0.75 * max(0.0, (100 - th) / 180.0)) * -math.cos(math.radians(th)) * -1.0 if False else CK_R + (CK_R - 0.9 * max(0.0, (90 - th) / 160.0)) * math.cos(math.radians(th))) * U, 0.0,
          (CK_L + (CK_R - 0.9 * max(0.0, (90 - th) / 160.0)) * math.sin(math.radians(th))) * U) for th in range(180, -86, -15)]
_ckp = _shaft[:-1] + _bend
rig.part("crook", sweep(_ckp, lambda t: (0.98 if t > 0.03 else 0.8) * U, seg=8, up=(0, 1, 0)), "wood", group="crook", caster=False, center=path_center(_ckp))
rig.part("ferrule", tube([(CK_L * U - 3.4 * U, 0.8 * U, 0.8 * U), (CK_L * U - 2.6 * U, 1.75 * U, 1.75 * U), (CK_L * U - 1.4 * U, 1.75 * U, 1.75 * U), (CK_L * U - 0.6 * U, 0.8 * U, 0.8 * U)], seg=10, sub=1),
         "rope", group="crook", caster=False, center=axis_center)
CK_ORB = np.array([CK_R * U, 0.0, (CK_L + 0.2) * U])

# ---- the wings. A feather = (kind, place on the bone 0..1, length, width, layer, share that is left of it); lengths in real pixels
SEC = [(0.10, 24.0), (0.30, 26.0), (0.50, 30.0), (0.70, 34.0), (0.90, 38.0)]
PRI = [(0.02, 44.0), (0.22, 48.0), (0.42, 48.0), (0.62, 46.0), (0.82, 43.0), (1.00, 37.0)]
HAVE = {"l": dict(sec=(0, 2, 4), pri=(0, 1, 3, 5), stub={("sec", 2): 0.74, ("pri", 1): 0.70}),      # what the fall and the fire have left
        "r": dict(sec=(1, 2, 4), pri=(1, 2, 4, 5), stub={("sec", 1): 0.62, ("pri", 4): 0.66})}
EMBER = {"l": {("sec", 2), ("pri", 1), ("pri", 5)}, "r": {("sec", 1), ("pri", 4), ("pri", 2)}}
F_NT = 10
FE = {}
_feF = []
for _j in range(F_NT):
    for _i in range(2):
        _a = _j * 3 + _i
        _feF.append((_a, _a + 1, _a + 4, _a + 3))


def prof(t):
    return np.interp(t, [0, 0.10, 0.30, 0.62, 0.80, 0.90, 1.0], [0.50, 0.80, 1.0, 1.0, 0.82, 0.58, 0.14])


def build_wing(side):
    fl = []
    h = HAVE[side]
    for i in h["sec"]:
        p, L = SEC[i]
        k = h["stub"].get(("sec", i), 1.0)
        fl.append(dict(kind="sec", i=i, p=p, L=L * k, w=2.75, ly=-0.5 - 0.30 * i, stub=k < 1, key=("sec", i)))
    for i in h["pri"]:
        p, L = PRI[i]
        k = h["stub"].get(("pri", i), 1.0)
        fl.append(dict(kind="pri", i=i, p=p, L=L * k, w=2.75, ly=-2.2 - 0.32 * i, stub=k < 1, key=("pri", i)))
    for face in (1, -1):       # a row of short feathers over the roots, on either face of the wing
        for i, (bone, p) in enumerate((("sec", 0.12), ("sec", 0.40), ("sec", 0.68), ("sec", 0.96), ("pri", 0.34), ("pri", 0.72), ("pri", 1.0))):
            if (side, i) in (("l", 2), ("r", 4)):
                continue
            fl.append(dict(kind=bone, i=20 + i, p=p, L=12.5 - 0.5 * i + 1.6 * (i % 2), w=2.9, ly=1.3 * face - (0.0 if face > 0 else 1.6), stub=False, key=("cov", i, face), cov=True))
    V, F, Rr = [], [], []
    for n, f in enumerate(fl):
        off = len(V)
        for j in range(F_NT + 1):
            t = j / F_NT
            for i in range(3):
                V.append((i - 1.0, 0.0, -t))
                Rr.append((i - 1.0, t, n))
        F += [tuple(k + off for k in q) for q in _feF]
        w = np.array([prof(j / F_NT) for j in range(F_NT + 1)])
        rag = np.array([[0.34 * hash1(n * 37 + j * 5 + s + (500 if side == "r" else 0)) if 3 < j else 0.0 for s in (0, 1)] for j in range(F_NT + 1)])
        if f["stub"]:          # burnt off: a blunt torn end
            w = np.interp(np.linspace(0, 1, F_NT + 1), [0, 0.12, 0.4, 0.85, 1.0], [0.5, 0.8, 1.0, 0.9, 0.30])
        f["wl"], f["wr"] = f["w"] * w * (1 - rag[:, 0]) * U, f["w"] * w * (1 - rag[:, 1]) * U
    FE[side] = fl
    p = rig.part(f"wing_{side}", (V, F), "fea", group=f"wing_{side}", smooth=False, caster=False, center="keep", rest=Rr)
    nb = 11
    rig.part(f"bone_{side}", loft([[(math.cos(2 * math.pi * k / 8), math.sin(2 * math.pi * k / 8), j) for k in range(8)] for j in range(nb)]), "cov", group=f"wing_{side}",
             smooth=True, caster=False, center=axis_center, rest=[(9.0, j / nb, 0) for j in range(nb) for _ in range(8)] + [(9.0, 0, 0), (9.0, 1, 0)])
    return p


for _s in "lr":
    build_wing(_s)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

WINGS = ["wing_l", "wing_r"]
rig.set_gap("torso", ["skirt", "mantle", "belt", "tails"], 9.0, both=True)
rig.set_gap("skirt", ["belt", "tails"], 9.0, both=True)
rig.set_gap("belt", "tails", 9.0, both=True)
rig.set_gap(["arm_r", "arm_l"], ["mantle", "torso"], 9.0, both=True)
rig.set_gap("arm_r", "fore_r", 9.0, both=True)
rig.set_gap("arm_l", "fore_l", 9.0, both=True)
rig.set_gap(["torso", "skirt", "mantle", "arm_r", "arm_l", "fore_r", "fore_l"], "hood", 0.012)
rig.set_gap(["skirt", "arm_r", "arm_l", "belt", "tails"], "mantle", 0.012)
rig.set_gap(["torso", "skirt", "mantle", "belt", "tails"], ["fore_l", "fore_r", "arm_l", "arm_r"], 0.018)
rig.set_gap(["torso", "skirt", "mantle", "hood", "arm_l", "arm_r", "fore_l", "fore_r", "belt"], ["hand_l", "hand_r"], 0.010)
rig.set_gap("skirt", ["foot_l", "foot_r"], 0.012)
rig.set_gap(["skirt", "torso", "mantle", "hood", "arm_l", "arm_r", "fore_l", "fore_r", "belt", "tails", "foot_l", "foot_r"], WINGS, 0.010)
rig.set_gap(WINGS, ["skirt", "torso", "mantle", "hood", "arm_l", "arm_r", "fore_l", "fore_r", "belt", "tails", "hand_l", "hand_r"], 0.012)
rig.set_gap(["skirt", "torso", "mantle", "hood", "arm_l", "arm_r", "fore_l", "fore_r", "belt", "tails"], "crook", 0.012)
rig.set_gap(WINGS, "crook", 0.012)
rig.set_gap("crook", ["hand_r"], 9.0, both=True)
rig.set_gap("wing_l", "wing_r", 0.03, both=True)

LW = 1.0 if not BIG else 1.08 / SC      # a line of one pixel stays one
FOLDS = [(math.radians(d), t) for d, t in ((38, 13.0), (72, 18.0), (108, 11.0), (143, 17.0), (180, 12.0), (212, 19.0), (248, 12.0), (284, 17.0), (321, 11.0))]

if BIG:                        # room for the small ones between them
    FOLDS += [(math.radians(d), t) for d, t in ((55, 8.5), (90, 7.5), (126, 9.5), (162, 7.5), (196, 9.0), (230, 8.0), (266, 9.5), (302, 8.0))]


def panel_w(r):
    return 3.4 + 0.045 * np.clip(27.0 - r, 0, 30)


FL = 0.62 if not BIG else 0.73  # where a feather's dark edge begins


def decals(pidx, rest, reg, backf):
    """The front panel and its cross, the folds, the ash and the singed hem; the feathers' edges."""
    reg = reg.copy()
    x, y, r = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] * C30 / U
    sk = (pidx == PN["skirt"]) & ~backf
    to = pidx == PN["torso"]
    front = (sk | to) & (reg == RI["robe"]) & (y < 0)
    pw = panel_w(r)
    reg[front & (np.abs(x) < pw)] = RI["panel"]
    reg[front & (np.abs(x) >= pw) & (np.abs(x) < pw + 0.95 * LW) & (r < 24)] = RI["crease"]
    a = np.arctan2(x / 10.6, -y / 8.8)
    for a0, top in FOLDS:
        da = np.abs((a - a0 - 0.08 * np.sin(0.35 * r) + math.pi) % (2 * math.pi) - math.pi)
        reg[sk & (reg == RI["robe"]) & (r < top) & (da < 0.070 * LW)] = RI["crease"]
    n = noise(a)
    reg[sk & (r < 6.2 + 1.1 * n)] = RI["ash"]
    reg[sk & (r < 3.7 + 0.9 * n)] = RI["singe"]
    cross = front & (((np.abs(x) < 1.05) & (r > 8.4) & (r < 20.6)) | ((np.abs(r - 16.4) < 1.10) & (np.abs(x) < 3.05)))
    reg[cross] = RI["cross"]
    hd = (pidx == PN["hood"]) & (reg == RI["hood"])           # the seam down the back of the hood
    reg[hd & (y > 1.0) & (np.abs(x) < 0.55 * LW) & (r > 38.5)] = RI["crease"]
    ma = (pidx == PN["mantle"]) & (reg == RI["mantle"])
    reg[ma & (y > 0) & (np.abs(x) < 0.5 * LW)] = RI["crease"]
    for side in "lr":
        w = pidx == PN[f"wing_{side}"]
        if not w.any():
            continue
        s, t, k = rest[w, 0], rest[w, 1], np.rint(rest[w, 2]).astype(int)
        fl = FE[side]
        cov = np.array([bool(f.get("cov")) for f in fl])[k]
        stub = np.array([f["stub"] for f in fl])[k]
        emb = np.array([f["key"] in EMBER[side] for f in fl])[k]
        q = np.where(cov, RI["cov"], np.where(k % 2 == 0, RI["fea"], RI["feb"]))
        so = s * (1.0 if side == "l" else -1.0)             # + = the feather's outer edge. The outer ones lie in front, so seen from the front the
        fr = backf[w]                                      # inner edges are on top, from behind the outer ones: only those carry the line to the neighbour
        q[np.where(fr, so < -FL, so > FL) & (t > 0.04) & (t < 0.97)] = RI["fline"]
        q[cov & (t > 0.88)] = RI["fline"]
        q[emb & stub & (t > 0.86)] = RI["ember"]
        q[emb & ~stub & (so * np.where(fr, 1, -1) > 0.10) & (t > 0.62) & (t < 0.86)] = RI["ember"]
        reg[w] = q
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0, CELL)
VIEW_YAW = {0: 0.0, 45: -14.0, 90: -34.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 34.0, 315: 14.0}      # the hood turns a little to the picture, so its mouth shows
BOW = 10.0
CK0 = dict(p=(-12.2, -9.4, 0.0), ax=(0.020, 0.030, 1.0), g=29.5)
CK_TW = 180.0                  # the bend curls out to its right
LH0 = ("b", (1.2, -7.0, 29.6))
W_REST = dict(A=(11.0, 5.4, 12.0), H=(6.6, 1.8, -8.8), din=(0.12, 0.12, -1.0), dwr=(0.01, 0.13, -1.0), dtip=(0.10, 0.10, -1.0), n=(-0.45, 0.89, 0.0), k=1.0, w=1.0)


def cfg(base=None, **kw):
    c = dict(W_REST if base is None else base)
    c.update(kw)
    return c


def mix(a, b, t):
    """Between two wing poses."""
    return {k: (np.asarray(a[k], dtype=float) * (1 - t) + np.asarray(b[k], dtype=float) * t) for k in a}


W_LIFT = cfg(A=(12.6, 4.4, 13.0), H=(8.0, 1.6, -6.4), din=(0.34, 0.14, -1.0), dwr=(0.36, 0.16, -1.0), dtip=(0.34, 0.12, -1.0))
W_SAG = cfg(A=(10.6, 5.2, 8.4), H=(5.0, 1.8, -10.0))
W_WRAP = cfg(A=(9.5, -1.5, 7.5), H=(1.0, -5.5, -7.0), din=(0.10, 0.10, -1.0), dwr=(0.02, -0.20, -1.0), dtip=(-0.20, -0.28, -1.0), n=(0.85, -0.2, 0.0))
W_UP = cfg(A=(8.5, 2.0, 11.0), H=(5.5, 0.5, 9.5), din=(0.62, 0.1, 0.8), dwr=(0.36, 0.0, 1.0), dtip=(0.12, -0.05, 1.0), n=(-0.2, 1.0, -0.2), k=0.86)
W_FLOOR = cfg(A=(10.5, 3.0, 0.0), H=(9.0, -3.0, -8.0), din=(0.30, 1.0, -0.20), dwr=(0.80, 0.80, -0.14), dtip=(1.0, 0.02, -0.12), n=(0.0, -0.25, 1.0), k=0.78, w=1.9)
W_HALF = cfg(A=(12.6, 5.0, 10.0), H=(8.6, 1.6, -6.6), din=(0.38, 0.20, -1.0), dwr=(0.50, 0.22, -1.0), dtip=(0.62, 0.16, -1.0), k=0.80, w=1.25)


def wp(n):
    """n whole pixels of the picture, in the model's rows."""
    return n / (cam.s * U)


def base_pose():
    return dict(off=(0.0, 0.0), b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0, rigid=True, h=(0.0, BOW, 0.0), ck=dict(CK0), rh=("ck",), lh=LH0, hands=1.0,
                sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.05, 0.0), lift=0.0, kneel=0.0, crush=1.0, thin=1.0,
                feet=((2.9, -5.4, 0.0, 10.0), (-2.9, -5.4, 0.0, -10.0)), wl=W_REST, wr=W_REST, heap=0.0, heap_h=20.0, G=None,
                halo=2, run=0, halo_d=(0, 0), light=1, ground=0, tw=0.0)


A_LIGHT = [1, 1, 2, 4, 5, 3, 1, 1]
A_CK = [None, dict(p=(-12.0, -9.0, 0.6), ax=(0.02, 0.06, 1.0), g=30.0), dict(p=(-11.6, -9.0, 4.0), ax=(0.02, 0.02, 1.0), g=30.0), dict(p=(-11.8, -8.0, 7.6), ax=(-0.02, -0.07, 1.0), g=30.0),
        dict(p=(-11.8, -8.0, 7.6), ax=(-0.02, -0.07, 1.0), g=30.0), dict(p=(-11.9, -8.4, 5.6), ax=(-0.01, -0.04, 1.0), g=30.0), dict(p=(-12.0, -9.0, 2.2), ax=(0.01, 0.01, 1.0), g=29.8), None]
A_LH = [None, (1.2, -7.0, 29.4), (2.6, -7.6, 29.6), (7.6, -9.4, 31.6), (8.0, -9.2, 31.8), (6.4, -8.8, 30.8), (3.0, -7.8, 29.8), None]
A_W = [0, -0.15, 0.25, 1.0, 1.0, 0.65, 0.25, 0]


def channels(anim, f, deg=0):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 0, 1, 1, 1, 1, 0][f] if not BIG else wp([0, 0, 1, 2, 2, 2, 1, 0][f])
        C.update(b=(0, 0, up), run=f, light=[1, 1, 1, 1, 0, 0, 1, 1][f], sway=(0.35 * math.sin(ph - 0.8), 0.2 * math.sin(ph - 1.6)), flut=(0.14, ph))
        t = 0.10 * math.sin(ph - 1.0)
        w = cfg(A=(11.0 + 3 * t, 5.4, 12.0 - 5 * t), dtip=(0.10 + 0.18 * t, 0.10 + 0.3 * t, -1.0), dwr=(0.01 + 0.2 * t, 0.13 + 0.3 * t, -1.0))
        C.update(wl=w, wr=w)
    elif anim == "walk":
        bob = [0, -1, -1, 0, 0, -1, -1, 0][f] if not BIG else wp([0, -1, -1, 0, 0, -1, -1, 0][f])
        # the crook goes with the left foot: set down ahead, it stays on its spot of floor while the body passes it, then swings on
        q = (f / FRAMES + 0.06) % 1.0
        if q < 0.62:
            cy, cr = -12.8 + 8.0 * q / 0.62, 0.0
        else:
            t = (q - 0.62) / 0.38
            cy, cr = -4.8 - 8.0 * ease(t), 2.4 * math.sin(math.pi * t)
        lean = (cy + 9.0) / 58.0
        C.update(b=(0, -0.4, bob), pitch=5.0, run=f, ck=dict(p=(-12.0, cy, cr), ax=(0.02, 0.05 - 0.9 * lean, 1.0), g=29.5 - 0.6 * bob),
                 sway=(-0.7 * math.sin(ph - 0.7), 1.3 + 0.4 * math.cos(2 * ph - 0.6)), knee=(1.7 * max(0.0, math.cos(ph - 0.5)), 1.7 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.35, 2 * ph), lift=0.4 + 0.4 * math.cos(2 * ph - 1.0),
                 feet=((2.9, -2.6 * c - 3.8, 1.1 * max(0.0, -s), 8.0), (-2.9, 2.6 * c - 3.8, 1.1 * max(0.0, s), -8.0)))
        t = math.sin(ph - 0.9)
        for k, sg in (("wl", 1), ("wr", -1)):
            C[k] = cfg(A=(10.6, 6.0, 11.4 + 0.6 * sg * t), H=(6.2, 2.8, -8.8), din=(0.12, 0.20, -1.0), dwr=(0.01 + 0.02 * sg * t, 0.26 + 0.03 * t, -1.0), dtip=(0.09 + 0.03 * sg * t, 0.27 + 0.04 * t, -1.0))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0, deg)
        w = mix(W_REST, W_LIFT, A_W[i])
        C.update(b=(0, 0, [0, -1, -1, 0, 0, 0, 0, 0][i] if not BIG else wp([0, -2, -1, 0, 0, 0, 0, 0][i])), pitch=[0, 4, 1, -4, -4, -2, 0, 0][i], ck=dict(A_CK[i]), lh=("b", A_LH[i]), wl=w, wr=w, light=A_LIGHT[i], run=i,
                 flare=[0, 0, 0, 0.05, 0.05, 0.02, 0, 0][i], flut=(0.14 + 0.25 * A_W[i], ph))
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "fall":
        return fall_in(int(f))
    return C


def lying(deg):
    """Where the crook comes to rest, in the PICTURE's axes: across the front of the heap, the bend on the side of its right hand."""
    sg = {0: -1, 45: -1, 90: 1, 135: 1, 180: 1, 225: 1, 270: -1, 315: -1}[deg]
    return dict(p=(-24.0 * sg + 3.0 * sg, -21.0, 0.9), ax=(0.93 * sg, 0.36, 0.0), g=30.0, world=True)


def death(i, deg):
    """1 struck: it sways back, the halo gutters; 2 the knees go, the crook slips away; 3 it kneels with folded hands, the halo is out; 4 it bows, the wings
    come round; 5 they close over it; 6 = 7 a heap of black feathers, the crook beside it."""
    C = base_pose()
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    L = lying(deg)
    fold = ("b", (0.3, -7.4, 31.0))
    if i == 1:
        w = mix(W_REST, W_LIFT, 0.7)
        C.update(b=(0, 0.6, 0), pitch=-7, halo=1, light=0, wl=w, wr=w, lh=("b", (4.6, -7.6, 32.0)), ck=dict(p=(-12.6, -6.4, 0.0), ax=(-0.06, 0.04, 1.0), g=29.5), sway=(0, -0.5))
    elif i == 2:
        C.update(b=(0, 0.4, -6), pitch=8, kneel=0.5, halo=1, light=0, wl=W_SAG, wr=W_SAG, lh=("b", (1.4, -7.4, 30.0)), rh=("b", (-6.4, -8.4, 29.0)),
                 ck=dict(p=(-13.0, -8.0, 0.0), ax=(-0.34, -0.10, 1.0), g=29.5, fall=0.12))
    elif i == 3:
        C.update(b=(0, 1.0, -12), pitch=14, kneel=1.0, halo=0, light=-1, wl=W_SAG, wr=W_SAG, lh=fold, rh=("b", (-0.3, -7.4, 31.0)), ck=dict(p=(-14.0, -10.0, 0.6), ax=(-0.9, -0.3, 0.75), g=30, fall=0.62))
    elif i == 4:
        C.update(rigid=False, b=(0, 1.6, -13), pitch=30, h=(0, 26, 0), kneel=1.0, halo=0, light=-1, wl=W_SAG, wr=W_SAG, heap=0.42, heap_h=37.0, lh=fold, rh=("b", (-0.3, -7.4, 31.0)), ck=dict(L))
    elif i == 5:
        C.update(rigid=False, b=(0, 2.0, -14), pitch=24, h=(0, 20, 0), kneel=1.0, halo=0, light=-1, wl=W_SAG, wr=W_SAG, heap=0.88, heap_h=26.0, crush=0.42, thin=0.76, flare=0.10, lh=fold, rh=("b", (-0.3, -7.4, 31.0)), ck=dict(L))
    else:
        C.update(rigid=False, b=(0, 2.0, -15), pitch=24, h=(0, 20, 0), kneel=1.0, halo=0, light=-1, wl=W_SAG, wr=W_SAG, heap=1.0, heap_h=17.0, crush=0.26, thin=0.72, flare=0.22, lh=fold, rh=("b", (-0.3, -7.4, 31.0)), ck=dict(L))
    return C


# ---- the way in: it falls out of the sky, head down and backwards; turns over; comes down on both knees; gropes for the crook; gets up on it
FN = 18


def basis(up, face):
    """A rotation that takes the body's up and its face to these directions."""
    z = unitv(up)
    y = -np.array(face, dtype=float)
    y = unitv(y - z * float(y @ z))
    return np.stack([np.cross(y, z), y, z], 1)


def fall_in(i):
    C = base_pose()
    if i >= FN - 1:
        return channels("idle", 0)
    C.update(halo=0, light=0, rigid=False)
    lay = dict(p=(9.0, -13.5, 0.9), ax=(-1.0, 0.16, 0.02), g=21.0)
    if i in (0, 1):
        a = i * 1.0
        up, face = ((0.52, 0.02, -0.80), (0.44, 0.06, -0.86))[i], ((0.30, -0.95, 0.10), (0.42, -0.90, 0.10))[i]
        wl = cfg(A=((-8.0, 4.0, 8.0), (-9.0, 4.0, 6.0))[i], H=((-3.0, 1.0, 9.0), (-6.0, 1.0, 8.0))[i], din=((0.10, 0.1, 1.0), (-0.10, 0.1, 1.0))[i], dwr=((-0.25, 0.0, 1.0), (-0.38, 0.0, 1.0))[i],
                 dtip=((-0.50, 0.0, 1.0), (-0.70, 0.0, 1.0))[i], n=(0.1, -1.0, 0.1), k=0.92)
        wr = cfg(A=((-9.0, 3.0, 8.0), (-9.0, 3.0, 9.0))[i], H=((-6.0, 1.0, 8.0), (-4.0, 1.0, 9.0))[i], din=((-0.05, 0.1, 1.0), (0.05, 0.1, 1.0))[i], dwr=((-0.40, 0.0, 1.0), (-0.24, 0.0, 1.0))[i],
                 dtip=((-0.66, 0.0, 1.0), (-0.46, 0.0, 1.0))[i], n=(0.1, -1.0, 0.1), k=0.92)
        C.update(G=(basis(up, face), (-3.0 - 1.0 * a, 0.0, 35.0)), h=(0, -14 + 8 * a, 10 - 14 * a), wl=wl, wr=wr, flut=(1.6, 1.2 + 2.6 * a), flare=-0.10, lift=0.0, sway=(1.8 - 3.4 * a, 1.0),
                 rh=("ck",), lh=("w", ((-6.0, -9.0, 25.0), (-8.0, -9.0, 27.0))[i]), feet=((2.4, 0.6, -1.5, 10.0), (-2.4, -1.0, 0.5, -10.0)),
                 ck=dict(p=((21.0, -9.0, 4.0), (19.0, -9.0, 5.0))[i], ax=((0.16, 0.05, 1.0), (0.24, 0.05, 1.0))[i], g=31.0), footang=-60.0)
    elif i == 2:
        C.update(G=(basis((-0.10, 0.06, 1.0), (0.12, -1.0, 0.0)), (0.0, 0.0, 36.0)), h=(0, 24, 4), wl=W_UP, wr=cfg(W_UP, A=(9.5, 2.0, 10.0), H=(6.5, 0.5, 9.0)), flut=(0.9, 0.6), flare=0.16, lift=2.0,
                 rh=("ck",), lh=("w", (15.0, -5.0, 46.0)), ck=dict(p=(-21.0, -7.0, 14.0), ax=(0.22, 0.0, 1.0), g=27.0), feet=((2.8, -2.0, 0.0, 10.0), (-2.6, -3.0, 1.5, -10.0)), footang=-50.0)
    else:
        # kneeling: (forward/back offset, drop, torso pitch, hood pitch, kneel, wings on the floor 1 .. gathered 0)
        off, dr, pi, hp, kn, wf = {3: (9, -14, 60, 24, 1, 1.0), 4: (9, -16, 66, 28, 1, 1.0), 5: (9, -15, 63, 26, 1, 1.0), 6: (9, -16, 65, 27, 1, 1.0), 7: (8.5, -15, 60, 20, 1, 1.0), 8: (8, -14, 54, 20, 1, 0.97),
                                    9: (7, -13, 44, 20, 1, 0.56), 10: (6, -12, 36, 2, 1, 0.50), 11: (4.5, -10, 32, 4, 0.8, 0.44), 12: (3.4, -7, 28, 8, 0.55, 0.36), 13: (2.2, -4, 22, 9, 0.3, 0.26),
                                    14: (1.0, -1, 16, 10, 0.0, 0.14), 15: (0.4, 0, 8, 12, 0.0, 0.06), 16: (0, 0, 3, 13, 0.0, 0.0)}[i]
        w = mix(W_HALF, W_FLOOR, 2 * wf - 1) if wf > 0.5 else mix(W_REST, W_HALF, 2 * wf)
        if i == 3:             # they come crashing down
            w = mix(W_FLOOR, W_UP, 0.22)
        if i == 4:
            w = cfg(W_FLOOR, A=(11.0, 3.0, -2.0), H=(9.4, -3.0, -7.0))
        if i == 6:
            w = cfg(W_FLOOR, A=(10.8, 3.0, -1.2), H=(9.2, -3.0, -7.4))
        C.update(off=(0, off), b=(0, 0, dr), pitch=pi, h=(0, hp, 0), kneel=kn, wl=w, wr=w, flut=(0.14, i), flare=0.06 * kn, light=[0, 0, 0, 0, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 1, 1, 1][i],
                 lh=("w", (8.0, -9.5, 1.6)), rh=("w", (-8.0, -9.5, 1.6)), ck=lay, tw=0.0)
        if i == 3:
            C.update(ck=dict(p=(4.0, -13.5, 1.0), ax=(-0.80, 0.16, 0.50), g=21.0), flare=0.12)
        if i == 7:
            C.update(rh=("w", (-13.0, -12.5, 2.4)), h=(-16, hp, 0))
        if i == 8:
            C.update(rh=("ck",), h=(-10, hp, 0), ck=dict(lay))
        if i == 9:
            C.update(rh=("ck",), ck=dict(p=(-12.6, -9.0, 0.0), ax=(-0.16, 0.12, 1.0), g=24.0), lh=("w", (7.0, -9.0, 5.0)))
        if i == 10:
            C.update(rh=("ck",), ck=dict(p=(-12.4, -8.4, 0.0), ax=(-0.02, 0.05, 1.0), g=27.0), lh=("w", (6.5, -8.0, 9.0)))
        if i in (11, 12, 13):
            k = i - 11
            C.update(rh=("ck",), ck=dict(p=(-12.3, -7.8 + 0.4 * k, 0.0), ax=((0.05, 0.02, 0.04)[k], 0.05, 1.0), g=30.0 + k), lh=("b", (5.0 - k, -8.0, 27.0)), roll=(3, -3, 2)[k],
                     feet=((2.9, -7.5 + 0.8 * k, 0.0, 10.0), (-2.9, -3.0 - 0.8 * k, 0.0, -10.0)), knee=(2.4 - 0.7 * k, 0.0))
        if i == 14:
            C.update(rh=("ck",), ck=dict(CK0, g=31.0), lh=("b", (2.6, -7.6, 28.6)))
        if i == 15:
            C.update(rh=("ck",), ck=dict(CK0), lh=("b", (1.6, -7.2, 29.2)), halo=1)
        if i == 16:
            C.update(rh=("ck",), ck=dict(CK0), halo=2, rigid=True, run=7)
    return C


# ---- THE WALKING CAST (walk_attack): from the belt up it IS the attack, frame for frame; under it the walk's skirt and feet, a shorter
# step. The body rides a bob in whole pixels: the frame is cast with the body where the attack has it and the ground raised by the bob;
# the finished picture is then moved down by it, so the upper body comes out as the attack's own pixels, a row lower.
WA_UP = [0, 1, 0, 0, 0, 1, 0, 0] if not BIG else [0, 1, 1, 0, 0, 1, 1, 0]


def walk_under(C, f):
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    g = WA_UP[f] if not BIG else wp(WA_UP[f])
    C.update(ground=WA_UP[f], feet=((2.9, -5.0 - 1.8 * c, g + 1.0 * max(0.0, -s), 10.0), (-2.9, -5.0 + 1.8 * c, g + 1.0 * max(0.0, s), -10.0)),
             sway=(C["sway"][0] - 0.7 * math.sin(ph - 0.7), C["sway"][1] + 0.3 + 0.4 * math.cos(2 * ph - 0.6)),
             knee=(1.5 * max(0.0, math.cos(ph - 0.5)), 1.5 * max(0.0, -math.cos(ph - 0.5))), flut=(max(C["flut"][0], 0.35), C["flut"][1]), lift=0.12 * (1 + math.cos(2 * ph - 1.0)))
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


# A small turn of both wings that belongs to the view (the family turns its heads a little towards the picture, and the Herald its wings): from
# the side they lie further back, so that one is seen whole; in the diagonals from behind the near one stands off the robe.
FAR_SWEEP = {(45, "l"): -30.0, (315, "r"): -30.0}      # seen three quarters from the front the far wing would be a black sliver beside the body: it comes forward
VIEW_SWEEP = {0: 0.0, 45: -4.0, 90: 16.0, 135: -14.0, 180: 0.0, 225: -14.0, 270: 16.0, 315: -4.0}


def wing_verts(side, C, root, deg=0):
    """-> (feather vertices, bone vertices) of one wing in the root's space; the pose's vectors are the root's own, not the torso's."""
    c = C["w" + side]
    m = np.array([1.0 if side == "l" else -1.0, 1.0, 1.0])
    Rs = rot("z", FAR_SWEEP.get((deg, side), VIEW_SWEEP[deg]) * (1 - C["heap"]) * (1 if side == "l" else -1))
    v3 = lambda k: Rs @ (np.asarray(c[k], dtype=float) * m)
    A, Hn = v3("A") * U, v3("H") * U
    n = unitv(v3("n"))
    W0, H0 = root + A, root + A + Hn
    fl = FE[side]
    out = np.zeros((len(fl) * (F_NT + 1) * 3, 3))
    ts = np.linspace(0, 1, F_NT + 1)[:, None]
    q = C["heap"]
    nf = len(fl)
    gz = pt(0, 0, 0.5)[2]
    for k, f in enumerate(fl):
        p, L = f["p"], f["L"] * U * float(c["k"])
        if f["kind"] == "sec":
            B, D = root + A * p, unitv(v3("din") * (1 - p) + v3("dwr") * p)
        else:
            B, D = W0 + Hn * p, unitv(v3("dwr") * (1 - p) + v3("dtip") * p)
        B = B + n * f["ly"] * 0.55 * U
        M, E, Nn = B + D * L * 0.5 + n * 0.9 * U, B + D * L, n
        wk = float(c["w"])
        if q > 0:              # the feathers laid over a dome
            u = (k + 0.5) / nf
            cov = bool(f.get("cov"))
            j = [g for g in range(nf) if bool(fl[g].get("cov")) == cov].index(k)
            cnt = sum(1 for g in fl if bool(g.get("cov")) == cov)
            h_ = [hash1(k * 13 + m_ + (71 if side == "r" else 0)) for m_ in range(5)]
            az = math.radians(-14 + 208 * (j + 0.5) / cnt + 26 * (h_[0] - 0.5)) * (1 if side == "l" else -1)
            rad = np.array([math.sin(az), -math.cos(az), 0.0])
            hh = C["heap_h"]
            Rr = (10.0 + 2.5 * h_[1] if cov else 15.0 + 6.5 * h_[1]) * U
            top = pt(3.0 * (h_[2] - 0.5) + (2.5 if side == "l" else -2.5), 5.0 * (h_[3] - 0.5), hh * ((0.96 if cov else 0.84) + 0.10 * h_[4]))
            hB = top + rad * 0.6 * U
            hE = rad * Rr * (1.0, 0.92, 1.0) + pt(0, 0, hh * (0.40 + 0.14 * h_[3]) if cov else 0.6 + 2.6 * max(h_[2] - 0.45, 0))
            hM = rad * Rr * 0.72 + pt(0, 0, hh * (0.92 + 0.14 * h_[1] if cov else 0.66 + 0.20 * h_[3]))
            hN = unitv(rad * 0.7 + np.array([0, 0, 0.75]))
            B, M, E, Nn = lerp(B, hB, q), lerp(M, hM, q), lerp(E, hE, q), unitv(lerp(Nn, hN, q))
            wk = wk + (0.55 if cov else 0.75) * q
        P = B * (1 - ts) ** 2 + M * 2 * ts * (1 - ts) + E * ts ** 2
        Tn = (M - B) * 2 * (1 - ts) + (E - M) * 2 * ts
        Tn /= np.maximum(np.linalg.norm(Tn, axis=1, keepdims=True), 1e-9)
        S = np.cross(Tn, Nn)
        S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-9)
        Up = np.cross(S, Tn)
        X = np.stack([P - S * f["wl"][:, None] * wk, P + Up * 0.95 * U, P + S * f["wr"][:, None] * wk], 1).reshape(-1, 3)
        out[k * (F_NT + 1) * 3:(k + 1) * (F_NT + 1) * 3] = X
    path = catmull([tuple(root), tuple(root + A * 0.55 + np.array([0, 0, 0.8 * U])), tuple(W0), tuple(W0 + Hn * 0.5 + unitv(A) * 0.5 * U), tuple(H0)], 3)
    path = [np.array(path[int(round(j * (len(path) - 1) / 10))]) for j in range(11)]
    if q > 0:
        hb = catmull([tuple(pt(1.0 * m[0], 9.0, C["heap_h"] * 0.62)), tuple(pt(3.6 * m[0], 4.5, C["heap_h"] * 0.96)), tuple(pt(8.6 * m[0], -1.5, C["heap_h"] * (0.80 if side == "l" else 0.72))),
                      tuple(pt(10.6 * m[0], -7.5, C["heap_h"] * 0.44)), tuple(pt(6.5 * m[0], -13.0, C["heap_h"] * 0.10))], 3)      # the two arms close round the heap
        path = [lerp(p_, np.array(hb[int(round(j * (len(hb) - 1) / 10))]), q) for j, p_ in enumerate(path)]
    rad = np.interp(np.linspace(0, 1, 11), [0, 0.45, 0.8, 1.0], [1.7, 2.1, 1.8, 0.9]) * U * (1 - 0.15 * q)
    bone = []
    for j, p_ in enumerate(path):
        tg = unitv(path[min(j + 1, 10)] - path[max(j - 1, 0)])
        s1 = unitv(np.cross(tg, unitv(lerp(n, np.array([0.3 * m[0], 0.0, 1.0]), q))))
        s2 = np.cross(s1, tg)
        bone += [p_ + (s1 * math.cos(2 * math.pi * k / 8) * 1.15 + s2 * math.sin(2 * math.pi * k / 8) * 0.9) * rad[j] for k in range(8)]
    bone += [path[0], path[-1]]
    return out, np.array(bone)


def crook_matrix(ck, ROOT):
    """-> the crook's place in the world."""
    sp = np.eye(3) if ck.get("world") else ROOT[:3, :3]
    p, ax = sp @ pt(*ck["p"]), unitv(sp @ np.array(ck["ax"], dtype=float))
    tw = math.radians(CK_TW)
    hk = sp @ np.array([math.cos(tw), math.sin(tw), 0.0])
    if ck.get("world"):
        hk = np.array([0.25, 0.75, 0.62])      # lying: the bend is seen from above
    elif abs(ax[2]) < 0.35:
        hk = sp @ np.array([-0.55, -0.2, 0.8])
    return T(p) @ R4(aim((0, 0, 1), (1, 0, 0), ax, hk))


def pose(anim, f, deg):
    C = walk_under(channels("attack", f, deg), f) if anim == "walk_attack" else channels(anim, f, deg)
    ROOT = R4(rot("z", deg))
    q = C["kneel"]
    b = pt(*C["b"])
    OFF = T(pt(C["off"][0], C["off"][1], 0))
    B = T(b) @ T((0, 0, Z_W)) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T((0, 0, -Z_W))
    GM = np.eye(4)
    if C["G"] is not None:     # the whole figure turned about its waist
        GM = T(pt(*C["G"][1])) @ R4(C["G"][0]) @ T((0, 0, -Z_W))
    KR = np.diag([1.0, 1.0, C["crush"], 1.0]) if C["crush"] != 1.0 else np.eye(4)
    PRE = OFF @ GM @ KR
    BB = PRE @ np.diag([C["thin"], C["thin"], 1.0, 1.0]) @ B               # the torso in the root's space
    hy, hp, hr = C["h"]
    if C["rigid"]:             # the hood keeps its orientation and moves in whole pixels
        d = xform(ROOT, xform(BB, NECK)) - xform(ROOT, NECK)
        dx, dy = round(d[0] * cam.s), round(float(d @ UPV) * cam.s)
        HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(NECK) @ R4(ypr(hy + VIEW_YAW[deg], hp, hr)) @ T(-NECK)
    else:
        HW = ROOT @ BB @ T(NECK) @ R4(ypr(hy + (VIEW_YAW[deg] if C["heap"] == 0 else 0), hp, hr)) @ T(-NECK)
    W = np.zeros((rig.nv, 3))
    gz = (C["ground"] if not BIG else wp(C["ground"])) * U / C30
    CK = crook_matrix(C["ck"], ROOT)
    if C["ck"].get("fall"):    # slipping out of the hand it goes over towards where it will lie
        t, L = C["ck"]["fall"], crook_matrix(lying(deg), ROOT)
        ax, hk = unitv(lerp(CK[:3, 2], L[:3, 2], t)), lerp(CK[:3, 0], L[:3, 0], t)
        CK = T(lerp(CK[:3, 3], L[:3, 3], t)) @ R4(aim((0, 0, 1), (1, 0, 0), ax, hk))
    if anim == "death" and f > 1:      # wherever it goes over to, it stays in the picture
        ex = [float(cam.project(xform(CK, np.array([dx * U, 0, dz * U])))[0]) for dx, dz in ((0, 0), (0, CK_L + CK_R), (2 * CK_R, CK_L), (2 * CK_R + 1, CK_L + 2))]
        lo, hi = min(ex) - 1.5, max(ex) + 1.5
        CK[0, 3] += (max(5.0 - lo, 0.0) - max(hi - (cam.cell - 5.0), 0.0)) / cam.s
    Ri = ROOT[:3, :3].T
    grip = Ri @ xform(CK, np.array([0, 0, C["ck"]["g"] * U]))
    hand_t = {}
    for s_, key in (("r", "rh"), ("l", "lh")):
        kind = C[key][0]
        hand_t[s_] = grip if kind == "ck" else xform(BB, pt(*C[key][1])) if kind == "b" else pt(*C[key][1])
    limbs = {}
    for s_, sg in (("r", -1.0), ("l", 1.0)):
        S_ = xform(BB, SHO * (sg, 1, 1))
        pole = BB[:3, :3] @ np.array([sg * 0.85, 0.35, -0.75])
        tgt = hand_t[s_]
        if C[("rh" if s_ == "r" else "lh")][0] == "ck":
            back = unitv(S_ - tgt)
            tgt = tgt + back * 1.0 * U
        E_, H_ = ik2(S_, tgt, UA, FA, pole)
        limbs[s_] = (S_, E_, H_)
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in HOOD_PARTS:
            W[p["sl"]] = xform(HW, V)
            continue
        if n in ("crook", "ferrule"):
            W[p["sl"]] = xform(CK, V)
            continue
        if n in ("wing_l", "wing_r"):
            root = xform(BB, pt(3.0 if n[-1] == "l" else -3.0, 4.6, 34.6))
            fv, bv = wing_verts(n[-1], C, root, deg)
            fv[:, 2], bv[:, 2] = np.maximum(fv[:, 2], 0.25 * U), np.maximum(bv[:, 2], 0.25 * U)
            W[p["sl"]] = xform(ROOT, fv)
            W[PARTS[PN["bone_" + n[-1]]]["sl"]] = xform(ROOT, bv)
            continue
        if n[:4] == "bone":
            continue
        if n == "skirt":
            h01 = np.clip(V[:, 2] / (SK_TOP * U / C30), 0, 1)
            w, low = h01 ** 1.3, (1.0 - h01) ** 1.5
            P = V + w[:, None] * (xform(B if q == 0 else T(b) @ T((0, 0, Z_W)) @ R4(ypr(0, C["pitch"] * 0.35, 0)) @ T((0, 0, -Z_W)), V) - V)
            P[:, 2] += (1.0 - w) * gz
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph)) * U
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph + 0.8)) * U
            P[:, :2] *= (1.0 + low * C["flare"])[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.20) / 0.15) ** 2)
                P[:, 1] -= k * U * bump
                P[:, 0] += k * U * 0.4 * bump * math.copysign(1.0, a0)
            P[:, 2] += low * np.clip(-np.cos(SK_A), 0, 1) * C["lift"] * 1.1 * U
            if q > 0:          # on its knees: they push the cloth forward, the feet trail behind, the hem lies about it
                fr, bk = np.clip(np.cos(SK_A), 0, 1), np.clip(-np.cos(SK_A), 0, 1)
                bulge = np.exp(-((h01 - 0.34) / 0.26) ** 2)
                P[:, 1] += q * (-3.4 * bulge * fr + 5.0 * low * bk) * U
                P[:, 0] *= 1.0 + q * (0.16 * low + 0.16 * bulge)
                P[:, 2] += q * 0.5 * U * np.sin(5 * SK_A + 0.7) * h01 * (1 - h01) * 4
            P[:, 2] = np.maximum(P[:, 2], 0.10 * U + gz) if C["G"] is None else P[:, 2]
            Vr = xform(PRE, P)
        elif n[:4] == "foot":
            x, y, z, toe = C["feet"][0 if n == "foot_l" else 1]
            Vr = xform(PRE @ T(pt(x, y, z)) @ R4(rot("z", toe) @ rot("x", C.get("footang", 0.0))), V * (1.0 if q < 0.9 else 0.01))
        elif n in ("torso", "mantle", "belt"):
            Vr = xform(BB, V)
        elif n == "tails":
            w = np.clip((KNOT[2] - V[:, 2]) / pt(0, 0, 13.5)[2], 0, 1)
            P = xform(B, V)
            P[:, 0] += w ** 1.5 * (1.3 * C["sway"][0] + 0.4 * math.sin(C["flut"][1] - 0.6) * min(C["flut"][0] * 5, 1)) * U
            P[:, 1] += w ** 1.5 * (0.5 * C["sway"][1] - 0.6 * max(C["knee"][0], 0) - 3.0 * q) * U
            P[:, 2] = np.maximum(P[:, 2], 0.5 * U) if C["G"] is None else P[:, 2]
            Vr = xform(PRE, P)
        else:
            s_ = n[-1]
            S_, E_, H_ = limbs[s_]
            if n[:3] == "arm":
                Vr = xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), E_ - S_, (0, -1, 0.3))), V)
            elif n[:4] == "fore":
                Vr = xform(T(E_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0, 0, -1) if C["G"] is None or f == 2 else (0.3, 0, 1))), V)
            elif s_ == "r":
                Vr = xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0, -1, 0))), V * C["hands"])
            else:              # the open hand: on the heart, or held out, or on the floor
                fd = unitv(H_ - E_)
                Vr = xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), unitv(fd + np.array([0, 0, 0.35 if C["lh"][0] == "b" else 0.0])), BB[:3, :3] @ np.array([0.0, 1.0, 0.1]))), V * C["hands"])
        W[p["sl"]] = xform(ROOT, Vr)
    slide = 0.0
    if (anim == "death" and f > 0) or (anim == "fall" and 3 <= f <= 13):      # what lies there lies ON the ground row: moved back whole, never squashed
        over = (BOT_ROW - 0.05 - cam.ay + (cam.cell - CELL)) / cam.s + float((W @ UPV).min())
        slide = max(-over, 0.0) / math.sin(ELEV)
        W[:, 1] += slide
    elif anim != "fall" or (BIG and f >= 14):
        over = (BOT_ROW - 0.05 - cam.ay + (cam.cell - CELL) - C["ground"]) / cam.s + W @ UPV
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    SL = np.array([0, slide, 0])
    lat = float((ROOT[:3, :3] @ np.array([1.0, 0, 0])) @ VIEW)
    return dict(W=W, C=C, deg=deg, orb=xform(CK, CK_ORB) + SL, eyes=(xform(HW, EYE * (-1, 1, 1)) + SL, xform(HW, EYE) + SL), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]),
                halo=xform(HW, NECK + (HALO_AT - NECK)) + SL, far=[w for w, k in (("wing_l", lat < -0.3), ("wing_r", lat > 0.3)) if k])


HALO_AT = pt(0.0, 3.4, 55.4)


def fit():
    """In the s still the hood's top lands on row TOP_ROW + 1 and the hem on row BOT_ROW - 1 (the outline takes a row each way)."""
    global cam
    for _ in range(3):
        W = pose("idle", 0, 0)["W"]
        h = W @ UPV
        top, bot = float(h[PARTS[PN["hood"]]["sl"]].max()), float(min(h[PARTS[PN["skirt"]]["sl"]].min(), h[PARTS[PN["foot_l"]]["sl"]].min()))
        s = (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)
        cam = Cam(s, TOP_ROW + 1 - 0.25 + s * top, CELL)


fit()
AY0 = cam.ay
print(f"[{UNIT}] model: {len(PARTS)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit (drawn for {1 / U:.0f}), origin row {cam.ay:.2f}")

# --------------------------------------------------------------- the picture ---
EYE_PLAN = {}


def eye_plan(P):
    """The two closed eyes as this view shows them, sinking a little towards the outside."""
    if float(P["fwd"] @ VIEW) < 0.10:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    sp = abs(ax - bx)
    if BIG:                    # an eye of two pixels becomes one of three: a shut lid, its outer corner sunk
        if sp >= 3.4 * SC:
            return dict(w=9, px=[(0, 1), (1, 0), (2, 0), (6, 0), (7, 0), (8, 1)])
        if sp >= 2.0 * SC:
            return dict(w=8, px=[(0, 1), (1, 0), (2, 0), (6, 0), (7, 1)] if P["fwd"][0] > 0 else [(0, 1), (1, 0), (5, 0), (6, 0), (7, 1)])
        return dict(w=3, px=[(0, 0), (1, 0), (2, 1)] if P["fwd"][0] > 0 else [(0, 1), (1, 0), (2, 0)])
    if sp >= 3.4:
        return dict(w=6, px=[(0, 0), (1, 0), (4, 0), (5, 0)])
    if sp >= 2.0:
        return dict(w=5, px=[(0, 0), (1, 0), (4, 0)] if P["fwd"][0] > 0 else [(0, 0), (3, 0), (4, 0)])
    return dict(w=2, px=[(0, 0), (1, 0)])


def eye_corner(P, plan):
    (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    return int(math.floor(0.5 * (ax + bx) - 0.5 * plan["w"] + 0.5 + 1e-6)) + plan.get("dx", 0), int(math.floor(0.5 * (ay + by)))


DARK_R = (RI["void"], RI["face"])


def eye_seat(P, S):
    """Slide the pair sideways, once per view, to where the most of it stands in the still's own opening."""
    plan = EYE_PLAN[P["deg"]]
    if plan:
        x0, y0 = eye_corner(P, plan)
        dark = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] in DARK_R
        score = lambda d: sum(2 * dark(x0 + d + x, y0 + y) + 0.5 * dark(x0 + d + x - 1, y0 + y) + 0.5 * dark(x0 + d + x + 1, y0 + y) for x, y in plan["px"]) - 0.3 * abs(d)
        plan["dx"] = max(range(-4, 5) if not BIG else range(-6, 7), key=score)


# the halo: a thin ring seen from 30 degrees above; its pixels in the order they run round, each with its angle in the picture
HALO_RX, HALO_RY = (6.5, 3.0) if not BIG else (6.5 * SC, 2.95 * SC)
GAP_AT, GAP_W = 38.0, 27.0              # where the piece is missing (degrees, in the body: 0 = its left, 90 = behind it), half its width
_seen, RING = set(), []
for _k in range(720):
    _th = math.radians(_k / 2.0)
    _q = (int(math.floor(HALO_RX * math.cos(_th) + 0.0)), int(math.floor(-HALO_RY * math.sin(_th) + 0.5)))
    if _q not in _seen:
        _seen.add(_q)
        RING.append((_q, _k / 2.0))
RING = [(q, a) for q, a in RING if not ((q[0] + 1, q[1]) in _seen and (q[0], q[1] + 1) in _seen and False)]


def halo_px(P):
    """-> {(x, y): colour} of the halo, and the pixels of its hole."""
    C = P["C"]
    if C["halo"] <= 0:
        return {}
    hx, hy = cam.project(P["halo"])
    x0, y0 = int(math.floor(hx + 0.5 + 1e-6)) + C["halo_d"][0], int(math.floor(hy + 0.5)) + C["halo_d"][1]
    out = {}
    run = 125.0 - 45.0 * C["run"]                    # the light on it: at rest upper left, goes once round a loop
    for (dx, dy), a in RING:
        if abs((a - (GAP_AT + P["deg"]) + 180) % 360 - 180) < GAP_W:
            continue
        near = abs((a - run + 180) % 360 - 180)
        if C["halo"] == 1:
            col = C_LOW if near < 80 else C_DIM
        else:
            col = C_HOT if near < 24 else C_BLUE if near < 125 else C_LOW
        out[(x0 + dx, y0 + dy)] = col
        if BIG and a > 180:    # its near half shows the side of the hoop under the light: a band, not a wire
            out.setdefault((x0 + dx, y0 + dy + 1), C_DIM if C["halo"] == 1 else C_BLUE if near < 24 else C_LOW)
    return out


def light_px(P):
    """The small blue light in the bend of the crook: -1 gone, 0 low, 1 at rest, 2 rising, 4 the flare, 5 held, 3 sinking."""
    lv = P["C"]["light"]
    if lv < 0:
        return {}, 0
    ox, oy = cam.project(P["orb"])
    x0, y0 = int(math.floor(ox - 1 + 0.5 + 1e-6)), int(math.floor(oy - 1 + 0.5 + 1e-6))      # a round of 2 x 2, the middle between its pixels
    d = {}

    def disc(r, col):
        for j in range(-6, 8) if not BIG else range(-9, 11):
            for i in range(-6, 8) if not BIG else range(-9, 11):
                if (i - 0.5) ** 2 + (j - 0.5) ** 2 <= r * r:
                    d[(x0 + i, y0 + j)] = col
    if BIG:
        if lv < 2:
            disc(1.6, C_LOW if lv == 0 else C_BLUE)
            if lv:
                d.update({(x0, y0): C_HOT, (x0 - 1, y0): C_HOT, (x0, y0 - 1): C_HOT})
        else:
            R1, R2 = {2: (2.6, 1.6), 3: (2.6, 1.6), 4: (3.9, 2.6), 5: (3.4, 2.2)}[lv]
            disc(R1, C_BLUE)
            disc(R2, C_HOT)
            if lv >= 4:
                for ux, uy, l in ((1, 0, 5 if lv == 4 else 3), (-1, 0, 5 if lv == 4 else 3), (0, 1, 3), (0, -1, 3), (1, 1, 2), (-1, -1, 2), (1, -1, 2), (-1, 1, 2)):
                    st = 8.0 if ux * uy == 0 else 6.0
                    for q in range(l):
                        x, y = int(math.floor(0.5 + ux * (st + q) + (0.5 if ux > 0 else 0.0))), int(math.floor(0.5 + uy * (st + q) + (0.5 if uy > 0 else 0.0)))
                        d[(x0 + x, y0 + y)] = C_BLUE if q < l - 1 else C_LOW
                        if q == 0 and ux * uy == 0:      # a long ray is thick at its root
                            d[(x0 + x + (1 if ux == 0 else 0), y0 + y + (1 if uy == 0 else 0))] = C_BLUE
    elif lv == 0:
        disc(0.8, C_LOW)
    elif lv == 1:
        disc(0.8, C_BLUE)
        d[(x0, y0)] = C_HOT
    else:
        R1, R2 = {2: (1.6, 0.8), 3: (1.6, 0.8), 4: (2.6, 1.6), 5: (2.2, 1.6)}[lv]
        disc(R1, C_BLUE)
        disc(R2, C_HOT)
        if lv >= 4:
            for ux, uy, l in ((1, 0, 3 if lv == 4 else 2), (-1, 0, 3 if lv == 4 else 2), (0, 1, 2), (0, -1, 2), (1, 1, 1), (-1, -1, 1), (1, -1, 1), (-1, 1, 1)):
                st = 5.6 if ux * uy == 0 else 4.4
                for q in range(l):
                    x, y = 0.5 + ux * (st + q), 0.5 + uy * (st + q)
                    d[(x0 + int(math.floor(x + (0.5 if ux > 0 else 0.0))), y0 + int(math.floor(y + (0.5 if uy > 0 else 0.0))))] = C_BLUE if q < l - 1 or ux * uy else C_LOW
    return d, lv


def paint(B, P, prev=None):
    C = P["C"]
    n_px = cam.cell
    lv = C["light"]
    S = rig.shade(B, prev, rigid=("hood",) if C["rigid"] else (), glow=(P["orb"], {4: 1.0, 5: 0.8, 3: 0.4}.get(lv, 0.0), 0.45), darker=P["far"], thin=("crook",))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    # ---- a feather's own dark edge on the contour would double the outline: there it takes the feather's colour, pale where the light comes from
    op_lu = ~shifted(solid, 0, 1, False) | ~shifted(solid, 1, 0, False)
    op_rd = ~shifted(solid, 0, -1, False) | ~shifted(solid, -1, 0, False)
    m = solid & (reg == RI["fline"]) & (op_lu | op_rd)
    far = np.isin(g, [rig.gi(n) for n in P["far"]])
    ramp = rig.col[RI["fea"]]
    img[m] = np.where(op_lu[m], np.where(far[m], ramp[3], ramp[4]), ramp[2])
    if lv in (4, 5):           # the flare throws cold light on the edges that face it
        q = S["near"] & solid & (S["lit_e"] | S["far_e"])
        img[q] = C_BLUE
    if BIG:                    # larger, a rim of the collar shows inside the hood's mouth under the chin: it lies in the shadow there
        dark, rim = solid & np.isin(reg, DARK_R), solid & np.isin(reg, (RI["lip"], RI["hood"]))
        up_, dn = dark.copy(), rim.copy()
        for _ in range(6):
            up_, dn = up_ | shifted(up_, 1, 0, False), dn | shifted(dn, -1, 0, False)
        img[solid & np.isin(g, [rig.gi("mantle"), rig.gi("torso")]) & up_ & dn] = C_VOID
    # ---- the closed eyes
    plan = EYE_PLAN.get(P["deg"])
    if plan and float(P["fwd"] @ VIEW) > 0.10:
        x0, y0 = eye_corner(P, plan)
        for dx, dy in plan["px"]:
            x, y = x0 + dx, y0 + dy
            if 0 < x < n_px and 0 < y < n_px and solid[y, x] and reg[y, x] in DARK_R:
                img[y, x] = C_EYE
    # ---- the outline, the light by its depth, the halo
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    lt, _lv = light_px(P)
    ld = 6.0 - float(P["orb"] @ VIEW) - 0.05
    hid = solid & (B["dep"] < ld) & (g != rig.gi("crook"))
    lm = np.zeros((n_px, n_px), dtype=bool)
    for (x, y), col in lt.items():
        if 1 < x < n_px - 1 and 1 < y < n_px - 1 and not hid[y, x] and not (lv < 4 and solid[y, x] and g[y, x] == rig.gi("crook")):
            lm[y, x] = True
    edge = grow(lm) & ~lm & ~solid
    img[edge] = C_OUT
    for (x, y), col in lt.items():
        if 1 < x < n_px - 1 and 1 < y < n_px - 1 and lm[y, x]:
            img[y, x] = col
    hp = halo_px(P)
    hd = 6.0 - float(P["halo"] @ VIEW)
    hm = np.zeros((n_px, n_px), dtype=bool)
    for (x, y), col in hp.items():
        if 1 < x < n_px - 1 and 1 < y < n_px - 1 and not (solid[y, x] and B["dep"][y, x] < hd - 0.10 and g[y, x] in (rig.gi("crook"), rig.gi("hand_r"), rig.gi("fore_r"))) and not lm[y, x]:
            hm[y, x] = True
    e2 = grow(hm) & ~hm & ~lm
    img[e2 & (~solid | (g == rig.gi("wing_l")) | (g == rig.gi("wing_r")))] = C_OUT
    for (x, y), col in hp.items():
        if hm[y, x]:
            img[y, x] = col
    img[:1], img[-1:] = -1, -1
    hs = np.zeros((n_px, n_px))
    for (x, y), col in list(hp.items()) + list(lt.items()):
        if 0 <= x < n_px and 0 <= y < n_px:
            hs[y, x] = col
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], hs[..., None] / 9.0, np.full(solid.shape + (1,), float(lv))], -1)
    return img, S, ref


# -------------------------------------------------------------------- render --
cells, refs, IDLE0, SEED0 = {}, {}, {}, {}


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
    if "--dbg" in ARGV:
        plan = EYE_PLAN[deg]
        print("eyes", deg, plan, eye_corner(P, plan) if plan else None, [tuple(np.round(cam.project(e), 1)) for e in P["eyes"]])
        for y in range(TOP_ROW - 1, TOP_ROW + 21 if not BIG else TOP_ROW + 32):
            print("%2d " % y + "".join("." if _s["reg"][y, x] < 0 else "V" if _s["reg"][y, x] == RI["void"] else "F" if _s["reg"][y, x] == RI["face"] else "l" if _s["reg"][y, x] == RI["lip"] else "h" if _s["reg"][y, x] == RI["hood"] else "+" for x in range(CELL // 2 - 16, CELL // 2 + 18)))


for dname, deg in ([] if ENTER_ONLY else DIRS):
    seat(deg)
    for anim in (["idle"] if QUICK else ANIMS):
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
                if anim == "idle" and _pass == 1 and f == 0:
                    SEED0[dname] = state
                if anim == "walk_attack" and f in (0, FRAMES - 1) and dname in SEED0:
                    state = SEED0[dname]
                img, state, ref = paint(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)], refs[(dname, anim, f)] = img, ref
                if anim == "idle" and f == 0 and _pass == 1:
                    IDLE0[dname] = (img, ref, state)
        if anim == "attack" and dname in IDLE0:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = IDLE0[dname][0].copy(), IDLE0[dname][1]
        if anim == "death" and not QUICK:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, anim, 6)].copy(), refs[(dname, anim, 6)]
    for f in range(FRAMES):
        if (dname, "walk_attack", f) in cells and WA_UP[f]:
            cells[(dname, "walk_attack", f)] = shifted(cells[(dname, "walk_attack", f)], WA_UP[f], 0, -1)
            refs[(dname, "walk_attack", f)] = shifted(refs[(dname, "walk_attack", f)], WA_UP[f], 0, 0.0)
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ---- the way in: s only, 18 frames in a cell of 112; the last one is the still
fall = []
E_CELL = 112 if not BIG else 8 * math.ceil(112 * SC / 8)
if ENTER_ONLY or not PARTIAL:
    seat(0)
    small = cam
    P0 = pose("idle", 0, 0)
    still_s = IDLE0["s"][0] if "s" in IDLE0 else paint(rig.cast(P0["W"], cam, decals), P0)[0]
    cam = Cam(small.s, small.ay + E_CELL - CELL, E_CELL)
    state = None
    for f in range(FN - 1):
        P = pose("fall", f, 0)
        if f in (1, 2, 3):
            state = None
        img, state, _r = paint(rig.cast(P["W"], cam, decals), P, state)
        fall.append(img)
    last = np.full((E_CELL, E_CELL), -1, dtype=np.int64)
    last[E_CELL - CELL:, (E_CELL - CELL) // 2:(E_CELL + CELL) // 2] = still_s
    fall.append(last)
    cam = small
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_fall.png"), np.concatenate([to_rgba(im, PAL) for im in fall], 1))
    k_ = [big(flat(to_rgba(im, PAL), FLOORS[0] if (i % 6 + i // 6) % 2 else "242436"), 3) for i, im in enumerate(fall)]
    save_rgba(os.path.join(OUT, "enter_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 6], 1) for i in range(0, FN, 6)], 0))

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + fall for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in list(cells.items()) + [(("s", "fall", i), im) for i, im in enumerate(fall)]:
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
    if "walk_attack" in ANIMS and "attack" in ANIMS:
        belt = 46 if not BIG else BOT_ROW - round(26 * SC)
        print(f"[walk_attack] px differing from the attack moved down by the bob, above row {belt}: " + "  ".join(
            f"{d} " + ",".join(str(int((shifted(cells[(d, 'attack', f)], WA_UP[f], 0, -1)[:belt] != cells[(d, 'walk_attack', f)][:belt]).sum())) for f in range(FRAMES)) for d, _ in DIRS))

# -------------------------------------------------------------------- output --
for d, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{d}.png"), to_rgba(cells[(d, "idle", 0)], PAL))
    for a in ([] if QUICK else ANIMS):
        save_rgba(os.path.join(OUT, f"{UNIT}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1))
        if a == "death":
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], PAL))
review(OUT, UNIT, cells, PAL, [] if QUICK else ANIMS)
if all((d, a, 7) in cells for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")):
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"), np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1), "3a3a40"), 3)
                                                                          for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0))
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3" if not BIG else "--scale=2",
                          "--bg=" + FLOORS[0], "--anims=" + ",".join(ALL_ANIMS), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip()[-300:])
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
