"""Eclipse Warden -- the boss of the Eclipse Spire: a giant archer of dusk with a bow of light.

Started as a copy of ../archers/archer.py (proved first to redraw the approved Mystic Archer: 56 of 56 files byte-identical).
The camera, the light from the upper left, the ray caster, the outline and the export steps are the family's; a boss needs a
160 px cell and hard plates, so the ray caster is the one the big golems use (../rune_golem, ../forge_golem), and the bow, the
way it is held, the draw and THE WALKING SHOT follow the archers' rules. Body, palette, cloth, poses, death and the entrance
strips are new. Nothing here writes outside this folder.

WHO HE IS
  A man in armour, stern: a long coat of indigo split up the front, ragged at the hem, a gold band down each side of the split
  from the neck to the hem; layered pauldrons; a closed round helm with ONE golden slit and a golden crescent on top, horns up;
  gauntlets and greaves of dark steel with gold edges; half a cloak, night blue with six gold stars, over the RIGHT shoulder;
  and in the LEFT hand a great recurve of solid light. Cell 160 px, foot anchor (80, 152).

HOW IT DOES NOT FLICKER
  A plate is shaded as it stands in the still until it has clearly turned away from that; the stars and the rivets are fixed
  stamps, and which of them a view shows is decided once, from the still; the slit in the helm is stamped from the still; the
  light in the bow travels in smooth steps.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle         he breathes, cloak and hem breathe with him, a glow travels from the grip to the tips of the bow.
  walk         long heavy strides, the bow low.
  attack       1 the bow comes up, an arrow of light on the string; 2 full draw, at the cheek; 3 THE RELEASE; 4, 5 held, the upper
               limb kicks forward; 6 coming down; 7 the still. The arrow lies on his facing line (x = 0) in every view.
  walk_attack  the attack from the hips up, pixel for pixel, lowered by the walk's bob, over the walk's legs.
  death        the bow goes out, he goes down on one knee, the slit dims, he falls forward, the cloak settles over him.
  kneel        (facing s only, 16 frames, out/enter/) he comes out of an arrow of light, kneeling, and stands up.
  arrow        (4 frames, 96 px cell, out/enter/) that arrow, stuck in the floor.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/spire_warden/eclipse_warden.py --
    [--quick | --dirs se,ne | --anims attack | --kneel | --arrow | --ss 3 | --height N | --no-gif | --margins]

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
UNIT = "eclipse_warden"
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = 160                           # a boss: a 160 px square cell, anchor (cell / 2, cell - 8)
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 122))   # px, outline to outline, standing, facing south
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
FLOORS = ("202040", "201030", "805030", "c08040", "404040")       # the floors of the spire
BG_DARK = FLOORS[0]

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
HALF = KEY + VIEW; HALF /= np.linalg.norm(HALF)                    # where polished metal throws the key back at the camera


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: colour #3730a3 (deep indigo), accent #fcd34d.
OUTLINE, JOINT = "0a0818", "120f2e"
PALE = "b4b8ff"                                                  # the pale edge along the lit side of everything
G0, G1, G2, G3, G4, G5 = "3a2410", "8a5a12", "c98f24", "fcd34d", "fff6d0", "ffffff"      # gold, and light
RAMPS = {  # six tones, dark to light
    "coat":   ("17144a", "262079", "3730a3", "5046c0", "6d63d8", PALE),
    "plate":  ("17144a", "262079", "3730a3", "5046c0", "6d63d8", PALE),
    "cloak":  ("0d1233", "17204f", "20306e", "2f468f", "4a63b3", PALE),
    "steel":  ("17162a", "2a2b42", "434660", "686d8c", "9aa1c0", "d8dcf4"),
    "dark":   (JOINT, "17162a", "17162a", "2a2b42", "2a2b42", "434660"),        # the legs under the coat, the sleeves
    "gold":   (G0, G1, G2, G3, G3, G4),
    "lining": (JOINT, "17144a", "17144a", "17204f", "262079", "262079"),
    "core":   (JOINT,) * 6,
    "slit":   (G3,) * 6,
    "light":  (G1, G2, G3, G4, G4, G5),
}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT = ci(OUTLINE), ci(JOINT)
C_G = [ci(c) for c in (G0, G1, G2, G3, G4, G5)]
REG_NAMES = list(RAMPS)
RI = {r: i for i, r in enumerate(REG_NAMES)}
REG_COL = np.array([[ci(c) for c in RAMPS[r]] for r in REG_NAMES])
REG_W = np.array([{"core": 0.8, "slit": 1.5, "light": 1.7, "gold": 1.3}.get(r, 1.0) for r in REG_NAMES])
TONES = np.array([0.12, 0.45, 0.70, 0.855, 0.985])     # N.L where one tone becomes the next (the sixth is for highlights)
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


def part(name, geo, m, reg="coat", bias=0.0, spec=0.0, caster=True, at=None, turn=None, blk=None, crease=34.0, seams=None, show=None,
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


# --- proportions
Z_HIP, Z_WAIST = 0.500, 0.590
NECK = np.array([0.000, -0.006, 0.950])
SHO_R, SHO_L = np.array([-0.212, 0.000, 0.882]), np.array([0.212, 0.000, 0.882])
UA, FA, FIST = 0.215, 0.188, 0.050        # upper arm, forearm to the wrist, wrist to the middle of the fist
HIP_R, HIP_L = np.array([-0.078, 0.000, Z_HIP]), np.array([0.078, 0.000, Z_HIP])
TH, SH = 0.222, 0.212
ANKLE = np.array([0.0, 0.020, 0.085])
FEET0 = ((0.108, -0.085, 0.0, 16.0, 0.0), (-0.122, 0.045, 0.0, -30.0, 0.0))          # left (+X), right: x, y, z, toe-out, pitch
C_H = 0.135                               # the helm's middle above the neck

# --- the trunk (B): a cuirass of lames under the coat's two gold bands
CHEST = [(0.575, 0.140, 0.106, 0, 0.0, 2.3), (0.640, 0.146, 0.112, 0, 0.0, 2.3), (0.740, 0.180, 0.134, 0, -0.004, 2.4), (0.830, 0.204, 0.146, 0, -0.006, 2.5),
         (0.895, 0.190, 0.134, 0, 0.0, 2.5), (0.935, 0.132, 0.108, 0, 0.0, 2.2), (0.950, 0.100, 0.090, 0, 0.0, 2.0)]


def band_x(z):
    """How far beside the middle a gold band runs at a height."""
    return 0.030 + (0.945 - z) * 0.100


def chest_paint(P):
    s = (np.abs(P[:, 0]) - band_x(P[:, 2])) / 0.0175
    return np.where((np.abs(s) < 1) & (P[:, 1] < 0) & (P[:, 2] < 0.93), 1, 0)


part("chest", tube(CHEST, 40, 3), "B", "coat", bias=0.0, spec=0, paint=chest_paint,
     seams=lambda P: np.digitize(P[:, 2] + 0.10 * np.minimum(np.abs(P[:, 0]), 0.2) * (P[:, 2] < 0.76), [0.652, 0.706, 0.760]))
part("belt", tube([(0.570, 0.146, 0.112, 0, 0, 2.3), (0.576, 0.156, 0.122, 0, 0, 2.3), (0.610, 0.158, 0.124, 0, 0, 2.3), (0.616, 0.150, 0.116, 0, 0, 2.3)], 36, 1), "P", "steel", bias=-0.10)
part("buckle", loft([ring(z, r, r, 0, 0, 2, 26) for z, r in ((-0.03, 0.050), (0.010, 0.052), (0.018, 0.046), (0.018, 0.033), (0.010, 0.032))], (True, False)), "P", "gold", at=(0.0, -0.118, 0.592), turn=rot("x", 90.0), caster=False, bias=0.05)
part("buckle_in", cyl(0.033, 0.033, -0.02, 0.012, 0, 20), "P", "core", at=(0.0, -0.118, 0.592), turn=rot("x", 90.0), caster=False, edge=False, blk="buckle")
part("gorget", tube([(0.905, 0.150, 0.122, 0, -0.002, 2.1), (0.930, 0.138, 0.118, 0, 0, 2.1), (0.955, 0.108, 0.102, 0, 0, 2.0), (0.985, 0.116, 0.112, 0, 0, 2.0)], 34, 2), "B", "steel", bias=0.0, caster=False)
part("gorgetrim", tube([(0.898, 0.151, 0.123, 0, -0.002, 2.1), (0.900, 0.158, 0.130, 0, -0.002, 2.1), (0.914, 0.155, 0.128, 0, -0.002, 2.1), (0.918, 0.146, 0.120, 0, 0, 2.1)], 34, 1), "B", "gold", caster=False, blk="gorget")
part("j_neck", superellipsoid(0.20, 0.20, 0.10, 1, 1, 16, 8, (0.0, 0.0, 0.965)), "B", "core", caster=False, edge=False)
# --- the hips (P) and the tassets: two lames a side, hung from the belt over the coat
part("pelvis", tube([(0.420, 0.110, 0.090, 0, 0, 2.2), (0.480, 0.135, 0.104, 0, 0, 2.3), (0.585, 0.138, 0.104, 0, 0, 2.3)], 28, 2), "P", "dark", caster=False)


def shell(a0, a1, rows, n=14):
    """Part of a cone round the body, between two angles, through rows (z, rx, ry): thin, closed."""
    out = [[(rx * math.sin(math.radians(a)), -ry * math.cos(math.radians(a)), z) for z, rx, ry in rows]
           + [((rx - 0.010) * math.sin(math.radians(a)), -(ry - 0.010) * math.cos(math.radians(a)), z) for z, rx, ry in reversed(rows)] for a in np.linspace(a0, a1, n)]
    return loft(out)


for _n, _s in (("r", -1), ("l", 1)):
    for _j, (_a0, _a1) in enumerate(((40, 84), (90, 140))):
        for _k, (_z1, _z0) in enumerate(((0.590, 0.505), (0.518, 0.425))):
            _r = lambda z: ((0.600 - z) * 0.40 + 0.166 - 0.004 * _k, (0.600 - z) * 0.38 + 0.134 - 0.004 * _k)
            part(f"tas{_j}{_k}_{_n}", shell(_s * _a0, _s * _a1, [(_z1,) + _r(_z1), (_z0,) + _r(_z0)]), "P", "plate", bias=0.04 - 0.03 * _k, caster=False)
            part(f"tasr{_j}{_k}_{_n}", shell(_s * _a0, _s * _a1, [(_z0 + 0.013,) + tuple(q + 0.005 for q in _r(_z0)), (_z0 - 0.004,) + tuple(q + 0.006 for q in _r(_z0))]), "P", "gold" if _k else "plate", caster=False, blk=f"tas{_j}{_k}_{_n}", edge=not _k)

# --- the helm (H; its origin is the neck): a round bowl, a gold brow, the slit, a bevor of dark steel, the crescent
_h = lambda rows: [(z + C_H, rx, ry, 0, cy, n) for z, rx, ry, cy, n in rows]
part("bowl", tube(_h([(0.006, 0.138, 0.146, 0, 2.0), (0.050, 0.137, 0.146, 0, 2.0), (0.096, 0.114, 0.122, 0.002, 2.0), (0.128, 0.078, 0.086, 0.004, 2.0), (0.142, 0.040, 0.045, 0.004, 2.0), (0.146, 0.004, 0.004, 0.004, 2.0)]), 40, 3),
     "H", "plate", bias=0.06, spec=7.0)
part("comb", sweep([(0, -0.150, C_H + 0.012), (0, -0.142, C_H + 0.060), (0, -0.108, C_H + 0.112), (0, -0.040, C_H + 0.146), (0, 0.040, C_H + 0.147), (0, 0.110, C_H + 0.108), (0, 0.146, C_H + 0.050), (0, 0.150, C_H + 0.0)], 0.015, 6, up=(1, 0, 0)),
     "H", "plate", bias=0.05, caster=False)
part("brow", tube(_h([(0.004, 0.139, 0.147, 0, 2.0), (0.006, 0.147, 0.156, 0, 2.0), (0.026, 0.146, 0.155, 0, 2.0), (0.030, 0.137, 0.145, 0, 2.0)]), 40, 1), "H", "steel", caster=False, bias=0.10)
part("slit", tube(_h([(-0.062, 0.130, 0.139, 0, 2.0), (0.012, 0.130, 0.139, 0, 2.0)]), 40, 1), "H", "slit", caster=False, edge=False)
part("bevor", tube(_h([(-0.150, 0.082, 0.098, -0.006, 1.9), (-0.128, 0.106, 0.122, -0.007, 1.9), (-0.090, 0.132, 0.149, -0.007, 1.9), (-0.064, 0.139, 0.153, -0.005, 1.9), (-0.058, 0.137, 0.150, -0.004, 1.9), (-0.057, 0.120, 0.130, 0, 1.9)]), 40, 1), "H", "steel", bias=0.0)
_cr = [(0.108 * math.cos(math.radians(a)), 0.0, C_H + 0.280 + 0.108 * math.sin(math.radians(a))) for a in np.linspace(152, 388, 31)]
part("crest", sweep(_cr, lambda t: 0.003 + 0.029 * math.sin(math.pi * t) ** 0.85, 10, up=(0, 1, 0)), "H", "gold", bias=0.05, caster=False)
part("crestfoot", lathe([(C_H + 0.130, 0.036), (C_H + 0.146, 0.034), (C_H + 0.160, 0.020)], 12), "H", "gold", caster=False)

# --- the pauldrons (SR / SL): three lames each, every one edged with gold
for _n, _s in (("r", -1), ("l", 1)):
    SM, _R = "S" + _n.upper(), rot("y", 34.0 * _s) @ S4(1.0, 0.95, 1.0)[:3, :3]
    for _k, _rows in enumerate(([(0.018, 0.108), (0.048, 0.100), (0.082, 0.074), (0.102, 0.040), (0.108, 0.003)],
                                [(-0.036, 0.130), (0.004, 0.122), (0.034, 0.104)], [(-0.098, 0.150), (-0.056, 0.144), (-0.018, 0.124)])):
        part(f"pau{_k}_{_n}", lathe(_rows, 30, 2.1, 2 if _k == 0 else 1), SM, "plate", at=(0.006 * _s, 0, 0), turn=_R, bias=0.05 - 0.02 * _k, spec=6.0 if _k == 0 else 0)
        _z, _r = _rows[0]
        part(f"paur{_k}_{_n}", loft([ring(z, r, r, 0, 0, 2.1, 30) for z, r in ((_z - 0.006, _r - 0.004), (_z - 0.005, _r + 0.007), (_z + 0.010, _r + 0.005), (_z + 0.013, _r - 0.004))], (False, False)), SM, "gold" if _k == 2 else "plate",
             at=(0.006 * _s, 0, 0), turn=_R, caster=False, blk=f"pau{_k}_{_n}", edge=_k < 2)
# --- the arms: a dark sleeve, an elbow cop, a flared gauntlet, a fist
    part(f"ua_{_n}", tube([(-0.215, 0.050, 0.050), (-0.100, 0.056, 0.056), (0.010, 0.056, 0.056)], 18, 2), f"ua_{_n}", "coat", bias=-0.08)
    part(f"cop_{_n}", superellipsoid(0.118, 0.124, 0.112, 0.9, 0.9, 16, 10, (0.0, 0.010, 0.0)), f"fa_{_n}", "steel", bias=0.04, caster=False)
    part(f"fa_{_n}", lathe([(-0.196, 0.040), (-0.182, 0.046), (-0.110, 0.055), (-0.055, 0.068), (-0.036, 0.074), (-0.030, 0.060)], 22), f"fa_{_n}", "steel", spec=8.0)
    part(f"farim_{_n}", lathe([(-0.052, 0.068), (-0.050, 0.077), (-0.036, 0.081), (-0.030, 0.074)], 22), f"fa_{_n}", "gold", caster=False, blk=f"fa_{_n}")
    part(f"wrist_{_n}", lathe([(-0.200, 0.043), (-0.198, 0.051), (-0.182, 0.051), (-0.180, 0.045)], 18), f"fa_{_n}", "gold", caster=False, blk=f"fa_{_n}")
    part(f"fist_{_n}", superellipsoid(0.094, 0.104, 0.092, 0.55, 0.55, 20, 12, (0.0, -0.004, -FA - FIST)), f"fa_{_n}", "steel", bias=0.03, caster=False)
    part(f"knuck_{_n}", slab((0.092, 0.040, 0.044), 0.012), f"fa_{_n}", "steel", at=(0.0, -0.046, -FA - FIST + 0.022), bias=0.10, caster=False)
# --- the legs: dark hose, knee cop, greave, sabaton
    part(f"th_{_n}", tube([(-0.222, 0.056, 0.058), (-0.100, 0.068, 0.070), (0.020, 0.070, 0.072)], 18, 2), f"th_{_n}", "dark", caster=False)
    part(f"cuisse_{_n}", tube([(-0.196, 0.062, 0.064, 0, -0.006), (-0.120, 0.072, 0.074, 0, -0.006), (-0.040, 0.074, 0.076, 0, -0.006)], 18, 1), f"th_{_n}", "steel", bias=-0.10, caster=False)
    part(f"knee_{_n}", superellipsoid(0.116, 0.110, 0.118, 0.8, 0.8, 16, 10, (0.0, -0.030, 0.0)), f"sh_{_n}", "steel", bias=0.05, caster=False)
    part(f"sh_{_n}", tube([(-0.205, 0.048, 0.052, 0, 0.0), (-0.150, 0.052, 0.058, 0, 0.004), (-0.080, 0.062, 0.070, 0, 0.008), (-0.030, 0.058, 0.062, 0, 0.004), (0.010, 0.050, 0.052, 0, 0)], 20, 2), f"sh_{_n}", "steel", spec=8.0)
    part(f"shrim_{_n}", tube([(-0.060, 0.062, 0.070, 0, 0.004), (-0.056, 0.070, 0.077, 0, 0.004), (-0.040, 0.069, 0.075, 0, 0.004), (-0.036, 0.060, 0.066, 0, 0.004)], 20, 1), f"sh_{_n}", "gold", caster=False, blk=f"sh_{_n}")
    part(f"foot_{_n}", tube([(0.000, 0.058, 0.112, 0, -0.040, 2.8), (0.012, 0.064, 0.120, 0, -0.040, 2.8), (0.040, 0.060, 0.108, 0, -0.030, 2.6), (0.075, 0.052, 0.070, 0, 0.006, 2.3), (0.110, 0.050, 0.054, 0, 0.018, 2.0)], 26, 2), f"foot_{_n}", "steel", bias=-0.02,
         seams=lambda P: np.where(P[:, 2] > 0.022, np.digitize(P[:, 1], [-0.100, -0.060]), 9))

# ---- THE COAT below the belt: a sheet round the hips, open at the front; a worn hem. Worked out anew in every pose.
CO_NU, CO_NV, CO_TOP, CO_HEM = 84, 15, 0.602, 0.112
CO_U = np.array([i / CO_NU for _ in range(CO_NV + 1) for i in range(CO_NU + 1)])
CO_V = np.array([j / CO_NV for j in range(CO_NV + 1) for _ in range(CO_NU + 1)])
CO_CUT = [(24, 10, 0.045), (52, 9, 0.030), (78, 12, 0.062), (112, 10, 0.034), (143, 12, 0.055), (176, 9, 0.036), (205, 12, 0.060), (238, 10, 0.030), (262, 9, 0.052), (296, 12, 0.036), (330, 10, 0.050)]
CO_D = 2.0 + CO_U * 356.0                                         # where the cloth is at the belt: the fold and the tear it belongs to


def ragged(d, cuts, wob=0.010):
    z = wob * np.sin(d * 0.23 + 1.3)
    for c, w, dep in cuts:
        z = np.maximum(z, dep * np.maximum(0.0, 1.0 - np.abs(d - c) / w))
    return z


CO_RAG = ragged(CO_D, CO_CUT)


def coat_sheet(flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, part_=0.0, legs=None, keep=True):
    """The skirt's points, in the hips' space. part_: degrees the two front edges are thrown aside; legs: what pushes it from
    inside; keep: it stays under the tassets."""
    v = CO_V
    op = 2.0 + 12.0 * v ** 1.2 + part_ * v ** 0.7
    d = op + CO_U * (360.0 - 2 * op)
    a = np.radians(d)
    k = 1.0 + flare * v ** 1.5
    rx = (0.143 + 0.122 * v ** 0.9) * k
    ry = (0.109 + 0.118 * v ** 0.9) * k
    f = 1.0 + 0.052 * v ** 0.8 * np.cos(8 * np.radians(CO_D) + 0.9) + 0.026 * v * np.cos(13 * np.radians(CO_D) + 2.1)
    z = CO_TOP - (CO_TOP - CO_HEM - CO_RAG) * v
    if flap:
        z = z + flap * v ** 2 * np.sin(2 * np.radians(CO_D) + ph)
        f = f + 0.9 * flap * v ** 1.5 * np.cos(3 * np.radians(CO_D) - ph)
    n = np.stack([np.sin(a), -np.cos(a)], 1)
    r = np.sqrt((rx * n[:, 0]) ** 2 + (ry * n[:, 1]) ** 2) * f
    if legs is not None:                 # the legs push it out from inside
        L, R = legs
        dz = (z[:, None] - L[None, :, 2]) / 0.085
        h = n @ L[:, :2].T + R[None, :] * np.sqrt(np.clip(1 - dz ** 2, 0, 1)) + 0.012
        h = np.where(np.abs(dz) < 1, h, 0.0).max(1).reshape(CO_NV + 1, CO_NU + 1)
        for j in range(1, CO_NV + 1):    # what stands out over a knee hangs down from there
            h[j] = np.maximum(h[j], h[j - 1] - 0.002)
        for j in range(CO_NV - 1, -1, -1):          # and it slopes out to it from above
            h[j] = np.maximum(h[j], h[j + 1] - 0.015)
        h0 = h.copy()
        for _ in range(6):
            h[:, 1:-1] = 0.25 * h[:, :-2] + 0.5 * h[:, 1:-1] + 0.25 * h[:, 2:]
        h = np.maximum(h, h0 - 0.004).reshape(-1)
        r1 = np.where(h > r - 0.02, np.maximum(r, h) + 0.25 * np.clip(0.02 - np.abs(h - r), 0, 0.02), r)
        if keep:
            d_ = np.minimum(d, 360.0 - d)
            lim = 1.0 / np.sqrt((n[:, 0] / ((0.600 - z) * 0.40 + 0.146)) ** 2 + (n[:, 1] / ((0.600 - z) * 0.38 + 0.114)) ** 2)
            r1 = np.where((z > 0.415) & (d_ > 34) & (d_ < 146), np.maximum(np.minimum(r1, lim), np.minimum(r, lim)), r1)
        r = r1
    return np.stack([r * n[:, 0] + sway[0] * v ** 1.5, r * n[:, 1] + sway[1] * v ** 1.5, z], 1)


def sheet_faces(nu, nv):
    return grid(lambda u, v: (0.0, 0.0, 0.0), nu, nv)[1]


_cr0 = coat_sheet().reshape(CO_NV + 1, CO_NU + 1, 3)
_cs = np.concatenate([np.zeros((CO_NV + 1, 1)), np.cumsum(np.linalg.norm(np.diff(_cr0, axis=1), axis=2), axis=1)], axis=1)
CO_ARC = np.minimum(_cs, _cs[:, -1:] - _cs).reshape(-1)            # how far from the nearer front edge a point of the cloth lies: the gold bands
part("coat", (coat_sheet().tolist(), sheet_faces(CO_NU, CO_NV)), "G", "coat", bias=0.02, caster=False, dyn=True, attr=CO_ARC)

# ---- THE CLOAK over the right shoulder: a sheet through five rows of points, from the neck to the calves, front edge first
CK_NU, CK_NV = 44, 18
CK_ROWS = [(0.00, [(-0.085, -0.108, 0.950), (-0.122, -0.040, 1.000), (-0.112, 0.060, 1.022), (-0.030, 0.112, 1.022), (0.064, 0.106, 0.990)]),
           (0.11, [(-0.225, -0.050, 1.004), (-0.262, 0.030, 1.000), (-0.212, 0.118, 0.965), (-0.055, 0.162, 0.935), (0.078, 0.152, 0.905)]),
           (0.24, [(-0.362, 0.020, 0.872), (-0.340, 0.108, 0.862), (-0.225, 0.174, 0.850), (-0.045, 0.190, 0.840), (0.072, 0.176, 0.815)]),
           (0.60, [(-0.388, 0.058, 0.560), (-0.358, 0.150, 0.550), (-0.220, 0.226, 0.545), (-0.060, 0.246, 0.545), (0.050, 0.232, 0.540)]),
           (1.00, [(-0.405, 0.078, 0.215), (-0.372, 0.196, 0.185), (-0.222, 0.290, 0.170), (-0.075, 0.315, 0.180), (0.020, 0.300, 0.235)])]
CK_CUT = [(0.06, 0.05, 0.050), (0.19, 0.05, 0.030), (0.33, 0.06, 0.070), (0.47, 0.05, 0.034), (0.61, 0.06, 0.060), (0.76, 0.05, 0.030), (0.90, 0.06, 0.058)]
CK_U = np.array([i / CK_NU for _ in range(CK_NV + 1) for i in range(CK_NU + 1)])
CK_V = np.array([j / CK_NV for j in range(CK_NV + 1) for _ in range(CK_NU + 1)])


def _cloak_rest():
    rows = [catmull(p, CK_NU // 4) for _, p in CK_ROWS]                                     # 45 points a row
    flat_ = [(v,) + tuple(c for p in r for c in p) for (v, _), r in zip(CK_ROWS, rows)]
    dense = np.array(catmull(flat_, 12))
    at = np.arange(CK_NV + 1) / CK_NV
    cols = [np.interp(at, dense[:, 0], dense[:, k]) for k in range(1, dense.shape[1])]
    return np.stack(cols, 1).reshape(CK_NV + 1, CK_NU + 1, 3).reshape(-1, 3)


CK_BASE = _cloak_rest()
_t = np.gradient(CK_BASE.reshape(CK_NV + 1, CK_NU + 1, 3), axis=1).reshape(-1, 3)
CK_OUT = unitv_rows(np.stack([-_t[:, 1], _t[:, 0], np.zeros(len(_t))], 1))                  # outwards, level
CK_OUT *= np.sign((CK_OUT * (CK_BASE - (0.0, -0.02, 0.0))).sum(1))[:, None]
CK_RAG = np.zeros(len(CK_U))
for _c, _w, _d in CK_CUT:
    CK_RAG = np.maximum(CK_RAG, _d * np.maximum(0.0, 1.0 - np.abs(CK_U - _c) / _w))


def cloak_sheet(sway=(0.0, 0.0), flap=0.0, ph=0.0, out=0.0, flat_=0.0):
    v = CK_V
    P = CK_BASE.copy()
    f = 0.024 * np.clip(v - 0.10, 0, 1) ** 0.8 * np.cos(2 * math.pi * 3.6 * CK_U + 0.5) + 0.010 * v * np.cos(2 * math.pi * 6.4 * CK_U + 2.0)
    if flap:
        f = f + flap * v ** 1.4 * np.cos(2 * math.pi * 2.0 * CK_U - ph)
        P[:, 2] += flap * 0.8 * v ** 2 * np.sin(2 * math.pi * 1.5 * CK_U + ph)
    P += CK_OUT * (f + out * v ** 1.3)[:, None]
    P[:, 2] += CK_RAG * v ** 6 + (1 - v) * 0.0
    P[:, 0] += sway[0] * v ** 1.5
    P[:, 1] += sway[1] * v ** 1.5
    if flat_:                            # it lies on his back: down over it, and off its sides on to the ground
        w = flat_ * np.clip(v / 0.2, 0, 1)
        P[:, 0] += w * (0.17 * CK_U * v ** 0.5 + 0.020 * np.sin(8.5 * v + 5.0 * CK_U + 0.6) + 0.009 * np.sin(19.0 * v + 1.0))
        lay = 0.158 - 0.055 * v + 0.75 * f + 0.010 * np.sin(11.0 * v + 9.0 * CK_U) - 1.05 * np.clip(np.abs(P[:, 0]) - 0.17, 0, 1)
        lay = np.where(np.abs(P[:, 0]) < 0.25, np.maximum(lay, 0.182 - 0.6 * np.clip(v - 0.74, 0, 1)), lay)          # never into his back
        P[:, 1] = P[:, 1] * (1 - w) + lay * w
    return P


part("cloak", (cloak_sheet().tolist(), sheet_faces(CK_NU, CK_NV)), "G", "cloak", bias=0.03, caster=False, dyn=True, attr=CK_U)
part("clasp", loft([ring(z, r, r, 0, 0, 2, 20) for z, r in ((-0.02, 0.034), (0.008, 0.034), (0.016, 0.026), (0.018, 0.002))]), "B", "gold", at=(-0.098, -0.128, 0.930), turn=rot("z", -34.0) @ rot("x", 78.0), caster=False, bias=0.06)

# ---- THE BOW (its own space: origin = the grip, +Z up the stave, the belly towards -Y, the string towards +Y; it lies in its YZ
# plane). Drawn, the limbs bend back and the tips come together.
BOW_L = 0.450                                  # half its length
BOW_NS, BOW_SEG = 26, 12
BOW_T = np.array([-1.0 + i / BOW_NS for i in range(2 * BOW_NS + 1)])
BOW_PROF = np.array([(0.0, 0.0), (0.10, -0.006), (0.24, 0.022), (0.50, 0.092), (0.72, 0.134), (0.84, 0.132), (0.93, 0.094), (1.0, 0.036)])
BOW_WIDE = np.array([(0.0, 0.020), (0.09, 0.021), (0.15, 0.037), (0.30, 0.036), (0.60, 0.031), (0.84, 0.023), (0.94, 0.015), (1.0, 0.004)])
NOCK_T = 0.86                                  # where the string is tied on


def bow_axis(draw=0.0):
    t = np.abs(BOW_T)
    pr = np.array(catmull([tuple(p) for p in BOW_PROF], 6))
    back = np.interp(t, pr[:, 0], pr[:, 1]) + draw * 0.085 * np.clip((t - 0.12) / 0.88, 0.0, 1.0) ** 1.6
    return np.stack([np.zeros(len(t)), back, np.sign(BOW_T) * BOW_L * t * (1.0 - draw * 0.080 * t)], 1)


def bow_points(draw=0.0):
    ax = bow_axis(draw)
    out, n = [], len(ax)
    for i in range(n):
        tg = unitv(ax[min(i + 1, n - 1)] - ax[max(i - 1, 0)])
        nb = np.array([0.0, tg[2], -tg[1]])                 # in the bow's plane, across the stave
        r = float(np.interp(abs(BOW_T[i]), BOW_WIDE[:, 0], BOW_WIDE[:, 1]))
        for k in range(BOW_SEG):
            a = 2 * math.pi * k / BOW_SEG
            out.append(ax[i] + np.array([1.0, 0, 0]) * (max(r * 0.62, 0.003) * math.cos(a)) + nb * (r * math.sin(a)))
    return np.array(out + [ax[0], ax[-1]])


def bow_faces():
    n, F = 2 * BOW_NS + 1, []
    for j in range(n - 1):
        for i in range(BOW_SEG):
            a, b = j * BOW_SEG + i, j * BOW_SEG + (i + 1) % BOW_SEG
            F.append((a, b, b + BOW_SEG, a + BOW_SEG))
    c0, c1 = n * BOW_SEG, n * BOW_SEG + 1
    for i in range(BOW_SEG):
        F += [(c0, (i + 1) % BOW_SEG, i), (c1, (n - 1) * BOW_SEG + i, (n - 1) * BOW_SEG + (i + 1) % BOW_SEG)]
    return F


def bow_ends(draw=0.0):
    """-> the two points the string is tied to (upper, lower), bow space."""
    ax = bow_axis(draw)
    k = int(round(NOCK_T * BOW_NS))
    return ax[BOW_NS + k], ax[BOW_NS - k]


BRACE = float(bow_ends()[0][1])                # the string's distance from the grip at rest
part("bow", (bow_points().tolist(), bow_faces()), "bow", "light", caster=False, dyn=True, edge=False, attr=np.concatenate([np.repeat(np.abs(BOW_T), BOW_SEG), [1.0, 1.0]]))
part("grip", loft([ring(z, r * 0.8, r, 0, 0, 2, 12) for z, r in ((-0.050, 0.020), (-0.046, 0.027), (-0.038, 0.027), (-0.034, 0.022), (0.034, 0.022), (0.038, 0.027), (0.046, 0.027), (0.050, 0.020))]), "bow", "steel", caster=False, blk="bow", at=(0, 0.002, 0))
# the arrow of light: along -Y from its nock
ARROW_LEN = 0.520
part("arrow", merge(moved(cyl(0.0125, 0.0125, 0.0, ARROW_LEN - 0.06, 0, 8), 0, 0, 0, rot("x", 90.0)),
                    moved(lathe([(ARROW_LEN - 0.080, 0.012), (ARROW_LEN - 0.072, 0.034), (ARROW_LEN - 0.040, 0.020), (ARROW_LEN, 0.002)], 8), 0, 0, 0, rot("x", 90.0)),
                    moved(slab((0.066, 0.010, 0.090), 0.004, top=(0.35, 1.0)), 0, -0.060, 0, rot("x", 90.0)),
                    moved(slab((0.010, 0.066, 0.090), 0.004, top=(1.0, 0.35)), 0, -0.060, 0, rot("x", 90.0))), "arrow", "light", show="arrow", caster=False, edge=False)

# --------------------------------------------- everything in one index space --
for _p in PARTS:                          # the helm a little smaller than it was drawn
    if _p["m"] == "H":
        _p["V"] = _p["V"] * (0.93, 0.93, 0.96)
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
P_REG = np.array([p["reg"] for p in PARTS])
P_BIAS = np.array([p["bias"] - (0.04 if p["reg"] == RI["steel"] else 0.0) for p in PARTS])
P_SPEC = np.array([math.cos(math.radians(p["spec"])) if p["spec"] > 0 else 2.0 for p in PARTS])
P_CAST = np.array([p["caster"] for p in PARTS])
P_EDGE = np.array([p["edge"] for p in PARTS])
P_DYN = np.array([p["dyn"] for p in PARTS])
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
P_COAT, P_CLOAK, P_BOW, P_SLIT, P_BEVOR = PN["coat"], PN["cloak"], PN["bow"], PN["slit"], PN["bevor"]
P_CLOTH = np.array([p["name"] in ("coat", "cloak") for p in PARTS])
P_WEAPON = np.array([p["name"] in ("bow", "arrow", "grip") for p in PARTS])

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 93.0, 146.0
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


def tilt(U, F, deg):
    """The bow rocked in its own plane: + tips the upper limb towards the belly's side (forward)."""
    a = math.radians(deg)
    return U * math.cos(a) + F * math.sin(a), F * math.cos(a) - U * math.sin(a)


def slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    return a if w < 1e-6 else (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


HUNCH = 2.0                                    # degrees the trunk leans forward at rest
REST_YAW, HIP_TWIST = -12.0, 0.22              # the shoulders' turn at rest (- = the bow shoulder leads); the hips' share of any turn


def trunk(C):
    """-> pelvis, trunk and head matrices of a set of channels (model space)."""
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    B = T((0, 0, px_up(C["up"]))) @ B
    H = T((0, 0, px_up(C["h_up"]))) @ B @ T(NECK) @ R4(ypr(C["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"]))
    return Pm, B, H


# ---- THE HOLD, set once, in body space, and seen by eight cameras (model space as he stands; turned into the trunk's space here):
# the bow upright beside him on his left, out in front of the hip, its foot a hand above the ground; the right fist at his side.
_z0 = dict(b=(0, 0, 0), p_yaw=REST_YAW * HIP_TWIST, p_pitch=0, p_roll=0, yaw=REST_YAW * (1 - HIP_TWIST), pitch=0, roll=0, up=0, h_up=0, h_yaw=0, h_pitch=0, h_roll=0)
_Bi = np.linalg.inv(trunk(_z0)[1])
# Its belly faces the way HE faces, a little out: from straight in front or behind the bow is edge-on, one slim upright line, and from
# the side it shows its whole curve (turned out to his left, as it first was, it lay flat to the viewer from the front, like a 3).
HOLD_F = (0.20, -0.98, 0.0)
HOLD_G, HOLD_U, HOLD_R = np.array([0.345, -0.250, 0.560]), (0.05, -0.10, 0.99), np.array([-0.325, -0.065, 0.488])
LOW_G, LOW_U, LOW_F = np.array([0.345, -0.235, 0.515]), (0.06, -0.24, 0.96), HOLD_F      # the walk: carried low, tipped forward


def carried(g, u, f):
    U, F = orth(_Bi[:3, :3] @ unitv(u), _Bi[:3, :3] @ unitv(f))
    return dict(G=xform(_Bi, g), U=U, F=F)


CARRY, LOW = carried(HOLD_G, HOLD_U, HOLD_F), carried(LOW_G, LOW_U, LOW_F)
CARRY_R = xform(_Bi, HOLD_R)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=REST_YAW * HIP_TWIST, p_pitch=0.0, p_roll=0.0,      # the hips (and all above them)
        yaw=REST_YAW * (1 - HIP_TWIST), pitch=0.0, roll=0.0, up=0, h_up=0, sho=0,      # the trunk, about the waist; up, h_up, sho: whole px
        h_yaw=-REST_YAW, h_pitch=0.0, h_roll=0.0,
        L={k: v.copy() for k, v in CARRY.items()}, R=CARRY_R.copy(),                 # the bow in the left hand, the right fist: in the trunk's space,
        L_w=None, R_w=None,                                                          # or (_w) on the ground's: (grip, up, belly), point
        bow_w=None,                                                                  # a bow that has left the hand: (grip, up, belly) on the ground's
        draw=0.0, nock=False, pole_r=None, pole_l=None, feet=FEET0, knee_r=None, knee_l=None,
        flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, part_=0.0,                     # the coat
        ck_sway=(0.0, 0.0), ck_flap=0.0, ck_out=0.0, lie=0.0,                         # the cloak; lie: he is down (0 .. 1)
        bow=2, pulse=-1.0, eyes=2, string=True, settle=0.0, floor=0, ground=0, blaze=None, turn=0.0)


