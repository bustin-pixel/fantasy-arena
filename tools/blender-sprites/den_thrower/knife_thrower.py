"""The Knife Thrower (unit id `knife_thrower`) -- the Rogue's Den's hired blade: a lean circus killer in oiled leather.

  tools/blender-sprites/den_thrower/run.sh [--quick | --dirs se,ne | --anims attack,death | --enter-only | --no-gif | --out DIR | --ss 4]

It began as a copy of the approved rogue family (../rogues/rogue.py), which it redrew byte for byte (48 files of 48) before anything was
changed. The pictures are made by the family's younger engine (raycore.py: the same camera, light, ray cast, per-pixel decision, outline
and export; denkit.py: joints, loop, output). The body, the clothes, the palette, the poses and the way in are new.

WHO HE IS
  Tall for a thief, all leg. A flat cap pulled down, a RED cloth over the lower face knotted at the nape with two loose tails; between
  the two a strip of pale skin and two hard eyes. A tight jerkin of blue-black oiled leather with a short split skirt, a bandolier of
  six bright knives with venom-lime points, long thin legs in high boots, fingerless gloves. A knife in the RIGHT hand, held by the
  blade; the left hand on his hip. No hood, no cloak, no daggers: he is none of the player's own four.

WHAT KEEPS THE SMALL THINGS STEADY
  The head moves in whole pixels. The eyes, the knives of the bandolier and the buckle are stamps: which of them a view shows is decided
  once, from the still, and they are only carried along.

Output (./out, the game's contract): cell 80, alpha 0 or 255, anchor (40, 72); knife_thrower_<dir>.png, _{idle,walk,attack,death,
walk_attack}.png (8 frames), knife_thrower_corpse_<dir>.png, all eight dirs rendered for real.
out/enter/knife_thrower_s_rope.png: 16 frames, cell 80; in frames 0 to 4 the hand on the rope is at the pixel GRIP.
"""

import math
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from denkit import *  # noqa: E402,F401,F403

UNIT = "knife_thrower"
TOP_ROW = 24                   # the top of the cap in the s still: 49 px with the outline
GRIP = (40, 10)                # the hand on the rope, frames 0 to 4 of the way in

# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, lit, pale edge
    "leather": ("1a1f29", "2c333d", "475467", "66758a", "93a5bb"),
    "cap":     ("0f1218", "1a1f29", "2c333d", "475467", "66758a"),
    "trouser": ("11141b", "232a36", "3c4759", "5a687d", "5a687d"),
    "boot":    ("2a1b18", "4d3428", "7a553b", "a87c55", "a87c55"),
    "strap":   ("2a1b18", "4d3428", "7a553b", "7a553b", "7a553b"),
    "skin":    ("7a4a3e", "bd876a", "e6b893", "f8dcbd", "f8dcbd"),
    "hair":    ("2a1b18", "2a1b18", "4d3428", "7a553b", "7a553b"),
    "mask":    ("7a161c", "a8242a", "c8332b", "ea5f45", "ea5f45"),
    "maskl":   ("7a161c",) * 5,
    "steel":   ("6b7787", "a7b4c4", "e2e9f0", "ffffff", "ffffff"),
    "grip":    ("475467", "6b7787", "a7b4c4", "e2e9f0", "e2e9f0"),
    "seam":    ("11141b",) * 5,
}
REGIONS = [  # name, ramp, vote weight, t0, t1, t2, edge kind, takes cast shadow
    ("jerkin", "leather", 1.0, -0.30, 0.28, 0.66, 1, True),
    ("sleeve", "leather", 1.0, -0.30, 0.18, 0.58, 1, False),
    ("skirt", "leather", 1.0, -0.30, 0.24, 0.62, 1, True),
    ("inside", "seam", 0.8, 0, 9, 9, 0, False),
    ("seam", "seam", 1.0, 0, 9, 9, 0, False),
    ("trouser", "trouser", 1.0, -0.30, 0.20, 0.60, 1, True),
    ("boot", "boot", 1.0, -0.35, 0.08, 0.56, 0, False),
    ("cuff", "boot", 1.2, -0.60, -0.15, 0.40, 0, False),
    ("strap", "strap", 1.0, -0.50, 0.10, 0.60, 0, False),
    ("cap", "cap", 1.1, -0.30, 0.30, 0.84, 1, False),
    ("peak", "cap", 1.2, -0.10, 0.50, 0.90, 0, False),
    ("skin", "skin", 1.2, -0.45, 0.00, 0.62, 0, False),
    ("hair", "hair", 1.0, -0.20, 0.35, 0.75, 0, False),
    ("mask", "mask", 1.2, -0.50, -0.05, 0.48, 0, False),
    ("maskl", "maskl", 1.0, 0, 9, 9, 0, False),
    ("tail", "mask", 1.3, -0.45, 0.02, 0.50, 0, False),
    ("steel", "steel", 1.4, -0.75, -0.35, 0.45, 0, False),
    ("tip", "steel", 1.4, 0, 9, 9, 0, False),
    ("grip", "grip", 1.2, -0.30, 0.30, 0.80, 0, False),
]
GROUPS = ["", "torso", "hips", "skirt", "belt", "neck", "head", "cap", "flap", "tails", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "leg_l", "leg_r",
          "shin_l", "shin_r", "foot_l", "foot_r", "knife"]
rig = Rig("0a0c12", RAMPS, REGIONS, GROUPS)
C_OUT, RI, PAL = rig.outline, rig.ri, rig.pal
C_LIME, C_LIME2 = rig.ci("a3e635"), rig.ci("65a30d")
C_WHITE, C_STEEL, C_STEEL2 = rig.ci("e2e9f0"), rig.ci("a7b4c4"), rig.ci("6b7787")
C_EYE, C_BROW = C_OUT, rig.ci("7a4a3e")
rig.col[RI["tip"]] = C_LIME     # the venom on the point of the knife in his hand

# -------------------------------------------------------------------- parts ---
J = Human(hip=(0, 0.6, 21.5), waist=(0, 0.4, 23.5), neck=(0, 0.2, 35.6), sho=(6.4, 0.3, 34.0), hj=(2.7, 0.6, 21.0), ua=9.4, fa=9.4, th=13.4, sh=13.4, ank=2.2, toe=4.2)

_TOR = [(21.6, 4.3, 3.6, 0, 0.4), (24.2, 4.2, 3.5, 0, 0.3), (28.0, 5.2, 4.1, 0, 0.0), (32.0, 6.3, 4.4, 0, 0.0), (34.6, 6.2, 4.0, 0, 0.2), (36.4, 4.2, 3.2, 0, 0.3), (37.8, 2.6, 2.6, 0, 0.2)]
rig.part("torso", ptube(_TOR, seg=32), "jerkin", group="torso")
rig.part("hips", ptube([(17.0, 2.0, 2.0, 0, 0.6), (18.6, 4.3, 3.7, 0, 0.6), (21.6, 4.5, 3.8, 0, 0.5), (23.6, 4.2, 3.5, 0, 0.4)], seg=24), "trouser", group="hips")
rig.part("neck", ptube([(34.6, 2.5, 2.6, 0, 0.3), (38.0, 2.4, 2.6, 0, 0.3)], seg=14), "mask", group="neck", caster=False)
rig.part("belt", ptube([(22.0, 4.2, 3.5, 0, 0.4), (22.3, 5.1, 4.4, 0, 0.4), (24.1, 5.0, 4.3, 0, 0.3), (24.4, 4.2, 3.5, 0, 0.3)], seg=28, sub=1, caps=(False, False)), "strap", group="belt", center=axis_center, caster=False)
SK_NU, SK_NV = 96, 8


