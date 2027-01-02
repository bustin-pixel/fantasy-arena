"""The dungeon map: the nine lands from high up, by night, and each of them close up. In the game (export_atlas.cjs packs them).
RUN  bash keep.sh lands world        195 wide, the phone's page under its header; rows -182..470, the approved picture is rows 0..396
     bash keep.sh lands world_w      540 wide, the same map with more country either side
     bash keep.sh lands rift_<n>     134 x 120, the mountain of the Burning Rift on that map: 0 whole, 1 to 3 as it tears, 4..10 the demon castle (castle.py) coming up in it, 11..16 it stands there, its fire in six pictures
     bash keep.sh lands floor_<id>   540 x 564, one land close up with its own trail; columns 173..368 are a phone's"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
import castle as dc
ELEV = 50.0
# src/data/atlasLayout.ts: where the nodes are, 0..1
PTS = dict(depths=(.5, .94), bonefields=(.24, .83), wilds=(.68, .72), overgrowth=(.3, .61), sealed_vault=(.62, .5), deep_forge=(.28, .39), eclipse_spire=(.52, .28), fallen_cathedral=(.24, .12), rogues_den=(.78, .12))
NINE = list(PTS); PTS["rift"] = (.24, -34 / 396); IDS = list(PTS)                  # the Burning Rift: above the nine, by a road of its own round the Cathedral's left side
BENDS = [(15, 33), (8, 6), (14, -20)]
def mild(h): c = np.array(rgb(h), float); g = c.mean(); return "%02x%02x%02x" % tuple(int(v) for v in np.clip((c * .84 + g * .16) * np.array([.80, .90, 1.10]), 0, 255))
GR = dict(depths="544e4b", bonefields="7c765e", wilds="3e5530", overgrowth="2f6129", sealed_vault="4b465e", deep_forge="64402f", eclipse_spire="3b385a", fallen_cathedral="65635e", rogues_den="5f4431", rift="3c3336")
mats({**{"g_" + k: (ladder(v), ladder(mild(v), 0)) for k, v in GR.items()}, "track": (ladder("8a7452"), ladder(mild("7d6f58"), 0)), "peak": (ladder("5b5660"), ladder("4b5266", 0)), "basalt": (ladder("553430"), ladder("3b3a4a", 0)), "soot": (ladder("6e3426"), ladder("3a3746", 0)), "obsid": (ladder("41262a"), ladder("282530", 0)), "hornb": (ladder("8a6a4c"), ladder("6b6470", 0)), "snow": (ladder("b9bcc4"), ladder("a3b0c6", 0)),
      "needle": (ladder("2f4a2c"), ladder("26402f", 0)), "leaf": (ladder("3c6a2a"), ladder("2d5a30", 0)), "bark": (ladder("4c3627"), ladder("3b3334", 0)), "dusk": (ladder("6b4a94"), ladder("5a4a94", 0)), "sunny": (ladder("b98a3c"), ladder("a08450", 0)), "tentr": (ladder("7c2c24"), ladder("6c3238", 0)), "tentb": (ladder("6b5238"), ladder("5a5048", 0)),
      "tarn": ("060b14 0b1626 132640 1e3b5c 356083 6f9dba", None), "toxic": ("123c14 1f6a1e 3aa02c 78d63c c0f56a f0ffc0", None), "teal": ("0c2f30 12524f 1d827b 3fbcab 8fe8d2 dcfff2", None), "rune": ("12264c 1d4585 2f74c4 5fb0ee a9deff eafaff", None),
      "glassy": ("3a1430 7a2348 c23f52 e8a03c 6fc4c0 fff0c0", None), "blaze": ("4e1109 8c200b c8440f ee7a1c ffb23e ffdc86", None)}, ("tarn", "toxic", "teal", "rune", "glassy", "blaze"))


def road(P, n=56):
    """the game's own bend through the points (centripetal Catmull-Rom), sampled"""
    P = [np.array(p, float) for p in P]; out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; d1, d2, d3 = (math.sqrt(np.linalg.norm(b - a)) for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        c1 = p1 if d1 < 1e-4 else (p2 * d1 * d1 - p0 * d2 * d2 + p1 * (2 * d1 * d1 + 3 * d1 * d2 + d2 * d2)) / (3 * d1 * (d1 + d2)); c2 = p2 if d3 < 1e-4 else (p1 * d3 * d3 - p3 * d2 * d2 + p2 * (2 * d3 * d3 + 3 * d3 * d2 + d2 * d2)) / (3 * d3 * (d3 + d2))
        for k in range(n + 1): t = k / n; out.append((1 - t) ** 3 * p1 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p2)
    return np.array(out)


class Land:
    open = 1.0; big = 1.0; lair = (0, 0)                                              # the rift: how far it is torn, how much bigger than on the map, where it is close up
    """ground coordinates are the picture's: column c (0 = the phone page's left edge), row r"""
    def __init__(s, sc, H, nodes, roads, waters=(), one=None, c0=0, c1=195, amp=9.0, up=0, down=0, wet="tarn", top=None):
        s.sc, s.H, s.nodes, s.one, s.c0, s.c1, s.amp = sc, H, nodes, one, c0, c1, amp; s.roads = np.vstack(roads); s.waters = waters; s.up, s.down, s.wet = up, down, wet            # up, down: more rows above and below, in fours
        sc.R0 = H; s.N = np.array([p for _, p in nodes], float); s.keep = []; s.top = top        # top: north of this row it is all the last land
    def rd(s, c, r): c, r = np.atleast_1d(c).astype(float), np.atleast_1d(r).astype(float); return np.min(np.hypot(c[:, None] - s.roads[None, :, 0], (r[:, None] - s.roads[None, :, 1])), axis=1)
    def wd(s, c, r):
        """how far inside water: > 0 is wet"""
        c, r = np.atleast_1d(c).astype(float), np.atleast_1d(r).astype(float); v = np.full(len(c), -99.0); wob = (vnoise(c / 9, r / 9, 4) - .5) * 5
        for kind, L, w in s.waters:
            if kind == "run": A = road(L, 8); v = np.maximum(v, w + wob - np.min(np.hypot(c[:, None] - A[None, :, 0], (r[:, None] - A[None, :, 1]) * 1.2), axis=1))
            else: v = np.maximum(v, (1 - np.hypot((c - L[0]) / w[0], (r - L[1]) / w[1])) * min(w) + wob)
        return v
    def biome(s, c, r):
        c, r = np.atleast_1d(c).astype(float), np.atleast_1d(r).astype(float)
        if s.one is not None: return np.full(len(c), s.one)
        a = c + (vnoise(c / 19, r / 19, 3) - .5) * 26 + (vnoise(c / 6, r / 6, 5) - .5) * 9; b = r + (vnoise(c / 19, r / 19, 13) - .5) * 26 + (vnoise(c / 6, r / 6, 15) - .5) * 9
        far = lambda N: np.argmin(np.hypot(a[:, None] - N[None, :, 0], (b[:, None] - N[None, :, 1] + 12) * 1.25), axis=1)
        return far(s.N) if s.top is None else np.where(r + (b - r) * .55 < s.top, len(s.N) - 1, far(s.N[:-1]))
    def z(s, c, r):
        c, r = np.atleast_1d(c).astype(float), np.atleast_1d(r).astype(float); f = np.clip((s.rd(c, r) - 4) / 16, 0, 1); n = np.min(np.hypot(c[:, None] - s.N[None, :, 0], r[:, None] - s.N[None, :, 1] + 14), axis=1); f = np.minimum(f, np.clip((n - 20) / 16, 0, 1))
        h = (vnoise(c / 27, r / 22, 7) * .7 + vnoise(c / 11, r / 9, 17) * .3) * s.amp * 1.6 * f; return np.where(s.wd(c, r) > -3, h * np.clip(-s.wd(c, r) / 3, 0, 1) - np.clip(s.wd(c, r) + 1, 0, 2), h)
    def at(s, c, r): return np.array([c - 97.5, (s.H - r) / s.sc.se, float(s.z(c, r)[0])])
    def ground(s):
        st = 4.0; cs, rs = np.arange(s.c0 - 8, s.c1 + 12, st), np.arange(-40 - s.up, s.H + 28 + s.down, st); C, R_ = np.meshgrid(cs, rs, indexing="ij"); z = s.z(C.ravel(), R_.ravel()); x, y = C.ravel() - 97.5, (s.H - R_.ravel()) / s.sc.se; n = len(rs)
        V = np.column_stack([x, y, z]); F = [q for i in range(len(cs) - 1) for j in range(n - 1) for a, b in ((i * n + j, (i + 1) * n + j),) for q in ((a, b + 1, b), (a, a + 1, b + 1))]
        mi = np.array([MI["g_" + k] for k, _ in s.nodes]) if s.one is None else np.array([MI["g_" + k] for k in IDS])
        def fn(R, N, P):
            c, r = R[:, 0] + 97.5, s.H - R[:, 1] * s.sc.se; pc, pr = np.floor(P[:, 0] + 97.5), np.floor(s.sc.R0 - (P[:, 1] * s.sc.se + P[:, 2] * s.sc.ce)); b = s.biome(c, r); m = mi[b]; k = np.array([IDS.index(q) for q, _ in s.nodes])[b] if s.one is None else b
            big = vnoise(c / 17, r / 11, 9) * .65 + vnoise(c / 6, r / 4, 19) * .35; a = np.where(big > .60, .10, np.where(big < .38, -.12, 0.0))
            q = h1(np.floor(pc / 2) * 3.1 + np.floor(pr / 2) * 7.7); a += np.where(q > .965, .15, np.where(q < .045, -.13, 0))
            # tufts of grass, three pixels each
            i, j = np.floor((pc + np.floor(pr / 7) * 4) / 9), np.floor(pr / 7); lx, ly = pc + j * 4 - i * 9 - np.floor(h1(i * 3.3 + j * 5.9) * 6) - 1, pr - j * 7 - np.floor(h1(i * 7.1 + j * 2.3) * 4) - 1; green = np.isin(k, (2, 3)) | (np.isin(k, (1, 7, 8)) & (h1(i * 1.7 + j * 9.1) > .62))
            a += np.where(green & (((ly == 0) & (lx == 0)) | ((ly == -1) & (np.abs(lx) == 1))), .20, np.where(green & (ly == 1) & (np.abs(lx) <= 1), -.13, 0))
            # cracks in dry ground; the forge's glow
            w = np.abs(vnoise(c / 13, r / 10, 31) * .7 + vnoise(c / 5, r / 4, 33) * .3 - .5); dry = np.isin(k, (0, 4, 5, 6, 9)); a += np.where(dry & (w < .016), -.24, 0); fk = IDS.index("deep_forge"); hot = np.zeros(len(c), bool)
            if s.one is None or s.one == fk:
                nf = dict(s.nodes).get("deep_forge", (97, 40)); near = np.hypot(c - nf[0], (r - nf[1] + 16) * 1.2); hot = (k == fk) & (w < .030 * np.clip(1 - near / 58, 0, 1) + .002) & (near < 56); m = np.where(hot, MI["lava"], m); a = np.where(hot, np.where(near < 30, .1, -.12), a)
            rk = IDS.index("rift")
            if s.one is None or s.one == rk:                                                # the fire under the rift's own ground
                nf = dict(s.nodes).get("rift", (-999, -999)) if s.one is None else s.lair; near = np.hypot(c - nf[0], (r - nf[1] + 14) * 1.25) / s.big; g_ = (k == rk) & (near < 60) & (w < (.034 * np.clip(1 - near / 60, 0, 1) + .002) * (.35 + .65 * min(1, s.open))); hot |= g_; m = np.where(g_, MI["lava"], m); a = np.where(g_, np.where(near < 34, .1, -.12), a)
            # broken flags round the cathedral and the vault
            fl = bricks(6.2, 9, up="y", seed=6, ce=1.0, rough=1.2)(R, N, P); on = np.isin(k, (4, 7)) & (vnoise(c / 9, r / 7, 41) > .56); a = np.where(on, fl["add"] - np.where(fl["mat"] == MI["mortar"], .22, 0), a)
            # the road, and planks where it crosses water
            d = s.rd(c, r) + (vnoise(c / 3, r / 3, 51) - .5) * 1.6; wet = s.wd(c, r); m = np.where(d < 2.7, MI["track"], m); a = np.where(d < 2.7, .07 + np.where(h1(pc * 3.7 + pr * 1.9) > .88, .12, np.where(h1(pc * 1.3 + pr * 5.1) < .10, -.13, .0)), np.where(d < 3.9, a - .19, a))
            fj = (vnoise(c / 5, r / 1.6, 61) * .6 + vnoise(c / 2.5, r, 63) * .4); m = np.where(wet > 0, MI[s.wet], m); a = np.where(wet > 0, tone(np.where(wet < 1.4, 3.4, np.where(fj > .68, 3.2, np.where(fj < .36, 1.0, 2.0))) - (s.wet == "toxic") * .8), np.where((wet > -2.2) & (d > 2.7), a - .18, a)); br = (wet > -1) & (d < 3.2); m = np.where(br, MI["wood"], m); a = np.where(br, np.where(np.mod(pc, 3) == 0, -.2, .06), a)
            return dict(mat=m, add=np.where((wet > 0) & ~br | hot, a, a - .06))
        s.sc.add((V, F), "g_depths", "ground", "land", True, fn, rest=np.column_stack([x, y, z]), cast=False)


# ---- what grows and lies about; p = where it stands, s = its size
def pine(sc, p, s, sd, mat="needle"):
    k = dict(grp=f"pine{sd}", ink=True); sc.add(tube([p, p + [0, 0, 5 * s]], 1.1 * s, 6, bend=False), "bark", name="stem", **k); lean = (float(h1(sd * 1.3)) - .5) * 2
    for i, (r, z0, z1) in enumerate(((5.6, 3, 13), (4.5, 9, 18), (3.2, 14.5, 24))): sc.add(loft([(p[2] + z0 * s, r * s, r * s, p[0], p[1], 2), (p[2] + z1 * s, .2, .2, p[0] + lean * s * (i + 1) * .3, p[1], 2)], 9), mat, name=f"c{i}", paint=lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 1.5) * 3.1 + np.floor(R[:, 2] / 2) * 5.7) > .8, .12, 0)), line=.4, boost=.02 + i * .05, **k)
