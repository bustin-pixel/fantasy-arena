"""Forge Golem -- the boss of The Deep Forge: a furnace of black iron that walks.

Started as a copy of ../rune_golem/rune_golem.py (proved first to redraw the approved Rune Golem pixel for pixel: proof/).
The camera, the light, the ray caster, the outline and the export steps are that builder's; the body, the palette, the way
metal and fire are shaded, the poses, the death and the entrance strips are new. Nothing here writes outside this folder.

WHO IT IS
  Curved plate, not hewn blocks: a boiler of a trunk, far broader at the shoulders than at the hips, banded and riveted. In
  the chest an arched furnace door with three thick bars and a real fire behind them. A small sunken head with slanted
  burning eyes, two square vents on the shoulders, two stub chimneys behind them, a round boiler plate with a glowing ring of
  slots on the back. The shoulders are drums lying on their sides, the arms pistons, the fists anvils, the legs short
  columns. Cell 160 px, foot anchor (80, 152).

HOW IT DOES NOT FLICKER
  Every plate is shaded as it is turned in the still until it has clearly turned away from that; panel seams are read off
  the plate's own surface; a rivet is one fixed stamp; the eyes are stamped from the still. In the idle every plate only
  moves by whole pixels. The fire is drawn from smooth loops: it steps softly and never blinks.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle    the chest heaves like bellows, the vents glow and breathe embers on the out-breath, the fire flickers.
  walk    each foot is put down flat and the whole mass drops on to it.
  attack  1-2 the right arm goes up over the head; 3 the fist comes straight down in front like a hammer, the fire flares;
          4 held; 5-6 it heaves itself up; 7 the still. The feet never move.
  death   the fire chokes, it sinks on its knees, the furnace door falls open, coals spill out and go dark.
  gate    (facing s only, 16 frames, out/enter/) it melts a gate and tears it open: _gate is what is in front of the wall,
          _gate_in what is behind it.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/forge_golem/forge_golem.py --
    [--quick | --dirs se,ne | --anims attack | --gate | --ss 3 | --height N | --no-gif | --margins]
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
UNIT = "forge_golem"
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
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
FLOORS = ("303040", "202020", "503020", "706040")                 # the floors of the forge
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
# Every colour is named here; nothing else can reach a cell. units.ts: colour #7c2d12 (fire-blackened iron), accent #f97316.
OUTLINE, JOINT = "0f0809", "1b0f0f"
HI = "d9c2b0"                                                    # the hard cold highlight
RAMPS = {  # six tones, dark to light
    "iron":  ("2a1a18", "5a2a1c", "8a4630", "a35a3e", "c07a55", HI),          # the plates
    "black": ("1a1417", "282126", "3d353c", "5b5156", "8f837f", HI),          # cast iron: bands, frames, joints
    "steel": ("282126", "3d353c", "5b5156", "8f837f", HI, "f4e6da"),          # the piston rods
    "coal":  (JOINT, "1a1417", "282126", "3d353c", "5b5156", "5b5156"),
    "dead":  (JOINT, "221614", "35251f", "4c3731", "684a41", HI),              # the plates when the fire is out
    "core":  (JOINT,) * 6,
    "hot":   ("f97316", "ffb43a", "ffb43a", "fff3c4", "fff3c4", "fffdf0"),    # white-hot hands, drops of the gate
    "warm":  ("7c1d00", "c2481a", "f97316", "f97316", "ffb43a", "fff3c4"),    # the same, cooling
}
FIRELIT = ("5c1f10", "8e3414", "c2481a", "ea8038", "ffb43a", "ffb43a")        # iron with the fire's light on it
RUST = {"5a2a1c": "7a3312", "8a4630": "a5491c"}                               # rust in the corners
F_OUT, F_RED, F_ORANGE, F_YEL, F_WHITE = JOINT, "7c1d00", "f97316", "ffb43a", "fff3c4"
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT = ci(OUTLINE), ci(JOINT)
C_FIRE = [ci(c) for c in (F_OUT, F_RED, F_ORANGE, F_YEL, F_WHITE)]              # 0 dark .. 4 the heart
REG_NAMES = list(RAMPS) + ["fire", "vent", "eye", "flame"]                      # the last four are painted by hand (paint_*)
RI = {r: i for i, r in enumerate(REG_NAMES)}
REG_COL = np.array([[ci(c) for c in RAMPS.get(r, RAMPS["core"])] for r in REG_NAMES])
REG_W = np.array([{"core": 0.8, "eye": 1.6, "steel": 1.2}.get(r, 1.0) for r in REG_NAMES])
C_LIT = np.array([ci(c) for c in FIRELIT])
RUST_MAP = {ci(a): ci(b) for a, b in RUST.items()}
TONES = np.array([0.12, 0.45, 0.70, 0.855, 0.985])     # N.L where one tone becomes the next (the sixth is for highlights)
TONES_IRON = np.array([0.14, 0.52, 0.80, 0.925, 0.992])  # the plates are fire-blackened: they need more light for the same tone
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



# ------------------------------------------------------------- hewn blocks ----
# A block is a box whose edges and corners have been knocked off by planes: a convex solid with flat faces.
def clip_solid(polys, n, d):
    """Cut a convex solid (a list of face loops, outward) by the plane n.x <= d; the cut becomes a face."""
    out, cap = [], []
    for loop in polys:
        s = loop @ n - d
        keep = []
        for i in range(len(loop)):
            j = (i + 1) % len(loop)
            if s[i] <= 1e-9:
                keep.append(loop[i])
            if (s[i] < -1e-9 and s[j] > 1e-9) or (s[i] > 1e-9 and s[j] < -1e-9):
                p = loop[i] + (loop[j] - loop[i]) * (s[i] / (s[i] - s[j]))
                keep.append(p)
                cap.append(p)
            elif abs(s[i]) <= 1e-9:
                cap.append(loop[i])
        if len(keep) >= 3:
            out.append(np.array(keep))
    if len(cap) >= 3:
        cap = np.array(cap)
        c = cap.mean(0)
        u = unitv(np.cross(n, (0.31, 0.77, 0.55)))
        w = np.cross(n, u)
        a = np.arctan2((cap - c) @ w, (cap - c) @ u)
        o = cap[np.argsort(a)]
        good = [o[0]]
        for p in o[1:]:
            if np.linalg.norm(p - good[-1]) > 1e-5:
                good.append(p)
        if len(good) > 3 and np.linalg.norm(good[-1] - good[0]) < 1e-5:
            good.pop()
        if len(good) >= 3:
            out.append(np.array(good))
    return out


def rnd(seed, k):
    return hash1(seed * 57.13 + k * 7.77 + 3.0)


def hewn(size, seed, top=(1.0, 1.0), bot=(1.0, 1.0), lean=(0.0, 0.0), chip=0.15, edge=0.85, corner=0.70, cuts=()):
    """size (x, y, z); top / bot scale its ends; lean shifts the top; chip = how deep edges are knocked off (of its smallest side);
    edge / corner = how many of them are; cuts = extra planes ((nx, ny, nz), depth from the farthest point inwards)."""
    hx, hy, hz = (0.5 * s for s in size)
    P = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k = top if sz > 0 else bot
                o = lean if sz > 0 else (0.0, 0.0)
                P[(sx, sy, sz)] = np.array([sx * hx * k[0] + o[0], sy * hy * k[1] + o[1], sz * hz])
    q = lambda *ks: np.array([P[k] for k in ks])
    polys = [q((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), q((-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)),
             q((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), q((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)),
             q((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), q((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))]
    small = min(size)
    planes, k = [], 0
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for sa in (-1, 1):
            for sb in (-1, 1):
                k += 1
                if rnd(seed, k) > edge:
                    continue
                n = np.zeros(3)
                t = math.radians(45 + 26 * (rnd(seed, k + 20) - 0.5))
                n[a], n[b] = sa * math.cos(t), sb * math.sin(t)
                n[3 - a - b] = 0.16 * (rnd(seed, k + 40) - 0.5) * 2
                planes.append((unitv(n), small * chip * (0.45 + 1.0 * rnd(seed, k + 60))))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                k += 1
                if rnd(seed, k) > corner:
                    continue
                n = unitv([sx * (0.7 + 0.6 * rnd(seed, k + 20)), sy * (0.7 + 0.6 * rnd(seed, k + 40)), sz * (0.7 + 0.6 * rnd(seed, k + 60))])
                planes.append((n, small * chip * 1.9 * (0.6 + 0.8 * rnd(seed, k + 80))))
    planes += [(unitv(n), d) for n, d in cuts]
    full = np.concatenate(polys)
    for n, d in planes:
        polys = clip_solid(polys, n, float((full @ n).max()) - d)
    return polys


# ------------------------------------------------------- shapes of a boiler ----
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


def arch_line(w, h, z0, k=7):
    """The outline of a furnace mouth (x, z), from its lower left corner up over the arch and down: w wide, h high."""
    r = w / 2
    hs = h - r * 0.72
    pts = [(-r, z0), (-r, z0 + hs * 0.5)]
    pts += [(-r * math.cos(math.pi * i / (2 * k)), z0 + hs + 0.72 * r * math.sin(math.pi * i / (2 * k))) for i in range(2 * k + 1)]
    return pts + [(r, z0 + hs * 0.5), (r, z0), (r * 0.33, z0), (-r * 0.33, z0)]


def arch_frame(w, h, z0, t, yb, yf, bev):
    """The collar round the mouth: t wide, from yb (in the chest) to yf (the front)."""
    A, B_ = arch_line(w, h, z0), arch_line(w + 2 * t, h + 2 * t, z0 - t)
    prof = [(0.0, yb), (0.0, yf + bev), (bev / t, yf), (1 - bev / t, yf), (1.0, yf + bev), (1.0, yb)]
    n, m = len(A), len(prof)
    V = [(a[0] + (b[0] - a[0]) * s, y, a[1] + (b[1] - a[1]) * s) for s, y in prof for a, b in zip(A, B_)]
    F = [(j * n + i, j * n + (i + 1) % n, ((j + 1) % m) * n + (i + 1) % n, ((j + 1) % m) * n + i) for j in range(m) for i in range(n)]
    return V, F


def arch_plate(w, h, z0, y0, y1):
    A = arch_line(w, h, z0)
    return loft([[(x, y0, z) for x, z in A], [(x, y1, z) for x, z in A]])


def tongue(path, r0, seg=8):
    """A tongue of fire along a path: its last number per point is how far along it lies (0 the root, 1 the tip)."""
    rows = catmull([tuple(p) for p in path], 3)
    n = len(rows)
    g = sweep(rows, lambda t: max(r0 * (math.sin(math.pi * min(0.22 + 0.80 * t, 1.0)) ** 0.8) * (1 - 0.35 * t), 0.004), seg)
    return g, [i / (n - 1) for i in range(n) for _ in range(seg)] + [0.0, 1.0]


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V, F, N (per corner), attr (per vertex), reg, m, bias, spec, caster, blk, seams, show, wear, edge)


def part(name, geo, m, reg="iron", bias=0.0, spec=0.0, caster=True, at=None, turn=None, blk=None, crease=34.0, seams=None, show=None,
         wear=1.0, edge=True, attr=None, paint=None):
    """One plate. m = the matrix it hangs on; turn (3x3) and at place it there. spec > 0: a streak of polish that wide (degrees).
    seams(points) -> panel number: a line is cut where it changes. show = drawn only in poses that ask for this tag."""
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
                      bias=bias, spec=spec, caster=caster and show is None, blk=blk or name, seams=seams, show=show, wear=wear, edge=edge, paint=paint))
    return PARTS[-1]


def ang(P, yc=0.0):
    """Degrees round the trunk: 0 its front, + its left, 180 its back."""
    return np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - yc)))


# --- proportions (+X is ITS LEFT, -Y is forward, Z is up; 0.011 is about a pixel)
Z_HIP, Z_WAIST = 0.335, 0.420
HUNCH = float(arg("--hunch", 9.0))        # degrees the trunk leans forward at rest
NECK = np.array([0.000, -0.300, 0.985])
SHO_R, SHO_L = np.array([-0.515, -0.005, 0.880]), np.array([0.515, -0.005, 0.880])
UA, FA, FIST = 0.330, 0.205, 0.130        # upper arm, forearm to the wrist, wrist to the middle of the fist
HR0, HL0 = np.array([-0.590, -0.235, 0.330]), np.array([0.590, -0.150, 0.310])       # the fists at rest, in the trunk's space
HIP_R, HIP_L = np.array([-0.180, 0.010, Z_HIP]), np.array([0.180, 0.010, Z_HIP])
TH, SH = 0.150, 0.140
ANKLE = np.array([0.0, 0.030, 0.090])
FEET0 = ((0.225, -0.105, 0.0, 12.0, 0.0), (-0.225, 0.045, 0.0, -14.0, 0.0))          # left (+X), right: x, y, z, toe-out, pitch
ROOT_Y = 0.020
M_W, M_H, M_Z, M_T = 0.470, 0.400, 0.462, 0.060       # the furnace mouth: width, height, its sill, the collar round it
FIRE_Y = -0.352

# --- the hips (P): a pot of cast iron, an ash plate hanging in front
part("pelvis", tube([(0.255, 0.170, 0.150, 0, 0.0, 2.4), (0.300, 0.235, 0.190, 0, 0.0, 2.6), (0.380, 0.265, 0.215, 0, 0.0, 2.6), (0.440, 0.255, 0.205, 0, 0.0, 2.6)], 32, 2), "P", "black", bias=-0.06)
part("ash", slab((0.200, 0.050, 0.150), 0.016, bot=(0.70, 1.0)), "P", "iron", at=(0.0, -0.222, 0.318), bias=-0.02, caster=False)
# --- the lower shell (Bb): it carries the furnace door
BELLY = hull([(0.395, 0.290, -0.215, 0.185), (0.440, 0.330, -0.245, 0.210), (0.550, 0.390, -0.275, 0.250), (0.680, 0.440, -0.300, 0.295),
              (0.800, 0.475, -0.312, 0.325), (0.870, 0.475, -0.305, 0.330)])
part("belly", BELLY, "Bb", "iron", spec=5.0,
     seams=lambda P: np.where(P[:, 2] < 0.600, 0 + np.digitize(ang(P, 0.0), [-148, -100, 100, 148]), 10 + np.digitize(ang(P, 0.0), [-125, -58, 58, 125])))
part("belt", hull([(0.392, 0.306, -0.232, 0.200), (0.400, 0.322, -0.246, 0.214), (0.440, 0.350, -0.264, 0.230), (0.452, 0.340, -0.256, 0.222)], sub=1), "Bb", "black", bias=0.04, spec=0, edge=False)
part("hearth", arch_plate(M_W - 0.004, M_H, M_Z, -0.250, FIRE_Y), "Bb", "fire", caster=False, edge=False, wear=0)
part("lip", arch_frame(M_W, M_H, M_Z, 0.026, -0.270, FIRE_Y - 0.012, 0.006), "Bb", "black", caster=False, bias=-0.05)
# --- the door (Dr, hinged at its sill): the collar and three bars
part("collar", arch_frame(M_W, M_H, M_Z, M_T, -0.280, -0.425, 0.013), "Dr", "black", bias=0.05)
for _j, _x in enumerate((-0.115, 0.0, 0.115)):
    _top = M_Z + M_H - 0.72 * (M_W / 2) * (1 - math.sqrt(1 - (_x / (M_W / 2)) ** 2)) + 0.01
    part(f"bar{_j}", moved(cyl(0.029, 0.029, M_Z - 0.01, _top, 0, 10), _x, -0.392, 0.0), "Dr", "black", bias=-0.10, caster=False, blk="bars", spec=0)
part("latch", slab((0.050, 0.040, 0.075), 0.010), "Dr", "iron", at=(M_W / 2 + M_T * 0.55, -0.435, M_Z + 0.165), caster=False)
part("hinge", moved(cyl(0.030, 0.030, -0.110, 0.110, 0.008, 12), 0, 0, 0, rot("y", 90)), "Bb", "iron", at=(0.0, -0.350, M_Z - M_T - 0.004), caster=False)
# --- the yoke (By): the hunched top of the boiler
YOKE = hull([(0.775, 0.490, -0.325, 0.335), (0.830, 0.512, -0.342, 0.365), (0.930, 0.520, -0.342, 0.400), (1.010, 0.508, -0.318, 0.408),
             (1.052, 0.482, -0.275, 0.392), (1.098, 0.410, -0.170, 0.325), (1.112, 0.320, -0.080, 0.250)], sub=2, n=4.4)
part("yoke", YOKE, "By", "iron", spec=5.0,
     seams=lambda P: np.where(P[:, 2] > 1.052, 0, 10 + np.digitize(ang(P, 0.0), [-118, -62, 62, 118])))
part("yband", hull([(0.758, 0.492, -0.330, 0.338), (0.768, 0.512, -0.346, 0.356), (0.812, 0.530, -0.358, 0.376), (0.822, 0.520, -0.350, 0.368)], sub=1, n=4.4), "By", "black", bias=0.04)
for _n, _s in (("r", -1), ("l", 1)):
    part(f"pec_{_n}", slab((0.300, 0.060, 0.165), 0.018, bot=(0.82, 1.0)), "By", "iron", at=(0.300 * _s, -0.338, 0.918), turn=rot("z", 9.0 * _s) @ rot("x", -8.0), bias=0.03, caster=False)
_pr = [(-0.355, 0.86), (-0.325, 1.000), (-0.275, 1.058), (-0.165, 1.108), (-0.070, 1.124), (0.250, 1.124), (0.335, 1.104), (0.402, 1.058), (0.420, 1.000), (0.415, 0.930)]
part("strap", loft([[(x, y, z), (-x, y, z), (-x, y + 0.02 * (1 if y > 0.3 else -1 if y < -0.2 else 0), z + 0.012), (x, y + 0.02 * (1 if y > 0.3 else -1 if y < -0.2 else 0), z + 0.012)] for x in (0.062,) for y, z in _pr]), "By", "black", bias=-0.03, caster=False)
# the vents: two square chimneys of cast iron, open at the top; what glows in them is painted
VENT_R = rot("y", -7.0)
for _n, _s in (("r", -1), ("l", 1)):
    _sq = lambda z, x, y: ring(z, x, y, 0, 0, 7.0, 24)
    _R, _at = rot("y", 7.0 * _s), (0.350 * _s, -0.070, 1.055)
    part(f"vent_{_n}", loft([_sq(-0.04, 0.106, 0.098), _sq(0.050, 0.106, 0.098), _sq(0.056, 0.122, 0.114), _sq(0.090, 0.122, 0.114), _sq(0.100, 0.112, 0.104),
                             _sq(0.100, 0.084, 0.076), _sq(0.070, 0.080, 0.072)], (True, False)), "By", "black", at=_at, turn=_R, bias=0.02)
    part(f"grate_{_n}", loft([_sq(0.060, 0.080, 0.072), _sq(0.074, 0.080, 0.072)]), "By", "vent", at=_at, turn=_R, caster=False, edge=False, wear=0, blk=f"vent_{_n}",
         paint=("vent", np.array(_at), _R))
# two stub chimneys at the back
for _n, _s in (("r", -1), ("l", 1)):
    _R, _at = ypr(0.0, -20.0, 8.0 * _s), (0.175 * _s, 0.270, 1.040)
    part(f"stack_{_n}", lathe([(-0.03, 0.084), (0.150, 0.070)], 18), "By", "iron", at=_at, turn=_R, spec=9.0, bias=-0.02)
    part(f"stackrim_{_n}", loft([ring(z, r, r, 0, 0, 2, 18) for z, r in ((0.128, 0.076), (0.136, 0.090), (0.176, 0.090), (0.184, 0.082), (0.184, 0.060), (0.155, 0.057))], (True, False)), "By", "black", at=_at, turn=_R, bias=0.04)
    part(f"stackmouth_{_n}", cyl(0.058, 0.058, 0.142, 0.156, 0, 16), "By", "vent", at=_at, turn=_R, caster=False, edge=False, wear=0, blk=f"stackrim_{_n}",
         paint=("stack", np.array(_at), _R))
# the boiler plate on its back
BP_C, BP_R = np.array([0.0, 0.425, 0.790]), ypr(0.0, 0.0, 0.0) @ rot("x", -86.0)       # its local +Z points out of the back
part("bp_rim", loft([ring(z, r, r, 0, 0, 2, 36) for z, r in ((-0.12, 0.222), (0.028, 0.232), (0.040, 0.222), (0.040, 0.186), (0.022, 0.182))], (True, False)), "By", "black", at=BP_C, turn=BP_R, bias=0.05)
part("bp", cyl(0.184, 0.176, 0.0, 0.034, 0, 36), "By", "iron", at=BP_C, turn=BP_R, caster=False, paint=("slots", BP_C, BP_R))
part("bp_hub", lathe([(0.030, 0.062), (0.052, 0.058), (0.064, 0.040)], 18), "By", "black", at=BP_C, turn=BP_R, caster=False, bias=0.05)
# --- the head (H): a riveted pot, a brow in a V, a black gap with the eyes in it, a jaw
part("skull", tube([(-0.055, 0.112, 0.104, 0, -0.006, 3.4), (0.000, 0.142, 0.132, 0, 0, 3.8), (0.100, 0.138, 0.132, 0, 0, 3.8), (0.172, 0.112, 0.112, 0, 0, 3.6), (0.186, 0.092, 0.092, 0, 0, 3.4)], 32, 1),
     "H", "iron", bias=0.02, spec=0)
part("gap", slab((0.290, 0.080, 0.078), 0.012), "H", "core", at=(0.0, -0.102, 0.050), caster=False, edge=False)
for _n, _s in (("r", -1), ("l", 1)):
    part(f"brow_{_n}", slab((0.142, 0.080, 0.050), 0.014), "H", "iron", at=(0.063 * _s, -0.138, 0.096), turn=rot("y", -15.0 * _s) @ rot("z", 10.0 * _s), blk="brow", bias=0.10)
    part(f"eye_{_n}", merge(moved(slab((0.078, 0.012, 0.030), 0.004), 0.066 * _s, -0.145, 0.057, rot("y", -17.0 * _s)),
                            moved(slab((0.012, 0.052, 0.026), 0.004), 0.146 * _s, -0.112, 0.066, rot("x", 10.0))), "H", "eye", caster=False, edge=False, wear=0)
part("jaw", slab((0.212, 0.130, 0.085), 0.020, bot=(0.78, 0.86)), "H", "black", at=(0.0, -0.092, -0.030), bias=0.04)
part("crest", slab((0.060, 0.200, 0.030), 0.010), "H", "black", at=(0.0, 0.000, 0.190), caster=False, bias=0.05)
# --- the arms: a drum on its side at the shoulder (SR / SL), a sleeve and a bright rod, a hinge, a banded drum, a fist like an anvil
SIDE = rot("y", 90.0)            # a turned piece laid along X
for _n, _s, _k in (("r", -1, 1.0), ("l", 1, 0.97)):
    SM = "S" + _n.upper()
    part(f"drum_{_n}", moved(lathe([(-0.120, 0.196 * _k), (0.090, 0.202 * _k)], 28), 0.030 * _s, 0, 0, SIDE), SM, "iron", spec=8.0, bias=0.02)
    part(f"drumrim_{_n}", moved(cyl(0.216 * _k, 0.216 * _k, -0.030, 0.030, 0.012, 28), 0.120 * _s, 0, 0, SIDE), SM, "black", bias=0.05)
    part(f"drumcap_{_n}", moved(lathe([(-0.02, 0.182 * _k), (0.012, 0.176 * _k), (0.030, 0.130 * _k), (0.036, 0.060)], 28) if _s > 0 else
                               lathe([(-0.036, 0.060), (-0.030, 0.130 * _k), (-0.012, 0.176 * _k), (0.02, 0.182 * _k)], 28), 0.148 * _s, 0, 0, SIDE), SM, "iron", caster=False)
    part(f"drumnut_{_n}", moved(cyl(0.050, 0.050, -0.018, 0.018, 0.008, 6), 0.186 * _s, 0, 0, SIDE), SM, "black", caster=False, bias=0.08)
    # the guard: a bent plate over the drum, flaring outwards, with a heavy lip
    _arc = lambda x0, r0, x1, r1, th, a0, a1, n=12: loft([[((x0 if q_ in (0, 1) else x1) * _s, -math.sin(math.radians(a)) * r, math.cos(math.radians(a)) * r)
                                                          for q_, r in enumerate((r0, r0 + th, r1 + th, r1))] for a in np.linspace(a0, a1, n)])
    part(f"guard_{_n}", _arc(-0.110, 0.196 * _k, 0.215, 0.262 * _k, 0.034, -66, 66), SM, "iron", at=(0.0, -0.004, 0.0), bias=0.05, blk=f"guard_{_n}")
    part(f"guardlip_{_n}", _arc(0.196, 0.250 * _k, 0.236, 0.258 * _k, 0.056, -70, 70), SM, "black", at=(0.0, -0.004, 0.0), bias=0.04)
    part(f"sleeve_{_n}", lathe([(-0.235, 0.088), (-0.225, 0.102), (-0.195, 0.102), (-0.188, 0.090), (-0.060, 0.092)], 18), f"ua_{_n}", "black", spec=0)
    part(f"rod_{_n}", cyl(0.055, 0.055, -0.315, -0.075, 0, 16), f"ro_{_n}", "steel", spec=10.0, caster=False)
    part(f"hinge_{_n}", moved(cyl(0.068, 0.068, -0.112, 0.112, 0.012, 18), 0, 0, 0, SIDE), f"fa_{_n}", "black", bias=-0.10)
    part(f"fore_{_n}", lathe([(-0.205, 0.120 * _k), (-0.180, 0.146 * _k), (-0.120, 0.160 * _k), (-0.040, 0.152 * _k), (0.030, 0.122 * _k), (0.052, 0.088 * _k)], 26, 2.3, 2), f"fa_{_n}", "iron", spec=8.0, bias=0.02)
    part(f"fband_{_n}", lathe([(-0.146, 0.158 * _k), (-0.140, 0.170 * _k), (-0.092, 0.170 * _k), (-0.086, 0.160 * _k)], 26, 2.3), f"fa_{_n}", "black", bias=0.04, caster=False)
    # the fist, closed
    _f, _z = f"fist_{_n}", -FA - FIST
    part(f"cuff_{_n}", lathe([(-0.262, 0.112), (-0.252, 0.128), (-0.216, 0.128), (-0.206, 0.112)], 22, 2.4), f"fa_{_n}", "black", bias=0.02, caster=False)
    part(f"palm_{_n}", tube([(_z - 0.124, 0.124 * _k, 0.116 * _k, 0, 0.022, 3.8), (_z - 0.106, 0.162 * _k, 0.152 * _k, 0, 0.018, 4.4), (_z + 0.052, 0.170 * _k, 0.158 * _k, 0, 0.014, 4.4), (_z + 0.094, 0.138 * _k, 0.130 * _k, 0, 0.012, 3.6)], 32, 1),
         f"fa_{_n}", "iron", bias=0.03, show=_f)
    part(f"knuck_{_n}", slab((0.350 * _k, 0.120, 0.096), 0.026), f"fa_{_n}", "iron", at=(0.0, -0.118, _z + 0.042), bias=0.06, show=_f)
    for _j in range(4):
        part(f"fing{_j}_{_n}", slab((0.082 * _k, 0.108, 0.130), 0.020), f"fa_{_n}", "iron", at=((_j - 1.5) * 0.085 * _k, -0.126, _z - 0.066), bias=0.03, show=_f)
    part(f"thumb_{_n}", slab((0.068, 0.170, 0.074), 0.020), f"fa_{_n}", "iron", at=(-0.176 * _s * _k, -0.076, _z - 0.032), turn=rot("x", 14.0), bias=0.02, show=_f)
    # the hand, open (only at the gate): the palm on Op, the fingers on Of and Ot
    _o = f"open_{_n}"
    part(f"opalm_{_n}", slab((0.262, 0.100, 0.200), 0.030, bot=(1.0, 0.95), top=(0.72, 1.0)), f"Op_{_n}", "hot", at=(0.0, 0.0, -0.100), show=_o, wear=0, edge=False)
    for _j in range(4):
        _l = (0.092, 0.104, 0.104, 0.090)[_j]
        part(f"of{_j}_{_n}", slab((0.060, 0.072, _l), 0.016), f"Of_{_n}", "hot", at=((_j - 1.5) * 0.067, 0.0, -_l / 2 + 0.010), show=_o, wear=0, edge=False, blk=f"of{_j}_{_n}")
        part(f"ot{_j}_{_n}", slab((0.056, 0.066, _l), 0.018, bot=(0.80, 0.80)), f"Ot_{_n}", "hot", at=((_j - 1.5) * 0.067, 0.0, -_l / 2 + 0.014), show=_o, wear=0, edge=False, blk=f"of{_j}_{_n}")
    part(f"othumb_{_n}", slab((0.066, 0.070, 0.150), 0.018, bot=(0.80, 0.80)), f"Op_{_n}", "hot", at=(-0.160 * _s, -0.030, -0.110), turn=rot("y", 24.0 * -_s), show=f"othumb_{_n}", wear=0, edge=False)
# --- the legs: short columns
for _n, _s in (("r", -1), ("l", 1)):
    part(f"th_{_n}", lathe([(-0.160, 0.112), (-0.020, 0.122), (0.060, 0.112)], 22, 2.2), f"th_{_n}", "iron", bias=-0.06, spec=0)
    part(f"knee_{_n}", superellipsoid(0.200, 0.130, 0.150, 0.8, 0.8, 18, 10, (0.0, -0.088, 0.004)), f"sh_{_n}", "black", bias=0.06, caster=False)
    part(f"sh_{_n}", lathe([(-0.130, 0.138), (-0.030, 0.134), (0.040, 0.122)], 24, 2.6, 1), f"sh_{_n}", "iron", bias=-0.04, spec=8.0)
    part(f"shband_{_n}", lathe([(-0.118, 0.140), (-0.112, 0.152), (-0.076, 0.152), (-0.070, 0.140)], 24, 2.6), f"sh_{_n}", "black", bias=0.02, caster=False)
    part(f"foot_{_n}", tube([(0.000, 0.150, 0.186, 0, -0.012, 4.6), (0.012, 0.160, 0.196, 0, -0.012, 4.6), (0.058, 0.160, 0.196, 0, -0.012, 4.6), (0.090, 0.138, 0.160, 0, 0.004, 4.2)], 32, 1), f"foot_{_n}", "iron", bias=-0.04)
    part(f"sole_{_n}", slab((0.346, 0.410, 0.040), 0.012), f"foot_{_n}", "black", at=(0.0, -0.014, 0.020), bias=0.02, caster=False)
    part(f"toe_{_n}", slab((0.290, 0.110, 0.078), 0.022), f"foot_{_n}", "black", at=(0.0, -0.176, 0.041), bias=0.05, caster=False)
# --- the deep of the joints
part("j_neck", superellipsoid(0.26, 0.24, 0.14, 1, 1, 14, 8, (0.0, -0.245, 0.975)), "By", "core", caster=False, edge=False)
part("j_waist", superellipsoid(0.48, 0.38, 0.14, 1, 1, 18, 8, (0.0, 0.0, 0.420)), "P", "core", caster=False, edge=False)
# --- what is only there now and then: fire that leaps out, drops of molten gate, coals
def fire(tag, base, items):
    for _i, (path, r) in enumerate(items):
        g, a = tongue(path, r * (0.80 if tag[0] == "m" else 1.0))           # out of the mouth: thin enough to leave the bars in sight
        part(f"{tag}{_i}", g, base, "flame", show=tag, caster=False, edge=False, wear=0, attr=a, blk="flame", crease=80)


_y = -0.42
fire("mA", "Bb", [([(-0.165, _y + .06, 0.480), (-0.180, _y - .05, 0.520), (-0.225, _y - .10, 0.660), (-0.190, _y - .10, 0.800), (-0.235, _y - .08, 0.920)], 0.066),
                  ([(-0.055, _y + .06, 0.500), (-0.055, _y - .06, 0.560), (-0.020, _y - .12, 0.740), (-0.075, _y - .13, 0.900), (-0.040, _y - .10, 1.050)], 0.076),
                  ([(0.055, _y + .06, 0.480), (0.060, _y - .05, 0.510), (0.090, _y - .10, 0.640), (0.055, _y - .11, 0.770), (0.085, _y - .09, 0.880)], 0.070),
                  ([(0.165, _y + .06, 0.490), (0.185, _y - .05, 0.540), (0.205, _y - .10, 0.700), (0.260, _y - .10, 0.840), (0.225, _y - .08, 0.980)], 0.068)])
fire("mB", "Bb", [([(-0.165, _y + .06, 0.490), (-0.185, _y - .05, 0.540), (-0.200, _y - .10, 0.700), (-0.265, _y - .10, 0.850), (-0.230, _y - .08, 0.990)], 0.069),
                  ([(-0.055, _y + .06, 0.480), (-0.060, _y - .05, 0.510), (-0.090, _y - .10, 0.640), (-0.050, _y - .11, 0.780), (-0.090, _y - .09, 0.890)], 0.070),
                  ([(0.055, _y + .06, 0.500), (0.055, _y - .06, 0.560), (0.025, _y - .12, 0.740), (0.085, _y - .13, 0.910), (0.040, _y - .10, 1.060)], 0.076),
                  ([(0.165, _y + .06, 0.480), (0.180, _y - .05, 0.520), (0.230, _y - .10, 0.660), (0.190, _y - .10, 0.790), (0.240, _y - .08, 0.910)], 0.065)])
for _t, _h in (("vA", (0.27, 0.18, 1)), ("vB", (0.19, 0.28, -1)), ("v1", (0.13, 0.085, 1))):
    _items = []
    for _s in (-1, 1):
        for _q, (_dx, _hh) in enumerate(((-0.034, _h[0]), (0.036, _h[1]))):
            _bx, _sw = (0.345 + 0.008) * _s + _dx, 0.022 * _h[2] * (1 if _q else -1)
            _items.append(([(_bx, -0.095, 1.105), (_bx + _sw, -0.095, 1.120 + _hh * 0.36), (_bx - _sw * 0.6, -0.090, 1.120 + _hh * 0.72), (_bx + _sw * 0.9, -0.085, 1.120 + _hh)], 0.056 if _hh > 0.15 else 0.046))
    fire(_t, "By", _items)
# six drops of the molten gate: on the head, the yoke and the shoulders
for _i, (_m, _p) in enumerate((("H", (-0.082, -0.080, 0.165)), ("H", (0.128, -0.050, 0.120)), ("By", (-0.200, -0.260, 1.050)), ("By", (0.235, -0.300, 1.010)), ("SR", (-0.120, -0.150, 0.215)), ("SL", (0.120, -0.165, 0.205)))):
    part(f"drop{_i}", lathe([(-0.092, 0.010), (-0.070, 0.036), (-0.030, 0.042), (0.020, 0.030), (0.080 if _i % 2 else 0.050, 0.012)], 12, 2.0, 2), _m, "hot", at=_p, show="drops", caster=False, edge=False, wear=0)
# the coals that spill out as it dies: (x, y on the ground, size, how long one glows)
COALS = [(-0.340, -0.500, 0.088, 1), (-0.030, -0.735, 0.100, 3), (0.370, -0.470, 0.070, 0), (-0.140, -0.810, 0.058, 1), (0.155, -0.790, 0.086, 2), (-0.430, -0.590, 0.060, 2),
         (0.430, -0.640, 0.082, 1), (-0.265, -0.715, 0.092, 0), (0.305, -0.770, 0.056, 3), (0.070, -0.470, 0.074, 3), (-0.110, -0.560, 0.062, 1)]
COAL_UP = {9: 0.085, 10: 0.075}         # these two lie on the fallen door
def poly_geo(polys):
    V, F = [], []
    for lp in polys:
        F.append(tuple(range(len(V), len(V) + len(lp))))
        V += [tuple(p) for p in lp]
    return V, F


for _i, (_x, _y_, _sz, _g) in enumerate(COALS):
    part(f"coal{_i}", poly_geo(hewn((_sz * 1.15, _sz, _sz * 0.9), 300 + _i, chip=0.24, edge=1.0, corner=1.0)), f"C{_i}", "coal", show="coals", caster=False, crease=10, wear=0, bias=0.10)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
_off = 0
for _p in PARTS:
    _p["off"] = _off
    _off += len(_p["V"])
NV_ALL = _off
TRIS = np.concatenate([p["F"] + p["off"] for p in PARTS])
T_PART = np.concatenate([np.full(len(p["F"]), i) for i, p in enumerate(PARTS)])
T_N = np.concatenate([p["N"] for p in PARTS])
REST = np.concatenate([p["V"] for p in PARTS])
V_ATTR = np.concatenate([p["attr"] for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith(("foot_", "toe_", "sole_"))) for p in PARTS])
P_REG = np.array([p["reg"] for p in PARTS])
P_BIAS = np.array([p["bias"] - (0.05 if p["reg"] == RI["black"] else 0.0) for p in PARTS])
P_SPEC = np.array([math.cos(math.radians(p["spec"])) if p["spec"] > 0 else 2.0 for p in PARTS])
P_LOW = np.array([-0.08 if p["m"] in ("P", "Bb") or p["m"].startswith(("th_", "sh_", "foot_")) else 0.0 for p in PARTS])      # darker below: its own bulk stands over it
P_CAST = np.array([p["caster"] for p in PARTS])
P_WEAR = np.array([p["wear"] for p in PARTS])
P_EDGE = np.array([p["edge"] for p in PARTS])
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
BLK_FLAME = _blks.index("flame")
SHOWS = sorted({p["show"] for p in PARTS if p["show"]})

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 88.0, 140.0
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


SINK = {}                    # what seats the hulk (its door, its coals) on the ground row: measured per view


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # the hips (and all above them)
        yaw=0.0, pitch=0.0, roll=0.0,                                # the trunk, about the waist
        bel=0, yoke=0, sho=0, h_up=0,                                # the lower shell, the yoke, the arms, the head: whole px on top of that
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0,
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=None,          # the fists: in the trunk's space, or (_w) on the ground's
        open_r=None, open_l=None,                                    # an open hand: dict(q its middle, f where its fingers point, n where its palm looks, c1, c2 the curl)
        pole_r=(0.60, 0.70, -0.15), pole_l=(0.60, 0.70, -0.15),      # where the elbows point (+x = outwards)
        feet=FEET0, knee_r=None, knee_l=None,
        door=0.0, fire=2.0, vent=1, eyes=2, knu=2, back=2, show=(), coal=None,        # the door 0 shut .. 1 on the floor; the lights
        floor=0, sink=0.0, dull=0.0, behind=0.0, wall=False, dark=0, embers=0, heat=0, dead=0,
        ext=0.0)                                  # how far the right arm's piston is shot out


# ---- the walk: the left foot is put down in front on frame 0, the right on 4; the mass drops on to it a frame later.
DUTY = 0.625
STRIDE = (FEET0[1][1] - FEET0[0][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[0][1] + STRIDE / 2
W_BOB = [1, -3, -2, 1, 1, -3, -2, 1]                 # px
W_SHO = [0, 1, -1, -1, 0, 1, -1, -1]                 # the arms follow late
W_YOKE = [0, 0, -1, 0, 0, 0, -1, 0]
STEP_UP = 0.080


def foot_path(p, x, toe, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and put down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 100.0 * lift * math.sin(math.pi * t) * (1 - 1.8 * t))


# ---- the attack: the right arm goes up over the head and the fist comes straight down in front, like a hammer.
SLAM_AT = np.array([-0.080, -0.520, 0.182])
SLAM_FLOOR = 4                            # px below the feet's row that the blow may reach (the last row of the cell stays empty)
ATT = [
    None,
    # 1 the fist swings out and up in front, the trunk leans away from it
    dict(b=(-2, 0.010), pitch=-3, yaw=-7, roll=2, h=(5, -2, 0), hr=(-0.530, -0.420, 0.800), pole_r=(0.7, 0.7, -0.6), hl=(0.630, -0.180, 0.330), fire=1.6, vent=1, eyes=2),
    # 2 the top of it: the fist over its head, the elbow out
    dict(b=(-7, 0.030), pitch=-8, yaw=-9, roll=4, h=(6, 2, -2), hr=(-0.205, -0.050, 1.450), pole_r=(1.0, -0.15, 0.0), hl=(0.625, -0.230, 0.350), fire=2.4, vent=2, eyes=3),
    # 3 THE BLOW
    dict(b=(-13, 0.034), bx=0.050, pitch=19, yaw=5, roll=-6, h=(-7, -14, 4), hr_w=SLAM_AT, ext=0.150, pole_r=(0.35, 0.9, 0.5), hl_w=(0.625, -0.010, 0.350), fire=4.0, vent=3, eyes=3, knu=3, show=("vA",)),
    # 4 held: it settles a pixel
    dict(b=(-14, 0.036), bx=0.050, pitch=20, yaw=5, roll=-6, h=(-7, -14, 4), hr_w=SLAM_AT, ext=0.150, pole_r=(0.35, 0.9, 0.5), hl_w=(0.625, 0.000, 0.340), fire=3.4, vent=3, eyes=3, knu=3, show=("v1",)),
    # 5 it heaves itself up, the fist comes off the ground
    dict(b=(-6, 0.014), pitch=10, yaw=5, roll=-4, h=(-4, -7, 2), hr=(-0.470, -0.470, 0.410), ext=0.050, pole_r=(0.6, 0.8, 0.0), hl_w=(0.620, -0.040, 0.345), fire=2.8, vent=2, eyes=2, knu=2),
    dict(b=(-2, 0.004), pitch=4, yaw=2, roll=-1, h=(-1, -1, 0), hr=(-0.580, -0.330, 0.370), hl=(0.630, -0.120, 0.325), fire=2.3, vent=1),
    None,     # 7 = the still, exactly
]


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


# ---- the death: the fire chokes, its knees go, the door falls open, the coals roll out and go dark
KN = dict(feet=((0.230, 0.215, 0.0, 10.0, 62.0), (-0.230, 0.235, 0.0, -12.0, 62.0)), knee_r=(0.1, -1.0, -0.25), knee_l=(0.1, -1.0, -0.25))
D_POSE = [
    None,
    dict(b=(-1, 0.020), pitch=-6, roll=3, h=(0, -8, 3), hr=(-0.640, -0.170, 0.350), hl=(0.650, -0.100, 0.330), fire=1.4, vent=1, eyes=2, knu=1),
    dict(b=(-11, 0.020), pitch=7, roll=-2, h=(0, 10, -4), hr=(-0.620, -0.230, 0.350), hl=(0.630, -0.170, 0.330), fire=0.9, vent=0, eyes=1, knu=0, back=1),
    dict(KN, bz=-0.190, by=0.060, pitch=8, roll=-4, h=(0, 20, -8), hr_w=(-0.600, -0.230, 0.140), hl_w=(0.610, -0.170, 0.140), fire=0.7, vent=0, eyes=1, knu=0, back=1),
    dict(KN, bz=-0.225, bx=0.012, by=0.085, pitch=12, roll=-6, h=(0, 26, -10), hr_w=(-0.590, -0.270, 0.120), hl_w=(0.610, -0.210, 0.120), fire=0.6, vent=0, eyes=0, knu=0, back=0, door=0.50, coal=0, show=("coals",)),
    dict(KN, bz=-0.255, bx=0.028, by=0.100, pitch=22, roll=-8, h=(0, 26, -12), hr_w=(-0.520, -0.340, 0.110), hl_w=(0.610, -0.250, 0.110), pole_r=(-0.10, 1.0, 0.3), fire=0.4, vent=0, eyes=0, knu=0, back=0, door=1.0, coal=1, show=("coals",), dead=1),
    dict(KN, bz=-0.262, bx=0.028, by=0.100, pitch=25, roll=-8, h=(0, 26, -12), hr_w=(-0.515, -0.350, 0.110), hl_w=(0.610, -0.260, 0.110), pole_r=(-0.10, 1.0, 0.3), fire=0.2, vent=0, eyes=0, knu=0, back=0, door=1.0, coal=2, show=("coals",), dead=2),
]
D_DULL = (0.0, 0.0, 0.03, 0.07, 0.14, 0.05, 0.05)
D_SINK = (0.0, 0.0, 0.15, 0.55, 1.0, 1.0, 1.0)

GATE_N = 16
BEHIND = [26, 22, 20, 18, 14, 8] + [0] * 10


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
    for n_, v in k.items():
        assert n_ in C, n_
        C[n_] = np.array(v, dtype=float) if n_ in ("hr", "hl", "hr_w", "hl_w", "pole_r", "pole_l") else v
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % (GATE_N if anim == "gate" else FRAMES)
    ph = 2 * math.pi * f / FRAMES
    s = math.sin(ph)
    if anim == "idle":
        C.update(yoke=[0, 0, 1, 2, 2, 2, 1, 0][f], bel=[0, 0, 0, 1, 1, 1, 0, 0][f], sho=[0, 0, 0, 1, 2, 2, 1, 0][f], h_up=[0, 0, 1, 1, 2, 2, 1, 0][f],
                 fire=2.0 + 0.25 * s, vent=[1, 1, 1, 1, 2, 3, 3, 2][f], embers=f)
    elif anim == "walk":
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3], STEP_UP)              # the left foot lands on 0
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], STEP_UP)        # the right on 4
        sw = math.cos(ph - 0.7)
        C.update(b=(0.036 * math.sin(ph - 0.25), 0.0, px_up(W_BOB[f])), p_roll=3.4 * math.sin(ph - 0.25), p_yaw=3.0 * s, yaw=-5.0 * s, h_yaw=2.0 * s,
                 h_roll=-3.2 * math.sin(ph - 0.25), sho=W_SHO[f], yoke=W_YOKE[f], fire=2.0 + 0.2 * math.cos(2 * ph), vent=[1, 2, 2, 1, 1, 2, 2, 1][f],
                 hr=HR0 + (0.0, -0.085 * sw, 0.012 * (1 + sw)), hl=HL0 + (0.0, 0.085 * sw, 0.012 * (1 - sw)), feet=(fl, fr))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        spec_to(C, ATT[f])
        C["floor"] = SLAM_FLOOR
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        i = min(f, 6)
        spec_to(C, D_POSE[i])
        C.update(dull=D_DULL[i], sink=D_SINK[i], floor=0 if i < 3 else 4)
    elif anim == "gate":
        gate(C, f)
    return C


def gate(C, f):
    """The entrance, facing s: 0-5 behind the wall (the ground point stands `behind` px back), 6-15 outside."""
    b = BEHIND[f]
    C.update(behind=b / S_PX, floor=4, wall=f <= 5)
    yw = WALL_Y() - ROOT_Y - b / S_PX                      # the wall, in the Golem's own ground space

    def q(x, h, out):                                      # a point x px beside the middle, h px above the anchor row, `out` px before the wall
        return np.array([x / S_PX, yw - out / S_PX, (h + 0.5 * out) / (S_PX * math.cos(ELEV))])

    if f == 0:             # stooped, in the dark
        spec_to(C, dict(bz=-0.180, by=0.100, pitch=22, h=(0, -26, 0), hr_w=(-0.440, -0.230, 0.150), hl_w=(0.440, -0.230, 0.150), pole_r=(1, .5, .3), pole_l=(1, .5, .3), fire=1.5, vent=0, eyes=3, knu=0, dark=4))
    elif f == 1:           # both palms come up, glowing
        P_ = dict(f=(0.0, -0.10, 1.0), n=(0.0, -1.0, 0.0), c1=5, c2=10, thumb=True)
        spec_to(C, dict(bz=-0.200, by=0.100, pitch=22, h=(0, -26, 0), open_r=dict(P_, q=q(-21, 29, -3)), open_l=dict(P_, q=q(21, 29, -3)), pole_r=(1, .3, -.4), pole_l=(1, .3, -.4), fire=1.8, vent=0, eyes=3, knu=0, dark=4, heat=1))
    elif f in (2, 3, 4):   # the fingers come through, hook round the edges and pull
        x, h, z, p, dk, fi = ((8, 40, -0.120, 24, 3, 2.2), (18, 41, -0.110, 21, 2, 2.8), (36, 43, -0.080, 22, 1, 3.6))[f - 2]
        g = lambda sg: dict(q=q(sg * x, h, (4, 5, 6)[f - 2]), f=(0.0, -1.0, 0.0), n=(sg * 1.0, 0.0, 0.0), c1=(26, 40, 44)[f - 2], c2=(34, 52, 56)[f - 2])
        spec_to(C, dict(bz=z, by=(0.09, 0.09, 0.03)[f - 2], pitch=p, roll=(0, -2, 2)[f - 2], h=(0, (-26, -20, -34)[f - 2], 0), open_r=g(-1), open_l=g(1), pole_r=(1, .3, -.1), pole_l=(1, .3, -.1),
                        fire=fi, vent=(0, 1, 2)[f - 2], eyes=3, knu=0, dark=dk, heat=2))
    elif f == 5:           # the shoulders force their way, the right fist outside on the floor
        spec_to(C, dict(bz=-0.125, by=-0.020, pitch=26, yaw=12, roll=-6, h=(-10, -32, 5), hr_w=(-0.360, yw - 0.170, 0.130), pole_r=(0.9, .6, .3), pole_l=(1, .3, -.1),
                        open_l=dict(q=q(41, 47, 5), f=(0.0, -1.0, 0.0), n=(1.0, 0.0, 0.0), c1=44, c2=56), feet=((0.225, -0.060, 0.0, 12.0, 0.0), (-0.225, 0.120, 0.0, -14.0, 0.0)), fire=3.0, vent=2, eyes=3, knu=2, dark=0, heat=1))
    elif f == 6:           # the first foot outside, hunched, half out
        spec_to(C, dict(bz=-0.100, by=-0.010, pitch=21, yaw=6, roll=-5, h=(-5, -25, 4), hr_w=(-0.430, -0.470, 0.130), hl_w=(0.600, -0.130, 0.380), pole_r=(0.9, .6, .3),
                        feet=((0.225, -0.150, 0.0, 12.0, 0.0), (-0.225, 0.160, 0.0, -14.0, 14.0)), fire=2.6, vent=2, eyes=3, show=("drops",), heat=2))
    elif f == 7:           # out, low, both fists on the floor
        spec_to(C, dict(bz=-0.120, by=0.000, pitch=20, h=(0, -18, 0), hr_w=(-0.460, -0.450, 0.130), hl_w=(0.460, -0.420, 0.130), pole_r=(0.9, .6, .3), pole_l=(0.9, .6, .3), fire=2.2, vent=2, eyes=2, show=("drops",), heat=2))
    elif f == 8:           # it heaves itself up
        spec_to(C, dict(bz=-0.065, by=0.000, pitch=13, h=(0, -11, 0), hr_w=(-0.530, -0.390, 0.210), hl_w=(0.540, -0.340, 0.210), pole_r=(0.8, .6, .1), pole_l=(0.8, .6, .1), fire=2.0, vent=1, eyes=2, show=("drops",), heat=2))
    elif f == 9:           # standing, leaning forward, about to walk
        spec_to(C, dict(bz=-0.015, by=0.000, pitch=6, h=(0, -5, 0), hr=(-0.600, -0.250, 0.340), hl=(0.600, -0.200, 0.325), fire=2.0, vent=1, eyes=2, show=("drops",), heat=2))
    elif f == 10:          # it stops: feet wide, arms drawn in, the fire low
        spec_to(C, dict(bz=-0.055, by=0.010, pitch=11, h=(0, 6, 0), hr=(-0.520, -0.330, 0.430), hl=(0.520, -0.310, 0.420), pole_r=(1, .5, 0), pole_l=(1, .5, 0),
                        feet=((0.265, -0.105, 0.0, 16.0, 0.0), (-0.265, 0.045, 0.0, -18.0, 0.0)), fire=1.0, vent=0, eyes=1, knu=1))
    elif f in (11, 12, 13, 14):
        W_ = ((0.265, -0.105, 0.0, 16.0, 0.0), (-0.265, 0.045, 0.0, -18.0, 0.0))
        if f == 11:        # it bends back, the mouth fills
            spec_to(C, dict(bz=-0.030, by=0.030, pitch=-9, h=(0, 2, 0), hr=(-0.560, -0.230, 0.450), hl=(0.560, -0.200, 0.440), pole_r=(1, .6, 0), pole_l=(1, .6, 0), feet=W_, fire=4.0, vent=2, eyes=3))
        elif f < 14:       # THE ROAR, two shapes that alternate
            k = f - 12
            spec_to(C, dict(bz=-0.020 - 0.008 * k, by=0.000, pitch=-3, h=(0, -6, 0), hr=(-0.625, -0.300, 0.560 + 0.012 * k), hl=(0.625, -0.280, 0.555 + 0.012 * k), pole_r=(0.7, .8, -.5), pole_l=(0.7, .8, -.5),
                            feet=W_, fire=5.0, vent=4, eyes=3, knu=3, show=(("mA", "vA"), ("mB", "vB"))[k]))
        else:              # the shoulders drop
            spec_to(C, dict(bz=-0.030, by=0.000, pitch=5, h=(0, -1, 0), hr=(-0.600, -0.240, 0.350), hl=(0.600, -0.170, 0.330), feet=((0.245, -0.105, 0.0, 14.0, 0.0), (-0.245, 0.045, 0.0, -16.0, 0.0)), fire=2.4, vent=2, eyes=2))


def WALL_Y():
    """The wall's plane: upright, through the ground that is drawn on the anchor's row."""
    return -(BOT_ROW - AY) / (S_PX * math.sin(ELEV))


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


def verts_of(test):
    return np.concatenate([p["V"] for p in PARTS if test(p["name"])])


FOOT_V = {n_: verts_of(lambda s, n_=n_: s in (f"foot_{n_}", f"toe_{n_}", f"sole_{n_}")) for n_ in "rl"}
FIST_V = {n_: verts_of(lambda s, n_=n_: s in (f"palm_{n_}", f"thumb_{n_}", f"knuck_{n_}") or (s.startswith("fing") and s.endswith(n_))) for n_ in "rl"}
UA_REST = {}                 # how each upper arm is turned against the trunk at rest
HINGE = np.array([0.0, -0.350, M_Z - M_T])


def raise_by(Mloc, V, ROOT, floor):
    """How far (model units, up) a foot or a fist must be raised as a whole so that nothing of it is drawn below the row it may reach."""
    P = xform(ROOT, xform(Mloc, V))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, what is lit and shown in one frame."""
    C = channels(anim, f, view_deg)
    ROOT = T((0.0, C["behind"], 0.0)) @ R4(rot("z", view_deg)) @ T((0.0, ROOT_Y, 0.0))
    show = set(C["show"])
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    up = lambda n: T((0, 0, px_up(n)))
    Bb, By, Bs = up(C["bel"]) @ B, up(C["yoke"]) @ B, up(C["sho"]) @ B
    H = T(xform(up(C["h_up"]) @ B, NECK)) @ R4(B[:3, :3] @ ypr(C["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"]))
    M = {"P": Pm, "Bb": Bb, "By": By, "H": H}
    # the door: hinged at its sill; at 1 its far end lies on the floor
    zh = float(xform(Bb, HINGE)[2])
    full = 90.0 + math.degrees(math.asin(min(max((zh - 0.045) / (M_H + 2 * M_T), -0.3), 0.9))) - (C["pitch"] + HUNCH)
    M["Dr"] = Bb @ T(HINGE) @ R4(rot("x", full * C["door"])) @ T(-HINGE)
    reach = {}
    for n_, sgn, sh0 in (("r", -1.0, SHO_R), ("l", 1.0, SHO_L)):
        sho = xform(Bs, sh0)
        pole = B[:3, :3] @ (np.array(C["pole_" + n_], dtype=float) * (sgn, 1, 1))
        O = C["open_" + n_]
        if O is None:
            show.add(f"fist_{n_}")
            Hd = xform(Bs, C["h" + n_]) if C[f"h{n_}_w"] is None else np.array(C[f"h{n_}_w"], dtype=float)
            for _ in range(2):
                ex_ = C["ext"] if n_ == "r" else 0.0
                El, Hr, p = ik2(sho, Hd, UA + ex_, FA + FIST, pole)
                Mu, Mf = limb_m(sho, El, -p), limb_m(El, Hr, -p)
                up_ = raise_by(Mf, FIST_V[n_], ROOT, C["floor"]) if AY > -1e4 else 0.0
                if up_ <= 0:
                    break
                Hd = Hr + (0.0, 0.0, up_)
            reach[n_] = Hr
            M[f"ro_{n_}"] = Mu @ T((0, 0, -ex_))
            if "--reach" in ARGV and C["knu"] == 3 and n_ == "r":
                print(f"{TAG} view {view_deg:.0f}: the fist stops {np.linalg.norm(Hr - Hd):.3f} short, its lowest point is {xform(Mf, FIST_V[n_])[:, 2].min():.3f} above the floor")
        else:
            show.add(f"open_{n_}")
            if O.get("thumb"):
                show.add(f"othumb_{n_}")
            fd = unitv(O["f"])
            El, Wr, p = ik2(sho, np.asarray(O["q"]) - fd * 0.245, UA, FA, pole)
            Mu, Mf = limb_m(sho, El, -p), limb_m(El, Wr, -p)
            Op = T(Wr + fd * 0.065) @ R4(aim((0, 0, -1), (0, -1, 0), fd, O["n"]))
            Of = Op @ T((0, 0, -0.190)) @ R4(rot("x", -O["c1"]))
            M[f"Op_{n_}"], M[f"Of_{n_}"], M[f"Ot_{n_}"] = Op, Of, Of @ T((0, 0, -0.086)) @ R4(rot("x", -O["c2"]))
            reach[n_] = xform(Op, (0, 0, -0.180))
            M[f"ro_{n_}"] = Mu
        M[f"ua_{n_}"], M[f"fa_{n_}"] = Mu, Mf
        for k_ in ("Op", "Of", "Ot"):
            M.setdefault(f"{k_}_{n_}", Mf)
        rel = B[:3, :3].T @ Mu[:3, :3]
        UA_REST.setdefault(n_, rel)
        Q = B[:3, :3] @ rel @ UA_REST[n_].T
        M["S" + n_.upper()] = T(sho) @ R4(rot_between(B[:3, :3], Q, 0.22))
    for n_, sgn, ft, hipv in (("l", 1.0, C["feet"][0], HIP_L), ("r", -1.0, C["feet"][1], HIP_R)):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        if pit > 15:               # on its toes: they stand on the floor
            Fm = T((0, 0, z - xform(Fm, FOOT_V[n_])[:, 2].min())) @ Fm
        if AY > -1e4:
            Fm = T((0.0, 0.0, raise_by(Fm, FOOT_V[n_], ROOT, C["floor"]))) @ Fm
        hip, ank = xform(Pm, hipv), xform(Fm, ANKLE)
        kp = C["knee_" + n_]
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((0.35, -1.0, 0.15) if kp is None else kp, dtype=float) * (sgn, 1, 1))
        M[f"th_{n_}"], M[f"sh_{n_}"], M[f"foot_{n_}"] = limb_m(hip, Kn, p), limb_m(Kn, An, p), Fm
    # the coals: out of the mouth, over the sill, on to the floor
    for i, (x, y, sz, g_) in enumerate(COALS):
        Rc = R4(ypr(hash1(i) * 360, hash1(i + 9) * 50 - 25, hash1(i + 5) * 50 - 25))
        Vc = PARTS[PN[f"coal{i}"]]["V"] @ Rc[:3, :3].T
        end = np.array([x, y, COAL_UP.get(i, 0.0) - Vc[:, 2].min()])
        if C["coal"] == 0:         # on their way: the first ones are down, the others still on the sill
            t = min(1.0, 0.45 + 0.6 * hash1(i + 31))
            st = xform(Bb, (x * 0.7, -0.40, M_Z + 0.06))
            end = np.array([st[0] + (end[0] - st[0]) * t, st[1] + (end[1] - st[1]) * t, st[2] + (end[2] - st[2]) * t * t])
        M[f"C{i}"] = T(end) @ Rc

    W = np.zeros((NV_ALL, 3))
    act = np.zeros(len(PARTS), dtype=bool)
    for i, p in enumerate(PARTS):
        if p["show"] and p["show"] not in show:
            continue
        act[i] = True
        Vr = xform(M[p["m"]], p["V"])
        if anim == "death":
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.0)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    vact = np.repeat(act, [len(p["V"]) for p in PARTS])
    shift = np.array([0.0, SINK.get(view_deg, 0.0) * C["sink"], 0.0])       # the hulk is moved back until its coals lie on the ground row
    over = (BOT_ROW + C["floor"] - 0.05 - AY) / S_PX + (W + shift) @ UPV            # < 0: this vertex would fall below the ground row
    lo = float(over[vact].min())
    W += shift
    if anim != "gate" or f > 5:
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Mw = {k: T(shift) @ ROOT @ v for k, v in M.items()}
    return dict(view=view_deg, anim=anim, f=f, W=W, C=C, M=Mw, act=act, reach={k: xform(ROOT, v) for k, v in reach.items()}, lo=lo)


