# ============================================================ element: electric (unit "electric_mage")
# The storm-caller: stormcloud slate over a slate-indigo robe, and hard yellow as the only bright colour.
# A tall straight cone of a hat with a thin copper lightning rod and knob for a tip; a copper two-tined fork
# with ball electrodes on a coil-wound staff, the charge sitting in its cradle; tarnished zigzag trim on mantle
# and robe.
_EL_TINE_X, _EL_TINE_Z = 0.080, 0.566          # the fork's ball electrodes, staff space
_EL_BOX = (6, 6, 73, 70)                       # no effect pixel outside this: 6 px to the cell edge, 4 with a double halo


def head_electric():
    """A copper fork: two tines ending in ball electrodes, a ribbed coil wound round the shaft under it; the
    charge sits in the cradle and the spark jumps the gap between the balls. Flat: thin edge-on (e, w)."""
    tines = []
    for sgn in (-1.0, 1.0):
        path = [(0.0, 0.0, 0.328), (sgn * 0.042, 0.0, 0.348), (sgn * 0.074, 0.0, 0.386), (sgn * 0.084, 0.0, 0.436),
                (sgn * 0.082, 0.0, 0.496), (sgn * _EL_TINE_X, 0.0, 0.548)]
        tines.append(sweep_ref(catmull(path, 3), 0.0225, seg=6, ref=(0.0, 1.0, 0.0)))
        tines.append(superellipsoid(0.070, 0.070, 0.070, U=8, V=6, c=(sgn * _EL_TINE_X, 0.0, _EL_TINE_Z)))
    coil = tube([(0.212 + 0.021 * k, r, r) for k, r in enumerate((0.030, 0.045, 0.034, 0.045, 0.034, 0.045, 0.030))], seg=10, sub=1)
    orb = superellipsoid(0.096, 0.096, 0.096, U=12, V=8, c=(0.0, 0.0, 0.458))
    return dict(parts=[("tines", merge(*tines), "copper"), ("coil", coil, "copper"), ("orb", orb, "orb")],
                orb=(0.0, 0.0, 0.458), orb_r=0.048, top=0.602)


def decals_electric(names, rest, attr, reg, a):
    """The lightning rod at the hat's tip; a tarnished zigzag for the mantle's edge and round the robe."""
    tri = lambda n_, ph_=0.0: np.abs(((a * n_ / (2 * math.pi) + ph_) % 1.0) - 0.5) * 2.0       # 0..1 sawtooth round the body
    reg[(names == "tail") & (attr > 0.52)] = RI["copper"]
    ma = names == "mantle"
    reg[ma & (reg == RI["mtrim"])] = RI["mantle"]
    c = 0.70 + 0.20 * tri(9)
    reg[ma & (reg == RI["mantle"]) & (np.abs(attr - c) < 0.065)] = RI["mtrim"]
    sk = (names == "skirt") & (reg == RI["robe"])
    c = 0.66 + 0.13 * tri(11, 0.25)
    reg[sk & (np.abs(attr - c) < 0.036)] = RI["zig"]
    return reg


def _el_clip(x, y):
    x0, y0, x1, y1 = _EL_BOX
    return min(max(x, x0), x1), min(max(y, y0), y1)


def _el_bolt(fx, x0, y0, ang, length, seed=0, tone=None, front=False, amp=1.7, fork=None, fat=0, node=False):
    """A hard-pixel lightning stroke from (x0, y0), `length` px long at screen angle `ang` (degrees, 0 = right,
    90 = up): kinks that alternate sides at uneven steps. fork = (where along it 0..1, degrees off, length share,
    tone) splits a branch off; node = a flash where it lands. -> the end point. Never leaves _EL_BOX."""
    tone = tone or FX.CORE
    ca, sa = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
    n = max(2, int(round(length / 3.6)))
    pts = [(float(x0), float(y0))]
    for i in range(1, n):
        t = (i + 0.5 * (hash1(seed * 13 + i) - 0.5)) / n
        s = (1 if (i + seed) % 2 else -1) * amp * (0.65 + 0.7 * hash1(seed * 5 + i * 3))
        pts.append((x0 + ca * length * t - sa * s, y0 + sa * length * t + ca * s))
    pts.append((x0 + ca * length, y0 + sa * length))
    pts = [_el_clip(*p) for p in pts]
    steep = abs(sa) > abs(ca)
    for k, ((ax_, ay_), (bx_, by_)) in enumerate(zip(pts[:-1], pts[1:])):
        fx.line(ax_, ay_, bx_, by_, tone, front)
        if k < fat:                                   # the root of a stroke is two pixels thick
            fx.line(ax_ + steep, ay_ + (not steep), bx_ + steep, by_ + (not steep), tone, front)
    if fork:
        at, off, share, ftone = fork
        k = min(max(1, int(round(at * n))), n - 1)
        _el_bolt(fx, pts[k][0], pts[k][1], ang + off, length * share, seed + 3, ftone or tone, front, amp * 0.8)
    if node:
        ex, ey = _el_clip(pts[-1][0], pts[-1][1])
        ex, ey = min(max(int(round(ex)), _EL_BOX[0] + 1), _EL_BOX[2] - 1), min(max(int(round(ey)), _EL_BOX[1] + 1), _EL_BOX[3] - 1)
        fx.sparkle(ex, ey, 1, front)
    return pts[-1]


