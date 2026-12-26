"""The loading screen (gate: in the game, src/boot/gate.ts, packed by pack.cjs) and three more that were drawn once and not built. Each picture comes in layers, because the loading itself moves them.
RUN  bash render.sh <scene> <layer> [x0 width y0 y1]     -> out/<scene>_<layer>.png  """
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "keep"))
from keng import *
import rooms
from kwide import brazier
from archivist import *          # (its floor, bricks and props are the keep's own)
from keng import floor, bricks, planks
from gob import goblin
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
L, X1 = -320, 320
nub = lambda R, a, w: np.abs(np.mod(R[:, 2], a) - a / 2) < w


def lit(sc, *ls):
    for l in ls: sc.lamp(*l)


def keep_only(sc, groups):
    """this layer alone, still lit and shaded by the lamps of the whole"""
    sc.parts = [p for p in sc.parts if p["grp"].startswith(groups)]; return True


# ============================================================ 1  the gate ===
GW, GS = 58, 148                                                                              # half the opening, and where its curve starts
def gate(sc, layer):
    sc.R0 = 300; sc.amb, sc.key_i = .13, .36; sc.key = unit((-.50, -.62, .60)); WT = 244; WZ = 210
    night(sc, 330, moon=(70, -4, 8), hills=())
    arch(sc, 0, 18, L - 12, X1 + 12, 0, WT, 0, GW, GS, bricks(9.4, 17, seed=8), trim=9, step=2.0)
    for z0, z1, d in ((222, 225, 2.2), (225, 228.5, 3.4)): sc.add(box(L - 9, X1 + 9, -d, 0, z0, z1), "stone", "wall", f"course{z0}", False, bricks(12, 24, seed=z0, rough=.6), boost=.05, line=.6)
    for i in range(-17, 18): sc.add(box(i * 20 - 6.6, i * 20 + 6.6, -1, 7, WT, WT + 13), "stone", "merlons", f"m{i}", False, bricks(6.6, 13, seed=40 + i, rough=.7), ink=True, line=.6)
    sc.add(box(L - 9, X1 + 9, -2, 7, WT - 3.4, WT), "stone", "merlons", "cope", False, bricks(12, 21, seed=77, rough=.6), ink=True, boost=.05, line=.6)
    # the wheels the weights hang from, on beams out of the wall
    for sx in (-1, 1):
        x = sx * 82; sc.add(box(x - 3, x + 3, -20, 0, WZ + 5, WZ + 11), "wood", f"beam{sx}", "beam", False, planks(20, "x", "y", 3, 1, "wood", 40, False), ink=True, boost=.08)
        sc.add(ring((x, -15, WZ), 7.4, 1.7, "y", 24), "iron", f"beam{sx}", "wheel", ink=True, boost=.12); sc.add(ball(x, -17, WZ, 2.4, 1.6, 2.4), "brass", f"beam{sx}", "hub", ink=True, boost=.1)
        for a in (0, 60, 120): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); sc.add(tube([(x - 6.6 * c, -15, WZ - 6.6 * s), (x + 6.6 * c, -15, WZ + 6.6 * s)], .8, 6, bend=False), "iron", f"beam{sx}", f"spoke{a}", ink=True, line=.4)
    # towers and banners, for a wide window
    tower(sc, -206, -14, 38, 0, 292, 21, "towL", slit=(-206, 206), flag=("navy", 1)); tower(sc, 206, -14, 38, 0, 286, 37, "towR", slit=(206, 206), flag=("scarlet", -1))
    for x, m in ((-140, "navy"), (140, "scarlet"), (-282, "navy"), (282, "scarlet")): hang(sc, x - 15, x + 15, -4, 128, 196, m, f"ban{x}", lambda f, x=x: decal(STAR2, x - 8.5, 180, dict(G=("gold", .06), g=("gold", -.16)), f), tail=10, folds=1.4, seed=x)
    # ---- inside: the gatehouse's own dark arch, and beyond it the hub (hub() below, laid in by pack.cjs where "hubmask" is)
    arch(sc, 30, 8, -72, 72, 0, 224, 0, 53, 125, bricks(9.4, 16, seed=33), trim=5, step=2.0, grp="in"); floor(sc, -66, 66, 18, 39, 0, bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9), name="infloor")
    for p in sc.parts:
        if p["grp"] == "in": p["boost"] -= .16
    sc.add(([(-70, 38.5, -4), (70, 38.5, -4), (70, 38.5, 226), (-70, 38.5, 226)], [(0, 1, 2), (0, 2, 3)]), "hole", "hub", "hub", False, cast=False)
    flags = bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)
    # ---- the yard
    floor(sc, L - 12, X1 + 12, -330, 18, 0, flags)
    lit(sc, ((0, 215, 60), 1.5, 60), ((0, 120, 90), .95, 60), ((0, 40, 60), .55, 46), ((-84, -118, 40), 1.2, 74), ((84, -118, 40), 1.2, 74), ((-262, -60, 60), .9, 60), ((262, -60, 60), .9, 60), ((0, -150, 80), .34, 120, True, False))
    if layer == "hubmask": return lambda sc: np.array([p["grp"] == "hub" for p in sc.parts] + [False])[sc.idx[0]]
    if layer == "veil": sc.add(([(-90, 6, -4), (90, 6, -4), (90, 6, 226), (-90, 6, 226)], [(0, 1, 2), (0, 2, 3)]), "hole", "veil", "veil", False, cast=False); return lambda sc: np.array([p["grp"] == "veil" for p in sc.parts] + [False])[sc.idx[0]]
    if layer == "port":
        sc.parts = []; top = 224; rust = lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 2] / 4) * 3.3 + np.floor(R[:, 0] / 14)) > .84, -.12, 0) + (h1(np.floor(R[:, 2] / 9) + np.floor(R[:, 0] / 14) * 5) - .5) * .06)
        for i in range(-4, 5): x = i * 13.6; sc.add(box(x - 2.1, x + 2.1, 4, 8, 7, top), "lead", "port", f"v{i}", False, rust, ink=True, boost=.10, line=.5); sc.add(loft([(-1, .3, .3, x, 6, 2), (8, 3.0, 2.6, x, 6, 2)], 8), "lead", "port", f"tip{i}", False, ink=True, boost=.16, line=.4)
        for z in range(24, top, 27): sc.add(box(-61, 61, 2.6, 6, z, z + 5), "lead", "port", f"h{z}", False, lambda R, N, P: dict(add=np.where(np.hypot(np.mod(R[:, 0] + 6.8, 13.6) - 6.8, (np.mod(R[:, 2] - 24, 27) - 2.5)) < 1.3, .3, np.where(np.mod(R[:, 2] - 24, 27) > 4, .06, 0))), ink=True, boost=.08, line=.5)
    if layer == "weight":
        sc.parts = []; x = 0; y = -15
        chain(sc, (x, y, WZ - 4), (x, y, 10), 0, "wch", r=2.4, w=.85, mat="iron", boost=.14)
        sc.add(loft([(-24, 10, 8, x, y, 5), (-22, 11, 9, x, y, 5), (2, 9.4, 7.6, x, y, 5), (4, 8, 6.4, x, y, 5)], 28), "stone", "weight", "block", False, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 3) * 3.1 + np.floor(R[:, 2] / 3) * 7.7) > .84, -.12, 0)), ink=True, boost=.06)
        for z in (-19, -4): sc.add(loft([(z, 11.4, 9.4, x, y, 5), (z + 4, 11.0, 9.0, x, y, 5)], 28), "black", "weight", f"band{z}", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] + 20, 5) < 1.3, .26, 0)), ink=True, boost=.12, line=.4)
        sc.add(ring((x, y, 8), 3.6, 1.1, "y", 14), "iron", "weight", "eye", ink=True, boost=.15); sc.lamps = []; lit(sc, ((-4, -70, 20), 1.0, 60)); sc.amb = .2