def bush(sc, p, s, sd, mat="leaf"):
    k = dict(grp=f"bush{sd}", ink=True); sc.add(tube([p, p + [0, 0, 6 * s]], 1.4 * s, 6, bend=False), "bark", name="stem", **k)
    for i, (x, z, r) in enumerate(((-3.2, 8, 4.4), (3.4, 8.6, 4.0), (0, 11.6, 4.8))): sc.add(ball(p[0] + x * s, p[1] - i * .5, p[2] + z * s, r * s, r * s, r * .86 * s, 1, 10, 7), mat, name=f"b{i}", smooth=True, paint=lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 1.7) * 3.1 + np.floor(R[:, 2] / 1.9) * 5.7) > .76, .13, np.where(h1(np.floor(R[:, 0] / 1.7) * 1.1 + np.floor(R[:, 2] / 1.9) * 7.7) < .16, -.12, 0))), line=.6, boost=.04, **k)
def dead(sc, p, s, sd):
    k = dict(grp=f"dead{sd}", ink=True); f = 1 if h1(sd * 2.7) > .5 else -1; q = lambda x, z: p + np.array([x * f * s, 0, z * s]); sc.add(tube([q(0, 0), q(.8, 8), q(-.6, 15), q(1.4, 22)], lambda t: (1.9 - 1.5 * t) * s, 7), "bark", name="t", boost=.06, **k)
    for i, (a, b, c) in enumerate(((q(.6, 8), q(5, 13), q(6.5, 18)), (q(-.2, 12), q(-5, 16), q(-6, 20)), (q(.4, 17), q(4, 20), q(5, 24)))): sc.add(tube([a, b, c], lambda t: (1.0 - .7 * t) * s, 6), "bark", name=f"br{i}", boost=.06, line=.4, **k)
def tomb(sc, p, s, sd, cross=None):
    k = dict(grp=f"tomb{sd}", ink=True); R = rot("y", (float(h1(sd * 3.1)) - .5) * 22); cross = h1(sd * 5.3) > .6 if cross is None else cross
    if cross:
        for g in (box(-1.1, 1.1, -1, 1, 0, 13), box(-3.8, 3.8, -1, 1, 7.4, 9.6)): sc.add(move(g, *p, R=R, s=s), "paper", name="x", boost=.02, line=.4, **k)
    else: sc.add(move(slab([(-3.6, 0), (-3.6, 7)] + [(-3.6 * math.cos(math.pi * t / 8), 7 + 3.6 * math.sin(math.pi * t / 8)) for t in range(1, 8)] + [(3.6, 7), (3.6, 0)], 2.6), *p, R=R, s=s), "granite", name="slab", paint=lambda R_, N, P: dict(add=np.where(h1(np.floor(R_[:, 0] / 2) * 3.3 + np.floor(R_[:, 2] / 2) * 9.1) > .86, -.14, 0)), boost=.0, **k)