def _el_gap(P):
    """The two ball electrodes and the middle of the gap, as pixels (left one first)."""
    l = FX.at(xform(P["RS"], (-_EL_TINE_X, 0.0, _EL_TINE_Z)) + P["slide"])
    r = FX.at(xform(P["RS"], (_EL_TINE_X, 0.0, _EL_TINE_Z)) + P["slide"])
    if l[0] > r[0]:
        l, r = r, l
    return l, r, ((l[0] + r[0]) // 2, (l[1] + r[1]) // 2)


def _el_crawl(fx, x, y, shape, tone, flip=1, tail=None):
    """A few pixels of arc crawling over the cloth, in front of the figure; tail = the tone of its first pixel."""
    for k, (dx, dy) in enumerate(shape):
        fx.px(x + flip * dx, y + dy, tail if tail and k == 0 else tone, front=True)


_EL_ARC_A = ((0, 0), (1, -1), (2, -1), (3, 0), (4, -1), (5, -2))  # a crawl of arc, and where it has got to a frame later
_EL_ARC_B = ((3, 0), (4, -1), (5, -2), (6, -2), (7, -1))
_EL_ARC_V = ((0, 0), (1, 1), (1, 2), (0, 3), (1, 4), (2, 5))      # the same, running down the cloth
_EL_ARC_W = ((0, 3), (1, 4), (2, 5), (2, 6), (3, 7))


def _el_body_px(P, C, a_off, v):
    """A pixel on the robe's skirt, a_off radians round from the side that faces the camera, v down it (0..1)."""
    a = -math.radians(C["view"]) + a_off
    p = np.array(skirt_fn((a / (2 * math.pi)) % 1.0, v))
    return FX.at(xform(R4(rot("z", C["view"])), p) + (0.0, 0.0, C["b"][2] * 0.5) + P["slide"])


def _el_hat_px(P, C, t):
    """A pixel on the crown, on the side that faces the camera, t of the way up the spine."""
    k = int(round(t * (len(SPINE) - 1)))
    a = -math.radians(C["view"])
    return FX.at(xform(P["RH"], SPINE[k] + 0.8 * SPINE_R[k] * np.array([math.sin(a), -math.cos(a), 0.0])) + P["slide"])


def _el_spark(fx, l, r, g, f):
    """The spark that jumps the gap: an arch from ball to ball (f = 0 fresh, 1 breaking up). Edge-on, when
    the two balls stand in line, it stands over them instead."""
    wide = r[0] - l[0]
    top = min(l[1], r[1])
    if wide >= 4:
        ys = (-2, -3, -4, -3, -4, -3, -2, -3) if f == 0 else (-3, -4, None, None, -5, -3, None, -2)
        for i, x in enumerate(range(l[0], r[0] + 1)):
            dy = ys[(i * len(ys)) // (wide + 1)]
            if dy is not None:
                fx.px(x, top + dy, FX.CORE if f == 0 else FX.MID, front=True)
    else:
        for i, dy in enumerate((-3, -4, -5, -6) if f == 0 else (-5, -7)):
            fx.px(g[0] + (i % 2), top + dy, FX.CORE if f == 0 else FX.MID, front=True)


def ambient_electric(fx, P, C):
    """The loop of 8: the spark jumps the fork's gap (1, 2), an arc crawls down the robe (4, 5), another over
    the hat (6, 7). Frame 0 is clean: it is the still, and the first and last frame of the cast."""
    if not C["calm"] or C["orb"] <= 0:
        return
    f = C["f"] % 8
    l, r, g = _el_gap(P)
    if f in (1, 2):
        _el_spark(fx, l, r, g, f - 1)
    side = -1 if C["view"] in (0, 45) else 1           # away from the staff's side of the picture
    if f in (4, 5):
        x, y = _el_body_px(P, C, -0.50, 0.14)
        _el_crawl(fx, x, y, _EL_ARC_V if f == 4 else _EL_ARC_W, FX.CORE if f == 4 else FX.MID, tail=FX.MID if f == 4 else FX.OUTER)
    if f in (6, 7):
        x, y = _el_hat_px(P, C, 0.33)
        _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_A if f == 6 else _EL_ARC_B, FX.CORE if f == 6 else FX.MID, flip=side,
                  tail=FX.MID if f == 6 else FX.OUTER)


# the cast's strokes, by view: (degrees, length px, fork) -- the first is the great one. They leap up and out,
# away from the body, and towards where he faces wherever that is open sky (e, ne, n).
_EL_CAST = {
    0: ((62, 19, (0.45, 52, 0.50, None)), (140, 9, (0.50, -55, 0.50, None)), (212, 6, None), (-20, 7, None)),
    45: ((60, 21, (0.45, 50, 0.50, None)), (138, 12, (0.55, -50, 0.50, None)), (200, 8, None), (-25, 6, None)),
    90: ((28, 18, (0.45, 52, 0.55, None)), (108, 13, (0.50, 45, 0.50, None)), (-38, 8, None), (150, 6, None)),
    135: ((48, 19, (0.45, 52, 0.50, None)), (118, 13, (0.55, 45, 0.50, None)), (-15, 8, None), (200, 5, None)),
    180: ((124, 18, (0.45, -54, 0.50, None)), (35, 9, (0.50, 50, 0.50, None)), (-30, 7, None), (165, 7, None)),
}


def cast_electric(fx, P, C):
    """The charge gathers on the fork (1, 2); on the hit (3) forked bolts leap from the gap; the great one
    strikes again, thinner (4), and what is left crackles away (5)."""
    f = C["f"]
    l, r, g = _el_gap(P)
    strokes = _EL_CAST[C["view"]]
    side = -1 if C["view"] in (0, 45) else 1
    if f == 1:                                         # the first threads of charge find the electrodes
        fx.px(l[0] - 2, l[1] - 2, FX.OUTER)
        fx.px(l[0] - 3, l[1] - 3, FX.OUTER)
        fx.px(r[0] + 2, r[1] - 3, FX.OUTER)
        fx.px(g[0], min(l[1], r[1]) - 4, FX.MID)
    elif f == 2:                                       # the gap is alight, arcs reach in from the air
        fx.halo = 1
        _el_spark(fx, l, r, g, 0)
        for k, (ang, ln, _) in enumerate(strokes[:3]):
            a_ = math.radians(ang)
            _el_bolt(fx, g[0] + 7 * math.cos(a_), g[1] - 7 * math.sin(a_), ang + 180, 4.5, seed=k + 20, tone=FX.MID, amp=1.2)
    elif C["burst"] > 0:                               # the hit
        fx.halo = 2
        fx.disc(g[0] + 0.5, g[1] + 0.5, 3.0, FX.CORE)
        for k, (ang, ln, fork) in enumerate(strokes):
            end = _el_bolt(fx, g[0], g[1], ang, ln, seed=k, tone=FX.CORE if k < 2 else FX.MID,
                           fork=(fork[0], fork[1], fork[2], FX.MID if k else FX.CORE) if fork else None, fat=2 if k == 0 else 0,
                           node=k == 0)
            if k == 0:                                 # the chain: where it lands it leaps on, another way
                _el_bolt(fx, end[0], end[1], ang - 78 * side * (1 if C["view"] != 180 else -1), 6.5, seed=5, tone=FX.MID, amp=1.3)
        x, y = _el_hat_px(P, C, 0.33)                  # ... and he is alive with it
        _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_A, FX.CORE, flip=side, tail=FX.MID)
        x, y = _el_body_px(P, C, -0.50, 0.14)
        _el_crawl(fx, x, y, _EL_ARC_V, FX.CORE, tail=FX.MID)
    elif C["sparks"] > 0:
        late = C["sparks"] > 1.5
        ang, ln, fork = strokes[0]
        if not late:                                   # the second stroke down the same channel: thinner, forking the other way
            fx.halo = 1
            _el_bolt(fx, g[0], g[1], ang - 6, ln * 0.95, seed=9, tone=FX.MID, fork=(0.6, -fork[1] * 0.8, 0.45, FX.OUTER))
            a2, l2, _ = strokes[1]
            _el_bolt(fx, g[0], g[1], a2 + 9, l2 * 0.7, seed=12, tone=FX.OUTER, amp=1.3)
            fx.disc(g[0] + 0.5, g[1] + 0.5, 1.8, FX.CORE)
            x, y = _el_hat_px(P, C, 0.33)
            _el_crawl(fx, x - 3 * side, y + 1, _EL_ARC_B, FX.MID, flip=side, tail=FX.OUTER)
        else:                                          # what is left of it: broken ends, drifting out
            for k, (a_, l_, _) in enumerate(strokes[:2]):
                ar = math.radians(a_ - 4)
                x0, y0 = g[0] + 0.60 * l_ * math.cos(ar), g[1] - 0.60 * l_ * math.sin(ar)
                _el_bolt(fx, x0, y0, a_ - 4, l_ * 0.36, seed=k + 31, tone=FX.OUTER, amp=1.2)
                fx.px(*_el_clip(g[0] + 1.08 * l_ * math.cos(ar), g[1] - 1.08 * l_ * math.sin(ar)), FX.MID)
            fx.px(g[0], min(l[1], r[1]) - 3, FX.MID)


