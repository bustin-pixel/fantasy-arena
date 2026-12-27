"""The Bandit King, boss of the Rogue's Den: 48 sprite files of 224 px and two entrance strips of 160.

    blender -b --factory-startup -P bandit_king.py -- [--quick | --dirs s,se | --anims attack | --door] [--frames 3,4]
                                                      [--flicker] [--no-gif] [--out DIR] [--height 124]
    (or run.sh with the same arguments; check.cjs reads the finished files again, on its own)

Blender is only the numeric host: he is built here from numbers, posed frame by frame, and ray cast at 4 x 4 samples a pixel into a
224 px cell (anchor 112,216; the strips 160, anchor 80,152; camera 30 degrees up; light fixed to the screen, upper left). Each material has its own ramp and
thresholds, so nothing outside the 32 named colours can reach a file. Every facing is a real render, none is mirrored.

    parts      hull, belly, fur, coat, chains, crown, falchion, arms, legs; each hangs on one named matrix
    channels   what a frame says: hips, trunk, head, the two fists, blade, feet, crown; base_pose() lists them all
    pose       channels -> vertices on the ground's own space; fists and feet are reached by two-bone arms and legs
    clips      idle and walk in channels(), the slash in ATT, the death in DEATH, the way in in door_in() and door_out()
    cast       ray casting; clip=("front" | "back", y) keeps what stands before or behind the wall's plane
    shade      tones, seams, lit edges, joint lines, outline; draw_eyes and draw_marks stamp the small things

THE DOOR (out/enter/). 22 frames, facing south. The wall is the upright plane through the ground on row 152, the doorway an arch
56 x 56 px on it. bandit_king_s_door_in.png is what is behind the plane (darker the deeper), bandit_king_s_door.png what is before
it. In frames 0 to 12 the anchor is the foot of the wall; FROM FRAME 13 all of him is in front, the anchor is his own ground point,
STEP = 20 px in front of the wall, and _in is empty. With that step the falchion stands on one spot of the floor from 3 to 16.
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
UNIT = "bandit_king"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = 224                           # a boss: a square cell, anchor (cell / 2, cell - 8); 224 and not 160, for the slash reaches 110 px out
DOOR_CELL = 160                      # the entrance strips stay 160 px: the game cuts them to the doorway
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 124))   # px, outline to outline, standing, facing south, with the crown
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
FLOORS = ("404030", "503020", "805020", "404040", "201030", "702030")       # the floors of the den; he fights on the last two
BG_DARK = FLOORS[4]

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
HALF = KEY + VIEW; HALF /= np.linalg.norm(HALF)                    # where polished metal throws the key back at the camera


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: colour #4a2c3a (wine-stained leather), accent #e8b04b (the crown).
OUTLINE, JOINT = "150a0e", "24131c"
WHITE = "fff3c4"
RAMPS = {  # six tones, dark to light
    "skin":  ("4a2a20", "7a4a35", "b07a55", "c98f68", "dda37a", "f2c79c"),
    "coat":  (JOINT, "4a2c3a", "6b3f50", "8a5468", "8a5468", "c08a9a"),
    "trim":  ("4a2c3a", "6b3f50", "8a5468", "c08a9a", "c08a9a", "c08a9a"),       # the turned edge of the coat
    "lining": (JOINT, JOINT, "4a2c3a", "4a2c3a", "4a2c3a", "6b3f50"),
    "fur":   ("3a2b22", "5f4a38", "8a7056", "8a7056", "b89c7a", "b89c7a"),
    "boot":  (JOINT, "3a2b22", "5f4a38", "5f4a38", "8a7056", "b89c7a"),
    "strap": (JOINT, "3a2b22", "5f4a38", "5f4a38", "8a7056", "b89c7a"),
    "purse": ("3a2b22", "5f4a38", "8a7056", "b89c7a", "b89c7a", "f2c79c"),
    "hose":  (JOINT, "2e2733", "2e2733", "3c4454", "3c4454", "6c7789"),
    "red":   ("5a1218", "8f1f22", "c8332b", "c8332b", "e8604a", "e8604a"),
    "gold":  ("5a3212", "9a6322", "c88c34", "e8b04b", "ffd97a", WHITE),
    "steel": ("3c4454", "6c7789", "9daab8", "dfe6ee", "dfe6ee", WHITE),
    "ruby":  ("5a1218", "c8332b", "c8332b", "e8604a", "e8604a", WHITE),
    "jade":  ("2fae74", "2fae74", "2fae74", "2fae74", "2fae74", WHITE),
    "core":  (JOINT,) * 6,
}
# the colour of the line where a piece of this material stands behind something
LINES = {"skin": "4a2a20", "gold": "5a3212", "red": "5a1218", "steel": "3c4454", "fur": "3a2b22", "purse": "3a2b22"}
TONES_R = {  # N.L where one tone becomes the next
    "skin":  (0.10, 0.40, 0.66, 0.84, 1.20), "coat": (0.16, 0.44, 0.80, 0.93, 1.20), "trim": (0.10, 0.40, 0.72, 0.90, 1.2),
    "fur":   (0.10, 0.42, 0.66, 0.84, 1.20), "gold": (0.10, 0.36, 0.62, 0.84, 0.965), "steel": (0.05, 0.34, 0.58, 0.80, 0.985),
    "red":   (0.10, 0.44, 0.70, 0.90, 1.20), "hose": (0.05, 0.40, 0.70, 0.90, 1.20), "boot": (0.10, 0.36, 0.66, 0.84, 1.20),
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT = ci(OUTLINE), ci(JOINT)
REG_NAMES = list(RAMPS)
RI = {r: i for i, r in enumerate(REG_NAMES)}
REG_COL = np.array([[ci(c) for c in RAMPS[r]] for r in REG_NAMES])
REG_W = np.array([{"core": 0.7, "gold": 1.35, "steel": 1.3, "ruby": 2.4, "jade": 2.4, "red": 1.1}.get(r, 1.0) for r in REG_NAMES])
REG_LINE = np.array([ci(LINES.get(r, JOINT)) for r in REG_NAMES])
REG_T = np.array([TONES_R.get(r, (0.12, 0.42, 0.70, 0.86, 1.20)) for r in REG_NAMES])
SHADE = float(arg("--shade", 0.34))                    # how much darker a cast shadow makes a thing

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
PARTS = []       # dict(name, V, F, N (per corner), attr (per vertex), reg, m, bias, spec, caster, blk, fam, seams, show, edge, dyn)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def part(name, geo, m, reg="skin", bias=0.0, spec=0.0, caster=True, at=None, turn=None, blk=None, fam=None, crease=44.0, seams=None, show=None,
         edge=1, attr=None, dyn=False):
    """One piece. m = the matrix it hangs on; turn (3x3) and at place it there. spec > 0: a gleam that wide (degrees).
    blk: pieces of one blk have no line between them. fam: pieces of one family (the flesh) get a line only where one hides the
    other, not where they touch. seams(points) -> panel number: a line is cut where it changes. show = drawn only in poses that
    ask for this tag. edge: 0 no lit edge, 1 a soft one, 2 a hard one. dyn = cloth: its points are worked out anew in every pose."""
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
        S = ((U[ts] @ U[ts].T) > cc).astype(float) @ X[ts]
        for q, t in enumerate(ts):
            for k_ in range(3):
                if inv[F[t, k_]] == v:
                    N[t, k_] = S[q]
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    PARTS.append(dict(name=name, V=V, F=F, N=N, attr=np.zeros(len(V)) if attr is None else np.array(attr, dtype=float), reg=RI[reg], m=m,
                      bias=bias, spec=spec, caster=caster and show is None, blk=blk or name, fam=fam or name, seams=seams, show=show, edge=edge, dyn=dyn))
    return PARTS[-1]


def corner_normals(V, F):
    """Smooth normals of a sheet or a tube -> per triangle corner."""
    X = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    S = np.zeros_like(V)
    for k_ in range(3):
        np.add.at(S, F[:, k_], X)
    return unitv_rows(S)[F]


def ang(P, yc=0.0):
    """Degrees round the trunk: 0 its front, + its left, 180 its back."""
    return np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - yc)))


# --- proportions (+X is HIS LEFT, -Y is forward, Z is up; 0.0128 is about a pixel)
Z_HIP, Z_WAIST = 0.480, 0.540
NECK = np.array([0.000, -0.095, 1.120])
SHO_R, SHO_L = np.array([-0.450, 0.010, 1.030]), np.array([0.450, 0.010, 1.030])
UA, FA, FIST = 0.300, 0.245, 0.085        # upper arm, forearm to the wrist, wrist to the middle of the fist
HIP_R, HIP_L = np.array([-0.195, 0.010, Z_HIP - 0.010]), np.array([0.195, 0.010, Z_HIP - 0.010])
TH, SH = 0.250, 0.240
LEG = 0.050                               # how much longer his legs are than the trunk was first drawn for: the hips, and all above them, stand that much higher
ANKLE = np.array([0.0, 0.020, 0.100])
FEET0 = ((0.255, -0.115, 0.0, 18.0, 0.0), (-0.265, 0.035, 0.0, -22.0, 0.0))          # left (+X), right: x, y, z, toe-out, pitch

# --- the trunk (B): one big hard barrel of flesh
T_ROWS = [(0.470, 0.330, -0.235, 0.230), (0.520, 0.380, -0.295, 0.258), (0.600, 0.425, -0.350, 0.282), (0.700, 0.448, -0.380, 0.300), (0.800, 0.455, -0.385, 0.312),
          (0.900, 0.458, -0.362, 0.322), (1.000, 0.462, -0.318, 0.318), (1.070, 0.445, -0.265, 0.298), (1.130, 0.380, -0.210, 0.258), (1.180, 0.262, -0.165, 0.205), (1.205, 0.160, -0.135, 0.150)]
T_N = 2.5
_td = np.array(catmull(T_ROWS, 10))


def skin_pt(z, deg, off=0.0):
    """A point of the trunk's skin at a height and an angle, pushed outwards by off."""
    rx, yf, yb = (float(np.interp(z, _td[:, 0], _td[:, k])) for k in (1, 2, 3))
    a = math.radians(deg)
    e = 2.0 / T_N
    return ((rx + off) * _pw(math.sin(a), e), (yf + yb) / 2 - ((yb - yf) / 2 + off) * _pw(math.cos(a), e), z)


part("flesh", hull(T_ROWS, 48, 3, T_N), "B", "skin", blk="flesh", fam="flesh", spec=0)
part("belly", superellipsoid(0.850, 0.690, 0.500, 1.0, 1.0, 40, 22, (0.0, -0.190, 0.752)), "Be", "skin", blk="flesh", fam="flesh", spec=9.0, caster=False)
for _n, _s in (("r", -1), ("l", 1)):
    part(f"pec_{_n}", superellipsoid(0.330, 0.170, 0.215, 0.9, 0.9, 24, 14), "B", "skin", at=(0.160 * _s, -0.272, 0.985), turn=rot("z", 13.0 * _s) @ rot("x", -14.0), fam="flesh", bias=0.02, caster=False)
part("neck", tube([(1.080, 0.200, 0.190, 0, -0.030), (1.150, 0.176, 0.168, 0, -0.060), (1.240, 0.160, 0.156, 0, -0.085)], 28, 2), "B", "skin", blk="flesh", fam="flesh", bias=-0.10)

# --- the coat (B): a shell over it, wide open in front
C_A0 = np.array([(0.500, 60.0), (0.600, 60.0), (0.750, 58.0), (0.900, 50.0), (1.000, 47.0), (1.085, 62.0), (1.180, 78.0)])
a0_of = lambda z: float(np.interp(z, C_A0[:, 0], C_A0[:, 1]))
_cz = [0.540, 0.570, 0.600, 0.660, 0.720, 0.780, 0.840, 0.900, 0.950, 1.000, 1.050, 1.090, 1.130, 1.165]


def coat_shell(d0, d1, o0, o1, zs, n):
    """Between two angles (functions of z), from the offset o0 to the offset o1 of the skin."""
    return loft([[skin_pt(z, d0(z) + (d1(z) - d0(z)) * i / n, o1) for z in zs] + [skin_pt(z, d0(z) + (d1(z) - d0(z)) * i / n, o0) for z in reversed(zs)] for i in range(n + 1)])


part("coat", coat_shell(a0_of, lambda z: 360.0 - a0_of(z), 0.004, 0.032, _cz, 56), "B", "coat", fam="coat", edge=2,
     seams=lambda P: np.where(P[:, 1] < 0.02, 0, np.where(P[:, 2] > 1.005 - 0.30 * np.abs(P[:, 0]) ** 1.5, 1, np.where(P[:, 0] < 0, 2, 3))))
for _n, _s in (("r", -1), ("l", 1)):         # its turned edge
    part(f"lapel_{_n}", coat_shell(lambda z: _s * (a0_of(z) - 1.0), lambda z: _s * (a0_of(z) + 8.5), 0.0, 0.050, _cz[:-2], 4), "B", "trim", fam="coat", caster=False, edge=2)
    for _k, _z in enumerate((0.640, 0.745, 0.850)):
        _p = np.array(skin_pt(_z, _s * (a0_of(_z) + 13.5), 0.030))
        part(f"btn{_k}_{_n}", superellipsoid(0.044, 0.044, 0.044, 1, 1, 10, 6), "B", "gold", at=_p, caster=False, edge=0)
# the half-belt at the small of his back, with its two buttons
part("half", coat_shell(lambda z: 146.0, lambda z: 214.0, 0.026, 0.050, [0.690, 0.700, 0.745, 0.755], 14), "B", "trim", fam="coat", caster=False, edge=2, bias=-0.05)
for _k, _a in enumerate((152.0, 208.0)):
    part(f"hbtn{_k}", superellipsoid(0.050, 0.036, 0.050, 1, 1, 10, 6), "B", "gold", at=skin_pt(0.722, _a, 0.054), caster=False, edge=0)

