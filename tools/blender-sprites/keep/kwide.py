"""The Black Keep's rooms built out for any window: 270 more columns either side, and rows beyond the phone's for tall ones.
RUN  bash kwide.sh <home|hall|desk|vault3|vault5|vault9> [~flame phase] [mask]    -> out/w_<name>[_<phase>].png, then node kwide.cjs
The middle 195 columns must stay pixel for pixel the approved pictures: the new lamps fade out before they reach it, and kwide.cjs says how many
pixels moved. vault3/5/9 = the nine tomes three, five or nine to a row."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archivist, library
from archivist import *
import home as home_, hall as hall_, items
import importlib.util as _u
_s = _u.spec_from_file_location("forge_wide", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "forge", "wide.py")); fw = _u.module_from_spec(_s); _s.loader.exec_module(fw)   # the Smithy's wide room: barrels, crates, logs, helms, stands

mats({"straw": ("160f0c 33230f 5f451c 8f6d2e bb9548 dcbf74", "11111a 24222a 423d3a 655d4c 8c8263 b0a785")})
HALF = 270; E_ = 98 + HALF + 12; WX0, WX1 = -98 - HALF, 97 + HALF
# rows each picture runs over: (first, last)
ROWS = dict(home=(-110, 392), hall=(0, 502), desk=(0, 209), vault3=(0, 440), vault5=(0, 340), vault9=(0, 340))


class Wide(Scene):
    """Side lamps only count out here (or below the phone's last row), so the approved middle keeps its light."""
    def __init__(s, elev=25.0): super().__init__(elev); s.side = []; s.low = 1e9; s.near = 99
    def light(s, P, N, back=None):
        L, share = super().light(P, N, back); warm = L * share; cold = L - warm; off = P + N * .25
        row = s.R0 - (P[:, 1] * s.se + P[:, 2] * s.ce); far = np.maximum(np.clip((np.abs(P[:, 0]) - s.near) / 26, 0, 1), np.clip((row - s.low) / 14, 0, 1))
        for p, I, r, w, shd in s.side:
            v = p - P; d = np.linalg.norm(v, axis=1); u = v / np.maximum(d, 1e-6)[:, None]; c = np.maximum((N * u).sum(1) * .8 + .2, 0) * I / (1 + (d / r) ** 2) * far
            if shd:
                for i in np.nonzero(c > .03)[0]:
                    if s.stree.ray_cast(tuple(off[i]), tuple(u[i]), max(d[i] - 3, .1))[2] is not None: c[i] *= .22
            if w: warm += c
            else: cold += c
        return cold + warm, warm / np.maximum(cold + warm, 1e-6)


def quad(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2), (0, 2, 3)]
def glow(sc, p, i, r, warm=True, shadow=True): sc.side.append((np.array(p, float), i, r, warm, shadow))
def storch(sc, x, y, z, ph, s=1.0, i=.95, r=40, tag=""): torch(sc, x, y, z, ph, s, 0, tag=tag); glow(sc, (x, y - 8 * s - 9, z + 7), i, r)
def scandle(sc, x, y, z, h, grp, i=.34, r=20): candle(sc, x, y, z, h, grp); glow(sc, (x, y - 6, z + h + 4), i, r, True, False)
SIDES = ((-E_, -99), (99, E_))


# ==================================================================== Home ===
def bale(sc, x, y, z, a, grp, w=9, h=7.5):
    g = box(-w, w, -6, 6, 0, h); st = lambda R, N, P: dict(add=np.where(np.abs(np.abs(R[:, 0]) - w * .45) < .8, -.30, (h1(np.floor(R[:, 0] / 2.2) * 3.1 + np.floor(R[:, 2] / 1.3) * 7.7 + np.floor(R[:, 1] / 2) * 1.9) - .5) * .26))
    sc.add(move(g, x, y, z, R=rot("z", a)), "straw", grp, "bale", False, st, g[0], ink=True, line=.5, boost=-.04)


def dummy(sc, x, y, grp, a=0):
    """a straw man on a post, much hit"""
    f = Fig(sc, (x, y, 0), rot("z", a), grp); st = lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 8) < 1.3, -.28, (h1(np.floor(R[:, 0] / 1.8) * 3.7 + np.floor(R[:, 2] / 2.6) * 5.3) - .5) * .30))
    f.add(tube([(0, 0, 0), (0, 0, 44)], 1.8, 8, bend=False), "wood", "post", False); f.add(tube([(-15, 0, 33), (15, 0, 33)], 1.7, 8, bend=False), "wood", "arms", False, boost=.05)
    f.add(loft([(16, 5, 4.4, 0, -.6, 2.2), (24, 7.4, 6, 0, -.8, 2.2), (34, 7.8, 6, 0, -.8, 2.2), (38, 4, 4, 0, -.6, 2)], 20), "straw", "straw", True, st); f.add(ball(0, -.8, 43.6, 5, 4.8, 5.6), "leather", "sack", True, grime(.12))
    for s in (-1, 1): f.add(tube([(s * 9, 0, 33), (s * 15.5, 0, 33)], 2.9, 8, bend=False), "straw", f"cuff{s}", True, st, boost=.04)
    f.add(box(-6, 6, -7.4, -6.2, 25, 30), "scarlet", "rag", False, line=.4)
    for x_, z_ in ((-2, 34.5), (3, 21)): f.add(tube([(x_, -5, z_), (x_ + 2, -17, z_ + 4)], .6, 6, bend=False), "wood", f"shaft{z_}", False, boost=.2, line=.4); f.add(box(x_ + .6, x_ + 3, -18.4, -14, z_ + 2.6, z_ + 6), "bone", f"fletch{z_}", False, line=.4)


