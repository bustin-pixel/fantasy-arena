"""Ancient Automaton -- the Deep Forge's rare: a war machine of a forgotten age whose plates do not touch each other.

Started as a copy of ../knight2/knight.py (proved first to redraw the approved Knight byte for byte: proof/). The camera, the light,
the ray caster, the outline and the export steps are that builder's (by way of ../animated_armor); the body, the palette, the poses,
the marks, the death and the entrance pictures are new. Nothing here writes outside this folder.

  blender -b --factory-startup -P tools/blender-sprites/ancient_automaton/ancient_automaton.py --
    [--quick | --dirs se,ne | --anims attack | --enter | --ss 3 | --no-gif | --margins | --out DIR | --grow 1.5 [--cell 120]]

  --grow 1.5 is him as the dungeon meets him since 2026-12-27: the same model rendered half again as large (-> out_big/). What is laid
  out in whole pixels grows with him: the light in the gaps, the gold on the edges, the eyes, how far a plate drifts.

WHO IT IS
  Helm, breastplate, two pauldrons, two gauntlets, a chevron waist and two greaves: nine plates of old bronze, carved in flat facets
  like a dwarven king's effigy, a line of gold round every one of them. They HANG round a spine of golden light, with clear gaps. In the breastplate a
  diamond of light; in the narrow crowned mask two slanted eyes. No weapon: the right fist is the weapon, and it can leave the arm.

HOW IT DOES NOT FLICKER
  In the idle and in the walk no plate ever turns: each is the still's own plate moved by WHOLE pixels, so not one pixel of it can change.
  The gold rims are read off the picture itself (the edge of every plate), the core and the eyes are drawn by pixel from their place on the plate.

Model axes: X = side (+X is ITS LEFT), -Y = front, Z = up. Everything is written in sprite pixels (U = one pixel).
"""