# --- the fur collar (B): a matted roll round the neck, over the shoulders and down the front of the coat, all tufts
F_PATH = [(-0.335, -0.335, 0.850), (-0.325, -0.338, 0.925), (-0.332, -0.290, 1.010), (-0.360, -0.180, 1.085), (-0.365, -0.020, 1.125), (-0.290, 0.150, 1.135), (-0.120, 0.225, 1.130)]
F_PATH = F_PATH + [(0.0, 0.236, 1.128)] + [(-x, y, z) for x, y, z in reversed(F_PATH)]
_fp = np.array(catmull(F_PATH, 8))
_fs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_fp, axis=0), axis=1))]) / np.linalg.norm(np.diff(_fp, axis=0), axis=1).sum()
f_r = lambda t: 0.030 + 0.062 * math.sin(math.pi * min(max(t, 0.02), 0.98)) ** 0.75
part("fur", sweep(_fp.tolist(), f_r, 12, up=(0.0, -0.3, 1.0)), "B", "fur", blk="fur0", fam="fur", edge=0)
_tuft = []
for _row, (_cnt, _w, _len, _rr) in enumerate(((34, -58.0, 0.112, 0.040), (31, -8.0, 0.104, 0.040), (28, 42.0, 0.090, 0.036), (25, 92.0, 0.074, 0.036), (22, 138.0, 0.064, 0.032))):     # outer and lower, middle, upper
    for _i in range(_cnt):
        _t = (_i + 0.5 + 0.30 * (hash1(_row * 97 + _i) - 0.5)) / _cnt
        _c = np.array([np.interp(_t, _fs, _fp[:, k]) for k in range(3)])
        _d = np.array([np.interp(min(_t + 0.01, 1), _fs, _fp[:, k]) - np.interp(max(_t - 0.01, 0), _fs, _fp[:, k]) for k in range(3)])
        _d = unitv(_d)
        _out = unitv(np.array([_c[0], _c[1] + 0.02, 0.0]) if abs(_c[0]) + abs(_c[1]) > 0.05 else np.array([0, 1.0, 0]))
        _out = unitv(_out - _d * float(_out @ _d))
        _upn = unitv(np.cross(_d, _out)) * (1 if np.cross(_d, _out)[2] > 0 else -1)
        _n = unitv(_out * math.cos(math.radians(_w)) + _upn * math.sin(math.radians(_w)))
        _r = f_r(_t)
        _L = _len * (0.75 + 0.55 * hash1(_row * 31 + _i * 3)) * (0.62 + 0.38 * _r / 0.092)
        _dirn = unitv(_n * 0.55 + np.array([0, 0, -1.0]) * (0.75, 0.75, 0.35, 0.10, 0.45)[_row] + _d * 0.5 * (hash1(_i * 7 + _row) - 0.5) * 2)
        _b = _c + _n * (_r * 0.72)
        _path = [_b - _dirn * 0.02, _b + _dirn * _L * 0.45 + _n * 0.018, _b + _dirn * _L]
        _k0 = _rr * (0.70 + 0.30 * _r / 0.092)
        part(f"tuft{_row}_{_i}", sweep(_path, lambda q, k=_k0: max(k * (1 - q) ** 0.8, 0.003), 7, up=tuple(_n + 0.01)), "B", "fur", blk=f"fur{1 + (_i + _row) % 3}", fam="fur", caster=False, edge=0,
             bias=0.16 * (hash1(_i * 5 + _row * 11) - 0.5) + (0.04, 0.02, 0.0, 0.0, -0.05)[_row])

# --- the hips (P): hose, a wide belt, a buckle like a plate, a fat purse
part("pelvis", tube([(0.330, 0.200, 0.190, 0, 0.0, 2.4), (0.390, 0.290, 0.235, 0, 0.0, 2.5), (0.470, 0.340, 0.250, 0, -0.005, 2.5), (0.530, 0.345, 0.255, 0, -0.01, 2.5)], 32, 2), "P", "hose", fam="hose", caster=False)
part("belt", hull([(0.478, 0.380, -0.285, 0.275), (0.484, 0.420, -0.325, 0.318), (0.582, 0.474, -0.372, 0.352), (0.590, 0.452, -0.350, 0.330)], 48, 1, T_N), "P", "strap", edge=2, bias=0.02)
_b = PARTS[-1]["V"]
_b[:, 2] += 0.13 * _b[:, 1] + 0.008                    # it sags under the belly
part("plate", slab((0.280, 0.050, 0.150), 0.022), "P", "gold", at=(0.0, -0.398, 0.470), turn=rot("x", -20.0), caster=False, bias=0.02, edge=2, fam="buckle")
part("plate_in", slab((0.190, 0.050, 0.078), 0.012), "P", "gold", at=(0.0, -0.404, 0.469), turn=rot("x", -20.0), caster=False, bias=-0.34, edge=0, fam="buckle")
part("plate_b", superellipsoid(0.070, 0.050, 0.056, 1, 1, 12, 8), "P", "ruby", at=(0.0, -0.430, 0.468), caster=False, edge=0)
part("purse", tube([(-0.112, 0.030, 0.026), (-0.100, 0.076, 0.062), (-0.050, 0.100, 0.080), (0.000, 0.088, 0.070), (0.045, 0.040, 0.034), (0.060, 0.034, 0.030)], 20, 3), "Pu", "purse", spec=8.0, caster=False, bias=0.14)
part("purse_t", lathe([(0.048, 0.040), (0.052, 0.050), (0.066, 0.050), (0.070, 0.040)], 14), "Pu", "gold", caster=False, edge=0)
part("purse_n", lathe([(0.066, 0.030), (0.095, 0.056), (0.100, 0.050)], 12), "Pu", "purse", caster=False, edge=0, bias=0.1)

# --- the head (H; its origin is the neck)
H_ROWS = [(-0.060, 0.105, 0.100, 0, -0.015, 2.2), (-0.030, 0.146, 0.142, 0, -0.020, 2.2), (0.020, 0.165, 0.162, 0, -0.018, 2.2), (0.080, 0.164, 0.165, 0, -0.012, 2.2), (0.140, 0.150, 0.160, 0, -0.004, 2.2),
          (0.200, 0.142, 0.154, 0, 0.000, 2.2), (0.248, 0.120, 0.132, 0, 0.003, 2.1), (0.284, 0.084, 0.094, 0, 0.004, 2.0), (0.302, 0.040, 0.046, 0, 0.005, 2.0), (0.306, 0.003, 0.003, 0, 0.005, 2.0)]
_hd = np.array(catmull(H_ROWS, 10))


def head_pt(z, deg, off=0.0):
    rx, ry, cy = (float(np.interp(z, _hd[:, 0], _hd[:, k])) for k in (1, 2, 4))
    a, e = math.radians(deg), 2.0 / 2.2
    return ((rx + off) * _pw(math.sin(a), e), cy - (ry + off) * _pw(math.cos(a), e), z)


part("skull", tube(H_ROWS, 40, 3), "H", "skin", fam="head", spec=12.0, bias=0.03)
for _n, _s in (("r", -1), ("l", 1)):
    part(f"brow_{_n}", superellipsoid(0.160, 0.086, 0.056, 0.8, 0.8, 16, 8), "H", "skin", at=(0.066 * _s, -0.132, 0.196), turn=rot("y", -13.0 * _s) @ rot("z", 17.0 * _s), blk="skull", fam="head", bias=0.06, caster=False)
    part(f"ear_{_n}", superellipsoid(0.046, 0.076, 0.098, 0.9, 0.9, 12, 8), "H", "skin", at=(0.164 * _s, 0.012, 0.130), turn=rot("z", -18.0 * _s), blk="ear" + _n, fam="ear", caster=False)
part("socket", superellipsoid(0.230, 0.050, 0.044, 0.7, 0.7, 20, 8), "H", "core", at=(0.0, -0.140, 0.158), caster=False, edge=0, fam="head")
part("bridge", superellipsoid(0.050, 0.070, 0.090, 0.8, 0.8, 10, 8), "H", "skin", at=(0.0, -0.152, 0.158), caster=False, edge=0, fam="head", blk="skull", bias=0.06)


# the mask: a kerchief over nose and jaw, knotted at the nape
def mask_fn(u, v):
    a = 360.0 * u - 180.0
    c = math.cos(math.radians(a))
    zt = 0.110 + 0.022 * max(c, 0.0) ** 4 + 0.034 * max(-c, 0.0)
    zb = -0.052 if abs(a) < 78 else -0.052 + 0.142 * ease(min((abs(a) - 78) / 50.0, 1.0))
    z = zb + (zt - zb) * v
    nose = 0.034 * max(0.0, 1 - abs(a) / 26.0) * math.exp(-((z - 0.092) / 0.040) ** 2)
    x, y, z_ = head_pt(z, a, 0.013 + 0.008 * math.sin(math.pi * v) * max(c, 0))
    return x, y - nose, z_


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


part("mask", band(mask_fn, 60, 9), "H", "red", blk="mask", fam="mask", caster=False, bias=0.06,
     seams=lambda P: np.where(P[:, 1] > -0.02, 0, np.digitize(P[:, 2] + 2.6 * P[:, 0] ** 2, [-0.006, 0.052])))
part("bib", loft([[(-0.128, -0.128, -0.030), (0.0, -0.190, -0.045), (0.128, -0.128, -0.030)], [(-0.060, -0.180, -0.100), (0.0, -0.212, -0.108), (0.060, -0.180, -0.100)],
                  [(-0.004, -0.208, -0.172), (0.0, -0.212, -0.176), (0.004, -0.208, -0.172)]]), "H", "red", blk="mask", fam="mask", caster=False, bias=-0.04)
part("knot", superellipsoid(0.078, 0.066, 0.066, 0.9, 0.9, 14, 8), "H", "red", at=(0.0, 0.176, 0.122), caster=False, bias=0.05)
TAILS = {   # through these points, from the knot (model space, standing): one thrown over his left shoulder, one down his back
    "a": [(0.010, 0.190, 0.124), (0.095, 0.262, 0.186), (0.200, 0.272, 0.182), (0.305, 0.228, 0.162), (0.405, 0.150, 0.168)],
    "b": [(-0.010, 0.190, 0.118), (-0.040, 0.330, 0.165), (-0.075, 0.460, 0.080), (-0.105, 0.505, -0.070), (-0.112, 0.500, -0.225)]}


def tail_geo(which, sway=(0.0, 0.0), flap=0.0, ph=0.0):
    P_ = np.array(TAILS[which])
    t = np.linspace(0, 1, 5)
    P_ = P_ + np.stack([sway[0] * t ** 1.5, sway[1] * t ** 1.5, 0 * t], 1)
    q = 0.0 if which == "a" else 1.4
    if which == "a":
        P_[:, 2] += flap * t * np.sin(ph - 3.4 * t + q)
        P_[:, 1] += 0.5 * flap * t * np.cos(ph - 3.4 * t + q)
    else:
        P_[:, 0] += flap * t * np.sin(ph - 3.4 * t + q)
    return sweep(catmull([tuple(p) for p in P_], 5), lambda s_: 0.020 + 0.036 * min(1.0, s_ * 1.8) if s_ < 0.97 else 0.016, 10, up=(0.0, 1.0, 0.0) if which == "a" else (0.0, 0.0, 1.0), flat=0.30 if which == "a" else 1.0)


part("tail_a", tail_geo("a"), "H", "red", fam="tail", caster=False, dyn=True, bias=0.04)
part("tail_b", tail_geo("b"), "H", "red", fam="tail", caster=False, dyn=True, bias=0.04)

# --- the crown (Cr; its origin is the middle of its foot): too small for him, worn a little askew
CR_N = 8
_cs = 8 * CR_N
_tri = lambda i: 1 - abs(((i / 8.0) % 1.0) * 2 - 1)
_cring = lambda r, z: [(r * math.sin(2 * math.pi * i / _cs), -r * math.cos(2 * math.pi * i / _cs), z(i) if callable(z) else z) for i in range(_cs)]
_top = lambda i: 0.066 + 0.090 * _tri(i + 4)
_rg = [_cring(0.108, 0.0), _cring(0.124, 0.0), _cring(0.129, 0.060), _cring(0.137, _top), _cring(0.127, _top), _cring(0.116, 0.050), _cring(0.108, 0.0)]
part("crown", loft(_rg, (False, False)), "Cr", "gold", fam="crown", spec=7.0, edge=2, bias=0.02, caster=False, crease=30)
part("crown_rim", loft([_cring(0.110, -0.004), _cring(0.131, -0.004), _cring(0.136, 0.010), _cring(0.131, 0.024), _cring(0.118, 0.024)], (False, False)), "Cr", "gold", fam="crown", edge=2, bias=-0.10, caster=False)
part("gem_r", superellipsoid(0.054, 0.030, 0.046, 0.9, 0.9, 12, 8), "Cr", "ruby", at=(0.139 * math.sin(math.radians(-23)), -0.139 * math.cos(math.radians(23)), 0.045), caster=False, edge=0)
part("gem_l", superellipsoid(0.054, 0.030, 0.046, 0.9, 0.9, 12, 8), "Cr", "jade", at=(0.139 * math.sin(math.radians(23)), -0.139 * math.cos(math.radians(23)), 0.045), caster=False, edge=0)
CROWN_ON = T((0.004, 0.004, 0.246)) @ R4(ypr(0.0, 3.0, 5.0))             # on his head (H)

# --- the arms: a big sleeve rolled up over the elbow, a bare forearm like a ham, a fist full of rings
SIDE = rot("y", 90.0)
for _n, _s in (("r", -1), ("l", 1)):
    SM = "S" + _n.upper()
    part(f"cap_{_n}", superellipsoid(0.330, 0.350, 0.340, 0.95, 0.95, 28, 16, (0.010 * _s, 0.0, -0.020)), SM, "coat", fam="coat", edge=2, bias=0.02)
    part(f"ua_{_n}", tube([(-0.290, 0.128, 0.128), (-0.200, 0.142, 0.144), (-0.080, 0.150, 0.154), (0.020, 0.130, 0.135)], 26, 3), f"ua_{_n}", "coat", fam="coat", edge=2)
    part(f"cuff_{_n}", lathe([(-0.330, 0.118), (-0.322, 0.140), (-0.290, 0.150), (-0.255, 0.149), (-0.244, 0.132)], 24, 2.0, 2), f"ua_{_n}", "trim", caster=False, edge=2)
    part(f"elbow_{_n}", superellipsoid(0.232, 0.232, 0.220, 1, 1, 20, 12), f"fa_{_n}", "skin", fam=f"arm_{_n}", blk=f"arm_{_n}", caster=False)
    part(f"fa_{_n}", tube([(-0.262, 0.072, 0.066), (-0.215, 0.086, 0.078), (-0.130, 0.116, 0.108), (-0.050, 0.122, 0.116), (0.020, 0.108, 0.108)], 26, 3), f"fa_{_n}", "skin", fam=f"arm_{_n}", blk=f"arm_{_n}", spec=0)
    # the fist, closed (F: -Z on from the forearm, -Y where the knuckles look, +X to his left)
    _f = f"fist_{_n}"
    part(f"palm_{_n}", superellipsoid(0.182, 0.150, 0.176, 0.55, 0.60, 24, 14), f"F_{_n}", "skin", fam=f"arm_{_n}", show=_f)
    for _j in range(4):
        part(f"fing{_j}_{_n}", slab((0.049, 0.084, 0.128 - 0.010 * abs(_j - 1.5)), 0.018), f"F_{_n}", "skin", at=((_j - 1.5) * 0.0465, -0.066, -0.016), fam=f"arm_{_n}", bias=0.05, show=_f, caster=False)
    part(f"thumb_{_n}", slab((0.054, 0.118, 0.056), 0.018), f"F_{_n}", "skin", at=(-0.084 * _s, -0.060, 0.034), turn=rot("z", -28.0 * _s), fam=f"arm_{_n}", bias=0.04, show=_f, caster=False)
    for _j in ((0, 2) if _s > 0 else (1, 3)):
        part(f"ring{_j}_{_n}", slab((0.056, 0.092, 0.030), 0.008), f"F_{_n}", "gold", at=((_j - 1.5) * 0.0465, -0.068, 0.012), show=_f, caster=False, edge=0, bias=0.08)
