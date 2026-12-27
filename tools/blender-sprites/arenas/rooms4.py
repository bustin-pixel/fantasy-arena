"""A room that belongs to no dungeon: the treasure goblin's hideout, which only his map leads to."""
from props import *
from rooms3 import lantern
mats({"denearth": under("5c4632", w=(1.08, .90, .68), c=(.94, .88, .84)), "denfloor": under("665340", w=(1.06, .92, .74), c=(.98, .92, .84), s=.90), "denbrick": S2("6a4436"), "propw": both("6a4a30"), "rootw": both("54402e"),
      "patcht": both("37686a"), "patchm": both("96702c"), "patchr": both("803034"), "patchc": both("8c7c60"), "patchp": both("5e4566"), "bottle": both("3c6444"), "sacking": both("7c6240"), "coindim": ("1a1009 372513 5a411f 82622b ae883c d8b45a", None)})
CLOTHS = ("patchc", "patcht", "patchm", "patchr", "patchp")


class Thing(Fig):
    """a frame whose parts are drawn at size s, while their paint still counts in the thing's own measure"""
    def __init__(f, sc, p, grp, s=1.0, R=None): Fig.__init__(f, sc, p, R, grp); f.s = s
    def add(f, geo, mat, name, smooth=True, paint=None, **k): k.setdefault("ink", True); f.sc.add(move(geo, *f.at, R=f.R, s=f.s), mat, f.grp, name, smooth, paint, geo[0], **k)
def mended(u0, w, base=0, size=10.0, seed=1.0, amt=.62, kinds=4):
    """cloth that is more patch than cloth. u0, w: where it starts and how wide it hangs now, so the patches go with it when it is pulled aside; kinds: how many stuffs it was mended with"""
    def wrap(fn):
        def f(R, N, P):
            d = fn(R, N, P) if fn else {}; u, v = (R[:, 0] - u0) / w[0] * w[1], R[:, 2]; j = np.floor(v / (size * 1.25)); u = u + h1(j * 3.7 + seed) * size; i = np.floor(u / size); g = h1(i * 5.7 + j * 9.3 + seed); k = np.floor(h1(i * 2.9 + j * 4.1 + seed * 3) * kinds).astype(int); lu, lv = u - i * size, (v - j * size * 1.25) * CE; names = [c for n, c in enumerate(CLOTHS) if n != base]
            on = g < amt; m = np.where(on, np.array([MI[c] for c in names])[k], MI[CLOTHS[base]]); hem = on & ((lu < 1) | (lv < 1)); st = on & ~hem & ((lu < 2) | (lv < 2)) & (np.mod(np.floor(lu) + np.floor(lv), 3) == 0); a = d.get("add", 0) + np.where(on, (h1(i * 7.1 + j * 1.3) - .5) * .10, 0); return dict(mat=m, add=np.where(hem, a - .16, np.where(st, a + .22, a)))
        return f
    return wrap


# ------------------------------------------------------------------ what he has carried home
def portrait(sc, x, z, s, tilt, who=0):
    """somebody important, in a gilt frame. The moustache was not the painter's"""
    f = Thing(sc, (x, -4, z), f"port{x:.0f}", s, rot("y", tilt)); W, H_ = 20, 25
    def pic(R, N, P):
        u, v = R[:, 0], R[:, 2] * CE; e = np.minimum(W - np.abs(u), (H_ - np.abs(R[:, 2])) * CE); m = np.full(len(R), MI["gold"]); a = np.where(e < 1, .16, np.where(e < 2.2, -.04, np.where(e < 3.2, .12, np.where(e < 4.4, -.20, 0)))); m = np.where((np.abs(u) > W - 5) & (np.abs(v) > H_ * CE - 5), MI["gold"], m); inn = e >= 4.4
        E = lambda cx, cy, rx, ry: inn & (np.hypot((u - cx) / rx, (v - cy) / ry) < 1); put = lambda on, mt, ad: (np.where(on, MI[mt], m), np.where(on, ad, a))
        m, a = put(inn, "clothg", np.where(np.hypot(u + 2, v - 2) < 11, .12, -.04)); m, a = put(E(0, -15, 14, 8.5), ("patchr", "patcht", "patchp")[who % 3], np.where(np.abs(u) < 1.2, -.12, .04)); m, a = put(E(0, -7.4, 6.8, 2.6), "linen", np.where(np.mod(np.floor(u), 2) == 0, .02, -.16))
        m, a = put(E(0, 2.6, 7.4 + (who % 3 == 1) * 1.4, 7.6), ("beard", "fur", "leather")[who % 3], np.where(np.mod(np.floor(u + 20), 3) == 0, -.14, 0)); m, a = put(E(0, .2, 5.4, 6.4), "flesh", np.where(u > 2.6, -.04, .14)); m, a = put(inn & (np.abs(np.abs(u) - 2.4) < .8) & (np.abs(v - 1.6) < .7), "hole", 0); m, a = put(inn & (np.abs(u) < .7) & (v < .6) & (v > -1.6), "flesh", -.12)
        if who % 3 != 1: m, a = put(E(0, 8.6, 7.0, 1.6), "gold", .10); m, a = put(inn & (np.abs(np.mod(u + 6, 4) - 2) < .9) & (v > 8.6) & (v < 11.6) & (np.abs(u) < 6.4), "gold", .14)
        w = np.abs(u); mo = inn & (w < 9.6) & (np.abs(v + 3.4 - np.where(w > 4, ((w - 4) / 5.6) ** 1.6 * 5.4, -.5 * np.sin(w / 4 * math.pi))) < np.interp(w, [0, 1, 4, 9.6], [.6, 1.5, 1.5, .8])); m, a = put(mo, "hole", 0)
        if who % 3 == 1: m, a = put(inn & (np.abs(np.hypot(np.abs(u) - 2.6, v - 1.6) - 2.6) < .6), "hole", 0)
        if who % 3 == 2: m, a = put(inn & (np.abs(np.abs(u) - 5.4 - (v - 7) * .3) < 1.2 - (v - 7) * .14) & (v > 7) & (v < 13), "patchr", .1)
        return dict(mat=m, add=a)
    f.add(slab([(-W, -H_), (W, -H_), (W, H_), (-W, H_)], 3), "gold", "pic", False, pic, boost=.02); f.add(tube([(-9, 1, H_), (0, 1.4, H_ + 8), (9, 1, H_)], .6, 5, bend=False), "rootw", "str", False, line=.3, cast=False)
