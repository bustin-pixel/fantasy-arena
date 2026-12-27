"""The rare Slime's moves, for both of its sizes: extra clips made from the approved model, which is only read here
(../slime_knight/blob_big.py draws it at its new size, out of ../slime_knight/blob.py).
  blender -b --factory-startup -P slime_rare_moves.py -- --unit slime|slime_grown [--dirs s,e] [--clips gulp,belly] [--ss 4]
  gulp    5: 0 sinks and spreads, 1 a dark maw opens the way it faces, 2 reared up, the maw as wide as it goes, 3 SNAPS SHUT over
          somebody, 4 settles, round and fat
  belly   4, loop: round and fat, wobbling (the game draws who is in there over the middle of it)
  spit    3: 0 squeezes itself thin in the middle, 1 THE MAW BURSTS OPEN, 2 falls back, wobbling
  bounce  7: 0 squashed, 1 squashed flat, trembling, 2 SHOOTS UP, drawn long, 3 a ball in the air, 4 drawn long, coming down,
          5 SPLAT, 6 nearly itself. The height of the leap is not in the pictures: the game lifts it
  call    5: 0 dips, 1-2 loop, shivering in waves, 3 SWELLS as something runs into it, 4 nearly itself
It has no arms and stays a blob: everything is the one skin of the dome, pushed about. The maw is a real hollow in its front, so it
is a bite out of its outline from the side, and from behind only the darkness in the gel tells of it.
-> out_rare/<unit>_<dir>_<clip>.png, its foot point at (cell / 2, cell - 8), and out_rare/slime_points.json: unit, clip, dir, then for each
frame where its mouth, the middle of its belly and the top of it are, in sprite px from the foot point (--points: only that file)."""
import json, math, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ME, "..", "slime_knight"))
from blob_big import SRC, UNITS, patched
A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda n, d: A_[A_.index(n) + 1] if n in A_ else d
UNIT_ = opt("--unit", "slime")
WANT = opt("--dirs", "s,se,e,ne,n,nw,w,sw").split(",")
CLIPS = opt("--clips", "gulp,belly,spit,bounce,call").split(",")
OUT_ = os.path.abspath(opt("--out", os.path.join(ME, "out_rare")))
CELLS = dict(slime=176, slime_grown=208)
sys.argv = [sys.argv[0], "--", "--ss", opt("--ss", "4"), "--out", OUT_]
src = patched(UNIT_, UNITS[UNIT_][0], int(opt("--cell", CELLS[UNIT_])))
src = src[:src.index("\ncells = {}")]


def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)