# the left hand, open (at the door, and when he sets the crown straight): the palm on Op, the fingers on Of and Ot
part("opalm", slab((0.186, 0.076, 0.150), 0.028, bot=(1.0, 0.95), top=(0.72, 1.0)), "Op", "skin", at=(0.0, 0.0, -0.075), show="open_l", fam="arm_l")
for _j in range(4):
    _l = (0.076, 0.086, 0.086, 0.074)[_j]
    part(f"of{_j}", slab((0.049, 0.058, _l), 0.016), "Of", "skin", at=((_j - 1.5) * 0.049, 0.0, -_l / 2 + 0.010), show="open_l", blk=f"of{_j}", fam=f"of{_j}", bias=0.04)
    part(f"ot{_j}", slab((0.046, 0.054, _l), 0.017, bot=(0.80, 0.80)), "Ot", "skin", at=((_j - 1.5) * 0.049, 0.0, -_l / 2 + 0.012), show="open_l", blk=f"of{_j}", fam=f"of{_j}", bias=0.04)
    if _j in (0, 2):
        part(f"oring{_j}", slab((0.056, 0.066, 0.030), 0.008), "Of", "gold", at=((_j - 1.5) * 0.049, 0.0, -0.040), show="open_l", edge=0, bias=0.08)
part("othumb", slab((0.054, 0.058, 0.120), 0.018, bot=(0.80, 0.80)), "Op", "skin", at=(-0.112, -0.024, -0.076), turn=rot("y", -26.0), show="open_l", fam="arm_l")
# the bracer of gold on the left forearm; a strap on the right wrist
part("bracer", lathe([(-0.236, 0.086), (-0.232, 0.104), (-0.212, 0.106), (-0.206, 0.097), (-0.118, 0.127), (-0.112, 0.138), (-0.090, 0.140), (-0.084, 0.126)], 28), "fa_l", "gold", spec=10.0, edge=2, caster=False,
     seams=lambda P: np.digitize(P[:, 2], [-0.209, -0.115]))
part("wrist", lathe([(-0.236, 0.084), (-0.232, 0.097), (-0.180, 0.108), (-0.176, 0.096)], 24), "fa_r", "strap", caster=False, edge=2, bias=0.1)

# --- the legs: dark hose, big turned-down boots
for _n, _s in (("r", -1), ("l", 1)):
    part(f"th_{_n}", tube([(-0.240, 0.118, 0.122), (-0.110, 0.150, 0.158), (0.030, 0.168, 0.176)], 24, 3), f"th_{_n}", "hose", fam="hose", caster=False)
    part(f"sh_{_n}", tube([(-0.215, 0.090, 0.098, 0, 0.000), (-0.150, 0.100, 0.112, 0, 0.004), (-0.060, 0.124, 0.134, 0, 0.004), (0.005, 0.128, 0.134, 0, 0)], 24, 3), f"sh_{_n}", "boot", spec=7.0, fam=f"boot_{_n}", bias=-0.10)
    part(f"bcuff_{_n}", lathe([(-0.092, 0.132), (-0.098, 0.150), (-0.020, 0.172), (0.012, 0.166), (0.020, 0.140)], 26), f"sh_{_n}", "strap", caster=False, edge=2, bias=0.06)
    part(f"foot_{_n}", tube([(0.016, 0.104, 0.186, 0, -0.062, 2.8), (0.030, 0.114, 0.198, 0, -0.062, 2.8), (0.066, 0.108, 0.180, 0, -0.050, 2.6), (0.118, 0.094, 0.124, 0, -0.005, 2.3), (0.175, 0.092, 0.100, 0, 0.018, 2.0)], 30, 3), f"foot_{_n}", "boot", spec=7.0, fam=f"boot_{_n}", bias=-0.10)
    part(f"sole_{_n}", tube([(0.000, 0.106, 0.192, 0, -0.062, 2.8), (0.006, 0.120, 0.206, 0, -0.062, 2.8), (0.024, 0.120, 0.206, 0, -0.062, 2.8), (0.030, 0.108, 0.192, 0, -0.062, 2.8)], 30, 1), f"foot_{_n}", "strap", caster=False)

# --- the skirts of the coat below the belt: a sheet round the hips, wide open at the front, a worn hem. Worked out anew in every pose.
CO_NU, CO_NV, CO_TOP, CO_HEM = 84, 14, 0.530, 0.165
CO_U = np.array([i / CO_NU for _ in range(CO_NV + 1) for i in range(CO_NU + 1)])
CO_V = np.array([j / CO_NV for j in range(CO_NV + 1) for _ in range(CO_NU + 1)])
CO_CUT = [(64, 10, 0.050), (88, 8, 0.030), (116, 11, 0.066), (143, 9, 0.034), (178, 9, 0.300), (204, 10, 0.040), (232, 11, 0.064), (262, 9, 0.034), (290, 10, 0.055)]
CO_D = 60.0 + CO_U * 240.0                                        # where the cloth is at the belt: the fold and the tear it belongs to


def ragged(d, cuts, wob=0.010):
    z = wob * np.sin(d * 0.23 + 1.3)
    for c, w, dep in cuts:
        z = np.maximum(z, dep * np.maximum(0.0, 1.0 - np.abs(d - c) / w))
    return z


CO_RAG = ragged(CO_D, CO_CUT)


def coat_sheet(flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, part_=0.0, legs=None):
    """The skirt's points, in the hips' space. part_: degrees the two front edges are thrown aside; legs: what pushes it from inside."""
    v = CO_V
    op = 60.0 + 4.0 * v ** 1.2 + part_ * v ** 0.7
    d = op + CO_U * (360.0 - 2 * op)
    a = np.radians(d)
    k = 1.0 + flare * v ** 1.5
    rx, ry = (0.418 + 0.070 * v ** 0.8) * k, (0.318 + 0.070 * v ** 0.8) * k
    f = 1.0 + 0.050 * v ** 0.8 * np.cos(9 * np.radians(CO_D) + 0.4) + 0.024 * v * np.cos(14 * np.radians(CO_D) + 2.1)
    z = CO_TOP - (CO_TOP - CO_HEM - CO_RAG) * v
    if flap:
        z = z + flap * v ** 2 * np.sin(2 * np.radians(CO_D) + ph)
        f = f + 0.8 * flap * v ** 1.5 * np.cos(3 * np.radians(CO_D) - ph)
    n = np.stack([np.sin(a), -np.cos(a)], 1)
    r = np.sqrt((rx * n[:, 0]) ** 2 + (ry * n[:, 1]) ** 2) * f
    if legs is not None:                 # the legs push it out from inside
        L, R = legs
        dz = (z[:, None] - L[None, :, 2]) / 0.110
        h = n @ L[:, :2].T + R[None, :] * np.sqrt(np.clip(1 - dz ** 2, 0, 1)) + 0.014
        h = np.where(np.abs(dz) < 1, h, 0.0).max(1).reshape(CO_NV + 1, CO_NU + 1)
        for j in range(1, CO_NV + 1):    # what stands out over a knee hangs down from there
            h[j] = np.maximum(h[j], h[j - 1] - 0.003)
        for j in range(CO_NV - 1, -1, -1):          # and it slopes out to it from above
            h[j] = np.maximum(h[j], h[j + 1] - 0.018)
        h0 = h.copy()
        for _ in range(6):
            h[:, 1:-1] = 0.25 * h[:, :-2] + 0.5 * h[:, 1:-1] + 0.25 * h[:, 2:]
        h = np.maximum(h, h0 - 0.004).reshape(-1)
        r = np.where(h > r - 0.02, np.maximum(r, h) + 0.25 * np.clip(0.02 - np.abs(h - r), 0, 0.02), r)
    return np.stack([r * n[:, 0] + sway[0] * v ** 1.5, r * n[:, 1] - 0.012 + sway[1] * v ** 1.5, z], 1)


_cr0 = coat_sheet().reshape(CO_NV + 1, CO_NU + 1, 3)
_cu = np.concatenate([np.zeros((CO_NV + 1, 1)), np.cumsum(np.linalg.norm(np.diff(_cr0, axis=1), axis=2), axis=1)], axis=1)
CO_ARC = np.minimum(_cu, _cu[:, -1:] - _cu).reshape(-1)            # how far from the nearer front edge a point of the cloth lies: the turned edge
part("skirt", (coat_sheet().tolist(), grid(lambda u, v: (0.0, 0.0, 0.0), CO_NU, CO_NV)[1]), "G", "coat", caster=False, dyn=True, attr=CO_ARC, fam="coat", edge=2)

# --- the falchion (W; its origin is the middle of his fist, +Z along the blade, -Y the way its edge looks)
BL = [(0.095, 0.036, -0.042), (0.180, 0.038, -0.052), (0.248, 0.038, -0.064), (0.262, 0.038, -0.044), (0.280, 0.037, -0.070), (0.345, 0.034, -0.087), (0.400, 0.030, -0.104), (0.417, 0.029, -0.080), (0.436, 0.028, -0.115),
      (0.490, 0.022, -0.131), (0.540, 0.019, -0.136), (0.585, 0.022, -0.126), (0.628, 0.032, -0.096), (0.662, 0.045, -0.050), (0.684, 0.056, -0.004), (0.700, 0.066, 0.050)]
BL = [(z, a, min(b, a - 0.012)) for z, a, b in BL]
_sec, _at = [], []
for _z, _a, _b in BL:
    _w = _a - _b
    _sec.append([(0.0140, _a, _z), (0.0125, _a - 0.70 * _w, _z), (0.002, _b, _z), (-0.002, _b, _z), (-0.0125, _a - 0.70 * _w, _z), (-0.0140, _a, _z)])
    _at += [0.0, 0.70, 1.0, 1.0, 0.70, 0.0]
part("blade", loft(_sec), "W", "steel", caster=False, edge=0, crease=16, spec=0, attr=_at + [0.5, 0.5])
part("guard", merge(slab((0.054, 0.190, 0.036), 0.012), moved(superellipsoid(0.056, 0.050, 0.056, 1, 1, 12, 8), 0, 0.098, 0.006), moved(superellipsoid(0.056, 0.050, 0.056, 1, 1, 12, 8), 0, -0.098, 0.006)), "W", "gold", at=(0, 0, 0.088), caster=False, edge=2)
part("grip", cyl(0.024, 0.024, -0.115, 0.080, 0, 12), "W", "strap", caster=False, edge=0)
part("pommel", superellipsoid(0.074, 0.074, 0.062, 1, 1, 14, 8, (0, 0, -0.128)), "W", "gold", caster=False, edge=1)

# --- the gold on his chest: two chains that lie on the skin, a medallion
_flesh = [p for p in PARTS if p["name"] in ("flesh", "belly", "pec_r", "pec_l")]
_fb = [BVHTree.FromPolygons(p["V"].tolist(), [tuple(t) for t in p["F"].tolist()], all_triangles=True) for p in _flesh]


def on_chest(x, z, off=0.012):
    ys = [h[0][1] for h in (b.ray_cast((x, -3.0, z), (0.0, 1.0, 0.0)) for b in _fb) if h[0] is not None]
    return (x, min(ys) - off, z)


ENDS = []          # the last pieces of all: glints and grain go by a piece's number, so nobody else's may change


def chain(name, x0, z0, z1, r, p=2.0, m="B", under=()):
    """`under`: where both ends run on to, up the chest and in under the fur (x, z)."""
    xs = np.linspace(-1, 1, 41)
    pts = np.array([on_chest(x0 * t, z1 + (z0 - z1) * abs(t) ** p) for t in xs])
    for _ in range(3):
        pts[1:-1, 1] = np.minimum(pts[1:-1, 1], 0.25 * pts[:-2, 1] + 0.5 * pts[1:-1, 1] + 0.25 * pts[2:, 1])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    g = sweep(pts.tolist(), r, 8, up=(0, -1, 0))
    part(name, g, m, "gold", caster=False, edge=0, attr=np.concatenate([np.repeat(s - s[-1] / 2, 8), [s[0] - s[-1] / 2, s[-1] / 2]]), bias=0.06)
    if under:                             # the ends, pieces of their own: from behind they are left out (CHAIN_UP)
        up_ = [tuple(pts[-1])]
        for x, z in catmull([(pts[-4][0], pts[-4][2]), (x0, z0), *under], 5)[6:]:
            try:
                up_.append(on_chest(x, z))
            except ValueError:            # past the shoulder there is no chest behind it: as deep as it was
                up_.append((x, up_[-1][1], z))
        up_ = np.array(up_)
        q = s[-1] / 2 + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(up_, axis=0), axis=1))])
        for n_, s_ in (("l", 1), ("r", -1)):
            ENDS.append(((f"{name}_up_{n_}", sweep((up_ * (s_, 1, 1)).tolist(), r, 8, up=(0, -1, 0)), m, "gold"),
                         dict(caster=False, edge=0, attr=s_ * np.concatenate([np.repeat(q, 8), q[[0, -1]]]), bias=0.06, blk=name, fam=name)))


chain("chain_s", 0.200, 1.075, 0.935, 0.0165, under=[(0.250, 1.110), (0.320, 1.130)])
chain("chain_l", 0.245, 1.050, 0.815, 0.0190, 2.3, under=[(0.295, 1.080), (0.360, 1.100)])
MED = np.array(on_chest(0.0, 0.742, 0.018))
part("medal", loft([ring(z, r, r, 0, 0, 2, 26) for z, r in ((-0.02, 0.086), (0.010, 0.088), (0.018, 0.080), (0.018, 0.060), (0.010, 0.058))], (True, False)), "Md", "gold", caster=False, edge=2, bias=0.02, fam="medal")
part("medal_in", cyl(0.060, 0.060, -0.01, 0.011, 0, 22), "Md", "gold", caster=False, edge=0, bias=-0.20, fam="medal", blk="medal")
part("medal_b", superellipsoid(0.056, 0.056, 0.040, 1, 1, 14, 8, (0, 0, 0.014)), "Md", "gold", caster=False, edge=0, bias=0.10, fam="medal")