def armour(sc, c, r, s=1.0, turn=0, v=0):
    """a knight's best suit, holding everybody's coats"""
    p = at(c, r); f = Thing(sc, p, f"arm{c:.0f}", s, rot("z", turn)); f.add(box(-11, 11, -6, 6, 0, 2.6), "propw", "base", False)
    for q in (-1, 1): f.add(tube([(q * 4.6, 0, 3), (q * 5, -.6, 13), (q * 4.2, 0, 25)], lambda t: 2.7 + t * .8, 12), "steel", f"leg{q}", boost=-.14); f.add(ball(q * 5, -2, 14, 3.4, 2.8, 3.0, U=10, Vn=7), "steel", f"kn{q}", boost=-.06, line=.4); f.add(ball(q * 5.2, -3.4, 3.8, 3.0, 5.0, 2.2, U=10, Vn=6), "steel", f"ft{q}", line=.4, boost=-.10)
    f.add(loft([(21, 9.8, 6.8, 0, 0, 2), (28, 7.4, 5.4, 0, 0, 2)], 18), "steel", "skirt", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 3.2) < 1.1, -.24, -.08)))
    f.add(loft([(27, 7, 5, 0, 0, 2), (33, 8.6, 6.6, 0, 0, 2), (40, 10.2, 7, 0, 0, 2), (46, 8, 5.4, 0, 0, 2), (48, 4, 4, 0, 0, 2)], 20), "steel", "chest", True, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 2] - 29) < 1) | (np.abs(np.abs(R[:, 0]) - 5 - (R[:, 2] - 40) * .3) < .7) & (R[:, 2] > 36), MI["brass"], MI["steel"]), add=np.where(np.abs(R[:, 0]) < .8, .12, 0)), boost=-.09)
    for q in (-1, 1): f.add(tube([(q * 11, 0, 44), (q * 18, -1, 43), (q * 25, -2, 46)], 2.6, 10), "steel", f"ar{q}", boost=-.10); f.add(ball(q * 11, 0, 45, 5, 4.8, 4.4, U=12, Vn=8), "steel", f"pd{q}", boost=-.02, line=.5); f.add(ball(q * 26, -2, 47, 3.0, 2.8, 3.0, U=8, Vn=6), "steel", f"gl{q}", boost=-.02, line=.4)
    f.add(ball(0, 0, 53, 5.6, 5.8, 6.6, 1, 14, 10), "steel", "helm", True, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 2] - 53.6) < 1.1) & (np.abs(R[:, 0]) < 4.4) & (R[:, 1] < 0), MI["hole"], np.where((np.abs(R[:, 0]) < .8) & (R[:, 1] < 0), MI["brass"], MI["steel"])), add=np.where((np.abs(np.abs(R[:, 0]) - 2) < .7) & (R[:, 2] < 51) & (R[:, 2] > 48.6), -.3, -.04)))
    hat = Thing(sc, f.w(*(np.array([1.0, 0, 57.6]) * s)), f.grp, s, f.R @ rot("y", 11)); hat.add(lathe(0, 0, 0, [(10.6, .4), (10.2, 1.8), (5.8, 2.0), (5.0, 7.4), (3, 9), (.1, 9.2)], 18), "patchr" if v % 2 == 0 else "patchp", "hat", True, lambda R, N, P: dict(mat=np.where((R[:, 2] > 2) & (R[:, 2] < 4), MI["patchm"], MI["patchr" if v % 2 == 0 else "patchp"])), boost=.04); hat.add(tube([(4, -3, 3), (10, -3, 9), (15, -2, 8)], lambda t: 1.7 * (1 - t) ** .5 + .3, 7), "linen", "plume", boost=.0, line=.3)
    fold = lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] + R[:, 2] * .10, 4.6) < 1.5, -.16, np.where(np.mod(R[:, 0] + R[:, 2] * .10, 4.6) > 3.4, .10, 0)))
    f.add(move(slab([(-26, 46), (-13, 45), (-10, 24), (-13, 16), (-18, 19), (-23, 14), (-28, 20)], 3.4), 0, -4.4, 0), "patcht" if v % 2 == 0 else "patchm", "coat", False, fold, boost=.02, line=.5); f.add(move(slab([(15, 45), (20, 45.6), (21, 25), (20, 22), (15.6, 22)], 2.6), 0, -4, 0), "patchm", "scarf", False, lambda R, N, P: dict(mat=np.where(np.mod(R[:, 2], 7) < 3.2, MI["linen"], MI["patchm"]), add=np.where(np.mod(R[:, 2], 7) < 3.2, -.14, 0)), line=.5)
    return f.w(*(np.array([26.0, -5, 38]) * s))
def harp(sc, c, r, s=1.0, turn=0):
    f = Thing(sc, at(c, r), f"harp{c:.0f}", s, rot("z", turn)); f.add(box(-14, 6, -5, 5, 0, 3.4), "gold", "ft", False, boost=-.04, line=.5); a, b = np.array([-9, 0, 5.0]), np.array([14, 0, 41.0]); nk = curve([(-13, 0, 43), (-7, 0, 48), (1, 0, 44), (8, 0, 40), (14, 0, 43)], 6)
    for i in range(6): x = -9.4 + i * 3.5; zt = np.interp(x, [q[0] for q in nk], [q[2] for q in nk]); zb = 5 + (x + 9) / 23 * 36; f.add(tube([(x, 0, zb), (x, 0, zt)], .56, 5, bend=False), "linen", f"s{i}", False, ink=False, cast=False, line=.2)
    f.add(tube([a, a * .5 + b * .5 + [1.4, 0, -1.4], b], lambda t: 3.9 - 1.9 * t, 10), "gold", "box", boost=.0); f.add(tube([(-13, 0, 3), (-14, 0, 24), (-13, 0, 43)], 1.9, 9), "gold", "pil", True, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2] + R[:, 0], 4) < 1.2, -.16, .06)), boost=.04); f.add(tube([(-13, 0, 43), (-7, 0, 48), (1, 0, 44), (8, 0, 40), (14, 0, 43)], 2.1, 9), "gold", "neck", boost=.08); f.add(ball(-13, 0, 47, 3.2, 3, 3.6, U=10, Vn=7), "gold", "kb", boost=.14, line=.4)
def stove(sc, c, r, s=1.0, top=64):
    """a barrel that learnt to be a stove"""
    x, y, _ = at(c, r); f = Thing(sc, (x, y, 0), f"stove{c:.0f}", s); g = f.grp; w = lambda z: np.interp(z, [3, 15, 29], [11, 13.4, 11])
    for q in (-1, 1): f.add(box(q * 8 - 3, q * 8 + 3, -8, 6, 0, 4), "denbrick", f"br{q}", False)
    f.add(loft([(3, 11, 11, 0, 0, 2), (9, 12.8, 12.8, 0, 0, 2), (15, 13.4, 13.4, 0, 0, 2), (22, 12.8, 12.8, 0, 0, 2), (29, 11, 11, 0, 0, 2)], 26), "wood", "st", False, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 2] - 7) < 1.4) | (np.abs(R[:, 2] - 25) < 1.4), MI["black"], MI["wood"]), add=np.where((np.abs(R[:, 2] - 7) < 1.4) | (np.abs(R[:, 2] - 25) < 1.4), .16, np.where(np.mod(np.arctan2(R[:, 1], R[:, 0]) * 8 / math.pi, 1) < .16, -.2, 0))))
    f.add(lathe(0, 0, 29, [(12, 0), (12, 1.6), (.1, 1.7)], 22), "black", "lid", False, boost=.18, line=.4); f.add(box(-7.4, 7.4, -15.4, -10, 8, 22), "black", "fr", False, boost=.2, line=.4); j = (0, 1.2, -.8, .5)[PH[0] % 4]
    sc.add(move(box(-5, 5, -16.2, -15, 9.6, 20.4), x, y, 0, s=s), "fire", g, "flame", False, lambda R, N, P: dict(add=np.clip(.40 - (R[:, 2] - 9.6) * .052 + (n2(R[:, 0] / 2.6 + j * 2, R[:, 2] / 4 + j, 3) - .5) * .7 - np.abs(R[:, 0]) * .03, -.5, .34)), box(-5, 5, -16.2, -15, 9.6, 20.4)[0], ink=False, cast=False, line=9); f.add(box(-5, 5, -16.8, -16, 14.2, 15.4), "black", "gr", False, boost=.1, line=.3)
    f.add(tube([(5, 3, 30), (5, 3, top - 9), (5, 5, top - 2), (5, 16, top)], 3.3, 12), "iron", "pipe", True, lambda R, N, P: dict(add=np.where((np.mod(R[:, 2], 15) < 1.8) & (R[:, 2] < top - 8), .16, 0)), boost=.04); f.add(lathe(-4.6, -3, 30.6, [(4.4, 0), (5.4, 2), (5.0, 6), (3.6, 7.6), (1, 8.2), (.8, 9.4), (.1, 9.6)], 14), "lead", "pot", True, boost=.10, line=.5); f.add(tube([(-9.4, -3, 35), (-12.4, -3.4, 38), (-13, -3.4, 40)], 1.0, 6), "lead", "spt", boost=.1, line=.3)
    sc.lamp((x, y - 34 * s, 13 * s), 1.05, 74, True, False)
