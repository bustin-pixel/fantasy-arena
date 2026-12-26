"""Shadow Wraith -- the fast melee shade of the Eclipse Spire, a Blender-built, Blender-animated monster drawn as hard pixel art
in the language of the game's pixel roster (public/sprites/pixel/blender).

  blender -b --factory-startup -P tools/blender-sprites/spire_wraith/shadow_wraith.py        (or ./run.sh)

It began as a copy of the approved Seraph (../seraph/seraph.py), which it redrew byte for byte (48 of 48) before anything was
changed; nothing of her body is left. The camera, light, ray cast, per-pixel decision and export are the roster's (raycore.py).

The Wraith hovers: no legs. A horned hood thrust forward, its face a black hole with two violet eyes; two long horns that curve
out, up and in; a ragged cloak that tapers to four torn tips which never touch the ground; tattered wings of shadow, all points
and holes; two bone-thin arms with long claws that hang before it. It is near-black, so every edge that faces the light carries a
hard lavender line: without it, it would be gone in the night rooms.

What keeps the small things steady:
  * THE HOOD AND HORNS ARE RIGID in every clip but the death: one orientation a clip, moved in whole pixels with the neck.
  * THE EYES are a stamp, one shape per view, that rides on the hood.
  * The wings' ribs, points and holes belong to the wing's own cloth (its rest space) and only bend with it.
  * The far wing is one tone darker than the near one, decided by the view.

Output (./out, the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, anchor (40, 72), its lowest tip 5 px above the ground row, no
ground shadow; shadow_wraith_<dir>.png, _{idle,walk,attack,death}.png (8 frames), shadow_wraith_corpse_<dir>.png; all eight dirs are
rendered for real. out/enter/shadow_wraith_s_smoke.png: 18 frames of 96 x 96, anchor (48, 88).

Options (after --):  --quick (stills only)   --dirs se,ne   --anims idle,walk   --enter-only   --no-gif   --out <dir>   --ss 4
Model axes: X = side (+X is its LEFT), -Y = front, Z = up.
"""

import math
import os
import subprocess
import sys
import time

import numpy as np
from mathutils.geometry import tessellate_polygon  # noqa: F401

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from raycore import *          # noqa: E402,F401,F403