# ---- the walk: the left foot is put down in front on frame 0, the right on 4; the weight comes down on to it a frame later.
DUTY, STRIDE, STEP_UP = 0.625, 0.320, 0.080
WALK_Y0 = FEET0[0][1] + STRIDE / 2 - 0.015
W_BOB = [0, -2, -1, 1, 0, -2, -1, 1]                 # px


def foot_path(p, x, toe, stride, y0, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and carried back at a constant speed
    (no sliding); its heel comes up at the end of that; then it swings through."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - stride / 2 + stride * p / DUTY, 0.0, toe, max(0.0, p / DUTY - 0.72) * 80.0 * min(1.0, stride / STRIDE))
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + stride / 2 - stride * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, (22.0 * (1 - t) ** 1.5 - 10.0 * math.sin(math.pi * t) * t) * min(1.0, stride / STRIDE))


# ---- the attack, as the archers': the aim is written in model space, the grip and the arrow in the plane x = 0.
AIM_G, (AIM_U, AIM_F) = np.array([0.0, -0.565, 0.885]), orth((-0.30, 0.0, 0.954), (0.0, -1.0, 0.0))
ARROW_UP, DRAW_LEN = 0.030, 0.385                    # the arrow lies on the bow hand; grip -> the string hand at full draw
#      the hips' height (px), lean back, pitch, twist, roll, the head's pitch
ATK_BODY = {1: (0, 0.004, -1.0, -38.0, 1.5, -2.0), 2: (-1, 0.012, -3.0, -54.0, 3.0, -4.0), 3: (0, 0.010, -2.5, -56.0, 3.0, -2.0),
            4: (0, 0.008, -2.0, -55.0, 2.5, -1.0), 5: (0, 0.004, -1.0, -48.0, 1.5, 0.0), 6: (0, 0.000, 0.0, -28.0, 0.5, 0.0)}
