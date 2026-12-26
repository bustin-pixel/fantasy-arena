"""The three who guide you, head and shoulders, on nothing: the Archivist, Grubbins and the smith, from their own models.
RUN  blender -b --factory-startup -P busts.py -- <archivist|grubbins|smith> <frame> ...   -> out/_<who>_<frame>.png     (bash busts.sh does all of them)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "..", "keep")]
import library, rooms, gob, smiths
from library import *
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")                   # HERE is the Keep's by now


def scene(r0, amb=.16, key=.22):
    sc = Scene(25); sc.R0 = r0; sc.amb, sc.key_i = amb, key; return sc


def archivist(f):
    """0-3 the candle's four flames, 4-7 the same with his jaw down"""
    sc = scene(110, .14, .16); rooms.PH = f % 4; library.JAW = 0 if f < 4 else 2.6
    sc.lamp((-40, -46, 80), .60, 60); sc.lamp((44, -40, 60), .30, 60, False, False)
    keeper(sc); return sc.render(*BOX["archivist"], alpha=True)


def grubbins(f):
    """rest, breath, blink, an ear up; 4 and 5 his mouth open"""
    k = [dict(), dict(breath=1.1), dict(face="blink", ear=.5), dict(ear=.9), dict(), dict(ear=.9, pitch=14.5)][f]
    if f > 3: gob.GRIN = gob.GRIN2
    sc = scene(90, .22, .30); sc.lamp((-38, -50, 78), .95, 60); gob.goblin(sc, (0, 0, 14), "baron", **k)
    return gob.with_face(sc, *BOX["grubbins"], alpha=True)


MAW = [".kkkk.", "kkkkkk", ".krrk."]


def smith(f):
    """rest, breath, blink, pleased; 4 and 5 his mouth open"""
    sc = scene(100, .17, .24); sc.lamp((-60, -20, 60), 1.0, 70); sc.lamp((30, -90, 20), .45, 80, True, False); sc.lamp((70, -10, 70), .3, 50, False, False)
    smiths.dwarf(sc, idle=("rest", "breath", "blink", "b2", "rest", "b1")[f]); x0, y0, x1, y1 = BOX["smith"]
    if f > 3: h = next(p for p in sc.parts if p["name"] == "nose"); c, r = sc.at(np.mean(np.array(h["V"] if "V" in h else h["geo"][0]), 0)); sc.face.append((MAW, (c, r + 8), False))
    return smiths.paint_over(sc, sc.render(x0, y0, x1, y1, alpha=True), x0, y0)


BOX = dict(archivist=(-27, 30, 27, 104), grubbins=(-27, 27, 27, 101), smith=(-34, 41, 20, 115))   # all 54 x 74
if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]
    for f in A[1:]: png(os.path.join(OUT, f"_{A[0]}_{f}.png"), dict(archivist=archivist, grubbins=grubbins, smith=smith)[A[0]](int(f))); print("ok", A[0], f)
