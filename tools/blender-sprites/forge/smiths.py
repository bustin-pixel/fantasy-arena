"""Three smiths: a dwarf at his anvil, a masked giant with a sledge, a furnace that walks. MOCKUP.
Each takes a pose from its own timeline (SWING seconds long: lift, three blows, back to rest). Origin of the world = the middle of the anvil's face.
RUN  blender -b --factory-startup -P smiths.py -- <1|2|3> <seconds|idle name> ...  -> out/_t<n>_<arg>.png on a plain ground"""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feng import *

GP = {"k": "0b090d", "w": "f4ead0", "g": "b9b3a4", "b": "3f6f8a", "B": "8fc0d0", "f": "7e4530", "F": "a86b48", "l": "d39b70", "e": "f39128", "Y": "ffd978", "W": "fff6d2", "r": "7a1f14", "h": "c0ae9c", "H": "ebdfc8", "d": "645654"}
OVER = ("nose", "haft", "hhead", "hface", "hband", "palm", "fing", "moust")

# =================================================================== 1  the dwarf ===
# h = the hand, u = from it along the haft to the head, s = the way the face points, p = where the elbow points, sh = shoulder lifted, back = hips pushed back
_rest = dict(h=(-28.5, 7, 19.5), u=(-.10, .70, .70), s=(-.80, -.42, .40), p=(-1, .25, -.55), sh=0.0, back=0.0, lean=0.0, twist=0.0, nod=13.0, yaw=0.0, drop=0.0)
_eyes = dict(_rest, nod=3.0)                                                                  # looking down at the work: where every job starts
_dip = dict(_rest, h=(-28.5, 5, 18.5), lean=3.0, nod=3.0, drop=-1.2)
_lift = dict(h=(-24, 13, 41), u=(.02, .10, .99), s=(0, -.99, .10), p=(-1, .1, -.2), sh=2.0, back=0.0, lean=-2.0, twist=-8.0, nod=3.0, yaw=0.0, drop=.4)
# over the shoulder and down behind his head: the elbow by his ear, the haft across the shoulder, the hammer hanging behind
_top = dict(h=(-17.5, 40, 42), u=(.30, .84, .16), s=(0, -.18, .98), p=(-.62, -.70, .45), sh=3.5, back=0.0, lean=-9.0, twist=-17.0, nod=1.0, yaw=0.0, drop=1.0)
_deep = dict(_top, h=(-17.0, 41, 40), u=(.30, .84, -.12), s=(0, .14, .98), lean=-11.0, twist=-19.0, drop=1.4)
# before the last blow of better work he gathers himself: a slow draw further back
_coil = dict(_top, h=(-17.2, 41.5, 40.8), u=(.30, .84, .0), s=(0, .02, .98), lean=-12.5, twist=-20.5, drop=.2)
# and straight down in front: over the shoulder, out before his face, onto the billet
_over = dict(h=(-17, 21, 51), u=(.12, .22, .97), s=(0, -.97, .22), p=(-.8, -.6, .1), sh=4.0, back=0.0, lean=-4.0, twist=-8.0, nod=0.0, yaw=0.0, drop=1.0)
_fore = dict(h=(-15.5, 3, 41), u=(.22, -.56, .80), s=(0, -.80, -.56), p=(-1, -.2, -.3), sh=2.0, back=1.5, lean=4.0, twist=4.0, nod=-1.0, yaw=0.0, drop=0.0)
_down = dict(h=(-14.5, 3, 25), u=(.50, -.80, .30), s=(.1, -.3, -.95), p=(-.9, .2, -.5), sh=0.0, back=3.0, lean=8.0, twist=9.0, nod=-2.0, yaw=0.0, drop=-1.2)
_hit = dict(h=(-14.5, 8.5, 12.0), u=(.72, -.68, -.08), s=(0, 0, -1), p=(-.8, .4, -.6), sh=0.0, back=4.0, lean=10.0, twist=12.0, nod=-3.0, yaw=0.0, drop=-2.4)
_reb = dict(h=(-17.0, 6, 19.0), u=(.52, -.62, .58), s=(.1, -.5, -1), p=(-.9, .3, -.5), sh=0.0, back=3.0, lean=7.0, twist=8.0, nod=-1.0, yaw=0.0, drop=-1.2)
# after the last blow the hammer comes up past his face, over, and down onto the shoulder in one movement
_carry = dict(h=(-25, 2, 28), u=(.16, -.12, .98), s=(-.25, -.95, -.10), p=(-1, .2, -.5), sh=.6, back=1.0, lean=2.0, twist=2.0, nod=4.0, yaw=0.0, drop=.2)
_lay = dict(h=(-28.5, 5.5, 24), u=(-.08, .40, .91), s=(-.65, -.68, .25), p=(-1, .25, -.55), sh=.5, back=0.0, lean=-1.0, twist=-2.0, nod=8.0, yaw=0.0, drop=.4)
_sink = dict(_rest, h=(-28.7, 6.6, 18.6), lean=2.0, nod=11.0, drop=-.8)
FIRST1, GAP1, WIND1, TAIL1 = .80, .75, .40, 1.35                                                           # keep src/components/forge/smith.ts to these
def swing1():
    """up over the shoulder, three blows (a WIND1 longer draw before the last, which the game skips, plays or stretches), back to rest"""
    fall = lambda n: [(n - .20, "s", _deep), (n - .15, "i", _over), (n - .10, "l", _fore), (n - .05, "l", _down), (n, "l", _hit)]
    K = [(0, "s", _eyes), (.15, "s", _dip), (.35, "l", _lift), (.50, "o", _top)] + fall(FIRST1)
    for i in (0, 1): t = FIRST1 + GAP1 * i; K += [(t + .05, "l", dict(_hit)), (t + .15, "o", _reb), (t + .30, "l", _lift), (t + .45, "o", _top)] + ([(t + .45 + WIND1, "s", _coil)] if i else []) + fall(t + GAP1 + WIND1 * i)
    t = HITS1[-1]; return K + [(t + .10, "l", dict(_hit)), (t + .22, "o", _reb), (t + .50, "c", _carry), (t + .78, "c", _lay), (t + 1.02, "c", _sink), (t + TAIL1, "c", _rest)]