def skirt_fn(u, v):
    """The jerkin's short skirt: split in front and behind, the corners drawn out."""
    a = 2 * math.pi * u
    s, c = math.sin(a), math.cos(a)
    gap = 0.16 + 0.34 * v
    # u runs round; the split is a pinch: points near the front and the back are pushed aside
    sg = 1.0 if s >= 0 else -1.0
    aa = abs(math.atan2(abs(s), c))                     # 0 front .. pi back
    aa = gap + (math.pi - gap - 0.10 - 0.20 * v) * (aa / math.pi)
    low = 17.6 - 1.7 * abs(math.cos(aa)) ** 3 + 0.5 * math.sin(3 * aa)
    r = 23.2 - (23.2 - low) * v
    rx, ry = 4.5 + 2.1 * v, 3.8 + 2.2 * v
    return tuple(pt(sg * rx * math.sin(aa), 0.4 - ry * math.cos(aa), r))


rig.part("skirt", band(skirt_fn, SK_NU, SK_NV), "skirt", "inside", group="skirt", center=axis_center, caster=False)

# ---- the head: long and lean; the cloth over the lower face and round to the nape, the cap on top
_HEAD = [(35.6, 2.0, 2.2, 0, -0.6), (36.4, 3.4, 3.9, 0, -0.7), (38.0, 4.5, 5.0, 0, -0.3), (40.2, 4.9, 5.3, 0, 0.0), (42.6, 4.9, 5.4, 0, 0.1), (44.4, 4.1, 4.6, 0, 0.2), (45.4, 2.0, 2.4, 0, 0.3), (45.6, 0.1, 0.1, 0, 0.3)]
rig.part("head", ptube(_HEAD, seg=32), "skin", group="head", center=lambda p: (0.0, 0.0, p[2]))


def flap_fn(u, v):
    """The cloth hanging off the bridge of the nose: a pointed bib, its folds pulled to the back."""
    a = (u - 0.5) * 2 * 1.62                            # from ear to ear round the front
    ca = math.cos(a)
    low = 36.8 - 3.6 * max(ca, 0.0) ** 1.6
    r = 39.7 - 0.2 * (1 - max(ca, 0.0)) - (39.7 - low) * v
    k = 1.0 + 0.05 * v - 0.16 * v * v
    return tuple(pt(5.25 * k * math.sin(a), -0.1 - (5.9 * k + 0.3 * v * max(ca, 0)) * ca, r))


_fu, _fv = 40, 8
_fV = [flap_fn(i / _fu, j / _fv) for j in range(_fv + 1) for i in range(_fu + 1)]
_fF = [(j * (_fu + 1) + i, j * (_fu + 1) + i + 1, (j + 1) * (_fu + 1) + i + 1, (j + 1) * (_fu + 1) + i) for j in range(_fv) for i in range(_fu)]
rig.part("flap", (_fV, _fF), "mask", "maskl", group="flap", center=axis_center, caster=False)
_knot = tuple(pt(0.0, 6.0, 39.2))
rig.part("knot", superellipsoid(3.0 * U, 2.4 * U, 2.8 * U, U=10, V=6, c=_knot), "tail", group="tails", caster=False)


def cap_tilt(V):
    """It sits a little up in front, so the eyes are seen under it, and a little down over his right ear."""
    M = T(pt(0, 0, 44.0)) @ R4(rot("y", -5.0) @ rot("x", -13.0)) @ T(-pt(0, 0, 44.0))
    return [tuple(p) for p in xform(M, np.array(V))]


def cap_geo():
    """A flat cap: a soft disc pulled forward over a stiff peak."""
    V, F = ptube([(43.4, 4.8, 5.3, 0, 0.2), (43.9, 5.2, 5.6, 0, 0.2), (44.7, 6.1, 6.0, 0, 0.3), (45.5, 6.0, 5.9, 0, 0.4), (46.1, 4.4, 4.5, 0, 0.5), (46.3, 0.1, 0.1, 0, 0.6)], seg=32)
    return cap_tilt(V), F


def peak_geo():
    V, F, n, m = [], [], 14, 4
    for j in range(m + 1):
        for i in range(n + 1):
            a = (i / n - 0.5) * 2 * 1.15
            t = j / m
            rr = 5.0 + 1.9 * t * math.cos(a * 0.9)
            V.append(tuple(pt(5.0 * math.sin(a) * (1 + 0.04 * t), -rr * math.cos(a) - 0.1, 44.5 - 0.1 * t)))
    off = len(V)
    V += [(x, y, z - 0.9 * U) for x, y, z in V]
    for j in range(m):
        for i in range(n):
            a = j * (n + 1) + i
            F += [(a, a + 1, a + n + 2, a + n + 1), (off + a, off + a + n + 1, off + a + n + 2, off + a + 1)]
    for i in range(n):                                   # the front edge
        a = m * (n + 1) + i
        F.append((a, a + 1, off + a + 1, off + a))
    return cap_tilt(V), F


rig.part("cap", cap_geo(), "cap", group="cap", center=axis_center)
rig.part("peak", peak_geo(), "peak", group="cap", smooth=False, caster=False, center=tuple(pt(0, -5.5, 44.0)))
HEAD_PARTS = ("head", "flap", "knot")
CAP_PARTS = ("cap", "peak")
TAIL_N = 10


def tail_geo(path, w):
    return sweep(path, lambda t: float(np.interp(t, [0, 0.25, 0.8, 1.0], [0.8, w, w, 0.35])) * U, seg=8, up=(0.25, 0.25, 1), flat=0.42)


_tp = [(0.0, (6.0 + i) * U, 0.9 - 0.1 * i * U) for i in range(TAIL_N + 1)]
for _k in (1, 2):
    rig.part(f"tail{_k}", tail_geo(_tp, 1.25), "tail", group="tails", smooth=True, caster=False, center=path_center(_tp))

# ---- the arms: tight sleeves, a fingerless glove, bare fingers
for _s in "rl":
    rig.part(f"arm_{_s}", utube([(1.6, 1.3, 1.4), (0.6, 2.3, 2.5), (-1.4, 2.5, 2.6), (-5.0, 2.0, 2.2), (-9.4, 1.75, 1.85), (-10.2, 1.2, 1.2)], seg=18), "sleeve", group=f"arm_{_s}", center=axis_center, caster=False)
    rig.part(f"fore_{_s}", utube([(-0.9, 1.2, 1.2), (0.0, 1.8, 1.8), (2.6, 1.95, 2.0), (6.4, 1.6, 1.6), (6.7, 1.95, 1.95), (9.2, 1.75, 1.75)], seg=16), "sleeve", group=f"fore_{_s}", caster=False, center=axis_center)
    rig.part(f"hand_{_s}", merge(ublob(3.5, 3.6, 3.8, (0, 0, 1.2)), ublob(1.6, 1.8, 2.8, (1.5 if _s == "r" else -1.5, -1.0, 1.6))), "skin", group=f"hand_{_s}", caster=False)
    _FING = [((-1.2, 0, 2.2), (-1.7, -0.3, 5.6)), ((0.0, 0, 2.4), (0.0, -0.4, 6.4)), ((1.2, 0, 2.2), (1.7, -0.3, 5.6)), ((1.4 if _s == "r" else -1.4, -0.2, 0.8), (3.4 if _s == "r" else -3.4, -1.0, 2.8))]
    _fg, _fs = [ublob(3.4, 2.3, 3.6, (0, 0, 1.2))], [((0, 0, 0), (0, 0, 2.4 * U))]
    for _a, _b in _FING:
        _a, _b = tuple(np.array(_a) * U), tuple(np.array(_b) * U)
        _fg.append(sweep([_a, tuple((np.array(_a) + _b) / 2 + (0, 0.2 * U, 0)), _b], lambda t: (0.72 - 0.16 * t) * U, seg=6))
        _fs.append((_a, _b))
    rig.part(f"handopen_{_s}", merge(*_fg), "skin", group=f"hand_{_s}", caster=False, center=seg_center(*_fs))