def flame_(sc, x, y, z, grp, i=0, k=1.0): jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[(PH[0] + i) % 4]; sc.add(ball(x + jx * .8, y, z + 3.4 * jh * k, 1.8 * k, 1.8 * k, 3.9 * jh * k, U=8, Vn=6), "flame", grp, "flame", False, lambda R, N, P: dict(add=np.clip(.36 - np.abs(R[:, 2] - z - 2.6) * .10, -.3, .33)), ink=True, cast=False)
def stick(sc, p, h, arms=1, s=1.0, mat="brass", lit=.4, rad=34, tag=""):
    """a candlestick, or a whole branch of them"""
    x, y, z = p; g = f"stick{x:.0f}_{y:.0f}{tag}"; k = dict(ink=True, line=.4, boost=.06); sc.add(lathe(x, y, z, [(4.6 * s, 0), (3.8 * s, 1.8 * s), (1.3 * s, 3 * s), (1.2 * s, h * .5), (2.0 * s, h * .55), (1.2 * s, h * .6), (1.2 * s, h - 1.6), (2.8 * s, h - .6), (2.6 * s, h)], 12), mat, g, "st", True, **k)
    for i, q in enumerate((0,) if arms == 1 else (0, -1, 1)):
        a, b = x + q * 8 * s, z + h - (3 * s if q else 0)
        if q: sc.add(tube([(x, y, z + h * .56), (x + q * 6 * s, y, z + h * .52), (a, y, b)], 1.0 * s, 7), mat, g, f"a{q}", True, **k); sc.add(lathe(a, y, b - .6, [(1, 0), (2.6 * s, .8), (2.4 * s, 1.2)], 10), mat, g, f"c{q}", True, **k)
        sc.add(lathe(a, y, b, [(1.7 * s, 0), (1.6 * s, 5 * s - i), (.2, 5.2 * s - i)], 9), "bone", g, f"wx{q}", True, ink=True, boost=-.02, line=.3); flame_(sc, a, y, b + 5 * s - i, g + f"f{q}", i + int(abs(x)))
    if lit: sc.lamp((x, y - 12, z + h + 2), lit, rad, True, False)
def crown(sc, p, s=1.0, tilt=0, turn=0):
    f = Thing(sc, p, f"crown{p[0]:.0f}_{p[1]:.0f}", s, rot("z", turn) @ rot("x", tilt)); f.add(lathe(0, 0, 0, [(6.4, 0), (6.6, 1.2), (6.0, 2), (6.8, 5)], 20), "gold", "band", True, lambda R, N, P: (lambda a: dict(mat=np.where((np.abs(np.mod(a, 1) - .5) < .17) & (np.abs(R[:, 2] - 3.2) < 1.1), MI["gemr"], MI["gold"]), add=np.where(R[:, 2] < 1.4, .10, 0)))(np.arctan2(R[:, 1], R[:, 0]) * 4 / math.pi + 8), boost=.08); f.add(ball(0, 0, 4.4, 5.6, 5.6, 3.6, U=12, Vn=6), "patchr", "cap", True, line=.5)
    for i in range(8): a = i * math.pi / 4 + math.pi / 8; x, y = 6.6 * math.cos(a), 6.6 * math.sin(a); f.add(lathe(x, y, 4.4, [(1.9, 0), (1.0, 3), (.2, 4.6)], 6), "gold", f"p{i}", False, boost=.10, line=.4); f.add(ball(x, y, 9.4, 1.2, 1.2, 1.2, U=6, Vn=4), "gold", f"q{i}", False, boost=.2, line=.3)
def goblet(sc, p, s=1.0, tip=0): f = Thing(sc, p, f"gob{p[0]:.0f}_{p[1]:.0f}", s, rot("y", tip)); f.add(lathe(0, 0, 0, [(3.4, 0), (1, 2), (1, 5), (3.8, 8), (3.6, 12)], 12), "gold", "g", True, line=.5, boost=.04)
def roll(sc, c, r, a, L=19, w=6.4, mat="patchr", trim="patchm", z=0.0, sd=0):
    """a carpet, rolled up; its end shows the rolling"""
    f = Thing(sc, at(c, r, z + w), f"roll{c:.0f}_{float(r):.0f}_{z:.0f}", 1.0, rot("z", a) @ rot("y", 90))
    def pt(R, N, P):
        l, q = np.abs(R[:, 2]), np.hypot(R[:, 0], R[:, 1]); end = l > L - .2; sp = np.mod(q - np.arctan2(R[:, 1], R[:, 0]) / (2 * math.pi) * 2.8, 2.8) < 1.1; k = np.mod(R[:, 2] + sd * 3, 11); return dict(mat=np.where(end, np.where(sp, MI["hole"], MI[mat]), np.where((l > L - 2.6) & (l < L - 1.2) | (np.abs(k - 5.5) < 1), MI[trim], np.where(l > L - 1.2, MI["linen"], MI[mat]))), add=np.where(end, .10, np.where(k < 1, -.10, 0)))
    f.add(loft([(-L, w, w * .92, 0, 0, 2), (L, w, w * .92, 0, 0, 2)], 20), mat, "r", False, pt); f.add(loft([(L * .32, w + .5, w * .92 + .5, 0, 0, 2), (L * .32 + 1.8, w + .5, w * .92 + .5, 0, 0, 2)], 16), "rootw", "tie", False, line=.3, boost=.1)
def throne(sc, c, r, s=1.0, turn=0, lean=3):
    f = Thing(sc, at(c, r), f"thr{c:.0f}", s, rot("z", turn) @ rot("y", lean)); gild = lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 9) < 1.2, -.14, .02)); f.add(box(-13, 13, 5, 9, 0, 44), "patchr", "back", False, lambda R, N, P: (lambda e: dict(mat=np.where(e > 9.4, MI["gold"], MI["patchr"]), add=np.where(e > 9.4, .02, np.where((np.mod(R[:, 0] + 3.5, 7) < 1.2) & (np.mod(R[:, 2], 8) < 1.4), -.24, .02))))(np.maximum(np.abs(R[:, 0]), (np.abs(R[:, 2] - 28) - 6))))
    f.add(move(slab([(-13, 0), (-10, 7), (-4, 5), (0, 12), (4, 5), (10, 7), (13, 0)], 4), 0, 7, 44), "gold", "top", False, boost=.06); f.add(ball(0, 5, 48, 2.2, 1.6, 2.2, U=8, Vn=6), "gemr", "gem", boost=.1, line=.3)
    for q in (-1, 1): f.add(box(q * 12 - 2.4, q * 12 + 2.4, -10, 7, 0, 22), "gold", f"arm{q}", False, gild, line=.5, boost=-.02); f.add(ball(q * 12, -10, 22, 3.4, 3.4, 3.2, U=10, Vn=6), "gold", f"kn{q}", boost=.10, line=.4)
    f.add(box(-10, 10, -9, 6, 2, 13), "wood2", "seat", False); f.add(ball(0, -2, 14, 10, 8.4, 3.4, .8, 16, 8), "patcht", "cush", True, lambda R, N, P: dict(mat=np.where((R[:, 0] > 1) & (R[:, 0] < 7) & (R[:, 1] < -2), MI["patchm"], MI["patcht"]), add=np.where(np.abs(R[:, 0]) < .6, -.1, .03)), boost=.05)
