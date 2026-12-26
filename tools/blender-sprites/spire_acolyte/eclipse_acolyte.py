"""Eclipse Acolyte -- the ranged caster of the Eclipse Spire, a Blender-built, Blender-animated monster drawn as hard pixel art
in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/spire_acolyte/eclipse_acolyte.py        (or ./run.sh)

It began as a copy of the approved Vault Cultist (../cultist/cultist.py), which it redrew byte for byte (56 of 56) before anything
was changed. The camera, light, ray cast, per-pixel decision and export are the Cultist's (raycore.py); the body is this one's own.

The Acolyte: a twilight priest of human height. A broad soft hood whose mouth is a DIAMOND bound in gold, and in its black one gold
eye (its right) and one violet; a short mantle; wide bell sleeves; a violet robe open down the front over an inner panel split down
the middle, night blue on its right, pale gold on its left; a hem of little gold crescents; a gold sun half covered by a moon on its
back. Between the open hands, before the chest, hangs a small ECLIPSE: a black disc with a thin gold corona.

What keeps the small things steady:
  * THE HOOD IS RIGID in every clip but the death: it keeps its orientation and follows the neck in whole pixels, so every frame shows
    the still's own picture of it, opening and all. The eyes ride on it as a stamp.
  * THE ECLIPSE is a stamp: it is a ball, so it is the same black round in every view. Its licks of light are eight, one of them grows
    and one shrinks from frame to frame.
  * THE EMBLEM on the back is a stamp, one shape per view.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor (40, 72)), no ground shadow;
eclipse_acolyte_<dir>.png, _{idle,walk,attack,death,walk_attack}.png (8 frames), eclipse_acolyte_corpse_<dir>.png; all eight dirs are
rendered for real. out/enter/eclipse_acolyte_s_pray.png: 18 frames, same cell and anchor.

Options (after --):  --quick (stills only)   --dirs se,ne   --anims idle,walk   --enter-only   --no-gif   --out <dir>   --ss 4
Model axes: X = side (+X is its LEFT), -Y = front, Z = up.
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
from raycore import _pw        # noqa: E402

T0 = time.time()
UNIT = "eclipse_acolyte"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death", "walk_attack"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
CELL = 80
TOP_ROW, BOT_ROW = 24, 72      # the hood's peak and the hem in the s still (outline rows): 49 px

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "robe":   ("2a1058", "4c1d95", "6534b8", "8b5cf6", "bda9f0"),
    "night":  ("12102e", "1e1b4b", "2f2c72", "2f2c72", "2f2c72"),
    "gold":   ("8a6628", "b8923f", "d9b45a", "f0d58a", "f0d58a"),
    "trim":   ("8a6628", "d9b45a", "f0d58a", "f0d58a", "f0d58a"),
    "void":   ("07050f",) * 5,
    "inside": ("170a33",) * 5,
    "skin":   ("7d709c", "b3a6cc", "e4dbf2", "e4dbf2", "e4dbf2"),
    "crease": ("2a1058",) * 5,
    "shoe":   ("170a33", "2a1058", "4c1d95", "4c1d95", "4c1d95"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("robe", "robe", 1.0, -0.10, 0.50, 0.90, 1, True),
    ("sleeve", "robe", 1.0, -0.15, 0.46, 0.86, 1, True),
    ("mantle", "robe", 1.0, -0.20, 0.45, 0.86, 1, True),
    ("hood", "robe", 1.0, 0.02, 0.52, 0.88, 1, False),
    ("cuff", "robe", 1.5, -9.0, -0.70, 0.10, 0, False),
    ("lip", "trim", 1.7, -0.50, 0.45, 9, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("inside", "inside", 0.8, 0, 9, 9, 0, False),
    ("lining", "crease", 0.8, 0, 9, 9, 0, False),
    ("night", "night", 1.2, 0.10, 0.62, 9, 0, True),
    ("gold", "gold", 1.2, -0.05, 0.30, 0.80, 0, True),
    ("crease", "crease", 1.25, 0, 9, 9, 0, False),
    ("hem", "trim", 1.5, -0.10, 0.70, 9, 0, False),
    ("skin", "skin", 1.6, -0.15, 0.40, 9, 0, False),
    ("shoe", "shoe", 1.0, 0.00, 0.60, 9, 0, False),
]
GROUPS = ["", "skirt", "torso", "mantle", "hood", "peak", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "foot_l", "foot_r"]
rig = Rig("0d0820", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_VOID, C_DISC = rig.ci("07050f"), rig.ci("07050f")
C_COR, C_HOT, C_LOW, C_RIMG = rig.ci("fcd34d"), rig.ci("fff3b0"), rig.ci("b8923f"), rig.outline
C_EYE_G, C_EYE_V, C_EYE_VH = rig.ci("fcd34d"), rig.ci("a970ff"), rig.ci("e4dbf2")
C_NIGHT, C_MOON, C_GOLD, C_GOLDL, C_GOLDD = rig.ci("1e1b4b"), rig.ci("c4b5fd"), rig.ci("d9b45a"), rig.ci("f0d58a"), rig.ci("8a6628")

# ------------------------------------------------------------------- parts ----
Z_WAIST = 0.520
NECK = np.array([0.0, 0.0, 0.735])
SHO = np.array([0.180, 0.012, 0.645])
UP_L, FORE_L = 0.210, 0.230
SK_NU, SK_NV, SK_N = 168, 20, 12          # SK_N lobes round the hem, each bound with a gold crescent


def lobe(a):
    """-1 .. 1 across one lobe of the hem (0 in its middle; a middle stands under the split of the panel's either half)."""
    p = a * SK_N / (2 * math.pi)
    return 2.0 * (p - np.floor(p)) - 1.0


def hem_z(a):
    t = lobe(a)
    return 0.004 + 0.070 * np.abs(t) ** 2.4


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.030
    z = top - (top - hem_z(a)) * v
    rx = 0.140 + 0.118 * v ** 1.25
    ry = 0.122 + 0.106 * v ** 1.25
    fold = 1.0 + (0.004 + 0.052 * v) * math.cos(7 * a + math.pi)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a), z)


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
rig.part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center)
rig.part("torso", tube([(0.470, 0.138, 0.120), (0.550, 0.140, 0.122), (0.640, 0.150, 0.110), (0.665, 0.100, 0.060, 0, 0.02), (0.675, 0.050, 0.030, 0, 0.03)], seg=28),
         "robe", group="torso")
