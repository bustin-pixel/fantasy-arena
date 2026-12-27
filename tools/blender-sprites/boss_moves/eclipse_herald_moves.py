"""The Eclipse Herald's big moves, at the size the dungeon meets him (scale 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P eclipse_herald_moves.py -- [--dirs s,e] [--clips discs,moon] [--cell 128] [--out folder]
    discs  0 a golden disc over the left hand, a violet one over the right, 1 wound back, 2 THROWN, 3-4 empty hands held open, waiting (in turn), 5 CAUGHT
    swap   0 both arms out, gold light in the left palm, violet in the right, 1-2 his arms begin to cross (in turn), 3 CROSSED, the lights have changed hands
    moon   0 both arms start up, 1-2 holds up something heavy over his head (in turn), 3 lets it go, arms apart
    ring   0 hands together, 1-2 bent over the light between his palms (in turn), 3 ARMS FLUNG WIDE
  Gold is his LEFT hand, on the side of the golden wing, violet his RIGHT, on the side of the night wing; only in swap 3 it is the other way
  round (and as his arms are crossed there, each light is still on the side of its own wing).
  What flies and what lies on the floor is not in them: the game draws that, and the great moon.
  eclipse_herald_points.json: clip -> view -> frame -> gold, violet (the hand each light belongs to), gold_light, violet_light (the middle of the
  light itself, where one is drawn) and for moon also over (the middle of the great moon), in pixels from the ground point.
-> out_rare/"""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "spire_herald", "eclipse_herald.py")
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
cut('os.makedirs(VIEWS, exist_ok=True)', '')
# --- a hand can be turned, and the lights of the moves are drawn where his sun and moon are
cut('else hand_parts(flat_, sg)[', 'else hand_parts(*((flat_, sg) if not C.get("palm") else (np.multiply(C["palm"][0], (sg, 1, 1)), sg, np.multiply(C["palm"][1], (sg, 1, 1)))))[')
# --- straight up his arms are drawn out a little and the shoulders come up, or his hands would end beside his head and not over it
cut('def arm_mesh(', 'REACH = [1.0]\n\n\ndef arm_mesh(')
cut('    d = W - S\n', '    ARM_A, ARM_B = 8.6 * REACH[0], 9.6 * REACH[0]\n    d = W - S\n')
cut('S_ = SHO * (sg, 1, 1)', 'S_ = SHO * (sg, 1, 1) + (0, 0, H(C.get("shrug", 0.0)))')
cut('    # ---- the ring over the head\n', '    lights(img, B, P, solid)\n    # ---- the ring over the head\n')
src = src[:src.index("\nfor dname, deg in DIRS:\n    for anim in ([")]
sys.argv = [sys.argv[0], "--", "--scale", "1.5", "--cell", opt("--cell", "128"), "--ss", opt("--ss", "4")]
exec(compile(src, SRC, "exec"), globals())
V0, V1, V2, V3 = (ci(c) for c in ("e2d8ff", "a082ff", "6246c8", "30266c"))      # the violet of his moves, as the game draws it
V = lambda *a: np.array(a, dtype=float)

# ------------------------------------------------------------------------------------------------ the lights --
yy, xx = np.mgrid[0:CELL, 0:CELL]
NONE = lambda: np.full((CELL, CELL), -1, dtype=np.int64)
SPARK = {"W": V0, "L": V1, "G": V2, "O": V3}


def sun_disc(x, y, turn):
    lay = NONE()
    for k in range(8):
        a = math.radians(45 * k + turn)
        for t in np.arange(8.0, 12.6, 0.25):
            lay[np.hypot(xx - x - math.cos(a) * t, yy - y - math.sin(a) * t) <= (1.15 if t < 11 else 0.8)] = G2 if t < 11 else G3
    lay[np.hypot(xx - x, yy - y) < 8.6] = G3
    lay[np.hypot(xx - x + 0.6, yy - y + 0.6) < 7.4] = G2
    lay[np.hypot(xx - x + 1.0, yy - y + 1.0) < 5.4] = G1
    lay[np.hypot(xx - x + 1.8, yy - y + 1.8) < 2.7] = WHITE
    return lay


