"""More to furnish a dungeon's other rooms with, and the plain stone room with its three ways out."""
from akit import *
from exits import *
from kwide_bits import bale, barrel_, rack
S2 = lambda h: under(h, c=(.92, .95, 1.0))
mats({"slime": ("0e160a 1a280e 2c4416 48681e 6f9630 aed058", None), "cobbles": S2("504c4a"), "rug": both("5e2428"), "ruinst": under("4c5a4e", c=(.86, 1.0, .94)), "leafm": under("5e4a32", c=(1.0, .92, .84)), "rust": both("a05628"), "rustd": both("6e4226"), "heartw": under("604630", c=(1.04, .90, .80)), "ashdust": S2("5a5856"), "dry": under("5a5038", c=(.98, .95, .88)),
      "glen": under("40573c", c=(.86, 1.0, .92)), "denrock": S2("4c4a4a"), "cragr": S2("565660"), "starfl": under("30385e"), "noonfl": under("806644", w=(1.10, .96, .76), c=(1.04, .94, .82), s=.95), "voidfl": under("30283a", c=(.96, .90, 1.06)), "crimson": both("7c2630"), "brickd": S2("54423c"), "kingfl": S2("4a4848"), "cloist": under("3c4e3e", c=(.84, .98, .94)), "boards": under("5a442e", c=(1.0, .92, .84), s=.95),
      "plaster": both("6a5e50"), "shingle": both("3c3440"), "canvas": both("8a7a5c"), "skyg": ("2c1c2c 5a3238 9a5838 d08c48 ecbc70 fbe6b0", None), "corona": ("241430 4c2a5c 8a4a7a d88a6a ffd090 fffae0", None), "holy": ("4a3416 80602a bc9440 e6c868 faeaa8 fffef0", None), "voids": ("050308 0c0812 171022 251a36 3a2a52 5a4478", None), "gemr": ("3a0c14 70182a a82a3c d8505a f89a94 ffe0dc", None), "stonegold": under("6a5c40")}, ("slime", "corona", "voids", "skyg", "holy"))
RD = lambda k: float(h1(k))


def stone_room(sc, mat, hw=27, sp=52, holes=(), shut="port", side="bars", fl=None, seed=5, ch=13, bw=25, torches=True, glow=None, lm=None, lp=None, sm=None, sp_=None, wm=None, tmat=None, rough=1.0, paint=None, warm=True, h=30, z1=150, drop=4.6, light=1.0):
    """a wall with a way through its middle, and walls down both sides. shut: port, slide, curtain, or a leaf's kind; lm/lp the leaves' stuff and paint, sm/sp_ the side doors', wm the side walls'"""
    wall(sc, [(0, hw, 0, sp)] + list(holes), ch, bw, seed, mat, rough=rough, tmat=tmat, paint=paint, z1=z1); begin(sc, 0, hw); passage(sc, 0, hw, fl or mat, glow=glow, drop=drop); t = ease(way("n")); s_ = arch_(hw, sp); top = s_ + hw
    [sc.lamp((0, y, 34), (.12 + .5 * way("n")) * light, 48, warm, False) for y in (24, 64)]
    if shut == "port": portcullis(sc, 0, hw, top, t)
    elif shut == "slide": sliding(sc, 0, hw, top + 2, t, lm or mat, lp)
    elif shut == "curtain": curtain(sc, 0, hw, top + 2, t, lm or "velvet")
    elif shut: north_leaves(sc, 0, hw, top, t, shut, mat=lm, paint=lp and (lambda q: lp), top=arch_top(hw, s_))
    sidewalls(sc, wm or mat, h); side_leaves(sc, side, mat=sm, paint=sp_)
    if torches: jamb_torches(sc)
    return top
def curtain(sc, x, hw, h, t, mat):
    for q in (-1, 1): a = x + q * (hw + 1); b = x + q * (hw + 1) * t * .74; hang(sc, min(a, b), max(a, b), 6, 1, h, mat, f"curt{q}", tail=0, folds=2 + 1.2 * t, wave=1.4 + t, seed=q, rod=False)