# ---- the mantle: a short round cape over the shoulders, under the hood
rig.part("mantle", tube([(0.560, 0.250, 0.198, 0, 0.010), (0.595, 0.242, 0.192, 0, 0.010), (0.645, 0.214, 0.172, 0, 0.010), (0.672, 0.170, 0.130, 0, 0.026), (0.684, 0.100, 0.070, 0, 0.040)],
                        seg=36, caps=(False, False)), "mantle", "inside", group="mantle", center=axis_center, caster=False)

# ---- the hood: broad and soft, round in section, its peak sunk back; the hole in front is a diamond
_HOOD = [  # z, rx, ry, cy
    (0.690, 0.158, 0.146, -0.004), (0.730, 0.200, 0.184, -0.012), (0.785, 0.224, 0.204, -0.016), (0.848, 0.226, 0.210, -0.014), (0.912, 0.202, 0.200, -0.002),
    (0.972, 0.168, 0.176, 0.016), (1.022, 0.130, 0.144, 0.040), (1.062, 0.092, 0.108, 0.066), (1.092, 0.054, 0.068, 0.092), (1.108, 0.018, 0.026, 0.112)]
OPEN_C, OPEN_H, OPEN_W = 0.866, 0.176, 0.138      # the diamond: its middle, half height, half width
HOOD_NU = 72


def open_w(z):
    return max(OPEN_W * (1.0 - abs(z - OPEN_C) / OPEN_H), 0.0)


_rows = catmull(_HOOD, 6)


def _hood_pt(row, a):
    z, rx, ry, cy = row
    return (rx * math.sin(a), cy - ry * math.cos(a) - 0.020 * max(math.cos(a), 0.0) ** 8, z)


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
         center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _HOOD], [r[3] for r in _HOOD])), p[2]))
_op = [r for r in _rows if _hood_edge(r) > 0]
_edge = [_hood_pt(r, _hood_edge(r)) for r in _op]
_lip = [(0.0, _hood_pt(_op[0], 0.0)[1], OPEN_C - OPEN_H)] + _edge + [(0.0, _hood_pt(_op[-1], 0.0)[1], OPEN_C + OPEN_H)]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.004, p[2]) for p in _lip]
    rig.part(_nm, sweep(_pp, 0.0125, seg=6, up=(0, 1, 0)), "lip", group="hood", caster=False, center=path_center(_pp))
rig.part("dark", superellipsoid(0.340, 0.310, 0.370, U=16, V=10, c=(0.0, 0.000, 0.850)), "void", group="hood", caster=False)

# its soft tip hangs over at the back
_tp = catmull([(0.0, 0.080, 1.070), (0.0, 0.150, 1.068), (0.003, 0.204, 1.030), (0.008, 0.236, 0.960), (0.016, 0.246, 0.880)], 4)
rig.part("peak", sweep(_tp, lambda t: 0.056 * (1 - t) ** 0.7 + 0.012, seg=10, up=(1, 0, 0)), "hood", group="peak", caster=False, center=path_center(_tp))

# ---- the arms: a narrow upper sleeve; from the elbow a bell whose wide mouth hangs low (local -Y = down)
FS_SHEAR = 0.30
_FS = [(-0.034, 0.034, 0.034, 0.0, 0.0), (-0.008, 0.058, 0.060, 0.0, 0.0), (0.060, 0.064, 0.080, 0.0, -0.022), (0.130, 0.076, 0.116, 0.0, -0.058),
       (0.212, 0.090, 0.156, 0.0, -0.100)]
for _s in "rl":
    rig.part(f"arm_{_s}", tube([(0.030, 0.036, 0.040), (-0.010, 0.066, 0.068), (-0.100, 0.066, 0.068), (-UP_L, 0.060, 0.064), (-UP_L - 0.030, 0.034, 0.036)], seg=20),
             "sleeve", "inside", group=f"arm_{_s}", center=axis_center, caster=False)
    _p = rig.part(f"fore_{_s}", tube(_FS, seg=28, sub=3, caps=(True, False)), "sleeve", "lining", group=f"fore_{_s}", caster=False,
                  center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _FS], [r[4] for r in _FS])), p[2]))
    _p["V"][:, 2] += FS_SHEAR * np.minimum(_p["V"][:, 1], 0.0) * np.clip(_p["V"][:, 2] / 0.2, 0, 1)
    _rim = _p["V"][28 * 12:28 * 13]
    _rp = [tuple(p) for p in _rim] + [tuple(_rim[0])]
    rig.part(f"cuff_{_s}", sweep(_rp, 0.0120, seg=6, up=(0, 0, 1)), "cuff", group=f"fore_{_s}", caster=False, center=path_center(_rp))
    _side = 1.0 if _s == "l" else -1.0       # the hand: origin at the wrist, +Z along the fingers, the palm faces -Y
    _FING = [((-0.018, 0.0, 0.046), (-0.024, -0.006, 0.084), (-0.024, -0.030, 0.112)), ((0.000, 0.0, 0.050), (0.000, -0.002, 0.094), (0.000, -0.028, 0.124)),
             ((0.018, 0.0, 0.046), (0.024, -0.006, 0.084), (0.024, -0.030, 0.110)), ((-0.018 * _side, -0.012, 0.010), (-0.030 * _side, -0.044, 0.030), (-0.030 * _side, -0.060, 0.056))]
    _hg = [superellipsoid(0.064, 0.042, 0.074, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, 0.026)), tube([(-0.070, 0.024, 0.024), (0.010, 0.022, 0.020)], seg=8, sub=1)]
    _hs = [((0, 0, -0.06), (0, 0, 0.055))]
    for _f in _FING:
        _hg.append(sweep(catmull(list(_f), 3), lambda t: 0.0145 - 0.003 * t, seg=6, up=(1, 0, 0)))
        _hs += [(_f[0], _f[1]), (_f[1], _f[2])]
    rig.part(f"hand_{_s}", merge(*_hg), "skin", group=f"hand_{_s}", caster=False, center=seg_center(*_hs))

