"""Forge Sentry -- a squat brass boiler on three bowed iron legs, with one eye and a gun. A ranged monster of the Deep Forge.

Started as a copy of ../engineer/turret.py (which, unchanged, redraws the game's turret byte for byte: 48 files of 48).
The camera, the light, the ray caster, the hard steps, the overlap lines, the one outline and the export are that script's.
The body is new and nothing of the turret is in it: no plinth, no turning dome; it has legs, a drum and an eye.

WHAT IT IS  a bulged brass drum between two iron bands, rivets round its belly, an iron boiler door on its back; three short
bowed iron legs with flat feet (two in front, one behind); a low brass dome of a head with ONE amber eye under a heavy iron
brow; a short thick iron cannon with a brass muzzle ring on its RIGHT side, held level, a dull ember in the bore; a
crooked little chimney with a loose lid at the back left.

UNITS  1 model unit = 1 pixel. X = side (+X is its LEFT), -Y = front, Z = up; the origin is the ground under its middle.
SMALL MARKS (the rivets, the eye) are stamps: their shape is taken from the still, once per view, and rides the body.

CLIPS  8 frames each; frame 0 of idle and attack is the still.
  idle    it hums: the head rides up a pixel, the eye narrows and opens a little, the chimney's lid taps.
  walk    a heavy waddle: one leg at a time (right front, left front, hind), the drum leaning away from the leg that lifts.
  attack  1, 2 the eye narrows, the barrel draws back into its sleeve; 3 it jumps out, a small flash; 4 the kick rocks it back
          on its hind leg; 5, 6 it settles; 7 the still. No projectile is drawn.
  walk_attack  the attack frame for frame, with a short waddle under it, a pixel lower where the walk dips: see walk_under().
  death   1 struck; 2 the eye goes out, the left front leg gives; 3, 4 it topples on to its left side; 5 it bounces, the head
          springs open on its hinge; 6 = 7 the corpse.
  enter   sentry_s_crate.png, 18 frames of 112 x 112, anchor (56, 104), and sentry_crate_open.png: see THE CRATE.

RUN (from the game's root):  forge_sentry/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --out DIR]
Writes forge_sentry/out: the 56 game files, enter/, the review sheets. Nothing goes into the game.
"""

