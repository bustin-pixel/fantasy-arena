"""What the two Rogue's Den creatures share (../den_thrower, ../den_bruiser; the file is the same in both folders): a human body's
joints (pelvis, torso, head in whole pixels, arms and legs by two-bone reach), the render loop, the reports and the output.

It is the second half of ../cathedral_zealot/heretic_zealot.py, lifted out so that a unit file holds only its body, poses and stamps.
Everything is written in sprite pixels: pt(x, y, rows), where `rows` is a height as the picture shows it.
"""

import math
import os
import subprocess
import sys
import time

import numpy as np

from raycore import *  # noqa: F401,F403
from raycore import _pw  # noqa: F401
import raycore as rc

T0 = time.time()
U = 1.0 / 44.0                 # one sprite pixel in model units (the camera is fitted to it)
C30 = math.cos(ELEV)
BOT_ROW = 72
QUICK, ENTER_ONLY = "--quick" in ARGV, "--enter-only" in ARGV


def pt(x, y, r):
    return np.array([x * U, y * U, r * U / C30])


def ptube(secs, **kw):
    """tube() with sections in pixels: (rows, rx, ry[, cx, cy[, n]])."""
    return tube([(s[0] * U / C30,) + tuple(v * U for v in s[1:5]) + tuple(s[5:]) for s in secs], **kw)


def utube(secs, **kw):
    """tube() with all in plain pixels of length."""
    return tube([tuple(v * U for v in s[:5]) + tuple(s[5:]) for s in secs], **kw)


def ublob(sx, sy, sz, c=(0, 0, 0), n1=0.8, n2=0.8, seg=12, V=8):
    return superellipsoid(sx * U, sy * U, sz * U, n1, n2, U=seg, V=V, c=tuple(v * U for v in c))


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


def mix(A, B, t):
    """Between two poses, channel by channel."""
    if isinstance(A, dict):
        return {k: mix(A[k], B[k], t) if k in B else A[k] for k in A}
    if isinstance(A, tuple):
        if A and isinstance(A[0], str):
            return (A[0], mix(A[1], B[1], t)) if A[0] == B[0] else (A if t < 0.5 else B)
        return tuple(mix(a, b, t) for a, b in zip(A, B))
    if isinstance(A, (bool, str)) or A is None or B is None:
        return A if t < 0.5 else B
    return A * (1 - t) + B * t


