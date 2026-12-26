"""Collection: the armoury. Four niches with a pedestal in each, and the plain wall the cards hang on. MOCKUP.   RUN bash keep.sh hall hall"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *
W, H, X0 = 195, 392, -98; AT = (-72, -24, 24, 72); TOP = 10.5                               # pedestal middles and height; a unit's feet go on row 106


def hall(sc, ph=0):
    sc.R0 = 107; sc.amb, sc.key_i = .15, .16; rooms.PH = ph
    # the wall and its four niches, each with a back of its own
    wall_with(sc, 0, -99, 99, 0, 104, [(x, 18.5, 0, 47) for x in AT], bricks(8.4, 15, seed=5), dep=11, trim=5)
    sc.add(box(-99, 99, 11, 12, 0, 80), "stone", "wall", "nback", False, bricks(8.4, 13, seed=15, rough=.6), boost=-.17)
    for x in (-48, 0, 48):                                                                   # piers between them, with a moulded cap
        sc.add(box(x - 5, x + 5, -4, 0, 0, 58), "stone", "pier", f"p{x}", False, bricks(9.4, 11, seed=31 + x), ink=True, boost=.02, line=.7); sc.add(box(x - 6.6, x + 6.6, -5.6, 0, 45, 49), "stone", "pier", f"c{x}", False, bricks(20, 20, seed=x + 3), ink=True, boost=.09, line=.6)
    # a beam overhead with arms hung from it
    sc.add(box(-99, 99, -7, 0, 88, 95), "wood", "beam", "beam", False, planks(20, "z", "x", 7, .9, "wood", 66), ink=True, boost=.03)
    for x in (-72, -24, 24, 72): sc.add(box(x - 2.4, x + 2.4, -8, 0, 87.4, 95.6), "black", "beam", f"st{x}", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - 91.5) < 1.1, .3, 0)), ink=True, line=.6, boost=.12)
    for x, a in ((-88, 180), (-57, 180), (57, 180), (88, 180)): sword(sc, (x, -5, 88), rot("y", a), f"sw{x}", .62)
    for x in (-34, 34): f = Fig(sc, (x, -5, 84), grp=f"axe{x}"); f.add(tube([(0, 0, 4), (0, 0, -20)], .95, 8, bend=False), "wood", "haft", boost=.06); q = 1 if x > 0 else -1; f.add(slab([(-.8 * q, -14), (-7 * q, -11), (-8.2 * q, -15), (-7 * q, -19.4), (-.8 * q, -17)], 1.5), "iron", "bit", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 0]) > 6.2, .22, .02)))
    # a shield over crossed blades in the middle
    for a in (38, -38): sword(sc, (13.5 * (1 if a > 0 else -1) * -1, -3.5, 62), rot("y", a), f"cross{a}", .62)
    item_in(sc, lambda s: goods.shield(s), 0, -8, 62, "crest", .50)
    for i, x in enumerate((-48, 48)): torch(sc, x, -4, 63, ph + i, .92, 1.02, 36)
    sc.lamp((0, -62, 74), .40, 70, True, False); sc.lamp((-90, -40, 40), .30, 40, True, False); sc.lamp((90, -40, 40), .30, 40, True, False)
    # the floor, its worn front step, and the pedestals
    floor(sc, -102, 102, -48, 0, 0, bricks(12, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.8), step=3, boost=.0)
    sc.add(box(-102, 102, -52, -46, -8, 1.2), "stone", "step", "step", False, bricks(30, 25, seed=12, rough=.7), ink=True, boost=.05, line=.6)
    for i, x in enumerate(AT):
        k = dict(grp=f"ped{i}", ink=True); st = lambda R, N, P: dict(add=np.where(N[:, 2] > .8, .06, 0) + np.where(h1(np.floor(R[:, 0] / 2.6) * 3.3 + np.floor(R[:, 2] / 2.4) * 5.9 + np.floor(R[:, 1] / 3) * 1.7 + i) > .93, -.12, 0))
        sc.add(lathe(x, -20, 0, [(19.5, 0), (19.5, 2.6), (17.4, 3.4)], 40), "stone", name="foot", paint=st, line=.6, boost=.02, **k); sc.add(lathe(x, -20, 3, [(16.2, 0), (15.6, 4), (16.6, 5.4), (18.4, 5.6), (18.4, TOP - 3), (.1, TOP - 2.99)], 40), "stone", name="drum", paint=st, line=.6, boost=.09, **k)
        for q in range(10): a = math.radians(q * 36 + 18); sc.add(ball(x + 18.4 * math.cos(a), -20 + 18.4 * math.sin(a), TOP - 1.3, .8, .8, .8, U=6, Vn=4), "gold", name=f"stud{q}", boost=.02, line=.3, **k)
    # below the step: the wall the cards hang on, dim and quiet
    sc.add(box(-102, 102, -46, -44, -320, -8), "stone", "low", "low", False, bricks(10.4, 19, seed=44, rough=.75), boost=-.06); sc.lamp((0, -120, -60), .36, 150, False, False); sc.lamp((-10, -120, -220), .30, 150, False, False)


if __name__ == "__main__": bands(hall, W, H, X0, "hall")