def hammock(sc, x0, x1, z, s=1.0, y=-20):
    """his bed. x0, x1: the props it is slung from"""
    g = "hammk"; w = x1 - x0; a, b = x0 + 11 * s, x1 - 11 * s; W = 25 * s; dip = 17 * s; V, Fc = [], []; n, m = 26, 10; Z = lambda t: z - dip * 4 * t * (1 - t)
    for i in range(n + 1):
        t = i / n; k = math.sin(math.pi * t) ** .6
        for j in range(m + 1): u = 2 * j / m - 1; V.append((a + (b - a) * t, y + u * W * .5 * (.25 + .75 * k), Z(t) + 5.5 * s * u * u * k))
    for i in range(n):
        for j in range(m): c, d = i * (m + 1) + j, (i + 1) * (m + 1) + j; Fc += [(c, d, d + 1), (c, d + 1, c + 1)]
    def pt(R, N, P): d = mended(a, (b - a, b - a), 0, 10 * s, 4, .60)(None)(np.column_stack([R[:, 0], R[:, 1], R[:, 1] * 1.3 + 60]), N, P); d["add"] = d["add"] + np.where(np.abs(R[:, 1] - y) > W * .5 - 1.6, .14, 0); return d
    sc.add((V, Fc), "patchc", g, "bed", True, pt, ink=True, boost=.03, line=1.0)
    for e, o, t in ((x0, a, 0), (x1, b, 1)): [sc.add(tube([(e, y + 6, z + 9 * s), (o, y + q * W * .13, z)], .8, 5, bend=False), "linen", g, f"rp{t}{q}", False, ink=True, boost=-.12, line=.3, cast=False) for q in (-1, 0, 1)]
    sc.add(ball(a + (b - a) * .20, y + 1, Z(.20) + 5 * s, 8.4 * s, 6.4 * s, 3.6 * s, .8, 14, 8), "linen", g, "pil", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0]), 4) == 0, -.12, 0)), ink=True, boost=-.02); q0, q1 = a + (b - a) * .46, a + (b - a) * .80; V, Fc = [], []; n = 12
    for i in range(n + 1):                                                                     # the blanket, half out of bed
        t = i / n; x = q0 + (q1 - q0) * t; tt = .46 + .34 * t; k = math.sin(math.pi * tt) ** .6; e = y - W * .5 * (.25 + .75 * k); f = (15 + 3 * math.sin(t * 9)) * s
        for yy, zz in ((y + W * .30, Z(tt) + 3.4 * s), (y, Z(tt) + 2.2 * s), (e - .6, Z(tt) + 6.6 * s), (e - 2.0, Z(tt) + 2 * s), (e - 2.2, Z(tt) - f + 6 * s)): V.append((x, yy, zz))
    for i in range(n):
        for j in range(4): c, d = i * 5 + j, (i + 1) * 5 + j; Fc += [(c, d, d + 1), (c, d + 1, c + 1)]
    sc.add((V, Fc), "patchr", g, "blk", True, lambda R, N, P: dict(mat=np.where(np.mod(np.floor((R[:, 0] - q0) / (5 * s)), 3) == 1, MI["patchm"], MI["patchr"]), add=np.where(np.mod(R[:, 0] - q0, 5 * s) < 1, -.12, .02)), ink=True, boost=.05, line=.6)
def washing(sc, xs, z, y, items, s=1.0, sag=5):
    """a line from prop to prop: xs its supports, items (column, what)"""
    rope = lambda x: z - next((sag * 4 * (x - a) * (b - x) / (b - a) ** 2 for a, b in zip(xs, xs[1:]) if a <= x <= b), 0); pts = [(x, y, rope(x)) for a, b in zip(xs, xs[1:]) for x in np.linspace(a, b, 9)]; sc.add(tube(pts, .75, 6, bend=False), "linen", "washln", "l", False, ink=True, boost=-.10, line=.3, cast=False)
    for i, (x, what) in enumerate(items):
        f = Thing(sc, (x, y - 1, rope(x) + .4), f"wash{x:.0f}", s, rot("y", (RD(i * 3.1 + x) - .5) * 7)); fold = lambda R, N, P: np.where(np.sin(R[:, 0] * 1.1 + i) > .6, .08, np.where(np.sin(R[:, 0] * 1.1 + i) < -.7, -.12, 0)); pl = lambda m, fn=None: (lambda R, N, P: dict(mat=fn(R) if fn else np.full(len(R), MI[m]), add=fold(R, N, P)))
        if what == "johns": f.add(slab([(-7, 0), (7, 0), (7.4, -14), (-7.4, -14)], 1.6), "linen", "t", False, pl("linen", lambda R: np.where((np.abs(R[:, 0] - 2.4) < 3) & (np.abs(R[:, 2] + 9.6) < 3.4), MI["patchr"], np.where((np.abs(R[:, 0]) < .7) & (R[:, 2] > -7), MI["leather"], MI["linen"])))); [f.add(slab([(q * 7.4, -13), (q * .5, -13), (q * 1.8, -29), (q * 6.6, -29)][::q], 1.6), "linen", f"l{q}", False, pl("linen"), line=.4) for q in (-1, 1)]
        elif what in ("sockA", "sockB"): c1, c2 = ("patcht", "linen") if what == "sockA" else ("patchm", "patchr"); st = lambda R: np.where(np.mod(R[:, 2] + 40, 5.4) < 2.6, MI[c1], MI[c2]); f.add(slab([(-2.6, 0), (2.6, 0), (2.6, -13), (-2.6, -13)], 1.8), c1, "a", False, pl(c1, st)); f.add(slab([(-2.6, -12), (2.6, -12), (7.4, -15), (7.0, -18.4), (-1, -18.4), (-2.6, -16)], 1.8), c1, "b", False, pl(c1), line=.4)
        elif what == "shirt": m = "patcht"; f.add(slab([(-7, 0), (7, 0), (7.6, -20), (-7.6, -20)], 1.6), m, "t", False, pl(m, lambda R: np.where((np.abs(R[:, 0]) < 2.6 + R[:, 2] * .4), MI["linen"], np.where((R[:, 0] > 1) & (R[:, 0] < 6) & (np.abs(R[:, 2] + 14) < 3), MI["patchm"], MI[m])))); [f.add(slab([(q * 6, 0), (q * 9.6, -1), (q * 13, -14), (q * 9.4, -15.4)][::q], 1.6), m, f"s{q}", False, pl(m), line=.4) for q in (-1, 1)]
        elif what == "drawers": m = "patchr"; f.add(slab([(-7.4, 0), (7.4, 0), (8.6, -9), (-8.6, -9)], 1.8), m, "t", False, pl(m, lambda R: np.where(np.hypot(np.mod(R[:, 0] + 2.5, 5) - 2.5, (np.mod(R[:, 2] + 40, 6) - 3) * CE) < 1.1, MI["linen"], MI[m]))); [f.add(slab([(q * 8.6, -8.4), (q * .4, -8.4), (q * 1.4, -16), (q * 7.4, -16)][::q], 1.8), m, f"l{q}", False, pl(m), line=.4) for q in (-1, 1)]
        elif what == "flag": f.add(slab([(-9, 0), (9, 0), (9, -20), (4.5, -24), (0, -19), (-4.5, -24), (-9, -20)], 1.6), "patchp", "t", False, pl("patchp", lambda R: np.where((np.abs(R[:, 0]) > 7.2) | (R[:, 2] > -1.8), MI["gold"], np.where((np.abs(R[:, 0]) + np.abs(R[:, 2] + 11) * .8 < 5) & (np.abs(R[:, 0]) + np.abs(R[:, 2] + 11) * .8 > 2), MI["gold"], MI["patchp"]))))
def prop_(sc, x, y, h, lean=0.0, w=4.4, grp=None, seed=1, foot=True):
    """a timber holding up the roof, more or less"""
    g = grp or f"prop{x:.0f}_{y:.0f}"; b = box(-w, w, -w, w, 0, h); sc.add(move(b, x, y, 0, R=rot("y", lean)), "propw", g, "p", False, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 2.2 + 9) * 3.1 + np.floor(R[:, 2] / 13 + seed) * 7.7) > .72, -.13, np.where(R[:, 0] < -w + 1.2, .10, .02)) - np.where(np.hypot(R[:, 0] - .6, (R[:, 2] - h * .43) * .8) < 1.7, .2, 0)), b[0], ink=True)
    if foot: sc.add(box(x - w - 2.6, x + w + 2.6, y - w - 2.4, y + w + 1, 0, 3.6), "wood2", g, "ft", False, ink=True, boost=.05, line=.5)
def root(sc, x, z1, L, sd, y=-3):
    g = f"root{x:.0f}"; pts = [(x + (RD(sd + j * 3.1) - .5) * 9 * (j > 0), y - j * .6, z1 - L * j / 4) for j in range(5)]; sc.add(tube(pts, lambda t: 1.7 * (1 - t) + .35, 6), "rootw", g, "r", True, ink=True, line=.3, boost=-.02, cast=False); e = curve(pts, 4); [sc.add(tube([e[k], (e[k][0] + q * 5, y - 1, e[k][2] - 5), (e[k][0] + q * 7, y - 1, e[k][2] - 11)], lambda t: .95 * (1 - t) + .3, 5), "rootw", g, f"t{k}", True, ink=True, line=.3, cast=False) for k, q in ((4, 1), (8, -1))]
