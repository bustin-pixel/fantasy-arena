"""Turret -- the Engineer's gun emplacement, built as a real 3D object and ray-cast to hard pixels.

The pipeline is ./engineer.py's (itself from ../ogre/ogre.py): procedural parts -> posed per frame ->
ray-cast at KxK into 80x80 cells -> hard tone steps, overlap lines, one outline. Same brass, same amber.

WHAT IT IS  a squat brass gun turret: a brass dome with a short dark barrel in a brass mantlet, a lamp
on its crown, on a riveted brass collar, on a grey stone plinth (a block on two flared steps, seen
corner-on). It is a construct and it never moves.
  THE BASE NEVER TURNS. The plinth and the collar are one fixed object under one fixed camera and one
  fixed light: they are the same pixels in all eight facings. Only the HEAD (dome, mantlet, barrel,
  lamp) turns to face s, se, e, ne, n, nw, w, sw: eight real renders. Facing the camera or away from
  it the barrel is foreshortened (true perspective).

THE CLIPS  8 frames each; frame 0 of every clip is the still.
  idle    the head scans: a slow turn about a pixel and a half either way at the muzzle; the lamp
          burns amber, flares (4) and goes out (5, 6); a wisp of steam leaves the collar's vent (5-7).
  walk    it cannot walk: the walk strip IS the idle strip.
  attack  1 the head dips a hair. 2 steady. 3 FIRE: an amber flash at the muzzle, the barrel drives
          back into the dome, the head rocks back. 4 the top of the rock, embers. 5 the barrel runs
          out again, the head comes forward past level. 6 settles. 7 the still. No projectile is drawn.
  death   1 struck: the head jolts, sparks. 2 the dome jumps off its ring, the collar splits. 3, 4 the
          dome drops into the split collar and slumps over, the barrel drooping; scrap is thrown on to
          the steps; the plinth cracks. 5 settles. 6 = 7 the wreck. The corpse is frame 7.

RUN (from the game's root; about 15 s)
  blender -b --factory-startup -P tools/blender-sprites/engineer/turret.py
    [-- --quick | --dirs se,ne | --anims attack | --no-gif]
Writes engineer/out/turret: the 48 game files and the review sheets compare.png, eight.png, lineup.png,
corpses.png, all.gif (and _views/ per-clip sheets). Nothing is copied into the game.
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


from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", "turret")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
UNIT = "turret"
TAG = "[turret]"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = 24, 72  # the current turret's dome top and lowest row in the se still (outline rows)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front (the engineer's)
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
OUTLINE = "2b1307"       # the engineer's outline
RAMPS = {  # shadow, base, light, highlight
    "brass":   ("7d5a36", "a37c4c", "c19651", "e7c590"),     # the engineer's brass, exactly
    "brassdk": ("5b3f26", "7d5a36", "a37c4c", "a37c4c"),
    "stone":   ("332c3f", "4a4f5c", "6b6478", "98909f"),     # the current turret's own purple-grey stone
    "neck":    ("5b3f26", "7d5a36", "7d5a36", "7d5a36"),     # the ring the head turns on
    "stonehi": ("98909f", "98909f", "98909f", "98909f"),
    "joint":   ("2a2636", "332c3f", "453f52", "453f52"),     # masonry joints, cracks
    "barrel":  ("241f2e", "332c3f", "4a4f5c", "667080"),     # dark gun steel
    "gut":     ("17141f", "241f2e", "332c3f", "332c3f"),     # its insides, once it is broken open
    "bore":    ("17141f", "17141f", "17141f", "17141f"),
    "lampoff": ("5b3f26", "5b3f26", "5b3f26", "5b3f26"),
}
FX = {"amber": "f59e0b", "core": "fff0c4", "smoke": "8d97a6", "steam": "ded4b4"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_FX = {k: ci(v) for k, v in FX.items()}

# regions: (name, ramp, weight when voting for a pixel, t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("brass",   "brass",   1.3,  0.32, 0.82, 0.985, 2, True),
    ("brassdk", "brassdk", 1.4,  0.10, 0.70, 9.0, -1, True),
    ("neck",    "neck",    1.3,  0.20, 9.0, 9.0, -1, False),
    ("collar",  "brass",   1.3,  0.10, 0.72, 9.0, -1, True),     # the collar's box: top light, left face base, right face dark
    ("stone",   "stone",   1.0,  0.10, 0.715, 0.990, -1, True),    # treads light, left risers base, right risers dark
    ("stonehi", "stonehi", 1.2, 0, 9, 9, -1, False),               # the lit front edge of a tread
    ("joint",   "joint",   1.3,  0.10, 0.70, 9.0, -1, False),
    ("barrel",  "barrel",  1.4,  0.00, 0.50, 0.900, -1, False),
    ("gut",     "gut",     1.0,  0.10, 0.70, 9.0, -1, True),
    ("bore",    "bore",    1.8, 0, 9, 9, -1, False),
    ("lampoff", "lampoff", 2.5, 0, 9, 9, -1, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_T2 = np.array([r[5] for r in REGIONS])
REG_RIM = np.array([r[6] for r in REGIONS])
REG_CAST = np.array([r[7] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("bore", "lampoff", "stonehi") for r in REGIONS])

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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb, group, smooth, caster, m)
GROUPS = ["", "step1", "step2", "block", "gutg", "collar_l", "collar_r", "ring", "head", "mantlet", "barrel", "lamp",
          "scrap0", "scrap1", "scrap2", "scrap3", "scrap4", "scrap5"]


def part(name, geo, front, back=None, group="block", smooth=True, caster=True, center=None, m=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    c = V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front])
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name)
    PARTS.append(p)
    return p


def prism(poly0, poly1, z0, z1):
    """A straight-sided solid between two polygons (lists of (x, y)), one at z0 and one at z1."""
    n = len(poly0)
    V = [(x, y, z0) for x, y in poly0] + [(x, y, z1) for x, y in poly1]
    F = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        F.append((i, j, j + n, i + n))
    V2, F2 = list(V), []
    for f in F:                      # fan every face from its centre, so that part() can take it as triangles
        c = len(V2)
        V2.append(tuple(sum(V[k][a] for k in f) / len(f) for a in range(3)))
        for k in range(len(f)):
            F2.append((c, f[k], f[(k + 1) % len(f)]))
    return V2, F2


def diamond(h):
    """A square seen corner-on: half-diagonal h."""
    return [(h, 0.0), (0.0, h), (-h, 0.0), (0.0, -h)]


# --- the object, in units of about 46 px (the base is 1.0 across its diagonal). The plinth: two flared steps
# and a block, corner-on to the camera; the collar: a riveted brass box, built as two halves (they part when
# it dies); the head turns on a ring.
Z1, Z2, Z3, Z4 = 0.090, 0.180, float(arg("--z3", 0.420)), float(arg("--z4", 0.585))   # tops of: step 1, step 2, the block, the collar
H1, H2, H3, HC = (0.500, 0.496), (0.405, 0.401), (0.300, 0.297), (0.330, 0.326)          # half-diagonals, bottom and top
part("step1", prism(diamond(H1[0]), diamond(H1[1]), 0.0, Z1), "stone", group="step1", smooth=False, m="base")
part("step2", prism(diamond(H2[0]), diamond(H2[1]), Z1, Z2), "stone", group="step2", smooth=False, m="base")
part("block", prism(diamond(H3[0]), diamond(H3[1]), Z2, Z3), "stone", group="block", smooth=False, m="base")
part("gut", tube([(Z3, 0.150, 0.150), (Z4 - 0.03, 0.150, 0.150)], seg=10, sub=1), "gut", group="gutg", m="base", caster=False)
for _s, _n in ((1, "r"), (-1, "l")):
    _p0 = [(0.0, -HC[0]), (_s * HC[0], 0.0), (0.0, HC[0])]
    _p1 = [(0.0, -HC[1]), (_s * HC[1], 0.0), (0.0, HC[1])]
    part(f"collar_{_n}", prism(_p0, _p1, Z3, Z4), "collar", group=f"collar_{_n}", smooth=False, m=f"collar_{_n}")
ZH = Z4 + 0.060                                 # the head's pivot: the top of the ring it turns on
part("ring", tube([(Z4 - 0.01, 0.196, 0.196), (ZH + 0.004, 0.196, 0.196)], seg=20, sub=1), "neck", group="ring", m="ring", caster=False)

# ---- the head (origin = its pivot; it faces -Y): a dome, a mantlet, the barrel, a lamp on the crown
RD = float(arg("--rd", 0.192))
part("dome", tube([(0.000, RD - 0.006, RD - 0.006), (0.030, RD, RD), (0.085, RD - 0.012, RD - 0.012), (0.135, RD - 0.048, RD - 0.048),
                   (0.170, RD - 0.098, RD - 0.098), (0.186, 0.030, 0.030)], seg=24, sub=3), "brass", group="head", m="head")
B_EL = math.radians(4.0)                        # the barrel points a little above level
BAX = np.array([0.0, -math.cos(B_EL), math.sin(B_EL)])
B_ROOT, B_LEN, B_R = np.array([0.0, -0.085, 0.078]), float(arg("--blen", 0.375)), 0.050
part("mantlet", superellipsoid(0.185, 0.130, 0.160, 0.55, 0.6, U=14, V=8, c=(0.0, -0.150, 0.082)), "brassdk", group="mantlet", m="head",
     caster=False)
_rb = R4(aim((0, 0, 1), (0, -1, 0), BAX, (0, 0, 1)))
part("barrel", moved(tube([(0.0, B_R, B_R), (B_LEN - 0.060, B_R, B_R), (B_LEN - 0.055, B_R + 0.014, B_R + 0.014), (B_LEN, B_R + 0.014, B_R + 0.014)],
                          seg=12, sub=1), *B_ROOT, M=_rb[:3, :3]), "barrel", group="barrel", m="barrel", caster=False)
part("bore", moved(superellipsoid(0.090, 0.090, 0.012, U=10, V=4, c=(0.0, 0.0, B_LEN + 0.001)), *B_ROOT, M=_rb[:3, :3]), "bore",
     group="barrel", m="barrel", caster=False)
MUZZLE = B_ROOT + BAX * B_LEN
LAMP_C = np.array([0.0, 0.020, 0.196])
part("lamp", superellipsoid(0.060, 0.060, 0.052, U=8, V=6, c=tuple(LAMP_C)), "lampoff", group="lamp", m="head", caster=False)
LAMP_PT = LAMP_C + (0.0, 0.0, 0.012)
VENT_PT = np.array([0.0, 0.085, 0.165])                      # where the steam leaves: a vent behind the lamp (head space)

# ---- scrap: what is thrown on to the steps when it breaks (hidden in the collar until then)
SCRAP = [  # rest position, size, region, tumble (degrees about z, about x)
    # (x is for a head that falls to the picture's left: the scrap lies on the other side. Mirrored when it falls right.)
    ((0.300, -0.140, Z1 + 0.030), (0.120, 0.090, 0.050), "brass", (25, 20)),
    ((0.100, -0.330, Z1 + 0.028), (0.090, 0.070, 0.050), "brassdk", (70, -15)),
    ((0.420, -0.020, Z1 + 0.030), (0.070, 0.070, 0.060), "barrel", (10, 25)),
    ((0.170, -0.200, Z2 + 0.028), (0.100, 0.070, 0.050), "brass", (-55, 15)),
]
for _i, (_p, _sz, _rg, _tm) in enumerate(SCRAP):
    part(f"scrap{_i}", superellipsoid(_sz[0], _sz[1], _sz[2], 0.5, 0.5, U=8, V=4), _rg, group=f"scrap{_i}", m=f"scrap{_i}", caster=False)
PN = {p["name"]: i for i, p in enumerate(PARTS)}

# the combined index space
_off, _tris, _treg_f, _treg_b, _tpart = 0, [], [], [], []
for _i, _p in enumerate(PARTS):
    _p["off"] = _off
    _tris.append(_p["F"] + _off)
    _treg_f.append(_p["rf"])
    _treg_b.append(_p["rb"])
    _tpart.append(np.full(len(_p["F"]), _i))
    _off += len(_p["V"])
TRIS = np.concatenate(_tris)
TREG_F, TREG_B, TPART = np.concatenate(_treg_f), np.concatenate(_treg_b), np.concatenate(_tpart)
TGROUP = np.array([PARTS[i]["group"] for i in TPART])
TSMOOTH = np.array([PARTS[i]["smooth"] for i in TPART])
TRIS_LIST = [tuple(t) for t in TRIS.tolist()]
_cast_tris = np.nonzero(np.array([PARTS[i]["caster"] for i in TPART]))[0]
CAST_TRIS_LIST = [tuple(t) for t in TRIS[_cast_tris].tolist()]
NV_ALL = _off
REST = np.concatenate([p["V"] for p in PARTS])
BASEV = np.concatenate([np.full(len(p["V"]), p["m"] in ("base", "ring")) for p in PARTS])
TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)
CRACK = 0.0                  # 0..1: how far the plinth's cracks have run (set per frame, before the cast)


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_ARR[pidx]
    u = x - y                                    # runs along the left-front face ... (both are 0 at the near corner)
    v = x + y                                    # ... and along the right-front face
    def faces(ht):
        """The two faces the camera sees, of a corner-on square of half-diagonal ht: left-front, right-front."""
        return (-v > ht - 0.004), (u > ht - 0.004)

    # masonry: a course line round the block, staggered upright joints on its faces and on the steps' risers
    blk = names == "block"
    lf, rf = faces(H3[1])
    zc = Z2 + (Z3 - Z2) * 0.52
    reg[blk & (lf | rf) & (np.abs(z - zc) < 0.011)] = RI["joint"]
    for fc_, a_ in ((lf, u), (rf, v)):
        reg[blk & fc_ & (z < zc) & (np.abs(np.mod(a_ + 0.07, 0.28) - 0.14) < 0.022)] = RI["joint"]
        reg[blk & fc_ & (z > zc) & (np.abs(np.mod(a_ + 0.21, 0.28) - 0.14) < 0.022)] = RI["joint"]
    for nm_, ht_ in (("step1", H1[1]), ("step2", H2[1])):
        lf, rf = faces(ht_)
        for fc_, a_ in ((lf, u), (rf, v)):
            reg[(names == nm_) & fc_ & (np.abs(np.mod(a_ + 0.09, 0.30) - 0.15) < 0.022)] = RI["joint"]
        reg[(names == nm_) & (z > (Z1 if nm_ == "step1" else Z2) - 0.002) & (-v > ht_ - 0.034)] = RI["stonehi"]
    # the collar: a dark band along its foot and rivets under its top edge
    col = (names == "collar_l") | (names == "collar_r")
    lf, rf = faces(HC[1])
    reg[col & (lf | rf) & (z < Z3 + 0.036)] = RI["brassdk"]
    riv = col & (np.abs(z - (Z4 - 0.050)) < 0.017)
    for fc_, a_ in ((lf, u), (rf, v)):
        for c_ in (-0.215, -0.075, 0.075, 0.215):
            reg[riv & fc_ & (np.abs(a_ - c_) < 0.022)] = RI["brassdk"]
    reg[col & (np.abs(x) <= 0.004) & ~(lf | rf)] = RI["gut"]          # the cut faces, seen once it has split
    # the dome: a seam round its foot and a sight slit over the mantlet
    dome = names == "dome"
    reg[(names == "dome") & (z < 0.003) & (x * x + y * y < (RD - 0.02) ** 2)] = RI["gut"]        # its open underside, seen once it is off
    reg[(names == "ring") & (z > ZH + 0.002)] = RI["gut"]                                          # the hole it leaves
    # the barrel: a brass ring at the muzzle
    brl = names == "barrel"
    reg[brl & ((rest - B_ROOT) @ BAX > B_LEN - 0.052)] = RI["brass"]
    # cracks, once it is dying: they run down the block and across the steps from the top
    if CRACK > 0:
        zr = Z3 - (Z3 - 0.0) * CRACK * 1.05                              # the crack has come down to this height
        stone = np.isin(names, ("block", "step1", "step2"))
        c1 = np.abs(u - (-0.170 + 0.050 * np.sin(z * 34.0) + 0.9 * (Z3 - z) * 0.25)) < 0.013
        c2 = np.abs(v - (0.120 + 0.045 * np.sin(z * 41.0 + 1.3) - (Z3 - z) * 0.30)) < 0.013
        reg[stone & (z > zr) & (((y < 0) & (x <= 0.02) & c1) | ((y < 0) & (x >= -0.02) & c2))] = RI["joint"]
    return reg


# -------------------------------------------------------------------- poses ---
S_PX = float(arg("--scale", 46.5))       # px per unit: the base's diagonal is 1.0, so it comes out 48 px wide with its outline
AY = 0.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def slerp(R0, R1, t):
    """Between two 3x3 rotations, the short way."""
    q = Matrix(R0.tolist()).to_quaternion().slerp(Matrix(R1.tolist()).to_quaternion(), float(t))
    return np.array(q.to_matrix())


SCAN = float(arg("--scan", 4.5))          # degrees either way: about a pixel and a half at the muzzle
# which way the dome slumps when it dies: +1 to the picture's right (and towards the camera), -1 to its left
SLUMP = {0: 1.0, 45: 1.0, 90: 1.0, 135: 1.0, 180: -1.0, 225: -1.0, 270: -1.0, 315: -1.0}


def channels(anim, f, view_deg):
    f = int(f) % FRAMES
    ph = 2 * math.pi * f / FRAMES
    C = dict(yaw=0.0, rock=0.0, recoil=0.0, lamp=1, flash=0, steam=0, wreck=0.0, hop=0.0, split=0.0, scrap=0.0, crack=0.0, spark=0,
             slump=SLUMP[view_deg], jolt=(0.0, 0.0))
    if anim in ("idle", "walk"):
        # the head scans: a slow turn either way; the lamp flares on 4 and is out on 5 and 6; steam on 5-7
        C.update(yaw=SCAN * math.sin(ph), lamp=[1, 1, 1, 1, 2, 0, 0, 1][f], steam=[0, 0, 0, 0, 0, 1, 2, 3][f])
    elif anim == "attack":
        C.update(rock=[0, -2.0, -2.0, 4.0, 9.0, -2.5, 1.0, 0][f], recoil=[0, 0, 0, 0.045, 0.120, 0.055, 0.012, 0][f],
                 flash=[0, 0, 0, 1, 2, 0, 0, 0][f], lamp=[1, 1, 1, 2, 2, 1, 1, 1][f])
    elif anim == "death":
        if f == 0:
            return C
        C.update(wreck=[0, 0, 0.12, 0.50, 0.90, 1.04, 1.0, 1.0][f], hop=[0, 0.0, 0.085, 0.060, 0.0, 0, 0, 0][f],
                 rock=[0, 8.0, 14.0, 0, 0, 0, 0, 0][f], yaw=[0, 9.0, 14.0, 0, 0, 0, 0, 0][f],
                 split=[0, 0, 0.25, 0.65, 0.95, 1.05, 1.0, 1.0][f], scrap=[0, 0, 0.0, 0.40, 0.82, 1.0, 1.0, 1.0][f],
                 crack=[0, 0, 0.25, 0.6, 0.9, 1.0, 1.0, 1.0][f], spark=[0, 1, 2, 3, 4, 5, 0, 0][f],
                 lamp=[1, 2, 2, 0, 0, 0, 0, 0][f], recoil=[0, 0, 0.02, 0.05, 0.08, 0.09, 0.09, 0.09][f])
    return C


SPLIT_DEG, SPLIT_DROP = 0.0, 0.0
GUT_C = np.array([0.0, 0.0, (Z3 + Z4) / 2])


def pose(anim, f, view_deg, nohead=False):
    """-> dict: world vertex array, anchors and fx parameters for one frame. nohead: the head is taken away
    (far above the cell), for the base's reference picture."""
    C = channels(anim, f, view_deg)
    hs = C["slump"]
    # ---- the head: on its ring, turned to its facing; rocked about its own cross axis
    R0 = rot("z", view_deg + C["yaw"]) @ rot("x", -C["rock"])
    p0 = np.array([0.0, 0.0, ZH + C["hop"]])
    if C["wreck"] > 0:       # it goes over the side and comes to rest against the steps, on its side, the barrel in the air
        t = C["wreck"]
        up1 = unitv((hs * 0.55, -0.55, 0.50))                    # where the crown ends up pointing
        f1 = np.array([hs * 0.70, 0.50, 0.10])                   # ... and the barrel
        f1 = unitv(f1 - up1 * float(f1 @ up1))
        R1 = np.stack([np.cross(f1, up1) * -1.0, -f1, up1], axis=1)      # columns: the head's x, y, z axes (it faces -y)
        if np.linalg.det(R1) < 0:
            R1[:, 0] *= -1
        p1 = np.array([hs * 0.270, -0.250, 0.250])
        Rh = slerp(R0, R1, ease(min(t, 1.0)))
        if t > 1.0:          # the overshoot: it rocks a little further, then back
            Rh = np.array(Matrix.Rotation(math.radians((t - 1.0) * 60.0), 3, tuple(unitv(np.cross((0.0, 0.0, 1.0), up1))))) @ R1
        ph_ = lerp(p0, p1, ease(min(t, 1.0))) + (0.0, 0.0, 0.16 * math.sin(math.pi * min(t, 1.0)))
    else:
        Rh, ph_ = R0, p0
    H = T(ph_ + (C["jolt"][0], 0.0, C["jolt"][1] + (60.0 if nohead else 0.0))) @ R4(Rh)
    M = {"base": np.eye(4), "head": H, "barrel": H @ T(-BAX * C["recoil"]), "ring": T((0.0, 0.0, -0.030 * min(C["split"], 1.0)))}
    # ---- the collar's halves tip outwards about their outer feet and sink a little
    sp = C["split"]
    for n_, sgn in (("r", 1.0), ("l", -1.0)):
        piv = np.array([sgn * HC[0] * 0.80, 0.0, Z3])
        M[f"collar_{n_}"] = T((sgn * 0.024 * sp, 0.0, -(0.012 if sgn > 0 else 0.0) * sp)) @ T(piv) @ R4(rot("y", sgn * SPLIT_DEG * sp) @ rot("x", sgn * 5.0 * sp)) @ T(-piv)
    # ---- scrap: thrown from inside the collar to where it lies
    sc = C["scrap"]
    for i, (p_, sz_, rg_, tm_) in enumerate(SCRAP):
        if sc <= 0:
            M[f"scrap{i}"] = T(GUT_C) @ R4(np.eye(3) * 0.3)          # hidden inside the collar
        else:
            u_ = ease(min(sc * (1.0 + 0.12 * (i % 3)), 1.0))
            p_ = np.array(p_) * (-hs, 1.0, 1.0)
            q = lerp(GUT_C + (0, 0, 0.10), p_, u_) + (0.0, 0.0, 0.26 * math.sin(math.pi * u_) * (1 - 0.5 * u_))
            M[f"scrap{i}"] = T(q) @ R4(rot("z", tm_[0] + 200.0 * (1 - u_)) @ rot("x", tm_[1] + 160.0 * (1 - u_)) * (0.55 + 0.45 * min(1.0, sc * 3)))
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        Vr = xform(M[p["m"]], p["V"])
        if p["m"] not in ("base", "ring"):
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = Vr
    return dict(view=view_deg, W=W, C=C, H=H, M=M, muzzle=xform(M["barrel"], MUZZLE), gun_dir=H[:3, :3] @ BAX,
                gun_up=H[:3, :3] @ np.array([0.0, 0.0, 1.0]), lamp=xform(H, LAMP_PT), head_up=H[:3, :3] @ np.array([0.0, 0.0, 1.0]))