import math
import os
import subprocess
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
UNIT = "ancient_automaton"
GROW = float(arg("--grow", 1.0))
BIG = GROW != 1.0
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out_big" if BIG else "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = int(arg("--cell", 8 * math.ceil(10 * GROW)))
AX, BOT_ROW = CELL / 2.0, CELL - 8   # foot anchor
FRAMES = 8
K = int(arg("--ss", 4))              # rays per pixel, each way
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims")) or "--enter" in ARGV
FLOORS = ("303040", "202020", "503020", "706040")     # the forge's floors

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.60, -0.35, 0.72]); KEY /= np.linalg.norm(KEY)   # key: upper left, in front (the roster's)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. The brief's: bronze #78350f, #b4622a, #e8a765, verdigris #4f8a78, gold #fde68a, the core #ffd86b, #fffbe6.
OUTLINE, LINE, SEAMC = "170a05", "2a1208", "4a200c"
RAMPS = {  # five tones, dark to light
    "bronze": ("5a280d", "78350f", "b4622a", "d08447", "e8a765"),
    "dark":   ("3a1a0b", "5a280d", "78350f", "96501f", "b4622a"),       # what lies behind and below: the fingers, the sole, the inside of the mask
    "gold":   ("7a4a16", "a8702a", "d3a04a", "fde68a", "fde68a"),       # the crown, the bosses
    "light":  ("ffd86b",) * 5,
    "void":   (LINE,) * 5,
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_LINE, C_SEAM = ci(OUTLINE), ci(LINE), ci(SEAMC)
C_B = [ci(c) for c in RAMPS["bronze"]]
C_G = [ci(c) for c in RAMPS["gold"]]
C_V = (ci("2f5a50"), ci("4f8a78"))                       # verdigris, in the shade and in the half-light
L_HEART, L_BODY, L_DIM, L_LOW = ci("fffbe6"), ci("ffd86b"), ci("c98a2e"), ci("7a4a16")
# the light by its level: 0 out, 1 guttering, 2 as it stands, 3 blazing. (heart, body, what it throws on the outline next to it)
GLOW = [(C_LINE, C_LINE, C_OUT), (L_DIM, L_LOW, C_LINE), (L_HEART, L_BODY, L_LOW), (L_HEART, L_HEART, L_DIM)]

# (name, ramp, weight in the vote for a pixel, N.L where one tone becomes the next, how much height in its own part adds, takes cast shadows)
REGIONS = [
    ("bronze", "bronze", 1.0, (0.17, 0.55, 0.87, 1.04), 0.20, True),
    ("dark",   "dark",   1.0, (0.00, 0.24, 0.52, 0.80), 0.10, True),
    ("gold",   "gold",   1.3, (-0.05, 0.22, 0.50, 0.80), 0.10, False),
    ("void",   "void",   1.0, (9.0, 9.0, 9.0, 9.0), 0.0, False),
    ("light",  "light",  1.5, (9.0, 9.0, 9.0, 9.0), 0.0, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T = np.array([r[3] for r in REGIONS])
REG_GRAD = np.array([r[4] for r in REGIONS])
REG_CAST = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
SHADE = 0.30               # how much darker a cast shadow makes the light on a plate

# ----------------------------------------------------------------- geometry ---
U = 1.0 / 40.0             # one unit of the drawing board, in model units: the plates are drawn a little larger than life ...
S_PX = 40.0 * float(arg("--scale", 0.945)) * GROW      # ... and scaled to the height the brief asks for
PX = 1.0 / S_PX            # one sprite pixel, in model units
AY = 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def hull(pts):
    """The convex block with these corners (px): every plate is carved out of a few of them, flat facet by flat facet."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new([float(q) for q in p])
    r = bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
    bmesh.ops.delete(bm, geom=[g for g in r["geom_interior"] if isinstance(g, bmesh.types.BMVert)], context="VERTS")
    bm.verts.index_update()
    V = [tuple(v.co) for v in bm.verts]
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return V, F


def sym(pts):
    return list(pts) + [(-x, y, z) for x, y, z in pts if x != 0]


def flipx(pts):
    return [(-x, y, z) for x, y, z in pts]


def flipy(pts):
    return [(x, -y, z) for x, y, z in pts]


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


# 4x4 helpers (numpy)
def T(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def R4(R3):
    M = np.eye(4)
    M[:3, :3] = R3
    return M


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ypr(yaw, pitch, roll):
    """+pitch leans FORWARD (-Y), +roll tips the top towards +X, +yaw turns left."""
    return rot("z", yaw) @ rot("y", roll) @ rot("x", pitch)


def unitv(v):
    v = np.array(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def frame3(axis, ref):
    a = unitv(axis)
    r = np.array(ref, dtype=float) - a * np.dot(ref, a)
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(a, [1.0, 0, 0])
    r = unitv(r)
    return np.stack([a, r, np.cross(a, r)], axis=1)


def aim(axis0, ref0, axis1, ref1):
    """3x3 rotation taking (axis0, ref0) of the rest pose onto (axis1, ref1)."""
    return frame3(axis1, ref1) @ frame3(axis0, ref0).T


def xform(M, P):
    P = np.asarray(P, dtype=float)
    return P @ M[:3, :3].T + M[:3, 3]



# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V local (N,3), F tris, rf, rb, m (its plate), blk, smooth, caster, bias)


def part(name, m, geo, reg="bronze", caster=True, bias=0.0):
    V = np.array(geo[0], dtype=float) * U
    tris = []
    for f in geo[1]:
        tris += [f] if len(f) == 3 else [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]
    F = np.array(tris, dtype=np.int64)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = (n * (V[F].mean(1) - V.mean(0))).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    PARTS.append(dict(name=name, V=V, F=F, rf=RI[reg], rb=RI[reg], m=m, blk=name, smooth=False, caster=caster, bias=bias))


# ---- the greaves (origin: on the floor under the ankle): a square boot, a shin plate that flares to the knee, a pointed knee guard; one piece
_BOOT = sym([(4.8, -7.4, 0.0), (3.4, -9.4, 0.0), (4.8, 5.0, 0.0), (4.6, -7.0, 2.8), (3.0, -8.8, 2.4), (3.6, -2.4, 4.8), (3.6, 4.6, 4.8), (4.8, 5.0, 2.4)])
_SHIN = sym([(3.0, -3.4, 3.4), (3.0, 3.4, 3.4), (5.0, -4.2, 9.4), (5.0, 4.2, 9.4), (4.6, -2.6, 10.6), (4.6, 3.0, 10.6), (0.0, -5.2, 8.8), (0.0, -4.6, 3.4)])
_KNEE = sym([(4.2, -4.4, 10.4), (0.0, -5.6, 11.6), (3.6, -5.0, 8.4), (0.0, -7.2, 9.4), (0.0, -5.6, 5.4), (2.8, -2.6, 8.4), (2.8, -2.6, 10.6)])
for _n, _s in (("R", -1.0), ("L", 1.0)):
    part("boot" + _n, "G" + _n, hull(_BOOT), bias=-0.02)
    part("shin" + _n, "G" + _n, hull(_SHIN), bias=-0.04)
    part("knee" + _n, "G" + _n, hull(_KNEE), bias=0.08)

# ---- the waist (origin: its middle): a belt of bronze and the chevron that hangs from it, before and behind
part("belt", "W", hull(sym([(8.4, -3.8, 1.2), (8.4, 3.8, 1.2), (6.4, -2.4, 2.8), (6.4, 2.4, 2.8), (7.8, -4.0, -1.2), (7.8, 4.0, -1.2), (0.0, -5.8, 1.0), (0.0, 5.4, 1.0), (0.0, -5.6, -1.4), (0.0, 5.2, -1.4)])), bias=0.04)
_CHEV = [(7.0, -4.0, -1.0), (0.0, -6.4, -0.6), (0.0, -5.4, -7.6), (6.0, -3.2, -3.4), (4.0, -2.0, -2.0), (0.0, -2.0, -4.6), (0.0, -2.6, 0.2)]
for _i, _p in enumerate((_CHEV, flipx(_CHEV), flipy(_CHEV), flipx(flipy(_CHEV)))):
    part(f"chev{_i}", "W", hull(_p), bias=-0.04)

# ---- the breastplate (origin: the middle of the core): a broad body, and two carved plates laid on it, before and behind
part("torso", "B", hull(sym([(5.2, -3.0, -6.4), (5.2, 3.0, -6.4), (12.4, -5.0, 0.8), (12.4, 5.0, 0.8), (12.0, -4.0, 3.4), (12.0, 4.0, 3.4), (4.4, -2.0, 5.4), (4.4, 1.8, 5.4),
                             (0.0, -6.8, 0.0), (0.0, 6.2, 0.0), (0.0, -4.6, -7.4), (0.0, 4.2, -7.4)])), bias=-0.05)
_PEC = [(0.6, -8.4, 2.2), (0.6, -8.4, -1.6), (12.2, -5.6, 3.6), (12.6, -5.4, 1.0), (8.4, -5.8, -2.2), (5.6, -3.6, 5.2), (0.6, -5.2, 5.0), (7.0, -2.0, 1.0)]
_ABD = [(0.4, -7.0, -1.8), (7.4, -5.0, -2.8), (5.0, -3.6, -6.8), (0.4, -5.2, -8.0), (3.0, -2.0, -5.0)]
for _i, _p in enumerate((_PEC, flipx(_PEC))):
    part(f"pec{_i}", "B", hull(_p), bias=0.05)
    part(f"scap{_i}", "B", hull(flipy(_p)), bias=0.05)
for _i, _p in enumerate((_ABD, flipx(_ABD))):
    part(f"abd{_i}", "B", hull(_p), bias=-0.08)
    part(f"loin{_i}", "B", hull(flipy(_p)), bias=-0.08)

# ---- the pauldrons (origin: the middle): a wing of bronze that rises outwards to a hard corner, a second plate under it
_yy = lambda q: [(x, y, z) for x, y_, z in q for y in (y_, -y_)]
_CAP = _yy([(-5.2, 4.4, 1.2), (-4.6, 4.8, -0.8), (-3.6, 2.6, 4.0), (6.6, 2.8, 8.2), (8.4, 4.0, 6.4), (8.2, 5.6, 0.6), (7.2, 5.4, -1.4), (1.0, 6.4, 1.0)])
_LAME = _yy([(-3.4, 4.0, -0.4), (7.0, 4.6, -0.6), (-2.6, 3.8, -2.8), (6.4, 4.2, -4.6), (2.2, 5.2, -3.6)])
# ---- the gauntlets (origin: the wrist's middle): a flared cuff, a thin wrist, a great square fist with a plate on its back, three fingers and a thumb
_xy = lambda q: [(x, y, z) for x_, y_, z in q for x in (x_, -x_) for y in (y_, -y_)]
_CUFF = _xy([(4.4, 4.4, 6.0), (5.0, 5.0, 4.4), (3.0, 3.2, -0.6)])
_FIST = _xy([(5.2, 5.4, -0.4), (6.0, 6.2, -2.0), (5.8, 6.0, -5.2)])
for _n, _s in (("R", -1.0), ("L", 1.0)):
    _f = (lambda p: p) if _s > 0 else flipx
    part("lame" + _n, "S" + _n, hull(_f(_LAME)), bias=-0.08)
    part("cap" + _n, "S" + _n, hull(_f(_CAP)), bias=0.05)
    part("cuff" + _n, "A" + _n, hull(_CUFF), bias=0.0)
    part("fist" + _n, "A" + _n, hull(_FIST), bias=0.04)
    for _k, _y in enumerate((-4.0, 0.0, 4.0)):
        part(f"fing{_k}{_n}", "N" + _n, hull([(x, _y + dy, z) for x_, d_, z in ((5.4, 1.9, -4.8), (5.6, 1.9, -7.4), (4.6, 1.6, -9.2)) for x in (x_, -x_) for dy in (d_, -d_)]), bias=0.08)
    part("thumb" + _n, "N" + _n, hull(_f([(x, y - 6.4, z) for x in (-4.4, 4.0) for y in (-1.4, 1.4) for z in (-3.4, -6.2)])), bias=0.04)

# ---- the helm (origin: the middle of its lower edge): a tall narrow mask, a heavy brow, a crown of six points, a short square beard thrust forward
part("skull", "H", hull(sym([(4.4, -2.6, 0.2), (4.4, 3.8, -0.6), (5.4, -3.0, 5.0), (5.4, 4.8, 5.0), (5.0, -3.0, 9.4), (5.0, 4.4, 9.4), (0.0, 6.2, 5.0), (0.0, 5.0, -0.6), (0.0, 5.8, 9.4)])), bias=-0.04)
part("mask", "H", hull(sym([(5.0, -5.8, 8.6), (5.2, -5.6, 3.0), (3.8, -6.0, -0.6), (0.0, -6.6, 2.6), (0.0, -6.6, 8.6), (1.8, -6.4, -1.0), (4.6, -1.6, 8.6), (4.6, -1.6, 0.0)])), caster=False)
part("nose", "H", hull(sym([(0.7, -6.0, 8.0), (0.0, -7.2, 7.6), (1.0, -6.0, 1.8), (0.0, -7.6, 2.0), (0.0, -5.4, 1.4)])), bias=0.12, caster=False)
_BROW = [(0.0, -7.8, 7.4), (0.0, -7.4, 8.8), (5.9, -6.0, 9.8), (5.8, -6.2, 8.7), (0.0, -4.0, 8.4), (5.4, -1.8, 9.2)]
part("brow0", "H", hull(_BROW), bias=0.14)
part("brow1", "H", hull(flipx(_BROW)), bias=0.14)
part("crown", "H", hull(sym([(5.2, -5.2, 9.0), (5.2, 4.6, 9.0), (5.8, -5.8, 11.0), (5.8, 5.2, 11.0), (0.0, -6.2, 9.2), (0.0, -6.8, 11.2), (0.0, 6.0, 9.0), (0.0, 6.6, 11.0)])), bias=0.02)
for _i, (_x, _y, _h) in enumerate(((0.0, -6.0, 14.6), (5.0, -5.2, 13.0), (-5.0, -5.2, 13.0), (5.0, 4.4, 13.0), (-5.0, 4.4, 13.0), (0.0, 5.8, 13.4))):
    part(f"spike{_i}", "H", hull([(_x * 0.96 + a, _y * 0.96 + b, 10.4) for a in (-1.3, 1.3) for b in (-1.1, 1.1)] + [(_x * 1.08 + a, _y * 1.05, _h) for a in (-0.5, 0.5)]), "gold", bias=0.05)
part("beard", "H", hull(sym([(3.4, -5.4, 1.2), (3.4, -6.6, -0.2), (3.2, -7.6, -3.0), (3.2, -5.0, -2.8), (3.2, -3.0, 0.4), (0.0, -7.6, 0.0), (0.0, -8.6, -3.4), (0.0, -5.6, 1.4)])), bias=0.0)

# ---- the light between them: one rod per gap (0..1 along +Z, stretched from plate to plate)
RODS = ("TN", "TW", "TR", "TL")
for _n in RODS:
    part("rod_" + _n, _n, ([(x / U, y / U, z / U) for z in (0.0, 1.0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                           [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), "light", caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
_off = 0
for _p in PARTS:
    _p["off"] = _off
    _off += len(_p["V"])
NV_ALL = _off
TRIS = np.concatenate([p["F"] + p["off"] for p in PARTS])
TRIS_LIST = [tuple(t) for t in TRIS.tolist()]
TPART = np.concatenate([np.full(len(p["F"]), i) for i, p in enumerate(PARTS)])
CAST_TRIS_LIST = [tuple(t) for p in PARTS if p["caster"] for t in (p["F"] + p["off"]).tolist()]
REST = np.concatenate([p["V"] for p in PARTS])
P_RF, P_RB = np.array([p["rf"] for p in PARTS]), np.array([p["rb"] for p in PARTS])
P_SMOOTH = np.array([p["smooth"] for p in PARTS])
P_BIAS = np.array([p["bias"] for p in PARTS])
P_Z0 = np.array([p["V"][:, 2].min() for p in PARTS])
P_ZR = np.array([max(np.ptp(p["V"][:, 2]), 1e-6) for p in PARTS])
PIECES = ["GR", "GL", "W", "B", "SR", "SL", "AR", "AL", "NR", "NL", "H"]
ALLM = PIECES + list(RODS)
P_PI = np.array([ALLM.index(p["m"].replace("N", "A") if p["m"] in ("NR", "NL") else p["m"]) for p in PARTS])          # which plate a part belongs to (the fingers: the gauntlet's)
GROUPS = {"GL": ["GL"], "GR": ["GR"], "W": ["W"], "B": ["B"], "armL": ["SL", "AL", "NL", "TL"], "armR": ["SR", "AR", "NR", "TR"], "H": ["H"]}


def decals(pidx, rest, reg):
    """What is painted on the plates in their own space: the dark of the eye holes, the turned gold hems."""
    reg = reg.copy()
    names = np.array([p["name"] for p in PARTS])[pidx]
    x, y, z = np.abs(rest[:, 0]) / U, rest[:, 1] / U, rest[:, 2] / U
    ze = 4.7 + 0.50 * (x - 1.4)            # each eye lies in a slanted slit of its own, no wider than it must be
    reg[(names == "mask") & (z > ze - 0.7) & (z < ze + 1.8) & (x > 0.9) & (x < 4.5) & (y < -2.6)] = RI["void"]
    reg[(names == "beard") & (z < -2.2)] = RI["gold"]
    return reg


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def rodrigues(axis, ang):
    a = unitv(axis)
    Kx = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)


def rot_angle(R0, R1):
    return math.degrees(math.acos(min(1.0, max(-1.0, (np.trace(R1 @ R0.T) - 1) / 2))))


def rot_between(R0, R1, t):
    Rr = R1 @ R0.T
    ang = math.acos(min(1.0, max(-1.0, (np.trace(Rr) - 1) / 2)))
    ax = np.array([Rr[2, 1] - Rr[1, 2], Rr[0, 2] - Rr[2, 0], Rr[1, 0] - Rr[0, 1]])
    if ang < 1e-4 or np.linalg.norm(ax) < 1e-6:
        return R1 if t > 0.5 else R0
    return rodrigues(ax, ang * t) @ R0



# -------------------------------------------------------------------- poses ---
TINY = np.diag([1e-4, 1e-4, 1e-4, 1.0])
# ---- how it hangs: where the origin of every plate is (px), and how it is turned (yaw, pitch, roll)
HANG = {
    "GR": ((-7.6, 1.4, 0.0), (-10, 0, 0)), "GL": ((7.6, -1.4, 0.0), (10, 0, 0)),
    "W": ((0.0, 0.0, 19.6), (0, 0, 0)), "B": ((0.0, 0.0, 34.4), (0, 0, 0)), "H": ((0.0, -2.0, 48.6), (0, 0, 0)),
    "SR": ((-19.6, 1.6, 36.2), (4, 0, 0)), "SL": ((19.6, 1.6, 36.2), (-4, 0, 0)),
    "AR": ((-21.0, -4.0, 21.0), (-10, -8, 3)), "AL": ((21.0, -4.0, 21.0), (10, -8, -3)),
}


def mat(pos, R):
    return T(np.array(pos, dtype=float) * U) @ R4(R)


STILL = {k: mat(p, ypr(*a)) for k, (p, a) in HANG.items()}
STILL["NR"], STILL["NL"] = STILL["AR"].copy(), STILL["AL"].copy()
ABOVE = ("W", "B", "SR", "SL", "AR", "AL", "NR", "NL", "H")
FEET_OF = {"G" + n_: np.concatenate([p["V"] for p in PARTS if p["m"] == "G" + n_]) for n_ in "RL"}
FEET_V = np.concatenate([np.arange(p["off"], p["off"] + len(p["V"])) for p in PARTS if p["m"] in ("GR", "GL")])


def base_pose():
    return dict(drift={}, mats={}, eye=2, core=2, tn=2, tw=2, ta=2, size=0.0, only=None, noro=set(), rim={}, fall=0.0, trail=None, free=None, extra=[])


def drift(C, names, dx=0, dy=0, dz=0, k=GROW):
    """By so many pixels (of the small picture; k=1: of this one)."""
    for n_ in names:
        a = C["drift"].get(n_, (0, 0, 0))
        C["drift"][n_] = (a[0] + dx * k, a[1] + dy * k, a[2] + dz * k)


# ---- the walk: the left greave lands on frame 0, the right on 4; everything above follows a little late, by whole pixels
DUTY, STRIDE = 0.625, 11.0
BOB = [-1, -1, 0, 0, -1, -1, 0, 0]
SWAY = [0, 1, 1, 0, 0, -1, -1, 0]
SWING = [4, 3, 0, -3, -4, -3, 0, 3]


if BIG:                                  # the same walk in its own pixels: there is room for the steps in between
    BOB, SWAY, SWING = [-1, -2, -1, 0, -1, -2, -1, 0], [0, 1, 2, 1, 0, -1, -2, -1], [6, 4, 0, -4, -6, -4, 0, 4]


def foot_path(p):
    """(y, z) of a greave through its cycle, p = 0 where it lands: carried back at a constant speed, then lifted and set down."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return -STRIDE / 2 + STRIDE * p / DUTY, 0.0
    t = (p - DUTY) / (1 - DUTY)
    return STRIDE / 2 - STRIDE * ease(t), 4.2 * math.sin(math.pi * t) ** 0.8


# ---- the blow: a punch. The plates above the waist turn about the spine; the right fist flies back, then straight ahead and off its arm.
# trunk yaw (+ brings the right shoulder forward), pitch, helm yaw; the fist's middle line: wrist (px, body), the way the knuckles point
BLOW = {
    1: (-9.0, -2.0, 5.0, (-23.0, 3.0, 25.5), (0.0, -0.45, -0.90)),
    2: (-24.0, -5.0, 16.0, (-24.5, 6.0, 38.5), (0.10, -1.0, -0.02)),
    3: (22.0, 7.0, -15.0, (-9.0, -27.0, 36.5), (0.0, -1.0, 0.0)),
    4: (24.0, 8.0, -16.0, (-9.0, -26.0, 35.5), (0.0, -1.0, 0.0)),
    5: (17.0, 6.0, -11.0, (-10.5, -20.5, 35.0), (0.0, -1.0, -0.02)),
    6: (6.0, 2.0, -4.0, (-19.0, -6.0, 26.5), (0.0, -0.42, -0.90)),
}
# which side of the body the fist passes on: facing s it comes down the middle line; facing n and nw it must clear the helm to be seen
BLOW_X = {0: 5.0, 45: 5.0, 180: -5.0, 225: 8.0}
BLOW_Z = {45: 4.5, 180: 3.0, 225: -5.0}


def aim_fist(G, d):
    d = unitv(d)
    ref = np.array([0.0, d[2], -d[1]])
    return mat(G, aim((0, 0, -1), (0, -1, 0), d, ref))


def attack(C, i, deg):
    yaw, pitch, hy, G, d = BLOW[i]
    piv = np.array([0.0, 0.0, 26.0]) * U
    TRK = T(piv) @ R4(ypr(yaw, pitch, 0.0)) @ T(-piv)
    HLF = T(piv) @ R4(ypr(yaw * 0.35, pitch * 0.4, 0.0)) @ T(-piv)
    Mm = C["mats"]
    for n_ in ("B", "SR", "SL", "AL", "NL"):
        Mm[n_] = TRK @ STILL[n_]
    Mm["W"] = HLF @ STILL["W"]
    Hm = TRK @ STILL["H"]
    Mm["H"] = Hm @ R4(ypr(hy, -0.8 * pitch, 0.0))
    if i in (3, 4, 5):
        G = (G[0] + BLOW_X.get(deg, 0.0), G[1], G[2] + BLOW_Z.get(deg, 0.0))
    Mm["AR"] = Mm["NR"] = aim_fist(G, d)
    dz = {1: 0, 2: 1, 3: -1, 4: -2, 5: -1, 6: 0}[i]
    drift(C, ("W", "B", "SR", "SL", "AL", "NL", "H"), dz=dz)
    drift(C, ("AL", "NL"), dy={1: -1, 2: -4, 3: 5, 4: 5, 5: 4, 6: 1}[i], dz={3: 1, 4: 1}.get(i, 0))       # the other fist swings against it, late
    if i == 3:                                # the plates are only hung together: they arrive late
        drift(C, ("H",), dz=1)
        drift(C, ("SR",), dy=-2)
    if i == 4:
        drift(C, ("SR",), dy=-3)
        drift(C, ("H",), dz=-1)
    C["eye"] = C["core"] = C["ta"] = 3 if i in (3, 4) else 2
    C["tn"] = C["tw"] = 3 if i in (3, 4) else 2
    C["size"] = {2: -0.6, 3: 1.2, 4: 1.0, 5: 0.4}.get(i, 0.0)


# ---- the death: the spine goes out from the top down, the plates drop one after another, the core gutters last. The heap is the corpse.
# (x, y of the plate's middle (px), the height its lowest point lies at, yaw, pitch, roll, the frame it lets go, the frame it is down)
HEAP = {
    "H":  (-7.0, -13.0, 0.0, -22, 26, -24, 1.3, 4.2),
    "SR": (-20.0, 3.0, 0.0, 14, 0, -30, 1.7, 4.0), "SL": (20.0, 5.0, 0.0, -20, 10, 152, 1.9, 4.4),
    "AR": (-19.0, -10.0, 0.0, 38, 84, 0, 1.5, 3.8), "AL": (19.0, -8.0, 0.0, -50, 86, 0, 1.8, 4.2),
    "B":  (0.5, 2.0, 5.0, 8, -62, 5, 2.6, 5.0),
    "W":  (9.5, 12.0, 0.0, 30, 12, 6, 3.0, 5.0),
    "GR": (-10.0, 12.0, 0.0, 150, 86, 0, 3.4, 5.4), "GL": (4.0, -10.0, 0.0, -62, 84, 0, 3.6, 5.6),
}
CEN, LOOSE_V = {}, {}
for _m in HEAP:
    _V = np.concatenate([p["V"] for p in PARTS if p["m"] == _m or (p["m"][0] == "N" and _m == "A" + p["m"][1])])
    CEN[_m] = 0.5 * (_V.min(0) + _V.max(0))
    LOOSE_V[_m] = _V - CEN[_m]


def lay(m, x, y, base, yaw, pitch, roll):
    R = ypr(yaw, pitch, roll)
    return T((x * U, y * U, base * U - (LOOSE_V[m] @ R.T)[:, 2].min())) @ R4(R) @ T(-CEN[m])


HEAP_M = {m: lay(m, *v[:6]) for m, v in HEAP.items()}
SLIDE, SINK = {}, {}


def fall_to(Ms, Mh, c, t):
    """A plate on its way from where it hung to where it lies: it turns about its own middle, drifts across at a constant speed and FALLS."""
    cs, ch = xform(Ms, c), xform(Mh, c)
    p = np.array([cs[0] + (ch[0] - cs[0]) * t, cs[1] + (ch[1] - cs[1]) * t, cs[2] + (ch[2] - cs[2]) * t * t])
    return T(p) @ R4(rot_between(Ms[:3, :3], Mh[:3, :3], t)) @ T(-np.asarray(c))


def channels_big(anim, f):
    """Idle and walk in the pixels of the larger picture."""
    C = base_pose()
    if anim == "idle":
        way = [0, 0, 1, 2, 2, 2, 1, 0][f]    # up and out in one line, and held there: seen from no side does a plate jog for one picture
        drift(C, ("B", "SR", "SL"), dz=way, k=1)
        for n_, s_ in (("R", -1), ("L", 1)):
            drift(C, ("S" + n_, "A" + n_, "N" + n_), dx=s_ * way, k=1)
            drift(C, ("A" + n_, "N" + n_), dz=-way, k=1)
        drift(C, ("H",), dz=[0, 0, 1, 2, 3, 3, 2, 1][f], k=1)
        C["size"] = [0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 0.5, 0.0][f]
        return C
    at = lambda T_, d: T_[(f - d) % 8]
    for n_, p in (("GL", f / FRAMES), ("GR", f / FRAMES + 0.5)):
        y, z = foot_path(p)
        drift(C, (n_,), dy=y - HANG[n_][0][1], dz=z)
    drift(C, ("W",), dx=at(SWAY, 0), dz=at(BOB, 0), k=1)
    drift(C, ("B", "SR", "SL"), dx=at(SWAY, 1), dz=at(BOB, 1), k=1)
    drift(C, ("SR", "SL"), dz=[1, 2, 1, 0, 1, 2, 1, 0][f], k=1)
    drift(C, ("H",), dx=at(SWAY, 2), dz=at(BOB, 2), k=1)
    for n_, s_ in (("R", 1), ("L", -1)):
        drift(C, ("A" + n_, "N" + n_), dx=at(SWAY, 1), dy=-s_ * at(SWING, 1), dz=at(BOB, 2), k=1)
        drift(C, ("S" + n_,), dy=-s_ * at(SWING, 1) / 4.0, k=1)
    return C


def channels(anim, f, deg):
    if BIG and anim in ("idle", "walk"):
        return channels_big(anim, f)
    C = base_pose()
    if anim == "idle":           # like breathing: apart and together again, the core swelling with them; the helm a little late, the fists sinking
        drift(C, ("B",), dz=[0, 0, 1, 1, 1, 1, 0, 0][f])
        drift(C, ("SR", "SL"), dz=[0, 0, 1, 1, 1, 1, 1, 0][f])
        for n_, s_ in (("R", -1), ("L", 1)):
            drift(C, ("S" + n_, "A" + n_, "N" + n_), dx=s_ * [0, 0, 1, 1, 1, 1, 0, 0][f])
            drift(C, ("A" + n_, "N" + n_), dz=[0, 0, 0, -1, -1, -1, 0, 0][f])
        drift(C, ("H",), dz=[0, 0, 1, 2, 2, 2, 1, 0][f])
        C["size"] = [0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 0.5, 0.0][f]
    elif anim == "walk":
        for n_, p in (("GL", f / FRAMES), ("GR", f / FRAMES + 0.5)):
            y, z = foot_path(p)
            drift(C, (n_,), dy=y - HANG[n_][0][1], dz=z)
        drift(C, ("W",), dx=SWAY[f], dz=BOB[f])
        drift(C, ("B", "SR", "SL"), dx=SWAY[(f - 1) % 8], dz=BOB[(f - 1) % 8])
        drift(C, ("SR", "SL"), dz=[0, 1, 1, 0, 0, 1, 1, 0][f])
        drift(C, ("H",), dx=SWAY[(f - 2) % 8], dz=BOB[(f - 2) % 8])
        for n_, s_ in (("R", 1), ("L", -1)):
            drift(C, ("A" + n_, "N" + n_), dx=SWAY[(f - 1) % 8], dy=-s_ * SWING[(f - 1) % 8], dz=BOB[(f - 2) % 8])
        for n_, s_ in (("R", 1), ("L", -1)):
            drift(C, ("S" + n_,), dy=-s_ * SWING[(f - 1) % 8] / 4.0)
    elif anim == "attack":
        if f not in (0, FRAMES - 1):
            attack(C, f, deg)
    elif anim == "death":
        C["fall"] = float(min(f, 6))
        f = min(f, 6)
        C["eye"], C["tn"] = [2, 1, 0, 0, 0, 0, 0][f], [2, 1, 0, 0, 0, 0, 0][f]
        C["ta"], C["tw"] = [2, 2, 0, 0, 0, 0, 0][f], [2, 2, 2, 0, 0, 0, 0][f]
        C["core"], C["size"] = [2, 3, 2, 2, 1, 1, 0][f], [0.0, 1.0, 0.0, -0.6, -0.6, -1.2, -0.6][f]
        if f == 1:                # struck: every plate jumps on its place
            drift(C, ("H",), dx=1, dz=2)
            drift(C, ("SR", "AR", "NR"), dx=-1, dz=1)
            drift(C, ("SL", "AL", "NL"), dx=2, dz=1)
            drift(C, ("B",), dz=1)
        elif f < 6:               # what still hangs sags, step by step
            drift(C, ABOVE, dz=[0, 0, -1, -2, -2, -2][f])
    elif anim == "core":
        assemble(C, f)
    return C


def pose(anim, f, deg, C=None):
    """-> dict: world vertices, the matrix of every plate, the effects of one frame."""
    C = channels(anim, f, deg) if C is None else C
    ROOT = R4(rot("z", deg))
    Mw = {}
    for m in PIECES:
        M = ROOT @ C["mats"].get(m, STILL[m])
        d = C["drift"].get(m)
        if d is not None:                    # whole pixels of the picture
            w = ROOT[:3, :3] @ np.array(d, dtype=float)
            rx, ru = math.floor(w[0] + 0.5), math.floor(float(w @ UPV) / (math.cos(ELEV) if d[1] == 0 else 1.0) + 0.5)
            M = T((rx * PX, 0.0, ru * PXZ)) @ M
            if m in FEET_OF and AY > -1e4:   # a greave that strides towards the viewer is never drawn below the ground row
                low = AY - S_PX * float((xform(M, FEET_OF[m]) @ UPV).min()) - BOT_ROW
                if low > 0.2:
                    M = T((0.0, 0.0, math.ceil(low - 0.2) * PXZ)) @ M
        Mw[m] = M
    if C["fall"] > 0:
        for g_, v in HEAP.items():
            t = min(max((C["fall"] - v[6]) / (v[7] - v[6]), 0.0), 1.0)
            if t > 0:
                Mw[g_] = fall_to(Mw[g_], ROOT @ HEAP_M[g_], CEN[g_], t)
                if g_[0] == "A":
                    Mw["N" + g_[1]] = Mw[g_].copy()
    shown = lambda m: C["only"] is None or m in C["only"]
    pt = lambda m, q: xform(Mw[m], np.array(q, dtype=float) * U)
    ends = {"TN": ("B", (0, 0, 2.0), "H", (0, 1.0, 3.0), C["tn"]), "TW": ("W", (0, 0, 0.0), "B", (0, 0, -4.0), C["tw"]),
            "TR": ("SR", (-1.0, 0, -2.0), "AR", (0, 0, 4.0), C["ta"]), "TL": ("SL", (1.0, 0, -2.0), "AL", (0, 0, 4.0), C["ta"])}
    for r_, (a, qa, b, qb, lv) in ends.items():
        if r_ in (C["free"] or {}):
            p, q = (xform(ROOT @ STILL["B"], np.array(v_) * U) for v_ in C["free"][r_])
        elif lv > 0 and shown(r_) and (C["only"] is None or (a in C["only"] and b in C["only"])) and r_ not in C["noro"]:
            p, q = pt(a, qa), pt(b, qb)
        else:
            Mw[r_] = T((0, 0, 0.5)) @ TINY
            continue
        L_ = max(float(np.linalg.norm(q - p)), 1e-4)
        Mw[r_] = T(p) @ R4(frame3(q - p, (0.0, -1.0, 0.0))[:, [2, 1, 0]] * (1, -1, 1)) @ np.diag([PX * GROW, PX * GROW, L_, 1.0])
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        ok = p["m"] in RODS or shown(p["m"])
        W[p["off"]:p["off"] + len(p["V"])] = xform(Mw[p["m"]] if ok else T((0, 0, 0.5)) @ TINY, p["V"])
    if C["fall"] > 0:            # the heap is moved whole: centred in the cell, and nothing of it is ever drawn below the feet's row
        e_ = ease((C["fall"] - 1.6) / 3.4)
        sh = np.array([SLIDE.get(deg, 0.0) * e_, SINK.get(deg, 0.0) * e_, 0.0])
        sh[2] -= min(0.0, float(((BOT_ROW - 0.05 - AY) / S_PX + (W + sh) @ UPV).min())) / math.cos(ELEV)
        W += sh
        Mw = {k: T(sh) @ v for k, v in Mw.items()}
    lo = float(((BOT_ROW - 0.05 - AY) / S_PX + W @ UPV).min())
    return dict(view=deg, anim=anim, f=f, W=W, C=C, M=Mw, lo=lo)


def seat_heap(deg):
    SLIDE[deg] = SINK[deg] = 0.0
    P = pose("death", FRAMES - 1, deg)
    SLIDE[deg] = -float(P["W"][:, 0].min() + P["W"][:, 0].max()) / 2
    SINK[deg] = -P["lo"] / math.sin(ELEV)


def seat(deg):
    """Every view stands on the same ground row: the feet lie at different depths from view to view, so the origin row is re-seated."""
    global AY
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEET_V] @ UPV).min())
    AY = math.floor(AY * 4 + 0.5) / 4 - 0.02 if "--raw" not in ARGV else AY
    return AY


