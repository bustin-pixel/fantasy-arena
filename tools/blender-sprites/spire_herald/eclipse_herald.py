"""Eclipse Herald (unit id `eclipse_herald`) -- the rare of the Eclipse Spire: a tall calm spirit of dawn between a wing of light
and a wing of night.

Started as a copy of ../seraph/seraph.py (which, unchanged, redraws the game's Seraph byte for byte: 48 files of 48). The camera,
the light, the ray caster, the hard tones, the overlap lines, the outline and the export are that script's; the body, the wings,
the palette, the poses, the death and the way in are new, and nothing of the Seraph is in it.

  tools/blender-sprites/spire_herald/run.sh [--quick | --dirs se,ne | --anims attack | --enter | --no-gif | --ss 4 | --out DIR]

WHO IT IS
  A column of light blue cloth that ends in ragged tips over the ground: no feet, it hovers. A veil of paler blue is drawn over the
  head and falls down the back; in it a smooth face without a mouth and two calm white-gold eyes. A thin gold ring, tilted, over the head.
  On its LEFT a wing of light, on its RIGHT the same wing in night with a moon-white edge. Over the open right hand a small dark moon,
  over the open left hand a small sun.

HOW THE WINGS ARE MADE
  Every feather is a thin plate of its own on the bones of the wing (arm, hand), so a wing opens and closes the way a wing does: the
  bones turn, the feathers fan. The line between two feathers is painted on the feather (so it cannot crawl); the pale edge is read off
  the picture. Which wing is the far one, and so a tone darker, is decided once per view.

Output (./out, same contract as the game): cell 80 x 80 RGBA, alpha 0 or 255, anchor (40, 72), it floats 4 px above that row.
out/enter: eclipse_herald_light.png (4 x 80, facing w), eclipse_herald_dark.png (4 x 80, facing e), eclipse_herald_s_merge.png
(16 x 112, anchor (56, 104)).

  --scale 1.5      the same figure rendered larger (the rare as the dungeon meets him: cell 120, ground point (60, 112), the merge strip in
                   168), for ./out_big; the pixels stay as big as everybody's. What is stamped in whole pixels (eyes, sun, moon, ring,
                   flash) has a drawing of its own for that size. Without it nothing here changes: 51 pictures of 51 as they were.
  --cell 160       another cell; the ground point is always (cell / 2, cell - 8)

Model axes: X = side (+X is its LEFT), -Y = front, Z = up. Everything is written in sprite pixels; H(rows) is a height that shows as
`rows` pixels.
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
UNIT = "eclipse_herald"


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)
QUICK = "--quick" in ARGV

# ------------------------------------------------------- the sprite contract --
SC = float(arg("--scale", 1))       # 1: the Herald as he was approved; 1.5: the rare, half again as big
BIG = SC > 1


def px(n):
    """A count of whole pixels at this scale (halves go outwards)."""
    return int(math.copysign(math.floor(abs(n) * SC + 0.5), n))


CELL = int(arg("--cell", 8 * math.ceil(80 * SC / 8)))
AX, AY = CELL / 2, CELL - 8.0       # the ground point is (cell / 2, cell - 8)
BOT_ROW = CELL - 8
FRAMES = 8
K = int(arg("--ss", 4))
ELEV = math.radians(30.0)
C30 = math.cos(ELEV)
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
ENTER_ON = "--enter" in ARGV or not PARTIAL
FLOORS = ("202040", "201030", "805030", "c08040", "404040")

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.50, -0.45, 0.74]); KEY /= np.linalg.norm(KEY)   # upper left, a little in front; locked to the screen
RIM = np.array([0.80, 0.52, 0.30]); RIM /= np.linalg.norm(RIM)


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


C_OUT = ci("0d0a1e")
WHITE, G1, G2, G3, G4 = (ci(c) for c in ("fffbe6", "fde68a", "fbbf24", "b9791a", "6b4310"))            # the light
N1, N2, N3, N4_, N5, N6 = (ci(c) for c in ("161230", "2e2658", "4a4080", "7d78b4", "c9cdf0", "221b44"))    # the night
B0, B1, B2, B3, B4 = (ci(c) for c in ("0b4a7a", "0c76b4", "0ea5e9", "5ccbf7", "a5e8ff"))                # the cloth
F0, F1, F2 = (ci(c) for c in ("5c8cc4", "9cc4ea", "d9ecfc"))                                           # face and hands
INSIDE = ci("083256")

# name: (deep, shadow, base, light, rim), weight in the vote, tone thresholds on N.L, flat?, rim light?
REG = {
    "robe": ((B0, B1, B2, B3, B4), 1.0, (-0.45, 0.10, 0.62), False, True),
    "sleeve": ((B0, B1, B2, B3, B4), 1.0, (-0.45, 0.10, 0.60), False, True),
    "veil": ((B1, B2, B3, B4, B4), 1.0, (-0.45, 0.12, 0.66), False, True),
    "inside": ((INSIDE,) * 5, 0.8, (0, 0, 0), True, False),
    "seam": ((B1, B1, B1, B2, B2), 0.9, (-0.9, -0.5, 0.75), False, False),
    "mouth": ((B0,) * 5, 0.8, (0, 0, 0), True, False),
    "face": ((F0, F0, F1, F2, F2), 1.5, (-0.6, -0.12, 0.72), False, False),
    "hand": ((F0, F0, F1, F2, F2), 1.5, (-0.9, -0.3, 0.50), False, False),
    "dark": ((N1,) * 5, 1.4, (0, 0, 0), True, False),
    "cord": ((G3, G3, G2, G1, G1), 1.7, (-0.9, 0.0, 0.55), False, False),
    # the wings: blade, root of the blade, the line between two feathers, the leading edge, the coverts, the tip
    "wA": ((0,) * 5, 1.0, (0, 0, 0), True, False),
    "wB": ((0,) * 5, 1.0, (0, 0, 0), True, False),
    "wL": ((0,) * 5, 1.55, (0, 0, 0), True, False),
    "wE": ((0,) * 5, 1.3, (0, 0, 0), True, False),
    "wC": ((0,) * 5, 1.0, (0, 0, 0), True, False),
    "wT": ((0,) * 5, 1.0, (0, 0, 0), True, False),
}
RNAMES = list(REG)
RI = {n: i for i, n in enumerate(RNAMES)}
NREG = len(RNAMES)
REG_W = np.array([REG[n][1] for n in RNAMES])
REG_T = np.array([REG[n][2] for n in RNAMES], dtype=float)
REG_FLAT = np.array([REG[n][3] for n in RNAMES])
REG_RIM = np.array([REG[n][4] for n in RNAMES])
REG_COL = np.array([REG[n][0] for n in RNAMES])
W0 = RI["wA"]                                           # the first of the six wing regions
#            blade root  line edge covert tip   contour that faces the light
WCOL = {("l", 0): (G1, G2, G3, WHITE, G1, G1, WHITE), ("l", 1): (G2, G3, G4, G1, G2, G2, G1),
        ("r", 0): (N2, N6, N1, N5, N3, N3, N5), ("r", 1): (N6, N1, C_OUT, N4_, N2, N2, N4_)}

GROUPS = ["", "robe", "veil", "arm_r", "arm_l", "hand_r", "hand_l", "wing_l", "wing_r", "heap", "feather_l", "feather_r"]
GI = {g: i for i, g in enumerate(GROUPS)}


# ----------------------------------------------------------------- helpers ---
def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return np.asarray(a, dtype=float) * (1 - t) + np.asarray(b, dtype=float) * t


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


def xform(M, P):
    P = np.asarray(P, dtype=float)
    return P @ M[:3, :3].T + M[:3, 3]


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + SC * P[..., 0], AY - SC * (P @ UPV)], -1)


# ------------------------------------------------------------ mesh builder ----
class Acc:
    """The triangles of one frame. A = six numbers a vertex carries for the painted marks (see decals)."""

    def __init__(s):
        s.V, s.F, s.rf, s.rb, s.g, s.sm, s.ca, s.A, s.n = [], [], [], [], [], [], [], [], 0

    def add(s, V, F, rf, rb, group, A=None, smooth=True, caster=True):
        V, F = np.asarray(V, dtype=float), np.asarray(F, dtype=np.int64)
        s.V.append(V); s.F.append(F + s.n)
        s.rf.append(np.full(len(F), RI[rf]) if isinstance(rf, str) else rf)
        s.rb.append(np.full(len(F), RI[rb]) if isinstance(rb, str) else rb)
        s.g.append(np.full(len(F), GI[group])); s.sm.append(np.full(len(F), smooth)); s.ca.append(np.full(len(F), caster))
        s.A.append(np.zeros((len(V), 6)) if A is None else np.asarray(A, dtype=float))
        s.n += len(V)

    def done(s):
        return dict(V=np.concatenate(s.V), F=np.concatenate(s.F), rf=np.concatenate(s.rf), rb=np.concatenate(s.rb),
                    g=np.concatenate(s.g), sm=np.concatenate(s.sm), ca=np.concatenate(s.ca), A=np.concatenate(s.A))


def ring_faces(nr, seg, cap0=False, cap1=False):
    F = []
    for j in range(nr - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            F += [(a, b, b + seg), (a, b + seg, a + seg)]
    n = nr * seg
    if cap0:
        F += [(n, (i + 1) % seg, i) for i in range(seg)]
        n += 1
    if cap1:
        o = (nr - 1) * seg
        F += [(n, o + i, o + (i + 1) % seg) for i in range(seg)]
    return np.array(F, dtype=np.int64)


def outward(V, F, C):
    """One winding for the whole shell: away from C (a centre per face)."""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return F if (n * (V[F].mean(1) - C)).sum() >= 0 else F[:, ::-1]


def ellipsoid(c, r, U=20, Vn=12):
    V, A = [], []
    for j in range(Vn + 1):
        v = -math.pi / 2 + math.pi * j / Vn
        for i in range(U):
            u = 2 * math.pi * i / U
            d = (math.cos(v) * math.cos(u), math.cos(v) * math.sin(u), math.sin(v))
            V.append((c[0] + r[0] * d[0], c[1] + r[1] * d[1], c[2] + r[2] * d[2]))
            A.append(d + (0, 0, 0))
    V, F = np.array(V), ring_faces(Vn + 1, U)
    return V, outward(V, F, np.array(c, dtype=float)), np.array(A)


# ------------------------------------------------------------------- body -----
WAIST, NECKH = 31.0, 46.0
RT_N, RT_M = 96, 26
# rows above the ground: half width, half depth, y of the middle
ROBE = [(45.5, 2.8, 2.6, 0.4), (43.6, 5.6, 4.0, 0.3), (41.0, 7.0, 4.8, 0.2), (37.0, 6.5, 4.9, 0.0), (32.5, 5.3, 4.5, 0.0), (27.0, 5.7, 5.0, 0.0),
        (20.0, 6.9, 6.0, 0.0), (13.0, 7.9, 6.9, 0.0), (6.0, 8.5, 7.4, 0.0)]
TIPS = 9                                               # ragged tips round the hem


def hem_rows(a):
    k = a / (2 * math.pi) * TIPS + 0.30 + 0.18 * math.sin(a * 2 + 0.7)
    i = int(math.floor(k)) % TIPS
    t = abs((k - math.floor(k)) * 2 - 1)               # 0 in the middle of a tip, 1 between two
    return 7.0 + 2.2 * hash1(i * 3 + 5) + 5.6 * t ** 1.15


def robe_rest():
    hs = np.array([r[0] for r in ROBE])[::-1]
    cols = [np.array([r[k] for r in ROBE])[::-1] for k in (1, 2, 3)]
    V, A = [], []
    for j in range(RT_M + 1):
        v = j / RT_M
        for i in range(RT_N):
            a = 2 * math.pi * i / RT_N
            h = 45.5 + (hem_rows(a) - 45.5) * v ** 0.95
            rx, ry, cy = (np.interp(h, hs, c) for c in cols)
            low = min(max((36.0 - h) / 28.0, 0.0), 1.0)
            fold = 1.0 + 0.12 * low * math.cos(7 * a + 0.5) + 0.04 * low * math.cos(11 * a + 2.0)
            V.append((rx * fold * math.sin(a), cy - ry * fold * math.cos(a), H(h)))
            A.append((math.sin(a), -math.cos(a), v, h, 0, 0))
    return np.array(V), ring_faces(RT_M + 1, RT_N), np.array(A)


ROBE_V, ROBE_F, ROBE_A = robe_rest()
ROBE_F = outward(ROBE_V, ROBE_F, np.stack([np.zeros(len(ROBE_F)), np.zeros(len(ROBE_F)), ROBE_V[ROBE_F].mean(1)[:, 2]], 1))

HEAD = np.array([0.0, -0.5, H(52.2)])
HEAD_R = (4.9, 5.2, H(6.0))
HEAD_V, HEAD_F, HEAD_A = ellipsoid(HEAD, HEAD_R, 28, 18)
FACE_P = HEAD + (0.0, -5.4, H(-0.6))                   # the point between and a little below the eyes: the stamps hang on it

# the veil's fall: from the back of the head over the shoulders, long down the back
VEIL = [(55.0, 3.9, 4.2, 0.6), (51.5, 5.0, 5.0, 0.7), (48.5, 4.5, 4.4, 1.2), (46.0, 4.0, 3.9, 1.5), (44.2, 5.6, 4.6, 1.1), (42.4, 7.4, 5.3, 0.8), (40.0, 8.1, 5.8, 0.7), (36.0, 7.7, 5.9, 0.9),
        (30.0, 6.6, 5.9, 1.3), (25.0, 6.2, 6.0, 1.5)]
VL_N, VL_M = 48, 16


def veil_hem(a):
    b = 0.5 - 0.5 * math.cos(a)                        # 0 in front, 1 behind
    return 40.4 - 13.0 * b ** 2.2 + 0.8 * math.cos(6 * a)


def veil_rest():
    hs = np.array([r[0] for r in VEIL])[::-1]
    cols = [np.array([r[k] for r in VEIL])[::-1] for k in (1, 2, 3)]
    V, A = [], []
    for j in range(VL_M + 1):
        v = j / VL_M
        for i in range(VL_N):
            a = 2 * math.pi * i / VL_N
            h = 55.0 + (veil_hem(a) - 55.0) * v
            rx, ry, cy = (np.interp(h, hs, c) for c in cols)
            low = min(max((44.0 - h) / 14.0, 0.0), 1.0)
            f = 1.0 + 0.07 * low * math.cos(5 * a + 1.0)
            V.append((rx * f * math.sin(a), cy - ry * f * math.cos(a), H(h)))
            A.append((math.sin(a), -math.cos(a), v, h, 1, 0))
    return np.array(V), ring_faces(VL_M + 1, VL_N), np.array(A)


VEIL_V, VEIL_F, VEIL_A = veil_rest()
VEIL_F = outward(VEIL_V, VEIL_F, np.stack([np.zeros(len(VEIL_F)), np.full(len(VEIL_F), 0.8), VEIL_V[VEIL_F].mean(1)[:, 2]], 1))

SHO = np.array([6.0, 0.4, H(41.6)])                    # its left shoulder; the right one is mirrored
ARM_A, ARM_B = 8.6, 9.6
HAND_REST = np.array([14.6, -3.4, H(30.2)])             # the left wrist
ORB_UP = H(6.4)                                        # an orb's middle over the palm


def arm_mesh(S, W, sgn, bell=1.0):
    """Sleeve from the shoulder S to the wrist W, hanging open at the wrist. -> V, F, faces that are its mouth."""
    d = W - S
    L = np.linalg.norm(d)
    mx = ARM_A + ARM_B - 0.2
    if L > mx:
        W = S + d * (mx / L)
        d, L = W - S, mx
    ax = d / L
    x = (ARM_A ** 2 - ARM_B ** 2 + L * L) / (2 * L)
    h = math.sqrt(max(ARM_A ** 2 - x * x, 0.0))
    pole = np.array([0.75 * sgn, 0.55, -0.55])
    pole = unitv(pole - ax * (pole @ ax))
    E = S + ax * x + pole * h
    n, seg = 12, 14
    pts = [(1 - t) ** 2 * S + 2 * t * (1 - t) * (2 * E - 0.5 * (S + W)) + t * t * W for t in np.linspace(0, 1, n)]
    V, C = [], []
    for i, p in enumerate(pts):
        t = i / (n - 1)
        tg = unitv(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        side = unitv(np.cross(tg, (0, 0, 1.0)))
        up = np.cross(side, tg)
        r = 2.5 - 0.5 * t + 0.4 * max(t - 0.6, 0) / 0.4
        dr = bell * 6.0 * max((t - 0.42) / 0.58, 0) ** 1.35      # the sleeve hangs from the forearm
        for k in range(seg):
            a = 2 * math.pi * k / seg
            v = p + side * (r * math.cos(a)) + up * (r * math.sin(a))
            if math.sin(a) < 0:
                v = v + np.array([0, 0, -1.0]) * dr * (-math.sin(a)) ** 1.6 - tg * 0.35 * dr * (-math.sin(a)) ** 2
            V.append(v); C.append(p)
    V.append(pts[0]); V.append(pts[-1] - unitv(d) * 1.2)
    V = np.array(V)
    F = ring_faces(n, seg, True, True)
    C = np.array(C + [pts[1], pts[-2]])
    F = outward(V, F, C[F].mean(1))
    mouth = np.zeros(len(F), dtype=bool)
    mouth[-seg:] = True
    return V, F, mouth, W, unitv(W - E)


HALF_HID = {90: "l", 270: "r", 135: "r", 225: "l"}     # behind the wing or the body only its fingertips would show, loose in the air: left out as he stands and walks


def hand_parts(f, sg, n=(0.0, 0.0, 1.0)):
    """The larger figure's hand: a palm, the fingers laid together and curled a little up, a thumb. f: along the fingers, n: out of the palm."""
    f = unitv(f)
    n = unitv(np.asarray(n, dtype=float) - f * (np.asarray(n, dtype=float) @ f))
    out_ = np.cross(f, n) * -sg                        # where the thumb is
    parts = []
    for c, r, along in (((0, 0, 0), (1.45, 1.6, 0.95), f), (f * 2.1 + n * 0.55 - out_ * 0.15, (1.15, 1.55, 0.60), unitv(f + 0.50 * n)),
                        (out_ * 1.35 + f * 0.75 + n * 0.55, (0.55, 1.15, 0.55), unitv(f + 0.7 * out_ + 0.5 * n))):
        V, F, _ = ellipsoid((0, 0, 0), r, 12, 8)
        up = unitv(n - along * (n @ along))
        parts.append((V @ np.stack([np.cross(along, up), along, up]) + c, F))
    return parts