def rock(sc, p, s, sd, mat="peak"):
    w = (3.0 + 2.4 * float(h1(sd * 3.3))) * s; g = ball(0, 0, 0, w * 1.3, w, w * .95, 1.1, 7, 4); V = np.array(g[0]); V = V * (1 + (h1(np.arange(len(V)) * 1.7 + sd) - .5)[:, None] * .34); sc.add(move((V, g[1]), p[0], p[1], p[2] + w * .3, R=rot("z", sd * 50)), mat, f"rock{sd}", "r", False, ink=True, boost=.03)
def mushroom(sc, p, s, sd, mat="red"):
    k = dict(grp=f"mush{sd}", ink=True); sc.add(tube([p, p + [.6 * s, 0, 4 * s], p + [0, 0, 8 * s]], lambda t: (1.5 - .5 * t) * s, 7), "bone", name="stem", **k); sc.add(lathe(p[0], p[1], p[2] + 6.6 * s, [(5.0 * s, 0), (4.6 * s, 2 * s), (2.8 * s, 4 * s), (.1, 4.8 * s)], 12), mat, name="cap", paint=lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 2) * 3.1 + np.floor(R[:, 1] / 2.2) * 5.7) > .80, .34, 0)), smooth=True, boost=.05, **k)
def shard(sc, p, s, sd, mat="shard"):
    for i, (x, h, r, t) in enumerate(((0, 17, 2.8, 4), (-4, 10, 2.1, -22), (4, 11, 2.2, 24))): sc.add(move(loft([(0, r * .72, r * .72, 0, 0, 2), (h * .62, r, r, 0, 0, 2), (h, .25, .25, 0, 0, 2)], 6), p[0] + x * s, p[1] - i * .6, p[2], R=rot("y", t + (float(h1(sd)) - .5) * 16) @ rot("z", 18), s=s), mat, f"sh{sd}", f"s{i}", False, ink=True, boost=.10, line=.5)
def mount(sc, p, r, h, sd, mat="peak", snow=.62):
    """a peak with ribs down its sides"""
    U, Vn = 18, 9; V, F = [], []
    for j in range(Vn + 1):
        t = j / Vn
        for i in range(U):
            a = 2 * math.pi * i / U; rib = 1 + .26 * (1 - t) * math.sin(i * 2.1 + sd) + .20 * (float(h1(i * 3.3 + j * 7.1 + sd)) - .5); q = r * (1 - t) ** .86 * rib + .3; V.append((p[0] + q * math.cos(a) + (float(h1(sd + 2)) - .5) * r * .4 * t, p[1] + q * .8 * math.sin(a), p[2] - 2 + (h + 2) * t * (1 + .06 * (float(h1(i * 1.9 + j + sd)) - .5))))
    for j in range(Vn):
        for i in range(U): a, b = j * U + i, j * U + (i + 1) % U; F += [(a, b, b + U), (a, b + U, a + U)]
    cap = lambda R, N, P: dict(mat=np.where(R[:, 2] - p[2] > h * (snow + .16 * (vnoise(R[:, 0] / 2.4, R[:, 0] * 0, sd) - .5) * 2), MI["snow"], MI[mat]), add=np.where(h1(np.floor(R[:, 0] / 2.4) * 3.3 + np.floor(R[:, 2] / 3.2) * 9.1 + sd) > .86, -.12, 0)); sc.add((V, F), mat, f"mt{sd}", "m", False, cap, ink=True, boost=.02)
def fire(sc, p, s, tag, lit=1.0, r=26):
    sc.add(ball(p[0], p[1], p[2] + 1.8 * s, 1.5 * s, 1.5 * s, 2.7 * s, 1, 8, 6), "flame", f"fire{tag}", "flame", True, lambda R, N, P: dict(add=np.clip(.36 - (R[:, 2] - p[2]) * .07 / s, -.3, .34)), ink=True, cast=False)
    if lit: sc.lamp((p[0], p[1] - 9, p[2] + 9), lit, r)
def turret(sc, x, y, z, r, h, sd, grp, mat="stone", top="crown", ch=5.2, bw=7.5):
    g, R = drum(x, y, r, z, z + h, 26); sc.add(g, mat, grp, f"sh{sd}", False, drum_lit(ch, bw, sd, x, y, r, mat=mat), R, ink=True)
    if top == "crown":
        g, R = drum(x, y, r + 1.4, z + h - 3, z + h + 1.2, 26); sc.add(g, mat, grp, f"cr{sd}", False, drum_lit(9, 6, sd + 3, x, y, r + 1.4, mat=mat), R, ink=True, boost=.05, line=.5)
        for i in range(8): a = 2 * math.pi * (i + .5) / 8; sc.add(move(box(-1.3, 1.3, -1.1, 1.1, 0, 3.6), x + (r + .6) * math.cos(a), y + (r + .6) * math.sin(a), z + h + 1.2, R=rot("z", math.degrees(a) + 90)), mat, grp, f"me{sd}{i % 2}", False, ink=True, line=.4, boost=.06)
    if top == "broken":
        for i in range(9): a = 2 * math.pi * i / 9; q = 2 + 9 * float(h1(i * 3.7 + sd)); sc.add(move(box(-r * .34, r * .34, -1.2, 1.2, 0, q), x + (r - 1.2) * math.cos(a), y + (r - 1.2) * math.sin(a), z + h, R=rot("z", math.degrees(a) + 90)), mat, grp, f"br{sd}{i % 3}", False, ink=True, line=.4, boost=.02)
    if top == "cone": sc.add(lathe(x, y, z + h, [(r + 2.0, 0), (r * .7, r * 1.5), (.1, r * 3.6)], 18), "cloak", grp, f"co{sd}", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 2] / 2.4), 2) == 0, .07, -.05)), ink=True, boost=.04)
def door(sc, x, y, z, hw, h, mat, grp, trim="stone", add=None):
    """a round-headed opening on a wall whose face is y, with its dressed stones"""
    def shape(e): return [(-hw - e, 0), (-hw - e, h - hw)] + [(-(hw + e) * math.cos(math.pi * t / 10), h - hw + (hw + e) * math.sin(math.pi * t / 10)) for t in range(1, 10)] + [(hw + e, h - hw), (hw + e, 0)]
    sc.add(move(slab(shape(2.2), 1.6), x, y - .8, z), trim, grp, "dtrim", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 2] / 3), 2) == 0, .08, -.04)), ink=True, boost=.10, line=.5); sc.add(move(slab(shape(0), 1.0), x, y - 1.8, z), mat, grp, "dhole", False, add, cast=False, line=.4)


def bone(sc, p, s):
    """a skull tipped back to look at the eye above"""
    R = rot("x", -48); f = lambda R_, N, P: dict(mat=np.where((np.hypot(np.abs(R_[:, 0]) - 2.1, R_[:, 2] - 4.4) < 1.35) | ((np.abs(R_[:, 0]) < .6) & (np.abs(R_[:, 2] - 2.0) < .8)), MI["hole"], MI["bone"])); g = ball(0, 0, 5, 5.2, 5.0, 4.8); sc.add(move(g, *p, R=R, s=s), "bone", "bskull", "sk", True, f, g[0], ink=True, boost=.10); g = box(-2.8, 2.8, -4.4, 0, 0, 3.2); sc.add(move(g, *p, R=R, s=s), "bone", "bskull", "jaw", False, lambda R_, N, P: dict(add=np.where(np.mod(np.floor(R_[:, 0] + 20), 2) == 0, -.3, 0)), g[0], ink=True, boost=.05)


