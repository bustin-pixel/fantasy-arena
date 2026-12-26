"""Seraphiel the Forsworn (unit id `fallen_seraph`) -- the boss of the Fallen Cathedral: an angel in the ruin of his holy armour.

Started as a copy of ../seraph/seraph.py (proved first to redraw the approved Seraph: 48 of 48 files identical). The camera, the
light from the upper left, the outline and the export steps are the family's; a boss needs a 160 px cell and hard plates, so the
ray caster and the plate shading are the ones the big ones use (../spire_warden, ../forge_golem). Body, wings, halo, staff,
palette, poses, death and the entrance strip are new: nothing of the Seraph is left. Nothing here writes outside this folder.

WHO HE IS
  A giant, upright, proud. A long robe of ash-violet, worn at the hem; over it a broad stiff front panel of dirty ivory with a
  great cross of tarnished gold; a cuirass and tall pointed pauldrons of blackened gold; a wide sash of twisted rope; a hood drawn
  deep over a face that is only black, with two narrow burning gold eyes. Two burned wings, half open: every feather is a blade of
  its own, black-violet, with an ember edge. Over his head a broad heavy halo of gold, cracked through in two places. In the RIGHT
  hand a great crook of dark gold, a burning orb in its bend. Cell 160 px, foot anchor (80, 152).

HOW IT DOES NOT FLICKER
  A plate (a feather is one) is shaded as it stands in the still until it has clearly turned away from that; the eyes are a stamp
  that sits on the head; the embers brighten and fade in soft steps, one tone at a time, along the feathers.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle         the wings open and close like a slow breath, embers creep out along the feather edges, the orb smoulders.
  walk         a slow, upright stride; the staff walks with him, planted beside him.
  attack       1 the staff is lifted; 2 raised, the wings gathered back; 3 THE BLOW: brought forward, the orb flares on his facing
               line (x = 0) in every view; 4, 5 held; 6 coming back; 7 the still.
  walk_attack  the attack from the hips up, pixel for pixel, lowered by the walk's bob, over a short walk.
  death        the halo breaks in two and falls, the wings burn away from the tips, he sinks on his knees, then forward.
  sink         (facing s only, 18 frames, 192 px cell, anchor (96, 184), out/enter/) he comes down holy, all gold; it goes out.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/cathedral_seraphiel/fallen_seraph.py --
    [--quick | --dirs se,ne | --anims attack | --sink | --frames 3,4 | --ss 3 | --height N | --no-gif | --margins | --flicker]

Model axes: +X is HIS LEFT, -Y is forward, Z is up; 0.011 is about a pixel.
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
UNIT = "fallen_seraph"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL0, CELL_SINK = 160, 192          # a boss: a 160 px square cell, anchor (cell / 2, cell - 8); the entrance strip 192
CELL = CELL0
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 122))   # px, outline to outline, standing, facing south, halo and all
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims")) or "--sink" in ARGV
FLOORS = ("202030", "304050", "301020", "304030", "504030")       # the floors of the cathedral
BG_DARK = "303040"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
HALF = KEY + VIEW; HALF /= np.linalg.norm(HALF)                    # where polished metal throws the key back at the camera


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell.
OUTLINE, JOINT = "0b070f", "1b1522"
A1 = "3a2a20"                                                                    # gold gone black
V1, V2, V3, V4, V5 = "2c2338", "3f3348", "5b4c6b", "7a6a8c", "b9a8c9"            # ash-violet
F1, F2, F3, F4 = "241c2c", "382c42", "4a3d52", "6a5b74"                          # the burned feathers
I0, I1, I2, I3, I4 = "5e5248", "93866f", "c4b799", "e9dfc8", "fbf6e6"            # dirty ivory
G0, G1, G2, G3, G4 = "2a1b10", "5a3d18", "8f6420", "c48a34", "e8b04b"            # blackened gold to tarnished gold
G5 = "ffdc8a"                                                                    # gold that burns
E0, E1, E2 = "7a2f18", "c2571f", "f0a040"                                        # embers
R1, R2 = "7d5c38", "b08a58"                                                      # rope
WHITE = "fffdf2"
RAMPS = {  # six tones, dark to light
    "robe":    (JOINT, V1, V2, V3, V4, V5),
    "armor":   (G0, A1, G1, G2, G3, G4),
    "gold":    (G0, G1, G2, G3, G4, G5),
    "staff":   (G0, G1, G2, G2, G3, G5),
    "ivory":   (I0, I1, I2, I3, I3, I4),
    "cross":   (G1, G2, G3, G4, G4, G5),
    "rope":    (G0, G1, R1, R2, R2, I2),
    "feather": (JOINT, F1, F2, F3, F4, F4),
    "covert":  (JOINT, F1, F2, F3, F4, V4),
    "ember":   (E0, E0, E1, E1, E2, G5),
    "lining":  (OUTLINE, OUTLINE, JOINT, JOINT, V1, V1),
    "core":    (OUTLINE,) * 6,
    "orb":     (E1, E2, G4, G5, WHITE, WHITE),
}
HOLY = {   # the same pieces while he still seems holy (the entrance)
    "robe":    (G2, I1, I2, I3, I4, WHITE),
    "armor":   (G1, G2, G3, G4, G5, WHITE),
    "gold":    (G2, G3, G4, G4, G5, WHITE),
    "staff":   (G2, G3, G4, G4, G5, WHITE),
    "ivory":   (I2, I2, I3, I4, WHITE, WHITE),
    "cross":   (G2, G3, G4, G4, G5, G5),
    "rope":    (G2, G3, G4, G5, G5, I4),
    "feather": (G3, G4, G5, I4, WHITE, WHITE),
    "covert":  (G4, G5, I3, I4, WHITE, WHITE),
    "ember":   (G3, G4, G4, G5, G5, WHITE),
    "lining":  (G1, G2, G2, G3, G3, G3),
    "core":    (G5, G5, G5, G5, G5, G5),
    "orb":     (G4, G5, G5, WHITE, WHITE, WHITE),
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT = ci(OUTLINE), ci(JOINT)
C_G = [ci(c) for c in (G0, G1, G2, G3, G4, G5)]
C_E = [ci(c) for c in (E0, E1, E2, G5, WHITE)]
REG_NAMES = list(RAMPS)
RI = {r: i for i, r in enumerate(REG_NAMES)}
REG_COL = np.array([[ci(c) for c in RAMPS[r]] for r in REG_NAMES])
HOLY_COL = np.array([[ci(c) for c in HOLY[r]] for r in REG_NAMES])
REG_W = np.array([{"core": 0.8, "ember": 1.6, "orb": 1.6, "gold": 1.35, "staff": 1.4}.get(r, 1.0) for r in REG_NAMES])
TONES = np.array([0.12, 0.42, 0.66, 0.84, 0.985])     # N.L where one tone becomes the next (the sixth is for highlights)
SHADE = float(arg("--shade", 0.34))                    # how much darker a cast shadow makes a plate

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


def _h3(i, j, k):
    v = np.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - np.floor(v)


def noise3(P, cell):
    """Smooth value noise in [0, 1] over 3D points (a lattice of hashed values, blended)."""
    Q = P / cell
    I = np.floor(Q)
    Fr = Q - I
    Fr = Fr * Fr * (3 - 2 * Fr)
    out = np.zeros(len(P))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = ((Fr[:, 0] if dx else 1 - Fr[:, 0]) * (Fr[:, 1] if dy else 1 - Fr[:, 1]) * (Fr[:, 2] if dz else 1 - Fr[:, 2]))
                out += w * _h3(I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz)
    return out


def unitv_rows(V):
    V = np.array(V, dtype=float)
    return V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-9)


def S4(sx, sy, sz):
    M = np.eye(4)
    M[0, 0], M[1, 1], M[2, 2] = sx, sy, sz
    return M


# ------------------------------------------------------- turned and bevelled shapes ----
def cyl(r1, r2, z0, z1, bev=0.0, seg=20, n=2.0):
    """A turned piece along Z: r1 at z0, r2 at z1, its rims broken by a bevel."""
    if bev <= 0:
        return loft([ring(z0, r1, r1, 0, 0, n, seg), ring(z1, r2, r2, 0, 0, n, seg)])
    return loft([ring(z0, r1 - bev, r1 - bev, 0, 0, n, seg), ring(z0 + bev, r1, r1, 0, 0, n, seg),
                 ring(z1 - bev, r2, r2, 0, 0, n, seg), ring(z1, r2 - bev, r2 - bev, 0, 0, n, seg)])


def lathe(secs, seg=22, n=2.0, sub=1):
    """Turned along Z through (z, r)."""
    return tube([(z, r, r, 0.0, 0.0, n) for z, r in secs], seg, sub)


def slab(size, bev=0.02, top=(1.0, 1.0), bot=(1.0, 1.0)):
    """A plate: a box with every edge bevelled (flat faces, hard edges)."""
    hx, hy, hz = (0.5 * s for s in size)
    b = min(bev, 0.45 * min(size))

    def oct_(z, x, y):
        c = min(b, 0.45 * min(x, y))
        return [(x, -y + c, z), (x, y - c, z), (x - c, y, z), (-x + c, y, z), (-x, y - c, z), (-x, -y + c, z), (-x + c, -y, z), (x - c, -y, z)]
    xb, yb, xt, yt = hx * bot[0], hy * bot[1], hx * top[0], hy * top[1]
    return loft([oct_(-hz, xb - b, yb - b), oct_(-hz + b, xb, yb), oct_(hz - b, xt, yt), oct_(hz, xt - b, yt - b)])


def hull(secs, seg=44, sub=3, n=3.4):
    """A shell through (z, half width, y of its front, y of its back)."""
    return tube([(z, rx, (yb - yf) / 2, 0.0, (yb + yf) / 2, n) for z, rx, yf, yb in secs], seg, sub)



# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V, F, N (per corner), attr (per vertex), reg, m, bias, spec, caster, blk, seams, show, edge, paint, dyn)


def part(name, geo, m, reg="robe", bias=0.0, spec=0.0, caster=True, at=None, turn=None, blk=None, crease=34.0, seams=None, show=None,
         edge=True, attr=None, paint=None, dyn=False):
    """One piece. m = the matrix it hangs on; turn (3x3) and at place it there. spec > 0: a streak of polish that wide (degrees).
    seams(points) -> panel number: a line is cut where it changes. show = drawn only in poses that ask for this tag.
    paint(points) -> 0 its own ramp, 1.. = gold (see shade). dyn = cloth or bow: its points are worked out anew in every pose."""
    V = np.array(geo[0], dtype=float)
    if turn is not None:
        V = V @ np.asarray(turn).T
    if at is not None:
        V = V + np.asarray(at, dtype=float)
    F = np.array([(f[0], f[i], f[i + 1]) for f in geo[1] for i in range(1, len(f) - 1)], dtype=np.int64)
    c = V.mean(0)
    if float(np.einsum("ij,ij->i", V[F[:, 0]] - c, np.cross(V[F[:, 1]] - c, V[F[:, 2]] - c)).sum()) < 0:
        F = F[:, ::-1]
    X = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])          # area-weighted
    if not dyn:
        keep = np.linalg.norm(X, axis=1) > 1e-10
        F, X = F[keep], X[keep]
    U = unitv_rows(X)
    key = np.round(V * 2e4).astype(np.int64)                                # corners at one place are one corner
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = np.asarray(inv).reshape(-1)
    at_v = [[] for _ in range(int(inv.max()) + 1)]
    for t, tri in enumerate(F):
        for v in tri:
            at_v[inv[v]].append(t)
    cc = math.cos(math.radians(crease))
    N = np.zeros((len(F), 3, 3))
    for v, ts in enumerate(at_v):
        if not ts:
            continue
        ts = np.array(ts)
        near = (U[ts] @ U[ts].T) > cc
        S = near.astype(float) @ X[ts]
        for q, t in enumerate(ts):
            for k_ in range(3):
                if inv[F[t, k_]] == v:
                    N[t, k_] = S[q]
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    PARTS.append(dict(name=name, V=V, F=F, N=N, attr=np.zeros(len(V)) if attr is None else np.array(attr, dtype=float), reg=RI[reg], m=m,
                      bias=bias, spec=spec, caster=caster and show is None, blk=blk or name, seams=seams, show=show, edge=edge, paint=paint, dyn=dyn))
    return PARTS[-1]


def corner_normals(V, F):
    """Smooth normals of a sheet or a tube -> per triangle corner."""
    X = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    S = np.zeros_like(V)
    for k_ in range(3):
        np.add.at(S, F[:, k_], X)
    return unitv_rows(S)[F]


def ang(x, y):
    """Degrees round the body: 0 its front, + its left, 180 its back."""
    return np.degrees(np.arctan2(x, -y))


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def sm(t):
    return np.clip(t, 0.0, 1.0) ** 2 * (3.0 - 2.0 * np.clip(t, 0.0, 1.0))


# --- proportions: a giant, slender under the armour, long in the robe
Z_HIP, Z_WAIST = 0.570, 0.650
NECK = np.array([0.000, -0.008, 0.965])
SHO_R, SHO_L = np.array([-0.205, 0.000, 0.888]), np.array([0.205, 0.000, 0.888])
UA, FA, FIST = 0.215, 0.190, 0.048        # upper arm, forearm to the wrist, wrist to the middle of the fist
HIP_R, HIP_L = np.array([-0.072, 0.000, Z_HIP]), np.array([0.072, 0.000, Z_HIP])
TH, SH = 0.250, 0.240
ANKLE = np.array([0.0, 0.020, 0.085])
FEET0 = ((0.090, -0.115, 0.0, 12.0, 0.0), (-0.092, -0.020, 0.0, -16.0, 0.0))          # left (+X), right: x, y, z, toe-out, pitch
C_H = 0.112                               # the middle of the face above the neck

# --- the trunk (B): a cuirass of blackened gold with a keel, edged in brighter gold
CHEST = [(0.640, 0.128, 0.104, 0, 0.0, 2.1), (0.690, 0.140, 0.114, 0, 0.0, 2.1), (0.770, 0.166, 0.134, 0, -0.006, 2.1), (0.850, 0.186, 0.142, 0, -0.008, 2.2),
         (0.905, 0.172, 0.128, 0, 0.0, 2.2), (0.950, 0.120, 0.100, 0, 0.0, 2.0)]


def keel(P):
    """The breast stands out to a ridge down its middle."""
    V = np.array(P, dtype=float)
    w = np.clip(1.0 - np.abs(V[:, 0]) / 0.10, 0, 1) * (V[:, 1] < 0) * np.clip((V[:, 2] - 0.66) / 0.08, 0, 1) * np.clip((0.95 - V[:, 2]) / 0.08, 0, 1)
    V[:, 1] -= 0.026 * w
    return V.tolist()


def chest_seams(P):
    ax = np.abs(P[:, 0])
    return np.where(P[:, 1] < 0, np.digitize(P[:, 2] - 0.55 * ax, [0.700, 0.752]) + 4 * (P[:, 0] > 0) * (P[:, 2] - 0.55 * ax > 0.752), np.digitize(P[:, 2], [0.720, 0.800]))


def chest_paint(P):
    ax = np.abs(P[:, 0])
    e = P[:, 2] - 0.55 * ax - 0.752
    return np.where((P[:, 1] < 0) & (e > 0.0) & (e < 0.016), 1, 0)


_c = tube(CHEST, 40, 3)
part("chest", (keel(_c[0]), _c[1]), "B", "armor", bias=0.02, spec=7.0, seams=chest_seams, paint=chest_paint, crease=24.0)
part("j_neck", superellipsoid(0.20, 0.20, 0.10, 1, 1, 16, 8, (0.0, 0.0, 0.965)), "B", "core", caster=False, edge=False)
part("pelvis", tube([(0.500, 0.105, 0.088, 0, 0, 2.2), (0.560, 0.122, 0.100, 0, 0, 2.2), (0.660, 0.124, 0.102, 0, 0, 2.2)], 28, 2), "P", "robe", caster=False)


# --- the hood (H; its origin is the neck): it falls on the shoulders, its brow stands far out over the face, its peak hangs back
def hood_cut(P):
    """Folds: it hangs in three or four long ones at the sides and the back."""
    V = np.array(P, dtype=float)
    a = np.arctan2(V[:, 0], -V[:, 1])
    low = np.clip((0.13 - V[:, 2]) / 0.20, 0, 1)
    k = 1.0 + 0.055 * low * np.cos(7 * a + 0.4) * (np.abs(a) > 0.8)
    V[:, 0] *= k
    V[:, 1] *= k
    return V.tolist()


_h = tube([(-0.115, 0.215, 0.165, 0, 0.004, 2.1), (-0.075, 0.180, 0.152, 0, 0.004, 2.1), (-0.030, 0.140, 0.138, 0, 0.004, 2.0), (0.030, 0.128, 0.134, 0, 0.010, 2.0), (0.100, 0.134, 0.142, 0, 0.012, 2.0),
           (0.165, 0.124, 0.138, 0, 0.014, 2.0), (0.214, 0.096, 0.118, 0, 0.020, 2.0), (0.248, 0.056, 0.078, 0, 0.030, 2.0), (0.268, 0.004, 0.006, 0, 0.052, 2.0)], 44, 3)
part("hood", (hood_cut(_h[0]), _h[1]), "H", "robe", bias=0.03)


def hood_loop(kx, kz, dy, n=40):
    """The opening of the hood: a pointed arch, its brow far out, closing under the chin. kx, kz: how much wider, taller; dy: how far back."""
    out = []
    for i in range(n):
        q = 2 * math.pi * i / n
        up = math.sin(q)
        x = 0.100 * kx * _pw(math.cos(q), 0.90) * (1.0 - 0.20 * max(-up, 0.0) - 0.12 * max(up, 0.0) ** 2)
        out.append((x, -0.158 - 0.054 * max(up, 0.0) ** 1.4 + 0.016 * max(-up, 0.0) + dy, C_H + (0.108 * kz if up > 0 else 0.116 * kx) * up))
    return out


part("face", superellipsoid(0.200, 0.250, 0.228, 0.95, 0.95, 26, 16, (0.0, -0.046, C_H - 0.004)), "H", "core", caster=False, edge=False)
part("brow", loft([hood_loop(0.95, 0.72, 0.050), hood_loop(0.97, 0.75, 0.004), hood_loop(1.04, 0.83, -0.006), hood_loop(1.14, 0.98, 0.012), hood_loop(1.22, 1.13, 0.050), hood_loop(1.26, 1.25, 0.100), hood_loop(1.24, 1.33, 0.150), hood_loop(1.12, 1.40, 0.200)], (False, False)), "H", "robe", bias=0.08, caster=False, blk="hood")
EYE_L, EYE_R = np.array([0.042, -0.170, C_H + 0.002]), np.array([-0.042, -0.170, C_H + 0.002])

# --- the halo (hangs over the head, a little askew): a broad heavy ring in two pieces; what is broken out of it closes only while he is holy
HALO_R0, HALO_R1, HALO_T = 0.116, 0.206, 0.050
HALO_GAP = ((-62.0, 5.5), (128.0, 7.5))              # the two cracks: where (degrees from the front, + to his left), half width


def halo_arc(a0, a1, jag=True):
    n = max(3, int(abs(a1 - a0) / 7.0))
    rings = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        sec = [(HALO_R0, -0.30), (HALO_R0 + 0.010, -0.5), (HALO_R1 - 0.012, -0.5), (HALO_R1, -0.18), (HALO_R1, 0.18), (HALO_R1 - 0.014, 0.5), (HALO_R0 + 0.012, 0.5), (HALO_R0, 0.30)]
        r_ = []
        for k, (r, z) in enumerate(sec):
            j = (3.2 * math.sin(k * 2.4 + a0) if jag and i in (0, n) else 0.0)          # broken, not cut
            q = math.radians(a + j)
            r_.append((r * math.sin(q), -r * math.cos(q), z * HALO_T))
        rings.append(r_)
    return loft(rings)


def halo_seams(P):
    r = np.hypot(P[:, 0], P[:, 1])
    return np.where(P[:, 2] > 0.012, np.digitize(r, [0.142, 0.180]), 7)


(_g0, _w0), (_g1, _w1) = HALO_GAP
part("halo_a", halo_arc(_g0 + _w0, _g1 - _w1), "halo_a", "gold", bias=0.05, spec=9.0, caster=False, crease=26.0, seams=halo_seams)
part("halo_b", halo_arc(_g1 + _w1, _g0 + 360.0 - _w0), "halo_b", "gold", bias=0.05, spec=9.0, caster=False, crease=26.0, seams=halo_seams)
part("halo_f0", halo_arc(_g0 - _w0 - 3, _g0 + _w0 + 3, False), "halo_a", "gold", bias=0.05, caster=False, crease=26.0, seams=halo_seams, show="whole", blk="halo_a")
part("halo_f1", halo_arc(_g1 - _w1 - 3, _g1 + _w1 + 3, False), "halo_a", "gold", bias=0.05, caster=False, crease=26.0, seams=halo_seams, show="whole", blk="halo_a")

# --- the pauldrons (SR / SL): a tall fluted spire over two lames, every edge gold
SPIRE = [(-0.012, 0.126), (0.010, 0.122), (0.040, 0.098), (0.074, 0.070), (0.118, 0.047), (0.176, 0.030), (0.250, 0.015), (0.330, 0.001)]


def fluted(rows, n=16, k=0.10):
    """A turned piece with ridges: every other corner stands out."""
    return loft([[(r * (1.0 + (k if i % 2 == 0 else -k)) * math.cos(2 * math.pi * i / n), r * (1.0 + (k if i % 2 == 0 else -k)) * math.sin(2 * math.pi * i / n), z) for i in range(n)] for z, r in rows])


def folds(m, ph):
    """Falling folds in a sleeve: none at the elbow, deep at its mouth."""
    V_, F_ = m
    out = []
    for x, y, z in V_:
        k = min(max((0.03 - z) / 0.20, 0.0), 1.0)
        cy = 0.066 * k ** 1.4
        q = 1.0 + 0.105 * k * math.cos(6.0 * math.atan2(x, y - cy) + ph + 1.5 * k)
        out.append((x * q, cy + (y - cy) * q, z))
    return out, F_


for _n, _s in (("r", -1), ("l", 1)):
    SM, _R = "S" + _n.upper(), rot("y", 24.0 * _s) @ S4(1.0, 0.92, 1.0)[:3, :3]
    _at = (0.030 * _s, 0.0, 0.004)
    part(f"spire_{_n}", fluted(SPIRE), SM, "armor", at=_at, turn=_R, bias=0.06, crease=16.0)
    part(f"spirerim_{_n}", loft([ring(z, r, r, 0, 0, 2.0, 32) for z, r in ((-0.024, 0.126), (-0.022, 0.140), (-0.002, 0.142), (0.004, 0.130))], (False, False)), SM, "gold", at=_at, turn=_R, caster=False, blk=f"spire_{_n}", edge=False)
    for _k, _rows in enumerate(([(-0.072, 0.138), (-0.030, 0.128), (-0.008, 0.112)], [(-0.122, 0.142), (-0.080, 0.136), (-0.050, 0.120)])):
        part(f"lame{_k}_{_n}", lathe(_rows, 30, 2.1), SM, "armor", at=_at, turn=_R, bias=0.0 - 0.03 * _k, spec=6.0, caster=_k == 0)
        _z, _r = _rows[0]
        part(f"lamer{_k}_{_n}", loft([ring(z, r, r, 0, 0, 2.1, 30) for z, r in ((_z - 0.006, _r - 0.004), (_z - 0.005, _r + 0.006), (_z + 0.008, _r + 0.005), (_z + 0.011, _r - 0.004))], (False, False)), SM, "gold",
             at=_at, turn=_R, caster=False, blk=f"lame{_k}_{_n}", edge=False)
# --- the arms: a robe's wide sleeve, its mouth hanging open under the wrist; gauntlets
    part(f"ua_{_n}", tube([(-0.225, 0.062, 0.064), (-0.120, 0.066, 0.068), (0.010, 0.060, 0.060)], 18, 2), f"ua_{_n}", "robe", bias=0.0)
    part(f"sleeve_{_n}", folds(tube([(0.045, 0.030, 0.030, 0, 0.0), (0.030, 0.058, 0.060, 0, 0.0), (-0.040, 0.066, 0.074, 0, 0.010), (-0.110, 0.074, 0.102, 0, 0.034), (-0.168, 0.086, 0.146, 0, 0.066), (-0.176, 0.084, 0.144, 0, 0.066)], 48, 2, caps=(True, False)), 0.0 if _n == "r" else 1.1),
         f"fa_{_n}", "robe", bias=0.03, caster=False)
    part(f"fa_{_n}", lathe([(-0.205, 0.038), (-0.198, 0.046), (-0.150, 0.050), (-0.080, 0.056), (-0.020, 0.050)], 20), f"fa_{_n}", "armor", spec=8.0, caster=False)
    part(f"wrist_{_n}", lathe([(-0.196, 0.044), (-0.193, 0.054), (-0.176, 0.055), (-0.172, 0.046)], 18), f"fa_{_n}", "gold", caster=False, blk=f"fa_{_n}")
    part(f"foot_{_n}", tube([(0.000, 0.050, 0.118, 0, -0.048, 2.2), (0.012, 0.056, 0.128, 0, -0.050, 2.2), (0.036, 0.052, 0.110, 0, -0.036, 2.2), (0.075, 0.048, 0.066, 0, 0.006, 2.2), (0.110, 0.047, 0.052, 0, 0.018, 2.0)], 26, 2), f"foot_{_n}", "armor", bias=0.04,
         seams=lambda P: np.where(P[:, 2] > 0.020, np.digitize(P[:, 1], [-0.110, -0.068, -0.030]), 9), caster=False)
    part(f"sh_{_n}", tube([(-0.235, 0.046, 0.050, 0, 0.0), (-0.120, 0.056, 0.060, 0, 0.006), (0.000, 0.052, 0.054, 0, 0.0)], 18, 2), f"sh_{_n}", "armor", caster=False)
part("fist_r", superellipsoid(0.090, 0.100, 0.088, 0.55, 0.55, 20, 12, (0.0, -0.004, -FA - FIST)), "fa_r", "armor", bias=0.05, caster=False, spec=9.0)
part("knuck_r", slab((0.088, 0.036, 0.040), 0.012), "fa_r", "armor", at=(0.0, -0.044, -FA - FIST + 0.020), bias=0.14, caster=False)
part("palm_l", superellipsoid(0.084, 0.056, 0.086, 0.6, 0.6, 18, 10, (0.0, -0.002, -FA - 0.040)), "fa_l", "armor", bias=0.05, caster=False, spec=9.0)
for _k, (_x, _l, _o) in enumerate(((-0.030, 0.080, -0.004), (0.001, 0.096, -0.012), (0.031, 0.078, 0.0))):         # the fingers, a little bent, pointed
    _p0 = np.array([_x, -0.004, -FA - 0.074])
    part(f"fing{_k}_l", sweep([_p0, _p0 + (0.15 * _x, _o - 0.004, -0.45 * _l), _p0 + (0.25 * _x, _o - 0.022, -0.80 * _l), _p0 + (0.20 * _x, _o - 0.044, -_l)], lambda t: 0.0185 - 0.0135 * t ** 1.6, 6), "fa_l", "armor", bias=0.10, caster=False, blk="fing")
part("thumb_l", sweep([(-0.036, -0.014, -FA - 0.030), (-0.056, -0.030, -FA - 0.056), (-0.058, -0.044, -FA - 0.092)], lambda t: 0.018 - 0.012 * t, 6), "fa_l", "armor", bias=0.10, caster=False)

# ---- THE ROBE below the sash: a closed bell of cloth, worn at the hem. Worked out anew in every pose.
RO_NU, RO_NV, RO_TOP, RO_HEM = 96, 16, 0.655, 0.044
RO_U = np.array([i / RO_NU for _ in range(RO_NV + 1) for i in range(RO_NU)])
RO_V = np.array([j / RO_NV for j in range(RO_NV + 1) for _ in range(RO_NU)])
RO_D = RO_U * 360.0                                               # degrees round him: 0 his front
RO_CUT = [(34, 9, 0.040), (58, 10, 0.058), (84, 9, 0.034), (109, 12, 0.066), (140, 10, 0.040), (166, 10, 0.058), (193, 12, 0.036), (221, 11, 0.066), (252, 10, 0.040), (276, 11, 0.060), (302, 9, 0.034), (327, 10, 0.052)]


def ragged(d, cuts, wob=0.008):
    z = wob * np.sin(np.radians(d) * 13.0 + 1.3)
    for c, w, dep in cuts:
        z = np.maximum(z, dep * np.maximum(0.0, 1.0 - np.abs(d - c) / w))
    return z


RO_RAG = ragged(RO_D, RO_CUT) + 0.022 * np.exp(-((((RO_D + 180) % 360 - 180) / 34.0) ** 2))       # a little shorter in front: his feet show


def robe_r(d, v, z, flare=0.0, flap=0.0, ph=0.0, legs=None, folds=1.0, cols=RO_NU, closed=True):
    """How far the cloth stands from his middle in the direction d (degrees) at height z."""
    a = np.radians(d)
    k = 1.0 + flare * v ** 1.5
    rx, ry = (0.128 + 0.150 * v ** 0.95) * k, (0.106 + 0.140 * v ** 0.95) * k
    f = 1.0 + folds * (0.060 * v ** 0.7 * np.cos(9 * a + 0.9) + 0.026 * v * np.cos(14 * a + 2.1))
    if flap:
        f = f + 0.9 * flap * v ** 1.5 * np.cos(3 * a - ph)
    n = np.stack([np.sin(a), -np.cos(a)], 1)
    r = np.sqrt((rx * n[:, 0]) ** 2 + (ry * n[:, 1]) ** 2) * f
    if legs is not None:                 # the legs push it out from inside
        L, R = legs
        dz = (z[:, None] - L[None, :, 2]) / 0.085
        h = n @ L[:, :2].T + R[None, :] * np.sqrt(np.clip(1 - dz ** 2, 0, 1)) + 0.012
        h = np.where(np.abs(dz) < 1, h, 0.0).max(1).reshape(-1, cols)
        for j in range(1, len(h)):       # what stands out over a knee hangs down from there
            h[j] = np.maximum(h[j], h[j - 1] - 0.002)
        for j in range(len(h) - 2, -1, -1):
            h[j] = np.maximum(h[j], h[j + 1] - 0.014)
        h0 = h.copy()
        for _ in range(8):
            if closed:
                h = 0.25 * np.roll(h, 1, 1) + 0.5 * h + 0.25 * np.roll(h, -1, 1)
            else:
                h[:, 1:-1] = 0.25 * h[:, :-2] + 0.5 * h[:, 1:-1] + 0.25 * h[:, 2:]
        h = np.maximum(h, h0 - 0.004)
        for _ in range(3):
            h[1:-1] = 0.25 * h[:-2] + 0.5 * h[1:-1] + 0.25 * h[2:]
        h = h.reshape(-1)
        h = np.minimum(h, r + 0.30 * np.clip(v - 0.06, 0, 1))                # never out over the sash
        r = np.where(h > r - 0.02, np.maximum(r, h) + 0.25 * np.clip(0.02 - np.abs(h - r), 0, 0.02), r)
    return r, n


def robe_sheet(flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, legs=None):
    v = RO_V
    z = RO_TOP - (RO_TOP - RO_HEM - RO_RAG) * v
    if flap:
        z = z + flap * v ** 2 * np.sin(2 * np.radians(RO_D) + ph)
    r, n = robe_r(RO_D, v, z, flare, flap, ph, legs)
    return np.stack([r * n[:, 0] + sway[0] * v ** 1.5, r * n[:, 1] + sway[1] * v ** 1.5, z], 1)


part("robe", (robe_sheet().tolist(), band(lambda u, v: (0, 0, 0), RO_NU, RO_NV)[1]), "G", "robe", bias=0.05, caster=False, dyn=True, attr=RO_V)

# ---- THE FRONT PANEL: broad, stiff, dirty ivory, the great cross on it. It lies on the robe and has no folds of its own.
PA_NU, PA_NV = 20, 18
PA_U = np.array([i / PA_NU for _ in range(PA_NV + 1) for i in range(PA_NU + 1)])
PA_V = np.array([j / PA_NV for j in range(PA_NV + 1) for _ in range(PA_NU + 1)])
PA_TOP, PA_HEM = 0.668, 0.086
PA_W = 0.104 + 0.042 * PA_V                                       # half its width


def panel_sheet(robe, flap=0.0, ph=0.0):
    """It hangs over the front of the robe as that stands in this pose: over a knee it is pushed out, and falls straight from there."""
    P = robe.reshape(RO_NV + 1, RO_NU, 3)
    q = RO_NU // 4 - 2
    P = np.concatenate([P[:, -q:], P[:, :q + 1]], 1)                                      # his front, from right to left
    X, Z = ((2 * PA_U - 1.0) * PA_W).reshape(PA_NV + 1, -1), (PA_TOP - (PA_TOP - PA_HEM) * PA_V).reshape(PA_NV + 1, -1)
    Y = np.zeros_like(X)
    for j in range(PA_NV + 1):
        i = min(max((RO_TOP - Z[j, 0]) / (RO_TOP - RO_HEM - 0.022), 0.0), 1.0) * RO_NV
        i0 = min(int(i), RO_NV - 1)
        row = P[i0] + (P[i0 + 1] - P[i0]) * (i - i0)
        o = np.argsort(row[:, 0])
        Y[j] = np.minimum.reduce([np.interp(X[j] + d, row[o, 0], row[o, 1]) for d in (-0.030, -0.015, 0.0, 0.015, 0.030)])
        if j:
            Y[j] = np.minimum(Y[j], Y[j - 1] + 0.003)
    for _ in range(4):
        S = Y.copy()
        S[:, 1:-1] = 0.25 * Y[:, :-2] + 0.5 * Y[:, 1:-1] + 0.25 * Y[:, 2:]
        Y = np.minimum(S, Y + 0.004)
    Y = np.minimum(Y, Y.min(1, keepdims=True) + 0.034)                                    # stiff: it does not wrap round him
    v = PA_V
    return np.stack([X.reshape(-1), Y.reshape(-1) - 0.016 - flap * v ** 2 * (0.8 + math.cos(ph)), Z.reshape(-1) + 0.008 * np.abs(np.sin(PA_U * 9.0)) * (PA_V > 0.99)], 1)


part("panel", (panel_sheet(robe_sheet()).tolist(), grid(lambda u, v: (0, 0, 0), PA_NU, PA_NV)[1]), "G", "ivory", bias=0.02, caster=False, dyn=True,
     attr=np.minimum(np.minimum(PA_U, 1 - PA_U) * 2 * PA_W, (1 - PA_V) * (PA_TOP - PA_HEM)))


def cross_paint(P):
    """On the panel, by where its cloth hangs at rest: a tall cross, its ends spread."""
    x, z = P[..., 0], P[..., 2]
    zc, up, dn, arm = 0.436, 0.112, 0.224, 0.090
    dz = z - zc
    vert = (np.abs(x) < 0.0225 + 0.014 * np.clip((np.abs(np.where(dz > 0, dz / up, dz / dn)) - 0.72) / 0.28, 0, 1)) & (dz < up) & (dz > -dn)
    hor = (np.abs(dz) < 0.0235 + 0.015 * np.clip((np.abs(x) / arm - 0.66) / 0.34, 0, 1)) & (np.abs(x) < arm)
    return vert | hor


# ---- THE SASH: rope, wound twice round the waist, knotted on his left; two ends hang down
def rope_ring(z, rx, ry, r):
    return loft([ring(z + r * math.sin(q), rx + r * 0.8 * math.cos(q), ry + r * 0.8 * math.cos(q), 0, 0, 2.1, 40) for q in np.linspace(-math.pi / 2, math.pi / 2, 7)], (False, False))


for _k, _z in enumerate((0.668, 0.624)):
    part(f"rope{_k}", rope_ring(_z, 0.134 + 0.006 * _k, 0.114 + 0.008 * _k, 0.023), "P", "rope", bias=0.08, caster=False,
         seams=lambda P, z0=_z, o=_k: np.floor((np.degrees(np.arctan2(P[:, 0], -P[:, 1])) + 360.0) / 20.0 + (P[:, 2] - z0) / 0.050 + 0.5 * o).astype(int))
KNOT = np.array([0.128, -0.082, 0.640])
part("knot", superellipsoid(0.062, 0.056, 0.070, 0.9, 0.9, 12, 8, tuple(KNOT)), "P", "rope", bias=0.14, caster=False)
for _k, (_l, _dx) in enumerate(((0.300, 0.020), (0.215, 0.052))):
    _pt = [KNOT + (_dx * t ** 0.8, -0.020 - 0.050 * t, -_l * t) for t in np.linspace(0, 1, 9)]
    part(f"tail{_k}", sweep(_pt, 0.0165, 8, up=(0, 1, 0)), "tail", "rope", bias=0.10, caster=False, seams=lambda P: np.floor((P[:, 2] + 0.9 * P[:, 0]) / 0.034).astype(int))
    part(f"tassel{_k}", tube([(-0.075, 0.029, 0.027, 0, 0), (-0.030, 0.024, 0.022, 0, 0), (-0.010, 0.017, 0.017, 0, 0), (0.004, 0.024, 0.024, 0, 0), (0.020, 0.020, 0.020, 0, 0)], 10, 1), "tail", "rope", at=_pt[-1], bias=0.12, caster=False)

# ---- THE STAFF (its own space: +Z up the shaft from its foot, +X the way the crook turns)
ST_GRIP, ST_R, ST_D, ST_C = 0.630, 0.0205, 0.100, 1.245            # where he holds it; the shaft; the bend's radius and middle
part("shaft", tube([(0.000, 0.004, 0.004), (0.030, 0.018, 0.018), (0.060, ST_R, ST_R), (1.120, ST_R, ST_R)], 12, 1), "staff", "staff", caster=False, bias=0.08, spec=12.0)
for _k, (_z, _r, _hh) in enumerate(((0.075, 0.030, 0.012), (0.865, 0.031, 0.012), (1.085, 0.043, 0.026), (1.125, 0.032, 0.010))):
    part(f"knop{_k}", lathe([(_z - _hh, 0.018), (_z - 0.5 * _hh, 0.80 * _r), (_z, _r), (_z + 0.5 * _hh, 0.80 * _r), (_z + _hh, 0.018)], 14), "staff", "gold", caster=False, bias=0.08)
_bend = [(0.0, 0.0, 1.110), (0.0, 0.0, 1.170)] + [(ST_D - ST_D * math.cos(q) * (1.0 - 0.16 * max(0.0, q / math.pi - 1.0)), 0.0, ST_C + ST_D * 1.02 * math.sin(q) * (1.0 - 0.16 * max(0.0, q / math.pi - 1.0))) for q in np.linspace(-0.25, 1.72 * math.pi, 34)]
part("crook", sweep(_bend, lambda t: 0.0245 - 0.0125 * t ** 1.6, 10, up=(0, 1, 0)), "staff", "staff", caster=False, bias=0.10, spec=10.0)
for _k, _q in enumerate((38.0, 82.0, 126.0, 170.0)):              # thorns along its back
    _d = np.array([-math.cos(math.radians(_q)), 0.0, math.sin(math.radians(_q))])
    _o = np.array([ST_D, 0.0, ST_C]) + _d * (ST_D + 0.012)
    part(f"thorn{_k}", sweep([_o, _o + _d * 0.020 + (0.004, 0, 0.004), _o + _d * 0.042 + (0.014, 0, 0.006)], lambda t: 0.013 * (1 - t) + 0.001, 6, up=(0, 1, 0)), "staff", "gold", caster=False, blk="crook", bias=0.05)
ORB = np.array([ST_D + 0.004, 0.0, ST_C - 0.004])
part("orb", superellipsoid(0.104, 0.104, 0.104, 1, 1, 24, 14, tuple(ORB)), "staff", "orb", caster=False, edge=False)

# ---- THE WINGS. Each is an arm of three bones in the wing's own plane (u = out along the span, w = up), and on it rows of feathers, each a
# blade of its own. Three settings of the whole arm - folded, half open, spread - and everything between them.
#          (length, folded, half open, spread): degrees above level
BONES = ((0.170, 78.0, 48.0, 38.0), (0.270, 66.0, 36.0, 30.0), (0.170, -48.0, -6.0, 10.0))
#          bone, how far along it, its length, folded, half open, spread
LONG = [(2, 1.00, 0.370, -82.0, -30.0, 4.0), (2, 0.72, 0.510, -83.0, -40.0, -9.0), (2, 0.42, 0.665, -84.0, -50.0, -21.0), (2, 0.12, 0.795, -85.0, -59.0, -32.0), (1, 0.88, 0.865, -87.0, -67.0, -44.0),
        (1, 0.68, 0.88, -89.0, -74.0, -54.0), (1, 0.46, 0.82, -91.0, -80.5, -64.0), (1, 0.24, 0.73, -94.0, -87.0, -74.0), (1, 0.02, 0.62, -97.0, -93.0, -84.0), (0, 0.50, 0.48, -99.0, -100.0, -93.0)]
WORN = {"l": {2: 0.88, 5: 0.70, 7: 1.06}, "r": {1: 0.92, 4: 0.72, 6: 1.05, 8: 0.86}}         # torn, burnt short, a little different on each side
BONE_YAW = (22.0, 4.0, -14.0)                  # the arm goes back from the shoulder, the hand comes round again: no view sees all of a wing edge-on
FEATHERS = {}                                  # matrix name -> (bone, along, folded, open, spread, y offset, twist, row, length, side)


def _between(a, b):
    """A feather between two neighbours of the long row."""
    pa, pb = a[0] + a[1], b[0] + b[1]
    p = 0.5 * (pa + pb)
    bone = min(2, int(p))
    return (bone, p - bone) + tuple(0.5 * (a[k] + b[k]) for k in range(2, 6))


def blade(L, W, th, curl, side):
    """A feather: a long lozenge with a sharp rib, base at 0, tip at +Z L -> (blade, its two burning edges, how far along they are)."""
    ts = np.array([0.0, 0.10, 0.32, 0.55, 0.74, 0.88, 1.0])
    hw = 0.5 * W * np.array([0.50, 0.76, 0.96, 1.00, 0.80, 0.46, 0.02])
    cx = side * curl * L * ts ** 2.2
    b = loft([[(c + h, 0.0, t * L), (c, th / 2 * (0.3 + 0.7 * h / hw.max()), t * L), (c - h, 0.0, t * L), (c, -th / 2 * (0.3 + 0.7 * h / hw.max()), t * L)] for t, h, c in zip(ts, hw, cx)])
    return b, ts, hw, cx


def burning(L, W, th, curl, side, t0, wide):
    """The two edges that burn, from t0 to the tip."""
    _, ts, hw, cx = blade(L, W, th, curl, side)
    tt = np.linspace(t0, 1.0, 9)
    H, X = np.interp(tt, ts, hw), np.interp(tt, ts, cx)
    out, at = [], []
    for sg in (-1, 1):
        rings = []
        for t, h, c in zip(tt, H, X):
            w = min(wide * float(sm((t - t0) / 0.30)) * (1.0 + 0.6 * float(sm((t - 0.70) / 0.3))) + 0.0015, h + 0.002)
            x1, x0 = c + sg * (h + 0.002), c + sg * (h - w)
            y = th * 0.5 * min(w / max(h, 1e-4), 1.0) * (0.3 + 0.7 * h / hw.max()) + 0.0030
            rings.append([(x1, 0.0, t * L), ((x0 + x1) / 2, y, t * L), (x0, 0.0, t * L), ((x0 + x1) / 2, -y, t * L)])
        g = loft(rings)
        out.append(g)
        at += [t for t in tt for _ in range(4)] + [t0, 1.0]
    return merge(*out), at


P_ROW = {}                                     # which row a piece of a wing belongs to: 0 the long blades, 1 the middle row, 2 the coverts
for _n, _s in (("l", 1), ("r", -1)):
    for _i, _f in enumerate(LONG):
        _L, _W, _nm = _f[2] * WORN[_n].get(_i, 1.0), 0.112 - 0.0016 * _i, f"w{_n}_a{_i}"
        FEATHERS[_nm] = (_f[0], _f[1], _f[3], _f[4], _f[5], 0.0050 * (_i - 5), 8.0, 0, _L, _s)
        part(_nm, blade(_L, _W, 0.026, 0.09, _s)[0], _nm, "feather", caster=False, crease=8.0, bias=0.0)
        _e, _at = burning(_L, _W, 0.026, 0.09, _s, 0.42, 0.0115)
        part(_nm + "e", _e, _nm, "ember", caster=False, blk=_nm, edge=False, attr=_at)
        P_ROW[_nm] = P_ROW[_nm + "e"] = 0
    for _fc in (-1, 1):                         # the middle row and the coverts lie on both faces of the wing
        for _i in range(len(LONG) - 1):
            _f = _between(LONG[_i], LONG[_i + 1])
            _L, _W, _nm = (0.50 * _f[2] + 0.015) * (0.93 + 0.12 * hash1(_i * 3 + (7 if _n == "l" else 1))), 0.106, f"w{_n}_b{'fk'[_fc > 0]}{_i}"
            FEATHERS[_nm] = (_f[0], _f[1], _f[3], _f[4], _f[5], _fc * 0.040 + 0.0028 * (_i - 4), 8.0, 1, _L, _s)
            part(_nm, blade(_L, _W, 0.024, 0.06, _s)[0], _nm, "feather", caster=False, crease=8.0, bias=0.07)
            _e, _at = burning(_L, _W, 0.024, 0.06, _s, 0.66, 0.0100)
            part(_nm + "e", _e, _nm, "ember", caster=False, blk=_nm, edge=False, attr=_at)
            P_ROW[_nm] = P_ROW[_nm + "e"] = 1
        for _i in range(0, len(LONG) - 1, 2):
            _f = _between(LONG[_i], LONG[_i + 1])
            _L, _W, _nm = (0.26 * _f[2] + 0.050) * (0.92 + 0.14 * hash1(_i * 5 + (3 if _n == "l" else 9))), 0.150, f"w{_n}_c{'fk'[_fc > 0]}{_i}"
            FEATHERS[_nm] = (_f[0], _f[1], _f[3], _f[4], _f[5], _fc * 0.060 + 0.0020 * (_i - 4), 6.0, 2, _L, _s)
            part(_nm, blade(_L, _W, 0.030, 0.03, _s)[0], _nm, "covert", caster=False, crease=8.0, bias=0.12)
            P_ROW[_nm] = 2
    for _k, (_bl, _r0, _r1) in enumerate(((BONES[0][0], 0.052, 0.050), (BONES[1][0], 0.050, 0.044), (BONES[2][0], 0.044, 0.016))):
        _nm = f"w{_n}_bone{_k}"
        part(_nm, tube([(-0.020, _r0 * 0.5, _r0 * 0.6), (0.0, _r0 * 0.86, _r0), (_bl * 0.5, 0.42 * (_r0 + _r1), 0.5 * (_r0 + _r1)), (_bl, _r1 * 0.86, _r1), (_bl + 0.6 * _r1, _r1 * 0.45, _r1 * 0.5)], 12, 2), _nm, "covert", caster=False, bias=0.16, blk=f"w{_n}_arm")
        P_ROW[_nm] = 3

# --------------------------------------------- everything in one index space --
PN = {p["name"]: i for i, p in enumerate(PARTS)}
_off = 0
for _p in PARTS:
    _p["off"] = _off
    _off += len(_p["V"])
NV_ALL = _off
TRIS = np.concatenate([p["F"] + p["off"] for p in PARTS])
T_PART = np.concatenate([np.full(len(p["F"]), i) for i, p in enumerate(PARTS)])
_to = np.cumsum([0] + [len(p["F"]) for p in PARTS])
T_SLICE = [slice(int(a), int(b)) for a, b in zip(_to[:-1], _to[1:])]
T_N = np.concatenate([p["N"] for p in PARTS])
REST = np.concatenate([p["V"] for p in PARTS])
V_ATTR = np.concatenate([p["attr"] for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith("foot_")) for p in PARTS])
SEATV = np.concatenate([np.full(len(p["V"]), p["name"].startswith(("foot_", "robe", "panel", "shaft"))) for p in PARTS])
P_REG = np.array([p["reg"] for p in PARTS])
P_BIAS = np.array([p["bias"] for p in PARTS])
P_SPEC = np.array([math.cos(math.radians(p["spec"])) if p["spec"] > 0 else 2.0 for p in PARTS])
P_CAST = np.array([p["caster"] for p in PARTS])
P_EDGE = np.array([p["edge"] for p in PARTS])
P_WING = np.array([p["name"][:3] in ("wl_", "wr_") for p in PARTS])
P_LEFT = np.array([p["name"].startswith("wl_") for p in PARTS])
P_ROWS = np.array([P_ROW.get(p["name"], -1) for p in PARTS])
P_PHI = np.array([(int("".join(c for c in p["name"][4:] if c.isdigit()) or 0) * 0.085 + (0.30 if p["name"].startswith("wr_") else 0.0)) if P_ROW.get(p["name"], -1) >= 0 else 0.0 for p in PARTS])
_blks = []
for _p in PARTS:
    if _p["blk"] not in _blks:
        _blks.append(_p["blk"])
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
P_ROBE, P_PANEL, P_FACE, P_ORB = PN["robe"], PN["panel"], PN["face"], PN["orb"]
P_CLOTH = np.array([p["name"] in ("robe", "panel") or p["name"].startswith("sleeve_") for p in PARTS])
P_THIN = np.array([p["m"] == "staff" or p["name"].startswith(("fing", "thumb", "halo")) for p in PARTS])

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 90.0, 146.0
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


def orth(U, F):
    U = unitv(U)
    F = np.array(F, dtype=float)
    return U, unitv(F - U * float(F @ U))


def slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    return a if w < 1e-6 else (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


def trunk(C):
    """-> pelvis, trunk and head matrices of a set of channels (model space)."""
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T((0, 0, -Z_WAIST))
    B = T((0, 0, px_up(C["up"]))) @ B
    H = T((0, 0, px_up(C["h_up"]))) @ B @ T(NECK) @ R4(ypr(C["h_yaw"], C["h_pitch"] + BOW, C["h_roll"]))
    return Pm, B, H


BOW = 5.0                                      # degrees his head is bent, looking down on whoever stands there
# ---- the staff, set once, in body space, and seen by eight cameras: upright at his right side, a little before him; the crook turns
# outwards and back, so that no more than two of the eight views see it nearly edge-on
_q = math.radians(22.5)
ST_G, ST_U, ST_F = np.array([-0.385, -0.040, ST_GRIP]), np.array([0.0, 0.0, 1.0]), np.array([-math.cos(_q), math.sin(_q), 0.0])
REST_L = np.array([0.318, -0.118, 0.500])
HALO_C = np.array([0.004, 0.030, 1.392])                         # the halo's middle over the ground, standing
HALO_TILT = ypr(0.0, -3.0, 9.0)                                  # askew
HALO_SLIP = (np.array([0.004, 0.002, -0.016]), ypr(0.0, 5.0, -5.0))       # how the broken-off piece sits against the other
WROOT = np.array([0.062, 0.150, 0.880])
W_SWEEP = float(arg("--sweep", 36.0))


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0, yaw=0.0, pitch=0.0, roll=0.0, up=0, h_up=0, sho=0, h_yaw=0.0, h_pitch=0.0, h_roll=0.0,
        st=(ST_G, ST_U, ST_F, ST_GRIP), R_w=None, L=REST_L.copy(), L_w=None, pole_r=None, pole_l=None,      # the staff: grip, up, crook, where along it he holds it
        feet=FEET0, knee_r=None, knee_l=None, flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, tail=(0.0, 0.0),
        w_open=0.0, w_sweep=W_SWEEP, w_raise=0.0, w_lean=0.0, w_tip=0.0, burn=0.0, w_side=(0.0, 0.0),        # the wings
        halo_up=0, halo=None, whole=False, eyes=2, orb=2, pulse=0.0, wave=0.0, hot=0.0, flash=0, glow=0.0,
        lie=0.0, turn=0.0, floor=0, ground=0, settle=0.0, holy=None, wing_holy=None, crackle=0.0)


def wing_mats(C, side):
    """The matrices of every bone and feather of one wing in the trunk's space, and how long each feather still is. The left wing is worked
    out; the right one is its mirror image, with its own torn feathers."""
    o = float(C["w_open"]) + C["w_side"][0 if side > 0 else 1]

    def key(fo, re_, sp):
        return re_ + (sp - re_) * o if o >= 0 else re_ + (fo - re_) * (-o)

    W = T(WROOT) @ R4(rot("x", -C["w_lean"]))
    yaw = lambda p_: rot("z", C["w_sweep"] + float(np.interp(p_, [0.5, 1.5, 2.5], BONE_YAW)) * (1.0 if o >= 0 else 1.0 + 0.6 * o))
    ups = rot("y", -C["w_raise"])
    pts, p = [np.zeros(3)], np.zeros(3)
    M, S = {}, {}
    n = "l" if side > 0 else "r"
    for k, (l_, fo, re_, sp) in enumerate(BONES):
        a = key(fo, re_, sp) + (C["w_tip"] if k == 2 else 0.0)
        Rk = yaw(k + 0.5) @ ups @ rot("y", 90.0 - a)
        M[f"w{n}_bone{k}"] = W @ T(p) @ R4(Rk)
        p = p + l_ * Rk[:, 2]
        pts.append(p)
    for nm, (bone, at, fo, re_, sp, y, tw, row, L, s_) in FEATHERS.items():
        if s_ != side:
            continue
        a = key(fo, re_, sp) + C["w_tip"] * (0.8 if bone == 2 else 0.3)
        q = pts[bone] + (pts[bone + 1] - pts[bone]) * at
        Y_ = yaw(bone + at)
        M[nm] = W @ T(q + Y_ @ (0.0, y, 0.0)) @ R4(Y_ @ ups @ rot("y", 90.0 - a) @ rot("z", tw))
        b_ = C["burn"]
        S[nm] = max(0.10, 1.0 - b_ * (0.62 + 0.42 * hash1(sum(ord(c) * (i + 1) for i, c in enumerate(nm)))) * (1.0 if row == 0 else 0.9 if row == 1 else 0.62)) if b_ else 1.0
    if side < 0:
        F_ = np.diag([-1.0, 1.0, 1.0, 1.0])
        M = {k: F_ @ v @ F_ for k, v in M.items()}
    return M, S


# ---- the walk: the left foot is put down in front on frame 0, the right on 4; the staff is planted with the left.
DUTY, STRIDE, STEP_UP = 0.625, 0.290, 0.060
WALK_Y0 = -0.060
W_BOB = [0, -1, -1, 1, 0, -1, -1, 1]                 # px


def foot_path(p, x, toe, stride, y0, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and carried back at a constant speed
    (no sliding); its heel comes up at the end of that; then it swings through."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - stride / 2 + stride * p / DUTY, 0.0, toe, max(0.0, p / DUTY - 0.72) * 80.0 * min(1.0, stride / STRIDE))
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + stride / 2 - stride * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, (22.0 * (1 - t) ** 1.5 - 10.0 * math.sin(math.pi * t) * t) * min(1.0, stride / STRIDE))


# ---- the attack (frames 1 .. 6): the hips' height (px), back, the trunk's pitch and yaw, the head's pitch
ATK_BODY = {1: (0, 0.006, -2.0, 4.0, -1.0), 2: (0, 0.016, -6.0, 10.0, -4.0), 3: (-1, -0.012, 6.0, -9.0, -2.0), 4: (-1, -0.012, 7.0, -10.0, -3.0), 5: (0, -0.006, 4.0, -7.0, -2.0), 6: (0, 0.0, 1.0, -2.0, 0.0)}
#      the staff: the hand, which way it points, which way the crook turns, where along it he holds it
ATK_STAFF = {1: ((-0.375, -0.120, 0.790), (-0.06, 0.02, 1.0), (-0.95, 0.24, 0.0), 0.660), 2: ((-0.305, -0.150, 1.000), (-0.14, 0.24, 1.0), (-0.95, 0.15, 0.0), 0.720),
             3: ((-0.108, -0.335, 0.700), (0.200, -0.40, 0.88), (0.30, -0.90, -0.30), 0.800), 4: ((-0.108, -0.335, 0.692), (0.200, -0.415, 0.88), (0.30, -0.90, -0.30), 0.800),
             5: ((-0.140, -0.330, 0.690), (0.140, -0.34, 0.93), (0.10, -0.90, -0.30), 0.780), 6: ((-0.305, -0.200, 0.660), (0.010, -0.10, 1.0), (-0.80, 0.00, 0.0), 0.680)}
#      the left hand; the wings: open, sweep, raise; cloth: flare, sway; the light: ember heat, flash, glow
ATK_REST = {1: ((0.335, -0.150, 0.590), -0.07, 34.0, 3.0, 0.00, 0.004, 0.10, 0, 0.0), 2: ((0.372, -0.120, 0.720), -0.16, 34.0, 11.0, 0.01, 0.012, 0.28, 1, 0.35),
            3: ((0.385, -0.225, 0.760), 0.07, 23.0, 9.0, 0.05, -0.020, 0.50, 3, 1.0), 4: ((0.388, -0.230, 0.740), 0.06, 23.0, 8.0, 0.04, -0.012, 0.42, 2, 0.8),
            5: ((0.372, -0.200, 0.670), 0.02, 26.0, 5.0, 0.02, -0.004, 0.26, 1, 0.35), 6: ((0.338, -0.150, 0.560), 0.00, 30.0, 2.0, 0.01, 0.000, 0.10, 0, 0.0)}

# ---- THE WALKING SHOT: see ../archers/archer.py. From the hips up it is the attack, frame for frame; the ground is raised by the
# walk's bob while a frame is cast and the finished picture is moved down by it, so the upper body is the attack's own pixels.
WA_STRIDE, WA_LIFT = 0.120, 0.045
WA_Y = 0.5 * (FEET0[0][1] + FEET0[1][1])
WA_BOB = [0, -1, -1, 0, 0, -1, -1, 0]

# ---- how he lies: he turns as he falls and comes to rest across the picture, never along the line of sight
LIE = {0: -52.0, 45: 62.0, 90: 78.0, 135: 114.0, 180: 128.0, 225: 246.0, 270: 282.0, 315: 298.0}


def mix(A, B_, t):
    """Two sets of channels -> between them (numbers only; the rest is B's)."""
    out = dict(B_)
    for k in ("b", "p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "flare", "sway", "tail", "w_open", "w_sweep", "w_raise", "w_lean", "w_tip", "L"):
        v = lerp(A[k], B_[k], t)
        out[k] = float(v) if v.ndim == 0 else (v if k == "L" else tuple(v.tolist()))
    out["feet"] = tuple(tuple(lerp(a, b, t).tolist()) for a, b in zip(A["feet"], B_["feet"]))
    out["st"] = (lerp(A["st"][0], B_["st"][0], t), slerp(A["st"][1], B_["st"][1], t), slerp(A["st"][2], B_["st"][2], t), float(lerp(A["st"][3], B_["st"][3], t)))
    return out


KNEES = dict(b=(0.0, 0.075, -0.318), feet=((0.105, 0.300, 0.0, -6.0, 58.0), (-0.105, 0.320, 0.0, 6.0, 58.0)), knee_r=(-0.10, -1.0, -0.55), knee_l=(0.10, -1.0, -0.55))


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % (SINK_N if anim == "sink" else FRAMES)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(anim=anim, f=f, ph=ph, wave=f / FRAMES)
    if anim == "idle":
        w = 0.5 * (1.0 - c)                 # one slow breath: 0 at the still, 1 half way round
        up = [0, 0, 0, 1, 1, 1, 0, 0][f]
        C.update(up=up, h_up=[0, 0, 0, 0, 1, 1, 1, 0][f] - up, sho=[0, 0, 1, 1, 1, 1, 0, 0][f] - 0, halo_up=[0, 0, 0, 0, 1, 1, 1, 0][f],
                 w_open=(0.12 if view_deg % 90 == 0 else 0.07) * w, w_sweep=W_SWEEP - 4.6 * w + 0.8 * s, w_raise=1.6 * w, w_tip=-3.0 * s,
                 flap=0.005 if view_deg != 225 else 0.0, sway=(0.004 * s, (0.003 * math.sin(ph - 1.2) + 0.0028) * (1.0 if view_deg != 225 else 0.5)), tail=(2.0 * math.sin(ph - 0.6) + 1.13, 1.6 * math.sin(ph - 1.0) + 1.35), pulse=w)
        C["L"] = REST_L + (0, 0, px_up([0, 0, 0, 0, 1, 1, 1, 0][f] - up))
        if f == 0:                       # the still: everything at rest
            C.update(sway=(0.0, 0.0), tail=(0.0, 0.0))
    elif anim == "walk":
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        feet = (foot_path(f / FRAMES, FEET0[0][0] - 0.010, 6.0, STRIDE, WALK_Y0, STEP_UP), foot_path(f / FRAMES + 0.5, FEET0[1][0] + 0.010, -8.0, STRIDE, WALK_Y0, STEP_UP))
        sy = foot_path(f / FRAMES, 0.0, 0.0, 0.240, -0.060, 0.035)          # the staff's foot goes with the left foot
        G = np.array([ST_G[0], -0.045 + 0.42 * (sy[1] + 0.060), ST_GRIP + 0.5 * sy[2] + px_up(max(bob, 0))])
        ft = np.array([ST_G[0], sy[1], sy[2]])
        U, F = orth(G - ft, ST_F)
        w = 0.5 * (1.0 - math.cos(ph - 0.8))
        C.update(b=(0.012 * math.sin(ph + 0.5), 0.0, px_up(bob)), p_yaw=-5.0 * c, p_roll=-1.0 * math.sin(ph + 0.5), yaw=8.0 * c, pitch=2.0, roll=1.6 * math.sin(ph + 0.5), h_yaw=-3.0 * c, h_up=lag - bob, feet=feet,
                 halo_up=lag - bob, sway=(-0.010 * math.sin(ph - 0.7), 0.026 + 0.008 * math.cos(2 * ph - 0.6)), flare=0.02, flap=0.010, tail=(-5.0 * math.sin(ph - 0.4), 7.0 * math.sin(ph - 1.1)),
                 st=(G, U, F, float(np.linalg.norm(G - ft))), w_open=-0.12 + 0.10 * w, w_sweep=W_SWEEP + 4.0 - 3.0 * w, w_tip=-3.0 * math.sin(ph - 0.8), pulse=0.5 + 0.5 * s)
        C["L"] = REST_L + (0.0, -0.075 * c * -1.0, 0.012 * abs(c) + px_up(min(lag - bob, 1)))
    elif anim in ("attack", "walk_attack"):
        if f in (0, FRAMES - 1):
            C = channels("idle", 0, view_deg)
            C.update(anim=anim, f=f)
        else:
            bz, back, pitch, yaw, hp = ATK_BODY[f]
            G, U, F, hg = ATK_STAFF[f]
            U, F = orth(U, F)
            Lh, op, sw, ra, fl, sy, hot, flash, glow = ATK_REST[f]
            C.update(b=(0.0, back, px_up(bz)), pitch=pitch, yaw=yaw, h_yaw=-yaw, h_pitch=hp, st=(np.array(G), U, F, hg), L=np.array(Lh), w_open=op, w_sweep=sw, w_raise=ra,
                     flare=fl, sway=(0.0, sy), hot=hot, flash=flash, glow=glow, orb=[2, 2, 3, 4, 4, 3, 2, 2][f], eyes=3 if f in (2, 3, 4) else 2, tail=(0.0, [0, -2, -5, 8, 5, 1, -1, 0][f]))
        if anim == "walk_attack":
            up = max(WA_BOB) - WA_BOB[f]
            wf = lambda p, F0: (lambda q: (q[0], q[1], q[2] + px_up(up), q[3], q[4]))(foot_path(p, F0[0], F0[3], WA_STRIDE, WA_Y, WA_LIFT))
            C.update(ground=up, feet=(wf(f / FRAMES, FEET0[0]), wf(f / FRAMES + 0.5, FEET0[1])), ph=ph, flap=0.008,
                     sway=(C["sway"][0] - 0.008 * math.sin(ph - 0.7), C["sway"][1] + 0.006 + 0.005 * math.cos(2 * ph - 0.6)))
    elif anim == "death":
        if f == 0:
            C = channels("idle", 0, view_deg)
            C.update(anim="death", f=0)
            return C
        death(C, min(f, 6), view_deg)
    elif anim == "sink":
        sink(C, f, view_deg)
    return C



def lie_frame(th):
    """-> where his head points and the camera's side of him, on the ground (world x, y), when he faces the angle th."""
    a = math.radians(th)
    h = np.array([math.sin(a), -math.cos(a)])
    v = np.array([-h[1], h[0]])
    return h, (v if v[1] < 0 else -v)


HALO_MID = 0.5 * (HALO_GAP[0][0] + HALO_GAP[1][0])               # where the middle of the greater piece is, degrees round the ring
HALO_CUT = np.array([math.sin(math.radians(HALO_MID)), -math.cos(math.radians(HALO_MID)), 0.0])


def halo_at(piece, pos, up, face):
    """A piece of the halo as an arch: its middle points along `up`, its upper side along `face`; pos: the middle of its ring."""
    return T(pos) @ R4(aim(HALO_CUT * (1.0 if piece == "a" else -1.0), (0, 0, 1), up, face))


#      the wings: open, sweep, raise, lean, tip, how much is burnt away, how hot the edges are
DEATH_WING = {1: (-0.12, 27.0, 5.0, 0.0, 5.0, 0.00, 0.45), 2: (-0.02, 38.0, 6.0, 0.0, -4.0, 0.16, 0.62), 3: (-0.14, 40.0, -4.0, 0.0, -10.0, 0.32, 0.45), 4: (-0.30, 24.0, -8.0, 0.0, -10.0, 0.40, 0.25),
              5: (-0.30, -3.0, -8.0, 0.0, -8.0, 0.45, 0.05), 6: (-0.36, -9.0, -10.0, 0.0, -10.0, 0.50, -0.18)}


def death(C, i, view_deg):
    op, sw, ra, le, ti, bu, hot = DEATH_WING[i]
    C.update(w_open=op, w_sweep=sw, w_raise=ra, w_lean=le, w_tip=ti, burn=bu, hot=hot, orb=[2, 1, 1, 0, 0, 0, 0][i], eyes=[2, 3, 2, 1, 0, 0, 0][i], ph=0.0)
    Rv = R4(rot("z", view_deg))[:3, :3].T
    h0, v0 = lie_frame(LIE[view_deg])
    fall = lambda a, b, z: Rv @ np.append(a * h0 + b * v0, z)              # the pieces drop to where they will lie, whichever way he goes over
    side = Rv @ np.append(-h0, 0.0)
    cam = Rv @ np.append(v0, 0.0)
    if i == 1:            # struck: his head goes back, the halo gives way
        C.update(b=(0.0, 0.024, px_up(-1)), pitch=-9.0, roll=2.0, h_pitch=-12.0, sway=(0.0, -0.018), flare=0.03, tail=(0.0, -5.0), feet=FEET0)
        C["st"] = (np.array([-0.390, -0.075, 0.640]), *orth((-0.05, -0.04, 1.0), ST_F), ST_GRIP)
        C["L"] = np.array([0.370, -0.180, 0.640])
        C["halo"] = (T((0.050, 0.060, 1.330)) @ R4(ypr(0, -8.0, 20.0)), T((-0.062, 0.070, 1.290)) @ R4(ypr(0, -4.0, -26.0)))
    elif i == 2:          # it breaks in two; his knees go
        M_ = mix(C, dict(base_pose(), **KNEES), 0.46)
        C.update({k: M_[k] for k in ("b", "feet")})
        C.update(knee_r=KNEES["knee_r"], knee_l=KNEES["knee_l"], pitch=3.0, roll=-2.0, h_pitch=8.0, settle=0.9, flare=0.02)
        C["st"] = (np.array([-0.400, -0.120, 0.560]), *orth((-0.17, -0.06, 1.0), ST_F), 0.640)
        C["L"] = np.array([0.300, -0.200, 0.560])
        C["halo"] = (halo_at("a", fall(-0.300, 0.060, 1.080), 0.62 * side + (0, 0, 0.78), 0.70 * cam + (0, 0, 0.45)), halo_at("b", fall(0.285, 0.060, 0.960), -0.80 * side + (0, 0, 0.58), 0.65 * cam + (0, 0, 0.60)))
    elif i == 3:          # on both knees, bent; the pieces strike the floor
        C.update(KNEES)
        C.update(p_pitch=2.0, pitch=16.0, roll=3.0, h_pitch=20.0, settle=0.8)
        C["st"] = (np.array([-0.400, -0.200, 0.400]), *orth((-0.30, -0.10, 0.95), ST_F), 0.620)
        C["L"] = np.array([0.215, -0.235, 0.520])
        C["halo"] = (halo_at("a", fall(-0.400, 0.260, 0.050), 0.30 * side + (0, 0, 0.95), 0.90 * cam + (0, 0, 0.30)), halo_at("b", fall(0.440, 0.230, 0.050), -0.55 * side + (0, 0, 0.62), 0.75 * cam + (0, 0, 0.60)))
    if i >= 4:
        t = {4: 0.55, 5: 1.0, 6: 1.0}[i]
        yaw_now = view_deg + ((LIE[view_deg] - view_deg + 180) % 360 - 180) * t
        Ri = R4(rot("z", yaw_now))[:3, :3].T
        h_, v_ = lie_frame(yaw_now)
        g = lambda a, b, z: Ri @ np.append(a * h_ + b * v_, z)                        # a: towards his head, b: towards the camera
        C.update(turn=t, floor=4, w_side=(0.0, 0.0))
        if i == 4:        # he goes over
            C.update(KNEES)
            C.update(b=(0.0, 0.080, -0.335), p_pitch=26.0, pitch=34.0, roll=-5.0, h_pitch=12.0, lie=0.35, R_w=np.array([-0.250, -0.430, 0.060]), L_w=np.array([0.230, -0.440, 0.060]),
                     feet=((0.110, 0.360, 0.02, -8.0, 66.0), (-0.110, 0.380, 0.02, 8.0, 66.0)))
        else:
            C.update(b=(0.0, 0.130, -(Z_HIP - (0.120 if i == 5 else 0.110))), p_pitch=84.0, p_roll=3.0, pitch=4.0, roll=2.0, h_yaw=30.0, h_pitch=-20.0, lie=0.9 if i == 5 else 1.0,
                     feet=((0.110, 0.590, 0.045, 20.0, 80.0), (-0.100, 0.560, 0.045, -18.0, 80.0)), knee_r=(-0.3, -0.2, -1.0), knee_l=(0.3, -0.2, -1.0),
                     R_w=np.array([-0.300, -0.520, 0.050]), L_w=np.array([0.290, -0.600, 0.050]), pole_r=(-1.0, 0.3, 0.2), pole_l=(1.0, 0.2, 0.3))
        k = {4: 0.5, 5: 1.0, 6: 1.0}[i]
        su, sf = Ri @ unitv(np.append(h_ + 0.10 * v_, 0.0)), Ri @ unitv(np.append(v_ - 0.10 * h_, 0.03))
        foot = g(-0.640, STAFF_LIE.get(view_deg, 0.40), 0.024)
        if i == 4:
            foot, su = foot + (0, 0, 0.02), unitv(su + (0, 0, 0.35))
        C["st"] = (foot, *orth(su, sf), 0.0)
        lean = {4: 0.25, 5: 0.42, 6: 0.50}[i]                                          # the greater piece comes to rest against him
        C["halo"] = (halo_at("a", g(-0.300, 0.300, 0.020), Ri @ unitv(np.append(-lean * v_, 0.85)), Ri @ unitv(np.append(v_, lean))),
                     halo_at("b", g(0.520, 0.200 if i == 4 else 0.215, 0.040 if i == 4 else 0.026), Ri @ np.append(v_, 0.0), (0, 0, 1)))


STAFF_LIE = {}

SINK_N = 18
#          his height over the floor (px), how his weight sinks after; the wings: open, sweep, raise, tip
SINK_WING = [(1.00, 19.0, 11.0, 5.0), (1.00, 17.0, 2.0, 9.0), (0.94, 19.0, -8.0, -3.0), (0.97, 20.0, 1.0, -9.0), (1.00, 18.0, 5.0, 3.0), (0.98, 19.0, 3.0, 0.0), (0.96, 20.0, 2.0, 0.0), (0.95, 20.0, 2.0, -1.0), (0.94, 21.0, 1.0, -2.0),
             (0.92, 21.0, 0.0, -2.0), (0.90, 22.0, 0.0, -3.0), (0.88, 22.0, -1.0, -4.0), (0.78, 24.0, -7.0, -8.0), (0.80, 24.0, -5.0, -6.0), (0.62, -8.0, 1.0, 4.0), (0.34, 22.0, 3.0, 5.0), (0.10, 28.0, 1.0, -2.0), (0.0, W_SWEEP, 0.0, 0.0)]
SINK_BODY = [None, None, None, None, None, 9.0, 0.205, 0.660, 0.960, None, None, None, None, None, None, None, None, None]


def sink(C, f, view_deg):
    """The entrance, facing s: he comes down out of the air as if he were still holy, all gold; it goes out from the feet upward."""
    still = channels("idle", 0, view_deg)
    op, sw, ra, ti = SINK_WING[f]
    if f == SINK_N - 1:
        C.update(still)
        C.update(anim="sink", f=f)
        return
    C.update(w_open=op, w_sweep=sw, w_raise=ra, w_tip=ti, wave=(f % 8) / 8.0)
    air = f <= 4
    c4 = 2 * math.pi * f / 4.0
    if air:               # upright, the feet together and pointing down, the arms a little open
        up = 0.092 if f < 4 else 0.074
        C.update(b=(0.0, 0.0, up), feet=((0.046, -0.142, 0.0, 4.0, 62.0 if f < 4 else 50.0), (-0.046, -0.122, 0.0, -4.0, 62.0 if f < 4 else 50.0)), h_pitch=-3.0, flap=0.010 if f < 4 else 0.0, ph=c4,
                 sway=(0.006 * math.sin(c4), 0.012) if f < 4 else (0.0, 0.0), flare=-0.10 if f < 4 else 0.0, tail=(3.0 * math.sin(c4), 4.0))
    lift = max(0.0, 1.0 - max(0, f - 4) / 3.0)             # the staff is held free of the floor till he stands
    G = lerp(ST_G, (-0.415, -0.060, 0.700), min(1.0, max(0.0, (16 - f) / 8.0)))
    G = G + (0.0, 0.0, 0.085 * lift)
    C["st"] = (G, ST_U, ST_F, float(G[2]) if f >= 7 else 0.640)
    C["L"] = lerp(REST_L, (0.400, -0.130, 0.590), min(1.0, max(0.0, (15 - f) / 5.0)))
    C["whole"] = f <= 10
    if f <= 9:
        C["holy"] = -1.0 if f <= 5 else {6: 0.205, 7: 0.660, 8: 0.955, 9: 9.0}[f]
        C["wing_holy"] = (-9.0, 0.0) if f <= 7 else {8: (0.560, 0.0), 9: (0.930, 0.0)}[f]
        C["eyes"] = -1 if f <= 8 else 0
        C["orb"] = 3
    elif f == 10:
        C.update(holy=9.0, wing_holy=None, eyes=0, hot=0.42)
    elif f == 11:
        C.update(eyes=0, hot=0.10, crackle=0.6)
    elif f == 12:         # the head sinks, all is dark
        C.update(eyes=0, hot=-0.42, h_pitch=17.0, pitch=4.0, up=-1, orb=1)
    elif f == 13:         # two gold eyes open
        C.update(eyes=3, hot=-0.25, h_pitch=11.0, pitch=3.0, up=-1, orb=1)
    elif f == 14:         # one hard beat of the wings, forward
        C.update(eyes=3, hot=0.30, h_pitch=-4.0, pitch=-4.0, up=1, flare=0.07, sway=(0.0, 0.020), orb=3, tail=(0.0, 6.0))
        C["L"] = np.array([0.420, -0.110, 0.640])
    elif f == 15:
        C.update(hot=0.12, h_pitch=-2.0, pitch=-2.0, flare=0.03, sway=(0.0, -0.012), tail=(0.0, -3.0))
    elif f == 16:
        C.update(hot=0.02, h_pitch=-1.0, flare=0.01)


def limb_m(S, E, ref):
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


def rodrigues(axis, ang_):
    a = unitv(axis)
    Kx = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang_) * Kx + (1 - math.cos(ang_)) * (Kx @ Kx)


def rot_angle(R0, R1):
    return math.degrees(math.acos(min(1.0, max(-1.0, (np.trace(R1 @ R0.T) - 1) / 2))))


def rot_between(R0, R1, t):
    Rr = R1 @ R0.T
    ang_ = math.acos(min(1.0, max(-1.0, (np.trace(Rr) - 1) / 2)))
    ax = np.array([Rr[2, 1] - Rr[1, 2], Rr[0, 2] - Rr[2, 0], Rr[1, 0] - Rr[0, 1]])
    if ang_ < 1e-4 or np.linalg.norm(ax) < 1e-6:
        return R1 if t > 0.5 else R0
    return rodrigues(ax, ang_ * t) @ R0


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


FOOT_V = {n_: PARTS[PN[f"foot_{n_}"]]["V"] for n_ in "rl"}
UA_REST, NOTED = {}, set()          # how each upper arm is turned against the trunk at rest; what was out of reach
LMAX = UA + FA + FIST - 0.004


def raise_by(Mloc, V, ROOT, floor):
    """How far (model units, up) a foot must be raised as a whole so that nothing of it is drawn below the row it may reach."""
    P = xform(ROOT, xform(Mloc, V))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def pooled(V, centre, side=0.55, fan=None):
    """Cloth that would hang through the floor lies on it instead, spread outwards (fan: which way, in degrees, point by point)."""
    ex = np.maximum(0.010 - V[:, 2], 0.0)
    d = V[:, :2] - np.asarray(centre)[None, :2]
    n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    if fan is not None:
        n = np.stack([np.cos(np.radians(fan)), np.sin(np.radians(fan))], 1)
    V = V.copy()
    V[:, :2] += n * (ex * side)[:, None]
    V[:, 2] = np.where(ex > 0, 0.010 + 0.10 * ex * (0.5 + 0.5 * np.sin(9 * np.arctan2(d[:, 0], -d[:, 1]))), V[:, 2])
    return V


def lie_frame(th):
    """-> where his head points and the camera's side of him, on the ground (world x, y), when he faces the angle th."""
    a = math.radians(th)
    h = np.array([math.sin(a), -math.cos(a)])
    v = np.array([-h[1], h[0]])
    return h, (v if v[1] < 0 else -v)



FOOT_V = {n_: PARTS[PN[f"foot_{n_}"]]["V"] for n_ in "rl"}
UA_REST, NOTED = {}, set()          # how each upper arm is turned against the trunk at rest; what was out of reach
LMAX = UA + FA + FIST - 0.004
SWEEP_VIEW = {0: -8.0, 90: 7.0, 180: -8.0, 270: 7.0}                 # the wings reach out a little more for the front and the back, and turn their flat a little more to the sides
HEAD_TURN = {45: -11.0, 90: -28.0, 270: 28.0, 315: 11.0}      # the family's small turn of the head towards the picture


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, what is lit and shown in one frame."""
    C = channels(anim, f, view_deg)
    if not C["lie"] and (anim != "sink" or f == SINK_N - 1):
        C["w_sweep"] += SWEEP_VIEW.get(view_deg, 0.0) + (12.0 if anim in ("attack", "walk_attack") and f in (3, 4, 5) and view_deg in (90, 270) else 0.0)
    yaw_now = view_deg + ((LIE[view_deg] - view_deg + 180) % 360 - 180) * C["turn"]
    ROOT = R4(rot("z", yaw_now))
    lie = C["lie"]
    C["h_yaw"] = C["h_yaw"] + HEAD_TURN.get(view_deg, 0.0) * (1.0 - min(1.0, C["turn"]))
    Pm, B, H = trunk(C)
    Bs = T((0, 0, px_up(C["sho"]))) @ B
    M = {"P": Pm, "B": B, "H": H, "G": np.eye(4)}
    floor = C["floor"] - C["ground"]
    # ---- the staff, and the hand on it
    sho = {"r": xform(Bs, SHO_R), "l": xform(Bs, SHO_L)}
    G, U, F, hg = C["st"]
    G = np.array(G, dtype=float)
    M["staff"] = T(G - np.asarray(U) * hg) @ R4(aim((0, 0, 1), (1, 0, 0), U, F))
    hand_r = G if C["R_w"] is None else np.array(C["R_w"], dtype=float)
    hand_l = xform(B, C["L"]) if C["L_w"] is None else np.array(C["L_w"], dtype=float)
    for n_, sgn, hd in (("r", -1.0, hand_r), ("l", 1.0, hand_l)):
        pk = C["pole_" + n_]
        pole = np.array(pk, dtype=float) if pk is not None else B[:3, :3] @ np.array([sgn * 0.75, 0.70, -0.30])
        dh = float(np.linalg.norm(hd - sho[n_]))
        if dh > LMAX + 0.004 and (anim, f, n_) not in NOTED and AY > -1e4:
            NOTED.add((anim, f, n_))
            print(f"{TAG} note: {anim} {f}: hand {n_} is {dh - LMAX:.3f} out of reach")
        El, Hd, p = ik2(sho[n_], hd, UA, FA + FIST, pole)
        M[f"ua_{n_}"], M[f"fa_{n_}"] = limb_m(sho[n_], El, -p), limb_m(El, Hd, -p)
        rel = B[:3, :3].T @ M[f"ua_{n_}"][:3, :3]
        UA_REST.setdefault(n_, rel)
        Q = B[:3, :3] @ rel @ UA_REST[n_].T
        M["S" + n_.upper()] = T(sho[n_]) @ R4(rot_between(B[:3, :3], Q, 0.22))
    # ---- the legs
    leg_p = []
    for n_, sgn, ft, hipv in (("l", 1.0, C["feet"][0], HIP_L), ("r", -1.0, C["feet"][1], HIP_R)):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        if pit > 4 and lie < 0.9:                    # on its toes: they stand on the ground
            Fm = T((0, 0, z - xform(Fm, FOOT_V[n_])[:, 2].min())) @ Fm
        if AY > -1e4 and lie < 0.3:
            Fm = T((0.0, 0.0, raise_by(Fm, FOOT_V[n_], ROOT, floor))) @ Fm
        hip, ank = xform(Pm, hipv), xform(Fm, ANKLE)
        kp = C["knee_" + n_]
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((sgn * 0.12, -1.0, 0.15) if kp is None else kp, dtype=float))
        M[f"sh_{n_}"], M[f"foot_{n_}"] = limb_m(Kn, An, p), Fm
        leg_p.append((hip, Kn, An))
    # ---- the wings
    SC = {}
    for side in (1, -1):
        Mw_, Sw = wing_mats(C, side)
        M.update({k: B @ v for k, v in Mw_.items()})
        SC.update(Sw)
    # ---- the halo: over the head, but it does not nod with it
    if C["halo"] is not None:
        M["halo_a"], M["halo_b"] = C["halo"]
    else:
        hc = xform(B, NECK) - NECK
        Hm = T(HALO_C + (hc[0], hc[1], hc[2] - px_up(C["up"]) + px_up(C["halo_up"]))) @ R4(HALO_TILT)
        k_ = 0.0 if C["whole"] else 1.0 + C["crackle"]
        M["halo_a"], M["halo_b"] = Hm, Hm @ T(HALO_SLIP[0] * k_) @ R4(rot_between(np.eye(3), HALO_SLIP[1], min(k_, 1.0)))
    # ---- the rope's ends swing about the knot
    M["tail"] = Pm @ T(KNOT) @ R4(rot("y", C["tail"][0]) @ rot("x", -C["tail"][1])) @ T(-KNOT)
    # ---- the cloth: its top goes with the body, the rest hangs; the legs push it from inside
    hang = T(C["b"]) @ R4(rot("z", C["p_yaw"] + 0.25 * C["yaw"]))
    hi_ = np.linalg.inv(hang)
    smp = np.concatenate([np.concatenate([lerp(h0, k0, t)[None] for t in np.linspace(0.15, 1, 7)] + [np.maximum(lerp(k0, a0, t), (-9, k0[1], -9))[None] for t in np.linspace(0.15, 1, 7)]) for h0, k0, a0 in leg_p])
    rad = np.tile(np.concatenate([np.linspace(0.080, 0.092, 7), np.linspace(0.084, 0.060, 7)]), 2)
    legs = (xform(hi_, smp), rad) if lie < 0.3 else None
    dyn_v = {}
    robe_ = robe_sheet(C["flare"], C["sway"], C["flap"], C["ph"], legs)
    for i_, V_, v_ in ((P_ROBE, robe_, RO_V), (P_PANEL, panel_sheet(robe_, C["flap"] * 0.5, C["ph"]), PA_V)):
        w = (np.clip(v_ * 1.5 - 0.08, 0.0, 1.0) * (1.0 - min(1.0, lie * 1.5)))[:, None]
        if lie > 0.5:                                    # down: it lies along his legs
            V_ = V_.copy()
            V_[:, 1] = np.clip(V_[:, 1], -0.09, 0.120 - 0.050 * v_ + 0.020 * np.sin(np.arctan2(V_[:, 0], 0.1) * 9.0 + 5.0 * v_))
        V_ = xform(Pm, V_) * (1.0 - w) + xform(hang, V_) * w
        dyn_v[i_] = pooled(V_, (C["b"][0], C["b"][1]), 0.62 if lie < 0.3 else 0.10)

    # ---- the world
    W, TN = np.zeros((NV_ALL, 3)), T_N.copy()
    if C["anim"] == "death" and f >= 3:                      # on his knees the robe covers his feet
        SC_FEET = True
    else:
        SC_FEET = False
    act = np.array([not (SC_FEET and p["name"].startswith(("foot_", "sh_"))) and (p["show"] is None or (p["show"] == "whole" and C["whole"])) for p in PARTS])
    for i, p in enumerate(PARTS):
        if i in dyn_v:
            Vr = dyn_v[i]
        else:
            V_ = p["V"]
            if p["m"] in SC and SC[p["m"]] != 1.0:
                V_ = V_ * (1.0, 1.0, SC[p["m"]])
            Vr = xform(M[p["m"]], V_)
        if p["dyn"]:
            TN[T_SLICE[i]] = corner_normals(Vr, p["F"])
        if lie or anim == "sink":
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.003)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    vact = np.repeat(act, [len(p["V"]) for p in PARTS])
    shift = np.zeros(3)
    over = (BOT_ROW + floor - 0.05 - AY) / S_PX + W @ UPV                             # < 0: this vertex would fall below the ground row
    if C["settle"]:            # cloth on the ground before him: he is set back a little, so that it has room
        shift[1] = -min(float(over[vact].min()), 0.0) * C["settle"] / math.sin(ELEV)
        W[:, 1] += shift[1]
        over = (BOT_ROW + floor - 0.05 - AY) / S_PX + W @ UPV
    if lie:                    # he lies where he fell: moved whole on to the ground row, his middle on the anchor
        lo = float(over[vact].min())
        shift[1] = -(lo if lo < 0 else lo * min(1.0, lie)) / math.sin(ELEV)
        xs = W[vact, 0]
        shift[0] = -min(1.0, C["turn"]) * 0.5 * float(xs.min() + xs.max())
        W += shift
        over = (BOT_ROW + floor - 0.05 - AY) / S_PX + W @ UPV
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Mw = {k: T(shift) @ ROOT @ v for k, v in M.items()}
    return dict(view=view_deg, anim=anim, f=f, W=W, TN=TN, C=C, M=Mw, act=act, root=T(shift) @ ROOT, orb=xform(Mw["staff"], ORB), eyes=(xform(Mw["H"], EYE_L), xform(Mw["H"], EYE_R)), shift=shift)


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    P = pose("idle", 0, 0)
    W = P["W"][np.repeat(P["act"], [len(p["V"]) for p in PARTS])]
    top, bot = (W @ UPV).max(), (P["W"][FEETV] @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()
print(f"{TAG} model: {len(PARTS)} pieces, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# ---- a quick look at how much room every pose leaves in its cell (no picture is made): --extent
if "--extent" in ARGV:
    for d_, deg_ in DIRS:
        AY = -1e5
        AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg_)["W"][SEATV] @ UPV).min())
        for a_ in ANIMS + (["sink"] if d_ == "s" else []):
            row_ = []
            if a_ == "sink":
                CELL, AX, BOT_ROW, AY = CELL_SINK, CELL_SINK / 2.0, CELL_SINK - 8, AY + 32
            for f_ in range(SINK_N if a_ == "sink" else FRAMES):
                P_ = pose(a_, f_, deg_)
                s_ = project(P_["W"][np.repeat(P_["act"], [len(p["V"]) for p in PARTS])])
                row_.append(f"{f_}:{int(s_[:, 0].min()) - 1},{int(s_[:, 1].min()) - 1},{CELL - 1 - int(s_[:, 0].max()) - 1},{int(s_[:, 1].max()) - BOT_ROW}")
            print(f"{TAG} {d_:>2} {a_:11s} L,T,R,below  " + "  ".join(row_))
            if a_ == "sink":
                CELL, AX, BOT_ROW, AY = CELL0, CELL0 / 2.0, CELL0 - 8, AY - 32
    sys.exit(0)
# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(P):
    """The posed figure -> per-pixel buffers over the whole cell. A pixel is the piece most of its samples fall on."""
    W, act = P["W"], P["act"]
    ti = np.nonzero(act[T_PART])[0]
    if len(ti) == 0:
        return None
    TR = TRIS[ti]
    bvh = BVHTree.FromPolygons(W.tolist(), [tuple(t) for t in TR.tolist()], all_triangles=True)
    sh_bvh = BVHTree.FromPolygons(W.tolist(), [tuple(t) for t in TRIS[ti[P_CAST[T_PART[ti]]]].tolist()], all_triangles=True)
    scr = project(W[np.unique(TR)])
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
        d0 = 0.0
        for i in range(w):
            hit = rc((xs[i], oy + _DIR[1] * d0, oz + _DIR[2] * d0), _DIR)
            if hit[0] is not None:
                idx[n] = hit[2]
                dist[n] = hit[3] + d0
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    if len(hi) == 0:
        return None
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / S_PX
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / S_PX, UPV[1] * tt + VIEW[1] * 6.0, UPV[2] * tt + VIEW[2] * 6.0], 1)
    loc = org - VIEW * dist[hi][:, None]
    tq = ti[idx[hi]]
    tri = TRIS[tq]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1 = np.clip((d11 * d20 - d01 * d21) / den, 0, 1)
    b2 = np.clip((d00 * d21 - d01 * d20) / den, 0, 1)
    b0 = np.clip(1 - b1 - b2, 0, 1)
    mix = lambda A: A[:, 0] * b0[:, None] + A[:, 1] * b1[:, None] + A[:, 2] * b2[:, None]
    rest = mix(REST[tri])
    attr = V_ATTR[tri[:, 0]] * b0 + V_ATTR[tri[:, 1]] * b1 + V_ATTR[tri[:, 2]] * b2
    nl = mix(P["TN"][tq])                       # the normal, in the space of the piece's matrix
    pid = T_PART[tq]
    gn = np.cross(v0, v1)
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    inside = (gn @ VIEW) < -0.02            # (only where the wall cuts a piece open)
    so = loc + gn * 0.010 + KEY * 0.004
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    for q, o in enumerate(so.tolist()):
        shadow[q] = src(o, _KEY, 2.5)[0] is not None

    def full(vals, fill, dtype):
        a = np.full(h * w, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape(y1 - y0, K, x1 - x0, K).swapaxes(1, 2).reshape(y1 - y0, x1 - x0, K * K)

    Pi = full(pid, -1, np.int64)
    votes = (Pi[..., :, None] == Pi[..., None, :]).sum(-1) * np.where(Pi >= 0, REG_W[P_REG[np.maximum(Pi, 0)]], 0.0)
    rep = votes.argmax(-1)[..., None]
    part_ = np.take_along_axis(Pi, rep, -1)[..., 0]
    same = Pi == part_[..., None]
    ns = np.maximum(same.sum(-1), 1)
    avg = lambda vals: (full(vals, 0.0, np.float64) * same).sum(-1) / ns
    cov = (Pi >= 0).mean(-1)

    def place(a, fill, dtype):
        o = np.full((CELL, CELL) + a.shape[2:], fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    vec = lambda A: np.stack([avg(A[:, k]) for k in range(3)], -1)
    return dict(cov=place(cov, 0.0, np.float64), part=place(np.where(cov > 0, part_, -1), -1, np.int64), dep=place(np.where(cov > 0, avg(dist[hi]), 99.0), 99.0, np.float64),
                shad=place(avg(shadow.astype(float)), 0.0, np.float64), rest=place(vec(rest), 0.0, np.float64), nl=place(vec(nl), 0.0, np.float64), loc=place(vec(loc), 0.0, np.float64),
                attr=place(avg(attr), 0.0, np.float64), inside=place(avg(inside.astype(float)), 0.0, np.float64))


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



JOIN, JOIN_W, DEEP = 0.012, 0.0015, 0.055        # nearer than JOIN two pieces touch: one of them (always the same) gives the joint; farther than DEEP it is a gap
HOLD = 13.0                                      # degrees a plate may have turned from the still before it is shaded as turned
STILL_M, EYES = {}, {}                           # per view, from the still: the matrices; where the eyes sit on the head


def shading_rot(P):
    """Each plate is lit as it stood in the still until it has turned by HOLD from there, then as much less than it has turned.
    Cloth brings its own normals: they only turn with him."""
    out, done = [], {}
    S = STILL_M.get(P["view"])
    for p in PARTS:
        if p["dyn"]:
            out.append(P["root"][:3, :3])
            continue
        if p["m"] not in done:
            R1 = P["M"][p["m"]][:3, :3]
            if S is not None:
                R0 = S[p["m"]][:3, :3]
                a = rot_angle(R0, R1)
                R1 = R0 if a <= HOLD else rot_between(R0, R1, (a - HOLD) / a) if a < 3 * HOLD else R1 if a > 4 * HOLD else rot_between(R0, R1, 2 / 3 + (a - 3 * HOLD) / (3 * HOLD))
            done[p["m"]] = R1
        out.append(done[p["m"]])
    return np.stack(out)


def cam_depth(q):
    return 6.0 - float(np.asarray(q) @ VIEW)


# which wing is the far one: it is a tone darker
FAR = {45: "l", 90: "l", 135: "l", 225: "r", 270: "r", 315: "r"}
# the eyes: two narrow slants, falling towards the nose. (dx, dy, how hot) for the one on the picture's left; the other is turned round
EYE_FULL = ((-2, -1, 2), (-1, -1, 3), (0, -1, 2), (-1, 0, 2), (0, 0, 3), (1, 0, 4))
EYE_SLIM = ((-1, -1, 2), (0, -1, 3), (0, 0, 3), (1, 0, 4))
#        view: (his left eye, his right eye) -> the shape each shows
EYE_SHAPE = {0: (EYE_FULL, EYE_FULL), 45: (EYE_SLIM, EYE_FULL), 315: (EYE_FULL, EYE_SLIM), 90: (None, EYE_SLIM), 270: (EYE_SLIM, None)}


def ember_level(attr, p_, C):
    """How hot a burning edge is: hotter to the tips, hottest on the long blades; a slow wave creeps out along it. -> 0 .. 3"""
    row = P_ROWS[p_]
    x = np.cos(2 * math.pi * (0.8 * attr - C["wave"] + P_PHI[p_]))
    v0 = 0.80 + 1.15 * sm((attr - 0.62) / 0.38) + 0.52 * x + 2.2 * C["hot"]
    v1 = 0.30 + 0.75 * sm((attr - 0.74) / 0.26) + 0.42 * x + 1.6 * C["hot"]
    return np.digitize(np.where(row == 0, v0, v1), [0.72, 1.62, 2.75])


RAYS = {1: [(0, 2), (90, 2), (180, 2), (270, 2)],
        2: [(0, 5), (45, 3), (90, 5), (135, 3), (180, 5), (225, 3), (270, 5), (315, 3)],
        3: [(0, 8), (30, 3), (60, 4), (90, 9), (120, 4), (150, 3), (180, 8), (210, 3), (240, 4), (270, 8), (300, 4), (330, 3)]}
FLASH_R = {1: 6.0, 2: 7.6, 3: 9.6}


def flash_layer(P):
    """The orb's flare on the blow: a hard white-hearted disc and its rays, on the orb itself. -> palette index, -1 nothing."""
    fl = np.full((CELL, CELL), -1, dtype=np.int64)
    n = P["C"]["flash"]
    if not n:
        return fl
    bx, by = project(P["orb"])
    cx, cy = float(round(bx)), float(round(by))
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    r = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
    R = FLASH_R[n]
    for ang_, l_ in RAYS[n]:
        ux, uy = math.cos(math.radians(ang_)), -math.sin(math.radians(ang_))
        for t in np.arange(0, l_, 0.5):
            for w in ((-0.5, 0.5) if t < l_ * 0.55 else (0.0,)):
                x_, y_ = int(math.floor(cx + ux * (R + t) - uy * w)), int(math.floor(cy + uy * (R + t) + ux * w))
                if 3 <= x_ < CELL - 3 and 3 <= y_ < BOT_ROW:
                    fl[y_, x_] = C_E[3 if t < l_ * 0.5 else 2 if t < l_ - 1.2 else 1]
    if n > 1:
        fl[r < R] = C_E[2]
    fl[r < R * 0.84] = C_E[3]
    fl[r < R * (0.50 if n < 3 else 0.62)] = C_E[4]
    return fl


def shade(B, P):
    """Buffers of one frame -> (index image (-1 = transparent), the solid mask)."""
    C = P["C"]
    solid = B["cov"] >= 0.50
    solid |= (B["part"] >= 0) & P_THIN[np.maximum(B["part"], 0)] & (B["cov"] >= 0.38)
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["part"] >= 0
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg = np.where(solid, P_REG[p_], -1)
    wing = solid & P_WING[p_]
    cloth = solid & P_CLOTH[p_]
    lining = cloth & (B["inside"] > 0.5)
    shad = (B["shad"] > 0.5) & ~lining & ~wing
    lit_a = -0.07 * (reg == RI["armor"])
    N = np.einsum("...ij,...j->...i", shading_rot(P)[p_], B["nl"])
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    N = np.where(lining[..., None], -N, N)
    lit = N @ KEY
    lit = np.where(wing, W_AMB + W_LIT * lit, lit) + P_BIAS[p_] + lit_a
    if P["view"] in FAR:
        lit = np.where(wing & (P_LEFT[p_] == (FAR[P["view"]] == "l")), lit - 0.20, lit)
    R = B["rest"]
    who0 = noise3(R.reshape(-1, 3) + p_.reshape(-1, 1) * 1.3, 0.055).reshape(part.shape)
    # ---- what is painted on: the gold line of the cuirass, the cross and the border of the panel
    m = part == PN["chest"]
    if m.any():
        reg[m] = np.where(chest_paint(R[m]) > 0, RI["gold"], reg[m])
    m = (part == P_PANEL) & ~lining
    cross = m & cross_paint(R)
    reg = np.where(cross, RI["cross"], np.where(m & (B["attr"] < 0.0185), RI["gold"], reg))
    hemline = (part == P_ROBE) & (np.abs(R[..., 2] - 0.152) < 0.013) & (who0 < 0.80)          # a border of gold thread, half of it gone
    reg = np.where(hemline | (np.isin(p_, P_SLEEVE) & solid & (R[..., 2] < -0.163)), RI["gold"], reg)
    reg = np.where(lining, RI["lining"], reg)
    # ---- the tone of everything
    v = lit - SHADE * shad
    if C["glow"] > 0:                      # the orb lights what faces it
        d = P["orb"] - B["loc"]
        dist = np.linalg.norm(d, axis=-1)
        v = v + solid * 0.62 * C["glow"] * np.clip((N * d).sum(-1) / np.maximum(dist, 1e-6), 0, 1) / (1.0 + (dist / 0.30) ** 2)
    tone = np.minimum(np.digitize(v, TONES), 4)
    who = noise3(R.reshape(-1, 3) + p_.reshape(-1, 1) * 3.7, 0.040).reshape(part.shape)
    worn = noise3((R.reshape(-1, 3) + p_.reshape(-1, 1) * 1.9) * (2.0, 1.6, 1.1), 0.075).reshape(part.shape)
    tone = np.where(solid & (reg == RI["armor"]) & (worn > 0.62) & (tone > 0), tone - 1, tone)                                  # blackened
    grime = noise3(R.reshape(-1, 3) * (1.7, 0.0, 0.8), 0.060).reshape(part.shape)
    tone = np.where((reg == RI["ivory"]) & (grime + 0.55 * np.clip((0.30 - R[..., 2]) / 0.24, 0, 1) > 0.86) & (tone > 1), tone - 1, tone)          # dirty, most at the hem
    tone = np.where((part == P_ROBE) & ~lining & (B["attr"] + 0.16 * (worn - 0.5) > 0.90) & (tone > 0), tone - 1, tone)          # singed at the hem
    spec = (N @ HALF > P_SPEC[p_]) & ~shad & (who < 0.70) & solid
    tone = np.where(spec, np.maximum(tone + 1, 4), tone)
    tone = np.clip(tone, 0, 5)
    for _ in range(2):                     # specks of one pixel join what is round them
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (6,), dtype=int)
        for dy, dx in N4:
            sp, stn, sr = shifted(part, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(reg, dy, dx, -1)
            ok = (sp == part) & (sr == reg) & solid
            same_n += ok & (stn == tone)
            for k in range(6):
                votes[..., k] += ok & (stn == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2)
        tone = np.where(lone, votes.argmax(-1), tone)

    # ---- the seams within one piece
    pan = np.zeros(solid.shape, dtype=np.int64)
    for i, p in enumerate(PARTS):
        if p["seams"] is not None:
            m = part == i
            if m.any():
                pan[m] = p["seams"](R[m])
    seam = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((-1, 0), (0, -1)):
        seam |= solid & (shifted(part, dy, dx, -1) == part) & (shifted(pan, dy, dx, 0) != pan)
    seam &= (reg != RI["gold"]) | np.isin(p_, P_HALO)
    rope = reg == RI["rope"]
    gseam = seam & (np.isin(p_, P_HALO) | rope)              # engraved, twisted: a darker tone, not a black line
    seam &= ~gseam
    lip = solid & ~seam & ((shifted(seam, 1, 0, False) & (shifted(part, 1, 0, -1) == part)) | (shifted(seam, 0, 1, False) & (shifted(part, 0, 1, -1) == part)))
    tone = np.where(lip & (tone < 4) & ~shad, tone + 1, tone)
    tone = np.where(gseam, np.maximum(tone - 2, 0), tone)

    # ---- the pale edge: the first pixel of a plate at its top and its left, where it stands before what is behind it
    blk = np.where(solid, P_BLK[p_], -1)
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((1, 0), (0, 1)):
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        edge |= solid & (nb_ != blk) & (nd - B["dep"] > np.where(wing, JOIN_W, JOIN))
    edge &= P_EDGE[p_] & ~lining & (lit > 0.10) & ~cross
    hard = edge & ~shad & (lit > 0.36) & ((who < 0.74) | cloth)
    tone = np.where(wing, np.where(edge & (lit > 0.30), np.minimum(tone + 1, 4), tone),
                    np.where(hard, 5, np.where(edge & ~shad, np.minimum(np.maximum(tone + 1, 3), 4), np.where(edge, np.minimum(tone + 1, 3), tone))))
    # ---- the bounce: one pixel inside the outline on the dark side
    open_r = ~shifted(solid, 0, -1, False) | (shifted(B["dep"], 0, -1, 99.0) - B["dep"] > 0.20)
    tone = np.where(solid & open_r & (tone < 2) & P_EDGE[p_] & ~lining & ~wing, 2, tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[np.maximum(reg, 0), tone][solid]

    # ---- what gives its own light: the burning edges, the orb
    em = solid & (reg == RI["ember"])
    if em.any():
        lv = ember_level(B["attr"], p_, C)
        if P["view"] in FAR:
            lv = np.where(P_LEFT[p_] == (FAR[P["view"]] == "l"), np.maximum(lv - 1, 0), lv)
        img[em] = np.array(C_E)[lv][em]
    m = part == P_ORB
    if m.any():
        face, side = N @ VIEW, N @ KEY
        L, pu = C["orb"], C["pulse"]
        if L == 0:
            img[m] = np.array(C_G)[np.where(side > 0.80, 2, np.where(side > 0.35, 1, 0))][m]
        else:
            hi_, mi_, lo_ = {1: (1.1, 0.97, 0.80), 2: (0.93 - 0.05 * pu, 0.78 - 0.08 * pu, 0.52 - 0.06 * pu), 3: (0.80, 0.60, 0.36), 4: (0.55, 0.30, 0.0)}[L]
            hot = 0.75 * face + 0.25 * np.clip(side, 0, 1) + 0.0
            img[m] = np.array(C_E)[np.where(hot > hi_, 4, np.where(hot > mi_, 3, np.where(hot > lo_, 2, 1)))][m]

    # ---- the joints: where one piece stands before another, the farther pixel is line; where two touch, one of them gives it
    line, deep, far = seam.copy(), np.zeros(solid.shape, dtype=bool), np.zeros(solid.shape, dtype=bool)
    noline = np.isin(reg, [RI["core"], RI["orb"]])
    goldrim = np.isin(p_, P_RIMS) & solid
    for dy, dx in N4:
        nb_, nd, nw = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0), shifted(wing, dy, dx, False)
        other = solid & (nb_ >= 0) & (nb_ != blk)
        d = B["dep"] - nd
        J = np.where(wing & nw, JOIN_W, JOIN)
        line |= other & ((d > J) | ((np.abs(d) <= J) & (blk < nb_) & ~goldrim))
        deep |= other & (d > DEEP)
        far |= other & (d > 0.14)
    line &= ~noline | (far & (reg == RI["orb"]))
    img[line] = C_JOINT
    img[line & deep] = C_OUT
    soft = line & wing & ~deep               # between two feathers: a fold, not a crack
    img[soft] = REG_COL[RI["feather"], np.clip(tone - 2, 0, 5)][soft]
    # ---- the cross stands on the cloth: a shade under it and to its right
    cr = solid & (part == P_PANEL) & (reg == RI["ivory"]) & ~line & (shifted(cross, 1, 0, False) | shifted(cross, 0, 1, False))
    img[cr] = REG_COL[RI["ivory"], 0]

    # ---- while he still seems holy (the entrance): the same picture in the other colours, down to where it has gone out
    if C["holy"] is not None:
        z, u = B["loc"][..., 2], np.abs(B["loc"][..., 0])
        wh = C["wing_holy"]
        hm = solid & np.where(wing, (z > wh[0] - wh[1] * u) if wh else False, z > C["holy"])
        halo = solid & np.isin(p_, P_HALO)
        hm = np.where(halo, bool(C["whole"]), hm)
        img[hm] = HOLY_COL[np.maximum(reg, 0), tone][hm]
        ln = hm & line
        img[ln] = ci(G2)
        img[ln & deep] = ci(G1)
        img[hm & cr] = ci(I2)
        if C["holy"] > 0 or wh is None or wh[0] > 0:
            img[solid & ~hm & ~halo & grow(hm & ~halo)] = C_E[2]              # the edge of the light as it goes
            img[solid & ~hm & ~halo & grow(grow(hm & ~halo)) & ~grow(hm & ~halo)] = C_E[1]
    # ---- the eyes: a stamp that sits on the head
    head = P["M"]["H"]
    ex, ey = np.floor(project(head[:3, 3])).astype(int)
    if C["eyes"] and P["view"] in EYE_SHAPE:
        for k, shape in enumerate(EYE_SHAPE[P["view"]]):
            if shape is None:
                continue
            at = np.floor(project(P["eyes"][k])).astype(int) - (ex, ey)
            if P.get("first"):
                EYES[(P["view"], k)] = at
            if P["view"] in STILL_M and rot_angle(STILL_M[P["view"]]["H"][:3, :3], head[:3, :3]) < 12.0:
                at = EYES[(P["view"], k)]
            sg = 1 if k == 1 else -1                     # his right eye is on the picture's left
            for dx, dy, h in shape:
                x, y = ex + at[0] + sg * dx, ey + at[1] + dy
                if C["eyes"] < 0:                            # closed: a short line each
                    if dy == 0 and part[y, x] == P_FACE:
                        img[y, x] = ci(G3)
                    continue
                if 0 < x < CELL - 1 and 0 < y < CELL - 1 and part[y, x] == P_FACE:
                    img[y, x] = C_E[max(0, h - 1 if C["eyes"] == 1 else h - 0 if C["eyes"] == 2 else min(h + 1, 4)) if C["eyes"] else 0]

    # ---- the outline over everything, then the flare
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    if C["holy"] is not None and C["holy"] < 0.0:
        img[ringm] = ci(G1)
    fl = flash_layer(P)
    m = (fl >= 0) & ~(solid & ~np.isin(p_, P_STAFF) & (B["dep"] < cam_depth(P["orb"]) - 0.07))
    img[m] = fl[m]
    img[:1, :] = -1
    img[-1:, :] = -1
    if C["ground"]:            # the walking shot: down by the walk's bob
        img, solid = shifted(img, C["ground"], 0, -1), shifted(solid, C["ground"], 0, False)
    return img, solid


W_AMB, W_LIT = float(arg("--wamb", 0.30)), float(arg("--wlit", 0.55))
P_RIMS = [i for i, p in enumerate(PARTS) if p["reg"] == RI["gold"] and p["blk"] != p["name"]]
P_SLEEVE = [PN["sleeve_r"], PN["sleeve_l"]]
P_STAFF = [i for i, p in enumerate(PARTS) if p["m"] == "staff"]
P_HALO = [i for i, p in enumerate(PARTS) if p["name"].startswith("halo")]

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
def frame(anim, f, deg, first=False):
    P = pose(anim, f, deg)
    if first:
        P["first"] = True
    return shade(cast(P), P)[0]


cells, sink_cells = {}, {}
SINK = "--sink" in ARGV or not PARTIAL
if "--sink" in ARGV:
    DIRS = [d for d in ALL_DIRS if d[0] == "s"]
FR = [int(x) for x in arg("--frames").split(",")] if arg("--frames") else None
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths from view to view, so the origin row
    # is re-seated per view. Every clip of a view is seated like its still: planted feet never leave where the still has them.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][SEATV] @ UPV).min())
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    P0["first"] = True
    shade(cast(P0), P0)
    for anim in ["idle"] if QUICK or "--sink" in ARGV else ANIMS:
        for f in ([0] if QUICK or "--sink" in ARGV else FR if FR and anim != "idle" else [0] if FR else range(FRAMES)):
            cells[(dname, anim, f)] = frame(anim, f, deg)
    if SINK and dname == "s":            # the entrance: the same figure in a bigger cell
        CELL, AX, BOT_ROW = CELL_SINK, CELL_SINK / 2.0, CELL_SINK - 8
        AY += CELL_SINK - CELL0
        for f in FR if FR else range(SINK_N):
            sink_cells[f] = frame("sink", f, deg)
        CELL, AX, BOT_ROW = CELL0, CELL0 / 2.0, CELL0 - 8
        AY -= CELL_SINK - CELL0
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack ends, on the still: those frames ARE the idle's first frame.
for dname, _ in DIRS:
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
        if (dname, anim, f) in cells and (dname, "idle", 0) in cells:
            n_ = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            if n_:
                print(f"{TAG} {dname} {anim} {f}: {n_} px differed from the still before it was made the still")
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
    if (dname, "death", FRAMES - 2) in cells and (dname, "death", FRAMES - 1) in cells:          # settled: the last two frames of the death are one picture
        cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
if SINK_N - 1 in sink_cells and ("s", "idle", 0) in cells:                                       # and the entrance ends on it, in its bigger cell
    big_ = np.full((CELL_SINK, CELL_SINK), -1, dtype=np.int64)
    d_ = CELL_SINK - CELL0
    big_[d_:, d_ // 2:d_ // 2 + CELL0] = cells[("s", "idle", 0)]
    print(f"{TAG} sink {SINK_N - 1}: {int((big_ != sink_cells[SINK_N - 1]).sum())} px differed from the still before it was made the still")
    sink_cells[SINK_N - 1] = big_

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + list(sink_cells.values()) for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
for d_, _ in DIRS:
    ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
worst = {}
FLOOR_OF = dict(death=4, attack=1, walk=1, walk_attack=1)
for (dname, anim, f), im in list(cells.items()) + [(("s", "sink", f), im) for f, im in sink_cells.items()]:
    ys, xs = np.nonzero(im >= 0)
    n_ = im.shape[0]
    m = int(min(xs.min(), ys.min(), n_ - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > n_ - 8 + FLOOR_OF.get(anim, 0) or (anim == "idle" and ys.max() != n_ - 8):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {n_ - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
if "--margins" in ARGV:
    for (dname, anim) in sorted({k[:2] for k in cells}):
        ms = []
        for f in sorted(k[2] for k in cells if k[:2] == (dname, anim)):
            ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
            ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
        print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))
    print(f"{TAG} sink margins  " + "  ".join(f"{f}:L{np.nonzero(im >= 0)[1].min()} T{np.nonzero(im >= 0)[0].min()} R{CELL_SINK - 1 - np.nonzero(im >= 0)[1].max()} B{np.nonzero(im >= 0)[0].max()}" for f, im in sink_cells.items()))

# -------------------------------------------------------------------- output --
have = lambda *k: k in cells
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


def cellimg(key, bg):
    return flat(to_rgba(cells[key]), bg)


def rows_of(tiles, n):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % n)
    return np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)


for dname, _ in DIRS:
    if "--sink" in ARGV:
        break
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        if all(have(dname, a, f) for f in range(FRAMES)):
            save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
        fs_ = [f for f in range(FRAMES) if have(dname, a, f)]
        if fs_:
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), big(rows_of([cellimg((dname, a, f), BG_DARK) for f in fs_], 4), 3))
    if have(dname, "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
for a in ANIMS:            # every view of a clip at the size the game shows it: a row per direction
    fs_ = [f for f in range(FRAMES) if all(have(d, a, f) for d, _ in DIRS)]
    if fs_ and "--sink" not in ARGV:
        save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate([np.concatenate([cellimg((d, a, f), BG_DARK) for f in fs_], 1) for d in COMPASS if have(d, a, fs_[0])], 0))