# ------------------------------------------------------------------- wings ----
W_ROOT = np.array([2.6, 4.4, H(38.0)])
SW0, SW1, SW_L = 40.0, 14.0, 32.0                      # how far back the wing sweeps: at the root, at the tip, over which span
FEATHER = [(-0.30, 0.0), (-0.46, 0.22), (-0.50, 0.55), (-0.46, 0.80), (-0.30, 0.94), (0.0, 1.0), (0.30, 0.94), (0.46, 0.80), (0.50, 0.55), (0.46, 0.22), (0.30, 0.0)]


def feather_tris():
    n = len(FEATHER)
    return np.array([(n, i, (i + 1) % n) for i in range(n)], dtype=np.int64)


FT = feather_tris()


def sweep_xy(u, sw):
    """Along the span u: how far out and how far back (the wing curves forwards again towards its tip)."""
    u = np.asarray(u, dtype=float)
    out_x, out_y = np.zeros_like(u), np.zeros_like(u)
    n = 12
    for k in range(n):
        q = u * (k + 0.5) / n
        s = np.radians(SW0 + (SW1 - SW0) * np.clip(q / SW_L, -0.2, 1.2) + sw)
        out_x += np.cos(s) * u / n
        out_y += np.sin(s) * u / n
    return out_x, out_y


# A small turn of both wings that belongs to the view (as the family turns its heads a little towards the picture): in the diagonals
# they stand a little further out, so that the far one comes out beside the head and not behind the ring.
VIEW_SWEEP = {0: 0.0, 45: -14.0, 90: 4.0, 135: -12.0, 180: 0.0, 225: -12.0, 270: 4.0, 315: -14.0}


def wing_list(C):
    """The feathers of the LEFT wing in its own plane: (tier, index, base (u, w), direction, length, width, layer)."""
    o, lift, sz = C["open"], C["lift"], C["wsize"]
    tha, thh = math.radians(47 + lift + 10 * (o - 1)), math.radians(-4 + 1.2 * lift + 26 * (o - 1))
    wr = 16.5 * sz * np.array([math.cos(tha), math.sin(tha)])
    en = wr + 7.5 * sz * np.array([math.cos(thh), math.sin(thh)])
    L1 = [15.5, 19.5, 22.0, 23.0, 23.0, 22.0, 20.5]
    out = []
    for i in range(7):
        q = i / 6
        phi = -12 - 65 * q ** 0.92
        phi = -62 + (phi + 62) * (0.45 + 0.55 * o) + lift * (1.1 - 0.6 * q) + C["droop"] * (1 - 0.4 * q)
        b = en + (wr - en) * q
        out.append((0, i, b, math.radians(phi), L1[i] * sz, 5.6 * sz, 0.10 * (6 - i)))
    L2 = [18.6, 16.8, 15.0, 13.2, 11.4]
    for j in range(5):
        q = (j + 0.8) / 5.4
        phi = -80 - 14 * q + 0.35 * lift
        out.append((0, 7 + j, wr * (1 - q), math.radians(phi), L2[j] * sz, 5.4 * sz, -0.10 * (j + 1)))
    cov = [(1, i, b + 0.0, p, L * (0.44 if i < 7 else 0.48), W * 0.92, 0.9 - 0.06 * k) for k, (_, i, b, p, L, W, _l) in enumerate(out) if i < 11]
    return out, cov, wr, en