# what stands beyond it: Home itself (../keep/home.py), half as big, with stones and boards as fine as the gate's own
HS, HROW = .5, 283 - 372 * .5                                                                 # its scale, and the gate's row that is its row 0
def hub(sc, layer):
    import home as home_, keng
    q = HS * 1.3
    def fine(*a, **k):
        f = bricks(*a, **k)
        def fn(R, N, P): d = f(R * q, N, P * 1.3); d["lp"] = d["lp"] / 1.3; return d
        return fn
    def drum(ch, bw, seed, cx, cy, r, **k):                                                    # keng's drum_lit, at this scale
        f = bricks(ch, bw, seed=seed, **k)
        def fn(R, N, P):
            d = f(R * q, N, R * q); u, z = d["lp"][:, 0] / q, d["lp"][:, 2] / q; a = u / r - math.pi / 2
            d["lp"] = np.where((np.abs(R[:, 2] - z) < ch / q)[:, None], np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a), z]) * HS, P); return d
        return fn
    keep = home_.night, home_.bricks, keng.drum_lit; home_.night, home_.bricks, keng.drum_lit = lambda s, moon: None, fine, drum
    home_.home(sc, int(layer), locked=False); home_.night, home_.bricks, keng.drum_lit = keep
    yard = fine(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)                        # the gate is a little wider than a phone's Home
    for a, b in ((-126, -102), (102, 126)): floor(sc, a, b, -246, 0, 0, yard, name=f"yard{a}")
    for p in sc.parts:
        p["V"] = p["V"] * HS; p["line"] *= HS
        if p["grp"] == "grate" and p["name"] != "rim": p["ink"] = False                        # or their outlines shut the pit
    sc.lamps = [(at * HS, i, r * HS, w, sh) for at, i, r, w, sh in sc.lamps]; sc.R0 = HROW + home_.FY * HS
    night(sc, 330, moon=(-400, 47, 9)); f = sc.parts[-1]["paint"]; sc.parts[-1]["paint"] = lambda R, N, P: f(R, N, P + np.array([0, 0, HROW / sc.ce]))
