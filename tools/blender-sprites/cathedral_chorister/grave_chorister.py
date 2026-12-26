"""Grave Chorister -- a dead choirboy's shroud, still singing: the ranged ghost of the Fallen Cathedral, a Blender-built,
Blender-animated monster drawn as hard pixel art in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/cathedral_chorister/grave_chorister.py        (or ./run.sh)

This file began as a copy of the approved Imp (../vault_imp/imp.py), which it redrew byte for byte (48 of 48) before anything was
changed; nothing of the Imp's body is left. The camera, light, ray cast, per-pixel decision and export are the roster's (raycore.py).

WHO IT IS  It hovers: no legs. A small round head on one side under a pale hood, a gaunt dead face with two round black eyes and a tall
  black mouth; the rags of a white choir collar; a torn shroud that frays into the dark and never touches the floor; long limp sleeves, the
  left one empty over the hand. In the RIGHT hand a little dish with a stub of yellow candle whose flame burns cold blue.

WHAT KEEPS IT STILL  The head is rigid in a clip: one orientation a pose, moved in whole pixels. The face is a stamp, laid out once per
  view, that rides on the head; only the mouth's height changes, a row at a time. The flame is four drawn shapes on the wick. The tears
  and the frayed end belong to the cloth's own rest space.

CLIPS  8 frames each. idle: sways, the mouth opens and closes. walk: leans, streams behind. attack: 1, 2 draws itself in; 3 throws the head
  back, the mouth as wide as it goes; 4, 5 held; 7 the still. death: the flame goes out, the shroud drops empty, the candle beside it.
  out/enter/grave_chorister_s_rise.png: 16 frames of 80 x 80, anchor (40, 72): it floats up through the floor (nothing below row 72).

Options (after --):  --quick (stills only)   --dirs se,ne   --anims idle,walk   --enter-only   --no-gif   --out <dir>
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
import raycore                 # noqa: E402
from raycore import *          # noqa: E402,F401,F403

raycore.FLOORS = FLOORS = ("202030", "304050", "301020", "304030", "504030")      # the cathedral's floors, as the brief samples them
T0 = time.time()
UNIT = "grave_chorister"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
CELL, GROUND = 80, 72
TOP_ROW, BOT_ROW = 21, 66      # the top of the hood, and the lowest tip of the shroud (6 px above the ground row), in the s still: 46 px

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "cloth":  ("5d657d", "8b93a7", "c3cce0", "eef3ff", "eef3ff"),
    "fray":   ("343a4e", "5d657d", "8b93a7", "c3cce0", "c3cce0"),
    "hood":   ("5d657d", "8b93a7", "c3cce0", "eef3ff", "eef3ff"),
    "collar": ("8b93a7", "c3cce0", "eef3ff", "eef3ff", "ffffff"),
    "face":   ("737b93", "a7afc4", "c3cce0", "d6ddec", "d6ddec"),
    "pleat":  ("5d657d", "737b93", "8b93a7", "a7afc4", "a7afc4"),
    "hand":   ("5d657d", "a7afc4", "d6ddec", "eef3ff", "eef3ff"),
    "inside": ("3d465e",) * 5,
    "void":   ("0d1018",) * 5,
    "dish":   ("4a3c26", "6d5933", "8f7645", "ab9160", "ab9160"),
    "wax":    ("b9822f", "f0c25a", "f0c25a", "ffe6a3", "ffe6a3"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("cloth", "cloth", 1.0, -0.06, 0.34, 0.80, 1, True),
    ("fray", "fray", 1.0, -0.06, 0.34, 0.80, 1, False),
    ("hood", "hood", 1.0, -0.02, 0.36, 0.78, 1, False),
    ("sleeve", "cloth", 1.05, -0.02, 0.34, 0.80, 1, False),
    ("collar", "collar", 1.35, 0.00, 0.34, 0.74, 0, False),
    ("face", "face", 1.2, 0.05, 0.50, 0.86, 0, False),
    ("pleat", "pleat", 1.2, 0.00, 0.34, 0.74, 0, False),
    ("seam", "pleat", 1.3, 0.10, 0.40, 0.80, 0, False),
    ("hand", "hand", 1.8, -0.10, 0.30, 0.80, 0, False),
    ("inside", "inside", 0.9, 0, 9, 9, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("dish", "dish", 2.0, -0.20, 0.30, 0.80, 0, False),
    ("wax", "wax", 2.2, -0.05, 0.40, 0.75, 0, False),
]
GROUPS = ["", "shroud", "collar", "hood", "face", "sl_l", "sl_r", "hand_r", "dish", "wax"]
rig = Rig("10131d", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_VOID, C_SOCK, C_CHEEK, C_TEAR = rig.ci("0d1018"), rig.ci("343a4e"), rig.ci("8b93a7"), rig.ci("343a4e")
C_RIM, C_DEEP, C_FAR = rig.ci("eef3ff"), rig.ci("5d657d"), rig.ci("737b93")
C_FL = {k: rig.ci(v) for k, v in dict(o="3f6fd0", m="7db4ff", c="cfe4ff", h="ffffff", s="5d657d").items()}
C_GLOW = rig.ci("a9c8ff")

# ------------------------------------------------------------------- parts ----
NECK = np.array([0.0, -0.020, 0.880])
CHEST = np.array([0.0, 0.0, 0.700])          # what the body leans about
SHO = np.array([0.135, 0.000, 0.800])

# ---- the shroud: thin shoulders, nothing inside it, four ragged tips
SH_NU, SH_NV, SH_TOP = 144, 26, 0.905
TIPS = [(8, 0.000, 30), (74, 0.120, 24), (122, 0.020, 30), (190, 0.090, 26), (244, 0.010, 30), (312, 0.140, 24)]


def hem_z(a):
    d, z = math.degrees(a), 0.330
    for c, zt, w in TIPS:
        e = abs((d - c + 180) % 360 - 180) / w
        if e < 1:
            z = min(z, zt + (0.330 - zt) * e ** 1.1)
    return z + 0.018 * math.sin(11 * a)


def shroud_fn(u, v):
    a = 2 * math.pi * u
    z = SH_TOP - (SH_TOP - hem_z(a)) * v
    q = [0.0, 0.05, 0.13, 0.30, 0.50, 0.72, 0.90, 1.0]
    t = (SH_TOP - z) / SH_TOP
    rx = float(np.interp(t, q, [0.060, 0.120, 0.172, 0.158, 0.150, 0.150, 0.118, 0.080]))
    ry = float(np.interp(t, q, [0.060, 0.088, 0.112, 0.118, 0.122, 0.124, 0.100, 0.070]))
    fold = 1.0 + (0.010 + 0.085 * t) * math.cos(8 * a + 0.4) + 0.035 * t * math.cos(5 * a + 1.3)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.060 * t ** 2.2, z)


SH_A = np.array([2 * math.pi * (i / SH_NU) for _ in range(SH_NV + 1) for i in range(SH_NU)])
rig.part("shroud", band(shroud_fn, SH_NU, SH_NV), "cloth", "inside", group="shroud", center=lambda p: (0.0, 0.060 * max((SH_TOP - p[2]) / SH_TOP, 0) ** 2.2, p[2]))
_rest = rig.parts[-1]["R"]
_rest[:] = np.stack([SH_A, np.zeros(len(SH_A)), _rest[:, 2]], 1)          # its rest space: the angle round it, and the height


# ---- what is left of the choir collar: a pleated ring, torn open on its left, one rag of it hanging down in front
def collar_fn(u, v):
    a = 2 * math.pi * u
    pl = 0.5 + 0.5 * math.cos(11 * a)
    r = 0.070 + v * (0.112 + 0.020 * pl)
    low = 0.905 - v * (0.050 + 0.014 * pl)
    d = abs((math.degrees(a) - 62 + 180) % 360 - 180)
    if d < 26:                                    # the tear
        r = 0.070 + (r - 0.070) * (0.25 + 0.75 * (d / 26) ** 2)
    e = abs((math.degrees(a) - 338 + 180) % 360 - 180)
    if e < 15:                                    # the rag
        low -= v ** 2 * 0.120 * (1 - (e / 15) ** 2)
    return (r * math.sin(a), -r * 0.92 * math.cos(a), low)


rig.part("collar", band(collar_fn, 132, 5), "collar", "inside", group="collar", center=lambda p: (0.0, 0.0, 0.70), caster=False)

# ---- the head, small and round, the cloth pulled over it like a hood; a sunken face
_HOOD = [  # z, rx, ry, cy
    (0.840, 0.110, 0.104, -0.006), (0.880, 0.128, 0.122, -0.016), (0.940, 0.144, 0.142, -0.026), (1.000, 0.153, 0.150, -0.030), (1.060, 0.148, 0.148, -0.024),
    (1.115, 0.120, 0.130, -0.004), (1.165, 0.080, 0.094, 0.018), (1.210, 0.044, 0.056, 0.042), (1.250, 0.020, 0.026, 0.060), (1.268, 0.003, 0.004, 0.068)]
OPEN_Z, OPEN_W, HOOD_NU = (0.848, 1.140), 0.122, 56


def open_w(z):
    t = (z - OPEN_Z[0]) / (OPEN_Z[1] - OPEN_Z[0])
    return 0.0 if t <= 0 or t >= 1 else OPEN_W * ((t / 0.40) ** 0.6 if t < 0.40 else (1.0 - ((t - 0.40) / 0.60) ** 2.2) ** 0.6)


_rows = catmull(_HOOD, 6)


def _hood_pt(row, a):
    z, rx, ry, cy = row
    return (rx * math.sin(a), cy - ry * math.cos(a) - 0.014 * max(math.cos(a), 0.0) ** 6, z)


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
rig.part("hood", (_V, _F), "hood", "inside", group="hood", center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _HOOD], [r[3] for r in _HOOD])), p[2]))
rig.part("face", superellipsoid(0.254, 0.200, 0.330, U=20, V=12, c=(0.0, -0.062, 0.992)), "face", group="face", caster=False)


# ---- the sleeves: laid along the arm anew in every pose, the cloth under the arm hanging straight down
SL_NS, SL_NU = 16, 20
SL_W = dict(l=dict(r=[0.060, 0.056, 0.058, 0.066, 0.076], sag=[0.0, 0.02, 0.05, 0.10, 0.16]), r=dict(r=[0.060, 0.054, 0.052, 0.062, 0.078], sag=[0.0, 0.02, 0.05, 0.11, 0.19]))


def sleeve_verts(S, E, W, side, flare=1.0, wave=0.0, pull=(0.0, 0.0, 0.0), sag=1.0):
    """Shoulder, elbow, wrist -> the sleeve's rings; pull: which way the hanging cloth is dragged."""
    pts = np.array(catmull([tuple(S), tuple(E), tuple(W)], SL_NS // 2))
    k = SL_W[side]
    out = []
    hang = unitv(np.array([0, 0, -1.0]) + np.array(pull, dtype=float))
    for i, p in enumerate(pts):
        s = i / SL_NS
        t = unitv(pts[min(i + 1, SL_NS)] - pts[max(i - 1, 0)])
        sd = np.cross(t, (0, 0, 1.0))
        sd = unitv(sd) if np.linalg.norm(sd) > 0.12 else np.array([1.0, 0, 0])
        nm = np.cross(sd, t)
        r = float(np.interp(s, [0, 0.25, 0.5, 0.75, 1], k["r"])) * (1 + (flare - 1) * s)
        g = float(np.interp(s, [0, 0.25, 0.5, 0.75, 1], k["sag"]))
        for j in range(SL_NU):
            a = 2 * math.pi * j / SL_NU
            c, q = math.cos(a), math.sin(a)
            rag = 1.0 + 0.30 * math.sin(3.0 * a + 1.0 + (2.0 if side == "l" else 0.0)) * (s > 0.97)
            low = max(-q, 0.0) ** 1.3 * g * rag * flare * sag
            out.append(p + sd * r * c * (1 - 0.35 * s * max(-q, 0)) + nm * r * q + hang * low + sd * wave * s * s * 0.03 * max(-q, 0))
    return np.array(out)


SL_F = [(i * SL_NU + j, i * SL_NU + (j + 1) % SL_NU, (i + 1) * SL_NU + (j + 1) % SL_NU, (i + 1) * SL_NU + j) for i in range(SL_NS) for j in range(SL_NU)]
WR0, WL0 = np.array([-0.275, -0.215, 0.640]), np.array([0.205, -0.090, 0.420])
ER0, EL0 = np.array([-0.235, -0.010, 0.590]), np.array([0.200, 0.015, 0.610])
for _n, _s, _e, _w in (("l", 1, EL0, WL0), ("r", -1, ER0, WR0)):
    _v = sleeve_verts(SHO * (_s, 1, 1), _e, _w, _n)
    _pp = catmull([tuple(SHO * (_s, 1, 1)), tuple(_e), tuple(_w)], SL_NS // 2)
    _c = np.repeat(np.array(_v).reshape(SL_NS + 1, SL_NU, 3).mean(1), SL_NU, 0)
    rig.part(f"sl_{_n}", (_v, SL_F), "sleeve", "inside", group=f"sl_{_n}", center=path_center(_pp), caster=False,
             rest=np.stack([np.tile(np.arange(SL_NU), SL_NS + 1), np.zeros(len(_v)), np.repeat(np.arange(SL_NS + 1) / SL_NS, SL_NU)], 1))

# ---- the right hand under the dish, the dish, the stub of candle (origin: the middle of the dish, +Z up the candle)
_hand = [superellipsoid(0.070, 0.080, 0.050, U=10, V=6, c=(0.010, 0.035, -0.040))]
_segs = [((0.01, 0.07, -0.04), (0.01, 0.0, -0.04))]
for _k, (_x, _y) in enumerate(((-0.060, -0.030), (-0.018, -0.066), (0.034, -0.060))):
    _p = [(0.010 + _x * 0.3, 0.020 + _y * 0.2, -0.046), (_x, _y, -0.036), (_x * 1.16, _y * 1.16, 0.006)]
    _hand.append(sweep(catmull(_p, 4), 0.0125, seg=6, up=(1, 0, 0)))
    _segs += [(_p[0], _p[1]), (_p[1], _p[2])]
rig.part("hand", merge(*_hand), "hand", group="hand_r", caster=False, center=seg_center(*_segs))
rig.part("dish", tube([(-0.022, 0.030, 0.030), (-0.018, 0.052, 0.052), (0.004, 0.074, 0.074), (0.012, 0.074, 0.074), (0.013, 0.050, 0.050)], seg=16, sub=1), "dish", group="dish", caster=False)
rig.part("wax", tube([(0.004, 0.046, 0.046), (0.028, 0.038, 0.038), (0.120, 0.034, 0.034), (0.132, 0.026, 0.026)], seg=10, sub=1), "wax", group="wax", caster=False)
WICK = np.array([0.0, 0.0, 0.142])
rig.freeze()
PN, PARTS = rig.pn, rig.parts

rig.set_gap(["shroud", "collar"], ["hood", "face"], 0.012)
rig.set_gap("shroud", "collar", 0.012)
rig.set_gap("collar", "shroud", 9.0)
rig.set_gap("hood", "collar", 0.030)
rig.set_gap("face", "hood", 9.0)
rig.set_gap("hood", "face", 9.0)
rig.set_gap(["shroud", "collar", "hood", "face"], ["sl_l", "sl_r", "hand_r", "dish", "wax"], 0.012)
rig.set_gap(["sl_l", "sl_r"], ["shroud", "collar", "hood"], 0.020)
rig.set_gap("sl_r", ["hand_r", "dish", "wax"], 0.004)
rig.set_gap("hand_r", ["dish", "sl_r"], 9.0)
rig.set_gap("dish", ["hand_r", "wax"], 9.0)
rig.set_gap("wax", ["dish", "hand_r"], 9.0)

# tears in the shroud: (angle, height) of the middle, half width in degrees, half height, lean
TEARS = [(330, 0.460, 17, 0.105, 130), (40, 0.330, 14, 0.090, -90), (164, 0.440, 17, 0.110, 120), (216, 0.320, 14, 0.090, -90), (100, 0.400, 15, 0.100, 90), (276, 0.430, 15, 0.090, -110)]


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    m = (pidx == PN["shroud"]) & ~backf
    if m.any():
        a, z = np.degrees(rest[m, 0]), rest[m, 2]
        q = reg[m]
        q[z < 0.300 + 0.040 * np.sin(np.radians(a) * 7 + 1.0) + 0.020 * np.sin(np.radians(a) * 13)] = RI["fray"]
        for c, h, w, hh, lean in TEARS:
            zz = (z - h) / hh
            d = (a - c - lean * (z - h) + 180) % 360 - 180
            q[(np.abs(zz) < 1) & (np.abs(d) < w * np.clip(1 - np.abs(zz), 0, 1) ** 0.8)] = RI["inside"]
        reg[m] = q
    m = (pidx == PN["collar"]) & ~backf
    if m.any():                      # the pleats
        a = np.arctan2(rest[m, 0], -rest[m, 1])
        q = reg[m]
        q[np.cos(11 * a) < -0.45] = RI["pleat"]
        reg[m] = q
    m = (pidx == PN["hood"]) & ~backf
    if m.any():                      # the seam down the back of the hood, and the cloth gathered at the nape
        P_ = rest[m]
        a = np.arctan2(P_[:, 0], -(P_[:, 1] + 0.02))
        q = reg[m]
        q[(np.abs(np.abs(a) - math.pi) * 0.150 < 0.013) & (P_[:, 2] > 0.900) & (P_[:, 2] < 1.200)] = RI["seam"]
        q[(np.abs(np.abs(a) - 2.35 - 1.2 * (P_[:, 2] - 0.95)) * 0.150 < 0.012) & (P_[:, 2] < 1.040)] = RI["seam"]
        reg[m] = q
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(44.0, 66.0)
EYE = np.array([0.054, -0.150, 1.064])
MOUTH = np.array([0.0, -0.160, 0.960])
HEAD0 = (0.0, -14.0, 9.0)                      # the head at rest: bent a little forward, tilted to its left


def px_up(n):
    return n * cam.pxz


def base_pose():
    return dict(b=(0.0, 0.0, 0.0), yaw=0.0, pitch=2.0, roll=0.0, h=HEAD0, rigid=True, wl=WL0.copy(), wr=WR0.copy(), el=EL0.copy(), er=ER0.copy(), pull=(0.0, 0.0, 0.0), flare=1.0, wave=0.0,
                slim=1.0, trail=0.0, sway=0.0, crawl=(0.010, 0.0), rise=0.0, stretch=0.0, mouth=3, eyes=1, flame=0, fsize=1, cave=0.0, candle=None, clip=None, sink=0.0, dish=(0.0, 0.0, 0.0), wide=1.0)


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        C.update(b=(0, 0, px_up(up)), crawl=(0.016, ph), sway=0.022 * s, mouth=[3, 3, 4, 5, 5, 4, 3, 3][f], flame=f % 4, wave=s)
    elif anim == "walk":
        up = [0, 1, 1, 1, 0, 0, -1, 0][f]
        C.update(b=(0, 0, px_up(up)), pitch=15.0, trail=0.120 + 0.016 * math.sin(ph - 1.0), rise=0.030, crawl=(0.022, ph), sway=0.014 * math.sin(ph - 1.2), mouth=[3, 3, 3, 4, 4, 4, 3, 3][f], flame=f % 4, h=(0.0, -12.0, 9.0),
                 pull=(0.0, 0.75, 0.0), wl=np.array([0.215, 0.080 + 0.012 * s, 0.450]), el=np.array([0.205, 0.040, 0.620]), wr=WR0 + (0, -0.030, 0.010), wave=s)
    elif anim == "attack":
        i = f % FRAMES
        if i in (0, 7):
            return channels("idle", 0)
        q = i - 1
        C.update(b=(0, 0, px_up([-1, -2, 1, 1, 1, 0][q])), pitch=[9, 14, -9, -10, -7, -2][q], h=[(0, 2, 7), (0, 12, 5), (0, -40, 5), (0, -42, 5), (0, -34, 6), (0, -20, 8)][q], mouth=[2, 1, 8, 8, 7, 5][q], eyes=[1, 1, 2, 2, 2, 1][q],
                 slim=[0.95, 0.90, 1.06, 1.07, 1.04, 1.0][q], stretch=[-0.02, -0.04, 0.03, 0.03, 0.02, 0.0][q], crawl=(0.012, ph), trail=[0.01, 0.03, -0.03, -0.03, -0.02, 0][q],
                 wr=np.array([(-0.225, -0.235, 0.630), (-0.185, -0.250, 0.640), (-0.370, -0.170, 0.740), (-0.375, -0.165, 0.750), (-0.355, -0.175, 0.720), (-0.300, -0.205, 0.660)][q]),
                 er=np.array([(-0.225, -0.030, 0.590), (-0.215, -0.050, 0.590), (-0.260, -0.010, 0.640), (-0.262, -0.010, 0.645), (-0.255, -0.010, 0.625), (-0.240, -0.010, 0.600)][q]),
                 wl=np.array([(0.190, -0.170, 0.500), (0.120, -0.235, 0.590), (0.370, -0.170, 0.660), (0.375, -0.170, 0.670), (0.345, -0.155, 0.600), (0.240, -0.110, 0.460)][q]),
                 el=np.array([(0.215, 0.000, 0.610), (0.220, -0.030, 0.610), (0.260, -0.010, 0.690), (0.262, -0.010, 0.695), (0.250, 0.000, 0.660), (0.210, 0.010, 0.615)][q]),
                 flare=[1.0, 0.95, 1.12, 1.12, 1.08, 1.0][q], fsize=[1, 0, 2, 2, 2, 1][q], flame=i % 4)
    elif anim == "death":
        i = f % FRAMES
        if i == 0:
            return channels("idle", 0)
        q = [0, 0, 0.12, 0.42, 0.76, 0.96, 1, 1][i]
        C.update(rigid=i < 2, cave=q, mouth=[3, 6, 5, 5, 4, 4, 4, 4][i], eyes=[1, 2, 1, 1, 1, 1, 1, 1][i], fsize=[1, 0, -1, -2, -2, -2, -2, -2][i], h=[HEAD0, (0, -24, 6), (0, 0, 12), (-6, 0, 20), (-10, -14, 28), (-12, -22, 32), (-12, -24, 34), (-12, -24, 34)][i],
                 b=(0, 0, px_up([0, 1, 0, 0, 0, 0, 0, 0][i])), pitch=[2, -4, 3, 3, 2, 0, 0, 0][i], crawl=(0.012, 0.6 * i),
                 wl=np.array([WL0, (0.240, -0.120, 0.450), (0.250, -0.100, 0.330), (0.270, -0.080, 0.200), (0.290, -0.060, 0.080), (0.300, -0.050, 0.030), (0.300, -0.050, 0.026), (0.300, -0.050, 0.026)][i], dtype=float),
                 el=np.array([EL0, (0.210, 0.010, 0.620), (0.210, 0.010, 0.500), (0.210, 0.010, 0.290), (0.200, 0.010, 0.110), (0.190, 0.010, 0.040), (0.190, 0.010, 0.034), (0.190, 0.010, 0.034)][i], dtype=float),
                 wr=np.array([WR0, (-0.290, -0.205, 0.640), (-0.275, -0.190, 0.470), (-0.255, -0.140, 0.270), (-0.240, -0.100, 0.100), (-0.230, -0.090, 0.036), (-0.230, -0.090, 0.030), (-0.230, -0.090, 0.030)][i], dtype=float),
                 er=np.array([ER0, (-0.240, -0.010, 0.600), (-0.220, 0.000, 0.480), (-0.200, 0.010, 0.270), (-0.180, 0.010, 0.110), (-0.170, 0.010, 0.040), (-0.170, 0.010, 0.034), (-0.170, 0.010, 0.034)][i], dtype=float),
                 candle=[[(np.array(w_, dtype=float), t_), (np.array(d_, dtype=float), u_)] for w_, t_, d_, u_ in (
                     ((-0.290, -0.245, 0.520), (0, 6, -14), (-0.285, -0.250, 0.515), (0, 6, -14)),
                     ((-0.350, -0.150, 0.330), (-20, 0, -50), (-0.290, -0.235, 0.290), (0, 20, -28)),
                     ((-0.420, -0.010, 0.130), (-34, 0, -82), (-0.270, -0.215, 0.090), (0, 26, -20)),
                     ((-0.460, 0.080, 0.044), (-34, 0, -94), (-0.255, -0.215, 0.030), (0, 10, -4)),
                     ((-0.480, 0.110, 0.040), (-34, 0, -90), (-0.255, -0.215, 0.024), (0, 0, 0)),
                     ((-0.480, 0.110, 0.040), (-34, 0, -90), (-0.255, -0.215, 0.024), (0, 0, 0)))][i - 2] if i > 1 else None)
    elif anim == "rise":
        return rise_channels(int(f), C)
    return C


RISE_N = 16
RISE_DOWN = [62, 54, 52, 45, 36, 31, 27, 21, 15, 8]          # how many pixels lower than the still it is while it comes through the floor
UP_WR, UP_ER = np.array([-0.250, -0.020, 1.500]), np.array([-0.250, 0.000, 1.110])


def rise_channels(i, C):
    """0 only the flame; 1 the dish on its finger tips; 2 the hand; 3 the top of the hood beside it; 4 the head to the eyes, closed; 5 the whole face, the mouth shut; 6 the shoulders; 7 the chest; 8 to the waist, the
    sleeves come free; 9 most of the shroud; 10 all of it, 6 px above its still; 11 the eyes open; 12, 13 the wail; 14 it sinks; 15 the still."""
    if i >= 15:
        return channels("idle", 0)
    ph = 2 * math.pi * i / 8
    C.update(clip=0.0, flame=i % 4, crawl=(0.014, ph), sway=0.016 * math.sin(ph))
    if i <= 9:
        C.update(sink=RISE_DOWN[i], eyes=0, mouth=0, h=(0, -10, 6))
        k = [0, 0, 0, 0, 0, 0, 0, 0.10, 0.30, 0.65][i]
        C.update(wr=lerp(UP_WR, WR0, k), er=lerp(UP_ER, ER0, k), wl=lerp((0.150, -0.080, 0.420), WL0, k), el=lerp((0.165, 0.0, 0.610), EL0, k), rise=0.0, trail=0.0)
    elif i in (10, 11):
        C.update(b=(0, 0, px_up(6)), eyes=[0, 1][i - 10], mouth=[0, 1][i - 10], h=[(0, -8, 6), (0, -12, 8)][i - 10], wr=lerp(UP_WR, WR0, [0.88, 1.0][i - 10]), er=lerp(UP_ER, ER0, [0.88, 1.0][i - 10]), rise=-0.02, stretch=0.02)
    elif i in (12, 13):
        a = i == 12
        C.update(b=(0, 0, px_up(6 if a else 7)), h=(0, -42 if a else -45, 5), pitch=-9, mouth=8 if a else 9, eyes=2, slim=1.06, stretch=0.03, fsize=2, flare=1.15,
                 wr=np.array([-0.350, -0.170, 0.780 if a else 0.810]), er=np.array([-0.265, -0.010, 0.665]), wl=np.array([0.385, -0.150, 0.720 if a else 0.755]), el=np.array([0.265, -0.010, 0.715]), sway=0.02 if a else -0.02, crawl=(0.022, 0.0 if a else 2.6), trail=-0.02)
    else:
        C.update(b=(0, 0, px_up(2)), h=(0, -18, 8), mouth=4, wr=lerp(WR0, (-0.340, -0.190, 0.740), 0.3), wl=lerp(WL0, (0.370, -0.170, 0.660), 0.3), el=lerp(EL0, (0.260, -0.010, 0.690), 0.3), flare=1.04)
    return C


VIEW_PITCH = {135: 15.0, 180: 20.0, 225: 24.0}       # from behind the head hangs, so that the point of the hood stands up and does not lie toward the viewer
VIEW_YAW = {0: 0.0, 45: -6.0, 90: -38.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 38.0, 315: 6.0}       # seen from the side the head turns a little to the viewer, so that the face is not lost


VIEW_ARM = {45: (-0.110, 0.060, 0.0), 225: (-0.200, 0.120, -0.060)}      # and from two sides the arm is held further out, so that the candle does not vanish in front of or behind the body


def pose(anim, f, deg):
    C = channels(anim, f)
    if deg in VIEW_ARM:
        k_ = 1.0 - min(C["cave"] / 0.4, 1.0)
        C["wr"] = np.array(C["wr"], dtype=float) + np.array(VIEW_ARM[deg]) * k_
        C["er"] = np.array(C["er"], dtype=float) + np.array(VIEW_ARM[deg]) * 0.35 * k_
        if C["candle"] is not None:
            C["candle"] = [(np.array(a_) + np.array(VIEW_ARM[deg]) * k_, b_) for a_, b_ in C["candle"]]
    ROOT = R4(rot("z", deg))
    q = C["cave"]
    B = T(C["b"]) @ T(CHEST) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T(-CHEST)
    B0 = T(CHEST) @ R4(ypr(0, base_pose()["pitch"], 0)) @ T(-CHEST)
    hy, hp, hr = C["h"]
    nk = xform(B, NECK + (0, 0, C["stretch"]))
    HR = R4(ypr(hy + VIEW_YAW[deg] * (1 - q), hp + VIEW_PITCH.get(deg, 0.0) * (1 - q), hr))
    if C["rigid"]:                 # the head rides on the neck in whole pixels
        d = xform(ROOT, nk) - xform(ROOT, xform(B0, NECK))
        dx, dy = round(d[0] * cam.s), round(float(d @ UPV) * cam.s)
        HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(xform(B0, NECK)) @ HR @ T(-NECK)
    else:
        HW = ROOT @ T(nk) @ HR @ T(-NECK)
    W = np.zeros((rig.nv, 3))
    hand = None
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in ("hood", "face"):
            W[p["sl"]] = xform(HW, V)
            continue
        if n == "shroud":
            t = np.clip((SH_TOP - V[:, 2]) / SH_TOP, 0, 1)
            Vs = V * np.array([C["slim"], C["slim"], 1.0]) + np.stack([0 * t, 0 * t, C["stretch"] * (1 - t)], 1)
            w = np.clip(1.0 - t / 0.75, 0, 1) ** 1.2            # the upper part leans with the body, the tips hang free
            Vr = Vs + w[:, None] * (xform(B, Vs) - Vs) + (1 - w)[:, None] * (xform(B, (0, 0, 0.60)) - np.array([0, 0, 0.60]))
            low = t ** 1.8
            amp, ph = C["crawl"]
            Vr[:, 0] += low * (C["sway"] + amp * np.sin(2 * SH_A + ph)) + amp * 0.6 * low * np.sin(ph + 7 * V[:, 2])
            Vr[:, 1] += low * (C["trail"] * 1.6 + amp * np.cos(3 * SH_A + ph))
            Vr[:, 2] += low * (C["rise"] + 0.8 * amp * np.sin(SH_A + ph))
        elif n == "collar":
            Vr = xform(B, V + (0, 0, C["stretch"]))
        elif n[:3] == "sl_":
            s_ = n[-1]
            sg = 1.0 if s_ == "l" else -1.0
            sh = xform(B, SHO * (sg, 1, 1) + np.array([0, 0, C["stretch"]]))
            if q > 0:
                sh = SHO * (sg, 1, 1) * (1, 1, 1 - 0.95 * q)
                Vr = sleeve_verts(sh, C["e" + s_], C["w" + s_], s_, flare=C["flare"], pull=(0.9 * sg * q, -1.6 * q, 0.0), sag=1 - 0.55 * q)
                fl_ = 0.012 + 0.020 * (V[:, 0] % 2)
                Vr[:, 2] = np.where(Vr[:, 2] < fl_, fl_, Vr[:, 2]) * (1 - 0.45 * q)
            else:
                Vr = sleeve_verts(sh, xform(B, C["e" + s_]), xform(B, C["w" + s_]), s_, flare=C["flare"], wave=C["wave"], pull=C["pull"])
        else:                       # hand, dish and candle: always level
            wr = xform(B, C["wr"]) if q == 0 else C["wr"]
            if C["candle"] is not None and n != "hand":
                c_, r_ = C["candle"][0 if n == "wax" else 1]
                M = T(c_) @ R4(ypr(*r_))
            else:
                M = T(wr + np.array([-0.010, -0.062, 0.050]))
            if n == "wax":
                M = M @ R4(np.eye(3) * (1 + 0.12 * q))           # lying there it is drawn a little larger, or it is a crumb
                hand = ROOT @ M
            Vr = xform(M, V * (1.0 if n != "hand" or q < 0.3 else 0.0)) if n != "hand" or q < 0.3 else np.tile(np.array([0, 0, 0.02]), (len(V), 1))
        W[p["sl"]] = xform(ROOT, Vr)
    HW = HW.copy()
    if q > 0:
        HW = cave_in(W, q, ROOT, C, HW)
    return dict(W=W, C=C, deg=deg, H=HW, wick=xform(hand, WICK), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]))


def cave_in(W, q, ROOT, C, HW):
    """There is nothing in the cloth: it sinks to the floor and lies there in ridges, the hood on top of it, still with its holes."""
    inv = np.linalg.inv(ROOT)
    for p in PARTS:
        n = p["name"]
        if n not in ("shroud", "collar"):
            continue
        V = xform(inv, W[p["sl"]])
        z, a = V[:, 2].copy(), np.arctan2(V[:, 0], -V[:, 1])
        ridge = 0.026 * np.sin(V[:, 0] * 23 + 1.0) * np.cos(V[:, 1] * 17 + 0.5)
        flat_z = 0.034 + 0.115 * np.clip((z - 0.30) / 0.60, 0, 1.1) + ridge if n == "shroud" else 0.150 + (z - 0.85) * 0.35
        V[:, 2] = np.maximum(z * (1 - q) + q * flat_z, 0.004)
        out = 1 + q * (np.interp(z, [0.0, 0.35, 0.60, 0.90], [1.35, 1.10, 0.75, 0.30]) if n == "shroud" else 0.10)
        V[:, 0] *= out * (1 + 0.10 * q)
        V[:, 1] = V[:, 1] * out + q * 0.02
        W[p["sl"]] = xform(ROOT, V)
    drop = np.array([0.045, -0.070, -(0.880 - 0.135)]) * q           # the head comes down with it, flattened
    c = HW[:3, 3] * 0
    nk = xform(HW, NECK)
    S = T(nk + ROOT[:3, :3] @ drop) @ R4(np.diag([1 + 0.10 * q, 1 + 0.10 * q, 1 - 0.42 * q])) @ T(-nk)
    for n in ("hood", "face"):
        W[PARTS[PN[n]]["sl"]] = xform(S, W[PARTS[PN[n]]["sl"]])
    return S @ HW


def seat_down(W, ground):
    """A lying heap: its lowest point on the ground row, up the picture along the floor."""
    low = ground - 0.05 - (cam.ay - cam.s * float((W @ UPV).min()))
    return -low / cam.s / math.sin(ELEV) if low < 0 else 0.0


def fit():
    global cam
    for _ in range(3):
        W = pose("idle", 0, 0)["W"]
        h = W @ UPV
        top, bot = float(h[PARTS[PN["hood"]]["sl"]].max()), float(h[PARTS[PN["shroud"]]["sl"]].min())
        s = (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)
        cam = Cam(s, TOP_ROW + 1 - 0.25 + s * top)


fit()
AY0 = cam.ay
print(f"[{UNIT}] model: {len(PARTS)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit, origin row {cam.ay:.2f}")

# --------------------------------------------------------------- the picture ---
FACE_PLAN = {}
MOUTH_H = [0, 2, 3, 4, 5, 6, 6, 7, 8, 9]


def face_plan(P):
    v = float(P["fwd"] @ VIEW)
    if v < 0.10:
        return None
    x = float(P["fwd"][0])
    return "s" if abs(x) < 0.35 else ("r" if x > 0 else "l") + ("3" if v > 0.42 else "p")


def draw_face(img, S, P):
    plan, C = FACE_PLAN.get(P["deg"]), P["C"]
    if plan is None:
        return
    solid, g = S["solid"], S["g"]
    cell = img.shape[0]

    def put(x, y, c, hood=False):
        if 0 <= x < cell and 0 <= y < cell and solid[y, x] and (g[y, x] == rig.gi("face") or (hood and g[y, x] == rig.gi("hood"))):
            img[y, x] = c
    a, b, m = cam.project(xform(P["H"], EYE * (-1, 1, 1))), cam.project(xform(P["H"], EYE)), cam.project(xform(P["H"], MOUTH))
    sg = {"s": 0, "r": 1, "l": -1}[plan[0]]
    big_ = C["eyes"] == 2
    left, right = ((1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3)), ((0, 0), (0, 1), (1, 1), (0, 2), (1, 2), (1, 3))        # the eyes droop outwards
    if big_:
        left, right = left + ((0, 0), (1, 3)), right + ((1, 0), (0, 3))
    slot = ((0, 0), (0, 1), (0, 2)) + (((0, 3),) if big_ else ())
    eyes = []                        # (x, y, pixels, where its tear runs)
    if plan == "s":
        cx = int(math.floor(0.5 * (a[0] + b[0]) + 0.5))
        eyes = [(cx - 3, int(math.floor(a[1])) - 1, left, 0), (cx + 1, int(math.floor(b[1])) - 1, right, 1)]
    else:
        near, far = (a, b) if sg > 0 else (b, a)
        nx = int(math.floor(near[0] - 0.5))
        eyes = [(nx, int(math.floor(near[1])) - 1, left if sg > 0 else right, 0 if sg > 0 else 1)]
        if plan[-1] == "3":
            eyes.append((nx + (4 if sg > 0 else -3), int(math.floor(far[1])) - 1, slot, None))
    for x, y, px_, tear in eyes:
        if C["eyes"] == 0:
            for dx in sorted({q[0] for q in px_}):
                put(x + dx, y + 2, C_SOCK)
            continue
        for dx, dy in px_:
            put(x + dx, y + dy, C_VOID)
        if tear is not None:         # black tears
            lo = 5 if big_ else 4
            put(x + tear, y + lo, C_TEAR), put(x + tear, y + lo + 1, C_CHEEK), put(x + tear, y + lo + 2, C_CHEEK)
            put(x + 1 - tear, y + lo - 1, C_CHEEK)
    h = MOUTH_H[C["mouth"]]
    y0 = eyes[0][1] + (6 if big_ else 5) if plan != "s" else max(e[1] for e in eyes) + (5 if big_ else 4) + (0 if big_ else 1)
    w = 2
    if plan == "s":
        x0 = cx - 1
    elif plan[-1] == "3":
        x0 = nx + (2 if sg > 0 else -2)
        x0 = nx + 2 if sg > 0 else nx - 2
    else:
        x0 = nx + 2 if sg > 0 else nx - 2
    if h == 0:
        for i in range(w):
            put(x0 + i, y0 + 1, C_SOCK)
        return
    for j in range(h):
        wide = 1 if h >= 5 and 1 <= j <= h - 2 else 0
        for i in range(-wide, w + wide):
            put(x0 + i, y0 + j, C_VOID, hood=True)
    for j in range(0, h + 1):        # hollow cheeks
        wide = 1 if h >= 5 and 1 <= j <= h - 2 else 0
        put(x0 - 1 - wide, y0 + j, C_CHEEK)
        put(x0 + w + wide, y0 + j, C_CHEEK)


FLAMES = {  # rows from the top; x = 0 is the wick's left pixel
    1: [["  m ", " mm ", " mcm", " mhm", "  h "], [" m  ", " mm ", " mcm", " mhm", "  h "], ["  m ", " mcm", " mcm", " mhm", "  h "], ["   m", " mm ", " mcm", " mhm", "  h "]],
    0: [["    ", "    ", "  m ", " mhm", "  h "]] * 4,
    2: [["  m ", " mm ", " mcm", "mmhm", " mhm", "  h "], [" m  ", " mcm", " mcm", " mhmm", " mhm", "  h "], ["  m ", " mcm", "mmcm", " mhm", " mhm", "  h "], ["  mm", " mcm", " mcm", "mmhm", " mhm", "  h "]],
}


def draw_flame(img, S, B, P):
    """On the wick, in front of whatever stands behind it, hidden by what stands before it."""
    C = P["C"]
    x, y = cam.project(P["wick"])
    x0, y0 = int(math.floor(x)) - 2, int(math.floor(y))
    if C["fsize"] == -2:
        return set()
    near = 6.0 - float(P["wick"] @ VIEW)
    done = set()
    rows = FLAMES[C["fsize"]][C["flame"] % 4] if C["fsize"] >= 0 else None
    if rows is None:                 # just gone out: a thread of smoke
        rows = ["  s ", " s  ", "  s ", "    "]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == " ":
                continue
            X, Y = x0 + i, y0 - len(rows) + 1 + j
            if 0 <= X < img.shape[1] and 0 <= Y < img.shape[0] and not (S["solid"][Y, X] and B["dep"][Y, X] < near - 0.05):
                done.add((Y, X, C_FL[ch]))
    return done


def paint(B, P, prev=None):
    C, deg = P["C"], P["deg"]
    glow = (P["wick"], {2: 1.15, 1: 0.95, 0: 0.6}.get(C["fsize"], 0.0), 0.15)
    S = rig.shade(B, prev, rigid=("hood", "face") if C["rigid"] else (), glow=glow, thin=("hand_r", "dish", "wax"))
    img, solid = S["img"], S["solid"]
    lit = S["near"] & ~S["line"] & np.isin(S["g"], [rig.gi(n) for n in ("shroud", "sl_r", "sl_l", "collar", "hand_r", "hood")]) & (S["reg"] != RI["inside"])
    img[lit] = C_GLOW
    fm, hm = solid & (S["g"] == rig.gi("face")), solid & (S["g"] == rig.gi("hood"))
    if C["cave"] < 0.2:              # the face lies deep in the hood: the rim is lit, its shadow falls on the face under it and beside it
        up_, lf, rt = fm & shifted(hm, 1, 0, False), fm & shifted(hm, 0, 1, False), fm & shifted(hm, 0, -1, False)
        img[rt], img[lf], img[up_] = C_CHEEK, C_FAR, C_DEEP
        img[hm & (shifted(fm, -1, 0, False) | shifted(fm, 0, -1, False))] = C_RIM
    q = C["cave"]
    if q > 0.3:                      # nobody in the hood any more
        img[fm] = C_VOID if q > 0.6 else C_SOCK
    if q <= 0.6:
        draw_face(img, S, P)
    fl = draw_flame(img, S, B, P)
    mask = solid.copy()
    for y, x, c in fl:
        mask[y, x] = True
    img[~mask & grow(mask)] = C_OUT
    for y, x, c in fl:
        img[y, x] = c
    if C["clip"] is not None:
        img[GROUND + 1:] = -1
    img[:1], img[-1:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (S["reg"].astype(float) / rig.nreg)[..., None], np.full(solid.shape + (1,), float(C["mouth"]))], -1)
    return img, S, ref


