"""The archer family -- ONE Blender-built, Blender-animated body for four units (archer, ranger,
hunter, mystic_archer), drawn as hard pixel art in the language of the game's pixel roster
(public/sprites/pixel). Same pipeline as ../rogues/rogue.py (this file began as a copy of it),
../mages/mage.py and ../necromancer/necromancer.py (style rules: ../necromancer/STYLE-NOTES.md).

  blender -b --factory-startup -P tools/blender-sprites/archers/archer.py -- --variant archer

  --variant archer | ranger | hunter | mystic_archer     (default archer)  ->  archers/out/<unit id>/

HOW THE FAMILY IS SPLIT
  archer.py             THE SHARED BODY: proportions, rig, poses, timing, ray caster, shading, output.
  variants/archer.py    the Archer's table and hooks. The other three inherit whatever they do not set.
  variants/<id>.py      one file a variant: palette, face, cloak / hood / robe shape, bow, quiver,
                        extra geometry, decals, and the hooks for ambient effect, attack and death flavour.
  SHARED.lock           a fingerprint of archer.py + variants/archer.py. A run with another fingerprint stops
                        before it writes anything. A change agreed for the whole family goes in with --relock.

THE SIZE is the family's, not a variant's: body_scale in variants/archer.py (px a model unit, the mean of the eight
views; 56.172 = the Rogue's and the Outlaw's body, ../rogues, whose skeleton this one is). Every variant is drawn at it,
so the four bodies are one size and only hoods and gear differ in height. Within a variant each view keeps the share
of that mean which makes all eight views the same height (seat). Things drawn in PIXELS do not grow with it and are
set for this size: the arrow's head and fletching (variants/archer.py), the Mystic's halo, the count of the Hunter's
fur locks. (body_scale=None is the old way -- each variant fitted to its own top_row -- and with the variant files of
that time, variants/*.before-resize.py, this file still reproduces the old, smaller sprites byte for byte.)

No window opens and nothing is rendered through EEVEE/Cycles: the model is posed in Blender, ray-cast
through the sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into region / normal / depth
buffers, and the picture is DECIDED per pixel -- which material, which of its three tones, outline,
overlap line, rim -- straight in palette colours.

The body: a hooded bowman on legs -- hood (an open face, or a face lost in its shadow), a short cowl over the
shoulders, tunic, belt, a strap across the chest, bracers, trousers and boots; a quiver on his back over the
RIGHT shoulder; and a BOW in his LEFT hand. EIGHT REAL VIEWS: one body, only the camera turns; nothing is
mirrored, so the bow is in his left hand in every view and the right hand draws.

THE HOLD is set once, in body space (CARRY): the bow upright in front of his left side, its upper limb tipped
forward, the right hand hanging free. Eight cameras look at that one pose. The bow is a thin stave in a plane:
a camera that looks along that plane sees a line, truly.

The attack (the game fires its own projectile on frame 3): 0 the carry | 1 the bow comes up, an arrow is on the
string, half drawn, the torso turning side-on | 2 full draw, the string hand under the chin | 3 THE RELEASE: the
arrow is gone, the string is straight, the string hand has flicked back, the bow hand kicks | 4, 5 the follow-through
held, the bow rocking forward | 6 coming down | 7 the carry. The aim is given in MODEL space: the arrow lies exactly
on his facing line (x = 0) in every view, so facing the camera or away from it the bow is edge-on and the arrow points
straight down or up the middle of the picture. The feet never move; nothing lunges, slides or steps.

The walking shot (walk_attack: the game draws it in place of the attack while he shoots ON THE MOVE, at the same frame
index, and may swap the two at any frame): the attack from the hips up, frame for frame, over the walk's legs. The
upper body is the attack's own picture, lowered by the walk's bob in whole pixels; only the legs, the feet and the
hems of what hangs are new. See THE WALKING SHOT below.

Death: he turns as he falls and comes to rest ACROSS the picture (LIE), the bow flat on the ground beside him.

Output (the game's contract): cell 80 x 80 RGBA, alpha 0 or 255, lowest pixel row 72 (anchor (40, 72)), no ground
shadow; <unit>_<dir>.png, <unit>_<dir>_{idle,walk,attack,death,walk_attack}.png (8 frames), <unit>_corpse_<dir>.png
for all eight dirs. Plus compare.png, eight.png, lineup.png, corpses.png, at_1x.png, all.gif and review sheets in _views/;
and for the family archers/out/family.png.

Options (after `--`):
  --variant <name>    which unit                    --dirs se,ne     only these directions
  --anims idle,walk   only these clips              --quick          stills only
  --ss 4              rays per pixel, each way      --no-gif         skip the gif
  --family            only rebuild archers/out/family.png from the rendered folders
  --out <dir>         another output folder         --no-cast        no cast shadows
  --relock            accept a change to archer.py / variants/archer.py (SHARED.lock) -- then re-render all four
  --dbg-px se,attack,4,33,35   print what won that pixel (region/group/depth) and its eight neighbours
(--dirs, --anims and --quick skip the roster-palette report, the sheets of all eight and the gif.)

Model axes: X = side (+X is his LEFT), -Y = front, Z = up. The right hand is -X.
"""

import hashlib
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
VAR_DIR = os.path.join(HERE, "variants")
VARIANT_NAME = arg("--variant", "archer")
BASE_NAME = "archer"
FAMILY = ["archer", "ranger", "hunter", "mystic_archer"]


