"""The second half of the books' paintings: see plates.py."""
from plates import *
import plates as A
def quad(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)]


def eyes(sc, spots, pal=None):
    for c, r, s in spots: sc.stamps.append(((["yy..yy", "y....y"], ["y..y"], ["y.y"])[s], c, r, pal or dict(y="ffc24a")))


# =========================================================== depths: down the torchlit stair ===
def rat(sc, x, y, z, s, grp, flip=1):
    f = Fig(sc, (x, y, z), np.diag([flip * s, s, s]), grp); f.add(ball(0, 0, 3.2, 5.6, 3.4, 3.4), "hide", "body", True, boost=.02); f.add(ball(5.6, 0, 3.4, 2.8, 2.1, 2.1), "hide", "head", boost=.06); f.add(tube([(7, 0, 3.2), (9.6, 0, 2.4)], lambda t: 1.4 - .8 * t, 7, bend=False), "hide", "snout", boost=.1); f.add(ball(4.4, -1.4, 5.6, 1.3, .7, 1.3, U=8, Vn=6), "flesh", "ear", boost=.1)
    f.add(tube([(-5, 0, 2.6), (-9, -1, 1.0), (-13, 0, 1.2), (-16, 1, 3.2)], lambda t: 1.0 - .3 * t, 6), "flesh", "tail")
    c, r = sc.at(f.w(6.6, -2, 4.0)); sc.stamps.append((["y"], round(c), round(r), dict(y="ffc24a")))


def depths(sc, ph=0):
    sc.R0 = 122; sc.amb, sc.key_i = .125, .07; N = 8; TR, RI = 15.0, 7.0; Y0 = -60
    top = N * RI; yb = Y0 + N * TR                                                             # the landing and the wall the gate is in
    arch(sc, yb + 4, 16, -80, 80, top, top + 76, 0, 14.5, top + 22, bricks(8.6, 15, seed=21), step=.7, trim=6.0)
    def beyond(R, N, P): c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); d = np.hypot(c, (r - 36) * .8); return dict(add=tone((np.clip(2.9 - d * .085, 0, 4) + bay(c, r))))
    sc.add(quad(-18, 18, top - 4, top + 44, yb + 18), "sky", "beyond", "night", False, beyond, cast=False)
    for i in range(-2, 3): sc.add(box(i * 5.6 - .9, i * 5.6 + .9, yb + 6, yb + 8, top + 20, top + 40), "black", "port", f"p{i}", False, ink=True, boost=.12, line=.4); sc.add(loft([(top + 16.4, .2, .2, i * 5.6, yb + 7, 2), (top + 20.4, 1.4, 1.2, i * 5.6, yb + 7, 2)], 8), "black", "port", f"t{i}", False, ink=True, boost=.16)
    sc.add(box(-15, 15, yb + 5.6, yb + 8.4, top + 24, top + 26.4), "black", "port", "h", False, ink=True, boost=.18, line=.4)
    for i in range(N):                                                                         # worn treads, each its own stones
        y0 = Y0 + i * TR; z1 = (i + 1) * RI; st = bricks(RI, 13, seed=40 + i * 3, rough=.8)
        def step(R, N_, P, z1=z1, i=i, st=st, y0_=y0):
            up = N_[:, 2] > .5; d = st(R, N_, P); wear = np.exp(-(R[:, 0] / 9.0) ** 2) * .07; k = h1(np.floor((R[:, 0] + i * 5) / 13) * 3.3 + i); seam = up & (np.mod(R[:, 0] + i * 5, 13) < 1.9); mossy = (sp(R[:, 0] / 5, R[:, 1] / 6, i) > .62) & (np.abs(R[:, 0]) > 15)
            return dict(mat=np.where(up, np.where(seam, MI["mortar"], np.where(mossy, MI["moss"], MI["cobble"])), d["mat"]), add=np.where(up, .20 + wear + (k - .5) * .12, d["add"] - .12))
        sc.add(box(-27, 27, y0, y0 + TR + 8, z1 - RI - 6, z1), "cobble", "stair", f"s{i}", False, step, line=.4)
    for s in (-1, 1):                                                                          # the walls step down with it
        for j in range(4):
            y0 = Y0 - 6 + j * TR * 2; z1 = (j + .5) * RI * 2 + 30; a, b = sorted((s * 27, s * 84)); sc.add(box(a, b, y0, y0 + TR * 2 + 3, -20, z1), "stone", f"pier{s}{j}", "w", False, bricks(8.0, 14, seed=60 + j * 3 + s), ink=True, line=.5)
            a, b = sorted((s * 25.4, s * 85)); sc.add(box(a, b, y0 - 1.6, y0 + 9, z1 - .5, z1 + 3.4), "stone", f"pier{s}{j}", "cap", False, bricks(9, 13, seed=70 + j, rough=.6), ink=True, boost=.08, line=.5)
        torch(sc, s * 31.5, Y0 - 6 + 2 * TR * 2, 2.5 * RI * 2 + 20, 0 if s < 0 else 2, .92, 1.0, 34, tag=str(s)); torch(sc, s * 58, Y0 - 6 + 3 * TR * 2, 3.5 * RI * 2 + 18, 1 if s < 0 else 3, 1.0, .8, 34, tag="b" + str(s))
        for j, x in ((0, 34), (1, 52), (0, 60)): y0 = Y0 - 6 + j * TR * 2; sc.add(quad(s * x - 5, s * x + 5, 4 + j * 14, 18 + j * 14, y0 - .3), "hole", f"pier{s}{j}", f"hole{x}", False, lambda R, N, P, x=x, s=s, j=j: dict(mat=np.where(np.hypot(R[:, 0] - s * x, np.maximum(R[:, 2] - 12 - j * 14, 0)) < 4.6, MI["hole"], MI["stone"])), cast=False)
    # the bottom: black water, and what lives by it
    def wet(R, N, P): c, r = P[:, 0], P[:, 1] / 2.4; q = vnoise(c / 9, r / 1.4, 5) * .7 + vnoise(c / 4, r / .8, 9) * .3; g = 1 - ss(np.abs(np.abs(c) - 30), 2, 11); return dict(add=.02 + ss(q, .60, .72) * .26 - ss(.4 - q, 0, .15) * .06 + g * ss(q, .46, .6) * .30)
    sc.add(quad(-90, 90, 0, 0.01, Y0)[0] and ([(-90, -190, -1.2), (90, -190, -1.2), (90, Y0 + 2, -1.2), (-90, Y0 + 2, -1.2)], [(0, 1, 2), (0, 2, 3)]), "water", "water", "water", False, wet)
    rat(sc, 12, Y0 + TR * 3 + 5, RI * 4, 1.4, "rat1", -1); rat(sc, -9, Y0 + TR + 6, RI * 2, 1.6, "rat2", 1)
    skull(sc, 19, Y0 + 7, RI, 1.0, "sk1")
    for s, x, z in ((-1, 34, 8), (1, 34, 8), (-1, 60, 10), (1, 60, 9), (1, 52, 26), (-1, 52, 26)): c, r = sc.at((s * x, Y0 - 6 + (30 if z > 20 else 0), z)); eyes(sc, [(round(c) - 2, round(r), 1)], dict(y="ffb43a"))
    sc.lamp((0, yb - 20, top + 34), .34, 40, False, False)
    for j, i_ in ((1.4, .50), (3.6, .62), (5.8, .46)): sc.lamp((0, Y0 + j * TR - 16, j * RI + 20), i_, 26, True, False)


# =========================================================== bonefields: the barrow ===
def stone_slab(sc, x, y, w, h, a, grp, cross=False, seed=0):
    f = Fig(sc, (x, y, -1), rot("y", a) @ rot("z", (h1(seed * 3.3) - .5) * 30), grp); pts = [(-w, 0), (-w, h * .66)] + [(-w * math.cos(math.pi * t / 8), h * .66 + h * .34 * math.sin(math.pi * t / 8)) for t in range(1, 8)] + [(w, h * .66), (w, 0)]
    def carve(R, N, P): q = cross & (((np.abs(R[:, 0]) < 1.4) & (R[:, 2] > h * .30) & (R[:, 2] < h * .84)) | ((np.abs(R[:, 2] - h * .66) < 1.2) & (np.abs(R[:, 0]) < w * .62))); return dict(mat=np.where(q, MI["hole"], MI["granite"]), add=(0 * R[:, 0] + np.where(np.abs(R[:, 0]) > w - 1.1, .12, 0)))
    f.add(slab(pts, 3.4), "granite", "slab", False, carve, line=.6)