def target(sc, x, y, grp, r=13):
    f = Fig(sc, (x, y, 24), rot("x", -12), grp); ringp = lambda R, N, P: dict(mat=np.where(np.hypot(R[:, 0], R[:, 2]) < 3, MI["gold"], np.where(np.mod(np.hypot(R[:, 0], R[:, 2]), 6.6) < 3.3, MI["scarlet"], MI["bone"])), add=-.08 + (h1(np.floor(R[:, 0] / 2.4) * 3 + np.floor(R[:, 2] / 2.4) * 7) - .5) * .16)
    f.add(slab(fw.disc(r, 24), 5), "bone", "face", False, ringp, line=.5)
    for s in (-1, 0, 1): f.add(tube([(s * 3, 4, 10), (s * 14, 14 if s == 0 else 4, -24)], 1.4, 7, bend=False), "wood", f"leg{s}", False, line=.5)
    for x_, z_ in ((2, 1), (-5, 4), (4, -6)): f.add(tube([(x_, -2, z_), (x_ - 2, -14, z_ + 2)], .6, 6, bend=False), "wood", f"a{x_}", False, boost=.2, line=.4)


def brazier(sc, x, y, ph, grp, s=1.0, i=1.0, r=46):
    k = dict(grp=grp, ink=True); jx, jh = ((0, 1.0), (.8, 1.16), (-.7, .9), (.3, 1.1))[ph % 4]
    for a in (90, 210, 330): c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); sc.add(tube([(x + 7.4 * s * c, y + 7.4 * s * q, 0), (x + 2 * s * c, y + 2 * s * q, 12 * s), (x + 6.4 * s * c, y + 6.4 * s * q, 22 * s)], 1.1 * s, 7), "black", name=f"leg{a}", boost=.18, line=.5, **k)
    sc.add(lathe(x, y, 17 * s, [(2, 0), (7.4 * s, 2.6 * s), (9.4 * s, 8 * s), (8.4 * s, 8.1 * s), (7.6 * s, 6 * s), (.1, 5.6 * s)], 18), "black", name="bowl", boost=.16, cast=False, **k)
    sc.add(ball(x, y, 23.6 * s, 7.4 * s, 7.4 * s, 2.8 * s), "ember", name="coals", smooth=True, paint=embers, cast=False, **k); H = 17 * s * jh; z = 24 * s
    for n, (dx, q) in enumerate(((0, 1.0), (-4.2 * s, .62), (4.4 * s, .7))): sc.add(tube([(x + dx, y - n * .8, z - 1), (x + dx - .8 - jx, y - n * .8, z + H * q * .42), (x + dx + .6 + jx * 2.6, y - n * .8, z + H * q)], lambda t, q=q: 4.6 * s * q * (1 - t) ** .75 * (1 + .5 * math.sin(math.pi * min(t * 1.7, 1))) + .25, 10), "flame", name="flame", smooth=True, cast=False, paint=lambda R, N, P, dx=dx, q=q: dict(add=np.clip(.40 - np.hypot(R[:, 0] - x - dx, (R[:, 2] - z - H * q * .22) * .48) * .13 / s, -.5, .34)), **k)
    glow(sc, (x, y - 6, z + 14), i, r)


def cart(sc, x, y, grp="cart"):
    f = Fig(sc, (x, y, 0), grp=grp); pl = planks(5, "z", "x", 5, .9, "wood", 60)
    f.add(box(-27, 27, -11, 11, 13, 15), "wood", "bed", False, planks(5, "y", "x", 3, 1, "wood", 60), line=.6)
    for s in (-1, 1): f.add(box(-27, 27, s * 11 - .9, s * 11 + .9, 15, 25), "wood", f"side{s}", False, pl, line=.6, boost=.05 if s < 0 else -.04); f.add(box(s * 27 - .9, s * 27 + .9, -11, 11, 15, 24), "wood", f"end{s}", False, pl, line=.6)
    f.add(tube([(-27, -8, 14), (-50, -9, 5)], 1.4, 8, bend=False), "wood", "shaft1", False, line=.5); f.add(tube([(-27, 8, 14), (-50, 7, 5)], 1.4, 8, bend=False), "wood", "shaft2", False, line=.5)
    w = Fig(sc, (x + 4, y - 14, 12), grp=grp + "w"); w.add(ring((0, 0, 0), 11, 1.8, "y", 26), "wood", "rim", False, lambda R, N, P: dict(add=np.where(np.hypot(R[:, 0], R[:, 2]) > 11.6, -.18, .06)), line=.5); w.add(slab(fw.disc(2.8, 12), 3), "iron", "hub", False, line=.4)
    for i in range(8): a = math.radians(i * 45 + 10); w.add(tube([(2 * math.sin(a), 0, 2 * math.cos(a)), (10.4 * math.sin(a), 0, 10.4 * math.cos(a))], .9, 6, bend=False), "wood", f"sp{i}", False, line=.4, boost=.08)
    return f


def well(sc, x, y):
    k = dict(grp="well", ink=True); g, R = drum(x, y, 16, 0, 15, 36); sc.add(g, "stone", name="wall", paint=drum_lit(5, 9, 13, x, y, 16), rest=R, **k); sc.add(lathe(x, y, 15, [(18, 0), (18, 3), (12.6, 3.1), (12.6, -4)], 36), "stone", name="lip", boost=.10, line=.5, **k); sc.add(slab(fw.disc(12.4, 24), .4)[0:2] if False else box(x - 9, x + 9, y - 8, y + 8, 9, 10), "hole", name="dark", **k)
    for s in (-1, 1): sc.add(box(x + s * 17 - 1.6, x + s * 17 + 1.6, y - 1.6, y + 1.6, 0, 48), "wood", name=f"p{s}", paint=planks(20, "x", "z", 3, 1, "wood", 40, False), line=.6, **k)
    sc.add(tube([(x - 19, y, 38), (x + 19, y, 38)], 2.0, 9, bend=False), "wood", name="roll", line=.5, boost=.06, **k); sc.add(tube([(x, y - 2, 38), (x, y - 2, 25)], .7, 6, bend=False), "leather", name="rope", line=.4, boost=.2, **k); sc.add(loft([(18, 3.6, 3.6, x, y - 2, 2), (25, 4.6, 4.6, x, y - 2, 2)], 16), "wood", name="pail", line=.5, boost=.1, **k)
    V = [(x - 24, y - 15, 46), (x + 24, y - 15, 46), (x + 22, y, 61), (x - 22, y, 61), (x + 24, y + 15, 46), (x - 24, y + 15, 46)]; sc.add((V, [(0, 1, 2), (0, 2, 3), (3, 2, 4), (3, 4, 5)]), "wood", name="roof", paint=planks(5, "z", "x", 9, .9, "wood", 26, False), boost=.06, line=.6, **k)