# --------------------------------------------- everything in one index space --
for _a, _k in ENDS:
    part(*_a, **_k)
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
T_NRM = np.concatenate([p["N"] for p in PARTS])
REST = np.concatenate([p["V"] for p in PARTS])
V_ATTR = np.concatenate([p["attr"] for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith(("foot_", "sole_"))) for p in PARTS])
P_REG = np.array([p["reg"] for p in PARTS])
P_BIAS = np.array([p["bias"] for p in PARTS])
P_SPEC = np.array([math.cos(math.radians(p["spec"])) if p["spec"] > 0 else 2.0 for p in PARTS])
P_CAST = np.array([p["caster"] for p in PARTS])
P_EDGE = np.array([p["edge"] for p in PARTS])
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
_fams = sorted({p["fam"] for p in PARTS})
P_FAM = np.array([_fams.index(p["fam"]) for p in PARTS])
P_THIN = np.array([p["m"] == "W" for p in PARTS])
P_SKIRT, P_BLADE, P_MASK = PN["skirt"], PN["blade"], PN["mask"]
P_CHAIN = np.array([p["name"].startswith("chain_") for p in PARTS])
CHAIN_UP = np.array([p["name"].startswith("chain_") and "_up_" in p["name"] for p in PARTS])
FINGERS = {n_: [PN[f"fing{j_}_{n_}"] for j_ in range(4)] for n_ in "rl"}

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 80.0, 140.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


def orth(U, F):
    U = unitv(U)
    F = np.array(F, dtype=float)
    return U, unitv(F - U * float(F @ U))


def slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    return a if w < 1e-6 else (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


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


def limb_m(S, E, ref):
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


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


HUNCH = 4.0                                    # degrees the trunk leans forward at rest


def trunk(C):
    """-> hips, trunk and head matrices of a set of channels (model space)."""
    Pm = T(C["b"]) @ T((0, 0, LEG + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]) @ rot("z", C["twist"])) @ T((0, 0, -Z_WAIST))
    B = T((0, 0, px_up(C["up"]))) @ B
    H = T((0, 0, px_up(C["h_up"]))) @ B @ T(NECK) @ R4(ypr(C["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"]))
    return Pm, B, H


_z0 = dict(b=(0, 0, 0), p_yaw=0, p_pitch=0, p_roll=0, yaw=0, pitch=0, roll=0, twist=0, up=0, h_up=0, h_yaw=0, h_pitch=0, h_roll=0)
_Bi = np.linalg.inv(trunk(_z0)[1])
# ---- THE HOLD, set once, in body space, and seen by eight cameras (model space as he stands): the upper arm hangs, the forearm is
# level and points forward, the falchion stands up out of the fist at a right angle to it, leaning out, its edge the way the
# knuckles look (never folded back along the forearm); the left fist on the hip
HOLD_G, HOLD_U, HOLD_E = np.array([-0.685, -0.415, 0.805]), unitv((-0.33, -0.32, 0.89)), np.array([-0.44, -0.90, 0.0])
HOLD_POLE = (0.40, 0.45, -0.85)
HIP_G = np.array([0.545, -0.110, 0.655])
HR0, HL0 = xform(_Bi, HOLD_G), xform(_Bi, HIP_G)                # in the trunk's space
FU0, FE0 = orth(_Bi[:3, :3] @ HOLD_U, _Bi[:3, :3] @ HOLD_E)


def rolled(U, E, side, fwd):
    """The wrist rolled: the blade tipped by `side` degrees (+ outwards) and `fwd` degrees (+ forward), in the trunk's space."""
    R = rot("x", fwd) @ rot("y", -side)
    return orth(R @ U, R @ E)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # the hips (and all above them)
        yaw=0.0, pitch=0.0, roll=0.0, twist=0.0, up=0, h_up=0, sho=0, bel=0,    # the trunk, about the waist; the trunk, the head, the arms, the belly: whole px on top of that
        bel_s=(1.0, 1.0, 1.0),                                       # the belly drawn in or pushed out
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0,
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=HIP_G.copy(),  # the fists: in the trunk's space, or (_w) on the ground's
        fu=FU0.copy(), fe=FE0.copy(), fu_w=None, fe_w=None,          # the falchion: where the blade points, where its edge looks (the same two ways)
        fal=None,                                                    # a falchion that has left the hand: (grip, blade, edge) on the ground's
        swipe=None,                                                  # the steel left in the air by a slash: (degrees, radius, height) where it begins, how wide it is at the blade, its brightest tone
        plant=None,                                                  # a falchion that stands in the floor stays where it is, whatever the hand does
        open_l=None,                                                 # the left hand open: dict(q its middle, f where its fingers point, n where its palm looks, c1, c2 the curl), on the ground's
        pole_r=HOLD_POLE, pole_l=(1.0, 0.45, 0.10), pole_g=False,        # (pole_g: on the ground's instead)
        # where the elbows point (+x = outwards), in the trunk's space
        feet=FEET0, knee_r=None, knee_l=None,
        crown=None,                                                  # off his head: a matrix on the ground's
        med=(0, 0), purse=(0, 0),                                    # px: the medallion and the purse swing
        flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, part_=0.0,     # the skirts
        t_sway=(0.0, 0.0), t_flap=0.0,                               # the tails of the mask
        crown_i=0, eyes=1, lie=0.0, turn=0.0, floor=0, settle=0.0, dark=None, behind=0.0, squeeze=0.0)


# ---- the walk: the left foot is put down in front on frame 0, the right on 4; the mass drops on to it a frame later.
DUTY = 0.625
STRIDE = 0.300
WALK_Y0 = FEET0[0][1] + STRIDE / 2 - 0.01
STEP_UP = 0.085
W_BOB = [1, -2, -2, 1, 1, -2, -2, 1]                 # px


def foot_path(p, x, toe, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and carried back at a constant
    speed (no sliding); its heel comes up at the end of that; then it swings through."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, max(0.0, p / DUTY - 0.74) * 70.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x + 0.03 * math.copysign(1, x) * math.sin(math.pi * t), WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 18.0 * (1 - t) ** 1.5 - 14.0 * math.sin(math.pi * t) * t)


# ---- the attack: a slash. He winds up to his right, the arm out behind him and high; it comes round at arm's length, down to the
# level, across his front, and ends level on his left. swipe: degrees from straight ahead, - to his right.
ATT = [
    None,
    # 1 the trunk turns away, the arm goes out
    dict(b=(-1, 0.010), pitch=-2, yaw=-16, roll=2, p_yaw=-5, h=(16, 3, -2), hr_w=(-0.840, -0.060, 1.000), fu_w=(-0.40, 0.14, 0.90), fe_w=(-0.50, -0.86, 0.0), pole_r=(0.6, 0.3, -0.8), hl_w=(0.560, -0.330, 0.680), pole_l=(1.0, 0.4, 0.0), sway=(0.01, -0.01)),
    # 2 wound up: the arm nearly straight, out and back, the blade behind it
    dict(b=(1, 0.030), pitch=-6, yaw=-34, roll=4, p_yaw=-10, h=(34, 4, -4), hr_w=(-0.770, 0.420, 1.230), fu_w=(-0.32, 0.50, 0.80), fe_w=(-0.72, -0.68, 0.10), pole_r=(0.5, 0.2, -0.9), hl_w=(0.560, -0.560, 0.780), pole_l=(1.0, 0.2, 0.0), sway=(0.015, -0.03), t_sway=(0, -0.02)),
    # 3 THE BLOW: past the middle, at arm's length
    dict(b=(-6, 0.060), pitch=9, yaw=15, roll=-2, p_yaw=7, h=(-16, -4, 2), hr_w=(-0.120, -0.720, 0.900), fu_w=(0.70, -0.71, 0.05), fe_w=(0.71, 0.70, 0.0), pole_r=(0.8, 0.2, -0.5), hl_w=(0.690, 0.200, 0.660), pole_l=(0.8, 0.8, 0.2), swipe=(-125.0, 1.34, 1.62, 0.26), sway=(-0.01, 0.0), flare=0.05, t_sway=(0.02, 0.05), bel=-1),
    # 4 through: level on his left
    dict(b=(-7, 0.060), pitch=9, yaw=47, roll=-2, p_yaw=14, h=(-42, -3, 2), hr_w=(0.350, -0.590, 0.900), fu_w=(0.985, -0.10, 0.08), fe_w=(0.10, 0.985, 0.0), pole_r=(0.8, 0.1, -0.5), hl_w=(0.560, 0.510, 0.710), pole_l=(0.8, 0.8, 0.2), swipe=(-55.0, 1.30, 0.98, 0.20), sway=(-0.02, 0.0), flare=0.05, t_sway=(0.04, 0.02), bel=0),
    # 5 held, the weight settles
    dict(b=(-8, 0.060), pitch=9, yaw=49, roll=-2, p_yaw=14, h=(-44, -3, 2), hr_w=(0.365, -0.575, 0.888), fu_w=(0.988, -0.05, 0.08), fe_w=(0.05, 0.988, 0.0), pole_r=(0.8, 0.1, -0.5), hl_w=(0.560, 0.520, 0.700), pole_l=(0.8, 0.8, 0.2), swipe=(20.0, 1.20, 0.92, 0.07, 1), sway=(-0.012, 0.0), flare=0.03, t_sway=(0.02, 0.0), bel=0),
    # 6 the blade comes up and back to his side
    dict(b=(-3, 0.020), pitch=3, yaw=10, roll=0, p_yaw=4, h=(-10, -2, 0), hr_w=(-0.400, -0.610, 0.870), fu_w=(-0.10, -0.40, 0.91), fe_w=(-0.20, -0.95, 0.0), pole_r=(0.5, 0.4, -0.8), hl_w=(0.560, 0.020, 0.640), sway=(0.0, 0.0), flare=0.01),
    None,     # 7 = the still, exactly
]


def spec_to(C, k):
    """Lay one of the hand-written poses over the channels."""
    k = dict(k)
    if "b" in k:
        b = k.pop("b")
        C["b"] = (k.pop("bx", 0.0), b[1], px_up(b[0]))
    if "bz" in k:
        C["b"] = (k.pop("bx", 0.0), k.pop("by", 0.0), k.pop("bz"))
    if "h" in k:
        C["h_yaw"], C["h_pitch"], C["h_roll"] = k.pop("h")
    if "hl" in k and "hl_w" not in k:
        C["hl_w"] = None
    for n_, v in k.items():
        assert n_ in C, n_
        C[n_] = np.array(v, dtype=float) if n_ in ("hr", "hl", "hr_w", "hl_w", "fu", "fe", "fu_w", "fe_w", "pole_r", "pole_l") and v is not None else v
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % (DOOR_N if anim == "door" else FRAMES)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C["ph"] = ph
    if anim == "idle":
        up = [0, 0, 1, 2, 2, 2, 1, 0][f]
        C.update(up=up, h_up=[0, 0, 0, 1, 2, 2, 2, 1][f] - up, sho=[0, 0, 0, 1, 1, 1, 0, 0][f], bel=[0, 0, 0, -1, -1, 0, 0, 0][f], med=([0, 1, 1, 1, 0, -1, -1, -1][f], 0),
                 flap=0.005, t_flap=0.012, sway=(0.004 * s, 0.0))
        C["hr"] = HR0 + (0, 0, px_up([0, 0, 0, 1, 1, 1, 0, 0][f] - up))
        C["fu"], C["fe"] = rolled(FU0, FE0, [0, 2.0, 5.0, 7.0, 6.0, 3.0, 0.5, -1.0][f], [0, 2.5, 5.0, 5.0, 2.0, -1.5, -3.0, -2.0][f])
        if f == 0:
            C["sway"] = (0.0, 0.0)
    elif anim == "walk":
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3] - 6, STEP_UP)              # the left foot lands on 0
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3] + 8, STEP_UP)        # the right on 4
        sw = math.sin(ph - 0.25)
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        C.update(b=(0.040 * sw, 0.0, px_up(bob)), p_roll=3.6 * sw, p_yaw=5.0 * c, yaw=-9.0 * c, roll=1.6 * sw, pitch=1.5, h_yaw=4.0 * c, h_roll=-4.2 * sw, h_up=0,
                 bel=[0, -1, 0, 0, 0, -1, 0, 0][f], sho=[0, 1, 0, -1, 0, 1, 0, -1][f], med=([-1, 0, 1, 1, 1, 0, -1, -1][f], [0, 0, 1, 0, 0, 0, 1, 0][f]), purse=([1, 0, -1, -1, -1, 0, 1, 1][f], 0),
                 feet=(fl, fr), flap=0.012, sway=(-0.016 * math.sin(ph - 0.9), 0.022 + 0.010 * math.cos(2 * ph - 0.6)), flare=0.02, t_flap=0.018, t_sway=(0.0, 0.03))
        C["hr"] = HR0 + (0.0, 0.050 * c, 0.010 * abs(c))
        C["fu"], C["fe"] = rolled(FU0, FE0, 3.0 + 4.0 * sw, 5.0 * math.cos(ph - 0.5))
        hw = xform(_Bi, HIP_G) + (0.012, -0.055 * c, 0.0)                          # the left fist swings with the trunk, just off the hip
        C["hl"], C["hl_w"] = hw, None
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        spec_to(C, ATT[f])
        C["floor"] = 0
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        death(C, min(f, 6), view_deg)
    elif anim == "door":
        door(C, f)
    return C