HITS1 = (FIRST1, FIRST1 + GAP1, FIRST1 + 2 * GAP1 + WIND1); KEYS1 = swing1(); SWING1 = HITS1[-1] + TAIL1
# his head between the approved poses, so it turns instead of jumping: nod, yaw, eyes, brow. a* look -> rest, b* rest -> glad, s* shaking it over a failure
HEADS1 = dict(a1=(5.5, 0, "down", 0), a2=(8.0, 0, "down", 0), a3=(10.5, 0, "open", 0), b1=(14.3, 1.3, "open", .3), b2=(15.7, 2.7, "open", .7), s1=(3.6, -4.5, "blink", -.4), s2=(4.0, -9.0, "blink", -.6), s3=(3.6, 4.5, "blink", -.4), s4=(4.0, 9.0, "blink", -.6))

EYE1 = {"open": ["kkkkkk", ".wbkw.", ".kkkk."], "down": ["kkkkkk", ".FFFF.", ".kbkk."], "blink": ["......", "kkkkkk", ".FFFF."], "glad": [".kkkk.", "kwbkwk", "......"], "squint": ["kkkkkk", ".kbkk.", "..FF.."]}


def dwarf(sc, t=None, idle="rest", hot=False):
    q = lerp_keys(KEYS1, t) if t is not None else {k: (v3(v) if isinstance(v, tuple) else v) for k, v in _rest.items()}
    br = 0.0; eye = "open"; brow = 0.0
    if t is None:
        if idle in ("breath", "gladup"): br = 1.0; q["h"] = q["h"] + [0, 0, .9]
        if idle == "blink": eye = "blink"
        if idle in ("glad", "gladup"): eye = "glad"; q["nod"] = 17.0; brow = 1.0; q["yaw"] = 4.0
        if idle == "look": eye = "down"; q["nod"] = 3.0
        if idle in HEADS1: q["nod"], q["yaw"], eye, brow = HEADS1[idle]
    else: eye = "squint" if any(-.04 <= t - h <= .12 for h in HITS1) else "open" if t > HITS1[-1] + .85 else "down"
    O = Fig(sc, (0, 25 + q["back"], -9 + q["drop"])); U = O.sub((0, 0, 0), rot("z", q["twist"]) @ rot("x", q["lean"]))
    # legs, boots, the long apron
    for sx in (-1, 1):
        O.add(tube([(sx * 10, 1, 0), (sx * 12, 0, -14 - q["drop"]), (sx * 12.5, 1, -24 - q["drop"])], lambda k: 9.0 - 1.8 * k, 12), "shirt", f"leg{sx}", paint=cloth(0, 7, .1), boost=-.06)
        O.add(ball(sx * 14, -4, -24.0 - q["drop"], 7.0, 9.6, 5.2, .85), "hide", f"boot{sx}", boost=.02); O.add(ring((sx * 13, 0, -17 - q["drop"]), 7.4, 1.5, "z"), "hide", f"cuffb{sx}", boost=.08)
    O.add(loft([(-21 - q["drop"], 16.5, 8.0, 0, -10, 2.6), (-8, 16.8, 8.0, 0, -11.2, 2.6), (4, 17.6, 8.4, 0, -11.8, 2.6)]), "hide", "skirt", paint=cloth(0, 11, .09), boost=.02)
    T = lambda geo, mat, name, **k: U.add(geo, mat, name, **k)
    z = br * .5
    T(loft([(-4, 20.5, 15.0, 0, 0, 2.3), (6, 22.4, 17.0, 0, -1.6, 2.3), (16, 22.6, 16.4, 0, -.8, 2.3), (26 + z, 22.0, 14.0, 0, 0, 2.2), (33 + z, 16, 11, 0, 0, 2.1), (38 + z, 9, 8, 0, -1, 2)]), "shirt", "trunk", paint=cloth(0, 9, .09))
    T(loft([(-3, 17.6, 8.8, 0, -11.4, 2.6), (6, 18.2, 9.0, 0, -12.6, 2.6), (17, 16.0, 8.6, 0, -10.8, 2.5), (27 + z, 11.5, 7.6, 0, -8.0, 2.3)]), "hide", "bib", paint=grime(.12, 3, .82, 4), boost=.06)
    for sx in (-1, 1): T(tube([(sx * 10, -13.5, 26 + z), (sx * 12, -8, 34 + z), (sx * 11, 2, 36.5 + z)], 2.3, flat=.6), "hide", f"strap{sx}", boost=.12, line=.8)
    T(loft([(-1, 22.0, 20.0, 0, -2.0, 2.4), (4.4, 22.8, 20.6, 0, -2.0, 2.4)]), "black", "belt", smooth=False, boost=.10, line=.8)
    T(box(-5.2, 5.2, -23.6, -21.0, -2, 5.6), "brass", "buckle", smooth=False, line=.6, paint=lambda R, N, P: dict(add=np.where((np.abs(R[:, 0]) < 2.8) & (np.abs(R[:, 2] - 1.8) < 1.9), -.42, .05)))
    # arms: rolled sleeves, bare forearms, leather at the wrist
    def arm(sx, S, H, pole, tag):
        E, H = ik(S, H, 17.5, 16.5, pole); limb(sc, S, E, H, (8.4, 6.0, 7.0, 4.4), ("flesh", "flesh"), tag=tag, paint=(grime(.1, 2.6, .9, 2), grime(.12, 2.4, .84, 5)))
        F = Fig(sc); d = unit(E - S); F.add(tube([S - d * 1.0, S + d * 8.6], lambda k: 9.6 - 1.0 * k, 14, bend=False), "shirt", f"sleeve{tag}", paint=cloth(2, 5, .1), line=1.2); F.add(tube([S + d * 7.6, S + d * 10.6], 9.0, 14, bend=False), "shirt", f"roll{tag}", boost=.14, line=.7)
        w = unit(H - E); F.add(tube([H - w * 8.0, H - w * 3.0], lambda k: 5.9 - .7 * k, 12, bend=False), "hide", f"bracer{tag}", boost=.10, line=.7)
        return H
    for sx in (-1, 1): T(ball(sx * 19.5, 0, 28.5 + z + (q["sh"] if sx < 0 else 0), 9.2, 9.0, 8.6), "shirt", f"shoulder{sx}", paint=cloth(0, 7, .08))
    H = arm(-1, U.w(-22, 0, 28 + z + q["sh"]), q["h"], q["p"], "r"); fist(sc, H, q["u"], tag="r")
    sc.head_at = hammer(sc, H, q["u"], q["s"], back=5.5, L=20.0, head=(5.8, 9.2, 5.4))
    G = v3(18.5, 5.5, 9.0) + [0, 0, br * .3]; H2 = arm(1, U.w(22, 0, 28 + z), G, (1, .3, -.6), "l"); td = unit(v3(-13.5, -8.0, -5.6)); fist(sc, H2, td, tag="l")
    TG = Fig(sc, grp="tongs")
    for k in (-1, 1): TG.add(tube([H2 - td * (9 - q["back"]) + v3(0, k * 1.6, k * 1.2), H2 + v3(0, k * 1.0, k * .6), H2 + td * 8 - v3(0, k * .9, k * .4), H2 + td * 12.0 - v3(0, k * 2.3, k * .6), H2 + td * 16.5 - v3(0, k * 1.2, 0)], .95, 7), "black", f"tong{k}", boost=.16, line=.4)
    if hot: billet(sc, (0, -1.0, .2), rot("z", 6))
    # the head
    A = rot("z", q["yaw"]) @ rot("x", -q["nod"]); hp = U.w(0, -5.0, 35.0 + br); HF = Fig(sc, hp, A); h = HF.add
    fk = grime(.13, 2.2, .90, 8)
    h(ball(0, 1.5, 13.0, 12.8, 12.6, 12.4, .95, 28, 16), "flesh", "skull", paint=lambda R, N, P: dict(add=fk(R, N, P)["add"] + np.where((np.hypot(R[:, 0] + 4, R[:, 2] - 23) < 2.6) & (R[:, 1] < 3), .16, 0.0) + np.where(np.abs(R[:, 0] - 5.5 - (R[:, 2] - 18) * .3) < .55, np.where((R[:, 2] > 16.5) & (R[:, 2] < 22), -.22, 0), 0)))
    for sx in (-1, 1):
        h(ball(sx * 13.0, 2.0, 9.5, 2.6, 3.8, 4.6), "flesh", f"ear{sx}", line=1.0, boost=.02)
        h(ball(sx * 7.0, -9.6, 6.8, 4.2, 3.6, 3.0), "flesh", "cheek", line=2.2, boost=.05)
        h(tube([(sx * 1.4, -12.6, 13.6 + brow * .6), (sx * 6.0, -12.6, 15.6 + brow * 1.6), (sx * 11.8, -8.6, 14.0 + brow)], lambda k: 2.5 - 1.0 * k, 9), "beard", f"brow{sx}", line=.8, boost=.08, paint=strands(1.6, .4, .16, sx))
        h(ball(sx * 11.0, -2.0, 3.0, 3.6, 7.0, 7.5), "beard", f"side{sx}", paint=strands(1.7, 1.2, .16, 3 + sx, 1), line=1.6)
    h(ring((-13.4, .8, 4.6), 2.0, .8), "brass", "earring", boost=.14)
    h(ball(0, -13.8, 8.2, 3.9, 4.4, 3.7), "flesh", "nose", line=.8, boost=.09)
    h(ball(0, -6.5, -3.0, 12.6, 8.0, 9.4, .95, 26, 14), "beard", "beard0", paint=strands(1.8, 1.4, .17, 2), line=2.2)
    h(ball(0, -9.8, -9.6, 9.6, 6.0, 7.4, .95, 24, 14), "beard", "beard1", paint=strands(1.8, 1.4, .17, 2), line=2.6)
    for sx in (-1, 1):
        h(tube([(sx * 1.0, -15.2, 4.6), (sx * 6.2, -15.0, 2.8), (sx * 10.6, -12.2, -2.2), (sx * 12.4, -10.6, -8.2)], lambda k: 3.1 * (1 - k) ** .6 + .5, 10), "beard", f"moust{sx}", paint=strands(1.5, .8, .15, 6), line=1.0, boost=.09)
        # two braids: they hang straight down whatever he does, in front of the apron, and always stop short of the anvil
        a0 = HF.w(sx * 4.4, -13.0, -11.6); kb = min(max((sc.R0 - float(np.interp(q["lean"], [3, 8], [8.3, 10.5])) - sc.at(a0)[1]) / .9063 / 13.6, .35), 1.0)
        def hang(d):
            p = a0 + v3(sx * d * .12, 0, -d * kb); l = U.R.T @ (p - U.w(0, 0, 0)); l[1] = min(l[1], float(np.interp(l[2], [6, 17, 27], [-24.0, -21.8, -18.0]))); return U.w(*l)
        B = Fig(sc)
        for i in range(3): B.add(ball(*hang(2.0 + i * 2.9), 2.8 - i * .16, 2.6 - i * .14, 2.2 * max(kb, .7)), "beard", f"braid{sx}{i % 2}", line=.5, boost=.09 if i % 2 else -.03)
        B.add(tube([hang(9.3), hang(11.4)], 2.5, 10, bend=False), "brass", f"bring{sx}", line=.4, boost=.10); B.add(tube([hang(11.4), hang(13.6)], lambda k: 2.1 - 1.4 * k, 8, bend=False), "beard", f"btip{sx}", line=.5)
    sp = lambda *p: sc.at(HF.w(*p)); sc.face = [(EYE1[eye], sp(-5.2, -12.2, 11.4), False), (EYE1[eye], sp(5.2, -12.2, 11.4), True)]
    return sc