def cage(sc, x, y):
    """an iron cage hung off a gallows post, somebody still in it"""
    k = dict(grp="gibbet", ink=True); sc.add(box(x + 14, x + 18.4, y - 2, y + 2.4, 0, 92), "wood", name="post", paint=planks(20, "x", "z", 7, 1, "wood", 60, False), **k); sc.add(box(x - 6, x + 22, y - 1.6, y + 2, 86, 90), "wood", name="arm", paint=planks(20, "z", "x", 4, .9, "wood", 60), boost=.05, line=.6, **k); sc.add(tube([(x + 3, y, 87), (x + 15, y, 72)], 1.5, 7, bend=False), "wood", name="strut", line=.5, **k)
    sc.add(box(x + 9, x + 23, y - 6, y + 7, 0, 4), "stone", name="base", boost=.05, line=.6, **k)
    c = dict(grp="cage", ink=True, boost=.18, line=.4, cast=False); chain(sc, (x, y, 86), (x, y, 73), 0, "cagech", r=1.6, w=.6)
    for z, r in ((36, 7.4), (47, 8.2), (60, 7.6)): sc.add(ring((x, y, z), r, .8, "z", 24), "iron", name=f"r{z}", **c)
    for i in range(8): a = math.radians(i * 45 + 22); q = lambda r, z: (x + r * math.cos(a), y + r * math.sin(a), z); sc.add(tube([q(3, 34), q(7.4, 36), q(8.2, 47), q(7.6, 60), q(3, 69), (x, y, 72)], .6, 6), "iron", name=f"b{i}", **c)
    skull(sc, x - 1, y, 50, .72, "bones"); sc.add(loft([(36, 3.6, 3, x, y, 2), (44, 3.0, 2.6, x, y, 2), (50, 4.4, 3, x, y, 2)], 14), "bone", "bones", "ribs", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2], 3) < 1.4, -.5, 0)), ink=True, line=.5, boost=-.05)