STAR = ["....G....", "....G....", "...GGG...", ".GGGgGGG.", "...GGG...", "....G....", "....G...."]
STAR2 = ["........G........", ".......GGG.......", ".......GGG.......", "..g...GGGGG...g..", "...gg.GGGGG.gg...", "....GGGGGGGGG....", "...GGGGG.GGGGG...", "GGGGGGG...GGGGGGG", "...GGGGG.GGGGG...", "....GGGGGGGGG....", "...gg.GGGGG.gg...", "..g...GGGGG...g..", ".......GGG.......", ".......GGG.......", "........G........"]


# ========================================================= 2  the descent ===
# three flights, each with its own depth: the middle one runs in front of the other two
FL = [dict(a=(-76, 292), b=(72, 186), y=(-24, 0)), dict(a=(72, 186), b=(-72, 80), y=(-50, -26)), dict(a=(-72, 80), b=(66, -26), y=(-24, 0))]
TORCH2 = [(-46, 330), (6, 294), (58, 256), (80, 236), (22, 186), (-34, 154), (-80, 134), (-28, 78), (26, 60), (80, 38)]
def descent(sc, layer):
    sc.R0 = 330; sc.amb, sc.key_i = (.085, .10) if layer != "lit" else (.10, .10); sc.key = unit((-.35, -.55, .85)); FZ = -30
    # the shaft's wall, old stone, with two great piers framing it
    sc.add(([(L - 12, 0, -120), (X1 + 12, 0, -120), (X1 + 12, 0, 420), (L - 12, 0, 420)], [(0, 1, 2), (0, 2, 3)]), "stone", "wall", "wall", False, bricks(11, 20, seed=5, rough=.8), boost=-.13)
    for sx in (-1, 1):
        for x, w, y in ((sx * 122, 17, -44), (sx * 246, 21, -52)):
            sc.add(box(x - w, x + w, y, 0, -120, 420), "stone", f"pier{x}", "pier", False, bricks(14, 22, seed=x), ink=True, boost=.02, line=.6)
            for z in (90, 250): sc.add(box(x - w - 3, x + w + 3, y - 3, 0, z, z + 7), "stone", f"pier{x}", f"band{z}", False, bricks(12, 20, seed=z), ink=True, boost=.07, line=.6)
        # between them: niches with the dead in them, chains, a lost cage
        for z in (30, 150, 262):
            x = sx * 184; wall = box(x - 26, x + 26, -4, 0, z - 6, z); sc.add(wall, "stone", f"niche{x}{z}", "sill", False, bricks(12, 18, seed=z), ink=True, boost=.08)
            sc.add(box(x - 22, x + 22, -.8, 0, z, z + 34), "hole", f"niche{x}{z}", "dark", False); sc.add(tube([(x - 23, -1, z), (x - 23, -1, z + 30), (x, -1, z + 42), (x + 23, -1, z + 30), (x + 23, -1, z)], 2.6, 7, bend=False), "stone", f"niche{x}{z}", "rim", False, ink=True, boost=.06)
            for i in range(3): skull(sc, x - 12 + i * 12, -8, z, 1.0, f"sk{x}{z}{i}")
    for x, z0, sag in ((-150, 360, 0), (158, 380, 0), (-286, 380, 0), (290, 340, 0)): chain(sc, (x, -30, 420), (x, -30, 420 - z0 * .6), sag, f"hang{x}", r=2.6, w=.9, mat="iron", boost=.10)
    # the flights: steps out of the wall, a stringer under them, a landing at each turn
    for i, f in enumerate(FL):
        (xa, za), (xb, zb), (y0, y1) = f["a"], f["b"], f["y"]; n = 14; g = f"fl{i}"; d = 1 if xb > xa else -1
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n; x0, x1 = xa + (xb - xa) * t0, xa + (xb - xa) * t1; z = za + (zb - za) * (k + 1) / n
            sc.add(box(min(x0, x1) - .4, max(x0, x1) + .4, y0, y1, z - 15, z), "stone", g, f"st{k}", False, (lambda s: lambda R, N, P: dict(mat=np.where((N[:, 2] > .6), MI["cobble"], MI["stone"]), add=np.where(N[:, 2] > .6, .26, .02) + (h1(np.floor(R[:, 0] / 6) * 3.7 + s + np.floor(R[:, 2] / 5)) - .5) * .12))(k * 7.1 + i), ink=True, line=.5, boost=.03)
        sc.add(box(min(xb, xb + d * 26), max(xb, xb + d * 26), min(y0, -50) if i < 2 else y0, y1, zb - 13, zb), "stone", g, "land", False, bricks(13, 16, seed=i + 3), ink=True, line=.5, boost=.05)
        if i == 0: sc.add(box(xa - 26, xa, y0, y1, za - 13, za), "stone", g, "land0", False, bricks(13, 16, seed=9), ink=True, line=.5, boost=.05)
    # the top door they came in by, and the one at the foot
    for x, z in ((-90, 292),): sc.add(box(x - 13, x + 13, -1.5, 0, z, z + 58), "hole", "door0", "dark", False); sc.add(tube([(x - 14, -2, z), (x - 14, -2, z + 44), (x, -2, z + 62), (x + 14, -2, z + 44), (x + 14, -2, z)], 3, 8, bend=False), "stone", "door0", "rim", False, ink=True, boost=.08)
    x, z = -40, FZ; arch_door(sc, x, z)
    floor(sc, L - 12, X1 + 12, -200, 0, FZ, bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9))
    x = 52
    if layer == "lit":
        for tx, tz in TORCH2: sc.lamp((tx, -40, tz + 10), .60, 32)
    lit(sc, ((-40, -60, 400), .55, 90, False, False), ((-150, -80, 330), .35, 90, False, False), ((180, -80, 330), .35, 90, False, False))
    if layer == "lit": lit(sc, ((-190, -70, 60), .5, 60), ((190, -70, 60), .5, 60), ((-190, -70, 200), .45, 60), ((190, -70, 200), .45, 60), ((0, -130, 20), .5, 90, True, False))
    if layer == "front": return lambda sc: np.isin(np.array([p["grp"] for p in sc.parts] + [""])[sc.idx[0]], ["fl1"])