import math
import os
import subprocess
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
QUICK = "--quick" in ARGV
ENTER_ONLY = "--enter" in ARGV
UNIT = "sentry"
TAG = "[sentry]"
LINE_UP, GIF_ANIMS = ("turret", "knight", "ogre"), "idle,walk,attack,walk_attack,death"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the centre line: between pixel columns 39 and 40
BOT_ROW = 72              # the feet row (the outline's lowest row)
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "walk_attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front (the roster's)
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)
S_PX = 1.0                # px per unit: the model is built in pixels
PXZ = 1.0 / math.cos(ELEV)    # one picture row of height, in model units
DIST = 300.0              # how far away the rays start


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
OUTLINE = "17110f"
RAMPS = {  # deep shade, shade, base, light, the narrow highlight
    "brass":   ("4d371c", "8a6a3d", "b88d4c", "e3b765", "f8dfa0"),
    "brassdk": ("3a2915", "5f4626", "8a6a3d", "b88d4c", "e3b765"),
    "iron":    ("2a2830", "4a4650", "6d6977", "9b97a6", "cbc8d4"),
    "irondk":  ("1f1d25", "2a2830", "4a4650", "6d6977", "9b97a6"),
    "gut":     ("120f12", "120f12", "2a2830", "2a2830", "2a2830"),
    "eye":     ("b45309", "b45309", "f59e0b", "f59e0b", "f59e0b"),
    "ember":   ("7c2d12", "7c2d12", "7c2d12", "7c2d12", "7c2d12"),
    "wood":    ("2a1b14", "4a3121", "6a4830", "8c6543", "a98257"),
    "wooddk":  ("1f1410", "2a1b14", "4a3121", "4a3121", "4a3121"),
    "stencil": ("8c6543", "a98257", "cdb48a", "cdb48a", "cdb48a"),
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_HEART, C_AMBER, C_AMBER_D, C_EMBER = ci("fff6d0"), ci("f59e0b"), ci("b45309"), ci("7c2d12")
C_LID, C_SLIT = ci("4a4650"), ci("17110f")
C_RIVET, C_RIVET_HI = ci("4d371c"), ci("f8dfa0")
C_SMOKE = ci("9b97a6")

# regions: (name, ramp, weight when voting for a pixel, t0 .. t3 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("brass",   "brass",   1.0, 0.04, 0.45, 0.82, 0.972, 2, True),
    ("belly",   "brass",   1.0, -0.12, 0.33, 0.58, 0.675, 2, True),      # the drum's wall: never lit from above, so its highlight comes sooner
    ("brassdk", "brassdk", 1.2, -0.12, 0.34, 0.66, 0.90, -1, True),
    ("ringb",   "brass",   1.5, -0.10, 0.20, 0.50, 0.80, -1, False),     # the muzzle ring
    ("iron",    "iron",    1.0, -0.06, 0.34, 0.72, 0.93, 2, True),
    ("bandi",   "iron",    1.3, 0.05, 0.42, 0.63, 0.92, -1, False),     # the iron bands round the drum
    ("irondk",  "irondk",  1.1, -0.10, 0.25, 0.60, 0.90, -1, False),
    ("gut",     "gut",     1.0,  0.30, 0.60, 9.0, 9.0, -1, False),
    ("eye",     "eye",     1.8, -0.20, 0.05, 9.0, 9.0, -1, False),
    ("ember",   "ember",   1.6,  0.00, 0.50, 9.0, 9.0, -1, False),
    ("wood",    "wood",    1.0, -0.05, 0.30, 0.70, 9.0, -1, True),
    ("wooddk",  "wooddk",  1.2, -0.05, 0.30, 0.70, 9.0, -1, False),
    ("bandw",   "iron",    1.2,  0.00, 0.40, 0.70, 9.0, -1, False),      # the crate's iron
    ("stencil", "stencil", 1.1, -0.05, 0.30, 9.0, 9.0, -1, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T = np.array([r[3:7] for r in REGIONS])                             # (NREG, 4)
REG_RIM = np.array([r[7] for r in REGIONS])
REG_CAST = np.array([r[8] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
NT = 5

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
GROUPS = ["", "drum", "head", "brow", "eye", "chim", "lid", "mount", "barrel", "legR", "legL", "legH", "footR", "footL", "footH", "crate", "crateF", "crateL", "crateR",
          "crateB", "lidw", "pieceL", "pieceR"]


def part(name, geo, front, back=None, group="drum", smooth=True, caster=True, center=None, m=None):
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


def box(x0, x1, y0, y1, z0, z1):
    """A box, each face cut into quarters from its middle (so that part() can take it as triangles)."""
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = []
    for a, b, c, d in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        m = len(V)
        V.append(tuple(sum(V[k][a_] for k in (a, b, c, d)) / 4 for a_ in range(3)))
        F += [(m, a, b), (m, b, c), (m, c, d), (m, d, a)]
    return V, F


# ---- the drum: a boiler, a little fatter in the belly, its shoulder bevelled; two iron bands stand proud of it
DR, Z0, Z1 = 11.9, 11.0, 29.5
part("drum", tube([(Z0, DR - 2.6, DR - 2.6), (Z0 + 1.6, DR - 0.8, DR - 0.8), (Z0 + 6, DR + 0.35, DR + 0.35), (Z0 + 12.5, DR + 0.35, DR + 0.35), (Z1 - 2.0, DR - 0.6, DR - 0.6),
                   (Z1, DR - 2.4, DR - 2.4)], seg=36, sub=2), "belly", group="drum", m="body")
for _n, _z in (("b0", Z0 + 1.6), ("b1", Z1 - 4.4)):
    part(_n, loft([ring(_z, DR + 0.2, DR + 0.2, seg=36), ring(_z + 0.4, DR + 0.95, DR + 0.95, seg=36), ring(_z + 2.2, DR + 0.95, DR + 0.95, seg=36), ring(_z + 2.6, DR + 0.2, DR + 0.2, seg=36)],
                  caps=(False, False)), "bandi", group="drum", m="body", center=(0, 0, _z + 1.3))
# the boiler door on its back: an iron plate with two slots
part("door", superellipsoid(10.6, 2.4, 9.6, 0.35, 0.35, U=16, V=8, c=(0.0, DR + 0.2, Z0 + 9.6)), "iron", group="drum", m="body", caster=False)

# ---- the head: a low dome on the drum's top; one eye under a heavy brow. It opens on a hinge at its back (death)
HR = 8.9
part("neck", tube([(Z1 - 0.5, 7.4, 7.4), (Z1 + 0.6, 7.4, 7.4)], seg=20, sub=1), "gut", group="drum", m="body", caster=False)
part("dome", tube([(Z1 + 0.3, HR, HR), (Z1 + 2.2, HR + 0.15, HR + 0.15), (Z1 + 5.6, HR - 1.7, HR - 1.7), (Z1 + 8.0, HR - 4.6, HR - 4.6), (Z1 + 9.0, 1.2, 1.2)], seg=28, sub=3), "brass", "gut",
     group="head", m="head")
E_C = np.array([0.0, -8.9, Z1 + 3.4])
ER = 3.7
part("socket", superellipsoid(9.4, 3.0, 8.0, 0.8, 0.8, U=16, V=8, c=(0.0, -7.6, Z1 + 3.9)), "irondk", group="head", m="head", caster=False)
part("eye", superellipsoid(2 * ER, 3.0, 2 * ER, 1.0, 1.0, U=20, V=10, c=tuple(E_C)), "eye", group="eye", m="head", caster=False)
BROW_R = 4.6                                 # a hood: an arch of iron over the eye, thick in the middle, its ends drawn down on either side
part("brow", moved(sweep([(BROW_R * 1.08 * math.cos(math.radians(a_)), -0.8 * math.sin(math.radians(a_)), BROW_R * math.sin(math.radians(a_))) for a_ in range(4, 185, 15)],
                         lambda t: 1.0 + 0.8 * math.sin(math.pi * t), seg=10, up=(0, 1, 0.001)), 0.0, -7.9, Z1 + 3.7, M=rot("x", 24.0)), "iron", group="brow", m="head", caster=False)

part("collar", loft([ring(Z1 - 0.6, 9.2, 9.2, seg=30), ring(Z1 - 0.3, 9.9, 9.9, seg=30), ring(Z1 + 1.0, 9.9, 9.9, seg=30), ring(Z1 + 1.3, 8.6, 8.6, seg=30)], caps=(False, False)),
     "bandi", group="drum", m="body", center=(0, 0, Z1 + 0.3), caster=False)

# ---- the cannon: a trunnion out of its right side, a fat sleeve, the barrel sliding in it, a brass ring at the muzzle
G_C = np.array([-15.6, 0.0, Z0 + 12.2])
part("trunnion", moved(tube([(0.0, 3.8, 3.8), (6.6, 3.8, 3.8)], seg=14, sub=1), -9.6, G_C[1], G_C[2], M=rot("y", -90.0)), "irondk", group="mount", m="body", caster=False)
_fwd = rot("x", 90.0)                       # +Z of a tube -> -Y, straight ahead
part("sleeve", moved(tube([(-6.6, 3.4, 3.4), (-5.4, 4.6, 4.6), (4.6, 4.6, 4.6), (5.0, 5.2, 5.2), (7.2, 5.2, 5.2)], seg=18, sub=1), *G_C, M=_fwd), "iron", group="mount", m="gun", caster=False)
B_TIP = 18.6
part("barrel", moved(tube([(2.0, 3.7, 3.7), (B_TIP - 0.6, 3.7, 3.7)], seg=16, sub=1), *G_C, M=_fwd), "iron", group="barrel", m="barrel", caster=False)
part("muzzle", moved(tube([(B_TIP - 4.2, 4.0, 4.0), (B_TIP - 3.8, 4.9, 4.9), (B_TIP - 0.4, 4.9, 4.9), (B_TIP, 4.3, 4.3)], seg=18, sub=1), *G_C, M=_fwd), "ringb", group="barrel", m="barrel",
     caster=False)
part("bore", moved(tube([(B_TIP - 0.2, 3.0, 3.0), (B_TIP + 0.25, 3.0, 3.0)], seg=14, sub=1), *G_C, M=_fwd), "gut", group="barrel", m="barrel", caster=False)
part("coal", moved(tube([(B_TIP + 0.2, 1.6, 1.6), (B_TIP + 0.4, 1.6, 1.6)], seg=10, sub=1), *G_C, M=_fwd), "ember", group="barrel", m="barrel", caster=False)
MUZZLE = G_C + (0.0, -B_TIP - 0.4, 0.0)

# ---- the chimney: a crooked pipe out of the drum's shoulder at the back left, a loose lid on it
part("chim", sweep([(6.6, 6.4, Z1 - 3.0), (6.8, 6.6, Z1 + 0.5), (8.0, 7.4, Z1 + 2.4), (10.0, 8.6, Z1 + 4.2), (10.2, 8.8, Z1 + 8.0)], 2.1, seg=12), "irondk", group="chim", m="body", caster=False)
part("chimrim", tube([(Z1 + 6.8, 2.8, 2.8, 10.2, 8.8), (Z1 + 8.2, 2.8, 2.8, 10.2, 8.8)], seg=14, sub=1), "bandi", group="chim", m="body", caster=False)
LID_P = np.array([10.2 + 2.6, 8.8, Z1 + 8.4])            # its hinge: the outer side of the rim
part("lid", tube([(Z1 + 8.4, 3.2, 3.2, 10.2, 8.8), (Z1 + 9.2, 3.1, 3.1, 10.2, 8.8), (Z1 + 10.4, 0.7, 0.7, 10.2, 8.8)], seg=14, sub=1), "iron", group="lid", m="lid", caster=False)

# ---- rivets: single dark pixels in a row round the belly, a pale one above each
DOTS = []
for _i in range(14):
    _a = math.radians(-90 + 360.0 / 14 * (_i + 0.5))
    _n = np.array([math.cos(_a), math.sin(_a), 0.0])
    if _n[1] > 0.86:
        continue                                          # the door is there
    DOTS.append((np.array([(DR + 0.4) * _n[0], (DR + 0.4) * _n[1], Z0 + 9.2]), _n, "body"))

# ---- the legs: short, thick, bowed outwards; their tubes are bent anew in every frame (leg_tube), the feet lie flat
LEGS = ["R", "L", "H"]                                      # right front, left front, hind
HIP = {"R": np.array([-7.4, -5.4, 13.0]), "L": np.array([7.4, -5.4, 13.0]), "H": np.array([0.0, 8.2, 13.0])}
FOOT = {"R": np.array([-11.4, -8.6, 0.0]), "L": np.array([11.4, -8.6, 0.0]), "H": np.array([0.0, 13.2, 0.0])}
OUTW = {"R": unitv((-0.80, -0.60, 0.0)), "L": unitv((0.80, -0.60, 0.0)), "H": np.array([0.0, 1.0, 0.0])}
TOE = {"R": -26.0, "L": 26.0, "H": 0.0}                    # which way the foot points, degrees
LEG_SEG, LEG_N = 10, 8


def leg_tube(hip, foot, outw):
    """The bowed leg from hip to ankle: a sweep with a bulge to the outside."""
    a, c = np.asarray(hip, dtype=float), np.asarray(foot, dtype=float) + (0.0, 0.0, 2.2)
    b = 0.5 * (a + c) + outw * 5.4 + (0.0, 0.0, 1.8)
    pts = [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for t in (k / (LEG_N - 1) for k in range(LEG_N))]
    return sweep(pts, lambda t: 2.75 - 0.35 * t, seg=LEG_SEG, up=(outw[1], -outw[0], 0.001))


for _l in LEGS:
    part(f"leg{_l}", leg_tube(HIP[_l], FOOT[_l], OUTW[_l]), "iron", group=f"leg{_l}", m=f"dyn{_l}", caster=False)
    part(f"foot{_l}", moved(superellipsoid(8.6, 11.0, 3.4, 0.45, 0.6, U=18, V=8), 0.0, -1.4 if _l != "H" else 0.6, 1.7), "iron", group=f"foot{_l}", m=f"foot{_l}", caster=False)

# ---- THE CRATE (entrance only), built round its own middle, standing on z = 0. The front is in three pieces: when it falls the
# lower half lies flat and the upper half breaks off to either side (a whole side lying towards the viewer would leave the cell).
CX, CD, CH = 21.0, 14.5, 30.0
F_LO = 6.0
part("cbody", box(-CX + 2.2, CX - 2.2, -CD + 2.2, CD - 2.2, 0.5, CH - 2.0), "gut", group="crate", m="cbody", caster=False, smooth=False)
part("cfront", box(-CX, CX, -CD, -CD + 2, 0, F_LO), "wood", group="crateF", m="cfront", smooth=False)
part("cpieceL", box(3.0, CX, -CD, -CD + 2, F_LO, CH), "wood", group="pieceL", m="cpieceL", smooth=False)
part("cpieceR", box(-CX, 3.0, -CD, -CD + 2, F_LO, CH), "wood", group="pieceR", m="cpieceR", smooth=False)
part("cback", box(-CX, CX, CD - 2, CD, 0, CH), "wood", group="crateB", m="cback", smooth=False)
part("cleft", box(CX - 2, CX, -CD + 2, CD - 2, 0, CH), "wood", group="crateL", m="cleft", smooth=False)
part("cright", box(-CX, -CX + 2, -CD + 2, CD - 2, 0, CH), "wood", group="crateR", m="cright", smooth=False)
part("clid", box(-CX - 1, CX + 1, -CD - 1, CD + 1, CH, CH + 2.6), "wood", group="lidw", m="clid", smooth=False)
CRATE = ["cbody", "cfront", "cpieceL", "cpieceR", "cback", "cleft", "cright", "clid"]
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

TP_NAME = [p["name"] for p in PARTS]
TP_ARR = np.array(TP_NAME)


GLOW = 0                     # 1: amber light stands in the crate's cracks (set per frame, before the cast)


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    names = TP_ARR[pidx]
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    r = np.hypot(x, y)
    dr = names == "drum"
    reg[dr & (z > Z1 - 1.9)] = RI["brass"]                                      # its shoulder
    az = np.degrees(np.arctan2(x, -y))                                          # round the drum from its front, + to its left
    patch = dr & (az > 24) & (az < 62) & (z > Z0 + 10.6) & (z < Z0 + 14.0)        # a riveted patch
    soot = dr & (y > 0) & (np.abs(az - 134) < 7.0 + 0.9 * (z - Z0)) & (z > Z0 + 10.8)          # soot run down from the chimney's foot
    soot |= dr & (z < Z0 + 5.0 + 0.8 * np.sin(np.radians(az) * 7.0))                            # and burnt on round the foot
    reg[patch | soot] = RI["brassdk"]
    under = dr & (z < Z0 + 0.4)                                                  # its underside: an iron plate with a ring and a hub
    reg[under] = RI["irondk"]
    reg[under & ((r < 2.4) | ((r > 5.2) & (r < 6.8)))] = RI["iron"]
    d = names == "door"
    reg[d & ((np.abs(x) > 4.4) | (np.abs(z - (Z0 + 9.6)) > 3.9))] = RI["irondk"]
    reg[(names == "chim") & (np.abs(z - (Z1 + 1.6)) < 0.8)] = RI["iron"]        # the joint where it is bent
    # ---- the crate: planks 6 deep with dark joints, iron straps at the ends, a gear stencilled on the front
    glow = RI["eye"] if GLOW else RI["wooddk"]
    fr = np.isin(names, ("cfront", "cpieceL", "cpieceR", "cback"))
    sd = np.isin(names, ("cleft", "cright"))
    li = names == "clid"
    out_f, out_s = np.abs(y) > CD - 0.05, np.abs(x) > CX - 0.05
    seam = (np.abs(np.mod(z + 3.0, 6.0) - 3.0) < 0.75) & (z > 1) & (z < CH - 1)
    reg[(fr | sd) & seam] = glow
    reg[fr & out_f & (np.abs(x) > CX - 4.2)] = RI["bandw"]
    reg[sd & out_s & (np.abs(y) > CD - 5.2)] = RI["bandw"]
    reg[(fr | sd) & ((z < 0.05) | (z > CH - 0.05))] = RI["wooddk"]
    fs = fr & (y < -CD + 0.05)
    gx, gz = x, z - 15.0
    gr, ga = np.hypot(gx, gz), np.arctan2(gz, gx)
    tooth = np.abs(np.mod(ga / (math.pi / 4) + 0.5, 1.0) - 0.5) < 0.27
    reg[fs & (((gr > 3.6) & (gr < 6.6)) | ((gr >= 6.6) & (gr < 9.2) & tooth)) & ~(seam & bool(GLOW))] = RI["stencil"]
    ls = np.abs(np.abs(y) - 4.9) < 1.0
    top = (z > CH + 2.55) | (z < CH + 0.05)
    reg[li & top & ls] = RI["wooddk"]
    reg[li & (np.abs(np.abs(x) - 16.5) < 2.0)] = RI["bandw"]
    return reg


# -------------------------------------------------------------------- poses ---
AY = 0.0


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


REST_C = dict(x=0.0, y=0.0, up=0.0, pitch=0.0, roll=0.0, yaw=0.0,           # the drum and all that sits on it, about PIV
              tip=0.0,                                                       # the whole thing, feet and all, back on its hind foot (degrees)
              head=0.0, hinge=0.0, lid=0.0, hop=0, recoil=0.0, elev=0.0, eye=3, flash=0, spark=0,
              legs=True, tuck=0.0, stick=None, crate=None, planted=False, glow=0, sentry=True)
PIV = np.array([0.0, 0.0, 12.0])
HINGE = np.array([0.0, HR - 0.6, Z1 + 0.6])
# the eye: 0 out, 1 shut (a slit), 2 narrowed, 3 as it stands, 4 wide

LEAN, W_STEP, W_LIFT = 5.5, 7.0, 4.2


def waddle(p, step=W_STEP, lift=W_LIFT, back=0.12):
    """One leg over its cycle: up and forward in the first third, then on the ground, sliding back under the body.
    -> (y offset from the still, height). `back`: the share of the step that lies in front of the still's place."""
    p = p % 1.0
    y0, y1 = step * (1 - back), -step * back                  # rear end, front end
    if p < 1 / 3:
        t = p * 3
        return y0 + (y1 - y0) * ease(t), lift * math.sin(math.pi * t)
    t = (p - 1 / 3) * 1.5
    return y1 + (y0 - y1) * t, 0.0


ORDER_W = {"R": 0.0, "L": 1 / 3, "H": 2 / 3}


def lean_at(t):
    """The drum leans away from the leg that is in the air: -> (to the left, forward) in degrees / LEAN, and how high it is lifted (0..1)."""
    v, h = np.zeros(2), 0.0
    for l_, o in ORDER_W.items():
        d = (t - o - 1 / 6 + 0.5) % 1.0 - 0.5
        w = max(0.0, math.cos(math.pi * d * 1.5)) ** 2 if abs(d) < 1 / 3 else 0.0
        v -= w * np.array([OUTW[l_][0], -OUTW[l_][1]])
        h = max(h, w)
    return v, h


def channels(anim, f, view_deg=0):
    """-> (channels, {leg: foot on the ground})"""
    f = int(f) % FRAMES
    C = dict(REST_C)
    G = {l_: FOOT[l_].copy() for l_ in LEGS}
    if anim == "idle":
        C.update(head=[0, 0, 1, 1, 1, 1, 0, 0][f] * PXZ, eye=[3, 3, 3, 3, 2, 2, 2, 3][f], hop=[0, 1, 0, 0, 0, 1, 0, 1][f])
    elif anim == "walk":
        t = f / FRAMES
        (rl, pt), h = lean_at(t)
        C.update(roll=LEAN * rl, pitch=LEAN * 0.8 * pt, up=1.1 * h - 0.4, hop=[0, 1, 0, 0, 1, 0, 1, 0][f])
        for l_ in LEGS:
            y, z = waddle(t - ORDER_W[l_])
            G[l_] = G[l_] + (0.0, y if l_ != "H" else y - 5.0, z)
    elif anim in ("attack", "walk_attack"):
        C.update(pitch=[0, 1.5, 3.5, -1.5, -5.0, -2.0, 1.5, 0][f], tip=[0, 0, 0, 0, 4.0, 1.0, 0, 0][f], up=[0, -0.6, -1.2, 0, 0, -0.8, -0.4, 0][f],
                 recoil=[0, 2.6, 5.6, -2.4, 3.6, 1.6, 0.4, 0][f], flash=[0, 0, 0, 1, 2, 0, 0, 0][f], eye=[3, 2, 1, 4, 4, 3, 3, 3][f],
                 hop=[0, 0, 0, 1, 2, 1, 0, 0][f])
    elif anim == "death" and f > 0:
        f = min(f, 6)
        a = [0, -7, 14, 48, 88, 80, 90][f]                                # how far it has gone over on to its left side
        C.update(roll=a, up=[0, 1.0, -2.5, -4.0, -0.2, 1.6, 0.0][f], pitch=[0, -6, 5, 6, 0, 0, 0][f], x=[0, -1.0, 1.0, 1.5, 0.0, 0.0, 0.0][f],
                 eye=[3, 4, 0, 0, 0, 0, 0][f], hinge=[0, 0, 0, 4, 20, 78, 96][f], lid=[0, 30, 10, 30, 70, 100, 100][f], recoil=[0, 1, 0, 0, 3, 2, 2][f], spark=0)
        C["stick"] = [0, 0.0, 0.15, 0.6, 1.0, 1.0, 1.0][f]                # how far the legs have let go of the ground and go with the drum
        if f == 1:
            G["L"] = G["L"] + (1.0, 0.0, 2.0)
        if f >= 2:
            G["L"] = G["L"] + (6.0, -1.0, 0.0)
    return C, G


# the legs once they go with the drum: where each foot is in the drum's space (sprawled, one of them buckled under)
SPRAWL = {"R": np.array([-14.0, -9.0, 1.5]), "L": np.array([6.0, -15.0, 6.5]), "H": np.array([-2.0, 14.5, 0.5])}
AWAY = T((5000.0, 0.0, 0.0))


def pose(C, G, view_deg, ground=0.0):
    """-> dict: world vertex array and anchors of one frame. ground: the floor is this much higher (walk_attack, see walk_under)."""
    Z = R4(rot("z", view_deg))
    tip = T((0.0, FOOT["H"][1] + 4.0, 0.0)) @ R4(rot("x", -C["tip"])) @ T((0.0, -FOOT["H"][1] - 4.0, 0.0))
    R = rot("z", C["yaw"]) @ rot("x", C["pitch"]) @ rot("y", C["roll"])
    piv = np.array([0.0, 0.0, 20.0]) if C["stick"] is not None else PIV
    if C["stick"] is not None:             # going over: the middle of the drum comes down as it turns, until it lies on its belly
        drop = (20.0 - (DR + 1.0)) * math.sin(math.radians(min(max(C["roll"], 0.0), 90.0))) ** 1.5
    else:
        drop = 0.0
    up = C["up"] - drop - C["tuck"]
    Mb = Z @ tip @ T(piv + (C["x"], C["y"], up)) @ R4(R) @ T(-piv)
    Mh = Mb @ T((0.0, 0.0, C["head"])) @ T(HINGE) @ R4(rot("x", -C["hinge"])) @ T(-HINGE)
    Mg = Mb @ T(G_C) @ R4(rot("x", -C["elev"])) @ T(-G_C)
    M = {"body": Mb, "head": Mh, "gun": Mg, "barrel": Mg @ T((0.0, C["recoil"], 0.0)), "lid": Mb @ T((0.0, 0.0, C["hop"] * PXZ)) @ T(LID_P) @ R4(rot("y", C["lid"])) @ T(-LID_P)}
    legs = {}
    for l_ in LEGS:
        gf = np.array(G[l_], dtype=float) + (0.0, 0.0, ground)
        tp = np.eye(4) if C["planted"] else tip
        Mf = Z @ tp @ T(gf) @ R4(rot("z", TOE[l_]))
        F = xform(Z @ tp, gf)
        if C["stick"]:
            s_ = C["stick"]
            Fb = xform(Mb, SPRAWL[l_])
            Rb = Mb[:3, :3] @ rot("z", TOE[l_]) @ rot("x", {"R": 12.0, "L": -35.0, "H": -14.0}[l_])
            q = Matrix(Mf[:3, :3].tolist()).to_quaternion().slerp(Matrix(Rb.tolist()).to_quaternion(), s_)
            F = lerp(F, Fb, s_)
            Mf = T(F) @ R4(np.array(q.to_matrix()))
        M[f"foot{l_}"] = Mf
        ow = unitv(lerp((Z @ tp)[:3, :3] @ OUTW[l_], Mb[:3, :3] @ OUTW[l_], C["stick"] or 0.0))
        ank = F + Mf[:3, :3] @ np.array([0.0, 0.0, 2.2]) - np.array([0.0, 0.0, 2.2])
        legs[l_] = leg_tube(xform(Mb, HIP[l_]), ank, ow)[0]
    if not C["legs"]:
        for l_ in LEGS:
            legs[l_] = [(5000.0, 0.0, 0.0)] * len(legs[l_])
    cr = C["crate"] or {}
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        m = p["m"]
        if m.startswith("dyn"):
            Vw = np.array(legs[m[3:]], dtype=float)
        elif m in CRATE:
            Vw = xform(cr.get(m, AWAY), p["V"])
        else:
            Vw = xform(M[m], p["V"])
        if not C["sentry"] and m not in CRATE:
            Vw = Vw + (5000.0, 0.0, 0.0)
        if m in ("body", "head", "gun", "barrel", "lid") or m.startswith("foot") or m.startswith("dyn"):
            if C["stick"]:
                Vw[:, 2] = np.maximum(Vw[:, 2], 0.05)
        W[p["off"]:p["off"] + len(p["V"])] = Vw
    dots = [(xform(Mb, p_), Mb[:3, :3] @ n_) for p_, n_, _ in DOTS]
    return dict(view=view_deg, W=W, C=C, M=M, dots=dots, slots=[[xform(Mb, np.array([-2.9 + 0.725 * k, DR + 1.4, Z0 + zs])) for k in range(9)] for zs in (7.6, 11.4)], door_n=Mb[:3, :3] @ np.array([0.0, 1.0, 0.0]), eye=xform(Mh, E_C - (0.0, 1.5, 0.0)), muzzle=xform(M["barrel"], MUZZLE), gun_dir=Mg[:3, :3] @ np.array([0.0, -1.0, 0.0]),
                gun_up=Mg[:3, :3] @ np.array([0.0, 0.0, 1.0]))


# seated once per view: the still's lowest pixel (its outline) stands on row 72. Worked out from the still itself, before the clips.
SEAT = {v: float(BOT_ROW - 6) for _, v in ALL_DIRS}
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris")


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
        oy, oz = UPV[1] * t + VIEW[1] * DIST, UPV[2] * t + VIEW[2] * DIST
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
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * DIST, UPV[2] * tt + VIEW[2] * DIST], 1)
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
    so = loc + gnf * 0.28 + KEY * 0.19
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    for q, o in enumerate(so.tolist()):
        shadow[q] = src(o, _KEY, 120.0)[0] is not None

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
                nrm=place(nrm, 0.0, np.float64, (3,)), dep=place(np.where(cov > 0, dep, 999.0), 999.0, np.float64),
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


LINE_GAP = 2.2
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to become line; 9999 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


_gap("head", "eye", 9999.0)
_gap("eye", "brow", 9999.0)
_gap("head", "brow", 1.0)
_gap("drum", "head", 1.2)
_gap("drum", "chim", 1.0)
_gap("chim", "lid", 9999.0)
_gap("mount", "barrel", 0.5)
_gap("drum", "mount", 1.2)
for _l in "RLH":
    _gap(f"leg{_l}", f"foot{_l}", 9999.0)
    _gap(f"leg{_l}", "drum", 0.8)
for _c in ("crateF", "crateL", "crateR", "crateB", "lidw", "pieceL", "pieceR"):
    _gap("crate", _c, 9999.0)
    for _d in ("crateF", "crateL", "crateR", "crateB", "pieceL", "pieceR"):
        _gap(_c, _d, 3.0)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
EYE_ST, DOT_ON = {}, {}      # per view, taken from the still: the eye's pixels, the rivets that show


def shade(B, P=None, state=None):
    """Buffers of one frame -> (index image of the body (-1 = transparent), state, region map, reference for the flicker test)."""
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
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r], np.minimum(v, REG_T[r, 1] - 0.02), v)
    th = REG_T[r]                                    # (h, w, 4)
    tone = (lit[..., None] > th).sum(-1)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        pad = np.concatenate([np.full(lit.shape + (1,), -99.0), th, np.full(lit.shape + (1,), 99.0)], -1)
        lo = np.take_along_axis(pad, pt[..., None], -1)[..., 0]
        hi = np.take_along_axis(pad, pt[..., None] + 1, -1)[..., 0]
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST)
        tone = np.where(keep, pt, tone)
    for _ in range(2):       # tone islands of one pixel join their neighbours
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (NT,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(NT):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2)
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
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 999.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    img[line] = C_OUT
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / NREG * (B["cov"] > 0))[..., None]], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line), ref


