"""The Treasure Goblin (unit id `treasure_goblin`): Grubbins the shopkeeper's no-good cousin. He grins, and he runs.

  tools/blender-sprites/goblin/run.sh [--quick | --dirs se,ne | --anims walk,death | --enter-only | --no-gif | --out DIR | --ss 4]

It began as a copy of the Cutpurse (../den_cutpurse; the copy redrew the installed Cutpurse pixel for pixel, 48 files of 48, before anything was
changed): the same camera, light, ray cast, per-pixel decision, outline and export (raycore.py, denfig.py). The head, the hands and the greens are
those of Grubbins as the shop shows him now (../grubbins/gob.py -> public/sprites/shop/counter): his skin ramp (GP d s S l L), the bald round skull, the
long level ears with the brown inside and the tear in the left one, the lit nose, the heavy lids over split amber eyes, the pegged grin with one gold
tooth, the long fingers, and his old velvet. New: the body, the mask, the rags, the sack, the loot and all the poses.

WHAT KEEPS THE SMALL THINGS STEADY
  The head moves in whole pixels. Eyes, grin and tooth are stamps, seated once for every way the head faces. Coins on the floor are stamps.

Output (./out): cell 96, alpha 0 or 255, foot point (48, 88). treasure_goblin_<dir>.png, _{idle,walk,attack,death}.png (8 frames), _corpse_<dir>.png in
eight real facings; treasure_goblin_s_pop.png (9 frames) and treasure_goblin_s_cheer.png (4), south only. What each frame is: CLIPS.md.

Model axes: X = side (+X is his LEFT), -Y = front, Z = up. Everything is written in sprite pixels: pt(x, y, rows).
"""

import math
import os
import shutil
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from raycore import *          # noqa: E402,F401,F403
from denfig import *           # noqa: E402,F401,F403

UNIT = "treasure_goblin"
CELL = 96
TOP_ROW = 33                   # the top of his bald head in the s still, counted in a cell of 80 (outline row): 40 px with the foot row

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge.  skin, ear, vest and gold are Grubbins's own (eng.py: skin, skinin, velvet, gold)
    "skin":    ("47591f", "6b7c2b", "949c3d", "c4c266", "c4c266"),
    "ear":     ("4b3020", "8d6a3c", "b08f55", "b08f55", "b08f55"),
    "black":   ("1c171b", "1c171b", "3a3036", "3a3036", "3a3036"),
    "vest":    ("45121b", "6a1c22", "95302a", "c2563c", "c2563c"),
    "dark":    ("1c171b",) * 5,
    "line":    ("47591f",) * 5,
    "trous":   ("26293a", "3c4358", "5b657e", "8590a4", "8590a4"),
    "patch":   ("7c5230", "a9773f", "d0a060", "d0a060", "d0a060"),
    "sack":    ("5a3a24", "876038", "b08a54", "d6b67c", "d6b67c"),
    "gold":    ("8f6022", "d9ab48", "fbe392", "fff0b8", "fff0b8"),
    "gdark":   ("8f6022",) * 5,
    "wax":     ("f6ecd0",) * 5,
    "gem":     ("95302a", "c2563c", "c2563c", "c2563c", "c2563c"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("skin", "skin", 1.1, -0.10, 0.34, 0.80, 0, False),
    ("nose", "skin", 1.4, -0.45, -0.05, 0.52, 0, False),
    ("ear", "skin", 1.1, -0.25, 0.22, 0.72, 0, False),
    ("earin", "ear", 1.2, -0.10, 0.45, 9, 0, False),
    ("rib", "line", 1.2, 9, 9, 9, 0, False),
    ("mask", "black", 1.3, 0.0, 0.80, 9, 0, False),
    ("vest", "vest", 1.0, -0.10, 0.36, 0.76, 0, True),
    ("lining", "dark", 1.0, 9, 9, 9, 0, False),
    ("vpatch", "trous", 1.2, -0.30, 0.10, 0.80, 0, False),
    ("trous", "trous", 1.0, -0.10, 0.36, 0.80, 0, True),
    ("tpatch", "patch", 1.3, 0.05, 0.55, 9, 0, False),
    ("kpatch", "sack", 1.3, 0.00, 0.55, 9, 0, False),
    ("rope", "patch", 1.3, -0.10, 0.30, 9, 0, False),
    ("sack", "sack", 1.0, -0.12, 0.36, 0.74, 0, False),
    ("seam", "dark", 0.9, 9, 9, 9, 0, False),
    ("spat1", "vest", 1.2, -0.15, 0.40, 0.92, 0, False),
    ("spat2", "trous", 1.2, -0.15, 0.40, 0.92, 0, False),
    ("spat3", "patch", 1.2, -0.15, 0.40, 9, 0, False),
    ("gold", "gold", 1.6, -0.12, 0.62, 0.96, 0, False),
    ("gdark", "gdark", 1.2, 9, 9, 9, 0, False),
    ("wax", "wax", 1.6, 9, 9, 9, 0, False),
    ("gem", "gem", 1.7, 0.00, 9, 9, 0, False),
]
GROUPS = ["", "torso", "vest", "hips", "belt", "head", "nose", "ear_l", "ear_r", "knot", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r",
          "sack", "rope", "candle", "wax", "crown", "cup1", "cup2", "chain", "heap", "burst"]