T0 = time.time()
UNIT = "shadow_wraith"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV
ALL_ANIMS = ["idle", "walk", "attack", "death"]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ALL_ANIMS if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
CELL, GROUND = 80, 72
TOP_ROW, BOT_ROW = 16, 67      # the horns' tips (56 px above the ground) and the lowest tip of the cloak (5 px above it), in the s still

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "cloak":  ("17102b", "2a2140", "3b2f60", "4b3a78", "a78bdc"),
    "wing":   ("120c22", "1d1531", "2a2140", "3b2f60", "a78bdc"),
    "rib":    ("2a2140", "3b2f60", "4b3a78", "7a63b4", "a78bdc"),
    "bone":   ("3b2f60", "4b3a78", "7a63b4", "a78bdc", "cbb8f5"),
    "horn":   ("2a2140", "4b3a78", "7a63b4", "a78bdc", "cbb8f5"),
    "arm":    ("2a2140", "3b2f60", "4b3a78", "7a63b4", "a78bdc"),
    "claw":   ("7a63b4", "a78bdc", "cbb8f5", "e9d5ff", "e9d5ff"),
    "void":   ("06040d",) * 5,
    "inside": ("0e0a1c",) * 5,
    "smoke":  ("120c22", "1d1531", "2a2140", "4b3a78", "a78bdc"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("cloak", "cloak", 1.0, -0.05, 0.55, 0.90, 1, True),
    ("hood", "cloak", 1.0, 0.00, 0.55, 0.86, 1, False),
    ("lip", "bone", 1.2, 0.05, 0.45, 0.85, 0, False),
    ("mantle", "cloak", 1.0, -0.05, 0.48, 0.84, 1, False),
    ("wing", "wing", 1.0, -0.10, 0.45, 0.80, 1, False),
    ("rib", "rib", 1.30, -0.10, 0.40, 0.80, 0, False),
    ("bone", "bone", 1.35, -0.20, 0.25, 0.60, 1, False),
    ("horn", "horn", 1.7, -0.10, 0.45, 0.85, 1, False),
    ("arm", "arm", 1.7, -0.10, 0.35, 0.75, 1, False),
    ("claw", "claw", 1.9, -0.20, 0.30, 0.75, 0, False),
    ("void", "void", 0.9, 0, 9, 9, 0, False),
    ("inside", "inside", 0.8, 0, 9, 9, 0, False),
    ("smoke", "smoke", 1.0, 0.05, 0.52, 0.86, 1, False),
]
GROUPS = ["", "cloak", "mantle", "hood", "horn", "wing_l", "wing_r", "arm_l", "arm_r", "hand_l", "hand_r"] + [f"puff{i}" for i in range(9)]
PUFFS = GROUPS[-9:]
rig = Rig("08050f", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_VOID, C_EYE, C_HEART, C_DIM = rig.ci("06040d"), rig.ci("a970ff"), rig.ci("e9d5ff"), rig.ci("4b3a78")
C_SMD, C_SML = rig.ci("120c22"), rig.ci("7a63b4")

# ------------------------------------------------------------------- parts ----
NECK = np.array([0.0, -0.040, 0.870])
CHEST = np.array([0.0, 0.0, 0.700])          # what the body leans about
SHO = np.array([0.150, -0.010, 0.790])

# ---- the cloak: narrow at the hips, torn into four long tips and some short ones, streaming a little to the rear
CK_NU, CK_NV, CK_TOP = 160, 26, 0.830
TIPS = [(-16, 0.000, 27), (40, 0.090, 26), (88, 0.200, 22), (134, 0.050, 27), (182, 0.150, 22), (228, 0.020, 27), (274, 0.180, 22), (314, 0.110, 24)]


def hem_z(a):
    """The torn hem: each tip is a tongue with its own length and width; between them the cloth is gone up to the thigh."""
    d = math.degrees(a)
    z = 0.450
    for c, zt, w in TIPS:
        e = abs((d - c + 180) % 360 - 180) / w
        if e < 1:
            z = min(z, zt + (0.450 - zt) * e ** 1.05)
    return z


def cloak_fn(u, v):
    a = 2 * math.pi * u
    z = CK_TOP - (CK_TOP - hem_z(a)) * v
    t = (CK_TOP - z) / CK_TOP
    rx = float(np.interp(t, [0.0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.100, 0.168, 0.172, 0.146, 0.106, 0.052]))
    ry = float(np.interp(t, [0.0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.080, 0.118, 0.130, 0.116, 0.088, 0.050]))
    fold = 1.0 + (0.012 + 0.075 * t) * math.cos(9 * a + 0.4) + 0.030 * t * math.cos(5 * a + 1.3)
    return (rx * fold * math.sin(a), -ry * fold * math.cos(a) + 0.095 * t ** 2.2, z)


CK_A = np.array([2 * math.pi * (i / CK_NU) for _ in range(CK_NV + 1) for i in range(CK_NU)])
rig.part("cloak", band(cloak_fn, CK_NU, CK_NV), "cloak", "inside", group="cloak", center=lambda p: (0.0, 0.095 * max((CK_TOP - p[2]) / CK_TOP, 0) ** 2.2, p[2]))


# ---- the mantle: a ragged cape on the shoulders
def mantle_fn(u, v):
    a = 2 * math.pi * u
    low = 0.690 + 0.050 * abs(math.sin(3.5 * a + 0.6)) + 0.030 * math.cos(2 * a)
    z = 0.900 - (0.900 - low) * v
    rx = float(np.interp(v, [0, 0.25, 0.6, 1.0], [0.070, 0.140, 0.204, 0.232]))
    ry = float(np.interp(v, [0, 0.25, 0.6, 1.0], [0.065, 0.116, 0.150, 0.166]))
    return (rx * math.sin(a), -ry * math.cos(a) - 0.020 * (1 - v), z)


rig.part("mantle", band(mantle_fn, 96, 10), "mantle", "inside", group="mantle", center=axis_center, caster=False)

# ---- the hood: long, bent forward, its mouth a tall black hole
_HOOD = [  # z, rx, ry, cy
    (0.800, 0.090, 0.090, -0.050), (0.840, 0.128, 0.128, -0.062), (0.900, 0.150, 0.152, -0.072), (0.965, 0.152, 0.158, -0.074), (1.025, 0.134, 0.146, -0.064),
    (1.075, 0.102, 0.118, -0.044), (1.112, 0.062, 0.078, -0.020), (1.130, 0.026, 0.036, 0.000), (1.136, 0.003, 0.004, 0.002)]
OPEN_Z = (0.812, 1.085)
OPEN_W = 0.112
HOOD_NU = 64


def open_w(z):
    t = (z - OPEN_Z[0]) / (OPEN_Z[1] - OPEN_Z[0])
    return 0.0 if t <= 0 or t >= 1 else OPEN_W * ((t / 0.36) ** 0.55 if t < 0.36 else (1.0 - (t - 0.36) / 0.64) ** 0.75)


_rows = catmull(_HOOD, 6)


def _hood_pt(row, a):
    z, rx, ry, cy = row
    return (rx * math.sin(a), cy - ry * math.cos(a) - 0.022 * max(math.cos(a), 0.0) ** 6, z)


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
rig.part("hood", (_V, _F), "hood", "void", group="hood", center=lambda p: (0.0, float(np.interp(p[2], [r[0] for r in _HOOD], [r[3] for r in _HOOD])), p[2]))
_edge = [_hood_pt(r, _hood_edge(r)) for r in _rows if _hood_edge(r) > 0]
for _s, _nm in ((1, "lip_l"), (-1, "lip_r")):
    _pp = [(p[0] * _s, p[1] - 0.003, p[2]) for p in _edge]
    rig.part(_nm, sweep(_pp, 0.0090, seg=6, up=(0, 1, 0)), "lip", group="hood", caster=False, center=path_center(_pp))
rig.part("dark", superellipsoid(0.250, 0.250, 0.280, U=16, V=10, c=(0.0, -0.062, 0.935)), "void", group="hood", caster=False)

# ---- the horns: from the temples out, up, and in again
HORN = catmull([(0.096, -0.040, 1.040), (0.160, -0.024, 1.080), (0.206, -0.008, 1.150), (0.210, 0.000, 1.235), (0.172, -0.006, 1.316), (0.112, -0.020, 1.376)], 5)
for _s, _n in ((1, "l"), (-1, "r")):
    _hp = [(p[0] * _s, p[1], p[2]) for p in HORN]
    rig.part(f"horn_{_n}", sweep(_hp, lambda t: 0.030 * (1 - t) ** 0.8 + 0.0075, seg=8, up=(0, 1, 0)), "horn", group="horn", caster=False, center=path_center(_hp))

# ---- the wings: a sheet of torn cloth on long ribs, in the wing's own plane (u = out along the span, w = up); the left one, the right mirrors it
WR = (0.300, 0.255)                           # the wrist, from which the ribs run to the points
W_LEAD = [(0.000, 0.030), (0.090, 0.130), (0.190, 0.215), WR, (0.420, 0.232), (0.540, 0.160), (0.632, 0.045)]
W_TIPS = [(0.632, 0.045), (0.606, -0.150), (0.470, -0.270), (0.290, -0.330), (0.125, -0.235)]
W_NOTCH = [(0.545, -0.020), (0.450, -0.085), (0.325, -0.125), (0.185, -0.110)]
W_ROOTB = (0.000, -0.120)
W_HOLES = [[(0.405, 0.135), (0.500, 0.095), (0.535, 0.010), (0.480, -0.010), (0.420, 0.060)], [(0.318, 0.120), (0.375, 0.040), (0.385, -0.060), (0.325, -0.080), (0.300, 0.020)],
           [(0.160, 0.100), (0.225, 0.050), (0.232, -0.040), (0.180, -0.065), (0.148, 0.010)]]
WPOLY = catmull(W_LEAD, 3)
for _k in range(len(W_TIPS) - 1):
    a_, n_, b_ = W_TIPS[_k], W_NOTCH[_k], W_TIPS[_k + 1]
    WPOLY += [n_, b_]
WPOLY += [W_ROOTB]
RIBS = [(WR, t) for t in W_TIPS[1:4]] + [((0.190, 0.215), W_TIPS[4])]


def _inside(P, poly):
    x, y = P[:, 0], P[:, 1]
    c = np.zeros(len(P), dtype=bool)
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i - 1], poly[i]
        if y1 != y2:
            c ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return c