def bust(sc, c, r, s=1.0):
    """some great man in marble, with a saucepan on"""
    p = at(c, r); f = Thing(sc, p, f"bust{c}", s); f.add(box(-8, 8, -7, 7, 0, 17), "granite", "pd", False, lambda R, N, P: dict(add=np.where((R[:, 2] > 14) | (R[:, 2] < 3), .10, 0)), boost=.02); f.add(loft([(17, 4, 4, 0, 0, 2), (20, 4, 3.6, 0, 0, 2), (25, 9, 5.4, 0, 0, 2.2), (29, 7.4, 4.6, 0, 0, 2), (31, 2.8, 2.8, 0, 0, 2), (34, 2.6, 2.6, 0, 0, 2)], 16), "bone", "sh", True, boost=-.08); f.add(ball(0, -.6, 38, 4.4, 4.6, 5.4, 1, 12, 9), "bone", "hd", True, lambda R, N, P: dict(add=np.where((np.abs(np.abs(R[:, 0]) - 1.8) < .8) & (np.abs(R[:, 2] - 38.6) < .9) & (R[:, 1] < -1), -.36, np.where((R[:, 2] < 35.4) & (R[:, 1] < 0), -.10, 0))), boost=.06); f.add(move(lathe(0, 0, 0, [(5.0, 0), (5.2, .8), (4.8, 4.8), (.1, 5.2)], 16), 0, 1.4, 41.4, R=rot("x", -20)), "lead", "pan", True, boost=.16, line=.5); f.add(tube([(5, .4, 44.0), (15, -2, 45.6)], 1.0, 6, bend=False), "lead", "hn", False, boost=.18, line=.3)
def bottle(sc, c, r, i=0, lit=.26, z=0.0): x, y, z = at(c, r, z); g = f"btl{x:.0f}_{y:.0f}"; sc.add(lathe(x, y, z, [(3.4, 0), (3.6, 1), (3.6, 7), (1.5, 10), (1.4, 13)], 12), "bottle", g, "b", True, lambda R, N, P: dict(mat=np.where((R[:, 2] > z + 9.6) | (h1(np.floor(R[:, 0]) * 3.3) > .7) & (R[:, 2] > z + 6), MI["bone"], MI["bottle"])), ink=True, boost=.05); sc.add(lathe(x, y, z + 13, [(1.5, 0), (1.4, 4), (.1, 4.2)], 8), "bone", g, "w", True, ink=True, line=.3); flame_(sc, x, y, z + 17, g + "f", i); lit and sc.lamp((x, y - 10, z + 18), lit, 30, True, False)
def hoard(sc, c, r, w, h, sd, extra=("crown", "stick"), lit=.4):
    """gold in a heap, with what would not melt on top"""
    heap(sc, c, r, w, h, sd, 4); x, y, _ = at(c, r); sd % 2 and sc.add(move(lathe(0, 0, 0, [(5.0, 0), (6.4, 1.0), (4.4, 1.1), (4.0, .5), (.1, .5)], 16), x + w * .62, y - w * .42, h * .35, R=rot("x", 40) @ rot("y", 18)), "brass", f"plate{c}", "p", False, lambda R, N, P: dict(add=np.where(np.hypot(P[:, 0] - x - w * .62, (P[:, 1] - y + w * .42) * .9) > 4.0, .04, -.16)), ink=True, boost=-.04)
    if "crown" in extra: crown(sc, (x - w * .34, y - w * .16, h * .80), .95, 12, 10 * sd)
    if "stick" in extra: stick(sc, (x + w * .30, y - w * .05, h * .72), 14, 3, 1.0, "brass", lit)
    if "one" in extra: stick(sc, (x + w * .46, y - w * .20, h * .55), 11, 1, 1.0, "silver", lit)
    if "cup" in extra: goblet(sc, (x - w * .66, y - w * .52, 0), 1.0); "stick" in extra or goblet(sc, (x + w * .10, y - w * .20, h * .74), 1.0, 24)
def swag(sc, c, r, s, sd, spill=False):
    """a sack of his, patched like the one on his back"""
    p = at(c, r); f = Thing(sc, p, f"swag{c:.0f}_{float(r):.0f}", s, rot("z", sd * 40 % 50 - 25)); f.add(loft([(0, 7.6, 6.4, 0, 0, 2.3), (3, 9.4, 7.8, 0, 0, 2.2), (8, 9, 7.6, 0, 0, 2.1), (12.5, 5.6, 4.8, 0, 0, 2), (14.6, 2.8, 2.6, 0, 0, 2), (17.6, 5.2, 4.4, 0, 0, 2), (17.4, 2, 2, 0, 0, 2)], 20), "sacking", "b", True, lambda R, N, P: (lambda u, v: dict(mat=np.where((np.abs(u) < 3.2) & (np.abs(v) < 3.0), MI[("patcht", "patchr", "patchm")[sd % 3]], np.where(np.abs(R[:, 2] - 14.6) < 1.1, MI["rootw"], MI["sacking"])), add=np.where(np.maximum(np.abs(u) - 3.2, np.abs(v) - 3.0) > 1.2, np.where(n2(R[:, 0] / 4, R[:, 2] / 4, sd) > .6, .06, -.04), np.where((np.abs(u) < 3.2) & (np.abs(v) < 3.0), .04, np.where(np.mod(np.floor(u) + np.floor(v), 2) == 0, .16, -.12)))))(R[:, 0] - (sd % 2) * 4 + 2, (R[:, 2] - 6.4) * CE), boost=.02)
    if spill: heap(sc, C(c, r) - math.copysign(12 * s, c), Real(M(r) + 7), 9 * s, 5 * s, sd, 1)
def clock(sc, c, r, s=1.0, turn=0):
    """a tall clock out of somebody's hall, stopped"""
    f = Thing(sc, at(c, r), f"clk{c:.0f}", s, rot("z", turn) @ rot("y", -2)); f.add(box(-8, 8, -5.4, 5.4, 0, 9), "wood", "ft", False, boost=.04); f.add(box(-5.6, 5.6, -4, 4, 9, 33), "wood", "case", False, lambda R, N, P: dict(mat=np.where((np.abs(R[:, 0]) < 3.2) & (R[:, 2] > 12) & (R[:, 2] < 31), np.where((np.abs(R[:, 0] - .8) < .7) & (R[:, 2] > 17) | (np.hypot(R[:, 0] - .8, (R[:, 2] - 16.4) * CE) < 1.9), MI["gold"], MI["hole"]), MI["wood"])), boost=.02, line=.6); f.add(box(-8, 8, -5.6, 5, 33, 50), "wood", "hd", False, lambda R, N, P: (lambda d, u, v: dict(mat=np.where(d < 5.4, np.where((np.abs(u) < .7) & (v > -.6) & (v < 3.6) | (np.abs(v) < .7) & (u > -.6) & (u < 3), MI["hole"], MI["paper"]), np.where(d < 6.6, MI["gold"], MI["wood"])), add=np.where(d < 5.4, -.04, 0)))(np.hypot(R[:, 0], (R[:, 2] - 41) * CE), R[:, 0], (R[:, 2] - 41) * CE), boost=.04, line=.6); f.add(move(slab([(-9, 0), (9, 0), (5, 3), (0, 7), (-5, 3)], 11), 0, -.4, 50), "wood", "gb", False, boost=.10, line=.5)
def wheel(sc, c, r, s=1.0, turn=0):
    """off a cart that will not be going anywhere"""
    f = Thing(sc, at(c, r, 0), f"whl{c:.0f}", s, rot("z", turn) @ rot("x", -22)); f.add(ring((0, 0, 15), 13, 2.2, "y", 22), "propw", "rim", True, boost=.04); f.add(ring((0, 0, 15), 14.8, .9, "y", 22), "iron", "tyre", True, boost=.05, line=.4); [f.add(tube([(0, 0, 15), (12.4 * math.cos(a), 0, 15 + 12.4 * math.sin(a))], 1.1, 6, bend=False), "propw", f"sp{i}", False, line=.3) for i, a in enumerate(np.arange(7) * 2 * math.pi / 7 + .2) if i != 2]; f.add(ball(0, 0, 15, 3.2, 3.4, 3.2, U=10, Vn=7), "propw", "hub", True, boost=.08, line=.4)
