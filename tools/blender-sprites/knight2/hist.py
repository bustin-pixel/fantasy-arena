import bpy, sys, numpy as np, os
args = sys.argv[sys.argv.index("--") + 1:]
for p in args:
    im = bpy.data.images.load(os.path.abspath(p))
    a = (np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4) * 255 + 0.5).astype(np.uint8)
    m = a[..., 3] > 0
    c, n = np.unique(a[m][:, :3], axis=0, return_counts=True)
    o = np.argsort(-n)
    print("[hist]", os.path.basename(p), int(m.sum()), "px:", " ".join("%02x%02x%02x:%d" % (*c[i], n[i]) for i in o))