# ---- the legs: long and thin; high boots with a turned-down top
for _s in "lr":
    rig.part(f"leg_{_s}", utube([(1.4, 1.6, 1.8), (0.0, 2.7, 2.9), (-3.5, 2.55, 2.8), (-8.0, 2.1, 2.3), (-12.6, 1.8, 2.0), (-14.0, 1.4, 1.5)], seg=18), "trouser", group=f"leg_{_s}", center=axis_center)
    rig.part(f"shin_{_s}", utube([(0.9, 1.4, 1.5), (-0.2, 2.4, 2.6), (-2.2, 2.6, 2.8), (-2.5, 1.95, 2.25, 0, 0.2), (-5.5, 1.95, 2.3, 0, 0.4), (-9.5, 1.6, 1.8, 0, 0.1), (-13.4, 1.7, 1.9), (-14.4, 1.3, 1.5)], seg=18), "boot", group=f"shin_{_s}", center=axis_center)
    rig.part(f"foot_{_s}", merge(ublob(3.4, 7.4, 2.7, (0, -2.3, -0.9), 0.8, 0.9), ublob(3.2, 3.4, 3.6, (0, 0.6, -0.5))), "boot", group=f"foot_{_s}", caster=False)

# ---- the knife: origin between the fingers that hold it, +Z towards the pommel; the point sticks out below the fist
_kb = [(-4.0, 0.10), (-2.6, 0.95), (0.0, 1.30), (5.2, 1.30), (5.8, 0.9)]
_kV, _kF = [], []
for _i, (_z, _w) in enumerate(_kb):
    _kV += [(_w * U, 0, _z * U), (0, 0.55 * U, _z * U), (-_w * U, 0, _z * U), (0, -0.55 * U, _z * U)]
    if _i:
        for _k in range(4):
            _a, _b = (_i - 1) * 4 + _k, (_i - 1) * 4 + (_k + 1) % 4
            _kF.append((_a, _b, _b + 4, _a + 4))
rig.part("blade", (_kV, _kF), "steel", group="knife", smooth=False, caster=False, center=axis_center)
_gp = [(0, 0, 5.8 * U), (0, 0, 8.6 * U)]
rig.part("grip", merge(sweep(_gp, 0.75 * U, seg=8, up=(0, 1, 0)), ublob(2.2, 1.7, 2.0, (0, 0, 9.2))), "grip", group="knife", caster=False, center=axis_center)
rig.freeze()
PN, PARTS = rig.pn, rig.parts
KNIFE_PARTS = ("blade", "grip")

ARMS = ["arm_r", "arm_l", "fore_r", "fore_l"]
LEGS = ["leg_l", "leg_r", "shin_l", "shin_r", "foot_l", "foot_r"]
BODY = ["torso", "hips", "skirt", "belt"]
rig.set_gap(BODY, BODY, 9.0)
rig.set_gap("hips", "skirt", 0.010)
rig.set_gap(["torso", "neck"], ["neck", "torso"], 9.0)
rig.set_gap(BODY + ["neck"], ["head", "flap"], 0.012)
rig.set_gap(["head", "flap", "cap", "tails", "neck"], ["head", "flap", "cap", "tails", "neck"], 9.0)
rig.set_gap(BODY + ARMS + ["hand_l", "neck", "cap"], "tails", 0.012)
for _s in "lr":
    rig.set_gap(f"arm_{_s}", f"fore_{_s}", 9.0, both=True)
    rig.set_gap(f"fore_{_s}", f"hand_{_s}", 9.0, both=True)
    rig.set_gap(f"leg_{_s}", f"shin_{_s}", 9.0, both=True)
    rig.set_gap(f"shin_{_s}", f"foot_{_s}", 9.0, both=True)
    rig.set_gap(["leg_" + _s], ["hips"], 9.0, both=True)
rig.set_gap(BODY + ["neck"], ARMS + ["hand_l", "hand_r"], 0.013)
rig.set_gap(LEGS, "skirt", 0.010)
rig.set_gap(["head", "flap", "cap", "tails"], ARMS + ["hand_r", "hand_l", "knife"], 0.013)
rig.set_gap(ARMS + ["hand_l", "hand_r"], ["head", "flap", "cap"], 0.013)
for _a, _b in (("l", "r"), ("r", "l")):
    rig.set_gap([f"leg_{_a}", f"shin_{_a}", f"foot_{_a}"], [f"leg_{_b}", f"shin_{_b}", f"foot_{_b}"], 0.018)
rig.set_gap(BODY + ARMS + LEGS + ["hand_l"], "knife", 0.012)
rig.set_gap("knife", "hand_r", 9.0, both=True)


def decals(pidx, rest, reg, backf):
    """The strap over the chest, the lacing seam, the cloth of the mask on the head, the cropped hair, the gloves, the boots' straps."""
    reg = reg.copy()
    x, y, z = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U
    r = z * C30
    to = pidx == PN["torso"]
    d = strap_d(x, r)
    reg[to & (np.abs(d) < 1.55)] = RI["strap"]
    reg[to & (y > 0) & (np.abs(x) < 0.45) & (np.abs(d) > 1.55) & (r < 35.5)] = RI["seam"]       # the seam down his back
    hd = pidx == PN["head"]
    back = y > 0.4
    reg[hd & (r < 39.6)] = RI["mask"]
    reg[hd & back & (r < 37.8)] = RI["skin"]              # the nape under the knotted cloth
    reg[hd & back & (r > 39.8)] = RI["hair"]
    reg[hd & (y > -1.6) & (r > 41.4)] = RI["hair"]        # sideburns
    fl = pidx == PN["flap"]                               # two folds drawn from the nose to the nape
    a = np.arctan2(x, -y)
    f1 = np.abs(r - (37.9 - 1.5 * np.cos(a) + 0.4 * np.abs(a)))
    reg[fl & ~backf & (f1 < 0.36) & (np.abs(a) > 0.30)] = RI["maskl"]
    reg[pidx == PN["blade"]] = np.where(z[pidx == PN["blade"]] < -1.9, RI["tip"], RI["steel"])
    for s in "rl":
        q = pidx == PN[f"fore_{s}"]
        reg[q & (z > 6.5)] = RI["strap"]
        sh = pidx == PN[f"shin_{s}"]
        reg[sh & (z > -2.4)] = RI["cuff"]
    return reg


def strap_d(x, r):
    """Distance from the bandolier's middle line: from his LEFT shoulder down to the right hip."""
    return (r - 30.2 - 0.92 * x) * 0.74


def surf(x, r):
    """The front of the torso over (x, r)."""
    for a, b in zip(_TOR, _TOR[1:]):
        if a[0] <= r <= b[0]:
            t = (r - a[0]) / (b[0] - a[0])
            rx, ry, cy = (a[k] + (b[k] - a[k]) * t for k in (1, 2, 4))
            return cy - ry * math.sqrt(max(1 - (x / rx) ** 2, 0.02))
    return -3.6


