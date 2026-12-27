"""Every pose of the mimic. Sprite pixels, body space: -y in front of it, z up; for a limb x counts outwards from the middle."""
import copy, math

R1 = 1 / math.cos(math.radians(30))                       # one row of the picture, as height
BASE = dict(box=(0, 0, 61), rot=(0, 0, 0), lid=21, teeth=True, ph=dict(rune=2, eye="c", star=0),
            armR=dict(w=(29, 3, 14), d1=(0.50, 0.10, 0.86), pole=(1.0, 0.5, 0.2), hand=("floor", 4)),
            armL=dict(w=(27, 4, 14), d1=(0.62, 0.30, 0.72), pole=(1.0, 0.1, 0.3), hand=("floor", 10)),
            legR=dict(a=(10, 5, 5), pole=(-0.55, 0.9, 0), hx=10, yaw=14),
            legL=dict(a=(12, 8, 5), pole=(0.8, 0.7, 0), hx=11, yaw=24))


def fill(p):
    """A pose is what differs from the still."""
    P = copy.deepcopy(BASE)
    for k, v in p.items():
        if isinstance(v, dict) and isinstance(P.get(k), dict): P[k].update(copy.deepcopy(v))
        else: P[k] = copy.deepcopy(v)
    return P


def both(**k): return dict(armR=dict(k), armL=dict(k))
def legs(**k): return dict(legR=dict(k), legL=dict(k))


STILL = {}
CLIPS, MOVES = {}, {}

# ---- idle: it hangs between its limbs and breathes; one finger taps, twice; the lid lifts a crack
CLIPS["idle"] = [dict(box=(0, 0, 61 + r * R1), lid=l, armR=dict(hand=("floor", 4, {1: t}))) for r, l, t in
                 ((0, 21, 0), (0, 21, 0), (-1, 21, 5), (-1, 24, 0), (-2, 29, 5), (-2, 32, 0), (-1, 29, 0), (-1, 24, 0))]

# ---- walk: right hand with left foot, left hand with right foot; long crooked strides, the chest swinging between them
DUTY = 0.625


def step(p, y, reach, lift):
    p %= 1.0
    if p <= DUTY: return y - reach + 2 * reach * p / DUTY, 0.0
    t = (p - DUTY) / (1 - DUTY); e = t * t * (3 - 2 * t); return y + reach - 2 * reach * e, lift * math.sin(math.pi * t) ** 0.8


def stride(i):
    q = i / 8; P = dict(lid=(27, 24, 19, 21)[i % 4], box=((0, 1, 2, 1, 0, -1, -2, -1)[i], 0, 60 + (-3, -1, 1, 0)[i % 4] * R1), rot=(0, 0, (0, 4, 4, 0, 0, -4, -4, 0)[i]))
    for k, ph, x in (("armR", 0.0, 30), ("armL", 0.5, 29)):
        y, z = step(q + ph, 5.8, 11, 15); P[k] = dict(w=(x - (y + 5) * 0.2 + z * 0.25, y, 14 + z), pole=(0.7, 0.7, 0.25), hand=("floor", 4, {}, 0, z))
    for k, ph, x in (("legR", 0.56, 10), ("legL", 0.06, 12)):
        y, z = step(q + ph, 5, 12, 12); P[k] = dict(a=(x + z * 0.4, y, 5 + z), pitch=(0 if z == 0 else 26 if y > 6 else -8))
    return P


CLIPS["walk"] = [stride(i) for i in range(8)]

# ---- attack: rears back, gapes, and throws the whole chest down on its victim. Hands and feet never leave their places
LOWA = dict(armR=dict(d1=(0.55, 0.35, 0.80), pole=(0.75, 0.55, 0.5)), armL=dict(d1=(0.65, 0.30, 0.75), pole=(0.70, 0.60, 0.4)), legR=dict(pole=(0.45, 0.8, 0.5)), legL=dict(pole=(0.8, 0.6, 0.4)))
LICK = [(0, 4, 8), (0, -3, 19), (1, -12, 24), (3, -19, 19), (4, -23, 11)]
CLIPS["attack"] = [STILL, dict(box=(0, 8, 64), rot=(0, -12, 0), lid=48), dict(box=(0, 13, 69), rot=(0, -20, 0), lid=108, tongue=LICK),
                   dict(box=(0, -32, 24), rot=(0, 22, 0), lid=0, **LOWA), dict(box=(0, -32, 24 - R1), rot=(0, 22, 0), lid=0, **LOWA), dict(box=(0, -27, 30), rot=(0, 18, 0), lid=8, **LOWA),
                   dict(box=(0, -8, 50), rot=(0, 9, 0), lid=16), STILL]

