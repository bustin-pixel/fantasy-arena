"""Study of the existing pixel roster: contact sheets + measurements.
blender -b --factory-startup -P tools/blender-sprites/necromancer/study.py
"""
import os, sys, glob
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
UNITS = ["necromancer", "warlock", "lich", "mage", "archmage", "knight", "archer", "skeleton", "priest", "rogue"]
hexs = lambda c: "#%02x%02x%02x" % tuple(int(v) for v in c)

# ---- measurements
print("=== per-unit (se still)")
cols_by_unit = {}
for u in UNITS:
    for d in ("se", "ne"):
        p = os.path.join(PIX, f"{u}_{d}.png")
        if not os.path.exists(p):
            print(u, d, "missing"); continue
        c = load(p)
        a = c[..., 3]
        ys, xs = np.nonzero(a > 0)
        cols = np.unique(c[a > 0][:, :3], axis=0)
        cols_by_unit[(u, d)] = set(map(tuple, cols.tolist()))
        print(f"{u:12s} {d} size {c.shape[1]}x{c.shape[0]} rows {ys.min()}..{ys.max()} (h {ys.max()-ys.min()+1}) cols {xs.min()}..{xs.max()} (w {xs.max()-xs.min()+1}) colours {len(cols)} alphas {sorted(set(np.unique(a).tolist()))}")

# master palette: union across all stills (files without _idle/_walk/_attack/_death, incl corpse?)
stills = [f for f in sorted(glob.glob(os.path.join(PIX, "*.png")))
          if not any(f.endswith(s) for s in ("_idle.png", "_walk.png", "_attack.png", "_death.png"))]
master = {}
nunits = {}
for f in stills:
    c = load(f)
    if c.shape[0] != 80 or c.shape[1] != 80:
        continue
    a = c[..., 3]
    cols, cnt = np.unique(c[a > 0][:, :3], axis=0, return_counts=True)
    unit = os.path.basename(f).rsplit("_", 1)[0]
    for col, n in zip(map(tuple, cols.tolist()), cnt):
        master[col] = master.get(col, 0) + int(n)
        nunits.setdefault(col, set()).add(unit)
print(f"=== master palette: {len(master)} colours over {len(stills)} stills")
top = sorted(master.items(), key=lambda kv: -len(nunits[kv[0]]))[:60]
print("most shared:", " ".join(f"{hexs(c)}({len(nunits[c])})" for c, n in top))
np.save(os.path.join(OUT, "master_palette.npy"), np.array(sorted(master.keys()), dtype=np.uint8))
# master palette swatch, sorted by luma
ms = np.array(sorted(master.keys(), key=lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]), dtype=np.uint8)
W = 64
rows = []
for i in range(0, len(ms), W):
    r = np.zeros((1, W, 4), np.uint8); r[..., 3] = 255
    seg = ms[i:i + W]
    r[0, :len(seg), :3] = seg
    rows.append(big(r, 12))
save(os.path.join(OUT, "master_palette.png"), np.concatenate(rows, 0))

for u in ("necromancer", "warlock", "lich", "skeleton", "mage", "knight"):
    c = load(os.path.join(PIX, f"{u}_se.png")); a = c[..., 3]
    cols, cnt = np.unique(c[a > 0][:, :3], axis=0, return_counts=True)
    o = np.argsort(-cnt)
    print(f"--- {u} se palette:", " ".join(f"{hexs(cols[i])}:{cnt[i]}" for i in o))
    # outline colour: colours of silhouette-edge pixels
    solid = a > 0
    p = np.pad(solid, 1)
    edge = solid & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    ec, en = np.unique(c[edge][:, :3], axis=0, return_counts=True)
    o = np.argsort(-en)
    print(f"    edge pixels {edge.sum()}:", " ".join(f"{hexs(ec[i])}:{en[i]}" for i in o[:8]))

# ---- contact sheets
for d in ("se", "ne"):
    cells = [load(os.path.join(PIX, f"{u}_{d}.png")) for u in UNITS]
    for name, bg in (("sand", SAND), ("dark", DARK)):
        row1 = np.concatenate([big(flat(c, bg), 4) for c in cells[:5]], 1)
        row2 = np.concatenate([big(flat(c, bg), 4) for c in cells[5:]], 1)
        save(os.path.join(OUT, f"roster_{d}_{name}.png"), np.concatenate([row1, row2], 0))
# big single views (8x) of the necromancer, warlock, lich
for u in ("necromancer", "warlock", "lich", "skeleton", "mage", "knight", "archer"):
    cs = [load(os.path.join(PIX, f"{u}_{d}.png")) for d in ("se", "ne")]
    save(os.path.join(OUT, f"big_{u}.png"), np.concatenate([big(flat(c[14:76, 12:68], SAND), 8) for c in cs], 1))
# animation sheets: necromancer strips
for u in ("necromancer", "warlock", "knight"):
    for d in ("se", "ne"):
        rows = []
        for an in ("idle", "walk", "attack", "death"):
            p = os.path.join(PIX, f"{u}_{d}_{an}.png")
            if os.path.exists(p):
                rows.append(big(flat(load(p), DARK), 2))
        save(os.path.join(OUT, f"anim_{u}_{d}.png"), np.concatenate(rows, 0))
# frame-to-frame change counts of existing necromancer
for an in ("idle", "walk", "attack"):
    s = load(os.path.join(PIX, f"necromancer_se_{an}.png"))
    fr = [s[:, i * 80:(i + 1) * 80] for i in range(8)]
    ch = [int(np.any(fr[i] != fr[(i + 1) % 8], axis=-1).sum()) for i in range(8)]
    tops = [int(np.nonzero((f[..., 3] > 0).any(1))[0].min()) for f in fr]
    bots = [int(np.nonzero((f[..., 3] > 0).any(1))[0].max()) for f in fr]
    xs = [(int(np.nonzero((f[..., 3] > 0).any(0))[0].min()), int(np.nonzero((f[..., 3] > 0).any(0))[0].max())) for f in fr]
    ncol = len(np.unique(s[s[..., 3] > 0][:, :3], axis=0))
    print(f"necromancer se {an}: changed px/step {ch}; top rows {tops}; bottom rows {bots}; x {xs}; colours in strip {ncol}")
c = load(os.path.join(PIX, "necromancer_corpse_se.png"))
print("corpse", c.shape, np.nonzero((c[..., 3] > 0).any(1))[0].min(), np.nonzero((c[..., 3] > 0).any(1))[0].max())