rig = Rig("0b090d", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
HUE = {"k": rig.ci("1c171b"), "W": rig.ci("fff0b8"), "Y": rig.ci("ffc24a"), "y": rig.ci("d9691c"), "s": rig.ci("47591f"), "S": rig.ci("6b7c2b"), "l": rig.ci("949c3d"), "w": rig.ci("f6ecd0"), "G": rig.ci("ffc24a"), "m": rig.ci("45121b")}
C_COIN, C_COIN_L, C_COIN_D = rig.ci("d9ab48"), rig.ci("fbe392"), rig.ci("8f6022")

# ------------------------------------------------------------------- bones ----
HIP, WST, NECK = pt(0, 0.6, 13.6), pt(0, 0.4, 15.6), pt(0, -1.2, 23.6)
SHO, HJ = pt(5.0, 0.4, 22.2), pt(2.4, 0.5, 13.0)
BN = Bones(HIP, WST, NECK, SHO, HJ, 7.4 * U, 7.8 * U, 8.4 * U, 8.4 * U, 2.0)

# ------------------------------------------------------------------- parts ----
rig.part("torso", ptube([(13.8, 3.4, 2.7, 0, 0.5), (15.8, 3.2, 2.5, 0, 0.4), (18.4, 4.3, 3.2), (21.2, 4.7, 3.2), (23.0, 3.4, 2.5, 0, -0.2), (24.4, 1.9, 1.8, 0, -0.9), (26.4, 1.7, 1.7, 0, -1.4)], seg=28), "skin", group="torso")
VEST_A = lambda v: 0.34 + 0.26 * v        # how far the front stands open, in radians each way


def vest_fn(u, v):
    """Grubbins's cast-off velvet waistcoat: open in front, too wide, the hem in rags."""
    a0 = VEST_A(v)
    a = a0 + (2 * math.pi - 2 * a0) * u
    low = 12.2 + 0.9 * math.sin(4 * a + 0.5) + 2.0 * max(0.0, math.sin(3 * a + 1.7)) ** 6
    r = float(np.interp(v, [0, 0.12, 0.45, 1.0], [25.0, 23.8, 19.6, low]))
    rx, ry = float(np.interp(v, [0, 0.12, 0.45, 1.0], [2.7, 5.3, 5.6, 6.6])), float(np.interp(v, [0, 0.12, 0.45, 1.0], [2.5, 3.7, 4.2, 5.2]))
    f = 1.0 + 0.05 * v * math.cos(7 * a)
    return tuple(pt(rx * f * math.sin(a), 0.2 - ry * f * math.cos(a), r))


NVU, NVV = 72, 10
_vv = [vest_fn(i / NVU, j / NVV) for j in range(NVV + 1) for i in range(NVU + 1)]
_vf = [(j * (NVU + 1) + i, j * (NVU + 1) + i + 1, (j + 1) * (NVU + 1) + i + 1, (j + 1) * (NVU + 1) + i) for j in range(NVV) for i in range(NVU)]
rig.part("vest", (_vv, _vf), "vest", "lining", group="vest", center=axis_center)
rig.part("hips", ptube([(9.8, 3.0, 2.6, 0, 0.5), (11.4, 4.3, 3.7, 0, 0.5), (14.0, 4.1, 3.5, 0, 0.5), (15.6, 3.7, 3.1, 0, 0.4)], seg=28), "trous", group="hips")
_kp = [catmull([tuple(pt(*q)) for q in p], 3) for p in ([(-0.6, -3.6, 14.9), (-1.4, -4.6, 13.4), (-1.9, -4.7, 10.8)], [(-0.2, -3.6, 14.9), (0.7, -4.7, 13.2), (0.5, -4.8, 11.6)])]
rig.part("belt", merge(ptube([(14.2, 3.6, 3.0, 0, 0.4), (14.4, 4.6, 4.0, 0, 0.4), (15.5, 4.5, 3.9, 0, 0.4), (15.7, 3.6, 3.0, 0, 0.4)], seg=28, sub=1, caps=(False, False)), pball(2.2, 2.0, 1.9, (-0.4, -3.9, 14.9), nu=8, nv=6), *[sweep(p, 0.62 * U, seg=6, up=(0, 1, 0)) for p in _kp]),
         "rope", group="belt", caster=False, center=lambda p: axis_center(p) if p[2] > pt(0, 0, 14.0)[2] else path_center(*_kp)(p))

# ---- the head: Grubbins's skull and cheeks on a meaner chin, bald; the long nose; the mask's knot
rig.part("head", ptube([(22.2, 1.0, 1.0, 0, -5.0), (23.0, 2.9, 2.6, 0, -4.7), (25.6, 5.2, 4.8, 0, -3.6), (29.4, 6.9, 6.2, 0, -2.6), (32.8, 7.2, 6.7, 0, -2.0), (35.8, 6.4, 6.1, 0, -1.7), (37.8, 4.2, 4.1, 0, -1.5), (38.6, 0.9, 0.9, 0, -1.4)], seg=36), "skin", group="head", caster=False)
_nz = catmull([tuple(pt(*q)) for q in [(0, -7.6, 34.2), (0, -10.2, 33.0), (0, -12.4, 31.0), (0, -12.3, 29.4)]], 4)
rig.part("nose", sweep(_nz, lambda t: float(np.interp(t, [0, 0.4, 0.75, 0.93, 1], [0.9, 1.25, 1.7, 1.45, 0.7])) * U, seg=10, up=(1, 0, 0)), "nose", group="nose", caster=False, center=path_center(_nz))
_tk = [catmull([tuple(pt(*q)) for q in p], 3) for p in ([(1.0, 4.2, 32.4), (3.0, 6.2, 32.0), (4.8, 7.0, 29.6), (5.2, 7.6, 27.0)], [(0.6, 4.2, 32.2), (1.0, 6.4, 30.6), (0.4, 7.4, 27.8), (1.2, 7.8, 25.8)])]
rig.part("knot", merge(pball(2.6, 2.2, 2.6, (0.8, 4.6, 32.4), nu=8, nv=6), *[sweep(p, lambda t: (0.7 + 0.35 * t) * U, seg=6, up=(0, 1, 0.3), flat=1.2) for p in _tk]), "mask", group="knot", caster=False, center=path_center(*_tk))
EYE, MOUTH = pt(3.3, -7.8, 32.6), pt(0, -7.0, 27.0)

# ---- the ears: gob.py's long cupped leaf, two skins thick, worked out anew for every pose (they do half the acting)
EN, EJ = 14, 6
EAR0 = pt(5.8, -1.4, 31.4)


def ear(side, lift=14.0, back=30.0, droop=2.0, L=15.0):
    """side +1 his left, -1 his right. lift: the tip raised (degrees); back: swept to the rear; droop: how far the tip hangs."""
    F_, B_ = [], []
    R = rot("z", back) @ rot("y", -lift)
    for i in range(EN + 1):
        t = i / EN
        w = 4.1 * (1 - t) ** 0.75 * (0.82 + 0.45 * math.sin(math.pi * min(t * 1.5, 1.0))) + 0.30
        up_, dn = w * 0.92, w * 0.95
        if side > 0 and i in (5, 6):         # Grubbins's old tear, the same ear, the same edge
            up_ *= 0.05
        if side < 0 and i in (8, 9):         # and one of his own
            dn *= 0.05
        for j in range(EJ + 1):
            v = j / EJ
            z = up_ * (1 - v) - dn * v - droop * t * t
            cup = math.sin(math.pi * v) * 1.3 * (1 - 0.8 * t)
            for O, y in ((F_, cup), (B_, cup + 1.1 * (1 - 0.5 * t))):
                p = R @ np.array([t * L - 0.6, y - 0.5, z])
                O.append(EAR0 * (side, 1, 1) + np.array([p[0] * side, p[1], p[2]]) * U)
    return np.array(F_ + B_)


_m0 = (EN + 1) * (EJ + 1)
_ef = []
for _i in range(EN):
    for _j in range(EJ):
        _a, _b, _c, _d = _i * (EJ + 1) + _j, _i * (EJ + 1) + _j + 1, (_i + 1) * (EJ + 1) + _j + 1, (_i + 1) * (EJ + 1) + _j
        _ef += [(_a, _b, _c), (_a, _c, _d), (_a + _m0, _c + _m0, _b + _m0), (_a + _m0, _d + _m0, _c + _m0)]
    _a, _d = _i * (EJ + 1), (_i + 1) * (EJ + 1)
    _ef += [(_a, _d, _d + _m0), (_a, _d + _m0, _a + _m0)]
    _a, _d = _a + EJ, _d + EJ
    _ef += [(_a, _d + _m0, _d), (_a, _a + _m0, _d + _m0)]
_k = EN * (EJ + 1)
for _j in range(EJ):
    _ef += [(_k + _j, _k + _j + 1, _k + _j + 1 + _m0), (_k + _j, _k + _j + 1 + _m0, _k + _j + _m0)]


def _volume(V, F):
    V, F = np.asarray(V), np.array(F)
    return float((V[F[:, 0]] * np.cross(V[F[:, 1]], V[F[:, 2]])).sum())


for _s, _sg in (("l", 1), ("r", -1)):
    _v = ear(_sg)
    _f = _ef if _volume(_v - _v.mean(0), _ef) > 0 else [tuple(reversed(q)) for q in _ef]
    _rs = [(i / EN, j / EJ, k) for k in (0, 1) for i in range(EN + 1) for j in range(EJ + 1)]
    rig.part(f"ear_{_s}", (_v, _f), "ear", group=f"ear_{_s}", caster=False, center="keep", rest=_rs)

# ---- arms and legs: sticks, with big hands and bigger feet


def fingers(curl, splay, sg, wig=(0, 0, 0)):
    """Three long fingers and a thumb in the hand's own space: +Z out of the wrist, they curl towards -Y. curl 0 straight .. 1 a fist."""
    g, paths = [], []
    for i in range(3):
        k = curl + wig[i]
        a = math.radians((i - 1) * splay)
        p = np.array([(i - 1) * 1.35, -0.2, 2.0])
        pts, th = [p], 0.0
        for q in (35.0, 75.0, 60.0):
            th += math.radians(q * k)
            p = p + np.array([math.sin(a) * math.cos(th), -math.sin(th), math.cos(a) * math.cos(th)]) * 1.55
            pts.append(p)
        paths.append([tuple(q * U) for q in pts])
    q0 = np.array([sg * 1.5, -0.6, 0.8])
    d = unitv((sg * (1.0 - 0.9 * curl), -0.3 - 0.9 * curl, 0.75))
    paths.append([tuple(q * U) for q in (q0, q0 + d * 1.5, q0 + d * 2.6 + np.array([-sg * 0.5 * curl, 0, 0.2]))])
    for p in paths:
        g.append(sweep(p, lambda t: (0.78 - 0.20 * t) * U, seg=6, up=(1, 0, 0)))
    return merge(*g), paths


for _s, _sg in (("r", -1), ("l", 1)):
    rig.part(f"arm_{_s}", utube([(1.2, 1.0, 1.1), (0.0, 1.9, 1.9), (-3.0, 1.55, 1.6), (-7.0, 1.15, 1.2), (-7.8, 0.8, 0.8)], seg=16), "skin", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-0.9, 1.0, 1.0), (0.4, 1.45, 1.45), (3.4, 1.35, 1.4), (7.4, 1.05, 1.1)], seg=14), "skin", group=f"fore_{_s}", center=axis_center, caster=False)
    _g, _p = fingers(0.3, 10, _sg)
    rig.part(f"hand_{_s}", merge(ball(3.5, 2.5, 3.4, (0, 0, 1.0), 0.8, 0.8, 12, 8), _g), "skin", group=f"hand_{_s}", caster=False, center=path_center(((0, 0, 0.4 * U), (0, 0, 1.6 * U)), *_p))