# ---- death: the knees go, it drops, tips over on its left side, the lid breaks off; the limbs curl up like a dead spider's
CURL = dict(armR=dict(sx=20, e1=(-30, 19, 57), e2=(-46, 20, 18), w=(-24, -8, 12), hand=("free", (0.45, -0.75, -0.45), (-0.4, 0.1, 0.9), 0.7, (35, 55, 45))),
            armL=dict(sx=16, e1=(-34, 16, 10), e2=(-51, 9, 47), w=(-26, 4, 20), hand=("free", (0.55, -0.35, -0.75), (-0.8, 0.1, -0.5), 0.6, (45, 65, 50))),
            legR=dict(hx=10, kn=(-33, 27, 52), a=(-30, 21, 17), pitch=62, yaw=-40), legL=dict(hx=10, kn=(-39, 27, 17), a=(-12, 35, 31), pitch=48, yaw=70))
DEAD = dict(box=(4, 2, 9), rot=(-32, 0, 92), lid=0, lidoff=((33, -5, 9.5), (28, 188, 8)), eyes=False, ph=dict(rune=0, eye="x", star=0), **CURL)
BUCK = dict(armR=dict(d1=(0.6, 0.5, 0.65), pole=(0.35, 0.3, 0.9)), armL=dict(d1=(0.6, 0.55, 0.6), pole=(0.35, 0.3, 0.9)), legR=dict(hx=14, pole=(0.8, 0.4, 0.7)), legL=dict(hx=14, pole=(0.8, 0.4, 0.7)))
CLIPS["death"] = [dict(box=(0, 3, 63), rot=(0, -10, 0), lid=62, tongue=LICK),
                  dict(box=(1, 1, 48), rot=(0, 4, 8), lid=48, tongue=LICK, **LOWA),
                  dict(box=(2, 0, 28), rot=(-4, 2, 16), lid=56, tongue=LICK, **LOWA),
                  dict(box=(3, 0, 9), rot=(-10, 0, 30), lid=78, eyes=False, ph=dict(rune=1, eye="h", star=0), armR=BUCK["armR"], armL=dict(BUCK["armL"], sx=13), legL=BUCK["legL"], legR=dict(hx=14, a=(22, -2, 5), pole=(0.55, 0.25, 1.6))),
                  dict(box=(4, 1, 12), rot=(-22, 0, 66), lid=0, lidoff=((30, -4, 28), (10, 120, 20)), eyes=False, ph=dict(rune=0, eye="x", star=0),
                       armR=dict(sx=20, e1=(-36, 17, 57), e2=(-56, 21, 21), w=(-44, -10, 17), hand=("free", (-0.1, -0.85, -0.35), (-0.3, -0.3, 0.9), 0.9, (20, 35, 30))),
                       armL=dict(sx=16, e1=(-30, 14, 8), e2=(-50, 14, 46), w=(-37, 1, 18), hand=("free", (-0.2, -0.7, -0.6), (-0.5, -0.4, 0.7), 0.8, (25, 40, 35))),
                       legR=dict(hx=10, kn=(-36, 28, 48), a=(-36, 18, 14), pitch=45, yaw=-10), legL=dict(hx=10, kn=(-36, 24, 15), a=(-15, 36, 32), pitch=30, yaw=50)),
                  dict(DEAD, rot=(-32, 0, 98), lidoff=((33, -5, 11.5), (24, 172, -4)), armR=dict(CURL["armR"], e2=(-48, 21, 20), w=(-26, -7, 14)), legR=dict(CURL["legR"], a=(-31, 21, 19))),
                  DEAD, DEAD]

