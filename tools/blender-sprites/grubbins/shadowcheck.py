"""Which room pixels change as he moves (they should not, unless he or his shadow covers them), and what his shadow does to the wall."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rooms; from rooms import *
def go(cast=True, **pose):
    sc = Scene(25); room1(sc, **pose); nroom = [i for i, p in enumerate(sc.parts)]
    gob = np.array([p["grp"] in GG for p in sc.parts]);
    if not cast:
        for p, g in zip(sc.parts, gob): p["cast"] = p["cast"] and not g
    img = sc.render(40 - 98, 48, 156 - 98, 142); OW = sc.idx[0]; return img, (OW >= 0) & ~gob[OW]
a = Scene(25); rooms.goblin = lambda *x, **k: None; room1(a); base = {p["grp"] for p in a.parts}
from gob import goblin; rooms.goblin = goblin; b = Scene(25); room1(b); GG = {p["grp"] for p in b.parts} - base; print("goblin groups", GG)
img0, r0 = go(); img1, r1 = go(False); d = (img0 != img1).any(-1) & r0 & r1
print("wall pixels his shadow darkens at rest:", d.sum())
S = 6; out = [img0, img1]; BOXR = []
for i in range(1, 8):
    im, r = go(**FR[i]); ch = (im != img0).any(-1) & r & r0; print("frame", i, "room pixels that change:", ch.sum()); v = im.copy(); v[ch] = (255, 0, 255, 255); out.append(v)
png(os.path.join(OUT, "_shadow.png"), np.hstack([np.kron(o, np.ones((4, 4, 1), np.uint8)) for o in out[:2] + [out[4], out[7]]]))