def innsign(sc, c, r, s=1.0, turn=0):
    """the Something Arms, without its inn"""
    f = Thing(sc, at(c, r, 0), f"inn{c:.0f}", s, rot("z", turn) @ rot("x", -14) @ rot("y", 7)); f.add(move(slab([(-12, 0), (12, 0), (12, 21), (7, 25), (0, 27), (-7, 25), (-12, 21)], 2.6), 0, 0, 1), "patchm", "bd", False, lambda R, N, P: (lambda u, v: (lambda e, mug, foam, hdl: dict(mat=np.where(e < 2, MI["propw"], np.where(foam, MI["linen"], np.where(mug, MI["gold"], np.where(hdl, MI["gold"], MI["patcht"])))), add=np.where(e < 2, .06, np.where(mug & (np.mod(np.floor(u), 3) == 0), -.14, 0))))(np.minimum(12 - np.abs(u), np.minimum(v, 20.4 - v - np.clip(np.abs(u) - 4, 0, 9) * .5)), (np.abs(u + 1) < 4.4) & (v > 4) & (v < 12), (np.abs(u + 1) < 5) & (v >= 11.4) & (v < 14.4), np.abs(np.hypot(u - 4.4, v - 8) - 2.8) < .9))(R[:, 0], R[:, 2] * CE), boost=.02); [f.add(ring((q * 6, 0, 28), 1.8, .7, "x", 9), "iron", f"rg{q}", True, line=.3) for q in (-1, 1)]
def dull(sc, c, r, w, h, sd):
    """a heap out in the dark beyond the walls, still gold there"""
    n = len(sc.parts); heap(sc, c, r, w, h, sd, 4)
    for p in sc.parts[n:]: p["boost"] += .24
    sc.parts[n]["mat"] = MI["coindim"]
def shelf(sc, x, w, s, sd):
    """boards on the wall, all full"""
    for j, z in enumerate((16, 46)):
        z = z * s; sc.add(move(box(-w, w, -12, 0, 0, 3), x, 0, z, R=rot("y", (RD(sd + j * 3.3) - .5) * 5)), "propw", f"shf{x:.0f}{j}", "b", False, ink=True, boost=.06); n = int(w * 2 / 13)
        for i in range(n):
            u = x - w + 7 + i * 13; k = int(RD(sd * 3 + i * 7.1 + j * 2.9) * 5); p = (u, -7, z + 3.4 + (u - x) * 0)
            if k == 0: goblet(sc, p, 1.0)
            elif k == 1: crown(sc, p, .75, 0, i * 20)
            elif k == 2: stick(sc, p, 10, 1, .9, "brass", 0)
            elif k == 3: sc.add(lathe(*p, [(3, 0), (5, 3), (5, 8), (2, 11), (2.8, 14)], 12), ("patcht", "patchr", "linen")[i % 3], f"vs{u:.0f}{j}", "v", True, ink=True, boost=.04)
            else: sc.add(box(u - 5, u + 5, -11, -3, p[2], p[2] + 9), "wood2", f"bx{u:.0f}{j}", "b", False, planks(4, "z", "x", i, 1, "wood2", 60, False), ink=True)


# ------------------------------------------------------------------ the room itself
def dug(zb):
    """raw earth with an old brick wall still in it; above the beam the boards of the roof"""
    def f(R, N, P):
        x, z = P[:, 0], P[:, 2]; c, r = np.floor(x), np.floor(z * CE); n = n2(x / 12, z / 9, 4); a = np.where(n > .63, .09, np.where(n < .35, -.11, 0)) + (bay(c, r) - .5) * .05; m = np.full(len(R), MI["denearth"]); i, j = np.floor(x / 23), np.floor(z / 21); g = lambda k: h1(i * 3.17 + j * 11.3 + k * 5.7); e = np.hypot((x - (i + .25 + .5 * g(1)) * 23) / (3.4 + 3 * g(2)), (z - (j + .3 + .4 * g(3)) * 21) / (3.0 + 2.4 * g(4))); st = (e < 1) & (g(5) < .55); up = z - (j + .3 + .4 * g(3)) * 21
        a = np.where(st, np.where(up > 1, .12, -.06), np.where((e < 1.45) & (g(5) < .55) & (up < 0), a - .12, a)); m = np.where(st, MI["stone"], m); v = n2(x / 44 + 3.3, z / 30 + .4, 11); br = v > .57; b = bricks(8, 17, seed=4, mat="denbrick", ce=CE)(R, N, P); a = np.where(br, b["add"], np.where((v > .545) & ~br, -.22, a)); m = np.where(br, b["mat"], m); lp = np.where(br[:, None], b["lp"], P)
        ro = z > zb + 5; w = planks(15, "z", "x", 6, CE, "wood", 84)(R, N, P); gap = h1(np.floor(z / 15) * 3.7 + np.floor((x + h1(np.floor(z / 15) + 6) * 84) / 84) * 7.3) > .80; a = np.where(ro, np.where(gap, -.3, w["add"] - .05), a); m = np.where(ro, np.where(gap, MI["denearth"], w["mat"]), m); return dict(mat=m, add=a, lp=lp)
    return f
def banks(sc, h=28):
    """the side walls: whatever was at hand, end to end"""
    far = Y(Real(F.rows + 70))
    for sd, d in SIDES:
        for n, (y, end) in enumerate(((Y(G0) + 6, 4.0), (Y(G1) - 6, far))):
            i = 0; s = 1 if end > y else -1
            while (end - y) * s > 0:
                k = lambda q: RD(i * 3.1 + n * 7.7 + sd * 1.9 + q * 5.3); L = 40 + 46 * k(1); y2 = y + s * L; y2 = end if (end - y2) * s < 16 else y2; kind = (i + n + (sd > 0)) % 3; o = (k(2) - .5) * 3.4; hh = h + (k(3) - .5) * 7; m = ("denbrick", "propw", "brickd")[kind]
                pt = capped("denbrick", 8, 17, 3 + i, 9) if kind == 0 else capped("brickd", 11, 22, 5 + i, 24) if kind == 2 else lambda R, N, P: (lambda u, v: dict(add=np.where(np.mod(u, 9) < 1, -.24, np.where(h1(np.floor(u / 2) * 3.1 + np.floor(v / 15) * 7.7) > .76, -.12, .02))))(np.abs(P[:, 0]) - CW(), P[:, 1])
                a, b = sorted((sd * (CW() + o), sd * (CW() + 17 + o))); sc.add(box(a, b, min(y, y2), max(y, y2), 0, hh), m, f"side{d}{n}{i}", "s", False, pt, ink=True); y = y2; i += 1
        for n, r in enumerate((G0, G1)):
            x, y = sd * (CW() + 8), Y(Real(M(r))); b = box(-8.4, 8.4, -8.4, 8.4, 0, h + 13 + n * 3); sc.add(move(b, x, y, 0, R=rot("y", (2, -2.6)[n] * sd)), "propw", f"jamb{d}{n}", "p", False, lambda R, N, P: dict(add=np.where(N[:, 2] > .7, np.where(np.mod(np.hypot(R[:, 0] - 1, R[:, 1] - 1), 3) < 1, -.10, .12), np.where(h1(np.floor(R[:, 0] / 2.4 + 9) * 3.1 + np.floor(R[:, 2] / 14) * 7.7) > .7, -.14, .02))), b[0], ink=True); sc.add(box(x - 9.6, x + 9.6, y - 9.6, y + 9.6, h * .5, h * .5 + 4), "iron", f"jamb{d}{n}", "bnd", False, ink=True, line=.5, boost=.06)
