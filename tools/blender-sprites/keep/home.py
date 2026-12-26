"""Home: the Black Keep's gate by night. Rows 0..392 of a 195-wide phone page (the tabs are under it). MOCKUP.
RUN  bash keep.sh home home            the courtyard; the wall's foot is row 292"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
from gob import goblin
W, H, X0, FY = 195, 392, -98, 292
TORCH = ((-46, 0), (45, 2)); PIT = (0, -142, 24)
SWORDS = ["ss.............ss", "sSs...........sSs", ".sSs.........sSs.", "..sSs.......sSs..", "...sSs.....sSs...", "....sSs...sSs....", ".....sSs.sSs.....", "......sSsSs......", ".......sSs.......", "......sSsSs......", "g....sSs.sSs....g", "gG..sSs...sSs..Gg", ".gGsSs.....sSsGg.", "..gGs.......sGg..", "..gGGg.....gGGg..", ".Gg..gG...Gg..gG.", "Gg.............gG"]
STAR = ["....G....", "....G....", "...GGG...", ".GGGgGGG.", "...GGG...", "....G....", "....G...."]


def small(sc, fn, at, s, grp):
    t = Scene(); fn(t)
    for p in t.parts: sc.parts.append(dict(p, V=(p["V"] * s) + v3(at), grp=grp, ink=True, line=p["line"] * s))
    if hasattr(t, "face"):                                                                    # the face is painted on, not modelled: two eyes and a grin at this size
        to = lambda c: (c[0] * s + at[0], sc.R0 - s * (t.R0 - c[1]) - (at[1] * sc.se + at[2] * sc.ce)); (lx, ly), (rx, ry), (mx, my) = (to(t.face[k]) for k in ("eyeL", "eyeR", "mouth")); r = lambda v: int(math.floor(v + .5)); pal = dict(y="ffd84a", o="f79a2c", k="120c0d", w="efe4c4")
        sc.stamps += [(["kkk", "oyk"], r(lx) - 1, r(ly) - 1, pal), (["kkk", "kyo"], r(rx) - 1, r(ry) - 1, pal), (["wkwkw"], r(mx) - 2, r(my), pal)]
    return t


def home(sc, ph=0, locked=True):
    sc.R0 = FY; sc.amb, sc.key_i = .15, .46; sc.key = unit((-.50, -.62, .60))
    rooms.PH = ph
    night(sc, moon=(-32, 47, 9))
    # ---- the curtain wall, its walk and merlons
    WT = 226; arch(sc, 0, 16, -99, 99, 0, WT, 0, 25, 66, bricks(9.4, 17, seed=8), trim=7.5, step=1.5)
    for z0, z1, d in ((186, 189, 2.2), (189, 192.5, 3.4)): sc.add(box(-99, 99, -d, 0, z0, z1), "stone", "wall", f"course{z0}", False, bricks(12, 24, seed=z0, rough=.6), boost=.05, line=.6)
    for i in range(-5, 6): sc.add(box(i * 20 - 6.6, i * 20 + 6.6, -1, 7, WT, WT + 13), "stone", "merlons", f"m{i}", False, bricks(6.6, 13, seed=40 + i, rough=.7), ink=True, line=.6)
    sc.add(box(-99, 99, -2, 7, WT - 3.4, WT), "stone", "merlons", "cope", False, bricks(12, 21, seed=77, rough=.6), ink=True, boost=.05, line=.6)
    for x in (-34, 36): sc.add(box(x - 1.3, x + 1.3, -.4, .4, 198, 214), "hole", "wall", f"loop{x}", False)
    # ---- towers
    tower(sc, -101, -4, 25, 0, 250, 21, "towL", slit=(-87, 208), flag=("navy", 1)); tower(sc, 101, -4, 25, 0, 240, 37, "towR", slit=(87, 178), flag=("scarlet", -1))
    # ---- the gatehouse: two buttresses, a lintel, a name stone
    for x in (-39, 39):
        sc.add(box(x - 6, x + 6, -7, 0, 0, 122), "stone", "gate", f"but{x}", False, bricks(9.4, 12, seed=51 + x, rough=.8), ink=True, boost=.03, line=.8); sc.add(box(x - 8, x + 8, -9.5, 0, 0, 8), "stone", "gate", f"foot{x}", False, bricks(20, 30, seed=5), ink=True, boost=.07, line=.6)
        sc.add(box(x - 8, x + 8, -9.5, 0, 119, 126), "stone", "gate", f"cap{x}", False, bricks(20, 30, seed=6), ink=True, boost=.08, line=.6); sc.add(ball(x, -5, 129.5, 4.0, 3.6, 4.4), "stone", "gate", f"ball{x}", ink=True, boost=.05)
    sc.add(box(-33, 33, -5, 0, 104, 112), "stone", "gate", "lintel", False, bricks(20, 13, seed=9, rough=.8), ink=True, boost=.04, line=.6)
    sc.add(box(-52, 52, -4, 0, 146, 163), "stone", "name", "stone", False, lambda R, N, P: dict(add=np.where((R[:, 2] > 160.6) | (R[:, 0] < -50.6), .14, np.where((R[:, 2] < 148) | (R[:, 0] > 50.6), -.16, np.where(h1(np.floor(R[:, 0] / 3) * 3.1 + np.floor(R[:, 2] / 2.4) * 7.7) > .88, -.08, 0)))), ink=True, boost=.02)
    for x in (-47, 47): sc.add(ball(x, -4, 154.5, 1.5, 1.2, 1.5, U=8, Vn=6), "iron", "name", f"nail{x}", ink=True, boost=.15)
    for x in (-28, 28): chain(sc, (x, -8, 147), (x, -8, 139), 0, f"sgc{x}", r=1.7, w=.62, boost=.25)
    sc.add(box(-39, 39, -11, -8.4, 104, 140), "wood", "sign", "board", False, planks(12, "z", "x", 4, .9, "wood", 60), ink=True, boost=.02)
    for x in (-37.6, 37.6): sc.add(box(x - 2, x + 2, -11.8, -8, 103, 141), "black", "sign", f"sb{x}", False, lambda R, N, P: dict(add=np.where(np.abs(np.mod(R[:, 2] - 103, 12) - 6) < 1.1, .32, 0)), ink=True, boost=.14, line=.4)
    # ---- inside: the way down, cold air coming up it
    for x in (-1, 1): sc.add(box(min(x * 25, x * 30), max(x * 25, x * 30), 14, 90, -30, 100), "stone", "deep", f"side{x}", False, bricks(9.4, 16, "y", seed=60 + x), boost=-.05)
    for i in range(6): sc.add(box(-26, 26, 16 + i * 9, 30 + i * 9, -8 - i * 5, -i * 5 - .1), "cobble", "deep", f"step{i}", False, lambda R, N, P: dict(add=np.where(N[:, 2] > .5, .08, -.1)), boost=.02 - i * .02)
    sc.add(box(-34, 34, 88, 90, -40, 104), "hole", "deep", "dark", False); sc.lamp((0, 58, 6), .52, 34, False, False)
    # the portcullis
    for i in range(-3, 4):
        x = i * 7.2; zt = 66 + math.sqrt(max(26 ** 2 - x * x, 0)); sc.add(box(x - 1.25, x + 1.25, 5.2, 7.6, 2.6, zt), "lead", "port", f"v{i}", False, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 2] / 4) + 3) > .8, -.1, 0)), ink=True, boost=.12, line=.4); sc.add(loft([(-1.6, .3, .3, x, 6.4, 2), (3, 1.7, 1.4, x, 6.4, 2)], 8), "lead", "port", f"tip{i}", False, ink=True, boost=.14)
    for z in (17, 39, 61): sc.add(box(-26, 26, 4.2, 6.2, z, z + 3), "lead", "port", f"h{z}", False, lambda R, N, P: dict(add=np.where(np.abs(np.mod(R[:, 0] + 3.6, 7.2) - 3.6) < .9, .26, 0)), ink=True, boost=.10, line=.4)
    for x, i in zip((-46.5, 45.5), (0, 2)): torch(sc, x, -7.0, 104, ph + i, 1.12, 1.05, 34)
    # ---- small banners on the upper wall
    for x in (-57, 57): hang(sc, x - 8, x + 8, -6.0, 187, 210, "navy", f"ban{x}", lambda f, x=x: decal(STAR, x - 4.5, 206, dict(G=("gold", .06), g=("navy", .1)), f), tail=6, folds=1.0, seed=x)
    # ---- the notice board
    bx, by = -74, -36; BZ = 17; k = dict(ink=True)
    for x in (bx - 19, bx + 19): sc.add(box(x - 2, x + 2, by - 4, by, 0, 86 + BZ), "wood", "board", f"post{x}", False, planks(20, "x", "z", 3, 1, "wood", 40, False), boost=.06, line=.6, **k)
    sc.add(box(bx - 18, bx + 18, by - 1, by, 40 + BZ, 82 + BZ), "wood2", "board", "back", False, planks(8.4, "z", "x", 5, .9, "wood2", 30), boost=.02, line=.6, **k)
    for z in (38, 81): sc.add(box(bx - 21, bx + 21, by - 4.6, by, z + BZ, z + BZ + 4), "wood", "board", f"rail{z}", False, planks(9, "z", "x", z, .9, "wood", 44), boost=.08, line=.6, **k)
    V = [(bx - 25, by - 11, 84 + BZ), (bx + 25, by - 11, 84 + BZ), (bx + 23, by + 3, 96 + BZ), (bx - 23, by + 3, 96 + BZ), (bx - 25, by - 11, 82 + BZ), (bx + 25, by - 11, 82 + BZ)]; sc.add((V, [(0, 1, 2), (0, 2, 3), (4, 5, 1), (4, 1, 0)]), "wood", "board", "roof", False, planks(6, "y", "x", 9, 1, "wood", 26, False), boost=.05, line=.6, **k)
    def sheet(seed, seal):
        def fn(R, N, P):
            x, z = R[:, 0], R[:, 2]; ln = (np.mod(np.floor(z * .9063), 3) == 1) & (np.abs(x) < 4.0 - h1(np.floor(z / 3.3) + seed) * 2.6) & (z > -4) & (z < 6); s = seal and True; d = np.hypot(x - 2.2, z + 5.2) < 1.8
            return dict(mat=np.where(d & bool(seal), MI["scarlet"], MI["paper"]), add=np.where(d & bool(seal), .1, np.where(ln, -.30, .06)))
        return fn
    for i, (x, z, a, w, h, s) in enumerate(((-10.5, 66, -5, 6.0, 8.6, 1), (3.0, 69, 4, 5.4, 7.6, 0), (12.6, 60, -3, 4.8, 8.0, 1), (0.5, 50.5, 3, 6.0, 6.2, 0))): g = box(-w, w, 0, .7, -h, h); sc.add(move(g, bx + x, by - 2.4 - i * .1, z + BZ, R=rot("y", a)), "paper", "board", f"note{i}", False, sheet(i * 7.7, s), g[0], line=.05, **k)
    # ---- the red banner
    hang(sc, 57, 88, -34, 66, 120, "scarlet", "arena", lambda f: decal(SWORDS, 64, 110, dict(G=("gold", .16), g=("gold", -.06), S=("steel", .16), s=("steel", -.10)), lambda R, N, P: (lambda d: dict(mat=np.where((R[:, 0] < 59.2) | (R[:, 0] > 85.8), MI["gold"], d["mat"]), add=d["add"] - np.where((R[:, 0] < 59.2) | (R[:, 0] > 85.8), .12, 0)))(f(R, N, P))), tail=9, folds=2.0, wave=1.5, seed=2)
    # ---- the yard
    fl = bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)
    def yard(R, N, P): d = fl(R, N, P); p = np.abs(R[:, 0]) < 17 + (-R[:, 1]) * .10; d["add"] = d["add"] + np.where(p, .07, -.02); return d
    floor(sc, -102, 102, -246, 0, 0, yard, PIT)
    for x0, x1 in ((-99, -46), (46, 99)): sc.add(box(x0, x1, -6, 0, 0, 5), "stone", "wall", f"plinth{x0}", False, bricks(20, 22, seed=x0, rough=.7), boost=.05, line=.6)
    # ---- Grubbins' stall
    sx, sy = -66, -96; k = dict(grp="stall", ink=True); L, R_ = sx - 29, sx + 29
    for x in (L + 2, R_ - 2): sc.add(box(x - 1.8, x + 1.8, sy + 12, sy + 15.6, 0, 60), "wood", name=f"pb{x}", paint=planks(20, "x", "z", 3, 1, "wood", 40, False), line=.6, **k)
    sc.add(box(L + 3, R_ - 3, sy + 13, sy + 15, 14, 58), "wood2", name="back", paint=planks(7.4, "z", "x", 5, .9, "wood2", 34), boost=.02, line=.6, **k)
    sc.add(box(L + 5, R_ - 5, sy + 7, sy + 14, 45, 46.6), "wood", name="shelf", paint=planks(20, "y", "x", 2, 1, "wood", 40, False), boost=.1, line=.6, **k)
    for x, m, h in ((-22, "glassr", 7), (-15, "glassg", 6), (16, "glassb", 7), (22, "glassr", 6)): bottle(sc, sx + x, sy + 10, 46.6, m, h, 2.0, f"sb{x}")
    sc.add(box(L - 1, R_ + 1, sy - 9, sy + 8, 19.4, 22), "wood", name="top", paint=planks(8.6, "y", "x", 4, 1, "wood", 46), boost=.08, line=.6, **k); sc.add(box(L + 1, R_ - 1, sy - 7, sy + 7, 0, 19.4), "wood2", name="front", paint=planks(8.4, "x", "z", 7, 1, "wood2", 200, False), boost=.05, line=.6, **k)
    for x in (L + 3, sx, R_ - 3): sc.add(box(x - 1.6, x + 1.6, sy - 8, sy - 6, 0, 19), "iron", name=f"strap{x}", paint=lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 8) < 1.6, .26, 0)), line=.5, **k)
    for x in (L + 1.6, R_ - 1.6): sc.add(box(x - 1.6, x + 1.6, sy - 8, sy - 5, 20, 55), "wood", name=f"pf{x}", paint=planks(20, "x", "z", 5, 1, "wood", 40, False), boost=.05, line=.6, **k)
    V, F = [], []; n = 60
    for i in range(n + 1):
        x = L - 4 + (R_ - L + 8) * i / n; hem = 4.2 + 2.4 * abs(math.sin(math.pi * i / 6)) ** .7
        for y, z in ((sy + 17, 66), (sy + 4, 62.5), (sy - 8, 57), (sy - 15, 53), (sy - 15.3, 53 - hem)): V.append((x, y, z))
    for i in range(n):
        for j in range(4): a, b = i * 5 + j, (i + 1) * 5 + j; F += [(a, a + 1, b + 1), (a, b + 1, b)]
    sc.add((V, F), "awn_a", name="awning", cast=False, line=.6, boost=.10, paint=lambda R, N, P: dict(mat=np.where(np.mod(np.floor((R[:, 0] - L + 4) / 6.6), 2) == 0, MI["awn_a"], MI["navy"]), add=np.where(R[:, 1] < sy - 15.05, -.06, .04) + np.where(np.mod(R[:, 0] - L + 4, 6.6) < .8, -.1, 0)), **k)
    small(sc, lambda t: goblin(t, (0, 0, 0), "baron", pose="counter"), (sx + 1, sy + 3, 21.5), .40, "gob")
    for x, y, n in ((-20, 0, 3), (-14, -4, 2), (-24, -5, 2)): stack(sc, sx + x, sy + y, 22, n, 2.5, "coins")
    skull(sc, sx + 21, sy - 1, 22, .62, "sk"); candle(sc, sx + 14, sy - 4, 22, 3.6, "cd"); sc.lamp((sx, sy - 16, 42), 1.35, 32); sc.lamp((sx + 6, sy - 48, 24), .55, 30, True, False)
    lantern(sc, R_ - 2, sy - 13, 37, 6)
    # ---- the forge
    fx, fy = 72, -62; b = bricks(5.6, 10, seed=8, mat="stone")
    arch(sc, fy, 20, fx - 24, fx + 27, 0, 41, fx + 1, 12.5, 15, b, "stone", "forge", sill=6, step=1.2, trim=4.4); sc.add(box(fx - 24.01, fx - 24, fy, fy + 36, 0, 41), "stone", "forge", "fside", False, bricks(5.6, 10, "y", seed=8), boost=.03)
    sc.add(box(fx - 13, fx + 15, fy + 18, fy + 19, 4, 32), "fire", "forge", "fire", False, lambda R, N, P: dict(add=np.clip(.36 - (R[:, 2] - 8) * .030 - np.abs(R[:, 0] - fx - 1) * .018 + (vnoise(R[:, 0] / 2.6, R[:, 2] / 3.4 - ph, 4) - .5) * .5, -.5, .34)), cast=False, line=9)
    sc.add(ball(fx + 1, fy + 9, 6, 12, 8, 4.4, 1, 24, 10), "ember", "forge", "coals", True, embers, cast=False, line=9)
    sc.add(box(fx - 27, fx + 30, fy - 5, fy + 38, 41, 45.5), "stone", "forge", "slab", False, bricks(20, 15, seed=4, rough=.7), ink=True, boost=.08, line=.6)
    sc.add(loft([(45.5, 21, 14, fx + 3, fy + 17, 12), (56, 13, 10, fx + 3, fy + 19, 12), (64, 12, 9.4, fx + 3, fy + 20, 12), (64.1, 14.4, 11.4, fx + 3, fy + 20, 12), (68, 14.4, 11.4, fx + 3, fy + 20, 12), (68.1, 9, 7, fx + 3, fy + 20, 12), (62, 9, 7, fx + 3, fy + 20, 12)], 36), "stone", "hood", "hood", False, bricks(6.4, 11, seed=14), ink=True, boost=.03)
    sc.add(loft([(52.4, 17.0, 12.4, fx + 3, fy + 18.6, 12), (55.4, 14.4, 11, fx + 3, fy + 19, 12)], 36), "black", "hood", "strap", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0]), 7) < 2, .24, 0)), line=.6, boost=.1)
    anvil(sc, (fx - 33, fy - 34, 22), .56, stump=17); hammer(sc, (fx - 30, fy - 35, 24.4), unit((1, .12, .10)), (0, 0, -1), back=5, L=9, head=(2.5, 3.8, 2.5), grp="hmr", r=.9)
    sc.lamp((fx + 1, fy - 16, 16), 1.6, 40); sc.lamp((fx - 10, fy - 56, 20), .55, 30, True, False)
    f = Fig(sc, (fx + 17, fy - 20, 0), rot("z", -12), "pail"); f.add(loft([(0, 6, 6, 0, 0, 2), (11, 7.6, 7.6, 0, 0, 2), (11.01, 6.6, 6.6, 0, 0, 2), (8, 6.4, 6.4, 0, 0, 2)], 22), "iron", "pail", False, worn(4), line=.6, boost=.05); f.add(ball(0, 0, 8.2, 6.2, 6.2, 3.0), "black", "coal", True, grime(.2, 2.0, .6), line=.5, boost=.06)
    # ---- the Endless pit
    px, py, pr = PIT
    V, F = [], []; n = 44
    for z in (3.6, -5, -14, -24, -40):
        for i in range(n): a = 2 * math.pi * i / n; V.append((px + (pr + .6) * math.cos(a), py + (pr + .6) * math.sin(a), z))
    for j in range(4):
        for i in range(n): a, q = j * n + i, j * n + (i + 1) % n; F += [(a, q, q + n), (a, q + n, a + n)]
    def well(R, N, P):
        a = np.arctan2(R[:, 1] - py, R[:, 0] - px) * pr; c, r = np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)); row = np.floor(R[:, 2] / 5); seam = (np.mod(R[:, 2], 5) < 1.2) | (np.mod(a + row * 5, 11) < 1.1); g = (-R[:, 2]) / 4.0 + 1.6 + (vnoise(a / 7, R[:, 2] / 5, 3) - .5) * 1.2
        t = np.floor(g + bay(c, r)) - np.where(seam, 1, 0); return dict(mat=np.full(len(R), MI["soul"]), add=tone(np.clip(t, 0, 5)))
    sc.add((V, F), "soul", "pit", "well", False, well, cast=False, line=9); sc.add(box(px - 30, px + 30, py - 30, py + 30, -42, -40), "soul", "pit", "deep", False, lambda R, N, P: dict(add=tone(np.full(len(R), 5.0))), cast=False, line=9)
    for i in range(18):
        a = 360 / 18 * i; g = box(-5.0, 5.0, -4.2, 4.2, 0, 4.4); c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); sc.add(move(g, px + (pr + 4) * c, py + (pr + 4) * s, 0, R=rot("z", a + 90)), "stone", "pit", f"kerb{i}", False, lambda R, N, P, i=i: dict(add=(h1(np.full(len(R), i * 3.3)) - .5) * .22 + np.where(N[:, 2] > .5, .06, 0)), g[0], ink=True, line=.35, boost=.08)
    for i in range(-2, 3): x = i * 9.4; w = math.sqrt(max((pr + 2) ** 2 - x * x, 0)); sc.add(box(px + x - .8, px + x + .8, py - w, py + w, 5.0, 6.4), "lead", "grate", f"gy{i}", False, ink=True, boost=.06, line=.4, cast=False)
    for i in (-.5, .5): y = i * 17; w = math.sqrt(max((pr + 2) ** 2 - y * y, 0)); sc.add(box(px - w, px + w, py + y - 1.3, py + y + 1.3, 6.4, 7.8), "lead", "grate", f"gx{i}", False, lambda R, N, P: dict(add=np.where(np.abs(np.mod(R[:, 0] + 4.7, 9.4) - 4.7) < .9, .24, 0)), ink=True, boost=.10, line=.4, cast=False)
    sc.add(ring((px, py, 6.4), pr + 1.6, 1.5, "z", 44), "lead", "grate", "rim", True, ink=True, boost=.12, line=.4, cast=False)
    for s in (-1, 1):
        x = px + s * 39; sc.add(loft([(0, 4.4, 4.4, x, py, 5), (3, 4.4, 4.4, x, py, 5), (3.1, 2.8, 2.8, x, py, 5), (15, 2.4, 2.4, x, py, 5), (17, .3, .3, x, py, 5)], 16), "black", f"stk{s}", "stake", False, worn(6), ink=True, boost=.18); chain(sc, (x, py, 13), (px + s * (pr + 1), py, 7), 3, f"chn{s}", r=1.7, w=.62, boost=.25)
    if locked: sc.add(box(px - 5, px + 5, py - 4, py + 1, 8.4, 17), "gold", "lock", "lock", False, lambda R, N, P: dict(mat=np.where((np.hypot(R[:, 0] - px, (R[:, 2] - 13.4)) < 1.5) | ((np.abs(R[:, 0] - px) < .6) & (R[:, 2] < 13.4) & (R[:, 2] > 10)), MI["hole"], MI["gold"]), add=np.where(R[:, 2] > 15.6, .1, 0)), ink=True, boost=.04); sc.add(ring((px, py - 1.5, 18), 3.0, 1.0, "y", 16), "iron", "lock", "bow", True, ink=True, boost=.12)
    # small wear: rubble, a drain, weeds of iron
    for i, (x, y) in enumerate(((-90, -26), (-84, -34), (93, -168), (86, -178), (-93, -196), (30, -216), (-38, -36))): w = 2.0 + 2.2 * float(h1(i * 3.3)); g = ball(0, 0, 0, w * 1.3, w, w * .8, 1, 6, 4); sc.add(move(g, x, y, w * .5, R=rot("z", i * 50)), "cobble", f"rub{i}", "rub", False, None, g[0], ink=True, boost=.05)


if __name__ == "__main__":
    bands(lambda sc, ph=0: home(sc, ph, locked=False), W, H, X0, "home")
