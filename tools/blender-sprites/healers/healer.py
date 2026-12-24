"""The healers -- the Cleric (unit id `healer`) and the Priest (`priest`): two Blender-built,
Blender-animated units drawn as hard pixel art in the language of the game's pixel roster
(public/sprites/pixel). ONE shared body, two variant tables (variants/healer.py, variants/priest.py),
as the game's own hand-drawn art draws both with one function in different colours.

Same pipeline as ../druid/druid.py (this is an adapted copy of it; see ../necromancer/STYLE-NOTES.md and
../mages/FAMILY-NOTES.md): the squat robed caster build of the mage family.

  blender -b --factory-startup -P tools/blender-sprites/healers/healer.py -- --unit healer
  blender -b --factory-startup -P tools/blender-sprites/healers/healer.py -- --unit priest

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender, ray-cast
through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region / normal / depth
buffers, and the picture is then DECIDED per pixel -- which material, which of its tones, outline,
overlap line, rim -- straight in palette colours.

The Cleric: a stout, bearded village priest. Gold-ochre robe under a pale scapular (a panel down the
front and the back, a small cross on each), a rope belt, a flat pale cap with a wide brim like a halo,
brown hair and a full brown beard, and a tall crozier in the RIGHT hand that ends in a golden crook.

The Priest: slimmer and more ascetic. White-ivory robe with a pale hood and shoulder cape, a cool white
stole down the front with a small red-and-gold cross, a thin gold halo floating over the hood, a dark
wooden crozier that ends in a ring.

Both hang back and heal: the free LEFT hand lifts in a blessing while the crozier's head glows; a small
warm burst of light at the crozier's head on attack frame 3. No projectile is drawn (the game draws it).

The walking blessing (walk_attack: the game draws it in place of the attack while he casts ON THE MOVE, at the same
frame index, and may swap the two at any frame): the attack from the belt up, frame for frame, over the walk's
feet and hem. The upper body is the attack's own picture, lowered by the walk's bob in whole pixels; only the
skirt, the boots under it and the foot of the planted crozier are new. See THE WALKING BLESSING below.

True hands, true perspective: one body in every view, only the camera turns. The crozier's head curls
in the plane he faces, so from the side it is seen edge-on.

Small marks (the scapular, the crosses, the bands on the shaft) are painted in the model's REST space
(decals(), below) and looked up per ray, so they sit still on the cloth however it moves.

Output (./out/<unit>, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row
72 (anchor (40, 72)), no ground shadow; <unit>_<dir>.png, <unit>_<dir>_{idle,walk,attack,death,walk_attack}.png
(8 frames), <unit>_corpse_<dir>.png; all eight dirs rendered for real (nothing is mirrored). Plus
compare.png, ns_views.png, lineup.png, eight.png (the eight stills in compass order), corpses.png,
walk_attack_compare.png (the attack over the walking blessing, 3x), preview.gif, all.gif and sheets in
out/<unit>/_views.

Options (after `--`):
  --unit healer|priest   which variant (default healer)
  --dirs se,ne     only these directions        --anims idle,walk
  --quick          stills only                  --ss 4   rays per pixel, each way
  --no-gif         skip the gifs                --blend  also save out/<unit>/<unit>.blend
  --no-cast        no cast shadows on cloth     --out <dir>   --elev 30   --scale <px/unit>
  --tweak "270:gy=-0.3/225:fall=0.7,-0.7"   try-out: override VIEW_TWEAK / FALL_D entries of a view
(--dirs, --anims and --quick skip the roster-palette report and the gifs; --anims must include idle.)

Model axes: X = side (+X is his LEFT), -Y = front, Z = up; the crozier is in the RIGHT hand (-X); its
head curls outward (to -X). The LEFT hand is the free one: it blesses.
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
UNIT = arg("--unit", "healer")          # the game's id: `healer` (shown as "Cleric") or `priest`


def load_variant(name):
    """A variant file is plain Python that defines VARIANT (a dict): everything that tells the two apart."""
    path = os.path.join(HERE, "variants", name + ".py")
    if not os.path.exists(path):
        raise SystemExit(f"[healers] unknown --unit {name!r}: no {path}")
    ns = {"math": math, "__name__": "variant_" + name}
    with open(path, encoding="utf-8") as fh:
        exec(compile(fh.read(), path, "exec"), ns)
    if not isinstance(ns.get("VARIANT"), dict):
        raise SystemExit(f"[healers] {path} must define VARIANT = dict(...)")
    return ns["VARIANT"]


V = load_variant(UNIT)
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", UNIT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
BOT_ROW = 72              # the feet (outline row)
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))  # measured off the roster (halo, hat brims): 20-30 deg
# All eight directions are rendered for real: a mirror image would put the staff in his LEFT hand.
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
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
OUTLINE = V["outline"]       # the roster's rule: the darkest shade of the unit's own hue
RAMPS = V["ramps"]           # shadow, base, light, rim / glow
FX = V["fx"]                 # halo, halo2, ray, hot, core, white
NEW_COLOURS = set(V.get("new_colours", ()))
PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


C_OUT = ci(OUTLINE)
C_DEEP = ci(arg("--deep-col", V["deep"]))    # the robe's fourth, deepest tone
T_DEEP = float(arg("--deep", V.get("t_deep", -0.38)))
ROBE_T0 = float(arg("--t0", V.get("t0", 0.12)))
ROBE_T1 = float(arg("--t1", V.get("t1", 0.86)))
C_FX = {k: ci(v) for k, v in FX.items()}

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel,
# t0, t1 = tone thresholds on N.L, rim?)   (9, 9) = always the shadow tone, (-9, 9) = always the base, (-9, -9) = always the light
REGIONS = [
    ("robe", "robe", 1.0, ROBE_T0, ROBE_T1, True),
    ("sleeve", "robe", 1.0, ROBE_T0, ROBE_T1, True),
    ("seam", "robe", 1.5, 9.0, 9.0, False),
    ("panel", "panel", 1.0, V.get("panel_t0", 0.05), V.get("panel_t1", 0.80), True),
    ("trim", "trim", 1.2, -0.10, 0.70, False),
    ("cross", "cross", 1.3, -9.0, 9.0, False),
    ("cross2", "cross", 1.3, -9.0, -9.0, False),
    ("hood", "hood", 1.0, 0.05, 0.64, True),
    ("lip", "hood", 1.2, -0.30, 0.50, False),
    ("inside", "inside", 0.8, 0, 9, False),
    ("cape", "hood", 1.15, 0.10, 0.70, False),
    ("cap", "cap", 1.3, 0.05, 9.0, False),
    ("caphi", "cap", 1.3, -9.0, -9.0, False),
    ("hair", "hair", 1.25, -0.18, 0.62, False),
    ("skin", "skin", 1.3, -0.30, 0.45, False),
    ("wood", "wood", 1.4, 0.00, 0.60, False),
    ("gold", "gold", 1.6, -0.05, 0.55, False),
    ("gleam", "gleam", 3.0, -9.0, 9.0, False),
    ("halo", "halo", 2.6, -0.20, 0.55, False),
    ("rope", "rope", 1.3, -0.10, 0.60, False),
    ("boot", "boot", 1.0, 0.05, 0.70, False),
]
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS])
REG_T1 = np.array([r[4] for r in REGIONS])
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([r[1] in ("inside",) for r in REGIONS])
DEEP_OK = np.array([r[0] in ("robe", "sleeve") for r in REGIONS])     # only the robe's own cloth has the fourth tone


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


def box(x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return V, F


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]



# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest, F tris, rf, rb (region per tri: front / back face), group, smooth, caster, m, attr)
GROUPS = ["", "skirt", "torso", "mantle", "hood", "head", "beard", "cap", "halo", "arm_r", "arm_l", "hand_r", "hand_l", "staff",
          "crook", "foot_l", "foot_r"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=True, center=None, m=None, attr=None):
    V = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    # outward winding: away from `center` (a point, a function of the face centre, or None = the part's centroid)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fc = V[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = V.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front]) if isinstance(front, str) else np.asarray(front)
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=V, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name,
             attr=np.zeros(len(V)) if attr is None else np.asarray(attr, dtype=float))
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


def path_center(*paths):
    """Outward = away from the nearest point of these centre lines (for bent tubes)."""
    pts = np.array([q[:3] for path in paths for q in path], dtype=float)
    return lambda p: pts[np.argmin(((pts - np.asarray(p)) ** 2).sum(1))]


def torus(R, r, c, nu=32, nv=8, flat=1.0):
    """A ring lying level about c: (verts, faces), and the angle (0..1) of every vertex."""
    verts, faces, ang = [], [], []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv):
            b = 2 * math.pi * j / nv
            rr = R + r * flat * math.cos(b)
            verts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + r * math.sin(b)))
            ang.append(i / nu)
            faces.append((i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv))
    return (verts, faces), ang


# --- proportions: the mage family's build -- a short wide robe, no neck, no visible legs, a big head.
# The variant's `build` makes it stout (the Cleric) or slim (the Priest); nothing else differs in the body.
B_ = V["build"]
WIDE, DZ, BELLY = B_["wide"], B_.get("tall", 0.0), B_.get("belly", 0.0)
Z_WAIST = 0.40 + DZ
NECK = np.array([0.0, -0.010, 0.645 + DZ])
SHO = np.array([0.228 * B_.get("shoulder", WIDE), 0.0, 0.600 + DZ])    # left shoulder (+X); the right one is mirrored
ARM_L0 = 0.205
HUNCH = float(arg("--hunch", B_.get("hunch", 3.0)))     # degrees the torso leans forward at rest
G_Z = 0.510 + DZ                                        # the height of the grip on the crozier
STAFF_BELOW = G_Z - 0.010                               # grip -> foot

# ---- skirt: a bell of heavy cloth with folds; shorter in front so the boots show
SK_NU, SK_NV = 96, 14
_SK = V["skirt"]


def hem_z(a):
    d = (math.degrees(a) + 180) % 360 - 180
    return 0.004 + _SK.get("ragged", 0.004) * hash1(int((d + 180) / 10)) + _SK["front_lift"] * math.exp(-((d / 46.0) ** 2))


def skirt_fn(u, v):
    a = 2 * math.pi * u
    top = Z_WAIST + 0.012
    z = top - (top - hem_z(a)) * v
    rx = _SK["rx0"] + (_SK["rx1"] - _SK["rx0"]) * v ** _SK.get("curve", 0.9)
    ry = _SK["ry0"] + (_SK["ry1"] - _SK["ry0"]) * v ** _SK.get("curve", 0.9)
    fold = 1.0 + (0.008 + _SK["fold"] * v) * math.cos(7 * a + 0.6) + 0.28 * _SK["fold"] * v * math.cos(12 * a + 2.0)
    belly = 1.0 + BELLY * max(0.0, math.cos(a)) * (1.0 - v) ** 0.7        # a paunch: only in front, only up at the belt
    return (rx * fold * math.sin(a), -ry * fold * belly * math.cos(a), z)


SK_A = np.array([2 * math.pi * (i / SK_NU) for _ in range(SK_NV + 1) for i in range(SK_NU)])
SK_V = np.array([j / SK_NV for j in range(SK_NV + 1) for _ in range(SK_NU)])
P_SKIRT = part("skirt", band(skirt_fn, SK_NU, SK_NV), "robe", "inside", group="skirt", center=axis_center, attr=SK_V)

# ---- torso, a rope belt
_TW, _TD = WIDE, WIDE * (1.0 + 0.5 * BELLY)
part("torso", tube([(0.34 + DZ, 0.200 * _TW, 0.172 * _TD, 0.0, -0.172 * WIDE * BELLY * 0.5),
                    (0.44 + DZ, 0.210 * _TW, 0.178 * _TD, 0.0, -0.178 * WIDE * BELLY * 0.5),
                    (0.55 + DZ, 0.220 * _TW, 0.180 * WIDE), (0.615 + DZ, 0.194 * _TW, 0.160 * WIDE),
                    (0.648 + DZ, 0.100, 0.090)], seg=28), "robe", group="torso")
_bw, _bd, _bc = 0.216 * _TW, 0.187 * _TD, -0.176 * WIDE * BELLY * 0.5
part("belt", tube([(0.372 + DZ, _bw, _bd, 0.0, _bc), (0.392 + DZ, _bw + 0.010, _bd + 0.010, 0.0, _bc),
                   (0.412 + DZ, _bw, _bd, 0.0, _bc)], seg=28, sub=1, caps=(False, False)),
     "rope", group="torso", center=axis_center, m="torso")

# ---- the shoulder cape of a hood (the Priest): a smooth short cape, a little longer down the back
MA_NU, MA_NV = 88, 8
P_MANTLE = None
if V.get("cape"):
    _CP = V["cape"]

    def mantle_fn(u, v):
        a = 2 * math.pi * u
        back = math.exp(-(((a - math.pi) / 0.9) ** 2))
        z = 0.708 + DZ - (_CP["drop"] + _CP["back"] * back) * v ** 1.30
        s = math.sin(min(v * (1.0 + 0.15 * back), 1.0) * math.pi / 2) ** 0.80
        rx = 0.118 + (_CP["rx"] - 0.118) * s
        ry = 0.104 + (_CP["ry"] - 0.104) * s
        return (rx * math.sin(a), -ry * math.cos(a) + 0.006, z)

    MA_V = np.array([j / MA_NV for j in range(MA_NV + 1) for _ in range(MA_NU)])
    MA_A = np.array([2 * math.pi * (i / MA_NU) for _ in range(MA_NV + 1) for i in range(MA_NU)])
    P_MANTLE = part("mantle", band(mantle_fn, MA_NU, MA_NV), "cape", "inside", group="mantle", center=axis_center, attr=MA_V)

# ---- sleeves (built hanging down -Z from the shoulder): wide bells; hands
_SL = V.get("sleeve", 1.0)
_CF = V.get("cuff", 0.136)       # the radius of the sleeve's mouth (0.136 is the mage family's wide bell)
_sleeve = tube([(0.035, 0.064 * _SL, 0.064 * _SL), (-0.010, 0.096 * _SL, 0.096 * _SL), (-0.090, 0.096 * _SL, 0.098 * _SL),
                (-0.150, (0.096 + 0.35 * (_CF - 0.096)) * _SL, (0.100 + 0.35 * (_CF - 0.096)) * _SL),
                (-0.205, _CF * _SL, (_CF + 0.008) * _SL)], seg=20, caps=(True, False))
part("arm_r", _sleeve, "sleeve", "seam", group="arm_r", center=axis_center, caster=False)
part("arm_l", _sleeve, "sleeve", "seam", group="arm_l", center=axis_center, caster=False)
_hs = V.get("hand", 1.0)
_hand = superellipsoid(0.090 * _hs, 0.090 * _hs, 0.100 * _hs, 0.85, 0.85, U=12, V=8)
part("hand_r", _hand, "skin", group="hand_r", caster=False)
part("hand_l", _hand, "skin", group="hand_l", caster=False)

# ---- head: a face, a nose; hair and a beard as the variant has them
_HD = V["head"]
HEAD_C = np.array([0.0, -0.054, 0.770 + DZ])
_UP = np.array([0.0, 0.0, DZ])
part("face", superellipsoid(0.290, 0.290, 0.296, U=16, V=10, c=tuple(HEAD_C)), "skin", group="head", m="head", caster=False)
part("nose", superellipsoid(0.054, 0.080, 0.068, U=8, V=6, c=(0.0, -0.204, 0.752 + DZ)), "skin", group="head", m="head", caster=False)
if _HD.get("hair"):          # (size x y z, offset from the head's centre): a fringe round the back and the sides
    _hs, _ho = _HD["hair"]
    part("hair", superellipsoid(*_hs, U=16, V=10, c=tuple(HEAD_C + _ho)), "hair", group="beard", m="head", caster=False)
P_BEARD = part("beard", tube([(z + DZ, rx, ry, cx, cy) for z, rx, ry, cx, cy in _HD["beard"]], seg=20),
               "hair", group="beard", m="head", caster=False)
BEARD_TOP = max(s[0] for s in _HD["beard"]) + DZ
if _HD.get("stache", True):
    for _nm, _sx in (("stache_l", 1.0), ("stache_r", -1.0)):
        part(_nm, superellipsoid(0.112, 0.058, 0.050, U=10, V=6, c=(0.062 * _sx, -0.200, 0.712 + DZ)), "hair", group="beard",
             m="head", caster=False)
EYE_L, EYE_R = np.array([0.060, -0.194, 0.790 + DZ]), np.array([-0.060, -0.194, 0.790 + DZ])

# ---- the Cleric's cap: a low crown and a wide flat top, pale: it sits on him like a halo
if _HD.get("cap"):
    _cc = _HD["cap"]
    _z0 = HEAD_C[2] + _cc["z"]
    _cap = merge(tube([(_z0, _cc["crown"], _cc["crown"], 0.0, HEAD_C[1]), (_z0 + _cc["h"], _cc["crown"] * 1.04, _cc["crown"] * 1.04, 0.0, HEAD_C[1])],
                      seg=20, sub=1),
                 tube([(_z0 + _cc["h"] - 0.004, _cc["brim"] * 0.90, _cc["brim"] * 0.90, 0.0, HEAD_C[1]),
                       (_z0 + _cc["h"] + 0.5 * _cc["th"], _cc["brim"], _cc["brim"], 0.0, HEAD_C[1]),
                       (_z0 + _cc["h"] + _cc["th"], _cc["brim"] * 0.94, _cc["brim"] * 0.94, 0.0, HEAD_C[1])], seg=24, sub=1))
    part("cap", _cap, "cap", group="cap", m="head", caster=False, center=lambda p: (0.0, HEAD_C[1], p[2]))
    CAP_TOP = _z0 + _cc["h"] + _cc["th"]

# ---- the Priest's hood (the necromancer's cowl, cut close and pale): lofted back to front, with a real lip and
# a real hollow
HOOD_SEG = 32
P_HOOD = None
if _HD.get("hood"):
    _HOOD = [(y, rx, rz, cz + DZ, sh) for y, rx, rz, cz, sh in _HD["hood"]]   # y, rx, rz, cz, shear (top forward)
    _HOLLOW = [(y, rx, rz, cz + DZ, sh) for y, rx, rz, cz, sh in _HD["hollow"]]

    def _hood_ring(y, rx, rz, cz, sh):
        out = []
        for i in range(HOOD_SEG):
            a = 2 * math.pi * i / HOOD_SEG
            x, z = rx * math.sin(a), rz * math.cos(a)
            if z < 0:
                z *= 0.90
            out.append((x, y - sh * z, cz + z))
        return out

    P_HOOD = part("hood", loft([_hood_ring(*r) for r in _HOOD], caps=(True, False)), "hood", "inside", group="hood", m="head",
                  center=lambda p: (0.0, p[1], float(np.interp(p[1], [r[0] for r in _HOOD][::-1], [r[3] for r in _HOOD][::-1]))))
    _lip = (P_HOOD["F"].min(1) // HOOD_SEG) == len(_HOOD) - 2
    _V, _F = P_HOOD["V"], P_HOOD["F"]
    _n = np.cross(_V[_F[:, 1]] - _V[_F[:, 0]], _V[_F[:, 2]] - _V[_F[:, 0]])
    _flip = _lip & (_n[:, 1] > 0)
    _F[_flip] = _F[_flip][:, ::-1]
    P_HOOD["rf"][_lip] = RI["lip"]
    part("hollow", loft([_hood_ring(*r) for r in _HOLLOW], caps=(False, True)), "inside", "inside", group="hood", m="head")

# ---- the Priest's halo: a thin ring of gold that floats level over the hood (it is not worn: it follows the head a
# frame late, and when he dies it stays where it was and goes out)
HALO_C = None
if V.get("halo"):
    _hl = V["halo"]
    HALO_C = np.array([0.0, _hl.get("y", -0.030), _hl["z"] + DZ])
    _g, _ang = torus(_hl["R"], _hl["r"], HALO_C, flat=_hl.get("flat", 1.0))
    _ring = [(HALO_C[0] + _hl["R"] * math.cos(2 * math.pi * i / 32), HALO_C[1] + _hl["R"] * math.sin(2 * math.pi * i / 32), HALO_C[2])
             for i in range(32)]
    part("halo", _g, "halo", group="halo", m="halo", caster=False, center=path_center(_ring), attr=_ang)

# ---- the crozier (origin at the grip, +Z up the shaft): a straight shaft with bands, and a head that curls in the
# XZ plane (the plane he faces), turning outward, away from his head: a crook (the Cleric) or a closed ring (the Priest)
_ST = V["staff"]
_shaft = [(0.0, 0.0, -STAFF_BELOW + (STAFF_BELOW + _ST["top"]) * i / 12) for i in range(13)]
part("shaft", sweep(_shaft, lambda t: _ST["r"] * (1.0 + _ST.get("taper", 0.0) * (1.0 - t)), seg=8), "wood", group="staff", caster=False,
     m="staff", center=path_center(_shaft))
_CK = _ST["crook"]
CROOK_C = np.array([_CK["cx"], 0.0, _ST["top"] + _CK["cz"]])       # the centre of the curl (staff space): where its light is
_NCK = 26


def _crook_pt(t):
    th = math.radians(_CK["a0"] + (_CK["a1"] - _CK["a0"]) * t)
    r = _CK["r0"] + (_CK["r1"] - _CK["r0"]) * t
    return (CROOK_C[0] + r * math.cos(th), _CK.get("dy", 0.0) * math.sin(t * math.pi) * t, CROOK_C[2] + r * math.sin(th))


_crook = [(0.0, 0.0, _ST["top"] - 0.010)] + [_crook_pt(i / _NCK) for i in range(_NCK + 1)]
_cg = sweep(_crook, lambda t: _CK["th0"] + (_CK["th1"] - _CK["th0"]) * t, seg=8, up=(0, 1, 0))
_cattr = [min(i // 8, len(_crook) - 1) / (len(_crook) - 1) for i in range(len(_crook) * 8)] + [0.0, 1.0]
part("crook", _cg, _CK["region"], group="crook", caster=False, m="staff", center=path_center(_crook), attr=_cattr)

# ---- boots
_bs = V.get("boot", 1.0)
_boot = superellipsoid(0.112 * _bs, 0.195 * _bs, 0.088 * _bs, 0.8, 0.9, U=12, V=6, c=(0.0, -0.02, 0.044 * _bs))
part("foot_l", _boot, "boot", group="foot_l", caster=False)
part("foot_r", _boot, "boot", group="foot_r", caster=False)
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
ATTR = np.concatenate([p["attr"] for p in PARTS])
TP_NAME = np.array([p["name"] for p in PARTS])
STAFF_G = ("staff", "crook")
NOFALL_G = STAFF_G + ("halo",)      # the crozier topples its own way; the halo does not fall at all
FELL_V = np.concatenate([np.full(len(p["V"]), GROUPS[p["group"]] not in NOFALL_G) for p in PARTS])    # what goes over when he falls



PULSE = None      # set per frame by the render loop: where the idle's glint is (0..1 along the crook / round the halo), or None
_DC = V.get("decals", {})


def decals(pidx, rest, attr, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_NAME[pidx]
    robe = reg == RI["robe"]
    sk, to = names == "skirt", names == "torso"
    body = robe & (sk | to)
    pn = _DC.get("panel")
    if pn:            # the scapular / the stole: a pale panel down the front (and the back)
        m = body & (np.abs(x) < pn["w"]) & (z > pn["z0"])
        if not pn.get("back"):
            m &= y < 0
        if pn.get("edge"):       # a dark line down each edge of it
            reg[body & (np.abs(np.abs(x) - pn["w"]) < pn["edge"]) & (z > pn["z0"]) & ((y < 0) | bool(pn.get("back")))] = RI["seam"]
        reg[m] = RI["panel"]
    cr = _DC.get("cross")
    if cr:            # a small cross on the chest (and between the shoulders)
        zc = cr["z"] + DZ
        on = (reg == RI["panel"]) | body
        on &= (y < 0) | bool(cr.get("back"))
        bar = on & (np.abs(x) < cr["t"]) & (z > zc - cr["down"]) & (z < zc + cr["up"])
        arm = on & (np.abs(x) < cr["arm"]) & (np.abs(z - zc) < cr["t"] * cr.get("tz", 1.0))
        reg[bar] = RI["cross"]
        reg[arm] = RI["cross2"] if cr.get("two") else RI["cross"]
    hb = _DC.get("hem")
    if hb:            # a band of trim round the hem
        reg[sk & robe & (attr > hb[0]) & (attr < hb[1])] = RI["trim"]
    cf = _DC.get("cuff")
    if cf:            # ... and round the cuffs
        reg[((names == "arm_r") | (names == "arm_l")) & (reg == RI["sleeve"]) & (z < cf)] = RI["trim"]
    re_ = _DC.get("rope_end")
    if re_:           # the belt's knotted ends hang down in front
        for x0 in re_["x"]:
            reg[sk & (y < 0) & (np.abs(x - x0) < re_["w"]) & (z > re_["z0"] + DZ)] = RI["rope"]
    ch = _HD.get("cap", {}).get("shine")
    if ch:            # the cap's flat top catches the light in the middle
        reg[(names == "cap") & (z > CAP_TOP - 0.006) & (np.hypot(x - ch[0], y - HEAD_C[1] - ch[1]) < ch[2])] = RI["caphi"]
    # the bands on the crozier's shaft
    sh = names == "shaft"
    for zb, hw in _ST.get("bands", ()):
        reg[sh & (np.abs(z - zb) < hw)] = RI["gold"]
    if PULSE is not None:        # the idle's glint: it runs up the crook, or round the halo
        tgt = "halo" if HALO_C is not None else "crook"
        d = np.abs(attr - PULSE)
        if tgt == "halo":
            d = np.minimum(d, 1.0 - d)
        reg[(names == tgt) & (d < V.get("glint_w", 0.09))] = RI["gleam"]
    if P_HOOD is not None:       # the face: skin only where it looks out of the hood
        reg[(names == "face") & (y > 0.012)] = RI["inside"]
    return reg


# the projection: the scale is fixed (the mage family's size on the cell), the origin row is seated per view
S_PX, AY = float(arg("--scale", V["scale"])), 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


# -------------------------------------------------------------------- poses ---
def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


_PZ = V["pose"]
G_REST = np.array([_PZ["grip_x"], -0.030, G_Z])    # the crozier's grip: planted out to his right
A_REST = unitv(_PZ.get("lean", (-0.030, 0.0, 1.0)))   # ... its head a touch outward
LH_REST = np.array(_PZ["lh"]) + (0, 0, DZ)         # the free left hand at rest
RH_LIMP, LH_LIMP = np.array([-0.270 * WIDE, -0.060, 0.380 + DZ]), np.array([0.270 * WIDE, -0.060, 0.380 + DZ])
# ONE pose in body space, seen from eight cameras. The family's two exceptions are kept, as in every caster of
# the mage family (see ../mages/FAMILY-NOTES.md): facing e the crozier would stand across his face and facing w
# straight behind him, so in those two views he holds it in front of him (gy, reach). In the three left views
# the right hand is on the FAR side of the body: the crozier stands a few pixels higher in the picture (true
# perspective). The cast lifts it the same in every view (raise_ 1.0: the lift is small and the burst is small).
#   h_yaw   the head turns a little towards the picture plane
VIEW_TWEAK = {0: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              45: dict(h_yaw=-12.0, reach=1.0, gy=0.0, raise_=1.0),
              90: dict(h_yaw=-28.0, reach=0.44, gy=-0.33, gz=-0.07, raise_=1.0),
              135: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              180: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              225: dict(h_yaw=0.0, reach=1.0, gy=0.0, raise_=1.0),
              270: dict(h_yaw=28.0, reach=0.44, gy=-0.33, gz=-0.07, raise_=1.0),
              315: dict(h_yaw=14.0, reach=1.0, gy=0.0, raise_=1.0)}
# death: the way his head goes (body frame). Chosen per view so that he lies ACROSS the picture, where a
# fallen figure reads: seen from the side, never down the length of the robe; always away from the crozier.
FALL_D = {0: (1.0, 0.0), 45: (-0.7071, 0.7071), 90: (0.0, 1.0), 135: (0.7071, 0.7071), 180: (1.0, 0.0),
          225: (0.7071, -0.7071), 270: (0.0, 1.0), 315: (0.7071, 0.7071)}
CORPSE_BACK = 5.0          # px the body lies behind the ground row, so the fallen crozier lies clear in front of it
for _tw in (arg("--tweak") or "").split("/"):      # try-out only: --tweak "270:gy=-0.3/225:fall=-0.7071,0.7071"
    if _tw:
        _deg, _kv = _tw.split(":")
        for _e in _kv.split(";"):
            _k, _v = _e.split("=")
            _v = [float(x) for x in _v.split(",")]
            if _k == "fall":
                FALL_D[int(_deg)] = tuple(_v)
            else:
                VIEW_TWEAK[int(_deg)][_k] = _v[0] if len(_v) == 1 else tuple(_v)


FEET_Y = _PZ.get("feet_y", -0.145)


def base_pose():
    return dict(
        b=(0.0, 0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0,            # body offset; torso turn about the waist
        h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,                # head (and hood, cap), on top of the torso (h_up in px)
        G=G_REST.copy(), A=A_REST.copy(),                            # crozier: grip point, shaft direction (root space)
        lh=LH_REST.copy(),                                           # left hand target (torso space)
        sway=(0.0, 0.0), flare=0.0, knee=(0.0, 0.0), flut=(0.004, 0.0), lift=0.0,   # skirt
        m_lag=(0.0, 0.0), m_flut=(0.002, 0.0), m_lift=0.0,           # the hood's cape
        beard=(0.0, 0.0),                                            # the beard's tip, sideways and fore-aft
        feet=((0.095 * WIDE, FEET_Y, 0.0, 8.0), (-0.095 * WIDE, FEET_Y, 0.0, -8.0)),   # x, y, z, toe-out (left, right)
        gather=0, burst=0.0, burst_r=0.0, sparks=0, bless=0, glow=0.0, eyes=0, f=0, plant=False,
        halo=1.0, halo_up=0.0,                                       # the halo: how much of it is left; its own px of lag
        sink=0.0, fall=0.0, topple=0.0, limp=0.0)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ---- the blessing (also the smite): he gathers himself, the free hand coming to his chest (1); the crozier lifts
# and the hand rises (2); the hand is up in blessing and the crozier's head breaks into light (3); held (4); the
# light goes and both sink (5, 6); he stands (7). Feet planted: the body only breathes into it.
#              frame   0     1      2      3      4      5      6     7
A_BZ = [0, -1, 0, 1, 1, 0, 0, 0]                       # px
A_PITCH = [0, 5, -1, -5, -4, -2, 1, 0]
A_YAW = [0, 5, 2, -4, -4, -2, 0, 0]
A_ROLL = [0, -1, 0, 1, 1, 0, 0, 0]
A_HPITCH = [0, 7, -3, -9, -7, -3, 2, 0]
A_HUP = [0, 0, 0, 0, 0, 0, 0, 0]
# the crozier's grip, as an offset from where it rests; its shaft's direction
A_G = [None, (0.030, 0.010, -0.010), (0.020, -0.035, 0.085), (0.015, -0.065, 0.150), (0.015, -0.062, 0.145),
       (0.010, -0.030, 0.080), (0.0, -0.005, 0.008), None]
A_A = [None, (0.02, 0.10, 1.0), (-0.05, -0.03, 1.0), (-0.09, -0.13, 1.0), (-0.09, -0.12, 1.0), (-0.06, -0.05, 1.0),
       (-0.035, 0.01, 1.0), None]
# the free hand (torso space, before DZ): to the chest, then straight up beside the head, palm out. It goes UP, not
# forward: the camera looks down at 30 degrees, so an arm raised forward points into it in the front views and all
# you see is the mouth of the sleeve; an upright forearm is seen from the side in all eight.
_S0 = SHO - (0, 0, DZ)
A_LH = [None, (0.130, -0.225, 0.500), tuple(_S0 + (0.045, -0.050, 0.105)), tuple(_S0 + (0.035, -0.035, 0.205)),
        tuple(_S0 + (0.035, -0.035, 0.198)), tuple(_S0 + (0.045, -0.050, 0.110)), (0.240, -0.220, 0.490), None]
A_FLARE = [0, -0.02, 0.02, 0.06, 0.05, 0.02, -0.01, 0]
A_MLIFT = [0, -0.2, 0.3, 0.8, 0.6, 0.3, -0.1, 0]
A_GATHER = [0, 0, 1, 2, 2, 1, 0, 0]                  # the crozier's own light
A_BURST = [0, 0, 0, 1.0, 0.0, 0.0, 0, 0]
A_BURST_R = [0, 0, 2.0, 6.5, 7.5, 8.5, 9.0, 0]      # the burst's radius, then how far its sparks have drifted
A_SPARKS = [0, 0, 0, 0, 1, 2, 0, 0]
A_BLESS = [0, 0, 1, 2, 2, 1, 0, 0]                   # the glint over the raised hand
A_GLOW = [0.0, 0.0, 0.40, 1.0, 0.70, 0.35, 0.0, 0.0]

W_BOB = [-1, -2, -1, 0, -1, -2, -1, 0]                 # px: sinks onto each step, rises over it
SHIFT = _PZ.get("shift", 0.0)                          # the idle: how far he shifts his weight from foot to foot


def channels(anim, f, view_deg):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(f=int(f) % FRAMES)
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        hd = [0, 0, 0, 1, 1, 1, 1, 0][f]                       # ... and the head follows a frame late
        hl = [0, 0, 0, 0, 1, 1, 1, 1][f]                       # ... and the halo floats after it, a frame later still
        C.update(b=(SHIFT * math.sin(ph - 0.4), 0, px_up(up)), roll=_PZ.get("idle_roll", 0.0) * math.sin(ph - 0.4),
                 h_up=hd - up, h_pitch=1.2 * math.sin(ph - 1.2), h_roll=-0.6 * _PZ.get("idle_roll", 0.0) * math.sin(ph - 0.4),
                 halo_up=hl - hd, plant=True,
                 sway=(0.012 * math.sin(ph - 0.8), 0.006 * math.sin(ph - 1.6)), flut=(0.007, ph),
                 m_flut=(0.006, ph - 0.7), m_lift=0.20 + 0.20 * math.sin(ph - 2.2),
                 beard=(0.016 * math.sin(ph - 2.0), 0.005 * math.sin(ph - 0.6)),
                 lh=LH_REST + (0, 0, 0.5 * PXZ * math.sin(ph - 1.5)))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        lag2 = W_BOB[(f - 2) % FRAMES]
        fx_ = 0.095 * WIDE
        # left foot lands at 0, right at 4; a planted foot slides back, a free one swings through
        fl = (fx_, -0.105 * c - 0.05 + FEET_Y + 0.145, 0.045 * max(0.0, -s), 8.0)
        fr = (-fx_, 0.105 * c - 0.05 + FEET_Y + 0.145, 0.045 * max(0.0, s), -8.0)
        # the crozier is a walking staff: planted at 0, the body walks past it, lifted and swung on 4..7
        gx = G_REST[0]
        if f < 4:
            foot = np.array([gx + 0.016, -0.095 + 0.130 * f / 4, 0.0])
        else:
            t = (f - 4) / 4
            foot = np.array([gx + 0.016, 0.035 - 0.130 * ease(t), 0.060 * math.sin(math.pi * t)])
        G = np.array([gx, -0.040 + 0.018 * c, G_REST[2] + px_up(bob)])
        C.update(b=(0.010 * s, -0.006, px_up(bob)), pitch=3.0 + 1.5 * math.cos(2 * ph), yaw=5.0 * s, roll=2.2 * s,
                 h_yaw=-3.5 * s, h_pitch=-1.5 + 1.2 * math.cos(2 * ph), h_up=lag - bob, h_roll=-1.2 * s, halo_up=lag2 - lag,
                 G=G, A=unitv(G - foot), lh=LH_REST + (0.0, 0.050 * c, 0.010 + 0.012 * math.cos(2 * ph)),
                 sway=(-0.020 * math.sin(ph - 0.7), 0.020 + 0.013 * math.cos(2 * ph - 0.6)),
                 knee=(0.055 * max(0.0, math.cos(ph - 0.5)), 0.055 * max(0.0, -math.cos(ph - 0.5))),
                 flut=(0.012, 2 * ph), lift=0.5 + 0.5 * math.cos(2 * ph - 1.0),
                 m_lag=(-0.007 * math.sin(ph - 0.9), 0.010 + 0.006 * math.cos(2 * ph - 0.9)), m_flut=(0.005, 2 * ph - 0.6),
                 m_lift=0.20 + 0.20 * math.cos(2 * ph - 1.4),
                 beard=(0.012 * math.sin(ph - 1.0), 0.010 * math.cos(2 * ph - 0.8)), feet=(fl, fr))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i == 0 or i == 7:
            return channels("idle", 0, view_deg)
        C.update(b=(0, 0, px_up(A_BZ[i])), pitch=A_PITCH[i], yaw=A_YAW[i], roll=A_ROLL[i],
                 h_pitch=A_HPITCH[i], h_up=A_HUP[i],
                 G=G_REST + np.array(A_G[i]), A=unitv(A_A[i]),
                 lh=np.array(A_LH[i]) + (0, 0, DZ),
                 flare=A_FLARE[i], sway=(0.0, 0.03 * A_FLARE[i]), flut=(0.005 + 0.05 * abs(A_FLARE[i]), ph * 2),
                 m_lift=A_MLIFT[i], m_flut=(0.003 + 0.006 * A_MLIFT[i], ph * 2),
                 beard=(0.0, -0.020 * A_MLIFT[i]),
                 gather=A_GATHER[i], burst=A_BURST[i], burst_r=A_BURST_R[i], sparks=A_SPARKS[i], bless=A_BLESS[i],
                 glow=A_GLOW[i])
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7).
        # The halo does not fall with him: it stays where it was, dims (2), breaks up (3) and is gone (4).
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0, view_deg)
        if i == 7:               # settled: the last two frames are one and the same
            return channels("death", 6, view_deg)
        fall = [0, 0, 0.03, 0.24, 0.72, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        fx_ = 0.095 * WIDE * (1.0 - 0.3 * lie)      # lying, the boots are drawn up under the hem (they do not stand in the air)
        fy_ = FEET_Y + (-0.030 - FEET_Y) * lie
        C.update(fall=fall, feet=((fx_, fy_, 0.0, 8.0), (-fx_, fy_, 0.0, -8.0)), sink=[0, 0.12, 0.62, 1, 1, 1, 1, 1][i],
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i], px_up([0, 1, 0, 0, 0, 0, 0, 0][i])),
                 pitch=[0, -10, 4, 0, 0, 0, 0, 0][i] - HUNCH * lie, roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, -14, 9, 16, 6, 0, 0, 0][i],
                 limp=[0, 0.3, 0.7, 1, 1, 1, 1, 1][i], topple=[0, 0.04, 0.22, 0.52, 0.88, 1.0, 1.0, 1.0][i],
                 lh=LH_REST + [(0, 0, 0), (0.04, -0.03, 0.14), (0.03, 0.0, 0.05), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
                               (0, 0, 0)][i],
                 flare=[0, 0.04, 0.02, 0, 0, 0, 0, 0][i], m_lift=[0, 0.6, 0.2, 0, 0, 0, 0, 0][i], flut=(0.005, ph * 2),
                 beard=(0.0, [0, -0.02, 0.01, 0, 0, 0, 0, 0][i]),
                 halo=[1.0, 1.0, 0.66, 0.33, 0.0, 0.0, 0.0, 0.0][i], halo_up=[0, 0, 1, 2, 3, 3, 3, 3][i],
                 eyes=[0, 0, 0, -1, -1, -1, -1, -1][i])
    return C


# ---- THE WALKING BLESSING (walk_attack). The game draws this strip in place of the attack while he casts and MOVES,
# at the same frame index, and may swap between the two at any frame. So from the belt up it IS the attack, frame
# for frame -- the same channels, crozier, hands and light -- and under it the walk takes one whole cycle (the left
# foot lands on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the boots, the hem, the crozier's foot, the row nothing may fall below); the
#     finished picture is then moved down by the bob. So the rays meet the upper body exactly as they do in the
#     attack, and it comes out as the attack's own pixels, a row or two lower on the frames the walk dips.
#   * A robe walks with its hem: the walk's sway, its knees and its ripple are laid over the attack's own flare.
#     One clip serves advancing and backing away (he keeps facing his target either way), so the step is shorter
#     than the walk's and stays under the robe where he stands, and the walk's trail to the rear (the hem streaming
#     back and lifting) is cut down. Nothing is reseated: he stands where the attack stands.
#   * The crozier is the attack's, not the walk's walking staff. While it stands on the ground (frames 0, 1, 6, 7)
#     its foot stays on the ground as the body dips (it slides through the hand, as it already does on attack
#     frame 1); lifted (2-5), it rides with the body.
_WA = V.get("walk_attack") or {}
WA_STEP = float(_WA.get("step", 0.055))              # half the stride (the walk's is 0.105)
WA_Y = float(_WA.get("y", 0.045))                    # the stride's middle, behind where the boots stand
WA_LIFT = float(_WA.get("lift", 0.036))              # how high a swinging boot comes (the walk's is 0.045)
WA_TRAIL = float(_WA.get("trail", 0.3))              # the share of the walk's rearward trail the hem keeps
WA_SWAY = float(_WA.get("sway", 0.8))                # the share of the walk's sway, knees and ripple
WA_ZC = 0.62 * (Z_WAIST + 0.012)                     # the skirt gives to the raised ground below this height only
W_TOP = max(W_BOB)


def walk_under(C, f):
    """An attack frame's channels -> the same with the walk's feet and hem under them."""
    i = int(f) % FRAMES
    ph = 2 * math.pi * i / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    up = W_TOP - W_BOB[i]                              # px the body is down on this frame = px the ground is raised as it is cast
    z0 = px_up(up)
    fx_ = 0.095 * WIDE
    fl = (fx_, -WA_STEP * c + WA_Y + FEET_Y, z0 + WA_LIFT * max(0.0, -s), 8.0)
    fr = (-fx_, WA_STEP * c + WA_Y + FEET_Y, z0 + WA_LIFT * max(0.0, s), -8.0)
    sx, sy = C["sway"]
    amp, _ = C["flut"]
    C.update(ground=up, plant=False, feet=(fl, fr),
             sway=(sx - WA_SWAY * 0.020 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.020 + WA_SWAY * 0.013 * math.cos(2 * ph - 0.6)),
             knee=(WA_SWAY * 0.055 * max(0.0, math.cos(ph - 0.5)), WA_SWAY * 0.055 * max(0.0, -math.cos(ph - 0.5))),
             flut=(max(amp, WA_SWAY * 0.012), 2 * ph), lift=WA_TRAIL * (0.5 + 0.5 * math.cos(2 * ph - 1.0)))
    return C


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack with the walk's feet and hem laid under it (THE WALKING BLESSING)
        C = walk_under(channels("attack", f, view_deg), f)
    else:
        C = channels(anim, f, view_deg)
    GZ = px_up(C.get("ground", 0))                       # the walking blessing: the ground is this much higher as the frame is cast
    tw = VIEW_TWEAK[view_deg]
    ROOT = R4(rot("z", view_deg))
    Ri = ROOT[:3, :3].T
    sink = C["sink"] * (1.0 - 0.65 * ease(min(abs(C["fall"]), 1.0)))     # lying, he stretches out again
    bz = C["b"][2] - 0.250 * ease(sink)                 # the knees go: the body drops inside the robe
    B = (T((C["b"][0], C["b"][1], bz)) @ T((0, 0, Z_WAIST)) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"]))
         @ T((0, 0, -Z_WAIST)))
    H = (B @ T(NECK + (0, 0, px_up(C["h_up"])))
         @ R4(ypr(C["h_yaw"] + tw["h_yaw"] * (1.0 - min(abs(C["fall"]), 1.0)), C["h_pitch"] - HUNCH + 2.0, C["h_roll"])) @ T(-NECK))
    M = {"torso": B, "head": H}
    if C["fall"] != 0 or C["sink"] != 0:     # dying: the halo stays where it floated while he stood, and drifts up as it goes out
        B0 = T((0, 0, Z_WAIST)) @ R4(ypr(0.0, HUNCH, 0.0)) @ T((0, 0, -Z_WAIST))
        M["halo"] = T((0, 0, px_up(C["halo_up"]))) @ B0 @ T(NECK) @ R4(ypr(tw["h_yaw"], -HUNCH + 2.0, 0.0)) @ T(-NECK)
    else:                                    # it follows the head, a frame late
        M["halo"] = H @ T((0, 0, px_up(C["halo_up"])))
    # the staff
    G = np.array(C["G"], dtype=float) * (tw["reach"], 1, 1) + (0, tw["gy"], 0.0)
    G[2] = G_REST[2] + (G[2] - G_REST[2]) * (tw["raise_"] if G[2] > G_REST[2] else 1.0)
    A = unitv(C["A"])
    Gh = G + A * tw.get("gz", 0.0)                      # where the right hand is (gz: it holds the shaft higher up)
    if C["topple"] > 0:  # the staff topples to its own side of the picture and lies just behind the ground line
        gw = ROOT[:3, :3] @ G
        side = -1.0 if gw[0] < 0 else 1.0
        t = ease(C["topple"])
        G = lerp(G, Ri @ np.array([side * 0.02 + tw.get("lie_x", 0.0), -0.27, 0.050]), t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        A = unitv(lerp(A, Ri @ unitv((side * 0.93, 0.26, 0.045)), t ** 1.5) + (0, 0, 0.35 * math.sin(math.pi * t)))
    lh = xform(B, C["lh"])
    if C["limp"] > 0:
        Gh = lerp(Gh, xform(B, RH_LIMP), ease(C["limp"]))
        lh = lerp(lh, xform(B, LH_LIMP), ease(C["limp"]))
    for name, sho, tgt, hand in (("arm_r", SHO * (-1, 1, 1), Gh, "hand_r"), ("arm_l", SHO, lh, "hand_l")):
        s0 = xform(B, sho)
        d = tgt - s0
        L = float(np.linalg.norm(d))
        if L > 0.36:         # an arm is only so long: the hand stops short
            tgt, d, L = s0 + d * (0.36 / L), d * (0.36 / L), 0.36
        Rm = aim((0, 0, -1), (0, -1, 0), d, (0, -1, 0.3))
        M[name] = T(s0) @ R4(Rm) @ np.diag([1.0, 1.0, min(max((L - 0.050) / ARM_L0, 0.50), 1.8), 1.0])
        M[hand] = T(tgt) @ R4(Rm)
    # the staff's foot never sinks into the ground, nor below the cell's ground row
    foot = xform(ROOT, G - A * STAFF_BELOW)
    need = max(-foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV), 0.0)
    if GZ > 0:
        need = max(GZ - foot[2], ((foot @ UPV) * -S_PX - (BOT_ROW - 0.1 - AY)) / S_PX / math.cos(ELEV) + GZ, 0.0)
    G = G + (0, 0, need)
    Rs = aim((0, 0, 1), (0, -1, 0), A, (0, -1, 0))
    if C["topple"] > 0:      # lying, the crook rolls over onto its flat (it cannot stand on edge)
        Rs = Rs @ rot("z", 90.0 * ease(C["topple"]) * (1.0 if (ROOT[:3, :3] @ A)[0] < 0 else -1.0))
    M["staff"] = T(G) @ R4(Rs)
    for name, (x, y, z, toe) in zip(("foot_l", "foot_r"), C["feet"]):
        M[name] = T((x, y, z)) @ R4(rot("z", toe))

    fall = C["fall"]
    Fa = np.eye(4)
    lie = 0.0
    if fall != 0:            # the whole body goes over about the edge of its hem, and lies ACROSS the picture
        dv = np.array(FALL_D[view_deg] + (0.0,))
        lie = ease(min(fall, 1.0))
        ang = math.radians(90.0 * lie + (4.0 if fall > 1.0 else 0.0))
        k = np.cross([0.0, 0.0, 1.0], dv)
        Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        Rf = np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)
        piv = dv * 0.20
        Fa = T(piv) @ R4(Rf) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    for p in PARTS:
        n = p["name"]
        if n == "skirt":
            V = p["V"]
            w = np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1) ** 1.3         # 1 at the belt, 0 on the ground
            low = (1.0 - np.clip(V[:, 2] / (Z_WAIST + 0.012), 0, 1)) ** 1.5
            Pv = V + w[:, None] * (xform(B, V) - V)
            amp, fph = C["flut"]
            mv = low * np.clip((V[:, 2] - 0.014) / 0.030, 0, 1) if C["plant"] else low     # standing still, the hem rests on the ground
            Pv[:, 0] += mv * (C["sway"][0] + amp * np.sin(3 * SK_A + fph))
            Pv[:, 1] += mv * (C["sway"][1] + amp * 0.7 * np.cos(2 * SK_A + fph * 1.0 + 0.8))
            Pv[:, :2] *= (1.0 + low * C["flare"] + 0.55 * ease(sink) * w * (1.0 - w) - 0.12 * low * ease(min(abs(C["fall"]), 1.0)))[:, None]
            for k, a0 in ((C["knee"][0], 0.42), (C["knee"][1], -0.42)):   # a knee pushes the cloth out in front
                da = (SK_A - a0 + math.pi) % (2 * math.pi) - math.pi
                bump = np.exp(-(da / 0.45) ** 2) * np.exp(-((V[:, 2] - 0.19) / 0.13) ** 2)
                Pv[:, 1] -= k * bump
                Pv[:, 0] += k * 0.4 * bump * math.copysign(1.0, a0)
            back = np.clip(-np.cos(SK_A), 0, 1)                           # the hem at the back lifts as it trails
            Pv[:, 2] += low * back * C["lift"] * 0.028
            Pv[:, 2] = np.maximum(Pv[:, 2], 0.004)
            if GZ > 0:           # the hem rests on the raised ground: the low part of the skirt gives, the rest hangs as it did
                Pv[:, 2] += GZ * (1.0 - np.clip(Pv[:, 2] / WA_ZC, 0, 1)) ** 1.2
            Vr = Pv
        elif n == "mantle":
            V = p["V"].copy()
            e = MA_V ** 2
            amp, fph = C["m_flut"]
            V[:, 0] += e * (C["m_lag"][0] + amp * np.sin(4 * MA_A + fph))
            V[:, 1] += e * (C["m_lag"][1] + amp * np.cos(3 * MA_A + fph))
            V[:, 2] += e * (C["m_lift"] * 0.030 + amp * 0.8 * np.sin(5 * MA_A + fph + 1.0))
            V[:, :2] *= (1.0 + e * C["m_lift"] * 0.08)[:, None]
            Vr = xform(B, V)
        elif n == "beard":
            V = p["V"].copy()
            w = np.clip((BEARD_TOP - 0.016 - V[:, 2]) / 0.33, 0, 1) ** 1.5
            V[:, 0] += w * C["beard"][0]
            V[:, 1] += w * C["beard"][1]
            Vr = xform(H, V)
        else:
            Vr = xform(M[p["m"]], p["V"])
        g = GROUPS[p["group"]]
        if fall != 0 and g not in NOFALL_G:
            Vr = xform(Fa, Vr)
            # the cloth settles: a lying robe is flatter than a standing one is wide
            Vr[:, 2] = np.maximum(Vr[:, 2] * (1.0 - (0.42 if n in ("skirt", "mantle", "torso", "belt") else 0.14) * lie), 0.006)
        elif g in STAFF_G:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004 + GZ)
        W[p["off"]:p["off"] + len(p["V"])] = xform(ROOT, Vr)
    fell = FELL_V
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if fall != 0:            # a body lies where it fell: moved whole (never squashed) to lie centred, a little behind the staff
        t = ease(min(fall / 0.6, 1.0))
        lo = float(over[fell].min()) - CORPSE_BACK * lie / S_PX
        W[fell, 1] -= (lo if lo < 0 else lo * t) / math.sin(ELEV)
        W[fell, 0] -= 0.5 * float(W[fell, 0].min() + W[fell, 0].max()) * t
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if C.get("ground"):          # the walking blessing: the ground row is this many px higher as the frame is cast
        over = over - C["ground"] / S_PX
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    Fw = ROOT @ Fa
    HB, BB = Fw @ H, Fw @ B
    crook = xform(ROOT @ M["staff"], CROOK_C)
    return dict(W=W, C=C, eyes=[xform(HB, EYE_L), xform(HB, EYE_R)], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]), crook=crook, lhand=xform(ROOT, lh))


print(f"[{UNIT}] model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; scale {S_PX:.2f} px/unit")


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
    reg = decals(TPART[idx[hi]], REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None],
                 ATTR[tri[:, 0]] * b0 + ATTR[tri[:, 1]] * b1 + ATTR[tri[:, 2]] * b2, reg)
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
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to
# become line; 9 = never. Cloth lying on cloth gets its line from a small step.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _a, _b in (("torso", "skirt"), ("arm_r", "hand_r"), ("arm_l", "hand_l"), ("staff", "hand_r"), ("staff", "crook"),
               ("head", "beard")):
    _gap(_a, _b, 9.0)
for _far in ("torso", "skirt", "arm_r", "arm_l"):
    _gap(_far, "mantle", 0.014, both=False)     # the cape's edge always draws
_gap("mantle", "beard", 0.030, both=False)
_gap("torso", "beard", 0.030, both=False)
_gap("skirt", "beard", 0.030, both=False)
_gap("head", "hood", 0.020, both=False)         # the hood's shadow on the brow
_gap("beard", "hood", 0.030, both=False)
_gap("mantle", "hood", 0.030, both=False)
_gap("head", "cap", 0.020, both=False)          # the cap's edge on the brow
_gap("beard", "cap", 0.020, both=False)
for _arm in ("arm_l", "arm_r"):
    _gap("skirt", _arm, 0.035, both=False)
    _gap("torso", _arm, 0.035, both=False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07
CAST_ON = "--no-cast" not in ARGV
G_CROOK, G_STAFF, G_HEAD, G_HALO = _gi("crook"), _gi("staff"), _gi("head"), _gi("halo")
_YY, _XX = np.mgrid[0:CELL, 0:CELL]
_XC, _YC = _XX + 0.5, _YY + 0.5
FX_TOP = 4          # nothing of the light is drawn above this row
# the burst: eight rays, long on the cross and short between (dx, dy, length as a part of the radius)
_RAYS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 0.85), (0, -1, 1.0), (1, 1, 0.50), (-1, 1, 0.50), (1, -1, 0.50), (-1, -1, 0.50)]
# what the burst leaves: a few sparks drifting up (angle in degrees, part of the radius)
_SPARKS = [(20, 1.0), (75, 0.9), (130, 1.0), (185, 0.85), (250, 0.7), (320, 0.8)]


def fx_layer(P):
    """The light at the crozier's head: it gathers, breaks as a small star of warm light, and leaves a few sparks;
    and the glint over the blessing hand.
    -> (glow, plain, front): palette-index maps (-1 nothing). `glow` gets a hard halo, `plain` does not; `front`
    is drawn over the figure."""
    C = P["C"]
    glow = np.full((CELL, CELL), -1, dtype=np.int64)
    plain = np.full((CELL, CELL), -1, dtype=np.int64)
    front = np.full((CELL, CELL), -1, dtype=np.int64)
    bx_, by_ = project(P["crook"])
    ix, iy = int(math.floor(bx_)), int(math.floor(by_))
    cx, cy = ix + 0.5, iy + 0.5
    r = np.hypot(_XC - cx, _YC - cy)

    def put(m, x_, y_, col):
        if 4 <= x_ < CELL - 4 and FX_TOP + 1 <= y_ < BOT_ROW:
            m[y_, x_] = col

    if C["burst"] > 0:       # a star: a pale heart, a warm body, eight rays
        R = C["burst_r"]
        for ux, uy, k in _RAYS:
            L = R * k / (1.0 if ux == 0 or uy == 0 else 1.4142)
            for j in range(1, int(round(L)) + 1):
                put(glow, ix + ux * j, iy + uy * j, C_FX["hot"] if j <= 0.60 * L else C_FX["ray"])
        glow[r < R * 0.46] = C_FX["hot"]
        glow[r < R * 0.32] = C_FX["core"]
        glow[r < R * 0.16] = C_FX["white"]
    elif C["gather"] >= 1:   # before the break and after it: a bud of light in the curl
        R = 1.7 if C["gather"] == 1 else 2.9
        glow[r < R] = C_FX["hot"]
        glow[r < R * 0.50] = C_FX["core"]
    if C["sparks"] > 0:      # sparks, drifting up and going out
        stage = C["sparks"]
        rad = C["burst_r"]
        for k, (a, kr) in enumerate(_SPARKS):
            if stage == 2 and k % 2:
                continue
            a = math.radians(a)
            sx = int(math.floor(cx + rad * kr * math.cos(a)))
            sy = int(math.floor(cy - rad * kr * math.sin(a) * 0.92 - (1 if stage == 2 else 0)))
            put(glow if stage == 1 else plain, sx, sy, C_FX["hot"] if stage == 1 else C_FX["ray"])
    if C["bless"] > 0:       # the blessing: a small glint of the same light over the raised hand
        hx, hy = (int(math.floor(v_)) for v_ in project(P["lhand"]))
        hy -= 4
        if C["bless"] >= 2:
            for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                put(front, hx + dx_, hy + dy_, C_FX["hot"])
            put(front, hx, hy, C_FX["white"])
        else:
            put(front, hx, hy, C_FX["hot"])
    glow[:FX_TOP] = -1
    return glow, plain, front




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
    g = B["grp"]
    fade = np.zeros(solid.shape, dtype=bool)
    if C["halo"] < 1.0:          # the halo going out: it is no longer a solid thing (no outline, nothing behind it)
        hm = solid & (g == G_HALO)
        solid = solid & ~hm
        if C["halo"] > 0.5:
            fade = hm
        elif C["halo"] > 0.0:
            fade = hm & ((_XX + _YY) % 2 == 0)

    # ---- tone: three hard steps of N.L, cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_RIM[r] & CAST_ON, -9.0, v)      # only cloth takes cast shadows
    t0, t1 = REG_T0[r], REG_T1[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        keep = same & (((pt == 0) & (lit < t0 + T_HYST)) | ((pt == 1) & (lit > t0 - T_HYST) & (lit < t1 + T_HYST))
                       | ((pt == 2) & (lit > t1 - T_HYST)))
        tone = np.where(keep, pt, tone)
    # the light at the crook lights what faces it
    glow = np.zeros(solid.shape, dtype=bool)
    if C["glow"] > 0:
        d = P["crook"] - B["pos"]
        dist = np.linalg.norm(d, axis=-1)
        nl = (B["nrm"] * d).sum(-1) / np.maximum(dist, 1e-6)
        e = C["glow"] * np.clip(nl, 0, 1) / (1.0 + (dist / 0.60) ** 2)
        lift = solid & (e > 0.20)
        glow = solid & (e > 0.42) & REG_RIM[r]
        tone = np.where(lift, np.minimum(tone + 1, 2), tone)
    tone = np.where(FLAT[r], 1, tone)
    # tone islands of one pixel join their neighbours
    for _ in range(2):
        same_n = np.zeros(solid.shape, dtype=int)
        votes = np.zeros(solid.shape + (3,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (REG_COL[np.maximum(sr, 0), 1] == REG_COL[r, 1])
            same_n += ok & (st == tone)
            for k in range(3):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)

    # the brown cloth has a fourth, deepest tone: in cast shadow where it also turns from the key, and where it faces right away
    dthr = T_DEEP if prev is None else np.where(prev["deep"], T_DEEP + T_HYST, T_DEEP - T_HYST)
    deep = solid & DEEP_OK[r] & ((v < dthr) | ((B["shad"] > 0.5) & (v < dthr + 0.70) & CAST_ON))
    deep &= sum(shifted(deep, dy, dx, False).astype(int) for dy, dx in N4) >= 1

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    img[deep] = C_DEEP
    img[glow] = REG_COL[r[glow], 3]
    crk = solid & (g == G_CROOK)
    if C["gather"] >= 1:         # the crozier's head is lit by its own light
        img[crk] = REG_COL[r[crk], 3 if C["gather"] >= 2 else 2]

    # ---- rim: the back-light, one pixel inside the outline on the far side
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    # ... and on the key's side the contour never falls below the light tone, so the
    # dark cloth keeps an edge on a dark floor
    open_l = ~shifted(solid, 0, 1, False)
    edge_l = solid & REG_RIM[r] & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r]
    img[line] = C_OUT

    # ---- stamps: the eyes in the cowl (a rigid pair on one pixel row); they take the green light when he casts
    if P["head_fwd"] @ VIEW > -0.3 and C["eyes"] >= 0:
        pe = [project(e) for e in P["eyes"]]
        iy = int(math.floor(0.5 * (pe[0][1] + pe[1][1])))
        for e, (ex, _) in zip(P["eyes"], pe):
            ix = int(math.floor(ex))
            kd = 6.0 - e @ VIEW
            if 1 < ix < CELL - 1 and 1 < iy < CELL - 1 and solid[iy, ix] and reg[iy, ix] == RI["skin"] and g[iy, ix] == G_HEAD \
                    and kd < B["dep"][iy, ix] + 0.035:
                img[iy, ix] = C_OUT

    # ---- the light, behind the figure; its hard halo; then the outline over everything
    fl, plain, front = fx_layer(P)
    stf = (g == G_CROOK) | (g == G_STAFF)
    fl[solid & ~stf] = -1                              # the light is AT the crook: it hides the wood, the body hides it
    plain[solid] = -1
    ringm = ~solid & grow(solid)
    halo = (fl < 0) & grow(fl >= 0) & ~solid & ~ringm
    img[plain >= 0] = plain[plain >= 0]
    img[halo] = C_FX["halo"]
    img[ringm & (fl < 0)] = C_OUT
    img[fl >= 0] = fl[fl >= 0]
    if C["gather"] >= 2:         # the crozier's head is a lamp when the light breaks: its outline is light, not line
        cring = ringm & grow(crk) & (fl < 0)
        img[cring] = C_FX["ray"]
    # the fading halo (dying): no outline, dimmer, then only every other pixel of it
    if fade.any():
        img[fade & (img < 0)] = C_FX["halo2"] if C["halo"] < 0.5 else C_FX["halo"]
    img[front >= 0] = front[front >= 0]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], (fl[..., None] + 1.0) / 8.0,
                          (plain[..., None] + 1.0) / 8.0, (front[..., None] + 1.0) / 8.0,
                          np.full(solid.shape + (1,), C["glow"] + C["eyes"] + C["gather"] + C["halo"]
                                  + (0.0 if PULSE is None else 1.0 + PULSE))], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, deep=deep), ref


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



def scale_nn(a, w, h):
    """Nearest-neighbour resample of an image array."""
    ys = np.minimum((np.arange(h) + 0.5) * a.shape[0] / h, a.shape[0] - 1).astype(int)
    xs = np.minimum((np.arange(w) + 0.5) * a.shape[1] / w, a.shape[1] - 1).astype(int)
    return a[ys][:, xs]


def over(bg_rgb, c, opacity=1.0):
    """Sprite c (RGBA) over a flat colour -> RGBA opaque."""
    a = c[..., 3:4].astype(np.float32) / 255 * opacity
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg_rgb), np.float32) * (1 - a)
    return np.concatenate([rgb + 0.5, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


# -------------------------------------------------------------------- render --
cells, refs = {}, {}
seed0, bodytop, wa_staff = {}, {}, {}      # per dir: the state the still was shaded from; the body's top row; where the crozier is
AY_FIT, AY_VIEW = AY, {}
for dname, deg in DIRS:
    # every direction stands on the same ground row: the staff foot and the hem sit at
    # different depths from view to view, so the origin row is re-seated per view
    AY = -1e5
    AY = AY_VIEW[dname] = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            PULSE = (f - 2) / 4.0 if anim == "idle" and 2 <= f <= 6 and not QUICK else None
            bufs[f] = (cast(P["W"]), P)
            if arg("--dump") == f"{dname}:{anim}:{f}":
                Bd = bufs[f][0]
                print("groups:", {i: g_ for i, g_ in enumerate(GROUPS)})
                for y_ in range(20, 73):
                    print("%2d " % y_ + "".join("." if Bd["cov"][y_, x_] <= 0 else "0123456789abcdefghijklmnop"[Bd["grp"][y_, x_]] for x_ in range(8, 72))
                          + "  " + "".join("." if Bd["cov"][y_, x_] <= 0 else REGIONS[Bd["reg"][y_, x_]][0][0] for x_ in range(8, 72)))
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "idle" and f == 0:
                    seed0[dname] = state           # what the still was shaded from (the walking blessing starts from it too)
                img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if anim == "walk_attack":
                    # 1-6 follow on exactly as the attack's do (from a frame 0 shaded from nothing). Frames 0 and 7 are
                    # the still from the belt up, as the attack's are: shaded from the very state the still was shaded
                    # from, so the upper body comes out as the still's own pixels. Then the picture goes down by the bob
                    # (it was cast with the ground raised instead: walk_under).
                    if f in (0, FRAMES - 1):
                        img, _, ref = shade(bufs[f][0], bufs[f][1], seed0.get(dname))
                    up_ = int(bufs[f][1]["C"]["ground"])
                    img, ref = shifted(img, up_, 0, -1), shifted(ref, up_, 0, 0.0)
                    wa_staff[(dname, f)] = shifted(grow((bufs[f][0]["grp"] == G_CROOK) | (bufs[f][0]["grp"] == G_STAFF), N8), up_, 0, False)
                elif anim == "attack":
                    wa_staff[(dname, "attack", f)] = grow((bufs[f][0]["grp"] == G_CROOK) | (bufs[f][0]["grp"] == G_STAFF), N8)
                if anim == "idle" and f == 0:
                    gr_ = bufs[f][0]["grp"]
                    rows_ = np.nonzero((state["solid"] & (gr_ != G_CROOK) & (gr_ != G_STAFF) & (gr_ != G_HALO)).any(1))[0]
                    bodytop[dname] = int(rows_.min()) - 1
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
        if anim == "death" and not QUICK:           # settled means settled: not one pixel moves in the last step
            cells[(dname, anim, 7)] = cells[(dname, anim, 6)].copy()
            refs[(dname, anim, 7)] = refs[(dname, anim, 6)]
    # the clips join on the still: frame 0 of the attack and of the death, and the attack's last frame, ARE idle
    # frame 0 (the same pose; this only removes what the frame-to-frame hysteresis could leave different)
    for anim, f in (("attack", 0), ("attack", 7), ("death", 0)):
        if (dname, anim, f) in cells and (dname, "idle", 0) in cells:
            SEAM_DIFF = globals().setdefault("SEAM_DIFF", {})
            SEAM_DIFF[(dname, anim, f)] = int((cells[(dname, anim, f)] != cells[(dname, "idle", 0)]).sum())
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
            refs[(dname, anim, f)] = refs[(dname, "idle", 0)]
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
print(f"[{UNIT}] of those new to the roster by design: {sorted(set(used) & NEW_COLOURS)}")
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
    print(f"[{UNIT}] roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}")
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"[{UNIT}] alpha values in the cells: {alphas}")
for d_ in ("se", "ne"):
    if (d_, "idle", 0) in cells:
        cur_ = load_rgba(os.path.join(PIX, f"{UNIT}_{d_}.png"))
        cy_, cx_ = np.nonzero(cur_[..., 3] > 0)
        ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
        print(f"[{UNIT}] {d_}: base sprite rows {cy_.min()}..{cy_.max()} cols {cx_.min()}..{cx_.max()} = "
              f"{cy_.max() - cy_.min() + 1} x {cx_.max() - cx_.min() + 1}; new rows {ny_.min()}..{ny_.max()} cols "
              f"{nx_.min()}..{nx_.max()} = {ny_.max() - ny_.min() + 1} x {nx_.max() - nx_.min() + 1}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        print(f"[{UNIT}] {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}  ({ys.max() - ys.min() + 1} px tall)")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 2 or ys.max() > BOT_ROW or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"[{UNIT}] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim, (m, where) in worst.items():
    print(f"[{UNIT}] smallest cell margin in {anim}: {m} px ({where})")
if globals().get("SEAM_DIFF"):
    print(f"[{UNIT}] pixels the joins differed by before they were made copies of the still (largest): "
          f"{max(SEAM_DIFF.values())} ({max(SEAM_DIFF, key=SEAM_DIFF.get)})")
# no popping: where the staff, its crook and both hands are (sprite px) at the joins between the clips
for dname, deg in DIRS:
    def _where(anim, f):
        Wp = pose(anim, f, deg)["W"]
        out = []
        for nm in ("shaft", "crook", "hand_r", "hand_l"):
            p_ = PARTS[PN[nm]]
            c_ = Wp[p_["off"]:p_["off"] + len(p_["V"])].mean(0)
            out.append((c_[0] * S_PX, -(c_ @ UPV) * S_PX))
        return np.array(out)
    ref_ = _where("idle", 0)
    d_ = {k: float(np.abs(_where(*k) - ref_).max()) for k in (("attack", 0), ("attack", 7), ("walk", 0), ("death", 0))}
    print(f"[{UNIT}] {dname:>2} joins, largest move of staff/crook/hands against idle frame 0 (px): "
          + "  ".join(f"{a} {f}: {v:.1f}" for (a, f), v in d_.items()))
for dname, _ in DIRS:       # the walking blessing against the attack: its upper half must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        mid = (bodytop[dname] + BOT_ROW) // 2
        out_ = []
        for f in range(FRAMES):
            up = W_TOP - W_BOB[f]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            st_ = shifted(wa_staff[(dname, "attack", f)], up, 0, False) | wa_staff[(dname, f)]
            d_ = a_ != b_
            ys, xs = np.nonzero(b_ >= 0)
            out_.append(f"{f}:{int(d_[:mid + up].sum())}({int((d_ & ~st_)[:mid + up].sum())})/{int(d_[mid + up:].sum())} B{ys.max()}")
        print(f"[{UNIT}] {dname:>2} walk_attack vs the attack moved down by the bob, px differing above (of which not the "
              f"crozier) / below row {mid} (+bob), and the lowest row: " + "  ".join(out_))
if "--margins" in ARGV:
    for dname, _ in DIRS:
        for anim in ("attack", "death", "walk_attack"):
            if (dname, anim, 0) in cells:
                ms = []
                for f in range(FRAMES):
                    ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                    ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
                print(f"[{UNIT}] {dname} {anim} margins  " + "  ".join(ms))


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk", "walk_attack") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK and ("se", "idle", 0) in cells:      # where does the idle change without cause? (red, over frame 0)
    mark = np.zeros((CELL, CELL), dtype=bool)
    for a in range(FRAMES):
        b = (a + 1) % FRAMES
        d = cells[("se", "idle", a)] != cells[("se", "idle", b)]
        still = np.abs(refs[("se", "idle", a)] - refs[("se", "idle", b)]).max(-1) < 0.012
        mark |= d & ~grow(~still, N8)
    dbg = to_rgba(cells[("se", "idle", 0)])
    dbg[mark] = (255, 0, 0, 255)
    save_rgba(os.path.join(VIEWS, "flicker_idle_se.png"), big(flat(dbg[10:78, 8:72], BG_DARK), 6))
if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    outs = {dname: (lambda im: im)}
    for west, east in MIRROR.items():
        if east == dname:
            outs[west] = np.fliplr
    for dn, fn in outs.items():
        save_rgba(os.path.join(OUT, f"{UNIT}_{dn}.png"), fn(to_rgba(cells[(dname, "idle", 0)])))
        for a in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_{dn}_{a}.png"),
                      np.concatenate([fn(to_rgba(cells[(dname, a, f)])) for f in range(FRAMES)], 1))
        if "death" in done_anims:
            save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dn}.png"), fn(to_rgba(cells[(dname, "death", FRAMES - 1)])))
    for a in done_anims:   # review sheets: 2 rows of 4, 4x, on dark (the whole cell for the big moves)
        wide = a in ("attack", "death", "walk_attack")
        fr = [to_rgba(cells[(dname, a, f)])[(0 if wide else 12):78, (0 if wide else 6):(80 if wide else 74)] for f in range(FRAMES)]
        sheet = np.concatenate([np.concatenate([big(flat(c, BG_DARK if k == 0 or not wide else BG_SAND), 4) for c in fr[k:k + 4]], 1)
                                for k in (0, 4)], 0)
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"), sheet)

have = lambda d: (d, "idle", 0) in cells
still = lambda d: to_rgba(cells[(d, "idle", 0)])
if have("se") and have("ne"):
    cur = {d: load_rgba(os.path.join(PIX, f"{UNIT}_{d}.png")) for d in ("se", "ne")}
    row = [cur["se"], still("se"), cur["ne"], still("ne")]
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "compare.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 4) for c in row], 1) for bg in (BG_SAND, BG_DARK)], 0))
if have("s") and have("e") and have("n"):
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "ns_views.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("s", "e", "n")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if have("se"):
    BL = os.path.join(PIX, "blender")          # the reworked roster: mage, necromancer, the two healers, knight
    _sib = lambda u: None if u == UNIT else os.path.join(HERE, "out", u, f"{u}_se.png")     # the other healer, as last rendered
    names = [os.path.join(BL, "mage_se.png"), os.path.join(BL, "necromancer_se.png"), _sib("healer"), _sib("priest"),
             os.path.join(BL, "knight_se.png")]
    row = [still("se") if n is None else load_rgba(n) for n in names if n is None or os.path.exists(n)]
    crop = lambda c: c[10:78, 10:70]
    save_rgba(os.path.join(OUT, "lineup.png"),
              np.concatenate([np.concatenate([big(flat(crop(c), bg), 3) for c in row], 1) for bg in (BG_SAND, BG_DARK)]
                             + [np.concatenate([np.concatenate([flat(crop(c), bg) for c in row], 1) for bg in (BG_SAND, BG_DARK, BG_SAND)], 1)[:, :len(row) * 180]], 0))
    for d in [d for d, _ in DIRS if d in ("se", "ne")]:
        z = still(d)[14:76, 10:72]
        save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_SAND, BG_DARK)], 1))
    for nm_, ds_ in (("zoom_a", ("s", "se", "e")), ("zoom_b", ("ne", "n")), ("zoom_c", ("sw", "w", "nw"))):
        if all(have(d) for d in ds_):
            save_rgba(os.path.join(VIEWS, nm_ + ".png"),
                      np.concatenate([np.concatenate([big(flat(still(d)[16:76, 10:70], bg), 6) for d in ds_], 1)
                                      for bg in (BG_SAND, BG_DARK)], 0))
    stills = [still(d)[14:78, 8:72] for d, _ in DIRS]
    save_rgba(os.path.join(VIEWS, "stills.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))
    save_rgba(os.path.join(VIEWS, "stills_1x.png"),
              np.concatenate([np.concatenate([flat(c, bg) for c in stills], 1) for bg in (BG_SAND, BG_DARK)], 0))

if all(have(d) for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")):      # the eight stills, in compass order
    crop = lambda c: c[14:78, 8:72]
    save_rgba(os.path.join(OUT, "eight.png"),
              np.concatenate([np.concatenate([big(flat(crop(still(d)), bg), 4) for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")], 1)
                              for bg in (BG_DARK, BG_SAND)], 0))
if all((d, "death", FRAMES - 1) in cells for d in ("n", "ne", "e", "se", "s", "sw", "w", "nw")):      # the eight corpses
    crop = lambda c: c[30:78, 2:78]
    save_rgba(os.path.join(OUT, "corpses.png"),
              np.concatenate([np.concatenate([big(flat(crop(to_rgba(cells[(d, "death", FRAMES - 1)])), bg), 4) for d in ds_], 1)
                              for bg in (BG_DARK, BG_SAND) for ds_ in (("n", "ne", "e", "se"), ("s", "sw", "w", "nw"))], 0))

_wd = ("s", "se", "e", "n", "w")       # the attack strip directly above the walking blessing's, 3x, on dark
if all((d, a, 0) in cells for d in _wd for a in ("attack", "walk_attack")):
    save_rgba(os.path.join(OUT, "walk_attack_compare.png"),
              np.concatenate([big(flat(np.concatenate([to_rgba(cells[(d, a, f)]) for f in range(FRAMES)], 1), BG_DARK), 3)
                              for d in _wd for a in ("attack", "walk_attack")], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    curdir = os.path.join(OUT, "_current")
    os.makedirs(curdir, exist_ok=True)
    for d in ("se", "ne"):
        for a in ("walk", "attack"):
            save_rgba(os.path.join(curdir, f"{UNIT}_{d}_{a}.png"), load_rgba(os.path.join(PIX, f"{UNIT}_{d}_{a}.png")))
    jobs = [["node", os.path.join(HERE, "gif.cjs"), os.path.join(OUT, "preview.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
             "--bg=" + BG_DARK, curdir, OUT],
            ["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}",
             f"--cell={CELL}", "--scale=3", "--bg=" + BG_DARK, "--dirs=s,se,e,ne,n,nw,w,sw",
             "--anims=" + ",".join(done_anims), OUT]]
    for job in jobs:
        try:
            res = subprocess.run(job, capture_output=True, text=True, timeout=180)
            print(f"[{UNIT}]", (res.stdout or res.stderr).strip())
        except Exception as ex:
            print(f"[{UNIT}] gif failed:", ex)

if "--blend" in ARGV:      # the model itself, posed as the s still, for anyone who wants to open it in Blender
    bpy.ops.wm.read_factory_settings(use_empty=True)
    AY = AY_VIEW.get("s", AY)
    Wb = pose("idle", 0, 0)["W"]
    mats = {}
    for p in PARTS:
        me = bpy.data.meshes.new(p["name"])
        me.from_pydata(Wb[p["off"]:p["off"] + len(p["V"])].tolist(), [], p["F"].tolist())
        me.polygons.foreach_set("use_smooth", [p["smooth"]] * len(me.polygons))
        ramp = REGIONS[int(p["rf"][0])][1]
        if ramp not in mats:
            m = bpy.data.materials.new(ramp)
            m.diffuse_color = tuple((v / 255.0) ** 2.2 for v in hex_rgb(RAMPS[ramp][1])) + (1.0,)
            mats[ramp] = m
        me.materials.append(mats[ramp])
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(p["name"], me))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{UNIT}.blend"))
    print(f"[{UNIT}] wrote", os.path.join(OUT, f"{UNIT}.blend"))
print(f"[{UNIT}] done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