def bonefields(sc, ph=0):
    sc.R0 = 120; sc.amb, sc.key_i = .15, .46; sc.key = unit((.42, -.55, .72)); MX, MY = 15, 31
    def sky(c, r, b):
        d = np.hypot(c - MX, r - MY); cl = vnoise(c / 25.0, r / 6.0, 21) * .6 + vnoise(c / 9.0, r / 3.0, 8) * .4; t = .7 + r / 110.0 * 1.9 + np.clip(1 - d / 52, 0, 1) ** 1.5 * 2.3 + ss(cl, .50, .68) * 1.0 * np.clip(1 - np.abs(r - 52) / 44, 0, 1); m = ALWAYS(len(c), "sky"); s = (np.clip(t, 0, 4.2) + b); s = np.maximum(s, stars(c, r, .009) * 5 * (d > 18) * (cl < .54) * (r < 80))
        moon = (d < 11.5) & (np.hypot(c - MX + 5.4, r - MY + 3.0) > 10.4); m = np.where(moon, MI["moon"], m); s = np.where(moon, 5 - ss(12.6 - np.hypot(c - MX + 4.0, r - MY + 2.4), 0, 2.2) * 1.8 - (sp(c / 2.4, r / 2.4, 6) - .5) * .8, s); s = np.where((d < 11.5) & ~moon, np.minimum(s, 1.7), s); s = np.where(d >= 11.5, np.maximum(s, 3.4 - (d - 11.5) * .55), s)
        for foot, amp, sd, lv in ((86, 13, 2.0, 2.2), (100, 12, 7.0, 1.2)): e = foot - amp * (vnoise(c / 30.0, c * 0, sd) * 1.6 + vnoise(c / 6.0, c * 0, sd + 3) * .25 - .6); on = r >= e; m = np.where(on, MI["crag"], m); s = np.where(on, np.where(r < e + .6, lv + 1.3, lv + (vnoise(c / 5, r / 3, sd) - .5) * .7), s)
        for x, h, sd in ((-40, 16, 1), (-52, 11, 2), (38, 13, 3), (50, 18, 4), (64, 10, 5), (-66, 14, 6)): on = (np.abs(c - x) < 1.2) & (r > 88 - h) & (r < 96) | ((np.abs(r - 88 + h * .7) < 1.0) & (np.abs(c - x) < 3.8)); m = np.where(on, MI["sil"], m); s = np.where(on, 2, s)
        return m, np.clip(s, 0, 5)
    backdrop(sc, sky)
    turf = lambda sd: (lambda R, N, P: (lambda q, w: dict(add=(q - .5) * .10 + (w - .5) * .34))(sp((P[:, 0]) / 1.8, (P[:, 2] / 2.4 + P[:, 1]) / 5, sd), vnoise(P[:, 0] / 8, (P[:, 2] + P[:, 1] * .5) / 5, sd)))
    sc.add(ball(0, 34, -2, 58, 36, 59, .94, 40, 22), "earth", "mound", "mound", True, turf(3), ink=True); sc.add(ball(-66, 40, -4, 36, 26, 34, 1, 30, 14), "earth", "mound2", "m", True, turf(5), ink=True, boost=-.05); sc.add(ball(70, 44, -4, 34, 26, 30, 1, 30, 14), "earth", "mound3", "m", True, turf(7), ink=True, boost=-.05)
    floor(sc, -84, 84, -140, 12, 0, turf(9), mat="earth", boost=-.04)
    # its door: two uprights, a lintel, and something awake inside
    st = lambda sd: (lambda R, N, P: dict(add=(sp(P[:, 0] / 6, P[:, 2] / 6, sd) - .5) * .12 + np.where(N[:, 2] > .6, .12, 0)))
    def inside(R, N, P): c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); d = np.hypot(R[:, 0] * 1.25, (R[:, 2] - 6) * .72); return dict(add=tone((np.clip(4.0 - d * .20 + (vnoise(c / 4, r / 5, 3) - .5) * 1.6, 0, 5) + bay(c, r) * .8)))
    sc.add(quad(-15, 15, -1, 40, -13), "ghost", "door", "glow", False, inside, cast=False)
    for s in (-1, 1): g = box(-5.4, 5.4, -7, 7, 0, 36, .0); V = np.array(g[0]); V[:, 0] += (h1(V[:, 2] * 1.3 + V[:, 1] + s) - .5) * 1.8 - s * V[:, 2] * .035; sc.add(move((V, g[1]), s * 17.5, -21, 0), "granite", "dolmen", f"up{s}", False, st(s * 3), ink=True, boost=.04)
    g = box(-27, 27, -9, 8, 0, 10); V = np.array(g[0]); V[:, 2] += (h1(V[:, 0] * .7 + V[:, 1]) - .5) * 2.0; sc.add(move((V, g[1]), 0, -21, 36, R=rot("y", 3)), "granite", "dolmen", "lintel", False, st(8), ink=True, boost=.08); skull(sc, 0, -30, 45, 1.25, "crown")
    for i in range(5): sc.add(move(ball(0, 0, 0, 9 - i * .4 + 2 * float(h1(i)), 5.4, 1.4, .8, 9, 5), (-1) ** i * 2.4, -38 - i * 15, .2, R=rot("z", i * 40)), "granite", "path", f"fl{i}", False, st(i + 20), ink=True, boost=-.02)
    # the dead: stones, skulls, ribs, a blade nobody came back for
    for x, y, w, h, a, c, sd in ((-33, -46, 8, 22, -7, True, 1), (35, -40, 7.5, 20, 7, True, 2), (-56, -34, 7, 20, 6, False, 3), (59, -62, 8, 24, -8, True, 4), (-62, -84, 8, 23, -6, True, 5)): stone_slab(sc, x, y, w, h, a, f"gs{sd}", c, sd)
    for i, (x, y, s) in enumerate(((-20, -84, 1.7), (24, -74, 1.5), (38, -96, 1.6))): skull(sc, x, y, 0, s, f"sk{i}")
    sword(sc, (-40, -98, 27), rot("y", 172) @ rot("z", 12), "blade", 1.15)
    for i, p in enumerate((((-62, 6, 0), (-61, 5, 30), (-57, 4, 52), (-60, 3, 78)), ((-60, 5, 34), (-48, 3, 50), (-44, 3, 66)), ((-58, 4, 52), (-68, 3, 64), (-72, 3, 80)), ((-47, 3, 54), (-38, 2, 60), (-32, 2, 58)), ((-59, 3, 66), (-52, 2, 76), (-51, 2, 88)))): sc.add(tube(p, lambda t, i=i: (4.4 if not i else 2.4) * (1 - t) ** .8 + .5, 9), "dark", "deadtree", f"b{i}", True, strands(2, 1.4, .12, i), ink=True, boost=.02)
    tufts_at(sc, [(-70 + i * 6.1, -34 - 90 * float(h1(i * 3.7)), 0) for i in range(9)], "earth", "gr", 8, seed=5, boost=.10)
    sc.lamp((0, -30, 10), 1.0, 22, False, False); sc.lamp((0, -52, 5), .55, 26, False, False)
    sparks(sc, [(-6, 92, ["w"]), (5, 84, ["w", "g"]), (-2, 74, ["g"]), (9, 100, ["w"]), (-10, 104, ["g"]), (3, 110, ["w"])], dict(w="e6fff0", g="3c8b83"))


