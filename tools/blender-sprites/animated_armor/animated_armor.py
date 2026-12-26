"""Animated Armor -- The Deep Forge's haunted guard: a full suit of dark plate with NOBODY in it.

Started as a copy of ../knight2/knight.py (proved first to redraw the approved Knight byte for byte: proof/). The camera,
the light, the ray caster, the outline and the export steps are that builder's; the body, the palette, the poses, the marks,
the death and the entrance strip are new. Nothing here writes outside this folder.

  blender -b --factory-startup -P tools/blender-sprites/animated_armor/animated_armor.py --
    [--quick | --dirs se,ne | --anims attack | --scrap | --ss 3 | --no-gif | --margins | --out DIR]

WHO IT IS
  A dead dwarf-lord's guard, human height. A closed bucket helm with an iron comb hovers two pixels over an empty neck ring;
  a cold blue light stands in its eye slit. Ridged pauldrons, a keeled, dented breastplate split down the middle by a blue seam, a
  skirt of torn plates, flared greaves, heavy boots. Every shell is open and black inside; in the joints there is no
  body, only black and a thread of the blue. A long chipped sword in the RIGHT hand; the left hand hangs open.

HOW IT DOES NOT FLICKER
  In the idle, and above the hips in the walk, every plate is the still's own plate moved by WHOLE pixels: it cannot change.
  The slit, the seam, the threads, rivets, dents and scratches are laid out once per view, from the still, and carried by
  the plate they are on by whole pixels; they are laid out again only when that plate has really turned (the blow, the fall).
  Which of them a view shows is decided once, from the still.

THE SWORD is held out before its right side, the same way in six views; facing e and w it points further forward (CARRY), or it would lie flat on
its own arm. Only the blow plane is chosen per view (CUT, as the approved Knight): the blade ends level AND is drawn level; facing s and n it goes straight.

Model axes: X = side (+X is ITS LEFT), -Y = front, Z = up.
"""

import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
UNIT = "animated_armor"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL, AX, BOT_ROW = 80, 40.0, 72     # foot anchor (cell / 2, cell - 8)
FRAMES = 8
HEIGHT = 49                          # px, facing south, feet to the top of the helm (its comb stands above that)
K = int(arg("--ss", 4))              # rays per pixel, each way
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims")) or "--scrap" in ARGV
FLOORS = ("303040", "202020", "503020", "706040")     # the forge's floors

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.60, -0.35, 0.72]); KEY /= np.linalg.norm(KEY)   # key: upper left, in front (the roster's)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))



# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: colour #52525b (dark steel); the brief: worn, almost
# white edges, a cold blue light.
OUTLINE, LINE, VOID = "0b0c11", "17181f", "0e0f15"
RAMPS = {  # five tones, dark to light
    "steel":  ("3a3b46", "52525b", "747986", "9aa1ae", "d3d8e0"),
    "iron":   ("2a2b34", "3a3b46", "52525b", "747986", "9aa1ae"),       # the belt, the guard, the comb: a step darker
    "blade":  ("747986", "747986", "9aa1ae", "d3d8e0", "d3d8e0"),       # its two bevels: one always lighter than the other
    "grip":   ("241c20", "3b2c30", "3b2c30", "3b2c30", "3b2c30"),
    "rag":    ("3a1216", "6b1f26", "6b1f26", "8f3036", "8f3036"),
    "void":   (VOID,) * 5,
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_LINE, C_SEAM, C_VOID = ci(OUTLINE), ci(LINE), ci("2a2b34"), ci(VOID)
C_S = [ci(c) for c in RAMPS["steel"]]
# the blue by its level: 0 out, 1 waking, 2 as it stands, 3 blazing. (heart, body, dim)
GLOW = [tuple(ci(c) for c in row) for row in ((VOID, VOID, VOID), ("3b8fbd", "24577a", "1a3547"), ("e0f6ff", "7dd3fc", "24577a"), ("e0f6ff", "e0f6ff", "3b8fbd"))]
C_HALO = ci("3b8fbd")

# (name, ramp, weight in the vote for a pixel, N.L where one tone becomes the next, how much height in its own part adds, worn edges, takes cast shadows)
REGIONS = [
    ("steel",  "steel",  1.0, (0.10, 0.55, 0.84, 1.06), 0.34, True,  True),
    ("lip",    "steel",  1.4, (-0.50, 0.05, 0.42, 0.95), 0.0, True,  True),          # the turned edge of a plate: it catches the light
    ("iron",   "iron",   1.1, (0.00, 0.34, 0.66, 0.93), 0.20, True,  True),
    ("blade",  "blade",  1.5, (-9.0, -0.30, 0.12, 0.90), 0.0, False, False),
    ("grip",   "grip",   1.2, (0.10, 9.0, 9.0, 9.0), 0.0, False, False),
    ("rag",    "rag",    1.4, (0.00, 0.20, 0.52, 9.0), 0.30, False, True),
    ("void",   "void",   0.9, (9.0, 9.0, 9.0, 9.0), 0.0, False, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T = np.array([r[3] for r in REGIONS])
REG_GRAD = np.array([r[4] for r in REGIONS])
REG_WORN = np.array([r[5] for r in REGIONS])
REG_CAST = np.array([r[6] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
SHADE = 0.42               # how much darker a cast shadow makes the light on a plate

# ----------------------------------------------------------------- geometry ---
def _pw(v, n):
    return math.copysign(abs(v) ** n, v)


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def ring(z, rx, ry, cx=0.0, cy=0.0, n=2.0, seg=24):
    e = 2.0 / n
    return [(cx + rx * _pw(math.cos(2 * math.pi * i / seg), e), cy + ry * _pw(math.sin(2 * math.pi * i / seg), e), z)
            for i in range(seg)]


def loft(rings, caps=(True, True)):
    seg = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    for end, r in ((0, rings[0]), (1, rings[-1])):
        if not caps[end]:
            continue
        c = len(verts)
        verts.append(tuple(sum(p[k] for p in r) / seg for k in range(3)))
        base = 0 if end == 0 else (len(rings) - 1) * seg
        for i in range(seg):
            a, b = base + i, base + (i + 1) % seg
            faces.append((c, b, a) if end == 0 else (c, a, b))
    return verts, faces


def catmull(rows, sub):
    if sub <= 1:
        return [tuple(r) for r in rows]
    out, n = [], len(rows)
    for i in range(n - 1):
        p0, p1, p2, p3 = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (-a + 3 * b - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(rows[-1]))
    return out


def tube(secs, seg=24, sub=3, caps=(True, True)):
    """Loft along Z through sections (z, rx, ry[, cx, cy[, n]])."""
    rows = [tuple(s) + (0.0, 0.0, 2.0)[len(s) - 3:] for s in secs]
    rows = catmull(rows, sub)
    return loft([ring(z, max(rx, 5e-4), max(ry, 5e-4), cx, cy, n, seg) for z, rx, ry, cx, cy, n in rows], caps)


def superellipsoid(sx, sy, sz, n1=1.0, n2=1.0, U=20, V=10, c=(0, 0, 0)):
    verts, faces = [], []
    for j in range(1, V):
        v = -math.pi / 2 + math.pi * j / V
        cv, sv = _pw(math.cos(v), n1), _pw(math.sin(v), n1)
        for i in range(U):
            u = 2 * math.pi * i / U
            verts.append((c[0] + 0.5 * sx * cv * _pw(math.cos(u), n2), c[1] + 0.5 * sy * cv * _pw(math.sin(u), n2),
                          c[2] + 0.5 * sz * sv))
    bot, top = len(verts), len(verts) + 1
    verts += [(c[0], c[1], c[2] - 0.5 * sz), (c[0], c[1], c[2] + 0.5 * sz)]
    for j in range(V - 2):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            faces.append((a, b, b + U, a + U))
    last = (V - 2) * U
    for i in range(U):
        faces.append((bot, (i + 1) % U, i))
        faces.append((top, last + i, last + (i + 1) % U))
    return verts, faces


def band(fn, nu, nv):
    """Closed-in-u surface fn(u, v) -> point; open at v = 0 and v = 1."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    return verts, faces


def sweep(path, radius, seg=8, up=(0, 0, 1), flat=1.0):
    path = [np.array(p, dtype=float) for p in path]
    rings, n = [], len(path)
    for i, p in enumerate(path):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, np.array(up, dtype=float))
        side = side / np.linalg.norm(side) if np.linalg.norm(side) > 1e-6 else np.array([1.0, 0, 0])
        nrm = np.cross(side, t)
        r = radius(i / (n - 1)) if callable(radius) else radius
        rings.append([tuple(p + side * (r * flat * math.cos(2 * math.pi * k / seg)) + nrm * (r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    return loft(rings)


def moved(geo, x=0.0, y=0.0, z=0.0, M=None):
    V = np.array(geo[0], dtype=float)
    if M is not None:
        V = V @ np.array(M).T
    return (V + np.array([x, y, z])).tolist(), geo[1]


def merge(*geos):
    V, F = [], []
    for g in geos:
        off = len(V)
        V += [tuple(v) for v in g[0]]
        F += [tuple(i + off for i in f) for f in g[1]]
    return V, F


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


def grid(fn, nu, nv):
    """Open sheet fn(u, v) -> point."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    return verts, faces


def plate(poly, thick, centre):
    """A flat plate in the YZ plane from an outline (y, z) that is star-shaped about `centre`."""
    n = len(poly)
    V = ([(thick / 2, y, z) for y, z in poly] + [(-thick / 2, y, z) for y, z in poly]
         + [(thick / 2,) + tuple(centre), (-thick / 2,) + tuple(centre)])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * n, i, j), (2 * n + 1, j + n, i + n), (i, i + n, j + n, j)]
    return V, F




def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]


def keeled(z, rx, ry, cy=0.0, n=2.3, keel=0.0, seg=36, cx=0.0):
    """A ring whose front is drawn out to a keel: two planes that meet on the middle line."""
    out = []
    for x, y, z_ in ring(z, rx, ry, cx, cy, n, seg):
        if y < cy:
            y -= keel * max(0.0, 1.0 - abs(x - cx) / rx) * min(1.0, (cy - y) / (0.5 * ry))
        out.append((x, y, z_))
    return out


def shell(secs, seg=36, sub=2, caps=(False, False), n=2.3):
    """An open shell along Z through sections (z, rx, ry, cy, keel)."""
    rows = catmull([tuple(s) + (0.0, 0.0)[len(s) - 3:] for s in secs], sub)
    return loft([keeled(z, max(rx, 5e-4), max(ry, 5e-4), cy, n, keel, seg) for z, rx, ry, cy, keel in rows], caps)


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V local (N,3), F tris, rf, rb (region front / back face), m (its matrix), blk, smooth, caster, bias)


def part(name, m, geo, front, back=None, smooth=True, caster=True, center=None, blk=None, bias=0.0, at=None, turn=None):
    """blk: parts of one blk have a soft seam between them, others a black line. center: what 'outwards' is away from."""
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        tris += [f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    F = np.array(tris, dtype=np.int64)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    c = np.array([center(p) for p in fc]) if callable(center) else V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    if turn is not None:
        V = V @ np.asarray(turn).T
    if at is not None:
        V = V + np.array(at, dtype=float)
    PARTS.append(dict(name=name, V=V, F=F, rf=RI[front], rb=RI[front if back is None else back], m=m, blk=blk or name, smooth=smooth, caster=caster, bias=bias,
                      up=(np.eye(3) if turn is None else np.asarray(turn))[:, 2], at=np.zeros(3) if at is None else np.array(at, dtype=float), lip=-9.0))
    return PARTS[-1]


def axis_c(p):
    return (0.0, 0.0, p[2])


# --- proportions (one unit is 41 px at this size)
Z_HIP, Z_WAIST = 0.480, 0.545
HUNCH = 2.0
NECK = np.array([0.0, -0.010, 0.925])       # the middle of the helm's lower edge: it hovers here
SHO = np.array([0.222, 0.000, 0.765])       # its left shoulder (+X); the right one is mirrored
HIP = np.array([0.112, 0.000, Z_HIP])
UA, FA, FIST = 0.165, 0.150, 0.045          # upper arm, forearm to the wrist, wrist to the middle of the fist
TH, SH = 0.190, 0.210
ANKLE = np.array([0.0, 0.030, 0.095])

# ---- the helm (origin: the middle of its lower edge): a closed bucket, keeled in front, a heavier skull lapping over the face plate
SLIT_Z = 0.128
part("face", "H", shell([(0.000, 0.132, 0.136, 0.0, 0.034), (0.030, 0.137, 0.141, 0.0, 0.038), (0.100, 0.136, 0.140, 0.0, 0.034), (0.165, 0.132, 0.136, 0.0, 0.026)], sub=2),
     "steel", "void", center=axis_c, blk="helm")
part("skull", "H", shell([(0.146, 0.143, 0.147, 0.0, 0.034), (0.170, 0.143, 0.147, 0.0, 0.032), (0.215, 0.134, 0.138, 0.0, 0.022), (0.238, 0.114, 0.118, 0.0, 0.010),
                          (0.250, 0.062, 0.066), (0.252, 0.006, 0.006)], sub=2, caps=(False, True)), "steel", "void", center=(0, 0, 0.10), blk="helm")
_COMB = [(-0.150, 0.196), (-0.140, 0.262), (-0.092, 0.306), (-0.050, 0.324), (-0.036, 0.290), (-0.016, 0.288), (0.004, 0.326), (0.050, 0.310), (0.066, 0.270),
         (0.084, 0.268), (0.104, 0.282), (0.142, 0.232), (0.150, 0.186), (0.0, 0.215)]
part("comb", "H", plate(_COMB, 0.034, (0.0, 0.255)), "iron", smooth=False, caster=False, blk="helm", bias=0.12)

# ---- the breastplate and backplate, one barrel, keeled in front; an empty ring round the neck
CHEST = [(0.590, 0.140, 0.112, 0.004, 0.018), (0.625, 0.152, 0.124, 0.000, 0.026), (0.695, 0.190, 0.150, -0.012, 0.040), (0.755, 0.196, 0.146, -0.006, 0.030),
         (0.800, 0.158, 0.124, 0.002, 0.012), (0.820, 0.112, 0.104, 0.004, 0.0)]
part("chest", "B", shell(CHEST, seg=40, sub=3), "steel", "void", center=axis_c)
part("gorget", "B", shell([(0.805, 0.122, 0.112, 0.002, 0.012), (0.828, 0.106, 0.100, 0.0, 0.010), (0.850, 0.112, 0.106, -0.002, 0.014)], seg=28, sub=2), "lip", "void", center=axis_c, blk="chest")
part("v_neck", "B", superellipsoid(0.170, 0.160, 0.020, c=(0, 0, 0.812), U=16, V=6), "void", caster=False)

# ---- pauldrons: three lames, each lapping over the next (origin: the shoulder joint)
for _n, _s in (("r", -1.0), ("l", 1.0)):
    for _i, (_w, _d, _h, _x, _z) in enumerate(((0.170, 0.196, 0.100, 0.026, 0.066), (0.202, 0.222, 0.100, 0.044, 0.018), (0.220, 0.236, 0.100, 0.060, -0.034))):
        _g = superellipsoid(_w, _d, _h * 2.0, 0.85, 0.85, U=20, V=12)
        _g = ([v for v in _g[0]], [f for f in _g[1] if sum(_g[0][i][2] for i in f) / len(f) > -0.012 * _h / 0.1])          # the upper half: an open cap
        part(f"pl{_i}_{_n}", "S" + _n.upper(), _g, "steel", "void", center=(0, 0, -0.05), blk="pl_" + _n, at=(_s * _x, 0.0, _z - _h * 0.45), turn=rot("y", _s * (8 + 9 * _i)), bias=0.06 - 0.04 * _i)["lip"] = 0.022

# ---- arms (built hanging down -Z from the joint): a sleeve of plate, nothing at the elbow, a flared vambrace, a gauntlet
_ua = tube([(0.000, 0.048, 0.050), (-0.060, 0.052, 0.054), (-0.108, 0.050, 0.052)], seg=16, caps=(False, False))
_fa = tube([(-0.026, 0.074, 0.076), (-0.050, 0.068, 0.070), (-0.100, 0.056, 0.058), (-0.158, 0.050, 0.052)], seg=16, caps=(False, False))
for _n, _s in (("r", -1.0), ("l", 1.0)):
    part(f"ua_{_n}", f"ua_{_n}", _ua, "steel", "void", center=axis_c, caster=False, bias=-0.10)
    part(f"vu_{_n}", f"V:ua_{_n}", tube([(-0.090, 0.034, 0.034), (-UA - 0.010, 0.032, 0.032)], seg=10, sub=1), "void", caster=False)
    part(f"vf_{_n}", f"V:fa_{_n}", tube([(0.010, 0.032, 0.032), (-0.050, 0.034, 0.034)], seg=10, sub=1), "void", caster=False)
    part(f"fa_{_n}", f"fa_{_n}", _fa, "steel", "void", center=axis_c, caster=False)
part("fist_r", "hd_r", superellipsoid(0.112, 0.120, 0.108, 0.6, 0.6, U=12, V=8, c=(0.0, 0.0, -FA - FIST)), "steel", caster=False, blk="hd_r", bias=0.10)
part("palm_l", "hd_l", superellipsoid(0.070, 0.108, 0.092, 0.6, 0.6, U=10, V=8, c=(0.0, 0.0, -FA - 0.044)), "steel", caster=False, blk="hd_l", bias=0.06)
for _k, (_y, _t) in enumerate(((-0.040, -20.0), (0.000, 0.0), (0.040, 18.0))):                      # three plated fingers, spread
    part(f"fing{_k}_l", "hd_l", superellipsoid(0.040, 0.034, 0.086, 0.6, 0.6, U=8, V=6, c=(0.0, 0.0, -0.040)), "steel", caster=False, blk="hd_l", at=(0.006, _y, -FA - 0.072), turn=rot("x", -_t) @ rot("y", 8.0), bias=0.05)
part("thumb_l", "hd_l", superellipsoid(0.036, 0.040, 0.070, 0.6, 0.6, U=8, V=6, c=(0.0, 0.0, -0.030)), "steel", caster=False, blk="hd_l", at=(-0.020, -0.052, -FA - 0.030), turn=rot("x", -42.0), bias=0.05)

# ---- the skirt: a belt, and torn plates hung from it, each with its own ragged foot
def skirt_r(z):
    t = min(max((0.530 - z) / 0.20, 0.0), 1.1)
    return 0.146 + 0.062 * t ** 0.8, 0.120 + 0.062 * t ** 0.8


def tasset(a0, a1, foot, top=0.530):
    """A plate of the skirt from angle a0 to a1 (0 = front, + to its left); foot: its lower edge, heights from a0 to a1."""
    nu, nv = 3 * (len(foot) - 1), 6

    def fn(u, v):
        a = math.radians(a0 + (a1 - a0) * u)
        z = top - (top - float(np.interp(u * (len(foot) - 1), range(len(foot)), foot))) * v
        rx, ry = skirt_r(z)
        return rx * math.sin(a), -ry * math.cos(a), z
    return grid(fn, nu, nv)


for _nm, _a0, _a1, _ft in (("t_fr", -66, -5, (0.378, 0.318, 0.312, 0.300, 0.372)), ("t_fl", 5, 62, (0.336, 0.350, 0.424, 0.410, 0.398)),
                           ("t_sl", 68, 116, (0.378, 0.330, 0.324, 0.390)), ("t_bl", 122, 177, (0.402, 0.330, 0.316, 0.310)),
                           ("t_br", 183, 238, (0.318, 0.330, 0.412, 0.404)), ("t_sr", 244, 288, (0.396, 0.344, 0.318, 0.366))):
    part(_nm, "P", tasset(_a0, _a1, _ft), "steel", "void", center=axis_c, bias=-0.04)
part("belt", "P", band(lambda u, v: ((0.150 + 0.010 * math.sin(math.pi * v)) * math.sin(2 * math.pi * u), -(0.124 + 0.010 * math.sin(math.pi * v)) * math.cos(2 * math.pi * u), 0.505 + 0.040 * v), 32, 3),
     "iron", "void", center=axis_c)
part("v_waist", "V:P", tube([(0.500, 0.118, 0.096), (0.610, 0.112, 0.090)], seg=16, sub=1), "void", caster=False)
part("v_hips", "V:P", superellipsoid(0.250, 0.200, 0.110, c=(0, 0, 0.470)), "void", caster=False)
# two strips of a dark red sash, tied off at the belt
def rag(a, w, z1, out=0.016, lean=0.0):
    def fn(u, v):
        z = 0.530 - (0.530 - z1) * v
        rx, ry = skirt_r(z)
        s_, c_ = math.sin(math.radians(a)), math.cos(math.radians(a))
        t = (2 * u - 1) * w / 2 + lean * v
        return (rx + out) * s_ + c_ * t, -(ry + out) * c_ + s_ * t, z - 0.018 * (u if v > 0.99 else 0)
    return grid(fn, 3, 8)


part("rag_f", "P", rag(34.0, 0.054, 0.300, lean=0.008), "rag", center=axis_c, caster=False)
part("rag_b", "P", rag(208.0, 0.054, 0.285, lean=-0.006), "rag", center=axis_c, caster=False)

# ---- legs: a cuisse, nothing at the knee, a keeled greave that flares at both ends, a heavy boot
_th = tube([(0.000, 0.066, 0.072), (-0.080, 0.064, 0.070), (-0.128, 0.060, 0.066)], seg=16, caps=(False, False))
_sh = shell([(-0.205, 0.060, 0.064, 0.0, 0.006), (-0.170, 0.054, 0.058, 0.0, 0.014), (-0.100, 0.062, 0.068, 0.0, 0.020), (-0.050, 0.070, 0.076, 0.0, 0.026), (-0.016, 0.068, 0.074, 0.0, 0.034)], seg=20, sub=2)
for _n in ("r", "l"):
    part(f"th_{_n}", f"th_{_n}", _th, "steel", "void", center=axis_c, caster=False, bias=-0.12)
    part(f"vt_{_n}", f"V:th_{_n}", tube([(-0.110, 0.040, 0.044), (-TH - 0.010, 0.038, 0.042)], seg=10, sub=1), "void", caster=False)
    part(f"vs_{_n}", f"V:sh_{_n}", tube([(0.010, 0.038, 0.042), (-0.060, 0.042, 0.046)], seg=10, sub=1), "void", caster=False)
    part(f"sh_{_n}", f"sh_{_n}", _sh, "steel", "void", center=axis_c, caster=False)
    part(f"boot_{_n}", f"ft_{_n}", superellipsoid(0.142, 0.236, 0.104, 0.62, 0.75, U=16, V=8, c=(0.0, -0.030, 0.050)), "steel", caster=False, blk=f"ft_{_n}", bias=-0.04)
    part(f"toe_{_n}", f"ft_{_n}", superellipsoid(0.150, 0.116, 0.092, 0.60, 0.75, U=14, V=8, c=(0.0, -0.104, 0.044)), "steel", caster=False, blk=f"ft_{_n}", bias=0.02)
    part(f"ank_{_n}", f"ft_{_n}", tube([(0.070, 0.066, 0.074, 0, 0.026), (0.098, 0.064, 0.070, 0, 0.026), (0.116, 0.070, 0.076, 0, 0.024)], seg=16, sub=1, caps=(False, False)), "steel", "void",
         center=lambda p: (0, 0.026, p[2]), caster=False, blk=f"ft_{_n}")

# ---- the sword (origin: the grip, +Z up the blade, the edges towards -Y and +Y): long, straight, chipped
BL0, BL1, BLW = 0.074, float(arg("--blade", 0.650)), 0.042
_CH = [(0.00, 1.0, 1.0), (0.17, 1.0, 1.0), (0.19, 0.58, 1.0), (0.225, 1.0, 1.0), (0.42, 1.0, 1.0), (0.435, 1.0, 0.52), (0.48, 1.0, 1.0), (0.575, 1.0, 1.0), (0.60, 0.50, 1.0), (0.645, 0.95, 1.0),
       (0.76, 0.94, 0.94), (0.88, 0.62, 0.62), (1.0, 0.03, 0.03)]


def blade_geo(k, thick, z1):
    V, F = [], []
    for t, a, b in _CH:
        z = BL0 + (z1 - BL0) * t
        V += [(0.0, -BLW * a * k, z), (thick / 2, 0.0, z), (0.0, BLW * b * k, z), (-thick / 2, 0.0, z)]
    for i in range(len(_CH) - 1):
        for j in range(4):
            a, b = 4 * i + j, 4 * i + (j + 1) % 4
            F.append((a, b, b + 4, a + 4))
    return V, F


part("blade", "sword", blade_geo(1.0, 0.044, BL1), "blade", smooth=False, caster=False, center=lambda p: (0, 0, p[2]), blk="sword")
part("guard", "sword", superellipsoid(0.046, 0.210, 0.040, 0.4, 0.4, U=10, V=6, c=(0.0, 0.0, 0.060)), "iron", caster=False, blk="sword", bias=0.14)
part("grip", "sword", tube([(-0.060, 0.017, 0.019), (0.050, 0.017, 0.019)], seg=8, sub=1), "grip", caster=False, blk="sword")
part("pommel", "sword", superellipsoid(0.056, 0.056, 0.052, U=8, V=6, c=(0.0, 0.0, -0.078)), "iron", caster=False, blk="sword", bias=0.14)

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
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
P_PIECE = [p["m"].replace("V:", "") for p in PARTS]
# the loose pieces: what falls, and what is thrown in as scrap, in one lump
GROUPS = {"H": ["H"], "B": ["B"], "SR": ["SR"], "SL": ["SL"], "AR": ["ua_r", "fa_r", "hd_r"], "AL": ["ua_l", "fa_l", "hd_l"], "P": ["P"],
          "LR": ["th_r", "sh_r", "ft_r"], "LL": ["th_l", "sh_l", "ft_l"], "sword": ["sword"]}


def decals(pidx, rest, reg):
    """The turned edges of plates, painted in the plates' own space."""
    reg = reg.copy()
    z = rest[:, 2]
    names = np.array([p["name"] for p in PARTS])[pidx]
    st = reg == RI["steel"]
    reg[st & (names == "face") & (z < 0.022)] = RI["lip"]
    reg[st & (names == "skull") & (z < 0.166)] = RI["lip"]
    reg[st & (names == "chest") & (z < 0.612)] = RI["lip"]
    for n_ in ("r", "l"):
        reg[st & (names == f"fa_{n_}") & (z > -0.046)] = RI["lip"]
        for i_ in (0, 1, 2):
            p_ = PARTS[PN[f"pl{i_}_{n_}"]]
            reg[st & (pidx == PN[f"pl{i_}_{n_}"]) & (((rest - p_["at"]) @ p_["up"]) < p_["lip"])] = RI["lip"]
        reg[st & (names == f"sh_{n_}") & (z > -0.036)] = RI["lip"]
        reg[st & (names == f"boot_{n_}") & (z < 0.020)] = RI["iron"]
    return reg

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 41.0, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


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


def ik2(S, Tg, l1, l2, pole):
    """Two-bone reach from S to Tg -> (middle joint, end actually reached, where the joint points)."""
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc, p


def limb_m(S, E, ref):
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


TINY = np.diag([1e-3, 1e-3, 1e-3, 1.0])
MX = np.array([-1.0, 1.0, 1.0])

# ---- how it stands: the sword held up and out before its right side, clear of the body from every side; the left hand hangs open.
# held out to its side; seen square from the side that would put the blade flat on its own arm (or straight up behind the helm), so there it points forward
CARRY = {None: (-0.370, -0.050, 0.490, -0.58, 0.00, 0.82), 90: (-0.345, -0.080, 0.505, -0.27, -0.32, 0.91), 270: (-0.345, -0.100, 0.490, -0.16, -0.50, 0.85)}
_c = CARRY[None]


def set_carry(deg):
    global G0, A0
    c = CARRY.get(deg, CARRY[None])
    G0, A0 = np.array(c[:3]), unitv(c[3:])
G0, A0 = np.array(_c[:3]), unitv(_c[3:])                              # the grip; the way the blade points (body space)
E0 = np.array([0.25, -1.0, 0.0])                                       # the leading edge: forward
HL0 = np.array([0.330, -0.045, 0.425])                                 # the open left hand
FEET0 = ((0.128, -0.040, 0.0, 13.0, 0.0), (-0.128, 0.015, 0.0, -15.0, 0.0))      # left (+X), right: x, y, z, toe-out, pitch
UPPER = ("B", "H", "SR", "SL", "ua_r", "fa_r", "hd_r", "ua_l", "fa_l", "hd_l", "sword")


def base_pose():
    return dict(b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,          # the skirt (and all above it)
                yaw=0.0, pitch=0.0, roll=0.0, h_yaw=0.0, h_pitch=0.0, h_roll=float(arg("--tilt", 4.0)), h_up=0.0,      # the chest about the waist; the helm on top of it
                G=G0.copy(), A=A0.copy(), E=E0.copy(), hl=HL0.copy(), hl_w=None, swing=0.0, pole_r=(-0.7, 0.45, -0.55), pole_l=(0.55, 0.85, -0.10), straight=0,
                feet=FEET0, off={}, glow=2, fall=0.0, trail=0, flash=0, upright=None, still_upper=False)


def spread(off, names, ox, oy):
    for n_ in names:
        a = off.get(n_, (0, 0))
        off[n_] = (a[0] + ox, a[1] + oy)


ARM_R, ARM_L = ("SR", "ua_r", "fa_r", "hd_r", "sword"), ("SL", "ua_l", "fa_l", "hd_l")

# ---- the walk: a doll's march. The left foot lands on frame 0, the right on 4; nearly straight legs, everything above the hips moves by whole pixels
DUTY, STRIDE = 0.625, 0.230
WALK_Y0 = -0.010
W_BOB = [-1, -1, 0, 0, -1, -1, 0, 0]
W_SIDE = [0, 1, 1, 0, 0, -1, -1, 0]                  # it rocks over the foot it stands on (px, to its left)
W_SWING = [22.0, 16.0, 0.0, -16.0, -22.0, -16.0, 0.0, 16.0]      # the left arm, stiff from the shoulder (against the left leg)


def foot_path(p, x, toe):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and set down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), 0.075 * math.sin(math.pi * t) ** 0.8, toe, 10.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- the attack: a heavy cut from over the right shoulder, the feet planted. Written with the sword on +x (mirrored below).
# (drop px, shift along the heading, chest pitch, whole twist, roll, helm yaw, helm pitch)
CUT_BODY = {
    1: (-1, -0.006, -2.0, 12.0, 2.0, -6.0, 0.0),
    2: (0, -0.022, -10.0, 26.0, 4.0, -14.0, 4.0),
    3: (-3, 0.030, 17.0, -16.0, -4.0, 7.0, -6.0),
    4: (-4, 0.034, 20.0, -18.0, -4.0, 9.0, -11.0),
    5: (-3, 0.026, 16.0, -15.0, -3.0, 6.0, -7.0),
    6: (-1, 0.006, 5.0, 3.0, 0.0, 0.0, 0.0),
}
CUT_BODY[2.5] = tuple(0.5 * (a_ + b_) for a_, b_ in zip(CUT_BODY[2], CUT_BODY[3]))
HIP_TWIST = 0.35
# the sword hand from its shoulder: (reach along the heading, (x, y, z) besides), and the blade's angle from straight up, + towards the heading
CUT_ARM = {
    1: (0.00, (0.035, -0.10, 0.010), -38.0),
    2: (0.00, (0.055, -0.01, 0.215), -46.0),
    2.5: (0.05, (0.03, -0.08, 0.250), 38.0),
    3: (0.15, (0.00, -0.02, -0.215), 91.5),
    4: (0.13, (0.00, -0.02, -0.195), 92.0),
    5: (0.12, (0.00, -0.02, -0.205), 92.0),
    6: (0.06, (-0.01, -0.12, -0.200), 28.0),
}
_NEAR = {3: (0.00, (0.00, -0.03, -0.215), 91.5), 4: (-0.015, (0.00, -0.03, -0.195), 92.0), 5: (-0.015, (0.00, -0.03, -0.205), 92.0), 2.5: (0.00, (0.03, -0.05, 0.225), 38.0)}
# ne, sw: the heading starts from the far shoulder, so the hand stops nearer; and the wind-up stands upright, out beside the helm, never laid across it
_OUT = {1: (0.00, (0.090, -0.06, 0.020), -8.0), 2: (0.00, (0.150, -0.04, 0.180), -20.0), 2.5: (-0.03, (0.06, -0.03, 0.225), 38.0),
        3: (-0.075, (0.00, -0.03, -0.215), 92.0), 4: (-0.085, (0.00, -0.03, -0.200), 92.5), 5: (-0.09, (0.00, -0.03, -0.210), 92.0)}
_NS_BODY = {**CUT_BODY, 1: (-1, -0.006, -2.0, 8.0, 1.0, -4.0, 0.0), 2: (0, -0.020, -9.0, 14.0, 2.0, -7.0, 4.0), 3: (-4, 0.026, 13.0, -5.0, -2.0, 2.0, -6.0),
            4: (-5, 0.030, 16.0, -7.0, -2.0, 3.0, -2.0), 5: (-4, 0.024, 12.0, -5.0, -1.0, 2.0, -4.0)}
_NS_BODY[2.5] = tuple(0.5 * (a_ + b_) for a_, b_ in zip(_NS_BODY[2], _NS_BODY[3]))
# ne, sw: he coils less, or his own helm would hide the blade
_OUT_BODY = {**CUT_BODY, 1: (-1, -0.006, -2.0, 4.0, 1.0, -3.0, 0.0), 2: (0, -0.016, -9.0, 6.0, 1.0, -4.0, 4.0)}
_OUT_BODY[2.5] = tuple(0.5 * (a_ + b_) for a_, b_ in zip(_OUT_BODY[2], _OUT_BODY[3]))
_S_ARM = {**CUT_ARM, 2.5: (0.05, (0.00, -0.08, 0.250), 38.0), 3: (0.12, (-0.175, -0.02, -0.150), 92.0), 4: (0.11, (-0.175, -0.02, -0.130), 93.0), 5: (0.10, (-0.165, -0.02, -0.140), 93.0)}
_N_ARM = {**CUT_ARM, 1: (0.00, (0.055, -0.08, 0.030), -8.0), 2: (0.00, (0.075, -0.03, 0.225), -16.0), 2.5: (0.05, (0.02, -0.08, 0.230), 38.0), 3: (0.20, (0.03, -0.02, -0.170), 92.0), 4: (0.19, (0.03, -0.02, -0.150), 92.0), 5: (0.17, (0.03, -0.02, -0.160), 92.0)}
CUT = {
    0:   dict(h=(0.0, -1.0), body=_NS_BODY, arm=_S_ARM, smear=(0.30, 0.82, 1.2, 3.0, 4), show=0.30),
    45:  dict(h=(-0.707, -0.707), back=0.80),
    90:  dict(h=(0.0, -1.0), arm=_NEAR),
    135: dict(h=(0.60, -0.80), arm=_OUT, body=_OUT_BODY),
    180: dict(h=(0.0, -1.0), body=_NS_BODY, arm=_N_ARM, smear=(0.45, 1.0, 1.0, 2.2, 4), show=0.30),
    225: dict(h=(-0.707, -0.707), back=0.80),
    270: dict(h=(0.0, -1.0), arm=_NEAR),
    315: dict(h=(0.60, -0.80), arm=_OUT, body=_OUT_BODY, aim=(0.707, -0.707)),
}
LEVEL = (3, 4, 5)
CUT_INFO = {}


def trunk(C):
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    return Pm, B


def cut_pose(view_deg, i):
    """The body and the sword of attack frame i (1..6; 2.5 the middle of the cut, for the smear), the sword on +x."""
    cv = CUT[view_deg]
    h = unitv((cv["h"][0], cv["h"][1], 0.0))
    bz, sh, pitch, tw, roll, hy, hp = cv.get("body", CUT_BODY)[i]
    C = dict(b=h * sh + (0.0, 0.0, px_up(bz)), p_yaw=HIP_TWIST * tw, p_pitch=0.0, p_roll=0.0, yaw=(1.0 - HIP_TWIST) * tw, pitch=pitch, roll=roll, h_yaw=hy, h_pitch=hp, tw=tw)
    S = xform(trunk(C)[1], SHO)
    r, off, al = {**CUT_ARM, **cv.get("arm", {})}[i]
    a = math.radians(al)
    ha = unitv((cv["aim"][0], cv["aim"][1], 0.0)) if "aim" in cv and i in LEVEL else h
    C.update(A=unitv(ha * math.sin(a) + (0.0, 0.0, math.cos(a))), G=S + ha * r + np.array(off))
    return C


def _slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    return a if w < 1e-6 else (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


def cut_path(view_deg, n=44, t0=0.0, t1=1.0):
    """The sword through the cut itself, from the top of the swing (2) through its middle to the blow (3): (grip, blade direction), oldest first."""
    k2, km, k3 = (cut_pose(view_deg, i_) for i_ in (2, 2.5, 3))
    out = []
    for t in np.linspace(t0, t1, n):
        G = k2["G"] * (2 * (t - 0.5) * (t - 1)) + km["G"] * (-4 * t * (t - 1)) + k3["G"] * (2 * t * (t - 0.5))
        out.append((G, _slerp(k2["A"], km["A"], t / 0.5) if t < 0.5 else _slerp(km["A"], k3["A"], (t - 0.5) / 0.5)))
    return out


def attack(C, i, view_deg):
    cv = CUT[view_deg]
    k = cut_pose(view_deg, i)
    n = unitv(np.cross(cut_pose(view_deg, 2)["A"], cut_pose(view_deg, 2.5)["A"]))      # the edge leads: the way the blade turns in the cut
    E = unitv(np.cross(n, k["A"]))
    if "show" in cv:                                          # (s, n) edge-on to the camera: it keeps a sliver of its flat
        cam = (rot("z", -view_deg) @ VIEW) * MX
        Ef = np.cross(k["A"], unitv(cam - k["A"] * float(cam @ k["A"])))
        Ef = Ef if Ef @ E > 0 else -Ef
        E = unitv(E * (1 - cv["show"]) + Ef * cv["show"])
    if i == 6:
        t_ = cv.get("back", 0.45)             # on its way back to the carry
        G, A, E = lerp(k["G"] * MX, G0, t_), unitv(lerp(k["A"] * MX, A0, t_)), unitv(lerp(E * MX, unitv(E0), t_))
    elif i == 1:
        G, A, E = lerp(k["G"] * MX, G0, 0.10), unitv(lerp(k["A"] * MX, A0, 0.10)), unitv(lerp(E * MX, unitv(E0), 0.2))
    else:
        G, A, E = k["G"] * MX, k["A"] * MX, E * MX
    C.update(b=tuple(k["b"] * MX), p_yaw=-k["p_yaw"], yaw=-k["yaw"], pitch=k["pitch"], roll=-k["roll"], h_yaw=-k["h_yaw"], h_pitch=k["h_pitch"], h_roll=C["h_roll"] * (0.5 if i in LEVEL else 1.0),
             G=G, A=A, E=E, straight=1 if i in LEVEL else 0, glow=3 if i in (3, 4) else 2,
             pole_r=(-0.8, 0.5, -0.2) if i in (1, 2) else (-0.7, 0.45, -0.55),
             hl={1: (0.340, -0.090, 0.440), 2: (0.360, -0.130, 0.470), 3: (0.345, 0.090, 0.440), 4: (0.350, 0.110, 0.445), 5: (0.345, 0.080, 0.440), 6: (0.335, -0.020, 0.430)}[i])
    C["hl"] = np.array(C["hl"])
    # the plates are only hung together: they arrive late and knock
    kn = {2: dict(H=(0, 1), SR=(0, 1)), 3: dict(H=(0, 1), SL=(0, 1), SR=(0, 1)), 4: dict(H=(0, -1)), 5: dict(H=(0, 0))}.get(i, {})
    C["off"] = dict(kn)
    if i == 3:
        C["trail"] = [(g_ * MX, a_ * MX) for g_, a_ in cut_path(view_deg, 44, 0.22)]
        C["flash"] = 1
        if "smear" in cv:
            C["trail"] = [(g_ * MX, a_ * MX) for g_, a_ in cut_path(view_deg, 44, cv["smear"][0], cv["smear"][1])]
            C["upright"] = cv["smear"][2:]


# ---- the death: the blue goes out and it simply falls down: a heap of loose armour, the helm last, on top.
# Every loose piece has its place in the heap (its own ground space: the same heap from all eight cameras):
# (x, y of its middle, the height its lowest point lies at, yaw, pitch, roll, the frame it lets go, the frame it is down)
HEAP = {
    "B":     (0.020, 0.060, 0.000, 24, -76, 8, 2.0, 4.4),
    "P":     (0.250, 0.330, 0.000, -36, 16, -12, 1.8, 4.0),
    "LR":    (-0.410, -0.050, 0.000, 38, 88, 0, 1.6, 3.8),
    "LL":    (0.500, 0.100, 0.000, -20, 86, 0, 1.6, 4.0),
    "AR":    (0.180, -0.340, 0.000, -74, 88, 0, 2.0, 4.2),
    "AL":    (-0.260, 0.420, 0.000, 66, 86, 0, 2.0, 4.3),
    "SR":    (-0.460, 0.270, 0.000, 20, 16, -34, 2.2, 4.5),
    "SL":    (0.440, -0.240, 0.000, 0, 10, 34, 2.2, 4.7),
    "sword": (-0.260, -0.360, 0.012, 0, 0, 0, 1.8, 4.4),
    "H":     (0.020, 0.050, 0.180, -20, -14, 40, 2.9, 5.7),
}
SWORD_LIE = aim((0, 0, 1), (0, -1, 0), (-0.95, 0.24, 0.03), (-0.24, -0.95, 0.10))      # the sword's own lie: flat, along the front of the heap
CEN = {}                        # the middle of every loose piece, in the space of its first matrix
LOOSE, LOOSE_V = {}, {}          # how the parts of a loose piece hang on its first matrix; all its points round its middle


def _loose():
    for g_, ms in GROUPS.items():
        LOOSE[ms[0]] = np.eye(4)
        if g_[0] == "A":
            LOOSE[ms[1]] = T((0, 0, -UA)) @ R4(rot("x", 24.0))
            LOOSE[ms[2]] = LOOSE[ms[1]].copy()
        elif g_[0] == "L":
            LOOSE[ms[1]] = T((0, 0, -TH + 0.030)) @ R4(rot("x", -14.0))
            LOOSE[ms[2]] = LOOSE[ms[1]] @ T((0, 0, -SH + 0.020)) @ R4(rot("x", 10.0)) @ T(-ANKLE)
        V = np.concatenate([xform(LOOSE[p["m"]], p["V"]) for p in PARTS if p["m"] in ms])
        CEN[g_] = 0.5 * (V.min(0) + V.max(0))
        LOOSE_V[g_] = V - CEN[g_]


_loose()


def place(g_, c, R):
    """The matrices of a loose piece whose middle stands at c, turned by R."""
    M0 = T(c) @ R4(R) @ T(-CEN[g_])
    return {m: M0 @ LOOSE[m] for m in GROUPS[g_]}


def lay(g_, x, y, base, yaw, pitch, roll, R=None):
    """... that lies on the floor: its middle at (x, y), its lowest point at `base`."""
    R = ypr(yaw, pitch, roll) if R is None else R
    return place(g_, (x, y, base - (LOOSE_V[g_] @ R.T)[:, 2].min()), R)


def heap_mats():
    out = {}
    for g_, v in HEAP.items():
        out.update(lay(g_, *v[:6], R=SWORD_LIE if g_ == "sword" else None))
    return out


HEAP_M = heap_mats()
PC = {}                          # the middle of the parts that hang on one matrix: what it turns about as it falls
for _m in sorted(set(P_PIECE)):
    PC[_m] = np.concatenate([p["V"] for p in PARTS if p["m"] == _m]).mean(0)


def fall_to(Ms, Mh, c, t):
    """A piece on its way from where it hung (Ms) to where it lies (Mh): it turns about its own middle, drifts
    across at a constant speed and FALLS (faster and faster)."""
    cs, ch = xform(Ms, c), xform(Mh, c)
    p = np.array([cs[0] + (ch[0] - cs[0]) * t, cs[1] + (ch[1] - cs[1]) * t, cs[2] + (ch[2] - cs[2]) * t * t])
    return T(p) @ R4(rot_between(Ms[:3, :3], Mh[:3, :3], t)) @ T(-np.asarray(c))


SLIDE, SINK = {}, {}             # what centres the heap in the cell and seats it on the ground row: measured per view


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f)
    off = C["off"]
    if anim == "idle":           # the plates breathe apart and together; the helm floats a little late
        C["still_upper"] = True
        spread(off, UPPER, 0, [0, 0, 1, 1, 1, 1, 0, 0][f])
        a = [0, 0, 0, 1, 1, 0, 0, 0][f]
        spread(off, ("SR", "ua_r"), 0, a)
        spread(off, ("SL", "ua_l"), 0, a)
        spread(off, ("SL",), [0, 0, 1, 1, 1, 1, 0, 0][f], 0)
        spread(off, ("SR",), [0, 0, -1, -1, -1, -1, 0, 0][f], 0)
        spread(off, ("fa_l", "hd_l"), 0, [0, 0, -1, -1, 0, 0, 0, 0][f])
        spread(off, ("fa_r", "hd_r", "sword"), 0, [0, 0, -1, 0, 0, 0, 1, 0][f])
        spread(off, ("H",), 0, [0, 0, -1, -1, 0, 0, 1, 1][f])
        C["glow"] = 2
    elif anim == "walk":
        C["still_upper"] = True
        C["walk"] = True
        bob = W_BOB[f]
        fl, fr = foot_path(f / FRAMES, 0.128, 9.0), foot_path(f / FRAMES + 0.5, -0.128, -9.0)
        C.update(b=(W_SIDE[f] * 0.5 / S_PX, 0.0, px_up(bob)), feet=(fl, fr), swing=W_SWING[f])
        lag = W_BOB[(f - 1) % FRAMES]
        spread(off, UPPER, W_SIDE[f], lag)
        spread(off, ("P",), W_SIDE[f], bob)
        k = [0, 1, 1, 0, 0, 1, 1, 0][f]                                  # the shoulders jump after each step
        spread(off, ("SR", "SL"), 0, k)
        spread(off, ("fa_r", "hd_r", "sword"), 0, [0, 0, 1, 1, 0, 0, 1, 1][f])
        spread(off, ("H",), W_SIDE[(f - 1) % FRAMES] - W_SIDE[f], [1, 0, 0, 0, 1, 0, 0, 0][f])
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        attack(C, f, view_deg)
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        C["glow"] = 1 if f == 1 else 0
        C["fall"] = float(min(f, 6))
        if f == 1:                    # struck: every plate jumps on its place
            C.update(pitch=-5.0, h_pitch=-10.0, h_roll=9.0, off=dict(H=(0, 1), SR=(-1, 1), SL=(1, 1)))
        else:                         # let go: it sags as it comes apart
            C.update(b=(0.0, 0.0, px_up(-3)), pitch=9.0, h_pitch=20.0, h_roll=12.0, G=G0 + (-0.03, -0.02, -0.03), A=unitv(A0 + (-0.25, 0.10, 0.0)), hl=np.array([0.330, -0.080, 0.400]))
    elif anim == "scrap":
        scrap(C, f)
    return C


def raise_by(Mloc, V, ROOT):
    """How far (model units, up) a foot must be raised as a whole so that nothing of it is drawn below the ground row."""
    P = xform(ROOT, xform(Mloc, V))
    low = (BOT_ROW - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


FOOT_V = {n_: np.concatenate([p["V"] for p in PARTS if p["m"] == f"ft_{n_}"]) for n_ in "rl"}
ARM_REST = {}
REACH_WARN = set()


def body_mats(C, ROOT, tag=None):
    """Channels -> the matrix of every piece in body space."""
    Pm, B = trunk(C)
    H = B @ T(NECK + (0, 0, px_up(C["h_up"]))) @ R4(ypr(C["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"]))
    M = {"P": Pm, "B": B, "H": H}
    G, A = np.array(C["G"], dtype=float), unitv(C["A"])
    sho = {"r": xform(B, SHO * MX), "l": xform(B, SHO)}
    d = G - sho["r"]
    L, LMAX = float(np.linalg.norm(d)), UA + FA + FIST - 0.004
    if L > LMAX:
        if L - LMAX > 0.02 and tag and tag not in REACH_WARN:
            REACH_WARN.add(tag)
            print(f"{TAG} note: {tag}: the sword was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    M["sword"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), A, C["E"]))
    hand = {"r": G, "l": xform(B, C["hl"]) if C["hl_w"] is None else np.array(C["hl_w"], dtype=float)}
    for n_ in ("r", "l"):
        pole = B[:3, :3] @ np.array(C["pole_" + n_], dtype=float)
        if n_ == "r" and C["straight"]:           # the cut has stopped: the forearm lies behind the blade, on its line
            pole = (hand["r"] - A * (FA + FIST)) - sho["r"]
        El, Hd, p = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        if n_ == "r" and C["straight"] and tag:
            CUT_INFO[tag] = (math.degrees(math.asin(-A[2])), float(G[2]), math.degrees(math.acos(min(1.0, float(unitv(Hd - El) @ A)))), project(xform(ROOT, G)), project(xform(ROOT, G + A * BL1)))
        M[f"ua_{n_}"], M[f"fa_{n_}"] = limb_m(sho[n_], El, -p), limb_m(El, Hd, -p)
        if n_ == "l" and C["swing"]:              # the march: the whole arm, stiff, from the shoulder
            Sw = T(sho["l"]) @ R4(rot("x", C["swing"])) @ T(-sho["l"])
            M["ua_l"], M["fa_l"] = Sw @ M["ua_l"], Sw @ M["fa_l"]
        M[f"hd_{n_}"] = M[f"fa_{n_}"].copy()
        rel = B[:3, :3].T @ M[f"ua_{n_}"][:3, :3]
        ARM_REST.setdefault(n_, rel)
        Q = B[:3, :3] @ rel @ ARM_REST[n_].T
        M["S" + n_.upper()] = T(sho[n_]) @ R4(rot_between(B[:3, :3], Q, 0.40))
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        if AY > -1e4:
            Fm = T((0.0, 0.0, raise_by(Fm, FOOT_V[n_], ROOT))) @ Fm
        hip, ank = xform(Pm, HIP * (sgn, 1, 1)), xform(Fm, ANKLE)
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((0.25, -1.0, 0.10)) * (sgn, 1, 1))
        M[f"th_{n_}"], M[f"sh_{n_}"], M[f"ft_{n_}"] = limb_m(hip, Kn, p), limb_m(Kn, An, p), Fm
    return M


STILL_BODY = {}


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, the effects of one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg))
    M = body_mats(C, ROOT, (anim, f, view_deg))
    if C["still_upper"]:         # above the hips every plate is the still's own, moved by whole pixels
        S0 = body_mats(base_pose(), ROOT)
        for n_ in UPPER + ("P",):
            if not (C["swing"] and n_ in ("ua_l", "fa_l", "hd_l")):
                M[n_] = S0[n_]
        if C["swing"]:           # (the hips' own height is already in the arm's: take it out, the pixels put it back)
            for n_ in ("ua_l", "fa_l", "hd_l"):
                M[n_] = T(-np.array(C["b"])) @ M[n_]
    loose = set()
    M.update(C.get("place", {}))                     # (the entrance: pieces that lie or fly by themselves)
    loose.update(C.get("place", {}))
    if C["fall"] > 0:
        for g_, v in HEAP.items():
            t = min(max((C["fall"] - v[6]) / (v[7] - v[6]), 0.0), 1.0)
            if t > 0:
                for m in GROUPS[g_]:
                    M[m] = fall_to(M[m], HEAP_M[m], PC[m], t)
                    loose.add(m)
    off = {}
    cx = math.cos(math.radians(view_deg))
    for n_, (ox, oy) in C["off"].items():            # whole pixels of the picture
        off[n_] = np.array([math.floor(ox * cx + 0.5) / S_PX if abs(ox * cx) >= 0.5 else 0.0, 0.0, px_up(oy)])
    W = np.zeros((NV_ALL, 3))
    Mw = {}
    for m in set(P_PIECE):
        Mw[m] = T(off.get(m, np.zeros(3))) @ ROOT @ M[m]
        Mw["V:" + m] = Mw[m] @ T(PC[m]) @ TINY @ T(-PC[m]) if m in loose or (m == "P" and "B" in loose) else Mw[m]
    for p in PARTS:
        W[p["off"]:p["off"] + len(p["V"])] = xform(Mw[p["m"]], p["V"])
    shift = np.zeros(3)
    if C["fall"] > 0:            # the heap is moved whole: centred in the cell, its lowest point on the ground row
        e_ = ease((C["fall"] - 1.6) / 3.0)
        shift = np.array([SLIDE.get(view_deg, 0.0) * e_, SINK.get(view_deg, 0.0) * e_, 0.0])
    shift = shift + np.array(C.get("shift", (0.0, 0.0, 0.0)))
    if C["fall"] > 0:            # and nothing of it is ever drawn below the feet's row
        shift[2] -= min(0.0, float(((BOT_ROW - 0.05 - AY) / S_PX + (W + shift) @ UPV).min())) / math.cos(ELEV)
    W += shift
    Mw = {k: T(shift) @ v for k, v in Mw.items()}
    lo = float(((BOT_ROW - 0.05 - AY) / S_PX + W @ UPV).min())
    trail = [(xform(ROOT, Gt + At * (BL1 - 0.02)), ROOT[:3, :3] @ At) for Gt, At in C["trail"]] if C["trail"] else []
    return dict(view=view_deg, anim=anim, f=f, W=W, C=C, M=Mw, loose=loose, lo=lo, trail=trail, edge=xform(Mw["sword"], np.array([0.0, 0.0, BL1 - 0.05])))