W_G, W_THICK = 0.0095, 0.011
_nu, _nw = int(0.70 / W_G), int(0.62 / W_G)
_uu, _ww = np.meshgrid(np.arange(_nu) * W_G, np.arange(_nw) * W_G - 0.335, indexing="ij")
_cc = np.stack([_uu.ravel() + W_G / 2, _ww.ravel() + W_G / 2], 1)
_in = _inside(_cc, WPOLY)
for _h in W_HOLES:
    _in &= ~_inside(_cc, _h)
_in = _in.reshape(_nu, _nw)
_ids, _wv, _wf = {}, [], []


def _wid(i, j, side):
    if (i, j, side) not in _ids:
        _ids[(i, j, side)] = len(_wv)
        _wv.append((i * W_G, side * W_THICK, j * W_G - 0.335))
    return _ids[(i, j, side)]


for _i in range(_nu):
    for _j in range(_nw):
        if not _in[_i, _j]:
            continue
        q = [(_i, _j), (_i + 1, _j), (_i + 1, _j + 1), (_i, _j + 1)]
        _wf.append(tuple(_wid(a, b, -1) for a, b in q))                # the front, facing -Y
        _wf.append(tuple(_wid(a, b, 1) for a, b in reversed(q)))
        for (di, dj), (p_, q_) in (((-1, 0), (3, 0)), ((1, 0), (1, 2)), ((0, -1), (0, 1)), ((0, 1), (2, 3))):
            ii, jj = _i + di, _j + dj
            if not (0 <= ii < _nu and 0 <= jj < _nw and _in[ii, jj]):
                (a, b), (c, d) = q[p_], q[q_]
                _wf.append((_wid(c, d, -1), _wid(a, b, -1), _wid(a, b, 1), _wid(c, d, 1)))
_wrest = np.array(_wv)
rig.part("wing_l", (_wv, _wf), "wing", group="wing_l", caster=False, center="keep", rest=_wrest)
rig.part("wing_r", mirrored((_wv, _wf)), "wing", group="wing_r", caster=False, center="keep", rest=_wrest)
W_ROOT = np.array([0.055, 0.075, 0.800])