# -------------------------------------------------------------------- render --
cells, refs, IDLE0 = {}, {}, {}


def seat(deg):
    """In every view the lowest tip hangs the same 6 px over the ground row."""
    cam.ay = AY0
    P = pose("idle", 0, deg)
    cam.ay = BOT_ROW - 0.1 + cam.s * float((P["W"][PARTS[PN["shroud"]]["sl"]] @ UPV).min())
    FACE_PLAN[deg] = face_plan(P)
    for _ in range(6):
        P = pose("idle", 0, deg)
        img, _s, _r = paint(rig.cast(P["W"], cam, decals), P)
        if np.nonzero(img >= 0)[0].max() >= BOT_ROW:
            break
        cam.ay += 0.3


for dname, deg in ([] if ENTER_ONLY else DIRS):
    seat(deg)
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            if P["C"]["cave"] > 0:             # and it comes down on to the ground
                k = ease(P["C"]["cave"])
                W2 = P["W"] + np.array([0, seat_down(P["W"], GROUND), 0])
                low = GROUND - 0.1 - (cam.ay - cam.s * float((W2 @ UPV).min()))
                mv = (W2 - P["W"])[0] + (UPV * (-low / cam.s) if low > 0 else 0)
                P["W"] = P["W"] + mv * k
                P["H"], P["wick"] = T(mv * k) @ P["H"], P["wick"] + mv * k
            bufs[f] = (rig.cast(P["W"], cam, decals), P)
        state, start = None, 0
        if anim in ("attack", "death") and dname in IDLE0:
            cells[(dname, anim, 0)], refs[(dname, anim, 0)], state = IDLE0[dname]
            start = 1
        for _pass in range(2 if loop else 1):
            for f in fs[start:]:
                img, state, ref = paint(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)], refs[(dname, anim, f)] = img, ref
                if anim == "idle" and f == 0 and _pass == 1:
                    IDLE0[dname] = (img, ref, state)
        if anim == "attack" and dname in IDLE0:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = IDLE0[dname][0].copy(), IDLE0[dname][1]
        if anim == "death" and not QUICK:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, anim, 6)].copy(), refs[(dname, anim, 6)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ---- the way in: s only, 16 frames of 80 x 80, the floor a level plane at the anchor row
rise = []
if ENTER_ONLY or not PARTIAL:
    seat(0)
    ay_still = cam.ay
    state = None
    for f in range(RISE_N):
        P = pose("rise", f, 0)
        cam.ay = ay_still + P["C"]["sink"]             # whole pixels, so that it does not change while it comes up; the floor cuts it straight off at the anchor row
        im, state, _r = paint(rig.cast(P["W"], cam, decals), P, None)
        if f == 0:
            im[~np.isin(im, list(C_FL.values()) + [C_OUT])] = -1
        rise.append(im)
    cam.ay = ay_still
    if "s" in IDLE0:
        print(f"[{UNIT}] rise 15 against the still: {int((rise[-1] != IDLE0['s'][0]).sum())} px differ (the still is put in)")
        rise[-1] = IDLE0["s"][0]
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_rise.png"), np.concatenate([to_rgba(im, PAL) for im in rise], 1))
    k_ = [big(flat(to_rgba(im, PAL), FLOORS[f % 2]), 3) for f, im in enumerate(rise)]
    save_rgba(os.path.join(OUT, "enter", "enter_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 8], 1) for i in range(0, RISE_N, 8)], 0))
    for f, im in enumerate(rise):
        ys, xs = np.nonzero(im >= 0)
        if not len(ys):
            print("EMPTY", f)
            continue
        print(f"[{UNIT}] rise {f:2d}: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}" + ("  WARNING" if min(xs.min(), ys.min(), 79 - xs.max()) < 3 or ys.max() > GROUND else ""))

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + rise for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if a_ == "idle" and f_ == 0:
        print(f"[{UNIT}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > GROUND or (a_ != "death" and ys.max() > GROUND - 3):
        print(f"[{UNIT}] WARNING {d_} {a_} {f_}: L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
if ENTER_ONLY:
    sys.stdout.flush()
    os._exit(0)
if not QUICK:
    for a in ANIMS:
        fl = {d: flicker(cells, refs, d, a) for d, _ in DIRS}
        print(f"[flicker] {a:7s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))

# -------------------------------------------------------------------- output --
for d, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{d}.png"), to_rgba(cells[(d, "idle", 0)], PAL))
    for a in ([] if QUICK else ANIMS):
        save_rgba(os.path.join(OUT, f"{UNIT}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1))
        if a == "death":
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], PAL))
review(OUT, UNIT, cells, PAL, [] if QUICK else ANIMS)
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=" + FLOORS[0], "--anims=" + ",".join(ALL_ANIMS), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip()[-300:])
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