def moon_disc(x, y, turn):
    """A crescent: lit on the upper left, and it turns."""
    lay, a = NONE(), math.radians(40 + turn)
    c, s = math.cos(a), math.sin(a)
    lay[np.hypot(xx - x, yy - y) < 9.6] = V1
    lay[np.hypot(xx - x - 1.6 * c, yy - y - 1.6 * s) < 8.0] = V2
    lay[np.hypot(xx - x - 3.0 * c, yy - y - 3.0 * s) < 6.7] = V3
    lay[np.hypot(xx - x - 4.0 * c, yy - y - 4.0 * s) < 5.6] = C_OUT
    for b in (-0.45, 0.0, 0.45):
        lay[np.hypot(xx - x + 8.3 * math.cos(a + b), yy - y + 8.3 * math.sin(a + b)) < 1.0] = V0
    return lay


def ball(rows, cols=None):
    def f(x, y, _):
        lay, h, w = NONE(), len(rows), len(rows[0])
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != ".":
                    lay[y - h // 2 + j, x - w // 2 + i] = (cols or STAMP_COL)[ch]
        return lay
    return f


def both(x, y, big):
    """Gold in the middle, violet round it: what the two rings will be."""
    d = np.hypot(xx - x, yy - y)
    lay = NONE()
    for r, c in ((8.4 + big, V2), (7.2 + big, V1), (5.9 + big, G2), (4.7 + big, G1), (3.0 + big, WHITE)):
        lay[d < r] = c
    return lay


#            what it is, how far over the palm (rows)
LIGHT = {"sun": (sun_disc, 9.4), "moon": (moon_disc, 9.4), "gold": (ball(SUN), 6.4), "violet": (ball(SUN, SPARK), 6.4), "dusk": (ball(MOON), 6.4), "gold_s": (ball(SUN_S), 5.0), "dusk_s": (ball(MOON_S), 5.0)}


def where(P, side, kind):
    """The middle of a light over a hand, in the world."""
    return P["hands"][side] + V(0, 0, H(LIGHT[kind][1]))


def between(P):
    return 0.5 * (P["hands"]["l"] + P["hands"]["r"]) + P["ROOT"][:3, :3] @ V(*P["C"].get("mid_at", (0, 0, 0)))


SEEN = []


def lights(img, B, P, solid):
    todo = [(where(P, sd, k), LIGHT[k][0], P["C"].get("turn", 0.0)) for sd, k in (P["C"].get("lights") or {}).items()]
    if "mid" in P["C"]:
        todo.append((between(P), both, P["C"]["mid"]))
    for p, draw, how in sorted(todo, key=lambda q: float(q[0] @ VIEW)):          # the nearer one last
        x, y = (int(math.floor(v)) for v in project(p))
        lay, clear = draw(x, y, how), ~(solid & (B["dep"] < float(FAR - p @ VIEW) - 1.0))
        m = lay >= 0
        SEEN.append((P["deg"], int((m & clear).sum()), int(m.sum())))
        if (m & clear).sum() < 0.30 * m.sum():        # behind him: a sliver of it would only be a crumb
            continue
        img[grow(m) & ~m & clear] = C_OUT
        img[m & clear] = lay[m & clear]


# ------------------------------------------------------------------------------------------------- the poses --
# l, r: a hand (out to its own side, forward is -, rows above the ground); r is l mirrored unless it is given. palm: (along the fingers, out of the palm)
UP_ = ((0.90, -0.30, 0.30), (-0.30, 0.0, 1.0))
FWD = ((0.10, -1.0, 0.15), (0.0, 0.25, 1.0))
DISCS_ = [
    dict(b=0, l=(17.0, -5.0, 35.0), palm=((0.5, -0.8, 0.1), (0, 0, 1)), open=1.04, lift=6, sweep=-3, wph=0.6, lights=dict(l="sun", r="moon"), turn=0),
    dict(b=1, pitch=-10, h_pitch=5, l=(19.0, 9.0, 44.0), palm=((0.6, 0.6, 0.1), (0, 0, 1)), open=0.90, lift=22, sweep=12, stream=-2.0, wph=1.4, wave=0.6, lights=dict(l="sun", r="moon"), turn=-22),
    dict(b=2, pitch=17, h_pitch=-12, l=(18.6, -12.6, 50.0), palm=((0.55, -0.9, 0.05), (0.0, 0.0, 1.0)), open=1.22, lift=20, sweep=-10, stream=5.0, wph=2.6, wave=0.9, bell=0.8),
    dict(b=1, pitch=7, h_pitch=-5, l=(17.0, -11.0, 42.8), palm=FWD, open=1.06, lift=10, sweep=-5, stream=1.5, wph=3.4, wave=0.5),
    dict(b=0, pitch=7, h_pitch=-5, l=(17.4, -10.8, 42.8), palm=FWD, open=1.09, lift=11, sweep=-6, stream=1.8, wph=4.4, wave=0.5),
    dict(b=0, pitch=-7, h_pitch=3, l=(18.5, -6.0, 40.5), palm=((0.7, -0.4, 0.2), (0, 0, 1)), open=1.18, lift=17, sweep=-9, stream=-1.5, wph=5.2, wave=0.5, lights=dict(l="sun", r="moon"), turn=22),
]
SWAP_ = [
    dict(b=0, l=(20.5, -8.5, 38.5), palm=((0.9, -0.5, 0.1), (0, 0, 1)), open=1.06, lift=16, sweep=-3, wph=0.6, lights=dict(l="gold", r="violet")),
    dict(b=0, pitch=3, h_pitch=5, l=(-3.3, -11.3, 41.6), r=(-2.4, -13.9, 33.9), palm=((-0.6, -0.8, 0.2), (0, 0, 1)), open=0.96, lift=8, sweep=2, wph=1.6, lights=dict(l="gold", r="violet")),
    dict(b=1, pitch=3, h_pitch=5, l=(-3.6, -11.2, 41.6), r=(-2.7, -13.8, 33.9), palm=((-0.6, -0.8, 0.2), (0, 0, 1)), open=0.99, lift=10, sweep=1, wph=2.6, lights=dict(l="gold", r="violet")),
    dict(b=1, pitch=-4, h_pitch=2, l=(-9.6, -8.6, 42.0), r=(-9.6, -11.0, 39.0), palm=((-0.9, -0.4, 0.3), (0, 0, 1)), open=1.24, lift=20, sweep=-7, stream=1.0, wph=3.6, wave=0.6, lights=dict(l="violet", r="gold")),
]
MOON_C = [
    dict(b=0, h_pitch=-4, l=(17.0, -5.0, 47.0), palm=UP_, open=1.02, lift=4, sweep=0, wph=0.6, lights=dict(l="gold", r="dusk")),
    dict(b=0, pitch=-3, h_pitch=-15, l=(12.2, -4.2, 61.0), palm=UP_, shrug=2.0, reach=1.22, open=1.12, lift=-2, sweep=-6, wph=1.6, wave=0.5),
    dict(b=-1, pitch=-3, h_pitch=-14, l=(12.9, -4.0, 60.2), palm=UP_, shrug=1.6, reach=1.22, open=1.09, lift=0, sweep=-5, wph=2.8, wave=0.5),
    dict(b=1, pitch=-3, h_pitch=-9, l=(21.0, -4.0, 48.5), palm=((0.9, -0.3, 0.4), (-0.3, -0.1, 1.0)), open=1.10, lift=-4, sweep=-6, wph=3.8, lights=dict(l="gold_s", r="dusk_s")),
]
RING_ = [
    dict(b=0, pitch=2, h_pitch=5, l=(6.6, -11.0, 34.5), palm=((-0.35, -0.9, 0.15), (-0.2, 0, 1)), open=0.92, lift=3, sweep=5, wph=0.6, lights=dict(l="gold", r="violet")),
    dict(b=-1, pitch=16, h_pitch=6, l=(7.4, -11.5, 30.5), palm=((-0.25, -0.95, 0.3), (-1.0, 0.1, 0.25)), open=0.80, lift=9, sweep=11, stream=-1.0, wph=1.6, mid=0.0, mid_at=(0, -1.5, 1.5)),
    dict(b=-1, pitch=17, h_pitch=6, l=(7.8, -11.5, 30.3), palm=((-0.25, -0.95, 0.3), (-1.0, 0.1, 0.25)), open=0.82, lift=11, sweep=10, stream=-1.0, wph=2.8, mid=1.0, mid_at=(0, -1.5, 1.5)),
    dict(b=3, pitch=-9, h_pitch=-8, l=(23.0, -6.0, 41.5), palm=((1.0, -0.35, 0.15), (0, -0.2, 1)), open=1.30, lift=24, sweep=-9, stream=2.0, wph=3.8, wave=0.9, lights=dict(l="gold_s", r="dusk_s")),
]
MAKE, LOOP = {"discs": DISCS_, "swap": SWAP_, "moon": MOON_C, "ring": RING_}, {"discs": (3, 4), "swap": (1, 2), "moon": (1, 2), "ring": (1, 2)}


def pose(clip, i):
    C, S = base_pose(), dict(MAKE[clip][i])
    l, r = S.pop("l"), S.pop("r", None)
    r = r or l
    C.update(S, b=HOVER + S["b"] / SC, lh=V(l[0], l[1], H(l[2])), rh=V(-r[0], r[1], H(r[2])), sun=0, moon=0, tidy=8, f=i)
    return C


def places(clip, i, P):
    at = lambda p: [int(round(float(v))) for v in project(p) - np.array([AX, BOT_ROW])]
    mid = lambda p: [int(math.floor(float(v))) for v in project(p) - np.array([AX, BOT_ROW])]      # the pixel it is drawn round
    turned = clip == "swap" and i == 3
    li = P["C"].get("lights") or {}
    out = {}
    for ink, sd in (("gold", "r" if turned else "l"), ("violet", "l" if turned else "r")):
        out[ink] = at(P["hands"][sd])
        if sd in li:
            out[ink + "_light"] = mid(where(P, sd, li[sd]))
        elif "mid" in P["C"]:
            out[ink + "_light"] = mid(between(P))
    if clip == "moon":                     # just over his ring, straight over the middle of him
        out["over"] = [0, at(P["halo"])[1] - 27]
    return out


T1 = time.time()
points, room, HID = {}, {}, dict(HALF_HID)
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    HALF_HID.update(HID)
    st, bufs = None, [(lambda P: (cast(P["M"]), P))(build(channels("idle", f, deg), deg)) for f in range(FRAMES)]
    for _ in range(2):
        for f in range(FRAMES):
            im, st = shade(*bufs[f], st)
            if f == 0:
                still = im
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in his ordinary pictures?
    if os.path.exists(was):
        b_ = bpy.data.images.load(was)
        n_ = b_.size[0]
        a_ = np.flipud((np.array(b_.pixels[:]).reshape(n_, n_, 4) * 255 + 0.5).astype(np.uint8))
        o_ = (CELL - n_) // 2
        print(f"[{UNIT}] {dname} against the still:", int((a_ != to_rgba(still)[CELL - n_:, o_:o_ + n_]).any(-1).sum()), "pixels off")
    HALF_HID.clear()
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        n, lp, imgs, sts, bufs = len(MAKE[clip]), LOOP[clip], {}, {}, {}
        for i in range(n):
            C = pose(clip, i)
            REACH[0] = C.get("reach", 1.0)
            P = build(C, deg)
            REACH[0] = 1.0
            bufs[i] = (cast(P["M"]), P)
            points.setdefault(clip, {}).setdefault(dname, []).append(places(clip, i, P))
        for i in [i for i in range(n) if i < lp[0]] + list(lp) * 2 + [i for i in range(n) if i > lp[-1]]:
            imgs[i], sts[i] = shade(*bufs[i], sts.get(lp[lp.index(i) - 1]) if i in lp else None)      # only the two that take turns lean on each other
        if "--seen" in A_:
            print(dname, clip, [q[1:] for q in SEEN])
            SEEN.clear()
        for i in range(n):
            ys, xs = np.nonzero(imgs[i] >= 0)
            room[f"{dname} {clip} {i}"] = (int(min(xs.min(), CELL - 1 - xs.max())), int(ys.min()), int(BOT_ROW - ys.max()))
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate([to_rgba(imgs[i]) for i in range(n)], 1))
    print(f"[{UNIT}] {dname} done ({time.time() - T1:.0f}s)", flush=True)
tight = [n for n, r in room.items() if min(r[0], r[1], r[2] + 3) < 3]
if tight:
    print(f"[{UNIT}] WARNING too little air:", ", ".join(tight))
for k, what in enumerate(("sideways", "above", "below (against the foot row)")):
    w_ = min(room, key=lambda n: room[n][k])
    print(f"[{UNIT}] cell {CELL}, ground point ({int(AX)}, {BOT_ROW}); least room {what}: {room[w_][k]} ({w_})")
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, f"{UNIT}_points.json"), "w"), separators=(",", ":"))