def derive(base, over):
    """A copy of `base` with `over` laid on top, dictionaries merged key by key."""
    out = dict(base)
    for k, v in over.items():
        out[k] = derive(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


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


def grid(fn, nu, nv):
    """Open sheet fn(u, v) -> point."""
    verts = [tuple(fn(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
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


def mirrored(geo):
    return [(-x, y, z) for x, y, z in geo[0]], geo[1]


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
    """+pitch leans FORWARD (-Y), +roll tips the top towards +X, +yaw turns to his left."""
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


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


# ----------------------------------------------------------- the variants -----
# A variant file is plain Python run with this kit in its namespace; it must define VARIANT (a dict).
KIT = dict(math=math, np=np, hash1=hash1, ring=ring, loft=loft, catmull=catmull, tube=tube, superellipsoid=superellipsoid,
           band=band, grid=grid, sweep=sweep, plate=plate, moved=moved, merge=merge, mirrored=mirrored, rot=rot, unitv=unitv,
           xform=xform, ease=ease, lerp=lerp, derive=derive)
VAR_NS = []


def load_variant(name):
    path = os.path.join(VAR_DIR, name + ".py")
    if not os.path.exists(path):
        have = sorted(f[:-3] for f in os.listdir(VAR_DIR) if f.endswith(".py"))
        raise SystemExit(f"[archers] unknown --variant {name!r}: one of {', '.join(have)}")
    ns = dict(KIT)
    ns["__file__"] = path
    ns["__name__"] = "variant_" + name
    with open(path, encoding="utf-8") as fh:
        exec(compile(fh.read(), path, "exec"), ns)
    if not isinstance(ns.get("VARIANT"), dict):
        raise SystemExit(f"[archers] {path} must define VARIANT = dict(...)")
    VAR_NS.append(ns)
    return ns["VARIANT"]


BASE = load_variant(BASE_NAME)
V = BASE if VARIANT_NAME == BASE_NAME else derive(BASE, load_variant(VARIANT_NAME))
UNIT = V["unit"]
TAG = f"[{UNIT}]"


# ---- THE FAMILY'S LOCK. A fingerprint of the shared body (this file) and of the Archer's own variant file, which
# the other three inherit. It is kept in SHARED.lock; a run with a different fingerprint stops before it writes anything.
def shared_fingerprint():
    h = hashlib.sha1()
    for p in (os.path.abspath(__file__), os.path.join(VAR_DIR, BASE_NAME + ".py")):
        with open(p, encoding="utf-8") as fh:
            src = fh.read().replace("\r\n", "\n")
        h.update("\n".join(line.rstrip() for line in src.split("\n")).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()[:12]


LOCK = os.path.join(HERE, "SHARED.lock")
FINGERPRINT = shared_fingerprint()
if "--relock" in ARGV or not os.path.exists(LOCK):
    with open(LOCK, "w") as fh:
        fh.write(FINGERPRINT + "\n")
    print(f"[archers] SHARED.lock <- {FINGERPRINT} (re-render all four variants after a change to the shared part)")
elif open(LOCK).read().strip() != FINGERPRINT:
    raise SystemExit(f"[archers] STOP: the shared part of the family has changed (SHARED.lock {open(LOCK).read().strip()}, "
                     f"now {FINGERPRINT}).\n  The shared part is archer.py and variants/archer.py (the Archer, which the "
                     "other three inherit).\n  A variant builder edits only variants/<own id>.py: undo the other change.\n"
                     "  If the change is meant for the whole family: pass --relock once, then re-render all four variants.")
else:
    print(f"[archers] shared part unchanged ({FINGERPRINT})")

FAMILY_OUT = os.path.join(HERE, "out")
OUT = os.path.abspath(arg("--out", os.path.join(FAMILY_OUT, UNIT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
LINEUP = [os.path.abspath(os.path.join(HERE, "..", *p_)) for p_ in (       # the reworked units he stands beside (lineup.png)
    ("necromancer", "out", "necromancer_se.png"), ("orc", "true", "out", "orc_se.png"), ("mages", "out", "mage", "mage_se.png"),
    ("warlock", "out", "warlock_se.png"), ("knight2", "out_true", "knight_se.png"), ("rogues", "out", "rogue", "rogue_se.png"))]
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
QUICK = "--quick" in ARGV
DBG_PX = ARGV[ARGV.index("--dbg-px") + 1].split(",") if "--dbg-px" in ARGV else None
BG_SAND, BG_DARK = "b39a6e", "3a3a40"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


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


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(hex_rgb(bg), np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def family_sheet():
    """archers/out/family.png: the four units' se stills side by side at 4x, on dark and on sand.
    family_views.png: their se, ne, s and n stills at 4x; family_1x.png: the same at the size the game shows them."""
    rows = []
    for d in ("se", "ne", "s", "n"):
        cells_ = []
        for u in FAMILY:
            p = os.path.join(FAMILY_OUT, u, f"{u}_{d}.png")
            cells_.append(load_rgba(p)[6:78, 4:76] if os.path.exists(p) else np.zeros((72, 72, 4), np.uint8))
        rows.append(cells_)
    both = lambda k: np.concatenate([np.concatenate([np.concatenate([big(flat(c, bg), k) for c in r], 1) for r in rows], 0)
                                     for bg in (BG_DARK, BG_SAND)], 1)
    save_rgba(os.path.join(FAMILY_OUT, "family.png"),
              np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in rows[0]], 1) for bg in (BG_DARK, BG_SAND)], 0))
    save_rgba(os.path.join(FAMILY_OUT, "family_views.png"), both(4))
    save_rgba(os.path.join(FAMILY_OUT, "family_1x.png"), both(1))
    print("[archers] wrote", os.path.join(FAMILY_OUT, "family.png"))


if "--family" in ARGV:
    family_sheet()
    sys.exit(0)

os.makedirs(VIEWS, exist_ok=True)

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
TOP_ROW, BOT_ROW = int(V["top_row"]), 72   # the hood's point (outline row) and the feet, in every view
BODY_SCALE = float(V["body_scale"]) if V.get("body_scale") else None      # px a model unit, the mean of the eight views (see seat)
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)  # measured off the roster (halo, hat brims): 20-30 deg
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
MIRROR = {}                # all eight are rendered: a mirrored view would swap his hands
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death", "walk_attack"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
# The camera never moves; the figure turns under it, so light is screen-locked:
KEY = np.array([-0.55, -0.42, 0.72]); KEY /= np.linalg.norm(KEY)   # key: upper left, a little in front
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)     # back-light: from behind, on the right

# ------------------------------------------------------------------ palette ---
# Every colour comes from the variant's table; nothing else can reach a cell.
PAL = []


def ci(h):
    h = h.lstrip("#").lower()
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


_FALLBACK = {"hood": "cloak", "mantle": "cloak", "sleeve": "tunic", "coat": "cloak", "trim": "cloak", "bracer": "leather",
             "face": "skin", "quiver": "leather", "bowgrip": "leather", "bownock": "wood", "fletch": "metal", "arrowhead": "metal",
             "lip": "hood", "skirt": "tunic"}
RAMPS = {}
for _k, _v in V["ramps"].items():
    if _v is not None:
        RAMPS[_k] = tuple(_v)
for _k, _v in V["ramps"].items():
    if _v is None:
        RAMPS[_k] = RAMPS[_FALLBACK[_k]]
C_OUT = ci(V["outline"])
C_LINE = ci(V["line"])
C_FX = [-1] + [ci(V["fx"][k]) for k in ("dim2", "dim", "outer", "mid", "core")]     # by FX tone

# regions: what a pixel can be. (name, ramp, weight when voting for a pixel, t0, t1 = tone thresholds on N.L, rim?)
REGIONS = [
    ("cloak", "cloak", 1.0, 0.10, 0.66, True),
    ("fold", "cloak", 1.5, 9.0, 9.0, False),          # a fold's line: the cloak's shadow tone
    ("hood", "hood", 1.0, 0.05, 0.64, True),
    ("lip", "lip", 1.0, -0.30, 0.40, True),
    ("mantle", "mantle", 1.0, 0.00, 0.60, True),
    ("trim", "trim", 1.3, -0.30, 0.50, False),
    ("coat", "coat", 1.0, 0.10, 0.66, True),
    ("inside", "inside", 0.8, 0.62, 9.0, False),      # its base tone only where it lies open under the sky (a corpse)
    ("void", "void", 0.9, 0.0, 9.0, False),
    ("face", "face", 1.1, 0.00, 0.80, False),         # the face in an open hood
    ("hair", "hair", 1.2, 0.10, 9.0, False),
    ("skin", "skin", 1.0, 0.05, 0.74, False),
    ("tunic", "tunic", 1.0, 0.05, 0.78, False),
    ("skirt", "skirt", 1.0, 0.05, 0.78, False),
    ("sleeve", "sleeve", 1.0, 0.05, 0.76, False),
    ("trouser", "trouser", 1.0, 0.10, 0.80, False),
    ("leather", "leather", 1.2, 0.00, 0.74, False),
    ("strap", "leather", 1.4, -0.25, 0.60, False),
    ("bracer", "bracer", 1.1, 0.00, 0.76, False),
    ("boot", "boot", 1.0, 0.05, 0.76, False),
    ("cuff", "boot", 1.1, -0.60, 0.10, False),
    ("sole", "boot", 1.0, 9.0, 9.0, False),
    ("glove", "glove", 1.5, -0.10, 0.70, False),
    ("metal", "metal", 1.6, -0.10, 0.50, False),
    ("wood", "wood", 1.6, -0.25, 0.45, False),        # the bow's stave
    ("bowgrip", "bowgrip", 1.6, -0.10, 0.60, False),  # ... its wrapped grip
    ("bownock", "bownock", 1.6, -0.25, 0.45, False),  # ... its tips
    ("quiver", "quiver", 1.2, 0.00, 0.70, False),
    ("fletch", "fletch", 1.5, -0.20, 0.40, False),    # the feathers: in the quiver and on the arrow
    ("shaft", "shaft", 1.5, -9.0, 9.0, False),        # the arrow on the string (stamped: one tone)
    ("arrowhead", "arrowhead", 1.6, -9.0, -9.0, False),
] + list(V["regions"])
RI = {r[0]: i for i, r in enumerate(REGIONS)}
NREG = len(REGIONS)
REG_W = np.array([r[2] for r in REGIONS])
REG_T0 = np.array([r[3] for r in REGIONS], dtype=float)
REG_T1 = np.array([r[4] for r in REGIONS], dtype=float)
REG_RIM = np.array([r[5] for r in REGIONS])
REG_COL = np.array([[ci(c) for c in RAMPS[r[1]]] for r in REGIONS])   # (NREG, 4)
FLAT = np.array([len(set(RAMPS[r[1]])) == 1 for r in REGIONS])
CLOTH = np.array([r[0] in ("cloak", "fold", "hood", "mantle", "coat", "tunic", "skirt", "sleeve", "trouser", "trim", "lip") for r in REGIONS])
EDGED = np.array([r[0] in ("cloak", "hood", "mantle", "coat") for r in REGIONS])      # dark cloth that keeps a lit contour
_EY = V["eyes"] or dict(col="000000", out="000000", dim="000000", hot=("000000", "000000"), off=True)
if not _EY.get("off"):
    C_EYE, C_EYE_OUT, C_EYE_DIM = ci(_EY["col"]), ci(_EY["out"]), ci(_EY["dim"])
    C_EYE_HOT = [ci(c) for c in _EY["hot"]]
C_STRING = ci(V["bow"]["string"])


def colour_of(spec):
    """A colour named in a variant table: "rrggbb", (ramp, tone) or ("fx", name)."""
    if isinstance(spec, str):
        return ci(spec)
    if spec[0] == "fx":
        return ci(V["fx"][spec[1]])
    return ci(RAMPS[spec[0]][spec[1]])


# ------------------------------------------------------------------- parts ----
PARTS = []       # dict(name, V rest (N,3), F tris (M,3), rf, rb (region per tri: front / back face), group, smooth, caster, m)
GROUPS = ["", "pelvis", "torso", "head", "cloak", "mantle", "coat",
          "arm_ru", "arm_rf", "hand_r", "arm_lu", "arm_lf", "hand_l",
          "thigh_r", "shin_r", "foot_r", "thigh_l", "shin_l", "foot_l", "bow", "quiver", "arrow", "face", "extra"]


def part(name, geo, front, back=None, group="torso", smooth=True, caster=False, center=None, m=None):
    Vv = np.array(geo[0], dtype=float)
    tris = []
    for f in geo[1]:
        if len(f) == 3:
            tris.append(f)
        else:
            tris.append((f[0], f[1], f[2]))
            tris.append((f[0], f[2], f[3]))
    F = np.array(tris, dtype=np.int64)
    # outward winding: away from `center` (a point, a function of the face centre, or None = the part's centroid)
    n = np.cross(Vv[F[:, 1]] - Vv[F[:, 0]], Vv[F[:, 2]] - Vv[F[:, 0]])
    fc = Vv[F].mean(1)
    if callable(center):
        c = np.array([center(p) for p in fc])
    else:
        c = Vv.mean(0) if center is None else np.array(center, dtype=float)
    flip = (n * (fc - c)).sum(1) < 0
    F[flip] = F[flip][:, ::-1]
    rf = np.full(len(F), RI[front]) if isinstance(front, str) else np.array([RI[x] for x in front])
    rb = rf.copy() if back is None else np.full(len(F), RI[back])
    p = dict(name=name, V=Vv, F=F, rf=rf, rb=rb, group=GROUPS.index(group), smooth=smooth, caster=caster, m=m or name)
    PARTS.append(p)
    return p


def axis_center(p):
    return (0.0, 0.0, p[2])


# --- proportions: the roster's build (a big hood, about three and a half heads tall), on legs.
Z_HIP, Z_WAIST = 0.430, 0.498
HUNCH = 2.5                               # degrees the torso leans forward at rest: a bowman stands upright
NECK = np.array([0.0, -0.008, 0.730])     # the head's pivot, torso space
SHO = np.array([0.148, 0.000, 0.674])     # left shoulder (+X), torso space; the right one is mirrored
HIP = np.array([0.074, 0.0, Z_HIP])       # left hip, pelvis space
UA, FA, FIST = 0.140, 0.126, 0.034        # upper arm, forearm, wrist -> the fist's centre
TH, SH = 0.195, 0.182                     # thigh, shin
ANKLE = np.array([0.0, 0.024, 0.066])     # the ankle, in the foot's own frame

# ---- torso (the tunic), hips, the tunic's skirt, belt
part("torso", tube([(0.482, 0.102, 0.084), (0.528, 0.102, 0.084), (0.584, 0.118, 0.092, 0.0, -0.004),
                    (0.640, 0.134, 0.098, 0.0, -0.006), (0.686, 0.118, 0.088), (0.726, 0.060, 0.058)], seg=24), "tunic",
     group="torso", m="B")
part("hips", superellipsoid(0.206, 0.162, 0.130, c=(0.0, 0.0, 0.434)), "trouser", group="pelvis", m="P")
SK_TOP = 0.492


def tunic_fn(u, v):
    a = 2 * math.pi * u
    hem = 0.366 + 0.016 * hash1(int(u * 14))
    z = SK_TOP - (SK_TOP - hem) * v
    return ((0.108 + 0.034 * v) * math.sin(a), -(0.088 + 0.030 * v) * math.cos(a), z)


part("tunic_skirt", band(tunic_fn, 28, 4), "skirt", "inside", group="pelvis", center=axis_center, m="P")
part("belt", tube([(0.478, 0.111, 0.093), (0.496, 0.117, 0.098), (0.514, 0.111, 0.093)], seg=24, sub=1, caps=(False, False)),
     "leather", group="pelvis", center=axis_center, m="P")
if V["belt"].get("pouch"):
    part("pouch", superellipsoid(0.066, 0.052, 0.074, 0.8, 0.8, U=10, V=6, c=(0.102, -0.066, 0.450)), "leather", group="pelvis", m="P")

# ---- the hood (origin = the neck pivot): a deep cowl lofted back to front, its crown drawn up into a point
HOOD_SEG = 28
HOOD_CZ = 0.104
_HD = V["hood"]
_HOOD_BASE = [  # y, rx / w, rz / h, dz, shear (top forward), peak share
    (0.150, 0.18, 0.18, -0.030, 0.0, 0.00),      # the nape
    (0.130, 0.60, 0.58, -0.012, 0.0, 0.12),
    (0.085, 0.88, 0.86, 0.000, 0.0, 0.55),
    (0.020, 1.00, 0.98, 0.004, 0.0, 1.00),       # the point
    (-0.045, 1.03, 1.00, 0.002, 0.0, 0.50),
    (-0.105, 1.00, 1.00, -0.002, -0.05, 0.25),
    (-0.145, 0.94, 0.97, -0.006, -0.08, 0.18),   # the lip's outer edge
    (-0.149, 0.79, 0.82, -0.008, -0.08, 0.14),   # ... its inner edge: the band that catches the light
]


def hood_rings():
    if _HD.get("rings"):
        return [tuple(r) for r in _HD["rings"]]
    ys = [r[0] for r in _HOOD_BASE][::-1]
    pk = [r[5] for r in _HOOD_BASE][::-1]
    out = []
    for y, fx_, fz, dz, sh, _ in _HOOD_BASE:
        share = float(np.interp(y - _HD.get("peak_y", 0.0), ys, pk))
        out.append((y * _HD["depth"], _HD["w"] * fx_, _HD["h"] * fz, HOOD_CZ + dz, sh, _HD["peak"] * share))
    return out


_HOOD = hood_rings()
_HOLLOW = [_HOOD[-1], (_HOOD[-1][0] + 0.070, _HOOD[-1][1] * 0.96, _HOOD[-1][2] * 0.97, HOOD_CZ, 0.0, 0.010),
           (0.030, _HOOD[-1][1] * 0.62, _HOOD[-1][2] * 0.62, HOOD_CZ, 0.0, 0.0)]


def _hood_ring(y, rx, rz, cz, sh, pk):
    out = []
    for i in range(HOOD_SEG):
        a = 2 * math.pi * i / HOOD_SEG
        x, z = rx * math.sin(a), rz * math.cos(a)
        if z < 0:
            z *= 0.90
        else:
            z += pk * (1.0 - abs(math.sin(a))) ** 2.1       # a tip drawn up out of the arch: the ridge of the point
        out.append((x, y - sh * z, cz + z))
    return out


P_HOOD = part("hood", loft([_hood_ring(*r) for r in _HOOD], caps=(True, False)), "hood", "void", group="head", caster=True,
              center=lambda p: (0.0, min(p[1], _HOOD[2][0]), float(np.interp(min(p[1], _HOOD[2][0]), [r[0] for r in _HOOD][::-1], [r[3] for r in _HOOD][::-1]))), m="H")
_lip = (P_HOOD["F"].min(1) // HOOD_SEG) == len(_HOOD) - 2
_Vh, _Fh = P_HOOD["V"], P_HOOD["F"]
_nh = np.cross(_Vh[_Fh[:, 1]] - _Vh[_Fh[:, 0]], _Vh[_Fh[:, 2]] - _Vh[_Fh[:, 0]])
_fl = _lip & (_nh[:, 1] > 0)
_Fh[_fl] = _Fh[_fl][:, ::-1]
if _HD.get("lip", True):
    P_HOOD["rf"][_lip] = RI["lip"]
part("hollow", loft([_hood_ring(*r) for r in _HOLLOW], caps=(False, True)), "void", "void", group="head", m="H")
def in_opening(p, k=0.96, kf=1.12):
    """The fringe in front of the hood's edge stays as it is; whatever lies behind the edge keeps inside the opening and in the
    front half of the head (it used to come through the hood's back as dots and through its side as a dash)."""
    ly, rx, rz, cz, _, _ = _HOOD[-1]
    x, y, z = p[0], min(p[1], 0.0), p[2] - cz
    r = math.hypot(x / rx, z / (rz if z > 0 else rz * 0.90))
    k = kf if y < ly else k
    s = min(1.0, k / r) if r > 0 else 1.0
    return (x * s, y, cz + z * s)


# ---- the face in an open hood (the variants whose face is not lost in the hood's shadow), and a fringe of hair
_FC = V["face"]
if _FC:
    _fc = _FC.get("c", (0.0, -0.046, HOOD_CZ - 0.012))
    _fs = _FC.get("size", (1.39 * _HD["w"], 1.45 * _HD["w"], 1.59 * _HD["h"]))
    part("face", superellipsoid(_fs[0], _fs[1], _fs[2], 0.9, 0.9, U=16, V=10, c=_fc), "face", group="face", m="H")
    if _FC.get("hair"):          # a fringe under the hood's brim: (how far down the face it comes, how far it stands out)
        _hz, _hy = _FC["hair"]
        _hv, _hf = superellipsoid(_fs[0] * 1.05, _fs[1] * 0.96, _fs[2] * _hz, 0.9, 0.9, U=16, V=8,
                                  c=(_fc[0], _fc[1] + _hy, _fc[2] + _fs[2] * (0.5 - _hz * 0.42)))
        part("hair", ([in_opening(p) for p in _hv], _hf), "hair", group="face", m="H")
_EYE_Y = (_fc[1] - 0.46 * _fs[1]) if _FC else _HOOD[-1][0] + 0.026      # on the face's own front; or back in the hood's dark
EYES = [np.array([sx * 0.032, _EYE_Y, HOOD_CZ + (_FC.get("eye_z", 0.0) if _FC else -0.004)]) for sx in (1.0, -1.0)]      # his left eye, his right eye (head space)

# ---- the mantle: a short ragged cape over the shoulders, open in a V at the throat
_MA = V["mantle"]
MA_TOP = 0.734
MA_NU, MA_NV = 64, 6


def _ang(a):
    return (math.degrees(a) + 180.0) % 360.0 - 180.0


def mantle_drop(a):
    d = _ang(a)
    back = math.exp(-(((180.0 - abs(d)) / 62.0) ** 2))
    front = math.exp(-((d / 34.0) ** 2))
    k = int(((d + 180.0) / 360.0) * _MA["teeth"] + 0.5)
    tooth = abs((((d + 180.0) / 360.0) * _MA["teeth"] + 0.5) % 1.0 - 0.5) * 2.0
    rag = _MA["rag"] * (1.0 - tooth) * (0.4 + 0.6 * hash1(k + 3))
    return max((_MA["drop"] + _MA["back"] * back) * (1.0 - 0.80 * front) + _MA["front"] * front - rag, 0.02)


_MA_MAX = _MA["drop"] + _MA["back"]


def mantle_fn(u, v):
    a = 2 * math.pi * u
    dr = mantle_drop(a)
    z = MA_TOP - dr * v ** 1.25
    s = math.sin(min(v, 1.0) * math.pi / 2) ** 0.8 * min(dr / _MA["drop"], 1.0) ** 0.7
    rx = 0.104 + (_MA["r"][0] - 0.104) * s
    ry = 0.090 + (_MA["r"][1] - 0.090) * s
    return (rx * math.sin(a), -ry * math.cos(a) + 0.004, z)


if _MA.get("on", True):
    part("mantle", band(mantle_fn, MA_NU, MA_NV), "mantle", "inside", group="mantle", center=axis_center, m="B", caster=True)

# ---- the cloak: a sheet from under the hood, round the back and both arms, open in front; a worn hem.
# Its vertices are computed every frame (cloak_shape): it opens, flares, sways and spreads.
_CL = V["cloak"]
CL_NU, CL_NV = 60, 12
CL_U = np.array([i / CL_NU for _ in range(CL_NV + 1) for i in range(CL_NU + 1)])
CL_V = np.array([j / CL_NV for j in range(CL_NV + 1) for _ in range(CL_NU + 1)])


def hem_np(d, cfg):
    """The hem's height at d degrees round from the front (numpy)."""
    d = (np.asarray(d, dtype=float) + 180.0) % 360.0 - 180.0
    back = np.exp(-(((180.0 - np.abs(d)) / 70.0) ** 2))
    z = cfg["hem"] - cfg.get("back_drop", 0.0) * back + 0.010 * np.sin(d * 0.21 + 1.3)
    for c, w, dep in cfg.get("notches", []):
        dd = np.abs((d - c + 180.0) % 360.0 - 180.0)
        z = np.maximum(z, cfg["hem"] + dep * np.maximum(0.0, 1.0 - dd / w))
    return z


def cloak_shape(c_open=0.0, flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, spread=0.0, flat=0.0):
    """The cloak's vertices, torso rest space. c_open: degrees the front edges are thrown back; flare: the hem's
    radius grows by this share; sway: the hem's shift (x, y); flap: a ripple running round the hem; spread: it
    lies open (death); flat: > 0 it lies flat UNDER him (on his back), < 0 it lies OVER him (on his face)."""
    op0 = _CL["open"]
    d0 = op0 + CL_U * (360.0 - 2 * op0)                    # where the cloth is in the rest pose (decals, the hem's cut)
    op = min(op0 + c_open, 170.0)
    d = op + CL_U * (360.0 - 2 * op)
    a = np.radians(d)
    v = CL_V
    hem = hem_np(d0, _CL)
    z = _CL["top"] - (_CL["top"] - hem) * v
    vs = [0.0, 0.16, 1.0]
    k = 1.0 + flare * v ** 1.6 + 0.45 * spread * v
    rx = np.interp(v, vs, [_CL["r_top"][0], _CL["r_sho"][0], _CL["r_hem"][0]]) * k
    ry = np.interp(v, vs, [_CL["r_top"][1], _CL["r_sho"][1], _CL["r_hem"][1]]) * k
    nf, af = _CL["folds"]
    fold = 1.0 + af * v ** 1.3 * np.cos(nf * np.radians(d0) + 0.6) + 0.4 * af * v * np.cos((nf + 4) * np.radians(d0) + 2.0)
    if flap:
        z = z + flap * v ** 2.0 * np.sin(3 * np.radians(d0) + ph)
        fold = fold + 0.8 * flap * v ** 2.0 * np.cos(4 * np.radians(d0) - ph)
    x = rx * fold * np.sin(a) + sway[0] * v ** 1.6
    y = -ry * fold * np.cos(a) + 0.006 + sway[1] * v ** 1.6
    if flat:
        w_ = abs(flat) * np.clip(v / 0.25, 0.0, 1.0)
        rip = 0.012 * np.cos(nf * np.radians(d0) + 0.6) * v
        lay = np.clip(y, 0.060 if flat > 0 else -0.085, 0.098 if flat > 0 else 0.128) + rip      # the ground under his back / his own back
        y = y * (1.0 - w_) + lay * w_
    return np.stack([x, y, z], 1)


_cl_faces = grid(lambda u, v: (0.0, 0.0, 0.0), CL_NU, CL_NV)[1]
if _CL.get("on", True):
    P_CLOAK = part("cloak", (cloak_shape().tolist(), _cl_faces), "cloak", "inside", group="cloak", center=axis_center, m="cloak",
                   caster=True)
else:
    P_CLOAK = None

# ---- a coat's skirt (the variants that wear one): from the belt down, open in front
_CO = V["coat"]
CO_NU, CO_NV = 48, 8
if _CO:
    CO_U = np.array([i / CO_NU for _ in range(CO_NV + 1) for i in range(CO_NU + 1)])
    CO_V = np.array([j / CO_NV for j in range(CO_NV + 1) for _ in range(CO_NU + 1)])


def coat_shape(flare=0.0, sway=(0.0, 0.0), flap=0.0, ph=0.0, spread=0.0):
    op0 = _CO.get("open", 24.0)
    d0 = op0 + CO_U * (360.0 - 2 * op0)
    a = np.radians(d0)
    v = CO_V
    hem = hem_np(d0, _CO)
    z = SK_TOP + 0.012 - (SK_TOP + 0.012 - hem) * v
    k = 1.0 + flare * v ** 1.5 + 0.35 * spread * v
    rx = (0.118 + (_CO["r"][0] - 0.118) * v ** 0.9) * k
    ry = (0.098 + (_CO["r"][1] - 0.098) * v ** 0.9) * k
    fold = 1.0 + 0.045 * v * np.cos(6 * a + 0.9)
    if flap:
        z = z + flap * v ** 2.0 * np.sin(2 * a + ph)
    return np.stack([rx * fold * np.sin(a) + sway[0] * v ** 1.5, -ry * fold * np.cos(a) + sway[1] * v ** 1.5, z], 1)


if _CO:
    P_COAT = part("coat", (coat_shape().tolist(), grid(lambda u, v: (0.0, 0.0, 0.0), CO_NU, CO_NV)[1]), "coat", "inside",
                  group="coat", center=axis_center, m="coat", caster=True)
else:
    P_COAT = None

# ---- arms (built hanging down -Z from the joint): sleeve, bracer, glove
_ua = tube([(0.020, 0.038, 0.038), (0.0, 0.047, 0.049), (-0.070, 0.043, 0.045), (-UA, 0.039, 0.041)], seg=12)
_fa = tube([(0.012, 0.039, 0.041), (-0.040, 0.044, 0.046), (-0.090, 0.039, 0.041), (-FA, 0.035, 0.037)], seg=12)
_fist = superellipsoid(0.074, 0.080, 0.076, 0.8, 0.8, U=10, V=6, c=(0.0, 0.0, -FA - FIST))
for _n in ("r", "l"):
    part(f"ua_{_n}", _ua, "sleeve", group=f"arm_{_n}u")
    part(f"fa_{_n}", _fa, "bracer", group=f"arm_{_n}f")
    part(f"fist_{_n}", _fist, "glove", group=f"hand_{_n}", m=f"fa_{_n}")

# ---- legs: trousers, boots
_th = tube([(0.030, 0.050, 0.054), (0.0, 0.060, 0.066), (-0.080, 0.054, 0.060), (-TH, 0.047, 0.051)], seg=12)
_sh = tube([(0.020, 0.049, 0.053), (-0.040, 0.053, 0.059), (-0.110, 0.046, 0.050), (-SH, 0.042, 0.046)], seg=12)
_boot = superellipsoid(0.096, 0.158, 0.086, 0.75, 0.85, U=12, V=6, c=(0.0, -0.022, 0.043))
for _n in ("r", "l"):
    part(f"th_{_n}", _th, "trouser", group=f"thigh_{_n}")
    part(f"sh_{_n}", _sh, "boot", group=f"shin_{_n}")
    part(f"foot_{_n}", _boot, "boot", group=f"foot_{_n}")

# ---- THE BOW (its own space: origin = the grip, +Z up the stave, the belly towards -Y, the string towards +Y; it lies
# in its YZ plane). The stave is a swept tube whose vertices are recomputed every frame (bow_shape): drawn, the limbs
# bend back and the tips come together. Region by the height along the stave: grip, wood, nocks.
_BW = V["bow"]
BOW_L = _BW["len"]                             # half the bow's length
BOW_NS = 21                                    # sections a limb
BOW_SEG = 8
DRAW_LEN = 0.29                                # grip -> the string hand at full draw
BOW_T = np.array([-1.0 + i / BOW_NS for i in range(2 * BOW_NS + 1)])      # -1 (lower tip) .. 0 (grip) .. 1 (upper tip)


def _bow_axis(draw=0.0):
    """The stave's centre line -> (n, 3) points, bow space."""
    t = np.abs(BOW_T)
    prof = np.array(_BW["profile"], dtype=float)          # (t, how far BACK of the grip the stave is there)
    back = np.interp(t, prof[:, 0], prof[:, 1]) * _BW.get("depth", 1.0)
    back = back + draw * _BW.get("flex", 0.060) * np.clip((t - 0.12) / 0.88, 0.0, 1.0) ** 1.6
    z = np.sign(BOW_T) * BOW_L * t * (1.0 - draw * 0.070 * t)
    return np.stack([np.zeros(len(t)), back, z], 1)


def _bow_radius(t):
    t = abs(t)
    r0, r1 = _BW["r"]
    return (r0 + (r1 - r0) * t ** 0.9) * (1.0 + _BW.get("grip_fat", 0.22) * max(0.0, 1.0 - t / 0.11))


def bow_shape(draw=0.0):
    ax = _bow_axis(draw)
    V_, n = [], len(ax)
    for i in range(n):
        tg = ax[min(i + 1, n - 1)] - ax[max(i - 1, 0)]
        tg = tg / np.linalg.norm(tg)
        nb = np.array([0.0, tg[2], -tg[1]])                 # in the bow's plane, across the stave
        r = _bow_radius(BOW_T[i])
        for k in range(BOW_SEG):
            a = 2 * math.pi * k / BOW_SEG
            V_.append(ax[i] + np.array([1.0, 0, 0]) * (r * _BW.get("flat", 0.85) * math.cos(a)) + nb * (r * math.sin(a)))
    V_.append(ax[0])
    V_.append(ax[-1])
    return np.array(V_)


def _bow_faces():
    n = 2 * BOW_NS + 1
    F = []
    for j in range(n - 1):
        for i in range(BOW_SEG):
            a, b = j * BOW_SEG + i, j * BOW_SEG + (i + 1) % BOW_SEG
            F.append((a, b, b + BOW_SEG, a + BOW_SEG))
    c0, c1 = n * BOW_SEG, n * BOW_SEG + 1
    for i in range(BOW_SEG):
        F.append((c0, (i + 1) % BOW_SEG, i))
        F.append((c1, (n - 1) * BOW_SEG + i, (n - 1) * BOW_SEG + (i + 1) % BOW_SEG))
    return F


P_BOW = part("bow", (bow_shape().tolist(), _bow_faces()), "wood", group="bow", m="bow",
             center=lambda p: tuple(_bow_axis()[int(np.argmin(np.abs(_bow_axis()[:, 2] - p[2])))]))
BOW_REST = P_BOW["V"].copy()


def bow_ends(draw=0.0):
    """-> the two string nocks (upper, lower) and the string's middle at rest, bow space."""
    ax = _bow_axis(draw)
    return ax[-2], ax[1]


# ---- the quiver: on his back, slanted, its mouth above the RIGHT shoulder where the string hand reaches it
_QV = V["quiver"]
if _QV and _QV.get("on", True):
    _qa, _qb = np.array(_QV["foot"], dtype=float), np.array(_QV["mouth"], dtype=float)
    _qd = unitv(_qb - _qa)
    _qM = T(_qa) @ R4(aim((0, 0, 1), (0, 1, 0), _qd, (0, 1, 0)))
    _ql = float(np.linalg.norm(_qb - _qa))
    _qr = _QV.get("r", 0.044)
    part("quiver", moved(tube([(0.0, _qr * 0.80, _qr * 0.70), (_ql * 0.5, _qr * 0.95, _qr * 0.80), (_ql, _qr, _qr * 0.86)], seg=12, sub=2),
                         M=_qM[:3, :3], x=_qa[0], y=_qa[1], z=_qa[2]), "quiver", group="quiver", m="B")
    for _i, (_dx, _dy, _dl) in enumerate(_QV.get("arrows", ((-0.016, 0.010, 0.070), (0.018, 0.004, 0.058), (0.0, -0.016, 0.082)))):
        _f = superellipsoid(0.034, 0.030, 0.062, 0.7, 0.7, U=8, V=6, c=(_dx, _dy, _ql + _dl - 0.020))
        part(f"qfletch{_i}", moved(_f, M=_qM[:3, :3], x=_qa[0], y=_qa[1], z=_qa[2]), "fletch", group="quiver", m="B")

# ---- whatever the variant adds
_FOLLOW = {"pelvis": ("pelvis", "P"), "torso": ("torso", "B"), "head": ("head", "H"), "bow": ("bow", "bow"), "halo": ("extra", "halo")}
if V["extra_parts"]:
    for _name, _geo, _region, _follow in V["extra_parts"]():
        part(_name, _geo, _region, group="bow" if _follow == "bow" else "extra", m=_FOLLOW[_follow][1])

PN = {p["name"]: i for i, p in enumerate(PARTS)}
HEAD_PARTS = ("hood",)
G_BOW, G_ARROW = GROUPS.index("bow"), GROUPS.index("arrow")
G_HEAD = GROUPS.index("head")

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
TP_NAME = np.array([p["name"] for p in PARTS])


def sl(name):
    p = PARTS[PN[name]]
    return slice(p["off"], p["off"] + len(p["V"]))


def decals(pidx, rest, reg):
    """Marks painted in rest space: region overrides for the hit points of one frame."""
    reg = reg.copy()
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    names = TP_NAME[pidx]
    ax = np.abs(x)
    tun = (names == "torso") & (reg == RI["tunic"])
    for st in V["straps"]:           # each: dict(slope, z, w[, region]) -- a band across the chest and the back
        reg[tun & (np.abs(z - (st["z"] + st["slope"] * x)) < st["w"] / 2)] = RI[st.get("region", "strap")]
    if (names == "bow").any():       # the bow: a wrapped grip, the nocks at the tips
        bw = names == "bow"
        tz = np.abs(z) / BOW_L
        reg[bw & (tz < _BW.get("grip_len", 0.10))] = RI["bowgrip"]
        reg[bw & (tz > _BW.get("nock_from", 0.90))] = RI["bownock"]
    reg[(names == "belt") & (y < 0) & (ax < V["belt"]["buckle"])] = RI["metal"]
    for n_ in ("l", "r"):
        reg[(names == f"sh_{n_}") & (z > -V["boots"]["cuff"])] = RI["cuff"]
        reg[(names == f"foot_{n_}") & (z < 0.016)] = RI["sole"]
    if P_CLOAK is not None:      # the cloak's folds: a dark line down each valley, each from its own height
        cl = (names == "cloak") & (reg == RI["cloak"])
        d = np.degrees(np.arctan2(x, -(y - 0.006)))
        hz = hem_np(d, _CL)
        vv = (_CL["top"] - z) / np.maximum(_CL["top"] - hz, 1e-6)
        nf = _CL["folds"][0]
        phs = (nf * d + math.degrees(0.6)) % 360.0
        kk = np.floor((nf * d + math.degrees(0.6)) / 360.0).astype(int)
        hh = np.array([hash1(int(k_) + 11) for k_ in kk.tolist()]) if len(kk) else np.zeros(0)
        v0 = 0.20 + 0.38 * hh
        v1 = np.where(hh > 0.72, 0.80, 2.0)
        reg[cl & (np.abs(phs - 180.0) / nf < _CL.get("fold_w", 1.9)) & (vv > v0) & (vv < v1)] = RI["fold"]
    if P_CLOAK is not None and _CL.get("trim", 0.0) > 0 and V["ramps"].get("trim"):
        d = np.degrees(np.arctan2(x, -y))
        hz = hem_np(d, _CL)
        reg[(names == "cloak") & (reg == RI["cloak"]) & (z < hz + _CL["trim"])] = RI["trim"]
    if _MA.get("on", True) and _MA.get("trim", 0.0) > 0 and V["ramps"].get("trim"):
        a = np.arctan2(x, -(y - 0.004))
        dr = np.array([mantle_drop(a_) for a_ in a.tolist()]) if len(a) else np.zeros(0)
        reg[(names == "mantle") & (reg == RI["mantle"]) & (z < MA_TOP - dr + _MA["trim"])] = RI["trim"]
    if P_COAT is not None and _CO.get("trim", 0.0) > 0 and V["ramps"].get("trim"):
        d = np.degrees(np.arctan2(x, -y))
        hz = hem_np(d, _CO)
        op = _CO.get("open", 24.0)
        reg[(names == "coat") & (reg == RI["coat"]) & ((z < hz + _CO["trim"]) | (np.abs(d) < op + 9.0))] = RI["trim"]
    if V["decals"]:
        reg = V["decals"](names, rest, reg)
    return reg


# the projection; S_PX and AY are fitted per view (seat), once the model can be posed
S_PX, AY = 50.0, 66.0
PXZ = 1.0 / (S_PX * math.cos(ELEV))               # one sprite pixel of height, in model units


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def px_up(n):
    """n sprite pixels of height, as a model z offset."""
    return n * PXZ


# -------------------------------------------------------------------- poses ---
def cam_dir(view_deg):
    """Towards the camera, in model space."""
    return rot("z", -view_deg) @ VIEW


def right_dir(view_deg):
    """The picture's right, in model space."""
    return rot("z", -view_deg) @ np.array([1.0, 0.0, 0.0])


def _orth(U, F):
    """-> unit U, and F made square to it."""
    U = unitv(U)
    F = np.array(F, dtype=float)
    return U, unitv(F - U * float(F @ U))


def _tilt(U, F, deg):
    """The bow rocked in its own plane: + tips the upper limb towards the belly's side (forward)."""
    a = math.radians(deg)
    return U * math.cos(a) + F * math.sin(a), F * math.cos(a) - U * math.sin(a)


# ---- THE HOLD. Set ONCE, in body space, and seen by all eight cameras: nothing here is keyed by the view.
# He stands READY: half side-on (the bow shoulder leading), the bow hand (his LEFT, +X) holding the bow upright out
# in front of him towards where he faces, the string hand (his RIGHT) low at his side. The variant writes it in MODEL
# space as he stands (-Y = where he faces): `grip`, `up` = the stave's direction, `belly` = the way the bow's belly
# faces, `right` = the string hand. It is turned into torso space once, below, so that breathing and walking carry it.
_CR = V["carry"]
REST_YAW = float(_CR.get("yaw", 0.0))          # the shoulders' turn at rest (- = the bow shoulder forward)
HIP_TWIST = 0.22                               # the hips' share of the shoulders' turn, over feet that never move
_Brest = (T((0, 0, Z_HIP)) @ R4(ypr(REST_YAW * HIP_TWIST, 0.0, 0.0)) @ T((0, 0, -Z_HIP)) @ T((0, 0, Z_WAIST))
          @ R4(ypr(REST_YAW * (1.0 - HIP_TWIST), HUNCH, 0.0)) @ T((0, 0, -Z_WAIST)))
_Bri = np.linalg.inv(_Brest)
CARRY_G = xform(_Bri, np.array(_CR["grip"], dtype=float))
CARRY_U, CARRY_F = _orth(_Bri[:3, :3] @ unitv(_CR["up"]), _Bri[:3, :3] @ unitv(_CR["belly"]))
CARRY_R = xform(_Bri, np.array(_CR["right"], dtype=float))

FALL = {0: -1, 45: -1, 90: -1, 135: 1, 180: 1, 225: 1, 270: -1, 315: -1}      # death: -1 falls on his back, +1 on his face; always away from the camera
FEET0 = tuple(tuple(f_) for f_ in _CR["feet"])       # x, y, z, toe-out, pitch: (left foot, right foot) -- one stance for every view
FREE_R, FREE_L = np.array([-0.250, -0.050, 0.420]), np.array([0.250, -0.050, 0.420])


def base_pose(view_deg):
    return dict(
        b=(0.0, 0.0, 0.0), p_yaw=REST_YAW * HIP_TWIST, p_pitch=0.0, p_roll=0.0,   # pelvis (and all above it)
        t_up=0.0, yaw=REST_YAW * (1.0 - HIP_TWIST), pitch=0.0, roll=0.0,          # torso, about the waist (t_up in px)
        h_yaw=-REST_YAW, h_pitch=0.0, h_roll=0.0, h_up=0.0,                       # hood, on top of the torso: he looks where he faces
        # the bow hand: grip, the stave's direction, the belly's direction (torso space)
        L=dict(G=CARRY_G.copy(), U=CARRY_U.copy(), F=CARRY_F.copy()),
        R=dict(G=CARRY_R.copy()),                    # the string hand (torso space) -- unless `nock` puts it on the string
        draw=0.0, nock=0.0, arrow=False, back=(0.0, 0.0, 0.0), pole_r=None, pole_l=None,
        feet=FEET0,
        c_open=0.0, flare=0.0, sway=(0.0, 0.0), flap=0.0, spread=0.0, flat=0.0,      # the cloak (and the coat)
        free=0.0, free_r=FREE_R, free_l=FREE_L, drop=0.0, fall=0.0, halo_up=0.0,
        hit=0, eyes=2)


_WK = V["walk"]
W_BOB = list(_WK["bob"])                             # px, by frame
STRIDE, DUTY = float(_WK["stride"]), 0.625


def foot_path(p, x, toe, y0=0.0):
    """One foot through the walk cycle, p = 0 at its contact. Planted for DUTY of the cycle and
    carried back at a constant speed (no sliding); then picked up and set down flat."""
    p = p % 1.0
    if p <= DUTY + 1e-9:
        return (x, y0 - STRIDE / 2 + STRIDE * p / DUTY, 0.0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, y0 + STRIDE / 2 - STRIDE * ease(t), _WK.get("lift", 0.062) * math.sin(math.pi * t) ** 0.8, toe,
            20.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


# ---- THE ATTACK: raise, nock, draw, RELEASE on frame 3, follow through, recover. The feet are planted (FEET0) the
# whole time and the body's centre stays where it is: the reach is the turn of the shoulders and the two arms.
#   0 the carry | 1 the bow comes up, an arrow on the string, half drawn | 2 full draw, the string hand under the chin
#   3 THE RELEASE (the game's hit frame): no arrow, the string straight, the string hand flicked back, the bow kicks
#   4, 5 the follow-through held, the bow rocking forward | 6 coming down | 7 the carry
# The aim is written in MODEL space (-Y is his facing line, whatever the view): the grip and the arrow lie in the
# plane x = 0, so the arrow is on his facing line exactly, and straight down / up the picture in s / n.
AIM_G = np.array(V["aim"]["grip"], dtype=float)
AIM_U, AIM_F = _orth(V["aim"]["up"], (0.0, -1.0, 0.0))
ARROW_UP = 0.024                                     # the arrow lies on the bow hand: this far above the grip's centre
ARROW_LEN = float(V["arrow"]["len"])
# Body, per frame: (drop px, lean back (model units), torso pitch, twist, roll, head pitch). The twist is the whole
# turn of the shoulders (- = the BOW shoulder comes forward: he stands side-on to the target); the head counter-turns
# by all of it, so the hood stays on the target.
ATK_BODY = {
    1: (0, 0.004, -1.0, -40.0, 0.0, 0.0),
    2: (0, 0.010, -3.0, -68.0, -1.0, -1.5),
    3: (0, 0.008, -2.5, -70.0, -1.0, 0.0),
    4: (0, 0.006, -2.0, -68.0, -0.5, 0.0),
    5: (0, 0.004, -1.0, -58.0, 0.0, 0.0),
    6: (0, 0.000, 0.0, -26.0, 0.0, 0.0),
}
# The bow, per frame: (how far from the carry to the aim, the draw 0..1, degrees the bow rocks forward in the hand,
# px the bow hand kicks up). The string hand, per frame: ("nock", 0) = on the string; ("back", (x, y, z)) = let go,
# this far from where it held the string (model space); ("carry", t) = on its way back to the carry.
ATK_BOW = {1: (0.80, 0.42, 0.0, 0), 2: (1.00, 1.00, 0.0, 0), 3: (1.00, 0.0, 6.0, 1), 4: (1.00, 0.0, 12.0, 0),
           5: (0.94, 0.0, 10.0, 0), 6: (0.46, 0.0, 4.0, 0)}
# After the shot (3, 4, 5) the hand flies back past the jaw to OUTSIDE the hood, over the string shoulder, and the elbow
# drops behind it: ("m", x, y, z) in model space. (It used to stop under the chin with the elbow high, and the whole arm
# was gone in the hood and the mantle for three pictures: the user, 2026-12-28.)
ATK_HAND = {1: ("nock", 0), 2: ("nock", 0), 3: ("m", (-0.190, 0.080, 0.775)), 4: ("m", (-0.212, 0.112, 0.758)),
            5: ("carry", 0.22), 6: ("carry", 0.72)}
ATK_HAND.update(V.get("atk_hand") or {})
# A deep collar (the Hunter's fur) swallows the forearm at the full draw: "draw_over" = how much nearer to the camera the
# forearm and the fist are taken then, so that they lie on the fur. It moves nothing on the picture (the camera is square on).
NEAR_R = tuple(d[1] for d in ALL_DIRS if d[0] in ("s", "se", "e", "ne"))
POLE_LOOSE = np.array(V.get("pole_loose") or (-0.60, 0.70, -0.45))     # the elbow then: out behind him, below the hand
# The cloak / coat: (flare, degrees the front edges are thrown back, the hem's sway back)
ATK_CLOAK = {1: (0.02, 8.0, 0.000), 2: (0.04, 14.0, 0.006), 3: (0.07, 16.0, -0.012), 4: (0.05, 14.0, -0.004), 5: (0.03, 10.0, 0.0),
             6: (0.01, 4.0, 0.0)}
POLE_DRAW = np.array(V.get("pole_draw") or [-0.80, -0.30, -0.80])            # the string arm's elbow at the draw: out and low, so that the forearm lies in sight (model space)


# ---- THE WALKING SHOT (walk_attack). The game draws this strip in place of the attack while he shoots and MOVES, at
# the same frame index, and may swap between the two at any frame. So from the hips up it IS the attack, frame for
# frame -- the same channels, hooks and all -- and under it the walk's legs take one whole cycle (the left foot lands
# on 0, the right on 4, as in the walk), so the clip loops from 7 to 0 like the walk does.
#   * The body rides the walk's bob in WHOLE pixels. The frame is cast with the body where the attack has it and the
#     GROUND raised by the bob instead (the feet, and the row nothing may fall below); the finished picture is then
#     moved down by the bob. So the rays meet the upper body exactly as they do in the attack, and it comes out as
#     the attack's own pixels, one row lower on the frames the walk dips.
#   * One clip serves advancing and backing away (he keeps facing his target either way), so the step is the walk's
#     but shorter: it stays inside the footprint of his shooting stance, about its middle. Nothing is reseated: the
#     figure stands where the attack stands, and the centre stays on the anchor.
#   * The pelvis keeps the attack's turn (no hip swing): the torso stands on it, and the torso must not move.
#   * What hangs (cloak, coat) keeps the attack's throw and takes the walk's sway and ripple on top of it; the walk's
#     trail to the rear is cut down, since he may as well be stepping back.
_WA = V.get("walk_attack") or {}
_WA_SPAN = abs(FEET0[0][1] - FEET0[1][1])            # the stance's own length, heel line to heel line
WA_STRIDE = float(_WA["stride"]) if _WA.get("stride") else min(STRIDE, _WA_SPAN) * float(_WA.get("step", 1.0))
WA_Y = float(_WA["y"]) if _WA.get("y") is not None else 0.5 * (FEET0[0][1] + FEET0[1][1])
WA_LIFT = float(_WA.get("lift", _WK.get("lift", 0.062)))
WA_TRAIL = float(_WA.get("trail", 0.3))              # the share of the walk's rearward trail the cloth keeps
WA_SWAY = float(_WA.get("sway", 1.0))                # the share of the walk's sway (side to side, and the hem's swing)
W_TOP = max(W_BOB)


def wa_foot(p, x, toe, up):
    """foot_path with the walking shot's own stride, about the stance's middle, on a ground `up` px higher."""
    p = p % 1.0
    z0 = px_up(up)
    if p <= DUTY + 1e-9:
        return (x, WA_Y - WA_STRIDE / 2 + WA_STRIDE * p / DUTY, z0, toe, 0.0)
    t = (p - DUTY) / (1 - DUTY)
    return (x, WA_Y + WA_STRIDE / 2 - WA_STRIDE * ease(t), z0 + WA_LIFT * math.sin(math.pi * t) ** 0.8, toe,
            20.0 * math.sin(math.pi * t) * (1 - 1.6 * t))


def walk_under(C, f):
    """An attack frame's channels (after the variant's hook) -> the same with the walk's legs under them."""
    i = int(f) % FRAMES
    ph = 2 * math.pi * i / FRAMES
    up = W_TOP - W_BOB[i]                              # px the body is down on this frame = px the ground is raised as it is cast
    sx, sy = C["sway"]
    C.update(clip="walk_attack", ground=up, ph=ph,
             feet=(wa_foot(i / FRAMES, FEET0[0][0], FEET0[0][3], up), wa_foot(i / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], up)),
             sway=(sx - WA_SWAY * 0.012 * math.sin(ph - 0.7), sy + WA_TRAIL * 0.044 + WA_SWAY * 0.012 * math.cos(2 * ph - 0.6)),
             flare=C["flare"] + WA_TRAIL * 0.03 + WA_SWAY * 0.02 * math.cos(2 * ph - 1.2), flap=max(C["flap"], 0.014))
    return C


def _slerp(a, b, t):
    a, b = unitv(a), unitv(b)
    w = math.acos(min(max(float(a @ b), -1.0), 1.0))
    if w < 1e-6:
        return a
    return (a * math.sin((1 - t) * w) + b * math.sin(t * w)) / math.sin(w)


def body_mats(C, view_deg):
    """-> pelvis, torso and head matrices (model space) of a set of channels."""
    g = lambda k: C.get(k, 0.0)
    Pm = T(C["b"]) @ T((0, 0, Z_HIP)) @ R4(ypr(g("p_yaw"), g("p_pitch"), g("p_roll"))) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(g("t_up")))) @ R4(ypr(g("yaw"), g("pitch") + HUNCH, g("roll"))) @ T((0, 0, -Z_WAIST))
    H = B @ T(NECK + (0, 0, px_up(g("h_up")))) @ R4(ypr(g("h_yaw"), g("h_pitch") - HUNCH, g("h_roll")))
    return Pm, B, H


# ---- how he lies. A body seen end-on (feet first or head first) is a mound, so he turns as he falls and comes to
# rest ACROSS the picture, never along the line of sight: LIE is the view angle the body has when it is down. Seen
# from in front he goes over on to his back, from behind on to his face (FALL), so the head is always the far end.
LIE = {0: -50.0, 45: 62.0, 90: 80.0, 135: 118.0, 180: 230.0, 225: 242.0, 270: 280.0, 315: 298.0}
# Where the bow comes to lie: along the body (u: 0 at his heels, towards his head) and beside it on the camera's side (v).
LAY = tuple(V["lay"])


def lie_frame(view_deg):
    """-> head direction and camera-side direction on the ground (world x, y)."""
    th = math.radians(LIE[view_deg])
    back = np.array([-math.sin(th), math.cos(th)])
    h = back if FALL[view_deg] < 0 else -back
    v = np.array([-h[1], h[0]])
    if v[1] > 0:
        v = -v
    return h, v


def channels(anim, f, view_deg):
    C = base_pose(view_deg)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C.update(anim=anim, f=int(f), ph=ph, calm=anim in ("idle", "walk"))
    if anim == "idle":
        up = [0, 0, 1, 1, 1, 1, 0, 0][f]                       # breathes in: the shoulders rise a pixel
        head = [0, 0, 0, 1, 1, 1, 1, 0][f]                     # ... the hood follows a frame late
        hr = [0, 0, 0, 1, 1, 1, 1, 0][f]                       # ... and so do the hands
        hl = [0, 0, 0, 0, 1, 1, 1, 0][f]
        C.update(t_up=up, h_up=head - up, pitch=-0.6 * math.sin(ph - 0.6), h_pitch=1.0 * math.sin(ph - 1.4),
                 h_yaw=C["h_yaw"] + 2.5 * math.sin(ph - 2.2),
                 b=(0.003 * math.sin(ph - 0.4), 0.0, 0.0),
                 sway=(0.006 * math.sin(ph - 1.0), 0.004 * math.sin(ph - 1.8)), flare=0.012 * math.sin(ph - 2.0),
                 flap=0.006, halo_up=[0, 0, 0, 0, 1, 1, 1, 1][f])
        C["R"]["G"] = CARRY_R + (0.0, 0.0, px_up(hr - up))
        C["L"]["G"] = CARRY_G + (0.0, 0.0, px_up(hl - up))
        C["L"]["U"], C["L"]["F"] = _tilt(CARRY_U, CARRY_F, 1.6 * math.sin(ph - 1.9))
    elif anim == "walk":
        bob = W_BOB[f]
        lag = W_BOB[(f - 1) % FRAMES]
        fl = foot_path(f / FRAMES, FEET0[0][0], FEET0[0][3], _WK.get("y", 0.0))            # the left foot lands on 0, the right on 4
        fr = foot_path(f / FRAMES + 0.5, FEET0[1][0], FEET0[1][3], _WK.get("y", 0.0))
        C.update(b=(0.008 * math.sin(ph + 0.5), -0.008, px_up(bob)), p_yaw=C["p_yaw"] - 5.0 * c, p_roll=-1.5 * math.sin(ph + 0.5),
                 yaw=C["yaw"] + 4.0 * c, pitch=_WK.get("lean", 3.0) + 1.0 * math.cos(2 * ph), roll=2.0 * math.sin(ph + 0.5),
                 h_yaw=C["h_yaw"] + 1.0 * c, h_pitch=-1.5 + 1.0 * math.cos(2 * ph - 0.8), h_up=lag - bob, h_roll=-1.0 * math.sin(ph + 0.5),
                 feet=(fl, fr), sway=(-0.012 * math.sin(ph - 0.7), 0.044 + 0.012 * math.cos(2 * ph - 0.6)),
                 flare=0.03 + 0.02 * math.cos(2 * ph - 1.2), flap=0.014, halo_up=lag - bob)
        sw = _WK.get("swing", 0.050)
        C["R"]["G"] = CARRY_R + (0.0, -sw * c, px_up(lag - bob) + 0.006 * abs(c))       # the free arm swings against its leg
        C["L"]["G"] = CARRY_G + (0.0, 0.012 * c, px_up(lag - bob))                      # the bow arm carries: it barely moves
        C["L"]["U"], C["L"]["F"] = _tilt(CARRY_U, CARRY_F, 2.5 * math.sin(ph + 0.4))
    elif anim == "attack":
        i = int(f) % FRAMES
        if i in (0, FRAMES - 1):
            C2 = channels("idle", 0, view_deg)
            C2.update(anim="attack", f=i, calm=True)
            return C2
        bz, back, pitch, tw, roll, hp = ATK_BODY[i]
        tw = REST_YAW + (tw - REST_YAW)
        C.update(b=(0.0, back, px_up(bz)), p_yaw=HIP_TWIST * tw, yaw=(1.0 - HIP_TWIST) * tw, pitch=pitch, roll=roll,
                 h_yaw=-tw, h_pitch=hp)
        Bm = body_mats(C, view_deg)[1]
        Bi = np.linalg.inv(Bm)
        k_, draw, rock, kick = ATK_BOW[i]
        # the bow: from the carry (this frame's torso carries it) towards the aim (model space), then back into torso space
        Gm = lerp(xform(Bm, CARRY_G), AIM_G, ease(k_)) + (0.0, 0.0, px_up(kick))
        Um = _slerp(Bm[:3, :3] @ CARRY_U, AIM_U, ease(k_))
        Fm = _slerp(Bm[:3, :3] @ CARRY_F, AIM_F, ease(k_))
        Um, Fm = _orth(Um, Fm)
        Um, Fm = _tilt(Um, Fm, rock)
        C["L"] = dict(G=xform(Bi, Gm), U=Bi[:3, :3] @ Um, F=Bi[:3, :3] @ Fm)
        how, val = ATK_HAND[i]
        anchor = AIM_G - AIM_F * DRAW_LEN + AIM_U * ARROW_UP                     # where the string hand holds the full draw
        if how == "nock":
            C.update(nock=1.0, arrow=True, draw=draw, pole_r=POLE_DRAW)
            if view_deg in NEAR_R:
                C.update(over_r=V.get("draw_over", 0.09))
        elif how == "m":
            C["R"] = dict(G=xform(Bi, np.array(val)))
            C.update(pole_r=POLE_LOOSE)
        else:
            C["R"] = dict(G=lerp(xform(Bi, np.array(ATK_HAND[4][1])), CARRY_R, ease(val)))
            if i == 5:
                C.update(pole_r=POLE_LOOSE)
        fl_, op_, sy_ = ATK_CLOAK[i]
        C.update(flare=fl_, c_open=op_, sway=(0.0, sy_), hit=1 if i == 3 else 0, eyes=3 if i == 3 else 2)
    elif anim == "death":
        # struck (1), the knees go (2), he topples (3, 4), hits the ground (5), lies still (6, 7)
        i = int(f) % FRAMES
        if i == 0:
            C2 = channels("idle", 0, view_deg)
            C2.update(anim="death", f=0, calm=True)
            return C2
        fd = FALL[view_deg]                                     # -1: onto his back, +1: onto his face
        fall = [0, 0, 0.14, 0.46, 0.86, 1.03, 1.0, 1.0][i]
        lie = ease(fall)
        if fd < 0:
            fr_, fl_ = np.array([-0.290, 0.060, 0.520]), np.array([0.270, 0.060, 0.470])        # the arms flung out, on the ground
            feet = ((0.094, -0.020 - 0.02 * lie, 0.0, 22.0 * lie + 10, 0.0), (-0.090, -0.015 - 0.035 * lie, 0.0, -10.0 - 18.0 * lie, 0.0))
        else:
            fr_, fl_ = np.array([-0.250, -0.170, 0.760]), np.array([0.290, -0.110, 0.500])      # one arm thrown up beside his head
            feet = ((0.096, 0.000, 0.0, 30.0 * lie + 10, 0.0), (-0.092, 0.020, 0.0, -10.0 - 22 * lie, 0.0))
        k0 = 1.0 - lie                                          # the stance's own turn goes out of him as he falls
        C.update(fall=fall * fd, p_yaw=C["p_yaw"] * k0, yaw=C["yaw"] * k0,
                 b=(0.0, [0, 0.03, 0.02, 0, 0, 0, 0, 0][i] * -fd, px_up([0, 1, -3, -3, 0, 0, 0, 0][i])),
                 pitch=[0, 12, 6, 0, 0, 0, 0, 0][i] * fd - HUNCH * lie * (1.0 if fd < 0 else 0.5),
                 roll=[0, 3, -4, -3, 0, 0, 0, 0][i],
                 h_pitch=[0, 18, 10, 6, 0, 0, 0, 0][i] * fd + (-10.0 * lie if fd < 0 else 0.0),
                 h_yaw=C["h_yaw"] * k0 + (22.0 if fd < 0 else 44.0) * lie, h_roll=6.0 * lie,
                 free=[0, 0.25, 0.7, 1, 1, 1, 1, 1][i], free_r=fr_, free_l=fl_,
                 drop=[0, 0.0, 0.22, 0.60, 0.94, 1.0, 1.0, 1.0][i], feet=feet,
                 flare=[0, 0.10, 0.16, 0.12, 0.06, 0.0, 0.0, 0.0][i], c_open=[0, 6, 14, 22, 30, 34, 34, 34][i] * (1.0 if fd < 0 else 0.25),
                 spread=lie * (1.0 if fd < 0 else 0.55), flat=-fd * [0, 0, 0, 0.3, 0.8, 1, 1, 1][i], eyes=[2, 2, 2, 1, 1, 0, 0, 0][i],
                 halo_up=[0, 1, 2, 3, 3, 3, 3, 3][i])
    return C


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


REACH_WARN = []
LMAX = UA + FA + FIST - 0.004
CELL_PAD = 5.0                 # px: as near as the falling bow's own shape may come to the cell's left or right edge


# The tunic's skirt is a stiff ring round the hips and the thighs are wider than it: they stood out through the cloth as a
# dark patch below the belt, a big one at every step. Now the cloth lies over them: whatever part of the skirt a thigh would
# come through is moved out to just in front of it.
TUNIC_OVER = P_COAT is None                    # the Archer, the Ranger and the Hunter; the Mystic Archer wears a robe
OVER_THIGH = 0.007                             # how far the cloth stays clear of the leg
_OT_R = np.linspace(0.05, 0.36, 125)
_OT_T, _OT_W = (0.0, 0.080 / TH, 1.0), (0.066, 0.060, 0.051)      # the thigh's radius from hip to knee (_th)


def over_thighs(Vs, legs):
    """The skirt's vertices (pelvis space), out over the thighs; legs: (hip, knee) twice, in the same space."""
    r0 = np.maximum(np.hypot(Vs[:, 0], Vs[:, 1]), 1e-6)
    d = Vs[:, :2] / r0[:, None]
    P = np.zeros((len(Vs), len(_OT_R), 3))
    P[:, :, :2] = d[:, None, :] * _OT_R[None, :, None]
    P[:, :, 2] = Vs[:, None, 2]
    r = r0.copy()
    for A, K in legs:
        ax = K - A
        t = np.clip((P - A) @ ax / float(ax @ ax), 0.0, 1.0)
        hit = np.linalg.norm(P - A - t[..., None] * ax, axis=2) < np.interp(t, _OT_T, _OT_W) + OVER_THIGH
        r = np.maximum(r, np.where(hit, _OT_R[None, :], 0.0).max(axis=1))
    out = Vs.copy()
    out[:, :2] = d * r[:, None]
    return out


def pouch_out(legs):
    """How far the cloth under the belt pouch is moved out."""
    a = math.atan2(-0.066, 0.102)
    v = (SK_TOP - 0.450) / (SK_TOP - 0.374)
    q = np.array([[(0.108 + 0.034 * v) * math.cos(a), (0.088 + 0.030 * v) * math.sin(a), 0.450]])
    return over_thighs(q, legs)[0] - q[0]


def pose(anim, f, view_deg):
    """-> dict: world vertex array, anchors and fx parameters for one frame."""
    if anim == "walk_attack":    # the attack, hook and all, with the walk's legs laid under it (THE WALKING SHOT)
        C = channels("attack", f, view_deg)
        if V["channels"]:
            C = V["channels"](C, "attack", int(f), view_deg) or C
        C = walk_under(C, f)
    else:
        C = channels(anim, f, view_deg)
        if V["channels"]:
            C = V["channels"](C, anim, int(f), view_deg) or C
    fall = C["fall"]
    lie = ease(min(abs(fall), 1.0))
    turn = (LIE[view_deg] - view_deg) * lie                 # he turns as he falls (LIE)
    ROOT = R4(rot("z", view_deg + turn))
    Ri = ROOT[:3, :3].T
    Pm, B, H = body_mats(C, view_deg)
    Br = B[:3, :3]
    M = {"B": B, "P": Pm, "H": H, "halo": H @ T((0.0, 0.0, px_up(C.get("halo_up", 0.0))))}

    # ---- the bow in the bow hand (his left)
    sho = {"r": xform(B, SHO * (-1, 1, 1)), "l": xform(B, SHO)}
    hand = {}
    hL = C["L"]
    G = xform(B, hL["G"])
    U, F = _orth(Br @ np.asarray(hL["U"], dtype=float), Br @ np.asarray(hL["F"], dtype=float))
    d = G - sho["l"]                             # the bow comes to the hand: pulled in until the arm reaches
    L = float(np.linalg.norm(d))
    if L > LMAX:
        if L - LMAX > 0.012 and C["free"] == 0 and (anim, f, "l") not in REACH_WARN:
            REACH_WARN.append((anim, f, "l"))
            print(f"{TAG} note: {anim} {f}: the bow was pulled in {L - LMAX:.3f} to reach")
        G = G - d / L * (L - LMAX)
    hand["l"] = G
    draw = float(C["draw"])
    if C["drop"] > 0:            # it leaves his hand and comes to lie flat on the ground beside the body
        t = ease(C["drop"])
        h_, v_ = lie_frame(view_deg)
        sx, sy = LAY[0] * h_ + LAY[1] * v_
        Gd = Ri @ np.array([sx, sy, 0.024])
        Ud = Ri @ unitv((h_[0] + LAY[2] * v_[0], h_[1] + LAY[2] * v_[1], 0.0))
        Fd = Ri @ unitv((v_[0] - LAY[2] * h_[0], v_[1] - LAY[2] * h_[1], 0.0))
        G = lerp(G, Gd, t) + (0, 0, 0.10 * math.sin(math.pi * t) * (1 - t))
        U, F = _orth(lerp(U, Ud, t ** 1.2), lerp(F, Fd, t ** 1.2))
    bowm = T(G) @ R4(aim((0, 0, 1), (0, -1, 0), U, F))
    M["bow"] = bowm
    tip_u, tip_d = (xform(bowm, p_) for p_ in bow_ends(draw))
    brace = float(bow_ends(0.0)[0][1])
    # ---- the string hand (his right): on the string, or where the pose puts it
    nock = None
    if C["nock"] > 0:
        nock = xform(bowm, (0.0, brace + draw * (DRAW_LEN - brace), ARROW_UP))
        hand["r"] = nock - F * 0.014 + U * 0.006
    else:
        hand["r"] = xform(B, C["R"]["G"])
    arrow = None
    if C["arrow"] and nock is not None:
        arrow = (nock, nock + F * ARROW_LEN)
    if C["free"] > 0:
        hand = {"r": lerp(hand["r"], xform(B, C["free_r"]), ease(C["free"])),
                "l": lerp(hand["l"], xform(B, C["free_l"]), ease(C["free"]))}
    for n_, sgn in (("r", -1.0), ("l", 1.0)):
        pk = C.get("pole_" + n_)
        pole = np.asarray(pk, dtype=float) if pk is not None else Br @ np.array([sgn * 0.45, 0.75, -0.50])    # elbows back and a little out
        dh = hand[n_] - sho[n_]
        Lh = float(np.linalg.norm(dh))
        if Lh > LMAX and n_ == "r" and (anim, f, "r") not in REACH_WARN and C["free"] == 0:
            REACH_WARN.append((anim, f, "r"))
            print(f"{TAG} note: {anim} {f}: the string hand is {Lh - LMAX:.3f} out of reach")
        El, Hd = ik2(sho[n_], hand[n_], UA, FA + FIST, pole)
        M[f"ua_{n_}"] = limb_m(sho[n_], El)
        M[f"fa_{n_}"] = limb_m(El, Hd)
    # ---- legs
    Pi, thighs = np.linalg.inv(Pm), []
    for n_, sgn, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        x, y, z, toe, pit = ft
        Fm = T((x, y, z)) @ R4(rot("z", toe)) @ R4(rot("x", pit))
        hip = xform(Pm, HIP * (sgn, 1, 1))
        ank = xform(Fm, ANKLE)
        Kn, An = ik2(hip, ank, TH, SH, (sgn * 0.30, -1.0, 0.15))
        M[f"th_{n_}"] = limb_m(hip, Kn)
        thighs.append((xform(Pi, hip), xform(Pi, Kn)))
        M[f"sh_{n_}"] = limb_m(Kn, An)
        M[f"foot_{n_}"] = Fm

    if fall != 0:            # the whole body goes over, about its heels (or its toes)
        fd = 1.0 if fall > 0 else -1.0
        ang = 90.0 * lie + (4.0 if abs(fall) > 1.0 else 0.0)
        piv = np.array([0.0, -0.20 if fd > 0 else 0.16, 0.0])
        Fa = T(piv + (0, fd * 0.30 * lie, 0)) @ R4(rot("x", fd * ang)) @ T(-piv)
    W = np.zeros((NV_ALL, 3))
    bow_v = np.zeros(NV_ALL, dtype=bool)
    hang = T((C["b"][0], C["b"][1], C["b"][2])) @ R4(rot("z", 0.6 * (C["p_yaw"] + C["yaw"])))
    bow_now = bow_shape(draw)
    for p in PARTS:
        n = p["name"]
        if n == "cloak":         # the top goes with the shoulders, the rest hangs
            Vc = cloak_shape(C["c_open"], C["flare"], C["sway"], C["flap"], C["ph"] if "ph" in C else 0.0, C["spread"], C["flat"])
            w = (np.clip(CL_V * 1.25 - 0.12, 0.0, 1.0) ** 1.2 * (1.0 - lie))[:, None]
            Vr = xform(B, Vc) * (1.0 - w) + xform(hang, Vc) * w
        elif n == "coat":        # the top goes with the belt, the skirt hangs
            Vc = coat_shape(C["flare"] * 0.6, (C["sway"][0], C["sway"][1] * 0.7), C["flap"], C.get("ph", 0.0), C["spread"])
            w = (np.clip(CO_V * 1.2 - 0.1, 0.0, 1.0) * (1.0 - lie))[:, None]
            Vr = xform(Pm, Vc) * (1.0 - w) + xform(hang, Vc) * w
        elif n == "bow":
            Vr = xform(bowm, bow_now)
        elif anim in ("walk", "walk_attack") and P_COAT is not None and n[:3] in ("th_", "sh_"):
            Vr = xform(M[p["m"]], p["V"] * (0.05, 0.05, 1.0))      # under a robe that hangs to the feet: next to no legs, or the knees break through the cloth
        elif n == "tunic_skirt" and TUNIC_OVER:
            Vr = xform(Pm, over_thighs(p["V"], thighs))
        elif n == "pouch" and TUNIC_OVER:      # it hangs on the cloth and goes out with it
            Vr = xform(Pm, p["V"] + pouch_out(thighs))
        else:
            Vr = xform(M[p["m"]], p["V"])
        isbody = GROUPS[p["group"]] != "bow"
        if fall != 0 and isbody:
            Vr = xform(Fa, Vr)
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)
        elif not isbody:
            Vr = Vr.copy()
            Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)
        W[sl(n)] = xform(ROOT, Vr)
        if C.get("over_r") and p["m"] == "fa_r":
            W[sl(n)] += VIEW * C["over_r"]
        bow_v[sl(n)] = not isbody
    over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV            # < 0: this vertex would fall below the ground row
    if fall != 0:            # a body lies where it fell: it is moved whole on to the ground row, never squashed
        lo = float(over.min())
        W[:, 1] -= (lo if lo < 0 else lo * ease(abs(fall) / 0.5)) / math.sin(ELEV)
        xs_ = W[:, 0]                                        # ... and what lies there is centred on the anchor
        W[:, 0] -= lie * 0.5 * float(xs_.min() + xs_.max())
        over = (BOT_ROW - 0.05 - AY) / S_PX + W @ UPV
    if C.get("ground"):          # the walking shot: the ground is this many px higher as the frame is cast
        over = over - C["ground"] / S_PX
    lowest = float(over[bow_v].min()) if bow_v.any() else 0.0
    if anim in ("attack", "walk_attack"):         # a bow lowered towards the camera may draw below the feet
        over[bow_v] = 0.0
    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
    if fall != 0 and bow_v.any():     # a bow on its way to the ground stays inside the cell: it is moved in whole, never cut
        xb = AX + S_PX * W[bow_v, 0]
        W[bow_v, 0] += (max(CELL_PAD - float(xb.min()), 0.0) - max(float(xb.max()) - (CELL - CELL_PAD), 0.0)) / S_PX
    if fall != 0:
        Fw = ROOT @ Fa
        HB, BB, PB = Fw @ H, Fw @ B, Fw @ Pm
        shift = W[sl("hood")][0] - xform(HB, PARTS[PN["hood"]]["V"][0])      # what the ground logic moved it by
        HB, BB, PB = T(shift) @ HB, T(shift) @ BB, T(shift) @ PB
        bshift = W[sl("bow")][0] - xform(ROOT @ bowm, bow_now[0])
    else:
        HB, BB, PB = ROOT @ H, ROOT @ B, ROOT @ Pm
        bshift = np.zeros(3)
    wp = lambda p_: xform(ROOT, p_) + bshift
    return dict(view=view_deg, W=W, C=C, HB=HB, BB=BB, PB=PB, M={k: ROOT @ v for k, v in M.items()},
                eyes=[xform(HB, e_) for e_ in EYES], head_fwd=HB[:3, :3] @ np.array([0, -1.0, 0]),
                body_fwd=BB[:3, :3] @ np.array([0, -1.0, 0]),
                tip_u=wp(tip_u), tip_d=wp(tip_d), nock=wp(nock) if nock is not None else None,
                arrow=(wp(arrow[0]), wp(arrow[1])) if arrow else None, grip=wp(G), aim=ROOT[:3, :3] @ F,
                bow_up=ROOT[:3, :3] @ U, bow_low=lowest,
                hand_r=W[sl("fist_r")].mean(0), hand_l=W[sl("fist_l")].mean(0),
                chest=xform(BB, (0.0, -0.09, 0.620)), hood_c=xform(HB, (0.0, -0.05, HOOD_CZ)), belt=xform(PB, (0.0, -0.10, 0.496)),
                halo=xform(HB, (0.0, 0.0, HOOD_CZ)), hood_tip=W[sl("hood")][int(np.argmax(W[sl("hood")] @ UPV))])