def ipx(p):
    x, y = project(p)
    return int(math.floor(x + 1e-6)), int(math.floor(y + 1e-6))


def eye_paint(img, pts, state, solid):
    """The eye from its list of pixels [(x, y, tone)]: 0 out, 1 a burning slit, 2 narrowed, 3 as it stands, 4 wide, 5 shut."""
    if not pts:
        return
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    top, bot = min(p[1] for p in pts), max(p[1] for p in pts)
    for x, y, t in pts:
        if not (0 <= x < CELL and 0 <= y < CELL and solid[y, x]):
            continue
        hd = max(abs(x - cx + 0.5), abs(y - cy + 0.5))
        c = C_HEART if len(pts) >= 9 and hd <= (1.0 if state < 4 else 1.6) else (C_AMBER if t >= 1 else C_AMBER_D)
        if state == 0:
            c = ci("6d6977") if hd <= 0.6 else ci("2a2830")
        elif state in (1, 5):
            mid = int(math.floor(cy + 0.5))
            c = (C_LID if y != mid else (C_AMBER if state == 1 else C_SLIT)) if y >= mid else ci("6d6977" if y == top else "4a4650")
        elif state == 2 and y < top + (1 if bot - top < 5 else 2):
            c = ci("6d6977")
        img[y, x] = c