def doors(sc, h=36):
    """four leaves from four different houses"""
    tops = ([(1, .92), (.66, .92), (.66, 1.06), (.33, 1.06), (.33, .98), (0, .98)], [(1, 1.08), (0, 1.0)], [(1, .98), (.74, .98), (.74, .86), (.5, .86), (.5, 1.08), (0, 1.02)], [(1, .95), (.5, 1.10), (0, .95)]); looks = ("patchc", "patcht", "wood", "patchr")
    for sd, d in SIDES:
        t = way(d); ya, yb = Y(G0) - 10, Y(G1) + 10; L = (ya - yb) / 2 - .5
        for n, (y, s) in enumerate(((ya, -1), (yb, 1))):
            v = (0, 3, 1, 2)[n + 2 * (sd > 0)]; m = looks[v]; to = s * 180 if sd > 0 else 0
            def pt(R, N, P, v=v, m=m):
                w = (9, 11, 8, 13)[v]; u, z = R[:, 0], R[:, 2]; k = np.floor(u / w); lu = u - k * w; peel = h1(np.floor(u / 2) * 3.1 + np.floor(z / 6) * 7.7 + v) > .80; a = (h1(k * 3.7 + v) - .5) * .16 + np.where(lu > w - 2, .06, 0); mt = np.where(lu < 1, MI["seam"], np.where(peel & (v != 2), MI["wood"], MI[m]))
                if v == 1: q = np.hypot(u - L * .52, (z - h * .84) * .8); moon = (q < 4.4) & (np.hypot(u - L * .52 - 2.4, (z - h * .84) * .8 - .4) > 3.3); mt = np.where(moon, MI["hole"], mt)          # this one stood at the end of somebody's garden
                if v == 3: rim = (np.minimum(np.mod(u, L / 2), L / 2 - np.mod(u, L / 2)) < 3) | (z < 4) | (np.abs(z - h * .5) < 2); a = np.where(rim, .06, a - .08)
                if v == 0: a = np.where(np.abs(z - 6 - u / L * (h - 12)) < 2.2, .12, a); mt = np.where(np.abs(z - 6 - u / L * (h - 12)) < 2.2, MI["wood"], mt)
                return dict(mat=mt, add=a)
            leaf(sc, sd * (CW() + 5), y, s * 90 + (to - s * 90) * t * .97, L, h, "wood", f"leaf{d}{n}", mat=m, paint=pt, top=[(a * L, b * h) for a, b in tops[v]])