# ---- the nine places; each stands just behind its node, its foot at p
def l_depths(sc, p, s=1.0):
    x, y, z = p; g = "depths"
    mount(sc, (x - 21, y + 12, z), 16, 30, 3, snow=2); mount(sc, (x + 22, y + 13, z), 17, 26, 4, snow=2); mount(sc, (x + 2, y + 24, z), 20, 40, 9, snow=2)
    sc.add(box(x - 11, x + 11, y + 3, y + 9, z, z + 25), "stone", g, "wall", False, bricks(5.2, 8, seed=8), ink=True); 
    for i in range(-2, 3): sc.add(box(x + i * 5 - 1.6, x + i * 5 + 1.6, y + 2.4, y + 5, z + 25, z + 29), "stone", g, f"mer{i % 2}", False, ink=True, line=.4, boost=.05)
    turret(sc, x - 13, y + 4, z, 6.6, 33, 5, g); turret(sc, x + 13, y + 4, z, 6.6, 27, 6, g, top="broken")
    door(sc, x, y + 3, z, 5.6, 17, "hole", g)
    for i in (-3, 0, 3): sc.add(box(x + i - .5, x + i + .5, y - .2, y + .6, z + 3, z + 17), "lead", g, f"bar{i}", False, cast=False, line=.3, boost=.2)
    sc.add(box(x - 5.4, x + 5.4, y - .4, y + .5, z + 9, z + 10.2), "lead", g, "barh", False, cast=False, line=.3, boost=.2)
    for q in (-1, 1): fire(sc, (x + q * 9.4, y - 3.4, z + 13), 1.0, f"d{q}", .60, 15)
def l_bonefields(sc, p, s=1.0):
    x, y, z = p; g = "barrow"; sc.add(ball(x, y + 16, z - 2, 25 * s, 15 * s, 25 * s, 1, 26, 12), "g_bonefields", g, "mound", True, lambda R, N, P: dict(add=np.where(vnoise(R[:, 0] / 6, R[:, 2] / 4, 3) > .62, .10, np.where(vnoise(R[:, 0] / 6, R[:, 2] / 4, 3) < .36, -.13, 0))), ink=True, boost=-.05)
    for q in (-1, 1): sc.add(move(box(-3.2, 3.2, -4, 3, 0, 21), x + q * 8.8 * s, y - 2, z, s=s), "granite", g, f"post{q}", False, worn(q), ink=True, boost=.02)
    sc.add(move(box(-14, 14, -5, 3.6, 0, 6), x, y - 2, z + 20 * s, s=s), "granite", g, "lintel", False, worn(4), ink=True, boost=.12); sc.add(box(x - 5.8 * s, x + 5.8 * s, y - 3, y - 2, z, z + 20 * s), "teal", g, "glow", False, lambda R, N, P: dict(add=np.clip(.30 - np.hypot((R[:, 0] - x) / s, (R[:, 2] - z) / s - 7) * .06, -.5, .4)), cast=False)
    bone(sc, (x, y - 7, z + 24 * s), 1.05 * s); sc.lamp((x, y - 12, z + 8), .48, 15 * s, False)
    for i, (a, b, q) in enumerate(((-21, -1, 1.0), (-27, 9, .9), (20, 0, 1.0), (28, 8, .9), (-16, -8, .8), (15, -9, .8), (-31, 0, 1.0), (31, -4, .9), (24, -12, .85))): tomb(sc, np.array([x + a * s, y + b * s, z]), q * s, 40 + i)
    dead(sc, np.array([x + 24 * s, y + 20 * s, z + 2]), 1.15 * s, 7)
def l_wilds(sc, p, s=1.0):
    x, y, z = p; mount(sc, (x + 3, y + 14, z), 23, 30, 21, "peak", 2); mount(sc, (x - 14, y + 11, z), 13, 18, 22, "peak", 2)
    door(sc, x + 3, y - .5, z, 5.4, 11, "hole", "den", "peak")
    for q in (-1.6, 1.6): sc.add(ball(x + 3 + q, y - 3.6, z + 5, .75, .5, .8, 1, 6, 4), "flame", "den", f"eye{q}", cast=False, line=.1)
    for i, (a, b, q) in enumerate(((-24, 2, 1.15), (-17, -5, .95), (-30, 12, 1.2), (22, 0, 1.15), (29, 7, 1.25), (17, -7, .85), (-8, 27, 1.1), (16, 26, 1.2), (30, 20, 1.1), (-24, 22, 1.2))): pine(sc, np.array([x + a, y + b, z]), q, 60 + i)
def l_overgrowth(sc, p, s=1.0):
    x, y, z = p; g = "elder"; P_ = np.array([x, y + 8, z])
    for i, a in enumerate((-160, -118, -60, -20, 30, 150)): c, d = math.cos(math.radians(a)), math.sin(math.radians(a)); sc.add(tube([P_ + [c * 4, d * 4, 6], P_ + [c * 11, d * 11, 3], P_ + [c * 18, d * 17, -1]], lambda t: 3.4 - 2.6 * t, 8), "bark", g, f"root{i}", True, ink=True, boost=.04)
    sc.add(loft([(z, 9, 8, x, y + 8, 2), (z + 8, 6.6, 6, x, y + 8, 2), (z + 20, 6.2, 5.6, x + 1, y + 8, 2), (z + 32, 8, 7, x, y + 8, 2)], 18), "bark", g, "trunk", True, lambda R, N, P: dict(add=np.where(np.sin(R[:, 0] * 2.1 + np.sin(R[:, 2] * .4)) > .5, .10, -.08)), ink=True, boost=.05)
    sc.add(ball(x, y + 1.6, z + 12, 3.8, 1.8, 6.2, 1, 12, 8), "toxic", g, "heart", True, lambda R, N, P: dict(add=np.clip(.34 - np.hypot(R[:, 0] - x, (R[:, 2] - z - 12) * .7) * .11, -.4, .4)), cast=False)
    for i, (a, b, c, r) in enumerate(((-13, 10, 34, 11), (13, 11, 35, 11), (0, 6, 42, 12), (-6, 18, 41, 11), (8, 18, 44, 10), (-19, 13, 28, 7), (20, 13, 29, 7))): sc.add(ball(x + a, y + b, z + c, r, r, r * .74, 1, 14, 9), "leaf", g, f"lf{i}", True, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0] / 1.9) * 3.1 + np.floor(R[:, 2] / 2.2) * 5.7) > .78, .13, np.where(h1(np.floor(R[:, 0] / 1.9) * 1.1 + np.floor(R[:, 2] / 2.2) * 7.7) < .20, -.12, 0))), ink=True, boost=.02)
    for i, (a, b, q, m) in enumerate(((-22, -4, 1.15, "red"), (-16, -9, .8, "red"), (21, -5, 1.2, "dusk"), (27, 1, .9, "dusk"))): mushroom(sc, np.array([x + a, y + b, z]), q, 80 + i, m)
    sc.lamp((x, y - 10, z + 12), .5, 22, False)
def l_sealed_vault(sc, p, s=1.0):
    x, y, z = p; g = "vault"; cy = y + 12; G_, R = drum(x, cy, 16, z, z + 20, 32); sc.add(G_, "stone", g, "drum", False, drum_lit(5, 8, 4, x, cy, 16), R, ink=True)
    G_, R = drum(x, cy, 17.6, z + 19, z + 23, 32); sc.add(G_, "stone", g, "rim", False, drum_lit(9, 7, 6, x, cy, 17.6), R, ink=True, boost=.06, line=.5)
    sc.add(lathe(x, cy, z + 23, [(15, 0), (14, 5), (10.6, 10), (5, 13.4), (.1, 14.4)], 24), "steelb", g, "dome", True, lambda R, N, P: dict(add=np.where(np.abs(np.mod(np.arctan2(R[:, 1] - cy, R[:, 0] - x) * 6 / math.pi, 1) - .5) < .10, .22, 0)), ink=True)
    sc.add(ball(x, cy, z + 39, 2.2, 2.2, 2.8, 1, 10, 7), "rune", g, "gem", True, ink=True, cast=False)
    # the round door and its chains
    f = lambda R, N, P: (lambda d, a: dict(mat=np.where(d < 2.2, MI["silver"], np.where((d > 5.4) & (d < 7.4) & (np.mod(a * 5 / math.pi, 1) < .66), MI["rune"], np.where(d > 8.8, MI["brass"], MI["steelb"]))), add=np.where((d > 5) & (d < 6.7), .12, np.where(d < 2.2, .1, 0))))(np.hypot(R[:, 0], R[:, 2]), np.arctan2(R[:, 2], R[:, 0]) + 9)
    G_ = slab([(10.4 * math.cos(2 * math.pi * t / 28), 10.4 * math.sin(2 * math.pi * t / 28)) for t in range(28)], 3); sc.add(move(G_, x, cy - 17, z + 11), "steelb", "vdoor", "door", False, f, G_[0], ink=True)
    for q in (-1, 1): sc.add(tube([(x + q * 12, cy - 19.6, z + 22), (x - q * 12, cy - 19.6, z + 0)], .75, 6, bend=False), "silver", "vchain", f"vc{q}", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(P[:, 0]), 3) == 0, -.42, -.12)), ink=True, line=.4)
    for q in (-1, 1): turret(sc, x + q * 21, cy - 1, z, 4.2, 23, 7 + q, f"vt{q}", top="cone")
    for i, (a, b, q) in enumerate(((-28, -4, 1.0), (28, -5, 1.05), (-24, 27, 1.2), (25, 28, 1.3), (0, 33, 1.2))): shard(sc, np.array([x + a, y + b, z]), q, 90 + i)
    sc.lamp((x, y - 14, z + 10), .42, 18, False)
