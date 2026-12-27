"""The Ancient Automaton's big moves, at the size the dungeon meets it (--grow 1.5): extra clips made from the approved model, which is only read here.
  blender -b --factory-startup -P ancient_automaton_moves.py -- [--dirs s,e] [--clips beam,fist] [--cell 136] [--out folder]
    beam      0 leans in, 1 its eye blazes, 2-3 FIRING, braced, shaking (in turn)
    steam     0 draws its arms in, the vents open, 1-2 shaking, the joints glowing (in turn)
    spin      (s only) 0-7 the top half goes round once, the arms straight out; the legs stand (in turn)
    overheat  0 lurches to a stop, 1-2 slumped, the arms hanging, joints and grille red-hot (in turn), 3 straightens
    fist      0 the right arm comes up and points, 1 pointed, glowing at the wrist, 2 FIRED: no fist on the arm, thrown back by it,
              3 waits, the empty arm out, 4 THE FIST CLAMPS BACK ON, 5 nearly the still
  ancient_automaton_fist.png: the fist alone, flying away from it, eight pictures (s, se, e, ne, n, nw, w, sw), cell 48, its middle at 24,24.
  No beam, steam, sparks or fire are in them: the game draws that. What glows is the machine itself. Its vents are the pauldrons (their
  caps swing up off the plate under them) and slots in the plates below the core.
  ancient_automaton_points.json: clip -> view -> frame -> points, in pixels from the ground point: eye (beam), vents (steam, overheat: right
  shoulder, left shoulder), wrist and fist (fist; while the fist is away: where it belongs).
-> out_rare/"""
import json, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", "ancient_automaton", "ancient_automaton.py")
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
cut('(L_HEART, L_HEART, L_DIM)]', '(L_HEART, L_HEART, L_DIM), (ci("ffd86b"), ci("ff7a24"), ci("8e2a12"))]        # 4: red-hot')
# --- what only these clips show (last in the list: nothing before it changes its number): the light under the shoulder caps, in the wrist, and on the fist's stump
cut('PN = {p["name"]: i for i, p in enumerate(PARTS)}', '''
_SLAB = _yy([(-3.0, 3.4, 1.6), (6.4, 4.4, 5.0), (7.0, 4.8, -0.6), (-3.0, 3.8, -1.4)])
_ring = lambda r, z0, z1: hull([(r * math.cos(a), r * math.sin(a), z) for z in (z0, z1) for a in [math.radians(22.5 + 45 * k) for k in range(8)]])
for _n, _f in (("R", flipx), ("L", lambda p: p)):
    part("glow" + _n, "S" + _n, hull(_f(_SLAB)), "light", caster=False)
part("sock", "AR", _ring(3.1, -2.6, 0.6), "light", caster=False)
part("stump", "NR", _ring(3.4, -1.4, 0.9), "light", caster=False)
EXTRA = ("glowR", "glowL", "sock", "stump")
PN = {p["name"]: i for i, p in enumerate(PARTS)}''')
cut('''        ok = p["m"] in RODS or shown(p["m"])
        W[p["off"]:p["off"] + len(p["V"])] = xform(Mw[p["m"]] if ok else T((0, 0, 0.5)) @ TINY, p["V"])
''', '''        ok = (p["m"] in RODS or shown(p["m"])) and p["name"] not in C.get("hide", EXTRA)
        W[p["off"]:p["off"] + len(p["V"])] = xform(Mw[p["m"]] @ C.get("loc", {}).get(p["name"], np.eye(4)) if ok else T((0, 0, 0.5)) @ TINY, p["V"])
''')
cut('                side=put(rp[..., 0]', '                pos=put(rp, 0.0, np.float64, (3,)), side=put(rp[..., 0]')
cut('''    draw_marks(img, B, P)
    ringm = ~solid & grow(solid)
''', '''    draw_marks(img, B, P)
    draw_heat(img, B, P, solid, reg, pi)
    ringm = ~solid & grow(solid)
''')
io = src[src.index("# ---------------------------------------------------------------- image i/o ---"):src.index("# -------------------------------------------------------------------- output --")]
src = src[:src.index("\nstrip = None\nfor dname, deg in DIRS:")] + "\n" + io
sys.argv = [sys.argv[0], "--", "--grow", "1.5", "--cell", opt("--cell", "136"), "--ss", opt("--ss", "4"), "--out", OUT_]
exec(compile(src, SRC, "exec"), globals())
V3 = lambda *a: np.array(a, dtype=float)

