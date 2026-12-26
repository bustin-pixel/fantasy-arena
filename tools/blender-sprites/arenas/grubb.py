"""An open book lying on the floor."""
from akit import *
def tome(sc, c, r, sd):
    a = (float(h1(sd * 3.3)) - .5) * 70; f = Fig(sc, at(c, r), rot("z", a), f"tome{c}"); f.add(box(-11, 11, -7.5, 7.5, 0, 1.6), ("red", "blue", "leather", "velvet")[sd % 4], "cov", False, line=.4); [f.add(move(box(0, 9.6, -6.5, 6.5, 0, 1.6), 0, 0, 1.6, R=rot("y", q) if q > 0 else rot("z", 180) @ rot("y", -q)), "paper", f"pg{q}", False, lambda R, N, P: dict(add=np.where((np.mod(np.floor(R[:, 1] / 1.6), 2) == 0) & (h1(np.floor(R[:, 0]) * 3 + np.floor(R[:, 1] / 1.6)) > .3), -.22, -.08)), line=.4) for q in (4, -4)]
