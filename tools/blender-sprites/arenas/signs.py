"""The signs that show the three ways on: an iron plate with a point, its trim and the thing on it telling what lies that way.
RUN  blender -b --factory-startup -P signs.py [-- <omen>...]  -> out/signs/<omen>_<n|w|e>[_lit].png (56 x 64 or 64 x 56), in the Black Keep's look. PICTURES ONLY."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *
OUTS = os.path.join(keng.OUT, "signs"); os.makedirs(OUTS, exist_ok=True)
mats({"plateD": ("0b0b11 13141b 1c1e28 282b37 383d4b 505766", None), "trimG": ("3a2408 6b4512 a06e20 d09a38 f0c868 fff0b8", None), "trimR": ("2a0708 5a1010 8f1c1a c8362a f0644a ffb49a", None), "trimT": ("0a2a1c 14503a 22805a 44b482 86e0ac d8ffe4", None),
      "feltG": ("140e08 1e150b 2b1e10 3c2a16 523a20 6c5030", None), "feltR": ("12060a 1e090d 2e0d12 421319 5c1b20 7c2a2a", None), "feltT": ("06120e 0a1c16 0f2a20 173c2e 22543f 337056", None),
      "trimP": ("2c2414 5a4a2a 8c7646 bda56a e2d09a fff4d0", None), "feltP": ("100c0a 1a1310 281e18 392b22 4c3b2e 645040", None), "chart": ("3a2814 6e4f26 a07c3e cfa95c ecd08a fbeab4", None), "inkb": ("1c0f08 241409 2c190c 341e0f 3c2412 442a16", None), "inkr": ("4a0808 7a0e0c a81612 d0201a e8382c ff6a54", None)})
OMEN = dict(safe=("trimG", "feltG"), ominous=("trimR", "feltR"), treasure=("trimT", "feltT"), map=("trimP", "feltP"))
B, T = 21.0, 14.0                                                                            # half the plate, and how far its point stands out


def shape(d, g):
    """the plate's outline shrunk by g, its point towards d"""
    b, c = B - g, 6 - g * .35; t = B + T - g * 1.35; P = [(-b + c, -b), (b - c, -b), (b, -b + c), (b, b - 1), (0, t), (-b, b - 1), (-b, -b + c)]
    return P if d == "n" else [(-z, x) for x, z in P] if d == "w" else [(z, -x) for x, z in P]
def lantern(f):
    f.add(lathe(0, 0, -13, [(.1, 0), (8.6, 0), (8.6, 2.4), (6.6, 4)], 16), "iron", "base", boost=.14); f.add(lathe(0, 0, 6.5, [(8.4, 0), (8.8, 1.4), (4.4, 5.6), (2, 7), (.1, 7.2)], 16), "iron", "cap", boost=.16)
    f.add(lathe(0, 0, -9, [(5.6, 0), (6.6, 4), (6.6, 11), (5.6, 15.6)], 16), "flame", "flame", True, lambda R, N, P: dict(add=np.clip(.30 - np.hypot(R[:, 0] * 1.1, (R[:, 2] + 3) * .7) * .075, -.42, .36)), cast=False)
    for x in (-6.6, 0, 6.6): f.add(tube([(x, -6.4 if not x else -1, -10), (x, -6.4 if not x else -1, 7)], .8, 6, bend=False), "iron", f"b{x}", False, boost=.1, line=.3)
    f.add(ring((0, 0, 15.4), 3.6, .95, "y", 14), "iron", "ring", boost=.2)
def horned(f):
    sk = lambda R, N, P: dict(mat=np.where((np.hypot((np.abs(R[:, 0]) - 3.9) * .95, R[:, 2] + .6 - (np.abs(R[:, 0]) - 3.9) * .35) < 2.5), np.where(np.hypot(np.abs(R[:, 0]) - 3.7, R[:, 2] + .6) < 1.1, MI["redfire"], MI["hole"]), np.where((np.abs(R[:, 0]) < 1.3 - (R[:, 2] + 6.5) * .3) & (R[:, 2] < -3) & (R[:, 2] > -6.4), MI["hole"], MI["bone"])), add=np.where(np.hypot(np.abs(R[:, 0]) - 3.7, R[:, 2] + .6) < 1.1, -.05, 0))
    f.add(ball(0, 0, 1.6, 9, 7, 8.6), "bone", "sk", True, sk); f.add(box(-5.4, 5.4, -6, 2, -11, -4.6, .5), "bone", "jaw", False, lambda R, N, P: dict(mat=np.where((np.mod(np.floor(R[:, 0] + 21), 3) == 0) & (R[:, 2] < -7), MI["hole"], np.where((np.abs(R[:, 0]) < 1.6) & (R[:, 2] > -6.4), MI["hole"], MI["bone"])), add=0 * R[:, 0]))
    for q in (-1, 1): f.add(tube([(q * 6.5, 0, 5), (q * 12, -1, 7), (q * 14, -2, 13), (q * 10.6, -3, 17)], lambda t: 3.2 * (1 - t) ** .8 + .3, 9), "lead", f"horn{q}", True, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 3) < 1, -.12, .06)), boost=.14)