# --------------------------------------------------------------------------- metal that glows --
HOT = [ci(c) for c in ("601810", "8e2a12", "ce4216", "ff7a24", "ffb43a", "ffd86b", "fffbe6")]
TONE = {c: i for i, c in enumerate(C_B)}
TONE.update({C_SEAM: -1, C_G[0]: 1, C_G[1]: 2, C_G[2]: 3, C_G[3]: 4, C_V[0]: 0, C_V[1]: 1, ci("3a1a0b"): 0, ci("96501f"): 2})
STEP = {1: (0, 0, 1, 2, 3, 4), 2: (0, 1, 2, 3, 4, 5), 3: (1, 2, 3, 4, 5, 6)}          # how hot: what the groove, and each tone from dark to light, becomes
JOINT = {"AR": [(0, 0, 5.5)], "AL": [(0, 0, 5.5)], "SR": [(-1.0, 0, -4.0)], "SL": [(1.0, 0, -4.0)], "B": [(0, 0, 5.0), (0, 0, -8.0)], "W": [(0, 0, 3.0)], "H": [(0, 0, -1.0)],
         "GR": [(0, 0, 11.0)], "GL": [(0, 0, 11.0)]}
EYES = V3(0.0, -6.8, 5.6)


def slot_marks():
    """The slots under the core, before and behind: two on either side, where the plates of the belly are."""
    n0, out = len(MARKS), []
    for s_ in (-1, 1):
        for z0, x0, x1 in ((-3.0, 4.9, 7.6), (-5.0, 3.9, 6.0)):
            stroke(["abd0", "abd1", "torso"], "slot", line_((s_ * x0, z0), (s_ * x1, z0 + 0.5)))
            stroke(["loin0", "loin1", "torso"], "slot", line_((s_ * x0, z0), (s_ * x1, z0 + 0.5)), front=False)
    out = MARKS[n0:]
    del MARKS[n0:]
    return out


SLOTS = slot_marks()


def heat_up(img, where, lv):
    for y, x in zip(*np.nonzero(where)):
        t = TONE.get(int(img[y, x]))
        if t is not None:
            img[y, x] = HOT[STEP[lv][t + 1]]