def home_wide(sc, ph):
    night_ = home_.night; home_.night = lambda s, moon: None; home_.home(sc, ph, locked=False); home_.night = night_; R0 = sc.R0
    # the same sky, carried up and out
    n0 = len(sc.parts); night(sc, moon=(-32, 47, 9)); p = sc.parts[n0]; V = p["V"]; V[V[:, 2] > 200, 2] += 90; p["R"] = V; fw.FL = 0
    br = bricks(9.4, 17, seed=8); WT = 226
    # the curtain wall carried on, a postern to the left and a barred window to the right, then a pair of far towers
    arch(sc, 0, 12, -E_ - 1, -99, 0, WT, -214, 15, 36, br, trim=6, step=1.5); arch(sc, 0, 14, 99, E_ + 1, 0, WT, 214, 13, 66, br, sill=48, trim=5.5, step=1.5)
    sc.add(box(-231, -197, 8, 9, 0, 53), "wood", "postern", "door", False, planks(6.2, "x", "z", 5, 1, "wood", 70, False), boost=-.05)
    for z in (9, 31): sc.add(box(-230, -198, 6.6, 8, z, z + 4), "black", "postern", f"b{z}", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 0] + 300, 7) < 1.4, .3, 0)), ink=True, boost=.14, line=.4)
    sc.add(ring((-205, 5.6, 24), 2.6, .8, "y", 14), "iron", "postern", "pull", ink=True, boost=.2, line=.4)
    sc.add(box(198, 230, 13, 14, 44, 84), "flame", "win", "glow", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 0] - 214) < 7, -.18, -.34)), cast=False)
    for x in (206, 214, 222): sc.add(box(x - .9, x + .9, 4, 6, 46, 84), "black", "win", f"v{x}", False, ink=True, line=.4)
    for z in (57, 69): sc.add(box(199, 229, 3.6, 5.6, z, z + 1.8), "black", "win", f"h{z}", False, ink=True, line=.4)
    for a, b in SIDES:
        for z0, z1, d in ((186, 189, 2.2), (189, 192.5, 3.4)): sc.add(box(a, b, -d, 0, z0, z1), "stone", "wall", f"course{z0}{a}", False, bricks(12, 24, seed=z0, rough=.6), boost=.05, line=.6)
        sc.add(box(a, b, -2, 7, WT - 3.4, WT), "stone", "merlons", f"cope{a}", False, bricks(12, 21, seed=77, rough=.6), ink=True, boost=.05, line=.6)
        sc.add(box(a, b, -6, 0, 0, 5), "stone", "wall", f"plinthw{a}", False, bricks(20, 22, seed=a, rough=.7), boost=.05, line=.6)
    for s in (-1, 1):
        for i in range(6, 20): sc.add(box(s * i * 20 - 6.6, s * i * 20 + 6.6, -1, 7, WT, WT + 13), "stone", "merlons", f"mw{s}{i}", False, bricks(6.6, 13, seed=40 + i * s, rough=.7), ink=True, line=.6)
        for x in (160, 262): sc.add(box(s * x - 1.3, s * x + 1.3, -.4, .4, 198, 214), "hole", "wall", f"loopw{s}{x}", False)
    tower(sc, -306, -4, 27, 0, 262, 61, "towLL", slit=(-296, 176), flag=("scarlet", 1)); tower(sc, 312, -4, 27, 0, 268, 83, "towRR", slit=(300, 206), flag=("navy", -1))
    for x, m in ((-162, "navy"), (-262, "navy"), (166, "scarlet"), (262, "scarlet")): hang(sc, x - 11, x + 11, -6, 142, 180, m, f"wban{x}", lambda f, x=x: decal(home_.STAR, x - 4.5, 170, dict(G=("gold", .06), g=(m, .1)), f), tail=8, folds=1.0, seed=x)
    fl = bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9)
    def yard(R, N, P): d = fl(R, N, P); d["add"] = d["add"] - .02; return d
    for a, b in ((-E_ - 4, -102), (102, E_ + 4)): floor(sc, a, b, -246, 0, 0, yard, name=f"floor{a}")
    for x, i in ((-186, 1), (-242, 2), (184, 3), (244, 0)): storch(sc, x, -1, 78 if x < 0 else 92, ph + i, 1.05, .72, 34)
    # --- the training yard, left
    dummy(sc, -176, -70, "dum1", -8); dummy(sc, -226, -88, "dum2", 12); target(sc, -272, -58, "tgt1"); target(sc, -348, -44, "tgt2", 11)
    for x, y, z, a in ((-150, -30, 0, 0), (-150, -29, 7.5, 6), (-131, -30, 0, -4)): bale(sc, x, y, z, a, f"bale{x}{z}")
    brazier(sc, -200, -150, ph, "brzL", 1.0, 1.0, 54); fw.barrel(sc, -326, -92, .86, "wbr1"); fw.barrel(sc, -302, -104, .80, "wbr2", 3); fw.crate(sc, -350, -100, 0, 12, 15, "wcr1", 8); fw.crate(sc, -346, -100, 15, 9, 11, "wcr2", -10, 9)
    sc.add(box(-292, -252, -196, -193, 0, 22), "wood", "wrack", "rail", False, planks(9, "z", "x", 3, .9, "wood", 44), ink=True)
    for i, x in enumerate((-286, -276, -266, -257)): sword(sc, (x, -198, 30), rot("y", 180 + (i - 1.5) * 4) @ rot("x", 8), f"wsw{i}", .84)
    for x, y in ((-140, -206), (-330, -190), (-232, -228), (-160, -110)): w = 2 + 2 * float(h1(x)); g = ball(0, 0, 0, w * 1.3, w, w * .8, 1, 6, 4); sc.add(move(g, x, y, w * .5, R=rot("z", x)), "cobble", f"wrub{x}", "rub", False, None, g[0], ink=True, boost=.05)
    # --- the stores and the well, right
    fw.logs(sc, 146, -14, (5, 4, 3), "wlogs", 4.8); well(sc, 206, -84); cage(sc, 262, -66)
    f = cart(sc, 196, -186); fw.barrel(sc, 184, -186, .62, "ctb1", 5); [p.update(V=p["V"] + [0, 0, 15]) for p in sc.parts if p["grp"] == "ctb1"]; bale(sc, 206, -186, 15, 4, "ctb2", 9, 8); bale(sc, 206, -186, 23, -6, "ctb3", 8, 7)
    brazier(sc, 150, -128, ph + 2, "brzR", .92, .95, 50); fw.crate(sc, 320, -56, 0, 13, 16, "wcr3", -6); fw.crate(sc, 348, -52, 0, 12, 14, "wcr4", 9, 6); fw.crate(sc, 330, -56, 16, 10, 12, "wcr5", 4, 8); fw.barrel(sc, 300, -108, .84, "wbr3", 7); fw.barrel(sc, 324, -120, .84, "wbr4", 2)
    item_in(sc, lambda s: goods.sack(s, 11), 352, -112, 0, "wsack", 1.0); item_in(sc, lambda s: goods.sack(s, 11), 340, -132, 0, "wsack2", .8)
    for x, y in ((128, -212), (262, -168), (300, -206), (354, -180)): w = 2 + 2 * float(h1(x)); g = ball(0, 0, 0, w * 1.3, w, w * .8, 1, 6, 4); sc.add(move(g, x, y, w * .5, R=rot("z", x)), "cobble", f"wrub{x}", "rub", False, None, g[0], ink=True, boost=.05)
    for x in (-200, 200): glow(sc, (x, -190, 60), .30, 90, True, False)


