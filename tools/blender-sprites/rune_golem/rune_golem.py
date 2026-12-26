"""Rune Golem -- the boss of The Sealed Vault: a hulking giant of hewn vault stone, its runes still burning.

Started as a copy of ../abomination/abomination.py (proved first to redraw the approved Abomination byte for byte:
proof/). The camera, the light, the ray caster, the outline and the export steps are that builder's; the body, the
palette, the poses, the marks, the death and the entrance strip are new. Nothing here writes outside this folder.

WHO IT IS
  Blocks, not balls and not muscles: every piece is a box of stone with its edges and corners knocked off by planes, so it
  has flat lit faces and hard edges. Two boulder shoulders (the right one heavier), arms to the knees, fists like anvils,
  a small head sunk between the shoulders with a black slit under a heavy brow, short thick legs. A big rune on
  the breastplate, smaller ones on the shoulders, the forearms and the fists, three down the back. A band of old bronze
  round each wrist. Cell 160 px, foot anchor (80, 152).

HOW IT DOES NOT FLICKER
  A face of stone has ONE tone at a time, for the whole face, and it only changes when the light on it has clearly changed.
  Runes, cracks, rivets and eyes are strokes: their pixels are laid out once per view, from the still, and carried by the
  block they are cut into by whole pixels; they are laid out again only when that block has really turned (the arm in
  the blow, the falling pieces). Which of them a view shows is decided once, from the still. In the idle every
  block only moves by whole pixels.

THE CLIPS  8 frames each; frame 0 of the idle, the attack and the death is the still.
  idle    a slow heave of the chest, the shoulders a beat behind it; the runes swell and dim, all together.
  walk    each foot is put down flat and the whole mass drops on to it.
  attack  1-2 the right arm goes up over the head; 3 the fist comes straight down in front like a hammer, runes blazing;
          4 held; 5-6 it heaves itself up; 7 the still. The feet never move.
  death   the runes go out one after another, it sags to its knees, comes apart at the joints: a heap, the head on top.
  crash   (facing s only, 20 frames, out/enter/) it drops from the ceiling, lies dead in its crouch, wakes and stands up.

RUN (from the game's root)
  blender -b --factory-startup -P tools/blender-sprites/rune_golem/rune_golem.py --
    [--quick | --dirs se,ne | --anims attack | --crash | --ss 3 | --height N | --no-gif | --margins]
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
UNIT = "rune_golem"
BOSS = True
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = 160                           # a boss: a 160 px square cell, anchor (cell / 2, cell - 8)
FRAMES = 8
AX = CELL / 2.0                      # the figure's centre line
BOT_ROW = CELL - 8                   # the feet
HEIGHT = int(arg("--height", 121))   # px, outline to outline, standing, facing south
TOP_ROW = BOT_ROW - HEIGHT + 1
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_DARK, BG_TILE, BG_NAVY = "283038", "406088", "182840"     # the floors of the vault

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ------------------------------------------------------------------ palette ---
# Every colour is named here; nothing else can reach a cell. units.ts: colour #4a5568 (stone), accent #38bdf8 (the runes).
OUTLINE, JOINT = "0a0d13", "161b26"
STONE = ("2f3949", "4a5568", "6b788d", "8e9bb0", "c3ccd9")       # the five greys, dark to light
RAMPS = {  # five tones, dark to light
    "stone":  STONE,
    "dust":   ("6b788d", "8e9bb0", "c3ccd9", "e6edf4", "e6edf4"),
    "bronze": ("33251a", "573f24", "8a6a3a", "b58d4f", "dfbf82"),
    "core":   (JOINT,) * 5,
}
FXC = {"dust": "c3ccd9", "dim": "8e9bb0", "chip": "6b788d"}
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT, C_JOINT = ci(OUTLINE), ci(JOINT)
C_FX = {k: ci(v) for k, v in FXC.items()}
C_RIVET = ci("dfbf82")
# the light of a rune by its level: 0 out, 1 dim, 2 as it stands, 3 blazing. (heart, body, wall of the cut)
LIT = [tuple(ci(c) for c in row) for row in ((JOINT, JOINT, "2f3949"), ("38bdf8", "1f6f9f", "17324d"),
                                             ("d6f4ff", "38bdf8", "1b4b70"), ("ffffff", "86dcff", "2b86b8"))]

REGIONS = [("stone", "stone", 1.0), ("core", "core", 0.8), ("bronze", "bronze", 1.3)]       # (name, ramp, weight in the vote for a pixel)
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 5)
DUST_COL = np.array([ci(c) for c in RAMPS["dust"]])
TONES = np.array([0.04, 0.33, 0.62, 0.86])      # N.L where one tone of stone becomes the next
T_HYST = 0.09                                   # how much further it must go before a face that has a tone changes it
SHADE = float(arg("--shade", 0.40))             # how much darker a cast shadow makes the light on a face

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


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V local (N,3), F tris, face (per tri: its face), polys, reg, m (its matrix), bias, dust, caster)
FACES = []       # per face of the whole figure: (part, normal local)


def solid(name, polys, m, reg="stone", bias=0.0, dust=0.0, caster=True, at=None, turn=None, chips=1.0, blk=None):
    """A convex solid as a part: `turn` (3x3) and `at` place it in the space of its matrix `m`; bias = how much lighter it is
    held than the light makes it; dust = how much frost lies in its seams; blk = parts of one blk have no line between them."""
    R = np.eye(3) if turn is None else np.asarray(turn)
    o = np.zeros(3) if at is None else np.asarray(at, dtype=float)
    V, F, fid, pl = [], [], [], []
    for loop in polys:
        L = loop @ R.T + o
        n = np.zeros(3)
        for i in range(len(L)):
            n += np.cross(L[i] - L[0], L[(i + 1) % len(L)] - L[0])
        area = 0.5 * np.linalg.norm(n)
        if area < 1e-7:
            continue
        n = unitv(n)
        base = len(V)
        V += list(L)
        for i in range(1, len(L) - 1):
            F.append((base, base + i, base + i + 1))
            fid.append(len(FACES))
        FACES.append((len(PARTS), n))
        pl.append(dict(n=n, c=L.mean(0), area=area, loop=L, id=len(FACES) - 1))
    c = np.array(V).mean(0)
    for p_ in pl:
        assert p_["n"] @ (p_["c"] - c) > -1e-6, name
    PARTS.append(dict(name=name, V=np.array(V), F=np.array(F, dtype=np.int64), face=np.array(fid), polys=pl, reg=RI[reg], m=m,
                      bias=bias, dust=dust, caster=caster, chips=chips, blk=blk or name))
    return PARTS[-1]


def block(name, m, size, at, seed, reg="stone", bias=0.0, dust=0.0, caster=True, turn=None, chips=1.0, blk=None, **kw):
    return solid(name, hewn(size, seed, **kw), m, reg, bias, dust, caster, at, turn, chips, blk)


def drum(name, m, r1, r2, h, at, n=10, reg="bronze", **kw):
    """A band: a prism of n sides."""
    lo = np.array([(r1[0] * math.cos(2 * math.pi * (i + 0.5) / n), r1[1] * math.sin(2 * math.pi * (i + 0.5) / n), -h / 2) for i in range(n)])
    hi = np.array([(r2[0] * math.cos(2 * math.pi * (i + 0.5) / n), r2[1] * math.sin(2 * math.pi * (i + 0.5) / n), h / 2) for i in range(n)])
    polys = [hi, lo[::-1]] + [np.array([lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]]) for i in range(n)]
    return solid(name, polys, m, reg, at=at, chips=0.0, **kw)


# --- proportions (+X is ITS LEFT, -Y is forward, Z is up; 0.01 is about a pixel)
Z_HIP, Z_WAIST = 0.400, 0.480
HUNCH = float(arg("--hunch", 17.0))       # degrees the trunk leans forward at rest
NECK = np.array([0.000, -0.185, 1.075])
SHO_R, SHO_L = np.array([-0.380, -0.010, 0.890]), np.array([0.365, 0.000, 0.875])
UA, FA, FIST = 0.260, 0.225, 0.130        # upper arm, forearm to the wrist, wrist to the middle of the fist
HR0, HL0 = np.array([-0.460, -0.300, 0.365]), np.array([0.470, -0.200, 0.360])       # the fists at rest, in the trunk's space
HIP_R, HIP_L = np.array([-0.175, 0.0, Z_HIP]), np.array([0.175, 0.0, Z_HIP])
TH, SH = 0.175, 0.170
ANKLE = np.array([0.0, 0.030, 0.100])
FEET0 = ((0.215, -0.120, 0.0, 14.0, 0.0), (-0.215, 0.060, 0.0, -16.0, 0.0))          # left (+X), right: x, y, z, toe-out, pitch
ROOT_Y = 0.020

# the trunk (matrix B), from the belly up; the hips (P)
block("pelvis", "P", (0.460, 0.350, 0.170), (0.0, 0.010, 0.420), 11, bias=-0.10, chip=0.15, bot=(0.80, 0.85))
block("loin", "P", (0.190, 0.120, 0.200), (0.0, -0.150, 0.385), 12, bias=-0.04, chip=0.12, bot=(0.55, 0.8), caster=False, corner=0.2)
block("belly", "Bb", (0.420, 0.360, 0.150), (0.0, 0.000, 0.535), 13, bias=-0.08, chip=0.14, top=(1.08, 1.05), dust=0.5)
block("ribs", "Br", (0.560, 0.470, 0.160), (0.0, 0.005, 0.655), 14, bias=-0.05, chip=0.13, bot=(0.84, 0.86), dust=0.5)
block("chest", "Bc", (0.700, 0.580, 0.340), (0.0, 0.010, 0.865), 15, chip=0.15, bot=(0.82, 0.90), top=(0.86, 0.82), dust=0.5)
block("plate", "Bp", (0.470, 0.120, 0.390), (0.0, -0.266, 0.795), 16, bias=0.02, chip=0.12, turn=rot("x", -13.0), bot=(0.58, 0.9), top=(0.92, 0.9), corner=0.5, edge=0.9)
block("hump", "Bh", (0.580, 0.360, 0.180), (0.0, 0.130, 0.990), 17, chip=0.18, top=(0.72, 0.66), dust=0.8)
for _k, (_z, _y, _w) in enumerate(((0.640, 0.252, 0.200), (0.800, 0.300, 0.225), (0.940, 0.300, 0.245))):         # the three slabs down its back
    block(f"spine{_k}", ("Br", "Bc", "Bc")[_k], (_w, 0.110, 0.150), (0.0, _y, _z), 20 + _k, chip=0.12, turn=rot("x", (6.0, 0.0, -16.0)[_k]), caster=False, corner=0.3)
# the head: a crown, a brow that overhangs, a black slit, a jaw
block("face", "H", (0.200, 0.210, 0.120), (0.0, -0.030, 0.050), 30, reg="core", chip=0.05, caster=False)
block("crown", "H", (0.260, 0.270, 0.120), (0.0, -0.010, 0.150), 31, bias=0.05, chip=0.16, top=(0.80, 0.78), corner=0.5)
block("brow", "H", (0.285, 0.100, 0.066), (0.0, -0.112, 0.118), 32, bias=0.10, chip=0.14, caster=False, corner=0.4)
block("jaw", "H", (0.235, 0.230, 0.100), (0.0, -0.045, -0.030), 33, bias=0.02, chip=0.16, bot=(0.80, 0.84), corner=0.5)
block("nape", "H", (0.230, 0.110, 0.150), (0.0, 0.070, 0.045), 36, chip=0.12, caster=False, blk="crown")
block("cheek_r", "H", (0.060, 0.170, 0.110), (-0.108, 0.020, 0.050), 34, chip=0.10, caster=False, blk="crown")
block("cheek_l", "H", (0.060, 0.170, 0.110), (0.108, 0.020, 0.050), 35, chip=0.10, caster=False, blk="crown")
# the shoulders: a boulder split by one seam (matrix SR / SL: it turns half as far as the arm it carries)
block("sho_r", "SR", (0.415, 0.470, 0.340), (-0.040, 0.0, -0.020), 41, bias=0.02, chip=0.17, bot=(0.78, 0.82), dust=0.6, edge=0.7, corner=0.5)
block("cap_r", "SRc", (0.405, 0.450, 0.160), (-0.040, 0.000, 0.165), 42, bias=0.02, chip=0.20, top=(0.66, 0.70), dust=0.5, turn=rot("y", -5.0), corner=0.6)
block("sho_l", "SL", (0.380, 0.435, 0.310), (0.035, 0.0, -0.020), 43, bias=0.02, chip=0.17, bot=(0.78, 0.82), dust=0.6, edge=0.7, corner=0.5)
block("cap_l", "SLc", (0.365, 0.415, 0.140), (0.035, 0.010, 0.145), 44, bias=0.02, chip=0.20, top=(0.66, 0.70), dust=0.5, turn=rot("y", 6.0), corner=0.6)
# the arms (built hanging down -Z from the joint)
for _n, _s, _k in (("r", -1, 1.0), ("l", 1, 0.94)):
    block(f"ua_{_n}", f"ua_{_n}", (0.235 * _k, 0.250 * _k, 0.290), (0.0, 0.0, -0.165), 50 + _s, bias=-0.05, chip=0.14)
    block(f"elb_{_n}", f"fa_{_n}", (0.200 * _k, 0.210 * _k, 0.150), (0.0, 0.0, -0.010), 52 + _s, reg="core", chip=0.2, caster=False)
    block(f"fa_{_n}", f"fa_{_n}", (0.300 * _k, 0.310 * _k, 0.262), (0.0, 0.0, -0.052), 55 + _s, bias=0.04, chip=0.13, top=(0.82, 0.84), dust=0.5, edge=0.7, corner=0.5)
    drum(f"band_{_n}", f"fa_{_n}", (0.176 * _k, 0.180 * _k), (0.172 * _k, 0.176 * _k), 0.066, (0.0, 0.0, -FA + 0.010), caster=False)
    block(f"palm_{_n}", f"hd_{_n}", (0.335 * _k, 0.330 * _k, 0.200), (0.0, 0.010, -FA - 0.125), 60 + _s, bias=0.05, chip=0.13, top=(0.92, 0.92), edge=0.7, corner=0.4)
    for _j in range(3):                                                                                              # the fingers, folded under
        block(f"fing{_j}_{_n}", f"hd_{_n}", (0.108 * _k, 0.200 * _k, 0.150), ((_j - 1) * 0.106 * _k, -0.082, -FA - 0.185), 64 + 3 * _j + _s, bias=0.01, chip=0.12, caster=False, corner=0.3, edge=0.7)
    block(f"thumb_{_n}", f"hd_{_n}", (0.105 * _k, 0.170 * _k, 0.160), (-_s * 0.148 * _k, -0.070, -FA - 0.130), 75 + _s, bias=0.0, chip=0.14, caster=False, corner=0.4)
# the legs
for _n, _s in (("r", -1), ("l", 1)):
    block(f"th_{_n}", f"th_{_n}", (0.260, 0.290, 0.260), (0.0, 0.0, -0.080), 80 + _s, bias=-0.10, chip=0.14)
    block(f"sh_{_n}", f"sh_{_n}", (0.260, 0.285, 0.240), (0.0, -0.012, -0.060), 83 + _s, bias=-0.04, chip=0.14, top=(0.92, 0.95), bot=(1.0, 0.95), dust=0.5, edge=0.7, corner=0.5)
    block(f"foot_{_n}", f"foot_{_n}", (0.300, 0.320, 0.130), (0.0, 0.010, 0.065), 86 + _s, bias=-0.03, chip=0.14, top=(0.88, 0.86), dust=0.6)
    for _j in range(3):
        block(f"toe{_j}_{_n}", f"foot_{_n}", (0.102, 0.120, 0.095), ((_j - 1) * 0.099, -0.160 - (0.014 if _j == 1 else 0.0), 0.048), 90 + 3 * _j + _s, bias=0.0, chip=0.12, caster=False, corner=0.3, edge=0.6)
# the deep of the joints: dark, no lines, gone once the pieces let go
for _nm, _m, _sz, _at in (("j_neck", "B", (0.26, 0.26, 0.18), (0.0, -0.130, 1.020)), ("j_waist", "P", (0.36, 0.28, 0.18), (0.0, 0.010, 0.480)),
                          ("j_sr", "SR", (0.22, 0.24, 0.20), (0.030, 0.0, -0.080)), ("j_sl", "SL", (0.21, 0.23, 0.18), (-0.030, 0.0, -0.080)),
                          ("j_hr", "th_r", (0.20, 0.22, 0.18), (0.0, 0.0, 0.0)), ("j_hl", "th_l", (0.20, 0.22, 0.18), (0.0, 0.0, 0.0)),
                          ("j_kr", "sh_r", (0.19, 0.20, 0.15), (0.0, 0.010, 0.0)), ("j_kl", "sh_l", (0.19, 0.20, 0.15), (0.0, 0.010, 0.0)),
                          ("j_ar", "sh_r", (0.18, 0.19, 0.12), (0.0, 0.0, -SH)), ("j_al", "sh_l", (0.18, 0.19, 0.12), (0.0, 0.0, -SH))):
    block(_nm, "J:" + _m, _sz, _at, 99, reg="core", chip=0.2, caster=False)

PN = {p["name"]: i for i, p in enumerate(PARTS)}
_off = 0
for _p in PARTS:
    _p["off"] = _off
    _off += len(_p["V"])
NV_ALL = _off
TRIS = np.concatenate([p["F"] + p["off"] for p in PARTS])
TRIS_LIST = [tuple(t) for t in TRIS.tolist()]
TFACE = np.concatenate([p["face"] for p in PARTS])
CAST_TRIS_LIST = [tuple(t) for p in PARTS if p["caster"] for t in (p["F"] + p["off"]).tolist()]
REST = np.concatenate([p["V"] for p in PARTS])
FEETV = np.concatenate([np.full(len(p["V"]), p["name"].startswith(("foot_", "toe"))) for p in PARTS])
F_PART = np.array([f[0] for f in FACES])
F_N = np.array([f[1] for f in FACES])
F_REG = np.array([PARTS[i]["reg"] for i in F_PART])
F_BIAS = np.array([PARTS[i]["bias"] for i in F_PART])
P_DUST = np.array([p["dust"] for p in PARTS])
P_CHIP = np.array([p["chips"] for p in PARTS])
_blks = sorted({p["blk"] for p in PARTS})
P_BLK = np.array([_blks.index(p["blk"]) for p in PARTS])
P_CORE = np.array([p["reg"] == RI["core"] for p in PARTS])
P_FOOT = np.array([p["name"].startswith(("foot_", "toe")) for p in PARTS])
CEN = {}                        # the middle of everything that hangs on one matrix: what it turns about as it falls
for _m in sorted({p["m"] for p in PARTS}):
    CEN[_m] = np.concatenate([p["V"] for p in PARTS if p["m"] == _m]).mean(0)

# the projection; S_PX and AY are fitted below, once the model can be posed
S_PX, AY = 100.0, 140.0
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


SLIDE, SINK = {}, {}         # what centres the heap in the cell and seats it on the ground row: measured per view
LEV = ("chest", "sho", "fore", "fist", "back", "eyes")


def lev(chest, sho=None, fore=None, fist=None, back=None, eyes=None):
    sho = chest if sho is None else sho
    fore = sho if fore is None else fore
    return dict(chest=chest, sho=sho, fore=fore, fist=fore if fist is None else fist, back=sho if back is None else back,
                eyes=chest if eyes is None else eyes)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=0.0, p_pitch=0.0, p_roll=0.0,       # the hips (and all above them)
        up=0, yaw=0.0, pitch=0.0, roll=0.0,                          # the trunk, about the waist (up: whole px)
        sho_up=0, h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0,        # the shoulders with the arms, the head: whole px on top of that
        hr=HR0.copy(), hl=HL0.copy(), hr_w=None, hl_w=None,          # the fists: in the trunk's space, or (_w) on the ground's
        pole_r=(0.45, 0.80, -0.15), pole_l=(0.45, 0.80, -0.15),      # where the elbows point (+x = outwards)
        feet=FEET0, knee_r=None, knee_l=None, tilt=None, seat=False,
        floor=0, heap=0.0, dull=0.0, lev=lev(2), dust=0, dust_at=None)


# ---- the walk: the left foot is put down in front on frame 0, the right on 4; the mass drops on to it a frame later.
DUTY = 0.625
STRIDE = (FEET0[1][1] - FEET0[0][1]) / 0.8          # so that the planted feet of frame 0 are the still's
WALK_Y0 = FEET0[0][1] + STRIDE / 2
W_BOB = [1, -3, -2, 1, 1, -3, -2, 1]                 # px
W_SHO = [0, 1, -1, -1, 0, 1, -1, -1]                 # the boulders and the arms follow late
STEP_UP = 0.075


def foot_path(p, x, toe, lift):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and put down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, WALK_Y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WALK_Y0 + STRIDE / 2 - STRIDE * ease(t), lift * math.sin(math.pi * t) ** 0.8, toe, 120.0 * lift * math.sin(math.pi * t) * (1 - 1.8 * t))


# ---- the attack: the right arm goes up over the head and the fist comes straight down in front, like a hammer.
# b px by units; hr in the trunk's space, hr_w on the ground's (it stays where the blow landed).
SLAM_AT = np.array([-0.085, -0.490, 0.150])
SLAM_FLOOR = 6                            # px below the feet's row that the blow may reach (the last row of the cell stays empty)
ATT = [
    None,
    # 1 the fist leaves the ground and comes up in front, the trunk leans away from it
    dict(b=(-2, 0.010), pitch=-3, yaw=-8, roll=2, h=(5, -2, 0), hr=(-0.390, -0.350, 0.760), pole_r=(1.0, 0.5, -0.5), hl=(0.480, -0.230, 0.370), lev=lev(1)),
    # 2 the top of it: the fist over its head, the elbow out
    dict(b=(-6, 0.030), pitch=-9, yaw=-10, roll=4, h=(7, 2, -2), hr=(-0.150, -0.050, 1.190), pole_r=(1.0, -0.1, 0.0), hl=(0.480, -0.260, 0.390), lev=lev(2)),
    # 3 THE BLOW
    dict(b=(-9, 0.016), pitch=16, yaw=10, roll=-9, h=(-8, -12, 5), hr_w=SLAM_AT, pole_r=(0.75, 0.8, 0.3), hl_w=(0.550, 0.060, 0.370), lev=lev(3), dust=1),
    # 4 held: it settles a pixel
    dict(b=(-10, 0.018), pitch=17, yaw=10, roll=-9, h=(-8, -12, 5), hr_w=SLAM_AT, pole_r=(0.75, 0.8, 0.3), hl_w=(0.550, 0.070, 0.360), lev=lev(3), dust=2),
    # 5 it heaves itself up, the fist comes off the ground
    dict(b=(-5, 0.010), pitch=10, yaw=5, roll=-4, h=(-4, -6, 2), hr=(-0.300, -0.460, 0.420), pole_r=(0.6, 0.8, 0.0), hl_w=(0.520, 0.000, 0.350), lev=lev(2), dust=3),
    dict(b=(-2, 0.004), pitch=4, yaw=2, roll=-1, h=(-1, -1, 0), hr=(-0.430, -0.380, 0.385), hl=(0.475, -0.180, 0.365), lev=lev(2)),
    None,     # 7 = the still, exactly
]


# ---- the death. Every piece has a place in the heap (its own ground space: the same heap from all eight cameras):
# (x, y of its middle, the height its lowest point lies at, yaw, pitch, roll, the frame it lets go, the frame it is down)
def limb_m(S, E, ref):
    return T(np.asarray(S, dtype=float)) @ R4(aim((0, 0, -1), (0, -1, 0), np.asarray(E, dtype=float) - np.asarray(S, dtype=float), ref))


HEAP = {
    "Bc":     (0.020, 0.120, 0.000, 22, 14, -9, 3.2, 5.0),
    "Bh":     (-0.360, 0.330, 0.000, -35, 30, 20, 3.4, 5.2),
    "Br":     (0.360, 0.280, 0.000, 38, 10, 62, 3.5, 5.3),
    "Bb":     (-0.080, 0.500, 0.000, 60, 65, 0, 3.6, 5.4),
    "Bp":     (0.020, -0.500, 0.000, 6, -42, 4, 3.0, 5.0),
    "P":      (0.370, -0.120, 0.000, -28, 40, 14, 3.4, 5.4),
    "SR":     (-0.390, -0.020, 0.000, 25, 40, -24, 3.0, 4.8),
    "SRc":    (-0.520, -0.330, 0.000, -50, 30, 8, 3.0, 5.2),
    "SL":     (0.480, 0.060, 0.000, -20, 34, 40, 3.1, 5.0),
    "SLc":    (0.240, 0.510, 0.000, 20, 50, 0, 3.1, 5.3),
    "ua_r":   (-0.560, 0.140, 0.000, 20, 88, 0, 3.0, 5.0),
    "fa_r":   (-0.300, 0.560, 0.000, -62, 74, 0, 3.0, 5.0),
    "hd_r":   (-0.350, -0.440, 0.000, 34, 10, 12, 3.0, 4.9),
    "ua_l":   (0.590, -0.220, 0.000, -40, 88, 0, 3.0, 5.0),
    "fa_l":   (0.520, 0.380, 0.000, 70, 84, 0, 3.0, 5.2),
    "hd_l":   (0.400, -0.420, 0.000, -30, 20, -14, 3.0, 5.1),
    "th_r":   (-0.500, 0.420, 0.000, 30, 80, 0, 3.6, 5.6),
    "sh_r":   (-0.090, 0.600, 0.000, 80, 90, 0, 3.8, 5.8),
    "foot_r": (-0.620, -0.080, 0.000, 62, 4, 10, 3.8, 5.6),
    "th_l":   (0.080, 0.580, 0.000, 10, 85, 0, 3.6, 5.6),
    "sh_l":   (0.430, 0.520, 0.000, -60, 90, 0, 3.8, 5.8),
    "foot_l": (0.590, -0.400, 0.000, -60, 4, 8, 3.8, 5.6),
    "H":      (0.010, 0.040, 0.380, 12, 14, -8, 3.3, 5.4),
}
SAME = {"Bb": "B", "Br": "B", "Bc": "B", "Bp": "B", "Bh": "B", "SRc": "SR", "SLc": "SL", "hd_r": "fa_r", "hd_l": "fa_l"}       # pieces that move as one until they let go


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


def lay(m, x, y, base, yaw, pitch, roll):
    """The matrix that lays the piece hanging on `m` down with its middle at (x, y) and its lowest point at `base`."""
    R = ypr(yaw, pitch, roll)
    c = CEN[m]
    V = (np.concatenate([p["V"] for p in PARTS if p["m"] == m]) - c) @ R.T
    return T((x, y, base - V[:, 2].min())) @ R4(R) @ T(-c)


def heap_mats(sq):
    return {k: lay(k, v[0] * sq, v[1] * sq, *v[2:6]) for k, v in HEAP.items()}


def heap_width(Ms):
    """Its widest from any of the eight cameras."""
    P = np.concatenate([xform(Ms[p["m"]], p["V"]) for p in PARTS if p["m"] in Ms])
    return max(float(np.ptp(P @ rot("z", a)[0])) for a in range(0, 180, 45))


HEAP_SQ = 1.0                # the heap is drawn together until it fits the cell from every side
while heap_width(heap_mats(HEAP_SQ)) > 1.500 and HEAP_SQ > 0.6:
    HEAP_SQ -= 0.01
HEAP_M = heap_mats(HEAP_SQ)


def fall_to(Ms, Mh, c, t):
    """A piece on its way from where it hung (Ms) to where it lies (Mh): it turns about its own middle (c, its own
    space), drifts across at a constant speed and FALLS (faster and faster)."""
    cs, ch = xform(Ms, c), xform(Mh, c)
    p = np.array([cs[0] + (ch[0] - cs[0]) * t, cs[1] + (ch[1] - cs[1]) * t, cs[2] + (ch[2] - cs[2]) * t * t])
    return T(p) @ R4(rot_between(Ms[:3, :3], Mh[:3, :3], t)) @ T(-np.asarray(c))


D_POSE = [
    None,
    # 1 struck: it rocks back, the light goes out of its hands
    dict(b=(-1, 0.020), pitch=-6, roll=3, h=(0, -8, 3), hr=(-0.480, -0.260, 0.380), hl=(0.490, -0.160, 0.380), lev=lev(2, 1, 0, 0, 1, 2)),
    # 2 its knees go: it sags
    dict(b=(-12, 0.020), pitch=8, roll=-2, h=(0, 10, -4), hr=(-0.470, -0.330, 0.400), hl=(0.480, -0.240, 0.400), lev=lev(1, 0, 0, 0, 0, 1)),
    # 3 on its knees, head down, only the chest still glows
    dict(bz=-0.225, by=0.030, pitch=9, roll=-4, h=(0, 26, -8), hr_w=(-0.460, -0.270, 0.150), hl_w=(0.480, -0.220, 0.150), lev=lev(1, 0, 0, 0, 0, 0),
         feet=((0.215, 0.215, 0.0, 10.0, 62.0), (-0.215, 0.235, 0.0, -12.0, 62.0)), knee_r=(0.1, -1.0, -0.25), knee_l=(0.1, -1.0, -0.25)),
]
KNEEL = D_POSE[3]

# ---- the entrance, facing s (20 frames): the hands are given on the ground's space throughout
CROUCH = dict(bz=-0.235, by=0.030, pitch=15, yaw=8, roll=-5, h=(0, 24, 0), hr_w=(-0.230, -0.430, 0.150), hl_w=(0.530, -0.200, 0.200),
              pole_r=(1.0, 0.5, 0.2), pole_l=(0.7, 0.8, 0.1),
              feet=((0.225, -0.170, 0.0, 14.0, 0.0), (-0.215, 0.235, 0.0, -14.0, 58.0)), knee_r=(0.15, -1.0, -0.25), knee_l=(0.35, -1.0, 0.3))
CRASH_N = 20


def spec_to(C, k):
    """Lay one of the hand-written poses over the channels."""
    if "b" in k:
        C["b"] = (0.0, k["b"][1], px_up(k["b"][0]))
    if "bz" in k:
        C["b"] = (k.get("bx", 0.0), k.get("by", 0.0), k["bz"])
    h = k.get("h", (0.0, 0.0, 0.0))
    C.update(h_yaw=h[0], h_pitch=h[1], h_roll=h[2])
    for n_ in ("yaw", "pitch", "roll", "p_pitch", "p_roll", "p_yaw", "lev", "dust", "dust_at", "feet", "knee_r", "knee_l", "tilt", "seat", "up", "sho_up"):
        if n_ in k:
            C[n_] = k[n_]
    for n_ in ("hr", "hl", "hr_w", "hl_w", "pole_r", "pole_l"):
        if n_ in k:
            C[n_] = np.array(k[n_], dtype=float)
    return C


def channels(anim, f, view_deg):
    C = base_pose()
    f = int(f) % (CRASH_N if anim == "crash" else FRAMES)
    ph = 2 * math.pi * f / FRAMES
    s = math.sin(ph)
    if anim == "idle":
        C.update(up=[0, 0, 1, 2, 2, 1, 0, 0][f], sho_up=[0, 0, -1, -1, 0, 1, 1, 0][f], lev=lev([2, 3, 3, 2, 2, 1, 1, 2][f]))
    elif anim == "walk":
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3], STEP_UP)              # the left foot lands on 0
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], STEP_UP)        # the right on 4
        sw = math.cos(ph - 0.7)
        C.update(b=(0.034 * math.sin(ph - 0.25), 0.0, px_up(W_BOB[f])), p_roll=3.2 * math.sin(ph - 0.25), p_yaw=3.0 * s, yaw=-5.0 * s, h_yaw=2.0 * s,
                 h_roll=-3.0 * math.sin(ph - 0.25), sho_up=W_SHO[f],
                 hr=HR0 + (0.0, -0.085 * sw, 0.012 * (1 + sw)), hl=HL0 + (0.0, 0.085 * sw, 0.012 * (1 - sw)), feet=(fl, fr))
    elif anim == "attack":
        if f in (0, FRAMES - 1):       # it starts and ends on the still itself
            return channels("idle", 0, view_deg)
        spec_to(C, ATT[f])
        C["floor"] = SLAM_FLOOR
    elif anim == "death":
        if f == 0:
            return channels("idle", 0, view_deg)
        spec_to(C, D_POSE[min(f, 3)])
        C["heap"] = float(f) if f > 3 else 0.0
        if f > 3:
            C["lev"] = lev(0)
            C["dull"] = (0.05, 0.09, 0.12, 0.12)[f - 4]
        C["dust"], C["dust_at"] = (1 if f == 4 else 2 if f == 5 else 0), (0.0, -0.05)
    elif anim == "crash":
        crash(C, f)
    return C


def crash(C, f):
    L0 = lev(0)
    C["floor"] = 4
    if f <= 1:                 # falling, a boulder: knees and fists drawn up, head down, no light; two tilts
        spec_to(C, dict(bz=-0.10, pitch=44, roll=(-4, 5)[f], h=(0, 26, 0), hr=(-0.300, -0.420, 0.640), hl=(0.290, -0.430, 0.620), pole_r=(1.0, 0.5, -0.3), pole_l=(1.0, 0.5, -0.3),
                        feet=((0.175, -0.240, 0.230, 6.0, 12.0), (-0.175, -0.200, 0.260, -6.0, 18.0)), tilt=(-7.0, 8.0)[f], seat=True, lev=L0))
        return
    still = still_hands()
    if f == 2:                 # IMPACT: as low as it goes
        spec_to(C, dict(CROUCH, bz=-0.275, pitch=40, h=(0, 30, 0), hl_w=(0.560, 0.330, 0.720), pole_l=(0.6, 0.2, 0.7), lev=L0))
    elif f == 3:               # the rebound
        spec_to(C, dict(CROUCH, bz=-0.205, pitch=10, h=(0, 20, 0), hl_w=(0.560, 0.060, 0.420), lev=L0))
    elif f <= 9:
        i = f - 4
        L = [L0, lev(1, 0), lev(2, 1, 1, 0, 1, 0), lev(2, 2, 2, 1, 2, 0), lev(2, 2, 2, 2, 2, 2), lev(2)][i]
        spec_to(C, dict(CROUCH, lev=L))
        if f == 9:             # the head lifts
            C.update(h_pitch=-10.0)
    else:
        A = dict(CROUCH, h=(0, -10, 0))
        S = dict(bz=0.0, by=0.0, pitch=0, yaw=0, roll=0, h=(0, 0, 0), hr_w=still[0], hl_w=still[1], pole_r=(0.45, 0.80, -0.15), pole_l=(0.45, 0.80, -0.15), feet=FEET0,
                 knee_r=(0.35, -1.0, 0.15), knee_l=(0.35, -1.0, 0.15))
        TALL = dict(S, bz=0.022, by=0.020, pitch=-13, h=(0, -4, 0), hr_w=(-0.545, -0.040, 0.450), hl_w=(0.570, -0.030, 0.460), pole_r=(0.6, 0.8, 0.0), pole_l=(0.6, 0.8, 0.0))
        mix = lambda a, b, t: {k_: (tuple(tuple(np.array(x) * (1 - t) + np.array(y) * t) for x, y in zip(a[k_], b[k_])) if k_ == "feet"
                                    else np.asarray(a[k_], dtype=float) * (1 - t) + np.asarray(b[k_], dtype=float) * t) for k_ in S}
        if f == 10:            # the fist comes up off the floor
            Kp = dict(A, hr_w=(-0.350, -0.440, 0.270), pitch=13, bz=-0.215)
            L = lev(2)
        elif f == 11:
            Kp, L = mix(dict(A, hr_w=(-0.400, -0.410, 0.300)), S, 0.38), lev(2)
        elif f == 12:
            Kp, L = mix(dict(A, hr_w=(-0.430, -0.380, 0.340)), S, 0.66), lev(2)
        elif f == 13:
            Kp, L = mix(S, TALL, 0.25), lev(2)
        elif f <= 16:
            Kp, L = dict(TALL), lev(3)
        elif f == 17:
            Kp, L = mix(S, TALL, 0.45), lev(3)
        else:
            Kp, L = mix(S, TALL, -0.10), lev(2)
        spec_to(C, dict(Kp, lev=L))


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


TINY = S4(1e-3, 1e-3, 1e-3)
FOOT_V = {n_: np.concatenate([p["V"] for p in PARTS if p["m"] == f"foot_{n_}"]) for n_ in "rl"}
FIST_V = {n_: np.concatenate([p["V"] for p in PARTS if p["name"].startswith(("palm_" + n_, "thumb_" + n_)) or (p["name"].startswith("fing") and p["name"].endswith(n_))]) for n_ in "rl"}
UA_REST = {}                 # how each upper arm is turned against the trunk at rest


def raise_by(Mloc, V, ROOT, floor):
    """How far (model units, up) a foot or a fist must be raised as a whole so that nothing of it is drawn below the row it may reach."""
    P = xform(ROOT, xform(Mloc, V))
    low = (BOT_ROW + floor - 0.1 - AY) / S_PX + float((P @ UPV).min())
    return max(0.0, -low) / math.cos(ELEV)


def trunk(C):
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = T((0, 0, px_up(C["up"]))) @ Pm @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    return Pm, B


def still_hands():
    _, B = trunk(base_pose())
    return xform(B, HR0), xform(B, HL0)


def pose(anim, f, view_deg):
    """-> dict: world vertices, the matrices of the pieces, the effects of one frame."""
    C = channels(anim, f, view_deg)
    ROOT = R4(rot("z", view_deg)) @ T((0.0, ROOT_Y, 0.0))
    if C["tilt"] is not None:
        ROOT = ROOT @ T((0, 0, 0.5)) @ R4(rot("y", C["tilt"])) @ T((0, 0, -0.5))
    Pm, B = trunk(C)
    Bs = T((0, 0, px_up(C["sho_up"]))) @ B
    H = T(xform(T((0, 0, px_up(C["h_up"]))) @ B, NECK)) @ R4(B[:3, :3] @ ypr(C["h_yaw"], C["h_pitch"] - HUNCH, C["h_roll"]))
    M = {"B": B, "P": Pm, "H": H}
    reach = {}
    for n_, sgn, sh0 in (("r", -1.0, SHO_R), ("l", 1.0, SHO_L)):
        sho = xform(Bs, sh0)
        pole = B[:3, :3] @ (np.array(C["pole_" + n_], dtype=float) * (sgn, 1, 1))
        Hd = xform(Bs, C["h" + n_]) if C[f"h{n_}_w"] is None else np.array(C[f"h{n_}_w"], dtype=float)
        for _ in range(2):
            El, Hr, p = ik2(sho, Hd, UA, FA + FIST, pole)
            Mu, Mf = limb_m(sho, El, -p), limb_m(El, Hr, -p)
            up_ = raise_by(Mf, FIST_V[n_], ROOT, C["floor"]) if AY > -1e4 and not C["seat"] else 0.0
            if up_ <= 0:
                break
            Hd = Hr + (0.0, 0.0, up_)
        M[f"ua_{n_}"], M[f"fa_{n_}"] = Mu, Mf
        rel = B[:3, :3].T @ Mu[:3, :3]
        UA_REST.setdefault(n_, rel)
        Q = B[:3, :3] @ rel @ UA_REST[n_].T
        M["S" + n_.upper()] = T(sho) @ R4(rot_between(B[:3, :3], Q, 0.5))
        reach[n_] = Hr
    for n_, sgn, ft, hipv in (("l", 1.0, C["feet"][0], HIP_L), ("r", -1.0, C["feet"][1], HIP_R)):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        if pit > 25:               # on its toes: they stand on the floor
            Fm = T((0, 0, z - xform(Fm, FOOT_V[n_])[:, 2].min())) @ Fm
        if AY > -1e4 and not C["seat"]:
            Fm = T((0.0, 0.0, raise_by(Fm, FOOT_V[n_], ROOT, C["floor"]))) @ Fm
        hip, ank = xform(Pm, hipv), xform(Fm, ANKLE)
        kp = C["knee_" + n_]
        Kn, An, p = ik2(hip, ank, TH, SH, np.array((0.35, -1.0, 0.15) if kp is None else kp, dtype=float) * (sgn, 1, 1))
        M[f"th_{n_}"], M[f"sh_{n_}"], M[f"foot_{n_}"] = limb_m(hip, Kn, p), limb_m(Kn, An, p), Fm

    for a_, b_ in SAME.items():
        M[a_] = M[b_]
    hp = C["heap"]
    let = set()
    for k_, v in HEAP.items():
        t = min(max((hp - v[6]) / (v[7] - v[6]), 0.0), 1.0) if hp > 0 else 0.0
        if t > 0:
            let.add(k_)
            M[k_] = fall_to(M[k_], HEAP_M[k_], CEN[k_], t)
    for p in PARTS:
        if p["m"].startswith("J:"):
            M[p["m"]] = M[p["m"][2:]] @ TINY if hp > 0 else M[p["m"][2:]]

    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        Vr = xform(M[p["m"]], p["V"])
        if hp > 0:
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.0)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    shift = np.zeros(3)
    if hp > 0:               # the heap is moved whole: centred in the cell, its lowest point on the ground row
        e_ = ease((hp - 3.0) / 2.6)
        shift = np.array([SLIDE.get(view_deg, 0.0) * e_, SINK.get(view_deg, 0.0) * e_, 0.0])
    over = (BOT_ROW + C["floor"] - 0.05 - AY) / S_PX + (W + shift) @ UPV            # < 0: this vertex would fall below the ground row
    lo = float(over.min())
    if C["seat"]:            # in the air: its lowest point is held on the ground row, the game moves it
        shift = shift + (0.0, 0.0, -(lo - C["floor"] / S_PX) / math.cos(ELEV))
        over = np.maximum(over, 0.0)
    W += shift
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Mw = {k: T(shift) @ ROOT @ v for k, v in M.items()}

    fx = []       # effects: (point in the world, colour key, shape), drawn as small clusters of hard pixels
    if C["dust"]:
        kd = C["dust"]
        at = reach["r"][:2] if C["dust_at"] is None else C["dust_at"]
        cen, n_, r0 = xform(ROOT, np.array([at[0], at[1], 0.0])) + shift, 18, 0.22 if C["dust_at"] is None else 0.42
        for i in range(9):       # chips of stone thrown out of the floor: out and up, and down again
            a = 2 * math.pi * (i + 0.7 * hash1(i + 3)) / 9
            r = r0 * (0.80 + 0.36 * kd) * (0.75 + 0.5 * hash1(i + 17))
            z = (0.05, 0.10, 0.0)[kd - 1] * (0.4 + 1.2 * hash1(i + 29))
            fx.append((cen + (r * math.cos(a), r * math.sin(a), z), "dust", 5 if i % 3 == 0 else 6 if i % 3 == 1 else 7))
    return dict(view=view_deg, anim=anim, f=f, W=W, C=C, M=Mw, fx=fx, reach=reach, lo=lo, let=let, pelvis=xform(ROOT @ Pm, (0.0, 0.0, Z_HIP)))


def seat_heap(view_deg):
    """Measure, for this view (AY is set), what centres the heap in the cell and puts its lowest point on the ground row."""
    SLIDE[view_deg] = SINK[view_deg] = 0.0
    P = pose("death", FRAMES - 1, view_deg)
    SLIDE[view_deg] = -float(P["W"][:, 0].min() + P["W"][:, 0].max()) / 2
    SINK[view_deg] = -P["lo"] / math.sin(ELEV)


# ---- the fit: facing south, standing, the top of the figure lands on row TOP_ROW + 1 and its lowest
# point on row BOT_ROW - 1 (the outline takes a row each way)
def _fit():
    global S_PX, AY, PXZ
    AY = -1e5
    W = pose("idle", 0, 0)["W"]
    top, bot = (W @ UPV).max(), (W @ UPV).min()
    S_PX = float(arg("--scale", (BOT_ROW - 0.1 - (TOP_ROW + 1 + 0.35)) / (top - bot)))
    AY = TOP_ROW + 1 + 0.35 + S_PX * top
    PXZ = 1.0 / (S_PX * math.cos(ELEV))


_fit()
_fit()
M_BODY = pose("idle", 0, 0)["M"]          # every piece's matrix in the still, facing s: what the marks are laid out from
print(f"{TAG} the heap is drawn together to {HEAP_SQ:.2f}: {heap_width(HEAP_M) * S_PX:.0f} px at its widest")
print(f"{TAG} model: {len(PARTS)} blocks, {len(FACES)} faces, {len(TRIS)} tris; cell {CELL}, anchor ({CELL // 2}, {BOT_ROW}); scale {S_PX:.2f} px/unit, origin row {AY:.2f}")


# -------------------------------------------------------------------- marks ---
# Runes, cracks, rivets and eyes: strokes cut into one face of one block.
MARKS = []       # dict(part, kind, key (whose light), n, c, lines: polylines, all in the block's own space)


def face_of(name, want, big=0.5):
    """The face of a block that looks most the way `want` points in the still (the body's space); large faces are preferred."""
    p = PARTS[PN[name]]
    w = M_BODY[p["m"]][:3, :3].T @ unitv(want)
    return max(p["polys"], key=lambda q: float(q["n"] @ w) * (q["area"] ** big) if q["n"] @ w > 0.3 else float(q["n"] @ w) * 1e-6)


def face_axes(name, q):
    up = M_BODY[PARTS[PN[name]]["m"]][:3, :3].T @ np.array([0, 0, 1.0])
    if abs(q["n"] @ up) > 0.95:
        up = M_BODY[PARTS[PN[name]]["m"]][:3, :3].T @ np.array([0, 1.0, 0])
    v = unitv(up - q["n"] * float(up @ q["n"]))
    return np.cross(v, q["n"]), v


GLYPH = {        # strokes in a box of -1..1 across, -1..1 up
    "ward": [[(0, 1.0), (0, -1.0)], [(0, 1.0), (0.72, 0.36), (0, -0.28), (-0.72, 0.36), (0, 1.0)], [(-0.72, -0.92), (0, -0.44), (0.72, -0.92)]],
    "fork": [[(0, 1), (0, -1)], [(-0.9, 0.9), (0, 0.05), (0.9, 0.9)]],
    "gate": [[(-0.8, -1), (0.8, 0.25), (0, 1), (-0.8, 0.25), (0.8, -1)]],
    "bars": [[(0, 1), (0, -1)], [(-0.85, 0.45), (0.85, 0.45)], [(-0.55, -0.35), (0.55, -0.35)]],
    "hail": [[(0, 1), (0, -1)], [(-0.85, 0.42), (0.85, -0.18)]],
    "eye":  [[(0, 0.95), (0.95, 0), (0, -0.95), (-0.95, 0), (0, 0.95)]],
    "arrow": [[(0, 1), (0, -1)], [(-0.9, 0.15), (0, 1), (0.9, 0.15)]],
    "roots": [[(0, 1), (0, -0.1)], [(-0.9, -0.95), (0, -0.1), (0.9, -0.95)]],
}


def rune(name, want, glyph, w, h, key, kind="small", off=(0.0, 0.0), big=0.5):
    q = face_of(name, want, big)
    u, v = face_axes(name, q)
    c = q["c"] + u * off[0] + v * off[1]
    MARKS.append(dict(part=PN[name], kind=kind, key=key, n=q["n"], c=c, face=q["id"],
                      lines=[[c + u * (x * w / 2) + v * (y * h / 2) for x, y in ln] for ln in GLYPH[glyph]]))


def crack(name, want, seed, size=0.6, big=0.5, fork=True, corner=None):
    """A crack that starts at a corner of the face and wanders in."""
    q = face_of(name, want, big)
    L = q["loop"]
    a = L[int(rnd(seed, 1) * len(L)) % len(L) if corner is None else corner % len(L)]
    d = (q["c"] - a) * size * 1.5
    side = np.cross(q["n"], d)
    pts, n = [a + 0.04 * d], 4
    for i in range(1, n + 1):
        pts.append(a + d * (i / n) + side * (0.34 * (rnd(seed, 10 + i) - 0.5) * (1 if i % 2 else -1)))
    lines = [pts]
    if fork:
        lines.append([pts[2], pts[2] + d * 0.16 + side * (0.24 if rnd(seed, 30) > 0.5 else -0.24)])
    MARKS.append(dict(part=PN[name], kind="crack", key=None, n=q["n"], c=q["c"], face=q["id"], lines=lines))


rune("plate", (0, -1, 0.15), "ward", 0.255, 0.275, "chest", "big", (0.0, -0.004))
rune("sho_r", (-0.35, -1.0, 0.1), "fork", 0.115, 0.150, "sho")
rune("sho_l", (0.35, -1.0, 0.1), "gate", 0.110, 0.145, "sho")
rune("sho_r", (-0.35, 1.0, 0.1), "arrow", 0.105, 0.120, "sho", "small", (0.0, 0.080))
rune("sho_l", (0.35, 1.0, 0.1), "bars", 0.100, 0.125, "sho", "small", (0.0, 0.015))
rune("fa_r", (-0.7, -0.7, 0.0), "bars", 0.090, 0.130, "fore")
rune("fa_l", (0.7, -0.7, 0.0), "hail", 0.085, 0.130, "fore")
rune("palm_r", (-1.0, -0.3, 0.0), "eye", 0.100, 0.100, "fist")
rune("palm_l", (1.0, -0.3, 0.0), "eye", 0.095, 0.095, "fist")
rune("spine2", (0, 1.0, 0.2), "roots", 0.105, 0.115, "back")
rune("spine1", (0, 1.0, 0.1), "eye", 0.100, 0.100, "back")
rune("spine0", (0, 1.0, 0.0), "arrow", 0.090, 0.100, "back")
for _nm, _w, _s, _z in (("cap_r", (-0.1, -0.3, 1.0), 41, 0.7), ("hump", (0.0, -0.3, 1.0), 42, 0.6), ("chest", (-0.5, -1, 0.2), 3, 0.7), ("ribs", (0.4, -1, 0), 5, 0.7), ("chest", (0.8, 0.2, 0.0), 8, 0.6), ("hump", (0.5, 0.8, 0.5), 9, 0.8),
                        ("sho_r", (-0.8, 0.0, 0.5), 12, 0.6), ("sho_l", (0.2, -0.6, 0.6), 14, 0.7), ("cap_l", (0.2, -0.4, 1.0), 15, 0.7), ("fa_l", (0.3, 1.0, 0), 17, 0.7),
                        ("fa_r", (0.3, -1.0, 0), 18, 0.6), ("ua_r", (-0.6, -0.6, 0), 19, 0.8), ("ua_l", (0.8, 0.3, 0), 21, 0.8), ("palm_r", (0.0, 1.0, 0), 22, 0.7),
                        ("th_l", (0.3, -1.0, 0), 24, 0.7), ("sh_r", (0.0, -1.0, 0), 25, 0.7), ("sh_l", (0.2, 1.0, 0.1), 26, 0.7), ("crown", (-0.3, -0.5, 1.0), 57, 0.7),
                        ("pelvis", (0.3, 1.0, 0), 28, 0.6), ("chest", (-0.6, 1.0, 0), 29, 0.6), ("ribs", (-0.6, 1.0, 0), 31, 0.6)):
    crack(_nm, _w, _s, _z)
for _n, _k in (("r", 1.0), ("l", 0.94)):       # the rivets of the bands: one on every second face
    _p = PARTS[PN[f"band_{_n}"]]
    for _i, _q in enumerate([q for q in _p["polys"] if abs(q["n"][2]) < 0.5]):
        if _i % 2 == 0:
            MARKS.append(dict(part=PN[f"band_{_n}"], kind="rivet", key=None, n=_q["n"], c=_q["c"], face=_q["id"], lines=[[_q["c"], _q["c"]]]))
for _sx in (-1, 1):                            # the eyes: two slits in the black under the brow; the outer end wraps round the corner
    _c = np.array([_sx * 0.056, -0.136, 0.044])
    MARKS.append(dict(part=PN["face"], kind="eye", key="eyes", n=np.array([0, -1.0, 0]), c=_c, face=None,
                      lines=[[_c + (_sx * 0.026, 0, 0.006), _c - (_sx * 0.018, 0, 0.004)]]))
    _c = np.array([_sx * 0.101, -0.112, 0.048])                                       # ... where it is seen from the side
    MARKS.append(dict(part=PN["face"], kind="eye", key="eyes", n=np.array([_sx, 0.0, 0]), c=_c, face=None, lines=[[_c + (0, 0.004, 0), _c - (0, 0.012, 0)]]))

HOLD = 16.0                  # degrees a block may have turned from the still before its marks are laid out again
HELD = {}                    # per view: which small runes the slam (attack 3) shows; the held frame after it shows the same ones
STILL_SEEN = {}              # per view: how much of each small rune the still shows
STILL_M, MARK_ON = {}, {}    # per view: the pieces' matrices in the still; which marks it shows


def layout(M, mk):
    """The end points of a mark's strokes, in whole pixels from its middle."""
    o = project(xform(M, mk["c"]))
    return [np.round(project(xform(M, np.array(ln))) - o).astype(int) for ln in mk["lines"]]


def seg_pixels(p, q, r):
    """{(x, y): distance} of the pixels within r of the segment p-q."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    L2 = float(d @ d)
    out = {}
    for y in range(int(min(p[1], q[1]) - r - 1), int(max(p[1], q[1]) + r + 2)):
        for x in range(int(min(p[0], q[0]) - r - 1), int(max(p[0], q[0]) + r + 2)):
            t = 0.0 if L2 == 0 else min(max(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / L2, 0.0), 1.0)
            e = math.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1])
            if e <= r:
                out[(x, y)] = e
    return out


def thin(p, q):
    """The pixels of a thin line p-q."""
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])))
    return [(int(math.floor(p[0] + (q[0] - p[0]) * i / max(n, 1) + 0.5)), int(math.floor(p[1] + (q[1] - p[1]) * i / max(n, 1) + 0.5))) for i in range(n + 1)]


def draw_marks(img, B, P):
    view, C = P["view"], P["C"]
    for i, mk in enumerate(MARKS):
        m = PARTS[mk["part"]]["m"]
        M, M0 = P["M"][m], STILL_M[view][m]
        turned = rot_angle(M0[:3, :3], M[:3, :3])
        same = turned < HOLD
        held = HELD.get((view, i)) if (P["anim"], P["f"]) == ("attack", 4) and mk["kind"] == "small" else None
        if held is not None:
            if not held[0]:
                continue
            same = held[1]
        elif (P["anim"], P["f"]) == ("attack", 3):
            HELD[(view, i)] = (False, same)
        if held is None and not (MARK_ON[(view, i)] if same else float((M[:3, :3] @ mk["n"]) @ VIEW) > (0.35 if mk["kind"] == "big" else 0.52)):
            continue
        lines = layout(M0 if same else M, mk)
        ax, ay = np.floor(project(xform(M, mk["c"]))).astype(int)
        part_ok = B["part"] == mk["part"]

        def put(x, y, c, only=None):
            X, Y = ax + x, ay + y
            if 0 < X < CELL - 1 and 0 < Y < CELL - 1 and part_ok[Y, X] and (only is None or img[Y, X] in only):
                img[Y, X] = c

        kind = mk["kind"]
        if kind == "crack":
            for ln in lines:
                for a, b in zip(ln[:-1], ln[1:]):
                    for x, y in thin(a, b):
                        put(x, y, C_JOINT)
        elif kind == "rivet":
            put(0, 0, C_RIVET)
        else:
            heart, body, wall = LIT[C["lev"][mk["key"]]]
            if kind == "eye":
                if C["lev"]["eyes"] == 0:
                    continue
                pts = [q for ln in lines for a, b in zip(ln[:-1], ln[1:]) for q in thin(a, b)]
                for x, y in pts:
                    put(x, y + 1, body)
                for x, y in pts:
                    put(x, y, heart)
                continue
            r = (2.3, 1.45, 0.6) if kind == "big" else (1.45, 0.75, 0.0)
            best = {}
            for ln in lines:
                for a, b in zip(ln[:-1], ln[1:]):
                    for q, e in seg_pixels(a, b, r[0]).items():
                        best[q] = min(best.get(q, 9.0), e)
            if kind == "small":      # outside the loops a small rune is seen whole, or as much of it as in the still, or not at all: no scraps
                seen = [bool(part_ok[min(max(ay + y, 0), CELL - 1), min(max(ax + x, 0), CELL - 1)]) for (x, y), e in best.items() if e <= r[1]]
                part_ = sum(seen) / len(seen)
                if P.get("first"):
                    STILL_SEEN[(view, i)] = part_
                elif held is None and P["anim"] not in ("idle", "walk") and part_ < (0.80 if not same else min(0.80, 0.85 * STILL_SEEN.get((view, i), 1.0))):
                    continue
            if (P["anim"], P["f"]) == ("attack", 3):
                HELD[(view, i)] = (True, same)
            for (x, y), e in best.items():
                put(x, y, wall if e > r[1] else body if e > r[2] else heart if kind == "big" else body)
            if kind == "small":
                for ln in lines:                    # the heart of a small rune: where its strokes turn
                    for a, b in zip(ln[:-1], ln[1:]):
                        put(int(round((a[0] + b[0]) / 2)), int(round((a[1] + b[1]) / 2)), heart)
                    for q in ln:
                        put(int(q[0]), int(q[1]), heart)


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())
CHIP_CELL = np.array([0.150, 0.150, 0.050])      # slate: the flakes lie flat


def chips_of(R, part):
    """Every point of a block belongs to one flake of a broken pattern in the block's own space: -1 a flake struck off (a tone
    darker), +1 a raised one, 0 the plane itself. Also a second number for the edges and the frost."""
    Q = R / CHIP_CELL + part[:, None] * 7.13
    I = np.floor(Q)
    best, who = np.full(len(R), 1e9), np.zeros(len(R))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                J = I + (dx, dy, dz)
                h = _h3(J[:, 0], J[:, 1], J[:, 2])
                c = J + np.stack([h, _h3(J[:, 0] + 31, J[:, 1], J[:, 2]), _h3(J[:, 0], J[:, 1] + 47, J[:, 2])], 1)
                d = ((Q - c) ** 2).sum(1)
                m = d < best
                best = np.where(m, d, best)
                who = np.where(m, _h3(J[:, 0], J[:, 1], J[:, 2] + 91), who)
    return np.where(who < 0.16, -1, np.where(who > 0.90, 1, 0)), who


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell. A pixel is the face most of its samples fall on."""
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
    tri = TRIS[idx[hi]]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1 = (d11 * d20 - d01 * d21) / den
    b2 = (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2
    rest = REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None]
    fid = TFACE[idx[hi]]
    gn = np.cross(v0, v1)
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    # cast shadows of the big blocks, towards the key
    so = loc + gn * 0.008 + KEY * 0.004
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    for q, o in enumerate(so.tolist()):
        shadow[q] = src(o, _KEY, 2.5)[0] is not None

    def full(vals, fill, dtype, tail=()):
        a = np.full((h * w,) + tail, fill, dtype=dtype)
        a[hi] = vals
        return a.reshape((y1 - y0, K, x1 - x0, K) + tail).swapaxes(1, 2).reshape((y1 - y0, x1 - x0, K * K) + tail)

    Fi = full(fid, -1, np.int64)
    votes = (Fi[..., :, None] == Fi[..., None, :]).sum(-1) * np.where(Fi >= 0, REG_W[F_REG[np.maximum(Fi, 0)]], 0.0)
    rep = votes.argmax(-1)[..., None]
    pick = lambda a: np.take_along_axis(a, rep, -1)[..., 0]
    face = pick(Fi)
    same = Fi == face[..., None]
    ns = np.maximum(same.sum(-1), 1)
    cov = (Fi >= 0).mean(-1)
    dep = (full(dist[hi], 0.0, np.float64) * same).sum(-1) / ns
    shad = (full(shadow, False, bool) & same).sum(-1) / ns
    rp = np.stack([(full(rest[:, k], 0.0, np.float64) * same).sum(-1) / ns for k in range(3)], -1)
    f_ = np.maximum(face, 0)
    chip, who = chips_of(rp.reshape(-1, 3), F_PART[f_].ravel())

    def place(a, fill, dtype):
        o = np.full((CELL, CELL), fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, np.float64), face=place(np.where(cov > 0, face, -1), -1, np.int64),
                part=place(np.where(cov > 0, F_PART[f_], -1), -1, np.int64), dep=place(np.where(cov > 0, dep, 99.0), 99.0, np.float64),
                shad=place(shad, 0.0, np.float64), chip=place(chip.reshape(face.shape), 0, np.int64), who=place(who.reshape(face.shape), 0.0, np.float64))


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