def draw_heat(img, B, P, solid, reg, pi):
    C = P["C"]
    names = {n_: pi == ALLM.index(n_) for n_ in JOINT}
    lamp = solid & (reg == RI["light"]) & np.isin(pi, [ALLM.index(n_) for n_ in PIECES])
    if lamp.any():                         # the light inside: white in the middle
        lv = GLOW[C.get("lamp", 3)]
        img[lamp] = lv[1]
        img[lamp & shifted(lamp, 1, 0, False) & shifted(lamp, -1, 0, False) & shifted(lamp, 0, 1, False) & shifted(lamp, 0, -1, False)] = lv[0]
        img[solid & ~lamp & grow(lamp) & (img != C_LINE)] = lv[2]
        vent = lamp & np.isin(B["part"], [PN["glowR"], PN["glowL"]])          # under the caps: a hot throat behind two slats that lie along it
        x_, z_ = np.abs(B["pos"][..., 0]) / U + 3.0, B["pos"][..., 2] / U
        up = (z_ + 1.4 - 0.08 * x_) / (3.0 + 0.28 * x_)
        img[vent] = np.where(up > 0.66, HOT[4], np.where(up > 0.33, HOT[5], HOT[4]))[vent]
        img[vent & ((np.abs(up - 0.33) < 0.085) | (np.abs(up - 0.70) < 0.085))] = HOT[1]
    if C.get("slots"):
        M = P["M"]["B"]
        PB = [PN[n_] for n_ in ("abd0", "abd1", "loin0", "loin1", "torso", "pec0", "pec1", "scap0", "scap1")]
        lv = GLOW[C["slots"]]
        for mk in SLOTS:
            q = np.floor(project(xform(M, mk["pts"])))
            on = (mk["nn"] @ M[:3, :3].T) @ VIEW > 0.12
            px = []
            for i in range(len(q) - 1):
                if on[i] and on[i + 1]:
                    px += [v for v in thin(q[i], q[i + 1]) if v not in px]
            px = [(x, y) for x, y in px if B["solid"][y, x] and B["part"][y, x] in PB]
            for x, y in px:
                if B["solid"][y + 1, x] and B["part"][y + 1, x] in PB:
                    img[y + 1, x] = lv[2]
            for x, y in px:
                img[y, x] = lv[1]
    ht = C.get("heat")
    if ht:                                 # the joints: hottest where the light goes in, one step cooler with every few pixels
        for n_, me in names.items():
            for j in JOINT[n_]:
                d = np.linalg.norm(B["pos"] / U - V3(*j), axis=-1)
                for lv, r in ((1, 1.0), (2, 0.72), (3, 0.42)):
                    r_ = ht * r
                    ring = me & (d < r_) & ~lamp
                    if lv < 3:
                        ring &= d >= ht * (0.72 if lv == 1 else 0.42)
                    heat_up(img, ring, lv)
    if C.get("blaze"):                     # the light of its own eye on the mask
        me = names["H"]
        if (P["M"]["H"][:3, :3] @ V3(0, -1, 0)) @ VIEW > -0.3:
            slit = me & (reg == RI["void"])
            img[slit] = L_BODY
            at = B["pos"] / U                        # its two eyes, slanted as they are, each a blaze; the nose stays dark between them
            q = np.abs(at - EYES)
            up = at[..., 2] - (4.75 + 0.62 * (np.abs(at[..., 0]) - 1.2).clip(-0.6))
            bar = me & (q[..., 0] < C["bar"][0]) & (q[..., 0] > 0.95) & (B["part"] != PN["nose"]) & (up > -0.75) & (up < C["bar"][1]) & (at[..., 1] < -3.4)
            img[bar & (img != C_LINE)] = L_HEART
            slit |= bar | (B["part"] == PN["nose"])
            r = C["blaze"]
            d = np.linalg.norm(q * V3(0.62, 1.0, 1.0), axis=-1)
            for (y, x) in zip(*np.nonzero(me & (d < r) & ~slit)):
                t = TONE.get(int(img[y, x]))
                if t is not None and img[y, x] not in (L_HEART, L_BODY):
                    img[y, x] = (C_G[1], C_G[2], C_G[3], L_BODY, L_BODY, L_HEART)[t + 1] if d[y, x] < 0.62 * r else (C_G[0], C_G[0], C_G[1], C_G[2], C_G[3], C_G[3])[t + 1]


# ---------------------------------------------------------------------------------------------- the poses --
# Everything in the drawing board's own pixels, as in the model: tr = (yaw, pitch, roll) of the trunk about the spine, dz how far all above the greaves
# sinks, h = the helm's own turn (yaw, pitch, roll) and hd how far it is pushed, R / L = (wrist, the way the knuckles point), feet = (x, y, yaw).
FEET = (((-7.6, 1.4), -10), ((7.6, -1.4), 10))
WIDE = (((-10.5, 4.0), -24), ((10.4, -4.4), 19))
# facing nw its right arm, straight out, lies behind the helm: there it points a little across itself, as in its ordinary blow (BLOW_X, BLOW_Z)
ACROSS = {225: (13.0, -8.0, -3.0)}
PIV = V3(0.0, 0.0, 26.0)