for _s, _sg in (("l", 1), ("r", -1)):
    rig.part(f"leg_{_s}", utube([(1.0, 1.4, 1.5), (0.0, 2.4, 2.5), (-4.0, 2.3, 2.4), (-7.8, 2.1, 2.2), (-9.0, 1.4, 1.5)], seg=16), "trous", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", merge(utube([(0.8, 1.5, 1.6), (0.0, 2.1, 2.2), (-2.4, 2.2, 2.3), (-4.4, 2.35, 2.45)], seg=16, sub=2, caps=(True, False)), utube([(-1.0, 1.1, 1.2), (-4.4, 1.25, 1.4, 0, 0.2), (-8.0, 1.0, 1.1), (-8.9, 0.9, 1.0)], seg=12, sub=2)), "trous", "lining", group=f"shin_{_s}", center=axis_center)
    _to = [((-1.5 + 1.5 * i), -5.4 - (0.5 if i == 1 else 0) - (0.3 if (i - 1) * _sg < 0 else 0), -1.15) for i in range(3)]      # the big toe is on the inside
    rig.part(f"foot_{_s}", merge(ball(3.9, 7.6, 2.2, (0, -2.0, -0.95), 0.8, 0.9, 12, 6), ball(2.6, 3.2, 2.8, (0, 0.5, 0.0), 0.9, 0.9, 10, 6), *[ball(1.55, 2.5, 1.6, q, nu=8, nv=6) for q in _to]), "skin", group=f"foot_{_s}", caster=False,
             center=lambda p, to=_to: np.array([0, min(max(p[1], -3.6 * U), 0.3 * U), -0.8 * U]) if p[1] > -4.6 * U else np.array(min(to, key=lambda q: abs(q[0] * U - p[0]))) * U)

# ---- the sack: its own space, the middle at 0, its tied neck up +Z; a candlestick stands out of the mouth
SK_TOP = 15.4


def sack_bulge(x, y, z):
    """Hard things push at the cloth from inside."""
    a = math.atan2(y, x)
    f = 1 + 0.035 * math.cos(3 * a + 0.8)
    n = unitv((x, y, z))
    for d, w, h in (((0.85, 0.25, 0.45), 0.36, 0.13), ((-0.80, 0.45, -0.05), 0.40, 0.11), ((0.25, 0.95, 0.10), 0.42, 0.08), ((-0.55, 0.10, 0.80), 0.34, 0.15), ((0.60, 0.70, -0.45), 0.38, 0.09), ((-0.35, -0.90, 0.2), 0.4, 0.05)):
        c = math.acos(max(-1.0, min(1.0, float(n @ unitv(d)))))
        f += h * math.exp(-(c / w) ** 2)
    return x * f, y * f, z * (1 + 0.4 * (f - 1))


def _ruffle(x, y, z):
    a, k = math.atan2(y, x), max(0.0, z / U - 16.5) / 2.5
    return x * (1 + 0.16 * k * math.cos(6 * a)), y * (1 + 0.16 * k * math.cos(6 * a)), z + 0.35 * U * k * math.sin(4 * a)


_sk = utube([(-14.6, 3.0, 2.8), (-14.0, 7.0, 6.2), (-11.0, 10.8, 9.4), (-5.6, 12.7, 10.8), (0.0, 12.9, 10.8), (5.6, 11.6, 9.8), (10.4, 8.0, 7.2), (13.6, 3.8, 3.7), (15.4, 2.3, 2.3), (16.6, 2.9, 2.9), (19.2, 5.0, 4.9), (19.5, 4.4, 4.3), (17.2, 1.8, 1.8)], seg=48, sub=3)
_sk = ([sack_bulge(x, y, z) if z < 13.0 * U else _ruffle(x, y, z) for x, y, z in _sk[0]], _sk[1])
rig.part("sack", _sk, "sack", group="sack", caster=False, center=lambda p: (0.0, 0.0, p[2]) if p[2] < 17.4 * U or math.hypot(p[0], p[1]) > 3.0 * U else (9.0 * p[0], 9.0 * p[1], 40 * U))


def _at(geo, x, y=0.0, z=0.0):
    return [(vx + x * U, vy + y * U, vz + z * U) for vx, vy, vz in geo[0]], geo[1]


_cp = [catmull([tuple(np.array(q) * U) for q in [(-4.6, 0, 9.4), (-4.5, 0, 7.0), (-2.6, 0, 5.4), (0, 0, 5.0), (2.6, 0, 5.4), (4.5, 0, 7.0), (4.6, 0, 9.4)]], 3)]
_cst = [(-4.6, 9.6), (0, 11.2), (4.6, 9.6)]
_sock = utube([(-0.6, 0.7, 0.7), (0.0, 1.75, 1.75), (1.5, 1.55, 1.55), (1.7, 0.6, 0.6)], seg=10, sub=1)
rig.part("candle", merge(utube([(-3.0, 0.8, 0.8), (3.4, 0.8, 0.8), (4.2, 1.7, 1.7), (5.2, 1.7, 1.7), (6.2, 0.9, 0.9), (10.6, 0.9, 0.9)], seg=10, sub=1), sweep(_cp[0], 0.80 * U, seg=8, up=(0, 1, 0)), *[_at(_sock, x, 0, z) for x, z in _cst]),
         "gold", group="candle", caster=False, center=path_center(*_cp, *[((x * U, 0, (z - 1) * U), (x * U, 0, (z + 1.6) * U)) for x, z in _cst], ((0, 0, -3 * U), (0, 0, 10.6 * U))))

rig.part("wax", merge(*[_at(utube([(1.4, 1.0, 1.0), (4.4 + 1.2 * k, 1.0, 1.0)], seg=8, sub=1), x, 0, z) for (x, z), k in zip(_cst, (0, 1, -0.6))]), "wax", group="wax", caster=False, center=path_center(*[((x * U, 0, (z + 1.4) * U), (x * U, 0, (z + 5) * U)) for x, z in _cst]))

# ---- the rope from the sack's neck over his left shoulder into his fist
NK_N = 13


def neck_path(ctrl):
    return [np.array(p) for p in catmull([tuple(c) for c in ctrl], 4)][:NK_N]


_np = neck_path([pt(0, 0, 20 + i * 2.0) for i in range(4)])
rig.part("rope", sweep(_np, 0.80 * U, seg=8, up=(0, 1, 0)), "rope", group="rope", caster=False, center=path_center([tuple(p) for p in _np]))

# ---- loot: a crown, two cups, a chain; the burst sack and what pours out of it. Each in its own space; not shown = shut up inside him
_cr = [ring(0, 4.6 * U, 4.6 * U, seg=40), ring(1.9 * U, 4.8 * U, 4.8 * U, seg=40)]
_cz = [2.2 + 5.0 * max(0.0, math.cos(5 * (2 * math.pi * i / 40 + 0.5 * math.pi))) ** 1.1 for i in range(40)]      # five points, one of them straight in front
_cr.append([(5.1 * U * math.cos(2 * math.pi * i / 40), 5.1 * U * math.sin(2 * math.pi * i / 40), _cz[i] * U) for i in range(40)])
rig.part("crown", loft(_cr, caps=(False, False)), "gold", "gdark", group="crown", caster=False, center=axis_center, smooth=True)
rig.part("cap", ball(8.8, 8.8, 2.4, (0, 0, 1.0), nu=16, nv=8), "lining", group="crown", caster=False)          # the dark inside it: nothing shows through
for _n in ("cup1", "cup2"):
    rig.part(_n, utube([(0.0, 0.2, 0.2), (0.0, 2.4, 2.4), (0.7, 2.2, 2.2), (1.3, 0.8, 0.8), (3.2, 0.8, 0.8), (4.0, 2.2, 2.2), (5.6, 3.0, 3.0), (8.0, 3.1, 3.1), (8.0, 2.5, 2.5), (6.6, 0.4, 0.4)], seg=20, sub=1),
             "gold", group=_n, caster=False, center=lambda p: (0, 0, p[2]) if p[2] < 7.0 * U or math.hypot(p[0], p[1]) > 2.7 * U else (0, 0, 40 * U))
CH_N = 25


def chain_geo(ctrl):
    pts = [np.array(p) for p in catmull([tuple(c) for c in ctrl], 8)][:CH_N]
    return sweep(pts, lambda t: (1.15 if int(round(t * (CH_N - 1))) % 4 in (1, 2) else 0.55) * U, seg=6, up=(0, 1, 0)), pts


_cg, _cq = chain_geo([pt(-6, -6, 20), pt(-3, -7, 13), pt(1, -7, 13), pt(4, -6, 20)])
rig.part("chain", _cg, "gold", group="chain", caster=False, center=path_center([tuple(p) for p in _cq]))


def burst_fn(u, v):
    """The empty sack lying down, sunk in folds; its seam is open along the front."""
    a = 2 * math.pi * u
    r = math.sin(0.5 * math.pi * min(v * 1.02, 1.0))
    h = 9.5 * math.cos(0.5 * math.pi * min(v, 1.0)) ** 0.75 * (1 + 0.13 * math.sin(3 * a + 1.0) + 0.09 * math.sin(5 * a))
    f = 1 + 0.07 * math.cos(4 * a + 0.4) + 0.05 * math.cos(7 * a)
    return ((11.5 * r * f) * math.cos(a) * U, (8.6 * r * f) * math.sin(a) * U, h * U)


NBU, NBV = 48, 12
_bv = [burst_fn(i / NBU, j / NBV) for j in range(NBV + 1) for i in range(NBU)]


def _torn(i, j):               # the open seam: a long wound facing -Y, from the top nearly to the floor
    a = (i + 0.5) / NBU * 360.0
    v = (j + 0.5) / NBV
    return abs(a - 268.0) < 44.0 * math.sin(math.pi * min(max((v - 0.22) / 0.86, 0.0), 1.0)) ** 0.7 + 6.0 * math.sin(j * 2.6 + i * 1.7)


_bf = [(j * NBU + i, j * NBU + (i + 1) % NBU, (j + 1) * NBU + (i + 1) % NBU, (j + 1) * NBU + i) for j in range(NBV) for i in range(NBU) if not (_torn(i, j) and j >= 3)]
_nk = utube([(1.0, 3.0, 3.4), (3.6, 1.7, 1.8), (5.0, 1.5, 1.5), (7.8, 3.3, 3.9), (7.9, 0.3, 0.3)], seg=16, sub=2)          # its tied neck, limp on the floor
_nk = ([(z + 8.6 * U, x + 2.0 * U, y + 3.2 * U) for x, y, z in _nk[0]], _nk[1])
rig.part("burst", merge((_bv, _bf), _nk), "sack", "lining", group="burst", caster=False, center=lambda p: (0, 0, -3 * U) if p[0] < 9.6 * U else (p[0], 2.0 * U, 3.2 * U))


def heap_fn(u, v):
    a = 2 * math.pi * u
    k = 1 + 0.10 * math.sin(4 * a) + 0.07 * math.sin(7 * a + 1)
    return ((7.2 * v * k * math.cos(a)) * U, (-6.4 + 5.4 * v * k * math.sin(a)) * U, (5.2 * (1 - v ** 1.5)) * U)


rig.part("heap", band(heap_fn, 32, 8), "gold", group="heap", caster=False, center=(0, -6.4 * U, -2 * U), smooth=False)
rig.freeze()
PN, PARTS = rig.pn, rig.parts
PROPS = ("crown", "cap", "cup1", "cup2", "chain", "heap", "burst")

BODY = ["torso", "vest", "hips", "belt"]
ARMS = ["arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
HEADS = ["head", "nose", "ear_l", "ear_r", "knot"]
LOOT = ["crown", "cup1", "cup2", "chain", "heap", "burst", "candle", "wax"]
rig.set_gap(BODY, BODY, 9.0, both=True)
rig.set_gap(["torso", "hips"], "vest", 0.010)
rig.set_gap(["head", "nose", "knot"], ["head", "nose", "knot"], 9.0, both=True)
rig.set_gap("head", ["ear_l", "ear_r"], 0.020)
rig.set_gap(["ear_l", "ear_r"], ["head", "nose", "knot"], 0.030)
rig.set_gap(BODY + ARMS + LEGS + ["ear_l", "ear_r"], ["head", "nose"], 0.014)
rig.set_gap(BODY, ARMS, 0.014)
rig.set_gap(["hips", "vest"], LEGS, 0.016)
rig.set_gap(LEGS, "vest", 0.010)
rig.set_gap(LEGS, "hips", 9.0)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    _b = "r" if _s == "l" else "l"
    rig.set_gap([f"leg_{_s}", f"shin_{_s}", f"foot_{_s}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.020)
rig.set_gap("sack", BODY + ARMS + LEGS + HEADS, 0.012, both=True)
rig.set_gap(["sack", "rope"], ["sack", "rope"], 0.012, both=True)
rig.set_gap([g for g in GROUPS if g not in ("rope", "hand_l")], "rope", 0.010)
rig.set_gap([g for g in GROUPS if g not in LOOT], LOOT, 0.010, both=True)
rig.set_gap(LOOT, LOOT, 0.012, both=True)
rig.set_gap("candle", "wax", 9.0, both=True)

PATCHES = [((0.10, 0.99, 0.05), 5.8, "spat1", 0.2), ((-0.86, 0.30, -0.42), 4.2, "spat2", 0.5), ((0.90, 0.42, -0.10), 4.0, "spat3", -0.3), ((0.55, -0.75, 0.40), 3.6, "spat2", 0.1), ((-0.62, 0.55, 0.55), 3.4, "spat3", 0.8), ((0.15, 0.10, -0.98), 5.0, "spat3", 0.4)]


def sack_marks(P, sel, reg):
    """Square patches sewn on, a dark stitch round each; the gathers under the string; the string."""
    n = P / np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-9)
    R_ = np.linalg.norm(P, axis=1) / U
    for d, r, name, tw in PATCHES:
        d = unitv(d)
        s = unitv(np.cross((0, 0, 1.0), d))
        t = np.cross(d, s)
        a, b = (n @ s) * R_, (n @ t) * R_
        a, b = a * math.cos(tw) + b * math.sin(tw), -a * math.sin(tw) + b * math.cos(tw)
        m = np.maximum(np.abs(a), np.abs(b) * 1.1)
        front = (n @ d) > 0.3
        reg[sel & front & (m < r)] = RI["seam"]
        reg[sel & front & (m < r - 1.0)] = RI[name]
    z = P[:, 2] / U
    an = np.arctan2(P[:, 1], P[:, 0])
    reg[sel & (z > 9.6) & (z < 14.2) & (np.cos(7 * an + 0.5) > 0.86)] = RI["seam"]
    reg[sel & (z > 14.4) & (z < 16.6)] = RI["rope"]
    reg[sel & (z > 17.0) & (np.hypot(P[:, 0], P[:, 1]) < 3.4 * U)] = RI["lining"]
    return reg


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    hd = pidx == PN["head"]
    band_ = np.interp(np.abs(x), [0, 3, 7], [0.0, 0.0, 0.5])
    reg[hd & (r + 0.10 * y > 30.0 + band_ * 0.8) & (r + 0.10 * y < 34.4 - band_)] = RI["mask"]
    to = pidx == PN["torso"]
    reg[to & (y < 0) & (np.abs(x) > 0.9) & (np.abs(x) < 3.6) & (np.abs(((r - 0.35 * np.abs(x) - 16.4) % 2.0) - 0.5) < 0.42) & (r > 16.6) & (r < 21.0)] = RI["rib"]
    ve = (pidx == PN["vest"]) & ~backf
    reg[ve & (x < -2.6) & (x > -6.0) & (y < 0) & (r > 14.2) & (r < 17.4)] = RI["vpatch"]
    reg[ve & (np.hypot(np.abs(x) - 3.6, r - 20.2) < 0.95) & (y < 0) & (x > 0)] = RI["gold"]        # the one button left
    reg[ve & (x > 0.4) & (x < 4.2) & (y > 0) & (r > 16.0) & (r < 19.6)] = RI["tpatch"]
    for s in "lr":
        sh = pidx == PN[f"shin_{s}"]
        rad = np.hypot(x, y)
        an = np.arctan2(y, x)
        edge = -3.3 - 0.9 * np.sin(3 * an + (0.6 if s == "l" else 2.4))
        reg[sh & ~backf & ((z < edge) | (rad < 1.55) & (z < -2.0))] = RI["skin"]
        lg = pidx == PN[f"leg_{s}"]
        if s == "l":
            reg[lg & (z < -4.4) & (z > -8.4) & (y < 0.8) & (np.abs(x) < 1.9)] = RI["kpatch"]
            reg[sh & (z > -0.6) & (y < 0.4) & (np.abs(x) < 1.7) & ~backf] = RI["kpatch"]
        else:
            reg[lg & (z < -1.0) & (z > -4.4) & (x < 0.4) & (y > -1.6)] = RI["vest"]
    for s in "lr":
        ea = pidx == PN[f"ear_{s}"]
        t, v, k = rest[:, 0], rest[:, 1], rest[:, 2]
        reg[ea & (k < 0.5) & (v > 0.22) & (v < 0.78) & (t > 0.02) & (t < 0.72)] = RI["earin"]
    reg = sack_marks(rest, pidx == PN["sack"], reg)
    bu = (pidx == PN["burst"]) & ~backf
    reg[bu & (x < -4.0) & (y > -6.0) & (y < 1.4) & (x > -9.6)] = RI["seam"]
    reg[bu & (x < -4.9) & (y > -5.1) & (y < 0.5) & (x > -8.7)] = RI["spat1"]
    reg[bu & (x > 2.6) & (x < 7.4) & (y > 0.4) & (z > 1)] = RI["seam"]
    reg[bu & (x > 3.5) & (x < 6.6) & (y > 1.3) & (z > 1)] = RI["spat2"]
    reg[bu & (x > 12.0) & (x < 13.8)] = RI["rope"]
    for c in ("cup1", "cup2"):
        cu = pidx == PN[c]
        reg[cu & (z > 6.45) & (np.hypot(x, y) < 2.62)] = RI["gdark"]
        reg[cu & (z > 5.0) & (z < 6.6) & (np.abs(x) < 0.8) & (y < 0)] = RI["gem"]
    he = pidx == PN["heap"]
    cx_, cy_ = np.floor((x + 0.9 * np.floor(z / 1.3)) / 2.6), np.floor(z / 1.3)
    reg[he & ((((x + 0.9 * cy_) / 2.6 - cx_) < 0.24) | (np.modf(np.sin(cx_ * 12.99 + cy_ * 78.2) * 43758.5)[0] > 0.72))] = RI["gdark"]
    cr = pidx == PN["crown"]
    ca = np.arctan2(y, x)
    reg[cr & (z < 2.1) & (np.abs(((ca + math.pi / 2 + math.pi / 5) % (2 * math.pi / 5)) - math.pi / 5) < 0.17) & ~backf] = RI["gem"]
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0)
VIEW_YAW = {0: 0.0, 45: -8.0, 90: -24.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 24.0, 315: 8.0}      # the head turns a little to the picture, so both eyes show
FEET0 = ((3.8, -2.6, 0.0, 20.0, 0.0), (-3.9, 1.4, 0.0, -24.0, 12.0))
SACK0 = ((0.6, 12.4, 26.4), (0.02, -0.30, 0.95), 1.0)
EARS0 = ((13.0, 30.0, 2.0), (12.0, 30.0, 2.6))       # his left, his right: lift, back, droop
FIST_L = (6.4, -4.4, 22.6)
OPENH, FIST, LIMP = (0.25, 12.0), (1.0, 4.0), (0.62, 10.0)


def base_pose():
    return dict(b=(0.0, 0.6, -1.6), pel=(0.0, 8.0, 0.0), tor=(-4.0, 18.0, 0.0), h=(4.0, -6.0, 0.0), rigid=True, hd=(0, 0), feet=FEET0, knee=(0.34, 0.30), rh=("t", (-7.8, -7.6, 20.4)), lh=("t", FIST_L),
                er=(-0.9, 0.35, -0.5), el=(0.85, 0.1, -0.6), turn=0.0, tum=False, low=0.0, cx=0.0, lift=0.0, free=False,
                hl=(-0.6, 0.2, -0.6), hr=(0.3, 0.5, -0.8), fl=FIST + ((0, 0, 0),), fr=LIMP + ((0.0, 0.10, 0.2),), ears=EARS0,
                sack=SACK0, sackrel=True, rope="held", ropefree=None, candle=True, props={}, coins=(), eyes="open", mouth="grin")


def channels(anim, f, deg=0):
    C = base_pose()
    if anim == "idle":
        # 0 1 the weight on one foot, 2 3 over to the other, 3 4 5 a look over his shoulder, hugging the sack's rope with both hands, 6 7 back; the ears never rest
        i = int(f) % FRAMES
        sx = [0.0, 0.4, -0.9, -1.4, -1.4, -0.9, 0.3, 0.3][i]
        up = [0, 1, 0, 0, 1, 0, 0, 1][i]
        yaw = [4, 4, -14, -50, -50, -50, -14, 4][i]
        hug = [0, 0, 0.5, 1, 1, 1, 0.4, 0][i]
        rh = tuple(lerp((-7.8, -7.6, 20.4), (2.0, -7.4, 21.4), hug))
        el_ = [(0, 0, 0), (0, 0, 0), (0, 0, 0), (8, -3, 0), (17, -6, -1), (9, -3, 0), (0, 0, 0), (0, 0, 0)][i]
        er_ = [(4, -1, 0), (13, -5, -1), (9, -3, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)][i]
        l0, r0 = FEET0
        hl, hr = [0, 0, 10, 26, 26, 10, 0, 0][i], [12, 22, 10, 0, 0, 6, 16, 22][i]
        C.update(b=(sx, 0.6, -1.6 + 0.7 * up), pel=(0.0, 8.0, [0, -2, 2, 4, 4, 2, -1, -2][i]), tor=(-4.0 + 0.10 * (yaw - 4), 18.0, [0, 2, -1, -3, -3, -1, 1, 2][i]), h=(yaw, -6.0, 0.0), feet=(l0[:4] + (hl,), r0[:4] + (hr,)),
                 rh=("t", rh), fr=(0.62 + 0.38 * hug, 10.0 - 6 * hug, ((0.0, 0.10, 0.2), (0.12, -0.05, 0.05), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0.05, 0.1, 0.0), (-0.1, 0.12, 0.2))[i]),
                 ears=(tuple(np.add(EARS0[0], el_)), tuple(np.add(EARS0[1], er_))), sack=((0.6 + 0.6 * sx, 12.4, 26.4 + 0.8 * [0, 0, 1, 1, 0, 0, 1, 1][i]), (0.02 - 0.03 * sx, -0.30, 0.95), 1.0))
        if deg % 360 == 180 and i in (2, 3, 4, 5, 6):        # from straight behind: a smaller look, and the ear beyond the sack stays up in sight
            C["h"] = (max(yaw, -26.0), -6.0, 0.0)
            C["ears"] = (C["ears"][0], ((26.0, 32.0, 34.0, 32.0, 26.0)[i - 2], 8.0, 1.0))
    elif anim == "walk":       # flat out: enormous steps, the knees at his chest, the ears streaming, the sack half a beat behind
        p = f / FRAMES
        c = math.cos(2 * math.pi * p)
        fl, fr = foot_run(p, 2.4, 6.0, -1.6, 23.0, 12.0, 0.36, 60.0), foot_run(p + 0.5, -2.4, -6.0, -1.6, 23.0, 12.0, 0.36, 60.0)
        bob = [0.0, -1.4, 0.0, 2.4][f % 4]
        sb = [1.2, 2.6, 0.0, -2.0][f % 4]
        fl_ = [0, 1, 0, -1][f % 4]
        C.update(b=(0.0, -0.6, bob - 1.2), pel=(-12.0 * c, 18.0, 0.0), tor=(16.0 * c - 4.0, 24.0, 0.0), h=(3.0, -12.0, 0.0), feet=(fl, fr), knee=(0.10, 0.10),
                 rh=("s", (-3.2, -5.0 * c - 1.5, -3.6 + 1.6 * abs(c))), er=(-0.6, 0.9, -0.1), hr=(0.7, 0.0, -0.3), fr=(0.15, 26.0, (0, 0, 0)), lh=("t", (5.6, -4.4, 22.0)),
                 ears=((18.0 + 12 * fl_, 38.0, 0.6 - 1.6 * fl_), (20.0 + 12 * fl_, 38.0, 0.6 - 1.6 * fl_)),
                 sack=((0.6 + 0.8 * c, 14.4, 29.6 + sb), (0.03 * c, -0.56 + 0.06 * fl_, 0.83), 1.0 - 0.035 * sb), sackrel=False, eyes="wide", mouth="grin")
        if deg % 360 == 180:       # straight from behind the sack hides his head: the ears stand out wide, so both show in every step
            C["ears"] = ((36.0 + 7 * fl_, 8.0, 0.0), (36.0 + 7 * fl_, 8.0, 0.0))
            C["tor"] = (8.0 * c, 24.0, 0.0)
            C["sack"] = ((0.3 * c, 14.4, 28.4 + 0.7 * sb), (0.02 * c, -0.50 + 0.05 * fl_, 0.86), 1.0 - 0.035 * sb)
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0, deg)
        both = lambda sx, y, z: dict(rh=("w", (-sx, y, z)), lh=("w", (sx, y, z)))
        if i == 1:             # up on his toes with fright, the ears bolt upright
            C.update(b=(0.0, 1.4, 0.6), pel=(0.0, 2.0, 0.0), tor=(-4.0, 6.0, 0.0), h=(0.0, -4.0, 0.0), feet=((3.8, -1.6, 0.0, 16.0, 34.0), (-3.9, 1.4, 0.0, -20.0, 38.0)), rh=("t", (-8.4, -6.0, 26.0)), er=(-0.9, 0.2, -0.4), hr=(0.2, -0.9, 0.2), fr=(0.05, 28.0, (0, 0, 0)),
                     ears=((44.0, 20.0, -1.0), (46.0, 20.0, -1.0)), sack=((0.8, 11.4, 28.4), (0.02, -0.24, 0.96), 0.97), eyes="wide", mouth="oh")
        elif i == 2:           # he hauls it round his left side
            C.update(b=(-1.6, 1.2, -2.0), pel=(10.0, 8.0, 0.0), tor=(22.0, 10.0, -8.0), h=(-8.0, -4.0, 0.0), feet=((4.4, -1.6, 0.0, 24.0, 0.0), (-4.4, 1.4, 0.0, -24.0, 0.0)), ears=((30.0, 24.0, 0.0), (32.0, 24.0, 0.0)), rh=("w", (4.0, -6.8, 24.0)), lh=("w", (9.0, -2.0, 24.0)), er=(-0.6, -0.6, -0.6), el=(0.9, 0.3, -0.2), fr=FIST + ((0, 0, 0),),
                     sack=((11.5, 0.4, 20.0), (-0.30, -0.10, 0.94), 1.0), rope="short", eyes="wide", mouth="grit")
        else:                  # 3 down behind it, nothing but ears and eyes; 4 shaking; 5 one look; 6 back it goes
            k = {3: 0, 4: 1, 5: 2, 6: 3}[i]
            if k < 3:
                C.update(b=(-1.0, 4.6, (-3.4, -4.0, -2.4)[k]), pel=(0.0, 14.0, 0.0), tor=(0.0, 24.0, 0.0), h=((0.0, 0.0, 14.0)[k], (4.0, 6.0, -4.0)[k], (0.0, 0.0, 8.0)[k]), feet=((5.4, 2.6, 0.0, 30.0, 0.0), (-5.4, 3.4, 0.0, -30.0, 0.0)), knee=(0.9, 0.9), **both(9.4, -5.4, (15.4, 15.0, 15.6)[k]), er=(-0.9, 0.3, 0.1), el=(0.9, 0.3, 0.1),
                         hl=(-0.9, -0.4, 0.0), hr=(0.9, -0.4, 0.0), fl=(0.45, 14.0, (0, 0, 0)), fr=(0.45, 14.0, (0, 0, 0)), ears=(((-26.0, 34.0, 3.0), (-26.0, 34.0, 3.0)), ((-20.0, 34.0, 3.4), (-32.0, 34.0, 3.0)), ((26.0, 26.0, 0.4), (-20.0, 34.0, 3.0)))[k],
                         sack=(((0.0, -8.6, 15.6), (0.5, -8.6, 15.2), (0.0, -8.8, 15.0))[k], (0.30, -0.78, 0.55), (0.84, 0.86, 0.90)[k]), sackrel=False, rope="short", eyes=("shut", "wide", "open")[k], mouth="grit")
            else:
                C.update(b=(-1.2, 1.6, -2.4), pel=(4.0, 10.0, 0.0), tor=(14.0, 18.0, -6.0), h=(-2.0, -6.0, 0.0), feet=((4.2, -2.0, 0.0, 22.0, 0.0), (-4.2, 1.4, 0.0, -24.0, 6.0)), ears=((20.0, 28.0, 1.4), (20.0, 28.0, 1.8)), rh=("t", (-1.0, -8.4, 20.0)), lh=("w", (8.8, 0.4, 26.0)), fr=FIST + ((0, 0, 0),), el=(0.9, 0.2, -0.3),
                         sack=((9.0, 6.6, 22.0), (-0.24, -0.24, 0.94), 1.0), rope="short", eyes="open", mouth="grin")
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "pop":
        return pop(int(f))
    elif anim == "cheer":
        return cheer(int(f))
    return C