def flash_px(P):
    """The muzzle flash: {(x, y): colour}. 1 the flash (a stub of a flame, foreshortened with the barrel), 2 embers and a wisp of smoke."""
    k, out = P["C"]["flash"], {}
    if not k:
        return out
    m, a, u = np.array(P["muzzle"]), unitv(P["gun_dir"]), unitv(P["gun_up"])
    w = np.cross(a, u)

    def put(p, c):
        q = ipx(p)
        if 3 <= q[0] < CELL - 3 and 3 <= q[1] <= BOT:
            if out.get(q) != C_HEART:
                out[q] = c

    def ring_(an):
        return u * math.cos(math.radians(an)) + w * math.sin(math.radians(an))

    if k == 1:                                       # drawn on the picture: a hot heart, a rim round it, four short spikes
        p0, p1 = project(m + a * 0.6), project(m + a * 6.6)
        ax = p1 - p0
        L2 = max(float(ax @ ax), 1e-6)
        for y in range(3, BOT + 1):
            for x in range(3, CELL - 3):
                q = np.array([x + 0.5, y + 0.5])
                t = min(max(float((q - p0) @ ax) / L2, 0.0), 1.0)
                d = float(np.hypot(*(q - p0 - ax * t)))
                if d <= 1.7 - 0.5 * t:
                    out[(x, y)] = C_HEART
                elif d <= 3.1 - 1.3 * t:
                    out[(x, y)] = C_AMBER
        c0 = np.floor(p0 + ax * 0.3).astype(int)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for n_ in (3, 4):
                    out.setdefault((int(c0[0]) + sx * n_, int(c0[1]) + sy * n_), C_AMBER)
    else:
        for s_, an, r_ in ((2.5, 20, 1.5), (5.0, 140, 2.4), (6.5, 260, 1.5), (4.0, 320, 3.0)):
            put(m + a * s_ + ring_(an) * r_, C_AMBER)
        for s_, h_ in ((1.0, 3.0), (2.0, 4.2), (1.2, 5.4), (2.4, 5.6)):
            put(m + a * s_ + np.array([0.0, 0.0, h_]), C_SMOKE)
    return out


