"""The paintings inside the Compendium's books, one a book: 144 x 164 units, looked at from the front like every room of the
Black Keep, in big pixels (chunk.py: one pixel is 2 x 2 units) like a picture in a 16-bit game.
The game cuts its own window out of them (70 wide on a phone's page, 144 on a wide one), so what a picture is about stands in the
middle 66 columns, rows 26 to 146. They show what the hand-drawn paintings of splashArt.ts show.
RUN  bash keep.sh plates <book> plate_<book>"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
from chunk import *
W, H, X0 = 144, 164, -72

mats({
    "dusk":  ("170e1b 35182a 6d2c26 b4541f e6923a ffd486", None),
    "sun":   ("b84a18 e57e28 f6ae42 ffd066 ffe79c fffbe2", None),
    "amber": ("120b0e 2a1614 56301a 8d5422 c8863a f0c06a", None),
    "void":  ("0a0714 150e2a 281a4a 432d78 6a4dae a68ee4", None),
    "grove": ("050b0a 0a1a14 143022 235032 45813f 8fc25c", None),
    "heart": ("17502a 2c8a3a 62c84c aeee78 e4ffb2 ffffff", None),
    "arc":   ("0c1a3c 193c76 2d70b4 58ace4 a4def9 f0fdff", None),
    "rune":  ("5e3a12 a06a1c d79c34 f6cd64 ffeca4 fffdf0", None),
    "ghost": ("06131a 0d2a32 1a5054 3c8b83 8cd4bc e6fff0", None),
    "copper": ("4a1a0c 8e3a14 cc6424 f29848 ffc684 fff0cc", None),
    "sand":  ("2a160f 55301b 8c5427 c6883f edbf72 ffe6a8", "1a121d 32222b 523a3a 795c46 a2855b c9b286"),
    "sil":   ("060509 0a0810 110d17 1a1420 2a202a 42303a", None),
    "dark":  ("07060b 0d0b12 17131b 261e25 3d2f32 5e4844", "07060b 0c0c13 13141d 1d202c 2b303f 3f4757"),
    "pelt":  ("171113 33262a 594440 88694f ba9468 ecd0a0", "0e0e16 1b1d29 2d3343 485266 6e7b8a a0adb2"),
    "bark":  ("0a0d0a 18200f 2e3c1a 50682c 84a046 c6de7e", "0a090c 17131a 2a2226 403431 5c4b40 7e6a55"),
    "leaf":  ("081109 12240f 23421a 3d6a28 6ba23e b4dc6c", "060d0c 0c1c18 153026 224a36 3a6a46 5f8f5a"),
    "moss":  ("080f09 14230f 27401a 446a2a 78a243 bfe078", "070c0d 0f1a18 1a2c26 294238 41604a 648566"),
    "spire": ("150e10 33211a 60411f 9c6f2c d6a64c ffe39a", "0b0815 191232 2f2358 4e3f86 7a69b8 b3a6e6"),
    "earth": ("0e0b0b 1f1815 3a2c22 5a4731 84694a b09570", "0a0c10 151a20 232c32 364349 526264 78897f"),
    "marble": ("1a1618 3a3231 685a50 9b8a74 cdbb98 f4e8c8", "12131b 262a37 434a5b 6b7486 9ba6b2 d3dbdc"),
}, ("dusk", "sun", "amber", "void", "grove", "heart", "arc", "rune", "ghost", "copper"))
ALWAYS = lambda n, m: np.full(n, MI[m])


def backdrop(sc, paint, y=330):
    """a board behind everything, painted by the picture's own columns and rows: paint(c, r, b) -> (material, step 0..5), b the weave"""
    z = lambda row: (sc.R0 - row - y * sc.se) / sc.ce
    def fn(R, N, P):
        c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); m, t, *two = paint(c, r, bay(c, r)); return dict(mat=m, add=tone(t), **(dict(mat2=two[0], w2=two[1]) if two else {}))
    V = [(-200, y, z(260)), (200, y, z(260)), (200, y, z(-60)), (-200, y, z(-60))]; sc.add((V, [(0, 1, 2), (0, 2, 3)]), "sky", "sky", "sky", False, fn, cast=False)


def pines(c, r, foot, tall, gap, seed, thin=.30):
    """where a rank of pines stands: their tops are uneven, their boughs droop in steps"""
    on = np.zeros(len(c), bool)
    for k in range(-14, 15):
        x = k * gap + (h1(k * 3.7 + seed) - .5) * gap * .7; h = tall * (.62 + .55 * h1(k * 9.1 + seed)); d = r - (foot - h); tier = np.mod(d, 6.0)
        on |= (d > 0) & (np.abs(c - x) < .6 + d * thin * (.55 + tier * .11))
    return on | (r >= foot)


def boulder(sc, x, y, z, a, b, c, mat, grp, seed=0, boost=0.0, U=8, Vn=5, paint=None):
    V, F = rock(seed, a, b, c); g = (V, F)
    sc.add(move((V, g[1]), x, y, z, R=rot("z", seed * 37)), mat, grp, f"bd{x}{z}", False, paint or (lambda R, N, P: dict(add=np.where(N[:, 2] > .72, .08, 0) + (sp(P[:, 0] / 7 + P[:, 1] * .2, P[:, 2] / 5, seed) - .5) * .12 )), V, ink=True, boost=boost, line=.8)


def tufts_at(sc, spots, mat, grp, h=6.0, y=0.0, z=0.0, seed=0, boost=0.0):
    """grass: a few blades from each spot (x, y, z)"""
    for i, (x, yy, zz) in enumerate(spots):
        for k in (-1, 0, 1):
            q = h * (.7 + .6 * float(h1(i * 5.3 + k * 2.1 + seed))); sc.add(tube([(x + k * 1.1, yy + y, zz + z - .5), (x + k * 2.0, yy + y, zz + z + q * .6), (x + k * 3.6 + .6, yy + y, zz + z + q)], lambda t: .75 * (1 - t) + .12, 5), mat, grp, f"tf{i}{k}", False, ink=False, boost=boost, cast=False, line=9)


def sparks(sc, spots, pal):
    for c, r, art in spots: sc.stamps.append((art, c, r, pal))