def seat_heap(view_deg):
    """Measure, for this view (AY is set), what centres the heap in the cell and puts its lowest point on the ground row."""
    SLIDE[view_deg] = SINK[view_deg] = 0.0
    P = pose("death", FRAMES - 1, view_deg)
    SLIDE[view_deg] = -float(P["W"][:, 0].min() + P["W"][:, 0].max()) / 2
    SINK[view_deg] = -P["lo"] / math.sin(ELEV)


HELM_V = np.concatenate([np.arange(PARTS[PN[n]]["off"], PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"])) for n in ("face", "skull")])
FEET_V = np.concatenate([np.arange(p["off"], p["off"] + len(p["V"])) for p in PARTS if p["m"].startswith("ft_")])


# ---- the fit: facing south the top of the helm is HEIGHT px above the ground row, outline to outline
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 0)["W"]
    top, bot = float((W[HELM_V] @ UPV).max()), float((W[FEET_V] @ UPV).min())
    S_PX = float(arg("--scale", (HEIGHT - 2 + 0.55) / (top - bot)))
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


def seat(deg):
    """Every view stands on the same ground row: the feet lie at different depths from view to view, so the origin row is re-seated."""
    global AY
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEET_V] @ UPV).min())
    return AY


def use_cell(c):
    """The strips of the entrance have a bigger cell: the same picture, more room round it."""
    global CELL, AX, BOT_ROW, AY
    dy = (c - 8) - BOT_ROW
    CELL, AX, BOT_ROW, AY = c, c / 2.0, c - 8, AY + dy