def compose(img, st, B, P, view, free):
    """The body's picture -> the whole frame: eye, rivets, outline, flash. free: it has turned over (or is a crate), so the small
    marks are worked out afresh instead of being taken from the still."""
    C = P["C"]
    img = img.copy()
    solid = st["solid"]
    dep = np.where(solid, B["dep"], 999.0)
    lx, ly = ipx(P["eye"])
    ys, xs = np.nonzero(st["reg"] == RI["eye"])
    raw = [(int(x), int(y), int(st["tone"][y, x])) for y, x in zip(ys, xs) if not st["line"][y, x]]
    if C["glow"]:
        raw = []
    if view not in EYE_ST:
        EYE_ST[view] = [(x - lx, y - ly, t) for x, y, t in raw] if len(raw) >= 3 else []
    if not free:
        for x, y, _ in raw:
            img[y, x] = REG_COL[RI["irondk"], 0]
        raw = [(lx + x, ly + y, t) for x, y, t in EYE_ST[view]]
    elif len(raw) < 3:
        raw = []
    if C["sentry"]:
        eye_paint(img, raw, C["eye"], solid)
    # ---- rivets: a dark pixel and a pale one over it
    on = []
    for i, (p, n) in enumerate(P["dots"]):
        x, y = ipx(p)
        on.append(0 <= x < CELL and 1 <= y < CELL and n @ VIEW > 0.26 and st["reg"][y, x] == RI["belly"] and st["reg"][y - 1, x] == RI["belly"]
                  and not st["line"][y, x] and not st["line"][y - 1, x] and DIST - p @ VIEW < dep[y, x] + 2.0)
    if view not in DOT_ON:
        DOT_ON[view] = on
    for i, (p, n) in enumerate(P["dots"]):
        x, y = ipx(p)
        ok = on[i] if free else (DOT_ON[view][i] and 0 <= x < CELL and 1 <= y < CELL and st["reg"][y, x] == RI["belly"] and st["reg"][y - 1, x] == RI["belly"])
        if ok:
            img[y, x] = C_RIVET
            img[y - 1, x] = C_RIVET_HI if st["tone"][y - 1, x] >= 2 else REG_COL[RI["belly"], min(st["tone"][y - 1, x] + 2, 4)]
    # ---- the boiler door's two slots: a line one pixel thick each, always two of them
    if P["door_n"] @ VIEW > 0.2:
        for sl in P["slots"]:
            for p in sl:
                x, y = ipx(p)
                if 0 <= x < CELL and 0 <= y < CELL and st["reg"][y, x] == RI["iron"] and not st["line"][y, x] and DIST - p @ VIEW < dep[y, x] + 2.5:
                    img[y, x] = C_EMBER
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # ---- the flash, over what it covers
    if C["flash"]:
        dm = DIST - float(P["muzzle"] @ VIEW)
        for (x, y), c in flash_px(P).items():
            if not solid[y, x] or B["dep"][y, x] > dm - 3.0:
                img[y, x] = c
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
cells, refs = {}, {}