def _el_staff(fx, P, z0, z1, tone, head):
    """An arc running down the shaft from z0 to z1 (staff space), kinking from side to side of it; head = the
    tone of its leading end."""
    a, b = FX.at(xform(P["RS"], (0.0, 0.0, z0)) + P["slide"]), FX.at(xform(P["RS"], (0.0, 0.0, z1)) + P["slide"])
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1))
    flat_ = abs(b[0] - a[0]) > abs(b[1] - a[1])
    for i in range(n + 1):
        k = (1, 1, 0, -1, -1, 0)[i % 6]
        x, y = round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)
        fx.px(x + (0 if flat_ else k), y + (k if flat_ else 0), head if i >= n - 1 else tone, front=True)


def channels_electric(C, anim, f, view_deg):
    """Not a pose: the cast's light on him is hard yellow, so less of the cloth takes it than takes the plain mage's lilac."""
    if anim == "attack":
        C["glow"] = min(C["glow"], 0.20 + 0.72 * (C["glow"] - 0.20))
    return C


def death_electric(fx, P, C):
    """The charge has nowhere to go: a last discharge arcs from the fork over him (1) and runs to ground down his
    robe (2); the fork is dark from 3, and what is left crawls off him (3, 4). 5, 6, 7: nothing."""
    i = C["f"]
    l, r, g = _el_gap(P)
    tx, ty = fx.at(P["tip"])
    cx, cy = fx.at(P["chest"])
    side = -1 if C["view"] in (0, 45) else 1           # the staff's side of the picture: -1 left, +1 right
    if i == 1:
        fx.halo = 1
        fx.disc(g[0] + 0.5, g[1] + 0.5, 2.2, FX.CORE)
        # from the gap up and over the hat's rod, and down the far side of him
        hy = fx.at(xform(P["RH"], HAT_C) + P["slide"])[1]
        apex = (tx, min(ty, hy - 10) - 5)
        far = (cx - side * 15, cy + 6)
        for (x0, y0), (x1, y1), sd in ((g, apex, 1), (apex, far, 2)):
            ang = math.degrees(math.atan2(-(y1 - y0), x1 - x0))
            _el_bolt(fx, x0, y0, ang, math.hypot(x1 - x0, y1 - y0), seed=sd, tone=FX.CORE, amp=2.0,
                     fork=(0.55, 40 * side, 0.4, FX.MID) if sd == 2 else None)
        fx.line(tx, ty - 1, tx, apex[1], FX.CORE)      # it takes the rod on the way
        _el_crawl(fx, cx - 2, cy - 1, _EL_ARC_A, FX.CORE)
    elif i == 2:                                       # it goes to ground: down the staff, and through him
        fx.halo = 1
        _el_bolt(fx, g[0], g[1], 90 + 30 * side, 5, seed=4, tone=FX.MID, amp=1.2)
        _el_staff(fx, P, 0.20, -0.14, FX.MID, FX.CORE)
        _el_crawl(fx, cx - 4, cy - 2, _EL_ARC_V, FX.CORE, tail=FX.MID)
        _el_crawl(fx, cx + 4, cy + 4, _EL_ARC_V, FX.CORE, flip=-1, tail=FX.MID)
        _el_crawl(fx, tx - 2, ty + 5, _EL_ARC_A, FX.MID)
    elif i == 3:                                       # the fork is dark; the last of it runs out at the staff's foot
        _el_staff(fx, P, -0.20, -0.47, FX.OUTER, FX.MID)
        x, y = fx.at(xform(P["RS"], (0.0, 0.0, -0.49)) + P["slide"])
        for dx, dy, t_ in ((-2, 0, FX.MID), (2, -1, FX.MID), (-3, -2, FX.OUTER), (3, 1, FX.OUTER)):
            fx.px(x + dx, min(y + dy, BOT_ROW - 1), t_)
        _el_crawl(fx, cx - 2, cy + 2, _EL_ARC_B, FX.MID)
    elif i == 4:
        _el_crawl(fx, cx + 1, cy + 1, ((0, 0), (1, -1), (2, -1)), FX.OUTER)