def wing(acc, C, side, B, keep=None):
    sg = 1.0 if side == "l" else -1.0
    fl, cov, wr, en = wing_list(C)
    root = W_ROOT + C["w_off"] * (1, 1, 1)
    lay = R4(rot("x", -C["w_lay"]))

    def place(uw, layer):
        sw = C["sweep"] + VIEW_SWEEP[DEG]
        x, y = sweep_xy(uw[:, 0], sw)
        P = np.stack([x, y + 0 * x, H(1) * uw[:, 1]], 1)
        s = math.radians(28 + sw)
        P += np.outer(layer, (-math.sin(s), math.cos(s), 0.0))        # across the plate
        P = xform(lay, P) + root
        P[:, 0] *= sg
        return xform(B, P)

    grp = "wing_" + side
    parts = [f + (1,) for f in fl]
    if C["coverts"]:
        parts += [f + (1,) for f in cov] + [f + (-1,) for f in cov]   # a row on the front of the wing and one on its back
    for tier, idx, b, phi, L, W, ly, face in parts:
        if keep is not None and idx not in keep:
            continue
        d, n = np.array([math.cos(phi), math.sin(phi)]), np.array([math.sin(phi), -math.cos(phi)])     # n: towards the inner side
        pr = FEATHER + [(0.0, 0.5)]
        uw = np.array([b + d * (t * L) + n * (s * W) for s, t in pr])
        A = np.array([(s * 2, t, tier, idx, L, W) for s, t in pr])
        acc.add(place(uw, np.full(len(uw), ly * face if tier else ly * 0.5)), FT, "wA", "wA", grp, A, smooth=False, caster=False)
    # the leading edge: a slim rounded arm along the bones
    path = [np.array([-0.5, -1.0]), wr * 0.55 + (-0.5, 0.6), wr, (wr + en) / 2 + (0, 0.3), en + 0.5 * (en - wr) / max(np.linalg.norm(en - wr), 1e-6)]
    rad = [1.9, 1.9, 1.7, 1.4, 0.9]
    seg, V, Cn = 8, [], []
    for i, p in enumerate(path):
        tg = path[min(i + 1, 4)] - path[max(i - 1, 0)]
        tg = tg / np.linalg.norm(tg)
        nn = np.array([-tg[1], tg[0]])
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append((*(p + nn * rad[i] * math.cos(a)), rad[i] * 0.9 * math.sin(a))); Cn.append((*p, 0.0))
    V = np.array(V)
    P = place(V[:, :2], V[:, 2])
    acc.add(P, ring_faces(5, seg), "wE", "wE", grp, np.tile((0, 0, 2, 0, 0, 0), (len(P), 1)), smooth=False, caster=False)


QUILL = [(-0.10, 0.0), (-0.12, 0.13), (-0.40, 0.24), (-0.50, 0.45), (-0.44, 0.68), (-0.24, 0.90), (0.0, 1.0), (0.24, 0.90), (0.44, 0.68), (0.50, 0.45), (0.12, 0.13)]


def loose_feather(acc, side, base, d, nrm, L, W, bend=0.0, group=None):
    """One feather anywhere: base point, direction, the way its flat looks."""
    d, nrm = unitv(d), unitv(nrm)
    s_ = np.cross(d, nrm)
    pr = QUILL + [(0.0, 0.5)]
    V = np.array([np.asarray(base) + d * (t * L) + s_ * (s * W + 0.10 * L * (4 * t * (1 - t) - 0.5)) + nrm * (bend * 4 * t * (1 - t)) for s, t in pr])
    A = np.array([(s * 2, t, 3, 20, L, W) for s, t in pr])
    acc.add(V, FT, "wA", "wA", group or "feather_" + side, A, smooth=False, caster=False)


# rows above the ground: x of the middle, half width
COC = [(61.5, 5.6, 0.3), (60.6, 5.7, 2.2), (58.5, 5.9, 4.0), (54.0, 6.1, 5.9), (47.0, 6.2, 6.9), (38.0, 5.8, 6.8), (28.0, 4.9, 5.8), (18.0, 3.7, 4.4), (10.0, 2.5, 2.9), (5.5, 1.5, 1.4),
       (3.5, 1.1, 0.2)]


def cocoon(acc, B):
    """Both wings folded round in front: two long closed shells that meet in the middle, their feathers painted on (see decals)."""
    hs = np.array([c[0] for c in COC])[::-1]
    cx_, rx_ = (np.array([c[k] for c in COC])[::-1] for k in (1, 2))
    nr, seg = 40, 32
    for side, sg in (("r", -1.0), ("l", 1.0)):
        V, A = [], []
        for j in range(nr):
            h = 3.5 + 58.0 * j / (nr - 1)
            cx, rx = np.interp(h, hs, cx_), np.interp(h, hs, rx_)
            for k in range(seg):
                a = 2 * math.pi * k / seg
                V.append((sg * (cx + rx * math.sin(a)), 0.5 - (0.8 * rx + 1.0) * math.cos(a), H(h)))
                A.append((math.sin(a), -math.cos(a), 9, h, 0, 0))
        V, F = np.array(V), ring_faces(nr, seg)
        F = outward(V, F, np.stack([V[F].mean(1)[:, 0] * 0 + sg * 5.0, 0 * F[:, 0] + 0.5, V[F].mean(1)[:, 2]], 1))
        acc.add(xform(B, V), F, "wA", "wA", "wing_" + side, A, smooth=False, caster=False)


# ---- what is left: a heap of blue cloth, the empty veil on top of it
def heap(acc, R, tall, wide):
    nu, nv = 96, 16
    V, A = [], []
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu):
            a = 2 * math.pi * i / nu
            tip = abs(((a / (2 * math.pi) * 10 + 0.25 * math.sin(3 * a)) % 1.0) * 2 - 1)
            rr = (12.4 + 1.6 * math.cos(3 * a + 1.0) + 1.0 * math.cos(5 * a) + 3.4 * (1 - tip) * v ** 4) * wide
            fold = math.sin(7 * a + 2.2 * v + 0.8 * math.sin(2 * a))
            z = tall * (1 - v ** 1.7) + (1.0 + 0.09 * tall) * fold * 4 * v * (1 - v) * (0.4 + 0.6 * v)
            rr *= 1 + 0.07 * fold * v
            V.append((rr * v * 1.16 * math.cos(a), rr * v * 0.80 * math.sin(a), max(H(z), 0.0) if v < 1 else 0.0))
            A.append((math.cos(a), math.sin(a), v, 0, 2, 0))
    V, F = np.array(V), ring_faces(nv + 1, nu)
    F = outward(V, F, np.tile((0, 0, -20.0), (len(F), 1)))
    acc.add(xform(R, V), F, "robe", "inside", "heap", A)
    # the veil: fallen in on itself, its opening an empty dark hollow
    Vv, Fv, Av = ellipsoid((0, 0, 0), (7.4 - 0.05 * tall, 5.4, H(1.0 + 0.20 * tall)), 28, 14)
    Av[:, 4] = 3
    off = min(max((18.5 - tall) / 12.0, 0.0), 1.0)                  # it slides off to one side as the heap goes down
    M = R @ T((-1.0 - 4.5 * off, -1.0 - 1.0 * off, H(tall * (0.80 - 0.10 * off)))) @ R4(rot("y", -10 - 12 * off) @ rot("x", 16) @ rot("z", 20 * off))
    acc.add(xform(M, Vv), Fv, "veil", "veil", "veil", Av)


# ------------------------------------------------------------ painted marks ----
LINE_K = {90: 1.8, 270: 1.8}                           # a wing seen nearly edge-on: its lines must stay whole on the larger figure


def decals(reg, A, g, backf):
    """Marks painted on the parts themselves, looked up ray by ray."""
    reg = reg.copy()
    wg = (g == GI["wing_l"]) | (g == GI["wing_r"]) | (g == GI["feather_l"]) | (g == GI["feather_r"])
    if wg.any():
        s, t, tier, idx, L, W = A[wg].T
        # inner feathers lie on the front, outer ones on the back: the line runs along the edge that lies on top
        left = (g[wg] == GI["wing_l"]) | (g[wg] == GI["feather_l"])
        s = np.where(backf[wg] == left, s, -s)
        last = np.where(backf[wg] == left, idx > 0.5, np.abs(idx - 11) > 0.5)
        r = np.full(s.shape, RI["wA"])
        fl = tier < 0.5
        r[fl & (t < 0.60)] = RI["wB"]
        r[fl & (t > 0.86)] = RI["wT"]
        lw = 1.00 / np.maximum(W * 0.5, 0.1) / SC * (LINE_K.get(DEG, 1.15) if BIG else 1.0)                  # one pixel, as a part of the half width
        r[fl & (s < -1.0 + 1.35 * lw * np.where(t > 0.8, 0.6, 1.0)) & last & (t > np.where(idx < 6.5, 0.56, 0.50))] = RI["wL"]        # each feather's outer edge: the line to its neighbour
        cv = (tier > 0.5) & (tier < 1.5)
        r[cv] = RI["wC"]
        r[cv & (t > 0.84)] = RI["wL"]
        r[(tier > 1.5) & (tier < 2.5)] = RI["wE"]
        coc = tier > 8                                        # the closed wings: long feathers below, two rows of coverts, the bone on top
        if coc.any():
            x_, h_ = s, idx
            x_ = np.where(left, 1, 1) * A[wg][:, 0]
            sc = lambda n, ph_: np.abs(((x_ * n + ph_) % 1.0) * 2 - 1)      # 0 at a feather's middle, 1 between two
            low = h_ < 36.0 + 2.6 * sc(1.6, 0.0)
            mid = ~low & (h_ < 47.0 + 2.2 * sc(1.6, 0.5))
            top = ~low & ~mid
            q = np.full(x_.shape, RI["wA"])
            q[low & (h_ > 27)] = RI["wB"]
            q[low & (h_ < 12)] = RI["wT"]
            q[low & (sc(1.9, 0.5) < (0.20 if BIG else 0.24)) & (h_ < 33)] = RI["wL"]
            q[mid] = RI["wC"]
            q[mid & (h_ < 36.0 + 1.5 / SC + 2.6 * sc(1.6, 0.0))] = RI["wL"]
            q[mid & (h_ > 44.5)] = RI["wB"]
            q[top] = RI["wC"]
            q[top & (h_ < 47.0 + 1.5 / SC + 2.2 * sc(1.6, 0.5))] = RI["wL"]
            q[top & (h_ > 56.0 - 3.0 * x_)] = RI["wE"]
            r = np.where(coc, q, r)
        one = (tier > 2.5) & (tier < 8)                       # a loose feather: its quill is the line
        r[one] = RI["wA"]
        r[one & (np.abs(s) < 0.9 * lw)] = RI["wL"]
        reg[wg] = r
    vl = (g == GI["veil"]) & (reg == RI["veil"])
    head = vl & (A[:, 4] < 0.5)
    nx, ny, nz = A[:, 0], A[:, 1], A[:, 2]
    oval = (nx / 0.72) ** 2 + ((nz + 0.16) / 0.74) ** 2
    reg[head & (ny < -0.10) & (oval < 1.55)] = RI["seam"]
    reg[head & (ny < -0.18) & (oval < 1)] = RI["face"]
    fall_ = vl & (A[:, 4] > 0.5) & (A[:, 4] < 1.5)
    reg[fall_ & (A[:, 2] > 0.945)] = RI["cord"]
    # on its back, between the wings: a small eclipse
    mk = np.hypot(A[:, 0] * 7.8, (A[:, 3] - 36.0) * 1.0) if DEG == 180 else np.full(len(A), 99.0)
    reg[fall_ & (ny > 0.3) & (mk < 3.0)] = RI["cord"]
    reg[fall_ & (ny > 0.3) & (mk < 1.7)] = RI["dark"]
    hp = vl & (A[:, 4] > 2.5)
    hollow = ((nx + 0.05) / 0.58) ** 2 + ((nz + 0.12) / 0.56) ** 2
    reg[hp & (ny < -0.2) & (hollow < 1.7)] = RI["seam"]
    reg[hp & (ny < -0.2) & (hollow < 1)] = RI["inside"]
    return reg