JOIN, DEEP = 0.014, 0.060        # nearer than JOIN two blocks touch: one of them (always the same) gives the joint; farther than DEEP it is a gap
SHAPES = {5: ((0, 0, "dust"), (1, 0, "dust"), (2, 0, "dust"), (3, 0, "dim"), (0, 1, "dim"), (1, 1, "dim"), (2, 1, "dim"), (3, 1, "chip"), (1, 2, "chip"), (2, 2, "chip")),     # chips of stone
          6: ((0, 0, "dust"), (1, 0, "dust"), (2, 0, "dim"), (0, 1, "dim"), (1, 1, "chip"), (2, 1, "chip")), 7: ((0, 0, "dust"), (1, 0, "dim"), (0, 1, "dim"), (1, 1, "chip"))}


def step(v, prev):
    """Light -> tone, face by face; a face keeps the tone it had until the light on it has clearly changed."""
    t = (v[:, None] > TONES).sum(1)
    if prev is None:
        return t
    lo = np.concatenate([[-99.0], TONES])[prev] - T_HYST
    hi = np.concatenate([TONES, [99.0]])[prev] + T_HYST
    return np.where((v > lo) & (v < hi), prev, t)


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    # ---- the tone of every face, in the light and in a cast shadow
    Rm = np.stack([P["M"][p["m"]][:3, :3] for p in PARTS])
    Nw = np.einsum("fij,fj->fi", Rm[F_PART], F_N)
    v = Nw @ KEY / np.maximum(np.linalg.norm(Nw, axis=1), 1e-9) + F_BIAS - C["dull"]
    st = (step(v, None if state is None else state[0]), step(v - SHADE, None if state is None else state[1]))
    solid = B["cov"] >= 0.50
    for _ in range(2):                     # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (B["cov"] > 0.2))
    solid &= B["face"] >= 0
    f = np.maximum(B["face"], 0)
    part = np.where(solid, B["part"], -1)
    p_ = np.maximum(part, 0)
    reg = F_REG[f]
    core = P_CORE[p_]
    tone = np.where(B["shad"] > 0.5, st[1][f], st[0][f])
    flat_tone = tone.copy()
    ch = np.where((P_CHIP[p_] > 0) & (np.abs(F_N[f, 2]) < 0.72), B["chip"], 0)
    tone = np.clip(tone + np.where((ch > 0) & (tone >= 3), 0, ch), 0, 4)
    # specks of one pixel join what is round them
    for _ in range(2):
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (5,), dtype=int)
        for dy, dx in N4:
            sp, stn = shifted(part, dy, dx, -1), shifted(tone, dy, dx, -1)
            ok = (sp == part) & solid
            same_n += ok & (stn == tone)
            for k in range(5):
                votes[..., k] += ok & (stn == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~core
        tone = np.where(lone, votes.argmax(-1), tone)
    # ---- worn edges: where a lighter face breaks over to a darker one (below it or to its right), the last pixel catches the light
    edge = np.zeros(solid.shape, dtype=bool)
    for dy, dx in ((-1, 0), (0, -1)):
        sp, sf, stn = shifted(part, dy, dx, -1), shifted(B["face"], dy, dx, -1), shifted(flat_tone, dy, dx, 9)
        edge |= (sp == part) & (sf != B["face"]) & (stn < flat_tone)
    edge &= solid & (B["who"] < 0.72) & (reg == RI["stone"]) & (B["shad"] <= 0.5)
    tone = np.where(edge, np.minimum(tone + 1, 4), tone)
    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)
    tone = np.where(solid & open_r & ~core & (tone < 2) & (B["who"] < 0.80), 2, tone)

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[reg[solid], tone[solid]]

    # ---- joints: where one block stands before another, the farther pixel is line; where two touch, one of them gives it
    blk = np.where(solid, P_BLK[p_], -1)
    line, deep = np.zeros(solid.shape, dtype=bool), np.zeros(solid.shape, dtype=bool)
    for dy, dx in N4:
        nb_, nd = shifted(blk, dy, dx, -1), shifted(B["dep"], dy, dx, 99.0)
        other = solid & (nb_ >= 0) & (nb_ != blk)
        d = B["dep"] - nd
        line |= other & ((d > JOIN) | ((np.abs(d) <= JOIN) & (blk < nb_)))
        deep |= other & (d > DEEP)
    line &= ~core
    img[line] = C_JOINT
    img[line & deep] = C_OUT
    # ---- frost in the seams: on a ledge, along the joint above it
    up_f = (Nw[:, 2] > 0.62)[f]
    seam = grow(line | (core & solid)) & solid & ~line & ~core & up_f & (B["who"] * 1.0 < P_DUST[p_] * 0.75) & (reg == RI["stone"])
    img[seam] = DUST_COL[np.minimum(tone[seam] + 0, 4)]

    draw_marks(img, B, P)

    # ---- the outline over everything; the effects on top (hidden by whatever stands in front of them)
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    fl = np.zeros(solid.shape, dtype=np.int8)
    for pt, col, shp in P["fx"]:
        pt = np.asarray(pt, dtype=float)
        x_, y_ = project(pt)
        ix, iy = int(math.floor(x_)), int(math.floor(y_))
        if not (0 <= ix < CELL and 0 <= iy < CELL):
            continue
        if solid[iy, ix] and (6.0 - pt @ VIEW) > B["dep"][iy, ix] + 0.04:
            continue
        for dx, dy, col in SHAPES[shp]:
            X, Y = ix + dx, iy + dy
            if 3 <= X < CELL - 3 and 3 <= Y <= BOT_ROW + C["floor"]:
                img[Y, X] = C_FX[col]
                fl[Y, X] = 1 + list(FXC).index(col)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, st, solid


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
cells, solids, pelvis_x = {}, {}, {}
CRASH = "--crash" in ARGV or not PARTIAL
CRASH_ONLY = "--crash" in ARGV
if CRASH_ONLY:
    DIRS = [d for d in ALL_DIRS if d[0] == "s"]