# ---- the death: he staggers, the crown slips, falls and rolls; one knee; then he crashes on his belly. Lying down he is turned so
# that he never points at the camera or away from it (LIE: which way his head lies, by view); the crown ends before his face, on the camera's side
LIE = {0: -64.0, 45: 62.0, 90: 80.0, 135: 108.0, 180: 116.0, 225: 252.0, 270: 280.0, 315: 298.0}
KNEE_FEET = ((0.270, -0.320, 0.0, 14.0, 0.0), (-0.245, 0.330, 0.0, -12.0, 62.0))
DEATH = {
    # struck: his head goes back, the free hand to the belly
    1: dict(b=(-1, 0.045), pitch=-10, yaw=-8, roll=5, p_yaw=-4, h=(-12, -10, 8), hr_w=(-0.640, -0.180, 0.720), fu_w=(-0.36, -0.28, 0.89), fe_w=(-0.60, 0.35, -0.60), pole_r=(1.0, 0.6, -0.2),
            hl_w=(0.250, -0.500, 0.840), pole_l=(1.0, -0.1, -0.4), sway=(0.0, -0.02), t_sway=(0.0, 0.03)),
    # he reels forward; the crown slips over his brow
    2: dict(b=(-5, 0.010), pitch=13, yaw=10, roll=-7, p_yaw=4, h=(8, 12, -8), hr_w=(-0.600, -0.280, 0.690), fu_w=(-0.20, -0.34, -0.92), fe_w=(-0.55, -0.10, -0.80), pole_r=(1.0, 0.5, 0.0),
            hl_w=(0.330, -0.545, 0.700), pole_l=(1.0, 0.0, -0.3), sway=(0.0, 0.02), t_sway=(0.0, -0.03)),
    # on one knee, held up by the falchion; the crown is in the air
    3: dict(bz=-0.215, by=0.020, pitch=17, yaw=-6, roll=4, h=(-6, 16, 4), hr_w=(-0.560, -0.430, 0.700), fu_w=(-0.04, -0.12, -0.99), fe_w=(-0.80, -0.60, 0.05), pole_r=(1.0, 0.6, 0.1),
            hl_w=(0.330, -0.440, 0.440), pole_l=(1.0, 0.2, 0.1), feet=KNEE_FEET, knee_r=(-0.15, -0.80, -0.60), knee_l=(0.35, -1.0, 0.2), turn=0.12),
    # he goes over; the crown is down and rolls
    4: dict(bz=-0.235, by=-0.020, p_pitch=44, p_roll=-4, pitch=12, yaw=-4, roll=0, h=(-10, -8, 6), hr_w=(-0.640, -0.700, 0.330), pole_r=(1.0, 0.5, 0.4), hl_w=(0.480, -0.760, 0.300), pole_l=(1.0, 0.5, 0.4),
            feet=((0.260, 0.080, 0.0, 14.0, 46.0), (-0.245, 0.400, 0.0, -12.0, 70.0)), knee_r=(-0.15, -0.60, -0.80), knee_l=(0.2, -0.8, -0.5), lie=0.40, turn=0.55),
    # the crash: the belly gives, the arms and the heels fly up
    5: dict(bz=-0.115, by=0.0, p_pitch=86, p_roll=2, pitch=6, yaw=0, roll=0, h=(24, -22, 0), hr_w=(-0.860, -0.640, 0.190), pole_r=(0.6, 0.2, 1.0), hl_w=(0.800, -0.840, 0.200), pole_l=(0.6, 0.2, 1.0),
            bel_s=(1.10, 0.76, 1.06), feet=((0.260, 0.500, 0.150, 20.0, 88.0), (-0.250, 0.500, 0.110, -18.0, 88.0)), knee_r=(-0.4, -0.3, -1.0), knee_l=(0.4, -0.3, -1.0), lie=0.95, turn=1.0),
    # there he lies, one hand out after his crown
    6: dict(bz=-0.105, by=0.0, p_pitch=88, p_roll=3, pitch=13, yaw=0, roll=0, h=(34, -10, 0), hr_w=(-0.830, -0.640, 0.070), pole_r=(0.6, 0.2, 1.0), pole_l=(0.6, 0.2, 1.0), hl_w=(0.700, -0.860, 0.070),
            bel_s=(1.08, 0.82, 1.04), feet=((0.270, 0.490, 0.030, 24.0, 82.0), (-0.255, 0.500, 0.030, -22.0, 82.0)), knee_r=(-0.4, -0.3, -1.0), knee_l=(0.4, -0.3, -1.0), lie=1.0, turn=1.0, eyes=0),
}


def death(C, i, view_deg):
    spec_to(C, DEATH[i])
    C["floor"] = {1: 0, 2: 0, 3: 2}.get(i, 4)
    if i == 2:
        C["crown"] = trunk(C)[2] @ CROWN_ON @ T((0.034, -0.040, -0.012)) @ R4(ypr(0.0, 17.0, 14.0))
    if i >= 4:      # the falchion: beside him where that side is the camera's; slid out before his head where it is not
        C["fal"] = ((-0.830, 0.040 if 100 < LIE[view_deg] else -0.520, 0.030), (-0.40, 0.917, 0.0), (-0.917, -0.40, 0.0)) if LIE[view_deg] < 180 and view_deg else ((-0.540, -0.700, 0.030), (0.90, -0.43, 0.0), (-0.43, -0.90, 0.0)) if i == 4 else ((-0.500, -0.950, 0.030), (0.90, -0.43, 0.0), (-0.43, -0.90, 0.0))
    if i >= 3:
        C["crown_i"] = i


CROWN_REST = {}


def crown_down(i, view_deg, head):
    """Where the crown is once it has left his head, on the ground's own space (head: the matrix of his head in this frame)."""
    if view_deg not in CROWN_REST:                       # it comes to rest before his face
        CROWN_REST[view_deg] = None
        Hf = pose("death", 6, view_deg)["M"]["H"][:3, 3]
        a = math.radians(LIE[view_deg])
        side = math.copysign(1.0, math.sin(a))
        x = min(max(Hf[0] + side * 0.27, -0.780), 0.780)
        low = -(BOT_ROW + 4 - 1.2 - AY) / (S_PX * math.sin(ELEV))
        CROWN_REST[view_deg] = (0.40 * side, low + 0.13, side) if 100 < LIE[view_deg] < 260 else (x, max(Hf[1] - 0.30, low + 0.15), side)      # (seen from behind: this side of him, or nobody would see it)
    got = CROWN_REST[view_deg]
    if got is None:
        return T((0, 0, 0))
    x, y, side = got
    if i == 3:                                           # in the air, turning over
        a = math.radians(view_deg)
        q = head[:3, 3] + np.array([math.sin(a) * 0.40, -math.cos(a) * 0.40, -0.40])
        return T(q) @ R4(rot("y", 24.0 * side) @ rot("x", 58.0))
    roll_ = {4: 150.0, 5: 40.0, 6: 0.0}[i]
    back = {4: -0.15 if 100 < LIE[view_deg] < 260 else 0.03, 5: 0.02, 6: 0.0}[i]
    R = rot("z", 34.0 * side) @ rot("y", side * {4: 88.0, 5: 72.0, 6: 76.0}[i]) @ rot("z", (roll_ + 118.0) * side)
    low = float((np.concatenate([PARTS[PN["crown"]]["V"], PARTS[PN["crown_rim"]]["V"]]) @ R.T)[:, 2].min())
    return T((x - side * back, y + 0.25 * back, 0.004 - low + (0.05 if i == 4 else 0.0))) @ R4(R)


# ---- the door. The wall is an upright plane; the doorway in it an arch ARCH_W px wide and as high: far too small for him. He is bent double
# behind it, comes through head first, then the right shoulder, sticks, comes through, sticks with the belly, pops out. Until frame
# DOOR_OUT the anchor is the foot of the wall; from there on it is his own ground point, STEP px in front of it.
DOOR_N, DOOR_OUT, STEP, ARCH_W = 22, 13, 20, 56



def arch_dims():
    """Half the doorway's width, and the height where its round top begins (model units, on the wall's plane)."""
    r = ARCH_W / 2.0 / S_PX
    return r, (ARCH_W - ARCH_W / 2.0) / (S_PX * math.cos(ELEV)), ARCH_W / 2.0 / (S_PX * math.cos(ELEV))


SOFT_M = ("P", "B", "Be", "SR", "SL", "ua_r", "ua_l", "Md", "Pu")          # what gives way when he is pressed through


def squeezed(W, k):                  # (k = 2: the right forearm too, where it comes through)
    """What is in the doorway is pressed into it, and swells out again before the wall (and behind it)."""
    r, zs, ry = arch_dims()
    soft = np.repeat(np.array([p["m"] in SOFT_M or p["dyn"] or (k == 2 and p["m"] == "fa_r") for p in PARTS]), [len(p["V"]) for p in PARTS])
    d = np.abs(W[:, 1] - WALL_Y())
    g = 1.0 + 1.9 * np.sqrt(d)
    x, z = W[:, 0], W[:, 2]
    zc = 0.36
    ax, az = np.abs(x), z - zc
    q = np.maximum(np.hypot(ax, az), 1e-6)
    cx, cz = ax / q, az / q
    lim = np.where(cx > 1e-3, (r - 0.012) / np.maximum(cx, 1e-3), 9.0)
    # the round top: |(t cx / r, (zc + t cz - zs) / ry)| = 1
    a_, b_, c_ = (cx / (r - 0.012)) ** 2 + (cz / ry) ** 2, (zc - zs) * cz / ry ** 2, ((zc - zs) / ry) ** 2 - 1
    top = (-b_ + np.sqrt(np.maximum(b_ * b_ - a_ * c_, 0.0))) / np.maximum(a_, 1e-9)
    lim = np.where((zc + lim * cz > zs) & (cz > 0), top, lim) * g
    s = q / np.maximum(lim, 1e-6)
    s1 = np.where(s < 0.72, s, 0.72 + 0.28 * np.tanh((s - 0.72) / 0.28))
    f = np.where(soft & (s > 0.72), s1 / np.maximum(s, 1e-6), 1.0)
    out = W.copy()
    out[:, 0] = x * f
    out[:, 2] = zc + az * f
    return out


FAL_IN = (np.array([-0.700, -0.510, 0.580]), np.array([0.340, 0.100, -0.935]), np.array([-0.93, -0.20, -0.30]))        # the falchion in the floor outside: grip, blade, edge (the wall's space)
HAND_L = dict(q=np.array([0.335, -0.445, 0.430]), f=np.array([0.38, -0.88, 0.16]), n=np.array([0.92, 0.38, 0.0]), c1=62.0, c2=18.0)       # the left hand round the frame
ASKEW = 13.0


def door(C, f):
    C["floor"] = 4
    if f == DOOR_N - 1:
        return
    if f < DOOR_OUT:
        door_in(C, f)
    else:
        door_out(C, f)


def door_in(C, f):
    """Written in the wall's space; y0 = where his hips' ground point stands."""
    D = {   # y0, x0, sink; hips pitch, trunk pitch, yaw, roll, twist; the head against the trunk
        0: dict(y0=0.300, x0=0.0, bz=-0.230, p=(0, 4, 0, 0, 0), h=(0, 0, 0)),
        1: dict(y0=0.550, x0=0.02, bz=-0.170, p=(34, 60, 0, 0, 0), h=(6, -62, -7)),
        2: dict(y0=0.425, x0=0.00, bz=-0.190, p=(34, 60, 0, 0, 0), h=(-6, -62, 5)),
        3: dict(y0=0.350, x0=-0.03, bz=-0.185, p=(34, 60, 0, 0, 34), h=(-32, -62, 4)),
        4: dict(y0=0.205, x0=0.03, bz=-0.165, p=(34, 60, 4, 0, 30), h=(-34, -44, 26)),
        5: dict(y0=0.085, x0=0.045, bz=-0.165, p=(32, 60, 18, 0, 18), h=(-14, -60, 12)),
        6: dict(y0=0.065, x0=0.045, bz=-0.155, p=(32, 57, 20, 0, 16), h=(-10, -58, 8)),
        7: dict(y0=0.045, x0=0.040, bz=-0.170, p=(32, 62, 18, 0, 19), h=(-12, -48, 14), eyes=0),
        8: dict(y0=-0.090, x0=0.06, bz=-0.140, p=(24, 36, 4, 0, 4), h=(-6, -50, 6)),
        9: dict(y0=-0.180, x0=0.07, bz=-0.110, p=(12, 32, -3, 0, 0), h=(0, -34, -6), bel_s=(1.0, 1.05, 1.0)),
        10: dict(y0=-0.205, x0=0.075, bz=-0.090, p=(10, 24, -2, 0, 0), h=(4, -46, -4), bel_s=(0.90, 0.88, 1.03)),
        11: dict(y0=-0.325, x0=0.06, bz=-0.115, p=(10, 30, 3, 0, 0), h=(-2, -28, 6), bel_s=(1.07, 1.01, 1.0)),
        12: dict(y0=-0.350, x0=0.04, bz=-0.095, p=(8, 22, 2, 2, 0), h=(-6, -18, 4)),
    }[f]
    y0 = D["y0"]
    M_ = lambda p: np.asarray(p, dtype=float) - (0, y0, 0)
    C["behind"] = y0
    C["b"] = (D["x0"], 0.0, D["bz"])
    C["p_pitch"], C["pitch"], C["yaw"], C["roll"], C["twist"] = D["p"]
    C["h_yaw"], C["h_pitch"], C["h_roll"] = D["h"]
    C["bel_s"], C["eyes"] = D.get("bel_s", (1, 1, 1)), D.get("eyes", 1)
    C["feet"] = ((0.200, 0.10, 0.0, 14.0, 0.0), (-0.200, 0.10, 0.0, -14.0, 0.0))
    C["squeeze"] = 2 if f == 3 else 1 if f > 3 else 0
    C["pole_g"], C["pole_r"], C["pole_l"] = True, (0.0, 0.5, -0.8) if f < 5 else (0.4, 0.6, -0.3) if f < 8 else (0.0, -0.35, -1.0), (0.6, 0.6, -0.5) if f < 9 else (0.2, 0.5, -0.9)
    if f == 0:
        C["hr_w"] = M_((-0.260, -0.200, 0.200))
        C["fal"] = (M_((-0.262, -0.330, 0.060)), (0.030, 0.0, 1.0), (-0.95, -0.30, 0.0))
        C["hl_w"] = M_((0.480, 0.150, 0.600))
        return
    if f < 3:
        C["hr_w"], C["fu_w"], C["fe_w"] = M_((-0.300, -0.120, 0.140)), np.array([-0.30, 0.95, 0.10]), np.array([-0.95, -0.30, 0.0])
    else:
        C["hr_w"], C["fu_w"], C["fe_w"], C["plant"] = M_(FAL_IN[0]), FAL_IN[1], FAL_IN[2], M_(FAL_IN[0])
    if f == 1:
        C["hl_w"] = M_((0.420, 0.050, 0.200))
    elif f <= 10:
        C["open_l"] = dict(HAND_L, q=M_(HAND_L["q"]), c1=HAND_L["c1"] + (4 if f in (6, 7, 9) else 0))
    else:
        C["hl_w"] = M_((0.830, -0.470, 0.640)) if f == 11 else M_((0.800, -0.480, 0.560))
    if f == 12:
        C["feet"] = ((0.200, 0.10, 0.0, 14.0, 20.0), (-0.290, -0.400 - y0, 0.0, -56.0, 0.0))
        C["knee_r"] = (-0.6, -1.0, 0.2)
    if f >= 4:
        C["crown"] = trunk(C)[2] @ CROWN_ON @ R4(ypr(0.0, 0.0, ASKEW * min(1.0, (f - 3) / 3.0)))