def arch_door(sc, x, z):
    k = dict(grp="door1", ink=True); w = 19
    sc.add(tube([(x - w - 1, -2, z), (x - w - 1, -2, z + 34), (x - 11, -2, z + 48), (x, -2, z + 53), (x + 11, -2, z + 48), (x + w + 1, -2, z + 34), (x + w + 1, -2, z)], 3.4, 8, bend=False), "stone", name="rim", boost=.16, line=.6, **k)
    P = [(x - w, z), (x - w, z + 34), (x - 11, z + 46), (x, z + 50), (x + 11, z + 46), (x + w, z + 34), (x + w, z)]; sc.add(move(slab(P, 2), 0, -1.4, 0), "wood", name="leaf", smooth=False, paint=planks(6.4, "x", "z", 3, 1, "wood", 60, False), boost=.12, **k)
    for q in (12, 32): sc.add(box(x - w, x + w, -4, -2, z + q, z + q + 4), "black", name=f"bar{q}", paint=lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] - x + 40, 8) < 1.6, .34, 0)), boost=.16, line=.4, **k)
    sc.add(ring((x + 11, -5, z + 23), 3.0, .8, "y", 14), "gold", name="pull", boost=.2, **k)


# ========================================================= 3  the casting ===
def blade_in(x, z):
    """where the mould is hollow: a great sword standing on its point. z from 0 (the point) to 246 (the pommel)"""
    ax = np.abs(x); w = np.where(z < 34, z / 34.0 * 11.5, 11.5 + (z - 34) * .012); b = (ax < w) & (z >= 0) & (z < 176)
    sag = 176 + (ax / 46) ** 2 * -9; g = (ax < 47) & (z >= sag - 1) & (z < sag + 13); t = (np.hypot(ax - 46, z - 173) < 8.4); r = (ax < 5.2) & (z >= 186) & (z < 226); p = np.hypot(ax, z - 233) < 11.5; f = (ax < 4) & (z >= 240) & (z < 262)
    return b | g | t | r | p | f
