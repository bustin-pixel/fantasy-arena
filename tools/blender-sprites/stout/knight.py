"""Stout grimdark knight -- the game's hand-drawn 2D knight anatomy (big round
helm with a T visor and a crest plume, broad barrel torso with NO legs that
floats over its ground shadow, round pauldrons, heater shield in front on one
side, sword point-up on the other, short cape) wearing the look of the `grim`
pixel knight (prior/grim-final-knight.py): blackened, soot-patched plate with
bright worn edges, tarnished brass, chipped navy shield with an aged gold
cross, ragged near-black cloak with a dull gold hem band, a hard cold key
light from the upper left, deep shadows, then hard pixels in one shared
palette of at most 32 colours with a dark outline and inner overlap lines.

Run (no window opens; writes ./out next to this file; under a minute, EEVEE):

  blender -b --factory-startup -P tools/blender-sprites/stout/knight.py

Output contract (matches public/sprites/pixel): cell 80 x 80 RGBA, alpha 0 or
255, ground-contact anchor (40, 72), body 42 px from the ground line to the
helm top (the brief said 46, but the game's own knight is 46 px WITH its plume
and about 40 to the helm top; at 46 this broad figure out-bulked every other
unit -- pass --body-px 46 for the literal figure), directions s se e ne n rendered and sw w nw mirrored,
knight_<dir>.png stills and knight_<dir>_{idle,walk,attack}.png strips of 8.
Also sheet.png, compare.png, preview.gif and alt/knight_<dir>_noplume.png.

Options (after `--`):
  --quick            stills only (idle frame 0 of each direction) + sheet
  --dirs s,e,n       render only these directions
  --anims walk       render only these animations
  --engine cycles    eevee (default) or cycles
  --post-only        no rendering: redo the 2D stage from out/_cache.npz
  --probe            no rendering: cell margins of every frame from mesh bounds
  --palette auto     rebuild the palette from this run instead of PALETTE
  --body-px 42       ground line to helm top, in sprite pixels
  --no-shadow        leave the ground shadow out of the cells
  --no-gif           skip preview.gif (it needs `node`)
  --views            also write frame-by-frame review sheets to out/_views

Model axes: X = side, -Y = front, Z = up. As in the drawing the SHIELD is on
-X (screen-left when the knight faces the camera) and the SWORD on +X.
"""

import math
import os
import subprocess
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

T0 = time.time()

# ---------------------------------------------------------------- arguments --
ARGV = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def arg(name, default=None):
    return ARGV[ARGV.index(name) + 1] if name in ARGV else default


HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(arg("--out", os.path.join(HERE, "out")))
QUICK = "--quick" in ARGV
POST_ONLY = "--post-only" in ARGV
PROBE = "--probe" in ARGV
VIEWS_ON = "--views" in ARGV
ENGINE = arg("--engine", "eevee").lower()
SS = int(arg("--ss", 8))  # render at SS x the cell, box-filter down
SAMPLES = int(arg("--samples", 24 if ENGINE == "cycles" else 32))
GAME_KNIGHT = os.path.abspath(arg("--game", os.path.join(
    HERE, "..", "..", "..", "public", "sprites", "pixel", "knight_se.png")))
os.makedirs(OUT, exist_ok=True)
CACHE = os.path.join(OUT, "_cache.npz")

# ------------------------------------------------------- the sprite contract --
CELL = 80
FRAMES = 8
ANCHOR = (40.0, 72.5)  # ground contact: the cell's midline, the middle of pixel row 72
GROUND_ROW = 72
BODY_PX = float(arg("--body-px", 42))  # rows from the ground row up to the helm's outline
ELEV = math.radians(float(arg("--elev", 30)))
ALL_DIRS = [("s", 0), ("se", 45), ("e", 90), ("ne", 135), ("n", 180)]
DIRS = list(ALL_DIRS)
MIRROR = {"sw": "se", "w": "e", "nw": "ne"}
ANIMS = ["idle", "walk", "attack"]
if arg("--dirs"):
    DIRS = [d for d in DIRS if d[0] in arg("--dirs").split(",")]
if arg("--anims"):
    ANIMS = [a for a in ANIMS if a in arg("--anims").split(",")]
PARTIAL = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
BG_DARK = "3a3a40"
BG_SAND = "b39a6e"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def unit(h):
    return np.array(hex_rgb(h), dtype=np.float32) / 255.0


# ------------------------------------------------------------------- scene ---
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
coll = scene.collection

VIEW = Vector((0.0, -math.cos(ELEV), math.sin(ELEV)))  # towards the camera
CAM_UP = Vector((0.0, math.sin(ELEV), math.cos(ELEV)))
# The camera never moves and the knight turns under it, so the lights stay
# glued to the screen: the key is upper left in every direction.
KEY = Vector((-0.52, -0.58, 0.62)).normalized()  # towards the key light
RIM = Vector((0.80, 0.32, 0.45)).normalized()  # towards the warm rim light
S_PX = 44.0  # screen px per model unit; fitted to BODY_PX once the helm exists


def project(p):
    """Model/world point -> (x, y) in the cell (continuous pixel coordinates)."""
    p = Vector(p)
    return ANCHOR[0] + S_PX * p.x, ANCHOR[1] - S_PX * p.dot(CAM_UP)