# -------------------------------------------------------------------- poses ---
HOVER = -2                                             # rows: where the whole figure hangs


def base_pose():
    return dict(
        b=HOVER, off=(0.0, 0.0), yaw=0.0, pitch=0.0, roll=0.0, h_yaw=0.0, h_pitch=0.0, h_roll=0.0, h_up=0.0,
        rh=HAND_REST * (-1, 1, 1), lh=HAND_REST.copy(), bell=1.0,
        stream=0.0, sway=0.0, wph=0.0, wave=0.35, squash=0.0,
        open=1.0, lift=0.0, sweep=0.0, droop=0.0, wsize=0.95, w_off=np.zeros(3), w_lay=0.0, coverts=True, keep=None, wings="lr",
        halo=2, halo_at=None, eyes=2, sun=1.0, moon=1.0, sun_d=(0, 0), moon_d=(0, 0), orbs=None, flash=0,
        tidy=0, cocoon=False, heap=None, loose=None, body=True, f=0)


BOB_I = [0, 0, 1, 2, 2, 2, 1, 0]
BOB_W = [0, 1, 1, 2, 2, 1, 1, 0]
if BIG:                                                # always whole pixels, and never two at a time
    BOB_I, BOB_W = [n / SC for n in (0, 1, 2, 3, 3, 3, 2, 1)], [n / SC for n in (0, 1, 2, 3, 3, 2, 1, 1)]


def channels(anim, f, deg=0):
    C = base_pose()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    C["f"] = f
    if BIG and anim in ("idle", "walk"):
        C["tidy"] = 18
    if anim == "idle":
        C.update(b=HOVER + BOB_I[f], wph=ph, open=1.0 + 0.10 * s, lift=5.0 * s, sweep=-5.0 * s, sway=0.5 * math.sin(ph - 0.8), wave=0.35,
                 sun_d=(0, round(1.6 * SC * s)), moon_d=(0, round(-1.6 * SC * s)))
    elif anim == "walk":
        C.update(b=HOVER + BOB_W[f], pitch=12.0, h_pitch=-7.0, stream=8.0 + 1.0 * c, wph=ph, wave=0.9, sway=0.4 * s,
                 open=0.92 + 0.10 * s, lift=-1.0 + 6.0 * s, sweep=(8.0 if deg in (0, 90, 180, 270) else 0.0) - 4.0 * s, bell=0.7,
                 rh=HAND_REST * (-1, 1, 1) + (0.5, 1.5, 2.0), lh=HAND_REST + (-0.5, 1.5, 2.0),
                 sun_d=(0, round(1.0 * SC * s)), moon_d=(0, round(-1.0 * SC * s)))
    elif anim == "attack":
        if f in (0, 7):
            return channels("idle", 0)
        hx = [13.2, 11.0, 6.2, 4.4, 4.8, 7.4, 11.6][f]
        hy = [-5.4, -8.2, -9.6, -10.6, -10.8, -9.4, -7.0][f]
        hz = [30.6, 33.0, 36.0, 37.4, 37.0, 34.4, 31.6][f]
        L = np.array([hx, hy, H(hz)])
        C.update(b=HOVER + [0, 0, -1, 1, 1, 1, 0][f], pitch=[0, -3, -5, 5, 4, 2, 0][f], h_pitch=[0, 3, 6, -3, -2, 0, 0][f],
                 lh=L, rh=L * (-1, 1, 1), bell=[1, 1, 0.9, 0.8, 0.85, 0.95, 1][f],
                 open=[1, 0.90, 0.82, 1.18, 1.16, 1.08, 1.03][f], lift=[0, 3, 5, 6, 5, 3, 1][f], sweep=[0, 6, 10, -7, -6, -3, -1][f],
                 stream=[0, -0.6, -1.4, 2.4, 2.0, 1.0, 0.3][f], wph=ph, wave=0.4,
                 orbs=[None, None, "near", "one", "one", None, None][f], flash=[0, 0, 0, 2, 1, 0, 0][f])
    elif anim == "death":
        if f == 0:
            return channels("idle", 0)
        if f == 7:
            return channels("death", 6, deg)
        if f == 1:                    # struck: thrown back, the ring jumps, the wings start
            C.update(b=HOVER + 1, pitch=-9, h_pitch=-10, lh=HAND_REST + (2.4, 1.0, 3.0), rh=HAND_REST * (-1, 1, 1) + (-2.4, 1.0, 3.0),
                     open=1.12, lift=6, sweep=-5, halo_at=("tilt", 3, 0, 24), sun_d=(px(1), px(1)), moon_d=(px(-1), px(1)), stream=-1.5, wph=1.0, wave=0.6)
        elif f == 2:                  # it sinks to the floor; the ring slides off the head; the lights fall out of the hands
            C.update(b=-3, pitch=7, h_pitch=16, lh=HAND_REST + (0.5, 1, -4), rh=HAND_REST * (-1, 1, 1) + (-0.5, 1, -4),
                     open=0.92, lift=-12, sweep=4, droop=-10, squash=0.10, halo_at=("tilt", 9, 8, 58), eyes=1, orbs="fall1", wph=2.0, wave=0.8)
        elif f == 3:                  # the eyes are out; the wings come away and sink; the robe goes into itself
            C.update(b=-5, pitch=10, h_pitch=26, lh=HAND_REST + (-2, 2, -11), rh=HAND_REST * (-1, 1, 1) + (2, 2, -11),
                     open=0.84, lift=-20, sweep=0, droop=-16, w_off=np.array([4.0, 1.5, H(-12.0)]), w_lay=26, squash=0.32,
                     halo_at=("roll", 17, 7.5, 90), eyes=0, orbs="fall2", wph=3.0, wave=1.0)
        elif f == 4:
            C.update(body=False, wings="", heap=(18.5, 0.74), halo_at=("roll", 25, 5.5, 50), eyes=0, orbs="fall3", loose=4)
        elif f == 5:
            C.update(body=False, wings="", heap=(11.5, 0.95), halo_at=("lie", 27, 1, 0), eyes=0, orbs="none", loose=5)
        else:
            C.update(body=False, wings="", heap=(6.4, 1.14), halo=0, eyes=0, orbs="none", loose=6)
    return C


HEAD_YAW = {0: 0, 45: -5, 90: -20, 135: 0, 180: 0, 225: 0, 270: 20, 315: 5}      # the family's small turn of the head towards the picture


