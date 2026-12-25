"""ASCII view of a sprite region: blender -b --factory-startup -P peek.py -- <png> [y0 y1 x0 x1]"""
import sys
import bpy
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
import os
img = bpy.data.images.load(os.path.abspath(a[0]))
w, h = img.size
buf = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(buf)
im = (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
y0, y1, x0, x1 = (int(v) for v in a[1:5]) if len(a) >= 5 else (0, h, 0, w)
L = {"1b2d4d": "#", "4a4f5c": "1", "667080": "2", "8d97a6": "3", "b4bdc9": "4", "dde3ec": "5", "805300": "g", "be862d": "G",
     "e9bc7a": "Y", "233495": "b", "285bab": "B", "4760d9": "C", "0d0b12": "X", "17141f": "m", "2a2636": "m", "332c3f": "n",
     "453f52": "n", "241f2e": "l", "3a2718": "l", "5b3f26": "L", "7d5a36": "L", "121832": "k", "26465e": "K"}
print("   " + "".join(str(x % 10) for x in range(x0, x1)))
for y in range(y0, y1):
    print("%2d " % y + "".join("." if im[y, x, 3] == 0 else L.get("%02x%02x%02x" % tuple(im[y, x, :3]), "?") for x in range(x0, x1)))