def _top_of(W):
    return max(float((W[sl(n)] @ UPV).max()) for n in HEAD_PARTS)


print(f"{TAG} model: {len(PARTS)} parts, {NV_ALL} verts, {len(TRIS)} tris; variant {VARIANT_NAME}")

# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())
CAST_ON = "--no-cast" not in ARGV
REG_CAST = np.array([r[0] in ("cloak", "fold", "mantle", "coat", "tunic", "skirt", "sleeve", "trouser", "strap", "leather") for r in REGIONS])


def cast(W):
    """World vertices -> per-pixel buffers over the whole cell: cov, reg (winning region, -1 none), nrm, dep, pos, shad, grp."""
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
    restp = REST[tri[:, 0]] * b0[:, None] + REST[tri[:, 1]] * b1[:, None] + REST[tri[:, 2]] * b2[:, None]
    reg = decals(TPART[idx[hi]], restp, reg)
    # cast shadows of the big cloth forms, towards the key
    gnf = np.where(backf[:, None], -gn, gn)
    so = loc + gnf * 0.008 + KEY * 0.006
    src = sh_bvh.ray_cast
    shadow = np.zeros(len(hi), dtype=bool)
    if CAST_ON:
        need = REG_CAST[reg]
        for q in np.nonzero(need)[0].tolist():
            shadow[q] = src(so[q].tolist(), _KEY, 2.5)[0] is not None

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
                shad=place(shad, 0.0, np.float64), grp=place(np.maximum(gsel, 0), 0, np.int64))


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