def chest(f):
    w = planks(4.6, "z", "x", 3, 1, "wood", 40, nails=False); f.add(box(-12, 12, -6, 6, -12, -2), "wood", "box", False, w, boost=.12); lid = move(lathe(0, 0, -12, [(.1, 0), (6.4, 0), (6.4, 24), (.1, 24)], 20), R=rot("y", 90)); V = np.array(lid[0]); V[:, 2] = np.maximum(V[:, 2], 0); f.add(move((V, lid[1]), 0, 5, 7, R=rot("x", -58)), "wood", "lid", False, planks(4.6, "z", "x", 5, 1, "wood", 40, nails=False), boost=.05)
    for i in range(26): u, v, z = (float(h1(i * 3.1 + k * 7.7)) for k in range(3)); f.add(ball((u - .5) * 20, -3 + v * 5, -1.6 + (1 - abs(u - .5) * 1.8) * 6 * z, 2.5, 1.6, 2.0, U=9, Vn=6), "trimG", f"c{i % 4}", True, boost=.02, line=.3)
    for x in (-10.4, 10.4): f.add(box(x - 1.5, x + 1.5, -6.9, -5.9, -12, -1.6), "trimG", f"st{x}", False, boost=-.14, line=.4)
    f.add(box(-12.4, 12.4, -6.8, -5.9, -3.2, -1.4), "trimG", "rim", False, boost=-.10, line=.4); f.add(box(-2.4, 2.4, -7.8, -6, -7.6, -1.8), "trimG", "lock", False, lambda R, N, P: dict(mat=np.where(np.hypot(R[:, 0], R[:, 2] + 4.8) < 1.1, MI["hole"], MI["trimG"])), boost=.0); f.add(ball(6.4, -4.4, 2.8, 2.4, 2, 2.6), "g_red" if False else "scarlet", "gem", True, boost=.2)
def chart(f):
    """a torn scrap of map: a dotted line, winding over it to a red cross. Everything on it is counted in whole pixels, so the dots stay dots"""
    L = np.array(curve([(-12, -5, 0), (-9, -9, 0), (-2, -10, 0), (5, -8, 0), (4, -3, 0), (-3, -1.4, 0), (-9, 1, 0), (-9, 7, 0), (-3, 8.4, 0), (1, 6, 0)], 12)); D = np.r_[0, np.cumsum(np.hypot(*np.diff(L[:, :2], axis=0).T))]; way_ = [(round(float(np.interp(l, D, L[:, 0]))), round(float(np.interp(l, D, L[:, 1])))) for l in np.arange(0, D[-1] - 1, 4.05)]
    edge = [(-15.4, -11), (-13.4, -13.2), (-8, -12.4), (-5, -13.6), (1, -12.8), (4, -13.8), (10, -13), (14.6, -13.4), (13.6, -8), (15.4, -4), (14.2, 1), (15.6, 5), (14.4, 10), (15, 13.2), (9, 14.4), (7, 12.8), (2, 14.6), (-3, 13.4), (-9, 14.8), (-14.6, 13.4), (-13.8, 8), (-15.4, 4), (-14, -2), (-15.8, -6)]
    def ink(R, N, P):
        u, v = np.floor(P[:, 0]) + .5, np.floor(P[:, 2]) + .5; m = np.full(len(R), MI["chart"]); d = np.min([np.hypot(R[:, 0] - (a[0] + (b[0] - a[0]) * t), R[:, 2] - (a[1] + (b[1] - a[1]) * t)) for a, b in zip(edge, edge[1:] + edge[:1]) for t in np.linspace(0, 1, 7)], axis=0); a = np.where(d < 1.5, -.20, np.where(d < 3.2, -.05, .08)); a = np.where((np.abs(R[:, 0] + 4.6) < .5) | (np.abs(R[:, 2] - 1.4) < .5), a - .10, a)
        for x, y in way_: on = (np.abs(u - x) < 1.1) & (np.abs(v - y) < 1.1); m = np.where(on, MI["inkb"], m); a = np.where(on, 0, a)
        x, y = 8, 4; q = np.maximum(np.abs(u - x), np.abs(v - y)); on = (np.minimum(np.abs(u - x - v + y), np.abs(u - x + v - y)) < 2.1) & (q < 5.6); m = np.where(on, MI["inkr"], m); a = np.where(on, .05, a); return dict(mat=m, add=a)
    g = slab(edge, 1.6); f.add(move(g, R=rot("y", -5)), "chart", "scrap", False, ink, boost=.02)
    f.add(move(lathe(0, 0, -3.6, [(.1, 0), (1.9, .2), (1.9, 7), (.1, 7.2)], 10), 12.4, -2.0, -11.4, R=rot("y", 52)), "chart", "curl", True, boost=-.04, line=.3)
