"""The four XP Stones Grubbins always has, on clear 40x40 cells like items.py's pieces -> out/_st_<id>.png, and three quarters as big: out/_ss_<id>.png.
RUN  blender -b --factory-startup -P stones.py   then node stones.cjs   The order is the game's: src/meta/stones.ts.
Their marks burn in the colour of a unit's XP bar; one, two and three of them tell the sizes apart. The Double XP Stone is a pair."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng import *
from goods import S, scene, put


def chevrons(zs, half, thick=1.5, cx=0.0):
    """Marks like the point of an arrow, one above the other, their tips at the heights zs."""
    def on(r):
        x = np.abs(r[:, 0] - cx); hit = np.zeros(len(r), bool)
        for z in zs: hit |= (x < half) & (np.abs(r[:, 2] - (z - x * 0.72)) < thick)
        return hit
    return on


def rock(rings, seg=9, turn=0.0, rough=0.7, seed=1.0):
    """A hewn stone: few sides, every corner a little off."""
    V, F = loft(rings, seg); V = np.array(V, float); n = np.arange(len(V))
    V[:, 0] += (h1(n + seed) - .5) * rough * 2; V[:, 2] += (h1(n * 1.7 + seed) - .5) * rough
    V[:, 2] = np.maximum(V[:, 2], 0)
    return [tuple(v) for v in V @ np.array(rot("z", turn)).T], F


def stone(sc, name, rings, mark, glow="ember", at=(0, 0, 0), tilt=0, turn=0, seed=1.0, dark=0.0):
    def paint(r, N, P):
        lit = mark(r) & (N[:, 1] < -0.15); vein = np.mod(r[:, 0] * 0.7 + r[:, 2] * 0.5 + 40, 7.3) < 0.7
        return dict(mat=np.where(lit, MI[glow], MI["granite"]), add=np.where(lit, 0.10, np.where(vein, -0.16, 0.05) - dark))
    put(sc, rock(rings, 9, turn, 0.7, seed), "granite", name, rot("y", tilt), at, False, paint=paint)


def small(sc):
    stone(sc, "s", [(0, 7.4, 5.6, 0, 0, 2.2), (4, 9.4, 7.0, 0, 0, 2.2), (10, 8.6, 6.4, 0.3, 0, 2.2), (15, 5.4, 4.2, 0.4, 0, 2), (17, 0.6, .6, 0.2, 0, 2)], chevrons([11.6], 4.8), turn=8)


def large(sc):
    stone(sc, "l", [(0, 9.0, 6.6, 0, 0, 2.4), (5, 11.4, 8.0, 0, 0, 2.4), (14, 10.8, 7.6, 0.3, 0, 2.3), (21, 7.4, 5.4, 0.5, 0, 2.1), (24.5, 0.8, .8, 0.6, 0, 2)], chevrons([12.2, 18.4], 5.8), turn=6, seed=4.0)


def great(sc):
    stone(sc, "g", [(0, 9.6, 7.0, 0, 0, 3), (4, 10.6, 7.6, 0, 0, 3), (22, 9.6, 6.8, 0, 0, 3), (29, 7.2, 5.2, 0, 0, 2.6), (33.5, 0.8, .8, 0, 0, 2)], chevrons([13.6, 19.8, 26.0], 5.8), turn=4, seed=9.0)
    put(sc, loft([(1.2, 11.6, 8.6, 0, 0, 3), (4.8, 11.6, 8.6, 0, 0, 3)], 14), "gold", "band", boost=0.04, line=0.5)
    for x in (-7.2, 0, 7.2): put(sc, ball(x, -8.4, 3.0, 1.5, 1.2, 1.5, U=8, Vn=6), "ember", f"b{x}", boost=0.05)


def double(sc):
    for x, y, seed, h, lean in ((5.6, 3.0, 3.0, 1.24, 4), (-5.4, -2.6, 7.0, 1.0, -3)):
        stone(sc, f"d{x}", [(0, 6.6, 5.0, 0, 0, 2.5), (5, 7.6, 5.6, 0, 0, 2.5), (15 * h, 7.0, 5.2, 0, 0, 2.4), (20 * h, 4.8, 3.8, 0, 0, 2.1), (23.5 * h, 0.6, .6, 0, 0, 2)], chevrons([17.4 * h - (0 if h == 1 else 0.6)], 4.4, 1.5), "glassg", (x, y, 0), lean, 5, seed)
    put(sc, loft([(5.0, 13.8, 9.2, 0, 0, 2.6), (8.8, 13.8, 9.2, 0, 0, 2.6)], 18), "gold", "band", boost=0.04, line=0.5, paint=lambda r, N, P: dict(add=np.where(np.mod(r[:, 0] + r[:, 2] + 40, 4.0) < 1.2, -0.28, 0.06)))
    put(sc, ball(0, -9.4, 7.0, 2.6, 1.6, 2.6, U=8, Vn=6), "glassg", "clasp", boost=0.12)


STONES = dict(small=small, large=large, great=great, double=double)

if __name__ == "__main__":
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    for n, f in STONES.items():
        for tag, size in (("st", 0.96), ("ss", 0.74)):                                        # full size, and three quarters for a unit's page
            sc = scene(); f(sc)
            for p in sc.parts: p["V"] = np.array(p["V"]) * size
            png(os.path.join(here, f"_{tag}_{n}.png"), sc.render(-S // 2, 0, S // 2, S, alpha=True))
    print("ok stones")