def edge(sc, fn, gap=27, r0=112, r1=650, off=9, z=5, moves=True):
    """things lying down both sides, stepping out of a side way as it opens (moves), or trees, which stay where they are: fn(column, row, a number, the side)"""
    for sd, d in SIDES:
        for i, r in enumerate(range(r0, r1, gap)): fn(Real(sd * (CW() + off + (i % 2) * z)), lane(sd, r) if moves else stay(r), i * 2 + (sd > 0), sd)
def skulls(R, N, P):
    """a wall built of them"""
    u, v = R[:, 0], R[:, 2] * CE; j = np.floor(v / 8); u = u + np.mod(j, 2) * 4.5 + (h1(j * 3.3) - .5) * 3; i = np.floor(u / 9); g = h1(i * 3.7 + j * 9.1); lx, lz = u - i * 9 - 4.5 + (h1(i * 5.1 + j * 2.3) - .5) * 1.0, v - j * 8 - 4
    on = (np.hypot(lx / 4.1, (lz - .7) / 3.5) < 1) | ((np.abs(lx) < 2.4) & (lz < -.5) & (lz > -3.6)); eye = np.hypot(np.abs(lx) - 1.8, lz - .4) < 1.15; no = (np.abs(lx) < .6) & (lz < -1) & (lz > -2.2); return dict(mat=np.where(on & ~eye & ~no, MI["bone"], MI["hole"]), add=np.where(on, (g - .5) * .24 - .26 + np.where(lz > 2.4, .10, 0), 0))
def crate(sc, c, r, w=9, h=15, a=0, z=0, sd=1):
    f = Fig(sc, at(c, r, z), rot("z", a), f"crate{c}_{r}_{z}"); f.add(box(-w, w, -w * .8, w * .8, 0, h), "wood", "b", False, planks(5, "z", "x", sd, CE, "wood", 60), boost=-.02); [f.add(box(q * w - 1.7, q * w + 1.7, -w * .8 - .9, -w * .8 + .5, 0, h), "wood2", f"e{q}", False, line=.4, boost=.06) for q in (-.9, .9)]; f.add(box(-w - .5, w + .5, -w * .8 - .5, w * .8 + .5, h - 1.6, h), "wood2", "t", False, planks(6, "y", "x", sd, 1, "wood2", 60), line=.5, boost=.04)
def heap(sc, c, r, w, h, sd=1, gems=3, z=0):
    p = at(c, r, z); g = f"heap{c}_{r}"; sc.add(ball(p[0], p[1], z, w, w * .55, h, 1, 22, 9), "coin", g, "h", True, coins(3, sd), ink=True, boost=-.12); [sc.add(ball(p[0] + (RD(sd + i * 3.3) - .5) * w * 1.3, p[1] - w * .35, z + h * (.25 + .4 * RD(sd * 2 + i)), 2.2, 2, 2.2, U=6, Vn=4), ("gemr", "shard", "rune")[(i + sd) % 3], g, f"g{i}", False, ink=True, line=.3) for i in range(gems)]
def coffer(sc, c, r, s=1.0, a=0, mat="wood", trim="gold", open_=True):
    f = Fig(sc, at(c, r), rot("z", a), f"cof{c}_{r}"); b = lambda *q: tuple(v * s for v in q); f.add(box(*b(-10, 10, -6, 6, 0, 9)), mat, "b", False, planks(4, "z", "x", 3, CE, mat, 60)); [f.add(box(*b(x - 1.1, x + 1.1, -6.9, 6.9, 0, 9.4)), trim, f"s{x}", False, line=.4) for x in (-7.5, 7.5)]; f.add(box(*b(-2, 2, -7.6, -5.6, 4.4, 9)), trim, "lk", False, line=.4, boost=.1)
    if open_: f.add(ball(0, 0, 8.4 * s, 9 * s, 5 * s, 4.2 * s, 1, 16, 8), "coin", "gold", True, coins(2.6, c), boost=-.06, line=.6); f.add(move(box(*b(-10, 10, -1.4, 1.4, 0, 9)), 0, 6 * s, 9 * s, R=rot("x", -22)), mat, "lid", False, planks(4, "z", "x", 5, CE, mat, 60), boost=.04)
    else: f.add(move(slab([(-6.6 * s * math.cos(math.pi * i / 8), 6 * s * math.sin(math.pi * i / 8)) for i in range(9)], 20 * s), 0, 0, 9 * s, R=rot("z", 90)), mat, "lid", False, boost=.05)
