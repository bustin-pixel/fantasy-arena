"""Three forges, 195 art pixels wide (a phone at 2x). MOCKUP ONLY, nothing goes in the game.
RUN  blender -b --factory-startup -P forges.py -- <1|2|3> <bg | flash | f <a>/<b> | quick>
bg     out/base<n>.png (the room with nobody in it, his resting shadow kept) and out/mask<n>.png (where fire and molten metal are; see MASK)
flash  out/flash<n>.png, the same lit by a blow      f a/b  that share of his frames, out/_f<n>_<name>.png + .json      quick  one picture, all in"""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from feng import *
from smiths import *
from rooms import candle, skull, bottle, books, lantern, item_in, stack
import goods, items, rooms
# how the candle flames and the lantern lean and stretch, one row for each picture of the lights: (left candle, lantern, right candle, spare), then how strongly each shines
LIGHT = [0, 0]                                                                                # which row the candles use, which the lantern uses
LIGHTS = [([(0, 1.0), (.55, 1.14), (-.45, .92), (.15, 1.08)], 1.0, 1.0), ([(1.0, 1.45), (-.9, .72), (-1.0, .72), (0, 1)], 1.25, .80), ([(-1.1, .72), (1.0, 1.42), (.7, 1.35), (0, 1)], .75, 1.16), ([(.4, 1.2), (.1, .55), (1.1, 1.0), (0, 1)], 1.0, .66), ([(-1.2, 1.05), (-1.1, 1.25), (-.5, 1.5), (0, 1)], 1.15, 1.08)]
W = 195; X0 = -98
IDLE = ["rest", "breath", "blink", "look", "glad", "gladup"]
poses = lambda n: IDLE + (list(HEADS1) if n == 1 else [])


def arch(sc, y, dep, x0, x1, z0, z1, cx, hw, spring, paint, mat="stone", grp="wall", sill=None, step=1.5, trim=6.5, tmat=None, bot=None):
    """an upright wall with a round-headed hole at cx; trim = dressed stones round the hole"""
    V, F = [], []; nx, nz = int(round((x1 - x0) / step)), int(round((z1 - z0) / step)); sill = z0 if sill is None else sill
    ins = lambda x, z: abs(x - cx) < hw and z > sill and (z < spring or math.hypot(x - cx, z - spring) < hw)
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = x0 + i * step, x0 + (i + 1) * step, z0 + j * step, z0 + (j + 1) * step
            if ins((a + b) / 2, (c + d) / 2): continue
            o = len(V); V += [(a, y, c), (b, y, c), (b, y, d), (a, y, d)]; F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    sc.add((V, F), mat, grp, "wall" + str(cx), False, paint)
    V, F = [], []; pts = [(-hw, sill), (-hw, spring)] + [(-hw * math.cos(math.pi * t / 28), spring + hw * math.sin(math.pi * t / 28)) for t in range(1, 28)] + [(hw, spring), (hw, sill)]
    for px, pz in pts:
        r = max(math.hypot(px, max(pz - spring, 0)), 1e-6); ux, uz = (px / abs(px), 0) if pz <= spring else (px / r, (pz - spring) / r)
        V += [(cx + px, y + dep, pz), (cx + px, y - 2.5, pz), (cx + px + ux * trim, y - 2.5, pz + uz * trim), (cx + px + ux * trim, y, pz + uz * trim)]
    for i in range(len(pts) - 1):
        for k in range(3): a, b = i * 4 + k, i * 4 + k + 1; F += [(a, b, b + 4), (a, b + 4, a + 4)]
    def vous(R, N, P):
        x = R[:, 0] - cx; ang = np.where(R[:, 2] < spring, (R[:, 2] - spring) / 10.0, np.arctan2(R[:, 2] - spring, np.abs(x)) * hw / 9.0); k = np.floor(ang); f = ang - k
        return dict(mat=np.where(f < .12, MI["mortar"], MI[tmat or mat]), add=np.where(f > .86, .12, 0) + (h1(k * 7.7 + np.sign(x) * 3) - .5) * .18 + .06)
    sc.add((V, F), tmat or mat, grp, "arch" + str(cx), False, vous, line=3)


def embers(R, N, P):
    t = h1(np.floor(R[:, 0] / 2.6) * 3.3 + np.floor(R[:, 1] / 2.6) * 7.1 + np.floor(R[:, 2] / 2.2) * 5.9); return dict(mat=np.where(t > .46, MI["ember"], MI["hole"]), add=np.where(t > .85, .16, np.where(t > .62, 0, -.22)))


def pile(sc, x, y, z, a, b, c, grp, seed=1.0):
    """a heap of coal: lumps with flat faces"""
    n = int(a * 2.6)
    for i in range(n):
        u, v, w = (float(h1(i * 7.13 + seed * 3.1 + j * 11.7)) for j in range(3)); th = u * 2 * math.pi; r = v ** .5; px, py = math.cos(th) * r * a, math.sin(th) * r * b; pz = c * max(1 - r * r, 0) ** .6 * (.55 + .45 * w); s = 2.6 + 1.9 * w
        g = ball(0, 0, 0, s * 1.25, s, s * .95, 1.0, 6, 4); sc.add(move(g, x + px, y + py, z + pz + s * .3, R=rot("z", u * 300) @ rot("x", v * 90)), "black", grp, f"lump{i}", False, None, g[0], ink=True, line=.5, boost=.04 + (w - .5) * .22)


