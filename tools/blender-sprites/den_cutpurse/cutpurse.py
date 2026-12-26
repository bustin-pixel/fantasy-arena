"""The Cutpurse (unit id `cutpurse`) -- the Rogue's Den's street thief: small, wiry, the fastest of them.

  tools/blender-sprites/den_cutpurse/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4]

It began as a copy of the approved rogue family (../rogues/rogue.py; the same file redrew the Assassin byte for byte, 48 files of 48, see
../den_silencer) before anything was changed. The camera, light, ray cast, per-pixel decision, outline and export are the roster's
(raycore.py, denfig.py); the body, clothes, palette, poses and the way in are new, and nothing of the rogue is in it.

WHO HE IS
  A head shorter than the rest, bent, up on his toes. No hood: messy dark hair under a tied bandana, a black mask over the eyes, a grin. A
  patched jerkin of dusk violet, rolled sleeves, bare forearms, knee breeches, bare shins, soft shoes. A long ragged rust-red scarf
  streams behind him. Over his left shoulder, its neck in his left fist, a bulging sack with coin showing through the holes. A short
  bright shiv in the RIGHT hand.

WHAT KEEPS THE SMALL THINGS STEADY
  The head moves in whole pixels. Eyes and grin are stamps, chosen once for every way the head faces. The coins are stamps.

Output (./out, the game's contract): cell 80, alpha 0 or 255, anchor (40, 72); cutpurse_<dir>.png, _{idle,walk,attack,death}.png (8 frames),
cutpurse_corpse_<dir>.png, all eight dirs rendered for real. out/enter/cutpurse_s_drop.png: 16 frames, cell 80.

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

UNIT = "cutpurse"
TOP_ROW = 31                   # the top of the bandana in the s still (outline row): 42 px

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "skin":    ("6e4330", "a06a48", "cf9a6c", "f0c391", "f0c391"),
    "hair":    ("221a1c", "3e2d28", "5c4436", "5c4436", "5c4436"),
    "black":   ("221a1c",) * 5,
    "jerkin":  ("241f2d", "3b3347", "574d6c", "7a6c92", "7a6c92"),
    "crease":  ("241f2d",) * 5,
    "patch":   ("87592f", "a9773f", "d0a060", "d0a060", "d0a060"),
    "shirt":   ("6b655c", "9a9280", "c4bca4", "c4bca4", "c4bca4"),
    "breech":  ("241f2d", "2f3542", "4a5264", "6a7488", "6a7488"),
    "shoe":    ("221a1c", "3e2d28", "5c4436", "87592f", "87592f"),
    "scarf":   ("6b2416", "9c3a1e", "c2502e", "e87a48", "e87a48"),
    "sack":    ("5c3c22", "87592f", "a9773f", "d0a060", "d0a060"),
    "coin":    ("8a6410", "d4a017", "ffe070", "ffe070", "ffe070"),
    "blade":   ("6a7488", "aab6c6", "f2f6fa", "f2f6fa", "f2f6fa"),
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("skin", "skin", 1.1, -0.10, 0.30, 0.74, 0, False),
    ("nose", "skin", 1.3, -0.40, 0.00, 0.50, 0, False),
    ("hair", "hair", 1.1, 0.00, 0.62, 9, 0, False),
    ("mask", "black", 1.3, 0, 9, 9, 0, False),
    ("jerkin", "jerkin", 1.0, -0.12, 0.34, 0.68, 1, True),
    ("crease", "crease", 1.2, 0, 9, 9, 0, False),
    ("patch", "patch", 1.3, 0.10, 0.62, 9, 0, True),
    ("shirt", "shirt", 1.1, -0.10, 0.36, 9, 0, False),
    ("breech", "breech", 1.0, -0.10, 0.34, 0.72, 0, True),
    ("shoe", "shoe", 1.1, -0.10, 0.40, 0.80, 0, False),
    ("belt", "hair", 1.3, -0.10, 0.50, 9, 0, False),
    ("scarf", "scarf", 1.2, -0.20, 0.24, 0.72, 0, False),
    ("band", "jerkin", 1.1, -0.05, 0.36, 0.74, 0, False),
    ("sack", "sack", 1.0, -0.15, 0.32, 0.72, 1, False),
    ("seam", "shoe", 1.0, 9, 9, 9, 0, False),
    ("coin", "coin", 1.5, -0.10, 0.52, 9, 0, False),
    ("blade", "blade", 1.5, -0.45, -0.05, 9, 0, False),
    ("grip", "hair", 1.1, 0.0, 0.6, 9, 0, False),
]
GROUPS = ["", "torso", "tail", "belt", "collar", "head", "hairs", "band", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r",
          "scarf", "sack", "neck", "shiv"]
rig = Rig("120d10", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_EYE, C_DARK, C_TOOTH, C_GLINT = rig.ci("ffe070"), rig.ci("221a1c"), rig.ci("f2f6fa"), rig.ci("f2f6fa")
C_COIN, C_COIN_L, C_COIN_D = rig.ci("d4a017"), rig.ci("ffe070"), rig.ci("8a6410")

# ------------------------------------------------------------------- bones ----
HIP, WST, NECK = pt(0, 0.6, 14.0), pt(0, 0.4, 16.2), pt(0, -0.2, 24.6)
SHO, HJ = pt(4.5, 0.3, 22.6), pt(2.3, 0.5, 13.2)
BN = Bones(HIP, WST, NECK, SHO, HJ, 7.0 * U, 7.2 * U, 8.0 * U, 8.0 * U, 2.0)

# ------------------------------------------------------------------- parts ----
rig.part("torso", ptube([(14.6, 3.9, 3.3, 0, 0.5), (16.4, 4.0, 3.4, 0, 0.4), (19.4, 4.7, 3.7), (22.2, 5.0, 3.6), (23.8, 3.6, 2.8), (25.2, 2.0, 1.9)], seg=28), "jerkin", group="torso")


def tail_fn(u, v):
    """The jerkin's short skirt, its edge in rags."""
    a = 2 * math.pi * u
    low = 11.4 + 0.9 * math.sin(5 * a + 0.8) + 1.6 * max(0.0, math.sin(4 * a + 2.2)) ** 5
    r = 16.2 - (16.2 - low) * v
    f = 1.0 + 0.05 * v * math.cos(6 * a)
    return tuple(pt((4.1 + 1.7 * v) * f * math.sin(a), 0.4 - (3.5 + 1.4 * v) * f * math.cos(a), r))


rig.part("tail", band(tail_fn, 84, 8), "jerkin", "crease", group="tail", center=axis_center)
rig.part("belt", ptube([(15.4, 4.0, 3.5, 0, 0.4), (15.7, 4.9, 4.2, 0, 0.4), (17.0, 4.8, 4.1, 0, 0.4), (17.3, 4.0, 3.5, 0, 0.4)], seg=28, sub=1, caps=(False, False)), "belt", group="belt", center=axis_center, caster=False)
rig.part("collar", ptube([(21.9, 3.8, 3.2, 0, 0.0), (22.5, 4.7, 4.1, 0, -0.1), (23.6, 4.8, 4.2, 0, 0.0), (24.6, 4.3, 3.9, 0, 0.2), (25.4, 3.0, 2.8, 0, 0.3)], seg=28), "scarf", group="collar", caster=False)