def use_cell(c):
    """A bigger or smaller cell: the same picture, more or less room round it."""
    global CELL, AX, BOT_ROW, AY
    dy = (c - 8) - BOT_ROW
    CELL, AX, BOT_ROW, AY = c, c / 2.0, c - 8, AY + dy


# --------------------------------------------------------------- 2D helpers ---
def shifted(a, dy, dx, fill=0):
    """out[y, x] = a[y - dy, x - dx]."""
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def grow(m, nb=N4):
    out = m.copy()
    for dy, dx in nb:
        out |= shifted(m, dy, dx, False)
    return out



# -------------------------------------------------------------------- marks ---
# The core, the eyes, the carved lines: laid out by pixel from their place on their plate. A plate that only moves by whole pixels keeps them exactly.
def side_line(names, kind, x, yz):
    """A line on the outer face of a plate: points (y, z) seen from the side x."""
    pts, sg = [], 1.0 if x > 0 else -1.0
    for y, z in yz:
        hits = []
        for n_ in names:
            p = PARTS[PN[n_]]
            bv = BVHTree.FromPolygons(p["V"].tolist(), [tuple(t) for t in p["F"].tolist()], all_triangles=True)
            loc, nrm, _, _ = bv.ray_cast((sg * 2.0, y * U, z * U), (-sg, 0.0, 0.0))
            if loc is not None:
                n = np.array(nrm)
                hits.append((np.array(loc), n if n[0] * sg > 0 else -n))
        if hits:
            pts.append(max(hits, key=lambda h: h[0][0] * sg))
    MARKS.append(dict(parts=[PN[n_] for n_ in names], m=PARTS[PN[names[0]]]["m"], kind=kind, pts=np.array([a for a, _ in pts]), nn=np.array([b for _, b in pts])))