def sword(sc, at, R, grp, s=1.0, hot=0.0):
    def edge(r, N, P):
        m = np.where(np.abs(r[:, 0]) < .55, MI["iron"], MI["steel"]); h = r[:, 2] > 36 - hot; return dict(mat=np.where(h, MI["hot"], m), add=np.where(h, -.35 + (r[:, 2] - 36 + hot) * .05, np.where(r[:, 0] < -.5, .16, -.06)))
    f = Fig(sc, at, R * s, grp); f.add(slab([(-2.7, 9), (-2.7, 31), (0, 36), (2.7, 31), (2.7, 9)], 1.6), "steel", "blade", False, edge); f.add(tube([(-6.6, 0, 7.6), (0, 0, 8.6), (6.6, 0, 7.6)], 1.6, 8), "brass", "guard"); f.add(tube([(0, 0, 1.0), (0, 0, 7.5)], 1.5, 8, bend=False), "hide", "grip"); f.add(ball(0, 0, -.6, 2.3, 2.1, 2.3, U=10, Vn=8), "brass", "pommel")


# ============================================================ 1  the smithy ===
def room1(sc):
    sc.R0 = 127; sc.amb, sc.key_i = .11, .07; FL = -36; WY = 66
    sc.lamp((-60, 26, 6), 1.55, 60); sc.lamp((-22, -78, 40), .92, 88, True, False); sc.lamp((22, 24, 74), .34 * LIGHTS[LIGHT[1]][2], 40, True, False); sc.lamp((-76, 32, 50), .30 * LIGHTS[LIGHT[0]][1], 17, True, False); c, l = LIGHTS[LIGHT[0]][0], LIGHTS[LIGHT[1]][0]; rooms.JIT = [c[0], l[1], c[2], c[3]]; sc.lamp((66, 34, 92), .62, 46, False, False); sc.lamp((40, -70, 40), .20, 80, False, False)
    # the back wall, a barred slit of moonlight high in it, flagstones
    arch(sc, WY, 14, -98, 98, FL, 124, -3, 9, 86, bricks(9.6, 18, seed=5), sill=70, trim=5)
    sc.add(box(-15, 9, WY + 13, WY + 14, 66, 104), "water", "sky", "sky", False, boost=.30)
    for x in (-8.5, -3, 2.5): sc.add(box(x - .9, x + .9, WY + 5, WY + 7, 66, 104), "black", "bars", f"wb{x}", False, ink=True)
    sc.add(box(-110, 110, -90, WY, FL - 1, FL), "cobble", "floor", "floor", False, bricks(12, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.8), boost=-.02)
    # the hearth: brick, a deep mouth, a hood that runs up into the roof
    HX, HY = -62, 40; br = bricks(5.4, 10.5, seed=8, mat="brick")
    arch(sc, HY, 24, -100, -24, FL, 33, HX, 20, 4, br, "brick", "hearth", sill=-13, trim=6, tmat="stone")
    sc.add(box(-24.01, -24, HY, WY, FL, 33), "brick", "hearth", "side", False, bricks(5.4, 10.5, "y", seed=8, mat="brick")); sc.add(box(-86, -38, WY - 3, WY - 2, -20, 30), "hole", "hearth", "throat", False)
    sc.add(box(-86, -38, HY + 1, WY - 2, -16, -13), "stone", "hearth", "bed", False); sc.add(box(-88, -36, HY - 7, HY + 2, -17.5, -13), "stone", "hearth", "sill", False, bricks(30, 13, seed=2, rough=.7), ink=True, line=1)
    sc.add(ball(HX, HY + 11, -14, 19, 10, 6.4, 1, 28, 12), "ember", "hearth", "coals", True, embers, cast=False, line=9)
    sc.add(box(HX - 21, HX + 21, HY + 14, HY + 14.2, -14, 26), "fire", "hearth", "fire", False, cast=False, line=9)
    sc.add(box(-102, -21, HY - 7, WY, 33, 38), "wood", "mantel", "mantel", False, planks(9, "y", "x", 3, 1, "wood", 60), ink=True, line=1); sc.add(box(-102, -21, HY - 5, WY, 30.4, 33), "stone", "mantel", "corbel", False, bricks(30, 9, seed=4))
    hood = loft([(38, 36, 13, HX, WY - 11, 14), (66, 27, 10.5, HX, WY - 8.5, 14), (124, 20, 8.5, HX, WY - 6.5, 14)], 40)
    sc.add(hood, "stone", "hood", "hood", False, bricks(8.4, 15, seed=14), ink=True)
    for z, rx, ry, cy in ((56, 31.4, 12.4, WY - 9.8), (92, 23.6, 10.2, WY - 7.8)): sc.add(loft([(z, rx, ry, HX, cy, 12), (z + 3.4, rx - .9, ry, HX, cy, 12)], 40), "black", "hood", f"strap{z}", False, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0]), 9) < 2, .24, 0)), line=.8, boost=.05)
    # a tie beam overhead, a lantern off it, a hook and a pair of horseshoes
    sc.add(box(-110, 110, 26, 35, 119, 128), "wood", "beam", "beam", False, planks(20, "z", "x", 7, .9, "wood", 88), ink=True, boost=.10)
    for x in (-52, 40): sc.add(box(x - 3, x + 3, 25, 36, 118, 129), "black", "beam", f"bs{x}", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - 123.5) < 1.1, .3, 0)), ink=True, line=.6, boost=.1)
    lantern(sc, 21, 30, 80, 26)
    skull(sc, -91, HY + 2, 38, .95); candle(sc, -78, HY + 1, 38, 6, "mc"); candle(sc, -73, HY + 3, 38, 3.4, "mc"); bottle(sc, -33, HY + 2, 38, "glassg", 12, 3.2)
    # his tools on a rail: hammers, tongs, and the bellows on its hook
    sc.add(box(27, 97, WY - 3, WY, 60, 65), "wood", "rail", "rail", False, planks(20, "z", "x", 3, 1, "wood", 70), ink=True, boost=.05)
    for x in (33, 44, 55, 74, 91): sc.add(tube([(x, WY - 3, 62), (x, WY - 6, 62), (x, WY - 6.4, 64)], .8, 6), "black", "rail", f"hook{x}", boost=.2)
    hammer(sc, (33, WY - 6, 56), (0, .02, -1), (1, -.25, 0), back=4, L=14, head=(3.4, 5.6, 3.6), grp="tool1", r=1.2); hammer(sc, (45, WY - 6, 56), (0, .02, -1), (1, -.3, 0), back=4, L=19, head=(4.2, 6.2, 4.4), grp="tool2", r=1.3, band=False)
    f = Fig(sc, (56, WY - 6, 58), grp="tool3")
    for k in (-1, 1): f.add(tube([(k * 3.2, 0, -24), (k * 1.2, 0, -12), (-k * 1.6, 0, -6), (-k * 2.0, 0, 0), (-k * .8, 0, 3)], .95, 7), "black", f"t{k}", boost=.22, line=.4)
    B = Fig(sc, (77, WY - 9, 40), rot("y", 10), "bellows"); pear = [(-2.2, 21), (-7.8, 14), (-10.4, 5), (-8.6, -4), (-3, -10), (3, -10), (8.6, -4), (10.4, 5), (7.8, 14), (2.2, 21)]
    B.add(slab(pear, 1.8), "wood", "front", False, planks(4.4, "x", "z", 2, 1, "wood", 60, False), boost=.05); B.add(move(slab([(x * .95, z * .97) for x, z in pear], 6), 0, 4, 0), "hide", "gut", False, lambda R, N, P: dict(add=np.where(np.mod(R[:, 1], 2.4) < 1, -.2, .05))); B.add(tube([(0, 2, -9), (0, 2, -17)], lambda k: 2.4 - 1.1 * k, 9, bend=False), "black", "snout", boost=.15); B.add(tube([(0, -1, 20), (0, -1, 27)], 1.7, 8, bend=False), "wood", "grip", boost=.05); B.add(move(loft([(-.8, 3, 3, 0, 0, 2), (.8, 3, 3, 0, 0, 2)], 14), 0, -1.4, 4, R=rot("x", 90)), "brass", "boss", False, line=.4)
    # the quenching tub, with work cooling in it and beside it
    qx, qy = 65, 12; stave = lambda R, N, P: dict(add=np.where(np.mod(np.degrees(np.arctan2(R[:, 1] - qy, R[:, 0] - qx)) + 360, 20) < 2.6, -.26, (h1(np.floor((np.degrees(np.arctan2(R[:, 1] - qy, R[:, 0] - qx)) + 360) / 20)) - .5) * .14))
    WZ = -5.4; dips = []                                                                    # two blades stood in the water, leaning on the rim: the water cuts them off half way down
    for i, (x, y, z, R) in enumerate(((55.0, 13, 21.0, rot("x", -9) @ rot("y", 170)), (75.0, 15, 18.5, rot("x", -9) @ rot("y", -167) @ rot("z", 50)))):
        sword(sc, (x, y, z), R, f"q{i + 1}", .95); d = R @ v3(0, 0, 1); dips.append(v3(x, y, z) + d * ((WZ - z) / d[2]))
    sc.add(loft([(FL, 17, 14, qx, qy, 2), (-18, 19.5, 16, qx, qy, 2), (-3, 18.6, 15.2, qx, qy, 2), (-3.01, 16.6, 13.4, qx, qy, 2), (-7.6, 16.4, 13.2, qx, qy, 2)], 36), "wood", "tub", "staves", False, stave, ink=True)
    def ripples(R, N, P):
        d = np.minimum(*[np.hypot(R[:, 0] - p[0], (R[:, 1] - p[1]) * 1.1) for p in dips]); return dict(add=np.where(d < 2.6, .30, np.where((d > 5.2) & (d < 6.4), .20, np.where((d > 9.0) & (d < 9.9), .12, .02))))
    sc.add(loft([(WZ - .3, 16.5, 13.3, qx, qy, 2), (WZ, 16.5, 13.3, qx, qy, 2)], 30), "water", "tub", "water", False, ripples, line=.5, cast=False)
    for z, r in ((-29, 18.3), (-11, 19.6)): sc.add(loft([(z, r, r * .82, qx, qy, 2), (z + 3.2, r + .1, r * .82, qx, qy, 2)], 36), "black", "tub", f"hoop{z}", False, line=.6, boost=.16)
    item_in(sc, lambda s: goods.shield(s), 87, 34, FL + 1, "sh", .80, rot("x", -12) @ rot("z", -16))
    # coal, a scuttle, a crate of blanks
    pile(sc, -84, 14, FL, 17, 13, 12, "coal", 2); pile(sc, -68, 6, FL, 10, 8, 7, "coal", 5)
    f = Fig(sc, (-45, -4, FL), rot("z", 16), "pail"); f.add(loft([(0, 7, 7, 0, 0, 2), (13, 9.4, 9.4, 0, 0, 2), (13.01, 8.2, 8.2, 0, 0, 2), (10, 8, 8, 0, 0, 2)], 24), "iron", "pail", False, worn(4), line=.6); f.add(ball(0, 0, 10.5, 7.8, 7.8, 4.2), "ember", "lit", True, embers, cast=False, line=.5); f.add(tube([(-9, 0, 12), (-7, -3, 20), (0, -4, 23), (7, -3, 20), (9, 0, 12)], .75, 7), "black", "bail", boost=.2, line=.4)
    anvil(sc, (0, -3, 0), 1.0, stump=11)
    # near things at the foot of the picture
    f = Fig(sc, (78, -38, FL), rot("z", 9), "crate"); f.add(box(-15, 15, -8, 8, 0, 12), "wood", "crate", False, planks(6, "z", "x", 5, .9, "wood", 50), line=.6)
    for i, (x, y, z, a) in enumerate(((-7, -2, 12, 4), (5, 1, 12, -7), (-1, -1, 15.4, 3))): f.add(move(box(-8, 8, -2.6, 2.6, 0, 3.4, 0), x, y, z, R=rot("z", a)), "iron", f"ingot{i}", False, line=.5, boost=.12)


