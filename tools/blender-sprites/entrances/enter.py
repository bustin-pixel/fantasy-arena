"""How a Depths monster comes in: extra clips made from the approved models, which are only read here.
  blender -b --factory-startup -P enter.py -- <zombie_shambler|skeleton|bloater>
The unit's own script is loaded up to where it starts drawing, a clip of new poses is added (facing south), and the frames are
drawn by the script's own ray caster and shading. Everything below the ground (or, for the Bloater, squeezed in the gate) is
handled here. -> out/<unit>_<clip>.png (a strip), out/<unit>_<clip>.json"""
import json, math, os, sys
WHO = sys.argv[sys.argv.index("--") + 1]
ME = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ME, "..", WHO, WHO + ".py")
sys.argv = sys.argv[:sys.argv.index("--") + 1] + (["--unit", WHO] if WHO == "bloater" else [])
src = open(SRC, encoding="utf8").read()
def cut(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a))
    src = src.replace(a, b)
src = src[:src.index("\ncells, refs, bodyrows")]
cut("            if hit[0] is not None:", "            if hit[0] is not None and (SEEN is None or SEEN(hit[0])):")
cut("    W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)\n", "    if not UNDER and not FREE: W[:, 2] -= np.minimum(over, 0.0) / math.cos(ELEV)\n")
if WHO == "bloater":
    cut("CELL = 160 if BOSS else 80", "CELL = 240 if BOSS else 80")
else:
    cut("        Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)\n", "        if not UNDER: Vr[:, 2] = np.maximum(Vr[:, 2], 0.004)\n")
UNDER = FREE = False
SEEN = None
__file__ = os.path.abspath(SRC)
exec(compile(src, SRC, "exec"))
OUT_ = os.path.join(ME, "out")
own = channels
CLIP = None
def channels(anim, f, view_deg):
    return CLIP(f) if anim == "enter" else own(anim, f, view_deg)
def sho_of(C):          # where the shoulders are, for a pose: the hands are put in the world, the scripts want them from there
    Pm = T(C["b"]) @ T((0, 0, LIFT + Z_HIP)) @ R4(ypr(C["p_yaw"], C["p_pitch"], C["p_roll"])) @ T((0, 0, -Z_HIP))
    B = Pm @ T((0, 0, Z_WAIST + px_up(C["t_up"]))) @ R4(ypr(C["yaw"], C["pitch"] + HUNCH, C["roll"])) @ T((0, 0, -Z_WAIST))
    return xform(B, SHO * (-1, 1, 1)), xform(B, SHO), rot("z", C["p_yaw"] + 0.5 * (C["yaw"] - TORSO_YAW))
def strip(name, imgs, extra):
    save_rgba(os.path.join(OUT_, name + ".png"), np.concatenate([to_rgba(i) for i in imgs], 1))
    json.dump(dict(cell=CELL, frames=len(imgs), **extra), open(os.path.join(OUT_, name + ".json"), "w"))
    print("[enter]", name, len(imgs), "frames", json.dumps(extra))