def surf(name, x, z, front=True):
    """The point of a part at (x, z) px on its front (or back), in the plate's own space, and the way it looks there."""
    p = PARTS[PN[name]]
    bv = BVHTree.FromPolygons(p["V"].tolist(), [tuple(t) for t in p["F"].tolist()], all_triangles=True)
    s = -1.0 if front else 1.0
    loc, nrm, _, _ = bv.ray_cast((x * U, s * 2.0, z * U), (0.0, -s, 0.0))
    if loc is None:
        raise RuntimeError(f"no surface of {name} at {x}, {z}")
    n = np.array(nrm)
    return np.array(loc), n if n[1] * s > 0 else -n


MARKS = []


def stroke(names, kind, xz, front=True):
    """A thin line over one or more parts of one plate."""
    names = [names] if isinstance(names, str) else names
    pts = []
    for x, z in xz:
        hits = []
        for n_ in names:
            try:
                hits.append(surf(n_, x, z, front))
            except RuntimeError:
                pass
        if hits:
            pts.append(min(hits, key=lambda h: h[0][1] if front else -h[0][1]))
    MARKS.append(dict(parts=[PN[n_] for n_ in names], m=PARTS[PN[names[0]]]["m"], kind=kind, pts=np.array([a for a, _ in pts]), nn=np.array([b for _, b in pts])))