class Human:
    """Joints in pixels (rest pose) and how the named parts hang on them."""

    def __init__(self, hip, waist, neck, sho, hj, ua, fa, th, sh, ank=2.2, toe=4.0):
        self.hip, self.waist, self.neck = pt(*hip), pt(*waist), pt(*neck)
        self.sho, self.hj = pt(*sho), pt(*hj)
        self.ua, self.fa, self.th, self.sh, self.ank, self.toe = ua * U, fa * U, th * U, sh * U, ank * U, toe * U

    def solve(self, C, deg, cam, vyaw=0.0):
        ROOT = R4(rot("z", deg + C["turn"]))
        if C.get("tilt"):              # the whole man goes over like a tree, about his heels: (degrees back, sideways)
            piv = pt(*C.get("tpiv", (0.0, 3.0, 0.0)))
            ROOT = ROOT @ T(piv) @ R4(rot("y", C["tilt"][1]) @ rot("x", -C["tilt"][0])) @ T(-piv)
        BP = T(pt(*C["b"])) @ T(self.hip) @ R4(ypr(*C["pel"])) @ T(-self.hip)
        BT = BP @ T(self.waist) @ R4(ypr(*C["tor"])) @ T(-self.waist)
        hy, hp, hr = C["h"]
        N = self.neck
        if C["rigid"]:                 # the head moves in whole pixels
            d = xform(ROOT, xform(BT, N)) - xform(ROOT, N)
            dx, dy = math.floor(d[0] * cam.s + 0.5) + C["hd"][0], math.floor(float(d @ UPV) * cam.s + 0.5) + C["hd"][1]
            HW = T((dx / cam.s, 0.0, 0.0)) @ T(UPV * dy / cam.s) @ T(VIEW * float(d @ VIEW)) @ ROOT @ T(N) @ R4(ypr(hy + vyaw, hp, hr)) @ T(-N)
        else:
            HW = ROOT @ T(xform(BT, N)) @ R4(ypr(hy + vyaw, hp, hr)) @ T(-N)
            if C.get("hang"):          # lying down the head goes with the chest
                HW = ROOT @ BT @ T(N) @ R4(ypr(hy + vyaw, hp, hr)) @ T(-N)
        limbs = {}
        for s_, sg, key, pk in (("r", -1.0, "rh", "er"), ("l", 1.0, "lh", "el")):
            S_ = xform(BT, self.sho * (sg, 1, 1) + pt(*C.get("shrug_" + s_, (0, 0, 0))))
            kind, v = C[key]
            tgt = xform(BT, pt(*v)) if kind == "t" else S_ + pt(*v) if kind == "s" else pt(*v)
            E_, H_ = ik2(S_, tgt, self.ua, self.fa, C[pk])
            limbs[s_] = (S_, E_, H_)
        legs = {}
        for k, (s_, sg) in enumerate((("l", 1.0), ("r", -1.0))):
            x, y, z, toe, heel = C["feet"][k][:5]
            piv = np.array([0, -self.toe, 0]) if heel > 0 else np.array([0, 1.6 * U, 0])
            FM = T(pt(x, y, z)) @ R4(rot("z", toe)) @ T(piv) @ R4(rot("x", heel)) @ T(-piv) @ T((0, 0, self.ank))
            S_ = xform(BP, self.hj * (sg, 1, 1))
            kn = C["knee"][k]
            K_, A2 = ik2(S_, FM[:3, 3], self.th, self.sh, kn if isinstance(kn, tuple) else (sg * kn, -1.0, 0.15))
            FM[:3, 3] = A2
            legs[s_] = (S_, K_, A2, FM)
        return dict(ROOT=ROOT, BP=BP, BT=BT, HW=HW, limbs=limbs, legs=legs, C=C, deg=deg)

    def limb_part(self, n, V, J):
        """arm_r, fore_l, hand_r, handopen_l, leg_l, shin_r, foot_l -> vertices in body space (before ROOT)."""
        k, s_ = n.rsplit("_", 1)
        if k == "leg":
            S_, K_, A_, FM = J["legs"][s_]
            return xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), K_ - S_, FM[:3, :3] @ np.array([0, -1.0, 0.3]))), V)
        if k == "shin":
            S_, K_, A_, FM = J["legs"][s_]
            return xform(T(K_) @ R4(aim((0, 0, -1), (0, -1, 0), A_ - K_, FM[:3, :3] @ np.array([0, -1.0, 0.3]))), V)
        if k == "foot":
            return xform(J["legs"][s_][3], V)
        S_, E_, H_ = J["limbs"][s_]
        C = J["C"]
        if k == "arm":
            return xform(T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), E_ - S_, (0, -1, 0.3))), V)
        hs = C.get("hand_" + s_) or {}
        ref = hs.get("ref", (0, 0, -1) if abs(unitv(H_ - E_)[2]) < 0.8 else (0, -1, 0))
        if k == "fore":
            return xform(T(E_) @ R4(aim((0, 0, 1), (0, -1, 0), H_ - E_, ref)), V)
        return xform(T(H_) @ R4(aim((0, 0, 1), (0, -1, 0), hs.get("dir", H_ - E_), ref)), V)