BKN = [(x_, surf(x_, 30.2 + 0.92 * x_) - 0.3, 30.2 + 0.92 * x_) for x_ in (5.2, 3.2, 1.2, -0.8, -2.8, -4.8)]
EYE = pt(2.35, -5.3, 41.6)
BUCKLE = pt(0.0, -4.4, 23.2)

# -------------------------------------------------------------------- poses ---
VIEW_YAW = {0: 0.0, 45: -10.0, 90: -24.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 24.0, 315: 10.0}      # the head turns a little to the picture, so the eyes show
FEET0 = ((4.6, -3.6, 0.0, 16.0, 0.0), (-4.8, 2.6, 0.0, -30.0, 0.0))      # left, right: x, y, rows, toes out, heel up
KN0 = dict(ax=(-0.40, 0.166, 0.90), side=(0.924, -0.383, 0.0), spin=0.0)      # it turns in a plane that no view sees exactly from the edge
RH0, LH0 = ("t", (-10.4, -11.4, 34.6)), ("t", (6.4, -0.6, 23.6))


VIEW_HAND = {45: (-1.4, 3.0, 0.8), 225: (-1.6, 3.4, 0.4)}      # from these two the fist would cover the chest, or hide behind the head: held that much further back


def base_pose(deg=0):
    return dict(b=(-0.4, 0.4, 0.0), pel=(-8.0, 2.0, 0.0), tor=(-10.0, 0.0, 0.0), h=(0.0, 2.0, 0.0), hd=(0, 0), rigid=True, feet=FEET0, knee=(0.25, 0.30), rh=("t", tuple(a + b for a, b in zip(RH0[1], VIEW_HAND.get(deg, (0, 0, 0))))), lh=LH0,
                er=(-0.55, 0.45, -0.70), el=(1.0, 0.55, -0.1), kn=dict(KN0), knife=True, open_r=False, open_l=False, hand_r=None, hand_l=dict(dir=(-0.7, -0.4, -0.75), ref=(0, -1, 0)),
                turn=0.0, cx=0.0, lie=0.0, eyes=1, cap=None, tails=((0.72, 0.62, -0.16), 0.9, 0.0), flare=0.0, free=None)


def tail_path(k, C):
    """The k-th tail in head space: from the knot out along `dir`, hanging more towards its end, a wave running down it."""
    d, amp, ph = C["tails"]
    d = np.array(d, dtype=float)
    d = unitv(d + (np.array([0.10, 0.10, 0.22]) if k == 1 else np.array([-0.16, 0.06, -0.34])))
    L = 11.0 if k == 1 else 9.4
    side = unitv(np.cross(d, [0, 0, 1.0]))
    up = np.cross(side, d)
    p0 = np.array(_knot) / U
    out = []
    for i in range(TAIL_N + 1):
        t = i / TAIL_N
        w = amp * t ** 0.8 * math.sin(ph + (0.0 if k == 1 else 1.7) - 4.2 * t)
        q = p0 + d * L * t + up * 1.5 * w + side * 0.7 * w - np.array([0, 0, 1.0]) * C.get("droop", 1.0) * 2.4 * t * t
        out.append(tuple(q * U))
    return out


def step(p, x, toe, y0, stride, lift, duty=0.5, ball=16.0):
    """One foot through a light stride: it lands on the ball, never on the heel."""
    p %= 1.0
    if p <= duty:
        t = p / duty
        return (x, y0 - stride / 2 + stride * t, 0.0, toe, ball + 26.0 * max(t - 0.5, 0.0) / 0.5)
    t = (p - duty) / (1 - duty)
    return (x, y0 + stride / 2 - stride * ease(t), lift * math.sin(math.pi * t) ** 0.9, toe, ball + 26.0 + 14.0 * math.sin(math.pi * t) - 26.0 * t)


IDLE_SPIN = [0, 34, 82, 130, 180, 228, 278, 326]


def channels(anim, f, deg=0):
    C = base_pose(deg)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        # at his ease: he breathes, the weight goes over to the other hip, the knife rolls once over the fingers
        bob = [0, 0, -1, -1, -1, 0, 0, 0][f]
        C.update(b=(-0.4 + 0.5 * s, 0.4, 0.6 * bob), tor=(-10.0 + 1.5 * s, 0.0, 1.0 * s), hd=(0, 0), tails=((0.72, 0.62, -0.16), 0.9, ph), kn=dict(KN0, spin=IDLE_SPIN[f]),
                 rh=("t", C["rh"][1][:2] + (C["rh"][1][2] + [0, 0.4, 0.8, 0.8, 0.4, 0, 0, 0][f],)))
    elif anim == "walk":
        # light and half sideways, the left shoulder leading, on the balls of the feet
        bob = [0, 1, 1, 0, 0, 1, 1, 0][f]
        fl, fr = step(f / FRAMES, 2.6, -14.0, -2.2, 14.0, 5.8), step(f / FRAMES + 0.5, -2.4, -40.0, 1.6, 14.0, 5.8)
        C.update(b=(0.0, -0.4, bob - 0.6), pel=(-26.0 - 6.0 * c, 7.0, 1.5 * s), tor=(2.0 + 9.0 * c, 4.0, -1.5 * s), h=(0.0, 3.0, 0.0), feet=(fl, fr), knee=(0.05, 0.10),
                 rh=("t", tuple(a + b for a, b in zip((-8.8, -13.0 + 1.0 * c, 34.4 + 0.6 * s), VIEW_HAND.get(deg, (0, 0, 0))))), lh=("t", (9.4, -6.2 - 2.4 * c, 22.8 + 0.8 * c)), el=(0.9, 0.6, -0.4), hand_l=None,
                 tails=((0.80, 0.70, -0.20), 1.1, 2 * ph), droop=0.5, flare=0.10 + 0.05 * math.cos(2 * ph))
    elif anim in ("attack", "walk_attack"):
        C = throw(int(f) % FRAMES, deg)
        if anim == "walk_attack":       # the same throw on moving feet: short, quiet steps inside the stance, the walk's own dip
            fl, fr = step(f / FRAMES, 3.4, 4.0, -2.2, 8.0, 3.0, ball=12.0), step(f / FRAMES + 0.5, -3.6, -30.0, 1.6, 8.0, 3.0, ball=12.0)
            C["feet"] = (fl, fr)
            C["knee"] = (0.12, 0.16)
            C["b"] = (C["b"][0], C["b"][1], C["b"][2] + [0, 1, 1, 0, 0, 1, 1, 0][f] - 1.0)
    elif anim == "death":
        return death(int(f) % FRAMES, deg)
    elif anim == "rope":
        return rope(int(f))
    return C