# ------------------------------------------------------------- node builder --
class NB:
    """Write shader maths as expressions instead of node soup."""

    def __init__(self, tree):
        self.nt = tree
        self.nt.nodes.clear()

    def new(self, kind):
        return self.nt.nodes.new(kind)

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (v[0], v[1], v[2], 1.0)
        else:
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if c is not None:
            self.put(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b):
        return self.m("ADD", a, b)

    def sub(self, a, b):
        return self.m("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.m("MULTIPLY", a, b)

    def mx(self, a, b):
        return self.m("MAXIMUM", a, b)

    def mn(self, a, b):
        return self.m("MINIMUM", a, b)

    def sat(self, a):
        return self.m("ADD", a, 0.0, clamp=True)

    def inv(self, a):
        return self.m("SUBTRACT", 1.0, a, clamp=True)

    def absf(self, a):
        return self.m("ABSOLUTE", a)

    def smooth(self, x, e0, e1):
        """smoothstep(e0, e1, x), e0 < e1."""
        n = self.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        self.put(n.inputs[0], x)
        n.inputs[1].default_value = e0
        n.inputs[2].default_value = e1
        return n.outputs[0]

    def band(self, x, lo, hi, soft=0.003):
        return self.mul(self.smooth(x, lo - soft, lo + soft), self.inv(self.smooth(x, hi - soft, hi + soft)))

    def lerp(self, fac, a, b):
        if not any(isinstance(v, bpy.types.NodeSocket) for v in (a, b)):
            if a == b:
                return a
        n = self.new("ShaderNodeMix")
        n.data_type = "FLOAT"
        n.clamp_factor = True
        self.put(n.inputs[0], fac)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return n.outputs[0]

    def mixc(self, fac, a, b, blend="MIX"):
        n = self.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        n.clamp_factor = True
        self.put(n.inputs[0], fac)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def vop(self, op, a, b=None):
        n = self.new("ShaderNodeVectorMath")
        n.operation = op
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        return n.outputs["Value"] if op == "DOT_PRODUCT" else n.outputs[0]

    def sep(self, v):
        s = self.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(v, s.inputs[0])
        return s.outputs[0], s.outputs[1], s.outputs[2]

    def vec(self, x, y, z):
        c = self.new("ShaderNodeCombineXYZ")
        self.put(c.inputs[0], x)
        self.put(c.inputs[1], y)
        self.put(c.inputs[2], z)
        return c.outputs[0]

    def noise(self, v, scale, detail=2.0, rough=0.55, offset=None, stretch=None):
        if stretch is not None:
            v = self.vop("MULTIPLY", v, tuple(stretch))
        if offset is not None:
            v = self.vop("ADD", v, tuple(offset))
        n = self.new("ShaderNodeTexNoise")
        self.nt.links.new(v, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs[0]


def mat_new(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m, NB(m.node_tree)


# ---------------------------------------------------------------- geometry ---
def _pw(v, n):
    return math.copysign(abs(v) ** n, v)


def hash1(i):
    v = math.sin(i * 12.9898 + 4.1414) * 43758.5453
    return v - math.floor(v)


def ring(z, rx, ry, cx=0.0, cy=0.0, n=2.0, seg=24):
    """Superellipse in the XY plane (n = 2 ellipse, larger = boxier)."""
    e = 2.0 / n
    out = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        out.append((cx + rx * _pw(math.cos(a), e), cy + ry * _pw(math.sin(a), e), z))
    return out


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
    out = []
    n = len(rows)
    for i in range(n - 1):
        p0, p1, p2, p3 = rows[max(i - 1, 0)], rows[i], rows[i + 1], rows[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / sub
            out.append(tuple(
                0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(rows[-1]))
    return out


def tube(secs, seg=24, sub=3, caps=(True, True)):
    """Loft along Z through sections (z, rx, ry[, cx, cy[, n]])."""
    rows = []
    for s in secs:
        s = tuple(s)
        rows.append(s + (0.0, 0.0, 2.0)[len(s) - 3 :])
    rows = catmull(rows, sub)
    return loft([ring(z, max(rx, 5e-4), max(ry, 5e-4), cx, cy, n, seg) for z, rx, ry, cx, cy, n in rows], caps)


def plate_tube(secs, lip=0.012, lz=0.014, seg=40, sub=3):
    """A plate: `tube` plus a rolled lip at both ends (geometry for the edge
    highlight, the shadow line under it and the baked curvature)."""
    secs = [tuple(s) for s in secs]
    a, b = secs[0], secs[-1]
    da = lz if a[0] < secs[1][0] else -lz
    lo = [(a[0] - da * 1.2, a[1] - lip * 0.2, a[2] - lip * 0.2) + a[3:], (a[0] - da * 0.5, a[1] + lip, a[2] + lip) + a[3:]]
    hi = [(b[0] + da * 0.5, b[1] + lip, b[2] + lip) + b[3:], (b[0] + da * 1.2, b[1] - lip * 0.2, b[2] - lip * 0.2) + b[3:]]
    return tube(lo + secs + hi, seg=seg, sub=sub)


def superellipsoid(sx, sy, sz, n1=1.0, n2=1.0, U=20, V=10, c=(0, 0, 0)):
    """Sphere (n = 1) .. rounded box (n -> 0). Sizes are full extents."""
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


def dome(rx, ry, rz, t0=-0.25, rings=8, seg=32, lip=0.014, lz=0.016):
    """Top part of an ellipsoid with a rolled lip round its lower edge."""
    secs = []
    for k in range(rings + 1):
        t = t0 + (0.985 - t0) * k / rings
        r = math.sqrt(max(0.0, 1 - t * t))
        secs.append((rz * t, rx * r, ry * r))
    z0, a0, b0 = secs[0]
    secs = [(z0 - lz, a0 - lip * 0.3, b0 - lip * 0.3), (z0 - lz * 0.45, a0 + lip, b0 + lip)] + secs
    return tube(secs, seg=seg, sub=2)


def sheet(fn, nu, nv, thick=0.0):
    """Grid surface fn(u, v) -> point, u and v in 0..1; `thick` makes a slab."""
    P = [[Vector(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    row = nu + 1
    verts = [tuple(p) for r in P for p in r]
    faces = []
    for j in range(nv):
        for i in range(nu):
            a = j * row + i
            faces.append((a, a + 1, a + row + 1, a + row))
    if thick:
        back = []
        for j in range(nv + 1):
            for i in range(nu + 1):
                du = P[j][min(i + 1, nu)] - P[j][max(i - 1, 0)]
                dv = P[min(j + 1, nv)][i] - P[max(j - 1, 0)][i]
                n = du.cross(dv)
                n = n.normalized() if n.length > 1e-9 else Vector((0, 1, 0))
                back.append(tuple(P[j][i] - n * thick))
        off = len(verts)
        verts += back
        for j in range(nv):
            for i in range(nu):
                a = off + j * row + i
                faces.append((a, a + row, a + row + 1, a + 1))
        for i in range(nu):
            faces.append((i, off + i, off + i + 1, i + 1))
            a = nv * row + i
            faces.append((a, a + 1, off + a + 1, off + a))
        for j in range(nv):
            a = j * row
            faces.append((a, a + row, off + a + row, off + a))
            a = j * row + nu
            faces.append((a, off + a, off + a + row, a + row))
    return verts, faces


def sweep(path, radius, seg=8, up=(0, 0, 1), flat=1.0):
    """Tube along a polyline; `radius` is a number or a function of 0..1."""
    path = [Vector(p) for p in path]
    rings = []
    n = len(path)
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = t.cross(Vector(up))
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        nrm = side.cross(t).normalized()
        r = radius(i / (n - 1)) if callable(radius) else radius
        rings.append([tuple(p + side * (r * flat * math.cos(2 * math.pi * k / seg)) + nrm * (r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    return loft(rings)


SH_W, SH_H, SH_SQ = 0.370, 0.495, 0.42  # heater: width, height, straight-sided fraction


def heater(w, h, thick, bulge, nu=16, nv=26):
    """Heater shield in the XZ plane, front = -Y, centre at the origin."""

    def half(t):
        if t <= SH_SQ:
            return 0.5 * w
        s = (t - SH_SQ) / (1.0 - SH_SQ)
        return max(0.5 * w * (1.0 - s ** 2.0), 0.004)

    def fn(u, v):
        x = (2 * u - 1) * half(v)
        return (x, -bulge * (1 - (x / (0.5 * w)) ** 2), 0.5 * h - h * v)

    return sheet(fn, nu, nv, thick=-thick)


def blade_geo(length, w0, depth):
    """Tapered blade of diamond section along +Z, base at z = 0, width along X."""
    stations = [(0.0, w0), (0.55 * length, 0.82 * w0), (0.86 * length, 0.58 * w0)]
    verts, faces = [], []
    for z, w in stations:
        d = depth * (0.6 + 0.4 * w / w0)
        verts += [(-0.5 * w, 0, z), (0, -0.5 * d, z), (0.5 * w, 0, z), (0, 0.5 * d, z)]
    tip = len(verts)
    verts.append((0, 0, length))
    for s in range(len(stations) - 1):
        for i in range(4):
            a, b = s * 4 + i, s * 4 + (i + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    top = (len(stations) - 1) * 4
    for i in range(4):
        faces.append((top + i, top + (i + 1) % 4, tip))
    faces.append((3, 2, 1, 0))
    return verts, faces


def xf(geo, M):
    return [tuple(M @ Vector(v)) for v in geo[0]], geo[1]


def moved(geo, x=0.0, y=0.0, z=0.0, rot=None):
    M = Matrix.Translation((x, y, z))
    if rot is not None:
        M = M @ Euler(rot).to_matrix().to_4x4()
    return xf(geo, M)


def keel(geo, amount, width, z0=-9.0, z1=9.0):
    """Push a ridge out along the centre line of the front (-Y) of a shape."""
    out = []
    for x, y, z in geo[0]:
        if y < 0 and z0 < z < z1:
            k = min(1.0, (z - z0) / 0.08, (z1 - z) / 0.08)
            y -= amount * k * math.exp(-((x / width) ** 2)) * min(1.0, abs(y) / 0.06)
        out.append((x, y, z))
    return out, geo[1]


def dented(geo, dents, c=(0, 0, 0)):
    """Hammer blows: push the surface in round each (point, radius, depth)."""
    c = Vector(c)
    out = []
    for v in geo[0]:
        p = Vector(v)
        for q, r, d in dents:
            k = math.exp(-(((p - Vector(q)).length / r) ** 2))
            n = (p - c)
            if n.length > 1e-6:
                p = p - n.normalized() * (d * k)
        out.append(tuple(p))
    return out, geo[1]


# --------------------------------------------------------- the stout anatomy --
# Proportions are the hand-drawn knight's (prior/knight_handdrawn.png, through
# prior/faithful-knight.py): helm diameter ~0.40, barrel ~0.58 wide, no legs.
Z0 = 0.165  # the barrel's underside floats this far above the ground
TOR_H = 0.635  # barrel height (torso space, z = 0 is its underside)
BODY_HW, BODY_HD, BODY_N = 0.288, 0.218, 3.0
SHO = (0.290, 0.000, 0.500)  # shoulder (x mirrored for the shield side), torso space
ARM_L = 0.335  # shoulder -> fist, one rigid stubby arm as in the drawing
HEAD_AT = (0.0, -0.012, 0.660)  # head joint, torso space
HELM_C, HELM_R, HELM_RZ = 0.128, 0.208, 0.218  # helm centre above the joint; radii
CREST_A = math.radians(10)  # the finial sits this far forward of the crown
BLADE_L, BLADE_Z0, BLADE_W = 0.640, 0.095, 0.110
SH_C = (-0.015, -0.062, 0.110)  # heater centre in the shield joint's space

J = {}
REST = {}


def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.03
    coll.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def joint(name, parent, loc=(0, 0, 0)):
    """A joint is an empty that is IDENTITY in the rest pose; its rest offset
    lives on a static `<name>_rest` parent, so pose() writes plain deltas."""
    rest = empty(name + "_rest", J.get(parent), loc)
    REST[name] = Vector(loc)
    J[name] = empty(name, rest)
    return J[name]


J["root"] = empty("root")  # turned to face each direction
joint("body", "root")  # bob, sway, lunge
joint("torso", "body", (0, 0, Z0))  # lean and twist about the underside
joint("head", "torso", HEAD_AT)
joint("plume", "head", (0.0, -(HELM_RZ + 0.012) * math.sin(CREST_A), HELM_C + (HELM_RZ + 0.012) * math.cos(CREST_A)))
joint("arm_sword", "torso", SHO)
joint("sword", "arm_sword", (0, 0, -ARM_L))
joint("arm_shield", "torso", (-SHO[0], SHO[1], SHO[2]))
joint("shield", "arm_shield", (0, 0, -ARM_L))
CLOAK_JOINTS = ["cloak_1", "cloak_2", "cloak_3"]
joint("cloak_1", "torso", (0, 0.170, 0.610))
joint("cloak_2", "cloak_1", (0, 0.045, -0.200))
joint("cloak_3", "cloak_2", (0, 0.045, -0.200))


# ---------------------------------------------------------------- materials --
def wear_terms(nb):
    """The masks every worn material shares. Noise lives in the part's own
    object space, so it sticks to the plate when the knight moves. Scales are
    grim's, coarsened for a 46 px figure."""
    W = {}
    tc = nb.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    W["obj"] = obj
    W["x"], W["y"], W["z"] = nb.sep(obj)
    W["big"] = nb.noise(obj, 5.5, 2.0, 0.55)  # soot patches, dents
    W["mid"] = nb.noise(obj, 17.0, 3.0, 0.60)  # mottling
    W["mid2"] = nb.noise(obj, 13.0, 3.0, 0.65, offset=(3.1, 7.7, 1.3))
    W["fine"] = nb.noise(obj, 80.0, 2.0, 0.60)
    d1, d2, d3 = Vector((0.80, 0.20, 0.56)), Vector((-0.45, 0.80, 0.39)), Vector((-0.37, -0.56, 0.74))
    sv = nb.vec(nb.vop("DOT_PRODUCT", obj, tuple(d1)), nb.vop("DOT_PRODUCT", obj, tuple(d2)),
                nb.vop("DOT_PRODUCT", obj, tuple(d3)))
    W["scr"] = nb.noise(sv, 1.0, 1.0, 0.5, stretch=(46.0, 46.0, 2.2))  # scratches
    W["streak"] = nb.noise(obj, 1.0, 2.0, 0.6, stretch=(20.0, 20.0, 1.6))  # dirt run down by rain
    geo = nb.new("ShaderNodeNewGeometry")
    _, _, wz = nb.sep(geo.outputs["Position"])
    W["wz"] = wz
    W["low"] = nb.inv(nb.smooth(wz, Z0 - 0.02, Z0 + 0.34))  # 1 at the underside -> 0 at the chest
    at = nb.new("ShaderNodeAttribute")
    at.attribute_name = "curv"
    W["curv"] = at.outputs["Fac"]
    ao = nb.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.10
    try:
        ao.samples = 8
    except Exception:
        pass
    W["ao"] = ao.outputs["AO"]
    W["cav"] = nb.inv(nb.smooth(ao.outputs["AO"], 0.50, 0.93))  # 1 deep in a cavity
    return W


STEEL_DARK = (0.110, 0.117, 0.136)
STEEL_BLACK = (0.028, 0.030, 0.038)
STEEL_BARE = (0.50, 0.52, 0.56)
RUST = (0.085, 0.036, 0.017)
MUD = (0.070, 0.052, 0.036)
GRIME = (0.012, 0.011, 0.010)


def steel_terms(nb, W, dark=STEEL_DARK, black=STEEL_BLACK, bare=STEEL_BARE, soot_bias=0.0, rust_k=1.0, rough0=0.44,
                mud_k=1.0):
    """Blackened, scratched, dented plate."""
    soot = nb.smooth(W["big"], 0.32 - soot_bias, 0.58 - soot_bias)
    col = nb.mixc(soot, dark, black)
    col = nb.mixc(nb.mul(nb.smooth(W["streak"], 0.50, 0.72), 0.6), col, GRIME)
    edge = nb.mul(nb.smooth(W["curv"], 0.03, 0.14), nb.smooth(W["mid"], 0.22, 0.55))
    scr = nb.smooth(W["scr"], 0.67, 0.73)
    worn = nb.mx(edge, nb.mul(scr, 0.16))
    col = nb.mixc(worn, col, bare)
    rust = nb.mul(nb.mul(W["low"], nb.smooth(W["mid2"], 0.34, 0.66)), rust_k)
    rust = nb.sat(nb.add(rust, nb.mul(nb.mul(W["cav"], nb.add(nb.mul(W["low"], 0.7), 0.18)), rust_k)))
    col = nb.mixc(nb.mul(rust, 0.9), col, RUST)
    mud = nb.mul(nb.inv(nb.smooth(W["wz"], Z0 + 0.0, Z0 + 0.11)), nb.add(0.45, nb.mul(W["mid"], 0.6)))
    mud = nb.mul(nb.sat(mud), mud_k)
    col = nb.mixc(mud, col, MUD)
    rust = nb.mx(rust, mud)
    col = nb.mixc(nb.mul(W["cav"], 0.85), col, GRIME)
    # a film of oxide and dirt: not a mirror, so the key light also shades the form
    met = nb.sat(nb.sub(nb.sub(nb.add(0.50, nb.mul(worn, 0.50)), nb.mul(rust, 0.6)), nb.mul(W["cav"], 0.5)))
    r = nb.add(rough0, nb.mul(soot, 0.20))
    r = nb.add(r, nb.mul(rust, 0.42))
    r = nb.add(r, nb.mul(W["cav"], 0.30))
    r = nb.sub(r, nb.mul(worn, 0.12))
    r = nb.sat(nb.add(r, nb.mul(nb.sub(W["fine"], 0.5), 0.16)))
    bump = nb.add(W["big"], nb.mul(W["mid"], 0.35))
    return dict(col=col, met=met, rough=r, bump=bump, bump_k=0.42)


def brass_terms(nb, W):
    """Tarnished brass: dull gold with brown-black patches and green in the pits."""
    tarn = nb.smooth(W["mid2"], 0.30, 0.60)
    col = nb.mixc(tarn, (0.36, 0.24, 0.075), (0.085, 0.055, 0.022))
    col = nb.mixc(nb.mul(nb.smooth(W["curv"], 0.07, 0.24), 0.6), col, (0.62, 0.46, 0.19))
    col = nb.mixc(nb.mul(W["cav"], 0.75), col, (0.035, 0.050, 0.035))
    r = nb.sat(nb.add(nb.add(0.34, nb.mul(tarn, 0.22)), nb.mul(W["cav"], 0.25)))
    return dict(col=col, met=nb.sat(nb.sub(1.0, nb.mul(W["cav"], 0.5))), rough=r, bump=W["mid"], bump_k=0.25)


def leather_terms(nb, W):
    col = nb.mixc(nb.smooth(W["mid"], 0.30, 0.70), (0.050, 0.030, 0.018), (0.022, 0.014, 0.010))
    col = nb.mixc(nb.mul(nb.smooth(W["curv"], 0.07, 0.24), 0.55), col, (0.16, 0.105, 0.060))
    col = nb.mixc(nb.mul(W["cav"], 0.7), col, GRIME)
    return dict(col=col, met=0.0, rough=nb.sat(nb.add(0.55, nb.mul(W["mid"], 0.3))), bump=W["fine"], bump_k=0.3)


def black_terms():
    return dict(col=(0.002, 0.002, 0.003), met=0.0, rough=1.0)


def blend(nb, mask, A, B):
    out = dict(col=nb.mixc(mask, A["col"], B["col"]), met=nb.lerp(mask, A["met"], B["met"]),
               rough=nb.lerp(mask, A["rough"], B["rough"]))
    if A.get("bump") is not None:
        out["bump"], out["bump_k"] = A["bump"], A.get("bump_k", 0.3)
    return out


def finish(nb, T, sheen=0.0, spec=None):
    p = nb.new("ShaderNodeBsdfPrincipled")
    nb.put(p.inputs["Base Color"], T["col"])
    nb.put(p.inputs["Metallic"], T["met"])
    nb.put(p.inputs["Roughness"], T["rough"])
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = 0.5
    if spec is not None:
        nb.put(p.inputs["Specular IOR Level"], spec)
    if T.get("bump") is not None:
        b = nb.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = T.get("bump_k", 0.3)
        b.inputs["Distance"].default_value = 0.008
        nb.put(b.inputs["Height"], T["bump"])
        nb.nt.links.new(b.outputs[0], p.inputs["Normal"])
    o = nb.new("ShaderNodeOutputMaterial")
    nb.nt.links.new(p.outputs[0], o.inputs["Surface"])


def mat_steel(name, bands=(), **kw):
    """Plate. bands: leather straps at these local heights [(z, half-width)]."""
    m, nb = mat_new(name)
    W = wear_terms(nb)
    T = steel_terms(nb, W, **kw)
    if bands:
        mask = 0.0
        for z, hw in bands:
            b = nb.band(W["z"], z - hw, z + hw, 0.002)
            mask = b if mask == 0.0 else nb.mx(mask, b)
        T = blend(nb, mask, T, leather_terms(nb, W))
    finish(nb, T)
    return m


# The T visor of the drawing, cut in the helm's own space: an eye slit that
# wraps VISOR_WRAP round the helm (so the profile keeps a face) and a breath
# slot down the middle.
VISOR_WRAP = math.radians(float(arg("--visor-wrap", 50)))
VISOR_Z = (-0.004, 0.092)  # eye slit, below / above the helm's centre (high: the camera looks down)
VISOR_STEM = (0.042, -0.135)  # breath slot: half width, lower end


def mat_helm():
    m, nb = mat_new("steel_helm")
    W = wear_terms(nb)
    T = steel_terms(nb, W, soot_bias=-0.03, mud_k=0.0, rust_k=0.5)
    x, y, z = W["x"], W["y"], nb.sub(W["z"], HELM_C)
    ax = nb.absf(x)
    fwd = nb.m("MULTIPLY", y, -1.0)
    front = nb.smooth(fwd, 0.015, 0.035)

    def tee(grow):
        t = math.tan(VISOR_WRAP + grow / HELM_R)
        wrap = nb.smooth(nb.sub(nb.mul(fwd, t), ax), -0.004, 0.004)
        bar = nb.mul(nb.band(z, VISOR_Z[0] - grow, VISOR_Z[1] + grow, 0.004), wrap)
        stem = nb.mul(nb.inv(nb.smooth(ax, VISOR_STEM[0] + grow - 0.004, VISOR_STEM[0] + grow + 0.004)),
                      nb.band(z, VISOR_STEM[1] - grow, VISOR_Z[0] + 0.01, 0.004))
        return nb.mul(nb.mx(bar, stem), front)

    T = blend(nb, tee(0.0), T, black_terms())
    finish(nb, T, spec=nb.mul(nb.inv(tee(0.004)), 0.5))  # nothing glints inside the opening
    return m


def mat_simple(name, terms_fn, **kw):
    m, nb = mat_new(name)
    W = wear_terms(nb)
    finish(nb, terms_fn(nb, W), **kw)
    return m


def mail_terms(nb, W):
    v = nb.new("ShaderNodeTexVoronoi")
    nb.nt.links.new(W["obj"], v.inputs["Vector"])
    v.inputs["Scale"].default_value = 110.0
    rings = nb.smooth(v.outputs["Distance"], 0.15, 0.55)
    col = nb.mixc(rings, (0.11, 0.115, 0.125), (0.012, 0.012, 0.014))
    col = nb.mixc(nb.mul(W["cav"], 0.8), col, GRIME)
    return dict(col=col, met=nb.sat(nb.sub(0.9, nb.mul(W["cav"], 0.5))), rough=0.52, bump=v.outputs["Distance"],
                bump_k=0.6)


PLUME_HI = (0.115, 0.014, 0.012)
PLUME_LO = (0.026, 0.005, 0.005)


def plume_terms(nb, W):
    """Old horsehair dyed oxblood, gone near-black where it is matted."""
    n = nb.noise(W["obj"], 1.0, 2.0, 0.7, stretch=(60.0, 60.0, 14.0))
    col = nb.mixc(n, PLUME_LO, PLUME_HI)
    col = nb.mixc(nb.mul(nb.smooth(W["big"], 0.35, 0.7), 0.55), col, (0.012, 0.006, 0.006))
    return dict(col=col, met=0.0, rough=0.85, bump=n, bump_k=0.8)


def mat_cloth(name, hem_attr=False):
    """Heavy near-black navy wool: mottled, dusty and paler towards the hem."""
    m, nb = mat_new(name)
    W = wear_terms(nb)
    col = nb.mixc(nb.smooth(W["big"], 0.30, 0.70), (0.003, 0.004, 0.008), (0.008, 0.010, 0.020))
    weave = nb.noise(W["obj"], 1.0, 1.0, 0.5, stretch=(150.0, 150.0, 34.0))
    col = nb.mixc(nb.mul(weave, 0.30), col, (0.012, 0.015, 0.028))
    if hem_attr:
        at = nb.new("ShaderNodeAttribute")
        at.attribute_name = "hem"
        dust = nb.mul(nb.smooth(at.outputs["Fac"], 0.55, 1.0), nb.add(0.10, nb.mul(W["mid"], 0.7)))
        col = nb.mixc(nb.sat(dust), col, (0.036, 0.031, 0.026))
        dr = nb.new("ShaderNodeAttribute")  # a worn band of dull gold thread above the hem
        dr.attribute_name = "drop"
        trim = nb.mul(nb.band(dr.outputs["Fac"], HEM_BAND[0], HEM_BAND[1], 0.004),
                      nb.add(0.55, nb.mul(nb.smooth(W["mid2"], 0.30, 0.56), 0.45)))
        col = nb.mixc(nb.mul(trim, 0.9), col, (0.115, 0.078, 0.028))
    col = nb.mixc(nb.mul(W["cav"], 0.6), col, GRIME)
    finish(nb, dict(col=col, met=0.0, rough=0.9, bump=weave, bump_k=0.5), sheen=0.0, spec=0.10)
    return m


def mat_shield():
    """Navy paint over steel with a worn gold cross, a tarnished brass rim,
    chips and sword cuts; dark timber on the back."""
    m, nb = mat_new("shield")
    W = wear_terms(nb)
    x, z = nb.sub(W["x"], SH_C[0]), nb.sub(W["z"], SH_C[2])
    ax = nb.absf(x)
    # half-width of the heater outline at this height (matches heater())
    t = nb.m("DIVIDE", nb.sub(0.5 * SH_H, z), SH_H)
    s = nb.sat(nb.m("DIVIDE", nb.sub(t, SH_SQ), 1.0 - SH_SQ))
    hw = nb.mul(0.5 * SH_W, nb.sub(1.0, nb.mul(s, s)))
    inset = nb.mn(nb.sub(hw, ax), nb.sub(0.5 * SH_H, z))
    inset = nb.mn(inset, nb.mul(nb.add(z, 0.5 * SH_H), 0.55))
    rim = nb.inv(nb.smooth(inset, 0.026, 0.034))
    cross = nb.mx(nb.mul(nb.inv(nb.smooth(ax, 0.032, 0.039)), nb.band(z, -0.130, 0.185, 0.004)),
                  nb.mul(nb.inv(nb.smooth(ax, 0.105, 0.112)), nb.band(z, 0.045, 0.118, 0.004)))
    cross = nb.mul(cross, nb.inv(rim))
    paint = nb.mixc(nb.smooth(W["big"], 0.25, 0.75), (0.009, 0.017, 0.058), (0.018, 0.031, 0.092))
    paint = nb.mixc(nb.mul(W["cav"], 0.6), paint, GRIME)
    P = dict(col=paint, met=0.0, rough=nb.sat(nb.add(0.38, nb.mul(W["mid"], 0.25))))
    gold = brass_terms(nb, W)
    gold["col"] = nb.mixc(0.15, nb.mixc(0.55, gold["col"], (0.50, 0.36, 0.13)), (0.10, 0.075, 0.035))  # old gilding
    T = blend(nb, cross, P, gold)
    edge = brass_terms(nb, W)
    edge["col"] = nb.mixc(0.45, edge["col"], (0.045, 0.040, 0.036))  # the rim: brass gone nearly black
    T = blend(nb, rim, T, edge)
    steel = steel_terms(nb, W, rust_k=0.6, mud_k=0.0)
    # chipped paint and long cuts show the metal underneath
    chips = nb.smooth(nb.add(W["mid"], nb.mul(nb.smooth(W["curv"], 0.05, 0.2), 0.3)), 0.57, 0.65)
    cuts = nb.smooth(nb.noise(W["obj"], 1.0, 1.0, 0.5, stretch=(34.0, 3.0, 8.0), offset=(0.7, 0.2, 5.0)), 0.66, 0.71)
    T = blend(nb, nb.mx(chips, cuts), T, steel)
    # the back of the slab
    tc = nb.new("ShaderNodeTexCoord")
    _, ny, _ = nb.sep(tc.outputs["Normal"])
    wood = dict(col=nb.mixc(nb.noise(W["obj"], 1.0, 2.0, 0.6, stretch=(70.0, 12.0, 5.0)), (0.030, 0.018, 0.010),
                            (0.075, 0.048, 0.026)), met=0.0, rough=0.8)
    T = blend(nb, nb.smooth(ny, 0.35, 0.55), T, wood)
    T["bump"], T["bump_k"] = nb.add(W["big"], nb.mul(nb.mx(chips, cuts), -0.6)), 0.5
    finish(nb, T)
    return m


def mat_blade():
    """Plain iron: dark and pitted, a darker fuller, bright honed edges."""
    m, nb = mat_new("blade")
    W = wear_terms(nb)
    ax = nb.absf(W["x"])  # across the blade
    along = nb.sub(W["z"], BLADE_Z0)
    T = steel_terms(nb, W, dark=(0.36, 0.38, 0.42), black=(0.12, 0.13, 0.15), bare=(0.80, 0.82, 0.86),
                    rust_k=0.0, rough0=0.27, mud_k=0.0)
    edge = nb.smooth(ax, 0.026, 0.042)
    T["col"] = nb.mixc(nb.mul(edge, 0.85), T["col"], (0.74, 0.76, 0.80))
    fuller = nb.mul(nb.inv(nb.smooth(ax, 0.008, 0.016)), nb.inv(nb.smooth(along, 0.36, 0.42)))
    T["col"] = nb.mixc(nb.mul(fuller, 0.7), T["col"], (0.10, 0.105, 0.12))
    # old blood / rust blotches towards the point
    stain = nb.mul(nb.smooth(W["mid2"], 0.50, 0.66), nb.smooth(along, 0.22, 0.50))
    T["col"] = nb.mixc(nb.mul(stain, 0.8), T["col"], (0.10, 0.030, 0.018))
    T["rough"] = nb.sat(nb.add(T["rough"], nb.mul(stain, 0.35)))
    # only half metal, so the blade keeps a grey body even where it mirrors the black world
    T["met"] = nb.sat(nb.sub(nb.mul(T["met"], 0.65), nb.mul(stain, 0.4)))
    finish(nb, T)
    return m


CLOAK_LEN = 0.600
HEM_BAND = (0.455, 0.490)  # the gold band, as a drop below the collar

M_STEEL = mat_steel("steel")
M_FAULD = mat_steel("steel_fauld", soot_bias=0.06, rust_k=1.3)
M_BREAST = mat_steel("steel_breast", soot_bias=-0.02, mud_k=0.0)
M_PAULDRON = mat_steel("steel_pauldron", soot_bias=-0.04, mud_k=0.0, rust_k=0.6)
M_ARM = mat_steel("steel_arm", bands=[(-0.115, 0.012)], mud_k=0.0, rust_k=0.6)
M_HELM = mat_helm()
M_BRASS = mat_simple("brass", brass_terms)
M_LEATHER = mat_simple("leather", leather_terms)
M_MAIL = mat_simple("mail", mail_terms)
M_PLUME = mat_simple("plume", plume_terms, spec=0.15)
M_CLOAK = mat_cloth("cloak", hem_attr=True)
M_CLOTH = mat_cloth("cloth")
M_SHIELD = mat_shield()
M_BLADE = mat_blade()


# ------------------------------------------------------------------- meshes --
LIMBS = ["", "torso", "head", "arm_sword", "arm_shield", "shield", "sword", "cloak", "plume"]
OBJ_LIMB = {}


def bake_curv(me):
    """Per-vertex convexity (>0 on outward edges and small radii): the mask
    for worn bare-metal edges. Engine independent, unlike Pointiness."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    vals = []
    for v in bm.verts:
        acc, k = 0.0, 0
        for e in v.link_edges:
            d = e.other_vert(v).co - v.co
            if d.length > 1e-9:
                acc += -v.normal.dot(d) / d.length
                k += 1
        vals.append(acc / max(k, 1))
    bm.free()
    # relative to the part's own typical curvature, so a round part (the helm,
    # a fist) is not one big "edge": only its lips and ridges stand out
    base = sorted(vals)[len(vals) // 2]
    vals = [max(0.0, v - max(base, 0.0)) for v in vals]
    me.attributes.new("curv", "FLOAT", "POINT").data.foreach_set("value", vals)


def part(name, geo, mat, parent, limb, smooth=True):
    """Mesh in the local space of joint `parent` (the object stays at identity,
    so the shader's object coordinates are the joint's coordinates)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in geo[0]], [], geo[1])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    bake_curv(me)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.parent = J[parent]
    OBJ_LIMB[name] = LIMBS.index(limb)
    return o


def S(z, rx, ry, cy=0.0):
    return (z, rx, ry, 0.0, cy, BODY_N)


# --- the barrel: three lames, each lapping over the one below (real lips, so
# the key light draws a bright edge and a black line under it at every seam)
part("fauld", plate_tube([S(0.016, 0.258, 0.192), S(0.055, 0.284, 0.214), S(0.125, 0.280, 0.210),
                          S(0.200, 0.262, 0.196)], lip=0.018, lz=0.020), M_FAULD, "torso", "torso")
part("plackart", plate_tube([S(0.185, 0.296, 0.226), S(0.265, 0.290, 0.220), S(0.375, 0.270, 0.204)], lip=0.022, lz=0.022),
     M_STEEL, "torso", "torso")
part("breast", keel(plate_tube([S(0.360, 0.304, 0.234), S(0.445, 0.303, 0.235, -0.006), S(0.530, 0.288, 0.224, -0.004),
                                S(0.595, 0.235, 0.185), S(TOR_H, 0.170, 0.150)], lip=0.024, lz=0.024), 0.022, 0.07,
                    0.35, 0.62), M_BREAST, "torso", "torso")
# the cloak's collar: the dark cloth seen under the helm
part("collar", tube([(0.585, 0.215, 0.195, 0, 0.01), (0.640, 0.205, 0.190, 0, 0.012), (0.690, 0.180, 0.170, 0, 0.012),
                     (0.705, 0.140, 0.135, 0, 0.012)], seg=32, sub=2), M_CLOTH, "torso", "torso")

# --- pauldrons: a lipped dome canted outwards, brass trim, one brass stud
for _n, _sx in (("sword", 1), ("shield", -1)):
    _at = (_sx * 0.305, -0.012, 0.495)
    _rot = (0, _sx * 0.42, 0)
    part("pauldron_" + _n, moved(dome(0.168, 0.176, 0.128, t0=-0.22), *_at, rot=_rot), M_PAULDRON, "torso", "torso")
    _trim = tube([(-0.010, 0.166, 0.174), (0.0, 0.176, 0.184), (0.010, 0.166, 0.174)], seg=32, sub=1,
                 caps=(False, False))
    part("pauldron_trim_" + _n, moved(moved(_trim, 0, 0, -0.040), *_at, rot=_rot), M_BRASS, "torso", "torso")
    part("pauldron_stud_" + _n, superellipsoid(0.044, 0.044, 0.044, U=10, V=6,
                                               c=(_at[0] - _sx * 0.01, _at[1] - 0.158, _at[2] + 0.035)),
         M_BRASS, "torso", "torso")

# --- head: the big round helm, hammered out of true; T visor in the shader
_DENTS = [((-0.13, -0.10, HELM_C + 0.13), 0.075, 0.016), ((0.15, -0.02, HELM_C + 0.10), 0.060, 0.013),
          ((0.05, 0.16, HELM_C + 0.09), 0.080, 0.014), ((-0.17, 0.08, HELM_C - 0.02), 0.060, 0.010),
          ((0.12, -0.15, HELM_C - 0.07), 0.050, 0.008)]
part("helm", dented(superellipsoid(2 * HELM_R, 2 * HELM_R, 2 * HELM_RZ, U=48, V=28, c=(0, 0, HELM_C)), _DENTS,
                    (0, 0, HELM_C)), M_HELM, "head", "head")
# a reinforcing brow band above the eye slit, and a low comb over the crown
_bz = VISOR_Z[1] + 0.045
_br = HELM_R * math.sqrt(1 - (_bz / HELM_RZ) ** 2)
part("brow", moved(tube([(-0.016, _br + 0.004, _br + 0.004), (0.0, _br + 0.016, _br + 0.016),
                         (0.016, _br - 0.002, _br - 0.002)], seg=40, sub=1, caps=(False, False)), 0, 0, HELM_C + _bz),
     M_STEEL, "head", "head")
_comb = [(0.0, -(HELM_R + 0.004) * math.sin(a), HELM_C + (HELM_RZ + 0.004) * math.cos(a))
         for a in [math.radians(-62 + 8 * i) for i in range(13)]]  # stops above the brow
part("comb", sweep(_comb, lambda t: 0.020 * (0.35 + 0.65 * math.sin(math.pi * t) ** 0.5), seg=8, up=(1, 0, 0)),
     M_STEEL, "head", "head")
part("finial", superellipsoid(0.070, 0.070, 0.066, U=12, V=8, c=tuple(REST["plume"])), M_BRASS, "head", "head")

# --- the crest: ragged horsehair, sweeping up and back to the shield side as drawn
_PL_TIP = Vector((-0.250, 0.190, 0.255))
_PL_CTL = Vector((-0.030, 0.020, 0.200))
PLUME_OBJS = []
for _i in range(9):
    _h1, _h2, _h3 = hash1(_i * 3 + 1), hash1(_i * 3 + 2), hash1(_i * 3 + 3)
    _len = 0.62 + 0.38 * _h1 if _i else 1.0
    _spread = Vector(((_h2 - 0.5) * 0.10, (_h3 - 0.5) * 0.16, (_h1 - 0.5) * 0.10)) if _i else Vector((0, 0, 0))
    _tip = (_PL_TIP + _spread) * _len
    _ctl = _PL_CTL + _spread * 0.5
    _path = [(2 * (1 - t) * t) * _ctl + (t * t) * _tip for t in [k / 9 for k in range(10)]]
    _r0 = 0.050 if _i == 0 else 0.030 + 0.014 * _h2
    PLUME_OBJS.append(part(f"plume_{_i}", sweep(_path, lambda t, r0=_r0: r0 * (0.55 + 0.75 * max(0.0, math.sin(math.pi * min(1.0, t * 1.25))) ** 0.7) * (1.0 - 0.80 * t ** 2.2),
                                                seg=7, up=(0.5, 0.5, 0.2)), M_PLUME, "plume", "plume"))


# --- arms: mail at the shoulder, a vambrace, a gauntlet; one rigid stub each
def build_arm(name, limb):
    part(name + "_mail", superellipsoid(0.235, 0.235, 0.260, U=16, V=10, c=(0, 0, -0.02)), M_MAIL, name, limb)
    part(name + "_vambrace", plate_tube([(-0.070, 0.098, 0.100), (-0.150, 0.092, 0.094), (-0.245, 0.072, 0.074)],
                                        lip=0.010, lz=0.012, seg=20), M_ARM, name, limb)
    part(name + "_cuff", plate_tube([(-0.225, 0.088, 0.090), (-0.270, 0.070, 0.072)], lip=0.008, lz=0.010, seg=20, sub=1),
         M_STEEL, name, limb)
    part(name + "_fist", superellipsoid(0.150, 0.160, 0.150, 0.8, 0.8, U=14, V=8, c=(0, 0, -ARM_L)), M_STEEL, name, limb)


build_arm("arm_sword", "arm_sword")
build_arm("arm_shield", "arm_shield")

# --- sword: plain iron, blade along the joint's +Z, its flat facing -Y
part("grip", tube([(-0.075, 0.021, 0.024), (0.080, 0.021, 0.024)], seg=10, sub=1), M_LEATHER, "sword", "sword")
part("pommel", superellipsoid(0.074, 0.074, 0.070, U=12, V=8, c=(0, 0, -0.105)), M_STEEL, "sword", "sword")
part("guard", superellipsoid(0.250, 0.040, 0.036, 0.5, 0.6, U=14, V=8, c=(0, 0, BLADE_Z0 - 0.012)), M_BRASS, "sword",
     "sword")
part("blade", moved(blade_geo(BLADE_L, BLADE_W, 0.024), 0, 0, BLADE_Z0), M_BLADE, "sword", "sword", smooth=False)

# --- shield: one slab, painted by the shader
part("shield_slab", moved(heater(SH_W, SH_H, 0.024, 0.050), *SH_C), M_SHIELD, "shield", "shield")

# --- cloak: one sheet, skinned to cloak_1..3 by skin_cloak()
CLOAK_NU, CLOAK_NV, CLOAK_TOP = 56, 26, 0.660
_NOTCH = [(0.10, 0.040, 0.14), (0.27, 0.030, 0.10), (0.44, 0.050, 0.20), (0.63, 0.030, 0.11), (0.80, 0.045, 0.17),
          (0.93, 0.030, 0.12)]


def _cloak_len(u):
    rag = 0.050 * hash1(int(u * 23)) + 0.030 * hash1(int(u * 11) + 77)
    for c, w, d in _NOTCH:
        rag += d * max(0.0, 1.0 - abs(u - c) / w)
    return CLOAK_LEN * (1.0 - min(rag, 0.45))


def _cloak(u, v):
    A = 0.72 + 0.62 * v ** 0.8
    a = (2 * u - 1) * A
    rx = 0.205 + 0.150 * v ** 0.7
    ry = 0.175 + 0.150 * v
    fold = 1.0 + (0.015 + 0.120 * v) * math.cos(5.0 * a + 0.6) + 0.045 * v * math.cos(9.0 * a + 2.0)
    return (rx * fold * math.sin(a), 0.020 + 0.030 * v + ry * fold * math.cos(a), CLOAK_TOP - _cloak_len(u) * v)


_cg = sheet(_cloak, CLOAK_NU, CLOAK_NV)
cloak_obj = part("cloak", _cg, M_CLOAK, "torso", "cloak")
cloak_obj.data.attributes.new("hem", "FLOAT", "POINT").data.foreach_set(
    "value", [j / CLOAK_NV for j in range(CLOAK_NV + 1) for _ in range(CLOAK_NU + 1)])
cloak_obj.data.attributes.new("drop", "FLOAT", "POINT").data.foreach_set(
    "value", [CLOAK_TOP - v[2] for v in _cg[0]])  # distance below the collar
CLOAK_REST = np.array(_cg[0], dtype=np.float64)


def _cloak_weights():
    z = CLOAK_REST[:, 2]
    z2 = REST["cloak_1"].z + REST["cloak_2"].z  # joint heights in torso space
    z3 = z2 + REST["cloak_3"].z

    def ss(t):
        t = np.clip(t, 0, 1)
        return t * t * (3 - 2 * t)

    w2 = ss((z2 + 0.08 - z) / 0.16)
    w3 = ss((z3 + 0.08 - z) / 0.16)
    return np.stack([1 - w2, w2 * (1 - w3), w2 * w3], axis=1)


CLOAK_W = _cloak_weights()


def skin_cloak():
    """Linear-blend skinning of the cloak sheet to cloak_1..3 (torso space).
    Called at the end of pose(); the joints stay the only thing animated."""
    acc, rest = Matrix.Identity(4), Matrix.Identity(4)
    V = np.concatenate([CLOAK_REST, np.ones((len(CLOAK_REST), 1))], axis=1)
    out = np.zeros((len(CLOAK_REST), 3))
    for i, name in enumerate(CLOAK_JOINTS):
        T = Matrix.Translation(REST[name])
        acc = acc @ T @ J[name].matrix_basis
        rest = rest @ T
        M = np.array(acc @ rest.inverted())
        out += CLOAK_W[:, i : i + 1] * (V @ M.T)[:, :3]
    cloak_obj.data.vertices.foreach_set("co", out.ravel())
    cloak_obj.data.update()


# -------------------------------------------------------------------- poses --
# There are no legs, so everything is carried by the barrel: `body` bobs and
# shifts, `torso` leans and twists about its underside, the helm keeps watching
# the enemy, each arm is one rigid stub aimed from its shoulder, and the sword
# and the shield are aimed in the torso's frame whatever the arm does.
# Channels (a pose is a dict of these; angles in degrees):
#   bx by bz          body offset (model units; -y is forward)
#   yaw pitch roll    torso: +yaw takes the sword shoulder BACK, +pitch leans
#                     forward, +roll tips the top towards the sword side
#   breath            barrel swell
#   h_yaw/pitch/roll  helm, on top of the torso
#   sd                sword hand: direction from its shoulder (torso frame)
#   sb, sf            where the blade points / where its flat faces (torso frame)
#   hd                shield hand: direction from its shoulder
#   hn, hu            where the shield's face / its top points (torso frame)
#   cloak             three (pitch, twist, roll) for cloak_1..3; +pitch swings it back
#   plume             (x, y, z) rotation of the crest
def D(a):
    return math.radians(a)


def _frame(axis, ref):
    """3x3 with columns (axis, ref made perpendicular to axis, axis x ref)."""
    a = Vector(axis).normalized()
    r = Vector(ref) - a * Vector(ref).dot(a)
    if r.length < 1e-6:
        r = a.orthogonal()
    r.normalize()
    return Matrix((a, r, a.cross(r))).transposed()


def aim(axis0, ref0, axis1, ref1):
    """Rotation taking (axis0, ref0) of the rest pose onto (axis1, ref1)."""
    return _frame(axis1, ref1) @ _frame(axis0, ref0).transposed()


def _ypr(yaw, pitch, roll):
    return Matrix.Rotation(D(yaw), 3, "Z") @ Matrix.Rotation(D(roll), 3, "Y") @ Matrix.Rotation(D(pitch), 3, "X")


def _add(a, b, k=1.0):
    return tuple(x + k * y for x, y in zip(a, b))


# The guard: shield in front on its side with the cross showing, sword held
# point-up on the other, as drawn.
SD0 = (0.42, -0.76, -0.46)
SB0 = (0.14, -0.10, 1.00)
SF0 = (-0.45, -0.89, 0.00)  # 27 degrees out: no view of the five sees the blade edge-on
HD0 = (-0.26, -0.70, -0.50)
HN0 = (-0.42, -0.91, 0.10)  # turned 25 degrees out: no view of the five sees the shield edge-on
HU0 = (0.00, 0.20, 1.00)
CLOAK0 = ((2.0, 0, 0), (2.0, 0, 0), (3.0, 0, 0))


def guard():
    return dict(bx=0.0, by=0.0, bz=0.0, yaw=0.0, pitch=0.0, roll=0.0, breath=0.0, h_yaw=0.0, h_pitch=0.0, h_roll=0.0,
                sd=SD0, sb=SB0, sf=SF0, hd=HD0, hn=HN0, hu=HU0, cloak=CLOAK0, plume=(0.0, 0.0, 0.0))


# ---- the cut: frame        0      1      2      3      4      5      6      7
A_YAW = [0, 10, 18, 6, -18, -24, -10, -2]           # wind the sword shoulder back, then drive it through
A_PITCH = [0, -2, -4, 0, 4, 5, 2, 0]               # lean back, then into the blow
A_ROLL = [0, 2, 4, 1, -4, -5, -2, 0]
A_BY = [0, 0.010, 0.020, 0.0, -0.012, -0.016, -0.008, 0.0]
A_BZ = [0, 0.010, 0.022, 0.016, -0.020, -0.026, -0.010, 0.0]
A_HYAW = [0, -6, -11, -3, 10, 13, 5, 1]             # the helm stays on the enemy
A_HPITCH = [0, 2, 4, 1, -3, -4, -2, 0]
# The sword hand rises over its shoulder (1-2), comes over the top (3) and
# lands the blade LEVEL at chest height, forward and across (4), then carries
# it across the shield side without dropping (5): a low finish would leave the
# cell at the bottom in the views where the cut comes towards the camera.
A_SD = [None, (0.40, -0.60, 0.25), (0.22, -0.05, 0.85), (0.15, -0.45, 0.88), (-0.05, -0.75, 0.62),
        (-0.25, -0.93, 0.00), (0.35, -0.85, -0.25), None]
A_SB = [None, (0.25, 0.20, 0.95), (0.25, 0.62, 0.74), (0.05, -0.15, 0.99), (-0.68, -0.72, -0.04),
        (-0.80, -0.55, -0.22), (0.35, -0.45, 0.82), (0.04, -0.12, 1.00)]
A_SF = [None, (-0.45, -0.85, 0.3), (-0.5, -0.6, 0.5), (-0.45, -0.89, 0.0), (-0.20, -0.40, 0.90),
        (-0.20, -0.40, 0.90), (-0.45, -0.89, 0.0), None]
# the shield stays up: it rises to cover in the wind-up and swings clear of the cut
A_HD = [None, (0.02, 0.0, 0.06), (0.04, 0.0, 0.12), (0.0, 0.0, 0.04), (-0.06, 0.10, -0.05),
        (-0.08, 0.14, -0.06), (-0.04, 0.06, -0.03), None]  # offsets from the guard
A_HN = [None, (-0.42, -0.91, 0.12), (-0.38, -0.93, 0.14), (-0.44, -0.90, 0.12), (-0.54, -0.84, 0.12),
        (-0.60, -0.80, 0.12), (-0.50, -0.87, 0.12), None]
A_CLOAK = [(2, 0, 0), (0, -3, 0), (-2, -6, 0), (4, -2, 0), (13, 6, 0), (16, 9, 0), (9, 4, 0), (4, 1, 0)]
A_CLOAK_LAG = [(2, 0, 0), (2, -2, 0), (0, -5, 0), (2, -5, 0), (10, 2, 0), (17, 8, 0), (13, 7, 0), (6, 3, 0)]
A_PLUME = [(0, 0, 0), (5, 0, -4), (9, 0, -8), (-6, 0, -2), (-20, 0, 8), (-10, 0, 10), (4, 0, 3), (2, 0, 0)]


def channels(anim, f):
    C = guard()
    ph = 2 * math.pi * f / FRAMES
    s, c = math.sin(ph), math.cos(ph)
    if anim == "idle":
        b, b2, b3 = s, math.sin(ph - 0.9), math.sin(ph - 1.8)
        C.update(bz=0.004 * b, breath=0.016 * b, roll=0.6 * math.sin(ph - 0.5),
                 h_pitch=1.5 * b2, h_roll=-0.3 * math.sin(ph - 0.5),
                 sd=_add(SD0, (0, 0, 0.035 * b2)), sb=_add(SB0, (0.035 * b3, 0.030 * b2, 0)),
                 hd=_add(HD0, (0, 0, -0.030 * b3)),
                 cloak=((2.0 + 1.5 * math.sin(ph - 1.2), 0, 0), (2.0 + 2.5 * math.sin(ph - 1.9), 0, 1.2 * math.sin(ph - 1.0)),
                        (3.0 + 3.5 * math.sin(ph - 2.6), 0, 1.5 * math.sin(ph - 1.6))),
                 plume=(-5.0 * math.sin(ph - 1.5), 4.0 * math.sin(ph - 1.1), 0.0))
    elif anim == "walk":
        # Two heavy "steps" a loop: the barrel sinks onto each one and stays down
        # (three frames low, one up), rocks over it and leads with that shoulder.
        low = abs(s) ** 0.7
        lean = 5.0 + 2.0 * math.cos(2 * ph + 0.6)
        C.update(bz=0.016 - 0.036 * low, bx=0.012 * s, by=-0.010, yaw=-6.0 * c, pitch=lean, roll=3.6 * s,
                 breath=0.006 * math.cos(2 * ph),
                 h_yaw=3.6 * c, h_pitch=-0.55 * lean, h_roll=-2.2 * s,
                 sd=_add(SD0, (0, 0.06 * s, 0.035 * math.cos(2 * ph - 0.9))),
                 sb=_add(SB0, (0.05 * c, 0.10 + 0.06 * math.sin(2 * ph - 0.8), 0)),
                 hd=_add(HD0, (0, -0.05 * s, 0.035 * math.cos(2 * ph - 1.2))),
                 cloak=((9.0 + 3.0 * math.sin(2 * ph - 1.2), 3.5 * math.sin(ph - 0.9), 0),
                        (7.0 + 5.0 * math.sin(2 * ph - 2.0), 0, 3.0 * math.sin(ph - 1.4)),
                        (6.0 + 7.0 * math.sin(2 * ph - 2.8), 0, 4.0 * math.sin(ph - 2.0))),
                 plume=(-9.0 - 8.0 * math.sin(2 * ph - 1.0), 6.0 * math.cos(ph - 0.7), 0.0))
    elif anim == "attack":
        i = int(round(f)) % FRAMES
        if i == 0:
            return channels("idle", 0)  # the cut starts from the very frame the idle shows
        pick = lambda tab, rest: rest if tab[i] is None else tab[i]
        C.update(yaw=A_YAW[i], pitch=A_PITCH[i], roll=A_ROLL[i], by=A_BY[i], bz=A_BZ[i],
                 h_yaw=A_HYAW[i], h_pitch=A_HPITCH[i],
                 sd=pick(A_SD, SD0), sb=pick(A_SB, SB0), sf=pick(A_SF, SF0),
                 hd=_add(HD0, pick(A_HD, (0, 0, 0))), hn=pick(A_HN, HN0),
                 cloak=(A_CLOAK[i], A_CLOAK_LAG[i], A_CLOAK_LAG[i - 1] if i else A_CLOAK_LAG[0]), plume=A_PLUME[i])
    return C


_LAST = {}
# A sprite artist's cheat: per view, the shield and the blade are turned a little about
# the vertical so that neither is ever drawn edge-on (degrees; + turns towards the sword side).
VIEW_TURN = {"s": (0, 0), "se": (0, 0), "e": (-22, -21), "ne": (20, 37), "n": (0, 0)}
TURN = [0.0, 0.0]


def set_view(name):
    TURN[0], TURN[1] = VIEW_TURN.get(name, (0, 0))


def pose(anim, f):
    """Set every joint for frame f (0..7) of an animation."""
    C = channels(anim, f)
    _LAST.clear()
    _LAST.update(C)
    for n, o in J.items():
        if n != "root":
            o.location, o.rotation_euler, o.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    J["body"].location = (C["bx"], C["by"], C["bz"])
    J["torso"].rotation_euler = _ypr(C["yaw"], C["pitch"], C["roll"]).to_euler("XYZ")
    b = C["breath"]
    J["torso"].scale = (1 + 0.5 * b, 1 + 0.8 * b, 1 + b)
    J["head"].rotation_euler = _ypr(C["h_yaw"], C["h_pitch"], C["h_roll"]).to_euler("XYZ")
    ra = aim((0, 0, -1), (1, 0, 0), C["sd"], (1, 0.2, 0.3))
    J["arm_sword"].rotation_euler = ra.to_euler("XYZ")
    rs = aim((0, 0, 1), (0, -1, 0), C["sb"], Matrix.Rotation(D(TURN[1]), 3, "Z") @ Vector(C["sf"]))
    J["sword"].rotation_euler = (ra.inverted() @ rs).to_euler("XYZ")
    rh = aim((0, 0, -1), (-1, 0, 0), C["hd"], (-1, 0.2, 0.3))
    J["arm_shield"].rotation_euler = rh.to_euler("XYZ")
    # the shield keeps facing the enemy: most of the torso's twist is taken out of it
    rn = Matrix.Rotation(D(-0.8 * C["yaw"] + TURN[0]), 3, "Z") @ aim((0, -1, 0), (0, 0, 1), C["hn"], C["hu"])
    J["shield"].rotation_euler = (rh.inverted() @ rn).to_euler("XYZ")
    for name, (p, t, r) in zip(CLOAK_JOINTS, C["cloak"]):
        J[name].rotation_euler = (D(p), D(r), D(t))
    J["plume"].rotation_euler = tuple(D(a) for a in C["plume"])
    skin_cloak()
    bpy.context.view_layer.update()


# ------------------------------------------------------- camera, light, film --
def _helm_top():
    """How far up the screen the helm (comb and finial included, crest not)
    reaches in the guard, in model units."""
    pose("idle", 0)
    return max((o.matrix_world @ v.co).dot(CAM_UP) for n, o in bpy.data.objects.items()
               if OBJ_LIMB.get(n) == LIMBS.index("head") for v in o.data.vertices)


J["root"].rotation_euler = (0, 0, 0)
# rows GROUND_ROW .. top of the helm's outline = BODY_PX; the outline is one row
S_PX = (ANCHOR[1] - (GROUND_ROW - BODY_PX + 2)) / _helm_top()

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = CELL / S_PX
cam = bpy.data.objects.new("cam", cam_data)
coll.objects.link(cam)
cam.location = CAM_UP * ((ANCHOR[1] - CELL / 2) / S_PX) + VIEW * 10
cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam


def sun(name, towards, colour, energy, angle_deg):
    d = bpy.data.lights.new(name, "SUN")
    d.color, d.energy, d.angle = colour, energy, math.radians(angle_deg)
    o = bpy.data.objects.new(name, d)
    coll.objects.link(o)
    o.rotation_euler = Vector(towards).to_track_quat("Z", "Y").to_euler()
    return o


sun("key", KEY, (0.80, 0.88, 1.00), float(arg("--key", 6.5)), 4.0)  # hard and cold, upper left
sun("rim", RIM, (0.95, 0.70, 0.50), float(arg("--rim", 2.2)), 10.0)  # dim and warm, from behind on the right
_fill = sun("fill", (0.55, -0.72, 0.28), (0.82, 0.78, 0.78), float(arg("--fill", 0.6)), 40.0)  # opens the shadow side
try:
    _fill.data.use_shadow = False
except Exception:
    pass

world = bpy.data.worlds.new("world")
if world.node_tree is None:
    world.use_nodes = True
scene.world = world


def build_world():
    """Black, except a broad cold glow round the key (what the dark metal
    reflects), a faint warm one round the rim, and a whisper of sky."""
    nb = NB(world.node_tree)
    tc = nb.new("ShaderNodeTexCoord")
    d = nb.vop("NORMALIZE", tc.outputs["Generated"])
    k = nb.smooth(nb.vop("DOT_PRODUCT", d, tuple(KEY)), 0.0, 0.97)
    k = nb.m("POWER", k, 1.4)
    w = nb.m("POWER", nb.smooth(nb.vop("DOT_PRODUCT", d, tuple(RIM)), 0.30, 1.0), 2.0)
    _, _, up = nb.sep(d)
    sky = nb.smooth(up, -0.2, 1.0)
    col = nb.mixc(sky, (0.060, 0.050, 0.042), (0.085, 0.100, 0.135))  # floor bounce below, sky above
    col = nb.mixc(k, col, (0.60, 0.70, 0.86), blend="ADD")
    col = nb.mixc(w, col, (0.26, 0.14, 0.07), blend="ADD")
    # a dim haze on the camera's side: what camera-facing metal mirrors, so the
    # plates keep a body tone in the directions where the key glow is behind them
    v = nb.smooth(nb.vop("DOT_PRODUCT", d, tuple(VIEW)), 0.0, 1.0)
    col = nb.mixc(v, col, (0.23, 0.26, 0.31), blend="ADD")
    bg = nb.new("ShaderNodeBackground")
    nb.put(bg.inputs["Color"], col)
    bg.inputs["Strength"].default_value = 1.0
    o = nb.new("ShaderNodeOutputWorld")
    nb.nt.links.new(bg.outputs[0], o.inputs["Surface"])


build_world()

r = scene.render
if ENGINE == "cycles":
    r.engine = "CYCLES"
    cy = scene.cycles
    cy.device = "CPU"
    cy.samples = SAMPLES
    cy.use_adaptive_sampling = False
    cy.use_denoising = False
    cy.max_bounces = 4
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.filter_width = 1.2
    r.threads_mode = "FIXED"
    r.threads = max(2, (os.cpu_count() or 4) // 2)  # leave half the machine alone
else:
    r.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    ee.taa_render_samples = SAMPLES
    for attr, val in (("use_raytracing", True), ("use_shadows", True), ("use_fast_gi", True)):
        try:
            setattr(ee, attr, val)
        except Exception as ex:
            print("[stout] eevee:", attr, ex)
    r.filter_size = 1.1
r.resolution_x = r.resolution_y = CELL * SS
r.resolution_percentage = 100
r.film_transparent = True
r.dither_intensity = 0.0
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
r.image_settings.color_depth = "8"
r.image_settings.compression = 0
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = float(arg("--exposure", 0.0))
scene.view_settings.gamma = 1.0


# ---------------------------------------------------------------- image i/o --
def load_rgba(path):
    """PNG -> float array, rows top-down, straight-alpha RGBA 0..1 (sRGB values)."""
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return np.flipud(buf.reshape(h, w, 4)).copy()


def save_rgba(path, arr):
    """uint8 array (rows top-down, RGBA) -> PNG."""
    h, w, _ = arr.shape
    img = bpy.data.images.new("out", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def to_u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, ((np.maximum(v, 0) + 0.055) / 1.055) ** 2.4)


def shrink(img, k):
    """Premultiplied k x k box shrink of a straight-alpha float RGBA image."""
    h, w, _ = img.shape
    a = img[..., 3]
    pm = (img[..., :3] * a[..., None]).reshape(h // k, k, w // k, k, 3).mean(axis=(1, 3))
    a2 = a.reshape(h // k, k, w // k, k).mean(axis=(1, 3))
    out = np.zeros((h // k, w // k, 4), dtype=np.float32)
    nz = a2 > 1e-4
    out[..., :3][nz] = pm[nz] / a2[nz][:, None]
    out[..., 3] = a2
    return out


def shifted(a, dy, dx, fill=0):
    """out[y, x] = a[y - dy, x - dx]."""
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(dy, 0) : h + min(dy, 0), max(dx, 0) : w + min(dx, 0)] = a[
        max(-dy, 0) : h + min(-dy, 0), max(-dx, 0) : w + min(-dx, 0)]
    return out


# ------------------------------------------------------------ the 2D stage ---
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
SAT = float(arg("--sat", 0.72))
CONTRAST = float(arg("--contrast", 0.65))
LIFT = float(arg("--lift", 1.0))
NO_SHADOW = "--no-shadow" in ARGV


def grade(rgb, sat=SAT, contrast=CONTRAST, lift=LIFT):
    """Low saturation, high contrast, cold shadows and faintly warm lights."""
    x = np.clip(rgb, 0, 1) ** (1.0 / lift)
    y = (x @ LUMA)[..., None]
    x = y + (x - y) * sat
    x = np.clip(x, 0, 1)
    s = x * x * (3 - 2 * x)
    x = x + (s - x) * contrast
    y = (x @ LUMA)[..., None]
    x = x + (1 - y) ** 2 * np.array([-0.010, 0.000, 0.018], dtype=np.float32) \
        + y ** 2 * np.array([0.020, 0.008, -0.016], dtype=np.float32)
    return np.clip(x, 0, 1)


def shadow_map(bx, by, rise):
    """The ground shadow the legless barrel floats over (alpha, cell px): a
    flat pool centred on the anchor, pushed a touch down-right of the key
    light; it tightens as the body rises. bx/by = body offset in model units."""
    yy, xx = np.mgrid[0:CELL, 0:CELL].astype(np.float32) + 0.5
    cx, cy = ANCHOR[0] + S_PX * bx + 1.0, ANCHOR[1] - S_PX * by + 0.6
    k = 1.0 - 2.2 * rise
    rx, ry = S_PX * 0.330 * k, S_PX * 0.330 * k * math.sin(ELEV) * 0.66
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    return 0.62 * np.clip(1.0 - d, 0, 1) ** 0.6


def oklab(rgb):
    lin = srgb_decode(np.clip(rgb.astype(np.float64), 0, 1))
    l = 0.4122214708 * lin[..., 0] + 0.5363325363 * lin[..., 1] + 0.0514459929 * lin[..., 2]
    m = 0.2119034982 * lin[..., 0] + 0.6806995451 * lin[..., 1] + 0.1073969566 * lin[..., 2]
    s = 0.0883024619 * lin[..., 0] + 0.2817188376 * lin[..., 1] + 0.6299787005 * lin[..., 2]
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     (1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s) * 1.6,
                     (0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s) * 1.6], axis=-1)


PAL_N = 32
OUTLINE_COL = unit("0a0b10")
# The palette, frozen from a full run (`--palette auto` rebuilds it and prints
# the new list). None = always rebuild.
PALETTE = ("010208 0a0b10 1f0f10 11141e 35171b 191f2e 232226 1e2748 492125 382e25 2e303a 263361 453f3e 33416f "
           "3f434f 4f422b 534d4c 505562 63563c 616570 756746 87744b 717682 818898 908987 a7935f 979fae aba39f "
           "b3bac6 c9beb3 d1d6df edf1f4").split()  # frozen from the full run; `--palette auto` rebuilds it


def build_palette(samples):
    """<= 32 colours for the whole unit. Weighted k-means in (chroma-boosted)
    OKLab over every solid pixel of every frame; deterministic. One slot is
    the outline / shadow black."""
    q = np.minimum((samples * 63 + 0.5).astype(np.int64), 63)
    key = (q[:, 0] << 12) | (q[:, 1] << 6) | q[:, 2]
    uniq, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    sums = np.zeros((len(uniq), 3))
    np.add.at(sums, inv, samples)
    cols = sums / cnt[:, None]
    lab = oklab(cols)
    w = cnt.astype(np.float64) ** 0.55  # rare colours (brass, glints, the crest) keep a voice
    k = min(PAL_N - 1, len(cols))
    idx = [int(np.argmax(w))]
    d = ((lab - lab[idx[0]]) ** 2).sum(1)
    for _ in range(k - 1):
        i = int(np.argmax(d * cnt ** 0.12))
        idx.append(i)
        d = np.minimum(d, ((lab - lab[i]) ** 2).sum(1))
    C = lab[idx].copy()
    for _ in range(30):
        a = ((lab[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            msk = a == j
            if msk.any():
                C[j] = (lab[msk] * w[msk, None]).sum(0) / w[msk].sum()
    a = ((lab[:, None, :] - C[None]) ** 2).sum(2).argmin(1)
    pal = []
    for j in range(k):
        msk = a == j
        if msk.any():
            pal.append((cols[msk] * cnt[msk, None]).sum(0) / cnt[msk].sum())
    pal = np.array(pal + [OUTLINE_COL], dtype=np.float64)
    pal = np.round(pal * 255) / 255
    pal = np.unique(pal, axis=0)
    return pal[np.argsort(pal @ LUMA.astype(np.float64))].astype(np.float32)


# ---- flicker control (grim-final's): a pixel keeps the coverage and the
# palette colour it had last frame unless the picture under it really moved
A_CUT = float(arg("--a-cut", 0.42))            # coverage threshold for a solid pixel
A_HYST = float(arg("--a-hyst", 0.07))          # ... +- this, towards what the pixel was last frame
PAL_HYST = float(arg("--pal-hyst", 0.7))       # keep last frame's colour until the new one is this much nearer
PAL_HYST_GAP = float(arg("--pal-gap", 0.11))   # ... but only between neighbouring colours (OKLab distance)
PAL_DEAD = float(arg("--pal-dead", 0.03))      # and keep it anyway while the pixel under it moved less than this
LINE_GAP = float(arg("--line-gap", 0.10))      # depth step (model units) that draws an overlap line
LINE_K = float(arg("--line-k", 0.50))          # the overlap line: the farther pixel, this much darker
LINES = LINE_K < 0.999
PAIR_OFF = np.zeros((len(LIMBS), len(LIMBS)), dtype=bool)   # things that touch get no line
for _a, _b in (("arm_shield", "shield"), ("arm_sword", "sword"), ("torso", "cloak"), ("torso", "head"),
               ("head", "plume"), ("torso", "arm_sword"), ("torso", "arm_shield")):
    PAIR_OFF[LIMBS.index(_a), LIMBS.index(_b)] = PAIR_OFF[LIMBS.index(_b), LIMBS.index(_a)] = True
PAIR_OFF[LIMBS.index("cloak"), :] = True       # no lines drawn ON the cloak: it is near-black already
PAIR_OFF[LIMBS.index("plume"), :] = True


def quantise(rgb, mask, pal, prev=None, held=None):
    """Nearest palette colour (chroma-boosted OKLab) for the pixels in `mask`;
    -1 elsewhere. With `prev` (last frame's indices) a pixel keeps the colour
    it had (a) while what is under it has moved less than PAL_DEAD since that
    colour was chosen (`held` = the rgb it was chosen for), and (b) unless
    the new colour is clearly nearer. -> (indices, the rgb each was chosen for)."""
    out = np.full(mask.shape, -1, dtype=np.int64)
    ref = rgb.copy()
    if not mask.any():
        return out, ref
    L = oklab(rgb[mask])
    P = oklab(pal)
    Dm = np.sqrt(((L[:, None, :] - P[None]) ** 2).sum(2))
    best = Dm.argmin(1)
    if prev is not None and (PAL_HYST > 0 or PAL_DEAD > 0):
        pv = prev[mask]
        pc = np.maximum(pv, 0)
        rows = np.arange(len(pv))
        gap = np.sqrt(((P[pc] - P[best]) ** 2).sum(1))
        keep = (pv >= 0) & (gap < PAL_HYST_GAP) & (Dm[rows, pc] - Dm[rows, best] < PAL_HYST * gap)
        if held is not None and PAL_DEAD > 0:
            same = (pv >= 0) & (np.abs(rgb[mask] - held[mask]).max(-1) < PAL_DEAD)
            keep |= same
            ref[mask] = np.where(same[:, None], held[mask], rgb[mask])
        best = np.where(keep, pc, best)
    out[mask] = best
    return out, ref


def solid_mask(alpha, prev=None):
    """Hard alpha. With `prev`, an edge pixel needs a little more (or less)
    coverage to switch on (or off) than to stay as it was."""
    if prev is None or A_HYST <= 0:
        return alpha >= A_CUT
    return np.where(prev, alpha >= A_CUT - A_HYST, alpha >= A_CUT + A_HYST)


def overlap_lines(limb, dep, solid, was=None):
    """Inner lines from depth: a pixel whose neighbour belongs to ANOTHER limb
    and is clearly nearer the camera. `was` (last frame's lines) lowers the
    threshold so a line holds."""
    line = np.zeros(solid.shape, dtype=bool)
    thr = LINE_GAP if was is None else np.where(was, LINE_GAP * 0.6, LINE_GAP)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nl, nd = shifted(limb, dy, dx, 0), shifted(dep, dy, dx, 99.0)
        line |= (limb > 0) & (nl > 0) & (nl != limb) & ~PAIR_OFF[limb, nl] & (dep - nd > thr)
    return line & solid


PIX_SHARP = float(arg("--pix-sharp", 0.5))
PIX_SMOOTH_N = int(arg("--pix-smooth", 2))
PIX_SIGMA = float(arg("--pix-sigma", 0.075))


def pixel_prep(cell, solid):
    """Graded float cell + its solid mask -> rgb ready for the palette: local
    contrast, then the plates' mottling flattened into clean clusters."""
    rgb = cell[..., :3].astype(np.float32)
    w = solid.astype(np.float32)
    acc, wsum = np.zeros_like(rgb), np.zeros_like(w)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            acc += shifted(rgb * w[..., None], dy, dx)
            wsum += shifted(w, dy, dx)
    blur = acc / np.maximum(wsum, 1e-6)[..., None]
    rgb = np.clip(rgb + PIX_SHARP * (rgb - blur), 0, 1)
    for _ in range(PIX_SMOOTH_N):  # a small bilateral: real edges stay
        sig = PIX_SIGMA * (0.30 + 1.7 * (rgb @ LUMA))  # tighter in the darks: keep the cloak's folds
        acc, wsum = np.zeros_like(rgb), np.zeros_like(w)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q = shifted(rgb, dy, dx)
                k = shifted(w, dy, dx) * np.exp(-((q - rgb) ** 2).sum(-1) / (2 * sig ** 2))
                acc += q * k[..., None]
                wsum += k
        rgb = acc / np.maximum(wsum, 1e-6)[..., None]
    y = (rgb @ LUMA)[..., None]
    return np.clip(y + (rgb - y) * 1.12, 0, 1)


def pixelize(rgb, solid, pal, shadow_a, state=None, line=None):
    """-> (uint8 RGBA cell: palette colours only, alpha 0 or 255; state for
    the next frame; mask of the figure and its outline)."""
    lum = pal @ LUMA
    if line is not None and line.any():
        rgb = rgb.copy()
        rgb[line] *= LINE_K
    idx, held = quantise(rgb, solid, pal, None if state is None else state["idx"],
                         None if state is None else state["held"])
    # cluster clean-up: a lone pixel that matches none of its neighbours takes
    # the commonest neighbour colour, unless it is a glint (brighter than all)
    for _ in range(2):
        nbr = np.stack([shifted(idx, dy, dx, -1) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0)
        nsolid = np.stack([shifted(solid, dy, dx, False) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0)
        lone = solid & (nsolid.sum(0) >= 3) & ((nbr != idx[None]) | ~nsolid).all(0)
        nl = np.where(nsolid, lum[np.clip(nbr, 0, len(pal) - 1)], -1.0)
        glint = lum[idx] > nl.max(0) + 0.10
        ys, xs = np.nonzero(lone & ~glint)
        for y, x in zip(ys, xs):
            c = [int(nbr[k, y, x]) for k in range(4) if nsolid[k, y, x]]
            best = max(set(c), key=lambda v: (c.count(v), -abs(float(lum[v] - lum[idx[y, x]]))))
            idx[y, x] = best
    out = np.zeros(rgb.shape[:2] + (4,), dtype=np.float32)
    out[..., :3][solid] = pal[idx[solid]]
    out[..., 3][solid] = 1.0
    # selective outline, outside the silhouette: black where the form turns
    # away from the light (below / right), a dark tone of the neighbouring
    # colour where the light catches the edge (above / left)
    up, down = shifted(solid, 1, 0, False), shifted(solid, -1, 0, False)  # solid above / below
    left, right = shifted(solid, 0, 1, False), shifted(solid, 0, -1, False)
    ring_px = ~solid & (up | down | left | right)
    lit = ring_px & (down | right) & ~(up | left)
    acc, n = np.zeros_like(rgb), np.zeros(rgb.shape[:2], dtype=np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        s = shifted(solid, dy, dx, False)
        acc += shifted(out[..., :3], dy, dx) * s[..., None]
        n += s
    tone = acc / np.maximum(n, 1)[..., None] * 0.42
    oi = len(pal) - 1 - int(np.argmin(((pal[::-1] - OUTLINE_COL) ** 2).sum(1)))
    ring, ring_held = quantise(tone, lit, pal, None if state is None else state["ring"],
                               None if state is None else state["ring_held"])
    ring_col = np.where(lit[..., None], pal[np.maximum(ring, 0)], pal[oi])
    # dithered ground shadow: solid core, checkerboard fringe
    yy, xx = np.mgrid[0:CELL, 0:CELL]
    sh = (shadow_a > 0.36) | ((shadow_a > 0.15) & ((xx + yy) % 2 == 0))
    sh &= ~solid & ~ring_px
    out[..., :3][sh] = pal[oi]
    out[..., 3][sh] = 1.0
    out[..., :3][ring_px] = ring_col[ring_px]
    out[..., 3][ring_px] = 1.0
    new_state = dict(solid=solid, idx=idx, held=held, ring=ring, ring_held=ring_held, line=line)
    return to_u8(out), new_state, solid | ring_px


def flicker(frames_u8, refs, loop=True):
    """Per frame step: pixels that changed, and pixels that changed although
    the picture under them is still (the graded render at cell size moved by
    less than 2.5/255 there and in all eight neighbours) or barely moved (8)."""
    n = len(frames_u8)
    pairs = [(t, (t + 1) % n) for t in range(n if loop else n - 1)]
    changed, unjust = 0, [0, 0]
    for a, b in pairs:
        d = np.any(frames_u8[a] != frames_u8[b], axis=-1)
        changed += int(d.sum())
        ra, rb = refs[a].astype(np.float32).copy(), refs[b].astype(np.float32).copy()
        ra[..., :3] *= ra[..., 3:4]
        rb[..., :3] *= rb[..., 3:4]
        for i, lim in enumerate((2.5, 8.0)):
            still = np.abs(ra - rb).max(-1) < lim / 255.0
            p = np.pad(~still, 1)
            near = np.zeros_like(still)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    near |= p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
            unjust[i] += int((d & ~near).sum())
    return changed / len(pairs), unjust[0] / len(pairs), unjust[1] / len(pairs)


def flicker_table(pix, ref, dirs, anims):
    res = {}
    print("[flicker] pixels changed per frame step / of those over a STILL picture (< 2.5/255) "
          "/ over a picture that BARELY moved (< 8/255)")
    for a in anims:
        row, tot = [], np.zeros(3)
        for d in dirs:
            c, u, v = flicker([pix[(d, a, f)] for f in range(FRAMES)], [ref[(d, a, f)] for f in range(FRAMES)],
                              a != "attack")
            row.append(f"{d} {c:4.0f}/{u:4.1f}/{v:3.0f}")
            tot += (c, u, v)
        res[a] = tuple(tot / max(len(dirs), 1))
        print(f"[flicker]   {a:6s} " + "  ".join(row) + f"  | mean {res[a][0]:.0f}/{res[a][1]:.1f}/{res[a][2]:.0f}")
    return res


# -------------------------------------------------------------------- render --
TMP = os.path.join(OUT, "_render.png")
root = J["root"]
VIEWS = os.path.join(OUT, "_views")


def all_bounds():
    """Screen bounds (cell px) of every visible mesh in the current pose."""
    bpy.context.view_layer.update()
    xs, ys = [], []
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render:
            continue
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        M = np.array(o.matrix_world)
        wpts = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        xs += [ANCHOR[0] + S_PX * wpts[:, 0].min(), ANCHOR[0] + S_PX * wpts[:, 0].max()]
        up = wpts @ np.array(CAM_UP)
        ys += [ANCHOR[1] - S_PX * up.max(), ANCHOR[1] - S_PX * up.min()]
    return min(xs), min(ys), max(xs), max(ys)


SCAN_SUB = 2  # rays per sprite pixel, each way
_X = Vector((1.0, 0.0, 0.0))


def scan():
    """Which limb each cell pixel shows and how far away it is, by casting
    rays through the cell (engine independent, no render pass).
    -> (limb uint8, depth float32 in model units; 0 / 99 = nothing)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    n = CELL * SCAN_SUB
    step = CELL / n
    x0, y0, x1, y1 = all_bounds()
    ix0, ix1 = max(0, int(x0 / step) - 1), min(n, int(x1 / step) + 2)
    iy0, iy1 = max(0, int(y0 / step) - 1), min(n, int(y1 / step) + 2)
    limb = np.zeros((n, n), dtype=np.uint8)
    dep = np.full((n, n), 99.0, dtype=np.float32)
    back = -VIEW
    cast = scene.ray_cast
    for iy in range(iy0, iy1):
        base = CAM_UP * ((ANCHOR[1] - (iy + 0.5) * step) / S_PX) + VIEW * 6.0
        for ix in range(ix0, ix1):
            hit, loc, _n, _i, ob, _m = cast(dg, base + _X * (((ix + 0.5) * step - ANCHOR[0]) / S_PX), back)
            if hit:
                limb[iy, ix] = OBJ_LIMB.get(ob.name, 0)
                dep[iy, ix] = 6.0 - loc.dot(VIEW)
    k = SCAN_SUB
    lb = limb.reshape(CELL, k, CELL, k).transpose(0, 2, 1, 3).reshape(CELL, CELL, k * k)
    dp = dep.reshape(CELL, k, CELL, k).transpose(0, 2, 1, 3).reshape(CELL, CELL, k * k)
    counts = np.stack([(lb == i).sum(-1) for i in range(1, len(LIMBS))], -1)
    win = counts.argmax(-1) + 1
    win = np.where(counts.max(-1) > 0, win, 0).astype(np.uint8)
    sel = (lb == win[..., None]) & (win[..., None] > 0)
    d = np.where(sel.any(-1), (dp * sel).sum(-1) / np.maximum(sel.sum(-1), 1), 99.0).astype(np.float32)
    return win, d


def set_plume(on):
    for o in PLUME_OBJS:
        o.hide_render = not on
        o.hide_viewport = not on


if PROBE:
    low = (99.0, "")
    for name, deg in DIRS:
        root.rotation_euler = (0, 0, math.radians(deg))
        set_view(name)
        for anim in ANIMS:
            row, sides = [], [99.0] * 4
            for f in range(FRAMES):
                pose(anim, f)
                x0, y0, x1, y1 = all_bounds()
                sides = [min(a, b) for a, b in zip(sides, (x0, y0, CELL - x1, CELL - y1))]
                side = min((x0, "L"), (y0, "T"), (CELL - x1, "R"), (CELL - y1, "B"))
                row.append(f"{side[0]:5.1f}{side[1]}{'!' if side[0] < 2.5 else ' '}")
                low = min(low, (side[0], f"{name} {anim} {f} {side[1]}"))
            print(f"[probe] {name:>2} {anim:>6} margin: " + " ".join(row)
                  + "   | L %.0f T %.0f R %.0f B %.0f" % tuple(sides))
    print(f"[probe] smallest margin {low[0]:.1f} px at {low[1]} (the outline takes one more); scale {S_PX:.2f} px/unit")
    sys.exit(0)

frames = {}  # (dir, anim, f) -> pix float16 RGBA ungraded, body (bx, by, bz), limb, dep
if POST_ONLY:
    z = np.load(CACHE, allow_pickle=True)
    for kname in z["keys"]:
        d, a, f = str(kname).split("|")
        frames[(d, a, int(f))] = dict(pix=z["pix_" + kname], body=z["body_" + kname], limb=z["limb_" + kname],
                                      dep=z["dep_" + kname])
    print(f"[stout] loaded {len(frames)} cached frames")
else:
    todo = []
    for name, deg in DIRS:
        for anim in (["idle"] if QUICK else ANIMS):
            for f in ([0] if QUICK else range(FRAMES)):
                todo.append((name, deg, anim, f))
        todo.append((name, deg, "alt", 0))  # the same still without the crest
    os.makedirs(VIEWS, exist_ok=True)
    for n, (name, deg, anim, f) in enumerate(todo):
        root.rotation_euler = (0, 0, math.radians(deg))
        set_view(name)
        set_plume(anim != "alt")
        pose("idle" if anim == "alt" else anim, f)
        limb, dep = scan()
        r.filepath = TMP
        bpy.ops.render.render(write_still=True)
        img = load_rgba(TMP)
        if f == 0 and anim in ("idle", "alt"):  # the raw render, to judge the model itself
            bgc = unit(BG_DARK)
            save_rgba(os.path.join(VIEWS, f"hi_{name}{'_alt' if anim == 'alt' else ''}.png"),
                      to_u8(np.concatenate([img[..., :3] * img[..., 3:4] + bgc * (1 - img[..., 3:4]),
                                            np.ones(img.shape[:2] + (1,), np.float32)], -1)))
        frames[(name, anim, f)] = dict(pix=shrink(img, SS).astype(np.float16),
                                       body=np.array([_LAST["bx"], _LAST["by"], _LAST["bz"]], dtype=np.float32),
                                       limb=limb, dep=dep)
        if n == 0 or (n + 1) % 25 == 0:
            print(f"[stout] rendered {n + 1}/{len(todo)}  ({time.time() - T0:.0f}s)", flush=True)
    set_plume(True)
    if os.path.exists(TMP):
        os.remove(TMP)
    if not PARTIAL:
        keys = [f"{d}|{a}|{f}" for (d, a, f) in frames]
        blob = {"keys": np.array(keys)}
        for kname, v in zip(keys, frames.values()):
            for part_ in ("pix", "body", "limb", "dep"):
                blob[part_ + "_" + kname] = v[part_]
        np.savez_compressed(CACHE, **blob)
RENDER_S = time.time() - T0

# ---- 2D stage: grade, shadow, palette, pixelize
MARGIN = {"figure": (999, ""), "figure+shadow": (999, "")}


def note_margin(kind, mask, label):
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return 999
    h, w = mask.shape
    m = min((int(xs.min()), "left"), (int(ys.min()), "top"), (w - 1 - int(xs.max()), "right"),
            (h - 1 - int(ys.max()), "bottom"))
    if m[0] < MARGIN[kind][0]:
        MARGIN[kind] = (m[0], f"{label} {m[1]}")
    return m[0]


pixel, refs, graded, shadows = {}, {}, {}, {}
for key, fr in frames.items():
    p = fr["pix"].astype(np.float32)
    p[..., :3] = grade(p[..., :3])
    graded[key] = p
    bx, by, bz = (float(v) for v in fr["body"])
    # the body offset is in the knight's frame: turn it to the screen's
    deg = dict(ALL_DIRS)[key[0]]
    v = Matrix.Rotation(math.radians(deg), 3, "Z") @ Vector((bx, by, 0.0))
    shadows[key] = np.zeros((CELL, CELL), np.float32) if NO_SHADOW else shadow_map(v.x, v.dot(CAM_UP), bz)
    a = np.maximum(p[..., 3], shadows[key] * (1 - p[..., 3]))
    refs[key] = np.concatenate([p[..., :3] * p[..., 3:4], a[..., None]], -1)  # "the picture underneath"

if PALETTE is not None and arg("--palette", "fixed") == "fixed":
    PAL = np.array([hex_rgb(h) for h in PALETTE], dtype=np.float32) / 255.0
    print(f"[stout] palette: the fixed {len(PAL)} colours")
else:
    samples = []
    for key, p in graded.items():
        solid = solid_mask(p[..., 3])
        samples.append(pixel_prep(p, solid)[solid])
    PAL = build_palette(np.concatenate(samples, axis=0))
    print(f"[stout] palette: {len(PAL)} colours built from this run")
    print("[stout] palette hex: " + " ".join("%02x%02x%02x" % tuple(int(round(v * 255)) for v in c) for c in PAL))

dirs_done = [d for d, _ in ALL_DIRS if any(k[0] == d for k in frames)]
anims_done = [a for a in ANIMS if all((d, a, f) in frames for d in dirs_done for f in range(FRAMES))]
for d in dirs_done:
    for a in ("idle", "walk", "attack", "alt"):
        fs = [f for f in range(FRAMES) if (d, a, f) in frames]
        if not fs:
            continue
        loop = a in ("idle", "walk") and len(fs) == FRAMES
        state = None
        for _pass in range(2 if loop else 1):   # a loop's first frame is seeded by its last
            for f in fs:
                key = (d, a, f)
                p = graded[key]
                solid = solid_mask(p[..., 3], None if state is None else state["solid"])
                rgb = pixel_prep(p, solid)
                line = None
                if LINES:
                    line = overlap_lines(frames[key]["limb"], frames[key]["dep"], solid,
                                         None if state is None else state["line"])
                img, st, fig = pixelize(rgb, solid, PAL, shadows[key], state, line)
                state = st
                pixel[key] = img
                if _pass == (1 if loop else 0):
                    note_margin("figure", fig, f"{d} {a} {f}")
                    note_margin("figure+shadow", img[..., 3] > 0, f"{d} {a} {f}")
used = np.unique(np.concatenate([v[v[..., 3] > 0][:, :3] for v in pixel.values()], 0), axis=0)
alphas = np.unique(np.concatenate([v[..., 3].ravel() for v in pixel.values()]))
print(f"[stout] cells use {len(used)} colours (limit 32); alpha values {sorted(int(a) for a in alphas)}")
for kind, (m, where) in MARGIN.items():
    print(f"[stout] smallest cell margin, {kind}: {m} px ({where})")
# the body's height: rows from the ground row up to the top of the helm's outline
for d in dirs_done:
    if (d, "alt", 0) in frames:
        head = frames[(d, "alt", 0)]["limb"] == LIMBS.index("head")
        fig = pixel[(d, "alt", 0)][..., 3] > 0
        top_helm = int(np.nonzero(head.any(1))[0].min()) - 1
        body = pixel[(d, "alt", 0)].copy()
        ys = np.nonzero((frames[(d, "alt", 0)]["limb"] > 0).any(1))[0]
        print(f"[stout] {d:>2}: helm outline top row {top_helm} -> body {GROUND_ROW - top_helm + 1} px above the ground row; "
              f"lowest body row {int(ys.max()) + 1}; figure rows {int(np.nonzero(fig.any(1))[0].min())}.."
              f"{int(np.nonzero(fig.any(1))[0].max())}, columns {int(np.nonzero(fig.any(0))[0].min())}.."
              f"{int(np.nonzero(fig.any(0))[0].max())}")
if anims_done:
    flicker_table(pixel, refs, dirs_done, anims_done)


# ---- write strips and stills (and the mirrored directions)
def flat(img_u8, bg_hex):
    a = img_u8[..., 3:4].astype(np.float32) / 255.0
    return (img_u8[..., :3].astype(np.float32) / 255.0) * a + unit(bg_hex) * (1 - a)


def enlarge(rgb, k):
    return np.repeat(np.repeat(rgb, k, axis=0), k, axis=1)


def save_rgb(path, rgb):
    save_rgba(path, to_u8(np.concatenate([rgb, np.ones(rgb.shape[:2] + (1,), np.float32)], -1)))


os.makedirs(os.path.join(OUT, "alt"), exist_ok=True)
for d in dirs_done:
    outs = {d: lambda im: im}
    for west, east in MIRROR.items():
        if east == d:
            outs[west] = np.fliplr
    for dn, fn in outs.items():
        if (d, "idle", 0) in pixel:
            save_rgba(os.path.join(OUT, f"knight_{dn}.png"), fn(pixel[(d, "idle", 0)]))
        if (d, "alt", 0) in pixel:
            save_rgba(os.path.join(OUT, "alt", f"knight_{dn}_noplume.png"), fn(pixel[(d, "alt", 0)]))
        for a in anims_done:
            strip = np.concatenate([fn(pixel[(d, a, f)]) for f in range(FRAMES)], axis=1)
            save_rgba(os.path.join(OUT, f"knight_{dn}_{a}.png"), strip)

# ---- sheet.png: the five stills, 4x, hard edges; under them the same without the crest
K = 4
if all((d, "idle", 0) in pixel for d in dirs_done):
    rows = [np.concatenate([enlarge(flat(pixel[(d, "idle", 0)], BG_DARK), K) for d in dirs_done], 1)]
    if all((d, "alt", 0) in pixel for d in dirs_done):
        rows.append(np.concatenate([enlarge(flat(pixel[(d, "alt", 0)], BG_DARK), K) for d in dirs_done], 1))
    save_rgb(os.path.join(OUT, "sheet.png"), np.concatenate(rows, 0))

# ---- compare.png: the game's current pixel knight, this knight s, this knight se;
# on sand and on dark; all three cells share the ground row (ticks at the sides)
if os.path.exists(GAME_KNIGHT) and ("s", "idle", 0) in pixel and ("se", "idle", 0) in pixel:
    game = to_u8(load_rgba(GAME_KNIGHT))[:CELL, :CELL]
    rows = []
    for bg in (BG_SAND, BG_DARK):
        row = np.concatenate([enlarge(flat(c, bg), K) for c in (game, pixel[("s", "idle", 0)], pixel[("se", "idle", 0)])], 1)
        tick = unit(bg) * 0.72
        y = (GROUND_ROW + 1) * K
        for x0 in range(0, row.shape[1], CELL * K):
            row[y : y + 1, x0 : x0 + 3 * K] = tick
            row[y : y + 1, x0 + CELL * K - 3 * K : x0 + CELL * K] = tick
        rows.append(row)
    save_rgb(os.path.join(OUT, "compare.png"), np.concatenate(rows, 0))

sw = np.concatenate([np.tile(c, (24, 24, 1)) for c in PAL], 1)
save_rgb(os.path.join(OUT, "palette.png"), sw)
if VIEWS_ON or PARTIAL:
    os.makedirs(VIEWS, exist_ok=True)
    for d in dirs_done:
        for a in anims_done:  # frame by frame, two rows of four, 4x
            p = [enlarge(flat(pixel[(d, a, f)], BG_DARK), K) for f in range(FRAMES)]
            save_rgb(os.path.join(VIEWS, f"{a}_{d}.png"),
                     np.concatenate([np.concatenate(p[:4], 1), np.concatenate(p[4:], 1)], 0))

# ---- preview.gif (tools/blender-sprites/gif.cjs)
if not PARTIAL and "--no-gif" not in ARGV:
    gif = os.path.abspath(os.path.join(HERE, "..", "gif.cjs"))
    try:
        res = subprocess.run(["node", gif, os.path.join(OUT, "preview.gif"), f"--cell={CELL}", "--scale=3",
                              "--bg=" + BG_DARK, OUT], capture_output=True, text=True, timeout=120)
        print("[stout]", (res.stdout or res.stderr).strip())
    except Exception as ex:
        print("[stout] gif failed:", ex)

print(f"[stout] scale {S_PX:.2f} px per model unit; done in {time.time() - T0:.0f}s (render {RENDER_S:.0f}s, "
      f"engine {ENGINE}) -> {OUT}")