def set_cell(n, deg):
    """The picture's square, the ground point at (n / 2, n - 8)."""
    global CELL, AX, AY, BOT
    CELL, AX, AY, BOT = n, n / 2.0, SEAT[deg] + (n - 80), n - 8


def run_clip(poses, deg, rigid, free_from=99, cell=80, fresh=()):
    """Poses of one clip -> pictures. rigid (idle): what moves, moves by whole pixels, so every frame is shaded by itself; otherwise
    each frame holds on to the tones of the one before it, and a walk goes round twice, so that its first frame is seeded by its last."""
    global GLOW
    set_cell(cell, deg)
    bufs = []
    for P in poses:
        GLOW = P["C"]["glow"]
        bufs.append(cast(P["W"]))
    out, state = [None] * len(poses), None
    for _ in range(2 if rigid == "loop" else 1):
        for f, P in enumerate(poses):
            img, state, ref = shade(bufs[f], P, None if rigid is True or f in fresh else state)
            out[f] = (compose(img, state, bufs[f], P, deg, f >= free_from), ref)
    return out


# ---- the seat: the still's lowest pixel goes on the feet row, once per view
for _d, _v in ALL_DIRS:
    set_cell(80, _v)
    _B = cast(pose(*channels("idle", 0), _v)["W"])
    _i, _s, _ = shade(_B, None)
    SEAT[_v] += BOT_ROW - 1 - int(np.nonzero(_s["solid"].any(1))[0].max())