# ---- the arms: bone-thin; the hands long, four claws and a thumb (built along +Z from the wrist, the palm faces -Y)
for _s in "lr":
    rig.part(f"arm_{_s}", tube([(0.010, 0.020, 0.020), (0.0, 0.026, 0.026), (-0.50, 0.018, 0.018), (-1.0, 0.024, 0.024), (-1.02, 0.012, 0.012)], seg=10), "arm", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", tube([(0.010, 0.014, 0.014), (0.0, 0.025, 0.025), (-0.35, 0.021, 0.021), (-1.0, 0.018, 0.018), (-1.02, 0.010, 0.010)], seg=10), "arm", group=f"arm_{_s}", center=axis_center, caster=False)
_FING = [((-0.026, 0.0, 0.030), (-0.064, 0.006, 0.092), (-0.082, -0.026, 0.168)), ((-0.004, 0.0, 0.040), (-0.010, 0.010, 0.118), (-0.012, -0.024, 0.205)),
         ((0.020, 0.0, 0.034), (0.046, 0.006, 0.100), (0.058, -0.028, 0.180))]
_THUMB = ((0.026, -0.008, 0.004), (0.078, -0.026, 0.026), (0.104, -0.052, 0.070))
for _s in "lr":
    _m = -1.0 if _s == "l" else 1.0          # the thumbs point inwards
    _hg, _hs = [superellipsoid(0.062, 0.036, 0.064, 0.8, 0.8, U=10, V=6, c=(0, 0, 0.018))], [((0, 0, -0.01), (0, 0, 0.04))]
    _cg, _cs = [], []
    for _f in list(_FING) + [_THUMB]:
        _p = catmull([(q[0] * _m, q[1], q[2]) for q in _f], 5)
        _hg.append(sweep(_p[:6], 0.0112, seg=6, up=(1, 0, 0)))
        _hs += [(_p[i], _p[i + 1]) for i in range(5)]
        _cg.append(sweep(_p[5:], lambda t: 0.0110 * (1 - t) + 0.0060, seg=6, up=(1, 0, 0)))
        _cs += [(_p[i], _p[i + 1]) for i in range(5, 10)]
    rig.part(f"hand_{_s}", merge(*_hg), "arm", group=f"hand_{_s}", caster=False, center=seg_center(*_hs))
    rig.part(f"claw_{_s}", merge(*_cg), "claw", group=f"hand_{_s}", caster=False, center=seg_center(*_cs))

# ---- the smoke of the way in: nine puffs, placed per frame
for _i in range(9):
    rig.part(f"puff{_i}", superellipsoid(2.0, 2.0, 2.0, U=20, V=12), "smoke", group=f"puff{_i}", caster=False)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

rig.set_gap(["cloak", "mantle", "arm_l", "arm_r"], "hood", 0.012)
rig.set_gap("cloak", "mantle", 0.015)
rig.set_gap("mantle", "cloak", 9.0)
rig.set_gap(["cloak", "mantle", "hood", "wing_l", "wing_r"], ["arm_l", "arm_r", "hand_l", "hand_r"], 0.012)
rig.set_gap("arm_l", "hand_l", 9.0, both=True)
rig.set_gap("arm_r", "hand_r", 9.0, both=True)
rig.set_gap(["wing_l", "wing_r"], ["hood", "mantle", "cloak", "horn"], 0.020)
rig.set_gap(["cloak", "mantle", "hood"], ["wing_l", "wing_r"], 0.020)
rig.set_gap("hood", "horn", 0.020)
rig.set_gap("horn", "hood", 9.0)
rig.set_gap(PUFFS, PUFFS, 9.0)
rig.set_gap([g for g in GROUPS if g not in PUFFS], PUFFS, 0.020)
rig.set_gap(PUFFS, [g for g in GROUPS if g not in PUFFS], 0.030)


def _segd(P, a, b):
    a, b = np.array(a), np.array(b)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    wm = (pidx == PN["wing_l"]) | (pidx == PN["wing_r"])
    if wm.any():
        P = np.stack([rest[wm, 0], rest[wm, 2]], 1)
        rib, arm = np.zeros(len(P), dtype=bool), np.zeros(len(P), dtype=bool)
        for a, b in RIBS:
            d, t = _segd(P, a, b)
            rib |= (d < 0.0120) & (t < 0.90)
        for a, b in zip(W_LEAD[:-1], W_LEAD[1:]):         # the arm of the wing, along its upper edge
            d, _t = _segd(P, a, b)
            arm |= d < 0.021
        q = reg[wm]
        q[rib], q[arm] = RI["rib"], RI["bone"]
        reg[wm] = q
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(44.0, 66.0)
EYE = np.array([0.052, -0.185, 0.918])
VIEW_YAW = {0: 0.0, 45: -12.0, 90: -36.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 36.0, 315: 12.0}
FAR = {45: ("wing_l",), 90: ("wing_l",), 135: ("wing_l",), 225: ("wing_r",), 270: ("wing_r",), 315: ("wing_r",)}


def px_up(n):
    return n * cam.pxz


WR_REST, EL_REST = np.array([0.190, -0.245, 0.650]), np.array([0.285, 0.000, 0.620])


def base_pose():
    return dict(b=(0.0, 0.0, 0.0), yaw=0.0, pitch=8.0, roll=0.0, rigid=True, h=(0.0, 0.0, 0.0),
                flap=0.0, sweep=3.0, bend=0.0, cup=0.48, tuck=0.955, lay=6.0,                    # the wings: raised / lowered (deg), swept back (deg), the tips' lag, the hollow, how far spread
                wl=WR_REST.copy(), el=EL_REST.copy(), wr=None, er=None, fl=(-0.12, -0.42, -0.90), fr=None, pl=(-0.6, 0.8, -0.3), pr=None, grip=1.0,
                trail=0.0, sway=0.0, crawl=(0.012, 0.0), rise=0.0, eyes=1,
                cave=0.0, puffs=None, clip=None, sink=0.0, cell=80, hs=1.0, hs_l=1.0, fold=0.0, far_out=0.0, far_side=0.0, ghost=False, spot=None, wings=1.0, absarm=False)


# ---- the rake: 0 the still, 1-2 the wings flare up and the RIGHT claw goes up and back, 3 it has raked across and down and ends level before the chest,
# 4-5 held, 6 on the way home, 7 the still
A_WR = [None, (-0.450, -0.185, 0.820), (-0.520, -0.190, 0.930), (-0.030, -0.450, 0.680), (-0.005, -0.445, 0.672), (-0.040, -0.425, 0.660), (-0.140, -0.330, 0.645), None]
A_ER = [None, (-0.370, 0.000, 0.680), (-0.410, 0.010, 0.735), (-0.225, -0.180, 0.700), (-0.215, -0.180, 0.695), (-0.230, -0.165, 0.680), (-0.265, -0.080, 0.645), None]
A_FR = [None, (-0.10, -0.40, 0.80), (-0.05, -0.25, 0.95), (0.42, -0.90, 0.00), (0.46, -0.88, 0.00), (0.40, -0.91, -0.08), (0.10, -0.75, -0.60), None]
A_PR = [None, (0.3, -0.8, 0.0), (0.3, -0.9, 0.0), (0.4, 0.1, -0.9), (0.4, 0.1, -0.9), (0.4, 0.0, -0.9), (0.6, 0.4, -0.5), None]
A_FLAP = [0, 12, 22, -14, -15, -8, -3, 0]
A_SWEEP = [3, 1, -2, 0, 1, 2, 3, 3]
A_LAY = [6, 0, -4, 24, 24, 17, 10, 6]
A_BEND = [0, -0.08, -0.10, 0.12, 0.08, 0.03, 0.0, 0]
A_PITCH = [8, 2, -3, 17, 17, 14, 10, 8]
A_HS = [1, 1.12, 1.30, 1.18, 1.15, 1.08, 1, 1]          # the claw that strikes is drawn a little larger while it does
A_OFF = {45: (-0.03, 0.13, 0.05), 225: (-0.02, 0.24, 0.0)}      # the raised claw, moved per view so that it stands clear of the face (se) and of the horn (nw)
A_BZ = [0, 1, 1, -1, -1, 0, 0, 0]
A_YAW = [0, 10, 16, -10, -10, -7, -3, 0]


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]
        C.update(b=(0, 0, px_up(up)), flap=5.0 * (1 - c) * 0.9, bend=-0.10 * s, crawl=(0.018, ph), sway=0.012 * math.sin(ph - 0.8), trail=0.010 * s,
                 wl=WR_REST + np.array([0.004 * s, 0, 0.006 * s]))
    elif anim == "walk":
        up = [0, 1, 1, 1, 0, 0, -1, 0][f]
        C.update(b=(0, 0, px_up(up)), pitch=20.0, sweep=8.0 + 3.0 * c, lay=15.0, cup=0.60, flap=-9.0 + 9.0 * s, bend=-0.14 * c, trail=0.125 + 0.016 * math.sin(ph - 1.0), rise=0.035,
                 crawl=(0.024, ph), sway=0.016 * math.sin(ph - 1.2), h=(0.0, 6.0, 0.0),
                 wl=np.array([0.160, -0.275, 0.880]) + np.array([0, 0.010 * s, 0.008 * c]), el=np.array([0.285, -0.045, 0.745]), fl=(-0.10, -0.90, 0.10), pl=(-0.35, 0.1, -0.9))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, 7):
            return channels("idle", 0)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], flap=A_FLAP[i], hs=A_HS[i], sweep=A_SWEEP[i], lay=A_LAY[i], bend=A_BEND[i], wr=np.array(A_WR[i]), er=np.array(A_ER[i]), fr=A_FR[i], pr=A_PR[i],
                 wl=lerp(WR_REST, (0.250, -0.180, 0.640), [0, 0.6, 1, 0.5, 0.4, 0.2, 0, 0][i]), eyes=2 if i in (2, 3, 4) else 1,
                 trail=[0, 0.01, 0.02, 0.07, 0.06, 0.04, 0.015, 0][i], crawl=(0.012, ph), h=(0.0, [0, -2, -6, 6, 6, 4, 1, 0][i], 0.0))
    elif anim == "death":
        # 1 it rears, the wings flung up; 2 the eyes go out; 3-5 it caves in like an empty cloth, the wings fold over; 6 = 7 the rag with the horns in it
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0)
        q = [0, 0, 0.10, 0.38, 0.72, 0.94, 1, 1][i]
        C.update(rigid=i < 2, pitch=[0, -4, 2, 4, 4, 2, 0, 0][i], flap=[0, 22, 4, -10, -10, -4, 0, 0][i], bend=[0, -0.2, -0.3, -0.3, -0.2, -0.1, 0, 0][i], sweep=[0, 0, 0, -4, -12, -20, -22, -22][i],
                 tuck=[1, 1, 0.97, 0.94, 0.90, 0.88, 0.86, 0.86][i], lay=[0, -4, 12, 42, 74, 88, 90, 90][i], cave=q, fold=[0, 0, 0, 40, 100, 145, 160, 160][i], eyes=[1, 2, -1, -2, -2, -2, -2, -2][i], b=(0, 0, px_up([0, 2, 0, 0, 0, 0, 0, 0][i])), crawl=(0.010, 0.6 * i),
                 wl=np.array([None, (0.330, -0.200, 0.800), (0.300, -0.190, 0.600), (0.260, -0.190, 0.380), (0.200, -0.130, 0.190), (0.110, -0.020, 0.020), (0.030, 0.120, 0.004), (0.030, 0.120, 0.004)][i], dtype=float),
                 el=np.array([None, (0.310, 0.000, 0.680), (0.300, 0.000, 0.560), (0.250, 0.000, 0.400), (0.180, 0.000, 0.200), (0.090, 0.040, 0.030), (0.030, 0.100, 0.004), (0.030, 0.100, 0.004)][i], dtype=float),
                 fl=[None, (0.1, -0.3, 0.9), (0.2, -0.6, 0.2), (0.1, -0.5, -0.8), (0.1, -0.9, -0.2), (0.0, -1, 0.0), (0.0, -1, 0.0), (0.0, -1, 0.0)][i], h=([0, 0, 6, 24, 48, 64, 68, 68][i], [0, -8, 6, 14, 18, 20, 20, 20][i], [0, 0, 3, 7, 10, 12, 12, 12][i]))
    elif anim == "smoke":
        return enter_channels(int(f), C)
    return C