# =========================================================== the eclipse spire ===
def eclipse_spire(sc, ph=0):
    sc.R0 = 150; sc.amb, sc.key_i = .11, 0.0; EX, EY, ER = 0, 42, 20
    def sky(c, r, b):
        d = np.hypot(c - EX, r - EY); a = np.arctan2(r - EY, c - EX); side = c + (vnoise(r / 14, r * 0, 4) - .5) * 10 + (r - EY) * .06; lit = side < 0; cl = vnoise(c / 22.0, r / 5.0, 31) * .6 + vnoise(c / 8.0, r / 2.8, 6) * .4; ray = 1 - ss(np.abs(np.mod(a / (2 * math.pi) * 14 + .25 + .06 * np.sin(d / 6), 1) - .5), .05, .30)
        t = .9 + np.clip(1 - d / 74, 0, 1) ** 1.2 * 2.7 + ray * 1.1 * np.clip(1 - (d - ER) / 44, 0, 1) - ss(cl, .52, .66) * .95 * ss(d, ER + 2, ER + 12) + np.clip((r - 90) / 70, 0, 1) * .8; m = np.where(lit, MI["dusk"], MI["void"]); s = (np.clip(t, 0, 4.4) + b); s = np.maximum(s, stars(c, r, .014) * 5 * (~lit) * (d > 28) * (r < 120))
        cor = (d >= ER) & (d < ER + 2.2 + 1.8 * np.abs(np.sin(a * 5 + 1)) ** 3); m = np.where(cor, np.where(lit, MI["sun"], MI["void"]), m); s = np.where(cor, np.where(d < ER + 1.6, 5, 4), s); m = np.where((d >= ER) & (d < ER + 1.2), MI["sun"], m); on = d < ER; m = np.where(on, MI["sil"], m); s = np.where(on, ss(d, ER - 7, ER) * 2.4, s); s = np.where(on, s, np.maximum(s, 5 - (d - ER - 2) * .55))
        bd = np.hypot(c - EX + 14.4, r - EY + 14.0); fl_ = np.minimum(np.abs(c - EX + 14.4), np.abs(r - EY + 14.0)); bead = (bd < 2.6) | ((bd < 11) & (fl_ < .7 * (1 - bd / 11))); m = np.where(bead, MI["sun"], m); s = np.where(bead, 5, s)
        for foot, amp, sd, lv in ((132, 26, 3.0, 1.7), (150, 30, 9.0, .8)): e = foot - amp * np.clip(np.abs(c) / 60, .1, 1) * (vnoise(c / 13.0, c * 0, sd) * 1.3 + vnoise(c / 4.0, c * 0, sd + 3) * .5); on = r >= e; m = np.where(on, np.where(lit, MI["dusk"], MI["void"]), m); s = np.where(on, np.where(r < e + .7, lv + .9, np.clip(lv - (r - e) / 40, 0, 5) + (vnoise(c / 4, r / 6, sd) - .5) * .6), s)
        return m, np.clip(s, 0, 5), np.where(lit, MI["void"], MI["dusk"]), np.where((m == MI["dusk"]) | (m == MI["void"]), .5 * (1 - ss(np.abs(side), 0, 13)), 0)
    backdrop(sc, sky)
    sc.lamp((-150, -90, 110), 1.15, 260, True, True); sc.lamp((150, -90, 110), .92, 260, False, True)
    # the spire: ribbed shaft, galleries, a crown of thorns that reaches into the dark sun
    def shaft(cx, cy, r, z0, z1, sd, name, r1=None, ch=11, bw=17): g, R = drum(cx, cy, r, z0, z1, 40, r1); sc.add(g, "spire", name, f"sh{z0}", False, drum_lit(ch, bw, sd, cx, cy, r, mat="spire"), R, ink=True, line=.7)
    shaft(0, 0, 20, -8, 22, 3, "spire", 17); shaft(0, 0, 14.5, 22, 58, 5, "spire", 12.5); shaft(0, 0, 11, 58, 86, 7, "spire", 9.6)
    for z, r in ((20, 19), (56, 15.4), (84, 13.4)):
        g, R = drum(0, 0, r - 1.6, z, z + 3, 36, r + 1); sc.add(g, "spire", "spire", f"cor{z}", False, None, R, ink=True, boost=.05, line=.5); g, R = drum(0, 0, r + 1, z + 3, z + 5.4, 36); sc.add(g, "spire", "spire", f"gal{z}", False, None, R, ink=True, boost=.10, line=.5)
        for i in range(12): a = 2 * math.pi * (i + .5) / 12; sc.add(move(box(-1.5, 1.5, -1.2, 1.2, 0, 4.6), (r) * math.cos(a), (r) * math.sin(a), z + 5.4, R=rot("z", math.degrees(a))), "spire", "spire", f"m{z}{i}", False, ink=True, boost=.05, line=.5)
    for i in range(8):
        a = 2 * math.pi * (i + .5) / 8; c, s = math.cos(a), math.sin(a); sc.add(tube([(c * 16, s * 16, 8), (c * 16.6, s * 16.6, 22), (c * 13, s * 13, 40), (c * 11.6, s * 11.6, 60)], lambda t: 2.6 - 1.4 * t, 8), "spire", "spire", f"rib{i}", True, ink=True, boost=.04, line=.7)
        sc.add(tube([(c * 10, s * 10, 86), (c * 13.4, s * 13.4, 96), (c * 10.4, s * 10.4, 106), (c * 4.6, s * 4.6, 113)], lambda t: 1.9 * (1 - t) + .25, 8), "spire", "spire", f"thorn{i}", True, ink=True, boost=.05, line=.7)
    sc.add(loft([(86, 7.4, 7.4, 0, 0, 2), (98, 4.4, 4.4, 0, 0, 2), (112, 2.0, 2.0, 0, 0, 2), (127, .3, .3, 0, 0, 2)], 10), "spire", "spire", "needle", False, ink=True)
    for s in (-1, 1):
        shaft(s * 31, 6, 7.6, -14, 42, 11 + s, f"tur{s}", 6.6, 11, 15); g, R = drum(s * 31, 6, 6.8, 41, 44, 26, 9); sc.add(g, "spire", f"tur{s}", "cor", False, None, R, ink=True, boost=.06); sc.add(loft([(44, 9.4, 9.4, s * 31, 6, 2), (52, 5.6, 5.6, s * 31, 6, 2), (70, .3, .3, s * 31, 6, 2)], 14), "spire", f"tur{s}", "roof", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 8) < 2, -.10, 0)), ink=True, boost=-.03)
        a, b = sorted((s * 10, s * 27)); sc.add(box(a, b, 2, 8, 24, 28), "spire", f"br{s}", "bridge", False, bricks(5, 8, seed=3, mat="spire"), ink=True, boost=.06); sc.add(tube([(s * 13, 5, 14), (s * 20, 5, 23.4), (s * 27, 5, 14)], 1.5, 8), "spire", f"br{s}", "arch", ink=True)
    for i, (x, z, w) in enumerate(((-5.6, 66, 1), (-7.4, 40, 1.3), (-6.4, 10, 1.5), (5.6, 72, 1), (7.4, 47, 1.3), (6.8, 12, 1.5), (-31, 30, 1.2), (31, 30, 1.2), (-9, 30, 1), (9.4, 34, 1))):
        cx = 0 if abs(x) < 20 else x; q = (10.6 if z > 58 else 13.6 if z > 22 else 18.6) if abs(x) < 20 else 7.2; yy = (0 if abs(x) < 20 else 6) - math.sqrt(max(q * q - (x - cx) ** 2, 1)) - .5; k = "flame" if x < 0 else "void"; g = [(x + w * u, yy, z + v) for u, v in ((-1.7, 0), (1.7, 0), (1.7, 7), (0, 9), (-1.7, 7))]; sc.add((g, [(0, 1, 2), (0, 2, 3), (0, 3, 4)]), k, "spire" if abs(x) < 20 else f"tur{int(np.sign(x))}", f"win{i}", False, lambda R, N, P, k=k: dict(add=np.full(len(R), .10 if k == "flame" else .34)), cast=False, line=9)
    for i, q in enumerate(((0, -8, -20, 40, 20, 18), (-30, -16, -22, 24, 16, 20), (30, -16, -22, 24, 16, 19), (-60, -14, -24, 26, 18, 34), (62, -14, -24, 26, 18, 30), (-14, -30, -26, 22, 14, 18), (18, -30, -27, 22, 14, 18))): boulder(sc, *q, "spire", "rock", i, -.10, 8, 5)
    for i, (x, z, w) in enumerate(((-30, 92, 3.0), (-38, 84, 2.4), (27, 76, 2.8), (35, 99, 2.2), (-24, 70, 2.0), (50, 80, 2.6), (-55, 101, 2.6))): sc.add(tube([(x - w, 20, z + w * .62), (x - w * .45, 20, z + w * .55), (x, 20, z), (x + w * .5, 20, z + w * .72), (x + w, 20, z + w * .5)], lambda t: .16 + .34 * math.sin(math.pi * t), 7), "sil", f"crow{i}", "c", cast=False)
    sparks(sc, [(int(-60 + 56 * float(h1(i * 3.1))), int(60 + 70 * float(h1(i * 7.1))), ["g"]) for i in range(9)], dict(g="ffd486")); sparks(sc, [(int(4 + 56 * float(h1(i * 4.1))), int(60 + 70 * float(h1(i * 5.1))), ["v"]) for i in range(9)], dict(v="a68ee4"))


