"""The Druid's beasts -- ONE four-legged rig, two variants: the BEAR FORM (summoner_bear) and the SPIRIT WOLF (wolf).
(A third table was added later on the same rig: the Hunter's WAR BOAR, variants/boar.py -> out/boar; its lineup is lineup_boar.cjs.)
(And a fourth, the first dungeon's GIANT RAT, variants/giant_rat.py -> out/giant_rat; its lineup is lineup_giant_rat.cjs. It is the
only variant that uses the two opt-in switches added for it, both against flicker in very small details:
  eyes_by_still  which eyes a view shows is decided once, from that view's still, so no eye comes or goes with a turn of the head;
  stamps         marks of a pixel or two (its incisors, its nose) are not ray-cast: each is ONE RIGID GROUP OF PIXELS whose shape
                 is decided once per view from the still, and which then only moves, whole, with the part it rides on.)

Started from ../ogre/ogre.py (the pipeline: procedural parts -> posed per frame -> ray-cast at KxK into
80x80 cells -> hard tone steps, overlap lines, one outline). The rig is new: these are the roster's first
quadrupeds. Nothing here reads or writes any other builder's folder.

(This copy, wilds_razorback/, draws the Wilds' RAZORBACK. It adds three more opt-in switches; without them it draws as before:
  strokes        quills, tusks, scars and locks of bristle as lines of pixels, decided once per view from the still (see THE STROKES below);
                 the channel `bristle` in a clip's frames stands the quills up (1) or lays them back (-1);
  extra_regions  more materials (his dried mud);
  extra          more clips: the entrance strips, written to out/<id>/enter/ with a 3x contact sheet each, enter_<dir>_<name>_3x.png.)

THE RIG  (forward is -Y, the beast's left is +X, the ground is z = 0)
  two girdles: the PELVIS frame (at the hips) and the CHEST frame (at the shoulders); the chest can RISE about
  the hips (rearing). The trunk, the neck and the tail are HOSES: rings swept along a curve between two frames,
  so the back bends and the neck reaches without any joint showing. Rigid masses (hump, skull, muzzle, jaw,
  ears...) ride the frames P, C, H (head), J (jaw), EL/ER (ears). Four legs, each two bones by IK from its
  joint to the wrist (fore) or the hock (hind) above the paw: the elbows point back, the knees forward.
  ONE pose in body space per frame; the eight views only turn the camera. Nothing is mirrored.

A VARIANT is a table: variants/<unit id>.py (proportions, sections, lumps, colours, the gait, and the four
clips as eight frames of channels each) plus a small paint() for its markings. See variants/wolf.py.

THE CLIPS  8 frames each. Frame 0 of the idle and of the attack is the still; attack 7 is the still.
  idle    breathing in the flank; the wolf's tail sways and an ear flicks; the bear shifts his weight and huffs.
  walk    bear: a slow four-beat lumber (LH, LF, RH, RF each on its own beat). wolf: a trot in diagonal pairs.
          The paws are planted for `duty` of the cycle and carried back at constant speed: they never slide.
  attack  the blow is frame 3; the hind paws never move and the hips stay over the centre line.
          bear: he half-rears and brings the RIGHT forepaw down in a heavy swipe. wolf: gathers, snaps a bite
          forward and down, holds and tugs, recovers.
  death   struck, the legs give, the beast rolls onto its side (its back away from the camera, so the legs
          and belly show) and lies still. Frames 6 and 7 are one picture; the corpse is frame 7.

SEATING  the lowest point of the still stands on row 72 in every view. With a camera 30 degrees up, paws that
  are further from the camera draw higher: only the nearest paws are on row 72. The walk is seated once per
  view so that the lowest point of the whole cycle is row 72.

RUN (from the game's root; about 25 s a variant)
  blender -b --factory-startup -P tools/blender-sprites/<this folder>/beast.py -- --variant summoner_bear|wolf|boar|giant_rat
      [--quick | --dirs se,ne | --anims attack | --no-gif]
Writes druid_beasts/out/<unit id>/: the 48 game files and the review sheets compare.png, eight.png, corpses.png,
all.gif, _views/. lineup.png (both beasts beside knight, mage, orc, ogre) is built by lineup.cjs afterwards.
"""

import math
import os
import runpy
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
UNIT = arg("--variant", "summoner_bear")
_VF = runpy.run_path(os.path.join(HERE, "variants", UNIT + ".py"))
V, PAINT = _VF["V"], _VF.get("paint")
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", UNIT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))      # the game's sprites: read only
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV
TAG = f"[{UNIT}]"

# ------------------------------------------------------- the sprite contract --
CELL = V.get("cell", 80)      # opt-in: a boss is drawn in 160, a colossal beast in 112; the feet stand 8 rows up from the bottom
FRAMES = 8
AX = CELL / 2.0                 # the centre line: between pixel columns 39 and 40
BOT_ROW = CELL - 8
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ palette ---
# Every colour is named in the variant's table; nothing else can reach a cell.
OUTLINE = V["outline"]
RAMPS = V["ramps"]           # shadow, base, light, highlight
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_EYE = ci(V["eye"][0])
C_EYE2 = ci(V["eye"][1]) if V["eye"][1] else -1
C_TRAIL = [ci(c) for c in V["trail"]]
STAMPS = V.get("stamps", [])                  # opt-in: dict(on=frame, segs=[(tip, root), ...] in that frame's space, col=hex[, hide=(view degrees, ...)])
C_STAMP = [ci(s_["col"]) for s_ in STAMPS]
STROKES = V.get("strokes", [])                # opt-in: quills, tusks, scars, bristles as pixel lines: see the STROKES section below
for s_ in STROKES:
    s_["ci"] = [ci(c) for c in s_["cols"]]
    s_["ce"] = ci(s_["edge"]) if s_.get("edge") else -1
BALL_STROKES = V["ball"]["strokes"] if V.get("ball") else []      # (opt-in) the thorns, eyes and tusks of the ball it rolls in as
for s_ in BALL_STROKES:
    s_["ci"] = [ci(c) for c in s_["cols"]]
    s_["ce"] = ci(s_["edge"]) if s_.get("edge") else -1
STROKE_REST = {}                              # (view, stroke) -> (its points relative to its root's pixel, its pixels) in that view's still
STROKE_AT = {}                                # (view, stroke) -> where its root stands on the screen in that view's still
STROKE_DEAD = {}                              # view -> the strokes its fallen body shows, decided once from the last frame of the death
STROKE_SEEN = {}                              # view -> the strokes that view's still shows
EXTRA = V.get("extra", {})                    # opt-in: more clips, name -> dict(frames=[...], dirs=(...), loop=n): out/<id>/enter/<id>_<dir>_<name>.png
STAMP_PAT = {}                                # (view, stamp) -> its pixels relative to its first point, as that view's still draws them
BIG_FORM = float(V.get("big_form", 0.0))      # opt-in: how much a vine is lit by the form it lies on rather than by its own roundness
STAMP_CLAMP = True                            # False only while a view is being seated: then a stamp may be what stands on the ground row

# regions: what a pixel can be. (name, weight when voting for a pixel,
# t0, t1, t2 = tone thresholds on N.L, rim tone (-1 none), takes cast shadows)
_T = V.get("tones", {})
REGIONS = [
    ("fur",   1.0) + _T.get("fur", (0.06, 0.60, 9.0)) + (2, True),
    ("furdk", 1.0) + _T.get("furdk", (0.06, 0.60, 9.0)) + (2, True),
    ("furdp", 1.0) + _T.get("furdp", (0.06, 0.60, 9.0)) + (2, True),
    ("pale",  1.15) + _T.get("pale", (-0.02, 0.55, 9.0)) + (-1, True),
    ("nose",  1.7, 0.0, 0.72, 9.0, -1, False),
    ("claw",  1.9, -0.10, 0.40, 9.0, -1, False),
    ("mouth", 1.3, 0, 9, 9, -1, False),
    ("teeth", 2.2, -0.10, 0.40, 9.0, -1, False),
    ("earin", 1.0, 0, 9, 9, -1, False),
] + [tuple(r_) for r_ in V.get("extra_regions", [])]      # opt-in: more materials (name, weight, t0, t1, t2, rim tone, takes cast shadows), each with a ramp
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[1] for r in REGIONS])
REG_T0 = np.array([float(r[2]) for r in REGIONS])
REG_T1 = np.array([float(r[3]) for r in REGIONS])
REG_T2 = np.array([float(r[4]) for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_CAST = np.array([r[6] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[0]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[0] in ("mouth", "earin") for r in REGIONS])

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
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb, group, smooth, caster, m [, hose, paint])
LEGS = ("fl", "fr", "hl", "hr")
GROUPS = ["", "body", "head", "jaw", "ear", "tail"] + [f"{l}_{s}" for l in LEGS for s in ("u", "l", "p")]


def part(name, geo, front, back=None, group="body", smooth=True, caster=True, center=None, m=None):
    V_ = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    n = np.cross(V_[F[:, 1]] - V_[F[:, 0]], V_[F[:, 2]] - V_[F[:, 0]])
    fc = V_[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = V_.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front])
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V_, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name)
    PARTS.append(p)
    return p


UPZ = np.array([0.0, 0.0, 1.0])
FWD = np.array([0.0, -1.0, 0.0])


