"""Clockwork Spider -- a clockmaker's spider, the smallest and quickest thing in the Deep Forge.

Started as a copy of ../engineer/turret.py (which, unchanged, redraws the game's turret byte for byte: 48 files of 48).
The camera, the light, the ray caster, the hard steps, the overlap lines, the one outline and the export are that script's.
The body is new and nothing of the turret is in it.

WHAT IT IS  a riveted drum of an abdomen, dark gunmetal with a worn pale rim, and set in its back a brass gear that turns
a tooth at a time; a smaller plated front part with ONE round amber lens and two steel mandibles; eight thin jointed
steel legs with brass knees, the knees higher than the back; a wind-up key at the tail.
THE LEGS are posed in 3D (two bones each, by IK, the bend always outward) and drawn as lines of a FIXED thickness between
their projected joints: two pixels, one lit and one dark, one pixel at the point, one pixel of outline. So a leg can never
get thicker, thinner or broken from frame to frame. Which leg lies in front of which, and which side is the far
one (a tone darker), is decided once per view from the still (ORDER, NEAR) and holds in every clip.
SMALL MARKS (rivets, the lens) are stamps: their shape is taken from the still, once per view, and rides the body.
THE GEAR has eight teeth and steps exactly one tooth, so its rim never changes; one hole in its web goes round the hub.

UNITS  1 model unit = 1 pixel. X = side (+X is its LEFT), -Y = front, Z = up; the origin is the ground under its middle.

CLIPS  8 frames each; frame 0 of idle and attack is the still.
  idle    the gear ticks once a frame, the body rides up a pixel, one front leg lifts and taps, the mandibles work.
  walk    two sets of four in turn, two whole cycles in the strip (it is the fastest thing here); the body dead level.
  attack  1 it sinks back; 2 it rears on the back four, front legs up; 3 it stabs both down; 4 held; 5, 6 back; 7 the still.
  death   1 struck; 2, 3 it spins half round and goes over, the gear jumps out of its back; 4 on its back; 5 the legs fold,
          the gear wobbles down beside it; 6 = 7 the corpse, the lens out.
  enter   clockwork_spider_s_chain.png, 12 frames of 80 x 80, anchor (40, 72): see enter_channels().

RUN (from the game's root):  forge_spider/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --out DIR]
Writes forge_spider/out: the 48 game files, enter/, the review sheets. Nothing goes into the game.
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
UNIT = "clockwork_spider"
TAG = "[spider]"
LINE_UP, GIF_ANIMS = ("giant_rat", "knight", "ogre"), "idle,walk,attack,death"

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the centre line: between pixel columns 39 and 40
BOT_ROW = 72              # the feet row (the outline's lowest row)
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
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
OUTLINE = "131118"
RAMPS = {  # shadow, base, light, highlight
    "steel":   ("35363f", "5d5f6a", "868b97", "c3c8d2"),
    "band":    ("282830", "35363f", "4b4d58", "71717a"),
    "edge":    ("5d5f6a", "9ba1ad", "c3c8d2", "e6eaf0"),
    "brass":   ("6b3f08", "a16207", "dba32c", "fcd34d"),
    "web":     ("6b3f08", "a16207", "a16207", "dba32c"),
    "gut":     ("1f1d26", "1f1d26", "35363f", "35363f"),
    "belly":   ("35363f", "4b4d58", "71717a", "71717a"),
    "lens":    ("b0700f", "dba32c", "fcd34d", "fcd34d"),
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_HEART, C_AMBER, C_AMBER_D, C_DIM, C_DARK = ci("fff6d0"), ci("fcd34d"), ci("dba32c"), ci("a16207"), ci("1f1d26")
C_LOFF, C_LOFF_HI = ci("35363f"), ci("71717a")
C_RIVET = ci("c3c8d2")
#            lit side, dark side, point, knee light, knee shade
LEG_COL = {True: (ci("c3c8d2"), ci("71717a"), ci("c3c8d2"), ci("fcd34d"), ci("a16207")),      # near legs
           False: (ci("9ba1ad"), ci("4b4d58"), ci("9ba1ad"), ci("dba32c"), ci("6b3f08"))}     # the far side: a tone down

# regions: (name, ramp, weight when voting for a pixel, t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
REGIONS = [
    ("steel",  "steel", 1.0, 0.05, 0.50, 0.90, 2, True),
    ("band",   "band",  1.1, 0.05, 0.55, 9.0, -1, True),
    ("edge",   "edge",  1.15, 0.00, 0.35, 0.86, -1, False),
    ("brass",  "brass", 1.3, 0.05, 0.40, 0.62, -1, False),
    ("web",    "web",   1.2, 0.05, 0.40, 0.50, -1, False),
    ("gut",    "gut",   1.1, 0.30, 0.60, 9.0, -1, False),
    ("belly",  "belly", 1.0, 0.10, 0.60, 9.0, -1, False),
    ("lens",   "lens",  2.0, 0.05, 0.40, 9.0, -1, False),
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
FLAT = np.array([False for r in REGIONS])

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
GROUPS = ["", "drum", "gear", "front", "lens", "key", "loose"]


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


def gear_poly(r_in, r_out, n, seg=6):
    """The outline of a gear: n teeth, one of them pointing along +X."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = math.pi / n
        for da, r in ((-0.98, r_in), (-0.50, r_in), (-0.42, r_out), (0.42, r_out), (0.50, r_in)):
            out.append((r * math.cos(a + da * w), r * math.sin(a + da * w)))
    return out