# =========================================================== the fallen cathedral ===
def fallen_cathedral(sc, ph=0):
    sc.R0 = 116; sc.amb, sc.key_i = .11, .05; WZ = 78; WR = 24
    beam = lambda c, r: (r > 52 + np.abs(c) * .1) & (np.abs(c - (r - 46) * .06) < 15 + (r - 46) * .20)
    GL = ("glassr", "glassb", "gold", "hex", "glassb", "glassr", "hex", "gold", "glassb", "hex", "glassr", "gold")
    def wall(R, N, P, b=bricks(9.4, 17, seed=31)):
        d0 = b(R, N, P); x, z = R[:, 0], R[:, 2] - WZ; d = np.hypot(x, z); a = np.mod(np.arctan2(z, x) / (2 * math.pi) * 8 + .5, 8); k = np.floor(a).astype(int); f = np.abs(a - k - .5); c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); m, t = d0["mat"].copy(), d0["add"].copy(); on = d < WR
        gone = (k == 1) & (d > 8)
        lead = (np.abs(f - .5) * d * .7854 < .95) & (d > 7) | (np.abs(d - 7.4) < .95) | (np.abs(d - 15.8) < .8) & ~gone
        gl = np.array([MI[g] for g in GL])[k % 12]; gl = np.where(d > 15.6, np.array([MI[g] for g in GL])[(k + 5) % 12], gl); gl = np.where(d < 7, MI["sun"], gl); tn = np.where(d < 7, tone((4.6 - d * .2 + bay(c, r))), 0)
        m = np.where(on, np.where(gone, MI["ghost"], gl), m); t = np.where(on, np.where(gone, tone((3.2 - d * .04 + bay(c, r))), np.where(d < 7, tn, .18 - d * .004)), t); m = np.where(on & lead, MI["sil"], m); t = np.where(on & lead, 0, t); return dict(mat=m, add=t)
    V, F = quad(-84, 84, 0, 150, 0); sc.add((V, F), "stone", "wall", "wall", False, wall)
    for q, r, bst in ((WR + 1.6, 2.2, .10), (WR + 6.0, 1.7, .02)): sc.add(ring((0, -1, WZ), q, r, "y", 48), "marble", "rose", f"r{q:.0f}", True, lambda R, N, P: dict(add=np.where(np.mod(np.arctan2(R[:, 2] - WZ, R[:, 0]) * 24 / math.pi, 2) < .22, -.22, 0)), ink=True, boost=bst - .1)
    # piers; the right one is broken off
    fl = bricks(14, 14, up="y", seed=6, mat="marble", ce=1.0, rough=.9)
    def pier(x, y, r, top, sd, name):
        for z0, z1, q in ((0, 4, r + 2.8), (4, 7, r + 1.4)): g, R = drum(x, y, q, z0, z1, 28); sc.add(g, "marble", name, f"b{z0}", False, None, R, ink=True, boost=-.02, line=.5)
        g, R = drum(x, y, r, 7, top, 32); sc.add(g, "marble", name, "sh", False, lambda R_, N, P: dict(add=np.where(np.mod(R_[:, 0], 6.7) < 2.0, -.12, 0) + np.where(np.mod(R_[:, 2] + sd * 7, 34) < 1.9, -.22, 0)), R, ink=True, boost=-.05)
    pier(-33, -20, 6.4, 140, 1, "p1"); pier(34, -20, 6.4, 52, 2, "p2"); pier(-61, -12, 6.4, 140, 3, "p3"); pier(62, -12, 6.4, 140, 4, "p4")
    for i in range(6): a = i * 1.05; sc.add(tube([(34 + 4 * math.cos(a), -20 + 4 * math.sin(a), 50), (34 + 4.4 * math.cos(a), -20 + 4.4 * math.sin(a), 53 + 5 * float(h1(i * 3.1)))], lambda t: 2.6 - 1.6 * t, 6, bend=False), "marble", "p2", f"jag{i}", False, ink=True, boost=.02)
    def flags(R, N, P):
        chk = np.mod(np.floor(R[:, 0] / 18 + .5) + np.floor(R[:, 1] / 20), 2) == 0; return dict(mat=np.where(chk, MI["cobble"], MI["marble"]), add=np.where(chk, -.10, -.04))
    floor(sc, -84, 84, -150, 0, 0, flags, mat="marble")
    # the altar, thrown over, its cloth and cup; what fell here left its feathers and its blade
    f = Fig(sc, (0, -52, 9.0), rot("z", -9) @ rot("y", 17) @ rot("x", 24), "altar"); f.add(box(-20, 20, -7.4, 7.4, -7, 5), "marble", "block", False, lambda R, N, P: dict(add=np.where((np.abs(np.abs(R[:, 0]) - 10) < .7) & (N[:, 1] < -.5), -.2, 0) + np.where(np.abs(R[:, 0] - 3 - np.sin(R[:, 2] * .9) * 1.6) < .7, -.42, 0)), line=.6); f.add(box(-23, 23, -9.4, 9.4, 5, 8.6), "marble", "slab", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 0] - 3 - np.sin(R[:, 1] * .9) * 1.6) < .7, -.42, .04)), boost=.08, line=.6)
    V, F = [], []
    for i in range(13):
        for j in range(9): x = -9 + i * 1.5; u = j / 8; V.append((x + math.sin(u * 4 + i * .3) * .8, -9.9 - 2.0 * u + .7 * math.sin(i * 1.1 + u * 2), 9.0 - 15 * u))
    for i in range(12):
        for j in range(8): a, b = i * 9 + j, (i + 1) * 9 + j; F += [(a, a + 1, b + 1), (a, b + 1, b)]
    f.add((V, F), "velvet", "cloth", True, lambda R, N, P: dict(mat=np.where(R[:, 2] < -3.6, MI["gold"], MI["velvet"]), add=np.sin(R[:, 0] * 1.4) * .10), boost=.12, line=.6)
    cup = Fig(sc, (-12, -100, 4.0), rot("z", 20) @ rot("y", 82) * 1.35, "cup"); cup.add(lathe(0, 0, -7, [(3.4, 0), (1.2, 1.4), (1.0, 5), (1.8, 6), (4.0, 8.4), (4.4, 12.6), (3.6, 12.6), (3.0, 9)], 16), "gold", "cup", boost=.08)
    sword(sc, (17, -76, 31), rot("y", 187) @ rot("z", 8), "relic", 1.15); sc.parts[-4]["boost"] = .14
    for i, (x, y, s) in enumerate(((44, -46, 7), (54, -38, 8), (-45, -38, 6))): boulder(sc, x, y, s * .5, s * 1.2, s, s * .85, "marble", f"rub{i}", i, -.03, 6, 4)
    for x0, y0, n in ((-30, -74, 3), (34, -88, 3), (-60, -62, 3), (62, -78, 3)):
        for i in range(n): candle(sc, x0 + (i - 1) * 7, y0 + (i % 2) * 6, 0, 6 + 4 * (i % 2), f"cd{x0}{i}")
        sc.lamp((x0, y0 - 8, 12), .72, 20, True, False)
    sc.lamp((0, -20, 84), .5, 60, False, False); sc.lamp((3, -56, 60), .62, 40, False, False)
    # the light through the broken panes: everything it crosses is a tone or so brighter, woven at its edges
    for p in sc.parts:
        if p["name"].startswith(("fl", "wax")): continue
        old = p["paint"]
        def lit(R, N, P, old=old, wall_=p["name"] == "wall"):
            d = dict(old(R, N, P)) if old else {}; c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); on = beam(c, r) & (~wall_ | (np.hypot(R[:, 0], R[:, 2] - WZ) > WR)); e = 15 + (r - 46) * .20 - np.abs(c - (r - 46) * .06); d["add"] = np.broadcast_to(d.get("add", 0.0), len(R)) + np.where(on, .20 * ss(e, 0, 9) * (1 - ss(r, 96, 150) * .45), 0); return d
        p["paint"] = lit
    sc.shafts = [(lambda X, Y: ss(Y, 40, 66) * (1 - ss(Y, 96, 158) * .8) * ss(14 + (Y - 46) * .22 - np.abs(X - (Y - 46) * .10), 0, 12) * (.62 + .38 * ss(np.abs(np.mod((X - (Y - 46) * .10) / (14 + (Y - 46) * .22) * 2.6 + .2, 1) - .5), .05, .4)) , 1.1)]
    sparks(sc, [(int(-12 + 26 * float(h1(i * 3.3 + 2))), int(62 + 50 * float(h1(i * 7.9))), ["w"]) for i in range(11)], dict(w="e6fff0")); 