def build(C, deg):
    """-> the frame's triangles in the world, and where the stamps hang."""
    global DEG
    DEG = deg
    ROOT = R4(rot("z", deg))
    lift_px = T((0, 0, H(round(C["b"] * SC) / SC)))
    B = T((C["off"][0], C["off"][1], 0)) @ lift_px @ T((0, 0, H(WAIST))) @ R4(ypr(C["yaw"], C["pitch"], C["roll"])) @ T((0, 0, -H(WAIST)))
    HM = B @ T((0, 0.5, H(NECKH + C["h_up"]))) @ R4(ypr(C["h_yaw"] + HEAD_YAW[deg], C["h_pitch"], C["h_roll"])) @ T((0, -0.5, -H(NECKH)))
    acc = Acc()
    q = C["squash"]

    def sink(P):
        """The robe goes into itself: lower, wider, creased."""
        if q <= 0:
            return P
        P = P.copy()
        z = P[:, 2].copy()
        lo = np.clip(1 - z / H(46), 0, 1)
        k = (1 + 2.0 * q * lo * (1.2 - lo)) * (1 + 0.16 * q * np.sin(z * 1.1))
        P[:, 0] *= k
        P[:, 1] *= k
        P[:, 2] = z * (1 - q)
        return P

    if C["body"] and not C["cocoon"]:
        V, h = ROBE_V, ROBE_A[:, 3]
        w = np.clip(h / WAIST, 0, 1) ** 1.25
        P = xform(lift_px, V)
        P = P + w[:, None] * (xform(B, V) - P)
        low = np.clip((38.0 - h) / 30.0, 0, 1.15)
        P[:, 1] += C["stream"] * low ** 1.7 + C["wave"] * 1.6 * low * np.sin(C["wph"] - 3.4 * low)
        P[:, 0] += C["sway"] * low + C["wave"] * low * np.sin(3 * np.arctan2(ROBE_A[:, 0], -ROBE_A[:, 1]) + C["wph"] - 2.0 * low)
        P[:, 2] += H(abs(C["stream"]) * 0.33 * low ** 2)
        P[:, 2] = np.maximum(P[:, 2], 0.2)
        acc.add(sink(P), ROBE_F, "robe", "inside", "robe", ROBE_A)
        hv = VEIL_A[:, 3]
        wv = np.clip((hv - 42.0) / 8.0, 0, 1)
        Pv = xform(B, VEIL_V)
        Pv = Pv + wv[:, None] * (xform(HM, VEIL_V) - Pv)
        back = np.clip(VEIL_A[:, 1], 0, 1) * np.clip((42 - hv) / 15, 0, 1)
        Pv[:, 1] += back * (0.35 * abs(C["stream"]) + 0.5 * C["wave"] * math.sin(C["wph"] - 1.4))
        acc.add(sink(Pv), VEIL_F, "veil", "inside", "veil", VEIL_A)
        acc.add(sink(xform(HM, HEAD_V)), HEAD_F, "veil", "veil", "veil", HEAD_A)
    hands = {}
    if C["body"] and not C["cocoon"]:
        for nm, sg, tgt in (("r", -1.0, C["rh"]), ("l", 1.0, C["lh"])):
            S_ = SHO * (sg, 1, 1)
            V, F, mouth, W_, fw = arm_mesh(S_, np.asarray(tgt, dtype=float), sg, C["bell"])
            rf = np.where(mouth, RI["mouth"], RI["sleeve"])
            acc.add(sink(xform(B, V)), F, rf, rf, "arm_" + nm)
            flat_ = unitv(np.array([fw[0], fw[1], fw[2] * 0.35]))
            hc = W_ + flat_ * 1.5 + (0, 0, 0.5)
            for Vh, Fh in ([ellipsoid((0, 0, 0), (1.7, 1.7, 1.2), 12, 8)[:2]] if not BIG else hand_parts(flat_, sg)[:1 if HALF_HID.get(deg) == nm and C["tidy"] else 3]):
                acc.add(sink(xform(B, Vh + hc)), Fh, "hand", "hand", "hand_" + nm, caster=False)
            hands[nm] = sink(xform(B, hc[None]))[0]
    if C["cocoon"]:
        cocoon(acc, lift_px)
    else:
        for side in C["wings"]:
            wing(acc, C, side, B, C["keep"])
    if C["heap"]:
        heap(acc, np.eye(4), *C["heap"])
    M = acc.done()
    M["V"] = xform(ROOT, M["V"])
    if C["loose"]:                              # the two feathers that are left: where they come to rest is keyed to the picture
        fa = Acc()
        for side in "rl":
            for spec in LOOSE[C["loose"]](side, deg):
                loose_feather(fa, side, *spec)
        fm = fa.done()
        off = len(M["V"])
        for k_ in ("V", "rf", "rb", "g", "sm", "ca", "A"):
            M[k_] = np.concatenate([M[k_], fm[k_]])
        M["F"] = np.concatenate([M["F"], fm["F"] + off])
    lo = float((M["V"] @ UPV).min())
    if C["heap"] or C["squash"] > 0.2:          # what lies on the floor lies ON the ground row: moved back whole, never squashed
        M["V"][:, 1] += (1.05 / SC - lo) / math.sin(ELEV)
    P = dict(M=M, C=C, deg=deg)
    P["face"] = xform(ROOT, sink(xform(HM, FACE_P[None])))[0]
    if arg("--face"):
        print("face", deg, project(P["face"]))
    P["fwd"] = (ROOT @ HM)[:3, :3] @ np.array([0, -1.0, 0])
    P["halo"] = xform(ROOT @ HM, (HEAD + (0, 0.4, H(8.2)))[None])[0]
    P["halo_M"] = (ROOT @ HM)[:3, :3]
    P["hands"] = {k: xform(ROOT, v[None])[0] for k, v in hands.items()}
    P["ROOT"] = ROOT
    # which wing is the far one in this view: decided from the view alone
    lat = float((ROOT[:3, :3] @ np.array([1.0, 0, 0])) @ VIEW)
    P["far"] = {"l": lat < -0.3, "r": lat > 0.3}
    return P


# where the last feathers lie: ground position on the PICTURE (x right, y away), direction, size. Light = its left.
def _light_side(deg):
    return {0: 1, 45: 1, 90: 1, 135: -1, 180: -1, 225: -1, 270: -1, 315: 1}[deg]


FLAT_N = (0.0, -0.80, 0.80)                            # a feather leans a little towards us, so its flat is seen


def _loose6(side, deg):
    sx = _light_side(deg) * (1 if side == "l" else -1)
    if side == "l":
        return [((sx * 1.0, -12.0, 1.8), (sx * 1.0, 0.0, 0.34), FLAT_N, 18.0, 6.6, 1.0)]       # across the cloth, in front
    return [((sx * 10.0, -4.0, 5.2), (sx * 1.0, 0.0, -0.30), FLAT_N, 17.0, 6.6, -1.0)]            # beside it, on the floor


def _loose5(side, deg):
    sx = _light_side(deg) * (1 if side == "l" else -1)
    b, d, n, L, W, k = _loose6(side, deg)[0]
    return [((sx * 13.0, 5.0, 4.0), (sx * 0.7, 0.0, 0.75), FLAT_N, 12.5, 5.2, 0.8),
            ((b[0] + sx * 0.5, b[1], b[2] + 5.0), (sx * 1.0, 0.0, d[2] + 0.35), n, L, W, 1.5)]


def _loose4(side, deg):
    sx = _light_side(deg) * (1 if side == "l" else -1)
    b, d, n, L, W, k = _loose6(side, deg)[0]
    out = [((sx * (8.0 + 1.0 * i), 6.0 - i, 11.5 - 2.4 * i), (sx * 1.0, 0.0, 0.80 - 0.36 * i), FLAT_N, 17.0 + 0.8 * i, 7.2, 1.6) for i in range(4)]
    return out


LOOSE = {4: _loose4, 5: _loose5, 6: _loose6}


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())
_KEY = tuple(KEY.tolist())
FAR = 300.0


DEG = 0                                                # the view being drawn


def cast(M):
    """Triangles -> per-pixel buffers over the whole cell: cov, reg (winning region), nrm, dep, pos, shad, grp."""
    W, TR = M["V"], M["F"]
    bvh = BVHTree.FromPolygons(W.tolist(), [tuple(t) for t in TR.tolist()], all_triangles=True)
    ct = TR[M["ca"]]
    sh = BVHTree.FromPolygons(W.tolist(), [tuple(t) for t in ct.tolist()], all_triangles=True) if len(ct) else None
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    h, w = (y1 - y0) * K, (x1 - x0) * K
    xs = [((x0 + (i + 0.5) / K) - AX) / SC for i in range(w)]
    idx = np.full(h * w, -1, dtype=np.int64)
    dist = np.zeros(h * w)
    rc = bvh.ray_cast
    n = 0
    for j in range(h):
        t = (AY - (y0 + (j + 0.5) / K)) / SC
        oy, oz = UPV[1] * t + VIEW[1] * FAR, UPV[2] * t + VIEW[2] * FAR
        for i in range(w):
            hit = rc((xs[i], oy, oz), _DIR)
            if hit[0] is not None:
                idx[n] = hit[2]
                dist[n] = hit[3]
            n += 1
    hi = np.nonzero(idx >= 0)[0]
    jj, ii = hi // w, hi % w
    tt = (AY - (y0 + (jj + 0.5) / K)) / SC
    org = np.stack([((x0 + (ii + 0.5) / K) - AX) / SC, UPV[1] * tt + VIEW[1] * FAR, UPV[2] * tt + VIEW[2] * FAR], 1)
    loc = org - VIEW * dist[hi][:, None]
    f = idx[hi]
    tri = TR[f]
    P0, P1, P2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    gn = np.cross(P1 - P0, P2 - P0)
    gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-12)
    fn_all = np.cross(W[TR[:, 1]] - W[TR[:, 0]], W[TR[:, 2]] - W[TR[:, 0]])
    vn = np.zeros((len(W), 3))
    for k in range(3):
        np.add.at(vn, TR[:, k], fn_all)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    v0, v1, v2 = P1 - P0, P2 - P0, loc - P0
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    b1, b2 = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    b0 = 1 - b1 - b2

    def mix(X):
        return X[tri[:, 0]] * b0[:, None] + X[tri[:, 1]] * b1[:, None] + X[tri[:, 2]] * b2[:, None]

    sn = mix(vn)
    sn /= np.maximum(np.linalg.norm(sn, axis=1, keepdims=True), 1e-12)
    sn = np.where(M["sm"][f][:, None], sn, gn)
    backf = (gn @ VIEW) < 0
    sn[backf] *= -1
    reg = decals(np.where(backf, M["rb"][f], M["rf"][f]), mix(M["A"]), M["g"][f], backf)
    gnf = np.where(backf[:, None], -gn, gn)
    so = loc + gnf * 0.2 + KEY * 0.12
    shadow = np.zeros(len(hi), dtype=bool)
    if sh is not None:
        for q_ in np.nonzero(~REG_FLAT[reg])[0].tolist():
            shadow[q_] = sh.ray_cast(tuple(so[q_]), _KEY, 90.0)[0] is not None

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
    grp = full(M["g"][f], 0, np.int64)
    gsel = np.where(sel, grp, -1).max(-1)

    def place(a, fill, dtype, tail=()):
        o = np.full((CELL, CELL) + tail, fill, dtype=dtype)
        o[y0:y1, x0:x1] = a
        return o

    return dict(cov=place(cov, 0.0, np.float64), reg=place(np.where(cov > 0, win, -1), -1, np.int64),
                counts=place(counts, 0, np.int64, (NREG,)), nrm=place(nrm, 0.0, np.float64, (3,)),
                dep=place(np.where(cov > 0, dep, 1e4), 1e4, np.float64), shad=place(shad, 0.0, np.float64),
                grp=place(np.maximum(gsel, 0), 0, np.int64))