class FX:
    """The hard-pixel effects of one frame, drawn straight on the sprite's pixel grid.
    Tones, dim to bright (the brighter wins a pixel): DIM2 < DIM < OUTER < MID < CORE -- the
    variant's five fx colours. Everything goes BEHIND the figure unless front=True.
    Set halo = 1 for a hard ring of DIM round what was drawn behind."""
    DIM2, DIM, OUTER, MID, CORE = 1, 2, 3, 4, 5

    def __init__(self, dep=None, solid=None):
        self.dep, self.solid = dep, solid
        self.back = np.zeros((CELL, CELL), dtype=np.int8)
        self.front = np.zeros((CELL, CELL), dtype=np.int8)
        self.halo = 0

    @staticmethod
    def at(pt):
        """The pixel of a world point."""
        x, y = project(pt)
        return int(math.floor(x)), int(math.floor(y))

    def seen(self, pt, tol=0.03):
        """Is this world point in view -- not behind the figure?"""
        x, y = self.at(pt)
        if self.solid is None or not (0 <= x < CELL and 0 <= y < CELL) or not self.solid[y, x]:
            return True
        return (6.0 - float(np.asarray(pt) @ VIEW)) < self.dep[y, x] + tol

    def px(self, x, y, tone, front=False):
        x, y = int(x), int(y)
        if 3 <= x < CELL - 3 and 3 <= y <= BOT_ROW:
            m = self.front if front else self.back
            m[y, x] = max(m[y, x], tone)

    def _mask(self, mask, tone, front=False):
        m = self.front if front else self.back
        mask = mask.copy()
        mask[:3], mask[BOT_ROW + 1:], mask[:, :3], mask[:, CELL - 3:] = False, False, False, False
        m[mask] = np.maximum(m[mask], tone)

    def disc(self, cx, cy, r, tone, front=False):
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        self._mask(np.hypot(xx - cx, yy - cy) < r, tone, front)

    def ring(self, cx, cy, r, tone, gaps=0, front=False):
        """A 1 px circle; gaps = n leaves n breaks in it."""
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        d = np.hypot(xx - cx, yy - cy)
        m = (d >= r - 0.5) & (d < r + 0.5)
        if gaps:
            m &= np.cos(gaps * np.arctan2(yy - cy, xx - cx) + 0.6) < 0.55
        self._mask(m, tone, front)

    def line(self, x0, y0, x1, y1, tone, front=False):
        n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), tone, front)

    def sparkle(self, x, y, size=1, front=False):
        """A mote: a hard plus with a bright heart (size 1), or two pixels of it (size 0)."""
        if size >= 1:
            for dx, dy in N4:
                self.px(x + dx, y + dy, FX.MID, front)
            self.px(x, y, FX.CORE, front)
        else:
            self.px(x, y, FX.MID, front)
            self.px(x, y + 1, FX.DIM, front)