# =========================================================== 2  the foundry ===
RT = dict(plate=(202, 227), rows=((230, 287), (292, 349), (354, 411)), cell=(12, 46), run=(47, 57))   # button plate; the three racks; in each: where the moulds and the running metal sit
def room2(sc):
    sc.R0 = 143; sc.amb, sc.key_i = .11, .10; FL = -40
    sc.lamp((40, -12, 20), 1.35, 58); sc.lamp((46, 0, 92), .62, 40, True, False); sc.lamp((-70, -70, 90), .40, 90, False, False); sc.lamp((-20, -90, 0), .40, 80, True, False); sc.lamp((60, 86, 10), .6, 50, True, False); sc.lamp((-52, 86, 10), .5, 46, True, False)
    for k in range(3): sc.lamp((20, -84, (143 - RT["rows"][k][0] - 30 - (-84 * .4226)) / .9063), .72, 40, True, False)
    # a great hall going back into the dark, two furnace mouths glowing in it
    arch(sc, 104, 30, -98, 0, FL, 172, -52, 27, 32, bricks(11, 21, seed=21), trim=8, step=2.0); arch(sc, 104, 30, 0, 98, FL, 172, 52, 27, 32, bricks(11, 21, seed=33), trim=8, step=2.0)
    sc.add(box(-98, 98, 133, 134, FL, 90), "stone", "deep", "deep", False, bricks(9, 16, seed=41, rough=.4), boost=-.10)
    for cx in (-52, 52): sc.add(box(cx - 26, cx + 26, 131, 132, FL, 18), "fire", "deep", f"fire{cx}", False, cast=False, line=9)
    sc.add(loft([(FL, 15, 13, 0, 96, 6), (FL + 8, 15, 13, 0, 96, 6), (FL + 9, 11.5, 10, 0, 96, 6), (86, 11.5, 10, 0, 96, 6), (90, 16, 14, 0, 96, 6), (172, 16, 14, 0, 96, 6)], 32), "stone", "pier", "pier", False, bricks(13, 34, seed=3), ink=True)
    sc.add(box(-110, 110, -52, 134, FL - 2, FL), "cobble", "floor", "floor", False, bricks(13, 23, up="y", seed=9, mat="cobble", ce=1.0, rough=.8), boost=-.03)
    # the gantry and its great ladle, tipped, pouring
    sc.add(box(-110, 110, 26, 38, 118, 127), "black", "gantry", "beam", False, lambda R, N, P: dict(add=np.where((np.abs(R[:, 2] - 118.8) < .9) | (np.abs(R[:, 2] - 126.2) < .9), .16, np.where((np.mod(R[:, 0] + 200, 15) < 2) & (np.abs(R[:, 2] - 122.5) < 1.2), .3, 0)) + worn(3)(R, N, P)["add"]), ink=True, boost=.08)
    LP = v3(52, 28, 74); TL = rot("y", -34); L = Fig(sc, LP, TL, "ladle")
    for sx in (-1, 1):
        for i in range(9): sc.add(ring((LP[0] + sx * 0, LP[1] + sx * 21, LP[2] + 10 + i * 4.6), 2.3, .85, "y" if i % 2 else "x", 10), "iron", "ladle", f"ch{sx}{i % 2}", ink=True, line=.6)
    sc.add(box(LP[0] - 4, LP[0] + 4, 5, 51, 113, 118), "iron", "gantry", "trolley", False, worn(6), ink=True, boost=.05)
    L.add(loft([(-24, 13, 13, 0, 0, 2), (-20, 17, 17, 0, 0, 2), (-4, 20.5, 20.5, 0, 0, 2), (16, 22.5, 22.5, 0, 0, 2), (16.01, 19.4, 19.4, 0, 0, 2), (6, 18.6, 18.6, 0, 0, 2)], 40), "black", "pot", False, worn(7, .10), boost=.09, line=1)
    for z, r in ((-10, 20.4), (11.6, 23.2)): L.add(loft([(z, r, r, 0, 0, 2), (z + 3.8, r + .5, r + .5, 0, 0, 2)], 40), "iron", f"hoop{z}", False, lambda R, N, P: dict(add=np.where(np.mod(np.degrees(np.arctan2(R[:, 1], R[:, 0])) + 360, 24) < 6, .26, 0)), line=.6, boost=.05)
    for sy in (-1, 1): L.add(ball(0, sy * 22.4, 2, 4.2, 3.6, 4.2), "brass", f"pin{sy}", line=.5)
    L.add(slab([(-20, 9), (-30, 15.5), (-29, 17), (-19, 16.6)], 12), "iron", "lip", False, line=.6, boost=.12)
    lipw = L.w(-27.5, 0, 17.2); sc.add(ball(LP[0] - 10.5, LP[1], LP[2] + 14.6, 18.0, 15.5, 1.0, 1, 30, 6), "lava", "ladle", "lava_top", False, cast=False, line=9)
    px = lipw[0] - 1.0; sc.pour = px
    sc.add(tube([L.w(-17, 0, 15.6), L.w(-24, 0, 17.4), lipw + [-1, 0, .4], (px, 27, lipw[2] - 10), (px, 26, 30), (px, 26, FL + 9)], lambda t: 4.0 - 1.0 * t, 10), "lava", "stream", "lava_fall", True, cast=False, line=9)
    # the basin it falls into, and the gutter that takes it off to the right
    def trough(a, b, c, d, z0, z1, name):
        for q in ((a, b, c, c + 3.4), (a, b, d - 3.4, d), (a, a + 3.4, c, d), (b - 3.4, b, c, d)): sc.add(box(*q, z0, z1), "stone", "basin", f"{name}{q[0]:.0f}{q[2]:.0f}", False, bricks(20, 11, seed=q[0], rough=.7), ink=True, line=.8, boost=.02)
        sc.add(box(a + 3, b - 3, c + 3, d - 3, z0, z1 - .8), "lava", "basin", f"lava_{name}", False, cast=False, line=9)
    trough(px - 17, px + 17, 10, 38, FL, FL + 11, "pool"); trough(px + 13, 98, 13, 35, FL, FL + 7, "gutter"); trough(80.1, 97.9, -60, 16, FL - 2, FL + 7, "spill")
    # his ground: anvil, a heap of slag, moulds stacked, hooks
    anvil(sc, tuple(v3(-38, 14, -40) + rot("z", YAW2) @ v3(0, -45, 40)), 1.0, stump=15, R=rot("z", -20))
    pile(sc, -88, 40, FL, 20, 15, 15, "slag", 3); f = Fig(sc, (-84, -14, FL), rot("z", 14), "ingots")
    for i, (x, y, z) in enumerate(((-9, 0, 0), (3, 0, 0), (-3, 0, 5.4))): f.add(move(loft([(0, 5.4, 9.6, 0, 0, 7), (5.2, 4.2, 8.4, 0, 0, 7)], 24), x, y, z), "iron", f"in{i}", False, line=.5, boost=.10)
    for x, zt, n in ((-70, 74, 11), (-24, 92, 7), (88, 84, 9)):
        for i in range(n): sc.add(ring((x, 30, zt + i * 4.4), 2.0, .72, "y" if i % 2 else "x", 10), "black", f"hang{x}", f"hl{i % 2}", ink=True, boost=.12)
        sc.add(tube([(x, 30, zt), (x + .4, 30, zt - 5), (x + 4.6, 30, zt - 8.6), (x + 6, 30, zt - 4.4)], 1.1, 8), "iron", f"hang{x}", "hook", ink=True, line=.4)
    # the front of the platform: racks of moulds with the metal running under them
    FY = -52; Z = lambda row, y: (sc.R0 - row - y * sc.se) / sc.ce
    def bx(c0, c1, r0, r1, y, mat, name, paint=None, dep=8, grp="rack", **k): sc.add(box(c0 - 97.5, c1 - 97.5, y, y + dep, Z(r1, y), Z(r0, y)), mat, grp, name, False, paint, ink=True, **k)
    bx(-3, 198, 196, 440, FY, "stone", "face", bricks(11, 21, seed=17, rough=.8), 6, boost=-.10)
    sc.add(box(-110, 110, FY - 6, FY + 8, Z(200, FY - 6), FL + .6), "stone", "edge", "edge", False, bricks(30, 31, seed=5), ink=True, boost=.02)
    CH = (181, 192)                                                                          # the chute down the right-hand side
    bx(CH[0], CH[1], 194, 416, FY - 9, "lava", "lava_chute", None, 1, cast=False, line=9)
    for c in ((CH[0] - 3, CH[0]), (CH[1], CH[1] + 3)): bx(*c, 200, 420, FY - 13, "black", f"chute{c[0]}", lambda R, N, P: dict(add=np.where((np.mod(R[:, 2] + 400, 16) < 2), .28, 0) + worn(5)(R, N, P)["add"]), 8, boost=.12, line=.6)
    for k, (a, b) in enumerate(RT["rows"]):
        bx(-3, 178, a + RT["cell"][0] - 2, a + RT["cell"][1] + 1, FY - 1, "hole", f"hole{k}", None, 1, boost=.1)
        y = FY - 13; zf = Z(a + RT["run"][0] + 6.4, y)                                          # the open gutter: its lip, then the metal seen over it
        sc.add(box(-110, CH[0] - 97.5, FY - 11.5, FY - 1, zf - 9, zf - 1.6), "lava", "rack", f"lava_run{k}", False, cast=False, line=9)
        sc.add(box(-110, CH[0] - 97.5 - 2, y - 1.5, y + 1.2, zf - 8.5, zf), "iron", "rack", f"lipf{k}", False, lambda R, N, P: dict(add=np.where((np.mod(R[:, 0] + 200, 17) < 2) & (np.abs(R[:, 2] - zf + 4) < 1.2), .3, 0) + worn(8)(R, N, P)["add"]), ink=True, boost=.02, line=.6)
        sc.add(box(-110, CH[0] - 97.5 - 2, FY - 2.4, FY, zf - 9, zf + 1.6), "iron", "rack", f"lipb{k}", False, worn(8), ink=True, boost=.12, line=.6)