# ============================================================== Collection ===
def hall_wide(sc, ph):
    hall_.hall(sc, ph); sc.low = 392; br = bricks(8.4, 15, seed=5); mids = [126 + 48 * i for i in range(6)]
    for s, (a, b) in zip((-1, 1), SIDES):
        n = round((b - a) / 1.5) * 1.5; a, b = (b - n, b) if s < 0 else (a, a + n)
        wall_with(sc, 0, a, b, 0, 104.0, [(s * x, 18.5, 0, 47) for x in mids if x + 24 < E_], br, dep=11, trim=5, name=f"w{s}")
        sc.add(box(a, b, 11, 12, 0, 80), "stone", "wall", f"nback{s}", False, bricks(8.4, 13, seed=15, rough=.6), boost=-.17)
        sc.add(box(a, b, -7, 0, 88, 95), "wood", "beam", f"beam{s}", False, planks(20, "z", "x", 7, .9, "wood", 66), ink=True, boost=.03)
        floor(sc, *((a - 3, -99) if s < 0 else (99, b + 3)), -48, 12, 0, bricks(12, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.8), step=3, name=f"floor{s}")
        sc.add(box(*((a, -102) if s < 0 else (102, b)), -52, -46, -8, 1.2), "stone", "step", f"step{s}", False, bricks(30, 25, seed=12, rough=.7), ink=True, boost=.05, line=.6)
        sc.add(box(*((a, -102) if s < 0 else (102, b)), -46, -44, -320, -8), "stone", "low", f"low{s}", False, bricks(10.4, 19, seed=44, rough=.75), boost=-.06)
        for i, x in enumerate([103] + [150 + 48 * i for i in range(5)]):                      # piers, a torch on every other
            x *= s; w = 4 if i == 0 else 5; sc.add(box(x - w, x + w, -4, 0, 0, 58), "stone", "pier", f"p{x}", False, bricks(9.4, 11, seed=31 + x), ink=True, boost=.02, line=.7)
            if i: sc.add(box(x - 6.6, x + 6.6, -5.6, 0, 45, 49), "stone", "pier", f"c{x}", False, bricks(20, 20, seed=x + 3), ink=True, boost=.09, line=.6)
            if i % 2: storch(sc, x, -4, 63, ph + i, .92, .98, 38)
        for x in mids: sc.add(box(s * x - 2.4, s * x + 2.4, -8, 0, 87.4, 95.6), "black", "beam", f"st{s}{x}", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - 91.5) < 1.1, .3, 0)), ink=True, line=.6, boost=.12)
        for x in (112, 139, 163, 187, 211, 235, 259, 283, 307, 331): sword(sc, (s * x, -5, 88), rot("y", 180), f"sww{s}{x}", .62)
        glow(sc, (s * 190, -90, 40), .28, 90, True, False); glow(sc, (s * 310, -90, 40), .28, 90, True, False); glow(sc, (s * 170, -120, -90), .07, 150, False, False); glow(sc, (s * 310, -120, -90), .07, 150, False, False)
    # below the phone's last row: more of the same quiet wall
    sc.add(box(-E_ - 4, E_ + 4, -46, -44, -470, -320), "stone", "low", "lower", False, bricks(10.4, 19, seed=44, rough=.75), boost=-.06)
    # what the other niches hold
    fw.FL = 0
    def suit(x, g, body=items.cuirass, helm=True): fw.stand(sc, x, -4, g, lambda: (item_in(sc, body, x, -4, 14, g + "b", .92), fw.helm(sc, x, -5, 42, .84, g + "h", "iron") if helm else None))
    def rack(x, g):
        sc.add(box(x - 15, x + 15, 2, 4, 14, 18), "wood", g, "r1", False, planks(9, "z", "x", 3, .9, "wood", 44), ink=True, line=.5); sc.add(box(x - 15, x + 15, 2, 4, 34, 38), "wood", g, "r2", False, planks(9, "z", "x", 6, .9, "wood", 44), ink=True, line=.5)
        for i, q in enumerate((-10, -3.4, 3.4, 10)): sword(sc, (x + q, 0, 5), np.eye(3), f"{g}s{i}", (1.0, 1.12, 1.06, .96)[i])
    def spears(x, g):
        for i, q in enumerate((-9, -3, 3, 9)):
            t = 54 - abs(q); sc.add(tube([(x + q, -2, 0), (x + q * .8, 6, t)], 1.0, 7, bend=False), "wood", f"{g}{i}", "haft", ink=True, line=.5); f = Fig(sc, (x + q * .8, 6, t), grp=f"{g}{i}"); f.add(slab([(-2, 0), (0, 9), (2, 0), (0, -2)], 1.2), "steel", "tip", False, lambda R, N, P: dict(add=np.where(R[:, 0] < 0, .16, -.05)), line=.4)
        sc.add(box(x - 14, x + 14, -4, -2, 13, 16), "wood", g, "bar", False, ink=True, line=.5)
    def trophy(x, g):
        for a in (40, -40): sword(sc, (x - (13 if a > 0 else -13), 6, 16), rot("y", a), f"{g}{a}", .82)
        item_in(sc, lambda s: goods.shield(s), x, 3, 18, g + "s", .82)
    def store(x, g): item_in(sc, lambda s: goods.chest(s), x - 2, -8, 0, g + "c", .84); fw.helm(sc, x + 1, -4, 17, .8, g + "h"); scandle(sc, x + 13, -12, 0, 8, g + "k")
    suit(-126, "sA"); rack(-174, "rA"); trophy(-222, "tA"); suit(-270, "sB", items.cloak, False); spears(-318, "pA"); store(-366, "cA")
    trophy(126, "tB"); suit(174, "sC"); spears(222, "pB"); store(270, "cB"); rack(318, "rB"); suit(366, "sD")


# ============================================================== Compendium ===
def drawers(seed):
    """a cabinet of little drawers, painted: a card and a brass pull on each"""
    def fn(R, N, P):
        x, z = R[:, 0] + 600, R[:, 2] + 200; w, h_ = 15.4, 12.6; i, j = np.floor(x / w), np.floor(z / h_); u, v = x - i * w, z - j * h_; t = h1(i * 3.3 + j * 7.9 + seed); seam = (u < 1.1) | (v < 1.2); hi = ((v > h_ - 1.3) | (u < 2.2)) & ~seam; lo = (v < 2.4) & ~seam
        card = (np.abs(u - 8.2) < 3.0) & (np.abs(v - 8.6) < 1.5); pull = (np.abs(u - 8.2) < 1.2) & (np.abs(v - 4.4) < 1.0); gap = t > .90
        return dict(mat=np.where(seam, MI["seam"], np.where(gap, MI["hole"], np.where(card, MI["paper"], np.where(pull, MI["gold"], MI["wood"])))), add=np.where(seam | gap, 0, np.where(card, -.10, (t - .5) * .14 + np.where(hi, .12, 0) - np.where(lo, .10, 0))))
    return fn