# ============================================================ 2  the masked giant ===
# in his own frame he faces -y; feet at z = 0, the anvil's face 40 up and 45 ahead. b = the butt of the haft, u = towards the head
_g_rest = dict(b=(-9, -20, 66), u=(-.46, .36, .81), s=(-.62, -.66, -.05), hl=2.0, hr=10.5, lean=0.0, twist=-4.0, nod=6.0, yaw=-22.0, drop=0.0)
_g_dip = dict(b=(-9, -21, 63), u=(-.42, .30, .86), s=(-.4, -.8, .1), hl=2.0, hr=12.0, lean=6.0, twist=-8.0, nod=-4.0, yaw=-6.0, drop=-2.5)
_g_side = dict(b=(-3, -26, 82), u=(-.25, -.05, .97), s=(0, -.8, -.6), hl=3.0, hr=17.0, lean=2.0, twist=-14.0, nod=-4.0, yaw=0.0, drop=0.0)
_g_top = dict(b=(3, -10, 101), u=(-.22, .80, .56), s=(0, -.56, .83), hl=3.0, hr=12.0, lean=-9.0, twist=-10.0, nod=0.0, yaw=0.0, drop=1.0)
_g_mid = dict(b=(1, -27, 88), u=(-.05, -.62, .78), s=(0, -.78, -.62), hl=3.0, hr=11.0, lean=8.0, twist=2.0, nod=-8.0, yaw=0.0, drop=-1.0)
_g_hit = dict(b=(0, -12.5, 54.5), u=(0, -.99, -.10), s=(0, .1, -1), hl=3.0, hr=10.5, lean=24.0, twist=6.0, nod=-14.0, yaw=0.0, drop=-4.0)
_g_reb = dict(b=(0, -17, 58), u=(0, -.88, .47), s=(0, -.47, -.88), hl=3.0, hr=11.0, lean=18.0, twist=3.0, nod=-12.0, yaw=0.0, drop=-3.0)
def blows2():
    K = [(0, "s", _g_rest), (.22, "s", _g_dip), (.64, "s", _g_top), (.78, "s", dict(_g_top)), (.84, "i", _g_mid), (.90, "i", _g_hit)]
    for i in (1, 2):
        t = .90 + .75 * (i - 1); K += [(t + .05, "l", dict(_g_hit)), (t + .16, "o", _g_reb), (t + .34, "s", dict(_g_side, u=(-.15, -.45, .88), hr=14.0)), (t + .53, "s", _g_top), (t + .63, "s", dict(_g_top)), (t + .69, "i", _g_mid), (t + .75, "i", _g_hit)]
    return K + [(2.50, "l", dict(_g_hit)), (2.64, "o", _g_reb), (2.80, "s", dict(_g_side, u=(-.15, -.45, .88), hr=14.0)), (3.02, "s", _g_dip), (3.25, "s", _g_rest)]
