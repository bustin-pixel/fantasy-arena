"""-- k/of <job>... : the arenas as the GAME uses them. job = <arena>:<size>:<part>   (bake.sh makes the list, pack.cjs packs the result)
size: tall (a phone), w1 w2 w3 (wider windows, short to tall). The game draws one art pixel as a whole number of screen pixels, so the field is drawn at three widths instead of being stretched.
part: base = the shut picture (or, for a solo arena, the only one) and its flames in four phases; n1..n7 w1..w7 e1..e7 = a way opening, with what stands in FRONT of somebody walking through it.
      leaves = the side ways' cover pieces by themselves, all seven steps of both, cut from pictures that are drawn already (what job() also does; for when only the cutting changed).
      trees = where something GROWS across a way it never opens: every tree there by itself, standing still and shaken three ways (RUSTLE says which rooms and ways).
out/bake/<arena>_<size>_<part>*.png and .json"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *
from arenas import ALL
from exits import G0, G1
from rooms1 import ALL1
from rooms2 import ALL2
from rooms3 import ALL3
from rooms4 import ALL4
ALL = {**ALL, **ALL1, **ALL2, **ALL3, **ALL4}; STEPS = 7; wall.__defaults__ = tuple(215 if v == 150 else v for v in wall.__defaults__); D_ = os.path.join(keng.OUT, "bake"); os.makedirs(D_, exist_ok=True)
# foot of the far wall, middle, lowest feet, rows, half the width, height of the wall's openings, how far the sides stand out from a phone's
WIDE = dict(sealed_vault=122, wilds4=122)   # how far right of its middle a far way's pictures reach (else 72): what rolls aside must not be cut off at the edge (check/waycut.cjs)
SIZE = dict(tall=(136, 380, 661, 760, 215, 1.0, 0), w1=(60, 304, 585, 635, 700, .60, 0), w2=(66, 366, 712, 752, 800, .73, 45), w3=(80, 455, 887, 938, 960, .915, 105))
LINTEL = dict(bonefields=(52, 52), shadow_pit=(52, 36), bonefields3=(50, 43), bonefields4=(49, 28), wilds3=(49, 34), wilds4=(45, 38), deep_forge2=(51, 33))   # nothing shows over the top of a gate that stands against the sky


# ways that are trees, not gates: whoever comes through pushes between them. Rows (a phone's) of the side trees that can move: the Wilds' wolves jump out anywhere along them
RUSTLE = dict(wilds=("nwe", 165, 415), wilds2=("nwe", 165, 415), overgrowth=("we", 285, 415), overgrowth3=("we", 285, 415))


def shake(g, ph):
    """one tree (its parts, stem first) pushed about: ph 1 leans one way, 2 the other, 3 every layer turned; what it stands on stays put. Brambles only lean, every cane with its thorns"""
    V0 = np.vstack([p["V0"] for p in g["parts"]]); z0, h = V0[:, 2].min(), max(np.ptp(V0[:, 2]), 1); s = 1 if h1(g["n"] * 2.7) > .5 else -1; lean = (0, 1, -1, .25)[ph] * s * g["amp"]; cane = 0
    for i, p in enumerate(g["parts"]):
        V = p["V0"].copy(); cane += p["name"] != "th"
        if g["way"]: i = cane
        if ph:
            c = V[:, :2].mean(0); a = math.radians((0, 9, -9, 20)[ph] * (1 if i % 2 else -1)) if p["name"] != "stem" and not g["way"] else 0; d = V[:, :2] - c; V[:, 0] = c[0] + d[:, 0] * math.cos(a) - d[:, 1] * math.sin(a); V[:, 1] = c[1] + d[:, 0] * math.sin(a) + d[:, 1] * math.cos(a)
            u = np.clip((V[:, 2] - z0) / h, 0, 1); V[:, 0] += lean * u ** 1.3 + (0 if p["name"] == "stem" else (1 if (i + ph) % 2 else -1) * .8 * u ** .5); V[:, 2] -= (0, .3, .3, 1.0)[ph] * u
        p["V"] = V
def trees(nm, size):
    ways, r0, r1 = RUSTLE[nm]; sc = scene(nm); cw = 181 + F.dx; G = {}; stems = 0
    for i, p in enumerate(sc.parts):
        k = p["grp"]; stems += p["name"] == "stem"
        k = k[:-1] if k.startswith("way") else k + f"/{stems}"                                         # a tree on either side can carry the same number; the brambles from both ends are one thicket
        if k.startswith(("pine", "bush")) or (nm == "overgrowth" and k.startswith("way")): p["V0"] = p["V"]; G.setdefault(k, dict(parts=[], ids=[], way=k.startswith("way")))["parts"].append(p); G[k]["ids"].append(i)
    T = []
    for n, (k, g) in enumerate(G.items()):
        V = np.vstack([p["V0"] for p in g["parts"]]); b = g["parts"][0]["V0"]; low = b[b[:, 2] < b[:, 2].min() + 1]; x, y = low[:, :2].mean(0); row = F.foot - (y * SE + V[:, 2].min() * CE)
        if g["way"]: x, row = V[:, 0].mean(), M(336)                                                 # brambles run along the whole way: cut into strips below
        north = "n" in ways and abs(x) < 66 and F.foot - 62 < row < F.foot + 3 and V[:, 2].min() < 4; side = abs(abs(x) - cw) < 30 and M(r0) < row < M(r1)
        if north or side: g.update(n=n, amp=2.0 if g["way"] else 3.3 if k.startswith("pine") else 2.4, x=float(x), row=float(row), at="n" if north else "w" if x < 0 else "e"); T.append(g)
    T.sort(key=lambda g: g["row"]); full = sc.parts; sheet = []; out = []; clear = {}; amiss = 0

    def look(parts, box):
        """a picture of some of the room only, in the shadows of all of it"""
        cls = type(sc); sc.parts = full; cls.build(sc); shade = sc.stree, sc.btree; sc.parts = parts; cls.build(sc); sc.stree, sc.btree = shade; sc.build = lambda: None
        try: return shot(sc, *box)
        finally: del sc.build
    def tile(img, on, box):
        if not on.any(): return None
        ys, xs = np.nonzero(on); a, b, c, e = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1; q = img[b:e, a:c].copy(); q[~on[b:e, a:c]] = 0; sheet.append(q); return [int(a + box[0] + F.half), int(b + box[1]), int(c - a), int(e - b), len(sheet) - 1]
    for d in ways:
        # Every tree is a picture of its own, WHOLE, with the black line round it: that line lies on what is behind the tree, so it stood still while the leaves moved (the user, 2026-12-27).
        mine = [g for g in T if g["at"] == d]; gone = {i for g in mine for i in g["ids"]}; room = [p for i, p in enumerate(full) if i not in gone]; stood = np.zeros((F.rows, 2 * F.half), bool); stand = []
        for g in mine:
            body = []; g["still"] = None; deep = []
            for ph in range(4):
                shake(g, ph); V = np.vstack([p["V"] for p in g["parts"]]); c, r = V[:, 0], F.foot - (V[:, 1] * SE + V[:, 2] * CE)
                box = max(-F.half, math.floor(c.min()) - 4), max(0, math.floor(r.min()) - 4), min(F.half, math.ceil(c.max()) + 4), min(F.rows, math.ceil(r.max()) + 4)
                if box[2] - box[0] < 2 or box[3] - box[1] < 2: body.append(None); continue
                img = look(room + g["parts"], box); n = len(room); own = sc.idx[0] >= n; dp = sc.depth_px; ring = np.zeros_like(own); inks = np.array([p["ink"] for p in sc.parts])[np.maximum(sc.idx[0], 0)]
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    sh = lambda A, f: np.pad(A, 1, constant_values=f)[1 + dy:A.shape[0] + 1 + dy, 1 + dx:A.shape[1] + 1 + dx]
                    ring |= sh(own & inks, False) & (sh(dp, -1e9) > dp + .3)
                on = (own | (ring & sc.ink_px))[2:-2]; body.append((img, on, box))
                if g["way"] or ph == 0 and on.any():
                    near = np.where(own, dp, -1e9)
                    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): near = np.maximum(near, np.where(own, -1e9, sh(np.where(own, dp, -1e9), -1e9)))
                    deep.append(near[2:-2])
                    if ph == 0: q = stood[box[1]:box[3], box[0] + F.half:box[2] + F.half]; q |= on; g["still"] = deep[0]
            shake(g, 0)
            if g["still"] is not None: g.update(body=body, deep=deep); stand.append(g)
        # Brambles run ALONG a way, from tree to tree, and somebody wades through the middle of them: strips, each with its own place on the floor. As one piece they
        # were painted over the tree they grow behind as soon as anybody came (the user, 2026-12-27). A tree further off that bulges out over a strip keeps hiding it.
        for g in [g for g in stand if g["way"]]:
            stand.remove(g); wood = [t for t in stand if not t["way"]]; e = [M(r) for r in range(G0 - 12, G1 + 21, 8)]; e[0], e[-1] = -1e9, 1e9
            floor = [F.foot - ((F.foot - np.arange(b[1], b[3])[:, None] - .5) * SE - z * CE) * SE for (_, _, b), z in zip(g["body"], g["deep"])]
            for lo, hi in zip(e, e[1:]):
                strip = [(im, on & (f >= lo) & (f < hi), b) for (im, on, b), f in zip(g["body"], floor)]; has = [ph for ph in range(4) if strip[ph][1].any()]
                if not has: continue
                on = strip[has[0]][1]; row = float(floor[has[0]][on].mean()); x = float(np.nonzero(on)[1].mean() + strip[has[0]][2][0]) + .5
                for (im, on, b), z in zip(strip, g["deep"]):
                    for t in wood:
                        if t["row"] >= row: continue
                        c = t["body"][0][2]; x0, y0, x1, y1 = max(b[0], c[0]), max(b[1], c[1]), min(b[2], c[2]), min(b[3], c[3])
                        if x0 >= x1 or y0 >= y1: continue
                        mine_ = np.s_[y0 - b[1]:y1 - b[1], x0 - b[0]:x1 - b[0]]; his = np.s_[y0 - c[1]:y1 - c[1], x0 - c[0]:x1 - c[0]]; on[mine_] &= ~(t["body"][0][1][his] & (t["still"][his] > z[mine_]))
                if any(on.any() for _, on, _ in strip): stand.append(dict(way=True, x=x, row=row, at=d, body=strip, still=g["deep"][0], of=d))
        # who is drawn first: by how deep they stand where they overlap, not by the row
        Z = np.full((len(stand), F.rows, 2 * F.half), -1e9)
        for j, g in enumerate(stand): im, on, b = g["body"][0]; q = Z[j, b[1]:b[3], b[0] + F.half:b[2] + F.half]; q[on] = g["still"][on]
        over = lambda j, m: int(np.sum((Z[j] > -1e8) & (Z[m] > -1e8) & (Z[j] > Z[m]))) - int(np.sum((Z[j] > -1e8) & (Z[m] > -1e8) & (Z[m] > Z[j])))
        left = list(range(len(stand))); order = []; far = [[max(0, over(j, m)) if m != j else 0 for m in left] for j in left]
        while left: j = min(left, key=lambda j: (sum(far[j][m] for m in left), j)); order.append(j); left.remove(j)
        stand = [stand[j] for j in order]; Z = Z[order]
        ys, xs = np.nonzero(stood); box = int(xs.min()) - F.half, int(ys.min()), int(xs.max()) + 1 - F.half, int(ys.max()) + 1; img = look(room, box); clear[d] = tile(img, stood[box[1]:box[3], box[0] + F.half:box[2] + F.half], box)     # the room without them, where they stand
        # put together again it must be the room as it was
        sc.parts = full; B0 = [g["body"][0][2] for g in stand]; big = min(b[0] for b in B0), min(b[1] for b in B0), max(b[2] for b in B0), max(b[3] for b in B0); was = shot(sc, *big); now = was.copy(); q = now[box[1] - big[1]:box[3] - big[1], box[0] - big[0]:box[2] - big[0]]; ok = stood[box[1]:box[3], box[0] + F.half:box[2] + F.half]; q[ok] = img[ok]
        # (two that grow into each other: standing still, each leaves the other what is his)
        for j, g in enumerate(stand):
            im, on, b = g["body"][0]; win = np.s_[b[1]:b[3], b[0] + F.half:b[2] + F.half]; on = on & ~(Z[:j][(slice(None),) + win] > g["still"] + .01).any(0); g["body"][0] = im, on, b; q = now[b[1] - big[1]:b[3] - big[1], b[0] - big[0]:b[2] - big[0]]; q[on] = im[on]
            out.append(dict(x=round(g["x"] + F.half, 1), row=round(g["row"], 1), at=d, body=[t and tile(*t) for t in g["body"]]))
            if "of" in g: out[-1]["as"] = g["of"]
        amiss += int((now != was).any(-1).sum()); print("way", d, len(mine), "trees,", int((now != was).any(-1).sum()), "of", int(stood.sum()), "pixels not as they were", flush=True)
    sc.parts = full; W = max(q.shape[1] for q in sheet); H = sum(q.shape[0] for q in sheet); im = np.zeros((H, W, 4), sheet[0].dtype); y = 0; ys = []
    for q in sheet: im[y:y + q.shape[0], :q.shape[1]] = q; ys.append(y); y += q.shape[0]
    for d in {t["as"] for t in out if "as" in t}:                                                       # the strips move as one: as the middle one does
        S = [i for i, t in enumerate(out) if t.get("as") == d]; lead = min((i for i in S if out[i]["body"][0]), key=lambda i: abs(out[i]["row"] - M(336)))
        for i in S: out[i]["as"] = lead
    for q in [q for t in out for q in t["body"]] + list(clear.values()):
        if q: q[4] = ys[q[4]]
    return im, out, clear


def setup(size): F.foot, F.mid, F.low, F.rows, F.half, F.k, F.dx = SIZE[size]
def scene(name, ph=0, **op): F.open = op; F.gap = None; sys.setrecursionlimit(5000); sc = Scene(ELEV); PH[0] = ph; ALL[name](sc); return sc
def shot(sc, x0, y0, x1, y1):
    img = sc.render(x0, y0 - 2, x1, y1 + 2)[2:-2]
    for a, x, y, pal in getattr(sc, "stamps", []): stamp(img, a, x - x0, y - y0, pal)
    return img
def depth(sc):
    dp = sc.depth_px[2:-2].copy(); hol = [i for i, p in enumerate(sc.parts) if p["grp"] in getattr(sc, "hollow", ())]
    if hol: dp[np.isin(sc.idx[0][2:-2], hol) & (sc.idx[1][2:-2] == MI["hole"])] = -1e9
    return dp
# what bars a side way or stands beside it: leaves, posts, walls, ribs, boulders, chains, palings
BARS = re.compile(r"^(leaf|side|jamb|rib|bd|brch|pale|rail|pre$|pfe)")
def sides(sc, x0, y0, x1, y1):
    """-> two masks: what stands in FRONT of somebody walking through a side way (the leaf that swung towards us, the near post and wall), and the far leaf, in front of whoever is behind that one"""
    dp = depth(sc); own = sc.idx[0][2:-2]; Yy, Xx = np.mgrid[y0:y1, x0:x1] + .5; row = (M(300) + M(372)) / 2 + 5; walk = (F.foot - row) / SE
    z = dp * SE + (F.foot - Yy) * CE; gy = (F.foot - Yy) * SE - dp * CE; grp = lambda ok: np.isin(own, [i for i, p in enumerate(sc.parts) if ok(p["grp"])])        # how high a pixel is, and how far back it stands
    up = z > 1.5; return up & (gy < walk - 1) & grp(BARS.match), up & (gy >= walk - 1) & grp(lambda g: g.startswith("leaf"))
def box_of(d): sd = -1 if d == "w" else 1; cw = 181 + F.dx; a, b = sorted((sd * (cw - 92), sd * min(F.half, cw + 70))); return a, int(M(300)) - 76, b, int(M(372)) + 40
def unpng(path):
    """reads back what png() wrote (RGBA, no filters)"""
    import struct, zlib
    b = open(path, "rb").read(); p = 8; body = b""
    while p < len(b):
        n = struct.unpack(">I", b[p:p + 4])[0]; t = b[p + 4:p + 8]
        if t == b"IHDR": w, h = struct.unpack(">II", b[p + 8:p + 16])
        if t == b"IDAT": body += b[p + 8:p + 8 + n]
        p += 12 + n
    r = np.frombuffer(zlib.decompress(body), np.uint8).reshape(h, w * 4 + 1); assert not r[:, 0].any(), path; return r[:, 1:].reshape(h, w, 4).copy()
def cut(img, on): c = img.copy(); c[~on] = 0; return c
def leaves(nm, name, size):
    for s in range(1, STEPS + 1):
        sc = scene(nm, 0, w=s / STEPS, e=s / STEPS); sc.parts = [p for p in sc.parts if BARS.match(p["grp"])]
        for d in "we":
            out = os.path.join(D_, f"{name}_{size}_{d}{s}"); b = box_of(d); sc.render(b[0], b[1] - 2, b[2], b[3] + 2); near, far = sides(sc, *b); img = unpng(out + ".png"); old = unpng(out + "_c.png")[..., 3] > 0
            png(out + "_c.png", cut(img, near | old)); png(out + "_b.png", cut(img, far))


def fires(sc):
    """boxes round everything that burns, those that touch made one: columns and rows"""
    B = []
    for p in sc.parts:
        if p["name"] not in ("flame", "kflame"): continue
        V = p["V"]; c, r = V[:, 0], sc.R0 - (V[:, 1] * sc.se + V[:, 2] * sc.ce); b = [int(math.floor(c.min())) - 4, int(math.floor(r.min())) - 6, int(math.ceil(c.max())) + 4, int(math.ceil(r.max())) + 4]
        if b[2] <= -F.half or b[0] >= F.half or b[3] <= 0 or b[1] >= F.rows: continue
        B.append(b)
    while True:
        for i in range(len(B)):
            j = next((j for j in range(i + 1, len(B)) if B[i][0] < B[j][2] and B[j][0] < B[i][2] and B[i][1] < B[j][3] and B[j][1] < B[i][3]), None)
            if j is not None: a, b = B[i], B.pop(j); B[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; break
        else: return [[max(b[0], -F.half), max(b[1], 0), min(b[2], F.half), min(b[3], F.rows)] for b in B]


def job(name, size, part):
    setup(size); F.ways = not name.startswith("solo_"); nm = name.replace("solo_", ""); out = os.path.join(D_, f"{name}_{size}_{part}"); nx = -34 if nm == "deep_forge" else 0; y0_ = -34 if nm == "overgrowth" else 0
    meta = dict(half=F.half, rows=F.rows, foot=F.foot, nx=nx, cw=181 + F.dx, g0=round(M(300)), g1=round(M(372)), y0=y0_, dx=F.dx)
    if part == "trees": im, meta["trees"], meta["clear"] = trees(nm, size); png(out + ".png", im)
    elif part == "leaves": leaves(nm, name, size)
    elif part == "base":
        sc = scene(nm); n = max(1, round(F.rows / 190)); png(out + ".png", np.vstack([shot(sc, -F.half, F.rows * i // n, F.half, F.rows * (i + 1) // n) for i in range(n)])); fl = fires(sc); meta["flames"] = [[b[0] + F.half, b[1], b[2] - b[0], b[3] - b[1]] for b in fl]
        for ph in range(1, 4):
            if fl: sc = scene(nm, ph)
            for i, b in enumerate(fl): png(f"{out}_f{i}_{ph}.png", shot(sc, *b))
    else:
        d, t = part[0], int(part[1:]) / STEPS; cw = 181 + F.dx
        if d == "n": x0, y0, x1, y1 = nx - 72, max(0, F.foot - 92), nx + WIDE.get(nm, 72), min(F.foot + 62, F.rows)
        else: x0, y0, x1, y1 = box_of(d)
        sc = scene(nm, 0, **{d: t}); img = shot(sc, x0, y0, x1, y1); dp = depth(sc); png(out + ".png", img); H, W = dp.shape; Yy, Xx = np.mgrid[y0:y1, x0:x1] + .5; slope = getattr(sc, "slope", 0)
        if d == "n":                                                                        # somebody 20 behind the wall's face
            gy = y0_ + 20; z = -slope * (gy - y0_); row = F.foot - (gy * SE + z * CE); h = row - Yy; dd = np.where(h >= 0, -gy * CE + (z + h / CE) * SE, -(gy + h / SE) * CE + z * SE); cov = (dp > dd + 1.5) & (np.abs(Xx - nx) < 46)
            if nm in LINTEL: a, b = LINTEL[nm]; cov |= (Yy < F.foot - (b + (a - b) * np.clip((F.k - .6) / .4, 0, 1))) & (np.abs(Xx - nx) < 46)
            if nm == "overgrowth":                                                          # the hollow trunk bends back to either side of its opening: whoever was inside stood out on the bark, black
                bark = [i for i, p in enumerate(sc.parts) if p["grp"] in ("trunk080", "trunk0_80")]; heart = next(p["V"][:, 1].mean() for p in sc.parts if p["grp"] == "trunk080" and p["name"] == "t")
                roots = [i for i, p in enumerate(sc.parts) if p["grp"].startswith("root")]
                cov |= (np.isin(sc.idx[0][2:-2], bark) & ((F.foot - Yy) * SE - dp * CE < heart) | np.isin(sc.idx[0][2:-2], roots)) & (h > 0) & (np.abs(Xx - nx) < 46)     # (its front half: through the opening one sees the back one)
            meta["rise"] = round(float(SE - slope * CE), 4)
        else:
            row = (M(300) + M(372)) / 2 + 5; gy = (F.foot - row) / SE; h = row - Yy; dd = -gy * CE + np.maximum(h, 0) / CE * SE; cov = (dp > dd + 1.5) & (h > 4); near, far = sides(sc, x0, y0, x1, y1); cov |= near; png(out + "_b.png", cut(img, far))
        png(out + "_c.png", cut(img, cov)); meta["box"] = [x0 + F.half, y0, x1 - x0, y1 - y0]
    json.dump(meta, open(out + ".json", "w"))


A = sys.argv[sys.argv.index("--") + 1:]; k, of = map(int, A[0].split("/")); L = open(A[1][1:]).read().split() if A[1][0] == "=" else A[1:]
import time, ctypes
try: ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)                   # whoever is using the computer goes first
except Exception: pass
for i, j in enumerate([j for j in L if j != "again"]):
    if i % of != k: continue
    n, s, p = j.split(":")
    if os.path.exists(os.path.join(D_, f"{n}_{s}_{p}.json")) and "again" not in A: continue
    t = time.time()
    try: job(n, s, p); print("DONE", j, round(time.time() - t, 1), flush=True)
    except Exception as e: import traceback; traceback.print_exc(); print("FAIL", j, repr(e), flush=True)