# where he comes to rest: turned across the picture, so that he is seen whole
LIE = {0: 62.0, 45: 74.0, 90: 88.0, 135: 106.0, 180: 118.0, 225: 248.0, 270: 272.0, 315: 288.0}
COINS6 = ((-15.0, -32.0), (-20.0, -38.0), (-19.0, -30.0), (-13.0, -52.0), (-22.0, -45.0), (-19.0, -20.0), (-16.0, 2.0))


def death(i, deg):
    """1 the toe catches; 2 headlong, the sack over his head; 3 it hits the floor and splits; 4 he is on his face, it pours; 5 an ear goes up, the crown rolls out; 6 = 7 he lies beside it."""
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    C = base_pose()
    mx = -1.0 if LIE[deg] > 180 else 1.0
    C.update(turn=(LIE[deg] - deg) * [0, 0.12, 0.36, 0.64, 0.88, 1.0, 1.0][i], cx=[0, 0, 0.15, 0.45, 0.80, 1.0, 1.0][i], eyes="wide", mouth="oh", fl=(0.05, 26.0, (0, 0, 0)), fr=(0.05, 26.0, (0, 0, 0)))
    if i == 1:
        C.update(b=(0.0, -1.0, -0.6), pel=(4.0, 22.0, 0.0), tor=(4.0, 20.0, -4.0), h=(0.0, -20.0, 6.0), feet=((3.2, -2.6, 0.0, 10.0, 18.0), (-3.6, 9.4, 4.0, -14.0, 62.0)), rh=("t", (-11.5, -6.0, 26.0)), er=(-0.7, 0.3, -0.5), lh=("t", (8.0, -6.0, 27.0)), fl=FIST + ((0, 0, 0),),
                 ears=((38.0, 30.0, 0.0), (40.0, 30.0, 0.0)), sack=((1.4, 5.6, 33.0), (0.04, -0.62, 0.78), 1.0))
    elif i == 2:
        C.update(rigid=False, free=True, b=(0.0, -4.0, -0.6), pel=(4.0, 56.0, 0.0), tor=(0.0, 16.0, 0.0), h=(0.0, -40.0, 0.0), feet=((3.2, 6.6, 3.0, 8.0, 80.0), (-3.6, 11.0, 8.6, -12.0, 85.0)), rh=("w", (-9.4, -22.0, 13.0)), er=(-0.8, 0.0, 0.5), lh=("w", (8.0, -23.0, 14.0)), el=(0.8, 0.0, 0.5),
                 ears=((30.0, 56.0, 0.0), (30.0, 56.0, 0.0)), sack=((1.0, -13.0, 41.0), (0.1, -0.86, -0.34), 1.0), sackrel=False, rope="free", ropefree=(0.2, 0.75, 0.3))
    elif i == 3:
        C.update(rigid=False, free=True, low=1.0, b=(0.0, -5.0, -5.4), pel=(4.0, 80.0, 0.0), tor=(0.0, 4.0, 0.0), h=(0.0, -30.0, 0.0), feet=((3.8, 13.6, 6.0, 8.0, 88.0), (-3.6, 14.6, 10.4, -12.0, 88.0)), rh=("w", (-10.0, -24.0, 4.0)), er=(-0.9, 0.0, 0.4), lh=("w", (10.0, -25.0, 5.0)), el=(0.9, 0.0, 0.4),
                 ears=((44.0, 40.0, -1.0), (44.0, 40.0, -1.0)), sack=((0.6, -33.0, 7.6), (0.12, -0.55, 0.60), 0.72), sackrel=False, rope="free", ropefree=(0.4, 0.2, 0.1), coins=((-9.0 * mx, -28.0, 6.0), (-12.0 * mx, -34.0, 3.0)))
    else:
        u = {4: 1.0, 5: 0.35, 6: 0.0}[i]
        E0 = (30.0, 30.0, 0.0)                    # still flying up from the bump
        E1 = (-56.0, 24.0, 1.0)                   # limp along the cheek
        ET = (12.0, 16.0, 0.0)                    # the one that twitches: the upper
        C.update(rigid=False, free=True, low=1.0, b=(0.0, -3.0, -10.4 + 1.2 * (u > 0.9)), pel=(3.0, 86.0, 0.0), tor=(-6.0, 3.0 - 5.0 * (u > 0.9), 2.0), h=(-74.0 * mx, -4.0, 0.0), knee=((0.9, -0.1, 0.35), (0.9, -0.1, 0.35)),
                 feet=((6.6, 15.0, 0.9, 30.0, 88.0), (-3.8, 18.4, 0.9 + 3.4 * (u > 0.9), -10.0, 88.0)), rh=("w", (-10.4, -21.0, 1.4)), er=(-0.9, 0.0, 0.5), lh=("w", (10.6, -24.0, 1.4)), el=(0.9, 0.0, 0.5), hl=(0, 0, -1.0), hr=(0, 0, -1.0),
                 ears=((E1, E0) if mx > 0 else (E0, E1), (E1, ET) if mx > 0 else (ET, E1), (E1, E1))[i - 4],
                 sack=((0.6, -33.0, -60.0), (0, 0, 1.0), 0.1), sackrel=False, rope="none", candle=False, eyes="dazed",
                 props=dict(burst=((2.0 * mx, -42.0, 0.0), (0, 0, 1.0), (-mx, 0.0, 0.0), 1.16 + 0.06 * (u > 0.9)), heap=((2.0 * mx, -42.0, 0.0), (0, 0, 1.0), (-mx, 0.0, 0.0), [1.0, 1.2, 1.2][i - 4]),
                            crown=(((-10.0 * mx, -34.0, 4.6), (0.35 * mx, -0.75, 0.50), (0, 0.4, 0.9), 1.05), ((-17.0 * mx, -17.0, 3.0), (-0.30 * mx, 0.70, 0.62), (-mx, 0.0, 0.0), 1.1), ((-17.0 * mx, -9.0, 0.2), (0.48 * mx, 0.14, 0.86), (-mx, 0.0, 0.0), 1.1))[i - 4]),
                 coins=tuple((x * mx * (1 - 0.30 * u), y + 3.0 * u, 3.0 if i == 4 and k % 2 == 0 else 0.0) for k, (x, y) in enumerate(COINS6[: {4: 4, 5: 7, 6: 7}[i]])))
    return C