line_ = lambda a, b, n=12: [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
for _s in (-1, 1):
    stroke("mask", "eye", line_((_s * 1.7, 4.9), (_s * 3.9, 6.1)) if not BIG else line_((_s * 1.6, 4.85), (_s * 4.1, 6.2)))
    stroke(["pec0", "pec1"], "gold", line_((_s * 4.4, 0.4), (_s * 11.4, 2.4)))
    stroke(["scap0", "scap1"], "gold", line_((_s * 3.0, 0.4), (_s * 11.4, 2.4)), front=False)
    stroke(["chev0", "chev1"], "gold", line_((_s * 5.2, -2.6), (_s * 0.4, -5.6)))
    stroke(["chev2", "chev3"], "gold", line_((_s * 5.2, -2.6), (_s * 0.4, -5.6)), front=False)
    _r = "RL"[_s > 0]                        # the king's mark on the outer face of each pauldron, a band on each fist
    for _t in (-1, 1):
        side_line(["cap" + _r], "gold", _s, line_((_t * 3.6, 4.2), (0.0, 0.6)))
    side_line(["fist" + _r], "gold", _s, line_((-5.0, -2.8), (5.0, -2.8)))
    stroke(["cap" + _r], "gold", line_((_s * 6.2, 5.2), (_s * -1.6, 1.4)))
    stroke(["cap" + _r], "gold", line_((_s * 6.2, 5.2), (_s * -1.6, 1.4)), front=False)
stroke("skull", "gold", line_((0.0, 0.4), (0.0, 8.2)), front=False)
CORE_AT, CORE_N = np.array([0.0, -8.4, 0.3]) * U, np.array([0.0, -1.0, 0.0])          # the diamond in the breastplate
BACK_AT, BACK_N = np.array([0.0, 8.4, 0.3]) * U, np.array([0.0, 1.0, 0.0])            # and the slit behind it


def thin(p, q):
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


def diamond(M, at, w, h):
    """The pixels of an upright diamond on a plate: [(x, y, how far from its middle 0..1)]."""
    c = project(xform(M, at))
    ex = project(xform(M, at + (w * U, 0, 0))) - c
    ez = project(xform(M, at + (0, 0, h * U))) - c
    det = ex[0] * ez[1] - ex[1] * ez[0]
    if abs(det) < 1.2 * GROW * GROW:      # seen from its edge: a sliver of light
        e_ = 1.05 * GROW * (1 if ex[0] >= 0 else -1)
        ex, det = np.array([e_, 0.0]), e_ * ez[1]
    out = []
    n_ = int(9 * GROW)
    for y in range(int(c[1]) - n_, int(c[1]) + n_ + 1):
        for x in range(int(c[0]) - n_, int(c[0]) + n_ + 1):
            dx, dy = x + 0.5 - c[0], y + 0.5 - c[1]
            a, b = (dx * ez[1] - dy * ez[0]) / det, (dy * ex[0] - dx * ex[1]) / det
            r = abs(a) + abs(b)
            if r <= 1.0:
                out.append((x, y, r))
    return out


def draw_core(img, M, C, ok, at=CORE_AT, w=3.7, h=6.4):
    """The diamond: gold set in bronze, body, heart."""
    lv, s = GLOW[C["core"]], C["size"]
    D = diamond(M, at, w + 0.7 * s, h + s)
    if C["core"] == 0:
        lv = (ci("96501f"), C_SEAM, C_LINE)
    px = {(x, y): r for x, y, r in D if ok(x, y)}
    for (x, y), r in px.items():
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):          # the dark round it
            if (x + dx, y + dy) not in px and ok(x + dx, y + dy):
                img[y + dy, x + dx] = L_LOW if C["core"] >= 2 else C_LINE
    for (x, y), r in px.items():
        img[y, x] = lv[0] if r < (0.50 if C["core"] < 3 else 0.8) else lv[1]