cut("'mesh': (128, 64)", "'mesh': (192, 96)")
# what a ray hit: 1 a drop, 2 the inside of the maw, 3 a string of slime across it
cut("    hgt = np.zeros((CELL, CELL))\n", "    hgt, maw_, str_, deep_ = (np.zeros((CELL, CELL)) for _ in range(4))\n")
cut("            n_hit, ns, ds, ks, zs = 0, np.zeros(3), 0.0, 0.0, 0.0\n", "            n_hit, ns, ds, ks, zs = 0, np.zeros(3), 0.0, 0.0, 0.0\n            m2, m3, md = 0, 0, 0.0\n")
cut('                    ks += P["kind"][hit[2]]\n', '''                    kk = P["kind"][hit[2]]
                    ks += kk == 1
                    if kk == 2:
                        q_ = P["mm"][tri[0]] * (1 - b1 - b2) + P["mm"][tri[1]] * b1 + P["mm"][tri[2]] * b2
                        m2 += q_ < 0.96
                        md += q_ if q_ < 0.96 else 0.0
                    m3 += kk == 3
''')
cut("                hgt[py, px] = zs / n_hit\n", "                hgt[py, px] = zs / n_hit\n                maw_[py, px], str_[py, px], deep_[py, px] = m2 / n_hit, m3 / n_hit, md / max(m2, 1)\n")
cut("    return dict(cov=cov, nrm=nrm, dep=dep, knd=knd, hgt=hgt)\n", "    return dict(cov=cov, nrm=nrm, dep=dep, knd=knd, hgt=hgt, maw=maw_, strand=str_, deep=deep_)\n")
# where somebody is drawn over it, and in a loop, it is calm: no patch of light or shade too small to stay, no dark band
# coming and going along the foot. In the other frames only specks go
cut("    drop = B[\"knd\"] > 0.5\n", '''    tone = settle(tone.copy(), solid, SCRAP * D["calm"] if D.get("calm") else 14, prev["tone"] if prev else None)
    drop = B["knd"] > 0.5
''')
cut("    img[low] = C_DEEP\n", "    low = low & (not D.get('calm'))\n    img[low] = C_DEEP\n")
cut("    body = solid & ~drop\n", '''    strand = solid & (B["strand"] >= 0.4)
    maw = solid & ~strand & (B["maw"] + B["strand"] > 0.5)
    body = solid & ~drop & ~maw & ~strand
''')
cut("CORE_RX * S_PX * D.get(\"sw\", 1.0), CORE_RY * H_DOME", "CORE_RX * D.get(\"core\", 1.0) * S_PX * D.get(\"sw\", 1.0), CORE_RY * D.get(\"core\", 1.0) * H_DOME")
cut("    # ---- the outline over everything\n", '''    # ---- the maw: black at the back of it, a little green left near the lips; the strings catch the light on their left
    if maw.any():
        img[maw] = np.where(B["deep"][maw] < 0.72, C_PUPIL, np.where(B["deep"][maw] < 0.90, C_OUT, C_CORE2))
    if strand.any():
        img[strand] = np.where(v[strand] > 0.45, C_LIGHT, np.where(v[strand] > 0.05, C_LIT, C_BODY))
    # ---- the seam where it shut
    for x_, y_ in P.get("seam", ()):
        for dy in range(2):
            if 0 <= y_ + dy < CELL and 0 <= x_ < CELL and body[y_ + dy, x_]:
                img[y_ + dy, x_] = C_OUT
    # ---- the outline over everything
''')
cut("B[\"nrm\"] @ GLOSS_DIR", "B[\"nrm\"] @ D.get(\"gloss_dir\", GLOSS_DIR)")
cut("B[\"hgt\"] > 0.30 * H_DOME", "B[\"hgt\"] > D.get(\"gloss_h\", 0.30) * H_DOME")
__file__ = SRC
exec(compile(src, SRC, "exec"))

own = channels
SKIRT, LEAN = V_["skirt"], V_["lean"]
v_of = lambda h: np.arcsin(np.clip(h, 0.0, 1.0) ** (1 / 0.92)) / (math.pi / 2)


