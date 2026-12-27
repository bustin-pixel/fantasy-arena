"""The Lich's soul jar: what has to be broken before he stays down. Ribs of bone round dark glass, a skull for a stopper, his violet
light turning inside. Seen from the south only; it stands still.
  blender -b --factory-startup -P soul_jar.py -- [--out folder]
The painter (ray caster, palette, tones) is lich.py's own, read from there, so the two belong together.
-> out_jar/: soul_jar_s.png, soul_jar_s_idle.png (8 frames, a loop), soul_jar_corpse_s.png; cell 80, ground point (40, 72)"""
import os, sys
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "lich.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_ = os.path.abspath(A_[A_.index("--out") + 1]) if "--out" in A_ else os.path.join(ME, "out_jar")
os.makedirs(OUT_, exist_ok=True)
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def piece(a, b):
    i = src.index(a) if a else 0
    return src[i:src.index(b, i)]


head = piece(None, "# --- proportions: the mage family's body")
for a, b in (('os.makedirs(VIEWS, exist_ok=True)', ''), ("HERE = os.path.dirname(os.path.abspath(__file__))", f"HERE = {ME!r}"),
             ('    "gem_dead": ("38195d", "4f2d79", "704698", "704698"),\n', '    "gem_dead": ("38195d", "4f2d79", "704698", "704698"),\n    "glass": ("0d0b12", "17141f", "241f2e", "38195d"),\n    "shard": ("241f2e", "38195d", "704698", "704698"),\n'),
             ('    ("gem_dead", "gem_dead", 1.5, -0.05, 0.45, False),\n', '    ("gem_dead", "gem_dead", 1.5, -0.05, 0.45, False),\n    ("glass", "glass", 1.0, 0.10, 0.80, False),\n    ("shard", "shard", 1.3, 0.10, 0.72, False),\n')):
    assert head.count(a) == 1, a
    head = head.replace(a, b)
sys.argv = [sys.argv[0]]
exec(compile(head, SRC, "exec"), globals())
Z_SPLIT = piece("# the combined index space", "# -------------------------------------------------------------------- poses")
exec(compile(piece("# ------------------------------------------------------------ the ray caster --", "LINE_GAP = 0.055"), SRC, "exec"), globals())
exec(compile(piece("# ---------------------------------------------------------------- image i/o ---", "# -------------------------------------------------------------------- render --"), SRC, "exec"), globals())

G = GROUPS.index
PROFILE = [(0.070, 0.195), (0.130, 0.252), (0.225, 0.278), (0.320, 0.250), (0.395, 0.178), (0.440, 0.128)]      # the glass: height, radius
rad = lambda z: float(np.interp(z, [p[0] for p in PROFILE], [p[1] for p in PROFILE]))
SK = np.array([0.0, 0.0, 0.612])                                                                               # the stopper


def glass(top=None, seg=40):
    rows = catmull([(z, r, r, 0.0, 0.0, 2.0) for z, r in PROFILE], 3)
    if top is None:
        return loft([ring(z, rx, ry, 0, 0, 2.0, seg) for z, rx, ry, *_ in rows], (True, True))
    n = 7                                                               # broken: what still stands in the foot, its edge in teeth
    return band(lambda u, v: (rad(z_ := 0.070 + (top(u) - 0.070) * v) * math.sin(2 * math.pi * u), -rad(z_) * math.cos(2 * math.pi * u), z_), seg, n)


def rib(ang, z1=0.415, z0=0.030):
    a, pts = math.radians(ang), []
    for k in range(11):
        z = z0 + (z1 - z0) * k / 10
        r = (rad(max(z, 0.070)) + 0.016) if z < 0.33 else rad(z) + 0.020
        pts.append((r * math.sin(a), -r * math.cos(a), z))
    return sweep(pts, lambda t: 0.031 * (1.0 - 0.45 * t), seg=7, up=(math.sin(a), -math.cos(a), 0.0))


LAID = rot("z", 8.0) @ rot("y", -38.0) @ rot("x", -14.0)      # the stopper, off and on its side


def foot():
    knobs = [superellipsoid(0.105, 0.105, 0.080, 0.8, 0.8, 10, 6, (0.205 * math.sin(math.radians(a)), -0.205 * math.cos(math.radians(a)), 0.040)) for a in range(0, 360, 45)]
    return merge(tube([(0.004, 0.175, 0.175), (0.035, 0.200, 0.200), (0.080, 0.190, 0.190)], 28, 2, (True, False)), *knobs)


def skull(c):
    c = np.array(c)
    return merge(superellipsoid(0.225, 0.235, 0.185, 0.9, 0.95, 18, 10, tuple(c)), superellipsoid(0.140, 0.130, 0.110, 0.6, 0.7, 12, 6, tuple(c + (0.0, -0.045, -0.095))))