_fit()
_fit()
seat(0)
M_BODY = body_mats(base_pose(), np.eye(4))          # every piece's matrix in the still: what the marks are laid out from
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")

# -------------------------------------------------------------------- marks ---
# The slit's light, the seam, rivets, dents and scratches: strokes and small stamps on one plate. Their pixels are laid out from the still.
MARKS = []       # dict(part, m, kind, n, c, pts (a polyline, local) or px (a stamp: dx, dy, colour))
C_LIT, C_MID, C_DRK = C_S[4], C_S[2], C_SEAM


def surf(name, x, z, front=True):
    """The point of a shell at (x, z) on its front (or back), in the plate's own space, and the way it looks there."""
    p = PARTS[PN[name]]
    bv = BVHTree.FromPolygons(p["V"].tolist(), [tuple(t) for t in p["F"].tolist()], all_triangles=True)
    s = -1.0 if front else 1.0
    loc, nrm, _, _ = bv.ray_cast((x, s * 2.0, z), (0.0, -s, 0.0))
    if loc is None:
        raise RuntimeError(f"no surface of {name} at {x}, {z}")
    n = np.array(nrm)
    return np.array(loc), n if n[1] * s > 0 else -n


def stroke(name, kind, xz, front=True):
    q = [surf(name, x, z, front) for x, z in xz]
    MARKS.append(dict(part=PN[name], m=PARTS[PN[name]]["m"], kind=kind, n=unitv(sum(b for _, b in q)), c=np.mean([a for a, _ in q], 0), pts=np.array([a for a, _ in q]), nn=np.array([b for _, b in q])))