for dname, deg in DIRS:
    # every direction stands on the same ground row: the feet sit at different depths from view to view, so the origin row
    # is re-seated per view. Every clip of a view is seated like its still: planted feet never leave where the still has them.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"][FEETV] @ UPV).min())
    seat_heap(deg)
    P0 = pose("idle", 0, deg)
    STILL_M[deg] = P0["M"]
    for i_, mk_ in enumerate(MARKS):
        nv = float((P0["M"][PARTS[mk_["part"]]["m"]][:3, :3] @ mk_["n"]) @ VIEW)
        MARK_ON[(deg, i_)] = nv > {"crack": 0.35, "eye": 0.20, "rivet": 0.30}.get(mk_["kind"], 0.24)
    P0["first"] = True
    st0 = shade(cast(P0["W"]), P0, None)[1]
    for anim in (["idle"] if QUICK or CRASH_ONLY else ANIMS) + (["crash"] if CRASH and dname == "s" and not QUICK else []):
        n_ = 1 if QUICK or (CRASH_ONLY and anim == "idle") else CRASH_N if anim == "crash" else FRAMES
        fs = [int(x) for x in arg("--frames").split(",")] if arg("--frames") and anim != "idle" else list(range(n_))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            pelvis_x[(dname, anim, f)] = float(project(P["pelvis"])[0])
        for f in fs:         # (a face changes its tone only when the light on it is clearly not the still's)
            img, _, sol = shade(bufs[f][0], bufs[f][1], st0)
            cells[(dname, anim, f)], solids[(dname, anim, f)] = img, sol
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack and the crash end, on the still: those frames ARE the idle's first
# frame, pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel).
raw_diff = {}
for dname, _ in DIRS:
    for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0), ("crash", CRASH_N - 1)):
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
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = int(min(xs.min(), ys.min(), CELL - 1 - xs.max()))
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (m, f"{dname} frame {f}")
    if m < 3 or ys.max() > BOT_ROW + (SLAM_FLOOR if anim == "attack" else 4 if anim == "crash" else 0) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"{TAG} smallest cell margin (left, right, top) in the {anim}: {m} px ({where})")