# ---- out of the chest (south only). 0-4 he stands on the loot inside it: only what is above the rim (30 rows over the foot row) is shown by the game
def pop(i):
    C = base_pose()
    C.update(sack=((0.6, 11.0, -60.0), (0, 0, 1.0), 0.1), sackrel=False, rope="none", candle=False, feet=((3.2, -1.6, 0.0, 14.0, 0.0), (-3.2, 0.4, 0.0, -14.0, 0.0)))
    if i in (0, 1):            # ears and eyes over the rim; then up to the chin
        C.update(b=(0.0, 0.6, -2.0), tor=(0.0, 16.0, 0.0), h=((0.0, 10.0)[i], -4.0, 0.0), lift=(4.0, 12.0)[i], rh=("t", (-7.0, -7.0, 19.0)), ears=(((4.0, 26.0, 2.0), (4.0, 26.0, 2.0)), ((20.0, 24.0, 1.0), (30.0, 24.0, 0.0)))[i], eyes=("sideR", "sideL")[i], mouth="grin", lh=("t", (7.0, -7.0, 19.0)))
    elif i in (2, 3, 4):       # up to the waist, the arms full; caught
        k = i - 2
        C.update(b=(0.0, 0.6, -0.8 - 0.4 * (k == 2)), pel=(0.0, 2.0, 0.0), tor=(0.0, 6.0, 0.0), h=((0.0, 0.0, 8.0)[k], -2.0, (0.0, 0.0, 9.0)[k]), lift=16.0, rh=("t", (4.8, -8.0, 14.4)), lh=("t", (-4.8, -8.6, 14.8)), er=(-1.0, 0.0, -0.5), el=(1.0, 0.0, -0.5), hr=(-0.2, 1.0, 0.2), hl=(0.2, 1.0, 0.2), fl=(0.5, 10.0, (0, 0, 0)), fr=(0.5, 10.0, (0, 0, 0)),
                 ears=(((42.0, 16.0, -1.0), (42.0, 16.0, -1.0)), ((42.0, 16.0, -1.0), (42.0, 16.0, -1.0)), ((22.0, 26.0, -1.2), (24.0, 26.0, -1.2)))[k], eyes=("wide", "shut", "glee")[k], mouth=("oh", "oh", "big")[k],
                 props=dict(crown=((0.2, -10.6, 18.2), (0.12, 0.46, 0.88), (0, -1, 0), 1.12), cup1=((-8.6, -5.6, 15.6), (-0.26, 0.05, 0.96), (0, -1, 0), 1.0), cup2=((8.8, -5.2, 15.0), (0.30, 0.05, 0.95), (0, -1, 0), 1.0), chain=True))
    elif i == 5:               # knees up on the rim, the sack hauled up after him
        C.update(b=(0.0, 1.0, -7.4), pel=(0.0, 22.0, 0.0), tor=(-10.0, 24.0, 0.0), h=(10.0, -14.0, 0.0), lift=29.0, feet=((4.8, 0.6, 0.0, 24.0, 0.0), (-4.8, 0.6, 0.0, -24.0, 0.0)), knee=((0.9, -0.8, 0.5), (0.9, -0.8, 0.5)), rh=("w", (-6.4, -5.6, 2.4)), er=(-0.9, 0.2, 0.3), fr=(0.4, 16.0, (0, 0, 0)), lh=("w", (8.6, 1.0, 17.0)), el=(0.9, 0.3, 0.2),
                 ears=((24.0, 30.0, 0.0), (26.0, 30.0, 0.0)), sack=((6.4, 9.6, 12.0), (0.05, -0.20, 0.97), 0.92), rope="short", candle=True, eyes="glee", mouth="big")
    elif i == 6:               # off he hops
        C.update(b=(0.0, 0.0, 2.0), pel=(0.0, 8.0, 0.0), tor=(8.0, 10.0, 0.0), h=(-4.0, -4.0, 0.0), lift=18.0, tum=True, feet=((5.8, -4.6, 5.4, 20.0, 20.0, "p"), (-5.8, -3.0, 4.6, -20.0, 30.0, "p")), knee=((0.7, -1.0, 0.3), (0.7, -1.0, 0.3)), rh=("t", (-12.6, -3.0, 28.0)), er=(-0.7, 0.3, -0.4), hr=(0, -1.0, 0), fr=(0.0, 30.0, (0, 0, 0)), lh=("t", (7.4, -2.0, 25.0)),
                 ears=((52.0, 22.0, -1.6), (52.0, 22.0, -1.6)), sack=((7.4, 10.0, 28.0), (-0.16, -0.24, 0.95), 1.04), rope="short", candle=True, eyes="wide", mouth="big")
    elif i == 7:               # down, folded like a frog; the sack thumps down behind him
        C.update(b=(0.0, 1.6, -8.4), pel=(0.0, 26.0, 0.0), tor=(0.0, 28.0, 0.0), h=(6.0, -14.0, 0.0), feet=((5.6, 0.0, 0.0, 30.0, 0.0), (-5.6, 0.4, 0.0, -30.0, 0.0)), knee=((0.95, -0.8, 0.4), (0.95, -0.8, 0.4)), rh=("w", (-7.4, -6.0, 2.0)), er=(-0.9, 0.2, 0.3), hr=(0, 0, -1.0), fr=(0.2, 24.0, (0, 0, 0)), lh=("w", (8.0, 1.0, 18.0)), el=(0.9, 0.2, 0.2),
                 ears=((-18.0, 30.0, 3.0), (-18.0, 30.0, 3.0)), sack=((5.6, 11.0, 13.4), (0.0, -0.16, 0.98), 0.86), rope="short", candle=True, eyes="open", mouth="grit")
    else:                      # up, and the sack swings onto his back; his eyes are at the door already
        C.update(b=(-0.8, 0.8, -1.0), pel=(4.0, 8.0, 0.0), tor=(10.0, 14.0, -5.0), h=(-46.0, -4.0, 0.0), feet=((4.4, -2.4, 0.0, 26.0, 0.0), (-4.4, 1.4, 0.0, -30.0, 22.0)), rh=("t", (-9.6, -6.4, 22.0)), hr=(0.2, -0.8, 0.0), fr=(0.1, 24.0, (0, 0, 0)), ears=((20.0, 34.0, 0.6), (34.0, 24.0, -0.4)),
                 sack=((4.6, 10.0, 28.4), (-0.16, -0.24, 0.95), 1.0), sackrel=True, rope="held", candle=True, eyes="open", mouth="grin")
    return C