def hideout(sc):
    """dug out under the dungeon, held up by whatever was lying about, and everything in it is somebody else's"""
    key(sc, .20, .42); one = F.k == 1; k = 1.0 if one else .92 if F.k > .9 else .80 if F.k > .7 else .68; hw, sp = 28, 53; s_ = arch_(hw, sp); top = s_ + hw; zb = 110.0 if one else max(H(110), top + 11); t = ease(way("n"))
    wall(sc, [(0, hw, 0, sp)], 8, 17, 4, "denearth", tmat="denbrick", paint=dug(zb), z1=215); begin(sc, 0, hw); passage(sc, 0, hw, "boards", top=110); [sc.lamp((0, y, 34), .14 + .42 * t, 40, True, True) for y in (24, 64)]     # with a shadow: the armour beside the way is not to brighten as it opens
    for q in (-1, 1):                                                                       # the far way: two halves of a curtain that has been mended for ever
        a = q * (hw + 1); b = q * (hw + 1) * t * .74; x0, x1 = min(a, b), max(a, b); hang(sc, x0, x1, 6, 1.5, top + 2, "patchc", f"curt{q}", paint=mended(x0, (max(x1 - x0, .5), hw + 1.0), 0, 12.5, 5 + q, .56, 3), tail=0, folds=2 + 1.2 * t, wave=1.4 + t, seed=q, rag=2.2, rod=False)
    # the timbers: a beam in crooked lengths, props that lean
    for i in range(-int((F.half + 60) / 104) - 1, int((F.half + 60) / 104) + 2): a = (RD(i * 3.7 + 2) - .5) * 3.4; g = box(-56, 56, -9, 1, -4.4, 4.4); sc.add(move(g, i * 104 + 8, (i % 2) * -1.4, zb + (RD(i * 5.1) - .5) * 3, R=rot("y", a)), "propw", f"beam{i}", "b", False, planks(20, "z", "x", i, CE, "propw", 60), g[0], ink=True, boost=.05)
    PX_ = [-178, -103, 103, 178] + [sd * (178 + F.dx) for sd in (-1, 1) if F.dx > 30]
    for i, x in enumerate(PX_): prop_(sc, x, -8, zb - 3, (RD(i * 2.7 + 1) - .5) * 5, seed=i)
    for q in (-1, 1): prop_(sc, q * 44, -7, zb - 3, q * -2.4, 4.6, seed=q + 5)
    for i, x in enumerate((-150, -88, -30, 24, 76, 132, 168)): root(sc, x, zb + 2, (26 + 16 * RD(i * 3.3)) * F.k, i)
    W = lambda r: Real(F.foot + r - 90)                                                      # rows for what leans on the far wall: a wide window does not push it outwards
    # left of the way: his bed, and the picture he is proud of
    hammock(sc, -178, -103, (50 if one else 46 * k), k if k > .7 else .74); ps = 1 if one else max(k * .87, .66); portrait(sc, -74, zb - 8 - 25 * ps, ps, 9, 0); hoard(sc, -74, W(104), 24 if one else 21, 13 if one else 9, 3, ("stick",) if one else ("one",), .5); lantern(sc, -140, -12, zb - 14 * k, .62, 54)
    f = Fig(sc, at(-118, W(112)), rot("z", 14), "boots"); [f.add(tube([(q * 4, 0, 9), (q * 4, 0, 3), (q * 4 + 1, -5, 2)], 2.7, 9), "leather", f"b{q}", boost=.04, line=.5) for q in (-1, 1)]; crate(sc, -164, W(106), 9, 11, 8, sd=4); bottle(sc, -164, W(107), 1, .34, 11.4)
    # right of it: the coats, the harp, the stove, and the week's washing
    washing(sc, [44, 103, 178], zb - 7, -14, [(57, "sockA"), (70, "johns"), (88, "drawers"), (117, "sockB"), (133, "shirt"), (159, "flag")] if one else [(54, "sockA"), (68, "johns"), (86, "drawers"), (116, "sockB"), (134, "shirt"), (160, "flag")], .86 if one else .74 if F.k > .7 else .60)
    hx = armour(sc, 70, W(104), .92 if one else .86 if F.k > .9 else .72); lantern(sc, *hx, .60, 56); harp(sc, 116, W(106), .84 if one else .80 if F.k > .9 else .64, -14); stove(sc, 154, W(104), 1.0 if one else .94 if F.k > .9 else .78, 62 if one else 58)
    if F.dx > 30:                                                                            # a wide window's side walls stand farther out: more wall, more goods
        for sd in (-1, 1): x = sd * (181 + F.dx / 2); w = F.dx / 2 - 8; shelf(sc, x, w, k, sd + 4) if F.dx > 60 else [barrel_(sc, x + q * 11, W(100 + abs(q) * 8), f"gapb{sd}{q}", .9) for q in (-1, 0, 1)]
    banks(sc); doors(sc); [lantern(sc, sd * (CW() + 2), Y(G0) - 10, 40, .45, 46) for sd, d in SIDES]

    def old(q):                                                                              # the floor of whatever this was before
        v = n2(q.x / 26, q.y / 22, 17); e = np.clip((np.abs(q.c) - (118 + F.dx)) / 62, 0, 1) * .34 + np.clip((F.foot + 44 - q.r) / 44, 0, 1) * .16; on = (v + e > .76) & (e > .03) & (np.abs(q.c) < CW()) | (v > .70) & (np.abs(q.c) >= CW()); m, a, lp = q.m.copy(), q.a.copy(), q.lp.copy(); slabs(11, 19, 31, .10, crack=.05, joint="denearth")(q); q.m = np.where(on, np.where(q.m == MI["denearth"], q.m, MI["denbrick"]), m); q.a = np.where(on, q.a - .05, np.where((v + e > .735) & (e > .03) & (np.abs(q.c) < CW()), a - .08, a)); q.lp = np.where(on[:, None], q.lp, lp)
    def trod(q): d = np.hypot(q.c / (112 + F.dx * .7), (q.r - M(336)) / (M(480) - M(336))) + (n2(q.x / 22, q.y / 20, 6) - .5) * .5; q.a = np.where(d < 1, q.a * .5 + .05, q.a)
    def feet(q):                                                                             # his own: small, bare, always along the walls
        for pts in (((8, 118), (-40, 150), (-104, 176), (-128, 240), (-122, 300), (-150, 338)), ((14, 118), (70, 156), (118, 200), (126, 262), (120, 420), (112, 520), (60, 596))):
            A = np.array(curve([(C(a, b), M(b), 0) for a, b in pts], 14))[:, :2]; D = np.r_[0, np.cumsum(np.hypot(*np.diff(A, axis=0).T))]
            for n, l in enumerate(np.arange(6, D[-1], 12.5)):
                x, y = np.interp(l, D, A[:, 0]), np.interp(l, D, A[:, 1]); u, v = np.interp(l + 2, D, A[:, 0]) - x, np.interp(l + 2, D, A[:, 1]) - y; h = max(math.hypot(u, v), .1); s = 3.2 if n % 2 else -3.2; x, y = x - v / h * s, y + u / h * s * .7; dx, dy = q.c + .5 - x, (q.r + .5 - y) * 1.4; al, ac = (dx * u + dy * v) / h, (-dx * v + dy * u) / h; q.a = np.where((np.hypot(al / 2.7, ac / 1.6) < 1) | (np.abs(al - 3.8) < .8) & (np.abs(ac) < 2.2) & (np.mod(np.floor(ac + 9), 2) == 0), q.a - .17, q.a)
    def soot(q): d = np.hypot(q.c / 21, (q.r - M(364)) / 12) + (n2(q.x / 7, q.y / 7, 8) - .5) * .5; q.a = np.where(d < 1, q.a - .09, q.a)
    Ground(sc, "denfloor")(blotch(46, .60, -.07, 3), blotch(24, .68, -.06, 9), blotch(38, .64, .05, 14), trod, old, soot, feet, pebbles(.16, 5, 40, 26), art([[".g", "gg"], ["g"], ["g.", ".g"]], 22, 15, .34, 7, {"g": ("coin", .04)}, lambda q: (np.abs(q.c) > 126 + F.dx) & (np.abs(q.c) < CW()) & ((q.r < M(280)) | (q.r > M(400)))), speck(.010, -.11), shade()).done()
    def board(c, r, a, L, w, i): g = box(-L, L, -w, w, 0, 1.3); sc.add(move(g, *at(c, r), R=rot("z", a)), "wood", f"plkl{i}", "b", False, planks(w * 2 + 2, "y", "x", i, 1, "wood", 90), g[0], ink=True, boost=-.04, line=.4)
    [board(c, r, a, L, w, i) for i, (c, r, a, L, w) in enumerate(((-146, 322, 4, 26, 7), (-139, 341, -5, 30, 7), (-148, 358, 3, 25, 6), (147, 324, -4, 27, 7), (140, 342, 5, 29, 6), (149, 358, -2, 24, 7), (-6, 116, 3, 27, 6), (5, 128, -4, 24, 6)))]

    # down the sides, out of everybody's way
    hoard(sc, -148, 160, 28, 17, 5, ("crown", "one"), .42); roll(sc, -166, 214, 80, 19, 6.4, "patchr", "patchm"); roll(sc, -152, 216, 97, 20, 6.0, "patcht", "patchc"); roll(sc, -159, 215, 86, 18, 5.6, "patchp", "patchm", 10.4); barrel_(sc, -164, 252, "kb1", .95); swag(sc, -144, 246, .9, 4)
    throne(sc, 150, 172, .96, -8); swag(sc, 162, 216, 1.1, 3, True); swag(sc, 142, 228, .85, 5); barrel_(sc, 166, 254, "kb2", .9)
    bust(sc, -162, 428, 1.0); crate(sc, -146, 444, 8, 11, -14, sd=8); bottle(sc, -146, 445, 2, .34, 11.4); clock(sc, -163, 490, 1.0, 8); hoard(sc, -146, 528, 30, 18, 8, ("crown", "cup", "stick"), .46); coffer(sc, -162, 568, 1.2, 12, "wood2", "iron", False); roll(sc, -152, 611, 74, 20, 6.4, "patchm", "patchr"); roll(sc, -166, 607, 88, 19, 5.8, "patchc", "patcht")
    barrel_(sc, 164, 430, "kb3"); barrel_(sc, 146, 440, "kb4", .9); stick(sc, at(146, 440, 20), 9, 1, .95, "brass", .36); wheel(sc, 158, 482, .95, -24); roll(sc, 164, 512, 101, 18, 6.2, "patcht", "patchm"); hoard(sc, 146, 552, 29, 17, 6, ("crown", "stick"), .46); innsign(sc, 162, 592, .95, -18); swag(sc, 144, 612, 1.0, 7, True)
    if F.dx > 30: hoard(sc, -124, 262, 24, 13, 9, ("cup",), 0); crate(sc, 128, 214, 10, 14, 24, sd=12); swag(sc, 122, 236, 1.0, 8, True); roll(sc, -126, 452, 58, 20, 6.4, "patchp", "patchc"); heap(sc, 124, 500, 22, 12, 13, 4); crate(sc, -122, 590, 11, 15, 12, sd=15); barrel_(sc, 126, 588, "kb6")
    # in front of us: the backs of more heaps
    for i, x in enumerate(spread(37)):
        z = i * 5 % 7; r = 660 + i % 2 * 5
        if z in (0, 4): barrel_(sc, x, r, f"fb{i}", 1.05)
        elif z == 1: heap(sc, Real(x), r + 4, 25, 15, i, 4)
        elif z in (2, 5): roll(sc, Real(x - 6), r, 82, 22, 7, CLOTHS[i % 5], CLOTHS[(i + 2) % 5], sd=i); roll(sc, Real(x + 8), r + 2, 99, 22, 6.6, CLOTHS[(i + 1) % 5], CLOTHS[(i + 3) % 5], sd=i)
        elif z == 3: crate(sc, x, r, 13, 18, i * 17 % 30 - 15, sd=i)
        else: swag(sc, x, r + 3, 1.35, i)
    # beyond the side walls: the same den, going on
    if F.half > 230:
        for sd in (-1, 1):
            x = CW() + 26; n = 0
            while x < F.half + 40:
                v = (n + (sd > 0) * 2) % 4; m = sd * (x + 62); prop_(sc, sd * x, -8, zb - 3, (RD(n * 2.7 + sd) - .5) * 5, seed=n)
                if v == 0: portrait(sc, m, zb - 8 - 25 * ps, ps, (-7, 6)[n % 2], n + 1 + (sd > 0)); hoard(sc, m, Real(F.foot + 14), 24, 11, n + 7, ("one",), .5)
                elif v == 1: washing(sc, [sd * x, sd * (x + 124)] if sd > 0 else [sd * (x + 124), sd * x], zb - 7, -14, [(m - 36, "shirt"), (m - 10, "sockB"), (m + 10, "johns"), (m + 34, "flag")], .74 if F.k > .7 else .60, 7); [barrel_(sc, Real(m + q * 24), Real(F.foot + 12 + abs(q) * 5), f"wb{m:.0f}{q}") for q in (-1, 0, 1)]
                elif v == 2: shield(sc, m - 22, zb * .55, "patchr", "linen", f"shd{m:.0f}", k); crossed(sc, m + 18, zb * .55, f"arms{m:.0f}", k * .9); coffer(sc, Real(m), Real(F.foot + 14), 1.2, 8); lantern(sc, m, -10, zb - 12, .7, 58)
                else: shelf(sc, m, 44, k, n + 9); lantern(sc, m + 50, -10, zb - 12, .6, 54)
                x += 124; n += 1
        for c, r, n in aisle((262, 452, 642, 832), 148): prop_(sc, *at(c, r)[:2], 74, (RD(n * 1.3) - .5) * 5, 6.4, f"ais{c:.0f}_{float(r):.0f}", n)
        for c, r, n in more(70, .72, 6, row=.8):
            z = n % 6; dull(sc, c, r, 22 + 6 * RD(n), 12, n) if z == 0 else roll(sc, c, r, 60 + n * 37 % 60, 21, 6.4, CLOTHS[n % 5], CLOTHS[(n + 2) % 5]) if z in (1, 4) else barrel_(sc, float(c), r, f"m{n}") if z == 2 else crate(sc, c, r, 12, 16, n * 37 % 50 - 25, sd=n) if z == 3 else swag(sc, c, r, 1.2, n)


ALL4 = dict(hideout=hideout)