# the kit a hook needs, now that it exists
for _ns in VAR_NS:
    _ns.update(FX=FX, project=project, px_up=px_up, CELL=CELL, BOT_ROW=BOT_ROW, RI=RI, N4=N4, N8=N8, colour_of=colour_of,
               EYES=EYES, VIEW=VIEW, UPV=UPV, BOW_L=BOW_L)

LINE_GAP = 0.045
# GAP[far, near]: how much nearer the neighbour must be for the far pixel to become line; 9 = never.
GAP = np.full((len(GROUPS), len(GROUPS)), LINE_GAP)
_gi = GROUPS.index


def _gap(a, b, v, both=True):
    GAP[_gi(a), _gi(b)] = v
    if both:
        GAP[_gi(b), _gi(a)] = v


for _s in ("r", "l"):
    _gap(f"arm_{_s}f", f"hand_{_s}", 9.0)
    _gap(f"shin_{_s}", f"foot_{_s}", 9.0)
    _gap(f"thigh_{_s}", f"shin_{_s}", 9.0)
    _gap(f"arm_{_s}u", f"arm_{_s}f", 0.040)
    _gap(f"hand_{_s}", "bow", 9.0)
    _gap(f"hand_{_s}", "arrow", 9.0)
    _gap(f"arm_{_s}f", "arrow", 9.0)
    _gap("pelvis", f"thigh_{_s}", 0.030)
    _gap("coat", f"thigh_{_s}", 0.030)
    _gap("torso", f"arm_{_s}u", 0.030)
    _gap("torso", f"arm_{_s}f", 0.030)
    _gap("mantle", f"arm_{_s}u", 0.020)
    _gap("cloak", f"arm_{_s}u", 0.030)
    _gap("cloak", f"arm_{_s}f", 0.030)
