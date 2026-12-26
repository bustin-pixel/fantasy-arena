import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rooms; from rooms import *
ims = []
for lift, n in ((.14, 1), (.22, 1)):
    row = []
    for fr in (0, 7):
        sc = Scene(25); room1(sc, **FR[fr]); sc.figure = sc.figure[:4] + (n,)
        for p in sc.parts:
            if p["name"] == "recess": p["boost"] = lift
        row.append(with_face(sc, 55 - 98, 62, 150 - 98, 112))
    ims.append(np.hstack(row))
png(os.path.join(OUT, "_try.png"), np.kron(np.vstack(ims), np.ones((8, 8, 1), np.uint8)))