def cap_open(deg):
    """The shoulder caps swing up off the plates under them, about their inner edge."""
    out = {}
    for n_, s_ in (("R", -1.0), ("L", 1.0)):
        h = V3(s_ * -4.6, 0.0, 0.6) * U
        out["cap" + n_] = T(h) @ R4(rot("y", -s_ * deg)) @ T(-h)
    return out


def stance(C, deg, across=0.0, tr=(0, 0, 0), dz=0.0, dy=0.0, h=None, hd=(0, 0, 0), R=None, L=None, feet=FEET, sR=(0, 0, 0), sL=(0, 0, 0), vent=0.0, **more):
    Mm = C["mats"]
    drop = T(V3(0, dy, dz) * U)
    TRK = drop @ T(PIV * U) @ R4(ypr(*tr)) @ T(-PIV * U)
    HLF = T(V3(0, 0.4 * dy, 0.7 * dz) * U) @ T(PIV * U) @ R4(ypr(tr[0] * 0.35, tr[1] * 0.4, tr[2] * 0.4)) @ T(-PIV * U)
    Mm["B"], Mm["W"] = TRK @ STILL["B"], HLF @ STILL["W"]
    Mm["SR"], Mm["SL"] = TRK @ T(V3(*sR) * U) @ STILL["SR"], TRK @ T(V3(*sL) * U) @ STILL["SL"]
    Hp = xform(TRK, V3(0.0, -2.0, 48.6) * U) / U + V3(*hd)
    Mm["H"] = mat(Hp, ypr(*(h if h is not None else tr)))
    for n_, a in (("R", R), ("L", L)):
        if a is None:
            Mm["A" + n_] = TRK @ STILL["A" + n_]
        else:
            Mm["A" + n_] = aim_fist(V3(*a[0]) + (across * V3(*ACROSS.get(deg, (0, 0, 0))) if n_ == "R" else 0.0), a[1])
        Mm["N" + n_] = Mm["A" + n_]
    for n_, ((x, y), yw) in zip("RL", feet):
        Mm["G" + n_] = mat((x, y, 0.0), ypr(yw, 0, 0))
    hide = set(EXTRA)
    if vent:
        C["loc"] = cap_open(vent)
        hide -= {"glowR", "glowL"}
    C.update(more)
    C["hide"] = tuple((hide | set(C.get("hide", ()))) - set(C.pop("show", ())))
    drift(C, ("GR", "GL"))                 # (a greave set forward is never drawn below the ground row: the model sees to that where it moves one)
    return C


FIST = ("fistR", "thumbR", "fing0R", "fing1R", "fing2R")
UPPER = ("W", "B", "SR", "SL", "AR", "AL", "NR", "NL", "H")
FIRING = dict(tr=(0, 15, 0), dz=-3.0, h=(0, -4, 0), hd=(0, -4.0, -0.5), R=((-27.0, 7.0, 19.5), (-0.30, 0.45, -0.85)), L=((27.0, 7.0, 19.5), (0.30, 0.45, -0.85)), feet=WIDE,
              eye=3, core=3, tn=3, tw=2, ta=2, blaze=4.4, bar=(5.4, 1.9), size=0.6)