def hose_pts(h, P0, d0, u0, P1, d1, u1, wide=None):
    """The rings of a hose swept along the curve from P0 (leaving along d0) to P1 (arriving along d1).
    Beyond either end it runs straight on. u0, u1: which way is 'up' for the rings at the ends."""
    P0, P1, d0, d1 = (np.asarray(a, dtype=float) for a in (P0, P1, unitv(d0), unitv(d1)))
    Tt, A, Bc = h["T"], h["A"], h["B"]
    if wide is not None:
        A = A * wide
    L = float(np.linalg.norm(P1 - P0))
    t = np.clip(Tt, 0.0, 1.0)[:, None]
    m0, m1 = d0 * L, d1 * L
    c = (2 * t ** 3 - 3 * t ** 2 + 1) * P0 + (t ** 3 - 2 * t ** 2 + t) * m0 + (-2 * t ** 3 + 3 * t ** 2) * P1 + (t ** 3 - t ** 2) * m1
    dc = (6 * t ** 2 - 6 * t) * P0 + (3 * t ** 2 - 4 * t + 1) * m0 + (-6 * t ** 2 + 6 * t) * P1 + (3 * t ** 2 - 2 * t) * m1
    c = c + np.where(Tt[:, None] < 0, d0 * (Tt[:, None] * h["L"]), 0.0) + np.where(Tt[:, None] > 1, d1 * ((Tt[:, None] - 1) * h["L"]), 0.0)
    tan = dc / np.maximum(np.linalg.norm(dc, axis=1, keepdims=True), 1e-9)
    s = t * t * (3 - 2 * t)
    up = np.asarray(u0, dtype=float) * (1 - s) + np.asarray(u1, dtype=float) * s
    up = up - tan * (up * tan).sum(1, keepdims=True)
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    side = np.cross(up, tan)
    return c + side * A[:, None] + up * Bc[:, None]