def slab(poly, z0, z1):
    n = len(poly)
    V = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly] + [(0, 0, z0), (0, 0, z1)]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, j + n, i + n), (2 * n, j, i), (2 * n + 1, i + n, j + n)]
    return V, F


# ---- the abdomen: a drum standing on end, tipped back a little; the gear lies in a well in its top ("the back").
DR, DH = 8.6, 9.0                       # radius, height
D_C = np.array([0.0, 6.8, 10.0])        # the middle of its foot
D_TILT = rot("x", float(arg("--tilt", 5.0)) * -1.0)      # the top leans towards the tail
def on_drum(p):
    return D_C + D_TILT @ np.asarray(p, dtype=float)


part("drum", moved(tube([(0.0, DR - 1.6, DR - 1.6), (0.9, DR - 0.2, DR - 0.2), (2.0, DR, DR), (DH - 0.8, DR, DR), (DH, DR - 0.5, DR - 0.5)],
                        seg=32, sub=1, caps=(True, False)), *D_C, M=D_TILT), "steel", group="drum", m="body")
part("rim", moved(loft([ring(DH - 0.9, DR + 0.25, DR + 0.25, seg=32), ring(DH + 0.3, DR + 0.1, DR + 0.1, seg=32), ring(DH + 0.3, DR - 1.0, DR - 1.0, seg=32),
                        ring(DH - 1.2, DR - 1.05, DR - 1.05, seg=32)], caps=(False, False)), *D_C, M=D_TILT), "edge", group="drum", m="body",
     center=on_drum((0, 0, DH - 4)), smooth=False)
part("well", moved(tube([(DH - 1.4, DR - 0.9, DR - 0.9), (DH - 1.2, DR - 0.9, DR - 0.9)], seg=24, sub=1), *D_C, M=D_TILT), "gut", group="drum", m="body",
     caster=False)
GR = 6.2
part("gear", moved(slab(gear_poly(GR - 1.7, GR, 8), DH - 0.9, DH + 0.5), *D_C, M=D_TILT), "brass", group="gear", m="gear", caster=False)
GEAR_C = on_drum((0, 0, DH + 0.5))
# the same gear once it is out of its well: a slab about its own middle, lying in XY
part("loose", slab(gear_poly(GR - 1.7, GR, 8), -0.8, 0.8), "brass", group="loose", m="loose", caster=False)
# the ring on its back that the chain hooks into (entrance only)
RING_PT = GEAR_C + np.array([0.0, 0.0, 4.2])         # the top of the ring; drawn as a stamp, see compose()

# ---- the front part: a low plated shell, a collar joining it to the drum, the lens in its bezel
F_C = np.array([0.0, -5.6, 13.4])
part("front", superellipsoid(12.6, 12.4, 8.6, 0.8, 0.85, U=24, V=12, c=tuple(F_C)), "steel", group="front", m="head")
part("neck", superellipsoid(8.0, 6.0, 6.0, 0.8, 0.8, U=14, V=8, c=(0.0, 0.0, 12.4)), "band", group="front", m="head", caster=False)
L_C = np.array([0.0, -11.5, 15.4])
LR = 3.35
part("bezel", superellipsoid(8.0, 3.2, 8.0, 1.0, 1.0, U=20, V=10, c=(0.0, -10.3, 15.4)), "band", group="front", m="head", caster=False)
part("lens", superellipsoid(2 * LR, 4.6, 2 * LR, 1.0, 1.0, U=20, V=10, c=tuple(L_C)), "lens", group="lens", m="head", caster=False)

# ---- the wind-up key at the tail: a stem and a bow of two rounded lobes, set at a slant so that it shows from every side
KEY_P = on_drum((0.0, DR - 0.3, DH * 0.52))
_kr = rot("x", 14.0) @ rot("y", float(arg("--keyroll", 90.0)))
part("kstem", moved(moved(tube([(0.0, 0.95, 0.95), (3.6, 0.95, 0.95)], seg=8, sub=1), M=rot("x", -90.0)), *KEY_P, M=_kr), "band", group="key", m="body", caster=False)
for _s in (1, -1):
    part(f"kbow{_s}", moved(superellipsoid(5.2, 4.4, 1.9, 0.7, 1.0, U=12, V=6, c=(_s * 2.5, 5.2, 0.0)), *KEY_P, M=_kr), "brass", group="key", m="body",
         caster=False)