def casting(sc, layer):
    sc.R0 = 330; sc.amb, sc.key_i = .10, .10; full = layer in ("full", "done")
    # back wall and the hearths each side
    arch(sc, 40, 30, L - 12, -100, -60, 420, -196, 44, 60, bricks(8, 16, seed=4, mat="brick"), mat="brick", trim=8, step=2.0, sill=20); arch(sc, 40, 30, 100, X1 + 12, -60, 420, 196, 44, 60, bricks(8, 16, seed=9, mat="brick"), mat="brick", trim=8, step=2.0, sill=20, grp="wall2")
    sc.add(([(-100, 40, -60), (100, 40, -60), (100, 40, 420), (-100, 40, 420)], [(0, 1, 2), (0, 2, 3)]), "brick", "wall", "mid", False, bricks(8, 16, seed=6, mat="brick"))
    for sx in (-1, 1):
        x = sx * 196; sc.add(box(x - 50, x + 50, 42, 72, 6, 20), "ember", f"fire{sx}", "bed", False, embers, cast=False); sc.add(box(x - 50, x + 50, 71, 72, 20, 120), "hole", f"fire{sx}", "back", False)
        pile(sc, x, 54, 20, 34, 9, 12, f"coal{sx}", seed=sx + 2); sc.lamp((x, 40, 44), 1.2, 60)
        for q in (sx * 118, sx * 274): sc.add(box(q - 9, q + 9, 24, 42, -60, 420), "stone", f"pil{q}", "pil", False, bricks(12, 18, seed=q), ink=True, boost=.02, line=.6)
        for z in (170, 176): pass
        sc.add(box(min(sx * 140, sx * 256), max(sx * 140, sx * 256), 34, 40, 172, 177), "wood", f"rack{sx}", "rail", False, planks(20, "z", "x", 3, 1, "wood", 60, False), ink=True, boost=.08)
        for i in range(5): qx = sx * (152 + i * 23); sword(sc, (qx, 32, 168), rot("y", 180), f"sw{sx}{i}", 1.9)
        chain(sc, (sx * 88, 20, 420), (sx * 88, 20, 236 - 20 * sx), 0, f"ch{sx}", r=2.6, w=.9, mat="iron", boost=.12)
        sc.add(tube([(sx * 88, 20, 236 - 20 * sx), (sx * 88, 18, 226 - 20 * sx), (sx * 88 + 5, 18, 221 - 20 * sx), (sx * 88 + 9, 18, 227 - 20 * sx)], 1.7, 8), "iron", f"ch{sx}", "hook", ink=True, boost=.14)
    # the floor and the stone the mould stands in
    floor(sc, L - 12, X1 + 12, -260, 40, -30, bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9))
    # the mould: a block of black sand in an iron frame, the sword hollowed out of it
    step = 1.0; x0, x1, z0, z1 = -62, 62, -14, 262; V, F = [], []; D = 9.0; Y = -6
    hx, hz = np.meshgrid(np.arange(x0, x1, step) + step / 2, np.arange(z0, z1, step) + step / 2, indexing="ij"); H = blade_in(hx, hz)
    def q4(a, b, c, d): o = len(V); V.extend([a, b, c, d]); F.extend([(o, o + 1, o + 2), (o, o + 2, o + 3)])
    nx, nz = H.shape; IV, IF = [], []
    for i in range(nx):
        for j in range(nz):
            a, c = x0 + i * step, z0 + j * step; b, d = a + step, c + step
            if H[i, j]: o = len(IV); IV += [(a, Y + D, c), (b, Y + D, c), (b, Y + D, d), (a, Y + D, d)]; IF += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
            else:
                q4((a, Y, c), (b, Y, c), (b, Y, d), (a, Y, d))
                for on, e in ((i + 1 < nx and H[i + 1, j], ((b, Y, c), (b, Y + D, c), (b, Y + D, d), (b, Y, d))), (i and H[i - 1, j], ((a, Y + D, c), (a, Y, c), (a, Y, d), (a, Y + D, d))), (j + 1 < nz and H[i, j + 1], ((a, Y, d), (b, Y, d), (b, Y + D, d), (a, Y + D, d))), (j and H[i, j - 1], ((a, Y + D, c), (b, Y + D, c), (b, Y, c), (a, Y, c)))):
                    if on: q4(*e)
    sand = lambda R, N, P: dict(add=(h1(np.floor(R[:, 0] / 2) * 5.3 + np.floor(R[:, 2] / 2) * 9.1) - .5) * .07 + np.where(h1(np.floor(R[:, 0]) * 3.1 + np.floor(R[:, 2]) * 7.7) > .95, .10, 0))
    sc.add((V, F), "ash", "mould", "sand", False, sand, boost=.07, line=20); sc.add((IV, IF), "ash", "hollow", "bed", False, sand, boost=-.12)
    if full:
        # its face, a little back from the sand's: molten, or steel once it has set
        fv, ff = [], []
        for i in range(nx):
            for j in range(nz):
                if H[i, j]: a, c = x0 + i * step, z0 + j * step; o = len(fv); fv += [(a, Y + 2, c), (a + step, Y + 2, c), (a + step, Y + 2, c + step), (a, Y + 2, c + step)]; ff += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
        def molten(R, N, P):
            x, z = R[:, 0], R[:, 2]; n = vnoise(x / 6 + 3, z / 9, 7) * .65 + vnoise(x / 2.6, z / 3.4, 3) * .35; return dict(add=(n - .5) * .75 + .14)
        def steel(R, N, P):
            x, z = R[:, 0], R[:, 2]; ax = np.abs(x); br = (z > 172) | (ax > 13); m = np.where(br & ~((ax < 5.2) & (z > 188) & (z < 222)), MI["brass"], np.where(br, MI["hide"], MI["steel"])); a = np.where(br, np.where((ax < 5.2) & (z > 188) & (z < 222), np.where(np.mod(z + x, 6) < 2, .16, -.02), np.where(z > 186 + 0 * z, .10, .12) - np.where(x > 20, .12, 0)), np.where(ax < 2.2, -.22, np.where(x < 0, .30, .02)))
            return dict(mat=m, add=a + .42)
        sc.add((fv, ff), "lava" if layer == "full" else "steel", "metal", "metal", False, molten if layer == "full" else steel, cast=False, line=20)
        if layer == "full":
            for z in range(10, 250, 24): sc.lamp((0, Y - 16, z), .26, 24, True, False)
            for x in (-40, 40): sc.lamp((x, Y - 16, 178), .36, 24, True, False)
            sc.lamp((0, -40, -20), .5, 50, True, False)
        else: pass
    # the frame: iron bars and corner plates, bolts
    fr = lambda R, N, P: dict(add=worn(3, .1)(R, N, P)["add"])
    for sx in (-1, 1): sc.add(box(min(sx * 62, sx * 70), max(sx * 62, sx * 70), Y - 5, Y + 14, -18, 264), "black", "frame", f"s{sx}", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 2], 30) - 15) < 1.4) & (np.abs(np.abs(R[:, 0]) - 66) < 1.4), .4, 0) + fr(R, N, P)["add"]), ink=True, boost=.14)
    for z in (-24,): sc.add(box(-74, 74, Y - 9, Y + 14, z, z + 11), "black", "frame", f"b{z}", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 0], 20) - 10) < 1.4) & (np.abs(R[:, 2] + 18.5) < 1.4), .4, 0) + fr(R, N, P)["add"]), ink=True, boost=.14)
    for sx in (-1, 1): sc.add(box(min(sx * 7, sx * 70), max(sx * 7, sx * 70), Y - 5, Y + 14, 258, 268), "black", "frame", f"t{sx}", False, fr, ink=True, boost=.14)
    sc.add(box(-80, 80, Y - 16, Y + 20, -31, -24), "stone", "foot", "foot", False, bricks(10, 20, seed=3), ink=True, boost=.05)
    # the ladle over it, tipped, on its chains
    LP = v3(37, -4, 312); TL = rot("y", -38); K = Fig(sc, LP, TL, "ladle")
    K.add(lathe(0, 0, -16, [(4, 0), (17, 3), (23, 12), (25, 32), (25.6, 33), (23, 33.4), (21, 28), (.1, 27)], 28), "black", "pot", paint=worn(5, .1), boost=.14, line=.8)
    for z in (-6, 9): K.add(lathe(0, 0, z, [(22.6 if z < 0 else 25, 0), (24.4 if z < 0 else 26.4, .6), (24.6 if z < 0 else 26.6, 3.6), (23 if z < 0 else 25, 4)], 28), "iron", f"hoop{z}", boost=.1, line=.5)
    K.add(tube([(-24, 0, 16), (-31, 0, 18.4)], lambda t: 5.4 - 2 * t, 10, bend=False), "black", "lip", boost=.18, line=.6)
    for sy in (-1, 1): sc.add(tube([(LP[0], sy * 26 - 4, LP[2] + 2), (LP[0], sy * 26 - 4, 372)], 1.8, 8, bend=False), "iron", "ladle", f"bail{sy}", ink=True, boost=.12)
    chain(sc, (LP[0], -4, 420), (LP[0], -4, 368), 0, "lch", r=2.8, w=1.0, mat="iron", boost=.14)
    pool = K.w(-6, 0, 12); sc.add(ball(LP[0] - 11, LP[1], LP[2] + 13, 19.5, 17, 1.0, 1, 28, 6), "lava", "ladle", "pool", False, lambda R, N, P: dict(add=(vnoise(R[:, 0] / 5, R[:, 1] / 5, 2) - .5) * .6), cast=False, line=9)
    lit(sc, ((8, -30, 330), .95, 44), ((0, -90, 60), .22, 120, True, False), ((-60, -80, 260), .34, 90, False, False))


