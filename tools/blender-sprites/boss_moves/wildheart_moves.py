"""The Wildheart's big moves, at the size the dungeon meets it (scale 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P wildheart_moves.py -- [--dirs s,e] [--clips heart,raise] [--cell 168] [--out folder]
    heart  0 its hands go to its chest, 1 the bark cracks open, 2-3-4 held wide open, the golden heart bare and beating (in turn), 5 closes
    raise  0 both hands down to the floor, 1-2 its arms in the floor, straining (in turn), 3 TEARS THEM UP, arms high, 4 holds
    sap    0 drives both arms into the floor, 1-2-3 light runs up its arms to the heart (in turn), 4 pulls them out
  No rays, dust or roots are in them: the game draws that. The trunk is two halves that fit (as in its death): for `heart` they swing
  open on its spine like two doors. What is stuck in the floor is not drawn.
  wildheart_points.json: clip -> view -> frame -> heart, hand_r, hand_l, in pixels from the ground point (the middle of the hand; while a hand
  is in the floor: where that arm goes in).
-> out_rare/"""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "wildheart", "wildheart.py")
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
OUT_ = os.path.join(ME, opt("--out", "out_rare"))
os.makedirs(OUT_, exist_ok=True)
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
src = open(SRC, encoding="utf8").read().replace("\r\n", "\n")


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut('HERE = os.path.dirname(os.path.abspath(__file__))', f'HERE = {os.path.dirname(os.path.abspath(SRC))!r}')
# --- what holds the halves together when they stand open like doors: the split down its back, a dark cleft with the crack of light in it,
#     and the roots the heart hangs on
cut("BUDS = (\"stalk0\"", '''part("rift", grid(lambda u, v: (0.150 * (u - 0.5), trunk_at(180.0, lerp(0.370, 0.872, v))[1] - 0.014 - 1.6 * (0.150 * (u - 0.5)) ** 2, lerp(0.370, 0.872, v)), 6, 24), "sap1", "hollow", group="torso", center=lambda p: (p[0], 0.0, p[2]), m="B")
for k_, (x_, z0_, z1_) in enumerate(((0.030, 0.780, 0.640), (-0.036, 0.700, 0.620), (0.042, 0.560, 0.575), (-0.026, 0.470, 0.545))):
    line_ = catmull([(x_ * 0.3, trunk_at(180.0, z0_)[1] - 0.050, z0_), (x_ * 1.6, 0.060, lerp(z0_, z1_, 0.35) + 0.018), (x_ * 0.8, -0.040, lerp(z0_, z1_, 0.75) - 0.014), (x_, -0.150, z1_)], 3)
    part(f"root{k_}", sweep(line_, lambda t: 0.030 - 0.010 * t, seg=7), "rib", group="torso", center=path_center(line_), m="B")
BUDS = ("stalk0"''')
cut("        Bs[s_] = Bh\n", '''        if C.get("doors"):
            Bh = Bh @ T((sg * 0.0010 * C["doors"], HINGE, 0)) @ R4(rot("z", sg * C["doors"]) @ rot("y", sg * C["doors"] * 0.10)) @ T((0, -HINGE, 0))
        Bs[s_] = Bh
''')
cut("hc = xform(B, HEART) -", 'hc = xform(B, HEART - (0, C.get("bare", 0.0), 0)) -')
cut("(sg * (0.35 + 1.2 * sink), -1.0, 0.15)", '(sg * (0.35 + 1.2 * sink + C.get("knees", 0.0)), -1.0, 0.15)')
cut("    if not C.get(\"slivers\"):\n", '''    if not C.get("doors"):
        hide += INSIDE
    if not C.get("slivers"):
''')
cut("    return dict(W=W, C=C,", "    return dict(M=M, ROOT=ROOT, W=W, C=C,")
src = src[:src.index('\nif __name__ == "__main__":')]
sys.argv = [sys.argv[0], "--", "--scale", "1.5", "--cell", opt("--cell", "168"), "--ss", opt("--ss", "4")]
exec(compile(src, SRC, "exec"), globals())
HINGE, INSIDE = 0.165, ("rift", "root0", "root1", "root2", "root3")
V3 = lambda *a: np.array(a, dtype=float)

# ----------------------------------------------------------------- what is in the floor is not seen --
ARMY = ("ua_l", "ua_r", "fa_l", "fa_r", "hand_l", "hand_r", "thorn_fl", "thorn_fr")
g.FLOOR[0] = lambda names, at: ~(np.isin(names, ARMY) & (at[:, 2] < 0.0))