# ---- the feet: soft dark shoes, hardly seen under the hem
_foot = superellipsoid(0.076, 0.170, 0.058, 0.8, 0.9, U=12, V=6, c=(0.0, -0.030, 0.029))
rig.part("foot_l", _foot, "shoe", group="foot_l", caster=False)
rig.part("foot_r", _foot, "shoe", group="foot_r", caster=False)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

rig.set_gap(["torso"], ["skirt", "mantle"], 9.0, both=True)
rig.set_gap(["arm_r", "arm_l"], ["mantle", "torso"], 9.0, both=True)
rig.set_gap("arm_r", "fore_r", 9.0, both=True)
rig.set_gap("arm_l", "fore_l", 9.0, both=True)
rig.set_gap(["torso", "skirt", "mantle", "arm_r", "arm_l", "fore_r", "fore_l"], "hood", 0.012)
rig.set_gap(["skirt", "arm_r", "arm_l"], "mantle", 0.012)
rig.set_gap(["torso", "skirt", "mantle"], ["fore_l", "fore_r", "arm_l", "arm_r"], 0.020)
rig.set_gap(["torso", "skirt", "mantle", "hood", "arm_l", "arm_r", "fore_l", "fore_r"], ["hand_l", "hand_r"], 0.010)
rig.set_gap("hood", "peak", 9.0)
rig.set_gap("peak", "hood", 9.0)
rig.set_gap(["mantle", "torso", "skirt"], "peak", 0.02)
rig.set_gap(["skirt"], ["foot_l", "foot_r"], 0.012)


def panel_w(z):
    return 0.052 + 0.075 * np.clip(Z_WAIST + 0.12 - z, 0, 1)


FOLDS = [(math.radians(d), t) for d, t in ((47, 0.30), (78, 0.40), (112, 0.26), (150, 0.36), (196, 0.24), (222, 0.38), (258, 0.28), (290, 0.40), (322, 0.27))]