KEYS2 = blows2(); HITS2 = (.90, 1.65, 2.40); SWING2 = 3.25; YAW2 = 45.0


def giant(sc, at=(-38, 14, -40), t=None, idle="rest", hot=False):
    q = lerp_keys(KEYS2, t) if t is not None else {k: (v3(v) if isinstance(v, tuple) else v) for k, v in _g_rest.items()}; br = 0.0; glow = 0.0
    if t is None:
        if idle in ("breath", "gladup"): br = 1.0
        if idle in ("glad", "gladup"): q["nod"], q["yaw"] = 11.0, -34.0; glow = .2
        if idle == "blink": glow = -.55
        if idle == "look": q["nod"], q["yaw"] = -12.0, 0.0
    O = Fig(sc, at, rot("z", YAW2)); dr = q["drop"]; HP = O.sub((0, 0, 50 + dr)); U = HP.sub((0, 0, 0), rot("z", q["twist"]) @ rot("x", q["lean"])); T = U.add; z = br * .6
    # stance: left foot forward
    for sx, fy in ((-1, 8), (1, -9)):
        hip, foot = HP.w(sx * 8, 0, -1), O.w(sx * 11, fy, 5); K, F = ik(hip, foot, 24.5, 24.5, O.R @ v3(sx * .25, -1, 0)); f = Fig(sc)
        f.add(tube([hip, K], lambda k: 9.6 - 2.0 * k, 14, bend=False), "shirt", f"thigh{sx}", paint=cloth(2, 9, .08)); f.add(tube([K, F], lambda k: 7.2 - 1.6 * k, 12, bend=False), "shirt", f"shin{sx}", line=2); f.add(tube([K * .45 + F * .55, F], lambda k: 7.4 - .8 * k, 12, bend=False), "hide", f"boot{sx}", boost=.05, line=.8)
        O.add(ball(sx * 11, fy - 5, 3.6, 5.8, 10.5, 4.2, .85), "hide", f"foot{sx}", boost=.05, line=1)
    HP.add(loft([(-37 - dr, 14.5, 7, 0, -9.5, 2.6), (-20, 14.0, 7.5, 0, -8.6, 2.6), (0, 13.6, 8.0, 0, -5.5, 2.6)]), "hide", "skirt", paint=cloth(0, 9, .12), boost=.03)
    T(loft([(-4, 13.5, 10, 0, 0, 2.3), (8, 14.0, 10.4, 0, 0, 2.3), (20, 17.5, 12.0, 0, 0, 2.3), (29 + z, 19.0, 11.5, 0, .6, 2.3), (35 + z, 14, 9, 0, 1, 2.1), (39 + z, 7, 6.5, 0, 0, 2)]), "flesh", "trunk", paint=grime(.12, 2.6, .86, 3))
    T(loft([(-4, 13.4, 7.4, 0, -5.6, 2.6), (10, 13.8, 7.6, 0, -5.8, 2.6), (22, 12.6, 7.4, 0, -6.6, 2.5), (30 + z, 9.0, 6.0, 0, -6.2, 2.3)]), "hide", "bib", paint=grime(.12, 3, .82, 4), boost=.05)
    T(loft([(-2.5, 14.8, 11.8, 0, -1.4, 2.4), (3, 15.0, 12.0, 0, -1.4, 2.4)]), "black", "belt", smooth=False, boost=.12, line=.8); T(ball(0, -14.0, .4, 4.2, 1.8, 4.2), "brass", "buckle", boost=.08, line=.7)
    T(tube([(-13, -8, 31 + z), (-3, -14, 20), (8, -13.5, 8), (13, -7, 0)], 2.3, flat=.55), "black", "harness", boost=.14, line=.7)
    for sx in (-1, 1): T(ball(sx * 17.5, 0, 30 + z, 8.8, 8.4, 7.8), "flesh", f"shoulder{sx}")
    T(loft([(27 + z, 10.8, 10.0, 18.5, 0, 2.3), (33 + z, 9.8, 9.2, 18, 0, 2.2), (38.5 + z, 5.4, 5.6, 16.5, 0, 2)]), "black", "pauldron", paint=worn(4), boost=.10, line=.8); T(loft([(26 + z, 11.4, 10.6, 18.7, 0, 2.3), (28.4 + z, 11.2, 10.4, 18.6, 0, 2.3)]), "brass", "paulrim", line=.6)
    # the sledge, then a hand at either place on it
    Bw = O.w(q["b"] + [0, 0, dr * .3]); Uw = unit(O.R @ q["u"]); Sw = O.R @ q["s"]; L = 33.0
    sc.head_at = hammer(sc, Bw, Uw, Sw, back=1.0, L=L, head=(7.0, 11.0, 6.4), r=1.8)
    for sx, hd in ((-1, q["hr"]), (1, q["hl"])):
        S = U.w(sx * 18.5, 0, 29.5 + z); E, H = ik(S, Bw + Uw * hd, 22, 21, O.R @ v3(sx * .9, .35, -.7)); limb(sc, S, E, H, (7.6, 5.4, 6.2, 4.4), ("flesh", "flesh"), tag=f"g{sx}", paint=(grime(.1, 2.6, .88, 2), None))
        w = unit(H - E); f = Fig(sc); f.add(tube([H - w * 15, H - w * 2.5], lambda k: 7.0 - 1.6 * k, 12, bend=False), "black", f"glove{sx}", boost=.10, line=.8, paint=grime(.12, 2.6, .8, 6)); f.add(tube([H - w * 16.4, H - w * 13.6], 7.5, 12, bend=False), "brass", f"glovetop{sx}", boost=-.04, line=.6)
        fist(sc, H, Uw, "black", 4.7, tag=f"g{sx}", n=unit(sc.VIEW + O.R @ v3(0, -.4, 0)))
    # leather hood, iron face
    A = O.R @ rot("z", q["yaw"]) @ rot("x", -q["nod"]); hp = U.w(0, -3.5, 38.0 + br); HF = Fig(sc, hp, A); h = HF.add
    h(loft([(-7, 13, 11, 0, 1, 2.2), (-2, 10.5, 9.5, 0, 1, 2.1), (3, 8.5, 8.5, 0, 1, 2)]), "hide", "cowl", paint=cloth(0, 6, .12), line=1)
    h(ball(0, 1.0, 10.5, 9.8, 10.4, 12.2, .95, 26, 16), "hide", "hood", paint=lambda R, N, P: dict(add=np.where(np.abs(R[:, 0]) < .7, -.2, 0) + grime(.1, 2.6, .85, 2)(R, N, P)["add"]), boost=.03)
    def mask(R, N, P):
        slit = (np.abs(np.abs(R[:, 0]) - 3.7) < 2.5) & (np.abs(R[:, 2] - 11.6 - np.abs(R[:, 0]) * .12) < 1.0); vent = (np.abs(R[:, 0]) < 4.4) & (R[:, 2] < 5.5) & (R[:, 2] > -.6) & (np.mod(R[:, 0] + 20.55, 2.2) < 1.0)
        ridge = np.abs(R[:, 0]) < .6; bolt = (np.hypot(np.abs(R[:, 0]) - 6.4, R[:, 2] - 18.4) < 1.0) | (np.hypot(np.abs(R[:, 0]) - 6.4, R[:, 2] - 2.2) < 1.0)
        return dict(mat=np.where(slit, MI["fire"], np.where(vent, MI["hole"], np.where(bolt, MI["brass"], MI["iron"]))), add=np.where(slit, .22 + glow * .5, np.where(ridge, .16, worn(6)(R, N, P)["add"])))
    h(ball(0, -2.4, 9.8, 8.9, 9.4, 12.0, .82, 26, 16), "iron", "mask", paint=mask, boost=.10, line=.8)
    h(loft([(14.0, 10.2, 10.6, 0, 0.4, 2.1), (16.0, 10.0, 10.4, 0, .4, 2.1)]), "black", "hband2", boost=.14, line=.6)
    if hot: billet(sc, O.w(0, -45, 40.2), rot("z", YAW2 - 60))
    sc.face = []
    return sc