def l_deep_forge(sc, p, s=1.0):
    x, y, z = p; Y = y + 20; h = 46; g = "volcano"; U, Vn = 26, 12; V, F, R_ = [], [], []
    for j in range(Vn + 1):
        t = j / Vn
        for i in range(U): a = 2 * math.pi * i / U; q = (8.0 + 23 * (1 - t) ** 1.35) * (1 + .20 * (1 - t * .6) * math.sin(i * 2.4 + 1) + .12 * (float(h1(i * 3.3 + j * 7.1)) - .5)); V.append((x + q * math.cos(a), Y + q * .82 * math.sin(a), z - 2 + (h + 2) * t)); R_.append((a, q, h * t))
    for j in range(Vn):
        for i in range(U): a, b = j * U + i, j * U + (i + 1) % U; F += [(a, b, b + U), (a, b + U, a + U)]
    def skin(R, N, P):
        c, zz = P[:, 0] - x, P[:, 2] - z; w = 1.5 + (h - zz) * .045; mid = 2.4 * np.sin(zz * .20) + 1.0; run = (np.abs(c - mid) < w) & (P[:, 1] < Y); b = (np.abs(c + 9 + 2 * np.sin(zz * .3)) < 1.0) & (zz > 16) & (P[:, 1] < Y); on = run | b
        return dict(mat=np.where(on, MI["lava"], MI["g_deep_forge"]), add=np.where(on, np.where(np.abs(c - mid) < w * .5, .22, -.04), np.where(h1(np.floor(P[:, 0] / 2.4) * 3.3 + np.floor(zz / 3) * 9.1) > .84, -.14, 0)))
    sc.add((V, F), "g_deep_forge", g, "cone", False, skin, ink=True, boost=-.05); sc.add(ball(x, Y, z + h - 1, 8.2, 6.6, 2.0, 1, 16, 6), "hot", g, "crater", True, lambda R, N, P: dict(add=np.where(vnoise(R[:, 0] / 2, R[:, 1] / 2, 3) > .55, .15, -.12)), cast=False)
    sc.add(box(x - 25, x - 11, y - 1, y + 9, z, z + 17), "stone", "works", "hall", False, bricks(4.6, 7, seed=4), ink=True); sc.add(box(x - 26.4, x - 9.6, y - 2.4, y + 10, z + 17, z + 20), "iron", "works", "roof", False, worn(3), ink=True, boost=.05); door(sc, x - 18, y - 1, z, 4.2, 12, "fire", "works", "iron", lambda R, N, P: dict(add=np.clip(.3 - (R[:, 2]) * .045, -.4, .4)))
    turret(sc, x - 22, y + 7, z + 18, 2.8, 15, 5, "stack", "brick"); fire(sc, (x - 22, y + 7, z + 34), 1.2, "stk", 0)
    sc.lamp((x - 18, y - 11, z + 8), .8, 16); sc.lamp((x + 2, y - 8, z + 26), .7, 24, True, False); sc.lamp((x, Y - 4, z + h + 14), .8, 24, True, False)
def l_eclipse_spire(sc, p, s=1.0):
    x, y, z = p; g = "spire"; cy = y + 9; half = lambda pf: (lambda R, N, P: (lambda d: dict(d, mat=np.where(d["mat"] == MI["mortar"], MI["mortar"], np.where(P[:, 0] < x, MI["sunny"], MI["dusk"])), add=d["add"] + .04))(pf(R, N, P)))
    for a, b, r, sd in ((0, 14, 11.5, 3), (14, 50, 7.4, 5), (50, 62, 5.8, 7)): G_, R = drum(x, cy, r, z + a, z + b, 28); sc.add(G_, "stone", g, f"sh{a}", False, half(drum_lit(5, 6.6, sd, x, cy, r)), R, ink=True); G_, R = drum(x, cy, r + 1.6, z + b - 2, z + b + 1.6, 28); sc.add(G_, "stone", g, f"rim{a}", False, half(drum_lit(9, 5, sd, x, cy, r + 1.6)), R, ink=True, boost=.07, line=.5)
    sc.add(lathe(x, cy, z + 63, [(6.4, 0), (3.6, 7), (.1, 17)], 16), "stone", g, "cap", True, lambda R, N, P: dict(mat=np.where(P[:, 0] < x, MI["sunny"], MI["dusk"])), ink=True, boost=.05)
    for q, h in ((-1, 27), (1, 31)): G_, R = drum(x + q * 13, cy - 1, 3.8, z, z + h, 18); sc.add(G_, "stone", f"sp{q}", "t", False, half(drum_lit(5, 6, 9 + q, x + q * 13, cy - 1, 3.8)), R, ink=True); sc.add(lathe(x + q * 13, cy - 1, z + h, [(5.2, 0), (.1, 12)], 14), "stone", f"sp{q}", "c", True, lambda R, N, P: dict(mat=np.where(P[:, 0] < x, MI["sunny"], MI["dusk"])), ink=True, boost=.05)
    for i, zz in enumerate((22, 34, 44)): sc.add(box(x - 1.1 + (i % 2) * 2 - 1, x + 1.1 + (i % 2) * 2 - 1, cy - 8.4, cy - 7, z + zz, z + zz + 6), "flame", g, f"win{i}", False, cast=False, line=.3)
    # the black sun over it: a disc square to the eye, its crown of light behind
    c = np.array([x, cy, z + 91.0]); e1, e2 = np.array([1.0, 0, 0]), sc.UP; disc = lambda r, back: ([tuple(c - sc.VIEW * back)] + [tuple(c - sc.VIEW * back + e1 * r * math.cos(t) + e2 * r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)[:-1]], [(0, i + 1, (i + 1) % 32 + 1) for i in range(32)])
    def crown(R, N, P): u, v = (P - c) @ e1, (P - c) @ e2; d = np.hypot(u, v); a = np.arctan2(v, u); ray = 9.6 + 2.2 * (np.sin(a * 9) > .3) + 2.4 * (np.sin(a * 5 + 1) > .75); return dict(mat=np.where(d < ray, np.where(u < 0, MI["moon"], MI["soul"]), MI["hole"]), add=np.where(d < 8.4, .33, np.where(d < 9.6, .12, -.08)))
    sc.crown = None; D = disc(12.4, 1.0); sc.add(D, "moon", "sun", "crown", False, crown, cast=False, line=9); sc.add(disc(7.4, 0), "hole", "sun", "dark", False, lambda R, N, P: dict(add=np.full(len(R), -.4)), cast=False, line=9)