# =========================================================== the rogue's den ===
def rogue(sc, x, y, h, grp, mat="cloak", s=1.0, lean=0):
    f = Fig(sc, (x, y, 0), rot("y", lean) * s, grp); f.add(loft([(0, 13, 8, 0, 0, 2.2), (h * .55, 13, 7.4, 0, 0, 2.2), (h * .72, 10.4, 6.6, 0, 0, 2.1), (h * .78, 5, 5, 0, 0, 2)]), mat, "robe", True, cloth(0, 6, .12, x)); z = h * .86
    f.add(loft([(z - 9, 7.4, 7.0, 0, .6, 2.0), (z - 3, 7.4, 7.6, 0, .4, 2.0), (z + 4, 6.0, 6.6, 0, .8, 2.0), (z + 9, 2.4, 3.0, .4, 2.6, 2.0), (z + 10.5, .4, .6, .8, 3.6, 2)], 22), mat, "hood", True, lambda R, N, P: dict(mat=np.where((np.hypot(R[:, 0] / 5.0, (R[:, 2] - z + 1.4) / 6.2) < 1) & (R[:, 1] < 0), MI["hole"], MI[mat]), add=np.where(np.abs(np.hypot(R[:, 0] / 5.0, (R[:, 2] - z + 1.4) / 6.2) - 1.1) < .13, .16, 0)), boost=.05)
    return f, z


def rogues_den(sc, ph=0):
    sc.R0 = 140; sc.amb, sc.key_i = .085, .05
    V, F = quad(-84, 84, 0, 160, 40); sc.add((V, F), "stone", "wall", "wall", False, bricks(9.4, 17, seed=13), boost=-.03)
    floor(sc, -84, 84, -110, 40, 0, planks(12, "x", "y", 7, 1, "wood2", 70), mat="wood2", boost=-.02)
    for x in (-58, 0, 58): sc.add(box(x - 4, x + 4, 30, 40, 0, 150), "wood2", "wall", f"post{x}", False, planks(30, "x", "z", 3, 1, "wood2", 50, False), ink=True) if x else None
    sc.add(box(-84, 84, 26, 40, 128, 136), "wood2", "beam", "beam", False, planks(9, "z", "x", 5, .9, "wood2", 60), ink=True, boost=.03)
    hang(sc, -50, -34, 37, 74, 116, "velvet", "ban", lambda f_: (lambda R, N, P: (lambda d, on: dict(mat=np.where(on, MI["gold"], d["mat"]), add=np.where(on, -.04, d["add"])))(f_(R, N, P), ((np.abs(np.abs(R[:, 0] + 42) - np.abs(R[:, 2] - 98)) < .9) & (np.abs(R[:, 0] + 42) < 5.5)) | (np.abs(np.hypot(R[:, 0] + 42, R[:, 2] - 98) - 1.6) < .5))), tail=5, folds=1.0, seed=2)
    for i, (x, z, a) in enumerate(((37, 100, -5), (46, 82, 6))): g = box(-6, 6, 0, .7, -8, 8); sc.add(move(g, x, 38.4 - i * .2, z, R=rot("y", a)), "paper", f"bill{i}", "p", False, lambda R, N, P: dict(add=np.where((np.abs(R[:, 0]) < 4) & (np.mod(np.floor(R[:, 2]), 3) == 1) & (R[:, 2] < -1), -.34, np.where((np.hypot(R[:, 0], R[:, 2] - 3) < 2.6), -.30, 0))), g[0], ink=True, boost=-.05)
    # the guild, round the table
    for x, y, h, m, e, s in ((0, 6, 76, "cloak", 1, 1.0), (-27, 0, 68, "velvet2", 1, .96), (27.5, 1, 70, "clothi", 1, .96), (-53, 10, 70, "cloak2", 1, .95), (53, 10, 66, "cloak", 1, .95)):
        f, z = rogue(sc, x, y, h, f"rg{x}", m, s, -x * .05); c, r = sc.at(f.w(0, -5, z - 1.4)); eyes(sc, [(round(c) - 2, round(r), 1)], dict(y="ffb43a"))
    # the table and the take
    TX, TY, TZ = 0, -34, 30; q = lathe(TX, TY, TZ - 4, [(1, 0), (45, 0), (45, 4), (.1, 4.05)], 44); V = np.array(q[0]); V[:, 1] = TY + (V[:, 1] - TY) * .62; pl = planks(9, "y", "x", 6, 1.0, "wood", 60); sc.add((V, q[1]), "wood", "table", "top", False, lambda R, N, P: (lambda d: dict(d, mat=np.where((np.hypot(R[:, 0] - TX, (R[:, 1] - TY) / .62) > 42.6) & (N[:, 2] > .5), MI["iron"], np.where(N[:, 2] > .5, d["mat"], MI["wood2"]))))(pl(R, N, P)), ink=True, boost=.05); sc.add(lathe(TX, TY, 0, [(17, 0), (16, 3), (7, 7), (6, 26)], 20), "wood2", "table", "leg", True, ink=True)
    pt = lambda c, sd: (lambda R, N, P: dict(add=(sp(R[:, 0] / 1.3 + R[:, 1] * .3, R[:, 2] / .9 + R[:, 1] * .4, sd) - .5) * .62))
    for i, (x, y, a, b, c) in enumerate(((17, -26, 12.5, 7, 9), (29, -32, 8, 5, 4.6), (7, -21, 6, 4, 4))): sc.add(ball(x, y, TZ, a, b, c, 1, 26, 12), "coin", "hoard", f"hp{i}", True, pt(0, i), ink=True, boost=.02)
    for i, (x, y, n) in enumerate(((-6, -22, 4), (-13, -26, 6), (-21, -28, 3), (24, -44, 3), (33, -42, 2), (17, -46, 1), (-35, -36, 2))): stack(sc, x, y, TZ, n, 3.2, f"st{i}")
    g = box(-13, 13, -7.6, 7.6, 0, .5); sc.add(move(g, -13, -44, TZ + .1, R=rot("z", 9)), "paper", "map", "map", False, lambda R, N, P: dict(mat=np.where((np.hypot(R[:, 0] - 6, R[:, 1] - 1) < 1.6), MI["red"], MI["paper"]), add=np.where(np.abs(R[:, 1] - 3 * np.sin(R[:, 0] * .5)) < .7, -.36, np.where((np.abs(np.abs(R[:, 0]) - 11) < .6) | (np.abs(np.abs(R[:, 1]) - 6.2) < .5), -.22, .04))), g[0], ink=True)
    def dagger(x, y, a, b, grp, s=.72): sword(sc, (x, y, TZ + 21 * s + 0), rot("y", 180 + a) @ rot("z", b), grp, s * .86); sc.parts[-4]["boost"] = .16
    dagger(-10, -45, 9, 12, "dg1", .84); dagger(35, -26, -13, -14, "dg2", .7)
    for i, (x, y, a) in enumerate(((3, -50, 20), (8.6, -47, 50))): g = box(-2.2, 2.2, -2.2, 2.2, 0, 4.4); sc.add(move(g, x, y, TZ + .1, R=rot("z", a)), "bone", f"die{i}", "die", False, lambda R, N, P: dict(add=np.where((np.abs(R[:, 0]) < .7) & (np.abs(R[:, 2] - 2.2) < .8), -.7, 0)), g[0], ink=True, boost=.08)
    cup = Fig(sc, (-30, -26, TZ), np.eye(3), "mug"); cup.add(lathe(0, 0, 0, [(3.4, 0), (3.2, 1), (3.0, 8), (3.4, 9), (2.6, 9)], 14), "wood", "mug", False, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 2] - 2) < .8) | (np.abs(R[:, 2] - 7) < .8), MI["iron"], MI["wood"])), boost=.06); skull(sc, 39, -30, TZ, .6, "sk"); crys = Fig(sc, (12, -30, TZ + 8), rot("z", 20), "gem"); crys.add(loft([(0, .3, .3, 0, 0, 2), (3, 3.4, 3.4, 0, 0, 2), (4.6, 2.2, 2.2, 0, 0, 2), (4.7, .1, .1, 0, 0, 2)], 6), "glassr", "gem", False, boost=.36)
    # in front: sacks and a strongbox
    for x, y, s, m in ((-46, -70, 1.05, "leather"), (-60, -62, 1.2, "hide"), (50, -72, 1.1, "leather")): item_in(sc, lambda t, m=m: goods.sack(t, 11, m), x, y, 0, f"sack{x}", s)
    lantern(sc, 0, -34, 118, 44); sc.lamp((0, -34, 104), 1.7, 50); sc.lamp((0, -76, 44), .62, 34, True, False); sc.lamp((16, -48, 44), .36, 16, True, False)
    eyes(sc, [(-38, 34, 1), (24, 27, 1), (-20, 22, 2), (48, 46, 1)], dict(y="8f6022"))