def decals(pidx, rest, reg, backf):
    """The inner panel down the front, split in the middle, and the crescents of the hem."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    sk = (pidx == PN["skirt"]) & ~backf
    body = (sk | (pidx == PN["torso"])) & (reg == RI["robe"]) & (y < 0)
    hd = (pidx == PN["hood"]) | (pidx == PN["peak"])          # the seam down the back of the hood
    reg[hd & (reg == RI["hood"]) & (y > 0.02) & (np.abs(x - 0.004) < 0.0135) & (z > 0.745)] = RI["crease"]
    pw = panel_w(z)
    reg[body & (x > 0) & (x < pw)] = RI["gold"]
    reg[body & (x <= 0) & (x > -pw)] = RI["night"]
    reg[body & (np.abs(x) >= pw) & (np.abs(x) < pw + 0.020)] = RI["cuff"]
    a = np.arctan2(x / 0.258, -y / 0.228)
    for a0, top in FOLDS:      # a few long folds, each one dark line that runs up from the hem
        da = np.abs((a - a0 - 0.10 * np.sin(9 * z) + math.pi) % (2 * math.pi) - math.pi)
        reg[sk & (reg == RI["robe"]) & (z < top) & (da < 0.075)] = RI["crease"]
    t = lobe(a)
    up = z - hem_z(a)
    reg[sk & (up < 0.056 * np.clip(1.0 - (np.abs(t) / 0.86) ** 2, 0, 1) ** 0.7)] = RI["hem"]
    return reg


# ------------------------------------------------------------------- stamps ---
# the eclipse: a black round of 7 px; the corona is its rim and eight licks, k = 0 up, then clockwise
def _round(d):
    r = d / 2.0
    return {(i, j) for j in range(d) for i in range(d) if (i + 0.5 - r) ** 2 + (j + 0.5 - r) ** 2 <= (r + 0.02) ** 2 - (0.35 if d > 5 else 0.0)}


DISC = {4: _round(4), 5: _round(5), 7: _round(7), 9: _round(9)}
LICK = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]
# the emblem on the back: g gold, G lit gold, d dark gold, n night, m the moon's pale edge
_E3 = ["....G...", "G...G...", ".G.GGm..", "..GGgnm.", ".GGGgnm.", "GGGggnm.", ".GGggnm.", "..ggdnm.", ".d.gdm..", "d...d...", "....d..."]
EMBLEM = {180: [".....G.....", ".G...G.....", "..G.GGm....", "...GGgnm...", "..GGGgnnm..", "GGGGggnnm..", "..GGggnnm..", "...ggdnm...", "..d.gdm....", ".d...d.....", ".....d....."],
          135: _E3, 225: _E3}
EMB_DX = {180: 0, 135: 1, 225: -1}
EMB_REST = np.array([0.0, 0.180, 0.330])
_sk = PARTS[PN["skirt"]]
EMB_V = _sk["off"] + int(np.argmin((_sk["V"][:, 0]) ** 2 + (_sk["V"][:, 2] - EMB_REST[2]) ** 2 + 9.0 * (_sk["V"][:, 1] < 0)))
EYE = np.array([0.054, -0.150, 0.856])


# -------------------------------------------------------------------- poses ---
cam = Cam(44.0, 64.0)
WR_REST, EL_REST = np.array([0.152, -0.255, 0.545]), np.array([0.290, -0.030, 0.465])
SG_REST = np.array([0.0, -0.325, 0.570])
PRAY_W, PRAY_E = np.array([0.034, -0.255, 0.480]), np.array([0.235, -0.060, 0.405])
VIEW_YAW = {0: 0.0, 45: -10.0, 90: -20.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 20.0, 315: 10.0}      # the hood turns a little to the picture, so its mouth shows


def px_up(n):
    return n * cam.pxz


def base_pose():
    return dict(b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0, rigid=True, h=(0.0, 0.0, 0.0),
                wl=WR_REST.copy(), el=EL_REST.copy(), wr=None, er=None, fdir=(-0.10, -0.30, 1.0), hand=1.0, slv=(0.0, 0.0),
                sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.004, 0.0), lift=0.0,
                feet=((0.066, -0.110, 0.0, 10.0), (-0.066, -0.110, 0.0, -10.0)),
                sg=SG_REST.copy(), sg_px=0, disc=7, cor=1.0, lick=0, glow=0.30, eyes=1, shards=None, fold=0.0, slump=0.0, ground=0, walk=False)


# ---- the cast: 0 the still, 1-2 it draws the eclipse in to the chest, 3 pushes it out with both hands (the corona flares), 4-5 holds, 6 brings it home, 7 the still
A_BZ = [0, 0, -1, 0, 0, 0, 0, 0]
A_PITCH = [0, -3, -6, 7, 6, 4, 1, 0]
A_WR = [None, (0.142, -0.215, 0.570), (0.134, -0.170, 0.580), (0.166, -0.430, 0.625), (0.166, -0.425, 0.621), (0.158, -0.365, 0.592), (0.154, -0.295, 0.556), None]
A_EL = [None, (0.298, 0.010, 0.475), (0.305, 0.050, 0.485), (0.225, -0.200, 0.545), (0.226, -0.196, 0.542), (0.248, -0.130, 0.507), (0.275, -0.055, 0.475), None]
A_SG = [None, (0, -0.285, 0.595), (0, -0.245, 0.610), (0, -0.520, 0.680), (0, -0.515, 0.676), (0, -0.445, 0.635), (0, -0.365, 0.588), None]
A_DISC = [7, 7, 7, 9, 9, 7, 7, 7]
A_COR = [1.0, 0.6, 0.4, 3.0, 2.2, 1.6, 1.0, 1.0]
A_FLARE = [0, -0.02, -0.03, 0.08, 0.06, 0.03, 0.0, 0]
A_SLV = [0, -0.02, -0.03, 0.07, 0.05, 0.02, 0.0, 0]
A_GLOW = [0.30, 0.35, 0.45, 1.1, 0.8, 0.5, 0.35, 0.30]


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        C.update(b=(0, 0, px_up(up)), sg_px=[0, 0, -1, -1, 0, 0, 1, 1][f], lick=f,
                 sway=(0.012 * math.sin(ph - 0.8), 0.006 * math.sin(ph - 1.6)), flut=(0.006, ph), slv=(0.012 * math.sin(ph - 1.2), 0.008 * math.sin(ph - 0.6)))
    elif anim == "walk":
        bob = [0, -1, -1, 0, 0, -1, -1, 0][f]
        C.update(b=(0.0, -0.008, px_up(bob)), pitch=2.5, lick=f, sg_px=[0, 1, 0, 0, 0, 1, 0, 0][f],
                 sway=(-0.018 * math.sin(ph - 0.7), 0.030 + 0.010 * math.cos(2 * ph - 0.6)),
                 knee=(0.040 * max(0.0, math.cos(ph - 0.5)), 0.040 * max(0.0, -math.cos(ph - 0.5))), flut=(0.009, 2 * ph), lift=0.4 + 0.4 * math.cos(2 * ph - 1.0),
                 feet=((0.066, -0.055 * c - 0.075, 0.022 * max(0.0, -s), 10.0), (-0.066, 0.055 * c - 0.075, 0.022 * max(0.0, s), -10.0)),
                 slv=(0.016 + 0.010 * math.cos(2 * ph - 1.0), -0.012 * math.sin(ph - 0.9)))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], wl=np.array(A_WR[i]), el=np.array(A_EL[i]), sg=np.array(A_SG[i], dtype=float), disc=A_DISC[i], cor=A_COR[i],
                 lick=i, flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.004 + 0.04 * abs(A_FLARE[i]), ph * 2), slv=(A_SLV[i], 0.0), glow=A_GLOW[i],
                 eyes=2 if i in (2, 3, 4) else 1)
    elif anim == "death":
        # 1 the hands fly apart and the eclipse, its light gone, drops; 2 it breaks on the floor; the knees go; 3-5 the robe folds down over it; 6 = 7 the heap
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0)
        C.update(rigid=i < 2, fold=[0, 0, 0.16, 0.42, 0.70, 0.93, 1, 1][i], slump=[0, 0, 0.10, 0.35, 0.65, 0.92, 1, 1][i],
                 pitch=[0, -6, 0, 0, 0, 0, 0, 0][i], disc=7 if i == 1 else 0, cor=0.2, sg=np.array((0, -0.345, 0.250)), shards={2: 0, 3: 1}.get(i), glow=0.0, eyes=[1, 2, -1, -2, -2, -2, -2, -2][i],
                 wl=np.array([None, (0.300, -0.225, 0.650), (0.290, -0.210, 0.480), (0.305, -0.200, 0.280), (0.335, -0.190, 0.130), (0.360, -0.170, 0.060), (0.365, -0.165, 0.045), (0.365, -0.165, 0.045)][i], dtype=float),
                 el=np.array([None, (0.300, -0.020, 0.520), (0.295, -0.010, 0.450), (0.285, 0.000, 0.330), (0.270, 0.010, 0.200), (0.255, 0.020, 0.105), (0.255, 0.020, 0.085), (0.255, 0.020, 0.085)][i], dtype=float),
                 fdir=[None, (0.35, -0.30, 1.0), (0.2, -0.7, 0.2), (0.1, -0.8, -0.5), (0.1, -1, -0.3), (0.1, -1, 0), (0.1, -1, 0), (0.1, -1, 0)][i],
                 hand=[1, 1, 1, 0.7, 0.3, 0.0, 0.0, 0.0][i], slv=([0, 0, 0, 0, 0, 0, 0, 0][i], 0.0))
    elif anim == "pray":        # the way in: it walks in praying, then the eclipse is born between its hands
        i = int(f)
        pray = dict(wl=PRAY_W.copy(), el=PRAY_E.copy(), fdir=(-0.06, -0.10, 1.0), disc=0, cor=0.0, glow=0.0, eyes=-3, h=(0.0, 60.0, 0.0))
        if i <= 7:
            C = channels("walk", i)
            C.update(pray)
            C["pitch"] = 5.0
        elif i <= 13:
            part_ = [0.0, 0.16, 0.36, 0.62, 0.62, 0.62][i - 8]
            C.update(pray)
            C.update(wl=lerp(PRAY_W, WR_REST, part_), el=lerp(PRAY_E, EL_REST, part_), pitch=2.0, sg=SG_REST - (0, 0, 0.012),
                     disc=[0, 2, 4, 7, 7, 7][i - 8], cor=[0, 0, 0, 0, -1, 3.4][i - 8], glow=[0, 0, 0, 0, 0.35, 1.3][i - 8], lick=i)
        elif i == 14:
            C.update(h=(0.0, 22.0, 0.0), eyes=-3, cor=2.6, glow=1.0, lick=6, wl=lerp(PRAY_W, WR_REST, 0.8), el=lerp(PRAY_E, EL_REST, 0.8), pitch=1.0)
        elif i == 15:
            C.update(eyes=2, cor=2.0, glow=0.7, lick=7, wl=WR_REST - (0.010, 0, 0))
        elif i == 16:
            C.update(cor=1.0, glow=0.4, lick=7)
        else:
            return channels("idle", 0)
    return C


# ---- THE WALKING CAST (walk_attack): from the belt up it IS the attack, frame for frame; under it the walk's skirt and feet, a
# shorter step. The body rides a bob in whole pixels: the frame is cast with the body where the attack has it and the ground raised by
# the bob; the finished picture is then moved down by it, so the upper body comes out as the attack's own pixels, a row lower.
WA_UP = [0, 1, 0, 0, 0, 1, 0, 0]


def walk_under(C, f):
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    z0 = px_up(WA_UP[f])
    sx, sy = C["sway"]
    C.update(walk=True, ground=WA_UP[f], feet=((0.066, -0.110 - 0.040 * c, z0 + 0.020 * max(0.0, -s), 10.0), (-0.066, -0.110 + 0.040 * c, z0 + 0.020 * max(0.0, s), -10.0)),
             sway=(sx - 0.018 * math.sin(ph - 0.7), sy + 0.006 + 0.010 * math.cos(2 * ph - 0.6)),
             knee=(0.034 * max(0.0, math.cos(ph - 0.5)), 0.034 * max(0.0, -math.cos(ph - 0.5))), flut=(max(C["flut"][0], 0.009), C["flut"][1]), lift=0.12 * (1 + math.cos(2 * ph - 1.0)))
    return C


FOLD_W = 0.095            # the height the waist folds down to
HEAP_BACK = 0.030


def pose(anim, f, deg):
    C = walk_under(channels("attack", f), f) if anim == "walk_attack" else channels(anim, f)
    ROOT = R4(rot("z", deg))
    q = C["fold"]
    drop = q * (Z_WAIST - FOLD_W)
    B = T(C["b"]) @ T((0, 0, -drop)) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ np.diag([1, 1, 1 - 0.62 * q, 1]) @ T((0, 0, -Z_WAIST))
    hy, hp, hr = C["h"]
    if C["rigid"]:          # the hood keeps its orientation and moves in whole pixels
        d = xform(ROOT, xform(B, NECK)) - xform(ROOT, NECK)
        dx, dy = round(d[0] * cam.s), round(float(d @ UPV) * cam.s)
        HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(NECK) @ R4(ypr(hy + VIEW_YAW[deg], hp, hr)) @ T(-NECK)
    else:
        sl = C["slump"]
        HW = ROOT @ T(xform(B, NECK) + np.array([0.040, 0.020, -0.020]) * sl) @ R4(ypr(VIEW_YAW[deg] * (1 - sl) + 46 * sl, 24 * sl, 20 * sl)) @ np.diag([1 + 0.14 * sl, 1 + 0.14 * sl, 1 - 0.50 * sl, 1]) @ T(-NECK)
    W = np.zeros((rig.nv, 3))
    gz = px_up(C["ground"])
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in ("hood", "lip_l", "lip_r", "dark", "peak"):
            W[p["sl"]] = xform(HW, V)
            continue
        if n == "skirt":
            h01 = np.clip(V[:, 2] / (Z_WAIST + 0.030), 0, 1)
            w, low = h01 ** 1.3, (1.0 - h01) ** 1.5
            P = V + w[:, None] * (xform(B, V) - V)
            P[:, 2] += (1.0 - w) * gz
            amp, fph = C["flut"]
            P[:, 0] += low * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            P[:, 1] += low * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph + 0.8))
            P[:, :2] *= (1.0 + low * C["flare"])[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.20) / 0.15) ** 2)
                P[:, 1] -= k * bump
                P[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            P[:, 2] += low * np.clip(-np.cos(SK_A), 0, 1) * C["lift"] * 0.026
            if q > 0:          # the cloth folds down on itself: it bulges out, and lies in soft ridges
                P[:, :2] *= (1.0 + q * (0.26 * np.sin(np.pi * np.clip(h01 * 1.15, 0, 1)) + 0.20 + 0.08 * np.sin(5 * SK_A + 0.7)))[:, None]
                P[:, 2] += q * 0.026 * np.sin(4 * SK_A + 1.9) * h01 * (1 - h01) * 4
            P[:, 2] = np.maximum(P[:, 2], 0.004 + gz)
            Vr = P
        elif n[:4] == "foot":
            x, y, z, toe = C["feet"][0 if n == "foot_l" else 1]
            Vr = xform(T((x, y, z)) @ R4(rot("z", toe)), V * max(1.0 - 2.4 * q, 0.0))
        elif n in ("torso", "mantle"):
            Vr = xform(B, V)
            if n == "mantle" and q > 0:
                Vr[:, :2] *= 1.0 + 0.10 * q
        else:
            s_ = n[-1]
            sg = 1.0 if s_ == "l" else -1.0
            mir = np.array([sg, 1.0, 1.0])
            up = lambda P: P if q > 0 else xform(B, P)        # folding, the hands are given in the root's own space
            sh = xform(B, SHO * mir)
            el, wr = up(C["el"] * mir), up(C["wl"] * mir)
            du, df = el - sh, wr - el
            if n[:3] == "arm":
                Vr = xform(T(sh) @ R4(aim((0, 0, -1), (0, -1, 0), du, (0, -1, 0.3))) @ np.diag([1.0, 1.0, float(np.linalg.norm(du)) / UP_L, 1.0]), V)
            elif n[:4] in ("fore", "cuff"):
                V = V.copy()
                e = np.clip(-V[:, 1] / 0.18, 0.0, 1.0) * np.clip(V[:, 2] / 0.10, 0.0, 1.0)
                V[:, 2] -= e * C["slv"][0]
                V[:, 0] += e * C["slv"][1]
                Vr = xform(T(el) @ R4(aim((0, 0, 1), (0, -1, 0), df, (0, 0, -1))) @ np.diag([1.0, 1.0, min(max(float(np.linalg.norm(df)) / FORE_L, 0.6), 1.35), 1.0]), V)
            else:
                k = max(C["hand"], 1e-3)
                fd = B[:3, :3] @ (np.array(C["fdir"], dtype=float) * mir)
                Vr = xform(T(wr) @ R4(aim((0, 0, 1), (0, -1, 0), fd, (-1.0 * sg, -0.35, 0.0))) @ np.diag([k, k, k, 1.0]), V)
            if q > 0:          # an empty sleeve lies flat on what is under it
                z = Vr[:, 2]
                Vr[:, 2] = np.where(z < 0.012, 0.012 + 0.10 * (z - 0.012) * (1 - q), z)
        if q > 0:
            Vr = Vr + (0, HEAP_BACK * q, 0)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.003)
        W[p["sl"]] = xform(ROOT, Vr)
    if q > 0:
        for n in ("hood", "lip_l", "lip_r", "dark", "peak"):
            W[PARTS[PN[n]]["sl"]] += xform(ROOT, (0, HEAP_BACK * q, 0))
        over = (BOT_ROW - 0.05 - cam.ay) / cam.s + float((W @ UPV).min())      # facing the viewer the heap would lie below the ground row: it goes up the picture
        slide = max(-over, 0.0) / math.sin(ELEV)
        W[:, 1] += slide
    else:
        slide = 0.0
        over = (BOT_ROW - 0.05 - cam.ay - C["ground"]) / cam.s + W @ UPV
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    RB = ROOT @ B
    return dict(W=W, C=C, deg=deg, sig=xform(RB, C["sg"]) + np.array([0, 0, px_up(C["sg_px"])]) if anim != "death" or f == 0 else xform(ROOT, C["sg"]) + np.array([0, slide, 0]),
                eyes=(xform(HW, EYE * (-1, 1, 1)), xform(HW, EYE)), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), emb=W[EMB_V], floor=xform(ROOT, (0, -0.30, 0.0)) + np.array([0, slide, 0]))


def fit():
    """In the s still the hood's peak lands on row TOP_ROW + 1 and the hem on row BOT_ROW - 1 (the outline takes a row each way)."""
    global cam
    for _ in range(3):
        W = pose("idle", 0, 0)["W"]
        h = W @ UPV
        top, bot = max(float(h[PARTS[PN[n]]["sl"]].max()) for n in ("hood", "peak")), float(h.min())
        s = (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)
        cam = Cam(s, TOP_ROW + 1 - 0.25 + s * top)