def stamp(name, x, z, px, front=True):
    a, b = surf(name, x, z, front)
    MARKS.append(dict(part=PN[name], m=PARTS[PN[name]]["m"], kind="stamp", n=b, c=a, px=px))


stroke("face", "slit", [(x, SLIT_Z + 0.004) for x in np.linspace(-0.104, 0.104, 27)])
stroke("chest", "seam", [(0.0, z) for z in np.linspace(0.618, 0.800, 12)])
RIVET = ((0, 0, C_LIT), (1, 1, C_DRK))
DENT = ((0, 0, C_DRK), (1, 0, C_DRK), (2, 1, C_DRK), (0, 1, C_S[1]), (1, 1, C_S[1]), (1, 2, C_LIT), (2, 2, C_LIT), (0, 2, C_S[3]))
GASH = ((0, 0, C_LIT), (1, 1, C_LIT), (2, 2, C_LIT), (1, 0, C_DRK), (2, 1, C_DRK), (3, 2, C_DRK))
stamp("chest", 0.060, 0.735, DENT)
stamp("chest", -0.110, 0.690, GASH)
stamp("chest", -0.085, 0.730, GASH, front=False)
stamp("chest", 0.090, 0.660, RIVET, front=False)
stamp("chest", -0.090, 0.660, RIVET, front=False)
for _x in (-0.075, 0.075):
    stamp("face", _x, 0.052, ((0, 0, C_DRK),))
    stamp("face", _x * 0.55, 0.052, ((0, 0, C_DRK),))
    stamp("face", _x, 0.092, RIVET, front=False)