#      how far from the hold to the aim, the draw 0..1, degrees the upper limb rocks forward, px the hand kicks up
ATK_BOW = {1: (0.80, 0.42, 0.0, 0), 2: (1.0, 1.0, 0.0, 0), 3: (1.0, 0.0, 9.0, 2), 4: (1.0, 0.0, 17.0, 1), 5: (0.94, 0.0, 13.0, 0), 6: (0.46, 0.0, 5.0, 0)}
ATK_HAND = {1: ("nock", 0), 2: ("nock", 0), 3: ("back", (-0.085, 0.080, 0.000)), 4: ("back", (-0.120, 0.095, -0.020)), 5: ("carry", 0.30), 6: ("carry", 0.72)}
#      the coat's flare and the cloak's sway back, what it stands off
ATK_CLOTH = {1: (0.01, 0.000, 0.000), 2: (0.02, 0.012, 0.005), 3: (0.05, -0.020, 0.020), 4: (0.04, -0.008, 0.026), 5: (0.02, 0.006, 0.012), 6: (0.01, 0.004, 0.004)}
POLE_DRAW = np.array([-0.70, 0.60, 0.10])            # the string arm's elbow at the draw: high, behind the arrow (model space)

# ---- THE WALKING SHOT: see ../archers/archer.py. From the hips up it is the attack, frame for frame; the ground is raised by the
# walk's bob while a frame is cast and the finished picture is moved down by it, so the upper body is the attack's own pixels.
WA_STRIDE, WA_LIFT = 0.130, 0.055
WA_Y = 0.5 * (FEET0[0][1] + FEET0[1][1])
WA_BOB = [0, -1, -1, 0, 0, -1, -1, 0]


# ---- on one knee: the RIGHT one; the left foot planted in front
KNEE = dict(b=(0.0, 0.085, -0.262), feet=((0.112, -0.165, 0.0, 12.0, 0.0), (-0.112, 0.262, 0.0, -8.0, 56.0)), knee_r=(0.05, -1.0, -0.55), knee_l=(0.12, -0.6, 1.0))
KNEEL_BOW = (np.array([0.352, -0.215, 0.462]), np.array([0.03, 0.02, 1.0]), np.array(HOLD_F))
KNEEL_FIST = np.array([-0.205, -0.225, 0.056])


def kneel_pose(C, pitch=40.0, roll=-13.0, head=-12.0, rise=0.0):
    C.update({k: v for k, v in KNEE.items()})
    C.update(p_yaw=-4.0, yaw=-6.0, h_yaw=8.0, p_pitch=8.0, pitch=pitch - 8.0, roll=roll, h_pitch=head, R_w=KNEEL_FIST.copy(), L_w=KNEEL_BOW,
             pole_r=(-1.0, 0.35, 0.25), pole_l=(1.0, 0.45, -0.15), part_=16.0, ck_out=0.02)
    return C