# =========================================================== heroes: the victor at sundown ===
def heroes(sc, ph=0):
    sc.R0 = 108; sc.amb, sc.key_i = .235, 0.0; SX, SY, SR = 0, 68, 30
    def sky(c, r, b):
        d = np.hypot(c - SX, r - SY); a = np.arctan2(r - SY, c - SX) / (2 * math.pi) * 22; ray = np.mod(a + .3, 1) < .46
        ray = ss(.5 - np.abs(np.mod(a + .3, 1) - .5), .20, .42); t = .55 + r / 100.0 * 2.1 + np.clip(1 - d / 82, 0, 1) ** 1.3 * 2.3 + ray * .62 * np.clip(1.4 - d / 90, 0, 1) * ss(d, SR, SR + 9); cl = vnoise(c / 24.0, r / 4.2, 3) * .6 + vnoise(c / 9.0, r / 2.4, 7) * .4
        t = t - ss(cl, .44, .74) * (1 - ss(r, 52, 72)) * ss(d, SR, SR + 6) * 1.35 + ss(cl, .30, .48) * (1 - ss(cl, .48, .66)) * (1 - ss(r, 52, 72)) * .30; m = ALWAYS(len(c), "dusk"); s = (np.clip(t, 0, 4.4) + b)
        on = d < SR; u = 5.2 - np.clip((r - SY + SR) / (2 * SR), 0, 1) * 2.4 - np.clip(d / SR, 0, 1) ** 5 * .8; m = np.where(on, MI["sun"], m); s = np.where(on, u, s); s = np.where(on, s, np.maximum(s, 5 - (d - SR) * .8)); return m, np.clip(s, 0, 5)
    backdrop(sc, sky)
    # the far side of the arena: arcades, the crowd's heads over them, stands rising to both sides
    wall_with(sc, 0, -78, 78, 0, 17, [(k * 13.0, 3.7, 2.5, 8.0) for k in range(-6, 7)], bricks(5.6, 10, seed=5), dep=9, trim=1.8, step=.7, mat="dark", tmat="wood")
    sc.add(box(-80, 80, 9, 10, 0, 17), "ember", "wall", "lit", False, lambda R, N, P: dict(add=np.clip(-.22 - R[:, 2] * .016 + (h1(np.floor(R[:, 0] / 3)) - .5) * .16, -.5, .2)), cast=False)
    sc.add(box(-80, 80, -1.6, 9, 17, 19.4), "dark", "wall", "cope", False, bricks(9, 11, seed=9, rough=.6), boost=.10, line=.6)
    for i in range(36):
        x = -71 + i * 4; q = float(h1(i * 7.7)); sc.add(ball(x, 4, 20.6 + round(q) * 2, 1.5, 1.4, 2.2, U=8, Vn=6), "sil", "crowd", f"h{i}", boost=.10 * q, cast=False)
        if q > .8: sc.add(tube([(x, 4, 21), (x, 4, 27.4)], 1.0, 5, bend=False), "sil", "crowd", f"a{i}", cast=False)
    for s in (-1, 1):
        for j in range(4):
            x0 = 34 + j * 9; top = 25 + j * 7.4; a, b = sorted((s * x0, s * (x0 + 60))); sc.add(box(a, b, 12 + j * 4, 40, 0, top), "dark", f"std{s}{j}", "stand", False, lambda R, N, P: dict(add=np.where(N[:, 2] > .5, .10, 0)), ink=True, boost=.03)
            for i in range(10): x = s * (x0 + 3 + i * 4); sc.add(ball(x, 14 + j * 4, top + 1.6, 1.4, 1.4, 1.8, U=8, Vn=6), "sil", f"std{s}{j}", f"h{i}", cast=False)
    for x, m, d in ((-23, "scarlet", -1), (24, "navy", 1), (-55, "navy", -1), (56, "scarlet", 1)):
        z0 = 19 if abs(x) < 30 else 38; sc.add(tube([(x, 5, z0), (x, 5, z0 + 24)], .55, 6, bend=False), "sil", f"fl{x}", "pole", ink=False, boost=.1, cast=False); V, F = [], []
        for i in range(7): t = i / 6; w = 6.2 * (1 - t * .75); V += [(x + d * t * 14, 5 + math.sin(t * 6), z0 + 23.5 - 1.6 * math.sin(t * 5) - w * .1), (x + d * t * 14, 5 + math.sin(t * 6), z0 + 23.5 - 1.6 * math.sin(t * 5) - w * 1.2)]
        sc.add((V, [f for i in range(6) for f in ((i * 2, i * 2 + 2, i * 2 + 3), (i * 2, i * 2 + 3, i * 2 + 1))]), m, f"fl{x}", "cloth", boost=.16, cast=False)
    def sand(R, N, P):
        n = vnoise(R[:, 0] / 9, R[:, 1] / 5, 2); q = sp((R[:, 0]) / 2, (R[:, 1]) / 3, 0); return dict(add=np.where(n > .62, .09, np.where(n < .34, -.10, 0)) + 0 * q)
    floor(sc, -80, 80, -190, 0, 0, sand, mat="sand", name="sand")
    sc.lamp((SX, 210, 92), 1.35, 420, True, True); sc.lamp((-46, -130, 70), .36, 90, False, False)
    # the dais
    fx, fy = 0, -72
    for r, a, b, sd in ((29, 0, 5, 3), (21.5, 5, 10, 8)): g, R = drum(fx, fy, r, a, b, 48); sc.add(g, "stone", "dais", f"d{a}", False, lambda R, N, P: dict(add=np.where(N[:, 2] > .6, .04, -.06)), R, ink=True, line=.5, boost=.06)
    # the champion, from behind: cloak, helm and plume, the sword held up into the sun
    f = Fig(sc, (fx - 1, fy + 1, 10), rot("z", 0), "hero")
    for s in (-1, 1): f.add(loft([(0, 3.4, 5.0, s * 5.4, -1.5, 2.4), (3, 3.2, 3.6, s * 5.4, 0, 2.2), (14, 3.6, 3.8, s * 5, 0, 2.2)]), "iron", f"boot{s}", boost=.06)
    n = 40; V, F = [], []
    for j, (z, rx, ry, cx) in enumerate(((2.4, 17.5, 9.5, -4.5), (10, 15.6, 8.6, -3.0), (20, 13.0, 7.4, -1.4), (30, 11.0, 6.4, -.4), (38, 10.2, 5.6, 0), (43, 8.2, 4.8, 0), (45.5, 5.4, 3.8, 0))):
        for i in range(n): a = 2 * math.pi * i / n; w = 1 + .085 * math.sin(a * 9) * (1 - j / 7); V.append((cx + rx * w * math.cos(a), -1.2 + ry * w * math.sin(a), z + (1.4 * math.sin(a * 5 + 1) if j == 0 else 0)))
    for j in range(6):
        for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]
    f.add((V, F), "scarlet", "cloak", True, lambda R, N, P: dict(mat=np.where(R[:, 2] < 5.2, MI["gold"], MI["scarlet"]), add=np.sin(np.arctan2(R[:, 1] + 1.2, R[:, 0] + 4.5 * (1 - R[:, 2] / 45)) * 9) * .12 - np.where(R[:, 2] < 5.2, .10, 0)), boost=.10)
    f.add(ball(0, 0, 44.4, 9.4, 5.6, 3.4), "pelt", "collar", True, strands(1.8, 1.0, .16, 3), boost=.10)
    for s in (-1, 1): f.add(ball(s * 11.4, .2, 42.4 + (1.4 if s > 0 else 0), 5.0, 5.0, 4.4), "steel", f"pau{s}", True, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 3) < .9, -.16, 0)), boost=.06)
    f.add(loft([(45.5, 4.0, 4.2, 0, 0, 2.2), (49, 5.0, 5.4, 0, 0, 2.2), (53, 5.1, 5.6, 0, 0, 2.1), (56.4, 3.4, 3.8, 0, 0, 2), (57.6, .6, .8, 0, 0, 2)], 22), "steel", "helm", True, lambda R, N, P: dict(mat=np.where(np.abs(R[:, 2] - 50) < 1.0, MI["gold"], MI["steel"])), boost=.03)
    f.add(tube([(0, 4.4, 56.8), (0, 1.0, 61.6), (-.6, -4.0, 62.4), (-2.6, -8.2, 59.0), (-5.6, -9.4, 53.0), (-8.6, -9.0, 48.6)], lambda t: 1.5 + 1.2 * math.sin(math.pi * min(t * 1.2, 1)) - 1.0 * t, 10), "scarlet", "plume", True, strands(1.4, .8, .15, 5), boost=.12)
    S, E, Hn = f.w(11.8, .6, 44), f.w(16.6, 1.2, 55), f.w(13.2, .6, 66.5); limb(sc, S, E, Hn, (4.0, 3.2, 3.5, 2.5), ("steel", "steel"), "hero", "R")
    RS = rot("y", -5); sword(sc, tuple(Hn - RS @ np.array([0, 0, 4.4])), RS, "hero", 1.08); sc.parts[-4]["boost"] = .22; fist(sc, Hn, RS @ np.array([0, 0, 1.0]), "iron", 3.0, "hero", "R", n=(0, -1, .2))
    S, E, Hn = f.w(-11.8, .6, 42), f.w(-17.0, .8, 32), f.w(-19.2, -1.4, 22); limb(sc, S, E, Hn, (3.8, 3.1, 3.3, 2.4), ("steel", "steel"), "hero", "L")
    g = ball(0, 0, 0, 7.6, 1.9, 10.4, 1.0, 22, 12); sc.add(move(g, *f.w(-21.5, -3.0, 21), R=rot("z", -24)), "steelb", "hero", "shield", True, lambda R, N, P: dict(mat=np.where(np.hypot(R[:, 0] / 7.6, R[:, 2] / 10.4) > .82, MI["gold"], np.where((np.abs(R[:, 0]) < 1.1) | (np.abs(R[:, 2] - 1.5) < 1.2), MI["steel"], MI["steelb"])), add=np.full(len(R), .06)), g[0], ink=True)
    # what the fight left behind
    sword(sc, (46, -100, 24), rot("y", 196) @ rot("z", 6), "left2", 1.05)
    sparks(sc, [(int(-66 + 133 * float(h1(i * 3.3))), int(8 + 118 * float(h1(i * 8.1))), ["s"] if i % 3 else ["sS"]) for i in range(9)], dict(s="ffd486", S="ffd486"))


