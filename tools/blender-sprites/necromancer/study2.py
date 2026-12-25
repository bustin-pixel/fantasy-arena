import os, numpy as np, colorsys, bpy, glob
HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
ms = np.load(os.path.join(HERE, "study", "master_palette.npy"))
def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)
rows = []
for c in ms:
    h, s, v = colorsys.rgb_to_hsv(*(c / 255.0))
    rows.append((h * 360, s, v, "#%02x%02x%02x" % tuple(c)))
def show(name, f):
    sel = sorted([r for r in rows if f(r)], key=lambda r: r[2])
    print(name, len(sel), ":", " ".join(f"{r[3]}" for r in sel))
show("violet/purple (h 250-300, s>.25)", lambda r: 250 <= r[0] <= 300 and r[1] > 0.25)
show("magenta/pink (h 300-345, s>.25)", lambda r: 300 < r[0] <= 345 and r[1] > 0.25)
show("blue-violet (h 225-250, s>.25)", lambda r: 225 <= r[0] < 250 and r[1] > 0.25)
show("bone/cream (h 30-60, s<.35, v>.4)", lambda r: 30 <= r[0] <= 60 and r[1] < 0.35 and r[2] > 0.4)
show("brown (h 10-40, s>.35, v<.7)", lambda r: 10 <= r[0] <= 40 and r[1] > 0.35 and r[2] < 0.7)
show("greys (s<.25)", lambda r: r[1] < 0.25)
show("green (h 70-170, s>.25)", lambda r: 70 <= r[0] <= 170 and r[1] > 0.25)
# measured ellipses: priest halo, mage hat brim -> camera elevation
for u, d in (("priest", "se"), ("mage", "se"), ("skeleton","se")):
    c = load(os.path.join(PIX, f"{u}_{d}.png"))
    print(u)
    for y in range(18, 74):
        print("".join("." if c[y, x, 3] == 0 else "0123456789abcdefghijklmnopqrstuvwxyz"[min(35, int((0.2126*c[y,x,0]+0.7152*c[y,x,1]+0.0722*c[y,x,2])/7.2))] for x in range(14, 70)))