for _a, _b in (("torso", "pelvis"), ("pelvis", "extra"), ("torso", "extra"), ("head", "extra"), ("pelvis", "coat")):
    _gap(_a, _b, 9.0)
_gap("torso", "head", 0.030)
_gap("mantle", "head", 0.026)
_gap("mantle", "torso", 0.020)
_gap("mantle", "cloak", 0.010)
_gap("cloak", "head", 0.030)
_gap("cloak", "torso", 0.040)
_gap("cloak", "pelvis", 0.040)
_gap("bow", "arrow", 9.0)
_gap("face", "head", 9.0)
_gap("quiver", "torso", 0.012)
_gap("quiver", "mantle", 0.012)
_gap("quiver", "cloak", 0.012)
_gap("quiver", "head", 0.020)
_gap("extra", "bow", 9.0)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07


def despeck(B):
    """The bow glimpsed through a chink in something much nearer (between hood and cowl, under an arm) is a stray
    pixel: such a pixel takes what its nearest neighbour shows. Used on the attack's own frames only."""
    grp, dep = B["grp"], B["dep"]
    bw = (grp == G_BOW) & (B["reg"] >= 0)
    for y, x in zip(*np.nonzero(bw)):
        if sum(1 for dy, dx in N8 if 0 <= y + dy < CELL and 0 <= x + dx < CELL and bw[y + dy, x + dx]) > 1:
            continue
        nb = [(dep[y + dy, x + dx], y + dy, x + dx) for dy, dx in N4
              if 0 <= y + dy < CELL and 0 <= x + dx < CELL and B["reg"][y + dy, x + dx] >= 0 and not bw[y + dy, x + dx]]
        nb = [n for n in nb if n[0] < dep[y, x] - 0.15]
        if len(nb) >= 2:
            _, y2, x2 = min(nb)
            for k_ in B:
                if isinstance(B[k_], np.ndarray) and B[k_].shape[:2] == grp.shape and k_ != "cov":
                    B[k_][y, x] = B[k_][y2, x2]


