"""Reward chests -- MOCKUPS. Three designs, each a real 3D object ray-cast to hard pixels like the units
(same 30 degree camera, same key light from the upper left, flat tone steps, one-pixel outline).

  1 ironbound   a dungeon strongbox: dark oak planks, black iron straps and rivets, a heavy padlock
  2 reliquary   a crypt coffer: navy lacquer panels in tarnished gold, a pitched lid, a cross on the lock
  3 bonebound   dead wood held shut by a rib cage, a skull for a lock, embers in its eyes

RUN  blender -b --factory-startup -P tools/blender-sprites/chests/chests.py [-- --only ironbound]
Writes chests/out/<id>_open.png: a strip of 10 cells of 80x80 (0 shut, 1-3 rattle, 4-6 the lid swings,
7-9 open). Nothing is copied into the game.
"""
import math, os, sys, time, zlib, struct
import numpy as np
from mathutils.bvhtree import BVHTree

T0 = time.time()
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGV[ARGV.index("--only") + 1] if "--only" in ARGV else None
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
CELL, BOT, K, PX = 80, 72, 4, 36.0
YAW = math.radians(-24)                      # the front turned a little to the picture's left, into the light
ELEV = math.radians(30)
UP = np.array([0, math.sin(ELEV), math.cos(ELEV)])
VIEW = np.array([0, -math.cos(ELEV), math.sin(ELEV)])
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)
W, D, HB = 1.00, 0.58, 0.37                  # body: width, depth, height
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

RAMP = {  # five steps, dark to light
    "oak":   ("24161a", "40271f", "5f3d28", "825735", "a57848"),
    "seam":  ("1b1014", "24161a", "2f1c1b", "40271f", "40271f"),
    "iron":  ("16141d", "262733", "3d414f", "626a79", "9aa3b0"),
    "navy":  ("10111b", "171c2d", "212b47", "30426a", "4a628c"),
    "gold":  ("33211a", "5a3f22", "836430", "ae8c48", "dcc27e"),
    "bone":  ("4a3d3a", "7a6a5a", "ab9b7e", "d6c9a6", "f4ecd2"),
    "dead":  ("17131c", "28202b", "3c303a", "54444a", "6f5b5a"),
    "hole":  ("0e0b12",) * 5,
    "inner": ("120d14", "1f151a", "33211e", "4d3122", "6b4527"),
    "coin":  ("5e3a18", "8f6022", "c48d30", "ecbf58", "ffeaa6"),
    "ember": ("ff7a2a",) * 5,
    "emberhi": ("ffd27a",) * 5,
    "gem":   ("5a1420", "8f1d2c", "c8323f", "f06a63", "ffc2b0"),
}
OUTLINE = {"ironbound": "150f14", "reliquary": "120e18", "bonebound": "140e14"}
RN = list(RAMP); RI = {n: i for i, n in enumerate(RN)}
COL = np.array([[rgb(c) for c in RAMP[n]] for n in RN])


# ---------------------------------------------------------------- geometry ---
def fan(V, F, loop):
    c = len(V); V.append(tuple(np.mean([V[i] for i in loop], axis=0)))
    for i in range(len(loop)):
        F.append((c, loop[i], loop[(i + 1) % len(loop)]))


def box(x0, x1, y0, y1, z0, z1, taper=0.0):
    V = [(x, y, z) for z, t in ((z0, taper), (z1, 0.0)) for x, y in
         ((x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t))]
    F = []
    for l in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        fan(V, F, l)
    return V, F


def shell(x0, x1, prof, thick, walls=False):
    """A lid: the profile (y, z) from the front lip over the top to the back lip, run along x, hollow below."""
    P = np.array(prof, float); n = len(P)
    c = np.array([0.0, 0.0])
    inn = P + (c - P) / np.maximum(np.linalg.norm(c - P, axis=1, keepdims=True), 1e-6) * thick
    inn[0], inn[-1] = P[0] + [thick, 0], P[-1] - [thick, 0]
    V = [(x, y, z) for x in (x0, x1) for y, z in np.vstack([P, inn])]
    F, m = [], 2 * n
    for i in range(n - 1):
        F += [(i, i + m, i + 1), (i + 1, i + m, i + 1 + m)]                       # outside
        F += [(n + i, n + i + 1, n + i + m), (n + i + 1, n + i + 1 + m, n + i + m)]  # inside
    for lip in ((0, n), (n - 1, 2 * n - 1)):
        a, b = lip; F += [(a, b, a + m), (b, b + m, a + m)]
    for off in (0, m):                                                             # end walls, solid down to the lip
        if walls:
            fan(V, F, [off + i for i in range(n)])
        else:
            for i in range(n - 1): F += [(off + i, off + i + 1, off + n + i + 1), (off + i, off + n + i + 1, off + n + i)]
    return V, F