# =========================================================== 3  the furnace ===
LK = dict(cols=((2, 64), (66, 129), (131, 193)), top=206, head=219, rows=(219, 268, 317, 366, 415))  # three lockers: their columns, where they start, where the shelves are
def room3(sc):
    sc.R0 = 121; sc.amb, sc.key_i = .12, .12; FL = -33
    sc.lamp((-58, -30, 78), .95, 62); sc.lamp((72, -20, 88), .42, 50, False, False); sc.lamp((0, -54, 14), .75, 34, True, False); sc.lamp((0, -110, 40), .34, 90, True, False); sc.lamp((-34, -120, -70), .85, 60, True, False); sc.lamp((44, -120, -140), .60, 70, True, False)
    # a workshop wall behind him, ribbed with iron, an arch over him
    arch(sc, 78, 20, -98, 98, -78, 146, 0, 66, 46, bricks(10.6, 20, seed=12), trim=8, step=2.0); sc.add(box(-70, 70, 97, 98, -80, 130), "stone", "deep", "deep", False, bricks(9.6, 17, seed=3, rough=.5), boost=-.02)
    # cogs in the dark behind his head
    def cog(x, y, z, r, n, name, mat="black", bst=.02):
        f = Fig(sc, (x, y, z), grp=name); f.add(ring((0, 0, 0), r - 4, 3.2, "y", 40), mat, "rim", boost=bst, line=.7); f.add(ring((0, -1, 0), r * .34, 2.4, "y", 24), mat, "hub", boost=bst + .06, line=.7)
        for i in range(n): a = 360 / n * i + 7; f.add(move(box(r - 3.4, r + 2.6, -3, 3, -2.7, 2.7), R=rot("y", -a)), mat, f"tooth{i % 2}", False, boost=bst, line=.7)
        for i in range(5): a = 72 * i + 20; f.add(move(box(r * .3, r - 5, -1.6, 1.6, -1.8, 1.8), R=rot("y", -a)), mat, f"sp{i % 2}", False, boost=bst - .03, line=.7)
    cog(-24, 90, 84, 30, 18, "cog1"); cog(31, 86, 74, 22, 13, "cog2", "brass", -.14)
    for sx in (-1, 1):                                                                       # pipes up the side walls, chains
        x = sx * 86; sc.add(tube([(x, 70, -78), (x, 70, 150)], 5.2, 14, bend=False), "iron", f"pipe{sx}", "pipe", True, worn(3), ink=True, boost=-.03)
        for z in (4, 52, 100): sc.add(tube([(x, 70, z), (x, 70, z + 5)], 7.0, 14, bend=False), "brass", f"pipe{sx}", f"flange{z}", False, ink=True, line=.6, boost=-.05)
    lantern(sc, -72, 20, 76, 46); lantern(sc, 73, 24, 82, 40)
    # the iron bench, and what is on it
    pl = lambda s, v=(): (lambda R, N, P: dict(add=worn(s, .09)(R, N, P)["add"] + np.where(np.mod(R[:, 0] + 200, 33) < 1, -.28, 0) + np.where((np.mod(R[:, 0] + 203, 33) < 1.6) & (np.mod(R[:, 2] + 200, 6) < 1.6), .24, 0)))
    sc.add(box(-110, 110, -46, 14, FL - 4, FL), "iron", "bench", "top", False, lambda R, N, P: dict(add=worn(2, .10)(R, N, P)["add"] + np.where(np.mod(R[:, 0] + 200, 47) < 1, -.24, 0)), ink=True, line=.5, boost=-.02)
    sc.add(box(-110, 110, -43, 12, FL - 40, FL - 4), "black", "bench", "front", False, pl(4), ink=True, line=.6, boost=.05)
    anvil(sc, (0, -21, 0), 1.3, stump=0)
    f = Fig(sc, (-78, -26, FL), rot("z", 9), "ingots")
    for i, (x, y, z) in enumerate(((-8, 0, 0), (4, 0, 0), (-2, 0, 5.4))): f.add(move(loft([(0, 5.4, 9.2, 0, 0, 7), (5.2, 4.2, 8.0, 0, 0, 7)], 24), x, y, z), "brass" if i == 2 else "iron", f"in{i}", False, line=.5, boost=.06)
    skull(sc, 60, -31, FL, .95); candle(sc, 60, -31, FL + 9, 4, "skull"); f = Fig(sc, (82, -22, FL), grp="pail"); f.add(loft([(0, 8, 8, 0, 0, 2), (14, 10.4, 10.4, 0, 0, 2), (14.01, 9.2, 9.2, 0, 0, 2), (11, 9, 9, 0, 0, 2)], 26), "iron", "pail", False, worn(4), line=.6); f.add(ball(0, 0, 11, 8.8, 8.8, 4.6), "ember", "lit", True, embers, cast=False, line=.5)
    # three tall lockers under it
    Z = lambda row, y: (sc.R0 - row - y * sc.se) / sc.ce
    def bx(c0, c1, r0, r1, y, mat, name, paint=None, dep=8, grp="lock", **k): sc.add(box(c0 - 97.5, c1 - 97.5, y, y + dep, Z(r1, y), Z(r0, y)), mat, grp, name, False, paint, ink=True, **k)
    bx(-3, 198, 184, 430, -46, "black", "carcase", pl(9), 4, boost=-.06)
    for i, (a, b) in enumerate(LK["cols"]):
        bx(a, b, LK["top"], 430, -58, "hole", f"back{i}", None, 2, boost=.2)
        for c in ((a, a + 3), (b - 3, b)): bx(*c, LK["top"], 430, -70, "iron", f"stile{c[0]}", lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 2] + 300), 11) < 2, .22, 0) + worn(5)(R, N, P)["add"]), 12, boost=.02, line=.6)
        bx(a, b, LK["top"], LK["head"], -72, "iron", f"head{i}", worn(6), 14, boost=.03, line=.6)
        for j, r in enumerate(LK["rows"][1:]):
            zf = Z(r - 1, -70); sc.add(box(a + 3 - 97.5, b - 3 - 97.5, -70, -58, zf - 3.6, zf), "iron", "lock", f"shelf{i}{j}", False, worn(11), ink=True, boost=.05, line=.6)