# =========================================================== 3  the furnace golem ===
_f_rest = dict(h=(-41, -17, 8.0), d=(0, 0, -1), lean=0.0, twist=0.0, nod=4.0, yaw=0.0, drop=0.0)
_f_dip = dict(h=(-40, -18, 12.0), d=(0, 0, -1), lean=2.0, twist=2.0, nod=0.0, yaw=-4.0, drop=-1.0)
_f_top = dict(h=(-47, -8, 68), d=(.10, -.50, -.86), lean=-4.0, twist=-9.0, nod=2.0, yaw=-6.0, drop=1.0)
_f_mid = dict(h=(-20, -22, 40), d=(.12, -.25, -.96), lean=3.0, twist=2.0, nod=-4.0, yaw=0.0, drop=0.0)
_f_hit = dict(h=(-3, -21, 13.4), d=(0, 0, -1), lean=8.0, twist=9.0, nod=-7.0, yaw=0.0, drop=-2.5)
_f_reb = dict(h=(-7, -21, 21), d=(.05, -.06, -1), lean=6.0, twist=6.0, nod=-6.0, yaw=0.0, drop=-1.5)
def blows3():
    K = [(0, "s", _f_rest), (.15, "s", _f_dip), (.58, "s", _f_top), (.70, "s", dict(_f_top)), (.75, "i", _f_mid), (.80, "i", _f_hit)]
    for i in (1, 2):
        t = .80 + .75 * (i - 1); K += [(t + .05, "l", dict(_f_hit)), (t + .15, "o", _f_reb), (t + .52, "s", _f_top), (t + .64, "s", dict(_f_top)), (t + .70, "i", _f_mid), (t + .75, "i", _f_hit)]
    return K + [(2.40, "l", dict(_f_hit)), (2.52, "o", _f_reb), (2.85, "s", _f_dip), (3.00, "s", _f_rest)]