# ---- wake, from the south: the shut chest bites, then gets up
SHUT = dict(box=(0, 0, 0), lid=0, teeth=False, armR=None, armL=None, legR=None, legL=None, ph=dict(rune=1, eye="c", star=0))
NOLEG = dict(legR=None, legL=None)
WAKE = [SHUT, dict(SHUT, teeth=True, lid=22), dict(SHUT, teeth=True, box=(0, -3, 4), rot=(0, 22, 0), lid=110, tongue=[(0, 4, 8), (0, -4, 19), (-1, -13, 24), (-3, -21, 18), (-4, -25, 9)]),
        dict(SHUT, teeth=True, box=(0, -4, 3), rot=(0, 16, 0), lid=0),
        dict(SHUT, teeth=True, box=(0, 0, 3 * R1), lid=9, armR=dict(mode="fingers", w=(17, 0, 2), f=[(-5, -11, 13), (-2, -7, 17), (0, -3, 18), (2, 1, 14)]), armL=dict(mode="fingers", w=(17, 0, 2), f=[(-5, -10, 15), (-2, -6, 18), (0, -2, 16), (2, 2, 13)])),
        dict(box=(0, 0, 10), lid=14, **NOLEG, armR=dict(d1=(0.42, 0.2, 0.9), pole=(0.55, 0.85, 0.1), w=(35, 1, 9), hand=("floor", 8, {}, 0.7)), armL=dict(d1=(0.5, 0.3, 0.8), pole=(0.6, 0.8, 0.0), w=(34, 3, 9), hand=("floor", 14, {}, 0.7))),
        dict(box=(0, 0, 32), rot=(0, 0, -5), lid=21, **NOLEG, armR=dict(d1=(0.42, 0.2, 0.9), pole=(0.55, 0.85, 0.2), w=(33, 2, 13)), armL=dict(d1=(0.5, 0.3, 0.8), pole=(0.5, 0.85, 0.2), w=(32, 3, 13))),
        dict(box=(0, 0, 42), rot=(0, 0, 6), lid=16, legL=None, legR=dict(pole=(0.5, 0.8, 0)), armR=dict(w=(32, 2, 14), pole=(0.75, 0.7, 0.2)), armL=dict(w=(30, 3, 14), d1=(0.5, 0.3, 0.8), pole=(0.6, 0.8, 0.2))),
        dict(box=(2, 0, 53), rot=(0, 0, -6), lid=21, armR=dict(w=(30, 3, 14)), armL=dict(w=(29, 4, 14))),
        dict(box=(0, 0, 66), lid=10), dict(box=(0, 4, 64), rot=(0, -8, 0), lid=108, tongue=[(0, 4, 8), (0, -2, 20), (2, -10, 27), (4, -18, 26), (6, -24, 17)]), dict(box=(0, 0, 60), lid=30)]

# ---- the moves
COIL = [(0, 5, 8), (0, -2, 18), (3, -8, 24), (4, -4, 30), (-1, 0, 28), (-3, -5, 25)]
MOVES["tongue"] = [dict(box=(0, 9, 64), rot=(0, -14, 0), lid=44), dict(box=(0, 13, 63), rot=(0, -18, 0), lid=92, tongue=COIL, tw=4.6), dict(box=(1, 13, 63 + R1), rot=(0, -18, 0), lid=96, tongue=[(x + (1.2 if i > 2 else 0), y, z + (0.8 if i > 2 else 0)) for i, (x, y, z) in enumerate(COIL)], tw=4.6),
                   dict(box=(0, -30, 40), rot=(0, 44, 0), lid=122, **LOWA), dict(box=(0, 20, 50), rot=(0, -20, 0), lid=74, legR=dict(pole=(0.5, 0.8, 0.2))), dict(box=(0, -2, 57), rot=(0, 10, 0), lid=0)]