def _bank(k, flat_=1.0, wide=1.0):
    """The rolling bank of smoke, k = 0..3 of its loop: nine puffs (x, y, z, rx, ry, rz), low and long at both ends, each turning a little out of step."""
    out = []
    for j, (x0, y0, r_, sq) in enumerate(((-0.400, 0.010, 0.085, 0.42), (-0.285, -0.040, 0.110, 0.72), (-0.180, 0.050, 0.125, 0.95), (-0.075, -0.055, 0.120, 0.92), (0.040, 0.045, 0.140, 1.00),
                                           (0.140, -0.050, 0.118, 0.90), (0.235, 0.040, 0.118, 0.84), (0.325, -0.030, 0.100, 0.62), (0.415, 0.015, 0.080, 0.40))):
        ph = 2 * math.pi * (k / 4.0 + j * 0.31)
        out.append((x0 * wide + 0.026 * math.cos(ph), y0 * (1 + 0.9 * (wide - 1)) + 0.045, (0.045 + 0.020 * math.sin(ph)) * flat_ * (0.4 + 0.6 * sq), r_ * 1.25 * wide, r_ * 1.05 * wide, r_ * sq * flat_ * (1.0 + 0.12 * math.sin(ph))))
    return out


def enter_channels(i, C):
    """0-3 the bank rolls (a loop); 4 it spreads into a pool; 5 two eyes open in it; 6 they blink; 7 it humps up; 8 the horns' tips; 9, 10 a claw hooks into the floor,
    then the other; 11 it hauls itself out to the shoulders; 12 hood and horns whole; 13 the wings tear out, crumpled; 14 flung wide; 15 the last smoke drops off; 16 too low; 17 the still."""
    if i == 17:
        return channels("idle", 0)
    C.update(clip=0.0, cell=96, eyes=1 if i >= 11 else -3)
    if i <= 3:
        C.update(ghost=True, puffs=_bank(i, 0.94, 0.86))
        return C
    pool = _bank(0, 0.42, 1.06)
    hump = lambda h, w: [(0.0, -0.040, 0.0, w, w * 0.72, h), (-0.110, -0.090, 0.0, w * 0.62, w * 0.5, h * 0.62), (0.120, -0.070, 0.0, w * 0.60, w * 0.5, h * 0.70)]
    if i <= 6:
        C.update(ghost=True, puffs=pool, spot=((0.0, -0.140, 0.060), [None, 1, 0][i - 4]))
        return C
    low = _bank(1, 0.55, 1.04)
    if i == 7:
        C.update(ghost=True, puffs=low[:3] + low[6:] + hump(0.300, 0.200), spot=((0.0, -0.170, 0.210), 1))
        return C
    fr = i - 8
    C.update(wings=0.0, sink=[0.960, 0.930, 0.900, 0.640, 0.330, 0.180, 0.030, 0.0, 0.0][fr], absarm=i <= 12, trail=0.0, pitch=[8, 8, 8, 14, 10, 4, 0, 6, 8][fr], b=(0.0, [0.16, 0.15, 0.14, 0.05, 0, 0, 0, 0, 0][fr], 0.0), h=(0.0, [0, 0, 0, 12, 6, 0, -6, -2, 0][fr], 0.0))
    hook = lambda sg, on: ((0.330, -0.115, 0.130), (0.275, 0.010, 0.290)) if on else ((0.16, 0.0, -0.40), (0.14, 0.0, -0.30))
    if i <= 10:
        C.update(puffs=low[:3] + low[6:] + hump([0.330, 0.335, 0.340][fr], 0.205), spot=((0.0, -0.170, [0.225, 0.235, 0.245][fr]), 1))
        w_, e_ = hook(1, i == 10)
        C.update(wl=np.array(w_), el=np.array(e_), fl=(0.05, -0.75, -0.55), pl=(0.0, 0.5, -0.8))
        w_, e_ = hook(-1, i >= 9)
        C.update(wr=np.array(w_) * (-1, 1, 1), er=np.array(e_) * (-1, 1, 1), fr=(-0.05, -0.75, -0.55), pr=(0.0, 0.5, -0.8))
    elif i == 11:
        C.update(puffs=low[:3] + low[4:] + [(0.0, -0.02, 0.0, 0.24, 0.17, 0.150)], wl=np.array([0.330, -0.115, 0.130]), el=np.array([0.330, 0.010, 0.320]), fl=(0.05, -0.75, -0.55), pl=(0.0, 0.5, -0.8))
    elif i == 12:
        C.update(puffs=low, wl=np.array([0.345, -0.190, 0.265]), el=np.array([0.350, -0.010, 0.460]), fl=(0.05, -0.75, -0.55), pl=(0.0, 0.5, -0.8))
    elif i == 13:
        C.update(puffs=_bank(2, 0.62, 1.0), wings=1.0, tuck=0.52, flap=46.0, bend=-0.9, sweep=20.0, cup=1.1, wl=np.array([0.300, -0.200, 0.640]), el=np.array([0.310, 0.0, 0.640]), eyes=1)
    elif i == 14:
        C.update(puffs=_bank(3, 0.45, 0.86), wings=1.0, tuck=1.13, flap=16.0, bend=-0.05, sweep=2.0, cup=0.40, wl=np.array([0.400, -0.230, 0.600]), el=np.array([0.320, -0.020, 0.690]), fl=(0.62, -0.45, -0.10), pl=(0.1, -0.5, -0.8), hs=1.12, hs_l=1.12, eyes=2,
                 b=(0, 0, px_up(1)))
    elif i == 15:
        C.update(puffs=[(-0.070, 0.010, 0.020, 0.090, 0.070, 0.045), (0.080, 0.030, 0.015, 0.070, 0.060, 0.035), (0.005, -0.030, 0.060, 0.035, 0.035, 0.060)], wings=1.0, tuck=1.04, flap=2.0, bend=0.06, b=(0, 0, 0.0), eyes=2, wl=lerp(WR_REST, (0.300, -0.200, 0.730), 0.5))
    else:
        C.update(wings=1.0, b=(0, 0, px_up(-2)), flap=6.0, bend=-0.05)
    return C


