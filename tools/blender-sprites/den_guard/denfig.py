"""The common bones and the render loop of the Den's three small figures (../den_silencer, ../den_cutpurse, ../den_guard; the file is
the same in all three folders). A unit file holds its body, palette, poses and stamps; this holds what they share:

  * lengths in sprite pixels: pt(x, y, rows), where `rows` is a height as the picture shows it;
  * skeleton(): hips, chest, head, two-bone arms and legs from a dict of pose channels;
  * place_limbs(): puts the parts called arm_, fore_, hand_, leg_, shin_, foot_ + l / r on those bones;
  * Den: seats every direction on the ground row, renders the clips with the held state, the entrance strips, the reports and sheets.

Pose channels: b (hips moved), pel / tor / h (yaw, pitch, roll of hips, chest, head), rh / lh = (space, point) with space "t" chest, "s" the
shoulder, "w" the figure's own ground, "p" hips; er / el elbow poles; feet = (left, right), each (x, y, rows, toes out, heel up[, "p"]);
knee; hd = head moved in whole pixels; rigid = the head keeps its picture; turn = the whole figure turned (falling).
"""

import math
import os
import subprocess
import sys
import time

import numpy as np

from raycore import *          # noqa: F401,F403

U = 1.0 / 44.0                 # one sprite pixel in model units (the camera is fitted to it below)
C30 = math.cos(ELEV)
T0 = time.time()


def pt(x, y, r):
    return np.array([x * U, y * U, r * U / C30])


def ptube(secs, **kw):
    """tube() with sections in pixels: (rows, rx, ry[, cx, cy[, n]])."""
    return tube([(s[0] * U / C30,) + tuple(v * U for v in s[1:5]) + tuple(s[5:]) for s in secs], **kw)


def utube(secs, **kw):
    """tube() with all in plain pixels of length."""
    return tube([tuple(v * U for v in s[:5]) + tuple(s[5:]) for s in secs], **kw)


def ball(w, d, h, c=(0, 0, 0), n1=1.0, n2=1.0, nu=14, nv=8):
    """A rounded lump, plain pixels of length, its middle at c."""
    return superellipsoid(w * U, d * U, h * U, n1, n2, U=nu, V=nv, c=tuple(np.array(c, dtype=float) * U))


def pball(w, d, h, c, **kw):
    """The same, the middle given as (x, y, rows)."""
    return ball(w, d, h, c=(c[0], c[1], c[2] / C30), **kw)