print(f"{TAG} origin row per view: " + " ".join(f"{d} {SEAT[v]:.0f}" for d, v in ALL_DIRS))

# ---- the walking shot. From the drum up it IS the attack, frame for frame; under it the waddle's legs take one whole cycle with a
# shorter step. The body rides the waddle's dip in WHOLE pixels: the frame is cast with the body where the attack has it and the
# GROUND raised by the dip, and the finished picture is moved down by it. So the rays meet the drum exactly as in the attack.
WA_DOWN = [1, 0, 0, 1, 0, 1, 0, 0]


def walk_under(f, deg):
    C, _ = channels("walk_attack", f)
    G = {}
    for l_ in LEGS:
        y, z = waddle(f / FRAMES - ORDER_W[l_], step=5.0, lift=3.4, back=0.18)
        G[l_] = FOOT[l_] + (0.0, y if l_ != "H" else y - 3.6, z)
    C["planted"] = True
    return pose(C, G, deg, ground=WA_DOWN[f] * PXZ)


for dname, deg in ([] if ENTER_ONLY else DIRS):
    run_clip([pose(*channels("idle", 0), deg)], deg, True)          # the still first: it fixes the marks
    for anim in (["idle"] if QUICK else ANIMS):
        fs = [0] if QUICK else list(range(FRAMES))
        if anim == "walk_attack":
            res = run_clip([walk_under(f, deg) for f in fs], deg, False, fresh=(7,))
            res = [(shifted(im, WA_DOWN[f], 0, -1), ref) for f, (im, ref) in enumerate(res)]
        else:
            res = run_clip([pose(*channels(anim, f), deg) for f in fs], deg, {"idle": True, "walk": "loop"}.get(anim, False), 2 if anim == "death" else 99, fresh=(7,) if anim == "attack" else ())
        if anim == "death":                       # what lies nearer than the feet stood: slide it back over the floor, never forward again
            sl = 0
            for f in fs:
                im, ref = res[f]
                sl = max(sl, int(np.nonzero((im >= 0).any(1))[0].max()) - BOT_ROW) if f else 0
                res[f] = (shifted(im, -sl, 0, -1), ref)
        for f in fs:
            cells[(dname, anim, f)], refs[(dname, anim, f)] = res[f]
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
if not QUICK:
    for dname, _ in ([] if ENTER_ONLY else DIRS):
        for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
            if (dname, anim, f) in cells:
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()

# ---- THE CRATE: eighteen frames of 112 x 112 with the ground point's anchor at (56, 104), and what is left lying of it
CY = 0.7                                         # it stands this far behind the unit's middle
LID_DOWN = T((5.0, 34.0, 2.2)) @ R4(rot("z", 9.0)) @ T((0.0, 0.0, -CH))


def crate_box(z=0.0, roll=0.0, pitch=0.0, squash=1.0, gap=0.0):
    S = np.diag([1.0, 1.0, squash, 1.0])
    B_ = T((0.0, CY, z)) @ R4(rot("y", roll) @ rot("x", pitch)) @ S
    D_ = {m: B_ for m in CRATE}
    D_["clid"] = B_ @ T((0.0, 0.0, gap))
    return D_


def crate_open(a, lid, t):
    """a: how far the sides have fallen (degrees); lid: the lid's place; t: 0..1, how far the broken front boards have flown (None: still on)."""
    O = T((0.0, CY, 0.0))
    D_ = {"cfront": O @ T((0, -CD, 0)) @ R4(rot("x", a)) @ T((0, CD, 0)), "cback": O @ T((0, CD, 0)) @ R4(rot("x", -a)) @ T((0, -CD, 0)),
          "cleft": O @ T((CX, 0, 0)) @ R4(rot("y", a)) @ T((-CX, 0, 0)), "cright": O @ T((-CX, 0, 0)) @ R4(rot("y", -a)) @ T((CX, 0, 0)), "clid": lid}
    for m, c0, c1, yaw in (("cpieceL", (12.0, -CD + 1, (F_LO + CH) / 2), (33.5, -5.5, 3.2), -24.0), ("cpieceR", (-9.0, -CD + 1, (F_LO + CH) / 2), (-34.0, -3.0, 3.2), 17.0)):
        if t is None:
            D_[m] = D_["cfront"]
        else:
            c = lerp(np.array(c0) + (0, CY, 0), c1, t) + (0.0, 0.0, 14.0 * t * (1 - t))
            D_[m] = T(c) @ R4(rot("z", yaw * t) @ rot("x", 25.0 - 115.0 * t)) @ T(-np.array(c0))
    return D_


def folded(**kw):
    C, G = channels("idle", 0)
    C.update(tuck=Z0 - 0.1, head=-2.6, elev=90.0, recoil=5.6, eye=5, legs=False)
    C.update(kw)
    d = min(max(C["tuck"] / (Z0 - 0.1), 0.0), 1.0)
    for l_ in LEGS:
        G[l_] = FOOT[l_] * lerp(1.0, 0.62, d)
    return C, G