HOVER = 0.0


def wing_world(V, side, C):
    u, y, w = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    k = C["tuck"]
    x, z = u * k, w + C["bend"] * u ** 2
    y = y + C["cup"] * u ** 2 * (1 - 0.8 * max(C["lay"] / 90.0, 0.0))
    if C["lay"]:              # it falls forward on to the floor about its root
        l_ = math.radians(C["lay"])
        y, z = y * math.cos(l_) + z * math.sin(l_), z * math.cos(l_) - y * math.sin(l_)
    f, s = math.radians(C["flap"] + (C["fold"] if side < 0 else 0.0)), math.radians(C["sweep"] + (C["far_out"] if side == C["far_side"] else 0.0) * (1 - C["cave"]))
    x, z = x * math.cos(f) - z * math.sin(f), x * math.sin(f) + z * math.cos(f)
    x, y = x * math.cos(s) - y * math.sin(s), x * math.sin(s) + y * math.cos(s)
    return np.stack([side * (x + W_ROOT[0]), y + W_ROOT[1], z + W_ROOT[2]], 1)


def pose(anim, f, deg):
    C = channels(anim, f)
    ROOT = R4(rot("z", deg))
    q = C["cave"]
    if anim == "attack" and int(f) % FRAMES in (1, 2) and deg in A_OFF:
        C.update(wr=C["wr"] + np.array(A_OFF[deg]), er=C["er"] + 0.4 * np.array(A_OFF[deg]))
    if VIEW_YAW.get(deg) and abs(VIEW_YAW[deg]) < 20:      # se, sw: the far wing stands out from behind the horn, drawn a little further forward than it is
        C.update(far_out=-26.0, far_side=1.0 if "wing_l" in FAR[deg] else -1.0)
    B = T(C["b"]) @ T(CHEST) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T(-CHEST)
    B0 = T(CHEST) @ R4(ypr(0, base_pose()["pitch"], 0)) @ T(-CHEST)
    hy, hp, hr = C["h"]
    if C["rigid"]:
        d = xform(ROOT, xform(B, NECK)) - xform(ROOT, xform(B0, NECK))
        dx, dy = round(d[0] * cam.s), round(float(d @ UPV) * cam.s)
        HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(xform(B0, NECK)) @ R4(ypr(hy + VIEW_YAW[deg], hp, hr)) @ T(-NECK)
    else:
        HW = ROOT @ T(xform(B, NECK)) @ R4(ypr(hy + VIEW_YAW[deg] * (1 - q), hp, hr)) @ T(-NECK)
    W = np.zeros((rig.nv, 3))
    for p in PARTS:
        n, V = p["name"], p["V"]
        if n in ("hood", "lip_l", "lip_r", "dark", "horn_l", "horn_r"):
            W[p["sl"]] = xform(HW, V)
            continue
        if n == "cloak":
            t = np.clip((CK_TOP - V[:, 2]) / CK_TOP, 0, 1)
            w = np.clip(1.0 - t / 0.75, 0, 1) ** 1.2            # the upper part leans with the body, the tips hang free
            Vr = V + w[:, None] * (xform(B, V) - V) + (1 - w)[:, None] * (xform(B, (0, 0, 0.60)) - np.array([0, 0, 0.60])) * np.array([1, 1, 1.0])
            low = t ** 1.8
            amp, ph = C["crawl"]
            Vr[:, 0] += low * (C["sway"] + amp * np.sin(2 * CK_A + ph)) + amp * 0.6 * low * np.sin(ph + 7 * V[:, 2])
            Vr[:, 1] += low * (C["trail"] * 1.6 + amp * np.cos(3 * CK_A + ph))
            Vr[:, 2] += low * (C["rise"] + 0.8 * amp * np.sin(CK_A * 1.0 + ph))
        elif n[:4] == "wing":
            Vr = xform(B, wing_world(V, 1.0 if n[-1] == "l" else -1.0, C)) if C["wings"] else np.zeros_like(V)
        elif n[:4] == "puff":
            pf = (C["puffs"] or [])
            i = int(n[4:])
            Vr = V * np.array(pf[i][3:6]) + np.array(pf[i][:3]) if i < len(pf) and pf[i] else np.zeros_like(V)
        elif n == "mantle":
            Vr = xform(B, V)
        else:
            s_ = n[-1]
            sg = 1.0 if s_ == "l" else -1.0
            mir = np.array([sg, 1.0, 1.0])
            w_ = C["wl"] * mir if s_ == "l" or C["wr"] is None else C["wr"]
            e_ = C["el"] * mir if s_ == "l" or C["er"] is None else C["er"]
            fd = np.array(C["fl"]) * mir if s_ == "l" or C["fr"] is None else np.array(C["fr"], dtype=float)
            pd = np.array(C["pl"]) * mir if s_ == "l" or C["pr"] is None else np.array(C["pr"], dtype=float)
            sh, el, wr = xform(B, SHO * mir), xform(B, e_), xform(B, w_)
            if C["absarm"]:             # it holds on to the floor while the body is still in it
                sh, el, wr = xform(B, SHO * mir), e_ + (0, 0, C["sink"]), w_ + (0, 0, C["sink"])
            if q > 0:                   # collapsing, the hands are given in the root's own space
                sh, el, wr = xform(B, SHO * mir * (1, 1, 1 - 0.9 * q)), e_, w_
            if n[:3] == "arm" or n[:4] == "fore":
                a, b = (sh, el) if n[:3] == "arm" else (el, wr)
                Vr = xform(T(a) @ R4(aim((0, 0, -1), (0, -1, 0), b - a, (0, -1, 0.3))) @ np.diag([1, 1, float(np.linalg.norm(b - a)), 1]), V)
            else:
                R_ = B[:3, :3] if q == 0 and not C["absarm"] else np.eye(3)
                Vr = xform(T(wr) @ R4(aim((0, 0, 1), (0, -1, 0), R_ @ fd, R_ @ pd)), V * (C["hs"] if s_ == "r" else C["hs_l"]))
        W[p["sl"]] = xform(ROOT, Vr)
    if q > 0:
        cave_in(W, q, ROOT, C)
    if C["sink"]:
        for p in PARTS:
            if p["name"][:4] != "puff":
                W[p["sl"], 2] -= C["sink"]
    if C["ghost"]:
        for p in PARTS:
            if p["name"][:4] != "puff":
                W[p["sl"]] = 0.0
    return dict(W=W, C=C, deg=deg, eyes=(xform(HW, EYE * (-1, 1, 1)) - (0, 0, C["sink"]), xform(HW, EYE) - (0, 0, C["sink"])), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]))