def desk_wide(sc, ph):
    n0 = archivist.night; desk(sc, ph, 0); WY = 58; face = WY - 20; y0 = Y0; y = WY - 5
    keep = [p for p in sc.parts if p["grp"] == "sky"]; V = keep[0]["V"]; V[:, 0] = np.sign(V[:, 0]) * 430; keep[0]["R"] = V       # the sky reaches the other windows
    base = bricks(9.6, 18, seed=5)
    def brick(R, N, P): d = base(R, N, P); d["add"] = d.get("add", 0) - .10 - np.clip((P[:, 2] - 52) / 60, 0, .16); return d
    for s in (-1, 1):
        a, b = (-E_, -99) if s < 0 else (99, E_); n = round((b - a) / 1.5) * 1.5; a, b = (b - n, b) if s < 0 else (a, a + n)
        wall_with(sc, WY, a, b, -36, 105, [(s * 253, 25.5, 8, 53)], brick, dep=14, trim=6, step=1.5, name=f"w{s}")
        for q in (-13, 0, 13): sc.add(box(s * 253 + q - 1.2, s * 253 + q + 1.2, WY + 5, WY + 7, 8, 80), "lead", f"bar{s}", f"v{q}", False, ink=True, boost=.05, line=.4)
        for z in (24, 44, 62): sc.add(box(s * 253 - 26, s * 253 + 26, WY + 4.6, WY + 6.6, z, z + 1.8), "lead", f"bar{s}", f"h{z}", False, ink=True, boost=.05, line=.4)
        glow(sc, (s * 253, 34, 76), .55, 40, False, False); glow(sc, (s * 253, 0, 30), .22, 60, False, False)
        for c0, c1 in ((104, 212), (294, E_)):                                               # cases of books, a window between them
            sc.add(box(*sorted((s * c0, s * c1)), WY - 2, WY, -36, 96), "wood2", f"csw{s}{c0}", "back", False, planks(9, "x", "z", 7, 1, "wood2", 60, False), boost=-.16)
            for x in ((107, 160, 212) if c0 == 104 else (294, 348)):
                x *= s; sc.add(box(x - 3.4, x + 3.4, face - 2, WY, -36, 100), "wood", f"csw{s}{c0}", f"post{x}", False, planks(20, "x", "z", 3, 1, "wood", 60, False), ink=True, boost=-.03); sc.add(tube([(x, face - 2.6, -36), (x, face - 2.6, 100)], 1.5, 8, bend=False), "wood", f"csw{s}{c0}", f"bead{x}", ink=True, line=.5)
                for z in (6, 33, 60, 87): sc.add(ball(x, face - 3.6, z - 1.5, 2.2, 1.4, 2.2, U=10, Vn=8), "iron", f"csw{s}{c0}", f"stud{x}{z}", ink=True, line=.4)
            for z in (6, 33, 60, 87): sc.add(box(*sorted((s * c0, s * c1)), face, WY, z - 3, z), "wood", f"csw{s}{c0}", f"sh{z}", False, planks(20, "z", "x", int(z) + 2, .9, "wood", 60), ink=True, boost=.02, line=.6)
    sets = ([("b", 5), ("skull", .95), ("b", 2, 13)], [("scroll", 5), ("b", 5, 12)], [("b", 7, 13)], [("jar", "hex", 13, 3.6), ("b", 4), ("jar", "glassg", 11, 3.2)], [("flat", 4, 18, .8), ("b", 4, 12)], [("b", 3), ("flat", 3, 16), ("jar", "coin", 10, 3.0)], [("skull", .95), ("scroll", 5), ("jar", "glassb", 12, 3.4)])
    q = 0
    for x0, x1 in ((-208, -164), (-156, -111), (-380, -352), (-344, -298), (112, 156), (164, 208), (299, 344), (353, 380)):
        for z in (6, 33, 60): shelf_row(sc, x0, x1, y, z, sets[(q * 3 + int(x0) % 5) % 7] if x1 - x0 > 30 else [("b", 4)], f"W{x0}{z}"); q += 1
        shelf_row(sc, x0, x1, y, -21, [("b", max(3, int((x1 - x0) / 5.6)))], f"W{x0}b")
    for x0, x1, z in ((-206, -164, 58), (-154, -112, 31), (114, 154, 58), (168, 206, 31), (300, 342, 58), (-342, -300, 58)): chain(sc, (x0, WY - 21.4, z), (x1, WY - 21.4, z), 5.5, f"swagw{x0}", r=1.5, w=.5, boost=.16, mat="black")
    # his desk runs on as cabinets of the same height: drawers, and niches for what will not go in one
    foot = -55.5
    for s in (-1, 1):
        a, b = (-E_, -99) if s < 0 else (99, E_); sc.add(box(a, b, y0 - 3, 16, -4, 0), "wood", "desk", f"deskw{s}", False, planks(11, "y", "x", 4, 1, "wood", 74), ink=True, boost=.03, line=.5)
        n = round((b - a) / 1.5) * 1.5; a2, b2 = (b - n, b) if s < 0 else (a, a + n); nich = (171.5, 269.5, 367.5)
        wall_with(sc, y0, a2, b2, -84, -3, [(s * x, 18.6, foot, -23.5) for x in nich[:2]], planks(9, "x", "z", 11, .9, "wood2", 60, False), dep=14, trim=3.2, step=1.5, mat="wood2", tmat="wood", grp="front", name=f"fw{s}")
        sc.add(box(a, b, y0 + 13, y0 + 14, -84, 0), "wood2", "front", f"nbackw{s}", False, planks(8, "x", "z", 13, 1, "wood2", 60, False), boost=-.12)
        sc.add(box(a, b, y0 - 7, y0 + 14, foot - 3.4, foot), "wood", "ledge", f"ledgew{s}", False, planks(20, "z", "x", 9, .9, "wood", 66), ink=True, boost=.05, line=.5); sc.add(box(a, b, y0 - 5, y0, -84, foot - 3.4), "wood2", "board", f"boardw{s}", False, planks(30, "z", "x", 5, .9, "wood2", 98), ink=True, boost=-.10, line=.5)
        for i in range(3, 8):
            x = s * 49 * i; sc.add(tube([(x, y0 - 2.4, foot), (x, y0 - 2.4, -5)], 2.3, 10, bend=False), "wood", "front", f"postw{x}", True, lambda R, N, P: dict(add=np.where(np.mod(R[:, 2] + 100, 8) < 1.2, -.22, 0)), ink=True, boost=.04, line=.6)
            sc.add(box(x - 3.2, x + 3.2, y0 - 6.2, y0, foot - 3.6, foot + .4), "black", "board", f"strapw{x}", False, lambda R, N, P: dict(add=np.where((np.abs(np.mod(R[:, 2] + 84, 9) - 4) < .8) & (np.abs(R[:, 0] - np.round(R[:, 0] / 49) * 49) < .8), .34, 0)), ink=True, boost=.10, line=.4)
        for x in (122.5, 220.5, 318.5): sc.add(box(s * x - 20, s * x + 20, y0 - 1.6, y0, foot, -5), "wood", "front", f"draw{s}{x}", False, drawers(x * s), ink=True, line=.5, boost=.03)
        for x in nich[:2]: scandle(sc, s * x + 12, y0 - 5, foot, 7, f"nc{s}{x}", .42, 26)
        for x in (147, 245, 343): glow(sc, (s * x, y0 - 24, foot + 24), .36, 40, True, False)
        glow(sc, (s * 200, -90, -40), .22, 100, True, False); glow(sc, (s * 330, -90, -40), .22, 100, True, False)
    def rolls(x, g):
        for i, (dx, dz) in enumerate(((-9, 3), (-3, 3), (3, 3), (-6, 8.2), (0, 8.2), (-3, 13.4))): sc.add(tube([(x + dx, y0 - 3, foot + dz), (x + dx, y0 + 12, foot + dz)], 2.8, 12, bend=False), "paper", g, f"s{i}", True, lambda R, N, P, cx=x + dx, cz=foot + dz: dict(add=np.where((np.hypot(P[:, 0] - cx, P[:, 2] - cz) < 1.1) & (N[:, 1] < -.6), -.42, -.08)), ink=True, line=.5)
    rolls(-171.5, "rlA"); rolls(269.5, "rlB"); skull(sc, -272, y0 + 2, foot, 1.25, "nsk"); shelf_row(sc, 156, 186, y0 + 13, foot, [("b", 4, 12)], "nbk")
    # on top of them
    f = Fig(sc, (-124, -8, 0), grp="orb"); f.add(lathe(0, 0, 0, [(6, 0), (6, 1.4), (1.6, 2.6), (1.4, 6)], 18), "gold", "foot", line=.5); f.add(ball(0, 0, 15, 8.4, 8.4, 8.4), "velvet2", "globe", True, lambda R, N, P: dict(mat=np.where(h1(np.floor(np.arctan2(R[:, 0], -R[:, 1]) * 3.4) * 3.1 + np.floor(R[:, 2] / 4.2) * 7.7) > .56, MI["brass"], MI["navy"]), add=-.02)); f.add(ring((0, 0, 15), 9.8, .7, "y", 30), "gold", "band", line=.4)
    for x0, it in ((-196, [("flat", 4, 20, .9)]), (-262, [("scroll", 5)]), (-330, [("flat", 5, 18)]), (120, [("flat", 3, 20)]), (236, [("flat", 4, 18, .85)]), (300, [("scroll", 5)])): shelf_row(sc, x0, x0 + 30, -2, 0, it, f"top{x0}")
    for x, h_ in ((-152, 15), (-146, 9), (-224, 12), (-298, 16), (-291, 10), (150, 16), (156, 10), (212, 13), (276, 15), (283, 8), (340, 12)): scandle(sc, x, -14, 0, h_, f"tc{x}", .36, 28)
    bottle(sc, 184, -12, 0, "hex", 10, 4.0, "ink2"); bottle(sc, -238, -14, 0, "glassb", 11, 3.6, "ink3"); skull(sc, 326, -8, 0, 1.0, "tsk")