def cheer(i):
    """Safe in the way out: a look back, a long nose. The fingers walk, he bobs, the ears flap."""
    C = base_pose()
    up = [0, 1, 0, 1][i]
    C.update(b=(-1.0 + 0.8 * (i > 1), 0.6, -1.8 + 1.0 * up), pel=(0.0, 6.0, 3.0 - 6.0 * (i > 1)), tor=(6.0, 14.0, -4.0 + 4.0 * (i > 1)), h=(-44.0, -8.0, 0.0), feet=((3.8, -2.6, 0.0, 20.0, 10.0 * up), (-3.9, 1.4, 0.0, -24.0, 12.0 + 10 * up)),
             rh=("n", (-2.8, -1.4, -3.4)), er=(-0.95, 0.1, -0.35), hr=(0.75, 0.2, 0.0), fr=(0.05, 34.0, ((0.0, 0.0, 0.0), (0.45, 0.0, 0.0), (0.0, 0.45, 0.0), (0.0, 0.0, 0.45))[i]), hup=True,
             ears=((14.0 + 14.0 * up, 28.0, 1.0 - 2.0 * up), (16.0 + 14.0 * up, 28.0, 1.0 - 2.0 * up)), sack=((0.8 - 0.8 * (i > 1), 12.4, 26.4 + 0.9 * (1 - up)), (0.03, -0.30, 0.95), 1.0), eyes="glee", mouth="big")
    return C