# ---- rivets and seams: single-pixel marks on the drum's wall and the front plate (position, outward normal, frame)
DOTS = []
for _i in range(12):
    _a = math.radians(15 + 30 * _i)
    _n = np.array([math.cos(_a), math.sin(_a), 0.0])
    DOTS.append((on_drum((DR * _n[0], DR * _n[1], 4.6)), D_TILT @ _n, "body"))

# ---- the legs: hips on the front part, feet on a circle (so that the nearest foot stands on the feet row in every view)
HIPS = [(5.2, -7.8, 10.4), (5.9, -5.4, 10.6), (5.9, -3.0, 10.8), (5.6, -0.6, 11.0)]      # 1 front ... 4 hind, its left side
AZ = [float(v) for v in arg("--az", "35,70,108,143").split(",")]
FOOT_R = float(arg("--foot", 20.0))
L1, L2 = float(arg("--l1", 16.0)), float(arg("--l2", 23.0))
BEND = [(0.70, 0.0, 0.74), (0.15, 0.0, 1.0), (0.15, 0.0, 1.0), (0.30, 0.0, 1.0)]       # which way each knee points: the front pair out to the sides, clear of the lens
LEGS = [(i, s) for s in (1, -1) for i in range(4)]                         # (which, side): side +1 is its left


def hip0(leg):
    i, s = leg
    return np.array(HIPS[i]) * (s, 1, 1)


def foot0(leg):
    i, s = leg
    a = math.radians(AZ[i])
    return np.array([s * FOOT_R * math.sin(a), -FOOT_R * math.cos(a), 0.0])


# ---- the mandibles: two short curved blades under the lens
def mandible(s, op):
    """Rest-space polyline; op 0 closed .. 1 open."""
    return [np.array([s * 2.1, -11.6, 11.2]), np.array([s * (2.9 + 1.4 * op), -13.4, 9.2]), np.array([s * (2.3 + 2.6 * op), -14.0, 6.6 + 0.8 * op])]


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


BODY_TOP = float(max(p["V"][:, 2].max() for p in PARTS if p["name"] == "rim"))


GEAR_HOLES = [(3.1, 0.0)]       # one hole in its web: it goes round the hub and shows the gear turning


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    names = TP_ARR[pidx]
    loc = (rest - D_C) @ D_TILT                         # the drum's own space
    lx, ly, lz = loc[:, 0], loc[:, 1], loc[:, 2]
    r = np.hypot(lx, ly)
    dr = names == "drum"
    reg[dr & (np.abs(lz - 4.6) < 1.25) & (r > DR - 1.0)] = RI["band"]             # the riveted band round it
    foot = dr & (lz < 0.6)
    reg[foot] = RI["belly"]                                                       # its underside
    reg[foot & (np.abs(r - 3.6) < 0.7)] = RI["band"]
    reg[(names == "rim") & (lz < DH + 0.15) & (r < DR - 0.8)] = RI["gut"]            # the inside wall of the well
    for nm_, rr in (("gear", r), ("loose", np.hypot(rest[:, 0], rest[:, 1]))):       # the gear's web, a tone down inside its rim, and its hub
        reg[(names == nm_) & (rr < 3.7)] = RI["web"]
        reg[(names == nm_) & (rr < 1.35)] = RI["edge"]
    f = names == "front"
    reg[f & (np.abs(rest[:, 1] + 3.2) < 0.55) & (rest[:, 2] > 11.5)] = RI["band"]    # the joint between its two plates
    reg[f & (rest[:, 2] < 9.4)] = RI["belly"]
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


def ik(H, F, up, l1, l2):
    """The knee of a two-bone leg from hip H to foot F, bent towards `up`. The foot is pulled in if it is out of reach."""
    v = F - H
    d = float(np.linalg.norm(v))
    if d > l1 + l2 - 0.05:
        F = H + v * ((l1 + l2 - 0.05) / d)
        v = F - H
        d = l1 + l2 - 0.05
    d = max(d, abs(l1 - l2) + 0.05)
    ax = unitv(v)
    a = (d * d + l1 * l1 - l2 * l2) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = up - ax * float(up @ ax)
    p = unitv(p)
    return H + ax * a + p * h, F


REST_C = dict(fwd=0.0, side=0.0, up=0.0, pitch=0.0, roll=0.0, yaw=0.0, head=0.0, gear=0, lens=2, mand=0.0, short=1.0, eye=0, loose=None, geared=True, open=1.0, shorts={}, hang=None, fb=None, fold=None)
PIV = np.array([0.0, 2.0, 12.0])
NECK = np.array([0.0, 0.5, 12.0])


def still_feet():
    return {leg: foot0(leg) for leg in LEGS}


STEP, LIFT = float(arg("--step", 7.0)), 4.6
SET_A = {(0, 1), (1, -1), (2, 1), (3, -1)}