def mix(A, B_, t):
    """Two sets of channels -> between them (numbers only; the rest is B's)."""
    out = dict(B_)
    for k in ("b", "p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "flare", "sway", "part_", "ck_sway", "ck_out"):
        v = lerp(A[k], B_[k], t)
        out[k] = float(v) if v.ndim == 0 else tuple(v.tolist())
    return out


# ---- how he lies: he turns as he falls and comes to rest across the picture, never along the line of sight
LIE = {0: -52.0, 45: 62.0, 90: 78.0, 135: 114.0, 180: 128.0, 225: 246.0, 270: 282.0, 315: 298.0}
LAY = (0.10, 0.355, 0.10)            # the bow on the ground: along the body from its middle, beside it on the camera's side, its skew


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % (KNEEL_N if anim == "kneel" else FRAMES)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(anim=anim, f=f, ph=ph)
    if anim == "idle":
        up = [0, 0, 1, 1, 2, 2, 1, 0][f]
        C.update(up=up, h_up=[0, 0, 0, 1, 2, 2, 1, 1][f] - up, sho=[0, 0, 0, 1, 1, 1, 0, 0][f], flap=0.006, ck_flap=0.007,
                 sway=(0.005 * s, 0.003 * math.sin(ph - 1.2)), ck_sway=(0.007 * math.sin(ph - 0.8), 0.006 * math.sin(ph - 1.6)), ck_out=0.006 * (1 - c),
                 pulse=-0.05 + 1.35 * f / 8.0)
        C["R"] = CARRY_R + (0, 0, px_up([0, 0, 0, 0, 1, 1, 1, 0][f] - up))
        C["L"]["G"] = CARRY["G"] + (0, 0, px_up([0, 0, 0, 0, 1, 1, 1, 0][f] - up))
        if f == 0:                       # the still: everything at rest
            C.update(sway=(0.0, 0.0), ck_sway=(0.0, 0.0), ck_out=0.0)
    elif anim == "walk":
        bob, lag = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        feet = (foot_path(f / FRAMES, FEET0[0][0] - 0.012, 8.0, STRIDE, WALK_Y0, STEP_UP), foot_path(f / FRAMES + 0.5, FEET0[1][0] + 0.022, -12.0, STRIDE, WALK_Y0, STEP_UP))
        C.update(b=(0.016 * math.sin(ph + 0.5), 0.0, px_up(bob)), p_yaw=-6.0 * c - 2.0, p_roll=-1.6 * math.sin(ph + 0.5), yaw=9.0 * c - 5.0, pitch=4.0 + 1.0 * math.cos(2 * ph),
                 roll=2.6 * math.sin(ph + 0.5), h_yaw=-3.0 * c + 7.0, h_pitch=-3.0, h_up=lag - bob, h_roll=-1.0 * math.sin(ph + 0.5), feet=feet,
                 sway=(-0.014 * math.sin(ph - 0.7), 0.030 + 0.012 * math.cos(2 * ph - 0.6)), flare=0.02, flap=0.013, part_=5.0,
                 ck_sway=(-0.016 * math.sin(ph - 0.9), 0.060 + 0.016 * math.cos(2 * ph - 0.9)), ck_flap=0.016, ck_out=0.014 + 0.022 * max(0.0, -c))
        C["R"] = CARRY_R + (0.014, -(0.095 if c > 0 else 0.045) * c - 0.014, 0.022 * abs(c) + 0.008 + px_up(min(lag - bob, 1)))
        C["L"] = {k: v.copy() for k, v in LOW.items()}
        # the hand stays out in front while that shoulder swings back, or from his right only the bow's tip shows past the helm
        C["L"]["G"] = LOW["G"] + (0.0, 0.034 * c if c < 0 else -0.040 * c, px_up(min(lag - bob, 1)))
        C["L"]["U"], C["L"]["F"] = tilt(LOW["U"], LOW["F"], 3.0 * math.sin(ph + 0.4))
    elif anim in ("attack", "walk_attack"):
        if f in (0, FRAMES - 1):
            C2 = channels("idle", 0, view_deg)
            C2.update(anim=anim, f=f)
            C = C2
        else:
            bz, back, pitch, tw, roll, hp = ATK_BODY[f]
            C.update(b=(0.0, back, px_up(bz)), p_yaw=HIP_TWIST * tw, yaw=(1.0 - HIP_TWIST) * tw, pitch=pitch, roll=roll, h_yaw=-tw, h_pitch=hp)
            Bm = trunk(C)[1]
            Bi = np.linalg.inv(Bm)
            k_, draw, rock, kick = ATK_BOW[f]
            Gm = lerp(xform(Bm, CARRY["G"]), AIM_G, ease(k_)) + (0.0, 0.0, px_up(kick))
            Um, Fm = orth(slerp(Bm[:3, :3] @ CARRY["U"], AIM_U, ease(k_)), slerp(Bm[:3, :3] @ CARRY["F"], AIM_F, ease(k_)))
            Um, Fm = tilt(Um, Fm, rock)
            C["L"] = dict(G=xform(Bi, Gm), U=Bi[:3, :3] @ Um, F=Bi[:3, :3] @ Fm)
            how, val = ATK_HAND[f]
            anchor = AIM_G - AIM_F * DRAW_LEN + AIM_U * ARROW_UP
            if how == "nock":
                C.update(nock=True, draw=draw, pole_r=POLE_DRAW)
            elif how == "back":
                C["R"] = xform(Bi, anchor + np.array(val))
                C.update(pole_r=POLE_DRAW)
            else:
                C["R"] = lerp(xform(Bi, anchor + np.array(ATK_HAND[4][1])), CARRY_R, ease(val))
            fl, sy, ou = ATK_CLOTH[f]
            C.update(flare=fl, sway=(0.0, 0.5 * sy), ck_sway=(0.0, sy), ck_out=ou, eyes=3 if f in (2, 3) else 2, bow=3 if f in (2, 3) else 2)
        if anim == "walk_attack":
            up = max(WA_BOB) - WA_BOB[f]
            wf = lambda p, F0: (lambda q: (q[0], q[1], q[2] + px_up(up), q[3], q[4]))(foot_path(p, F0[0], F0[3], WA_STRIDE, WA_Y, WA_LIFT))
            C.update(ground=up, feet=(wf(f / FRAMES, FEET0[0]), wf(f / FRAMES + 0.5, FEET0[1])), ph=ph, flap=0.010, part_=4.0,
                     sway=(C["sway"][0] - 0.010 * math.sin(ph - 0.7), C["sway"][1] + 0.008 + 0.006 * math.cos(2 * ph - 0.6)))
    elif anim == "death":
        if f == 0:
            C2 = channels("idle", 0, view_deg)
            C2.update(anim="death", f=0)
            return C2
        death(C, min(f, 6))
    elif anim == "kneel":
        kneel(C, f, view_deg)
    return C


def death(C, i):
    down = dict(b=(0.0, 0.130, -(Z_HIP - 0.112)), p_yaw=0.0, yaw=0.0, p_pitch=84.0, p_roll=4.0, pitch=4.0, roll=2.0, h_yaw=26.0, h_pitch=-14.0, h_roll=0.0,
                feet=((0.150, 0.590, 0.045, 24.0, 80.0), (-0.120, 0.540, 0.045, -20.0, 80.0)), knee_r=(-0.4, -0.2, -1.0), knee_l=(0.4, -0.2, -1.0),
                R_w=np.array([-0.330, -0.470, 0.050]), L_w=None, pole_r=(-1.0, 0.3, 0.2), pole_l=(1.0, 0.2, 0.3), part_=4.0)
    if i == 1:            # struck: his head goes back, the light in the bow sinks
        C.update(b=(0.0, 0.018, px_up(-1)), pitch=-9.0, roll=3.0, h_pitch=-10.0, bow=1, eyes=2, ck_sway=(0.0, -0.030), sway=(0.0, -0.016), flare=0.03)
        C["R"] = CARRY_R + (-0.020, -0.060, 0.060)
    elif i == 2:          # the bow is out, his knees go
        K_ = kneel_pose(base_pose(), 30.0, -4.0, 4.0)
        M_ = mix(C, K_, 0.45)
        C.update({k: M_[k] for k in ("b", "p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "part_")})
        C.update(feet=((0.112, -0.120, 0.0, 14.0, 0.0), (-0.122, 0.130, 0.0, -20.0, 26.0)), bow=0, eyes=2, L_w=(np.array([0.350, -0.235, 0.480]), np.array([0.04, -0.05, 1.0]), np.array(HOLD_F)), string=False, settle=0.5)
        C["R"] = CARRY_R + (-0.010, -0.080, 0.020)
    elif i == 3:          # on one knee, held up by the bow
        kneel_pose(C, 44.0, -7.0, 10.0)
        C.update(bow=0, eyes=1, string=False, settle=0.85)
    elif i == 4:          # he goes over
        kneel_pose(C, 78.0, -4.0, -6.0)
        C.update(b=(0.0, 0.080, -0.300), bow=0, eyes=1, string=False, R_w=np.array([-0.290, -0.420, 0.052]), L_w=None, L=None, lie=0.35, ck_out=0.05)
        C["feet"] = ((0.125, 0.060, 0.0, 14.0, 40.0), (-0.112, 0.330, 0.02, -8.0, 66.0))
        C["knee_l"] = (0.2, -1.0, 0.1)
    else:
        C.update(down)
        C.update(bow=0, eyes=0, string=False, lie=1.0, ck_flap=0.0, ck_out=0.03 if i == 5 else 0.0)
        if i == 5:        # the cloak is still in the air
            C.update(b=(0.0, 0.130, -(Z_HIP - 0.125)), lie=0.82, h_pitch=-6.0)
    if i >= 4:
        t = {4: 0.55, 5: 1.0, 6: 1.0}[i]
        C["bow_w"] = t
        C["turn"] = {4: 0.55, 5: 1.0, 6: 1.0}[i]
        C["floor"] = 4


KNEEL_N = 16


def kneel(C, f, view_deg):
    """The entrance, facing s: a blaze that kneels, then the man, who stands up and lifts the bow."""
    still = channels("idle", 0, view_deg)
    if f <= 6:
        kneel_pose(C, 40.0, -13.0, [-12, -12, -12, -12, -12, -14, -36][f])
        C.update(eyes=[0, 0, 0, 0, 0, 2, 2][f], blaze=[-1.0, 0.33, 0.58][f] if f < 3 else None, bow=3 if f < 3 else 2, ck_out=[0.05, 0.06, 0.07, 0.07, 0.02, 0.02, 0.02][f],
                 ck_flap=[0, 0, 0, 0.02, 0, 0, 0][f])
    elif f in (7, 8, 9):
        K_ = kneel_pose(base_pose(), 40.0, -13.0, -36.0)
        t = {7: 0.22, 8: 0.52, 9: 0.84}[f]
        M_ = mix(K_, still, t)
        C.update({k: M_[k] for k in ("b", "p_yaw", "p_pitch", "p_roll", "yaw", "pitch", "roll", "h_yaw", "h_pitch", "h_roll", "part_", "ck_out")})
        C["pitch"] += {7: 2.0, 8: 6.0, 9: 9.0}[f]
        C["h_pitch"] += {7: 0.0, 8: -2.0, 9: -4.0}[f]
        lg = lambda a, b_, k: tuple(lerp(a, b_, k).tolist())
        C["feet"] = (lg(KNEE["feet"][0], FEET0[0], t), lg(KNEE["feet"][1], FEET0[1], {7: 0.25, 8: 0.62, 9: 1.0}[f]))
        C["knee_r"] = {7: (-0.05, -1.0, -0.20), 8: (-0.15, -1.0, 0.0), 9: None}[f]
        C["knee_l"] = {7: (0.15, -0.8, 0.8), 8: None, 9: None}[f]
        C["R_w"] = {7: np.array([-0.250, -0.215, 0.300]), 8: np.array([-0.320, -0.140, 0.400]), 9: None}[f]
        C["L_w"] = (lerp(KNEEL_BOW[0], HOLD_G, t * t), unitv(lerp(KNEEL_BOW[1], HOLD_U, t)), KNEEL_BOW[2]) if f < 9 else None
        C["pole_l"] = (1.0, 0.45, -0.15) if f < 9 else None
    elif f == 10:         # drawn up to his full height, taller than the still
        C.update(up=3, sho=1, pitch=-5.0, h_pitch=-6.0, b=(0.0, 0.0, px_up(1)), sway=(0.012, 0.010), flare=0.05, ck_sway=(0.030, 0.020), ck_out=0.04, ck_flap=0.014)
        C["R"] = CARRY_R + (-0.020, 0.010, 0.030)
    elif f in (11, 12):   # the bow straight up over his head, blazing
        C.update(up=2, sho=2, pitch=-4.0, roll=-2.0, h_pitch=[-10.0, -13.0][f - 11], h_yaw=4.0, bow=3 if f == 11 else 4, eyes=3, flare=0.03, ck_out=0.02 + 0.012 * (f - 11), ck_sway=(0.01, 0.0),
                 L_w=(np.array([0.232, -0.055, 1.284 + 0.010 * (f - 11)]), np.array([-0.10, -0.02, 1.0]), np.array(HOLD_F)), pole_l=(1.0, 0.2, 0.1))
        C["R"] = CARRY_R + (-0.030, 0.000, 0.020)
    elif f == 13:         # he lowers it
        C.update(up=1, sho=1, pitch=-2.0, h_pitch=-6.0, bow=3, L_w=(np.array([0.365, -0.265, 0.900]), np.array([0.10, -0.06, 1.0]), np.array(HOLD_F)), pole_l=(1.0, 0.4, -0.3), ck_out=0.014)
    elif f == 14:
        C.update(pitch=-1.0, h_pitch=-2.0, L_w=(np.array([0.352, -0.255, 0.620]), np.array([0.07, -0.09, 1.0]), np.array(HOLD_F)), ck_out=0.004)
    else:
        C.update(still)
        C.update(anim="kneel", f=f)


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


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, what is lit and shown in one frame."""
    C = channels(anim, f, view_deg)
    yaw_now = view_deg + ((LIE[view_deg] - view_deg + 180) % 360 - 180) * C["turn"]
    ROOT = R4(rot("z", yaw_now))
    Pm, B, H = trunk(C)
    Bs = T((0, 0, px_up(C["sho"]))) @ B
    M = {"P": Pm, "B": B, "H": H, "G": np.eye(4)}
    lie = C["lie"]
    floor = C["floor"] - C["ground"]
    # ---- the bow in his left hand
    sho = {"r": xform(Bs, SHO_R), "l": xform(Bs, SHO_L)}
    if C["bow_w"] is None:
        if C["L_w"] is not None:
            G, (U, F) = np.array(C["L_w"][0], dtype=float), orth(C["L_w"][1], C["L_w"][2])
        else:
            G, (U, F) = xform(B, C["L"]["G"]), orth(B[:3, :3] @ C["L"]["U"], B[:3, :3] @ C["L"]["F"])
        d = G - sho["l"]
        if np.linalg.norm(d) > LMAX:                 # the bow comes to the hand
            if (anim, f, "l") not in NOTED and AY > -1e4:
                NOTED.add((anim, f, "l"))
                print(f"{TAG} note: {anim} {f}: the bow was pulled in {np.linalg.norm(d) - LMAX:.3f} to reach")
            G = sho["l"] + d / np.linalg.norm(d) * LMAX
        hand_l = G
    else:                                            # it has left the hand: from where he knelt to the ground beside him
        t = C["bow_w"]
        h_, v_ = lie_frame(yaw_now)
        Ri = ROOT[:3, :3].T
        g_ = Ri @ np.append(LAY[0] * h_ + (LAY[1] + (0.095 if view_deg in (45, 90, 135, 180) else 0.0)) * v_, 0.024)
        u_ = Ri @ unitv(np.append(h_ + LAY[2] * v_, 0.0))
        f_ = Ri @ unitv(np.append(v_ - LAY[2] * h_, 0.0))
        e = ease(t)
        G, (U, F) = lerp(KNEEL_BOW[0], g_, e) + (0, 0, 0.05 * math.sin(math.pi * t)), orth(slerp(KNEEL_BOW[1], u_, e), slerp(KNEEL_BOW[2], f_, e))
        hand_l = xform(B, (0.375, -0.070, 1.080)) if t >= 1 else lerp(sho["l"] + (0.16, -0.16, -0.26), G, 0.15)
        hand_l[2] = max(hand_l[2], 0.050)
    M["bow"] = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), U, F))
    draw = float(C["draw"])
    tips = [xform(M["bow"], p_) for p_ in bow_ends(draw)]
    nock = None
    if C["nock"]:
        nock = xform(M["bow"], (0.0, BRACE + draw * (DRAW_LEN - BRACE), ARROW_UP))
        M["arrow"] = T(nock) @ R4(aim((0, 0, 1), (0, -1, 0), U, F))
        hand_r = nock - F * 0.018 + np.array([-0.020, 0.0, 0.0])
    else:
        M["arrow"] = M["bow"]
        hand_r = np.array(C["R_w"], dtype=float) if C["R_w"] is not None else xform(B, C["R"])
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
        M["S" + n_.upper()] = T(sho[n_]) @ R4(rot_between(B[:3, :3], Q, 0.34))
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
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((sgn * 0.30, -1.0, 0.15) if kp is None else kp, dtype=float))
        M[f"th_{n_}"], M[f"sh_{n_}"], M[f"foot_{n_}"] = limb_m(hip, Kn, p), limb_m(Kn, An, p), Fm
        leg_p.append((hip, Kn, An))
    # ---- the cloth: its top goes with the body, the rest hangs; thighs push it all round, a shin only backwards (the foot steps out in front of it)
    hang = T(C["b"]) @ R4(rot("z", C["p_yaw"] + 0.25 * C["yaw"]))
    hi_ = np.linalg.inv(hang)
    smp = np.concatenate([np.concatenate([lerp(h0, k0, t)[None] for t in np.linspace(0.15, 1, 7)] + [np.maximum(lerp(k0, a0, t), (-9, k0[1], -9))[None] for t in np.linspace(0.15, 1, 7)]) for h0, k0, a0 in leg_p])
    rad = np.tile(np.concatenate([np.linspace(0.080, 0.096, 7), np.linspace(0.088, 0.062, 7)]), 2)
    dyn_v = {}
    Vc = coat_sheet(C["flare"], C["sway"], C["flap"], C["ph"], C["part_"], (xform(hi_, smp), rad) if lie < 0.3 else None, C["b"][2] > -0.1)
    w = (np.clip(CO_V * 1.5 - 0.08, 0.0, 1.0) * (1.0 - min(1.0, lie * 1.5)))[:, None]
    if lie > 0.5:                                    # down: it lies along his legs
        Vc = Vc.copy()
        Vc[:, 1] = np.clip(Vc[:, 1], -0.09, 0.108 - 0.045 * CO_V + 0.02 * np.sin(CO_U * 40.0))
    Vc = xform(Pm, Vc) * (1.0 - w) + xform(hang, Vc) * w
    dyn_v[P_COAT] = pooled(Vc, (C["b"][0], C["b"][1]), 0.55 if lie < 0.3 else 0.10)
    hang = T((B @ np.array([0, 0, 0.75, 1.0]))[:3] - (0, 0, 0.75) if lie < 0.2 else C["b"]) @ R4(rot("z", C["p_yaw"] + 0.45 * C["yaw"]))
    Vk = cloak_sheet(C["ck_sway"], C["ck_flap"], C["ph"], C["ck_out"], lie)
    w = (np.clip((CK_V - 0.10) / 0.45, 0.0, 1.0) ** 1.2 * (1.0 - min(1.0, lie * 1.3)))[:, None]
    Vk = xform(Bs, Vk) * (1.0 - w) + xform(hang, Vk) * w
    dyn_v[P_CLOAK] = pooled(Vk, (C["b"][0] - 0.02, C["b"][1] + 0.16), 2.2 if lie < 0.3 else 0.10, 224.0 - 125.0 * CK_U if lie < 0.3 else None)
    dyn_v[P_BOW] = xform(M["bow"], bow_points(draw))

    # ---- the world
    W, TN = np.zeros((NV_ALL, 3)), T_N.copy()
    act = np.array([not (p["show"] == "arrow" and not C["nock"]) for p in PARTS])
    for i, p in enumerate(PARTS):
        Vr = dyn_v[i] if i in dyn_v else xform(M[p["m"]], p["V"])
        if p["dyn"]:
            TN[T_SLICE[i]] = corner_normals(Vr, p["F"])
        if lie or anim == "kneel":
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.003)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    cnt = [len(p["V"]) for p in PARTS]
    vact, wpn = np.repeat(act, cnt), np.repeat(P_WEAPON, cnt)
    shift = np.zeros(3)
    over = (BOT_ROW + floor - 0.05 - AY) / S_PX + W @ UPV                             # < 0: this vertex would fall below the ground row
    if C["settle"]:            # cloth on the ground before him: he is set back a little, so that it has room
        W[:, 1] -= min(float(over[vact].min()), 0.0) * C["settle"] / math.sin(ELEV)
        shift[1] = -min(float(over[vact].min()), 0.0) * C["settle"] / math.sin(ELEV)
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
    wp = lambda q: xform(ROOT, q) + shift
    return dict(view=view_deg, anim=anim, f=f, W=W, TN=TN, C=C, M=Mw, act=act, tips=[wp(q) for q in tips], nock=wp(nock) if nock is not None else None,
                hand_l=xform(Mw["fa_l"], (0, 0, -FA - FIST)), hand_r=xform(Mw["fa_r"], (0, 0, -FA - FIST)), dyn=dyn_v, root=T(shift) @ ROOT)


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


# -------------------------------------------------------------------- marks ---
# The stars on the cloak, the rivets and the breaths of the visor are fixed stamps. Which of them a view shows is decided once, from the still.
MARKS = []       # dict(part, kind, c, n[, a, b]) in the space of the piece's matrix; a star: dict(part, kind, v = its point of the cloth, big)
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


def rivet(name, o, d):
    h = stick(name, o, d)
    if h is not None:
        MARKS.append(dict(part=PN[name], kind="rivet", c=h[0] + h[1] * 0.004, n=h[1]))


for _u, _v, _b in ((0.09, 0.46, 0), (0.215, 0.74, 1), (0.36, 0.40, 1), (0.50, 0.67, 0), (0.64, 0.42, 0), (0.80, 0.74, 1)):
    MARKS.append(dict(part=P_CLOAK, kind="star", v=int(round(_v * CK_NV)) * (CK_NU + 1) + int(round(_u * CK_NU)), big=_b))
for _n, _s in (("r", -1), ("l", 1)):
    _R = rot("y", 34.0 * _s)
    for _k, _z in ((1, -0.012), (2, -0.074)):
        for _a in range(0, 360, 45 if _k == 2 else 60):
            _q = math.radians(_a + 20)
            _d = np.array([math.cos(_q), math.sin(_q), 0.0])
            rivet(f"pau{_k}_{_n}", _R @ (_d + (0, 0, _z)) + (0.006 * _s, 0, 0), _R @ -_d)
for _a in (-47, -33, -19, 19, 33, 47):
    _q = math.radians(_a)
    _d = np.array([math.sin(_q), -math.cos(_q), 0.0])
    _h0, _h1 = stick("bevor", _d + (0, 0, C_H - 0.074), -_d), stick("bevor", _d + (0, 0, C_H - 0.106), -_d)
    MARKS.append(dict(part=P_BEVOR, kind="breath", c=(_h0[0] + _h1[0]) / 2, a=_h0[0], b=_h1[0], n=_h0[1]))
STAR_T = {m["v"]: next((t, k_) for t, tri in enumerate(PARTS[P_CLOAK]["F"].tolist()) for k_ in range(3) if tri[k_] == m["v"]) for m in MARKS if m["kind"] == "star"}

HOLD = 13.0                  # degrees a plate may have turned from the still before it is shaded as turned
STILL_M, MARK_ON, SLIT, MARK_TONE = {}, {}, {}, {}    # per view, from the still: the matrices, the marks it shows, the slit's stamp, the rivets' tone


def star_at(mk, P):
    p = PARTS[P_CLOAK]
    t, k_ = STAR_T[mk["v"]]
    return P["W"][p["off"] + mk["v"]], P["root"][:3, :3] @ P["TN"][T_SLICE[P_CLOAK]][t, k_]


def mark_seen(mk, P):
    if mk["kind"] == "star":
        return float(star_at(mk, P)[1] @ VIEW)
    return float((P["M"][PARTS[mk["part"]]["m"]][:3, :3] @ mk["n"]) @ VIEW)


def thin(p, q):
    """The pixels of a thin line p-q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


STAR_S = ((0, 0, 4), (1, 0, 3), (-1, 0, 3), (0, 1, 3), (0, -1, 3))
STAR_B = STAR_S + ((2, 0, 2), (-2, 0, 2), (0, 2, 2), (0, -2, 2))
STAR_MIN = 0.16


def draw_marks(img, tone, B, P, hidden):
    view, calm = P["view"], P["anim"] in ("idle", "walk", "attack", "walk_attack")
    for i, mk in enumerate(MARKS):
        p = PARTS[mk["part"]]
        seen = mark_seen(mk, P)
        if mk["kind"] == "star":
            if not (MARK_ON[(view, i)] if P["anim"] in ("idle", "walk") else seen > STAR_MIN):
                continue
            x, y = np.floor(project(star_at(mk, P)[0])).astype(int)
            own = (B["part"] == mk["part"]) & ~hidden
            if not (3 < x < CELL - 4 and 3 < y < CELL - 4) or not own[y, x]:
                continue
            for dx, dy, g in (STAR_B if mk["big"] else STAR_S):
                if own[y + dy, x + dx]:
                    img[y + dy, x + dx] = C_G[g]
            continue
        M, M0 = P["M"][p["m"]], STILL_M[view][p["m"]]
        turned = rot_angle(M0[:3, :3], M[:3, :3])
        if not (MARK_ON[(view, i)] if turned < HOLD else seen > 0.36):
            continue
        x, y = np.floor(project(xform(M, mk["c"]))).astype(int)
        if not (2 < x < CELL - 3 and 2 < y < CELL - 3):
            continue
        if mk["kind"] == "rivet":
            if B["part"][y, x] != mk["part"] or hidden[y, x]:
                continue
            if P.get("first"):
                MARK_TONE[(view, i)] = int(tone[y, x])
            t = MARK_TONE.get((view, i), int(tone[y, x])) if turned < HOLD else int(tone[y, x])
            img[y, x] = C_G[3 if t >= 2 else 2]
            if B["part"][y + 1, x] == mk["part"] and not hidden[y + 1, x]:
                img[y + 1, x] = REG_COL[RI["plate"], 0]
        else:
            Ml = M0 if turned < HOLD else M
            o = project(xform(Ml, mk["c"]))
            a, b = (np.round(project(xform(Ml, mk[q])) - o).astype(int) for q in "ab")
            for dx, dy in thin(a, b):
                if B["part"][y + dy, x + dx] == mk["part"] and not hidden[y + dy, x + dx]:
                    img[y + dy, x + dx] = C_JOINT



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




JOIN, DEEP = 0.012, 0.055        # nearer than JOIN two pieces touch: one of them (always the same) gives the joint; farther than DEEP it is a gap
DARK_BOW = np.array([C_JOINT, C_G[0], C_G[0], C_G[1], C_G[1], C_G[2]])


def shading_rot(P):
    """Each plate is lit as it stood in the still until it has turned by HOLD from there, then as much less than it has turned.
    Cloth and bow bring their own normals: they only turn with him."""
    out = []
    S = STILL_M.get(P["view"])
    for p in PARTS:
        if p["dyn"]:
            out.append(P["root"][:3, :3])
            continue
        R1 = P["M"][p["m"]][:3, :3]
        if S is not None:
            R0 = S[p["m"]][:3, :3]
            a = rot_angle(R0, R1)
            R1 = R0 if a <= HOLD else rot_between(R0, R1, (a - HOLD) / a) if a < 3 * HOLD else R1 if a > 4 * HOLD else rot_between(R0, R1, 2 / 3 + (a - 3 * HOLD) / (3 * HOLD))
        out.append(R1)
    return np.stack(out)


def line_px(a, b):
    """The pixels of a hard 1 px line between two screen points -> [(x, y, t)], t = 0 at a .. 1 at b."""
    n = int(max(abs(math.floor(b[0]) - math.floor(a[0])), abs(math.floor(b[1]) - math.floor(a[1])), 1))
    out, seen = [], set()
    for i in range(n + 1):
        t = i / n
        p = (int(math.floor(a[0] + (b[0] - a[0]) * t)), int(math.floor(a[1] + (b[1] - a[1]) * t)))
        if p not in seen:
            seen.add(p)
            out.append((p[0], p[1], t))
    return out


def cam_depth(q):
    return 6.0 - float(np.asarray(q) @ VIEW)


def paint_light(face, side, t, L, pulse):
    """The bow's own light: face = how squarely it looks at the camera (1 its middle line), side > 0 = turned to the key,
    t = where along the limb -> 0 .. 5 of the golds."""
    glow = np.exp(-((t - pulse) / 0.17) ** 2) if pulse > -0.5 else 0.0
    core = {1: 2.0, 2: 0.880, 3: 0.80, 4: 0.68}[L] - 0.24 * glow
    rim = {1: 0.80, 2: 0.70, 3: 0.60, 4: 0.40}[L] - 0.10 * glow
    k = np.where(face > core, 4, np.where(face > rim, 3, np.where(side > -0.05, 2, 1)))
    if L == 1:
        k = np.maximum(k - 1, 1)
    if L == 4:
        k = np.where(face > 0.95, 5, np.maximum(k, 2))
    return k


def shade(B, P):
    """Buffers of one frame -> (index image (-1 = transparent), the solid mask)."""
    C = P["C"]
    solid = B["cov"] >= 0.50
    thin_ = (B["part"] >= 0) & P_WEAPON[np.maximum(B["part"], 0)]
    solid |= thin_ & (B["cov"] >= 0.36)
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["part"] >= 0
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg = np.where(solid, P_REG[p_], -1)
    cloth = solid & P_CLOTH[p_]
    lining = cloth & (B["inside"] > 0.5)
    shad = (B["shad"] > 0.5) & ~lining
    N = np.einsum("...ij,...j->...i", shading_rot(P)[p_], B["nl"])
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    N = np.where(lining[..., None], -N, N)
    lit = N @ KEY + P_BIAS[p_]
    R = B["rest"]
    # ---- the two gold bands down the front, and the tone of everything
    band_ = np.zeros(solid.shape, dtype=bool)
    m = part == PN["chest"]
    if m.any():
        band_[m] = chest_paint(R[m]) > 0
    band_ |= (part == P_COAT) & ~lining & (B["attr"] < 0.036)
    band_ |= (part == P_CLOAK) & ~lining & (np.abs(B["attr"] - 0.5) > 0.470)
    v = lit + 0.10 * band_ - SHADE * shad
    tone = np.minimum(np.digitize(v, TONES), 4)
    who = noise3(R.reshape(-1, 3) + p_.reshape(-1, 1) * 3.7, 0.040).reshape(part.shape)
    worn = noise3((R.reshape(-1, 3) + p_.reshape(-1, 1) * 1.9) * (2.2, 1.6, 0.9), 0.085).reshape(part.shape)
    tone = np.where(solid & (reg == RI["steel"]) & (worn > 0.70) & (tone > 0), tone - 1, tone)
    spec = (N @ HALF > P_SPEC[p_]) & ~shad & (who < 0.70) & solid
    tone = np.where(spec, np.maximum(tone + 1, 4), tone)
    tone = np.clip(tone, 0, 5)
    for _ in range(2):                     # specks of one pixel join what is round them
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (6,), dtype=int)
        for dy, dx in N4:
            sp, stn = shifted(part, dy, dx, -1), shifted(tone, dy, dx, -1)
            ok = (sp == part) & solid
            same_n += ok & (stn == tone)
            for k in range(6):
                votes[..., k] += ok & (stn == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2)
        tone = np.where(lone, votes.argmax(-1), tone)
    P["stat"] = {i: (int(q.sum()), float(tone[q].mean())) for i in np.unique(part[part >= 0]) for q in [part == i]}

    # ---- the seams between the plates of one shell
    pan = np.zeros(solid.shape, dtype=np.int64)
    for i, p in enumerate(PARTS):
        if p["seams"] is not None:
            m = part == i
            if m.any():
                pan[m] = p["seams"](R[m])
    seam = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((-1, 0), (0, -1)):
        seam |= solid & (shifted(part, dy, dx, -1) == part) & (shifted(pan, dy, dx, 0) != pan)
    seam &= ~band_
    lip = solid & ~seam & ((shifted(seam, 1, 0, False) & (shifted(part, 1, 0, -1) == part)) | (shifted(seam, 0, 1, False) & (shifted(part, 0, 1, -1) == part)))
    tone = np.where(lip & (tone < 4) & ~shad, tone + 1, tone)

    # ---- the pale edge: the first pixel of a plate at its top and its left, where it stands before what is behind it
    blk = np.where(solid, P_BLK[p_], -1)
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((1, 0), (0, 1)):
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        edge |= solid & (nb_ != blk) & (nd - B["dep"] > JOIN)
    edge &= P_EDGE[p_] & ~lining & (lit > 0.10)
    hard = edge & ~shad & (lit > 0.36) & ((who < 0.70) | cloth)
    tone = np.where(hard, 5, np.where(edge & ~shad, np.minimum(np.maximum(tone + 1, 3), 4), np.where(edge, np.minimum(tone + 1, 3), tone)))
    # ---- the bounce: one pixel inside the outline on the dark side
    open_r = ~shifted(solid, 0, -1, False) | (shifted(B["dep"], 0, -1, 99.0) - B["dep"] > 0.20)
    tone = np.where(solid & open_r & (tone < 2) & P_EDGE[p_] & ~lining, 2, tone)

    reg = np.where(lining, RI["lining"], np.where(band_, RI["gold"], reg))
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[np.maximum(reg, 0), tone][solid]

    # ---- what gives its own light: the bow, the arrow
    m = solid & (reg == RI["light"])
    if m.any():
        face, side = N @ VIEW, N @ KEY
        L = C["bow"]
        if L == 0:
            img[m] = DARK_BOW[tone[m]]
        else:
            k = paint_light(face, side, B["attr"], L, C["pulse"])
            k = np.where(part == PN["arrow"], np.where(face > 0.80, 4, 3), k)
            img[m] = np.array(C_G)[k][m]

    # ---- the joints: where one piece stands before another, the farther pixel is line; where two touch, one of them gives it
    line, deep, far = seam.copy(), np.zeros(solid.shape, dtype=bool), np.zeros(solid.shape, dtype=bool)
    noline = np.isin(reg, [RI["core"], RI["slit"], RI["light"]])
    goldrim = np.isin(p_, P_RIMS) & solid
    for dy, dx in N4:
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        other = solid & (nb_ >= 0) & (nb_ != blk)
        d = B["dep"] - nd
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (blk < nb_) & ~goldrim))
        deep |= other & (d > DEEP)
        far |= other & (d > 0.14)
    line &= ~noline | (far & (reg == RI["light"]))        # (the bow gives up pixels only where it is well behind him)
    img[line] = C_JOINT
    img[line & deep] = C_OUT

    # ---- the slit of the helm: a stamp, taken once per view from the still
    head = P["M"]["H"]
    ex, ey = np.floor(project(head[:3, 3])).astype(int)
    em = part == P_SLIT

    def stamp():
        a_ = np.abs(np.degrees(np.arctan2(R[..., 0], -R[..., 1])))
        ys, xs = np.nonzero(em & (a_ < 60))
        return [(int(x - ex), int(y - ey), bool(em[y - 1, x] and em[y - 2, x]), bool(a_[y, x] < 42)) for y, x in zip(ys, xs) if em[y - 1, x]]

    if P.get("first"):
        SLIT[P["view"]] = stamp()
    img[em] = C_JOINT
    if C["eyes"]:
        st = SLIT[P["view"]] if P["view"] in STILL_M and rot_angle(STILL_M[P["view"]]["H"][:3, :3], head[:3, :3]) < 16.0 else stamp()
        own = em | (part == P_BEVOR)
        lit = np.zeros(solid.shape, dtype=bool)
        for x, y, below, mid in st:
            X, Y = ex + x, ey + y
            if 0 < X < CELL - 1 and 0 < Y < CELL - 1 and own[Y, X]:
                lit[Y, X] = True
                img[Y, X] = C_G[{1: 1 if not (below and mid) else 2, 2: 4 if below and mid else 3, 3: 4 if mid or below else 3}[C["eyes"]]]

        img[shifted(lit, 1, 0, False) & own & ~lit] = C_JOINT            # a dark lip under it, whole
        lit |= shifted(lit, 1, 0, False)
    else:
        lit = np.zeros(solid.shape, dtype=bool)
    draw_marks(img, tone, B, P, line | lining | lit)

    # ---- the outline over everything
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    # ---- the string: a hard 1 px line from tip to tip, through the string hand while he draws; hidden where something nearer stands before it
    if C["string"]:
        near_d = np.where(solid, B["dep"], 99.0)
        ring_d = np.minimum.reduce([shifted(near_d, dy, dx, 99.0) for dy, dx in N4])
        (u_, d_), nk = P["tips"], P["nock"]
        for pa, pb in ([(u_, d_)] if nk is None else [(u_, nk), (nk, d_)]):
            da, db = cam_depth(pa), cam_depth(pb)
            for x_, y_, t_ in line_px(project(pa), project(pb)):
                if not (1 <= x_ < CELL - 1 and 1 <= y_ < CELL - 1):
                    continue
                q = da + (db - da) * t_
                if (solid[y_, x_] and (B["dep"][y_, x_] < q - 0.010 or P_WEAPON[p_[y_, x_]])) or (ringm[y_, x_] and ring_d[y_, x_] < q - 0.010):
                    continue
                img[y_, x_] = C_G[4] if C["bow"] >= 2 else C_G[2]
    # ---- the blaze he kneels in (the entrance): above a height he is only light, in three tones
    if C["blaze"] is not None:
        hot = solid & (B["loc"][..., 2] > C["blaze"])
        near = solid & ~hot & grow(hot)
        img[hot] = np.array(C_G)[np.where(tone >= 4, 5, np.where(tone >= 2, 4, 3))][hot]
        img[hot & line] = C_G[3]
        img[hot & deep & line] = C_G[2]
        img[near] = C_G[3]
        img[ringm & grow(hot)] = C_G[2]
    img[:1, :] = -1
    img[-1:, :] = -1
    if C["ground"]:            # the walking shot: down by the walk's bob
        img, solid = shifted(img, C["ground"], 0, -1), shifted(solid, C["ground"], 0, False)
    return img, solid


P_RIMS = [i for i, p in enumerate(PARTS) if p["reg"] == RI["gold"] and p["blk"] != p["name"]]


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
KNEEL = "--kneel" in ARGV or not PARTIAL
KNEEL_ONLY, ARROW_ONLY = "--kneel" in ARGV, "--arrow" in ARGV
if KNEEL_ONLY:
    DIRS = [d for d in ALL_DIRS if d[0] == "s"]
if ARROW_ONLY:
    DIRS = []
STATS, HANDS = {}, {}
FR = [int(x) for x in arg("--frames").split(",")] if arg("--frames") else None
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths from view to view, so the origin row
    # is re-seated per view. Every clip of a view is seated like its still: planted feet never leave where the still has them.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = mark_seen(mk_, P0) > {"rivet": 0.30, "star": STAR_MIN, "breath": 0.30}[mk_["kind"]]
    P0["first"] = True
    shade(cast(P0), P0)
    HANDS[dname] = (project(P0["hand_l"]), project(P0["hand_r"]))
    for anim in (["idle"] if QUICK or KNEEL_ONLY else ANIMS) + (["kneel"] if KNEEL and dname == "s" and not QUICK else []):
        n_ = 1 if QUICK or (KNEEL_ONLY and anim == "idle") else KNEEL_N if anim == "kneel" else FRAMES
        for f in FR if FR and anim != "idle" else range(n_):
            P = pose(anim, f, deg)
            cells[(dname, anim, f)] = shade(cast(P), P)[0]
            STATS[(dname, anim, f)] = P["stat"]
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack and the kneel end, on the still: those frames ARE the idle's first frame.
for dname, _ in DIRS:
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("kneel", KNEEL_N - 1)):
        if (dname, anim, f) in cells and (dname, "idle", 0) in cells:
            n_ = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            if n_:
                print(f"{TAG} {dname} {anim} {f}: {n_} px differed from the still before it was made the still")
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
    if (dname, "death", FRAMES - 2) in cells and (dname, "death", FRAMES - 1) in cells:          # settled: the last two frames of the death are one picture
        cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()


