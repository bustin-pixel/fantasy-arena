"""Light Wisp (unit id `light_wisp`) -- a mote broken off the sun, the smallest thing in the Eclipse Spire. No face, no limbs.

Started as a copy of ../vault_wisp/arcane_wisp.py (which, unchanged, redraws the game's Arcane Wisp byte for byte: 48 files of
48); the camera, the light, the ray caster, the hard steps, the one outline and the export are that script's. The body is new, and
nothing of the violet star is in it: this one is round, calm, golden and regular.

WHAT IT IS  a small round ball of molten gold with a white-hot heart, a thin dark rim, and EIGHT short straight rays round it, long
and short in turn, turning slowly. Three flecks of gold trail behind it. A tiny black disc slides across its face once a loop, like a
planet before the sun: a little moon on a round of its own, so it comes in at the rim and goes out at the rim in every view.
WHICH WAY IT FACES  the heart sits forward in the ball; the flecks trail behind. From straight behind there is no heart, only gold, and
the flecks hang below it, on our side; from the front they stand above it. (Forward = -Y.)
THE RAYS  are glare, so they stand round it on the picture in every view, but they are cones in space, cast like everything else: raked
back when it flies, thrown forward when it strikes.
HOVERING  the anchor (40, 72) is the ground beneath it; its middle is 24 px above it. No shadow, no soft glow (alpha is 0 or 255).

CLIPS  8 frames each; frame 0 of idle and attack is the still.
  idle    the rays turn an eighth of a turn and an eighth more (a quarter in all: the pattern closes), the disc crosses, it rides a pixel.
  walk    leaning into it: the rays raked back, the flecks drawn out long.
  attack  1, 2 the rays draw in; 3 all eight shoot out long and forward (nothing leaves it: the game draws the bolt); 4 held; 5, 6 back.
  death   1 the black disc stops in front of the heart; 2 covers it; 3 a ring of light; 4 dark, it drops; 5 it strikes the floor; 6, 7 a
          black cinder with one ember: the corpse.
  enter   light_wisp_s_gather.png, 10 frames of 80 x 80, anchor (40, 72): see GATHER.

RUN (from the game's root):  spire_wisp/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --out DIR]
Everything is written in sprite pixels; H(rows) is a height that shows as `rows` pixels. Nothing goes into the game.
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
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
UNIT = "light_wisp"

# ------------------------------------------------------- the sprite contract --
CELL, FRAMES, AX, AY, GROUND_ROW = 80, 8, 40.0, 72.0, 72
MID_ROWS = 24.0                                 # its middle, rows above the ground row
K = int(arg("--ss", 5))
ELEV = math.radians(30.0)
C30 = math.cos(ELEV)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
QUICK = "--quick" in ARGV
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
FLOORS = ("202040", "201030", "805030", "c08040", "404040")
UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
RIGHT = np.array([1.0, 0.0, 0.0])
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # upper left, a little in front; locked to the screen


def H(rows):
    return rows / C30


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci("2c1206")                            # near-black, the darkest shade of its own gold
HOT, PALE, GOLD, AMBER, RIM, DARK = (ci(c) for c in ("fffbeb", "fde68a", "fcd34d", "f59e0b", "b45309", "5a2a08"))
BLACK = ci("140a06")
CIN = [ci(c) for c in ("1c120e", "2c1c15", "463024", "8a684e")]      # the cinder: its shadow side ... its lit edge


# ------------------------------------------------------------------ helpers ---
def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def unitv(v):
    v = np.array(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-9)


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + P[..., 0], AY - P @ UPV], -1)


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def shifted(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def grow(m):
    out = m.copy()
    for dy, dx in N4:
        out |= shifted(m, dy, dx, False)
    return out


# --------------------------------------------------------------- the figure ---
BALL_R = 5.5
LONG, SHORT = 12.2, 9.6                          # the rays' points, from the middle
RAY_W = (1.75, 1.45)                             # half width at the root


def sphere(c, r, U=24, Vn=14, bump=0.0, seed=0, flat=1.0):
    V, F = [], []
    for j in range(Vn + 1):
        v = -math.pi / 2 + math.pi * j / Vn
        for i in range(U):
            u = 2 * math.pi * i / U
            k = 1.0
            if bump:
                k += bump * (math.sin(2 * u + seed) * math.cos(3 * v + 1.3 * seed) + 0.6 * math.sin(3 * u - 2 * v + 2.1 * seed) + 0.5 * math.cos(5 * u + 4 * v))
            V.append((c[0] + r * k * math.cos(v) * math.cos(u), c[1] + r * k * math.cos(v) * math.sin(u), c[2] + r * k * flat * math.sin(v)))
    for j in range(Vn):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            F += [(a, b, b + U), (a, b + U, a + U)]
    return np.array(V), np.array(F), np.zeros(len(V))


def spike(c, d, r0, L, w):
    """A round, straight ray: from r0 to L along d, w wide (half) at its root, a blunt point. -> verts, tris, t (0 root, 1 tip)."""
    d = unitv(d)
    s1 = unitv(np.cross(d, VIEW if abs(d @ VIEW) < 0.9 else UPV))
    s2 = np.cross(d, s1)
    V, T_, n = [], [], 8
    for t, k in ((0.0, 1.0), (0.45, 0.80), (0.85, 0.46), (1.0, 0.30)):
        for i in range(n):
            a = 2 * math.pi * i / n
            V.append(c + d * (r0 + (L - r0) * t) + (s1 * math.cos(a) + s2 * math.sin(a)) * w * k); T_.append(t)
    V.append(c + d * L); T_.append(1.0)
    F = []
    for j in range(3):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            F += [(a, b, b + n), (a, b + n, a + n)]
    F += [(3 * n + i, 3 * n + (i + 1) % n, 4 * n) for i in range(n)]
    return np.array(V), np.array(F), np.array(T_)


def base_pose():
    return dict(z=0.0, ball=1.0, turn=0.0, long=LONG, short=SHORT, rake=0.0, rays=8, heart=1.0, disc=-50.0, disc_size=3, disc_at=None, fleck=1.0, streak=0.0,
                wave=0.0, fw=0.0, dull=False, state=None, specks=None, flecks=3)


BOB = [0, 0, 1, 1, 1, 1, 0, 0]
DISC = [-80 + 45 * i for i in range(8)]          # where the black disc is on its round (degrees; 0 = dead ahead): once round it in a loop, so it
                                                 # slides in at the rim and out at the rim in every view

# ---- the way in: dust in a beam of sunlight gathers (the beam and its dust are the game's)
GATHER = [
    dict(specks=[(-13, 5, 2), (9, 11, 1), (14, -4, 2), (-6, -12, 1), (3, -8, 1)], state="dust"),
    dict(specks=[(-9, 2, 2), (5, 8, 2), (9, -2, 2), (-3, -8, 2), (1, -4, 1), (-5, 7, 1), (11, 5, 1), (-11, -5, 1)], state="dust"),
    dict(specks=[(-7, 4, 1), (7, 3, 1), (2, -8, 1), (-6, -5, 1)], state="knot"),
    dict(rays=0, heart=0.0, disc=None, flecks=0, ball=0.86, dull=True),
    dict(rays=0, heart=0.85, disc=None, flecks=0, ball=0.95),
    dict(rays=4, heart=1.0, disc=None, flecks=0, long=9.8, ball=1.0),
    dict(long=16.0, short=13.4, heart=1.25, disc=None, flecks=0, ball=1.06),
    dict(long=8.6, short=7.8, heart=0.9, disc=None, flecks=0, ball=0.92),
    dict(long=11.4, short=9.0, disc=-76, flecks=0),
]


def channels(anim, f):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    if anim == "enter":
        C.update(GATHER[f])
        return C
    if anim == "attack" and f in (0, FRAMES - 1) or anim == "death" and f == 0:
        return channels("idle", 0)
    if anim == "idle":
        C.update(z=BOB[f], turn=11.25 * f, disc=DISC[f], wave=ph)
    elif anim == "walk":
        C.update(z=BOB[f], turn=11.25 * f, disc=DISC[f], wave=ph, rake=-0.52, fleck=1.0, streak=1.0, fw=1.0)
    elif anim == "attack":
        A = {1: dict(long=9.8, short=8.4, fleck=0.86, rake=-0.15, heart=1.1),
             2: dict(long=7.7, short=7.0, fleck=0.72, rake=-0.10, heart=1.45, ball=0.94, fw=-1.0),
             3: dict(long=23.0, short=19.0, rake=1.25, heart=1.75, ball=1.06, fw=1.0, fleck=1.1),
             4: dict(long=20.0, short=16.8, rake=1.10, heart=1.55, ball=1.04, fw=1.0, fleck=1.15),
             5: dict(long=14.0, short=11.6, rake=0.55, heart=1.2, ball=1.0, fw=0.5, fleck=1.08),
             6: dict(long=12.6, short=10.0, rake=0.10, heart=1.05, fw=0.0, fleck=1.02)}[f]
        C.update(turn=90.0 * f / 7, wave=ph, disc=None, **A)
    elif anim == "death":
        A = {1: dict(disc_at=0.0, disc_size=5, long=10.6, short=8.8, turn=8.0, fleck=1.0),
             2: dict(disc_at=0.0, disc_size=9, long=9.4, short=8.2, turn=12.0, heart=2.2, fleck=1.25, flecks=2, z=1),
             3: dict(state="ring", z=1),
             4: dict(state="fall", z=-7.0),
             5: dict(state="hit"),
             6: dict(state="cinder"), 7: dict(state="cinder")}[f]
        C.update(disc=None)
        C.update(A)
    return C


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5


def cast(parts):
    """parts: (verts, tris, t, id). -> cov per id, t, nl (towards the key), dep, nrm: over the hits of each pixel."""
    Vs, Fs, Ts, Is, off = [], [], [], [], 0
    for V, F, t, i in parts:
        Vs.append(V); Fs.append(F + off); Ts.append(t); Is.append(np.full(len(F), i)); off += len(V)
    W, F, tv, pid = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ts), np.concatenate(Is)
    bvh = BVHTree.FromPolygons(W.tolist(), [tuple(q) for q in F.tolist()], all_triangles=True)
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    P0, P1, P2 = W[F[:, 0]], W[F[:, 1]], W[F[:, 2]]
    n = np.cross(P1 - P0, P2 - P0)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n = np.where(((n @ VIEW) < 0)[:, None], -n, n)
    nl = n @ KEY
    cov = np.zeros((CELL, CELL, 2))
    tm, lm = np.zeros((CELL, CELL)), np.zeros((CELL, CELL))
    for y in range(y0, y1):
        for x in range(x0, x1):
            c, ts, ls = [0, 0], 0.0, 0.0
            for j in range(K):
                up = AY - (y + (j + 0.5) / K)
                for i in range(K):
                    o = np.array([(x + (i + 0.5) / K) - AX, 0.0, 0.0]) + UPV * up + VIEW * 300.0
                    h = bvh.ray_cast(tuple(o), _DIR)
                    if h[0] is None:
                        continue
                    q = F[h[2]]
                    p = np.array(h[0])
                    a, b, d = W[q[0]], W[q[1]], W[q[2]]
                    ar = np.linalg.norm(np.cross(b - a, d - a)) + 1e-12
                    w0, w1 = np.linalg.norm(np.cross(b - p, d - p)) / ar, np.linalg.norm(np.cross(d - p, a - p)) / ar
                    ts += w0 * tv[q[0]] + w1 * tv[q[1]] + max(1 - w0 - w1, 0.0) * tv[q[2]]
                    ls += nl[h[2]]
                    c[pid[h[2]]] += 1
            s = c[0] + c[1]
            if s:
                cov[y, x] = c[0] / (K * K), c[1] / (K * K)
                tm[y, x], lm[y, x] = ts / s, ls / s
    return cov, tm, lm


# --------------------------------------------------------------- the picture ---
def put(img, x, y, c):
    x, y = int(math.floor(x)), int(math.floor(y))
    if 3 <= x < CELL - 3 and 3 <= y <= GROUND_ROW:
        img[y, x] = c


def small(img, px, c_out=None):
    """A handful of pixels [(x, y, colour)] with one outline round them all."""
    m = np.zeros((CELL, CELL), dtype=bool)
    for x, y, _ in px:
        if 1 <= x < CELL - 1 and 1 <= y < CELL - 1:
            m[y, x] = True
    img[grow(m) & ~m] = C_OUT if c_out is None else c_out
    for x, y, c in px:
        if 1 <= x < CELL - 1 and 1 <= y < CELL - 1:
            img[y, x] = c


# the flecks: behind it (y), to the side (x), up (rows); their size
FLECKS = [(3.0, 16.0, -0.5, 3), (-2.8, 19.4, 1.0, 2), (0.4, 23.0, 1.6, 1)]


def flecks(img, C, ROOT, mid, behind):
    """The gold that trails after it: fixed little shapes; drawn out along their way when it flies."""
    for k, (x, y, z, size) in enumerate(FLECKS[:C["flecks"]]):
        w = 0.9 * math.sin(C["wave"] - 1.3 * k)
        back = ROOT @ np.array([0.0, 1.0, 0.0])      # its way back, laid on the picture: beyond the rays in every view, from the front above them,
        way = np.array([back[0], -0.80 * back[1]])   # from behind below them
        side = np.array([-way[1], way[0]])
        if (back @ VIEW <= 1e-6) == behind:
            q = project(mid) + way * y * C["fleck"] + side * (x + w) - (0, z * abs(back[0]))
            ix, iy = int(math.floor(q[0])), int(math.floor(q[1]))
            px = {3: [(0, 0, HOT), (1, 0, GOLD), (0, 1, GOLD), (-1, 0, PALE), (0, -1, PALE)], 2: [(0, 0, PALE), (1, 0, GOLD), (0, 1, AMBER), (1, 1, AMBER)],
                  1: [(0, 0, GOLD), (1, 0, AMBER)]}[size]
            px = [(ix + a, iy + b, c) for a, b, c in px]
            if C["streak"]:                          # on the wing: three clean strokes, white at the head and amber at the tail
                sx, sy = (int(np.sign(round(float(v), 3))) for v in way)
                n = (7, 6, 4)[k] - (2 if sx and sy else 0)
                tone = [HOT, PALE, PALE] + [GOLD] * (n - 4) + [AMBER]
                px = [(ix + sx * j, iy + sy * j, tone[min(j, len(tone) - 1)] if j < n - 1 else AMBER) for j in range(n)]
            small(img, px)


def disc_mask(cx, cy, r):
    return np.hypot(_XC - cx, _YC - cy) <= r


def dust(img, cx, cy, specks):
    for x, y, s in specks:
        x, y = int(cx) + x, int(cy) - y
        small(img, [(x + a, y + b, c) for a, b, c in (((0, 0, HOT), (1, 0, GOLD), (0, 1, GOLD), (1, 1, AMBER)) if s == 2 else ((0, 0, PALE), (1, 0, AMBER)))])


def cinder(img, ROOT, mid_rows, r, glow, turn=0.0):
    """A lump of burnt sun: cast like the rest, lit from the upper left, one ember in it."""
    R = ROOT @ rot("z", 25 + turn) @ rot("x", turn * 0.6)
    V, F, t = sphere((0, 0, 0), r, 18, 12, 0.085, 1.7, 0.74)
    c = np.array([0, 0, H(mid_rows)])
    cov, _, nl = cast([(V @ R.T + c, F, t, 0)])
    m = cov[..., 0] >= 0.5
    m &= sum(shifted(m, dy, dx, False).astype(int) for dy, dx in N4) >= 2      # no single pixel sticks out
    if mid_rows < 10:                                # it lies on the ground: its outline's lowest row is the ground row
        k = GROUND_ROW - 1 - int(np.nonzero(m.any(1))[0].max())
        m, nl = shifted(m, k, 0, False), shifted(nl, k, 0, 0.0)
        c = c - np.array([0, 0, H(k)])
    img[grow(m) & ~m] = C_OUT
    edge = m & (~shifted(m, 1, 0, False) | ~shifted(m, 0, 1, False))
    lv = np.where(nl > 0.78, 2, np.where(nl > 0.25, 1, 0))
    lv = np.where(edge & (nl > 0.2), 3, lv)
    img[m] = np.array(CIN)[lv[m]]
    e = project(R @ np.array([-0.10 * r, -0.30 * r, H(0.62 * r)]) * (1, 1, 0.8) + c)
    x, y = int(math.floor(e[0])), int(math.floor(e[1]))
    for a, b, c_ in ((0, 0, PALE if glow > 1 else AMBER), (1, 0, AMBER if glow > 1 else RIM), (0, 1, RIM), (-1, 0, RIM), (1, 1, DARK), (2, 0, DARK)):
        if m[y + b, x + a]:
            img[y + b, x + a] = c_
    return m


def draw(C, deg):
    ROOT = rot("z", deg)
    fwd = ROOT @ np.array([0.0, -1.0, 0.0])
    mid = np.array([0.5, 0.0, H(MID_ROWS - 0.5 + C["z"])])        # the middle of a pixel: the ball is round and the rays are true
    img = np.full((CELL, CELL), -1, dtype=int)
    cx, cy = project(mid)
    facing = float(fwd @ VIEW)                       # > 0: we see its face
    st = C["state"]
    if st == "dust":
        dust(img, cx, cy, C["specks"])
        return img
    if st == "knot":
        m = np.zeros((CELL, CELL), dtype=bool)
        for j, row in enumerate(["..XX..", ".XXXX.", "XXXXXX", "XXXXX.", ".XXX.."]):
            for i, ch in enumerate(row):
                if ch == "X":
                    m[int(cy) - 2 + j, int(cx) - 3 + i] = True
        img[grow(m) & ~m] = C_OUT
        img[m] = AMBER
        img[m & (~shifted(m, 1, 0, False) | ~shifted(m, 0, 1, False))] = GOLD
        img[m & (~shifted(m, -1, 0, False) | ~shifted(m, 0, -1, False))] = RIM
        put(img, cx - 1, cy - 1, PALE)
        dust(img, cx, cy, C["specks"])
        return img
    if st in ("fall", "hit", "cinder"):
        if st == "fall":
            cinder(img, ROOT, MID_ROWS + C["z"], 4.9, 2, 60.0)
            for x, y, c in ((-7, -9, AMBER), (6, -11, GOLD), (1, -14, RIM), (-3, -7, GOLD)):
                put(img, cx + x, cy + y - C["z"] * 0, c)
        else:
            cinder(img, ROOT, 3.1, 4.7, 2 if st == "hit" else 1, 14.0 if st == "hit" else 0.0)
            if st == "hit":                          # sparks struck out of it
                for x, y, c in ((-9, 7, GOLD), (-8, 7, AMBER), (8, 9, GOLD), (8, 10, AMBER), (4, 13, AMBER), (-4, 11, RIM)):
                    put(img, AX + x, AY - y, c)
        return img
    if st == "ring":                                 # total: a black sun in a ring of light
        r = np.hypot(_XC - cx, _YC - cy)
        th = np.degrees(np.arctan2(cy - _YC, _XC - cx))
        lick = np.zeros((CELL, CELL))
        for a, L in ((90, 5.2), (0, 5.2), (180, 5.2), (270, 5.2), (45, 2.8), (135, 2.8), (225, 2.8), (315, 2.8)):
            d = np.abs((th - a + 180) % 360 - 180)
            lick = np.maximum(lick, L * np.clip(1 - d * np.pi / 180 * r / 1.9, 0, 1))
        cor = r < 8.0 + lick
        img[grow(cor) & ~cor] = DARK
        img[cor] = GOLD
        img[cor & (r > 9.6)] = AMBER
        img[r < 7.9] = HOT
        img[r < 6.2] = AMBER
        img[r < 5.6] = BLACK
        return img

    # ---- behind the ball: the flecks on the far side
    flecks(img, C, ROOT, mid, True)
    # ---- the ball and its rays
    c3 = mid + fwd * C["fw"]
    snap = np.floor(project(c3)) + 0.5 - project(c3)
    c3 = c3 + RIGHT * snap[0] - UPV * snap[1]
    R = BALL_R * C["ball"]
    parts = [(*sphere(c3, R), 0)]
    for k in range(C["rays"]):
        step = 45 if C["rays"] == 8 else 90
        a = math.radians(90 - step * k - C["turn"])
        lng = k % 2 == 0 or C["rays"] == 4
        L = C["long"] if lng else C["short"]
        d = unitv(RIGHT * math.cos(a) + UPV * math.sin(a) + fwd * C["rake"])
        parts.append((*spike(c3, d, R * 0.7, L, RAY_W[0] if lng else RAY_W[1]), 1))
    cov, t, nl = cast(parts)
    bx, by = project(c3)
    ball = cov[..., 0] >= 0.5
    ray = (cov.sum(-1) >= 0.42) & ~ball
    # no orphans among the rays
    allm = ball | ray
    nb = sum(shifted(allm, dy, dx, False).astype(int) for dy, dx in N4)
    ray &= nb >= 1
    allm = ball | ray
    img[grow(allm) & ~allm] = C_OUT
    # rays: pale where they leave the ball, gold, amber on their dark side
    lv = np.where(nl > 0.52, 0, 1)
    img[ray] = np.where(lv == 0, PALE, GOLD)[ray]
    img[ray & (nl < 0.12)] = AMBER
    if C["rake"] > 0.9:                              # the blow: the light runs out along them
        img[ray] = np.where(t < 0.30, HOT, np.where(t < 0.66, PALE, GOLD))[ray]
    # the ball: molten gold, amber below, a thin rim, the white-hot heart forward of the middle
    rx, ry = _XC - bx, _YC - by
    rr = np.hypot(rx, ry)
    lit = -(rx * 0.62 + ry * 0.78) / R               # 1 = the upper left edge
    img[ball] = GOLD
    img[ball & (lit < -0.30)] = AMBER
    rim = ball & (rr > R - 1.05)
    img[rim] = RIM
    img[rim & (lit > 0.35)] = AMBER
    if C["dull"]:
        img[ball] = AMBER
        img[ball & (lit < -0.1)] = RIM
        img[rim] = DARK
        img[ball & (lit > 0.45) & ~rim] = GOLD
    elif facing <= -0.75:                             # from behind: only gold, with a glint
        img[ball & ~rim & (lit > 0.30)] = PALE
    if C["heart"] > 0 and not C["dull"]:
        hc = c3 + fwd * R * 0.62
        if facing > -0.75:
            hx, hy = project(hc)
            hx, hy = bx + (round((hx - bx) * 2) / 2), by + (round((hy - by - 0.6) * 2) / 2)
            hr = 2.75 * C["heart"] * (0.80 if facing < -0.05 and C["heart"] < 1.3 else 1.0)
            h1 = np.hypot(_XC - hx, _YC - hy)
            inner = ball & ~rim if C["heart"] < 1.3 else (ball | (rr < R - 0.6) & ray)
            img[inner & (h1 < hr + 1.05)] = PALE
            img[inner & (h1 < hr)] = HOT
    # ---- the black disc
    if C["disc_at"] is not None:
        r = C["disc_size"] / 2
        dx, dy = (0.0, 0.0) if C["disc_size"] > 6 else tuple(project(c3 + fwd * R * 0.62) - (bx, by))
        ox, oy = math.floor(bx + dx * 0.8) + 0.5, math.floor(by + dy * 0.8) + 0.5
        if C["disc_size"] > 6:
            m = disc_mask(bx, by, r - 0.1)
            img[ball] = HOT
            img[m] = BLACK
        elif facing > -0.75:
            m = disc_mask(ox, oy, r) & ball
            img[grow(m) & ~m & ball] = AMBER
            img[m] = BLACK
    elif C["disc"] is not None:
        a = math.radians(C["disc"])
        d = ROOT @ np.array([math.sin(a), -math.cos(a), 0.55])
        d = unitv(d)
        if d @ VIEW > 0.05:
            q = project(c3 + d * (R - 0.4))
            ox, oy = int(math.floor(q[0])), int(math.floor(q[1]))
            for b in (-1, 0, 1):
                for a_ in (-1, 0, 1):
                    if ball[oy + b, ox + a_]:
                        img[oy + b, ox + a_] = BLACK if a_ == 0 or b == 0 else DARK
    # ---- before the ball: the flecks on our side
    flecks(img, C, ROOT, mid, False)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img


# ---------------------------------------------------------------- image i/o ---
def save_rgba(path, arr):
    h, w, _ = arr.shape
    im = bpy.data.images.new("out", w, h, alpha=True)
    im.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg), np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def sheet(imgs, cols, k, bg, crop=None):
    rows = []
    for r in range(0, len(imgs), cols):
        row = [flat(to_rgba(im if crop is None else im[crop[1]:crop[3], crop[0]:crop[2]]), bg) for im in imgs[r:r + cols]]
        while len(row) < cols:
            row.append(np.full_like(row[0], 40))
        rows.append(np.concatenate(row, 1))
    a = np.concatenate(rows, 0)
    return np.repeat(np.repeat(a, k, 0), k, 1)


# -------------------------------------------------------------------- render --
cells = {}
for dname, deg in DIRS:
    for anim in (["idle"] if QUICK else ANIMS):
        for f in ([0] if QUICK else range(FRAMES)):
            if anim == "attack" and f in (0, FRAMES - 1) or anim == "death" and f == 0:
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
            elif anim == "death" and f == FRAMES - 1:
                cells[(dname, anim, f)] = cells[(dname, anim, f - 1)].copy()
            else:
                cells[(dname, anim, f)] = draw(channels(anim, f), deg)
    print(f"[wisp] {dname} done ({time.time() - T0:.0f}s)", flush=True)

for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    if QUICK:
        continue
    for a in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))

names = [d for d, _ in DIRS]
crop = (12, 22, 68, 76)
if not PARTIAL or "--enter" in ARGV:
    strip = [draw(channels("enter", f), 0) for f in range(len(GATHER))] + [cells[("s", "idle", 0)]]
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    save_rgba(os.path.join(OUT, "enter", f"{UNIT}_s_gather.png"), np.concatenate([to_rgba(im) for im in strip], 1))
    save_rgba(os.path.join(OUT, "enter_contact_3x.png"), np.concatenate([sheet(strip, 10, 3, bg, crop) for bg in ("202040", "c08040", "404040")], 0))
    for f, im in enumerate(strip):
        cells[("enter", "enter", f)] = im

used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[wisp] colours used: {len(used)} (limit 32): {' '.join(used)}")
for (d_, a_, f_), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > GROUND_ROW:
        print(f"[wisp] WARNING {d_} {a_} {f_}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
    if a_ == "idle" and f_ == 0:
        print(f"[wisp] {d_:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}  ({xs.max() - xs.min() + 1} x {ys.max() - ys.min() + 1})")

save_rgba(os.path.join(VIEWS, "stills.png"), sheet([cells[(d, "idle", 0)] for d in names], 4, 8, arg("--bg", "202040"), (18, 26, 62, 66)))
if len(names) == 8:
    save_rgba(os.path.join(OUT, "eight.png"), sheet([cells[(d, "idle", 0)] for d in names], 4, 4, "303040"))
    save_rgba(os.path.join(OUT, "floors.png"), np.concatenate([sheet([cells[(d, "idle", 0)] for d in names], 8, 2, bg) for bg in FLOORS], 0))
if not QUICK:
    for a in ANIMS:
        save_rgba(os.path.join(VIEWS, f"{a}.png"), sheet([cells[(d, a, f)] for d in names for f in range(FRAMES)], 8, 3, arg("--bg", "404040"), crop))
    if "death" in ANIMS and len(names) == 8:
        save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate([sheet([cells[(d, "death", 7)] for d in names], 8, 6, bg, (26, 58, 54, 76)) for bg in FLOORS], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=404040", "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=180)
    print("[wisp] all.gif:", (res.stdout or res.stderr).strip())
print(f"[wisp] done in {time.time() - T0:.0f}s -> {OUT}")