def sarc(sc, c, r, a=0, mat="granite", L=19, w=9.5, h=12, slid=0, figure=True):
    """a stone coffin lying north to south, someone carved on its lid"""
    f = Fig(sc, at(c, r), rot("z", a), f"sarc{c}_{r}"); f.add(box(-w, w, -L, L, 0, h), mat, "b", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 0] + 40, 6.4) - 3.2) < 1) & (N[:, 2] < .5) & (R[:, 2] > 2.5) & (R[:, 2] < h - 2), -.2, 0))); f.add(box(-w + 2, w - 2, -L + 2, L - 2, h - .5, h + .2), "hole", "in", False); q = f.sub((slid * w, 0, h), rot("z", slid * 16)); q.add(box(-w - 1.5, w + 1.5, -L - 1.5, L + 1.5, 0, 3.4), mat, "lid", False, worn(c), boost=.07, line=.6)
    if figure: q.add(ball(0, -3, 4.6, 5.4, 12, 3, 1, 14, 8), mat, "bd", True, boost=.02, line=.6); q.add(ball(0, 12.4, 5.2, 3.4, 3.8, 3.2), mat, "hd", True, boost=.08, line=.6); q.add(box(-.8, .8, -13, 5, 6.6, 8.2), mat, "sw", False, boost=.14, line=.4); q.add(box(-3.4, 3.4, 2, 3.6, 6.6, 8.2), mat, "gd", False, boost=.14, line=.4)
def pinions(sc, x, y, z, s, mat, grp, up=1.0, boost=.02):
    """two wings, spread"""
    P_ = [(0, -6), (3, 6), (9, 18), (19, 27), (32, 31), (30, 21), (28, 11), (24, 2), (19, -7), (13, -14), (7, -17), (2, -15)]
    for q in (-1, 1): g = slab([(q * a * s, b * s * up) for a, b in (P_ if q > 0 else P_[::-1])], 3 * s); sc.add(move(g, x + q * 3 * s, y, z), mat, grp, f"wing{q}", False, lambda R, N, P: (lambda k: dict(add=np.where(np.mod(k, 1) < .22, -.20, np.where(k < 1, .06, 0)) - np.hypot(R[:, 0], R[:, 2]) * .002))(np.arctan2(R[:, 2] + 14 * s, np.abs(R[:, 0]) + 5 * s) * 5.2), g[0], ink=True, line=.6, boost=boost)
