"""Wildheart (unit id `wildheart`) -- the Overgrowth's rare: the beating heart of the grove, built and posed in Blender,
ray-cast to hard pixels. The camera, key light, ray caster, tone steps, outline and export of the approved Ogre (ogre.py)
live on in grove.py beside this file; the body is new and nothing of the Ogre is left.

  blender -b --factory-startup -P tools/blender-sprites/wildheart/wildheart.py -- [--quick | --dirs se,ne | --anims attack
                                                                                    | --enter-only | --out <dir>]
  --scale 1.5   the same figure rendered larger (the rare as the dungeon meets it: cell 144, ground point (72, 136), into
                out_big/); what is stamped or counted in whole pixels has its own larger version (SC below).
                Without it nothing here is any different.      --cell 192   another cell for it

A broad, hunched spirit of split golden heartwood. Its chest stands open round a burning golden heart, held by broken ribs
of wood; sap glows in cracks from it over the shoulders into the arms, down to the roots, and through a great split in its
back. Bark and thorns on shoulders and forearms, long branch arms with twig claws, root legs, a crown of golden autumn
leaves, white-gold eyes under a heavy brow. 96 px cell, ground point (48, 88).

The trunk is two halves that fit: they stand open while it grows round the heart (enter) and fall apart when it dies.

  idle    slow breath; the heart beats once a loop, in two sizes
  walk    a heavy trudge, claws swinging low
  attack  both claws go up (1, 2), are raked straight down, the heart flaring (3), held (4), and it rises again (5, 6)
  death   the light runs out of the cracks (1, 2), it splits (3) and falls apart (4, 5) into a dark husk with two green buds (6)
  enter   wildheart_s_heart.png, 18 frames: the heart alone (0-2, a loop), and the wood grows round it

Model axes: X = side (+X is its LEFT), -Y = front, Z = up.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import grove as g
from grove import (np, arg, FRAMES, UPV, VIEW, ease, lerp, px_up, tube, superellipsoid, grid, sweep, moved, merge, catmull, hash1,
                   T, R4, rot, ypr, unitv, aim, xform, ik2, limb_m, path_center, axis_center, part, gap, RI, PARTS, PN, ci)

UNIT = "wildheart"
SC = float(arg("--scale", 1))                # 1: the Wildheart as it was approved; 1.5: the rare, half again as big
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out" if SC == 1 else "out_big")))
g.configure(96 if SC == 1 else int(arg("--cell", 8 * math.ceil(96 * SC / 8))), 61.0 * SC)


def spx(v):
    """A count of whole pixels at this scale (halves go outwards: 1 -> 2, 2 -> 3 at 1.5)."""
    return v if SC == 1 else int(math.copysign(math.floor(abs(v) * SC + 0.5), v))



# ------------------------------------------------------------------ palette ---
RAMPS = {  # shadow, base, light, highlight, line
    "wood":  ("3a2811", "6b5327", "a97f30", "deb657", "241709"),      # the trunk: heartwood
    "limb":  ("4a3312", "85611f", "c4962f", "f0cc66", "241709"),      # arms, face, ribs, thorns: the same wood, a tone up
    "bark":  ("2b1f12", "513d21", "88693a", "bf9e62", "1c1108"),      # bark left on shoulders, forearms and roots; the husk
    "leaf":  ("a04f12", "d98a1a", "f7b733", "ffe48a", "5e2c0c"),
    "dry":   ("5e2c0c", "a04f12", "a97f30", "c4962f", "241709"),      # its leaves when it is dead
    "heart": ("f59e0b", "facc15", "fff08a", "fffbe0", "b4690e"),
    "ember": ("5e2c0c", "a04f12", "d98a1a", "f7b733", "241709"),      # the heart going out
    "hollow": ("2a1206",) * 5,
    "hot":   ("7a2f08",) * 5,
    "sap0":  ("fff08a",) * 5, "sap1": ("facc15",) * 5, "sap2": ("f59e0b",) * 5, "sap3": ("b4690e",) * 5,
    "bud":   ("3f7a2a", "7cc243", "c6f06a", "c6f06a", "1c1108"),
}
# (name, ramp, weight, t0, t1, t2, rim, takes cast shadow, kind)
REGIONS = [
    ("wood", "wood", 1.0, 0.12, 0.60, 0.88, 2, True, ""),
    ("grain", "wood", 1.3, 0.66, 9.0, 9.0, -1, False, ""),
    ("limb", "limb", 1.0, 0.06, 0.52, 0.86, 2, False, ""),
    ("lgrain", "limb", 1.3, 0.60, 9.0, 9.0, -1, False, ""),
    ("face", "limb", 1.2, -0.10, 0.42, 0.84, 2, False, ""),
    ("browr", "wood", 1.5, -0.10, 0.50, 0.86, 2, False, ""),
    ("rib", "limb", 1.4, -0.10, 0.30, 0.74, 2, False, ""),
    ("thorn", "limb", 1.5, -0.40, 0.00, 0.40, 3, False, ""),
    ("bark", "bark", 1.0, 0.08, 0.55, 0.87, 2, False, ""),
    ("bgrain", "bark", 1.3, 0.62, 9.0, 9.0, -1, False, ""),
    ("split", "limb", 1.0, 0.30, 0.80, 9.0, 2, False, ""),            # raw wood on the faces of the split
    ("dsplit", "bark", 1.0, 0.10, 0.70, 0.93, 2, False, ""),
    ("leaf", "leaf", 1.0, 0.04, 0.52, 0.88, 2, False, ""),
    ("rust", "ember", 1.0, 0.00, 0.50, 0.90, 2, False, ""),
    ("rvein", "ember", 1.2, 0.34, 0.97, 9.0, -1, False, ""),
    ("vein", "leaf", 1.2, 0.34, 0.97, 9.0, -1, False, ""),
    ("dry", "dry", 1.0, 0.10, 0.60, 0.92, 2, False, ""),
    ("heart", "heart", 1.8, 0.02, 0.66, 0.95, -1, False, "emit"),
    ("ember", "ember", 1.6, -0.10, 0.50, 0.90, -1, False, ""),
    ("hollow", "hollow", 1.4, 0, 9, 9, -1, False, "flat"),
    ("hot", "hot", 1.3, 0, 9, 9, -1, False, "flat"),
    ("socket", "hollow", 1.6, 0, 9, 9, -1, False, "flat"),
    ("sap0", "sap0", 2.4, 0, 9, 9, -1, False, "flat"),
    ("sap1", "sap1", 2.4, 0, 9, 9, -1, False, "flat"),
    ("sap2", "sap2", 2.4, 0, 9, 9, -1, False, "flat"),
    ("sap3", "sap3", 2.2, 0, 9, 9, -1, False, "flat"),
    ("bud", "bud", 1.6, -0.10, 0.45, 9.0, -1, False, ""),
]
GROUPS = ["torso", "pelvis", "head", "brow", "heart", "rib_l", "rib_r", "thorn", "leafA", "leafB", "leafC", "legs", "foot_l", "foot_r",
          "arm_lu", "arm_lf", "hand_l", "cap_l", "arm_ru", "arm_rf", "hand_r", "cap_r", "bud", "stalk", "twig"]
g.define("1c1108", RAMPS, REGIONS, GROUPS)
gap("leaf*", "leaf*", 0.016, soft=True)
gap("head", "leaf*", 0.006, both=False, soft=True)
gap("head", "brow", 0.004, both=False, soft=True)
gap("brow", "head", 9.0, both=False)
gap("leaf*", "twig", 0.004, both=False, soft=True)
gap("torso", "head", 0.012, both=False)
gap("torso", "brow", 0.012, both=False)
gap("torso", "leaf*", 0.012, both=False)
gap("torso", "rib_*", 0.006, both=False)
gap("torso", "thorn", 9.0)
gap("cap_*", "thorn", 9.0)
gap("arm_*", "thorn", 9.0)
gap("torso", "heart", 9.0)
gap("rib_*", "heart", 9.0)
gap("heart", "rib_*", 0.004, both=False)
gap("torso", "pelvis", 9.0)
gap("pelvis", "legs", 9.0)
gap("torso", "legs", 9.0)
gap("torso", "cap_*", 0.004, both=False, soft=True)
gap("stalk", "bud", 9.0)
for s_ in ("l", "r"):
    gap(f"arm_{s_}u", f"arm_{s_}f", 9.0)
    gap(f"arm_{s_}f", f"hand_{s_}", 9.0)
    gap(f"arm_{s_}u", f"cap_{s_}", 0.006, both=False, soft=True)
    gap("legs", f"foot_{s_}", 9.0)
    for a_ in (f"arm_{s_}u", f"arm_{s_}f", f"hand_{s_}"):
        gap("torso", a_, 0.022, both=False)
        gap("cap_*", a_, 0.022, both=False)
C_OUT, C_WHITE, C_PALE, C_GOLD, C_AMB, C_DEEP, C_HOLLOW, C_FACE, C_FACE1 = (ci(h) for h in (
    "1c1108", "fffbe0", "fff08a", "facc15", "f59e0b", "b4690e", "2a1206", "4a3312", "85611f"))

# ------------------------------------------------------------------- the body --
HIP, ANKLE = np.array([0.098, 0.010, 0.330]), np.array([0.0, 0.010, 0.060])
TH, SH = 0.170, 0.165
SHO = np.array([0.232, 0.000, 0.715])
UA, FA = 0.250, 0.275
Z_HIP, Z_WAIST = 0.330, 0.420
DH = 0.042                                                # the head was built lower; everything of it goes up by this
HC = np.array([0.0, -0.170, 0.835 + DH])                       # the middle of the head
NECK = np.array([0.0, -0.100, 0.760 + DH])
HEART = np.array([0.0, -0.160, 0.578])
HEART_S = 0.86


# ---- the trunk
SECS = catmull([(0.330, 0.092, 0.084, 0.012), (0.390, 0.112, 0.100, 0.012), (0.470, 0.146, 0.128, 0.010), (0.560, 0.186, 0.152, 0.008), (0.660, 0.216, 0.168, 0.010),
                (0.755, 0.214, 0.168, 0.022), (0.830, 0.164, 0.138, 0.030), (0.880, 0.094, 0.086, 0.026), (0.905, 0.012, 0.012, 0.024)], 3)
_z = np.array([s[0] for s in SECS])


def trunk_r(z):
    return tuple(float(np.interp(z, _z, [s[k] for s in SECS])) for k in (1, 2, 3))


def trunk_at(a, z, out=0.0):
    """A point on the trunk: azimuth a (degrees, 0 = front, + = its left), height z; knotted like a stem that split and grew on."""
    rx, ry, cy = trunk_r(z)
    r = 1.0 + 0.045 * math.cos(math.radians(5 * a)) * min(1.0, max(0.0, (0.80 - z) / 0.2)) + 0.030 * math.sin(math.radians(3 * a) + 9.0 * z)
    t = math.radians(a)
    return np.array([(rx * r + out) * math.sin(t), cy - (ry * r + out) * math.cos(t), z])


def half(sg):
    n = 15
    arc = grid(lambda u, v: trunk_at(sg * 180.0 * u, SECS[int(round(v * (len(SECS) - 1)))][0]) * (1.0, 1.0, 1.0), n, len(SECS) - 1)

    def face(u, v):
        z = SECS[int(round(v * (len(SECS) - 1)))][0]
        a, b = trunk_at(0.0, z), trunk_at(180.0, z)
        return (0.0, a[1] + (b[1] - a[1]) * u, z)
    return merge(arc, grid(face, 6, len(SECS) - 1))


for s_, sg_ in (("l", 1.0), ("r", -1.0)):
    part(f"torso_{s_}", half(sg_), "wood", "hollow", group="torso", caster=True, m=f"B_{s_}",
         center=lambda p, sg=sg_: (sg * 0.10, p[1], p[2]) if abs(p[0]) < 0.003 else (0.0, 0.010, p[2]))
part("pelvis", tube([(0.250, 0.060, 0.055, 0.0, 0.008), (0.285, 0.108, 0.092, 0.0, 0.010), (0.340, 0.112, 0.098, 0.0, 0.012), (0.395, 0.104, 0.092, 0.0, 0.012), (0.425, 0.070, 0.062, 0.0, 0.012)],
                    seg=22), "bark", group="pelvis", center=axis_center, m="P")

# ---- broken ribs of wood round the hollow: three a side, bent out and in again over the heart's edge
for s_, sg_ in (("l", 1.0), ("r", -1.0)):
    for k_, (z0, z1, a0, a1, w_) in enumerate(((0.752, 0.700, 54, 24, 0.022), (0.610, 0.598, 66, 42, 0.024), (0.480, 0.446, 54, 26, 0.021))):
        dz = 0.012 * sg_ * (1 if k_ != 1 else -1.4)
        pts_ = [trunk_at(sg_ * lerp(a0, a1, t_), lerp(z0, z1, t_) + dz, 0.004 + o_) for t_, o_ in ((0, -0.016), (0.3, 0.014), (0.6, 0.032), (0.85, 0.036), (1.0, 0.030))]
        part(f"rib_{s_}{k_}", sweep(catmull(pts_, 2), lambda t, w=w_: w * (1.0 - 0.80 * t ** 1.6), seg=7), "rib", group=f"rib_{s_}", center=path_center(pts_), m=f"B_{s_}")

# ---- the heart (origin = its middle): two lobes and a point, a little crooked, the way a real one hangs
_hs = [superellipsoid(0.112, 0.088, 0.112, U=16, V=9, c=(-0.043, 0.0, 0.034)), superellipsoid(0.106, 0.084, 0.104, U=16, V=9, c=(0.045, 0.002, 0.028)),
       tube([(-0.112, 0.006, 0.006, 0.008), (-0.078, 0.036, 0.030, 0.005), (-0.036, 0.072, 0.042, 0.001), (0.004, 0.090, 0.043, 0.0), (0.030, 0.074, 0.034, 0.0)], seg=18)]
part("heart", merge(*_hs), "heart", group="heart", center=lambda p: (p[0] * 0.5, 0.0, min(max(p[2], -0.05), 0.02)), m="HEART")

# ---- the head: a blunt block of wood, low before the hump; a brow like a broken bough
_head = tube([(0.735, 0.030, 0.030, 0.0, -0.178), (0.752, 0.064, 0.060, 0.0, -0.172), (0.785, 0.084, 0.080, 0.0, -0.170), (0.830, 0.094, 0.092, 0.0, -0.166), (0.875, 0.092, 0.092, 0.0, -0.160),
              (0.915, 0.070, 0.074, 0.0, -0.152), (0.935, 0.020, 0.020, 0.0, -0.150)], seg=22)
part("head", moved(_head, z=DH), "face", group="head", center=lambda p: (0, HC[1], min(max(p[2], 0.78 + DH), 0.89 + DH)), m="H", caster=True)
part("sockets", merge(*[superellipsoid(0.064, 0.060, 0.056, 0.8, 0.8, U=12, V=8, c=(sx_ * 0.049, -0.238, 0.838 + DH)) for sx_ in (-1, 1)]), "socket", group="head", m="H",
     center=lambda p: (0.049 if p[0] > 0 else -0.049, -0.238, 0.838 + DH))
part("brow", moved(merge(*[sweep([(sx_ * 0.128, -0.176, 0.930), (sx_ * 0.098, -0.222, 0.908), (sx_ * 0.050, -0.256, 0.884), (sx_ * 0.008, -0.262, 0.862)],
                                 lambda t: float(np.interp(t, (0, 0.3, 0.7, 1), (0.004, 0.017, 0.022, 0.016))), seg=8) for sx_ in (-1, 1)]), z=DH), "browr", group="brow",
     center=path_center([(-0.128, -0.176, 0.930 + DH), (-0.098, -0.222, 0.908 + DH), (-0.050, -0.256, 0.884 + DH), (0, -0.262, 0.862 + DH), (0.050, -0.256, 0.884 + DH), (0.098, -0.222, 0.908 + DH), (0.128, -0.176, 0.930 + DH)]), m="H")
part("nose", sweep([(0.0, -0.236, 0.880 + DH), (0.002, -0.262, 0.846 + DH), (0.004, -0.284, 0.808 + DH), (0.0, -0.256, 0.796 + DH)], lambda t: 0.013 + 0.010 * t, seg=7), "face", group="head", m="H")
EYE_L, EYE_R = np.array([0.047, -0.262, 0.842 + DH]), np.array([-0.047, -0.262, 0.842 + DH])


def az_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])


# ---- the crown: big torn leaves, standing up and back like a fire
def leaf_geo(root, d, up, length, width, thick=0.026, curl=0.0, n=8):
    root, d, up = np.array(root, dtype=float), unitv(d), np.array(up, dtype=float)
    path = [root + d * length * t + unitv(up) * curl * length * t * t for t in np.linspace(0, 1, n)]
    wid = lambda t: float(np.interp(t, (0, 0.16, 0.34, 0.50, 0.62, 0.80, 1.0), (0.30, 0.62, 1.0, 0.80, 0.84, 0.42, 0.03)))
    return sweep(path, lambda t: 0.5 * thick * wid(t) + 0.001, seg=8, up=tuple(up), flat=width / thick), path


def leaf_attr(geo, n=8):
    return [(abs(math.cos(2 * math.pi * (i % 8) / 8)), (i // 8) / (n - 1)) if i < 8 * n else (0.0, float(i > 8 * n)) for i in range(len(geo[0]))]


LEAVES = []
CROWN = HC + (0.0, 0.012, 0.060)
for i_, (az_, el_, daz_, del_, ln_, wd_, gr_, rg_) in enumerate((
        (4, 68, 176, 48, 0.170, 0.108, "leafA", "leaf"), (50, 50, 122, 30, 0.180, 0.108, "leafB", "rust"), (-48, 50, -118, 33, 0.180, 0.108, "leafC", "leaf"),
        (86, 26, 96, 24, 0.175, 0.106, "leafC", "leaf"), (-86, 26, -98, 28, 0.170, 0.106, "leafB", "rust"), (124, 44, 132, 50, 0.172, 0.112, "leafA", "leaf"), (-122, 44, -130, 46, 0.168, 0.112, "leafA", "leaf"),
        (178, 40, 176, 34, 0.180, 0.120, "leafB", "rust"), (146, 10, 146, -14, 0.200, 0.116, "leafC", "leaf"), (-146, 10, -148, -10, 0.195, 0.116, "leafC", "leaf"), (180, 22, 178, -34, 0.170, 0.124, "leafA", "leaf"), (150, 46, 120, 84, 0.200, 0.092, "leafC", "leaf"), (-148, 46, -120, 80, 0.190, 0.092, "leafB", "leaf"), (180, 50, 178, 86, 0.225, 0.092, "leafA", "leaf"))):
    d_ = az_dir(daz_, del_)
    up_ = az_dir(az_, el_) + np.array([0, 0, 0.2])
    geo_, path_ = leaf_geo(CROWN + az_dir(az_, el_) * (0.070, 0.070, 0.030), d_, up_ - d_ * float(up_ @ d_), ln_, wd_, curl=0.10)
    part(f"leaf{i_}", geo_, rg_, group=gr_, m="CROWN", center=path_center(path_), attr=leaf_attr(geo_))
    LEAVES.append(f"leaf{i_}")

for k_, (a_, d1_, d2_) in enumerate(((58, (0.75, 0.55, 0.50), (0.30, 0.90, 0.50)), (-60, (-0.80, 0.55, 0.45), (-0.35, 0.90, 0.50)))):      # bare twigs through the leaves, forked
    r0_ = CROWN + az_dir(a_, 30) * (0.070, 0.070, 0.030)
    e1_ = r0_ + unitv(d1_) * 0.085
    part(f"twig{k_}", merge(sweep([r0_, r0_ + unitv(d1_) * 0.055, e1_, e1_ + unitv(np.array(d1_) * (1.2, 1, 0.5)) * 0.080], lambda t: 0.017 * (1 - t) + 0.004, seg=6),
                             sweep([r0_ + unitv(d1_) * 0.080, e1_ + unitv(d2_) * 0.050, e1_ + unitv(d2_) * 0.110], lambda t: 0.014 * (1 - t) + 0.003, seg=6)), "bark", group="twig", m="CROWN", center=path_center([r0_, e1_, e1_ + unitv(d1_) * 0.08], [e1_, e1_ + unitv(d2_) * 0.11]))


# ---- shoulders: caps of old bark, thorns standing out of them
def thorn(root, d, ln, r=0.020, bend=(0, 0, 0.3)):
    root, d = np.array(root, dtype=float), unitv(d)
    pts = [root - d * 0.02 + d * (ln + 0.02) * t + np.array(bend) * ln * t * t for t in (0, 0.35, 0.7, 1.0)]
    return sweep(pts, lambda t: r * (1 - t) ** 0.85 + 0.0015, seg=6)


for s_, sg_ in (("l", 1.0), ("r", -1.0)):
    c_ = SHO * (sg_, 1, 1) + (0.0, 0.004, 0.030)
    part(f"cap_{s_}", superellipsoid(0.200, 0.196, 0.150, 0.9, 0.9, U=16, V=9, c=tuple(c_)), "bark", group=f"cap_{s_}", m=f"B_{s_}", caster=True)
    th = [((0.030, -0.060, 0.050), (0.35, -0.50, 0.80), 0.105), ((0.070, 0.010, 0.050), (0.85, 0.00, 0.75), 0.125), ((0.020, 0.070, 0.055), (0.30, 0.65, 0.80), 0.110)]
    part(f"thorn_s{s_}", merge(*[thorn(c_ + np.array(p_) * (sg_, 1, 1), np.array(d2_) * (sg_, 1, 1), ln2_, 0.024) for p_, d2_, ln2_ in th]), "thorn", group="thorn", m=f"B_{s_}")
    THS = [np.array(c_ + np.array(p_) * (sg_, 1, 1)) for p_, _, _ in th]
for s_, a_, z_, ln_ in (("l", 150, 0.800, 0.090), ("r", -146, 0.785, 0.100)):
    part(f"thorn_b{s_}", thorn(trunk_at(a_, z_), az_dir(a_, 35), ln_, 0.022), "thorn", group="thorn", m=f"B_{s_}")

# ---- arms: long boughs, knotted at the elbow, swelling to the wrist; claws of four hard twigs
def bough(secs, ridges, depth, twist, seg=20):
    """A limb of wood: a tube with ridges that wind along it, so the light breaks on it as on a twisted branch."""
    V, F = tube(secs, seg=seg)
    out = []
    for x, y, z in V:
        a = math.atan2(x, -y)
        k = 1.0 + depth * math.cos(ridges * a + twist * z) + 0.5 * depth * math.cos((ridges - 1) * a - 0.6 * twist * z + 1.3)
        out.append((x * k, y * k, z))
    return out, F


_ua = bough([(0.030, 0.036, 0.038), (0.0, 0.056, 0.056), (-0.060, 0.046, 0.045), (-0.120, 0.037, 0.037), (-0.190, 0.042, 0.042), (-UA, 0.056, 0.056)], 4, 0.13, 16.0)
_fa = bough([(0.034, 0.030, 0.030), (0.0, 0.058, 0.058), (-0.050, 0.044, 0.044), (-0.140, 0.040, 0.040), (-0.210, 0.050, 0.047), (-FA, 0.036, 0.034)], 4, 0.13, -14.0)


def claws(sg):
    """Three long hard twigs and a thumb, spread like a rake: gaps between them, bent at the knuckle, sharp."""
    out = [superellipsoid(0.080, 0.066, 0.076, 0.9, 0.9, U=12, V=7, c=(0.0, 0.0, -0.018))]
    for x0, x1, y1, ln in ((0.030, 0.104, -0.020, 0.185), (0.002, 0.016, -0.012, 0.215), (-0.028, -0.080, -0.020, 0.190)):
        out.append(sweep(catmull([(x0, 0.0, -0.030), (lerp(x0, x1, 0.85), 0.022, -0.030 - 0.46 * ln), (x1, 0.006, -0.030 - 0.78 * ln), (x1 * 0.92, -0.034 + y1, -0.030 - ln)], 3),
                         lambda t: float(np.interp(t, (0, 0.30, 0.50, 0.75, 1), (0.017, 0.0135, 0.0165, 0.012, 0.002))), seg=6, up=(0.3, 1, 0)))
    out.append(sweep(catmull([(sg * -0.030, -0.014, -0.016), (sg * -0.066, -0.056, -0.040), (sg * -0.070, -0.090, -0.090), (sg * -0.052, -0.106, -0.130)], 3), lambda t: 0.0165 * (1 - t) ** 0.6 + 0.002, seg=6, up=(0.3, 1, 0)))
    return merge(*out)


for s_, sg_ in (("l", 1.0), ("r", -1.0)):
    part(f"ua_{s_}", _ua, "limb", group=f"arm_{s_}u", center=axis_center)
    part(f"fa_{s_}", _fa, "limb", group=f"arm_{s_}f", center=axis_center)
    part(f"hand_{s_}", claws(sg_), "limb", group=f"hand_{s_}", center=None)
    part(f"thorn_f{s_}", merge(thorn((sg_ * 0.040, 0.020, -0.050), (sg_ * 0.8, 0.45, 0.50), 0.095, 0.021, (0, 0, 0.35)), thorn((sg_ * 0.040, 0.012, -0.130), (sg_ * 0.9, 0.30, 0.45), 0.085, 0.019, (0, 0, 0.35)),
                               thorn((sg_ * 0.034, 0.006, -0.205), (sg_ * 0.9, 0.20, 0.40), 0.065, 0.017, (0, 0, 0.35))), "thorn", group="thorn", m=f"fa_{s_}")

# ---- root legs
_th = bough([(0.030, 0.056, 0.058), (-0.050, 0.064, 0.066), (-0.120, 0.050, 0.052), (-TH, 0.056, 0.058)], 5, 0.11, 14.0)
_sh = bough([(0.026, 0.044, 0.046), (-0.030, 0.056, 0.058), (-0.100, 0.046, 0.048), (-SH, 0.068, 0.068)], 5, 0.12, -12.0)
_toes = [superellipsoid(0.128, 0.134, 0.096, U=12, V=7, c=(0.0, 0.0, 0.048))]
for ax_, ln_ in ((-52, 0.180), (-20, 0.200), (12, 0.175), (44, 0.195), (96, 0.150), (150, 0.160), (-140, 0.150), (-98, 0.140)):
    d_ = az_dir(ax_, 0)
    n_ = np.array([d_[1], -d_[0], 0.0]) * 0.018 * (1 if ax_ % 3 else -1)
    _toes.append(sweep([tuple(np.array([0, 0, 0.066]) + d_ * 0.030), tuple(np.array([0, 0, 0.048]) + d_ * 0.080 + n_), tuple(np.array([0, 0, 0.022]) + d_ * (ln_ * 0.76) - n_), tuple(np.array([0, 0, 0.008]) + d_ * ln_)],
                       lambda t: 0.026 - 0.020 * t, seg=6))
for s_ in ("l", "r"):
    part(f"th_{s_}", _th, "limb", group="legs", center=axis_center)
    part(f"sh_{s_}", _sh, "limb", group="legs", center=axis_center)
    part(f"foot_{s_}", merge(*_toes), "bark", group=f"foot_{s_}", center=lambda p: (p[0] * 0.9, p[1] * 0.9, 0.024))

# ---- the two green buds on the husk (death only): a short stalk, a fat shut bud, one small leaf
for k_ in range(2):
    pts_ = [(0, 0, -0.02), (0.006, 0, 0.030), (0.0, 0, 0.062)]
    part(f"stalk{k_}", merge(sweep(pts_, 0.012, seg=6), leaf_geo((0, 0, 0.020), (0.9 * (1 - 2 * k_), -0.2, 0.6), (0, 0, 1), 0.062, 0.034, thick=0.016)[0]), "bud", group="stalk", m=f"BUD{k_}", center=None)
    part(f"bud{k_}", tube([(0.050, 0.012, 0.012), (0.066, 0.030, 0.030), (0.090, 0.034, 0.034), (0.115, 0.022, 0.022), (0.138, 0.003, 0.003)], seg=12), "bud", group="bud", m=f"BUD{k_}",
         center=axis_center)
BUDS = ("stalk0", "bud0", "stalk1", "bud1")
SLIVERS = []
for k_, (a_, e0_, e1_, w_) in enumerate(((52, -62, 58, 0.017), (-46, -50, 70, 0.018), (100, -46, 64, 0.019), (-98, -64, 48, 0.018), (150, -40, 60, 0.020), (-152, -52, 52, 0.020))):
    pts_ = [HEART + (0, 0.035, 0) + az_dir(a_ + 16 * t_, lerp(e0_, e1_, t_)) * (0.150, 0.140, 0.150) for t_ in np.linspace(0, 1, 9)]
    part(f"sliver{k_}", sweep(pts_, lambda t, w=w_: w * max(0.10, math.sin(math.pi * min(1.0, 0.12 + 0.88 * t) ** 0.9)), seg=7), "rib", group="rib_l" if a_ > 0 else "rib_r", center=path_center(pts_), m="B")
    SLIVERS.append(f"sliver{k_}")
SLIVERS = tuple(SLIVERS)


def shards(V, up, down, deep, seed=0.0):
    """The points of one half of the trunk, cut off up above the heart and down below it in long splinters."""
    out = np.array(V, dtype=float)
    for i, (x, y, z) in enumerate(V):
        cy = trunk_r(z)[2]
        a = math.degrees(math.atan2(x, -(y - cy)))
        saw = abs(((a / 34.0 + seed) % 1.0) * 2 - 1)
        saw2 = abs(((a / 41.0 + seed + 0.37) % 1.0) * 2 - 1)
        z1 = min(max(z, HEART[2] - down * (1 - deep * saw2)), HEART[2] + up * (1 - deep * saw))
        if abs(x) < 1e-6 and 1.0 < abs(a) < 179.0:
            fa, ba = trunk_at(0.0, z)[1], trunk_at(180.0, z)[1]
            u = (y - fa) / (ba - fa)
            out[i] = (0.0, lerp(trunk_at(0.0, z1)[1], trunk_at(180.0, z1)[1], u), z1)
        else:
            out[i] = trunk_at(a, z1)
    return out


g.compile_parts()
STANDS = np.concatenate([np.full(len(p["V"]), p["name"] in ("foot_l", "foot_r")) for p in PARTS])

# ----------------------------------------------------------- the glowing cracks --
SAP = [3, False, False]        # how much light is in the cracks (4 blazing, 3 as it stands, 0 out), and whether the wood is dead


def seg_dist(P, line, widths):
    """Distance of points to a polyline, less its half width there: < 0 = inside the crack."""
    best = np.full(len(P), 9.0)
    L = np.array(line, dtype=float)
    for i in range(len(L) - 1):
        d = L[i + 1] - L[i]
        t = np.clip(((P - L[i]) @ d) / max(float(d @ d), 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(P - (L[i] + t[:, None] * d), axis=1) - (widths[i] * (1 - t) + widths[i + 1] * t))
    return best


def crack(pts, w0, w1, surf=trunk_at):
    """Points (azimuth, z) laid on a surface, thickened to follow it; half width from w0 at its start to w1 at its end."""
    fine, n = [], len(pts)
    for i in range(n - 1):
        for t in (0.0, 0.5):
            fine.append(surf(lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)))
    fine.append(surf(*pts[-1]))
    return fine, [lerp(w0, w1, i / (len(fine) - 1)) for i in range(len(fine))]


TRUNK_CRACKS = [crack(*c) for c in (
    ([(16, 0.730), (30, 0.765), (54, 0.768), (76, 0.790)], 0.014, 0.010), ([(-14, 0.735), (-34, 0.758), (-50, 0.790), (-78, 0.775)], 0.014, 0.010),
    ([(12, 0.425), (30, 0.395), (20, 0.350), (34, 0.320)], 0.013, 0.010), ([(-10, 0.422), (-22, 0.388), (-42, 0.365), (-36, 0.320)], 0.013, 0.010),
    ([(38, 0.560), (60, 0.530), (78, 0.565), (104, 0.540)], 0.012, 0.009), ([(-38, 0.575), (-58, 0.600), (-82, 0.570), (-102, 0.590)], 0.012, 0.009),
    ([(176, 0.840), (188, 0.755), (170, 0.672)], 0.012, 0.032), ([(170, 0.672), (188, 0.580), (173, 0.490), (184, 0.405)], 0.034, 0.012),
    ([(186, 0.750), (208, 0.785), (236, 0.735), (262, 0.750)], 0.013, 0.009), ([(172, 0.660), (148, 0.700), (128, 0.668), (104, 0.690)], 0.014, 0.009),
    ([(185, 0.580), (212, 0.540), (236, 0.565)], 0.013, 0.009), ([(175, 0.490), (150, 0.455), (132, 0.480)], 0.012, 0.009))]


def tube_at(r):
    return lambda a, z: np.array([r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), z])


UA_CRACKS = [crack(p, 0.012, 0.007, tube_at(0.046)) for p in ([(6, 0.0), (-24, -0.070), (20, -0.120), (4, -0.170)], [(176, -0.02), (200, -0.080), (166, -0.140)])]
FA_CRACKS = [crack(p, 0.011, 0.006, tube_at(0.046)) for p in ([(4, 0.03), (-24, -0.050), (18, -0.110), (0, -0.160)], [(184, 0.03), (160, -0.060), (194, -0.120)])]
TH_CRACKS = [crack(p, 0.011, 0.007, tube_at(0.060)) for p in ([(0, 0.02), (26, -0.050), (-14, -0.110)], [(180, 0.0), (200, -0.080)])]
SH_CRACKS = [crack(p, 0.009, 0.006, tube_at(0.054)) for p in ([(-10, -0.02), (12, -0.080)],)]


def decals(names, rest, reg, attr):
    """Marks in rest space: they sit still on the wood however it moves."""
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    a = np.degrees(np.arctan2(x, -(y - 0.010)))
    lv, dead, dim = SAP
    to = np.char.startswith(names.astype(str), "torso")
    flat = to & (np.abs(x) < (0.003 if SC == 1 else 0.0002))           # (larger, the wider one shows as a seam down its back)
    inner = to & ~flat & (reg == RI["hollow"])
    skin_ = to & ~flat & ~inner
    if lv >= 1:
        reg[inner & (np.abs(z - HEART[2]) < 0.150)] = RI["hot"]
    wob = 9.0 * np.sin(z * 31.0) + 5.0 * np.sin(z * 67.0 + 1.0)
    reg[skin_ & (np.abs((((a + wob) / 24.0) % 1.0) - 0.5) < 0.085) & (np.sin(z * 23.0 + np.floor((a + wob) / 24.0) * 2.4) > -0.35)] = RI["grain"]
    aa = np.abs(((a + 180) % 360) - 180)
    ragF, ragB = 60 + 15 * np.sin(z * 44.0 + 1.0) + 9 * np.sin(z * 97.0), 138 - 13 * np.sin(z * 39.0 + 2.0) - 9 * np.sin(z * 88.0)
    hide_ = skin_ & (aa > ragF) & (aa < ragB) & (z < 0.80)
    reg[hide_] = np.where(reg[hide_] == RI["grain"], RI["bgrain"], RI["bark"])
    # the hollow in its chest: a torn hole, burning at the heart's edge
    ang = np.arctan2(z - HEART[2], x)
    tear = 1.0 + 0.13 * np.sin(5 * ang + 0.7) + 0.09 * np.sin(9 * ang + 2.0)
    q = np.hypot(x / 0.128, (z - HEART[2] - 0.004) / 0.168) / tear
    hole = skin_ & (y < 0) & (q < 1.0)
    reg[hole] = RI["hollow"]
    if lv >= 1:
        reg[hole & (q < (0.62 if lv >= 3 else 0.50))] = RI["hot"]
    ht = names == "heart"
    reg[ht & (z > 0.030) & (np.abs(x - 0.002) < 0.006 + 0.22 * (z - 0.030))] = RI["hot"]          # the notch
    # raw wood inside the split: rings of the heart's chamber
    an2 = np.arctan2(z - HEART[2], y + 0.060)
    qi = np.hypot((y + 0.050) / 0.095, (z - HEART[2]) / 0.165) / (1.0 + 0.16 * np.sin(5 * an2 + 0.6) + 0.10 * np.sin(11 * an2))
    reg[flat] = RI["split"]
    reg[flat & (qi < 1.0)] = RI["hollow"]
    reg[flat & (qi >= 1.0) & (np.abs(((y + 0.012 * np.sin(z * 24.0)) / 0.050) % 1.0 - 0.5) < 0.12)] = RI["bgrain" if dead else "lgrain"]
    if lv >= 1:
        reg[flat & (qi >= 1.0) & (qi < 1.30)] = RI["sap2" if lv >= 3 else "sap3"]
    bk = (names == "cap_l") | (names == "cap_r")
    reg[bk & (np.abs(((x * 0.6 + z + 0.02 * np.sin(y * 60)) / 0.044) % 1.0 - 0.5) < 0.13)] = RI["bgrain"]
    # bark left on the back of the forearms
    fa = (names == "fa_l") | (names == "fa_r")
    ab = np.degrees(np.arctan2(x, -y))
    reg[fa & (np.abs(ab) > 100 + 22 * np.sin(z * 40)) & (z > -0.235)] = RI["bark"]
    ua = (names == "ua_l") | (names == "ua_r")
    out_ = np.where(names == "ua_l", 1.0, -1.0) * x
    reg[ua & (out_ > 0.004 + 0.018 * np.sin(z * 58.0)) & (z > -0.235)] = RI["bark"]
    sh_ = (names == "sh_l") | (names == "sh_r")
    reg[sh_ & (z < -0.040 + 0.075 * (np.abs(((ab / 60.0) % 1.0) * 2 - 1) - 0.5))] = RI["bark"]
    th_ = (names == "th_l") | (names == "th_r")
    reg[th_ & (np.where(names == "th_l", 1.0, -1.0) * x > 0.020 + 0.022 * np.sin(z * 52.0 + 1.0))] = RI["bark"]
    ml = np.isin(names, ("ua_l", "ua_r", "th_l", "th_r"))
    reg[(ml | (fa & (reg == RI["limb"]))) & (np.abs((((ab + 14 * np.sin(z * 30)) / 51.0) % 1.0) - 0.5) < 0.07)] = RI["lgrain"]
    # a crooked mouth
    hd = names == "head"
    reg[hd & (y < -0.19) & (np.abs(x) < 0.056) & (np.abs(z - 0.780 - DH - 0.007 * np.sign(np.sin(x * 190.0))) < 0.0085)] = RI["hollow"]
    # the sap
    near, far = (("sap3", "sap3"), ("sap3", "hollow"), ("sap2", "sap3"), ("sap1", "sap2"), ("sap0", "sap1"))[lv]
    for mask, lines, col in ((skin_ & ~hole, TRUNK_CRACKS, near), ((names == "ua_l") | (names == "ua_r"), UA_CRACKS, far), (fa, FA_CRACKS, far),
                             ((names == "th_l") | (names == "th_r"), TH_CRACKS, far), ((names == "sh_l") | (names == "sh_r"), SH_CRACKS, far)):
        ix = np.nonzero(mask)[0]
        if len(ix):
            P = rest[ix]
            for ln, wd in lines:
                hit = seg_dist(P, ln, wd) < 0
                reg[ix[hit]] = RI[col if lv > 0 else "hollow"]
    if lv >= 3:
        ix = np.nonzero(skin_ & (y > 0.0))[0]
        for ln, wd in TRUNK_CRACKS[6:8]:
            reg[ix[seg_dist(rest[ix], ln, [w * 0.42 for w in wd]) < 0]] = RI["sap0"]
    lf = reg == RI["leaf"]
    mid = (attr[:, 0] < 0.16) & (attr[:, 1] > 0.10) & (attr[:, 1] < 0.72)
    reg[lf & mid] = RI["vein"]
    reg[(reg == RI["rust"]) & mid] = RI["rvein"]
    if dead:
        for f_, t_ in (("wood", "bark"), ("grain", "bgrain"), ("limb", "bark"), ("lgrain", "bgrain"), ("rib", "bark"), ("thorn", "bark"), ("face", "bark"), ("browr", "bark"), ("split", "dsplit"), ("leaf", "dry"), ("vein", "dry"), ("rust", "dry"), ("rvein", "dry"),
                       ("hot", "hollow")):
            reg[reg == RI[f_]] = RI[t_]
    if dim:
        reg[reg == RI["heart"]] = RI["ember"]
    return reg


g.DECALS[0] = decals

# -------------------------------------------------------------------- poses ---
FEET0 = ((0.128, -0.036, 0.0, 20.0), (-0.132, 0.024, 0.0, -24.0))                 # x, y, z, toe-out
RH0, LH0 = np.array([-0.345, -0.235, 0.440]), np.array([0.365, -0.110, 0.330])   # the wrists: the right claw half raised
HEAD_YAW = {0: 0.0, 45: -10.0, 90: -16.0, 135: 0.0, 180: 0.0, 225: 0.0, 270: 16.0, 315: 10.0}
W_BOB = [-1, -1, 0, 0, -1, -1, 0, 0]
BREATH, LATE = [0, 0, 1, 1, 1, 1, 0, 0], [0, 0, 0, 1, 1, 1, 1, 0]
if SC != 1:      # larger: two pixels, one at a time
    W_BOB = [-2, -2, -1, 0, -2, -2, -1, 0]
    BREATH, LATE = [0, 1, 2, 2, 2, 1, 0, 0], [0, 0, 1, 2, 2, 2, 1, 0]


def base_pose(deg):
    return dict(b=(0.0, 0.010, 0.0), p=(0.0, 0.0, 0.0), t=(0.0, 9.0, 0.0), t_up=0.0, h=(0.0, -13.0, 3.0), h_up=0.0, rh=RH0.copy(), lh=LH0.copy(),
                rd=(-0.25, -0.75, -0.45), ld=(0.16, -0.35, -1.0), pole=(0.75, 0.60, 0.15), feet=FEET0, crown=(0.0, 0.0), crown_s=1.0, heart=1.0, halo2=False, glow=0.85, sap=3, dead=False,
                open=0.0, fall=0.0, ground=0, eyes=2, rays=0, buds=0.0)


def foot_cycle(p, x, y, toe, amp, lift):
    p = p % 1.0
    if p <= 0.60:
        return (x, y - amp + 2 * amp * p / 0.60, 0.0, toe)
    t = (p - 0.60) / 0.40
    return (x, y + amp - 2 * amp * ease(t), lift * math.sin(math.pi * t), toe)


#            0     1                      2                      3                      4                      5                      6              7
ATT = dict(
    bz=    (0,    -1,                     1,                    -2,                    -2,                    -1,                     0,             0),
    t=     (None, (0, 3, 0),             (0, -9, 0),            (0, 23, 0),            (0, 24, 0),            (0, 19, 0),            (0, 13, 0),    None),
    h=     (None, (0, -14, 2),           (0, -14, 0),           (0, -24, 0),           (0, -23, 0),           (0, -19, 1),           (0, -15, 2),    None),
    rh=    (None, (-.385, -.175, .640),  (-.310, -.100, 1.000), (-.165, -.465, .330),  (-.165, -.460, .310),  (-.225, -.400, .315),  (-.300, -.300, .350), None),
    lh=    (None, (.385, -.150, .610),   (.310, -.090, 1.010),  (.165, -.460, .325),   (.165, -.455, .305),   (.230, -.370, .290),   (.310, -.230, .290), None),
    d=     (None, (0.10, -0.45, 0.80),   (0.12, -0.35, 1.0),    (-0.10, -0.55, -0.9),  (-0.10, -0.45, -1.0),  (-0.05, -0.45, -1.0),  (0.05, -0.40, -1.0), None),
    pole=  (None, (0.9, 0.35, -0.2),     (1.0, 0.25, 0.0),      (0.9, 0.45, 0.35),     (0.9, 0.45, 0.35),     (0.85, 0.5, 0.3),      (0.8, 0.55, 0.2), None),
    crown= (None, (0.0, -0.020),         (0.0, -0.050),         (0.0, 0.080),          (0.0, 0.055),          (0.0, 0.020),          (0.0, 0.0),    None),
    heart= (1.0,   0.94,                  0.86,                  1.34,                  1.24,                  1.12,                  1.0,           1.0),
    sap=   (3,     3,                     3,                     4,                     4,                     3,                     3,             3),
    glow=  (0.85,  0.80,                  0.75,                  1.60,                  1.35,                  1.05,                  0.90,          0.85),
)


def mir(v, s_):
    return (v[0] * (1 if s_ == "l" else -1), v[1], v[2])


def channels(anim, f, deg):
    C = base_pose(deg)
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        up, late = BREATH[f], LATE[f]
        big = f in (3, 4)
        C.update(t_up=up, h_up=late - up, rh=RH0 + (0, 0, px_up(late)), lh=LH0 + (0, 0, px_up(late)), crown=(0.010 * math.sin(ph - 1.2), 0.0), heart=1.20 if big else 1.0, halo2=False, glow=1.0 if big else 0.85)
    elif anim == "walk":
        bob, late = W_BOB[f], W_BOB[(f - 1) % FRAMES]
        C.update(b=(0.024 * math.cos(ph - 0.6), 0.004, px_up(bob)), p=(5.0 * c, 0.0, 3.0 * math.cos(ph - 0.6)), t=(-6.0 * c, 12.0, -2.5 * math.cos(ph - 0.6)), h=(3.0 * c, -15.0, 2.0), h_up=late - bob,
                 rh=RH0 + (0.0, 0.085 * c, px_up(late) - 0.030), lh=LH0 + (0.0, -0.095 * c, px_up(late) + 0.012),
                 feet=(foot_cycle(f / FRAMES, 0.118, 0.0, 16.0, 0.095, 0.055), foot_cycle(f / FRAMES + 0.5, -0.118, 0.0, -18.0, 0.095, 0.055)),
                 crown=(-0.014 * math.sin(ph - 0.8), 0.012 * math.cos(2 * ph - 1.0)))
    elif anim == "attack":
        if f not in (0, 7):
            A = {k: v[f] for k, v in ATT.items()}
            if SC != 1 and f in (3, 4, 5):      # larger, the claws would leave the cell at the bottom: two or three pixels higher
                A.update({k: tuple(np.array(A[k]) + (0, 0, {3: 0.032, 4: 0.044, 5: 0.020}[f])) for k in ("rh", "lh")})
            C.update(b=(0.0, 0.010, px_up(spx(A["bz"]))), t=A["t"], h=A["h"], rh=np.array(A["rh"]), lh=np.array(A["lh"]), rd=mir(A["d"], "r"), ld=A["d"], pole=A["pole"], crown=A["crown"], heart=A["heart"],
                     sap=A["sap"], glow=A["glow"], halo2=f in (3, 4), rays=f if f in (3, 4) else 0)
    elif anim == "death":
        if f == 7:
            return channels("death", 6, deg)
        if f > 0:
            k = f - 1
            C.update(fall=(0.0, 0.0, 0.22, 0.66, 1.0, 1.0)[k], open=(0.0, 0.010, 0.050, 0.080, 0.090, 0.090)[k], sink=(0.0, 0.10, 0.30, 0.75, 1.0, 1.0)[k], drop=(0.0, 0.0, 0.42, 0.80, 1.0, 1.0)[k], hfall=(0.0, 0.02, 0.15, 0, 0, 0)[k],
                     b=(0.0, (0.030, 0.015, 0.010, 0.0, 0.0, 0.0)[k], px_up(spx((1, -3, -4, 0, 0, 0)[k]))), t=((0, -8, 4), (0, 14, 3), (0, 10, 0), (0, 4, 0), (0, 0, 0), (0, 0, 0))[k],
                     h=((0, -14, 6), (0, 12, 10), (0, 18, 14), (0, 10, 24), (0, 6, 34), (0, 6, 36))[k], heart=(1.12, 0.90, 0.72, 0.0, 0.0, 0.0)[k], glow=(0.90, 0.45, 0.20, 0, 0, 0)[k], sap=(3, 2, 1, 0, 0, 0)[k],
                     dead=k >= 3, eyes=(2, 1, 0, 0, 0, 0)[k], crown=((0.0, -0.05), (0.0, 0.03), (0.0, 0.05), (0.0, 0.02), (0, 0), (0, 0))[k], crown_s=(1.0, 0.98, 0.94, 0.86, 0.80, 0.80)[k],
                     rh=np.array(((-0.400, -0.080, 0.520), (-0.330, -0.200, 0.300), (-0.360, -0.180, 0.300), RH0, RH0, RH0)[k]), lh=np.array(((0.410, -0.060, 0.500), (0.330, -0.180, 0.270), (0.370, -0.140, 0.280), LH0, LH0, LH0)[k]),
                     buds=(0, 0, 0, 0, 0.62, 1.0)[k])
    return C


def pose(anim, f, deg):
    return build(channels(anim, f, deg), deg)


# which way each half of the trunk falls, on the picture (its left half, its right half): across it, never straight at the camera
def fall_dirs(deg):
    a = math.radians(deg)
    L = np.array([math.cos(a), math.sin(a) * 0.24, 0.0])
    if abs(L[0]) < 0.3:
        L = np.array([-0.92, 0.38, 0.0]) if deg == 90 else np.array([0.92, 0.38, 0.0])
        L[1] = 0.30
    L = unitv(L)
    return L, -L * (1, 1, 1)


def tip(d, ang, piv):
    """Rotation that tips +Z towards the horizontal direction d by ang, about piv."""
    k = np.cross([0.0, 0.0, 1.0], d)
    Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return T(piv) @ R4(np.eye(3) + math.sin(ang) * Kx + (1 - math.cos(ang)) * (Kx @ Kx)) @ T(-np.asarray(piv))


def build(C, deg):
    ROOT = R4(rot("z", deg))
    Ri = ROOT[:3, :3].T
    M = {}
    sink = C.get("sink", 0.0)
    Pm = T(np.array(C["b"]) + (0, 0, -0.150 * sink)) @ T((0, 0, Z_HIP)) @ R4(ypr(*C["p"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(*C["t"])) @ T((0, 0, -Z_WAIST))
    fall, Bs = C["fall"], {}
    dirs = fall_dirs(deg)
    for s_, sg, dw in (("l", 1.0, dirs[0]), ("r", -1.0, dirs[1])):
        Bh = B @ T((sg * C["open"], 0, 0))
        if fall:
            d = Ri @ dw
            piv = xform(Pm, (0.0, 0.0, 0.330)) + d * 0.02
            roll = np.eye(4)
            if s_ == "l":                # this one rolls over as it lands, bark up: one hollow is seen, not two like a skull's
                c0 = xform(Bh, (0.10, 0.010, 0.600))
                roll = T(c0) @ R4(rot("z", 118.0 * ease(max(0.0, (fall - 0.15) / 0.85)))) @ T(-c0)
            Bh = T(d * -0.020 * fall) @ tip(d, math.radians(97.0 if s_ == "l" else 101.0) * fall, piv) @ roll @ Bh
        Bs[s_] = Bh
        M[f"B_{s_}"] = Bh
    hy, hp, hr = C["h"]
    H = B @ T(NECK + (0, 0, px_up(C["h_up"]))) @ R4(ypr(hy + HEAD_YAW[deg] * (1 - fall), hp - C["t"][1] * 0.6, hr)) @ T(-NECK)
    dr = C.get("drop", 0.0)
    if dr:                           # the head comes off the broken neck and lies before the stump
        tgt = Ri @ np.array([-0.030, -0.235, 0.0]) + (0, 0, 0.105)
        now = xform(H, HC)
        want = lerp(now, tgt, ease(dr)) + (0, 0, 0.10 * math.sin(math.pi * dr) * (1 - dr))
        H = T(want - now) @ H
    M.update(P=Pm, B=B, H=H)
    M["CROWN"] = H @ T(CROWN) @ R4(rot("y", math.degrees(-C["crown"][0] / 0.2)) @ rot("x", math.degrees(C["crown"][1] / 0.2)) * C["crown_s"]) @ T(-CROWN)
    # ---- the heart: hangs in the hollow, between the halves
    hs = max(C["heart"] * HEART_S, 1e-3)
    hc = xform(B, HEART) - (0, 0, C.get("hfall", 0.0))
    M["HEART"] = T(hc) @ R4(B[:3, :3] * hs)
    # ---- arms
    for s_, sg, tgt, dd in (("r", -1.0, C["rh"], C["rd"]), ("l", 1.0, C["lh"], C["ld"])):
        S = xform(Bs[s_], SHO * (sg, 1, 1))
        tgt, dd = np.array(tgt, dtype=float), unitv(dd)
        pole = np.array(C["pole"]) * (sg, 1, 1)
        if fall:
            d = Ri @ (dirs[0] if s_ == "l" else dirs[1])
            cam = Ri @ np.array([0.0, -1.0, 0.0])
            S = S * (1, 1, 0) + (0, 0, lerp(S[2], max(S[2], 0.085), ease(fall)))
            lie = S * (1, 1, 0) - d * 0.290 + cam * 0.170 + (0, 0, 0.060)            # it folds in before the log, the claws towards the stump
            tgt = lerp(tgt, lie, ease(fall))
            dd = unitv(lerp(dd, unitv(-d * 0.9 + cam * 0.25 + (0, 0, -0.12)), ease(fall)))
            pole = lerp(pole, cam * 0.8 + d * 0.2 + (0, 0, 0.55), ease(fall))
        El, Wr = ik2(S, tgt, UA, FA, pole)
        M[f"ua_{s_}"], M[f"fa_{s_}"] = limb_m(S, El), limb_m(El, Wr)
        fd = unitv(Wr - El)
        M[f"hand_{s_}"] = T(Wr) @ R4(aim((0, 0, -1), (0, -1, 0), unitv(fd * 0.7 + dd), lerp((-0.15, -1.0, -0.3) if s_ == "l" else (0.40, -0.75, -0.45), (0, 0, -1.0), ease(fall))))
    # ---- legs
    gz = px_up(C["ground"])
    for s_, sg, ft in (("l", 1.0, C["feet"][0]), ("r", -1.0, C["feet"][1])):
        Fm = T((ft[0], ft[1], ft[2] + gz)) @ R4(rot("z", ft[3]))
        hip = xform(Pm, HIP * (sg, 1, 1))
        Kn, An = ik2(hip, xform(Fm, ANKLE), TH, SH, (sg * (0.35 + 1.2 * sink), -1.0, 0.15))
        M[f"th_{s_}"], M[f"sh_{s_}"], M[f"foot_{s_}"] = limb_m(hip, Kn), limb_m(Kn, An), Fm
    for k in range(2):
        q = xform(Pm, (0, 0, 0.415)) + Ri @ (np.array([(-0.080, 0.078)[k], -0.050, (0.020, 0.035)[k]]) + VIEW * 0.30)
        M[f"BUD{k}"] = T(q) @ R4(rot("y", (-14, 16)[k]) * max(C["buds"] * (1.45, 1.20)[k], 1e-3))
    grow = C.get("grow", {})
    W = np.zeros((g.NV_ALL, 3))
    for p in PARTS:
        V = p["V"]
        if "shards" in C and p["name"].startswith("torso_"):
            V = shards(V, *C["shards"])
        for pre, (pv, sc) in grow.items():
            if p["name"].startswith(pre):
                V = np.asarray(pv) + (V - np.asarray(pv)) * np.asarray(sc)
        W[p["off"]:p["off"] + len(V)] = xform(ROOT @ M[p["m"]], V)
    if fall:                          # what lies, lies on the ground; and the whole heap inside the picture
        for s_ in ("l", "r"):
            ids = [p for p in PARTS if p["m"] == f"B_{s_}"]
            lo = min(float(W[p["off"]:p["off"] + len(p["V"])][:, 2].min()) for p in ids)
            up = max(0.0, 0.004 - lo) if fall < 1 else 0.004 - lo
            for p in ids:
                W[p["off"]:p["off"] + len(p["V"]), 2] += up
        W[:, 2] = np.maximum(W[:, 2], 0.004 * (1 + W[:, 2] * 0))
    sh = np.zeros(3)
    if sink:
        hide_n = set(BUDS if C["buds"] <= 0 else ())
        vis = np.concatenate([np.full(len(p["V"]), p["name"] not in hide_n) for p in PARTS])
        lo = float(((g.BOT_ROW + 0.4 - g.AY) / g.S_PX + W[vis] @ UPV).min())
        sh[1] = max(0.0, -lo / math.sin(g.ELEV))
        t = ease(fall)
        sh[0] = -0.5 * float(W[vis, 0].min() + W[vis, 0].max()) * t
        W += sh
    SAP[:] = (C["sap"], C["dead"], C.get("sink", 0.0) > 0)
    HB = ROOT @ H
    hide = tuple(C.get("hide", ()))
    if not C.get("slivers"):
        hide += SLIVERS
    if C["buds"] <= 0:
        hide += BUDS
    if C["heart"] <= 0:
        hide += ("heart",)
    hw = xform(ROOT, hc) + sh
    fwd = ROOT[:3, :3] @ B[:3, :3] @ np.array([0, -1.0, 0])
    return dict(W=W, C=C, deg=deg, stand=STANDS, hide=hide, eyes=[xform(HB, EYE_R) + sh, xform(HB, EYE_L) + sh], face=float((HB[:3, :3] @ np.array([0, -1.0, 0])) @ VIEW),
                heart=hw, lights=[(hw + fwd * 0.060, C["glow"], 0.135)] if C["glow"] > 0 else [], halo=(C_AMB, C_DEEP if C["halo2"] else None, C_AMB), halo_w=1 if SC == 1 else 2)


# ------------------------------------------------------------------ eyes, light --
# the eyes are decided once per view (from the still): the pixels of its right eye, of its left eye, about the eye's own pixel
EYES = {0: (((-1, 0), (0, 0)), ((0, 0), (1, 0))), 45: (((-1, 0), (0, 0)), ((0, 0),)), 90: (((-1, 0), (0, 0)), None), 270: (None, ((0, 0), (1, 0))), 315: (((0, 0),), ((0, 0), (1, 0)))}
if SC != 1:      # the same eyes with half again as many pixels to them: three wide, the lid falling towards the nose
    EYES = {0: (((-2, -1), (-1, -1), (-2, 0), (-1, 0), (0, 0)), ((1, -1), (2, -1), (0, 0), (1, 0), (2, 0))), 45: (((-2, 0), (-1, 0), (0, 0), (-1, 1), (0, 1)), ((0, 0), (1, 0), (0, 1))),
            90: (((-1, 0), (0, 0), (1, 0), (0, 1), (1, 1)), None), 270: (None, ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1))), 315: (((-1, 0), (0, 0), (0, 1)), ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1)))}
HEADG = tuple(g.GROUPS.index(n) for n in ("head", "brow", "leafA", "leafB", "leafC"))


def stamps(img, solid, reg, B, P):
    spec = EYES.get(P["deg"])
    if spec is None or P["face"] < -0.35:
        return
    lv = P["C"]["eyes"]
    if lv <= 0:
        return
    pts = [g.project(e) for e in P["eyes"]]
    iy = int(math.floor(0.5 * (pts[0][1] + pts[1][1])))
    for k, px_ in enumerate(spec):
        for dx, dy in px_ or ():
            x, y = int(math.floor(pts[k][0])) + dx, iy + dy
            if solid[y, x] and B["grp"][y, x] in HEADG:
                img[y, x] = C_WHITE if lv >= 2 else C_AMB


RAYS = [(0, -1), (0.72, -0.72), (1, 0), (0.72, 0.72), (0, 1), (-0.72, 0.72), (-1, 0), (-0.72, -0.72)]


def fx(img, solid, ringm, B, P):
    k = P["C"]["rays"]
    if not k:
        return
    hx, hy = g.project(P["heart"])
    cx, cy = math.floor(hx) + 0.5, math.floor(hy) + 0.5
    hg = g.GROUPS.index("heart")
    if (solid & (B["grp"] == hg) & (B["reg"] == RI["heart"])).sum() < 12 * SC * SC:
        return
    dh = float(np.median(B["dep"][solid & (B["grp"] == hg)]))
    for i, (ux, uy) in enumerate(RAYS):          # the flare: short rays over the chest, behind whatever stands in front of it
        for r in range(spx(6), spx((13 if i % 2 == 0 else 10) - (0 if k == 3 else 3))):
            x, y = int(math.floor(cx + ux * r)), int(math.floor(cy + uy * r))
            if solid[y, x] and B["dep"][y, x] < dh - 0.045:
                break
            wide = 1 if SC != 1 and i % 2 == 0 and r < spx(9) else 0          # larger: a long ray is thick at its root
            for q in range(-wide, wide + 1):
                x_, y_ = (x, y + q) if uy == 0 else (x + q, y)
                if solid[y_, x_] and B["grp"][y_, x_] == hg:
                    continue
                img[y_, x_] = C_PALE if r < spx(9) else C_GOLD


# ---------------------------------------------------------------- the entrance ---
ALL = tuple(p["name"] for p in PARTS)


def only(*pre):
    return tuple(n for n in ALL if not n.startswith(pre))


def enter_pose(f):
    if f == 17:
        return None                      # the still itself
    C = base_pose(0)
    C.update(eyes=0, halo2=True, glow=0.9)
    legs = ("th_", "sh_", "foot_")
    trunk = ("heart", "rib_", "torso_")
    if f <= 2:                           # the heart alone, beating: small, big, middle
        C.update(heart=(0.86, 1.32, 1.08)[f], hide=only("heart"))
    elif f == 3:                         # slivers of wood curve round it
        C.update(heart=1.08, slivers=True, hide=only("heart", "sliver"))
    elif f == 4:                         # a trunk grows from it, up and down, in shards
        C.update(heart=1.0, open=0.026, slivers=True, shards=(0.150, 0.110, 0.62, 0.2), hide=only("heart", "torso_", "sliver"), grow={"torso_": (HEART + (0, 0.13, 0), (0.80, 0.80, 1.0)), "sliver": (HEART, (1.12, 1.12, 1.15))})
    elif f == 5:
        C.update(heart=1.08, open=0.030, shards=(0.235, 0.215, 0.50, 0.2), hide=only(*trunk, "pelvis", "th_"), grow={"torso_": (HEART + (0, 0.13, 0), (0.92, 0.92, 1.0)), "pelvis": ((0, 0, 0.40), (0.8, 0.8, 0.8)), "th_": ((0, 0, 0.0), (0.7, 0.7, 0.75))})
    elif f == 6:                         # the roots reach the ground
        C.update(heart=1.0, open=0.032, shards=(0.300, 0.300, 0.34, 0.2), hide=only(*trunk, "pelvis", *legs), grow={"foot_": ((0, 0, 0), (0.90, 0.90, 1.0))}, b=(0, 0.010, px_up(spx(1))))
    elif f == 7:                         # arms branch out
        C.update(heart=1.08, open=0.030, shards=(0.345, 0.300, 0.20, 0.2), hide=only(*trunk, "pelvis", *legs, "cap_", "thorn_s", "ua_", "fa_", "hand_"), grow={"fa_": ((0, 0, 0), (0.80, 0.80, 1.0)), "hand_": ((0, 0, 0), (0.45,) * 3), "ua_": ((0, 0, 0), (0.85, 0.85, 1.0))},
                 rh=np.array([-0.520, -0.120, 0.860]), lh=np.array([0.530, -0.090, 0.830]), rd=(-0.6, -0.1, 0.8), ld=(0.6, -0.1, 0.8), pole=(0.6, 0.2, -0.8))
    elif f == 8:                         # the head
        C.update(heart=1.0, open=0.034, hide=only(*trunk, "pelvis", *legs, "cap_", "thorn_s", "ua_", "fa_", "hand_", "head", "brow", "nose", "sockets"), h=(0, 4.0, 3.0), rd=(-0.5, -0.4, -0.4), ld=(0.5, -0.4, -0.4),
                 grow={"hand_": ((0, 0, 0), (0.72,) * 3), "head": (NECK, (0.86,) * 3), "brow": (NECK, (0.86,) * 3), "nose": (NECK, (0.86,) * 3), "sockets": (NECK, (0.86,) * 3)}, rh=np.array([-0.480, -0.150, 0.680]), lh=np.array([0.490, -0.110, 0.640]))
    elif f == 9:                         # the crown bursts out of it
        C.update(heart=1.10, open=0.022, crown_s=1.38, crown=(0, -0.03), t=(0, 3.0, 0), rh=np.array([-0.430, -0.140, 0.560]), lh=np.array([0.440, -0.100, 0.520]))
    elif f == 10:                        # the wood closes
        C.update(heart=0.94, crown_s=1.06, t=(0, 11.0, 0), rh=np.array([-0.350, -0.210, 0.400]), lh=np.array([0.360, -0.120, 0.310]), b=(0, 0.010, px_up(spx(-1))))
    elif f == 11:                        # the eyes kindle
        C.update(heart=1.0, eyes=2)
    elif f <= 14:                        # arms thrown up, everything blazing (13, 14 loop)
        k = f - 12
        C.update(heart=(1.36, 1.22, 1.36)[k], sap=4, glow=1.5, eyes=2, rays=(3, 4, 3)[k], t=(0, -9.0, 0), h=(0, -14.0, 0), crown=(0.0, (-0.050, -0.030, -0.042)[k]), b=(0, 0.010, px_up(spx(1))),
                 rh=np.array([-0.350, -0.090, (1.000, 0.985, 1.000)[k]]), lh=np.array([0.350, -0.080, (1.010, 0.995, 1.010)[k]]), rd=(-0.25, -0.30, 1.0), ld=(0.25, -0.30, 1.0), pole=(1.0, 0.25, 0.0))
    elif f == 15:
        C.update(heart=1.12, eyes=2, glow=1.1, t=(0, 2.0, 0), h=(0, -12.0, 1.0), rh=np.array([-0.440, -0.200, 0.690]), lh=np.array([0.450, -0.150, 0.660]), rd=(-0.5, -0.6, 0.35), ld=(0.5, -0.5, 0.35), pole=(0.9, 0.4, -0.1))
    else:
        C.update(heart=1.0, eyes=2, glow=0.95, t=(0, 10.0, 0), rh=np.array([-0.380, -0.235, 0.480]), lh=np.array([0.400, -0.130, 0.390]))
    return build(C, 0)


if __name__ == "__main__":
    g.render(UNIT, OUT, pose, stamps, fx, ["idle", "walk", "attack", "death"], enter=(18, enter_pose, (3, 4, 5, 6, 7, 8, 9)), enter_name="wildheart_s_heart.png")