# ---- the head: a narrow jaw, a sharp nose, ears; hair in tufts; the bandana tied behind
rig.part("head", ptube([(24.9, 1.4, 1.4, 0, -1.2), (25.8, 3.0, 3.0, 0, -0.9), (27.6, 4.6, 4.6, 0, -0.5), (30.4, 5.5, 5.4, 0, -0.1), (33.4, 5.4, 5.4, 0, 0.1), (35.8, 4.0, 4.2, 0, 0.2), (36.8, 1.2, 1.2, 0, 0.2)], seg=32), "skin", group="head", caster=False)
rig.part("nose", pball(1.6, 2.0, 1.8, (0, -5.9, 29.6), nu=8, nv=6), "nose", group="head", caster=False)
rig.part("ears", merge(pball(1.5, 2.2, 3.0, (5.6, 0.2, 29.6), nu=8, nv=6), pball(1.5, 2.2, 3.0, (-5.6, 0.2, 29.6), nu=8, nv=6)), "skin", group="head", caster=False,
         center=lambda p: (5.6 * U * math.copysign(1, p[0]), 0.2 * U, pt(0, 0, 29.6)[2]))
_TUFT = [((-3.4, -4.6, 34.8), (-4.8, -6.2, 31.2), 1.3), ((-0.6, -5.2, 34.8), (-0.2, -6.8, 32.6), 1.0), ((2.4, -5.0, 34.8), (3.6, -6.6, 31.8), 1.2),
         ((-5.2, -1.0, 34.4), (-7.8, -1.8, 30.8), 1.8), ((5.2, -1.0, 34.4), (7.8, -1.6, 31.4), 1.8), ((-4.8, 2.6, 33.0), (-8.0, 4.0, 28.6), 2.0), ((4.8, 2.6, 33.0), (7.8, 4.4, 29.2), 2.0),
         ((-2.4, 4.8, 32.0), (-4.2, 8.0, 26.8), 2.1), ((0.6, 5.2, 32.0), (0.2, 8.6, 25.8), 2.1), ((3.2, 4.6, 32.0), (4.8, 7.6, 27.4), 2.0)]
_tg, _tp = [], []
for _a, _b, _r in _TUFT:
    _m = (np.array(_a) + np.array(_b)) / 2 + np.array([0.25 * _a[0] / 5, 0.25 * _a[1] / 5, 0.2])
    _p = catmull([tuple(pt(*_a)), tuple(pt(*_m)), tuple(pt(*_b))], 3)
    _tg.append(sweep(_p, lambda t, r=_r: (r * (1 - t) ** 0.7 + 0.18) * U, seg=6, up=(0.3, 0.2, 1)))
    _tp.append(_p)
rig.part("hairs", merge(*_tg), "hair", group="hairs", caster=False, center=path_center(*_tp))
_bg = ptube([(33.3, 5.2, 5.2, 0, 0.1), (33.6, 6.05, 5.95, 0, 0.1), (34.8, 6.0, 5.9, 0, 0.1), (36.4, 5.0, 5.1, 0, 0.2), (37.6, 3.0, 3.2, 0, 0.4), (38.2, 0.2, 0.2, 0, 0.5)], seg=32, caps=(False, True))
_bg = ([(x, y, z - 0.30 * y - 0.10 * x) for x, y, z in _bg[0]], _bg[1])       # it sits lower behind
rig.part("band", _bg, "band", "mask", group="band", center=lambda p: (0.0, 0.0, min(p[2], pt(0, 0, 34.0)[2])), caster=False)
_kn = [[(2.6, 5.6, 31.6), (5.4, 7.6, 32.0), (8.0, 8.4, 30.2), (9.4, 8.8, 27.4)], [(2.0, 5.8, 31.4), (3.2, 8.2, 29.8), (4.6, 9.2, 27.2), (4.4, 9.4, 24.8)]]
_kp = [catmull([tuple(pt(*q)) for q in p], 4) for p in _kn]
rig.part("knot", merge(pball(3.2, 3.0, 3.2, (2.2, 6.2, 31.6), nu=8, nv=6), *[sweep(p, lambda t: (0.75 + 0.45 * t) * U, seg=6, up=(0, 1, 0.3), flat=1.3) for p in _kp]), "band", group="band", caster=False, center=path_center(*_kp))
HEAD = ("head", "nose", "ears", "hairs", "band", "knot")
EYE, MOUTH = pt(2.4, -5.5, 31.4), pt(0, -5.0, 28.0)

# ---- arms and legs
for _s in "rl":
    rig.part(f"arm_{_s}", merge(utube([(1.1, 1.1, 1.2), (-0.4, 2.1, 2.2), (-3.6, 1.9, 2.0), (-6.0, 1.8, 1.9)], seg=16), utube([(-4.8, 1.6, 1.7), (-5.0, 2.3, 2.4), (-6.8, 2.3, 2.4), (-7.0, 1.4, 1.5)], seg=16, sub=1)), "shirt", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-0.8, 1.2, 1.2), (1.0, 1.55, 1.6), (4.0, 1.35, 1.4), (7.0, 1.05, 1.1)], seg=14), "skin", group=f"fore_{_s}", center=axis_center, caster=False)
    rig.part(f"hand_{_s}", ball(2.8, 2.9, 3.2, (0, 0, 0.6), 0.8, 0.8, 12, 8), "skin", group=f"hand_{_s}", caster=False)
for _s in "lr":
    rig.part(f"leg_{_s}", merge(utube([(1.0, 1.4, 1.5), (0.0, 2.5, 2.6), (-4.0, 2.4, 2.5), (-7.4, 2.2, 2.3), (-8.6, 1.4, 1.5)], seg=16)), "breech", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(0.8, 1.6, 1.7), (0.0, 2.2, 2.3), (-1.5, 2.1, 2.2), (-1.7, 1.45, 1.5), (-4.4, 1.55, 1.7, 0, 0.3), (-7.8, 1.1, 1.2), (-8.6, 1.0, 1.1)], seg=16, sub=2), "skin", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", merge(ball(3.0, 6.6, 2.2, (0, -1.5, -0.9), 0.8, 0.85, 12, 6), ball(2.6, 2.6, 2.4, (0, 0.3, 0.1), 0.9, 0.9, 10, 6)), "shoe", group=f"foot_{_s}", caster=False,
             center=seg_center(((0, 0, 0), (0, -3.0 * U, -0.9 * U))))

# ---- the scarf's two long ends: ribbons, worked out anew for every pose
RIB_N = 20


def ribbon(P0, D, L, amp, ph, wd, w0, drop=0.0, waves=1.15, bend=(0, 0, 0)):
    """-> the ribbon's rings in the figure's own space, in model units. D: the way it streams; wd: the way it is broad."""
    D, wd = unitv(D), np.array(wd, dtype=float)
    wd = unitv(wd - D * float(wd @ D))
    nr = np.cross(D, wd)
    V = []
    for i in range(RIB_N + 1):
        t = i / RIB_N
        lift = amp * t ** 0.9 * math.sin(2 * math.pi * waves * t - ph)
        c = np.array(P0) + (D * L * t + nr * 0.75 * lift + wd * 0.65 * lift + np.array([0, 0, -drop * t * t]) + np.array(bend, dtype=float) * t * t) * U
        w = w0 * (0.75 + 0.45 * math.sin(math.pi * min(t * 1.3, 1.0))) * (1.0 - 0.15 * t)
        up_, dn = c + wd * w * U, c - wd * w * U
        if i >= RIB_N - 2:     # the end is torn slantwise, in two rags
            k = i - (RIB_N - 2)
            dn = dn - D * L * 0.045 * k * U
            up_ = up_ + D * L * 0.03 * k * U
        th = 0.45 * U
        V += [tuple(up_), tuple(c + nr * th), tuple(dn), tuple(c - nr * th)]
    return V