class Studio:
    """unit: an object with name, rig, cam, top_row, pose(anim, f, deg) -> dict(W, C, deg, far, ...), decals, thin, stamps(img, S, B, P),
    over(img, S, B, P), VIEW plans kept by itself (seat_plan(P, S))."""

    def __init__(self, unit, here, extra_anims=()):
        self.u = unit
        self.out = os.path.abspath(arg("--out", os.path.join(here, "out")))
        self.here = here
        self.all = ["idle", "walk", "attack", "death"] + list(extra_anims)
        self.dirs = [d for d in ALL_DIRS if not arg("--dirs") or d[0] in arg("--dirs").split(",")]
        self.anims = [a for a in self.all if a == "idle" or not arg("--anims") or a in arg("--anims").split(",")]
        self.partial = QUICK or bool(arg("--dirs")) or bool(arg("--anims"))
        self.cells, self.refs, self.idle0, self.enter = {}, {}, {}, {}

    # -- the camera is fitted once: in the s still the figure's top lands on top_row, its lowest sole on BOT_ROW (outline rows)
    def fit(self, tops, soles):
        u = self.u
        for _ in range(4):
            W = u.pose("idle", 0, 0)["W"]
            h = W @ UPV
            top = float(max(h[u.rig.parts[u.rig.pn[n]]["sl"]].max() for n in tops))
            bot = float(min(h[u.rig.parts[u.rig.pn[n]]["sl"]].min() for n in soles))
            s = (BOT_ROW - 0.1 - (u.top_row + 1 - 0.25)) / (top - bot)
            u.cam = Cam(s, u.top_row + 1 - 0.25 + s * top)
        self.ay0 = u.cam.ay
        print(f"[{u.name}] model: {len(u.rig.parts)} parts, {u.rig.nv} verts, {len(u.rig.tris)} tris; scale {u.cam.s:.2f} px/unit (drawn for {1 / U:.0f}), origin row {u.cam.ay:.2f}")

    def paint(self, B, P, prev=None):
        u, rig = self.u, self.u.rig
        S = rig.shade(B, prev, rigid=u.rigid if P["C"]["rigid"] else (), darker=P["far"], thin=u.thin)
        img, solid = S["img"], S["solid"].copy()
        u.stamps(img, S, B, P)
        img[~solid & grow(solid)] = rig.outline
        extra = u.over(img, S, B, P)
        img[:1], img[-1:] = -1, -1
        reg = S["reg"]
        ref = [B["nrm"] * B["cov"][..., None], B["cov"][..., None], (reg.astype(float) / rig.nreg)[..., None], (extra if extra is not None else np.zeros(img.shape))[..., None]]
        return img, S, np.concatenate(ref, -1)

    def seat(self, deg):
        """Every direction stands on the same ground row; the small marks are planned from the still."""
        u = self.u
        u.cam.ay = self.ay0
        u.cam.ay = BOT_ROW - 0.1 + u.cam.s * float((u.pose("idle", 0, deg)["W"] @ UPV).min())
        for _ in range(4):
            P = u.pose("idle", 0, deg)
            u.plan(P, None)
            img, S, _r = self.paint(u.rig.cast(P["W"], u.cam, u.decals), P)
            if np.nonzero(img >= 0)[0].max() >= BOT_ROW:
                break
            u.cam.ay += 0.3
        u.plan(P, S)

    def clip(self, dname, deg, anim):
        u, cells, refs = self.u, self.cells, self.refs
        loop = anim in ("idle", "walk", "walk_attack") and not QUICK
        fs = [0] if QUICK else list(range(FRAMES))
        bufs = {}
        for f in fs:
            P = u.pose(anim, f, deg)
            bufs[f] = (u.rig.cast(P["W"], u.cam, u.decals), P)
        state, start = None, 0
        if anim in ("attack", "death") and dname in self.idle0:
            cells[(dname, anim, 0)], refs[(dname, anim, 0)], state = self.idle0[dname]
            start = 1
        for _pass in range(2 if loop else 1):      # a loop's first frame is seeded by its last
            for f in fs[start:]:
                img, state, ref = self.paint(bufs[f][0], bufs[f][1], state)
                cells[(dname, anim, f)], refs[(dname, anim, f)] = img, ref
                if anim == "idle" and f == 0 and _pass == 1:
                    self.idle0[dname] = (img, ref, state)
        if anim == "attack" and dname in self.idle0:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = self.idle0[dname][0].copy(), self.idle0[dname][1]
        if anim == "death" and not QUICK:
            cells[(dname, anim, 7)], refs[(dname, anim, 7)] = cells[(dname, anim, 6)].copy(), refs[(dname, anim, 6)]

    def strip(self, name, n, cell=80, info=None):
        """An entrance strip, seen from the front, in its own cell; the last frame is the still itself."""
        u = self.u
        keep, frames, state = u.cam, [], None
        d = cell - 80
        u.cam = Cam(keep.s, keep.ay + d, cell)
        for f in range(n - 1):
            P = u.pose(name, f, 0)
            if info is not None:
                info(f, P, u.cam)
            img, state, _r = self.paint(u.rig.cast(P["W"], u.cam, u.decals), P, state if f else None)
            frames.append(img)
        u.cam = keep
        last = np.full((cell, cell), -1, dtype=np.int64)
        last[d:, d // 2:d // 2 + 80] = self.cells[("s", "idle", 0)]
        frames.append(last)
        self.enter[name] = frames

    def run(self, strips=()):
        u = self.u
        for dname, deg in self.dirs:
            if ENTER_ONLY and dname != "s":
                continue
            self.seat(deg)
            for anim in (["idle"] if QUICK or ENTER_ONLY else self.anims):
                self.clip(dname, deg, anim)
            if dname == "s" and (ENTER_ONLY or not self.partial):
                for st in strips:
                    self.strip(*st)
            print(f"[{u.name}] {dname} done ({time.time() - T0:.0f}s)", flush=True)
        self.report()
        self.write()

    def report(self):
        u, cells, PAL = self.u, self.cells, self.u.rig.pal
        every = list(cells.items()) + [(("s", k, i), im) for k, v in self.enter.items() for i, im in enumerate(v)]
        used = sorted({PAL[i] for _, v in every for i in np.unique(v[v >= 0])})
        print(f"[{u.name}] colours used: {len(used)} (limit 32): {' '.join(used)}")
        for (d_, a_, f_), im in every:
            ys, xs = np.nonzero(im >= 0)
            n_ = im.shape[0]
            if a_ == "idle" and f_ == 0:
                print(f"[{u.name}] {d_:>2} still: rows {ys.min()}..{ys.max()} ({ys.max() - ys.min() + 1} px) cols {xs.min()}..{xs.max()} ({xs.max() - xs.min() + 1} px)")
            if min(xs.min(), ys.min(), n_ - 1 - xs.max()) < 3 or ys.max() > n_ - 8:
                print(f"[{u.name}] WARNING {d_} {a_} {f_}: L {xs.min()} T {ys.min()} R {n_ - 1 - xs.max()}, bottom row {ys.max()} of {n_ - 8}")
        if not QUICK and not ENTER_ONLY:
            for a in self.anims:
                fl = {d: flicker(cells, self.refs, d, a) for d, _ in self.dirs}
                print(f"[flicker] {a:11s} changed/step | changed over a still picture: " + "  ".join(f"{d} {v[0]:.0f}|{v[1]:.1f}" for d, v in fl.items()))

    def write(self):
        u, cells, PAL, OUT = self.u, self.cells, self.u.rig.pal, self.out
        for k, ims in self.enter.items():
            save_rgba(os.path.join(OUT, "enter", f"{u.name}_s_{k}.png"), np.concatenate([to_rgba(i, PAL) for i in ims], 1))
            k_ = [big(flat(to_rgba(i, PAL), FLOORS[0] if (j % 8 + j // 8) % 2 else "38382a"), 3) for j, i in enumerate(ims)]
            while len(k_) % 8:
                k_.append(np.dstack([np.full(k_[0].shape[:2] + (3,), 24, np.uint8), np.full(k_[0].shape[:2], 255, np.uint8)]))
            save_rgba(os.path.join(OUT, "enter_contact_3x.png"), np.concatenate([np.concatenate(k_[i:i + 8], 1) for i in range(0, len(k_), 8)], 0))
        if not ENTER_ONLY:
            for d, _ in self.dirs:
                save_rgba(os.path.join(OUT, f"{u.name}_{d}.png"), to_rgba(cells[(d, "idle", 0)], PAL))
                for a in ([] if QUICK else self.anims):
                    save_rgba(os.path.join(OUT, f"{u.name}_{d}_{a}.png"), np.concatenate([to_rgba(cells[(d, a, f)], PAL) for f in range(FRAMES)], 1))
                    if a == "death":
                        save_rgba(os.path.join(OUT, f"{u.name}_corpse_{d}.png"), to_rgba(cells[(d, a, 7)], PAL))
            review(OUT, u.name, cells, PAL, [] if QUICK else self.anims)
            if not self.partial and "--no-gif" not in ARGV:
                res = subprocess.run(["node", os.path.join(self.here, "..", "sheets", "gif-all.cjs"), os.path.join(OUT, "all.gif"), f"--unit={u.name}", "--cell=80", "--scale=3",
                                      "--bg=" + FLOORS[0], "--anims=" + ",".join(self.all), "--dirs=" + ",".join(COMPASS), OUT], capture_output=True, text=True, timeout=240)
                print(f"[{u.name}]", (res.stdout or res.stderr).strip()[-300:])
        print(f"[{u.name}] done in {time.time() - T0:.0f}s -> {OUT}")
        sys.stdout.flush()