def mk_hose(name, secs, P0, d0, P1, d1, front, group, seg=20, sub=3, n=2.0, caster=True):
    """A hose at rest. secs: (t, half-width, half-height[, centre up[, centre across]]); t = 0 at P0, 1 at P1."""
    rows = catmull([tuple(s) + (0.0, 0.0)[len(s) - 3:] for s in secs], sub)
    e = 2.0 / n
    Ts, As, Bs, faces = [], [], [], []
    for (t, rx, rz, dz, dx) in rows:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            Ts.append(t)
            As.append(dx + max(rx, 5e-4) * _pw(math.cos(a), e))
            Bs.append(dz + max(rz, 5e-4) * _pw(math.sin(a), e))
    nr = len(rows)
    for j in range(nr - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    for end in (0, nr - 1):
        c = len(Ts)
        Ts.append(rows[end][0]); As.append(rows[end][4]); Bs.append(rows[end][3])
        for i in range(seg):
            faces.append((c, end * seg + i, end * seg + (i + 1) % seg))
    P0, P1 = np.asarray(P0, dtype=float), np.asarray(P1, dtype=float)
    h = dict(T=np.array(Ts), A=np.array(As), B=np.array(Bs), L=float(np.linalg.norm(P1 - P0)))
    rest = hose_pts(h, P0, d0, UPZ, P1, d1, UPZ)
    t_lo, t_hi = rows[0][0] + 0.06, rows[-1][0] - 0.06

    def cen(p):
        tt = min(max(float((p - P0) @ (P1 - P0)) / h["L"] ** 2, t_lo), t_hi)
        return P0 + (P1 - P0) * tt

    p = part(name, (rest.tolist(), faces), front, group=group, caster=caster, center=cen)
    p["hose"] = h
    p["rows"], p["rest_args"] = rows, (P0, d0, UPZ, P1, d1, UPZ)
    p["paint"] = np.stack([h["A"], h["T"], h["B"]], 1)
    return p


# ---- the frames at rest: pelvis and chest pivots, the head's pivot
CEN = np.array([0.0, -float(V.get("centre_y", 0.0)), 0.0])          # moves the whole beast so that centre_y stands on the centre line
HIPP = np.array([0.0, V["hip"][0], V["hip"][1]])
SHOP = np.array([0.0, V["sho"][0], V["sho"][1]])
HS = float(V.get("head_scale", 1.0))                     # the head's parts are written at scale 1 and enlarged about its pivot
HEAD_AT = np.array(V["head_at"], dtype=float)
HEAD_PITCH = float(V.get("head_pitch", 0.0))            # how far the nose points down at rest (degrees)
JAW_AT, EAR_AT = np.array(V["jaw_at"], dtype=float) * HS, np.array(V["ear_at"], dtype=float) * HS
JAW_REST = float(V.get("jaw_rest", 0.0))                # how far the mouth hangs open at rest (degrees)
MX = np.array([-1.0, 1.0, 1.0])

mk_hose("trunk", V["trunk"], HIPP, FWD, SHOP, FWD, "fur", "body", seg=28, n=V.get("trunk_n", 2.0))
NK = V["neck"]
NK_AT, NK_TO = np.array(NK["at"], dtype=float), np.array(NK["to"], dtype=float) * HS
mk_hose("neck", NK["secs"], SHOP + NK_AT, NK["d0"], SHOP + HEAD_AT + NK_TO, NK["d1"], "fur", "body", seg=20)
TL = V.get("tail")
if TL:
    TL_AT, TL_VEC = np.array(TL["at"], dtype=float), np.array(TL["vec"], dtype=float)
    mk_hose("tail", TL["secs"], HIPP + TL_AT, TL["d0"], HIPP + TL_AT + TL_VEC, TL["d1"], "fur", "tail", seg=14, caster=False)


def _lump(d, side=0):
    """One rigid mass, in its frame's own space (side: 0 as written, +1 left, -1 right of a mirrored pair)."""
    sx = np.array([-1.0 if side < 0 else 1.0, 1.0, 1.0])
    k = HS if d["on"] in ("H", "J", "E") else 1.0
    if d.get("kind", "ell") == "ell":
        n1, n2 = d.get("n", (1.0, 1.0))
        geo = superellipsoid(*(np.array(d["size"]) * k), n1, n2, U=d.get("U", 16), V=d.get("V", 8), c=tuple(np.array(d["at"]) * sx * k))
    elif d["kind"] == "loft":          # opt-in: a solid lofted forward through sections (distance forward, half width, half height, centre up, squareness)
        g_ = tube([(q[0] * k, q[1] * k, q[2] * k, 0.0, q[3] * k, q[4] if len(q) > 4 else 2.0) for q in d["secs"]], seg=d.get("U", 20), sub=d.get("sub", 3))
        a_ = np.array(d.get("at", (0.0, 0.0, 0.0))) * sx * k
        geo = ([(x_ + a_[0], -z_ + a_[1], y_ + a_[2]) for x_, y_, z_ in g_[0]], g_[1])
    else:
        r0, r1 = d["r"]
        geo = sweep([tuple(np.array(p) * sx * k) for p in d["path"]], lambda t: (r0 * (1 - t) + r1 * t) * k, seg=8, flat=d.get("flat", 1.0),
                    up=d.get("up", (1, 0, 0)))
    name = d["name"] + ("_l" if side > 0 else "_r" if side < 0 else "")
    on = d["on"] + (("L" if side > 0 else "R") if d["on"] == "E" else "")
    p = part(name, geo, d["reg"], group=d["grp"], caster=d.get("caster", True), m=on)
    p["paint"] = p["V"] / k                 # the markings are written at scale 1


for _d in V["lumps"]:
    if _d.get("sym"):
        _lump(_d, 1)
        _lump(_d, -1)
    else:
        _lump(_d)

# ---- the legs: two tubes that hang down -Z from the joint, and a paw (origin under its middle, on the ground)
LEG = {}
for _l in LEGS:
    _t = V["fore"] if _l[0] == "f" else V["hind"]
    _s = 1.0 if _l[1] == "l" else -1.0
    LEG[_l] = dict(t=_t, s=_s, joint=np.array(_t["joint"]) * (_s, 1, 1), on="C" if _l[0] == "f" else "P")
    part(f"ua_{_l}", tube(_t["ua_sec"], seg=14), _t["upper"], group=f"{_l}_u", caster=False)
    part(f"fa_{_l}", tube(_t["fa_sec"], seg=12), _t["lower"], group=f"{_l}_l", caster=False)
    _pw_ = _t["paw"]
    _geo = [superellipsoid(*_pw_["size"], 0.8, 0.85, U=12, V=6, c=_pw_["at"])]
    if _t.get("mt"):          # a long hock (the wolf's hind leg): from the hock down to the paw
        _w = np.array(_t["wrist"], dtype=float)
        _geo.append(sweep([tuple(_w + (0, 0.0, 0.02)), tuple(_w * 0.5 + (0, 0.0, 0.02)), (0.0, 0.0, 0.045)],
                          lambda t, a=_t["mt"]: a[0] * (1 - t) + a[1] * t, seg=8, up=(0, 1, 0)))
    part(f"paw_{_l}", merge(*_geo), _t["paw_reg"], group=f"{_l}_p", caster=False)
    for _k, (_a, _b) in enumerate(_t.get("claws", [])):
        part(f"claw_{_l}{_k}", sweep([_a, tuple((np.array(_a) + np.array(_b)) / 2 + (0, 0, 0.006)), _b],
                                     lambda t, r=_t["claw_r"]: r[0] * (1 - t) + r[1] * t, seg=6, up=(1, 0, 0)),
             "claw", group=f"{_l}_p", caster=False, m=f"paw_{_l}")

# ---- (opt-in) THE VINES: ropes wound round the hoses (trunk, neck, tail) and the leg bones, or laid along a path on them. They are solids like
# everything else, written in their host's own space, so they bend with it; the channel `loose` lets the weave of the hoses spring open.
#   on="trunk", t=(from, to), turns, phase (0 = its left side, 0.25 = the top), r=thickness (or r=(a, b)), lift (its middle above the skin), reg
#   or on=..., path=[(t, across, up), ...] in the hose's space ((across, forward, down the bone) on a leg)
VINE_GRP = dict(trunk="body", neck="body", tail="tail")


def _rope(P, radii, out, seg=7):
    """A closed tube through the points P; out(i): which way is away from the host there."""
    rings_, n = [], len(P)
    for i in range(n):
        tn = unitv(P[min(i + 1, n - 1)] - P[max(i - 1, 0)])
        o_ = np.asarray(out[i], dtype=float)
        o_ = o_ - tn * float(o_ @ tn)
        if np.linalg.norm(o_) < 1e-6:
            o_ = np.cross(tn, (0.3, 0.5, 0.8))
        o_ = unitv(o_)
        s_ = np.cross(tn, o_)
        rings_.append([tuple(P[i] + radii[i] * (math.cos(2 * math.pi * k / seg) * s_ + math.sin(2 * math.pi * k / seg) * o_)) for k in range(seg)])
    return loft(rings_)


def _solid(name, geo, reg, group, m, flip=False):
    V_ = np.array(geo[0], dtype=float)
    F = np.array([t for f in geo[1] for t in ([f] if len(f) == 3 else [(f[0], f[1], f[2]), (f[0], f[2], f[3])])], dtype=np.int64)
    c = V_.mean(0)
    a, b, d = V_[F[:, 0]] - c, V_[F[:, 1]] - c, V_[F[:, 2]] - c
    if (np.cross(a, b) * d).sum() < 0:
        F = F[:, ::-1].copy()
    rf = np.full(len(F), RI[reg])
    p = dict(name=name, V=V_, F=F, rf=rf, rb=rf.copy(), group=GROUPS.index(group), smooth=True, caster=False, m=m)
    PARTS.append(p)
    return p


def _vine(d, k_):
    on = d["on"]
    hose_ = on in VINE_GRP
    if hose_:
        host = next(p for p in PARTS if p["name"] == on)
        rows, L = host["rows"], host["hose"]["L"]
        sec = lambda t: [float(np.interp(t, [r[0] for r in rows], [r[j] for r in rows])) for j in (4, 3, 1, 2)]      # centre across, centre up, half width, half height
    else:
        t_ = V["fore"] if on[3] == "f" else V["hind"]
        rows = sorted(tuple(s) + (0.0, 0.0)[len(s) - 3:] for s in t_["ua_sec" if on[0] == "u" else "fa_sec"])
        L = 1.0
        sec = lambda t: [float(np.interp(-t, [r[0] for r in rows], [r[j] for r in rows])) for j in (3, 4, 1, 2)]
    r0, r1 = (d["r"][0], d["r"][-1]) if isinstance(d["r"], (tuple, list)) else (d["r"], d["r"])
    P, out, rad = [], [], []
    if "path" in d:
        q = [np.array(p_, dtype=float) for p_ in d["path"]]
        n = d.get("n", 14)
        for i in range(n + 1):
            c = curve_at(q, i / n)
            cx, cz, rx, rz = sec(c[0])
            P.append((c[1], c[0] * L, c[2])); out.append((c[1] - cx, 0.0, c[2] - cz))
            rad.append(float(np.interp(i / n, np.linspace(0, 1, len(d["r"])), d["r"])) if isinstance(d["r"], (tuple, list)) else r0)
    else:
        t0, t1 = d["t"]
        n = d.get("n", max(10, int(abs(d["turns"]) * 16)))
        for i in range(n + 1):
            u = i / n
            t = t0 + (t1 - t0) * u
            cx, cz, rx, rz = sec(t)
            th = 2 * math.pi * (d.get("phase", 0.0) + d["turns"] * u)
            end = min(u, 1 - u) * n / 2.0                                   # the ends dive under the skin
            lift = d.get("lift", 0.0) - (0.8 * r0 * max(0.0, 1.0 - end) if d.get("dive", True) else 0.0)
            wob = d.get("wob", 0.0) * math.sin(5.1 * th + 7 * d.get("phase", 0.0))
            ca, sa = math.cos(th), math.sin(th)
            P.append((cx + (rx + lift) * ca, t * L + wob, cz + (rz + lift) * sa)); out.append((ca, 0.0, sa)); rad.append(r0 * (1 - u) + r1 * u)
    P = np.array(P, dtype=float)
    geo = _rope(P, rad, out, d.get("seg", 7))
    G = np.array(geo[0], dtype=float)
    name = d.get("name", f"vine_{on}_{k_}")
    if hose_:
        h = dict(T=G[:, 1] / L, A=G[:, 0], B=G[:, 2], L=L)
        rest = hose_pts(h, *host["rest_args"])
        p = _solid(name, (rest.tolist(), geo[1]), d.get("reg", "fur"), d.get("grp", VINE_GRP[on]), on)
        p.update(hose=h, host=on, paint=np.stack([h["A"], h["T"], h["B"]], 1), loose=-0.3 + 1.6 * hash1(k_ + 3),
                 mid=np.concatenate([np.repeat(P[:, (0, 2)], len(geo[0]) // len(P), 0), P[(0, -1), :][:, (0, 2)]]))
    else:
        rest = np.stack([G[:, 0], G[:, 2], -G[:, 1]], 1)
        p = _solid(name, (rest.tolist(), geo[1]), d.get("reg", "fur"), on.split("_")[1] + ("_u" if on[0] == "u" else "_l"), on)
        p["paint"] = rest
    return p


def curve_at(Q, t):
    """The point at t of a smooth curve through the points Q (evenly spaced in t)."""
    n = len(Q) - 1
    u = min(max(t, 0.0), 1.0) * n
    i = min(int(u), n - 1)
    t = u - i
    a, b, c, d = Q[max(i - 1, 0)], Q[i], Q[i + 1], Q[min(i + 2, n)]
    return 0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)


for _k, _d in enumerate(V.get("vines", [])):
    _vine(_d, _k)

# ---- (opt-in) THE BALL it rolls in as: its own solids about its own middle (forward is -Y, as for the beast), shown only in the frames of an
# entrance that have the key `ball`; the beast itself is hidden there (all of it, or all but the groups named in ball["show"]).
BALL = V.get("ball")
if BALL:
    _solid("ball_core", superellipsoid(*(2 * BALL["core"],) * 3, 1.0, 1.0, U=20, V=12), "furdp", "body", "BALL")
    for _k, _d in enumerate(BALL["ropes"]):         # (which way its plane looks, how far from the middle it lies, thickness, material, from, to (turns), group)
        _n = unitv(_d[0])
        _u = unitv(np.cross(_n, (1.0, 0.0, 0.0)) if abs(_n[0]) < 0.9 else np.cross(_n, (0.0, 0.0, 1.0)))
        _w = np.cross(_n, _u)
        _rr = math.sqrt(max(BALL["r"] ** 2 - _d[1] ** 2, 1e-4))
        _P = np.array([_n * _d[1] + _rr * (math.cos(2 * math.pi * t) * _u + math.sin(2 * math.pi * t) * _w) for t in np.linspace(_d[4], _d[5], 34)])
        _solid(f"ball_{_k}", _rope(_P, [_d[2]] * len(_P), _P), _d[3], _d[6] if len(_d) > 6 else "body", "BALL")
for _p in PARTS:
    _p["ball"] = _p["m"] == "BALL"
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
REST = np.concatenate([p.get("paint", p["V"]) for p in PARTS])        # the space the markings are painted in
TP_ARR = np.array([p["name"] for p in PARTS])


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


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    if PAINT is None:
        return reg
    return PAINT(TP_ARR[pidx], rest[:, 0], rest[:, 1], rest[:, 2], reg.copy(), RI, np)


# the projection
S_PX = float(arg("--scale", V["s_px"]))
AY = 66.0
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


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


def ik2(S, Tg, l1, l2, pole):
    """Two-bone reach from S to Tg -> (middle joint, end actually reached)."""
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc


def limb_m(S, E, ref=(0, -1, 0.3)):
    return T(S) @ R4(aim((0, 0, -1), (0, -1, 0), E - S, ref))


def rest_paws():
    return {k: (x, y, 0.0, toe, 0.0) for k, (x, y, toe) in V["paws"].items()}


def base_pose():
    return dict(b=np.zeros(3), rise=0.0, p_off=np.zeros(3), p_ypr=(0.0, 0.0, 0.0), c_off=np.zeros(3), c_ypr=(0.0, 0.0, 0.0),
                head=np.zeros(3), h_ypr=(0.0, 0.0, 0.0), jaw=0.0, ears=(0.0, 0.0), tail=(0.0, 0.0), breath=0.0, bristle=0.0, loose=0.0,
                paws=rest_paws(), free=0.0, fall=0.0, blink=0, trail=0)


def apply(C, k):
    """One frame of a clip's table on to the rest pose. bz, c_z, p_z are sprite pixels; bzu is units; angles are degrees
    (yaw + turns left, pitch + puts the nose down, roll + tips the top to the beast's left)."""
    C["b"] = np.array([k.get("bx", 0.0), k.get("by", 0.0), px_up(k.get("bz", 0.0)) + k.get("bzu", 0.0)])
    C["rise"] = float(k.get("rise", 0.0))
    C["p_off"] = np.array([0.0, 0.0, px_up(k.get("p_z", 0.0))])
    C["p_ypr"] = tuple(k.get("p", (0.0, 0.0, 0.0)))
    C["c_off"] = np.array([k.get("c_x", 0.0), k.get("c_y", 0.0), px_up(k.get("c_z", 0.0))])
    C["c_ypr"] = tuple(k.get("c", (0.0, 0.0, 0.0)))
    C["head"] = np.array(k.get("head", (0.0, 0.0, 0.0)), dtype=float)
    C["h_ypr"] = tuple(k.get("h", (0.0, 0.0, 0.0)))
    C["jaw"] = float(k.get("jaw", 0.0))
    C["ears"] = tuple(k.get("ears", (0.0, 0.0)))
    C["tail"] = tuple(k.get("tail", (0.0, 0.0)))
    C["breath"] = float(k.get("breath", 0.0))
    C["bristle"] = float(k.get("bristle", 0.0))
    C["loose"] = float(k.get("loose", 0.0))
    for name, d in k.get("paws", {}).items():
        x, y, z, toe, _ = C["paws"][name]
        C["paws"][name] = (x + d[0], y + d[1], z + d[2], toe, d[3] if len(d) > 3 else 0.0)
    for key in ("free", "fall", "blink", "trail"):
        C[key] = k.get(key, 0)
    return C


GAIT = V["gait"]


def foot_path(p, rest, hind):
    """One paw through the walk cycle, p = 0 at its contact. Planted for `duty` of the cycle and carried back at a
    constant speed (no sliding); then picked up, the wrist folding, swung forward and set down."""
    x, y0, _, toe, _ = rest
    y0 += GAIT.get("hind_fwd", 0.0) if hind else 0.0
    S, D = GAIT["stride"], GAIT["duty"]
    p = p % 1.0
    if p <= D + 1e-9:
        return (x, y0 - S / 2 + S * p / D, 0.0, toe, 0.0)
    t = (p - D) / (1 - D)
    return (x, y0 + S / 2 - S * ease(t), GAIT["lift"] * math.sin(math.pi * t) ** 0.8, toe, GAIT["flex"] * math.sin(math.pi * t) * (1 - 1.5 * t))


def channels(anim, f):
    C = base_pose()
    tab = EXTRA[anim]["frames"] if anim in EXTRA else V[anim]
    f = int(f) % len(tab)
    k = tab[f]
    if k is None:                      # the still itself
        return apply(C, V["idle"][0])
    apply(C, k)
    if anim == "walk":
        R = rest_paws()
        for leg in LEGS:
            C["paws"][leg] = foot_path(f / FRAMES + GAIT["phase"][leg], R[leg], leg[0] == "h")
    return C


FALL_SIDE = {0: 1.0, 45: 1.0, 90: 1.0, 135: 1.0, 180: 1.0, 225: -1.0, 270: -1.0, 315: -1.0}   # +1: it comes to lie on its LEFT side
TURN = {d: float(V.get("turn", {}).get(d, 0.0)) for d in FALL_SIDE}
SLIDE = {}                   # per view: (x, depth) that put the fallen body in the middle of the cell, on the ground row
REACH_WARN = []
LOW_OK = False               # True while a clip may draw below the ground row (nothing may, for now)


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    C = channels(anim, f)
    ROOT = R4(rot("z", view_deg))
    b = C["b"] + CEN
    ball = (EXTRA[anim]["frames"][f] or {}).get("ball") if anim in EXTRA else None
    fore = (EXTRA[anim]["frames"][f] or {}).get("fore", 0.0) if anim in EXTRA else 0.0        # a ball rests on the anchor itself: how much of that step towards the camera
    Pm = T(b + HIPP + C["p_off"]) @ R4(ypr(*C["p_ypr"]))
    Bm = T(b + HIPP) @ R4(rot("x", -C["rise"])) @ T(-HIPP)                 # the forequarters rise about the hips
    Cm = Bm @ T(SHOP + C["c_off"]) @ R4(ypr(*C["c_ypr"]))
    fall = float(C["fall"])
    side = FALL_SIDE[view_deg]
    dead = ease(min(max(float(C["free"]), 0.0), 1.0))
    hd = np.array(V["dead_head"], dtype=float) * (side, 1, 1) * dead
    H = Cm @ T(HEAD_AT + C["head"] + hd) @ R4(ypr(C["h_ypr"][0], C["h_ypr"][1] + HEAD_PITCH, C["h_ypr"][2]))
    J = H @ T(JAW_AT) @ R4(rot("x", C["jaw"] + JAW_REST * (1.0 - dead))) @ T(-JAW_AT)
    M = {"P": Pm, "C": Cm, "H": H, "J": J}
    if ball:
        M["BALL"] = T((ball.get("x", 0.0), ball.get("y", 0.0), BALL["rest"] + ball.get("z", 0.0))) @ R4(rot("x", ball["turn"]) * ball.get("size", 1.0))
    for n_, sg, back in (("EL", 1.0, C["ears"][0]), ("ER", -1.0, C["ears"][1])):
        M[n_] = H @ T(EAR_AT * (sg, 1, 1)) @ R4(ypr(0.0, -back, sg * back * 0.25)) @ T(-EAR_AT * (sg, 1, 1))
    # ---- the legs
    reach = {}
    for leg in LEGS:
        L_ = LEG[leg]
        t_, sg = L_["t"], L_["s"]
        Fr = M[L_["on"]]
        joint = xform(Fr, L_["joint"])
        x, y, z, toe, pit = C["paws"][leg]
        pos = np.array([x, y, z]) + CEN
        Rp = rot("z", toe) @ rot("x", pit)
        if dead > 0:                       # the paw lets go of the ground and hangs from the body
            lm = V["limp"][("down_" if sg * side > 0 else "up_") + leg[0]]
            lp = L_["joint"] + np.array([lm[0] * side, lm[1], lm[2]])
            pos = lerp(pos, xform(Fr, lp), dead)
            if dead > 0.5:
                Rp = Fr[:3, :3] @ rot("z", toe) @ rot("x", lm[3])
        Fm = T(pos) @ R4(Rp)
        wr = xform(Fm, np.array(t_["wrist"], dtype=float))
        pole = Fr[:3, :3] @ (np.array(t_["pole"], dtype=float) * (sg, 1, 1))
        El, Hd = ik2(joint, wr, t_["ua"], t_["fa"], pole)
        miss = float(np.linalg.norm(Hd - wr))
        reach[leg] = miss
        if miss > 0.004:                   # out of reach: the paw comes to the leg, not the leg to the paw
            Fm = T(Hd - wr) @ Fm
            if miss > 0.03 and dead == 0 and (anim, f, leg) not in REACH_WARN:
                REACH_WARN.append((anim, f, leg))
                print(f"{TAG} note: {anim} {f}: the {leg} paw was {miss:.3f} out of reach and was pulled in")
        M[f"ua_{leg}"] = limb_m(joint, El)
        M[f"fa_{leg}"] = limb_m(El, Hd)
        M[f"paw_{leg}"] = Fm
    # ---- the fall: the whole body rolls about its own middle on to its side, and sinks until it lies on the ground
    Fa = None
    if fall != 0:
        e = ease(min(abs(fall), 1.0))
        ang = 90.0 * e + (4.0 if abs(fall) > 1.0 else 0.0)
        c = np.array([0.0, 0.0, V["zc"] + b[2]])
        Fa = R4(rot("z", TURN[view_deg] * e)) @ T((0.0, 0.0, (V["lie_z"] - c[2]) * e)) @ T(c) @ R4(rot("y", side * ang)) @ T(-c)
    W = np.zeros((NV_ALL, 3))
    BN = np.zeros((NV_ALL, 3)) if BIG_FORM else None
    wide = 1.0 + 0.045 * C["breath"]
    HOSE_ARGS = {}
    for p in PARTS:
        n = p["name"]
        if p["ball"] != bool(ball) and not (ball and GROUPS[p["group"]] in ball.get("show", ())):
            if n in ("trunk", "neck", "tail"):
                HOSE_ARGS[n] = None
            Vr = np.repeat((M["BALL"] if ball else Pm)[None, :3, 3], len(p["V"]), 0)              # not in this frame: a point in the middle of the other body
        elif p["ball"]:
            Vr = xform(M["BALL"], p["V"])
            if BIG_FORM:
                o_ = (Vr - M["BALL"][:3, 3]) @ ROOT[:3, :3].T
                BN[p["off"]:p["off"] + len(Vr)] = 0.55 * BIG_FORM * o_ / np.maximum(np.linalg.norm(o_, axis=1, keepdims=True), 1e-6)
        elif p.get("host"):                  # (opt-in) a vine wound round a hose: the same curve as its host, this frame
            h_ = p["hose"]
            if C["loose"]:
                k_, s_ = 1.0 + 0.30 * C["loose"] * p["loose"], 1.0 - 0.22 * C["loose"]                  # wider coils of slacker, thinner rope
                a0_, b0_ = p["mid"][:, 0], p["mid"][:, 1]
                h_ = dict(T=h_["T"], A=a0_ * k_ + (h_["A"] - a0_) * s_, B=b0_ * k_ + (h_["B"] - b0_) * s_, L=h_["L"])
            hw = 1.0 + (wide - 1.0) * np.exp(-((h_["T"] - 0.45) / 0.40) ** 2) if p["host"] == "trunk" else None
            Vr = hose_pts(h_, *HOSE_ARGS[p["host"]], wide=hw)
            if BIG_FORM:                   # which way the body itself looks where this bit of vine lies on it
                rows_ = next(q["rows"] for q in PARTS if q["name"] == p["host"])
                mid_ = hose_pts(dict(T=h_["T"], A=np.zeros(len(Vr)), B=np.interp(h_["T"], [r[0] for r in rows_], [r[3] for r in rows_]), L=h_["L"]), *HOSE_ARGS[p["host"]])
                o_ = (Vr - mid_) @ (ROOT[:3, :3] if Fa is None else ROOT[:3, :3] @ Fa[:3, :3]).T
                BN[p["off"]:p["off"] + len(Vr)] = BIG_FORM * o_ / np.maximum(np.linalg.norm(o_, axis=1, keepdims=True), 1e-6)
        elif n == "trunk":
            HOSE_ARGS[n] = (Pm[:3, 3], Pm[:3, :3] @ FWD, Pm[:3, 2], Cm[:3, 3], Cm[:3, :3] @ FWD, Cm[:3, 2])
            hw = 1.0 + (wide - 1.0) * np.exp(-((p["hose"]["T"] - 0.45) / 0.40) ** 2)
            Vr = hose_pts(p["hose"], Pm[:3, 3], Pm[:3, :3] @ FWD, Pm[:3, 2], Cm[:3, 3], Cm[:3, :3] @ FWD, Cm[:3, 2], wide=hw)
        elif n == "neck":
            HOSE_ARGS[n] = (xform(Cm, NK_AT), Cm[:3, :3] @ np.array(NK["d0"], dtype=float), Cm[:3, 2],
                            xform(H, NK_TO), H[:3, :3] @ np.array(NK["d1"], dtype=float), H[:3, 2])
            Vr = hose_pts(p["hose"], xform(Cm, NK_AT), Cm[:3, :3] @ np.array(NK["d0"], dtype=float), Cm[:3, 2],
                          xform(H, NK_TO), H[:3, :3] @ np.array(NK["d1"], dtype=float), H[:3, 2])
        elif n == "tail":
            sway, lift = C["tail"]
            Rt = rot("z", sway) @ rot("x", lift)
            Rt2 = rot("z", sway * 1.6) @ rot("x", lift * 1.25)            # the tip swings further than the root
            P0_ = xform(Pm, TL_AT)
            HOSE_ARGS[n] = (P0_, Pm[:3, :3] @ Rt @ np.array(TL["d0"], dtype=float), Pm[:3, 2],
                            P0_ + Pm[:3, :3] @ (Rt2 @ TL_VEC), Pm[:3, :3] @ Rt2 @ np.array(TL["d1"], dtype=float), Pm[:3, 2])
            Vr = hose_pts(p["hose"], P0_, Pm[:3, :3] @ Rt @ np.array(TL["d0"], dtype=float), Pm[:3, 2],
                          P0_ + Pm[:3, :3] @ (Rt2 @ TL_VEC), Pm[:3, :3] @ Rt2 @ np.array(TL["d1"], dtype=float), Pm[:3, 2])
        else:
            Vr = xform(M[p["m"]], p["V"])
        if Fa is not None:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    if fall != 0 and view_deg in SLIDE:       # a body lies where it fell: it is moved whole into the cell, never squashed
        e = ease(min(abs(fall) / 0.9, 1.0))
        W[:, 0] += SLIDE[view_deg][0] * e
        W[:, 1] += SLIDE[view_deg][1] * e
    step = np.zeros(3)
    if fore:
        step[1] = fore * (AY - (BOT_ROW - 0.5)) / (S_PX * UPV[1])
        W = W + step
    if not LOW_OK:
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    FR = ROOT if Fa is None else ROOT @ Fa
    HB = FR @ H
    (ex, ey, ez), en = V["eyes"]
    ex, ey, ez = ex * HS, ey * HS, ez * HS
    # which legs are on the far side of the body from the camera (they are drawn darker)
    far = []
    for a_, b_ in (("fl", "fr"), ("hl", "hr")):
        da, db = (float(xform(FR @ M[LEG[n_]["on"]], LEG[n_]["joint"]) @ VIEW) for n_ in (a_, b_))
        if abs(da - db) > 0.06:
            far.append(a_ if da < db else b_)
    sl = np.zeros(3)
    if fall != 0 and view_deg in SLIDE:
        sl = np.array([SLIDE[view_deg][0], SLIDE[view_deg][1], 0.0]) * ease(min(abs(fall) / 0.9, 1.0))
    sl = sl + step
    eyes = [(xform(HB, (sg * ex, ey, ez)) + sl, HB[:3, :3] @ unitv((sg * en[0], en[1], en[2]))) for sg in (1.0, -1.0)]
    trail = []
    if C["trail"]:           # where the claws of the right forepaw have just been: from the top of the swing down to the blow
        C2 = channels(anim, f - 1)
        a0, a1 = np.array(C2["paws"]["fr"][:3]) + CEN, np.array(C["paws"]["fr"][:3]) + CEN
        bul = np.array(V.get("trail_bulge", (0.0, 0.0, 0.0)), dtype=float)
        for t in np.linspace(0.10, 0.93, 19):
            trail.append(xform(ROOT, lerp(a0, a1, t) + bul * math.sin(math.pi * t) + (0.0, -0.10, 0.05)))
    stamps = [[(xform(FR @ M[s_["on"]], a_) + sl, xform(FR @ M[s_["on"]], b_) + sl) for a_, b_ in s_["segs"]] for s_ in STAMPS]
    strokes = []
    for s_ in STROKES:
        pts_ = stroke_points(s_, C["bristle"])
        if "on" in s_:
            Q_ = xform(FR @ M[s_["on"]], pts_)
        else:                                     # carried by the hips, the shoulders and the head together, each by its weight
            Q_ = sum(w_ * xform(FR @ M[k_] @ RESTM[k_], pts_) for k_, w_ in s_["wts"].items())
        Q_ = Q_ + sl
        Q_[:, 2] = np.maximum(Q_[:, 2], 0.012)
        strokes.append(Q_)
    defs = None
    if ball:                               # the ball has thorns, eyes and tusks of its own
        defs, strokes = BALL_STROKES, []
        for s_ in BALL_STROKES:
            Q_ = xform(ROOT @ M["BALL"], np.array(s_["path"], dtype=float)) + sl
            strokes.append(Q_)
        if "head" in ball.get("show", ()):
            keep = [i for i, s_ in enumerate(STROKES) if s_.get("on") == "H"]
            defs = [s_ for s_ in defs if not s_.get("face")] + [STROKES[i] for i in keep]
            strokes = [q for q, s_ in zip(strokes, BALL_STROKES) if not s_.get("face")] + [xform(FR @ M["H"], np.array(STROKES[i]["path"], dtype=float)) + sl for i in keep]
        else:
            eyes = []
    return dict(defs=defs, view=view_deg, BN=BN, W=W, C=C, HB=HB, strokes=strokes, eyes=eyes, far=far, head_fwd=HB[:3, :3] @ FWD, trail=trail, reach=reach,
                M={k: FR @ v for k, v in M.items()}, stamps=stamps)


# ---------------------------------------------------------------- the strokes --
# (opt-in) A quill, a tusk, a scar is too small to ray-cast: as a solid it would be two or three pixels wide and change shape with every
# sub-pixel move of the body. So each is a LINE OF PIXELS along a curve in the body's own space (root, bend, tip), drawn on the finished
# picture and hidden, pixel by pixel, wherever the body stands in front of it.
#   FLICKER  its pixels are decided once per view, from the still, and then only move, whole, with its root; they are drawn anew only when
#            the curve has really turned (a point of it more than HOLD px from where the pattern has it). Which strokes a view shows is
#            decided from its still too (a fallen body is looked at afresh).
#   keys     root=(x, y) on the back (its height is found by dropping it on to the body at rest), length, lean (degrees from upright towards
#            the tail), splay (degrees towards its left), curve (how much further the tip leans), rise (degrees it stands up at bristle 1)
#            or on="H", path=[...] in that frame's own space. w=(a, b): two pixels wide up to a of its length, three up to b.
#            always=True: not bound by the still while the head is flung up (a tusk that comes into sight in the gore).
#            alive=True: not drawn on the fallen body. least: fewer pixels
#            than this in the still and the view does without it. skin=True: a mark on the hide.
#            cols from the root to the tip (stops: where each begins), edge: the dark line it draws round itself on what lies behind it.
STROKE_HOLD = 1.15
STROKE_LOST = set()
RESTM = {}


def stroke_points(s_, bristle):
    if "path" in s_:
        return np.array(s_["path"], dtype=float)
    if "pts3" in s_:
        return s_["pts3"]
    r = s_["root3"]
    lean = s_["lean"] - s_.get("rise", 20.0) * bristle

    def d_(a, sp):
        a, sp = math.radians(a), math.radians(sp)
        return np.array([math.sin(sp), math.sin(a) * math.cos(sp), math.cos(a) * math.cos(sp)])
    sp = s_.get("splay", 0.0) * (1.0 - 0.12 * bristle)
    m = r + d_(lean, sp) * s_["length"] * 0.5
    return np.array([r, m, m + d_(lean + s_.get("curve", 0.0), sp) * s_["length"] * 0.5])


def stroke_pattern(rel, s_):
    """rel: its points on the screen, relative to the root's pixel -> [(dx, dy, t, side)]; side 0 the line itself, 1 the shaded pixel beside it, -1 the lit one."""
    n = 48
    raw = []
    for i in range(n + 1):
        q = curve_at(rel, i / n)
        c = (int(math.floor(q[0])), int(math.floor(q[1])))
        if not raw or raw[-1][:2] != c:
            raw.append(c + (i / n,))
    line = []
    for i, c in enumerate(raw):                 # no corners: a pixel whose neighbours touch each other is left out
        if 0 < i < len(raw) - 1 and line:
            a, b = line[-1], raw[i + 1]
            if abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1 and (c[0] == a[0] or c[1] == a[1]) and (c[0] == b[0] or c[1] == b[1]):
                continue
        line.append(c)
    a, b = s_.get("w", (0.0, 0.0))
    d = rel[-1] - rel[0]
    steep = abs(d[1]) >= abs(d[0])
    out = {(x, y): (t, 0) for x, y, t in line}
    for x, y, t in line:
        for lim, sg in ((a, 1), (b, -1)):
            if t < lim:
                q = (x + sg, y) if steep else (x, y + sg)
                out.setdefault(q, (t, sg))
    return [(x, y, t, sg) for (x, y), (t, sg) in out.items()]


def seat(frames, view_deg):
    """The origin row that stands the lowest point of these frames on the ground row."""
    global AY
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    lo = min(float((pose(a, f, view_deg)["W"] @ UPV).min()) for a, f in frames)
    AY = BOT_ROW - 0.1 + S_PX * lo
    return AY


if STROKES:                  # stand every stroke on the body at rest, and tie it to the hips, the shoulders and the head by where it stands
    AY = -1e5
    for s_ in STROKES:
        s_.setdefault("root3", np.zeros(3))
        if "flank" in s_:
            s_["pts3"] = np.zeros((len(s_["flank"][1]), 3))
        s_.setdefault("wts", {"C": 1.0})
    for k_ in ("P", "C", "H", "J"):
        RESTM[k_] = np.eye(4)
    _P0 = pose("idle", 0, 0)
    for k_ in ("P", "C", "H", "J"):
        RESTM[k_] = np.linalg.inv(_P0["M"][k_])
    _bvh = BVHTree.FromPolygons(_P0["W"].tolist(), [t for t, g_ in zip(TRIS_LIST, TGROUP) if GROUPS[g_] in ("body", "head")], all_triangles=True)
    for s_ in STROKES:
        if "flank" in s_:                 # a scar on the side of the body: (+1 left or -1 right, [(y, z), ...] dropped on to it from that side)
            sd_, yz_ = s_["flank"]
            hits_ = [_bvh.ray_cast((3.0 * sd_, y_ + CEN[1], z_), (-sd_, 0.0, 0.0))[0] for y_, z_ in yz_]
            s_["pts3"] = np.array([tuple(h_) for h_ in hits_]) + (0.006 * sd_, 0.0, 0.0)
            s_["root"] = (0.0, sum(y_ for y_, _ in yz_) / len(yz_))
        if "root" not in s_:
            continue
        x_, y_ = s_["root"][0], s_["root"][1] + CEN[1]
        if "flank" in s_:
            hit_ = (tuple(s_["pts3"][0]),)
        elif s_.get("under"):
            hit_ = _bvh.ray_cast((x_, y_, 0.02), (0.0, 0.0, 1.0))
        else:
            hit_ = _bvh.ray_cast((x_, y_, 4.0), (0.0, 0.0, -1.0))
        if hit_[0] is None:
            raise SystemExit(f"{TAG} stroke {s_['name']} does not stand on the body")
        s_["root3"] = np.array(hit_[0]) - (0.0, 0.0, s_.get("sink", 0.03) * (-1 if s_.get("under") else 1))
        yh_, ys_ = HIPP[1] + CEN[1], SHOP[1] + CEN[1]
        hx_ = ys_ + HEAD_AT[1]
        if y_ >= ys_:
            wc_ = ease((yh_ - y_) / (yh_ - ys_))
            s_["wts"] = {"P": 1.0 - wc_, "C": wc_}
        else:
            wh_ = min(max((ys_ - 0.05 - y_) / (ys_ - 0.05 - hx_), 0.0), 1.0)
            s_["wts"] = {"C": 1.0 - wh_, "H": wh_}
for _d in FALL_SIDE:         # centre each fallen body in its cell, on the ground row
    AY = -1e5
    _W = pose("death", FRAMES - 1, _d)["W"]
    _still = float((pose("idle", 0, _d)["W"] @ UPV).min())
    SLIDE[_d] = (-float(_W[:, 0].min() + _W[:, 0].max()) / 2, (_still - float((_W @ UPV).min())) / math.sin(ELEV))
print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit")


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())


def cast(W, BN=None):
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
    if BN is not None:                     # (opt-in) the ropes take the light of the body they are wound on as well as their own
        vn = vn + BN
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


LINE_GAP = 0.055
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to become line; 9 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


_GV = V.get("gaps", {})
for _l in LEGS:
    _gap(f"{_l}_u", f"{_l}_l", 0.045)
    _gap(f"{_l}_l", f"{_l}_p", 9.0)
    _gap("body", f"{_l}_u", _GV.get("leg_body", 0.05))
    _gap("body", f"{_l}_l", _GV.get("leg_body", 0.05))
_gap("body", "head", _GV.get("head_body", 0.045))
_gap("body", "jaw", _GV.get("head_body", 0.045))
_gap("head", "ear", 9.0)
_gap("body", "ear", 0.012)
_gap("body", "tail", 0.05)
_gap("head", "jaw", 0.016, both=False)       # the far side is the face: the line is the mouth
_gap("jaw", "head", 9.0, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
FAR_DROP = int(V.get("far_drop", 1))          # tones taken off the legs on the far side
CAST_ON = "--no-cast" not in ARGV
EYES_BY_STILL = bool(V.get("eyes_by_still"))  # opt-in: WHICH eyes a view shows is decided once, from its still, not frame by frame
EYE_SET = {}                                  # view -> the eyes (0 its left, 1 its right) that view's still shows


def stamp_pattern(segs):
    """The pixels a stamp's segments cross in this pose, relative to the pixel of its first point."""
    ax_, ay_ = (int(math.floor(v_)) for v_ in project(segs[0][0]))
    pat = set()
    for a_, b_ in segs:
        (x0_, y0_), (x1_, y1_) = project(a_), project(b_)
        n_ = int(max(abs(x1_ - x0_), abs(y1_ - y0_)) * 4) + 1
        for i_ in range(n_ + 1):
            t_ = i_ / n_
            pat.add((int(math.floor(x0_ + (x1_ - x0_) * t_)) - ax_, int(math.floor(y0_ + (y1_ - y0_) * t_)) - ay_))
    return sorted(pat)


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state, soft reference)."""
    C = P["C"]
    prev = state
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        # a pixel keeps the region it showed while that region still holds most of the vote
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    # no orphan pixels, no pinholes
    for _ in range(2):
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
    g = B["grp"]
    for leg in P["far"]:               # the legs on the far side of the body stand in its shadow
        fm = (g >= _gi(leg + "_u")) & (g <= _gi(leg + "_p")) & (reg != RI["claw"])
        tone = np.where(fm, np.maximum(tone - FAR_DROP, 0), tone)
    # tone islands of one pixel join their neighbours
    for _ in range(2):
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
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rimt = REG_RIM[r]
    rim = solid & (rimt > tone) & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], rimt[rim]]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    line &= (reg != RI["teeth"]) & (reg != RI["claw"]) & (reg != RI["nose"])     # too small to give up pixels
    img[line] = C_OUT

    # ---- (opt-in) the strokes: far ones first, each with a dark line round it on what lies behind it
    pats, seen_now = {}, set()
    if P["strokes"]:
        fallen = float(C["fall"]) > 0
        own_ = P.get("defs") is not None              # (the ball: nothing of it is decided by the still)
        SDEF = P["defs"] if own_ else STROKES
        allow = STROKE_SEEN.get(P["view"]) if not own_ else None
        lying = STROKE_DEAD.get(P["view"]) if float(C["fall"]) > 0.9 else None
        body_dep = B["dep"]
        for k_st in sorted(range(len(SDEF)), key=lambda q: (float(curve_at(P["strokes"][q], 0.6) @ VIEW) + SDEF[q].get("near", 0.0), q)):
            s_, Q_ = SDEF[k_st], P["strokes"][k_st]
            if P["view"] in s_.get("hide", ()) or (s_.get("alive") and float(C["fall"]) > 0.5):
                continue
            scr_ = project(Q_)
            at0 = STROKE_AT.get((P["view"], k_st)) if not own_ else None
            if at0 is None:
                ax_, ay_ = int(math.floor(scr_[0][0])), int(math.floor(scr_[0][1]))
            else:                                    # whole pixels from where the still has it: strokes that move together step together
                ax_, ay_ = (int(math.floor(at0[q_])) + int(math.floor(scr_[0][q_] - at0[q_] + 0.5)) for q_ in (0, 1))
            rel = scr_ - np.array([ax_, ay_])
            pat = None
            for ref_ in (() if own_ else (STROKE_REST.get((P["view"], k_st)), prev["pats"].get(k_st) if prev is not None else None)):
                if ref_ is not None and float(np.abs((rel - rel[0]) - (ref_[0] - ref_[0][0])).max()) <= STROKE_HOLD:
                    pat = ref_
                    break
            if pat is None:
                pat = (rel, stroke_pattern(rel, s_))
            tol = s_.get("tol", 0.06)
            px, sunk = [], False
            for dx_, dy_, t_, sd_ in pat[1]:
                x_, y_ = ax_ + dx_, ay_ + dy_
                dq = 6.0 - float(curve_at(Q_, t_) @ VIEW)
                if not (0 <= x_ < CELL and 0 <= y_ < CELL):
                    STROKE_LOST.add((s_["name"], P["view"]))
                    continue
                if body_dep[y_, x_] < dq - tol and cov[y_, x_] > 0.3:
                    continue                         # the body stands in front of it here
                if not (3 <= x_ < CELL - 3 and 3 <= y_ < BOT_ROW):
                    sunk = True
                    if fallen and y_ >= BOT_ROW:
                        continue
                    STROKE_LOST.add((s_["name"], P["view"]))
                    continue
                if s_.get("skin") and not solid[y_, x_]:
                    continue                         # a scar is on the hide, never beside it
                px.append((x_, y_, t_, sd_, dq))
            if lying is not None and k_st not in lying:
                continue
            if fallen and sunk:
                continue                             # a fallen body lies on this one: it is not cut off at the ground, it is not seen
            thrown = bool(s_.get("always")) and float(C["h_ypr"][1]) < -15.0      # the head is flung up: its tusks come into sight
            need = s_.get("least", 3)
            if len(px) >= need and (not s_.get("skin") or len(px) >= 0.6 * len(pat[1])):
                seen_now.add(k_st)
            elif px and lying is not None:
                pass
            elif allow is None or fallen or thrown:
                continue
            if allow is not None and not fallen and k_st not in allow and not thrown:
                continue
            pats[k_st] = pat
            own = {(q[0], q[1]) for q in px}
            if s_["ce"] >= 0:
                for x_, y_, t_, sd_, dq in px:
                    for dy, dx in N4:
                        xn, yn = x_ + dx, y_ + dy
                        if (xn, yn) not in own and solid[yn, xn] and body_dep[yn, xn] > dq - 0.02:
                            img[yn, xn] = s_["ce"]
            nst = len(s_["ci"])
            for x_, y_, t_, sd_, dq in px:
                k_ = sum(1 for lim in s_["stops"] if t_ >= lim)
                k_ = min(max(k_ - (1 if sd_ > 0 else 0) + (1 if sd_ < 0 else 0), 0), nst - 1)
                col_ = s_["ci"][k_]
                if not s_.get("skin") and any(solid[y_ + dy, x_ + dx] and (x_ + dx, y_ + dy) not in own and cov[y_ + dy, x_ + dx] > 0.5
                                              and body_dep[y_ + dy, x_ + dx] < dq - 0.10 for dy, dx in N4):
                    col_ = C_OUT                     # where the body crosses in front of it there is a line between them
                solid[y_, x_] = True
                img[y_, x_] = col_

    # ---- the eyes: one pixel each (and a dimmer one outside it), where the head shows them
    shown = []
    if not C["blink"]:
        got = []
        fixed = EYE_SET.get(P["view"]) if EYES_BY_STILL else None
        for k_eye, (pt, nrm) in enumerate(P["eyes"]):
            if fixed is not None:
                if k_eye not in fixed:
                    continue
            elif float(nrm @ VIEW) < 0.12:
                continue
            x_, y_ = project(pt)
            ix, iy = int(math.floor(x_)), int(math.floor(y_))
            if not (3 < ix < CELL - 4 and 3 < iy < CELL - 4) or not solid[iy, ix]:
                continue
            if "--dbg-eye" in ARGV:
                print(f"[eye] view {P['view']} px ({ix},{iy}) depth {6.0 - pt @ VIEW:.3f} against {B['dep'][iy, ix]:.3f}, group {GROUPS[g[iy, ix]]}, "
                      f"region {REGIONS[max(reg[iy, ix], 0)][0]}")
            if (6.0 - pt @ VIEW) > B["dep"][iy, ix] + 0.10 or g[iy, ix] != _gi("head"):
                continue
            got.append((ix, iy, 1 if nrm[0] > 0 else -1))
            shown.append(k_eye)
        if len(got) == 2 and abs(got[0][1] - got[1][1]) <= 1:       # a rigid pair on one row
            iy = min(got[0][1], got[1][1]) if abs(P["head_fwd"][0]) < 0.3 else got[0][1]
            got = [(q[0], iy, q[2]) for q in got]
            if abs(got[0][0] - got[1][0]) < 2:
                got = got[:1]
        for ix, iy, sx in got:
            img[iy, ix] = C_EYE
            if C_EYE2 >= 0 and solid[iy, ix + sx] and g[iy, ix + sx] == _gi("head") and all((ix + sx, iy) != (q[0], q[1]) for q in got):
                img[iy, ix + sx] = C_EYE2
        if V.get("eye_ring"):              # (opt-in) an eye that burns in a dark hollow: the head's pixels round it are black
            lit_ = {(ix, iy) for ix, iy, _ in got} | {(ix + sx, iy) for ix, iy, sx in got if img[iy, ix + sx] == C_EYE2}
            for x_, y_ in lit_:
                for dy, dx in N4:
                    if (x_ + dx, y_ + dy) not in lit_ and solid[y_ + dy, x_ + dx] and g[y_ + dy, x_ + dx] == _gi("head"):
                        img[y_ + dy, x_ + dx] = C_OUT

    # ---- (opt-in) stamps: each is one rigid group of pixels, its shape decided once per view from the still; it is part of the
    # figure (the outline goes round it) and is left out only where the body stands clearly in front of its first point
    for k_st, segs in enumerate(P["stamps"]):
        if P["view"] in STAMPS[k_st].get("hide", ()):
            continue
        ax_, ay_ = (int(math.floor(v_)) for v_ in project(segs[0][0]))
        if not (3 <= ax_ < CELL - 3 and 3 <= ay_ < CELL - 3):
            continue
        if cov[ay_, ax_] > 0 and (6.0 - segs[0][0] @ VIEW) > B["dep"][ay_, ax_] + STAMPS[k_st].get("tol", 0.10):
            continue
        pat = STAMP_PAT.get((P["view"], k_st)) or stamp_pattern(segs)
        if STAMP_CLAMP:      # like the body's own points, a stamp is never drawn below the ground: it is held up, whole
            ay_ -= max(0, ay_ + max(d_[1] for d_ in pat) - (BOT_ROW - 1))
        for dx_, dy_ in pat:
            x_, y_ = ax_ + dx_, ay_ + dy_
            if 3 <= x_ < CELL - 3 and 3 <= y_ < CELL - 3:
                solid[y_, x_] = True
                img[y_, x_] = C_STAMP[k_st]
    # ---- the swipe's smear behind the figure; the outline over everything
    ringm = ~solid & grow(solid)
    sm = np.zeros(solid.shape, dtype=np.int8)
    if P["trail"]:
        pts = project(np.array(P["trail"]))
        n_ = len(pts)
        for i_ in range(n_ - 1):
            for u_ in np.linspace(0, 1, 6):
                x_, y_ = pts[i_] * (1 - u_) + pts[i_ + 1] * u_
                age = (i_ + u_) / (n_ - 1)             # 0 old ... 1 at the paw
                for w_ in range(2 if age > 0.55 else 1):
                    xi, yi = int(math.floor(x_)), int(math.floor(y_)) - w_
                    if 3 <= xi < CELL - 3 and 3 <= yi < BOT_ROW:
                        sm[yi, xi] = max(sm[yi, xi], 3 if age > 0.72 else 2 if age > 0.38 else 1)
        sm[solid | ringm] = 0
        if int((sm > 0).sum()) < 7:
            sm[:] = 0                      # a stub of a smear is only dirt
    for k_ in (1, 2, 3):
        img[sm == k_] = C_TRAIL[k_ - 1]
    img[ringm] = C_OUT
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], sm[..., None] / 3.0], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, eyes=shown, pats=pats, strokes=seen_now, ball=P.get("defs") is not None), ref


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


def seat_px(frames, view_deg):
    """seat(), then checked in pixels: the drawn outline of the lowest of these frames ends exactly on the ground row."""
    global AY, STAMP_CLAMP
    seat(frames, view_deg)
    STAMP_CLAMP = False
    for _ in range(3):
        low = 0
        for a, f in frames:
            P = pose(a, f, view_deg)
            low = max(low, int(np.nonzero((shade(cast(P["W"], P["BN"]), P, None)[0] >= 0).any(1))[0].max()))
        if low == BOT_ROW:
            break
        AY += BOT_ROW - low
    STAMP_CLAMP = True
    return AY


# -------------------------------------------------------------------- render --
cells, refs, low_row, hip_x, mid_x, raw_diff, planted = {}, {}, {}, {}, {}, {}, {}
AY_VIEW, AY_WALK = {}, {}
for dname, deg in DIRS:
    # Every view stands on the same ground row: the nearest paws sit at different depths from view to view,
    # so the origin row is re-seated per view. The idle, the attack and the death are seated like the still;
    # the walk once for its whole cycle (its lowest paw of all eight frames on the ground row).
    AY_VIEW[dname] = seat_px([("idle", 0)], deg)
    if STROKES:                   # (opt-in) the still decides each stroke's pixels and which strokes this view shows
        STROKE_SEEN.pop(deg, None)
        _P0 = pose("idle", 0, deg)
        _st0 = shade(cast(_P0["W"], _P0["BN"]), _P0, None)[1]
        for _k, _v in _st0["pats"].items():
            STROKE_REST[(deg, _k)] = _v
        STROKE_SEEN[deg] = set(_st0["strokes"])
        for _k, _q in enumerate(_P0["strokes"]):
            STROKE_AT[(deg, _k)] = project(_q[0])
        STROKE_DEAD.pop(deg, None)
        if not QUICK and "death" in ANIMS:
            _P1 = pose("death", FRAMES - 1, deg)
            STROKE_DEAD[deg] = set(shade(cast(_P1["W"], _P1["BN"]), _P1, None)[1]["strokes"])
    if EYES_BY_STILL or STAMPS:   # (opt-in) the still decides, for every frame of every clip of this view: which eyes show, each stamp's shape
        EYE_SET.pop(deg, None)
        _P0 = pose("idle", 0, deg)
        if EYES_BY_STILL:
            EYE_SET[deg] = set(shade(cast(_P0["W"], _P0["BN"]), _P0, None)[1]["eyes"])
        for _k, _segs in enumerate(_P0["stamps"]):
            STAMP_PAT[(deg, _k)] = stamp_pattern(_segs)
    if not QUICK and "walk" in ANIMS:
        AY_WALK[dname] = seat_px([("walk", f) for f in range(FRAMES)], deg)
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        for _try in range(3):
            AY = AY_WALK[dname] if anim == "walk" else AY_VIEW[dname]
            bufs = {}
            for f in fs:
                P = pose(anim, f, deg)
                bufs[f] = (cast(P["W"], P["BN"]), P)
                hip_x[(dname, anim, f)] = float(project(xform(P["M"]["P"], (0.0, 0.0, 0.0)))[0])
                mid_x[(dname, anim, f)] = float(project((xform(P["M"]["P"], (0.0, 0.0, 0.0)) + xform(P["M"]["C"], (0.0, 0.0, 0.0))) / 2)[0])
                planted[(dname, anim, f)] = sum(1 for l in LEGS if P["C"]["paws"][l][2] < 1e-6 and not P["C"]["free"])
            state = None
            for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
                for f in fs:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                    cells[(dname, anim, f)] = img
                    refs[(dname, anim, f)] = ref
            # the walk as it is really drawn (edge pixels hold from frame to frame): its lowest row of the cycle is the ground row
            lows = [int(np.nonzero((cells[(dname, anim, f)] >= 0).any(1))[0].max()) for f in fs]
            low = max(lows)
            if anim != "walk":
                break
            if low != BOT_ROW:
                AY_WALK[dname] += BOT_ROW - low
            elif deg in (90, 270) and _try < 2 and sum(1 for l in lows if l == BOT_ROW) * 2 < len(lows):
                AY_WALK[dname] += 1        # side on, the planted paws belong on the ground row in most frames, not one toe in one frame
            else:
                break
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0
# The attack and the death begin, and the attack ends, on the still: those frames ARE the idle's first frame,
# pixel for pixel (the same pose shaded after a different frame can differ by an edge pixel).
if not QUICK:
    for dname, _ in DIRS:
        for anim, f in (("attack", 0), ("attack", FRAMES - 1), ("death", 0)):
            if (dname, anim, f) in cells:
                raw_diff[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
                cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
                refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
        if (dname, "death", FRAMES - 2) in cells:          # settled: the last two frames of the death are one picture
            cells[(dname, "death", FRAMES - 1)] = cells[(dname, "death", FRAMES - 2)].copy()
            refs[(dname, "death", FRAMES - 1)] = refs[(dname, "death", FRAMES - 2)]


EXTRA_ANIMS = [] if QUICK else [a for a in EXTRA if not arg("--anims") or a in arg("--anims").split(",")]
for a_ in EXTRA_ANIMS:       # (opt-in) the entrance clips: seated like the still; the first `loop` frames are shaded as a loop; a None frame IS the still
    e_ = EXTRA[a_]
    n_ = len(e_["frames"])
    for dname, deg in DIRS:
        if dname not in e_["dirs"]:
            continue
        AY = AY_VIEW[dname]
        bufs = {f: (lambda P_: (cast(P_["W"], P_["BN"]), P_))(pose(a_, f, deg)) for f in range(n_) if e_["frames"][f] is not None}
        state = None
        for f in list(range(e_.get("loop", 0))) + list(range(n_)):
            if e_["frames"][f] is None:
                cells[(dname, a_, f)] = cells[(dname, "idle", 0)].copy()
            else:
                if bufs[f][1]["defs"] is not None or (state is not None and state["ball"]):
                    state = None                        # a turning ball is another picture every frame: nothing of the last one is held over
                cells[(dname, a_, f)], state, _ = shade(bufs[f][0], bufs[f][1], state)


def box(im):
    ys, xs = np.nonzero(im >= 0)
    return int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())


# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"{TAG} colours used: {len(used)} (limit 32): {' '.join(used)}")
if not PARTIAL:      # the roster's master palette = the union of every still's colours
    master = set()
    n_st = 0
    for fn_ in sorted(os.listdir(PIX)):
        if fn_.endswith(".png") and not any(fn_.endswith(s_) for s_ in ("_idle.png", "_walk.png", "_attack.png", "_death.png")):
            im_ = load_rgba(os.path.join(PIX, fn_))
            if im_.shape[:2] == (CELL, CELL):
                n_st += 1
                master |= {"%02x%02x%02x" % tuple(c_) for c_ in np.unique(im_[im_[..., 3] > 0][:, :3], axis=0).tolist()}
    out_ = [c_ for c_ in used if c_ not in master]
    print(f"{TAG} roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"{TAG} alpha values in the cells: {alphas}")
CURRENT = V.get("current", {})
for d_, _ in DIRS:
    y0, y1, x0, x1 = box(cells[(d_, "idle", 0)])
    cu_ = CURRENT.get(d_)
    print(f"{TAG} {d_:>2} still: rows {y0}..{y1} = {y1 - y0 + 1} px, cols {x0}..{x1} = {x1 - x0 + 1} px (middle {0.5 * (x0 + x1 + 1):.1f})"
          + (f"; the current sprite: rows {cu_[0][0]}..{cu_[0][1]} = {cu_[0][1] - cu_[0][0] + 1}, cols {cu_[1][0]}..{cu_[1][1]} = {cu_[1][1] - cu_[1][0] + 1}" if cu_ else ""))
if not QUICK:
    for dname, _ in DIRS:
        for anim in ANIMS:
            if (dname, anim, 0) not in cells:
                continue
            bx_ = [box(cells[(dname, anim, f)]) for f in range(FRAMES)]
            mg = (min(b_[2] for b_ in bx_), min(CELL - 1 - b_[3] for b_ in bx_), min(b_[0] for b_ in bx_))
            bad = " <-- MARGIN" if min(mg) < 3 or max(b_[1] for b_ in bx_) > BOT_ROW else ""
            print(f"{TAG} {dname:>2} {anim:6s} margins L {mg[0]} R {mg[1]} T {mg[2]}; lowest row per frame {' '.join(str(b_[1]) for b_ in bx_)}"
                  + (f"; paws on the ground per frame {' '.join(str(planted[(dname, anim, f)]) for f in range(FRAMES))}" if anim == "walk" else "")
                  + (f"; hips x - 40: {' '.join(f'{hip_x[(dname, anim, f)] - AX:+.1f}' for f in range(FRAMES))}" if anim == "attack" else "") + bad)
    for dname, _ in DIRS:
        bits = [f"{a} {f}: {n}" for (d, a, f), n in raw_diff.items() if d == dname]
        print(f"{TAG} {dname:>2} pop: pixels the clip's own frame differed from the still before it was made the still itself -- " + ", ".join(bits))
for a_ in EXTRA_ANIMS:
    for dname, _ in DIRS:
        if (dname, a_, 0) in cells:
            bx_ = [box(cells[(dname, a_, f)]) for f in range(len(EXTRA[a_]["frames"]))]
            mg = (min(b_[2] for b_ in bx_), min(CELL - 1 - b_[3] for b_ in bx_), min(b_[0] for b_ in bx_))
            print(f"{TAG} {dname:>2} {a_} margins L {mg[0]} R {mg[1]} T {mg[2]}; lowest row per frame {' '.join(str(b_[1]) for b_ in bx_)}"
                  + (" <-- MARGIN" if min(mg) < 3 or max(b_[1] for b_ in bx_) > BOT_ROW else ""))
if STROKE_LOST:
    print(f"{TAG} strokes cut by the margin or the ground: {sorted(STROKE_LOST)}")
if STROKES:
    print(f"{TAG} strokes shown per view: " + ", ".join(f"{d} {len(STROKE_SEEN.get(g_, ()))}/{len(STROKES)}" for d, g_ in DIRS))
if REACH_WARN:
    print(f"{TAG} paws pulled in: {REACH_WARN}")


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under them (and under all eight neighbours) did not move."""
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
    for anim in ("idle", "walk"):
        if anim in ANIMS:
            print(f"[loop] {anim}: pixels changed 7->0 against the mean step: " + "  ".join(
                f"{d} {int((cells[(d, anim, 7)] != cells[(d, anim, 0)]).sum())}/{np.mean([int((cells[(d, anim, f)] != cells[(d, anim, f + 1)]).sum()) for f in range(7)]):.0f}"
                for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"),
                  np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: frames 0-3 and 4-7, enlarged, on dark (the ground row and the centre line marked)
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            bgm = (c[:, int(AX), :3] == np.array(hex_rgb(BG_DARK), np.uint8)).all(-1) & (np.arange(CELL) % 4 == 0)
            c[bgm, int(AX), :3] = (70, 70, 80)
            fr.append(c[2:CELL - 2, 0:CELL])
        for half, sl in (("a", fr[:4]), ("b", fr[4:])):
            save_rgba(os.path.join(VIEWS, f"{a}_{dname}_{half}.png"), np.concatenate([big(c, 4) for c in sl], 1))

for a_ in EXTRA_ANIMS:
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    for dname, _ in DIRS:
        if (dname, a_, 0) in cells:
            n_ = len(EXTRA[a_]["frames"])
            strip = np.concatenate([to_rgba(cells[(dname, a_, f)]) for f in range(n_)], 1)
            save_rgba(os.path.join(OUT, "enter", f"{UNIT}_{dname}_{a_}.png"), strip)
            sh_ = flat(strip, BG_DARK)
            sh_[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            save_rgba(os.path.join(OUT, f"enter_{dname}_{a_}_3x.png"), big(sh_, 3))

have = lambda d: (d, "idle", 0) in cells
COMPASS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
ORDER = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]


def ground(b_, bg, gl):
    """One dotted ground line on a band of cells."""
    free_ = (b_[..., :3] == np.array(hex_rgb(bg), np.uint8)).all(-1)
    b_[gl, free_[gl], :3] = (90, 90, 100) if bg == BG_DARK else (140, 118, 82)
    return b_


if all(have(d) for d in COMPASS):
    # eight.png: every still, s se e ne n nw w sw, on dark and on sand, one ground line each
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[1:CELL - 2, 2:CELL - 2] for d in ORDER], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 1), 4))
    save_rgba(os.path.join(OUT, "eight.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "eight_1x.png"), np.concatenate(
        [np.concatenate([flat(to_rgba(cells[(d, "idle", 0)]), bg)[1:CELL - 2, 2:CELL - 2] for d in ORDER], 1) for bg in (BG_DARK, BG_SAND)], 0))
    for a in done_anims:   # one clip, every view (a row each: s se e ne n nw w sw), 2x on dark; and at the game's size on sand
        rows_ = [np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1) for d in ORDER]
        sh_ = flat(np.concatenate(rows_, 0), BG_DARK)
        for i_ in range(len(ORDER)):
            sh_[i_ * CELL + BOT_ROW + 1, ::2, :3] = (90, 90, 100)
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(sh_, 2))
        save_rgba(os.path.join(VIEWS, f"sheet_{a}_1x.png"), flat(np.concatenate(rows_, 0), BG_SAND))