def draw_eye(img, px, ok, lvl):
    """A slanted eye of the larger picture, two rows high: white hot towards the nose, gold outwards."""
    lv = GLOW[lvl]
    cols = {}
    for x, y in px:
        cols.setdefault(x, []).append(y)
    for i, (x, ys) in enumerate(cols.items()):            # from the nose outwards
        y = max(ys)
        for q in ([y, y + 1] if ok(x, y + 1) else [y, y - 1]) if len(cols) > 2 else sorted({v for y_ in ys for v in (y_, y_ - 1)}):
            if ok(x, q):
                img[q, x] = lv[0] if lvl == 3 or 2 * i < len(cols) else lv[1]


def draw_marks(img, B, P):
    C = P["C"]
    inb = lambda x, y: 0 < x < CELL - 1 and 0 < y < CELL - 1
    for mk in MARKS:
        M = P["M"][mk["m"]]
        if C["only"] is not None and mk["m"] not in C["only"]:
            continue
        q = np.floor(project(xform(M, mk["pts"])))
        on = (mk["nn"] @ M[:3, :3].T) @ VIEW > 0.12
        px = []
        for i in range(len(q) - 1):
            if on[i] and on[i + 1]:
                px += [v for v in thin(q[i], q[i + 1]) if v not in px]
        px = [(x, y) for x, y in px if inb(x, y) and B["solid"][y, x] and B["part"][y, x] in mk["parts"]]
        if BIG:                              # a line and a half wide: the groove's lower edge lies in the shade; the eyes two rows high
            ok_ = lambda x, y: inb(x, y) and B["solid"][y, x] and B["part"][y, x] in mk["parts"]
            if mk["kind"] == "eye":
                draw_eye(img, px, ok_, C["eye"])
                continue
            for x, y in px:
                if (x, y + 1) not in px and ok_(x, y + 1) and img[y + 1, x] != C_LINE:
                    img[y + 1, x] = C_G[1]
        if mk["kind"] == "gold":
            for x, y in px:
                img[y, x] = C_G[2]
        elif mk["kind"] == "eye":
            lv = GLOW[C["eye"]]
            for x, y in px:
                img[y, x] = lv[0] if C["eye"] == 3 or (x, y) == px[0] else lv[1]
    if C["only"] is None or "B" in C["only"]:
        M = P["M"]["B"]
        PB = [i for i, p in enumerate(PARTS) if p["m"] == "B"]
        ok = lambda x, y: inb(x, y) and B["solid"][y, x] and B["part"][y, x] in PB
        if (M[:3, :3] @ CORE_N) @ VIEW > 0.0:
            draw_core(img, M, C, ok)
        if (M[:3, :3] @ BACK_N) @ VIEW > 0.0:
            draw_core(img, M, C, ok, BACK_AT, 1.6, 5.6)
JOIN = 0.020               # nearer than this two plates touch: one of them (always the same) gives the line


def shade(B, P):
    """Buffers of one frame -> index image (-1 = transparent)."""
    C = P["C"]
    solid = B["cov"] >= 0.50
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["part"] >= 0
    B["solid"] = solid
    part, reg = np.where(solid, B["part"], -1), np.maximum(B["reg"], 0)
    p_ = np.maximum(part, 0)
    pi = np.where(solid, P_PI[p_], -1)
    light = solid & (reg == RI["light"])
    # ---- the tone: hard steps of the light, one flat tone to a facet
    v = B["nrm"] @ KEY + REG_GRAD[reg] * (B["hb"] - 0.5) + P_BIAS[p_]
    lit = v - SHADE * ((B["shad"] > 0.5) & REG_CAST[reg])
    tone = (lit[..., None] > REG_T[reg]).sum(-1)
    for _ in range(2):                     # specks of one pixel join what is round them
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (5,), dtype=int)
        for dy, dx in N4:
            ok = (shifted(part, dy, dx, -1) == part) & (shifted(reg, dy, dx, -1) == reg) & solid
            stn = shifted(tone, dy, dx, -1)
            same_n += ok & (stn == tone)
            for k in range(5):
                votes[..., k] += ok & (stn == k)
        tone = np.where(solid & (same_n == 0) & (votes.sum(-1) >= 2), votes.argmax(-1), tone)
    # ---- where one plate stands before another; the gold line along every plate's edge
    line, seam, hi, lo, warm = (np.zeros(solid.shape, dtype=bool) for _ in range(5))
    for dy, dx in N4:
        q_, np_, nd, nl = shifted(pi, dy, dx, -1), shifted(part, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0), shifted(light, dy, dx, False)
        d = B["dep"] - nd
        other = solid & (q_ >= 0) & (q_ != pi)
        line |= other & ~nl & ((d > JOIN) | ((np.abs(d) <= JOIN) & (pi < q_)))
        seam |= solid & (q_ == pi) & (np_ != part) & (d > 0.006)
        rim = solid & ((q_ < 0) | (other & (d < -JOIN)))
        if (dy, dx) in ((1, 0), (0, 1)):
            hi |= rim
        else:
            lo |= rim
        warm |= solid & nl
    notl = ~light & (reg != RI["void"])
    line &= ~light
    seam &= notl & ~line
    hi &= notl & ~line
    lo &= notl & ~line & ~hi
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[reg[solid], tone[solid]]
    old = (reg == RI["bronze"]) & solid & (pi != ALLM.index("H")) & (tone <= 1) & (B["who"] > 0.90) & (B["hb"] < 0.34)          # verdigris in the deepest corners
    old &= sum(shifted(old, dy, dx, False).astype(int) for dy, dx in N8) >= 2          # a patch or nothing: no single specks
    if BIG:                                # ... and here a patch is more than two or three pixels in a row
        core_ = old & shifted(old, 1, 0, False) & shifted(old, 0, 1, False) & shifted(old, 1, 1, False)
        core_ &= ~((pi == ALLM.index("B")) & (np.abs(B["side"]) < 5.0 * U))          # (not where the swelling core would cover and bare it)
        old &= core_ | shifted(core_, -1, 0, False) | shifted(core_, 0, -1, False) | shifted(core_, -1, -1, False)
    img[old] = np.where(tone[old] == 1, C_V[1], C_V[0])
    img[seam] = C_SEAM
    if BIG:                                # the lit edges are a pixel and a half: a second one inside the first, half as bright
        in_ = (shifted(hi, 1, 0, False) & (shifted(pi, 1, 0, -1) == pi)) | (shifted(hi, 0, 1, False) & (shifted(pi, 0, 1, -1) == pi))
        in_ &= notl & solid & ~line & ~hi & ~lo & ~seam
        img[in_] = np.where(lit[in_] > 0.10, C_G[2], C_G[1])
    img[hi] = np.where(lit[hi] > 0.10, C_G[3], C_G[2])
    img[lo] = np.where(lit[lo] > 0.45, C_G[2], C_G[1])
    img[line] = C_LINE
    for m, lv in C["rim"].items():         # a plate that has just locked on, or every edge blazing
        me = pi == ALLM.index(m)
        img[hi & me] = L_HEART
        img[lo & me] = L_HEART if lv > 1 else L_BODY
    lvl = {"TN": C["tn"], "TW": C["tw"], "TR": C["ta"], "TL": C["ta"]}
    for r_, lv in lvl.items():             # the light in the gaps: a heart and a body
        me = pi == ALLM.index(r_)
        img[me] = GLOW[lv][1]
        img[me & ~shifted(me, 0, 2 if BIG else 1, False)] = GLOW[lv][0]
        img[warm & notl & (shifted(me, 1, 0, False) | shifted(me, -1, 0, False))] = L_DIM if lv >= 2 else C_SEAM
    draw_marks(img, B, P)
    ringm = ~solid & grow(solid)
    if C["trail"]:
        img = smear(img, P, solid | ringm)
    img[ringm] = C_OUT
    if max(lvl.values()) >= 2:
        img[ringm & grow(light)] = L_LOW
    draw_free(img, P, solid)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img