def statue(sc, x, y, z, h, mat, grp, kind="sword", eyes=None, boost=0.0):
    """a robed or armoured figure h tall, facing south; kind: sword (point down between its hands), pray, spear"""
    k = dict(grp=grp, ink=True, line=.7); w = h / 60; fold = lambda R, N, P: dict(add=np.where(np.sin((P[:, 0] - x) / w * .95) > .6, .10, np.where(np.sin((P[:, 0] - x) / w * .95) < -.55, -.14, 0)))
    sc.add(loft([(z, 11 * w, 8 * w, x, y, 2), (z + h * .3, 8.4 * w, 6.4 * w, x, y, 2), (z + h * .56, 8 * w, 6 * w, x, y, 2), (z + h * .72, 11 * w, 6.4 * w, x, y, 2.4), (z + h * .80, 7 * w, 5 * w, x, y, 2), (z + h * .83, 3.4 * w, 3.4 * w, x, y, 2)], 22), mat, name="robe", smooth=True, paint=fold, boost=boost, **k); sc.add(ball(x, y, z + h * .91, 5.2 * w, 5.2 * w, 6.4 * w, 1, 14, 10), mat, name="head", smooth=True, boost=boost + .06, paint=lambda R, N, P: dict(mat=np.where((np.abs(P[:, 0] - x) < 3.2 * w) & (np.abs(P[:, 2] - z - h * .905) < 1.6 * w) & (P[:, 1] < y), MI["hole"], MI[mat])), **k)
    [sc.add(ball(x + q * 10.4 * w, y, z + h * .72, 4.6 * w, 4.6 * w, 4.2 * w, 1, 12, 8), mat, name=f"sh{q}", smooth=True, boost=boost + .06, **k) for q in (-1, 1)]; hz = z + h * (.52 if kind != "pray" else .62); [sc.add(tube([(x + q * 10 * w, y - 1, z + h * .70), (x + q * 9.4 * w, y - 6 * w, z + h * .54), (x + q * 1.4 * w, y - 9 * w, hz)], 2.7 * w, 8), mat, name=f"arm{q}", smooth=True, boost=boost + .03, **k) for q in (-1, 1)]
    if kind == "sword": sc.add(box(x - 1.7 * w, x + 1.7 * w, y - 11.5 * w, y - 10 * w, z + 1, hz - 2), mat, name="bl", boost=boost + .12, **k); sc.add(box(x - 6.4 * w, x + 6.4 * w, y - 12 * w, y - 9.6 * w, hz - 3 * w, hz - .4 * w), mat, name="gd", boost=boost + .12, **k); sc.add(ball(x, y - 10.8 * w, hz + 6 * w, 1.8 * w, 1.8 * w, 1.8 * w, U=8, Vn=6), mat, name="pm", boost=boost + .1, **k)
    if eyes: [sc.add(ball(x + q * 1.9 * w, y - 5.2 * w, z + h * .905, 1.0, .8, 1.0, U=6, Vn=4), eyes, name=f"ey{q}", cast=False, boost=.2, **k) for q in (-1, 1)]
def tent(sc, c, r, s, mat="hides", sd=1):
    p = at(c, r); g = f"tent{c}"; tri = lambda w, h: [(-w * s, 0), (w * s, 0), (0, h * s)]; sc.add(move(slab(tri(27, 40), 34 * s), p[0], p[1] + 17 * s, 0), mat, g, "t", False, lambda R, N, P: dict(add=np.where(np.abs(np.mod(P[:, 0] * .7 + P[:, 2] * .5 + sd * 5, 17) - 8) < .9, -.18, 0) + np.where(n2(P[:, 0] / 8, P[:, 2] / 7, sd) > .6, -.08, .02)), ink=True); sc.add(move(slab(tri(12, 28), 1.4), p[0], p[1] - .6, 0), "hole", g, "o", False, ink=True); [sc.add(tube([p + [q * 29 * s, -1, 0], p + [-q * 4 * s, -1, 47 * s]], 1.4 * s, 6, bend=False), "wood", g, f"p{q}", False, ink=True, boost=.06) for q in (-1, 1)]
def vines(sc, x, z0, z1, sd, y=-5, mat="thorn", lf="leaf"):
    g = f"vine{x:.0f}_{sd}"; pts = [(x + (RD(sd + j * 3.1) - .5) * 9, y, z1 + (z0 - z1) * j / 4) for j in range(5)]; sc.add(tube(pts, lambda t: 1.7 - t * .8, 6), mat, g, "s", True, ink=True, line=.4); [sc.add(ball(e[0] + (j % 2 * 2 - 1) * 2.6, e[1] - 1, e[2], 3.0, 1.6, 2.4, U=8, Vn=5), lf, g, "l", True, ink=True, line=.4, boost=.02) for j, e in enumerate(curve(pts, 4)[1:])]