def l_fallen_cathedral(sc, p, s=1.0):
    x, y, z = p; g = "church"; b = bricks(5, 8, seed=31)
    for q in (-1, 1):                                                                      # the nave's walls behind, broken down to nothing
        for i in range(4): h = 26 - i * 5 - 5 * float(h1(i * 3 + q)); sc.add(box(x + q * 11 - 1.6, x + q * 11 + 1.6, y + 8 + i * 7, y + 15 + i * 7, z, z + h), "stone", g, f"nave{q}{i}", False, bricks(5, 7, "y", seed=3 + i), ink=True, boost=.02)
    sc.add(move(slab([(-12, 0), (-12, 27), (-7, 33), (0, 45), (5, 37), (7, 38), (9, 31), (12, 27), (12, 0)], 5), x, y + 4, z), "stone", g, "front", False, b, ink=True, boost=.13)
    def rose(R, N, P): d = np.hypot(R[:, 0], R[:, 2]); a = np.arctan2(R[:, 2], R[:, 0]) + 9; k = np.floor(a * 4 / math.pi); lead = (np.abs(np.mod(a * 4 / math.pi, 1)) < .16) | (np.abs(d - 2.4) < .5); return dict(mat=np.where(lead, MI["black"], MI["glassy"]), add=np.where(lead, 0, tone(np.where(d < 2.4, 5, 2 + np.mod(k, 3)))))
    G_ = slab([(6 * math.cos(2 * math.pi * t / 24), 6 * math.sin(2 * math.pi * t / 24)) for t in range(24)], 1.4); sc.add(move(G_, x, y + 1, z + 27), "glassy", g, "rose", False, rose, G_[0], cast=False, line=.4)
    door(sc, x, y + 1.4, z, 4, 13, "hole", g)
    turret(sc, x - 16, y + 4, z, 5, 38, 3, "ctl", top="cone"); turret(sc, x + 16, y + 4, z, 5, 21, 4, "ctr", top="broken")
    for i, (a, d) in enumerate(((23, -3), (19, -8), (-10, -9), (12, -7))): rock(sc, np.array([x + a, y + d, z]), .8, 200 + i, "stone")
    for i, a in enumerate((-8, -5.4, 7.4)): fire(sc, (x + a, y - 4.4, z + 2.4), .62, f"c{i}", .0)
    sc.lamp((x, y - 9, z + 16), .62, 17); dead(sc, np.array([x - 27, y + 3, z]), 1.0, 33); dead(sc, np.array([x + 28, y + 12, z]), 1.1, 34)
def l_rogues_den(sc, p, s=1.0):
    x, y, z = p
    for i, (a, b, r, h) in enumerate(((-22, 22, 14, 24), (-4, 30, 17, 30), (17, 26, 16, 27), (29, 12, 10, 16))): mount(sc, (x + a, y + b, z), r, h, 70 + i, "g_rogues_den", 2)
    def tent(a, b, r, h, m, sd):
        c = lambda R, N, P: (lambda q, zz: dict(mat=np.where((np.abs(q + math.pi / 2) < .34 * (1 - zz / h) + .02) & (zz < h * .62), MI["hole"], np.where(np.mod(np.floor((q + 9) * 10 / (2 * math.pi)), 2) == 0, MI[m], MI["linen" if sd == 1 else "tentb"])), add=np.where(np.mod((q + 9) * 10 / (2 * math.pi), 1) < .12, -.14, 0)))(np.arctan2(R[:, 1] - y - b, R[:, 0] - x - a), R[:, 2] - z)
        sc.add(lathe(x + a, y + b, z, [(r, 0), (r * .92, 1.5), (r * .34, h * .72), (.3, h)], 22), m, f"tent{sd}", "cloth", False, c, ink=True); sc.add(tube([(x + a, y + b, z + h - 2), (x + a + 1, y + b, z + h + 5)], .6, 6, bend=False), "wood", f"tent{sd}", "pole", ink=True)
    tent(-1, 10, 14, 29, "tentr", 1); tent(-19, 4, 9.5, 19, "tentb", 2); tent(17, 5, 10, 20, "tentr", 3)
    for i in range(7): q = -27 + i * 3.2 if i < 4 else 12 + i * 3.2; sc.add(move(loft([(0, 1.3, 1.3, 0, 0, 2), (8, 1.2, 1.2, 0, 0, 2), (11, .1, .1, 0, 0, 2)], 7), x + q, y - 6 - (i % 2), z, R=rot("y", (i % 3 - 1) * 5)), "wood", f"stake{i}", "s", False, ink=True, boost=.05)
    for q in (-9, 9): sc.add(tube([(x + q, y - 4, z), (x + q, y - 4, z + 13)], .7, 6, bend=False), "wood", f"lp{q}", "p", ink=True, boost=.06); fire(sc, (x + q, y - 4.4, z + 12), 1.0, f"r{q}", .58, 15)
    sc.add(box(x - 4, x + 4, y - 7, y - 2, z, z + 5), "wood", "loot", "chest", False, lambda R, N, P: dict(mat=np.where(np.abs(np.abs(R[:, 0] - x) - 2.6) < .6, MI["gold"], MI["wood"])), ink=True, boost=.08); sc.add(ball(x, y - 4.5, z + 5, 3.8, 2.4, 1.8, 1, 10, 6), "coin", "loot", "gold", True, coins(1.6), ink=True, boost=.12)
OPEN = [1.0]; UP = [1.0]; RISE = ((0, 0), (.33, 0), (.68, 0), (1, 0), (1, .14), (1, .28), (1, .41), (1, .54), (1, .67), (1, .80), (1, .92), (1, 1))      # the rift's pictures: the last goes on for dc.FIRES
def l_rift(sc, p, s=1.0):
    """a black mountain torn in two from its top to its foot, with fire in the gap; OPEN 0 = whole, one red crack down its face.
    Then the halves are pushed apart and sink, and the demon castle comes up between them; UP 0 = not yet"""
    x, y, z = p; o = OPEN[0]; u_ = UP[0]; Y = y + 27; ph = PH[0]; gap = lambda t: .5 + o * (5.5 + 15 * t ** 1.1) + u_ * (13 + 9 * t); Vn = 22; U = 13; C = 7; zig = lambda t: (3.0 * np.sin(t * 19 + 1) + 1.9 * np.sin(t * 47)) * (1 - .45 * o) * np.clip((1.02 - t) * 6, 0, 1)
    for q, H_, sd in ((-1, 92, 3), (1, 78, 8)):
        H_ *= 1 - .30 * u_; V, F, cut = [], [], []; n = U + C
        for j in range(Vn + 1):
            t = j / Vn; rad = 1.2 + 40 * (1 - t) ** 1.02; zz = z - 2 + (H_ + 2) * t; cx = x + float(zig(t)) + q * gap(t) + q * o * 7 * t * t
            for i in range(U): a = -math.pi / 2 + math.pi * i / (U - 1); k = rad * (1 + .22 * (1 - t * .5) * math.sin(i * 2.3 + sd) + .13 * (float(h1(i * 3.3 + j * 7.1 + sd)) - .5)); V.append((cx + q * k * math.cos(a), Y + k * .78 * math.sin(a), zz + 2.2 * (float(h1(i * 5.1 + j * 3.7 + sd)) - .5) * (j > 0)))
            top, bot = V[-1], V[-U]
            for i in range(C): u = (i + 1) / (C + 1); w = (float(h1(j * 4.3 + 1.7)) - .5) * 5 + (float(h1(i * 2.9 + j * 1.3)) - .5) * 3; V.append((cx + w * (1 - t) * min(1, .35 + o), top[1] + (bot[1] - top[1]) * u, zz))
        for j in range(Vn):
            for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; (F if i < U - 1 else cut).extend([(a, b, b + n), (a, b + n, a + n)])
        k0 = Vn * n; F += [(k0 + i, k0 + i + 1, k0 + U) for i in range(U - 1)]
        def skin(R, N, P):
            zz = P[:, 2] - z; edge = np.abs(P[:, 0] - x - zig(np.clip(zz / H_, 0, 1))) - np.array([gap(v) for v in np.clip(zz / H_, 0, 1)]) - o * 7 * np.clip(zz / H_, 0, 1) ** 2; w = np.abs(vnoise(P[:, 0] / 8, zz / 10, 21 + sd) * .7 + vnoise(P[:, 0] / 3, zz / 4, 23) * .3 - .5); hot = (w < .022 * np.clip(1 - edge / (4 + 20 * o), 0, 1)) & (P[:, 1] < Y + 4) | (edge < .45) & (P[:, 1] < Y)
            return dict(mat=np.where(hot, MI["lava"], MI["soot"]), add=np.where(hot, .02 - .16 * np.clip(edge / 14, 0, 1), np.where(h1(np.floor(P[:, 0] / 2.6) * 3.3 + np.floor(zz / 3.4) * 9.1 + sd) > .84, -.13, np.where(h1(np.floor(P[:, 0] / 3) * 7.3 + np.floor(zz / 2) * 2.1 + sd) > .93, .12, 0))))
        sc.add((V, F), "soot", "riftmt%d" % q, "m", False, skin, ink=True, boost=.03)
        def inner(R, N, P): zz = (P[:, 2] - z) / H_; v = vnoise(P[:, 1] / 5, P[:, 2] / 6, 41) * .6 + vnoise(P[:, 1] / 2.4, P[:, 2] / 2.6, 43) * .4; rock_ = v > .24 + .58 * (1 - zz) ** 1.5; return dict(mat=np.where(rock_, MI["soot"], MI["lava"]), add=np.where(rock_, .06 - zz * .1, .16 - zz * .5))
        sc.add((V, cut), "lava", "riftmt%d" % q, "cut", False, inner, cast=False, boost=.02)
    if o < .05: return
    # the floor of the gap, white in the middle, and what burns in it
    sc.add(ball(x, Y - 6, z + .4, 4 + 8.5 * o, 28, 1.6, 1, 18, 6), "lava", "riftpit", "pit", True, lambda R, N, P: dict(mat=np.where(np.abs(R[:, 0] - x) < 1.4 + 3.4 * o - np.abs(R[:, 1] - Y + 6) * .06, MI["hot"], MI["lava"]), add=np.where(vnoise(R[:, 0] / 2, R[:, 1] / 3, 3 + ph) > .55, .14, -.06)), cast=False)
    if u_ > 0: dc.blaze(sc, x, y, z, u_, ph); dc.castle(sc, x, y, z, u_, ph)
    for i, (a, b, f) in enumerate(((0, 17, 2.1), (-6.4, 8, 1.35), (7.0, 5, 1.5), (.4, -5, 1.5), (-5.2, -13, 1.0), (5.0, -17, 1.05), (-.6, -25, .8)) if u_ <= 0 else ()):
        f *= .3 + .7 * o; k = float(h1(i * 3.7 + ph * 5.3)); l = (float(h1(i * 5.9 + ph * 2.9)) - .5) * 5 * f; hh = (15 + 9 * k) * f; px, py = x + a * (.3 + .7 * o), Y + b
        sc.add(loft([(z, 2.5 * f, 2.2 * f, px, py, 2), (z + hh * .28, 2.9 * f, 2.4 * f, px + l * .1, py, 2), (z + hh * .62, 1.7 * f, 1.5 * f, px + l * .5, py, 2), (z + hh, .15, .15, px + l, py, 2)], 10), "flame", f"riftfl{i}", "flame", True, lambda R, N, P, hh=hh, px=px, l=l, f=f: dict(add=np.clip(.34 - (R[:, 2] - z) / hh * .62 - np.abs(R[:, 0] - px - l * .4) / (3.2 * f) * .34, -.42, .34)), cast=False, line=.4)
    for i in range(9):                                                                     # sparks over the gap
        k = float(h1(i * 7.7 + ph * 1.9)); sc.add(ball(x + (float(h1(i * 2.3 + ph)) - .5) * (16 + 30 * o), Y - 6, z + 40 + 52 * k * o, .75, .75, .8, 1, 5, 4), "hot" if i % 3 else "flame", f"spk{i}", "flame", True, cast=False, line=9)
    sc.lamp((x, y - 14, z + 12), .50 * o, 34); sc.lamp((x - 4, Y - 26, z + 40), .62 * o, 36, True, False); sc.lamp((x, Y + 6, z + 88), .66 * o, 40, True, False)