ROOM = {1: (room1, 178), 2: (room2, 422), 3: (room3, 422)}
AT = {1: {}, 2: {}, 3: {}}
ACT = ("smith", "hammer", "tongs", "billet", "fistblock")
BOX = {1: (22, 22, 160, 160), 2: (0, 22, 170, 200), 3: (2, 14, 193, 176)}                    # screen box his frames are kept to: columns, rows
HOTSPOT = {1: (0, -4, 4), 2: tuple(v3(-38, 14, -40) + rot("z", YAW2) @ v3(0, -45, 44)), 3: (0, -21, 4)}


def build(n, who=True, flash=0.0, **pose):
    sc = Scene(25); ROOM[n][0](sc)
    if flash: sc.lamp(v3(HOTSPOT[n]) + [0, -6, 10], 1.5 * flash, 40, True, False)
    if who: SMITH[n][0](sc, **pose)
    return sc


def actor(sc):
    """which pixels are him, his tools, and the black line round them"""
    OW = sc.idx[0]; ids = [i for i, p in enumerate(sc.parts) if p["grp"] in ACT]; me = np.isin(OW, ids); near = np.zeros_like(me)
    near[1:] |= me[:-1]; near[:-1] |= me[1:]; near[:, 1:] |= me[:, :-1]; near[:, :-1] |= me[:, 1:]
    return me | (sc.ink_px & near)