BEAM_ = [
    dict(tr=(0, 7, 0), dz=-1.0, h=(0, 2, 0), hd=(0, -1.5, 0), R=((-22.5, 0.0, 21.0), (-0.10, 0.05, -1.0)), L=((22.5, 0.0, 21.0), (0.10, 0.05, -1.0))),
    dict(tr=(0, 12, 0), dz=-2.0, h=(0, -2, 0), hd=(0, -3.0, 0), R=((-25.0, 4.0, 21.0), (-0.20, 0.25, -0.95)), L=((25.0, 4.0, 21.0), (0.20, 0.25, -0.95)), eye=3, core=3, tn=3, blaze=2.6, bar=(4.6, 0.9)),
    dict(FIRING),
    dict(FIRING, shake=dict(H=(1, 0, 0), B=(0, 1, 0), SR=(1, 0, 0), SL=(1, 0, 0), AR=(-1, 0, 0), AL=(1, 0, 0))),
]
SHUT_IN = dict(tr=(0, 6, 0), dz=-3.0, h=(0, 5, 0), hd=(0, -1.0, -2.0), R=((-16.5, -8.0, 21.5), (0.28, 0.0, -1.0)), L=((16.5, -8.0, 21.5), (-0.28, 0.0, -1.0)), sR=(1.0, 0, 0), sL=(-1.0, 0, 0),
               vent=30.0, heat=7.0, slots=4, eye=3, core=2, tn=3, tw=2, ta=3, size=1.4)
STEAM_ = [
    dict(tr=(0, 3, 0), dz=-1.5, h=(0, 2, 0), hd=(0, -0.5, -1.0), R=((-18.0, -7.0, 21.5), (0.16, -0.05, -1.0)), L=((18.0, -7.0, 21.5), (-0.16, -0.05, -1.0)), vent=14.0, heat=4.5, slots=4, core=2, lamp=2, size=0.7),
    dict(SHUT_IN),
    dict(SHUT_IN, shake={m: (1, 0, 0) for m in ("W", "B", "SR", "SL", "AR", "AL", "H")}),      # (as one: plates that shift against each other shift their shadows too)
]
LIMP = dict(tr=(0, 25, 0), dz=-7.5, h=(4, 16, -6), hd=(0, -1.5, -4.5), R=((-21.5, -5.0, 16.2), (-0.04, -0.06, -1.0)), L=((21.0, -6.5, 15.8), (0.05, -0.04, -1.0)), sR=(0, 0, -1.5), sL=(0, 0, -1.5),
            feet=(((-9.5, 3.0), -18), ((9.0, -3.5), 14)), vent=22.0, heat=9.5, slots=4, lamp=4, eye=1, core=4, tn=4, tw=4, ta=4)
OVERHEAT_ = [
    dict(tr=(16, 17, 5), dz=-3.0, h=(6, 12, 7), hd=(0, -3.0, -1.0), R=((-20.0, -19.0, 24.0), (0.10, -0.70, -0.70)), L=((23.0, -14.0, 24.0), (0.25, -0.45, -0.85)), feet=(((-9.5, 5.0), -18), ((9.5, -6.0), 14)),
         vent=10.0, heat=7.0, slots=4, lamp=4, eye=2, core=2, tn=4, tw=4, ta=4),
    dict(LIMP),
    dict(LIMP, shake=dict(H=(0, 0, -1), B=(0, 0, -1), SR=(0, 0, -1), SL=(0, 0, -1), AR=(-1, 0, 0), AL=(1, 0, 0))),
    dict(tr=(0, 9, 0), dz=-2.5, h=(0, 8, 0), hd=(0, -1.0, -1.0), R=((-21.0, -6.5, 18.5), (-0.04, -0.10, -1.0)), L=((21.0, -6.5, 18.5), (0.04, -0.10, -1.0)), vent=6.0, heat=5.5, slots=4, lamp=4, eye=2, core=2, tn=4, tw=4, ta=4),
]
FIST_ = [
    dict(across=0.6, tr=(4, 3, 0), h=(0, 1, 0), R=((-20.5, -15.0, 31.0), (0.02, -0.85, -0.52)), L=((21.5, -2.0, 20.5), (0.05, 0.05, -1.0))),
    dict(across=1.0, tr=(14, 5, 0), dz=-1.0, h=(-3, 1, 0), R=((-18.5, -23.0, 36.5), (0.0, -1.0, 0.0)), L=((22.0, 3.0, 21.0), (0.10, 0.25, -1.0)), feet=WIDE, wrist=2.4, show=("sock",), ta=3, tn=2, core=3),
    dict(tr=(-24, -12, -4), dz=0.5, h=(-8, -8, -3), hd=(0, 1.0, 0), R=((-24.0, -8.0, 46.0), (-0.12, -0.82, 0.58)), L=((23.0, -13.0, 25.5), (0.20, -0.60, -0.80)), feet=WIDE, show=("sock",), hide=FIST, eye=3, core=3, ta=3, tn=3, size=1.0),
    dict(across=1.0, tr=(6, 2, 0), dz=-0.5, h=(-2, 0, 0), R=((-19.0, -19.0, 36.0), (0.0, -1.0, 0.03)), L=((22.0, 0.0, 21.0), (0.08, 0.12, -1.0)), feet=WIDE, show=("sock",), hide=FIST, lamp=2),
    dict(across=1.2, tr=(-13, -6, -2), dz=-0.5, h=(-5, -4, -2), R=((-20.5, -9.0, 37.0), (0.0, -1.0, 0.06)), L=((23.0, -9.0, 23.0), (0.14, -0.40, -0.90)), feet=WIDE, ta=3, core=3, rim={"AR": 2}),
    dict(tr=(2, 1, 0), h=(0, 0, 0), R=((-21.5, -7.5, 24.0), (0.0, -0.40, -0.92)), L=((21.5, -3.5, 21.0), (0.05, -0.05, -1.0))),
]