# --------------------------------------------------------------------------- light that runs up its arms --
RUN = [None]                  # how far it has come, in thirds of the way from one wave to the next
WAVE, WIDE = 0.34, 0.13       # from one wave of light to the next along the arm, and how long each is
IN_CHEST = 0.24               # from the shoulder to the heart
SIDES = lambda r: [crack(p, 0.011, 0.007, tube_at(r)) for p in ([(88, 0.02), (70, -0.080), (104, -0.150), (90, -0.230)], [(-88, 0.02), (-106, -0.070), (-72, -0.140), (-90, -0.230)])]
UA_ALL, FA_ALL = UA_CRACKS + SIDES(0.046), FA_CRACKS + SIDES(0.046)
plain = g.DECALS[0]


def decals_run(names, rest, reg, attr):
    reg = plain(names, rest, reg, attr)
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    rf = (names == "rift") & (reg != RI["hollow"])
    ix = np.nonzero(rf)[0]
    if len(ix):
        zs = (0.405, 0.490, 0.580, 0.672, 0.755, 0.840)          # the same crooked line as the crack on its shut back, gaping
        off = np.abs(x[ix] - np.interp(z[ix], zs, (-0.012, 0.020, -0.024, 0.030, -0.024, 0.012)))
        w = np.interp(z[ix], zs, (0.010, 0.016, 0.022, 0.030, 0.020, 0.012))
        torn = 0.040 + 0.030 * np.abs(((z[ix] / 0.105 + 0.35 * np.sign(x[ix])) % 1.0) * 2 - 1) * np.where(np.sin(z[ix] * 71.0 + 2.0 * np.sign(x[ix])) > -0.2, 1.0, 0.45)
        reg[ix] = np.select([off < 0.5 * w, off < w, np.abs(x[ix]) > torn, off < w + 0.016], [RI["sap0"], RI["sap1"], RI["wood"], RI["hot"]], RI["hollow"])
    # the chamber in either half: dark, and hot towards its edge
    fl = np.char.startswith(names.astype(str), "torso") & (np.abs(x) < 0.0002) & (reg == RI["hollow"])
    an = np.arctan2(z - HEART[2], y + 0.060)
    qi = np.hypot((y + 0.050) / 0.095, (z - HEART[2]) / 0.165) / (1.0 + 0.16 * np.sin(5 * an + 0.6) + 0.10 * np.sin(11 * an))
    reg[fl & (qi > 0.66 + 0.10 * np.sin(4 * an))] = RI["hot"]
    if RUN[0] is None:
        return reg
    a = np.abs(np.degrees(np.arctan2(x, -(y - 0.010))))
    fa, ua = (names == "fa_l") | (names == "fa_r"), (names == "ua_l") | (names == "ua_r")
    tr = np.char.startswith(names.astype(str), "torso") & (np.abs(x) > 0.0002) & (reg != RI["hollow"]) & (reg != RI["hot"])
    for mask, lines, s in ((fa, FA_ALL, FA + z), (ua, UA_ALL, FA + UA + z), (tr, TRUNK_CRACKS[:2], FA + UA + np.clip((80 - a) / 64.0, 0, 1) * IN_CHEST)):
        ix = np.nonzero(mask)[0]
        if not len(ix):
            continue
        u = ((s[ix] - RUN[0] * WAVE / 3.0) / WAVE) % 1.0         # 0 at the head of a wave, falling off behind it
        hot, warm = u > 1.0 - WIDE / WAVE, (u > 1.0 - 1.75 * WIDE / WAVE)
        d = np.full(len(ix), 9.0)
        for ln, wd in lines:
            d = np.minimum(d, seg_dist(rest[ix], ln, wd))
        reg[ix[(d < 0.004)]] = RI["sap2"]
        reg[ix[(d < 0.006) & warm]] = RI["sap1"]
        reg[ix[(d < 0.010) & hot]] = RI["sap0"]
    return reg


g.DECALS[0] = decals_run