# the whole object is seated once: the base's nearest corner on the ground row. Nothing else ever moves it.
AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, 45)["W"][BASEV] @ UPV).min())
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell:
    cov, reg (winning region, -1 none), nrm, dep, pos, shad, grp."""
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
    hitm = idx >= 0
    hi = np.nonzero(hitm)[0]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tri = TRIS[idx[hi]]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    gn = np.cross(P1 - P0, P2 - P0)
    gl = np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    gn = gn / gl
    # smooth vertex normals (area weighted, per part: parts do not share vertices)
    fn_all = np.cross(W[TRIS[:, 1]] - W[TRIS[:, 0]], W[TRIS[:, 2]] - W[TRIS[:, 0]])
    vn = np.zeros((NV_ALL, 3))
    for k in range(3):
        np.add.at(vn, TRIS[:, k], fn_all)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    # barycentric weights
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    sn = vn[tri[:, 0]] * b0[:, None] + vn[tri[:, 1]] * b1[:, None] + vn[tri[:, 2]] * b2[:, None]
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    sn = np.where(TSMOOTH[idx[hi]][:, None], sn, gn)
    backf = (gn @ VIEW) < 0
    sn = np.where(((sn @ VIEW) < 0)[:, None] & ~backf[:, None], sn - 2 * (sn @ VIEW)[:, None] * VIEW * 0.5, sn)
    sn[backf] *= -1
    reg = np.where(backf, TREG_B[idx[hi]], TREG_F[idx[hi]])
    reg = decals(TPART[idx[hi]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None], reg)
    # cast shadows of the big forms, towards the key
    gnf = np.where(backf[:, None], -gn, gn)
    so = loc + gnf * 0.006 + KEY * 0.004
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    for q, o in enumerate(so.tolist()):
        shadow[q] = src(o, _KEY, 2.5)[0] is not None

    def full(vals, fill, dtype, tail=()):
        a = np.full((h * w,) + tail, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

    Rg = full(reg, -1, np.int64)
    counts = np.stack([(Rg == r).sum(-1) for r in range(NREG)], -1)
    cov = (Rg >= 0).mean(-1)
    win = (counts * REG_W).argmax(-1)
    sel = Rg == win[..., None]
    ns = np.maximum(sel.sum(-1), 1)
    nrm = (full(sn, 0.0, np.float64, (3,)) * sel[..., None]).sum(2)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
    dep = (full(dist[hi], 0.0, np.float64) * sel).sum(-1) / ns
    pos = (full(loc, 0.0, np.float64, (3,)) * sel[..., None]).sum(2) / ns[..., None]
    shad = (full(shadow, False, bool) * sel).sum(-1) / ns
    grp = full(TGROUP[idx[hi]], 0, np.int64)
    gsel = np.where(sel, grp, -1).max(-1)                      # the group of the winning region's samples

    def place(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, np.float64), reg=place(np.where(cov > 0, win, -1), -1, np.int64),
                counts=place(counts, 0, np.int64, (NREG,)),
                nrm=place(nrm, 0.0, np.float64, (3,)), dep=place(np.where(cov > 0, dep, 99.0), 99.0, np.float64),
                pos=place(pos, 0.0, np.float64, (3,)), shad=place(shad, 0.0, np.float64),
                grp=place(np.maximum(gsel, 0), 0, np.int64))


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


LINE_GAP = 0.050
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to become line; 9 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


_gap("head", "mantlet", 9.0)
_gap("head", "lamp", 9.0)
_gap("head", "ring", 9.0)
_gap("mantlet", "barrel", 0.030)
_gap("head", "barrel", 0.030)
_gap("collar_l", "collar_r", 0.030)
_gap("step1", "step2", 9.0)
_gap("step2", "block", 9.0)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
STATIC = None                # (buffers, state, image, rim) of the base with no head on it: see shade()
BASE_G = np.array([g in ("step1", "step2", "block", "collar_l", "collar_r", "ring") for g in GROUPS])
COLLAR_G = np.array([g in ("collar_l", "collar_r") for g in GROUPS])


def fx_layer(P, B=None, solid=None):
    """Muzzle flash (a small 3D star that foreshortens with the barrel), embers, sparks of the death, steam.
    -> int8 map: 0 nothing, 1 amber, 2 white core, 3 smoke, 4 steam."""
    C = P["C"]
    out = np.zeros((CELL, CELL), dtype=np.int8)
    m, a, u = np.array(P["muzzle"], dtype=float), unitv(P["gun_dir"]), unitv(P["gun_up"])
    w = np.cross(a, u)
    px = 1.0 / S_PX

    def put(p, t, front=False):
        x_, y_ = project(p)
        x, y = int(math.floor(x_)), int(math.floor(y_))
        if not (3 <= x < CELL - 3 and 3 <= y <= BOT_ROW):
            return
        if not front and solid is not None and solid[y, x] and (6.0 - p @ VIEW) > B["dep"][y, x] + 0.010:
            return                      # behind the turret
        if out[y, x] == 0 or t in (1, 2):
            out[y, x] = max(out[y, x], t) if t in (1, 2) else t

    def ring(an):
        return u * math.cos(math.radians(an)) + w * math.sin(math.radians(an))

    k = C["flash"]
    if k == 1:
        for s_ in np.arange(0.0, 8.1, 0.5):                    # the tongue: 8 px long
            for r_ in np.arange(0.0, 2.1 if s_ < 3.5 else (1.1 if s_ < 6.0 else 0.6), 0.5):
                for an in range(0, 360, 45):
                    put(m + a * s_ * px + ring(an) * r_ * px, 2 if (s_ < 4.2 and r_ < 0.9) else 1)
        for an in range(0, 360, 60):                           # six short rays about the muzzle, 3 px
            for r_ in np.arange(1.0, 4.6, 0.5):
                put(m + a * 1.0 * px + ring(an + 30) * r_ * px, 1)
    elif k == 2:
        for s_, an, r_ in ((2.0, 20, 1.2), (4.5, 140, 2.2), (6.5, 260, 1.5), (3.5, 320, 2.8)):   # embers, still near the muzzle
            put(m + a * s_ * px + ring(an) * r_ * px, 1)
        for s_, h_ in ((0.5, 1.5), (1.5, 2.5), (0.5, 2.5)):     # a wisp of smoke over the muzzle
            put(m + a * s_ * px + np.array([0.0, 0.0, h_ * px / math.cos(ELEV)]), 3)
    k = C["steam"]
    if k:                    # a wisp from the vent behind the lamp: it rises, drifts and thins
        vp = xform(P["H"], VENT_PT)
        for dx, dz, t_ in {1: ((0, 1, 4), (0, 2, 4)), 2: ((0, 3, 4), (1, 4, 4), (1, 5, 4)), 3: ((1, 6, 3), (2, 8, 3))}[k]:
            put(vp + np.array([dx * px, 0.0, dz * px / math.cos(ELEV)]), t_, front=True)
    k = C["spark"]
    if k:                    # the death: sparks thrown out from the collar, wider every frame; smoke at the end
        c0 = np.array([0.0, -0.05, Z4 + 0.02])
        n_, rad = {1: (5, 0.10), 2: (9, 0.20), 3: (9, 0.30), 4: (6, 0.36), 5: (3, 0.40)}[k]
        for i in range(n_):
            an, el = 360.0 * hash1(i * 3 + 1) + 40.0 * k, 0.9 * hash1(i * 7 + 2) + 0.15
            r_ = rad * (0.65 + 0.35 * hash1(i * 5 + k))
            p = c0 + np.array([math.cos(math.radians(an)) * math.cos(el) * r_, math.sin(math.radians(an)) * math.cos(el) * r_ * 0.7 - 0.05,
                               math.sin(el) * r_ * (1.0 if k < 4 else 0.6)])
            put(p, 2 if (i % 3 == 0 and k < 4) else 1, front=True)
        if k >= 4:
            for dx, dz in (((0, 3), (1, 4), (0, 5), (1, 7)) if k == 4 else ((1, 7), (1, 9))):
                put(c0 + np.array([dx * px, 0.0, dz * px / math.cos(ELEV)]), 3, front=True)
    return out


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    for _ in range(2):       # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    r = np.maximum(reg, 0)

    # ---- tone: hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, -9.0, v)
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1) + (lit > t2)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        lo = np.choose(pt, [np.full(t0.shape, -99.0), t0, t1, t2])
        hi = np.choose(pt, [t0, t1, t2, np.full(t0.shape, 99.0)])
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST)
        tone = np.where(keep, pt, tone)
    tone = np.where(FLAT[r], 1, tone)
    for _ in range(2):       # tone islands of one pixel join their neighbours
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (4,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(4):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)
    open_u = ~shifted(solid, 1, 0, False)
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], rimt[rim]]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT
    # ---- THE BASE NEVER CHANGES: wherever this frame shows the same piece of the plinth, collar or ring as the
    # head-less reference does (same part, same paint, same shadow, no line or rim of the head's making), the
    # pixel IS the reference's. So the base is the same pixels in every facing and every frame it stands whole.
    if STATIC is not None:
        sb, ss, si, srim = STATIC
        ok = (BASE_G[g] & (g == sb["grp"]) & solid & ss["solid"] & (reg == ss["reg"]) & ~line & ~ss["line"] & (rim == srim)
              & ((B["shad"] > 0.5) == (sb["shad"] > 0.5)))
        if C["split"] > 0:
            ok &= ~COLLAR_G[g] & (g != GROUPS.index("ring"))
        img[ok] = si[ok]

    def seen(pt, tol=0.035):
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
            return None
        return (ix, iy) if (6.0 - pt @ VIEW) < B["dep"][iy, ix] + tol else None

    # ---- the outline over everything; then the lamp and the effects
    fl = fx_layer(P, B, solid)
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    gl = np.zeros(solid.shape, dtype=np.int8)
    if C["lamp"] and P["head_up"] @ VIEW > 0.0:
        lp = seen(P["lamp"], tol=0.06)
        if lp is not None:           # the lamp on the crown: amber while it burns; when it flares, a white centre and a 1 px halo
            lx, ly = lp
            gl[ly, lx] = 1
            if C["lamp"] == 2:
                for dy, dx in N4:
                    if 3 <= lx + dx < CELL - 3 and 3 <= ly + dy < BOT_ROW:
                        gl[ly + dy, lx + dx] = 1
                gl[ly, lx] = 2
    img[gl == 1] = C_FX["amber"]
    img[gl == 2] = C_FX["core"]
    for k, name in ((1, "amber"), (2, "core"), (3, "smoke"), (4, "steam")):
        img[fl == k] = C_FX[name]
    img[:1, :] = -1
    img[-1:, :] = -1
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fl[..., None] / 4.0, gl[..., None] / 2.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, rim=rim), ref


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
cells, refs, raw_diff, muz_px = {}, {}, {}, {}
_Pb = pose("idle", 0, 0, nohead=True)
_Pb["C"] = dict(_Pb["C"], lamp=0)
_Bb = cast(_Pb["W"])
_ib, _sb, _ = shade(_Bb, _Pb, None)
STATIC = (_Bb, _sb, _ib, _sb["rim"])
RENDER_ANIMS = [a for a in ANIMS if a != "walk"]
for dname, deg in DIRS:
    for anim in (["idle"] if QUICK else RENDER_ANIMS):
        loop = anim == "idle" and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            CRACK = P["C"]["crack"]
            bufs[f] = (cast(P["W"]), P)
            muz_px[(dname, anim, f)] = project(P["muzzle"])
        CRACK = 0.0
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
if not QUICK:
    for dname, _ in DIRS:
        for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
            if (dname, anim, f) in cells:
                if f == 0:
                    raw_diff[(dname, anim)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]
        if "walk" in ANIMS:                                # it cannot walk: the walk IS the idle
            for f in range(FRAMES):
                cells[(dname, "walk", f)] = cells[(dname, "idle", f)].copy()
                refs[(dname, "walk", f)] = refs[(dname, "idle", f)]

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
if not PARTIAL:
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"{TAG} alpha values in the cells: {alphas}")
CURRENT = {"se": ((24, 72), (16, 63)), "ne": ((21, 72), (15, 61))}     # the sprite the game has now: rows, columns (measured)
for d_, _ in DIRS:
    im = cells[(d_, "idle", 0)]
    ys, xs = np.nonzero(im >= 0)
    cu_ = CURRENT.get(d_)
    print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px; muzzle at "
          f"({muz_px[(d_, 'idle', 0)][0]:.0f},{muz_px[(d_, 'idle', 0)][1]:.0f})"
          + (f"; the current sprite: rows {cu_[0][0]}..{cu_[0][1]} = {cu_[0][1] - cu_[0][0] + 1}, cols {cu_[1][0]}..{cu_[1][1]} = {cu_[1][1] - cu_[1][0] + 1}" if cu_ else ""))
# ---- the base never turns: how many pixels of the lower part of the cell (the plinth, below the collar's top) differ between the stills
if len(DIRS) > 1:
    ycut = int(project(np.array([0.0, -HC[1], Z4]))[1]) + 1         # the row of the collar's near top corner: below it nothing of the head shows ...
    st0 = cells[(DIRS[0][0], "idle", 0)]
    print(f"{TAG} base: rows {ycut}..{BOT_ROW} (below the collar's top edge) of each still against the {DIRS[0][0]} still, pixels that differ: "
          + ", ".join(f"{d}: {int((cells[(d, 'idle', 0)][ycut:] != st0[ycut:]).sum())}" for d, _ in DIRS[1:])
          + "  (... except a barrel that points at the camera, which hangs over it)")
    if not QUICK:
        print(f"{TAG} base in motion: the same rows, idle frames against idle 0 / attack frames against attack 0, most pixels that differ in any frame: "
              + ", ".join(f"{d}: {max(int((cells[(d, 'idle', f)][ycut:] != cells[(d, 'idle', 0)][ycut:]).sum()) for f in range(FRAMES))}"
                          + (f"/{max(int((cells[(d, 'attack', f)][ycut:] != cells[(d, 'attack', 0)][ycut:]).sum()) for f in range(FRAMES))}" if (d, 'attack', 0) in cells else "")
                          for d, _ in DIRS))
for dname, _ in DIRS:
    if QUICK:
        continue
    st = cells[(dname, "idle", 0)]
    bits = []
    for anim, f in (("walk", 0), ("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
        if (dname, anim, f) in cells:
            bits.append(f"{anim} {f}: {int((cells[(dname, anim, f)] != st).sum())}")
    if (dname, "death", FRAMES - 1) in cells:
        bits.append(f"death 6 vs 7: {int((cells[(dname, 'death', FRAMES - 2)] != cells[(dname, 'death', FRAMES - 1)]).sum())}")
    if (dname, "attack", 3) in cells:
        bits.append(f"flash px on attack 3: {int((cells[(dname, 'attack', 3)] == C_FX['amber']).sum())} amber; muzzle on 2/3/4: "
                    + " ".join(f"({muz_px[(dname, 'attack', f)][0]:.0f},{muz_px[(dname, 'attack', f)][1]:.0f})" for f in (2, 3, 4)))
    print(f"[pop] {dname:>2}: pixels that differ from the still -- " + ", ".join(bits)
          + (f" (attack 0 before it was made the still itself: {raw_diff.get((dname, 'attack'), 0)})" if (dname, 'attack') in raw_diff else ""))
worst = (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if m < worst[0]:
        worst = (int(m), f"{dname} {anim} frame {f}")
    if m < 3 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
print(f"{TAG} smallest cell margin (left, right, top) anywhere: {worst[0]} px ({worst[1]})")


def flicker(dname, anim):
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))
        print(f"[steps]   {anim:6s} pixels changed, frame to frame ({DIRS[0][0]}): " + " ".join(
            str(int((cells[(DIRS[0][0], anim, t)] != cells[(DIRS[0][0], anim, (t + 1) % FRAMES)]).sum())) for t in range(FRAMES if anim in ("idle", "walk") else FRAMES - 1)))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: all 8 frames, enlarged, on dark
        if a == "walk":
            continue
        fr = [flat(to_rgba(cells[(dname, a, f)]), BG_DARK)[12:78, 6:74] for f in range(FRAMES)]
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), np.concatenate([big(np.concatenate(fr[:4], 1), 4), big(np.concatenate(fr[4:], 1), 4)], 0))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
ORDER = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
if all(have(d) for d in COMPASS):
    bands = [big(np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[12:78, 10:70] for d in COMPASS], 1), 4) for bg in (BG_DARK, BG_SAND)]
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[12:78, 10:70] for d in COMPASS], 1) for bg in (BG_DARK, BG_SAND)], 0))
    if not QUICK:
        for a in done_anims:
            if a == "walk":
                continue
            rows_ = [np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_DARK)[10:78, 6:74] for f in range(FRAMES)], 1) for d in ORDER]
            save_rgba(os.path.join(VIEWS, f"all_{a}_2x.png"), big(np.concatenate(rows_, 0), 2))
            rows_ = [np.concatenate([flat(to_rgba(cells[(d, a, f)]), BG_SAND)[10:78, 6:74] for f in range(FRAMES)], 1) for d in ORDER]
            save_rgba(os.path.join(VIEWS, f"all_{a}_1x.png"), np.concatenate(rows_, 0))
if have("se") and have("ne"):
    cur = [load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")]
    new = [to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")]
    bands = [big(np.concatenate([flat(c, bg)[12:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1), 4) for bg in (BG_DARK, BG_SAND)]
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[12:78, 8:72] for c in (cur[0], new[0], cur[1], new[1])], 1) for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    # lineup.png: beside the Engineer (from ./out/engineer) and the reworked units' se stills in the game (read only)
    bl = os.path.join(PIX, "blender")
    line_ = [("knight", os.path.join(bl, "knight_se.png")), ("engineer", os.path.join(HERE, "out", "engineer", "engineer_se.png")), ("turret", None),
             ("orc", os.path.join(bl, "orc_se.png")), ("ogre", os.path.join(bl, "ogre_se.png"))]
    got_ = [(n_, to_rgba(cells[("se", "idle", 0)]) if p_ is None else load_rgba(p_)) for n_, p_ in line_ if p_ is None or os.path.exists(p_)]
    print(f"{TAG} lineup:", ", ".join(n_ for n_, _ in got_))
    bands = [big(np.concatenate([flat(c, bg)[10:78, 10:72] for _, c in got_], 1), 4) for bg in (BG_DARK, BG_SAND)]
    one_ = np.concatenate([np.concatenate([flat(c, bg)[10:78, 10:72] for _, c in got_], 1) for bg in (BG_DARK, BG_SAND)], 0)
    pad_ = np.zeros((one_.shape[0], bands[0].shape[1] - one_.shape[1], 4), np.uint8)
    pad_[..., :3] = hex_rgb(BG_DARK)
    pad_[..., 3] = 255
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate(bands + [np.concatenate([one_, pad_], 1)], 0))      # 4x on dark, 4x on sand, then 1x
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = [big(np.concatenate([flat(to_rgba(cells[(d, "death", FRAMES - 1)]), bg)[18:78, 8:72] for d in COMPASS], 1), 3) for bg in (BG_DARK, BG_SAND)]
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.join(HERE, "gif.cjs")
    for what, cmd in (
            ("all.gif", ["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                         "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT]),
            ("attack.gif", ["node", gif_, os.path.join(OUT, "attack.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=4",
                            "--bg=" + BG_DARK, "--dirs=nw,n,ne,w,-,e,sw,s,se", "--anims=attack", "--grid=3", OUT])):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            print(f"{TAG} {what}:", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"{TAG} {what} failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