def step(p):
    """One leg's walk over its cycle: -> (how far forward, how high)."""
    p = p % 1.0
    if p < 0.5:
        return STEP * (0.5 - p / 0.5), 0.0
    t = (p - 0.5) / 0.5
    return STEP * (-0.5 + t), LIFT * math.sin(math.pi * t)


CURL = {(i, s): np.array([s * (2.4 + 0.8 * (i % 2)), -6.5 + 2.6 * i, -3.0 - 2.2 * ((i + (s > 0)) % 2)]) for i, s in LEGS}   # feet of the folded legs, in body space (belly side)


def channels(anim, f):
    """-> (body channels, feet on the ground {leg: xyz}, feet in body space {leg: xyz}, how much of the second)"""
    f = int(f) % FRAMES
    C = dict(REST_C)
    G = still_feet()
    B = {leg: CURL[leg] for leg in LEGS}
    w = 0.0
    px = PXZ
    if anim == "idle":
        C.update(up=[0, 0, 0, 1, 1, 1, 0, 0][f] * px, gear=f, mand=[0, 0, 0, 0.6, 1.0, 0.6, 0, 0][f],
                 lens=[2, 2, 2, 2, 3, 3, 2, 2][f])
        G[(0, -1)] = G[(0, -1)] + (0.0, [0, 0, -0.8, -1.6, -1.6, -0.8, 0, 0][f], [0, 0, 3.0, 5.5, 3.5, 5.5, 2.5, 0][f])
    elif anim == "walk":
        C.update(gear=f)
        for leg in LEGS:
            fw, up = step(f / 4.0 + (0.0 if leg in SET_A else 0.5))
            G[leg] = G[leg] + (0.0, -fw, up)
    elif anim == "attack":
        C.update(pitch=[0, 7, 27, -8, -8, -5, -1, 0][f], up=[0, -1.5, 3.4, -2.2, -2.8, -1.4, 0, 0][f], fwd=[0, -1.4, -2.2, 2.2, 2.4, 1.2, 0, 0][f],
                 head=[0, 4, 12, -2, -2, 0, 0, 0][f], mand=[0, 0.5, 1.0, 0.0, 0.0, 0.2, 0.2, 0][f], lens=[2, 2, 3, 3, 3, 2, 2, 2][f],
                 gear=f, fb=[0.95, 0.8, 0.6, 0.72, 0.72, 0.8, 0.9, 0.95][f])
        front = [None, (13.0, -20.5, 8.0), (17.0, -15.5, 47.0), (9.5, -27.5, 0.0), (9.5, -27.5, 0.0), (9.6, -23.5, 1.6), (10.6, -19.0, 1.6), None][f]
        second = [None, None, (17.5, -15.0, 9.0), (16.8, -11.5, 0.0), (16.8, -11.5, 0.0), (17.4, -10.0, 0.0), None, None][f]
        for s in (1, -1):
            if front:
                G[(0, s)] = np.array(front) * (s, 1, 1)
            if second:
                G[(1, s)] = np.array(second) * (s, 1, 1)
    elif anim == "death" and f > 0:
        f = min(f, 6)
        C.update(yaw=[0, 14, 80, 150, 188, 182, 180][f], roll=[0, -12, 40, 118, 176, 183, 180][f], up=[0, 2.0, 7.5, 6.5, -1.2, -2.4, -3.2][f],
                 pitch=[0, 8, 6, 0, -4, 3, 0][f], lens=[2, 3, 3, 1, 1, 0, 0][f], short=[1, 1, 0.92, 0.84, 0.80, 0.70, 0.62][f],
                 mand=[0, 1, 1, 1, 1, 0.6, 0.6][f], gear=[0, 1, 2, 3, 3, 3, 3][f], geared=f < 3)
        w = [0, 0.0, 0.75, 1.0, 1.0, 1.0, 1.0][f]
        C["open"] = [1, 1, 1, 1, 1.0, 0.9, 0.85][f]
        splay = [0, 0, 1.0, 1.0, 0.85, 0.40, 0.0][f]                     # flung out .. folded
        for i, s in LEGS:
            a = math.radians(AZ[i])
            wob = 2.0 * math.sin(f * 2.1 + i * 1.7 + s)
            out = np.array([s * 17.0 * math.sin(a), -17.0 * math.cos(a), -4.0 + wob])
            B[(i, s)] = lerp(CURL[(i, s)], out, splay)
        if f >= 3:       # the gear, in the picture's own space: thrown up out of the well, down on its edge, over on its side
            C["loose"] = {3: ((13.0, -3.0, 25.0), 70.0, 20.0), 4: ((19.5, -6.0, 7.2), 90.0, 24.0), 5: ((22.0, -8.0, 4.2), 40.0, 30.0),
                          6: ((22.5, -8.0, 0.9), 0.0, 22.5)}[f]
    return C, G, B, w