# the threads of light in the joints: from one plate to the next, seen only where there is nothing but the dark
THREADS = [("B", (0.0, 0.0, 0.790), "H", (0.0, 0.0, 0.060)), ("P", (0.0, 0.0, 0.490), "B", (0.0, 0.0, 0.620)),
           ("ua_r", (0, 0, -0.080), "fa_r", (0, 0, -0.050)), ("ua_l", (0, 0, -0.080), "fa_l", (0, 0, -0.050)),
           ("th_r", (0, 0, -0.100), "sh_r", (0, 0, -0.050)), ("th_l", (0, 0, -0.100), "sh_l", (0, 0, -0.050))]

HOLD = 15.0                  # degrees a plate may have turned from the still before its marks are laid out again
STILL_M, MARK_ON = {}, {}


def thin(p, q):
    """The pixels of a thin line p-q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


def layout(M, mk):
    """A stroke's pixels, from its middle: [(dx, dy, how far along 0..1)], only where the plate shows it."""
    o = np.floor(project(xform(M, mk["c"])))
    P, on = np.floor(project(xform(M, mk["pts"]))) - o, (mk["nn"] @ M[:3, :3].T) @ VIEW > 0.10
    n, out = len(P), {}
    for i in range(n - 1):
        if on[i] and on[i + 1]:
            for q in thin(P[i], P[i + 1]):
                out.setdefault(q, (i + 0.5) / (n - 1))
    return [(x, y, t) for (x, y), t in out.items()]