def ball(cx, cy, cz, sx, sy, sz, n=1.0, U=16, Vn=10):
    pw = lambda v: math.copysign(abs(v) ** n, v)
    V, F = [], []
    for j in range(Vn + 1):
        v = -math.pi / 2 + math.pi * j / Vn
        for i in range(U):
            u = 2 * math.pi * i / U
            V.append((cx + sx * pw(math.cos(v)) * pw(math.cos(u)), cy + sy * pw(math.cos(v)) * pw(math.sin(u)), cz + sz * pw(math.sin(v))))
    for j in range(Vn):
        for i in range(U):
            a, b = j * U + i, j * U + (i + 1) % U
            F += [(a, b, b + U), (a, b + U, a + U)]
    return V, F


def tube(path, r, seg=8):
    path = [np.array(p, float) for p in path]; V, F = [], []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; t /= np.linalg.norm(t)
        s = np.cross(t, (1, 0, 0)); s = np.cross(t, (0, 1, 0)) if np.linalg.norm(s) < 1e-3 else s
        s /= np.linalg.norm(s); q = np.cross(t, s); rr = r(i / (len(path) - 1)) if callable(r) else r
        V += [tuple(p + rr * (math.cos(2 * math.pi * k / seg) * s + math.sin(2 * math.pi * k / seg) * q)) for k in range(seg)]
    for i in range(len(path) - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    fan(V, F, list(range(seg))); fan(V, F, [(len(path) - 1) * seg + k for k in range(seg)])
    return V, F


def barrel(h, e=0.0, n=14):
    """Rounded lid profile, front lip to back lip, grown outwards by e."""
    return [(-(D / 2 + e) * math.cos(math.pi * i / n), (h + e) * math.sin(math.pi * i / n) ** 0.80) for i in range(n + 1)]


def pitched(h, e=0.0):
    d = D / 2 + e; g = e * 0.7
    return [(-d, 0), (-d, 0.075 + g), (-0.115 - g * .4, h + e), (0.115 + g * .4, h + e), (d, 0.075 + g), (d, 0)]


class Chest:
    def __init__(s): s.parts = []

    def add(s, geo, reg, lid=False, name="", smooth=False):
        s.parts.append(dict(V=np.array(geo[0], float), F=geo[1], reg=RI[reg], lid=lid, name=name, smooth=smooth))

    def body(s, wood):
        t = 0.055
        s.add(box(-W / 2, W / 2, -D / 2, -D / 2 + t, 0.03, HB), wood, name="front")
        s.add(box(-W / 2, W / 2, D / 2 - t, D / 2, 0.03, HB), wood, name="back")
        s.add(box(-W / 2, -W / 2 + t, -D / 2 + t, D / 2 - t, 0.03, HB), wood, name="side")
        s.add(box(W / 2 - t, W / 2, -D / 2 + t, D / 2 - t, 0.03, HB), wood, name="side")
        s.add(box(-W / 2 + t, W / 2 - t, -D / 2 + t, D / 2 - t, 0.03, 0.10), "hole", name="floor")


def heap(c):
    """The loot: a mound of coin to just under the rim, a goblet's rim and a red stone in it."""
    c.add(ball(0.0, 0.03, HB - 0.115, 0.43, 0.23, 0.145), "coin", name="coins", smooth=True)
    c.add(ball(0.20, -0.03, HB - 0.02, 0.055, 0.05, 0.055, 0.8, 8, 6), "gem", name="gem", smooth=True)


def ironbound():
    c = Chest(); LH = 0.235
    c.body("oak"); heap(c)
    c.add(shell(-W / 2, W / 2, barrel(LH), 0.05, True), "oak", True, "lid", True)
    e = 0.026
    for x in (-0.44, 0.44, -0.155, 0.155):
        w = 0.060 if abs(x) > 0.3 else 0.046
        c.add(box(x - w, x + w, -D / 2 - e, -D / 2 + 0.02, 0.0, HB), "iron", name="strap")
        c.add(shell(x - w, x + w, barrel(LH, e), 0.035), "iron", True, "strap", True)
    for x in (-W / 2 - e, W / 2):                                   # the corner irons, round on to the ends
        for y in (-D / 2 - e, D / 2 - 0.09):
            c.add(box(x, x + e, y, y + 0.115, 0.0, HB), "iron", name="strap")
    c.add(box(-W / 2 - e, W / 2 + e, -D / 2 - e, D / 2 + e, 0.0, 0.055), "iron", name="base")
    c.add(box(-0.115, 0.115, -D / 2 - 0.05, -D / 2, HB - 0.045, HB + 0.075), "iron", True, "hasp")
    c.add(box(-0.090, 0.090, -D / 2 - 0.115, -D / 2 - 0.03, HB - 0.215, HB - 0.045), "gold", name="lock")   # the padlock
    c.add(tube([(-0.055, -D / 2 - 0.07, HB - 0.06), (-0.055, -D / 2 - 0.07, HB + 0.0), (0, -D / 2 - 0.07, HB + 0.035),
                (0.055, -D / 2 - 0.07, HB + 0.0), (0.055, -D / 2 - 0.07, HB - 0.06)], 0.018), "iron", name="shackle")
    return c


def reliquary():
    c = Chest(); LH = 0.270; e = 0.024
    c.body("navy"); heap(c)
    c.add(shell(-W / 2, W / 2, pitched(LH), 0.05, True), "navy", True, "lid")
    for x in (-0.455, 0.455, 0.0):                                   # gilt frames: corner posts, one down the middle
        w = 0.050 if x else 0.062
        c.add(box(x - w, x + w, -D / 2 - e, -D / 2 + 0.02, 0.05, HB), "gold", name="frame")
        c.add(shell(x - w, x + w, pitched(LH, e), 0.035), "gold", True, "frame")
    for y in (-D / 2 - e, D / 2 - 0.075):
        c.add(box(W / 2, W / 2 + e, y, y + 0.10, 0.05, HB), "gold", name="frame")
    c.add(box(-W / 2 - e, W / 2 + e, -D / 2 - e, D / 2 + e, 0.045, 0.100), "gold", name="base")
    c.add(box(-W / 2 - e, W / 2 + e, -D / 2 - e, -D / 2 + 0.03, HB - 0.005, HB + 0.050), "gold", True, "rim")
    c.add(box(W / 2 - 0.01, W / 2 + e, -D / 2 - e, D / 2 + e, HB - 0.005, HB + 0.050), "gold", True, "rim")
    for x in (-0.44, 0.44):                                          # clawed feet
        for y in (-D / 2 + 0.02, D / 2 - 0.02):
            c.add(ball(x, y, 0.035, 0.070, 0.070, 0.050), "gold", name="foot", smooth=True)
    c.add(box(-0.125, 0.125, -D / 2 - 0.055, -D / 2, HB - 0.205, HB + 0.020), "gold", name="cross")
    c.add(box(-0.030, 0.030, -0.026, 0.026, HB + LH, HB + LH + 0.225), "gold", True, "finial")
    c.add(box(-0.105, 0.105, -0.024, 0.024, HB + LH + 0.108, HB + LH + 0.162), "gold", True, "finial")
    return c


def bonebound():
    c = Chest(); LH = 0.225
    c.body("dead"); heap(c)
    c.add(shell(-W / 2, W / 2, barrel(LH), 0.05, True), "dead", True, "lid", True)
    c.add(box(-W / 2 - 0.02, W / 2 + 0.02, -D / 2 - 0.02, D / 2 + 0.02, 0.0, 0.050), "iron", name="base")
    c.add(tube([(x, 0.0, HB + LH + 0.012) for x in np.linspace(-0.47, 0.47, 9)], lambda t: 0.034), "bone", True, "spine", True)
    for x in (-0.42, -0.245, 0.245, 0.42):                           # ribs: down off the spine, over the lip, round the front
        arc = [(x, y, HB + z) for y, z in barrel(LH, 0.014)[:8]]
        c.add(tube(arc[::-1], lambda t: 0.036 - 0.006 * t), "bone", True, "rib", True)
        s = -1 if x > 0 else 1
        c.add(tube([(x, -D / 2 - 0.014, HB - 0.005), (x + s * 0.006, -D / 2 - 0.024, HB - 0.10),
                    (x + s * 0.040, -D / 2 - 0.022, HB - 0.19), (x + s * 0.105, -D / 2 - 0.014, HB - 0.265)],
                   lambda t: 0.034 - 0.018 * t), "bone", name="rib", smooth=True)
    y = -D / 2 - 0.055                                               # the skull that keeps it
    c.add(ball(0, y, HB - 0.025, 0.150, 0.100, 0.128), "bone", False, "skull", True)
    c.add(box(-0.088, 0.088, y - 0.085, y + 0.05, HB - 0.200, HB - 0.090, 0.012), "bone", False, "teeth")
    return c


# ------------------------------------------------------ paint on the surface ---
def h1(a):
    v = np.sin(a * 12.9898 + 4.1414) * 43758.5453
    return v - np.floor(v)


def paint(cid, name, P, reg, nl):
    """Detail by rest position P (lid parts: as if shut). Returns regions and a tone nudge."""
    x, y, z = P.T
    add = np.zeros(len(x))
    q = 1 / PX
    if name in ("front", "back", "side", "lid") and cid in ("ironbound", "bonebound"):
        run = y if name == "side" else x
        # planks run along the box on the body, along the lid on the curve
        c = z if name != "lid" else np.where(z - HB > 0.03, np.arctan2(z - HB, -y) * 0.30 + 1.0, 0.9)
        pl = 0.112 if name == "lid" else 0.120
        k = np.floor(c / pl)
        seam = (c / pl - k) < (0.9 * q / pl)
        if name == "lid": seam &= z - HB > 0.03                    # the lip is one clean board
        reg = np.where(seam, RI["seam"] if cid == "ironbound" else RI["hole"], reg)
        row = np.floor(c / (q * 1.05))
        grain = h1(np.floor(run * 2.6 + h1(row) * 9.0) + row * 5.0)
        add += np.where(grain > 0.84, 0.16, np.where(grain < 0.17, -0.30, 0.0))
        add += (h1(k * 3.0 + 1.0) - 0.5) * 0.16
    if name in ("strap",):
        lx = np.where(np.abs(x) > 0.3, np.abs(x) - 0.44, np.abs(x) - 0.155)
        c = np.where(z > HB + 0.01, np.arctan2(z - HB, -y) * 0.30 + 0.47, z)
        riv = (np.abs(lx) < 0.6 * q) & (np.abs((c + 0.03) / 0.150 % 1 - 0.5) < 0.62 * q / 0.150)
        add += np.where(riv, 0.75, 0.0)
        rust = h1(np.floor(x / (q * 2)) * 3 + np.floor(z / (q * 2)) * 11)
        add += np.where(rust > 0.86, -0.18, 0.0)
    if name == "lock":
        key = ((np.abs(x) < 0.8 * q) & (z < HB - 0.105) & (z > HB - 0.175)) | (np.hypot(x, z - (HB - 0.115)) < 1.15 * q)
        reg = np.where(key & (y < -D / 2 - 0.10), RI["hole"], reg)
    if name in ("front", "side", "lid") and cid == "reliquary":
        # an inlaid gilt line inside each panel
        if name == "front":
            u, v = np.abs(np.abs(x) - 0.232), np.abs(z - 0.235)
            line = (np.maximum(u - 0.110, v - 0.070) > 0) & (np.maximum(u - 0.110, v - 0.070) < 0.95 * q)
            reg = np.where(line, RI["gold"], reg); add += np.where(line, -0.30, 0.0)
        gl = h1(np.floor((x - z * 0.9 + y) / (q * 3.0)))
        add += np.where(gl > 0.82, 0.20, 0.0)
    if name == "cross":
        cz = HB - 0.085
        cr = ((np.abs(x) < 0.85 * q) & (z < cz + 0.075) & (z > cz - 0.085)) | ((np.abs(z - cz - 0.015) < 0.75 * q) & (np.abs(x) < 0.066))
        reg = np.where(cr & (y < -D / 2 - 0.04), RI["hole"], reg)
    if name == "skull":
        f = y < -D / 2 - 0.05
        eye = f & (((np.abs(x) - 0.058) / 0.040) ** 2 + ((z - HB + 0.030) / 0.042) ** 2 < 1)
        spark = f & (np.hypot(np.abs(x) - 0.056, z - HB + 0.034) < 0.66 * q)
        nose = f & (np.abs(x) < 0.55 * q) & (np.abs(z - HB + 0.098) < 0.9 * q)
        reg = np.where(eye | nose, RI["hole"], reg)
        reg = np.where(spark, RI["ember"], reg)
    if name == "teeth":
        gap = (np.abs((x + 0.5 * q) / (2 * q) % 1 - 0.5) < 0.25) & (z < HB - 0.135)
        reg = np.where(gap & (y < -D / 2 - 0.10), RI["hole"], reg)
    if name == "coins":
        g = h1(np.floor(x / (1.9 * q) + np.floor((y - z) / (1.4 * q)) * 0.5) * 7.0 + np.floor((y - z) / (1.4 * q)) * 13.0)
        add += np.where(g > 0.74, 0.55, np.where(g < 0.22, -0.80, np.where(g < 0.50, -0.20, 0.0)))
    return reg, add


# ------------------------------------------------------------------- render ---
def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


CY, SY = math.cos(YAW), math.sin(YAW)
YM = np.array([[CY, -SY, 0], [SY, CY, 0], [0, 0, 1]])


def render(cid, c, lid_deg, dx=0.0, roll=0.0, glow=0.0):
    hinge = np.array([0, D / 2, HB])
    # shut, the lid's front lip is towards the camera; it opens up and over, away from us
    LM = rotx(-math.radians(lid_deg))
    RM = np.array([[math.cos(roll), 0, math.sin(roll)], [0, 1, 0], [-math.sin(roll), 0, math.cos(roll)]])
    V, F, own, RV = [], [], [], []
    off = 0
    for i, p in enumerate(c.parts):
        R = p["V"].copy()
        # a lid's own shell is written about z = 0 at the lip; the rest of its parts already sit in the shut chest
        if p["lid"] and p["name"] in ("lid",) or (p["lid"] and p["name"] in ("strap", "frame")):
            R = R + [0, 0, HB]
        X = (R - hinge) @ LM.T + hinge if p["lid"] else R
        X = (X @ RM.T) @ YM.T + [dx / PX, 0, 0]
        V.append(X); RV.append(R); F += [tuple(int(j) + off for j in f) for f in p["F"]]
        own += [i] * len(p["F"]); off += len(R)
    V, RV, own = np.vstack(V), np.vstack(RV), np.array(own)
    F = np.array(F)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    e1, e2 = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
    TN = np.cross(e1, e2); TN /= np.maximum(np.linalg.norm(TN, axis=1, keepdims=True), 1e-9)
    # smooth normals per vertex, per part
    VN = np.zeros_like(V)
    A = np.cross(e1, e2)
    for k in range(3): np.add.at(VN, F[:, k], A)
    VN /= np.maximum(np.linalg.norm(VN, axis=1, keepdims=True), 1e-9)
    base_u = -0.5 * (D * CY + W * abs(SY)) * math.sin(ELEV) - 0.02
    N = CELL * K
    hit = np.full((N, N), -1); dep = np.zeros((N, N)); pos = np.zeros((N, N, 3))
    d = tuple(-VIEW)
    for r in range(N):
        u = (BOT - (r + 0.5) / K) / PX + base_u
        for q in range(N):
            xw = ((q + 0.5) / K - CELL / 2) / PX
            if abs(xw) > 1.0 or u > 1.75 or u < -0.7: continue
            o = xw * np.array([1.0, 0, 0]) + u * UP + VIEW * 6
            loc, nrm, idx, dist = tree.ray_cast(tuple(o), d)
            if idx is None: continue
            hit[r, q] = idx; dep[r, q] = dist; pos[r, q] = loc
    on = hit >= 0
    idx = hit[on]; P = pos[on]; o = own[idx]
    # barycentric -> rest position, smooth normal
    a, b, cc = V[F[idx, 0]], V[F[idx, 1]], V[F[idx, 2]]
    v0, v1, v2 = b - a, cc - a, P - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-14)
    bv, bw = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    bu = 1 - bv - bw
    rest = bu[:, None] * RV[F[idx, 0]] + bv[:, None] * RV[F[idx, 1]] + bw[:, None] * RV[F[idx, 2]]
    sm = np.array([p["smooth"] for p in c.parts])[o]
    nv = bu[:, None] * VN[F[idx, 0]] + bv[:, None] * VN[F[idx, 1]] + bw[:, None] * VN[F[idx, 2]]
    nn = np.where(sm[:, None], nv, TN[idx]); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    back = (nn @ VIEW) < 0; nn[back] *= -1
    nl = nn @ KEY
    # shadows
    sh = np.zeros(len(P), bool)
    for i in range(len(P)):
        if nl[i] > 0.05:
            q0 = P[i] + nn[i] * 0.012 + KEY * 0.01
            sh[i] = tree.ray_cast(tuple(q0), tuple(KEY), 3.0)[2] is not None
    reg = np.array([p["reg"] for p in c.parts])[o].copy()
    names = np.array([p["name"] for p in c.parts])[o]
    lidp = np.array([p["lid"] for p in c.parts])[o]
    add = np.zeros(len(P))
    # the lid's hollow side: dark lining
    LN = nn @ YM                                            # back out of the yaw
    inner = np.zeros(len(P), bool)
    if lid_deg > 5:
        ang = math.radians(lid_deg)
        loc = (rest - hinge)
        prof = np.hypot(rest[:, 1] / (D / 2), (rest[:, 2] - HB) / 0.20)
        rn = nn @ YM @ LM                                   # normal in the lid's own (shut) frame
        inner = lidp & np.isin(names, ("lid", "strap", "frame")) & (rn[:, 2] < -0.05 + 0 * ang) & (rest[:, 2] > HB + 0.004)
    for nm in set(names):
        m = names == nm
        reg[m], add[m] = paint(cid, nm, rest[m], reg[m], nl[m])
    inside = np.isin(names, ("front", "back", "side")) & (np.abs(rest[:, 0]) < W / 2 - 0.045) & (np.abs(rest[:, 1]) < D / 2 - 0.045)
    reg[inner | inside] = RI["inner"]; add[inner | inside] = 0.0
    dk = inner & ((np.abs(rest[:, 1]) + 0.045) % 0.150 < 0.95 / PX) & (np.abs(rest[:, 0]) < W / 2 - 0.05)
    tone = np.full(len(P), 1.0)
    e = nl + add
    for th, st in ((0.12, 1), (0.665, 1), (0.93, 1)):
        tone += np.where(e > th, st, 0)
    tone += np.where(e < -0.42, -1, 0)
    lit = np.isin(reg, (RI["coin"], RI["gem"]))
    tone = np.where(sh & ~lit, np.minimum(tone, 1.0 + (nl > 0.5)), tone)
    if glow > 0:                                            # light out of the open box
        warm = np.where(inner, (rest[:, 1] > 0.06) * 1.0 + (rest[:, 1] > -0.12) * 1.0, 2.0)     # strongest by the hinge
        tone = np.where((inner | inside), 1 + warm * glow, tone)
        tone = np.where(dk, tone - 1, tone)
        rim = lidp & ~inner & (np.abs(rest[:, 2] - HB) < 0.02)
        tone = np.where(rim, tone + 1, tone)
    tone = np.clip(np.round(tone), 0, 4).astype(int)

    img = np.zeros((CELL, CELL, 4), np.uint8); cov = np.zeros((CELL, CELL), int)
    G = -np.ones((N, N), int); G[on] = np.arange(len(P))
    PD = np.full((CELL, CELL), 1e9); PO = -np.ones((CELL, CELL), int); PT = np.zeros((CELL, CELL), int); PR = np.zeros((CELL, CELL), int)
    for r in range(CELL):
        for q in range(CELL):
            s = G[r * K:r * K + K, q * K:q * K + K].ravel(); s = s[s >= 0]
            cov[r, q] = len(s)
            if len(s) * 2 < K * K: continue
            w = np.bincount(reg[s], minlength=len(RN)).astype(float)
            for nme, f in (("hole", 1.25), ("seam", 1.35), ("ember", 1.9), ("gold", 1.15), ("iron", 1.05)): w[RI[nme]] *= f
            g = int(w.argmax()); ss = s[reg[s] == g]
            t = int(np.bincount(tone[ss], minlength=5).argmax())
            PR[r, q], PT[r, q] = g, t
            PO[r, q] = np.bincount(o[ss]).argmax(); PD[r, q] = dep[r * K:r * K + K, q * K:q * K + K].ravel()[G[r * K:r * K + K, q * K:q * K + K].ravel() >= 0].mean()
            img[r, q, :3], img[r, q, 3] = COL[g, t], 255
    # where one thing stands clear of another behind it: a darker line on the one behind
    flat = {RI["ember"], RI["hole"], RI["coin"], RI["gem"]}
    for r in range(CELL):
        for q in range(CELL):
            if PO[r, q] < 0 or PR[r, q] in flat: continue
            for dr, dq in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                rr, qq = r + dr, q + dq
                if 0 <= rr < CELL and 0 <= qq < CELL and PO[rr, qq] >= 0 and PO[rr, qq] != PO[r, q] and PD[r, q] - PD[rr, qq] > 0.016:
                    img[r, q, :3] = COL[PR[r, q], max(PT[r, q] - 1, 0)]; break
    # one outline, outside the shape
    op = img[:, :, 3] > 0
    ol = np.zeros_like(op)
    ol[1:] |= op[:-1]; ol[:-1] |= op[1:]; ol[:, 1:] |= op[:, :-1]; ol[:, :-1] |= op[:, 1:]
    ol &= ~op
    img[ol] = rgb(OUTLINE[cid]) + (255,)
    return img


