"""-- <arena> k/of [@WxH] : a dungeon arena with its ways out. Job 0.. = the whole picture shut, then each way in STEPS frames; every k-th job is this process's.
out/gates/<arena>[_WxH]_<job>.png and .dep (how near each pixel is, so a unit can walk behind an arch)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akit import *
from arenas import ALL
from rooms1 import ALL1
from rooms2 import ALL2
from rooms3 import ALL3
ALL = {**ALL, **ALL1, **ALL2, **ALL3}
STEPS = 7
A = sys.argv[sys.argv.index("--") + 1:]; name, (k, of) = A[0], map(int, A[1].split("/")); q = [a for a in A if a[0] == "@"]; only = [a[1:] for a in A if a[0] == "="]
if q: window(*map(int, q[0][1:].split("x")))
F.ways = True; NX = {"deep_forge": -34}.get(name, 0); D_ = os.path.join(keng.OUT, "gates"); os.makedirs(D_, exist_ok=True); tag = name + (q[0].replace("@", "_") if q else "")
R = F.rows; NB = 3 if R > 600 else 4; full = (-F.half, F.half * 2)
jobs = [("shut%d" % i, {}, -F.half, R * i // NB, F.half, R * (i + 1) // NB) for i in range(NB)]
side = {"w": (-F.half if F.half < 260 else -(181 + F.dx) - 70, -(181 + F.dx) + 92), "e": ((181 + F.dx) - 92, F.half if F.half < 260 else 181 + F.dx + 70)}
for i in range(1, STEPS + 1):
    t = i / STEPS; jobs += [(f"n{i}", {"n": t}, NX - 132, 0, NX + 132, min(F.foot + 62, R))]; jobs += [(f"{d}{i}", {d: t}, side[d][0], int(M(300)) - 76, side[d][1], int(M(372)) + 40) for d in "we"]
if only: jobs = [j for j in jobs if j[0] in only]
for n, (jn, op, x0, y0, x1, y1) in enumerate(jobs):
    if n % of != k: continue
    F.open = op; F.gap = None; sys.setrecursionlimit(5000); sc = Scene(ELEV); PH[0] = 0; ALL[name](sc); img = sc.render(x0, y0 - 2, x1, y1 + 2)[2:-2]
    for art_, x, y, pal in getattr(sc, "stamps", []): stamp(img, art_, x - x0, y - y0, pal)
    png(os.path.join(D_, f"{tag}_{jn}.png"), img); dp = sc.depth_px[2:-2].copy(); hol = [i for i, p in enumerate(sc.parts) if p["grp"] in getattr(sc, "hollow", ())]
    if hol: dp[np.isin(sc.idx[0][2:-2], hol) & (sc.idx[1][2:-2] == MI["hole"])] = -1e9
    with open(os.path.join(D_, f"{tag}_{jn}.dep"), "wb") as f: f.write(np.array([x0 + F.half, y0, x1 - x0, y1 - y0, F.foot, getattr(sc, "slope", 0), NX, 181 + F.dx, M(300), M(372)], "<f4").tobytes() + dp.astype("<f4").tobytes())