def door_out(C, f):
    """Out: written on his own ground point; the falchion stays where it stands in the floor until he pulls it out (17)."""
    up = STEP / (S_PX * math.sin(ELEV))
    G = FAL_IN[0] + (0, up, 0)
    C["floor"] = 2 if f <= 14 else 0
    held = dict(hr_w=G, plant=G, fu_w=FAL_IN[1], fe_w=FAL_IN[2], pole_r=(0.7, 0.5, 0.35))
    S = {
        13: dict(held, bz=-0.130, by=0.090, p_pitch=4, pitch=18, yaw=-4, roll=-6, h=(-4, 6, 4), feet=((0.250, 0.150, 0.0, 16.0, 48.0), (-0.255, 0.060, 0.0, -30.0, 0.0)), hl_w=(0.330, -0.400, 0.420), pole_l=(1.0, 0.3, 0.0)),
        14: dict(held, bz=-0.215, by=0.110, pitch=15, yaw=-4, roll=-4, h=(0, 16, 2), feet=((0.245, 0.360, 0.0, 12.0, 62.0), (-0.285, -0.200, 0.0, -20.0, 0.0)), knee_l=(0.15, -0.80, -0.60), knee_r=(-0.5, -1.0, 0.2), hl_w=(0.420, -0.370, 0.400), pole_l=(1.0, 0.3, 0.0)),
        15: dict(held, bz=-0.085, by=0.050, pitch=10, yaw=-3, roll=-2, h=(-1, 4, 0), hl_w=(0.480, -0.300, 0.520)),
        16: dict(held, b=(1, 0.020), pitch=-8, yaw=0, roll=1, h=(4, -17, 3), hl_w=(0.600, -0.080, 0.600), sho=1, bel=1),
        17: dict(b=(0, 0.010), pitch=-2, yaw=-5, roll=3, h=(-8, 5, -2), hr_w=(-0.660, -0.100, 0.900), fu_w=(0.10, -0.06, -0.99), fe_w=FAL_IN[2], pole_r=(1.0, 0.5, -0.4)),
        18: dict(pitch=1, h=(-4, 3, -4), open_l=dict(q=np.array([0.290, -0.180, 1.465]), f=np.array([-0.80, -0.10, 0.60]), n=np.array([-0.50, 0.62, -0.60]), c1=8.0, c2=16.0, two=True), pole_l=(1.0, 0.1, -0.6)),
        19: dict(b=(0, 0.015), pitch=-7, roll=2, yaw=-3, h=(4, -12, 4), hr_w=(-0.640, -0.120, 1.080), fu_w=(-0.22, 0.05, 0.97), fe_w=(-0.93, 0.32, 0.0), pole_r=(1.0, 0.3, -0.5), sho=1, bel=1, bel_s=(1.03, 1.0, 0.98)),
        20: dict(b=(-1, 0.010), pitch=-4, roll=-1, yaw=-3, h=(1, -8, -3), hr_w=(-0.640, -0.130, 1.050), fu_w=(-0.27, 0.02, 0.96), fe_w=(-0.93, 0.32, 0.0), pole_r=(1.0, 0.3, -0.5), sho=-1, bel=-1, med=(1, 1)),
    }[f]
    spec_to(C, S)
    if f <= 17:
        C["crown"] = trunk(C)[2] @ CROWN_ON @ R4(ypr(0.0, 0.0, ASKEW))



CROWN_IDS = [i for i, p in enumerate(PARTS) if p["m"] == "Cr"]
CROWN_V = np.repeat(np.array([p["m"] == "Cr" for p in PARTS]), [len(p["V"]) for p in PARTS])
FOOT_V = {n_: np.concatenate([PARTS[PN[f"foot_{n_}"]]["V"], PARTS[PN[f"sole_{n_}"]]["V"]]) for n_ in "rl"}
UA_REST, NOTED = {}, set()          # how each upper arm is turned against the trunk at rest; what was out of reach
LMAX = UA + FA + FIST - 0.004


def raise_by(Mloc, V, ROOT, floor):
    """How far (model units, up) a foot must be raised as a whole so that nothing of it is drawn below the row it may reach."""
    P = xform(ROOT, xform(Mloc, V))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def pooled(V, centre, side=0.35):
    """Cloth that would hang through the floor lies on it instead, spread outwards."""
    ex = np.maximum(0.012 - V[:, 2], 0.0)
    d = V[:, :2] - np.asarray(centre)[None, :2]
    n = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    V = V.copy()
    V[:, :2] += n * (ex * side)[:, None]
    V[:, 2] = np.where(ex > 0, 0.012 + 0.08 * ex * (0.5 + 0.5 * np.sin(9 * np.arctan2(d[:, 0], -d[:, 1]))), V[:, 2])
    return V


def note(anim, f, what):
    if (anim, f, what[:12]) not in NOTED and AY > -1e4:
        NOTED.add((anim, f, what[:12]))
        print(f"{TAG} note: {anim} {f}: {what}")


def WALL_Y():
    """The wall's plane: upright, through the ground that is drawn on the anchor's row."""
    return -(BOT_ROW - AY) / (S_PX * math.sin(ELEV))


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, what is lit and shown in one frame."""
    C = channels(anim, f, view_deg)
    yaw_now = view_deg + ((LIE[view_deg] - view_deg + 180) % 360 - 180) * C["turn"]
    ROOT = T((0.0, C["behind"], 0.0)) @ R4(rot("z", yaw_now))
    lie, floor = C["lie"], C["floor"]
    show = set()
    Pm, B, H = trunk(C)
    up = lambda n: T((0, 0, px_up(n)))
    Bs = up(C["sho"]) @ B
    BC = np.array([0.0, -0.05, 0.725])
    Be = up(C["bel"]) @ B @ T(BC) @ S4(*C["bel_s"]) @ T(-BC)
    M = {"P": Pm, "B": B, "H": H, "G": np.eye(4), "Be": Be}
    M["Cr"] = H @ CROWN_ON if C["crown"] is None else C["crown"]
    right = np.array([1.0, 0, 0])
    M["Md"] = T(tuple(B[:3, :3] @ right * (C["med"][0] / S_PX))) @ up(C["med"][1] + C["bel"]) @ B @ T(MED) @ R4(rot("x", 66.0))
    M["Pu"] = T((C["purse"][0] / S_PX, 0, px_up(C["purse"][1]))) @ Pm @ T((-0.335, -0.345, 0.430)) @ R4(rot("z", -46.0) @ rot("x", 6.0))
    sho = {"r": xform(Bs, SHO_R), "l": xform(Bs, SHO_L)}
    # ---- the hands and what they hold
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pole = np.array(C["pole_" + n_], dtype=float) * (sgn, 1, 1)
        if not C["pole_g"]:
            pole = B[:3, :3] @ pole
        O = C["open_l"] if n_ == "l" else None
        if O is None:
            show.add(f"fist_{n_}")
            hd = np.array(C[f"h{n_}_w"], dtype=float) if C[f"h{n_}_w"] is not None else xform(B, C["h" + n_])
            dh = float(np.linalg.norm(hd - sho[n_]))
            if dh > LMAX + 0.004:
                note(anim, f, f"{n_} hand is {dh - LMAX:.3f} out of reach")
            El, Hd, p = ik2(sho[n_], hd, UA, FA + FIST, pole)
            M[f"ua_{n_}"], M[f"fa_{n_}"] = limb_m(sho[n_], El, -p), limb_m(El, Hd, -p)
            M[f"F_{n_}"] = M[f"fa_{n_}"] @ T((0, 0, -FA - FIST))
            if n_ == "r":
                hand_r, fd = Hd, unitv(Hd - El)
            for k_ in ("Op", "Of", "Ot"):
                M.setdefault(k_, M[f"fa_{n_}"])
        else:
            show.add("open_l")
            fd_ = unitv(O["f"])
            El, Wr, p = ik2(sho[n_], np.asarray(O["q"]) - fd_ * 0.190, UA, FA, pole)
            dh = float(np.linalg.norm(np.asarray(O["q"]) - fd_ * 0.190 - sho[n_]))
            if dh > UA + FA:
                note(anim, f, f"open hand is {dh - UA - FA:.3f} out of reach")
            M[f"ua_{n_}"], M[f"fa_{n_}"] = limb_m(sho[n_], El, -p), limb_m(El, Wr, -p)
            Op = T(Wr + fd_ * 0.030) @ R4(aim((0, 0, -1), (0, -1, 0), fd_, O["n"]))
            Of = Op @ T((0, 0, -0.140)) @ R4(rot("x", -O["c1"]))
            M["Op"], M["Of"], M["Ot"] = Op, Of, Of @ T((0, 0, -0.072)) @ R4(rot("x", -O["c2"]))
            M[f"F_{n_}"] = M[f"fa_{n_}"]
        rel = B[:3, :3].T @ M[f"ua_{n_}"][:3, :3]
        UA_REST.setdefault(n_, rel)
        Q = B[:3, :3] @ rel @ UA_REST[n_].T
        M["S" + n_.upper()] = T(sho[n_]) @ R4(rot_between(B[:3, :3], Q, 0.40))
    # ---- the falchion
    if C["fal"] is None:
        G = hand_r
        U, E = orth(C["fu_w"] if C["fu_w"] is not None else B[:3, :3] @ C["fu"], C["fe_w"] if C["fe_w"] is not None else B[:3, :3] @ C["fe"])
        ref = fd - U * float(fd @ U) + 0.25 * E
        M["F_r"] = T(hand_r) @ R4(aim((1, 0, 0), (0, 0, -1), U, ref))
    else:
        G, (U, E) = np.array(C["fal"][0], dtype=float), orth(C["fal"][1], C["fal"][2])
    M["W"] = T(G if C["plant"] is None else C["plant"]) @ R4(aim((0, 0, 1), (0, -1, 0), U, E))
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
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((sgn * 0.45, -1.0, 0.15) if kp is None else kp, dtype=float))
        M[f"th_{n_}"], M[f"sh_{n_}"], M[f"foot_{n_}"] = limb_m(hip, Kn, p), limb_m(Kn, An, p), Fm
        leg_p.append((hip, Kn, An))
    # ---- the cloth: its top goes with the hips, the rest hangs; thighs push it all round, a shin only backwards
    hang = T(C["b"]) @ T((0, 0, LEG)) @ R4(rot("z", C["p_yaw"] + 0.25 * C["yaw"]))
    hi_ = np.linalg.inv(hang)
    smp = np.concatenate([np.concatenate([lerp(h0, k0, t)[None] for t in np.linspace(0.15, 1, 7)] + [np.maximum(lerp(k0, a0, t), (-9, k0[1], -9))[None] for t in np.linspace(0.15, 1, 7)]) for h0, k0, a0 in leg_p])
    rad = np.tile(np.concatenate([np.linspace(0.165, 0.172, 7), np.linspace(0.170, 0.110, 7)]), 2)
    dyn_v = {}
    Vc = coat_sheet(C["flare"], C["sway"], C["flap"], C["ph"], C["part_"], (xform(hi_, smp), rad) if lie < 0.3 else None)
    w = (np.clip(CO_V * 1.5 - 0.08, 0.0, 1.0) * (1.0 - min(1.0, lie * 1.5)))[:, None]
    if lie > 0.5:                                    # down: it lies along his legs
        Vc = Vc.copy()
        Vc[:, 1] = np.clip(Vc[:, 1], -0.22, 0.285 - 0.10 * CO_V + 0.02 * np.sin(CO_U * 40.0))
    if lie < 0.3 and C["b"][2] < 0:
        Vc = Vc.copy()
        Vc[:, 2] -= CO_V * C["b"][2] * 0.80
    Vc = xform(Pm, Vc) * (1.0 - w) + xform(hang, Vc) * w
    dyn_v[P_SKIRT] = pooled(Vc, (C["b"][0], C["b"][1]), 0.35 if lie < 0.3 else 0.10)
    for q in "ab":
        g = np.array(tail_geo(q, C["t_sway"], C["t_flap"], C["ph"])[0])
        k0 = np.array(TAILS[q][0])
        if lie > 0.3:
            g[:, 1] = k0[1] + np.minimum((g[:, 1] - k0[1]) * 1.6, 0.235 + 0.35 * (g[:, 1] - k0[1]))
        Rt = rot_between(H[:3, :3], rot("z", C["yaw"] + C["p_yaw"]), 0.85 if anim in ("door", "death") else 0.35) if lie < 0.3 else rot_between(H[:3, :3], B[:3, :3], 0.8)
        dyn_v[PN["tail_" + q]] = xform(H, k0) + (g - k0) @ Rt.T

    # ---- the world
    W, TN = np.zeros((NV_ALL, 3)), T_NRM.copy()
    act = np.array([p["show"] is None or p["show"] in show for p in PARTS])
    if float((ROOT[:3, :3] @ M["B"][:3, :3] @ np.array([0.0, -1.0, 0.0])) @ VIEW) < -0.25:         # his back to us
        act &= ~CHAIN_UP
    for i, p in enumerate(PARTS):
        Vr = dyn_v[i] if i in dyn_v else xform(M[p["m"]], p["V"])
        if p["dyn"]:
            TN[T_SLICE[i]] = corner_normals(Vr, p["F"])
        if anim in ("death", "door"):
            Vr = Vr.copy()
            if p["m"] == "W" and U[2] < -0.3:         # what of the blade is in the floor is not seen
                Vl, zc = p["V"].copy(), (float(M["W"][2, 3]) - 0.004) / -U[2]
                in_ = Vl[:, 2] > zc
                Vl[in_, 1], Vl[in_, 2] = np.clip(Vl[in_, 1], -0.125, 0.022), zc
                Vr = xform(M["W"], Vl)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.003)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    cnt = [len(p["V"]) for p in PARTS]
    if C["open_l"] is not None and C["open_l"].get("two"):            # two fingers out, two folded away
        act &= ~np.isin(np.arange(len(PARTS)), [PN["ot2"], PN["ot3"]])
    vact = np.repeat(act, cnt)
    if C["crown_i"]:
        vact &= ~CROWN_V
    shift = np.zeros(3)
    limit = lambda: (BOT_ROW + floor - 0.05 - AY) / S_PX + W @ UPV                             # < 0: this vertex would fall below the ground row
    over = limit()
    if C["settle"]:            # he is set back a little, so that what reaches forward has room
        shift[1] = -min(float(over[vact].min()), 0.0) * C["settle"] / math.sin(ELEV)
        W[:, 1] += shift[1]
        over = limit()
    if lie:                    # he lies where he fell: moved whole on to the ground row, his middle on the anchor
        lo = float(over[vact].min())
        d_ = np.array([0.0, -(lo if lo < 0 else lo * min(1.0, lie)) / math.sin(ELEV), 0.0])
        xs = W[vact, 0]
        d_[0] = -min(1.0, 1.5 * C["turn"]) * 0.5 * float(xs.min() + xs.max())
        W += d_
        shift += d_
        over = limit()
    Mw = {k: T(shift) @ ROOT @ v for k, v in M.items()}
    if C["crown_i"]:           # the crown goes its own way
        Mw["Cr"] = crown_down(C["crown_i"], view_deg, Mw["H"])
        for i in CROWN_IDS:
            p = PARTS[i]
            W[p["off"]:p["off"] + len(p["V"])] = xform(Mw["Cr"], p["V"])
    if C["squeeze"]:
        W = squeezed(W, C["squeeze"])
    over = limit()
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    trail = None
    if C["swipe"] is not None:               # where the point has just been, oldest first: round him, from where it began to where it is
        d0, r0, z0, wide = C["swipe"][:4]
        tip = xform(M["W"], np.array([0.0, 0.030, 0.690]))
        d1, r1, z1 = math.degrees(math.atan2(tip[0], -tip[1])), math.hypot(tip[0], tip[1]), tip[2]
        u = np.linspace(0.0, 1.0, 240)
        an, ra, he = np.radians(d0 + (d1 - d0) * u), r0 + (r1 - r0) * u, z1 + (z0 - z1) * (1.0 - u) ** 1.7
        trail = dict(wide=wide, most=C["swipe"][4] if len(C["swipe"]) > 4 else 3, u=u, root=T(shift) @ ROOT, at=np.stack([np.sin(an) * ra, -np.cos(an) * ra, he], -1), inn=np.stack([-np.sin(an), np.cos(an), np.zeros_like(an)], -1))
    return dict(view=view_deg, anim=anim, f=f, W=W, TN=TN, C=C, M=Mw, act=act, root=T(shift) @ ROOT, lo=float(over[vact].min()), trail=trail)


# ---- the fit: facing south, standing, the top of the crown lands on row TOP_ROW + 1 and his lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    P = pose("idle", 0, 0)
    off = lambda n: slice(PARTS[PN[n]]["off"], PARTS[PN[n]]["off"] + len(PARTS[PN[n]]["V"]))
    top, bot = (P["W"][off("crown")] @ UPV).max(), (P["W"][FEETV] @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()
print(f"{TAG} model: {len(PARTS)} pieces, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# -------------------------------------------------------------------- marks ---
# Scars and navel are strokes of one shape; which of them a view shows is decided once, from the still. So are the eyes.
MARKS = []       # dict(part, c, n, pts, col, on): in the space of the piece's matrix
_TREES = {}


def stick(name, o, d):
    """Where a ray from o along d first meets a piece -> (point, normal), in the space of its matrix."""
    if name not in _TREES:
        p = PARTS[PN[name]]
        _TREES[name] = BVHTree.FromPolygons(p["V"].tolist(), [tuple(t) for t in p["F"].tolist()], all_triangles=True)
    hit = _TREES[name].ray_cast(tuple(o), tuple(unitv(d)))
    if hit[0] is None:
        return None
    n = np.array(hit[1])
    return np.array(hit[0]), (n if float(n @ np.array(d)) < 0 else -n)


def stroke(name, pts, col, lit=None):
    """A line scratched into a piece from the front: pts (x, z)."""
    P_ = [stick(name, (x, -3.0, z), (0, 1, 0)) for x, z in pts]
    if any(q is None for q in P_):
        return
    mid = P_[len(P_) // 2]
    MARKS.append(dict(part=PN[name], c=mid[0], n=mid[1], pts=[q[0] for q in P_], col=ci(col), lit=ci(lit) if lit else None))


stroke("belly", [(-0.290, 0.800), (-0.235, 0.745), (-0.190, 0.675), (-0.165, 0.600)], "7a4a35", "f2c79c")      # an old cut across the belly
stroke("belly", [(-0.262, 0.690), (-0.170, 0.730)], "7a4a35")                                                 # its stitches
stroke("belly", [(-0.236, 0.628), (-0.142, 0.662)], "7a4a35")
stroke("pec_l", [(0.075, 1.020), (0.150, 0.985), (0.235, 0.965)], "7a4a35", "f2c79c")                          # and one on the breast
stroke("belly", [(0.225, 0.770), (0.290, 0.700)], "7a4a35", "f2c79c")
stroke("belly", [(-0.012, 0.602), (0.014, 0.602)], "4a2a20")                                                   # the navel
EYE_C = {"r": np.array([-0.064, -0.166, 0.157]), "l": np.array([0.064, -0.166, 0.157])}                        # (H)
EYE_N = {"r": unitv((-0.30, -0.95, 0.0)), "l": unitv((0.30, -0.95, 0.0))}

HOLD = 13.0                  # degrees a thing may have turned from the still before it is shaded as turned
STILL_M, MARK_ON, EYE_AT = {}, {}, {}


def thin(p, q):
    """The pixels of a thin line p-q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