fit()
AY0 = cam.ay
print(f"[{UNIT}] model: {len(PARTS)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit, origin row {cam.ay:.2f}")

# --------------------------------------------------------------- the picture ---
EYE_PLAN = {}


def eye_plan(P):
    """The two eyes as this view shows them: (offset in px from the pair's left edge, y, kind): g gold, v violet, w / u their hot hearts."""
    if float(P["fwd"] @ VIEW) < 0.15:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])      # its right (gold), its left (violet)
    sp = abs(ax - bx)
    if sp >= 4.0:
        return dict(w=6, px=[(0, 0, "g"), (1, 0, "g"), (1, 1, "w"), (4, 0, "v"), (5, 0, "v"), (4, 1, "u")])
    if sp >= 2.2:
        if P["fwd"][0] > 0:      # it looks to the picture's right: its right eye, the gold one, is the near one
            return dict(w=5, px=[(0, 0, "g"), (1, 0, "g"), (1, 1, "w"), (4, 0, "v"), (4, 1, "u")])
        return dict(w=5, px=[(0, 0, "g"), (0, 1, "w"), (3, 0, "v"), (4, 0, "v"), (3, 1, "u")])
    return dict(w=1, px=[(0, 0, "g" if P["fwd"][0] > 0 else "v"), (0, 1, "g" if P["fwd"][0] > 0 else "v")])