# --------------------------------------------------------------- 2D helpers ---
def shifted(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def grow(m, nb=N4):
    out = m.copy()
    for dy, dx in nb:
        out |= shifted(m, dy, dx, False)
    return out


GAP = np.full((len(GROUPS), len(GROUPS)), 1.7)           # GAP[far, near]: how much nearer the neighbour must be to draw a line on the far one


def _gap(a, b, v, both=True):
    GAP[GI[a], GI[b]] = v
    if both:
        GAP[GI[b], GI[a]] = v


for _s in "lr":
    _gap("arm_" + _s, "hand_" + _s, 99.0)
    for _n in ("robe", "veil"):
        _gap(_n, "arm_" + _s, 0.8, False)
        _gap(_n, "hand_" + _s, 0.8, False)
    for _n in ("robe", "veil", "arm_l", "arm_r", "hand_l", "hand_r"):
        _gap("wing_" + _s, _n, 0.8, False)
        _gap(_n, "wing_" + _s, 0.8, False)
    _gap("heap", "feather_" + _s, 0.2, False)
_gap("robe", "veil", 0.7, False)
_gap("veil", "robe", 9.0, False)
_gap("wing_l", "wing_r", 0.6)
_gap("heap", "veil", 0.6, False)
A_CUT, A_HYST, T_HYST = 0.50, 0.08, 0.07


def disc_px(size):
    rows = {3: [1, 3, 1], 4: [2, 4, 4, 2], 5: [3, 5, 5, 5, 3], 6: [2, 4, 6, 6, 4, 2], 7: [3, 5, 7, 7, 7, 5, 3]}[size]
    return [(j - size // 2, i - w // 2) for j, w in enumerate(rows) for i in range(w)]


SUN = ["..LLG..", ".LWWLG.", "LWWWLGG", "LWWLLGG", "GLLLGGO", ".GGGGO.", "..GOO.."]
MOON = ["..EEE..", ".EEEMN.", "EEMNDDD", "EENDDDD", "EMNDDDD", ".MNDDD.", "..NDD.."]
SUN_S = [".LG.", "LWGO", "GGGO", ".OO."]
MOON_S = [".EE.", "EMND", "ENDD", ".DD."]
if BIG:                                                # the same two lights, drawn for the larger figure
    SUN = ["...LLLLG...", "..LLWWLLGG.", ".LLWWWWLLGG", "LLWWWWWLLGG", "LLWWWWLLLGG", "LLLWWLLLGGG", "GLLLLLLGGGO", "GGLLLLGGGGO", ".GGGGGGGGO.", "..GGGGGOO..", "...GOOO...."]
    MOON = ["...EEEE....", "..EEEEEMN..", ".EEEEMNNDD.", "EEEEMNDDDDD", "EEEMNDDDDDD", "EEEMNDDDDDD", "EEMNDDDDDDD", "EEMNDDDDDDD", ".EMNNDDDDD.", "..MNNDDDD..", "...NNDD...."]
    SUN_S = [".LLG..", "LWWLG.", "LWLGGO", "GLGGGO", ".GGGO.", "..OO.."]
    MOON_S = [".EEE..", "EEMND.", "EMNDDD", "EMNDDD", ".NDDD.", "..DD.."]
STAMP_COL = {"W": WHITE, "L": G1, "G": G2, "O": G3, "K": G4, "E": N5, "M": N4_, "N": N3, "D": N2, "X": N1, "o": C_OUT}


def stamp(img, rows, cx, cy, clear=None):
    """Put a small fixed picture with its middle pixel on (cx, cy), a one-pixel outline round it. clear: only where True."""
    h, w = len(rows), len(rows[0])
    m = np.zeros(img.shape, dtype=bool)
    col = np.full(img.shape, -1, dtype=np.int64)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            y, x = cy - h // 2 + j, cx - w // 2 + i
            if ch != "." and 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
                m[y, x] = True
                col[y, x] = STAMP_COL[ch]
    ok = np.ones(img.shape, dtype=bool) if clear is None else clear
    img[grow(m) & ~m & ok] = C_OUT
    img[m & ok] = col[m & ok]
    return m


def ring_layer(c, M, r, cols):
    """A thin gold ring in space, one pixel wide: centre, orientation (its own flat is x-y), radius. -> index map."""
    a = np.linspace(0, 2 * math.pi, 361)[:-1]
    P = np.asarray(c) + np.stack([r * np.cos(a), r * np.sin(a), 0 * a], 1) @ np.asarray(M).T
    seq = []
    for x, y in np.floor(project(P)).astype(int):
        if not seq or seq[-1] != (x, y):
            seq.append((x, y))
    if len(seq) > 1 and seq[0] == seq[-1]:
        seq.pop()
    k = 0
    while k < len(seq) and len(seq) > 6:                 # no corners: the line stays one pixel wide
        (xa, ya), (xb, yb), (x, y) = seq[k - 1], seq[(k + 1) % len(seq)], seq[k]
        if abs(xa - xb) == 1 and abs(ya - yb) == 1 and (x == xa or y == ya):
            seq.pop(k)
        else:
            k += 1
    out = np.full((CELL, CELL), -1, dtype=np.int64)
    xs, ys = [q[0] for q in seq], [q[1] for q in seq]
    mx, my = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
    for x, y in seq:
        if 0 <= x < CELL and 0 <= y < CELL:
            lit = -(x - mx) / max(max(xs) - mx, 1) - 0.8 * (y - my) / max(max(ys) - my, 1)
            out[y, x] = cols[0] if lit > 0.75 else cols[2] if lit < -0.75 else cols[1]
    return out


def pieces(m):
    """The separate pieces of a mask (corners touch) -> lists of (row, column)."""
    m, out = m.copy(), []
    for y, x in zip(*np.nonzero(m)):
        if m[y, x]:
            todo, one = [(y, x)], []
            m[y, x] = False
            while todo:
                a, b = todo.pop()
                one.append((a, b))
                for p in range(max(a - 1, 0), min(a + 2, m.shape[0])):
                    for q in range(max(b - 1, 0), min(b + 2, m.shape[1])):
                        if m[p, q]:
                            m[p, q] = False
                            todo.append((p, q))
            out.append(one)
    return out


def tidy(B, solid, reg, most):
    """Crumbs that peep out for a frame or two (a sleeve behind a wing, a stitch of the gold hem past an arm): off the outline they go,
    inside the figure they take on what lies next to them. most: how big a bit of arm counts as a crumb."""
    solid, reg = solid.copy(), reg.copy()
    B = dict(B, grp=B["grp"].copy(), nrm=B["nrm"].copy(), shad=B["shad"].copy(), dep=B["dep"].copy())
    g = B["grp"]
    air = grow(~solid)
    crumbs = [(c, True) for sd in "lr" for c in pieces(solid & ((g == GI["arm_" + sd]) | (g == GI["hand_" + sd]))) if len(c) <= most]
    crumbs += [(c, False) for k_, n_ in (("cord", 5), ("inside", 2)) for c in pieces(solid & (reg == RI[k_])) if len(c) <= n_]
    for c, off in crumbs:
        ys, xs = np.array(c).T
        if off and air[ys, xs].any():
            solid[ys, xs] = False
            continue
        rest = solid.copy()
        rest[ys, xs] = False
        ry, rx = np.nonzero(rest)
        near = ((ry[:, None] - ys) ** 2 + (rx[:, None] - xs) ** 2).argmin(0)
        for a in (reg, g, B["nrm"], B["shad"], B["dep"]):
            a[ys, xs] = a[ry[near], rx[near]]
    return B, solid, reg


def shade(B, P, state=None):
    """Buffers of one frame -> (index image (-1 = transparent), state)."""
    C, prev, deg = P["C"], state, P["deg"]
    cov, reg = B["cov"], B["reg"].copy()
    if prev is None:
        solid = cov >= A_CUT
    else:
        solid = np.where(prev["solid"], cov >= A_CUT - A_HYST, cov >= A_CUT + A_HYST)
        pr = prev["reg"]
        cnt = B["counts"] * REG_W
        keep = (pr >= 0) & (np.take_along_axis(cnt, np.maximum(pr, 0)[..., None], -1)[..., 0] >= 0.80 * cnt.max(-1)) & (cnt.max(-1) > 0)
        reg = np.where(keep, pr, reg)
    for _ in range(2):
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    solid &= reg >= 0
    nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
    solid &= ~((nb <= 1) & ((reg == RI["face"]) | (reg == RI["veil"]) | (reg == RI["seam"])))      # no single pixel sticks out of the face
    if C["tidy"]:
        B, solid, reg = tidy(B, solid, reg, C["tidy"])
    r = np.maximum(reg, 0)
    g = B["grp"]
    wingm = r >= W0
    v = B["nrm"] @ KEY
    lit = np.where((B["shad"] > 0.5) & REG_RIM[r], np.minimum(v, 0.0), v)
    tone = sum((lit > REG_T[r, k]).astype(np.int64) for k in range(3))
    if prev is not None:
        pt, same = prev["tone"], prev["solid"] & (prev["reg"] == reg)
        up = sum((lit > REG_T[r, k] + T_HYST).astype(np.int64) for k in range(3))
        dn = sum((lit > REG_T[r, k] - T_HYST).astype(np.int64) for k in range(3))
        tone = np.where(same, np.clip(pt, up, dn), tone)
    tone = np.where(REG_FLAT[r], 1, tone)
    for _ in range(2):                                   # islands of one pixel join their neighbours
        same_n, votes = np.zeros(solid.shape, dtype=int), np.zeros(solid.shape + (4,), dtype=int)
        for dy, dx in N4:
            sr, st, ss = shifted(reg, dy, dx, -1), shifted(tone, dy, dx, -1), shifted(solid, dy, dx, False)
            ok = ss & (sr == r)
            same_n += ok & (st == tone)
            for k in range(4):
                votes[..., k] += ok & (st == k)
        lone = solid & (same_n == 0) & (votes.sum(-1) >= 2) & ~REG_FLAT[r]
        tone = np.where(lone, votes.argmax(-1), tone)
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    open_r, open_l = solid & ~shifted(solid, 0, -1, False), solid & ~shifted(solid, 0, 1, False)
    open_u, open_d = solid & ~shifted(solid, 1, 0, False), solid & ~shifted(solid, -1, 0, False)
    rm = REG_RIM[r]
    rim = solid & rm & ((open_r & (B["nrm"][..., 0] > 0.2) & (B["nrm"][..., 2] > 0.0)) | (open_u & ((B["nrm"] @ RIM) > 0.45)))
    img[rim] = REG_COL[r[rim], 3]
    edge = solid & rm & (open_l | open_u) & (B["nrm"][..., 0] < 0.1)
    img[edge] = REG_COL[r[edge], 4]

    # ---- the wings: painted feathers; a pale line where the contour faces the light
    for side in "lr":
        m = solid & wingm & ((g == GI["wing_" + side]) | (g == GI["feather_" + side]))
        if not m.any():
            continue
        far = 1 if P["far"][side] and not C["loose"] and not C["cocoon"] else 0
        col = np.array(WCOL[(side, far)])
        img[m] = col[r[m] - W0]
        fix = m & (open_r | open_d) & (r == RI["wL"])    # a feather's own line on the contour would double the outline
        img[fix] = col[5]
        img[m & (open_l | open_u)] = col[6]

    # ---- overlap lines
    line = np.zeros(solid.shape, dtype=bool)
    hold = 1.0 if prev is None else np.where(prev["line"], 0.6, 1.0)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 1e4), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > GAP[g, ng] * hold)
    line &= ~REG_FLAT[r] | wingm
    ln_col = np.where((r == RI["robe"]) | (r == RI["sleeve"]) | (r == RI["veil"]), B0, C_OUT)
    img[line] = ln_col[line]

    # ---- the eyes
    fx, fy = project(P["face"])
    if C["eyes"] > 0 and C["body"] and not C["cocoon"]:
        x0_, y0_ = int(math.floor(fx + 0.001)), int(math.floor(fy))
        for dx, dy, c_ in EYES.get(deg, []):
            y_, x_ = y0_ + dy, x0_ + dx
            if 0 <= y_ < CELL and 0 <= x_ < CELL and solid[y_, x_] and g[y_, x_] == GI["veil"] and not line[y_, x_]:
                img[y_, x_] = {"e": WHITE if C["eyes"] == 2 else F0, "d": B0, "g": G1 if C["eyes"] == 2 else F0}[c_]

    # ---- outline, then what floats: the orbs, the flash, the ring
    img[~solid & grow(solid)] = C_OUT
    fx_draw(img, B, P, solid)
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, dict(solid=solid, reg=np.where(solid, reg, -1), tone=tone, line=line)


# the eyes: pixels round the face's middle, one set per view (a rigid pair)
EYES = {
    0: [(-3, 0, "e"), (-2, 0, "e"), (1, 0, "e"), (2, 0, "e"), (-3, -1, "d"), (-2, -1, "d"), (1, -1, "d"), (2, -1, "d")],
    45: [(-2, 0, "e"), (-1, 0, "e"), (2, 0, "e"), (-2, -1, "d"), (-1, -1, "d"), (2, -1, "d")],
    90: [(-1, 0, "e"), (-1, -1, "d"), (-2, -1, "d")],
    270: [(1, 0, "e"), (1, -1, "d"), (2, -1, "d")],
    315: [(1, 0, "e"), (0, 0, "e"), (-3, 0, "e"), (1, -1, "d"), (0, -1, "d"), (-3, -1, "d")],
}
if BIG:                                                # an eye of two pixels becomes one of three: the lid over it, the white, the gold under it
    EYES = {
        0: [(-4, 0, "e"), (-3, 0, "e"), (-2, 0, "e"), (1, 0, "e"), (2, 0, "e"), (3, 0, "e"), (-3, 1, "g"), (-2, 1, "g"), (1, 1, "g"), (2, 1, "g"),
            (-4, -1, "d"), (-3, -1, "d"), (-2, -1, "d"), (1, -1, "d"), (2, -1, "d"), (3, -1, "d")],
        45: [(-3, 0, "e"), (-2, 0, "e"), (-1, 0, "e"), (-2, 1, "g"), (-1, 1, "g"), (-3, -1, "d"), (-2, -1, "d"), (-1, -1, "d")],
        90: [(-2, 0, "e"), (-1, 0, "e"), (-1, 1, "g"), (-3, -1, "d"), (-2, -1, "d"), (-1, -1, "d")],
        270: [(2, 0, "e"), (1, 0, "e"), (1, 1, "g"), (3, -1, "d"), (2, -1, "d"), (1, -1, "d")],
        315: [(2, 0, "e"), (1, 0, "e"), (0, 0, "e"), (1, 1, "g"), (0, 1, "g"), (2, -1, "d"), (1, -1, "d"), (0, -1, "d")],
    }


def orb_at(P, side):
    p = P["hands"][side] + np.array([0, 0, ORB_UP])
    x, y = project(p)
    d = P["C"]["sun_d" if side == "l" else "moon_d"]
    return int(math.floor(x)) + d[0], int(math.floor(y)) - d[1], float(FAR - p @ VIEW)


def fx_draw(img, B, P, solid):
    C, deg = P["C"], P["deg"]
    st = C["orbs"]
    R3 = P["ROOT"][:3, :3]
    front, lat = R3 @ np.array([0, -1.0, 0]), R3 @ np.array([1.0, 0, 0])
    # ---- sun and moon
    if P["hands"] and st in (None, "fall1") and (C["sun"] or C["moon"]):
        todo = [("l", SUN, C["sun"]), ("r", MOON, C["moon"])]
        for x, y, dep, rows in sorted(((*orb_at(P, s_), rows) for s_, rows, on in todo if on), key=lambda q: -q[2]):
            stamp(img, rows, x, y + (px(9) if st == "fall1" else 0), ~(solid & (B["dep"] < dep - 1.0)))
    if st in ("near", "one") and P["hands"]:
        mid = 0.5 * (P["hands"]["l"] + P["hands"]["r"]) + front * 0.6 + np.array([0, 0, H(5.2)])
        dep = float(FAR - mid @ VIEW)
        mx, my = (int(math.floor(q)) for q in project(mid))
        clear = ~(solid & (B["dep"] < dep - 1.0))
        if st == "near":
            pair = sorted([("l", SUN), ("r", MOON)], key=lambda q: (lat @ VIEW) * (1 if q[0] == "l" else -1))
            for s_, rows in pair:
                sg = 1 if s_ == "l" else -1
                stamp(img, rows, mx + int(round(lat[0] * 4.4 * SC * sg)), my + int(round(-(lat @ UPV) * 4.4 * SC * sg)), clear)
        else:
            flash(img, mx, my, C["flash"], clear, SC * (1.75 if deg == 180 else 1.0))      # from right behind it is larger, or the body hides all of it
    if st in ("fall2", "fall3"):
        for s_, rows in (("l", SUN_S), ("r", MOON_S)):
            sg = 1 if s_ == "l" else -1
            p = lat * sg * (15 if st == "fall2" else 18) + front * 7
            x, y = (int(q) for q in project(p))
            y = min(y, BOT_ROW - px(2)) - (px(6) if st == "fall2" else 1)
            if st == "fall2":
                stamp(img, rows, x, y, ~(solid & (B["dep"] < FAR - p @ VIEW - 1)))
            else:                                        # gone out: two crumbs
                for dx, c_ in ((0, G3 if s_ == "l" else N4_), (1, G4 if s_ == "l" else N3), (2, G4 if s_ == "l" else N3))[:px(2)]:
                    if not solid[y, x + dx]:
                        img[y, x + dx] = c_
    # ---- the ring over the head
    if not C["halo"]:
        return
    cols = (WHITE, G1, G2)
    if C["halo_at"] is None:
        ly = ring_layer(P["halo"], P["halo_M"] @ HALO_TILT, HALO_R, cols)
    else:
        sx = 1 if deg in (0, 45, 90, 315) else -1
        kind, x, h, ang = C["halo_at"]
        if kind == "tilt":
            base = P["halo"]
            c, M = np.array([base[0] + sx * x, base[1] - 0.3 * abs(x), base[2] - H(h)]), rot("y", ang * sx)
        elif kind == "roll":
            c = np.array([sx * x, 0.0, H(h)])
            M = rot("z", 20 * sx) @ rot("y", ang * sx)
            cols = (G1, G2, G3) if ang == 90 else (G2, G3, G4)
        else:
            c, M, cols = np.array([sx * x, 5.0, H(1.6)]), np.eye(3), (G3, G4, G4)
        ly = ring_layer(c, M, HALO_R, cols)
    m = ly >= 0
    inner = np.zeros(m.shape, dtype=bool)                # the hole stays open
    for y in np.nonzero(m.any(1))[0]:
        row = np.nonzero(m[y])[0]
        inner[y, row.min():row.max() + 1] = True
    if BIG:                                              # the near half of the ring shows its shaded side: a band, not a wire
        ys = np.nonzero(m.any(1))[0]
        xs = np.nonzero(m.any(0))[0]
        up_ = ys[-1] - ys[0] > xs[-1] - xs[0]              # standing on its edge: its side is to the right
        half_ = np.arange(CELL)[None, :] >= 0.5 * (xs[0] + xs[-1]) if up_ else np.arange(CELL)[:, None] >= 0.5 * (ys[0] + ys[-1])
        dy_, dx_ = (0, 1) if up_ else (1, 0)
        under = shifted(m & half_, dy_, dx_, False) & ~m
        dk = np.zeros(len(PAL), dtype=np.int64)
        dk[[WHITE, G1, G2, G3, G4]] = [G2, G2, G3, G4, G4]
        ly = np.where(under, dk[np.maximum(shifted(ly, dy_, dx_, 0), 0)], ly)
        m |= under
    img[grow(m) & ~m & ~inner] = C_OUT
    img[m] = ly[m]


HALO_R = 6.0
HALO_TILT = rot("y", 10.0) @ rot("x", 1.0)


def flash(img, x, y, lvl, clear, big=1.0):
    """Sun and moon touch: a star of light, then for a moment a small eclipse."""
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    d = np.hypot(xx - x, yy - y) / big
    lay = np.full(img.shape, -1, dtype=np.int64)
    if lvl == 2:
        for k in range(8):
            a = math.radians(45 * k)
            n = (11 if k % 2 == 0 else 8) * big
            if big > SC and k == 2:                   # not through the halo
                continue
            for t in np.arange(0, n + 0.01, 0.5):
                w = max(1.2 * SC * (1 - t / n), 0.5)
                px, py = x + math.cos(a) * t, y - math.sin(a) * t
                near = np.maximum(np.abs(xx - px), np.abs(yy - py)) <= w if k % 2 == 0 else np.hypot(xx - px, yy - py) <= max(w, 0.55)
                lay[near] = G1 if t > n * 0.55 else WHITE
        lay[d < 5.4] = G1
        lay[d < 4.4] = WHITE
    else:
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            n = (8.0 if k % 2 else 6.8) * big
            for t in np.arange(4.0 * big, n, 0.5):
                lay[int(round(y - math.sin(a) * t)), int(round(x + math.cos(a) * t))] = G1 if t < n - 1.2 else G2
        lay[d < 5.4] = G2
        lay[d < 4.6] = WHITE
        lay[d < 3.4] = N1
    m = lay >= 0
    img[grow(m) & ~m & clear & (img >= 0)] = G3
    img[m & clear] = lay[m & clear]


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


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


def sheet(imgs, cols, k, bg, crop=None):
    rows = []
    for r in range(0, len(imgs), cols):
        row = [flat(to_rgba(im if crop is None else im[crop[1]:crop[3], crop[0]:crop[2]]), bg) for im in imgs[r:r + cols]]
        while len(row) < cols:
            row.append(np.full_like(row[0], 40))
        rows.append(np.concatenate(row, 1))
    return big(np.concatenate(rows, 0), k)


# -------------------------------------------------------------------- render --
cells = {}


def frame(C, deg, state=None):
    P = build(C, deg)
    return shade(cast(P["M"]), P, state)


for dname, deg in DIRS:
    for anim in (["idle"] if QUICK else ANIMS):
        loop = anim in ("idle", "walk") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = build(channels(anim, f, deg), deg)
            bufs[f] = (cast(P["M"]), P)
        state = None
        for _pass in range(2 if loop else 1):              # a loop's first frame is seeded by its last
            for f in fs:
                img, state = shade(bufs[f][0], bufs[f][1], state if loop else None)
                cells[(dname, anim, f)] = img
        if anim == "death" and not QUICK:
            cells[(dname, anim, 7)] = cells[(dname, anim, 6)].copy()
    for anim, f in (("attack", 0), ("attack", 7), ("death", 0)):
        if (dname, anim, f) in cells:
            cells[(dname, anim, f)] = cells[(dname, "idle", 0)].copy()
    print(f"[{UNIT}] {dname} done ({time.time() - T0:.0f}s)", flush=True)


# ------------------------------------------------------------------- the way in
def remap(img, kind):
    """The whole figure in four golds, or in four nights."""
    # how bright each colour of the finished figure is, 0..3
    lum = {C_OUT: 0, WHITE: 3, G1: 3, G2: 2, G3: 1, G4: 0, N1: 0, N2: 1, N3: 2, N4_: 3, N5: 3, N6: 1, B0: 0, B1: 1, B2: 2, B3: 2, B4: 3, F0: 1, F1: 2, F2: 3, INSIDE: 0}
    ramp = {"light": (G3, G2, G1, WHITE), "dark": (C_OUT, N1, N2, N5)}[kind]
    out = img.copy()
    for a, l in lum.items():
        out[img == a] = ramp[l]
    return out


def half_pose(f, reach=0.0, raised=1.0, side="l", lean=9.0):
    """A half: gliding, slim, one raised wing, no ring, no lights, no face."""
    C = channels("walk", f)
    L = np.array([10.0, 2.0, H(26.0)])
    R = L * (-1, 1, 1)
    if reach > 0:
        tgt = np.array([2.0, -17.5, H(41.0)])
        if side == "l":
            L = lerp(L, tgt, reach)
        else:
            R = lerp(R, tgt * (-1, 1, 1), reach)
    C.update(halo=0, eyes=0, sun=0, moon=0, wings=side, lh=L, rh=R, lift=38.0 * raised + 5 * math.sin(2 * math.pi * f / 8), open=1.02, sweep=14.0, pitch=lean,
             bell=0.7)
    return C


def in_cell(cell, fn):
    """Run fn with another cell size; the ground point is (cell / 2, cell - 8)."""
    global CELL, AX, AY
    keep = (CELL, AX, AY)
    CELL, AX, AY = cell, cell / 2, float(cell - 8)
    try:
        return fn()
    finally:
        CELL, AX, AY = keep


def move(img, dx, dy=0):
    return shifted(img, dy, dx, -1)


def over(a, b):
    out = a.copy()
    out[b >= 0] = b[b >= 0]
    return out


def merge_strip(still):
    out = []
    blank = np.full((CELL, CELL), -1, dtype=np.int64)
    mid = CELL // 2

    def pair(f, dist, reach, lean=9.0):
        d_ = move(remap(frame(half_pose(f, reach, 0.85, "r", lean), 90)[0], "dark"), -px(dist))
        l_ = move(remap(frame(half_pose(f, reach, 0.85, "l", lean), 270)[0], "light"), px(dist))
        return d_, l_

    def split(im):
        a, b = remap(im, "dark"), remap(im, "light")
        o = blank.copy()
        o[:, :mid], o[:, mid:] = a[:, :mid], b[:, mid:]
        return o

    out.append(over(*pair(0, 22, 0.0, 2.0)))
    out.append(over(*pair(0, 22, 0.55, 3.0)))
    im = over(*pair(0, 22, 1.0, 7.0))
    y = int(math.floor(project(build(half_pose(0, 1.0, 0.85, "l", 7.0), 270)["hands"]["l"])[1]))
    for dx, dy, c in [(0, 0, WHITE), (-1, 0, WHITE), (0, -1, WHITE), (-1, -1, WHITE), (-3, 0, G1), (2, -1, G1), (0, -3, G1), (-1, 2, G1), (-3, -3, WHITE), (2, 2, WHITE), (2, -4, G1), (-4, 2, N5)]:
        im[y + px(dy), mid + px(dx)] = c
    if BIG:
        im[y - 2:y + 2, mid - 2:mid + 2] = np.where(np.add.outer(np.abs(np.arange(4) - 1.5), np.abs(np.arange(4) - 1.5)) > 2.5, im[y - 2:y + 2, mid - 2:mid + 2], WHITE)
    out.append(im)
    for dist, reach in ((12, 0.45), (6, 0.0)):
        d_, l_ = pair(0, dist, reach, 3.0)
        if dist <= 6:                                    # overlapping: each keeps its own side
            d_[:, mid:] = -1
            l_[:, :mid] = -1
        out.append(over(d_, l_))

    def fig(**kw):
        C = channels("idle", 0)
        C.update(dict(halo=0, eyes=0, sun=0, moon=0))
        C.update(kw)
        return frame(C, 0)[0]

    near = dict(lh=np.array([10.0, -3.0, H(28)]), rh=np.array([-10.0, -3.0, H(28)]))
    a = split(fig(open=0.9, lift=2, **near))
    ys = np.nonzero((a[:, mid] >= 0) & (a[:, mid - 1] >= 0))[0]
    b = a.copy()
    if BIG:
        b[ys[0] + 1:ys[-1], mid - 2], b[ys[0] + 1:ys[-1], mid + 1] = N5, G1
    b[ys[0] + 1:ys[-1], mid - 1:mid + 1] = WHITE
    out.append(b)
    b = a.copy()
    for y in range(ys[0] - px(5), ys[-1] + px(3) + 1):
        t = min((y - (ys[0] - px(5))) / (9.0 * SC), ((ys[-1] + px(3)) - y) / (9.0 * SC), 1.0)
        w = int(round(1 + 3 * t)) if not BIG else max(1, int(round(SC * 4 * t)))
        b[y, mid - w:mid + w] = G1
        if w > 1:
            b[y, mid - w + 1:mid + w - 1] = WHITE
    out.append(b)
    c0, c4 = split(fig(cocoon=True)), split(fig(cocoon=True, b=HOVER + 4))
    out += [c0, c4]
    b = c4.copy()
    ys = np.nonzero((c4[:, mid] >= 0) & (c4[:, mid - 1] >= 0))[0]
    b[ys[0] + px(5):ys[-1] - px(2), mid - 1:mid + 1] = B4
    b[ys[0] + px(9):ys[-1] - px(6), mid - 2] = B3
    b[ys[0] + px(9):ys[-1] - px(6), mid + 1] = B3
    out.append(b)
    out.append(fig(b=HOVER + 4, open=1.32, lift=16, sweep=-20, wsize=1.10, lh=HAND_REST + (3, 0, 5), rh=HAND_REST * (-1, 1, 1) + (-3, 0, 5)))
    out.append(fig(b=HOVER + 1, open=1.08, lift=5, sweep=-6))
    out.append(fig(halo=2))
    out.append(fig(halo=2, eyes=2))
    im = fig(halo=2, eyes=2)
    P = build(channels("idle", 0), 0)
    for side, col in (("l", (WHITE, G1)), ("r", (N5, N4_))):
        x, y, _ = orb_at(P, side)
        for dy, dx in disc_px(px(4)):
            im[y + dy, x + dx] = col[0]
        for dx, dy in ((-px(4), 0), (px(4) - 1, 0), (0, -px(4)), (0, px(4) - 1)):
            im[y + dy, x + dx] = col[1]
    out.append(im)
    last = blank.copy()
    n = still.shape[0]
    o = (CELL - n) // 2
    last[CELL - n:, o:o + n] = still
    out.append(last)
    return out


enter = {}
if ENTER_ON:
    for kind, side, deg in (("light", "l", 270), ("dark", "r", 90)):
        enter[kind] = [remap(frame(half_pose(2 * f, 0.0, 1.0, side), deg)[0], kind) for f in range(4)]
    enter["s_merge"] = in_cell(8 * math.ceil(112 * SC / 8), lambda: merge_strip(cells[("s", "idle", 0)]))
    os.makedirs(os.path.join(OUT, "enter"), exist_ok=True)
    for k_, seq in enter.items():
        save_rgba(os.path.join(OUT, "enter", f"{UNIT}_{k_}.png"), np.concatenate([to_rgba(i) for i in seq], 1))
        for f, im in enumerate(seq):
            ys, xs = np.nonzero(im >= 0)
            m = min(xs.min(), ys.min(), im.shape[1] - 1 - xs.max())
            if m < 3 or ys.max() > im.shape[0] - 8:
                print(f"[{UNIT}] WARNING enter {k_} {f}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        print(f"[{UNIT}] enter {k_}: {len(seq)} frames of {seq[0].shape[0]}, colours {len(set(np.unique(np.concatenate(seq))) - {-1})}")
    pad = lambda i: np.pad(i, ((px(32), 0), (px(16), px(16))), constant_values=-1)
    save_rgba(os.path.join(OUT, "enter_contact_3x.png"),
              np.concatenate([sheet([pad(i) for i in enter["light"]], 4, 3, "404040"), sheet([pad(i) for i in enter["dark"]], 4, 3, "805030"),
                              sheet(enter["s_merge"][:8], 4, 3, "202040"), sheet(enter["s_merge"][8:], 4, 3, "404040")], 0))

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[{UNIT}] colours used: {len(used)} (limit 32): {' '.join(used)}")
worst = {}
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    m = min(xs.min(), ys.min(), CELL - 1 - xs.max())
    if anim not in worst or m < worst[anim][0]:
        worst[anim] = (int(m), f"{dname} {f}")
    if m < 3 or ys.max() > BOT_ROW:
        print(f"[{UNIT}] WARNING {dname} {anim} {f}: L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()} bottom {ys.max()}")
    if anim == "idle" and f == 0:
        print(f"[{UNIT}] {dname:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} tall) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} wide)")
print(f"[{UNIT}] smallest margins:", worst)

# -------------------------------------------------------------------- output --
for dname, _ in DIRS:
    save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    if QUICK:
        continue
    for a in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", 7)]))
names = [d for d, _ in DIRS]
crop_ = lambda *v: tuple(int(q * CELL / 80) for q in v)
crop = crop_(3, 3, 77, 75)
save_rgba(os.path.join(VIEWS, "stills.png"), sheet([cells[(d, "idle", 0)] for d in names], 4, 5, arg("--bg", "202040"), crop))
if len(names) == 8:
    save_rgba(os.path.join(OUT, "eight.png"), sheet([cells[(d, "idle", 0)] for d in names], 4, 4, "303040"))
    save_rgba(os.path.join(OUT, "floors.png"), np.concatenate([sheet([cells[(d, "idle", 0)] for d in names], 8, 2, bg) for bg in FLOORS], 0))
    save_rgba(os.path.join(VIEWS, "floors_1x.png"), np.concatenate([sheet([cells[(d, "idle", 0)] for d in names], 8, 1, bg) for bg in FLOORS], 0))
if not QUICK:
    for a in ANIMS:
        for part_, ds in (("a", names[:4]), ("b", names[4:])):
            if ds:
                save_rgba(os.path.join(VIEWS, f"{a}_{part_}.png"), sheet([cells[(d, a, f)] for d in ds for f in range(FRAMES)], 8, 3, arg("--bg", "404040"), crop_(6, 3, 74, 75)))
    if "death" in ANIMS and len(names) == 8:
        save_rgba(os.path.join(OUT, "corpses.png"), np.concatenate([sheet([cells[(d, "death", 7)] for d in names], 4, 4, bg, crop_(6, 40, 74, 76)) for bg in ("202040", "805030")], 0))
if not PARTIAL and "--no-gif" not in ARGV:
    res = subprocess.run(["node", os.path.join(HERE, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                          "--bg=404040", "--dirs=s,se,e,ne,n,nw,w,sw", OUT], capture_output=True, text=True, timeout=180)
    print(f"[{UNIT}]", (res.stdout or res.stderr).strip())
print(f"[{UNIT}] done in {time.time() - T0:.0f}s -> {OUT}")