# ---------------------------------------------------------------------------------------------- the poses --
IN_, UP_ = (-0.80, 0.42, 0.06), (0.14, 0.10, 1.0)
DOWN = (0.0, -0.05, -1.0)
OPEN = dict(b=2, t=(0, -7.0, 0), h=(0, -18.0, 1.0), doors=32.0, rh=(-0.365, -0.250, 0.560), lh=(0.365, -0.240, 0.545), d=IN_, pole=(1.0, 0.40, -0.10), crown=(0.0, -0.030), sap=4, glow=1.25, bare=0.010)
HEART_ = [
    dict(b=-2, t=(0, 18.0, 0), h=(0, -8.0, 2.0), rh=(-0.215, -0.350, 0.500), lh=(0.220, -0.345, 0.485), d=(-0.75, 0.45, 0.25), pole=(1.0, 0.45, 0.05), crown=(0.0, 0.030), heart=0.94, glow=0.90),
    dict(b=-3, t=(0, 15.0, 0), h=(0, -7.0, 0.0), doors=17.0, rh=(-0.265, -0.335, 0.520), lh=(0.270, -0.330, 0.505), d=IN_, pole=(1.0, 0.35, 0.15), crown=(0.0, 0.020), heart=1.14, sap=4, glow=1.10, bare=0.006),
    dict(OPEN, heart=1.34),
    dict(OPEN, heart=1.64, doors=33.0, crown=(0.0, -0.036)),
    dict(OPEN, heart=1.48, doors=32.5, crown=(0.0, -0.034)),
    dict(b=-1, t=(0, 11.0, 0), h=(0, -11.0, 2.0), doors=7.0, rh=(-0.290, -0.310, 0.455), lh=(0.300, -0.270, 0.420), d=(-0.50, 0.10, -0.55), pole=(0.9, 0.45, 0.10), heart=1.08, glow=0.95),
]
IN_FLOOR = dict(rh=(-0.190, -0.222, -0.170), lh=(0.190, -0.222, -0.170), d=DOWN, pole=(1.0, 0.10, 0.30), knees=0.55)
RAISE_ = [
    dict(b=-8, t=(0, 43.0, 0), h=(0, -22.0, 1.0), rh=(-0.215, -0.215, 0.185), lh=(0.215, -0.210, 0.180), d=DOWN, pole=(1.0, 0.30, 0.20), knees=0.30, crown=(0.0, 0.050), heart=0.96),
    dict(IN_FLOOR, b=-18, t=(0, 52.0, 0), h=(0, -32.0, 0.0), crown=(0.0, 0.040), heart=1.06, glow=1.00),
    dict(IN_FLOOR, b=-17, t=(0, 49.0, 0), h=(0, -35.0, 0.0), t_up=1, crown=(0.0, 0.030), heart=1.10, glow=1.00),
    dict(b=3, t=(0, -13.0, 0), h=(0, -17.0, 0), rh=(-0.390, -0.030, 1.230), lh=(0.385, -0.020, 1.245), d=UP_, pole=(1.0, 0.20, 0.10), crown=(0.0, -0.070), heart=1.30, sap=4, glow=1.45),
    dict(b=1, t=(0, -8.0, 0), h=(0, -15.0, 0), rh=(-0.400, -0.050, 1.140), lh=(0.395, -0.040, 1.155), d=UP_, pole=(1.0, 0.20, 0.05), crown=(0.0, -0.030), heart=1.18, sap=4, glow=1.20),
]
SAP_ = [
    dict(IN_FLOOR, b=-21, rh=(-0.190, -0.195, -0.170), lh=(0.190, -0.195, -0.170), t=(0, 54.0, 0), h=(0, -26.0, 0.0), crown=(0.0, 0.080), heart=0.92),
    dict(IN_FLOOR, b=-20, t=(0, 36.0, 0), h=(0, -34.0, 0.0), crown=(0.0, 0.020), heart=1.06, glow=1.05, run=0),
    dict(IN_FLOOR, b=-20, t=(0, 36.0, 0), h=(0, -34.0, 0.0), crown=(0.0, 0.014), heart=1.14, glow=1.10, run=1),
    dict(IN_FLOOR, b=-20, t=(0, 36.0, 0), h=(0, -34.0, 0.0), crown=(0.0, 0.018), heart=1.24, glow=1.15, run=2),
    dict(b=-5, t=(0, 27.0, 0), h=(0, -20.0, 1.0), rh=(-0.275, -0.250, 0.290), lh=(0.275, -0.205, 0.270), d=(0.0, -0.30, -1.0), pole=(0.9, 0.55, 0.15), knees=0.15, crown=(0.0, 0.020), heart=1.10, glow=1.00),
]
MAKE, LOOP = {"heart": HEART_, "raise": RAISE_, "sap": SAP_}, {"heart": (2, 3, 4), "raise": (1, 2), "sap": (1, 2, 3)}