def smear(img, P, keep):
    """Where the fist has just been: a streak of light from the shoulder to the wrist, thin at its old end."""
    a, b = (project(xform(R4(rot("z", P["view"])), np.array(q, dtype=float) * U)) for q in P["C"]["trail"])
    n = int(np.linalg.norm(b - a) * 3) + 1
    side = np.array([-(b - a)[1], (b - a)[0]]) / max(float(np.linalg.norm(b - a)), 1e-6)
    sm = np.zeros((CELL, CELL), dtype=np.int8)
    for i in range(n + 1):
        t = i / n
        for w in np.arange(-0.4 - 3.0 * t, 0.5 + 3.0 * t, 0.5):
            x, y = (int(math.floor(q)) for q in a + (b - a) * t + side * w)
            if 3 <= x < CELL - 3 and 3 <= y < BOT_ROW and t > 0.25:
                sm[y, x] = max(sm[y, x], 3 if abs(w) < 1.0 and t > 0.5 else 2 if abs(w) < 2.0 else 1)
    sm[keep] = 0
    for k, c in ((1, L_LOW), (2, L_DIM), (3, L_BODY)):
        img[sm == k] = c
    return img


def draw_free(img, P, solid):
    """What hangs in the air with no plate round it: the naked core, the threads that reach out of it."""
    for kind, *a in P["C"]["extra"]:
        M = P["M"]["B"]
        if kind == "core":
            px = {(x, y): r for x, y, r in diamond(M, CORE_AT, 3.7 + 0.7 * a[1], 6.4 + a[1])}
            for x, y in px:
                for dx, dy in N4:
                    if (x + dx, y + dy) not in px and img[y + dy, x + dx] == -1:
                        img[y + dy, x + dx] = C_OUT
            for (x, y), r in px.items():
                img[y, x] = L_HEART if r < (0.50 if a[0] < 3 else 0.8) else L_BODY
        elif kind == "thread":
            p, q = (np.floor(project(xform(M, np.array(v_, dtype=float) * U))) for v_ in a[:2])
            for i, (x, y) in enumerate(thin(p, q)):
                for x_ in (x - 1, x) if BIG else (x,):
                    if not solid[y, x_]:
                        img[y, x_] = L_HEART if i < 2 * GROW else L_BODY if i < 0.7 * abs(q[1] - p[1]) else L_DIM


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def _h3(P, cell, salt):
    I = np.floor(P / cell) + salt
    v = np.sin(I[..., 0] * 127.1 + I[..., 1] * 311.7 + I[..., 2] * 74.7) * 43758.5453
    return v - np.floor(v)


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell. A pixel is the (plate, material) most of its samples fall on."""
    bvh = BVHTree.FromPolygons(W.tolist(), TRIS_LIST, all_triangles=True)
    sh_bvh = BVHTree.FromPolygons(W.tolist(), CAST_TRIS_LIST, all_triangles=True)
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    h, w = (y1 - y0) * K, (x1 - x0) * K
    xs = [((x0 + (i + 0.5) / K) - AX) / S_PX for i in range(w)]
    idx = np.full(h * w, -1, dtype=np.int64)
    dist = np.zeros(h * w)
    rc = bvh.ray_cast
    n = 0
    for j in range(h):
        t = (AY - (y0 + (j + 0.5) / K)) / S_PX
        oy, oz = UPV[1] * t + VIEW[1] * 6.0, UPV[2] * t + VIEW[2] * 6.0
        for i in range(w):
            hit = rc((xs[i], oy, oz), _DIR)
            if hit[0] is not None:
                idx[n] = hit[2]
                dist[n] = hit[3]
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tid = idx[hi]
    tri, pt = TRIS[tid], TPART[tid]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    gn = np.cross(v0, v1)
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    fn_all = np.cross(W[TRIS[:, 1]] - W[TRIS[:, 0]], W[TRIS[:, 2]] - W[TRIS[:, 0]])          # smooth normals, per part
    vn = np.zeros((NV_ALL, 3))
    for k in range(3):
        np.add.at(vn, TRIS[:, k], fn_all)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1, b2 = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    sn = vn[tri[:, 0]] * b0[:, None] + vn[tri[:, 1]] * b1[:, None] + vn[tri[:, 2]] * b2[:, None]
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    sn = np.where(P_SMOOTH[pt][:, None], sn, gn)
    backf = (gn @ VIEW) < 0
    sn[backf] *= -1
    rest = REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None]
    reg = decals(pt, rest, np.where(backf, P_RB[pt], P_RF[pt]))
    hgt = (rest[:, 2] - P_Z0[pt]) / P_ZR[pt]
    so = loc + np.where(backf[:, None], -gn, gn) * 0.008 + KEY * 0.004          # cast shadows of the big plates, towards the key
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    for q, o in enumerate(so.tolist()):
        shadow[q] = src(o, _KEY, 2.5)[0] is not None

    def full(vals, fill, dtype, tail=()):
        a = np.full((h * w,) + tail, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

    Ki = full(pt * NREG + reg, -1, np.int64)
    votes = (Ki[..., :, None] == Ki[..., None, :]).sum(-1) * np.where(Ki >= 0, REG_W[np.maximum(Ki, 0) % NREG], 0.0)
    key = np.take_along_axis(Ki, votes.argmax(-1)[..., None], -1)[..., 0]
    same = (Ki == key[..., None]) & (Ki >= 0)
    ns = np.maximum(same.sum(-1), 1)
    cov = (Ki >= 0).mean(-1)
    mean = lambda v: (full(v, 0.0, np.float64) * same).sum(-1) / ns
    nrm = (full(sn, 0.0, np.float64, (3,)) * same[..., None]).sum(2)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
    rp = np.stack([mean(rest[:, k]) for k in range(3)], -1)

    def put(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    hit_ = key >= 0
    return dict(cov=put(cov, 0.0, np.float64), part=put(np.where(hit_, key // NREG, -1), -1, np.int64), reg=put(np.where(hit_, key % NREG, -1), -1, np.int64),
                nrm=put(nrm, 0.0, np.float64, (3,)), dep=put(np.where(hit_, mean(dist[hi]), 99.0), 99.0, np.float64), shad=put(mean(shadow.astype(float)), 0.0, np.float64),
                side=put(rp[..., 0], 0.0, np.float64), hb=put(mean(hgt), 0.5, np.float64), who=put(_h3(rp, 0.080, (np.maximum(key, 0) // NREG)[..., None]), 0.0, np.float64))


# -------------------------------------------------------------------- render --
cells = {}
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
CORE_N_F = 14


# ---- the entrance (facing s): the core hangs in the air and calls its parts
def assemble(C, f):
    G2, WA, BR, AL_, AR_, HE = ["GR", "GL"], ["W"], ["B"], ["SL", "AL", "NL", "TL"], ["SR", "AR", "NR", "TR"], ["H"]
    have_ = [] + (G2 if f >= 2 else []) + (WA if f >= 4 else []) + (BR if f >= 5 else []) + (AL_ if f >= 7 else []) + (AR_ if f >= 8 else []) + (HE if f >= 10 else [])
    C["only"] = set(have_) | {"TW", "TN"}
    C["free"], C["extra"] = {}, []
    if f < 5:                              # no breastplate yet: the naked core, and what reaches down out of it
        C["extra"].append(("core", 3 if f == 1 else 2, {0: 0.0, 1: 1.2, 2: 0.6, 3: 0.0, 4: 0.6}[f]))
        if f == 1:
            C["extra"] += [("thread", (s_ * 1.0, -7.4, -5.0), (s_ * 3.4, -7.4, -13.0)) for s_ in (-1, 1)]
        elif f in (2, 3):
            C["extra"] += [("thread", (s_ * 1.0, -7.4, -5.0), (s_ * (6.5 if f == 2 else 5.0), -7.4, -23.0 if f == 2 else -17.0)) for s_ in (-1, 1)]
        elif f == 4:
            C["free"]["TW"] = ((0, 0, -15.0), (0, 0, -6.0))
    if f == 5:
        C["core"], C["size"] = 3, 1.0
    if 5 < f < 10:                         # lit up to the neck, where nothing hangs yet
        C["free"]["TN"] = ((0, 0, 3.0), (0, 0, 9.5 + (1.0 if f == 9 else 0.0)))
    lock = {2: G2, 4: WA, 5: BR, 7: ["SL", "AL"], 8: ["SR", "AR"], 10: HE}.get(f, [])
    C["rim"] = {m: 1 for m in lock}
    if f in (2, 4, 5, 10):                 # it drops on with a knock: a pixel too low
        drift(C, [m for m in lock if m not in G2], dz=-1)
    if f == 7:
        drift(C, ("SL", "AL", "NL"), dx=-1)
    if f == 8:
        drift(C, ("SR", "AR", "NR"), dx=1)
    if f == 9:                             # the fists open
        for n_, s_ in (("R", -1), ("L", 1)):
            C["mats"]["N" + n_] = STILL["N" + n_] @ T((s_ * 1.0 * U, 0, -3.0 * U))
    C["eye"] = 0 if f <= 10 else 2
    if f == 12:                            # every plate springs apart, every edge blazing
        drift(C, ("GR",), dx=-3)
        drift(C, ("GL",), dx=3)
        drift(C, ("W",), dz=1)
        drift(C, ("B",), dz=4)
        drift(C, ("H",), dz=7)
        for n_, s_ in (("R", -1), ("L", 1)):
            drift(C, ("S" + n_,), dx=3 * s_, dz=5)
            drift(C, ("A" + n_, "N" + n_), dx=4 * s_, dz=2)
        C["rim"] = {m: 2 for m in PIECES}
        C["eye"] = C["core"] = C["tn"] = C["tw"] = C["ta"] = 3
        C["size"] = 1.2


PART_ROWS = ("core", "GL", "GR", "W", "B", "armL", "armR", "H")
PART_MID = {}


def flying(row, f):
    """One part alone, turning in the air (frame 3: exactly as it hangs): its picture and the pixel of its middle, in the unit's own cell."""
    C = base_pose()
    if row == "core":
        C["only"], C["noro"] = set(), set(RODS)
        C["extra"] = [("core", 2, (1.4, 0.7, -0.7, 0.0)[f])]
        P = pose("fly", f, 0, C)
        img = np.full((CELL, CELL), -1, dtype=np.int64)
        draw_free(img, P, np.zeros((CELL, CELL), dtype=bool))
        return img
    ms = GROUPS[row]
    C["only"], C["eye"], C["core"] = set(ms), 0, 0 if row == "B" else 2
    if f < 3:
        V = np.concatenate([xform(STILL[p["m"]], p["V"]) for p in PARTS if p["m"] in ms and p["m"] not in RODS])
        c = 0.5 * (V.min(0) + V.max(0))
        a = (f + 1) * 90.0                      # a whole turn in four frames
        R = T(c) @ R4(rot("y", (14.0, 0.0, -14.0)[f]) @ rot("x", (0.0, 16.0, 0.0)[f]) @ rot("z", a)) @ T(-c)
        for m in ms:
            if m not in RODS:
                C["mats"][m] = R @ STILL[m]
    P = pose("fly", f, 0, C)
    return shade(cast(P["W"]), P)