BALL_J = [((7.4, -11.6, 17.4), (1.9, -14.4, 8.0)), ((9.8, -6.6, 17.6), (3.2, -11.4, 5.6)), ((10.5, 0.4, 18.6), (3.6, -5.0, 4.4)),
          ((10.6, 7.4, 19.4), (3.6, 1.6, 4.6))]        # (knee, foot) of each leg when it is folded up into a ball, its left side, in body space


def ball(open_=0.0, only=(0, 1, 2, 3)):
    """The folded legs; open_: how far they have loosened."""
    out = {}
    for i, s in LEGS:
        if i in only:
            k, q = (np.array(v) * (s, 1, 1) for v in BALL_J[i])
            out[(i, s)] = (k + np.array([s * 2.6, 0.0, 1.0]) * open_, q + np.array([s * 3.4, 0.0, 0.4]) * open_)
    return out


def enter_channels(f):
    """clockwork_spider_s_chain.png. 0-4 it hangs by the ring on its back (the ring never leaves its pixel): 0 a closed ball,
    1, 2 the same turned one way and the other, 3 the lens lights, 4 the front legs reach down; 5 let go, legs flung up;
    6 flat on the floor; 7 too high on its points; 8 a little too low; 9 the front comes up, the lens on the viewer; 10; 11 the still."""
    if f == 11:
        return channels("idle", 0)
    C, G, B, w = channels("idle", 0)
    B, w = {leg: np.zeros(3) for leg in LEGS}, 1.0
    C.update(lens=[0, 0, 0, 2, 2, 3, 2, 2, 2, 3, 2][f], eye=1 if f <= 5 else 0, gear=[0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 7][f],
             mand=[0, 0, 0, 0.2, 0.6, 1.0, 1.0, 0.3, 0.0, 0.8, 0.3][f])
    if f <= 4:
        C.update(hang=7.0, yaw=[0, 17, -17, 0, 0][f], pitch=[-7, -7, -7, -5, -3][f])
        C["fold"] = ball([0.0, 0.0, 0.0, 0.9, 1.6][f], (0, 1, 2, 3) if f < 4 else (1, 2, 3))
    if f == 4:
        for s in (1, -1):
            B[(0, s)] = np.array([s * 8.5, -17.0 + 2.5 * (s > 0), -13.0 + 4.0 * (s > 0)])
    elif f == 5:
        C.update(up=4.0, pitch=4, open=1.0)
        for i, s in LEGS:
            a = math.radians(AZ[i])
            B[(i, s)] = np.array([s * 28.0 * math.sin(a), -22.0 * math.cos(a), 24.0 - 2.0 * i])
    elif f >= 6:
        w = 0.0
        r = {6: 29.5, 7: 15.5, 8: 22.0, 9: 20.0, 10: 20.0}[f]
        C.update(up={6: -8.6, 7: 10.0, 8: -3.2, 9: 0.8, 10: 0.0}[f], pitch={6: 0, 7: -4, 8: 0, 9: 17, 10: 6}[f], head={9: 6}.get(f, 0), fb={7: 0.35, 8: 0.7}.get(f), short=0.86 if f == 7 else 1.0)
        for i, s in LEGS:
            a = math.radians(AZ[i])
            G[(i, s)] = np.array([s * r * math.sin(a), -r * (0.8 if f == 6 else 1.0) * math.cos(a), 0.0])
        if f == 9:             # the front pair light on its points
            for s in (1, -1):
                G[(0, s)] = G[(0, s)] + (s * 1.0, -1.0, 3.0)
    return C, G, B, w