ELECTRIC = derive(PLAIN, dict(
    unit="electric_mage",
    outline="121832",
    ramps=dict(
        wood=("17141f", "3a2718", "5d3b2e", "5d3b2e"),
        robe=("1b2d4d", "313b7b", "575d70", "8395a0"),
        under=("121832", "1a1631", "1b2d4d", "313b7b"),
        hem=("1a1631", "1b2d4d", "313b7b", "575d70"),
        mantle=("262f36", "364356", "545e6d", "8395a0"),
        hat=("262f36", "364356", "545e6d", "8395a0"),
        patch=("262f36", "262f36", "364356", "545e6d"),
        band=("a89200", "d9c46e", "fde047", "fde047"),
        trim=("715b00", "a89200", "d9c46e", "d9c46e"),
        zig=("715b00", "a89200", "d9c46e", "d9c46e"),
        sash=("3a2718", "5b3f26", "7d5a36", "7d5a36"),
        rune=("d07842", "d07842", "d07842", "d07842"),
        hair=("545e6d", "8395a0", "b4bdc9", "b4bdc9"),
        metal=("715b00", "a89200", "d9c46e", "d9c46e"),
        copper=("69300a", "a05a2b", "d07842", "d07842"),
        orb=("d9c46e", "fde047", "fff7cc", "fff7cc"),
        orb_dead=("262f36", "364356", "545e6d", "545e6d"),
    ),
    fx=dict(dim2="313b7b", dim="a89200", outer="d9c46e", mid="fde047", core="fff7cc"),
    eyes=(("fff7cc", "fde047"), ("fff7cc", "fff7cc")),
    new_colours={"fde047", "fff7cc"},            # the unit's accent (units.ts) and its spark's core (sprites.ts)
    hat=dict(
        # a straight, concave cone; then a rod 1 px thick and a knob (decals_electric paints both copper). The
        # hat's height is capped by the corpse: it lands tipped over beside the fork and both widen the same side.
        spine=[(0.000, 0.000, -0.025, 0.160), (0.000, 0.002, 0.048, 0.138), (-0.002, 0.003, 0.098, 0.104),
               (-0.005, 0.003, 0.132, 0.070), (-0.008, 0.004, 0.172, 0.047), (-0.009, 0.004, 0.206, 0.030),
               (-0.009, 0.004, 0.226, 0.0150), (-0.009, 0.004, 0.258, 0.0150), (-0.009, 0.004, 0.290, 0.0150),
               (-0.009, 0.004, 0.295, 0.030), (-0.009, 0.004, 0.313, 0.034), (-0.009, 0.004, 0.334, 0.022)],
        tail_from=0.545, notches=[(150, 12, 0.045), (-72, 9, 0.028)],
        ornament=(["CC", "cc"], {"C": ("copper", 2), "c": ("copper", 1)}),
    ),
    robe=dict(
        clasp=(["CG", "cC"], {"C": ("copper", 2), "c": ("copper", 1), "G": ("fx", "mid")}),
    ),
    staff=dict(head=head_electric),
    regions=[("copper", "copper", 1.5, -0.10, 0.50, False), ("zig", "zig", 1.6, -0.20, 0.62, False)],
    decals=decals_electric, channels=channels_electric,
    ambient=ambient_electric, cast=cast_electric, death=death_electric,
))