def cliff(sc, mat, hw=0, sp=0, amp=16, step=13, z1=156, seed=3, paint=None, x0=None, x1=None, y=6, grp="cliff"):
    """a face of living rock, with a mouth in it if asked"""
    a, b = x0 if x0 is not None else -F.half - 50, x1 if x1 is not None else F.half + 50; nx, nz = int(round((b - a) / step)), int(z1 / step); V, Fc = [], []; s_ = arch_(hw, sp) if hw else 0
    for i in range(nx + 1):
        for j in range(nz + 1): u = a + i * step; V.append((u + (RD(i * 7.1 + j * 3.3) - .5) * step * .34, y - amp * float(n2(np.array([u / 15 + seed]), np.array([j * .5]), seed)[0]) + j * 1.0 - (j == 0) * 3, j * step))
    for i in range(nx):
        for j in range(nz):
            u, w = a + (i + .5) * step, (j + .5) * step
            if hw and abs(u) < hw + 1 and (w < s_ or math.hypot(u, w - s_) < hw + 1): continue
            k, l = i * (nz + 1) + j, (i + 1) * (nz + 1) + j; Fc += [(k, l, l + 1), (k, l + 1, k + 1)] if (i + j) % 2 else [(k, l, k + 1), (l, l + 1, k + 1)]
    rk = lambda R, N, P: (lambda q: dict(add=np.where(q < .26, -.14, np.where(q > .78, .09, 0))))(h1(np.floor(P[:, 0] / 9 + np.floor(P[:, 2] / 12) * .5) * 3.1 + np.floor(P[:, 2] / 12) * 7.7)); sc.add((V, Fc), mat, grp, "rock", False, paint or rk, ink=True)
def shield(sc, x, z, a, b, grp, s=1.0, trim="iron"):
    g = slab([(10 * s * math.cos(math.pi * i / 12), 10 * s * math.sin(math.pi * i / 12)) for i in range(24)], 2.4); sc.add(move(g, x, -5, z), a, grp, "sh", False, lambda R, N, P: (lambda d: dict(mat=np.where(d > 8.2 * s, MI[trim], np.where(d < 2.4 * s, MI[trim], np.where((R[:, 0] > 0) ^ (R[:, 2] > 0), MI[a], MI[b]))), add=np.where(d < 2.4 * s, .15, 0)))(np.hypot(R[:, 0], R[:, 2])), g[0], ink=True, boost=.04)
def crossed(sc, x, z, grp, s=1.0):
    for q in (-1, 1): f = Fig(sc, (x, -3 - q * .6, z), rot("y", q * 42), grp + str(q)); f.add(slab([(-1.7 * s, -10 * s), (-1.7 * s, 15 * s), (0, 19 * s), (1.7 * s, 15 * s), (1.7 * s, -10 * s)], 1.2), "steel", "bl", False, boost=-.02); f.add(box(-5 * s, 5 * s, -1, 1, -11.6 * s, -9.6 * s), "brass", "g", False, line=.4); f.add(box(-1 * s, 1 * s, -.8, .8, -17 * s, -11 * s), "leather", "h", False, line=.4)
def cage(sc, x, z, grp, s=1.0, y=-12, top=150, bones=True):
    links(sc, (x, y, top), (x, y, z + 32 * s), 2.4, .8, "iron", grp); sc.add(lathe(x, y, z + 25 * s, [(9.6 * s, 0), (6 * s, 5 * s), (.4, 8 * s)], 12), "iron", grp, "tp", False, ink=True, boost=.05); sc.add(lathe(x, y, z, [(9.8 * s, 0), (9.8 * s, 2)], 12), "iron", grp, "bt", False, ink=True, boost=.05); [sc.add(tube([(x + 9 * s * math.cos(a), y + 9 * s * math.sin(a), z), (x + 9 * s * math.cos(a), y + 9 * s * math.sin(a), z + 26 * s)], .8, 5, bend=False), "iron", grp, "b", False, ink=True, boost=.06, line=.4) for a in np.arange(8) * math.pi / 4 + .3]
    if bones: f = Fig(sc, (x, y, z + 2), None, grp); f.add(ball(0, 0, 13 * s, 3.8 * s, 3.8 * s, 3.6 * s), "bone", "sk", True, lambda R, N, P: dict(mat=np.where(np.hypot(np.abs(R[:, 0]) - 1.5 * s, R[:, 2] - 13 * s) < 1.0 * s, MI["hole"], MI["bone"])), boost=-.14); f.add(ball(0, 0, 4 * s, 5.4 * s, 4 * s, 5 * s), "linen", "bd", True, boost=-.24)