KEYS3 = blows3(); HITS3 = (.80, 1.55, 2.30); SWING3 = 3.00


def plates(vs, us=0, seed=1.0, r=1.0):
    """riveted sheets: seams at the heights vs and every us degrees, a rivet row beside each"""
    def fn(R, N, P):
        a = np.degrees(np.arctan2(R[:, 1], R[:, 0])); add = worn(seed, .09)(R, N, P)["add"]; rv = np.zeros(len(R), bool)
        for v in vs:
            add = np.where(np.abs(R[:, 2] - v) < .55, -.30, np.where(np.abs(R[:, 2] - v - 1.0) < .5, .14, add)); rv |= (np.abs(R[:, 2] - v + 2.6) < .75) & (np.mod(R[:, 0] + 60, 6.0) < 1.5)
        if us: m = np.mod(a + 720, us); add = np.where(m < 1.7, -.26, add)
        return dict(add=np.where(rv, .30, add))
    return fn


def golem(sc, at=(0, 26, -14), t=None, idle="rest", hot=False):
    q = lerp_keys(KEYS3, t) if t is not None else {k: (v3(v) if isinstance(v, tuple) else v) for k, v in _f_rest.items()}; br = 0.0; glow = .06; jaw = 0.0
    if t is None:
        if idle in ("breath", "gladup"): br = 1.2
        if idle in ("glad", "gladup"): q["nod"] = 10.0; glow = .30; jaw = 1.6
        if idle == "blink": glow = -.55
        if idle == "look": q["nod"], q["yaw"] = -8.0, 4.0
    else: glow = .30 if any(0 <= t - h <= .12 for h in HITS3) else .12
    O = Fig(sc, v3(at) + [0, 0, q["drop"]]); U = O.sub((0, 0, 0), rot("z", q["twist"]) @ rot("x", q["lean"])); T = U.add; b = br
    # the boiler of a body
    T(loft([(-30, 30, 20, 0, 0, 2.5), (-10, 34, 23, 0, 0, 2.5), (10, 39, 26, 0, 0, 2.5), (30 + b, 42, 26, 0, 0, 2.5), (46 + b, 38, 23, 0, 0, 2.4), (56 + b, 26, 17, 0, 0, 2.2), (60 + b, 14, 11, 0, 0, 2)], 40), "black", "boiler", paint=plates((-8, 44), 0, 2), boost=.06)
    # the furnace door in his belly
    cy, cz = -26.5, 18.0; D = U.sub((0, cy, cz + b * .5), rot("x", 4))
    D.add(move(loft([(0, 17.5, 17.5, 0, 0, 2), (1.0, 17.5, 17.5, 0, 0, 2)], 40), 0, 0, 0, R=rot("x", 90)), "fire", "fire", False, cast=False, ink=False, line=9)
    D.add(ring((0, -1.0, 0), 18.6, 2.6, "y", 40), "brass", "doorrim", paint=lambda R, N, P: dict(add=np.where(np.mod(np.degrees(np.arctan2(R[:, 2], R[:, 0])) + 367.5, 30) < 9, .26, 0.0)), line=.6, boost=.04)
    for i, x in enumerate((-10.8, -5.4, 0, 5.4, 10.8)): hh = math.sqrt(17.6 ** 2 - x * x); D.add(tube([(x, -2.8, -hh), (x, -4.2, 0), (x, -2.8, hh)], 1.05, 8), "black", f"bar{i}", line=.5, boost=.02)
    D.add(tube([(-17.4, -3.6, 0), (0, -5.2, 0), (17.4, -3.6, 0)], 1.35, 8), "black", "barx", line=.5, boost=.10); D.add(ball(0, -5.6, 0, 3.4, 2.0, 3.4), "brass", "latch", line=.6, boost=.10)
    for sx in (-1, 1): D.add(box(sx * 21 - 2.6, sx * 21 + 2.6, -3, 1.5, -6, 6), "iron", f"hinge{sx}", False, line=.6, boost=.05)
    # vents of light up his chest, and the chimneys on his back
    for sx in (-1, 1):
        for i in range(3): T(move(box(-5.5, 5.5, -1.2, 1.2, -.9, .9), sx * (17 - i * 1.4), -25.0 + i * .9, 42.5 + i * 3.4 + b, R=rot("y", sx * -10)), "fire", f"vent{sx}{i}", False, cast=False, line=.5, paint=lambda R, N, P: dict(add=np.full(len(R), -.12)))
        x = sx * 33; T(loft([(40, 8.4, 8.4, x, 19, 2), (76, 7.4, 7.4, x, 21, 2), (78, 9.6, 9.6, x, 21, 2), (83, 9.6, 9.6, x, 21, 2), (83.1, 6.4, 6.4, x, 21, 2), (76.5, 6.0, 6.0, x, 21, 2)], 22), "iron", f"stack{sx}", paint=plates((60,), 0, 5), line=.8, boost=-.02)
        T(ring((x, 21, 78.5), 9.4, 1.0, "z", 24), "brass", f"stackrim{sx}", line=.5)
    # arms
    def garm(sx, hand, pole, tag):
        S = U.w(sx * 44, 0, 42 + b); E, H = ik(S, hand, 31, 31, pole); f = Fig(sc); d, e = unit(E - S), unit(H - E)
        f.add(tube([S, E], 6.6, 14, bend=False), "iron", f"rod{tag}", boost=.02, line=1.0); f.add(tube([S + d * 6, S + d * 21], lambda k: 9.4 - .6 * k, 14, bend=False), "black", f"uarm{tag}", boost=.10, line=.8, paint=worn(4))
        f.add(ball(*E, 8.4, 8.4, 8.4), "brass", f"joint{tag}", line=.8, boost=-.05)
        f.add(tube([E + e * 4, E + e * 12, E + e * 25], lambda k: np.interp(k, [0, .4, 1], [9.0, 11.6, 9.0]), 16, bend=False), "black", f"farm{tag}", boost=.10, line=.8, paint=worn(8)); f.add(tube([E + e * 21.5, E + e * 25.5], 10.2, 16, bend=False), "brass", f"cuff{tag}", line=.6)
        # a great round pauldron
        W = Fig(sc, U.w(sx * 45, 0, 44 + b), U.R @ rot("y", sx * 16)); W.add(ball(0, 0, 0, 18.5, 17.5, 16.5, .9, 28, 16), "black", f"paul{tag}", paint=plates((4,), 0, 7), boost=.10, line=1); W.add(loft([(-7.5, 19.4, 18.4, 0, 0, 2.1), (-3.5, 19.8, 18.8, 0, 0, 2.1)], 30), "brass", f"paulrim{tag}", line=.7)
        W.add(tube([(sx * 5, -4, 14), (sx * 7, -5, 22)], lambda k: 3.4 * (1 - k) + .4, 9, bend=False), "iron", f"spike{tag}", line=.6, boost=.12)
        return H
    d = unit(q["d"]); h = v3(q["h"]); H = garm(-1, h - d * 11, (-1, .5, -.1), "r")
    F = Fig(sc, h, basis((0, 1, 0), d), "fistblock")                                          # local y = the way it strikes
    F.add(box(-12.5, 12.5, -9.5, 7.0, -10, 10), "iron", "block", False, worn(12), boost=.06); F.add(box(-14, 14, 5.4, 10.4, -11.4, 11.4), "iron", "blockface", False, worn(15), boost=.12, line=.5); F.add(box(-14, 14, -11.5, -7.4, -11.4, 11.4), "brass", "blockband", False, line=.5, boost=.02)
    for sx in (-1, 1): F.add(ball(sx * 8.2, 0, -10.4, 1.7, 2.0, 1.2, U=10, Vn=8), "brass", f"stud{sx}", boost=.1, line=.4); F.add(ball(sx * 8.2, 0, 10.4, 1.7, 2.0, 1.2, U=10, Vn=8), "brass", f"stub{sx}", boost=.1, line=.4)
    G = v3(29, -19, 15 + br * .3); H2 = garm(1, G + [5, 5, 6], (1, .5, -.2), "l"); w = Fig(sc, grp="smith"); w.add(ball(*(G + [2, 2, 3]), 7.0, 7.0, 7.0), "iron", "wrist", line=.8)
    for i, off in enumerate(((-2, -5, 4.5), (0, 3.5, 5.0), (3, -4, -4.0))):
        p = G + v3(off); tip = v3(12.5, -20 + (i - 1) * 2.4, 3.4 + (1.2 if i < 2 else -2.6)); w.add(tube([G + [2, 2, 3], p + [-3, 0, 2], p * .45 + tip * .55 + [0, 0, 3.0 if i < 2 else -1.0], tip], lambda k: 3.2 - 1.3 * k, 9), "iron", f"claw{i}", line=.6, boost=.10)
    if hot: billet(sc, (0, -21, .2), L=11)
    # the head: a helm sunk between the shoulders
    A = rot("z", q["yaw"]) @ rot("x", -q["nod"]); HF = Fig(sc, U.w(0, -7.0, 57.0 + b), A); k = HF.add
    k(loft([(-6, 17, 15, 0, 0, 2.4), (-1, 19.5, 17, 0, 0, 2.4), (2, 18.5, 16, 0, 0, 2.4)], 32), "brass", "collar", line=.8, boost=-.04)
    k(loft([(-2, 12.0, 12.0, 0, 0, 3.0), (8, 13.8, 13.2, 0, 0, 3.0), (16, 13.6, 13.2, 0, 0, 3.0), (22, 11.0, 11.0, 0, .6, 2.6), (25, 5.0, 6.0, 0, 1, 2.2)], 36), "iron", "helm", paint=plates((14.6,), 0, 3), boost=.06, line=1)
    k(tube([(0, -13.6, 14.0), (0, -12.6, 21), (0, -4, 27.0), (0, 8, 24)], 1.7, 8), "brass", "crest", line=.6, boost=.04)
    for sx in (-1, 1):
        k(move(box(-4.6, 4.6, -1.6, 1.6, -1.7, 1.7), sx * 6.3, -12.9, 11.2, R=rot("y", sx * -13)), "fire", f"eye{sx}", False, cast=False, line=.4, paint=lambda R, N, P: dict(add=np.clip(.10 + glow * .8 - np.abs(R[:, 0]) * .03, -.5, .34)))
        k(move(box(-6.6, 6.6, -2.4, 2.4, -1.5, 1.5), sx * 6.6, -13.3, 14.6, R=rot("y", sx * -13)), "black", f"lid{sx}", False, line=.5, boost=.18)
        k(tube([(sx * 13, -1, 10), (sx * 17, -1, 12), (sx * 18.5, -1, 19), (sx * 16.5, -1, 25)], lambda u: 3.4 * (1 - u) + .7, 9), "iron", f"horn{sx}", line=.7, boost=.10)
    J = HF.sub((0, -1, 5.0 - jaw), rot("x", 0))                                               # a shovel of a jaw with fire between its teeth
    k(box(-8.6, 8.6, -13.8, -11.8, 1.2 - jaw, 6.2), "fire", "mouth", False, cast=False, line=.5, paint=lambda R, N, P: dict(add=np.full(len(R), -.10 + glow * .6)))
    J.add(loft([(-9, 9.0, 9.0, 0, -3.5, 3.0), (-3, 13.0, 13.4, 0, -2.4, 3.0), (-1.4, 13.2, 13.6, 0, -2.4, 3.0)], 32), "black", "jaw", False, paint=worn(9), boost=.14, line=.6)
    for i in range(5): x = (i - 2) * 4.1; J.add(tube([(x, -14.8, -2.4), (x, -14.6, 1.8)], lambda u: 1.5 - .9 * u, 7, bend=False), "steel", f"tooth{i}", line=.4, boost=.02)
    sc.face = []
    return sc