def pose(C, G, B, w, view_deg):
    """-> dict: world vertex array, the legs' joints, marks and anchors of one frame."""
    Z = R4(rot("z", view_deg))
    R = rot("z", C["yaw"]) @ rot("x", -C["pitch"]) @ rot("y", C["roll"])
    Mb = Z @ T(PIV + (C["side"], -C["fwd"], C["up"])) @ R4(R) @ T(-PIV)
    if C["hang"] is not None:      # it hangs by the ring on its back: turned about that point
        Mb = Z @ T(RING_PT + (0.0, 0.0, C["hang"])) @ R4(R) @ T(-RING_PT)
    Mh = Mb @ T(NECK) @ R4(rot("x", -C["head"])) @ T(-NECK)
    AWAY = T((5000.0, 0.0, 0.0))
    M = {"body": Mb, "head": Mh, "gear": Mb if C["geared"] else AWAY, "loose": AWAY}
    if C["loose"]:
        p_, tip, spin = C["loose"]
        M["loose"] = T(p_) @ R4(rot("z", -24.0) @ rot("x", tip) @ rot("z", spin))
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        W[p["off"]:p["off"] + len(p["V"])] = xform(M[p["m"]], p["V"])
    legs = {}
    for leg in LEGS:
        i, s = leg
        H = xform(Mh, hip0(leg))
        F = lerp(xform(Z, G[leg]), xform(Mb, B[leg]), w)
        if w < 1:
            F[2] = max(F[2], 0.0)
        a = math.radians(AZ[i])
        outw = np.array([s * math.sin(a), -math.cos(a), 0.0])
        upb = (Mb[:3, :3] @ (np.array(BEND[i] if i or C["fb"] is None else (C["fb"], 0.0, 1.0)) * (s, 1, 1))) * (1 - w) + (Mb[:3, :3] @ (outw * lerp(0.55, 1.0, C["open"]) - (0.0, 0.0, 1.0 - C["open"]))) * w      # folded: the knees out and over the belly
        sh = C["shorts"].get(i, C["short"])
        Kn, F = ik(H, F, upb, L1 * sh, L2 * sh)
        if C["fold"] and leg in C["fold"]:        # folded up tight: the joints are given outright, in body space
            Kn, F = (xform(Mb, q) for q in C["fold"][leg])
        legs[leg] = (H, Kn, F)
    dots = [(xform(M[fr], p_), M[fr][:3, :3] @ n_) for p_, n_, fr in DOTS]
    holes = []                 # (point, normal) of the gear's hole, on the face that is up
    for r_, a_ in GEAR_HOLES:
        a_ = math.radians(a_ + 45.0 * C["gear"] + 22.5)
        q = np.array([r_ * math.cos(a_), r_ * math.sin(a_), 0.0])
        if C["loose"]:
            holes += [(xform(M["loose"], q + (0, 0, h_)), M["loose"][:3, :3] @ np.array([0.0, 0.0, h_])) for h_ in (0.85, -0.85)]
        elif C["geared"]:
            holes.append((xform(Mb, on_drum(q + (0, 0, DH + 0.5))), Mb[:3, :3] @ D_TILT @ np.array([0.0, 0.0, 1.0])))
    return dict(view=view_deg, W=W, C=C, M=M, legs=legs, dots=dots, holes=holes, lens=xform(Mh, L_C - (0.0, 1.7, 0.0)), lens_dir=Mh[:3, :3] @ np.array([0.0, -1.0, 0.0]),
                mand=[[xform(Mh, q) for q in mandible(s, C["mand"])] for s in (1, -1)], eye=xform(Mb, RING_PT))


# seated once per view: the still's nearest foot stands on the feet row (the outline under it is row 72). The feet lie on a
# circle, so this differs by a pixel at most from view to view; nothing else ever moves it.
SEAT = {}
for _d, _v in ALL_DIRS:
    _P = pose(*channels("idle", 0), _v)
    SEAT[_v] = float(BOT_ROW - 1 - math.floor(max((-(np.array(l_[2]) @ UPV)) for l_ in _P["legs"].values())))
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; origin row per view: " + " ".join(f"{d} {SEAT[v]:.0f}" for d, v in ALL_DIRS))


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


_gap("drum", "gear", 9999.0)
_gap("front", "lens", 9999.0)
_gap("drum", "key", 1.2)
_gap("drum", "front", 1.6)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
LENS_ST, DOT_ON, ORDER = {}, {}, {}      # per view, taken from the still: the lens's pixels, the rivets that show, the legs from far to near