def cave_in(W, q, ROOT, C):
    """The cloth has nothing in it any more: it sinks to the floor and lies there in ridges, the wings flat round it, the horns on top."""
    inv = np.linalg.inv(ROOT)
    keep = {"hood": 0.34, "lip_l": 0.34, "lip_r": 0.34, "dark": 0.30, "mantle": 0.20, "cloak": 0.07, "wing_l": 0.16, "wing_r": 0.16}
    z0 = {"hood": 0.830, "lip_l": 0.830, "lip_r": 0.830, "dark": 0.830, "mantle": 0.700, "cloak": 0.0, "wing_l": 0.800, "wing_r": 0.800}
    base = {"hood": 0.090, "lip_l": 0.090, "lip_r": 0.090, "dark": 0.090, "mantle": 0.060, "cloak": 0.030, "wing_l": 0.050, "wing_r": 0.045}
    for p in PARTS:
        n = p["name"]
        if n not in keep:
            continue
        V = xform(inv, W[p["sl"]])
        z = V[:, 2]
        ridge = 0.022 * np.sin(V[:, 0] * 21 + 1.0) * np.cos(V[:, 1] * 15 + 0.5) * (keep[n] < 0.3)
        up_ = 0.085 * C["fold"] / 160.0 if n == "wing_r" else 0.0
        V[:, 2] = z * (1 - q) + q * (base[n] + up_ + np.clip(z - z0[n], -0.10, 9) * keep[n] + ridge)
        if n == "cloak":            # the long tips are drawn in and lie round it
            V[:, :2] = np.array([0.0, 0.02]) + (V[:, :2] - np.array([0.0, 0.02])) * (1 + 0.95 * q)
        if n == "mantle":
            V[:, :2] *= 1 + 0.12 * q
        V[:, 2] = np.maximum(V[:, 2], 0.004)
        W[p["sl"]] = xform(ROOT, V)
    # the horns stay whole: a pair still, they go over with the hood and lie on the rag beside it
    sls = [PARTS[PN[n]]["sl"] for n in ("horn_l", "horn_r")]
    VV = [xform(inv, W[sl]) for sl in sls]
    piv = 0.5 * (VV[0][:8].mean(0) + VV[1][:8].mean(0))
    turn = R4(ypr(C["h"][0], -88 * q, 0)) @ np.linalg.inv(R4(ypr(C["h"][0], 0, 0)))
    for sl, V, dz in zip(sls, VV, (0.012, -0.012)):
        V = xform(T(piv) @ turn @ T(-piv), V)
        V[:, 2] += q * (0.150 + dz - piv[2])
        V[:, 2] = np.maximum(V[:, 2], 0.012)
        W[sl] = xform(ROOT, V)


def seat_down(W, C, ground):
    """A lying heap: its lowest point on the ground row, up the picture along the floor."""
    low = ground - 0.05 - (cam.ay - cam.s * float((W @ UPV).min()))
    if low < 0:
        W[:, 1] += -low / cam.s / math.sin(ELEV)


def fit():
    global cam
    for _ in range(3):
        W = pose("idle", 0, 0)["W"]
        h = W @ UPV
        top = max(float(h[PARTS[PN[n]]["sl"]].max()) for n in ("horn_l", "horn_r"))
        bot = float(h[PARTS[PN["cloak"]]["sl"]].min())
        s = (BOT_ROW - 0.1 - (TOP_ROW + 1 - 0.25)) / (top - bot)
        cam = Cam(s, TOP_ROW + 1 - 0.25 + s * top)


fit()
AY0 = cam.ay
FLOOR_AY = {}
print(f"[{UNIT}] model: {len(PARTS)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit, origin row {cam.ay:.2f}")

# --------------------------------------------------------------- the picture ---
EYE_PLAN = {}


def eye_plan(P):
    if float(P["fwd"] @ VIEW) < 0.15:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    sp = abs(ax - bx)
    if sp >= 3.6:          # two slanted slits, low towards the middle: e the eye, h its heart
        return dict(w=6, px=[(0, 0, "e"), (1, 1, "h"), (0, 1, "e"), (5, 0, "e"), (4, 1, "h"), (5, 1, "e")])
    if sp >= 2.0:
        px = [(0, 0, "e"), (0, 1, "e"), (1, 1, "h"), (4, 0, "e"), (4, 1, "h")]
        return dict(w=5, px=px if P["fwd"][0] > 0 else [(4 - x, y, k) for x, y, k in px])
    return dict(w=1, px=[(0, 0, "e"), (0, 1, "h")])


