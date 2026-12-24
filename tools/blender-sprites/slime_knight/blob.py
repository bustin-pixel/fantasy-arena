"""Slime blob -- a table-driven builder for the game's armless slimes.

  blender -b --factory-startup -P tools/blender-sprites/slime_knight/blob.py -- --variant slime_squire

The owner's rule: JUST A BLOB, NO ARMS. A gelatinous dome with a spreading, lobed foot where it meets the ground, a
glossy highlight, bubbles rising in it (or, by the table, a darker core seen through the gel), and two dark eyes that
say which way it faces. Nothing else: no arms, hands, legs, weapon or ground.

Built for `slime_squire` ("Slime Blob"): the little runners a dying Slime Knight is flung into (slimeKnight.ts: they
never fight, they ooze slowly back to his corpse and the first to arrive is him again; killed on the way, one bursts).
It had no pixel sprite: the game drew the hand-drawn drawSlime (src/assets/sprites.ts) at 0.6. Its greens are the
unit's own (#3ec46f, #c9f9d8) and the Slime Knight's ooze (#2b9d54, #a7f3c0, #008623: slime_knight.py), so that the
blobs are plainly what was inside him.

A VARIANT IS ONE ROW OF A TABLE (VARIANTS, below): its id, its size in pixels, its colours. See BLOB-NOTES.md for how
to add one (the boss's Slimelings, the boss Slime).

Same pipeline as slime_knight.py and the rest of the pixel roster (../necromancer/STYLE-NOTES.md): nothing is rendered
through EEVEE or Cycles. The dome is a mesh, deformed per frame (squash, stretch, lean, sway), ray-cast through the
sprite's own pixel grid (Blender's BVH, K x K rays a pixel) into coverage / normal buffers, and the picture is then
DECIDED per pixel in palette colours: hard pixels, a 1 px outline in the darkest shade of its own hue, alpha 0 or 255.

EIGHT REAL VIEWS: the body turns under a fixed camera and a fixed light (upper left). The body is round, so the facing
is told by the eyes (both from the front, one from the side, none from behind), by the highlight, which stays put in the
world and so moves across the body as it turns, by the lean of the dome (its top sits forward of its foot), and by the
lobes of the foot, which turn with it.

Clips (8 frames each):
  idle    a slow breath: it sinks and spreads, rises and narrows, and sways; a bubble rises through it. Loops.
  walk    a crawl, slow and gooey: the front reaches out low, the hump travels forward over it, the back is drawn in.
          The foot is on the ground in every frame; the middle stays on x = 40. Loops.
  attack  it never attacks (damage 0), but the game needs the strip: a harmless pulse in place. It gathers (1, 2),
          stands up tall on frame 3, drops and spreads (4), rebounds (5, 6) and is the still again (7).
  death   it is hit and flattens (1), swells (2), bursts (3: drops fly, the eyes are gone), and what is left runs out
          into a small puddle (4, 5) and lies still (6, 7). The corpse is that puddle.

Output (--out, default ./out/<variant>): <id>_<dir>.png, <id>_<dir>_{idle,walk,attack,death}.png, <id>_corpse_<dir>.png
for the eight dirs, plus compare.png (there is no current pixel sprite: that side is left empty), eight.png, lineup.png
(beside the Slime Knight, 4x and 1x), corpses.png, all.gif and review sheets in _views.

Options (after `--`):  --variant <id>   --dirs se,ne   --anims idle,walk   --ss 4   --out <dir>   --no-gif
Model axes: X = side (+X is its left), -Y = front, Z = up.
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


# ------------------------------------------------------------------ variants --
# One row a slime. Sizes are in sprite pixels, outline included, measured on the se still.
#   width, height   the blob at rest (the hand-drawn Slime Blob is 0.51 of the hand-drawn Slime Knight's body height:
#                   21 of 41 units; the pixel Slime Knight's body is 44 px, so the blob is 21 px)
#   pal             outline (the darkest shade of its own hue), deep (the core, and the foot's shade), shade, body,
#                   lit (the side towards the light), light (the cap round the gloss), gloss, eye, shine (the light in
#                   an eye; None for none)
#   eye             (width, height) of one eye in px        eye_at  (side, height) of an eye on the dome, 0..1
#   lobes, skirt    how many lobes the foot has, and how far it spreads beyond the dome (of the radius)
#   lean            how far the top of the dome sits forward of the foot (of the radius)
#   crawl           how far it reaches and gathers in the walk (of its length)
#   core, bubbles   the darker core seen through the gel; how many bubbles rise through it in the idle
#   drops           how many drops fly when it bursts
VARIANTS = {
    "slime_squire": dict(
        name="Slime Blob", width=22, height=20,
        pal=dict(outline="0e3b23", deep="008623", shade="2b9d54", body="3ec46f", lit="72dc98", light="a7f3c0", gloss="c9f9d8",
                 eye="17141f", shine=None),
        eye=(2, 3), eye_at=(0.40, 0.50), lobes=3, skirt=0.20, lean=0.14, crawl=0.15, core=False, bubbles=2, drops=4),
}
VARIANT = arg("--variant", "slime_squire")
if VARIANT not in VARIANTS:
    sys.exit(f"[blob] no variant '{VARIANT}': have {', '.join(VARIANTS)}")
V_ = VARIANTS[VARIANT]
UNIT = VARIANT

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out", VARIANT)))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
KNIGHT_SE = os.path.join(HERE, "out", "slime_knight", "slime_knight_se.png")      # whose blob it is (lineup.png)
GIF_ALL = os.path.abspath(os.path.join(HERE, "..", "sheets", "gif-all.cjs"))
VIEWS = os.path.join(OUT, "_views")
os.makedirs(VIEWS, exist_ok=True)

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
AX = 40.0                 # the figure's centre line: between pixel columns 39 and 40
BOT_ROW = 72
K = int(arg("--ss", 4))
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180), ("nw", 225), ("w", 270), ("sw", 315)]
DIRS = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
ANIMS = [a for a in ["idle", "walk", "attack", "death"] if not arg("--anims") or a in arg("--anims").split(",")]
PARTIAL = bool(arg("--dirs")) or bool(arg("--anims"))
BG_SAND, BG_DARK = "b39a6e", "3a3a40"
COMPASS = ["s", "se", "e", "ne", "n", "nw", "w", "sw"]

UPV = np.array([0.0, math.sin(ELEV), math.cos(ELEV)])     # screen-up in the world
VIEW = np.array([0.0, -math.cos(ELEV), math.sin(ELEV)])   # towards the camera
KEY = np.array([-0.60, -0.35, 0.72]); KEY /= np.linalg.norm(KEY)       # the light: upper left, in front (screen-locked)
HALF = KEY + VIEW; HALF /= np.linalg.norm(HALF)                          # where the gloss sits
BOUNCE = np.array([0.75, 0.10, -0.55]); BOUNCE /= np.linalg.norm(BOUNCE)   # light coming through the gel on the far side: low right


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


PAL = []


def ci(h):
    if h not in PAL:
        PAL.append(h)
    return PAL.index(h)


P_ = V_["pal"]
C_OUT, C_DEEP, C_SHADE, C_BODY, C_LIT, C_LIGHT, C_GLOSS, C_EYE = (ci(P_[k]) for k in ("outline", "deep", "shade", "body", "lit", "light", "gloss", "eye"))
C_SHINE = ci(P_["shine"]) if P_.get("shine") else None


# ----------------------------------------------------------------- geometry ---
NU, NV = 40, 22            # round the dome, and up it
PROFILE = float(arg("--profile", 2.5))      # 2 = half an ellipse; more = fuller shoulders, a flatter crown
R0 = 1.0                   # the dome's radius: the model's unit


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def dome(H, D):
    """The blob as a closed mesh in its own frame, deformed by D:
    sz height, sl length (along -Y, its way), sw width, lean (top forward), sway (top to its left), bulge (the middle
    goes sideways: the jelly's second mode), fwd (the whole body shifted along its way), foot (how far the foot spreads),
    lob (how deep the foot's lobes are), spin (the lobes' phase).
    -> (verts (N, 3), tris)"""
    sz, sl, sw = D.get("sz", 1.0), D.get("sl", 1.0), D.get("sw", 1.0)
    skirt = V_["skirt"] * D.get("foot", 1.0)
    lob, nl = 0.07 * D.get("lob", 1.0), V_["lobes"]
    verts = []
    for j in range(NV + 1):
        v = j / NV
        a = v * math.pi / 2
        z = H * math.sin(a) ** 0.92
        r = R0 * (1.0 - (z / H) ** PROFILE) ** (1.0 / PROFILE) + R0 * skirt * (1.0 - v) ** 7
        h = z / H
        for i in range(NU):
            u = 2 * math.pi * i / NU
            rr = r * (1.0 + lob * (1.0 - v) ** 3 * (math.sin(nl * u + D.get("spin", 0.4)) + 0.45 * math.sin((nl + 2) * u + 1.9)))
            x, y = rr * math.sin(u) * sw, -rr * math.cos(u) * sl
            y += -(V_["lean"] + D.get("lean", 0.0)) * R0 * h ** 1.4 + -D.get("fwd", 0.0) * R0
            x += D.get("sway", 0.0) * R0 * h ** 1.4 + D.get("bulge", 0.0) * R0 * math.sin(math.pi * h)
            verts.append((x, y, z * sz))
    faces = []
    for j in range(NV):
        for i in range(NU):
            a, b = j * NU + i, j * NU + (i + 1) % NU
            faces.append((a, b, b + NU))
            faces.append((a, b + NU, a + NU))
    c = len(verts)
    verts.append((0.0, -D.get("fwd", 0.0) * R0, 0.0))
    for i in range(NU):
        faces.append((c, (i + 1) % NU, i))
    return np.array(verts), faces


def on_dome(H, D, side, height, front=1.0):
    """A point on the deformed surface: `side` of the radius to its left, `height` of H up, on the front (or back)."""
    verts, _ = dome(H, D)
    j = int(round(height_to_v(height) * NV))
    ring = verts[j * NU:(j + 1) * NU]
    half = (ring[:, 0].max() - ring[:, 0].min()) / 2
    cx = (ring[:, 0].max() + ring[:, 0].min()) / 2
    x = cx + side * half
    frontv = ring[ring[:, 1] <= np.median(ring[:, 1])] if front > 0 else ring[ring[:, 1] > np.median(ring[:, 1])]
    k = np.argmin(np.abs(frontv[:, 0] - x))
    return frontv[k]


def height_to_v(h):
    return math.asin(min(max(h, 0.0), 1.0) ** (1 / 0.92)) / (math.pi / 2)


def ball(c, r, n=8):
    verts, faces = [], []
    for j in range(1, n):
        a = math.pi * j / n
        for i in range(n):
            u = 2 * math.pi * i / n
            verts.append((c[0] + r * math.sin(a) * math.cos(u), c[1] + r * math.sin(a) * math.sin(u), c[2] + r * math.cos(a)))
    t, b = len(verts), len(verts) + 1
    verts += [(c[0], c[1], c[2] + r), (c[0], c[1], c[2] - r)]
    for j in range(n - 2):
        for i in range(n):
            a_, b_ = j * n + i, j * n + (i + 1) % n
            faces.append((a_, b_, b_ + n))
            faces.append((a_, b_ + n, a_ + n))
    for i in range(n):
        faces.append((t, (i + 1) % n, i))
        faces.append((b, (n - 2) * n + i, (n - 2) * n + (i + 1) % n))
    return np.array(verts), faces


# ------------------------------------------------------------------- the fit --
S_PX, AY, H_DOME = 10.0, 66.0, 1.3


def project(P):
    P = np.asarray(P, dtype=float)
    return np.stack([AX + S_PX * P[..., 0], AY - S_PX * (P @ UPV)], -1)


def _fit():
    """Scale and height from the variant's size in pixels (outline included), on the se still."""
    global S_PX, H_DOME
    for _ in range(12):
        Vd = dome(H_DOME, {})[0] @ rot_z(45).T
        wid = Vd[:, 0].max() - Vd[:, 0].min()
        S_PX = (V_["width"] - 2 + 0.2) / wid
        hgt = ((Vd @ UPV).max() - (Vd @ UPV).min()) * S_PX + 2 - 0.2
        H_DOME *= 1.0 + 0.9 * (V_["height"] - hgt) / max(hgt, 1e-6)


_fit()
print(f"[blob] {VARIANT}: scale {S_PX:.2f} px/unit, dome height {H_DOME:.3f} radii; wanted {V_['width']} x {V_['height']} px")


# -------------------------------------------------------------------- poses ---
def channels(anim, f):
    """The deformation of frame f, and what rides on it: eyes (0 gone, 1 shut, 2 open), drops (the burst), bubble phase."""
    ph = 2 * math.pi * f / FRAMES
    D = dict(eyes=2, drops=None, bub=None)
    if anim == "idle":
        b = math.sin(ph - 0.3)                                   # the breath: down and wide, up and narrow
        D.update(sz=1.0 + 0.055 * b, sl=1.0 - 0.028 * b, sw=1.0 - 0.028 * b, sway=0.050 * math.sin(ph - 1.3),
                 bulge=0.030 * math.sin(ph - 2.4), foot=1.0 - 0.25 * b, bub=f / FRAMES)
    elif anim == "walk":
        # the crawl: the front reaches out low (the body long and flat), then the hump comes forward over it and the
        # back is drawn in (short and tall). The foot's lobes roll back under it as it goes.
        c = V_["crawl"]
        s_, c_ = math.sin(ph), math.cos(ph)
        D.update(sl=1.0 + c * s_, sz=1.0 - 0.75 * c * s_, sw=1.0 - 0.18 * c * s_, lean=0.20 * c_ + 0.04, fwd=0.10 * c * c_,
                 sway=0.030 * math.sin(ph + 0.8), foot=1.0 + 0.3 * s_, lob=1.2)
    elif anim == "attack":
        i = int(f) % FRAMES
        #            sz     sw/sl   lean   foot
        key = [(1.00, 1.00, 0.00, 1.0), (0.86, 1.08, -0.04, 1.5), (0.74, 1.15, -0.06, 1.9), (1.30, 0.87, 0.10, 0.3),
               (0.80, 1.12, 0.02, 1.8), (1.10, 0.95, 0.03, 0.7), (0.96, 1.02, 0.00, 1.2), (1.00, 1.00, 0.00, 1.0)][i]
        D.update(sz=key[0], sl=key[1], sw=key[1], lean=key[2], foot=key[3])
        if i in (0, 7):
            return channels("idle", 0)
    elif anim == "death":
        i = int(f) % FRAMES
        if i == 0:
            return channels("idle", 0)
        #            sz    spread  lean   foot  lob  eyes
        key = [None, (0.76, 1.12, -0.10, 1.6, 1.0, 1), (1.20, 0.94, 0.02, 0.5, 1.0, 2), (0.52, 1.14, -0.08, 1.6, 1.2, 0),
               (0.25, 1.08, -0.12, 1.4, 1.2, 0), (0.15, 1.00, -0.14, 1.3, 1.1, 0), (0.12, 0.97, -0.14, 1.3, 1.1, 0),
               (0.12, 0.97, -0.14, 1.3, 1.1, 0)][i]
        D.update(sz=key[0], sl=key[1], sw=key[1], lean=key[2], foot=key[3], lob=key[4], eyes=key[5],
                 drops={3: 0.35, 4: 0.75, 5: 1.0, 6: 1.0, 7: 1.0}.get(i))
    return D


def drops_at(t):
    """The drops of the burst at time t (0 just out, 1 landed): (centre, radius) in the world, the same from every side."""
    out = []
    n = V_["drops"]
    for k in range(n):
        a = 2 * math.pi * (k + 0.35) / n + 0.5
        stays = k == 1                                           # one drop lies where it lands, clear of the puddle; the rest fall back into it
        far = (1.95 if stays else 1.05) * R0
        r = far * (0.45 + 0.55 * t)
        dy = math.sin(a) * r
        if dy < 0:               # towards the camera: not past the puddle's own front edge
            dy *= 0.45
        size = 0.20 * R0 * (1.0 if stays else 1.0 - 0.9 * ease((t - 0.6) / 0.4))
        z = 1.35 * H_DOME * 4 * t * (1 - t) * (0.5 + 0.2 * (k % 2)) + size * 0.55
        out.append((np.array([math.cos(a) * r, dy, z]), size))
    return out


def pose(anim, f, view_deg):
    D = channels(anim, f)
    Rz = rot_z(view_deg)
    Vd, F = dome(H_DOME, D)
    W = Vd @ Rz.T
    # THE FOOT IS ON THE GROUND ROW IN EVERY FRAME: whatever it does (spread, reach, burst) the nearest point of the body
    # sits on row 72, so it is moved along the line of sight, never squashed and never left hovering
    back = np.array([0.0, -float((W @ UPV).min()) / math.sin(ELEV), 0.0])
    W = W + back
    tris = list(F)
    kind = [0] * len(F)
    if D["drops"] is not None:
        for c, r in drops_at(D["drops"]):
            bv, bf = ball(c + back, r)
            off = len(W)
            W = np.concatenate([W, bv])
            tris += [tuple(i + off for i in t_) for t_ in bf]
            kind += [1] * len(bf)
    eyes, eye_n = [], []
    if D["eyes"]:
        vd_, _ = dome(H_DOME, D)
        j_ = int(round(height_to_v(V_["eye_at"][1]) * NV))
        mid_ = vd_[j_ * NU:(j_ + 1) * NU].mean(axis=0)                  # the middle of the dome at the eyes' height
        for sx in (-1.0, 1.0):
            p_ = on_dome(H_DOME, D, sx * V_["eye_at"][0], V_["eye_at"][1])
            r_ = p_ - mid_
            r_[2] = 0.3 * math.hypot(r_[0], r_[1])                      # (the dome leans back a little at that height)
            eyes.append(p_ @ Rz.T + back)
            eye_n.append(r_ / np.linalg.norm(r_) @ Rz.T)                # the way that eye looks: decides whether the camera sees it
    core = np.array([0.0, -(V_["lean"] + D.get("lean", 0.0)) * 0.35 - D.get("fwd", 0.0), 0.36 * H_DOME * D.get("sz", 1.0)]) @ Rz.T
    core[0] += 0.5 * D.get("sway", 0.0) + D.get("bulge", 0.0)
    core = core + back
    return dict(W=W, tris=tris, kind=np.array(kind), D=D, eyes=eyes, eye_n=eye_n, core=core, view=view_deg, Rz=Rz, back=back,
                fwd=Rz @ np.array([0.0, -1.0, 0.0]))


# ------------------------------------------------------------ the ray caster --
_DIR = tuple((-VIEW).tolist())


def cast(P):
    W, tris = P["W"], P["tris"]
    bvh = BVHTree.FromPolygons(W.tolist(), tris, all_triangles=True)
    T_ = np.array(tris)
    fn = np.cross(W[T_[:, 1]] - W[T_[:, 0]], W[T_[:, 2]] - W[T_[:, 0]])
    vn = np.zeros_like(W)
    for k in range(3):
        np.add.at(vn, T_[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    cen = W.mean(0)
    if (vn * (W - cen)).sum() < 0:      # outward
        vn = -vn
    h = w = CELL * K
    cov = np.zeros((CELL, CELL))
    nrm = np.zeros((CELL, CELL, 3))
    dep = np.full((CELL, CELL), 99.0)
    knd = np.zeros((CELL, CELL))
    hgt = np.zeros((CELL, CELL))
    scr = project(W)
    x0, x1 = max(0, int(scr[:, 0].min()) - 1), min(CELL, int(scr[:, 0].max()) + 2)
    y0, y1 = max(0, int(scr[:, 1].min()) - 1), min(CELL, int(scr[:, 1].max()) + 2)
    rc = bvh.ray_cast
    for py in range(y0, y1):
        for px in range(x0, x1):
            n_hit, ns, ds, ks, zs = 0, np.zeros(3), 0.0, 0.0, 0.0
            for sj in range(K):
                t = (AY - (py + (sj + 0.5) / K)) / S_PX
                oy, oz = UPV[1] * t + VIEW[1] * 30.0, UPV[2] * t + VIEW[2] * 30.0
                for si in range(K):
                    ox = ((px + (si + 0.5) / K) - AX) / S_PX
                    hit = rc((ox, oy, oz), _DIR)
                    if hit[0] is None:
                        continue
                    tri = T_[hit[2]]
                    p0, p1, p2 = W[tri[0]], W[tri[1]], W[tri[2]]
                    v0, v1, v2 = p1 - p0, p2 - p0, np.array(hit[0]) - p0
                    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
                    den = max(d00 * d11 - d01 * d01, 1e-18)
                    b1, b2 = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
                    n_ = vn[tri[0]] * (1 - b1 - b2) + vn[tri[1]] * b1 + vn[tri[2]] * b2
                    ns += n_
                    ds += hit[3]
                    ks += P["kind"][hit[2]]
                    zs += hit[0][2]
                    n_hit += 1
            if n_hit:
                cov[py, px] = n_hit / (K * K)
                nrm[py, px] = ns / max(np.linalg.norm(ns), 1e-9)
                dep[py, px] = ds / n_hit
                knd[py, px] = ks / n_hit
                hgt[py, px] = zs / n_hit
    return dict(cov=cov, nrm=nrm, dep=dep, knd=knd, hgt=hgt)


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


A_CUT = 0.5
T_SHADE, T_LIT, T_LIGHT = float(arg("--tshade", 0.02)), float(arg("--tlit", 0.60)), float(arg("--tlight", 0.90))


def shade(B, P, prev=None):
    """Buffers of one frame -> index image (-1 = transparent)."""
    D = P["D"]
    cov = B["cov"]
    solid = cov >= A_CUT if prev is None else np.where(prev["solid"], cov >= A_CUT - 0.08, cov >= A_CUT + 0.08)
    for _ in range(2):       # no orphan pixels, no pinholes
        nb = sum(shifted(solid, dy, dx, False).astype(int) for dy, dx in N4)
        solid = (solid & (nb >= 1)) | (~solid & (nb == 4) & (cov > 0.2))
    v = B["nrm"] @ KEY
    flatness = min(max((D.get("sz", 1.0) - 0.12) / 0.5, 0.0), 1.0)      # a puddle has no shaded side
    lo_t = np.array([-9.0, T_SHADE * flatness - (1 - flatness), T_LIT + 0.20 * (1 - flatness), T_LIGHT + 0.2 * (1 - flatness)])
    tone = (v > lo_t[1]).astype(np.int64) + (v > lo_t[2]) + (v > lo_t[3])      # 0 shade, 1 body, 2 lit, 3 light
    if prev is not None and flatness > 0.9:      # a pixel keeps its tone while it is near the step
        pt = prev["tone"]
        hi_t = np.array([lo_t[1], lo_t[2], lo_t[3], 9.0])
        keep = prev["solid"] & solid & (v > lo_t[pt] - 0.06) & (v < hi_t[pt] + 0.06)
        tone = np.where(keep, pt, tone)
    drop = B["knd"] > 0.5
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    cols = np.array([C_SHADE, C_BODY, C_LIT, C_LIGHT])
    img[solid] = cols[tone[solid]]
    body = solid & ~drop
    # ---- the core: darker, seen through the gel (not where the light sits)
    if V_["core"] and flatness > 0.25:
        cx, cy = project(P["core"])
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        rx, ry = 0.40 * S_PX * D.get("sw", 1.0), 0.27 * H_DOME * S_PX * D.get("sz", 1.0) * math.cos(ELEV)
        inside = ((xx + 0.5 - cx) / max(rx, 0.5)) ** 2 + ((yy + 0.5 - cy) / max(ry, 0.5)) ** 2 < 1.0
        img[body & inside & (tone < 2)] = C_DEEP
    # ---- the light through the far side: one pixel inside the outline, low on the right
    edge = body & ~(shifted(solid, 0, -1, False) & shifted(solid, -1, 0, False) & shifted(solid, -1, -1, False))
    img[edge & (B["nrm"] @ BOUNCE > 0.50) & (tone == 0)] = C_BODY
    # ---- the foot: where it meets the ground it is in its own shade, on the side away from the light
    low = body & (B["hgt"] < 0.10 * H_DOME) & (v < 0.30) & (flatness > 0.5)
    img[low & ~edge] = C_DEEP
    # ---- the gloss: a hard little window of light where the dome looks at the light, and a dot under it
    if body.any():
        sp = np.where(body, B["nrm"] @ HALF, -9.0)
        gy, gx = np.unravel_index(int(np.argmax(sp + 0.002 * (np.arange(CELL)[None, :] * -1.0))), sp.shape)
        if prev is not None and prev.get("gloss") and abs(prev["gloss"][0] - gy) + abs(prev["gloss"][1] - gx) <= 1 \
                and body[prev["gloss"][0], prev["gloss"][1]] and sp[prev["gloss"][0], prev["gloss"][1]] > sp[gy, gx] - 0.012:
            gy, gx = prev["gloss"]       # it does not hop a pixel for nothing
        big_ = flatness > 0.5
        if flatness < 0.3:       # a puddle: its shine is a short dash on the side of the light, and a dot
            ys_, xs_ = np.nonzero(body)
            gy, gx = int(round(ys_.mean() - 0.18 * np.ptp(ys_))), int(round(xs_.mean() - 0.22 * np.ptp(xs_)))
        for dy, dx in (((0, 0), (0, 1), (1, 0), (1, 1), (3, 2)) if big_ else ((0, 0), (0, 1), (0, 2), (1, 5))):
            y_, x_ = gy + dy, gx + dx
            if 0 <= y_ < CELL and 0 <= x_ < CELL and body[y_, x_] and (shifted(solid, 1, 0, False) & shifted(solid, 0, 1, False))[y_, x_]:
                img[y_, x_] = C_GLOSS
        gloss = (gy, gx)
    else:
        gloss = None
    # ---- a bubble rising through it (idle only): one light pixel
    if D.get("bub") is not None and V_["bubbles"]:
        for k in range(V_["bubbles"]):
            t = (D["bub"] + k / V_["bubbles"]) % 1.0
            if 0.12 < t < 0.88:
                pb = np.array([(0.42 - 0.62 * k) * R0, 0.0, (0.12 + 0.50 * t) * H_DOME]) + P["back"]
                bx, by = (int(math.floor(c_)) for c_ in project(pb))
                if 0 <= by < CELL and 0 <= bx < CELL and body[by, bx] and img[by, bx] in (C_BODY, C_SHADE, C_DEEP, C_LIT):
                    img[by, bx] = C_LIGHT if img[by, bx] != C_SHADE else C_LIT
    # ---- the drops of the burst: a lit pixel on each
    dl = drop & solid & (v > 0.55)
    img[dl] = C_LIGHT
    # ---- the eyes: on the front of the dome; only those the camera can see
    ew, eh = V_["eye"]
    for e_, en_ in (zip(P["eyes"], P["eye_n"]) if D["eyes"] else []):
        ex, ey = project(e_)
        xi, yi = int(math.floor(ex - (ew - 1) / 2.0)), int(math.floor(ey - (eh - 1) / 2.0))
        if not (0 <= yi < CELL - eh and 0 <= xi < CELL - ew):
            continue
        if float(en_ @ VIEW) < 0.10:         # it looks away from the camera (decided on the model, so that left and right views agree)
            continue
        rows = range(eh) if D["eyes"] == 2 else range(eh - 1, eh)      # shut: its lowest row only
        for dy in rows:
            for dx in range(ew):
                if body[yi + dy, xi + dx]:
                    img[yi + dy, xi + dx] = C_EYE
        if C_SHINE is not None and D["eyes"] == 2 and ew >= 2 and eh >= 2:
            img[yi, xi] = C_SHINE
    # ---- the outline over everything
    ringm = ~solid & grow(solid)
    img[ringm] = C_OUT
    img[:1, :] = -1
    img[-1:, :] = -1
    return img, dict(solid=solid, tone=tone, gloss=gloss)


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
AY = BOT_ROW - 0.1         # the ground row: pose() puts the nearest point of every frame on it

cells = {}
for dname, deg in DIRS:
    still = None
    for anim in ANIMS:
        loop = anim in ("idle", "walk")
        bufs = {}
        for f in range(FRAMES):
            P = pose(anim, f, deg)
            bufs[f] = (cast(P), P)
        state = None
        for _pass in range(2 if loop else 1):
            for f in range(FRAMES):
                if f == FRAMES - 1 and anim == "death":
                    pass                                         # the last two frames are one picture: it lies still
                elif anim in ("attack", "death") and f == 0 and still is not None:
                    img, state = still                           # the very picture the idle shows
                elif anim == "attack" and f == FRAMES - 1 and still is not None:
                    img, state = still
                else:
                    img, state = shade(bufs[f][0], bufs[f][1], state)
                if anim == "idle" and f == 0:
                    still = (img, state)
                cells[(dname, anim, f)] = img
    print(f"[blob] {dname} done ({time.time() - T0:.0f}s)", flush=True)

# ------------------------------------------------------------------- reports --
used = sorted({PAL[i] for v in cells.values() for i in np.unique(v[v >= 0])})
print(f"[blob] colours used: {len(used)} (limit 32): {' '.join(used)}")
for dname, _ in DIRS:
    if (dname, "idle", 0) in cells:
        ys, xs = np.nonzero(cells[(dname, "idle", 0)] >= 0)
        print(f"[blob] {dname:>2} still: rows {ys.min()}..{ys.max()} = {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()} = {xs.max() - xs.min() + 1} px")
for (dname, anim, f), im in cells.items():
    ys, xs = np.nonzero(im >= 0)
    if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() > BOT_ROW:
        print(f"[blob] WARNING {dname} {anim} {f}: margins L {xs.min()} T {ys.min()} R {CELL - 1 - xs.max()}, bottom row {ys.max()}")
for anim in ANIMS:
    for dname, _ in DIRS:
        bot = [int(np.nonzero(cells[(dname, anim, f)] >= 0)[0].max()) for f in range(FRAMES)]
        top = [int(np.nonzero(cells[(dname, anim, f)] >= 0)[0].min()) for f in range(FRAMES)]
        cx = [float(np.nonzero(cells[(dname, anim, f)] >= 0)[1].mean()) for f in range(FRAMES)]
        if dname in ("se", "s", "e", "n"):
            print(f"[blob] {dname:>2} {anim:6s} top rows {top}  bottom rows {bot}  mean col {' '.join(f'{c:.1f}' for c in cx)}")
for dname, _ in DIRS:
    if all((dname, a_, 0) in cells for a_ in ("idle", "walk", "attack", "death")):
        df = lambda a, b: int((cells[a] != cells[b]).sum())
        print(f"[blob] {dname:>2} pixels differing: attack 0 vs still {df((dname, 'attack', 0), (dname, 'idle', 0))}, attack 7 vs still "
              f"{df((dname, 'attack', 7), (dname, 'idle', 0))}, death 0 vs still {df((dname, 'death', 0), (dname, 'idle', 0))}, "
              f"death 6 vs 7 {df((dname, 'death', 6), (dname, 'death', 7))}, idle 7 vs 0 {df((dname, 'idle', 7), (dname, 'idle', 0))}, "
              f"walk 7 vs 0 {df((dname, 'walk', 7), (dname, 'walk', 0))}")

# -------------------------------------------------------------------- output --
for dname, _ in DIRS:
    if "idle" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}.png"), to_rgba(cells[(dname, "idle", 0)]))
    for a in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_{dname}_{a}.png"), np.concatenate([to_rgba(cells[(dname, a, f)]) for f in range(FRAMES)], 1))
    if "death" in ANIMS:
        save_rgba(os.path.join(OUT, f"{UNIT}_corpse_{dname}.png"), to_rgba(cells[(dname, "death", FRAMES - 1)]))

CROP = lambda c: c[40:78, 20:60]          # the part of the cell a blob can be in (this variant is small)
if V_["width"] > 36 or V_["height"] > 34:
    CROP = lambda c: c[2:78, 2:78]
for a in ANIMS:            # one sheet an animation: a row a direction, all eight frames, 4x (the ground row marked)
    rows_ = []
    for dname in [d for d in COMPASS if (d, a, 0) in cells]:
        fr = []
        for f in range(FRAMES):
            c = flat(to_rgba(cells[(dname, a, f)]), BG_DARK if dname in ("se", "s", "n", "w") else "44444b")
            c[BOT_ROW + 1, ::2, :3] = (90, 90, 100)
            fr.append(CROP(c))
        rows_.append(np.concatenate(fr, 1))
    if rows_:
        save_rgba(os.path.join(VIEWS, f"sheet_{a}.png"), big(np.concatenate(rows_, 0), 4))
        small = np.concatenate([np.concatenate([CROP(flat(to_rgba(cells[(d, a, f)]), BG_SAND)) for f in range(FRAMES)], 1)
                                for d in COMPASS if (d, a, 0) in cells], 0)
        save_rgba(os.path.join(VIEWS, f"sheet_{a}_1x.png"), small)

have = lambda d: (d, "idle", 0) in cells
sheet = lambda row, crop, k, bgs: np.concatenate([np.concatenate([big(flat(crop(c), bg), k) for c in row], 1) for bg in bgs], 0)
KCROP = lambda c: c[16:78, 10:74]
if have("se") and have("ne"):      # current | new, se and ne: there is no current pixel sprite, so that side is empty
    empty = np.zeros((CELL, CELL, 4), np.uint8)
    cur = {}
    for d in ("se", "ne"):
        p_ = os.path.join(PIX, f"{UNIT}_{d}.png")
        cur[d] = load_rgba(p_) if os.path.exists(p_) else empty
    save_rgba(os.path.join(OUT, "compare.png"),
              sheet([cur["se"], to_rgba(cells[("se", "idle", 0)]), cur["ne"], to_rgba(cells[("ne", "idle", 0)])], KCROP, 4, (BG_SAND, BG_DARK)))
if all(have(d) for d in COMPASS):
    save_rgba(os.path.join(OUT, "eight.png"), sheet([to_rgba(cells[(d, "idle", 0)]) for d in COMPASS], CROP, 6, (BG_DARK, BG_SAND)))
if all((d, "death", FRAMES - 1) in cells for d in COMPASS):
    save_rgba(os.path.join(OUT, "corpses.png"),
              sheet([to_rgba(cells[(d, "death", FRAMES - 1)]) for d in COMPASS], CROP, 6, (BG_DARK, BG_SAND)))
if have("se"):             # beside the Slime Knight it comes out of: 4x, and 1x under it
    row = ([load_rgba(KNIGHT_SE)] if os.path.exists(KNIGHT_SE) else []) + [to_rgba(cells[("se", "idle", 0)])]
    if have("s"):
        row.append(to_rgba(cells[("s", "idle", 0)]))
    big_ = sheet(row, lambda c: c[14:78, 12:76], 4, (BG_SAND, BG_DARK))
    small_ = sheet(row, lambda c: c[14:78, 12:76], 1, (BG_SAND, BG_DARK))
    pad_ = np.zeros((small_.shape[0], big_.shape[1], 4), np.uint8)
    pad_[..., :3], pad_[..., 3] = hex_rgb("202024"), 255
    pad_[:, :small_.shape[1]] = small_
    save_rgba(os.path.join(OUT, "lineup.png"), np.concatenate([big_, pad_], 0))

if not PARTIAL and "--no-gif" not in ARGV:
    try:
        res = subprocess.run(["node", GIF_ALL, os.path.join(OUT, "all.gif"), f"--unit={UNIT}", f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=180)
        print("[blob]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[blob] gif failed:", ex)
print(f"[blob] done in {time.time() - T0:.0f}s -> {OUT}")