def _ribF(n=RIB_N):
    F = [(4 * j + k, 4 * j + (k + 1) % 4, 4 * j + 4 + (k + 1) % 4, 4 * j + 4 + k) for j in range(n) for k in range(4)]
    return F + [(3, 2, 1, 0), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]


for _nm, _x in (("rib1", 0.0), ("rib2", 0.2)):
    _v = ribbon((_x, 0, 0.6), (0, 1, 0), 17.0, 0.0, 0.0, (0, 0, 1), 1.5)
    rig.part(_nm, (_v, _ribF()), "scarf", group="scarf", caster=False, center=seg_center(((_x, 0, 0.6), (_x, 18 * U, 0.6))), smooth=False)

# ---- the loot sack: its own space, the middle at 0, its neck up +Z
_sk = utube([(-6.4, 1.6, 1.6), (-6.0, 4.0, 3.9), (-4.0, 6.0, 5.8), (-0.8, 6.7, 6.4), (2.4, 5.6, 5.4), (5.0, 3.4, 3.3), (6.8, 1.6, 1.6)], seg=36, sub=3)
_sk = ([(x * (1 + 0.05 * math.cos(3 * math.atan2(y, x) + 0.6)), y * (1 + 0.05 * math.cos(3 * math.atan2(y, x) + 0.6)), z) for x, y, z in _sk[0]], _sk[1])
rig.part("sack", _sk, "sack", group="sack", caster=False, center=axis_center)
NK_N = 13


def neck_path(ctrl):
    return [np.array(p) for p in catmull([tuple(c) for c in ctrl], 4)][:NK_N]


_nkr = lambda t: float(np.interp(t, [0, 0.25, 0.62, 0.78, 0.86, 1.0], [2.0, 1.4, 1.1, 0.95, 1.5, 2.1])) * U
_np = neck_path([pt(0, 0, 20 + i * 2.0) for i in range(4)])
rig.part("neck", sweep(_np, _nkr, seg=8, up=(0, 1, 0)), "sack", group="neck", caster=False, center=path_center([tuple(p) for p in _np]))

# ---- the shiv: origin in the fist, +Z along the blade, +X its edge
_sv, _sf = [], []
for _z, _x0, _x1, _t in ((1.8, -0.70, 0.70, 0.5), (5.2, -0.70, 0.85, 0.5), (8.6, -0.70, 0.60, 0.42), (11.2, -0.60, -0.30, 0.15)):
    _sv += [(_x0 * U, -_t * U, _z * U), (_x1 * U, -_t * U, _z * U), (_x1 * U, _t * U, _z * U), (_x0 * U, _t * U, _z * U)]
_sf = [(4 * j + k, 4 * j + (k + 1) % 4, 4 * j + 4 + (k + 1) % 4, 4 * j + 4 + k) for j in range(3) for k in range(4)] + [(3, 2, 1, 0), (12, 13, 14, 15)]
rig.part("blade", (_sv, _sf), "blade", group="shiv", smooth=False, caster=False)
rig.part("grip", utube([(-2.6, 0.5, 0.5), (-2.2, 0.95, 0.95), (1.4, 0.95, 0.95), (1.9, 1.5, 0.9), (2.3, 0.6, 0.5)], seg=8, sub=1), "grip", group="shiv", caster=False, center=axis_center)
rig.freeze()
PN, PARTS = rig.pn, rig.parts