CX = {}


def pose(anim, f, deg, probe=False):
    C = channels(anim, f, deg)
    vy = VIEW_YAW[deg] if not (anim == "death" and f > 1) else 0.0
    if C["rh"][0] == "n":      # a hand at the end of his own nose: found from the head first
        S0 = BN.skeleton(cam, dict(C, rh=("t", (-6.0, -8.0, 26.0))), deg, vy)
        tip = (xform(np.linalg.inv(S0["ROOT"]) @ S0["HW"], pt(0, -13.4, 30.6)) + pt(*C["rh"][1])) / U
        C["rh"] = ("w", (float(tip[0]), float(tip[1]), float(tip[2]) * C30))
    SK = BN.skeleton(cam, C, deg, vy)
    ROOT, BP, BT, HW = SK["ROOT"], SK["BP"], SK["BT"], SK["HW"]
    HI = HW
    W = np.zeros((rig.nv, 3))
    p, up, sq = C["sack"]
    c_ = pt(*(np.array(p) + (np.array(C["b"], dtype=float) if C["sackrel"] else 0)))
    fat = 1 + 0.5 * (1 - sq)
    SM = T(c_) @ R4(aim((0, 0, 1), (0, -1, 0), up, (0, -1, 0.0))) @ np.diag([fat, fat, sq, 1.0])
    top = xform(SM, (0, 0, SK_TOP * U))
    d = unitv(SM[:3, :3] @ np.array([0, 0, 1.0]))
    g = SK["limbs"]["l"][2] + unitv(SK["limbs"]["l"][2] - SK["limbs"]["l"][1]) * 1.4 * U
    if C["rope"] == "held":
        nk = [top + np.array([1.4, -1.6, 0]) * U, xform(BT, pt(5.4, 2.2, 26.4)), g, g + np.array([0.4, -0.6, -2.6]) * U]
    elif C["rope"] == "short":
        nk = [top - d * 0.4 * U, lerp(top, g, 0.5) + np.array([0, 0, -1.0]) * U, g, g + np.array([0.8, -0.8, -3.6]) * U]
    elif C["rope"] == "free":
        q = np.array(C["ropefree"], dtype=float)
        nk = [top - d * 0.4 * U, top + q * 5 * U, top + (q * 10 + np.array([1.2, 0, 0.6])) * U, top + (q * 14 + np.array([-0.8, 0.6, -0.8])) * U]
    else:
        nk = None
    void = xform(BT, pt(0, 0.4, 20.0))
    for p_ in PARTS:
        n, V = p_["name"], p_["V"]
        if n in ("head", "nose", "knot"):
            W[p_["sl"]] = xform(HI, V)
            continue
        if n[:4] == "ear_":
            W[p_["sl"]] = xform(HI, ear(1, *C["ears"][0]) if n[-1] == "l" else ear(-1, *C["ears"][1]))
            continue
        if n in ("torso", "vest"):
            Vr = xform(BT, V)
            if n == "vest":    # the hem hangs from the hips, not from the chest
                k = np.clip((pt(0, 0, 18.0)[2] - V[:, 2]) / (4.5 * U), 0, 1)[:, None]
                Vr = Vr * (1 - k) + xform(BP, V) * k
                for s_ in "lr":
                    S_, K_, A_, _m = SK["legs"][s_]
                    Vr = push_out(Vr, S_, K_, 2.8 * U)
        elif n in ("hips", "belt"):
            Vr = xform(BP, V)
        elif n == "sack":
            Vr = xform(SM, V)
        elif n in ("candle", "wax"):
            Vr = xform(SM @ T((0.6 * U, 0.2 * U, 17.0 * U)) @ R4(ypr(28.0, -7.0, 15.0)), V) if C["candle"] else np.repeat(void[None], len(V), 0)
        elif n == "rope":
            Vr = np.array(sweep(neck_path(nk), 0.80 * U, seg=8, up=(0.2, 1, 0.1))[0]) if nk else np.repeat(void[None], len(V), 0)
        elif n in PROPS:
            n = "crown" if n == "cap" else n
            if n not in C["props"]:
                Vr = np.repeat(void[None], len(V), 0)
            elif n == "chain":
                Vr = xform(BT, np.array(chain_geo([pt(-7.0, -8.4, 16.6), pt(-4.2, -9.8, 10.0), pt(1.6, -10.0, 9.6), pt(6.6, -8.6, 16.2)])[0][0]))
            else:
                q, u_, fr_, sc = C["props"][n]
                M = T(pt(*q)) @ R4(aim((0, 0, 1), (0, -1, 0), u_, fr_)) @ np.diag([sc, sc, sc, 1.0])
                Vr = xform(M if C["free"] else BT @ M, V)
        elif n[:5] == "hand_":
            s_ = n[-1]
            cu = C["f" + s_]
            H0 = np.array(merge(ball(3.5, 2.5, 3.4, (0, 0, 1.0), 0.8, 0.8, 12, 8), fingers(cu[0], cu[1], 1 if s_ == "l" else -1, cu[2])[0])[0])
            if C.get("hup") and s_ == "r":           # the hand stands up from the wrist, thumb to the nose
                Vr = xform(T(SK["limbs"]["r"][2]) @ R4(aim((0, 0, 1), (0, -1, 0), (-0.38, -0.20, 0.90), (-0.45, 0.85, 0.0))), H0 * 1.25)
            else:
                Vr = BN.limb(n, H0, SK, hand_ref=(C["hl"], C["hr"]))
        else:
            Vr = BN.limb(n, V, SK)
        W[p_["sl"]] = xform(ROOT, Vr)
    move = np.zeros(3)
    if C["low"]:
        W[:, 2] = np.maximum(W[:, 2], 0.0)
    gone = [n for n in ("sack", "candle", "wax", "rope") if C["sack"][0][2] < -30]        # thrown away or not there yet
    for n in gone:
        W[PARTS[PN[n]]["sl"]] = xform(ROOT, void)
    if C["cx"] and not probe:
        if deg not in CX:      # lying, he and the sack are in the middle of the cell
            w6 = pose("death", 6, deg, probe=True)[:, 0]
            CX[deg] = -0.5 * float(w6.min() + w6.max())
        m = np.array([CX[deg] * C["cx"], 0, 0])
        W, move = W + m, move + m
    if probe:
        return W
    if C["low"] or anim == "death" and f > 0:
        m = np.array([0, ground(W.copy(), cam, squash=False), 0])
        W, move = W + m, move + m
    else:
        ground(W, cam)
    if C["lift"]:
        m = UPV * C["lift"] / cam.s
        W, move = W + m, move + m
    lat = float(ROOT[:3, 0] @ VIEW)
    far = [f"{n}_{s_}" for n in ("arm", "fore", "hand", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if not C["free"] else []
    coins = [xform(ROOT, pt(x, y, r)) + move for x, y, r in C["coins"]]
    if C["low"]:
        for q in coins:        # none below the ground row
            q[1] += max(-((cam.cell - 9.5 - cam.ay) / cam.s + float(q @ UPV)), 0.0) / math.sin(ELEV)
    return dict(W=W, C=C, deg=deg, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), mouth=xform(HW, MOUTH) + move, eyen=[HW[:3, :3] @ unitv((sg * 0.42, -0.90, 0.0)) for sg in (-1, 1)], fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), up=HW[:3, :3] @ np.array([0, 0, 1.0]),
                key=(deg, round(C["h"][0]), round(C["h"][1] / 8.0), round(C["h"][2] / 6.0), C["rigid"], None if C["rigid"] else f), far=far, coins=coins)


# --------------------------------------------------------------- the picture ---
PLAN = {}
# his eyes, after gob.py's EYE: W Y y amber, k the slit, the lid and the mask, S skin. Three wide, written for the picture's left eye (turned round for the other); row 0 is the eye's own row.
EYES = {"open": [(0, "WyY"), (1, "YyY")], "sideL": [(0, "yWY"), (1, "yYY")], "sideR": [(0, "WYy"), (1, "YYy")], "wide": [(-1, "WYY"), (0, "YkY"), (1, "YYy")], "shut": [(0, "SlS"), (1, "sss")], "glee": [(1, "WYy")], "dazed": [(-1, "Y.Y"), (0, ".Y."), (1, "Y.Y")]}
# his mouth, after GRIN and GRIN2: pegs with dark between them, the corners drawn up, the gold one left of his middle. 9 wide from the front, 7 at three quarters, 5 in profile (minus = facing the other way)
MOUTHS = {
    "grin": {9: ["k.......k", "kwkwkGkwk", ".kkkkkkk."], 7: ["k.....k", "kwkwkGk", ".kkkkk."], 5: ["k....", "kwkGk", ".kkkk"], -5: ["....k", "kGkwk", "kkkk."], -7: ["k.....k", "kGkwkwk", ".kkkkk."]},
    "big": {9: ["kk.....kk", "kwkwkGkwk", "kmmmmmmmk", ".kwkwkwk.", "..kkkkk.."], 7: ["kk...kk", "kwkwkGk", "kmmmmmk", ".kwkwk.", "..kkk.."], 5: ["kk..k", "kwkGk", "kmmmm", ".kwkw", "..kkk"], -5: ["k..kk", "kGkwk", "mmmmk", "wkwk.", "kkk.."], -7: ["kk...kk", "kGkwkwk", "kmmmmmk", ".kwkwk.", "..kkk.."]},
    "grit": {9: [".........", ".kkkkkkk.", "kwkwkGkwk", "k.......k"], 7: [".......", ".kkkkk.", "kwkwkGk", "k.....k"], 5: [".....", ".kkkk", "kwkGk", "k...."], -5: [".....", "kkkk.", "kGkwk", "....k"], -7: [".......", ".kkkkk.", "kGkwkwk", "k.....k"]},
    "oh": {9: ["...kkk...", "..kmmmk..", "...kkk..."], 7: ["..kkk..", "..kmk..", "..kkk.."], 5: ["..kk.", "..kmk", "..kk."], -5: [".kk..", "kmk..", ".kk.."], -7: ["..kkk..", "..kmk..", "..kkk.."]},
    "flat": {9: [".........", ".kkkkkkk.", "........."], 7: [".......", ".kkkkk.", "......."], 5: [".....", ".kkkk", "....."], -5: [".....", "kkkk.", "....."], -7: [".......", ".kkkkk.", "......."]},
}


