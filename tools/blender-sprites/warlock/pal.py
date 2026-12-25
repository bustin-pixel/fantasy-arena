import os, glob
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
master = {}
for f in sorted(glob.glob(os.path.join(PIX, "*.png"))):
    if any(f.endswith(s) for s in ("_idle.png", "_walk.png", "_attack.png", "_death.png")): continue
    c = load(f)
    if c.shape[:2] != (80, 80): continue
    u = os.path.basename(f).rsplit("_", 1)[0]
    for col in np.unique(c[c[..., 3] > 0][:, :3], axis=0).tolist():
        master.setdefault(tuple(col), set()).add(u.replace("_corpse", ""))
print("master", len(master))
def lum(c): return 0.299*c[0]+0.587*c[1]+0.114*c[2]
print("--- reds (r > 1.6*g and r > 1.6*b)")
for c in sorted(master, key=lum):
    if c[0] > 1.6*c[1] and c[0] > 1.6*c[2] and c[0] > 40:
        print("  %02x%02x%02x lum %3d  %s" % (*c, lum(c), ",".join(sorted(master[c]))[:90]))
print("--- darks lum<95, low sat or warm")
for c in sorted(master, key=lum):
    if lum(c) < 95 and not (c[0] > 1.6*c[1] and c[0] > 1.6*c[2] and c[0] > 40):
        if max(c)-min(c) < 40 or (c[0] >= c[1] >= c[2]):
            print("  %02x%02x%02x lum %3d  %s" % (*c, lum(c), ",".join(sorted(master[c]))[:90]))
print("--- oranges/yellows hot")
for c in sorted(master, key=lum):
    if c[0] > 200 and c[1] > 80 and c[2] < 170 and c[0] > c[1] > c[2]:
        print("  %02x%02x%02x lum %3d  %s" % (*c, lum(c), ",".join(sorted(master[c]))[:90]))