def awning(sc, x0, x1, y, z, a, b, grp, n=6, out=24, fall=12):
    sc.add(([(x0, y, z), (x1, y, z), (x1, y - out, z - fall), (x0, y - out, z - fall)], QUAD), a, grp, "aw", False, lambda R, N, P: dict(mat=np.where(np.mod(np.floor((P[:, 0] - x0) / (x1 - x0) * n), 2) == 0, MI[a], MI[b])), ink=True, boost=-.02); sc.add(([(x0, y - out, z - fall - 5), (x1, y - out, z - fall - 5), (x1, y - out, z - fall), (x0, y - out, z - fall)], QUAD), a, grp, "fr", False, lambda R, N, P: dict(mat=np.where(np.mod(np.floor((P[:, 0] - x0) / (x1 - x0) * n), 2) == 0, MI[a], MI[b]), add=np.full(len(R), -.12)), ink=True, line=.3); [sc.add(tube([(x, y - out + 1, 0), (x, y - out + 1, z - fall)], 1.3, 6, bend=False), "wood", grp, "p", False, ink=True, boost=.02) for x in (x0 + 2, x1 - 2)]
def heaven(sc, fn, mat="sky"):
    """whatever is behind an open edge: fn(column, row counted from the wall's foot on 90) -> material number, tone 0..5"""
    y = 420; z = lambda row: (sc.R0 - row - y * sc.se) / sc.ce; w = F.half + 60
    def p(R, N, P): c, r = np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)) - F.foot + 90; m, t = fn(c, r); return dict(mat=m, add=tone(np.clip(np.floor(t + bay(c, r)), 0, 5)))
    sc.add(([(-w, y, z(-400)), (w, y, z(-400)), (w, y, z(F.foot + 30)), (-w, y, z(F.foot + 30))], QUAD), mat, "sky", "sky", False, p, cast=False)
def strip(q, a, b, w, half=True):
    """how far a pixel is from a line on the ground, less than w: a, b (column, row)"""
    x0, y0, x1, y1 = C(*a), M(a[1]) if not isinstance(a[1], Real) else a[1], C(*b), M(b[1]) if not isinstance(b[1], Real) else b[1]; dx, dy = x1 - x0, (y1 - y0) * 1.55; t = np.clip(((q.c - x0) * dx + (q.r - y0) * 1.55 * dy) / (dx * dx + dy * dy), 0, 1); return np.hypot(q.c - x0 - t * dx, (q.r - y0) * 1.55 - t * dy) < w
def ringstones(q, d, a, r0, r1, n, mat, add=.0, gap=.08, seed=1.0):
    k = np.floor(a * n / 2 / math.pi + 50); f = np.mod(a * n / 2 / math.pi + 50, 1); on = (d >= r0) & (d < r1); jt = on & ((f < gap) | (d < r0 + 1.4)); over(q, on, mat, add + (h1(k * 3.7 + seed) - .5) * .12, 0); over(q, jt, "mortar", 0, 0); return on & ~jt
def wedge(q, cols, r0, r1): return (np.abs(q.c - (cols[0] + cols[1]) / 2) < (cols[1] - cols[0]) / 2) & (q.r > r0) & (q.r < r1)