def eye_corner(P, plan):
    (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    return int(math.floor(0.5 * (ax + bx) - 0.5 * plan["w"] + 0.5 + 1e-6)) + plan.get("dx", 0), int(math.floor(0.5 * (ay + by)))


def eye_seat(P, S):
    """Slide the pair sideways, once per view, to where the most of it stands in the black of the still's own opening."""
    plan = EYE_PLAN[P["deg"]]
    if plan:
        x0, y0 = eye_corner(P, plan)
        void = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] == RI["void"]
        score = lambda d: sum(2 * void(x0 + d + x, y0 + y) + 0.5 * void(x0 + d + x - 1, y0 + y) + 0.5 * void(x0 + d + x + 1, y0 + y) for x, y, _k in plan["px"]) - 0.3 * abs(d)
        plan["dx"] = max(range(-4, 5), key=score)


def eclipse(P):
    """-> (disc mask, corona map: 0 none, 1 gold, 2 hot, 3 low), in the whole cell."""
    C = P["C"]
    disc, cor = np.zeros((CELL, CELL), dtype=bool), np.zeros((CELL, CELL), dtype=np.int8)
    d, k = C["disc"], C["cor"]
    if not d:
        return disc, cor
    px, py = cam.project(P["sig"])
    cells_ = DISC.get(d) or {(0, 0), (1, 0), (0, 1), (1, 1)}
    x0, y0 = int(math.floor(px - 0.5 * d + 0.5 + 1e-6)), int(math.floor(py - 0.5 * d + 0.5 + 1e-6))
    for i, j in cells_:
        disc[y0 + j, x0 + i] = True
    if k == 0:
        return disc, cor
    ringm = grow(disc) & ~disc
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    cx, cy = x0 + 0.5 * (d - 1), y0 + 0.5 * (d - 1)
    if k < 0:                # the first thin line of light, along its left edge
        cor[ringm & (xx < cx - 1.4)] = 2
        return disc, cor
    cor[ringm] = 1
    cor[ringm & ((xx - cx) + (yy - cy) < -1.0)] = 2          # hot towards the upper left
    if 0 < k < 0.3:          # it has gone out: a dull rim
        cor[ringm] = 3
        return disc, cor
    if k < 1:                # drawn in: only the thin rim, and it is low
        cor[ringm & ((xx - cx) + (yy - cy) > 2.0)] = 3
        return disc, cor
    if k >= 2:
        r2 = grow(ringm | disc, N8) & ~disc & ~ringm
        cor[r2 & ((np.abs(xx - cx) + np.abs(yy - cy)) < 0.5 * d + 4.2)] = 1
    reach = 0.5 * d + 1 + (1 if k >= 2 else 0)
    for n, (dx, dy) in enumerate(LICK):
        diag = dx and dy
        w_ = math.cos(2 * math.pi * (n * 3 + C["lick"]) / 8.0)
        m = int(round((1.3 + 1.1 * w_) if k < 1.5 else (1.4 if diag else 2.6) if k < 2.5 else (3.0 if diag else 5.0)))      # the flare is even all round
        if diag and k < 1.5:
            m = min(m, 1)
        for q in range(1, m + 1):
            rr = (reach - 0.5) * (0.74 if diag else 1.0) + q * (0.8 if diag else 1.0)
            x, y = int(math.floor(cx + dx * rr + 0.5)), int(math.floor(cy + dy * rr + 0.5))
            if 3 < x < CELL - 4 and 3 < y < CELL - 4 and not disc[y, x] and cor[y, x] == 0:
                cor[y, x] = 1 if q <= max(1, m - 1) else 3
    return disc, cor