def face_plan(P):
    """Which eyes show, how wide, and which mouth: by the way the head faces."""
    f = P["fwd"]
    if P["C"]["eyes"] == "dazed":
        return dict(lying=True)
    if float(f @ VIEW) < 0.10 or float(P["up"] @ UPV) < 0.05:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])      # 0 = his right eye, the picture's left when he faces us
    sp, right = abs(ax - bx), f[0] > 0
    if sp >= 5.8:
        return dict(eyes=((0, 3), (1, 3)), m=9, off=0)
    if sp >= 3.2:
        return dict(eyes=((0, 3), (1, 2)) if right else ((0, 2), (1, 3)), m=7 if right else -7, off=1 if right else -1)
    return dict(eyes=((0, 3),) if right else ((1, 3),), m=5 if right else -5, off=1 if right else -1)


def eye_px(P, pl, dx=0, dy=0):
    """-> [(eye index, picture x, picture y of row 0, width)], the nose's width between the two."""
    xy = [cam.project(P["eyes"][k]) for k in (0, 1)]
    level = pl["m"] == 9 and abs(xy[0][1] - xy[1][1]) < 1.2
    out = [[k, int(math.floor(xy[k][0] - 0.5 * w + 0.5 + 1e-6)) + dx, int(math.floor(0.5 * (xy[0][1] + xy[1][1]) if level else xy[k][1])) + dy, w] for k, w in pl["eyes"]]
    if len(out) == 2:
        want, gap = 2 if pl["m"] == 9 else 1, out[1][1] - (out[0][1] + out[0][3])
        out[0 if pl["off"] < 0 else 1][1] += (gap - want) if pl["off"] < 0 else (want - gap)
        if pl["off"]:          # the far eye never rides more than a pixel higher than the near one
            far, nr = (out[0], out[1]) if pl["off"] < 0 else (out[1], out[0])
            far[2] = max(far[2], nr[2] - 1)
    return out


def seat_plan(P, S):
    """Once for every way the head faces: slide the eyes to where they stand on the mask, the mouth to where it stands on skin."""
    pl = face_plan(P)
    if pl and "lying" not in pl:
        reg, ok, N = S["reg"], S["solid"] & np.isin(S["g"], [rig.gi("head"), rig.gi("nose")]), cam.cell
        on = lambda x, y, k: 0 <= x < N and 0 <= y < N and ok[y, x] and reg[y, x] == RI[k]
        pl["e"] = max(((dx, dy) for dx in range(-3, 4) for dy in (-2, -1, 0, 1)), key=lambda d: sum(on(x + i, y + j, "mask") for _k, x, y, w in eye_px(P, pl, *d) for i in range(w) for j in (0, 1)) - 0.30 * abs(d[0]) - 0.25 * abs(d[1]))
        if pl["off"] and len(pl["eyes"]) == 2:       # a far eye that is not wholly there is not there
            k_far = 0 if pl["off"] < 0 else 1
            q = next(e for e in eye_px(P, pl, *pl["e"]) if e[0] == k_far)
            if sum(on(q[1] + i, q[2] + j, "mask") and S["g"][q[2] + j, q[1] + i] == rig.gi("head") and not S["line"][q[2] + j, q[1] + i] for i in range(q[3]) for j in (0, 1)) < 2 * q[3]:
                near = eye_px(P, pl, *pl["e"])[1 - k_far]
                pl["eyes"] = tuple(e for e in pl["eyes"] if e[0] != k_far)
                pl["e"] = (pl["e"][0] + near[1] - eye_px(P, pl, *pl["e"])[0][1], pl["e"][1])
        mx, my = cam.project(P["mouth"])
        w = abs(pl["m"])
        x0, y0 = int(math.floor(mx - 0.5 * w + 0.5 + 1e-6)), int(math.floor(my))
        art = MOUTHS["grin"][pl["m"]]
        pl["mo"] = max(((dx, dy) for dx in range(-3, 4) for dy in (-1, 0, 1, 2)), key=lambda d: sum(on(x0 + d[0] + i, y0 + d[1] + j, "skin") for j, row in enumerate(art) for i, ch in enumerate(row) if ch != ".") - 0.35 * abs(d[0]) - 0.25 * abs(d[1]))
    return pl


def seat_hook(P, S):
    if S is None:
        for k in [k for k in PLAN if k[0] == P["deg"]]:
            PLAN.pop(k)
        CX.pop(P["deg"], None)


COIN = [(0, 0, "l"), (1, 0, "c"), (2, 0, "c"), (0, 1, "c"), (1, 1, "d"), (2, 1, "d")]


def paint(B, P, prev=None):
    C, N = P["C"], cam.cell
    S = rig.shade(B, prev, rigid=("head", "nose", "knot") if C["rigid"] else (), darker=P["far"], thin=("fore_l", "fore_r", "shin_l", "shin_r", "hand_l", "hand_r", "ear_l", "ear_r", "rope", "candle", "wax", "chain", "crown", "foot_l", "foot_r"))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    if P["key"] not in PLAN:
        PLAN[P["key"]] = seat_plan(P, S)
    pl = PLAN[P["key"]]
    if pl and "lying" in pl:   # flat on his face, the head on its cheek: a cross for an eye, a hole for a mouth
        hd = solid & (g == rig.gi("head")) & ~S["line"]
        for q, n_ in zip(P["eyes"], P["eyen"]):
            if float(n_ @ VIEW) > 0.30:
                x, y = (int(math.floor(v)) for v in cam.project(q))
                X5 = ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1))      # slid to where the whole cross lies on the mask
                sx, sy = max(((i, j) for i in range(-3, 4) for j in range(-3, 4)), key=lambda d: sum(hd[y + d[1] + b, x + d[0] + a] and reg[y + d[1] + b, x + d[0] + a] == RI["mask"] for a, b in X5) - 0.3 * abs(d[0]) - 0.3 * abs(d[1]))
                for dx, dy in X5:
                    if hd[y + sy + dy, x + sx + dx]:
                        img[y + sy + dy, x + sx + dx] = HUE["Y"]
        x, y = (int(math.floor(v)) for v in cam.project(P["mouth"]))
        for dx, dy, ch in ((0, -1, "k"), (0, 0, "m"), (0, 1, "k"), (-1, 0, "k"), (1, 0, "k")):
            if hd[y + dy, x + dx] and reg[y + dy, x + dx] == RI["skin"]:
                img[y + dy, x + dx] = HUE[ch]
    elif pl:
        hd = solid & (g == rig.gi("head")) & ~S["line"]
        for k, x0, y0, w in eye_px(P, pl, *pl["e"]):
            flip = k == 1
            for dy, row in EYES[C["eyes"]]:
                r_ = row[::-1] if flip and C["eyes"] not in ("sideL", "sideR") else row
                r_ = r_ if w == 3 else r_[:2] if flip else r_[1:]
                for i, ch in enumerate(r_):
                    x, y = x0 + i, y0 + dy
                    if ch != "." and hd[y, x] and (reg[y, x] == RI["mask"] or C["eyes"] == "wide"):
                        img[y, x] = HUE[ch]
        mx, my = cam.project(P["mouth"])
        w = abs(pl["m"])
        x0, y0 = int(math.floor(mx - 0.5 * w + 0.5 + 1e-6)) + pl["mo"][0], int(math.floor(my)) + pl["mo"][1]
        for j, row in enumerate(MOUTHS[C["mouth"]][pl["m"]]):
            for i, ch in enumerate(row):
                if ch != "." and hd[y0 + j, x0 + i] and reg[y0 + j, x0 + i] == RI["skin"]:
                    img[y0 + j, x0 + i] = HUE[ch]
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # ---- the coins on the floor
    cm = np.zeros((N, N))
    for q in P["coins"]:
        x, y = cam.project(q)
        x0, y0, dep = int(math.floor(x)) - 1, int(math.floor(y)) - 1, 6.0 - float(q @ VIEW)
        px = {(x0 + i, y0 + j): k for i, j, k in COIN if y0 + j < N - 8 and not (solid[y0 + j, x0 + i] and B["dep"][y0 + j, x0 + i] < dep - 0.05)}
        for (i, j) in px:
            for dy, dx in N4:
                if (i + dx, j + dy) not in px and j + dy <= N - 8 and not solid[j + dy, i + dx] and cm[j + dy, i + dx] == 0:
                    img[j + dy, i + dx] = C_OUT
        for (i, j), k in px.items():
            img[j, i] = {"l": C_COIN_L, "c": C_COIN, "d": C_COIN_D}[k]
            cm[j, i] = 1.0
    img[:1], img[N - 7:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], cm[..., None], np.full((N, N, 1), P["C"]["h"][0] / 50.0)], -1)
    return img, S, ref


if __name__ == "__main__":
    den = Den(UNIT, HERE, rig, cam, pose, paint, decals, seat_hook, cell=CELL, enters=[
        dict(name=f"{UNIT}_s_pop", dir="s", n=9, cell=CELL, anim="pop", fresh=(0, 1, 2, 5, 6, 7, 8)), dict(name=f"{UNIT}_s_cheer", dir="s", n=4, cell=CELL, anim="cheer", loops=[(0, 3)])])
    den.fit(TOP_ROW, ("head",), ("foot_l", "foot_r"))
    den.run()
    for _e in den.entered:     # the two south-only clips lie beside the rest
        shutil.copyfile(os.path.join(den.out, "enter", _e + ".png"), os.path.join(den.out, _e + ".png"))