def ease_np(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ik2(S, Tg, l1, l2, pole):
    d = Tg - S
    L = float(np.linalg.norm(d))
    Lc = min(max(L, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    u = d / max(L, 1e-9)
    a = (l1 * l1 - l2 * l2 + Lc * Lc) / (2 * Lc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.array(pole, dtype=float)
    p = unitv(p - u * float(p @ u))
    return S + u * a + p * h, S + u * Lc


def push_out(P, A, B, r, to=None):
    """Cloth is kept off a limb: what is nearer to the bone A-B than r is moved out to r."""
    ab = B - A
    t = np.clip(((P - A) @ ab) / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    q = A + ab * t[:, None]
    d = P - q
    n = np.linalg.norm(d, axis=1)
    m = n < r
    P[m] = q[m] + d[m] / np.maximum(n[m], 1e-6)[:, None] * r
    return P


def foot_run(p, x, toe, y0, stride, lift, duty=0.36, kick=40.0):
    """One foot through a stride, p = 0 where it lands: planted and carried back, then flung up behind and swung through."""
    p %= 1.0
    if p <= duty:
        t = p / duty
        return (x, y0 - stride / 2 + stride * t, 0.0, toe, 0.85 * kick * max(t - 0.55, 0.0) / 0.45)
    t = (p - duty) / (1 - duty)
    return (x * (1 - 0.35 * math.sin(math.pi * t)), y0 + stride / 2 - stride * ease(t) + 3.0 * math.sin(math.pi * t) * (1 - t),
            lift * math.sin(math.pi * min(t * 1.12, 1.0)) ** 0.9 * (1.15 - 0.55 * t), toe, kick * (0.85 + math.sin(math.pi * min(t * 1.6, 1.0)) - 1.3 * t))


def mixp(A, B, t):
    """Between two poses (dicts of channels, tuples, numbers)."""
    if isinstance(A, dict) and isinstance(B, dict):
        return {k: mixp(A[k], B[k], t) if k in B else A[k] for k in A}
    if isinstance(A, tuple) and isinstance(B, tuple) and len(A) == len(B):
        if A and isinstance(A[0], str):
            return (A[0], mixp(A[1], B[1], t)) if A[0] == B[0] else (A if t < 0.5 else B)
        return tuple(mixp(a, b, t) for a, b in zip(A, B))
    if isinstance(A, (bool, str)) or isinstance(B, (bool, str)) or A is None or B is None or isinstance(A, (dict, tuple)) or isinstance(B, (dict, tuple)):
        return A if t < 0.5 else B
    return A * (1 - t) + B * t


class Bones:
    """The figure's joints at rest: HIP, WST, NECK, SHO (left), HJ (left hip joint), all pt(); the four bone lengths in model units."""

    def __init__(self, HIP, WST, NECK, SHO, HJ, UA, FA, TH, SH, ANK=2.2):
        self.HIP, self.WST, self.NECK, self.SHO, self.HJ, self.UA, self.FA, self.TH, self.SH, self.ANK = HIP, WST, NECK, SHO, HJ, UA, FA, TH, SH, ANK

    def skeleton(self, cam, C, deg, vy=0.0):
        ROOT = R4(rot("z", deg + C.get("turn", 0.0)))
        BP = T(pt(*C["b"])) @ T(self.HIP) @ R4(ypr(*C["pel"])) @ T(-self.HIP)
        BT = BP @ T(self.WST) @ R4(ypr(*C["tor"])) @ T(-self.WST)
        hy, hp, hr = C["h"]
        if C.get("rigid", True):   # the head keeps its own picture and moves in whole pixels
            d = xform(ROOT, xform(BT, self.NECK)) - xform(ROOT, self.NECK)
            hd = C.get("hd", (0, 0))
            dx, dy = round(d[0] * cam.s) + hd[0], round(float(d @ UPV) * cam.s) + hd[1]
            HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(self.NECK) @ R4(ypr(hy + vy, hp, hr)) @ T(-self.NECK)
        else:
            HW = ROOT @ BT @ T(self.NECK) @ R4(ypr(hy + vy, hp, hr)) @ T(-self.NECK)
        tum = C.get("tum", False)  # tumbling: elbows and knees point the way the body has them, not the way the ground has them
        limbs, legs = {}, {}
        for s_, sg, key, pk in (("r", -1.0, "rh", "er"), ("l", 1.0, "lh", "el")):
            S_ = xform(BT, self.SHO * (sg, 1, 1))
            kind, v = C[key]
            tgt = xform(BT, pt(*v)) if kind == "t" else S_ + pt(*v) if kind == "s" else xform(BP, pt(*v)) if kind == "p" else pt(*v)
            pole = BT[:3, :3] @ np.array(C[pk], dtype=float) if tum else C[pk]
            E_, H_ = ik2(S_, tgt, self.UA, self.FA, pole)
            limbs[s_] = (S_, E_, H_)
        for k, (s_, sg) in enumerate((("l", 1.0), ("r", -1.0))):
            ft = C["feet"][k]
            x, y, z, toe, heel = ft[:5]
            piv = np.array([0, -4.0 * U, 0]) if heel > 0 else np.array([0, 1.4 * U, 0])
            FM = T(pt(x, y, z)) @ R4(rot("z", toe)) @ T(piv) @ R4(rot("x", heel)) @ T(-piv) @ T((0, 0, self.ANK * U))
            inp = len(ft) > 5 and ft[5] == "p"
            if inp:
                FM = BP @ FM
            S_ = xform(BP, self.HJ * (sg, 1, 1))
            kn = C["knee"][k]
            pole = np.array(kn, dtype=float) * (sg, 1, 1) if isinstance(kn, tuple) else np.array((sg * kn * 2.2, -1.0, 0.15))
            K_, A2 = ik2(S_, FM[:3, 3], self.TH, self.SH, BP[:3, :3] @ pole if inp or tum else pole)
            FM[:3, 3] = A2
            legs[s_] = (S_, K_, A2, FM)
        return dict(ROOT=ROOT, BP=BP, BT=BT, HW=HW, limbs=limbs, legs=legs)

    def limb(self, n, V, SK, hand_ref=((0, -1, 0), (0, -1, 0))):
        """A limb part's vertices in the figure's own space (not yet turned to the camera)."""
        s_ = n[-1]
        if n[:4] in ("leg_", "shin", "foot"):
            S_, K_, A_, FM = SK["legs"][s_]
            if n[:4] == "leg_":
                return xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), K_ - S_, (0, -1, 0.3))), V)
            if n[:4] == "shin":
                return xform(T(K_) @ R4(aim((0, 0, -1), (0, -1, 0), A_ - K_, (0, -1, 0.3))), V)
            return xform(FM, V)
        S_, E_, H_ = SK["limbs"][s_]
        if n[:4] == "arm_":
            return xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), E_ - S_, (0, -1, 0.3))), V)
        if n[:4] == "fore":
            return xform(T(E_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, (0, 0, -1))), V)
        return xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, hand_ref[0 if s_ == "l" else 1])), V)