SPOT_EYES = [(0, 0, "e"), (1, 1, "h"), (0, 1, "e"), (5, 0, "e"), (4, 1, "h"), (5, 1, "e")]


def eye_corner(P, plan):
    (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    return int(math.floor(0.5 * (ax + bx) - 0.5 * plan["w"] + 0.5 + 1e-6)) + plan.get("dx", 0), int(math.floor(0.5 * (ay + by)))


def eye_seat(P, S):
    plan = EYE_PLAN[P["deg"]]
    if plan:
        x0, y0 = eye_corner(P, plan)
        void = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] == RI["void"]
        score = lambda d: sum(2 * void(x0 + d + x, y0 + y) + 0.5 * void(x0 + d + x - 1, y0 + y) + 0.5 * void(x0 + d + x + 1, y0 + y) for x, y, _k in plan["px"]) - 0.3 * abs(d)
        plan["dx"] = max(range(-4, 5), key=score)


def paint(B, P, prev=None):
    C, deg = P["C"], P["deg"]
    S = rig.shade(B, prev, rigid=("hood", "horn") if C["rigid"] else (), darker=FAR.get(deg, ()) if C["cave"] < 0.5 else (), thin=("horn", "hand_l", "hand_r", "arm_l", "arm_r"))
    img, solid, reg = S["img"], S["solid"], S["reg"]
    if C["puffs"]:           # the lumps of the smoke: the upper left edge of a nearer one is lit, what lies behind it is in its shade
        g, dep = S["g"], B["dep"]
        sm = solid & (reg == RI["smoke"])
        for dy, dx in ((1, 0), (0, 1)):
            ng, nd, ns = shifted(g, dy, dx, 0), shifted(dep, dy, dx, 99.0), shifted(sm, dy, dx, False)
            top = sm & ns & (ng != g) & (nd - dep > 0.035)
            img[shifted(top, -dy, -dx, False) & sm] = C_SMD
            img[top] = C_SML
    plan = EYE_PLAN.get(deg)
    if plan and C["eyes"] > -2:
        x0, y0 = eye_corner(P, plan)
        for dx, dy, k in plan["px"]:
            x, y = x0 + dx, y0 + dy
            if solid[y, x] and reg[y, x] == RI["void"]:
                img[y, x] = C_DIM if C["eyes"] < 0 else C_HEART if (k == "h" or C["eyes"] == 2) else C_EYE
    if C["spot"] is not None and C["spot"][1] is not None:      # two eyes in the smoke itself, in a dark of their own
        ex, ey = cam.project(np.array(C["spot"][0]))
        x0, y0 = int(math.floor(ex)) - 3, int(math.floor(ey)) - 1
        for dx in range(-1, 7):
            for dy in range(-1, 3):
                if solid[y0 + dy, x0 + dx] and not (dx in (-1, 6) and dy in (-1, 2)):
                    img[y0 + dy, x0 + dx] = C_VOID
        if C["spot"][1]:
            for dx, dy, k in SPOT_EYES:
                img[y0 + dy, x0 + dx] = C_HEART if k == "h" else C_EYE
        else:
            for dx in (0, 1, 4, 5):
                img[y0 + 1, x0 + dx] = C_DIM
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    img[:1], img[-1:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], np.full(solid.shape + (1,), C["eyes"])], -1)
    return img, S, ref


# -------------------------------------------------------------------- render --
cells, refs, IDLE0 = {}, {}, {}


def seat(deg):
    """In every view the lowest tip hangs the same 5 px over the ground row."""
    cam.ay = AY0
    P = pose("idle", 0, deg)
    cam.ay = BOT_ROW - 0.1 + cam.s * float((P["W"][PARTS[PN["cloak"]]["sl"]] @ UPV).min())
    for _ in range(6):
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
            if P["C"]["cave"] > 0:
                k = ease(P["C"]["cave"])
                W2 = P["W"].copy()
                seat_down(W2, P["C"], GROUND)
                low = GROUND - 0.1 - (cam.ay - cam.s * float((W2 @ UPV).min()))      # and it comes down on to the ground
                W2 += UPV * (-low / cam.s) if low > 0 else 0
                P["W"] = P["W"] * (1 - k) + W2 * k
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

# ---- the way in: s only, 18 frames of 96 x 96 (anchor (48, 88)); the last one is the still
SMOKE_N, SM, smoke = 18, 96, []
if ENTER_ONLY or not PARTIAL:
    seat(0)
    cam0 = cam
    cam = Cam(cam0.s, cam0.ay + 16, SM)
    bufs = []
    for f in range(SMOKE_N):
        P = pose("smoke", f, 0)
        bufs.append((rig.cast(P["W"], cam, decals, clip=P["C"]["clip"]), P))
    state = None
    for _pass in range(2):
        smoke = []
        for f in range(SMOKE_N):
            if _pass and f == 0:
                state = loop_state
            if f in (4, 7, 8, 11, 12, 13, 14, 15):
                state = None
            img, state, _r = paint(*bufs[f], state)
            if f == 3:
                loop_state = state
            smoke.append(img)
    if "s" in IDLE0:
        last = np.full((SM, SM), -1, dtype=np.int64)
        last[16:, 8:88] = IDLE0["s"][0]
        smoke[-1] = last
    cam = cam0
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_smoke.png"), np.concatenate([to_rgba(im, PAL) for im in smoke], 1))
    k_ = [big(flat(to_rgba(im, PAL)[14:94, 6:90], FLOORS[0]), 3) for im in smoke]
    save_rgba(os.path.join(OUT, "enter", "smoke_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 6], 1) for i in range(0, SMOKE_N, 6)], 0))
    for f, im in enumerate(smoke):
        ys, xs = np.nonzero(im >= 0)
        print(f"[{UNIT}] smoke {f:2d}: rows {ys.min()}..{ys.max()} ({88 - ys.min() + 1} px above the ground row) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} wide)")

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + smoke for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if a_ == "idle" and f_ == 0:
        print(f"[{UNIT}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > GROUND or (a_ != "death" and ys.max() > GROUND - 2):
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