def surf(u, v, D):
    """The skin at u (round it, 0 its front) and v (up it): blob.py's dome, and what the moves do to it on top:
    fat (swells round the middle), waist (depth, height, width: drawn in there), rip (depth, rings, phase: waves running up it),
    ball (how far it is a ball instead: with half width, half height, tail below, tail above), curl (bends over forwards, radians
    at the top), flare (how low its foot spreads: less = higher up), maw (half width in radians, half height, middle, both of H, depth,
    lip, how far its corners are drawn back: the bite out of its side). -> points (.., 3), and how deep in the maw each is (1 = not)"""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    g = D.get
    sz, sl, sw = g("sz", 1.0), g("sl", 1.0), g("sw", 1.0)
    z = H_DOME * np.sin(v * math.pi / 2) ** 0.92
    h = np.clip(z / H_DOME, 0.0, 1.0)
    r = (1.0 - h ** PROFILE) ** (1.0 / PROFILE) + SKIRT * g("foot", 1.0) * (1.0 - v) ** g("flare", SKIRT_POW)
    fat = FAT + g("fat", 0.0) * (0.65 if FAT else 1.0)          # (the grown one is fat already)
    if fat:
        r = r * (1.0 + fat * np.sin(math.pi * np.minimum(1.0, 0.10 + 0.86 * h)) ** 1.2)
    if g("waist"):
        d_, at_, w_ = g("waist")
        r = r * (1.0 - d_ * np.exp(-((h - at_) / w_) ** 2))
    if g("rip"):
        d_, n_, p_ = g("rip")
        r = r * (1.0 + d_ * np.sin(2 * math.pi * n_ * h - p_) * np.sin(math.pi * np.clip(h, 0.03, 0.97)) ** 0.5)
    lob, nl, sp = 0.07 * g("lob", 1.0) * V_.get("lob", 1.0), V_["lobes"], g("spin", 0.4)
    low = (1.0 - v) ** LOB_POW
    rr = r * (1.0 + lob * low * (np.sin(nl * u + sp) + 0.45 * np.sin((nl + 2) * u + 1.9))) + r * lob * low * LOB3 * np.sin((nl - 3) * u + 4.1)
    x, y, zz = rr * np.sin(u) * sw, -rr * np.cos(u) * sl, z * sz
    if g("ball"):
        t_, bw, bh, tb, ta = g("ball")
        ph = 0.05 + (math.pi - 0.05) * v ** 0.69
        rho = bw * np.sin(ph) * ((1 - np.cos(ph)) / 2 + 1e-9) ** tb * ((1 + np.cos(ph)) / 2 + 1e-9) ** ta * (1.0 + 0.025 * np.sin(3 * u + 0.8 + 4 * v))
        x, y, zz = x + (rho * np.sin(u) - x) * t_, y + (-rho * np.cos(u) - y) * t_, zz + (bh * (1 - np.cos(ph)) - zz) * t_
    y = y - (LEAN + g("lean", 0.0)) * h ** 1.4 - g("fwd", 0.0)
    x = x + g("sway", 0.0) * h ** 1.4 + g("bulge", 0.0) * np.sin(math.pi * h)
    mm = np.ones_like(x)
    if g("maw"):
        wu, wh, hm, depth, lip, gape = g("maw")
        a = (u + math.pi) % (2 * math.pi) - math.pi
        m = (np.abs(a / wu) ** 2.3 + np.abs((h - hm) / wh) ** 2.3) ** (1 / 2.3)
        ring = np.exp(-((m - 1.10) / 0.17) ** 2) * lip * np.minimum(1.0, np.abs(h - hm) / wh) ** 0.7
        x, y = x + ring * np.sin(a), y - ring * np.cos(a)
        y = y + gape * np.exp(-np.abs((h - hm) / (0.80 * wh)) ** 2.6) * np.exp(-(np.abs(a) / (1.30 * wu)) ** 4)
        y = y + depth * np.clip(1.0 - m ** 2, 0.0, 1.0) ** 0.55
        mm = np.clip(m, 0.0, 1.0)
    if g("curl"):
        al = g("curl") * h ** 1.3
        y, zz = y * np.cos(al) - zz * np.sin(al), np.maximum(y * np.sin(al) + zz * np.cos(al), 0.0)
    return np.stack([x, y, zz], -1), mm


EYE_AT, EYES = V_["eye_at"], {}
UU, VV = np.meshgrid(2 * math.pi * np.arange(NU) / NU, np.arange(NV + 1) / NV)
FACES = dome(H_DOME, {})[1]
OLD = dome(H_DOME, own("idle", 0))[0]


def dome(H, D):
    P_, _ = surf(UU, VV, D)
    return np.concatenate([P_.reshape(-1, 3), [[0.0, -D.get("fwd", 0.0), 0.0]]]), FACES


print(f"[moves] {UNIT_}: the skin of the still, off by at most {np.abs(dome(H_DOME, own('idle', 0))[0] - OLD).max():.1e} from the model's")