def spin(C, k):
    """Everything above the waist goes round the spine as one; the arms are straight out, a little behind."""
    TURN = R4(rot("z", -45.0 * k))
    stance(C, 0, tr=(0, 0, 0), dz=-1.0, h=(0, 0, 0), R=((-33.0, 1.6, 34.2), (-1.0, 0.10, 0.0)), L=((33.0, 1.6, 34.2), (1.0, -0.10, 0.0)), feet=(((-10.0, 1.0), -16), ((10.0, -1.0), 16)),
           eye=3, core=3, tn=3, tw=3, ta=3)
    for m in ("B", "SR", "SL", "AR", "AL", "NR", "NL", "H"):
        C["mats"][m] = TURN @ C["mats"][m]
    C["mats"]["W"] = R4(rot("z", (0, -6, -9, -6, 0, 6, 9, 6)[k])) @ C["mats"]["W"]          # the waist is dragged along a little, and comes back
    return C


MAKE = {"beam": BEAM_, "steam": STEAM_, "spin": [None] * 8, "overheat": OVERHEAT_, "fist": FIST_}


def move(clip, i, deg):
    C = base_pose()
    if clip == "spin":
        return pose(clip, i, deg, spin(C, i))
    S = dict(MAKE[clip][i])
    shake, wrist = S.pop("shake", {}), S.pop("wrist", 0.0)
    stance(C, deg, **S)
    if wrist:                              # the fist stands off its arm: the light between
        for n_ in FIST:
            C.setdefault("loc", {})[n_] = T((0, 0, -wrist * U))
    for m, (dx, dy, dz) in shake.items():  # whole pixels: not one pixel of a plate changes
        drift(C, (m,) + (("N" + m[1],) if m[0] == "A" else ()), dx, dy, dz, k=1)
    return pose(clip, i, deg, C)


def places(clip, P):
    M = P["M"]
    q = lambda m, v: [int(round(float(a))) for a in project(xform(M[m], V3(*v) * U)) - np.array([AX, BOT_ROW])]
    if clip == "beam":
        return dict(eye=q("H", EYES))
    if clip == "fist":
        return dict(wrist=q("AR", (0, 0, -1.2)), fist=q("AR", (0, 0, -4.6)))
    if clip in ("steam", "overheat"):
        return dict(vents=[q("SR", (-7.4, 0, 2.2)), q("SL", (7.4, 0, 2.2))])
    return {}