# ------------------------------------------------- the arrow that brings him --
def arrow_cell(f):
    """A great arrow of light, seen steeply from above: its tip at the anchor of a 96 px cell. Drawn flat, 8 x 8 samples a pixel."""
    n, ss, L = 96, 8, 71.0
    lean = math.radians(11.0)
    ax_, up_ = np.array([math.sin(lean), -math.cos(lean)]), np.array([math.cos(lean), math.sin(lean)])      # towards the tail; across (to the right)
    yy, xx = np.mgrid[0:n * ss, 0:n * ss]
    px, py = (xx + 0.5) / ss - n / 2, (yy + 0.5) / ss - (n - 8)
    if f:
        px, py = px, py
    s = px * ax_[0] + py * ax_[1]                      # 0 at the tip .. L at the tail
    bend = (0.0, 5.0, -4.2, 0.0)[f]
    q = np.clip(s / L, 0, 1.2)
    d = px * up_[0] + py * up_[1] - bend * (q ** 1.7)
    if f:
        s = s + 9.0                                    # stuck: this much of the head is in the floor
    a = np.abs(d)
    lay = np.full(px.shape, -1)
    put = lambda m, k: np.where(m, k, lay)
    end = L + (9.0 if f else 0.0)
    shaft = (s > 10) & (s < end - 2)
    lay = put(shaft & (a < 2.3), 2)
    lay = put(shaft & (a < 2.3) & (d < 1.3), 3)
    lay = put(shaft & (a < 0.9), 4)
    # the head: a long blade with two barbs
    w = np.where(s < 19, 0.2 + 6.8 * np.clip(s / 19, 0, 1) ** 0.85, 7.0 + (s - 19) * 0.25)
    head = (s >= 0) & (s < 25) & (a < w) & ~((s > 17) & (a > 2.0) & (s > 17 + (a - 2.0) * 1.55))
    lay = put(head, 3)
    lay = put(head & (d > w * 0.42), 2)
    lay = put(head & (a < 0.8 + 0.03 * s), 4)
    # the feathers: two vanes of light, cut in barbs that sweep back
    t = s - (end - 23)                                 # 0 where they begin .. 23 at the tail
    vane = 7.4 * np.clip(t / 8.0, 0, 1) ** 0.7 - 0.0
    slot = ((t - a * 0.75) % 5.0) < 0.9
    fl = (t > 0) & (t - a * 0.75 < 17.5) & (a < vane) & (a > 2.0)
    lay = put(fl, 3)
    lay = put(fl & (d > 0) & (a > 4.2), 2)
    lay = put(fl & (a > 2.0) & slot, 1)
    if f:                                              # the floor cuts it off: nothing of it below the anchor
        lay = np.where(s < 9.0 + 0.0 * d, -1, lay)
        lay = np.where(py > 0.0, -1, lay)
    b = lay.reshape(n, ss, n, ss).swapaxes(1, 2).reshape(n, n, ss * ss)
    cov = (b >= 0).mean(-1)
    votes = np.stack([(b == k).sum(-1) for k in range(6)], -1)
    solid = cov >= 0.45
    img = np.where(solid, np.array(C_G)[votes.argmax(-1)], -1)
    img[~solid & grow(solid)] = C_OUT
    img[~solid & grow(solid) & (np.mgrid[0:n, 0:n][0] > n - 8)] = -1
    return img