def paint_over(sc, img, x0, y0):
    """the painted eyes, kept behind whatever crosses them"""
    if not sc.face: return img
    base = img.copy(); OW = sc.idx[0]; ids = [i for i, p in enumerate(sc.parts) if p["name"].startswith(OVER)]; over = np.isin(OW, ids)
    for art, (c, r), fl in sc.face: stamp(img, art, int(math.floor(c + .5)) - len(art[0]) // 2 - x0, int(math.floor(r + .5)) - 1 - y0, GP, fl)
    img[over] = base[over]; return img


SMITH = {1: (dwarf, KEYS1, HITS1, SWING1), 2: (giant, KEYS2, HITS2, SWING2), 3: (golem, KEYS3, HITS3, SWING3)}
VIEWBOX = {1: (-62, 0, 62, 130, 92), 2: (-98, 0, 62, 170, 128), 3: (-90, 0, 90, 150, 112)}

if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; n = int(A[0]); fn = SMITH[n][0]; x0, y0, x1, y1, R0 = VIEWBOX[n]
    for a in A[1:]:
        t0 = time.time(); sc = Scene(25); sc.R0 = R0; sc.amb, sc.key_i = .15, .22; sc.lamp((-60, -20, 60), 1.0, 70); sc.lamp((30, -90, 20), .45, 80, True, False); sc.lamp((70, -10, 70), .3, 50, False, False)
        num = a.replace(".", "").isdigit(); kw = dict(t=float(a), hot=True) if num else dict(idle=a)
        if n == 1: anvil(sc, (0, -3, 0), 1.0, stump=11)
        if n == 2: anvil(sc, tuple(v3(-38, 14, -40) + rot("z", YAW2) @ v3(0, -45, 40)), 1.0, stump=15, R=rot("z", -20))
        if n == 3: anvil(sc, (0, -21, 0), 1.3, stump=0)
        fn(sc, **kw); img = paint_over(sc, sc.render(x0, y0, x1, y1), x0, y0); png(os.path.join(OUT, f"_t{n}_{a}.png"), img); print("ok", n, a, round(time.time() - t0, 1), "s")
