"""The guard (`den_guard`) -- a hired bandit of the Rogue's Den who is only ever seen in the others' ways in. Not a unit: no idle, attack or corpse.

  tools/blender-sprites/den_guard/run.sh [--dirs s,e | --out DIR | --ss 4]

It began as a copy of the approved rogue family (../rogues/rogue.py; the same file redrew the Assassin byte for byte, see ../den_silencer)
before anything was changed. Camera, light, ray cast, per-pixel decision, outline and export are the roster's (raycore.py, denfig.py);
the figure is new.

WHO HE IS
  The sort you forget: human height, a leather cap with ear flaps, a dirty yellow-brown cloth over nose and mouth, a dull green shirt under
  a sleeveless leather jerkin, plain trousers, boots, a short club on his belt at the left hip, nothing in his hands.

Output (./out/enter, cell 80, alpha 0 or 255, anchor (40, 72)): den_guard_{s,n,e,w}_walk.png (8 frames, a loop), den_guard_{s,e,w}.png (one
frame, at attention), den_guard_s_fall.png (8 frames; the last one lies there).

Model axes: X = side (+X is his LEFT), -Y = front, Z = up. Everything is written in sprite pixels: pt(x, y, rows).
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

UNIT = "den_guard"
TOP_ROW = 24                   # the top of the cap in the s still (outline row): 49 px

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "skin":    ("6b4532", "9c6c4c", "c99872", "e3b993", "e3b993"),
    "jerkin":  ("402b1d", "6b4a30", "8a6440", "a87a4c", "a87a4c"),
    "line":    ("261b16",) * 5,
    "shirt":   ("2e3626", "4d5a3a", "6f7c54", "8d9a6c", "8d9a6c"),
    "cap":     ("261b16", "402b1d", "5e4530", "7d6044", "7d6044"),
    "cloth":   ("5a4220", "806028", "a6803a", "c09c52", "c09c52"),
    "trous":   ("2a2624", "443d38", "655c53", "80766a", "80766a"),
    "boot":    ("261b16", "402b1d", "5e4530", "7d6044", "7d6044"),
    "wood":    ("4a3320", "7a5836", "a37e50", "a37e50", "a37e50"),
    "metal":   ("80766a", "80766a", "c4c6c4", "c4c6c4", "c4c6c4"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("skin", "skin", 1.2, -0.10, 0.32, 0.72, 0, False),
    ("socket", "skin", 1.2, 0.10, 0.60, 9, 0, False),
    ("jerkin", "jerkin", 1.0, -0.10, 0.36, 0.69, 1, True),
    ("line", "line", 1.2, 0, 9, 9, 0, False),
    ("shirt", "shirt", 1.1, -0.10, 0.34, 0.74, 0, False),
    ("cap", "cap", 1.0, -0.10, 0.30, 0.68, 0, False),
    ("cloth", "cloth", 1.1, -0.05, 0.36, 0.70, 0, False),

    ("trous", "trous", 1.0, -0.10, 0.34, 0.74, 0, True),
    ("boot", "boot", 1.0, 0.06, 0.50, 0.82, 0, False),
    ("belt", "boot", 1.2, -0.10, 0.55, 9, 0, False),
    ("wood", "wood", 1.2, -0.10, 0.40, 9, 0, False),
    ("metal", "metal", 1.3, -0.10, 0.50, 9, 0, False),
]
GROUPS = ["", "torso", "tail", "belt", "collar", "head", "cloth", "cap", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r", "club"]
rig = Rig("120d10", RAMPS, REGIONS, GROUPS)
C_OUT, RI = rig.outline, rig.ri
C_DARK, C_WHITE = rig.ci("261b16"), rig.ci("e3b993")

# ------------------------------------------------------------------- bones ----
HIP, WST, NECK = pt(0, 0.4, 20.0), pt(0, 0.3, 23.0), pt(0, 0.0, 34.2)
SHO, HJ = pt(5.7, 0.3, 32.0), pt(2.5, 0.4, 19.2)
BN = Bones(HIP, WST, NECK, SHO, HJ, 8.2 * U, 8.0 * U, 10.0 * U, 10.2 * U, 2.2)

# ------------------------------------------------------------------- parts ----
rig.part("torso", ptube([(20.4, 4.9, 3.8, 0, 0.3), (23.0, 4.8, 3.8, 0, 0.3), (27.0, 5.7, 4.2, 0, 0.1), (30.6, 6.2, 4.1, 0, 0.1), (32.8, 5.2, 3.4, 0, 0.1), (34.4, 2.6, 2.3)], seg=32), "jerkin", group="torso")


def tail_fn(u, v):
    a = 2 * math.pi * u
    slit = max(0.0, math.cos(a)) ** 24           # it is open in front
    r = 22.8 - (22.8 - 15.6 - 1.6 * slit) * v
    return tuple(pt((4.8 + 1.5 * v) * math.sin(a), 0.4 - (3.9 + 1.2 * v) * math.cos(a), r))


rig.part("tail", band(tail_fn, 72, 8), "jerkin", "line", group="tail", center=axis_center)
rig.part("belt", ptube([(21.4, 4.6, 3.6, 0, 0.3), (21.7, 5.6, 4.7, 0, 0.3), (23.4, 5.5, 4.6, 0, 0.3), (23.7, 4.6, 3.6, 0, 0.3)], seg=32, sub=1, caps=(False, False)), "belt", group="belt", center=axis_center, caster=False)
rig.part("collar", ptube([(32.0, 3.8, 3.4, 0, 0.0), (32.8, 4.6, 4.2, 0, 0.0), (34.2, 4.3, 4.0, 0, 0.0), (35.2, 3.0, 2.9, 0, 0.0)], seg=28), "shirt", group="collar", caster=False)
rig.part("neck", ptube([(32.0, 2.3, 2.3), (36.5, 2.3, 2.3)], seg=16), "skin", group="head", caster=False, center=axis_center)

rig.part("head", ptube([(34.6, 1.6, 1.8, 0, -0.8), (35.8, 3.4, 3.6, 0, -0.6), (38.0, 4.7, 4.9, 0, -0.3), (41.0, 5.0, 5.2, 0, 0.0), (43.6, 4.6, 4.9, 0, 0.1), (45.4, 3.0, 3.2, 0, 0.1), (46.0, 0.8, 0.8, 0, 0.1)], seg=32), "skin", group="head", caster=False)


def cloth_fn(u, v):
    """The neckerchief drawn up over nose and mouth: a point in front, tied behind."""
    a = 2 * math.pi * u
    f = max(0.0, math.cos(a))
    top = 40.7 + 0.7 * f ** 6 - 0.4 * max(0.0, -math.cos(a))
    low = 35.8 - 3.4 * f ** 2.5 + 1.0 * max(0.0, -math.cos(a))
    r = top - (top - low) * v
    out = 0.55 + 0.75 * f ** 10 * (1 - v) + 0.5 * math.sin(math.pi * v)
    k = float(np.interp(r, [32, 35.8, 38.0, 41.0], [3.9, 3.7, 4.7, 5.0]))
    return tuple(pt((k + out) * math.sin(a), -0.3 - (k + 0.25 + out) * math.cos(a), r))


rig.part("cloth", band(cloth_fn, 64, 8), "cloth", "cloth", group="cloth", center=axis_center, caster=False)
_ck = [catmull([tuple(pt(*q)) for q in p], 4) for p in ([(0.8, 5.4, 38.4), (1.8, 7.0, 37.4), (2.4, 7.2, 34.6)], [(0.4, 5.4, 38.4), (0.6, 7.0, 37.0), (0.4, 7.0, 34.0)])]
rig.part("cknot", merge(pball(2.2, 2.0, 2.0, (0.2, 5.6, 38.0), nu=8, nv=6), *[sweep(p, lambda t: (0.75 + 0.25 * t) * U, seg=6, up=(1, 0, 0.3)) for p in _ck]), "cloth", group="cloth", center=path_center(*_ck), caster=False)


def cap_fn(u, v):
    """A cap of leather, close to the skull, with flaps over the ears."""
    a = 2 * math.pi * u
    side = abs(math.sin(a)) ** 14
    low = 45.2 - 5.4 * side - 3.2 * max(0.0, -math.cos(a)) ** 0.7
    if v < 0.45:
        r = low + (45.4 - low) * v / 0.45
        k = 5.6 - 0.10 * (1 - v / 0.45)
    else:
        q = min((v - 0.45) / 0.48, 1.0) * math.radians(72)
        r, k = 45.4 + 2.6 * math.sin(q), (5.6 * math.cos(q) ** 0.8 if v < 0.98 else 0.02)       # flat on top
    return tuple(pt(k * math.sin(a), 0.1 - (k + 0.15) * math.cos(a), r))


rig.part("cap", band(cap_fn, 64, 18), "cap", "line", group="cap", center=lambda p: (0.0, 0.0, min(p[2], pt(0, 0, 43.0)[2])), caster=False)
HEAD = ("head", "neck", "cloth", "cknot", "cap")
EYE = pt(2.1, -5.0, 41.7)

for _s in "rl":
    rig.part(f"arm_{_s}", utube([(1.4, 1.2, 1.3), (0.0, 2.4, 2.5), (-4.0, 2.2, 2.3), (-8.2, 1.9, 2.0), (-9.0, 1.2, 1.2)], seg=18), "shirt", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-0.9, 1.3, 1.3), (0.6, 1.95, 2.0), (4.0, 1.85, 1.9), (6.6, 1.6, 1.6), (7.0, 1.2, 1.2)], seg=16), "shirt", group=f"fore_{_s}", center=axis_center, caster=False)
    rig.part(f"hand_{_s}", ball(2.9, 3.0, 3.6, (0, 0, 0.8), 0.8, 0.8, 12, 8), "skin", group=f"hand_{_s}", caster=False)
for _s in "lr":
    rig.part(f"leg_{_s}", utube([(1.0, 1.6, 1.8), (0.0, 2.8, 3.0), (-5.0, 2.6, 2.8), (-9.0, 2.2, 2.4), (-10.6, 1.6, 1.7)], seg=18), "trous", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(1.0, 1.7, 1.8), (0.0, 2.25, 2.4), (-3.0, 2.2, 2.35), (-3.2, 2.6, 2.75), (-6.6, 2.35, 2.5), (-10.2, 2.0, 2.1), (-10.8, 1.4, 1.5)], seg=18, sub=2), "trous", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", merge(ball(3.8, 7.6, 2.8, (0, -1.7, -0.8), 0.8, 0.85, 12, 6), ball(3.4, 3.4, 3.0, (0, 0.3, 0.2), 0.9, 0.9, 10, 6)), "boot", group=f"foot_{_s}", caster=False, center=seg_center(((0, 0, 0), (0, -3.4 * U, -0.8 * U))))

_cl = [tuple(pt(5.6, 0.4, 24.4)), tuple(pt(6.2, 0.7, 21.5)), tuple(pt(6.6, 1.2, 17.6)), tuple(pt(6.9, 1.7, 13.0))]
_clp = catmull(_cl, 5)
rig.part("club", sweep(_clp, lambda t: float(np.interp(t, [0, 0.06, 0.3, 0.62, 0.92, 1.0], [0.7, 1.05, 0.9, 1.6, 1.95, 1.2])) * U, seg=10, up=(0, 1, 0)), "wood", group="club", center=path_center(_clp), caster=False)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

BODY = ["torso", "tail", "belt"]
ARMS = ["arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
rig.set_gap(BODY, BODY, 9.0, both=True)
rig.set_gap(["head", "cloth", "cap"], ["head", "cloth", "cap"], 9.0, both=True)
rig.set_gap("head", "cap", 0.020)
rig.set_gap("head", "cloth", 9.0, both=True)
rig.set_gap(BODY + ["collar"] + ARMS, ["head", "cloth", "cap"], 0.014)
rig.set_gap("collar", "cloth", 0.008, both=True)
rig.set_gap(["torso", "arm_r", "arm_l"], "collar", 0.012)
rig.set_gap(BODY, ARMS, 0.014)
rig.set_gap(LEGS, "tail", 0.010)
rig.set_gap("tail", LEGS, 0.012)
rig.set_gap(BODY + ARMS + LEGS, "club", 0.010, both=True)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    _b = "r" if _s == "l" else "l"
    rig.set_gap([f"leg_{_s}", f"shin_{_s}", f"foot_{_s}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.020)


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    hd = pidx == PN["head"]
    reg[hd & (y < -1.0) & (r > 41.2) & (r < 42.6)] = RI["socket"]
    reg[hd & (y > 1.5) & (r > 36.0)] = RI["cap"]                          # short dark hair at the nape

    to = pidx == PN["torso"]
    fr = to & (y < 0)
    reg[fr & (x > -0.95) & (x < 0.0)] = RI["line"]                        # laced up in front
    reg[fr & (np.abs(np.abs(x) - 1.3) < 0.55) & (np.abs((r - 25.6) % 2.8 - 1.4) < 0.5) & (r < 32)] = RI["line"]
    reg[to & (y > 0) & (x > 0.0) & (x < 0.9)] = RI["line"]                # the seam down his back
    be = (pidx == PN["belt"]) & (y < 0) & (np.abs(x - 0.1) < 1.3)
    reg[be] = RI["metal"]
    cp = (pidx == PN["cap"]) & ~backf
    reg[cp & (x > -0.9) & (x < 0.0) & (y < 0) & (r > 44.6)] = RI["line"]
    reg[cp & (x > 0.0) & (x < 0.9) & (y >= 0) & (r > 43.0)] = RI["line"]
    for s in "lr":
        sh = pidx == PN[f"shin_{s}"]
        reg[sh & (z < -3.1)] = RI["boot"]
        fo = pidx == PN[f"fore_{s}"]
        reg[fo & (z > 5.2)] = RI["cap"]                                   # a leather cuff
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0)
VIEW_YAW = {0: 0.0, 90: -16.0, 180: 0.0, 270: 16.0}      # the head turns a little to the picture, so the eyes show
VIEW_PITCH = {0: -17.0, 90: -5.0, 180: 0.0, 270: -5.0}   # and is held up to it: seen from above, the slit between cap and cloth would close
FEET0 = ((3.0, -0.2, 0.0, 12.0, 0.0), (-3.0, -0.2, 0.0, -12.0, 0.0))
LIE = 44.0                     # he comes to lie turned across the picture


def base_pose():
    return dict(b=(0.0, 0.0, 0.0), pel=(0.0, 0.0, 0.0), tor=(0.0, 0.0, 0.0), h=(0.0, 4.0, 0.0), rigid=True, hd=(0, 0), feet=FEET0, knee=(0.12, 0.12), rh=("p", (-3.0, -5.4, 23.2)), lh=("p", (3.0, -5.4, 23.2)),
                er=(-0.95, 0.35, -0.2), el=(0.95, 0.35, -0.2), turn=0.0, tum=False, low=0.0, cx=0.0, eyes=1)


def channels(anim, f, deg=0):
    C = base_pose()
    if anim == "walk":         # a plain tread, the arms swing, he has done this round a hundred times
        i = int(f) % 8
        c = math.cos(2 * math.pi * i / 8)
        bob = [-1, 0, 1, 0, -1, 0, 1, 0][i]
        fl, fr = foot_run(i / 8, 2.7, 8.0, -0.6, 13.0, 3.0, 0.58, 34.0), foot_run(i / 8 + 0.5, -2.7, -8.0, -0.6, 13.0, 3.0, 0.58, 34.0)
        C.update(b=(0.0, 0.0, 0.5 * bob - 0.8), pel=(-6.0 * c, 3.0, 0.0), tor=(9.0 * c, 4.0, 0.0), h=(-3.0 * c, -2.0, -0.6 * c), feet=(fl, fr), knee=(0.10, 0.10),
                 rh=("t", (-7.6, 0.2 - 4.6 * c, 18.4 + 0.8 * abs(c))), lh=("t", (7.6, 0.2 + 4.6 * c, 18.4 + 0.8 * abs(c))), er=(-0.5, 0.9, 0.0), el=(0.5, 0.9, 0.0))
    elif anim == "fall":
        i = int(f)
        turn = LIE * [0, 0, 0, 0.08, 0.22, 0.55, 0.94, 1.0][i]
        C.update(turn=turn, cx=[0, 0, 0, 0, 0, 0.35, 0.9, 1.0][i])
        STEP = ((3.0, -4.2, 0.0, 9.0, 0.0), (-3.0, 3.4, 0.0, -9.0, 22.0))
        if i == 0:             # he stops in his step
            C.update(b=(0.0, 0.0, -0.8), pel=(0.0, 3.0, 0.0), tor=(0.0, 4.0, 0.0), h=(0.0, -2.0, 0.0), feet=STEP, rh=("t", (-7.8, -2.6, 18.6)), lh=("t", (7.8, 1.2, 18.4)), er=(-0.6, 0.9, 0.0), el=(0.6, 0.9, 0.0))
        elif i in (1, 2):      # jerks upright, the eyes wide; held
            C.update(b=(0.0, 0.4, 0.4), pel=(0.0, -2.0, 0.0), tor=(0.0, -6.0, 0.0), h=(0.0, 12.0, 0.0), feet=((3.0, -3.0, 0.0, 9.0, 12.0), (-3.0, 3.2, 0.0, -9.0, 34.0)), rh=("t", (-10.4, -3.2, 21.6)), lh=("t", (10.4, -2.8, 21.8)), er=(-0.8, 0.6, 0.2), el=(0.8, 0.6, 0.2), eyes=2)
        elif i == 3:           # the knees go
            C.update(b=(0.0, 0.6, -5.4), pel=(0.0, 4.0, 0.0), tor=(-4.0, 8.0, 0.0), h=(6.0, 14.0, 4.0), feet=((3.0, 1.4, 0.0, 9.0, 34.0), (-3.0, 4.2, 0.0, -9.0, 44.0)), knee=(0.2, 0.2), rh=("t", (-9.0, -1.6, 17.6)), lh=("t", (9.0, -1.2, 17.6)), er=(-0.7, 0.8, 0.2), el=(0.7, 0.8, 0.2), eyes=0)
        elif i == 4:           # on his knees
            C.update(b=(0.0, 1.0, -9.4), pel=(0.0, 4.0, 0.0), tor=(-4.0, 14.0, 2.0), h=(6.0, 22.0, 6.0), feet=((3.4, 9.6, 0.4, 9.0, 86.0), (-3.4, 9.8, 0.4, -9.0, 86.0)), knee=(0.2, 0.2), rh=("t", (-7.8, -1.6, 16.6)), lh=("t", (7.8, -1.4, 16.6)), er=(-0.7, 0.8, 0.2), el=(0.7, 0.8, 0.2), eyes=0)
        elif i == 5:           # tips forward
            C.update(low=1.0, rigid=False, b=(0.0, -2.0, -9.8), pel=(0.0, 40.0, 0.0), tor=(-4.0, 16.0, 2.0), h=(4.0, 14.0, 6.0), feet=((3.4, 9.4, 0.4, 9.0, 88.0), (-3.4, 9.6, 0.4, -9.0, 88.0)), knee=(0.2, 0.2), rh=("t", (-7.6, -0.6, 17.6)), lh=("t", (7.6, -0.4, 17.6)), er=(-0.6, 0.8, 0.4), el=(0.6, 0.8, 0.4), eyes=0)
        else:                  # on his face; and he lies there
            u = 1.0 if i == 6 else 0.0
            C.update(low=1.0, rigid=False, b=(0.0, -1.0, -16.6 + 1.4 * u), pel=(2.0, 88.0 - 6.0 * u, 0.0), tor=(-3.0, 1.0 + 5.0 * u, 0.0), h=(26.0, -6.0 + 6.0 * u, 6.0), feet=((4.2, 23.0 - 1.6 * u, 0.8 + 4.0 * u, 26.0, 80.0), (-0.6, 24.0 - 2.0 * u, 0.8 + 3.0 * u, -16.0, 80.0)), knee=((0.5, 0.0, 0.4), (0.5, 0.0, 0.4)),
                     rh=("w", (-9.6, -4.0, 1.6 + 1.6 * u)), lh=("w", (10.0, -7.0, 1.6 + 2.0 * u)), er=(-0.9, 0.0, 0.3), el=(0.9, 0.0, 0.3), eyes=0)
    return C


CX = {}


def pose(anim, f, deg, probe=False):
    C = channels(anim, f, deg)
    if not C["low"]:
        C["h"] = (C["h"][0], C["h"][1] + VIEW_PITCH.get(deg, 0.0) * (1.0 if C["eyes"] else 0.4), C["h"][2])
    SK = BN.skeleton(cam, C, deg, VIEW_YAW.get(deg, 0.0))
    ROOT, BP, BT, HW = SK["ROOT"], SK["BP"], SK["BT"], SK["HW"]
    W = np.zeros((rig.nv, 3))
    for p_ in PARTS:
        n, V = p_["name"], p_["V"]
        if n in HEAD:
            W[p_["sl"]] = xform(HW, V)
            continue
        if n in ("torso", "collar"):
            Vr = xform(BT, V)
        elif n in ("tail", "belt", "club"):
            Vr = xform(BP, V)
            if n == "tail":
                for s_ in "lr":
                    S_, K_, A_, _m = SK["legs"][s_]
                    Vr = push_out(Vr, S_, K_, 3.2 * U)
        else:
            Vr = BN.limb(n, V, SK)
        W[p_["sl"]] = xform(ROOT, Vr)
    if C["low"]:
        W[:, 2] = np.maximum(W[:, 2], 0.0)
    move = np.zeros(3)
    if C["cx"] and not probe:
        if deg not in CX:      # lying, he is in the middle of the cell
            xs = pose("fall", 7, deg, probe=True)[:, 0]
            CX[deg] = -0.5 * float(xs.min() + xs.max())
        m = np.array([CX[deg] * C["cx"], 0, 0])
        W, move = W + m, move + m
    if probe:
        return W
    if C["low"] or anim == "fall" and f > 2:
        m = np.array([0, ground(W, cam, squash=False), 0])
        W, move = W + m, move + m
    else:
        ground(W, cam)
    lat = float(ROOT[:3, 0] @ VIEW)
    far = [f"{n}_{s_}" for n in ("arm", "fore", "hand", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if not C["low"] else []
    return dict(W=W, C=C, deg=deg, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), up=HW[:3, :3] @ np.array([0, 0, 1.0]), far=far)


# --------------------------------------------------------------- the picture ---
def paint(B, P, prev=None):
    C, N = P["C"], cam.cell
    S = rig.shade(B, prev, rigid=("head", "cloth", "cap") if C["rigid"] else (), darker=P["far"], thin=("club",))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    if not C["low"]:           # no single pixel standing on the crown of the cap in one frame and not in the next
        t = int(np.nonzero(solid.any(1))[0].min())
        if solid[t].sum() <= 2:
            img[t], solid[t] = -1, False
    edge = solid & (g == rig.gi("cloth")) & shifted(solid & (g == rig.gi("head")), 1, 0)      # the hem of the cloth against the skin, one pixel
    img[edge] = C_DARK
    if C["eyes"] and float(P["fwd"] @ VIEW) > 0.16:
        hd = solid & (g == rig.gi("head")) & ~S["line"]
        (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
        wide = abs(ax - bx) >= 3.4
        for k, (x, y) in enumerate(((ax, ay), (bx, by))):
            if not wide and k != (0 if P["fwd"][0] > 0 else 1):
                continue
            x0, y0 = int(math.floor(x)), int(math.floor(y))
            rows = [r_ for r_ in range(y0 - 4, y0 + 5) if hd[r_, x0]]
            if not rows:
                continue
            y0 = rows[0] + (1 if len(rows) > 2 else 0)       # the slit between cap and cloth: under its first row of skin
            px = [(0, 0, C_DARK)] if C["eyes"] == 1 else [(0, 0, C_DARK), (0, -1, C_WHITE), (-1 if k == 0 else 1, 0, C_WHITE), (-1 if k == 0 else 1, -1, C_WHITE), (0, 1, C_WHITE)]
            for dx, dy, c in px:
                if hd[y0 + dy, x0 + dx]:
                    img[y0 + dy, x0 + dx] = c
    img[~solid & grow(solid)] = C_OUT
    img[:1], img[N - 7:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None]], -1)
    return img, S, ref


ENTER = [dict(name=f"{UNIT}_{d}_walk", dir=d, n=8, anim="walk", loops=[(0, 7)]) for d in "snew"] + [dict(name=f"{UNIT}_{d}", dir=d, n=1, anim="idle") for d in "sew"] + [dict(name=f"{UNIT}_s_fall", dir="s", n=8, anim="fall", fresh=(0, 5, 6))]
den = Den(UNIT, HERE, rig, cam, pose, paint, decals, anims=(), enters=ENTER, bodies=False)
den.fit(TOP_ROW, ("cap",), ("foot_l", "foot_r"))
den.run()