_SH = [["....G..........G....", ".........G..........", "...GG.........GG....", "..G###..GG...###G...", ".G####.G##G..####G..", ".G###...##....###G..", "..##...........##..."],
       ["....................", "....................", "....................", ".GG..............GG.", "G###.....GG.....###G", "####....G##.....####", ".##......#.......##."]]
SHARDS = [[(x - 10, y - 5, 1 if c == "#" else 2) for y, r_ in enumerate(rows) for x, c in enumerate(r_) if c != "."] for rows in _SH]      # from where it strikes


def paint(B, P, prev=None):
    C = P["C"]
    S = rig.shade(B, prev, rigid=("hood", "peak") if C["rigid"] else (), glow=(P["sig"], C["glow"], 0.42) if C["disc"] else None)
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    deg = P["deg"]
    if C["glow"] > 0.6:              # the flare throws gold on the hands and on the edges that face it
        img[S["near"] & solid & (reg == RI["skin"])] = C_HOT
        img[S["near"] & solid & (S["lit_e"] | S["far_e"])] = C_GOLDL
    # ---- the emblem on the back
    if deg in EMBLEM and C["fold"] == 0:
        rows = EMBLEM[deg]
        ex, ey = cam.project(P["emb"])
        x0, y0 = int(math.floor(ex - 0.5 * len(rows[0]) + 0.5)) + EMB_DX[deg], int(math.floor(ey - 0.5 * len(rows) + 0.5))
        key = {"g": C_GOLD, "G": C_GOLDL, "d": C_GOLDD, "n": C_NIGHT, "m": C_MOON}
        for j, r_ in enumerate(rows):
            for i, ch in enumerate(r_):
                x, y = x0 + i, y0 + j
                if ch != "." and solid[y, x] and g[y, x] == rig.gi("skirt"):
                    img[y, x] = key[ch]
    # ---- the eyes
    plan = EYE_PLAN.get(deg)
    if plan and C["eyes"] > -2:
        x0, y0 = eye_corner(P, plan)
        for dx, dy, k in plan["px"]:
            x, y = x0 + dx, y0 + dy
            if solid[y, x] and reg[y, x] == RI["void"]:
                if C["eyes"] < 0:
                    img[y, x] = {"g": C_LOW, "w": C_LOW, "v": rig.ci("4c1d95"), "u": rig.ci("4c1d95")}[k] if dy else C_VOID
                else:
                    img[y, x] = {"g": C_EYE_G, "w": C_HOT, "v": C_EYE_V, "u": C_EYE_VH}[k] if C["eyes"] < 2 else {"g": C_HOT, "w": C_HOT, "v": C_EYE_VH, "u": C_EYE_VH}[k]
    # ---- the eclipse, by its depth; then the outline
    disc, cor = eclipse(P)
    sd = 6.0 - float(P["sig"] @ VIEW) - 0.06
    hid = solid & (B["dep"] < sd)
    ringm = ~solid & grow(solid)
    hid |= ringm & grow(hid) & ~grow(solid & ~hid)
    disc, cor = disc & ~hid, np.where(hid, 0, cor)
    img[ringm] = C_OUT
    lit = cor > 0
    halo = grow(lit | disc) & ~lit & ~disc & ~hid
    img[halo] = np.where(lit.any(), C_RIMG, C_OUT)
    img[disc] = C_DISC
    for k, col in ((1, C_COR), (2, C_HOT), (3, C_LOW)):
        img[cor == k] = col
    # ---- the broken pieces on the floor (death)
    if C["shards"] is not None:
        fx, fy = cam.project(P["floor"])
        fx, fy = int(math.floor(fx)), min(int(math.floor(fy)), BOT_ROW - 3)
        m = np.zeros((CELL, CELL), dtype=np.int8)
        hides = solid & (B["dep"] < 6.0 - float(P["floor"] @ VIEW) - 0.02)
        for dx, dy, k in SHARDS[C["shards"]]:
            m[fy + dy, fx + dx] = k
        m[hides] = 0
        edge = grow(m > 0) & (m == 0) & ~hides
        edge[BOT_ROW + 1:] = False
        img[edge] = C_OUT
        img[m == 1], img[m == 2] = C_VOID, C_GOLD
    img[:1], img[-1:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None],
                          disc[..., None] * 1.0, cor[..., None] / 3.0, np.full(solid.shape + (1,), C["glow"] + C["eyes"])], -1)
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