# ============================================================ 4  the page ===
def page(sc, layer):
    """his desk from above (render with elev 64): a great sheet pinned open, candles, ink; the hand is its own layer"""
    sc.R0 = 236; sc.amb, sc.key_i = .12, .12; sc.key = unit((-.45, .35, .85)); row = lambda r, z=0: (sc.R0 - r - z * sc.ce) / sc.se
    if layer != "hand":
        sc.add(box(L - 14, X1 + 14, row(460), row(-40), -8, 0), "wood", "desk", "desk", False, planks(27, "y", "x", 4, 1, "wood", 150), boost=.02)
        # the sheet, and the older ones under it
        def sheet(R, N, P, seed=0.0):
            x, y = R[:, 0], R[:, 1]; n = vnoise(x / 17, y / 17, 3 + seed) * .6 + vnoise(x / 5, y / 5, 8 + seed) * .4; return dict(add=(n - .5) * .10 + np.where(h1(np.floor(x) * 3.3 + np.floor(y) * 5.1) > .985, -.16, 0))
        def leaf(cx, r0, r1, w, z, turn, nm, boost=0.0, seed=0.0):
            y0, y1 = row(r1, z), row(r0, z); V, F = [], []; n, m = 40, 44; cy = (y0 + y1) / 2
            for i in range(n + 1):
                for j in range(m + 1):
                    u, v = i / n * 2 - 1, j / m * 2 - 1; ed = (float(h1(j * 1.7 + (u > 0) * 9 + seed)) - .5) * 1.6 if abs(u) == 1 else 0; ev = (float(h1(i * 1.9 + (v > 0) * 7 + seed)) - .5) * 1.6 if abs(v) == 1 else 0; curl = max(0, abs(u) + abs(v) - 1.78) * (12 if nm == "sheet" else 0); V.append((u * w + ed, v * (y1 - y0) / 2 + ev, curl))
            for i in range(n):
                for j in range(m): a, b = i * (m + 1) + j, (i + 1) * (m + 1) + j; F += [(a, b, b + 1), (a, b + 1, a + 1)]
            sc.add(move((V, F), cx, cy, z, R=rot("z", turn)), "paper", nm, nm, True, lambda R, N, P: sheet(R, N, P, seed), V, ink=True, boost=boost, line=30)
        leaf(-14, 40, 372, 88, .4, 5, "old1", -.20, 5); leaf(16, 66, 384, 86, .8, -4, "old2", -.13, 9); leaf(0, 44, 372, 84, 2.0, 0, "sheet", .10)
        # what stands on the desk
        for x, r, h_ in ((-84, 38, 20), (-68, 26, 13), (84, 30, 17)): sc.add(lathe(x, row(r), 0, [(7, 0), (8, 1.4), (6.6, 2.6), (3, 2.8)], 18), "brass", f"dish{x}", "dish", ink=True, boost=.08); candle1(sc, x, row(r), 2, h_, f"c{x}")
        bottle(sc, 88, row(116), 0, "hex", 13, 6.6, "ink"); sc.add(ball(-90, row(392), 5, 7, 7, 6), "gold", "seal", "knob", ink=True); sc.add(lathe(-90, row(392), 0, [(7, 0), (7, 3), (3, 5)], 16), "scarlet", "seal", "wax", ink=True)
        # the rest of it, for a wide window: books, maps rolled up, bones and coins
        for i, (x, r, w, d, m, t) in enumerate(((-164, 96, 44, 58, "lea_heroes", 8), (-160, 100, 38, 50, "lea_boons", -6), (178, 84, 46, 60, "lea_overgrowth", -9), (182, 88, 38, 50, "velvet2", 5), (-268, 226, 40, 54, "cloak", 14), (262, 250, 42, 56, "lea_depths", -16))):
            z = 9 if i in (1, 3) else 0; g = box(-w, w, -d, d, 0, 9); sc.add(move(g, x, row(r), z, R=rot("z", t)), m if m in MI else "leather", f"bk{i}", "cover", False, lambda R, N, P, w=w, d=d: (lambda e: dict(mat=np.where(e, MI["gold"], -1) if False else np.where(e & (N[:, 2] > .6), MI["gold"], P[:, 0].astype(int) * 0 + MI[m if m in MI else "leather"]), add=np.where(e, -.1, worn_leather(3, .08)(R, N, P))))(np.abs(np.maximum(np.abs(R[:, 0]) - w, np.abs(R[:, 1]) - d) + 6) < 1.2), g[0], ink=True, boost=.05)
        for i, (x, r, a, ln) in enumerate(((-196, 300, 24, 74), (-206, 326, 16, 70), (206, 330, -28, 78), (284, 120, -70, 60))):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); y = row(r); sc.add(tube([(x - c * ln, y - s * ln, 7), (x + c * ln, y + s * ln, 7)], 7, 14, bend=False), "paper", f"roll{i}", "roll", True, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 4) + np.floor(R[:, 1] / 4) * 5) > .86, -.08, 0)), ink=True, boost=-.02); sc.add(tube([(x - 4 * c, y - 4 * s, 7), (x + 4 * c, y + 4 * s, 7)], 7.6, 14, bend=False), "scarlet", f"roll{i}", "tie", True, ink=True)
        skull(sc, 150, row(214), 0, 1.7, "skl"); stack(sc, -140, row(218), 0, 5, 6, "co1"); stack(sc, -124, row(230), 0, 3, 6, "co2")
        for x, r, h_ in ((-262, 60, 22), (-244, 48, 14), (268, 46, 20), (130, 348, 15)): sc.add(lathe(x, row(r), 0, [(7, 0), (8, 1.4), (6.6, 2.6), (3, 2.8)], 18), "brass", f"dish{x}", "dish", ink=True, boost=.08); candle1(sc, x, row(r), 2, h_, f"c{x}"); sc.lamp((x, row(r) - 16, 44), .8, 60)
    lit(sc, ((-76, row(40) - 14, 46), .46, 70), ((82, row(40) - 14, 44), .40, 64), ((0, row(200), 260), .50, 420, True, False))
    if layer == "hand":
        # the quill's point is at (0, 0, 2): page.js puts it where the ink is
        sc.R0 = 100; sc.lamps = []; lit(sc, ((-60, 60, 60), .8, 90), ((40, 90, 160), .5, 260, True, False)); sc.amb = .16; Hn = v3(17, -15, 9)
        sc.add(tube([(250, -400, 40), (170, -270, 40), (100, -155, 34), (52, -72, 23), (25, -27, 12)], lambda t: 34 - 21 * t + max(t - .88, 0) * 62, 20), "cloak", "sleeve", "sleeve", True, lambda R, N, P: (lambda u, v: dict(add=(vnoise(v / 5.5, u / 95, 3) - .5) * .42 + (vnoise(v / 2.6, u / 60, 8) - .5) * .14))(R[:, 0] * .52 - R[:, 1] * .85, R[:, 0] * .85 + R[:, 1] * .52), ink=True, line=1.4, boost=.02); sc.add(ball(24, -25, 12, 13, 5, 12), "hole", "sleeve", "mouth", True)
        sc.add(tube([(26, -28, 12), tuple(Hn)], 3.0, 9, bend=False), "bone", "hand", "wrist", True, ink=True); sc.add(ball(*Hn, 7.4, 7.8, 4.4), "bone", "hand", "palm", True, ink=True, boost=.04)
        tip = v3(4.6, -1.6, 9)
        for i, (a, b, c) in enumerate((((-5, 6, 2), (-10, 13, 5), (0, 0, 0)), ((-1, 8, 2), (-6, 16, 5.5), (1.6, 2.2, 1)), ((4, 7, 1), (0, 15, 4), (5.4, 3.6, -1)), ((7, 5, 0), (6, 13, 2), (9.4, 5.4, -4)))): sc.add(tube([Hn + v3(a), Hn + v3(b), tip + v3(c)], lambda t: 2.3 - .5 * t, 8), "bone", "hand", f"fg{i}", True, ink=True, line=.35, boost=.05 + .02 * (i % 2))
        q0, q1 = v3(0, 0, 1), v3(30, 34, 46); sc.add(tube([q0, q1], lambda t: .5 + .9 * min(t * 6, 1), 7, bend=False), "bone", "quill", "shaft", True, ink=True, boost=.12); u = unit(q1 - q0); Ln = np.linalg.norm(q1 - q0); side = unit(np.cross(u, sc.VIEW)); V, F = [], []
        for i in range(15): t = .40 + .66 * i / 14; w = 7.4 * math.sin(math.pi * min(max((i + .5) / 14.6, 0), 1)) ** .65; c = q0 + u * Ln * t; V += [tuple(c - side * w), tuple(c), tuple(c + side * w * .8)]
        for i in range(14):
            for k in (0, 1): a = i * 3 + k; F += [(a, a + 1, a + 4), (a, a + 4, a + 3)]
        sc.add((V, F), "scarlet", "quill", "vane", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor((R[:, 0] * .8 + R[:, 1] * .3 + R[:, 2]) * .7), 4) == 0, -.14, .06)), ink=True, boost=.08, line=.6)