if not PARTIAL or ARROW_ONLY:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    ARROWS = [arrow_cell(f) for f in range(4)]
else:
    ARROWS = None

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in list(cells.values()) + (ARROWS or []) for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
for d_, _ in DIRS:
    ys, xs = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    print(f"{TAG} {d_:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px; bow hand at ({HANDS[d_][0][0]:.1f}, {HANDS[d_][0][1]:.1f})")
worst = {}
FLOOR_OF = dict(death=4, attack=1, walk=1, walk_attack=1, kneel=3)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW + FLOOR_OF.get(anim, 0) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
for dname, _ in DIRS:                      # the walking shot: how much of the upper body is not the attack's own pixels
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        out_, belt = [], int(project(xform(STILL_M[dict(ALL_DIRS)[dname]]["P"], (0, 0, 0.60)))[1])
        for f in range(FRAMES):
            g_ = max(WA_BOB) - WA_BOB[f]
            a_, b_ = shifted(cells[(dname, "attack", f)], g_, 0, -1), cells[(dname, "walk_attack", f)]
            out_.append(int((a_ != b_)[:belt - 4 + g_].sum()))
        print(f"{TAG} {dname:>2} walk_attack against the attack moved down by the bob, px differing above the belt: {out_}")
if "--flicker" in ARGV:         # a plate that changes its light from one frame to the next by a third of a tone or more
    for (d_, a_, f_), st_ in STATS.items():
        g_ = (f_ + 1) % FRAMES
        if a_ in ("idle", "walk") and (d_, a_, g_) in STATS:
            for i_, (n0, t0) in st_.items():
                n1, t1 = STATS[(d_, a_, g_)].get(i_, (0, 0.0))
                if (min(n0, n1) > 40 and abs(t1 - t0) > 0.33) or (max(n0, n1) > 25 and min(n0, n1) < 4):
                    print(f"{TAG} light {d_} {a_} {f_}>{g_} {PARTS[i_]['name']}: {n0} px {t0:.2f} > {n1} px {t1:.2f}")