# =========================================================== wilds: the wolf and the hunter's moon ===
def wilds(sc, ph=0):
    sc.R0 = 132; sc.amb, sc.key_i = .15, 0.0; MX, MY, MR = 6, 62, 29
    def sky(c, r, b):
        d = np.hypot(c - MX, r - MY); cl = vnoise(c / 26.0, r / 5.0, 12) * .6 + vnoise(c / 10.0, r / 2.6, 4) * .4; t = .5 + r / 120.0 * 1.9 + np.clip(1 - d / 78, 0, 1) ** 1.4 * 2.6 - ss(cl, .40, .72) * ss(d, MR, MR + 5) * 1.2 + ss(cl, .28, .44) * (1 - ss(cl, .44, .62)) * .22; m = ALWAYS(len(c), "amber"); s = (np.clip(t, 0, 4.3) + b)
        on = d < MR; cr = np.zeros(len(c))
        for x, y, q in ((-12, -10, 6), (9, -15, 4), (14, 4, 7), (-5, 9, 5), (2, -3, 3), (-18, 6, 4), (4, 18, 5)): e = np.hypot(c - MX - x, (r - MY - y) * 1.15) + (vnoise(c / 2.5, r / 2.5, q) - .5) * 1.6; cr = np.maximum(cr, 1 - ss(e, q - 1.6, q + .6))
        u = 4.75 - cr * .85 - np.clip((d / MR), 0, 1) ** 6 * .8 - np.clip((c - MX) / MR, 0, 1) * .45 - (sp(c / 5, r / 5, 3) - .5) * .5; m = np.where(on, MI["sun"], m); s = np.where(on, u, s); s = np.where(on, s, np.maximum(s, 4.6 - (d - MR) * .6)); s = s - on * ss(cl, .56, .66) * ss(r, MY + 1, MY + 8) * 1.3
        for foot, tall, gap, sd, mt, lv in ((112, 34, 12, 2.0, "amber", 1.9), (124, 38, 15, 8.0, "amber", .9), (146, 46, 21, 5.0, "sil", 1.6)):
            on = pines(c, r, foot, tall, gap, sd); edge = on & ~pines(c + 1, r - 1, foot, tall, gap, sd); m = np.where(on, MI[mt], m); s = np.where(on, lv + np.where(edge, .7, 0) + (vnoise(c / 2, r / 3, sd) - .5) * .5 + np.where(mt == "amber", np.clip((r - foot + 20) / 40, 0, 1), 0), s)
        return m, np.clip(s, 0, 5)
    backdrop(sc, sky)
    sc.lamp((MX + 24, 150, 118), 1.5, 330, True, True); sc.lamp((-50, -120, 100), .42, 120, False, False)
    for q in ((-62, 4, 2, 34, 22, 40, 1), (-38, -2, 14, 26, 18, 27, 2), (-18, -8, 26, 23, 16, 13.5, 3), (4, -10, 33, 16, 12, 7.0, 4), (-26, -22, 2, 24, 16, 22, 5), (-50, -34, -4, 26, 14, 20, 6), (4, -24, -6, 18, 13, 20, 7), (-6, -14, 18, 16, 12, 11, 9)): boulder(sc, *q[:6], "granite", "crag", q[6], -.03, 9, 6)
    # the wolf
    f = Fig(sc, (-6, -13, 38.6), np.eye(3) * .98, "wolf"); fur = strands(2.0, 1.4, .13, 2); P_ = lambda p, r, m, n, **k: f.add(tube(p, r, 12), m, n, True, k.pop("paint", fur), boost=k.pop("boost", .02), **k)
    P_([(8, 3.0, 16), (9.4, 3.0, 8), (9.6, 3.0, 0)], lambda t: 2.5 - .9 * t, "pelt", "legF2", boost=-.08)
    f.add(ball(-9, 1, 8.4, 9.0, 6.4, 8.8), "pelt", "haunch2", True, fur, boost=-.05)
    P_([(-13, 0, 9), (-6, 0, 15), (2, 0, 22), (6, 0, 28)], lambda t: 7.4 - 1.2 * t, "pelt", "back")
    f.add(ball(5.0, 0, 20.5, 6.4, 5.8, 9.0), "pelt", "chest", True, fur, boost=.05)
    P_([(6, -2.6, 17), (8, -2.8, 8.4), (8.2, -2.8, 1.4)], lambda t: 2.9 - 1.1 * t, "pelt", "legF"); f.add(ball(9.4, -2.8, 1.1, 2.8, 1.9, 1.3), "pelt", "pawF", boost=.08)
    f.add(ball(-8, -3.6, 8.0, 8.0, 4.4, 7.8), "pelt", "haunch", True, fur, boost=.03); P_([(-7, -5, 2), (-1, -5.2, 1.6), (2.4, -5.2, 1.2)], 1.9, "pelt", "footB", boost=.05)
    P_([(5, 0, 26), (8.4, 0, 32.5), (10.6, 0, 37.5)], lambda t: 6.4 - 2.2 * t, "pelt", "neck")
    for i in range(6): a = i / 5; P_([(2.0 + a * 5.4, -1 + (i % 2), 26 + a * 9.4), (-1.6 + a * 5.4, -1 + (i % 2), 27.4 + a * 9.6)], lambda t: 2.2 * (1 - t) + .2, "pelt", f"ruff{i}", boost=-.03, line=.5)
    f.add(ball(11.0, 0, 38.6, 4.2, 3.7, 4.0), "pelt", "skull", True, None, boost=.03); P_([(11.6, 0, 39.4), (14.6, 0, 45.2), (16.4, 0, 49.4)], lambda t: 2.9 - 1.5 * t, "pelt", "muzzle", paint=None, boost=.06); f.add(ball(16.8, 0, 50.0, 1.25, 1.2, 1.2, U=8, Vn=6), "sil", "nose")
    P_([(13.4, 0, 37.4), (17.2, 0, 42.2), (19.0, 0, 45.4)], lambda t: 1.8 - .9 * t, "pelt", "jaw", paint=None, boost=-.02)
    for s in (-1, 1): P_([(9.0, s * 2.0, 40.6), (6.8, s * 2.2, 42.4), (4.6, s * 2.3, 43.0)], lambda t: 1.9 * (1 - t) + .2, "pelt", f"ear{s}", paint=None, boost=-.04)
    P_([(-16, 0, 4), (-22, -1, 1.0), (-29, -2, -1.6), (-34, -2, 1.4)], lambda t: 2.6 + 1.6 * math.sin(math.pi * t) - 1.9 * t ** 3, "pelt", "tail", boost=.02)
    tufts_at(sc, [(x, -20 - 6 * float(h1(x)), 34 - abs(x + 8) * .2) for x in (-30, -24, 9, 14)], "moss", "gr", 6, seed=3)
    # brush in front, and the rest of the pack in it
    for i in range(26): x = -74 + i * 6; q = float(h1(i * 4.7)); boulder(sc, x, -56 - 10 * q, -14 + 5 * q, 8, 6, 11 + 5 * q, "sil", "brush", i, .10, 7, 5)
    tufts_at(sc, [(-70 + i * 4.3, -70, -8 + 5 * float(h1(i * 2.2))) for i in range(34)], "sil", "brush2", 13, seed=9, boost=.16)
    e = ["y..y"]; sparks(sc, [(-27, 139, e), (17, 143, e), (44, 137, e), (-54, 144, e), (-3, 150, ["y.y"])], dict(y="ffc24a"))