if WHO == "zombie_shambler":
    # sunk (units), forward, chest pitch, yaw, roll, head pitch, jaw; hands in the world (right, left); feet: None = hanging in the hole
    K_ = [
        (0.80, 0.05, -14, 30, -8, 0, 0, (-0.10, -0.05, 0.20), (0.16, 0.0, -0.40), None, None),
        (0.72, 0.05, -14, 24, -6, 0, 0, (-0.14, -0.08, 0.21), (0.15, -0.06, 0.12), None, None),
        (0.60, 0.05, -10, 4, 0, -10, 1, (-0.27, -0.17, 0.045), (0.27, -0.15, 0.045), None, None),
        (0.47, 0.04, -4, 0, -5, -16, 2, (-0.28, -0.18, 0.045), (0.28, -0.16, 0.045), None, None),
        (0.34, 0.03, 6, 0, 6, -14, 1, (-0.28, -0.18, 0.045), (0.28, -0.16, 0.045), None, None),
        (0.25, 0.00, 20, -6, 4, -10, 0, (-0.27, -0.22, 0.045), (0.27, -0.18, 0.045), (-0.13, -0.12, 0.0, -8.0, 0.0), None),
        (0.15, -0.02, 24, -6, 2, -6, 0, (-0.20, -0.26, 0.10), (0.27, -0.20, 0.045), (-0.12, -0.11, 0.0, -8.0, 0.0), (0.12, 0.10, 0.03, 34.0, 40.0)),
        (0.08, -0.01, 16, 2, 3, -2, 1, None, None, (-0.10, -0.08, 0.0, -6.0, 0.0), (0.11, 0.05, 0.0, 34.0, 10.0)),
        (0.045, 0.0, 6, 7, 5, 0, 1, None, None, None, None)]
    FEET_END = FEET0
    def CLIP(i):
        d, fw, pit, yaw, roll, hp, jaw, rh, lh, fr, fl = K_[i]
        C = base_pose()
        hang = lambda ft, k: (ft[0] * 0.8, ft[1] * 0.4 + 0.02 * k, -d + 0.02, ft[3], 24.0)
        C.update(b=(0.0, -fw, -CROUCH - d * (1.0 if i < 5 else 1.0)), pitch=pit, yaw=yaw, roll=roll, h_pitch=hp, jaw=jaw, look=0.6)
        C["feet"] = ((fl or (hang(FEET0[0], 1) if i < 8 else FEET0[0])), (fr or (hang(FEET0[1], -1) if i < 8 else FEET0[1])))
        sr, sl, HD = sho_of(C)
        for k, w, s in (("rh", rh, sr), ("lh", lh, sl)):
            if w is not None:
                C[k] = HD.T @ (np.array(w) - s)
        if i < 7:
            C.update(pole_r=(-1.0, 0.35, 0.35), pole_l=(1.0, 0.35, 0.35)) if i >= 2 else C.update(pole_r=(-1.0, 0.5, 0.0), pole_l=(1.0, 0.5, 0.0))
        return C
if WHO == "skeleton":       # (written with the sword on +x; the script turns it over to its right hand)
    # sunk, forward, pitch, yaw, roll, skull pitch, jaw; sword fist, blade direction; shield centre, normal, top; feet
    K_ = [
        (0.98, 0.0, 0, 0, 0, 0, 0, (0.16, -0.05, -0.16), (0.02, -0.05, 1.0), (-0.2, 0.0, -0.6), (0, -1, 0), (0, 0, 1), None, None),
        (0.84, 0.0, 0, 14, 0, -8, 0, (0.17, -0.06, 0.06), (0.10, -0.10, 1.0), (-0.2, -0.05, -0.34), (0, -1, 0), (0, 0, 1), None, None),
        (0.68, 0.02, -6, 4, 0, -14, 1, (0.27, -0.14, 0.05), (0.85, -0.50, 0.16), (-0.25, -0.12, 0.10), (-0.1, -1, 0.25), (0, 0.25, 1), None, None),
        (0.50, 0.02, 0, 0, 5, -16, 1, (0.28, -0.14, 0.05), (0.85, -0.50, 0.16), (-0.27, -0.14, 0.12), (-0.1, -1, 0.3), (0, 0.3, 1), None, None),
        (0.34, 0.02, 10, 0, -5, -12, 0, (0.28, -0.14, 0.05), (0.85, -0.50, 0.16), (-0.27, -0.15, 0.13), (-0.1, -1, 0.3), (0, 0.3, 1), None, None),
        (0.22, 0.00, 20, 4, -3, -8, 0, (0.29, -0.15, 0.08), (0.80, -0.50, 0.24), (-0.26, -0.18, 0.18), (0, -1, 0.2), (0, 0.2, 1), None, (-0.15, -0.10, 0.0, -20.0, 0.0)),
        (0.12, 0.00, 16, 8, 0, -4, 1, (0.34, -0.14, 0.26), (0.50, -0.36, 0.70), (-0.22, -0.19, 0.30), (0.05, -1, 0), (0, 0.1, 1), (0.13, 0.08, 0.02, 24.0, 34.0), (-0.15, -0.08, 0.0, -20.0, 0.0)),
        (0.05, 0.00, 6, 8, 0, 0, 1, (0.37, -0.11, 0.44), (0.24, -0.26, 0.92), (-0.21, -0.19, 0.41), (0.09, -1, 0), (0.03, 0.06, 1), (0.15, 0.03, 0.0, 22.0, 8.0), (-0.15, -0.04, 0.0, -22.0, 0.0))]
    def CLIP(i):
        d, fw, pit, yaw, roll, hp, jaw, G, A, SG, SN, SU, fl, fr = K_[i]
        C = base_pose()
        hang = lambda ft: (ft[0] * 0.7, ft[1] * 0.4, -d + 0.02, ft[3], 20.0)
        C.update(b=(0.0, -fw, -d), pitch=pit, yaw=yaw, roll=roll, h_pitch=hp, jaw=jaw, G=np.array(G), A=unitv(A), E=carry_edge(A),
                 SG=np.array(SG), SN=unitv(SN), SU=np.array(SU, dtype=float), feet=(fl or hang(FEET0[0]), fr or hang(FEET0[1])))
        return C