# =========================================================== tendencies: the hunter's mark ===
def tendencies(sc, ph=0):
    sc.R0 = 122; sc.amb, sc.key_i = .12, .10; CZ = 60
    def wood(c, r, b):
        t = .8 + np.clip(1 - np.hypot(c / 1.1, r - 66) / 78, 0, 1) * 2.1 + (vnoise(c / 14, r / 10, 5) - .5) * 1.3; s = (np.clip(t, 0, 3.4) + b)
        for k in range(19): x = -74 + k * 8.2 + float(h1(k * 3.9) - .5) * 6; w = 1.0 + 2.2 * float(h1(k * 7.3)); on = np.abs(c - x - np.sin(r / 15 + k * 2) * 2.0) < w * (1 + np.clip((r - 90) / 30, 0, 1)); s = np.where(on, np.maximum(s - 1.2 - (w > 2.2) * .8 + (vnoise(c * 1.4, r / 9, k) - .5) * .5, 0), s); br = (np.abs(r - 58 + 34 * h1(k * 2.3) - np.abs(c - x) * (-.9)) < .9) & (np.abs(c - x) < 12 * h1(k * 5.5)) ; s = np.where(br, np.maximum(s - 1.4, 0), s)
        return ALWAYS(len(c), "amber"), np.clip(s, 0, 5)
    backdrop(sc, wood)
    grass = lambda R, N, P: dict(add=(vnoise(R[:, 0] / 8, R[:, 1] / 5, 3) - .5) * .30 + np.where(sp((R[:, 0]) / 2, (R[:, 1]) / 3, 0) > .9, .13, 0)); floor(sc, -84, 84, -150, 30, 0, grass, mat="earth")
    # an old standing stone, and the mark burning in it
    pts = [(-27, -2), (-28, 30), (-25.5, 62), (-26.5, 88), (-19, 99), (-8, 101), (-3, 97), (6, 104), (17, 101), (25, 90), (24.5, 60), (28, 28), (27, -2)]
    def mark(R, N, P):
        x, z = R[:, 0], (R[:, 2] - CZ) * .9063; d = np.hypot(x, z); a = np.arctan2(z, x); q = sp((x) / 3.2, (R[:, 2]) / 3.6, 0); t = (q - .5) * .26 - ss(vnoise(x / 7, R[:, 2] / 7, 4), .55, .75) * .10; front = N[:, 1] < -.6; m = ALWAYS(len(x), "granite"); g = vnoise(x / 6, R[:, 2] / 5, 9) * .7 + vnoise(x / 1.6, R[:, 2] / 1.4, 19) * .3; mo = front & (g > .60); m = np.where(mo, MI["moss"], m); t = np.where(mo, (sp(x / 1.2, R[:, 2] / 1.0, 6) - .5) * .4 - .06, t)
        dg = np.abs(np.abs(x) - np.abs(z)) * .7071 < 1.0; up = (np.minimum(np.abs(x), np.abs(z)) < 1.4); on = (np.abs(d - 19) < 1.7) | (np.abs(d - 9.6) < 1.5) | (d < 3.2) | (up & (d > 9.6) & (d < 25)); near = ((np.abs(d - 19) < 3.4) | (np.abs(d - 9.6) < 3.2)) & ~on
        lick = np.where(vnoise(x / 3, z / 3, 7) > .5, .18, 0); m = np.where(front & on, MI["copper"], np.where(front & near, MI["hole"], m)); t = np.where(front & on, np.clip(.16 - d * .008 + lick, -.5, .34), np.where(front & near, 0, t)); return dict(mat=m, add=t)
    sc.add(move(slab(pts, 15), 0, 0, 0), "granite", "stone", "stone", False, mark, ink=True)
    for i, (x, y, a, b, c) in enumerate(((-32, -8, 9, 7, 8), (31, -10, 11, 8, 9), (-20, -16, 6, 5, 4.4), (19, -17, 5, 4, 3.6), (44, -4, 8, 6, 14), (-47, -4, 8, 6, 17), (62, 4, 9, 7, 20), (-66, 4, 9, 7, 13))): boulder(sc, x, y, c * .4, a, b, c, "granite", f"st{i}", i, -.02, 7, 5)
    for i, p in enumerate((((-60, -20, 0), (-58, -20, 40), (-62, -20, 80), (-56, -20, 130)), ((58, -24, 0), (61, -24, 38), (56, -24, 78), (62, -24, 130)), ((-59, -20, 58), (-44, -22, 74), (-38, -22, 96)), ((59, -24, 52), (46, -24, 68), (41, -24, 92)), ((-60, -20, 84), (-46, -20, 100), (-30, -20, 104)), ((57, -24, 80), (44, -24, 104), (28, -24, 110)))): sc.add(tube(p, lambda t, i=i: (6.0 if i < 2 else 3.4) * (1 - t * .7) + .4, 10), "dark", f"tr{i % 2}", f"t{i}", True, strands(2.2, 2, .12, i), ink=True, boost=.03)
    # offerings: antlers, bones, a spear and a bow left against it
    skull(sc, 0, -30, 0, 1.15, "beast")
    for s in (-1, 1):
        for j, p in enumerate((((3.6, -29, 9), (9, -29, 13), (12, -29, 20), (10, -29, 27)), ((9, -29, 13), (15, -29, 15), (18, -29, 20)), ((11.4, -29, 19), (16, -29, 22), (18, -29, 28)))): sc.add(tube([(s * x, y, z) for x, y, z in p], lambda t: 1.35 * (1 - t) + .3, 7), "bone", "beast", f"an{s}{j}", ink=True, boost=-.04)
    sc.add(tube([(-25, -14, 0), (-17, -9.4, 74)], .95, 8, bend=False), "wood", "spear", "haft", ink=True, boost=.10); g = slab([(-2.6, 0), (0, 11), (2.6, 0), (0, -2)], 1.2); sc.add(move(g, -16.9, -9.4, 74, R=rot("y", 6)), "steel", "spear", "tip", False, None, g[0], ink=True, boost=.12)
    sc.add(tube([(27, -14, 2), (33, -13, 18), (32, -11, 36), (22, -9.6, 50)], lambda t: .7 + .9 * math.sin(math.pi * t), 8), "hide", "bow", "bow", ink=True, boost=.14); sc.add(tube([(27, -14, 2), (22, -9.6, 50)], .35, 5, bend=False), "linen", "bow", "str", ink=False, boost=-.1)
    tufts_at(sc, [(-70 + i * 5.3, -20 - 100 * float(h1(i * 3.1)), 0) for i in range(28)], "earth", "gr", 8, seed=2, boost=.06)
    for i in range(24): x = -76 + i * 6.6; q = float(h1(i * 4.1)); boulder(sc, x, -92 - 8 * q, -3 + 3 * q, 8, 6, 9 + 5 * q, "sil", "brush", i, .10, 7, 5)
    tufts_at(sc, [(-72 + i * 4.6, -104, 0) for i in range(32)], "sil", "brush2", 12, seed=9, boost=.14)
    sc.lamp((0, -26, CZ), 1.15, 32, True, False); sc.lamp((0, -58, 14), .7, 30, True, False); sc.lamp((0, -96, 26), .35, 40, True, False)
    eyes(sc, [(-46, 92, 1), (41, 86, 1), (-66, 104, 1), (64, 108, 1), (-31, 141, 0), (22, 145, 0), (-3, 150, 1), (52, 143, 1), (-58, 147, 1), (34, 70, 2), (-37, 72, 2)])
    sparks(sc, [(int(-24 + 48 * float(h1(i * 3.3 + 4))), int(14 + 70 * float(h1(i * 7.1))), ["o"] if i % 3 else ["y"]) for i in range(16)], dict(o="cc6424", y="ffc684"))