def enter_frames():
    up = lambda y, z, p, x=0.0, yaw=0.0: T((x, y, z)) @ R4(rot("z", yaw) @ rot("x", p)) @ T((0.0, 0.0, -CH))
    no = dict(sentry=False)
    fr = [(dict(no, crate=crate_box(1.0, 4.5, -3.0)), 0), (dict(no, crate=crate_box(1.0, -4.0, 3.0)), 0),
          (dict(no, crate=crate_box(0.0, 2.2, 0.0, 0.93)), 0), (dict(no, crate=crate_box(2.4, -1.5, 0.0, 1.0, 2.6)), 0),
          (dict(no, crate=crate_box()), 0), (dict(no, crate=crate_box(), glow=1), 0),
          (dict(crate=crate_open(0.0, up(17.0, CH + 13.0, -48.0, 3.0, 4.0), None)), 1),
          (dict(crate=crate_open(20.0, up(30.0, 30.0, -100.0, 4.0, 6.0), None)), 1),
          (dict(crate=crate_open(56.0, up(35.0, 14.0, -160.0, 5.0, 8.0) @ T((0, 0, 0)), 0.5)), 1)]
    out = []
    for ch, s_ in fr:
        C, G = folded(**ch)
        out.append(pose(C, G, 0))
    return out


def opened():
    C, G = folded(sentry=False, crate=crate_open(90.0, LID_DOWN @ T((0, 0, CH)) @ R4(rot("y", 180.0)) @ T((0, 0, -CH - 2.6)), 1.0))
    return pose(C, G, 0)


def unfolding():
    return [pose(*folded(**k), 0) for k in (
        dict(), dict(x=1.0, hop=1), dict(eye=1), dict(eye=2, head=PXZ, elev=88.0), dict(eye=3, head=0.0, elev=84.0, tuck=5.0, legs=True, recoil=4.0),
        dict(eye=4, head=PXZ, elev=72.0, tuck=-2.4, legs=True, recoil=2.0, hop=2), dict(eye=3, head=0.0, elev=26.0, tuck=0.9, legs=True, recoil=0.8, hop=1))]


enter, crate_png = None, None
if not QUICK and (ENTER_ONLY or "s" in [d for d, _ in DIRS]):
    if ("s", "idle", 0) not in cells:
        cells[("s", "idle", 0)] = run_clip([pose(*channels("idle", 0), 0)], 0, True)[0][0]
    A_ = [im for im, _ in run_clip(enter_frames(), 0, False, 0, 112)]
    crate_png = run_clip([opened()], 0, True, 0, 112)[0][0]
    B_ = [im for im, _ in run_clip(unfolding(), 0, False, 0, 112)]
    nine = crate_png.copy()                          # frame 9 IS the open crate with the folded gun in it
    nine[B_[0] >= 0] = B_[0][B_[0] >= 0]
    last = np.full((112, 112), -1, dtype=crate_png.dtype)
    last[32:112, 16:96] = cells[("s", "idle", 0)]
    enter = A_ + [nine] + B_ + [last]
    set_cell(80, 0)
    for f, im in enumerate(enter + [crate_png]):
        ys, xs = np.nonzero(im >= 0)
        print(f"{TAG}   crate {f if f < 18 else 'open'}: rows {ys.min()}..{ys.max()}, cols {xs.min()}..{xs.max()}")
        if min(ys.min(), xs.min(), 111 - xs.max(), 111 - ys.max()) < 3:
            print(f"{TAG} WARNING crate frame {f} is too near its cell's edge")
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_crate.png"), np.concatenate([to_rgba(im) for im in enter], 1))
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_crate_open.png"), to_rgba(crate_png))

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + (enter or []) for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
for d_, _ in DIRS:
    if (d_, "idle", 0) in cells:
        ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
        print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
worst = (99, None)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if m < worst[0]:
        worst = (int(m), f"{dname} {anim} frame {f}")
    if m < 3 or ys.max() > BOT_ROW:
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
print(f"{TAG} smallest cell margin (left, right, top) anywhere: {worst[0]} px ({worst[1]})")

# -------------------------------------------------------------------- output --
for dname, _ in ([] if ENTER_ONLY else DIRS):
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ([] if QUICK else ANIMS):
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if (dname, "death", FRAMES - 1) in cells:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
if enter:
    subprocess.run(["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "enter_contact_3x.png"), "3", "303040", "6", os.path.join(OUT, "enter", f"{UNIT}_s_crate.png") + "@all",
                    os.path.join(OUT, "enter", f"{UNIT}_crate_open.png")], timeout=60)
if ("s", "walk_attack", 0) in cells and ("s", "attack", 0) in cells:
    # how far the walking shot's upper body is from the attack's own pixels, moved down by the dip: everything above the drum's lower band
    rows_ = []
    for dname, deg in DIRS:
        n_all, per = 0, []
        for f in range(FRAMES):
            a_ = shifted(cells[(dname, "attack", f)], WA_DOWN[f], 0, -1)
            b_ = cells[(dname, "walk_attack", f)]
            cut = int(SEAT[deg] - math.cos(math.radians(30)) * (Z0 + 2.0)) - 6
            d_ = (a_ != b_)[:cut + WA_DOWN[f]]
            per.append(int(d_.sum()))
        print(f"{TAG} walk_attack {dname}: upper-body pixels unlike the attack, per frame {per}, sum {sum(per)}")
        if dname in ("s", "se", "e", "n", "w"):
            for a in ("attack", "walk_attack"):
                rows_.append(np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    im_ = np.repeat(np.repeat(np.concatenate(rows_, 0), 3, 0), 3, 1)
    bg_ = im_[..., 3] == 0
    im_[bg_] = (0x3A, 0x3A, 0x40, 255)
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"), im_)
if not PARTIAL:
    look = [["node", os.path.join(HERE, "sheet.cjs"), "floors", os.path.join(OUT, "floors.png"), UNIT, OUT],
            ["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "eight.png"), "4", "303040,706040", "8", "--crop=8,16,64,60"]
            + [os.path.join(OUT, f"{UNIT}_{d}.png") for d, _ in ALL_DIRS],
            ["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "corpses.png"), "3", "303040,706040", "8", "--crop=0,14,80,62"]
            + [os.path.join(OUT, f"{UNIT}_corpse_{d}.png") for d, _ in ALL_DIRS],
            ["node", os.path.join(HERE, "..", "sheets", "briefs", "lineup.cjs"), os.path.join(OUT, "lineup.png"), os.path.join(OUT, f"{UNIT}_se.png")]
            + [os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel", "blender", f"{u}_se.png") for u in LINE_UP]]
    if "--no-gif" not in ARGV:
        look.append(["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3", "--bg=303040", f"--anims={GIF_ANIMS}",
                     "--dirs=s,se,e,ne,n,nw,w,sw", OUT])
    for c_ in look:
        res = subprocess.run(c_, capture_output=True, text=True, timeout=180)
        print(f"{TAG}", (res.stdout or res.stderr).strip().splitlines()[-1])
print(f"{TAG} done in {time.time() - T0:.0f}s -> {OUT}")