def candle1(sc, x, y, z, h, grp): sc.add(lathe(x, y, z, [(3.4, 0), (3.2, h), (2.6, h + .6), (.2, h + .3)], 14), "bone", grp, "wax", True, ink=True, boost=.10); sc.add(tube([(x + 2.6, y - 2.2, z + h), (x + 3.2, y - 2.6, z + h * .45)], lambda t: 1.0 + .5 * t, 7, bend=False), "bone", grp, "drip", True, ink=True, boost=.14, line=.4)


# ---- small things that move: a torch, a brazier, a candle's flame, four pictures of each
def bits(sc, layer):
    kind, ph = layer.split("-"); ph = int(ph); sc.R0 = 60; sc.amb, sc.key_i = .2, .2
    if kind in ("torch", "sconce"):
        torch(sc, 0, 0, 0, ph, 1.15, 0)
        if kind == "sconce": sc.parts = [p for p in sc.parts if p["name"] != "flame"]
        else: sc.lamp((0, -24, 8), .8, 30)
    if kind == "brazier": sc.side = []; brazier(sc, 0, 0, ph, "b", 1.25); sc.lamp((0, -24, 34), .8, 30)
    if kind == "flame": jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[ph]; sc.add(ball(jx, 0, 4.6 * jh, 2.2, 2.2, 4.9 * jh, U=12, Vn=9), "flame", "f", "flame", True, lambda R, N, P: dict(add=np.clip(.40 - np.abs(R[:, 2] - 3.6) * .09, -.3, .34)), ink=True)


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; name, layer = A[0], A[1]; k, of = map(int, A[2].split("/")); x0, w, y0, y1 = map(int, A[3:7]) if len(A) > 6 else (-320, 640, 0, 430)
    sc = Scene(64 if name == "page" else 25); m = globals()[name](sc, layer); solo = layer in ("port", "weight", "hand") or name == "bits"
    a, b = y0 + (y1 - y0) * k // of, y0 + (y1 - y0) * (k + 1) // of; img = sc.render(x0, a - 2, x0 + w, b + 2, alpha=solo)[2:-2]
    if callable(m): q = m(sc)[2:-2]; img = np.zeros(q.shape + (4,), np.uint8); img[q] = 255
    png(os.path.join(OUT, f"_{name}_{layer}_{k:02d}.png"), img)