if "--margins" in ARGV:
    for (dname, anim) in sorted({k[:2] for k in cells}):
        ms = []
        for f in sorted(k[2] for k in cells if k[:2] == (dname, anim)):
            ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
            ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
        print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))

# -------------------------------------------------------------------- output --
have = lambda *k: k in cells
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


def cellimg(key, bg):
    return flat(to_rgba(cells[key]), bg)


def rows_of(tiles, n):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % n)
    return np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)


for dname, _ in DIRS:
    if KNEEL_ONLY:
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
    if all(have(d, a, 7) for d in COMPASS):
        save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate([np.concatenate([cellimg((d, a, f), BG_DARK) for f in range(FRAMES)], 1) for d in COMPASS], 0))
if all(have(d, "idle", 0) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), big(rows_of([cellimg((d, "idle", 0), "303040") for d in COMPASS], 4), 4))
    save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in COMPASS], 8) for bg in FLOORS], 0), 2))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in FLOORS], 0))
    if have("n", "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 4) for bg in (FLOORS[1], FLOORS[2])], 0), 2))
ks_ = sorted(k[2] for k in cells if k[1] == "kneel")
if ks_:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    if len(ks_) == KNEEL_N:
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_kneel.png"), np.concatenate([to_rgba(cells[("s", "kneel", f)]) for f in ks_], 1))
    save_rgba(os.path.join(VIEWS, "kneel.png"), big(rows_of([cellimg(("s", "kneel", f), FLOORS[1]) for f in ks_], 4), 3))
if ARROWS:
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_arrow.png"), np.concatenate([to_rgba(a) for a in ARROWS], 1))
    save_rgba(os.path.join(VIEWS, "arrow.png"), big(np.concatenate([np.concatenate([flat(to_rgba(a), bg) for a in ARROWS], 1) for bg in (FLOORS[1], FLOORS[3])], 0), 4))
if ARROWS and len(ks_) == KNEEL_N:         # both entrance strips on one contact sheet, 3x
    bg_ = np.array(hex_rgb(FLOORS[1]) + (255,), dtype=np.uint8)
    row = np.tile(bg_, (100, 8 * CELL, 1))
    for i_, a in enumerate(ARROWS):
        row[2:98, 8 + i_ * 104:104 + i_ * 104] = flat(to_rgba(a), FLOORS[1])
    save_rgba(os.path.join(OUT, "entrance_contact_3x.png"), big(np.concatenate([row, rows_of([cellimg(("s", "kneel", f), FLOORS[1]) for f in ks_], 8)], 0), 3))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2", "--anims=idle,walk,attack,walk_attack,death",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