PLACE = dict(rift=l_rift, depths=l_depths, bonefields=l_bonefields, wilds=l_wilds, overgrowth=l_overgrowth, sealed_vault=l_sealed_vault, deep_forge=l_deep_forge, eclipse_spire=l_eclipse_spire, fallen_cathedral=l_fallen_cathedral, rogues_den=l_rogues_den)
GROWS = dict(rift=("peak", "peak", "rock", "peak", "dead"), depths=("rock", "rock", "peak", "dead"), bonefields=("tomb", "tomb", "dead", "rock"), wilds=("pine", "pine", "pine", "pine", "rock"), overgrowth=("bush", "bush", "bush", "mush"), sealed_vault=("shard", "rock", "shard", "peak"), deep_forge=("peak", "rock", "peak"), eclipse_spire=("dead", "rock", "shard2", "dead"), fallen_cathedral=("dead", "pillar", "rock", "tomb"), rogues_den=("rock", "dead", "bushr", "peak"))


HIGH = dict(peak=16, pine=17, bush=12, bushr=9, dead=16, tomb=9, mush=8, shard=10, shard2=9, pillar=14, rock=5); WIDE = dict(peak=8, pine=4, bush=5, bushr=4, dead=4, rock=4)
def scatter(sc, L, gap=17.0, clear=30, dens=.80, size=1.0, more=None, see=False):
    """more: only what stands outside (c0, c1, r0, r1), the part already grown; see: nothing tall right in front of the road"""
    n = 0 if more is None else 50000; c = L.c0 - 6
    while c < L.c1 + 8:
        r = -14 - L.up * (more is not None)
        while r < L.H + 22 + L.down * (more is not None):
            n += 1; j = lambda k: float(h1(n * 3.17 + k * 7.77)); C, R_ = c + j(1) * gap * .8, r + j(2) * gap * .7; r += gap * .82
            if L.top is not None and R_ < L.top - 4: continue                                # the mountains have their own
            if more is not None and more[0] - 6 < C < more[1] + 6 and more[2] - 14 < R_ < more[3] + 22: continue
            if j(3) > dens or L.rd(C, R_)[0] < 7.5 * size or L.wd(C, R_)[0] > -5: continue
            if any(abs(C - a) < w and u < R_ < d for a, w, u, d in L.keep): continue
            k = L.nodes[0][0] if L.one is not None else L.nodes[int(L.biome(C, R_)[0])][0]; G_ = GROWS[k]; q = G_[int(j(4) * len(G_)) % len(G_)]; p = L.at(C, R_); s = (.72 + j(5) * .5) * size; sd = 300 + n
            if see and min(L.rd(np.full(4, C), R_ - s * HIGH.get(q, 8) * np.array([.35, .6, .8, 1]))) < 3.4 + s * WIDE.get(q, 3): continue
            if q == "rock": rock(sc, p, s, sd, "basalt" if k == "rift" else "peak" if k in ("depths", "wilds", "sealed_vault") else "g_" + k)
            elif q == "peak": mount(sc, p, 11 * s, 20 * s, sd, "basalt" if k == "rift" else "peak" if k != "deep_forge" and k != "rogues_den" else "g_" + k, 2 if k in ("deep_forge", "rogues_den", "depths", "rift") else .62)
            elif q == "pine": pine(sc, p, s * .95, sd)
            elif q == "bush": bush(sc, p, s, sd)
            elif q == "bushr": bush(sc, p, s * .8, sd, "g_rogues_den")
            elif q == "dead": dead(sc, p, s * .85, sd)
            elif q == "tomb": tomb(sc, p, s, sd)
            elif q == "mush": mushroom(sc, p, s, sd, "red" if j(6) > .4 else "dusk")
            elif q == "shard": shard(sc, p, s * .8, sd)
            elif q == "shard2": shard(sc, p, s * .7, sd, "dusk")
            elif q == "pillar": g, R = drum(p[0], p[1], 2.6 * s, p[2], p[2] + (8 + 12 * j(7)) * s, 12); sc.add(g, "stone", f"pil{sd}", "p", False, drum_lit(4, 20, sd, p[0], p[1], 2.6 * s), R, ink=True, boost=.05)
        c += gap


WH = 396
def world(sc, c0=0, c1=195):
    sc.amb, sc.key_i = .17, .50; sc.key = unit((-.62, -.30, .72)); N_ = [(k, (x * 195, y * WH)) for k, (x, y) in PTS.items()]; q = dict(N_); trunk = [q[k] for k in NINE[:7]]
    L = Land(sc, WH, N_, [road(trunk), road([q["eclipse_spire"], q["fallen_cathedral"]]), road([q["eclipse_spire"], q["rogues_den"]]), road([q["fallen_cathedral"], *BENDS, q["rift"]])],
             [("run", [(330, 60), (262, 92), (205, 92), (172, 106), (160, 130), (176, 158), (172, 190), (188, 222), (182, 252), (214, 276), (270, 282), (330, 320)], 4.4), ("pool", (17, 196), (19, 13)), ("pool", (163, 344), (22, 14)), ("pool", (-70, 260), (48, 26)), ("pool", (-120, 90), (40, 24))], c0=c0, c1=c1, up=112, down=76, top=-5); L.open = OPEN[0]
    for k, (c, r) in N_: tall = dict(eclipse_spire=78, deep_forge=58, overgrowth=52).get(k, 48); L.keep.append((c, 37 if k != "eclipse_spire" else 22, r - tall * .80, r + 25)); L.keep.append((c, 44, r + 5, r + 25))
    L.up = 184; L.ground(); L.up = 112
    for k, (c, r) in N_: PLACE[k](sc if k != "rift" else Near(sc, L.at(c, r - 9), .92), L.at(c, r - 9))
    scatter(sc, L); scatter(sc, L, more=(-999, 999, 0, WH)); mountains(sc, L)