OPENB = [b[0] for b in BOOKS[:9]]
def vault_n(sc, ph, per):
    """the nine dungeon tomes in rows of `per`, and empty arches out to the edges; under the last row, a floor"""
    sc.R0 = 372; sc.amb, sc.key_i = .11, .10; rooms.PH = ph; Z = lambda row: (sc.R0 - row) / sc.ce; n = -(-9 // per); feet = [66 + 82 * i for i in range(n)]; end = feet[-1] + 32
    XE = E_ + 10; base = bricks(8.8, 16, seed=5); q3 = per == 3
    rows = [list(range(i * per, min(9, (i + 1) * per))) for i in range(n)]; at = []
    for i, row in enumerate(rows):
        xs = [(j - (len(row) - 1) / 2) * 65 for j in range(len(row))]; k = 1; more = []
        while xs[-1] + 65 * k < XE - 26: more += [xs[-1] + 65 * k, xs[0] - 65 * k]; k += 1
        at.append((xs, more))
    top = Z(-14)
    for i, (xs, more) in enumerate(at):                                                      # one strip of wall to a row of arches
        z1 = top if i == 0 else Z(feet[i] - 82 + 6); z0 = Z(feet[i] + 6) if i < n - 1 else Z(end + 2); a = -390.0
        wall_with(sc, 0, a, -a, z0, z0 + round((z1 - z0) / 1.5 + .49) * 1.5 if i == 0 else z1, [(x, 24.5, Z(feet[i]), Z(feet[i] - 38)) for x in xs + more], base, dep=15, trim=4.4, name=f"w{i}", step=1.5)
        sc.add(box(-XE, XE, -7, 15, Z(feet[i]) - 4.6, Z(feet[i])), "stone", f"sill{feet[i]}", "sill", False, bricks(30, 33, seed=feet[i], rough=.6), ink=True, boost=.06, line=.6)
    sc.add(box(-XE, XE, 15, 16, Z(end + 12), Z(-20)), "stone", "wall", "nback", False, bricks(8.4, 13, seed=15, rough=.6), boost=-.14)
    lamp = (lambda *p: glow(sc, *p)) if q3 else None
    for i, (xs, more) in enumerate(at):
        f = feet[i]
        for j, x in zip(rows[i], xs): cover(sc, BOOKS[j][0], x, Z(f), 37, 55, j)
        gaps = sorted(set(round(x + d, 1) for x in xs + more for d in (-32.5, 32.5) if abs(x + d) < XE - 6))
        for g_i, x in enumerate(gaps):
            mid = abs(x) < 97; edge = q3 and abs(abs(x) - 97.5) < 1
            if edge: continue
            k = (0 if x < 0 else 1) if q3 and mid else g_i; out = q3 and not mid
            if i % 2 == 0:
                if out: storch(sc, x, 0, Z(f - 44), ph + k, .78, .66, 38, tag=str(f))
                else: torch(sc, x, 0, Z(f - 44), ph + k, .78, .95 if q3 else .60, 44 if q3 else 38, tag=str(f))
            else:
                candle(sc, x - 2, -2, Z(f), 9, f"c{x}"); candle(sc, x + 3, -4, Z(f), 5, f"c{x}"); (glow if out else lambda s, *a: s.lamp(*a))(sc, (x, -20, Z(f - 22)), (.42 if out else .60) if q3 else .44, 40, True, False)
        for m, x in enumerate(more):                                                          # nothing chained in these: what is left in them
            z = Z(f); t = (m + i * 3) % 6; g = f"e{i}{m}"
            if t == 0: skull(sc, x - 6, 0, z, 1.15, g); skull(sc, x + 7, 2, z, .95, g + "b"); skull(sc, x + 1, 5, z + 9, .95, g + "c")
            elif t == 1: shelf_row(sc, x - 15, x + 15, 10, z, [("flat", 5, 26)], g)
            elif t == 2: bottle(sc, x, 2, z, "iron", 30, 8.6, g)
            elif t == 3: shelf_row(sc, x - 16, x + 18, 12, z, [("scroll", 9)], g)
            elif t == 4: shelf_row(sc, x - 16, x + 18, 11, z, [("b", 5, 13)], g)
            else: fw.crate(sc, x, 6, z, 13, 14, g, 4); skull(sc, x + 2, 4, z + 14, .9, g + "s")
    # the floor of the vault
    zf = Z(end); sc.add(box(-XE, XE, -5, 0, zf, zf + 5), "stone", "plinth", "plinth", False, bricks(20, 22, seed=9, rough=.7), ink=True, boost=.05, line=.6)
    floor(sc, -XE, XE, -((ROWS[f"vault{per}"][1] - end) / .4226 + 12), 0, zf, bricks(15, 23, up="y", seed=6, mat="cobble", ce=1.0, rough=.9))
    for x in (-300, -100, 100, 300): (glow if q3 else lambda s, *a: s.lamp(*a))(sc, (x, -70, zf + 46), .34, 80, True, False)
    fw.FL = zf
    for k, (x, y, h_) in enumerate(((-250, -30, 6), (150, -34, 5), (-120, -44, 4), (292, -40, 6))): shelf_row(sc, x, x + 30, y, zf, [("flat", h_, 24)], f"fp{k}")
    if q3: sc.low = 262


PIC = dict(home=home_wide, hall=hall_wide, desk=desk_wide, vault3=lambda s, p: vault_n(s, p, 3), vault5=lambda s, p: vault_n(s, p, 5), vault9=lambda s, p: vault_n(s, p, 9))
if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; n = A[0]; k, of = map(int, A[1].split("/")); ph = next((int(q[1:]) for q in A if q[0] == "~"), 0); y0, y1 = ROWS[n]; t0 = time.time(); archivist.PH[0] = ph
    if "open" in A: library.OPEN = tuple(b[0] for b in BOOKS)                                # every tome unlocked, or every dungeon chained
    if "shut" in A: library.OPEN = tuple(b[0] for b in BOOKS[9:])
    sc = Wide(25); PIC[n](sc, ph); a, b = y0 + (y1 - y0) * k // of, y0 + (y1 - y0) * (k + 1) // of; M = 2
    if "at" in A:                                                                           # a quick look at some columns:  at x0 x1
        i = A.index("at"); WX0, WX1 = int(A[i + 1]), int(A[i + 2])
    img = sc.render(WX0 - M, a - M, WX1 + M, b + M)[M:-M, M:-M]
    for art, x, y, pal in sc.stamps: stamp(img, art, x - WX0, y - a, pal)
    png(os.path.join(OUT, f"_w_{n}_{k:02d}.png"), img)
    if "mask" in A:
        OW = sc.idx[0][M:-M, M:-M]; g = np.array([p["grp"] for p in sc.parts] + [""]); G_ = g[OW]; ink = sc.ink_px[M:-M, M:-M]; m = np.zeros(G_.shape + (4,), np.uint8); m[..., 3] = 255
        m[..., 0] = np.where((G_ == "deep") & ~ink, 255, 0); m[..., 1] = np.where((G_ == "ground") & ~ink, 255, 0); png(os.path.join(OUT, f"_w_{n}_mask_{k:02d}.png"), m)
    if k == 0:
        json.dump(WHERE, open(os.path.join(OUT, f"w_{n}.json"), "w")); print("note", n, round(time.time() - t0, 1), "s a band")