def draw_marks(img, B, P):
    view, C = P["view"], P["C"]
    for i, mk in enumerate(MARKS):
        lv = GLOW[C["glow"] if mk["kind"] == "slit" else C.get("seam", C["glow"])]
        M, M0 = P["M"][mk["m"]], STILL_M[view][mk["m"]]
        same = rot_angle(M0[:3, :3], M[:3, :3]) < HOLD
        if not (MARK_ON[(view, i)] if same else float((M[:3, :3] @ mk["n"]) @ VIEW) > 0.40):
            continue
        ax, ay = (int(v) for v in np.floor(project(xform(M, mk["c"]))))
        ok = lambda X, Y: 0 < X < CELL - 1 and 0 < Y < CELL - 1 and B["part"][Y, X] == mk["part"] and img[Y, X] >= 0
        if mk["kind"] == "stamp":
            if all(ok(ax + dx, ay + dy) for dx, dy, _ in mk["px"]):          # whole or not at all
                for dx, dy, c in mk["px"]:
                    img[ay + dy, ax + dx] = c
            continue
        L = layout(M0 if same else M, mk)
        if not L:
            continue
        if mk["kind"] == "slit":
            xs = [x for x, _, _ in L]
            lo_, hi_ = min(xs), max(xs)
            fr = float((M[:3, :3] @ np.array([0.0, -1.0, 0.0])) @ np.array([1.0, 0, 0]))             # the heart of the light sits where it faces
            mid = 0.5 * (lo_ + hi_) + 0.18 * fr * (hi_ - lo_)
            hw = 0.26 * (hi_ - lo_ + 1) if C["glow"] == 2 else 0.5 * (hi_ - lo_)
            for x, y, t in L:
                if ok(ax + x, ay + y + 1):
                    img[ay + y + 1, ax + x] = lv[2] if C["glow"] < 3 else lv[1]
            for x, y, t in L:
                if ok(ax + x, ay + y):
                    img[ay + y, ax + x] = lv[0] if abs(x - mid) <= hw and lo_ < x < hi_ else lv[1]
        elif mk["kind"] == "seam":
            for x, y, t in L:                    # split plate: black on the side away from the light, the thread in it
                for dx in (1,):
                    if ok(ax + x + dx, ay + y):
                        img[ay + y + dx * 0, ax + x + dx] = C_LINE
            for x, y, t in L:
                if ok(ax + x, ay + y):
                    img[ay + y, ax + x] = (lv[0] if C["glow"] == 3 and 0.2 < t < 0.8 else lv[1]) if C.get("seam", C["glow"]) else C_LINE
    lv = GLOW[C.get("seam", C["glow"])]
    if C.get("seam", C["glow"]):
        for m0, a, m1, b in THREADS:
            if m0 in P["loose"] or m1 in P["loose"] or (C["still_upper"] and C.get("walk") and m1 in ("sh_r", "sh_l", "fa_l")):
                continue                         # (a limb that swings would blink its thread on and off)
            p, q = project(xform(P["M"][m0], np.array(a))), project(xform(P["M"][m1], np.array(b)))
            trunk_ = m1 in ("H", "B")            # (the limbs' threads are fainter: the slit and the seam lead)
            for x, y in thin(np.floor(p), np.floor(q)):
                if 0 < x < CELL - 1 and 0 < y < CELL - 1 and img[y, x] >= 0 and B["reg"][y, x] == RI["void"] and B["solid"][y, x]:
                    img[y, x] = lv[1] if trunk_ or C["glow"] != 2 else C_HALO
                    if m1 == "H":                # the neck: the light stands wider in the empty ring
                        for dx in (-1, 1):
                            if B["reg"][y, x + dx] == RI["void"] and B["solid"][y, x + dx]:
                                img[y, x + dx] = C_HALO if C["glow"] > 1 else lv[2]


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
                hb=put(mean(hgt), 0.5, np.float64), who=put(_h3(rp, 0.052, (np.maximum(key, 0) // NREG)[..., None]), 0.0, np.float64))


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
    void = reg == RI["void"]
    # ---- the tone: hard steps of the light
    v = B["nrm"] @ KEY + REG_GRAD[reg] * (B["hb"] - 0.5) + P_BIAS[p_]
    lit = v - SHADE * ((B["shad"] > 0.5) & REG_CAST[reg])
    tone = (lit[..., None] > REG_T[reg]).sum(-1)
    fl_ = P["M"]["sword"][:3, 0] * (1.0 if P["M"]["sword"][:3, 0] @ VIEW > 0 else -1.0)      # the blade: its bevel towards the light is always a tone up on the other
    tone = np.where(reg == RI["blade"], np.where(B["nrm"] @ KEY > fl_ @ KEY, 3, 2), tone)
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
    # ---- where one plate stands before another
    blk = np.where(solid, P_BLK[p_], -1)
    line, seam, edge = (np.zeros(solid.shape, dtype=bool) for _ in range(3))
    for dy, dx in N4:
        nb_, np_, nd, nv = shifted(blk, dy, dx, -1), shifted(part, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0), shifted(void, dy, dx, False)
        d = B["dep"] - nd
        other = solid & (nb_ >= 0) & (nb_ != blk) & ~nv
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (blk < nb_)))
        seam |= solid & (nb_ == blk) & (np_ != part) & (d > 0.004) & ~nv
        if (dy, dx) in ((1, 0), (0, 1)):   # worn edges: the upper and the left rim of every plate catches the light
            edge |= solid & ((nb_ < 0) | nv | ((np_ != part) & (d < -0.004)))
    line &= ~void
    seam &= ~void & ~line
    worn = edge & REG_WORN[reg] & (B["who"] > 0.14)
    tone = np.where(worn & (v > -0.55), np.where((lit > REG_T[reg][..., 1]) & (B["who"] > 0.30), 4, np.clip(tone + 1, 3, 4)), tone)
    # ---- the back-light: one pixel inside the outline on the far side, so that the dark side keeps a contour on a dark floor
    rim = solid & ~shifted(solid, 0, -1, False) & REG_WORN[reg] & (tone < 2) & (B["who"] > 0.10)
    tone = np.where(rim, 2, tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[reg[solid], tone[solid]]
    img[seam] = C_SEAM
    img[line] = C_LINE
    draw_marks(img, B, P)

    # ---- the swing's smear behind the figure; the outline over everything; the glint on top
    ringm = ~solid & grow(solid)
    if P["trail"]:
        img = smear(img, P, solid | ringm)
    img[ringm] = C_OUT
    if C["glow"] == 3:                     # blazing: the light spills one pixel over the plate round the slit
        core = np.isin(img, (GLOW[3][0],)) & (B["part"] == PN["face"])
        img[(shifted(core, -1, 0, False) | shifted(core, 0, 1, False) | shifted(core, 0, -1, False)) & ~core & solid & (B["part"] == PN["face"])] = GLOW[2][1]
    if C["flash"]:
        ex, ey = (int(math.floor(q)) for q in project(P["edge"]))
        for dx, dy, c in ((0, 0, 4), (1, 0, 4), (-1, 0, 4), (0, -1, 4), (2, 0, 3), (-2, 0, 3), (0, -2, 3), (0, 1, 3)):
            if C["upright"] is not None and dy != 0 and abs(dx) > 1:
                continue
            X, Y = ex + dx, ey + dy
            if 3 <= X < CELL - 3 and 3 <= Y < CELL - 3:
                img[Y, X] = C_S[c]
    img[:1, :] = -1
    img[-1:, :] = -1
    return img


def smear(img, P, keep):
    """A hard smear where the end of the blade has just been: a thin tail that widens and brightens to the blade."""
    C, tr = P["C"], P["trail"]
    sm = np.zeros((CELL, CELL), dtype=np.int8)
    tp = project(np.array([t_[0] for t_ in tr]))
    bd = project(np.array([t_[0] - 0.2 * t_[1] for t_ in tr])) - tp              # towards the hilt, on screen
    n_ = len(tp)
    for i_ in range(n_ - 1):
        for u_ in np.linspace(0, 1, 6, endpoint=False):
            age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the blade
            p_ = tp[i_] * (1 - u_) + tp[i_ + 1] * u_
            d_ = bd[i_] * (1 - u_) + bd[i_ + 1] * u_
            d_ = d_ / max(float(np.linalg.norm(d_)), 1e-6)
            wid, top_ = 1.2 + 2.8 * age, 4
            if C["upright"] is not None:           # (s, n) the blade comes down along the line of sight: the smear's width lies across the picture
                d_ = np.array([-1.0 if P["view"] == 0 else 1.0, 0.0])
                wid, top_ = C["upright"][0] + (C["upright"][1] - C["upright"][0]) * age, C["upright"][2]
            for w_ in np.arange(0.0, wid, 0.5):
                xi, yi = int(math.floor(p_[0] + d_[0] * w_)), int(math.floor(p_[1] + d_[1] * w_))
                if 3 <= xi < CELL - 3 and 3 <= yi < BOT_ROW:
                    sm[yi, xi] = max(sm[yi, xi], (top_ if age > 0.62 else top_ - 1 if age > 0.30 else top_ - 2) - (1 if w_ >= 1.5 else 0))
    sm[keep] = 0
    for k_ in (1, 2, 3, 4):
        img[sm == k_] = C_S[k_]
    return img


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


# -------------------------------------------------------------------- render --
SCRAP_N = 20
cells = {}
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


# ---- the entrance (facing s, 112 px cell): thrown in as scrap, it pulls itself together.
LUMP = {       # in the air: where each loose piece rides in the lump (from its middle) and how it is turned
    "B": ((0.00, 0.02, 0.06), (15, 10, 8)), "H": ((0.10, -0.12, 0.30), (20, 25, 30)), "P": ((-0.04, 0.02, -0.20), (0, -15, -20)), "SR": ((-0.27, 0.00, 0.17), (0, 0, -35)), "SL": ((0.29, 0.02, 0.06), (0, 0, 60)),
    "AR": ((-0.26, -0.14, -0.10), (0, 20, -50)), "AL": ((0.22, 0.10, -0.16), (0, 0, 70)), "LR": ((-0.16, 0.12, -0.36), (30, 0, 25)), "LL": ((0.18, -0.08, -0.34), (-30, 20, -40)), "sword": ((0.02, -0.24, -0.02), (0, 0, 52)),
}
FLOOR = {      # lying: x, y of the middle, height, yaw, pitch, roll. The sword farthest right, the helm on its side nearest the viewer
    "H": (-0.060, -0.165, 0.0, -30, -12, 80), "B": (-0.330, 0.330, 0.0, -28, -82, 0), "P": (0.300, 0.540, 0.0, -32, 0, 84), "LR": (-0.790, 0.140, 0.0, 66, 88, 0), "LL": (0.130, 0.215, 0.0, -108, 86, 0),
    "AR": (-0.640, 0.640, 0.0, 26, 88, 0), "AL": (0.600, 0.330, 0.0, -64, 86, 0), "SR": (-0.500, -0.060, 0.0, 0, 8, -26), "SL": (0.330, -0.060, 0.0, 10, 168, 14), "sword": (0.800, 0.040, 0.012, 0, 0, 0),
}
JOLT = {"H": (1, 0, 9), "B": (-1, 1, 0), "P": (1, -1, 5), "LR": (-1, 0, 6), "LL": (0, 1, -8), "AR": (1, 1, 7), "AL": (-1, 0, -8), "SR": (0, 1, 10), "SL": (1, 0, -9), "sword": (-1, 1, 5)}      # the rattle: px, px, degrees


def sword_lie(deg):
    a = math.radians(deg)
    return aim((0, 0, 1), (0, -1, 0), (math.cos(a), math.sin(a), 0.03), (math.sin(a), -math.cos(a), 0.10))


def on_floor(g_, k=1.0, z=0.0, dx=0.0, dy=0.0, turn=0.0, at=None):
    """A loose piece lying at k of the way out to its place on the floor (k = 1: there), z above it."""
    x, y, b, yaw, pitch, roll = FLOOR[g_]
    c = (x * k + dx, 0.10 + (y - 0.10) * k + dy) if at is None else at
    if g_ == "sword":
        return lay(g_, c[0], c[1], b + z, 0, 0, 0, R=sword_lie(24.0 + turn))
    return lay(g_, c[0], c[1], b + z, 0, 0, 0, R=rot("z", turn) @ ypr(yaw, pitch, roll))


def scrap(C, f):
    pl = {}
    C["glow"], C["seam"], C["links"] = 0, 0, None
    px = 1.0 / S_PX
    if f <= 3:                   # in the air: a quarter turn further each time, spreading a little
        Rf = rot("y", 90.0 * f - 20.0) @ rot("x", 12.0)
        k = 0.92 + 0.13 * f
        for g_, (o, a) in LUMP.items():
            pl.update(place(g_, Rf @ (np.array(o) * k) + (0.0, 0.0, px_up(24) - (AY - BOT_ROW) / S_PX / math.cos(ELEV)), Rf @ ypr(*a)))
    elif f <= 8:
        for n_, g_ in enumerate(FLOOR):
            if f == 4:           # the first of them hit the floor, the light ones are still falling
                z = {"LR": 0.0, "LL": 0.0, "P": 0.03, "B": 0.10, "sword": 0.16, "AR": 0.20, "AL": 0.14, "SR": 0.30, "SL": 0.34, "H": 0.44}[g_]
                pl.update(on_floor(g_, 0.52, z, turn=(-1) ** n_ * 55.0))
            elif f == 5:         # everything down: it bounces and slides apart
                z = {"H": 0.10, "SL": 0.09, "SR": 0.06, "sword": 0.07, "AR": 0.05}.get(g_, 0.0)
                pl.update(on_floor(g_, 0.80, z, turn=(-1) ** n_ * 22.0))
            else:
                j = JOLT[g_] if f == 7 else (0, 0, 0)
                pl.update(on_floor(g_, 1.0, dx=j[0] * px, dy=2 * j[1] * px, turn=j[2]))
        C["glow"] = 2 if f == 8 else 0
    else:
        C["glow"], C["seam"] = 2, 2
        near = {9: 0.76, 10: 0.42, 11: 0.36, 12: 0.34, 13: 0.32, 14: 0.32}.get(f, 0.0)
        lying = {9: list(FLOOR), 10: [g_ for g_ in FLOOR], 11: ["H", "B", "P", "AR", "AL", "SR", "SL", "sword"], 12: ["H", "AR", "AL", "SR", "SL", "sword"], 13: ["H", "sword"], 14: ["H"]}.get(f, [])
        spot = {"H": (0.30, -0.16), "B": (0.05, 0.42), "P": (-0.02, 0.62), "AR": (-0.52, 0.20), "AL": (0.52, 0.22), "SR": (-0.44, -0.06), "SL": (0.50, -0.04), "LR": (-0.42, 0.22), "LL": (0.36, 0.30), "sword": (0.42, -0.06)}
        for g_ in lying:
            if f == 9:
                pl.update(on_floor(g_, near))
            else:
                s_ = {10: 1.0, 11: 0.92, 12: 0.92, 13: 0.95, 14: 0.95}[f]
                at = (spot[g_][0] * s_, spot[g_][1] * s_)
                if g_ == "sword" and f == 13:
                    at = (0.12, -0.150)
                pl.update(on_floor(g_, at=at, z=0.03 if f == 10 and g_ in ("SR", "SL") else 0.0, turn=0.0 if g_ != "sword" else (0.0 if f < 12 else -14.0)))
        if f == 9:
            C["links"] = ["H", "SR", "LR", "AR", "B", "LL", "P", "AL", "SL", "sword"]
        if f == 10:              # the boots stand up where they will stand
            del pl["ft_r"], pl["ft_l"]
            C["links"] = [("ft_r", "LR"), ("ft_l", "LL"), ("ft_l", "P"), ("P", "B")]
        if f == 11:
            C["links"] = [("sh_r", "P"), ("sh_l", "P"), ("P", "B")]
        if f == 12:              # the skirt and the breastplate settle on the legs: a pixel too low
            C["b"] = (0.0, 0.0, px_up(-1))
            C["off"] = dict(B=(0, 1))
        if f == 13:              # the arms snap on
            C.update(b=(0.0, 0.0, px_up(-1)), G=np.array([-0.350, -0.040, 0.430]), A=unitv((0.0, -0.2, -1.0)), hl=np.array([0.400, -0.060, 0.440]), off=dict(SR=(0, 1), SL=(0, 1)))
        if f == 14:              # it bends, the right hand closes on the sword and drags it in
            C.update(b=(0.0, 0.0, px_up(-3)), pitch=24.0, roll=-9.0, G=np.array([-0.330, -0.330, 0.215]), A=unitv((0.93, 0.10, -0.24)), E=np.array([0.0, -1.0, 0.2]), hl=np.array([0.370, 0.080, 0.470]))
        if f in (15, 16, 17, 18):
            up = {15: 0.45, 16: 0.85, 17: 1.0}.get(f, 1.0)
            C.update(G=lerp((-0.370, -0.220, 0.420), G0, up), A=unitv(lerp((-0.55, -0.70, 0.25), A0, up)))
        if f == 15:              # the helm leaps up off the floor, spinning, over the neck
            Hm = body_mats(base_pose(), np.eye(4))["H"]
            pl["H"] = T((0.050, -0.030, 0.230)) @ Hm @ T(PC["H"]) @ R4(rot("y", 128.0) @ rot("z", 40.0)) @ T(-PC["H"])
        elif f == 16:            # it lands back to front
            C.update(h_yaw=180.0, h_roll=-6.0, off=dict(H=(0, -1), SR=(0, -1), SL=(0, -1)))
        elif f == 17:            # and turns the right way round
            C.update(h_yaw=38.0, h_roll=0.0)
        elif f == 18:            # the whole suit pulls tight: taller than it will stand, the sword up, the slit blazing
            C.update(b=(0.0, 0.0, px_up(1)), pitch=-6.0, h_pitch=-2.0, h_roll=0.0, G=np.array([-0.390, -0.100, 0.960]), A=unitv((-0.06, -0.06, 1.0)), pole_r=(-0.9, 0.2, -0.2), hl=np.array([0.420, -0.040, 0.470]), glow=3, seam=3,
                     off=dict(B=(0, 1), ua_l=(0, 1), fa_l=(1, 1), hd_l=(1, 1), SR=(-1, 2), SL=(1, 2), H=(0, 3)))
    C["place"] = pl


def draw_links(img, P):
    """The thread of blue that runs over the floor from piece to piece."""
    L = P["C"].get("links")
    if not L:
        return img
    ctr = lambda m: project(xform(P["M"][GROUPS[m][0]] if m in GROUPS else P["M"][m], CEN[m] if m in GROUPS else PC[m]))
    pairs = L if isinstance(L[0], tuple) else list(zip(L[:-1], L[1:]))
    for n_, (a, b) in enumerate(pairs):
        p, q = ctr(a), ctr(b)
        mid = 0.5 * (p + q) + np.array([-(q - p)[1], (q - p)[0]]) * (0.16 if n_ % 2 else -0.16)
        for u, v in ((p, mid), (mid, q)):
            for x, y in thin(np.floor(u), np.floor(v)):
                if 0 < x < CELL - 1 and 0 < y < CELL - 1 and img[y, x] in (-1, C_OUT, C_LINE, C_VOID, C_SEAM):
                    img[y, x] = GLOW[2][1]
    return img


for dname, deg in DIRS:
    set_carry(deg)
    seat(deg)
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = float((P0["M"][mk_["m"]][:3, :3] @ mk_["n"]) @ VIEW) > (0.02 if mk_["kind"] != "stamp" else 0.45)
    seat_heap(deg)
    if "--scrap" not in ARGV:
        for anim in (["idle"] if QUICK else ANIMS):
            for f in ([0] if QUICK else [int(x) for x in arg("--frames").split(",")] if arg("--frames") and anim != "idle" else range(FRAMES)):
                P = pose(anim, f, deg)
                cells[(dname, anim, f)] = shade(cast(P["W"]), P)
    if dname == "s" and ("--scrap" in ARGV or not PARTIAL):
        use_cell(112)
        for f in range(SCRAP_N):
            P = pose("scrap", f, deg)
            cells[(dname, "scrap", f)] = draw_links(shade(cast(P["W"]), P), P)
        use_cell(80)
        big_still = np.full((112, 112), -1, dtype=np.int64)          # the last frame IS the still, in the bigger cell
        big_still[32:112, 16:96] = cells.get((dname, "idle", 0), shade(cast(P0["W"]), P0))
        print(f"{TAG} scrap 19 differed from the still in {int((cells[(dname, 'scrap', 19)] != big_still).sum())} px before it was made the still itself")
        cells[(dname, "scrap", 19)] = big_still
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
    if m < 3 or ys.max() > im.shape[0] - 8 + (4 if anim in ("attack", "scrap") else 0) or (anim == "idle" and ys.max() != BOT_ROW):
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
for (a_, f_, v_), (dn, hz, bend, h_, t_) in sorted(CUT_INFO.items(), key=lambda q: (q[0][2], q[0][1])):
    if a_ == "attack" and "--cut" in ARGV:
        print(f"{TAG} cut, view {v_:>3} frame {f_}: blade {dn:+.1f} deg below level, hand z {hz:.3f}, wrist bend {bend:.0f}; in the picture ({h_[0]:.1f}, {h_[1]:.1f}) -> ({t_[0]:.1f}, {t_[1]:.1f})")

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
sf_ = sorted(k[2] for k in cells if k[1] == "scrap")
if sf_:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_scrap.png"), np.concatenate([to_rgba(cells[("s", "scrap", f)]) for f in sf_], 1))
    save_rgba(os.path.join(OUT, "scrap_contact_3x.png"), big(rows_of([cellimg(("s", "scrap", f), FLOORS[(f // 5) % 2]) for f in sf_], 5), 3))
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs")), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=" + FLOORS[0], "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=300)
    print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
print(f"{TAG} done in {time.time() - T0:.0f}s -> {OUT}")
