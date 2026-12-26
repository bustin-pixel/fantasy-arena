"""What the panels stand on: the alcove behind a unit's Info, the open satchel the Bag is. MOCKUP.   RUN bash keep.sh panels alcove | satchel"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keng import *


# ---- one tall niche between two torches; a unit's feet go on row 93, column 90. The gear hangs on the boards either side
AW, AH = 181, 112
def alcove(sc, ph=0):
    sc.R0 = 95; sc.amb, sc.key_i = .15, .15; rooms.PH = ph
    wall_with(sc, 0, -93, 93, 0, 108, [(0, 33, 0, 47)], bricks(8.4, 15, seed=8), dep=13, trim=5.4)
    sc.add(box(-40, 40, 13, 14, 0, 92), "stone", "wall", "nback", False, bricks(8.4, 13, seed=21, rough=.6), boost=-.19)
    for q in (-1, 1):                                                                        # oak boards in iron, where the gear hangs
        a, b = (-92, -51) if q < 0 else (51, 92)
        sc.add(box(a, b, -3, 0, 5, 104), "wood", f"bd{q}", "boards", False, planks(10.2, "x", "z", 5 + q, .9, "wood", 70), ink=True, boost=-.07, line=.7)
        for z in (12, 53, 97): sc.add(box(a - 1, b + 1, -4, 0, z - 2.6, z + 2.6), "black", f"bd{q}", f"band{z}", False, lambda R, N, P, z=z: dict(add=np.where((np.mod(np.floor(R[:, 0] + 200), 9) < 2) & (np.abs(R[:, 2] - z) < 1.1), .3, 0)), ink=True, boost=.12, line=.5)
        x = q * 44.6; sc.add(box(x - 5.4, x + 5.4, -4, 0, 0, 104), "stone", "pier", f"p{q}", False, bricks(9.4, 11, seed=31 + q), ink=True, boost=.02, line=.7)
        torch(sc, x, -4, 60, ph + (q > 0), .92, 1.05, 36)
    # a keystone with a skull on it
    sc.add(slab([(-6, 77), (-7.6, 90), (7.6, 90), (6, 77)], 5), "stone", "key", "key", False, ink=True, boost=.10); skull(sc, 0, -5.4, 80.5, .74, "key")
    sc.lamp((0, -62, 74), .42, 70, True, False); sc.lamp((-84, -40, 50), .34, 42, True, False); sc.lamp((84, -40, 50), .34, 42, True, False)
    floor(sc, -96, 96, -52, 15, 0, bricks(12, 21, up="y", seed=6, mat="cobble", ce=1.0, rough=.8), step=3)
    st = lambda R, N, P: dict(add=np.where(N[:, 2] > .8, .06, 0) + np.where(h1(np.floor(R[:, 0] / 2.6) * 3.3 + np.floor(R[:, 2] / 2.4) * 5.9 + np.floor(R[:, 1] / 3) * 1.7) > .93, -.12, 0)); k = dict(grp="ped", ink=True); T = 9.5
    sc.add(lathe(0, -12, 0, [(27.5, 0), (27.5, 2.6), (25.4, 3.4)], 48), "stone", name="foot", paint=st, line=.6, boost=.02, **k); sc.add(lathe(0, -12, 3, [(23.6, 0), (23, 3.2), (24.2, 4.4), (26, 4.6), (26, T - 3), (.1, T - 2.99)], 48), "stone", name="drum", paint=st, line=.6, boost=.09, **k)
    for q in range(14): a = math.radians(q * 360 / 14 + 13); sc.add(ball(26 * math.cos(a), -12 + 26 * math.sin(a), T - 1.2, .8, .8, .8, U=6, Vn=4), "gold", name=f"stud{q}", boost=.02, line=.3, **k)


# ---- the satchel, lying open: the flap thrown back with the carrying strap behind it, dark lining where the pieces lie, a pocket along the foot
SW, SH = 195, 344
def satchel(sc, ph=0):
    sc.R0 = 344; sc.amb, sc.key_i = .06, 0; Z = lambda r: (sc.R0 - r) / sc.ce
    top, lip, pocket, foot = Z(15), Z(59), Z(304), Z(352)
    grain = lambda s, amt=.09: worn_leather(s, amt)
    def stitched(edges, s):
        """leather with a row of waxed thread along each edge: (axis, where, from, to)"""
        g = grain(s)
        def fn(R, N, P):
            a = np.array(g(R, N, P), float); m = np.full(len(R), MI["leather"])
            for ax, at, lo, hi in edges:
                u = R[:, 2 - ax]; v = R[:, ax]; on = (np.abs(v - at) < .56) & (u > lo) & (u < hi); th = on & (np.mod(np.floor(u + 400), 5) < 3); m[th] = MI["fur"]; a[th] = -.02; a[on & ~th] = -.22
            return dict(mat=m, add=a)
        return fn
    # the lining: dark velvet, quilted in diamonds with a stud where the seams cross
    def quilt(R, N, P):
        u, v = R[:, 0] / 11.0, (R[:, 2] - lip) * sc.ce / 11.0; p, q = u + v, u - v; e = np.minimum(np.abs(p - np.round(p)), np.abs(q - np.round(q))); knot = (np.abs(p - np.round(p)) < .10) & (np.abs(q - np.round(q)) < .10)
        hi = (np.mod(p, 1) > .06) & (np.mod(p, 1) < .19) & ~knot; deep = np.clip((R[:, 2] - lip + 13) / 13, 0, 1) + np.clip((np.abs(R[:, 0]) - 82) / 8, 0, 1)
        return dict(mat=np.where(knot, MI["brass"], MI["velvet"]), add=np.where(knot, .12, np.where(e < .05, -.17, np.where(hi, .10, 0))) - deep * .15)
    sc.add(box(-92, 92, 9, 10, pocket - 12, lip + 6), "velvet", "lining", "lining", False, quilt, boost=-.33, cast=False)
    # the sides
    for q in (-1, 1): a, b = sorted((q * 98, q * 90)); sc.add(box(a, b, -2, 12, foot, lip + 4), "leather", "bag", f"side{q}", False, stitched([(0, q * 94, foot, lip - 2)], 3 + q), ink=True, boost=.04)
    # the flap, its corners rounded, and the fold it hangs from
    n = 9; pts = [(-97.4, lip)] + [(-97.4 + 15 * (1 - math.cos(t * math.pi / 2 / n)), top - 15 + 15 * math.sin(t * math.pi / 2 / n)) for t in range(n + 1)]; pts += [(-x, z) for x, z in pts[::-1]]
    sc.add(move(slab(pts, 9), 0, 3, 0), "leather", "bag", "flap", False, stitched([(2, top - 4.6, -84, 84), (0, -93.4, lip + 3, top - 14), (0, 93.4, lip + 3, top - 14)], 9), ink=True, boost=.05)
    sc.add(tube([(-97, -3, lip), (-40, -4.4, lip - 1.2), (0, -4.8, lip - 1.6), (40, -4.4, lip - 1.2), (97, -3, lip)], 3.3, 10), "leather", "bag", "roll", True, lambda R, N, P: dict(add=np.where(np.mod(np.floor(R[:, 0] + 300), 23) < 1, -.16, 0)), ink=True, boost=.10)
    # iron corners, rings and the carrying strap
    for q in (-1, 1):
        sc.add(tube([(q * 52, 6, top - 4), (q * 49, 6, top + 7), (q * 36, 6, top + 12.6), (0, 6, top + 14.6)], 2.6, 8), "leather", "strap", f"grip{q}", True, grain(5), ink=True, boost=.12)
        sc.add(box(q * 52 - 6, q * 52 + 6, -3.4, 4, top - 9.5, top + 1), "leather", "strap", f"tab{q}", False, lambda R, N, P: dict(add=np.where(np.abs(R[:, 2] - top + 8) < .6, -.2, .06)), ink=True, boost=.08)
        sc.add(ball(q * 52, -4, top - 4.6, 1.9, 1.2, 1.9, U=10, Vn=8), "brass", "strap", f"rivet{q}", ink=True, boost=.12)
    # the pocket, and the two buckled straps that hold it shut
    sc.add(box(-97.4, 97.4, -6, 8, foot, pocket), "leather", "pocket", "pocket", False, stitched([(2, pocket - 5, -90, 90)], 14), ink=True, boost=.03)
    sc.add(tube([(-97.4, -6, pocket), (97.4, -6, pocket)], 2.4, 9, bend=False), "leather", "pocket", "hem", True, grain(7), ink=True, boost=.12)
    for q in (-1, 1):
        x = q * 70; k = dict(grp=f"buckle{q}", ink=True)
        sc.add(box(x - 5, x + 5, -10, -6, pocket - 11, pocket + 15), "leather", name="belt", paint=lambda R, N, P, x=x: dict(add=np.where(np.abs(np.abs(R[:, 0] - x) - 3.6) < .5, -.18, .04)), boost=.13, **k)
        for a, b, c, d in ((-7, 7, 4.4, 6.6), (-7, 7, -6.6, -4.4), (-7, -4.8, -6, 6), (4.8, 7, -6, 6)): sc.add(box(x + a, x + b, -12, -9.6, pocket + 1 + c, pocket + 1 + d), "brass", name=f"fr{a}{c}", boost=.10, line=.3, **k)
        sc.add(box(x - .9, x + .9, -12.6, -10, pocket - 5, pocket + 6.6), "brass", name="pin", boost=.22, line=.3, **k)
    sc.lamp((-900, -5200, 2300), .55, 60000, True, False)


def bands_clear(fn, W, H, X0, name):
    """bands(), on nothing"""
    A = sys.argv[sys.argv.index("--") + 1:]; k, of = map(int, A[1].split("/")); sc = Scene(25.0); fn(sc); a, b = H * k // of, H * (k + 1) // of
    png(os.path.join(OUT, f"_{name}_{k:02d}.png"), sc.render(X0, a - 2, X0 + W, b + 2, alpha=True)[2:-2])


if __name__ == "__main__":
    if "alcove" in sys.argv: bands(alcove, AW, AH, -90, "alcove")
    else: bands_clear(satchel, SW, SH, -97, "satchel")