def line_px(a, b):
    """The pixels of a hard 1 px line between two screen points (x, y floats) -> [(x, y, t)], t = 0 at a .. 1 at b."""
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(math.floor(x1) - math.floor(x0)), abs(math.floor(y1) - math.floor(y0)), 1))
    out, seen = [], set()
    for i in range(n + 1):
        t = i / n
        p = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t)))
        if p not in seen:
            seen.add(p)
            out.append((p[0], p[1], t))
    return out


def cam_depth(pw):
    """The depth the ray caster would give a world point (smaller = nearer the camera)."""
    return 6.0 - float(np.asarray(pw) @ VIEW)


_ARW = V["arrow"]


def stamp_arrow(B, P):
    """The arrow on the string is too thin for the rays: it is drawn straight into the buffers as hard pixels (a
    1 px shaft, a head, a fletching), wherever it is nearer than what the rays found. The shading, the outline and
    the overlap lines then treat it like any other part."""
    B["pin"] = np.zeros((CELL, CELL), dtype=bool)
    if P["arrow"] is None:
        return
    tail, head = P["arrow"]
    a, b = project(tail), project(head)
    da, db = cam_depth(tail), cam_depth(head)
    nrm = unitv(KEY + VIEW)
    L = float(np.linalg.norm(b - a))
    pts = line_px(a, b)
    hl = _ARW.get("head_px", 2.0) / max(L, 1e-6)             # the head's and the fletching's share of the line
    fl0, fl1 = _ARW.get("fletch_px", (1.0, 4.0))
    todo = []
    for x, y, t in pts:
        r_ = RI["arrowhead"] if (1.0 - t) * L < _ARW.get("head_px", 2.0) + 0.5 else RI["shaft"]
        if fl0 <= t * L <= fl1 and L > 7.0:
            r_ = RI["fletch"]
        todo.append((x, y, da + (db - da) * t, r_))
    if L <= 3.0:                 # end-on to the camera: a head and no shaft
        todo = [(x, y, d_, RI["arrowhead"]) for x, y, d_, _ in todo]
    for x, y, d_, r_ in todo:
        if not (3 <= x < CELL - 3 and 3 <= y <= BOT_ROW + 4):
            continue
        behind = B["cov"][y, x] >= 0.3 and B["dep"][y, x] < d_ - 0.012 and B["grp"][y, x] not in (G_BOW, GROUPS.index("hand_l"))
        if behind:
            continue
        B["cov"][y, x] = 1.0
        B["reg"][y, x] = r_
        B["counts"][y, x] = 0
        B["counts"][y, x, r_] = K * K
        B["nrm"][y, x] = nrm
        B["dep"][y, x] = min(d_, B["dep"][y, x]) - 0.004
        B["shad"][y, x] = 0.0
        B["grp"][y, x] = G_ARROW
        B["pin"][y, x] = True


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
    solid |= B["pin"]                                  # (the stamped arrow is a 1 px line: it has no neighbours to lose)
    solid &= reg >= 0
    r = np.maximum(reg, 0)

    # ---- tone: three hard steps of N.L; a cast shadow forces the dark one
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_CAST[r] & CAST_ON, -9.0, v)
    t0, t1 = REG_T0[r], REG_T1[r]
    tone = (lit > t0).astype(np.int64) + (lit > t1)
    if prev is not None:
        pt = prev["tone"]
        same = prev["solid"] & (prev["reg"] == reg)
        keep = same & (((pt == 0) & (lit < t0 + T_HYST)) | ((pt == 1) & (lit > t0 - T_HYST) & (lit < t1 + T_HYST))
                       | ((pt == 2) & (lit > t1 - T_HYST)))
        tone = np.where(keep, pt, tone)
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

    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]

    # ---- rim: the cold back-light, one pixel inside the outline on the far side and the top
    open_r = ~shifted(solid, 0, -1, False)             # nothing to the right
    open_u = ~shifted(solid, 1, 0, False)              # nothing above
    rim = solid & REG_RIM[r] & ((open_r & (B["nrm"][..., 0] > -0.1)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    # ... and on the key's side the dark cloth's contour never falls below its light tone, so it keeps an edge on a dark floor
    open_l = ~shifted(solid, 0, 1, False)
    edge_l = solid & EDGED[r] & open_l & ~rim & (B["nrm"][..., 0] < 0.1)
    img[edge_l] = REG_COL[r[edge_l], 2]

    # ---- overlap lines: where another part stands clearly in front, the farther pixel is line
    line = np.zeros(solid.shape, dtype=bool)
    g = B["grp"]
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~FLAT[r] & (reg != RI["inside"])
    line &= ~((reg == RI["metal"]) | (reg == RI["shaft"]) | (reg == RI["arrowhead"]) | (reg == RI["fletch"]) | (g == G_BOW))     # too thin to give up pixels
    # dark on dark: a dark line alone is lost, so the cloth that lies in FRONT also shows a lit edge
    near = np.zeros(solid.shape, dtype=bool)
    for dy, dx in N4:
        fg, fd, fl_ = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(line & EDGED[r], dy, dx, False)
        near |= solid & EDGED[r] & fl_ & (fg != g) & (fd - B["dep"] > 0.010)
    near &= ~line & ~rim
    img[near] = REG_COL[r[near], 2]
    img[line] = REG_COL[r[line], 0]
    img[line & ~CLOTH[r]] = C_LINE
    # the bow and the arrow carry their outline with them where they pass in front of the body
    bw_ = solid & ((g == G_BOW) | (g == G_ARROW))
    edge_b = np.zeros(solid.shape, dtype=bool)
    for dy, dx in N4:
        edge_b |= solid & ~bw_ & shifted(bw_, dy, dx, False) & (B["dep"] - shifted(B["dep"], dy, dx, 99.0) > 0.030) & (g != GROUPS.index("hand_l")) & (g != GROUPS.index("hand_r"))
    img[edge_b] = C_OUT

    # ... and so does a forearm over the body, where glove, sleeve and straps are one brown (the Hunter: V["arm_edge"], a depth in metres)
    if V.get("arm_edge") is not None:
        arm_ = solid & np.isin(g, [GROUPS.index(n_) for n_ in ("arm_rf", "hand_r", "arm_lf", "hand_l")])
        upper_ = np.isin(g, [GROUPS.index("arm_ru"), GROUPS.index("arm_lu")])
        edge_a = np.zeros(solid.shape, dtype=bool)
        for dy, dx in N4:
            edge_a |= solid & ~arm_ & ~bw_ & ~upper_ & shifted(arm_, dy, dx, False) & (B["dep"] - shifted(B["dep"], dy, dx, 99.0) > V["arm_edge"])
        img[edge_a] = C_OUT

    # ---- the eyes: a rigid pair on one pixel row, fitted to what they sit in (the dark of the hood, or the face)
    _eye_reg = (RI["void"], RI["face"]) if V["face"] and not V["face"].get("hide_eyes") else (RI["void"],)
    isvoid = lambda x_, y_: 0 < x_ < CELL - 1 and 0 < y_ < CELL - 1 and solid[y_, x_] and reg[y_, x_] in _eye_reg and not line[y_, x_]
    eyes_px = []
    eye_at = None
    if P["head_fwd"] @ VIEW > 0.10 and C["eyes"] > 0 and not _EY.get("off"):
        (lx, ly), (rx_, ry_) = project(P["eyes"][0]), project(P["eyes"][1])
        sp = max(int(_EY.get("gap", 3)), int(round(abs(lx - rx_))))
        x0, iy = int(round(0.5 * (lx + rx_) - 0.5 * sp - 0.5)), int(math.floor(0.5 * (ly + ry_)))
        if prev is not None and prev.get("eye"):       # they hold their pixel until the head has really moved
            px0, piy, pfx, pfy = prev["eye"]
            if abs(0.5 * (lx + rx_) - pfx) < 0.6:
                x0 = px0
            if abs(0.5 * (ly + ry_) - pfy) < 0.6:
                iy = piy
        eye_at = (x0, iy, 0.5 * (lx + rx_) if prev is None or not prev.get("eye") or x0 != prev["eye"][0] else prev["eye"][2],
                  0.5 * (ly + ry_) if prev is None or not prev.get("eye") or iy != prev["eye"][1] else prev["eye"][3])
        cxe = int(round(0.5 * (lx + rx_) - 0.5))
        for row in (iy, iy + 1, iy - 1):
            xs_ = [x_ for x_ in range(max(cxe - 9, 1), min(cxe + 10, CELL - 1)) if isvoid(x_, row)]
            if not xs_:
                continue
            seed_ = min(xs_, key=lambda x_: abs(x_ - cxe))
            lo_ = hi_ = seed_
            while isvoid(lo_ - 1, row):
                lo_ -= 1
            while isvoid(hi_ + 1, row):
                hi_ += 1
            if hi_ - lo_ >= 4:              # room for two with a gap: keep the spacing if it fits
                sp_ = min(sp, hi_ - lo_ - 1)
                xl = min(max(x0, lo_ + (1 if hi_ - lo_ - sp_ >= 2 else 0)), hi_ - sp_)
                eyes_px = [(xl, row, -1), (xl + sp_, row, 1)]
            else:                           # in profile, the one eye the camera can see
                side = 1 if (rot("z", 0) @ P["head_fwd"])[0] > 0 else -1
                eyes_px = [(hi_ - 1 if side > 0 and hi_ - lo_ >= 1 else lo_ + (1 if side < 0 and hi_ - lo_ >= 1 else 0), row, side)]
            break
        lvl = int(C["eyes"])
        inner = (C_EYE_DIM, C_EYE, C_EYE_HOT[0])[lvl - 1]
        outer = (-1, C_EYE_OUT, C_EYE_HOT[1])[lvl - 1]
        shape = _EY.get("shape", "wide")
        for ix, iy_, out_ in eyes_px:
            img[iy_, ix] = inner
            if outer >= 0 and shape != "dot":
                ox_, oy_ = ix + out_, iy_ - (1 if shape == "slant" else 0)
                if isvoid(ox_, oy_):
                    img[oy_, ox_] = outer

    # ---- effects behind the figure; the outline over everything; the bowstring; effects in front
    hy_ = np.nonzero((solid & (B["grp"] == G_HEAD)).any(1))[0]
    P["hood_row"] = int(hy_.min()) - 1 if len(hy_) else None      # the hood's outline row in this frame's own pixels (for the hooks)
    fx = FX(B["dep"], solid)
    if V["ambient"] and C["calm"]:
        V["ambient"](fx, P, C)
    if V["attack"] and C["anim"] == "attack":
        V["attack"](fx, P, C)
    if V["death"] and C["anim"] == "death":
        V["death"](fx, P, C)
    ringm = ~solid & grow(solid)
    fb = fx.back.copy()
    fb[solid | ringm] = 0
    halo = np.zeros_like(solid)
    if fx.halo >= 1:
        halo = (fb == 0) & grow(fb >= FX.OUTER) & ~solid & ~ringm
        img[halo] = C_FX[FX.DIM]
    for k_ in range(1, 6):
        img[fb == k_] = C_FX[k_]
    img[ringm] = C_OUT
    # the string: a hard 1 px line from nock to nock (through the string hand while he draws), no outline of its own.
    # It is hidden where something nearer stands in front of it; an outline pixel belongs to the part that casts it.
    strm = np.zeros(solid.shape, dtype=bool)
    segs = [(P["tip_u"], P["tip_d"])] if P["nock"] is None else [(P["tip_u"], P["nock"]), (P["nock"], P["tip_d"])]
    near_d = np.where(solid, B["dep"], 99.0)
    ring_d = np.minimum.reduce([shifted(near_d, dy, dx, 99.0) for dy, dx in N4])       # the depth of what an outline pixel outlines
    for pa, pb in segs:
        da, db = cam_depth(pa), cam_depth(pb)
        for x_, y_, t_ in line_px(project(pa), project(pb)):
            if not (1 <= x_ < CELL - 1 and 1 <= y_ < CELL - 1):
                continue
            d_ = da + (db - da) * t_
            if solid[y_, x_]:
                if B["dep"][y_, x_] < d_ - 0.010 or B["grp"][y_, x_] in (G_BOW, G_ARROW):
                    continue
            elif ringm[y_, x_] and ring_d[y_, x_] < d_ - 0.010:
                continue
            strm[y_, x_] = True
    img[strm] = C_STRING
    for k_ in range(1, 6):
        img[fx.front == k_] = C_FX[k_]
    img[:1, :] = -1
    img[-1:, :] = -1

    # soft reference (what the picture "really" is, for the flicker test)
    ref = np.concatenate([B["nrm"] * B["cov"][..., None], B["cov"][..., None],
                          (reg.astype(float) / NREG * (B["cov"] > 0))[..., None], fb[..., None] / 5.0, fx.front[..., None] / 5.0,
                          strm[..., None].astype(float), np.full(solid.shape + (1,), float(C["eyes"]))], -1)
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line, eye=eye_at), ref


def to_rgba(idx):
    pal = np.array([hex_rgb(h) + (255,) for h in PAL] + [(0, 0, 0, 0)], dtype=np.uint8)
    return pal[np.where(idx < 0, len(PAL), idx)]


# -------------------------------------------------------------------- render --
S_VIEW = {}


def seat(deg):
    """Every direction stands on the same ground row AND is the same height: each view gets its own scale (within
    a few per cent) and its own origin row, fitted so that the hood's point lands on TOP_ROW and the feet on
    BOT_ROW -- and then, if the family has a body_scale, all eight are scaled together so that their mean is that
    (the hood's point then lands wherever this variant's hood puts it). Sets S_PX, PXZ and AY; returns AY."""
    global AY, S_PX, PXZ

    def fit(deg_):
        global AY, S_PX, PXZ
        S_PX, AY = 50.0, -1e5
        for _ in range(3):       # (px_up depends on the scale: settle it)
            PXZ = 1.0 / (S_PX * math.cos(ELEV))
            W = pose("idle", 0, deg_)["W"]
            S_PX = (BOT_ROW - 0.1 - (TOP_ROW + 1.15)) / (_top_of(W) - float((W @ UPV).min()))
        return S_PX

    if BODY_SCALE and not S_VIEW:
        # THE FAMILY'S BODY SCALE (variants/archer.py, body_scale): the mean, over the eight views, of the pixels one model
        # unit takes. The variant keeps its own fit from view to view (every view the same height: each view's share of
        # the mean is what the fit to a top row gives it), and the whole of it is scaled so that the mean is body_scale.
        # So all four bodies are one size, whatever their hoods; top_row no longer sets the size.
        fits = {d_: fit(d_) for _, d_ in ALL_DIRS}
        k_ = BODY_SCALE * len(fits) / sum(fits.values())
        S_VIEW.update({d_: s_ * k_ for d_, s_ in fits.items()})
    if deg not in S_VIEW:
        S_VIEW[deg] = fit(deg)
    S_PX = S_VIEW[deg]
    PXZ = 1.0 / (S_PX * math.cos(ELEV))
    AY = -1e5                # (no ground row yet: nothing is held above it while it is being found)
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, deg)["W"] @ UPV).min())
    return AY