def seat_heap(view_deg):
    """Measure, for this view (AY is set), how far back the hulk must lie for its coals to be on the ground row."""
    SINK[view_deg] = 0.0
    SINK[view_deg] = max(0.0, -pose("death", FRAMES - 1, view_deg)["lo"] / math.sin(ELEV))


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    P = pose("idle", 0, 0)
    W = P["W"][np.repeat(P["act"], [len(p["V"]) for p in PARTS])]
    top, bot = (W @ UPV).max(), (W @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()
M_BODY = pose("idle", 0, 0)["M"]
print(f"{TAG} model: {len(PARTS)} pieces, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# -------------------------------------------------------------------- marks ---
# Rivets are one fixed stamp each; the glow in the knuckles is strokes. Which of them a view shows is decided once, from the still.
MARKS = []       # dict(part, kind, n, c, a, b): in the space of the piece's matrix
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


def around(name, z, degs, yc=0.0, far=2.0):
    for a in degs:
        r = math.radians(a)
        d = np.array([math.sin(r), -math.cos(r), 0.0])
        rivet(name, np.array([0.0, yc, z]) + d * far, -d)


def ring_rivets(name, C_, R_, rad, z, n, off=0.0, d=(0, 0, -1)):
    for i in range(n):
        a = 2 * math.pi * (i + off) / n
        rivet(name, np.asarray(C_) + np.asarray(R_) @ np.array([rad * math.cos(a), rad * math.sin(a), z]), np.asarray(R_) @ np.array(d, dtype=float))


around("yband", 0.791, [a for a in range(-180, 180, 12) if abs(a) > 34])
around("belt", 0.421, range(-174, 180, 15))
around("yoke", 1.018, [a for a in range(-170, 180, 20) if abs(a) > 20])
for _a in (-58, 58, -125, 125):                         # up both sides of the plates' seams
    for _z in (0.645, 0.700):
        around("belly", _z, [_a - 5.5, _a + 5.5])
for _a in (-62, 62, -118, 118):
    for _z in (0.862, 0.925):
        around("yoke", _z, [_a - 5.0, _a + 5.0])
_L = arch_line(M_W + M_T, M_H + M_T, M_Z - M_T / 2, 7)    # round the collar of the door
_acc, _next = 0.0, 0.035
for _p, _q in zip(_L, _L[1:] + _L[:1]):
    _len = math.dist(_p, _q)
    while _next <= _acc + _len and _len > 0:
        _t = (_next - _acc) / _len
        rivet("collar", (_p[0] + (_q[0] - _p[0]) * _t, -1.0, _p[1] + (_q[1] - _p[1]) * _t), (0, 1, 0))
        _next += 0.0935
    _acc += _len
ring_rivets("bp_rim", BP_C, BP_R, 0.206, 0.5, 14, 0.5)
for _q in np.linspace(-0.10, 0.33, 5):
    for _x in (-0.036, 0.036):
        rivet("strap", (_x, _q, 2.0), (0, 0, -1))
for _n, _s, _k in (("r", -1, 1.0), ("l", 1, 0.97)):
    for _q in (-0.17, -0.06, 0.05, 0.16):
        rivet(f"guard_{_n}", (0.160 * _s, _q * _k, 1.0), (0, 0, -1))
        rivet(f"guard_{_n}", (-0.060 * _s, _q * _k, 1.0), (0, 0, -1))
    ring_rivets(f"drumcap_{_n}", (0.5 * _s, 0, 0), rot("y", 90.0 * _s), 0.150 * _k, 0.5, 8, 0.5)
    for _a in range(0, 360, 45):
        _r = math.radians(_a + 22)
        rivet(f"drumrim_{_n}", (0.120 * _s, math.sin(_r), math.cos(_r)), (0, -math.sin(_r), -math.cos(_r)))
        rivet(f"fband_{_n}", (math.sin(_r), -math.cos(_r), -0.116), (-math.sin(_r), math.cos(_r), 0))
    for _x in (-0.105, 0.105):
        rivet(f"toe_{_n}", (_x, -1, 0.046), (0, 1, 0))
    # the glow in the knuckles: a thin line between the plate and the fingers, all the way round
    _z, _w = -FA - FIST - 0.004, 0.170 * _k
    for _p, _a, _b, _nn in ((f"knuck_{_n}", (-_w * 0.92, -0.178, _z), (_w * 0.92, -0.178, _z), (0, -1, 0)),
                            (f"palm_{_n}", (_w * _s, -0.055, _z), (_w * _s, 0.110, _z), (_s, 0, 0)),
                            (f"palm_{_n}", (-_w * 0.75, 0.172, _z), (_w * 0.75, 0.172, _z), (0, 1, 0))):
        _a, _b = np.array(_a), np.array(_b)
        MARKS.append(dict(part=PN[_p], kind="glow", c=(_a + _b) / 2, a=_a, b=_b, n=np.array(_nn, dtype=float), key="knu"))
for _x in (-0.075, 0.075):
    rivet("jaw", (_x, -1, -0.034), (0, 1, 0))
    for _q in (0.862, 0.970):
        rivet("pec_l", (0.300 + _x * 1.5, -1, _q), (0, 1, 0))
        rivet("pec_r", (-0.300 + _x * 1.5, -1, _q), (0, 1, 0))
    rivet("ash", (_x * 0.75, -1, 0.360), (0, 1, 0))
P_FIST = {n_: [PN[f"{k_}_{n_}"] for k_ in ("palm", "knuck", "thumb")] + [PN[f"fing{j_}_{n_}"] for j_ in range(4)] for n_ in "rl"}
print(f"{TAG} {sum(m['kind'] == 'rivet' for m in MARKS)} rivets")

HOLD = 12.0                  # degrees a plate may have turned from the still before it is shaded as turned
STILL_M, MARK_ON, EYES, MARK_TONE = {}, {}, {}, {}    # per view, from the still: the matrices, the marks it shows, the eyes' stamp, the rivets' tone


def thin(p, q):
    """The pixels of a thin line p-q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


C_RIV = {k_: ci(v_) for k_, v_ in dict(hi=HI, li="c07a55", mid="a35a3e", dk="2a1a18", bhi="8f837f", bmid="5b5156", bdk=JOINT).items()}


def draw_marks(img, tone, B, P):
    view, C = P["view"], P["C"]
    gloom = C["dark"] >= 2
    for i, mk in enumerate(MARKS):
        p = PARTS[mk["part"]]
        if not P["act"][mk["part"]]:
            continue
        M, M0 = P["M"][p["m"]], STILL_M[view][p["m"]]
        turned = rot_angle(M0[:3, :3], M[:3, :3])
        seen = float((M[:3, :3] @ mk["n"]) @ VIEW)
        if mk["kind"] == "rivet":
            if gloom or not (MARK_ON[(view, i)] if turned < HOLD else seen > 0.42):
                continue
            x, y = np.floor(project(xform(M, mk["c"]))).astype(int)
            if not (1 < x < CELL - 2 and 1 < y < CELL - 2) or B["part"][y, x] != mk["part"]:
                continue
            if P.get("first"):
                MARK_TONE[(view, i)] = int(tone[y, x])
            t = MARK_TONE.get((view, i), int(tone[y, x])) if turned < HOLD else int(tone[y, x])
            if B["shad"][y, x] > 0.5:
                t = min(t, 2)
            blk_ = p["reg"] == RI["black"]
            top = C_RIV["hi" if t >= 2 else ("bhi" if blk_ else "li") if t >= 2 else ("bmid" if blk_ else "mid")]
            for dx, dy, c in ((0, 0, top), (1, 0, C_RIV["bmid" if blk_ else "mid"] if t >= 2 else None), (0, 1, C_RIV["bdk" if blk_ else "dk"]), (1, 1, C_RIV["bdk" if blk_ else "dk"])):
                if c is not None and B["part"][y + dy, x + dx] == mk["part"]:
                    img[y + dy, x + dx] = c
        else:
            if not (MARK_ON[(view, i)] if turned < HOLD else seen > 0.20):
                continue
            L = C[mk["key"]]
            Ml = M0 if turned < HOLD else M
            o = project(xform(Ml, mk["c"]))
            a, b = (np.round(project(xform(Ml, mk[q])) - o).astype(int) for q in "ab")
            ax, ay = np.floor(project(xform(M, mk["c"]))).astype(int)
            col = [C_JOINT, C_FIRE[1], C_FIRE[2], C_FIRE[3]][L]
            heart = [C_JOINT, C_FIRE[1], C_FIRE[3], C_FIRE[4]][L]
            own = P_FIST["r" if p["name"].endswith("_r") else "l"]
            pts = [q for q in thin(a, b)]
            for k_, (x, y) in enumerate(pts):
                X, Y = ax + x, ay + y
                if 0 < X < CELL - 1 and 0 < Y < CELL - 1 and B["part"][Y, X] in own:
                    img[Y, X] = heart if 0.25 < k_ / max(len(pts) - 1, 1) < 0.75 else col
                    if L >= 2 and Y + 1 < CELL and B["part"][Y + 1, X] in own:
                        img[Y + 1, X] = C_FIRE[1] if L == 2 else C_FIRE[2]


# --------------------------------------------------- what is painted by hand ---
TONGUES = ((-0.74, 0.30, 0.66, 0.0), (-0.28, 0.34, 0.98, 2.1), (0.20, 0.32, 0.80, 4.2), (0.66, 0.34, 0.72, 1.1))        # middle, half width, height, beat


def paint_fire(Q, f, L):
    """The fire behind the bars: Q local points on the hearth -> 0 dark .. 4 the heart."""
    u, v = Q[:, 0] / (M_W / 2), np.clip((Q[:, 2] - M_Z) / M_H, 0, 1)
    ph = 2 * math.pi * f / 8
    E = np.full(len(u), 0.20)
    for c, w, h, b in TONGUES:
        cc = c + 0.07 * math.sin(ph + b + 1.0)
        E = np.maximum(E, h * (1 + 0.20 * math.sin(ph + b)) * (1 - ((u - cc) / w) ** 2))
    if L <= 0.65:        # out: the last coals in the ash
        g = noise3(Q * (1, 0, 1), 0.055)
        lim = 0.10 + 0.55 * L
        return np.where((v < lim) & (g > 0.52), np.where((g > 0.66) & (L > 0.3), 2, 1), 0)
    s = L / 2 if L <= 2.6 else 1.3 + 0.55 * (L - 2.6)
    q = v / np.maximum(E * s, 0.02)
    k = np.digitize(-q, [-1.38, -0.96, -0.62, -0.30 if L < 4 else -0.44])
    top = 2 if L < 1.0 else 3 if L < 1.5 else 4
    return np.minimum(k, top)


def paint_vent(Q, spec, L):
    kind, at, R = spec
    q = (Q - at) @ R                      # back into the piece's own space
    if kind == "stack":
        r = np.hypot(q[:, 0], q[:, 1])
        return np.where(r < 0.034, max(0, L - 1), 0)
    bar = np.abs(np.abs(q[:, 0]) - 0.030) < 0.0095
    mid = (np.abs(q[:, 0]) < 0.060) & (np.abs(q[:, 1]) < 0.052)
    return np.where(bar, 0, np.where(mid, L, max(0, L - 1)))


def paint_slots(Q, at, R, L):
    q = (Q - at) @ R
    r, a = np.hypot(q[:, 0], q[:, 1]), np.degrees(np.arctan2(q[:, 1], q[:, 0])) % 45.0
    inr = (r > 0.092) & (r < 0.146) & (a > 6) & (a < 39)
    heart = (r > 0.106) & (r < 0.132) & (a > 10) & (a < 35)
    return np.where(inr, np.where(heart, [0, 1, 3, 4][L], [0, 1, 2, 3][L]), -1)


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
    nl = mix(T_N[tq])                       # the normal, in the space of the piece's matrix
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


JOIN, DEEP = 0.016, 0.070        # nearer than JOIN two pieces touch: one of them (always the same) gives the joint; farther than DEEP it is a gap
FIRE_IN, FIRE_OUT = np.array([0.0, -0.375, M_Z + 0.14]), np.array([0.0, -0.640, M_Z + 0.150])      # where the fire's light comes from (Bb)
P_DOOR = np.array([p["name"] in ("collar", "lip", "belly") or p["name"].startswith("bar") for p in PARTS])
P_SELF = np.array([REG_NAMES[r] in ("fire", "vent", "eye", "flame", "hot", "coal", "core") for r in P_REG])       # gives its own light, or has none
P_IRON, P_COALI = P_REG == RI["iron"], np.array([int(p["name"][4:]) if p["name"].startswith("coal") else -1 for p in PARTS])
P_DROPS = [i for i, p in enumerate(PARTS) if p["name"].startswith("drop")]


COAL_COL = np.array([[C_JOINT] * 5, [C_JOINT, ci("1a1417"), C_FIRE[1], C_FIRE[1], ci("c2481a")],                     # a coal by its glow: 1 dull red .. 3 fresh
                     [C_FIRE[1], C_FIRE[1], ci("c2481a"), C_FIRE[2], C_FIRE[2]], [ci("c2481a"), C_FIRE[2], C_FIRE[2], C_FIRE[3], C_FIRE[4]]])


def shading_rot(P):
    """Each plate is lit as it stood in the still until it has turned by HOLD from there, then as much less than it has turned."""
    out = []
    for p in PARTS:
        R1 = P["M"][p["m"]][:3, :3]
        S = STILL_M.get(P["view"])
        if S is not None and p["show"] not in ("coals",):
            R0 = S[p["m"]][:3, :3]
            a = rot_angle(R0, R1)
            R1 = R0 if a <= HOLD else rot_between(R0, R1, (a - HOLD) / a) if a < 3 * HOLD else R1 if a > 4 * HOLD else rot_between(R0, R1, 2 / 3 + (a - 3 * HOLD) / (3 * HOLD))
        out.append(R1)
    return np.stack(out)


def shade(B, P):
    """Buffers of one frame -> (index image (-1 = transparent), the solid mask)."""
    C, f = P["C"], P["f"]
    if B is None:
        return np.full((CELL, CELL), -1, dtype=np.int64), np.zeros((CELL, CELL), dtype=bool)
    solid = B["cov"] >= 0.50
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["part"] >= 0
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg = np.where(solid, P_REG[p_], -1)
    shad = B["shad"] > 0.5
    N = np.einsum("...ij,...j->...i", shading_rot(P)[p_], B["nl"])
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    lit = N @ KEY + P_BIAS[p_] - C["dull"] + P_LOW[p_]
    v = lit - SHADE * shad
    tone = np.where(P_IRON[p_], np.digitize(v, TONES_IRON), np.digitize(v, TONES))
    tone = np.minimum(tone, 4)
    who = noise3(B["rest"].reshape(-1, 3) + p_.reshape(-1, 1) * 3.7, 0.046).reshape(part.shape)
    big_ = noise3((B["rest"].reshape(-1, 3) + p_.reshape(-1, 1) * 1.9) * (2.6, 1.4, 0.75), 0.125).reshape(part.shape)       # it runs down the plates
    wear = P_WEAR[p_] > 0
    # soot: in patches, and thick over the mouth
    R = B["rest"]
    over = (np.isin(p_, (PN["yoke"], PN["yband"]))) & (R[..., 1] < -0.1) & (np.abs(R[..., 0]) < 0.17 + 0.10 * (big_ - 0.5)) & (R[..., 2] < 1.06)
    soot = wear & P_IRON[p_] & ((big_ > 0.735) | over)
    tone = np.where(soot & (tone > 0) & (tone < 5), tone - 1, tone)
    # a streak of polish down the round pieces
    spec = (N @ HALF > P_SPEC[p_]) & ~shad & (who < 0.66) & solid
    tone = np.where(spec, np.where((P_SPEC[p_] < 0.9945), np.maximum(tone + 1, 4), tone + 1), tone)
    tone = np.clip(tone, 0, 5)
    # specks of one pixel join what is round them
    for _ in range(2):
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (6,), dtype=int)
        for dy, dx in N4:
            sp, stn = shifted(part, dy, dx, -1), shifted(tone, dy, dx, -1)
            ok = (sp == part) & solid
            same_n += ok & (stn == tone)
            for k in range(6):
                votes[..., k] += ok & (stn == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2)
        tone = np.where(lone, votes.argmax(-1), tone)

    P["stat"] = {i: (int(m.sum()), float(tone[m].mean())) for i in np.unique(part[part >= 0]) for m in [part == i]}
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
    lip = solid & ~seam & ((shifted(seam, 1, 0, False) & (shifted(part, 1, 0, -1) == part)) | (shifted(seam, 0, 1, False) & (shifted(part, 0, 1, -1) == part)))
    tone = np.where(lip & (tone < 4) & ~shad, tone + 1, tone)

    # ---- the pale edge: the first pixel of a plate at its top and its left, where it stands before what is behind it
    blk = np.where(solid, P_BLK[p_], -1)
    for n_ in "rl":                                     # fingers seen from the side stand too close for a line each: then they are one piece
        ids = [PN[f"fing{j_}_{n_}"] for j_ in range(4)]
        Mf = P["M"][f"fa_{n_}"]
        S_ = STILL_M.get(P["view"])
        if S_ is not None and rot_angle(S_[f"fa_{n_}"][:3, :3], Mf[:3, :3]) < 15.0:
            Mf = S_[f"fa_{n_}"]
        a_, b_ = (project(xform(Mf, PARTS[i_]["V"].mean(0))) for i_ in (ids[0], ids[3]))
        if np.hypot(*(np.asarray(b_) - np.asarray(a_))) < 3 * 4.6:
            blk[np.isin(part, ids)] = P_BLK[ids[0]]
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((1, 0), (0, 1)):
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        edge |= solid & (nb_ != blk) & (nd - B["dep"] > JOIN)
    edge &= P_EDGE[p_] & (lit > 0.18) & (B["inside"] < 0.5)
    hard = edge & ~shad & (lit > 0.42) & (who < 0.64)
    tone = np.where(hard, 5, np.where(edge & ~shad, np.minimum(np.maximum(tone + 1, 3), 4), np.where(edge, np.minimum(tone + 1, 3), tone)))
    # ---- the bounce: one pixel inside the outline on the dark side
    open_r = ~shifted(solid, 0, -1, False) | (shifted(B["dep"], 0, -1, 99.0) - B["dep"] > 0.25)
    tone = np.where(solid & open_r & (tone < 2) & P_EDGE[p_] & (who < 0.72), 2, tone)

    t_ = tone - C["dark"]
    if C["dead"] == 1:         # going cold
        t_ = np.where(P_IRON[p_] & (tone < 5), np.maximum(t_ - 1, 0), t_)
    if C["dead"] == 2:
        reg = np.where(solid & P_IRON[p_], RI["dead"], reg)
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = np.where(t_ >= 0, REG_COL[np.maximum(reg, 0), np.maximum(t_, 0)], np.where(t_ == -1, C_JOINT, C_OUT))[solid]
    # ---- rust, along the seams and in the corners
    if not C["dark"] and C["dead"] < 2:
        line0 = seam.copy()
        for dy, dx in N4:
            line0 |= solid & (shifted(blk, dy, dx, -1) != blk)
        near = grow(grow(grow(line0)))
        rusty = solid & P_IRON[p_] & near & (noise3(R.reshape(-1, 3) + p_.reshape(-1, 1) * 5.3, 0.075).reshape(part.shape) > 0.64)
        for a, b in RUST_MAP.items():
            img[rusty & (img == a)] = b

    # ---- the fire's light on the plates next to it
    Lf = 0 if C["fire"] < 0.65 else int(round(C["fire"]))
    if Lf and C["door"] < 0.2:
        Mb = P["M"]["Bb"]
        pw = {1: 0.8, 2: 1.45, 3: 1.75, 4: 2.2, 5: 2.7}[Lf] * (0.45 if C["dark"] >= 2 else 1.0)
        door = P_DOOR[p_]
        I = np.zeros(solid.shape)
        for pt, who_, rad in ((FIRE_IN, door, 0.34), (FIRE_OUT, ~door | (p_ == PN["belly"]), 0.36)):
            d = xform(Mb, pt) - B["loc"]
            r = np.linalg.norm(d, axis=-1)
            I = np.where(who_, np.maximum(I, np.maximum((N * d).sum(-1) / np.maximum(r, 1e-6), 0.0) / (1 + (r / rad) ** 2) * pw), I)
        I += 0.10 * (who - 0.5)
        ok = solid & ~P_SELF[p_] & (B["inside"] < 0.5)
        lv = np.where(I > 0.66, 2, np.where(I > 0.36, 1, 0)) * ok
        if C["ext"] > 0:           # the fist on its way past the mouth must not flash for one frame
            lv = np.where(np.isin(part, P_FIST["r"]), np.minimum(lv, 1), lv)
        img = np.where(lv > 0, C_LIT[np.clip(np.minimum(np.maximum(t_, 0), 3) + lv - 1, 0, 5)], img)

    # ---- what gives its own light
    def paint(mask, k):
        img[mask] = np.array(C_FIRE)[np.asarray(k).astype(int)]

    for i, p in enumerate(PARTS):
        m = part == i
        if not m.any():
            continue
        rn = REG_NAMES[p["reg"]]
        if rn == "fire":
            paint(m, paint_fire(R[m], f, C["fire"]))
        elif rn == "vent":
            paint(m, paint_vent(R[m], p["paint"], C["vent"]))
        elif rn == "flame":
            t = B["attr"][m]
            face = N[m] @ VIEW
            paint(m, np.clip(np.floor((5.9 if p["name"][0] == "m" else 5.25) - 3.1 * t - 1.7 * (1 - face)), 1, 4).astype(int))
        elif rn == "hot":
            ramp = "hot" if C["heat"] >= 2 else "warm"
            img[m] = REG_COL[RI[ramp], tone[m]]
        elif rn == "coal":
            g_ = COALS[P_COALI[i]][3]
            L = 3 if C["coal"] == 0 else (3 if g_ >= 2 else 2) if C["coal"] == 1 else (1 if g_ >= 2 else 0)
            if L:
                img[m] = COAL_COL[L][np.clip(tone[m], 0, 4)]
        elif p["paint"] is not None and p["paint"][0] == "slots":
            k = paint_slots(R[m], p["paint"][1], p["paint"][2], C["back"])
            img[m] = np.where(k >= 0, np.array(C_FIRE)[np.maximum(k, 0)], img[m])
    img[solid & (B["inside"] > 0.5)] = C_JOINT

    # ---- the joints: where one piece stands before another, the farther pixel is line; where two touch, one of them gives it
    line, deep = seam.copy(), np.zeros(solid.shape, dtype=bool)
    noline = np.isin(reg, [RI["core"], RI["flame"], RI["fire"], RI["eye"]])
    drop = np.isin(part, P_DROPS)
    for dy, dx in N4:
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        other = solid & (nb_ >= 0) & (nb_ != blk) & (nb_ != BLK_FLAME)
        d = B["dep"] - nd
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (blk < nb_)))
        deep |= other & (d > DEEP)
    line &= ~noline
    img[line] = C_JOINT
    img[line & deep] = C_OUT
    img[solid & ~drop & grow(drop)] = C_FIRE[1]

    # ---- the eyes: a stamp, taken once per view from the still
    head = P["M"]["H"]
    ex, ey = np.floor(project(head[:3, 3])).astype(int)
    em = reg == RI["eye"]
    if P.get("first"):
        ys, xs = np.nonzero(em)
        EYES[P["view"]] = [(x - ex, y - ey, bool(em[y - 1, x]), bool(em[y + 1, x]), bool(em[y, x - 1] and em[y, x + 1])) for y, x in zip(ys, xs)]
    img[em] = C_JOINT
    if C["eyes"]:
        turned = rot_angle(STILL_M[P["view"]]["H"][:3, :3], head[:3, :3]) >= 20.0 if P["view"] in STILL_M else False
        if turned:
            ys, xs = np.nonzero(em)
            st = [(x - ex, y - ey, bool(em[y - 1, x]), bool(em[y + 1, x]), bool(em[y, x - 1] and em[y, x + 1])) for y, x in zip(ys, xs)]
        else:
            st = EYES[P["view"]]
        own = (em | np.isin(part, (PN["gap"],)))
        for x, y, a, b_, mid in st:
            X, Y = ex + x, ey + y
            if 0 < X < CELL - 1 and 0 < Y < CELL - 1 and own[Y, X]:
                img[Y, X] = [0, C_FIRE[1], C_FIRE[4] if (a and mid) else C_FIRE[3] if a or mid else C_FIRE[2], C_FIRE[4] if a or mid else C_FIRE[3]][C["eyes"]]

    draw_marks(img, tone, B, P)

    # ---- the outline over everything; fire has an outline of its own colour
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    fl = np.isin(reg, [RI["flame"]])
    img[ringm & ~grow(solid & ~fl)] = C_FIRE[1]
    # ---- embers out of the vents
    if C["embers"] or (P["anim"] == "gate" and f in (12, 13)):
        for d_, x, y, c, s in embers(P, C):
            for dx in range(1 + (s > 1)):
                for dy in range(1 + (s > 2)):
                    X, Y = x + dx, y + dy
                    if 3 <= X < CELL - 3 and 3 <= Y < CELL - 3 and (not solid[Y, X] or B["dep"][Y, X] > d_ - 0.02):
                        img[Y, X] = C_FIRE[c]
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, solid


EMBERS = ((-1, -0.03, 3, 5, 0.0), (1, 0.03, 3, 5, 1.7), (1, -0.035, 4, 4, 3.1), (-1, 0.035, 4, 4, 4.4))     # side, where in the vent, the frame it leaves, how long it lives, its sway


def embers(P, C):
    out = []
    M = P["M"]["By"]
    for sd, dx, f0, n, sw in EMBERS:
        k = P["f"] - f0
        if P["anim"] == "idle" and 0 <= k < n:
            pt = xform(STILL_M[P["view"]]["By"], (0.350 * sd + dx, -0.070, 1.150))
            x, y = project(pt)
            out.append((6.0 - float((pt + (0, 0, px_up(4 * k))) @ VIEW), int(math.floor(x + 1.6 * math.sin(sw + k * 0.9))), int(math.floor(y)) - 1 - 4 * k, (4, 3, 3, 2, 1)[k + 5 - n if k else 0], (3, 3, 2, 2, 1)[k + 5 - n if k else 0]))
    return out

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
def through(p, f):
    """What has come through the wall by frame f of the gate: the fingers, then the head, then all but the left arm."""
    hand = p["m"][:2] in ("Op", "Of", "Ot")
    return hand if f <= 3 else hand or p["m"] == "H" if f == 4 else p["m"] not in ("SL", "ua_l", "ro_l", "fa_l")


cells = {}
GATE = "--gate" in ARGV or not PARTIAL
GATE_ONLY = "--gate" in ARGV
if GATE_ONLY:
    DIRS = [d for d in ALL_DIRS if d[0] == "s"]
HANDS, STATS = {}, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths from view to view, so the origin row
    # is re-seated per view. Every clip of a view is seated like its still: planted feet never leave where the still has them.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    seat_heap(deg)
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        MARK_ON[(deg, i_)] = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW) > {"rivet": 0.30, "glow": 0.16}[mk_["kind"]]
    P0["first"] = True
    shade(cast(P0), P0)
    for anim in (["idle"] if QUICK or GATE_ONLY else ANIMS) + (["gate"] if GATE and dname == "s" and not QUICK else []):
        n_ = 1 if QUICK or (GATE_ONLY and anim == "idle") else GATE_N if anim == "gate" else FRAMES
        for f in [int(x) for x in arg("--frames").split(",")] if arg("--frames") and anim != "idle" else list(range(n_)):
            P = pose(anim, f, deg)
            if anim == "gate":
                HANDS[f] = {k_: project(v_) for k_, v_ in P["reach"].items()}
            if anim == "gate" and P["C"]["wall"]:
                cells[(dname, "gate_in", f)] = shade(cast(P), P)[0]          # (whole: what stands before the wall is laid over it again by the front strip)
                P["C"], P["act"] = dict(P["C"], dark=0), P["act"] & np.array([through(p, f) for p in PARTS])
                cells[(dname, "gate", f)] = shade(cast(P, ("front", WALL_Y())), P)[0]
            else:
                cells[(dname, anim, f)] = shade(cast(P), P)[0]
                STATS[(dname, anim, f)] = P["stat"]
                if anim == "gate":
                    cells[(dname, "gate_in", f)] = np.full((CELL, CELL), -1, dtype=np.int64)
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack and the gate end, on the still: those frames ARE the idle's first frame.
raw_diff = {}
for dname, _ in DIRS:
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("gate", GATE_N - 1)):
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
FLOOR_OF = dict(attack=SLAM_FLOOR, death=5, gate=6, gate_in=6)
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if len(ys) == 0:
        continue
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW + FLOOR_OF.get(anim, 0) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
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
            ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}" if len(ys) else f"{f}:empty")
        print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))
for f, hd in sorted(HANDS.items()):
    print(f"{TAG} gate {f:>2}: hands (px beside the middle, px above the anchor row)  " + "  ".join(f"{k_} {v_[0] - AX:+.1f}, {BOT_ROW - v_[1]:.1f}" for k_, v_ in hd.items()))

# -------------------------------------------------------------------- output --
have = lambda *k: k in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]


def cellimg(key, bg):
    return flat(to_rgba(cells[key]), bg)


def rows_of(tiles, n):
    tiles = tiles + [np.zeros_like(tiles[0])] * (-len(tiles) % n)
    return np.concatenate([np.concatenate(tiles[i:i + n], 1) for i in range(0, len(tiles), n)], 0)


for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        if all(have(dname, a, f) for f in range(FRAMES)):
            save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), big(rows_of([cellimg((dname, a, f), BG_DARK) for f in range(FRAMES)], 4), 3))
    if have(dname, "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
for a in ANIMS:            # every view of a clip at the size the game shows it: a row per direction
    if all(have(d, a, 7) for d in COMPASS):
        save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate([np.concatenate([cellimg((d, a, f), BG_DARK) for f in range(FRAMES)], 1) for d in COMPASS], 0))
if all(have(d, "idle", 0) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), big(rows_of([cellimg((d, "idle", 0), BG_DARK) for d in COMPASS], 4), 4))
    save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in COMPASS], 4) for bg in FLOORS], 0), 2))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in FLOORS + ("604030", "905040")], 0))
    if have("n", "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 4) for bg in (FLOORS[0], FLOORS[2])], 0), 2))
gf_ = sorted(k[2] for k in cells if k[1] == "gate")
if gf_:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    WALL_BG, HOLE_BG = "4a3c22", "0c0808"

    def staged(f):         # what the game will make of it: the wall, the hole (84 x 84, wider as it melts), the back strip cut to it, the front one over all
        im = np.zeros((CELL, CELL, 4), dtype=np.uint8)
        im[...] = hex_rgb(FLOORS[0]) + (255,)
        im[:BOT_ROW + 1] = hex_rgb(WALL_BG) + (255,)
        if f <= 5:
            yy, xx = np.mgrid[0:CELL, 0:CELL]
            r_, up_ = (42.0 + max(0, f - 2) * 3) if f >= 2 else 42.0, BOT_ROW - yy
            hole = (np.abs(xx + 0.5 - AX) < r_) & (up_ >= 0) & ((up_ < 84 - r_ * 0.7) | (((xx + 0.5 - AX) / r_) ** 2 + ((up_ - (84 - r_ * 0.7)) / (r_ * 0.7)) ** 2 < 1))
            im[hole] = hex_rgb(HOLE_BG) + (255,)
            bk = to_rgba(cells[("s", "gate_in", f)])
            m_ = hole & (bk[..., 3] > 0)
            im[m_] = bk[m_]
        fr = to_rgba(cells[("s", "gate", f)])
        im[fr[..., 3] > 0] = fr[fr[..., 3] > 0]
        return im

    if len(gf_) == GATE_N:
        for s_ in ("gate", "gate_in"):
            save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_{s_}.png"), np.concatenate([to_rgba(cells[("s", s_, f)]) for f in gf_], 1))
        save_rgba(os.path.join(OUT, "gate_contact_3x.png"), big(np.concatenate([rows_of([cellimg(("s", s_, f), BG_DARK) for f in gf_], 4) for s_ in ("gate", "gate_in")], 0), 3))
    save_rgba(os.path.join(VIEWS, "gate_staged.png"), big(rows_of([staged(f) for f in gf_], 4), 3))
    save_rgba(os.path.join(VIEWS, "gate_in.png"), big(rows_of([cellimg(("s", "gate_in", f), "504858") for f in gf_ if f <= 5] or [cellimg(("s", "gate", gf_[0]), BG_DARK)], 3), 3))
    save_rgba(os.path.join(VIEWS, "gate_1x.png"), np.concatenate([staged(f) for f in gf_], 1))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