CLAMP = dict(d1=(0.72, 0.25, 0.65), pole=(0.75, 0.25, 0.75), w=(9, -8, 38), hand=("free", (-0.12, -0.80, -0.60), (0.0, -0.55, 0.80), 0.9, (18, 38, 22)))
FOLD = dict(legR=dict(a=(25, -4, 5), hx=19, pole=(0.7, 0.6, 0.6), yaw=26), legL=dict(a=(26, -2, 5), hx=19, pole=(0.7, 0.6, 0.6), yaw=30))
FLUNG = dict(d1=(0.80, 0.10, 0.60), pole=(0.2, 0.3, 1.0), w=(66, -4, 74), hand=("free", (0.62, -0.20, 0.78), (0.1, 0.95, 0.2), 1.5, (8, 16, 14)))
SPLAY = dict(legR=dict(a=(38, 2, 5), hx=19, pole=(0.5, 0.5, 0.9), yaw=40), legL=dict(a=(40, 5, 5), hx=19, pole=(0.5, 0.5, 0.9), yaw=46))
LIMP = dict(d1=(0.90, 0.30, 0.15), pole=(0.25, 0.60, 0.70), w=(56, -8, 6), hand=("free", (0.55, -0.80, -0.10), (0.05, 0.1, -1.0), 1.0, (14, 26, 22)))
LOLL = [(0, 4, 8), (0, -4, 19), (2, -13, 22), (4, -18, 14), (5, -20, 5)]
MOVES["shut"] = [dict(box=(0, 0, 17), lid=12, **FOLD, armR=dict(d1=(0.6, 0.65, 0.45), pole=(0.5, -0.1, 0.9), w=(36, -2, 13)), armL=dict(d1=(0.65, 0.65, 0.40), pole=(0.5, -0.1, 0.9), w=(35, 0, 13))),
                 dict(box=(0, 0, 7), lid=0, **FOLD, armR=CLAMP, armL=dict(CLAMP, w=(10, -7, 38))), dict(box=(1, 0, 7 + R1), lid=0, **FOLD, armR=dict(CLAMP, w=(8, -8, 38 + R1)), armL=dict(CLAMP, w=(11, -7, 38 + R1))),
                 dict(box=(0, -2, 20), rot=(0, 10, 0), lid=122, **SPLAY, armR=FLUNG, armL=dict(FLUNG, w=(63, -2, 80)), tongue=LICK),
                 dict(box=(0, 0, 9), rot=(0, 4, 0), lid=98, **SPLAY, armR=LIMP, armL=dict(LIMP, w=(54, -5, 6)), tongue=LOLL), dict(box=(0, 0, 9 + R1), rot=(0, 4, 0), lid=90, **SPLAY, armR=LIMP, armL=dict(LIMP, w=(54, -5, 6)), tongue=[(x, y - (1 if i > 1 else 0), z - (2 if i > 2 else 0)) for i, (x, y, z) in enumerate(LOLL)])]
MOVES["spit"] = [dict(box=(0, 9, 63), rot=(0, -14, 0), lid=5, swell=0.05), dict(box=(0, 11, 62), rot=(0, -16, 0), lid=34, swell=0.12, coins=1.0), dict(box=(1, 11, 62 + R1), rot=(0, -16, 0), lid=37, swell=0.10, coins=1.15),
                 dict(box=(0, -26, 44), rot=(0, 34, 0), lid=106, **LOWA)]


def scuttle(i):
    q = i / 8; P = dict(box=((0, 1, 1, 0, 0, -1, -1, 0)[i], 0, 5 + (0, 1, 0, 1)[i % 4] * R1), rot=(0, 0, 0), lid=(22, 22, 27, 27)[i % 4])
    for k, ph, x, y0 in (("armR", 0.0, 48, -4), ("armL", 0.5, 47, -4), ("legR", 0.5, 42, 21), ("legL", 0.0, 43, 21)):
        y, z = step(q + ph, y0, 12, 9)
        if k[0] == "a": P[k] = dict(w=(x, y, 13 + z), d1=(0.55, -0.75, 0.32), pole=(0.35, 0.0, 1.0), hand=("floor", 24, {}, 0.3, z), sx=24.5, sy=-4)
        else: P[k] = dict(a=(x, y, 5 + z), hx=23.5, hy=6, pole=(0.45, 0.35, 0.95), yaw=38, pitch=0 if z == 0 else 14)
    return P


