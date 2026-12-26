"""How a dungeon monster comes in: extra clips made from the approved models, which are only read here.
  blender -b --factory-startup -P enter.py -- <zombie_shambler|skeleton|bloater|skeleton_archer|ghoul|abomination>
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
elif WHO == "abomination":
    cut("CELL = 160   ", "CELL = 240   ")
    cut("            Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)\n", "            if not UNDER: Vr[:, 2] = np.maximum(Vr[:, 2], 0.006)\n")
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
if WHO == "skeleton_archer":    # (written, like its script, with the bow on -x; the script turns it over to its left hand)
    # sunk, forward, pitch, yaw, roll, skull pitch, jaw; bow: grip, the stave's direction, the belly's; string hand; feet (+x, -x)
    K_ = [
        (1.00, 0.0, 0, 0, 0, 0, 0, (-0.10, -0.05, -0.13), (0.10, -0.05, 1.0), (-0.7, -0.7, 0), (0.18, 0.0, -0.5), None, None),
        (0.84, 0.0, 0, -14, 0, -8, 0, (-0.17, -0.06, 0.09), (-0.16, -0.10, 1.0), (-0.7, -0.7, 0), (0.18, -0.05, -0.30), None, None),
        (0.67, 0.02, -6, -4, 0, -14, 1, (-0.27, -0.15, 0.05), (-0.95, -0.42, 0.10), (-0.42, 0.95, 0), (0.25, -0.15, 0.045), None, None),
        (0.50, 0.02, 0, 0, -5, -16, 1, (-0.28, -0.15, 0.05), (-0.95, -0.42, 0.10), (-0.42, 0.95, 0), (0.27, -0.16, 0.045), None, None),
        (0.34, 0.02, 10, 0, 5, -12, 0, (-0.28, -0.15, 0.05), (-0.95, -0.42, 0.10), (-0.42, 0.95, 0), (0.27, -0.17, 0.045), None, None),
        (0.22, 0.00, 20, -4, 3, -8, 0, (-0.28, -0.17, 0.09), (-0.80, -0.44, 0.40), (-0.55, 0.5, -0.5), (0.27, -0.19, 0.05), (0.15, -0.10, 0.0, 20.0, 0.0), None),
        (0.12, 0.00, 14, 0, 0, -4, 1, (-0.28, -0.18, 0.28), (-0.40, -0.40, 0.82), (-0.72, -0.55, -0.4), (0.27, -0.13, 0.22), (0.15, -0.08, 0.0, 20.0, 0.0), (-0.13, 0.08, 0.02, -24.0, 34.0)),
        (0.05, 0.00, 6, 6, 0, 0, 1, (-0.265, -0.170, 0.43), (-0.16, -0.32, 0.93), (-0.72, -0.69, 0.0), (0.272, -0.05, 0.37), (0.15, -0.04, 0.0, 22.0, 0.0), (-0.15, 0.03, 0.0, -22.0, 8.0))]
    def CLIP(i):
        d, fw, pit, yaw, roll, hp, jaw, G, U, F, R, fl, fr = K_[i]
        C = base_pose()
        hang = lambda ft: (ft[0] * 0.7, ft[1] * 0.4, -d + 0.02, ft[3], 20.0)
        C.update(b=(0.0, -fw, -d), pitch=pit, yaw=yaw, roll=roll, h_pitch=hp, jaw=jaw, BG=np.array(G), BU=unitv(U), BF=unitv(F), RG=np.array(R),
                 feet=(fl or hang(FEET0[0]), fr or hang(FEET0[1])))
        if i < 6:
            C["pole_r"] = np.array((1.0, 0.4, 0.3))
        return C
if WHO == "ghoul":
    # It does not climb, it bursts out: both claws, then the whole of it in one heave and a leap, and down on all fours.
    # sunk, forward, hips' pitch, chest pitch, yaw, roll, head pitch, jaw; hands in the world (right, left), claws' curl; feet (left, right)
    AIR = lambda x, y, z, p: (x, y, z, 20.0 * (1 if x > 0 else -1), p)
    K_ = [
        (0.86, 0.02, 0, -30, 0, 0, 0, 0, (-0.15, -0.08, 0.21), (0.17, -0.02, 0.17), -24, None, None),
        (0.66, 0.02, 0, -34, 6, 4, -14, 2, (-0.21, -0.17, 0.05), (0.22, -0.13, 0.05), 24, None, None),
        (0.44, 0.03, 4, -26, -6, -4, -18, 3, (-0.23, -0.20, 0.05), (0.24, -0.17, 0.05), 30, None, None),
        (0.26, 0.02, 12, -6, 0, 0, -10, 2, (-0.23, -0.24, 0.05), (0.24, -0.22, 0.05), 30, AIR(0.15, -0.06, 0.0, 0.0), AIR(-0.14, 0.02, -0.02, 20.0)),
        (0.06, 0.03, 26, -16, 0, 0, -16, 3, (-0.24, -0.34, 0.62), (0.24, -0.32, 0.66), -20, AIR(0.13, 0.26, 0.02, 60.0), AIR(-0.12, 0.30, 0.0, 66.0)),
        (0.05, 0.05, 40, -10, 0, 0, -10, 3, (-0.20, -0.46, 0.40), (0.20, -0.44, 0.44), -20, AIR(0.12, 0.24, 0.10, 60.0), AIR(-0.11, 0.28, 0.08, 66.0)),
        (0.27, 0.00, 24, 8, 0, 0, -12, 2, (-0.21, -0.17, 0.075), (0.21, -0.15, 0.075), 16, AIR(0.15, -0.02, 0.0, 0.0), AIR(-0.15, 0.03, 0.0, 0.0)),
        (0.18, 0.00, 18, 4, 4, 2, -6, 1, None, None, 10, FEET0[0], FEET0[1])]
    def CLIP(i):
        d, fw, pp, pit, yaw, roll, hp, jaw, rh, lh, curl, fl, fr = K_[i]
        C = base_pose()
        hang = lambda ft: (ft[0] * 0.8, ft[1] * 0.4 + 0.05, -d + 0.03, ft[3], 40.0)
        C.update(b=(0.0, C["b"][1] - fw - (0.07 if i < 3 else 0.03 if i < 6 else 0), -d), p_pitch=pp, pitch=pit, yaw=yaw, roll=roll, h_pitch=hp, jaw=jaw, curl_r=curl, curl_l=curl,
                 feet=(fl or hang(FEET0[0]), fr or hang(FEET0[1])))
        sr, sl, HD = sho_of(C)
        for k, w, s in (("rh", rh, sr), ("lh", lh, sl)):
            if w is not None:
                C[k] = HD.T @ (np.array(w) - s)
        if i < 7:
            C.update(pole_r=(-1.0, 0.6, 0.35), pole_l=(1.0, 0.6, 0.35)) if i else C.update(pole_r=(-0.3, 0.4, -1.0), pole_l=(0.3, 0.4, -1.0))
        return C
if WHO not in ("bloater", "abomination"):
    AY0 = seat(0)
    UNDER = True
    SEEN = lambda h: h[2] > 0.0
    imgs, st = [], None
    for i in range(len(K_)):
        P = pose("enter", i, 0)
        if WHO in ("zombie_shambler", "ghoul") and i == 0:          # first only the hand (the Ghoul: both)
            for p in PARTS:
                if p["m"] not in (("ua_r", "fa_r") if WHO != "ghoul" else ("ua_r", "fa_r", "hand_r", "ua_l", "fa_l", "hand_l")):
                    P["W"][p["off"]:p["off"] + len(p["V"]), 2] -= 1.0
        B = cast(P["W"])
        if WHO == "skeleton_archer":
            stamp_arrow(B, P)
        imgs.append(shade(B, P, None)[0])
    strip(WHO + "_climb", imgs, dict(ground=AY0, scale=S_PX))
elif WHO == "bloater":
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
if WHO == "abomination":
    # The graves give him up piece by piece, and he puts himself together: the big arm digs itself out, the trunk heaves up in
    # the middle, the threads draw the rest in, and last the big hand picks his head up off the ground and sets it on.
    # The body is the approved rig; a piece that is not on it yet has a place of its own (AT), or is t of the way there (heap).
    DOWN = T((0.0, 0.0, -3.0))
    def armr(S_, E_, H_):
        S_, E_, H_ = np.array(S_, float), np.array(E_, float), np.array(H_, float)
        return dict(sho_r=T(S_) @ R4(aim((0, 0, -1), (0, -1, 0), unitv(E_ - S_), (0, -1, 0.3))) @ T(-SHO_R), ua_r=limb_m(S_, E_), fa_r=limb_m(E_, H_))
    def arml(S_, E_, H_, ref=(0, -1, 0.3)):
        return dict(ua_l=limb_m(S_, E_), fa_l=limb_m(E_, H_, ref))
    trunk_ = lambda x, y, z, yaw, pitch, roll=0.0: dict(B=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)) @ T((0.0, 0.0, -0.900)))
    big = lambda x, y, z, yaw, pitch, roll: dict(H=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)))
    dead = lambda x, y, z, yaw, pitch, roll: dict(H2=T((x, y, z)) @ R4(ypr(yaw, pitch, roll)))
    LEGS = ("P", "th_l", "sh_l", "foot_l", "th_r", "sh_r", "foot_r")
    ARMR, ARML = ("sho_r", "ua_r", "fa_r"), ("ua_l", "fa_l")
    HX, HY = -0.40, -0.52                       # where the big head lies
    gone_ = lambda names: {n: DOWN for n in names}
    SIT = dict(feet=((0.300, -0.330, 0.0, 26.0, 0.0), (-0.270, -0.250, 0.0, -26.0, 0.0)))
    LOOK = big(HX, HY, 0.02, 8.0, -14.0, -10.0)
    K_ = [
        # 0 a fist comes up through the ground
        (dict(), {**gone_(LEGS + ARML + ("B", "H", "H2")), **armr((-0.84, 0.06, -0.62), (-0.82, 0.02, -0.17), (-0.80, -0.06, 0.32))}, ()),
        # 1 it falls over on its knuckles
        (dict(), {**gone_(LEGS + ARML + ("B", "H", "H2")), **armr((-0.84, 0.08, -0.12), (-0.83, 0.02, 0.26), (-0.68, -0.38, 0.10))}, ()),
        # 2 and drags its own shoulder out; the hump stirs in the middle; the hook feels its way up
        (dict(), {**gone_(LEGS + ("H", "H2")), **trunk_(0.0, 0.10, -0.17, 0, 66), **armr((-0.86, 0.20, 0.13), (-0.80, -0.06, 0.42), (-0.62, -0.42, 0.10)),
                  **arml((0.80, 0.06, -0.50), (0.80, 0.02, -0.24), (0.80, -0.02, 0.05), (-1, 0, 0))}, ()),
        # 3 the back breaks through; the crown of a head
        (dict(), {**gone_(LEGS + ("H2",)), **trunk_(0.0, 0.10, 0.02, 3, 60), **armr((-0.84, 0.20, 0.14), (-0.78, -0.06, 0.43), (-0.60, -0.40, 0.10)),
                  **arml((0.80, 0.06, -0.24), (0.80, 0.02, 0.02), (0.80, -0.04, 0.30), (-1, 0, 0)), **big(HX, HY, -0.17, 0, -8, 0)}, ()),
        # 4 the head is out, and looks about; the trunk heaves itself up on nothing
        (dict(), {**gone_(LEGS), **trunk_(0.0, 0.08, 0.20, -4, 46), **armr((-0.78, 0.18, 0.14), (-0.74, -0.08, 0.43), (-0.60, -0.42, 0.10)),
                  **arml((0.90, 0.12, 0.08), (0.80, -0.06, 0.26), (0.62, -0.26, 0.08), (0, 0, -1)), **LOOK, **dead(0.36, -0.56, -0.12, -20, -10, 10)}, (1, 1, 0)),
        # 5 it sits up out of the hole; the threads are out
        (dict(b=(0.0, 0.04, -0.44), pitch=14, roll=4, **SIT), {**armr((-0.74, 0.12, 0.16), (-0.72, -0.12, 0.46), (-0.60, -0.44, 0.12)),
                  **arml((0.74, 0.08, 0.10), (0.66, -0.08, 0.30), (0.56, -0.30, 0.10), (0, 0, -1)), **LOOK, **dead(0.36, -0.56, 0.0, -20, -10, 24)}, (1, 1, 1)),
        # 6 the small arm is drawn on
        (dict(b=(0.0, 0.03, -0.36), pitch=6, roll=-4, hl=(0.560, -0.060, 0.700), **SIT), {**armr((-0.66, 0.08, 0.34), (-0.70, -0.14, 0.56), (-0.60, -0.42, 0.16)),
                  **LOOK, **dead(0.38, -0.48, 0.10, -10, -10, 40)}, (1, 0, 1)),
        # 7 the big one: it lands with a jolt, the fist on the ground
        (dict(b=(0.0, 0.02, -0.32), pitch=12, roll=6, hr_w=(-0.62, -0.30, 0.13), hl=(0.540, -0.040, 0.660), **SIT), {**LOOK, **dead(0.40, -0.34, 0.46, 0, -10, 60)}, (0, 0, 1)),
        # 8 he pushes himself up on it; the dead head is on
        (dict(b=(0.0, 0.01, -0.17), pitch=16, roll=4, hr_w=(-0.60, -0.28, 0.13), hl=(0.520, -0.080, 0.600), h2=(18, -10)), LOOK, ()),
        # 9 on his feet, he feels for the other one
        (dict(b=(0.0, 0.02, -0.10), pitch=25, yaw=6, roll=-5, hr_w=(HX - 0.02, HY - 0.02, 0.40), hl=(0.560, 0.060, 0.620), h2=(-10, 8)), LOOK, ()),
        # 10 up it comes
        (dict(b=(0.0, 0.01, -0.03), pitch=6, yaw=-4, roll=0, hr=(-0.500, -0.480, 1.000), pole_r=(1.0, 0.1, -0.3), hl=(0.520, -0.060, 0.600), h2=(6, -4)), "held", ()),
        # 11 on to the neck, and pressed down
        (dict(b=(0.0, 0.01, 0.0), pitch=-3, yaw=0, roll=0, hr=(-0.130, -0.230, 1.500), pole_r=(1.0, -0.1, 0.35), hl=(0.510, -0.120, 0.580), h_up=5, jaw=6, h2=(-6, 2)), {}, ()),
        (dict(b=(0.0, 0.01, -0.035), pitch=0, yaw=0, roll=0, hr=(-0.120, -0.220, 1.430), pole_r=(1.0, -0.1, 0.35), hl=(0.515, -0.110, 0.590), h_up=-1, jaw=4, h2=(8, -4)), {}, ()),
        # 13, 14 he bellows
        (dict(b=(0.0, 0.02, 0.02), pitch=-10, yaw=-3, roll=2, hr=(-0.880, -0.080, 0.720), pole_r=(0.6, 0.6, 0.2), hl=(0.700, -0.100, 0.860), h_pitch=-12, jaw=50, h2=(-14, 10), chest=(1.05, 1.08, 1.0)), {}, ()),
        (dict(b=(0.0, 0.02, 0.02), pitch=-9, yaw=3, roll=-1, hr=(-0.860, -0.110, 0.690), pole_r=(0.6, 0.6, 0.2), hl=(0.690, -0.130, 0.840), h_pitch=-11, jaw=44, h2=(-4, -6), chest=(1.05, 1.08, 1.0)), {}, ()),
        (dict(b=(0.0, 0.005, -0.03), pitch=5, hl=(0.505, -0.130, 0.575), h2=(6, -3)), {}, ())]
    THREADS = []
    def CLIP(i):
        ch, at, _ = K_[i]
        C = base_pose()
        ch = dict(ch)
        h2 = ch.pop("h2", (0.0, 0.0))
        C.update(h2_pitch=h2[0], h2_roll=h2[1], **{k: (np.array(v, float) if k in ("hr", "hl", "hr_w") else v) for k, v in ch.items()})
        HEAP.clear(); HEAP_T.clear()
        if at == "held":                 # the head hangs from the big fist: found from the pose without it
            P0 = pose_plain(C)
            f_ = xform(P0, (0.0, 0.0, -FA_R - FIST_R))
            at = dict(H=T(f_ + np.array((0.03, -0.10, -0.25))) @ R4(ypr(10.0, 0.0, 16.0)))
        for k, m in at.items():
            HEAP[k] = m
            HEAP_T[k] = (0.0, 1.0)
        C["heap"] = 1.0 if at else 0.0
        return C
    def pose_plain(C):
        global CLIP
        keep, CLIP = CLIP, (lambda i: dict(C, heap=0.0))
        M = pose("enter", 0, 0)["M"]["fa_r"]
        CLIP = keep
        return np.linalg.inv(R4(rot("z", 0)) @ T((0.0, ROOT_Y, 0.0))) @ M
    AY = -1e5
    AY = BOT_ROW - 0.1 + S_PX * float((pose("idle", 0, 0)["W"][FEETV] @ UPV).min()) - 62
    UNDER = True
    SEEN = lambda h: h[2] > 0.0
    LIGHT_, DARK_ = ci(L3), ci("17141f")
    def thread(im, a, b, sag, solid):       # a stitch drawn across the gap: it hangs, and is pulled straight as the gap closes
        n = 40
        for k in range(n + 1):
            u = k / n
            p = a + (b - a) * u + np.array([0.0, 0.0, -sag * 4 * u * (1 - u)])
            p[2] = max(p[2], 0.01)
            x, y = project(p)
            x, y = int(x), int(y)
            if 0 <= x < CELL and 0 <= y < CELL - 1:
                im[y, x] = LIGHT_
                if im[y + 1, x] < 0:
                    im[y + 1, x] = DARK_
    imgs, st = [], None
    for i in range(len(K_)):
        P = pose("enter", i, 0)
        off = set(HEAP)
        TEAR, ARM_OFF = (1.0 if off - {"H"} else 0.0), "ua_r" in off
        B = cast(P["W"])
        if "H" in off and HEAP["H"][2, 3] < -0.05:
            P["C"]["blink"] = 1
        im = shade(B, P, None)[0].copy()
        M_ = P["M"]
        for on, seat_, piece in zip(K_[i][2] or (0, 0, 0), (SHO_R, SHO_L, NECK2), ("ua_r", "ua_l", "H2")):
            if on:
                for k in range(3):
                    o_ = np.array(((-0.05, 0.0, 0.10), (0.02, -0.12, 0.02), (0.05, -0.10, -0.10))[k])
                    thread(im, xform(M_["B"], seat_ + o_), xform(M_[piece], o_ * 0.7), 0.05 + 0.03 * k, None)
        imgs.append(im)
        ys, xs = np.nonzero(im >= 0)
        print("[abomination]", i, "rows", ys.min(), ys.max(), "cols", xs.min(), xs.max(), "off", sorted(off), flush=True)
    strip("abomination_gather", imgs, dict(ground=AY, scale=S_PX))