# =========================================================== overgrowth: the heart in the great tree ===
def overgrowth(sc, ph=0):
    sc.R0 = 128; sc.amb, sc.key_i = .15, .10
    def wood(c, r, b):
        t = 1.2 + np.clip(1 - np.hypot(c / 1.2, r - 76) / 74, 0, 1) * 2.5 + (vnoise(c / 13, r / 11, 5) - .5) * 1.5; s = (np.clip(t, 0, 4.2) + b)
        for k in range(16): x = -74 + k * 10 + float(h1(k * 3.9) - .5) * 7; w = 1.4 + 2.6 * float(h1(k * 7.3)); on = np.abs(c - x - np.sin(r / 19 + k) * 2.2) < w * (1 + np.clip((r - 96) / 40, 0, 1)); s = np.where(on, np.maximum(s - 1.3 - (w > 2.8) * .8 + (vnoise(c * 1.4, r / 9, k) - .5) * .5, 0), s)
        return ALWAYS(len(c), "grove"), np.clip(s, 0, 5)
    backdrop(sc, wood)
    moss = lambda R, N, P: dict(add=(vnoise(R[:, 0] / 8, R[:, 1] / 5, 3) - .5) * .30 + np.where(sp((R[:, 0]) / 2, (R[:, 1]) / 3, 0) > .9, .12, 0)); floor(sc, -84, 84, -150, 40, 0, moss, mat="moss")
    sc.lamp((0, -30, 40), 1.45, 40); sc.lamp((0, -74, 16), .55, 34, True, False); sc.lamp((0, -52, 84), .42, 34, True, False); sc.lamp((60, -60, 130), .42, 90, False, False)
    # the trunk, ridged; its hollow holds the heart
    HZ = 40; ridge = lambda a, z: 1 + .10 * math.sin(a * 7 + z * .045) + .05 * math.sin(a * 13 - z * .07); prof = ((-2, 37), (5, 29), (13, 23), (25, 19.4), (40, 18.6), (55, 18), (68, 19), (80, 22.6), (94, 28)); n = 64; V, F = [], []
    for z, q in prof:
        for i in range(n): a = 2 * math.pi * i / n; V.append((q * ridge(a, z) * math.cos(a) + 2.2 * math.sin(z / 26), q * .8 * ridge(a, z) * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]
    def bark(R, N, P):
        x, z = R[:, 0] - .6, R[:, 2] - HZ; q = np.hypot(x / 9.0, z / 15.0) + .10 * np.sin(np.arctan2(z, x) * 5 + 1) + (vnoise(np.arctan2(z, x) * 4, z / 5, 3) - .5) * .10; inn = (q < 1) & (R[:, 1] < 0); lip = (q >= 1) & (q < 1.22) & (R[:, 1] < 0)
        d = np.hypot(x, z + 1.5); beat = np.where(np.abs(np.mod(np.arctan2(z, x) * 3 + d * .25, 1.05) - .5) < .13, .16, 0); k = strands(2.4, 3.0, .15, 4)(R, N, P)["add"]
        return dict(mat=np.where(inn, np.where(q > .88, MI["hole"], MI["heart"]), MI["bark"]), add=np.where(inn, np.clip(.36 - d * .062 + beat, -.5, .34), k + np.where(lip, .22, 0)))
    sc.add((V, F), "bark", "tree", "trunk", False, bark, ink=True)
    for i, (a, L, r, w) in enumerate(((200, 50, 7, 6), (228, 44, 7.4, -7), (250, 40, 6.4, -5), (294, 42, 6.6, 7), (312, 46, 7.6, 6), (338, 54, 7, -5), (180, 58, 6, 5), (0, 60, 6, 6))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); p = [(c * 17, s * 13, 12), (c * 27 - s * w, s * 22 + c * w, 5), (c * 38 + s * w, s * 33 - c * w, 2.2), (c * L, s * L, -1.6)]; sc.add(tube(p, lambda t, r=r: r * (1 - t) ** .8 + .6, 10), "bark", "tree", f"root{i}", True, strands(2.2, 2.0, .13, i), ink=True, line=1.6)
    for i, p in enumerate((((-12, 0, 78), (-28, -2, 98), (-46, 0, 108), (-70, 2, 112)), ((12, 0, 78), (27, -2, 96), (48, 0, 104), (74, 2, 110)), ((-2, 0, 84), (-8, -2, 106), (-4, 0, 130)), ((7, -4, 82), (20, -6, 104), (24, -4, 128)))): sc.add(tube(p, lambda t: 8.5 * (1 - t) + 3.0, 12), "bark", "tree", f"bough{i}", True, strands(2.2, 2.0, .14, 9 + i), ink=True)
    lf = lambda sd: (lambda R, N, P: (lambda q: dict(add=(q - .5) * .30))(sp(P[:, 0] / 4.5 + P[:, 2] * .2, P[:, 2] / 3.0, sd)))
    for i in range(46):
        u, v, w = (float(h1(i * 5.9 + j * 13.1)) for j in range(3)); x = -80 + 160 * u; z = 100 + 34 * v + abs(x) * -.10 + 9 * (abs(x) < 24); r = 8 + 6 * w; g = ball(0, 0, 0, 1, 1, 1, 1.0, 64, 36); D = np.array(g[0]); D = D * (1 + (vnoise(D[:, 0] * 9 + D[:, 1] * 4, D[:, 2] * 9 - D[:, 1] * 5, i) - .5) * .34)[:, None] * [r * 1.35, r, r * .82] + [x, -14 + 30 * v, z]; sc.add((D, g[1]), "leaf", f"lf{i % 9}", f"l{i}", True, lf(i), ink=True, line=1.6, boost=.01 + .05 * (v - .5))
    for i, (x, z, q) in enumerate(((-19, 91, 10), (-5, 99, 11), (8, 96, 9), (22, 90, 11), (-32, 96, 11))): g = ball(0, 0, 0, 1, 1, 1, 1.0, 64, 36); D = np.array(g[0]); D = D * (1 + (vnoise(D[:, 0] * 9 + D[:, 1] * 4, D[:, 2] * 9 - D[:, 1] * 5, i + 50) - .5) * .34)[:, None] * [q * 1.3, q * .8, q * .74] + [x, -27, z]; sc.add((D, g[1]), "leaf", f"lf{i}", f"m{i}", True, lf(i + 60), ink=True, line=1.6, boost=-.01)
    for i, x in enumerate((-30, -21, 22, 29, -52, -61, 50, 63)):
        L = 22 + 24 * float(h1(i * 7.1)); sc.add(tube([(x, -16, 104), (x + 1.4, -16, 104 - L * .5), (x - .6, -16, 104 - L)], .7, 6), "leaf", f"vine{i}", "v", True, ink=False, boost=.06, cast=False)
        for k in range(int(L / 5)): sc.add(ball(x + (1.6 if k % 2 else -1.4), -16.6, 100 - k * 5, 1.9, .8, 1.3, U=7, Vn=5), "leaf", f"vine{i}", f"n{k}", True, ink=False, boost=.10, cast=False)
    # toadstools that drink its light, brambles in front
    for i, (x, y, s) in enumerate(((-27, -40, 1.1), (-32, -46, .75), (26, -48, 1.2), (31, -40, .8), (20, -60, .7), (-14, -62, .8), (50, -52, 1.2), (-54, -56, 1.3), (59, -44, .8))):
        sc.add(lathe(x, y, 0, [(1.3 * s, 0), (1.0 * s, 5 * s), (1.0 * s, 6 * s)], 9), "bone", f"ts{i}", "stem", ink=True); sc.add(lathe(x, y, 5.4 * s, [(4.6 * s, 0), (4.2 * s, 1.6 * s), (2.4 * s, 3.4 * s), (.2, 4.0 * s)], 14), "heart", f"ts{i}", "cap", False, lambda R, N, P, x=x, s=s: dict(add=np.where(sp((R[:, 0]) / 1.6, (R[:, 2]) / 1.4, 0) > .8, .18, -.24 + (N[:, 2] > .5) * .10)), ink=True, cast=False)
    for i, p in enumerate((((-80, -96, 0), (-58, -92, 17), (-40, -98, 8), (-30, -100, -4)), ((80, -98, 0), (60, -94, 20), (42, -98, 11), (33, -102, -4)), ((-46, -104, -4), (-34, -104, 9), (-20, -106, -4)), ((20, -106, -4), (34, -104, 8), (48, -104, -4)))):
        q = curve(p, 6); sc.add(tube(p, lambda t: 1.9 - .8 * abs(2 * t - 1), 8), "dark", f"br{i}", "cane", True, ink=True, boost=.10)
        for k in range(2, len(q) - 1, 2): a = q[k]; sc.add(tube([tuple(a), (a[0] + (2 if k % 4 else -2), a[1] - 1, a[2] + 4.2)], lambda t: .9 * (1 - t) + .05, 5, bend=False), "dark", f"br{i}", f"th{k}", ink=True, boost=.16)
    sparks(sc, [(int(-62 + 124 * float(h1(i * 2.9 + 1))), int(44 + 92 * float(h1(i * 6.7 + 2))), ["g"] if i % 4 else [".g.", "gGg", ".g."]) for i in range(12)], dict(g="8fd45c", G="f2ffc8"))


# =========================================================== the sealed vault ===
GLYPH = [((-1, -3, -1, 3), (-1, 3, 2, 1.4), (2, 1.4, -1, -.2)), ((-1.8, 3, 0, 0), (1.8, 3, 0, 0), (0, 0, 0, -3)), ((-1.6, -3, -1.6, 3), (1.6, -3, 1.6, 3), (-1.6, 1, 1.6, -1)), ((0, -3, 0, 3), (0, 3, 2.2, 1), (0, .6, 2.2, -1.4)), ((-1.8, 0, 0, 3), (0, 3, 1.8, 0), (1.8, 0, 0, -3), (0, -3, -1.8, 0)), ((-1.4, 3, 1.4, .8), (1.4, .8, -1.4, -.8), (-1.4, -.8, 1.4, -3)), ((0, -3, 0, 3), (-2, 1.4, 0, 3), (2, 1.4, 0, 3)), ((-1.6, -3, -1.6, 3), (-1.6, 3, 1.6, 0), (1.6, 0, -1.6, -3))]


def sealed_vault(sc, ph=0):
    sc.R0 = 132; sc.amb, sc.key_i = .13, .07; CZ = 56; HW = 29.5
    arch(sc, 0, 5, -78, 78, 0, 150, 0, HW, CZ, bricks(9.4, 17, seed=11), step=.7, trim=7.0)
    for z0, z1, d in ((104, 107, 2.4), (107, 111, 4.2)): sc.add(box(-80, 80, -d, 0, z0, z1), "stone", "wall", f"crs{z0}", False, bricks(12, 24, seed=z0, rough=.6), boost=.05, line=.6)
    ring_at = []
    for i in range(8): a = math.pi / 2 - (i + .5) * math.pi / 4; ring_at.append((20.6 * math.cos(a), 20.6 * math.sin(a), GLYPH[i]))
    def door(R, N, P):
        x, z = R[:, 0], R[:, 2] - CZ; d = np.hypot(x, z); a = np.arctan2(z, x); m = ALWAYS(len(x), "lead"); t = np.where(sp((x) / 3, (z) / 3, 0) > .88, -.12, 0) + np.where(np.mod(np.floor((R[:, 2]) / 11), 2) == 0, .05, -.03)
        riv = (np.hypot(np.mod(x + 5.5, 11) - 5.5, np.mod(R[:, 2], 11) - 5.5) < 1.1) & (d > 27); t = np.where(riv, .24, t); line = (np.mod(R[:, 2], 11) < 1.0) & (d > 26.5); t = np.where(line, -.22, t)
        for r0, r1 in ((25.4, 27.4), (14.4, 16.6)): on = (d > r0) & (d < r1); m = np.where(on, MI["iron"], m); t = np.where(on, .10, t)
        band = (d >= 16.6) & (d <= 25.4); m = np.where(band, MI["steelb"], m); t = np.where(band, -.22, t)
        for r0, r1, lv in ((25.9, 26.9, 3.6), (15.0, 16.0, 4.2)): on = (d > r0) & (d < r1); m = np.where(on, MI["rune"], m); t = np.where(on, tone(np.full(len(x), lv)) + np.where(h1(np.floor(a * 9)) > .8, -.2, 0), t)
        seam = (np.abs(x) < .75 + (np.abs(z) < 60) * .4 * np.sin(z * .7)) & (d > 9); m = np.where(seam, MI["arc"], m); t = np.where(seam, (vnoise(z / 3, z * 0, 2) - .3) * .6, t)
        spoke = (np.abs(np.mod(a / (math.pi / 4) + .5, 1) - .5) * d * math.pi / 4 < 1.0) & (d < 14.4) & (d > 8); m = np.where(spoke & ~seam, MI["iron"], m); t = np.where(spoke & ~seam, .12, t)
        for gx, gz, art in ring_at:
            for ax, az, bx_, bz in art: ux, uz = bx_ - ax, bz - az; k = np.clip(((x - gx - ax) * ux + (z - gz - az) * uz) / (ux * ux + uz * uz), 0, 1); on = np.hypot(x - gx - ax - k * ux, z - gz - az - k * uz) < .95; m = np.where(on, MI["rune"], m); t = np.where(on, .20, t)
        return dict(mat=m, add=t)
    V = [(-34, 3, -1), (34, 3, -1), (34, 3, 96), (-34, 3, 96)]; sc.add((V, [(0, 1, 2), (0, 2, 3)]), "steelb", "door", "face", False, door)
    # light forcing its way out round the door
    V, F = [], []; pts = [(-HW, 0), (-HW, CZ)] + [(-HW * math.cos(math.pi * t / 30), CZ + HW * math.sin(math.pi * t / 30)) for t in range(1, 30)] + [(HW, CZ), (HW, 0)]
    for x, z in pts: r = max(math.hypot(x, max(z - CZ, 0)), 1e-6); ux, uz = (np.sign(x), 0) if z <= CZ else (x / r, (z - CZ) / r); V += [(x, 2.6, z), (x - ux * 1.6, 2.6, z - uz * 1.6)]
    for i in range(len(pts) - 1): a = i * 2; F += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
    sc.add((V, F), "arc", "door", "leak", False, lambda R, N, P: dict(add=-.10 + (vnoise(R[:, 0] / 5, R[:, 2] / 5, 6) - .5) * .8), cast=False, line=9)
    # the lock, and the chains to it
    g = loft([(0, 8.6, 8.6, 0, 0, 2), (3, 8.6, 8.6, 0, 0, 2), (4.4, 6.6, 6.6, 0, 0, 2), (4.5, .1, .1, 0, 0, 2)], 24); sc.add(move(g, 0, 3, CZ, R=rot("x", 90)), "gold", "lock", "boss", False, lambda R, N, P: dict(mat=np.where((np.hypot(R[:, 0], R[:, 1] + 1.4) < 1.9) | ((np.abs(R[:, 0]) < .8) & (np.abs(R[:, 1] - 1.4) < 3)), MI["arc"], MI["gold"]), add=np.where((np.hypot(R[:, 0], R[:, 1] + 1.4) < 1.9) | ((np.abs(R[:, 0]) < .8) & (np.abs(R[:, 1] - 1.4) < 3)), .24, np.where(np.mod(np.arctan2(R[:, 1], R[:, 0]) * 6 / math.pi, 1) < .16, -.16, .02))), g[0], ink=True, boost=.04)
    for i, (x, z) in enumerate(((-33, 94), (33, 94), (-33, 16), (33, 16))): s = np.sign(x); sc.add(tube([(x, -3, z), (s * 7.6, -2.4, CZ + (5 if z > CZ else -5))], 1.25, 8, bend=False), "steel", f"ch{i}", "links", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] + 1.0, 4.0) < 2.0, .20, -.30)), ink=True, cast=False); sc.add(ball(x, -3, z, 3.0, 2.4, 3.0, U=10, Vn=8), "iron", f"ch{i}", "stud", ink=True, boost=.16)
    # guardians of stone by the door, braziers on the wide picture's flanks
    for s in (-1, 1):
        sc.add(box(s * 57 - 11, s * 57 + 11, -16, 0, 0, 14), "stone", f"gd{s}", "plinth", False, bricks(7, 14, seed=4), ink=True, boost=.05); k = dict(grp=f"gd{s}", ink=True, boost=.02)
        sc.add(loft([(14, 9, 6, s * 57, -8, 2.4), (30, 8, 5.4, s * 57, -8, 2.4), (44, 9.6, 6, s * 57, -8, 2.2), (51, 9.4, 5.4, s * 57, -8, 2.2), (55, 4, 4, s * 57, -8, 2)]), "granite", name="robe", smooth=True, paint=cloth(0, 5, .12), **k); sc.add(ball(s * 57, -8, 59.5, 4.8, 4.8, 6), "granite", name="hd", smooth=True, paint=lambda R, N, P, s=s: dict(mat=np.where((np.abs(R[:, 0] - s * 57) < 2.8) & (R[:, 2] < 61) & (R[:, 1] < -9), MI["hole"], MI["granite"])), **k)
        sc.add(tube([(s * 57, -15, 14), (s * 57, -15, 46)], 1.5, 8, bend=False), "granite", name="blade", **k); sc.add(box(s * 57 - 6, s * 57 + 6, -16.4, -13.8, 40, 42.6), "granite", name="gua", smooth=False, **k)
        x = s * 56; sparks(sc, [(int(x) - 2, int(sc.at((x, -13, 60))[1]), ["a..a"])], dict(a="58ace4"))
    fl = bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)
    def flags(R, N, P):
        d = fl(R, N, P); q = np.hypot(R[:, 0], (R[:, 1] + 46)); on = ((np.abs(q - 27) < 1.3) | (np.abs(q - 21) < .9)) & (h1(np.floor(np.arctan2(R[:, 1] + 46, R[:, 0]) * 7) + 2) > .16); a = np.arctan2(R[:, 1] + 46, R[:, 0]); tick = (np.abs(q - 24) < 2.2) & (np.mod(a / (2 * math.pi) * 16, 1) < .28)
        d["mat"] = np.where(on, MI["arc"], np.where(tick, MI["rune"], d["mat"])); d["add"] = np.where(on, .04, np.where(tick, -.05, d["add"])); return d
    floor(sc, -84, 84, -120, 0, 0, flags); sc.add(box(-80, -HW - 7, -5, 0, 0, 5), "stone", "wall", "pl1", False, bricks(20, 22, seed=2), boost=.05, line=.6); sc.add(box(HW + 7, 80, -5, 0, 0, 5), "stone", "wall", "pl2", False, bricks(20, 22, seed=3), boost=.05, line=.6)
    sc.lamp((0, -30, CZ), .62, 36, False, False); sc.lamp((0, -46, 9), .75, 26, False, False); sc.lamp((-20, -60, 92), .62, 60); sc.lamp((56, -50, 40), .42, 30, False, False); sc.lamp((-56, -50, 40), .42, 30, False, False)
    w = [".a.", "aWa", ".a."]; sparks(sc, [(-25, 66, w), (22, 44, ["a"]), (27, 101, w), (-22, 118, ["a"]), (-44, 52, w), (46, 84, w), (12, 124, ["a"]), (-8, 34, ["a"]), (38, 30, ["a"]), (-60, 98, ["a"])], dict(a="58ace4", W="f0fdff"))