PC = 8 * int(round(6 * GROW))             # the cell of a flying part


def parts_strip():
    out = np.full((PC * 8, PC * 4), -1, dtype=np.int64)
    for r, row in enumerate(PART_ROWS):
        ims = [flying(row, f) for f in range(4)]
        for f, im in enumerate(ims):
            ys, xs = np.nonzero(im >= 0)
            mx, my = int(xs.min() + xs.max() + 1) // 2, int(ys.min() + ys.max() + 1) // 2
            if f == 3:
                PART_MID[row] = (mx - int(AX), my - BOT_ROW, int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1)
            big_ = np.full((CELL + 2 * PC, CELL + 2 * PC), -1, dtype=np.int64)
            big_[PC:PC + CELL, PC:PC + CELL] = im
            out[r * PC:r * PC + PC, f * PC:f * PC + PC] = big_[PC // 2 + my:PC // 2 + my + PC, PC // 2 + mx:PC // 2 + mx + PC]
    return out


strip = None
for dname, deg in DIRS:
    seat(deg)
    seat_heap(deg)
    if "--enter" not in ARGV:
        for anim in (["idle"] if QUICK else ANIMS):
            for f in ([0] if QUICK else range(FRAMES)):
                P = pose(anim, f, deg)
                cells[(dname, anim, f)] = shade(cast(P["W"]), P)
    if dname == "s" and ("--enter" in ARGV or not PARTIAL):
        P = pose("idle", 0, deg)
        still = cells.get((dname, "idle", 0), shade(cast(P["W"]), P))
        for f in range(CORE_N_F):
            P = pose("core", f, deg)
            cells[(dname, "core", f)] = shade(cast(P["W"]), P)
        print(f"{TAG} core 13 differed from the still in {int((cells[(dname, 'core', 13)] != still).sum())} px before it was made the still itself")
        cells[(dname, "core", 13)] = still.copy()
        strip = parts_strip()
        for r, (dx, dy, w, h) in PART_MID.items():
            print(f"{TAG} part {r:>5}: middle in the s still at ({dx:+d}, {dy:+d}) from the ground point, {w} x {h} px")
        # the proof that the numbers are right: the parts laid at their middles make the still again
        again = np.full((CELL + 2 * PC, CELL + 2 * PC), -1, dtype=np.int64)
        for r in ("GR", "GL", "W", "B", "core", "armR", "armL", "H"):
            t_ = strip[PART_ROWS.index(r) * PC:PART_ROWS.index(r) * PC + PC, 3 * PC:4 * PC]
            x0, y0 = PC // 2 + int(AX) + PART_MID[r][0], PC // 2 + BOT_ROW + PART_MID[r][1]
            sub = again[y0:y0 + PC, x0:x0 + PC]
            sub[t_ >= 0] = t_[t_ >= 0]
        again = again[PC:PC + CELL, PC:PC + CELL]
        print(f"{TAG} the eight parts laid at their middles differ from the s still in {int((again != still).sum())} px of {int((still >= 0).sum())} (the spine, the lit eyes and the glow are not in the parts)")
        LAID = np.concatenate([still, again, np.where(again != still, C_G[3], -1)], 1)
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)

raw = {}
for dname, _ in DIRS:            # the frames that ARE the still: pixel for pixel (and how many pixels differed before)
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
        if (dname, anim, f) in cells:
            raw[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
    if (dname, "death", 6) in cells and (dname, "death", 7) in cells:
        raw[(dname, "death", 7)] = int((cells[(dname, "death", 7)] != cells[(dname, "death", 6)]).sum())
        cells[(dname, "death", 7)] = cells[(dname, "death", 6)].copy()

# ------------------------------------------------------------------- reports --
if cells:
    used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
    print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
    if raw:
        print(f"{TAG} pixels that differed from the still before they were made the still itself: most {max(raw.values())}")
for d_, _ in DIRS:
    if (d_, "idle", 0) in cells:
        ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
        print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = int(min(xs.min(), ys.min(), im.shape[0] - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > im.shape[0] - 8 + (4 if anim in ("attack", "core") else 0) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {im.shape[0] - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
if "--margins" in ARGV:
    for dname, anim in sorted({k[:2] for k in cells}):
        ms = []
        for f in sorted(k[2] for k in cells if k[:2] == (dname, anim)):
            ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
            ms.append(f"{f}:L{xs.min()} T{ys.min()} R{cells[(dname, anim, f)].shape[0] - 1 - xs.max()} B{ys.max()}")
        print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))
# ---------------------------------------------------------------- image i/o ---
def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)


def save_rgba(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg), np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


# -------------------------------------------------------------------- output --
have = lambda *k: k in cells
cellimg = lambda key, bg: flat(to_rgba(cells[key]), bg)


def rows_of(tiles, n):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % n)
    return np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)


for dname, _ in DIRS:
    if have(dname, "idle", 0):
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        if all(have(dname, a, f) for f in range(FRAMES)):
            save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if have(dname, "death", 7):
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", 7)]))
for a in ANIMS:            # every clip: a row per direction, 3x in two sheets, and at the size the game shows it
    ds = [d for d in COMPASS if have(d, a, 7)]
    if ds and not QUICK:
        rows = [np.concatenate([cellimg((d, a, f), FLOORS[(i % 2)]) for f in range(FRAMES)], 1) for i, d in enumerate(ds)]
        save_rgba(os.path.join(VIEWS, f"{a}_1x.png"), np.concatenate(rows, 0))
        for nm, sl in (("a", rows[:4]), ("b", rows[4:])):
            if sl:
                save_rgba(os.path.join(VIEWS, f"{a}_{nm}.png"), big(np.concatenate(sl, 0), 3))
if any(have(d, "idle", 0) for d in COMPASS):
    ds = [d for d in COMPASS if have(d, "idle", 0)]
    save_rgba(os.path.join(OUT, "eight.png" if len(ds) == 8 else os.path.join("_views", "some.png")), big(rows_of([cellimg((d, "idle", 0), FLOORS[0]) for d in ds], 4), 4))
    if len(ds) == 8:
        save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in ds], 8) for bg in FLOORS], 0), 2))
        save_rgba(os.path.join(VIEWS, "floors_1x.png"), np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in ds], 8) for bg in FLOORS], 0))
        if have("n", "death", 7):
            save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", 7), bg) for d in ds], 4) for bg in (FLOORS[0], FLOORS[2])], 0), 3))
if ("s", "core", 13) in cells:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_core.png"), np.concatenate([to_rgba(cells[("s", "core", f)]) for f in range(CORE_N_F)], 1))
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_parts.png"), to_rgba(strip))
    save_rgba(os.path.join(OUT, "core_contact_3x.png"), big(rows_of([cellimg(("s", "core", f), FLOORS[(f // 7) % 2]) for f in range(CORE_N_F)], 7), 3))
    save_rgba(os.path.join(VIEWS, "parts_laid.png"), big(flat(to_rgba(LAID), FLOORS[0]), 5))
    save_rgba(os.path.join(OUT, "parts_contact_3x.png"), big(rows_of([flat(to_rgba(strip[r * PC:r * PC + PC, f * PC:f * PC + PC]), FLOORS[(r + f) % 2]) for r in range(8) for f in range(4)], 8), 3))
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs")), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=" + FLOORS[0], "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=300)
    print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
print(f"{TAG} done in {time.time() - T0:.0f}s -> {OUT}")
