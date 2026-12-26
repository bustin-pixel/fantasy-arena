"""An open Compendium book, three ways, 195 wide. The words and creatures are laid over it by books.js. MOCKUP.
RUN  bash keep.sh tome great | held | grip | codex [save as] [~flame]
great: on a lectern, one page filling the phone.  held: the Archivist lifts it, two pages side by side.  grip: he lifts it, one page filling the phone.  codex: black pages hung on chains, one above the other."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archivist
from archivist import *
W, H, X0 = 195, 422, -98
mats({
    "parch":  ("1a100a 422c1c 6e5133 957749 ad8f62 c3a676", None),
    "vellum": ("040407 09090e 101018 181822 1f1f2b 2d2d3c", None),
    "blackl": ("07070a 101016 1b1b23 2b2b35 444450 6d6d78", "07070b 0e1017 181c27 262d3b 3e485a 65718a"),
}, ("parch", "vellum"))
BK = "depths"


def flatly(sc, x0, x1, r0, r1, y, mat, name, fn, grp="book", ink=False):
    """a board facing us, painted by its own columns and rows of the picture"""
    z = lambda r: (sc.R0 - r - y * sc.se) / sc.ce
    def pt(R, N, P): return fn(np.floor(P[:, 0]), np.floor(sc.R0 - (P[:, 1] * sc.se + P[:, 2] * sc.ce)))
    sc.add(([(x0, y, z(r1)), (x1, y, z(r1)), (x1, y, z(r0)), (x0, y, z(r0))], [(0, 1, 2), (0, 2, 3)]), mat, grp, name, False, pt, cast=False, ink=ink)


def leaf(sc, x0, x1, r0, r1, y, gut, mat="parch", seed=1.0, name="leaf", shade=()):
    """one page (black ones are cut straight). gut: the side the spine is on (l r t b). shade: rounded shadows lying on it, (column, row, half width, half height)"""
    dark = mat == "vellum"
    def fn(c, r):
        n = lambda u, s: np.zeros(len(u)) if dark else np.floor(vnoise(u / 6.0, u * 0, seed + s) * 2.6 + vnoise(u / 2.3, u * 0, seed + s + 4) * 1.5 - .9)
        far = np.full(len(c), 99.0); L = dict(l=c - x0 - n(r, 1), r=x1 - 1 - c - n(r, 2), t=r - r0 - n(c, 3), b=r1 - 1 - r - n(c, 5)); g = {**dict(l=c - x0, r=x1 - 1 - c, t=r - r0, b=r1 - 1 - r)}[gut]
        e = np.minimum.reduce([v for k, v in L.items() if k != gut]); b = bay(c, r)
        v = 4.03 - 2.9 * np.exp(-g / 3.4) - 1.0 * np.exp(-g / 11.0)
        v = v - 1.2 * np.exp(-np.maximum(e, 0) / 3.2)
        st = vnoise(c / 21.0, r / 17.0, seed + 11) * .65 + vnoise(c / 7.0, r / 6.0, seed + 23) * .35; rim = np.exp(-np.maximum(e, 0) / 26.0)
        v = v - np.where(st + rim * .22 > .70, .5, 0) - np.where(st + rim * .22 > .79, .5, 0)
        ring_ = np.abs(np.hypot(c - (x0 + (x1 - x0) * (.72 if gut == "l" else .3)), (r - (r0 + (r1 - r0) * .80)) * 1.04) - 13); v = v - np.where((ring_ < .9) & (vnoise(c / 4.0, r / 4.0, seed) > .34) & (not dark), .7, 0)
        for cx, cy, hw, hh in shade: d = np.hypot((c - cx) / hw, (r - cy) / hh); v = v - np.where(d < 1, 1.6, np.where(d < 1.35, .8, 0))
        v = np.where(v > 3.90, 4.03, v); t = np.floor(np.clip(v, 0, 5) + b); fox = h1(c * 3.31 + r * 7.77 + seed) > .9962; t = np.where(fox, t - 1, t)
        t = np.where(e < 2, np.minimum(t, 3), t); t = np.where(e < 1, 2, t); t = np.where(e < 0, np.where(np.mod(c + r, 3) < 1, 1, 0), t)
        m = np.full(len(c), MI[mat]); a = tone(t)
        if dark: gl = (e >= 0) & (e < 1); m = np.where(gl, MI["gold"], m); a = np.where(gl, .0, a)                      # its edges are gilt
        return dict(mat=m, add=a)
    flatly(sc, x0, x1, r0, r1, y, mat, name, fn)


def block(sc, x0, x1, r0, r1, y, side, mat="parch", name="block"):
    """the thickness of the leaves under the open one"""
    def fn(c, r):
        d = {"l": c - x0, "r": x1 - 1 - c, "b": r1 - 1 - r, "t": r - r0}[side]; t = np.where(np.mod(d, 2) < 1, 1, 3) - (h1(np.floor((r if side in "lr" else c) / 9) + d * 3.7) > .7)
        return dict(mat=np.full(len(c), MI[mat]), add=tone(np.maximum(t, 0)))
    flatly(sc, x0, x1, r0, r1, y, mat, name, fn)


def board(sc, x0, x1, r0, r1, y, lea, acc, name="cover", fit="gold", corners=()):
    """the cover the book lies open on, with a gilt line and metal corners"""
    z = lambda r: (sc.R0 - r - y * sc.se) / sc.ce; wl = worn_leather(3.0, .08)
    def face(R, N, P):
        d = np.minimum(np.minimum(R[:, 0] - x0, x1 - R[:, 0]), np.minimum(R[:, 2] - z(r1), z(r0) - R[:, 2]) * sc.ce); fr = (d > 2.0) & (d < 3.0); return dict(mat=np.where(fr, MI[acc], MI[lea]), add=np.where(fr, 0, wl(R, N, P)) + np.where(d < 1.1, .12, 0))
    sc.add(box(x0, x1, y, y + 4, z(r1), z(r0)), lea, "book", name, False, face, ink=True, boost=.08, line=.5)
    for cx, cr in corners:
        sx = -1 if cx > 0 else 1; sr = 1 if cr < (r0 + r1) / 2 else -1; q = [(cx, z(cr)), (cx + sx * 13, z(cr)), (cx + sx * 8, z(cr + sr * 8)), (cx, z(cr + sr * 13))]; V, F = slab(q, 1.4)
        sc.add(([(a, y - 1.0 + b, c) for a, b, c in V], F), fit, "book", f"cn{cx}{cr}", False, lambda R, N, P: dict(add=np.where(h1(np.floor(R[:, 0]) * 3 + np.floor(R[:, 2]) * 7) > .8, .1, -.04)), ink=True, line=.4, boost=.05); sc.add(ball(cx + sx * 4.2, y - 2, z(cr + sr * 4.2), 1.5, 1.2, 1.5, U=8, Vn=6), fit, "book", f"cs{cx}{cr}", True, line=.3, boost=.2)


def ribbon(sc, x, r0, r1, y, name="ribbon", mat="velvet"):
    z = lambda r: (sc.R0 - r - y * sc.se) / sc.ce; V, F = [], []; n = 20
    for i in range(n + 1): t = i / n; cx = x + math.sin(t * 5.2) * 1.8; V += [(cx - 1.6, y - .6 * math.sin(t * 9), z(r0 + (r1 - r0) * t - (0 if i < n else 3))), (cx + .1, y - .8 * math.sin(t * 9), z(r0 + (r1 - r0) * t - (0 if i < n else 0) + (3 if i == n else 0) - (3 if i == n else 0))), (cx + 1.8, y - .6 * math.sin(t * 9), z(r0 + (r1 - r0) * t - (0 if i < n else 3)))]
    for i in range(n):
        for k in range(2): a = i * 3 + k; F += [(a, a + 1, a + 4), (a, a + 4, a + 3)]
    sc.add((V, F), mat, name, name, False, lambda R, N, P: dict(add=np.where(vnoise(R[:, 2] / 9.0, R[:, 2] * 0, 3) > .62, .12, np.where(vnoise(R[:, 2] / 9.0, R[:, 2] * 0, 3) < .36, -.12, 0))), ink=True, boost=.0)


# ------------------------------------------------------------ 1  one great page ---
def great(sc, ph=0):
    sc.R0 = 123; sc.amb, sc.key_i = .10, .10; rooms.PH = ph; archive(sc, ph); y = -24; z = lambda r, y=y: (sc.R0 - r - y * sc.se) / sc.ce
    # the lectern: a carved beam on top with the lights on it, boards behind the book, a lip that keeps it from sliding
    sc.add(box(-99, 99, y + 5, y + 9, z(440), z(44)), "wood2", "lectern", "back", False, planks(13, "x", "z", 7, 1, "wood2", 80, False), boost=-.06)
    sc.add(box(-99, 99, y - 6, y + 10, z(47), z(38)), "wood", "beam", "beam", False, planks(20, "z", "x", 4, .9, "wood", 74, False), ink=True, boost=.03, line=.5)
    sc.add(tube([(-99, y - 7, z(45)), (99, y - 7, z(45))], 1.3, 8, bend=False), "wood", "beam", "bead", ink=True, boost=.08, line=.4)
    for x in range(-88, 99, 22): sc.add(ball(x, y - 7, z(41), 1.6, 1.0, 1.6, U=8, Vn=6), "brass", "beam", f"nail{x}", True, ink=True, boost=.1, line=.3)
    top = z(38, y)
    for x, d, h_ in ((-88, -1, 15), (-80, -4, 9), (-72, 0, 20)): candle(sc, x, y + d, top, h_, "cl")
    skull(sc, -52, y + 1, top, 1.0, "sk"); bottle(sc, 30, y, top, "hex", 9, 4.0, "ink"); books(sc, 3, y + 4, top, 3)
    q0, q1 = v3(31, y - 1, top + 6), v3(44, y + 3, top + 25); sc.add(tube([q0, q1], .6, 6, bend=False), "bone", "quill", "shaft", True, ink=True, boost=.1); V, F = [], []; u = unit(q1 - q0); L = np.linalg.norm(q1 - q0); side = unit(np.cross(u, sc.VIEW))
    for i in range(9): t = .36 + .66 * i / 8; w = 3.4 * math.sin(math.pi * min(max((i + .4) / 8.6, 0), 1)) ** .7; c = q0 + u * L * t; V += [tuple(c - side * w), tuple(c + side * w * .8)]
    for i in range(8): F += [(i * 2, i * 2 + 1, i * 2 + 3), (i * 2, i * 2 + 3, i * 2 + 2)]
    sc.add((V, F), "scarlet", "quill", "vane", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor((R[:, 0] + R[:, 2]) * 1.1), 3) == 0, -.12, .08)), ink=True, boost=.12)
    # the book: we stand over its right hand page; the left one runs off the picture
    board(sc, -130, 96, 50, 390, y, f"lea_{BK}", f"acc_{BK}", corners=((96, 50), (96, 390)))
    block(sc, -130, 92, 54, 387, y - 1.2, "r", name="blk"); block(sc, -130, 89, 380, 387, y - 1.3, "b", name="blkb")
    leaf(sc, -130, -86, 54, 382, y - 2, "r", seed=9, name="left"); leaf(sc, -86, 90, 54, 382, y - 2.1, "l", seed=2, name="right")
    ribbon(sc, -76, 50, 404, y - 3)
    lip = lambda R, N, P: dict(add=np.where((np.mod(R[:, 0] + 110, 22) < 2.0) & (np.abs(R[:, 2] - z(407)) < 1.0), .34, 0))
    sc.add(box(-99, 99, y - 12, y + 6, z(440), z(396)), "wood", "lip", "lip", False, planks(30, "z", "x", 9, .9, "wood", 90, False), ink=True, boost=-.02, line=.5); sc.add(tube([(-99, y - 12, z(397)), (99, y - 12, z(397))], 1.8, 8, bend=False), "wood", "lip", "lipb", ink=True, boost=.10, line=.4)
    sc.lamp((-80, y - 16, top + 26), .95, 40); sc.lamp((20, y - 30, top + 20), .46, 44, True, False); sc.lamp((0, y - 80, z(400)), .5, 90, True, False); sc.lamp((60, y - 60, z(120)), .34, 90, True, False); sc.lamp((60, y - 60, z(300)), .34, 90, True, False)
    sc.lamp((0, 34, 80), .55, 40, False, False); sc.lamp((-30, 22, 60), .30, 40, False, False); sc.lamp((30, 22, 60), .30, 40, False, False)


# ------------------------------------------------------------ 2  in his hands ---
UP = 18                                                                                    # rows the room moves up, to leave more of the phone to the page
def held(sc, ph=0, one=False):
    sc.R0 = 123 - UP; sc.amb, sc.key_i = .085, .07; rooms.PH = ph; sky = archivist.night; archivist.night = lambda s, y, moon, hills, **k: sky(s, y, moon=(moon[0], moon[1] - UP, moon[2]), hills=tuple((a - UP, b, c) for a, b, c in hills), **k); archive(sc, ph); archivist.night = sky; up = 13.0; y = -34; z = lambda r, y=y: (sc.R0 - r - y * sc.se) / sc.ce
    t = Scene(); keeper(t)                                                                     # him, without his writing things, risen from his seat
    for p in t.parts:
        if p["grp"] == "keeper" and not p["name"].startswith("sleeve"): R0 = p["R"]; p["V"] = p["V"] + v3(0, 0, up); p["R"] = R0; sc.parts.append(p)
    for p, i, r, w, s in t.lamps: sc.lamp(p + v3(0, -4, up), i * 1.15, r + 4, w, s)
    # the desk under it all
    sc.add(box(-99, 99, -30, 16, -4, 0), "wood", "desk", "desk", False, planks(11, "y", "x", 4, 1, "wood", 74), ink=True); sc.add(box(-99, 99, -30, -28, z(440), -4), "wood2", "front", "front", False, planks(11, "x", "z", 11, .9, "wood2", 60, False), boost=.02)
    sc.add(box(-99, 99, -40, -28, z(440), z(398)), "wood", "lip", "lip", False, planks(30, "z", "x", 9, .9, "wood", 90, False), ink=True, boost=-.02, line=.5); sc.add(tube([(-99, -40, z(399)), (99, -40, z(399))], 1.8, 8, bend=False), "wood", "lip", "lipb", ink=True, boost=.10, line=.4)
    # the book, open to us
    T, B = 92 - UP, 392; L_ = -130 if one else -95.5; board(sc, L_, 95.5, T, B, y, f"lea_{BK}", f"acc_{BK}", corners=((95.5, T), (95.5, B)) if one else ((-95.5, T), (95.5, T), (-95.5, B), (95.5, B)))
    if not one: block(sc, -92, -60, T + 4, B - 3, y - 1.2, "l", name="bl")
    block(sc, 60, 92, T + 4, B - 3, y - 1.2, "r", name="br"); block(sc, -130 if one else -89, 89, B - 10, B - 3, y - 1.3, "b", name="bb")
    sh = [(s * (62 + (i - 1.5) * 6.2) + 1.5, T + 14, 3.2, 5) for s in (-1, 1) for i in range(4)]
    m = -86 if one else 0; leaf(sc, -130 if one else -90, m, T + 4, B - 7, y - 2, "r", seed=9, name="left", shade=sh); leaf(sc, m, 90, T + 4, B - 7, y - 2.1, "l", seed=2, name="right", shade=sh)
    if one: ribbon(sc, -76, T, B + 12, y - 3)
    else: ribbon(sc, 26, B - 5, B + 14, y - 3)                                                # only its tail shows: nothing may cross a picture on the fold
    # his arms come round, and his fingers over its top edge
    robe = lambda s=0: (lambda R, N, P: dict(add=cloth(0, 8, .11, s)(R, N, P)["add"] + grime(.09, 2.4, .88, s + 3)(R, N, P)["add"]))
    for s in (-1, 1):
        Hn = v3(s * 62, y + 7, z(T - 2, y + 7)); S = v3(s * 21, 10, 36 + up); E = v3(s * 53, 2, z(T - 14, 2)); sc.add(tube([S, S * .5 + E * .5 + v3(0, 0, 3), E, Hn * .8 + E * .2 + v3(s * 2, 0, 2)], lambda t: 9.0 - 1.6 * t + 1.5 * max(t - .6, 0), 14), "cloak", "arms", f"sleeve{s}", True, robe(9 + s), ink=True, line=1.2, boost=.05)
        sc.add(ball(Hn[0], Hn[1] - 1, Hn[2] + 1.5, 11.5, 4, 3.4, U=18, Vn=10), "bone", f"hand{s}", "palm", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 200), 6) < 1, -.22, 0)), ink=True, boost=.0)
        for i in range(4):
            x = s * (62 + (i - 1.5) * 6.2); L = (12.5, 14.5, 14, 11)[i if s > 0 else i]; a = v3(x, y + 4, z(T - 5, y + 4)); b = v3(x + s * .2, y - 4.6, z(T - 2.5, y - 4.6)); c = v3(x + s * .5, y - 6, z(T + 4, y - 6)); d = v3(x + s * .7, y - 3.6, z(T + L, y - 3.6))
            for k, (p, q, r_) in enumerate(((a, b, 1.75), (b, c, 1.65), (c, d, 1.4))): sc.add(tube([p, q], lambda t, r_=r_: r_ * (1.0 - .22 * math.sin(math.pi * t)), 8, bend=False), "bone", f"f{s}{i}", f"ph{k}", True, ink=True, line=.3, boost=.10)
            for p in (b, c): sc.add(ball(*p, 2.0, 1.8, 1.8, U=10, Vn=8), "bone", f"f{s}{i}", f"kn{p[2]:.0f}", True, ink=True, line=.3, boost=.12)
    sc.lamp((-76, -30, 34), .70, 40); sc.lamp((74, -30, 34), .60, 40); sc.lamp((0, y - 40, z(96)), .42, 60, True, False); sc.lamp((0, y - 80, z(400)), .55, 90, True, False); sc.lamp((-60, y - 60, z(240)), .34, 90, True, False); sc.lamp((60, y - 60, z(240)), .34, 90, True, False)
    sc.lamp((0, 34, 80), .55, 40, False, False); sc.lamp((-30, 22, 60), .30, 40, False, False); sc.lamp((30, 22, 60), .30, 40, False, False)


# ------------------------------------------------------------ 3  the black codex ---
def codex(sc, ph=0):
    sc.R0 = 422; sc.amb, sc.key_i = .12, .12; rooms.PH = ph; y = -14; z = lambda r, y=y: (sc.R0 - r - y * sc.se) / sc.ce
    base = bricks(9.6, 18, seed=5)
    def wall(R, N, P): d = base(R, N, P); d["add"] = d.get("add", 0) - .06; return d
    sc.add(box(-110, 110, 0, 4, z(460, 0), z(-30, 0)), "stone", "wall", "wall", False, wall)
    # two chains from the dark above, an iron eye in each corner of the cover
    for s in (-1, 1):
        chain(sc, (s * 58, y + 3, z(-20, y + 3)), (s * 58, y + 3, z(27, y + 3)), 0, f"hc{s}", r=2.5, w=.95, mat="iron", boost=.16); sc.add(ring((s * 58, y - 1, z(28)), 3.6, 1.1, "y", 16), "iron", "eyes", f"eye{s}", True, ink=True, boost=.2)
        sc.add(box(s * 58 - 5, s * 58 + 5, y - 2, y + 2, z(38), z(30)), "iron", "book", f"tab{s}", False, ink=True, boost=.06, line=.4)
    U0, U1, D0, D1 = 30, 210, 214, 394
    board(sc, -95.5, 95.5, U0, U1, y, "blackl", f"acc_{BK}", "up", "iron", ((-95.5, U0), (95.5, U0))); board(sc, -95.5, 95.5, D0, D1, y, "blackl", f"acc_{BK}", "down", "iron", ((-95.5, D1), (95.5, D1)))
    block(sc, -92, 92, U0 + 4, U0 + 9, y - 1.2, "t", "gold", "bt"); block(sc, -92, 92, D1 - 9, D1 - 4, y - 1.2, "b", "gold", "bb")
    leaf(sc, -92, 92, U0 + 7, U1 + 1, y - 2, "b", "vellum", 9, "upper"); leaf(sc, -92, 92, D0 - 1, D1 - 7, y - 2, "t", "vellum", 2, "lower")
    # the iron rod it turns on, and the rings that bind it
    sc.add(tube([(-97, y - 1, z(212)), (97, y - 1, z(212))], 2.0, 10, bend=False), "iron", "rod", "rod", ink=True, boost=.10, line=.4)
    for x in (-72, -36, 0, 36, 72): sc.add(ring((x, y - 2, z(212)), 6.0, 1.5, "x", 18), "iron", f"rg{x}", "ring", True, ink=True, boost=.22, line=.4); sc.add(ring((x + 4, y - 2, z(212)), 6.0, 1.5, "x", 18), "iron", f"rg{x}b", "ring", True, ink=True, boost=.10, line=.4)
    # under it: a stone sill with candles burning low
    sc.add(box(-110, 110, y - 12, 2, z(460), z(404)), "stone", "sill", "sill", False, bricks(30, 33, seed=6, rough=.6), ink=True, boost=.02, line=.6)
    top = z(404, y - 6)
    for x, d, h_ in ((-91, -7, 7), (-83, -9, 4), (91, -7, 5), (84, -9, 8)): candle(sc, x, y + d, top, h_, f"c{x}")
    sc.lamp((-86, y - 26, top + 14), .9, 40); sc.lamp((86, y - 26, top + 14), .9, 40); sc.lamp((0, y - 70, z(20)), .42, 90, False, False); sc.lamp((0, y - 80, z(212)), .40, 90, True, False); sc.lamp((0, y - 60, z(410)), .36, 80, True, False)


if __name__ == "__main__":
    n = sys.argv[sys.argv.index("--") + 1]; bands(dict(great=great, held=held, codex=codex, grip=lambda sc, ph=0: held(sc, ph, True))[n], W, H, X0, n)
    json.dump({m: [["%02x%02x%02x" % tuple(c) for c in eng.COLS[MI[m], k]] for k in (0, 1)] for m in eng.NAMES if m[:4] in ("lea_", "acc_")}, open(os.path.join(OUT, "leathers.json"), "w"))