# =========================================================== boons: three blessings over the horde ===
def boons(sc, ph=0):
    sc.R0 = 96; sc.amb, sc.key_i = .10, .10; G = ((-21, 48, "silver", "cdd6dc"), (0, 30, "glassb", "86cdf0"), (21, 48, "shard", "bda0ff"))
    def sky(c, r, b):
        t = .5 + r / 96 * 1.5 + (vnoise(c / 20, r / 7, 14) - .5) * 1.4; m = ALWAYS(len(c), "void"); x = np.zeros(len(c))
        for gx, gy, _, _ in G: d = np.hypot(c - gx, r - gy); a = np.arctan2(r - gy, c - gx); ray = 1 - ss(np.abs(np.mod(a / (2 * math.pi) * 12 + .25, 1) - .5), .03, .26); x = np.maximum(x, np.clip(1 - d / 30, 0, 1) * 3.0 + ray * ss(d, 9, 15) * 1.1 * np.clip(1.4 - d / 30, 0, 1))
        s = (np.clip(t + x, 0, 4.6) + b); s = np.maximum(s, stars(c, r, .010) * 5 * (x < .5) * (r < 80))
        for gx, gy, _, _ in G: s = s + ss(r, gy + 8, gy + 20) * (1 - ss(np.abs(c - gx), .5, 2.5 + (r - gy) * .12)) * .7
        return m, np.clip(s, 0, 5)
    backdrop(sc, sky)
    for gx, gy, mat, _ in G:                                                                   # cut stones: a crown, a girdle, a long point
        z = (sc.R0 - gy + 14 * sc.se) / sc.ce; big = 1.25 if gx == 0 else 1.0; g = loft([(-13.5, .3, .3, 0, 0, 2), (0, 7.2, 7.2, 0, 0, 2), (4.4, 7.2, 7.2, 0, 0, 2), (12.5, .3, .3, 0, 0, 2)], 6)
        def facet(R, N, P, mat=mat): k = N @ unit((-.5, -.62, .6)); a = np.arctan2(R[:, 1], R[:, 0]); e = np.abs(np.mod(a / (math.pi / 3), 1) - .5) > .465; return dict(add=-.06 + np.clip(k, -.3, 1) * .38 + np.where(e | (np.abs(R[:, 2] - 4.4) < .32) | (np.abs(R[:, 2]) < .32), .16, 0))
        sc.add(move(g, gx, -14, z, R=rot("z", 20), s=big), mat, f"gem{gx}", "gem", False, facet, g[0], ink=True, cast=False, line=9)
        sc.add(ring((gx, -14, z + 1.5), 11.8 * big, .95, "z", 34), "rune", f"halo{gx}", "h", True, lambda R, N, P: dict(add=(vnoise(np.arctan2(R[:, 1] + 14, R[:, 0] - gx) * 3, R[:, 0] * 0, 4) - .4) * .7), cast=False)
        sc.lamp((gx, -30, z), .95, 36, False, False)
    # the horde, rank behind rank
    kinds = 4
    for row in range(6):
        y = 20 - row * 34; sz = 1.85 + row * .08; n = 8
        for i in range(n):
            q = [float(h1(row * 13.7 + i * 7.9 + j * 3.1)) for j in range(6)]; x = -84 + i * 22 + (row % 2) * 11 + (q[0] - .5) * 5; k = int(q[1] * kinds); yy = y; zz = -21 + q[3] * 8; gp = f"h{row}_{i}"; f = Fig(sc, (x, yy, zz), rot("z", (q[4] - .5) * 40) * sz, gp); m = ("dark", "cloak2", "dark", "lead")[int(q[4] * 4)]; bst = -.05 + row * .012
            f.add(loft([(-14, 7, 4.6, 0, 0, 2.2), (6, 7.2, 4.4, 0, 0, 2.2), (10.6, 5.6, 3.8, 0, 0, 2.1), (12.4, 2.6, 2.6, 0, 0, 2)], 16), m, "body", True, cloth(0, 4, .10, q[5] * 9), boost=bst, line=.8)
            f.add(ball(0, -.6, 16, 3.7, 3.8, 4.2, U=12, Vn=9), "bone" if k in (0, 1) else "skin" if k == 2 else "dark", "head", True, boost=bst - .06)
            if k == 1: f.add(loft([(16.4, 4.4, 4.5, 0, -.2, 2), (20.4, 3.2, 3.4, 0, 0, 2), (22, .4, .4, 0, 0, 2)], 14), "iron", "helm", False, boost=bst + .04)
            if k == 3:
                f.add(loft([(12, 4.8, 4.8, 0, .6, 2), (18, 4.6, 5.0, 0, .6, 2), (22.6, .6, 1.4, 0, 2.0, 2)], 14), "cloak", "hood", True, lambda R, N, P: dict(mat=np.where((np.hypot(R[:, 0] / 3.2, (R[:, 2] - 16) / 3.6) < 1) & (R[:, 1] < 0), MI["hole"], MI["cloak"])), boost=bst)
            if k == 2:
                for s in (-1, 1): f.add(tube([(s * 3, 0, 18.4), (s * 6, 0, 20.6), (s * 5.4, 0, 24)], lambda t: 1.3 * (1 - t) + .2, 7), "bone", f"horn{s}", boost=bst)
            if q[5] > .52: hx = 7.6 if q[0] > .5 else -7.6; f.add(tube([(hx, -2, -6), (hx * 1.06, -2, 31)], .65, 6, bend=False), "wood", "pole", boost=bst + .06); g = [slab([(-2.0, 0), (0, 7.4), (2.0, 0)], .9), slab([(0, -1), (6 * np.sign(hx), 1.4), (5 * np.sign(hx), 5.6), (0, 4.6)], .9)][int(q[2] * 2)]; f.add(move(g, hx * 1.06, -2, 30), "iron", "tip", False, boost=bst + .16)
            c, r = sc.at(f.w(0, -4.6, 16.2)); sc.stamps.append((["r.r"], round(c) - 1, round(r), dict(r="f0502c" if q[1] > .3 else "ffb43a")))
    # what a hand reached up for: nothing between them and the light but the ranks
    sparks(sc, [(int(-40 + 80 * float(h1(i * 3.3 + 1))), int(16 + 58 * float(h1(i * 7.7))), ["w"]) for i in range(10)], dict(w="f3ebff", v="8a62ea"))


