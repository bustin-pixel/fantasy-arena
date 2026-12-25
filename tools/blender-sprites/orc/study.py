"""Study of the current orc and the melee bruisers: contact sheets + measurements.
blender -b --factory-startup -P tools/blender-sprites/orc/study.py
"""
import os
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIX = os.path.abspath(os.path.join(HERE, "..", "..", "..", "public", "sprites", "pixel"))
OUT = os.path.join(HERE, "study")
os.makedirs(OUT, exist_ok=True)


def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return (np.flipud(buf.reshape(h, w, 4)) * 255 + 0.5).astype(np.uint8)


def save(path, arr):
    h, w, _ = arr.shape
    img = bpy.data.images.new("o", w, h, alpha=True)
    img.pixels.foreach_set((np.flipud(arr).astype(np.float32) / 255.0).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def flat(c, bg):
    a = c[..., 3:4].astype(np.float32) / 255
    rgb = c[..., :3].astype(np.float32) * a + np.array(bg, np.float32) * (1 - a)
    return np.concatenate([rgb, np.full(c.shape[:2] + (1,), 255, np.float32)], -1).astype(np.uint8)


def big(a, k):
    return np.repeat(np.repeat(a, k, 0), k, 1)


SAND, DARK = (0xb3, 0x9a, 0x6e), (0x3a, 0x3a, 0x40)
UNITS = ["orc", "ogre", "warrior", "berserker", "knight", "aegis_knight", "skeleton"]
hexs = lambda c: "%02x%02x%02x" % tuple(int(v) for v in c)

for u in UNITS:
    for d in ("se", "ne"):
        c = load(os.path.join(PIX, f"{u}_{d}.png"))
        a = c[..., 3]
        ys, xs = np.nonzero(a > 0)
        cols, cnt = np.unique(c[a > 0][:, :3], axis=0, return_counts=True)
        print(f"{u:12s} {d} rows {ys.min()}..{ys.max()} (h {ys.max()-ys.min()+1}) cols {xs.min()}..{xs.max()} (w {xs.max()-xs.min()+1}) colours {len(cols)}")
        if u in ("orc", "ogre"):
            order = np.argsort(-cnt)
            print("   ", " ".join(f"{hexs(cols[i])}:{cnt[i]}" for i in order))
            # per row extents
            if u == "orc":
                for y in range(ys.min(), ys.max() + 1):
                    r = np.nonzero(a[y] > 0)[0]
                    print(f"    row {y}: {r.min()}..{r.max()}  " + "".join("#" if a[y, x] else "." for x in range(8, 76)))

for d in ("se", "ne"):
    row = [load(os.path.join(PIX, f"{u}_{d}.png"))[6:78, 6:76] for u in UNITS]
    save(os.path.join(OUT, f"bruisers_{d}.png"), np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in row[:4]], 1) for bg in (SAND, DARK)], 0))
    save(os.path.join(OUT, f"bruisers2_{d}.png"), np.concatenate([np.concatenate([big(flat(c, bg), 4) for c in row[4:]], 1) for bg in (SAND, DARK)], 0))
    for u in ("orc", "ogre", "berserker"):
        for a in ("idle", "walk", "attack", "death"):
            s = load(os.path.join(PIX, f"{u}_{d}_{a}.png"))
            fr = [s[:, i * 80:(i + 1) * 80] for i in range(8)]
            sheet = np.concatenate([np.concatenate([big(flat(c[4:78, :], DARK), 3) for c in fr[:4]], 1),
                                    np.concatenate([big(flat(c[4:78, :], DARK), 3) for c in fr[4:]], 1)], 0)
            save(os.path.join(OUT, f"anim_{u}_{d}_{a}.png"), sheet)
            if u == "orc":
                m = []
                for i, c in enumerate(fr):
                    ys, xs = np.nonzero(c[..., 3] > 0)
                    m.append(f"{i}:L{xs.min()} T{ys.min()} R{79-xs.max()} B{ys.max()}")
                print(f"orc {d} {a} margins: " + "  ".join(m))
# zoom of the orc at 8x
for d in ("se", "ne"):
    c = load(os.path.join(PIX, f"orc_{d}.png"))[20:76, 10:72]
    save(os.path.join(OUT, f"zoom_orc_{d}.png"), np.concatenate([big(flat(c, bg), 8) for bg in (SAND, DARK)], 1))
