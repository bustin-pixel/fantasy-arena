"""The two the Eclipse Warden comes apart into (Elite): the approved model in other colours, the light and the dark;
and "both", the last of the two with the other's light in him: gold on his right side, violet on his left.
Only the palette changes; every pose, plate and star stays where it is."""
SUITS = {
    # gold: a coat of old gold, a cloak of ivory, trims nearly white
    "light": '''PALE = "fff6d0"
G0, G1, G2, G3, G4, G5 = "5a3a14", "a87a34", "e8cf8c", "fff2c0", "fffbe8", "ffffff"
RAMPS = {
    "coat":   ("3f240c", "6b4212", "a06a1c", "cf9430", "ecc05c", PALE),
    "plate":  ("4a2c0e", "7c4f16", "b67c22", "e0a838", "f8d470", PALE),
    "cloak":  ("4a3c26", "77643e", "a8925e", "cfbb86", "ebdcb0", "fffbe8"),
    "steel":  ("33281e", "5a4a38", "8a7860", "b4a48a", "dccfb4", "fffbe8"),
    "dark":   ("241608", "33281e", "33281e", "5a4a38", "5a4a38", "8a7860"),
    "gold":   (G0, G1, G2, G3, G3, G4),
    "lining": ("241608", "3f240c", "3f240c", "4a3c26", "6b4212", "6b4212"),
    "core":   ("241608",) * 6,
    "slit":   ("ffffff",) * 6,
    "light":  (G1, G2, G3, G4, G4, G5),
}
''',
    # violet: a coat of night, a cloak darker still, trims that glow
    "dark": '''PALE = "b98cff"
G0, G1, G2, G3, G4, G5 = "2a0f4a", "5a1f9c", "8b3ff0", "bf7dff", "e8c8ff", "ffffff"
RAMPS = {
    "coat":   ("0e0720", "1c0f38", "2d1856", "432680", "623cae", PALE),
    "plate":  ("120a28", "221244", "361e66", "4e2e94", "7048c4", PALE),
    "cloak":  ("08050f", "120a22", "1e1238", "301d54", "4a3078", "8f66d8"),
    "steel":  ("0f0c1a", "1e1a2e", "322c48", "4c4468", "746a96", "b8aee0"),
    "dark":   ("0a0614", "0f0c1a", "0f0c1a", "1e1a2e", "1e1a2e", "322c48"),
    "gold":   (G0, G1, G2, G3, G3, G4),
    "lining": ("0a0614", "0e0720", "0e0720", "120a22", "1c0f38", "1c0f38"),
    "core":   ("0a0614",) * 6,
    "slit":   (G4,) * 6,
    "light":  (G1, G2, G3, G4, G4, G5),
}
''',
}

# Every frame is shaded twice, in the one suit and in the other, and put together down his middle.
BOTH = '''
SHADE_ONE = shade
_inks = ("C_OUT", "C_JOINT", "C_G", "REG_COL", "DARK_BOW")
_gold = {k: globals()[k] for k in _inks}
_ns = {}
exec(DARK_SUIT, _ns)
_g = [ci(_ns[f"G{i}"]) for i in range(6)]
_j = ci("0a0614")
_dusk = {"C_OUT": ci("05030a"), "C_JOINT": _j, "C_G": _g, "DARK_BOW": np.array([_j, _g[0], _g[0], _g[1], _g[1], _g[2]]),
         "REG_COL": np.array([[ci(c) for c in _ns["RAMPS"][r]] for r in REG_NAMES])}
# Whose side a piece is on: its own, or wherever on him the point lies.
_own = np.array([-1 if p["name"].endswith("_r") else 1 if p["name"].endswith("_l") else 0 for p in PARTS])
for _n in ("bow", "grip"):
    _own[PN[_n]] = 1
_own[PN["arrow"]] = -1


def shade(B, P):
    a, solid = SHADE_ONE(B, P)
    globals().update(_dusk)
    b, _ = SHADE_ONE(B, P)
    globals().update(_gold)
    on = B["part"] >= 0
    own = _own[np.maximum(B["part"], 0)]
    side = np.where(on, np.where(own != 0, own, np.where(B["rest"][..., 0] < 0, -1, 1)), 0)
    for _ in range(3):
        nb = sum(shifted(side, dy, dx, 0) for dy, dx in N4)
        side = np.where(side == 0, np.sign(nb), side)
    g = P["C"]["ground"]
    if g:
        side, on, own = shifted(side, g, 0, 0), shifted(on, g, 0, False), shifted(own, g, 0, 0)
    img = np.where(side > 0, b, a)
    # A line of light where the two are joined.
    seam = on & (own == 0) & (side < 0) & (shifted(side, 0, -1, 0) > 0) & shifted(on & (own == 0), 0, -1, False) & solid
    seam |= on & (own == 0) & (side < 0) & (shifted(side, 0, 1, 0) > 0) & shifted(on & (own == 0), 0, 1, False) & solid
    img[seam & (a != _gold["C_OUT"])] = _gold["C_G"][4]
    return img, solid


'''


def dress(src, suit):
    """The model's source, in that suit."""
    if suit == "whole":
        return src
    if suit == "both":
        src = dress(src, "light")
        at = "P_RIMS = [i for i, p in enumerate(PARTS)"
        assert src.count(at) == 1
        return src.replace(at, BOTH.replace("DARK_SUIT", repr(SUITS["dark"])) + at)
    a, b = src.index('PALE = "b4b8ff"'), src.index("PAL = []")
    src = src[:a] + SUITS[suit] + src[b:]
    old = 'OUTLINE, JOINT = "0a0818", "120f2e"'
    assert src.count(old) == 1
    return src.replace(old, 'OUTLINE, JOINT = ' + {"light": '"1a0e06", "241608"', "dark": '"05030a", "0a0614"'}[suit])