# =========================================================== arms & relics: the trophy wall ===
def items(sc, ph=0):
    sc.R0 = 134; sc.amb, sc.key_i = .11, .06; MZ = 36
    wall_with(sc, 0, -84, 84, 0, 150, [(0, 20, 4, 9)], bricks(9.4, 17, seed=23), dep=15, trim=5.5, step=.7)
    # the hearth under it
    def fire(R, N, P): c, r = P[:, 0], sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce); n = vnoise(c / 3.6, r / 5.4, 4) * .6 + vnoise(c / 1.8, r / 3.0, 9) * .4; return dict(add=tone((np.clip(4.6 - (R[:, 2] - 4) * .16 - np.abs(R[:, 0]) * .10 + (n - .5) * 4.4, 0, 5) + bay(c, r) * .6)))
    sc.add(quad(-22, 22, 0, 34, 12), "fire", "hearth", "fire", False, fire, cast=False); sc.add(ball(0, 8, 4, 17, 7, 5, 1, 26, 10), "ember", "hearth", "coals", True, embers, cast=False, line=9)
    for i, (x, a) in enumerate(((-7, 14), (6, -12), (0, 3))): sc.add(move(tube([(-11, 0, 0), (11, 0, 0)], 2.6, 9, bend=False), x * .6, 1 - i * 1.5, 7 + (i == 2) * 4.4, R=rot("y", a)), "wood2", "hearth", f"log{i}", False, ink=True, boost=.06, line=.5)
    # the mantel
    sc.add(box(-46, 46, -15, 0, MZ - 5, MZ), "wood", "mantel", "shelf", False, planks(20, "y", "x", 2, 1, "wood", 60, False), ink=True, boost=.08, line=.6); sc.add(box(-43, 43, -11, 0, MZ - 8.4, MZ - 5), "wood2", "mantel", "mould", False, ink=True, boost=.04, line=.6)
    for s in (-1, 1): sc.add(box(s * 33 - 5, s * 33 + 5, -9, 0, 0, MZ - 8), "stone", f"jamb{s}", "jamb", False, bricks(7, 9, seed=8 + s, rough=.8), ink=True, boost=.04); sc.add(box(s * 33 - 6.4, s * 33 + 6.4, -10.6, 0, 0, 5), "stone", f"jamb{s}", "foot", False, ink=True, boost=.08)
    # the cloth, the crossed blades, the shield
    DI = lambda f_: (lambda R, N, P: (lambda d: dict(d, mat=np.where((np.abs(R[:, 0]) > 25.6), MI["gold"], np.where(np.abs(np.mod(R[:, 0] + 6, 12) - 6) + np.abs(np.mod(R[:, 2] + 7, 14) - 7) < 2.2, MI["gold"], d["mat"])), add=d["add"] - np.where(np.abs(R[:, 0]) > 25.6, .10, np.where(np.abs(np.mod(R[:, 0] + 6, 12) - 6) + np.abs(np.mod(R[:, 2] + 7, 14) - 7) < 2.2, .16, 0))))(f_(R, N, P)))
    hang(sc, -27.5, 27.5, -2.4, 46, 125, "velvet", "cloth", DI, tail=0, folds=3.0, wave=.9, seed=2)
    for s in (-1, 1): R = rot("y", -s * 41) @ np.diag([1.05, 1.0, 1.85]); sword(sc, tuple(np.array([0, -7.4 - (s > 0) * 1.6, 83]) - R @ np.array([0, 0, 18.5])), R, f"sw{s}"); sc.parts[-4]["boost"] = .14
    t = Scene(); goods.shield(t); RR = rot("z", -14); sz = 1.16
    for p in t.parts: V = (p["V"] @ RR.T) * sz; sc.parts.append(dict(p, V=V + [0, -13, 83 - 18.5 * sz], grp="shield", ink=True, boost=p["boost"] + .06))
    # what stands on the mantel: a crown, a draught, a gem, a scroll, a skull, candles
    y = -8; n = 120; V, F = [], []; r = 7.4; cx = -17.5
    for i in range(n): a = 2 * math.pi * i / n; pk = 6.0 * max(0, 1 - abs(((a * 3 / math.pi) % 1) - .5) * 3.0); V += [(cx + r * math.cos(a), y + r * .8 * math.sin(a), MZ + .2), (cx + (r + .7) * math.cos(a), y + (r + .7) * .8 * math.sin(a), MZ + 5.0 + pk)]
    for i in range(n): a, b = i * 2, ((i + 1) % n) * 2; F += [(a, b, b + 1), (a, b + 1, a + 1)]
    sc.add((V, F), "gold", "crown", "crown", False, lambda R, N, P: dict(mat=np.where((np.abs(np.mod(np.arctan2(R[:, 1] - y, R[:, 0] - cx) / (math.pi / 3) + .5, 1) - .5) < .13) & (np.abs(R[:, 2] - MZ - 2.6) < 1.1), MI["glassr"], MI["gold"]), add=np.where((np.abs(np.mod(np.arctan2(R[:, 1] - y, R[:, 0] - cx) / (math.pi / 3) + .5, 1) - .5) < .13) & (np.abs(R[:, 2] - MZ - 2.6) < 1.1), .2, .05)), ink=True, line=1.4)
    bottle(sc, -4.5, y, MZ, "shard", 13, 3.9, "potion"); sc.add(lathe(-4.5, y, MZ + 13, [(1.6, 0), (1.4, 2.2), (.1, 2.3)], 9), "wood", "potion", "cork", ink=True, boost=.1)
    g = loft([(0, .4, .4, 0, 0, 2), (5.6, 4.6, 4.6, 0, 0, 2), (8.6, 3.0, 3.0, 0, 0, 2), (8.7, .1, .1, 0, 0, 2)], 6); sc.add(move(g, 7.5, y, MZ + .2, R=rot("z", 14)), "glassg", "emerald", "gem", False, lambda R, N, P: dict(add=np.where(N[:, 0] < -.2, .30, np.where(N[:, 2] > .6, .42, .10))), g[0], ink=True)
    sc.add(tube([(14.5, y, MZ + 2.4), (26, y - 2, MZ + 2.4)], 2.4, 12, bend=False), "paper", "scroll", "roll", True, lambda R, N, P: dict(mat=np.where(np.abs(R[:, 0] - 20.2) < 1.0, MI["scarlet"], MI["paper"]), add=np.where(np.abs(R[:, 0] - 20.2) < 1.0, .1, np.where(np.mod(np.floor(R[:, 0]), 4) == 0, -.08, 0))), ink=True, boost=.02)
    for i, (x, h) in enumerate(((-31.5, 9), (-36.5, 5.4), (31.5, 8), (37, 11))): candle(sc, x, y, MZ, h, f"cd{i}")
    skull(sc, 43, y, MZ, .62, "sk") if False else None
    # the wide picture's walls: racks of arms
    for s, x in ((-1, -60), (1, 60)):
        sc.add(box(x - 12, x + 12, -3, 0, 92, 95), "wood", f"rack{s}", "bar", False, planks(9, "z", "x", 3, .9, "wood", 40), ink=True, boost=.08); sc.add(box(x - 12, x + 12, -3, 0, 40, 43), "wood", f"rack{s}", "bar2", False, planks(9, "z", "x", 4, .9, "wood", 40), ink=True, boost=.08)
        for j, dx in enumerate((-7, 7)): sc.add(tube([(x + dx, -4.4, 18), (x + dx, -4.4, 112)], 1.3, 8, bend=False), "wood", f"arm{s}{j}", "haft", ink=True, boost=.05); g = [slab([(-2.8, 0), (0, 15), (2.8, 0), (0, -2)], 1.4), slab([(0, -2), (7, -5), (8.6, 3), (7, 11), (0, 8)], 1.4), slab([(-.9, -2), (-5, 4), (-4, 11), (-2.4, 5), (0, 15), (2.4, 5), (4, 11), (5, 4), (.9, -2)], 1.2)][(j + (s > 0)) % 3]; sc.add(move(g, x + dx, -4.6, 108, s=1.5), "steel", f"arm{s}{j}", "head", False, None, g[0], ink=True, boost=.10)
    def rug(R, N, P, fl=bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)):
        d = fl(R, N, P); on = (np.abs(R[:, 0]) < 48) & (R[:, 1] < -26); e = on & ((np.abs(R[:, 0]) > 44) | (R[:, 1] > -30)); d["mat"] = np.where(e, MI["gold"], np.where(on, MI["velvet"], d["mat"])); d["add"] = np.where(e, -.10, np.where(on, (sp(R[:, 0] * 1.6, R[:, 1] * 1.6, 3) - .5) * .12 + np.where(np.abs(np.mod(R[:, 0] + 8, 16) - 8) / 8 + np.abs(np.mod(R[:, 1] + 58, 20) - 10) / 10 < .42, .16, 0) - np.where(np.abs(np.abs(np.mod(R[:, 0] + 8, 16) - 8) / 8 + np.abs(np.mod(R[:, 1] + 58, 20) - 10) / 10 - 1) < .09, .16, 0), d["add"])); return d
    floor(sc, -84, 84, -114, 0, 0, rug); sc.add(box(-84, 84, -1, 0, -1, 4.6), "stone", "wall", "skirt", False, bricks(9, 17, seed=3), boost=.04, line=.6)
    sc.lamp((0, -12, 12), 1.15, 26, True, False); sc.lamp((-34, -22, MZ + 14), .95, 34); sc.lamp((34, -22, MZ + 15), .95, 34); sc.lamp((0, -60, 88), .46, 56, True, False)


SCENES = dict(depths=(depths, 25), bonefields=(bonefields, 25), eclipse_spire=(eclipse_spire, 25), fallen_cathedral=(fallen_cathedral, 25), rogues_den=(rogues_den, 32), tendencies=(tendencies, 25), boons=(boons, 25), items=(items, 25))