if WHO != "bloater":
    AY0 = seat(0)
    UNDER = True
    SEEN = lambda h: h[2] > 0.0
    imgs, st = [], None
    for i in range(len(K_)):
        P = pose("enter", i, 0)
        if WHO == "zombie_shambler" and i == 0:          # first only the hand
            for p in PARTS:
                if p["m"] not in ("ua_r", "fa_r"):
                    P["W"][p["off"]:p["off"] + len(p["V"]), 2] -= 1.0
        B = cast(P["W"])
        imgs.append(shade(B, P, None)[0])
    strip(WHO + "_climb", imgs, dict(ground=AY0, scale=S_PX))
else:
    # The gate stands on the line y = 0 (his front is -y): what is behind it is squeezed to the opening, what has come through
    # swells out again. b = how far his feet have come past the line.
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, 0)["W"][FEETV] @ UPV).min()) - 62
    HW, ZT = 26.0 / S_PX, 60.0 / (S_PX * math.cos(ELEV))
    R3, L3 = (-(HW + 0.13), -0.05, 0.50), (HW + 0.13, -0.05, 0.46)            # the fists on the wall, either side of the arch
    # b; hands (0 inside, 1 on the wall, 2 flung out, 3 his own); roll, yaw, pitch, head pitch, jaw; belly's swelling; bulge past the gate; sink px
    K_ = [
        (-0.66, 0, 0, 0, 0, 0, 15, (1.0, 1.0, 1.0), 0.00, 0),
        (-0.46, 0, 2, 0, 2, 0, 15, (1.0, 1.0, 1.0), 0.04, 0),
        (-0.34, 1, 0, 0, 6, -6, 24, (1.0, 1.06, 1.0), 0.10, -1),
        (-0.24, 1, 0, 0, 10, -10, 34, (1.02, 1.12, 0.98), 0.18, -2),
        (-0.32, 1, 0, 0, 0, 6, 12, (1.0, 1.0, 1.0), 0.08, 0),
        (-0.18, 1, 8, 8, 6, -4, 26, (1.0, 1.06, 1.0), 0.14, 0),
        (-0.12, 1, -8, -8, 6, -4, 26, (1.0, 1.06, 1.0), 0.16, 0),
        (-0.20, 1, 0, 0, -6, 10, 8, (0.98, 0.98, 1.02), 0.06, 1),
        (0.00, 1, 0, 0, 14, -14, 42, (1.03, 1.14, 0.98), 0.20, -2),
        (0.32, 2, 0, 0, 16, -12, 40, (0.98, 1.10, 1.02), 0.06, 2),
        (0.56, 3, 0, 0, 10, -4, 20, (1.10, 1.02, 0.88), 0.00, -4),
        (0.60, 3, 0, 0, -2, 2, 18, (0.96, 1.00, 1.07), 0.00, 1),
        (0.60, 3, 0, 0, 2, 0, 16, (1.03, 1.00, 0.97), 0.00, 0)]
    def CLIP(i):
        b, hn, roll, yaw, pit, hp, jaw, bs, bul, up = K_[i]
        C = base_pose()
        C.update(b=(0.0, 0.0, px_up(min(up, 0)) * 0.6), t_up=max(up, 0), roll=roll, yaw=yaw, pitch=pit, h_pitch=hp, jaw=jaw, bscale=bs, belly=(0.0, 0.0, min(up, 0) * 0.5))
        if hn == 1:
            C["hr_w"], C["hl_w"] = [np.array(h) + (0.0, b - ROOT_Y, 0.0) for h in (R3, L3)]
            C["pole_r"] = C["pole_l"] = (0.9, 0.2, 0.55)
        if hn == 2:
            C["hr_w"], C["hl_w"] = np.array((-0.62, -0.34, 0.62)), np.array((0.62, -0.30, 0.58))
        return C
    sm = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    ARMV = np.zeros(NV_ALL)              # how much of a point is arm: the forearms are not squeezed with the rest once they are out
    for p in PARTS:
        sl = slice(p["off"], p["off"] + len(p["V"]))
        if p["m"] in ("fa_r", "fa_l"):
            ARMV[sl] = 1.0
        elif p["m"] in ("ua_r", "ua_l"):
            ARMV[sl] = sm(-p["V"][:, 2] / UA)
    HEADV = np.concatenate([np.full(len(p["V"]), p["m"] in ("H", "J")) for p in PARTS])
    HEADAT = {}
    ARMS = {2: 0.02, 3: 0.12, 4: -0.04, 5: 0.10, 6: 0.02, 7: -0.06, 8: 0.16}
    def squeeze(W, i, arm=None, head=None):
        arm = ARMV if arm is None else arm
        b, hn, bul = K_[i][0], K_[i][1], K_[i][8]
        W = W.copy()
        W[:, 1] -= b
        s = -W[:, 1]
        g = sm((s + 0.02) / 0.30)
        kx = (HW * 0.97 / 0.56) * (1 - g) + (1.0 + bul * np.exp(-((s - 0.30) / 0.20) ** 2)) * g
        kz = (ZT * 0.96 / 1.30) * (1 - g) + 1.0 * g
        if hn in (1, 2):
            kx, kz = kx * (1 - arm) + arm, kz * (1 - arm) + arm
        if len(W) != NV_ALL:
            W[:, 0] *= kx if head is None else 1.0
            W[:, 2] = W[:, 2] * kz if head is None else W[:, 2] + head
            return W
        # his head is small enough: it is only carried down under the arch, not pinched
        c = 0.5 * (W[HEADV].min(0) + W[HEADV].max(0))
        gc = float(sm((-c[1] + 0.02) / 0.30))
        lift = c[2] * ((ZT * 0.90 / 1.30) * (1 - gc) + gc) - c[2]
        HEADAT[i] = lift
        X = W.copy()
        X[:, 0] *= kx
        X[:, 2] *= kz
        X[HEADV] = W[HEADV] + (0.0, 0.0, lift)
        X[HEADV, 2] = c[2] + lift + (X[HEADV, 2] - c[2] - lift) * (0.86 + 0.14 * gc)
        if hn == 1:                      # braced: each arm comes round the edge of the arch and the fist is planted on the wall
            up = ARMS[i]
            for n_, sg in (("r", -1.0), ("l", 1.0)):
                S_ = np.array([sg * 0.17, max(-b, 0.0) * 0.6 + 0.10, 0.60])
                E_ = np.array([sg * (HW - 0.02), -0.15, 0.54 + 0.5 * up])
                H_ = np.array([sg * (HW + 0.27), -0.10, 0.62 + up])
                for nm, A_, B_, L_ in ((f"ua_{n_}", S_, E_, UA), (f"fa_{n_}", E_, H_, FA + FIST)):
                    Ml = limb_m(A_, B_) @ S4(0.92, 0.92, float(np.linalg.norm(B_ - A_)) / L_)
                    for p in PARTS:
                        if p["m"] == nm:
                            X[p["off"]:p["off"] + len(p["V"])] = xform(Ml, p["V"])
        return X
    def SEEN(h):                         # behind the wall only what shows through the opening is seen
        if h[1] < 0.02:
            return True
        z = h[2] + h[1] * math.tan(ELEV)
        r = HW
        return abs(h[0]) <= HW and z <= ZT - r + math.sqrt(max(r * r - h[0] * h[0], 0.0)) * 1.0
    FREE = True
    imgs, ys_ = [], []
    for i in range(len(K_)):
        P = pose("enter", i, 0)
        W = squeeze(P["W"], i)
        B = cast(W)
        P["eyes"] = [squeeze(np.array(e, dtype=float)[None], i, 0.0, HEADAT[i])[0] for e in P["eyes"]]
        im = shade(B, P, None)[0]
        imgs.append(im)
        y = np.where((B["cov"] > 0), np.clip(B["pos"][..., 1], 0, 1.2), 0.0)
        a = np.zeros((CELL, CELL, 4), dtype=np.uint8); a[..., 0] = (y * 200).astype(np.uint8); a[..., 3] = 255
        ys_.append(a)
        ys, xs = np.nonzero(im >= 0)
        print("[bloater]", i, "b", K_[i][0], "rows", ys.min(), ys.max(), "cols", xs.min(), xs.max(), flush=True)
    save_rgba(os.path.join(OUT_, "bloater_squeeze_y.png"), np.concatenate(ys_, 1))
    strip("bloater_squeeze", imgs, dict(ground=AY, scale=S_PX, hw=HW, out=[k[0] for k in K_]))