def png(path, a):
    h, w = a.shape[:2]
    raw = b"".join(b"\0" + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


if __name__ == "__main__":
    FR = [(0, 0, 0, 0), (0, -1, -0.030, 0), (0, 1, 0.030, 0), (6, 0, 0, 0), (34, 0, 0, .5), (74, 0, 0, 1), (116, 0, 0, 1), (106, 0, 0, 1)]
    SMOOTH = "--smooth" in ARGV                  # 16 frames: shut, 4 of rattle, the swing with its overshoot, open. For anim.cjs
    if SMOOTH:
        back = lambda t: 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2          # the game's own lid ease
        FR = [(0, 0, 0, 0), (0, -1, -0.030, 0), (4, 1, 0.030, 0), (0, -1, -0.030, 0), (7, 1, 0.030, 0.3)]
        FR += [(106 * back(i / 9), 0, 0, min(1, i / 4)) for i in range(1, 10)]
    os.makedirs(OUT, exist_ok=True)
    for cid, fn in (("ironbound", ironbound), ("reliquary", reliquary), ("bonebound", bonebound)):
        if ONLY and cid not in ONLY.split(","): continue
        c = fn()
        fr = [render(cid, c, *f) for f in (FR if "--quick" not in ARGV else [FR[0], FR[-1]])]
        png(os.path.join(OUT, cid + ("_quick" if "--quick" in ARGV else "_smooth" if SMOOTH else "_open") + ".png"), np.concatenate(fr, axis=1))
        n = len({tuple(p) for f in fr for p in f[f[:, :, 3] > 0][:, :3].tolist()})
        ys, xs = np.nonzero(fr[0][:, :, 3]); yo, xo = np.nonzero(fr[-1][:, :, 3])
        print(f"[chests] {cid}: shut {xs.max()-xs.min()+1}x{ys.max()-ys.min()+1} rows {ys.min()}-{ys.max()}, open {xo.max()-xo.min()+1}x{yo.max()-yo.min()+1} top row {yo.min()}, {n} colours, {time.time()-T0:.0f}s", flush=True)