def shard(c, w, h, yaw, tilt, k):
    """A splinter of the glass: a thin, bent, three- or four-cornered flake."""
    pts = [(-0.5 * w, 0, -0.32 * h), (0.10 * w, 0, -0.5 * h), (0.5 * w, 0, -0.05 * h), (0.02 * w + 0.1 * w * math.sin(k), 0, 0.5 * h)]
    front, back = [(x, -0.010 - 0.10 * abs(x), z) for x, _, z in pts], [(x, 0.010 - 0.10 * abs(x), z) for x, _, z in pts]
    F = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [f for i in range(4) for f in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))]
    return moved((front + back, F), *c, M=rot("z", yaw) @ rot("x", tilt))


def build(broken):
    PARTS.clear()
    part("foot", foot(), "horn", group="torso", center=lambda p: (0.2 * p[0], 0.2 * p[1], 0.04))
    part("floor", tube([(0.050, 0.196, 0.196), (0.066, 0.196, 0.196)], 28, 1), "inside", group="torso", center=axis_center)      # dark, down in the foot
    if not broken:
        part("glass", glass(), "glass", group="gem", center=axis_center)
        part("ribs", merge(*[rib(a) for a in (-47, 47, -112, 112, 180)]), "horn", group="rib", center=lambda p: (0.9 * p[0], 0.9 * p[1], p[2]))
        part("band", tube([(0.418, 0.138, 0.138), (0.440, 0.158, 0.158), (0.468, 0.158, 0.158), (0.485, 0.130, 0.130)], 24, 1), "gold", group="staff", center=axis_center)
        part("skull", skull(SK), "skull", group="head")
    else:
        teeth = lambda u: 0.125 + 0.150 * abs(((u * 6.0 + 0.23) % 1.0) - 0.5) * 2 * (0.45 + 0.55 * hash1(int(u * 6.0 + 0.23)))
        part("glass", glass(teeth), "shard", group="gem", center=axis_center)
        part("ribs", merge(rib(-52, 0.235), rib(118, 0.300), rib(180, 0.190), rib(-118, 0.150)), "horn", group="rib", center=lambda p: (0.9 * p[0], 0.9 * p[1], p[2]))
        part("loose", moved(moved(rib(0, 0.330), 0.0, 0.25, -0.2), 0.330, -0.115, 0.045, M=rot("z", 25.0) @ rot("x", 84.0)), "horn", group="arm_l")
        part("band", moved(tube([(-0.034, 0.138, 0.138), (-0.012, 0.158, 0.158), (0.016, 0.158, 0.158), (0.033, 0.130, 0.130)], 24, 1, (False, False)), -0.350, 0.110, 0.050, M=rot("y", -14.0) @ rot("x", 10.0)),
             "gold", group="staff")
        part("skull", moved(skull((0, 0, 0)), -0.215, -0.265, 0.105, M=LAID), "skull", group="head")
        for k, s_ in enumerate((((0.170, -0.290, 0.022), 0.17, 0.20, 30, 78), ((0.400, 0.075, 0.030), 0.18, 0.16, -40, 70), ((0.045, -0.375, 0.018), 0.12, 0.13, -20, 82),
                                ((-0.440, -0.125, 0.020), 0.15, 0.13, 55, 80), ((0.440, -0.270, 0.018), 0.10, 0.12, 80, 80), ((-0.130, 0.350, 0.050), 0.18, 0.18, 10, 55), ((0.215, 0.310, 0.040), 0.15, 0.15, -60, 62))):
            part(f"shard{k}", shard(*s_, k), "shard", group=("foot_l", "foot_r", "leg_l", "leg_r", "hand_l", "hand_r", "collar")[k], smooth=False)
    exec(compile(Z_SPLIT, SRC, "exec"), globals())
    W = np.concatenate([p["V"] for p in PARTS])
    globals()["AY"] = BOT_ROW - 0.1 + S_PX * float((W @ UPV).min())
    return cast(W)