def tube(pts, rad, n=8):
    """A string through the points, as thick as rad says at each."""
    pts, ax = np.asarray(pts), None
    vs, fs = [], []
    d = pts[-1] - pts[0]; d /= np.linalg.norm(d)
    s1 = np.cross(d, [0.0, 1.0, 0.0]); s1 /= np.linalg.norm(s1)
    s2 = np.cross(d, s1)
    for p, r in zip(pts, rad):
        for i in range(n):
            t = 2 * math.pi * i / n
            vs.append(p + r * (math.cos(t) * s1 + math.sin(t) * s2))
    for j in range(len(pts) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            fs += [(a, b, b + n), (a, b + n, a + n)]
    return np.array(vs), fs


def strings(D):
    """The slime that hangs in the maw: from lip to lip, or (part < 1) only so far down from the upper one, (part < 0) up from the lower."""
    wu, wh, hm = D["maw"][:3]
    out = []
    for f_, slant, part, th in D.get("strings", ()):
        dh = lambda q: wh * (1.0 - abs(q) ** 2.3) ** (1 / 2.3)
        top = surf(f_ * wu, v_of(np.array(hm + 1.03 * dh(f_))), D)[0]
        bot = surf((f_ + slant) * wu, v_of(np.array(max(0.02, hm - 1.03 * dh(f_ + slant)))), D)[0]
        a, b = (top, bot) if part > 0 else (bot, top)
        t = np.linspace(0.0, 1.0, 9)[:, None]
        pts = a + (b - a) * t * abs(part)
        q = t[:, 0]
        rad = th * (0.34 + 0.66 * (2 * q - 1) ** 2 if part == 1 else 1.15 * (1 - q) ** 0.7 + 0.06)
        out.append(tube(pts, rad))
    return out


def still(**k):
    D = own("idle", 0)
    D.update(bub=None, foot=1.0)
    s = k.pop("keep", 0.0)
    D["sway"], D["bulge"] = D["sway"] * s, D["bulge"] * s
    D.update(k)
    return D


def spread(sz, w, foot, lean=0.0, **k):
    return still(sz=sz, sl=w, sw=w, foot=foot, lean=lean, **k)


TAU = 2 * math.pi
unit3 = lambda *p: np.array(p) / np.linalg.norm(p)
GAPE = ((-0.62, 0.05, 1, 0.070), (-0.26, -0.06, 0.55, 0.080), (0.12, 0.0, 0.34, 0.075), (0.40, 0.03, 0.50, 0.080), (0.68, -0.06, 1, 0.062), (-0.02, 0.0, -0.30, 0.070))
BURST = ((-0.66, -0.03, 0.40, 0.075), (-0.25, 0.0, 0.62, 0.080), (0.12, 0.0, 0.34, 0.075), (0.50, 0.03, 0.55, 0.080), (-0.45, 0.0, -0.30, 0.075), (0.30, 0.0, -0.36, 0.080))
FULL = dict(calm=1.3, flare=6, eyes_at=(0.54, 0.83), core=1.14, gloss_dir=unit3(-0.66, -0.40, 0.64))          # what it looks like with somebody in it


def clip_gulp(i):
    return [
        spread(0.74, 1.14, 1.7, -0.04, keep=0.5),
        spread(1.06, 1.02, 1.1, -0.04, curl=-0.08, maw=(0.70, 0.15, 0.36, 0.75, 0.09, 0.45), core=1.10, strings=((-0.45, 0.05, 1, 0.085), (0.10, -0.05, 1, 0.075), (0.55, 0.0, 1, 0.085))),
        still(sz=1.46, sl=1.00, sw=1.08, foot=1.0, lean=-0.02, curl=-0.36, maw=(1.04, 0.255, 0.36, 0.80, 0.14, 0.80), core=1.20, gloss_h=0.78, eyes_at=(0.48, 0.77), strings=GAPE),
        still(sz=1.04, sl=1.10, sw=1.14, foot=1.3, lean=0.36, curl=0.55, fat=0.14, flare=9, eyes=1, eyes_at=(0.48, 0.84), seam=(1.05, 0.34, -0.12)),
        spread(0.92, 1.06, 1.0, -0.02, fat=0.28, **FULL),
    ][i]


def clip_belly(i):
    b, c = math.sin(TAU * i / 4), math.cos(TAU * i / 4)
    return still(sz=1.08 + 0.030 * b, sl=1.03 - 0.018 * b, sw=1.03 - 0.018 * b, foot=0.7 - 0.2 * b, lean=-0.04, fat=0.28, bulge=0.022 * c, sway=-0.026 * c, **FULL)


def clip_spit(i):
    return [
        still(sz=1.24, sl=1.04, sw=1.04, foot=1.3, lean=-0.04, waist=(0.38, 0.36, 0.17), fat=0.12, eyes=1, eyes_at=(0.48, 0.76), gloss_h=0.60),
        still(sz=1.20, sl=1.10, sw=1.14, foot=1.2, lean=0.16, curl=0.06, maw=(1.10, 0.27, 0.36, 0.80, 0.18, 0.80), core=1.20, gloss_h=0.75, eyes_at=(0.48, 0.79), strings=BURST),
        spread(0.84, 1.08, 1.4, -0.10, bulge=0.07, sway=-0.06),
    ][i]


def clip_bounce(i):
    return [
        spread(0.72, 1.14, 1.6, 0.0),
        spread(0.50, 1.24, 1.9, 0.0, lob=1.2, gloss_h=0.38),
        still(ball=(1.0, 0.96, 1.64, 0.30, 0.0), lean=-0.10),
        still(ball=(1.0, 1.06, 1.02, 0.0, 0.0), lean=-0.12),
        still(ball=(1.0, 0.98, 1.50, 0.0, 0.25), lean=-0.10, gloss_dir=unit3(-0.72, -0.50, 0.46)),
        spread(0.26, 1.26, 2.1, -0.08, lob=1.6, eyes=1),
        spread(1.08, 0.97, 0.7, 0.02),
    ][i]


def clip_call(i):
    return [
        spread(0.84, 1.07, 1.4, -0.03, keep=0.5),
        spread(1.02, 1.00, 0.9, 0.0, calm=1, rip=(0.070, 2.6, 0.0), gloss_h=0.62),
        spread(1.02, 1.00, 0.9, 0.0, calm=1, rip=(0.070, 2.6, math.pi), gloss_h=0.62),
        spread(1.22, 1.09, 0.8, 0.0, fat=0.28, core=1.10, flare=8),
        spread(0.96, 1.03, 1.2, 0.0, keep=0.7),
    ][i]


MAKE = dict(gulp=(clip_gulp, 5), belly=(clip_belly, 4), spit=(clip_spit, 3), bounce=(clip_bounce, 7), call=(clip_call, 5))


def channels(anim, f):
    """...and where its eyes sit: a pose may carry them elsewhere on the skin (up out of the way of the maw, or of who is in its belly)."""
    D = MAKE[anim][0](f) if anim in MAKE else own(anim, f)
    V_["eye_at"] = D.get("eyes_at", EYE_AT)
    EYE_FIX.update(EYES.setdefault(V_["eye_at"], None) or EYES.__setitem__(V_["eye_at"], _eye_fix()) or EYES[V_["eye_at"]])
    return D


def place(P):
    """What the moves add to a frame of the model: the maw and its strings, the seam, the core gone with the body."""
    D, Rz, back = P["D"], P["Rz"], P["back"]
    n0 = NU * (NV + 1) + 1
    mm = np.concatenate([surf(UU, VV, D)[1].reshape(-1), [1.0]])
    T_ = np.array(FACES)
    kind = np.zeros(len(FACES), dtype=int)
    if D.get("maw"):
        kind[mm[T_].min(1) < 0.96] = 2
        for sv, sf in strings(D):
            off = len(P["W"])
            P["W"] = np.concatenate([P["W"], sv @ Rz.T + back])
            P["tris"] = P["tris"] + [tuple(i + off for i in t) for t in sf]
            kind = np.concatenate([kind, np.full(len(sf), 3)])
    P["kind"], P["mm"] = kind, np.concatenate([mm, np.ones(len(P["W"]) - n0)])
    hc = 0.62 if D.get("ball") else V_.get("core_z", 0.36)
    ring = surf(UU[0], np.full(NU, float(v_of(np.array(hc)))), {**D, "maw": None})[0]
    P["core"] = ring.mean(0) @ Rz.T + back
    if D.get("seam"):                  # a line round its front, low in the middle: only where the camera sees that side of it
        wu, hs, dip = D["seam"]
        us = np.linspace(-wu, wu, 400)
        hh = hs + dip * (1 - (us / wu) ** 2)
        p = surf(us, v_of(hh), D)[0]
        q = surf(us, v_of(hh + 0.02), D)[0] - p
        side = np.stack([np.gradient(p[:, k]) for k in range(3)], -1)
        nr = np.cross(side, q)
        nr = nr @ Rz.T
        s = project(p @ Rz.T + back)
        P["seam"] = sorted({(int(a), int(b)) for (a, b), n in zip(np.floor(s).tolist(), nr) if n @ VIEW > 0.12 * np.linalg.norm(n)})
    return P


def points(P):
    """From the foot point, right and down: the mouth (open or shut, seen or not), the middle of its belly, its top."""
    D, W = P["D"], P["W"][:NU * (NV + 1)]
    hm = D["maw"][2] if D.get("maw") else D["seam"][1] + D["seam"][2] if D.get("seam") else 0.36
    whole = {**D, "maw": None}
    mouth = surf(0.0, v_of(np.array(hm)), whole)[0] @ P["Rz"].T + P["back"]
    belly = surf(UU[0], np.full(NU, float(v_of(np.array(0.5)))), whole)[0].mean(0) @ P["Rz"].T + P["back"]
    at = {k: project(p) for k, p in dict(mouth=mouth, belly=belly).items()}
    scr = project(W)
    at["top"] = scr[int(scr[:, 1].argmin())]
    return {k: [int(round(float(x - AX))), int(round(float(y - BOT_ROW)))] for k, (x, y) in at.items()}


small, where = 999, {}
for dname, deg in ALL_DIRS:
    if dname not in WANT:
        continue
    if "--points" not in A_:
        P = pose("idle", 0, deg)
        for k_, val in dict(kind=np.zeros(len(FACES), int), mm=np.ones(len(P["W"]))).items():
            P[k_] = val
        shade(cast(P), P)              # which eyes this side sees is decided on the still, as ever
    for clip in CLIPS:
        poses = [place(pose(clip, i, deg)) for i in range(MAKE[clip][1])]
        where.setdefault(clip, {})[dname] = [points(P) for P in poses]
        if "--points" in A_:
            continue
        imgs, state = [], None
        made = [(cast(P), P) for P in poses]
        if clip == "belly":            # a loop leans on the frame before it, as the idle does, and goes round once beforehand
            for B_, P in made:
                _, state = shade(B_, P, state)
        for i, (B_, P) in enumerate(made):
            img, state = shade(B_, P, state if clip == "belly" else None)
            imgs.append(img)
            ys, xs = np.nonzero(img >= 0)
            small = min(small, xs.min(), ys.min(), CELL - 1 - xs.max())
            if min(xs.min(), ys.min(), CELL - 1 - xs.max()) < 3 or ys.max() != BOT_ROW:
                print(f"[moves] WARNING {dname} {clip} {i}: cols {xs.min()}..{xs.max()} rows {ys.min()}..{ys.max()}")
        save_rgba(os.path.join(OUT_, f"{UNIT_}_{dname}_{clip}.png"), np.concatenate([to_rgba(im) for im in imgs], 1))
    print(f"[moves] {dname} done ({time.time() - T0:.0f}s)", flush=True)
FILE = os.path.join(OUT_, "slime_points.json")
every = json.load(open(FILE, encoding="utf8")) if os.path.exists(FILE) else {}
for clip, by in where.items():
    every.setdefault(UNIT_, {}).setdefault(clip, {}).update(by)
with open(FILE, "w", encoding="utf8", newline="\n") as out:
    json.dump(every, out, separators=(",", ":"))
print(f"[moves] {UNIT_}: cell {CELL}, smallest margin {small if small < 999 else 'not drawn'}")