def throw(i, deg=0):
    """1, 2 the arm goes back past the ear while the left hand takes aim; 3 it is out; 4 held; 5 to the bandolier; 6 the next knife."""
    C = base_pose(deg)
    if i in (0, 7):
        return channels("idle", 0, deg)
    if i == 1:
        C.update(b=(-0.6, 1.2, -0.6), pel=(-16.0, 0.0, 0.0), tor=(-20.0, -3.0, -2.0), rh=("t", (-10.6, 0.6, 40.4)), er=(-0.9, 0.5, -0.4), kn=dict(ax=(-0.25, 0.62, 0.74), side=(0.95, 0.0, 0.3), spin=0.0),
                 lh=("w", (6.0, -13.0, 31.0)), el=(0.8, 0.1, -0.6), hand_l=None, open_l=True, tails=((0.80, 0.30, -0.20), 0.8, 0.6))
    elif i == 2:
        C.update(b=(-0.8, 2.0, -1.0), pel=(-22.0, -3.0, 0.0), tor=(-30.0, -7.0, -4.0), h=(0.0, 0.0, -3.0), rh=("t", (-9.4, 5.4, 42.4)), er=(-1.0, 0.0, 0.1), kn=dict(ax=(-0.10, 0.95, 0.30), side=(0.95, 0.1, 0.0), spin=0.0),
                 lh=("w", (2.4, -17.6, 34.0)), el=(0.8, 0.2, -0.6), hand_l=None, open_l=True, tails=((0.85, 0.10, -0.25), 0.7, 1.2))
    elif i in (3, 4):
        k = i - 3
        C.update(b=(0.4, -1.6, -1.6 - 0.6 * k), pel=(14.0, 7.0, 0.0), tor=(26.0 + 3 * k, 9.0 + 2 * k, 3.0), h=(0.0, 5.0 + 2 * k, 2.0), feet=(FEET0[0], (-4.8, 2.6, 0.0, -22.0, 26.0)), knee=(0.2, 0.05),
                 rh=("w", (-0.6 + 0.4 * k, -27.0, 35.0 - 5.0 * k)), er=(-0.8, 0.3, -0.5), knife=False, open_r=True, hand_r=dict(dir=(0.05, -1.0, 0.10 - 0.45 * k), ref=(0, 0, -1)),
                 lh=("t", (11.0, 6.0 - k, 26.0 - k)), el=(0.7, 0.7, 0.1), hand_l=None, tails=((0.78, 0.72, -0.05 - 0.1 * k), 1.0, 2.2 + 0.8 * k), droop=0.4 + 0.3 * k, flare=0.10)
    elif i == 5:
        C.update(b=(0.0, -0.6, -1.0), pel=(4.0, 5.0, 0.0), tor=(10.0, 5.0, 1.0), h=(0.0, 4.0, 0.0), feet=(FEET0[0], (-4.8, 2.6, 0.0, -26.0, 10.0)),
                 rh=("t", (-0.6, -7.2, 30.2)), er=(-1.0, -0.2, -0.3), knife=False, hand_r=dict(dir=(0.75, 0.25, 0.1), ref=(0, -1, 0)), lh=("t", (9.0, 1.6, 24.0)), el=(1.0, 0.6, -0.1), hand_l=None,
                 tails=((0.60, 0.80, -0.10), 0.9, 4.2))
    else:
        C.update(b=(-0.2, 0.0, -0.4), pel=(-3.0, 3.0, 0.0), tor=(-2.0, 2.0, 0.0), rh=("t", (-7.4, -8.4, 33.6)), er=(-0.8, 0.2, -0.6), kn=dict(ax=(-0.62, -0.30, 0.72), side=(0.80, -0.1, 0.5), spin=0.0),
                 lh=("t", (7.0, 0.0, 23.6)), tails=((0.70, 0.66, -0.16), 0.9, 5.4))
    return C


# Where the cap and the knife end, seen from him as he lies: on the floor before him
CAP_LIES, KNIFE_LIES = ((-3.0, -20.5, 1.3), (1.0, 15.0, 1.3)), ((17.0, -19.0, 0.8), (22.0, 13.0, 0.8))      # (before him, behind his back: always on the viewer's side)


def flung(deg, start, end, t, top):
    """A thing that flies from his standing body (seen under `deg`) to its place on the floor, in one bow."""
    end = end[1] if 90 < LIE[deg] < 270 else end[0]
    a = xform(R4(rot("z", deg)), pt(*start))
    b = xform(R4(rot("z", LIE[deg])), pt(*end))
    p = a * (1 - t) + b * t
    p[2] = a[2] * (1 - t * t) + b[2] * t * t + top * U * math.sin(math.pi * min(t * 1.15, 1.0))
    return p


# Which way he lies in the end: 0 = head to the picture's right, his face to the viewer; 180 = his back
LIE = {0: 14.0, 45: -22.0, 90: 24.0, 135: 160.0, 180: 174.0, 225: 188.0, 270: 338.0, 315: 20.0}


def death(i, deg):
    """1 struck, thrown back, the cap flies; 2, 3 it spins him round; 4 down on one hip; 5 he slumps; 6 = 7 he lies, the cap beside him."""
    if i == 0:
        return channels("idle", 0, deg)
    if i == 7:
        return death(6, deg)
    C = base_pose()
    full_ = (LIE[deg] - deg) % 360.0
    full_ += 360.0 if full_ < 200 else 0.0          # he goes round once, always the same way
    C.update(turn=full_ * [0, 0.10, 0.42, 0.74, 0.95, 1.0, 1.0][i], cx=[0, 0, 0.2, 0.5, 0.85, 1.0, 1.0][i], knife=False, hand_l=None, dead=i >= 2,
             free=dict(t=[0, 0.22, 0.55, 0.85, 1.0, 1.0, 1.0][i], ax=(0.85, -0.52, 0.0), side=(0.52, 0.85, 0.0), spin=[0, 210.0, 90.0, 0.0, 0.0, 0.0, 0.0][i], tilt=[0, 60.0, -50.0, 30.0, 0, 0, 0][i]),
             cap=dict(t=[0, 0.12, 0.42, 0.80, 1.0, 1.0, 1.0][i], r=[0, (0.0, -16.0, 14.0), (40.0, -40.0, 30.0), (80.0, -20.0, 30.0), (100.0, -6.0, 8.0), (100.0, 0.0, -4.0), (100.0, 0.0, -4.0)][i]))
    if i == 1:
        C.update(b=(0.6, 1.6, -1.0), pel=(0.0, -5.0, 3.0), tor=(-14.0, -14.0, -4.0), h=(10.0, -14.0, 8.0), rh=("t", (-15.6, -2.0, 38.0)), lh=("t", (15.0, -2.0, 36.0)), er=(-0.6, 0.6, -0.6), el=(0.6, 0.6, -0.6),
                 open_r=True, open_l=True, eyes=2, tails=((0.9, 0.1, 0.4), 1.0, 1.0), droop=0.2)
    elif i == 2:
        C.update(b=(0.0, 0.0, -2.4), pel=(0.0, 4.0, -4.0), tor=(16.0, 4.0, -6.0), h=(20.0, 6.0, -8.0), rh=("t", (-16.0, 0.0, 34.0)), lh=("t", (16.0, 2.0, 33.0)), er=(-0.4, 0.8, -0.5), el=(0.4, 0.8, -0.5),
                 open_r=True, open_l=True, feet=((3.4, -1.6, 0.0, 10.0, 20.0), (-3.4, 2.4, 0.0, -10.0, 40.0)), tails=((-0.95, 0.35, 0.25), 0.8, 1.6), droop=0.2, flare=0.25)
    elif i == 3:
        C.update(b=(0.0, 0.0, -8.0), pel=(0.0, 14.0, 6.0), tor=(12.0, 14.0, 6.0), h=(10.0, 16.0, 8.0), rh=("t", (-13.0, -4.0, 26.0)), lh=("t", (14.0, 0.0, 27.0)), er=(-0.6, 0.6, -0.4), el=(0.6, 0.6, -0.4),
                 open_l=True, feet=((4.4, -4.0, 0.0, 14.0, 8.0), (-4.6, 6.0, 0.0, -10.0, 48.0)), tails=((-0.8, 0.6, 0.0), 0.8, 2.4), droop=0.6, flare=0.18)
    elif i == 4:
        C.update(rigid=False, b=(2.0, 0.0, -17.0), pel=(0.0, 0.0, 40.0), tor=(0.0, 14.0, 10.0), h=(0.0, 24.0, 20.0), hang=True, rh=("w", (3.0, -12.0, 13.0)), lh=("w", (17.0, -5.0, 1.6)), er=(-0.4, 0.4, 0.4), el=(0.4, 0.7, 0.4),
                 open_l=True, lie=0.7, foot_l=((0.95, 0.0, 0.25), (-0.3, -1.0, 0.0)), foot_r=((0.9, 0.0, 0.5), (-0.3, -1.0, 0.0)), feet=((-15.0, -8.0, 2.0, 0, 0), (-18.0, 0.0, 2.6, 0, 0)), knee=((-0.2, -1.0, 0.2), (-0.1, -1.0, 0.5)),
                 tails=((0.5, 0.6, 0.3), 0.6, 3.0))
    else:
        u = 1.0 if i == 5 else 0.0
        C.update(rigid=False, b=(-3.0, 0.0, -17.6), pel=(0.0, 6.0, 74.0 - 8 * u), tor=(6.0, 14.0, 10.0 - 6 * u), h=(0.0, 14.0 + 6 * u, 10.0 - 6 * u), hang=True, rh=("w", (10.0, -13.0, 1.6 + 2.0 * u)), lh=("w", (25.0, -12.0, 1.3)), er=(-0.5, -0.4, 0.7), el=(0.2, -0.9, 0.0),
                 open_l=True, open_r=True, lie=1.0, foot_l=((1.0, -0.2, 0.05), (-0.25, -1.0, 0.0)), foot_r=((0.95, 0.0, 0.1), (-0.4, -1.0, 0.1)), feet=((-17.0, -9.0, 1.9, 0, 0), (-25.0, -1.0, 2.4, 0, 0)), knee=((-0.1, -1.0, 0.0), (0.0, -1.0, 0.4)),
                 tails=((0.7, 0.7, 0.0), 0.5, 4.0), droop=2.0, eyes=0)
    return C