def ground(W, cam, squash=True):
    """What would show below the ground row goes up: squash = each point for itself; else -> how far the whole must go back up the picture."""
    over = (cam.cell - 8 - 0.05 - cam.ay) / cam.s + W @ UPV
    if squash:
        W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)
        return 0.0
    return max(-float(over.min()), 0.0) / math.sin(ELEV)


class Den:
    def __init__(self, unit, here, rig, cam, pose, paint, decals, seat_hook=None, anims=("idle", "walk", "attack", "death"), enters=(), bodies=True, cell=80):
        """enters: dicts(name, dir, n, cell, anim, loops [(first, last)], fresh frames (the held state is dropped), still = the last frame is the still).
        cell: the picture's side, the feet 8 px above its foot; the figure keeps its size, only the room round it grows."""
        self.unit, self.rig, self.cam, self.pose, self.paint, self.decals, self.hook = unit, rig, cam, pose, paint, decals, seat_hook
        self.out = os.path.abspath(arg("--out", os.path.join(here, "out")))
        self.here, self.anims, self.enters, self.bodies = here, list(anims), list(enters), bodies
        self.cell, self.foot = cell, cell - 8
        cam.cell, cam.ax, cam.ay = cell, cell / 2.0, cam.ay + cell - 80
        self.cells, self.refs, self.idle0, self.entered = {}, {}, {}, {}

    # ---- size: in the s still the top lands on row `top` and the soles on the ground row (the outline takes a row each way); `top` is counted in a cell of 80
    def fit(self, top_row, tops, bots):
        cam, rig = self.cam, self.rig
        top_row += self.cell - 80
        for _ in range(4):
            h = self.pose("idle", 0, 0)["W"] @ UPV
            sl = lambda n: rig.parts[rig.pn[n]]["sl"]
            top, bot = float(max(h[sl(n)].max() for n in tops)), float(min(h[sl(n)].min() for n in bots))
            s = (self.foot - 0.1 - (top_row + 1 - 0.25)) / (top - bot)
            cam.s, cam.pxz, cam.ay = s, 1.0 / (s * C30), top_row + 1 - 0.25 + s * top
        self.ay0 = cam.ay
        print(f"[{self.unit}] model: {len(rig.parts)} parts, {rig.nv} verts, {len(rig.tris)} tris; scale {cam.s:.2f} px/unit (drawn for {1 / U:.0f}), origin row {cam.ay:.2f}")

    def cast(self, P):
        return self.rig.cast(P["W"], self.cam, self.decals)

    def seat(self, deg):
        """Every direction stands on the same ground row."""
        cam = self.cam
        cam.cell, cam.ax, cam.ay = self.cell, self.cell / 2.0, self.ay0
        cam.ay = self.foot - 0.1 + cam.s * float((self.pose("idle", 0, deg)["W"] @ UPV).min())
        for _ in range(4):
            P = self.pose("idle", 0, deg)
            if self.hook:
                self.hook(P, None)
            img, S, _r = self.paint(self.cast(P), P)
            if np.nonzero(img >= 0)[0].max() >= self.foot:
                break
            cam.ay += 0.3
        if self.hook:
            self.hook(P, S)

    def strip(self, anim, frames, deg, loops=(), fresh=(), state=None, given=None):
        """Render frames of a clip in order, holding the state; a loop's first frame is seeded by its last."""
        out, given = {}, given or {}
        bufs = {f: (lambda P: (self.cast(P), P))(self.pose(anim, f, deg)) for f in frames if f not in given}
        order = []
        for a, b in loops:
            order += list(range(a, b + 1))
        for f in order + list(frames):
            if f in given:
                out[f] = given[f]
                state = given[f][2]
                continue
            if f in fresh:
                state = None
            img, state, ref = self.paint(bufs[f][0], bufs[f][1], state)
            out[f] = (img, ref, state)
        return out

    def run(self):
        quick, only = "--quick" in ARGV, "--enter-only" in ARGV
        dirs = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
        anims = [a for a in self.anims if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
        partial = quick or bool(arg("--dirs")) or bool(arg("--anims"))
        unit, cam, cells, refs = self.unit, self.cam, self.cells, self.refs
        self.pal = pal = self.rig.pal
        if self.bodies:
            for d, deg in dirs:
                if only and d not in {e["dir"] for e in self.enters}:
                    continue
                self.seat(deg)
                for a in (["idle"] if quick or only else anims):
                    given = {0: self.idle0[d]} if a[:6] == "attack" or a == "death" else {}
                    if a[:6] == "attack":
                        given[7] = self.idle0[d]
                    fr = self.strip(a, [0] if quick else list(range(8 if a != "death" else 7)), deg, loops=[(0, 7)] if a in ("idle", "walk") and not quick else [], given=given)
                    if a == "death":
                        fr[7] = fr[6]
                    if a == "idle":
                        self.idle0[d] = fr[0]
                    for f, v in fr.items():
                        cells[(d, a, f)], refs[(d, a, f)] = v[0], v[1]
                print(f"[{unit}] {d} done ({time.time() - T0:.0f}s)", flush=True)
        if self.enters and (only or not partial):
            for e in self.enters:
                deg = dict(ALL_DIRS)[e["dir"]]
                if arg("--dirs") and e["dir"] not in arg("--dirs").split(","):
                    continue
                self.seat(deg)
                n, c = e["n"], e.get("cell", 80)
                cam.ay += c - self.cell
                cam.cell, cam.ax = c, c / 2.0
                still = e.get("still", False)
                fr = self.strip(e["anim"], list(range(n - 1 if still else n)), deg, loops=e.get("loops", ()), fresh=e.get("fresh", ()))
                ims = [fr[f][0] for f in sorted(fr)]
                if still:
                    big_ = np.full((c, c), -1, dtype=np.int64)
                    im = self.idle0[e["dir"]][0]
                    o, m = (self.cell - c) // 2, min(c, self.cell)      # the strip may be narrower than the still, or wider
                    if o > 0 and (im >= 0).sum() != (im[self.cell - c:, o:o + c] >= 0).sum():
                        print(f"[{unit}] WARNING {e['name']}: the still is cut by the strip")
                    big_[c - m:, max(-o, 0):max(-o, 0) + m] = im[self.cell - m:, max(o, 0):max(o, 0) + m]
                    ims.append(big_)
                self.entered[e["name"]] = ims
                save_rgba(os.path.join(self.out, "enter", e["name"] + ".png"), np.concatenate([to_rgba(i, pal) for i in ims], 1))
                print(f"[{unit}] {e['name']}: {n} frames, cell {c} ({time.time() - T0:.0f}s)", flush=True)
            self.contact()
        self.report(anims if not (quick or only) else [], dirs)
        if only:
            sys.stdout.flush()
            os._exit(0)
        if self.bodies:
            for d, _ in dirs:
                save_rgba(os.path.join(self.out, f"{unit}_{d}.png"), to_rgba(cells[(d, "idle", 0)], pal))
                for a in ([] if quick else anims):
                    save_rgba(os.path.join(self.out, f"{unit}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], pal) for f in range(8)], 1))
                    if a == "death":
                        save_rgba(os.path.join(self.out, f"{unit}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], pal))
            review(self.out, unit, cells, pal, [] if quick else anims)
            if not partial and "--no-gif" not in ARGV:
                res = subprocess.run(["node", os.path.join(self.here, "..", "sheets", "gif-all.cjs"), os.path.join(self.out, "all.gif"), f"--unit={unit}", f"--cell={self.cell}", f"--scale={3 if self.cell <= 80 else 2}",
                                      "--bg=" + FLOORS[0], "--anims=" + ",".join(self.anims), "--dirs=" + ",".join(COMPASS), self.out], capture_output=True, text=True, timeout=240)
                print(f"[{unit}]", (res.stdout or res.stderr).strip()[-300:])
        print(f"[{unit}] done in {time.time() - T0:.0f}s -> {self.out}")

    def contact(self):
        rows, wide = [], 0
        for k, (name, ims) in enumerate(self.entered.items()):
            per = 8 if ims[0].shape[0] <= 80 else 7
            t = [big(flat(to_rgba(i, self.pal), FLOORS[0] if (j % per + j // per) % 2 else FLOORS[3]), 3) for j, i in enumerate(ims)]
            for a in range(0, len(t), per):
                rows.append(np.concatenate(t[a:a + per], 1))
                wide = max(wide, rows[-1].shape[1])
        pad = lambda r: np.concatenate([r, np.full((r.shape[0], wide - r.shape[1], 4), 30, np.uint8) | np.array([0, 0, 0, 255], np.uint8)], 1)
        save_rgba(os.path.join(self.out, "enter_contact_3x.png"), np.concatenate([pad(r) for r in rows], 0))

    def report(self, anims, dirs):
        pal, unit = self.pal, self.unit
        every = list(self.cells.items()) + [((n, "enter", i), im) for n, v in self.entered.items() for i, im in enumerate(v)]
        used = sorted({pal[i] for _, v in every for i in np.unique(v[v >= 0])})
        print(f"[{unit}] colours used: {len(used)} (limit 32): {' '.join(used)}")
        for (d, a, f), im in every:
            ys, xs = np.nonzero(im >= 0)
            c = im.shape[0]
            if a == "idle" and f == 0:
                print(f"[{unit}] {d:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
            if min(xs.min(), ys.min(), c - 1 - xs.max()) < 3 or ys.max() > c - 8:
                print(f"[{unit}] WARNING {d} {a} {f}: L {xs.min()} T {ys.min()} R {c - 1 - xs.max()}, bottom row {ys.max()} of {c - 8}")
        for a in anims:
            fl = {d: flicker(self.cells, self.refs, d, a) for d, _ in dirs}
            print(f"[flicker] {a:7s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))