if all(have(d, "idle", 0) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), big(rows_of([cellimg((d, "idle", 0), BG_DARK) for d in COMPASS], 4), 4))
    save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in COMPASS], 8) for bg in FLOORS], 0), 2))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in FLOORS], 0))
    if have("n", "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 4) for bg in (FLOORS[0], FLOORS[4])], 0), 2))
    if have("n", "walk_attack", 7):
        save_rgba(os.path.join(OUT, "walk_attack_compare.png"), big(np.concatenate([np.concatenate([cellimg((d, a, f), "3a3a40") for f in range(FRAMES)], 1) for d in ("s", "se", "e", "n", "w") for a in ("attack", "walk_attack")], 0), 3))
if sink_cells:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    fs_ = sorted(sink_cells)
    if len(fs_) == SINK_N:
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_sink.png"), np.concatenate([to_rgba(sink_cells[f]) for f in fs_], 1))
        save_rgba(os.path.join(OUT, "entrance_contact_3x.png"), big(rows_of([flat(to_rgba(sink_cells[f]), FLOORS[0]) for f in fs_], 6), 3))
    save_rgba(os.path.join(VIEWS, "sink.png"), big(rows_of([flat(to_rgba(sink_cells[f]), FLOORS[0]) for f in fs_], 3 if len(fs_) < 7 else 6), 2))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2", "--anims=idle,walk,attack,walk_attack,death",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