# ---- the way in: down a rope with one hand
RN = 16


def rope(i):
    if i >= RN - 1:
        return channels("idle", 0)
    C = base_pose()
    up = dict(dir=(0.0, 0.0, 1.0), ref=(0, -1, 0))
    if i < 4:                  # hanging by the left hand, one knee drawn up; the body turns slowly on the arm
        ph = 2 * math.pi * i / 4 + 0.55
        s, c = math.sin(ph), math.cos(ph)
        C.update(b=(-1.5, 0.0, 9.0), pel=(0.0, -2.0, -5.0), tor=(-6.0 + 5.0 * s, 0.0, -6.0), h=(6.0 * s, 12.0, -4.0), turn=20.0 * s, rh=("t", (-19.0, -4.0 + 1.0 * c, 35.6 + 0.8 * c)), er=(-0.2, 0.6, -0.8),
                 kn=dict(ax=(-0.62, -0.10, 0.76), side=(0.76, 0.0, 0.62), spin=0.0), lh=("w", (0.0, 0.0, 61.0)), el=(0.9, 0.5, 0.0), hand_l=up, grip=True,
                 feet=((1.4 + 0.8 * c, 2.0 + 0.6 * s, 9.6, 10.0, 48.0), (-4.4, -4.6, 21.6 + 0.6 * c, -14.0, 30.0)), knee=(0.2, 0.35), tails=((-0.62, 0.30, 0.80), 1.0, ph * 2), droop=-0.3, flare=0.10)
    elif i == 4:               # he looks down, the legs reach for the floor
        C.update(b=(-1.0, 0.0, 9.0), pel=(0.0, 0.0, -2.0), tor=(-4.0, 6.0, -4.0), h=(0.0, 26.0, 0.0), rh=("t", (-17.0, -5.0, 32.0)), er=(-0.4, 0.6, -0.7), kn=dict(ax=(-0.62, -0.10, 0.76), side=(0.76, 0.0, 0.62), spin=0.0),
                 lh=("w", (0.0, 0.0, 61.0)), el=(0.9, 0.5, 0.0), hand_l=up, grip=True, feet=((3.6, -2.6, 8.6, 12.0, 40.0), (-4.0, 1.4, 9.4, -16.0, 44.0)), tails=((-0.62, 0.30, 0.80), 1.0, 4.0), droop=-0.2, flare=0.06)
    elif i in (5, 6):          # into the knees; the hand still on the rope, then open above him
        k = i - 5
        C.update(b=(-0.4, 1.0, -8.4 + 3.0 * k), pel=(-4.0, 22.0 - 6 * k, 0.0), tor=(-4.0, 2.0, 0.0), h=(0.0, 14.0 - 6 * k, 0.0), rh=("t", (-14.6, -3.0, 29.0 + 2 * k)), er=(-0.5, 0.6, -0.5), kn=dict(ax=(-0.62, -0.10, 0.76), side=(0.76, 0.0, 0.62), spin=0.0),
                 lh=("w", (0.6, -1.0, 45.0 + 2.6 * k)), el=(0.9, 0.3, 0.0), hand_l=up, open_l=bool(k), feet=((5.8, -3.6, 0.0, 24.0, 0.0), (-5.8, 2.6, 0.0, -30.0, 14.0 * (1 - k))), knee=(0.7, 0.7), tails=((-0.50 + 1.0 * k, 0.50, 0.55 - 0.5 * k), 1.0, 5.0 + k), droop=0.2 + 0.4 * k, flare=0.14 - 0.06 * k)
    elif i == 7:
        C.update(b=(-0.4, 0.4, 0.0), tor=(-8.0, -2.0, 0.0), h=(0.0, 0.0, 0.0), rh=("t", (-12.6, -5.0, 31.0)), lh=("w", (2.0, -1.0, 50.0)), el=(0.9, 0.3, 0.0), hand_l=up, open_l=True, tails=((0.72, 0.62, -0.10), 1.0, 0.8))
    elif i == 8:               # one tug, and the rope goes
        C.update(b=(-0.8, 0.8, -2.6), pel=(-6.0, 8.0, 0.0), tor=(-8.0, 2.0, -3.0), h=(0.0, 4.0, -6.0), hd=(-1, 0), rh=("t", (-13.0, -5.4, 31.0)), lh=("w", (1.0, -1.0, 47.4)), el=(0.95, 0.3, -0.1), hand_l=up, tails=((0.72, 0.62, -0.16), 1.0, 1.8))
    elif i == 9:
        C.update(lh=("t", (11.0, -4.0, 28.0)), el=(0.9, 0.5, -0.4), hand_l=None, rh=("t", (-11.6, -6.0, 33.6)), tails=((0.72, 0.62, -0.16), 0.9, 2.8))
    elif i in (10, 11):        # the knife goes once round the finger
        C.update(rh=("t", (-11.4, -6.6, 34.8)), kn=dict(KN0, spin=(130.0, 250.0)[i - 10]), tails=((0.72, 0.62, -0.16), 0.9, 3.8 + (i - 10)), h=(-8.0, 6.0, 0.0))
    elif i == 12:
        C.update(rh=("t", (-11.4, -5.6, 35.6)), h=(-4.0, 4.0, 0.0), tails=((0.72, 0.62, -0.16), 0.9, 5.4))
    elif i == 13:              # a small bow, and he does not mean it
        C.update(b=(-0.4, 1.4, -1.0), pel=(-6.0, 22.0, 0.0), tor=(-4.0, 20.0, 0.0), h=(0.0, 26.0, 0.0), rh=("t", (-15.6, -2.0, 33.0)), er=(-0.6, 0.6, -0.4), lh=("t", (0.6, -6.8, 28.0)), el=(0.9, -0.3, -0.3), hand_l=dict(dir=(-0.9, 0.0, 0.1), ref=(0, -1, 0)),
                 feet=(FEET0[0], (-4.8, 4.0, 0.0, -34.0, 8.0)), tails=((0.6, 0.5, 0.4), 0.8, 0.6))
    else:
        C.update(b=(-0.4, 0.7, -0.4), pel=(-8.0, 9.0, 0.0), tor=(-8.0, 7.0, 0.0), h=(0.0, 8.0, 0.0), rh=("t", (-12.6, -5.0, 34.6)), lh=("t", (6.8, -2.0, 24.6)), tails=((0.72, 0.62, -0.10), 0.9, 1.6))
    return C