def shade(B, P, state=None):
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
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r], np.minimum(v, REG_T1[r] - 0.02), v)
    t0, t1, t2 = REG_T0[r], REG_T1[r], REG_T2[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1) + (lit > t2)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        lo = np.choose(pt, [np.full(t0.shape, -99.0), t0, t1, t2])
        hi = np.choose(pt, [t0, t1, t2, np.full(t0.shape, 99.0)])
        keep = same & (lit > lo - T_HYST) & (lit < hi + T_HYST)
        tone = np.where(keep, pt, tone)
    for _ in range(2):       # tone islands of one pixel join their neighbours
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (4,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(4):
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


def seg_px(a, b):
    """The pixels of a straight line, 8-connected, both ends included."""
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
    return [(a[0] + int(math.floor((b[0] - a[0]) * i / n + 0.5)), a[1] + int(math.floor((b[1] - a[1]) * i / n + 0.5)), i / n) for i in range(n + 1)]


def leg_px(joints, near):
    """{(x, y): (colour, depth)} of one leg: two bones two pixels thick (lit and dark), a one-pixel point, a brass knee."""
    lit, dark, point, kl, kd = LEG_COL[near]
    H, Kn, F = joints
    dH, dK, dF = (DIST - float(p @ VIEW) for p in (H, Kn, F))
    h, k, f = ipx(H), ipx(Kn), ipx(F)
    f = (f[0], min(f[1], BOT_ROW - 1))
    out = {}

    def bone(a, b, da, db, tip):
        pts = seg_px(a, b)
        flat_ = abs(b[0] - a[0]) > abs(b[1] - a[1])
        single = len(pts) - tip
        for i, (x, y, t) in enumerate(pts):          # the dark side first: the lit one always wins
            if i < single:
                out[(x, y + 1) if flat_ else (x + 1, y)] = (dark, da + (db - da) * t)
        for i, (x, y, t) in enumerate(pts):
            out[(x, y)] = (lit if i < single else point, da + (db - da) * t)

    n = max(abs(f[0] - k[0]), abs(f[1] - k[1]))
    bone(k, f, dK, dF, max(3, int(round(n * 0.42))))
    bone(h, k, dH, dK, 0)
    for dx, dy, c in ((-1, 0, kl), (0, -1, kl), (0, 0, kl), (1, 0, kd), (0, 1, kd), (1, 1, kd), (1, -1, kl), (-1, 1, kd)):
        out[(k[0] + dx, k[1] + dy)] = (c, dK - 1.0)
    return out


def stamp(img, dep, px, bias):
    """Lay a thin thing over the picture: its pixels where it is not behind the body, and one pixel of outline round them."""
    seen_ = {q: v for q, v in px.items() if 0 <= q[0] < CELL and 0 <= q[1] <= BOT_ROW and v[1] < dep[q[1], q[0]] + bias}
    for (x, y), (c, d) in seen_.items():
        for dy, dx in N4:
            q = (x + dx, y + dy)
            if q not in px and 0 <= q[0] < CELL and 0 <= q[1] <= BOT_ROW and d < dep[q[1], q[0]] + bias:
                img[q[1], q[0]] = C_OUT
    for (x, y), (c, d) in seen_.items():
        img[y, x] = c


def lens_paint(img, pts, state):
    """The lens from its list of pixels [(x, y, tone)]: 0 out, 1 dim, 2 burning, 3 wide open."""
    if not pts:
        return
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for x, y, t in pts:
        hd = max(abs(x - cx + 0.5), abs(y - cy + 0.5))
        if state == 0:
            c = C_LOFF_HI if hd <= 0.6 else C_LOFF
        elif state == 1:
            c = C_AMBER_D if hd <= 1.0 else C_DIM
        else:
            c = C_HEART if hd <= (1.0 if state == 2 else 1.6) else (C_AMBER if t >= 1 or state == 3 else C_AMBER_D)
        if 0 <= x < CELL and 0 <= y < BOT_ROW:
            img[y, x] = c


def compose(img, st, B, P, view, free):
    """The body's picture -> the whole frame: lens, rivets, outline, mandibles, legs. free: the body has turned over, so the
    small marks are worked out afresh instead of being taken from the still."""
    C = P["C"]
    img = img.copy()
    solid = st["solid"]
    dep = np.where(solid, B["dep"], 999.0)
    lx, ly = ipx(P["lens"])
    ys, xs = np.nonzero(st["reg"] == RI["lens"])
    raw = [(int(x), int(y), int(st["tone"][y, x])) for y, x in zip(ys, xs) if not st["line"][y, x]]
    if view not in LENS_ST:
        LENS_ST[view] = [(x - lx, y - ly, t) for x, y, t in raw] if len(raw) >= 3 else []
    if not free:
        for x, y, _ in raw:
            img[y, x] = REG_COL[RI["band"], 0]
        raw = [(lx + x, ly + y, t) for x, y, t in LENS_ST[view]]
    elif len(raw) < 3:
        raw = []
    lens_paint(img, raw, C["lens"])
    # ---- rivets
    on = []
    for i, (p, n) in enumerate(P["dots"]):
        x, y = ipx(p)
        on.append(0 <= x < CELL and 0 <= y < CELL and n @ VIEW > 0.28 and st["reg"][y, x] == RI["band"] and not st["line"][y, x]
                  and DIST - p @ VIEW < dep[y, x] + 1.5)
    if view not in DOT_ON:
        DOT_ON[view] = on
    for i, (p, n) in enumerate(P["dots"]):
        x, y = ipx(p)
        if (on[i] if free else (DOT_ON[view][i] and 0 <= x < CELL and 0 <= y < CELL and solid[y, x])):
            img[y, x] = C_RIVET
    # ---- the gear's hole: two pixels wide, one high, wherever that face of it can be seen
    for p, n in P["holes"]:
        x, y = ipx(p)
        if n @ VIEW > 0.22 * np.linalg.norm(n) and all(0 <= x + dx < CELL and 0 <= y < CELL and st["reg"][y, x + dx] in (RI["brass"], RI["web"])
                                                       and DIST - p @ VIEW < dep[y, x + dx] + 2.0 for dx in (0, -1)):
            img[y, x] = img[y, x - 1] = C_DARK
    # ---- the outline; its depth is that of the body beside it, so that a leg behind the body does not run over it
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    near_d = np.minimum.reduce([shifted(dep, dy, dx, 999.0) for dy, dx in N4])
    dep = np.where(ringm, near_d, dep)
    # ---- the ring on its back (entrance only): four pixels wide, always the same picture
    if C["eye"]:
        x, y = ipx(P["eye"])
        ink = [(-1, 0), (0, 0), (-2, 1), (1, 1), (-2, 2), (1, 2), (-1, 3), (0, 3)]
        for dx, dy in ink:
            for ey, ex in N4:
                if (dx + ex, dy + ey) not in ink:
                    img[y + dy + ey, x + dx + ex] = C_OUT
        for dx, dy in ink:
            img[y + dy, x + dx] = ci("e6eaf0") if dy < 2 and dx < 1 else C_RIVET
        RING_AT.append((x, y))
    # ---- the mandibles, then the legs from far to near
    def blade(q):
        out = {}
        a, b, c = (ipx(p) for p in q)
        d = [DIST - float(p @ VIEW) for p in q]
        for (u, v_, du, dv, col) in ((a, b, d[0], d[1], C_RIVET), (b, c, d[1], d[2], C_RIVET)):
            for x, y, t in seg_px(u, v_):
                out[(x, y)] = (col, du + (dv - du) * t)
        return out
    if view not in ORDER:
        ORDER[view] = sorted(LEGS, key=lambda l_: (float((P["legs"][l_][1] + P["legs"][l_][2]) @ VIEW * 0.5), l_))
    mid = {l_: float(P["legs"][l_][0] @ np.array([0.0, -1.0, 0.0])) for l_ in LEGS}
    if view not in NEAR:
        c_ = np.mean([mid[l_] for l_ in LEGS])
        NEAR[view] = {l_: (mid[l_] > c_ - 1.0) for l_ in LEGS}
    for l_ in ORDER[view]:
        if not NEAR[view][l_]:
            stamp(img, dep, leg_px(P["legs"][l_], False), 1.2)
    for q in P["mand"]:
        stamp(img, dep, blade(q), 1.0)
    for l_ in ORDER[view]:
        if NEAR[view][l_]:
            stamp(img, dep, leg_px(P["legs"][l_], True), 1.2)
    img[BOT_ROW + 1:, :] = -1
    return img


NEAR, RING_AT = {}, []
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


def run_clip(poses, deg, rigid, free_from=99):
    """Poses of one clip -> pictures. rigid (idle, walk): the body only ever moves by whole pixels, so every frame is shaded by
    itself and comes out the same picture; otherwise each frame holds on to the tones of the one before it."""
    global AY
    AY = SEAT[deg]
    bufs = []
    for P in poses:
        bufs.append(cast(P["W"]))
    out, state = [None] * len(poses), None
    for f, P in enumerate(poses):
        img, state, ref = shade(bufs[f], P, None if rigid else state)
        out[f] = (compose(img, state, bufs[f], P, deg, f >= free_from), ref)
    return out


for dname, deg in ([] if ENTER_ONLY else DIRS):
    st_ = run_clip([pose(*channels("idle", 0), deg)], deg, False)          # the still first: it fixes the marks and the legs' order
    for anim in (["idle"] if QUICK else ANIMS):
        fs = [0] if QUICK else list(range(FRAMES))
        res = run_clip([pose(*channels(anim, f), deg) for f in fs], deg, anim in ("idle", "walk"), 2 if anim == "death" else 99)
        for f in fs:
            cells[(dname, anim, f)], refs[(dname, anim, f)] = res[f]
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
if not QUICK:
    for dname, _ in ([] if ENTER_ONLY else DIRS):
        for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
            if (dname, anim, f) in cells:
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]