# ---- the way in: s only, 18 frames; the last one is the still
PRAY_N, pray = 18, []
if ENTER_ONLY or not PARTIAL:
    seat(0)
    bufs = []
    for f in range(PRAY_N):
        P = pose("pray", f, 0)
        bufs.append((rig.cast(P["W"], cam, decals), P))
    state = None
    for _pass in range(2):
        pray = []
        for f in range(PRAY_N):
            if _pass and f == 0:
                state = loop_state
            if f in (14, 15):
                state = None
            img, state, _r = paint(*bufs[f], state)
            if f == 7:
                loop_state = state
            pray.append(img)
    if "s" in IDLE0:
        pray[-1] = IDLE0["s"][0].copy()
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_pray.png"), np.concatenate([to_rgba(im, PAL) for im in pray], 1))
    k_ = [big(flat(to_rgba(im, PAL)[10:78, 12:68], FLOORS[0]), 3) for im in pray]
    save_rgba(os.path.join(OUT, "enter", "pray_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 6], 1) for i in range(0, PRAY_N, 6)], 0))

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + pray for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in list(cells.items()) + [(("s", "pray", i), im) for i, im in enumerate(pray)]:
    ys, xs = np.nonzero(im >= 0)
    if a_ == "idle" and f_ == 0:
        print(f"[{UNIT}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > BOT_ROW:
        print(f"[{UNIT}] WARNING {d_} {a_} {f_}: L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
if ENTER_ONLY:
    sys.stdout.flush()
    os._exit(0)
if not QUICK:
    for a in ANIMS:
        fl = {d: flicker(cells, refs, d, a) for d, _ in DIRS}
        print(f"[flicker] {a:11s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))
    if "walk_attack" in ANIMS and "attack" in ANIMS:
        belt = 50
        print("[walk_attack] px differing from the attack moved down by the bob, above row 50 / below: " + "  ".join(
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
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=" + FLOORS[0], "--anims=" + ",".join(ALL_ANIMS), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip()[-300:])
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