def paint(B, f, broken):
    solid, reg, g = B["cov"] >= 0.5, B["reg"], B["grp"]
    solid &= reg >= 0
    r = np.maximum(reg, 0)
    v = B["nrm"] @ KEY
    tone = (v > REG_T0[r]).astype(int) + (v > REG_T1[r])
    img = np.full((CELL, CELL), -1, dtype=np.int64)
    img[solid] = REG_COL[r[solid], tone[solid]]
    line = np.zeros_like(solid)
    for dy, dx in N4:
        ng, nd, ns = shifted(g, dy, dx, 0), shifted(B["dep"], dy, dx, 99.0), shifted(solid, dy, dx, False)
        line |= solid & ns & (ng != g) & (B["dep"] - nd > (0.022 if broken else 0.012))
    gl = solid & (g == G("gem")) & (reg == RI["glass"]) & ~line
    if not broken:      # his light: two strands wound round one another, a turn a loop, and the ember they turn about
        yy, xx = np.nonzero(gl)
        ph = math.pi * f / FRAMES
        ye = float(project(np.array([0.0, 0.0, 0.245]))[1]) + 3.0                 # (the glass one sees is its front: lower than its middle)
        for y, x in zip(yy, xx):
            h = (ye - (y + 0.5)) / (S_PX * math.cos(ELEV)) / 0.175               # -1 at the foot of the glass, 1 at its neck
            u = (x + 0.5 - AX) / S_PX
            best = 0
            for k in (0, 1):
                a = ph + k * math.pi + 2.5 * h
                R = 0.150 * math.sqrt(max(1.0 - (0.92 * h) ** 2, 0.0))
                d = abs(u - R * math.sin(a)) * S_PX
                near = math.cos(a)                                               # the strand passing in front, or behind
                w = (1.75 if near > 0 else 1.15) * (1.0 - 0.35 * abs(h))
                if abs(h) < 1.02 and d < w:
                    best = max(best, 4 if near > 0.35 and d < 0.62 * w else 3 if near > 0 else 2)
                elif abs(h) < 1.0 and d < w + 1.0:
                    best = max(best, 1)
            e = math.hypot(u * S_PX, h * 0.175 * S_PX * 0.80)
            if e < 1.6:
                best = 5
            elif e < 2.7:
                best = max(best, 4)
            elif e < 4.4:
                best = max(best, 2)
            if best:
                img[y, x] = (0, C_FX["halo2"], C_FX["halo"], C_FX["outer"], C_FX["mid"], C_FX["core"])[best]
        X = lambda dx, dy: (int(round(ye)) + dy, int(AX) + dx)                     # the shine on the glass: always there, always the same
        for q in (X(-6, -4), X(-6, -3), X(-7, -2), X(-7, -1)):
            if gl[q]:
                img[q] = REG_COL[RI["shard"], 2]
        lit = solid & (g == G("rib")) & ~line                                    # ... and its glow on the inner edge of the bone
        img[lit & (shifted(gl, 0, 1, False) | shifted(gl, 0, -1, False)) & (tone == 0)] = C_FX["halo"]
    img[solid & (g == G("gem")) & (reg == RI["glass"]) & grow(~solid)] = REG_COL[RI["glass"], 3]      # an edge to the dark glass on a dark floor
    img[line] = C_OUT
    # the stopper's face
    sk = solid & (reg == RI["skull"])
    if not broken:
        x0, y0 = (int(math.floor(q)) for q in project(SK + (0.0, -0.118, 0.012)))
        for j, row in enumerate(("SS..SS", "SE..ES", "..NN..", "......", ".T..T.")):
            for i, ch in enumerate(row):
                y, x = y0 - 1 + j, x0 - 3 + i
                if ch != "." and sk[y, x]:
                    img[y, x] = {"S": C_SOCKET, "N": C_SOCKET, "E": C_FX["outer"], "T": REG_COL[RI["skull"], 0]}[ch]
    else:
        for o, big_ in (((0.048, -0.112, 0.010), 1), ((-0.048, -0.112, 0.010), 1), ((0.0, -0.118, -0.048), 0)):
            ex, ey = project(LAID @ np.array(o) + (-0.215, -0.265, 0.105))
            for dx in (0, 1):
                for dy in (0, 1) if big_ else (0,):
                    y, x = int(math.floor(ey - 0.5)) + dy, int(math.floor(ex - 0.5)) + dx
                    if sk[y, x]:
                        img[y, x] = C_SOCKET
    img[~solid & grow(solid)] = C_OUT
    return img


B0_ = build(False)
frames = [paint(B0_, f, False) for f in range(FRAMES)]
save_rgba(os.path.join(OUT_, "soul_jar_s.png"), to_rgba(frames[0]))
save_rgba(os.path.join(OUT_, "soul_jar_s_idle.png"), np.concatenate([to_rgba(c) for c in frames], 1))
dead = paint(build(True), 0, True)
save_rgba(os.path.join(OUT_, "soul_jar_corpse_s.png"), to_rgba(dead))
for name, c in (("standing", frames[0]), ("broken", dead)):
    ys, xs = np.nonzero(c >= 0)
    print(f"[soul_jar] {name}: {xs.max() - xs.min() + 1} x {ys.max() - ys.min() + 1} px, cols {xs.min()}..{xs.max()}, rows {ys.min()}..{ys.max()}")