CX = {}


class Thrower:
    name, top_row, rigid = UNIT, TOP_ROW, ("head", "flap", "cap")
    thin = ("knife", "tails", "fore_l", "fore_r", "shin_l", "shin_r", "hand_l", "hand_r")
    rig = rig
    cam = Cam(1.0 / U, 64.0)

    def __init__(self):
        self.eyes, self.belt_kn, self.buckle = {}, {}, {}

    dead = False

    def decals(self, pidx, rest, reg, backf):
        reg = decals(pidx, rest, reg, backf)
        if self.dead:                      # his eyes are shut: two lines on the skin
            x, y, r = rest[:, 0] / U, rest[:, 1] / U, rest[:, 2] / U * C30
            reg[(pidx == PN["head"]) & (y < 0) & (np.abs(r - 41.4) < 0.62) & (np.abs(x) > 1.0) & (np.abs(x) < 3.6)] = RI["seam"]
        return reg

    def pose(self, anim, f, deg, probe=False):
        cam = self.cam
        C = channels(anim, f, deg)
        self.dead = bool(C.get("dead"))
        vy = VIEW_YAW[deg] * (1.0 if anim != "death" else [1, 0.8, 0, 0, 0, 0, 0, 0][int(f)])
        j = J.solve(C, deg, cam, vy)
        for s_ in "lr":                    # a lying foot is aimed by hand
            if C.get("foot_" + s_):
                S_, K_, A_, FM = j["legs"][s_]
                FM = T(A_) @ R4(aim((0, 0, 1), (0, -1, 0), *C["foot_" + s_]))
                j["legs"][s_] = (S_, K_, A_, FM)
        ROOT, BP, BT, HW = j["ROOT"], j["BP"], j["BT"], j["HW"]
        W = np.zeros((rig.nv, 3))
        # the knife
        kn = C["free"] or C["kn"]
        loose = None
        if C["free"]:
            loose = flung(deg, (-13.0, -7.5, 34.0), KNIFE_LIES, C["free"]["t"], 8.0)
        a_, s_ = unitv(kn["ax"]), np.array(kn["side"], dtype=float)
        s_ = unitv(s_ - a_ * float(s_ @ a_))
        sp = math.radians(kn.get("spin", 0.0))
        ax, side = a_ * math.cos(sp) + s_ * math.sin(sp), s_ * math.cos(sp) - a_ * math.sin(sp)
        hr = j["limbs"]["r"]
        if C["free"]:
            KM = T(loose) @ R4(rot("z", LIE[deg]) @ rot("y", kn["tilt"]) @ rot("z", kn["spin"]) @ aim((0, 0, 1), (1, 0, 0), a_, s_)) @ T((0, 0, -3.0 * U))
        else:
            hold = hr[2] + unitv(hr[2] - hr[1]) * 1.6 * U
            KM = T(hold + ax * 3.0 * U * (0.5 - 0.5 * math.cos(sp))) @ R4(aim((0, 0, 1), (1, 0, 0), ax, side))
        gone = xform(ROOT @ BT, pt(0, 0, 30))
        for p in PARTS:
            n, V = p["name"], p["V"]
            sl = p["sl"]
            if n in HEAD_PARTS or n in CAP_PARTS and not C["cap"]:
                W[sl] = xform(HW, V)
                continue
            if n in CAP_PARTS:
                q = C["cap"]
                W[sl] = xform(T(flung(deg, (0.0, 1.0, 45.5), CAP_LIES, q["t"], 14.0)) @ R4(rot("z", LIE[deg]) @ ypr(*q["r"])) @ T(-pt(0, 0, 44.4)), V)
                continue
            elif n[:4] == "tail":
                W[sl] = xform(HW, np.array(tail_geo(tail_path(int(n[-1]), C), 1.25)[0]))
                continue
            elif n in ("torso", "neck"):
                Vr = xform(BT, V)
            elif n in ("hips", "belt"):
                Vr = xform(BP, V)
            elif n == "skirt":
                low = np.clip((pt(0, 0, 23.2)[2] - V[:, 2]) / pt(0, 0, 6.0)[2], 0, 1)
                Vr = V.copy()
                Vr[:, :2] *= (1.0 + low * C["flare"] * 1.6)[:, None]
                Vr[:, 2] += low * C["flare"] * 6.0 * U
                Vr = xform(BP, Vr)
            elif n in KNIFE_PARTS:
                if not (C["knife"] or C["free"]):
                    W[sl] = gone
                    continue
                Vr = xform(KM, V)
                if C["free"]:
                    W[sl] = Vr
                    continue
            else:
                k, s2 = n.rsplit("_", 1)
                if k == "hand" and C["open_" + s2] or k == "handopen" and not C["open_" + s2]:
                    W[sl] = gone
                    continue
                Vr = J.limb_part(n, V, j)
            W[sl] = xform(ROOT, Vr)
        move = np.zeros(3)
        if anim == "death" and f > 0:
            if f in (6, 7) and probe:
                return W
            if deg not in CX:              # lying, the whole of him stands in the middle of the cell
                xs = self.pose("death", 6, deg, probe=True)[:, 0]
                CX[deg] = -0.5 * float(xs.min() + xs.max())
            move[0] = CX[deg] * C["cx"]
            over = (BOT_ROW - 0.05 - cam.ay) / cam.s + float((W @ UPV).min())
            move[1] = max(-over, 0.0) / math.sin(ELEV)
        grip = None
        if anim == "rope" and i_hand(f):
            h_ = xform(ROOT, j["limbs"]["l"][2] + np.array([0, 0, 1.3 * U]))
            gx, gy = cam.project(h_)
            if f <= 4:                     # the hand on the rope stays on one pixel
                d = cam.cell - 80
                move[0] = (GRIP[0] + d / 2 + 0.9 - gx) / cam.s
                move = move - UPV * ((GRIP[1] + d + 0.6 - gy) / cam.s)
            else:
                move[0] = (GRIP[0] + 0.9 - gx) / cam.s * (1.0 if f in (5, 8) else 0.0)
            grip = h_ + move
        W += move
        if anim != "death" and not (anim == "rope" and f <= 4):
            over = (cam.cell - 8 - 0.05 - cam.ay) / cam.s + W @ UPV
            W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
        elif anim == "death":
            W[:, 2] = np.maximum(W[:, 2], 0.0)
        R3 = ROOT[:3, :3]
        lat = float((R3 @ np.array([1.0, 0, 0])) @ VIEW)
        far = [f"{n}_{s_}" for n in ("arm", "fore", "leg", "shin", "foot") for s_, k in (("l", lat < -0.3), ("r", lat > 0.3)) if k] if C["lie"] < 0.5 else []
        BW, PW = ROOT @ BT, ROOT @ BP
        return dict(W=W, C=C, deg=deg, anim=anim, f=f, far=far, grip=grip, eyes=(xform(HW, EYE * (-1, 1, 1)) + move, xform(HW, EYE) + move), fwd=HW[:3, :3] @ np.array([0, -1.0, 0]),
                    chest=xform(BW, pt(0, -4.4, 30.2)) + move, bkn=[xform(BW, pt(*q)) + move for q in BKN], bkf=[BW[:3, :3] @ unitv((q[0] * 0.55, q[1], 0.0)) for q in BKN],
                    buckle=xform(PW, BUCKLE) + move, pfwd=PW[:3, :3] @ np.array([0, -1.0, 0]))

    # ---- the small marks
    def plan(self, P, S):
        deg, cam = P["deg"], self.cam
        # the eyes: how far apart this view shows them
        vis = float(P["fwd"] @ VIEW)
        (ax, _), (bx, _) = cam.project(P["eyes"][0]), cam.project(P["eyes"][1])
        sp = abs(ax - bx)
        if vis < 0.05:
            pl = None
        elif sp >= 3.7:
            pl = dict(w=6, px=[(0, -1, "b"), (1, 0, "e"), (0, 0, "e"), (4, 0, "e"), (5, 0, "e"), (5, -1, "b")])
        elif sp >= 2.0:
            pl = dict(w=5, px=[(0, -1, "b"), (0, 0, "e"), (1, 0, "e"), (4, 0, "e")] if P["fwd"][0] > 0 else [(0, 0, "e"), (3, 0, "e"), (4, 0, "e"), (4, -1, "b")])
        else:
            pl = dict(w=2, px=[(0, 0, "e"), (1, 0, "e"), (0 if P["fwd"][0] > 0 else 1, -1, "b")])
        old = self.eyes.get(deg)
        self.eyes[deg] = pl
        if S is not None and pl:           # slid sideways once, to where most of it stands on this view's own strip of skin
            x0, y0 = self.corner(P, pl)
            ok = lambda x, y: bool(S["solid"][y, x]) and S["reg"][y, x] == RI["skin"]
            pl["dx"], pl["dy"] = max(((dx, dy) for dx in range(-3, 4) for dy in (-1, 0, 1)), key=lambda d: sum(2 * ok(x0 + d[0] + x, y0 + d[1] + y) + 0.4 * ok(x0 + d[0] + x, y0 + d[1] + y + 1) + 0.3 * ok(x0 + d[0] + x - 1, y0 + d[1] + y) + 0.3 * ok(x0 + d[0] + x + 1, y0 + d[1] + y) for x, y, _ in pl["px"]) - 0.25 * abs(d[0]) - 0.3 * abs(d[1]))
        # the knives of the bandolier: those that face this view and stand two pixels clear of the last
        cx, cy = (int(math.floor(v)) for v in cam.project(P["chest"]))
        got, last = [], None
        for i, (q, n) in enumerate(zip(P["bkn"], P["bkf"])):
            x, y = (int(math.floor(v)) for v in cam.project(q))
            if float(n @ VIEW) > 0.22:
                step_ = -1 if P["bkf"][0][0] >= P["bkf"][-1][0] else 1         # a row of them, two pixels apart
                if last is not None and (x - last) * step_ < 2:
                    if (x - last) * step_ < 1:
                        continue
                    x = last + 2 * step_
                got.append((i, x - cx, y - cy))
                last = x
        self.belt_kn[deg] = got
        self.buckle[deg] = float(P["pfwd"] @ VIEW) > 0.30

    def corner(self, P, pl):
        (ax, ay), (bx, by) = self.cam.project(P["eyes"][0]), self.cam.project(P["eyes"][1])
        return int(math.floor(0.5 * (ax + bx) - 0.5 * pl["w"] + 0.5 + 1e-6)) + pl.get("dx", 0), int(math.floor(0.5 * (ay + by))) + pl.get("dy", 0)

    def stamps(self, img, S, B, P):
        C, cam, deg = P["C"], self.cam, P["deg"]
        N, solid, reg, g = cam.cell, S["solid"], S["reg"], S["g"]
        keep = S["img"] != C_OUT if False else None
        ch = solid & np.isin(g, [rig.gi("torso"), rig.gi("skirt"), rig.gi("belt")]) & (img != C_OUT)
        steady = P["anim"] in ("idle", "walk")
        cx, cy = (int(math.floor(v)) for v in cam.project(P["chest"]))
        last = None
        lively = P["anim"] in ("attack", "walk_attack", "death", "rope")
        items = [(i, cx + dx, cy + dy) for i, dx, dy in self.belt_kn.get(deg, [])] if not lively else \
                [(i,) + tuple(int(math.floor(v)) for v in cam.project(q)) for i, (q, n) in enumerate(zip(P["bkn"], P["bkf"])) if float(n @ VIEW) > 0.22]
        for i, x, y in items:
            if lively and last is not None and abs(x - last) < 2 and C["lie"] < 0.5:
                continue
            last = x
            for dy, col in ((-2, C_STEEL2), (-1, C_WHITE), (0, C_WHITE), (1, C_LIME)):
                if 0 < x < N and 0 < y + dy < N and ch[y + dy, x]:
                    img[y + dy, x] = col
        if self.buckle.get(deg) and float(P["pfwd"] @ VIEW) > 0.2:
            x, y = (int(math.floor(v)) for v in cam.project(P["buckle"]))
            for dx, dy, col in ((-1, 0, C_WHITE), (0, 0, C_STEEL), (-1, 1, C_STEEL), (0, 1, C_STEEL2)):
                if ch[y + dy, x + dx] and g[y + dy, x + dx] == rig.gi("belt"):
                    img[y + dy, x + dx] = col
        pl = self.eyes.get(deg)
        if pl is None and float(P["fwd"] @ VIEW) > 0.3 or P["anim"] == "death" and P["f"] > 1:
            sp = abs(cam.project(P["eyes"][0])[0] - cam.project(P["eyes"][1])[0])
            pl = dict(w=6, px=[(0, 0, "e"), (1, 0, "e"), (4, 0, "e"), (5, 0, "e")]) if sp >= 3.4 else dict(w=2, px=[(0, 0, "e"), (1, 0, "e")])
        if pl and C["eyes"] and not C.get("dead") and float(P["fwd"] @ VIEW) > 0.05 and C["lie"] < 0.5:
            x0, y0 = self.corner(P, pl)
            for dx, dy, k in pl["px"]:
                x, y = x0 + dx, y0 + dy
                if 0 < x < N and 0 < y < N and solid[y, x] and reg[y, x] == RI["skin"]:
                    img[y, x] = C_EYE if k == "e" else C_BROW

    def over(self, img, S, B, P):
        return None


def i_hand(f):
    return f in (0, 1, 2, 3, 4, 5, 6, 7, 8)


u = Thrower()
st = Studio(u, HERE, extra_anims=("walk_attack",))
st.fit(("cap",), ("foot_l", "foot_r"))


def info(f, P, cam):
    if P["grip"] is not None:
        x, y = cam.project(P["grip"])
        print(f"[{UNIT}] rope {f}: hand at pixel ({int(math.floor(x))}, {int(math.floor(y))})  exact {x:.2f}, {y:.2f}")


st.run([("rope", RN, 80, info)])
os._exit(0)