def draw_marks(img, B, P, busy):
    view = P["view"]
    for i, mk in enumerate(MARKS):
        p = PARTS[mk["part"]]
        M, M0 = P["M"][p["m"]], STILL_M[view][p["m"]]
        turned = rot_angle(M0[:3, :3], M[:3, :3]) if p["m"] != "Be" else rot_angle(STILL_M[view]["B"][:3, :3], P["M"]["B"][:3, :3])
        if not (MARK_ON[(view, i)] if turned < HOLD else float((M[:3, :3] @ mk["n"]) @ VIEW) > 0.30):
            continue
        Ml = M0 if turned < HOLD else M
        o = project(xform(Ml, mk["c"]))
        ax, ay = np.floor(project(xform(M, mk["c"]))).astype(int)
        q = [np.round(project(xform(Ml, r)) - o).astype(int) for r in mk["pts"]]
        pts = [t for a, b in zip(q[:-1], q[1:]) for t in thin(a, b)]
        own = P_BLK == P_BLK[mk["part"]]
        on = lambda X, Y: 0 < X < CELL - 1 and 0 < Y < CELL - 1 and B["part"][Y, X] >= 0 and own[B["part"][Y, X]] and not busy[Y, X]
        if mk["lit"] is not None:
            for x, y in pts:
                if on(ax + x + 1, ay + y):
                    img[ay + y, ax + x + 1] = mk["lit"]
        for x, y in pts:
            if on(ax + x, ay + y):
                img[ay + y, ax + x] = mk["col"]


C_EW, C_ED, C_BROW = ci(WHITE), C_OUT, ci("3a2b22")
EYE_S = {   # an eye by how squarely it looks at the camera: rows from the brow down, o = the outer end; D dark, W white, P the pupil, . leave
    3: ("BB...", ".BBB.", ".DDDD", ".DWWD", "..DDD"),
    2: ("B...", ".BB.", ".DDD", "DWWD", "..DD"),
    1: ("B.", "BB", "DD", "WD", ".D"),
}


def draw_eyes(img, B, P):
    """Two small mean eyes: stamps that hang on the head."""
    H = P["M"]["H"]
    H0 = STILL_M[P["view"]]["H"]
    turned = rot_angle(H0[:3, :3], H[:3, :3]) >= 17.0
    Hl = H if turned else H0
    o = np.floor(project(H[:3, 3])).astype(int)
    o0 = np.floor(project(Hl[:3, 3])).astype(int)
    head = np.isin(B["part"], HEAD_IDS)
    for n_ in "rl":
        face = float((Hl[:3, :3] @ EYE_N[n_]) @ np.array([0, -1.0, 0]))
        if face < 0.16 or float((Hl[:3, :3] @ EYE_N[n_]) @ VIEW) < 0.10:
            continue
        rows = EYE_S[3 if face > 0.80 else 2 if face > 0.42 else 1]
        x, y = np.floor(project(xform(Hl, EYE_C[n_]))).astype(int) - o0 + o
        inner = 1 if float((Hl[:3, :3] @ np.array([1.0, 0, 0]))[0]) * (1 if n_ == "r" else -1) > 0 else -1       # which way his nose lies on the picture
        w = len(rows[0])
        for r_, row in enumerate(rows):
            for k_, ch in enumerate(row):
                X, Y = x + inner * (k_ - (w // 2 - (1 if inner > 0 and w % 2 == 0 else 0))), y + r_ - 3
                if ch == "." or not (0 < X < CELL - 1 and 0 < Y < CELL - 1) or not head[Y, X]:
                    continue
                if P["C"]["eyes"] == 0:                      # shut: only the line
                    if r_ == 3 or ch == "B":
                        img[Y, X] = C_BROW
                else:
                    img[Y, X] = {"D": C_ED, "W": C_EW, "B": C_BROW}[ch]


HEAD_IDS = [PN[n] for n in ("skull", "brow_r", "brow_l", "socket", "bridge")]

# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(P, clip=None):
    """The posed figure -> per-pixel buffers over the whole cell. A pixel is the piece most of its samples fall on.
    clip = ("front" | "back", y): only what stands before / behind that upright plane."""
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
        if clip and clip[0] == "back":
            d0 = (clip[1] - oy) / _DIR[1]
        for i in range(w):
            hit = rc((xs[i], oy + _DIR[1] * d0, oz + _DIR[2] * d0), _DIR)
            if hit[0] is not None and not (clip and clip[0] == "front" and hit[0][1] > clip[1]):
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
    nl = mix(P["TN"][tq])                     # the normal, in the space of the piece's matrix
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


JOIN, DEEP = 0.016, 0.075        # nearer than JOIN two pieces touch: one of them (always the same) gives the joint; farther than DEEP it is a gap


def shading_rot(P):
    """Each piece is lit as it stood in the still until it has turned by HOLD from there, then as much less than it has turned."""
    out = []
    S = STILL_M.get(P["view"])
    for p in PARTS:
        if p["dyn"]:
            out.append(P["root"][:3, :3])
            continue
        key = "B" if p["m"] == "Be" else p["m"]
        R1 = P["M"][key][:3, :3]
        if S is not None and P["C"]["lie"] < 0.5:
            R0 = S[key][:3, :3]
            a = rot_angle(R0, R1)
            R1 = R0 if a <= HOLD else rot_between(R0, R1, (a - HOLD) / a) if a < 3 * HOLD else R1 if a > 4 * HOLD else rot_between(R0, R1, 2 / 3 + (a - 3 * HOLD) / (3 * HOLD))
        out.append(R1)
    return np.stack(out)


def digitize(v, reg):
    """The tone of each pixel by its own material's thresholds."""
    return (v[..., None] >= REG_T[np.maximum(reg, 0)]).sum(-1)


SWIPE_C = [ci(h_) for h_ in ("6c7789", "9daab8", "dfe6ee", WHITE)]


def draw_trail(img, B, P, solid, ringm):
    """The steel a slash leaves in the air: a flat crescent, a point at its old end, white along the outside. Hard pixels; he hides
    what passes behind him."""
    t = P["trail"]
    tone, near = np.full(solid.shape, -1), np.full(solid.shape, 99.0)
    for q, u in enumerate(t["u"]):
        w = t["wide"] * u ** 1.25
        for k_ in np.linspace(0.0, 1.0, 24):
            p = xform(t["root"], t["at"][q] + t["inn"][q] * (w * k_))
            x, y = np.floor(project(p)).astype(int)
            if not (3 <= x < CELL - 3 and 3 <= y < CELL - 3):
                note(P["anim"], P["f"], "the swipe leaves the cell")
                continue
            c = (3 if k_ < 0.22 and u > 0.45 else 2 if k_ < 0.55 and u > 0.25 else 1 if u > 0.12 else 0)
            tone[y, x] = max(tone[y, x], min(c, t["most"]))
            near[y, x] = min(near[y, x], 6.0 - float(p @ VIEW))
    mine = np.where(solid, B["dep"], 99.0)
    edge = np.minimum.reduce([shifted(mine, dy, dx, 99.0) for dy, dx in N4])
    mine = np.where(solid, mine, np.where(ringm, edge, 99.0))
    on = (tone >= 0) & (near < mine - 0.02)
    on &= sum(shifted(on, dy, dx, False).astype(int) for dy, dx in N8) >= 2                 # no loose specks
    img[on] = np.array(SWIPE_C)[tone[on]]


def shade(B, P, whole=None):
    """Buffers of one frame -> (index image (-1 = transparent), the solid mask). whole: what of him is seen through the doorway
    in the back strip; where he goes on behind the wall the front strip has no outline."""
    C = P["C"]
    if B is None:
        return np.full((CELL, CELL), -1, dtype=np.int64), np.zeros((CELL, CELL), dtype=bool)
    solid = B["cov"] >= 0.50
    solid |= (B["part"] >= 0) & P_THIN[np.maximum(B["part"], 0)] & (B["cov"] >= 0.36)
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["part"] >= 0
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg = np.where(solid, P_REG[p_], -1)
    lining = (part == P_SKIRT) & (B["inside"] > 0.5)
    shad = (B["shad"] > 0.5) & ~lining
    N = np.einsum("...ij,...j->...i", shading_rot(P)[p_], B["nl"])
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    N = np.where(lining[..., None], -N, N)
    lit = N @ KEY + P_BIAS[p_]
    R = B["rest"]
    who = noise3(R.reshape(-1, 3) + p_.reshape(-1, 1) * 3.7, 0.042).reshape(part.shape)
    worn = noise3((R.reshape(-1, 3) + p_.reshape(-1, 1) * 1.9) * (1.3, 1.3, 0.8), 0.120).reshape(part.shape)
    coat = np.isin(reg, [RI["coat"]])
    # the turned front edge of the skirts
    reg = np.where((part == P_SKIRT) & ~lining & (B["attr"] < 0.036), RI["trim"], reg)
    v = lit - SHADE * shad - 0.17 * (coat & (worn > 0.72))                      # old wine
    v = v + np.where(reg == RI["fur"], 0.34 * (who - 0.5), 0.0)
    tone = digitize(v, reg)
    tone = np.minimum(tone, 4)
    # the blade: a pale spine, the ground edge brighter, the very edge white
    m = part == P_BLADE
    if m.any():
        if C["dark"] is None:                 # bright steel, also with its flat turned from the light
            tone = np.where(m, np.maximum(tone, 2), tone)
        flat_ = np.abs(N @ VIEW) > 0.22
        Mw, M0 = P["M"]["W"][:3, :3], STILL_M.get(P["view"])
        if M0 is not None and rot_angle(M0["W"][:3, :3], Mw) < HOLD:
            Mw = M0["W"][:3, :3]
        slim = abs(float(Mw[:, 0] @ VIEW)) < 0.32           # seen nearly along its flat: too narrow for a spine and a ground edge, they would break into dots
        t_ = np.where(shifted(part, 0, 1, -1) != part, 3, 2) if slim else np.where(B["attr"] > 0.86, 5, np.where(B["attr"] > 0.70, np.maximum(tone, 3), np.where((B["attr"] > 0.16) & (B["attr"] < 0.28), np.minimum(tone, 1), np.minimum(tone + (lit > 0.62), 3))))
        tone = np.where(m, t_ if slim else np.where(flat_, t_, np.maximum(tone, 2)), tone)
    # links of the chains
    m = solid & P_CHAIN[p_]
    if m.any():
        q = np.floor(B["attr"] / 0.030 + 0.5).astype(int) % 2 == 0
        tone = np.where(m, np.where(q, np.maximum(tone, 3), np.minimum(tone, 1)), tone)
    spec = (N @ HALF > P_SPEC[p_]) & ~shad & solid
    if (part == P_BLADE).any() and slim:
        spec &= part != P_BLADE
    tone = np.where(spec, np.minimum(np.maximum(tone + 1, 4), 5), tone)
    tone = np.clip(tone, 0, 5)
    keep = P_CHAIN[p_] | (part == P_BLADE)
    for _ in range(2):                     # specks of one pixel join what is round them
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (6,), dtype=int)
        for dy, dx in N4:
            sp, stn = shifted(part, dy, dx, -1), shifted(tone, dy, dx, -1)
            ok = (sp == part) & solid
            same_n += ok & (stn == tone)
            for k in range(6):
                votes[..., k] += ok & (stn == k)
        lone = solid & ~keep & (same_n == 0) & (votes.sum(-1) >= 2)
        tone = np.where(lone, votes.argmax(-1), tone)
    P["stat"] = {i: (int(q.sum()), float(tone[q].mean())) for i in np.unique(part[part >= 0]) for q in [part == i]}

    # ---- the seams
    pan = np.zeros(solid.shape, dtype=np.int64)
    for i, p in enumerate(PARTS):
        if p["seams"] is not None:
            m = part == i
            if m.any():
                pan[m] = p["seams"](R[m])
    seam = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((-1, 0), (0, -1)):
        seam |= solid & (shifted(part, dy, dx, -1) == part) & (shifted(pan, dy, dx, 0) != pan)
    lip = solid & ~seam & ((shifted(seam, 1, 0, False) & (shifted(part, 1, 0, -1) == part)) | (shifted(seam, 0, 1, False) & (shifted(part, 0, 1, -1) == part)))
    tone = np.where(lip & (tone < 4) & ~shad, tone + 1, tone)

    # ---- the lit edge: the first pixel of a piece at its top and its left, where it stands before what is behind it
    blk = np.where(solid, P_BLK[p_], -1)
    fam = np.where(solid, P_FAM[p_], -1)
    for n_ in "rl":                                     # fingers seen from the side stand too close for a line each: then they are one piece
        ids = FINGERS[n_]
        Mf = P["M"][f"F_{n_}"]
        S_ = STILL_M.get(P["view"])
        if S_ is not None and rot_angle(S_[f"F_{n_}"][:3, :3], Mf[:3, :3]) < 15.0:
            Mf = S_[f"F_{n_}"]
        a_, b_ = (project(xform(Mf, PARTS[i_]["V"].mean(0))) for i_ in (ids[0], ids[3]))
        if np.hypot(*(np.asarray(b_) - np.asarray(a_))) < 3 * 2.9:
            blk[np.isin(part, ids)] = P_BLK[ids[0]]
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((1, 0), (0, 1)):
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        edge |= solid & (nb_ != blk) & (nd - B["dep"] > JOIN)
    edge &= (P_EDGE[p_] > 0) & ~lining & (lit > 0.10) & (B["inside"] < 0.5)
    hard = edge & ~shad & (lit > 0.40) & (P_EDGE[p_] == 2) & ((who < 0.72) | (part == P_SKIRT))
    tone = np.where(hard, 5, np.where(edge & ~shad, np.minimum(np.maximum(tone + 1, 3), 4 + (reg == RI["skin"]) * (who > 0.5)), np.where(edge, np.minimum(tone + 1, 3), tone)))
    # ---- the bounce: one pixel inside the outline on the dark side
    open_r = ~shifted(solid, 0, -1, False) | (shifted(B["dep"], 0, -1, 99.0) - B["dep"] > 0.25)
    tone = np.where(solid & open_r & (tone < 2) & (P_EDGE[p_] > 0) & ~lining & (who < 0.75), np.minimum(tone + 1, 2), tone)

    reg = np.where(lining, RI["lining"], reg)
    if C["dark"] is not None:              # behind the wall: darker the deeper it stands; gold and steel glint longest
        depth = B["loc"][..., 1] - WALL_Y()
        dk = np.clip(np.floor(depth / 0.13 + C["dark"]), 0, 5).astype(int)
        glint = np.isin(reg, [RI["gold"], RI["steel"], RI["ruby"]])
        dk = np.where(glint, np.clip(np.floor(depth / 0.13 + 0.45 * C["dark"]).astype(int) - 1, 0, 2 + (tone < 3)), dk)
        if C["dark"] > 2:                  # only its edge glints
            dk = np.where((part == P_BLADE) & (B["attr"] < 0.80), 9, dk)
        tone = tone - dk
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = np.where(tone >= 0, REG_COL[np.maximum(reg, 0), np.maximum(tone, 0)], np.where(tone == -1, C_JOINT, C_OUT))[solid]
    img[solid & (B["inside"] > 0.5) & ~lining] = C_JOINT                         # (only where the wall cuts a piece open)

    # ---- the joints: where one piece stands before another, the farther pixel is line; where two touch, one of them gives it
    line, deep = seam.copy(), np.zeros(solid.shape, dtype=bool)
    noline = np.isin(reg, [RI["core"], RI["ruby"], RI["jade"]])
    small = P_CHAIN[p_]
    for dy, dx in N4:
        nb_, nf, nd = shifted(blk, dy, dx, -1), shifted(fam, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        other = solid & (nb_ >= 0) & (nb_ != blk)
        d = B["dep"] - nd
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (nf != fam) & (fam < nf)))
        deep |= other & (d > DEEP)
    line &= ~noline & ~(small & ~deep)
    lc = REG_LINE[np.maximum(reg, 0)]
    if C["dark"] is not None:
        lc = np.where(tone < 1, C_OUT, lc)
    img[line] = lc[line]
    img[line & deep] = np.where(np.isin(reg, [RI["skin"], RI["fur"]]) & ~(tone < 0), C_JOINT, C_OUT)[line & deep]

    if "face" not in P.get("skip", ()):
        draw_eyes(img, B, P)
    if not P.get("skip_marks"):
        draw_marks(img, B, P, line)

    # ---- the outline over everything
    ringm = ~solid & grow(solid)
    if whole is not None:
        ringm &= ~whole
    img[ringm] = C_OUT
    if P.get("trail"):
        draw_trail(img, B, P, solid, ringm)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, solid