if "--margins" in ARGV:
    for (dname, anim) in sorted({k[:2] for k in cells}):
        ms = []
        for f in sorted(k[2] for k in cells if k[:2] == (dname, anim)):
            ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
            ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
        print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))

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
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), big(rows_of([cellimg((dname, a, f), BG_DARK) for f in range(FRAMES)], 4), 2))
    if have(dname, "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
for a in ANIMS:            # every view of a clip at the size the game shows it: a row per direction
    if all(have(d, a, 7) for d in COMPASS):
        save_rgba(os.path.join(VIEWS, f"all_1x_{a}.png"), np.concatenate([np.concatenate([cellimg((d, a, f), BG_DARK) for f in range(FRAMES)], 1) for d in COMPASS], 0))
if all(have(d, "idle", 0) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), big(rows_of([cellimg((d, "idle", 0), BG_DARK) for d in COMPASS], 4), 3))
    save_rgba(os.path.join(OUT, "floors.png"), big(np.concatenate([rows_of([cellimg((d, "idle", 0), bg) for d in COMPASS], 4) for bg in (BG_DARK, BG_NAVY, BG_TILE)], 0), 2))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate([np.concatenate([cellimg((d, "idle", 0), bg) for d in COMPASS], 1) for bg in (BG_DARK, BG_NAVY, BG_TILE)], 0))
    if have("n", "death", FRAMES - 1):
        save_rgba(os.path.join(OUT, "corpses.png"), big(np.concatenate([rows_of([cellimg((d, "death", FRAMES - 1), bg) for d in COMPASS], 4) for bg in (BG_DARK, BG_TILE)], 0), 2))
cf_ = sorted(k[2] for k in cells if k[1] == "crash")
if cf_:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    if len(cf_) == CRASH_N:
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_crash.png"), np.concatenate([to_rgba(cells[("s", "crash", f)]) for f in cf_], 1))
    save_rgba(os.path.join(VIEWS, "crash_2x.png"), big(rows_of([cellimg(("s", "crash", f), BG_DARK) for f in cf_], 5), 2))
    if len(cf_) == CRASH_N:
        save_rgba(os.path.join(OUT, "crash_contact_3x.png"), big(rows_of([cellimg(("s", "crash", f), BG_DARK) for f in cf_], 5), 3))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=2",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=300)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