ICON = dict(safe=lantern, ominous=horned, treasure=chest, map=chart)


def sign(om, d, lit):
    tr, felt = OMEN[om]; sc = Scene(0.0); sc.R0 = 0; sc.amb, sc.key_i, sc.key = .30, .52, unit((-.45, -.62, .64)); g = "sign"; up = .10 * lit
    dent = lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 3) * 3.1 + np.floor(R[:, 2] / 3) * 7.7) > .88, -.10, np.where(h1(np.floor(R[:, 0] / 2) * 5.1 + np.floor(R[:, 2] / 2) * 2.7) > .95, .10, 0)))
    for k, (gap, y, th, m, b, fn) in enumerate(((0, 0, 6, "iron", .06, dent), (3.4, -3.6, 2.4, tr, .02 + up, None), (5.6, -4.6, 1.6, "plateD", -.16, None))): sc.add(move(slab(shape(d, gap), th), 0, y, 0), m, g, f"p{k}", False, fn, slab(shape(d, gap), th)[0], ink=True, boost=b, line=.3)
    c = 13.4; felt_ = lambda R, N, P: dict(add=np.where(np.hypot(R[:, 0], R[:, 2]) < 12, .10 + up, 0) - np.where(np.hypot(R[:, 0], R[:, 2]) > 15.5, .10, 0) + (bay(np.floor(P[:, 0]), np.floor(P[:, 2])) - .5) * .12)
    sc.add(move(slab([(16.6 * math.cos(math.pi * t / 16), 16.6 * math.sin(math.pi * t / 16)) for t in range(32)], 1.4), 0, -5.2, 0), felt, g, "felt", False, felt_, ink=True, boost=0, line=.3)
    a0, a1 = B - .5, B + T - 6.4; tri = [(-9.4, a0 - 3.2), (0, a1), (9.4, a0 - 3.2), (6.0, a0 - 4.4), (0, a1 - 5.8), (-6.0, a0 - 4.4)]; tri = tri if d == "n" else [(-z, x) for x, z in tri] if d == "w" else [(z, -x) for x, z in tri]
    V = [(x, y, z) for y in (-9.0, -5) for x, z in tri]; q = [(0, 1, 4), (0, 4, 5), (1, 2, 3), (1, 3, 4)]; sc.add((V, q + [(a + 6, c_ + 6, b + 6) for a, b, c_ in q] + [f for i in range(6) for f in ((i, i + 6, (i + 1) % 6 + 6), (i, (i + 1) % 6 + 6, (i + 1) % 6))]), tr, g, "point", False, ink=True, boost=.26 + up, line=.2)
    for x, z in ((-B + 4.6, -B + 4.6), (B - 4.6, -B + 4.6), (-B + 4.6, B - 5), (B - 4.6, B - 5)): x, z = (x, z) if d == "n" else (-z, x) if d == "w" else (z, -x); sc.add(ball(x, -6.4, z, 2.0, 1.6, 2.0, U=10, Vn=6), "steel", g, f"rv{x:.0f}{z:.0f}", True, ink=True, boost=.10, line=.3)
    sc.lamp((-16, -46, 26), .75 if om == "treasure" else .22, 40, True, False); f = Fig(sc, (0, -14, -2.5 if d == "n" else 0), rot("x", 14) if om == "treasure" else None, "icon"); ICON[om](f)
    W, H = (56, 64) if d == "n" else (64, 56); cx, cy = {"n": (28, 40), "w": (40, 28), "e": (24, 28)}[d]; img = sc.render(-cx, -cy, W - cx, H - cy, alpha=True); png(os.path.join(OUTS, f"{om}_{d}{'_lit' if lit else ''}.png"), img)
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []                      # -- map : just that one
for om in ONLY or OMEN:
    for d in "nwe":
        for lit in (0, 1): sign(om, d, lit)
