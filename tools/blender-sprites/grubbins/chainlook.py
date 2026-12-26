import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rooms; from rooms import *
ims = []
for k in (FR[0], FR[7], dict(flip=0.7)):
    sc = Scene(25); room1(sc, **k); ims.append(with_face(sc, 62 - 98, 90, 122 - 98, 134))
png(os.path.join(OUT, "_try.png"), np.kron(np.hstack(ims), np.ones((10, 10, 1), np.uint8)))