def move(clip, i, deg):
    C, S = base_pose(deg), dict(MAKE[clip][i])
    d, run = S.pop("d"), S.pop("run", None)
    S["b"] = (0.0, 0.010, px_up(S["b"]))
    S["rh"], S["lh"], S["rd"], S["ld"] = V3(*S["rh"]), V3(*S["lh"]), mir(d, "r"), d
    C.update(S)
    P = build(C, deg)
    RUN[0] = run
    if run is not None:                    # each wave throws a little of its light on the wood round it
        Mw = {k: P["ROOT"] @ P["M"][k] for k in ("fa_l", "fa_r", "ua_l", "ua_r")}
        s = (run / 3.0) * WAVE - 0.5 * WIDE
        while s < FA + UA:
            for sd in "lr":
                q = xform(Mw["fa_" + sd], (0, 0, s - FA)) if s < FA else xform(Mw["ua_" + sd], (0, 0, s - FA - UA))
                if s > 0 and q[2] > -0.02:
                    P["lights"].append((q + VIEW * 0.085, 0.95, 0.070))
            s += WAVE
    return P


def places(P):
    out = dict(heart=P["heart"])
    for sd in "rl":
        El, Wr = xform(P["ROOT"] @ P["M"]["fa_" + sd], (0, 0, 0)), xform(P["ROOT"] @ P["M"]["fa_" + sd], (0, 0, -FA))
        palm = xform(P["ROOT"] @ P["M"]["hand_" + sd], (0, 0, -0.090))
        out["hand_" + sd] = palm if palm[2] > 0 else lerp(El, Wr if Wr[2] < 0 else palm, (El[2]) / (El[2] - (Wr[2] if Wr[2] < 0 else palm[2])))
    return {k: [int(round(float(v))) for v in g.project(p) - np.array([g.AX, g.BOT_ROW])] for k, p in out.items()}


T1 = time.time()
points, room = {}, {}
for dname, deg in g.ALL_DIRS:
    if dname not in WANT:
        continue
    g.seat(-1e5)                    # seated on its row exactly as in its ordinary pictures
    P0 = pose("idle", 0, deg)
    g.seat(g.BOT_ROW - 0.1 + g.S_PX * float((P0["W"][P0["stand"]] @ UPV).min()))
    RUN[0], st0 = None, None
    for _ in range(2):
        for f in range(FRAMES):
            P = pose("idle", f, deg)
            im, st = g.shade(g.cast(P["W"], P["hide"]), P, st0, stamps, fx)
            if f == 0:
                still, seed = im, st
            st0 = st
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in its ordinary pictures?
    if os.path.exists(was):
        b_ = g.bpy.data.images.load(was)
        n_ = b_.size[0]
        a_ = np.flipud((np.array(b_.pixels[:]).reshape(n_, n_, 4) * 255 + 0.5).astype(np.uint8))
        o_ = (g.CELL - n_) // 2
        print(f"[{UNIT}] {dname} against the still:", int((a_ != g.to_rgba(still)[g.CELL - n_:, o_:o_ + n_]).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        n, imgs, sts = len(MAKE[clip]), {}, {}
        lp = LOOP[clip]
        bufs = {}
        for i in range(n):
            P = move(clip, i, deg)
            bufs[i] = (g.cast(P["W"], P["hide"]), P)
            points.setdefault(clip, {}).setdefault(dname, []).append(places(P))
        for i in [i for i in range(n) if i < lp[0]] + list(lp) * 2 + [i for i in range(n) if i > lp[-1]]:
            before = sts.get(lp[lp.index(i) - 1]) if i in lp else None      # only the ones that take turns lean on each other
            imgs[i], sts[i] = g.shade(bufs[i][0], bufs[i][1], before, stamps, fx)
        for i in range(n):
            ys, xs = np.nonzero(imgs[i] >= 0)
            room[f"{dname} {clip} {i}"] = (int(min(xs.min(), g.CELL - 1 - xs.max())), int(ys.min()), int(g.BOT_ROW - ys.max()))
        g.save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([g.to_rgba(imgs[i]) for i in range(n)], 1))
    print(f"[{UNIT}] {dname} done ({time.time() - T1:.0f}s)", flush=True)
tight = [n for n, r in room.items() if min(r[0], r[1], r[2] + 7) < 3]
if tight:
    print(f"[{UNIT}] WARNING less than three pixels of air:", ", ".join(tight))
for k, what in enumerate(("sideways", "above", "below (against the foot row)")):
    w_ = min(room, key=lambda n: room[n][k])
    print(f"[{UNIT}] cell {g.CELL}, ground point ({int(g.AX)}, {g.BOT_ROW}); least room {what}: {room[w_][k]} ({w_})")
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, f"{UNIT}_points.json"), "w"), separators=(",", ":"))