MOVES["crawl"] = [scuttle(i) for i in range(8)]
CLAW = dict(d1=(0.75, -0.30, 0.65), pole=(0.8, 0.2, 0.6), w=(42, -44, 52), hand=("free", (0.25, -0.88, -0.25), (0.0, -0.3, 0.9), 1.5, (10, 28, 26)))
OVER = dict(d1=(0.62, 0.05, 0.78), pole=(0.75, -0.05, 0.75), w=(19, -30, 13), hand=("floor", -14))
MOVES["pounce"] = [dict(box=(0, 6, 15), rot=(0, -6, 0), lid=16, armR=dict(d1=(0.6, 0.65, 0.45), pole=(0.5, -0.1, 0.9), w=(35, -3, 13)), armL=dict(d1=(0.65, 0.65, 0.40), pole=(0.5, -0.1, 0.9), w=(34, 0, 13)), legR=dict(a=(27, 8, 5), hx=21, pole=(0.6, 0.6, 0.8)), legL=dict(a=(28, 9, 5), hx=21, pole=(0.6, 0.6, 0.8))),
                   dict(ground=True, box=(0, -4, 44), rot=(0, 30, 0), lid=118, tongue=LICK, armR=CLAW, armL=dict(CLAW, w=(44, -40, 56)), legR=dict(a=(30, 40, 24), hx=18, pole=(0.8, 0.1, 0.9), pitch=62, yaw=12), legL=dict(a=(33, 34, 18), hx=18, pole=(0.8, 0.1, 0.9), pitch=56, yaw=16)),
                   dict(box=(0, -14, 14), rot=(0, 34, 0), lid=0, armR=OVER, armL=dict(OVER, w=(20, -27, 13)), legR=dict(a=(30, -8, 5), hx=21, pole=(0.6, 0.3, 0.9), yaw=-10), legL=dict(a=(31, -5, 5), hx=21, pole=(0.6, 0.3, 0.9), yaw=-8)),
                   dict(box=(-3, -13, 16), rot=(9, 30, 9), lid=9, armR=OVER, armL=dict(OVER, w=(20, -27, 13)), legR=dict(a=(30, -8, 5), hx=21, pole=(0.6, 0.3, 0.9), yaw=-10), legL=dict(a=(31, -5, 5), hx=21, pole=(0.6, 0.3, 0.9), yaw=-8)),
                   dict(box=(0, -2, 52), lid=24, **dict(armR=dict(w=(29, 1, 14)), armL=dict(w=(27, 2, 14))))]
WIDE = dict(armR=dict(w=(47, 0, 13), d1=(0.62, 0.15, 0.76), pole=(0.9, 0.3, 0.6), hand=("floor", 16)), armL=dict(w=(46, 2, 13), d1=(0.68, 0.2, 0.70), pole=(0.9, 0.3, 0.5), hand=("floor", 20)),
            legR=dict(a=(25, 7, 5), hx=15, pole=(0.9, 0.6, 0.2), yaw=26), legL=dict(a=(27, 9, 5), hx=15, pole=(0.9, 0.6, 0.2), yaw=30))
MOVES["arms"] = [dict(box=(0, 2, 30), lid=16, swell=0.10, armR=dict(w=(36, 2, 14), pole=(0.9, 0.5, 0.3)), armL=dict(w=(35, 3, 14), pole=(0.9, 0.5, 0.3)), legR=dict(a=(17, 6, 5), hx=13, pole=(0.8, 0.7, 0)), legL=dict(a=(18, 8, 5), hx=13, pole=(0.8, 0.7, 0))),
                 dict(box=(0, 0, 44), rot=(0, 6, 0), lid=128, **WIDE), dict(box=(0, 0, 40), rot=(0, 2, 0), lid=122, **WIDE), dict(box=(1, 0, 40 + R1), rot=(0, 2, 0), lid=125, **WIDE),
                 dict(box=(0, -4, 42), rot=(0, 10, 0), lid=40, **WIDE), dict(box=(0, 0, 58), lid=18)]