# =========================================================== the deep forge ===
def gear(sc, x, y, z, r, teeth, mat, grp, turn=0.0, th=5.0, boost=.04):
    P_ = [];
    for i in range(teeth):
        for u, q in ((-.27, r), (-.18, r * 1.17), (.18, r * 1.17), (.27, r)): a = 2 * math.pi * (i + u) / teeth + turn; P_.append((q * math.cos(a), q * math.sin(a)))
    g = slab(P_, th); sc.add(move(g, x, y, z), mat, grp, "gear", False, lambda R, N, P: (lambda d: dict(mat=np.where((d > r * .42) & (d < r * .74) & (np.abs(np.mod(np.arctan2(R[:, 2], R[:, 0]) / (math.pi / 3), 1) - .5) < .33), MI["hole"], MI[mat]), add=np.where(np.abs(d - r * .86) < .8, -.18, np.where(d < r * .2, .14, 0)) + worn(r)(R, N, P)["add"]))(np.hypot(R[:, 0], R[:, 2])), g[0], ink=True, boost=boost)
    g = ball(0, 0, 0, r * .2, 3.4, r * .2, U=12, Vn=8); sc.add(move(g, x, y - th / 2, z), "iron", grp, "hub", True, None, g[0], ink=True, boost=.12)


def deep_forge(sc, ph=0):
    sc.R0 = 124; sc.amb, sc.key_i = .10, .08; HW, SP = 21.5, 25
    arch(sc, 0, 22, -78, 78, 0, 150, 0, HW, SP, bricks(8.6, 16, seed=17), step=.7, trim=7.5, sill=5, tmat="brick")
    def fire(R, N, P):
        x, z = R[:, 0], R[:, 2]; n = vnoise(x / 4.2, z / 6.4, 4) * .6 + vnoise(x / 2.0, z / 3.4, 9) * .4; t = 4.9 - (z - 6) * .064 - np.abs(x) * .062 + (n - .5) * 4.0; c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); return dict(add=tone((np.clip(t, 0, 5) + bay(c, r) * .6)))
    V = [(-24, 18, 0), (24, 18, 0), (24, 18, 54), (-24, 18, 54)]; sc.add((V, [(0, 1, 2), (0, 2, 3)]), "fire", "maw", "fire", False, fire, cast=False, line=9); sc.add(ball(0, 10, 4, 22, 11, 8, 1, 30, 12), "ember", "maw", "coals", True, embers, cast=False, line=9)
    for i in range(-3, 4): sc.add(box(i * 6 - 1.0, i * 6 + 1.0, -3.2, -1, 5, 14 - abs(i) * .4), "black", "grate", f"b{i}", False, ink=True, boost=.10, line=.4)
    sc.add(box(-23, 23, -3.8, -1.4, 12, 14.4), "black", "grate", "rail", False, ink=True, boost=.16, line=.4); sc.add(box(-30, 30, -9, 0, 0, 5.4), "stone", "hearth", "sill", False, bricks(9, 13, seed=8), ink=True, boost=.05)
    # the engine over it: an iron brow, gears, pipes, gauges
    sc.add(box(-36, 36, -8, 0, 57, 66), "iron", "brow", "beam", False, lambda R, N, P: dict(add=np.where(np.hypot(np.mod(R[:, 0] + 4, 8) - 4, R[:, 2] - 61.5) < 1.3, .3, 0) + worn(3)(R, N, P)["add"]), ink=True, boost=.05); sc.add(box(-78, 78, -4, 0, 104, 110), "iron", "brow2", "beam", False, lambda R, N, P: dict(add=np.where(np.hypot(np.mod(R[:, 0] + 5, 10) - 5, R[:, 2] - 107) < 1.3, .3, 0) + worn(4)(R, N, P)["add"]), ink=True, boost=.02)
    gear(sc, -13, -4, 84, 14, 12, "brass", "g1", .1); gear(sc, 15.5, -6, 80, 11, 10, "copper2" if "copper2" in MI else "brass", "g2", .32, boost=-.02); gear(sc, 40, -4, 88, 15, 13, "iron", "g3", .2); gear(sc, -44, -5, 80, 13, 12, "iron", "g4", .05); gear(sc, -62, -3, 96, 9, 9, "brass", "g5", .2)
    for i, (x, r) in enumerate(((-34, 3.4), (33, 3.0), (60, 4.2), (-70, 3.6))):
        sc.add(tube([(x, -5, 0), (x, -5, 150)], r, 12, bend=False), "brass" if i % 2 else "iron", f"pipe{i}", "p", True, worn(i), ink=True, boost=.02)
        for z in (22, 50, 98): sc.add(lathe(x, -5, z, [(r + 1.3, 0), (r + 1.3, 3)], 14), "iron", f"pipe{i}", f"c{z}", False, ink=True, boost=.12)
    g = ball(0, 0, 0, 5.4, 2.2, 5.4, 1, 18, 9); sc.add(move(g, 33, -9, 40), "brass", "gauge", "rim", True, lambda R, N, P: dict(mat=np.where(np.hypot(R[:, 0], R[:, 2]) < 3.9, np.where(np.abs(R[:, 0] * .5 - R[:, 2] * .8) < .6, MI["red"], MI["paper"]), MI["brass"])), g[0], ink=True, boost=.10)
    # the floor, and what runs out over it
    fl = bricks(13, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)
    def flags(R, N, P):
        d = fl(R, N, P); x, y = R[:, 0], R[:, 1]; u = -y; mid = np.where(u < 34, 13 + u * .62, 34 + np.sin(u * .09) * 4); w = 3.0 + np.sin(u * .2) * .5; q = np.abs(np.abs(x) - mid); on = (q < w) & (u > 9); lip = (q >= w) & (q < w + 2.0) & (u > 9)
        hot = np.clip(.26 - q * .11 + (vnoise(x / 3, y / 4, 5) - .5) * .7, -.5, .34); d["mat"] = np.where(on, MI["lava"], np.where(lip, MI["black"], d["mat"])); d["add"] = np.where(on, hot, np.where(lip, .20, d["add"])); return d
    floor(sc, -84, 84, -130, 0, 0, flags, step=2.0)
    sc.lamp((0, -8, 26), 1.5, 34); sc.lamp((-32, -44, 8), .75, 24, True, False); sc.lamp((32, -44, 8), .75, 24, True, False); sc.lamp((0, -16, 74), .55, 34, True, False); sc.lamp((-34, -120, 52), .62, 50, True, False)
    n0 = len(sc.parts); anvil(sc, (-1, -62, 40.5), 1.0, stump=14); hammer(sc, (3, -62, 43.4), unit((-1, -.08, .06)), (0, 0, -1), back=9, L=9, head=(3.6, 5.2, 3.4), grp="hmr", r=1.4)
    for p in sc.parts[n0:]: p["boost"] += .17 if "wood" not in str(p["mat"]) else .06
    sparks(sc, [(int(-22 + 44 * float(h1(i * 3.7 + 1))), int(56 + 62 * float(h1(i * 5.9))), ["o"] if i % 3 else ["y"]) for i in range(9)], dict(o="f79a2c", y="ffe48a"))


SCENES = dict(heroes=(heroes, 25), wilds=(wilds, 25), overgrowth=(overgrowth, 25), sealed_vault=(sealed_vault, 25), deep_forge=(deep_forge, 25))
if os.path.exists(os.path.join(HERE, "plates2.py")) and __name__ == "__main__": import plates2; SCENES.update(plates2.SCENES)
if __name__ == "__main__":
    n = sys.argv[sys.argv.index("--") + 1]; bands(SCENES[n][0], W, H, X0, n, SCENES[n][1])