if have("se") and have("ne"):
    # compare.png: the sprite the game has now, then the new one, for se and ne; on dark and on sand
    # (a unit that has no pixel sprite in the game yet -- the boar -- leaves the "current" side empty)
    cur = [load_rgba(p_) if os.path.exists(p_) else np.zeros((CELL, CELL, 4), np.uint8)
           for p_ in (os.path.join(PIX, f"{UNIT}_{d}.png") for d in ("se", "ne"))]
    new = [to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")]
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(c, bg)[8:CELL - 2, 2:CELL - 2] for c in (cur[0], new[0], cur[1], new[1])], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 8), 4))
    save_rgba(os.path.join(OUT, "compare.png"), np.concatenate(bands, 0))
    save_rgba(os.path.join(VIEWS, "compare_1x.png"), np.concatenate(
        [np.concatenate([flat(c, bg)[8:CELL - 2, 2:CELL - 2] for c in (cur[0], new[0], cur[1], new[1])], 1) for bg in (BG_DARK, BG_SAND)], 0))
if "death" in done_anims and all(have(d) for d in COMPASS):
    bands = []
    for bg in (BG_DARK, BG_SAND):
        b_ = np.concatenate([flat(to_rgba(cells[(d, "death", FRAMES - 1)]), bg)[24:CELL - 2, :] for d in ORDER], 1)
        bands.append(big(ground(b_, bg, BOT_ROW + 1 - 24), 3))
    save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate(bands, 0))

if not PARTIAL and "--no-gif" not in ARGV:
    gif_ = os.path.join(HERE, "gif.cjs")
    try:
        res = subprocess.run(["node", gif_, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=180)
        print(f"{TAG} all.gif:", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(f"{TAG} all.gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