BODY = ["torso", "tail", "belt"]
ARMS = ["arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
rig.set_gap(BODY, BODY, 9.0, both=True)
rig.set_gap(["head", "hairs", "band"], ["head", "hairs", "band"], 9.0, both=True)
rig.set_gap("head", "hairs", 0.022)
rig.set_gap(BODY + ["collar"] + ARMS, ["head", "hairs", "band"], 0.012)
rig.set_gap(["torso", "arm_r", "arm_l"], "collar", 0.012)
rig.set_gap(BODY, ARMS, 0.014)
rig.set_gap(LEGS, "tail", 0.010)
rig.set_gap("tail", LEGS, 0.012)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    _b = "r" if _s == "l" else "l"
    rig.set_gap([f"leg_{_s}", f"shin_{_s}", f"foot_{_s}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.020)
rig.set_gap("sack", "neck", 9.0, both=True)
rig.set_gap(["sack", "neck"], BODY + ARMS + LEGS + ["head", "hairs", "band", "collar"], 0.014, both=True)
rig.set_gap(BODY + ARMS + LEGS + ["sack", "neck", "band", "hairs"], "scarf", 0.012, both=True)
rig.set_gap("scarf", "scarf", 0.016)
rig.set_gap("collar", "scarf", 9.0, both=True)
rig.set_gap([g for g in GROUPS if g not in ("shiv", "hand_r")], "shiv", 0.010)
rig.set_gap("shiv", "hand_r", 9.0, both=True)


def spot(P, d, r):
    """Points of the sack within r pixels of the place where the direction d comes out."""
    n = P / np.maximum(np.linalg.norm(P, axis=1, keepdims=True), 1e-9)
    return np.arccos(np.clip(n @ unitv(d), -1, 1)) * 6.4 < r


def decals(pidx, rest, reg, backf):
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    hd = pidx == PN["head"]
    reg[hd & (r > 33.0)] = RI["hair"]
    reg[hd & (y > 1.0) & (r > 26.8)] = RI["hair"]
    reg[hd & (r > 30.1) & (r < 32.9) & (y < 0.8)] = RI["mask"]
    bd = (pidx == PN["band"]) & (reg == RI["band"])          # creases of the cloth, drawn together at the knot
    kd = np.stack([x - 2.2, y - 6.2, (r - 31.6)], 1)
    ka = np.arctan2(kd[:, 0], kd[:, 2])
    kl = np.linalg.norm(kd, axis=1)
    reg[(pidx == PN["band"]) & (reg == RI["band"]) & (r + 0.30 * y * C30 + 0.10 * x * C30 < 34.9)] = RI["patch"]      # its hem, an ochre stripe
    reg[bd & (kl > 2.0) & (kl < 8.5) & (np.minimum(np.abs(ka - 0.15), np.minimum(np.abs(ka + 0.75), np.abs(ka + 1.35))) < 0.9 / np.maximum(kl, 1))] = RI["crease"]
    to = pidx == PN["torso"]
    fr, bk = to & (y < 0), to & (y > 0)
    reg[fr & (np.abs(x + 0.2) < 0.42) & (r > 17)] = RI["crease"]
    reg[fr & (x > 1.3) & (x < 4.4) & (r > 18.4) & (r < 21.0)] = RI["patch"]
    reg[bk & (x < -0.6) & (x > -3.8) & (r > 17.8) & (r < 20.6)] = RI["patch"]
    ta = (pidx == PN["tail"]) & ~backf
    reg[ta & (y < 0) & (x < -1.2) & (x > -4.2) & (r < 14.6) & (r > 12.0)] = RI["patch"]
    reg[ta & (np.abs(x + 0.2) < 0.45) & (y < 0)] = RI["crease"]
    be = (pidx == PN["belt"]) & (y < 0) & (np.abs(x - 0.2) < 1.25)
    reg[be] = RI["coin"]
    for s in "lr":             # the breeches are tied under the knee
        sh = pidx == PN[f"shin_{s}"]
        reg[sh & (z > -1.6)] = RI["breech"]
    sk = pidx == PN["sack"]
    P = rest
    for d, a in (((0.95, -0.30, 0.10), 1.9), ((-0.62, 0.72, 0.22), 2.0)):      # two holes, coin behind them
        reg[sk & spot(P, d, a + 1.1)] = RI["seam"]
        reg[sk & spot(P, d, a)] = RI["coin"]
    reg[sk & spot(P, (0.45, 0.85, -0.35), 1.9)] = RI["patch"]
    a_ = np.arctan2(y, x)
    reg[sk & (z > 4.4) & (np.cos(5 * a_) > 0.80)] = RI["seam"]            # gathered at the neck
    return reg


# -------------------------------------------------------------------- poses ---
cam = Cam(1.0 / U, 64.0)
VIEW_YAW = {0: 0.0, 45: -8.0, 90: -24.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 24.0, 315: 8.0}      # the head turns a little to the picture, so both eyes show
SHV = {45: (0.16, -0.86, 0.48), 270: (-0.25, -0.86, 0.44), 315: (-0.62, -0.74, 0.26)}       # the shiv at rest: forward and out to the side; facing se it would be seen end-on there, so it crosses in front instead
SHV0 = (-0.60, -0.62, 0.50)
FEET0 = ((4.0, -3.4, 0.0, 16.0, 14.0), (-4.2, 2.4, 0.0, -26.0, 18.0))
RIB0 = ((-0.78, 0.60, 0.16), (-0.62, 0.74, -0.16))
SACK0 = ((4.2, 7.6, 17.0), (0.05, -0.42, 0.90))


def base_pose():
    return dict(b=(0.0, 0.8, -1.4), pel=(0.0, 5.0, 0.0), tor=(-6.0, 11.0, 0.0), h=(6.0, 2.0, 0.0), rigid=True, hd=(0, 0), feet=FEET0, knee=(0.30, 0.26), rh=("t", (-9.6, -6.4, 16.0)), lh=("t", (6.6, -3.6, 23.6)),
                er=(-0.8, 0.6, -0.3), el=(0.75, -0.35, -0.75), turn=0.0, tum=False, sit=False, low=0.0, cx=0.0,
                sh=dict(ax=SHV0, side=(0.30, -0.10, -0.95)), rib=RIB0, wave=(1.5, 0.0), ribL=(16.5, 12.5), ribdrop=(1.5, 2.0), sack=SACK0, squash=1.0, held=True, sackfree=None, neck=None,
                eyes=1, grin=1, coins=(), glint=0, shivfree=None, tails=(0.0, 0.0))


def look(yaw, tor=0.0):
    return dict(h=(yaw, 0.0, 0.0), tor=(-6.0 + tor, 11.0, 0.0))


def channels(anim, f, deg=0):
    C = base_pose()
    C["sh"] = dict(ax=SHV.get(deg, SHV0), side=(0.30, -0.10, -0.95))
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":         # he bounces on his toes, and once a loop looks over his right shoulder
        up = [0, 1, 1, 0, 0, 1, 1, 0][f]
        fl, fr = FEET0
        C.update(b=(0.0, 0.8, -1.4 + up), feet=(fl[:4] + (14.0 + 9.0 * up,), fr[:4] + (18.0 + 8.0 * up,)), wave=(1.7, ph), sack=((4.2, 7.6, 17.0 - 0.5 * [0, 0, 1, 1, 0, 0, 1, 1][f]), SACK0[1]),
                 **look([6, 6, -26, -62, -62, -26, 6, 6][f], [0, 0, -5, -10, -10, -5, 0, 0][f]))
    elif anim == "walk":       # bent low, all knees, the sack bouncing on his back, the scarf straight out behind
        bob = [0, 1, 0, -1, 0, 1, 0, -1][f]
        fl, fr = foot_run(f / FRAMES, 2.6, 6.0, -0.4, 14.5, 6.0, 0.36, 48.0), foot_run(f / FRAMES + 0.5, -2.6, -6.0, -0.4, 14.5, 6.0, 0.36, 48.0)
        C.update(b=(0.0, 0.0, bob - 1.8), pel=(-9.0 * c, 16.0, 0.0), tor=(12.0 * c - 4.0, 24.0, 0.0), h=(4.0, 4.0, 0.0), feet=(fl, fr), knee=(0.06, 0.06),
                 rh=("t", (-7.6, -6.2 - 2.8 * c, 15.0 + 0.8 * c)), er=(-0.7, 0.8, 0.1),
                 rib=((-0.22, 0.97, 0.20), (0.02, 0.99, 0.02)), wave=(1.6, 2 * ph), ribL=(18.0, 13.5), ribdrop=(0.0, 0.5),
                 sack=((3.8, 8.2, 17.6 - 1.3 * [1, 0, -1, 0, 1, 0, -1, 0][f]), (0.05, -0.50, 0.86)))
    elif anim == "attack":     # two quick jabs: 1 the first, short; 2 drawn back; 3 the second, as far as he reaches, level
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            return channels("idle", 0, deg)
        px = {180: -9.8, 225: 3.4}.get(deg, -2.6)      # facing away his head would hide the blade: he strikes past it
        LV = dict(ax=(0.0, -1.0, 0.0), side=(0.75, 0.0, -0.66))
        if i == 1:
            C.update(b=(0.0, 0.2, -1.4), pel=(4.0, 8.0, 0.0), tor=(12.0, 14.0, 0.0), h=(-6.0, 4.0, 0.0), rh=("w", (px - 2.0 if deg != 180 else px, -11.0, 19.0)), sh=LV, wave=(1.6, 1.0))
        elif i == 2:
            C.update(b=(0.0, 1.2, -1.8), pel=(-8.0, 4.0, 0.0), tor=(-24.0, 8.0, 0.0), h=(18.0, 4.0, 0.0), rh=("t", (-9.4, 0.8, 16.2)), sh=dict(ax=(-0.10, -0.94, 0.30), side=(0.75, 0.0, -0.66)), er=(-0.6, 0.9, 0.3), wave=(1.8, 2.0))
        elif i in (3, 4):
            k = i - 3
            C.update(b=(0.0, -1.0, -2.6 - 0.8 * k), pel=(12.0, 14.0, 0.0), tor=(30.0 - 1.0 * k, 20.0 + k, 0.0), h=(-18.0, 4.0, 0.0), rh=("w", (px, -16.6 + 0.4 * k, 19.4 - 0.8 * k)), sh=LV, er=(-0.8, 0.3, 0.2),
                     rib=((-0.50, 0.84, 0.30), (-0.34, 0.92, 0.06)), wave=(1.9, 3.0 + 0.9 * k), sack=((4.0, 8.6, 18.2 - 1.2 * k), (0.05, -0.50, 0.86)), glint=1 if k == 0 else 0)
        elif i == 5:
            C.update(b=(0.0, -0.2, -2.2), pel=(5.0, 10.0, 0.0), tor=(12.0, 17.0, 0.0), h=(-6.0, 4.0, 0.0), rh=("w", (-6.0, -11.6, 17.4)), sh=dict(ax=(-0.06, -0.94, 0.32), side=(0.74, -0.30, -0.60)), wave=(1.7, 4.8))
        else:
            C.update(b=(0.0, 0.4, -1.8), pel=(1.0, 7.0, 0.0), tor=(-1.0, 15.0, 0.0), h=(3.0, 3.0, 0.0), rh=("t", (-7.6, -7.4, 15.6)), sh=dict(ax=(-0.16, -0.76, 0.62), side=(0.72, -0.60, -0.30)), wave=(1.6, 5.6))
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "drop":
        return drop(int(f))
    return C


# where he comes to rest: turned across the picture, so that he is seen whole
LIE = {0: 66.0, 45: 76.0, 90: 88.0, 135: 104.0, 180: 116.0, 225: 250.0, 270: 272.0, 315: 286.0}
COINS6 = ((-7.0, -30.0), (-13.0, -22.0), (-11.0, -33.0), (6.0, -36.0), (-4.0, -37.5), (-15.5, -12.0))


def death(i, deg):
    """1 the foot catches; 2 headlong, the sack swings over his head; 3 it hits the floor, he on top of it; 4 it bursts; 5 the coins roll; 6 = 7 he lies beside it."""
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    C = base_pose()
    far = LIE[deg] > 180
    mx = -1.0 if far else 1.0
    C.update(turn=(LIE[deg] - deg) * [0, 0.10, 0.34, 0.60, 0.84, 1.0, 1.0][i], cx=[0, 0, 0.15, 0.45, 0.80, 1.0, 1.0][i], grin=0, eyes=2 if i < 4 else 0)
    if i == 1:
        C.update(b=(0.0, -1.0, -1.0), pel=(6.0, 22.0, 0.0), tor=(4.0, 18.0, -4.0), h=(0.0, -16.0, 6.0), feet=((3.0, -2.0, 0.0, 10.0, 20.0), (-3.6, 9.0, 3.6, -14.0, 62.0)), rh=("t", (-11.0, -5.0, 25.0)), sh=dict(ax=(-0.6, -0.4, 0.7), side=(0.6, -0.6, 0.2)),
                 er=(-0.7, 0.3, -0.5), lh=("t", (8.0, -5.0, 27.0)), sack=((4.6, 7.0, 22.0), (0.05, -0.70, 0.60)), wave=(2.2, 1.0))
    elif i == 2:
        C.update(rigid=False, b=(0.0, -4.0, -1.0), pel=(4.0, 58.0, 0.0), tor=(0.0, 14.0, 0.0), h=(0.0, -34.0, 0.0), feet=((3.0, 6.0, 3.0, 8.0, 80.0), (-3.4, 10.0, 8.0, -12.0, 85.0)), rh=("w", (-9.0, -19.0, 13.0)), er=(-0.8, 0.0, 0.5), lh=("w", (7.0, -21.0, 14.0)), el=(0.8, 0.0, 0.5),
                 shivfree=dict(p=(-14.0, -20.0, 10.0), ax=(-0.7, -0.5, -0.3), side=(0.5, -0.8, 0.0)), sackfree=((1.5, -21.0, 9.5), (0.2, 0.5, 0.8), 1.0), rib=((-0.4, 0.75, 0.55), (0.1, 0.85, 0.45)), wave=(2.0, 2.0), held=False)
    elif i == 3:
        C.update(rigid=False, low=1.0, b=(0.0, -6.0, -5.0), pel=(4.0, 80.0, 0.0), tor=(0.0, 4.0, 0.0), h=(0.0, -26.0, 0.0), feet=((3.6, 13.0, 6.0, 8.0, 88.0), (-3.4, 14.0, 10.0, -12.0, 88.0)), rh=("w", (-9.0, -25.0, 4.0)), er=(-0.9, 0.0, 0.4), lh=("w", (9.0, -26.0, 5.0)), el=(0.9, 0.0, 0.4),
                 shivfree=dict(p=(-14.5 * mx, -20.0, 3.0), ax=(-0.75 * mx, -0.6, 0.2), side=(0.6, -0.75, 0.0)), sackfree=((1.0, -22.0, 5.6), (0.3, 0.7, 0.6), 0.85), rib=((-0.5, 0.75, 0.5), (0.1, 0.9, 0.3)), wave=(1.6, 3.0), held=False,
                 coins=((-7.0, -27.0, 5.0), (5.0, -31.0, 7.0), (-2.0, -32.0, 3.0)))
    else:
        u = {4: 1.0, 5: 0.4, 6: 0.0}[i]
        C.update(rigid=False, low=1.0, b=(0.0, -4.0, -10.2 + 1.6 * u), pel=(3.0, 86.0 - 4 * u, 0.0), tor=(-6.0, 3.0 - 8.0 * u, 2.0), h=(24.0, -14.0 - 8.0 * u, 10.0), knee=((0.9, -0.1, 0.35), (0.9, -0.1, 0.35)), feet=((6.4, 14.0, 0.8, 30.0, 88.0), (-3.6, 17.6, 0.8 + 3 * max(u - 0.4, 0), -10.0, 88.0)),
                 rh=("w", (-9.0, -25.0, 1.6 + 1.6 * u)), er=(-0.9, 0.0, 0.5), lh=("w", (10.0, -23.0, 1.6 + 1.6 * u)), el=(0.9, 0.0, 0.5), shivfree=dict(p=(-14.0 * mx, -21.0, 0.7), ax=(-0.62 * mx, -0.78, 0.0), side=(0.78 * mx, -0.62, 0.0)),
                 sackfree=((1.0, -30.0 + 2.0 * u, 3.4 + 0.8 * u), (0.35, 0.35, 0.85), 0.56 + 0.12 * u), rib=((-0.72, 0.62, 0.0), (0.55, 0.80, 0.0)), wave=(1.0, 4.0), ribdrop=(6.0, 6.0), held=False,
                 coins=tuple((x * (1 - 0.35 * u) * (mx if x < 0 else 1), y + 5.0 * u, [0, 0, 0, 0, 0, 0][k] + (4.0 * u if k % 2 == 0 and i == 4 else 0.0)) for k, (x, y) in enumerate(COINS6[: {4: 4, 5: 6, 6: 6}[i]])))
    return C


# ---- the way in: he drops from the top of the wall, rolls over his right shoulder and comes up grinning
def tuck(th, com=8.0, yaw=0.0, y=0.0):
    """A ball of a man turned forward by th degrees: knees at the chest, chin down."""
    R = ypr(yaw, th, 0.0)
    q = R @ np.array([0.0, -1.0, 4.0 / C30])
    return dict(tum=True, rigid=False, sit=True, b=(-q[0], y - q[1], com - q[2] * C30 - 14.0 + 0.0), pel=(yaw, th, 0.0), tor=(0.0, 34.0, 0.0), h=(0.0, 34.0, 0.0), feet=((3.4, -4.6, 8.2, 6.0, 0.0, "p"), (-3.4, -4.0, 7.4, -6.0, 0.0, "p")),
                knee=((0.10, -1.0, 0.9), (0.10, -1.0, 0.9)), rh=("p", (-6.6, -8.0, 14.0)), lh=("p", (6.6, -8.0, 15.0)), er=(-0.9, 0.2, 0.2), el=(0.9, 0.2, 0.2), sh=dict(ax=(-0.3, 0.6, 0.7), side=(0.7, -0.6, 0.0)), sack=((3.2, 7.2, 20.0), (0.1, -0.3, 0.95)), held=False)


def drop(i):
    C = base_pose()
    UPS = dict(rib=((-0.42, 0.16, 0.90), (0.10, 0.22, 0.96)), ribL=(17.0, 13.0), ribdrop=(0.0, 0.0))
    if i == 0:                 # crouched on the edge like a cat, the hands between the feet, looking down
        C.update(b=(0.0, 1.6, -7.4), pel=(0.0, 24.0, 0.0), tor=(0.0, 28.0, 0.0), h=(0.0, 10.0, 0.0), feet=((5.2, -1.0, 0.0, 28.0, 10.0), (-5.2, -1.0, 0.0, -28.0, 10.0)), knee=((0.9, -0.7, 0.5), (0.9, -0.7, 0.5)),
                 rh=("w", (-1.8, -5.4, 1.4)), lh=("w", (1.8, -5.4, 1.4)), er=(-0.9, 0.0, 0.3), el=(0.9, 0.0, 0.3), sh=dict(ax=(-0.85, -0.45, 0.20), side=(0.3, -0.8, 0.0)), sack=((3.6, 7.0, 19.0), (0.1, -0.3, 0.92)), held=False, wave=(1.4, 0.0), rib=((-0.85, 0.40, 0.30), (-0.80, 0.55, -0.05)))
    elif i == 1:               # pushes off
        C.update(b=(0.0, -0.5, 1.0), pel=(0.0, 12.0, 0.0), tor=(0.0, 16.0, 0.0), h=(0.0, 14.0, 0.0), feet=((3.8, 1.0, 0.0, 14.0, 50.0), (-3.8, 2.0, 0.0, -14.0, 54.0)), knee=(0.3, 0.3), rh=("t", (-10.5, -4.0, 24.0)), lh=("t", (10.5, -4.0, 25.0)), er=(-0.6, 0.5, -0.6), el=(0.6, 0.5, -0.6),
                 sh=dict(ax=(-0.5, -0.2, 0.85), side=(0.7, -0.7, 0.0)), sack=((3.8, 7.4, 21.0), (0.1, -0.35, 0.92)), held=False, wave=(1.6, 1.2), rib=((-0.62, 0.40, 0.68), (-0.30, 0.55, 0.78)))
    elif i in (2, 3):          # falling, arms up, scarf and sack above him
        k = i - 2
        C.update(b=(0.0, 0.0, 3.0), pel=(4.0 - 8 * k, 4.0, 3.0 - 6 * k), tor=(-4.0 + 8 * k, 6.0, 0.0), h=(0.0, 16.0, 0.0), tum=True, feet=((4.6 + 1.2 * k, -3.6 + 3.0 * k, 5.4 - 2.4 * k, 16.0, 26.0, "p"), (-5.6 + 1.0 * k, 0.6 - 3.0 * k, 3.4 + 2.2 * k, -18.0, 26.0, "p")),
                 knee=((0.5, -1.0, 0.2), (0.5, -1.0, 0.2)), rh=("t", (-9.0 + 1.6 * k, -2.0, 33.0 + 1.0 * k)), lh=("t", (9.4 - 1.4 * k, -1.0, 33.0 - 1.0 * k)), er=(-0.9, 0.2, 0.0), el=(0.9, 0.2, 0.0), sh=dict(ax=(-0.30 + 0.2 * k, 0.1, 0.95), side=(0.75, -0.65, 0.0)),
                 sack=((4.6 - 1.2 * k, 6.4, 34.0 + 1.0 * k), (0.1, -0.1, -0.98)), held=False, wave=(1.9, 1.0 + 2.6 * k), grin=0, eyes=1, **UPS)
    elif i == 4:               # the legs reach down
        C.update(b=(0.0, 0.0, 2.6), pel=(0.0, 0.0, 0.0), tor=(0.0, 6.0, 0.0), h=(0.0, 20.0, 0.0), feet=((3.6, -1.6, 0.0, 12.0, 34.0), (-3.6, -0.6, 0.0, -12.0, 34.0)), knee=(0.3, 0.3), rh=("t", (-10.6, -2.0, 29.0)), lh=("t", (10.6, -1.6, 29.4)), er=(-0.8, 0.4, -0.4), el=(0.8, 0.4, -0.4),
                 sh=dict(ax=(-0.40, 0.0, 0.92), side=(0.75, -0.65, 0.0)), sack=((4.0, 6.8, 29.0), (0.1, -0.2, -0.97)), held=False, wave=(1.7, 6.0), grin=0, **UPS)
    elif i == 5:               # down, deep in the knees
        C.update(b=(0.0, 1.4, -7.0), pel=(0.0, 30.0, 0.0), tor=(0.0, 30.0, 0.0), h=(0.0, 18.0, 0.0), feet=((4.8, -1.6, 0.0, 22.0, 6.0), (-4.8, -1.0, 0.0, -22.0, 6.0)), knee=((0.8, -0.8, 0.4), (0.8, -0.8, 0.4)), rh=("w", (-8.6, -7.0, 5.0)), lh=("w", (8.0, -7.4, 2.0)), er=(-0.9, 0.3, 0.3), el=(0.9, 0.3, 0.3),
                 sh=dict(ax=(-0.72, -0.40, 0.55), side=(0.5, -0.8, 0.0)), sack=((3.6, 7.6, 22.0), (0.1, -0.2, 0.96)), held=False, wave=(1.8, 1.4), rib=((-0.50, 0.40, 0.76), (-0.16, 0.50, 0.84)), grin=0)
    elif i in (6, 7, 8, 9):    # one roll over the right shoulder: head down, upside down, on the back, the feet come round
        th = (72.0, 158.0, 246.0, 322.0)[i - 6]
        C.update(tuck(th, yaw=(-16.0, -20.0, -14.0, -6.0)[i - 6]))
        C.update(rib=(((-0.5, 0.75, 0.45), (-0.3, 0.8, 0.5)), ((-0.55, 0.60, 0.55), (0.3, 0.7, 0.6)), ((-0.8, 0.2, 0.45), (0.5, 0.4, 0.7)), ((-0.8, -0.2, 0.5), (0.5, 0.1, 0.8)))[i - 6], wave=(1.6, i * 1.4), ribL=(14.0, 10.5), ribdrop=(1.0, 1.0), grin=0, eyes=0)
        if i >= 8:
            C.update(eyes=1)
        if i == 9:
            C.update(h=(0.0, 22.0, 0.0))
    elif i in (10, 11):        # up on one knee, the left hand on the floor; the shiv flicks out
        k = i - 10
        C.update(b=(0.0, 1.4, -6.0 + 0.6 * k), pel=(0.0, 16.0, 0.0), tor=(4.0 - 4 * k, 24.0 - 4 * k, 0.0), h=(0.0, 0.0, 0.0), feet=((4.4, -4.2, 0.0, 14.0, 0.0), (-3.6, 7.6, 0.4, -12.0, 70.0)), knee=((0.5, -0.9, 0.5), (0.35, -0.9, -0.1)), lh=("w", (8.0, -9.6, 1.6)), el=(0.9, 0.3, 0.2),
                 rh=("t", ((-7.0, -4.0, 14.6), (-9.4, -7.0, 17.6))[k]), sh=dict(ax=((-0.2, 0.9, 0.3), (-0.62, -0.30, 0.72))[k], side=(0.72, -0.60, 0.1)), er=(-0.9, 0.4, -0.1), sack=((3.8, 7.6, 17.4), (0.1, -0.35, 0.92)), held=False, wave=(1.6 - 0.2 * k, 4.0 + k), glint=2 * k)
    elif i == 12:              # springs up
        C.update(b=(0.0, 0.4, 2.0), pel=(0.0, 2.0, 0.0), tor=(-4.0, 6.0, 0.0), h=(4.0, 6.0, 0.0), feet=((3.8, -1.4, 1.6, 14.0, 40.0), (-3.8, 1.4, 1.6, -18.0, 44.0)), knee=(0.4, 0.4), rh=("t", (-10.0, -5.0, 21.0)), sh=dict(ax=(-0.44, -0.24, 0.86), side=(0.72, -0.66, 0.1)), sack=((4.2, 7.6, 15.6), (0.05, -0.42, 0.90)), wave=(1.8, 5.2),
                 rib=((-0.80, 0.55, -0.10), (-0.62, 0.70, -0.36)))
    elif i == 13:              # tosses the shiv
        C.update(b=(0.0, 0.8, -1.4), rh=("t", (-8.6, -7.2, 18.0)), shivfree=dict(p=(-12.6, -8.0, 24.6), ax=(-0.66, -0.20, 0.72), side=(0.72, -0.20, 0.66)), h=(-14.0, -10.0, 0.0), wave=(1.6, 5.7), er=(-0.9, 0.5, -0.4))
    else:
        C.update(b=(0.0, 0.8, -1.4), rh=("t", (-8.2, -6.8, 16.6)), sh=dict(ax=(-0.30, -0.44, 0.84), side=(0.70, -0.70, -0.10)), wave=(1.6, 6.0))
    return C


CX = {}


def pose(anim, f, deg, probe=False):
    C = channels(anim, f, deg)
    vy = VIEW_YAW[deg] if not (anim == "death" and f > 1) else 0.0
    SK = BN.skeleton(cam, C, deg, vy)
    ROOT, BP, BT, HW = SK["ROOT"], SK["BP"], SK["BT"], SK["HW"]
    W = np.zeros((rig.nv, 3))
    inv = np.linalg.inv(ROOT)
    fr = C["shivfree"]
    KM = T(pt(*fr["p"])) @ R4(aim((0, 0, 1), (1, 0, 0), fr["ax"], fr["side"])) if fr else T(SK["limbs"]["r"][2]) @ R4(aim((0, 0, 1), (1, 0, 0), C["sh"]["ax"], C["sh"]["side"]))
    if C["tum"] and not fr:
        KM = T(SK["limbs"]["r"][2]) @ R4(BT[:3, :3] @ aim((0, 0, 1), (1, 0, 0), C["sh"]["ax"], C["sh"]["side"]))
    # the sack: on his back, or on its own
    if C["sackfree"]:
        p, up, sq = C["sackfree"]
        c_ = pt(*p)
        SM = T(c_) @ np.diag([1 + 0.45 * (1 - sq), 1 + 0.45 * (1 - sq), sq, 1]) @ R4(aim((0, 0, 1), (0, -1, 0), up, (0, -1, 0)))
        top = xform(SM, (0, 0, 6.6 * U))
        d = unitv(SM[:3, :3] @ np.array([0, 0, 1.0]))
        nk = [top - d * 1.0 * U, top + d * 1.2 * U, top + d * 2.4 * U + np.array([0.5, 0, 0]) * U, top + d * 3.8 * U + np.array([1.6, -0.5, -0.8]) * U]
    else:
        p, up = C["sack"]
        c_, d = xform(BT, pt(*p)), unitv(BT[:3, :3] @ unitv(up))
        SM = T(c_) @ R4(aim((0, 0, 1), (0, -1, 0), d, BT[:3, :3] @ np.array([0, -1.0, 0])))
        top = xform(SM, (0, 0, 6.6 * U))
        if C["held"]:
            hl = SK["limbs"]["l"][2]
            sh_ = xform(BT, pt(4.9, 1.2, 25.6))
            nk = [top - d * 1.2 * U, sh_, hl, hl + np.array([0.3, -0.9, -2.4]) * U]
        else:
            nk = [top - d * 1.0 * U, top + d * 1.2 * U, top + d * 2.4 * U + np.array([0.3, -0.4, 0]) * U, top + d * 3.8 * U + np.array([1.0, -1.2, 0]) * U]
    for p_ in PARTS:
        n, V = p_["name"], p_["V"]
        if n in HEAD:
            W[p_["sl"]] = xform(HW, V)
            if n == "knot" and C["low"]:       # lying, the tails of the cloth fall
                z0 = float(xform(HW, pt(2.2, 5.0, 31.6))[2])
                z = W[p_["sl"], 2]
                W[p_["sl"], 2] = np.where(z > z0, z0 + 0.25 * (z - z0), z)
            continue
        if n in ("torso", "collar"):
            Vr = xform(BT, V)
        elif n in ("tail", "belt"):
            Vr = xform(BP, V)
            if n == "tail":
                for s_ in "lr":
                    S_, K_, A_, _m = SK["legs"][s_]
                    Vr = push_out(Vr, S_, K_, 2.9 * U)
        elif n == "sack":
            Vr = xform(SM, V)
        elif n == "neck":
            Vr = np.array(sweep(neck_path(nk), _nkr, seg=8, up=(0.2, 1, 0.1))[0])
        elif n in ("rib1", "rib2"):
            k = 0 if n == "rib1" else 1
            P0 = xform(BT, pt(-2.8 + 1.6 * k, 3.4 + 0.4 * k, 24.6 - 0.5 * k))
            D = np.array(C["rib"][k], dtype=float)
            Vr = np.array(ribbon(P0, D, C["ribL"][k], C["wave"][0], C["wave"][1] + 0.9 * k, (0.25, 0.10, 1.0) if abs(D[2]) < 0.8 * np.linalg.norm(D) else (1.0, -0.2, 0.1), (1.75, 1.35)[k], C["ribdrop"][k]))
            if C["low"]:
                Vr[:, 2] = np.maximum(Vr[:, 2], 0.5 * U)
        elif n in ("blade", "grip"):
            Vr = xform(KM, V)
        else:
            Vr = BN.limb(n, V, SK)
        W[p_["sl"]] = xform(ROOT, Vr)
    move = np.zeros(3)
    if C["sit"]:               # rolling: whatever part is lowest touches the floor
        keep = np.concatenate([np.arange(p_["sl"].start, p_["sl"].stop) for p_ in PARTS if p_["name"] not in ("rib1", "rib2", "blade", "grip", "knot")])
        move[2] = -float(W[keep, 2].min())
        W += move
    if C["low"]:
        W[:, 2] = np.maximum(W[:, 2], 0.0)
    if C["cx"] and not probe:
        if deg not in CX:      # lying, he and the sack stand in the middle of the cell
            xs = pose("death", 6, deg, probe=True)[:, 0]
            CX[deg] = -0.5 * float(xs.min() + xs.max())
        m = np.array([CX[deg] * C["cx"], 0, 0])
        W, move = W + m, move + m
    if probe:
        return W
    if C["low"] or C["sit"] or anim == "death" and f > 0:
        m = np.array([0, ground(W, cam, squash=False), 0])
        W, move = W + m, move + m
    else:
        ground(W, cam)
    lat = float(ROOT[:3, 0] @ VIEW)
    far = [f"{n}_{s_}" for n in ("arm", "fore", "hand", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if not (C["low"] or C["tum"]) else []
    coins = [xform(ROOT, pt(x, y, r)) + move for x, y, r in C["coins"]]
    if C["low"]:
        for q in coins:        # none below the ground row
            q[1] += max(-((cam.cell - 9.5 - cam.ay) / cam.s + float(q @ UPV)), 0.0) / math.sin(ELEV)
    return dict(W=W, C=C, deg=deg, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), mouth=xform(HW, MOUTH) + move, fwd=HW[:3, :3] @ np.array([0, -1.0, 0]), up=HW[:3, :3] @ np.array([0, 0, 1.0]),
                key=(deg, round(C["h"][0]), round(C["h"][1] / 8.0), C["rigid"]), far=far, coins=coins, tip=xform(ROOT @ KM, (0, 0, 9.0 * U)) + move)


# --------------------------------------------------------------- the picture ---
PLAN = {}
SKINNY = ("skin", "nose", "mask")


def face_plan(P):
    """Eyes and grin as this way of facing shows them."""
    f = P["fwd"]
    if float(f @ VIEW) < 0.16 or float(P["up"] @ UPV) < 0.12:
        return None
    (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
    sp, right = abs(ax - bx), f[0] > 0
    if sp >= 3.7:
        return dict(w=6, px=[(0, 0), (1, 0), (4, 0), (5, 0)], mw=6, m=[(0, 0, "d"), (1, 1, "t"), (2, 1, "t"), (3, 1, "t"), (4, 1, "t"), (5, 0, "d")])
    if sp >= 2.4:
        return dict(w=5, px=[(0, 0), (1, 0), (4, 0)] if right else [(0, 0), (3, 0), (4, 0)], mw=5, m=[(0, 0, "d"), (1, 1, "t"), (2, 1, "t"), (3, 1, "t"), (4, 0, "d")])
    return dict(w=2, px=[(0, 0), (1, 0)], mw=3, m=[(0, 0, "d"), (1, 1, "t"), (2, 1, "t")] if right else [(0, 1, "t"), (1, 1, "t"), (2, 0, "d")])


def seat_plan(P, S):
    """Once for every way the head faces: slide the eyes to where they stand on the mask, the grin to where it stands on skin."""
    pl = face_plan(P)
    if pl:
        reg, ok = S["reg"], S["solid"] & (S["g"] == rig.gi("head"))
        (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
        x0, y0 = int(math.floor(0.5 * (ax + bx) - 0.5 * pl["w"] + 0.5 + 1e-6)), int(math.floor(0.5 * (ay + by)))
        on = lambda x, y: ok[y, x] and reg[y, x] == RI["mask"]
        best = max(((dx, dy) for dx in range(-3, 4) for dy in (-1, 0, 1)), key=lambda d: sum(2 * on(x0 + d[0] + x, y0 + d[1] + y) + 0.4 * on(x0 + d[0] + x - 1, y0 + d[1] + y) + 0.4 * on(x0 + d[0] + x + 1, y0 + d[1] + y) for x, y in pl["px"]) - 0.35 * abs(d[0]) - 0.3 * abs(d[1]))
        pl["e"] = best
        mx, my = cam.project(P["mouth"])
        x0, y0 = int(math.floor(mx - 0.5 * pl["mw"] + 0.5 + 1e-6)), int(math.floor(my))
        on = lambda x, y: ok[y, x] and reg[y, x] == RI["skin"]
        pl["mo"] = max(range(-3, 4), key=lambda d: sum(2 * on(x0 + d + x, y0 + y) for x, y, _ in pl["m"]) - 0.35 * abs(d))
    return pl


def seat_hook(P, S):
    if S is None:
        for k in [k for k in PLAN if k[0] == P["deg"]]:
            PLAN.pop(k)
        CX.pop(P["deg"], None)


COIN = [(0, 0, "l"), (1, 0, "c"), (0, 1, "c"), (1, 1, "d")]


def paint(B, P, prev=None):
    C, N = P["C"], cam.cell
    S = rig.shade(B, prev, rigid=("head", "hairs", "band") if C["rigid"] else (), darker=P["far"], thin=("shiv", "scarf", "fore_l", "fore_r", "shin_l", "shin_r", "hairs"))
    img, solid, reg, g = S["img"], S["solid"].copy(), S["reg"], S["g"]
    if P["key"] not in PLAN:
        PLAN[P["key"]] = seat_plan(P, S)
    pl = PLAN[P["key"]]
    if pl:
        hd = solid & (g == rig.gi("head")) & ~S["line"]
        (ax, ay), (bx, by) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
        x0, y0 = int(math.floor(0.5 * (ax + bx) - 0.5 * pl["w"] + 0.5 + 1e-6)) + pl["e"][0], int(math.floor(0.5 * (ay + by))) + pl["e"][1]
        if C["eyes"]:
            for x, y in pl["px"]:
                if hd[y0 + y, x0 + x] and reg[y0 + y, x0 + x] == RI["mask"]:
                    img[y0 + y, x0 + x] = C_EYE
                if C["eyes"] == 2 and hd[y0 + y - 1, x0 + x] and reg[y0 + y - 1, x0 + x] == RI["mask"]:
                    img[y0 + y - 1, x0 + x] = C_EYE
        mx, my = cam.project(P["mouth"])
        x0, y0 = int(math.floor(mx - 0.5 * pl["mw"] + 0.5 + 1e-6)) + pl["mo"], int(math.floor(my))
        for x, y, k in pl["m"]:
            if hd[y0 + y, x0 + x] and reg[y0 + y, x0 + x] == RI["skin"]:
                img[y0 + y, x0 + x] = (C_DARK if k == "d" else C_TOOTH) if C["grin"] else (C_DARK if k == "t" else img[y0 + y, x0 + x])
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # ---- the coins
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
    # ---- a glint on the point of the shiv
    if C["glint"]:
        x, y = (int(math.floor(v)) for v in cam.project(P["tip"]))
        for r_ in range(0, 2 + (C["glint"] > 1)):
            for dx, dy in N4 if r_ else ((0, 0),):
                xx, yy = x + dx * r_, y + dy * r_
                if 3 <= xx < N - 3 and 3 <= yy < N - 8 and (not solid[yy, xx] or g[yy, xx] == rig.gi("shiv")):
                    img[yy, xx] = C_GLINT if r_ < 2 else rig.ci("aab6c6")
                    cm[yy, xx] = 2.0
    img[:1], img[N - 7:] = -1, -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], cm[..., None], np.full((N, N, 1), P["C"]["h"][0] / 50.0)], -1)
    return img, S, ref


den = Den(UNIT, HERE, rig, cam, pose, paint, decals, seat_hook, enters=[dict(name=f"{UNIT}_s_drop", dir="s", n=16, cell=80, anim="drop", still=True, fresh=(0, 6, 7, 8, 9, 10))])
den.fit(TOP_ROW, HEAD, ("foot_l", "foot_r"))
den.run()