def arch_mask():
    """The doorway as the game cuts it: ARCH_W px wide and high, a round top, its foot on the anchor's row."""
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    x_, up_ = xx + 0.5 - AX, BOT_ROW + 1 - (yy + 0.5)
    r_ = ARCH_W / 2.0
    return (np.abs(x_) < r_) & (up_ > 0) & ((up_ < ARCH_W - r_) | (np.hypot(x_, up_ - (ARCH_W - r_)) < r_))


DARK = {0: 2.3, 1: 0.9, 2: 0.9}


def render_door(P, f):
    if f >= DOOR_OUT:
        cells[("s", "door", f)] = shade(cast(P), P)[0]
        cells[("s", "door_in", f)] = np.full((CELL, CELL), -1, dtype=np.int64)
        return
    P["skip_marks"] = True
    C0 = P["C"]
    P["C"] = dict(C0, dark=DARK.get(f, 0.7))
    back, solid = shade(cast(P, ("back", WALL_Y())), P)
    m = arch_mask()
    back = np.where(grow(m, N8), back, -1)                          # nothing beyond the doorway (a pixel to spare all round)
    cells[("s", "door_in", f)] = back
    P["C"] = C0
    cells[("s", "door", f)] = shade(cast(P, ("front", WALL_Y())) if f >= 2 else None, P, whole=solid & m)[0]


def door_sheets():
    fs = sorted(k[2] for k in cells if k[1] == "door")
    if not fs:
        return
    m = arch_mask()

    def staged(f):         # what the game makes of it: the wall, the doorway, the back strip cut to it, the front strip over all
        im = np.zeros((CELL, CELL, 4), dtype=np.uint8)
        im[...] = hex_rgb(FLOORS[4]) + (255,)
        foot = BOT_ROW - (STEP if f >= DOOR_OUT else 0)
        im[:foot + 1] = hex_rgb("3c3446") + (255,)
        hole = m if f < DOOR_OUT else shifted(m, -STEP, 0, False)
        im[hole] = hex_rgb("0c0810") + (255,)
        bk = to_rgba(cells[("s", "door_in", f)])
        s_ = hole & (bk[..., 3] > 0)
        im[s_] = bk[s_]
        fr = to_rgba(cells[("s", "door", f)])
        im[fr[..., 3] > 0] = fr[fr[..., 3] > 0]
        return im

    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    if len(fs) == DOOR_N:
        for s_ in ("door", "door_in"):
            g_ = (CELL - DOOR_CELL) // 2
            for f in fs:
                lost = cells[("s", s_, f)].copy()
                lost[CELL - DOOR_CELL:, g_:CELL - g_] = -1
                if (lost >= 0).any():
                    print(f"{TAG} WARNING {s_} {f}: {(lost >= 0).sum()} px outside the {DOOR_CELL} px strip")
            save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_{s_}.png"), np.concatenate([to_rgba(cells[("s", s_, f)][CELL - DOOR_CELL:, g_:CELL - g_]) for f in fs], 1))
        save_rgba(os.path.join(OUT, "door_contact_3x.png"), big(np.concatenate([rows_of([cellimg(("s", s_, f), "504858") for f in fs if s_ == "door" or f < DOOR_OUT], 6) for s_ in ("door", "door_in")], 0), 3))
        save_rgba(os.path.join(OUT, "door_staged_3x.png"), big(rows_of([staged(f) for f in fs], 6), 3))
    save_rgba(os.path.join(VIEWS, "door_staged.png"), big(rows_of([staged(f) for f in fs], 4), 3))
    save_rgba(os.path.join(VIEWS, "door_1x.png"), np.concatenate([staged(f) for f in fs], 1))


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
cells = {}
DOOR = "--door" in ARGV or not PARTIAL
DOOR_ONLY = "--door" in ARGV
if DOOR_ONLY:
    DIRS = [d for d in ALL_DIRS if d[0] == "s"]
STATS = {}
FR = [int(x) for x in arg("--frames").split(",")] if arg("--frames") else None
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths from view to view, so the origin row
    # is re-seated per view. Every clip of a view is seated like its still: planted feet never leave where the still has them.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW) > 0.34
    for anim in (["idle"] if QUICK or DOOR_ONLY else ANIMS) + (["door"] if DOOR and dname == "s" and not QUICK else []):
        n_ = 1 if QUICK or (DOOR_ONLY and anim == "idle") else DOOR_N if anim == "door" else FRAMES
        for f in FR if FR and anim != "idle" else range(n_):
            P = pose(anim, f, deg)
            if anim == "door":
                render_door(P, f)
            else:
                cells[(dname, anim, f)] = shade(cast(P), P)[0]
                STATS[(dname, anim, f)] = P["stat"]
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack and the door end, on the still: those frames ARE the idle's first frame.
raw_diff = {}
for dname, _ in DIRS:
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("door", DOOR_N - 1)):
        if (dname, anim, f) in cells and (dname, "idle", 0) in cells:
            raw_diff[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
    if (dname, "death", FRAMES - 2) in cells and (dname, "death", FRAMES - 1) in cells:          # settled: the last two frames of the death are one picture
        cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
for d_, _ in DIRS:
    ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
print(f"{TAG} pixels that differed from the still before they were made the still itself:", " ".join(f"{d} {a} {f}: {n};" for (d, a, f), n in raw_diff.items()))
worst = {}
FLOOR_OF = dict(attack=0, death=4, door=4, door_in=4)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if len(ys) == 0:
        continue
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim == "door_in":
        continue
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW + FLOOR_OF.get(anim, 0) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
if "--flicker" in ARGV:         # a piece that changes its light from one frame to the next by a third of a tone or more, or comes and goes
    for (d_, a_, f_), st_ in STATS.items():
        g_ = (f_ + 1) % FRAMES
        if a_ in ("idle", "walk") and (d_, a_, g_) in STATS:
            nxt = STATS[(d_, a_, g_)]
            for i_ in set(st_) | set(nxt):
                (n0, t0), (n1, t1) = st_.get(i_, (0, 0.0)), nxt.get(i_, (0, 0.0))
                if (min(n0, n1) > 40 and abs(t1 - t0) > 0.33) or (max(n0, n1) > 14 and min(n0, n1) < 3):
                    print(f"{TAG} light {d_} {a_} {f_}>{g_} {PARTS[i_]['name']}: {n0} px {t0:.2f} > {n1} px {t1:.2f}")

# -------------------------------------------------------------------- output --
have = lambda *k: k in cells
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


def cellimg(key, bg):
    return flat(to_rgba(cells[key]), bg)


def rows_of(tiles, n):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % n)
    return np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)


for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        got = [f for f in range(FRAMES) if have(dname, a, f)]
        if len(got) == FRAMES:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
        if len(got) > 1 or (got and a != "idle"):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), big(rows_of([cellimg((dname, a, f), BG_DARK) for f in got], 4), 3))
    if have(dname, "death", FRAMES - 1) and have(dname, "death", FRAMES - 2):
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
for a in ANIMS:            # every view of a clip at the size the game shows it: a row per direction
    if all(have(d, a, 7) for d in COMPASS):
        save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate([np.concatenate([cellimg((d, a, f), BG_DARK) for f in range(FRAMES)], 1) for d in COMPASS], 0))
if all(have(d, "idle", 0) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), big(rows_of([cellimg((d, "idle", 0), BG_DARK) for d in COMPASS], 4), 4))
    save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in COMPASS], 8) for bg in FLOORS], 0), 2))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in FLOORS], 0))
    if have("n", "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 4) for bg in (FLOORS[4], FLOORS[5])], 0), 2))
door_sheets()

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