def lone_fist(deg):
    """The fist flying straight away from it, the stump it sits with still glowing behind."""
    C = base_pose()
    stance(C, deg, R=((0.0, 0.0, 30.0), (0.0, -1.0, 0.0)), show=("stump",), hide=("cuffR",))
    C["only"], C["lamp"] = {"AR", "NR"}, 2
    P = pose("lone", 0, deg, C)
    img = shade(cast(P["W"]), P)
    V = np.concatenate([p["V"] for p in PARTS if p["name"] in FIST])
    mid = np.round(project(xform(P["M"]["AR"], 0.5 * (V.min(0) + V.max(0))))).astype(int)
    out = img[mid[1] - 24:mid[1] + 24, mid[0] - 24:mid[0] + 24]
    assert out.shape == (48, 48) and (out >= 0).sum() == (img >= 0).sum()
    ys, xs = np.nonzero(out >= 0)
    print(f"[{UNIT}] fist flying {deg:3d}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
    return out


T1 = time.time()
points, room, seen, lone = {}, {}, set(), []
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    seat(deg)                              # seated on its row exactly as in its ordinary pictures
    P0 = pose("idle", 0, deg)
    im0 = to_rgba(shade(cast(P0["W"]), P0))
    was = os.path.join(HERE, "out_big", f"{UNIT}_{dname}.png")      # the same figure as in its ordinary pictures?
    if os.path.exists(was):
        a_ = load_rgba(was)
        o_ = (CELL - a_.shape[0]) // 2
        print(f"[{UNIT}] {dname} against the still:", int((a_ != im0[CELL - a_.shape[0]:, o_:o_ + a_.shape[0]]).any(-1).sum()), "pixels off")
    for clip in opt("--clips", ",".join(MAKE)).split(","):
        if clip not in MAKE or (clip == "spin" and dname != "s"):
            continue
        imgs = []
        for i in range(len(MAKE[clip])):
            P = move(clip, i, deg)
            img = shade(cast(P["W"]), P)
            imgs.append(to_rgba(img))
            seen |= set(np.unique(img[img >= 0]).tolist())
            ys, xs = np.nonzero(img >= 0)
            room[f"{dname} {clip} {i}"] = (int(min(xs.min(), CELL - 1 - xs.max())), int(ys.min()), int(BOT_ROW - ys.max()))
            at = places(clip, P)
            if at:
                points.setdefault(clip, {}).setdefault(dname, []).append(at)
        save_rgba(os.path.join(OUT_, f"{UNIT}_{dname}_{clip}.png"), np.concatenate(imgs, 1))
    if "--clips" not in A_ or "lone" in opt("--clips", ""):
        lone.append(to_rgba(lone_fist(deg)))
    print(f"[{UNIT}] {dname} done ({time.time() - T1:.0f}s)", flush=True)
if room:
    tight = [n for n, r in room.items() if min(r[0], r[1]) < 3 or r[2] < 0]
    if tight:
        print(f"[{UNIT}] WARNING less than three pixels of air, or below the foot row:", ", ".join(f"{n} {room[n]}" for n in tight))
    for k, what in enumerate(("sideways", "above", "below (against the foot row)")):
        w_ = min(room, key=lambda n: room[n][k])
        print(f"[{UNIT}] cell {CELL}, ground point ({int(AX)}, {BOT_ROW}); least room {what}: {room[w_][k]} ({w_})")
    print(f"[{UNIT}] colours: {len(seen)}")
if len(lone) == 8:
    save_rgba(os.path.join(OUT_, f"{UNIT}_fist.png"), np.concatenate(lone, 1))
if len(WANT) == 8 and "--clips" not in A_:
    json.dump(points, open(os.path.join(OUT_, f"{UNIT}_points.json"), "w"), separators=(",", ":"))