def mountains(sc, L):
    """the range north of the nine: rows of black peaks, the higher ones behind; the same whichever width is drawn"""
    c, r = dict(L.nodes)["rift"]; n = 0
    for row, (R_, size, gap) in enumerate(((-12, .74, 17), (-27, 1.0, 21), (-45, 1.25, 25), (-66, 1.45, 28), (-90, 1.6, 30), (-116, 1.7, 32), (-143, 1.8, 33), (-170, 1.8, 33))):
        C = -190 + row * 9
        while C < 390:
            n += 1; j = lambda k: float(h1(n * 5.17 + k * 3.77)); a, b, s = C + j(1) * gap * .6, R_ + j(2) * 9, size * (.8 + .45 * j(3)); C += gap * (.75 + .4 * j(4))
            if not L.c0 - 40 < a < L.c1 + 40 or L.rd(a, b)[0] < 8 + 9 * s or L.rd(a, b - 8 * s)[0] < 4 + 6 * s or abs(a - c) < 47 + 6 * s and r - 60 < b < r + 26: continue
            if j(5) < .16: dead(sc, L.at(a, b), .9, 7000 + n)
            elif j(5) < .30: rock(sc, L.at(a, b), 1.1, 7000 + n, "basalt")
            else: mount(sc, L.at(a, b), 12.5 * s, 25 * s, 7000 + n, "basalt", 2)
class Near:
    """a scene seen `s` times as big round the point p: a landmark drawn for the map, close up"""
    def __init__(n, sc, p, s): n.sc, n.p, n.s = sc, np.array(p, float), s
    def __getattr__(n, k): return getattr(n.sc, k)
    def add(n, geo, mat, grp="room", name="", smooth=False, paint=None, rest=None, **k):
        V = np.array(geo[0], float); p, s = n.p, n.s
        def fn(R, N, P):
            d = paint(R, N, (P - p) / s + p)
            if "lp" in d: d = dict(d, lp=(d["lp"] - p) * s + p)
            return d
        n.sc.add(((V - p) * s + p, geo[1]), mat, grp, name, smooth, fn if paint else None, V if rest is None else rest, **k); return n
    def lamp(n, q, i, r, warm=True, shadow=True): n.sc.lamp((np.array(q, float) - n.p) * n.s + n.p, i, r * n.s, warm, shadow)


FH = 378; DOWN = 188
# each land close up: the rows of its lair and of its first floor, how much bigger than on the map its landmark stands, the pools (the first beside the trail), what is in them
CLOSE = dict(
    depths=(72, 172, 1.26, [((178, 136), (17, 10)), ((-52, 96), (44, 24)), ((262, 60), (40, 20)), ((300, 210), (50, 24)), ((30, 330), (34, 18))], "tarn"),
    bonefields=(68, 180, 1.0, [((176, 128), (20, 13)), ((-70, 150), (48, 24)), ((276, 74), (44, 22)), ((20, 460), (40, 20))], "tarn"),
    wilds=(68, 172, 1.42, [((22, 128), (18, 11)), ((262, 120), (52, 26)), ((-90, 60), (40, 20)), ((170, 300), (30, 18))], "tarn"),
    overgrowth=(74, 172, 1.24, [((24, 126), (17, 11)), ((258, 96), (46, 24)), ((-84, 180), (44, 22)), ((166, 330), (34, 18))], "toxic"),
    sealed_vault=(74, 172, 1.30, [((176, 118), (15, 9)), ((-76, 120), (42, 22)), ((280, 170), (44, 22)), ((40, 340), (30, 16))], "rune"),
    deep_forge=(76, 174, 1.24, [((172, 128), (19, 11)), ((-60, 100), (46, 22)), ((268, 84), (44, 22)), ((286, 230), (40, 20)), ((26, 320), (36, 18))], "lava"),
    eclipse_spire=(92, 176, 1.0, [((174, 146), (17, 10)), ((-80, 90), (44, 22)), ((272, 130), (46, 22)), ((40, 360), (30, 16))], "soul"),
    fallen_cathedral=(74, 172, 1.30, [((176, 122), (17, 10)), ((-78, 160), (44, 22)), ((280, 90), (44, 22)), ((30, 350), (36, 18))], "tarn"),
    rogues_den=(74, 172, 1.30, [((-88, 130), (44, 22)), ((284, 150), (44, 22)), ((40, 380), (30, 16))], "tarn"),
    rift=(104, 182, .82, [((22, 132), (16, 10)), ((-66, 150), (46, 24)), ((282, 104), (44, 22)), ((296, 250), (50, 24)), ((30, 350), (36, 18))], "lava"))
def floor_land(sc, k):
    """the land close up, its five floors climbing to the lair"""
    top, foot, big, pools, wet = CLOSE[k]; sc.amb, sc.key_i = .17, .50; sc.key = unit((-.62, -.30, .72)); N_ = [(k, (x * 195, top + (y - .1) / .8 * (foot - top))) for x, y in FLOOR[k]]
    L = Land(sc, FH, N_, [road([p for _, p in N_])], [("pool", *q) for q in pools], one=IDS.index(k), c0=-172, c1=367, amp=12, down=DOWN, wet=wet)
    for i, (_, (c, r)) in enumerate(N_): L.keep.append((c, 17, r - 16, r + 14))
    c, r = N_[-1][1]; L.keep.append((c, 42 if k == "bonefields" else 50 if k == "rift" else 34 * big, r - 62, r + 10)); L.lair = (c, r); L.big = 1.35; L.ground(); p = L.at(c, r - 10); PLACE[k](Near(sc, p, big), p, 1.12); in_ = L.c0, L.c1, L.H, L.down
    see = k != "bonefields"
    if k == "rogues_den":                                                                # lit posts all along the way in
        for i, (a, b, lit) in enumerate(((84, 92, .7), (152, 104, .7), (40, 116, .7), (118, 138, .6), (48, 156, .7), (146, 164, .7), (22, 200, .5), (112, 214, .5), (172, 226, .5), (-40, 170, .5), (230, 110, .5), (250, 210, .5), (-96, 60, .5))):
            L.keep.append((a, 9, b - 10, b + 14)); q = L.at(a, b); sc.add(tube([q, q + [0, 0, 17], q + [3.6, 0, 18.4]], .8, 6, bend=False), "wood", f"post{i}", "p", ink=True, boost=.08); fire(sc, q + [3.8, -.4, 12.4], 1.1, f"post{i}", lit, 24)
    L.c0, L.c1 = 0, 195; scatter(sc, L, 21, size=1.2, dens=.72, see=see); L.c0, L.c1 = in_[:2]; scatter(sc, L, 21, size=1.2, dens=.72, more=(0, 195, 0, FH), see=see)
def h01(s):
    h = 5381
    for ch in s: h = (h * 33 + ord(ch)) & 0xffffffff
    return (h % 10000) / 10000
FLOOR = {k: [(min(.85, max(.15, (.32 if i % 2 == 0 else .68) + (h01(f"{k}:x{i}") - .5) * .16)), min(.95, max(.05, .9 - i / 4 * .8 + (h01(f"{k}:y{i}") - .5) * .04))) for i in range(5)] for k in IDS}


if __name__ == "__main__":
    A = sys.argv
    TOP_ = -182
    if "world_w" in A: bands(lambda sc, ph=0: world(sc, -173, 367), 540, WH + 74, -270, "world_w", ELEV, TOP_)
    elif "world" in A: bands(lambda sc, ph=0: world(sc), 195, WH + 74, -98, "world", ELEV, TOP_)
    elif any(a.startswith("rift_") for a in A): n_ = int(next(a for a in A if a.startswith("rift_"))[5:]); OPEN[0], UP[0] = RISE[min(n_, len(RISE) - 1)]; PH[0] = n_; bands(lambda sc, ph=0: world(sc, -20, 114), 134, -20, -118, f"rift_{n_}", ELEV, -140)
    else: q = next(a for a in A if a.startswith("floor_")); bands(lambda sc, ph=0: floor_land(sc, q[6:]), 540, FH + DOWN - 2, -270, q, ELEV)