def base(n, flash=0.0):
    H = ROOM[n][1]; a = build(n, True, flash, idle="rest"); ia = a.render(X0, 0, X0 + W, H); m = actor(a); b = build(n, False, flash); ib = b.render(X0, 0, X0 + W, H); ia[m] = ib[m]; return ia, b


if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; n = int(A[0]); H = ROOM[n][1]; t0 = time.time(); HITS, SWING = SMITH[n][2], SMITH[n][3]
    if A[1] == "quick":
        sc = build(n, idle="rest") if len(A) < 3 else build(n, t=float(A[2]), hot=True); img = paint_over(sc, sc.render(X0, 0, X0 + W, H), X0, 0); png(os.path.join(OUT, f"_q{n}.png" if len(A) < 3 else f"_q{n}_{A[2]}.png"), img)
    elif A[1] == "light":                                                                    # the same empty room under another picture of the candles and the lantern
        LIGHT[:] = [int(A[2][0]), int(A[2][1])]; sc = build(n, False); png(os.path.join(OUT, f"light{n}_{A[2]}.png"), sc.render(X0, 0, X0 + W, H))
    elif A[1] == "beard":                                                                    # does his beard ever reach the anvil? smallest gap, in rows, between them over a run of frames
        k, of = map(int, A[2].split("/")); N = int(round(SWING * 20)); jobs = [(s, dict(idle=s)) for s in poses(n)] + [(f"{i:02d}", dict(t=i / 20, hot=i / 20 < HITS[-1] + .34)) for i in range(N)]; res = []
        for j, (name, pose) in enumerate(jobs):
            if j % of != k: continue
            sc = build(n, **pose); sc.render(X0, 0, X0 + W, H); OW = sc.idx[0]; b = np.isin(OW, [i for i, p in enumerate(sc.parts) if p["name"].startswith(("braid", "bring", "btip", "beard"))]); a = np.isin(OW, [i for i, p in enumerate(sc.parts) if p["grp"] in ("anvil", "billet")]); gap = 99
            for c in range(W):
                rb, ra = np.nonzero(b[:, c])[0], np.nonzero(a[:, c])[0]
                if len(rb) and len(ra): gap = min(gap, int(ra.min() - rb.max() - 1))
            res.append((gap, name))
        print("gap", sorted(res)[:4])
    elif A[1] == "flash": img, _ = base(n, 1.0); png(os.path.join(OUT, f"flash{n}.png"), img)
    elif A[1] == "bg":
        img, sc = base(n); png(os.path.join(OUT, f"base{n}.png"), img)
        # MASK: red = 1 fire, 2 molten metal lying (green: along it, blue: across), 3 molten metal falling (green: down it, blue: across)
        OW = sc.idx[0]; M_ = np.zeros((H, W, 4), np.uint8); M_[..., 3] = 255; R = sc.rest_px; info = dict(pour=getattr(sc, "pour", 0) + 98)
        for i, p in enumerate(sc.parts):
            nm = p["name"]; q = (OW == i) & ~sc.ink_px
            if not q.any(): continue
            if nm.startswith("fire"): M_[q, 0] = 1
            elif nm.startswith("lava"):
                fall = nm in ("lava_fall", "lava_chute", "lava_spill"); M_[q, 0] = 3 if fall else 2; al = -R[..., 1] if nm == "lava_spill" else -R[..., 2] if fall else R[..., 0]; ac = R[..., 0] if fall else R[..., 1]
                M_[q, 1] = np.mod(np.floor(al[q]) + 512, 256).astype(np.uint8); M_[q, 2] = np.clip(ac[q] - ac[q].min(), 0, 255).astype(np.uint8)
        png(os.path.join(OUT, f"mask{n}.png"), M_)
    elif A[1] == "f":
        k, of = map(int, A[2].split("/")); N = int(round(SWING * 20)); jobs = [(s, dict(idle=s)) for s in poses(n)] + [(f"{i:02d}", dict(t=i / 20, hot=i / 20 < HITS[-1] + .34)) for i in range(N)]
        x0, y0, x1, y1 = BOX[n]
        for j, (name, pose) in enumerate(jobs):
            if j % of != k: continue
            fl = 0.0
            if "t" in pose: fl = max([.30 if 0 <= round(pose["t"] - h, 3) < .05 else .14 if .05 <= round(pose["t"] - h, 3) < .1 else 0 for h in HITS])
            sc = build(n, flash=fl, **pose); img = paint_over(sc, sc.render(X0 + x0, y0, X0 + x1, y1), X0 + x0, y0); m = actor(sc); out = np.zeros_like(img); out[m] = img[m]
            OW = sc.idx[0]; fi = [i for i, p in enumerate(sc.parts) if p["name"] == "fire" and p["grp"] == "smith"]; hole = np.isin(OW, fi) & ~sc.ink_px & m; out[hole] = (255, 0, 255, 255)
            edge = [int(m[:, 0].sum()), int(m[0].sum()), int(m[:, -1].sum()), int(m[-1].sum())]; hd = sc.at(sc.head_at) if hasattr(sc, "head_at") else (0, 0)
            d = dict(head=[round(hd[0] + 98, 1), round(hd[1], 1)], edge=edge)
            if hole.any(): r, c = np.nonzero(hole); d["door"] = [int(c.min()) + x0, int(r.min()) + y0, int(c.max()) + x0, int(r.max()) + y0]
            png(os.path.join(OUT, f"_f{n}_{name}.png"), out); json.dump(d, open(os.path.join(OUT, f"_f{n}_{name}.json"), "w"))
    print("ok forge", n, A[1:], round(time.time() - t0, 1), "s")