# ---- the entrance (south only)
enter = None
if not QUICK and (not PARTIAL or ENTER_ONLY):
    st_ = run_clip([pose(*channels("idle", 0), 0)], 0, False)[0][0]
    RING_AT.clear()
    enter = [im for im, _ in run_clip([pose(*enter_channels(f), 0) for f in range(12)], 0, False, 0)]
    if RING_AT:
        print(f"{TAG} the ring on its back, frames 0..5 (column, row of its top bar): " + " ".join(str(q) for q in RING_AT))
    enter[11] = st_.copy()
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_chain.png"), np.concatenate([to_rgba(im) for im in enter], 1))
    for f, im in enumerate(enter):
        ys, xs = np.nonzero(im >= 0)
        print(f"{TAG}   chain {f:2d}: rows {ys.min()}..{ys.max()}, cols {xs.min()}..{xs.max()}")

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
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
    subprocess.run(["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "enter_contact_3x.png"), "3", "303040", "6", os.path.join(OUT, "enter", f"{UNIT}_s_chain.png") + "@all"], timeout=60)
if not PARTIAL:
    look = [["node", os.path.join(HERE, "sheet.cjs"), "floors", os.path.join(OUT, "floors.png"), UNIT, OUT],
            ["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "eight.png"), "4", "303040,706040", "8", "--crop=8,16,64,60"]
            + [os.path.join(OUT, f"{UNIT}_{d}.png") for d, _ in ALL_DIRS],
            ["node", os.path.join(HERE, "sheet.cjs"), "grid", os.path.join(OUT, "corpses.png"), "3", "303040,706040", "8", "--crop=8,16,64,60"]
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