if "--probe" in ARGV:      # where the parts land on screen in each still (rows and columns), for checking a pose by numbers
    for dname, deg in DIRS:
        seat(deg)
        Wp = pose("idle", 0, deg)["W"]
        for p in PARTS:
            sc = project(Wp[sl(p["name"])])
            print(f"[probe] {dname:>2} {p['name']:<12} cols {sc[:, 0].min():5.1f}..{sc[:, 0].max():5.1f}  rows {sc[:, 1].min():5.1f}..{sc[:, 1].max():5.1f}")
cells, refs, bodyrows, idle0, hood = {}, {}, {}, {}, {}
seed0 = {}                 # dir -> the shading state the idle's first frame was seeded with (the walking shot starts from it too)
AY_VIEW = {}
for dname, deg in DIRS:
    AY_VIEW[dname] = seat(deg)
    print(f"{TAG} {dname}: scale {S_PX:.2f} px/unit")
    if dname == DIRS[-1][0] and len(S_VIEW) == len(ALL_DIRS):
        print(f"{TAG} body scale, the mean of the eight views: {sum(S_VIEW.values()) / len(S_VIEW):.4f} px/unit")
    for anim in (["idle"] if QUICK else ANIMS):
        AY = AY_VIEW[dname]
        if anim == "walk":       # the feet land nearer the camera than they stand: the cycle is seated on its lowest frame
            AY = -1e5
            AY = BOT_ROW - 0.1 + S_PX * min(float((pose("walk", f_, deg)["W"] @ UPV).min()) for f_ in range(FRAMES))
            if abs(AY_VIEW[dname] - AY) > 0.05:
                print(f"{TAG} {dname} walk is seated {AY_VIEW[dname] - AY:+.1f} px against the still")
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = pose(anim, f, deg)
            bufs[f] = (cast(P["W"]), P)
            if anim in ("attack", "walk_attack") and f not in (0, FRAMES - 1):
                despeck(bufs[f][0])
            stamp_arrow(bufs[f][0], P)
        state = None
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs:
                if anim == "idle" and f == 0:
                    seed0[dname] = state
                if anim == "walk_attack":
                    # frames 0 and 7 are the still from the hips up: shaded from the very state the still was shaded from,
                    # so the upper body comes out as the still's own pixels; 1-6 follow on as the attack's do. Then the
                    # picture goes down by the bob (it was cast with the ground raised instead: walk_under).
                    if f in (0, FRAMES - 1):
                        state = seed0.get(dname)
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                    img = shifted(img, int(bufs[f][1]["C"]["ground"]), 0, -1)
                    ref = shifted(ref, int(bufs[f][1]["C"]["ground"]), 0, 0.0)
                elif f in (0, FRAMES - 1) and anim == "attack" and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]      # the very picture the idle shows: no pop going in or coming out
                elif f == 0 and anim == "death" and (dname, "idle") in idle0:
                    img, state, ref = idle0[(dname, "idle")]
                elif f == FRAMES - 1 and anim == "death":
                    pass                                          # the last two frames are one picture: he lies still
                else:
                    img, state, ref = shade(bufs[f][0], bufs[f][1], state)
                if DBG_PX and DBG_PX[:3] == [dname, anim, str(f)]:       # --dbg-px dir,anim,frame,x,y: what won that pixel
                    xq, yq = int(DBG_PX[3]), int(DBG_PX[4])
                    bq = bufs[f][0]
                    for dy_ in (-1, 0, 1):
                        print(f"{TAG} dbg row {yq + dy_}: " + "  ".join(
                            f"{REGIONS[bq['reg'][yq + dy_, xq + dx_]][0] if bq['reg'][yq + dy_, xq + dx_] >= 0 else '-'}/"
                            f"{GROUPS[bq['grp'][yq + dy_, xq + dx_]]}/{bq['dep'][yq + dy_, xq + dx_]:.3f}" for dx_ in (-1, 0, 1)))
                if f == 0 and anim == "idle":
                    idle0[(dname, "idle")] = (img, state, ref)
                cells[(dname, anim, f)] = img
                refs[(dname, anim, f)] = ref
                gr_ = bufs[f][0]["grp"]
                rows_ = np.nonzero((state["solid"] & (gr_ != G_BOW) & (gr_ != G_ARROW) & (gr_ != GROUPS.index("extra"))).any(1))[0]
                bodyrows[(dname, anim, f)] = (int(rows_.min()) - 1, int(rows_.max()) + 1)
                hy_, hx_ = np.nonzero(state["solid"] & (gr_ == G_HEAD))
                hood[(dname, anim, f)] = (int(hy_.min()) - 1, float(hx_.mean())) if len(hy_) else (0, 0.0)
    print(f"{TAG} {dname} done ({time.time() - T0:.0f}s)", flush=True)
RENDER_S = time.time() - T0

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
    undeclared = [c_ for c_ in out_ if c_ not in {h.lower() for h in V["new_colours"]}]
    print(f"{TAG} roster master palette: {len(master)} colours over {n_st} stills; this unit uses {len(used)}, "
          f"{len(out_)} outside it: {out_}" + (f"  NOT DECLARED in new_colours: {undeclared}" if undeclared else ""))
    alphas = sorted({int(a_) for v_ in cells.values() for a_ in np.unique(to_rgba(v_)[..., 3])})
    print(f"{TAG} alpha values in the cells: {alphas}")
CUR = {}
for d_ in ("se", "ne"):
    p_ = os.path.join(PIX, f"{UNIT}_{d_}.png")
    if os.path.exists(p_):
        CUR[d_] = load_rgba(p_)
for d_ in ("se", "ne"):
    if (d_, "idle", 0) not in cells or d_ not in CUR:
        continue
    cy_, cx_ = np.nonzero(CUR[d_][..., 3] > 0)
    ny_, nx_ = np.nonzero(cells[(d_, "idle", 0)] >= 0)
    bt_, bb_ = bodyrows[(d_, "idle", 0)]
    print(f"{TAG} {d_}: current sprite rows {cy_.min()}..{cy_.max()} = {cy_.max() - cy_.min() + 1} px, cols {cx_.min()}..{cx_.max()}; "
          f"new body (no bow, no extras) rows {bt_}..{bb_} = {bb_ - bt_ + 1} px; whole sprite rows {ny_.min()}..{ny_.max()}, "
          f"cols {nx_.min()}..{nx_.max()}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        im = cells[(dname, "idle", 0)]
        ys, xs = np.nonzero(im >= 0)
        bt_, bb_ = bodyrows[(dname, "idle", 0)]
        print(f"{TAG} {dname:>2} still: rows {ys.min()}..{ys.max()} cols {xs.min()}..{xs.max()}; body rows {bt_}..{bb_} = {bb_ - bt_ + 1} px")
for d_, _deg in DIRS:      # no pop, and the settled end of the death, by count
    if all((d_, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"{TAG} {d_:>2} pixels differing: attack 0 vs idle 0 = {df((d_, 'attack', 0), (d_, 'idle', 0))}, "
              f"attack 7 vs idle 0 = {df((d_, 'attack', 7), (d_, 'idle', 0))}, death 0 vs idle 0 = {df((d_, 'death', 0), (d_, 'idle', 0))}, "
              f"death 6 vs 7 = {df((d_, 'death', 6), (d_, 'death', 7))}, walk 0 vs idle 0 = {df((d_, 'walk', 0), (d_, 'idle', 0))}")
worst = {"attack": (99, None), "death": (99, None)}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim in worst and m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} frame {f}")
    if m < 3 or ys.max() > (BOT_ROW + 4 if anim == "attack" else BOT_ROW) or (anim == "idle" and ys.max() != BOT_ROW):
        print(f"{TAG} WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for dname, _ in DIRS:
    for anim in ("attack", "death"):
        if (dname, anim, 0) in cells:
            ms = []
            for f in range(FRAMES):
                ys, xs = np.nonzero(cells[(dname, anim, f)] >= 0)
                ms.append(f"{f}:L{xs.min()} T{ys.min()} R{CELL - 1 - xs.max()} B{ys.max()}")
            print(f"{TAG} {dname} {anim} margins  " + "  ".join(ms))
for dname, _ in DIRS:      # the hood through the attack: its top row and its centre column, by frame (the centre must not travel)
    if (dname, "attack", 0) in cells:
        print(f"{TAG} {dname:>2} attack, hood top row / hood centre column by frame: " +
              " ".join(f"{f}:{hood[(dname, 'attack', f)][0]}/{hood[(dname, 'attack', f)][1]:.0f}" for f in range(FRAMES)))
for a_, (m_, w_) in worst.items():
    if w_:
        print(f"{TAG} smallest cell margin (left, right, top) in the {a_}: {m_} px ({w_})")
for dname, deg_ in DIRS:   # the walking shot against the attack: its upper half must be the attack's, a bob lower
    if (dname, "walk_attack", 0) in cells and (dname, "attack", 0) in cells:
        mid = (bodyrows[(dname, "idle", 0)][0] + BOT_ROW) // 2 if (dname, "idle", 0) in bodyrows else (TOP_ROW + BOT_ROW) // 2
        out_ = []
        for f in range(FRAMES):
            up = W_TOP - W_BOB[f]
            a_, b_ = shifted(cells[(dname, "attack", f)], up, 0, -1), cells[(dname, "walk_attack", f)]
            ys, xs = np.nonzero(b_ >= 0)
            out_.append(f"{f}:{int((a_[:mid + up] != b_[:mid + up]).sum())}/{int((a_[mid + up:] != b_[mid + up:]).sum())} B{ys.max()}")
        print(f"{TAG} {dname:>2} walk_attack vs the attack moved down by the bob, px differing above/below row {mid} (+bob), "
              f"and the lowest row: " + "  ".join(out_))


def flicker(dname, anim):
    """Per frame step: pixels changed / pixels changed although the buffers under
    them (and under all eight neighbours) did not move."""
    n = FRAMES
    pairs = [(t, (t + 1) % n) for t in range(n if anim in ("idle", "walk", "walk_attack") else n - 1)]
    ch, un = 0, 0
    for a, b in pairs:
        d = cells[(dname, anim, a)] != cells[(dname, anim, b)]
        still_ = np.abs(refs[(dname, anim, a)] - refs[(dname, anim, b)]).max(-1) < 0.012
        moving = grow(~still_, N8)
        ch += int(d.sum())
        un += int((d & ~moving).sum())
    return ch / len(pairs), un / len(pairs)


if not QUICK:
    for anim in ANIMS:
        print(f"[flicker] {anim:6s} changed/step | changed over a still picture: " +
              "  ".join(f"{d} {flicker(d, anim)[0]:.0f}|{flicker(d, anim)[1]:.1f}" for d, _ in DIRS))

# -------------------------------------------------------------------- output --
os.makedirs(OUT, exist_ok=True)
done_anims = [a for a in ANIMS if not QUICK]
for dname, _ in DIRS:
    if "idle" in done_anims or QUICK:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in done_anims:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))
    for a in done_anims:   # review sheets: one clip in one view, 5x, frames 0-3 over 4-7, on dark (the ground row marked)
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK)
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            c[:, 0, :3] = (48, 48, 54)
            fr.append(c[4:78])
        save_rgba(os.path.join(VIEWS, f"{a}_{dname}.png"),
                  big(np.concatenate([np.concatenate(fr[:4], 1), np.concatenate(fr[4:], 1)], 0), 5))

COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
for a in done_anims:       # one sheet an animation: a row a direction, all eight frames, 3x
    rows_ = []
    for dname in [d for d in COMPASS if (d, a, 0) in cells]:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("s", "e", "n", "w") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(c[2:78])
        rows_.append(np.concatenate(fr, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 3))

have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
if have("se") and have("ne") and len(CUR) == 2:
    new = {d: to_rgba(cells[(d, "idle", 0)]) for d in ("se", "ne")}
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([CUR["se"], new["se"], CUR["ne"], new["ne"]], lambda c: c[6:78, 4:76], 4, (BG_DARK, BG_SAND)))
if all(have(d) for d in COMPASS):      # the eight stills in compass order, on dark and on sand; and at the game's size
    stills = [to_rgba(cells[(d, "idle", 0)]) for d in COMPASS]
    save_rgba(os.path.join(OUT, "eight.png"), sheet(stills, lambda c: c[6:78, 4:76], 4, (BG_DARK, BG_SAND)))
    save_rgba(os.path.join(OUT, "at_1x.png"), big(sheet(list(CUR.values()) + stills, lambda c: c[6:78, 4:76], 1, (BG_DARK, BG_SAND)), 1))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):      # the eight corpses
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], lambda c: c[36:78, 2:78], 4, (BG_DARK, BG_SAND)))
if have("se"):
    row = [to_rgba(cells[("se", "idle", 0)])] + [load_rgba(n) for n in LINEUP if os.path.exists(n)]
    save_rgba(os.path.join(OUT, "lineup.png"), sheet(row, lambda c: c[6:78, 4:76], 4, (BG_DARK, BG_SAND)))
for d in [d for d, _ in DIRS if have(d)]:
    z = to_rgba(cells[(d, "idle", 0)])[6:76, 4:76]
    save_rgba(os.path.join(VIEWS, f"zoom_{d}.png"), np.concatenate([big(flat(z, bg), 8) for bg in (BG_DARK, BG_SAND)], 1))
stills = [to_rgba(cells[(d, "idle", 0)]) for d in COMPASS if have(d)]
if len(stills) > 1:
    save_rgba(os.path.join(VIEWS, "stills.png"), sheet(stills, lambda c: c[6:78, 4:76], 5 if len(stills) <= 4 else 4, (BG_DARK, BG_SAND)))

if not PARTIAL:
    family_sheet()
if not PARTIAL and "--no-gif" not in ARGV:      # every clip of every direction, moving: a row a direction
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print(TAG, (res.stdout or res.stderr).strip())
    except Exception as ex:
        print(TAG, "gif failed:", ex)
print(f"{TAG} done in {time.time() - T0:.0f}s (ray casting and shading {RENDER_S:.0f}s) -> {OUT}")
